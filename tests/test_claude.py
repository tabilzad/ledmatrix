import base64
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from dashboard import claude_page, claude_usage
from dashboard.__main__ import Poller, fake_usage, usage_summary
from dashboard.claude_usage import AuthError, RateLimited, Tokens, UsageClient, parse_usage

SAMPLE = {
    "five_hour": {"utilization": 82.0, "resets_at": "2026-11-27T03:00:00.000000+00:00"},
    "seven_day": {"utilization": 37.5, "resets_at": "2026-11-30T09:00:00Z"},
    "seven_day_opus": None,
}


def test_parse_usage():
    u = parse_usage(SAMPLE, fetched_at=1.0)
    assert u.session.percent == 82.0
    assert u.session.resets_at == datetime(2026, 11, 27, 3, tzinfo=timezone.utc)
    assert u.week.percent == 37.5
    assert u.week.resets_at.tzinfo is not None
    assert parse_usage({}).session is None


def test_login_url_has_pkce_s256():
    req = claude_usage.start_login("test-client")
    q = urllib.parse.parse_qs(urllib.parse.urlparse(req.url).query)
    assert q["client_id"] == ["test-client"] and req.client_id == "test-client"
    expected = base64.urlsafe_b64encode(hashlib.sha256(req.verifier.encode()).digest()).rstrip(b"=").decode()
    assert q["code_challenge"] == [expected]
    assert q["code_challenge_method"] == ["S256"]
    assert q["scope"] == ["user:profile"]
    assert q["state"] == [req.state]


def test_finish_login_rejects_foreign_state(monkeypatch):
    monkeypatch.setattr(claude_usage, "_request", lambda *a, **k: pytest.fail("must not call"))
    req = claude_usage.start_login("test-client")
    with pytest.raises(AuthError, match="state mismatch"):
        claude_usage.finish_login(req, "somecode#otherstate")


def test_client_refreshes_expired_token_and_keeps_refresh_token(tmp_path, monkeypatch):
    path = tmp_path / "tok.json"
    Tokens("old-access", "refresh-1", expires_at=time.time() - 10, client_id="test-client").save(path)
    calls = []

    def fake_request(method, url, headers, body=None):
        calls.append((method, url, body and body.get("grant_type"), headers.get("Authorization")))
        if body:
            assert body["client_id"] == "test-client"
        if url == claude_usage.OAUTH_TOKEN_URL:
            return {"access_token": "new-access", "expires_in": 3600}  # no new refresh token
        return SAMPLE

    monkeypatch.setattr(claude_usage, "_request", fake_request)
    usage = UsageClient(path).fetch()
    assert usage.session.percent == 82.0
    assert calls[0][2] == "refresh_token"
    assert calls[1][3] == "Bearer new-access"
    saved = Tokens.load(path)
    assert saved.access_token == "new-access" and saved.refresh_token == "refresh-1"
    assert saved.client_id == "test-client"


def test_login_needs_a_client_id():
    with pytest.raises(AuthError, match="--client-id"):
        claude_usage.start_login("")


def test_refresh_without_client_id_asks_for_a_new_login(tmp_path, monkeypatch):
    path = tmp_path / "tok.json"
    path.write_text(json.dumps({"access_token": "a", "refresh_token": "r", "expires_at": 0,
                                "scope": "user:profile", "extra": 1}))   # older file, unknown key
    monkeypatch.setattr(claude_usage, "_request", lambda *a, **k: pytest.fail("must not call"))
    assert Tokens.load(path).client_id == ""
    with pytest.raises(AuthError, match="client_id"):
        UsageClient(path).fetch()


def test_missing_token_is_auth_error(tmp_path):
    with pytest.raises(AuthError, match="claude-login.sh"):
        UsageClient(tmp_path / "missing.json").fetch()


class StubClient:
    token_path = Path(__file__)     # exists: the poller only fetches once a login was saved

    def __init__(self, *results):
        self.results = list(results)

    def fetch(self):
        r = self.results.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def test_poller_never_faster_than_minimum_and_backs_off():
    state = claude_page.PageState()
    p = Poller(StubClient(fake_usage(0), OSError("down"), OSError("down"), RateLimited(900)), interval=10)
    assert p.interval == claude_usage.MIN_POLL_SECONDS
    p.poll(state, 0)
    assert p.next_at == 300 and state.error is None
    p.poll(state, 300)
    assert p.next_at == 360 and state.error == "offline" and state.usage is not None
    p.poll(state, 360)
    assert p.next_at == 480
    p.poll(state, 480)
    assert p.next_at == 480 + 900 and state.error == "rate limited"


def test_poller_auth_error_shows_login_screen():
    state = claude_page.PageState()
    Poller(StubClient(AuthError("nope")), 300).poll(state, 0)
    assert state.auth_needed


def test_poller_without_login_does_not_fetch(tmp_path):
    state = claude_page.PageState()
    p = Poller(UsageClient(tmp_path / "missing.json"), 300)
    p.poll(state, 0)
    assert state.auth_needed and state.error is None and p.next_at == 60
    assert not usage_summary(state)              # `ledmatrix status` shows no usage row


def test_poller_waits_for_a_new_login_after_a_refusal(tmp_path):
    token = tmp_path / "tok.json"
    token.write_text("{}")

    class Refuses:
        token_path = token
        calls = 0

        def fetch(self):
            Refuses.calls += 1
            raise AuthError("refresh refused")

    state, p = claude_page.PageState(), Poller(Refuses(), 300)
    p.poll(state, 0)
    p.poll(state, 60)
    p.poll(state, 120)
    assert Refuses.calls == 1 and state.auth_needed     # no API call until the file changes
    os.utime(token, (1, 1))                             # a new login rewrites it
    p.poll(state, 180)
    assert Refuses.calls == 2


def test_poller_api_error_waits_a_full_interval():
    state = claude_page.PageState()
    err = urllib.error.HTTPError("https://example.invalid", 503, "unavailable", {}, None)
    p = Poller(StubClient(fake_usage(0), err), 300)
    p.poll(state, 0)
    p.poll(state, 300)
    assert p.next_at == 600 and state.error == "server error" and state.usage is not None


@pytest.mark.parametrize("secs,text", [
    (-5, "now"), (30, "1m"), (59 * 60, "59m"), (2 * 3600 + 14 * 60 + 59, "2h14m"),
    (3 * 86400 + 4 * 3600, "3d4h"),
])
def test_countdown(secs, text):
    assert claude_page.fmt_countdown(secs) == text


def test_page_colours_follow_thresholds_and_stale_dims():
    now = time.time()
    state = claude_page.PageState(usage=fake_usage(now))
    img = claude_page.render(state, now)
    assert img.size == (128, 128)
    x, y = claude_page.MARGIN, claude_page.BAR_TOP + 2    # a lit column of each bar
    week = claude_page.BAND
    assert img.getpixel((x, y)) == claude_page.RED              # session bar (82%)
    assert img.getpixel((x, week + y)) == claude_page.GREEN     # week bar (37%)
    assert img.getpixel((64, 127)) == (0, 0, 0)                 # no status rule while fresh

    stale = claude_page.render(state, now + 3600)
    assert stale.getpixel((x, y)) != claude_page.RED            # dimmed
    assert stale.getpixel((64, 127)) == claude_page._dim(claude_page.AMBER, 0.6)
    state.error = "offline"
    assert claude_page.render(state, now).getpixel((64, 127)) == claude_page._dim(claude_page.RED, 0.6)


def _usage(session, week, now):
    utc = datetime.fromtimestamp(now, tz=timezone.utc)
    win = lambda p: None if p is None else claude_usage.Window(p, utc + timedelta(hours=4, minutes=59))
    return claude_usage.Usage(win(session), win(week), now)


def _lit(img, x, y):
    return img.getpixel((x, y)) != (0, 0, 0)


def test_each_panel_shows_one_limit():
    now = time.time()
    img = claude_page.render(claude_page.PageState(usage=_usage(82, 37, now)), now)
    for top in (0, claude_page.BAND):
        rows = [y for y in range(top, top + claude_page.BAND) if any(_lit(img, x, y) for x in range(128))]
        assert rows[0] <= top + 3 and rows[-1] == top + claude_page.BAR_BOTTOM   # label .. bar
        number = [y for y in range(top + claude_page.NUMBER_TOP, top + claude_page.NUMBER_BOTTOM + 1)
                  if any(_lit(img, x, y) for x in range(2, 30))]
        assert len(number) >= 34                                # the big digits are 36 px tall


def test_countdown_sits_beside_the_number():
    now = time.time()
    img = claude_page.render(claude_page.PageState(usage=_usage(82, 37, now)), now)
    for top in (0, claude_page.BAND):
        right = img.crop((70, top + claude_page.NUMBER_TOP, 128, top + claude_page.NUMBER_BOTTOM + 1))
        colours = {c for _, c in right.getcolors(1 << 16)}
        assert {claude_page.LABEL, claude_page.MUTED} <= colours     # "4h59m" + "resets in"


@pytest.mark.parametrize("session,week", [(0, 7), (82, 100), (104, 999), (None, 55)])
def test_layout_keeps_edges_and_gaps_dark(session, week):
    now = time.time()
    img = claude_page.render(claude_page.PageState(usage=_usage(session, week, now)), now)
    W, H = img.size
    assert not any(_lit(img, x, y) for x in (0, 1, W - 2, W - 1) for y in range(H))   # no clipping
    for top in (0, claude_page.BAND):
        # under the label line, and between the two panels' content
        assert not any(_lit(img, x, y) for x in range(W) for y in (top + 14, top + 15, top + 63))


def test_page_changes_only_when_minute_ticks():
    boundary = 1_800_000_000.0 - (1_800_000_000.0 % 60)   # reset times fall on whole minutes
    now = boundary + 10
    reset = datetime.fromtimestamp(boundary, tz=timezone.utc) + timedelta(hours=2, minutes=14)
    usage = claude_usage.Usage(claude_usage.Window(82, reset), claude_usage.Window(37, reset), now)
    state = claude_page.PageState(usage=usage)
    a = claude_page.render(state, now).tobytes()
    b = claude_page.render(state, now + 5).tobytes()
    c = claude_page.render(state, now + 61).tobytes()
    assert a == b and a != c


# --- scope + inference safety checks ---------------------------------------------------

from dashboard import claude_auth


def test_broader_scope_is_refused():
    with pytest.raises(claude_usage.ScopeError, match="user:inference"):
        Tokens.from_response({"access_token": "a", "scope": "user:profile user:inference"})
    t = Tokens.from_response({"access_token": "a", "scope": "user:profile"})
    assert t.scope == "user:profile"


def test_refresh_with_broader_scope_is_auth_error(tmp_path, monkeypatch):
    path = tmp_path / "tok.json"
    Tokens("a", "r", expires_at=0, scope="user:profile", client_id="test-client").save(path)
    monkeypatch.setattr(claude_usage, "_request", lambda *a, **k: {
        "access_token": "b", "scope": "user:profile org:create_api_key"})
    with pytest.raises(AuthError):
        UsageClient(path).fetch()
    assert Tokens.load(path).access_token == "a"   # bad token never written


def _http_error(code, message="nope"):
    body = io.BytesIO(json.dumps({"error": {"message": message}}).encode())
    return urllib.error.HTTPError(claude_usage.INFERENCE_PROBE_URL, code, "x", {}, body)


@pytest.mark.parametrize("outcome,rejected", [
    (_http_error(401, "OAuth token does not meet scope requirement user:inference"), True),
    (_http_error(403), True),
    (_http_error(400), False),       # inconclusive -> not proven safe
    (_http_error(429), False),
    (urllib.error.URLError("dns"), False),
])
def test_probe_classification(monkeypatch, outcome, rejected):
    def fake_urlopen(req, timeout):
        assert req.full_url == claude_usage.INFERENCE_PROBE_URL
        raise outcome
    monkeypatch.setattr(claude_usage.urllib.request, "urlopen", fake_urlopen)
    assert claude_usage.probe_inference("tok").rejected is rejected


def test_probe_success_means_not_rejected(monkeypatch):
    class Resp:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr(claude_usage.urllib.request, "urlopen", lambda req, timeout: Resp())
    assert claude_usage.probe_inference("tok").rejected is False


def test_login_does_not_save_token_when_inference_not_rejected(tmp_path, monkeypatch):
    token_file = tmp_path / "claude_token.json"
    monkeypatch.setattr(claude_auth, "TOKEN_FILE", token_file)
    monkeypatch.setattr(claude_auth, "finish_login",
                        lambda req, pasted: Tokens("a", "r", time.time() + 3600, "user:profile"))
    monkeypatch.setattr(claude_auth, "probe_inference",
                        lambda tok: claude_usage.ProbeResult(False, "HTTP 200: inference was ACCEPTED"))
    with pytest.raises(AuthError, match="not saved"):
        claude_auth._save_tokens(claude_usage.start_login("test-client"), "code#state")
    assert not token_file.exists()


def test_login_saves_token_when_inference_rejected(tmp_path, monkeypatch):
    token_file = tmp_path / "claude_token.json"
    monkeypatch.setattr(claude_auth, "TOKEN_FILE", token_file)
    monkeypatch.setattr(claude_auth, "finish_login",
                        lambda req, pasted: Tokens("a", "r", time.time() + 3600, "user:profile"))
    monkeypatch.setattr(claude_auth, "probe_inference",
                        lambda tok: claude_usage.ProbeResult(True, "HTTP 401"))
    monkeypatch.setattr(claude_auth, "status", lambda probe=True: 0)
    assert claude_auth._save_tokens(claude_usage.start_login("test-client"), "code#state") == 0
    assert Tokens.load(token_file).scope == "user:profile"


def test_limit_reached_shows_big_countdown_instead_of_full_bar():
    now = 1_800_000_000.0
    utc = datetime.fromtimestamp(now, tz=timezone.utc)
    usage = claude_usage.Usage(claude_usage.Window(100, utc + timedelta(hours=1, minutes=23)),
                               claude_usage.Window(38, utc + timedelta(days=3)), now)
    img = claude_page.render(claude_page.PageState(usage=usage), now)
    m, top, bottom = claude_page.MARGIN, claude_page.NUMBER_TOP, claude_page.BAR_BOTTOM
    red = claude_page.RED
    assert img.getpixel((m, top)) == red and img.getpixel((127 - m, bottom)) == red   # frame
    assert img.getpixel((m + 3, (top + bottom) // 2)) == (0, 0, 0)    # interior, left of the text
    text_cols = [x for x in range(m + 3, 125)
                 if any(img.getpixel((x, y)) == red for y in range(top + 18, bottom - 2))]
    assert len(text_cols) > 60                               # "1h23m", 9x15 font scaled x2
    assert any(img.getpixel((x, 6)) == red for x in range(90, 126))     # "LIMIT"
    assert img.getpixel((m, claude_page.BAND + claude_page.BAR_TOP + 2)) == claude_page.GREEN

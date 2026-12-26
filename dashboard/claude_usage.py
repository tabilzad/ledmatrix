"""Claude plan usage (5-hour session + weekly): the data behind the example usage page.

An example of a data page, not a core feature: it needs credentials you provide. It reads an
undocumented endpoint, GET https://api.anthropic.com/api/oauth/usage, with an OAuth bearer
token from a one-time PKCE login (see dashboard/claude_auth.py). No OAuth client ID is
included: the login takes yours and stores it with the token, which is requested with the
narrow `user:profile` scope and refreshed automatically.

Rate limits: bursts against this endpoint have reportedly caused ~24 h lockouts, so callers
must poll no faster than every 5 minutes and back off.
Stdlib only (urllib): one blocking request every few minutes is cheapest on a Pi Zero.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path

OAUTH_AUTHORIZE_URL = "https://claude.ai/oauth/authorize"
OAUTH_TOKEN_URL = "https://console.anthropic.com/v1/oauth/token"
OAUTH_REDIRECT_URI = "https://console.anthropic.com/oauth/code/callback"
OAUTH_SCOPES = "user:profile"
USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
BETA_HEADER = "oauth-2025-04-20"
# The only scope this dashboard may hold. Broader scopes (e.g. user:inference,
# org:create_api_key) could run models or create API keys; a token carrying any is refused
# (see check_scope).
ALLOWED_SCOPES = frozenset({"user:profile"})
INFERENCE_PROBE_URL = "https://api.anthropic.com/v1/messages"
INFERENCE_PROBE_MODEL = "claude-haiku-5-5"
USER_AGENT = "ledmatrix-dashboard/0.1"
TIMEOUT = 15
MIN_POLL_SECONDS = 300


class AuthError(Exception):
    """Token missing, rejected, or refresh failed: a new login is needed."""


class ScopeError(AuthError):
    """The server granted more than ALLOWED_SCOPES; the token must not be kept."""


class RateLimited(Exception):
    def __init__(self, retry_after: float):
        super().__init__(f"rate limited, retry after {retry_after:.0f}s")
        self.retry_after = retry_after


# --- data -----------------------------------------------------------------------------

@dataclass
class Window:
    percent: float                  # 0-100 (may exceed 100 when over the limit)
    resets_at: datetime | None


@dataclass
class Usage:
    session: Window | None          # five_hour
    week: Window | None             # seven_day
    fetched_at: float


def _parse_time(value) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _parse_window(obj) -> Window | None:
    if not isinstance(obj, dict) or obj.get("utilization") is None:
        return None
    return Window(percent=float(obj["utilization"]), resets_at=_parse_time(obj.get("resets_at")))


def parse_usage(payload: dict, fetched_at: float | None = None) -> Usage:
    return Usage(
        session=_parse_window(payload.get("five_hour")),
        week=_parse_window(payload.get("seven_day")),
        fetched_at=time.time() if fetched_at is None else fetched_at,
    )


# --- tokens ---------------------------------------------------------------------------

def check_scope(granted: str) -> None:
    extra = set(granted.split()) - ALLOWED_SCOPES
    if extra:
        raise ScopeError(f"token was granted extra scope(s) {' '.join(sorted(extra))}; "
                         f"only {' '.join(sorted(ALLOWED_SCOPES))} is allowed, refusing it")


@dataclass
class Tokens:
    access_token: str
    refresh_token: str
    expires_at: float
    scope: str = ""                 # as granted by the server ("" if it did not say)
    client_id: str = ""             # the OAuth client the user logged in with, for refreshes

    @classmethod
    def from_response(cls, data: dict, previous: "Tokens | None" = None,
                      client_id: str = "") -> "Tokens":
        if not data.get("access_token"):
            raise AuthError("token response has no access_token")
        scope = data.get("scope") or (previous.scope if previous else "")
        check_scope(scope)
        return cls(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token") or (previous.refresh_token if previous else ""),
            expires_at=time.time() + float(data.get("expires_in", 3600)),
            scope=scope,
            client_id=client_id or (previous.client_id if previous else ""),
        )

    def save(self, path: Path) -> None:
        """Atomic write, mode 600, keeping the directory owner (see claude_auth)."""
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path: Path) -> "Tokens":
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            known = {f.name for f in fields(cls)}
            return cls(**{k: v for k, v in raw.items() if k in known})
        except FileNotFoundError:
            raise AuthError(f"no token at {path}; log in with scripts/claude-login.sh "
                            "(docs/example-claude-usage.md)") from None
        except (ValueError, TypeError) as e:
            raise AuthError(f"unreadable token file {path}: {e}") from None


# --- HTTP -----------------------------------------------------------------------------

def _request(method: str, url: str, headers: dict, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                          **({"Content-Type": "application/json"} if data else {}),
                                          **headers})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            try:
                retry = float(e.headers.get("Retry-After", ""))
            except ValueError:
                retry = 0.0
            raise RateLimited(max(retry, MIN_POLL_SECONDS)) from None
        if e.code in (400, 401, 403):
            raise AuthError(f"HTTP {e.code} from {url}") from None
        raise


# --- OAuth login (PKCE) ---------------------------------------------------------------

@dataclass
class LoginRequest:
    url: str
    verifier: str
    state: str
    client_id: str


def start_login(client_id: str) -> LoginRequest:
    if not client_id:
        raise AuthError("no OAuth client ID: pass yours with --client-id "
                        "(this project does not include one)")
    verifier = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()) \
        .rstrip(b"=").decode("ascii")
    state = secrets.token_urlsafe(32)
    params = urllib.parse.urlencode({
        "code": "true",
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": OAUTH_REDIRECT_URI,
        "scope": OAUTH_SCOPES,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
    })
    return LoginRequest(f"{OAUTH_AUTHORIZE_URL}?{params}", verifier, state, client_id)


def finish_login(login: LoginRequest, pasted: str) -> Tokens:
    """pasted is the 'code#state' string shown on the callback page."""
    code, _, state = pasted.strip().partition("#")
    if not code:
        raise AuthError("empty authorization code")
    if state and state != login.state:
        raise AuthError("state mismatch: paste the code from THIS login attempt")
    data = _request("POST", OAUTH_TOKEN_URL, {}, {
        "grant_type": "authorization_code",
        "code": code,
        "state": state,
        "client_id": login.client_id,
        "redirect_uri": OAUTH_REDIRECT_URI,
        "code_verifier": login.verifier,
    })
    return Tokens.from_response(data, client_id=login.client_id)


def refresh(tokens: Tokens) -> Tokens:
    if not tokens.refresh_token:
        raise AuthError("no refresh token; log in again")
    if not tokens.client_id:
        raise AuthError("token file has no client_id; log in again with --client-id")
    data = _request("POST", OAUTH_TOKEN_URL, {}, {
        "grant_type": "refresh_token",
        "refresh_token": tokens.refresh_token,
        "client_id": tokens.client_id,
    })
    return Tokens.from_response(data, previous=tokens)


# --- safety probe -----------------------------------------------------------------------

@dataclass
class ProbeResult:
    rejected: bool                  # True = inference was refused (the outcome we want)
    detail: str


def probe_inference(access_token: str) -> ProbeResult:
    """Try a 1-token message with the token; it must be refused (401/403).

    Anything else (success, other errors, network failure) counts as NOT proven safe.
    """
    body = json.dumps({"model": INFERENCE_PROBE_MODEL, "max_tokens": 1,
                       "messages": [{"role": "user", "content": "hi"}]}).encode()
    req = urllib.request.Request(INFERENCE_PROBE_URL, data=body, method="POST", headers={
        "User-Agent": USER_AGENT, "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}", "anthropic-beta": BETA_HEADER,
        "anthropic-version": "2023-06-01",
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return ProbeResult(False, f"HTTP {resp.status}: inference was ACCEPTED")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read() or b"{}").get("error", {}).get("message", "")
        except ValueError:
            msg = ""
        detail = f"HTTP {e.code}{': ' + msg[:160] if msg else ''}"
        if e.code in (401, 403):
            return ProbeResult(True, detail)
        return ProbeResult(False, f"inconclusive, {detail}")
    except (urllib.error.URLError, OSError) as e:
        return ProbeResult(False, f"inconclusive, {e}")


# --- client ---------------------------------------------------------------------------

class UsageClient:
    def __init__(self, token_path: Path):
        self.token_path = token_path

    def _valid_tokens(self, force_refresh: bool = False) -> Tokens:
        tokens = Tokens.load(self.token_path)
        if force_refresh or time.time() >= tokens.expires_at - 60:
            tokens = refresh(tokens)
            tokens.save(self.token_path)
        return tokens

    def fetch(self) -> Usage:
        tokens = self._valid_tokens()
        headers = {"Authorization": f"Bearer {tokens.access_token}", "anthropic-beta": BETA_HEADER}
        try:
            return parse_usage(_request("GET", USAGE_URL, headers))
        except AuthError:
            # Access token rejected before its expiry: refresh once and retry.
            tokens = self._valid_tokens(force_refresh=True)
            headers["Authorization"] = f"Bearer {tokens.access_token}"
            return parse_usage(_request("GET", USAGE_URL, headers))

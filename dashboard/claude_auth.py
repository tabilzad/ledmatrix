"""One-time Claude login for the example usage page, and a quick status check.

  python -m dashboard.claude_auth login --client-id ID   # interactive: open URL, log in, paste the code
  python -m dashboard.claude_auth begin --client-id ID   # non-interactive step 1: print the URL
  python -m dashboard.claude_auth finish CODE            # non-interactive step 2: exchange the code
  python -m dashboard.claude_auth status                 # fetch usage once with the saved token

No OAuth client ID is included: pass yours with --client-id (or LEDMATRIX_CLAUDE_CLIENT_ID).
It is saved with the token so the service can refresh it.

On the Pi run it with sudo and LEDMATRIX_STATE=/var/lib/ledmatrix (scripts/claude-login.sh
does this): the token file is handed to the state directory's owner (the 'daemon' user the
LED library drops to), so the service can refresh it.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import asdict

from . import STATE_DIR
from .claude_usage import (AuthError, LoginRequest, RateLimited, Tokens, UsageClient, finish_login,
                           probe_inference, start_login)

TOKEN_FILE = STATE_DIR / "claude_token.json"
PENDING_FILE = STATE_DIR / "claude_login_pending.json"   # PKCE verifier between begin/finish


def _match_dir_owner(path) -> None:
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        st = path.parent.stat()
        os.chown(path, st.st_uid, st.st_gid)


def _print_url(req: LoginRequest) -> None:
    print("1. Open this URL and log in to Claude:\n")
    print(f"   {req.url}\n")
    print("2. Copy the code shown after login (it looks like 'abc...#xyz...').")


def _save_tokens(req: LoginRequest, pasted: str) -> int:
    tokens = finish_login(req, pasted)          # raises ScopeError if broader than user:profile
    print(f"Granted scope: {tokens.scope or '(not stated by server)'}")
    probe = probe_inference(tokens.access_token)
    print(f"Inference test: {'REJECTED as expected' if probe.rejected else 'NOT rejected'} ({probe.detail})")
    if not probe.rejected:
        raise AuthError("token not saved: could not prove it is unable to run inference")
    tokens.save(TOKEN_FILE)
    _match_dir_owner(TOKEN_FILE)
    print(f"Saved token to {TOKEN_FILE} (expires in {int(tokens.expires_at - time.time())}s, auto-refreshed).")
    return status(probe=False)


def login(client_id: str) -> int:
    req = start_login(client_id)
    _print_url(req)
    return _save_tokens(req, input("Code: "))


def begin(client_id: str) -> int:
    req = start_login(client_id)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    fd = os.open(PENDING_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(asdict(req), f)
    _print_url(req)
    print("3. Then run:  claude-login.sh finish 'PASTE_CODE_HERE'")
    return 0


def finish(code: str) -> int:
    try:
        with open(PENDING_FILE, encoding="utf-8") as f:
            req = LoginRequest(**json.load(f))
    except FileNotFoundError:
        raise AuthError("no login in progress; run 'begin' first") from None
    try:
        return _save_tokens(req, code)
    finally:
        PENDING_FILE.unlink(missing_ok=True)   # PKCE codes are single-use either way


def status(probe: bool = True) -> int:
    try:
        usage = UsageClient(TOKEN_FILE).fetch()
    except AuthError as e:
        print(f"Auth problem: {e}")
        return 2
    except RateLimited as e:
        print(f"{e}. Wait before trying again.")
        return 3
    _match_dir_owner(TOKEN_FILE)  # a refresh may have rewritten it
    tokens = Tokens.load(TOKEN_FILE)
    print(f"scope        {tokens.scope or '(not stated by server)'}")
    if probe:
        result = probe_inference(tokens.access_token)
        print(f"inference    {'rejected (good)' if result.rejected else 'NOT REJECTED'}: {result.detail}")
    for name, w in (("session (5h)", usage.session), ("week", usage.week)):
        if w is None:
            print(f"{name:13} n/a")
        else:
            print(f"{name:13} {w.percent:5.1f}%  resets {w.resets_at.astimezone() if w.resets_at else '?'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="python -m dashboard.claude_auth")
    ap.add_argument("command", nargs="?", default="login",
                    choices=["login", "begin", "finish", "status"])
    ap.add_argument("code", nargs="?", help="for 'finish': the code#state string")
    ap.add_argument("--client-id", default=os.environ.get("LEDMATRIX_CLAUDE_CLIENT_ID", ""),
                    help="your OAuth client ID, for 'login' and 'begin'")
    args = ap.parse_args()
    try:
        if args.command == "finish":
            if not args.code:
                ap.error("finish needs the code")
            return finish(args.code)
        if args.command == "status":
            return status()
        return {"login": login, "begin": begin}[args.command](args.client_id)
    except AuthError as e:
        print(f"Login failed: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

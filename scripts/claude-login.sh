#!/usr/bin/env bash
# Login for the example Claude usage page (docs/example-claude-usage.md). Run ON THE PI (it
# uses sudo so the token lands in /var/lib/ledmatrix, owned by the 'daemon' user the LED
# library drops to). No OAuth client ID is included: pass yours.
#
#   claude-login.sh login --client-id ID   # interactive: prints a URL, then asks for the code
#   claude-login.sh begin --client-id ID   # step 1 (non-interactive): prints the URL
#   claude-login.sh finish CODE            # step 2: exchange the pasted code#state
#   claude-login.sh status                 # show current usage with the saved token
set -euo pipefail
cd "$(dirname "$0")/.."
exec sudo LEDMATRIX_STATE=/var/lib/ledmatrix \
    LEDMATRIX_CLAUDE_CLIENT_ID="${LEDMATRIX_CLAUDE_CLIENT_ID:-}" \
    .venv/bin/python -m dashboard.claude_auth "$@"

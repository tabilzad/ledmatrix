#!/usr/bin/env bash
# Sync the repo to the Pi and restart the dashboard service (if installed).
#
#   scripts/deploy.sh                 # sync + restart
#   scripts/deploy.sh --no-restart    # sync only
#
# Env overrides: PI_HOST (default: ledmatrix, an ~/.ssh/config alias or host name for the Pi),
#                PI_DIR (default: ledmatrix, relative to the Pi user's home)
# Uses rsync when available on both ends, otherwise tar over ssh (e.g. Git Bash on Windows).
set -euo pipefail

PI_HOST="${PI_HOST:-ledmatrix}"
PI_DIR="${PI_DIR:-ledmatrix}"
SERVICE="ledmatrix.service"
RESTART=1
[[ "${1:-}" == "--no-restart" ]] && RESTART=0

cd "$(dirname "$0")/.."

EXCLUDES=(.git .venv .venv-cad venv __pycache__ '*.pyc' .pytest_cache .state 'config/secrets.env'
          .cache hardware docs tools/testpattern/testpattern)

if command -v rsync >/dev/null && ssh "$PI_HOST" command -v rsync >/dev/null; then
  args=()
  for e in "${EXCLUDES[@]}"; do args+=(--exclude "$e"); done
  rsync -az --delete "${args[@]}" ./ "$PI_HOST:$PI_DIR/"
else
  args=()
  for e in "${EXCLUDES[@]}"; do args+=(--exclude="$e"); done
  # No --delete equivalent here: stale files on the Pi are left in place.
  tar -cf - "${args[@]}" . | ssh "$PI_HOST" "mkdir -p '$PI_DIR' && tar -xf - -C '$PI_DIR' --no-same-owner"
fi
echo "synced -> $PI_HOST:$PI_DIR"

if (( RESTART )); then
  if ssh "$PI_HOST" "systemctl list-unit-files $SERVICE --no-legend | grep -q ."; then
    ssh "$PI_HOST" "sudo systemctl restart $SERVICE && systemctl --no-pager --lines=5 status $SERVICE" || true
  else
    echo "($SERVICE not installed yet; skipped restart)"
  fi
fi

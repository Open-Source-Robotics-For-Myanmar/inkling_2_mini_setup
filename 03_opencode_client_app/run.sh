#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$HOME/.config/opencode"

if [[ ! -x "$APP_DIR/.venv/bin/python" ]]; then
  "$APP_DIR/setup_env.sh"
fi

PYTHONPATH="" exec "$APP_DIR/.venv/bin/python" "$APP_DIR/app.py" "$@"

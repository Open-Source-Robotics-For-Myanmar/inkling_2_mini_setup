#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 not found." >&2
  exit 1
fi

# Create .venv if missing
if [[ ! -x "$APP_DIR/.venv/bin/python" ]]; then
  echo "Creating virtual environment in $APP_DIR/.venv ..."
  PYTHONPATH="" python3 -m venv "$APP_DIR/.venv"
fi

echo "Syncing and verifying dependencies from requirements.txt ..."
PYTHONPATH="" "$APP_DIR/.venv/bin/python" -m pip install --upgrade pip
PYTHONPATH="" "$APP_DIR/.venv/bin/python" -m pip install -r "$APP_DIR/requirements.txt"
PYTHONPATH="" "$APP_DIR/.venv/bin/python" -m pip check

# Verify stdlib tkinter availability
PYTHONPATH="" "$APP_DIR/.venv/bin/python" -c "import tkinter as tk; print(f'tkinter ready (Tk {tk.TkVersion})')"
echo "Environment ready. Run ./run.sh to launch the GUI."

#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 not found." >&2
  exit 1
fi

if [[ ! -x "$APP_DIR/.venv/bin/python" ]]; then
  echo "Creating virtual environment in $APP_DIR/.venv ..."
  PYTHONPATH="" python3 -m venv --without-pip "$APP_DIR/.venv"
fi

echo "Checking Tkinter and Python dependencies ..."
if ! PYTHONPATH="" "$APP_DIR/.venv/bin/python" -c "import tkinter" >/dev/null 2>&1; then
  echo "Error: Tkinter is unavailable. On Ubuntu/Debian, install it with:" >&2
  echo "  sudo apt install python3-tk" >&2
  exit 1
fi

if PYTHONPATH="" "$APP_DIR/.venv/bin/python" -m pip --version >/dev/null 2>&1; then
  PYTHONPATH="" "$APP_DIR/.venv/bin/python" -m pip install -r "$APP_DIR/requirements.txt"
  PYTHONPATH="" "$APP_DIR/.venv/bin/python" -m pip check
elif grep -Eq '^[[:space:]]*[^#[:space:]]' "$APP_DIR/requirements.txt"; then
  echo "Error: requirements.txt has packages but pip is unavailable." >&2
  echo "Install python3-venv (which provides ensurepip) and rerun setup_env.sh." >&2
  exit 1
fi

PYTHONPATH="" "$APP_DIR/.venv/bin/python" -c \
  "import tkinter as tk; print(f'tkinter ready (Tk {tk.TkVersion})')"
echo "Environment ready. Run ./run.sh to launch the GUI."

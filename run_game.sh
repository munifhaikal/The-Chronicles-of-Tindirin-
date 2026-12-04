#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
  echo "Setting up Python virtual environment for Chronicles of Tindirin..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

if [ ! -f "frontend/.output/public/index.html" ]; then
  echo "Building Nuxt static frontend..."
  (cd frontend && npm install && npm run generate)
fi

echo "Launching Chronicles of Tindirin..."
.venv/bin/python launcher.py

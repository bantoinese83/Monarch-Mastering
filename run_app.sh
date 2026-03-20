#!/usr/bin/env bash
# Run API (FastAPI) + UI (Vite dev) together. Ctrl+C stops both.

set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

UVICORN_PID=""

cleanup() {
  if [[ -n "$UVICORN_PID" ]] && kill -0 "$UVICORN_PID" 2>/dev/null; then
    kill "$UVICORN_PID" 2>/dev/null || true
    wait "$UVICORN_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

echo "Monarch — starting backend + frontend dev"
echo "  API  → http://127.0.0.1:8000  (proxied from Vite as /api)"
echo "  UI   → Vite will print a local URL (usually http://127.0.0.1:5173)"
echo ""

# shellcheck source=/dev/null
source "$ROOT/venv/bin/activate"
export PYTHONPATH="${PYTHONPATH:-}:$ROOT"

python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
UVICORN_PID=$!

if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "Installing frontend dependencies (first run)..."
  (cd "$ROOT/frontend" && npm install)
fi

cd "$ROOT/frontend"
npm run dev

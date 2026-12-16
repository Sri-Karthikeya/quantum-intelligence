#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

if [[ ! -x "$PROJECT_ROOT/.venv/bin/python" ]]; then
  python3.11 -m venv "$PROJECT_ROOT/.venv"
fi
"$PROJECT_ROOT/.venv/bin/python" -m pip install -r "$PROJECT_ROOT/backend/requirements.txt"

if [[ ! -d "$PROJECT_ROOT/frontend/node_modules" ]]; then
  (cd "$PROJECT_ROOT/frontend" && npm install)
fi

cd "$PROJECT_ROOT/backend"
"$PROJECT_ROOT/.venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 \
  >"${TMPDIR:-/tmp}/quantum-intelligence-api.log" 2>&1 &
API_PID=$!
cleanup() { kill "$API_PID" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

healthy=0
for _ in $(seq 1 30); do
  if curl --silent --fail http://127.0.0.1:8000/health >/dev/null; then healthy=1; break; fi
  if ! kill -0 "$API_PID" 2>/dev/null; then
    echo "API exited during startup. See ${TMPDIR:-/tmp}/quantum-intelligence-api.log" >&2
    exit 1
  fi
  sleep 1
done
if [[ "$healthy" -ne 1 ]]; then
  echo "API did not become healthy. See ${TMPDIR:-/tmp}/quantum-intelligence-api.log" >&2
  exit 1
fi

echo "API: http://127.0.0.1:8000"
echo "UI:  http://127.0.0.1:3000"
cd "$PROJECT_ROOT/frontend"
npm run dev -- --hostname 127.0.0.1

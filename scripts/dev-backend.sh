#!/usr/bin/env bash
# Start the SubSync API on http://localhost:8000 using backend/.env.
#   --seed       seed synthetic demo data first, then start the API
#   --seed-only  seed synthetic demo data and exit
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/backend"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

if [[ -z "${SECRET_KEY:-}" ]]; then
  echo "SECRET_KEY is not set. Copy backend/.env.example to backend/.env and fill it in." >&2
  exit 1
fi

PYTHON="${PYTHON:-}"
if [[ -z "$PYTHON" ]]; then
  if [[ -x .venv/bin/python ]]; then PYTHON=.venv/bin/python; else PYTHON=python3; fi
fi

case "${1:-}" in
  --seed-only)
    exec "$PYTHON" seed.py
    ;;
  --seed)
    "$PYTHON" seed.py
    shift
    ;;
esac

exec "$PYTHON" -m uvicorn main:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8000}" "$@"

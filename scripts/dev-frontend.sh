#!/usr/bin/env bash
# Start the SubSync web app on http://localhost:8080.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/frontend"
if [[ ! -d node_modules ]]; then
  echo "frontend/node_modules is missing. Run 'npm ci' in frontend/ first." >&2
  exit 1
fi
exec npm run dev -- "$@"

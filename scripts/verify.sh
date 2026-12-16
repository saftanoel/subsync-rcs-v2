#!/usr/bin/env bash
# Run every safe local check for the SubSync RCS baseline.
#
#   scripts/verify.sh          backend tests, frontend tests, typecheck, lint,
#                              build and a scan of the build for external URLs
#   scripts/verify.sh --e2e    also run the Playwright smoke tests (skipped
#                              cleanly when no Chromium is available)
#
# Nothing is installed and no external service or package registry is
# contacted: only local node_modules binaries are used. Prerequisites:
#   backend:  a Python environment with backend/requirements-dev.txt
#             (backend/.venv is used if present; override with PYTHON=...)
#   frontend: frontend/node_modules from `npm ci`
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_E2E=0
[[ "${1:-}" == "--e2e" ]] && RUN_E2E=1

PYTHON="${PYTHON:-}"
if [[ -z "$PYTHON" ]]; then
  if [[ -x "$ROOT/backend/.venv/bin/python" ]]; then
    PYTHON="$ROOT/backend/.venv/bin/python"
  else
    PYTHON="python3"
  fi
fi

declare -a RESULTS=()
FAILED=0

step() {
  local name="$1"; shift
  echo
  echo "==> $name"
  if "$@"; then
    RESULTS+=("PASS  $name")
  else
    RESULTS+=("FAIL  $name")
    FAILED=1
  fi
}

LEGACY_DBS=("backend/subsync.db" "subsync.db")

legacy_db_stamp() {
  local rel db
  for rel in "${LEGACY_DBS[@]}"; do
    db="$ROOT/$rel"
    if [[ -e "$db" ]]; then
      # Metadata only; the file itself is never opened.
      printf '%s=%s ' "$rel" "$(stat -f '%m,%z,%i' "$db" 2>/dev/null || stat -c '%Y,%s,%i' "$db")"
    else
      printf '%s=absent ' "$rel"
    fi
  done
}

backend_tests() {
  (cd "$ROOT/backend" && PYTHONDONTWRITEBYTECODE=1 "$PYTHON" -m pytest -q)
}

frontend() {
  (cd "$ROOT/frontend" && "$@")
}

scan_build() {
  local dist="$ROOT/frontend/dist"
  [[ -d "$dist" ]] || { echo "frontend/dist is missing"; return 1; }
  local hits
  hits="$(grep -rEoh "(onrender\.com|ngrok|fonts\.googleapis|fonts\.gstatic|lovable)[^\"' ]*" "$dist" | sort -u)"
  if [[ -n "$hits" ]]; then
    echo "Forbidden external references in the build:"
    echo "$hits"
    return 1
  fi
  # Report every absolute URL so a reviewer can see what remains (library
  # namespace and documentation strings are expected).
  echo "Absolute URLs present in the build:"
  grep -rEoh "https?://[A-Za-z0-9._-]+" "$dist" | sort | uniq -c | sort -rn
  return 0
}

BEFORE="$(legacy_db_stamp)"

echo "Python: $("$PYTHON" --version 2>&1) ($PYTHON)"
echo "Node:   $(node --version 2>/dev/null || echo 'not found')"

step "Backend tests (pytest, in-memory SQLite)" backend_tests
step "Frontend tests (vitest)" frontend npm test --silent
step "TypeScript check" frontend npm run --silent typecheck
step "ESLint (errors fail; warnings are reported)" frontend npm run --silent lint
step "Frontend production build" frontend npm run --silent build -- --logLevel warn
step "Build contains no hosted or remote-font URLs" scan_build
if [[ $RUN_E2E -eq 1 ]]; then
  step "Playwright smoke tests (skips without Chromium)" frontend npm run test:e2e --silent
fi

AFTER="$(legacy_db_stamp)"
if [[ "$BEFORE" == "$AFTER" ]]; then
  RESULTS+=("PASS  legacy databases untouched ($AFTER)")
else
  RESULTS+=("FAIL  legacy database metadata changed ($BEFORE -> $AFTER)")
  FAILED=1
fi

echo
echo "==================== Summary ===================="
printf '%s\n' "${RESULTS[@]}"
exit $FAILED

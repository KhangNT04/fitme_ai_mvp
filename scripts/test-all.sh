#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> Backend unit tests"
(cd "$ROOT/backend" && mvn test)

echo "==> Frontend unit tests"
(cd "$ROOT/frontend" && npm test)

if [ -f "$ROOT/ai-services/vton/pyproject.toml" ]; then
  echo "==> VTON unit tests (pytest)"
  (cd "$ROOT/ai-services/vton" && pip install -e ".[dev]" && pytest -q)
fi

echo "==> Frontend E2E (Playwright)"
echo "    Note: E2E requires running servers (frontend on :3000, backend API)."
echo "    Start them before this step, or set PLAYWRIGHT_START_SERVER=1 for auto dev server."
(cd "$ROOT/frontend" && npx playwright test)

echo "==> All test suites finished"

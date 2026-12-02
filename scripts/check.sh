#!/usr/bin/env bash
# Full gate: tests, then mutations. Judged by exit codes only.
set -uo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python3}
"$PY" -m pytest -q || { echo "tests failed"; exit 1; }
PY="$PY" scripts/mutate.sh || { echo "mutation check failed"; exit 1; }
echo "=== ALL_CHECKS_PASSED ==="

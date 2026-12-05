#!/usr/bin/env bash
# Check the committed results without data, GPUs or API calls.
#
#   bash scripts/verify_results.sh
#   bash scripts/verify_results.sh --diffspot data/external/diffspot-full   # also re-score FC-Siam Test 1
#
# 1. Runs the test suite.
# 2. Rebuilds the four-track DiffSpot comparison tables from the committed
#    per-track reports and checks that the regenerated .md/.csv/.json files are
#    byte-for-byte what is committed. The chart is regenerated too, but not
#    compared, because PNG bytes depend on the matplotlib version.
# 3. With --diffspot, also re-scores FC-Siam's committed Test 1 predictions
#    against a prepared DiffSpot copy and re-derives its manifest fingerprint.
#
# Run scripts/setup.sh first. Uses .venv unless VENV is set.
set -euo pipefail

cd "$(dirname "$0")/.."
PY="${VENV:-.venv}/bin/python3"
[ -x "$PY" ] || { echo "No environment at ${VENV:-.venv}. Run: bash scripts/setup.sh" >&2; exit 1; }

dataset=()
if [ "${1:-}" = "--diffspot" ]; then
  [ -f "${2:-}/manifest.json" ] || { echo "Not a prepared DiffSpot folder: ${2:-}" >&2; exit 1; }
  dataset=(--dataset "$2")
fi

echo "== 1/2 Tests"
"$PY" -m pytest -q

echo "== 2/2 Rebuild the DiffSpot comparison from committed reports"
"$PY" scripts/build_diffspot_comparison.py ${dataset[@]+"${dataset[@]}"}

compare=(docs/results/diffspot/comparison.md docs/results/diffspot/comparison.csv docs/results/diffspot/comparison.json)
[ ${#dataset[@]} -gt 0 ] && compare+=(docs/results/diffspot/provenance-audit.json)
if git diff --quiet --ignore-cr-at-eol -- "${compare[@]}"; then
  echo "OK: regenerated tables match the committed results."
  git checkout -- "${compare[@]}"   # drop line-ending-only rewrites (the CSV writer uses CRLF)
else
  git diff --stat -- "${compare[@]}"
  echo "MISMATCH: the regenerated tables differ from the committed ones (see above)." >&2
  exit 1
fi
git checkout -- docs/results/diffspot/comparison.png 2>/dev/null || true

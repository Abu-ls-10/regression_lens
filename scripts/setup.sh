#!/usr/bin/env bash
# One-command setup for macOS and Linux. Windows: scripts/setup.ps1.
#
#   bash scripts/setup.sh                 # core: scoring, tests, figures (no GPU, no model frameworks)
#   bash scripts/setup.sh diffspot        # + DiffSpot preparation, Kimi and judge runners
#   bash scripts/setup.sh fc-siam         # + one model track (fc-siam, dino or uiclip)
#   bash scripts/setup.sh diffspot dino   # several extras at once
#
# Creates .venv/ (override with VENV=path), installs the package in editable
# mode, creates .env from .env.example if missing, then runs the test suite.
# Rerunning is safe. Set SKIP_TESTS=1 to skip the tests.
# For a CUDA build of PyTorch, install it into the environment first (see docs/reproducing.md).
set -euo pipefail

cd "$(dirname "$0")/.."
VENV="${VENV:-.venv}"

extras="dev,evaluation,figures"
for profile in "$@"; do
  case "$profile" in
    core) ;;
    diffspot|fc-siam|dino|uiclip) extras="$extras,$profile" ;;
    *) echo "Unknown profile '$profile'. Use: core, diffspot, fc-siam, dino, uiclip." >&2; exit 1 ;;
  esac
done

# Pick the newest python3.1x available (3.10 or later is required).
PY=""
for candidate in python3.12 python3.11 python3.10 python3.13 python3; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    PY="$candidate"; break
  fi
done
[ -n "$PY" ] || { echo "Python 3.10 or later is required." >&2; exit 1; }

if [ ! -x "$VENV/bin/python3" ]; then
  echo "Creating $VENV with $("$PY" --version)"
  "$PY" -m venv "$VENV"
fi
"$VENV/bin/python3" -m pip install --quiet --upgrade pip
echo "Installing regression-lens[$extras]"
"$VENV/bin/python3" -m pip install --quiet -e ".[$extras]"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example. Add OPENROUTER_API_KEY only if you will call Kimi or the judge."
fi

if [ "${SKIP_TESTS:-0}" != "1" ]; then
  "$VENV/bin/python3" -m pytest -q
fi

echo
echo "Ready. Use $VENV/bin/python3 for every command, or: source $VENV/bin/activate"
echo "Next: bash scripts/verify_results.sh   (rebuilds the committed result tables and checks they match)"

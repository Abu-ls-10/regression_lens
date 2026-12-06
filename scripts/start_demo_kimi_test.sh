#!/usr/bin/env bash
# Private two-attempt integration test. Run inside the prepared lab GPU package.
set -euo pipefail
umask 077
test -x .venv/bin/python3
test -f outputs/demo/kimi-test-access-code.txt
if ss -ltn 'sport = :7862' | tail -n +2 | grep -q .; then
  echo "Port 7862 is already occupied; preserving the existing process."
  exit 1
fi
read -rsp 'Dedicated OpenRouter key (cumulative limit <= US$0.10, no reset): ' OPENROUTER_API_KEY
printf '\n'
export OPENROUTER_API_KEY
DEMO_ACCESS_CODE="$(cat outputs/demo/kimi-test-access-code.txt)"
export DEMO_ACCESS_CODE
export DEMO_MAX_KEY_LIMIT_USD=0.10
export DEMO_MAX_VERIFICATION_CALLS=2
export DEMO_VERIFICATION_LEDGER="$PWD/outputs/demo/kimi-test-ledger.json"
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
nohup .venv/bin/python3 -u -m regression_lens.demo --runtime local --device cuda \
  --manifest outputs/demo/models/manifest.json --port 7862 \
  > outputs/demo/kimi-test-server.log 2>&1 &
echo "$!" > outputs/demo/kimi-test-server.pid
unset OPENROUTER_API_KEY DEMO_ACCESS_CODE
echo "Private Kimi test server started on port 7862."
echo "Log: outputs/demo/kimi-test-server.log"

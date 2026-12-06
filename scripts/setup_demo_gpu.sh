#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export LAB_ROOT="${LAB_ROOT:-/virtual/.cache/$USER/csc490}"
export PIP_CACHE_DIR="$LAB_ROOT/demo-pip-cache"
export HF_HUB_CACHE="$PWD/outputs/demo/backbone_cache"
export PYTHONNOUSERSITE=1
# The existing lab environment supplies pip's --python bootstrap. Its research
# packages are left untouched; all demo dependencies go into this package's venv.
BOOTSTRAP="$LAB_ROOT/.venv/bin/python3"
if [[ ! -x "$BOOTSTRAP" ]]; then
  echo "Missing lab bootstrap interpreter: $BOOTSTRAP" >&2
  exit 1
fi
if [[ ! -x .venv/bin/python3 ]]; then
  "$BOOTSTRAP" -m venv --without-pip .venv
fi
"$BOOTSTRAP" -m pip --python "$PWD/.venv/bin/python3" install --no-cache-dir --upgrade pip
.venv/bin/python3 -m pip install --no-cache-dir torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cu128
.venv/bin/python3 -m pip install --no-cache-dir -e '.[demo]'
.venv/bin/python3 -m pip check
.venv/bin/python3 -c 'import torch; assert torch.cuda.is_available(), "CUDA is unavailable"; print(torch.__version__, torch.cuda.get_device_name(0))'
echo "Environment ready. Run: .venv/bin/python3 scripts/run_demo_gpu_checks.py"

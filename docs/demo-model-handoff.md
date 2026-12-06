# Collect the four selected models

The next milestone is to install the exact weights already used for DiffSpot,
then check that the web adapters reproduce saved predictions. Training and model
selection remain unchanged. The export tool uses only Python's standard library.

## What to request from the team

Send each teammate `regression-lens-model-export-kit.zip` from the local
`outputs/demo/` folder. It contains the export script, the frozen model registry
and these instructions. Ask for the resulting private ZIP and checksum file.

| Owner | Export model ID | Required original artifacts |
|---|---|---|
| Abuzar | `dino` | Selected seed-490/update-2000 checkpoint, adjacent `config.json`, `complete.json` |
| Dev | `fc_siam_diff` | Selected `ckpt_best.pt`, run `config.json`, exact ordered `OPS` list |
| Abdullah | `siglip` | Selected trainable-parameter `model.pt`, original run `config.json` |
| Zehao / Philip | `sam2` | Selected SAM2 B state dictionary |

The registry checks the checkpoint SHA256 against the submitted DiffSpot run.
An export fails if a different seed, checkpoint or model is supplied. Run
configurations are copied byte for byte. Public-hosting permission and numerical
parity remain separate checks; a successful export establishes neither.

From the extracted kit directory, use the matching command below. Replace the
example paths with the selected run's actual files. Choose a fresh output folder.
`python3` is required for lab commands; Windows users can use their interpreter.

```bash
# Dev
python3 scripts/prepare_demo_models.py export \
  --model fc_siam_diff --checkpoint /path/ckpt_best.pt \
  --config /path/config.json --operators /path/operators.json \
  --out /path/private-share/fc_siam_diff

# Abdullah
python3 scripts/prepare_demo_models.py export \
  --model siglip --checkpoint /path/model.pt --config /path/config.json \
  --out /path/private-share/siglip

# Zehao / Philip
python3 scripts/prepare_demo_models.py export \
  --model sam2 --checkpoint /path/sam2_B.pt \
  --out /path/private-share/sam2
```

For FC-Siam, `operators.json` is a JSON array in the original training order.
If the original config already has `OPS`, omit `--operators`. From the original
notebook kernel it can be saved with:

```python
from pathlib import Path
import json
Path("operators.json").write_text(json.dumps(OPS), encoding="utf-8")
```

Share the generated `.zip` and `.zip.sha256` through private Drive or SCP. The
bundle contains the selected model's weights and configuration, plus integrity
metadata. It contains no full dataset, environment, browser capture or API key.

Also request existing base predictions, Kimi verification JSONL and official
judge JSONL for each track. The current local replay already has DINO's records
and FC-Siam's base predictions. Those extra files complete replay without new
inference or API costs.

## Collect the DINO checkpoint from the lab

The SSH attempt from this computer timed out on 2026-12-04. Run these commands
from a PowerShell terminal with a working connection to the lab. They place a
small, standalone exporter beside the existing repo and preserve its working tree.

```powershell
$LabHost = "ansar136@dh2020pc21.utm.utoronto.ca"
$RemoteRoot = "/virtual/.cache/ansar136/csc490"

ssh $LabHost "mkdir -p '$RemoteRoot/demo-tools/scripts' '$RemoteRoot/demo-tools/configs'"
scp .\scripts\prepare_demo_models.py "${LabHost}:$RemoteRoot/demo-tools/scripts/"
scp .\configs\demo.models.json "${LabHost}:$RemoteRoot/demo-tools/configs/"

$Run = "$RemoteRoot/csc490-project/outputs/dino_heads/dinov2_runs/B/seed490"
ssh $LabHost "python3 '$RemoteRoot/demo-tools/scripts/prepare_demo_models.py' export --model dino --checkpoint '$Run/step_2000.pt' --config '$Run/config.json' --complete '$Run/complete.json' --out '$RemoteRoot/demo-transfer/dino'"

New-Item -ItemType Directory -Force .\outputs\demo\incoming | Out-Null
scp "${LabHost}:$RemoteRoot/demo-transfer/dino.zip" .\outputs\demo\incoming\
scp "${LabHost}:$RemoteRoot/demo-transfer/dino.zip.sha256" .\outputs\demo\incoming\
```

Stop at any failed command and resolve it before continuing. If the bundle
already exists, preserve it and copy it rather than exporting over it. All large
lab writes go to `/virtual/.cache/ansar136/csc490`, where the working environment
was moved after the home-quota issue.

## Install downloaded bundles locally

From the project root, run one install command for each downloaded ZIP. The tool
validates checkpoint identity and file hashes, merges the four-model manifest,
and preserves conflicting existing files. It never deserializes a PyTorch file.

```powershell
.\apps\inference\.venv\Scripts\python.exe scripts/prepare_demo_models.py install --bundle outputs/demo/incoming/dino.zip
# Repeat with fc_siam_diff.zip, siglip.zip and sam2.zip as they arrive.

.\apps\inference\.venv\Scripts\python.exe scripts/prepare_demo_models.py inspect --manifest outputs/demo/models/manifest.json --out outputs/demo/readiness.json

$env:DEMO_MODEL_MANIFEST = (Resolve-Path outputs/demo/models/manifest.json).Path
.\apps\inference\.venv\Scripts\python.exe -m regression_lens.demo --device cpu
```

Restart the previous backend before launching another one on port 7860. Use
`--device cuda` on a compatible GPU host. A partial installation enables only
the supplied models; the public release still requires all four.

The `.sha256` file can also verify the entire downloaded archive. The installer
checks the actual contained files against the frozen checkpoint and bundle
metadata. New checksum sidecars use LF endings for Linux compatibility.

## Reproduce saved outputs before deployment

DINO and FC-Siam's four portable fixtures are already prepared locally under
`outputs/demo/parity/dino/` and `outputs/demo/parity/fc_siam_diff/`. They use the
same four image pairs: one identical control and three changed
pairs, with differing screenshot heights selected when present. Images and saved
outputs are fingerprinted. No annotation is supplied to a live model.

```powershell
.\apps\inference\.venv\Scripts\python.exe scripts/check_demo_parity.py --manifest outputs/demo/models/manifest.json --model dino --fixtures outputs/demo/parity/dino/fixtures.jsonl --device cpu --out outputs/demo/parity-reports/dino-cpu.json
```

CPU and GPU arithmetic may differ. The declared score tolerance is 1e-5;
threshold decisions, categories, boxes and points must still match. Investigate
failures before changing any recipe or tolerance. Reports record attempted,
passed and unrun cases. Missing weights and empty fixtures fail explicitly.

Prepare peer fixtures from their existing full base predictions in the same way:

```bash
python3 scripts/build_demo_fixtures.py --model siglip \
  --dataset /path/diffspot-v1 --predictions /path/siglip-base.jsonl \
  --out outputs/demo/parity/siglip
```

After local/GPU checks pass, the same fixtures can exercise the actual Gradio
endpoint with `check_demo_parity.py --backend https://YOUR-SPACE.hf.space ...`.
This uses the visitor's GPU allocation and never calls Kimi. No hosted parity has
been run yet. The four-model ZeroGPU pilot and public deployment follow only
after artifacts, parity evidence and the permission requirements are resolved.

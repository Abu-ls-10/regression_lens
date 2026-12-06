# Verify the four adapters on the lab GPU

All selected checkpoints are installed locally. CPU checks completed, but none
passed the entire strict comparison against the recorded GPU outputs. This step
checks the candidate CUDA runtime before hosting. It does not retrain, tune on
DiffSpot, regenerate descriptions or invoke a paid API.

The private GPU ZIP contains the current adapter source, exact four checkpoints,
original configurations and four portable fixture pairs per model. It omits the
full dataset, credentials, model caches, preliminary runs and frontend dependencies.
The original archives and lab research checkout are preserved. FC-Siam public
hosting permission is still required separately.

## Transfer from Windows

Run from the project root in PowerShell:

```powershell
$LabHost = "ansar136@dh2020pc21.utm.utoronto.ca"
$RemoteRoot = "/virtual/.cache/ansar136/csc490"
scp .\outputs\demo\regression-lens-gpu-check.zip "${LabHost}:$RemoteRoot/"
scp .\outputs\demo\regression-lens-gpu-check.zip.sha256 "${LabHost}:$RemoteRoot/"
ssh $LabHost
```

## Prepare and run on the lab

Run these commands in the SSH terminal. All model, environment and cache writes
remain under the existing `/virtual` location to avoid the previous home quota.

```bash
export LAB_ROOT="/virtual/.cache/$USER/csc490"
cd "$LAB_ROOT"
sha256sum -c regression-lens-gpu-check.zip.sha256

python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile
root = Path('regression-lens-gpu-check').resolve()
if root.exists():
    raise SystemExit('Preserving existing directory; inspect it before proceeding.')
with ZipFile('regression-lens-gpu-check.zip') as archive:
    for entry in archive.infolist():
        if not (root / entry.filename).resolve().is_relative_to(root):
            raise SystemExit('Archive path escapes the intended directory')
    archive.extractall(root)
print(root)
PY

cd "$LAB_ROOT/regression-lens-gpu-check"
bash scripts/setup_demo_gpu.sh
nohup .venv/bin/python3 -u scripts/run_demo_gpu_checks.py > gpu-check.log 2>&1 &
tail -f gpu-check.log
```

Stop at any failed preparation command. The setup uses the existing lab venv's
pip to bootstrap a new environment, then installs the candidate PyTorch 2.8.0
CUDA 12.8 build and pinned demo dependencies. It leaves the research environment
untouched. Public DINO/SigLIP backbones download on first use; no API token is
required for these public models. A new environment needs several GB of disk.

The runner verifies transferred file fingerprints, requires CUDA and checks the
four models sequentially in separate processes. It preserves individual failure
reports and continues to the other models. No CPU fallback is allowed. Each
model log contains warnings, exceptions and its detailed parity report. Existing
report directories are preserved; use a fresh `--out` for a later rerun.

## Inspect and return the results

### Initial package: editable-install metadata mismatch

The first package accidentally included generated `src/*.egg-info/*.txt` files.
The editable installation rewrites these, causing a preflight integrity failure
before any model executes. The packager now excludes generated egg-info,
dist-info and bytecode directories. The existing lab installation can be repaired
without reinstalling packages or retransferring weights:

```bash
python3 - <<'PY'
import json
from pathlib import Path
p = Path('GPU_PACKAGE.json')
original = p.read_text(encoding='utf-8')
data = json.loads(original)
removed = [name for name in data['files'] if name.startswith('src/') and
           any(part.endswith(('.egg-info', '.dist-info')) for part in Path(name).parts)]
backup = Path('GPU_PACKAGE.before-metadata-fix.json')
if not backup.exists():
    backup.write_text(original, encoding='utf-8')
for name in removed:
    del data['files'][name]
p.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
print('Removed generated metadata entries:', removed)
PY
```

Run from the extracted GPU-check directory. Only generated installation metadata
entries are removed; source, configuration, checkpoint and fixture hashes remain
enforced by the unchanged runner. Resume the original run command. This repair
retains the original receipt in the backup file and does not alter a model.

When the log prints `Reports:`, the run has finished. Ctrl+C exits `tail` while
the background job remains independent. Review:

```bash
cat outputs/demo/gpu-verification/summary.json
```

The summary records installed package versions, CUDA and GPU identity, exit codes
and passed/total cases. Individual reports include exact geometry/type checks,
score tolerance, load/forward times and peak PyTorch allocated/reserved GPU bytes.
These memory values are per process; they do not establish all-model residency or
ZeroGPU behavior. They also exclude other desktop GPU allocations.

Copy reports back from a Windows PowerShell terminal:

```powershell
$LabHost = "ansar136@dh2020pc21.utm.utoronto.ca"
$RemoteRoot = "/virtual/.cache/ansar136/csc490"
scp -r "${LabHost}:$RemoteRoot/regression-lens-gpu-check/outputs/demo/gpu-verification" .\outputs\demo\
```

Share `summary.json` and any failed model report/log. A failed score, point, box
or class comparison stays failed; do not widen tolerance or change thresholds.
The candidate runtime is not identical to every owner's training environment:
SigLIP's supplied config records PyTorch 2.11. A failure needs comparison against
the owner's original inference environment before attributing it to the adapter.
FC-Siam's all-zero type votes on identical controls may also expose CPU/GPU
top-k tie behavior. These are investigations, not automatic exemptions.

After numerical checks are resolved, test the shared Gradio service with all four
models resident, measure sequential latency/memory and visitor request handling,
then pilot ZeroGPU. Public permission and hosting eligibility remain release gates.

To rebuild a package after source changes, use a fresh output path:
`python3 scripts/package_demo_gpu.py --out outputs/demo/gpu-check-v2.zip`.

## Diagnose SigLIP and SAM2 exporter differences

The local `outputs/demo/exporter-diagnostics.zip` adds three diagnostic scripts
and their source fingerprints. It changes no adapter, checkpoint, configuration,
environment or tolerance. Extract it into the GPU-check directory, then run:

```bash
nohup .venv/bin/python3 -u scripts/diagnose_demo_exporters.py > exporter-diagnostics.log 2>&1 &
tail -f exporter-diagnostics.log
```

Reports are under `outputs/demo/exporter-diagnostics/`. Each model runs its
adapter and original exporter in separate processes. SigLIP uses its original
`load_model`/`predict` functions, binding the backbone to the frozen revision and
using workers=0. SAM2 uses AST-extracted original notebook definitions; a test
verifies their equivalence without executing training/setup cells. The same four
fixture images are used with original-pixel coordinates. The diagnostic captures
Torch/CUDA/cuDNN versions and precision flags. Geometry remains exact; the score
comparison retains 1e-5. A completed diagnostic is not an all-pass parity result.

`adapter_vs_original` tests the wrapper in the current runtime.
`original_vs_recorded` tests whether that runtime/original-exporter combination
reproduces saved outputs. Agreement between adapter and original, with both
differing from recorded outputs, redirects investigation to original runtime,
source version or input provenance; it does not prove a particular cause.
Adapter/original disagreement instead identifies a wrapper-specific path to
investigate. Existing parity results remain failed until resolved.

### Reported diagnostic outcome and shared-process check

The user-supplied diagnostic summary shows exact adapter/original agreement on
all four fixtures for both SigLIP and SAM2, including scores, boxes, points and
types. Their differences from historical outputs also occur through the original
exporters in the candidate runtime. This is four-case adapter-fidelity evidence;
it does not prove hardware, precision or a particular library version caused
the historical mismatch. Historical-output parity remains unresolved.

The next independent check is shared-process execution:

```bash
.venv/bin/python3 -u scripts/check_demo_shared_gpu.py
```

Copy that standalone script into the lab package's scripts directory first.
It requires the existing GPU reports, including `fc-siam-runtime-fix.json`, and
compares the same frozen models/fixtures with their isolated candidate-runtime
outputs. It loads all four models together, interleaves inference and records
resident/peak GPU allocation and runtime flags. It requires the same GPU and
Torch version as the isolated reference reports. It neither relaxes historical
parity nor invokes Gradio or a VLM. A successful result permits proceeding to
the shared Gradio endpoint/SSH-tunnel check; ZeroGPU remains a separate pilot.

## Shared-process result and private browser GPU test

The user supplied the full shared-process report: all 16 comparisons passed with
zero score error against isolated candidate-runtime outputs. All four models
remain resident. Allocated residency was 0.793 GiB; peak allocation was 7.817 GiB
and peak reservation 8.002 GiB on the RTX 4080. After each model's first inference,
mean forward times were DINO 0.521 s, FC-Siam 0.036 s, SigLIP 0.125 s and SAM2
0.036 s. These are four-pair observations, excluding transfer, queueing and most
web overhead, not an end-to-end latency benchmark. Historical SigLIP/SAM2 parity
remains unresolved. The pasted full report is retained locally as
outputs/demo/shared-gpu-check-received.json.

Run the private CUDA Gradio service from the lab package directory:

```bash
cd "/virtual/.cache/$USER/csc490/regression-lens-gpu-check"
nohup env -u OPENROUTER_API_KEY -u DEMO_ACCESS_CODE OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 \
  .venv/bin/python3 -u -m regression_lens.demo --runtime local --device cuda \
  --manifest outputs/demo/models/manifest.json --port 7860 \
  > gpu-api.log 2>&1 &
tail -f gpu-api.log
```

This binds to lab loopback; it does not publish a public Gradio share. Paid Kimi
credentials are removed for this process so the detector/API test cannot bill.
Once the local URL is printed, a new Windows PowerShell terminal can forward it:

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 7861:127.0.0.1:7860 ansar136@dh2020pc21.utm.utoronto.ca
```

Keep the tunnel terminal open. The separate frontend preview at
http://127.0.0.1:5174 uses VITE_GRADIO_URL=http://127.0.0.1:7861. The ordinary
port-5173 preview can continue using its CPU backend on 7860. To start this GPU
preview manually from apps/web:

```powershell
$env:VITE_GRADIO_URL = "http://127.0.0.1:7861"
npx vite --host 127.0.0.1 --port 5174 --strictPort
```

At /playground, connect and confirm the device reads cuda. Upload a pair and
run all four selected models. Check progressive results, overlays and report
export; run a second pair to check session/cached-model behavior. An API or
browser pass is still required here. Then proceed to the separate ZeroGPU pilot
once hosting permissions and eligibility are resolved.

## Browser GPU acceptance: completed

A live SSH tunnel exposed the lab Gradio service on local port 7861. Its API
reported CUDA, all four selected models available, and verification disabled.
The opt-in Playwright GPU suite processed two distinct real pairs (identical
control followed by a changed pair), yielding eight live CUDA predictions through
the actual browser/Gradio-client upload path. Exported scores (1e-5 tolerance),
boxes, points, types and threshold decisions matched the shared-process references.
This establishes browser/API agreement with the candidate runtime, not historical
SigLIP/SAM2 benchmark reproduction.

The suite also checked progressive DOM results, second-pair session/cache reuse,
invalid-width rejection and recovery, four-panel overlays, JSON download and
annotated PNG download at the original 1280x800 resolution. The width test exposed
a generic Gradio error message; local format/dimension validation now provides
specific feedback before upload, while server checks remain enforced.
Kimi stayed disabled. No paid call or new model training occurred.

Evidence is preserved locally under outputs/demo/browser-gpu-acceptance:
acceptance.json, two raw exported JSON reports, two GUI screenshots and two
annotated PNGs. These generated images and reports remain ignored by Git.
Frontend unit tests and production build passed; the research, replay and mobile
browser checks also passed. Tests requiring the separate empty-weight backend
and optional DINO-only mode were skipped in this configuration.

Repeat the live GPU suite from apps/web with the server and tunnel running:

```powershell
$env:DEMO_GPU_BROWSER_TEST = "1"
npx playwright test e2e/gpu-playground.spec.ts
```

The suite selects the port-5174 frontend wired to the port-7861 tunnel and checks
that the device really is CUDA before running. It requires local frozen fixture
images and the previously received shared-process GPU report. It uses the
existing thresholds/tolerances and performs no paid verification.

## Optional Kimi GUI check

The next check uses at most two paid POST attempts. A persistent ledger reserves
each attempt before submission, including failed requests; application restart
does not reset it. Repeated identical requests use the one-hour in-memory cache.
Ten backend tests pass, including provider-cap enforcement, cached requests and
persistent attempt accounting. No live paid GUI call has been made yet.

The private `outputs/demo/kimi-gui-test.zip` contains two backend updates, a
checksum-validating patch installer and a launcher. It includes a private demo
access code, but no provider key. Do not commit or distribute this package.
The installer backs up originals and updates only their package-receipt hashes.
The launcher uses port 7862, preserving the detector-only service on 7860.

Create a dedicated OpenRouter key with a cumulative US$0.10 limit and no reset.
Enter it only at the launcher's hidden lab-terminal prompt. Backend requests
check the provider key limit before paid submission. The two-attempt limit is
for this single-process lab test; it is not a multi-worker billing mechanism.
The frozen prompt, provider and token limit remain unchanged. A provider rejection
or budget exhaustion can prevent completion; do not increase the cap to retry.

From local PowerShell at the repository root:

```powershell
$LabHost = "ansar136@dh2020pc21.utm.utoronto.ca"
$RemoteRoot = "/virtual/.cache/ansar136/csc490"
scp .\outputs\demo\kimi-gui-test.zip "${LabHost}:$RemoteRoot/"
```

In the lab terminal:

```bash
export LAB_ROOT="/virtual/.cache/$USER/csc490"
cd "$LAB_ROOT/regression-lens-gpu-check"
python3 -m zipfile -e "$LAB_ROOT/kimi-gui-test.zip" "$LAB_ROOT/kimi-gui-test-patch"
python3 "$LAB_ROOT/kimi-gui-test-patch/apply_patch.py"
bash scripts/start_demo_kimi_test.sh
tail -f outputs/demo/kimi-test-server.log
```

After the service starts, stop the existing local SSH tunnel with Ctrl+C and
replace it with this command in the same PowerShell window:

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 7861:127.0.0.1:7862 ansar136@dh2020pc21.utm.utoronto.ca
```

Leave the tunnel open. The port-5174 frontend now reaches the opt-in test server.
The planned acceptance check covers two distinct proposals, a cache repeat,
invalid-code feedback, preservation of detector results and JSON explanation
export. The two paid calls remain pending credential setup and execution.

The first live browser attempt reached the Kimi-enabled CUDA service and passed
invalid-access-code rejection while preserving the detector result. The valid-code
attempt stopped at the provider key metadata check: its cumulative limit, reset
schedule or remaining credit did not satisfy the US$0.10 test configuration.
This check occurs before attempt reservation and the paid inference POST; no paid
completion was requested. Explanation, cache and call-cap browser acceptance remain
pending. The application correctly showed the budget rejection in the GUI.

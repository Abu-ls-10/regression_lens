# Regression Lens research application

The frontend provides Overview, Live Playground, Benchmark Explorer and Research.
The backend provides real image-only adapters for DINOv2 B, FC-Siam-diff, SigLIP
and SAM2 B. It never substitutes prerecorded output for live model inference.

## Current readiness

Next action: [collect and install the selected model bundles](demo-model-handoff.md).

The committed checkpoint manifest intentionally has null paths. The selected
DINO checkpoint is now installed locally under ignored outputs/demo/models; the
other three checkpoints remain pending. A fresh checkout still reports missing
weights until bundles are installed.
GPU/ZeroGPU parity, latency and memory checks are pending real checkpoint bundles.
FC-Siam public hosting permission and ZeroGPU account eligibility remain unresolved.
Hosted capture is disabled. These are release gates, not completed validations.

The local replay builder can currently import complete DINO records and FC-Siam
base predictions. SigLIP/SAM2 per-case outputs and FC-Siam language/judge records
must be supplied. The UI distinguishes those absences from negative predictions.

## Local frontend

```powershell
cd apps/web
npm ci
npm run dev
```

The public backend configuration is `VITE_GRADIO_URL` (default localhost:7860).
Never place a personal token or OpenRouter key in a VITE variable. The frontend
is usable for research/recorded exploration when the backend is unavailable. Public aggregate charts are bundled separately
from private screenshot artifacts; CI checks their agreement with the canonical
report.

## Backend environment

Use a separate environment. Install the appropriate CPU/CUDA PyTorch build for
the host before the demo extra. On the lab always use `python3`:

```bash
python3 -m venv apps/inference/.venv
source apps/inference/.venv/bin/activate
python3 -m pip install -e '.[demo]'
python3 -m regression_lens.demo --runtime local --device auto
```

On Windows invoke `apps/inference/.venv/Scripts/python.exe` instead. The dependency
candidate is PyTorch 2.8/torchvision .23, Transformers 4.57.6, timm 1.0.22 and
Gradio 6.12.0. ZeroGPU compatibility still needs the real Space pilot. Preserve the
existing research environment. The candidate pins spaces 0.53.0 and Hub 0.36.2.
Gradio releases requiring Hub 1.x conflict with the preserved Transformers 4.57.6 environment.

Copy `configs/demo.models.json` to an ignored local directory and set
`DEMO_MODEL_MANIFEST` to it. Preserve the exact frozen SHA256 and threshold values.
Paths may be absolute or relative to that local manifest.

| Model / owner | Files needed |
|---|---|
| DINO / Abuzar | selected step_2000.pt, adjacent config.json and complete.json |
| FC-Siam / Dev | ckpt_best.pt, run config.json, exact 13-label OPS ordering |
| SigLIP / Abdullah | selected model.pt trainable state, run config.json; pinned backbone loaded separately |
| SAM2 / Zehao | sam2_B state dict; matching timm version and reference predictions |

FC-Siam accepts the selected native whole-page prediction path used with
diff_squares/random_squares training configuration. It does not implement new
training-mode interpretations. Notebook inference functions are AST-extracted
into a fixed source string, with a test asserting equivalence to their original
definitions; no notebook or dataset setup executes in the app. SAM2's class is
similarly extracted, and its top-tile/common-height behavior is retained.

After collecting real fixtures, run:

```bash
python3 scripts/check_demo_parity.py --manifest /path/manifest.json --model dino --fixtures /path/parity.jsonl --device cuda
```

Each JSONL fixture has expected/actual image paths and a saved prediction. Run
for all four models on the lab and ZeroGPU. Scores have a declared tolerance;
classes, decisions and geometry must agree. Do not widen tolerance to mask a
recipe difference. Record CPU/GPU precision differences rather than claiming
identical hardware results. The response's `parity_verified` remains false
until formal release evidence is added.

## Recorded bundle

```bash
python3 scripts/build_demo_bundle.py --dataset /path/diffspot-v1
```

The generated images/catalog under the frontend public demo folder are ignored.
No model or paid API call runs. Supply `--sources sources.json` with each model ID
mapped to base, verification and judged JSONL paths. Use `--require-complete` for
the public four-model release; it refuses missing records. The collection uses the original smoke-selection function and ordering:
44 stratified cases, seed 490. All aggregate figures come from the canonical
full-benchmark JSON. Upstream license is copied alongside the curated images.

Publish the approved bundle to a versioned artifact host/Hub repo and install it
during the frontend build. Do not add the full dataset or generated screenshots
to Git. The default CI build deliberately contains no private artifact bundle.

## Optional Kimi

Set server-side OPENROUTER_API_KEY and DEMO_ACCESS_CODE. Use a dedicated key with
a provider-maintained cumulative limit, at most DEMO_MAX_KEY_LIMIT_USD (default
US$5). The key itself is never returned. Calls require explicit UI opt-in and
selection of a completed region. The service checks the provider's remaining
limit, caches identical payloads for an hour, serializes requests and enforces
three calls/minute/session. Auto-reset spending limits are refused. No automatic paid test is performed. The existing
prompt, overview/crop preparation, provider pin and thinking-off settings remain.

Model loading and detector-only calls never access an OpenRouter key. Kimi
failure/rejection never removes detector evidence. There is no live judge because
uploaded images have no supplied ground truth.

## ZeroGPU and deployment

Create a free eligible Gradio ZeroGPU Space only after checking account access.
Do not use a Docker Space for ZeroGPU. Start with sdk_version 6.12.0 and Python
3.10.13, then validate the entire candidate environment on the actual host.
Import spaces before torch; the service preloads configured models at startup
under emulated CUDA. A single shared GPU queue executes one model per call.
Frontend calls go directly to the Space, respecting visitor quotas. Never proxy
visitors through the owner's personal token. Native Space UI is a debug fallback.

For private artifact download, set DEMO_HUB_REPO, an immutable DEMO_HUB_REVISION,
and a read-only HF_MODEL_READ_TOKEN in Space secrets. The repository must contain
manifest.json and its checkpoint/config files with relative paths. These credentials
are for loading weights, not forwarding visitor GPU requests.

`scripts/package_demo_space.py` prepares a reviewable Space directory and requires
a permission record with public_hosting_grant and source fields. It never uploads
or provisions a service. Set FC_SIAM_PUBLIC_PERMISSION=confirmed only after the
documented grant is established. Preserve all upstream attribution/conditions.

Use the public Gradio API through its official client; no browser credentials
or private tokens are needed for detector calls. Validate cross-origin uploads
on the final frontend origin. Deploy the frontend on Vercel Hobby with root
apps/web, build npm run build, output dist; the included rewrite
supports direct routes. Render static hosting is an alternative if the team
repository cannot use Hobby. Configure artifact download before the build.
Do not purchase plans, GPU upgrades, credits or a database automatically.

## Release checks

- Real weights load with matching hashes and all four fixtures pass.
- Individual and sequential ZeroGPU runs: host RAM, VRAM, cold/warm latency,
  allocation duration, queue and quota behavior recorded.
- Cross-origin file upload, session identity, progression and error behavior pass.
- All selected replay cases have complete genuine artifacts and upstream notices.
- FC-Siam public permission and team checkpoint-sharing consent recorded.
- Run frontend build/tests, Python tests, and an actual browser walkthrough.
- Never claim all-four production readiness while external gates remain open.

## Local validation record (2026-12-04)

Verified in this checkout: 169 Python tests passed (one local-dataset-dependent
test skipped), 3 frontend unit tests passed, and 4 browser checks passed:

- Production TypeScript/Vite build; frontend unit tests.
- Browser walkthrough of navigation, replay, geometry overlays, alpha blending,
  four-panel comparison, mobile layout and reduced-motion settings.
- Real cross-origin browser file uploads through the official Gradio JS client
  to the local Gradio 6.12.0 service. Pair preparation, identity pixel readout and
  explicit missing-checkpoint responses work. This is API integration evidence,
  not trained-model parity evidence.
- Python contract/regression checks, session ownership/expiry, invalid geometry,
  exact extracted FC-Siam inference definitions, and mocked verification budget
  and cache behavior. No paid request was made.
- Forty-four real local DiffSpot cases prepared with recorded DINO and FC-Siam
  detections. SigLIP/SAM2 per-case records and peer language records are absent.

The four real trained adapters cannot be exercised without their selected weights.
GPU latency, VRAM, all-four sequential execution, ZeroGPU behavior and hosted
cross-origin requests remain unverified. Website capture is intentionally disabled.
No cloud resource has been created and no trained checkpoint has been published.

Frontend browser checks run with `npm run test:e2e`. They use installed Edge on
Windows and Chromium in CI. To include the local backend upload test, start the
backend first and set `DEMO_LIVE_TEST=1`. CI runs the offline cases independently.
The replay interaction test gracefully handles a checkout without the private
bundle; install the bundle to test its overlays and filters.

## Deployment references and remaining feasibility checks

The [official ZeroGPU documentation](https://huggingface.co/docs/hub/spaces-zerogpu)
currently lists Gradio, PyTorch 2.8 and Python 3.10.13 among the supported choices.
It prescribes startup CUDA placement and GPU-decorated execution; these platform
requirements informed the service design. Account eligibility and actual model
compatibility still require a Space pilot. Free personal hosting currently requires
an account in good standing with a verified email and sufficient account age.

[Vercel Hobby](https://vercel.com/docs/plans/hobby) is intended for personal,
non-commercial projects. Confirm repository/team eligibility before connecting
it; a Render static site or a local presentation is an alternative. The static
frontend does not host PyTorch. Prefer local inference for the pilot until all
four recipes pass parity; a CPU Gradio host is a functional fallback with latency
to measure. A paid GPU is a separate decision requiring approval.

Prepare public release in this order: collect checkpoint/config bundles and
permission evidence, pass all four parity checks locally, pilot all four on
ZeroGPU, complete replay records, then connect the approved frontend build.
Never replace a failing live adapter with recorded output.

## Gradio API contract

All endpoints return a JSON object as their first output. The browser uses one
Gradio client session throughout; pair and prediction IDs belong to that session.

| Endpoint | Inputs | Output |
|---|---|---|
| `/capabilities` | none | runtime, device, four availability records, optional verification availability |
| `/prepare_pair` | two Gradio file uploads | pair_id, native sizes, changed-pixel fraction |
| `/predict_one` | pair_id, model_id | prediction_id, score, frozen threshold, detected, box, point, optional type, provenance |
| `/verify_one` | pair_id, prediction_id, access code | called, decision, description, cache status, optional usage |

Model IDs are `dino`, `fc_siam_diff`, `siglip`, `sam2`. Coordinates are original
pixels: box `[x, y, width, height]`, point `[x, y]`. Null regions/types stay null.
Different heights use the original recipe for each family; widths must match.
No annotation, mutation label or target box is accepted by a live endpoint.
Server elapsed time includes a cold model load and excludes browser queueing.
Image pairs expire after one hour, with a maximum of 32 retained pairs. Result
retention is bounded to 512 entries. Gradio upload-cache cleanup runs periodically.

Kimi may inspect any returned proposal, including a below-threshold one, matching
the recorded Test 2 policy. It is not a new calibrated detector score. JSON exports
retain detector evidence alongside verification; PNG exports draw detector
proposals on the actual image and omit hidden ground truth.

## DINO installation and real inference (2026-12-04)

The downloaded DINO ZIP matched its checksum; the contained selected checkpoint
matched the frozen ad9dd9a4... fingerprint. The local backend was restarted with
outputs/demo/models/manifest.json. The optional DEMO_DINO_TEST browser check
successfully uploaded a real saved pair and rendered the detector score and box,
with Kimi disabled. Its initial 150-second wait expired during CPU computation;
the rerun with a longer CPU deadline passed. DEMO_INFERENCE_TIMEOUT_MS controls
this optional test deadline and never changes scoring tolerances.

The four-case CPU parity report is outputs/demo/parity-reports/dino-cpu.json.
All detection decisions, boxes and points matched exactly. Three scores met the
1e-5 tolerance; sample 00365868-05de-44f0-8476-e9491841991c produced 0.9577226043
versus the recorded CUDA score 0.9577010870 (absolute error 2.15173e-5).
The report correctly remains failed. No tolerance or prediction recipe was changed.
Cross-device arithmetic is a possible explanation, requiring a matched GPU check.

Observed CPU inference was 122-243 seconds per 1280x800 pair (15 windows), with
some concurrent test execution. These are local observations, not a dedicated
latency benchmark. The real browser test took approximately 4.2 minutes. GPU
latency and ZeroGPU compatibility remain unmeasured. The live response retains
parity_verified=false; a successful browser test does not establish full parity.

# Regression Lens research application

The frontend provides Overview, Live Playground, Benchmark Explorer and Research.
The backend provides real image-only adapters for DINOv2 B, FC-Siam-diff, SigLIP
and SAM2 B. It never substitutes prerecorded output for live model inference.

## Current readiness

The private RTX 4080 service passed shared-process checking (16/16 comparisons)
and live browser checking (eight predictions across two pairs). DINO and FC-Siam
match their four historical fixtures. SigLIP and SAM2 match their original
exporters exactly in the candidate runtime, but still differ from historical
recorded outputs. This distinction remains visible; `parity_verified` is false.
See [GPU evidence and lab commands](demo-gpu-verification.md).

All four selected checkpoints are installed locally under ignored outputs/demo/models.
The committed manifest intentionally has null paths; fresh checkouts require
artifact installation. ZeroGPU startup, allocation and hosted-browser behavior
remain untested. The Kimi browser test reached the enabled service and correctly
refused a key that failed its US$0.10 budget guard; no paid completion was requested.
FC-Siam public hosting permission and ZeroGPU account eligibility remain unresolved.
Hosted capture is disabled. These are release gates, not completed validations.

The local replay builder imports complete DINO, SigLIP and SAM2 records plus
FC-Siam base predictions. FC-Siam language/judge records remain pending. The UI distinguishes those absences from negative predictions.

## Local frontend

```powershell
cd apps/web
npm ci
npm run dev
```

The public backend configuration is `VITE_GRADIO_URL` (default localhost:7860).
The localhost default applies only to development. Production builds without
an explicit endpoint provide research pages and charts, and explain that live
inference is unconfigured when a connection is attempted. They never connect
to a visitor's localhost automatically. See apps/web/.env.example.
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

Source preparation can proceed before those external steps with `--private-preview`.
This creates an explicitly unapproved, source-only inspection directory; it does
not bypass the public-package permission check or the runtime FC-Siam gate.
The package excludes generated Python metadata, checkpoints, datasets and local
environments. Only the frozen demo manifest and shared Kimi prompt are copied
from configs. No Space, artifact repository or frontend deployment is created.

Prepare a fresh source preview from the repository root:

```powershell
apps\inference\.venv\Scripts\python.exe scripts/package_demo_space.py --private-preview --out outputs/demo/deployment/space-preview
```

Build the frontend from apps/web using `npm run build`. To bind a future build
to an approved Space, set VITE_GRADIO_URL to its public HTTPS *.hf.space URL
before building; never use the local SSH tunnel URL for a public deployment.
Without that setting the build remains a research-only preview. Then package
it from the repository root:

```powershell
apps\inference\.venv\Scripts\python.exe scripts/package_demo_frontend.py --out outputs/demo/deployment/research-frontend.zip
```

The frontend ZIP contains the built index, JavaScript/CSS assets, SPA routing
configuration and a file-hash receipt. It deliberately excludes public/demo,
including private replay screenshots and per-case records, even when those
files exist in the local Vite build. Benchmark aggregate charts remain bundled.
Recorded case exploration displays its missing-bundle state until an approved
replay artifact is installed separately. A checksum sidecar accompanies the ZIP.

For the hosting pilot, first confirm ZeroGPU availability in the account, then
resolve the model-sharing/FC-Siam permission record. Prepare the public source
package with the real record, install private model artifacts via an immutable
Hub revision and read-only secret, and leave paid verification disabled. Test
model readiness, two successive image pairs, quota/queue behavior and exported
coordinates on the actual Space. Finally build the frontend against that HTTPS
endpoint and validate cross-origin upload from its deployed origin. Public
publication and the actual host pilot are still pending.

Deployment-preparation validation (2026-12-05): 27 Python tests and five frontend
unit tests pass; the TypeScript/Vite production build succeeds. The prepared
research-frontend.zip was extracted and served locally for an actual production
browser check. Direct navigation to Overview, Research and Benchmark Explorer
passed, the excluded replay bundle produced its explicit missing-data state,
and attempting an unconfigured live connection made no request to local model
ports 7860/7861. The Playground message and screenshot were retained under
outputs/demo/deployment with static-acceptance.json. This is local static-package
validation, not a claim about Vercel or ZeroGPU. Both prepared ZIPs have SHA256
sidecars; backend-source-preview.zip is source-only and not approved for publication.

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

## SigLIP installation and recorded replay (2026-12-05)

The supplied clip-20261205T173420Z-1-001.zip contains siglip.zip and
siglip-records.zip. Both supplied archive checksums and all internal record hashes
match. The selected checkpoint matches the frozen 6e4cbff8... fingerprint; the
run configuration was copied unchanged. The pinned public backbone is cached
under outputs/demo/backbone_cache. The app entry point and parity CLI default to
that ignored cache, while respecting an explicit HF_HUB_CACHE override.

All four record files contain 4,400 entries. The judge records credit 1,197
changed pairs and 500 controls, matching the committed aggregate report.
The 44-case replay now has complete SigLIP predictions, verification descriptions
and judge outcomes; its browser interaction check passed. No paid VLM call ran.

Four local CPU compatibility cases completed using the installed checkpoint.
All threshold decisions, operator predictions and points match. Two cases match
fully. One changed score differs by 0.00214225, with its box width changing from
933.333 to 1040 pixels. A second box changes from y=306.667, height=80 to
y=293.333, height=93.333. The report remains failed at
outputs/demo/parity-reports/siglip-cpu.json; no tolerance or recipe was altered.

The original GPU runner uses bfloat16 autocast; CPU execution uses float32.
The supplied config records training with PyTorch 2.11.0, whereas the candidate
app runtime is 2.8.0. These are compatibility considerations, not established
causes of the differences. A matched GPU check is required before claiming
reproduction. CPU forwards took approximately 59-96 seconds per 1280x800 pair;
these are local observations, not a dedicated latency benchmark. The backend
now discovers both installed model bundles; FC-Siam and SAM2 weights are pending.

## Selected SAM2 B import (2026-12-05)

Only sam2_B_team.pt was retained from the supplied checkpoints archive: its
SHA256 is the frozen 69796701... fingerprint. basic_sam2_B.pt has a different
fingerprint. ConvNeXt checkpoints, preliminary runs, pilot outputs, duplicate
records, review HTML and the bundled full dataset ZIP were not extracted.

Selected base predictions, full verification, official text predictions, judge
outputs and compact provenance/metrics were imported under outputs/demo/records/sam2.
The six artifact hashes recorded by the supplied Test 2 metrics match the imported
files. Each primary JSONL has 4,400 records; judge counts are 959 credited changes
and 500 correct controls, matching the committed report. Original archives were
preserved. No training, API judging or paid VLM call was performed.

All 44 replay cases now have base predictions from all four model families.
DINO, SigLIP and SAM2 also have verification and judge records. The replay browser
check and 20 artifact/API contract tests passed after import. Only FC-Siam's
checkpoint and language-stage records are still missing.

The selected SAM2 adapter loaded and processed the same four CPU fixtures used
for the other tracks. All decisions, boxes and points match. All four scores
exceed the 1e-5 tolerance; the maximum absolute error is 0.000326097. CPU forwards
took 10.7-12.4 seconds per pair. The report remains failed at
outputs/demo/parity-reports/sam2-cpu.json. Original GPU autocast and CPU float32
execution differ, but numerical reproduction requires a matched GPU check;
no tolerance or frozen recipe was changed. The local backend was restarted with
all three supplied checkpoints installed.

## FC-Siam installation (2026-12-05)

The supplied fc_siam_diff.zip contains the exact frozen 1ab65e60... checkpoint,
original configuration and original ordered 13-operator list. Bundle hashes
verified and installation preserved the existing three model entries. All four
selected weights are now installed locally. The ZIP contains no language-stage
records; FC-Siam Kimi verification and judge JSONL are still needed for replay.

All four CPU fixtures completed, with matching detection decisions and boxes.
Scores differ by up to 0.000310719 on changed pairs. One point differs, and the
zero-score no-change pair returns a different operator label. Its gated operator
votes are all zero; CPU/GPU top-k tie behavior is a plausible explanation for that
control label, not a measured classification error on a changed pair. Matched
GPU checking remains necessary. No scoring rule, tolerance or benchmark output
was changed. The report remains failed at
outputs/demo/parity-reports/fc_siam_diff-cpu.json. CPU forwards took 2.7-3.4 seconds
per pair in this check. The backend was restarted with all four supplied bundles.
Public FC-Siam hosting permission remains unresolved; local installation is not
a public redistribution grant.

## Follow-up GPU differences and FC runtime correction

User-supplied RTX 4080 results report DINO 4/4, FC-Siam 2/4, SigLIP 2/4 and
SAM2 1/4 strict matches. All detection decisions, types and points match on
these four GPU fixtures. FC-Siam score errors are 1.71661e-5 and 1.15633e-5.
SigLIP's first failing score differs by 0.00388664, with box width increasing
106.667 pixels; the second box extends one 13.333-pixel patch row upward.
Two supplied SAM2 score errors are 0.000148237 and 0.000102758.

Inspection found the original FC notebook setup explicitly enables cuDNN
benchmarking, omitted by the adapter. The adapter now restores that setting
around its forward call and restores the previous process flag afterward.
This is a source-backed recipe correction, not a tolerance change. Its effect
on GPU parity remains untested. A small private patch at
outputs/demo/fc-runtime-fix.zip validates the old adapter fingerprint, saves
backups and updates only the adapter entry in the transfer receipt. Its apply
and repeat-apply behavior were tested locally. SigLIP/SAM2 numerical differences
still require matched original-runtime investigation. No benchmark result changed.

### FC-Siam runtime correction: GPU result

The user supplied the full RTX 4080 rerun after enabling the original notebook's
cuDNN benchmark setting. All four cases pass the unchanged 1e-5 score tolerance;
boxes, points and types match exactly. The pasted JSON was imported under
outputs/demo/parity-reports/fc-siam-runtime-fix-gpu-received.json and checked
against the local fixture hashes and saved outputs. This resolves the observed
FC-Siam mismatch on this sample, without relaxing the checker.

Reported model loading was 0.668 seconds; the first forward was 0.491 seconds,
and subsequent forwards were 0.039-0.066 seconds. Peak PyTorch allocation was
7.02 GiB (reserved 7.14 GiB) over loading and inference; autotuning workspace
was not measured separately.
These are one-process sample observations. Combined model residency, independent
repetition and ZeroGPU remain unverified. SigLIP and SAM2 checks remain failed;
the old aggregate summary is historical and is not overwritten as an all-pass run.

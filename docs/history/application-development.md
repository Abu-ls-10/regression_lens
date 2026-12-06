# Application development and deployment history

Historical staging notes follow. Use [the current application guide](../application/webapp.md) for deployment settings.

# Regression Lens research application

## Deployed benchmark examples and site assets

The Benchmark explorer loads a pinned public Hugging Face catalog by default.
Its 14 examples cover all 13 DiffSpot mutation types and one identical control.
Changed examples cycle through easy, medium and hard difficulty in alphabetical
operator order, independently of detector scores. Full-benchmark charts retain
the original 4,400-pair results. Per-case FC-Siam Kimi records remain unavailable.

The replay catalog and original PNGs are hosted in
[RegressionLens-demo](https://huggingface.co/datasets/Abu-ls-10/RegressionLens-demo),
with the original MIT notice. Dataset files stay outside Git. An optional
`VITE_REPLAY_URL` overrides the catalog for another deployment. No token is
needed to load the published examples. The bundled replay is approximately 2 MB,
and the browser loads images as cases are selected.

Vite copies only `apps/web/public/site` into production builds. This directory
contains the favicon, app icons, manifest and social preview image. Vercel's
production domain supplies absolute social-image URLs at build time when system
environment variables are available. The site title follows the current view.

## Public release candidate

The project owner approved including FC-Siam for this deployment on 2026-12-05.
The new release uses the existing Space and all four frozen tracks. Generate
that package with `--public-detectors --public-fc-siam`, and pass `--fc-siam`
to `scripts/check_demo_public.py` when testing it. The capability controls allow
FC-Siam when the server advertises it. The three-model instructions below apply
to a deployment that omits FC-Siam.

The public frontend uses a direct HTTPS Gradio endpoint set through
`VITE_GRADIO_URL`. The existing `Abu-ls-10/RegressionLens` Space uses Protected
visibility, which exposes the running app and restricts repository access. A
signed-out visitor reached the API, but the first live inference call was
limited by ZeroGPU's anonymous quota. The Hugging Face Space page supports
signed-in use with the visitor's own quota.
[Space visibility](https://huggingface.co/docs/hub/spaces-overview#space-visibility)
[ZeroGPU API authentication](https://huggingface.co/docs/hub/spaces-api-endpoints)

Stage the public detector package from the repository root:

```powershell
apps\inference\.venv\Scripts\python.exe scripts/prepare_demo_space_pilot.py --public-detectors --out outputs/demo/deployment/public-detector-candidate
```

Review what will be shared before uploading the package. The default candidate
contains the selected DINO, SigLIP and SAM2 checkpoints. FC-Siam remains in the
aggregate results, with a Benchmark link from the Playground. Its upstream
implementation and checkpoint are excluded
from this release. Run one test pair on the public Space from the deployed
frontend before sharing the live URL. Check successful uploads, inference,
expiry feedback and visitor quota or queue errors.

In browsers that support tab capture over HTTPS, visitors can open a website,
choose its tab in the browser's share dialog, and review the captured frame.
Their viewport should match the expected image width. The existing upload option
works when tab capture is unavailable. The server does not navigate to the page.
The optional owner-only automatic Playwright URL mode remains in local development.

For invited Kimi access, use a separate capped OpenRouter key and configure
`OPENROUTER_API_KEY`, `DEMO_ENABLE_SPONSORED_KIMI=1`, a generated
`DEMO_ACCESS_CODE` with at least 12 characters excluding hyphens, and
`DEMO_VERIFICATION_LEDGER` at
the root of a read-write bucket mount. The backend checks the mount before
reserving a paid attempt. Configure total, session and minute allowances with the
existing budget variables. Share only the invitation code. Treat this as a
shared demo allowance rather than an account-based quota. With no sponsor
configuration, visitors can still see the benchmark's recorded Kimi scores.

The Protected Space uses `regression-lens-usage` as a private volume mounted at
`/data`. Keep the provider key and invitation code in Space secrets. The issued
invite is in the ignored local `outputs/demo/hosted-kimi-access-code.txt`.
It uses three groups of four randomly generated letters and digits. Lowercase
and omitted hyphens are accepted. The hosted ledger is capped at 50 lifetime
attempts, with four per session and four per rolling minute across the Space.
The independent local ledger uses the same US$10 provider ceiling.
Use `--fc-siam --sponsored-kimi` with `scripts/check_demo_public.py` to verify
the advertised models and invitation requirement without spending on Kimi.

A production Vite build excludes the entire local public/demo directory.
To share approved replay cases, provide a JSON list of approved case IDs and
package the built frontend with the existing frozen replay catalog:

```powershell
apps\inference\.venv\Scripts\python.exe scripts/package_demo_frontend.py --out outputs/demo/deployment/public-showcase-replay.zip --replay apps/web/public/demo --approved-cases path/to/approved-cases.json
```

The exporter ships the selected images and evidence, checks the catalog image
hashes, and includes the upstream notice. Without the optional arguments it
produces an aggregate-results build. FC-Siam's per-case Kimi and judge files
are still needed for its recorded explanations.

### Launch handoff

The staged `outputs/demo/deployment/regression-lens-live-space` directory is the
root of a separate Space. Use a new Gradio Space with ZeroGPU, for example
`Abu-ls-10/RegressionLens-Live`. Protected visibility on the existing PRO
account allows visitor access to the running app while keeping the repository
private to the owner and collaborators. See [Space visibility](https://huggingface.co/docs/hub/spaces-overview#space-visibility).
Upload the folder contents, preserving the tree. An upload scoped to the new
Space can use:

```powershell
.\apps\inference\.venv\Scripts\hf.exe upload Abu-ls-10/RegressionLens-Live .\outputs\demo\deployment\regression-lens-live-space . --repo-type space
```

Once the Space runs, check its direct `.hf.space` URL with
`scripts/check_demo_public.py`. The checker uses no owner authentication and
expects three live models, with sponsored verification disabled for launch.
Pass `--expected` and `--actual` with a shareable screenshot pair to test actual
inference on all three models. It checks the checkpoint fingerprints and
thresholds returned with the live predictions.

In Vercel, use root directory `apps/web` and set `VITE_GRADIO_URL` to the direct
HTTPS Space URL. The included config sets the build command, output directory
and SPA routing. Verify the deployment through a signed-out browser with
Overview, Research, Benchmark and Playground direct links. Run a live image pair
from the deployed frontend, try a tab capture and inspect a downloaded report.
The static release ZIP can also run as an aggregate-results showcase before an
inference URL is configured. [Vite deployment on Vercel](https://vercel.com/docs/frameworks/frontend/vite)

The frontend provides Overview, Live Playground, Benchmark Explorer and Research.
The backend provides real image-only adapters for DINOv2 B, FC-Siam-diff, SigLIP
and SAM2 B. It never substitutes prerecorded output for live model inference.

## Current readiness

The private RTX 4080 service passed shared-process checking (16/16 comparisons)
and live browser checking (eight predictions across two pairs). DINO and FC-Siam
match their four historical fixtures. SigLIP and SAM2 match their original
exporters exactly in the candidate runtime, but still differ from historical
recorded outputs. This distinction remains visible; `parity_verified` is false.
See [GPU evidence and lab commands](../application/demo-gpu-verification.md).

All four selected checkpoints are installed locally under ignored outputs/demo/models.
The committed manifest intentionally has null paths; fresh checkouts require
artifact installation. ZeroGPU startup, allocation and hosted-browser behavior
remain untested. The Kimi browser test reached the enabled service and correctly
refused a key that failed its US$0.10 budget guard; no paid completion was requested.
ZeroGPU account eligibility and private hosted inference are confirmed. FC-Siam's
upstream public-release licensing question remains unresolved; it does not block
the explicitly scoped private pilot described below.
Hosted capture is disabled. These are release gates, not completed validations.

The local replay builder imports complete DINO, SigLIP and SAM2 records plus
FC-Siam base predictions. FC-Siam language/judge records remain pending. The UI distinguishes those absences from negative predictions.

FC-Siam completed the full Kimi benchmark. Its aggregate scores are available in
the explorer even when individual explanations are missing from the replay
catalog. The available FC-Siam ZIP contains the detector checkpoint bundle.
To add the original per-case evidence, place `kimi/verification.jsonl` and
`judged.jsonl` under `outputs/demo/records/fc_siam_diff/`, or specify both paths
in `--sources`. The builder compares each file with the hash in the frozen
FC-Siam Test 2 metrics before importing it. Rebuild using the existing 44-case
selection, with no new Kimi requests. A case without a proposed box is shown as
skipping verification. A case with a box and a missing receipt is marked as
lacking a recorded explanation.

The overview introduces the task with two illustrated examples and links to
the live playground and saved benchmark. The research page explains the data,
team contributions and limits of each evaluation measure. The benchmark exposes
four metric views and recorded cases. These routes use separate React components
with shared result and screenshot comparison views.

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

Private pilot preparation is available separately from the source-only preview:

```powershell
apps\inference\.venv\Scripts\python.exe scripts/prepare_demo_space_pilot.py --out outputs/demo/deployment/dino-zerogpu-pilot
```

It defaults to DINO, verifies its frozen checkpoint hash, places the configuration
and completion record beside it, and points app.py at the pilot manifest. Other
models remain unavailable rather than receiving placeholder predictions. It can
stage additional tracks through --models, including FC-Siam for the explicitly
private pilot. The public release gate remains. This command never
uploads anything. Use a fresh output directory for each preparation.

The private Space Abu-ls-10/RegressionLens was inspected successfully, but the
initial upload was refused with HTTP 403. Refresh local authentication with a
Hugging Face token having write permission for that Space before retrying. Keep
the Space private; Kimi secrets are not required for detector hosting validation.

### Private ZeroGPU deployment result (2026-12-05)

Write authentication was refreshed and the pilot was uploaded successfully. The
first build exposed the platform's dependency-first installation: `-e .[demo]`
could not find source files during that layer. Space requirements now list the
dependencies directly; app.py adds src to the import path. The hosted builder
supplies spaces 0.52.1, within the declared hosted range; lab checks used 0.53.0.
The frozen model pins, checkpoints, thresholds and scoring tolerance are preserved.

The private Space is running on ZeroGPU. DINO, SigLIP and SAM2 load at startup;
FC-Siam remains disabled by the existing permission gate. Twelve predictions
(four fixtures per installed model) completed through an owner-authenticated
Gradio API client. DINO passed 4/4 historical comparisons, SigLIP 3/4 (one box
mismatch), and SAM2 3/4 (one score outside 1e-5). All detection decisions matched.
The differences remain failures under the existing checker. This small check
establishes hosted execution, not full-benchmark reproduction or hosted frontend
acceptance. The response retains parity_verified=false.

Local evidence is under outputs/demo/deployment: dino-space-acceptance.json,
three-model-space-acceptance.json, three-model-space-summary.json and build/run
logs. The current private deployment commit is c347297d972aad800d571a239c71422d6abf4dd2.
No Kimi secret was configured and no paid VLM call or dedicated GPU upgrade ran.
The owner token is used only in the local pilot client, never embedded in the
React bundle. Connecting a public frontend and visitor-auth/queue behavior remain
separate release checks. Keep the Space private until sharing permissions and
the intended public-access policy are resolved.

### React connected to the private four-model Space

The initial FC-Siam gate was applied too broadly to all ZeroGPU execution. It
now distinguishes an explicit private-pilot manifest from public hosting. All
four models are installed in the private Space at commit
58101825e42ff397daf09678dd686167ad53b4da. No public grant or teammate objection is
implied. The upstream implementation retains attribution; its repository currently
shows no license file: https://github.com/rcdaudt/fully_convolutional_change_detection.
Clarify those terms before public release; no new team-approval rule is introduced.

`regression_lens.demo.private_space` is an owner-only loopback Gradio bridge.
It verifies Space privacy, uses the cached Hugging Face login in Python, and
forwards original screenshot pixels to the hosted models. React holds only local
session IDs; the token never enters VITE configuration or the browser bundle.
The bridge refuses paid verification even if the shell contains provider keys.
Do not expose this bridge publicly or use it to share owner GPU quota with visitors.
The public frontend will still call an approved public Space directly.

From the repository root, start the bridge in one local PowerShell terminal:

```powershell
apps\inference\.venv\Scripts\python.exe -u -c "import truststore,runpy; truststore.inject_into_ssl(); runpy.run_module('regression_lens.demo.private_space',run_name='__main__')"
```

In another local terminal:

```powershell
cd apps/web
$env:VITE_GRADIO_URL = "http://127.0.0.1:7864"
npm run dev -- --port 5175 --strictPort
```

Open http://127.0.0.1:5175/playground. Both local processes must remain running.
No lab tunnel is required: the bridge reaches the hosted Space. The private Space
must also remain running, and owner ZeroGPU quota still applies.

Validation completed: 16 hosted API predictions (four fixtures per model) and
eight additional predictions through the actual React browser upload path (two
pairs, four models). Browser scores, geometry, categories and decisions match
the hosted-runtime references. Progressive results, width rejection/recovery,
four-panel overlays, JSON reports and original-resolution PNG downloads pass.
Historical matching remains DINO 4/4, FC-Siam 4/4, SigLIP 3/4 and SAM2 3/4; the
browser pass does not erase the two historical differences. No tolerance changed.
Thirty-one targeted Python tests pass. Generated evidence remains ignored under
outputs/demo/browser-private-space-acceptance and outputs/demo/deployment.

Repeat the opt-in browser check from apps/web with the bridge running:

```powershell
$env:DEMO_PRIVATE_SPACE_BROWSER_TEST = "1"
npx playwright test e2e/private-space-playground.spec.ts --workers=1
```

### Local website capture

Start the owner bridge with `--enable-capture` appended to the command above.
The React Playground then supports Actual UI source → Capture website. Upload
the expected screenshot, connect the service, enter a public HTTPS URL and click
Capture website. Review the pair before running any selected models. Capture
does not run a model or paid VLM automatically.

The local worker reuses apps/web's installed Playwright dependency and sandboxed
Edge on Windows. On Linux, install the matching Chromium browser with
`npx playwright install chromium` from apps/web first. No Python Playwright
installation is required. It launches a fresh profile without sign-in cookies,
at the expected image's width and height, with DPR 1, en-US locale, UTC timezone,
light color scheme and reduced motion. It captures the visible viewport rather
than scrolling or stitching the page. Limits remain 512 pixels minimum per side,
4096 maximum per side, two megapixels and 10 MB PNG output.

The worker receives a minimal environment without Hugging Face/OpenRouter keys.
A local HTTPS CONNECT proxy rejects private/reserved/multicast destinations and
pins each validated IP, avoiding a second DNS lookup during connection. Redirects
and resources use the same proxy. Plain HTTP/custom ports, service workers,
WebSockets and downloads are blocked. A verified DNS-over-HTTPS fallback handles
unavailable system DNS; see [Cloudflare's JSON API](https://developers.cloudflare.com/1.1.1.1/encryption/dns-over-https/make-api-requests/dns-json/).
The browser's native sandbox remains enabled. This bounded local owner tool does
not establish container isolation for a public capture service; Space capture
remains disabled.

Capture provenance (requested/final URL, browser version, viewport, timestamp
and rendering settings) is included in JSON exports. A failed capture preserves
the previous screenshot, model results and provenance. Capturing a new actual
image clears stale predictions. Authentication-dependent pages, browser-state
differences and changing page content may prevent meaningful screenshot alignment.

Validation: 53 targeted Python tests pass, including private-IP rejection, DNS
pinning/fallback, proxy refusal, viewport bounds and timeout-family cleanup. Five
frontend tests and the production build pass. Real public-IP and hostname-based
captures succeeded. The opt-in browser test captured example.com, sent the pair
through hosted DINO, exported provenance, then rejected localhost capture while
preserving the previous result. Evidence is ignored under outputs/demo/capture-check
and outputs/demo/browser-capture-acceptance.

Repeat from apps/web with the capture-enabled bridge running and the local
example reference image prepared:

```powershell
$env:DEMO_PRIVATE_SPACE_BROWSER_TEST = "1"
$env:DEMO_CAPTURE_BROWSER_TEST = "1"
npx playwright test e2e/capture-playground.spec.ts --workers=1
```

### Optional Kimi on the local owner bridge

Copy apps/inference/.env.example to apps/inference/.env and fill only
OPENROUTER_API_KEY with a dedicated OpenRouter demo key. The launcher loads that
backend file automatically; shell variables take precedence. python-dotenv is
included in the demo dependencies. The root .env remains for benchmark scripts.
Never place provider keys in apps/web or a VITE_* variable. A blank backend key
still offers a hidden terminal prompt instead of saving a key to disk.

Start from the repository root, stopping any previous bridge on port 7864:

```powershell
apps\inference\.venv\Scripts\python.exe scripts/run_demo_local.py --enable-capture --enable-verification
```

The local owner-only bridge requires no extra access code. Connect in the
Playground, run a selected detector, enable paid Kimi verification and click
Verify on a completed proposal. The checkbox and Verify click remain explicit;
launching or connecting never sends screenshots to the provider. Default bridge
launches still disable paid verification. The generic hosted-service access-code
check remains the default outside this explicitly loopback-only owner bridge.

The example environment accepts a key capped at US$10 with no reset and allows
20 total paid attempts, four per session and four globally per rolling minute.
The launcher falls back to the original US$0.10 and two-attempt limits when
those settings are absent. Set the key's spending limit in OpenRouter before
launching. The app setting checks that limit at startup and before paid requests.
Settings are DEMO_MAX_KEY_LIMIT_USD, DEMO_MAX_VERIFICATION_CALLS,
DEMO_MAX_CALLS_PER_SESSION and DEMO_MAX_CALLS_PER_MINUTE. Only the backend
operator configures them. For a longer demonstration, deliberately choose both
the provider key limit and the global attempt allowance.

The persistent ledger enforces total, session and rolling-minute limits across
sessions, restarts and processes. An OS file lock serializes reservations and
releases on process exit. Omitted settings use restrictive defaults; corrupt
ledgers fail closed. Reservations happen before paid POSTs, failed provider calls
consume an attempt, cached repeats do not, and no automatic paid retry occurs.
Do not delete the ledger to reset it. Independent replicas need shared durable
ledger storage to share file limits; the provider cumulative budget remains the
cross-host spending backstop. Budget checks explain unsuitable key settings.

Four actual worker processes racing for a two-attempt allowance were tested:
exactly two succeeded. All 64 targeted backend tests and five frontend tests pass.
Live Kimi acceptance is pending an eligible key and the explicit GUI test. The
provider key never enters the browser or Space. Existing detector evidence stays
separate from Kimi's acceptance and description in exports; the frozen Test 2
prompt/provider/thinking settings remain unchanged. Hosted verification stays off.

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

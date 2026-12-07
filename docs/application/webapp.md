# Regression Lens application

[Open the deployed web app](https://regression-lens.vercel.app/).

## Views

- Overview introduces visual regression testing and the team's approach.
- Playground compares uploaded expected/actual screenshots with the selected models, displays original-image boxes and offers optional Kimi explanations.
- Benchmark shows full DiffSpot metrics and 14 recorded examples, one per mutation type plus an identical control.
- Research explains the experiments, limitations and contributions, and links
  to the final report PDF in the repository.

The recorded examples contain saved outputs for all four models, including
Kimi decisions, descriptions and judge verdicts. Live predictions use the
installed frozen checkpoints. Cases without a proposed region display
"Kimi skipped" rather than implying that a paid request was made.

FC-Siam's original 4,400-pair verification and judge files were transferred on
2026-12-06 and checked against the saved run hashes. Their 1,992 accepted
changes, 1,227 correct descriptions and 500 correct controls match the committed
aggregate results. The hosted catalog retains the same 14 cases and detector
predictions; importing these records required no inference or paid API calls.

## Components

The [React/Vite frontend](../../apps/web/README.md) is deployed on Vercel. The
[CPU gateway](sponsored-gpu.md) provides owner-sponsored access to the
[Gradio model backend](../../apps/inference/README.md), which runs on the
[Protected Hugging Face Space](https://huggingface.co/spaces/Abu-ls-10/RegressionLens).
The Space exposes its app while restricting repository access. ZeroGPU quota
and queue limits apply to inference. Signed-out requests encountered quota
limits in the deployment check.

Public website capture uses the browser's tab picker and requires permission
from the visitor. The local owner workflow also supports a Playwright capture
worker. See [development history](../history/application-development.md) for
its setup and validation records.

## Frontend setup and Vercel

Run from `apps/web` with Node.js 22.12 or later.

```bash
npm ci
npm run dev
npm test
npm run build
```

| Setting | Value |
|---|---|
| Vercel root | `apps/web` |
| Framework | Vite |
| Install command | `npm ci` |
| Build command | `npm run build` |
| Output | `dist` |
| `VITE_GRADIO_URL` | `https://abu-ls-10-regressionlens-gateway.hf.space` for owner-sponsored access |

Set the backend URL for both Production and Preview. Vite embeds it at build
time, so redeploy after changing it. `VITE_REPLAY_URL` is an optional override
for the recorded catalog. The default points to a pinned public 14-case catalog
in [RegressionLens-demo](https://huggingface.co/datasets/Abu-ls-10/RegressionLens-demo).
The screenshots and upstream MIT notice are hosted separately from Git.
The browser loads images as cases are selected.

The [owner-sponsored gateway](sponsored-gpu.md) keeps the sponsor token on a
free CPU service and forwards calls to the original GPU Space. It requires no
Hugging Face login from visitors. The original direct endpoint remains an
alternative for caller-funded inference. Neither endpoint is an API key.

Vite copies `apps/web/public/site` into production builds. It contains the
favicon, app icons, manifest and social preview image. Social-image URLs use
Vercel's production domain at build time when system variables are available.
The navigation updates the page title.

## Backend installation and verification

### Playground image preparation and GPU access

Uploads may have different dimensions. The browser prepares a shared rectangle
using the smaller width and height, aligned at the top-left by default. Centre
alignment is optional. Top-left alignment suits screenshots with the same page
origin; neither option corrects responsive layout differences or different
device pixel ratios. Regions outside the selected crop are not evaluated.

Both images receive the same reduction when needed to fit two megapixels and
a 2,048-pixel longest content edge. Smaller dimensions receive white padding
at the right or bottom to reach the models' 512-pixel minimum, without enlarging
the content. Transparency is composited on white. The preview, inference and
Kimi crops use these prepared images. Exported reports include original sizes,
crop offsets, content/output sizes and scale; reported boxes use preview
coordinates. This interactive preparation does not alter the frozen benchmark
protocol, recorded outputs or model thresholds.

Source uploads are bounded at 50 MB and 80 megapixels for browser resource
use; prepared uploads retain the backend's 10 MB/two-megapixel limits. The
original images stay in the browser; only the prepared pair is uploaded.

Browser-tab capture records the visible tab frame and applies the same
preparation as uploads. Local Playwright capture renders at the expected
image width, bounded to 320–4,096 pixels, and captures a viewport bounded to
two megapixels. It does not capture a full scrolling page. The hosted ZeroGPU
backend does not expose URL rendering; use tab capture there, or connect to
the local capture-enabled service. Matching browser width and device scale
before capture gives more reliable comparisons than cropping different layouts.

ZeroGPU quota belongs to the authenticated caller. The gateway authenticates as
the owner; direct Vercel-to-GPU requests do not inherit the owner's PRO account.
On direct endpoint deployments, under **Hugging Face GPU access**, a visitor can
supply a fine-grained token restricted to the inference
Space. The frontend keeps it only in memory and passes it to the Gradio client
for Hugging Face authentication. It is never placed in Vite environment values,
browser storage or exported reports. **Forget token** or refreshing clears it.
This does not change Kimi's API key or its separate spending limits. Account
quotas still apply; authentication does not bypass an exhausted account quota.
See [Hugging Face's quota documentation](https://huggingface.co/docs/hub/en/spaces-api-endpoints).

When a quota error occurs, completed results remain visible and pending models
are marked as not run. The UI offers authentication and recorded benchmarks
instead of leaving the remaining models at "Awaiting analysis."

### Install selected models

Install the selected artifact bundles using the
[model handoff guide](demo-model-handoff.md), then follow the
[GPU verification guide](demo-gpu-verification.md). The committed
`configs/demo.models.json` supplies the model registry. Checkpoints and their
local paths are installed separately.

Run a local backend from the repository root after installing the demo extra.

```bash
python3 -m regression_lens.demo --device auto --manifest outputs/demo/models/manifest.json
```

Use the actual installed manifest path. On Windows, invoke the relevant
virtual environment's Python executable. Lab commands use `python3`.

The current four-model Space package is built with

```bash
python3 scripts/prepare_demo_space_pilot.py --public-detectors --public-fc-siam --out outputs/demo/deployment/four-model-space
```

Inspect the generated folder before uploading its contents to a Space.
The exporter checks frozen artifacts and includes upstream attribution.
The public capability endpoint controls which models appear in the frontend.

```bash
python3 scripts/check_demo_public.py https://abu-ls-10-regressionlens.hf.space --fc-siam --sponsored-kimi
```

Add `--expected` and `--actual` with a shareable screenshot pair for live model
checks. `--private-access` uses the local Hugging Face login and caller quota.
The capability check does not request a paid Kimi completion.

## Hosted Kimi

The optional explanation stage sends the selected screenshots and crops to
OpenRouter. Visitors opt in and supply an invitation code. Put the following
values on the backend.

| Setting | Storage | Current value |
|---|---|---|
| `OPENROUTER_API_KEY` | Space secret | Dedicated capped provider key |
| `DEMO_ACCESS_CODE` | Space secret | Random invitation, 12 characters excluding hyphens |
| `DEMO_ENABLE_SPONSORED_KIMI` | Space variable | `1` |
| `DEMO_VERIFICATION_LEDGER` | Space variable | `/data/kimi-attempts.json` |
| `DEMO_MAX_KEY_LIMIT_USD` | Space variable | `10` |
| `DEMO_MAX_VERIFICATION_CALLS` | Space variable | `50` |
| `DEMO_MAX_CALLS_PER_SESSION` | Space variable | `4` |
| `DEMO_MAX_CALLS_PER_MINUTE` | Space variable | `4` |

The private usage bucket is mounted read-write at `/data`. The app reserves an
attempt before a paid request and checks that the ledger is on a mounted
volume. Failed provider requests consume an attempt. Cached repeats within the
cache lifetime reuse the response. Invitation entry accepts lowercase and
omitted hyphens. The session allowance is a browser-session limit, not an
account-based user quota. The provider's cumulative US$10 ceiling has no reset.
Local and hosted usage ledgers are independent and share that provider cap.

Copy `apps/inference/.env.example` for local owner testing. The local bridge
loads this file and requires explicit `--enable-verification`. Provider keys,
Hugging Face tokens and invitations belong in backend secrets or ignored local
files. Vite variables are public.

## Evidence and limitations

All four detectors passed hosted live checks with frozen thresholds and
checkpoint fingerprints. A hosted FC-Siam Kimi completion, cache repeat,
invitation rejection and bucket persistence were verified. The production
frontend preview loaded the hosted catalog and original screenshot pairs.

Historical recorded-prediction parity differs by runtime. SigLIP and SAM2
matched their original exporters in the tested shared runtime but differed on
some historical fixtures. See the [GPU evidence](demo-gpu-verification.md).
The model-specific budgets, thresholds and geometry rules remain those of the
selected research configurations.

Detailed pilot commands and earlier deployment decisions are retained in
[application development history](../history/application-development.md).

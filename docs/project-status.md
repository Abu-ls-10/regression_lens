# Project status

**Updated 2026-12-06**

## Submission finalization

The active phase is repository and submission preparation. The
[final report](reports/final/README.md) has been refined to balance all four
tracks, explain objectives and evaluation denominators, and include shared
examples, implementation details and limitations. Its original Overleaf import
is preserved in Git history. The revised PDF and source remain together.

Use the [documentation index](README.md) to navigate the organized design,
guides, application, research, results, reports and history sections.
Existing model and command-line entry points retain their paths.

## Research results

All four selected model families completed the full DiffSpot Test 1 and Test 2
runs. The [shared comparison](results/diffspot/README.md) records metrics,
provenance, available evidence and limitations. The selected configurations
use Design2Code validation under [ADR 0007](adr/0007-frozen-full-diffspot-benchmark.md).

Design2Code uses the committed 390/69-page split with 25 page exclusions.
DINO's reported runs preserve the original v1 crop manifest. The model tracks
have different preprocessing, training budgets and proposal rules.

Remaining evidence limitations include missing SAM2 supplementary Test 2
geometry, historical prediction
parity differences for SigLIP/SAM2, and unresolved metadata fingerprint
differences for some transferred dataset packages. These are documented with
the [results](results/diffspot/README.md) and [retrospective](research/limitations-and-retrospective.md).

## Application

The public application is available at
[regression-lens.vercel.app](https://regression-lens.vercel.app/).
It connects to the Protected Hugging Face inference Space and provides all four
selected detectors, optional invited Kimi explanations, 14 recorded examples
and full-benchmark charts. Provider keys stay on the backend.

All 14 hosted examples now include FC-Siam's original Kimi decisions,
descriptions and judge verdicts alongside the other models. The transferred
4,400-pair files match the saved artifact hashes and aggregate counts;
detector predictions and benchmark metrics remain unchanged.

The Playground now prepares equal-sized previews from different-sized uploads
and tab captures. Crop offsets, shared reduction and minimum-size padding are
recorded in exported reports. URL rendering remains available through the local
Playwright service. An [owner-sponsored CPU gateway](application/sponsored-gpu.md)
now provides token-free public inference through the existing GPU Space, with
persistent limits and a quota reserve. An anonymous live check passed all four
models, cache reuse and cross-session isolation, using about 4.7 seconds of
included owner GPU time and no paid overquota time. Vercel must point
`VITE_GRADIO_URL` at the gateway for that deployment to use sponsored access.
Direct caller-funded access remains supported. Quota failures preserve completed
predictions and mark pending models as not run. Frozen research evaluations are
unchanged.

Hosted Kimi has 50 lifetime attempts, four per session and four globally per
minute, backed by a private bucket ledger and a cumulative US$10 provider cap.
Hugging Face ZeroGPU quotas apply separately. All four models passed hosted
inference checks. A hosted Kimi completion, cache reuse, code rejection and
usage persistence were checked. See [the application guide](application/webapp.md).

## Working records

The [scope log](scope-and-roadmap.md) and [ADRs](adr/README.md) retain project
decisions. Earlier implementation checkpoints and deployment observations are
in [status history](history/project-status-2026-12-06.md) and
[application history](history/application-development.md).

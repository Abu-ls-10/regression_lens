# Project status history

The current status is in [project-status.md](../project-status.md).

# Project status

Reader guide: [Understanding experiments A, B and C](../research/dino-experiments-explained.md).

Research reference: [Study overview, contribution statements and abstract](../research/research-framing.md).

**Last updated:** 2026-12-06

The active phase is repository and submission finalization. The supplied
Overleaf report is retained byte-for-byte under `docs/reports/final/`.
Documentation is organized into design, guides, application, research, results,
reports and history, with a [central index](../README.md). The public application
is available at [regression-lens.vercel.app](https://regression-lens.vercel.app/).

The web application now includes branded browser/app icons and social metadata.
The deployed Benchmark explorer loads 14 hosted recorded cases, covering each
DiffSpot mutation type once plus an identical control. Images and saved outputs
are distributed separately from Git, with dataset attribution. Full-benchmark
metrics retain their original evaluation scope.

The project owner authorized treating FC-Siam-diff as approved for this release.
The four-model launch package includes its frozen checkpoint and upstream
attribution. The Playground displays FC-Siam when the backend advertises it as
available. The separate three-model package remains available for deployments
that omit it. The existing Hugging Face Space now uses Protected visibility.

The existing Space rebuilt successfully on revision
`9ebcd7ee3bb7da7ec7230fe65ca23a8415f7f93b`. All four models produced live CUDA
predictions and boxes on one saved test pair using the owner login. The staging
checker verified frozen thresholds and checkpoint fingerprints. The production
frontend bundle points directly at the existing HTTPS endpoint and is staged as
regression-lens-four-model-launch.zip.
The signed-out app API responded while the source returned HTTP 401. The
signed-out inference probe reached ZeroGPU and encountered its anonymous quota
limit. Use the Hugging Face Space page while signed in for live GPU access.

Hosted Kimi is enabled for invited visitors. The OpenRouter key has a cumulative
US$10 cap with no reset. The private bucket stores the hosted counter across
restarts. The hosted allowance is 50 lifetime attempts, with four per session
and four globally per rolling minute. The local and hosted ledgers are separate
and both use the same provider spending cap. The hosted FC-Siam smoke test cost
US$0.0021732. The cache served a repeat, and an empty code was rejected. All four
detectors also passed a signed-in smoke check after Kimi was enabled. Evidence
is in outputs/demo/deployment/hosted-kimi-check.json and
outputs/demo/deployment/protected-hosted-four-model-check.json.

The public release candidate now supports direct HTTPS inference, browser tab
capture, capability-aware controls, optional sponsored Kimi access and explicit
replay selection. Staged public detector artifacts include DINO, SigLIP and SAM2.
The earlier three-model package retains FC-Siam as a benchmark result.

Launch artifacts are staged in outputs/demo/deployment/regression-lens-live-space
and regression-lens-showcase-release.zip. The packaged backend passed unauthenticated
local capabilities checks with exactly three available models. FC-Siam is held
out of public Playground controls and comparison mode. The private four-model
Space remains available. A new launch Space and Vercel project are still needed
for the signed-out hosted smoke test.

The refreshed showcase separates the project introduction, model playground,
benchmark cases and research background into dedicated views. The introduction
uses illustrated CSS and browser differences, and the benchmark compares
detection, pointing, box overlap and explanation scores with accessible labels.
The playground reports capture, inference and verification progress separately.

The 44-case replay was rebuilt from the frozen runs. FC-Siam has all 44 detector
outputs, including 34 proposed boxes, and no imported per-case Kimi or judge
records. Its full Test 2 aggregate metrics remain available. The importer accepts
the original artifacts only when their hashes match the saved metrics receipt.
Live Kimi preflight found the configured key has a US$50 ceiling, above the
local US$0.10 test ceiling. The provider metadata check incurred no completion.
The local configuration now accepts a US$10 capped key and allows 20 total
paid attempts and four per session. Four global attempts per minute allow one
verification for each model. These settings use the existing ledger.

The updated key passed the provider budget check. A local React browser run
verified one saved changed pair through FC-Siam, DINO, SigLIP and SAM2. Kimi
accepted all four proposals and returned descriptions that appeared in the
JSON report. The FC-Siam repeat used the cache without reserving another
attempt. Four paid completions cost US$0.009261 total. This is a live integration
check on one pair. The frozen benchmark scores and per-case FC-Siam replay
coverage are reported separately. Evidence is in outputs/demo/kimi-four-model-check.

The browser walkthrough passed desktop and mobile navigation, benchmark metric
selection, replay overlays, website capture and eight hosted predictions with
JSON and PNG export. The owner bridge now prepares one hosted image pair per
comparison and reuses it for all selected models. This addresses the temporary
cache exhaustion seen when each model uploaded the same screenshots separately.

**Active phase:** Private four-model hosted demo with local website capture;
public deployment and optional Kimi validation remain pending. The private
RTX 4080 service passed shared-process checking (16/16 comparisons) and browser
checking (eight real predictions over two image pairs). All four selected weights
are installed locally. Frozen benchmark metrics and thresholds are unchanged.

DINO and FC-Siam pass their four historical GPU fixtures. SigLIP and SAM2 exactly
match their original exporters in the candidate runtime on four fixtures, but
historical-output parity remains unresolved. Public responses continue to report
parity_verified=false. See [GPU validation evidence](../application/demo-gpu-verification.md).

**Deployment preparation:** A source-only backend preview and static frontend
package are prepared under ignored outputs/demo/deployment. Packaging excludes
checkpoints, local environments and generated Python metadata. The static ZIP
also excludes private replay images and per-case records. Production without a
configured backend retains research pages/charts and explicitly reports live
inference as unconfigured. See [hosting setup and commands](../application/webapp.md).
Validation: 27 Python tests, five frontend tests, the production build and a
browser walkthrough of the extracted static package pass. Direct routes,
missing-replay feedback and absence of unintended localhost inference requests
were checked. Actual hosted cross-origin/ZeroGPU validation remains pending.

**External steps:** Document FC-Siam public
hosting permission and team checkpoint-sharing consent, and run the actual Space
pilot. No public service or paid infrastructure has been created. Hosted URL
capture remains disabled pending browser isolation checks. FC-Siam language/judge
records remain the replay gap; their absence is represented explicitly.

**Private hosted pilot:** All four selected models are running in the private
Space Abu-ls-10/RegressionLens at commit
58101825e42ff397daf09678dd686167ad53b4da. The public-only FC-Siam gate was scoped
correctly to allow an explicitly private pilot; no teammate objection or new
approval requirement is implied. Upstream public-release terms still need
clarification. See ADR 0008 for this distinction.

Sixteen hosted API fixtures completed: DINO 4/4 and FC-Siam 4/4 historical
matches, SigLIP 3/4 (one box mismatch), SAM2 3/4 (one score mismatch). An additional
eight predictions passed the actual React browser walkthrough through a
loopback-only authenticated owner bridge. Browser outputs match hosted-runtime
references; historical mismatches remain recorded. Upload recovery, progress,
overlays and JSON/native-resolution PNG export passed. Thirty-one targeted
Python tests pass. Evidence is retained under ignored outputs/demo.

The bridge keeps the Hugging Face token in local Python and refuses paid
verification. It is only for private owner testing, not public visitor traffic.
The React preview runs on port 5175 with the bridge on 7864; no lab tunnel is
needed. Public frontend deployment, direct visitor authentication/quota behavior
and URL capture remain separate steps. No public release or paid hardware was
requested. Standalone Space requirements and the src import path preserve the
host's dependency-first build; hosted spaces 0.52.1 differs from lab 0.53.0.
Frozen checkpoints, thresholds and scoring tolerances are unchanged.

**Local capture (implemented):** The owner bridge can enable a sandboxed
Playwright HTTPS viewport capture workflow. React supports expected screenshot
plus actual website URL, and exported reports include capture provenance. The
worker uses a minimal environment and a public-IP-only proxy with DNS pinning;
local/private destinations are blocked, including resource/redirect connections.
Hosted capture remains disabled. See ADR 0008 and webapp.md for scope and limits.

The end-to-end capture ? hosted DINO ? JSON export browser test passed, including
rejection of a localhost URL while preserving the previous result. Real hostname
and public-IP captures succeeded. Fifty-three Python tests, five frontend tests
and the production build pass. The local bridge runs on 7864 with --enable-capture
and React on 5175; this is an owner-only pilot, not a public capture service.

**Optional Kimi check:** The enabled lab server was reached through the GUI.
Invalid-code rejection preserves detector evidence. The valid-code attempt was
blocked at the provider's key-budget metadata check before a paid inference POST.
Explanation/cache/call-cap browser acceptance is pending an eligible key; no paid
completion was requested. The private test retains a two-attempt persistent limit
and requires a cumulative key budget of at most US$0.10 without automatic reset.

The local owner bridge now supports --enable-verification. scripts/run_demo_local.py
provides a short launch command with optional capture and Kimi flags. Key setup
uses a hidden terminal prompt, reports the specific budget failure and stores no
provider key on disk. A local access-code file and persistent ledger support the
same two-attempt test. The GUI keeps verification disabled until the connected
service reports readiness. Sixty Python tests, five frontend tests and the updated
production build pass. Live local Kimi acceptance is still pending entry of an
eligible OpenRouter key; none exists in this process or local environment files.
No paid completion or public deployment was performed.

**Kimi usage controls:** The local launcher now automatically loads the ignored
apps/inference/.env; all three environment examples document backend-only secrets.
Default limits are US$0.10 provider-key ceiling, two global paid attempts, two
per session and three per minute globally. Persistent counters use an OS file
lock, preventing simultaneous processes from overspending the attempt allowance.
Four-process concurrency, restart/session limits, cache and budget checks pass
in the 63-test targeted backend suite. The key may be entered in the backend .env
or at the hidden prompt; it never enters the frontend. Live Kimi remains pending.

**Earlier D2C follow-up (completed):** export heatmap-derived boxes and shared-scorer IoU from
the original saved A/B/C maps, without retraining or changing v1 predictions.
A CPU-only exporter and fixed, annotation-blind half-peak component rule are
implemented; see [box-localization procedure and lab commands](../results/dino/box-localization.md).
The lab export completed and all 14 augmented runs were rescored locally.
DINOv2 B box IoU is 0.2947 ± 0.0017; DINOv3 B is 0.3022 ± 0.0059, with
826 regression boxes/run. Scores and pointing are unchanged. Raw maps remain
on the lab; local verification covers scoring and provenance, not extraction.
Mutation-type metrics remain unavailable.

The completed lab A/B/C table shows: DINOv2+B leads validation AUROC at
0.9485 ± 0.0092, versus DINOv3+B at 0.9145 ± 0.0110. Without benign supervision,
C is near chance for both backbones. Pixel difference still has the strongest
pointing accuracy. See [the reported results and interpretation](../results/dino/trained-validation-results.md).
The imported report bundle was inspected: all 12 completion records and 36
checkpoint prediction files pass compatibility/coverage checks, and recomputed
metrics match saved values. All four conditions select update 2,000; validation
AUROC is still improving through the saved checkpoints. Preserve v1 artifacts;
there is no urgent rerun requirement and no external-generalization claim.
A crop-specific audit found
two of 4,739 regression anchors have zero coverage because changed border strips
lie beyond the reference extent. They are excluded from positive sampling, not
mislabeled positives. A tested local v2 correction changes only these anchors
and one matched control, in a fresh run namespace; do not mix v1/v2 results or
restart solely for this small omission. See [crop audit and handling](../results/dino/head-runs.md).


## Shared smoke walkthrough (2026-11-26)

`notebooks/diffspot_smoke.ipynb` and `scripts/diffspot_smoke.py` provide a
model-agnostic 30-50 pair operational check. Default is 44 pairs with all 39
operator/tier cells plus five controls. Owners supply an importable model
adapter or their existing shared-format predictions. No DINO-specific runner,
weights, framework or fake model is assumed. Review reuses each model's
Design2Code threshold and produces preliminary metrics, CSV and portable HTML.
The common sample has been selected locally; no group's trained model was
run by this change. See [walkthrough](../guides/diffspot-smoke.md). Do not use these
samples to tune or select models and retain an untouched-evaluation claim.

## DiffSpot foundation (2026-11-25)

`scripts/diffspot.py` prepares pinned native data, freezes four configurations,
scores detector outputs and validates official Test 2 results with pinned
upstream aggregation/reduction. It makes no model or paid API calls. See
[workflow](../guides/diffspot-benchmark.md). ADR 0007 supersedes ADR 0005: all choices use
Design2Code, then the whole DiffSpot release is evaluated without tuning.
Test 2 verifies/describes existing proposals without changing coordinates.
No DiffSpot model metrics are claimed; synthetic tests and preparation smoke
checks do not establish performance. Real runs require owner-supplied checkpoints,
validation thresholds, predictions, Kimi responses and official judge labels.

## CLIP-family DiffSpot results (2026-11-29)

The SigLIP-512 fine-tuned entry (seed 0, threshold 0.2962 from Design2Code) completed Test 1 and Test 2 on all 4,400 pairs, with the same dataset manifest, scorer and Kimi prompt hashes as the ConvNeXt/SAM2 run.
- **Test 1:** detection recall 0.965 and no-diff specificity 1.000. Pointing is 0.895, but only 5.5% of boxes reach IoU ≥ 0.5.
- **Test 2 (Kimi K2.5, judged by gpt-oss-120b):** official overall accuracy 0.386 and diff recall 0.307 (easy/medium/hard 0.47/0.32/0.13). Cost $10.07.

Six UIClip/CLIP runs had exploratory Test 1 only. The team compares families side by side rather than selecting one winner. See [SigLIP-512 on DiffSpot](../results/diffspot/siglip/README.md).

## Team integration (2026-11-26)

Main's CLIP/UIClip/SigLIP pipeline and shared scorer are integrated with DINO.
ConvNeXt/SAM2 notebooks now live in `notebooks/convnext_sam2/`; the team-split
notebook is the comparison source, while older split notebooks are historical.
Data-generation notebooks remain under `data/scripts/`. Dev's FC-Siam PR #8
is now merged into main and included here. Its model, notebook, documentation
and curated evidence follow the shared layout, with compatibility CLI/import
wrappers. Validation predictions were rescored without retraining; see the
[FC-Siam results](../results/fc_siam_diff/README.md) and
[integration record](fc-siam-integration.md). See the
[model directory](../model-index.md) for entry points, results and limitations.
The shared DiffSpot foundation is now restored under ADR 0007; model benchmarking
and paid API calls remain pending.

**Earlier checkpoints:** DINOv3 access and local authentication now work, and
checkpoint 4 completed on the font-size regression/benign/no-change trio.
Benign top-5%-mean cosine distance is 0.116949 versus regression 0.0261631;
no-change L2 is exactly zero. The comparison figure and raw statistics were
reviewed; see [pilot notes](../results/dino/README.md). Next extend DINOv3 to the
39 frozen baseline cases plus the separate position trio: this expanded run has
now completed locally, saving 84 summaries and 14 comparison figures. DINOv3
benign scores exceed regression in 11/13 baseline trios (DINOv2: 12/13);
width and border-width have stronger regression than benign responses.
All no-change L2 maxima are zero. A full-page pretrained runner is now implemented
with label-blind windows, shared-coordinate maps, and a pixel baseline; see
[run policy and lab commands](../results/dino/fullpage-run.md). Both lab smoke runs
completed 15 pairs on the RTX 4080: DINOv2 33.19 s, DINOv3 20.30 s, with peak
PyTorch allocation below 0.5 GiB each. Smoke prediction/identity checks passed.
Full validation scoring has now been reported for all 1,033 pairs: regression/
benign AUROC is 0.082 (DINOv2), 0.206 (DINOv3), and 0.097 (pixel); all three
have benign FPR@95R of 1.0. The shared F1 of 0.923 hides complete benign
false-positive failure at the validation-selected threshold. Pixel pointing
accuracy is 0.953 versus 0.539/0.585 for DINOv2/v3. See the
[baseline interpretation](../results/dino/fullpage-run.md). A frozen-head implementation now exists for
conditions B/C, with three seeds, bounded sampled-window caches, shared full-page
evaluation and validation checkpoint selection. See [head run instructions](../results/dino/head-runs.md).
Local synthetic tests do not establish dataset accuracy; reported real-data
head results are now linked above. Both 15-pair GPU smoke runs passed prediction-coverage and identity checks
before full validation was launched.
DiffSpot work is deferred by user request.

Before lab experiments, follow the recorded [DINO findings and experiment
controls](results/dino/experiment-controls.md): label-blind full-page coverage
first, matched frozen-head comparisons and benign-data ablations next. The note
also lists implementation choices that remain open.

## What exists

- project, architecture, data, scope, and ADR documentation;
- shared metadata loading, a committed 390/69 train/validation page split, and the 25-page exclusion rule in ADR 0004;
- shared prediction JSONL format, scoring code, and tests;
- model investigations on separate team branches; and
- three executed DINOv2 checkpoints and an executed first-trio DINOv3 comparison in `notebooks/dino_exploration.ipynb`. A standalone matched DINOv3 pilot runner now repeats the original and supplementary manifests without resampling; see [run instructions](../results/dino/matched-pilot-run.md).

The team has completed general dataset validation and manual inspection. DINOv2 has now run locally on all 39 fixed baseline pair/crop cases (approximately 218 seconds), plus three separately recorded position follow-up cases. Width gives the clearest selected response, small text-color change is weak, and benign browser responses usually dominate raw distances. All no-change L2 maps are zero. The original position crop missed the changed content; a supplementary crop reveals a response and is kept distinct from the baseline. These are exploratory examples, not operator-wide or full-page results. See the [pilot notes](../results/dino/README.md). This paragraph records the earlier pilot; A/B/C heads and box follow-up are now complete. The native DiffSpot dataset/scoring foundation now exists; see the current section above.

## Confirmed decisions

- The primary domain is web interfaces.
- Design2Code-derived pairs are used for training and internal evaluation.
- DiffSpot is never training/tuning data; use the whole release after freezing all four configurations on Design2Code (ADR 0007).
- Intentional visible CSS/DOM mutations are regressions.
- Benign/no-change examples are generated separately.
- Splits are disjoint by source webpage.
- No final model has been selected.

## Open questions

- Which mutation examples produce concentrated versus diffuse DINO patch-feature responses?
- How do regression distances compare with matched benign and no-change controls?
- How much do the 14 px versus 16 px patch sizes affect localization?
- How do results change across more pages and mutation magnitudes per operator?
- How should later full-page inference cover changed content far from a DOM element's centre?
- Does DINOv3 improve nuisance separation and localization across the matched examples?

## Blockers

No dataset-location or DINOv3 access blocker remains. Local data are under
`D:\csc409-data\d2c_v3`; approved access was verified by actual model inference.

The lab host was verified to have an RTX 4080 (16 GB), NVIDIA
driver 580.178.04, Ubuntu 22.04.5, and Python 3.10.12. Remote GPU environment
installation and project/data transfer have completed. The host
requires interactive password authentication; credentials are not stored in
the repository. See [GPU lab setup](../guides/lab-setup.md).

The home quota issue was resolved by using `/virtual/.cache/$USER/csc490` for
the environment, project, data, and caches. CUDA-enabled PyTorch 2.8.0+cu128
was verified on the RTX 4080 and the DINOv2 first trio ran successfully.
Use explicit environment `python3` commands on the lab host. Remote DINOv3
authentication and both backbone smoke runs have been verified.

## Next milestones

Current priorities are team integration, reproducible configuration selection and
future model/VLM benchmark execution. ADR 0007 now fixes full-release Test 1/Test 2
protocol. The data/scoring foundation exists; actual four-pipeline inference and
remote Kimi/judging are still pending.
See [integration audit and remaining issues](integration-audit.md).

1. Preserve completed experiment A predictions, raw metrics and maps; review the recorded benign-rejection failure and pixel localization baseline.
2. Preserve selected head weights, manifests and original v1 reports on the lab host; the imported bundle deliberately excludes weights/raw maps.
3. Use the verified report and summary figure for the six-configuration comparison, retaining the validation-selection and crop-coverage caveats.
4. Any longer-training or localization revision must be a separately declared follow-up. DiffSpot and VLM work remain deferred.

The crops are guided by known mutation locations. These observations study local feature sensitivity and must not be reported as full-page detection performance. The sample/crop manifest and local artifacts live under ignored `outputs/dino_fit/`. See the [notebook guide](../../notebooks/README.md).


## DINO DiffSpot adapter (2026-11-29)

The lab's original v1 DINOv2 B seed-490 step-2000 checkpoint is selected for
the two-test run (SHA256 `ad9dd9a40f9fd8a4e173f6522533e026035eeefa26be0fd0d9ad8707431cc20f`).
Its 1,033-pair Design2Code metrics give threshold `0.7153723835945129`.
The DiffSpot ZIP checksum passed and it was extracted outside the checkout.
`models/dino_diffspot.py` provides an image-only adapter with the existing
full-page scoring, pointing and fixed half-peak box rule. `scripts/dino_diffspot.py`
adds a saved-score/point/map-derived-box parity gate and label-free predictions.
At this checkpoint, no DiffSpot performance or real checkpoint parity had been established; see the completed run below.
Prediction outputs use exclusive partial files and do not resume automatically;
preserve partial outputs and use a new path after a failed run. Independent
freezing and shared paid API stages were pending at this checkpoint. No training/selection or
change to ADR 0007 is introduced. Preserve the lab's dirty historical checkout;
use a separate source checkout with absolute artifact paths.


## DINO DiffSpot results verified (2026-11-30)

Both full 4,400-pair saved scorer reports reproduce exactly locally from the
transferred artifacts. DINO detection recall is 89.33%, pointing is 95.36%,
and proposal mean IoU is 0.2184. DINO + Kimi official overall accuracy is
38.89%, with 31.05% changed-pair description recall and 100% no-diff specificity.
Correct descriptions among accepted changes: 57.56%; joint correct-text and
IoU>=0.5 recall: 4.85%. See the [report, chart and metrics](../results/diffspot/dino/README.md).
No API/model rerun was needed for verification or independent text breakdowns.
Main at `07aaaf8` includes PRs #9/#10/#11, shared API scripts, and SigLIP/SAM2
results. The local DINO work remains on its feature branch. Our frozen manifest
matches the local dataset exactly but differs from the peers' fingerprint;
per-ID dataset equality and a final cross-model ranking remain unverified.
Next obtain the peer manifest/inference fingerprints, then integrate the DINO
report with current main. Do not change original frozen files to match hashes.


**Dataset provenance clarification (2026-11-30):** the project discussion confirms all
teammates used the same DiffSpot v1 ZIP. Treat the prepared-manifest hash
mismatch as unexplained metadata provenance, not evidence of a different
benchmark corpus. Peer ZIP checksums/unchanged extraction have not been
independently inspected. No dataset regeneration or experiment rerun is needed
solely for this discrepancy; retain the original frozen files and results.


**Research positioning (2026-11-30):** formalized the project as an empirical
and systems study of nuisance-aware detection, external transfer and grounded
issue reporting. The writing reference distinguishes completed contributions
from proposed integration-policy/reasoning/box-refinement ablations, preserves
attribution, and avoids unsupported first-of-kind or state-of-the-art claims.
No experiment, dataset role or evaluation protocol changes accompany this framing.


## Four-track result reconciliation (2026-11-30)

Merged main including Dev's PR #13. All four tracks now live under
`docs/results/diffspot/{dino,siglip,sam2,fc_siam_diff}/`, with a generated
comparison table/CSV/JSON/chart and README redirects at the former locations.
Design2Code evidence remains separate. Original result JSON/predictions and
frozen records are preserved. SAM2 supplementary Test 2 geometry is unavailable
in the supplied files; report it as unavailable rather than zero.
FC-Siam detects all changed pairs against identical controls (pixel-diff gating)
and correctly describes 1,227/3,900 changes, giving 39.25% official overall
accuracy. Its full Test 1 supplementary report reproduces on the DINO dataset.
DINO/FC-Siam manifest differences are exactly explained by consistent LF
normalization of the manifests and underlying JSON/taxonomy fingerprints,
without changing original files. SigLIP/SAM2 metadata hashes remain unexplained;
shared ZIP origin is user-confirmed. No model/API rerun or scoring changes.


**Constraints and retrospective (2026-11-30):** recorded the project retrospective
on semantic mutation alignment, a proposed 80/10/10 source-page split with a
separate VLM-integration development partition, remote judging throughput and
cost-motivated non-thinking Kimi inference. The [discussion reference](../research/limitations-and-retrospective.md)
clarifies that pipeline development is not an untouched test set, type labels
were not sent to Kimi, and open-weight judges do not inherently require API
hosting. Runtime ordering is based on operational observations rather than instrumented measurements. These
proposals do not alter the completed split, frozen settings or ADR 0007.


**Repository presentation review (2026-11-30):** reviewed tracked source,
notebook cells and documentation. Updated stale architecture/package descriptions,
lab installation status, research-document headings and research-link tracking
parameters. Historical decisions and experiment records remain in place.
Notebook executable cells, outputs and metadata are unchanged. Model prompts,
third-party attribution, splits, metrics and frozen records are unaffected.

**FC-Siam GPU follow-up:** the user-supplied RTX 4080 rerun after restoring the
original cuDNN benchmark setting passes all four fixtures at the unchanged 1e-5
score tolerance with exact geometry/type matching. The pasted report was parsed
and checked against the local saved references. DINO and FC-Siam have reported
4/4 GPU matches; SigLIP and SAM2 remain unresolved. This is four-case evidence,
not full-benchmark revalidation or ZeroGPU certification.

**Shared GPU deployment check:** the user-supplied report passes all 16 comparisons
against isolated candidate-runtime outputs with zero score error. All four models
co-reside on the RTX 4080; peak allocation is 7.817 GiB. The full pasted report
was parsed, checked for 16 successful entries and retained locally. This does not
resolve historical SigLIP/SAM2 differences. The next check is the actual Gradio
API/browser flow through a private SSH tunnel; commands are in the GPU guide.

**Browser GPU acceptance:** completed through the real Gradio API/SSH tunnel.
Two pairs and all four models produced eight live CUDA results matching shared
candidate-runtime references. Progressive results, invalid-width recovery,
second-pair reuse, overlays and JSON/native-size PNG exports passed. The frontend
build/unit checks and offline research/replay/mobile browser checks passed.
Kimi remained disabled. Evidence is in outputs/demo/browser-gpu-acceptance.
Next milestones are FC-Siam replay records, opt-in Kimi GUI verification and
then a separately validated ZeroGPU pilot/public release. Historical SigLIP/SAM2
parity and FC-Siam public-hosting permission remain unresolved.

**Local Kimi simplification:** The backend env example now contains only the API
key and budget/usage settings; FC-Siam permission and unused Hub settings were
removed from that example. The loopback-only owner bridge no longer requires
a second access code. Explicit launch/UI opt-in, ownership checks, provider cap,
cache and cross-process persistent limits remain. The generic hosted-service
access-code default is preserved. All 64 targeted Python tests pass.

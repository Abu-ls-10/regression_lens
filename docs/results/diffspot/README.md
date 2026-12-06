# DiffSpot results — all four model families

This is the canonical entry point for completed Regression Lens DiffSpot
experiments. All tracks use a Design2Code-selected configuration and frozen
threshold under [ADR 0007](../../adr/0007-frozen-full-diffspot-benchmark.md).
Test 1 measures base detection/localization; Test 2 adds the shared Kimi
verification/description stage and official description scoring.

| Track | Report and original artifacts | Evidence available |
|---|---|---|
| DINOv2 B | [DINO](dino/README.md) | Full Test 1/2, raw artifacts verified locally, independent text analysis |
| SigLIP | [SigLIP](siglip/README.md) | Full Test 1/2 aggregate reports and provenance; exploratory CLIP/UIClip results kept separate |
| SAM2 B | [SAM2](sam2/README.md) | Full Test 1 and official Test 2 report; supplementary Test 2 geometry not supplied |
| FC-Siam-diff | [FC-Siam](fc_siam_diff/README.md) | Full Test 1/2 aggregates and committed Test 1 predictions; Test 1 independently reproduced locally |

![Four-track comparison with explicit metric definitions](comparison.png)

## Headline results

All 4,400 pairs are included: 3,900 changes and 500 identical controls.
No-change specificity is 100% for every track in both tests.

| Metric | DINOv2 B | SigLIP | SAM2 B | FC-Siam-diff |
|---|---:|---:|---:|---:|
| Test 1 detection recall | 89.33% | 96.49% | 87.13% | 100.00% |
| Test 1 AUROC | 0.99999 | 0.97808 | 0.99251 | 1.00000 |
| Pointing / all changed | 95.36% | 89.46% | 33.79% | 86.49% |
| Proposal mean IoU / all changed | 0.2184 | 0.1751 | 0.1601 | 0.1631 |
| Proposal boxes / changed pairs | 3,900/3,900 | 3,900/3,900 | 3,900/3,900 | 3,391/3,900 |
| Test 2 official overall accuracy | 38.89% | 38.57% | 33.16% | 39.25% |
| Test 2 description recall | 31.05% | 30.69% | 24.59% | 31.46% |
| Correct text + accepted box IoU >= 0.5 | 4.85% | 2.77% | unavailable | 4.44% |

[Complete shared metrics](comparison.md), [CSV](comparison.csv),
[machine-readable snapshot](comparison.json).
Unavailable means missing evidence, not a zero score. SAM2's official report
does not supply its supplementary acceptance/final-localization outputs.

## Interpretation and comparability

- **Detection and descriptions are different tasks.** The official benchmark
  scores correctly named changes. Test 1 detector accuracy is supplementary
  and must not be presented as a VLM description leaderboard result.
- **Controls are identical screenshots.** FC-Siam gates predictions with raw
  pixel differences; these controls are therefore particularly easy. Its perfect
  separation does not establish perfect semantic regression detection or benign
  browser-noise rejection. None of these external runs measures that property.
- **Proposal coverage differs.** FC-Siam omits boxes on 509 changed pairs;
  DINO/SigLIP/SAM2 propose a box for every pair. Use all-changed geometry for the
  main comparison and show conditional metrics with explicit coverage.
- **Kimi receives non-null proposals independently of detector thresholds.**
  Thresholded detection, acceptance and text correctness are not a nested funnel.
  No-box cases become no-difference responses without a Kimi call.
- **No coordinate refinement occurs.** Higher IoU among retained boxes reflects
  selection, not improved geometry. Rejected boxes count as misses in all-changed
  final localization.
- **Shared downstream settings are checked.** The comparison generator checks
  frozen Kimi settings, project scorer and official-source hashes. All runs use
  the same prompt/crop settings and thinking disabled. Backbones, preprocessing,
  training budgets and box rules differ; this compares pipelines, not isolated
  architecture effects or equal compute.
- **Small differences are descriptive.** FC-Siam has 16 more correctly described
  changes than DINO; DINO has 14 more than SigLIP. Single runs and aggregate counts
  do not establish statistical superiority or explain the cause of these gaps.
- **FC-Siam preprocessing metadata needs clarification.** Its frozen description
  mentions 192px squares, while the committed adapter calls the notebook's
  whole-page prediction path (`diff_squares` controls training sampling; the
  prediction path does not tile in that mode). Confirm the run description with
  the model owner. The original frozen record is retained rather than silently
  rewritten; this documentation issue does not change the reproduced scores.
- **Published Kimi-only results are context.** Custom detector-guided prompts,
  crops, serving and reasoning settings prevent attributing a difference from
  the paper solely to detector guidance. No matched Kimi-only rerun is claimed.

## Dataset fingerprints and verification levels

The project discussion confirms a shared DiffSpot v1 ZIP across all teammates and reports name
the same release revision. Original frozen records are preserved unchanged.

| Tracks | Frozen manifest SHA256 prefix | Reconciliation |
|---|---|---|
| DINO | `f6763a5f` | Original Windows-prepared package |
| FC-Siam | `f79c6935` | Exactly reproduced by consistent LF normalization of the packaged manifest and underlying JSON/taxonomy fingerprints |
| SigLIP / SAM2 | `de40c330` | Shared ZIP origin confirmed; exact metadata difference not yet explained |

The [provenance audit](provenance-audit.json) reconstructs FC-Siam's manifest
fingerprint read-only from the DINO package. It also reproduces every FC-Siam
Test 1 supplementary metric using the unchanged local DINO annotations and
committed FC-Siam predictions. This reconciles the DINO/FC-Siam preparation
difference without editing datasets or frozen files.

DINO's full Test 1/2 scores are independently reproduced from its transferred
raw artifacts. FC-Siam's original 4,400-pair verification and judge outputs were
transferred locally on 2026-12-06. Their SHA-256 hashes match the frozen Test 2
record, and their accepted-change, correct-description and correct-control
counts reproduce the committed aggregates. The raw files remain outside Git;
this import checks artifact identity and counts, rather than claiming a full
local Test 2 rescore. SigLIP/SAM2 values here are their committed reports,
not independently reproduced raw-prediction evaluations.

## Constraints and retrospective

See [constraints and lessons learned](../../research/limitations-and-retrospective.md)
for the taxonomy mismatch, proposed 80/10/10 development design, remote judge
latency and reasoning-cost trade-offs. These are reflections and future proposals,
not changes to the completed benchmark or claims of measured improvements.

## Layout and regeneration

```text
docs/results/diffspot/
  README.md                 shared interpretation and provenance
  comparison.{md,csv,json}  generated common metrics
  comparison.png            generated figure
  provenance-audit.json      independent FC-Siam Test 1 / manifest audit
  dino/                     DINO report and curated evidence
  siglip/                   SigLIP report and separate exploratory runs
  sam2/                     SAM2 B report and curated evidence
  fc_siam_diff/             FC-Siam report and evidence
  preparation-audit.json    historical release-preparation counts
```

From the repository root:

```bash
python3 scripts/build_diffspot_comparison.py
# Optional offline FC-Siam Test 1 and preparation-fingerprint audit:
python3 scripts/build_diffspot_comparison.py --dataset /path/to/diffspot-v1
```

Install the `figures` extra for chart generation and `evaluation` for the
optional scoring audit. No model inference or paid API calls are made.

Original per-track filenames and metric contents are retained. Former report
directories contain README redirects; update JSON/JSONL file consumers to the
canonical paths above. Historical paths inside frozen metadata and immutable
GitHub source links remain provenance, not current filesystem locations.

Design2Code results remain outside this benchmark directory; see the
[results index](../README.md). The earlier [preparation audit](preparation-audit.json)
records release counts, mapping coverage and partly off-screen target boxes;
it is dataset-preparation evidence, not a model result.

Reconciliation checks: **146 tests passed, 1 skipped** (optional local `d2c_v2`
is absent). All relative documentation links resolve. Forty original non-Markdown
result artifacts retain their bytes after relocation; only the two generated
DINO audit files were refreshed. DINO's complete reports and FC-Siam's Test 1
scores reproduce locally. No training, model inference or paid API call was
required for the reconciliation.

# ConvNeXt / SAM2 results

Shared comparison: [all four tracks, metrics and provenance](../README.md).

Results for Zehao Fan / Philip's selected model, SAM 2 B (SAM2 Hiera-Tiny Siamese
encoder, trained with benign pairs on the committed 390/69-page split). Notebooks
are in [`notebooks/convnext_sam2/`](../../../../notebooks/convnext_sam2).

| File | Contents |
|---|---|
| `sam2_B.metrics.json` | Design2Code validation metrics; source of the frozen threshold |
| `sam2_B-frozen.json` | Frozen DiffSpot run spec (threshold 0.5250644683837891, checkpoint SHA-256, shared Kimi settings) |
| `test1_metrics.json` | DiffSpot Test 1 (detector only), output of `diffspot.py score-base` |
| `test2_official_scores.json` | DiffSpot Test 2 (detector + Kimi K2.5, judged by gpt-oss-120b), output of `diffspot.py score-vlm` |
| `sam2_B-kimi.jsonl` | Official Test 2 predictions: Kimi K2.5 decision and description for all 4,400 pairs, output of `diffspot_package.py` |
| `sam2_B-judged.jsonl` | gpt-oss-120b judge labels for all 4,400 pairs (959 true positives, 500 true negatives), output of `diffspot_judge.py` |

## DiffSpot summary (4,400 pairs: 3,900 changed, 500 no_diff)

The threshold was frozen on Design2Code validation before DiffSpot (ADR 0007);
nothing was tuned on DiffSpot. All runs used the PR #9 scripts with the original
mapping.md unchanged.

| Metric | Test 1: detector only | Test 2: detector + Kimi, judged |
|---|---|---|
| Overall accuracy | 0.886 | 0.332 |
| Diff recall | 0.871 (3398/3900) | 0.246 (959/3900) |
| no_diff specificity | 1.000 | 1.000 |
| Recall easy / medium / hard | 0.93 / 0.90 / 0.78 | 0.40 / 0.25 / 0.09 |

Test 1 extras: AUROC 0.993, precision 1.0; localization pointing 0.338,
mean IoU 0.160, IoU>=0.5 recall 0.009.

Kimi decisions: 1,632 accept, 2,766 reject, 2 unsure. Cost: Kimi 10.46 USD,
judge 1.02 USD (OpenRouter).

In `test1_metrics.json` the `official_metrics` block is null by design (Test 1
has no judge); the detector-only numbers are under
`supplementary.detector_only_report`.

The dataset and checkpoints are not committed.
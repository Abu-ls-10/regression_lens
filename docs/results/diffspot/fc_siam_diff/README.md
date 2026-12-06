# FC-Siam-diff on DiffSpot: Test 1 and Test 2

Shared comparison: [all four tracks, metrics and provenance](../README.md).

Integration note: the frozen preprocessing text describes 192px squares, but
the committed adapter invokes the notebook's full-page prediction path in
`diff_squares` mode. That mode controls training sampling. The frozen record
is preserved unchanged; the run description requires confirmation from the
model owner. Scorer verification and reported values are unaffected.

The FC-Siam-diff entry in the DiffSpot benchmark ([ADR 0007](../../../adr/0007-frozen-full-diffspot-benchmark.md), [workflow](../../../guides/diffspot-benchmark.md)), run on all 4,400 pairs of the pinned release.

- **Test 1:** FC-Siam-diff on its own, before Kimi.
- **Test 2:** FC-Siam-diff proposes one region per pair; Kimi K2.5 accepts or rejects it and describes the change; DiffSpot's official judge (gpt-oss-120b) grades the descriptions.

How each FC-Siam-diff output maps to the benchmark fields: [diffspot-mapping.md](../../../models/fc_siam_diff/diffspot-mapping.md).

## Setup

- **Model:** run 3 (`20261111-210302`), best checkpoint at pass 33, SHA-256 `1ab65e60…`. Chosen from its [Design2Code validation results](../../fc_siam_diff/README.md) before any DiffSpot output existed.
- **Threshold:** 0.0816, the max-F1 threshold on the 1,033 Design2Code validation pairs, used unchanged. Nothing was tuned on DiffSpot.
- **Data:** HF revision `c6dd79d5…`, prepared with `scripts/diffspot.py prepare`. Manifest SHA-256 `f79c6935…`.
- **Prediction:** `scripts/fc_siam_diffspot_predict.py`, which runs the notebook's own prediction code (192 px squares around differing pixels).
- **Box rule:** box around all pixels with change confidence above 0.5; point at the most confident pixel. If no pixel passes 0.5 there is no box, and Kimi is not called for that pair.
- **Kimi:** `moonshotai/kimi-k2.5` via OpenRouter, pinned to Amazon Bedrock, thinking off, temperature 0. Prompt `rl-verify-v1`. Inputs are both page overviews plus aligned crops with 32 px padding.
- **Judge:** official v2.0 prompt, high reasoning effort. Served by DeepInfra (4,277 pairs), Crusoe (115) and Google (8).
- **Run:** `scripts/fc_siam_diffspot_lab.sh full`, after a passing 44-pair pilot with the same code and checkpoint.
- **Cost:** $6.86 for Kimi (3,391 calls, 10.6 M prompt tokens) and $1.07 for the judge.

## Test 1: FC-Siam-diff alone

| | FC-Siam-diff | SigLIP ft4 s0 | ConvNeXt/SAM2 B |
|---|---|---|---|
| Changed pairs detected (recall) | 1.000 (3,900 / 3,900) | 0.965 | 0.871 |
| Easy / medium / hard | 1.00 / 1.00 / 1.00 | 0.96 / 0.97 / 0.96 | 0.93 / 0.90 / 0.78 |
| Identical pairs not flagged | 1.000 (500 / 500) | 1.000 | 1.000 |
| AUROC, changed vs identical | 1.000 | 0.978 | 0.993 |
| Changed pairs with a box | 0.869 (3,391) | 1.000 | — |
| Pointing (point inside target element), all changed pairs | 0.865 | 0.895 | 0.338 |
| Mean IoU with target element, all changed pairs | 0.163 | 0.175 | 0.160 |
| Boxes with IoU ≥ 0.5 | 0.108 | 0.055 | 0.009 |
| Type macro-F1, mapped types only (2,616 pairs) | 0.179 | 0.245 | no type head |

SigLIP and ConvNeXt/SAM2 numbers are from [their results](../siglip/README.md).

- **Detection is perfect, but that's expected here.** FC-Siam-diff gates its score with raw pixel differences, and DiffSpot's identical pairs are pixel-identical. Any pixel-difference detector would score the same.
- **The box is missing on 509 changed pairs.** 497 of them are colour-type changes (colour 176, border 111, opacity 109, gradient 101), and 293 are hard. A slight colour shift is detected by the score but never pushes a single pixel's confidence above 0.5.
- **When there is a box, it is on target.** The point lands on the changed element in 99.5% of boxed pairs. IoU is low because DiffSpot's target is the whole changed element, while our box covers only the changed pixels.
- **Type is weaker than on Design2Code.** Macro-F1 is 0.18, against 0.29 on Design2Code validation. Best: letter spacing (0.43), opacity (0.36). Rounded corners and margin are at 0.

## Test 2: FC-Siam-diff + Kimi, official scores

| | FC-Siam-diff + Kimi | SigLIP + Kimi | SAM2 + Kimi | Kimi alone (DiffSpot leaderboard) |
|---|---|---|---|---|
| **Overall accuracy** | **0.393** | 0.386 | 0.332 | 0.422 |
| Changed pairs correctly described (recall) | 0.315 (1,227 / 3,900) | 0.307 | 0.246 | 0.364 |
| Easy / medium / hard | 0.498 / 0.312 / 0.134 | 0.474 / 0.318 / 0.129 | 0.395 / 0.248 / 0.094 | 0.542 / 0.364 / 0.186 |
| Identical pairs answered "no difference" | 1.000 | 1.000 | 1.000 | 0.872 |
| Kimi accepted / rejected / unsure | 1,992 / 2,408 / 0 | 2,067 / 2,332 / 1 | 1,632 / 2,766 / 2 | — |

Only a `correct` judge verdict counts; `partial` does not. Kimi-alone numbers are from DiffSpot's published leaderboard and were not rerun here; its dataset revision is listed there as "TBD".

Recall by change type:

| Type | Kimi accepted | Correctly described (recall) | Correct when accepted |
|---|---|---|---|
| justify | 0.98 | 0.70 | 0.71 |
| text | 0.72 | 0.59 | 0.82 |
| letter_spacing | 0.62 | 0.46 | 0.74 |
| opacity | 0.50 | 0.30 | 0.59 |
| border | 0.41 | 0.26 | 0.64 |
| rounded | 0.41 | 0.25 | 0.61 |
| line_height | 0.47 | 0.24 | 0.50 |
| color | 0.31 | 0.24 | 0.77 |
| spacing | 0.57 | 0.24 | 0.42 |
| gradient | 0.50 | 0.23 | 0.46 |
| font_size | 0.44 | 0.21 | 0.47 |
| font_weight | 0.25 | 0.20 | 0.79 |
| position | 0.45 | 0.19 | 0.42 |

### Where changed pairs are lost

| Stage | Pairs left |
|---|---|
| Changed pairs | 3,900 |
| FC-Siam-diff proposes a box | 3,391 |
| Kimi accepts the proposed region | 1,992 |
| Judged correct | 1,227 |

1. **No box (509 pairs).** Mostly colour-type changes; see Test 1. This removes 509 opportunities to describe a change. On the selected boxed subset, on pairs that have a box, recall is 0.529 / 0.349 / 0.173 (easy / medium / hard), within 1.5 points of Kimi alone in every tier.
2. **Kimi rejects a correct box (1,399 pairs).** The point is on the changed element for 99.5% of rejected boxes, the same as for accepted ones, which shows that the point often remains on target despite rejection; it does not establish whether crop context or box extent affects Kimi. Rejection grows as the change gets smaller: Kimi accepts 47.5% of the smallest quarter of changes and 72.5% of the largest.
3. **Kimi accepts but the description is wrong (765 pairs).** 411 `missed`, 354 `partial`; 629 also mention a difference that isn't there. Kimi often describes the visible effect instead of the property, e.g. a line-height change as "the text is truncated", or a font-size change as "the text is bold".
4. **Correct and well localized together:** only 4.4% of changed pairs get a correct description *and* a final box with IoU ≥ 0.5. Kimi cannot move the box; it can only keep or drop it.

The no-box loss is FC-Siam-diff's box rule. Possible explanations for points 2 and 3 include prompt wording, visual-input context, perception limits and disabled thinking. Their individual effects have not been isolated. Changing either would be a new, exploratory round under ADR 0007, developed on Design2Code.

## Caveats

- **One checkpoint, one seed.** No multi-seed uncertainty estimate.
- **The judge is a model.** Official scores depend on gpt-oss-120b's verdicts; no human audit of a sample has been done.
- **Identical pairs score 100% automatically.** They are pixel-identical, so FC-Siam-diff never proposes a box on them. They add 500 of the 1,727 correct pairs in overall accuracy; recall on changed pairs is the more informative number.
- **The two localization targets differ.** DiffSpot's target box is the changed element, while Design2Code's is the changed pixels. IoU isn't comparable across the two.
- **Manifest hash differs from the SigLIP and SAM2 runs** (`f79c6935…` vs `de40c330…`). The HF revision, scorer, official code and Kimi prompt hashes match, and the counts (4,400 pairs, 2,616 mapped) agree. The cause was not determined.

## Files

| File | What it is |
|---|---|
| `fc_siam_diff-frozen.json` | Frozen run specification: checkpoint, threshold, preprocessing, box rule, Kimi settings, dataset and scorer hashes |
| `fc_siam_diff-run.json` | Code and checkpoint hashes the run was guarded by |
| `test1_predictions.jsonl` | Test 1 predictions, one row per pair: score, predicted type, box, point |
| `test1_metrics.json` | Test 1, output of `diffspot.py score-base`. `official_metrics` is null by design; detector numbers are under `supplementary` |
| `kimi_run.json` | Kimi run summary: settings, decisions, tokens, cost, provider |
| `judge-metadata.json` | Judge provenance: prediction, dataset and frozen hashes, judge prompt and settings |
| `test2_official_scores.json` | Official DiffSpot report, output of `diffspot.py score-vlm` |
| `test2_metrics.json` | The same, plus supplementary verification and localization metrics |

Not committed (local `outputs/diffspot/fc-siam/`), with SHA-256:

- `kimi/verification.jsonl`, Kimi decisions: `4dd6f169…`
- `kimi.jsonl`, official six-field predictions: `9a476a72…`
- `judged.jsonl`, judge labels: `2ed9397b…`

Checkpoints and the dataset are not committed either.

The original verification, judged and judge-metadata files were transferred on
2026-12-06 and checked against the artifact hashes in `test2_metrics.json`.
Both JSONL files contain 4,400 unique, matching IDs. They reproduce 1,992
accepted changes, 1,227 correct descriptions and 500 correct controls. Local
demo copies are stored under `outputs/demo/records/fc_siam_diff/`; the hosted
14-case catalog now includes their explanations and verdicts. Cases without
a proposed box retain the original skipped-Kimi status. This evidence import
does not rerun the models or change the reported benchmark metrics.

## Reproducing

```bash
bash scripts/fc_siam_diffspot_lab.sh pilot runs/20261111-210302/ckpt_best.pt --data-root <Design2Code root>
bash scripts/fc_siam_diffspot_lab.sh full  runs/20261111-210302/ckpt_best.pt --data-root <Design2Code root>
```

Needs `OPENROUTER_API_KEY` in `.env`. Rerunning the same command continues after any stop. Details: [diffspot-mapping.md](../../../models/fc_siam_diff/diffspot-mapping.md).

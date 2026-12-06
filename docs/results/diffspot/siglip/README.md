# SigLIP-512 on DiffSpot: Test 1 and Test 2

Shared comparison: [all four tracks, metrics and provenance](../README.md).

The CLIP-family entry in the DiffSpot benchmark ([ADR 0007](../../../adr/0007-frozen-full-diffspot-benchmark.md), [workflow](../../../guides/diffspot-benchmark.md)), run on all 4,400 pairs of the pinned release. The team runs every model family through the same tests and compares the differences; no overall winner is picked.

- **Test 1:** the detector on its own.
- **Test 2:** the detector proposes one region per pair; Kimi K2.5 accepts or rejects it and describes the change; DiffSpot's official judge (gpt-oss-120b) grades the descriptions.

Six more Test 1 runs (UIClip and CLIP, three seeds each) are reported separately as [exploratory](#exploratory-test-1-uiclip-and-clip). They are not part of the team comparison.

## Setup

- **Model:** SigLIP-512 (`google/siglip-base-patch16-512`, revision `753a9495…`), last 4 encoder blocks fine-tuned, self-calibrated. Run `siglip_cal_ft4_10_epochs_s0`, best-validation-AUROC checkpoint (epoch 9), SHA-256 `6e4cbff8…`.
  - **Why this one:** among the CLIP-family runs it had the best Design2Code pointing (0.61, against 0.48–0.53 for fine-tuned UIClip/CLIP). It also has the finest change map, about 13 px per cell against about 30 px. Kimi only sees a crop around the detector's box, so localization looked like the property that mattered most.
  - It was chosen from [Design2Code validation results](../../uiclip_team_split/README.md) only, before any DiffSpot output existed.
- **Threshold:** 0.2962, the max-F1 threshold on the 1,033 Design2Code validation pairs, used unchanged. Nothing was tuned on DiffSpot.
- **Data:** HF revision `c6dd79d5…`, prepared with `scripts/diffspot.py prepare`. Manifest SHA-256 `de40c330…`, identical to the [ConvNeXt/SAM2 run](https://github.com/realdevvora/csc490-project/pull/10). The scorer and Kimi prompt hashes match that run too.
- **Prediction:** `scripts/uiclip_diffspot_predict.py`, SHA-256 `e0e8c97d…`. It reproduces the validation code path: same tiling, normalization, bf16 and box rule.
  - **Check against validation:** run on 40 Design2Code validation pairs per backbone, it gave scores identical to the saved validation predictions, with the same boxes and points.
  - **One addition:** the DiffSpot scorer requires boxes and points inside the screenshot. Change-map cells lying entirely in the white padding below the image are ignored, and boxes are clipped to the image.
- **Box rule:** box around the largest connected region of change-map cells with probability ≥ 0.5. If no cell reaches it, the single highest cell. Every pair gets a box, so Kimi is called on all 4,400 pairs.
- **Kimi and judge settings:** shared with every team model, from PR #9's scripts at commit `4661e6c`.
  - **Kimi:** `moonshotai/kimi-k2.5` via OpenRouter, pinned to Amazon Bedrock, thinking off, temperature 0. Prompt `rl-verify-v1`. Inputs are both page overviews plus aligned crops with 32 px padding.
  - **Judge:** official v2.0 prompt, high reasoning effort. Served by DeepInfra (4,358 pairs) and Crusoe (42).
- **Cost:** $8.99 for Kimi (14.0 M prompt tokens) and $1.08 for the judge. One judge reply was malformed three times, which stopped the run at pair 809. The resumed run graded it and the rest; no pair was skipped.
- **Dates:** 2026-11-28 to 2026-11-29, on an RTX 5070 Ti.

## Test 1: detector only

| | SigLIP ft4 s0 | ConvNeXt/SAM2 B |
|---|---|---|
| Changed pairs detected (recall) | 0.965 (3,763 / 3,900) | 0.871 |
| Easy / medium / hard | 0.96 / 0.97 / 0.96 | 0.93 / 0.90 / 0.78 |
| Identical pairs not flagged | 1.000 (500 / 500) | 1.000 |
| AUROC, changed vs identical | 0.978 | 0.993 |
| Pointing (point inside target element) | 0.895 | 0.338 |
| Mean IoU with target element | 0.175 | 0.160 |
| Boxes with IoU ≥ 0.5 | 0.055 | 0.009 |
| Type macro-F1, mapped types only | 0.245 | no type head |

ConvNeXt/SAM2 numbers are from its [results](https://github.com/realdevvora/csc490-project/pull/10) (`docs/results/diffspot/sam2/`).

- **Detection transfers.** The threshold from Design2Code catches 96.5% of changes and flags none of the identical pairs. Recall barely drops on hard changes.
- **New change types are detected too.** 1,284 changed pairs have types with no Design2Code equivalent (text, gradient, justify, gaps). Recall on them is 0.970, against 0.963 on the mapped types.
- **Weakest types:** spacing and gradient (0.91), line height and opacity (0.93). Text and position are at 0.99–1.00.
- **Self-calibration holds.** All 500 identical pairs get the same score, 0.0858. 87 changed pairs score below it, which is why AUROC (0.978) is below what the recall suggests.
- **Points land, boxes don't fit.** The point lands on the changed element 89.5% of the time, but only 5.5% of boxes overlap it well. DiffSpot's target is the whole changed element, while our box comes from a coarse change map.
- **Type is weaker than on Design2Code.** Macro-F1 is 0.25, against 0.47 on Design2Code validation. Rounded corners are recognized well (F1 0.82); font size, margin and background colour hardly at all.

## Test 2: detector + Kimi, official scores

| | SigLIP + Kimi | ConvNeXt/SAM2 B + Kimi |
|---|---|---|
| Overall accuracy | 0.386 | 0.332 |
| Changed pairs correctly described (recall) | 0.307 (1,197 / 3,900) | 0.246 (959) |
| Easy / medium / hard | 0.474 / 0.318 / 0.129 | 0.395 / 0.248 / 0.094 |
| Identical pairs answered "no difference" | 1.000 | 1.000 |
| Kimi accepted / rejected / unsure | 2,067 / 2,332 / 1 | 1,632 / 2,766 / 2 |

Only a `correct` judge verdict counts; `partial` does not.

Recall by change type:

| Type | SigLIP + Kimi | SAM2 + Kimi |
|---|---|---|
| text | 0.56 | 0.53 |
| justify | 0.50 | 0.46 |
| letter_spacing | 0.44 | 0.40 |
| opacity | 0.36 | 0.34 |
| border | 0.35 | 0.26 |
| color | 0.30 | 0.27 |
| gradient | 0.26 | 0.18 |
| font_size | 0.23 | 0.14 |
| line_height | 0.22 | 0.11 |
| rounded | 0.21 | 0.14 |
| position | 0.19 | 0.13 |
| spacing | 0.19 | 0.10 |
| font_weight | 0.18 | 0.14 |

### Where changed pairs are lost

The 3,900 changed pairs go through each stage as follows:

| Stage | Pairs left |
|---|---|
| Changed pairs | 3,900 |
| Detector score above threshold | 3,763 |
| Kimi accepts the proposed region | 2,067 |
| Judged correct | 1,197 |

1. **Most of the loss is at Kimi, not the detector.**
   - Kimi accepts only 54% of proposals even when our point is on the changed element (3,489 pairs).
   - It accepted no region on an identical pair. It is cautious, not gullible: accepted-issue precision is 1.0 and recall 0.53.
2. **An accepted change is often described inexactly.** 57% of accepted descriptions are judged correct.
   - **Partial:** 401 have a `partial` verdict.
   - **Invented differences:** 874 also mention a difference that isn't there.
3. **Box placement matters less than expected.**
   - **Point on the target element:** 31% of pairs end correct.
   - **Point off it:** 26% still end correct. Kimi also sees both full screenshots, so it sometimes finds the change anyway.
   - That is likely why the coarse boxes cost less than their IoU suggests.
4. **Correct and well localized together:** only 2.8% of changed pairs get a correct description *and* a final box with IoU ≥ 0.5. Kimi cannot move the box; it can only keep or drop it. Mean IoU over all changed pairs falls from 0.175 to 0.110 because rejected boxes count as misses.

Improving Kimi's acceptance or descriptions would mean changing the prompt or crops. Under ADR 0007 that would be a new, exploratory round, developed on Design2Code.

## Exploratory Test 1: UIClip and CLIP

Fine-tuned UIClip and CLIP (last 4 blocks, seeds 0–2), each frozen with its own Design2Code threshold and the same box rule. They were declared before any DiffSpot result was seen. They are not team entries and were not run through Test 2.

| Run | Recall | Easy / medium / hard | Identical not flagged | AUROC | Pointing | Mean IoU | IoU ≥ 0.5 | Type macro-F1 |
|---|---|---|---|---|---|---|---|---|
| SigLIP ft4 s0 (entry) | 0.965 | 0.96 / 0.97 / 0.96 | 1.000 | 0.978 | 0.895 | 0.175 | 0.055 | 0.245 |
| UIClip ft4 s0 | 0.984 | 0.99 / 0.98 / 0.98 | 1.000 | 0.990 | 0.878 | 0.214 | 0.095 | 0.318 |
| UIClip ft4 s1 | 0.989 | 0.99 / 0.99 / 0.99 | 1.000 | 0.994 | 0.879 | 0.200 | 0.082 | 0.260 |
| UIClip ft4 s2 | 0.983 | 0.98 / 0.99 / 0.98 | 1.000 | 0.986 | 0.869 | 0.190 | 0.075 | 0.336 |
| CLIP ft4 s0 | 0.990 | 0.99 / 0.99 / 0.99 | 1.000 | 0.991 | 0.873 | 0.236 | 0.097 | 0.280 |
| CLIP ft4 s1 | 0.987 | 0.99 / 0.99 / 0.98 | 1.000 | 0.991 | 0.883 | 0.218 | 0.089 | 0.247 |
| CLIP ft4 s2 | 0.987 | 0.99 / 0.99 / 0.99 | 1.000 | 0.987 | 0.893 | 0.220 | 0.094 | 0.291 |

- **SigLIP's Design2Code pointing lead mostly disappears.** Its pointing is 0.895, against 0.869–0.893 for the others.
- **SigLIP is lower on everything else:** recall 0.965 against 0.983–0.990, and IoU 0.175 against 0.19–0.24.
  - The UIClip and CLIP seeds vary little, so the gap is probably real.
  - SigLIP has one seed, so bad luck can't be ruled out.
- **UIClip and CLIP are about tied**, as they were fine-tuned on Design2Code.

## Caveats

- **One seed for the entry.** SigLIP fine-tuned has a single training seed.
- **The judge is a model.** Official scores depend on gpt-oss-120b's verdicts; no human audit of a sample has been done yet.
- **DiffSpot tests single, isolated changes.** It filters out reflow and has no browser-rendering nuisances, so it doesn't test the benign-pair rejection the model was trained for. No identical pair was flagged, but there are no benign pairs to flag.
- **The two localization targets differ.** DiffSpot's target box is the changed element, while Design2Code's is the changed pixels. IoU isn't comparable across the two.
- **Not a Kimi-alone comparison.** Published Kimi-only DiffSpot scores aren't rerun, so this doesn't measure how much detector guidance helps.

## Files

| File | What it is |
|---|---|
| `siglip_ft4_s0-frozen.json` | Frozen run specification: checkpoint, threshold, preprocessing, box rule, Kimi settings, dataset and scorer hashes |
| `siglip_ft4_s0-predict-run.json` | Prediction run record: checkpoint, backbone revision, script hash, git state |
| `test1_metrics.json` | Test 1, output of `diffspot.py score-base`. `official_metrics` is null by design; detector numbers are under `supplementary` |
| `kimi_run.json` | Kimi run summary: settings, decisions, tokens, cost, provider |
| `judge-metadata.json` | Judge provenance: prediction, dataset and frozen hashes, judge prompt and settings |
| `test2_official_scores.json` | Official DiffSpot report, output of `diffspot.py score-vlm` |
| `test2_metrics.json` | The same, plus supplementary verification and localization metrics |
| `exploratory/<run>-frozen.json`, `exploratory/<run>-test1_metrics.json` | The six exploratory Test 1 runs |

Not committed (local `outputs/diffspot/selected-clip-family/`), with SHA-256:

- `base.jsonl`, Test 1 predictions: `01f8d2ee…`
- `kimi-full/verification.jsonl`, Kimi decisions: `65f5b3fb…`
- `kimi-official.jsonl`, official six-field predictions: `c799a7be…`
- `judged.jsonl`, judge labels: `77679cf0…`

Checkpoints and the dataset are not committed either.

## Reproducing

```bash
# Data (separate environment; see docs/guides/diffspot-benchmark.md)
python3 scripts/diffspot.py prepare --revision c6dd79d5e1c0cbb4e7ca234c9f53c418a75e30ce --out data/external/diffspot-full

# Test 1 (training environment, GPU)
python scripts/uiclip_diffspot_predict.py outputs/team_split/siglip_cal_ft4_10_epochs_s0 \
    --dataset data/external/diffspot-full --out outputs/diffspot/selected-clip-family/base.jsonl
python3 scripts/diffspot.py score-base --dataset data/external/diffspot-full \
    --frozen docs/results/diffspot/siglip/siglip_ft4_s0-frozen.json --run selected-clip-family \
    --predictions outputs/diffspot/selected-clip-family/base.jsonl --out outputs/diffspot/selected-clip-family/test1
```

Test 2 uses PR #9's `diffspot_kimi.py`, `diffspot_package.py` and `diffspot_judge.py`, then `diffspot.py judge-inputs` and `score-vlm`, as in the ConvNeXt/SAM2 notebook. It needs `OPENROUTER_API_KEY` in `.env`.

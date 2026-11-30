# DINOv2 B on DiffSpot — Test 1 and Test 2

Verified locally 2026-11-30 from the lab result bundle. This report evaluates
one original v1 DINOv2 B checkpoint (seed 490, update 2,000), selected using
Design2Code. No DiffSpot training or threshold/prompt tuning was performed.
The threshold is **0.7153723835945129** from its 1,033-pair validation metrics.
See [ADR 0007](../../adr/0007-frozen-full-diffspot-benchmark.md).

![Separate detection, localization and text outcomes](results.png)

## Detection and description

All denominators cover the pinned release: 3,900 changed pairs and 500
identical controls. Test 1 detection and Test 2 description metrics have
different success definitions; a lower Test 2 value is not a direct measure
of a decline in binary detection ability.

| Measure | Result | Meaning |
|---|---:|---|
| DINO detection accuracy | 90.55% | 3,484 changes + 500 controls correct / 4,400 |
| DINO precision / recall / F1 | 1.0000 / 0.8933 / 0.9437 | Frozen Design2Code threshold |
| DINO AUROC | 0.9999933 | Changed vs identical, not benign browser variation |
| No-change specificity, both tests | 100% | 500/500 controls |
| Kimi accepted-issue precision / recall / F1 | 1.0000 / 0.5395 / 0.7009 | Acceptance alone, without judge correctness |
| Official description recall | 31.05% | 1,211/3,900 changes correctly described |
| Official overall accuracy | 38.89% | (1,211 + 500)/4,400 |
| Correct text among accepted changes | 57.56% | 1,211/2,104 accepted changed pairs |
| Partial text among accepted changes | 19.53% | 411/2,104 |
| Missed text among accepted changes | 22.91% | 482/2,104 |

Kimi accepted 2,104 pairs, rejected 2,292 and returned unsure on four. The
accepted changed-pair text categories are disjoint. Hallucinations are an
additional overlapping dimension: 922 accepted descriptions contain 1,038
hallucinated claims. The official reducer can count a changed pair as correct
if it contains a correct mutation description even when it also contains an
invented claim. Hallucinations must therefore be reported separately.

The frozen threshold diagnostic at 95% recall is not used to replace the
selected operating threshold. Mutation-type classification remains unavailable;
operator recall breakdowns group results by ground truth only during scoring.

## Localization and joint success

| Measure | DINO proposals | After Kimi |
|---|---:|---:|
| Returned boxes on changed pairs | 3,900/3,900 | 2,104/3,900 |
| Pointing, all changed pairs | 95.36% | 51.44% |
| Mean IoU, all changed pairs | 0.2184 | 0.1398 |
| Mean IoU, returned boxes only | 0.2184 | 0.2591 |
| Detected/accepted and IoU >= 0.5, all changed | 10.95% | 9.00% |
| Correct description + accepted box IoU >= 0.5 | — | **4.85% (189/3,900)** |

The target is the visible intersection of DiffSpot's changed element, not a
Design2Code changed-pixel box. Kimi retains or removes proposals; coordinates
never change. Improved conditional IoU reflects selection, not box refinement.
Rejected/missing boxes count as zero in the all-changed measures. Proposal
localized recall also requires the DINO score to reach the threshold; it is
not simply the fraction of proposals whose IoU reaches 0.5.

## The stages are not a nested funnel

Kimi sees every non-null proposal regardless of the DINO score. Every pair,
including controls, has a DINO box under the existing fallback rule.

| Changed pairs | Kimi accepts | Kimi rejects/unsure |
|---|---:|---:|
| DINO score >= threshold | 1,956 | 1,528 |
| DINO score < threshold | 148 | 268 |

This separates verification errors from thresholded detection and avoids
assuming that all accepted pairs were originally detected.

## Difficulty and operator breakdowns

| Difficulty | Test 1 detection recall | Test 2 description recall |
|---|---:|---:|
| Easy | 91.15% | 48.38% |
| Medium | 93.00% | 31.23% |
| Hard | 83.85% | 13.54% |

Complete per-operator, taxonomy and localization metrics are preserved in
[Test 1](test1_metrics.json) and [Test 2](test2_metrics.json). Unmapped types
remain in detection/localization/description evaluation.

## Merged team reports: provisional comparison

Read from main at `07aaaf88a2058e443133e01698dfd44067716e63`, after PRs #9,
#10 and #11 merged. DINO values are independently rescored here; peer values
are their committed reports, not independently rescored peer predictions.
**The user confirms all teammates used the same DiffSpot v1 ZIP. The differing
prepared-manifest hashes remain a provenance note, not evidence of a different
benchmark corpus. These single-run results do not establish statistical superiority.**

| Measure | DINOv2 B | SigLIP | SAM2 B |
|---|---:|---:|---:|
| Test 1 detection recall | 89.33% | 96.49% | 87.13% |
| Test 1 AUROC | 0.999993 | 0.978077 | 0.992510 |
| Proposal pointing | 95.36% | 89.46% | 33.79% |
| Proposal mean IoU | 0.2184 | 0.1751 | 0.1601 |
| Test 2 official overall accuracy | 38.89% | 38.57% | 33.16% |
| Test 2 description recall | 31.05% | 30.69% | 24.59% |

The DINO/SigLIP description difference is 14 correct pairs; these single runs
do not establish statistical superiority. Main supplies the FC-Siam pipeline
but no completed FC-Siam DiffSpot metric files were found in that snapshot.

Sources: [SigLIP report](https://github.com/realdevvora/csc490-project/blob/07aaaf88a2058e443133e01698dfd44067716e63/docs/results/siglip_diffspot/README.md),
[SAM2 report](https://github.com/realdevvora/csc490-project/blob/07aaaf88a2058e443133e01698dfd44067716e63/docs/results/convnext_sam2/README.md).
[Peer provenance audit](peer_provenance.json) confirms identical frozen Kimi
settings, scorer, official-source and D2C-split hashes, but different dataset
manifest hashes.

## Reproducibility and verification

- [Frozen configuration](frozen.json): checkpoint SHA256, selected seed,
  threshold, preprocessing, box rule, dataset/scorer fingerprints and Kimi settings.
- Kimi uses the team's `rl-verify-v1` prompt, temperature 0, thinking disabled,
  16,384 maximum output tokens, both overviews and aligned crops padded by 32px.
  Provider: Amazon Bedrock. [Actual Kimi run summary](kimi_run.json).
- Judge: official v2.0 prompt/reducer, gpt-oss-120b, high reasoning effort.
  Actual providers: DeepInfra (3,921), Crusoe (472), Google (7).
  [Judge metadata](judge-metadata.json).
- Full Kimi cost: $8.8998; judging: $1.1429; combined: **$10.0427**.
  These totals exclude the separately paid pilot.
- Both complete saved scorer outputs were reproduced exactly on the local
  prepared dataset. This checks complete coverage, valid geometry, accepted-box
  preservation, descriptions, prediction hashes and judge-label reduction.
  [Verification and artifact hashes](verification.json).
- The checkpoint itself remains on the lab. Four-pair real-checkpoint parity
  passed there, as reported by the user; local verification did not rerun DINO.
- **Shared dataset origin confirmed by the user on 2026-11-30:** all teammates
  used the same DiffSpot v1 ZIP. This run's manifest (`f6763a5f?`) differs from
  the peer frozen records (`de40c330?`); the cause is not established. Identical
  untouched manifest bytes would have identical hashes, so extraction-origin
  confirmation does not explain subsequent metadata generation or changes.
  The discrepancy alone does not prove different images or annotations. If
  needed, compare existing manifest fields first; do not regenerate data or
  rerun experiments solely for this difference. Peer ZIP checksums and unchanged
  extraction were not independently inspected. Keep frozen files unchanged.

Official scoring is applied to a custom detector-guided input/prompt protocol;
this is not a verbatim VLM-only leaderboard submission. Perfect rejection of
identical controls does not establish robustness to benign browser differences.
One checkpoint and one API run provide no seed/provider uncertainty estimate.

## Regenerate

### Run the adapter

Install the project's `dino` and `evaluation` extras in your model environment.
Create a local ignored model config with `checkpoint` (absolute path),
`checkpoint_sha256` (the actual hash), and `device` (`cuda` or `cpu`). The checkpoint
directory must retain its original `config.json` and `complete.json`. The adapter
loads the pinned backbone and validates its saved preprocessing contract.

```bash
python3 scripts/dino_diffspot.py parity \
  --model-config /path/to/model-config.json \
  --evaluation /path/to/dinov2_validation/B_seed490_step2000 \
  --data-root /path/to/d2c_v3 --n 4 --out outputs/parity.jsonl
python3 scripts/dino_diffspot.py predict \
  --model-config /path/to/model-config.json \
  --dataset /path/to/diffspot-v1 --out outputs/dino-base.jsonl
```

Parity needs saved validation predictions, their parent evaluation config and
raw maps. Use a fresh output path; partial outputs are preserved, and DINO
inference does not resume automatically. For the shared smoke runner, the adapter
factory is `regression_lens.models.dino_diffspot:create_predictor`. Full Test 1/2
scoring uses `scripts/diffspot.py`; paid inference uses the existing main-branch
Kimi/package/judge scripts and a locally configured OpenRouter key. The reporting
command below is offline and never reads API credentials.

### Verify and regenerate aggregate results

From the repository root, using the transferred bundle extracted outside Git:

```bash
python3 scripts/report_dino_diffspot.py \
  --bundle outputs/dino-diffspot-results \
  --dataset /path/to/diffspot-v1 \
  --peer-ref 07aaaf88a2058e443133e01698dfd44067716e63
```

This verifies and republishes aggregate JSON, [CSV](metrics.csv),
[text-quality breakdowns](text_quality.json) and the chart without model/API
calls. Raw responses, individual predictions, annotations, images and weights
remain local under ignored outputs/data paths.

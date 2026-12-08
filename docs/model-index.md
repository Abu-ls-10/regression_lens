# Model and experiment directory

Updated 2026-12-08. Implementations, historical results and proposals have
different maturity levels. No model is declared the overall winner.

## Code and workflows

| Family | Implementation | Training / experiments | Selected external run |
|---|---|---|---|
| DINOv2 / DINOv3 | [Spatial head](../src/regression_lens/models/dino_head.py), [runtime](../src/regression_lens/models/dino_runtime.py), [DiffSpot adapter](../src/regression_lens/models/dino_diffspot.py) | [A/B/C launcher](../scripts/run_dino_head_experiments.sh), [training-free baseline](../scripts/run_dino_fullpage.py), [exploration notebook](../notebooks/dino_exploration.ipynb) | [DINOv2 B](results/diffspot/dino/README.md) |
| UIClip / CLIP / SigLIP | [Shared Siamese detector](../src/regression_lens/models/uiclip.py) | [Training script](../scripts/train_uiclip.py), [experiment launcher](../scripts/run_clip_siglip_experiments.sh) | [SigLIP-512](results/diffspot/siglip/README.md) |
| ConvNeXt / SAM2 | [Extracted Siamese encoder](../src/regression_lens/demo/sam_model.py) | [Notebook workflow](../notebooks/convnext_sam2/README.md) | [SAM2 B](results/diffspot/sam2/README.md) |
| FC-Siam-diff | [SiamUnet_diff](../src/regression_lens/models/fc_siam_diff.py) | [Notebook workflow](../notebooks/fc_siam_diff/README.md), [prediction exporter](../scripts/export_fc_siam_predictions.py) | [FC-Siam-diff](results/diffspot/fc_siam_diff/README.md) |

The [shared package guide](../src/regression_lens/models/README.md) explains code
locations. The top-level [models directory](../models/README.md) is a navigation
and compatibility entry point; its FC-Siam subdirectory is retained for legacy
commands, not as the list of supported models. No duplicate model folders are
needed. ConvNeXt/SAM2's extracted class remains at its existing inference path
to preserve imports and deployment packaging.

The [demo model registry](../configs/demo.models.json) records the four selected
checkpoint identities and validation thresholds. It is an artifact template,
not a training configuration or a replacement for the frozen evaluation records.
Shared inference adapters live in [demo/adapters.py](../src/regression_lens/demo/adapters.py).

## Evaluation evidence

| Track | Entry points | Evidence / limitations |
|---|---|---|
| DINOv2/v3 | `scripts/dino_heads.py`, `run_dino_fullpage.py`; `src/regression_lens/models/dino_*.py` | [Verified A/B/C report](results/dino/trained-validation-results.md). Three trained seeds; preserve v1/v2 crop namespaces. Type unavailable; IoU is a separate fixed-rule extension. [DINOv2 B + Kimi DiffSpot report](results/diffspot/dino/README.md) now verified; shared ZIP origin confirmed; manifest metadata differs. |
| UIClip/CLIP/SigLIP | `scripts/train_uiclip.py`, `run_all_experiments.sh`; `src/regression_lens/models/uiclip.py` | [Team-split results](results/uiclip_team_split/README.md); [DiffSpot Test 1/Test 2](results/diffspot/siglip/README.md) for the SigLIP-512 entry plus six exploratory UIClip/CLIP Test 1 runs. Older `results/uiclip/` uses a different split. `run_all_experiments.sh` runs this track, not all team models. |
| ConvNeXt/SAM2 encoder | [Team notebook](../notebooks/convnext_sam2/CSC490_ConvNeXt_SAM2_team.ipynb) | Correct team split reported. [SAM2 B DiffSpot Test 1/2](results/diffspot/sam2/README.md) now available. D2C rounded notebook metrics still need shared rescoring. SAM2 is an encoder classifier, not a mask decoder. |
| FC-Siam-diff | [Workflow/notebook](../notebooks/fc_siam_diff/README.md); `scripts/export_fc_siam_predictions.py`, `plot_fc_siam_results.py`; `src/regression_lens/models/fc_siam_diff.py` | [D2C scorer results](results/fc_siam_diff/README.md); [DiffSpot Test 1/2](results/diffspot/fc_siam_diff/README.md). 1,033 validation pairs; localization covers 729/826 regressions. Pixel-diff veto and single-run evidence limit direct comparison. |
| VLM/DiffSpot | [Diagnosis specification](design/vlm-diagnosis-format.md), ADR 0007 | Dataset/scoring foundation now exists; see [workflow](guides/diffspot-benchmark.md) and ADR 0007. DINO Test 1/2 is [verified](results/diffspot/dino/README.md). All four tracks are in the [shared DiffSpot report](results/diffspot/README.md); shared ZIP provenance is recorded. DINO/FC-Siam line-ending fingerprints are reconciled. |

The shared contract is [prediction JSONL/scoring](design/prediction-format.md), using
the unchanged 390/69-page split with 25 exclusions. Name checkpoint, threshold
rule, seeds, data revision and localization support in every comparison. DINO
and CLIP-family resolutions/budgets differ; comparisons are not architecture-only
or equal-compute. Coordinates are always original screenshot pixels. Missing
outputs mean unavailable, not zero. Mutation IDs must never enter VLM prompts.

Data-generation notebooks live in `data/scripts/`, model notebooks in
`notebooks/`, reusable importable Python in `src/`, stable CLI entry points in
`scripts/`, curated evidence in `docs/results/`, and local runs in ignored
`outputs/`. FC-Siam legacy imports and CLI names forward to the canonical files; see its workflow for moved notebook/result paths.

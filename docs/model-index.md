# Model and experiment directory

Updated 2026-11-30. Implementations, historical results and proposals have
different maturity levels. No model is declared the overall winner.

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

# Experiment results

Results are grouped by evaluation dataset. Curated metrics, figures and small
prediction evidence are versioned; datasets, checkpoints and raw local runs
remain ignored. Availability and verification differ by track.

## External evaluation: DiffSpot

Use the [shared four-track report](diffspot/README.md) for Test 1 detection and
localization, Test 2 descriptions, comparison tables, coverage and provenance.
Canonical model directories are `diffspot/dino/`, `diffspot/siglip/`,
`diffspot/sam2/` and `diffspot/fc_siam_diff/`.

## Internal evaluation: Design2Code

| Track | Report | Notes |
|---|---|---|
| DINOv2/v3 | [A/B/C experiments](dino/trained-validation-results.md) | Original v1; three trained seeds and separate fixed-rule box extension |
| CLIP/UIClip/SigLIP | [Team split](uiclip_team_split/README.md) | Use the team split for current comparisons |
| FC-Siam-diff | [Validation results](fc_siam_diff/README.md) | Conditional localization coverage must remain explicit |
| ConvNeXt/SAM2 | [Team notebook](../../notebooks/convnext_sam2/CSC490_ConvNeXt_SAM2_team.ipynb) | D2C notebook metrics and shared scorer use different threshold rules |

`uiclip/` contains historical results from an older split. Preserve them as
history, not as interchangeable team-split measurements. Validation-selected
Design2Code scores and externally evaluated DiffSpot scores must be labelled
separately. Previous DiffSpot report paths retain README compatibility links.

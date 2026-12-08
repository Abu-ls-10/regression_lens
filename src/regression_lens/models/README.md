# Shared model code

This package contains reusable model definitions and DINO inference helpers.
Imports stay in individual modules so installing the core package does not
require every model's optional dependencies.

| Family | Model definitions | Inference integration |
|---|---|---|
| DINOv2 / DINOv3 | [Paired spatial head](dino_head.py) | [Runtime](dino_runtime.py), [DiffSpot adapter](dino_diffspot.py) |
| UIClip / CLIP / SigLIP | [Siamese detector and loss](uiclip.py) | [Demo adapters](../demo/adapters.py) |
| ConvNeXt / SAM2 | [Siamese encoder model](../demo/sam_model.py) | [Demo adapters](../demo/adapters.py) |
| FC-Siam-diff | [SiamUnet_diff](fc_siam_diff.py) | [Demo adapters](../demo/adapters.py) and [exporter](../../../scripts/export_fc_siam_predictions.py) |

ConvNeXt/SAM2 training is maintained in the [team notebook workflow](../../../notebooks/convnext_sam2/README.md).
Its extracted inference model remains in `demo/sam_model.py`; keeping that path
preserves deployment packages and existing imports. The other modules likewise
retain their current names and checkpoint class definitions.

See the [model index](../../../docs/model-index.md) for training commands,
selected configurations and evaluation evidence. The top-level
[`models/fc_siam_diff/`](../../../models/fc_siam_diff/README.md) contains legacy
forwarders, not another implementation.

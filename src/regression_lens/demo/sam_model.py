"""Model class from team notebook cell 4; inference does not execute Colab setup."""

import torch
from torch import nn
from torch.nn import functional as F


class SiameseNet(nn.Module):
    """Shared backbone -> fuse [F_ref, F_cand, |F_ref - F_cand|] per location -> avg+max pool -> 1 logit."""

    def __init__(self, backbone, pretrained=True):
        super().__init__()
        if backbone == "convnext":
            from torchvision import models

            w = models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1 if pretrained else None
            self.trunk, ch = (models.convnext_tiny(weights=w).features, 768)
        else:
            import timm

            self.trunk = timm.create_model(
                "sam2_hiera_tiny.fb_r896",
                pretrained=pretrained,
                features_only=True,
                out_indices=(-1,),
            )
            ch = self.trunk.feature_info.channels()[-1]
        self.fuse = nn.Sequential(
            nn.Conv2d(ch * 3, 256, 1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, 3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
        )
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(512, 1))

    def feat(self, x):
        f = self.trunk(x)
        return f[-1] if isinstance(f, (list, tuple)) else f

    def forward(self, a, b):
        fa, fb = (self.feat(a), self.feat(b))
        x = self.fuse(torch.cat([fa, fb, (fa - fb).abs()], 1))
        x = torch.cat(
            [F.adaptive_avg_pool2d(x, 1), F.adaptive_max_pool2d(x, 1)], 1
        ).flatten(1)
        return self.head(x).squeeze(1)

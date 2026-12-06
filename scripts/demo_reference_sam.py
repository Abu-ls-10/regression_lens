"""Original SAM2 inference definitions extracted by AST; no training cells execute."""
import os
import torch
import numpy as np
from PIL import Image
from torch import nn
from torch.nn import functional as F

def load_pair(r):
    """Both screenshots on one white canvas; H_common = rows that both pages really have."""
    ref = Image.open(os.path.join(DATA_ROOT, r['reference_path'])).convert('RGB')
    cand = Image.open(os.path.join(DATA_ROOT, r['candidate_path'])).convert('RGB')
    W = max(ref.width, cand.width, TILE)
    H = max(ref.height, cand.height, TILE)
    H_common = max(min(ref.height, cand.height), TILE)

    def pad(img):
        if img.size == (W, H):
            return img
        c = Image.new('RGB', (W, H), 'white')
        c.paste(img, (0, 0))
        return c
    return (pad(ref), pad(cand), W, H, H_common)

class SiameseNet(nn.Module):
    """Shared backbone -> fuse [F_ref, F_cand, |F_ref - F_cand|] per location -> avg+max pool -> 1 logit."""

    def __init__(self, backbone, pretrained=True):
        super().__init__()
        if backbone == 'convnext':
            from torchvision import models
            w = models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1 if pretrained else None
            self.trunk, ch = (models.convnext_tiny(weights=w).features, 768)
        else:
            import timm
            self.trunk = timm.create_model('sam2_hiera_tiny.fb_r896', pretrained=pretrained, features_only=True, out_indices=(-1,))
            ch = self.trunk.feature_info.channels()[-1]
        self.fuse = nn.Sequential(nn.Conv2d(ch * 3, 256, 1), nn.BatchNorm2d(256), nn.ReLU(inplace=True), nn.Conv2d(256, 256, 3, padding=1), nn.BatchNorm2d(256), nn.ReLU(inplace=True))
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(512, 1))

    def feat(self, x):
        f = self.trunk(x)
        return f[-1] if isinstance(f, (list, tuple)) else f

    def forward(self, a, b):
        fa, fb = (self.feat(a), self.feat(b))
        x = self.fuse(torch.cat([fa, fb, (fa - fb).abs()], 1))
        x = torch.cat([F.adaptive_avg_pool2d(x, 1), F.adaptive_max_pool2d(x, 1)], 1).flatten(1)
        return self.head(x).squeeze(1)

def tile_starts(length):
    s = list(range(0, max(1, length - TILE + 1), STRIDE))
    if s[-1] != length - TILE:
        s.append(length - TILE)
    return s

@torch.no_grad()
def predict_pair(model, r, name, bs=16):
    ref, cand, W, H, Hc = load_pair(r)
    boxes = [(x, y) for y in tile_starts(Hc) for x in tile_starts(W)]
    probs = []
    for k in range(0, len(boxes), bs):
        ch = boxes[k:k + bs]
        a = torch.stack([NORM(ref.crop((x, y, x + TILE, y + TILE))) for x, y in ch]).to(device)
        c = torch.stack([NORM(cand.crop((x, y, x + TILE, y + TILE))) for x, y in ch]).to(device)
        with torch.autocast('cuda'):
            probs += torch.sigmoid(model(a, c).float()).cpu().tolist()
    j = int(np.argmax(probs))
    x, y = boxes[j]
    return {'sample_id': r['sample_id'], 'score': float(probs[j]), 'op_pred': None, 'box': [float(x), float(y), float(TILE), float(TILE)], 'point': [float(x + TILE / 2), float(y + TILE / 2)], 'model': name, 'format_version': 1}

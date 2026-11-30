"""Image-only adapter preserving the v1 DINO spatial-head evaluation recipe."""
import math
from pathlib import Path

import numpy as np
import torch

from regression_lens.evaluation.dino_boxes import heatmap_box
from regression_lens.evaluation.tiling import window_origins, add_patch_map, summarize_map
from regression_lens.models.dino_head import SpatialHead, weak_targets
from regression_lens.models.dino_runtime import Backbone, MODELS, crop_image, sha, read


class Predictor:
    def __init__(self, backbone, head, device):
        self.backbone, self.head, self.device = backbone, head.eval(), device

    @torch.inference_mode()
    def __call__(self, expected, actual):
        images = [expected.convert('RGB'), actual.convert('RGB')]
        width, height = (max(im.size[i] for im in images) for i in (0, 1))
        shape = (math.ceil(height/2), math.ceil(width/2))
        total = np.zeros(shape, np.float32)
        count = np.zeros(shape, np.uint16)
        valid = np.zeros(shape, bool)
        for image in images:
            valid[:math.ceil(image.height/2), :math.ceil(image.width/2)] = True
        score = 0.
        for x, y in window_origins(width, height):
            crop = [x, y, x+448, y+448]
            features = self.backbone.features([crop_image(im, crop) for im in images])
            geometry = dict(size_ref=images[0].size, size_cand=images[1].size,
                            label='no_change')  # dimensions only; no annotation
            weights = weak_targets(geometry, crop, self.backbone.patch)['valid'][None].to(self.device)
            detection, location = self.head(features[:1], features[1:], weights)
            score = max(score, detection.sigmoid().item())
            add_patch_map(total, count, location.sigmoid()[0].cpu().numpy(),
                          x, y, self.backbone.patch)
        if not np.all(count[valid] > 0):
            raise ValueError('Uncovered image area')
        values = total/np.maximum(count, 1)
        point = summarize_map(values, valid)['point']
        point = [min(point[0], width-.5), min(point[1], height-.5)]
        box, _ = heatmap_box(values, valid, width, height)
        return dict(score=score, point=point, box=box)


def create_predictor(config):
    checkpoint = Path(config['checkpoint']).resolve()
    fingerprint = sha(checkpoint)
    if config.get('checkpoint_sha256') != fingerprint:
        raise ValueError('Checkpoint SHA256 mismatch; supply the frozen fingerprint')
    payload = torch.load(checkpoint, map_location='cpu', weights_only=True)
    saved = payload['config']
    if saved != read(checkpoint.parent/'config.json'):
        raise ValueError('Checkpoint/run configuration mismatch')
    if payload['step'] not in read(checkpoint.parent/'complete.json')['checkpoints']:
        raise ValueError('Checkpoint is not from a completed run')
    if saved['cache'].get('smoke') or saved['cache']['manifest'].get('smoke'):
        raise ValueError('Smoke checkpoint cannot enter the benchmark')
    model = saved['cache']['model']
    if saved['cache']['model_revision'] != MODELS[model][1]:
        raise ValueError('Backbone revision mismatch')
    device = config.get('device', 'cuda')
    torch.set_num_threads(4)
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    backbone = Backbone(model, device)
    if saved['cache']['backbone'] != backbone.config():
        raise ValueError('Backbone/preprocessing contract changed')
    head = SpatialHead().to(device).eval()
    head.load_state_dict(payload['state_dict'], strict=True)
    return Predictor(backbone, head, device)

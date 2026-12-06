"""Image-only wrappers preserving the selected experiments' prediction recipes."""

import json
import math
import tempfile
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy import ndimage
from torchvision import transforms


def load_adapter(model_id, profile, device):
    if model_id == "dino":
        from regression_lens.models.dino_diffspot import create_predictor

        checkpoint = Path(profile["checkpoint"])
        for key, filename in (("config", "config.json"), ("complete", "complete.json")):
            if Path(profile[key]).resolve() != (checkpoint.parent / filename).resolve():
                raise ValueError(f"DINO {filename} must be adjacent to its checkpoint")
        return create_predictor(
            dict(
                checkpoint=str(checkpoint),
                checkpoint_sha256=profile["checkpoint_sha256"],
                device=device,
            )
        )
    if model_id == "fc_siam_diff":
        return FC(profile, device)
    if model_id == "siglip":
        return Siglip(profile, device)
    if model_id == "sam2":
        return SAM(profile, device)
    raise ValueError("Unknown model")


class FC:
    def __init__(self, profile, device):
        from regression_lens.models.fc_siam_diff import SiamUnet_diff
        from .fc_recipe import RECIPE

        cfg = json.loads(Path(profile["config"]).read_text())
        operators = profile.get("operators") or cfg.get("OPS")
        if not operators or len(operators) != 13:
            raise ValueError(
                "Supply FC-Siam's original 13-item operator ordering in the manifest"
            )
        if cfg.get("INPUT_MODE") not in ("diff_squares", "random_squares"):
            raise ValueError(
                "This adapter supports the selected native full-page prediction path only"
            )
        model = SiamUnet_diff(3, 14).to(device).eval()
        model.load_state_dict(
            torch.load(profile["checkpoint"], map_location="cpu", weights_only=True)[
                "model"
            ],
            strict=True,
        )
        model.requires_grad_(False)
        required = (
            "GATE_WITH_DIFF",
            "PIXEL_THRESHOLD",
            "TOP_N",
            "SCORE_RULE",
            "OP_RULE",
            "BOX_RULE",
            "POINT_RULE",
            "BF16",
        )
        if any(k not in cfg for k in required):
            raise ValueError("FC-Siam run configuration is incomplete")
        self.device = device
        self.ns = dict(
            torch=torch,
            np=np,
            ndimage=ndimage,
            net=model,
            OPS=operators,
            amp=dict(
                device_type=device,
                dtype=torch.bfloat16,
                enabled=device == "cuda" and cfg["BF16"],
            ),
            **{k: cfg[k] for k in required},
        )
        exec(compile(RECIPE, "fc_recipe", "exec"), self.ns)

    @torch.inference_mode()
    def __call__(self, a, b):
        size = (max(a.width, b.width), max(a.height, b.height))
        arrays = []
        for im in (a, b):
            canvas = Image.new("RGB", size, "white")
            canvas.paste(im)
            arrays.append(np.asarray(canvas))
        diff = torch.from_numpy(np.any(arrays[0] != arrays[1], axis=2)).to(self.device)
        tensors = [self.ns["to_tensor"](im).to(self.device) for im in arrays]
        # The original FC-Siam notebook enables cuDNN benchmarking in setup.
        # Preserve that recipe without leaking its global flag to other models.
        previous_benchmark = torch.backends.cudnn.benchmark
        try:
            torch.backends.cudnn.benchmark = True
            p = self.ns["predict"](*tensors, diff)[1]
        finally:
            torch.backends.cudnn.benchmark = previous_benchmark
        result = self.ns["page_record"](p, diff)
        return {k: result[k] for k in ("score", "box", "point", "op_pred", "op_second")}


class Siglip:
    def __init__(self, profile, device):
        from regression_lens.models.uiclip import SiameseDetector

        self.cfg = json.loads(Path(profile["config"]).read_text())
        cfg = self.cfg
        self.device = device
        self.model = SiameseDetector(
            cfg["checkpoint"],
            len(cfg["operators"]),
            cfg["train_last_n"],
            self_calibrate=not cfg.get("no_self_calibration", True),
            revision=profile["backbone_revision"],
        )
        state = torch.load(profile["checkpoint"], map_location="cpu", weights_only=True)
        if set(state) != {
            n for n, p in self.model.named_parameters() if p.requires_grad
        }:
            raise ValueError(
                "SigLIP checkpoint is not the expected trainable-parameter state"
            )
        self.model.load_state_dict(state, strict=False)
        self.model.to(device).eval().requires_grad_(False)

    @torch.inference_mode()
    def __call__(self, a, b):
        from regression_lens.data.pairs import image_rows, load_tiles, patches_to_cells
        from regression_lens.evaluation.metrics import largest_component_box, peak_point

        e = self.cfg["encoder"]
        tile = e["tile"]
        width = math.ceil(1280 / tile) * tile
        scale = width / a.width
        rows = max(image_rows(im.height, scale, tile) for im in (a, b))
        with tempfile.TemporaryDirectory() as tmp:
            tensors = []
            for name, im in zip(("a", "b"), (a, b)):
                p = Path(tmp) / f"{name}.png"
                im.save(p)
                tensors.append(
                    load_tiles(
                        p,
                        scale,
                        rows,
                        width,
                        tile,
                        torch.tensor(e["mean"]).view(3, 1, 1),
                        torch.tensor(e["std"]).view(3, 1, 1),
                    ).to(self.device)
                )
            with torch.autocast(
                self.device, dtype=torch.bfloat16, enabled=self.device == "cuda"
            ):
                patches, score, types = self.model(*tensors)
        grid = (rows, width // tile)
        values = patches_to_cells(patches.float().sigmoid(), grid).cpu().numpy()
        cell = e["patch"] / scale
        w = max(a.width, b.width)
        h = max(a.height, b.height)
        values = values[: math.ceil(h / cell - 1e-9), : math.ceil(w / cell - 1e-9)]
        x, y, bw, bh = largest_component_box(values, self.cfg["map_threshold"], cell)
        px, py = peak_point(values, cell)
        return dict(
            score=float(score.float().sigmoid()),
            op_pred=self.cfg["operators"][int(types.argmax())],
            box=[
                float(min(x, w)),
                float(min(y, h)),
                float(min(x + bw, w) - min(x, w)),
                float(min(y + bh, h) - min(y, h)),
            ],
            point=[float(min(px, w - 0.5)), float(min(py, h - 0.5))],
        )


class SAM:
    def __init__(self, profile, device):
        from .sam_model import SiameseNet

        self.device = device
        self.model = SiameseNet("sam2", pretrained=False).to(device).eval()
        self.model.load_state_dict(
            torch.load(profile["checkpoint"], map_location="cpu", weights_only=True),
            strict=True,
        )
        self.model.requires_grad_(False)
        self.norm = transforms.Compose(
            [
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ]
        )

    @torch.inference_mode()
    def __call__(self, a, b):
        w = max(a.width, b.width, 512)
        h = max(a.height, b.height, 512)
        hc = max(min(a.height, b.height), 512)
        images = []
        for im in (a, b):
            canvas = Image.new("RGB", (w, h), "white")
            canvas.paste(im)
            images.append(canvas)

        def starts(n):
            s = list(range(0, max(1, n - 512 + 1), 384))
            if s[-1] != n - 512:
                s.append(n - 512)
            return s

        boxes = [(x, y) for y in starts(hc) for x in starts(w)]
        probs = []
        for i in range(0, len(boxes), 16):
            tensors = [
                torch.stack(
                    [
                        self.norm(im.crop((x, y, x + 512, y + 512)))
                        for x, y in boxes[i : i + 16]
                    ]
                ).to(self.device)
                for im in images
            ]
            with torch.autocast(self.device, enabled=self.device == "cuda"):
                probs.extend(self.model(*tensors).float().sigmoid().cpu().tolist())
        j = int(np.argmax(probs))
        x, y = boxes[j]
        ow = max(a.width, b.width)
        oh = max(a.height, b.height)
        return dict(
            score=float(probs[j]),
            op_pred=None,
            box=[float(x), float(y), float(min(512, ow - x)), float(min(512, oh - y))],
            point=[float(min(x + 256, ow - 0.5)), float(min(y + 256, oh - 0.5))],
        )

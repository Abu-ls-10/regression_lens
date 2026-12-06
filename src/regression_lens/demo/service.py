"""Temporary image sessions and a common contract for the four trained models."""

from __future__ import annotations
import hashlib
import json
import os
import threading
import time
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[3]
IDS = ("dino", "fc_siam_diff", "siglip", "sam2")


def normalize(path):
    path = Path(path)
    if path.stat().st_size > 10 * 1024**2:
        raise ValueError("Each image must be at most 10 MB")
    with Image.open(path) as source:
        if source.format not in {"PNG", "JPEG"}:
            raise ValueError("Upload PNG or JPEG images")
        if source.width * source.height > 2_000_000:
            raise ValueError("Each image must be at most two megapixels")
        image = ImageOps.exif_transpose(source)
        if image.mode in {"RGBA", "LA"} or "transparency" in image.info:
            rgba = image.convert("RGBA")
            canvas = Image.new("RGBA", rgba.size, "white")
            canvas.alpha_composite(rgba)
            return canvas.convert("RGB")
        return image.convert("RGB")


class Service:
    def __init__(
        self,
        manifest=None,
        runtime="local",
        device="cpu",
        *,
        public=False,
        public_fc_siam=False,
    ):
        self.manifest_path = Path(
            manifest
            or os.environ.get("DEMO_MODEL_MANIFEST", ROOT / "configs/demo.models.json")
        )
        self.profiles = json.loads(self.manifest_path.read_text(encoding="utf-8"))[
            "models"
        ]
        self.runtime, self.device = runtime, device
        self.public = public
        self.public_fc_siam = public and public_fc_siam
        self.allow_verification = not public or (
            os.getenv("DEMO_ENABLE_SPONSORED_KIMI") == "1"
            and bool(os.getenv("DEMO_VERIFICATION_LEDGER"))
            and len(os.getenv("DEMO_ACCESS_CODE", "").strip().replace("-", "")) >= 12
        )
        self.models, self.pairs, self.results = {}, {}, {}
        self.load_errors = {}
        self.lock = threading.Lock()

    def artifacts(self, model_id):
        if model_id not in IDS:
            raise ValueError("Unknown model")
        profile = dict(self.profiles[model_id])
        for field in ("checkpoint", "config", "complete"):
            if profile.get(field):
                path = Path(profile[field])
                profile[field] = str(
                    path if path.is_absolute() else self.manifest_path.parent / path
                )
        return profile

    def availability(self, model_id):
        p = self.artifacts(model_id)
        if self.public and model_id == "fc_siam_diff" and not self.public_fc_siam:
            return "Available in recorded benchmark results"
        if model_id in self.load_errors:
            return self.load_errors[model_id]
        if (
            self.runtime == "zerogpu"
            and model_id == "fc_siam_diff"
            and not self.public_fc_siam
            and p.get("hosting_scope") != "private-pilot"
            and os.environ.get("FC_SIAM_PUBLIC_PERMISSION") != "confirmed"
        ):
            return "Public hosting permission is not confirmed"
        if not p.get("checkpoint") or not Path(p["checkpoint"]).is_file():
            return "Trained checkpoint has not been installed"
        if model_id in {"dino", "fc_siam_diff", "siglip"} and (
            not p.get("config") or not Path(p["config"]).is_file()
        ):
            return "Run configuration has not been installed"
        if model_id == "dino" and (
            not p.get("complete") or not Path(p["complete"]).is_file()
        ):
            return "DINO completion record is missing"
        return None

    def capabilities(self):
        return dict(
            api_version=1,
            public_demo=self.public,
            runtime=self.runtime,
            device=self.device,
            capture_available=False,
            verification_configured=bool(
                self.allow_verification
                and os.environ.get("OPENROUTER_API_KEY")
                and os.environ.get("DEMO_ACCESS_CODE")
            ),
            verification_requires_code=True,
            models=[
                dict(
                    id=m,
                    name=self.profiles[m]["name"],
                    threshold=self.profiles[m]["threshold"],
                    available=self.availability(m) is None,
                    reason=self.availability(m),
                    loaded=m in self.models,
                )
                for m in IDS
            ],
        )

    def prepare(self, expected, actual, owner):
        self.cleanup()
        a, b = normalize(expected), normalize(actual)
        if a.width != b.width:
            raise ValueError(
                "Use matching image widths. Recapture the same viewport; images are never stretched."
            )
        if a.width < 512 or min(a.height, b.height) < 512:
            raise ValueError(
                "The shared four-model playground requires images at least 512 × 512 pixels"
            )
        with self.lock:
            if len(self.pairs) >= 32:
                if not self.public:
                    raise ValueError("The demo is full; please try later")
                oldest = min(self.pairs, key=lambda key: self.pairs[key]["created"])
                del self.pairs[oldest]
            key = uuid.uuid4().hex
            self.pairs[key] = dict(images=(a, b), owner=owner, created=time.time())
        width, height = a.width, max(a.height, b.height)
        canvases = []
        for im in (a, b):
            canvas = Image.new("RGB", (width, height), "white")
            canvas.paste(im)
            canvases.append(np.asarray(canvas))
        fraction = float(np.any(canvases[0] != canvases[1], axis=2).mean())
        return dict(
            pair_id=key,
            sizes=[list(a.size), list(b.size)],
            changed_pixel_fraction=fraction,
            note="Exact RGB differences; not a semantic regression decision",
        )

    def pair(self, key, owner):
        self.cleanup()
        p = self.pairs.get(key)
        if not p or p["owner"] != owner:
            raise ValueError("Image session expired; upload the pair again")
        return p

    def load(self, model_id):
        if model_id in self.models:
            return self.models[model_id]
        reason = self.availability(model_id)
        if reason:
            raise ValueError(reason)
        p = self.artifacts(model_id)
        digest = hashlib.sha256()
        with Path(p["checkpoint"]).open("rb") as f:
            for block in iter(lambda: f.read(1024**2), b""):
                digest.update(block)
        checksum = digest.hexdigest()
        if checksum != p["checkpoint_sha256"]:
            raise ValueError("Checkpoint SHA256 does not match the frozen model")
        from .adapters import load_adapter

        self.models[model_id] = load_adapter(model_id, p, self.device)
        return self.models[model_id]

    def predict(self, pair_id, model_id, owner):
        pair = self.pair(pair_id, owner)
        result = self.predict_images(pair["images"], pair_id, model_id)
        self.remember(result, owner)
        return result

    def predict_images(self, images, pair_id, model_id):
        """GPU work receives images explicitly, never a stale worker session map."""
        started = time.perf_counter()
        prediction = self.load(model_id)(*images)
        score = float(prediction["score"])
        if not np.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Model returned an invalid score")
        width = max(i.width for i in images)
        height = max(i.height for i in images)
        if prediction.get("box") is not None:
            x, y, w, h = prediction["box"]
            if (
                not all(np.isfinite([x, y, w, h]))
                or min(x, y) < 0
                or min(w, h) <= 0
                or x + w > width + 1e-3
                or y + h > height + 1e-3
            ):
                raise ValueError("Model returned out-of-canvas geometry")
        if prediction.get("point") is not None:
            px, py = prediction["point"]
            if not all(np.isfinite([px, py])) or not (
                0 <= px < width and 0 <= py < height
            ):
                raise ValueError("Model returned out-of-canvas point")
        result = dict(
            api_version=1,
            prediction_id=uuid.uuid4().hex,
            pair_id=pair_id,
            model_id=model_id,
            source="live",
            status="complete",
            **prediction,
            threshold=self.profiles[model_id]["threshold"],
            detected=score >= self.profiles[model_id]["threshold"],
            image_sizes=[list(im.size) for im in images],
            elapsed_seconds=time.perf_counter() - started,
            provenance=dict(
                checkpoint_sha256=self.profiles[model_id]["checkpoint_sha256"],
                runtime=self.runtime,
                device=self.device,
                parity_verified=False,
            ),
        )
        return result

    def remember(self, result, owner):
        self.cleanup()
        with self.lock:
            if len(self.results) >= 512:
                oldest = min(self.results, key=lambda k: self.results[k]["created"])
                del self.results[oldest]
            self.results[result["prediction_id"]] = dict(
                result=result, owner=owner, created=time.time()
            )

    def cleanup(self):
        with self.lock:
            for store in (self.pairs, self.results):
                for k in [
                    k for k, v in store.items() if time.time() - v["created"] > 3600
                ]:
                    del store[k]

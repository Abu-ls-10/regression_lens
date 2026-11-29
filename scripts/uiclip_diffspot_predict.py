"""Run a trained UIClip/CLIP/SigLIP detector on every prepared DiffSpot pair (Test 1).

Rebuilds the model exactly as ``train_uiclip.py --eval-only`` does, from the
run's ``config.json`` and its saved checkpoint, and predicts each pair with
the validation code path: same tiling, normalization, bf16 autocast, change-map
threshold and box rule. Only ``inference.jsonl`` and its images are read; the
DiffSpot annotations are never opened.

    python scripts/uiclip_diffspot_predict.py outputs/team_split/siglip_cal_ft4_10_epochs_s0 \\
        --dataset data/external/diffspot-full --out outputs/diffspot/siglip_ft4_s0-base.jsonl \\
        [--sample outputs/diffspot-smoke/sample44]

Writes the shared base-prediction JSONL (``sample_id, score, op_pred, box,
point``, original screenshot pixels) and ``<out>.run.json`` with the
checkpoint SHA-256, backbone revision, git state and settings.

One change from validation, required by the DiffSpot scorer: boxes and points
must lie inside the screenshot. Change-map cells that lie entirely in the white
padding below or right of the image are ignored, and the box is clipped to the
image. Nothing here is chosen using DiffSpot results.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

# Use the backbone already in the local Hugging Face cache (the one the run was trained with)
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import torch
from torch.utils.data import DataLoader, Dataset
from huggingface_hub import try_to_load_from_cache

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from regression_lens.data.pairs import first_item, image_rows, load_tiles, patches_to_cells
from regression_lens.evaluation.metrics import largest_component_box, peak_point
from regression_lens.models.uiclip import SiameseDetector

SHARED_FIELDS = ("sample_id", "score", "op_pred", "box", "point")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


class DiffSpotPairs(Dataset):
    """Tiles for each prepared pair, built the same way as ``PairDataset``."""

    def __init__(self, rows: list[dict], dataset: Path, tile: int, mean, std) -> None:
        self.rows, self.dataset, self.tile = rows, dataset, tile
        self.cols = math.ceil(1280 / tile)
        self.width = self.cols * tile
        self.mean = torch.tensor(mean).view(3, 1, 1)
        self.std = torch.tensor(std).view(3, 1, 1)

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int) -> dict:
        row = self.rows[index]
        scale = self.width / row["size_ref"][0]
        rows = max(image_rows(row["size_ref"][1], scale, self.tile),
                   image_rows(row["size_cand"][1], scale, self.tile))
        tiles = [load_tiles(self.dataset / row[key], scale, rows, self.width, self.tile, self.mean, self.std)
                 for key in ("reference_path", "candidate_path")]
        return dict(row=row, ref=tiles[0], cand=tiles[1], grid=(rows, self.cols), scale=scale)


def localize(change_map, row: dict, patch: int, scale: float, map_threshold: float):
    """Validation box/point rule, restricted to cells that overlap the screenshot."""

    width = max(row["size_ref"][0], row["size_cand"][0])
    height = max(row["size_ref"][1], row["size_cand"][1])
    cell_px = patch / scale  # one change-map cell in original pixels
    inside = change_map[: math.ceil(height / cell_px - 1e-9), : math.ceil(width / cell_px - 1e-9)]
    x, y, w, h = largest_component_box(inside, map_threshold, cell_px)
    x0, y0 = min(x, width), min(y, height)
    box = [x0, y0, min(x + w, width) - x0, min(y + h, height) - y0]
    px, py = peak_point(inside, cell_px)
    point = [min(px, width - 0.5), min(py, height - 0.5)]
    return [float(v) for v in box], [float(v) for v in point]


def backbone_revision(checkpoint: str) -> str:
    """Commit of the locally cached backbone that ``from_pretrained`` loads offline."""

    path = try_to_load_from_cache(checkpoint, "config.json")
    if not isinstance(path, str):
        raise SystemExit(f"{checkpoint} is not in the local Hugging Face cache")
    return Path(path).parent.name  # .../snapshots/<commit>/config.json


def load_model(config: dict, checkpoint: Path, device: torch.device) -> SiameseDetector:
    """Rebuild the trained model as ``train_uiclip.py --eval-only`` does."""

    model = SiameseDetector(config["checkpoint"], len(config["operators"]), config["train_last_n"],
                            self_calibrate=not config.get("no_self_calibration", True)).to(device)
    state = torch.load(checkpoint, map_location=device)
    trainable = {name for name, p in model.named_parameters() if p.requires_grad}
    if set(state) != trainable:
        raise SystemExit(f"{checkpoint} does not match the rebuilt model's trainable parameters")
    model.load_state_dict(state, strict=False)
    return model.eval()


@torch.no_grad()
def predict(model: SiameseDetector, config: dict, rows: list[dict], root: Path, device: torch.device,
            workers: int = 4) -> list[dict]:
    """Shared-format predictions for ``rows`` (inference-manifest rows; paths relative to ``root``)."""

    encoder, operators = config["encoder"], config["operators"]
    pairs = DiffSpotPairs(rows, root, encoder["tile"], encoder["mean"], encoder["std"])
    loader = DataLoader(pairs, batch_size=1, collate_fn=first_item, num_workers=workers,
                        pin_memory=device.type == "cuda")
    predictions = []
    for number, item in enumerate(loader, start=1):
        ref, cand = item["ref"].to(device, non_blocking=True), item["cand"].to(device, non_blocking=True)
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=device.type == "cuda"):
            patch_logits, image_logit, type_logits = model(ref, cand)
        change_map = patches_to_cells(torch.sigmoid(patch_logits.float()), item["grid"]).cpu().numpy()
        box, point = localize(change_map, item["row"], encoder["patch"], item["scale"], config["map_threshold"])
        predictions.append(dict(sample_id=item["row"]["sample_id"], score=torch.sigmoid(image_logit.float()).item(),
                                op_pred=operators[int(type_logits.argmax())], box=box, point=point))
        if number % 500 == 0:
            print(f"  {number}/{len(rows)}", flush=True)
    return predictions


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run", type=Path, help="training run folder, e.g. outputs/team_split/<exp>")
    parser.add_argument("--selection", default="best_auroc", help="checkpoint subfolder (default best_auroc)")
    parser.add_argument("--dataset", type=Path, required=True, help="prepared DiffSpot folder")
    parser.add_argument("--out", type=Path, required=True, help="base prediction JSONL to write (must not exist)")
    parser.add_argument("--sample", type=Path, help="saved smoke sample folder; only its pairs are predicted")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    if args.out.exists():
        raise SystemExit(f"{args.out} already exists; use a new output path")
    config = json.loads((args.run / "config.json").read_text())
    checkpoint = args.run / args.selection / "model.pt"
    operators = config["operators"]
    encoder = config["encoder"]
    self_calibrate = not config.get("no_self_calibration", True)

    dataset = args.dataset.resolve()
    if args.sample:
        selection = json.loads((args.sample / "sample.json").read_text())
        if selection["dataset_manifest_sha256"] != sha256(dataset / "manifest.json"):
            raise SystemExit("The sample was drawn from a different prepared dataset")
    rows = read_jsonl((args.sample or dataset) / "inference.jsonl")
    for row in rows:
        if row["size_ref"][0] != row["size_cand"][0]:
            raise SystemExit(f"{row['sample_id']}: screenshots differ in width; the tiling assumes equal widths")

    revision = backbone_revision(config["checkpoint"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_model(config, checkpoint, device)
    print(f"{checkpoint} on {device}; {len(rows)} pairs", flush=True)
    predictions = predict(model, config, rows, dataset, device, args.workers)

    if sorted(p["sample_id"] for p in predictions) != sorted(r["sample_id"] for r in rows):
        raise SystemExit("Prediction IDs differ from the inference manifest")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        for prediction in predictions:
            stream.write(json.dumps({k: prediction[k] for k in SHARED_FIELDS}) + "\n")

    def git(*command: str) -> str:
        return subprocess.run(["git", *command], capture_output=True, text=True, cwd=REPO).stdout.strip()

    run = dict(run=str(args.run), selection=args.selection, checkpoint=str(checkpoint),
               predictor_sha256=sha256(Path(__file__).resolve()),
               checkpoint_sha256=sha256(checkpoint), backbone=config["checkpoint"],
               backbone_revision=revision,
               training_commit=config["git"]["commit"], encoder=encoder, train_last_n=config["train_last_n"],
               self_calibrate=self_calibrate, map_threshold=config["map_threshold"], operators=operators,
               dataset_manifest_sha256=sha256(dataset / "manifest.json"),
               sample=str(args.sample) if args.sample else None, n=len(predictions),
               predictions_sha256=sha256(args.out), git=dict(commit=git("rev-parse", "HEAD"),
                                                            dirty=bool(git("status", "--porcelain"))),
               torch=torch.__version__, device=torch.cuda.get_device_name() if device.type == "cuda" else "cpu")
    args.out.with_suffix(".run.json").write_text(json.dumps(run, indent=2) + "\n")
    print(f"wrote {len(predictions)} predictions to {args.out}")


if __name__ == "__main__":
    main()

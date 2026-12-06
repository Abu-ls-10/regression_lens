"""Compare adapters and original exporters on fixed fixtures, without selecting a model."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("HF_HUB_CACHE", str(ROOT / "outputs/demo/backbone_cache"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from prepare_demo_models import read_json, sha, write_json


def module(path):
    spec = importlib.util.spec_from_file_location("reference_exporter", path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def compare(a, b):
    return dict(
        score_error=abs(a["score"] - b["score"]),
        score_matches=abs(a["score"] - b["score"]) <= 1e-5,
        box_matches=a.get("box") == b.get("box"),
        point_matches=a.get("point") == b.get("point"),
        type_matches=a.get("op_pred") == b.get("op_pred"),
    )


def worker(model, mode, output):
    import torch
    import numpy as np
    from PIL import Image
    from regression_lens.demo.service import Service

    service = Service(ROOT / "outputs/demo/models/manifest.json", device="cuda")
    profile = service.artifacts(model)
    if sha(profile["checkpoint"]) != profile["checkpoint_sha256"]:
        raise ValueError("Checkpoint fingerprint mismatch")
    if not torch.cuda.is_available():
        raise ValueError("CUDA required; no CPU fallback")
    folder = ROOT / f"outputs/demo/parity/{model}"
    from check_demo_parity import read_fixtures

    fixtures, _ = read_fixtures(folder / "fixtures.jsonl", model)
    result = dict(
        model=model,
        mode=mode,
        torch=torch.__version__,
        cuda=torch.version.cuda,
        gpu=torch.cuda.get_device_name(0),
        cudnn_version=torch.backends.cudnn.version(),
        cudnn_benchmark=torch.backends.cudnn.benchmark,
        allow_tf32=torch.backends.cudnn.allow_tf32,
        float32_matmul_precision=torch.get_float32_matmul_precision(),
        runs=[],
    )
    if mode == "adapter":
        predictor = service.load(model)
        for row in fixtures:
            a = Image.open(row["expected"]).convert("RGB")
            b = Image.open(row["actual"]).convert("RGB")
            result["runs"].append(dict(id=row["id"], prediction=predictor(a, b)))
    elif model == "siglip":
        from functools import partial
        from regression_lens.models.uiclip import SiameseDetector

        original = module(ROOT / "scripts/uiclip_diffspot_predict.py")
        cfg = read_json(profile["config"])
        # Preserve the original loader while binding its backbone to the same
        # frozen revision; no dependency on a mutable cache refs/main entry.
        original.SiameseDetector = partial(
            SiameseDetector, revision=profile["backbone_revision"]
        )
        predictor = original.load_model(
            cfg, Path(profile["checkpoint"]), torch.device("cuda")
        )
        rows = []
        for row in fixtures:
            with Image.open(row["expected"]) as a, Image.open(row["actual"]) as b:
                rows.append(
                    dict(
                        sample_id=row["id"],
                        reference_path=str(row["expected"]),
                        candidate_path=str(row["actual"]),
                        size_ref=list(a.size),
                        size_cand=list(b.size),
                    )
                )
        predictions = original.predict(
            predictor, cfg, rows, folder, torch.device("cuda"), workers=0
        )
        result["runs"] = [dict(id=r["sample_id"], prediction=r) for r in predictions]
    else:
        from torchvision import transforms

        original = module(ROOT / "scripts/demo_reference_sam.py")
        original.device = "cuda"
        original.TILE = 512
        original.STRIDE = 384
        original.DATA_ROOT = str(folder)
        original.NORM = transforms.Compose(
            [
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ]
        )
        predictor = original.SiameseNet("sam2", pretrained=False).to("cuda")
        predictor.load_state_dict(
            torch.load(profile["checkpoint"], map_location="cuda", weights_only=True)
        )
        predictor.eval()
        for row in fixtures:
            r = dict(
                sample_id=row["id"],
                reference_path=str(row["expected"]),
                candidate_path=str(row["actual"]),
            )
            result["runs"].append(
                dict(
                    id=row["id"],
                    prediction=original.predict_pair(predictor, r, "sam2_B"),
                )
            )
    write_json(output, result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", choices=["adapter", "reference"])
    p.add_argument("--model", choices=["siglip", "sam2"])
    p.add_argument(
        "--out", type=Path, default=ROOT / "outputs/demo/exporter-diagnostics"
    )
    a = p.parse_args()
    receipt = ROOT / "EXPORTER_DIAGNOSTICS.json"
    if receipt.exists():
        for name, expected in read_json(receipt)["files"].items():
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT) or sha(path) != expected:
                raise ValueError(f"Diagnostic source differs: {name}")
    if a.worker:
        worker(a.model, a.worker, a.out)
        return 0
    if a.out.exists():
        p.error("Preserving existing results; choose a fresh --out")
    a.out.mkdir(parents=True)
    summary = {}
    for model in ["siglip", "sam2"]:
        for mode in ["adapter", "reference"]:
            print(f"{model}: {mode}", flush=True)
            with (a.out / f"{model}-{mode}.log").open("w") as log:
                subprocess.run(
                    [
                        sys.executable,
                        __file__,
                        "--worker",
                        mode,
                        "--model",
                        model,
                        "--out",
                        str(a.out / f"{model}-{mode}.json"),
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    cwd=ROOT,
                    check=True,
                )
        adapter = {
            r["id"]: r["prediction"]
            for r in read_json(a.out / f"{model}-adapter.json")["runs"]
        }
        original = {
            r["id"]: r["prediction"]
            for r in read_json(a.out / f"{model}-reference.json")["runs"]
        }
        fixtures = [
            json.loads(s)
            for s in (ROOT / f"outputs/demo/parity/{model}/fixtures.jsonl")
            .read_text()
            .splitlines()
        ]
        summary[model] = [
            dict(
                id=r["id"],
                adapter_vs_original=compare(adapter[r["id"]], original[r["id"]]),
                original_vs_recorded=compare(original[r["id"]], r["prediction"]),
            )
            for r in fixtures
        ]
        write_json(a.out / "summary.json", summary)
        print(json.dumps(summary[model], indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

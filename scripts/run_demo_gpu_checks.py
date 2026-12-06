"""Run each frozen pipeline on GPU, retaining failures and machine-readable evidence."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("HF_HUB_CACHE", str(ROOT / "outputs/demo/backbone_cache"))
from prepare_demo_models import read_json, sha, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "outputs/demo/gpu-verification"
    )
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Preserving existing reports; use a fresh --out directory")
    # Verify the transferred code and fixtures before executing model checks.
    receipt = ROOT / "GPU_PACKAGE.json"
    if receipt.exists():
        for name, expected in read_json(receipt)["files"].items():
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT) or sha(path) != expected:
                raise ValueError(f"Transferred package differs: {name}")
    args.out.mkdir(parents=True)
    import torch

    summary = dict(
        status="failed",
        models=[],
        packages={
            name: importlib.metadata.version(name)
            for name in [
                "torch",
                "torchvision",
                "transformers",
                "timm",
                "numpy",
                "Pillow",
            ]
        },
        cuda=torch.version.cuda,
        gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
    )
    if not torch.cuda.is_available():
        summary["error"] = "CUDA is unavailable; no CPU fallback was used"
        write_json(args.out / "summary.json", summary)
        return 1
    manifest = ROOT / "outputs/demo/models/manifest.json"
    for model in read_json(manifest)["models"]:
        print(f"Checking {model} on CUDA...", flush=True)
        report_path = args.out / f"{model}.json"
        with (args.out / f"{model}.log").open("w", encoding="utf-8") as log:
            run = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/check_demo_parity.py"),
                    "--manifest",
                    str(manifest),
                    "--model",
                    model,
                    "--fixtures",
                    str(ROOT / f"outputs/demo/parity/{model}/fixtures.jsonl"),
                    "--device",
                    "cuda",
                    "--out",
                    str(report_path),
                ],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        report = read_json(report_path) if report_path.exists() else {}
        item = dict(
            model=model,
            status=report.get("status", "failed"),
            exit_code=run.returncode,
            passed=report.get("passed", 0),
            total=report.get("total", 0),
            error=report.get("error"),
        )
        summary["models"].append(item)
        print(json.dumps(item), flush=True)
        write_json(args.out / "summary.json", summary)
    if len(summary["models"]) == 4 and all(
        m["status"] == "passed" and m["exit_code"] == 0 and m["total"] > 0
        for m in summary["models"]
    ):
        summary["status"] = "passed"
    write_json(args.out / "summary.json", summary)
    print("Reports:", args.out.resolve())
    return 0 if summary["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())

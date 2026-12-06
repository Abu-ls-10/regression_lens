"""Compare one shared GPU service with isolated GPU runs; not historical parity."""

import argparse
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("HF_HUB_CACHE", str(ROOT / "outputs/demo/backbone_cache"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from prepare_demo_models import read_json, write_json, check_frozen
from check_demo_parity import read_fixtures, differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "outputs/demo/shared-gpu-check.json"
    )
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Preserving existing report; choose a fresh --out")
    import torch
    from regression_lens.demo.service import Service

    manifest = ROOT / "outputs/demo/models/manifest.json"
    check_frozen(read_json(manifest))
    report = dict(
        status="failed",
        scope="Shared versus isolated candidate runtime; not historical benchmark reproduction",
        torch=torch.__version__,
        cuda=torch.version.cuda,
        models=[],
        runs=[],
    )
    try:
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA required; no CPU fallback")
        report["gpu"] = torch.cuda.get_device_name(0)
        references = {}
        fixtures = {}
        for model in read_json(manifest)["models"]:
            name = (
                "fc-siam-runtime-fix.json"
                if model == "fc_siam_diff"
                else f"{model}.json"
            )
            baseline = read_json(ROOT / "outputs/demo/gpu-verification" / name)
            if baseline.get("device") != "cuda" or baseline.get("model") != model:
                raise ValueError(f"{model}: invalid isolated GPU reference")
            if (
                baseline.get("torch_version") != torch.__version__
                or baseline.get("gpu") != report["gpu"]
            ):
                raise ValueError(
                    f"{model}: isolated GPU/runtime differs from this machine"
                )
            fixtures[model], _ = read_fixtures(
                ROOT / f"outputs/demo/parity/{model}/fixtures.jsonl", model
            )
            references[model] = {
                row["id"]: row["prediction"] for row in baseline["runs"]
            }
            if set(references[model]) != {row["id"] for row in fixtures[model]}:
                raise ValueError(f"{model}: baseline coverage differs")
            for prediction in references[model].values():
                if (
                    prediction["provenance"]["checkpoint_sha256"]
                    != read_json(manifest)["models"][model]["checkpoint_sha256"]
                ):
                    raise ValueError("Isolated checkpoint identity differs")
        service = Service(manifest, device="cuda")
        torch.cuda.reset_peak_memory_stats()
        for model in references:
            t = time.perf_counter()
            service.load(model)
            torch.cuda.synchronize()
            report["models"].append(
                dict(model=model, load_seconds=time.perf_counter() - t)
            )
            report["models"][-1]["flags_after_load"] = dict(
                cudnn_benchmark=torch.backends.cudnn.benchmark,
                cudnn_allow_tf32=torch.backends.cudnn.allow_tf32,
                matmul_allow_tf32=torch.backends.cuda.matmul.allow_tf32,
            )
        report["all_models_resident_bytes"] = torch.cuda.memory_allocated()
        # Interleave models on each pair, matching the playground's shared service.
        for index in range(len(next(iter(fixtures.values())))):
            for model in references:
                row = fixtures[model][index]
                print(f"Shared GPU: {model} {row['id']}", flush=True)
                pair = service.prepare(
                    row["expected"], row["actual"], "shared-gpu-test"
                )
                actual = service.predict(pair["pair_id"], model, "shared-gpu-test")
                expected = references[model][row["id"]]
                errors = differences(actual, expected, model, 1e-5)
                report["runs"].append(
                    dict(
                        model=model,
                        id=row["id"],
                        differences=errors,
                        score_error=abs(actual["score"] - expected["score"]),
                        prediction=actual,
                        status="failed" if errors else "passed",
                    )
                )
        report["peak_allocated_bytes"] = torch.cuda.max_memory_allocated()
        report["peak_reserved_bytes"] = torch.cuda.max_memory_reserved()
        if len(report["runs"]) == sum(map(len, fixtures.values())) and all(
            r["status"] == "passed" for r in report["runs"]
        ):
            report["status"] = "passed"
    except Exception as error:
        report["error"] = f"{type(error).__name__}: {error}"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, report)
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ["runs", "models"]}, indent=2
        )
    )
    print("Report:", args.out)
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Check genuine local or Gradio adapters against saved predictions.

Writes a failure report even when artifacts are missing. Empty fixtures never
pass. No training, judge or paid VLM request is made.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ.setdefault(
    "HF_HUB_CACHE",
    str(Path(__file__).resolve().parents[1] / "outputs/demo/backbone_cache"),
)
from prepare_demo_models import reference, sha, write_json


def read_fixtures(path, model):
    path = Path(path).resolve()
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        raise ValueError("Parity requires nonempty fixtures")
    ids = [row.get("id", str(index)) for index, row in enumerate(rows)]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate parity fixture IDs")
    metadata_path = path.with_name(path.stem + ".metadata.json")
    metadata = (
        json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata_path.exists()
        else None
    )
    if metadata and (
        metadata["model"] != model or metadata["fixtures_sha256"] != sha(path)
    ):
        raise ValueError("Fixture provenance differs from its sidecar")
    if (
        metadata
        and metadata["checkpoint_sha256"]
        != reference()["models"][model]["checkpoint_sha256"]
    ):
        raise ValueError("Fixtures refer to a different selected checkpoint")
    for row in rows:
        score = row["prediction"]["score"]
        if (
            not isinstance(score, (float, int))
            or not math.isfinite(score)
            or not 0 <= score <= 1
        ):
            raise ValueError("Invalid saved prediction score")
        if any(key not in row["prediction"] for key in ("box", "point")):
            raise ValueError("Saved geometry must be present, including explicit nulls")
        for field in ("expected", "actual"):
            image = (path.parent / row[field]).resolve()
            if not image.is_file():
                raise ValueError(f"Missing {field} image")
            if row.get(f"{field}_sha256") and sha(image) != row[f"{field}_sha256"]:
                raise ValueError(f"Changed {field} image")
            row[field] = image
    return rows, metadata


def differences(actual, expected, model, atol):
    frozen = reference()["models"][model]
    result = []
    score = actual.get("score")
    if (
        not isinstance(score, (int, float))
        or not math.isfinite(score)
        or abs(score - expected["score"]) > atol
    ):
        result.append("score differs")
    for key in ("box", "point", "op_pred"):
        if actual.get(key) != expected.get(key):
            result.append(f"{key} differs")
    if actual.get("model_id") != model or actual.get("source") != "live":
        result.append("response is not from the requested live adapter")
    if actual.get("threshold") != frozen["threshold"]:
        result.append("frozen threshold differs")
    if actual.get("detected") != (expected["score"] >= frozen["threshold"]):
        result.append("threshold decision differs")
    if (
        actual.get("provenance", {}).get("checkpoint_sha256")
        != frozen["checkpoint_sha256"]
    ):
        result.append("checkpoint fingerprint differs")
    return result


def check(manifest, model, fixtures, device="cpu", atol=1e-5, backend=None):
    report = dict(
        version=1,
        model=model,
        status="failed",
        passed=0,
        attempted=0,
        total=0,
        not_run=0,
        mode="gradio" if backend else "local",
        device=device,
        score_atol=atol,
        geometry_comparison="exact",
        python=platform.python_version(),
        timestamp=datetime.now(timezone.utc).isoformat(),
        checkpoint_sha256=reference()["models"][model]["checkpoint_sha256"],
        runs=[],
    )
    try:
        if not math.isfinite(atol) or atol < 0:
            raise ValueError("Score tolerance must be finite and nonnegative")
        rows, metadata = read_fixtures(fixtures, model)
        report.update(
            total=len(rows), fixtures_sha256=sha(fixtures), fixture_provenance=metadata
        )
        if backend:
            from gradio_client import Client, handle_file

            client = Client(backend, verbose=False)
            capabilities = client.predict(api_name="/capabilities")
            available = next(
                (m for m in capabilities["models"] if m["id"] == model), None
            )
            if not available or not available["available"]:
                raise ValueError("Requested hosted adapter is unavailable")

            def predict(row):
                pair = client.predict(
                    handle_file(str(row["expected"])),
                    handle_file(str(row["actual"])),
                    api_name="/prepare_pair",
                )
                return client.predict(pair["pair_id"], model, api_name="/predict_one")

            report["backend"] = backend
        else:
            from regression_lens.demo.service import Service
            from prepare_demo_models import check_frozen, read_json

            check_frozen(read_json(manifest))
            service = Service(manifest, device=device)
            if device == "cuda":
                import torch

                if not torch.cuda.is_available():
                    raise RuntimeError("CUDA is unavailable; no CPU fallback was used")
                torch.cuda.reset_peak_memory_stats()
                report.update(
                    gpu=torch.cuda.get_device_name(0),
                    torch_version=torch.__version__,
                    cuda_version=torch.version.cuda,
                )
            started = time.perf_counter()
            service.load(model)
            report["model_load_seconds"] = time.perf_counter() - started

            def predict(row):
                pair = service.prepare(row["expected"], row["actual"], "parity")
                return service.predict(pair["pair_id"], model, "parity")

        for index, row in enumerate(rows):
            entry = dict(id=row.get("id", str(index)), status="failed")
            started = time.perf_counter()
            report["attempted"] += 1
            try:
                actual = predict(row)
                errors = differences(actual, row["prediction"], model, atol)
                entry.update(
                    status="failed" if errors else "passed",
                    differences=errors,
                    prediction=actual,
                    request_seconds=time.perf_counter() - started,
                )
                report["passed"] += not errors
            except Exception as error:
                entry["error"] = f"{type(error).__name__}: {error}"
                report["runs"].append(entry)
                break
            report["runs"].append(entry)
        report["not_run"] = len(rows) - report["attempted"]
        if not backend and device == "cuda":
            report["peak_gpu_allocated_bytes"] = torch.cuda.max_memory_allocated()
            report["peak_gpu_reserved_bytes"] = torch.cuda.max_memory_reserved()
        if report["passed"] == len(rows):
            report["status"] = "passed"
    except Exception as error:
        report["error"] = f"{type(error).__name__}: {error}"
        report["not_run"] = report["total"] - report["attempted"]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "configs/demo.models.json",
    )
    parser.add_argument("--model", choices=reference()["models"], required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--score-atol", type=float, default=1e-5)
    parser.add_argument(
        "--backend",
        help="Public Gradio URL; visitor quota applies, no private forwarding token",
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="Report path; defaults under outputs/demo/parity-reports",
    )
    args = parser.parse_args()
    report = check(
        args.manifest,
        args.model,
        args.fixtures,
        args.device,
        args.score_atol,
        args.backend,
    )
    out = (
        args.out
        or Path(__file__).resolve().parents[1]
        / f"outputs/demo/parity-reports/{args.model}.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, report)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())

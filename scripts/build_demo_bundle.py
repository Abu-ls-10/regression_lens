"""Build a small recorded showcase without inference or paid API calls."""

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    "dino": "dino",
    "fc_siam_diff": "fc_siam_diff",
    "siglip": "siglip",
    "sam2": "sam2",
}


def rows(path):
    if not path or not path.is_file():
        return {}
    data = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    result = {r.get("sample_id", r.get("id")): r for r in data}
    if len(result) != len(data):
        raise ValueError(f"Duplicate IDs: {path}")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument(
        "--sources",
        type=Path,
        help="JSON mapping model IDs to base/verification/judged JSONL paths",
    )
    p.add_argument("--out", type=Path, default=ROOT / "apps/web/public/demo")
    p.add_argument("--require-complete", action="store_true")
    a = p.parse_args()
    ann = rows(a.dataset / "annotations.jsonl")
    inputs = rows(a.dataset / "inference.jsonl")
    sources = (
        json.loads(a.sources.read_text())
        if a.sources
        else {
            "dino": {
                "base": str(ROOT / "outputs/dino-diffspot-results/base.jsonl"),
                "verification": str(
                    ROOT / "outputs/dino-diffspot-results/kimi-full/verification.jsonl"
                ),
                "judged": str(ROOT / "outputs/dino-diffspot-results/judged.jsonl"),
            },
            "fc_siam_diff": {
                "base": str(
                    ROOT / "docs/results/diffspot/fc_siam_diff/test1_predictions.jsonl"
                ),
                "verification": str(
                    ROOT / "outputs/demo/records/fc_siam_diff/kimi/verification.jsonl"
                ),
                "judged": str(ROOT / "outputs/demo/records/fc_siam_diff/judged.jsonl"),
            },
            "siglip": {
                "base": str(ROOT / "outputs/demo/records/siglip/base.jsonl"),
                "verification": str(
                    ROOT / "outputs/demo/records/siglip/kimi-full/verification.jsonl"
                ),
                "judged": str(ROOT / "outputs/demo/records/siglip/judged.jsonl"),
            },
            "sam2": {
                "base": str(ROOT / "outputs/demo/records/sam2/base.jsonl"),
                "verification": str(
                    ROOT / "outputs/demo/records/sam2/kimi-full/verification.jsonl"
                ),
                "judged": str(ROOT / "outputs/demo/records/sam2/judged.jsonl"),
            },
        }
    )
    fc_metrics = ROOT / "docs/results/diffspot/fc_siam_diff/test2_metrics.json"
    fc_hashes = json.loads(fc_metrics.read_text(encoding="utf-8"))["artifact_hashes"]
    for field, receipt in (("verification", "decisions"), ("judged", "judged")):
        source = sources.get("fc_siam_diff", {}).get(field)
        if source and Path(source).is_file():
            if (
                hashlib.sha256(Path(source).read_bytes()).hexdigest()
                != fc_hashes[receipt]
            ):
                raise ValueError(
                    f"FC-Siam {field} file differs from the frozen Test 2 record"
                )
    loaded = {
        m: {kind: rows(Path(path)) for kind, path in config.items()}
        for m, config in sources.items()
    }
    profiles = json.loads((ROOT / "configs/demo.models.json").read_text())["models"]
    # Reuse the original smoke selection algorithm and ordering, not merely
    # another stratified sampler with the same numerical seed.
    from diffspot_smoke import sample

    with tempfile.TemporaryDirectory() as temporary:
        selection = sample(a.dataset, Path(temporary) / "sample", n=44, seed=490)
    chosen = selection["sample_ids"]
    if len(chosen) != 44:
        raise ValueError("Expected 39 operator/tier cells plus five controls")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "images").mkdir(exist_ok=True)
    cases = []
    coverage = {m: 0 for m in MODELS}
    for sid in chosen:
        meta = ann[sid]
        entry = inputs[sid]
        case = dict(
            id=sid,
            operator=meta["operator"] or "no_diff",
            tier=meta["split"],
            description=meta.get("gt_description"),
            target_box=meta.get("target_box"),
            models={},
        )
        for field, key in (
            ("expected", "reference_path"),
            ("actual", "candidate_path"),
        ):
            src = (a.dataset / entry[key]).resolve()
            if not src.is_relative_to(a.dataset.resolve()):
                raise ValueError("Image path escapes dataset")
            name = hashlib.sha256(src.read_bytes()).hexdigest() + ".png"
            shutil.copyfile(src, a.out / "images" / name)
            case[field] = "/demo/images/" + name
        for model in MODELS:
            source = loaded.get(model, {})
            record = {}
            if sid in source.get("base", {}):
                base = source["base"][sid]
                record["prediction"] = dict(
                    model_id=model,
                    source="recorded",
                    threshold=profiles[model]["threshold"],
                    detected=base["score"] >= profiles[model]["threshold"],
                    **{k: base.get(k) for k in ("score", "box", "point", "op_pred")},
                )
                coverage[model] += 1
            if sid in source.get("verification", {}):
                verification = source["verification"][sid]
                record["verification"] = {
                    "decision": verification.get("decision"),
                    "description": verification.get("description"),
                    "called": verification.get(
                        "called", verification.get("box") is not None
                    ),
                }
            if sid in source.get("judged", {}):
                record["judge"] = source["judged"][sid]
            if a.require_complete and any(
                k not in record for k in ("prediction", "verification", "judge")
            ):
                raise ValueError(f"Missing {model} evidence for {sid}")
            case["models"][model] = record
        cases.append(case)
    metrics = json.loads((ROOT / "docs/results/diffspot/comparison.json").read_text())[
        "models"
    ]
    result = dict(
        version=1,
        seed=490,
        source="Frozen full DiffSpot runs; selected replay is not a new benchmark",
        cases=cases,
        metrics=metrics,
        coverage=coverage,
        inputs={
            f"{m}/{kind}": hashlib.sha256(Path(path).read_bytes()).hexdigest()
            for m, config in sources.items()
            for kind, path in config.items()
            if Path(path).is_file()
        },
    )
    (a.out / "catalog.json").write_text(
        json.dumps(result, ensure_ascii=False), encoding="utf-8"
    )
    shutil.copyfile(a.dataset / "UPSTREAM_LICENSE.txt", a.out / "UPSTREAM_LICENSE.txt")
    print(
        json.dumps(
            dict(cases=len(cases), base_coverage=coverage, complete=a.require_complete)
        )
    )


if __name__ == "__main__":
    main()

"""Make portable parity fixtures from existing image-only inputs and predictions.

No annotations, model, judge or API is loaded. This is an inference compatibility
check, not a new validation split or benchmark.
"""

import argparse
import json
import math
from pathlib import Path
import shutil

from prepare_demo_models import reference, sha, write_json


def rows(path):
    values = {}
    with Path(path).open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                continue
            value = json.loads(line)
            key = value.get("sample_id", value.get("id"))
            if not isinstance(key, str) or key in values:
                raise ValueError(f"Missing or duplicate sample ID in {path}")
            values[key] = value
    return values


def build(dataset, predictions, model, out, n=4):
    dataset, predictions, out = Path(dataset).resolve(), Path(predictions), Path(out)
    if not 2 <= n <= 44:
        raise ValueError("Use 2-44 parity pairs")
    inputs, saved = rows(dataset / "inference.jsonl"), rows(predictions)
    shared = sorted(set(inputs) & set(saved))
    controls = [key for key in shared if key.startswith("nodiff-")]
    changes = [key for key in shared if key not in controls]
    if not controls or len(changes) < n - 1:
        raise ValueError(
            "Need existing predictions for one identical control and the requested changed pairs"
        )
    differing_heights = [
        key
        for key in changes
        if inputs[key]["size_ref"][1] != inputs[key]["size_cand"][1]
    ]
    chosen = [controls[0]] + differing_heights[:1]
    chosen += [key for key in changes if key not in chosen][: n - len(chosen)]
    prepared = []
    for key in chosen:
        prediction = saved[key]
        score = prediction.get("score")
        if (
            not isinstance(score, (int, float))
            or not math.isfinite(score)
            or not 0 <= score <= 1
        ):
            raise ValueError(f"{key}: invalid saved score")
        if any(field not in prediction for field in ("box", "point")):
            raise ValueError(
                f"{key}: saved prediction must contain box and point, including explicit nulls"
            )
        paths = []
        for field in ("reference_path", "candidate_path"):
            path = (dataset / inputs[key][field]).resolve()
            if not path.is_relative_to(dataset) or not path.is_file():
                raise ValueError(f"{key}: invalid image path")
            paths.append(path)
        prepared.append(
            (
                key,
                paths,
                {
                    k: prediction[k]
                    for k in ("score", "box", "point", "op_pred")
                    if k in prediction
                },
            )
        )
    if out.exists():
        raise ValueError("Preserving existing fixtures; choose a fresh --out directory")
    (out / "images").mkdir(parents=True)
    result = []
    for key, paths, prediction in prepared:
        row = dict(id=key, prediction=prediction)
        for field, path in zip(("expected", "actual"), paths):
            digest = sha(path)
            relative = f"images/{digest}{path.suffix.lower()}"
            if not (out / relative).exists():
                shutil.copyfile(path, out / relative)
            row[field], row[f"{field}_sha256"] = relative, digest
        result.append(row)
    fixture = out / "fixtures.jsonl"
    fixture.write_text(
        "".join(json.dumps(row) + "\n" for row in result), encoding="utf-8"
    )
    write_json(
        out / "fixtures.metadata.json",
        dict(
            version=1,
            model=model,
            checkpoint_sha256=reference()["models"][model]["checkpoint_sha256"],
            dataset_manifest_sha256=sha(dataset / "manifest.json"),
            source_predictions_sha256=sha(predictions),
            fixtures_sha256=sha(fixture),
            sample_ids=chosen,
            selection="One identical control, differing heights where available, then sorted changed IDs",
            purpose="Compatibility only; numerical parity not run",
        ),
    )
    return fixture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--model", choices=reference()["models"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--n", type=int, default=4)
    args = parser.parse_args()
    try:
        print(
            "Prepared:",
            build(args.dataset, args.predictions, args.model, args.out, args.n),
        )
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

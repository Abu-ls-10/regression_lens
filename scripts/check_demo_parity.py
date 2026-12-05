"""Compare real adapters with saved predictions; no retraining or paid calls."""

import argparse, json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from regression_lens.demo.service import Service


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", required=True)
    p.add_argument("--model", required=True)
    p.add_argument(
        "--fixtures",
        type=Path,
        required=True,
        help="JSONL: expected, actual, prediction; image paths relative to fixture file",
    )
    p.add_argument("--device", default="cpu")
    p.add_argument("--score-atol", type=float, default=1e-5)
    a = p.parse_args()
    service = Service(a.manifest, device=a.device)
    report = []
    for line in a.fixtures.read_text().splitlines():
        row = json.loads(line)
        pair = service.prepare(
            a.fixtures.parent / row["expected"],
            a.fixtures.parent / row["actual"],
            "parity",
        )
        r = service.predict(pair["pair_id"], a.model, "parity")
        ref = row["prediction"]
        assert abs(r["score"] - ref["score"]) <= a.score_atol, "Score differs"
        for key in ("box", "point", "op_pred"):
            assert r.get(key) == ref.get(
                key
            ), f"{key} differs: {r.get(key)} != {ref.get(key)}"
        assert r["detected"] == (ref["score"] >= r["threshold"]), "Decision differs"
        report.append(
            dict(
                model=a.model,
                elapsed_seconds=r["elapsed_seconds"],
                checkpoint_sha256=r["provenance"]["checkpoint_sha256"],
            )
        )
    print(json.dumps(dict(passed=len(report), runtime=a.device, runs=report), indent=2))


if __name__ == "__main__":
    main()

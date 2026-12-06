"""Copy public aggregate results for offline pages; optionally check for drift."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = ROOT / "docs/results/diffspot/comparison.json"
    target = ROOT / "apps/web/src/benchmark.json"
    report = json.loads(source.read_text(encoding="utf-8"))
    content = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not target.exists() or json.loads(target.read_text(encoding="utf-8")) != report:
            raise SystemExit(
                "Frontend metrics are stale. Run python3 scripts/sync_demo_metrics.py"
            )
    else:
        target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()

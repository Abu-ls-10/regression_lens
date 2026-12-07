"""Package only the CPU gateway source; never copy credentials or checkpoints."""

import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def package(out):
    out = Path(out)
    if out.exists():
        raise ValueError("Preserving existing output; choose a fresh directory")
    out.mkdir(parents=True)
    for name in ("README.md", "requirements.txt", "app.py"):
        shutil.copyfile(ROOT / "apps/gateway" / name, out / name)
    target = out / "src/regression_lens/__init__.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('"""Regression Lens CPU gateway package."""\n', encoding="utf-8")
    for name in (
        "__init__.py",
        "app.py",
        "gateway.py",
        "service.py",
        "verification.py",
    ):
        target = out / "src/regression_lens/demo" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "src/regression_lens/demo" / name, target)
    (out / "configs").mkdir()
    shutil.copyfile(ROOT / "configs/demo.models.json", out / "configs/demo.models.json")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(package(args.out).resolve())

"""Prepare an inspectable Space package. Never provisions services or uploads secrets."""

import argparse, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--permission-record", type=Path, required=True)
    a = p.parse_args()
    if not a.permission_record.is_file():
        raise ValueError(
            "A documented FC-Siam permission record is required for the public package"
        )
    record = json.loads(a.permission_record.read_text())
    if not record.get("public_hosting_grant") or not record.get("source"):
        raise ValueError(
            "Permission record must identify the hosting grant and its source"
        )
    if a.out.exists():
        raise ValueError("Preserving existing output; choose a fresh directory")
    a.out.mkdir(parents=True)
    shutil.copytree(
        ROOT / "src",
        a.out / "src",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    shutil.copytree(ROOT / "configs", a.out / "configs")
    (a.out / "scripts").mkdir()
    for name in ("diffspot_kimi.py", "openrouter.py"):
        shutil.copyfile(ROOT / "scripts" / name, a.out / "scripts" / name)
    shutil.copyfile(ROOT / "pyproject.toml", a.out / "pyproject.toml")
    for name in ("README.md", "requirements.txt", "app.py"):
        shutil.copyfile(ROOT / "apps/inference" / name, a.out / name)
    shutil.copyfile(a.permission_record, a.out / "FC_SIAM_PERMISSION.json")
    print("Prepared for review:", a.out.resolve())


if __name__ == "__main__":
    main()

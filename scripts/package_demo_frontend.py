"""Package the built research frontend, excluding private replay data and weights."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def package(dist, out):
    dist, out = Path(dist), Path(out)
    if not (dist / "index.html").is_file() or not (dist / "assets").is_dir():
        raise ValueError("Build the Vite frontend before packaging")
    if out.exists() or Path(str(out) + ".sha256").exists():
        raise ValueError("Preserving existing package; choose a fresh output")
    files = {"index.html": dist / "index.html"}
    for path in sorted((dist / "assets").rglob("*")):
        if path.is_file():
            if path.is_symlink() or not path.resolve().is_relative_to(dist.resolve()):
                raise ValueError("Build asset escapes the distribution directory")
            files[path.relative_to(dist).as_posix()] = path
    receipt = {
        "purpose": "Static research frontend; no model server or private replay data",
        "files": {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in files.items()
        },
        "replay_included": False,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out, "x", ZIP_DEFLATED) as archive:
        for name, path in files.items():
            archive.write(path, name)
        archive.write(ROOT / "apps/web/vercel.json", "vercel.json")
        archive.writestr("_redirects", "/* /index.html 200\n")
        archive.writestr("PACKAGE.json", json.dumps(receipt, indent=2) + "\n")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    Path(str(out) + ".sha256").write_bytes(f"{digest}  {out.name}\n".encode("ascii"))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "apps/web/dist")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print("Prepared static frontend:", package(args.dist, args.out).resolve())

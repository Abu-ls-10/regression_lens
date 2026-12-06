"""Package the built research frontend, excluding private replay data and weights."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def selected_replay(replay, approved_ids):
    """Export only explicitly selected cases and their original PNGs."""
    catalog = json.loads((replay / "catalog.json").read_text(encoding="utf-8"))
    if (
        not isinstance(approved_ids, list)
        or not approved_ids
        or any(not isinstance(item, str) for item in approved_ids)
        or len(set(approved_ids)) != len(approved_ids)
    ):
        raise ValueError("Provide a nonempty list of distinct approved case IDs")
    approved = set(approved_ids)
    cases = [case for case in catalog["cases"] if case["id"] in approved]
    if len(cases) != len(approved) or {case["id"] for case in cases} != approved:
        raise ValueError("Approved IDs must match cases in the frozen replay catalog")
    files = {}
    for case in cases:
        for field in ("expected", "actual"):
            relative = case[field]
            match = re.fullmatch(r"/demo/images/([a-f0-9]{64})\.png", relative)
            if not match:
                raise ValueError("Unexpected replay image path")
            image_path = replay / "images" / (match[1] + ".png")
            if not image_path.resolve().is_relative_to(replay.resolve()):
                raise ValueError("Replay image escapes the approved directory")
            data = image_path.read_bytes()
            if hashlib.sha256(data).hexdigest() != match[1]:
                raise ValueError("Replay image differs from its catalog fingerprint")
            files[relative.lstrip("/")] = data
    catalog["cases"] = cases
    catalog["coverage"] = {
        model: sum("prediction" in case["models"].get(model, {}) for case in cases)
        for model in catalog["coverage"]
    }
    files["demo/catalog.json"] = json.dumps(catalog, ensure_ascii=False).encode("utf-8")
    files["demo/UPSTREAM_LICENSE.txt"] = (replay / "UPSTREAM_LICENSE.txt").read_bytes()
    return files


def package(dist, out, *, replay=None, approved_ids=None):
    dist, out = Path(dist), Path(out)
    if not (dist / "index.html").is_file() or not (dist / "assets").is_dir():
        raise ValueError("Build the Vite frontend before packaging")
    if out.exists() or Path(str(out) + ".sha256").exists():
        raise ValueError("Preserving existing package; choose a fresh output")
    if (replay is None) != (approved_ids is None):
        raise ValueError("Supply both replay directory and approved case IDs")
    replay_files = (
        selected_replay(Path(replay), approved_ids) if replay is not None else {}
    )
    files = {"index.html": dist / "index.html"}
    for name in ("favicon.ico", "site.webmanifest"):
        if (dist / name).is_file():
            files[name] = dist / name
    for path in sorted(
        list((dist / "assets").rglob("*"))
        + list((dist / "branding").rglob("*"))
    ):
        if path.is_file():
            if path.is_symlink() or not path.resolve().is_relative_to(dist.resolve()):
                raise ValueError("Build asset escapes the distribution directory")
            files[path.relative_to(dist).as_posix()] = path
    receipt = {
        "purpose": "Static research frontend",
        "files": {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in files.items()
        },
        "replay_included": bool(replay_files),
        "replay_files": {
            name: hashlib.sha256(data).hexdigest()
            for name, data in replay_files.items()
        },
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out, "x", ZIP_DEFLATED) as archive:
        for name, path in files.items():
            archive.write(path, name)
        for name, data in replay_files.items():
            archive.writestr(name, data)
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
    parser.add_argument("--replay", type=Path)
    parser.add_argument(
        "--approved-cases", type=Path, help="JSON list of cleared case IDs"
    )
    args = parser.parse_args()
    approved = (
        json.loads(args.approved_cases.read_text(encoding="utf-8"))
        if args.approved_cases
        else None
    )
    print(
        "Prepared static frontend:",
        package(
            args.dist, args.out, replay=args.replay, approved_ids=approved
        ).resolve(),
    )

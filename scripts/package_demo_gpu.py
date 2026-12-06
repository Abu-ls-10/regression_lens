"""Package current adapters, selected weights and small fixtures for private lab checks."""

import argparse
import json
from pathlib import Path
import zipfile

from prepare_demo_models import check_frozen, read_json, sha

ROOT = Path(__file__).resolve().parents[1]


def source_files(root):
    """Include runtime sources, excluding metadata rewritten by pip install -e."""
    for path in root.rglob("*"):
        if any(
            part == "__pycache__" or part.endswith((".egg-info", ".dist-info"))
            for part in path.relative_to(root).parts
        ):
            continue
        if path.is_file() and (
            path.suffix in {".py", ".json", ".txt"} or path.name == "LICENSE"
        ):
            yield path


def package(out):
    out = Path(out)
    if out.exists() or Path(str(out) + ".sha256").exists():
        raise ValueError("Preserving existing package; choose a fresh output")
    manifest_path = ROOT / "outputs/demo/models/manifest.json"
    manifest = read_json(manifest_path)
    check_frozen(manifest)
    files = {}

    def add(path, name):
        if not path.is_file():
            raise ValueError(f"Missing package input: {path}")
        files[name] = path

    add(manifest_path, "outputs/demo/models/manifest.json")
    for path in source_files(ROOT / "src"):
        add(path, path.relative_to(ROOT).as_posix())
    for name in [
        "pyproject.toml",
        "README.md",
        "configs/demo.models.json",
        "configs/prompts/kimi_diffspot_verification_v1.txt",
        "scripts/prepare_demo_models.py",
        "scripts/check_demo_parity.py",
        "scripts/run_demo_gpu_checks.py",
        "scripts/setup_demo_gpu.sh",
        "scripts/diffspot_kimi.py",
        "scripts/openrouter.py",
    ]:
        add(ROOT / name, name)
    for model, profile in manifest["models"].items():
        for field in ["checkpoint", "config"] + (
            ["complete"] if model == "dino" else []
        ):
            if field == "config" and model == "sam2":
                continue
            relative = profile.get(field)
            if not relative:
                raise ValueError(f"{model}: missing {field}")
            path = (manifest_path.parent / relative).resolve()
            if not path.is_relative_to(manifest_path.parent.resolve()):
                raise ValueError("Package requires installed relative artifact paths")
            if field == "checkpoint" and sha(path) != profile["checkpoint_sha256"]:
                raise ValueError(f"{model}: checkpoint hash mismatch")
            add(path, "outputs/demo/models/" + relative)
        folder = ROOT / f"outputs/demo/parity/{model}"
        fixture = folder / "fixtures.jsonl"
        add(fixture, f"outputs/demo/parity/{model}/fixtures.jsonl")
        add(
            folder / "fixtures.metadata.json",
            f"outputs/demo/parity/{model}/fixtures.metadata.json",
        )
        for row in map(json.loads, fixture.read_text(encoding="utf-8").splitlines()):
            for field in ["expected", "actual"]:
                path = (folder / row[field]).resolve()
                if (
                    not path.is_relative_to(folder.resolve())
                    or sha(path) != row[field + "_sha256"]
                ):
                    raise ValueError("Fixture image identity differs")
                add(path, f"outputs/demo/parity/{model}/" + row[field])
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_STORED) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, name)
        archive.writestr(
            "GPU_PACKAGE.json",
            json.dumps(
                dict(
                    purpose="Private lab verification only; no public-hosting grant",
                    files={name: sha(path) for name, path in files.items()},
                ),
                indent=2,
            )
            + "\n",
        )
    Path(str(out) + ".sha256").write_bytes(f"{sha(out)}  {out.name}\n".encode("ascii"))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "outputs/demo/regression-lens-gpu-check.zip"
    )
    args = parser.parse_args()
    print("Created private GPU package:", package(args.out))

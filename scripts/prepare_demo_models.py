"""Export and install selected checkpoint bundles without importing ML packages.

Keep this script beside ../configs/demo.models.json when sharing it with teammates.
Bundles are private artifacts; this tool does not grant public-hosting permission.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "configs/demo.models.json"
ARTIFACTS = ("checkpoint", "config", "complete")
MUTABLE = {*ARTIFACTS, "operators"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def stream_sha(stream):
    value = hashlib.sha256()
    for block in iter(lambda: stream.read(1024**2), b""):
        value.update(block)
    return value.hexdigest()


def sha(path):
    with Path(path).open("rb") as stream:
        return stream_sha(stream)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def reference():
    return read_json(REFERENCE)


def check_frozen(manifest):
    frozen = reference()
    if manifest.get("version") != frozen["version"] or set(
        manifest.get("models", {})
    ) != set(frozen["models"]):
        raise ValueError("The manifest must retain all four frozen model identities")
    for model, expected in frozen["models"].items():
        actual = manifest["models"][model]
        for key, value in expected.items():
            if key not in MUTABLE and actual.get(key) != value:
                raise ValueError(f"{model}: frozen {key} differs")


def operators(value):
    if (
        not isinstance(value, list)
        or len(value) != 13
        or not all(isinstance(x, str) for x in value)
        or len(set(value)) != 13
    ):
        raise ValueError(
            "FC-Siam needs its original ordered list of 13 unique operator names"
        )
    return value


def export_bundle(
    model, checkpoint, out, config=None, complete=None, operator_file=None
):
    manifest = reference()
    profile = manifest["models"][model]
    checkpoint, out = Path(checkpoint), Path(out)
    if sha(checkpoint) != profile["checkpoint_sha256"]:
        raise ValueError(
            f"{model}: checkpoint differs from the selected DiffSpot weights"
        )
    files = {"checkpoint": checkpoint}
    if model in {"dino", "fc_siam_diff", "siglip"}:
        if not config:
            raise ValueError(f"{model}: supply the original --config file")
        configuration = read_json(config)
        if not isinstance(configuration, dict):
            raise ValueError("The original run configuration must be a JSON object")
        files["config"] = Path(config)
    if model == "dino":
        if not complete or not isinstance(read_json(complete), dict):
            raise ValueError("DINO requires its original --complete file")
        files["complete"] = Path(complete)
    if model == "fc_siam_diff":
        profile["operators"] = operators(
            read_json(operator_file) if operator_file else configuration.get("OPS")
        )
    elif operator_file:
        raise ValueError("--operators is only used by FC-Siam")
    archive = out.with_name(out.name + ".zip")
    sidecar = archive.with_name(archive.name + ".sha256")
    if out.exists() or archive.exists() or sidecar.exists():
        raise ValueError("Preserving existing bundle; choose a fresh --out directory")
    out.mkdir(parents=True)
    hashes = {}
    for field, source in files.items():
        name = "checkpoint.pt" if field == "checkpoint" else f"{field}.json"
        relative = f"{model}/{name}"
        destination = out / relative
        destination.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, destination)
        profile[field] = relative
        hashes[relative] = sha(destination)
    write_json(out / "manifest.json", manifest)
    write_json(
        out / "bundle.json",
        dict(
            version=1,
            model=model,
            files=hashes,
            validation="Checkpoint bytes verified; numerical parity and public-hosting permission pending",
        ),
    )
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_STORED) as zipped:
        for path in sorted(out.rglob("*")):
            if path.is_file():
                zipped.write(path, path.relative_to(out).as_posix())
    # Explicit LF bytes avoid Windows CR characters breaking Linux sha256sum.
    sidecar.write_bytes(f"{sha(archive)}  {archive.name}\n".encode("ascii"))
    return archive


def safe_relative(name):
    path = PurePosixPath(name)
    if (
        not name
        or path.is_absolute()
        or ".." in path.parts
        or "\\" in name
        or ":" in name
    ):
        raise ValueError("Unsafe bundle path")
    return path


class Bundle:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.archive = zipfile.ZipFile(self.path) if self.path.is_file() else None
        if self.archive and len({i.filename for i in self.archive.infolist()}) != len(
            self.archive.infolist()
        ):
            self.archive.close()
            raise ValueError("Duplicate archive entries")

    def open(self, name):
        relative = safe_relative(name)
        if self.archive:
            return self.archive.open(relative.as_posix())
        path = (self.path / str(relative)).resolve()
        if not path.is_relative_to(self.path):
            raise ValueError("Bundle file escapes its directory")
        return path.open("rb")

    def json(self, name):
        with self.open(name) as stream:
            return json.load(stream)

    def digest(self, name):
        with self.open(name) as stream:
            return stream_sha(stream)

    def close(self):
        if self.archive:
            self.archive.close()


def install_bundle(path, out):
    source = Bundle(path)
    try:
        manifest, record = source.json("manifest.json"), source.json("bundle.json")
        check_frozen(manifest)
        model = record["model"]
        if model not in manifest["models"]:
            raise ValueError("Unknown model in bundle")
        profile = copy.deepcopy(manifest["models"][model])
        required = {"checkpoint"}
        if model != "sam2":
            required.add("config")
        if model == "dino":
            required.add("complete")
        if any(not profile.get(field) for field in required):
            raise ValueError("Bundle is missing required run artifacts")
        files = {field: profile[field] for field in required}
        for field, relative in files.items():
            safe_relative(relative)
            expected = record["files"].get(relative)
            if not expected or source.digest(relative) != expected:
                raise ValueError(f"{model}: corrupt {field}")
        if record["files"][profile["checkpoint"]] != profile["checkpoint_sha256"]:
            raise ValueError("Bundle checkpoint differs from the selected weights")
        if model == "fc_siam_diff":
            operators(profile.get("operators"))
        out = Path(out).resolve()
        target = out / "manifest.json"
        temporary = out / ".manifest.pending.json"
        if temporary.exists():
            raise ValueError(
                "An earlier install is incomplete; inspect .manifest.pending.json"
            )
        installed = read_json(target) if target.is_file() else reference()
        check_frozen(installed)
        # Check all conflicts before copying anything. Existing research files
        # and different installations are never overwritten.
        destinations = {}
        for field, relative in files.items():
            name = "checkpoint.pt" if field == "checkpoint" else f"{field}.json"
            destination = out / model / name
            if not destination.resolve().is_relative_to(out):
                raise ValueError("Installed artifact path escapes its output directory")
            if destination.exists() and sha(destination) != record["files"][relative]:
                raise ValueError(f"Preserving conflicting file: {destination}")
            destinations[field] = destination
        for field, destination in destinations.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not destination.exists():
                with (
                    source.open(files[field]) as stream,
                    destination.open("xb") as writer,
                ):
                    shutil.copyfileobj(stream, writer, length=1024**2)
            profile[field] = destination.relative_to(out).as_posix()
        installed["models"][model] = profile
        write_json(temporary, installed)
        temporary.replace(target)
        return target
    finally:
        source.close()


def inspect_manifest(path):
    path = Path(path).resolve()
    manifest = read_json(path)
    check_frozen(manifest)
    results = []
    for model, profile in manifest["models"].items():
        required = (
            ["checkpoint"]
            + (["config"] if model != "sam2" else [])
            + (["complete"] if model == "dino" else [])
        )
        missing = [
            field
            for field in required
            if not profile.get(field) or not (path.parent / profile[field]).is_file()
        ]
        valid = (
            not missing
            and sha(path.parent / profile["checkpoint"]) == profile["checkpoint_sha256"]
        )
        results.append(
            dict(
                model=model,
                checkpoint_verified=bool(valid),
                missing=missing,
                status=(
                    "ready_for_parity" if valid else "missing_or_mismatched_artifacts"
                ),
            )
        )
    return dict(
        models=results,
        all_checkpoints_verified=all(r["checkpoint_verified"] for r in results),
        numerical_parity="not tested",
        public_hosting_permission="not established by this tool",
    )


def export_kit(out):
    """Share only the standalone exporter, its registry and handoff instructions."""
    out = Path(out)
    sidecar = out.with_name(out.name + ".sha256")
    if out.exists() or sidecar.exists():
        raise ValueError("Preserving an existing export kit; choose a fresh --out path")
    files = {
        "scripts/prepare_demo_models.py": Path(__file__),
        "configs/demo.models.json": REFERENCE,
        "README.md": ROOT / "docs/application/demo-model-handoff.md",
    }
    for path in files.values():
        if not path.is_file():
            raise ValueError("Build the handoff kit from the project repository")
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, path in files.items():
            archive.write(path, name)
        archive.writestr(
            "FILES.sha256.json",
            json.dumps({name: sha(path) for name, path in files.items()}, indent=2)
            + "\n",
        )
    sidecar.write_bytes(f"{sha(out)}  {out.name}\n".encode("ascii"))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser("export")
    export.add_argument("--model", choices=reference()["models"], required=True)
    export.add_argument("--checkpoint", type=Path, required=True)
    export.add_argument("--config", type=Path)
    export.add_argument("--complete", type=Path)
    export.add_argument("--operators", type=Path)
    export.add_argument("--out", type=Path, required=True)
    install = sub.add_parser("install")
    install.add_argument("--bundle", type=Path, required=True)
    install.add_argument("--out", type=Path, default=ROOT / "outputs/demo/models")
    inspect = sub.add_parser("inspect")
    inspect.add_argument("--manifest", type=Path, default=REFERENCE)
    inspect.add_argument("--out", type=Path)
    kit = sub.add_parser("kit")
    kit.add_argument(
        "--out",
        type=Path,
        default=ROOT / "outputs/demo/regression-lens-model-export-kit.zip",
    )
    args = parser.parse_args()
    try:
        if args.command == "export":
            print(
                "Created private bundle:",
                export_bundle(
                    args.model,
                    args.checkpoint,
                    args.out,
                    args.config,
                    args.complete,
                    args.operators,
                ),
            )
        elif args.command == "install":
            print("Installed manifest:", install_bundle(args.bundle, args.out))
        elif args.command == "kit":
            print("Created teammate handoff kit:", export_kit(args.out))
        else:
            report = inspect_manifest(args.manifest)
            if args.out:
                args.out.parent.mkdir(parents=True, exist_ok=True)
                write_json(args.out, report)
            print(json.dumps(report, indent=2))
            return 0 if report["all_checkpoints_verified"] else 1
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

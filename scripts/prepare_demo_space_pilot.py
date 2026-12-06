"""Stage a ZeroGPU Space with frozen model artifacts for review."""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil

from package_demo_space import package, ROOT
from prepare_demo_models import check_frozen


def prepare(
    manifest_path, out, models=("dino",), *, public=False, public_fc_siam=False
):
    manifest_path, out = Path(manifest_path).resolve(), Path(out)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    check_frozen(manifest)
    models = tuple(models)
    if public and "fc_siam_diff" in models and not public_fc_siam:
        raise ValueError(
            "FC-Siam remains in the benchmark until its hosting terms are clarified"
        )
    if (
        not models
        or len(set(models)) != len(models)
        or set(models) - {"dino", "siglip", "sam2", "fc_siam_diff"}
    ):
        raise ValueError("Private pilot requires distinct known model selections")
    selected = copy.deepcopy(manifest)
    inputs = {}
    for model, profile in selected["models"].items():
        profile.pop("hosting_scope", None)
        if model in models and not public:
            profile["hosting_scope"] = "private-pilot"
        for field in ("checkpoint", "config", "complete"):
            original = profile.get(field)
            profile[field] = None
            if model not in models or not original:
                continue
            source = Path(original)
            source = source if source.is_absolute() else manifest_path.parent / source
            if not source.is_file():
                raise ValueError(f"Missing {model} {field}")
            if (
                field == "checkpoint"
                and hashlib.sha256(source.read_bytes()).hexdigest()
                != profile["checkpoint_sha256"]
            ):
                raise ValueError(f"Wrong frozen checkpoint for {model}")
            filename = {
                "checkpoint": "checkpoint.pt",
                "config": "config.json",
                "complete": "complete.json",
            }[field]
            relative = f"{model}/{filename}"
            inputs[relative] = source
            profile[field] = relative
        if model in models:
            needed = (
                ["checkpoint"]
                + (["config"] if model != "sam2" else [])
                + (["complete"] if model == "dino" else [])
            )
            if any(not profile.get(field) for field in needed):
                raise ValueError(f"Incomplete artifacts for {model}")
    include_fc_siam = public and public_fc_siam and "fc_siam_diff" in models
    package(
        out,
        private_preview=not public,
        public_detectors=public,
        include_fc_siam=include_fc_siam,
    )
    for name, source in inputs.items():
        target = out / "models" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    (out / "models/manifest.json").write_text(
        json.dumps(selected, indent=2) + "\n", encoding="utf-8"
    )
    app = out / "app.py"
    app.write_text(
        app.read_text()
        .replace(
            'os.environ.setdefault("DEMO_RUNTIME", "zerogpu")',
            'os.environ.setdefault("DEMO_RUNTIME", "zerogpu")\nos.environ.setdefault("DEMO_MODEL_MANIFEST", "models/manifest.json")',
        )
        .replace(
            "\nmain()",
            (
                f"\nmain(public=True, public_fc_siam={include_fc_siam!r})"
                if public
                else "\nmain()"
            ),
        ),
        encoding="utf-8",
    )
    readme = out / "README.md"
    text = readme.read_text(encoding="utf-8")
    if public:
        text = text.split("\n\nFour-model inference backend")[0]
    else:
        text = text.split("\n## Private preparation only")[0]
    readme.write_text(
        text
        + (
            "\n\n## Public detector candidate\n\nInstalled tracks: "
            if public
            else "\n## Private ZeroGPU pilot\n\nInstalled tracks: "
        )
        + ", ".join(models)
        + (
            ". Browser tab capture runs on the visitor's device. Sponsored Kimi requires server configuration and a visitor code.\n"
            if public
            else ". Frozen checkpoints are included for private hosted validation.\n"
        ),
        encoding="utf-8",
    )
    (out / "PACKAGE.json").write_text(
        json.dumps(
            {
                "purpose": (
                    "public-detector-review" if public else "private-zerogpu-pilot"
                ),
                "models": models,
                "public_fc_siam": include_fc_siam,
                "contains_checkpoints": True,
                "contains_replay_images": False,
                "hosted_validation": "pending",
                "public_release_approved": False,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest", type=Path, default=ROOT / "outputs/demo/models/manifest.json"
    )
    parser.add_argument("--models", nargs="+")
    parser.add_argument(
        "--public-detectors",
        action="store_true",
        help="Stage public detector source and checkpoint files for review",
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--public-fc-siam",
        action="store_true",
        help="Include FC-Siam after the project operator clears its use",
    )
    args = parser.parse_args()
    print(
        "Prepared for review:",
        prepare(
            args.manifest,
            args.out,
            args.models
            or (
                ["dino", "siglip", "sam2"]
                + (["fc_siam_diff"] if args.public_fc_siam else [])
                if args.public_detectors
                else ["dino"]
            ),
            public=args.public_detectors,
            public_fc_siam=args.public_fc_siam,
        ).resolve(),
    )

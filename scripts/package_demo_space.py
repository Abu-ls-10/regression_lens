"""Prepare an inspectable Space package. Never provisions services or uploads secrets."""

import argparse, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def package(
    out,
    permission_record=None,
    private_preview=False,
    *,
    public_detectors=False,
    include_fc_siam=False,
):
    out = Path(out)
    if not private_preview and not public_detectors:
        if permission_record is None or not Path(permission_record).is_file():
            raise ValueError(
                "A documented FC-Siam permission record is required for the public package"
            )
        record = json.loads(Path(permission_record).read_text())
        if record.get("public_hosting_grant") is not True or not record.get("source"):
            raise ValueError(
                "Permission record must identify the hosting grant and its source"
            )
    if out.exists():
        raise ValueError("Preserving existing output; choose a fresh directory")
    out.mkdir(parents=True)
    shutil.copytree(
        ROOT / "src",
        out / "src",
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            "*.egg-info",
            "*.dist-info",
            *(
                ("private_space.py", "capture.py")
                + (() if include_fc_siam else ("fc_siam_diff.py", "fc_recipe.py"))
                if public_detectors
                else ()
            ),
        ),
    )
    for name in ("demo.models.json", "prompts/kimi_diffspot_verification_v1.txt"):
        target = out / "configs" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "configs" / name, target)
    (out / "scripts").mkdir()
    for name in ("diffspot_kimi.py", "openrouter.py"):
        shutil.copyfile(ROOT / "scripts" / name, out / "scripts" / name)
    shutil.copyfile(ROOT / "pyproject.toml", out / "pyproject.toml")
    for name in ("README.md", "requirements.txt", "app.py"):
        shutil.copyfile(ROOT / "apps/inference" / name, out / name)
    if private_preview:
        with (out / "README.md").open("a", encoding="utf-8") as stream:
            stream.write(
                "\n## Private preparation only\n\nThis source-only preview is not approved for publication. "
                "Checkpoint files, credentials, permission evidence and hosted validation are not included.\n"
            )
    elif not public_detectors:
        shutil.copyfile(permission_record, out / "FC_SIAM_PERMISSION.json")
    (out / "PACKAGE.json").write_text(
        json.dumps(
            {
                "purpose": (
                    "private-preview" if private_preview else "public-source-review"
                ),
                "contains_checkpoints": False,
                "contains_replay_images": False,
                "hosted_validation": "pending",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--permission-record", type=Path)
    p.add_argument(
        "--private-preview",
        action="store_true",
        help="Prepare source for private inspection without claiming public hosting permission",
    )
    a = p.parse_args()
    print(
        "Prepared for review:",
        package(a.out, a.permission_record, a.private_preview).resolve(),
    )


if __name__ == "__main__":
    main()

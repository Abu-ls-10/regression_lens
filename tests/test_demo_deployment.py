"""Deployment preparation must preserve release gates and exclude private data."""

import json
from pathlib import Path
import sys
from zipfile import ZipFile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import package_demo_frontend as frontend
import package_demo_space as space


def test_source_preview_excludes_local_metadata_and_artifacts(tmp_path):
    out = space.package(tmp_path / "source", private_preview=True)
    assert (
        json.loads((out / "PACKAGE.json").read_text())["purpose"] == "private-preview"
    )
    assert not list(out.rglob("*.egg-info"))
    assert not list(out.rglob("*.pt"))
    assert not (out / "outputs").exists()
    assert not (out / "FC_SIAM_PERMISSION.json").exists()
    assert "not approved for publication" in (out / "README.md").read_text()
    assert {
        p.relative_to(out / "configs").as_posix()
        for p in (out / "configs").rglob("*")
        if p.is_file()
    } == {"demo.models.json", "prompts/kimi_diffspot_verification_v1.txt"}
    with pytest.raises(ValueError, match="Preserving"):
        space.package(out, private_preview=True)


def test_public_source_package_still_requires_explicit_permission(tmp_path):
    out = tmp_path / "source"
    with pytest.raises(ValueError, match="permission record"):
        space.package(out)
    record = tmp_path / "permission.json"
    record.write_text(
        json.dumps({"public_hosting_grant": "false", "source": "fixture"})
    )
    with pytest.raises(ValueError, match="hosting grant"):
        space.package(out, record)
    assert not out.exists()


def test_frontend_package_excludes_replay_and_other_private_files(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html></html>")
    (dist / "assets/app.js").write_text("console.log('research');")
    (dist / "demo").mkdir()
    (dist / "demo/private.png").write_bytes(b"private screenshot")
    (dist / ".env").write_text("PRIVATE=must-not-ship")
    out = frontend.package(dist, tmp_path / "frontend.zip")
    with ZipFile(out) as archive:
        assert set(archive.namelist()) == {
            "index.html",
            "assets/app.js",
            "vercel.json",
            "_redirects",
            "PACKAGE.json",
        }
        assert not json.loads(archive.read("PACKAGE.json"))["replay_included"]
    with pytest.raises(ValueError, match="Preserving"):
        frontend.package(dist, out)
    assert b"\r" not in Path(str(out) + ".sha256").read_bytes()

"""Deployment preparation must preserve release gates and exclude private data."""

import json
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import package_demo_frontend as frontend
import package_demo_space as space
import prepare_demo_space_pilot as pilot
from regression_lens.demo.service import Service


def test_pilot_rejects_unknown_model(tmp_path):
    root = Path(__file__).resolve().parents[1]
    with pytest.raises(ValueError, match="known model"):
        pilot.prepare(
            root / "configs/demo.models.json", tmp_path / "pilot", ["unknown"]
        )
    assert not (tmp_path / "pilot").exists()


def test_pilot_rejects_wrong_checkpoint_before_staging(tmp_path):
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "configs/demo.models.json").read_text())
    (tmp_path / "wrong.pt").write_bytes(b"not the frozen checkpoint")
    manifest["models"]["dino"]["checkpoint"] = "wrong.pt"
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="Wrong frozen checkpoint"):
        pilot.prepare(path, tmp_path / "pilot")
    assert not (tmp_path / "pilot").exists()


def test_source_preview_excludes_local_metadata_and_artifacts(tmp_path):
    out = space.package(tmp_path / "source", private_preview=True)
    assert (
        json.loads((out / "PACKAGE.json").read_text())["purpose"] == "private-preview"
    )
    assert not list(out.rglob("*.egg-info"))
    assert not list(out.rglob("*.pt"))
    assert not (out / "outputs").exists()
    requirements = (out / "requirements.txt").read_text()
    assert "-e ." not in requirements
    assert "torch==2.8.0" in requirements
    assert "huggingface-hub==0.36.2" in requirements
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


def test_public_detector_package_excludes_private_implementation(tmp_path):
    out = space.package(tmp_path / "public", public_detectors=True)
    assert not list(out.rglob("fc_siam_diff.py"))
    assert not list(out.rglob("fc_recipe.py"))
    assert not list(out.rglob("private_space.py"))
    assert not list(out.rglob("capture.py"))
    with pytest.raises(ValueError, match="hosting terms"):
        pilot.prepare(
            out / "configs/demo.models.json",
            tmp_path / "pilot",
            ["fc_siam_diff"],
            public=True,
        )


def test_approved_fc_siam_can_run_in_public_detector_mode(tmp_path, monkeypatch):
    monkeypatch.delenv("FC_SIAM_PUBLIC_PERMISSION", raising=False)
    out = space.package(
        tmp_path / "public", public_detectors=True, include_fc_siam=True
    )
    assert (out / "src/regression_lens/models/fc_siam_diff.py").is_file()
    assert (out / "src/regression_lens/demo/fc_recipe.py").is_file()
    assert not (out / "src/regression_lens/demo/private_space.py").exists()
    service = Service(runtime="zerogpu", public=True, public_fc_siam=True)
    checkpoint, config = tmp_path / "checkpoint.pt", tmp_path / "config.json"
    checkpoint.write_bytes(b"fixture")
    config.write_text("{}")
    service.profiles["fc_siam_diff"].update(
        checkpoint=str(checkpoint), config=str(config)
    )
    assert service.availability("fc_siam_diff") is None
    assert not service.capabilities()["verification_configured"]


def test_public_service_requires_explicit_sponsorship_and_disables_fc(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-fixture")
    monkeypatch.setenv("DEMO_ACCESS_CODE", "ABCD-EFGH-JKMP")
    monkeypatch.setenv("DEMO_VERIFICATION_LEDGER", str(tmp_path / "usage.json"))
    monkeypatch.delenv("DEMO_ENABLE_SPONSORED_KIMI", raising=False)
    service = Service(device="cpu", public=True)
    service.profiles["fc_siam_diff"]["hosting_scope"] = "private-pilot"
    assert not service.capabilities()["verification_configured"]
    assert (
        service.availability("fc_siam_diff")
        == "Available in recorded benchmark results"
    )
    monkeypatch.setenv("DEMO_ENABLE_SPONSORED_KIMI", "1")
    capabilities = Service(device="cpu", public=True).capabilities()
    assert capabilities["verification_configured"]
    assert capabilities["verification_requires_code"]
    assert not capabilities["capture_available"]
    monkeypatch.setenv("DEMO_ACCESS_CODE", "ABC-DEF-GHJ-KM")
    assert not Service(device="cpu", public=True).capabilities()["verification_configured"]


def test_frontend_package_excludes_replay_and_other_private_files(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html></html>")
    (dist / "assets/app.js").write_text("console.log('research');")
    (dist / "favicon.ico").write_bytes(b"icon")
    (dist / "branding").mkdir()
    (dist / "branding/social-card.png").write_bytes(b"social card")
    (dist / "demo").mkdir()
    (dist / "demo/private.png").write_bytes(b"private screenshot")
    (dist / ".env").write_text("PRIVATE=must-not-ship")
    out = frontend.package(dist, tmp_path / "frontend.zip")
    with ZipFile(out) as archive:
        assert set(archive.namelist()) == {
            "index.html",
            "assets/app.js",
            "favicon.ico",
            "branding/social-card.png",
            "vercel.json",
            "_redirects",
            "PACKAGE.json",
        }
        assert not json.loads(archive.read("PACKAGE.json"))["replay_included"]
    with pytest.raises(ValueError, match="Preserving"):
        frontend.package(dist, out)
    assert b"\r" not in Path(str(out) + ".sha256").read_bytes()


def test_replay_exports_only_approved_cases_and_checks_image_hash(tmp_path):
    replay = tmp_path / "replay"
    (replay / "images").mkdir(parents=True)
    cases = []
    for item in ("approved", "private"):
        data = item.encode()
        name = hashlib.sha256(data).hexdigest() + ".png"
        (replay / "images" / name).write_bytes(data)
        url = "/demo/images/" + name
        cases.append(
            {
                "id": item,
                "expected": url,
                "actual": url,
                "models": {"dino": {"prediction": {}}},
            }
        )
    (replay / "catalog.json").write_text(
        json.dumps({"cases": cases, "coverage": {"dino": 2}})
    )
    (replay / "UPSTREAM_LICENSE.txt").write_text("fixture")
    files = frontend.selected_replay(replay, ["approved"])
    assert len(files) == 3
    assert json.loads(files["demo/catalog.json"])["cases"] == [cases[0]]
    assert cases[1]["expected"].lstrip("/") not in files
    first = replay / "images" / Path(cases[0]["expected"]).name
    first.write_bytes(b"changed")
    with pytest.raises(ValueError, match="fingerprint"):
        frontend.selected_replay(replay, ["approved"])

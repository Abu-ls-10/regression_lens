"""The sanity checker passes on a good checkout and points at the failing stage."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "sanity_check.py"


def run(*args):
    done = subprocess.run([sys.executable, str(SCRIPT), "--venv", sys.prefix, *args],
                          cwd=ROOT, capture_output=True, text=True, timeout=300)
    return done.returncode, done.stdout


def test_api_section_never_fails_offline():
    code, out = run("--only", "api")  # no key needed: missing key is a SKIP, not a failure
    assert code == 0, out
    assert "FAIL" not in out


def test_missing_environment_fails_with_fix(tmp_path):
    done = subprocess.run([sys.executable, str(SCRIPT), "--venv", str(tmp_path / "none"), "--only", "setup"],
                          cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 1
    assert "FAIL  environment" in done.stdout and "scripts/setup.sh" in done.stdout


def test_incomplete_diffspot_copy_is_reported(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({"n": 2, "source_revision": "x", "inference_sha256": "0"}))
    (tmp_path / "inference.jsonl").write_text(json.dumps(
        {"sample_id": "a", "reference_path": "images/a.png", "candidate_path": "images/b.png"}) + "\n")
    code, out = run("--only", "data", "--diffspot", str(tmp_path))
    assert code == 1
    assert "WARN  DiffSpot release" in out
    assert "FAIL  inference.jsonl" in out
    assert "FAIL  annotations.jsonl" in out
    assert "FAIL  DiffSpot images" in out

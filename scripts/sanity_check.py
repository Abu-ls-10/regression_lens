#!/usr/bin/env python3
"""Quick sanity check: test each stage on its own and say exactly what to fix.

Run it with any Python 3.8+, from anywhere in the repository:

    python3 scripts/sanity_check.py                       # setup + committed results (~15 s)
    python3 scripts/sanity_check.py --d2c /path/to/d2c_v3 # + check the Design2Code copy
    python3 scripts/sanity_check.py --only data gpu       # just some sections
    python3 scripts/sanity_check.py --online              # + confirm the API key with OpenRouter (free)

Sections, in the order of docs/guides/reproducing.md:

    setup    environment, package, libraries, .env           (level 1)
    results  committed split, scorer tests, result tables    (level 2)
    data     Design2Code and DiffSpot copies, if present     (level 3)
    gpu      PyTorch, CUDA and free disk, if installed       (level 4)
    api      OpenRouter key for Test 2                       (level 5)

Each check prints PASS, FAIL, WARN or SKIP. A FAIL says what to run next.
SKIP means the check doesn't apply yet (for example no dataset given).
The exit code is 1 if anything failed. Nothing is changed, downloaded or paid for.
The API key is never printed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = "docs/guides/reproducing.md"
DIFFSPOT_REVISION = "c6dd79d5e1c0cbb4e7ca234c9f53c418a75e30ce"
PNG = b"\x89PNG\r\n\x1a\n"
SECTIONS = ("setup", "results", "data", "gpu", "api")

COLOR = sys.stdout.isatty() and os.name != "nt"
MARK = {"PASS": "32", "FAIL": "31", "WARN": "33", "SKIP": "90"}
results: list[tuple[str, str]] = []


def report(status: str, name: str, detail: str = "", fix: str = "") -> bool:
    label = f"\033[{MARK[status]}m{status}\033[0m" if COLOR else status
    print(f"  {label}  {name}" + (f": {detail}" if detail else ""))
    if fix and status in ("FAIL", "WARN"):
        print(f"        fix: {fix}")
    results.append((status, name))
    return status == "PASS"


def inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
        return True
    except ValueError:
        return False


def venv_python(venv: Path) -> Path:
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python3")


def in_venv(py: Path, code: str, timeout: int = 120) -> tuple[bool, str]:
    """Run a snippet with the project environment's interpreter; return (ok, output)."""
    try:
        done = subprocess.run([str(py), "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"timed out after {timeout} s"
    out = (done.stdout + done.stderr).strip()
    return done.returncode == 0, out


def read_env_key() -> str:
    """The OpenRouter key, read the same way scripts/openrouter.py does. Never printed."""
    if os.environ.get("OPENROUTER_API_KEY"):
        return os.environ["OPENROUTER_API_KEY"]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "OPENROUTER_API_KEY":
                return value.strip().strip("\"'")
    return ""


# ---------------------------------------------------------------- 1. setup

def check_setup(py: Path, venv: Path) -> bool:
    print("\n[setup] environment (level 1)")
    if not py.exists():
        report("FAIL", "environment", f"no interpreter at {py}",
               "bash scripts/setup.sh   (Windows: scripts\\setup.ps1), or pass --venv PATH")
        return False
    ok, out = in_venv(py, "import sys; print('%d.%d.%d' % sys.version_info[:3]); sys.exit(sys.version_info < (3, 10))")
    if not report("PASS" if ok else "FAIL", "Python 3.10+", out.splitlines()[-1] if out else "",
                  "recreate the environment with Python 3.10 or later: delete it, then bash scripts/setup.sh"):
        return False

    ok, out = in_venv(py, "import regression_lens, pathlib; print(pathlib.Path(regression_lens.__file__).resolve())")
    if not ok:
        report("FAIL", "package installed", "regression_lens does not import", "bash scripts/setup.sh")
        return False
    if not inside(Path(out.splitlines()[-1]), ROOT / "src"):
        report("WARN", "package installed", f"imports from {out}, not this checkout",
               f"{py} -m pip install -e .   (editable install of this folder)")
    else:
        report("PASS", "package installed", "editable, from src/")

    libs = {"numpy": "numpy", "scipy": "scipy", "pytest": "pytest", "yaml": "PyYAML", "matplotlib": "matplotlib"}
    ok, out = in_venv(py, "import importlib.util as u, json; print(json.dumps([m for m in %r if u.find_spec(m) is None]))"
                      % list(libs))
    missing = json.loads(out) if ok else list(libs)
    report("FAIL" if missing else "PASS", "core libraries",
           "missing " + ", ".join(libs[m] for m in missing) if missing else ", ".join(libs.values()),
           "bash scripts/setup.sh")

    if not (ROOT / ".env").exists():
        report("WARN", ".env file", "missing (only Test 2 needs it)", "cp .env.example .env")
    else:
        ignored = subprocess.run(["git", "check-ignore", "-q", ".env"], cwd=ROOT).returncode == 0
        report("PASS" if ignored else "FAIL", ".env file", "present and ignored by Git" if ignored else
               "present but NOT ignored by Git: a key could be committed", "restore the .env line in .gitignore")
    return not missing


# ---------------------------------------------------------------- 2. results

def check_results(py: Path, setup_ok: bool) -> None:
    print("\n[results] committed evidence (level 2)")
    split_path = ROOT / "data/splits/splits_85_15.json"
    try:
        split = json.loads(split_path.read_text())
        sizes = {k: len(split[k]) for k in ("train", "val", "excluded")}
        overlap = set(split["train"]) & set(split["val"]) | (set(split["train"]) | set(split["val"])) & set(split["excluded"])
        good = sizes == {"train": 390, "val": 69, "excluded": 25} and not overlap
        report("PASS" if good else "FAIL", "page split",
               f"{sizes['train']} train / {sizes['val']} val / {sizes['excluded']} excluded"
               + (f", {len(overlap)} pages on two sides" if overlap else ""),
               "git checkout -- data/splits/splits_85_15.json   (the split must never change)")
    except (OSError, KeyError, ValueError) as error:
        report("FAIL", "page split", str(error), "git checkout -- data/splits/splits_85_15.json")

    if not setup_ok:
        report("SKIP", "scorer tests", "fix [setup] first")
        report("SKIP", "result tables", "fix [setup] first")
        return

    ok, out = in_venv(py, "import pytest, sys; sys.exit(pytest.main(['-q', '-p', 'no:cacheprovider', "
                          "'tests/test_scoring.py', 'tests/test_metrics.py', 'tests/test_diffspot.py']))", timeout=300)
    last = out.splitlines()[-1] if out else ""
    report("PASS" if ok else "FAIL", "scorer tests", last,
           f"{py} -m pytest tests/test_scoring.py tests/test_metrics.py tests/test_diffspot.py -x   (to see the failure)")

    # Rebuild the four-track comparison in a temporary copy, so tracked files are never touched.
    committed = ROOT / "docs/results/diffspot"
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "diffspot"
        shutil.copytree(committed, copy)
        ok, out = in_venv(py, "import runpy, sys; sys.argv = ['build', '--root', %r]; "
                              "runpy.run_path('scripts/build_diffspot_comparison.py', run_name='__main__')" % str(copy))
        if not ok:
            report("FAIL", "result tables", "rebuild failed: " + (out.splitlines()[-1] if out else ""),
                   f"{py} scripts/build_diffspot_comparison.py --root <copy>   (to see the error)")
            return
        names = ("comparison.md", "comparison.csv", "comparison.json")
        differ = [n for n in names if (copy / n).read_bytes().replace(b"\r\n", b"\n")
                  != (committed / n).read_bytes().replace(b"\r\n", b"\n")]
    report("FAIL" if differ else "PASS", "result tables",
           "rebuilt " + ("but differ: " + ", ".join(differ) if differ else "from per-track reports; identical to committed"),
           "a per-track report under docs/results/diffspot/ changed; git diff docs/results/diffspot/")


# ---------------------------------------------------------------- 3. data

def png_ok(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            return f.read(8) == PNG
    except OSError:
        return False


def check_d2c(root: Path | None) -> None:
    if root is None:
        report("SKIP", "Design2Code copy", "not given (--d2c PATH or DATA_ROOT)")
        return
    records_path = root / "master_dataset_with_benign.json"
    if not records_path.exists():
        report("FAIL", "Design2Code copy", f"no master_dataset_with_benign.json in {root}",
               f"point --d2c at the unzipped d2c_v3 folder; see {GUIDE}#3-get-the-data")
        return
    try:
        records = json.loads(records_path.read_text())
    except ValueError as error:
        report("FAIL", "Design2Code records", f"unreadable JSON: {error}", "re-copy or re-unzip the dataset")
        return
    labels: dict[str, int] = {}
    for r in records:
        labels[r.get("label")] = labels.get(r.get("label"), 0) + 1
    report("PASS", "Design2Code records", f"{len(records)} pairs (" + ", ".join(f"{v} {k}" for k, v in sorted(labels.items())) + ")")

    split = json.loads((ROOT / "data/splits/splits_85_15.json").read_text())
    pages = {r.get("parent_id") for r in records}
    absent = [p for p in split["train"] + split["val"] if p not in pages]
    report("FAIL" if absent else "PASS", "split pages in data",
           f"{len(absent)} split pages have no pairs, e.g. {absent[:3]}" if absent else "all 459 train/val pages present",
           "this copy is a different dataset version; use the team's d2c_v3")

    val = [r for r in records if r.get("parent_id") in set(split["val"])]
    report("PASS" if len(val) == 1033 else "WARN", "validation pairs", f"{len(val)} (our results use 1,033)",
           "a different count means a different dataset version; numbers won't match ours")

    sample = random.Random(490).sample(records, min(40, len(records)))
    bad = [p for r in sample for p in (r["reference_path"], r["candidate_path"]) if not png_ok(root / p)]
    report("FAIL" if bad else "PASS", "Design2Code images", f"{len(bad)} of {2 * len(sample)} sampled missing or not PNG, e.g. {bad[0]}"
           if bad else f"{2 * len(sample)} sampled screenshots open", "re-copy screenshots/ next to the JSON files")


def check_diffspot(root: Path | None) -> None:
    if root is None:
        report("SKIP", "DiffSpot copy", "not prepared (--diffspot PATH; default data/external/diffspot-full)")
        return
    manifest_path = root / "manifest.json"
    if not manifest_path.exists():
        report("FAIL", "DiffSpot copy", f"no manifest.json in {root}",
               f"python3 scripts/diffspot.py prepare --revision {DIFFSPOT_REVISION[:8]}... --out {root}   (see {GUIDE})")
        return
    manifest = json.loads(manifest_path.read_text())
    pinned = manifest.get("source_revision") == DIFFSPOT_REVISION and manifest.get("n") == 4400 and not manifest.get("preliminary")
    report("PASS" if pinned else "WARN", "DiffSpot release",
           f"revision {str(manifest.get('source_revision'))[:8]}, {manifest.get('n')} pairs"
           + ("" if pinned else " (not the full pinned release our results use)"),
           f"prepare again with --revision {DIFFSPOT_REVISION} and no --limit-pairs")

    for name, key in (("inference.jsonl", "inference_sha256"), ("annotations.jsonl", "annotations_sha256")):
        path = root / name
        if not path.exists():
            report("FAIL", name, "missing", "prepare the dataset again into an empty folder")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines = sum(1 for line in path.open(encoding="utf-8") if line.strip())
        same = digest == manifest.get(key) and lines == manifest.get("n")
        report("PASS" if same else "FAIL", name, f"{lines} rows, checksum " + ("matches manifest" if same else "does NOT match manifest"),
               "the file was edited or partly copied; prepare again into an empty folder")

    rows = [json.loads(line) for line in (root / "inference.jsonl").open(encoding="utf-8") if line.strip()] \
        if (root / "inference.jsonl").exists() else []
    sample = random.Random(490).sample(rows, min(40, len(rows)))
    bad = [p for r in sample for p in (r["reference_path"], r["candidate_path"]) if not png_ok(root / p)]
    if rows:
        report("FAIL" if bad else "PASS", "DiffSpot images", f"{len(bad)} of {2 * len(sample)} sampled missing, e.g. {bad[0]}"
               if bad else f"{2 * len(sample)} sampled images open", "prepare again; the images/ folder is incomplete")


# ---------------------------------------------------------------- 4. gpu

def check_gpu(py: Path, setup_ok: bool) -> None:
    print("\n[gpu] model frameworks (level 4; only needed to train or predict)")
    free = shutil.disk_usage(ROOT).free / 1e9
    report("PASS" if free > 20 else "WARN", "free disk", f"{free:.0f} GB where the repo lives",
           "training caches need tens of GB (SigLIP's feature cache ~285 GB); on the lab see docs/guides/lab-setup.md")
    if not setup_ok:
        report("SKIP", "PyTorch", "fix [setup] first")
        return
    ok, out = in_venv(py, "import torch, json; c = torch.cuda.is_available(); print(json.dumps({'v': torch.__version__, "
                          "'cuda': c, 'name': torch.cuda.get_device_name(0) if c else None, "
                          "'gb': torch.cuda.get_device_properties(0).total_memory / 1e9 if c else 0, "
                          "'mps': getattr(torch.backends, 'mps', None) is not None and torch.backends.mps.is_available()}))")
    if not ok:
        report("SKIP", "PyTorch", "not installed", "bash scripts/setup.sh fc-siam   (or dino / uiclip)")
        return
    info = json.loads(out.splitlines()[-1])
    report("PASS", "PyTorch", info["v"])
    if info["cuda"]:
        report("PASS" if info["gb"] >= 15 else "WARN", "CUDA GPU", f"{info['name']}, {info['gb']:.0f} GB",
               "we trained on a 16 GB RTX 4080; lower the batch size on smaller GPUs")
        ok, out = in_venv(py, "import torch; x = torch.randn(256, 256, device='cuda'); print(float((x @ x).sum()))")
        report("PASS" if ok else "FAIL", "CUDA works", "small matrix multiply ran" if ok else out.splitlines()[-1],
               "PyTorch's CUDA build doesn't match the driver; reinstall from the cu128 index (see " + GUIDE + ")")
    else:
        report("WARN", "CUDA GPU", "none" + (" (Apple MPS available)" if info["mps"] else "") + "; CPU is fine for scoring, too slow to train",
               "on a CUDA machine install the CUDA build of PyTorch (see " + GUIDE + ", level 1)")
    ok, out = in_venv(py, "import importlib.util as u; print(' '.join(m for m in ('transformers', 'datasets') if u.find_spec(m)))")
    report("PASS", "other model libraries", out or "none (transformers/datasets come with the dino, uiclip, diffspot profiles)")


# ---------------------------------------------------------------- 5. api

def check_api(online: bool) -> None:
    print("\n[api] OpenRouter key (level 5; only Test 2 needs it)")
    key = read_env_key()
    if not key:
        report("SKIP", "API key", "OPENROUTER_API_KEY not set; fine unless you run Kimi or the judge")
        return
    report("PASS", "API key", "found (not shown)")
    if not online:
        report("SKIP", "key accepted", "add --online to confirm it with OpenRouter (free, no model call)")
        return
    base = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    request = urllib.request.Request(base + "/credits", headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)["data"]
        left = data["total_credits"] - data["total_usage"]
        report("PASS" if left >= 9 else "WARN", "key accepted", f"${left:.2f} credit left",
               "one full track costs about $8 (Kimi ~$7, judge ~$1); top up before a full run")
    except urllib.error.HTTPError as error:
        report("FAIL", "key accepted", f"OpenRouter answered HTTP {error.code}",
               "the key is wrong or revoked; create a new one at openrouter.ai and update .env")
    except (urllib.error.URLError, OSError, KeyError, ValueError) as error:
        report("FAIL", "key accepted", f"could not reach OpenRouter ({error})", "check the network or proxy, then rerun")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="+", choices=SECTIONS, help="run only these sections")
    parser.add_argument("--venv", type=Path, default=Path(os.environ.get("VENV", ROOT / ".venv")),
                        help="project environment (default: .venv, or $VENV)")
    parser.add_argument("--d2c", type=Path, default=os.environ.get("DATA_ROOT"),
                        help="unzipped Design2Code-derived dataset (default: $DATA_ROOT)")
    parser.add_argument("--diffspot", type=Path, help="prepared DiffSpot folder (default: data/external/diffspot-full if present)")
    parser.add_argument("--online", action="store_true", help="confirm the API key with OpenRouter (free)")
    args = parser.parse_args()
    sections = set(args.only or SECTIONS)
    venv = args.venv if args.venv.is_absolute() else (Path.cwd() / args.venv)
    py = venv_python(venv)
    start = time.time()

    print(f"Regression Lens sanity check ({ROOT.name}, {sys.platform})")
    if "setup" in sections:
        setup_ok = check_setup(py, venv)
    else:
        setup_ok = py.exists() and in_venv(py, "import regression_lens")[0]
    if "results" in sections:
        check_results(py, setup_ok)
    if "data" in sections:
        print("\n[data] local datasets (level 3)")
        check_d2c(args.d2c)
        default = ROOT / "data/external/diffspot-full"
        check_diffspot(args.diffspot or (default if default.exists() else None))
    if "gpu" in sections:
        check_gpu(py, setup_ok)
    if "api" in sections:
        check_api(args.online)

    counts = {s: sum(1 for status, _ in results if status == s) for s in MARK}
    failed = [name for status, name in results if status == "FAIL"]
    print(f"\n{counts['PASS']} passed, {counts['FAIL']} failed, {counts['WARN']} warnings, "
          f"{counts['SKIP']} skipped in {time.time() - start:.0f} s")
    if failed:
        print("Fix the first failure above and rerun; later checks often depend on it.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

"""Artifact integrity and honest parity reporting; no real weights or network."""

import copy
import json
from pathlib import Path
import sys
import zipfile

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_demo_models as bundles
import build_demo_fixtures as fixtures
import check_demo_parity as parity
from diagnose_demo_exporters import compare
from package_demo_gpu import source_files


def test_diagnostic_reports_geometry_independently_from_small_score_drift():
    a = dict(score=.8,box=[0,0,100,50],point=[5,5],op_pred=None)
    b = dict(a,score=.800001,box=[0,0,113,50])
    result = compare(a,b)
    assert result['score_matches'] and not result['box_matches']
    assert result['point_matches'] and result['type_matches']


def test_sam_diagnostic_reference_matches_original_notebook_definitions():
    import ast
    notebook = json.loads(Path('notebooks/convnext_sam2/CSC490_ConvNeXt_SAM2_team.ipynb').read_text(encoding='utf-8'))
    wanted = {'load_pair','SiameseNet','tile_starts','predict_pair'}
    original = {}
    for index in [3,4,6]:
        for node in ast.parse(''.join(notebook['cells'][index]['source'])).body:
            if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in wanted:
                original[node.name] = ast.dump(node,include_attributes=False)
    reference = {node.name:ast.dump(node,include_attributes=False)
        for node in ast.parse(Path('scripts/demo_reference_sam.py').read_text()).body
        if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in wanted}
    assert reference == original and set(reference) == wanted


def test_gpu_package_excludes_metadata_rewritten_by_editable_install(tmp_path):
    src = tmp_path / "src"
    names = [
        "regression_lens/model.py",
        "regression_lens/data.json",
        "regression_lens.egg-info/SOURCES.txt",
        "regression_lens.egg-info/top_level.txt",
        "regression_lens.dist-info/metadata.json",
        "regression_lens/__pycache__/generated.py",
    ]
    for name in names:
        path = src / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fixture")
    before = {p.relative_to(src).as_posix() for p in source_files(src)}
    (src / "regression_lens.egg-info/SOURCES.txt").write_text(
        "rewritten by editable install"
    )
    assert before == {p.relative_to(src).as_posix() for p in source_files(src)}
    assert before == {"regression_lens/model.py", "regression_lens/data.json"}


@pytest.fixture
def selected(tmp_path, monkeypatch):
    checkpoint = tmp_path / "selected.pt"
    checkpoint.write_bytes(b"unit fixture only; not a trained checkpoint")
    frozen = bundles.reference()
    for model in ("dino", "sam2"):
        frozen["models"][model]["checkpoint_sha256"] = bundles.sha(checkpoint)
    reference = tmp_path / "reference.json"
    bundles.write_json(reference, frozen)
    monkeypatch.setattr(bundles, "REFERENCE", reference)
    config, complete = tmp_path / "config.json", tmp_path / "complete.json"
    config.write_bytes(b'{"cache": {}, "seed": 490}\n')
    bundles.write_json(complete, {"checkpoints": [2000]})
    return checkpoint, config, complete


def test_wrong_weights_are_rejected_before_creating_bundle(tmp_path):
    checkpoint = tmp_path / "wrong.pt"
    checkpoint.write_bytes(b"wrong weights")
    with pytest.raises(ValueError, match="selected DiffSpot"):
        bundles.export_bundle("dino", checkpoint, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_bundle_round_trip_and_multiple_models_preserve_configuration(
    tmp_path, selected
):
    checkpoint, config, complete = selected
    archive = bundles.export_bundle(
        "dino", checkpoint, tmp_path / "dino", config, complete
    )
    sidecar = Path(str(archive) + ".sha256").read_bytes()
    assert b"\r" not in sidecar and sidecar.endswith(b"\n")
    out = tmp_path / "installed"
    target = bundles.install_bundle(archive, out)
    assert (out / "dino/config.json").read_bytes() == config.read_bytes()
    assert bundles.read_json(target)["models"]["siglip"]["checkpoint"] is None
    sam = bundles.export_bundle("sam2", checkpoint, tmp_path / "sam")
    bundles.install_bundle(sam, out)
    manifest = bundles.read_json(target)
    assert manifest["models"]["dino"]["checkpoint"] == "dino/checkpoint.pt"
    assert manifest["models"]["sam2"]["checkpoint"] == "sam2/checkpoint.pt"
    assert not bundles.inspect_manifest(target)["all_checkpoints_verified"]


def test_tampered_frozen_threshold_and_existing_files_are_preserved(tmp_path, selected):
    checkpoint, config, complete = selected
    bundles.export_bundle("dino", checkpoint, tmp_path / "bundle", config, complete)
    source = tmp_path / "bundle"
    manifest = bundles.read_json(source / "manifest.json")
    original = copy.deepcopy(manifest)
    manifest["models"]["dino"]["threshold"] = 0.1
    bundles.write_json(source / "manifest.json", manifest)
    with pytest.raises(ValueError, match="threshold differs"):
        bundles.install_bundle(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
    bundles.write_json(source / "manifest.json", original)
    destination = tmp_path / "out/dino/checkpoint.pt"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"preserve this different checkpoint")
    with pytest.raises(ValueError, match="Preserving conflicting"):
        bundles.install_bundle(source, tmp_path / "out")
    assert destination.read_bytes() == b"preserve this different checkpoint"


@pytest.mark.parametrize(
    "path", ["../outside.pt", "/absolute.pt", "..\\outside.pt", "C:/outside.pt"]
)
def test_bundle_paths_cannot_escape_destination(path):
    with pytest.raises(ValueError, match="Unsafe"):
        bundles.safe_relative(path)


def make_inputs(tmp_path):
    dataset = tmp_path / "dataset"
    dataset.mkdir()
    inputs, predictions = [], []
    for name, control in [
        ("nodiff-control", True),
        ("changed-one", False),
        ("changed-two", False),
        ("changed-three", False),
    ]:
        image = dataset / f"{name}.png"
        reference = dataset / "reference.png"
        Image.new("RGB", (512, 512), "white").save(reference)
        Image.new("RGB", (512, 512), "white" if control else "black").save(image)
        inputs.append(
            dict(
                sample_id=name,
                reference_path=reference.name,
                candidate_path=image.name,
                size_ref=[512, 512],
                size_cand=[512, 512],
            )
        )
        predictions.append(
            dict(sample_id=name, score=0.1 if control else 0.9, box=None, point=None)
        )
    (dataset / "inference.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in inputs)
    )
    bundles.write_json(dataset / "manifest.json", {"fixture": True})
    saved = tmp_path / "base.jsonl"
    saved.write_text("".join(json.dumps(r) + "\n" for r in predictions))
    return dataset, saved


def test_portable_fixtures_need_no_annotations_and_detect_changed_image(tmp_path):
    dataset, saved = make_inputs(tmp_path)
    path = fixtures.build(dataset, saved, "dino", tmp_path / "fixtures")
    rows, metadata = parity.read_fixtures(path, "dino")
    assert len(rows) == 4 and rows[0]["id"] == "nodiff-control"
    assert metadata["source_predictions_sha256"] == bundles.sha(saved)
    rows[0]["expected"].write_bytes(b"altered image")
    report = parity.check(bundles.REFERENCE, "dino", path)
    assert report["status"] == "failed" and report["passed"] == 0
    assert "Changed expected" in report["error"]


def test_missing_checkpoints_and_empty_fixtures_never_pass(tmp_path):
    empty = tmp_path / "empty.jsonl"
    empty.write_text("")
    report = parity.check(bundles.REFERENCE, "dino", empty)
    assert report["status"] == "failed" and "nonempty" in report["error"]
    dataset, saved = make_inputs(tmp_path)
    path = fixtures.build(dataset, saved, "dino", tmp_path / "fixtures")
    report = parity.check(bundles.REFERENCE, "dino", path)
    assert report["status"] == "failed" and report["not_run"] == 4
    assert report["attempted"] == 0


def test_parity_report_completes_all_fixtures_with_an_injected_test_adapter(
    tmp_path, monkeypatch
):
    from regression_lens.demo.service import Service

    def load(service, model):
        service.models[model] = lambda a, b: dict(
            score=0.1 if a.tobytes() == b.tobytes() else 0.9, box=None, point=None
        )
        return service.models[model]

    monkeypatch.setattr(Service, "load", load)
    dataset, saved = make_inputs(tmp_path)
    path = fixtures.build(dataset, saved, "dino", tmp_path / "fixtures")
    report = parity.check(bundles.REFERENCE, "dino", path)
    assert report["status"] == "passed" and report["passed"] == 4
    assert report["attempted"] == 4 and report["not_run"] == 0


def test_numerically_close_score_cannot_hide_changed_threshold_decision():
    profile = bundles.reference()["models"]["dino"]
    expected = dict(score=profile["threshold"], box=None, point=None)
    actual = dict(
        expected,
        score=profile["threshold"] - 1e-7,
        detected=False,
        source="live",
        model_id="dino",
        threshold=profile["threshold"],
        provenance=dict(checkpoint_sha256=profile["checkpoint_sha256"]),
    )
    assert parity.differences(actual, expected, "dino", 1e-5) == [
        "threshold decision differs"
    ]

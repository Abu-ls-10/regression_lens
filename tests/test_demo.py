import json
from pathlib import Path
import pytest
from PIL import Image
from regression_lens.demo.service import Service, normalize


def image(tmp_path, name, size=(512, 512), color="white"):
    path = tmp_path / name
    Image.new("RGB", size, color).save(path)
    return path


def test_capabilities_never_fake_readiness():
    service = Service()
    assert len(service.capabilities()["models"]) == 4
    assert all(not m["available"] for m in service.capabilities()["models"])


def test_pair_validation_and_ownership(tmp_path):
    s = Service()
    a = image(tmp_path, "a.png")
    b = image(tmp_path, "b.png", (600, 512))
    with pytest.raises(ValueError, match="matching"):
        s.prepare(a, b, "one")
    b = image(tmp_path, "b.png", (512, 600))
    pair = s.prepare(a, b, "one")
    assert pair["changed_pixel_fraction"] == 0
    with pytest.raises(ValueError, match="expired"):
        s.pair(pair["pair_id"], "two")
    s.pairs[pair["pair_id"]]["created"] = 0
    with pytest.raises(ValueError, match="expired"):
        s.pair(pair["pair_id"], "one")


def test_real_contract_keeps_missing_box_and_type(tmp_path):
    s = Service()
    a = image(tmp_path, "a.png")
    pair = s.prepare(a, a, "one")
    s.models["dino"] = lambda a, b: dict(score=0.1, box=None, point=None)
    result = s.predict(pair["pair_id"], "dino", "one")
    assert (
        result["source"] == "live" and result["box"] is None and not result["detected"]
    )
    assert result["provenance"]["parity_verified"] is False


def test_invalid_model_score_rejected(tmp_path):
    s = Service()
    a = image(tmp_path, "a.png")
    pair = s.prepare(a, a, "one")
    s.models["dino"] = lambda a, b: dict(score=float("nan"), box=None, point=None)
    with pytest.raises(ValueError, match="score"):
        s.predict(pair["pair_id"], "dino", "one")


def test_worker_needs_no_parent_session_snapshot(tmp_path):
    parent, worker = Service(), Service()
    worker.models["dino"] = lambda a, b: dict(score=0.1, box=None, point=None)
    for name in ["first.png", "second.png"]:
        a = image(tmp_path, name)
        pair = parent.prepare(a, a, "visitor")
        result = worker.predict_images(
            parent.pair(pair["pair_id"], "visitor")["images"], pair["pair_id"], "dino"
        )
        parent.remember(result, "visitor")
        assert parent.results[result["prediction_id"]]["owner"] == "visitor"
    assert not worker.pairs and not worker.results


def test_out_of_canvas_prediction_rejected(tmp_path):
    service = Service()
    a = image(tmp_path, "a.png")
    pair = service.prepare(a, a, "one")
    service.models["dino"] = lambda a, b: dict(score=0.9, box=None, point=[900, 0])
    with pytest.raises(ValueError, match="point"):
        service.predict(pair["pair_id"], "dino", "one")


def test_paid_verification_requires_code_before_network(tmp_path, monkeypatch):
    from regression_lens.demo.verification import verify_one

    monkeypatch.delenv("DEMO_ACCESS_CODE", raising=False)
    with pytest.raises(ValueError, match="disabled"):
        verify_one(Service(), "missing", "missing", "wrong", "visitor")


def test_extracted_fc_functions_match_notebook():
    import ast
    from regression_lens.demo.fc_recipe import RECIPE

    notebook = json.loads(
        Path("notebooks/fc_siam_diff/train_fc_siam_diff.ipynb").read_text()
    )
    functions = []
    for i in (9, 17, 19):
        functions += [
            ast.unparse(n)
            for n in ast.parse("".join(notebook["cells"][i]["source"])).body
            if isinstance(n, ast.FunctionDef)
            and n.name in {"to_tensor", "predict", "page_record", "box_of", "div"}
        ]
    assert RECIPE == "\n\n".join(functions)


def test_verification_is_cached_and_requires_a_persistent_provider_cap(
    tmp_path, monkeypatch
):
    import io
    from types import SimpleNamespace
    from regression_lens.demo import verification as v

    monkeypatch.setenv("DEMO_ACCESS_CODE", "test-code")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-only-not-a-real-key")
    ledger = tmp_path / "attempts.json"
    monkeypatch.setenv("DEMO_MAX_VERIFICATION_CALLS", "2")
    monkeypatch.setenv("DEMO_VERIFICATION_LEDGER", str(ledger))
    monkeypatch.setattr(v, "CACHE", {})
    monkeypatch.setattr(v, "REQUESTS", {})
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("test prompt")
    recipe = SimpleNamespace(
        PROMPT_FILE=prompt,
        OPENROUTER_MODEL="test-model",
        TEMPERATURE=0,
        MAX_TOKENS=64,
        PROVIDER="test-provider",
        messages=lambda *a: [],
        parse=lambda text: ("accept", text),
    )
    monkeypatch.setattr(v, "_recipe", lambda: recipe)
    service = Service()
    a = image(tmp_path, "a.png")
    pair = service.prepare(a, a, "visitor")
    service.models["dino"] = lambda a, b: dict(
        score=0.9, box=[0, 0, 10, 10], point=[5, 5]
    )
    prediction = service.predict(pair["pair_id"], "dino", "visitor")
    calls = []
    limit = [None]

    def respond(request, **kwargs):
        calls.append(request.full_url)
        if request.full_url.endswith("/key"):
            body = {"data": {"limit": limit[0], "limit_remaining": 1}}
        else:
            body = {
                "choices": [{"message": {"content": "A visible change."}}],
                "usage": {},
            }
        return io.BytesIO(json.dumps(body).encode())

    monkeypatch.setattr(v.urllib.request, "urlopen", respond)
    args = service, pair["pair_id"], prediction["prediction_id"], "test-code", "visitor"
    with pytest.raises(ValueError, match="capped"):
        v.verify_one(*args)
    assert len(calls) == 1  # No paid request without a provider-level cap.
    limit[0] = 1
    first = v.verify_one(*args)
    second = v.verify_one(*args)
    assert first["called"] and not first["cached"] and second["cached"]
    assert sum(url.endswith("/chat/completions") for url in calls) == 1
    assert json.loads(ledger.read_text())["attempts"] == 1


def test_paid_attempt_cap_persists(tmp_path, monkeypatch):
    from regression_lens.demo import verification as v

    monkeypatch.setenv("DEMO_MAX_VERIFICATION_CALLS", "2")
    ledger = tmp_path / "calls.json"
    monkeypatch.setenv("DEMO_VERIFICATION_LEDGER", str(ledger))
    v.reserve_attempt()
    v.reserve_attempt()
    # Disk state, not the process-local request/cache dictionaries, enforces cap.
    monkeypatch.setattr(v, "REQUESTS", {})
    monkeypatch.setattr(v, "CACHE", {})
    with pytest.raises(ValueError, match="limit has been reached"):
        v.reserve_attempt()
    assert json.loads(ledger.read_text())["attempts"] == 2
    ledger.write_text("invalid")
    with pytest.raises(ValueError, match="ledger is invalid"):
        v.reserve_attempt()

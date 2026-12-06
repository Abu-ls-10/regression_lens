import json
from pathlib import Path

from PIL import Image

from regression_lens.demo.private_space import PrivateSpaceService
from regression_lens.demo.service import Service


def test_owner_bridge_preserves_images_and_remote_result_without_exposing_auth(
    tmp_path,
):
    paths = []

    class Remote:
        def predict(self, *args, api_name):
            if api_name == "/capabilities":
                return dict(
                    runtime="zerogpu",
                    device="cuda",
                    verification_configured=True,
                    models=[],
                )
            if api_name == "/prepare_pair":
                paths.extend(map(Path, args))
                assert Image.open(paths[0]).getpixel((0, 0)) == (255, 255, 255)
                assert Image.open(paths[1]).size == (512, 600)
                return dict(pair_id="remote-pair")
            assert args == ("remote-pair", "dino")
            return dict(
                pair_id="remote-pair",
                prediction_id="remote-result",
                score=0.9,
                box=[1, 2, 3, 4],
                provenance={"runtime": "zerogpu"},
            )

    service = PrivateSpaceService(Remote(), lambda path: path)
    caps = service.capabilities()
    assert caps["runtime"] == "private-space" and not caps["verification_configured"]
    reference = tmp_path / "expected.png"
    candidate = tmp_path / "actual.png"
    Image.new("RGB", (512, 512), "white").save(reference)
    Image.new("RGB", (512, 600)).save(candidate)
    pair_id = service.prepare(reference, candidate, "visitor")["pair_id"]
    pair = service.pair(pair_id, "visitor")
    result = service.predict_images(
        pair["images"],
        pair_id,
        "dino",
    )
    assert result["pair_id"] == pair_id and result["score"] == 0.9
    assert result["provenance"]["runtime"] == "zerogpu"
    assert service.predict_images(pair["images"], pair_id, "dino") == result
    assert len(paths) == 2
    service.remember(result, "visitor")
    assert service.results["remote-result"]["owner"] == "visitor"
    assert not service.allow_verification
    assert all(not path.exists() for path in paths)


def test_fc_public_gate_remains_and_private_scope_is_explicit(tmp_path, monkeypatch):
    monkeypatch.delenv("FC_SIAM_PUBLIC_PERMISSION", raising=False)
    service = Service(runtime="zerogpu")
    assert (
        service.availability("fc_siam_diff")
        == "Public hosting permission is not confirmed"
    )
    checkpoint, config = tmp_path / "checkpoint.pt", tmp_path / "config.json"
    checkpoint.write_bytes(b"fixture")
    config.write_text("{}")
    service.profiles["fc_siam_diff"].update(
        hosting_scope="private-pilot", checkpoint=str(checkpoint), config=str(config)
    )
    assert service.availability("fc_siam_diff") is None


def test_bridge_verification_requires_launch_opt_in_even_when_keys_exist(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-private-test")
    monkeypatch.delenv("DEMO_ACCESS_CODE", raising=False)

    class Remote:
        def predict(self, **kw):
            return dict(verification_configured=True)

    default = PrivateSpaceService(Remote(), lambda p: p)
    enabled = PrivateSpaceService(Remote(), lambda p: p, allow_verification=True)
    assert not default.capabilities()["verification_configured"]
    cap = enabled.capabilities()
    assert cap["verification_configured"]
    assert "sk-or-private-test" not in str(cap) and "private-demo-code" not in str(cap)

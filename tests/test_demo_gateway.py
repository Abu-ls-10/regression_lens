from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image
import pytest

from regression_lens.demo import gateway
from regression_lens.demo.gateway import SharedLimits, SponsoredGateway


class Remote:
    def __init__(self, name="control"):
        self.name, self.calls = name, []

    def predict(self, *args, api_name):
        self.calls.append((api_name, args))
        if api_name == "/capabilities":
            return dict(
                runtime="zerogpu",
                verification_configured=True,
                verification_requires_code=True,
                models=[dict(id=m, available=True, name=m) for m in gateway.IDS],
            )
        if api_name == "/prepare_pair":
            assert all(Path(p).is_file() for p in args)
            return dict(pair_id="upstream-" + self.name)
        if api_name == "/verify_one":
            return dict(decision="accept", description="A border changed.", called=True)
        return dict(
            pair_id=args[0],
            prediction_id=f"{self.name}-{args[1]}",
            model_id=args[1],
            score=0.9,
            threshold=0.7,
            detected=True,
            box=[1, 2, 3, 4],
            point=[2, 3],
            source="live",
        )


def service(tmp_path, **kwargs):
    clients = []

    def connect():
        remote = Remote(str(len(clients)))
        clients.append(remote)
        return remote

    result = SponsoredGateway(
        Remote(),
        connect,
        lambda p: p,
        lambda: dict(base=2400, remaining=2400, paid=0),
        SharedLimits(tmp_path / "usage.json", persistent=False, **kwargs),
    )
    return result, clients


def pair(value, tmp_path, owner="visitor"):
    path = tmp_path / "image.png"
    Image.new("RGB", (512, 512), "white").save(path)
    return value.prepare(path, path, owner)["pair_id"]


def test_separate_visitors_reuse_own_uploads_and_cached_results(tmp_path):
    value, clients = service(tmp_path)
    a = pair(value, tmp_path, "alice")
    b = pair(value, tmp_path, "bob")
    first = value.predict(a, "dino", "alice")
    assert first["pair_id"] == a and first["score"] == 0.9
    assert value.predict(a, "dino", "alice") == first
    value.predict(a, "sam2", "alice")
    value.predict(b, "dino", "bob")
    assert len(clients) == 2
    assert sum(endpoint == "/prepare_pair" for endpoint, _ in clients[0].calls) == 1
    assert value.limits.status()["remaining_calls"] == 97
    with pytest.raises(ValueError, match="expired"):
        value.predict(a, "dino", "bob")
    result = value.verify_remote(a, first["prediction_id"], "code", "alice")
    assert result["decision"] == "accept"
    assert clients[0].calls[-1] == (
        "/verify_one",
        ("upstream-0", first["prediction_id"], "code"),
    )
    with pytest.raises(ValueError):
        value.verify_remote(b, first["prediction_id"], "code", "bob")


@pytest.mark.parametrize("remaining,paid", [(239, 0), (2400, 1)])
def test_low_or_paid_quota_never_submits_model_work(tmp_path, remaining, paid):
    value, clients = service(tmp_path)
    value.quota = lambda: dict(base=2400, remaining=remaining, paid=paid)
    caps = value.capabilities()
    assert caps["gpu_sponsored"] and not caps["gpu_access"]["available"]
    with pytest.raises(ValueError, match="quota"):
        value.predict(pair(value, tmp_path), "dino", "visitor")
    assert clients == []
    assert value.limits.status()["remaining_calls"] == 100


def test_limits_persist_and_failures_count_without_leaking_errors(tmp_path):
    value, clients = service(tmp_path, daily=2, session=1)
    sid = pair(value, tmp_path)
    remote = value._client("visitor")

    def broken(*args, **kwargs):
        raise RuntimeError("Authorization: Bearer hf_secretNotForVisitors")

    remote.predict = broken
    with pytest.raises(ValueError, match="reserved attempt was counted") as error:
        value.predict(sid, "dino", "visitor")
    assert "hf_secret" not in str(error.value)
    restarted = SharedLimits(
        tmp_path / "usage.json", daily=2, session=1, persistent=False
    )
    with pytest.raises(ValueError, match="session allowance"):
        restarted.reserve("visitor")
    restarted.reserve("other")
    with pytest.raises(ValueError, match="daily allowance"):
        restarted.reserve("third")


def test_rate_limit_midnight_and_corrupt_ledger(tmp_path, monkeypatch):
    now = [1767225590.0]  # Seconds before midnight UTC.
    monkeypatch.setattr(gateway.time, "time", lambda: now[0])
    limit = SharedLimits(tmp_path / "usage.json", minute=1, persistent=False)
    limit.reserve("visitor")
    now[0] += 20
    with pytest.raises(ValueError, match="rate limit"):
        limit.reserve("another")
    now[0] += 60
    limit.reserve("visitor")
    assert limit.status()["remaining_calls"] == 99
    (tmp_path / "usage.json").write_text("not-json")
    with pytest.raises(ValueError, match="invalid"):
        limit.reserve("visitor")


def test_missing_mount_and_quota_fetch_fail_closed(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="mounted"):
        SharedLimits(tmp_path / "usage.json")

    def unavailable(*args, **kwargs):
        raise OSError("secret-header")

    monkeypatch.setattr(gateway.urllib.request, "urlopen", unavailable)
    with pytest.raises(ValueError, match="could not be checked") as error:
        gateway.owner_quota("hf_doNotExpose")
    assert "secret" not in str(error.value)


def test_owner_client_does_not_inherit_a_visitors_zero_gpu_identity(monkeypatch):
    class Client:
        def __init__(self, space, token, verbose):
            self.space, self.token = space, token

        def add_zero_gpu_headers(self, headers):
            raise AssertionError("Visitor identity forwarding must not be used")

    monkeypatch.setitem(sys.modules, "gradio_client", SimpleNamespace(Client=Client))
    client = gateway.connect_owner_client("owner/model", "hf_ownerOnly")
    headers = {"x-hf-authorization": "Bearer hf_ownerOnly", "X-IP-Token": "visitor"}
    assert client.add_zero_gpu_headers(headers) == {
        "x-hf-authorization": "Bearer hf_ownerOnly"
    }
    assert headers["X-IP-Token"] == "visitor"


def test_gateway_package_excludes_model_code_secrets_and_local_artifacts(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from package_demo_gateway import package

    out = package(tmp_path / "package")
    assert (out / "src/regression_lens/demo/gateway.py").is_file()
    assert not list(out.rglob("*.env")) and not list(out.rglob("*.pt"))
    assert not (out / "src/regression_lens/models").exists()
    assert (
        "regression_lens.data"
        not in (out / "src/regression_lens/__init__.py").read_text()
    )

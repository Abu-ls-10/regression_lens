"""CPU gateway for bounded, owner-authenticated calls to the GPU Space."""

import copy
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import urllib.request

from .service import IDS, Service
from .verification import ledger_lock

# Matches the existing upstream @spaces.GPU(duration=60) allocation.
GPU_REQUEST_SECONDS = 60


def connect_owner_client(space, token):
    from gradio_client import Client

    class OwnerClient(Client):
        def add_zero_gpu_headers(self, headers):
            # Nested Gradio clients normally inherit the visitor's x-ip-token.
            # This gateway explicitly sponsors calls using its own HF identity.
            return {k: v for k, v in headers.items() if k.lower() != "x-ip-token"}

    return OwnerClient(space, token=token, verbose=False)


def owner_quota(token):
    """Non-billable metadata request; never return provider errors or headers."""
    request = urllib.request.Request(
        "https://huggingface.co/api/spaces/zero-gpu/quota",
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            value = json.load(response)
        base, remaining = value["base"], value["current"]
        paid = value.get("overquotaUsed", 0)
        if (
            any(
                isinstance(n, bool)
                or not isinstance(n, (int, float))
                or not math.isfinite(n)
                or n < 0
                for n in (base, remaining, paid)
            )
            or remaining > base
        ):
            raise ValueError()
        return dict(base=base, remaining=remaining, paid=paid)
    except Exception:
        raise ValueError(
            "Shared GPU quota could not be checked; try again later."
        ) from None


class SharedLimits:
    """One writable mounted ledger, one gateway replica, reserve before calls."""

    def __init__(self, path, *, daily=100, session=8, minute=4, persistent=True):
        self.path = Path(path)
        self.daily, self.session, self.minute = daily, session, minute
        if any(
            isinstance(n, bool) or not isinstance(n, int) or n < 1
            for n in (daily, session, minute)
        ):
            raise ValueError("Shared GPU limits must be positive whole numbers")
        if persistent:
            try:
                mounted = self.path.parent.is_mount()
            except (NotImplementedError, OSError):
                mounted = False
            if not mounted:
                raise ValueError("The shared GPU ledger requires a mounted volume")

    def _read(self, now):
        day = datetime.fromtimestamp(now, timezone.utc).date().isoformat()
        try:
            value = json.loads(self.path.read_text()) if self.path.exists() else None
            if value is not None:
                if (
                    not isinstance(value, dict)
                    or not isinstance(value["day"], str)
                    or isinstance(value["attempts"], bool)
                    or not isinstance(value["attempts"], int)
                    or value["attempts"] < 0
                    or not isinstance(value["owners"], dict)
                    or not isinstance(value["recent"], list)
                ):
                    raise ValueError()
                datetime.strptime(value["day"], "%Y-%m-%d")
                if value["day"] > day:
                    raise ValueError()
                if any(
                    not isinstance(k, str)
                    or not re.fullmatch(r"[a-f0-9]{64}", k)
                    or isinstance(v, bool)
                    or not isinstance(v, int)
                    or v < 1
                    for k, v in value["owners"].items()
                ):
                    raise ValueError()
                if sum(value["owners"].values()) != value["attempts"]:
                    raise ValueError()
                if any(
                    isinstance(t, bool)
                    or not isinstance(t, (int, float))
                    or not math.isfinite(t)
                    or t > now + 5
                    or t < 0
                    for t in value["recent"]
                ):
                    raise ValueError()
            recent = [t for t in (value or {}).get("recent", []) if now - t < 60]
            if value is None or value["day"] != day:
                value = dict(day=day, attempts=0, owners={}, recent=recent)
            value["recent"] = recent
            return value
        except (ValueError, TypeError, KeyError, OSError):
            raise ValueError(
                "Shared GPU usage ledger is invalid; access is paused."
            ) from None

    def status(self):
        with ledger_lock(self.path):
            value = self._read(time.time())
        return dict(
            remaining_calls=max(0, self.daily - value["attempts"]),
            daily_calls=self.daily,
            session_calls=self.session,
            calls_per_minute=self.minute,
        )

    def reserve(self, owner):
        if not isinstance(owner, str) or not owner or len(owner) > 128:
            raise ValueError("A browser session is required for shared GPU access")
        key = hashlib.sha256(owner.encode()).hexdigest()
        now = time.time()
        with ledger_lock(self.path):
            value = self._read(now)
            if value["attempts"] >= self.daily:
                raise ValueError(
                    "Shared GPU daily allowance reached; explore the recorded benchmarks."
                )
            if value["owners"].get(key, 0) >= self.session:
                raise ValueError(
                    "Shared GPU session allowance reached; explore the recorded benchmarks."
                )
            if len(value["recent"]) >= self.minute:
                raise ValueError(
                    "Shared GPU rate limit reached; wait a minute before retrying."
                )
            value["attempts"] += 1
            value["owners"][key] = value["owners"].get(key, 0) + 1
            value["recent"].append(now)
            pending = self.path.with_suffix(".pending")
            pending.write_text(json.dumps(value) + "\n", encoding="utf-8")
            pending.replace(self.path)


class SponsoredGateway(Service):
    def __init__(
        self,
        control,
        client_factory,
        upload_file,
        quota,
        limits,
        *,
        reserve_seconds=180,
        verification_code="",
    ):
        super().__init__(runtime="sponsored-gateway", device="cuda", public=True)
        self.control, self.client_factory = control, client_factory
        self.upload_file, self.quota, self.limits = upload_file, quota, limits
        self.reserve_seconds = reserve_seconds
        if (
            isinstance(reserve_seconds, bool)
            or not isinstance(reserve_seconds, int)
            or reserve_seconds < GPU_REQUEST_SECONDS
        ):
            raise ValueError("Keep at least one GPU allocation in reserve")
        self.verification_code = verification_code
        self.allow_verification = True
        self.sessions = {}
        self.inference_lock = threading.Lock()

    def _quota_check(self):
        value = self.quota()
        if (
            value["paid"] > 0
            or value["remaining"] < GPU_REQUEST_SECONDS + self.reserve_seconds
        ):
            raise ValueError(
                "Shared GPU quota is low or exhausted; try after it resets or explore recorded benchmarks."
            )

    def capabilities(self):
        try:
            upstream = self.control.predict(api_name="/capabilities")
            if upstream.get("runtime") != "zerogpu" or upstream.get("gpu_sponsored"):
                raise ValueError()
        except Exception:
            upstream = dict(
                models=[
                    dict(
                        id=m,
                        name=self.profiles[m]["name"],
                        available=False,
                        reason="Model service is starting or unavailable",
                    )
                    for m in IDS
                ]
            )
        access = self.limits.status()
        access.update(available=access["remaining_calls"] > 0, reason=None)
        try:
            self._quota_check()
            if not access["available"]:
                access["reason"] = "Shared GPU daily allowance reached"
        except ValueError as error:
            access.update(available=False, reason=str(error))
        return dict(
            api_version=1,
            public_demo=True,
            runtime=self.runtime,
            device=self.device,
            gpu_sponsored=True,
            gpu_access=access,
            capture_available=False,
            verification_configured=bool(upstream.get("verification_configured")),
            verification_requires_code=bool(
                upstream.get("verification_requires_code", True)
                and not self.verification_code
            ),
            models=[
                {
                    k: row.get(k)
                    for k in ("id", "name", "available", "reason", "threshold")
                }
                for row in upstream["models"]
                if row.get("id") in IDS
            ],
        )

    def _client(self, owner):
        self.cleanup()
        # The Gradio app serializes inference; each public session gets a distinct
        # upstream session so image ownership and Kimi session limits are retained.
        with self.lock:
            if owner not in self.sessions:
                if len(self.sessions) >= 32:
                    raise ValueError("Shared GPU gateway is busy; try again later.")
                try:
                    client = self.client_factory()
                except Exception:
                    raise ValueError(
                        "Model service is unavailable; try again later."
                    ) from None
                self.sessions[owner] = dict(client=client, created=time.time())
            self.sessions[owner]["created"] = time.time()
            return self.sessions[owner]["client"]

    def predict_images(self, images, pair_id, model_id):
        if model_id not in IDS:
            raise ValueError("Unknown model")
        with self.inference_lock:
            pair = self.pairs.get(pair_id)
            if not pair:
                raise ValueError("Image session expired; upload the pair again")
            saved = pair.setdefault("predictions", {})
            if model_id in saved:
                return copy.deepcopy(saved[model_id])
            self._quota_check()
            self.limits.reserve(pair["owner"])
            remote = self._client(pair["owner"])
            try:
                if "remote_pair_id" not in pair:
                    with tempfile.TemporaryDirectory(
                        prefix="regression-lens-gateway-"
                    ) as folder:
                        paths = [
                            Path(folder) / name
                            for name in ("expected.png", "actual.png")
                        ]
                        for image, path in zip(images, paths):
                            image.save(path, format="PNG")
                        uploaded = remote.predict(
                            *(self.upload_file(str(p)) for p in paths),
                            api_name="/prepare_pair",
                        )
                    pair["remote_pair_id"] = uploaded["pair_id"]
                original = remote.predict(
                    pair["remote_pair_id"], model_id, api_name="/predict_one"
                )
            except Exception as error:
                if "quota" in str(error).lower():
                    raise ValueError(
                        "Shared GPU quota is exhausted; try after it resets."
                    ) from None
                raise ValueError(
                    "Model service could not complete the request; the reserved attempt was counted."
                ) from None
            if (
                original.get("model_id") != model_id
                or original.get("pair_id") != pair["remote_pair_id"]
            ):
                raise ValueError("Model service returned an incompatible prediction")
            result = {
                k: copy.deepcopy(original[k])
                for k in (
                    "api_version",
                    "prediction_id",
                    "model_id",
                    "source",
                    "status",
                    "score",
                    "threshold",
                    "detected",
                    "box",
                    "point",
                    "op_pred",
                    "image_sizes",
                    "elapsed_seconds",
                    "provenance",
                )
                if k in original
            }
            result["pair_id"] = pair_id
            saved[model_id] = result
            return copy.deepcopy(result)

    def verify_remote(self, pair_id, prediction_id, code, owner):
        pair = self.pair(pair_id, owner)
        stored = self.results.get(prediction_id)
        if (
            not stored
            or stored["owner"] != owner
            or stored["result"]["pair_id"] != pair_id
        ):
            raise ValueError("Prediction is unavailable in this image session")
        if "remote_pair_id" not in pair:
            raise ValueError("Run a model before requesting an explanation")
        try:
            return self._client(owner).predict(
                pair["remote_pair_id"],
                prediction_id,
                self.verification_code or code,
                api_name="/verify_one",
            )
        except Exception as error:
            # Never echo an upstream exception: it could contain request headers.
            if any(
                word in str(error).lower() for word in ("allowance", "limit", "budget")
            ):
                raise ValueError(
                    "Kimi's shared usage limit has been reached; detector results are preserved."
                ) from None
            raise ValueError(
                "Kimi verification is unavailable; check the access code or retry later. Detector results are preserved."
            ) from None

    def cleanup(self):
        super().cleanup()
        with self.lock:
            if hasattr(self, "sessions"):
                for owner in [
                    k
                    for k, v in self.sessions.items()
                    if time.time() - v["created"] > 3600
                ]:
                    client = self.sessions.pop(owner)["client"]
                    if hasattr(client, "close"):
                        try:
                            client.close()
                        except Exception:
                            pass


def main():
    from gradio_client import handle_file
    from .app import build

    token = os.getenv("SPONSORED_HF_TOKEN", "").strip()
    upstream = os.getenv("SPONSORED_GPU_SPACE", "Abu-ls-10/RegressionLens")
    if not token.startswith("hf_"):
        raise ValueError("Set SPONSORED_HF_TOKEN as a gateway Space secret")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", upstream) or upstream == os.getenv(
        "SPACE_ID"
    ):
        raise ValueError("Set a separate upstream GPU Space")
    if os.getenv("SPONSORED_GPU_ENABLED") != "1":
        raise ValueError("Sponsored GPU access is disabled")
    limits = SharedLimits(
        os.getenv("SPONSORED_GPU_LEDGER", "/usage/gpu-usage.json"),
        daily=int(os.getenv("SPONSORED_GPU_DAILY_CALLS", "100")),
        session=int(os.getenv("SPONSORED_GPU_SESSION_CALLS", "8")),
        minute=int(os.getenv("SPONSORED_GPU_CALLS_PER_MINUTE", "4")),
    )

    def connect():
        try:
            return connect_owner_client(upstream, token)
        except Exception:
            raise ValueError(
                "Cannot connect to the upstream GPU Space; check the server secret and Space availability."
            ) from None

    service = SponsoredGateway(
        connect(),
        connect,
        handle_file,
        lambda: owner_quota(token),
        limits,
        reserve_seconds=int(os.getenv("SPONSORED_GPU_RESERVE_SECONDS", "180")),
        verification_code=os.getenv("SPONSORED_KIMI_ACCESS_CODE", ""),
    )
    demo = build(service)
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.getenv("PORT", "7860")),
        max_file_size="10mb",
        blocked_paths=[str(Path("/usage")), str(service.manifest_path.parent)],
        show_error=False,
    )


if __name__ == "__main__":
    main()

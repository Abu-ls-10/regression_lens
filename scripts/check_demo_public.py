"""Check hosted Gradio capabilities and optional live inference."""

import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlsplit

from prepare_demo_models import reference

PUBLIC_MODELS = ("dino", "siglip", "sam2")


def check(
    url,
    expected=None,
    actual=None,
    *,
    fc_siam=False,
    private_access=False,
    sponsored_kimi=False,
):
    from gradio_client import Client, handle_file

    address = urlsplit(url)
    loopback = address.hostname in ("127.0.0.1", "localhost")
    if (
        not address.hostname
        or address.username is not None
        or address.password is not None
        or address.query
        or address.fragment
        or (address.scheme != "https" and not (loopback and address.scheme == "http"))
    ):
        raise ValueError("Supply an HTTPS Space URL or a local test endpoint")
    if (expected is None) != (actual is None):
        raise ValueError("Provide both screenshots to verify inference")
    client = Client(
        url,
        token=None if private_access else False,
        verbose=False,
        analytics_enabled=False,
    )
    cap = client.predict(api_name="/capabilities")
    available = {model["id"] for model in cap["models"] if model["available"]}
    models = ("dino", "fc_siam_diff", "siglip", "sam2") if fc_siam else PUBLIC_MODELS
    if (
        not cap.get("public_demo")
        or available != set(models)
        or cap["capture_available"]
        or cap["verification_configured"] != sponsored_kimi
        or (sponsored_kimi and not cap["verification_requires_code"])
    ):
        raise ValueError("Endpoint capabilities do not match the expected launch")
    if not loopback and (cap["runtime"] != "zerogpu" or cap["device"] != "cuda"):
        raise ValueError("The hosted launch requires a running ZeroGPU detector")
    report = {
        "runtime": cap["runtime"],
        "device": cap["device"],
        "models": sorted(available),
        "predictions": [],
    }
    if expected is not None:
        pair = client.predict(
            handle_file(str(expected)),
            handle_file(str(actual)),
            api_name="/prepare_pair",
        )
        frozen = reference()["models"]
        for model in models:
            started = time.monotonic()
            result = client.predict(pair["pair_id"], model, api_name="/predict_one")
            if (
                result["source"] != "live"
                or result["model_id"] != model
                or result["threshold"] != frozen[model]["threshold"]
                or result["provenance"]["checkpoint_sha256"]
                != frozen[model]["checkpoint_sha256"]
            ):
                raise ValueError(f"Unexpected live prediction identity for {model}")
            report["predictions"].append(
                {
                    "model": model,
                    "score": result["score"],
                    "proposed_box": result["box"] is not None,
                    "elapsed_seconds": round(time.monotonic() - started, 2),
                }
            )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--expected", type=Path)
    parser.add_argument("--actual", type=Path)
    parser.add_argument(
        "--fc-siam", action="store_true", help="Expect FC-Siam as a live model"
    )
    parser.add_argument(
        "--private-access",
        action="store_true",
        help="Use local Hub login to test with the caller's ZeroGPU quota",
    )
    parser.add_argument(
        "--sponsored-kimi",
        action="store_true",
        help="Expect invitation-based Kimi to be available without calling it",
    )
    args = parser.parse_args()
    print(
        json.dumps(
            check(
                args.url,
                args.expected,
                args.actual,
                fc_siam=args.fc_siam,
                private_access=args.private_access,
                sponsored_kimi=args.sponsored_kimi,
            ),
            indent=2,
        )
    )

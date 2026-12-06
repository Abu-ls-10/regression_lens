"""Opt-in verification with provider-persistent key budget checks."""

import hashlib
import hmac
import importlib.util
import json
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from .service import ROOT

LOCK = threading.Lock()
CACHE = {}
REQUESTS = {}


def reserve_attempt():
    """Optional persistent test cap; reserve before POST, including failed calls."""
    configured = os.getenv("DEMO_MAX_VERIFICATION_CALLS")
    if configured is None:
        return
    maximum = int(configured)
    ledger_name = os.getenv("DEMO_VERIFICATION_LEDGER")
    if maximum < 1 or not ledger_name:
        raise ValueError(
            "A positive verification limit and persistent ledger are required"
        )
    path = Path(ledger_name)
    try:
        value = json.loads(path.read_text()) if path.exists() else {"attempts": 0}
        count = value["attempts"]
        if not isinstance(count, int) or count < 0:
            raise ValueError()
    except (ValueError, KeyError):
        raise ValueError("Verification ledger is invalid; inspect it before continuing")
    if count >= maximum:
        raise ValueError("The verification test call limit has been reached")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".pending")
    temporary.write_text(json.dumps({"attempts": count + 1}) + "\n", encoding="utf-8")
    temporary.replace(path)


def _recipe():
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location(
        "demo_kimi_recipe", ROOT / "scripts/diffspot_kimi.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_one(service, pair_id, prediction_id, code, owner):
    secret = os.environ.get("DEMO_ACCESS_CODE", "")
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not secret or not key or not hmac.compare_digest(secret, str(code)):
        raise ValueError(
            "Paid verification is disabled or the demo access code is invalid"
        )
    pair = service.pair(pair_id, owner)
    saved = service.results.get(prediction_id)
    if not saved or saved["owner"] != owner or saved["result"]["pair_id"] != pair_id:
        raise ValueError("Prediction expired; run the detector again")
    box = saved["result"].get("box")
    if box is None:
        return dict(
            called=False,
            decision="reject",
            description="No detector proposal; Kimi was not called.",
        )
    recipe = _recipe()
    prompt = recipe.PROMPT_FILE.read_text(encoding="utf-8")
    body = dict(
        model=recipe.OPENROUTER_MODEL,
        messages=recipe.messages(prompt, *pair["images"], box),
        temperature=recipe.TEMPERATURE,
        max_tokens=recipe.MAX_TOKENS,
        reasoning={"enabled": False},
        usage={"include": True},
        provider={"order": [recipe.PROVIDER], "allow_fallbacks": False},
    )
    signature = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    with LOCK:
        if signature in CACHE and time.time() - CACHE[signature][0] < 3600:
            return dict(CACHE[signature][1], cached=True)
        calls = [t for t in REQUESTS.get(owner, []) if time.time() - t < 60]
        if len(calls) >= 3:
            raise ValueError("Verification rate limit reached; wait a minute")
        # The provider's cumulative key limit survives application restarts.
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/key",
            headers={"Authorization": f"Bearer {key}"},
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            metadata = json.load(response)["data"]
        if (
            metadata.get("limit") is None
            or metadata.get("limit_reset") is not None
            or metadata["limit"] > float(os.getenv("DEMO_MAX_KEY_LIMIT_USD", "5"))
            or not metadata.get("limit_remaining", 0) > 0
        ):
            raise ValueError(
                "A dedicated capped OpenRouter key with remaining credit is required"
            )
        calls.append(time.time())
        REQUESTS[owner] = calls
        reserve_attempt()
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            json.dumps(body).encode(),
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            reply = json.load(response)
        usage = reply.get("usage", {})
        if (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0):
            raise ValueError(
                "Provider returned reasoning tokens despite thinking being disabled"
            )
        decision, description = recipe.parse(
            reply["choices"][0]["message"].get("content") or ""
        )
        result = dict(
            called=True,
            cached=False,
            decision=decision,
            description=description,
            usage=usage,
            provider=reply.get("provider"),
        )
        CACHE[signature] = (time.time(), result)
        for k in [k for k, v in CACHE.items() if time.time() - v[0] >= 3600]:
            del CACHE[k]
        return result

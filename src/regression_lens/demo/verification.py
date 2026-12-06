"""Opt-in verification with provider-persistent key budget checks."""

import hashlib
import hmac
import importlib.util
import json
import math
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from contextlib import contextmanager
from .service import ROOT

LOCK = threading.Lock()
CACHE = {}


def key_budget(key):
    """Read non-billable provider metadata; reject unsuitable cumulative limits."""
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/key",
        headers={"Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        metadata = json.load(response)["data"]
    limit = metadata.get("limit")
    maximum = float(os.getenv("DEMO_MAX_KEY_LIMIT_USD", "0.10"))
    if limit is None:
        raise ValueError(
            "A dedicated capped OpenRouter key is required; this key has no spending limit"
        )
    if (
        not math.isfinite(maximum)
        or maximum <= 0
        or not math.isfinite(limit)
        or limit < 0
    ):
        raise ValueError(
            "A dedicated capped OpenRouter key with a valid budget is required"
        )
    if metadata.get("limit_reset") is not None:
        raise ValueError(
            "The dedicated capped OpenRouter key must have no reset schedule"
        )
    if limit > maximum:
        raise ValueError(
            f"The capped key limit is US${limit:g}; this service permits at most US${maximum:g}"
        )
    if not metadata.get("limit_remaining", 0) > 0:
        raise ValueError(
            "The dedicated capped OpenRouter key has no remaining allowance"
        )
    return metadata


def configure_local_verification(require_code=True):
    """Interactive owner setup; never store the provider key or make a completion."""
    import getpass
    import secrets

    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key:
        key = getpass.getpass(
            "OpenRouter key (hidden; a cumulative spending cap is required): "
        ).strip()
    if not key.startswith("sk-or-"):
        raise ValueError(
            "Use an OpenRouter key beginning with sk-or-; the key was not saved"
        )
    os.environ.setdefault("DEMO_MAX_KEY_LIMIT_USD", "0.10")
    metadata = key_budget(key)
    folder = ROOT / "outputs/demo"
    folder.mkdir(parents=True, exist_ok=True)
    code_path = folder / "local-kimi-access-code.txt"
    os.environ.setdefault("DEMO_MAX_VERIFICATION_CALLS", "2")
    os.environ.setdefault(
        "DEMO_VERIFICATION_LEDGER", str(folder / "local-kimi-attempts.json")
    )
    os.environ["OPENROUTER_API_KEY"] = key
    if not require_code:
        return None, metadata
    code = os.getenv("DEMO_ACCESS_CODE") or (
        code_path.read_text(encoding="utf-8").strip()
        if code_path.exists()
        else secrets.token_urlsafe(24)
    )
    code_path.write_text(code, encoding="utf-8")
    if os.name != "nt":
        code_path.chmod(0o600)
    os.environ["OPENROUTER_API_KEY"] = key
    os.environ["DEMO_ACCESS_CODE"] = code
    os.environ.setdefault("DEMO_MAX_VERIFICATION_CALLS", "2")
    os.environ.setdefault(
        "DEMO_VERIFICATION_LEDGER", str(folder / "local-kimi-attempts.json")
    )
    return code_path, metadata


@contextmanager
def ledger_lock(path):
    """OS-backed lock; a crashed worker cannot leave a permanent lock behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(path.name + ".lock").open("a+b") as handle:
        handle.seek(0, 2)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        deadline = time.monotonic() + 3
        while True:
            try:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise ValueError(
                        "Verification usage ledger is busy; no paid call was sent"
                    )
                time.sleep(0.05)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def reserve_attempt(owner="unknown"):
    path = Path(
        os.getenv(
            "DEMO_VERIFICATION_LEDGER", str(ROOT / "outputs/demo/kimi-attempts.json")
        )
    )
    if os.getenv("DEMO_ENABLE_SPONSORED_KIMI") == "1" and not path.parent.is_mount():
        raise ValueError("The sponsored verification ledger must be on a mounted volume")
    with ledger_lock(path):
        _reserve_attempt(path, owner)


def _reserve_attempt(path, owner):
    """Optional persistent test cap; reserve before POST, including failed calls."""
    configured = os.getenv("DEMO_MAX_VERIFICATION_CALLS", "2")
    maximum = int(configured)
    if maximum < 1:
        raise ValueError(
            "A positive verification limit and persistent ledger are required"
        )
    try:
        value = json.loads(path.read_text()) if path.exists() else {"attempts": 0}
        count = value["attempts"]
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError()
    except (ValueError, KeyError):
        raise ValueError("Verification ledger is invalid; inspect it before continuing")
    if count >= maximum:
        raise ValueError("The verification test call limit has been reached")
    owner_key = hashlib.sha256(str(owner).encode()).hexdigest()
    owners = value.get("owners", {})
    recent = value.get("recent_attempts", [])
    session_limit = int(os.getenv("DEMO_MAX_CALLS_PER_SESSION", "2"))
    minute_limit = int(os.getenv("DEMO_MAX_CALLS_PER_MINUTE", "3"))
    if (
        not isinstance(owners, dict)
        or not isinstance(recent, list)
        or min(session_limit, minute_limit) < 1
    ):
        raise ValueError("Verification usage ledger or limits are invalid")
    try:
        if any(not isinstance(t, (int, float)) or not math.isfinite(t) for t in recent):
            raise ValueError()
        recent = [t for t in recent if time.time() - float(t) < 60]
        owner_count = owners.get(owner_key, 0)
        if (
            isinstance(owner_count, bool)
            or not isinstance(owner_count, int)
            or owner_count < 0
        ):
            raise ValueError()
    except (TypeError, ValueError):
        raise ValueError("Verification usage ledger is invalid") from None
    if owner_count >= session_limit:
        raise ValueError("Verification session allowance has been reached")
    if len(recent) >= minute_limit:
        raise ValueError("Global verification rate limit reached; wait a minute")
    owners[owner_key] = owner_count + 1
    recent.append(time.time())
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".pending")
    temporary.write_text(
        json.dumps({"attempts": count + 1, "owners": owners, "recent_attempts": recent})
        + "\n",
        encoding="utf-8",
    )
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
    entered = str(code)
    if getattr(service, "public", False):
        secret = secret.strip().replace("-", "").upper()
        entered = entered.strip().replace("-", "").upper()
    key = os.environ.get("OPENROUTER_API_KEY", "")
    requires_code = getattr(service, "require_access_code", True)
    if not key or (
        requires_code
        and (not secret or not hmac.compare_digest(secret.encode(), entered.encode()))
    ):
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
        # The provider's cumulative key limit survives application restarts.
        key_budget(key)
        reserve_attempt(owner)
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

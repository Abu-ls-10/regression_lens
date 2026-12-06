import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from regression_lens.demo import verification as v


def test_concurrent_processes_cannot_exceed_the_global_allowance(tmp_path):
    ledger = tmp_path / "usage.json"
    env = dict(os.environ)
    env.pop("OPENROUTER_API_KEY", None)
    env.update(
        DEMO_VERIFICATION_LEDGER=str(ledger),
        DEMO_MAX_VERIFICATION_CALLS="2",
        DEMO_MAX_CALLS_PER_SESSION="2",
        DEMO_MAX_CALLS_PER_MINUTE="3",
    )
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    code = "from regression_lens.demo.verification import reserve_attempt; import os,sys\ntry: reserve_attempt(str(os.getpid()))\nexcept ValueError: sys.exit(42)"
    workers = [
        subprocess.Popen(
            [sys.executable, "-c", code],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        for _ in range(4)
    ]
    codes = []
    for worker in workers:
        _, error = worker.communicate(timeout=20)
        assert worker.returncode in (0, 42), error.decode()
        codes.append(worker.returncode)
    assert codes.count(0) == 2
    assert json.loads(ledger.read_text())["attempts"] == 2


@pytest.mark.parametrize(
    "session_limit,minute_limit,second_owner,message",
    [
        (1, 10, "first", "session allowance"),
        (10, 1, "second", "Global verification rate"),
    ],
)
def test_ledger_enforces_session_and_global_rate_limits(
    tmp_path, monkeypatch, session_limit, minute_limit, second_owner, message
):
    monkeypatch.setenv("DEMO_VERIFICATION_LEDGER", str(tmp_path / "usage.json"))
    monkeypatch.setenv("DEMO_MAX_VERIFICATION_CALLS", "10")
    monkeypatch.setenv("DEMO_MAX_CALLS_PER_SESSION", str(session_limit))
    monkeypatch.setenv("DEMO_MAX_CALLS_PER_MINUTE", str(minute_limit))
    v.reserve_attempt("first")
    with pytest.raises(ValueError, match=message):
        v.reserve_attempt(second_owner)
    assert json.loads((tmp_path / "usage.json").read_text())["attempts"] == 1


def test_four_models_fit_in_one_minute(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_VERIFICATION_LEDGER", str(tmp_path / "usage.json"))
    monkeypatch.setenv("DEMO_MAX_VERIFICATION_CALLS", "20")
    monkeypatch.setenv("DEMO_MAX_CALLS_PER_SESSION", "4")
    monkeypatch.setenv("DEMO_MAX_CALLS_PER_MINUTE", "4")
    for _ in range(4):
        v.reserve_attempt("owner")
    with pytest.raises(ValueError, match="Global verification rate"):
        v.reserve_attempt("another session")

"""FRC-047: zero subprocess exit cannot substitute for a missing checkpoint."""
from types import SimpleNamespace

import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-047", raises=AssertionError)
def test_tuner_requires_checkpoint(production_sandbox, monkeypatch):
    from agent.modes import pipeline_mode

    monkeypatch.setattr(pipeline_mode.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0))
    try:
        result = pipeline_mode._tuner_run_multi()
    except (RuntimeError, FileNotFoundError):
        return
    assert result.get("status") != "ok", result

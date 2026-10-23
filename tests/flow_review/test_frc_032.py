"""FRC-032: engine.run must pass the configuration type EngineRunner accepts."""
from pathlib import Path
import shutil

import pytest


@pytest.fixture
def production_sandbox(tmp_path, monkeypatch):
    """Retain real active config reads while confining relative writes to tmp_path."""
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    destination = tmp_path / "configs" / "production"
    destination.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json", "v1_multi_2026_03.json"):
        shutil.copyfile(source / name, destination / name)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.xfail(strict=True, reason="FRC-032", raises=AssertionError)
def test_engine_tool_accepts_production_config(production_sandbox):
    from agent.modes.copilot_mode import _engine_run

    result = _engine_run("XAUUSD", "{}")
    assert result.get("status") != "error", result

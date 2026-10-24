"""FRC-048: dry-run bar boundaries must follow the requested timeframe.

Only the feeder boundary is observed; no scoring, orders, or history is run.
"""
import json
import sys
from datetime import timedelta
from pathlib import Path
from types import ModuleType

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-048", raises=AssertionError)
def test_h1_dry_run_builds_hour_long_bar(tmp_path, monkeypatch):
    is_file = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else is_file(p))
    from agent.modes.pipeline_mode import _live_dry_run
    from config_layer.crt_engine_v2 import Candle  # Resolve config before entering the sandbox.
    from inout.live_rail.types import ClosedBar

    bars = []

    class Feeder:
        warmup_rows = 1

        def __init__(self, **kwargs):
            assert kwargs["timeframe"] == "H1"

        def push(self, bar):
            bars.append(bar)

        def ready(self):
            return False

    # Replace external collaborators, leaving the production row/bar conversion intact.
    for name, attrs in {
        "runtime.live_rail_feeder": {"LiveRailFeeder": Feeder},
        "runtime.live_engine_hook": {"HookedLiveEngine": object},
        "engines.live_engine": {"LiveEngineConfig": object},
        "runtime.live_rail_orchestrator": {"build_crt_shadow_if_configured": lambda _: None},
    }.items():
        module = ModuleType(name)
        module.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.chdir(tmp_path)
    result = _live_dry_run("EURUSD", timeframe="H1", tick_json=json.dumps({
        "timestamp": "2026-01-01T00:00:00+00:00", "open": 1.0,
        "high": 1.1, "low": 0.9, "close": 1.0, "volume": 1,
    }))
    assert result["error"] == "feeder_not_ready"
    assert len(bars) == 1
    assert bars[0].period_end - bars[0].period_start == timedelta(hours=1)

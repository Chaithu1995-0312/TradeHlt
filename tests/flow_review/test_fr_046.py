"""FR-046: live orchestrator lookup must respect the requested pair/timeframe."""
import sys
from types import ModuleType, SimpleNamespace

import pytest
from test_fr_027 import isolate_imports


@pytest.mark.xfail(strict=True, reason="FR-046")
def test_orchestrator_lookup_respects_pair_and_timeframe(tmp_path, monkeypatch):
    isolate_imports(monkeypatch, tmp_path)
    # No MT5 import or connection is needed for a singleton lookup.
    monkeypatch.setitem(sys.modules, "MetaTrader5", ModuleType("MetaTrader5"))
    from runtime import live_engine_hook as mod

    monkeypatch.setattr(mod, "_orchestrator", None)
    monkeypatch.setattr(mod, "_ORCH_AVAILABLE", True)
    monkeypatch.setattr(mod, "StrategyOrchestrator", lambda **kw: SimpleNamespace(**kw))
    first = mod._get_orchestrator("XAUUSD", "M15")
    assert (first.pair, first.timeframe) == ("XAUUSD", "M15")
    second = mod._get_orchestrator("BTCUSDT", "H4")
    assert (second.pair, second.timeframe) == ("BTCUSDT", "H4"), vars(second)

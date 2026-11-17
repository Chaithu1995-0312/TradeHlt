"""FR-014 floor: BacktestRunner reads backtest.transition_path_window strictly (no code default).

EPIC-84 A3a (commit 24202416) made recent_transition_path(state, n) require `n` but left four
BacktestRunner callers passing one argument; the TypeError was swallowed and the StrategyOrchestrator
consensus never ran. The callers now pass n from this key, so every production config that carries a
`backtest` section must declare it as a positive integer (bool is not an int here).
"""
import json
from pathlib import Path

import pytest

_PROD = Path(__file__).resolve().parents[2] / "configs" / "production"


def _backtest_configs():
    for path in sorted(_PROD.glob("*.json")):
        if "archived" in path.name:
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict) and isinstance(data.get("backtest"), dict):
            yield path.name, data["backtest"]


def test_there_are_backtest_configs_to_check():
    assert list(_backtest_configs()), "no production config with a backtest section found"


@pytest.mark.parametrize("name,section", list(_backtest_configs()), ids=lambda v: v if isinstance(v, str) else "")
def test_transition_path_window_declared_positive_int(name, section):
    assert "transition_path_window" in section, f"{name}: backtest.transition_path_window missing"
    value = section["transition_path_window"]
    assert isinstance(value, int) and not isinstance(value, bool) and value >= 1, (name, value)


def test_producer_keeps_window_mandatory():
    """The producer stays strict (no behaviour default); callers supply n from config."""
    from config_layer.crt_engine_v2 import EngineState, recent_transition_path

    state = EngineState()
    assert recent_transition_path(state, n=16) == []
    with pytest.raises(TypeError):
        recent_transition_path(state)

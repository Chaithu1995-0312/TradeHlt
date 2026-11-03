"""Hard rule (user 2026-10-29): TP2 is the final target in every config.

Every non-archived production config with an execution_planner section must set
partial_tp_breakeven_enabled to false, and every config reader refuses true
(core.position_sizing.require_tp2_final). Ultron's RR floor judges reward to TP2.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.position_sizing import require_tp2_final

_CONFIGS = sorted(
    p for p in (Path(__file__).resolve().parents[1] / "configs" / "production").glob("*.json")
    if "_archived_" not in p.name
)
_WITH_PLANNER = [
    p for p in _CONFIGS
    if "execution_planner" in json.loads(p.read_text(encoding="utf-8"))
]


def test_the_scan_sees_the_active_config():
    assert any(p.name == "v2_htfcrt_2026_08.json" for p in _WITH_PLANNER)


@pytest.mark.parametrize("path", _WITH_PLANNER, ids=lambda p: p.name)
def test_every_config_has_tp2_as_the_final_target(path):
    ep = json.loads(path.read_text(encoding="utf-8"))["execution_planner"]
    assert ep.get("partial_tp_breakeven_enabled") is False, path.name
    assert require_tp2_final(ep, consumer="floor") is False


def test_reader_refuses_a_tp1_partial():
    with pytest.raises(ValueError, match="TP2 is the final target"):
        require_tp2_final({"partial_tp_breakeven_enabled": True}, consumer="t")


def test_reader_refuses_a_missing_or_non_bool_switch():
    with pytest.raises(Exception):
        require_tp2_final({}, consumer="t")
    with pytest.raises(ValueError):
        require_tp2_final({"partial_tp_breakeven_enabled": "false"}, consumer="t")


def test_setup_loads_with_tp2_final():
    # BacktestConfig, the live hook and the orchestrator read the switch through the same helper.
    from config_layer.production_config import get_active_version
    from config_layer.setup import Setup

    assert Setup.from_prod_config(get_active_version()).tp1_partial is False

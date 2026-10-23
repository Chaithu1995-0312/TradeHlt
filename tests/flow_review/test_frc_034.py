"""FRC-034: an approving planner path needs a mapping as trade context."""
import json

import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-034", raises=AssertionError)
def test_approving_plan_receives_mapping_context(production_sandbox):
    from agent.modes.copilot_mode import _planner_plan
    from config_layer.execution_planner import ExecutionPlannerV1_2, planner_config_from_production
    from config_layer.production_config import get_full_config_dict
    from core.gate_intelligence import GateIntelligence

    config = planner_config_from_production(get_full_config_dict(), "XAUUSD")
    features = dict(close=100.0, high=100.5, low=99.5, atr=0.01, body_ratio=1.0,
                    disp_strength=100.0, sweep_detected=False, double_sweep=False,
                    liquidity_sweep=0, retest_depth=0.0, candles_since_sweep=100,
                    ema_fast=101.0, ema_slow=99.0, momentum_score=1.0,
                    volume=200.0, volume_ma20=100.0, lowest_low_20=99.0,
                    lowest_low_5=98.0, highest_high_20=101.0, highest_high_5=102.0)
    decision = {"decision": "execute", "selected_direction": 1}
    planner = ExecutionPlannerV1_2(config)
    intent, _ = planner._derive_intent(features, decision)
    assert GateIntelligence(config).decide(features, intent, 1)["approved"]
    # Control proves this same feature set reaches execution with a valid context.
    assert planner.plan(decision, features, {"symbol": "XAUUSD"})["decision"] == "execute"
    result = _planner_plan("XAUUSD", json.dumps(decision), json.dumps(features))
    assert result.get("decision") == "execute", result

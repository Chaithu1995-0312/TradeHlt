"""FRC-035: risk.check must construct the risk gate with a mapping."""
import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-035", raises=AssertionError)
def test_risk_tool_accepts_production_config(production_sandbox):
    from agent.modes.copilot_mode import _risk_check

    result = _risk_check("XAUUSD", "{}")
    assert result.get("status") != "error", result

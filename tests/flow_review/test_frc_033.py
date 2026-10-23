"""FRC-033: fusion.explain must construct a configured FusionEngine."""
import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-033", raises=AssertionError)
def test_fusion_tool_accepts_production_config(production_sandbox):
    from agent.modes.copilot_mode import _fusion_explain

    result = _fusion_explain("XAUUSD", "{}")
    assert result.get("status") != "error", result

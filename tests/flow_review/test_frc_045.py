"""FRC-045: the backtest tool must adapt CRTConfig to the runner's API."""
import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-045", raises=AssertionError)
def test_backtest_handler_uses_runner_contract(production_sandbox):
    from agent.modes.pipeline_mode import _backtest_run

    result = _backtest_run("unused_M15.csv", "XAUUSD")
    # An absent CSV can be refused. A CRTConfig/BacktestConfig interface error cannot.
    assert "'CRTConfig' object has no attribute" not in result.get("error", ""), result

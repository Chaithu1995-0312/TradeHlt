"""FR-014: the one-argument call used by BacktestRunner must return a list.

This exposes the current caller/signature mismatch. The proposed patches fix
the caller arguments, so this literal legacy call remains invalid with either
caller-only variant; neither patch restores a function default.
"""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-014", raises=TypeError)
def test_backtest_one_argument_transition_path_returns_list():
    from config_layer.crt_engine_v2 import EngineState, recent_transition_path

    # Same real constructor used by tests/test_crt_adversarial_closure.py:131.
    state = EngineState()
    assert isinstance(recent_transition_path(state, n=16), list)
    result = recent_transition_path(state)  # Exactly the current backtest call.
    assert isinstance(result, list)

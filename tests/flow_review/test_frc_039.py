"""FRC-039: reflection paths belong to the buffer constructor."""
import pytest
from test_frc_032 import production_sandbox


@pytest.mark.xfail(strict=True, reason="FRC-039", raises=AssertionError)
def test_reflection_load_uses_supported_signature(tmp_path, production_sandbox):
    from agent.modes.governance_mode import _reflection_load_merge

    (tmp_path / "collector.jsonl").write_text('{"candle_idx":1,"decision":"ACCEPT"}\n')
    (tmp_path / "trades.csv").write_text("candle_idx,pnl_rr_net,exit_reason\n1,1.0,tp\n")
    result = _reflection_load_merge("collector.jsonl", "trades.csv")
    assert result.get("status") != "error", result

"""FRC-083: AgentState's module contract persists its tool call log."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-083", raises=AssertionError)
def test_tool_result_survives_session_roundtrip(sandbox):
    from agent.state import AgentState, ToolCall
    state = AgentState(session_id="frc083", tool_calls=[ToolCall("synthetic", {}, result={"value": 42}, outcome="success")])
    state.save(str(sandbox / "sessions"))
    restored = AgentState.load(state.session_id, str(sandbox / "sessions"))
    assert restored.tool_calls[0].result == {"value": 42}

"""FRC-017: prior-turn failures must not contaminate a shortened current plan."""
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-017", raises=AssertionError)
def test_early_stop_excludes_prior_turn_calls():
    from agent.agent_core import AgentCore
    from agent.state import AgentState, ToolCall

    state = AgentState(tool_calls=[ToolCall("old", {}, outcome="denied"),
                                  ToolCall("current", {}, outcome="success")])
    core = SimpleNamespace(state=state)
    assert AgentCore._derive_outcome(core, ["current", "not_reached"]) == "success"

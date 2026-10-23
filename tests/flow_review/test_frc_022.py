"""FRC-022: a real executor exception must not complete an ops goal."""
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-022", raises=AssertionError)
def test_failed_dispatch_does_not_complete_goal(monkeypatch):
    from agent.executor import Executor
    from agent.goal import AgentGoal
    from agent.goal_loop import GoalLoop
    from agent.plan_compiler import ToolStep
    from agent.state import AgentState
    from agent.tool_registry import REGISTRY, ToolSpec

    def fail():
        raise ValueError("sentinel handler failure")

    monkeypatch.setitem(REGISTRY, "probe.failure", ToolSpec("probe.failure", "", {}, fail))
    state = AgentState()
    executor = Executor(state, SimpleNamespace(write_step=lambda **kw: None))
    loop = GoalLoop(dispatch=executor.dispatch, dispatch_denied=executor.dispatch_denied,
                    fill_args=lambda t, s, a: {"args": a}, get_tool_schema=lambda t: {})
    monkeypatch.setattr(loop, "_seed_steps", lambda g: [ToolStep("probe.failure", {})])
    result = loop.run(AgentGoal("probe", "ops_diagnose", "probe"))
    assert state.tool_calls[-1].outcome == "fail"
    assert not result.success_met, result

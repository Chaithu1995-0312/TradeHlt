"""FRC-016: dispatch callers must distinguish handler failure from None success."""
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-016", raises=AssertionError)
def test_handler_failure_is_visible_in_dispatch_result(monkeypatch):
    from agent.executor import Executor
    from agent.state import AgentState
    from agent.tool_registry import REGISTRY, ToolSpec

    def fail():
        raise ValueError("sentinel handler failure")

    monkeypatch.setitem(REGISTRY, "probe.failure", ToolSpec("probe.failure", "", {}, fail))
    monkeypatch.setitem(REGISTRY, "probe.none", ToolSpec("probe.none", "", {}, lambda: None))
    state = AgentState()
    executor = Executor(state, SimpleNamespace(write_step=lambda **kw: None))
    success = executor.dispatch("probe.none", {})
    failure = executor.dispatch("probe.failure", {})
    assert state.tool_calls[-1].error == "sentinel handler failure"
    assert failure != success, "handler exception and successful None have identical dispatch results"

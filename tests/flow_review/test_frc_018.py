"""FRC-018: refused read tools retain their registry write classification."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-018", raises=AssertionError)
def test_refused_read_tool_is_audited_as_read(monkeypatch):
    from agent.executor import Executor
    from agent.tool_registry import REGISTRY, ToolSpec

    handler = Mock()
    monkeypatch.setitem(REGISTRY, "frc018.read", ToolSpec(
        name="frc018.read", description="synthetic restricted reader",
        args_schema={}, handler=handler, write=False, allowlist=False,
    ))
    state = SimpleNamespace(session_id="test", plan_id="test", mode="copilot",
                            intent_key="test", tool_calls=[])
    audit = Mock()
    result = Executor(state, audit).dispatch("frc018.read", {})
    assert result.startswith("REFUSED:")
    handler.assert_not_called()
    assert audit.write_step.call_args.kwargs["outcome"] == "refused"
    assert audit.write_step.call_args.kwargs["write"] is False

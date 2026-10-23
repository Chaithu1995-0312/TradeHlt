"""FRC-011: failed argument inference must request clarification."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-011", raises=AssertionError)
@pytest.mark.parametrize("reply", ["", "not JSON"])
def test_missing_required_arg_requests_clarification(reply):
    from agent.tool_planner import ArgFiller

    result = ArgFiller(lambda *a, **kw: reply).fill(
        "engine.run", {"instrument": {"required": True}}, {}, [])
    assert result["clarify"], result

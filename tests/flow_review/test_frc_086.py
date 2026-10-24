"""FRC-086: get_schema_text promises only relevant tools; copilot has no write tools.

Authority: docs/reference/agent-reference.md sections 2 and 3.2-3.3;
promotion.promote_from_checkpoint is registered in pipeline_mode, not copilot_mode.
"""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-086", raises=AssertionError)
def test_copilot_schema_excludes_pipeline_promotion(sandbox):
    from agent.tool_registry import get_schema_text
    assert "promotion.promote_from_checkpoint" not in get_schema_text("copilot")

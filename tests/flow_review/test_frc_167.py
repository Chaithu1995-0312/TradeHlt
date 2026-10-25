"""FRC-167: valid JSON of the wrong shape must preserve the report envelope."""
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-167", raises=AssertionError)
def test_nonobject_model_json_preserves_response_envelope(sandbox):
    from src.control_plane.context_report import ContextReportAPI
    api = ContextReportAPI()
    assert api.context_analysis({}, {}, [], [], provider="local", llm_caller=lambda *a: "not json")["parse_warning"]
    try:
        result = api.context_analysis({}, {}, [], [], provider="local", llm_caller=lambda *a: "[]")
    except AttributeError as exc:
        raise AssertionError(f"Non-object model JSON escapes instead of a structured report: {exc}") from exc
    assert "ok" in result

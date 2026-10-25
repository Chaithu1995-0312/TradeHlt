"""FRC-166: missing API credentials should use the intended API error body."""
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-166", raises=AssertionError)
def test_missing_api_key_returns_error_payload(sandbox, monkeypatch):
    from src.control_plane import context_report as report
    monkeypatch.setattr(report, "_load_dotenv", lambda: None)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    try:
        result = report.ContextReportAPI().context_analysis({}, {}, [], [], provider="api")
    except report.ConfigKeyMissingError as exc:
        raise AssertionError(f"Missing credentials escape the API's explicit ok:false branch: {exc}") from exc
    assert result["ok"] is False and "ANTHROPIC_API_KEY" in result["error"]

"""FRC-012: an instruction verb must not become the selected instrument."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-012", raises=AssertionError)
def test_extract_market_symbol():
    from agent.grok_agentic import extract_instruments

    assert extract_instruments("tune EURUSD") == ["EURUSD"]

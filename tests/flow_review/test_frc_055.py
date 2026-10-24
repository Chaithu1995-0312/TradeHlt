"""FRC-055: the brand-prefix contract in strip_product_prefix's docstring."""
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-055", raises=AssertionError)
def test_spaced_product_prefix_is_removed(sandbox):
    from agent.grok_agentic import strip_product_prefix
    assert strip_product_prefix("Ask grok agentic ai to diagnose XAUUSD") == "diagnose XAUUSD"

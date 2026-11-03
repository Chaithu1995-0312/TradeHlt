"""FRC-375: no executable behavioral authority established.

Ranking explicitly combines weighted/penalized BM25 with additive boosts. No authority specifies applying non_live_penalty after all boosts.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: Ranking explicitly combines weighted/penalized BM25 with additive boosts. No authority specifies applying non_live_penalty after all boosts.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


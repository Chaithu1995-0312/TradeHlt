"""FRC-257: no executable behavioral authority established.

Drawdown is explicitly relative to a positive cumulative peak. No initial capital or denominator is specified for an all-loss curve; a replacement numeric oracle would be invented.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: Drawdown is explicitly relative to a positive cumulative peak. No initial capital or denominator is specified for an all-loss curve; a replacement numeric oracle would be invented.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


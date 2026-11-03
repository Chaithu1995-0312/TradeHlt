"""FRC-260: no executable behavioral authority established.

CrtGateAdapter explicitly clamps out-of-range values for non-finite safety and rejects NaN. No authority requires rejecting infinity rather than clamping.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: CrtGateAdapter explicitly clamps out-of-range values for non-finite safety and rejects NaN. No authority requires rejecting infinity rather than clamping.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


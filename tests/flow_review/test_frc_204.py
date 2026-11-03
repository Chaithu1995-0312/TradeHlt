"""FRC-204: no executable behavioral authority established.

regime_for explicitly declares abs(trend_strength_z) as a proxy; no authority defines a calibrated replacement threshold or requires matching live regime output.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: regime_for explicitly declares abs(trend_strength_z) as a proxy; no authority defines a calibrated replacement threshold or requires matching live regime output.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


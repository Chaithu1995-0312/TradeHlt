"""FRC-217: no executable behavioral authority established.

No authority establishes mandatory scaler presence for every v2 envelope; raw-input training is not excluded.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: No authority establishes mandatory scaler presence for every v2 envelope; raw-input training is not excluded.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


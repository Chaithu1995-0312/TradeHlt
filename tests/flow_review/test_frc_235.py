"""FRC-235: no executable behavioral authority established.

Gaussian RR weights are fixed module constants in to_dict and prediction. No authority supports arbitrary artifact-specific rr_weights or requires accepting edited weights.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: Gaussian RR weights are fixed module constants in to_dict and prediction. No authority supports arbitrary artifact-specific rr_weights or requires accepting edited weights.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


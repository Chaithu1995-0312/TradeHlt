"""FRC-328: no executable behavioral authority established.

compute_gaussian_score requires sigma/weights parallel to mu. No promise of a float for malformed short arrays; raising can be legitimate rejection.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: compute_gaussian_score requires sigma/weights parallel to mu. No promise of a float for malformed short arrays; raising can be legitimate rejection.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


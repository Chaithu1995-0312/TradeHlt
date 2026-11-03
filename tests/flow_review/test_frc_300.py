"""FRC-300: no executable behavioral authority established.

Canonical38Encoder documents normalization as optional and performs it only for a complete mean/std pair; no half-normalizer rejection contract established.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: Canonical38Encoder documents normalization as optional and performs it only for a complete mean/std pair; no half-normalizer rejection contract established.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


"""FRC-326: no executable behavioral authority established.

StabilityChecker explicitly uses N_SPLITS for the reject score and qualified count for the pass consistency score; no shared denominator requirement is documented.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: StabilityChecker explicitly uses N_SPLITS for the reject score and qualified count for the pass consistency score; no shared denominator requirement is documented.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


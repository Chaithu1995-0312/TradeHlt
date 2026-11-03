"""FRC-359: no executable behavioral authority established.

NOT_REFUSED is outside the documented grounding status vocabulary. No authority defines behavior for that synthetic external verdict.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: NOT_REFUSED is outside the documented grounding status vocabulary. No authority defines behavior for that synthetic external verdict.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


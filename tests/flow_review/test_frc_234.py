"""FRC-234: no executable behavioral authority established.

StandardScaler.fit has no finite-input admission contract; rejecting versus propagating NaN is unspecified.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: StandardScaler.fit has no finite-input admission contract; rejecting versus propagating NaN is unspecified.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


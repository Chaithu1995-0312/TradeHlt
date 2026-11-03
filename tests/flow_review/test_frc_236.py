"""FRC-236: no executable behavioral authority established.

from_dict has no contract to repair invalid zero standard deviations; fitted artifacts never produce zero std. Rejection versus repair is unspecified.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: from_dict has no contract to repair invalid zero standard deviations; fitted artifacts never produce zero std. Rejection versus repair is unspecified.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


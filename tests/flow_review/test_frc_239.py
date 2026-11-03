"""FRC-239: no executable behavioral authority established.

cross_val_gaussian explicitly defines stable by corr_std threshold, and separately rejects zero folds. No minimum-two-scored-fold authority established.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: cross_val_gaussian explicitly defines stable by corr_std threshold, and separately rejects zero folds. No minimum-two-scored-fold authority established.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


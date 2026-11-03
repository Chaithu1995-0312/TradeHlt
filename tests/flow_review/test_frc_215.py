"""FRC-215: no executable behavioral authority established.

TradeNetV2 promises None for absent models and dimension mismatch, while _predict_legacy explicitly configures neutral_score for forward failure. No repository authority requires forward failure to return None; the behavioral policy is unresolved.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: TradeNetV2 promises None for absent models and dimension mismatch, while _predict_legacy explicitly configures neutral_score for forward failure. No repository authority requires forward failure to return None; the behavioral policy is unresolved.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


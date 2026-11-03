"""FRC-340: no executable behavioral authority established.

No authority defines top_k=0/negative semantics; same contract gap as earlier retrieval top_k rows.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: No authority defines top_k=0/negative semantics; same contract gap as earlier retrieval top_k rows.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


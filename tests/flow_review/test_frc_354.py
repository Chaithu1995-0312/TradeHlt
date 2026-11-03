"""FRC-354: no executable behavioral authority established.

rag_grounded intentionally injects _rag_context kwargs. No authority promises support for functions that do not accept these arguments.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: rag_grounded intentionally injects _rag_context kwargs. No authority promises support for functions that do not accept these arguments.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


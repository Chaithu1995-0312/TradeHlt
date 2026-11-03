"""FRC-355: no executable behavioral authority established.

rag_grounded has no bound-method or task-description inference contract; positional args[0] semantics are unspecified.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: rag_grounded has no bound-method or task-description inference contract; positional args[0] semantics are unspecified.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


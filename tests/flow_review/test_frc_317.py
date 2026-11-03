"""FRC-317: no executable behavioral authority established.

audit_many documents a combined report, but no per-file exception isolation contract. Raising on malformed CSV is not established as a defect.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: audit_many documents a combined report, but no per-file exception isolation contract. Raising on malformed CSV is not established as a defect.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


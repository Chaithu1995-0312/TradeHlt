"""FRC-251: no executable behavioral authority established.

sample gate explicitly uses total-minus-baseline. No log-rotation reset or persisted cumulative-count contract exists.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: sample gate explicitly uses total-minus-baseline. No log-rotation reset or persisted cumulative-count contract exists.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


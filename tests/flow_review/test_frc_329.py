"""FRC-329: no executable behavioral authority established.

Legacy zone format documents mu/sigma/weights as dictionaries. Missing dictionary blocks are malformed; no default-or-reject exception-type contract established.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: Legacy zone format documents mu/sigma/weights as dictionaries. Missing dictionary blocks are malformed; no default-or-reject exception-type contract established.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


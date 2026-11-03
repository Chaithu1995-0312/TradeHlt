"""FRC-279: no executable behavioral authority established.

get_default_composition documents historical model.json fallback on registry-resolution failure. Conflict with registry fail-closed wording does not establish a unique caller behavior.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: get_default_composition documents historical model.json fallback on registry-resolution failure. Conflict with registry fail-closed wording does not establish a unique caller behavior.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


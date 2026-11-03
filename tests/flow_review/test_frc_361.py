"""FRC-361: no executable behavioral authority established.

_should_exclude explicitly documents a filename-fragment rule alongside segment rules; no separate syntax distinguishes bare fragment tokens from bare directory tokens.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: _should_exclude explicitly documents a filename-fragment rule alongside segment rules; no separate syntax distinguishes bare fragment tokens from bare directory tokens.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


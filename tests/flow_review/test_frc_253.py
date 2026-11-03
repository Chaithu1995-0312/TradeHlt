"""FRC-253: no executable behavioral authority established.

mark_fired explicitly documents write failures as logged and not raised. No authority requires an in-memory cooldown after failed persistence.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: mark_fired explicitly documents write failures as logged and not raised. No authority requires an in-memory cooldown after failed persistence.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


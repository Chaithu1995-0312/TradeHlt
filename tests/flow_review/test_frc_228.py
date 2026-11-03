"""FRC-228: no executable behavioral authority established.

run_gaussian_update has no instrument parameter; registry explicitly supports the _default bucket. No authority makes this entry point instrument-specific.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: run_gaussian_update has no instrument parameter; registry explicitly supports the _default bucket. No authority makes this entry point instrument-specific.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


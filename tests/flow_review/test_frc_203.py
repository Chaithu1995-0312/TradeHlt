"""FRC-203: no executable behavioral authority established.

stage1 validate_record_shape requires features and RR, but does not require entry/sl/tp/mfe/mae; no authority establishes rejection or missing-value representation for these optional fields.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: stage1 validate_record_shape requires features and RR, but does not require entry/sl/tp/mfe/mae; no authority establishes rejection or missing-value representation for these optional fields.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


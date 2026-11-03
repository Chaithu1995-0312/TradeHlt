"""FRC-295: no executable behavioral authority established.

CSV builder explicitly logs and skips missing/failed sources. No authority requires every requested source to succeed before a research report can pass.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: CSV builder explicitly logs and skips missing/failed sources. No authority requires every requested source to succeed before a research report can pass.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


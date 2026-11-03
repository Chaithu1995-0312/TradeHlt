"""FRC-348: no executable behavioral authority established.

_chunk_json explicitly documents basename registry exclusion as belt-and-braces. No authority limits registry detection to exact repo-relative paths.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: _chunk_json explicitly documents basename registry exclusion as belt-and-braces. No authority limits registry detection to exact repo-relative paths.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


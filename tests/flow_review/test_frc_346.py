"""FRC-346: no executable behavioral authority established.

Markdown chunker explicitly uses heading regex; no fenced-code awareness contract or Markdown parser authority established.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: Markdown chunker explicitly uses heading regex; no fenced-code awareness contract or Markdown parser authority established.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


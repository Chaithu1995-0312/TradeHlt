"""FRC-343: Chunker claims documents split into semantic pieces; source statements must remain retrievable."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config, document


@pytest.mark.xfail(strict=True, reason="FRC-343", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.chunking import Chunker
    doc = document(sandbox, "def a():\n    pass\n\nUNIQUE_BETWEEN = 123\n\ndef b():\n    pass\n", "probe.py")
    chunks = Chunker(retrieval_config(sandbox)).chunk(doc)
    assert any("UNIQUE_BETWEEN" in x.text for x in chunks), [(x.heading, x.text) for x in chunks]


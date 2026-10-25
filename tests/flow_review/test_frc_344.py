"""FRC-344: Python module-tail must begin after the enclosing top-level class, not its method."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config, document


@pytest.mark.xfail(strict=True, reason="FRC-344", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.chunking import Chunker
    doc = document(sandbox, "class C:\n    def method(self):\n        pass\n    CLASS_VALUE = 1\n\nMODULE_VALUE = 2\n", "probe.py")
    chunks = Chunker(retrieval_config(sandbox)).chunk(doc)
    tails = [x for x in chunks if x.heading == "<module-tail>"]
    assert tails and "CLASS_VALUE" not in tails[0].text, tails


"""FRC-345: RetrievalConfig.chunk_overlap_chars specifies overlap between adjacent fallback chunks."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config, document


@pytest.mark.xfail(strict=True, reason="FRC-345", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.chunking import Chunker
    cfg = retrieval_config(sandbox, chunk_overlap_chars=15, chunk_max_chars=80)
    doc = document(sandbox, "alpha " * 5 + "\n\n" + "bravo " * 5, "probe.txt")
    chunks = Chunker(cfg).chunk(doc)
    assert len(chunks) >= 2
    assert set(chunks[0].text.split()) & set(chunks[1].text.split()), [x.text for x in chunks]


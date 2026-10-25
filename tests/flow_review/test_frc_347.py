"""FRC-347: Chunker splits oversized chunks; truncation cannot discard the rest of a source record."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config, document


@pytest.mark.xfail(strict=True, reason="FRC-347", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.chunking import Chunker
    cfg = retrieval_config(sandbox, chunk_max_chars=60, registry_sources=[])
    doc = document(sandbox, json.dumps({"text": "x" * 100, "tail": "UNIQUE_END_TOKEN"}), "probe.jsonl")
    chunks = Chunker(cfg).chunk(doc)
    assert "UNIQUE_END_TOKEN" in "".join(x.text for x in chunks), chunks


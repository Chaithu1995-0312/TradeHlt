"""FRC-341: Chunk.start_line/end_line identify the original lines belonging to each split chunk."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config, document


@pytest.mark.xfail(strict=True, reason="FRC-341", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.chunking import Chunker
    cfg = retrieval_config(sandbox, chunk_max_chars=50)
    # One Markdown section exceeds the cap, so chunk() invokes _split_oversized.
    doc = document(sandbox, "## Heading\n" + "A" * 30 + "\n\n" + "B" * 30, name="probe.md")
    chunks = Chunker(cfg).chunk(doc)
    assert len(chunks) == 2
    assert [(x.start_line, x.end_line) for x in chunks] == [(1, 2), (4, 4)], chunks


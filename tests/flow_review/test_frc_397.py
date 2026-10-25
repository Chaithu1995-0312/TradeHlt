"""FRC-397: add_chunks' own assertion requires equal chunk and embedding lengths."""
import pytest
from _t042_support import sandbox, vector, document


@pytest.mark.xfail(strict=True, reason="FRC-397", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.chunking import Chunk
    store = vector(sandbox, monkeypatch)
    doc = document(sandbox, "probe")
    c = Chunk(doc.path, "CURRENT", "a", "probe", 1, 1)
    store.add_chunks([], [], doc)  # balanced empty batch is a valid no-op
    accepted = []
    for chunks, embeddings in (([c], []), ([], [[1., 0.]])):
        try:
            store.add_chunks(chunks, embeddings, doc)
        except (AssertionError, ValueError):
            continue
        accepted.append((len(chunks), len(embeddings)))
    assert not accepted, f"Mismatched batches silently accepted: {accepted}"

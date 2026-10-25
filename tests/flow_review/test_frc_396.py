"""FRC-396: delete_collection promises to delete the entire collection for rebuild."""
import pytest
from _t042_support import sandbox, vector, add


@pytest.mark.xfail(strict=True, reason="FRC-396", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    store = vector(sandbox, monkeypatch)
    add(store, sandbox)
    store.persist()
    assert store.hybrid_search("uniqueword")[0].chunk_id == "old"
    store.delete_collection()
    # A cleared store may explicitly refuse search until rebuilt.
    try:
        results = store.hybrid_search("uniqueword")
    except RuntimeError as exc:
        assert "keyword index" in str(exc)
        return
    assert not results, results

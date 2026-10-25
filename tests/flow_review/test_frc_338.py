"""FRC-338: IndexStore JSONL SoR and projection contract: rebuilding empty index must not serve old projections."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config


@pytest.mark.xfail(strict=True, reason="FRC-338", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.index_store import IndexStore
    cfg = retrieval_config(sandbox, registry_sources=[])
    cfg.index_dir.mkdir()
    for name in ("chunks.parquet", "postings.parquet"):
        (cfg.index_dir / name).write_bytes(b"old rows")
    store = IndexStore(cfg)
    monkeypatch.setattr(store.corpus, "discover", lambda: [])
    store.build(rebuild=True)
    assert not (cfg.index_dir / "chunks.parquet").exists(), "Old nonempty sidecar survived empty SoR rebuild"


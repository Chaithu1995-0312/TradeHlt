"""FRC-365: truth_tier.classify_status documents classification from CHUNK text with positive evidence."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config, document


@pytest.mark.xfail(strict=True, reason="FRC-365", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.index_store import IndexStore
    cfg = retrieval_config(sandbox, registry_sources=[])
    doc = document(sandbox, "## Historic section\nStatus: KILLED\nold\n\n## Current section\nUNIQUE_LIVE_TEXT\n")
    store = IndexStore(cfg)
    monkeypatch.setattr(store.corpus, "discover", lambda: [doc])
    # Avoid optional storage projection; status assignment is the behavior under test.
    monkeypatch.setattr(store, "_project_parquet", lambda *a: None)
    store.build(rebuild=True)
    rows = [json.loads(line) for line in cfg.chunks_jsonl().read_text().splitlines()]
    current = next(row for row in rows if "UNIQUE_LIVE_TEXT" in row["text"])
    assert current["lifecycle_status"] == "LIVE", current


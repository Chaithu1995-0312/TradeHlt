"""FRB-021: ensure_fresh must follow the admitted path; dormant custom-path case."""
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRB-021")
def test_ensure_fresh_follows_admitted_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion import corpus_store as store, clock_registry

    admitted = tmp_path / "admitted.csv"
    admitted.write_text("timestamp,open,high,low,close,volume\n2024-01-02 00:00,1,2,0,1,1\n", encoding="utf-8")
    requested = tmp_path / "alias.csv"
    monkeypatch.setattr(store, "admit_corpus", lambda *a, **k: SimpleNamespace(
        filepath=str(admitted), dataset_id=None, file_hash=None, bound=False,
        rewritten=True, decision="APPROVE"))
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="synthetic test")
    try:
        assert store.ensure_fresh("TEST", csv_path=str(requested)) == store.FRESH
    finally:
        clock_registry.clear_in_process_declarations()

"""FRB-022: cache build must cross-check a bound dataset's clock identity."""
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FRB-022")
def test_build_rejects_dataset_clock_disagreement(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion import corpus_store as store, clock_registry, dataset_registry
    from data_ingestion.clock_contract import ClockDef
    from data_ingestion.ohlcv_schema import ClockProvenanceError

    path = tmp_path / "TEST_M15.csv"
    path.write_text("timestamp,open,high,low,close,volume\n2024-01-02 00:00,1,2,0,1,1\n", encoding="utf-8")
    clock = ClockDef("test_utc", "test", "test", "UTC", "00:00")
    record = clock_registry.ClockRecord(path=str(path), sha256=clock_registry.sha256_file(path),
        timezone="UTC", user_reviewed=True, reviewed_by="synthetic test", provider="test",
        broker="test", clock_id="test_utc")
    dataset = dict(dataset_id="TEST", provider="test", broker="other", clock_id="test_utc")
    monkeypatch.setattr(clock_registry, "load_clocks", lambda *a: {clock.clock_id: clock})
    monkeypatch.setattr(clock_registry, "load_registry", lambda *a: {clock_registry.normalize_key(path): record})
    monkeypatch.setattr(dataset_registry, "load_bound_datasets", lambda **k: {"TEST": dataset})
    monkeypatch.setattr(store, "admit_corpus", lambda *a, **k: SimpleNamespace(
        filepath=str(path), dataset_id="TEST", bound=True, rewritten=False,
        file_hash=None, decision="APPROVE"))
    # The same real resolver used by load refuses this mismatch.
    with pytest.raises(ClockProvenanceError, match="dataset TEST"):
        clock_registry.resolve_clock(path, dataset=dataset)
    with pytest.raises(ClockProvenanceError, match="dataset TEST"):
        store.build("TEST", csv_path=str(path))

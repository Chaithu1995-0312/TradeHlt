"""FR-058: count must agree with the loader's yielded rows at blank EOF."""
import pytest
from data_ingestion.clock_registry import declare_tree_in_process
from data_ingestion import dataset_registry
from runtime.backtest_v2 import CandleLoader


@pytest.mark.xfail(strict=True, reason='FR-058')
def test_trailing_blank_line_count_matches_yielded_rows(tmp_path, monkeypatch):
    # Synthetic unbound corpus; do not validate unrelated on-disk XAUUSD artifacts.
    monkeypatch.setattr(dataset_registry, "load_bound_datasets", lambda **kwargs: {})
    path = tmp_path / "TEST_M15.csv"
    path.write_text("timestamp,open,high,low,close,volume\n2026-01-05 00:00:00,100,101,99,100,10\n\n", encoding="utf-8")
    declare_tree_in_process(tmp_path, "constructed_utc", reason="FR-058 synthetic UTC fixture")
    loader = CandleLoader(str(path), "TEST")
    rows = list(loader.stream())
    assert len(rows) == 1
    assert loader.count() == len(rows)

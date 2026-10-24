"""FRB-133: canonical space-separated timestamps must survive CSV fallback."""
from datetime import datetime, timezone

import pytest

from data_ingestion import clock_registry
from data_ingestion.historical_fetcher import HistoricalFetcher, _parse_csv_ts


@pytest.mark.xfail(strict=True, reason="FRB-133")
def test_parse_canonical_space_timestamp():
    assert _parse_csv_ts({"timestamp": "2024-05-22 00:15:00"}) == datetime(
        2024, 5, 22, 0, 15, tzinfo=timezone.utc)


@pytest.mark.xfail(strict=True, reason="FRB-133")
def test_csv_fallback_keeps_all_three_canonical_rows(tmp_path):
    path = tmp_path / "BTCUSDT_M15.csv"
    path.write_text("timestamp,open,high,low,close,volume\n"
                    "2024-05-22 00:00:00,100,101,99,100,1\n"
                    "2024-05-22 00:15:00,100,101,99,100,1\n"
                    "2024-05-22 00:30:00,100,101,99,100,1\n", encoding="utf-8")
    fetcher = HistoricalFetcher(config=dict(db_url="", schema="public", ohlcv_table="test",
        batch_size=3, connection_timeout_sec=1, csv_fallback_dir=str(tmp_path)))
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="test")
    try:
        rows = fetcher._load_from_csv("BTCUSDT", "M15",
            datetime(2024, 5, 22, tzinfo=timezone.utc),
            datetime(2024, 5, 23, tzinfo=timezone.utc))
    finally:
        clock_registry.clear_in_process_declarations()
    assert len(rows) == 3, "CSV fallback silently dropped canonical timestamp rows"

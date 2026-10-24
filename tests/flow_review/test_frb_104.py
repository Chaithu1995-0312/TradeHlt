"""FRB-104: integrity's streaming parser promises split date/time support."""
from datetime import datetime

import pytest


@pytest.mark.xfail(strict=True, reason="FRB-104")
def test_stream_reads_split_date_time(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion import dataset_integrity as integrity, clock_registry

    path = tmp_path / "TEST_M15.csv"
    path.write_text("date,time,open,high,low,close,volume\n2024-01-02,00:15,1,2,0,1,1\n", encoding="utf-8")
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="synthetic test")
    try:
        rows = list(integrity._stream_candles(path))
    finally:
        clock_registry.clear_in_process_declarations()
    assert rows[0][1] == datetime(2024, 1, 2, 0, 15)

import importlib.util
import logging
from pathlib import Path
import sys
from types import SimpleNamespace
from datetime import datetime, timezone

import pytest


@pytest.fixture
def historical(monkeypatch, tmp_path):
    # Block optional clients before executing the real module; no driver imports or I/O.
    monkeypatch.setitem(sys.modules, "psycopg2", None)
    monkeypatch.setitem(sys.modules, "psycopg2.extras", None)
    monkeypatch.setitem(sys.modules, "MetaTrader5", None)
    monkeypatch.setitem(sys.modules, "utils.logging_config", SimpleNamespace(
        get_flow_logger=lambda name: logging.getLogger("test.g8d." + name)))
    path = Path(__file__).resolve().parents[2] / "src/data_ingestion/historical_fetcher.py"
    spec = importlib.util.spec_from_file_location("_g8d_historical", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fetcher = module.HistoricalFetcher(config=dict(
        db_url="unused", schema="public", ohlcv_table="synthetic", batch_size=10,
        connection_timeout_sec=1, csv_fallback_dir=str(tmp_path)))
    return module, fetcher


def test_csv_end_bound_is_exclusive(historical, monkeypatch, tmp_path):
    # No inclusive end-date contract exists; check the implemented half-open interval.
    module, fetcher = historical
    monkeypatch.setattr(module, "require_reviewed_clock", lambda path: None)
    (tmp_path / "EURUSD_H1.csv").write_text(
        "timestamp,open,high,low,close,volume\n"
        "2024-01-01T00:00:00,100,102,99,101,1\n"
        "2024-01-02T00:00:00,100,102,99,101,1\n", encoding="utf-8")
    rows = fetcher.load("EURUSD", "H1", "2024-01-01", "2024-01-02")
    assert [row.ts for row in rows] == [datetime(2024, 1, 1, tzinfo=timezone.utc)]

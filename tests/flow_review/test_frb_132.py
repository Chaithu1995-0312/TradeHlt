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


@pytest.mark.xfail(strict=True, reason="FRB-132")
def test_empty_database_falls_back_to_csv(historical, monkeypatch, tmp_path):
    module, fetcher = historical
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execute(self, sql, params): pass
        def fetchall(self): return []
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def cursor(self): return Cursor()
    monkeypatch.setattr(module, "_PSYCOPG2_AVAILABLE", True)
    monkeypatch.setattr(module, "_DBConnection", lambda *args: Connection())
    monkeypatch.setattr(module, "require_reviewed_clock", lambda path: None)
    (tmp_path / "EURUSD_H1.csv").write_text(
        "timestamp,open,high,low,close,volume\n"
        "2024-01-01T12:00:00,100,102,99,101,1\n", encoding="utf-8")
    rows = fetcher.load("EURUSD", "H1", "2024-01-01", "2024-01-02")
    assert len(rows) == 1, "empty DB returned immediately instead of reading available CSV"

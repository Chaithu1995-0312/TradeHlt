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


@pytest.mark.xfail(strict=True, reason="FRB-138")
def test_fetch_and_store_rejects_nan_mt5_candle(historical, monkeypatch):
    module, fetcher = historical
    # Synthetic adapter only; never import or call the actual MT5 library.
    rate = dict(time=1704110400, open=100., high=102., low=99.,
                close=float("nan"), tick_volume=1)
    adapter = SimpleNamespace(initialize=lambda: True, shutdown=lambda: None,
                              copy_rates_range=lambda *args: [rate])
    monkeypatch.setattr(module, "mt5", adapter)
    monkeypatch.setattr(module, "_MT5_ENABLED", True)
    monkeypatch.setattr(module, "_MT5_AVAILABLE", True)
    monkeypatch.setattr(module, "_MT5_TF_MAP", {"H1": 1})
    monkeypatch.setattr(fetcher, "_stored_range", lambda *args: (None, None))
    inserted = []
    def record_insert(rows):
        inserted.extend(rows)
        return len(rows)
    monkeypatch.setattr(fetcher, "_insert_rows", record_insert)
    with pytest.raises(ValueError):
        fetcher.fetch_and_store("EURUSD", "H1", "2024-01-01", "2024-01-02")
    assert not inserted, "NaN OHLCV row reached the storage boundary"

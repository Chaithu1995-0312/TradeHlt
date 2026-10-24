"""FRB-105: recon-mode validation returns a structured report for short rows."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRB-105")
def test_short_row_returns_structured_reject(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion import dataset_integrity as integrity, clock_registry

    cfg = dict(canonical_data_roots=["data"], path_pattern="{symbol}_{timeframe}.csv",
        enforce_path_consistency=True, default_bar_minutes=15, future_ts_tolerance_minutes=0,
        max_missing_pct=0.02, max_single_gap_candles=100, max_gap_span_minutes=1440,
        write_fingerprint_report=False,
        session_calendar=dict(crypto_quote_suffixes=["USDT"], weekday_open_hour=22,
            weekday_close_hour=21, weekday_daily_break_hours=[21], holidays=[], known_gaps=[]))
    monkeypatch.setattr(integrity, "_cfg", lambda: cfg)
    monkeypatch.setattr(integrity, "_active_config_hash", lambda: None)
    monkeypatch.setattr(integrity, "_schema_hash", lambda: None)
    data = tmp_path / "data"
    data.mkdir()
    path = data / "BTCUSDT_M15.csv"
    path.write_text("timestamp,open,high,low,close,volume\n2024-01-02 00:00,1,1\n", encoding="utf-8")
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="synthetic test")
    try:
        report = integrity.validate_dataset(str(path), write_report=False, raise_on_fail=False)
    finally:
        clock_registry.clear_in_process_declarations()
    assert report["decision"] == "REJECT"
    assert report["hard_failures"]

"""FRB-026: universe report file decisions must match the effective decisions."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRB-026")
def test_duplicate_report_carries_effective_reject(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion import dataset_integrity as integrity, clock_registry

    cfg = dict(canonical_data_roots=["data"], path_pattern="{symbol}_{timeframe}.csv",
        enforce_path_consistency=True, default_bar_minutes=15, future_ts_tolerance_minutes=0,
        max_missing_pct=0.02, max_single_gap_candles=100, max_gap_span_minutes=1440,
        duplicate_resolution_mode="reject_all", write_fingerprint_report=False,
        session_calendar=dict(crypto_quote_suffixes=["USDT"], weekday_open_hour=22,
            weekday_close_hour=21, weekday_daily_break_hours=[21], holidays=[], known_gaps=[]))
    monkeypatch.setattr(integrity, "_cfg", lambda: cfg)
    monkeypatch.setattr(integrity, "_active_config_hash", lambda: None)
    monkeypatch.setattr(integrity, "_schema_hash", lambda: None)
    data = tmp_path / "data"
    data.mkdir()
    blob = "timestamp,open,high,low,close,volume\n" + "\n".join(
        f"2024-01-02 00:{m:02d},1,2,0,1,1" for m in (0, 15, 30)) + "\n"
    for symbol in ("BTCUSDT", "ETHUSDT"):
        (data / f"{symbol}_M15.csv").write_text(blob, encoding="utf-8")
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="synthetic test")
    try:
        result = integrity.validate_universe(str(data), write_report=False)
    finally:
        clock_registry.clear_in_process_declarations()
    assert set(result["decisions"].values()) == {"REJECT"}
    for row in result["report"]["files"]:
        assert row["decision"] == result["decisions"][str(data / row["name"])], "report file decision must include duplicate REJECT"

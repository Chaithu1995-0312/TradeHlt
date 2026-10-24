import pandas as pd
import pytest

from data_ingestion import clock_detector as detector


from data_ingestion.ohlcv_schema import parse_ohlcv_timestamp


@pytest.mark.xfail(strict=True, reason="FRB-128")
def test_raw_loader_uses_canonical_slash_date_order(tmp_path):
    path = tmp_path / "slash.csv"
    raw = "03/04/2024 12:00"
    path.write_text("timestamp,open,high,low,close,volume\n"
                    + raw + ",100,102,99,101,1\n", encoding="utf-8")
    frame = detector.load_raw_ohlcv(path)
    assert frame.timestamp.iloc[0] == pd.Timestamp(parse_ohlcv_timestamp(raw)), (
        "raw clock evidence interprets the canonical day/month date as month/day")


@pytest.mark.xfail(strict=True, reason="FRB-128")
def test_raw_loader_reports_unparseable_timestamp(tmp_path):
    # ohlcv_schema requires unparseable timestamps to fail at the loader.
    path = tmp_path / "invalid.csv"
    path.write_text("timestamp,open,high,low,close,volume\n"
                    "2024-04-03 12:00:00,100,102,99,101,1\n"
                    "not-a-timestamp,100,102,99,101,1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        detector.load_raw_ohlcv(path)

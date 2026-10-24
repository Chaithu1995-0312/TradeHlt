import pandas as pd
import pytest

from data_ingestion import clock_detector as detector


@pytest.mark.xfail(strict=True, reason="FRB-127")
def test_raw_loader_combines_split_date_and_time(tmp_path):
    # load_raw_ohlcv explicitly promises to synthesize split date+time.
    path = tmp_path / "split.csv"
    path.write_text("date,time,open,high,low,close,volume\n"
                    "2024-05-22,13:15:00,100,102,99,101,1\n", encoding="utf-8")
    frame = detector.load_raw_ohlcv(path)
    assert frame.timestamp.tolist() == [pd.Timestamp("2024-05-22 13:15:00")], (
        "split timestamp lost its date component")

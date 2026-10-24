"""FRB-107: closed-session rows cannot replace absent tradable grid slots."""
from datetime import datetime

import pytest


@pytest.mark.xfail(strict=True, reason="FRB-107")
def test_closed_session_extras_do_not_offset_missing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion.dataset_integrity import _analyze_gaps, MarketType

    # Monday: four tradable slots (20:30,20:45,22:00,22:15). Missing 22:00,
    # with four extra observations in the configured 21:00 daily break.
    first, last = datetime(2024, 1, 8, 20, 30), datetime(2024, 1, 8, 22, 15)
    sc = dict(weekday_open_hour=22, weekday_close_hour=21,
              weekday_daily_break_hours=[21], holidays=[], known_gaps=[])
    cfg = dict(max_missing_pct=1.0, max_single_gap_candles=100, max_gap_span_minutes=10000)
    result = _analyze_gaps(first, last, 7, [(datetime(2024, 1, 8, 21, 45), last)],
                           15, MarketType.WEEKDAY, sc, cfg)
    assert result["largest_gap_candles"] == 1
    assert result["missing_pct"] == 0.25, "one of four tradable candles is absent despite extra closed-session rows"

"""MT5CandleFetcher writes the bar record's spread (FM-288 rates.spread) as a 7th column.

Owner 2026-11-24: "add the spread as a new column in the corpus file". Synthetic rates only;
no terminal is touched (the fetcher is built without its MT5-requiring constructor).
"""
import csv
import datetime as dt

import numpy as np

from inout.mt5_candle_fetcher import MT5CandleFetcher, MT5FetcherConfig

_RATES = np.array(
    [(1730422800, 2743.83, 2747.69, 2743.57, 2747.17, 710, 5, 0),
     (1730423700, 2747.14, 2747.41, 2745.02, 2746.00, 400, 0, 0),
     (1730422800, 9.0, 9.0, 9.0, 9.0, 1, 99, 0)],          # duplicate timestamp: first kept
    dtype=[("time", "<i8"), ("open", "<f8"), ("high", "<f8"), ("low", "<f8"), ("close", "<f8"),
           ("tick_volume", "<u8"), ("spread", "<i4"), ("real_volume", "<u8")])


def _fetcher(tmp_path):
    f = MT5CandleFetcher.__new__(MT5CandleFetcher)
    f._cfg = MT5FetcherConfig(symbol="XAUUSD", timeframe="M15", start_date="2024-11-01",
                              end_date="2024-11-02", output_dir=tmp_path, out_name="XAUUSD")
    return f


def test_spread_column_is_written_after_volume(tmp_path):
    f = _fetcher(tmp_path)
    path = f._write_csv(f._rows_from_rates(_RATES, digits=2, window=None))
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["timestamp", "open", "high", "low", "close", "volume", "spread"]
    assert rows[1] == ["2024-11-01 01:00:00", "2743.83", "2747.69", "2743.57", "2747.17", "710", "5"]
    assert rows[2][-1] == "0"                     # a recorded zero spread stays zero
    assert len(rows) == 3                         # the duplicate bar was dropped


def test_window_filter_keeps_spread(tmp_path):
    f = _fetcher(tmp_path)
    start = dt.datetime(2024, 11, 1, 1, 10, tzinfo=dt.timezone.utc)
    rows = f._rows_from_rates(_RATES, digits=2, window=(start, start + dt.timedelta(hours=1)))
    assert [r["spread"] for r in rows] == [0]

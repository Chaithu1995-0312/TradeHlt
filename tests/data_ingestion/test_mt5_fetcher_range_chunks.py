"""MT5CandleFetcher._range_rates: a span the terminal refuses in one call is fetched in pieces.

2026-11-26: the terminal returned (-2, 'Invalid params') for one XAUUSD M15 copy_rates_range
starting before ~2024-05 although the bar count was under maxbars. Synthetic fake terminal only.
"""
import datetime as dt

import numpy as np

from inout import mt5_candle_fetcher as mod
from inout.mt5_candle_fetcher import MT5CandleFetcher, MT5FetcherConfig

_DT = [("time", "<i8"), ("open", "<f8"), ("high", "<f8"), ("low", "<f8"), ("close", "<f8"),
       ("tick_volume", "<u8"), ("spread", "<i4"), ("real_volume", "<u8")]
UTC = dt.timezone.utc


class _FakeMT5:
    """Serves one bar per day at 00:00; refuses (returns None) any span longer than max_days."""

    def __init__(self, max_days):
        self.max_days, self.calls = max_days, []

    def copy_rates_range(self, symbol, tf, s, e):
        self.calls.append((s, e))
        if (e - s).days > self.max_days:
            return None
        days, d = [], s.replace(hour=0, minute=0, second=0, microsecond=0)
        while d <= e:                                    # inclusive end, like the terminal
            if d >= s:
                days.append((int(d.timestamp()), 1.0, 1.0, 1.0, 1.0, 1, 0, 0))
            d += dt.timedelta(days=1)
        return np.array(days, dtype=_DT)


def _fetcher(tmp_path, start, end):
    f = MT5CandleFetcher.__new__(MT5CandleFetcher)
    f._cfg = MT5FetcherConfig(symbol="XAUUSD", timeframe="M15", start_date=start, end_date=end,
                              output_dir=tmp_path, out_name="XAUUSD")
    f._tf_const = 15
    return f


def test_one_call_used_when_served(tmp_path, monkeypatch):
    fake = _FakeMT5(max_days=10_000)
    monkeypatch.setattr(mod, "mt5", fake)
    s, e = dt.datetime(2023, 1, 1, tzinfo=UTC), dt.datetime(2026, 1, 1, tzinfo=UTC)
    rates = _fetcher(tmp_path, "2023-01-01", "2026-01-01")._range_rates(s, e)
    assert len(fake.calls) == 1 and len(rates) == (e - s).days + 1


def test_refused_span_is_joined_from_pieces_without_loss_or_duplicates(tmp_path, monkeypatch):
    fake = _FakeMT5(max_days=400)
    monkeypatch.setattr(mod, "mt5", fake)
    s, e = dt.datetime(2023, 5, 1, tzinfo=UTC), dt.datetime(2026, 11, 21, tzinfo=UTC)
    f = _fetcher(tmp_path, "2023-05-01", "2026-11-21")
    rows = f._rows_from_rates(f._range_rates(s, e), digits=2, window=(s, e))
    assert len(fake.calls) > 1
    assert [r["_dt"] for r in rows] == [s + dt.timedelta(days=i) for i in range((e - s).days)]


def test_every_piece_refused_returns_empty(tmp_path, monkeypatch):
    fake = _FakeMT5(max_days=-1)
    monkeypatch.setattr(mod, "mt5", fake)
    s, e = dt.datetime(2023, 5, 1, tzinfo=UTC), dt.datetime(2024, 5, 1, tzinfo=UTC)
    assert _fetcher(tmp_path, "2023-05-01", "2024-05-01")._range_rates(s, e) is None

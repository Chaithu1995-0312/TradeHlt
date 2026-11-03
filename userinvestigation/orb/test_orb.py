"""Rule checks for userinvestigation/orb/orb.py (synthetic bars)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import orb  # noqa: E402


def day_frame(utc_start, closes, highs=None, lows=None):
    """M15 bars from utc_start; open = previous close."""
    ts = pd.date_range(utc_start, periods=len(closes), freq="15min", tz="UTC")
    highs = highs or [c + 0.5 for c in closes]
    lows = lows or [c - 0.5 for c in closes]
    opens = [closes[0]] + closes[:-1]
    return pd.DataFrame({"timestamp": ts.tz_localize(None), "open": opens, "high": highs,
                         "low": lows, "close": closes, "volume": 1})


def test_winter_long_breakout_uses_london_0800_range():
    # January: London = UTC. Bars from 08:00 UTC: 4 OR bars, then breakout above.
    closes = [100, 101, 100, 101,  101, 103, 104]
    f = day_frame("2026-01-15 08:00", closes)
    s = orb.find_setups(f)
    assert len(s) == 1
    st = s[0]
    assert (st.or_high, st.or_low) == (101.5, 99.5)
    assert st.direction == "long" and st.entry_idx == 5 and st.entry == 103 and st.stop == 99.5


def test_summer_range_starts_0700_utc():
    # July: London = UTC+1, so London 08:00 = 07:00 UTC.
    closes = [100, 101, 100, 101,  99, 98]
    f = day_frame("2026-07-15 07:00", closes)
    st = orb.find_setups(f)[0]
    # close 99 < range low 99.5: the first window bar already breaks
    assert st.direction == "short" and st.entry_idx == 4 and st.entry == 99 and st.stop == 101.5


def test_first_break_only_and_missing_range_bar_skips_day():
    closes = [100, 101, 100, 101,  103, 95, 110]
    assert len(orb.find_setups(day_frame("2026-01-15 08:00", closes))) == 1
    f = day_frame("2026-01-15 08:00", closes).drop(index=2).reset_index(drop=True)
    assert orb.find_setups(f) == []


def test_walk_is_tp2_final():
    bars = [orb.Bar(high=h, low=l, close=c, open=o, index=i) for i, (o, h, l, c) in enumerate(
        [(100, 100, 100, 100), (100, 105.5, 99, 104), (104, 104, 94, 94.5)])]
    w = orb.walk(100.0, "long", 5.0, bars, 0)      # touches 1R then returns to the stop
    assert w["rr_gross"] == pytest.approx(-1.0)

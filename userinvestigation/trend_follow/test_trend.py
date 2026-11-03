"""Unit floor for the trend-following study (PREREG.md). Run: venv\\Scripts\\python.exe -m pytest userinvestigation/trend_follow -q"""
import sys
from collections import namedtuple
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
sys.path.insert(0, str(HERE))
import trend as tr  # noqa: E402

B = namedtuple("B", "high low close open index")


def _df(highs, lows, closes):
    n = len(closes)
    return pd.DataFrame(dict(high=highs, low=lows, close=closes, m15_pos=[k * 2 + 1 for k in range(n)]))


def test_breakout_uses_previous_candles_only_and_is_fresh():
    highs = [10.0] * 21 + [12.0, 13.0, 9.0]
    lows = [9.0] * 21 + [9.5, 9.5, 8.0]
    closes = [9.5] * 21 + [11.0, 12.5, 8.5]
    sig = tr.signals(_df(highs, lows, closes))
    # row 21 breaks 10.0 (prior max) -> long; row 22 is still a breakout -> not fresh; row 23 closes below 9.0 -> short
    assert sig == [(21, "long"), (23, "short")]


def test_exit_b_stop_is_checked_on_children_before_the_channel():
    n = 15
    df = _df([10.0] * n, [9.0] * n, [9.5] * n)
    bars = [B(10.0, 9.4, 9.5, 9.5, k) for k in range(2 * n + 2)]
    bars[24] = B(10.0, 8.0, 9.5, 9.5, 24)               # child of row 12 pierces a long stop at 8.5
    px, held, kind = tr.walk_b(11, "long", 9.5, 8.5, df, bars)
    assert (px, kind) == (8.5, "SL_HIT") and held == 24 - df.m15_pos.iat[11]


def test_exit_b_channel_exit_at_close():
    n = 15
    closes = [9.5] * 13 + [8.9, 9.5]
    df = _df([10.0] * n, [9.0] * n, closes)
    bars = [B(10.0, 9.2, 9.5, 9.5, k) for k in range(2 * n + 2)]
    px, held, kind = tr.walk_b(11, "long", 9.5, 7.0, df, bars)
    assert (px, kind) == (8.9, "CHANNEL")


def test_funding_and_cost_reduce_r():
    lots = 1.0
    full = tr.net_r(2.0, 50000.0, 1000.0, lots, 0.0, 0, 84000.0, 84.0)
    paid = tr.net_r(2.0, 50000.0, 1000.0, lots, 110.0, 96 * 3, 84000.0, 84.0)
    assert full == pytest.approx(2.0) and paid < full


def test_random_direction_is_deterministic():
    a = tr.random_direction([1.0, -1.0, 2.0], [-1.0, 1.0, -1.0], 7, draws=20)
    assert a == tr.random_direction([1.0, -1.0, 2.0], [-1.0, 1.0, -1.0], 7, draws=20)

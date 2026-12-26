"""Hand-worked cases with exact expected numbers (2026-12-26, owner: "Add 2 to 4 after parity").

Each case below was worked out by hand from the rule as written in
docs/architecture/execution_state_equation.md (Card 1, Card 11) and is frozen here. Where a case uses
real gold prices they are the MT5 IC Markets bars in
docs/analysis/evidence/tradingview-replay-day1-2026-10-12/ and the TradingView bars in
docs/analysis/evidence/tradingview-2026-10-12/candle-comparison.csv (see the chart parity README).
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from config_layer.crt_engine_v2 import Candle, Direction, RangeDetector
from config_layer.m15_structural_range import from_child_window
from config_layer.parent_crt import ParentCRTTrack
from config_layer.state_identity import CRTState
from features.parent_candle import ParentCandleBuilder
from tests.test_crt_constructor import _engine

_T = datetime(2026, 7, 7, 1, 0)


def _c(i, o, h, l, c, minutes=15, t0=_T):
    return Candle(timestamp=t0 + timedelta(minutes=minutes * i), open=o, high=h, low=l, close=c, index=i)


def _atr(candles, period):
    return RangeDetector(None).compute_atr(candles, period)


# ── ATR (FM-040): simple mean of the last `period` true ranges, current bar included ───────────
#
#   bar  O    H    L    C     TR = max(H-L, |H-prevC|, |L-prevC|)
#   0   100  102   99  101    (no previous close: no TR)
#   1   101  104  100  103    max(4, 3, 1)   = 4
#   2   103  103   97   98    max(6, 0, 6)   = 6
#   3    98  110   98  109    max(12, 12, 0) = 12
#   4   109  109  105  106    max(4, 0, 4)   = 4
BARS = [_c(0, 100, 102, 99, 101), _c(1, 101, 104, 100, 103), _c(2, 103, 103, 97, 98),
        _c(3, 98, 110, 98, 109), _c(4, 109, 109, 105, 106)]


def test_atr_full_window_is_the_mean_of_the_last_trs():
    assert _atr(BARS, 3) == pytest.approx((6 + 12 + 4) / 3)       # 7.333...
    assert _atr(BARS, 4) == pytest.approx((4 + 6 + 12 + 4) / 4)   # 6.5


def test_atr_gap_uses_the_previous_close():
    # a bar opening at 120 after a close of 100, range 119..121: TR = |121 - 100| = 21, not 2
    gap = [_c(0, 100, 101, 99, 100), _c(1, 120, 121, 119, 120)]
    assert _atr(gap, 14) == pytest.approx(21.0)


def test_atr_warm_up_averages_what_exists_and_is_zero_before_two_bars():
    assert _atr(BARS[:1], 14) == 0.0
    assert _atr(BARS[:3], 14) == pytest.approx((4 + 6) / 2)


# ── 15-minute sweep range and sweep (Card 1) ───────────────────────────────────────────────────

def test_range_is_max_high_min_low_and_midpoint():
    r = from_child_window(BARS, "HTF-1")
    assert (r.h_ref, r.l_ref, r.equilibrium, r.child_count) == (110, 97, 103.5, 5)


@pytest.mark.parametrize("bar, expected", [
    ((109, 110.5, 108, 109.9), (Direction.SHORT, 110.5)),   # high above 110, close back below
    ((109, 110.0, 108, 109.0), None),                        # equal high: not beyond the range
    ((109, 110.5, 108, 110.0), None),                        # close exactly at the high: not back inside
    ((98, 99, 96.5, 97.2), (Direction.LONG, 96.5)),          # low below 97, close back above
    ((100, 111, 96, 105), None),                             # both sides: no sweep (C1.4)
])
def test_sweep_of_the_range(bar, expected):
    rng = from_child_window(BARS, "HTF-1")
    o, h, l, c = bar
    ev = RangeDetector(None).detect_sweep(_c(5, o, h, l, c), rng, None, 5)
    if expected is None:
        assert ev is None
    else:
        assert (ev.direction, ev.price) == expected


def test_reset_range_from_the_closed_h4_uses_its_own_high_and_low():
    """16 bars of the previous H4 (high 120 on its first bar, low 80 on its second), then the first
    bar of the next H4. Today's reset: last 14 bars including this one -> 103 / 97. With the switch:
    the closed H4 -> 120 / 80."""
    window = [_c(0, 100, 120, 99, 100), _c(1, 100, 101, 80, 100)] + [_c(i, 100, 101, 99, 100) for i in range(2, 16)]
    for flag, expected in ((False, (103, 97)), (True, (120, 80))):
        engine = _engine()
        engine.initialise_range(window, "HTF-1", "LONDON")
        engine._reset_range_from_parent = flag
        engine._closed_parent_window = list(window) if flag else []
        engine.process_candle(_c(16, 100, 103, 97, 100), "HTF-2", bar_features=None)
        assert (engine.state.active_range.h_ref, engine.state.active_range.l_ref) == expected


# ── H4 / D1 CRT labels and bias (Card 11) on real gold candles ─────────────────────────────────

def _d(day, o, h, l, c):
    return Candle(timestamp=datetime(2026, 7, day), open=o, high=h, low=l, close=c)


MT5_D1 = [_d(13, 4099.36, 4103.68, 3986.59, 4000.77),      # C1
          _d(14, 4010.02, 4103.52, 3983.61, 4052.72),      # low 3983.61 < 3986.59, close back above, high under 4103.68
          _d(15, 4053.56, 4081.45, 4017.41, 4060.32)]      # bullish, close 4060.32 > sweep 3983.61
TV_D1 = [_d(13, 4090.98, 4094.82, 3986.58, 4001.185),
         _d(14, 4001.64, 4104.05, 3983.545, 4052.775),     # takes both 4094.82 and 3986.58: no sweep
         _d(15, 4053.215, 4081.52, 4017.475, 4060.695)]


def _run(candles, **kw):
    t, out = ParentCRTTrack(**kw), []
    for c in candles:
        t.on_parent_close(c)
        out.append((t.state, t.sweep.direction if t.sweep else None, t.sweep.price if t.sweep else None, t.bias))
    return out


def test_d1_mt5_gold_july_13_to_15():
    assert _run(MT5_D1) == [
        (CRTState.RANGE_C1, None, None, Direction.NONE),
        (CRTState.MANIPULATION_C2, Direction.LONG, 3983.61, Direction.NONE),
        (CRTState.DISTRIBUTION_C3, Direction.LONG, 3983.61, Direction.LONG),
    ]
    assert _run(MT5_D1, bias_start="c2_close")[1][3] == Direction.LONG


def test_d1_tradingview_gold_july_13_to_15():
    states = [s for s, *_ in _run(TV_D1)]
    assert states == [CRTState.RANGE_C1, CRTState.RANGE_C1, CRTState.RANGE_C1]


def test_h4_gold_july_9_a_sweep_that_hinges_on_cents():
    """H4 2026-07-09 16:00 then 20:00. MT5: high 4138.06 then 4138.05, no sweep. TradingView:
    4138.035 then 4138.06, the second is 2.5 cents beyond, closes 4123.79 back below: C2 SHORT."""
    t0 = datetime(2026, 7, 9, 16)
    mt5 = [Candle(t0, 4107.76, 4138.06, 4106.85, 4128.04), Candle(t0 + timedelta(hours=4), 4128.02, 4138.05, 4118.89, 4123.57)]
    tv = [Candle(t0, 4107.665, 4138.035, 4106.875, 4128.155), Candle(t0 + timedelta(hours=4), 4128.115, 4138.06, 4118.91, 4123.79)]
    assert _run(mt5)[1][0] == CRTState.RANGE_C1
    assert _run(tv)[1][:3] == (CRTState.MANIPULATION_C2, Direction.SHORT, 4138.06)


# ── H4 aggregation ──────────────────────────────────────────────────────────────────────────────

def test_h4_candle_from_its_15_minute_bars():
    """First H4 of the day: the 00:00-01:00 break has no bars, so 01:00..03:45 (12 bars) make it.
    open = first open, high = max, low = min, close = last close."""
    day = datetime(2026, 7, 7)
    kids = [Candle(day.replace(hour=1) + timedelta(minutes=15 * i), 100 + i, 101 + i, 99 + i, 100.5 + i) for i in range(12)]
    b = ParentCandleBuilder("H4")
    for k in kids:
        b.push(k)
    assert b.push(Candle(day.replace(hour=4), 1, 1, 1, 1)) is True
    p = b.parent_candle
    assert (p.timestamp, p.open, p.high, p.low, p.close) == (day, 100, 112, 99, 111.5)

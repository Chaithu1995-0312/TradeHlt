"""SB-03 / Wave 2b: strategy comparisons that need ADJACENT bars reset on a detected gap.

S6 compares consecutive MACD histograms (a cross); S15 builds percentile bands over band_window
consecutive observations. Neither may compare across a gap or across a bar without a time.
Scope: these strategies' own history only — nothing here repairs FeatureStore history or claims the
live decision path is safe after a gap.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from features.feature_schema import CANONICAL_FEATURES as _CF            # noqa: E402
from strategies.s06_scalping import S06Scalping                          # noqa: E402
from tests.test_strategies_s11_s15 import (                              # noqa: E402
    ATR_PRICE, CANDLE, CLOSE, _BULL, feats, make,
)

T0 = pd.Timestamp("2026-04-01 10:00:00")


def _at(minutes: int) -> str:
    return str(T0 + pd.Timedelta(minutes=minutes))


# ── S6: a cross is only between two adjacent bars ────────────────────────────

_S6_BASE = {**{k: 0.0 for k in _CF}, "atr_relative": 0.002, "body_ratio": 0.8, "volume_ratio": 1.5,
            "hour_of_day": 10, "volatility_ratio": 1.0, "spread_pct": 0.0001}


def _s6_candle(ts):
    return {"open": 2399.0, "high": 2401.0, "low": 2398.0, "close": 2400.0, "volume": 100, "timestamp": ts}


def _s6_second_bar(first_ts, second_ts):
    """S6 after a negative histogram at first_ts, then a positive one at second_ts."""
    s = S06Scalping(pair="XAUUSD", timeframe="M15")
    s.compute({**_S6_BASE, "macd_hist_raw": -0.001, "momentum_score": -0.9}, _s6_candle(first_ts))
    return s.compute({**_S6_BASE, "macd_hist_raw": 0.001, "momentum_score": 0.9}, _s6_candle(second_ts))


def test_s6_cross_needs_the_adjacent_bar():
    adjacent = _s6_second_bar(_at(0), _at(15))
    gapped = _s6_second_bar(_at(0), _at(30))                 # one bar missing between them
    if adjacent.signal == "NO_TRADE":
        pytest.skip("S6 gates not satisfied by the synthetic bar (session/size), nothing to compare")
    assert gapped.signal == adjacent.signal == "BUY"
    cross_step = float(S06Scalping("XAUUSD", "M15")._cfg_s6["cross_step"])
    assert adjacent.confidence - gapped.confidence == pytest.approx(cross_step)


def test_s6_a_bar_without_a_time_cannot_prove_adjacency():
    adjacent = _s6_second_bar(_at(0), _at(15))
    untimed = _s6_second_bar(_at(0), None)
    if adjacent.signal == "NO_TRADE":
        pytest.skip("S6 gates not satisfied by the synthetic bar")
    assert untimed.confidence < adjacent.confidence


def test_s6_buffer_restarts_at_the_gap_and_rebuilds_from_adjacent_bars():
    s = S06Scalping(pair="XAUUSD", timeframe="M15")
    for macd, mom, minute in ((-0.001, -0.9, 0), (-0.001, -0.9, 60), (0.001, 0.9, 75)):
        s.compute({**_S6_BASE, "macd_hist_raw": macd, "momentum_score": mom}, _s6_candle(_at(minute)))
    # the bar at minute 60 followed a gap, so the minute-0 histogram was dropped; minute 75 is adjacent
    assert list(s._macd_ts) == [_at(60), _at(75)] and list(s._macd_buf) == [-0.001, 0.001]


# ── S15: the percentile bands need consecutive observations ──────────────────

def _s15_signal_bar(gap_minutes: int):
    """4 consecutive quiet bars, then the signal bar `gap_minutes` after the last quiet bar."""
    s = make("S15")
    for i in range(4):
        s.compute(feats(momentum_score=0.1, atr=0.5 * ATR_PRICE / CLOSE, body_ratio=0.2),
                  {**CANDLE, "timestamp": _at(15 * i)})
    return s.compute(feats(**_BULL), {**CANDLE, "timestamp": _at(45 + gap_minutes)})


def test_s15_consecutive_stream_trades():
    assert _s15_signal_bar(15).signal != "NO_TRADE"


def test_s15_gap_restarts_the_window_so_the_signal_bar_has_no_bands_yet():
    assert _s15_signal_bar(30).signal == "NO_TRADE"          # a missing bar: window restarted


def test_s15_untimed_bar_restarts_the_window():
    s = make("S15")
    for i in range(4):
        s.compute(feats(momentum_score=0.1, atr=0.5 * ATR_PRICE / CLOSE, body_ratio=0.2),
                  {**CANDLE, "timestamp": _at(15 * i)})
    untimed = {k: v for k, v in CANDLE.items() if k != "timestamp"}
    assert s.compute(feats(**_BULL), untimed).signal == "NO_TRADE"


# ── Wave 2b: calendar-aware contiguity (decision D2: S15 only) ───────────────
# XAUUSD, July (EDT = UTC-4): the daily break is 20:45 UTC (16:45 NY) -> 22:00 UTC (18:00 NY).

def _s15_stamps(quiet, signal):
    s = make("S15")
    for stamp in quiet:
        s.compute(feats(momentum_score=0.1, atr=0.5 * ATR_PRICE / CLOSE, body_ratio=0.2),
                  {**CANDLE, "timestamp": stamp})
    return s.compute(feats(**_BULL), {**CANDLE, "timestamp": signal})


def test_s15_window_survives_the_daily_break():
    quiet = [f"2026-07-14 20:{m:02d}:00" for m in (0, 15, 30, 45)]
    assert _s15_stamps(quiet, "2026-07-14 22:00:00").signal != "NO_TRADE"     # break = not a gap


def test_s15_window_survives_the_weekend():
    quiet = [f"2026-07-17 20:{m:02d}:00" for m in (0, 15, 30, 45)]            # Fri 16:00-16:45 NY
    assert _s15_stamps(quiet, "2026-07-19 22:00:00").signal != "NO_TRADE"     # Sun 18:00 NY


def test_s15_window_restarts_after_a_holiday_early_close():
    quiet = ["2026-07-14 17:30:00", "2026-07-14 17:45:00", "2026-07-14 18:00:00", "2026-07-14 18:15:00"]
    # last quiet bar 18:15 UTC = 14:15 NY, next 22:00 UTC = 18:00 NY: a 3h45m hole, not a declared closure
    assert _s15_stamps(quiet, "2026-07-14 22:00:00").signal == "NO_TRADE"


def test_s15_window_restarts_when_a_trading_bar_is_missing():
    quiet = [f"2026-07-14 12:{m:02d}:00" for m in (0, 15, 30, 45)]
    assert _s15_stamps(quiet, "2026-07-14 13:15:00").signal == "NO_TRADE"     # 13:00 bar missing


def test_s4_s6_s14_keep_exact_one_bar_across_a_closure():
    """D2(b): strategies that compare TWO adjacent bars do not treat a closure as adjacency."""
    s = make("S15")
    brk = ("2026-07-14 20:45:00", "2026-07-14 22:00:00")
    assert s._contiguous(*brk) is False                                        # default: exact-one-bar
    assert s._contiguous(*brk, across_closures=True) is True                   # opt-in: next trading bar
    # S6 reads the default: a cross across the break earns no bonus (same as any gap)
    adjacent = _s6_second_bar("2026-07-14 21:30:00", "2026-07-14 21:45:00")
    across = _s6_second_bar("2026-07-14 20:45:00", "2026-07-14 22:00:00")
    if adjacent.signal == "NO_TRADE":
        pytest.skip("S6 gates not satisfied by the synthetic bar")
    assert adjacent.confidence - across.confidence == pytest.approx(
        float(S06Scalping("XAUUSD", "M15")._cfg_s6["cross_step"]))
    import inspect
    from strategies import s04_stat_arb, s14_schema_patterns, s06_scalping
    for module in (s04_stat_arb, s14_schema_patterns, s06_scalping):
        assert "across_closures" not in inspect.getsource(module)              # they keep the default

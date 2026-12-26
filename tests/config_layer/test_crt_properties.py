"""Rules that must hold for any candles, checked on seeded random candles, plus edge cases
(2026-12-26, owner: "Add 2 to 4 after parity").

Random streams are generated with a fixed seed so a failure always reproduces. Edge cases: missing
bars, weekends, the daily break, equal highs and lows, the US daylight-saving change, and warm-up.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

import pytest

from config_layer.crt_engine_v2 import Candle, Direction, RangeDetector
from config_layer.m15_structural_range import from_child_window
from config_layer.parent_crt import ParentCRTTrack
from config_layer.state_identity import CRTState
from data_ingestion.clock_contract import ClockNormalizationError
from features.market_calendar import calendar_for_instrument
from features.parent_candle import ParentCandleBuilder
from runtime.crt_bar_driver import HTFBuilder
from tests.test_crt_constructor import _engine

SEEDS = range(25)
_MONDAY = datetime(2026, 7, 6)


def _walk(rng: random.Random, n: int, start: float = 4000.0) -> list[tuple]:
    """n random OHLC tuples that respect low <= open, close <= high."""
    out, price = [], start
    for _ in range(n):
        o = price + rng.uniform(-3, 3)
        c = o + rng.gauss(0, 4)
        h = max(o, c) + abs(rng.gauss(0, 2)) * rng.choice((0, 1, 1))   # sometimes no upper wick
        l = min(o, c) - abs(rng.gauss(0, 2)) * rng.choice((0, 1, 1))
        out.append((round(o, 2), round(h, 2), round(l, 2), round(c, 2)))
        price = c
    return out


def _trading_wall_times(start: datetime, days: int, drop: float, rng: random.Random) -> list[datetime]:
    """Wall-clock M15 opens on trading time only: Mon-Fri, 01:00-23:45 (00:00-01:00 is the daily
    break); a share `drop` of bars is removed at random (data holes)."""
    out, t = [], start
    while t < start + timedelta(days=days):
        if t.weekday() < 5 and t.hour >= 1 and rng.random() >= drop:
            out.append(t)
        t += timedelta(minutes=15)
    return out


def _stream(seed: int, days: int = 10, drop: float = 0.1) -> list[Candle]:
    rng = random.Random(seed)
    times = _trading_wall_times(_MONDAY, days, drop, rng)
    return [Candle(timestamp=t, open=o, high=h, low=l, close=c, index=i)
            for i, (t, (o, h, l, c)) in enumerate(zip(times, _walk(rng, len(times))))]


def _parents(children, rule, calendar=None):
    b = ParentCandleBuilder(rule, keep=100_000, calendar=calendar)
    for c in children:
        b.push(c)
    return b.parent_history


# ── candles ─────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("seed", SEEDS)
def test_parent_candles_hold_their_children(seed):
    kids = _stream(seed)
    for rule in ("H1", "H4", "D1", "W1"):
        for p in _parents(kids, rule):
            assert p.low <= min(p.open, p.close) <= max(p.open, p.close) <= p.high
            inside = [k for k in kids if p.timestamp <= k.timestamp and k.timestamp < p.timestamp + _span(rule, p)]
            assert inside, (rule, p.timestamp)
            assert (p.open, p.close) == (inside[0].open, inside[-1].close)
            assert (p.high, p.low) == (max(k.high for k in inside), min(k.low for k in inside))


def _span(rule, p):
    return {"H1": timedelta(hours=1), "H4": timedelta(hours=4), "D1": timedelta(days=1),
            "W1": timedelta(days=7 - p.timestamp.weekday())}[rule]


@pytest.mark.parametrize("seed", SEEDS)
def test_h4_from_h1_equals_h4_from_m15(seed):
    kids = _stream(seed)
    via_h1 = {p.timestamp: (p.open, p.high, p.low, p.close) for p in _parents(_parents(kids, "H1"), "H4")}
    direct = {p.timestamp: (p.open, p.high, p.low, p.close) for p in _parents(kids, "H4")}
    assert via_h1 and all(direct[k] == v for k, v in via_h1.items())


@pytest.mark.parametrize("seed", SEEDS)
def test_h4_grid_and_weekend(seed):
    """H4 parents start on 00/04/08/12/16/20 wall, never on a Saturday or Sunday, and the Friday
    20:00 H4 closes only when Monday's first bar arrives."""
    kids = _stream(seed, days=12, drop=0.0)
    h4 = _parents(kids, "H4")
    assert all(p.timestamp.hour % 4 == 0 and p.timestamp.minute == 0 for p in h4)
    assert all(p.timestamp.weekday() < 5 for p in h4)
    assert any(p.timestamp.weekday() == 4 and p.timestamp.hour == 20 for p in h4)


def test_first_h4_of_the_day_starts_at_the_daily_break():
    """The 00:00 H4 holds 01:00..03:45 (12 bars), because 00:00-01:00 is the daily break."""
    kids = _stream(1, days=2, drop=0.0)
    first = _parents(kids, "H4")[0]
    inside = [k for k in kids if first.timestamp <= k.timestamp < first.timestamp + timedelta(hours=4)]
    assert first.timestamp.hour == 0 and len(inside) == 12 and inside[0].timestamp.hour == 1


def test_daylight_saving_change_moves_the_utc_grid_not_the_market_day():
    """Canonical UTC bars with the gold calendar: the trading day starts 17:00 New York, which is
    21:00 UTC before 2026-11-01 and 22:00 UTC after. The change falls in the weekend closure."""
    cal = calendar_for_instrument("XAUUSD")
    rng = random.Random(7)
    walls = _trading_wall_times(datetime(2026, 10, 26), 12, 0.0, rng)
    kids = [Candle(timestamp=cal.to_utc(w), open=1.0, high=2.0, low=0.5, close=1.5) for w in walls]
    d1 = _parents(kids, "D1", cal)
    before = {p.timestamp.hour for p in d1 if p.timestamp < datetime(2026, 10, 31)}
    after = {p.timestamp.hour for p in d1 if p.timestamp > datetime(2026, 11, 2)}
    assert before == {21} and after == {22}
    h4 = _parents(kids, "H4", cal)
    assert {p.timestamp.hour for p in h4 if p.timestamp < datetime(2026, 10, 31)} == {1, 5, 9, 13, 17, 21}
    assert {p.timestamp.hour for p in h4 if p.timestamp > datetime(2026, 11, 2)} == {2, 6, 10, 14, 18, 22}


def test_a_bar_inside_the_repeated_hour_fails_closed():
    """A bar in the ambiguous New York hour (Sunday 01:00-02:00 on the fall-back day; the market is
    closed then) is refused, never put in a guessed period."""
    cal = calendar_for_instrument("XAUUSD")
    b = ParentCandleBuilder("H4", calendar=cal)
    # 05:30 UTC = 01:30 New York (daylight time), in the H4 that starts at the repeated 01:00
    b.push(Candle(timestamp=datetime(2026, 11, 1, 5, 30), open=1, high=1, low=1, close=1))
    with pytest.raises(ClockNormalizationError):       # closing that H4 needs its start in UTC
        b.push(Candle(timestamp=datetime(2026, 11, 1, 10, 30), open=1, high=1, low=1, close=1))


# ── ATR ─────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("seed", SEEDS)
def test_atr_is_non_negative_and_bounded_by_the_true_ranges(seed):
    kids = _stream(seed, days=3)
    det = RangeDetector(None)
    for i in range(len(kids)):
        window = kids[max(0, i - 14):i + 1]
        atr = det.compute_atr(window, 14)
        trs = [max(b.high - b.low, abs(b.high - a.close), abs(b.low - a.close)) for a, b in zip(window, window[1:])]
        assert atr >= 0.0
        if trs:
            assert min(trs) - 1e-9 <= atr <= max(trs) + 1e-9
        else:
            assert atr == 0.0                                  # warm-up: one bar, no true range


def test_atr_of_flat_bars_is_zero():
    flat = [Candle(timestamp=_MONDAY + timedelta(minutes=15 * i), open=5, high=5, low=5, close=5) for i in range(20)]
    assert RangeDetector(None).compute_atr(flat, 14) == 0.0


# ── 15-minute sweep and range ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("seed", SEEDS)
def test_m15_sweep_takes_one_side_and_closes_back_inside(seed):
    rng = random.Random(seed)
    kids = _stream(seed, days=2)
    det = RangeDetector(None)
    for i in range(16, len(kids)):
        r = from_child_window(kids[i - 16:i], "HTF")
        c = kids[i]
        if rng.random() < 0.3:                                 # force equal highs / lows sometimes
            c = Candle(timestamp=c.timestamp, open=c.open, high=max(r.h_ref, c.open, c.close),
                       low=min(r.l_ref, c.open, c.close), close=c.close)
        ev = det.detect_sweep(c, r, None, i)
        if ev is None:
            continue
        if ev.direction == Direction.SHORT:
            assert c.high > r.h_ref and c.close < r.h_ref and ev.price == c.high
        else:
            assert c.low < r.l_ref and c.close > r.l_ref and ev.price == c.low
        assert not (c.high > r.h_ref and c.low < r.l_ref and c.close < r.h_ref and c.close > r.l_ref)
    equal = Candle(timestamp=_MONDAY, open=100, high=110, low=90, close=100)
    assert det.detect_sweep(equal, from_child_window([equal], "HTF"), None, 0) is None


@pytest.mark.parametrize("seed", SEEDS[:8])
def test_reset_range_with_the_switch_is_the_closed_h4_and_excludes_the_bar(seed):
    kids = _stream(seed, days=3, drop=0.05)
    htf = HTFBuilder(16, "XAUUSD", clock_basis="calendar", calendar_rule="H4")
    engine = _engine()
    engine._reset_range_from_parent = True
    for i, c in enumerate(kids):
        flipped = htf.push(c)
        if not flipped:
            continue
        window = htf.completed_window
        if engine.state.active_range is None:
            engine.initialise_range(window, htf.current_htf_id, "LONDON")
            continue
        engine._closed_parent_window = window
        engine.process_candle(c, htf.current_htf_id, bar_features=None)
        if engine.state.current_state in (CRTState.RANGE, CRTState.SWEEP):
            rng_ = engine.state.active_range
            assert (rng_.h_ref, rng_.l_ref) == (max(w.high for w in window), min(w.low for w in window))
            assert c not in window


# ── H4 CRT labels and bias ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("bias_start", ["c3_close", "c2_close"])
def test_parent_crt_rules_hold_on_random_candles(seed, bias_start):
    parents = _parents(_stream(seed, days=20), "H4")
    t = ParentCRTTrack(bias_start=bias_start)
    prev_state, prev_range, seen = None, None, set()
    for p in parents:
        state = t.on_parent_close(p)
        seen.add(state)
        if state == CRTState.MANIPULATION_C2:
            assert prev_state == CRTState.RANGE_C1
            took_high, took_low = p.high > prev_range.h_ref, p.low < prev_range.l_ref
            assert took_high != took_low                       # exactly one side of C1
            assert prev_range.l_ref < p.close < prev_range.h_ref   # closed back inside
            assert t.sweep.direction == (Direction.SHORT if took_high else Direction.LONG)
        if state == CRTState.DISTRIBUTION_C3:
            assert prev_state == CRTState.MANIPULATION_C2
            up = t.sweep.direction == Direction.LONG
            assert (p.close > p.open) if up else (p.close < p.open)
        if state == CRTState.RANGE_C1:
            assert (t.range.h_ref, t.range.l_ref) == (p.high, p.low)
        live = state == CRTState.DISTRIBUTION_C3 or (bias_start == "c2_close" and state == CRTState.MANIPULATION_C2)
        assert t.bias == (t.sweep.direction if live else Direction.NONE)
        prev_state, prev_range = state, t.range
    assert CRTState.MANIPULATION_C2 in seen                   # the random walk does reach the rules


def test_first_parent_is_c1_with_no_bias():
    t = ParentCRTTrack()
    assert t.on_parent_close(Candle(timestamp=_MONDAY, open=1, high=2, low=0, close=1)) == CRTState.RANGE_C1
    assert t.bias == Direction.NONE and t.sweep is None

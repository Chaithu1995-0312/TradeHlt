"""One walk authority: level_touches / touch_window / refine_with_prints / walk_prices.

Hand-computed paths. A LONG at 100 with risk 5 has 1R = 105, 2R = 110, stop (-1R) = 95.
"""
from __future__ import annotations

import ast
import inspect
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from execution.primitives.contracts import Signal
from execution.primitives.forward_walk import (
    AFTER_STOP, BEFORE_STOP, NO_STOP_LEVEL, NO_STOP_TOUCH, NOT_TOUCHED, SAME_BAR_AS_STOP,
    AdverseFill, forward_walk, horizon_excursion, level_touches, refine_with_prints,
    touch_window, walk_prices,
)

ROOT = Path(__file__).resolve().parents[2]


class B:
    def __init__(self, o, h, l, c, i):
        self.open, self.high, self.low, self.close, self.index = o, h, l, c, i


def _bars(rows, start=1):
    return [B(o, h, l, c, start + k) for k, (o, h, l, c) in enumerate(rows)]


def test_two_r_first_touch_bar_and_order_before_stop():
    bars = _bars([(100, 103, 99, 102), (102, 106, 101, 105), (105, 111, 104, 110)])
    t = level_touches("long", 100.0, 5.0, bars, (1.0, 2.0), entry_index=0)
    one, two = t.levels
    assert (one.bar, one.index, one.price) == (2, 2, 105.0)
    assert (two.bar, two.index, two.price) == (3, 3, 110.0)
    assert one.order == two.order == NO_STOP_TOUCH
    assert t.stop.bar is None and t.mfe == 11.0 and t.mae == -1.0


def test_same_bar_as_stop_is_flagged_not_ordered():
    bars = _bars([(100, 111, 94, 100)])  # reaches 2R and the stop in one bar
    two = level_touches("long", 100.0, 5.0, bars, (2.0,), entry_index=0).levels[0]
    assert two.bar == 1 and two.order == SAME_BAR_AS_STOP


def test_after_stop_and_before_stop():
    after = _bars([(100, 101, 94, 96), (96, 111, 95, 110)])
    t = level_touches("long", 100.0, 5.0, after, (2.0,), entry_index=0)
    assert t.levels[0].order == AFTER_STOP and t.stop.bar == 1
    before = _bars([(100, 111, 99, 110), (110, 110, 94, 95)])
    assert level_touches("long", 100.0, 5.0, before, (2.0,), entry_index=0).levels[0].order == BEFORE_STOP


def test_untouched_level_and_no_stop_level():
    bars = _bars([(100, 103, 99, 102)])
    t = level_touches("long", 100.0, 5.0, bars, (2.0,), entry_index=0)
    assert t.levels[0].bar is None and t.levels[0].order == NOT_TOUCHED
    t2 = level_touches("long", 100.0, 5.0, bars, (2.0,), entry_index=0, stop_r=None)
    assert t2.stop is None and t2.levels[0].order == NO_STOP_LEVEL


def test_short_symmetry_and_gap():
    bars = _bars([(100, 101, 97, 98), (89, 90, 88, 89)])  # bar 2 opens through 2R (90)
    t = level_touches("short", 100.0, 5.0, bars, (1.0, 2.0), entry_index=0)
    assert t.levels[0].bar == 2 and t.levels[0].gapped is True
    assert t.levels[1].bar == 2 and t.levels[1].gapped is True and t.levels[1].price == 90.0


def test_gapped_is_none_without_open():
    class NoOpen:
        def __init__(self, h, l, c, i):
            self.high, self.low, self.close, self.index = h, l, c, i
    t = level_touches("long", 100.0, 5.0, [NoOpen(111, 99, 110, 1)], (2.0,), entry_index=0)
    assert t.levels[0].bar == 1 and t.levels[0].gapped is None


def test_negative_level_and_horizon_cap():
    bars = _bars([(100, 101, 97, 98), (98, 99, 90, 91)])
    t = level_touches("long", 100.0, 5.0, bars, (-0.5,), entry_index=0, max_forward=1)
    assert t.levels[0].bar == 1 and t.bars_walked == 1


def test_lookahead_and_input_guards():
    with pytest.raises(ValueError, match="lookahead"):
        level_touches("long", 100.0, 5.0, _bars([(100, 101, 99, 100)], start=0), (1.0,), entry_index=0)
    with pytest.raises(ValueError, match="non-positive risk"):
        level_touches("long", 100.0, 0.0, [], (1.0,), entry_index=0)
    with pytest.raises(ValueError, match="bad direction"):
        level_touches("up", 100.0, 5.0, [], (1.0,), entry_index=0)
    with pytest.raises(ValueError, match="stop_r must be negative"):
        level_touches("long", 100.0, 5.0, [], (1.0,), entry_index=0, stop_r=0.5)


def test_horizon_excursion_is_a_view_over_level_touches():
    bars = _bars([(100, 103, 97, 101), (101, 106, 100, 105), (105, 111, 104, 110)])
    sig = Signal("X", datetime(2026, 1, 1), 0, "long", 100.0, 1.0, 2.0, 5.0)
    hz = horizon_excursion(sig, bars)
    t = level_touches("long", 100.0, 5.0, bars, (1.0, -0.5), entry_index=0, stop_r=None)
    assert hz["bars_to_first_1r"] == t.levels[0].bar == 2
    assert hz["reached_2r"] is True and hz["favorable_first"] is False  # -0.5R at bar 1


def test_touch_window_worked_example():
    # Entry at the 08:45 bar's close (09:00); bar 7 opens 10:30 and touches 2R.
    entry_t = datetime(2026, 1, 5, 9, 0)
    bar7_open = entry_t + 6 * timedelta(minutes=15)
    lo, hi = touch_window(entry_t, bar7_open, timedelta(minutes=15))
    assert (lo, hi) == (timedelta(minutes=90), timedelta(minutes=105))
    with pytest.raises(ValueError):
        touch_window(entry_t, entry_t - timedelta(minutes=15), timedelta(minutes=15))


def test_refine_with_prints():
    t0 = datetime(2026, 1, 5, 10, 30)
    prints = [(t0 + timedelta(seconds=s), p) for s, p in ((10, 109.0), (300, 110.0), (400, 111.0))]
    assert refine_with_prints(prints, "long", 110.0, t0, t0 + timedelta(minutes=15)) == t0 + timedelta(seconds=300)
    assert refine_with_prints(prints, "long", 112.0, t0, t0 + timedelta(minutes=15)) is None
    # adverse side of a long = prices at or below the level
    assert refine_with_prints(prints, "long", 109.0, t0, t0 + timedelta(minutes=15), favorable=False) == prints[0][0]


def test_walk_prices_matches_forward_walk_on_exact_levels():
    bars = _bars([(100, 103, 98, 102), (102, 106, 101, 105), (105, 107, 96, 97), (97, 98, 94, 95)])
    for em in ("intrabar_fixed", "trailing", "close_only"):
        sig = Signal("X", datetime(2026, 1, 1), 0, "long", 100.0, 1.0, 2.0, 4.0)
        a = forward_walk(sig, bars, exit_model=em)
        b = walk_prices("long", 100.0, 96.0, 108.0, bars, entry_index=0, exit_model=em).outcome
        assert (a.outcome, a.rr_achieved, a.duration_candles, a.mfe, a.mae, a.time_to_tp,
                a.time_to_failure) == (b.outcome, b.rr_achieved, b.duration_candles, b.mfe,
                                       b.mae, b.time_to_tp, b.time_to_failure)


def test_walk_prices_exit_price_stop_level_and_gap():
    bars = _bars([(100, 103, 99, 102), (93, 94, 92, 93)])  # bar 2 opens through the 95 stop
    w = walk_prices("long", 100.0, 95.0, 110.0, bars, entry_index=0,
                    adverse_fill=AdverseFill(0.0, True))
    assert w.outcome.outcome == "SL_HIT" and w.exit_price == 93.0 and w.gapped is True
    assert w.stop_level == 95.0
    w2 = walk_prices("long", 100.0, 95.0, 110.0, bars, entry_index=0)
    assert w2.exit_price == 95.0 and w2.gapped is False
    t = walk_prices("long", 100.0, 95.0, 110.0, bars[:1], entry_index=0)
    assert t.outcome.outcome == "TIMEOUT" and t.exit_price == 102.0
    with pytest.raises(ValueError):
        walk_prices("long", 100.0, 100.0, 110.0, bars, entry_index=0)


def test_trs08_outcome_carries_touches_only_when_asked():
    from semantics.trading.outcome import measure_outcome
    from semantics.trading.target import Target
    from semantics.types import Bias

    bars = _bars([(100, 103, 99, 102), (102, 106, 101, 105), (105, 111, 104, 110)])
    tgt = (Target("TRS-06", "pid-1", 1, 110.0, 1, 2.0, None, "reversal"),)
    kw = dict(walk="forward_walk", basis="gross", walk_params={}, entry=100.0, stop=95.0,
              targets=tgt, direction=Bias.LONG, future=bars, instrument="X",
              timestamp=datetime(2026, 1, 1), entry_index=0)
    plain = measure_outcome(**kw)
    timed = measure_outcome(**kw, touch_levels_r=(1.0, 2.0))
    assert plain.touches is None
    assert [lt.bar for lt in timed.touches.levels] == [2, 3]
    assert timed.parameterization_id == plain.parameterization_id   # not identity-bearing


# ── Production alignment (TP2-final since 2026-10-29: no TP1 event, stop first) ──────
def test_production_fill_rules():
    first = _bars([(100, 111, 99, 110)])
    assert level_touches("long", 100.0, 5.0, first, (2.0,), entry_index=0).levels[0].production_fill
    same = _bars([(100, 111, 94, 100)])     # stop first on a shared bar -> no fill
    assert not level_touches("long", 100.0, 5.0, same, (2.0,), entry_index=0).levels[0].production_fill
    after = _bars([(100, 101, 94, 96), (96, 111, 95, 110)])  # stopped before 2R
    assert not level_touches("long", 100.0, 5.0, after, (2.0,), entry_index=0).levels[0].production_fill
    # TP1 (1R) and 2R on the same bar: with no TP1 event production fills TP2 on that bar.
    both = _bars([(100, 111, 99, 110)])
    t = level_touches("long", 100.0, 5.0, both, (1.0, 2.0), entry_index=0)
    assert [lt.bar for lt in t.levels] == [1, 1] and t.levels[1].production_fill


def test_production_fill_bar_equals_tp2_final_walk():
    from execution.primitives.multi_tp_walk import multi_tp_walk

    paths = [
        [(100, 106, 99, 105), (105, 111, 104, 110)],          # TP1 then TP2
        [(100, 111, 99, 110)],                                 # TP1+TP2 same bar
        [(100, 106, 99, 105), (105, 106, 94, 95)],             # TP1 then original stop
        [(100, 101, 96, 97), (97, 98, 94, 95)],                # stop
        [(100, 101, 99, 100), (100, 102, 98, 101)],            # timeout
    ]
    for rows in paths:
        bars = _bars(rows)
        lt = level_touches("long", 100.0, 5.0, bars, (2.0,), entry_index=0).levels[0]
        mt = multi_tp_walk(100.0, "long", 95.0, 105.0, 110.0, bars, entry_index=0, partial_fraction=0.0)
        wp = walk_prices("long", 100.0, 95.0, 110.0, bars, entry_index=0).outcome
        assert lt.production_fill == (mt.exit_kind == "TP_HIT") == (wp.outcome == "TP_HIT"), rows
        if lt.production_fill:
            assert lt.bar == mt.duration_candles == wp.duration_candles, rows


def test_price_compare_matches_engine_at_a_float_tie():
    # Real XAUUSD bar (2024-05-22 slice, entry index 560): high == entry + 2*risk to the
    # cent, but high - entry < 2*risk by float noise. The engine compares prices (hi >= tp2).
    entry, risk = 2329.63, 2.7600000000000233
    bars = [B(2332.0, 2335.15, 2331.8, 2333.0, 1)]
    assert 2335.15 >= entry + 2 * risk and not (2335.15 - entry) >= 2 * risk
    assert level_touches("long", entry, risk, bars, (2.0,), entry_index=0).levels[0].bar == 1
    assert level_touches("long", entry, risk, bars, (2.0,), entry_index=0,
                         compare="excursion").levels[0].bar is None
    assert walk_prices("long", entry, entry - risk, entry + 2 * risk, bars,
                       entry_index=0).outcome.outcome == "TP_HIT"


# ── Guard: the migrated callers walk through the authority, not their own loop ───────
_MIGRATED = [
    ("src/replay/timing_reconstructor.py", "simulate_with_timing"),
    ("scripts/research/opportunity_scanner.py", "_simulate"),
    ("scripts/research/zone_x_o4_gap_study.py", "first_passage_stop_events"),
]


@pytest.mark.parametrize("rel,func", _MIGRATED)
def test_migrated_walks_call_the_authority(rel, func):
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == func)
    called = {n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert "walk_prices" in called, f"{rel}:{func} must walk through forward_walk.walk_prices"
    loops = [n for n in ast.walk(fn) if isinstance(n, (ast.For, ast.While))]
    assert not any(isinstance(n, ast.While) for n in loops)
    for n in loops:  # only one-line list building over bars is allowed, no bar-by-bar exit logic
        body_src = ast.unparse(n)
        assert "sl_hit" not in body_src and "tp_hit" not in body_src and "trail_stop" not in body_src

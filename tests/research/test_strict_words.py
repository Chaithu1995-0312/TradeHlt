"""One hand-made chart per word where the market meaning, the rule text and the formula agree (FM-360 to FM-367).

Each test also shows the older word on the same candles, so the fault that was fixed stays visible.
Policy: docs/governance/FM_NAME_DEFINITION_POLICY.md.
"""
from types import SimpleNamespace

import numpy as np
import pytest

from features.causal_structure import causal_structure_series
from features.feature_pipeline import SWEEP_E01_LIFECYCLE
from features.registry import load_ontology
from features.smc.raw_distance import eqh_distance_direct_atr, eql_distance_direct_atr, fvg_distance_direct_atr
from features.structure_events import level_retest, structure_break_events
from research import strict_words as words
from tests.test_e01_sweep_semantics import _structure_stage
from tests.test_fc1a_swing_causal import _synthetic

NOISE = 0.1                                          # eqh_eql_tolerance_atr of the active config
UP_BREAK = [5, 6, 10, 8, 7]                          # leaves a known swing high at 10.2


def chart(closes, highs=(), lows=()):
    """Candles 0.4 tall around the close, ATR 1, plus the swing columns and older words TradeHlt computes."""
    c = np.array(closes, dtype=float)
    h, l = c + 0.2, c - 0.2
    for i, price in dict(highs).items():
        h[i] = price
    for i, price in dict(lows).items():
        l[i] = price
    old = causal_structure_series(h, l, c, np.ones(len(c)), k=2, double_sweep_window=5,
                                  sweep_semantics=SWEEP_E01_LIFECYCLE)
    swings = [old[k] for k in ("swing_high", "swing_low", "_last_swing_high_price", "_last_swing_low_price")]
    window = [SimpleNamespace(index=i, open=c[i], high=h[i], low=l[i], close=c[i]) for i in range(len(c))]
    return SimpleNamespace(h=h, l=l, c=c, atr=np.ones(len(c)), old=old, swings=swings, window=window)


def test_a_level_breaks_once():
    x = chart(UP_BREAK + [11, 9, 11.5, 9.5, 8.5, 13])
    event, level = words.level_break_first_close(x.c, *x.swings)
    assert np.flatnonzero(event).tolist() == [5, 10] and level[[5, 10]].tolist() == [10.2, 11.7]
    assert np.flatnonzero(x.old["break_of_structure"]).tolist() == [7, 10]     # 7 is the 10.2 level again
    assert np.flatnonzero(words.break_of_structure_first_close(event)).tolist() == [10]


def retests(x):
    event, level = words.level_break_first_close(x.c, *x.swings)
    return words.level_retest_touch(x.h, x.l, x.c, x.atr, event, level, lookback=10, noise_atr=NOISE)


def test_a_retest_is_a_return_to_the_broken_level():
    x = chart(UP_BREAK + [11, 11.1, 12, 10.3, 10.3])
    assert np.flatnonzero(retests(x)).tolist() == [8]                           # first touch only
    position = np.where(x.c > 10.2, 1, 0)
    event, level = structure_break_events(position, np.full(10, 10.2), np.full(10, np.nan))
    older = level_retest(x.h, x.l, x.c, x.atr, event, level, lookback=10, band_mult=1.0, clip_low=-3, clip_high=3)
    assert older[0][6] == 1                                                     # FM-310: price had not left yet
    down = chart([20 - v for v in UP_BREAK + [11, 11.1, 12, 10.3]])
    assert retests(down)[8] == -1


def test_no_retest_after_a_close_back_through_the_level():
    assert not retests(chart(UP_BREAK + [11, 12, 9, 10.3])).any()


def test_retest_flag_needs_no_broken_level_and_level_retest_touch_does():
    df = _structure_stage(_synthetic(400), SWEEP_E01_LIFECYCLE)
    cols = [df[k].to_numpy(dtype=float) for k in ("swing_high", "swing_low", "last_swing_high_price",
                                                  "last_swing_low_price")]
    h, l, c, rel = (df[k].to_numpy(dtype=float) for k in ("high", "low", "close", "atr_relative"))
    event, level = words.level_break_first_close(c, *cols)
    new = words.level_retest_touch(h, l, c, rel * c, event, level, lookback=10, noise_atr=NOISE)
    recent = np.array([event[max(0, i - 10):i].any() for i in range(len(c))])
    assert (df["retest_flag"].to_numpy()[~recent] == 1).any()
    assert new.any() and not new[~recent].any()


@pytest.mark.parametrize("side", [1, -1])
def test_equal_levels_end_when_price_closes_through(side):
    closes = UP_BREAK + [8, 10.05, 8, 7, 11, 8]
    x = chart(closes if side > 0 else [20 - v for v in closes])
    if side > 0:
        new, older = words.equal_highs_unbroken_atr, eqh_distance_direct_atr
        swing, price = x.swings[0], x.swings[2]
    else:
        new, older = words.equal_lows_unbroken_atr, eql_distance_direct_atr
        swing, price = x.swings[1], x.swings[3]
    out = new(x.c, x.atr, swing, price, window=100, max_swings=8, noise_atr=NOISE)
    assert out[8] == pytest.approx(3.25) and np.isnan(out[:8]).all()
    assert older(x.window[:9], 2, 1.0) == pytest.approx(3.25)
    assert np.isnan(out[9:]).all()                                              # closed through, and it stays gone
    assert older(x.window[:10], 2, 1.0) == pytest.approx(-0.75)


def test_sideways_ends_when_price_closes_outside():
    x = chart(UP_BREAK + [8.5, 9.5, 8.5, 7.5, 8.5, 8.7, 11, 8.6])
    out = words.sideways_inside_range(x.c, *x.swings)
    older = x.old["sideways"]
    assert older[10:13].tolist() == [1, 1, 1] and out[10:13].tolist() == [1, 0, 0]


def test_a_new_swing_on_one_side_does_not_bring_the_range_back():
    x = chart(UP_BREAK + [8.5, 9.5, 8.5, 7.5, 8.5, 9, 7.2, 7.6, 7.5])           # closes below 7.3, then the 9.2 high is known
    out = words.sideways_inside_range(x.c, *x.swings)
    assert x.swings[0][12] == 1 and x.old["sideways"][10:13].tolist() == [1, 1, 1]
    assert out[10:13].tolist() == [1, 0, 0]


def test_a_sweep_goes_past_the_level_by_more_than_noise():
    x = chart(UP_BREAK + [8, 9, 9], highs={6: 10.25, 7: 10.4})
    upper, lower = words.sweep_beyond_noise(x.h, x.l, x.c, x.atr, *x.swings, noise_atr=NOISE)
    assert np.flatnonzero(upper).tolist() == [7] and not lower.any()
    assert np.flatnonzero(x.old["liquidity_sweep"]).tolist() == [6]             # the 0.05 ATR poke used the level up


def test_a_sweep_of_both_sides_keeps_both():
    x = chart([9, 6, 10, 8, 7, 8, 8.5, 8.5], highs={7: 10.5}, lows={7: 6.5})
    upper, lower = words.sweep_beyond_noise(x.h, x.l, x.c, x.atr, *x.swings, noise_atr=NOISE)
    assert (upper[7], lower[7], x.old["liquidity_sweep"][7]) == (1, 1, 1)


def test_a_gap_is_high_enough_to_see():
    def gaps(third):
        x = chart([1, 2, third, third + 1])
        return (words.fair_value_gap_distinct_atr(x.h, x.l, x.c, x.atr, window=100, noise_atr=NOISE)[2],
                fvg_distance_direct_atr(x.window[:3], 1.0))
    new, older = gaps(1.45)                                                     # 0.05 ATR high
    assert np.isnan(new) and older == pytest.approx(0.2)
    assert gaps(2.4) == (pytest.approx(0.2), pytest.approx(0.2))                # 1 ATR high: both see it


def test_a_touched_gap_is_gone():
    x = chart([1, 2, 2.4, 2.1])
    assert np.isnan(words.fair_value_gap_distinct_atr(x.h, x.l, x.c, x.atr, window=100, noise_atr=NOISE)[3])


def every_word(x, n):
    h, l, c, atr, swings = x.h[:n], x.l[:n], x.c[:n], x.atr[:n], [s[:n] for s in x.swings]
    event, level = words.level_break_first_close(c, *swings)
    limits = dict(window=100, max_swings=8, noise_atr=NOISE)
    return [event, level, words.break_of_structure_first_close(event),
            words.level_retest_touch(h, l, c, atr, event, level, lookback=10, noise_atr=NOISE),
            words.equal_highs_unbroken_atr(c, atr, swings[0], swings[2], **limits),
            words.equal_lows_unbroken_atr(c, atr, swings[1], swings[3], **limits),
            words.sideways_inside_range(c, *swings),
            *words.sweep_beyond_noise(h, l, c, atr, *swings, noise_atr=NOISE),
            words.fair_value_gap_distinct_atr(h, l, c, atr, window=100, noise_atr=NOISE)]


def test_later_candles_never_change_an_earlier_value():
    x = chart(20 + np.random.default_rng(7).normal(0, 0.6, 400).cumsum())
    full = every_word(x, 400)
    assert all((np.nan_to_num(w) != 0).any() for w in full)
    for n in (150, 263, 399):
        for whole, cut in zip(full, every_word(x, n)):
            np.testing.assert_array_equal(whole[:n], cut)


def test_the_eight_words_are_registered_and_point_to_the_loose_ones():
    rows = {v["id"]: v for v in load_ontology()["decision_chain_formulas"].values()}
    new = [rows[f"FM-{n}"] for n in range(360, 368)]
    assert [r.get("stricter_than") for r in new] == [None, "FM-308", "FM-094", "FM-258", "FM-259", "FM-314",
                                                     "FM-090", "FM-253"]
    assert all(hasattr(words, r["producer"]["qualname"]) and "not evidence" in r["notes"] for r in new)

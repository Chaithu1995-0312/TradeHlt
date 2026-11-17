"""Schema v11.0 common-meaning alignment — structure events, swing-sequence states, level
retest and the failure-swing mitigation block.

What is pinned here:
  * one break definition: `features.structure_events.structure_break_events` fires on exactly
    the bars `features.smc.order_block._find_break_events` does (MKT-E02);
  * a break is classified once: continuation (break_of_structure) or reversal
    (change_of_character), never both, and the first break is neither (MKT-E13);
  * higher_high / lower_low are swing-SEQUENCE states, not one-bar pierces;
  * retest_depth is the distance to the broken level, gated by price being back at it;
  * the mitigation block needs a failure swing; a stop run is the breaker case;
  * batch (`FeaturePipeline`) and the online twin (`causal_structure_series`) agree;
  * the vector slots are bound to the registered identities that state these rules.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config_layer.crt_engine_v2 import Candle                                   # noqa: E402
from features import derived_math                                                # noqa: E402
from features.causal_structure import causal_structure_series                   # noqa: E402
from features.smc.mitigation import find_active_mitigation_block                # noqa: E402
from features.smc.ob_body_zone import find_active_ob_body_zone                  # noqa: E402
from features.smc.order_block import _find_break_events                         # noqa: E402
from features.structure_events import (                                          # noqa: E402
    classify_structure_events, level_retest, structure_break_events,
)
from features.structure_sequence import (                                        # noqa: E402
    swing_sequence_extreme_states, swing_sequence_states,
)

K = 2


def _walk(seed: int, n: int = 400):
    rng = np.random.default_rng(seed)
    close = 100.0 + np.cumsum(rng.normal(0.0, 1.0, n))
    open_ = np.concatenate(([close[0]], close[:-1]))
    high = np.maximum(open_, close) + rng.uniform(0.05, 0.9, n)
    low = np.minimum(open_, close) - rng.uniform(0.05, 0.9, n)
    return open_, high, low, close


def _candles(open_, high, low, close):
    t0 = datetime(2024, 1, 1)
    return [Candle(timestamp=t0 + timedelta(minutes=15 * i), open=float(open_[i]),
                   high=float(high[i]), low=float(low[i]), close=float(close[i]),
                   volume=1.0, index=i) for i in range(len(close))]


def _series(high, low, close):
    return causal_structure_series(high, low, close, np.ones(len(close)), k=K,
                                   double_sweep_window=5, sweep_semantics="e01_lifecycle")


# ── one break definition ─────────────────────────────────────────────────────
@pytest.mark.parametrize("seed", [1, 7, 23])
def test_break_events_match_the_zone_finder(seed):
    open_, high, low, close = _walk(seed)
    s = _series(high, low, close)
    events = s["_structure_break_event"]
    mine = [(i, bool(e > 0)) for i, e in enumerate(events) if e != 0]
    assert mine == _find_break_events(_candles(open_, high, low, close), K)
    assert len(mine) > 10   # the series must actually exercise the rule


def test_break_event_is_a_transition_not_a_state():
    pos = np.array([0, 1, 1, 1, 0, 1, -1, -1, 0])
    ref_h = np.full(9, 10.0)
    ref_l = np.full(9, 5.0)
    event, level = structure_break_events(pos, ref_h, ref_l)
    assert event.tolist() == [0, 1, 0, 0, 0, 1, -1, 0, 0]
    assert level[1] == 10.0 and level[6] == 5.0 and np.isnan(level[2])


def test_break_event_rejects_a_bad_position():
    with pytest.raises(ValueError):
        structure_break_events(np.array([0, 2]), np.zeros(2), np.zeros(2))


# ── continuation versus reversal ─────────────────────────────────────────────
def test_classification_first_event_sets_structure_only():
    event = np.array([0, 1, 0, 1, -1, 0, -1, 1])
    bias, bos, choch = classify_structure_events(event)
    assert bias.tolist() == [0, 1, 1, 1, -1, -1, -1, 1]
    assert bos.tolist() == [0, 0, 0, 1, 0, 0, -1, 0]
    assert choch.tolist() == [0, 0, 0, 0, -1, 0, 0, 1]


@pytest.mark.parametrize("seed", [3, 11])
def test_every_later_event_is_exactly_one_of_bos_or_choch(seed):
    _, high, low, close = _walk(seed)
    s = _series(high, low, close)
    ev, bos, choch = s["_structure_break_event"], s["break_of_structure"], s["change_of_character"]
    assert not np.any((bos != 0) & (choch != 0))
    idx = np.flatnonzero(ev)
    assert np.all((bos != 0)[idx[1:]] ^ (choch != 0)[idx[1:]])
    assert bos[idx[0]] == 0 and choch[idx[0]] == 0
    assert np.all(bos[ev == 0] == 0) and np.all(choch[ev == 0] == 0)
    # a reversal flips the structure; a continuation keeps it
    bias = s["_structure_bias"]
    for i in idx[1:]:
        assert bias[i] == ev[i]
        assert (bias[i - 1] == ev[i]) == (bos[i] != 0)


# ── swing-sequence states ───────────────────────────────────────────────────
def test_higher_high_and_lower_low_are_sequence_states():
    #        bar:  0   1   2   3   4   5   6   7
    sh = np.array([0,  1,  0,  1,  0,  0,  1,  0])
    sl = np.array([0,  0,  1,  0,  1,  0,  0,  1])
    last_h = np.array([np.nan, 10, 10, 12, 12, 12, 11, 11], dtype=float)
    last_l = np.array([np.nan, np.nan, 5, 5, 4, 4, 4, 6], dtype=float)
    hh, ll = swing_sequence_extreme_states(sh, sl, last_h, last_l)
    assert hh.tolist() == [0, 0, 0, 1, 1, 1, 0, 0]   # 12 > 10 holds until 11 < 12
    assert ll.tolist() == [0, 0, 0, 0, 1, 1, 1, 0]   # 4 < 5 holds until 6 > 4
    hl, lh, _ = swing_sequence_states(sh, sl, last_h, last_l)
    # the four labels partition each side: a side is never both
    assert not np.any((hh == 1) & (lh == 1))
    assert not np.any((ll == 1) & (hl == 1))


def test_sequence_states_are_not_the_one_bar_pierce():
    _, high, low, close = _walk(5)
    s = _series(high, low, close)
    ref_h = np.roll(s["_last_swing_high_price"], 1)
    ref_h[0] = np.nan
    pierce = (~np.isnan(ref_h) & (high > ref_h)).astype(float)
    assert not np.array_equal(pierce, s["higher_high"])
    # a sequence state only changes on a swing-high confirmation bar
    changed = np.flatnonzero(np.diff(s["higher_high"]) != 0) + 1
    assert np.all(s["swing_high"][changed] == 1)


# ── level retest ────────────────────────────────────────────────────────────
def test_level_retest_gate_and_depth():
    n = 8
    high = np.array([10, 12, 13, 12.2, 11.4, 14, 15, 16], dtype=float)
    low = np.array([9, 10, 12.5, 11.2, 10.6, 13, 14, 15], dtype=float)
    close = np.array([9.5, 11.8, 12.8, 11.5, 11.0, 13.5, 14.5, 15.5], dtype=float)
    atr = np.full(n, 1.0)
    event = np.array([0, 1, 0, 0, 0, 0, 0, 0])
    level = np.array([np.nan, 11.0, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan])
    flag, depth = level_retest(high, low, close, atr, event, level, lookback=4, band_mult=1.0,
                               clip_low=0.0, clip_high=1.0)
    # bar 1 is the break itself; bar 2 never came back (low 12.5 > 11 + 1);
    # bars 3-4 are back at the level; bar 5 is away again; bars 6+ are past the lookback
    assert flag.tolist() == [0, 0, 0, 1, 1, 0, 0, 0]
    assert depth[3] == pytest.approx(0.5) and depth[4] == pytest.approx(0.0)
    assert depth[3] == derived_math.retest_depth_level(11.5, 11.0, 1.0)
    assert np.all(depth[flag == 0] == 0.0)


def test_level_retest_needs_a_usable_atr_and_mirrors_for_down_breaks():
    high = np.array([10, 9, 9.4, 9.4], dtype=float)
    low = np.array([9, 7.5, 8.2, 8.2], dtype=float)
    close = np.array([9.5, 7.8, 9.2, 9.2], dtype=float)
    event = np.array([0, -1, 0, 0])
    level = np.array([np.nan, 9.0, np.nan, np.nan])
    atr = np.array([1.0, 1.0, np.nan, 1.0])
    flag, depth = level_retest(high, low, close, atr, event, level, lookback=5, band_mult=1.0,
                               clip_low=0.0, clip_high=1.0)
    assert flag.tolist() == [0, 0, 0, 1]
    assert depth[3] == pytest.approx(0.2)


def test_retest_depth_level_scalar_contract():
    assert derived_math.retest_depth_level(105.0, 100.0, 2.0, clip_low=0.0, clip_high=1.0) == 1.0
    assert np.isnan(derived_math.retest_depth_level(105.0, 100.0, 0.0))
    assert np.isnan(derived_math.retest_depth_level(105.0, float("nan"), 2.0))


# ── mitigation block: failure swing, not a stop run ────────────────────────
def _bars(rows):
    t0 = datetime(2024, 1, 1)
    return [Candle(timestamp=t0 + timedelta(minutes=15 * i), open=o, high=h, low=l, close=c,
                   volume=1.0, index=i) for i, (o, h, l, c) in enumerate(rows)]


def _failure_swing_rows(pullback_low: float):
    """Swing low near 95, swing high 110 (last up-close candle 104->109.5, high 110), a
    pullback whose low is `pullback_low`, then a close above 110."""
    return [
        (100.0, 100.5, 99.0, 99.5),
        (99.5, 99.8, 97.0, 97.5),
        (97.5, 98.0, 95.0, 96.0),     # swing low 95.0
        (96.0, 100.0, 95.8, 99.8),
        (99.8, 104.5, 99.5, 104.0),
        (104.0, 110.0, 103.8, 109.5),  # swing high 110.0, up-close candle
        (109.5, 109.8, 106.0, 106.5),
        (106.5, 107.0, 103.0, 103.5),
        (103.5, 104.0, pullback_low, pullback_low + 0.8),
        (pullback_low + 0.8, 106.0, pullback_low + 0.5, 105.5),
        (105.5, 109.0, 105.2, 108.6),
        (108.6, 112.5, 108.4, 112.0),  # closes above 110.0: up break
        (112.0, 113.0, 111.6, 112.6),
    ]


def test_mitigation_block_is_the_failure_swing_order_block():
    bars = _bars(_failure_swing_rows(pullback_low=99.0))   # higher low: 99 > 95
    zone = find_active_mitigation_block(bars, K)
    assert zone is not None and zone.bullish
    assert (zone.low, zone.high) == (103.8, 110.0)          # the up-close candle at the high
    assert zone.formed_at_index == 5


def test_a_stop_run_is_not_a_mitigation_block():
    bars = _bars(_failure_swing_rows(pullback_low=94.0))   # took the prior low: breaker case
    assert find_active_mitigation_block(bars, K) is None


def test_mitigation_block_is_consumed_by_one_touch():
    rows = _failure_swing_rows(pullback_low=99.0) + [(112.6, 112.8, 109.0, 109.4)]
    assert find_active_mitigation_block(_bars(rows), K) is None


def test_mitigation_block_has_no_lookahead():
    bars = _bars(_failure_swing_rows(pullback_low=99.0))
    for i in range(1, len(bars) + 1):
        zone = find_active_mitigation_block(bars[:i], K)
        if zone is not None:
            assert zone.formed_at_index < i - 1
            assert i - 1 >= 11   # not knowable before the break bar closed


def test_the_retired_body_zone_is_a_different_object():
    bars = _bars(_failure_swing_rows(pullback_low=99.0))
    body = find_active_ob_body_zone(bars, K)
    block = find_active_mitigation_block(bars, K)
    assert block is not None
    assert body is None or (body.low, body.high) != (block.low, block.high)


# ── slot binding: the registry states which rule each slot carries ──────────
_SLOT_IDENTITY = {
    "higher_high": "FM-304",
    "lower_low": "FM-305",
    "break_of_structure": "FM-308",
    "change_of_character": "FM-309",
    "retest_depth": "FM-311",
    "mitigation_block_distance": "FM-312",
    "mitigation_block_present": "FM-313",
    # schema v12.0 (names: same id, value unchanged; sideways: new range-bound rule)
    "ma_slope_z": "FM-064",
    "liquidity_proximity_score": "FM-026",
    "sideways": "FM-314",
}
_RETIRED_FROM_VECTOR = ("FM-055", "FM-056", "FM-057", "FM-083", "FM-021", "FM-095", "FM-078", "FM-100", "FM-123")


def _entries():
    from features.registry import load_ontology
    ont = load_ontology()
    out = {}
    for section, body in ont.items():
        if not isinstance(body, dict):
            continue
        for name, spec in body.items():
            if isinstance(spec, dict) and isinstance(spec.get("id"), str) and spec["id"].startswith("FM-"):
                out.setdefault(spec["id"], (name, spec))
    return out


def test_aligned_slots_are_bound_to_the_aligned_identities():
    from features.feature_schema import FEATURE_INDEX_MAP, SCHEMA_VERSION
    assert SCHEMA_VERSION == "13.0"
    entries = _entries()
    for slot, fm_id in _SLOT_IDENTITY.items():
        name, spec = entries[fm_id]
        lineage = spec["lineage"]
        assert lineage["vector_key"] == slot, (fm_id, name)
        assert lineage["vector_index"] == FEATURE_INDEX_MAP[slot]
        assert spec["active"] is True
        assert spec["semantics"]["common_meaning"]["equivalence"] == "ALIGNED"
    for fm_id in _RETIRED_FROM_VECTOR:
        name, spec = entries[fm_id]
        assert spec["lineage"]["vector_key"] == [], (fm_id, name)
        assert spec["active"] is False


def test_each_vector_slot_has_exactly_one_bound_identity():
    from features.feature_schema import CANONICAL_FEATURES
    bound: dict[str, list[str]] = {}
    for fm_id, (_name, spec) in _entries().items():
        key = (spec.get("lineage") or {}).get("vector_key")
        if isinstance(key, str) and key:
            bound.setdefault(key, []).append(fm_id)
    for slot in _SLOT_IDENTITY:
        assert bound.get(slot) == [_SLOT_IDENTITY[slot]], (slot, bound.get(slot))
    assert set(_SLOT_IDENTITY) <= set(CANONICAL_FEATURES)


# ── schema v12.0: sideways = range-bound ────────────────────────────────────────────────────

def _sideways(highs, lows):
    """Run swing_sequence_states on a hand-written pivot list. highs/lows: (bar, price) pairs."""
    from features.structure_sequence import swing_sequence_states
    n = 12
    sh = np.zeros(n, dtype=np.int8)
    sl = np.zeros(n, dtype=np.int8)
    lh = np.full(n, np.nan)
    ll = np.full(n, np.nan)
    for bar, price in highs:
        sh[bar] = 1
    for bar, price in lows:
        sl[bar] = 1
    cur = np.nan
    hmap = dict(highs)
    for i in range(n):
        cur = hmap.get(i, cur)
        lh[i] = cur
    cur = np.nan
    lmap = dict(lows)
    for i in range(n):
        cur = lmap.get(i, cur)
        ll[i] = cur
    return swing_sequence_states(sh, sl, lh, ll)[2]


def test_sideways_flat_and_narrowing_ranges_are_sideways():
    flat = _sideways([(2, 10.0), (6, 10.0)], [(3, 5.0), (7, 5.0)])
    narrowing = _sideways([(2, 10.0), (6, 9.0)], [(3, 5.0), (7, 6.0)])
    assert flat[-1] == 1
    assert narrowing[-1] == 1


def test_sideways_is_not_a_trend_and_not_an_expanding_range():
    uptrend = _sideways([(2, 10.0), (6, 11.0)], [(3, 5.0), (7, 6.0)])
    downtrend = _sideways([(2, 10.0), (6, 9.0)], [(3, 5.0), (7, 4.0)])
    expanding = _sideways([(2, 10.0), (6, 11.0)], [(3, 5.0), (7, 4.0)])
    assert uptrend[-1] == 0
    assert downtrend[-1] == 0
    assert expanding[-1] == 0  # FM-123 called this sideways; a widening range is not range-bound


def test_sideways_unknown_structure_is_zero():
    assert _sideways([(2, 10.0)], [(3, 5.0)]).sum() == 0

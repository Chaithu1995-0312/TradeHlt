"""features.smc.raw_distance — the un-squashed ATR distance behind every SMC *_distance slot.

Every SMC distance slot stores `tanh(favorable_sign * (close - edge) / atr_price)`
(`_geometry.signed_atr_distance`). Some model reviews named the quantity BEFORE the tanh
("signed ATR distance"). That is a different number, so it is its own identity (FM-130..139),
recovered from the stored slot by the inverse: `atanh(distance)`.

No zone finder is re-run and no edge is re-derived: the input is the slot already in the
schema. `present == 0` implies `distance == 0` (same finder), and `atanh(0) == 0`, so no
presence gate is needed.

SATURATION: the slots are float32. The largest float32 below 1.0 is `1 - 2**-24`, so the
recovery is clipped there: |raw| is capped at `RAW_ATR_CAP` (about 8.66 ATR). Precision falls
as |raw| grows (d(raw) = d(distance) / (1 - distance**2)); a stored +/-1.0 only says the zone
is at least that far away.
"""

from __future__ import annotations

import math

_CLIP = 1.0 - 2.0 ** -24
RAW_ATR_CAP = math.atanh(_CLIP)


def atr_distance_from_tanh(distance: float) -> float:
    """FM-130..139: signed distance in ATR units, `atanh(clip(distance, -c, c))`.

    0.0 for 0.0 (no zone, or price on the edge). NaN stays NaN."""
    if math.isnan(distance):
        return math.nan
    return math.atanh(max(-_CLIP, min(_CLIP, float(distance))))


def _zone_raw(window, zone, atr):
    from features.smc._geometry import raw_signed_atr_distance
    if zone is None or not window:
        return math.nan
    return raw_signed_atr_distance(window[-1].close, zone.high if zone.bullish else zone.low,
                                   atr, favorable_sign=1 if zone.bullish else -1)


def order_block_distance_direct_atr(window, k, atr, break_events=None):
    from features.smc.order_block import find_active_order_block
    return _zone_raw(window, find_active_order_block(window, k, break_events), atr)


def fvg_distance_direct_atr(window, atr):
    from features.smc.fvg import find_active_fvg
    return _zone_raw(window, find_active_fvg(window), atr)


def breaker_distance_direct_atr(window, k, atr, break_events=None):
    from features.smc.breaker import find_active_breaker
    return _zone_raw(window, find_active_breaker(window, k, break_events), atr)


def mitigation_block_distance_direct_atr(window, k, atr, break_events=None):
    from features.smc.mitigation import find_active_mitigation_block
    return _zone_raw(window, find_active_mitigation_block(window, k, break_events), atr)


def pdh_distance_direct_atr(close, d1_parent_history, atr):
    from features.smc.levels import pdh_level
    from features.smc._geometry import raw_signed_atr_distance
    level = pdh_level(d1_parent_history)
    return math.nan if level is None else raw_signed_atr_distance(close, level, atr, favorable_sign=-1)


def pdl_distance_direct_atr(close, d1_parent_history, atr):
    from features.smc.levels import pdl_level
    from features.smc._geometry import raw_signed_atr_distance
    level = pdl_level(d1_parent_history)
    return math.nan if level is None else raw_signed_atr_distance(close, level, atr, favorable_sign=1)


def eqh_distance_direct_atr(window, k, atr, tolerance_atr=0.1, max_swings=8):
    from features.smc.levels import eqh_level
    from features.smc._geometry import raw_signed_atr_distance
    level = eqh_level(window, k, atr, tolerance_atr=tolerance_atr, max_swings=max_swings)
    return math.nan if level is None else raw_signed_atr_distance(window[-1].close, level, atr, favorable_sign=-1)


def eql_distance_direct_atr(window, k, atr, tolerance_atr=0.1, max_swings=8):
    from features.smc.levels import eql_level
    from features.smc._geometry import raw_signed_atr_distance
    level = eql_level(window, k, atr, tolerance_atr=tolerance_atr, max_swings=max_swings)
    return math.nan if level is None else raw_signed_atr_distance(window[-1].close, level, atr, favorable_sign=1)


def rejection_bull_distance_direct_atr(window, k, atr):
    from features.smc.rejection import find_live_rejection_blocks
    bull, _ = find_live_rejection_blocks(window, k)
    return _zone_raw(window, bull, atr)


def rejection_bear_distance_direct_atr(window, k, atr):
    from features.smc.rejection import find_live_rejection_blocks
    _, bear = find_live_rejection_blocks(window, k)
    return _zone_raw(window, bear, atr)

"""features.smc.mitigation — Mitigation Block (failure-swing order block), schema v11.0.

Rule (FM-312 distance, FM-313 presence; concept MKT-Z05 `mitigation_block`):

  Bullish: price closes above a confirmed swing high H (an up break event). Between H and
  that break, price did NOT trade below the swing low that preceded H (a failure swing: the
  pullback made a higher low, no stop run). The zone is the full range of the last up-close
  candle at or before H. It is support until price trades back into it once.

  Bearish: the mirror. Price closes below a confirmed swing low S; between S and the break,
  price did not trade above the swing high that preceded S. The zone is the last down-close
  candle at or before S, resistance until touched once.

When the pullback DID take the prior swing (a stop run), the failed structure is the breaker
case (`features.smc.breaker`), not a mitigation block.

Source of the rule: common ICT/SMC usage as the model's trained knowledge, not a cited
document (recorded in `configs/formulas/concept_contracts.yaml`, MKT-Z05). Usage varies
between methods; this is the version the repo registers.

The quantity this module computed before schema v11.0 (the body of a touched order block)
is `features.smc.ob_body_zone` (FM-078 / FM-100, retired from the vector).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Sequence

from features.smc._geometry import (
    Zone, collect_causal_swings, detect_causal_swings, is_mitigated, memo_last_window, signed_atr_distance,
)
from features.smc.order_block import _find_break_events

if TYPE_CHECKING:
    from config_layer.crt_engine_v2 import Candle


def _failure_swing_zone(bars: "Sequence[Candle]", break_pos: int, bullish: bool, k: int) -> Optional[Zone]:
    """The mitigation-block zone founded by the break event at `break_pos`, or None when the
    swing it broke was not a failure swing (or the swings needed to tell are not in view)."""
    before = bars[:break_pos]
    last_high, last_low = detect_causal_swings(before, k)
    broken = last_high if bullish else last_low
    if broken is None:
        return None
    pivot_pos = next((j for j in range(break_pos - 1, -1, -1) if bars[j].index == broken.index), None)
    if pivot_pos is None:
        return None
    # The opposite swing that preceded the broken one.
    prior = next(
        (s for s in collect_causal_swings(before, k, "low" if bullish else "high")
         if s.index < broken.index),
        None,
    )
    if prior is None:
        return None
    leg = bars[pivot_pos + 1:break_pos]
    if not leg:
        return None
    if bullish:
        if min(b.low for b in leg) <= prior.price:
            return None   # the pullback took the prior low: breaker case
    else:
        if max(b.high for b in leg) >= prior.price:
            return None   # the pullback took the prior high: breaker case
    for j in range(pivot_pos, -1, -1):
        c = bars[j]
        if (bullish and c.close > c.open) or ((not bullish) and c.close < c.open):
            return Zone(high=c.high, low=c.low, formed_at_index=c.index, bullish=bullish)
    return None


@memo_last_window("index", "open", "high", "low", "close")
def find_active_mitigation_block(
    window: "Sequence[Candle]", k: int,
    break_events: Optional[list[tuple[int, bool]]] = None,
) -> Optional[Zone]:
    """The most recent mitigation block not yet traded back into, as of `window[-1]`. Pure;
    only inspects `window`.

    `break_events` is an optional precomputed `_find_break_events(window, k)` result, so a
    caller that needs several break-event families on the same window pays for that scan
    once (`tests/test_smc_break_event_memo.py`).
    """
    bars = list(window)
    if not bars:
        return None
    events = _find_break_events(bars, k) if break_events is None else break_events
    for break_pos, bullish in reversed(events):
        zone = _failure_swing_zone(bars, break_pos, bullish, k)
        if zone is None:
            continue
        if any(is_mitigated(zone, b) for b in bars[break_pos + 1:]):
            continue
        return zone
    return None


def mitigation_block_present(
    window: "Sequence[Candle]", k: int,
    break_events: Optional[list[tuple[int, bool]]] = None,
) -> float:
    """FM-313: 1.0 if a mitigation block exists as of `window[-1]`, else 0.0
    (mitigation_block_distance reports "none" and "on the edge" identically as 0.0)."""
    return 1.0 if find_active_mitigation_block(window, k, break_events) is not None else 0.0


def mitigation_block_distance(
    window: "Sequence[Candle]", k: int, atr: float,
    break_events: Optional[list[tuple[int, bool]]] = None,
) -> float:
    """FM-312: signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the
    mitigation block's near edge. `0.0` if none exists."""
    zone = find_active_mitigation_block(window, k, break_events)
    if zone is None:
        return 0.0
    close = window[-1].close
    if zone.bullish:
        return signed_atr_distance(close, zone.high, atr, favorable_sign=1)
    return signed_atr_distance(close, zone.low, atr, favorable_sign=-1)

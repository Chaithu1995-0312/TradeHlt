"""features.smc.ob_body_zone — body zone of a touched order block (FM-078 / FM-100).

Until schema v11.0 this quantity occupied the `mitigation_block_*` vector slots and lived in
`features.smc.mitigation`. It is a repo-defined zone (concept MKT-Z05 `ob_body_zone`), not the
common meaning of "mitigation block"; from schema v11.0 those slots carry the failure-swing
order block (`features.smc.mitigation`, FM-312 / FM-313) and this identity is retired from the
vector. The code is kept, unchanged in behaviour, as the registered implementation.

Rule: once an order block's OUTER zone (full high/low range) has been touched, the zone is the
CANDLE BODY (open/close range) of the same origin candle, live until that body is itself
entered. Before the first touch there is no body zone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Sequence

from features.smc._geometry import Zone, is_mitigated, signed_atr_distance
from features.smc.order_block import _find_break_events, _origin_candle

if TYPE_CHECKING:
    from config_layer.crt_engine_v2 import Candle


def find_active_ob_body_zone(
    window: "Sequence[Candle]", k: int,
    break_events: Optional[list[tuple[int, bool]]] = None,
) -> Optional[Zone]:
    """The body-only inner zone of the most recent OB origin whose OUTER zone has already been
    touched at least once and whose INNER (body) zone has not yet been entered. Pure; only
    inspects `window`. `break_events` is an optional precomputed `_find_break_events` result."""
    bars = list(window)
    if not bars:
        return None
    events = _find_break_events(bars, k) if break_events is None else break_events
    for break_pos, bullish in reversed(events):
        origin_pos = _origin_candle(bars, break_pos, bullish)
        if origin_pos is None:
            continue
        origin = bars[origin_pos]
        outer = Zone(high=origin.high, low=origin.low, formed_at_index=origin.index, bullish=bullish)
        # Scan from the CONFIRMING BREAK, not the origin: the break candle itself almost
        # always overlaps the origin's range.
        later = bars[break_pos + 1:]
        outer_touched = any(is_mitigated(outer, b) for b in later)
        if not outer_touched:
            continue   # outer zone not yet touched -> no body zone yet
        body_high = max(origin.open, origin.close)
        body_low = min(origin.open, origin.close)
        if body_high <= body_low:
            continue   # degenerate (open == close) -- no usable inner zone
        inner = Zone(high=body_high, low=body_low, formed_at_index=origin.index, bullish=bullish)
        inner_touched = any(is_mitigated(inner, b) for b in later)
        if not inner_touched:
            return inner
    return None


def ob_body_zone_present(
    window: "Sequence[Candle]", k: int,
    break_events: Optional[list[tuple[int, bool]]] = None,
) -> float:
    """FM-100: 1.0 if a live order-block body zone exists as of `window[-1]`, else 0.0."""
    return 1.0 if find_active_ob_body_zone(window, k, break_events) is not None else 0.0


def ob_body_zone_distance(
    window: "Sequence[Candle]", k: int, atr: float,
    break_events: Optional[list[tuple[int, bool]]] = None,
) -> float:
    """FM-078: signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the
    live body zone's near edge. `0.0` if none exists."""
    zone = find_active_ob_body_zone(window, k, break_events)
    if zone is None:
        return 0.0
    close = window[-1].close
    if zone.bullish:
        return signed_atr_distance(close, zone.high, atr, favorable_sign=1)
    return signed_atr_distance(close, zone.low, atr, favorable_sign=-1)

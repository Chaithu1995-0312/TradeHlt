"""features.strategy_context — the ONE producer of the strategy-facing context (2026-10-21).

Strategies read the 79-slot vector plus a small typed context that is NOT part of the model
vector. This module is the single place that context is defined and produced, so the backtest
caller, the strategy back-tester and any live caller hand strategies the same values under the
same names (one keyword, one meaning):

  FM-142 active_zone_bounds      {kind}_zone_side (+1 support / -1 resistance / 0 none),
                                 {kind}_zone_high, {kind}_zone_low   (price; NaN when none)
                                 for kind in ZONE_KINDS — emitted by FeaturePipeline from the same
                                 SMC finders that produce the *_distance / *_present slots.
  FM-143 rejection_support       BUY: pin_lower or hammer;  SELL: pin_upper or shooting_star
  FM-144 pattern_evidence_score  max over the patterns pointing in direction d of w_p * flag_p
                                 (versioned weights in [0, 1]); 0 when none. Evidence strength,
                                 NOT a win probability.
  FM-145 zone_proximity          max over active zones supporting d of
                                 clip(1 - dist(reference, [low, high]) / (radius_atr * ATR_price), 0, 1);
                                 dist = 0 inside the zone; 0 when no eligible zone; None (missing)
                                 when the zone context is not supplied. Proximity, not quality.
  FM-146 quote_spread_fraction   (ask - bid) / ((ask + bid) / 2), a FRACTION (0.0005 = 0.05 %);
                                 None when there is no valid quote. Never 0 for "unknown".

Plus pass-through context (existing pipeline columns / registered levels, no new math):
  bb_upper / bb_lower (pipeline Bollinger bands, mu_n +/- k*sigma_n, config bb_period / bb_std),
  last_swing_high_price / last_swing_low_price (FM-066/067),
  nearest_active_swing_high_level / nearest_active_swing_low_level (FM-140/141).

Pure functions; no config read except where a caller passes values. Availability: every value is
known at the bar's close (completed-bar), the same bar the vector row describes.
"""
from __future__ import annotations

import math
from typing import Mapping, Optional, Sequence

import numpy as np

from features.confirmation_state import LONG_ARM, SHORT_ARM

#: Zone families with a side: the four SMC zones + the two rejection blocks.
ZONE_KINDS: tuple[str, ...] = (
    "order_block", "fvg", "breaker", "mitigation_block", "rejection_bull", "rejection_bear",
)
ZONE_COLUMNS: tuple[str, ...] = tuple(
    f"{k}_zone_{p}" for k in ZONE_KINDS for p in ("side", "high", "low")
)
#: Pass-through context columns taken from the enriched pipeline frame.
FRAME_COLUMNS: tuple[str, ...] = (
    "bb_upper", "bb_lower", "last_swing_high_price", "last_swing_low_price", *ZONE_COLUMNS,
)
LEVEL_COLUMNS: tuple[str, ...] = ("nearest_active_swing_high_level", "nearest_active_swing_low_level")
CONTEXT_COLUMNS: tuple[str, ...] = FRAME_COLUMNS + LEVEL_COLUMNS

#: FM-143 directional rejection observations (the review's definition).
REJECTION_BUY: tuple[str, ...] = ("pin_lower", "hammer")
REJECTION_SELL: tuple[str, ...] = ("pin_upper", "shooting_star")


def _direction(direction) -> int:
    d = {"BUY": 1, "SELL": -1, 1: 1, -1: -1}.get(direction)
    if d is None:
        raise ValueError(f"direction must be BUY/SELL or +1/-1, got {direction!r}")
    return d


# ── FM-142: zone bounds (called by FeaturePipeline in its SMC loop) ──────────────────────────────

def zone_bounds(zone, side: int) -> tuple[float, float, float]:
    """(side, high, low) of one finder result; (0, NaN, NaN) when there is no zone."""
    if zone is None:
        return 0.0, math.nan, math.nan
    return float(side), float(zone.high), float(zone.low)


def active_zone_bounds(window, k: int, break_events=None) -> dict[str, float]:
    """FM-142 for the last bar of ``window``: side/high/low of every ZONE_KINDS zone, by calling
    the registered SMC finders (no zone logic of its own). Side: +1 a bullish (support) zone,
    -1 a bearish (resistance) zone, 0 none."""
    from features.smc.breaker import find_active_breaker
    from features.smc.fvg import find_active_fvg
    from features.smc.mitigation import find_active_mitigation_block
    from features.smc.order_block import find_active_order_block
    from features.smc.rejection import find_live_rejection_blocks

    out: dict[str, float] = {}
    for kind, zone in (
        ("order_block", find_active_order_block(window, k, break_events)),
        ("fvg", find_active_fvg(window)),
        ("breaker", find_active_breaker(window, k, break_events)),
        ("mitigation_block", find_active_mitigation_block(window, k, break_events)),
    ):
        side = 0 if zone is None else (1 if zone.bullish else -1)
        out[f"{kind}_zone_side"], out[f"{kind}_zone_high"], out[f"{kind}_zone_low"] = zone_bounds(zone, side)
    bull, bear = find_live_rejection_blocks(window, k)
    for kind, zone, side in (("rejection_bull", bull, 1), ("rejection_bear", bear, -1)):
        out[f"{kind}_zone_side"], out[f"{kind}_zone_high"], out[f"{kind}_zone_low"] = zone_bounds(zone, side)
    return out


# ── the per-frame producer used by every caller ─────────────────────────────────────────────────

def context_arrays(enriched, swing_window: int) -> dict[str, np.ndarray]:
    """All CONTEXT_COLUMNS for every row of an enriched FeaturePipeline frame.

    FRAME_COLUMNS are read from the frame (absent column -> all NaN, i.e. missing, never 0);
    LEVEL_COLUMNS are FM-140/141 from ``features.level_lifecycle.nearest_active_levels``.
    """
    n = len(enriched)
    out: dict[str, np.ndarray] = {}
    for c in FRAME_COLUMNS:
        out[c] = (enriched[c].to_numpy(dtype=float) if c in enriched.columns else np.full(n, np.nan))
    from features.level_lifecycle import nearest_active_levels
    up, dn = nearest_active_levels(
        enriched["high"].to_numpy(), enriched["low"].to_numpy(), enriched["close"].to_numpy(),
        enriched["swing_high"].to_numpy(), enriched["swing_low"].to_numpy(), k=int(swing_window))
    out["nearest_active_swing_high_level"] = np.asarray(up, dtype=float)
    out["nearest_active_swing_low_level"] = np.asarray(dn, dtype=float)
    return out


def context_for_row(arrays: Mapping[str, np.ndarray], i: int) -> dict[str, float]:
    """The context of row ``i``. A NaN price is OMITTED (missing), so a consumer can tell
    'not supplied' from a value; zone sides are always present (0 = no zone)."""
    out: dict[str, float] = {}
    for c, arr in arrays.items():
        if arr is None or i < 0 or i >= len(arr):
            continue
        v = float(arr[i])
        if c.endswith("_zone_side"):
            out[c] = 0.0 if v != v else v
        elif v == v:
            out[c] = v
    return out


# ── FM-143 / FM-144 / FM-145 / FM-146 ───────────────────────────────────────────────────────────

def rejection_support(features: Mapping[str, float], direction) -> bool:
    """FM-143: a wick-rejection observation that supports ``direction`` (undirected flags never count)."""
    names = REJECTION_BUY if _direction(direction) == 1 else REJECTION_SELL
    missing = [n for n in names if n not in features]
    if missing:
        raise KeyError(f"rejection_support: schema slot(s) {missing} not supplied (never defaulted)")
    return any(float(features[n]) > 0.0 for n in names)


def pattern_evidence_score(features: Mapping[str, float], direction, weights: Mapping[str, float]) -> float:
    """FM-144: max(w_p * flag_p) over the canonical patterns pointing in ``direction``
    (LONG_ARM / SHORT_ARM of features.confirmation_state). Weights must be in [0, 1]."""
    names = LONG_ARM if _direction(direction) == 1 else SHORT_ARM
    best = 0.0
    for n in names:
        if n not in weights:
            raise KeyError(f"pattern_evidence_score: no weight for {n!r} (weights are versioned config)")
        w = float(weights[n])
        if not 0.0 <= w <= 1.0:
            raise ValueError(f"pattern weight {n}={w} outside [0, 1]")
        if n not in features:
            raise KeyError(f"pattern_evidence_score: schema slot {n!r} not supplied (never defaulted)")
        if float(features[n]) > 0.0:
            best = max(best, w)
    return best


def zone_proximity(features: Mapping[str, float], direction, reference: float,
                   atr_price: float, radius_atr: float) -> Optional[float]:
    """FM-145: proximity of ``reference`` to the nearest active zone supporting ``direction``.

    None when the zone context was not supplied (missing); 0.0 when supplied but no eligible
    zone; 1.0 inside an eligible zone.
    """
    d = _direction(direction)
    if not all(f"{k}_zone_side" in features for k in ZONE_KINDS):
        return None
    radius = float(radius_atr) * float(atr_price)
    if not radius > 0.0:
        return None
    best = 0.0
    for k in ZONE_KINDS:
        if float(features[f"{k}_zone_side"]) != d:
            continue
        hi, lo = features.get(f"{k}_zone_high"), features.get(f"{k}_zone_low")
        if hi is None or lo is None:
            continue
        hi, lo = float(max(hi, lo)), float(min(hi, lo))
        dist = 0.0 if lo <= reference <= hi else min(abs(reference - lo), abs(reference - hi))
        best = max(best, min(max(1.0 - dist / radius, 0.0), 1.0))
    return best


def quote_spread_fraction(bid, ask) -> Optional[float]:
    """FM-146: (ask - bid) / mid as a fraction; None without a valid synchronized quote."""
    try:
        b, a = float(bid), float(ask)
    except (TypeError, ValueError):
        return None
    if not (b > 0.0 and a > 0.0 and a >= b) or not (math.isfinite(a) and math.isfinite(b)):
        return None
    return (a - b) / ((a + b) / 2.0)

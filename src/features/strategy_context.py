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
from features.structural_target_context import TARGET_CONTEXT_COLUMNS, TARGET_CONTEXT_SCHEMA, target_timestamp

#: Zone families with a side: the four SMC zones + the two rejection blocks.
ZONE_KINDS: tuple[str, ...] = (
    "order_block", "fvg", "breaker", "mitigation_block", "rejection_bull", "rejection_bear",
)
ZONE_COLUMNS: tuple[str, ...] = tuple(
    f"{k}_zone_{p}" for k in ZONE_KINDS for p in ("side", "high", "low")
)
#: Pass-through context columns taken from the enriched pipeline frame.
MEASUREMENT_CONTEXT_COLUMNS: tuple[str, ...] = (
    "volume_ratio_valid", "retest_depth_valid", "candles_since_sweep_valid",
    "sweep_upper_overshoot", "sweep_lower_overshoot", "_e01_sweep_upper", "_e01_sweep_lower",
    *(f"{kind}_distance_direct_atr" for kind in
      ("order_block", "fvg", "breaker", "mitigation_block", "pdh", "pdl", "eqh", "eql",
       "rejection_bull", "rejection_bear")),
)
FRAME_COLUMNS: tuple[str, ...] = (
    "bb_upper", "bb_lower", "last_swing_high_price", "last_swing_low_price", *ZONE_COLUMNS,
    *TARGET_CONTEXT_COLUMNS, *MEASUREMENT_CONTEXT_COLUMNS,
)
LEVEL_COLUMNS: tuple[str, ...] = ("nearest_active_swing_high_level", "nearest_active_swing_low_level")
CONTEXT_COLUMNS: tuple[str, ...] = FRAME_COLUMNS + LEVEL_COLUMNS

#: The one trade_data / request key that carries the typed envelope (feeder -> hook -> orchestrator).
STRATEGY_CONTEXT_KEY = "strategy_context"

#: Declared kind of every context value. price: finite float, NaN = missing (omitted) · side: -1/0/+1,
#: nonfinite -> omitted (missing), valid 0 = no zone · id: str · timestamp: a bar time. A value is read, stored and validated by its
#: kind — never blanket-cast to float, so identity/time values can travel beside the prices.
CONTEXT_KINDS: tuple[str, ...] = ("price", "side", "id", "timestamp")
CONTEXT_SCHEMA: dict[str, str] = {
    c: ("side" if c.endswith("_zone_side") else "price") for c in CONTEXT_COLUMNS
}
CONTEXT_SCHEMA.update(TARGET_CONTEXT_SCHEMA)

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
        kind = CONTEXT_SCHEMA[c]
        if kind in ("price", "side"):
            out[c] = (enriched[c].to_numpy(dtype=float) if c in enriched.columns else np.full(n, np.nan))
        else:   # id / timestamp: object arrays, absent column -> all None (missing)
            out[c] = (enriched[c].to_numpy(dtype=object) if c in enriched.columns else np.full(n, None, dtype=object))
    from features.level_lifecycle import nearest_active_levels
    up, dn = nearest_active_levels(
        enriched["high"].to_numpy(), enriched["low"].to_numpy(), enriched["close"].to_numpy(),
        enriched["swing_high"].to_numpy(), enriched["swing_low"].to_numpy(), k=int(swing_window))
    out["nearest_active_swing_high_level"] = np.asarray(up, dtype=float)
    out["nearest_active_swing_low_level"] = np.asarray(dn, dtype=float)
    return out


def context_for_row(arrays: Mapping[str, np.ndarray], i: int) -> dict[str, float]:
    """The context of row ``i``. A NaN price is OMITTED (missing), so a consumer can tell
    'not supplied' from a value; a missing side is omitted, while valid 0 means no zone."""
    out: dict[str, object] = {}
    for c, arr in arrays.items():
        if arr is None or i < 0 or i >= len(arr):
            continue
        v = _context_value(CONTEXT_SCHEMA[c], arr[i])
        if v is not None:
            out[c] = v
    return out


def _context_value(kind: str, raw):
    """One context value by its declared kind; None = missing (the key is omitted)."""
    if kind in ("price", "side"):
        v = float(raw)
        if kind == "side":
            return v if math.isfinite(v) else None
        return v if math.isfinite(v) else None
    if raw is None or (isinstance(raw, float) and raw != raw):
        return None
    return str(raw) if kind == "id" else raw


# ── the typed envelope that carries the context beside the canonical features ───────────────────

def build_context(values: Mapping[str, object], *, instrument: str, timeframe: str, timestamp) -> dict:
    """The strategy-context envelope for one completed bar: identity metadata kept SEPARATE from
    the values mapping (``context_for_row`` output). An empty ``values`` is a supplied-empty
    context; an absent envelope (None) is a missing one — the two are never conflated."""
    return {
        "bar": {"instrument": str(instrument), "timeframe": str(timeframe), "timestamp": timestamp},
        "values": dict(values),
    }


def row_context_values(arrays: Optional[Mapping[str, np.ndarray]], row: int, bar: Mapping[str, object],
                       canonical: Mapping[str, object]) -> dict:
    """Validated context values of frame row ``row`` for the bar ``bar`` — the caller that holds the
    whole enriched frame (backtest) uses this one composition: context_for_row -> envelope ->
    validate_context. ``arrays`` None/empty is a supplied-empty context ({}), as before."""
    env = build_context(context_for_row(arrays or {}, row), **bar)
    return validate_context(env, bar, canonical) or {}


def validate_context(envelope, bar: Mapping[str, object], canonical: Mapping[str, object]) -> Optional[dict]:
    """The validated context values to merge beside ``canonical`` features, or None when no envelope
    was supplied (missing -> nothing merged, strategies that need it stay NO_TRADE).

    Raises ValueError when the envelope is for another bar/instrument/timeframe, carries a key not
    in CONTEXT_SCHEMA or of the wrong kind, or shadows a canonical feature name — a context value
    must never overwrite what a rule or model reads as a canonical feature.
    """
    if envelope is None:
        return None
    got = envelope.get("bar") if isinstance(envelope, Mapping) else None
    want = {"instrument": str(bar["instrument"]), "timeframe": str(bar["timeframe"]),
            "timestamp": bar["timestamp"]}
    if got != want:
        raise ValueError(f"strategy context is for bar {got!r}, not {want!r} (fail closed)")
    values = envelope.get("values")
    if not isinstance(values, Mapping):
        raise ValueError("strategy context envelope has no 'values' mapping")
    for k, v in values.items():
        kind = CONTEXT_SCHEMA.get(k)
        if kind is None:
            raise ValueError(f"strategy context key {k!r} is not in CONTEXT_SCHEMA")
        if k in canonical:
            raise ValueError(f"strategy context key {k!r} collides with a canonical feature")
        if kind == "price" and not (isinstance(v, (int, float)) and math.isfinite(float(v))):
            raise ValueError(f"strategy context {k!r} must be a finite price, got {v!r}")
        if kind == "side" and v not in (-1, 0, 1):
            raise ValueError(f"strategy context {k!r} must be -1/0/+1, got {v!r}")
        if kind == "id" and not (isinstance(v, str) and v):
            raise ValueError(f"strategy context {k!r} must be a non-empty id string, got {v!r}")
        if kind == "timestamp" and target_timestamp(v) is None:
            raise ValueError(f"strategy context {k!r} requires a valid UTC timestamp (omit if missing)")
    return dict(values)


# ── FM-143 / FM-144 / FM-145 / FM-146 ───────────────────────────────────────────────────────────

def _pattern_flag(features: Mapping[str, float], name: str) -> float:
    if name not in features:
        raise KeyError(f"pattern flag {name!r} not supplied (never defaulted)")
    flag = float(features[name])
    if not math.isfinite(flag) or flag not in (0.0, 1.0):
        raise ValueError(f"pattern flag {name!r} must be an available binary 0/1, got {features[name]!r}")
    return flag


def rejection_support(features: Mapping[str, float], direction) -> bool:
    """FM-143: a wick-rejection observation that supports ``direction`` (undirected flags never count)."""
    names = REJECTION_BUY if _direction(direction) == 1 else REJECTION_SELL
    missing = [n for n in names if n not in features]
    if missing:
        raise KeyError(f"rejection_support: schema slot(s) {missing} not supplied (never defaulted)")
    flags = [_pattern_flag(features, n) for n in names]
    return any(flag == 1.0 for flag in flags)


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
        if _pattern_flag(features, n) == 1.0:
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
    if not all(math.isfinite(float(v)) for v in (reference, radius_atr, atr_price, radius)) or not radius > 0.0:
        return None
    best = 0.0
    for k in ZONE_KINDS:
        side = float(features[f"{k}_zone_side"])
        if not math.isfinite(side) or side not in (-1, 0, 1):
            return None
        if side != d:
            continue
        hi, lo = features.get(f"{k}_zone_high"), features.get(f"{k}_zone_low")
        if hi is None or lo is None:
            return None
        if not all(math.isfinite(float(v)) for v in (hi, lo)):
            return None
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


def terminal_quote_spread_fraction(snapshot: Mapping, *, symbol: str, server: str,
                                   decision_at, max_age_seconds: float) -> Optional[float]:
    """Admit FM-262/263 to FM-146 only through their native synchronized envelope.

    A request containing bare bid/ask is a different unproven route. Freshness is
    checked again at the decision, since a valid source packet can expire in transit.
    """
    from features.mt5_measurements import CONTRACT_ID, terminal_contract
    from features.registry import load_ontology
    from features.registry.semantic_contracts import iter_identities, definition_hash
    import pandas as pd
    def quote_time(value):
        # Receipt/decision times in this native contract must carry their zone.
        stamp = target_timestamp(value)
        if stamp is None:
            return None
        return stamp if pd.Timestamp(value).tzinfo is not None else None
    if not math.isfinite(max_age_seconds) or max_age_seconds <= 0:
        raise ValueError('positive explicit quote-age policy required')
    if (not isinstance(snapshot, Mapping) or snapshot.get('contract_id') != CONTRACT_ID
            or snapshot.get('symbol') != symbol or snapshot.get('server') != server
            or snapshot.get('quote_status') != 'OK'):
        return None
    cutoff = quote_time(decision_at)
    received = quote_time(snapshot.get('received_at_utc'))
    normalized = quote_time(snapshot.get('normalized_tick_time_utc'))
    if cutoff is None or received is None or normalized is None or received > cutoff:
        return None
    byid = {s['id']: s for _,_,s in iter_identities(load_ontology())}
    native = {s['fm_id']:s for s in terminal_contract()['fields']}
    chart_basis = snapshot.get('chart_basis')
    if chart_basis not in ('BID','LAST','UNKNOWN'):
        return None
    expected_profile = f'{CONTRACT_ID}:{chart_basis}:TICK_STATE'
    pair = []
    for fid in ('FM-262','FM-263'):
        r = snapshot.get('records', {}).get(fid)
        if not isinstance(r, Mapping): return None
        stamp = quote_time(r.get('normalized_time_utc'))
        if (r.get('fm_id') != fid or r.get('valid') is not True or r.get('reason') != 'OK'
                or r.get('field') != native[fid]['canonical_field']
                or r.get('source_field') != native[fid]['terminal_source']
                or r.get('units') != native[fid]['unit']
                or r.get('measurement_profile') != expected_profile
                or r.get('sequence') != snapshot.get('sequence')
                or r.get('clock_profile_id') != snapshot.get('clock_profile_id')
                or r.get('source_time_msc') != snapshot.get('raw_tick',{}).get('time_msc')
                or isinstance(r.get('value'),bool) or not isinstance(r.get('value'),(int,float))
                or r.get('value') != snapshot.get('raw_tick',{}).get(native[fid]['canonical_field'])
                or quote_time(r.get('available_at')) != received or stamp != normalized
                or r.get('origin') != 'CURRENT' or r.get('symbol') != symbol or r.get('server') != server
                or r.get('definition_revision') != byid[fid]['version']
                or r.get('definition_hash') != definition_hash(byid[fid])
                or not r.get('clock_profile_id') or stamp is None
                or not stamp <= received <= cutoff
                or (cutoff - stamp).total_seconds() > max_age_seconds):
            return None
        pair.append(r)
    if any(pair[0].get(k) != pair[1].get(k) for k in
           ('source_time_msc','sequence','clock_profile_id','measurement_profile')):
        return None
    return quote_spread_fraction(pair[0]['value'], pair[1]['value'])

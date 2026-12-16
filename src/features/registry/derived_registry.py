"""Derived registry — deterministic normalized metrics (ATR/price-relative). Maps declared impl
names to the immutable derived_math callables (NO eval), and dispatches by declared signature.
Internal module."""
from __future__ import annotations

import inspect
from typing import Callable

from features import candle_patterns as _candle_patterns
from features import derived_math
from features.registry._loader import load_ontology
from features.smc import breaker as _smc_breaker
from features.smc import fvg as _smc_fvg
from features.smc import levels as _smc_levels
from features.smc import mitigation as _smc_mitigation
from features.smc import ob_body_zone as _smc_ob_body_zone
from features.reward_bracket import reward_risk_clears
from features import mt5_measurements as _mt5_measurements
from features import strategy_context as _strategy_context
from features.smc import order_block as _smc_order_block
from features.smc import raw_distance as _smc_raw_distance
from features.smc import rejection as _smc_rejection
from features import scale_free as _scale_free
from features import lifecycle_math as _lifecycle_math

# Declared impl name (derived_metrics.<name>.impl in the ontology) -> explicit callable.
DERIVED: dict[str, Callable] = {
    "features.lifecycle_math.lifecycle_event_age_bars": _lifecycle_math.lifecycle_event_age_bars,
    "features.lifecycle_math.lifecycle_invalidation_distance_atr": _lifecycle_math.lifecycle_invalidation_distance_atr,
    "features.lifecycle_math.parent_child_direction_agreement": _lifecycle_math.parent_child_direction_agreement,
    "features.mt5_measurements.spread_price": _mt5_measurements.spread_price,
    "features.mt5_measurements.spread_points": _mt5_measurements.spread_points,
    "derived_math.disp_strength":            derived_math.disp_strength,
    "derived_math.retest_depth":             derived_math.retest_depth,
    # FM-311 (schema v11.0): distance from the close to the broken swing level, price ATR.
    "derived_math.retest_depth_level":       derived_math.retest_depth_level,
    "derived_math.ema_spread":               derived_math.ema_spread,
    "derived_math.momentum_score":           derived_math.momentum_score,
    "derived_math.volatility_ratio":         derived_math.volatility_ratio,
    "derived_math.liquidity_distance":       derived_math.liquidity_distance,
    "derived_math.liquidity_proximity_score": derived_math.liquidity_proximity_score,
    # F-050 remediation CH-001: the two formerly name-colliding CRT quantities, now first-class.
    "derived_math.displacement_retrace":     derived_math.displacement_retrace,
    "derived_math.displacement_atr_ratio":   derived_math.displacement_atr_ratio,
    # FM-096 (2026-10-08, CH-feature-semantic-fixes-v7): signed retracement, selected over FM-027
    # by `setup.retrace_semantics`.
    "derived_math.displacement_retrace_signed": derived_math.displacement_retrace_signed,
    # GD-004 closure 2026-07-11: scoring_engine's as-wired breakout displacement input (FM-029).
    "derived_math.disp_strength_atr_rescale": derived_math.disp_strength_atr_rescale,
    # FM-030/031 (2026-07-22): scale-invariant corrections of FM-022/FM-023, selected by
    # `feature_pipeline.normalization_basis`. Registered so the identity is executable and
    # parity-testable; ontology entries stay `active: false` (no production authority, §6.5).
    "derived_math.ema_spread_atr":            derived_math.ema_spread_atr,
    "derived_math.momentum_score_atr":        derived_math.momentum_score_atr,
    # FM-070 (2026-07-31): CRT engine's live bars-since-retest-candle count, registered to
    # resolve the FM-065 candles_since_sweep name collision (see that entry's note).
    "derived_math.candles_since_retest_state": derived_math.candles_since_retest_state,
    # FM-075..FM-082 (2026-08-15, CH-htfcrt-parent-candle-smc-v1): the 8 SMC distance
    # primitives. Unlike every entry above, these are NOT in derived_math — they live in the
    # isolated features.smc package (pure, window-based Candle scanners; see that package's
    # __init__.py LAYERING/isolation note). Registered here by their real qualified impl path
    # so FORMULA_REGISTRY resolution works identically to every other derived_metrics entry.
    "features.smc.order_block.order_block_distance": _smc_order_block.order_block_distance,
    "features.smc.fvg.fvg_distance":                  _smc_fvg.fvg_distance,
    "features.smc.breaker.breaker_distance":          _smc_breaker.breaker_distance,
    "features.smc.mitigation.mitigation_block_distance": _smc_mitigation.mitigation_block_distance,
    "features.smc.levels.pdh_pdl_distance":           _smc_levels.pdh_pdl_distance,
    "features.smc.levels.eqh_eql_distance":           _smc_levels.eqh_eql_distance,
    # FM-149..152: exact source prices; no inversion of compressed distance slots.
    "features.smc.levels.pdh_level":                  _smc_levels.pdh_level,
    "features.smc.levels.pdl_level":                  _smc_levels.pdl_level,
    "features.smc.levels.eqh_level":                  _smc_levels.eqh_level,
    "features.smc.levels.eql_level":                  _smc_levels.eql_level,
    # FM-097..FM-102 (2026-10-08, CH-feature-semantic-fixes-v7, schema v7.0): zone/cluster
    # presence flags, separating "no zone" from "price on the zone edge" (both 0.0 in *_distance).
    "features.smc.order_block.order_block_present":   _smc_order_block.order_block_present,
    "features.smc.fvg.fvg_present":                   _smc_fvg.fvg_present,
    "features.smc.breaker.breaker_present":           _smc_breaker.breaker_present,
    "features.smc.mitigation.mitigation_block_present": _smc_mitigation.mitigation_block_present,
    # FM-078 / FM-100: the body zone of a touched order block. Retired from the vector at
    # schema v11.0, when the mitigation_block_* slots became the failure-swing block (FM-312/313).
    "features.smc.ob_body_zone.ob_body_zone_distance": _smc_ob_body_zone.ob_body_zone_distance,
    "features.smc.ob_body_zone.ob_body_zone_present":  _smc_ob_body_zone.ob_body_zone_present,
    "features.smc.levels.eqh_eql_present":            _smc_levels.eqh_eql_present,
    # FM-103..FM-119 (2026-10-08, CH-candle-pattern-observations-v8, schema v8.0): candle-pattern
    # observations. Per-bar scalar identities; the pipeline's vectorized mirror
    # (candle_patterns.compute_all) is parity-bound by tests/test_candle_patterns.py.
    **{f"features.candle_patterns.{_n}": getattr(_candle_patterns, _n)
       for _n in _candle_patterns.PATTERN_COLUMNS},
    # FM-120 (CH-card-identity-census-v9): morning star is a candle-geometry identity and is
    # not a member of PATTERN_COLUMNS (slots 54-70 stay that tuple; morning_star is slot 71).
    "features.candle_patterns.morning_star": _candle_patterns.morning_star,
    # FM-124..127: live rejection-block presence and distance.
    "features.smc.rejection.rejection_bull_present": _smc_rejection.rejection_bull_present,
    "features.smc.rejection.rejection_bear_present": _smc_rejection.rejection_bear_present,
    "features.smc.rejection.rejection_bull_distance": _smc_rejection.rejection_bull_distance,
    "features.smc.rejection.rejection_bear_distance": _smc_rejection.rejection_bear_distance,
    # FM-129: card reward:risk bracket. Not the live min_rr_ratio gate.
    "features.reward_bracket.reward_risk_clears": reward_risk_clears,
    # FM-143..146 (2026-10-21, CH-strategy-context): the strategy-facing context identities.
    "features.strategy_context.rejection_support":      _strategy_context.rejection_support,
    "features.strategy_context.pattern_evidence_score": _strategy_context.pattern_evidence_score,
    "features.strategy_context.zone_proximity":         _strategy_context.zone_proximity,
    "features.strategy_context.quote_spread_fraction":  _strategy_context.quote_spread_fraction,
    # FM-130..139: the un-squashed ATR distance behind each SMC *_distance slot (atanh of the slot).
    "features.smc.raw_distance.atr_distance_from_tanh": _smc_raw_distance.atr_distance_from_tanh,
    **{f"features.smc.raw_distance.{name}_distance_direct_atr":
       getattr(_smc_raw_distance, f"{name}_distance_direct_atr")
       for name in ("order_block", "fvg", "breaker", "mitigation_block", "pdh", "pdl",
                    "eqh", "eql", "rejection_bull", "rejection_bear")},
    # FM-315..334 (2026-11-23, FM-SCALE-FREE-INPUTS-V1): price-unit FMs in absolute-ATR units.
    "features.scale_free.size_over_atr": _scale_free.size_over_atr,
    "features.scale_free.level_distance_atr": _scale_free.level_distance_atr,
    "features.scale_free.points_over_atr": _scale_free.points_over_atr,
}


def compute_derived(name: str, ontology: dict | None = None, **inputs) -> float:
    """
    Compute a declared derived metric by name via the registry (NO eval).

    `inputs` are matched to the impl's signature by parameter name. For a variadic impl
    (e.g. liquidity_distance(close, atr, *levels)) pass the tail as `levels=[...]`.
    """
    ont = ontology or load_ontology()
    entry = ont["derived_metrics"][name]
    fn = DERIVED[entry["impl"]]
    sig = inspect.signature(fn)
    has_var = any(p.kind == p.VAR_POSITIONAL for p in sig.parameters.values())
    if has_var:
        fixed = [inputs[p.name] for p in sig.parameters.values()
                 if p.kind == p.POSITIONAL_OR_KEYWORD and p.name in inputs]
        return fn(*fixed, *inputs.get("levels", []))
    kwargs = {p: inputs[p] for p in sig.parameters if p in inputs}
    return fn(**kwargs)

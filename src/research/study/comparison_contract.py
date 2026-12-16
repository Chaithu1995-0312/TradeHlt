"""Research comparison guard; delegates prices, exits and costs to their owners.

This records a ruler, not a backtest or a claim of an edge. Lifecycle candidate
parameters may differ; the cohort, execution ruler and source fingerprints may not.
Full engine exits and barrier counterfactuals are deliberately separate rulers.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path


class ComparisonContractError(ValueError):
    pass


COHORT_FIELDS = ("corpus_sha256", "window", "timeframe", "direction", "horizon", "horizon_clock")
LIFECYCLE_FIELDS = (
    "body_ratio_min", "atr_multiplier_min", "retest_depth_max", "expansion_atr_min_distance",
    "max_sweep_age_candles", "retest_atr_depth_fraction", "retest_min_depth_atr_fraction",
    "max_displacement_strength", "atr_min_displacement", "score_decay_lambda",
    "pending_displacement_ttl_candles", "retrace_reset_pct",
)
SOURCE_PATHS = (
    "src/config_layer/setup.py", "src/core/position_sizing.py",
    "src/execution/primitives/multi_tp_walk.py", "src/execution/primitives/forward_walk.py",
    "src/execution/primitives/crt_exit_walk.py", "src/execution/primitives/costs.py",
    "src/research/state_entry/walk.py", "src/research/study/stack_walk.py",
    "src/research/study/timeframe_stack.py", "src/research/bar_pipeline/htf.py",
    "src/research/study/input_selection.py", "src/research/study/comparison_contract.py",
    "src/research/study/lifecycle_profiles.py", "src/features/lifecycle_math.py", "src/research/indicators.py",
    "configs/research/lifecycle_calibration_round1.json",
    "src/features/feature_pipeline.py", "configs/formulas/market_ontology.yaml",
    "src/config_layer/crt_engine_v2.py",
    "src/runtime/backtest_v2.py", "src/features/market_calendar.py",
)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def freeze_contract(*, cohort, exit_scope, version=None):
    """Snapshot current authorities. No default corpus, horizon, or exit scope.

    `full_engine` requires canonical engine exit services, including invalidation;
    `barrier_reference` is the equal-geometry all-bar selection experiment. This
    function does not assert that a caller actually used either executor.
    """
    from config_layer.production_config import (
        get_active_version, get_prod_section, load_prod_config_from_registry,
    )
    from config_layer.setup import Setup
    from research.study.stack_walk import STACK_ARM, geometry
    from research.study.timeframe_stack import FEATURE_WINDOWS

    if set(cohort) != set(COHORT_FIELDS) or any(v is None or v == "" for v in cohort.values()):
        raise ComparisonContractError(f"explicit cohort fields required: {COHORT_FIELDS}")
    if exit_scope not in {"full_engine", "barrier_reference"}:
        raise ComparisonContractError("explicit full_engine or barrier_reference scope required")
    v = version or get_active_version()
    setup = asdict(Setup.from_prod_config(v))
    cfg = load_prod_config_from_registry(v, "XAUUSD")
    g = asdict(geometry(v))
    # The effective CRT configuration includes instrument overrides; do not use
    # raw section values for actual engine stop/target settings.
    g.update(sl_atr_buffer=float(cfg.sl_atr_buffer), tp1_mult=float(cfg.tp1_atr_multiplier),
             tp2_mult=float(cfg.tp2_atr_multiplier))
    if setup["entry_semantics"] != "approval_bar_close" or setup["sl_anchor"] != "sweep_extreme":
        raise ComparisonContractError("primary lifecycle basis requires approval_bar_close / sweep_extreme")
    if g["partial_fraction"] != 0 or setup["tp1_partial"] or STACK_ARM != "sl_first":
        raise ComparisonContractError("primary basis requires TP2-only and stop-first")
    root = Path(__file__).resolve().parents[3]
    source_paths = set(SOURCE_PATHS)
    for package in ("src/config_layer", "src/features", "src/execution", "src/core", "src/engines"):
        source_paths.update(p.relative_to(root).as_posix() for p in (root / package).rglob("*.py"))
    # Candidate lifecycle numbers are separate from the frozen execution basis.
    from config_layer.crt_setup_handover import _primitive

    effective = _primitive(asdict(cfg))
    candidate_parameters = {k: effective.pop(k) for k in LIFECYCLE_FIELDS}
    setup.pop("retrace_reset_pct")
    setup.pop("version")
    basis = {
        "cohort": dict(cohort), "instrument": "XAUUSD", "exit_scope": exit_scope,
        "setup": setup, "geometry": g,
        "setup_spec": {k: value for k, value in get_prod_section("setup", version=v).items()
                       if k not in LIFECYCLE_FIELDS},
        "fixed_effective_crt_config": effective,
        "feature_pipeline_spec": get_prod_section("feature_pipeline", version=v),
        "feature_window_overrides": _primitive(FEATURE_WINDOWS),
        "geometry_id": "engine_structural" if exit_scope == "full_engine" else "fixed_atr",
        "risk_basis": "journal_initial_sl_after_existing_floor" if exit_scope == "full_engine"
                      else "kernel_initial_risk_distance",
        "reference_level": "sweep_extreme" if exit_scope == "full_engine" else "entry_close_atr",
        "walk_kernel": "crt_exit_walk" if exit_scope == "full_engine" else "multi_tp_walk",
        "entry_price": "approval_bar_close" if exit_scope == "full_engine" else "observation_close",
        "first_exit_bar": "bar_after_entry_close", "barrier_arm": STACK_ARM,
        "tie_break": "canonical_engine_precedence" if exit_scope == "full_engine" else "production",
        "stop_gap_fill": "canonical_runtime_ledger" if exit_scope == "full_engine" else "opening_price",
        "timeout": "engine_services" if exit_scope == "full_engine" else "horizon_mark_to_close",
        "structural_invalidation": "engine_config" if exit_scope == "full_engine" else "disabled",
        "cost_spec": get_prod_section("instrument_specs", version=v)["XAUUSD"],
        "backtest_spec": get_prod_section("backtest", version=v),
        "planner_spec": get_prod_section("execution_planner", version=v),
        "source_sha256": {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in sorted(source_paths)},
    }
    return {"contract_id": "FM-LIFECYCLE-COMPARISON-V1", "version": v,
            "basis": basis, "basis_sha256": _digest(basis),
            "candidate_parameters": candidate_parameters,
            "economic_claims_allowed": False, "execution_verified": False}


def require_comparable(left, right):
    """Reject corrupted or different rulers before ranking their outcomes."""
    for contract in (left, right):
        if contract.get("contract_id") != "FM-LIFECYCLE-COMPARISON-V1":
            raise ComparisonContractError("unsupported or missing comparison contract")
        if set(contract.get("candidate_parameters", {})) != set(LIFECYCLE_FIELDS):
            raise ComparisonContractError("only declared lifecycle candidate parameters may vary")
        if contract.get("basis_sha256") != _digest(contract.get("basis")):
            raise ComparisonContractError("comparison basis fingerprint mismatch")
    if left["basis"] != right["basis"]:
        changed = sorted(k for k in set(left["basis"]) | set(right["basis"])
                         if left["basis"].get(k) != right["basis"].get(k))
        raise ComparisonContractError(f"incomparable execution/cohort basis: {changed}")

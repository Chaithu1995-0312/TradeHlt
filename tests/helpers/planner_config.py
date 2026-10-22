"""Complete ExecutionPlannerV1_2 config for tests (EPIC-84: the planner has no defaults).

``LEGACY_PLANNER_VALUES_2026_09_28`` is exactly the former module-level
``execution_planner.DEFAULT_CONFIG`` (removed 2026-09-28; it was merged UNDER every config so a
missing key silently took these code values). Tests that relied on it keep the same inputs,
now declared here. Production builds the planner config with
``execution_planner.planner_config_from_production``. TEST FIXTURE ONLY.
"""
from __future__ import annotations

LEGACY_PLANNER_VALUES_2026_09_28 = {
    "ttl_breakout_sec": 180,
    "ttl_pullback_sec": 300,
    "ttl_reversal_sec": 120,
    "ttl_liq_sweep_sec": 240,
    "ttl_continuation_sec": 180,
    "ttl_unknown_sec": 180,
    "risk_percent": 0.5,
    "precision_default": 8,
    "precision_overrides": {"XAUUSD": 2, "BTCUSDT": 2, "ETHUSDT": 2},
    "default_account_balance": 10_000.0,
    "reject_unknown_intent": True,
    # Added 2026-10-03 (CH-planner-liq-sweep-direction); not part of the former DEFAULT_CONFIG.
    # legacy_unsigned is the pre-existing classifier behaviour.
    "liq_sweep_semantics": "legacy_unsigned",
    "breakout_disp_threshold": 1.5,
    # 2026-10-21 config-first: intent numbers + LIQ_SWEEP offset (were literals in the planner)
    "pullback_retest_depth_min": 0.3,
    "pullback_retest_depth_max": 0.7,
    "pullback_max_candles_since_sweep": 5,
    "breakout_body_ratio_min": 0.6,
    "liq_sweep_limit_offset_atr": 0.1,
    "gate_weight_intent": 0.35,
    "gate_weight_vol": 0.20,
    "gate_weight_liquidity": 0.20,
    "gate_weight_structure": 0.25,
    "gate_approval_threshold": 0.55,
    # gate_intelligence shape numbers (were literals in core/gate_intelligence.py)
    "gate_vol_atr_basis": "legacy_relative",
    "intent_breakout_body_weight": 0.5, "intent_breakout_disp_weight": 0.5, "intent_breakout_disp_scale": 3.0,
    "intent_pullback_depth_center": 0.5, "intent_pullback_depth_slope": 2.0, "intent_pullback_recency_bars": 10.0,
    "intent_pullback_depth_weight": 0.6, "intent_pullback_recency_weight": 0.4,
    "intent_sweep_weight": 0.5, "intent_double_sweep_weight": 0.5,
    "vol_peak_ratio": 1.0, "vol_decay_span": 2.0,
    "liquidity_volume_saturation_ratio": 2.0, "liquidity_sweep_weight": 0.5, "liquidity_volume_weight": 0.5,
    "structure_alignment_weight": 0.6, "structure_disp_weight": 0.4, "structure_disp_scale": 3.0,
    "absent_input_values": {"volume": 0.0, "volume_ma20": 0.0, "lowest_low_20": 0.0, "lowest_low_5": 0.0,
                            "highest_high_20": 0.0, "highest_high_5": 0.0},
}


def planner_test_config(**overrides) -> dict:
    """A complete planner config: legacy values + overrides (fresh dicts each call)."""
    cfg = dict(LEGACY_PLANNER_VALUES_2026_09_28)
    cfg["precision_overrides"] = dict(cfg["precision_overrides"])
    cfg.update(overrides)
    return cfg

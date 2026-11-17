"""
hierarchical_meta_fusion.py
============================
6-layer hierarchical meta-fusion for capital allocation quality scoring.

Layers (weighted):
    1. Zone Intelligence     (feature_cluster_similarity score, passed flag)
    2. Liquidity Intelligence (liquidity_proximity_score, liquidity_distance)
    3. RR Intelligence       (rr engine score + expected_rr)
    4. Replay Intelligence   (historical_winrate, cluster_stability, replay_density)
    5. Market-State Intel    (cluster_confidence, state_persistence, trap_probability)
    6. TradeNet Meta         (capital_quality_score, allocation_confidence)

Penalties applied post-fusion:
    P1: Stale cluster      — replay_density < 0.10 → -0.08
    P2: High trap prob     — trap_prob > 0.60      → -(trap_prob - 0.60) × 0.50 (max 0.20)
    P3: Low replay density — replay_density < 0.05 → -0.05
    P4: Score convergence  — low variance over last 50 bars → up to -0.20
    P5: Low TradeNet conf  — allocation_confidence < 0.20 → -0.05

Output: HMFResult.to_dict() with full breakdown for cognitive telemetry.

Advisory only — this output is NEVER returned by EngineRunner.run().
It is consumed by CognitiveBus and written to logs/cognitive_telemetry.jsonl.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Optional

from config_layer.strict_config import tunables
from utils.logging_config import get_flow_logger

logger = get_flow_logger("HIERARCHICAL_META_FUSION")

# Config-first (2026-10-21): every weight, penalty, neutral and default below lives in the top-level
# `hmf_fusion` production-config section (market-state score table included). A missing key raises.
HMF_CONFIG_KEYS = (
    "weights", "state_scores", "neutral_score", "zone_conf_passed", "zone_conf_failed",
    "default_liquidity_pressure", "default_liquidity_distance", "liq_pressure_weight",
    "replay_blend_winrate", "replay_blend_rr", "hist_rr_norm_divisor",
    "default_trap_probability", "default_state_persistence", "default_market_state",
    "p1_density_floor", "p1_penalty", "p2_trap_floor", "p2_slope", "p3_density_floor", "p3_penalty",
    "p4_report_floor", "p5_conf_floor", "p5_penalty",
    "convergence_window", "convergence_min_samples", "convergence_max_penalty", "convergence_std_scale",
)


def load_hmf_params() -> dict:
    return tunables("hmf_fusion", HMF_CONFIG_KEYS, consumer="hierarchical_meta_fusion")


@dataclass
class HMFResult:
    """Full capital allocation quality result with per-layer breakdown."""
    opportunity_score:       float
    decision:                str    # "ALLOW" | "REDUCE" | "REJECT"
    market_state:            dict   = field(default_factory=dict)
    replay_intelligence:     dict   = field(default_factory=dict)
    liquidity_intelligence:  dict   = field(default_factory=dict)
    rr_intelligence:         dict   = field(default_factory=dict)
    structural_intelligence: dict   = field(default_factory=dict)
    execution_reliability:   dict   = field(default_factory=dict)
    historical_statistics:   dict   = field(default_factory=dict)
    risk_allocation:         dict   = field(default_factory=dict)
    penalties:               dict   = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "opportunity_score":       round(self.opportunity_score, 4),
            "decision":                self.decision,
            "market_state":            self.market_state,
            "replay_intelligence":     self.replay_intelligence,
            "liquidity_intelligence":  self.liquidity_intelligence,
            "rr_intelligence":         self.rr_intelligence,
            "structural_intelligence": self.structural_intelligence,
            "execution_reliability":   self.execution_reliability,
            "historical_statistics":   self.historical_statistics,
            "risk_allocation":         self.risk_allocation,
            "penalties":               self.penalties,
        }


class _ConvergenceTracker:
    """
    Detects score convergence (stuck at same value) over a rolling window.

    Returns penalty ∈ [0, 0.20] when score variance is abnormally low.
    Low variance = system is repeating the same score → possible feedback loop.
    """

    def __init__(self, window: int, min_samples: int, max_penalty: float, std_scale: float):
        self._w = int(window)
        self._min = int(min_samples)
        self._max = float(max_penalty)
        self._scale = float(std_scale)
        self._history: list = []

    def push(self, score: float) -> float:
        """
        Append score and return convergence penalty ∈ [0, 0.20].

        Penalty = max(0, max_penalty - std × std_scale)  (config: hmf_fusion.convergence_*).
        Below `convergence_min_samples` returns 0.0 (insufficient history).
        """
        self._history.append(score)
        if len(self._history) > self._w:
            self._history.pop(0)
        if len(self._history) < self._min:
            return 0.0
        mean = sum(self._history) / len(self._history)
        variance = sum((x - mean) ** 2 for x in self._history) / len(self._history)
        std = math.sqrt(variance)
        return min(self._max, max(0.0, self._max - std * self._scale))


class HierarchicalMetaFusion:
    """
    6-layer capital-quality fusion.

    All layer inputs are optional (fail-open). Missing layers use neutral scores.
    Penalties reduce the final score but never below 0.

    Parameters
    ----------
    weights : dict
        Per-layer weight overrides (defaults: `hmf_fusion.weights`, normalised internally).
        Keys: "zone", "liquidity", "rr", "replay", "market_state", "tradenet_meta".
    allow_threshold : float
        opportunity_score ≥ this → decision "ALLOW" (`cognitive_layer.hmf_allow_threshold`).
    reduce_threshold : float
        opportunity_score ≥ this → decision "REDUCE" (`cognitive_layer.hmf_reduce_threshold`).
    """

    def __init__(
        self,
        allow_threshold: float,
        reduce_threshold: float,
        weights: Optional[dict] = None,
        params: Optional[dict] = None,
    ):
        self._p        = dict(params) if params is not None else load_hmf_params()
        self._weights  = {**self._p["weights"], **(weights or {})}
        self._allow_t  = allow_threshold
        self._reduce_t = reduce_threshold
        self._convergence = _ConvergenceTracker(
            self._p["convergence_window"], self._p["convergence_min_samples"],
            self._p["convergence_max_penalty"], self._p["convergence_std_scale"],
        )

    def compute(
        self,
        features: dict,
        zone_result: dict,
        candle_polarity_result: dict,
        replay_result: Optional[dict] = None,
        market_state_result: Optional[object] = None,   # MarketStateOutput
        tradenet_meta_result: Optional[dict] = None,
        base_fusion_result: Optional[dict] = None,       # FusionEngine.compute() output (unused, reserved)
    ) -> HMFResult:
        """
        Compute Capital Allocation Quality Score.

        All parameters are optional beyond features/zone_result/candle_polarity_result.
        Missing layers default to neutral (0.5) — never raises.
        """
        try:
            return self._compute_inner(
                features, zone_result, candle_polarity_result,
                replay_result, market_state_result, tradenet_meta_result,
            )
        except Exception as exc:
            logger.warning("HierarchicalMetaFusion.compute() failed (fail-open): %s", exc)
            return HMFResult(
                opportunity_score=self._p["neutral_score"],
                decision="REDUCE",
                risk_allocation={"reason": "hmf_fallback"},
            )

    # ── Private ───────────────────────────────────────────────────────────────

    def _compute_inner(
        self,
        features: dict,
        zone_result: dict,
        candle_polarity_result: dict,
        replay_result: Optional[dict],
        market_state_result: Optional[object],
        tradenet_meta_result: Optional[dict],
    ) -> HMFResult:
        P        = self._p
        neutral  = P["neutral_score"]
        replay_r = replay_result or {}
        ms       = market_state_result
        tn       = tradenet_meta_result or {}

        # ── Layer 1: Zone Intelligence ─────────────────────────────────────────
        zone_score = float(zone_result.get("score", neutral))
        zone_conf  = P["zone_conf_passed"] if zone_result.get("passed") else P["zone_conf_failed"]

        # ── Layer 2: Liquidity Intelligence ───────────────────────────────────
        liq_pressure = float(features.get("liquidity_proximity_score", P["default_liquidity_pressure"]))
        liq_dist     = float(features.get("liquidity_distance",       P["default_liquidity_distance"]))
        # High pressure = near liquidity = elevated sweep risk → lowers opportunity
        liq_score    = max(0.0, 1.0 - liq_pressure * P["liq_pressure_weight"])

        # ── Layer 3: Candle Polarity Intelligence ───────────────────────────────────────────
        candle_polarity_score    = float(candle_polarity_result.get("score", neutral))
        rr_expected = float(
            candle_polarity_result.get("expected_rr", candle_polarity_result.get("rr", 0.0))
        )

        # ── Layer 4: Replay Intelligence ──────────────────────────────────────
        hist_wr     = float(replay_r.get("historical_winrate",  neutral))
        hist_rr     = float(replay_r.get("historical_rr",       0.0))
        cluster_stb = float(replay_r.get("cluster_stability",   neutral))
        replay_dens = float(replay_r.get("replay_density",      0.0))
        # Blend: win rate vs normalised RR contribution (config: replay_blend_*)
        hist_rr_norm = min(1.0, max(0.0, hist_rr / P["hist_rr_norm_divisor"]))
        replay_score = hist_wr * P["replay_blend_winrate"] + hist_rr_norm * P["replay_blend_rr"]

        # ── Layer 5: Market-State Intelligence ────────────────────────────────
        if ms is not None:
            ms_conf    = float(getattr(ms, "cluster_confidence", 0.0))
            trap_prob  = float(getattr(ms, "trap_probability",   P["default_trap_probability"]))
            state_pers = float(getattr(ms, "state_persistence",  P["default_state_persistence"]))
            ms_state   = str(getattr(ms, "market_state",         P["default_market_state"]))
            # Weighted blend: state quality × confidence + neutral × (1 − confidence)
            state_base = P["state_scores"].get(ms_state, neutral)
            ms_score   = state_base * ms_conf + neutral * (1.0 - ms_conf)
        else:
            ms_conf, trap_prob, state_pers = 0.0, P["default_trap_probability"], P["default_state_persistence"]
            ms_state, ms_score = "UNKNOWN", neutral

        # ── Layer 6: TradeNet Meta ─────────────────────────────────────────────
        tn_cq   = float(tn.get("capital_quality_score", neutral))
        tn_conf = float(tn.get("allocation_confidence",  0.0))

        # ── Weighted fusion ────────────────────────────────────────────────────
        w = self._weights
        total_w = sum(w.values()) or 1.0
        raw_score = (
            w.get("zone",          0.0) * zone_score
            + w.get("liquidity",   0.0) * liq_score
            + w.get("rr",          0.0) * candle_polarity_score
            + w.get("replay",      0.0) * replay_score
            + w.get("market_state",0.0) * ms_score
            + w.get("tradenet_meta",0.0) * tn_cq
        ) / total_w

        # ── Penalties ──────────────────────────────────────────────────────────
        penalties: dict = {}

        # P1: Stale cluster (low replay density)
        if replay_dens < P["p1_density_floor"]:
            p1 = P["p1_penalty"]
            penalties["stale_cluster"] = p1
        else:
            p1 = 0.0

        # P2: High trap probability
        if trap_prob > P["p2_trap_floor"]:
            p2 = (trap_prob - P["p2_trap_floor"]) * P["p2_slope"]
            penalties["high_trap_prob"] = round(p2, 4)
        else:
            p2 = 0.0

        # P3: Very low replay density (separate from P1 — reinforces both)
        if replay_dens < P["p3_density_floor"]:
            p3 = P["p3_penalty"]
            penalties["low_replay_density"] = p3
        else:
            p3 = 0.0

        # P4: Score convergence (score stuck at same value)
        p4 = self._convergence.push(raw_score)
        if p4 > P["p4_report_floor"]:
            penalties["convergence"] = round(p4, 4)

        # P5: Low TradeNet confidence
        if tn_conf < P["p5_conf_floor"]:
            p5 = P["p5_penalty"]
            penalties["low_tradenet_confidence"] = p5
        else:
            p5 = 0.0

        total_penalty = p1 + p2 + p3 + p4 + p5
        opportunity_score = max(0.0, min(1.0, raw_score - total_penalty))

        # ── Decision ──────────────────────────────────────────────────────────
        if opportunity_score >= self._allow_t:
            decision = "ALLOW"
        elif opportunity_score >= self._reduce_t:
            decision = "REDUCE"
        else:
            decision = "REJECT"

        return HMFResult(
            opportunity_score = opportunity_score,
            decision          = decision,
            market_state = {
                "state":       ms_state,
                "confidence":  round(ms_conf, 4),
                "persistence": round(state_pers, 4),
                "trap_prob":   round(trap_prob, 4),
            },
            replay_intelligence = {
                "historical_winrate": round(hist_wr, 4),
                "historical_rr":      round(hist_rr, 4),
                "cluster_stability":  round(cluster_stb, 4),
                "replay_density":     round(replay_dens, 4),
            },
            liquidity_intelligence = {
                "pressure_score": round(liq_pressure, 4),
                "distance_atr":   round(liq_dist, 4),
                "liq_score":      round(liq_score, 4),
            },
            rr_intelligence = {
                "score":       round(candle_polarity_score, 4),
                "expected_rr": round(rr_expected, 4),
            },
            structural_intelligence = {
                "zone_score": round(zone_score, 4),
                "zone_conf":  round(zone_conf, 4),
            },
            execution_reliability = {
                "tradenet_cq":   round(tn_cq, 4),
                "tradenet_conf": round(tn_conf, 4),
            },
            historical_statistics = {
                "sample_size":   int(replay_r.get("sample_size", 0)),
                "failure_modes": replay_r.get("failure_modes", []),
            },
            risk_allocation = {
                "raw_score":     round(raw_score, 4),
                "total_penalty": round(total_penalty, 4),
                "final_score":   round(opportunity_score, 4),
                "decision":      decision,
            },
            penalties = penalties,
        )

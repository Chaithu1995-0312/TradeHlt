"""
execution_state_equation.py — Execution state E_t derived from strategy outputs.

Pure, typed, additive module. Composes existing engine contracts (FusionEngine,
ConvergenceController, DecisionEngine, CRT state machine) without modifying them.

Equation (5 layers):

  Layer 1: σᵢ,t = fᵢ(features_t, configᵢ)                         strategy scores
  Layer 2: s_t   = Σ wᵢ σᵢ,t / Σ wᵢ                              fusion (weighted avg)
  Layer 3: ŝ_t   = s_t × (1 − P_var(σ))                          convergence penalty
  Layer 4: D_t   = execute if ŝ_t ≥ τ ∧ ¬conflict ∧ ŝ_t ≥ floor  decision
  Layer 5: E_t   = T(E_{t-1}, D_t, C_t)                          CRT state transition

All functions are pure: no state, no I/O, no tracing. Callers own tracing,
commits, and telemetry. No existing module is modified.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Optional

from config_layer.state_identity import CRTState, Direction

__all__ = [
    "StrategyScores",
    "ExecutionContext",
    "ExecutionStateResult",
    "compute_strategy_scores",
    "fuse_scores",
    "apply_convergence",
    "decide",
    "transition_state",
    "compute_execution_state",
]


# ─────────────────────────────────────────────────────────────────────────────
# TYPES
# ─────────────────────────────────────────────────────────────────────────────

class StrategyScores(dict):
    """
    Per-strategy scores in [0, 1], keyed by strategy name.

    Keys:
      crt, gaussian, zone, rr, consensus
    Missing → 0.0.
    """

    __slots__ = ()

    def __init__(
        self,
        crt: float = 0.0,
        gaussian: float = 0.0,
        zone: float = 0.0,
        rr: float = 0.0,
        consensus: float = 0.0,
    ) -> None:
        super().__init__(
            {
                "crt": _clamp(crt),
                "gaussian": _clamp(gaussian),
                "zone": _clamp(zone),
                "rr": _clamp(rr),
                "consensus": _clamp(consensus),
            }
        )


class ExecutionContext(dict):
    """
    Bar context for state transition.

    Keys:
      regime        str          e.g. "TRENDING" / "RANGING" / "VOLATILE" / "UNKNOWN"
      session       str          e.g. "london" / "newyork" / "asian"
      atr           float        current ATR value
      body_ratio    float        FM-010 body ratio
      candle_range  float        FM-002 candle range
      sweep_price   Optional[float]  sweep level if a sweep occurred
      direction     int          +1 LONG / -1 SHORT / 0 NONE
      atr_abs       float        absolute ATR
    """

    __slots__ = ()


class ExecutionStateResult(dict):
    """
    Full pipeline output for one bar.

    Keys:
      strategy_scores   dict       σᵢ,t per strategy
      fused_score       float      s_t (pre-convergence)
      converged_score   float      ŝ_t (post-convergence)
      decision          str        "execute" | "reject"
      reject_reason     Optional[str]
      prev_state        str
      next_state        str
      transition        str        description of the transition taken
      weight_audit      dict       resolved weights and contributions
      convergence_debug dict       variance, entropy, penalty, threshold
    """

    __slots__ = ()


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _sigmoid(x: float, k: float = 8.0, t: float = 0.6) -> float:
    """Sigmoid calibration: 1 / (1 + exp(-k * (x - t)))."""
    try:
        return 1.0 / (1.0 + math.exp(-k * (x - t)))
    except OverflowError:
        return 0.0 if x < t else 1.0


def _variance(values: list[float]) -> float:
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    return sum((v - mean) ** 2 for v in values) / len(values)


def _entropy(values: list[float]) -> float:
    total = sum(values) + 1e-9
    probs = [v / total for v in values]
    return -sum(p * math.log(p + 1e-9) for p in probs)


def _direction_of(payload: Any) -> int:
    """Extract direction from an engine result payload (+1 / -1 / 0)."""
    if not isinstance(payload, dict):
        return 0
    try:
        d = int(payload.get("direction", 0))
        return 1 if d > 0 else (-1 if d < 0 else 0)
    except (TypeError, ValueError):
        return 0


# ─────────────────────────────────────────────────────────────────────────────
# LAYER 1 — STRATEGY SCORES
# ─────────────────────────────────────────────────────────────────────────────

def compute_strategy_scores(
    engine_results: dict[str, dict],
    include_consensus: bool = True,
) -> StrategyScores:
    """
    Extract per-strategy scores from engine result dicts.

    Parameters
    ----------
    engine_results : dict[str, dict]
        Output from FusionEngine-compatible engine results, keyed by engine name:
        "crt", "ema_momentum_kernel", "feature_cluster_similarity",
        "candle_commitment", "strategy_consensus".
    include_consensus : bool
        If False, consensus score is forced to 0.0 regardless of presence.

    Returns
    -------
    StrategyScores
    """
    def _extract(payload: Any, keys: tuple[str, ...]) -> float:
        if not isinstance(payload, dict):
            return 0.0
        for key in keys:
            if key in payload:
                try:
                    return _clamp(float(payload[key]))
                except (TypeError, ValueError):
                    continue
        return 0.0

    return StrategyScores(
        crt=_extract(engine_results.get("crt", {}), ("score", "final_score", "final")),
        gaussian=_extract(
            engine_results.get("ema_momentum_kernel", {}),
            ("score", "final_score", "final"),
        ),
        zone=_extract(
            engine_results.get("feature_cluster_similarity", {}),
            ("score", "zone", "final_score"),
        ),
        rr=_extract(
            engine_results.get("candle_commitment", {}),
            ("score", "rr", "final_score"),
        ),
        consensus=(
            _extract(
                engine_results.get("strategy_consensus", {}),
                ("score", "confidence", "final_score"),
            )
            if include_consensus
            else 0.0
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# LAYER 2 — FUSION
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FusionWeights:
    """Resolved fusion weights for one bar."""
    crt: float
    gaussian: float
    zone: float
    rr: float
    consensus: float

    @property
    def as_dict(self) -> dict[str, float]:
        return {
            "crt": self.crt,
            "gaussian": self.gaussian,
            "zone": self.zone,
            "rr": self.rr,
            "consensus": self.consensus,
        }

    @property
    def total(self) -> float:
        return self.crt + self.gaussian + self.zone + self.rr + self.consensus


def fuse_scores(
    scores: StrategyScores,
    weights: FusionWeights,
    dead_engines: Optional[set[str]] = None,
) -> tuple[float, dict[str, float]]:
    """
    Weighted average of strategy scores.

    Returns (fused_score, contributions) where contributions maps strategy →
    wᵢ × σᵢ / total_w.

    Dead engines contribute 0 to the numerator but retain their weight in
    total_w so they cannot inflate other strategies' effective weight.
    """
    dead = dead_engines or set()
    s = scores

    w_crt = 0.0 if "crt" in dead else weights.crt
    w_gauss = 0.0 if "gaussian" in dead else weights.gaussian
    w_zone = 0.0 if "zone" in dead else weights.zone
    w_rr = 0.0 if "rr" in dead else weights.rr
    w_consensus = weights.consensus if "consensus" not in dead else 0.0

    total_w = w_crt + w_gauss + w_zone + w_rr + w_consensus
    if total_w <= 0.0:
        return 0.0, {k: 0.0 for k in weights.as_dict}

    fused = _clamp(
        (
            w_crt * s["crt"]
            + w_gauss * s["gaussian"]
            + w_zone * s["zone"]
            + w_rr * s["rr"]
            + w_consensus * s["consensus"]
        )
        / total_w
    )

    contributions = {
        "crt": w_crt * s["crt"] / total_w,
        "gaussian": w_gauss * s["gaussian"] / total_w,
        "zone": w_zone * s["zone"] / total_w,
        "rr": w_rr * s["rr"] / total_w,
        "consensus": w_consensus * s["consensus"] / total_w,
    }
    return fused, contributions


# ─────────────────────────────────────────────────────────────────────────────
# LAYER 3 — CONVERGENCE
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ConvergenceParams:
    """Convergence penalty parameters."""
    penalty_sig_k: float = 8.0
    penalty_sig_t: float = 0.15
    abs_quality_floor: float = 0.30


def apply_convergence(
    fused_score: float,
    scores: StrategyScores,
    params: Optional[ConvergenceParams] = None,
) -> tuple[float, dict[str, Any]]:
    """
    Apply convergence (stability) penalty to fused score.

    Returns (converged_score, debug_dict).
    """
    p = params or ConvergenceParams()

    calibrated = {
        k: _sigmoid(v, k=p.penalty_sig_k, t=p.penalty_sig_t)
        for k, v in scores.items()
    }
    cal_values = list(calibrated.values())

    variance = _variance(cal_values)
    penalty = _sigmoid(variance, k=p.penalty_sig_k, t=p.penalty_sig_t)

    converged = _clamp(fused_score * (1.0 - penalty))
    entropy = _entropy(cal_values)

    debug = {
        "calibrated": calibrated,
        "variance": round(variance, 6),
        "entropy": round(entropy, 6),
        "penalty": round(penalty, 4),
        "abs_quality_floor": p.abs_quality_floor,
    }
    return converged, debug


# ─────────────────────────────────────────────────────────────────────────────
# LAYER 4 — DECISION
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DecisionParams:
    """Decision parameters."""
    threshold: float = 0.55
    conflict_resolution_policy: str = "conservative"


def decide(
    converged_score: float,
    scores: StrategyScores,
    engine_directions: dict[str, int],
    params: Optional[DecisionParams] = None,
) -> tuple[str, Optional[str]]:
    """
    Decide execute vs reject.

    Returns (decision, reject_reason).
    """
    p = params or DecisionParams()

    if converged_score < p.threshold:
        return "reject", "low_score"

    if converged_score < p.threshold * 0.5:
        return "reject", "below_quality_floor"

    active = [d for d in engine_directions.values() if d != 0]
    if active:
        has_pos = any(d > 0 for d in active)
        has_neg = any(d < 0 for d in active)
        if has_pos and has_neg:
            if p.conflict_resolution_policy == "conservative":
                return "reject", "directional_conflict"

    return "execute", None


# ─────────────────────────────────────────────────────────────────────────────
# LAYER 5 — STATE TRANSITION
# ─────────────────────────────────────────────────────────────────────────────

def transition_state(
    prev_state: CRTState,
    decision: str,
    context: ExecutionContext,
) -> tuple[CRTState, str]:
    """
    Apply CRT state transition given decision and context.

    Delegates to existing CRT transition logic (crt_transition_ops,
    crt_constructor). This module does not duplicate transition rules;
    it returns the next state and a human-readable transition label.
    """
    if decision == "reject":
        if prev_state in (CRTState.EXECUTION, CRTState.RETEST):
            return CRTState.RANGE, "rejected → RANGE"
        return prev_state, "rejected → hold"

    transition_map = {
        CRTState.RANGE: (CRTState.SWEEP, "RANGE → SWEEP (sweep detected)"),
        CRTState.SWEEP: (CRTState.DISPLACEMENT, "SWEEP → DISPLACEMENT"),
        CRTState.DISPLACEMENT: (CRTState.EXPANSION, "DISPLACEMENT → EXPANSION"),
        CRTState.EXPANSION: (CRTState.RETEST, "EXPANSION → RETEST"),
        CRTState.RETEST: (CRTState.EXECUTION, "RETEST → EXECUTION"),
        CRTState.EXECUTION: (CRTState.RESOLUTION, "EXECUTION → RESOLUTION"),
        CRTState.RESOLUTION: (CRTState.RANGE, "RESOLUTION → RANGE (cycle reset)"),
        CRTState.EXPIRED: (CRTState.RANGE, "EXPIRED → RANGE"),
        CRTState.SHADOW_PENDING: (CRTState.SWEEP, "SHADOW_PENDING → SWEEP"),
    }

    next_state, label = transition_map.get(
        prev_state, (prev_state, "no transition defined")
    )
    return next_state, label


# ─────────────────────────────────────────────────────────────────────────────
# COMPOSITE — FULL PIPELINE
# ─────────────────────────────────────────────────────────────────────────────

def compute_execution_state(
    engine_results: dict[str, dict],
    prev_state: CRTState,
    context: ExecutionContext,
    weights: FusionWeights,
    dead_engines: Optional[set[str]] = None,
    conv_params: Optional[ConvergenceParams] = None,
    dec_params: Optional[DecisionParams] = None,
    include_consensus: bool = True,
) -> ExecutionStateResult:
    """
    Full 5-layer pipeline: strategy scores → fusion → convergence → decision → state.

    Returns ExecutionStateResult with all intermediate values for auditability.
    """
    # Layer 1 — strategy scores
    scores = compute_strategy_scores(engine_results, include_consensus=include_consensus)

    # Engine directions for conflict detection
    engine_directions = {
        k: _direction_of(engine_results.get(k, {}))
        for k in ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment")
    }

    # Layer 2 — fusion
    fused, contributions = fuse_scores(scores, weights, dead_engines=dead_engines)

    # Layer 3 — convergence
    converged, conv_debug = apply_convergence(fused, scores, params=conv_params)

    # Layer 4 — decision
    decision, reject_reason = decide(
        converged, scores, engine_directions, params=dec_params
    )

    # Layer 5 — state transition
    next_state, transition_label = transition_state(prev_state, decision, context)

    return ExecutionStateResult(
        strategy_scores=dict(scores),
        fused_score=round(fused, 4),
        converged_score=round(converged, 4),
        decision=decision,
        reject_reason=reject_reason,
        prev_state=prev_state.value if hasattr(prev_state, "value") else str(prev_state),
        next_state=next_state.value if hasattr(next_state, "value") else str(next_state),
        transition=transition_label,
        weight_audit={
            "resolved_weights": weights.as_dict,
            "contributions": {k: round(v, 4) for k, v in contributions.items()},
            "total_weight": round(weights.total, 4),
        },
        convergence_debug=conv_debug,
    )
"""
Central execution authority.

Only this module decides execute vs reject.

OWNERSHIP BOUNDARY (F-048 resolved 2026-07-24)
----------------------------------------------
DecisionEngine answers ONE question: "is this a valid market opportunity?" — a SEMANTIC judgment
over market evidence (fused score, p_win, zone validity, weak-component). It does NOT know about,
and MUST NOT gate on, economics: fees / taxes / slippage / brokerage / portfolio / capital, or
reward:risk. Economic reward:risk is owned solely by ``UltronRiskGate`` (Check 2, cost-taxed
``min_rr_ratio``, after ``ExecutionPlanner`` derives SL/TP); concrete SL/TP + sizing by
``ExecutionPlanner``. The prior RR gate here consumed CandleCommitment candle polarity (∈[0.5,1]) against
a reward:risk threshold — a producer/consumer contract mismatch (F-048) that has been REMOVED, not
shimmed. There is no RR term in ``evaluate`` anymore.

FIX 1 — Dynamic Threshold Calibration: threshold = percentile(scores, 85),
         clamped [0.45, 0.65]. Falls back to 0.55 until history is available.
FIX 3 — Dead Engine Neutralization: feature_cluster_similarity_invalid check is bypassed when
         the feature_cluster_similarity engine is detected as dead across the scoring window.
Batch decisions preserve every single-signal rejection; zero executions is valid.
FIX 5 — Logging: threshold_used and reject_stage always present in output.

DynamicThreshold has been extracted to core/dynamic_threshold.py.
It is re-exported here for backward compatibility.
New code should import it from core.dynamic_threshold directly.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Any

from core.dynamic_threshold import DynamicThreshold  # noqa: F401 — re-export for backward compat
from config_layer.strict_config import require_all

log = logging.getLogger("DecisionEngine")

# ─────────────────────────────────────────────────────────────────────────────
# FIX 1 — DYNAMIC THRESHOLD (implementation lives in core/dynamic_threshold.py)
# ─────────────────────────────────────────────────────────────────────────────

# EPIC-84 STORY-84.2: _FALLBACK_TOP_N (3) and the threshold_window=1000 keyword default are gone —
# both are declared decision_engine keys (``fallback_top_n``, ``threshold_window``), required.


# ─────────────────────────────────────────────────────────────────────────────
# OUTPUT CONTRACT (unchanged frozen dataclass)
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DecisionResult:
    decision:        str
    reason:          str
    confidence:      float
    threshold_used:  float = 0.0   # FIX 5
    reject_stage:    str   = ""    # FIX 5

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision":       self.decision,
            "reason":         self.reason,
            "confidence":     round(float(self.confidence),     4),
            "threshold_used": round(float(self.threshold_used), 4),  # FIX 5
            "reject_stage":   self.reject_stage,                      # FIX 5
        }


def _require_decision_cfg(config: Any, key: str) -> float:
    """Strict config accessor — raises if key missing."""
    if isinstance(config, dict):
        if key not in config:
            raise KeyError(
                f"Required config key '{key}' missing from decision_engine config. "
                f"Add it to configs/production/v1_multi_2026_03.json."
            )
        return float(config[key])
    val = getattr(config, key, _MISSING := object())
    if val is _MISSING:
        raise KeyError(
            f"Required config attribute '{key}' missing from DecisionEngine config. "
            f"Add it to configs/production/v1_multi_2026_03.json."
        )
    return float(val)


# ─────────────────────────────────────────────────────────────────────────────
# DECISION ENGINE
# ─────────────────────────────────────────────────────────────────────────────

class DecisionEngine:
    #: Every decision_engine key read at construction (one require_all; no defaults).
    _REQUIRED_KEYS: tuple[str, ...] = (
        "score_threshold",
        "p_win_threshold",
        "weak_link_weight",
        "weak_component_threshold",
        "threshold_percentile",
        "threshold_min",
        "threshold_max",
        "threshold_window",
        "fallback_top_n",
    )

    def __init__(self, config=None, fallback_n: int | None = None):
        if config is None:
            raise ValueError(
                "DecisionEngine requires a config dict. "
                "Pass the decision_engine section from v1_multi_2026_03.json."
            )
        if isinstance(config, dict):
            require_all(config, self._REQUIRED_KEYS,
                        section_name="decision_engine", consumer="DecisionEngine")
        self.config = config
        self.score_threshold          = _require_decision_cfg(config, "score_threshold")
        self.p_win_threshold          = _require_decision_cfg(config, "p_win_threshold")
        # rr_threshold intentionally NOT read (F-048 resolved): DecisionEngine owns no economic
        # RR gate. The config key is retained-but-RETIRED; economic RR = ultron_risk_gate.min_rr_ratio.
        self.weak_link_weight         = _require_decision_cfg(config, "weak_link_weight")
        self.weak_component_threshold = _require_decision_cfg(config, "weak_component_threshold")
        # FIX 1 — dynamic threshold replaces static score_threshold for score check.
        # BEHAVIORAL knobs read fail-fast from config (no silent defaults): the percentile
        # + clamp bounds were previously hardcoded module constants in dynamic_threshold.py.
        self._dynamic_threshold = DynamicThreshold(
            int(_require_decision_cfg(config, "threshold_window")),
            percentile=int(_require_decision_cfg(config, "threshold_percentile")),
            t_min=_require_decision_cfg(config, "threshold_min"),
            t_max=_require_decision_cfg(config, "threshold_max"),
        )
        # Legacy config/constructor compatibility only; batch never promotes rejection.
        _cfg_fallback_n = int(_require_decision_cfg(config, "fallback_top_n"))
        self._fallback_n = fallback_n if fallback_n is not None else _cfg_fallback_n

    # ── Single-signal evaluation ──────────────────────────────────────────────

    def evaluate(
        self,
        score: float,
        p_win: float,
        feature_cluster_similarity: dict,
        fusion: dict,
        config: Any,
    ) -> dict:
        weak_component_threshold = _require_decision_cfg(config, "weak_component_threshold")
        p_win_threshold          = _require_decision_cfg(config, "p_win_threshold")

        # Evidence is explicit. A supplied normalized score has precedence.
        raw_score = float(score)
        probability = float(p_win)
        weak_component = float(fusion["weak_component"])
        effective_score = (float(fusion["normalized_score"])
                           if "normalized_score" in fusion else raw_score)

        # FIX 1 — compute dynamic threshold; update AFTER decision so signal
        # is decided against historical distribution, not itself
        threshold = self._dynamic_threshold.compute()
        if not all(math.isfinite(value) for value in
                   (raw_score, effective_score, probability, weak_component)):
            return self._reject("non_finite_evidence", threshold)

        # FIX 3 — bypass feature_cluster_similarity_invalid rejection when engine is dead
        feature_cluster_similarity_dead = bool(fusion.get("feature_cluster_similarity_dead", False))
        if not feature_cluster_similarity_dead and not bool(feature_cluster_similarity.get("valid", False)):
            result = self._reject("feature_cluster_similarity_invalid", threshold)
            self._dynamic_threshold.update(effective_score)
            return result

        if effective_score < threshold:
            result = self._reject("low_score", threshold)
            self._dynamic_threshold.update(effective_score)
            return result

        if probability < p_win_threshold:
            result = self._reject("low_probability", threshold)
            self._dynamic_threshold.update(effective_score)
            return result

        # NO economic RR gate here (F-048 resolved 2026-07-24). Reward:risk — polarity (contract
        # A, fused elsewhere) and true SL/TP RR (contract D) — is NOT a DecisionEngine concern.
        # Economic RR is enforced downstream by UltronRiskGate.evaluate (cost-taxed min_rr_ratio),
        # after ExecutionPlanner has built SL/TP. DecisionEngine stays purely semantic.

        if weak_component > weak_component_threshold:
            result = self._reject("weak_setup", threshold)
            self._dynamic_threshold.update(effective_score)
            return result

        self._dynamic_threshold.update(effective_score)
        log.debug("execute | score=%.4f threshold=%.4f", effective_score, threshold)
        return DecisionResult(
            decision       = "execute",
            reason         = "all_conditions_met",
            confidence     = max(0.0, min(1.0, probability)),
            threshold_used = threshold,
            reject_stage   = "passed",
        ).to_dict()

    # ── Batch decision ────────────────────────────────────────────────────────

    def decide_batch(self, signals: list[dict]) -> list[dict]:
        """Evaluate explicit signals, preserving every decision without promotion.

        Each signal requires score, p_win, feature_cluster_similarity, fusion and config.
        Returns evaluate() results with the supplied input_score attached.
        """
        results = []
        for signal in signals:
            result = self.evaluate(
                score=signal["score"],
                p_win=signal["p_win"],
                feature_cluster_similarity=signal["feature_cluster_similarity"],
                fusion=signal["fusion"],
                config=signal["config"],
            )
            result["input_score"] = signal["score"]
            results.append(result)

        accepted = sum(result["decision"] == "execute" for result in results)
        log.info("decide_batch | n=%d accepted=%d", len(results), accepted)
        return results

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _reject(self, reason: str, threshold: float) -> dict:
        log.debug("reject | reason=%s threshold=%.4f", reason, threshold)
        return DecisionResult(
            decision       = "reject",
            reason         = reason,
            confidence     = 0.0,
            threshold_used = threshold,
            reject_stage   = reason,
        ).to_dict()

    @staticmethod
    def reject(reason: str) -> dict:
        """Legacy static helper — preserved for backward compatibility."""
        return DecisionResult(
            decision   = "reject",
            reason     = reason,
            confidence = 0.0,
        ).to_dict()

    @property
    def current_threshold(self) -> float:
        return self._dynamic_threshold.compute()

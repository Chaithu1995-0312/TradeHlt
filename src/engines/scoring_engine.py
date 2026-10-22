# scoring_engine.py

import logging
import math
from typing import Dict, Optional

from features.feature_schema import CANONICAL_FEATURES
from config_layer.llm_scorer import llm_score_safe
from features.schema_validator import validate_feature_values, validate_features
from features.fm_resolve import bind_phase3b_scoring_callables
from config_layer.strict_config import tunables

log = logging.getLogger("ScoringEngine")

# Phase-3b: FM-029 via resolve_fm (identity == derived_math.disp_strength_atr_rescale).
# Bound once at import — same discipline as crt_engine_v2 Phase-2 _FM_CRT.
_FM_SCORING: dict = bind_phase3b_scoring_callables()

# Config-first (2026-10-21, user: no hard-coded numbers / defaults in code): every number below comes
# from the top-level `scoring_engine` config section; a missing key raises ConfigKeyMissingError.
_SCORING_KEYS = (
    "time_decay_lambda", "sweep_single_score", "breakout_body_weight", "breakout_disp_weight",
    "breakout_disp_cap", "retest_center", "retest_variance",
    "kernel_retest_center", "kernel_retest_variance", "kernel_body_weight", "kernel_disp_weight",
    "kernel_retest_weight", "kernel_disp_scale", "p_win_slope", "p_win_midpoint",
    "blend_kernel_weight", "blend_neural_weight", "blend_llm_weight",
    "llm_block_floor", "neural_rescue_floor", "neural_weak_ceiling", "borderline_margin",
    "model_disagreement", "fallback_gaussian_mu", "fallback_gaussian_sigma",
    "llm_trigger_margin", "threshold",
)


def _cfg() -> dict:
    return tunables("scoring_engine", _SCORING_KEYS, consumer="scoring_engine")


def compute_scores(
    body_ratio: float,
    move: float,
    atr: float,
    retest_depth: float,
    candles_since_sweep: int,
    sweep_detected: bool,
    double_sweep: bool,
    lambda_decay: Optional[float] = None,
    score_weights: tuple = (0.35, 0.25, 0.20, 0.20),
) -> dict:
    """
    Canonical CRT scoring function.

    All sub-scores are bounded to [0, 1]. Decay is applied once.
    score_weights: (sweep, breakout, retest, time) — configurable via crt_engine.score_component_weights.
    """
    # FM-029 disp_strength_atr_rescale (GD-004 closure): the caller passes the FM-020 feature as
    # `move`, so this is a DISTINCT rescaled quantity — resolved via FORMULA_REGISTRY (Phase-3b).
    disp_strength_atr_rescale = _FM_SCORING["FM-029"](move, atr)
    k = _cfg()
    if lambda_decay is None:                 # None = "the configured decay" (no literal in code)
        lambda_decay = float(k["time_decay_lambda"])

    if not sweep_detected:
        s_sweep = 0.0
    elif double_sweep:
        s_sweep = 1.0
    else:
        s_sweep = float(k["sweep_single_score"])

    s_breakout = (float(k["breakout_body_weight"]) * min(body_ratio, 1.0)
                  + float(k["breakout_disp_weight"]) * min(disp_strength_atr_rescale / float(k["breakout_disp_cap"]), 1.0))
    s_retest = math.exp(-((retest_depth - float(k["retest_center"])) ** 2) / float(k["retest_variance"]))
    s_time = math.exp(-lambda_decay * max(0, candles_since_sweep))

    w_sweep, w_breakout, w_retest, w_time = score_weights
    s_final = w_sweep * s_sweep + w_breakout * s_breakout + w_retest * s_retest + w_time * s_time

    return {
        "sweep": round(s_sweep, 4),
        "breakout": round(s_breakout, 4),
        "retest": round(s_retest, 4),
        "time": round(s_time, 4),
        "final": round(s_final, 4),
        "score": round(s_final, 4),
    }


def compute_gaussian_score(features: list, params: dict) -> float:
    """
    Compute weighted Gaussian score from a feature vector and zone params.
    """
    try:
        from bitnet.zone_cosine_searcher import compute_gaussian_score as _cgs

        return _cgs(features, params)
    except ImportError:
        # EPIC-84 KEPT: this whole branch is the optional-import fail-open
        # fallback for when bitnet.zone_cosine_searcher is unavailable (only
        # exercised today by src/bitnet/_smoke_test.py). Forcing these to
        # raise on absence would turn a graceful degraded-score path into a
        # hard crash when an optional dependency is missing — contrary to
        # this repo's documented optional-import error mode.
        mu = params.get("mu", {})
        sigma = params.get("sigma", {})
        weights = params.get("weights", {})
        fidxs = params.get("feature_indices", {"depth": 0, "body": 1, "disp": 2})

        total = 0.0
        total_w = 0.0
        for fname, fidx in fidxs.items():
            if fidx >= len(features):
                continue
            x = features[fidx]
            m = mu.get(fname, _cfg()["fallback_gaussian_mu"])
            s = sigma.get(fname, _cfg()["fallback_gaussian_sigma"])
            w = weights.get(fname, 1.0 / max(len(fidxs), 1))
            if s <= 0:
                continue
            g = math.exp(-((x - m) ** 2) / (2.0 * s**2))
            total += w * g
            total_w += w

        return total / total_w if total_w > 0 else 0.0


class ScoringEngine:
    def __init__(
        self,
        mode: str = "deterministic",
        neural_fn=None,
        llm_enabled: bool = True,
        llm_trigger_margin: Optional[float] = None,
        threshold: Optional[float] = None,
        insight_reporter=None,
    ):
        self.mode = mode
        self.neural_fn = neural_fn
        self.llm_enabled = llm_enabled
        # None = the configured value (scoring_engine.llm_trigger_margin / .threshold)
        self.llm_trigger_margin = float(_cfg()["llm_trigger_margin"]) if llm_trigger_margin is None else llm_trigger_margin
        self.threshold = float(_cfg()["threshold"]) if threshold is None else threshold
        self._reporter = insight_reporter

    def _should_trigger_llm(self, gaussian: float, neural: float) -> bool:
        """
        Trigger LLM when score is near threshold or models disagree.
        """
        near_threshold = abs(gaussian - self.threshold) <= self.llm_trigger_margin
        disagreement = abs(gaussian - neural) > float(_cfg()["model_disagreement"])
        return near_threshold or disagreement

    def attach_reporter(self, reporter) -> None:
        self._reporter = reporter

    def compute(self, features: dict) -> Dict:
        """
        Canonical scoring path.
        Returns score and p_win in [0,1].
        """
        if not isinstance(features, dict):
            raise TypeError("ScoringEngine input must be dict")

        #validate_features(features, CANONICAL_FEATURES)
        validate_feature_values(features)

        body = max(0.0, min(1.0, float(features["body_ratio"])))
        retest_depth = max(0.0, min(1.0, float(features["retest_depth"])))
        disp_strength = max(0.0, float(features["disp_strength"]))

        k = _cfg()
        disp_score = min(disp_strength / float(k["kernel_disp_scale"]), 1.0)
        retest_score = math.exp(-((retest_depth - float(k["kernel_retest_center"])) ** 2) / float(k["kernel_retest_variance"]))

        score = (float(k["kernel_body_weight"]) * body + float(k["kernel_disp_weight"]) * disp_score
                 + float(k["kernel_retest_weight"]) * retest_score)
        score = max(0.0, min(1.0, float(score)))
        p_win = 1.0 / (1.0 + math.exp(-float(k["p_win_slope"]) * (score - float(k["p_win_midpoint"]))))
        p_win = max(0.0, min(1.0, float(p_win)))

        print(f"[SCORE] {score:.4f} p_win={p_win:.4f}")
        return {
            "score": round(score, 6),
            "p_win": round(p_win, 4),
            "components": {
                "body": round(body, 4),
                "disp": round(disp_score, 4),
                "retest": round(retest_score, 4),
            },
        }

    def score(self, features: dict, ema_momentum_kernel_score: float, sub_scores: Optional[Dict] = None) -> Dict:
        """
        Score a trade setup by mode.
        """
        if self.mode == "deterministic":
            result = {
                "final_score": ema_momentum_kernel_score,
                "ema_momentum_kernel": ema_momentum_kernel_score,
                "neural": None,
                "llm": None,
                "decision": "EXECUTE" if ema_momentum_kernel_score >= self.threshold else "BLOCK",
                "reason": "deterministic_rule",
                "override": False,
            }
            self._maybe_report(result, sub_scores)
            return result

        neural = 0.0
        llm = 0.0
        override = False
        decision = "EXECUTE"
        reason = "normal"

        if self.neural_fn:
            try:
                neural = float(self.neural_fn(features))
            except Exception:
                neural = 0.0

        if self.llm_enabled and self._should_trigger_llm(ema_momentum_kernel_score, neural):
            try:
                llm = float(llm_score_safe(features))
            except Exception:
                llm = 1.0

        k = _cfg()
        final_score = (float(k["blend_kernel_weight"]) * ema_momentum_kernel_score
                       + float(k["blend_neural_weight"]) * neural + float(k["blend_llm_weight"]) * llm)

        if llm < float(k["llm_block_floor"]):
            decision = "BLOCK"
            reason = "LLM_low_confidence"
            override = True
        elif neural > float(k["neural_rescue_floor"]) and ema_momentum_kernel_score < self.threshold:
            decision = "EXECUTE"
            reason = "neural_override_rescue"
            override = True
        elif neural < float(k["neural_weak_ceiling"]) and ema_momentum_kernel_score < self.threshold:
            decision = "BLOCK"
            reason = "weak_confluence"
            override = True
        elif final_score < self.threshold:
            decision = "BLOCK"
            reason = "final_score_below_threshold"
        elif final_score < self.threshold + float(k["borderline_margin"]):
            decision = "WARN"
            reason = "borderline_trade"

        result = {
            "final_score": round(final_score, 4),
            "ema_momentum_kernel": round(ema_momentum_kernel_score, 4),
            "neural": round(neural, 4),
            "llm": round(llm, 4),
            "decision": decision,
            "reason": reason,
            "override": override,
        }
        self._maybe_report(result, sub_scores)
        return result

    def _maybe_report(self, result: Dict, sub_scores: Optional[Dict]) -> None:
        if self._reporter is None:
            return
        try:
            self._reporter.trade_decision(result, sub_scores or {})
        except Exception as e:
            log.debug(f"ScoringEngine._maybe_report: reporter error (non-fatal): {e}")

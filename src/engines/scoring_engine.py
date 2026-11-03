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
    "model_disagreement",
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
    score_weights: Optional[tuple] = None,
) -> dict:
    """
    Canonical CRT scoring function.

    All sub-scores are bounded to [0, 1]. Decay is applied once.
    score_weights: (sweep, breakout, retest, time) — configurable via crt_engine.score_component_weights.
    """
    for name, value in (("body_ratio", body_ratio), ("move", move),
                        ("retest_depth", retest_depth), ("candles_since_sweep", candles_since_sweep)):
        if not math.isfinite(value):
            raise ValueError(f"compute_scores: unavailable/nonfinite {name}; no neutral fallback")
    if candles_since_sweep < 0:
        raise ValueError("compute_scores: candles_since_sweep requires an admitted founding event")
    for name, flag in (("sweep_detected", sweep_detected), ("double_sweep", double_sweep)):
        if flag not in (False, True):
            raise ValueError(f"compute_scores: {name} must be an available binary flag")
    if score_weights is None:
        raise ValueError("compute_scores: score_weights must be explicitly supplied; no default tuple")
    # FM-029 disp_strength_atr_rescale (GD-004 closure): the caller passes the FM-020 feature as
    # `move`, so this is a DISTINCT rescaled quantity — resolved via FORMULA_REGISTRY (Phase-3b).
    # `move` is already FM-020 body / absolute-price ATR. Dividing by relative
    # ATR a second time was the retired FM-029 quantity, not displacement size.
    disp_strength_atr_rescale = move
    k = _cfg()
    if lambda_decay is None:                 # None = "the configured decay" (no literal in code)
        lambda_decay = float(k["time_decay_lambda"])
    if len(score_weights) != 4 or not all(math.isfinite(w) for w in score_weights):
        raise ValueError("compute_scores: four finite explicit score_weights are required")
    if not math.isfinite(lambda_decay):
        raise ValueError("compute_scores: configured lambda_decay must be finite")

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
    if not all(math.isfinite(value) for value in (s_sweep, s_breakout, s_retest, s_time, s_final)):
        raise ValueError("compute_scores: nonfinite configured score; no substitute result")

    return {
        "sweep": round(s_sweep, 4),
        "breakout": round(s_breakout, 4),
        "retest": round(s_retest, 4),
        "time": round(s_time, 4),
        "final": round(s_final, 4),
        "score": round(s_final, 4),
    }


def compute_gaussian_score(features: list, params: dict) -> float:
    """Use the canonical Gaussian scorer; missing dependencies are explicit errors.

    No substitute Gaussian, guessed parameters, feature indices or uniform
    weights may manufacture a model score when its implementation is absent.
    """
    from bitnet.zone_cosine_searcher import compute_gaussian_score as _cgs
    score = _cgs(features, params)
    if not math.isfinite(score):
        raise ValueError("compute_gaussian_score: canonical scorer returned a nonfinite measurement")
    return score


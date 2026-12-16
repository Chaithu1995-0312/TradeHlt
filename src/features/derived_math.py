"""
Derived-metric primitives — the immutable scalar source of truth for deterministic
NORMALIZED feature mathematics (ATR/price-relative quantities).

MECHANISM, NOT POLICY. Sibling of candle_math.py (the OHLC-identity layer). These are the
canonical scalar definitions of the derived metrics declared in
configs/formulas/market_ontology.yaml (`derived_metrics` section); execution is via the
registry (src/features/registry/), never `eval`'d.

Each function is transcribed VERBATIM from the vectorized batch pipeline
(src/features/feature_pipeline.py, the training-truth source) — the YAML formula, the pipeline
numpy form, and the scalar function below must all agree. The vectorized pipeline is bound to
these scalars by tests/test_derived_math.py (parity battery), exactly as candle_math is bound by
tests/test_candle_math.py.

Unavailable dependencies are never replaced with neutral observations. Internal
NaN marks an undefined measurement; finite-only consumer adapters refuse it.
Known no-event categorical zeros remain distinct from missing inputs. Rolling
history is retained until the canonical boundary excludes its derived prefix.

Production functions are scalar (float -> float); math.nan mirrors pipeline np.nan.
Research-only SEM-039/041 producers below return structured values or None, with no live binding.
"""
from __future__ import annotations

import math


def disp_strength(
    body_size: float, atr: float, close: float,
    *, clip_low: float = 0.0, clip_high: float = 3.0,
) -> float:
    """
    Displacement strength: clip(body_size / (atr * close), clip_low, clip_high), NaN when
    ATR/close unavailable.

    Canonical: feature_pipeline.py:950-960. `atr` is the close-relative ATR (atr_14_raw/close);
    `atr * close` reconstructs absolute-price ATR. The former naming collision with
    scoring_engine.py's local `disp_strength = move/atr` closed 2026-07-11 as the distinct
    FM-029 `disp_strength_atr_rescale` (GD-004 retirement).

    `clip_low`/`clip_high` default to the pipeline's `feature_pipeline.disp_strength_clip_low`/
    `disp_strength_clip_high` DEFAULT VALUES (0.0/3.0) so every existing caller is unaffected
    (2026-07-31: previously hardcoded; this scalar authority silently diverged from the pipeline
    the moment those config keys were changed off-default). Pass the live config values to
    verify parity under a non-default config.
    """
    if not all(math.isfinite(v) for v in (body_size, atr, close, clip_low, clip_high)):
        return math.nan
    if atr > 0 and close > 0:
        val = body_size / (atr * close)
        return min(clip_high, max(clip_low, val))
    return math.nan


def retest_depth(
    close: float, ema_fast: float, atr: float,
    *, clip_low: float = 0.0, clip_high: float = 1.0,
) -> float:
    """
    Retest depth: clip(|close - ema_fast| / (atr * close), clip_low, clip_high), unavailable when
    ATR/close unavailable.

    Canonical: feature_pipeline.py:969-978. The pipeline additionally gates this on
    `retest_flag == 1` (a stateful condition); this function is the MATH when the retest is active.

    `clip_low`/`clip_high` default to `feature_pipeline.retest_depth_clip_low`/
    `retest_depth_clip_high`'s DEFAULT VALUES (0.0/1.0) — see `disp_strength`'s docstring for why.
    """
    if not all(math.isfinite(v) for v in (close, ema_fast, atr, clip_low, clip_high)):
        return math.nan
    if atr > 0 and close > 0:
        val = abs(close - ema_fast) / (atr * close)
        return min(clip_high, max(clip_low, val))
    return math.nan


def retest_depth_level(
    close: float, level: float, atr_price: float,
    *, clip_low: float = 0.0, clip_high: float = 1.0,
) -> float:
    """
    FM-311 retest depth (schema v11.0): clip(|close - level| / atr_price, clip_low, clip_high).

    `level` is the swing price the latest structure break closed beyond; `atr_price` is the
    price-unit ATR (FM-074 atr_absolute), resolved by the caller. Unavailable (NaN) when an
    input is not finite or the ATR is not positive. The stateful gate (FM-310: price is back
    at the level) lives in `features.structure_events.level_retest`; this is the math on a
    retest bar. Clip defaults mirror `feature_pipeline.retest_depth_clip_low/high`.
    """
    if not all(math.isfinite(v) for v in (close, level, atr_price, clip_low, clip_high)):
        return math.nan
    if atr_price > 0:
        return min(clip_high, max(clip_low, abs(close - level) / atr_price))
    return math.nan


def ema_spread(ema_fast: float, ema_slow: float, atr: float) -> float:
    """EMA spread: (ema_fast - ema_slow) / atr, NaN when ATR unavailable. (feature_pipeline.py:869-873)"""
    if not all(math.isfinite(v) for v in (ema_fast, ema_slow, atr)):
        return math.nan
    if atr > 0:
        return (ema_fast - ema_slow) / atr
    return math.nan


def momentum_score(close_delta: float, atr: float) -> float:
    """
    Momentum score: close_delta / atr, NaN when ATR unavailable. (feature_pipeline.py:875-879)

    `close_delta` is the one-bar price change (close.diff()).
    """
    if not all(math.isfinite(v) for v in (close_delta, atr)):
        return math.nan
    if atr > 0:
        return close_delta / atr
    return math.nan


# ── FM-030 / FM-031 — corrected (scale-invariant) siblings of FM-022 / FM-023 ──────────────
# The legacy pair above divides an ABSOLUTE-price numerator by the close-relative `atr`
# (atr_14_raw/close), so the emitted quantity scales linearly with price level:
#   legacy == corrected * close.
# The pair below reconstructs absolute-price ATR (`atr * close`), matching the discipline
# already used by disp_strength / retest_depth / volatility_ratio in this same module.
#
# ADDITIVE — the legacy functions above are NOT modified. Selection is config-gated by
# `feature_pipeline.normalization_basis` ("atr_relative" = legacy default, "atr_absolute" =
# these). Ontology entries stay `active: false`; this grants no production authority (§6.5).
# Evidence for why the correction matters on the DECISION surface (not merely the
# representation): F-061.


def ema_spread_atr(ema_fast: float, ema_slow: float, atr: float, close: float) -> float:
    """
    FM-030 — scale-invariant correction of FM-022 `ema_spread`.

    (ema_fast - ema_slow) / (atr * close); NaN when ATR/close unavailable (mirrors FM-022's
    NaN discipline exactly, so warm-up rows are dropped identically by finalize()).
    """
    if not all(math.isfinite(v) for v in (ema_fast, ema_slow, atr, close)):
        return math.nan
    if atr > 0 and close > 0:
        return (ema_fast - ema_slow) / (atr * close)
    return math.nan


def momentum_score_atr(close_delta: float, atr: float, close: float) -> float:
    """
    FM-031 — scale-invariant correction of FM-023 `momentum_score`.

    close_delta / (atr * close); NaN when ATR/close unavailable. `close_delta` is the one-bar
    price change (close.diff()), as in FM-023.
    """
    if not all(math.isfinite(v) for v in (close_delta, atr, close)):
        return math.nan
    if atr > 0 and close > 0:
        return close_delta / (atr * close)
    return math.nan


def volatility_ratio(high: float, low: float, atr: float, close: float) -> float:
    """
    Volatility ratio: (high - low) / (atr * close), unavailable when inputs/ATR are invalid.

    ``atr`` is FM-041 close-relative ATR; ``atr * close`` is price-unit ATR.
    Finite positive ATR and close are required; no neutral ratio is fabricated.
    (high - low) is candle_range.
    """
    if not all(math.isfinite(v) for v in (high, low, atr, close)):
        return math.nan
    if atr > 0 and close > 0:
        return (high - low) / (atr * close)
    return math.nan


def liquidity_distance(close: float, atr: float, *levels: float) -> float:
    """
    ATR-normalized distance to the nearest liquidity level:
        min over finite `levels` of |close - level| / (atr * close), clipped >= 0.

    Returns NaN when atr*close <= 0 or no finite level is supplied. Canonical:
    feature_pipeline.py:1017-1043. The registry owns this DISTANCE MATH; the pipeline owns which
    levels (nearest ACTIVE swing high/low from the previous completed bar,
    MKT-L01 lifecycle). No BOS or consumed level is admitted by the current FM-025
    pipeline contract. Scalar callers own this same reference selection.
    """
    atr_abs = atr * close
    if not all(math.isfinite(v) for v in (close, atr, atr_abs)) or not (atr_abs > 0):
        return math.nan
    dists = [abs(close - lvl) / atr_abs for lvl in levels if math.isfinite(lvl)]  # lvl==lvl drops NaN
    if not dists:
        return math.nan
    return max(0.0, min(dists))


def displacement_retrace(retest_close: float, disp_open: float, disp_close: float) -> float:
    """
    FM-027 (F-050 remediation CH-001): CROSS-CANDLE retracement — how far the retest close moved
    back toward the displacement open, normalized by the displacement body; clipped [0, 1].

    Canonical: crt_engine_v2.py:1372 / crt_gaussian_scorer.py:190 (historically EMITTED under the
    colliding name "retest_depth" — a DISTINCT quantity from FM-021). Returns unavailable when the displacement body is zero or an input is nonfinite.
    Caller admission must preserve the skip/refusal state rather than fabricate zero.
    """
    disp_move = abs(disp_close - disp_open)
    if disp_move <= 0 or not all(math.isfinite(v) for v in (retest_close, disp_open, disp_close)):
        return math.nan
    val = abs(retest_close - disp_open) / disp_move
    return min(1.0, max(0.0, val))


def displacement_retrace_signed(retest_close: float, disp_open: float, disp_close: float) -> float:
    """
    FM-096 (CH-feature-semantic-fixes-v7, 2026-10-08): the RETRACEMENT FM-027 is named for.

    Fraction of the displacement body given back by the retest close, signed by the displacement's
    own direction: ``(disp_close - retest_close) / (disp_close - disp_open)``, UNCLIPPED.
    0 = no retrace (retest closed at the displacement close), 0.5 = half given back, 1 = back to
    the displacement open, > 1 = closed beyond the open (the displacement failed), < 0 = extended
    past the displacement close. Same sign convention for bullish and bearish displacements.

    FM-027 (``displacement_retrace``) returns ``|retest_close - disp_open| / |body|`` clipped to
    [0, 1]: the share KEPT (= 1 - this, inside the body), and its abs() folds a close beyond the
    open back into [0, 1] (a 150% retrace reads 0.5). FM-027 is kept unchanged for the legacy arm.
    Returns unavailable when the displacement body is zero (same skip convention as FM-027).
    """
    disp_move = disp_close - disp_open
    if disp_move == 0 or not all(math.isfinite(x) for x in (retest_close, disp_open, disp_close)):
        return math.nan
    return (disp_close - retest_close) / disp_move


def displacement_atr_ratio(candle_range: float, atr: float) -> float:
    """
    FM-028 (F-050 sibling): structural displacement magnitude in ATR units — candle_range / atr,
    unavailable when ATR is invalid. Canonical: crt_engine_v2.py:1355 (family :1560, scorer :194) —
    historically emitted as "disp_str"/"disp_strength", colliding with FM-020 body/(atr·close).
    """
    if not all(math.isfinite(v) for v in (candle_range, atr)):
        return math.nan
    if atr > 0:
        return candle_range / atr
    return math.nan


def disp_strength_atr_rescale(disp_strength: float, atr: float) -> float:
    """
    FM-029 (GD-004 closure): the scoring-engine breakout displacement input — the FM-020
    disp_strength feature rescaled by the close-relative ATR; unavailable when ATR is invalid.

    Canonical: scoring_engine.py:31 (`move/atr`, sole caller crt_engine.py:23 passes the FM-020
    feature as `move`). A THIRD identity, distinct from FM-020 body/(atr·close) and FM-028
    candle_range/atr. The suspected call-site mis-wire (raw move plausibly intended) is tracked
    as FU-CRT-MOVE-MISWIRE; this function freezes the AS-WIRED math, byte-identical.
    """
    if not all(math.isfinite(v) for v in (disp_strength, atr)):
        return math.nan
    if atr > 0:
        return disp_strength / atr
    return math.nan


def liquidity_proximity_score(
    distance: float,
    *, decay_coeff: float,
) -> float:
    """
    Liquidity pressure: clip(exp(decay_coeff * distance), 0, 1). The caller
    injects its declared coefficient. Missing/nonfinite distance is unavailable.
    """
    if not math.isfinite(decay_coeff):
        raise ValueError("liquidity_proximity_score: decay_coeff must be finite")
    if not math.isfinite(distance):
        return math.nan
    val = math.exp(decay_coeff * distance)
    return min(1.0, max(0.0, val))


def candles_since_retest_state(current_candle_index: float, retest_candle_index: float) -> float:
    """
    FM-070 — CRT engine's live bars-since-the-RETEST-CANDLE count. Registered 2026-07-31 to
    resolve the FM-065 name collision: this is a DISTINCT quantity from FM-065
    `candles_since_sweep` (the pipeline's bars-since-SWEEP canonical vector column), despite
    historically sharing the bare name `candles_since_sweep` in config_layer/crt_engine_v2.py's
    approve() / approve_with_soft_conf().

    Verbatim transcription of the pre-existing inline expression — no guard, since none existed
    at the call site (current_candle_index >= retest_candle_index always holds by construction:
    the retest index is set from a bar the engine has already processed).
    """
    return float(current_candle_index - retest_candle_index)


# Research-only SEM-039 / SEM-041. No canonical feature-vector or live binding.
from typing import NamedTuple, Sequence
import statistics


class TrailingPriceChangeMoments(NamedTuple):
    mean_change: float
    sample_variance: float
    n_changes: int
    latest_input_index: int


class EventualBarrierNull(NamedTuple):
    target_probability: float
    gross_expected_r: float


def trailing_price_change_moments(
    closes: Sequence[float], signal_index: int,
) -> TrailingPriceChangeMoments | None:
    """SEM-039: exactly 256 changes, ending at signal_index-1, never the signal."""
    if type(signal_index) is not int:
        raise TypeError("signal_index must be an integer")
    if signal_index < 0 or signal_index >= len(closes):
        raise IndexError("signal_index must identify an existing signal bar")
    if signal_index < 257:  # structural: formula window (FM trailing moments)
        return None
    prices = [float(v) for v in closes[signal_index - 257:signal_index]]
    if not all(math.isfinite(v) for v in prices):
        return None
    changes = [right - left for left, right in zip(prices, prices[1:])]
    if not all(math.isfinite(v) for v in changes):
        return None
    try:
        average = statistics.fmean(changes)
        variation = statistics.variance(changes)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(average) or not math.isfinite(variation) or variation <= 0:
        return None
    return TrailingPriceChangeMoments(average, variation, 256, signal_index - 1)  # structural: formula window (FM trailing moments)


def _scaled_drift_distance(log_rate: float, distance: float) -> float:
    """Compute |nu| * distance in log space without overflowing the rate itself."""
    exponent = log_rate + math.log(distance)
    if exponent > math.log(float.fromhex("0x1.fffffffffffffp+1023")):
        return math.inf
    return math.exp(exponent)


def _zero_drift_probability(stop_distance: float, target_distance: float) -> float:
    """a/(a+b), without overflowing the sum of finite positive distances."""
    if stop_distance >= target_distance:
        return 1.0 / (1.0 + target_distance / stop_distance)
    ratio = stop_distance / target_distance
    return ratio / (1.0 + ratio)


def eventual_brownian_barrier_null(
    mean_change: float,
    sample_variance: float,
    stop_distance: float,
    target_distance: float,
    direction: str,
) -> EventualBarrierNull | None:
    """SEM-041: eventual continuous-path GROSS diagnostic, never a censored edge."""
    if direction not in ("long", "short"):
        raise ValueError("direction must be long or short")
    values = (mean_change, sample_variance, stop_distance, target_distance)
    if not all(math.isfinite(v) for v in values):
        return None
    if sample_variance <= 0 or stop_distance <= 0 or target_distance <= 0:
        return None
    multiple = target_distance / stop_distance
    if not math.isfinite(multiple) or multiple <= 0:
        return None
    signed_mean = mean_change if direction == "long" else -mean_change
    if signed_mean == 0:
        chance = _zero_drift_probability(stop_distance, target_distance)
    else:
        log_rate = math.log(2.0) + math.log(abs(signed_mean)) - math.log(sample_variance)
        scaled_stop = _scaled_drift_distance(log_rate, stop_distance)
        scaled_target = _scaled_drift_distance(log_rate, target_distance)
        total = scaled_stop + scaled_target
        if total <= math.ulp(1.0):
            # Below double precision, use the analytic limit instead of subnormal division.
            chance = _zero_drift_probability(stop_distance, target_distance)
        else:
            fraction = -math.expm1(-scaled_stop) / -math.expm1(-total)
            chance = fraction if signed_mean > 0 else math.exp(-scaled_target) * fraction
    if not math.isfinite(chance) or not 0 <= chance <= 1:
        return None
    expectation = chance * multiple - (1.0 - chance)
    if not math.isfinite(expectation):
        return None
    return EventualBarrierNull(chance, expectation)

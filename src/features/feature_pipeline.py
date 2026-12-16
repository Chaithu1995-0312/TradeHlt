"""
feature_pipeline.py
====================
Production-grade feature engineering pipeline for M15 OHLCV data.

Produces a deterministic feature vector of length ``CANONICAL_FEATURE_DIM`` aligned to
CANONICAL_FEATURES from features.feature_schema.py (the single source of truth).
That dim is **48** under schema v6.0 — quote the constant, not the number: this docstring
has previously carried stale "32", "38", and "39" counts across the v2->v3->v4->v5->v6
migrations (see feature_schema.py's SCHEMA_VERSION comment for the full history).

Only pandas + numpy are used (no TA-lib or other external TA libraries).

Pipeline contract
-----------------
    build_features(row)        → Dict[str, float]   (CANONICAL_FEATURES keys)
    validate_features(f, schema)                     (fail-fast — no return)
    build_feature_vector(f)    → List[float]         (CANONICAL_FEATURE_DIM values, strict order)

Batch usage
-----------
    pipeline = FeaturePipeline(df)
    enriched_df, vectors = pipeline.run()
    # Drift report available after run():
    print(pipeline.monitor.summary())

Edge Cases:
    - Zero volume (Forex): source `volume` is preserved (TICK_VOLUME identity).
      A distinct `volume_range_proxy = high-low` column is emitted (Phase-1 identity
      closure). The legacy T-003 path that overwrote `volume` with the proxy is
      retired from governed authority.
    - Flat market (ATR ≈ 0): bb_position has a 1e-9 denominator guard.
      ATR-gated features (ema_spread, momentum_score, disp_strength,
      retest_depth) emit NaN during the 14-bar ATR warmup; finalize()
      drops those rows cleanly.
    - Warmup NaNs: finalize() drops all NaN rows. Empirically ~78 rows for the 48
      canonical columns (schema v6.0), driven by the rolling(50) z-score stacked on ma_slope_raw/
      macd_hist_raw. NOT driven by ma_200: that column has a 199-row NaN tail but is not
      a canonical feature, so it never reaches finalize()'s dropna subset.
      Callers must ensure sufficient history.

Failure Modes:
    - Feature drift: pipeline is stateless. If market regime shifts, retrain.
    - Lookahead bias: swing reference prices use .shift(1) so current-bar data
      never influences the same bar's BOS/sweep decision.
    - Swing detection (FC1-A, 2026-07-11): the centered (center=True) pivot is
      computed only for the research/legacy ``*_centered_batch`` columns; the
      PRODUCTION swing columns bind to the CAUSAL-DELAYED publication (centered
      pivot shifted by k=swing_window, available_at=t+k) in
      compute_structure_liquidity — so batch and live are already trailing-only,
      no separate live swing detector is required. (This bullet previously said
      "replace with a trailing-only swing detector for live inference"; that was
      the pre-FC1-A text, corrected 2026-07-19 per §6.2.)
"""

import math
import logging
from typing import Optional

import pandas as pd
import numpy as np

from features.feature_schema import CANONICAL_FEATURES, SCHEMA_VERSION
from features import candle_patterns as _cp
from features.schema_validator import validate_features, validate_feature_values, validate_vector
from features.feature_monitor import FeatureMonitor
from data_ingestion.ohlcv_schema import require_ohlcv_columns, validate_ohlcv_frame
from utils.logging_config import get_flow_logger

logger = get_flow_logger("FEATURE_PIPELINE")


class NoSweepInFrameError(ValueError):
    """`warmup_through_first_sweep` was asked for but the frame has no liquidity sweep at all, so
    candles_since_sweep has no value anywhere (F-131: its pre-sweep value is not defined). A market
    fact of the frame, not a data defect; callers that can carry it (the W4 timeframe stack, owner
    ruling 2026-11-23) catch this type. Still a ValueError for every other caller."""

# `SWING_WINDOW` is defined LAZILY via module __getattr__ at the bottom of this file (PEP 562).
# See resolve_swing_window() for the rationale — it must not be an independent literal, but it
# also must not force a config load at import time (that would create a module-level
# features -> config_layer edge, the cycle risk the deferred imports elsewhere guard against).

# Indicator period keys required in the `feature_pipeline` production-config section.
# CLAUDE.md Section 6.5 exception (2026-07-18): these are the ONLY constants reclassified
# BEHAVIORAL/config-driven by that exception. Scope is rolling-window/span PERIOD NUMBERS
# only -- the geometric primitives (body_size/wick_size/body_ratio/candle_body/upper_wick/
# lower_wick) remain STRUCTURAL/immutable per candle_math.py's own doctrine and are NOT
# covered here.
_FP_CFG_KEYS = (
    # Indicator periods (2026-07-18 migration).
    "rsi_period", "atr_period", "ma_periods", "bb_period", "bb_std",
    "macd_fast", "macd_slow", "macd_signal", "trend_strength_window",
    "ema_fast_span", "ema_slow_span",
    # ── Tier 3 BEHAVIORAL (Phase A, 2026-07-19) — no registered identity affected. ──
    "volume_ma_window",
    "rsi_overbought", "rsi_oversold",
    "range_size_window", "displacement_strong_body_mult",
    "retest_lookback", "retest_atr_band_mult", "double_sweep_window",
    "volume_spike_adaptive_window", "volume_spike_min_samples", "volume_spike_percentile",
    # ── Tier 2 TUNABLE STRUCTURAL (Phase A, 2026-07-19) — each shapes a REGISTERED identity;
    # changing one redefines that feature, requires an ontology formula re-sync, and invalidates
    # trained artifacts. `swing_window` is deliberately NOT here (Phase B: it is a cross-module
    # import and sets the FC1-A causal delay, not just a window). ──
    "disp_strength_clip_low", "disp_strength_clip_high",      # FM-020
    "retest_depth_clip_low", "retest_depth_clip_high",        # FM-021
    "liquidity_decay_coeff",                                # FM-026
    # Survivorship guard in finalize() (2026-10-21; were literals 300 / 0.02): rows dropped by NaN canonical features
    # may not exceed max(drop_budget_rows, drop_budget_fraction * input rows).
    "drop_budget_rows", "drop_budget_fraction",
    "volatility_percentile_window",                           # FM-050
    "volatility_tercile_low", "volatility_tercile_high",      # FM-050
    "zscore_window",                                          # FM-049
    # FM-052 (v4.0): REPLACES session_asia_end_hour / session_london_end_hour. Those two defined
    # a 3-value hour PARTITION; this defines the 5-value WINDOW model. The old keys are removed
    # rather than reused, because silently changing a key's meaning is the config-illusion class
    # F-056 closed — a stale config must FAIL, not be reinterpreted.
    "session_windows_utc",                                    # FM-052
    "swing_window",                                           # FM-045/046 + FC1-A PIT delay
    # ── FM-030/031 identity selector (2026-07-22) — NOT a period. Chooses which registered
    # identity `ema_spread` / `momentum_score` emit. "atr_relative" == the legacy FM-022/FM-023
    # math verbatim (the default; byte-identical to the pre-2026-07-22 pipeline);
    # "atr_absolute" == the scale-invariant FM-030/FM-031 corrections. Program
    # FM-030-031-DIMENSIONAL-MIX-MIGRATION under the 2026-07-20 feature-layer freeze. ──
    "normalization_basis",                                    # FM-022/023 <-> FM-030/031
    # RETIRED 2026-10-08 (CH-corpus-clock-contract-v1): `session_timestamp_basis` is no longer a
    # key. The corpus SSOT normalizes every corpus to canonical UTC exactly once at admission
    # (data_ingestion.clock_contract; the clock is a configured, declared identity), so
    # `hour_of_day`/`session` (FM-052) and the CRT session filter read UTC directly and there is
    # no `broker_local`/`utc_corrected` choice left to make. A config that still carries the key
    # is refused (see `_RETIRED_FP_KEYS`) rather than reinterpreted — the F-056 config-illusion rule.
    # MKT-E01 sweep identity (2026-10-03). "latest_unconsumed" (legacy, FM-058/059/060/065): the
    # sweep slots test only the LATEST swing level and never consume it. "e01_lifecycle"
    # (FM-090..093): every ACTIVE swing level, consumed once swept or broken
    # (features.level_lifecycle). Selects the identity of liquidity_sweep / sweep_detected /
    # double_sweep / candles_since_sweep; registration grants no production authority (§6.5).
    "sweep_semantics",
    # ── SMC primitives (CH-htfcrt-parent-candle-smc-v1, 2026-08-15) — `compute_smc_features`
    # reuses the EXISTING `swing_window` key above (no duplicate) for its causal swing half-
    # window; `smc_max_window` is the ONE genuinely new key, a trailing-candle-buffer bound
    # for the OB/FVG/breaker/mitigation scanners (a performance/scope bound, not a registered
    # identity parameter — smaller values simply forget older, likely-stale zones sooner).
    "smc_max_window",
    # Candle-pattern observations (CH-candle-pattern-observations-v8, schema v8.0): one nested
    # block holding every threshold of FM-103..FM-119 (features.candle_patterns); each inner key
    # is strict-read by CandlePatternParams.from_cfg.
    "candle_patterns",
)

# Legal values for `feature_pipeline.normalization_basis`. Anything else is a config-authoring
# error and raises -- there is deliberately NO silent fall-through to the legacy arm (§6.5).
_NORMALIZATION_BASES = ("atr_relative", "atr_absolute")

# CH-corpus-clock-contract-v1 (2026-10-08): keys that no longer exist. Presence in a config is an
# error, never a silent no-op.
_RETIRED_FP_KEYS = {
    "session_timestamp_basis": (
        "corpora are normalized to canonical UTC once at the corpus SSOT (clock contract), so "
        "session/hour_of_day and the CRT session filter read UTC directly; there is no "
        "broker_local/utc_corrected choice."),
}

# Legal values for `feature_pipeline.sweep_semantics`. Same no-silent-fallback rule.
SWEEP_LEGACY = "latest_unconsumed"
SWEEP_E01_LIFECYCLE = "e01_lifecycle"
_SWEEP_SEMANTICS = (SWEEP_LEGACY, SWEEP_E01_LIFECYCLE)

# C2 (2026-07-31 semantic layer audit, extends F-061 from crypto to XAUUSD): "atr_relative"
# selects FM-022/FM-023, which the feature certification ledger marks SUPERSEDED by FM-030/031
# (2026-07-31 re-certification) -- yet it remains the ACTIVE default. Measured on XAUUSD
# (data/mt5/XAUUSD_M15.csv, n=19,922): |ema_spread| exceeds the dual_engine trend threshold
# (0.15) on 99.99% of bars, |tanh(momentum_score)| saturates (>0.999) on 99.81% of bars (F-064
# re-measured 2026-09-16 on the full 47,197-bar corpus; the earlier 99.70% was n=19,922), and the
# emitted magnitude scales exactly 100x under a 100x price shift (vs. 1.000x for every other
# ATR-normalized dim) -- confirming the dimensional-mix defect on a non-crypto instrument.
# Log-only: fires once per process, does not change normalization_basis or any emitted value.
# Declaration only per §6.5 (tunability is not authority; activation needs demonstrated G001
# improvement plus dual_engine threshold recalibration -- see market_ontology.yaml FM-022/023).
_C2_SUPERSEDED_BASIS_WARNED = False


def _warn_once_if_superseded_basis(basis: str) -> None:
    global _C2_SUPERSEDED_BASIS_WARNED
    if basis == "atr_relative" and not _C2_SUPERSEDED_BASIS_WARNED:
        _C2_SUPERSEDED_BASIS_WARNED = True
        logger.warning(
            "feature_pipeline.normalization_basis='atr_relative': binding FM-022 ema_spread / "
            "FM-023 momentum_score, both marked SUPERSEDED in the feature certification ledger "
            "(superseded by FM-030/FM-031). Measured decision-surface cost on XAUUSD: "
            "|ema_spread|>0.15 on 99.99 pct of bars, |tanh(momentum_score)|>0.999 on 99.81 pct "
            "of bars (C2, extends F-061). This is the ACTIVE default and no config was changed "
            "by this warning -- see market_ontology.yaml FM-022/FM-023 for the correction path."
        )


def _require_fp_cfg(cfg: dict, key: str) -> object:
    """Strict accessor for the `feature_pipeline` config section.

    No `.get(key, literal)` fallback -- a missing key is a config authoring error
    (CLAUDE.md Section 6.5 hard rule), not a silent revert to the old hardcoded value.
    """
    if key not in cfg:
        raise KeyError(
            f"Required config key 'feature_pipeline.{key}' missing. "
            "Add it to the active production config's 'feature_pipeline' section "
            "(see configs/production/v2_multi_2026_04.json for the reference values)."
        )
    return cfg[key]


def _resolve_feature_pipeline_cfg(cfg: Optional[dict]) -> dict:
    """Resolve the feature_pipeline config section, strict on every key.

    If *cfg* is None, load from the active production config via a function-local
    import (established repo convention -- see agent/cli.py, findings_synthesizer.py,
    groq_client.py -- avoids a module-level features<->config_layer import cycle;
    config_layer.production_config itself imports no features.* module, but
    config_layer.crt_engine_v2 / config_layer.rr.rr_dataset_builder DO import
    features.*, so the reverse edge is deferred rather than risked).
    """
    if cfg is None:
        from config_layer.production_config import get_prod_section
        cfg = get_prod_section("feature_pipeline")
    for key in _FP_CFG_KEYS:
        _require_fp_cfg(cfg, key)
    _basis = cfg["normalization_basis"]
    if _basis not in _NORMALIZATION_BASES:
        raise ValueError(
            f"feature_pipeline.normalization_basis={_basis!r} is not one of "
            f"{_NORMALIZATION_BASES}. An unrecognised value must NOT silently fall through to "
            "the legacy arm -- it would emit a different feature identity than the config declares."
        )
    _warn_once_if_superseded_basis(_basis)
    for _retired, _why in _RETIRED_FP_KEYS.items():
        if _retired in cfg:
            raise ValueError(
                f"feature_pipeline.{_retired} is RETIRED: {_why} Remove it from the config; a "
                "retired key must fail, not be silently reinterpreted (F-056).")
    if cfg["sweep_semantics"] not in _SWEEP_SEMANTICS:
        raise ValueError(
            f"feature_pipeline.sweep_semantics={cfg['sweep_semantics']!r} is not one of "
            f"{_SWEEP_SEMANTICS}. An unrecognised value must NOT silently fall through to the "
            "legacy arm -- it would emit a different sweep identity than the config declares."
        )
    return cfg


def resolve_sweep_semantics(cfg: Optional[dict] = None) -> str:
    """THE single source of truth for the sweep identity (batch pipeline, live FeatureStore and
    the causal_structure twin all resolve it here, so batch and live cannot disagree)."""
    if cfg is None:
        from config_layer.production_config import get_prod_section
        cfg = get_prod_section("feature_pipeline")
    value = _require_fp_cfg(cfg, "sweep_semantics")
    if value not in _SWEEP_SEMANTICS:
        raise ValueError(f"feature_pipeline.sweep_semantics={value!r} is not one of {_SWEEP_SEMANTICS}")
    return value


def resolve_liquidity_decay_coeff(cfg: Optional[dict] = None) -> float:
    """Resolve the declared pressure decay; missing references have no numeric substitute."""
    if cfg is None:
        from config_layer.production_config import get_prod_section
        cfg = get_prod_section("feature_pipeline")
    return float(_require_fp_cfg(cfg, "liquidity_decay_coeff"))


def resolve_swing_window(cfg: Optional[dict] = None) -> int:
    """THE single source of truth for the swing half-window `k` (PHASE B, 2026-07-19).

    `swing_window` is TUNABLE STRUCTURAL with the largest blast radius in the feature layer: it
    sets BOTH the pivot half-window (rolling width ``2k+1``) AND the FC1-A causal publication
    delay (``available_at = t+k``) — i.e. WHEN a feature becomes knowable, not merely how it is
    sized. It also defines ``lookback`` on FM-045/FM-046.

    **Provenance rule (why this function exists):** every governance/certification script that
    records a `swing_window` fact MUST resolve it through here — never re-declare the literal —
    so an artifact can never assert a value the pipeline did not actually use. Changing this
    value invalidates artifacts certified against the old one: re-certification, not a re-run.
    """
    if cfg is None:
        from config_layer.production_config import get_prod_section
        cfg = get_prod_section("feature_pipeline")
    return int(_require_fp_cfg(cfg, "swing_window"))


def resolve_double_sweep_window(cfg: Optional[dict] = None) -> int:
    """THE single source of truth for the `double_sweep` lookback window (T-7, 2026-07-19).

    Tier 3 BEHAVIORAL — `double_sweep` carries no FM id, so tuning this redefines no registered
    identity. It is nonetheless resolved through one function because the window is consumed on
    BOTH sides of the batch/live boundary (``compute_structure_liquidity`` and, via
    ``causal_structure``, the live ``FeatureStore``); before T-7 the live side defaulted to a
    literal 5 and silently ignored config.
    """
    if cfg is None:
        from config_layer.production_config import get_prod_section
        cfg = get_prod_section("feature_pipeline")
    return int(_require_fp_cfg(cfg, "double_sweep_window"))


def required_warmup_rows(cfg: Optional[dict] = None) -> int:
    """THE single source of truth for the canonical feature warmup (rows `finalize()` drops).

    `finalize()` excludes only this leading history prefix and rejects later
    nonfinite canonical values. On the active configuration ``ma_slope_z``
    sets the floor through a four-stage rolling chain:

        ma_20          = close.rolling(ma_periods[0]).mean()      first valid @ ma_periods[0] - 1
        ma_slope_20    = ma_20.diff()                             first valid @ ma_periods[0]
        ma_slope_raw = ma_slope_20.rolling(trend_window).mean()  first valid @ + trend_window - 1
        ma_slope_z   = .rolling(zscore_window).mean()/.std()     first valid @ + zscore_window - 1

    The first VALID index is therefore ``(ma_periods[0] - 1) + 1 + (trend_window - 1) +
    (zscore_window - 1)``, and rows ``0..first_valid-1`` are dropped — so the DROP COUNT equals
    that index:

    ⇒ ``ma_periods[0] + (trend_strength_window - 1) + (zscore_window - 1)``. On the active config
    (20 / 10 / 50) that is **78**, matching the measured drop count at 3,949 / 47,275 / 50,169
    rows. (Returning the first-valid *index* and the *count* of dropped rows are the same number
    only because the drop is a prefix; `tests/test_feature_warmup_coupling.py` pins this against
    the real pipeline so the identity cannot drift into an off-by-one.)

    NOT the longest NaN prefix in the frame — ``price_vs_ma50_z`` z-scores out to 98 and ``ma_200``
    to 199 — but neither is canonical, so neither reaches this dropna. ``macd_hist_z`` clears at 49
    because MACD uses ``ewm(adjust=False)`` (valid from row 0).

    **Why this function exists (T-16, 2026-07-23):** `backtest.warmup_candles` was an unrelated
    literal (30) that had no mechanical relationship to this quantity, so bars 30..77 ran through
    the CRT state machine with NO feature row behind them — a second, silent declaration of one
    number (the F-018/F-056/F-057 split-brain class). `BacktestRunner` now resolves the true value
    here and refuses to start when its configured warmup is shorter.
    """
    # Other configured dependencies can exceed the trend chain. The adaptive
    # volume threshold needs valid ratios, not ratio-one warmup placeholders.
    cfg = _resolve_feature_pipeline_cfg(cfg)
    ma_fast = int(_require_fp_cfg(cfg, "ma_periods")[0])
    trend_window = int(_require_fp_cfg(cfg, "trend_strength_window"))
    zscore_window = int(_require_fp_cfg(cfg, "zscore_window"))
    trend_warmup = ma_fast + (trend_window - 1) + (zscore_window - 1)
    return max(
        trend_warmup,
        int(_require_fp_cfg(cfg, "atr_period")),
        int(_require_fp_cfg(cfg, "rsi_period")),
        zscore_window - 1,
        int(_require_fp_cfg(cfg, "volume_ma_window")) - 1,
        int(_require_fp_cfg(cfg, "volume_ma_window"))
        + int(_require_fp_cfg(cfg, "volume_spike_min_samples")) - 2,
    )


def __getattr__(name: str):
    """PEP 562 lazy module attribute — resolves `SWING_WINDOW` from config on first access.

    Deliberately lazy rather than a module-level assignment: resolving at import would create a
    module-execution-time ``features -> config_layer`` edge, which is precisely the cycle risk
    the deferred imports elsewhere in this file guard against (``config_layer.rr.rr_dataset_builder``
    and ``config_layer.crt_engine_v2`` import ``features.*`` in the other direction).

    Nine modules do ``from features.feature_pipeline import SWING_WINDOW``; PEP 562 keeps that
    import working while making the value CONFIG-DERIVED rather than an independent literal, so
    importers and the pipeline can no longer disagree.
    """
    if name == "SWING_WINDOW":
        return resolve_swing_window()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# In-place rolling z-scoring is RETIRED as of v6.0 — every normalized quantity now writes to its
# own `_z` column via NORMALIZE_TO_NEW_COL below, so no column name ever carries a value other
# than the one it names. Kept as an empty list because it is part of this module's public surface
# (imported by probes/tests); anything appended here re-introduces the v3.0 `macd_hist` defect.
NORMALIZE_COLS: list = []

# Columns z-scored into a NEW column instead of being overwritten in place.
# v4.0 introduced this for the MACD split: v3.0 listed `macd_hist` in NORMALIZE_COLS, so the
# emitted `macd_hist` was the z-score, not the `macd_line - macd_signal` its ontology formula
# declared (FM-049's note warned about exactly this).
# v6.0 (CH-schema-v6-normalization-identity) moved the remaining four here for the same reason:
# `trend_strength` (canonical index 11, now `ma_slope_z`), plus the three non-canonical
# `bb_width` / `price_vs_ma20` / `price_vs_ma50`. Each raw stage keeps its own `_raw` name.
NORMALIZE_TO_NEW_COL = {
    "macd_hist_raw": "macd_hist_z",
    "ma_slope_raw": "ma_slope_z",   # FM-084 -> FM-064 (canonical index 11)
    "bb_width_raw": "bb_width_z",
    "price_vs_ma20_raw": "price_vs_ma20_z",
    "price_vs_ma50_raw": "price_vs_ma50_z",
}


# ─────────────────────────────────────────────────────────────────────────────
# STANDALONE FUNCTIONS (canonical pipeline contract)
# ─────────────────────────────────────────────────────────────────────────────

def build_features(row: "pd.Series") -> dict:
    """
    Compute every canonical feature from a single enriched DataFrame row.

    The row MUST come from a DataFrame that has been processed by
    FeaturePipeline.run() — i.e., all intermediate columns must be present.

    CANONICAL_FEATURES is the SINGLE SOURCE OF TRUTH (48 names; dim fixed at v5.0, F-076;
    current schema is v6.0 — two slots renamed in place, F-107, dim unchanged).
    This function returns EXACTLY those keys — no more, no less.

    Args:
        row: a single pandas Series from the enriched DataFrame

    Returns:
        dict with EXACTLY the CANONICAL_FEATURES keys

    Raises:
        ValueError: if any required column is missing from row
        ValueError: if any computed feature is NaN or infinite
    """
    required_cols = list(CANONICAL_FEATURES)
    missing_cols = [c for c in required_cols if c not in row.index]
    if missing_cols:
        raise ValueError(
            f"build_features: row is missing required columns: {missing_cols}. "
            "Ensure FeaturePipeline.run() has been called on the DataFrame first."
        )

    # Build dict with every canonical feature — exact keys, float values
    features = {col: float(row[col]) for col in CANONICAL_FEATURES}

    # NaN guard — fail fast rather than poisoning the model
    for k, v in features.items():
        if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
            raise ValueError(
                f"build_features: feature '{k}' = {v} is invalid (NaN/inf/None). "
                "Check input data quality or warmup period."
            )

    return features

def build_feature_vector(features: dict) -> list:
    """
    Convert a canonical feature dict to a deterministically-ordered list.

    Order is defined by CANONICAL_FEATURES (imported from features.feature_schema).
    This is the ONLY place where dict → vector conversion happens.

    Args:
        features: canonical feature dict (MUST pass validate_features first)

    Returns:
        list of CANONICAL_FEATURE_DIM floats in canonical order
    """
    return [features[f] for f in CANONICAL_FEATURES]


# ─────────────────────────────────────────────────────────────────────────────
# BATCH PIPELINE CLASS
# ─────────────────────────────────────────────────────────────────────────────

class FeaturePipeline:
    """
    Full feature engineering pipeline for batch DataFrame processing.

    Usage
    -----
    >>> pipeline = FeaturePipeline(df)
    >>> enriched_df, vectors = pipeline.run()
    >>> print(pipeline.monitor.summary())   # drift report after run()

    The enriched DataFrame can then be used row-by-row with build_features().
    A FeatureMonitor is attached automatically and updated with every row
    produced by run() so that drift statistics accumulate across batches when
    the same pipeline instance is reused (e.g. incremental live data ingestion).
    """

    def __init__(
        self,
        df: pd.DataFrame,
        monitor: Optional[FeatureMonitor] = None,
        cfg: Optional[dict] = None,
        calendar=None,
        timeframe: str = "M15",
        warmup_through_first_sweep: bool = False,
    ):
        # `warmup_through_first_sweep` (2026-11-20, owner ruling F-131 kept intact): candles_since_sweep has
        # no value before the first sweep and that pre-sweep value is NOT defined here (F-131: pending).
        # False (default, every production caller) = the derived warmup only. True = the warmup also
        # runs through the first sweep, a DATA-DEPENDENT row; finalize() raises when the frame has no
        # sweep at all. Used by the W4 timeframe-stack study for D1/W1, where a 3-month window is short.
        self._warmup_through_first_sweep = bool(warmup_through_first_sweep)
        # CH-timeframe-ssot-v1: every window below is a BAR COUNT tuned on M15, and the candle-pattern
        # and indicator features describe ONE bar of the frame given. The declared timeframe must
        # therefore equal the bar size actually measured in `df["timestamp"]`, else the features would
        # silently describe a different candle than the caller thinks (fail closed).
        from features.calendar_periods import BAR_MINUTES, modal_bar_minutes
        if timeframe not in BAR_MINUTES:
            raise ValueError(f"FeaturePipeline: unknown timeframe {timeframe!r}; expected one of {sorted(BAR_MINUTES)}")
        # min_share: only a REGULAR series has a bar size to measure; an irregular list of timestamps is not checked
        _measured = modal_bar_minutes(df["timestamp"], min_share=_modal_min_share()) if "timestamp" in df.columns else None
        if _measured is not None and _measured != BAR_MINUTES[timeframe]:
            raise ValueError(
                f"FeaturePipeline: declared timeframe {timeframe!r} ({BAR_MINUTES[timeframe]} min) but the frame's "
                f"measured bar size is {_measured} min. Declare the real timeframe "
                f"(FeaturePipeline(df, timeframe=...)); do not run it on a frame of another bar size by accident."
            )
        if timeframe != "M15":
            logger.warning(
                "FeaturePipeline on %s bars: indicator windows, swing/sweep lookbacks and warm-up are BAR COUNTS "
                "tuned on M15, so they span a different amount of time here.", timeframe)
        self.timeframe = timeframe
        # CH-corpus-clock-contract-v1: `df["timestamp"]` is canonical UTC. Day-of-week and the D1
        # grid (PDH/PDL) are CALENDAR concepts: `calendar` (a features.market_calendar.CalendarSpec)
        # is passed explicitly, else taken from the instrument the SSOT frame carries
        # (`df.attrs["instrument"]`). 2026-10-21 (user: bug fix, MKT-E12 declared clock): a frame
        # with neither no longer falls back to the UTC calendar silently -- it raises. Synthetic
        # frames pass `calendar=features.market_calendar.UTC_CALENDAR` explicitly.
        if calendar is None:
            from features.market_calendar import calendar_for_instrument
            _inst = df.attrs.get("instrument")
            if not _inst:
                raise ValueError(
                    "FeaturePipeline: no calendar passed and the frame carries no "
                    "df.attrs['instrument']; the D1 grid (PDH/PDL) would silently use UTC days. "
                    "Load through corpus_store (it tags the frame) or pass calendar=... explicitly.")
            calendar = calendar_for_instrument(_inst)
        self.calendar = calendar
        self.df = df.copy()
        # Drift monitor: injected or created fresh (window_size=500 default).
        # Pass an existing monitor to accumulate statistics across multiple run() calls.
        self.monitor: FeatureMonitor = monitor if monitor is not None else FeatureMonitor()
        # Indicator periods: optional injected cfg, else resolved from the active
        # production config's 'feature_pipeline' section (CLAUDE.md Section 6.5
        # exception, 2026-07-18). `cfg=None` means "resolve from canonical config",
        # never "use a hardcoded fallback" -- resolution is strict, no silent defaults.
        self._fp_cfg = _resolve_feature_pipeline_cfg(cfg)
        self.df.attrs["semantic_contract"] = {
            "id": "FM-STRUCTURAL-ALIGNMENT-V1", "supported_mt5_input_contract": "MT5-TERMINAL-FIELDS-V2",
            "source_measurement_contract": df.attrs.get('measurement_contract_id'),
            "schema_version": SCHEMA_VERSION,
            "normalization_basis": self._fp_cfg['normalization_basis'],
            "sweep_semantics": self._fp_cfg['sweep_semantics'],
            "identity_scope": 'CURRENT' if self._fp_cfg['normalization_basis'] == 'atr_absolute' and self._fp_cfg['sweep_semantics'] == 'e01_lifecycle' else 'HISTORICAL_VARIANT_REQUIRES_QUALIFIED_IDENTITIES',
            "volume_basis": df.attrs.get("volume_basis", "UNKNOWN"),
            "price_basis": df.attrs.get("price_basis", "UNKNOWN"),
            "historical_source_binding_verified": bool(df.attrs.get("source_binding_verified", False)),
        }
        self._validate_input()

    # ------------------------------------------------------------------
    # VALIDATION
    # ------------------------------------------------------------------
    def _validate_input(self) -> None:
        # Phase 1 — all six OHLCV columns must physically exist. No defaults,
        # no auto-generated volume column.
        require_ohlcv_columns(self.df.columns, source="FeaturePipeline")

        # Coerce numeric columns (unparseable cells become NaN, caught below).
        for col in ["open", "high", "low", "close", "volume"]:
            self.df[col] = pd.to_numeric(self.df[col], errors="coerce")

        # Phase 2 — value integrity: no NaN/non-numeric, volume >= 0, candles
        # high/low-consistent. An all-zero (but numeric) volume column is valid
        # data and is later handled by compute_volume_features()'s proxy.
        validate_ohlcv_frame(self.df, source="FeaturePipeline")

    # ------------------------------------------------------------------
    # PRICE FEATURES
    # ------------------------------------------------------------------
    def compute_price_features(self) -> None:
        df = self.df

        df["prev_close"] = df["close"].shift(1)
        df["delta_close"] = df["close"] - df["prev_close"]

        df["candle_body"] = df["close"] - df["open"]
        df["upper_wick"] = df["high"] - np.maximum(df["open"], df["close"])
        df["lower_wick"] = np.minimum(df["open"], df["close"]) - df["low"]

        df["direction"] = np.where(
            df["close"] > df["open"], 1,
            np.where(df["close"] < df["open"], -1, 0)
        ).astype(np.int8)

        self.df = df

    # ------------------------------------------------------------------
    # VOLUME FEATURES
    # Volume identity split (Phase-1 DUPLICATE_FORMULA_IDENTITY_CLOSURE):
    #   FEAT-VOLUME              — source tick/trade volume (never rewritten)
    #   FEAT-VOLUME_RANGE_PROXY  — high-low price-range proxy (explicit column)
    # Legacy T-003 overwrote `volume` with high-low under the same name; that path
    # is no longer a governed authority (shadow evidence only).
    # ------------------------------------------------------------------
    def compute_volume_features(self) -> None:
        df = self.df

        raw_vol = pd.to_numeric(df["volume"], errors="coerce")
        # Optional sibling. A joined MT5 tick-count series stays on this name.
        # It is not copied onto `volume`, and it is not a canonical slot.
        # volume_ratio / volume_spike below bind to source `volume` only.
        if "mt5_tick_count" in df.columns:
            df["mt5_tick_count"] = pd.to_numeric(df["mt5_tick_count"], errors="coerce")
        # Input integrity already refused missing volume. Diagnose actual zeros
        # without turning missing observations into synthetic zero volume.
        vol_is_dead = bool(raw_vol.notna().all() and raw_vol.eq(0).all())

        # Always emit explicit proxy identity (formula: high - low).
        proxy = df["high"] - df["low"]
        df["volume_range_proxy"] = proxy.astype(np.float64)

        if vol_is_dead:
            logger.info(
                "compute_volume_features: volume column is all-zero/NaN — "
                "preserving source volume identity; emitting volume_range_proxy "
                "(high-low) as FEAT-VOLUME_RANGE_PROXY (no same-name substitution)."
            )

        # volume_ratio / volume_spike bind to SOURCE volume only (FEAT-VOLUME family).
        # Window: config feature_pipeline.volume_ma_window (Tier 3 BEHAVIORAL).
        _vol_win = self._fp_cfg["volume_ma_window"]
        df["volume_ma20"] = raw_vol.rolling(_vol_win).mean()
        df["volume_ratio"] = np.where(
            df["volume_ma20"] > 0,
            raw_vol / df["volume_ma20"],
            np.nan,
        )
        # Proxy-derived ratio available only under an explicit name (not volume_ratio).
        proxy_ma20 = proxy.rolling(_vol_win).mean()
        bound_tick_count = (df.attrs.get('volume_basis') == 'MT5_BAR_TICK_COUNT'
                            and df.attrs.get('source_binding_verified') is True)
        df["volume_ratio_valid"] = df["volume_ma20"].gt(0) & df["volume_ma20"].notna() & bound_tick_count
        df["volume_range_proxy_ratio"] = np.where(
            proxy_ma20 > 0,
            proxy / proxy_ma20,
            np.nan,
        )

        # No fixed-rule seed: the adaptive producer owns volume_spike. Unready
        # ratios are unavailable and cannot seed its trailing distribution.

        self.df = df

    # ------------------------------------------------------------------
    # INDICATORS  (pure pandas / numpy — no TA-lib)
    # ------------------------------------------------------------------
    def compute_indicators(self) -> None:
        df = self.df
        _cfg = self._fp_cfg
        _rsi_p, _atr_p = _cfg["rsi_period"], _cfg["atr_period"]
        _ma_periods = _cfg["ma_periods"]
        _bb_p, _bb_std_mult = _cfg["bb_period"], _cfg["bb_std"]
        _macd_fast, _macd_slow, _macd_sig = _cfg["macd_fast"], _cfg["macd_slow"], _cfg["macd_signal"]

        # ── Moving Averages ───────────────────────────────────────────
        # ma_200 is NOT a canonical feature and is currently consumed by nothing.
        # RESTORED 2026-07-19 by explicit decision after a brief removal: kept
        # available for future features and to keep the survivorship-budget rationale
        # below coherent. NOTE it does NOT affect warmup drop -- finalize() drops on
        # CANONICAL_FEATURES only, and ma_200 is not one, so its 199-row NaN tail has
        # never contributed to the drop count (measured canonical warmup: 78 rows,
        # identical with or without it).
        df["ma_20"] = df["close"].rolling(_ma_periods[0]).mean()
        df["ma_50"] = df["close"].rolling(_ma_periods[1]).mean()
        df["ma_200"] = df["close"].rolling(_ma_periods[2]).mean()

        # ── RSI ───────────────────────────────────────────────────────
        # RS = avg_gain / avg_loss, RSI = 100 − 100/(1+RS).
        # NOTE (B0/B1 identity clarification 2026-07-12): avg_gain/avg_loss are SIMPLE rolling means
        # (rolling(period).mean()) — this is SMA-smoothed RSI, NOT Wilder's recursive EWMA smoothing.
        # The RS *ratio form* matches Wilder; the *averaging* does not. Authoritative identity:
        # configs/formulas/market_ontology.yaml rolling_indicators.rsi_14 (FM-042, smoothing_method=SMA).
        # Do NOT silently switch to Wilder EWMA — it changes trained-artifact inputs and gate thresholds.
        # Period is config-driven (feature_pipeline.rsi_period, CLAUDE.md Section 6.5 exception
        # 2026-07-18) — the overbought/oversold THRESHOLDS below (70/30) are NOT in that exception's
        # scope and remain hardcoded.
        # Correct range is strictly [0, 100]; clip guards the 1e-9 denominator edge.
        # Prior bug: formula 100*(gain−loss)/(gain+loss) produced [−100, 100] with
        # mean≈0 and std≈52 — confirmed in gaussian_v5_tradenet scaler statistics.
        delta = df["close"].diff()
        gain = delta.clip(lower=0).rolling(_rsi_p).mean()
        loss = (-delta.clip(upper=0)).rolling(_rsi_p).mean()
        rs = gain / loss.where(loss > 0)
        rsi = 100.0 - 100.0 / (1.0 + rs)
        rsi = rsi.mask((loss == 0) & (gain > 0), 100.0)
        rsi = rsi.mask((loss > 0) & (gain == 0), 0.0)
        rsi = rsi.mask((loss == 0) & (gain == 0), 50.0)
        df["rsi_14"] = rsi.clip(0.0, 100.0)

        # rsi_state thresholds: config feature_pipeline.rsi_overbought / rsi_oversold.
        # Tier 3 BEHAVIORAL — `rsi_state` is NON-canonical and is not part of FM-042's formula,
        # so tuning these does not redefine a registered identity.
        df["rsi_state"] = np.where(
            df["rsi_14"] > self._fp_cfg["rsi_overbought"], 1,
            np.where(df["rsi_14"] < self._fp_cfg["rsi_oversold"], -1, 0)
        ).astype(np.int8)

        # ── ATR ───────────────────────────────────────────────────────
        # Period is config-driven (feature_pipeline.atr_period).
        tr1 = df["high"] - df["low"]
        tr2 = (df["high"] - df["close"].shift(1)).abs()
        tr3 = (df["low"]  - df["close"].shift(1)).abs()
        df["true_range"] = np.maximum(tr1, np.maximum(tr2, tr3))
        df["atr_14_raw"] = df["true_range"].rolling(_atr_p).mean()
        df["atr_14"] = df["atr_14_raw"]

        # ── Bollinger Bands ──────────────────────────────────────────
        # Period/std multiplier are config-driven (feature_pipeline.bb_period/bb_std).
        bb_ma = df["close"].rolling(_bb_p).mean()
        bb_std = df["close"].rolling(_bb_p).std(ddof=1)
        df["bb_upper"] = bb_ma + _bb_std_mult * bb_std
        df["bb_lower"] = bb_ma - _bb_std_mult * bb_std
        df["bb_width_raw"] = df["bb_upper"] - df["bb_lower"]
        df["bb_position"] = (df["close"] - df["bb_lower"]) / (df["bb_width_raw"] + 1e-9)

        # ── MACD ─────────────────────────────────────────────────────
        # Fast/slow/signal spans are config-driven (feature_pipeline.macd_fast/slow/signal).
        ema_fast_macd = df["close"].ewm(span=_macd_fast, adjust=False).mean()
        ema_slow_macd = df["close"].ewm(span=_macd_slow, adjust=False).mean()
        df["macd_line"] = ema_fast_macd - ema_slow_macd
        df["macd_signal"] = df["macd_line"].ewm(span=_macd_sig, adjust=False).mean()
        df["macd_hist_raw"] = df["macd_line"] - df["macd_signal"]   # FM-049 (v4.0: raw, not overwritten)

        self.df = df

    # ------------------------------------------------------------------
    # TREND FEATURES
    # ------------------------------------------------------------------
    def compute_trend_features(self) -> None:
        df = self.df
        # Window is config-driven (feature_pipeline.trend_strength_window).
        _trend_window = self._fp_cfg["trend_strength_window"]

        df["price_vs_ma20_raw"] = df["close"] - df["ma_20"]
        df["price_vs_ma50_raw"] = df["close"] - df["ma_50"]
        df["ma_slope_20"] = df["ma_20"].diff()
        df["ma_slope_raw"] = df["ma_slope_20"].rolling(_trend_window).mean()   # FM-084

        self.df = df

    # ------------------------------------------------------------------
    # VOLATILITY REGIME
    # ------------------------------------------------------------------
    def compute_volatility_regime(self) -> None:
        """Emit three distinct volatility-rank identities (Phase-1 + FC1-D).

        Production vector column ``volatility_regime`` binds to
        **ROLLING_CAUSAL** ATR percentile terciles (N=200) — FC1-D (2026-07-11),
        per FC-0.5 adjudication (``SEPARATE_LOCAL_VOLATILITY_CONTEXT_FEATURE``).
        Semantic: local ATR-percentile context, **not** latent Regime Detection.

        GLOBAL_BATCH rank remains on ``volatility_regime_global_batch`` only
        (research/legacy; non-PIT full-frame rank). Expanding remains a distinct
        causal column. Env ``TRUST_VOLREGIME_CAUSAL`` may dual-emit research_view
        but must NOT mutate production or identity columns.
        """
        df = self.df
        atr = df["atr_14"]
        # TUNABLE STRUCTURAL — config-driven, but changing these redefines FM-050; requires
        # ontology formula sync + artifact re-certification. (Was the FC-0.5 adjudicated N=200.)
        _ROLL_N = self._fp_cfg["volatility_percentile_window"]
        _terc_lo = self._fp_cfg["volatility_tercile_low"]
        _terc_hi = self._fp_cfg["volatility_tercile_high"]

        def _tercile(atr_pct: pd.Series) -> pd.Series:
            return np.select(
                [atr_pct < _terc_lo, atr_pct < _terc_hi],
                [0, 1],
                default=2,
            ).astype(np.int8)

        # GLOBAL_BATCH — research/legacy only (non-PIT full-frame rank)
        global_pct = atr.rank(pct=True, method="average")
        df["volatility_regime_global_batch"] = _tercile(global_pct)

        # EXPANDING_CAUSAL — distinct identity (long-memory; not production)
        expand_pct = atr.expanding(min_periods=1).rank(pct=True)
        df["volatility_regime_expanding_causal"] = _tercile(expand_pct)

        # ROLLING_CAUSAL — production bind (FC1-D)
        roll_pct = atr.rolling(_ROLL_N, min_periods=1).rank(pct=True)
        df["volatility_regime_rolling_causal"] = _tercile(roll_pct)
        df["volatility_regime"] = df["volatility_regime_rolling_causal"]

        # Research convenience: env may *select which column to copy* into a
        # shadow view, but must not rewrite production or identity columns.
        import os as _os
        _vr_mode = _os.environ.get("TRUST_VOLREGIME_CAUSAL", "").strip().lower()
        if _vr_mode == "expanding":
            df["volatility_regime_research_view"] = df["volatility_regime_expanding_causal"]
        elif _vr_mode in ("rolling", "global", "global_batch"):
            # rolling is already production; global is legacy view
            if _vr_mode in ("global", "global_batch"):
                df["volatility_regime_research_view"] = df["volatility_regime_global_batch"]
            else:
                df["volatility_regime_research_view"] = df["volatility_regime_rolling_causal"]
        elif _vr_mode:
            logger.warning(
                "compute_volatility_regime: unknown TRUST_VOLREGIME_CAUSAL=%r — ignored",
                _vr_mode,
            )

        self.df = df

    # ------------------------------------------------------------------
    # CONTEXT FEATURES
    # ------------------------------------------------------------------
    def compute_context(self) -> None:
        df = self.df

        df["timestamp"] = pd.to_datetime(df["timestamp"])
        # `timestamp` is canonical UTC (corpus SSOT). Day-of-week follows the market CALENDAR
        # (the day starts at the calendar's day_start, e.g. 17:00 New York for FX/metals).
        df["day_of_week"] = self.calendar.wall_series(df["timestamp"]).dt.dayofweek.astype(np.int8)

        # hour_of_day/session (FM-052) are UTC hours: the windows in `session_windows_utc` are
        # authored in UTC and the timestamp IS UTC — no conversion happens here (clock contract).
        df["hour_of_day"] = df["timestamp"].dt.hour.astype(np.int8)

        # FM-052 session encoding — v4.0 window model {ASIA, LONDON, NEWYORK, OVERLAP, CLOSED}.
        # The math is NOT inlined here: features/session_classifier.py is the single owner, and it
        # also owns the (deliberately separate) session FILTER vocabulary. Inlining it here is how
        # the v3.0 encoding drifted away from feature_schema.SESSION_MAP by a permutation.
        from features import session_classifier as _sc
        df["session"] = _sc.classify_session_feature_series(df["hour_of_day"], cfg=self._fp_cfg)

        self.df = df

    # ------------------------------------------------------------------
    # STRUCTURE + LIQUIDITY  (swing detection, BOS, trap logic)
    # ------------------------------------------------------------------
    def compute_structure_liquidity(self) -> None:
        """Structure + liquidity with explicit swing identity split (FC1-A).

        Pivot *math* is unchanged (local max/min over ``w=2·k+1``, center=True).
        **Publication** for production columns is CAUSAL DELAYED: flags and last
        swing prices are the centered pivot shifted by ``k=SWING_WINDOW`` so bar
        ``t`` only uses information through ``t`` (available_at = t+k relative
        to the pivot event). Centered-batch identities remain on explicit
        ``*_centered_batch`` columns for research/legacy. The full structure
        graph (HH/LL/BOS/sweep/liquidity/retest secondaries) binds only to the
        causal last-swing prices — no hybrid centered→causal graph.

        Env ``TRUST_SWING_CAUSAL`` must NOT mutate either identity; it may only
        dual-emit research_view columns.
        """
        df = self.df
        # TUNABLE STRUCTURAL — from this instance's config, NOT the module attribute, so an
        # injected cfg is honoured. k sets the pivot width (2k+1) AND the FC1-A causal delay.
        _s = self._fp_cfg["swing_window"]
        w = 2 * _s + 1

        # ── CENTERED_BATCH swing (research / legacy identity; may leak) ─
        roll_high = df["high"].rolling(w, center=True, min_periods=w).max()
        roll_low  = df["low"].rolling(w, center=True, min_periods=w).min()

        # 2026-10-21 (user: bug fix, MKT-L01 divergence "equal highs each a pivot"): a pivot is a
        # STRICT extreme -- higher (lower) than every other bar of its 2k+1 window; a tie is not
        # a pivot. Still a full centered window (min_periods=w on roll_high/roll_low).
        _h, _l = df["high"], df["low"]
        _left_h = _h.shift(1).rolling(_s, min_periods=_s).max()
        _right_h = _h[::-1].shift(1).rolling(_s, min_periods=_s).max()[::-1]
        _left_l = _l.shift(1).rolling(_s, min_periods=_s).min()
        _right_l = _l[::-1].shift(1).rolling(_s, min_periods=_s).min()[::-1]
        swing_high_centered = ((_h == roll_high) & (_h > _left_h) & (_h > _right_h)).astype(np.int8)
        swing_low_centered  = ((_l == roll_low) & (_l < _left_l) & (_l < _right_l)).astype(np.int8)

        if swing_high_centered.equals(swing_low_centered):
            raise AssertionError(
                "compute_structure_liquidity: swing_high and swing_low are "
                "bit-for-bit identical — column reference bug detected."
            )

        df["swing_high_centered_batch"] = swing_high_centered
        df["swing_low_centered_batch"] = swing_low_centered

        last_high_centered = df["high"].where(swing_high_centered == 1).ffill()
        last_low_centered = df["low"].where(swing_low_centered == 1).ffill()
        df["last_swing_high_price_centered_batch"] = last_high_centered
        df["last_swing_low_price_centered_batch"] = last_low_centered

        # ── CAUSAL_CONFIRMED swing (production publication; shift by k) ─
        swing_high_causal = swing_high_centered.shift(_s).fillna(0).astype(np.int8)
        swing_low_causal = swing_low_centered.shift(_s).fillna(0).astype(np.int8)
        last_high_causal = last_high_centered.shift(_s)
        last_low_causal = last_low_centered.shift(_s)

        df["swing_high_causal_confirmed"] = swing_high_causal
        df["swing_low_causal_confirmed"] = swing_low_causal
        df["last_swing_high_price_causal"] = last_high_causal
        df["last_swing_low_price_causal"] = last_low_causal

        # Production vector columns → CAUSAL delayed publication (FC1-A)
        df["swing_high"] = swing_high_causal
        df["swing_low"] = swing_low_causal
        df["last_swing_high_price"] = last_high_causal
        df["last_swing_low_price"] = last_low_causal

        # Research dual-emit only — never mutate production or centered_batch.
        import os as _os
        if _os.environ.get("TRUST_SWING_CAUSAL") == "1":
            df["swing_high_research_view"] = swing_high_causal
            df["swing_low_research_view"] = swing_low_causal

        # Structure graph: causal refs only (coherent closure; no hybrid)
        ref_high = df["last_swing_high_price"].shift(1)
        ref_low  = df["last_swing_low_price"].shift(1)

        # Schema v11.0 (2026-11-17, user-authorized semantic alignment): the higher_high /
        # lower_low slots carry the swing-SEQUENCE states FM-304 / FM-305 (latest confirmed
        # swing high above the one before it; latest confirmed swing low below the one before
        # it), the same rule family as FM-121..123. The earlier one-bar pierce readings
        # (FM-055 / FM-056: this bar's high/low beyond the previous published swing) are
        # retired from the vector. Raw last-swing prices (NaN until the first confirmation)
        # are the inputs; do not fill them first.
        from features.structure_sequence import swing_sequence_extreme_states, swing_sequence_states
        _seq_args = (
            df["swing_high"].to_numpy(),
            df["swing_low"].to_numpy(),
            df["last_swing_high_price"].to_numpy(),
            df["last_swing_low_price"].to_numpy(),
        )
        _hh, _ll = swing_sequence_extreme_states(*_seq_args)
        df["higher_high"] = _hh
        df["lower_low"] = _ll
        _hl, _lh, _side = swing_sequence_states(*_seq_args)
        df["higher_low"] = _hl
        df["lower_high"] = _lh
        df["sideways"] = _side

        # FM-055 / FM-056 one-bar pierce readings (this bar's high / low beyond the previous
        # published swing): non-vector columns from schema v11.0, under names that say what
        # they measure. NaN references compare False.
        df["high_beyond_swing_high"] = (df["high"] > ref_high).astype(np.int8)
        df["low_beyond_swing_low"] = (df["low"] < ref_low).astype(np.int8)

        # FM-057 close-beyond-swing location state: a non-vector column from schema v11.0.
        # It is the input of the structure break event below, and nothing else.
        df["close_beyond_swing"] = np.where(
            df["close"] > ref_high,  1,
            np.where(df["close"] < ref_low, -1, 0)
        ).astype(np.int8)

        # FM-306..309: one break-event definition (features.structure_events), classified
        # against the structure before it. break_of_structure (slot 22) is the event that
        # continues the structure; change_of_character (slot 47) is the event against it.
        from features.structure_events import classify_structure_events, structure_break_events
        _ev, _ev_level = structure_break_events(
            df["close_beyond_swing"].to_numpy(), ref_high.to_numpy(), ref_low.to_numpy())
        _bias, _bos, _choch = classify_structure_events(_ev)
        df["structure_break_event"] = _ev
        df["structure_break_level"] = _ev_level
        df["structure_bias"] = _bias
        df["break_of_structure"] = _bos
        df["change_of_character"] = _choch.astype(np.float32)

        sweep_high = (df["high"] > ref_high) & (df["close"] <= ref_high)
        sweep_low  = (df["low"]  < ref_low)  & (df["close"] >= ref_low)

        if self._fp_cfg["sweep_semantics"] == SWEEP_E01_LIFECYCLE:
            # FM-090: MKT-E01 on every ACTIVE swing level, consumed once SWEPT or BROKEN; the one
            # lifecycle implementation (features.level_lifecycle). Per-side flags are kept as
            # internal (non-vector) columns so FM-092 double_sweep reads events, not the signed
            # slot. UPPER-first projection into the slot (declared encoding).
            from features.level_lifecycle import swing_level_sweeps
            up, down, up_extent, down_extent, sweep_events = swing_level_sweeps(df["high"].to_numpy(), df["low"].to_numpy(),
                                          df["close"].to_numpy(), df["swing_high"].to_numpy(),
                                          df["swing_low"].to_numpy(), k=_s, return_observations=True)
            df["sweep_upper_overshoot"] = up_extent
            df["sweep_lower_overshoot"] = down_extent
            df["sweep_events"] = sweep_events
            df["_e01_sweep_upper"] = up
            df["_e01_sweep_lower"] = down
            df["liquidity_sweep"] = np.where(up == 1, 1, np.where(down == 1, -1, 0)).astype(np.int8)
        else:
            df["liquidity_sweep"] = np.where(
                sweep_high,  1,
                np.where(sweep_low, -1, 0)
            ).astype(np.int8)

        self.df = df

    # ------------------------------------------------------------------
    # NORMALIZATION  (rolling z-score, 50-bar window)
    # ------------------------------------------------------------------
    def compute_normalization(self) -> None:
        df = self.df
        for col in NORMALIZE_COLS:
            if col not in df.columns:
                raise ValueError(
                    f"compute_normalization: column '{col}' not found. "
                    "Ensure indicators and trend features are computed first."
                )
            # TUNABLE STRUCTURAL — config-driven, but this window is written into FM-049's
            # formula (macd_hist's emitted value is the z-scored one) and it is what sets the
            # ~78-row canonical warmup. Changing it moves BOTH (see T-5: the fixed
            # _warmup_budget=300 does not track this value).
            _z_win = self._fp_cfg["zscore_window"]
            rolling_mean = df[col].rolling(_z_win).mean()
            rolling_std  = df[col].rolling(_z_win).std(ddof=1)
            df[col] = (df[col] - rolling_mean) / rolling_std.where(rolling_std > 0)

        # v4.0: z-score into a SEPARATE column so the source keeps its declared meaning.
        _z_win = self._fp_cfg["zscore_window"]
        for src_col, dst_col in NORMALIZE_TO_NEW_COL.items():
            if src_col not in df.columns:
                raise ValueError(
                    f"compute_normalization: column '{src_col}' not found. "
                    "Ensure indicators and trend features are computed first."
                )
            rolling_mean = df[src_col].rolling(_z_win).mean()
            rolling_std  = df[src_col].rolling(_z_win).std(ddof=1)
            df[dst_col] = (df[src_col] - rolling_mean) / rolling_std.where(rolling_std > 0)
        self.df = df

    # ------------------------------------------------------------------
    # CANONICAL FEATURE COMPUTATION
    # ------------------------------------------------------------------

    def compute_canonical_price_features(self) -> None:
        """Compute body_ratio, candle_range, body_size, price_position from OHLC.

        Canonical definitions live in src/features/candle_math.py (body_size,
        candle_range, body_ratio). These vectorized numpy forms MUST equal the scalar
        primitives — enforced by tests/test_candle_math.py (parity battery).

        v4.0: the column formerly named `wick_size` is now `candle_range`. Pure rename, zero math
        change — it always held `high - low`, never a wick magnitude (those are upper_wick /
        lower_wick). The ontology already declared FM-002 `candle_range` with
        `misnomer_alias: wick_size`; the vector now agrees with the ontology.
        """
        df = self.df

        df["body_size"] = (df["close"] - df["open"]).abs()         # == candle_math.body_size
        df["candle_range"] = df["high"] - df["low"]                 # == candle_math.candle_range

        df["body_ratio"] = np.where(                               # == candle_math.body_ratio
            df["candle_range"] > 0,
            df["body_size"] / df["candle_range"],
            np.nan
        ).astype(np.float32)

        df["price_position"] = np.where(
            df["candle_range"] > 0,
            (df["close"] - df["low"]) / df["candle_range"],
            np.nan  # no position fraction is observed when the range is zero
        ).astype(np.float32)

    def compute_canonical_volatility_features(self) -> None:
        """Compute atr, range_size, volatility_ratio."""
        df = self.df

        df["atr_relative"] = np.where(
            (df["close"] > 0) & np.isfinite(df["close"]) & np.isfinite(df["atr_14_raw"]),
            df["atr_14_raw"] / df["close"],
            np.nan
        ).astype(np.float32)

        # Window: config feature_pipeline.range_size_window (Tier 3 — `range_size` is
        # non-canonical, no FM id).
        _rng_win = self._fp_cfg["range_size_window"]
        range_high = df["high"].rolling(_rng_win).max()
        range_low = df["low"].rolling(_rng_win).min()
        df["range_size"] = np.where(
            df["close"] > 0,
            (range_high - range_low) / df["close"],
            np.nan
        ).astype(np.float32)

        df["volatility_ratio"] = np.where(
            (df["atr_relative"] > 0) & (df["close"] > 0) & np.isfinite(df["atr_relative"])
            & np.isfinite(df["close"]) & np.isfinite(df["high"]) & np.isfinite(df["low"]),
            (df["high"] - df["low"]) / (df["atr_relative"] * df["close"]),
            np.nan
        ).astype(np.float32)

    def compute_candle_patterns(self) -> None:
        """Schema v8.0 slots 54-70 plus morning_star at slot 71 (FM-103..FM-120).

        All math lives in `features.candle_patterns` (the registered authority); this stage only
        supplies its inputs: OHLC, the canonical price-unit ATR (FM-074 `atr_14_raw`, never the
        close-relative `atr`), and the bar-contiguity mask from `timestamp` (two-bar patterns are
        not formed across session/weekend gaps). Thresholds: `feature_pipeline.candle_patterns`.
        """
        df = self.df
        params = _cp.CandlePatternParams.from_cfg(self._fp_cfg["candle_patterns"])
        contiguous = _cp.contiguous_mask(pd.to_datetime(df["timestamp"]).to_numpy())
        cols = _cp.compute_all(
            df["open"].to_numpy(), df["high"].to_numpy(), df["low"].to_numpy(),
            df["close"].to_numpy(), df["atr_14_raw"].to_numpy(), contiguous, params,
        )
        for name in _cp.PATTERN_COLUMNS:
            df[name] = cols[name]
        # FM-120 is computed with the pattern block and is not a member of PATTERN_COLUMNS.
        df["morning_star"] = cols["morning_star"]

    def compute_canonical_ema_features(self) -> None:
        """Compute ema_fast, ema_slow, ema_spread, momentum_score.

        Spans are config-driven (feature_pipeline.ema_fast_span/ema_slow_span,
        CLAUDE.md Section 6.5 exception 2026-07-18). CRT soft confirmation consumes
        these canonical values through BarFeatureFrame. The legacy
        crt_engine.ema_fast/ema_slow config fields no longer control an EMA.

        `ema_spread` / `momentum_score` emit ONE of two registered identities, selected by
        `feature_pipeline.normalization_basis` (2026-07-22, program
        FM-030-031-DIMENSIONAL-MIX-MIGRATION):

          atr_relative (DEFAULT)  FM-022 / FM-023 -- numerator / `atr`. `atr` is close-relative
                                  (atr_14_raw/close), so an ABSOLUTE-price numerator over it
                                  scales with price level. This arm is the pre-2026-07-22
                                  expression verbatim; the freeze-pin vector SHA is its proof.
          atr_absolute            FM-030 / FM-031 -- numerator / (`atr` * `close`), i.e.
                                  divided by absolute-price ATR. Scale-invariant. Identical to
                                  the legacy arm divided by `close`.

        Scalar equivalents: derived_math.ema_spread / momentum_score (legacy) and
        derived_math.ema_spread_atr / momentum_score_atr (corrected). Column NAMES and the
        canonical vector (48-dim, schema v6.0) are the same under either basis -- this selects
        the math, not the schema.
        """
        df = self.df
        _ema_fast_span = self._fp_cfg["ema_fast_span"]
        _ema_slow_span = self._fp_cfg["ema_slow_span"]
        _basis = self._fp_cfg["normalization_basis"]

        df["ema_fast"] = df["close"].ewm(span=_ema_fast_span, adjust=False).mean().astype(np.float32)
        df["ema_slow"] = df["close"].ewm(span=_ema_slow_span, adjust=False).mean().astype(np.float32)

        # Use np.nan (not 0.0) when the denominator is unavailable so finalize() drops the
        # warmup rows instead of silently injecting 0.0 into training samples. Both arms share
        # this discipline, so warm-up drop semantics are basis-independent.
        if _basis == "atr_relative":
            _denom = df["atr_relative"]
            _valid = df["atr_relative"] > 0
        else:  # "atr_absolute" -- validated in _resolve_feature_pipeline_cfg
            _denom = df["atr_relative"] * df["close"]
            _valid = (df["atr_relative"] > 0) & (df["close"] > 0)

        df["ema_spread"] = np.where(
            _valid,
            (df["ema_fast"] - df["ema_slow"]) / _denom,
            np.nan
        ).astype(np.float32)

        df["momentum_score"] = np.where(
            _valid,
            df["close"].diff() / _denom,
            np.nan
        ).astype(np.float32)

    def compute_canonical_trend_features(self) -> None:
        """Compute trend_bias from EMA fast/slow state."""
        df = self.df
        df["trend_bias"] = np.where(
            df["ema_fast"] > df["ema_slow"], 1,
            np.where(df["ema_fast"] < df["ema_slow"], -1, 0)
        ).astype(np.float32)

    def compute_canonical_structure_features(self) -> None:
        """Compute sweep_detected, displacement_flag, retest_flag, double_sweep."""
        df = self.df

        df["sweep_detected"] = (df["liquidity_sweep"] != 0).astype(np.int8)
        # Trap-first displacement marker: strong candle body vs total wick/range.
        # Multiplier: config feature_pipeline.displacement_strong_body_mult (Tier 3 —
        # `displacement_flag` is non-canonical, no FM id).
        strong_body = df["body_size"] > (
            df["candle_range"] * self._fp_cfg["displacement_strong_body_mult"]
        )
        df["displacement_flag"] = np.where(
            strong_body & (df["atr_relative"] > 0),
            1,
            0,
        ).astype(np.int8)

        # Retest: after a sweep, price returns close to fast EMA within ATR-based band.
        # Rolling window so retests up to N bars after the sweep are captured (was a 1-bar
        # .shift(1) which forced the counter to 1 always).
        # Config: feature_pipeline.retest_lookback / retest_atr_band_mult. `retest_flag` is an
        # internal (non-vector) column registered as FM-061; it reads liquidity_sweep, so under
        # sweep_semantics == "e01_lifecycle" it is FM-094 and the retest_depth it gates is FM-095.
        _RETEST_LOOKBACK = self._fp_cfg["retest_lookback"]
        recent_sweep = (
            (df["liquidity_sweep"] != 0)
            .rolling(window=_RETEST_LOOKBACK, min_periods=1)
            .max()
            .astype(bool)
        )
        near_fast_ema = (df["close"] - df["ema_fast"]).abs() <= (
            self._fp_cfg["retest_atr_band_mult"] * df["atr_relative"] * df["close"]
        )
        df["retest_flag"] = (recent_sweep & near_fast_ema).astype(np.int8)
        if self._fp_cfg["sweep_semantics"] == "e01_lifecycle":
            # Qualified FM-094 transport; legacy FM-061 is a distinct profile.
            df["retest_flag_e01"] = df["retest_flag"]

        # Double sweep: both sweep directions seen in a short recent window.
        # Config: feature_pipeline.double_sweep_window (Tier 3 — `double_sweep` is unregistered).
        # T-7 CLOSED (2026-07-19): the LIVE path (core/feature_store.py ->
        # causal_structure.causal_structure_at_bar) now resolves the same key through
        # resolve_double_sweep_window() instead of a signature literal, so batch and live are a
        # single source. Parity floor: tests/test_fc1a_swing_causal.py.
        window = self._fp_cfg["double_sweep_window"]
        if self._fp_cfg["sweep_semantics"] == SWEEP_E01_LIFECYCLE:
            # FM-092 (MKT-C04 v2): per-side MKT-E01 events, so a two-sided bar counts.
            up_events = df["_e01_sweep_upper"] == 1
            down_events = df["_e01_sweep_lower"] == 1
        else:
            up_events = df["liquidity_sweep"] > 0
            down_events = df["liquidity_sweep"] < 0
        seen_up = (
            up_events
            .rolling(window=window, min_periods=1)
            .max()
            .astype(bool)
        )
        seen_down = (
            down_events
            .rolling(window=window, min_periods=1)
            .max()
            .astype(bool)
        )
        df["double_sweep"] = (seen_up & seen_down).astype(np.int8)

    def compute_canonical_temporal_features(self) -> None:
        """Compute candles_since_sweep, retest_depth, disp_strength."""
        df = self.df

        # np.nan fallbacks — finalize() drops these rows; 0.0 would silently
        # inject invalid samples during the ATR warmup period.
        df["disp_strength"] = np.where(
            (df["atr_relative"] > 0) & (df["close"] > 0),
            df["body_size"] / (df["atr_relative"] * df["close"]),
            np.nan,
        ).astype(np.float32)
        # TUNABLE STRUCTURAL — these bounds ARE part of FM-020's registered formula
        # ("clip(body_size / (atr * close), 0.0, 3.0)"); changing them redefines the identity.
        df["disp_strength"] = df["disp_strength"].clip(
            lower=self._fp_cfg["disp_strength_clip_low"],
            upper=self._fp_cfg["disp_strength_clip_high"],
        ).astype(np.float32)

        # retest_depth is only defined when retest_flag == 1; on every other bar
        # the feature is semantically "no retest", which we encode as 0.0 (NOT NaN).
        # NaN would propagate into finalize()'s dropna(subset=CANONICAL_FEATURES)
        # and silently delete ~52% of bars — breaking the timestamp → row-index map
        # the backtest loop uses (see backtest_v2.py:1500-1530). ATR-warmup rows are
        # still cleanly dropped via the NaN fallbacks in disp_strength / ema_spread
        # / momentum_score, so no invalid warm-up samples leak through.
        #
        # Schema v11.0 (2026-11-17, user-authorized semantic alignment): the retest_depth slot
        # is FM-311 — distance from the close to the swing level the latest structure break
        # closed beyond, in price ATR (FM-074 atr * close), on bars where price is back at
        # that level (FM-310 level_retest_flag). The earlier reading (FM-021 / FM-095: distance
        # to the fast EMA after a sweep) is retired from the vector; its gate `retest_flag`
        # (FM-061 / FM-094) stays as the non-vector column the CRT state resolver reads.
        # Window, band and clip are the existing feature_pipeline.retest_* keys.
        from features.structure_events import level_retest
        _atr_price = (df["atr_relative"] * df["close"]).where((df["atr_relative"] > 0) & (df["close"] > 0), np.nan)
        _lr_flag, _lr_depth = level_retest(
            df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy(),
            _atr_price.to_numpy(),
            df["structure_break_event"].to_numpy(), df["structure_break_level"].to_numpy(),
            lookback=int(self._fp_cfg["retest_lookback"]),
            band_mult=float(self._fp_cfg["retest_atr_band_mult"]),
            clip_low=float(self._fp_cfg["retest_depth_clip_low"]),
            clip_high=float(self._fp_cfg["retest_depth_clip_high"]),
        )
        df["level_retest_flag"] = _lr_flag
        df["retest_depth"] = _lr_depth.astype(np.float32)

        # Count bars since the last liquidity sweep (the event that SET UP the
        # retest), not since the retest_flag itself.  Previously this used
        # retest_flag.cumsum(), which made cumcount()=0 at every retest candle
        # (the retest_flag candle IS the first candle of its group) — giving
        # zero variance in training data.  Grouping by sweep events instead
        # yields N=2–5 at a typical retest candle, producing a meaningful signal.
        # Event age must be founded by the declared sweep dependency. A retest
        # flag is a different event and cannot substitute for missing sweeps.
        if "liquidity_sweep" not in df.columns:
            raise ValueError("compute_canonical_temporal_features: missing liquidity_sweep dependency")
        sweep_values = df["liquidity_sweep"]
        if not (np.isfinite(sweep_values) & sweep_values.isin([-1, 0, 1])).all():
            raise ValueError("compute_canonical_temporal_features: liquidity_sweep must be an available -1/0/+1 event; no inferred founding")
        sweep_groups = (sweep_values != 0).astype(int).cumsum()
        bars_since_sweep = df.groupby(sweep_groups).cumcount()
        # Preserve long elapsed-bar counts; int16 wraps negative after 32767.
        df["candles_since_sweep"] = bars_since_sweep.where(sweep_groups > 0).astype(np.float64)

        df["candles_since_sweep_valid"] = sweep_groups.gt(0)
        df["retest_depth_valid"] = (df["level_retest_flag"] == 1) & df["atr_relative"].gt(0) & df["close"].gt(0)

    def compute_liquidity_distance(self) -> None:
        """
        Compute ATR-normalised distance to nearest liquidity level.

        No lookahead: all reference levels use .shift(1) so they reflect
        the state BEFORE the current bar opens.

        Populates:
          liquidity_distance       — abs(close - nearest_level) / (atr_relative * close);
                                     NaN for invalid ATR or no level available
          liquidity_proximity_score — exp(liquidity_decay_coeff * liquidity_distance), clipped [0, 1];
                                     higher = price is closer to a sweep zone

        Live safety note (FC1-A):
          Swing publications are causal-delayed (available_at=t+k).
          This method shifts the ACTIVE level book by 1 so refs are pre-open state. Live
          FeatureStore re-derives the same causal structure from OHLCV history.
        """
        df = self.df

        # Reference levels: the nearest still-ACTIVE swing level on each side as of the PREVIOUS
        # bar (known before this bar opens). 2026-10-21 (user: bug fix, MKT-E01/MKT-L01): a level
        # stays a liquidity level only until it is SWEPT or BROKEN. Before, the distance was taken
        # to the last swing high/low and the last BOS level even after they were swept or closed
        # through. Same level book as FM-140/141 (features.level_lifecycle.nearest_active_levels).
        from features.level_lifecycle import nearest_active_levels
        _act_up, _act_dn = nearest_active_levels(
            df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy(),
            df["swing_high"].to_numpy(), df["swing_low"].to_numpy(),
            k=self._fp_cfg["swing_window"])
        ref_high = pd.Series(_act_up, index=df.index).shift(1)
        ref_low  = pd.Series(_act_dn, index=df.index).shift(1)

        # ATR in absolute price units (atr column is close-relative; multiply back).
        # Guard: atr_safe is NaN when atr is 0 or NaN — produces NaN distance.
        atr_abs  = df["atr_relative"] * df["close"]
        atr_safe = atr_abs.where(atr_abs > 0, np.nan)

        # Candidate distances (non-negative, ATR-normalised)
        dist_high = (df["close"] - ref_high).abs() / atr_safe
        dist_low  = (df["close"] - ref_low).abs()  / atr_safe

        # Nearest of the two active levels (NaN when neither side has one)
        nearest = pd.concat([dist_high, dist_low], axis=1).min(axis=1)
        df["liquidity_distance"] = nearest.clip(lower=0.0).astype(np.float32)

        # Pressure score: exp(decay × distance) → high score when price near liquidity.
        # A missing level/distance cannot become an invented distance or pressure.
        df["liquidity_proximity_score"] = (
            np.exp(
                self._fp_cfg["liquidity_decay_coeff"]
                * df["liquidity_distance"]
            )
        ).clip(0.0, 1.0).astype(np.float32)

        self.df = df

    def promote_volume_spike(self) -> None:
        """
        Replace fixed-threshold volume_spike with adaptive 75th-percentile threshold.

        Rationale: fixed 1.5× threshold is not forex-safe across instruments with
        different volume characteristics. Adaptive percentile adjusts to the
        instrument's own distribution.

        The sole producer of volume_spike; no earlier fixed-rule seed is used.

        Unavailable until the configured minimum number of valid ratios exists.
        No lookahead: rolling window uses trailing only (no center=True).
        """
        df = self.df

        # FM-063: one adaptive equation, with explicit readiness.
        _ADAPTIVE_WINDOW     = self._fp_cfg["volume_spike_adaptive_window"]
        _MIN_SAMPLES         = self._fp_cfg["volume_spike_min_samples"]
        _PERCENTILE          = self._fp_cfg["volume_spike_percentile"]

        vol_ratio = df["volume_ratio"]
        rolling_thresh = vol_ratio.rolling(
            window=_ADAPTIVE_WINDOW, min_periods=_MIN_SAMPLES
        ).quantile(_PERCENTILE / 100.0)

        ready = np.isfinite(vol_ratio) & np.isfinite(rolling_thresh)
        df["volume_spike"] = np.where(ready, (vol_ratio > rolling_thresh).astype(float), np.nan)

        self.df = df

    def compute_canonical_session(self) -> None:
        """Ensure session is int-encoded properly."""
        df = self.df
        df["session"] = df["session"].astype(np.int8)

    def compute_smc_features(self) -> None:
        """CH-htfcrt-parent-candle-smc-v1 (2026-08-15): the 9 SMC (smart-money-concepts)
        primitives — order_block_distance, fvg_distance, breaker_distance,
        mitigation_block_distance, pdh_distance, pdl_distance, eqh_distance, eql_distance,
        change_of_character.

        UNLIKE every other `compute_*` method in this class, this is NOT vectorized: the
        underlying `features.smc.*` functions are pure, window-based `Candle` scanners
        (deliberately isolated from pandas/config, per `research.weekly_sweep`'s reimplement-
        rather-than-couple precedent — see `features/smc/_geometry.py`'s LAYERING note). This
        method runs ONE Python loop building a trailing `Candle` window (bounded by
        `smc_max_window`, oldest candles dropped) plus a parallel D1 `ParentCandleBuilder` for
        PDH/PDL, calling the already-unit-tested `features.smc` functions at each closed bar.
        Known cost: O(n * smc_max_window * swing_window) — a one-time feature-build cost, not
        a per-backtest cost (pipeline output is typically cached). A vectorized reimplementation
        is a legitimate future optimization but was deliberately NOT attempted here: reusing the
        already-adversarially-tested pure functions verbatim is safer than a second, unverified
        vectorized reimplementation of the same OB/FVG/breaker/mitigation geometry.

        `change_of_character` is not computed here from schema v11.0: it is FM-309, classified
        from the structure break event in `compute_structure_liquidity`
        (`features.structure_events`). `mitigation_block_*` is the failure-swing order block
        (FM-312 / FM-313) from the same version.

        No lookahead: the Candle window and D1 builder are built incrementally in chronological
        row order, so row i only ever sees candles/D1-closes from rows < i (`ParentCandleBuilder`
        additionally never exposes an in-progress D1 period — see its own no-lookahead tests).
        """
        from config_layer.crt_engine_v2 import Candle
        from features.parent_candle import ParentCandleBuilder
        from features.smc.breaker import breaker_distance, breaker_present
        from features.smc.fvg import fvg_distance, fvg_present
        from features.smc.levels import eqh_eql_distance, eqh_eql_present, pdh_pdl_distance
        from features.smc.mitigation import mitigation_block_distance, mitigation_block_present
        from features.smc.order_block import (
            _find_break_events, order_block_distance, order_block_present,
        )
        from features.smc.rejection import (
            rejection_bear_distance, rejection_bear_present,
            rejection_bull_distance, rejection_bull_present,
        )

        df = self.df
        n = len(df)
        k = resolve_swing_window(self._fp_cfg)
        max_window = int(self._fp_cfg["smc_max_window"])

        opens = df["open"].to_numpy()
        highs = df["high"].to_numpy()
        lows = df["low"].to_numpy()
        closes = df["close"].to_numpy()
        # atr column is close-relative (normalization_basis governs this elsewhere); the SMC
        # primitives need ABSOLUTE (price-unit) ATR, same F-072/FM-074 atr_absolute pattern
        # `compute_liquidity_distance` already uses just above.
        atr_abs = (df["atr_relative"] * df["close"]).to_numpy()
        timestamps = df["timestamp"].to_numpy()

        ob_d = np.zeros(n, dtype=np.float32)
        fvg_d = np.zeros(n, dtype=np.float32)
        brk_d = np.zeros(n, dtype=np.float32)
        mit_d = np.zeros(n, dtype=np.float32)
        pdh_d = np.zeros(n, dtype=np.float32)
        pdl_d = np.zeros(n, dtype=np.float32)
        eqh_d = np.zeros(n, dtype=np.float32)
        eql_d = np.zeros(n, dtype=np.float32)
        # Schema v7.0 (CH-feature-semantic-fixes-v7): the *_distance slots emit 0.0 both at a zone
        # edge and when NO zone exists; these flags say which (1 = an active zone/cluster exists).
        # Decided by the SAME finder the distance measures to, so present==0 => distance==0.
        ob_p = np.zeros(n, dtype=np.float32)
        fvg_p = np.zeros(n, dtype=np.float32)
        brk_p = np.zeros(n, dtype=np.float32)
        mit_p = np.zeros(n, dtype=np.float32)
        eqh_p = np.zeros(n, dtype=np.float32)
        eql_p = np.zeros(n, dtype=np.float32)
        # Schema v9.0 rejection block (FM-124..127). Zeros, not NaN: finalize() drops a
        # canonical column that is NaN, and a missing block is a real zero.
        rej_bull_p = np.zeros(n, dtype=np.float32)
        rej_bear_p = np.zeros(n, dtype=np.float32)
        rej_bull_d = np.zeros(n, dtype=np.float32)
        rej_bear_d = np.zeros(n, dtype=np.float32)
        # FM-142 active_zone_bounds (2026-10-21, strategy context): side/high/low of every zone the
        # finders above report, non-vector. NaN price when no zone (finalize() only drops canonical
        # NaN columns); side 0 = none.
        from features.strategy_context import ZONE_COLUMNS, active_zone_bounds
        zone_cols = {c: np.full(n, np.nan, dtype=np.float64) for c in ZONE_COLUMNS}
        from features.structural_target_context import ExactTargetPublisher, TARGET_CONTEXT_SCHEMA
        targets = ExactTargetPublisher(str(df.attrs.get("instrument") or ""), self.timeframe)
        target_cols = {
            name: np.full(n, np.nan, dtype=float) if kind == "price"
            else np.full(n, None, dtype=object)
            for name, kind in TARGET_CONTEXT_SCHEMA.items()
        }

        from features.formula_registry import compute_derived, load_ontology
        distance_ontology = load_ontology()
        _raw_kinds = ("order_block", "fvg", "breaker", "mitigation_block", "pdh", "pdl",
                      "eqh", "eql", "rejection_bull", "rejection_bear")
        raw_distances = {name: np.full(n, np.nan, dtype=np.float64) for name in _raw_kinds}
        window: list = []
        d1_builder = ParentCandleBuilder("D1", keep=2, calendar=self.calendar)

        for i in range(n):
            ts = pd.Timestamp(timestamps[i]).to_pydatetime()
            c = Candle(
                timestamp=ts, open=float(opens[i]), high=float(highs[i]), low=float(lows[i]),
                close=float(closes[i]), volume=0.0, index=i,
            )
            window.append(c)
            if len(window) > max_window:
                window = window[-max_window:]
            d1_builder.push(c)

            atr_i = float(atr_abs[i]) if not np.isnan(atr_abs[i]) else 0.0

            # One break-event scan per bar shared by OB / breaker / mitigation (pure, so passing it
            # back is identical to recomputing it -- pinned by tests/test_smc_break_event_memo.py).
            ev = _find_break_events(window, k)
            ob_d[i] = order_block_distance(window, k, atr_i, ev)
            fvg_d[i] = fvg_distance(window, atr_i)
            brk_d[i] = breaker_distance(window, k, atr_i, ev)
            mit_d[i] = mitigation_block_distance(window, k, atr_i, ev)
            ob_p[i] = order_block_present(window, k, ev)
            fvg_p[i] = fvg_present(window)
            brk_p[i] = breaker_present(window, k, ev)
            mit_p[i] = mitigation_block_present(window, k, ev)
            pdh, pdl = pdh_pdl_distance(float(closes[i]), d1_builder.parent_history, atr_i)
            pdh_d[i] = pdh
            pdl_d[i] = pdl
            eqh, eql = eqh_eql_distance(window, k, atr_i)
            eqh_d[i] = eqh
            eql_d[i] = eql
            eqh_p[i], eql_p[i] = eqh_eql_present(window, k, atr_i)
            rej_bull_p[i] = rejection_bull_present(window, k)
            rej_bear_p[i] = rejection_bear_present(window, k)
            rej_bull_d[i] = rejection_bull_distance(window, k, atr_i)
            rej_bear_d[i] = rejection_bear_distance(window, k, atr_i)
            zone_values = active_zone_bounds(window, k, ev)
            for raw_kind in _raw_kinds:
                raw_distances[raw_kind][i] = compute_derived(
                    raw_kind + "_distance_direct_atr", ontology=distance_ontology, window=window, k=k, atr=atr_i,
                    close=c.close, d1_parent_history=d1_builder.parent_history, break_events=ev)
            for _zc, _zv in zone_values.items():
                zone_cols[_zc][i] = _zv
            for name, value in targets.publish(window, k, atr_i, d1_builder.parent_history,
                                               zone_values).items():
                target_cols[name][i] = value

        # One defragmenting copy (values unchanged): by here the frame has had >100 single-column
        # inserts, and pandas warns on every further one (the 15 SMC columns below).
        df = df.copy()
        df["order_block_distance"] = ob_d
        df["fvg_distance"] = fvg_d
        df["breaker_distance"] = brk_d
        df["mitigation_block_distance"] = mit_d
        df["pdh_distance"] = pdh_d
        df["pdl_distance"] = pdl_d
        df["eqh_distance"] = eqh_d
        df["eql_distance"] = eql_d
        df["order_block_present"] = ob_p
        df["fvg_present"] = fvg_p
        df["breaker_present"] = brk_p
        df["mitigation_block_present"] = mit_p
        df["eqh_present"] = eqh_p
        df["eql_present"] = eql_p
        df["rejection_bull_present"] = rej_bull_p
        df["rejection_bear_present"] = rej_bear_p
        df["rejection_bull_distance"] = rej_bull_d
        df["rejection_bear_distance"] = rej_bear_d
        for _zc, _arr in zone_cols.items():
            df[_zc] = _arr
        for name, values in target_cols.items():
            df[name] = values
        for name, values in raw_distances.items():
            df[name + "_distance_direct_atr"] = values
            df[name + "_distance_direct_atr_valid"] = np.isfinite(values)

        # change_of_character (slot 47) is FM-309 from schema v11.0 and is written by
        # compute_structure_liquidity together with break_of_structure (one event, classified
        # once). The earlier reading (FM-083: close beyond the swing against trend_bias,
        # `features.smc.choch`) is retired from the vector.

        self.df = df

    # ------------------------------------------------------------------
    # FINAL CLEANUP
    # ------------------------------------------------------------------
    def finalize(self) -> pd.DataFrame:
        """Exclude the derived warmup prefix; refuse unavailable later inputs.

        History remains available to every producer until this boundary. Never
        compress the decision timeline by silently dropping an interior bar.
        Noncanonical reference/diagnostic columns may remain unavailable.
        """
        n_before = len(self.df)
        missing = [name for name in CANONICAL_FEATURES if name not in self.df.columns]
        if missing:
            raise ValueError(f"finalize: missing canonical feature columns: {missing}")
        warmup = min(required_warmup_rows(self._fp_cfg), n_before)
        if self._warmup_through_first_sweep:
            valid = self.df["candles_since_sweep_valid"].to_numpy(dtype=bool)
            if not valid.any():
                raise NoSweepInFrameError(
                    f"finalize: warmup_through_first_sweep but the frame ({n_before} rows) has no sweep; "
                    "candles_since_sweep has no value anywhere (F-131: its pre-sweep value is not defined)")
            warmup = max(warmup, int(np.argmax(valid)))
        df = self.df.iloc[warmup:].copy()
        values = df[list(CANONICAL_FEATURES)].to_numpy(dtype=float)
        invalid = ~np.isfinite(values)
        if invalid.any():
            affected = np.flatnonzero(invalid.any(axis=1))
            counts = {name: int(invalid[:, i].sum()) for i, name in enumerate(CANONICAL_FEATURES)
                      if invalid[:, i].any()}
            positions = (affected[:10] + warmup).tolist()
            raise ValueError(
                f"finalize: unavailable canonical values after warmup ({warmup} rows); "
                f"source row positions={positions}, columns={counts}. "
                "No rows were silently removed or filled. Review source validity and reference availability."
            )
        df = df.reset_index(drop=True)
        n_after    = len(df)
        drop_count = n_before - n_after
        drop_pct   = 100.0 * drop_count / max(n_before, 1)

        # Structured telemetry — trendable; catches gradual degradation across runs.
        _fp_log = logging.getLogger("FeaturePipeline")
        _fp_log.info(
            "finalize | rows_before=%d rows_after=%d drop=%d drop_pct=%.2f%%",
            n_before, n_after, drop_count, drop_pct,
            extra={
                "event":       "FEATURE_FINALIZE",
                "rows_before": n_before,
                "rows_after":  n_after,
                "drop_count":  drop_count,
                "drop_pct":    round(drop_pct, 2),
            },
        )

        # Survivorship guard (absolute budget, not survival ratio).
        # Ratio permits ~5k silent loss on 100k datasets; absolute budget does not.
        # CORRECTED 2026-07-18: the old rationale here ("ma_200(200) + z-score(50) +
        # swing edges(4) = ~300") was never load-bearing — ma_200 is NOT a canonical
        # column, so its 199-row NaN tail never reached this dropna. MEASURED canonical
        # warmup is 78 rows (rolling(50) z-score stacked on ma_slope_raw/macd_hist_raw),
        # constant across dataset sizes (verified at 3,949 / 47,275 / 50,169 rows).
        # 300 is therefore a deliberately generous ceiling, NOT a derived sum.
        # T-16 (2026-07-23): that measured 78 now has a DERIVED source —
        # `required_warmup_rows()` above computes it from ma_periods[0]/trend_strength_window/
        # zscore_window. This budget still does not track it (it is a generous ceiling by
        # design); the consumer that MUST track it is BacktestRunner's warmup assert.
        # Beyond that, any large drop indicates an unintended NaN in CANONICAL_FEATURES.
        _warmup_budget = int(self._fp_cfg["drop_budget_rows"])
        _allowed_drop  = max(_warmup_budget, int(n_before * float(self._fp_cfg["drop_budget_fraction"])))  # fraction OR warmup rows, whichever larger
        if drop_count > _allowed_drop:
            _fp_log.error(
                "finalize(): drop count %d exceeds allowed budget %d (%.1f%% of input). "
                "Likely unintended NaN in CANONICAL_FEATURES. Check recent feature additions.",
                drop_count, _allowed_drop, drop_pct,
            )

        self.df = df
        return df

    def log_critical_feature_health(self) -> None:
        """Log zero-rate, NaN-rate, and range stats for critical canonical features."""
        df = self.df
        critical = [
            "retest_depth",
            "disp_strength",
            "trend_bias",
            "momentum_score",
            "ema_spread",
            "atr_relative",
            "liquidity_distance",       # v3.0
            "volume_spike",             # v3.0
        ]
        for col in critical:
            if col not in df.columns:
                logger.warning("Feature health check skipped missing column: %s", col)
                continue

            s = pd.to_numeric(df[col], errors="coerce")
            nan_rate = float(s.isna().mean())
            zero_rate = float(s.abs().lt(1e-12).mean())
            logger.info(
                "FeatureHealth %s | zero_rate=%.2f%% nan_rate=%.2f%% min=%.6g max=%.6g mean=%.6g",
                col,
                zero_rate * 100.0,
                nan_rate * 100.0,
                float(s.min(skipna=True)),
                float(s.max(skipna=True)),
                float(s.mean(skipna=True)),
            )

    # ------------------------------------------------------------------
    # BATCH FEATURE VECTOR (DataFrame → numpy array)
    # ------------------------------------------------------------------
    def build_feature_vector(self) -> np.ndarray:
        """
        Build the (N, len(CANONICAL_FEATURES)) feature matrix from the enriched DataFrame
        (48 under schema v6.0; dim fixed at v5.0, F-076; the docstring no longer hardcodes the
        dim -- see the SCHEMA_VERSION migration history in features/feature_schema.py).

        Uses CANONICAL_FEATURES from features.feature_schema — NOT a local list.
        """
        df = self.df

        # Assertion 1: all canonical columns present
        missing = [c for c in CANONICAL_FEATURES if c not in df.columns]
        if missing:
            raise ValueError(
                f"FeaturePipeline.build_feature_vector: missing columns: {missing}"
            )

        vectors = df[list(CANONICAL_FEATURES)].astype(np.float32).values

        # Assertion 2: correct shape
        expected_width = len(CANONICAL_FEATURES)
        if vectors.shape[1] != expected_width:
            raise ValueError(
                f"FeaturePipeline: vector width mismatch — "
                f"expected {expected_width}, got {vectors.shape[1]}"
            )

        # Casting to float32 can overflow otherwise finite float64 values.
        invalid_count = int((~np.isfinite(vectors)).sum())
        if invalid_count > 0:
            raise ValueError(
                f"FeaturePipeline: feature vector contains {invalid_count} nonfinite value(s). "
                "Check warmup period or input data quality."
            )

        return vectors

    # ------------------------------------------------------------------
    # FULL PIPELINE (CANONICAL)
    # ------------------------------------------------------------------
    def run(self) -> tuple:
        """
        Execute the full pipeline in canonical feature order.

        Returns
        -------
        df : pd.DataFrame
            Enriched, NaN-free DataFrame with all len(CANONICAL_FEATURES) canonical features
            (79 under schema v9.0).
        vectors : np.ndarray, shape (N, len(CANONICAL_FEATURES)), dtype float32
            Feature matrix in canonical CANONICAL_FEATURES order.
        """
        # Base computations (OHLCV + indicators)
        self.compute_price_features()
        self.compute_volume_features()
        self.compute_indicators()
        self.compute_trend_features()
        self.compute_volatility_regime()
        self.compute_context()
        self.compute_structure_liquidity()
        self.compute_normalization()

        # Canonical feature computation (MUST run after base)
        self.compute_canonical_price_features()
        self.compute_canonical_volatility_features()
        self.compute_canonical_ema_features()
        self.compute_canonical_trend_features()
        self.compute_canonical_structure_features()
        self.compute_canonical_temporal_features()
        self.compute_liquidity_distance()     # v3.0: index 35 + 36 (after structure)
        self.promote_volume_spike()           # v3.0: index 37 (adaptive percentile)
        self.compute_canonical_session()
        self.compute_smc_features()           # v5.0: indices 39-47 (9 SMC primitives)
        self.compute_candle_patterns()        # v8.0 slots 54-70; v9.0 morning_star at 71

        # Finalize and build vectors
        df = self.finalize()
        self.log_critical_feature_health()
        vectors = self.build_feature_vector()

        # ── FeatureMonitor: update rolling window, log drift summary ─────────
        # Monitor tracks the 3 primary CRT features (retest_depth, body_ratio,
        # disp_strength) that are most predictive of distribution shift.
        _drift_cols = {"retest_depth", "body_ratio", "disp_strength"}
        _available  = _drift_cols.intersection(df.columns)
        if _available == _drift_cols:
            n_drift = 0
            for _, row in df[list(_drift_cols)].iterrows():
                feat = row.to_dict()
                self.monitor.update(feat)
                if self.monitor.detect_drift(feat, threshold=self.monitor.soft_threshold):
                    n_drift += 1
            if n_drift > 0:
                logger.warning(
                    "FeatureMonitor: %d/%d rows flagged as drift in this batch "
                    "(Z > %s on retest_depth/body_ratio/disp_strength).",
                    n_drift, len(df), self.monitor.soft_threshold,
                )
            else:
                logger.info(
                    "FeatureMonitor: batch clean — 0/%d rows flagged for drift.", len(df)
                )
            logger.debug("FeatureMonitor stats: %s", self.monitor.summary())
        else:
            logger.warning(
                "FeatureMonitor: skipped — missing columns %s.",
                _drift_cols - _available,
            )

        return df, vectors


def _modal_min_share() -> float:
    from config_layer.strict_config import tunables
    return float(tunables("backtest_telemetry", ("gap_reset_modal_min_share",), consumer="feature_pipeline")["gap_reset_modal_min_share"])

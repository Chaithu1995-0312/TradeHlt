"""
causal_structure.py — FC1-A delayed-confirmed structure publication helpers.

Batch authority: ``FeaturePipeline.compute_structure_liquidity`` (production
columns bind to causal-confirmed swings). Online form used by ``FeatureStore``
so live publishes the same semantics: bar ``t`` uses only information through
``t`` (pivot confirmation latency ``k=SWING_WINDOW``).

No body/range/wick geometry. Liquidity distance/pressure route through resolve_fm
(Phase-3c: FM-025 / FM-026 → derived_math identities).
"""
from __future__ import annotations

from typing import Dict, List, Sequence

import numpy as np

from features.fm_resolve import bind_phase3c_causal_structure_callables

# Phase-3c: FM-025 / FM-026 bound once at import (identity == derived_math callables).
_FM_CAUSAL: dict = bind_phase3c_causal_structure_callables()

# PHASE B (2026-07-19): the module-level `from features.feature_pipeline import SWING_WINDOW` was
# REMOVED. That name is now config-derived (PEP 562), so importing it here would force a config
# load at *this module's* import time. `k=None` instead means "resolve from config at call time"
# — same resulting value, no import-time coupling, and an explicit k still wins.
#
# T-7 (2026-07-19): `double_sweep_window` follows the identical `None`-means-config contract. It
# previously defaulted to a literal 5, so the live FeatureStore (which passes no window) silently
# ignored `feature_pipeline.double_sweep_window` while the batch pipeline honored it — a latent
# batch/live split-brain that only surfaced once the config value moved off 5.


def _resolve_k(k: int | None) -> int:
    """Swing half-window: explicit arg wins, else the single config source of truth."""
    if k is not None:
        return int(k)
    from features.feature_pipeline import resolve_swing_window
    return resolve_swing_window()


def _resolve_double_sweep_window(w: int | None) -> int:
    """Double-sweep lookback: explicit arg wins, else the single config source of truth.

    Lives here (not at each call site) so batch and live cannot resolve it differently. Uses the
    same deferred function-local import as `_resolve_k` to avoid a module-level
    ``features -> config_layer`` edge.
    """
    if w is not None:
        return int(w)
    from features.feature_pipeline import resolve_double_sweep_window
    return resolve_double_sweep_window()


def liquidity_from_levels(close: float, atr: float, upper: float, lower: float,
                          *, decay_coeff: float) -> tuple[float, float]:
    """FM-025 liquidity_distance and FM-026 liquidity_proximity_score for one bar, from the nearest
    ACTIVE level on each side as known when the bar opened (NaN side = no level). The one
    per-bar form: the batch series below and the live FeatureStore (carried level book, F-131)
    both call it, so they cannot compute the distance differently."""
    levels = [float(v) for v in (upper, lower) if v == v]
    d = float(_FM_CAUSAL["FM-025"](float(close), float(atr), *levels))
    return d, float(_FM_CAUSAL["FM-026"](d, decay_coeff=decay_coeff))


def liquidity_features_from_levels(close: float, atr: float, upper: float, lower: float,
                                   *, decay_coeff: float) -> Dict[str, float]:
    """The two canonical keys for one bar (live FeatureStore, F-131), via `liquidity_from_levels`."""
    d, p = liquidity_from_levels(close, atr, upper, lower, decay_coeff=decay_coeff)
    return {"liquidity_distance": d, "liquidity_proximity_score": p}


def _centered_flags(high: np.ndarray, low: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Centered pivot flags (may use future relative to each index — batch definition)."""
    n = len(high)
    w = 2 * k + 1
    sh = np.zeros(n, dtype=np.int8)
    sl = np.zeros(n, dtype=np.int8)
    for j in range(k, n - k):
        window_h = high[j - k : j + k + 1]
        window_l = low[j - k : j + k + 1]
        if len(window_h) < w:
            continue
        # 2026-10-21 (user: bug fix, MKT-L01): strict extreme -- a tie is not a pivot.
        others_h = np.delete(window_h, k)
        others_l = np.delete(window_l, k)
        if high[j] > (others_h.max() if others_h.size else -np.inf):
            sh[j] = 1
        if low[j] < (others_l.min() if others_l.size else np.inf):
            sl[j] = 1
    return sh, sl


def causal_structure_series(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    atr: np.ndarray,
    *,
    k: int | None = None,
    double_sweep_window: int | None = None,
    sweep_semantics: str | None = None,
) -> Dict[str, np.ndarray]:
    """
    Full-series causal structure matching FeaturePipeline production binding.

    Used for parity tests and online FeatureStore (call with history, take last row).

    `k=None` / `double_sweep_window=None` / `sweep_semantics=None` resolve from config (single
    source of truth); pass an explicit value to override. `sweep_semantics="e01_lifecycle"`
    selects FM-090/091/092 (the lifecycle over THESE bars only: a caller holding a truncated
    window must carry the lifecycle itself, as FeatureStore does).
    """
    k = _resolve_k(k)
    double_sweep_window = _resolve_double_sweep_window(double_sweep_window)
    if sweep_semantics is None:
        from features.feature_pipeline import resolve_sweep_semantics
        sweep_semantics = resolve_sweep_semantics()
    high = np.asarray(high, dtype=float)
    low = np.asarray(low, dtype=float)
    close = np.asarray(close, dtype=float)
    atr = np.asarray(atr, dtype=float)
    n = len(high)
    if not (len(low) == len(close) == len(atr) == n):
        raise ValueError("causal_structure_series: length mismatch")

    sh_c, sl_c = _centered_flags(high, low, k)

    # causal flags = centered shifted by k
    sh = np.zeros(n, dtype=np.int8)
    sl = np.zeros(n, dtype=np.int8)
    if n > k:
        sh[k:] = sh_c[: n - k]
        sl[k:] = sl_c[: n - k]

    # last prices: ffill high/low at centered pivots, then shift k
    last_h_c = np.full(n, np.nan)
    last_l_c = np.full(n, np.nan)
    cur_h = np.nan
    cur_l = np.nan
    for j in range(n):
        if sh_c[j]:
            cur_h = high[j]
        if sl_c[j]:
            cur_l = low[j]
        last_h_c[j] = cur_h
        last_l_c[j] = cur_l

    last_h = np.full(n, np.nan)
    last_l = np.full(n, np.nan)
    if n > k:
        last_h[k:] = last_h_c[: n - k]
        last_l[k:] = last_l_c[: n - k]

    ref_h = np.roll(last_h, 1)
    ref_l = np.roll(last_l, 1)
    ref_h[0] = np.nan
    ref_l[0] = np.nan

    # Schema v11.0: FM-057 close-beyond-swing location state (NaN refs compare False). It is
    # the input of the structure break event; the vector slots are classified from the event.
    beyond = np.zeros(n, dtype=np.int8)
    for i in range(n):
        if not np.isnan(ref_h[i]) and close[i] > ref_h[i]:
            beyond[i] = 1
        elif not np.isnan(ref_l[i]) and close[i] < ref_l[i]:
            beyond[i] = -1
    # FM-055 / FM-056 one-bar pierce readings (non-vector from schema v11.0).
    pierce_high = np.where(~np.isnan(ref_h) & (high > ref_h), 1, 0).astype(np.int8)
    pierce_low = np.where(~np.isnan(ref_l) & (low < ref_l), 1, 0).astype(np.int8)
    # FM-306..309 through the one shared implementation (features.structure_events).
    from features.structure_events import classify_structure_events, structure_break_events
    _ev, _ev_level = structure_break_events(beyond, ref_h, ref_l)
    _bias, bos, choch = classify_structure_events(_ev)

    sweep = np.zeros(n, dtype=np.int8)
    for i in range(n):
        if not np.isnan(ref_h[i]) and high[i] > ref_h[i] and close[i] <= ref_h[i]:
            sweep[i] = 1
        elif not np.isnan(ref_l[i]) and low[i] < ref_l[i] and close[i] >= ref_l[i]:
            sweep[i] = -1

    if sweep_semantics == "e01_lifecycle":
        # FM-090: MKT-E01 on every ACTIVE swing level (features.level_lifecycle), UPPER-first slot.
        from features.level_lifecycle import swing_level_sweeps
        up_ev, down_ev = swing_level_sweeps(high, low, close, sh, sl, k=k)
        sweep = np.where(up_ev == 1, 1, np.where(down_ev == 1, -1, 0)).astype(np.int8)
    elif sweep_semantics == "latest_unconsumed":
        up_ev, down_ev = (sweep > 0).astype(np.int8), (sweep < 0).astype(np.int8)
    else:
        raise ValueError(f"causal_structure_series: sweep_semantics {sweep_semantics!r}")

    sweep_detected = (sweep != 0).astype(np.int8)

    # FM-060 reads the signed slot (identical to up_ev/down_ev in legacy mode); FM-092 reads the
    # per-side events, so a two-sided bar counts.
    double_sweep = np.zeros(n, dtype=np.int8)
    for i in range(n):
        lo = max(0, i - double_sweep_window + 1)
        if up_ev[lo : i + 1].any() and down_ev[lo : i + 1].any():
            double_sweep[i] = 1

    # 2026-10-21 (user: bug fix, MKT-E01/MKT-L01): FM-025/026 measure to the nearest still-ACTIVE
    # swing level on each side as of the previous bar (same book as FeaturePipeline and FM-140/141);
    # a swept or broken level, and the BOS level, are no longer liquidity.
    from features.level_lifecycle import nearest_active_levels
    from features.feature_pipeline import resolve_liquidity_decay_coeff
    decay_coeff = resolve_liquidity_decay_coeff()
    _act_up, _act_dn = nearest_active_levels(high, low, close, sh, sl, k=k)
    act_ref_h = np.concatenate(([np.nan], _act_up[:-1])) if n else _act_up
    act_ref_l = np.concatenate(([np.nan], _act_dn[:-1])) if n else _act_dn

    liq_dist = np.full(n, np.nan, dtype=np.float64)
    liq_press = np.full(n, np.nan, dtype=np.float64)
    for i in range(n):
        liq_dist[i], liq_press[i] = liquidity_from_levels(
            close[i], atr[i], act_ref_h[i], act_ref_l[i], decay_coeff=decay_coeff)

    # FM-121..123 on the raw NaN last-price arrays, before the 0-fill of the underscore internals.
    # FM-304 / FM-305 (schema v11.0) are the same rule family on the other pair.
    from features.structure_sequence import swing_sequence_extreme_states, swing_sequence_states
    seq_hl, seq_lh, seq_side = swing_sequence_states(sh, sl, last_h, last_l)
    higher_high, lower_low = swing_sequence_extreme_states(sh, sl, last_h, last_l)

    return {
        "swing_high": sh.astype(np.float64),
        "swing_low": sl.astype(np.float64),
        "higher_high": higher_high.astype(np.float64),
        "lower_low": lower_low.astype(np.float64),
        "higher_low": seq_hl.astype(np.float64),
        "lower_high": seq_lh.astype(np.float64),
        "sideways": seq_side.astype(np.float64),
        "break_of_structure": bos.astype(np.float64),
        "change_of_character": choch.astype(np.float64),
        "liquidity_sweep": sweep.astype(np.float64),
        "sweep_detected": sweep_detected.astype(np.float64),
        "double_sweep": double_sweep.astype(np.float64),
        "liquidity_distance": liq_dist,
        "liquidity_proximity_score": liq_press,
        # Internal refs (not CANONICAL_FEATURES — FeatureStore must not inject these)
        "_last_swing_high_price": last_h.copy(),
        "_last_swing_low_price": last_l.copy(),
        # FM-057 location state (non-vector from schema v11.0) and FM-306/307, for the
        # meaning plane (MKT-C01 structural_position / MKT-E02 structure_break).
        "_close_beyond_swing": beyond.astype(np.float64),
        "_high_beyond_swing_high": pierce_high.astype(np.float64),
        "_low_beyond_swing_low": pierce_low.astype(np.float64),
        "_structure_break_event": _ev.astype(np.float64),
        "_structure_bias": _bias.astype(np.float64),
        "_sweep_upper": up_ev.astype(np.float64),
        "_sweep_lower": down_ev.astype(np.float64),
    }


def causal_structure_at_bar(
    highs: Sequence[float],
    lows: Sequence[float],
    closes: Sequence[float],
    atrs: Sequence[float],
    *,
    k: int | None = None,
    liquidity_sweep_history: Sequence[int] | None = None,
    double_sweep_window: int | None = None,
    sweep_semantics: str | None = None,
) -> Dict[str, float]:
    """Structure features for the last bar of the provided history.

    `k=None` / `double_sweep_window=None` / `sweep_semantics=None` resolve from config; pass an
    explicit value to override. In "e01_lifecycle" mode the sweep keys are computed over THIS
    window only; FeatureStore overwrites them from its own carried LevelBook.
    """
    # Resolve once so the series computation and the history-window slice below cannot disagree.
    double_sweep_window = _resolve_double_sweep_window(double_sweep_window)
    if sweep_semantics is None:
        from features.feature_pipeline import resolve_sweep_semantics
        sweep_semantics = resolve_sweep_semantics()
    series = causal_structure_series(
        np.asarray(highs, dtype=float),
        np.asarray(lows, dtype=float),
        np.asarray(closes, dtype=float),
        np.asarray(atrs, dtype=float),
        k=k,
        double_sweep_window=double_sweep_window,
        sweep_semantics=sweep_semantics,
    )
    # Prefer store's double_sweep history window if provided (matches FeatureStore maxlen).
    # Legacy FM-060 only: the signed history cannot carry FM-092's per-side events.
    if liquidity_sweep_history is not None and sweep_semantics == "latest_unconsumed":
        hist = list(liquidity_sweep_history) + [int(series["liquidity_sweep"][-1])]
        hist = hist[-double_sweep_window:]
        has_pos = any(v > 0 for v in hist)
        has_neg = any(v < 0 for v in hist)
        series["double_sweep"][-1] = 1.0 if (has_pos and has_neg) else 0.0

    return {name: float(arr[-1]) for name, arr in series.items()}

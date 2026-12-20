"""Whole-pipeline no-lookahead guard: every CANONICAL_FEATURES value at bar t must be the same
whether the frame ends at t or continues past it.

The per-feature tests (FC1-A swings, FC1-D volatility_regime) each pin one identity; this pins the
whole production vector, so a later feature that reads a centred window, a full-frame rank or a
negative shift fails here even if nobody wrote a dedicated test for it.
"""
from __future__ import annotations

import logging
import warnings

import numpy as np
import pandas as pd
import pytest

from features.feature_pipeline import FeaturePipeline
from features.feature_schema import CANONICAL_FEATURES
from features.market_calendar import UTC_CALENDAR

_N_BARS = 460          # matches one XAUUSD M15 trading week
_CUTS = range(_N_BARS - 24, _N_BARS, 6)


def _synthetic(n: int = _N_BARS, seed: int = 7) -> pd.DataFrame:
    # Trending random walk with wide wicks so swings, sweeps and BOS events actually fire.
    rng = np.random.default_rng(seed)
    close = 2000 + np.cumsum(rng.normal(0.05, 1.5, n))
    open_ = close + rng.normal(0, 0.4, n)
    top = np.maximum(open_, close)
    bot = np.minimum(open_, close)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-10-12 01:00", periods=n, freq="15min"),
            "open": open_,
            "high": top + rng.uniform(0.1, 2.5, n),
            "low": bot - rng.uniform(0.1, 2.5, n),
            "close": close,
            "volume": rng.uniform(500, 5000, n),
        }
    )


def _run(raw: pd.DataFrame) -> pd.DataFrame:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        df, _ = FeaturePipeline(raw.copy(), calendar=UTC_CALENDAR).run()
    return df.set_index("timestamp")


@pytest.fixture(scope="module")
def frames():
    logging.disable(logging.WARNING)
    try:
        raw = _synthetic()
        full = _run(raw)
        prefixes = {cut: _run(raw.iloc[:cut]) for cut in _CUTS}
    finally:
        logging.disable(logging.NOTSET)
    return raw, full, prefixes


def test_last_bar_of_every_prefix_matches_full_frame(frames):
    raw, full, prefixes = frames
    leaks = {}
    for cut, pre in prefixes.items():
        t = raw["timestamp"].iloc[cut - 1]
        assert pre.index[-1] == t, "finalize() dropped the newest bar; the check would be vacuous"
        for f in CANONICAL_FEATURES:
            a, b = pre.at[t, f], full.at[t, f]
            if not np.isclose(a, b, equal_nan=True):
                leaks.setdefault(f, []).append((str(t), float(a), float(b)))
    assert not leaks, f"features change when future bars are appended: {leaks}"


def test_structure_events_actually_fire(frames):
    # Guards against a vacuous pass: the leak-prone families must be non-trivial in the frame.
    _, full, _ = frames
    for col in ("swing_high", "swing_low", "break_of_structure", "liquidity_sweep"):
        assert full[col].ne(0).any(), f"{col} never fires on the synthetic frame"
    assert full["volatility_regime"].nunique() > 1

"""features.scale_free — price-unit FMs re-expressed in absolute-ATR units (FM-315..FM-334).

Owner ruling 2026-11-23 (FM walk-through step 2, "aim for semantic equivalence"): each
converted identity must mean exactly what its source means, only in a unit that does not
depend on the price level. The conversion is chosen by what the source quantity IS:

* ``size_over_atr(size, atr)`` — the source is a price LENGTH (body, range, wick, true range,
  MACD gap, sweep overshoot, quote spread). ``size / atr``: "how many typical candles long".
  Sign and order between bars are kept; ``size_over_atr(s, a) * a == s``.
* ``level_distance_atr(close, level, atr)`` — the source is a price LEVEL (EMA, Bollinger
  band, swing level). A level alone has no scale-free meaning; its meaning to the bar is
  where the close sits against it: ``(close - level) / atr``, positive when the close is
  above the level (no favourable-side flip). ``close - level_distance_atr(c, l, a) * a == l``.
* ``points_over_atr(points, point, atr)`` — the source is a length in terminal POINTS (FM-334,
  the bar record's spread). ``points * point / atr``; the symbol point turns points into price.

``atr`` is FM-074 ``atr_absolute`` of the SAME completed bar (absolute price units, the
denominator FM-252..261 already use). A z-score was rejected: it measures how unusual a
value is against its own history, which is a different quantity.

Unavailable (NaN) when any input is missing or non-finite, or ``atr <= 0``. Valid zero stays
zero (e.g. a sweep overshoot of 0 on a bar with no sweep).
"""

from __future__ import annotations

import math

from features.smc._geometry import raw_signed_atr_distance


def _finite(*values) -> bool:
    return all(v is not None and math.isfinite(float(v)) for v in values)


def size_over_atr(size, atr) -> float:
    """A price length in absolute-ATR multiples: ``size / atr``."""
    if not _finite(size, atr) or float(atr) <= 0:
        return math.nan
    return float(size) / float(atr)


def level_distance_atr(close, level, atr) -> float:
    """Signed distance from the close to a price level in absolute-ATR multiples."""
    if not _finite(close, level, atr):
        return math.nan
    return raw_signed_atr_distance(float(close), float(level), float(atr), favorable_sign=1)


def points_over_atr(points, point, atr) -> float:
    """FM-334: a length in terminal points, converted by the symbol point, in absolute-ATR multiples."""
    if not _finite(points, point, atr) or float(point) <= 0 or float(atr) <= 0:
        return math.nan
    return float(points) * float(point) / float(atr)


# ---------------------------------------------------------------------------------------------
# Whole-column form (owner ruling 2026-11-23, walk-through step 2: "build as described").
# Research-side only: reads an already-computed FeaturePipeline frame, adds nothing to the
# pipeline, the vector or the schema. Every column is the scalar function above applied bar by
# bar (parity-bound by tests/features/test_scale_free_frame.py).
# ---------------------------------------------------------------------------------------------

ATR_COLUMN = "atr_14_raw"          # FM-074 atr_absolute as the pipeline stores it
BAR_SPREAD_COLUMN = "spread"       # FM-288 rates.spread, when the corpus carries it
QUOTE_SPREAD_COLUMN = "spread_price"   # FM-285, a live quote; absent from history

# Source entry name -> pipeline frame column, where they differ or need deriving.
_SOURCE_COLUMN = {"atr_absolute": ATR_COLUMN}
_DERIVED_SOURCES = {"total_wick", "nearest_active_swing_high_level",
                    "nearest_active_swing_low_level"}
_OPTIONAL_SOURCES = {"spread_price": QUOTE_SPREAD_COLUMN, "bar_spread_points": BAR_SPREAD_COLUMN,
                     "price_point": None}


def scale_free_entries(ontology=None) -> dict:
    """The registered scale-free entries, ``{name: spec}``, in FM-id order."""
    from features.registry import load_ontology
    ont = ontology or load_ontology()
    found = {n: e for n, e in ont["derived_metrics"].items() if e.get("scale_free_form_of")}
    return dict(sorted(found.items(), key=lambda kv: kv[1]["id"]))


def _ratio(num, den):
    import numpy as np
    num = np.asarray(num, dtype=float)
    den = np.asarray(den, dtype=float)
    ok = np.isfinite(num) & np.isfinite(den) & (den > 0)
    out = np.full(num.shape, np.nan)
    np.divide(num, den, out=out, where=ok)
    return out


def scale_free_frame(df, *, swing_window: int, point: float | None = None, ontology=None):
    """All registered scale-free inputs (FM-315..) as columns, one row per row of ``df``.

    ``df`` is a FeaturePipeline output frame. ``swing_window`` is ``feature_pipeline.swing_window``
    of the config that produced it (needed for FM-140/141, which the pipeline does not store).
    ``point`` is FM-289 for the instrument; it is required only when ``df`` carries the bar
    spread column. A missing required pipeline column raises; an absent spread column gives an
    all-NaN (unavailable) column, never zeros. The FM-140/141 level book starts at the first row
    of ``df``: levels published before that row are not in it.
    """
    import numpy as np
    import pandas as pd
    from features.level_lifecycle import nearest_active_levels

    entries = scale_free_entries(ontology)
    needed = {"close"}
    for spec in entries.values():
        for src in spec["depends_on"]:
            if src in _OPTIONAL_SOURCES or src in _DERIVED_SOURCES:
                continue
            needed.add(_SOURCE_COLUMN.get(src, src))
    needed |= {"upper_wick", "lower_wick", "high", "low", "swing_high", "swing_low"}
    missing = sorted(c for c in needed if c not in df.columns)
    if missing:
        raise KeyError(f"scale_free_frame: pipeline frame lacks columns {missing}")
    if BAR_SPREAD_COLUMN in df.columns and (point is None or not _finite(point) or float(point) <= 0):
        raise ValueError("scale_free_frame: the frame carries a bar spread column; pass the symbol point (FM-289)")

    col = lambda name: df[name].to_numpy(dtype=float)
    n = len(df)
    up, lo = nearest_active_levels(col("high"), col("low"), col("close"),
                                   df["swing_high"].to_numpy(), df["swing_low"].to_numpy(),
                                   k=int(swing_window))
    source = {
        "total_wick": col("upper_wick") + col("lower_wick"),
        "nearest_active_swing_high_level": up,
        "nearest_active_swing_low_level": lo,
        "spread_price": col(QUOTE_SPREAD_COLUMN) if QUOTE_SPREAD_COLUMN in df.columns else np.full(n, np.nan),
        "bar_spread_points": col(BAR_SPREAD_COLUMN) if BAR_SPREAD_COLUMN in df.columns else np.full(n, np.nan),
        "price_point": np.full(n, float(point) if point is not None else np.nan),
    }
    get = lambda name: source[name] if name in source else col(_SOURCE_COLUMN.get(name, name))

    atr = col(ATR_COLUMN)
    out = {}
    for name, spec in entries.items():
        conv, deps = spec["conversion"], spec["depends_on"]
        if conv == "size_over_atr":
            out[name] = _ratio(get(deps[0]), atr)
        elif conv == "level_distance_atr":
            with np.errstate(invalid="ignore"):
                out[name] = _ratio(get(deps[0]) - get(deps[1]), atr)
        elif conv == "points_over_atr":
            pts, pnt = get(deps[0]), get(deps[1])
            good_point = np.isfinite(pnt) & (pnt > 0)
            out[name] = np.where(good_point, _ratio(pts * pnt, atr), np.nan)
        else:
            raise ValueError(f"scale_free_frame: {name} has unknown conversion {conv!r}")
    return pd.DataFrame(out, index=df.index)

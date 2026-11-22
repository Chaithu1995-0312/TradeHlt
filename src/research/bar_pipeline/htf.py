"""htf.py — higher-timeframe candles + features, keyed by the time each candle was COMPLETE.

Point-in-time rule (the one way an HTF join leaks the future): an HTF candle labelled
08:00 on H4 is not known until its LAST M15 child has closed. Every HTF row therefore
carries `available_at` = last child's open + one execution bar, and the M15 join uses
`available_at <= bar timestamp` — never the label.

Candles come from the ONE merging authority, `research.resample.resample`, on the
corpus's own market calendar (`AdmittedCorpus.calendar`), so H1/H4/D1 are built from the
same bytes as the M15 rows they join to. No native MT5 HTF file is mixed in.

Features: `FeaturePipeline(df, timeframe=rule)` per frame — features describe ONE candle of
that frame (CH-timeframe-ssot-v1); M15 features are never read at an HTF bar. A frame too
short to survive the pipeline's warmup keeps OHLC + `available_at` only, and says so in the
layer's stats instead of emitting partial features.
"""
from __future__ import annotations

from datetime import timedelta

import pandas as pd

from features.calendar_periods import BAR_MINUTES
from research.resample import bucket_floor, resample

# FeaturePipeline output columns carried onto each HTF row. `atr_14_raw` is FM-074
# (price-unit ATR), the stop-buffer unit of the fixed-RR oracle.
HTF_FEATURE_COLUMNS = (
    "atr_14_raw", "atr_relative", "body_size", "body_ratio", "candle_range", "upper_wick_ratio",
    "lower_wick_ratio", "ma_slope_z", "volatility_regime",
)


NO_SWEEP_STATUS = "NO_SWEEP_IN_HISTORY"   # through_first_sweep frame with no sweep at all (owner ruling 2026-11-23)


def _htf_features(frame: pd.DataFrame, rule: str, calendar, cfg: dict | None = None,
                  through_first_sweep: bool = False) -> tuple[pd.DataFrame | None, str]:
    from features.feature_pipeline import FeaturePipeline, NoSweepInFrameError

    try:
        enriched, _ = FeaturePipeline(frame.copy(), calendar=calendar, timeframe=rule, cfg=cfg,
                                   warmup_through_first_sweep=through_first_sweep).run()
    except NoSweepInFrameError as exc:      # a market fact of this frame (no sweep), reported as its own status
        return None, f"{NO_SWEEP_STATUS}: {str(exc).splitlines()[0][:200]}"
    except Exception as exc:  # noqa: BLE001 — reported as a status, never swallowed silently
        return None, f"FEATURES_UNAVAILABLE: {type(exc).__name__}: {str(exc).splitlines()[0][:200]}"
    if enriched.empty:
        return None, "FEATURES_UNAVAILABLE: no rows survive warmup"
    keep = [c for c in HTF_FEATURE_COLUMNS if c in enriched.columns]
    missing = [c for c in HTF_FEATURE_COLUMNS if c not in enriched.columns]
    status = "OK" if not missing else f"OK_MISSING_COLUMNS: {missing}"
    return enriched[["timestamp", *keep]], status


def build_htf_frame(candles: list, rule: str, calendar, *, base_timeframe: str = "M15",
                    cfg: dict | None = None, through_first_sweep: bool = False) -> tuple[pd.DataFrame, dict]:
    """One HTF frame: label, OHLCV, `available_at`, n_children and that frame's features.

    `cfg` is a complete feature_pipeline section for THIS timeframe (None = the active one); the
    timeframe-stack study passes a declared per-timeframe window set for D1 / W1."""
    step = timedelta(minutes=BAR_MINUTES[base_timeframe])
    htf = resample(candles, rule, calendar)
    last_child: dict = {}
    n_children: dict = {}
    for c in candles:
        key = bucket_floor(c.timestamp, rule, calendar)
        label = calendar.to_utc(key) if calendar is not None else key
        last_child[label] = c.timestamp
        n_children[label] = n_children.get(label, 0) + 1
    rows = []
    for h in htf:
        if h.timestamp not in last_child:
            raise RuntimeError(f"htf: {rule} candle {h.timestamp} has no child bucket (label mismatch)")
        rows.append({
            "timestamp": h.timestamp, "open": h.open, "high": h.high, "low": h.low,
            "close": h.close, "volume": h.volume,
            "available_at": last_child[h.timestamp] + step,
            "n_children": n_children[h.timestamp],
        })
    frame = pd.DataFrame(rows)
    stats = {"rule": rule, "candles": len(frame)}
    if frame.empty:
        stats["features"] = "FEATURES_UNAVAILABLE: no candles"
        return frame, stats
    feats, status = _htf_features(frame[["timestamp", "open", "high", "low", "close", "volume"]], rule, calendar, cfg, through_first_sweep)
    stats["features"] = status
    if feats is not None:
        frame = frame.merge(feats, on="timestamp", how="left", validate="one_to_one")
        stats["rows_with_features"] = int(frame["atr_14_raw"].notna().sum()) if "atr_14_raw" in frame else 0
    return frame, stats


def join_htf_to_base(base: pd.DataFrame, htf: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Attach, to each base bar, the most recent HTF candle COMPLETE at or before its open.

    Columns are prefixed `<rule>__` (e.g. `h4__close`). Bars before the first complete HTF
    candle get NaN — absent, not zero.
    """
    if htf.empty:
        return base
    right = htf.add_prefix(f"{rule.lower()}__").sort_values(f"{rule.lower()}__available_at")
    left = base.sort_values("timestamp").reset_index(drop=True)
    return pd.merge_asof(
        left, right, left_on="timestamp", right_on=f"{rule.lower()}__available_at",
        direction="backward", allow_exact_matches=True,
    )


def build_htf_layer(candles: list, calendar, rules=("H1", "H4", "D1")) -> tuple[dict, dict]:
    """{rule: frame} and {rule: stats} for every requested rule."""
    frames, stats = {}, {}
    for rule in rules:
        frames[rule], stats[rule] = build_htf_frame(candles, rule, calendar)
    return frames, stats

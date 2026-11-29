"""timeframe_stack: the five-timeframe bar and feature set of ONE study window (W1 D1 H4 H1 M15).

Owner rulings 2026-11-20 (docs/implementation_plan/w4-timeframe-stack-linked-design-2026-11-20.md):
a study run covers ALL five timeframes, mandatory, no partial runs. A timeframe that cannot be
built, or that has no feature row, raises `StackError` naming it; there is no flag to skip one.

Bars: M15 is the window itself; H1/H4/D1/W1 come from `research.resample` (the one merging
authority) through `bar_pipeline.htf.build_htf_frame`, each row carrying `available_at` (when the
candle was complete). Features: `FeaturePipeline` per timeframe.

Per-timeframe feature windows (owner ruling Q6): M15/H1/H4 use the ACTIVE feature_pipeline section
unchanged. D1 and W1 declare their own window set (`FEATURE_WINDOWS`): the canonical warmup is
DERIVED from those windows (`required_warmup_rows`), and a 3-month window holds about 64 D1 and
about 13 W1 bars, far under the active 78. The declared sets carry their own identity ids and are
recorded in the manifest with the derived warmup, so the M15 slot names are never silently reused
for different windows. LAYER L0 / L1 ONLY: the engine run per timeframe (L2) and entries (L3) are
later slices.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

STACK = ("W1", "D1", "H4", "H1", "M15")                    # coarse -> fine (the owner's order)
# Window overrides on the active feature_pipeline section. {} = the active windows, unchanged.
# Values follow one rule: the derived warmup must leave rows to use in a 3-month window
# (warmup <= ~30% of the bars it supplies). CONFIRMED by the owner 2026-11-23 (as is W1_LEAD_IN_WEEKS).
FEATURE_WINDOWS: dict[str, dict[str, Any]] = {
    "M15": {}, "H1": {}, "H4": {},
    "D1": {"ma_periods": [5, 10, 20], "trend_strength_window": 5, "zscore_window": 10,
           "atr_period": 10, "rsi_period": 10, "volume_ma_window": 10, "volume_spike_min_samples": 5},
    "W1": {"ma_periods": [3, 5, 8], "trend_strength_window": 3, "zscore_window": 4,
           "atr_period": 4, "rsi_period": 4, "volume_ma_window": 4, "volume_spike_min_samples": 2},
}
# Timeframes whose warmup also runs through the first sweep (data-dependent; F-131 keeps the pre-sweep
# value of candles_since_sweep undefined, so these frames start at their first sweep row).
THROUGH_FIRST_SWEEP = frozenset({"D1", "W1"})
# Owner ruling 2026-11-23 (option A): a D1 / W1 frame with NO sweep in its whole history is a market fact
# (e.g. the 2024-25 gold uptrend broke weekly highs by close and never revisited lows). That timeframe is
# kept in the stack as PRESENT with status NO_SWEEP_IN_HISTORY: its bars are recorded, it has no feature
# row, its engine is not run (it could not found a sweep) and it contributes 0 entry units. Any other
# missing feature row still fails the whole run.
from research.bar_pipeline.htf import NO_SWEEP_STATUS  # noqa: E402
M15_MINUTES = 15
# History BEFORE the study window that W1 needs (owner ruling 2026-11-21): a 3-month window holds about 13
# weekly candles and often no sweep, so W1 features cannot clear their warmup inside it. The W1 bars are
# built from this many weeks of earlier M15 history plus the window (point-in-time: nothing after the
# window end). The study period stays the window; this is warmup lead-in only, and is recorded.
# Contract V4 (owner 2026-11-26, "Yes, do the fix"): W1 26 -> 78 weeks, and D1 gets a lead-in of 26 weeks.
# Measured 2026-11-26 on XAUUSD (broker M15 from 2023-05-01): the first W1 sweep of the 2024-05-22 corpus
# is the week of 2025-08-24, so 26 weeks left W1 with no feature row in train windows 1-3; 52 weeks still
# failed window 3; 78 weeks gives W1 features on every weekly bar of all 7 train windows. D1 with no
# lead-in had no sweep in window 4; 26 weeks gives it one. Needs the corpus to reach 78 weeks before the
# first window (data/mt5/XAUUSD_M15_spread_20261126, from 2023-05-01).
LEAD_IN_WEEKS: dict[str, int] = {"W1": 78, "D1": 26}
W1_LEAD_IN_WEEKS = LEAD_IN_WEEKS["W1"]


class StackError(RuntimeError):
    """The five-timeframe stack could not be built; a partial stack is never returned."""


def window_identity(tf: str) -> dict:
    """Name + sha of a timeframe's declared window overrides (empty set = the active windows)."""
    over = FEATURE_WINDOWS[tf]
    blob = json.dumps(over, sort_keys=True)
    return {"timeframe": tf, "id": f"FW-{tf}-" + ("ACTIVE" if not over else "V1"),
            "overrides": over, "sha256": hashlib.sha256(blob.encode()).hexdigest()}


def feature_cfg(tf: str) -> dict:
    """Complete feature_pipeline section for `tf`: the active section with the declared overrides."""
    from config_layer.production_config import get_prod_section
    cfg = dict(get_prod_section("feature_pipeline"))
    cfg.update(FEATURE_WINDOWS[tf])
    return cfg


def _m15_frame(candles: list, calendar) -> tuple[pd.DataFrame, dict]:
    from datetime import timedelta

    from features.feature_pipeline import FeaturePipeline
    from research.bar_pipeline.htf import HTF_FEATURE_COLUMNS

    frame = pd.DataFrame({"timestamp": [c.timestamp for c in candles], "open": [c.open for c in candles],
                          "high": [c.high for c in candles], "low": [c.low for c in candles],
                          "close": [c.close for c in candles], "volume": [c.volume for c in candles]})
    out = frame.copy()
    out["available_at"] = out["timestamp"] + timedelta(minutes=M15_MINUTES)
    out["n_children"] = 1
    enriched, _ = FeaturePipeline(frame.copy(), calendar=calendar, timeframe="M15", cfg=feature_cfg("M15")).run()
    keep = [c for c in HTF_FEATURE_COLUMNS if c in enriched.columns]
    out = out.merge(enriched[["timestamp", *keep]], on="timestamp", how="left", validate="one_to_one")
    return out, {"rule": "M15", "candles": len(out)}


def lead_in_candles(run, data, cfg, weeks: int = W1_LEAD_IN_WEEKS):
    """M15 candles of the lead-in window (see `lead_in_window`); None for a non-corpus source."""
    cut = lead_in_window(run, data, cfg, weeks)
    if cut is None:
        return None
    from runtime.backtest_v2 import CandleLoader
    return list(CandleLoader(cut["path"], data.instrument).stream())


def lead_in_window(run, data, cfg, weeks: int = W1_LEAD_IN_WEEKS, tf: str = "W1"):
    """The M15 window from `weeks` before the window start to the window end, cut by the one window
    authority (`derive_window`) into the run folder `inputs/<tf>_lead_in` (`derive_window`'s result
    dict, `path` set); None for a non-corpus (synthetic) source."""
    from datetime import datetime, timedelta

    if data.identity.get("kind") != "CORPUS":
        return None
    from data_ingestion.corpus_store import load
    from data_ingestion.corpus_window import WindowError, derive_window
    from research.study.sources import StudySourceError

    parent = load(data.identity["path"], data.instrument, data.timeframe, sequence_check=False)
    win = data.identity["window"]
    start = datetime.fromisoformat(win["start"]) - timedelta(weeks=weeks)
    try:
        cut = derive_window(
            parent, data.instrument, start, datetime.fromisoformat(win["end"]),
            warmup_bars=int(cfg.warmup_candles), htf_bars=int(cfg.htf_candles_per_range),
            htf_clock_basis=str(cfg.htf_clock_basis), out_dir=run.dir / "inputs" / f"{tf.lower()}_lead_in",
            selection_rule=f"study {run.spec.study_id} {tf} lead-in: {weeks} weeks before the window start (warmup only)")
    except WindowError as exc:
        raise StudySourceError(f"{tf} lead-in: {exc}") from exc
    first = datetime.fromisoformat(str(cut["first_utc"])) if cut.get("first_utc") else None
    if first is not None and first > start + timedelta(days=7):
        raise StudySourceError(f"{tf} lead-in: the corpus starts {first}, more than a week after the "
                               f"{weeks}-week lead-in start {start}; use a corpus that reaches back that far")
    from pathlib import Path as _P
    for p in (_P(cut["path"]), _P(cut["path"]).with_suffix(".parent.json")):
        run.path(p.resolve().relative_to(run.dir.resolve()).as_posix())
    return cut


def build_stack(candles: list, calendar, *, lead_candles: dict | None = None) -> tuple[dict, dict]:
    """({tf: frame}, {tf: stats}) for every timeframe in STACK. Raises StackError if any is missing
    or carries no feature row. `lead_candles` = {tf: M15 candles, longer history ending at the same last
    bar} feeds that timeframe only (W1 / D1); see LEAD_IN_WEEKS."""
    lead_candles = lead_candles or {}
    from features.feature_pipeline import required_warmup_rows
    from research.bar_pipeline.htf import build_htf_frame

    if not candles:
        raise StackError("timeframe_stack: no candles")
    frames: dict[str, pd.DataFrame] = {}
    stats: dict[str, dict] = {}
    for tf in STACK:
        try:
            if tf == "M15":
                frames[tf], st = _m15_frame(candles, calendar)
            else:
                frames[tf], st = build_htf_frame(lead_candles.get(tf) or candles, tf, calendar,
                                              cfg=feature_cfg(tf),
                                              through_first_sweep=tf in THROUGH_FIRST_SWEEP)
        except StackError:
            raise
        except Exception as exc:                                  # noqa: BLE001 — re-raised with the timeframe named
            raise StackError(f"timeframe_stack: {tf} could not be built: {type(exc).__name__}: {exc}") from exc
        frame = frames[tf]
        if frame.empty:
            raise StackError(f"timeframe_stack: {tf} has no candles in this window")
        with_features = int(frame["atr_14_raw"].notna().sum()) if "atr_14_raw" in frame else 0
        no_sweep = tf in THROUGH_FIRST_SWEEP and str(st.get("features", "")).startswith(NO_SWEEP_STATUS)
        if with_features == 0 and not no_sweep:
            raise StackError(
                f"timeframe_stack: {tf} has {len(frame)} candles but no feature row "
                f"(status {st.get('features', 'n/a')}); declared warmup {required_warmup_rows(feature_cfg(tf))}")
        st.update({"candles": len(frame), "rows_with_features": with_features,
                   "status": NO_SWEEP_STATUS if no_sweep else "OK",
                   "derived_warmup_rows": required_warmup_rows(feature_cfg(tf)),
                   "window_identity": window_identity(tf), "through_first_sweep": tf in THROUGH_FIRST_SWEEP,
                   "lead_in_weeks": LEAD_IN_WEEKS[tf] if lead_candles.get(tf) else 0,
                   "first": str(frame["timestamp"].iloc[0]), "last": str(frame["timestamp"].iloc[-1])})
        stats[tf] = st
    return frames, stats


def write_stack(run_dir: Path, frames: dict, stats: dict) -> list[str]:
    """Write `<TF>/bars_features.csv` per timeframe and `stack_summary.json`; return the relative paths."""
    rels: list[str] = []
    for tf, frame in frames.items():
        rel = f"{tf}/bars_features.csv"
        (run_dir / tf).mkdir(parents=True, exist_ok=True)
        frame.to_csv(run_dir / rel, index=False)
        rels.append(rel)
    (run_dir / "stack_summary.json").write_text(json.dumps(stats, indent=2, default=str), encoding="utf-8")
    rels.append("stack_summary.json")
    return rels

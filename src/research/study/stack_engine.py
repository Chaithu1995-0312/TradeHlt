"""stack_engine: the CRT engine run on each timeframe of the five-timeframe stack (layer L2).

Owner rulings 2026-11-20 / 2026-11-21 (docs/implementation_plan/w4-open-items-design-plan-2026-11-21.md §2.1):
every study run runs the engine on W1, D1, H4, H1 and M15; a timeframe that cannot run fails the whole run
and names itself. Nothing is skipped and there is no flag to skip one.

How one timeframe runs
- Bars: the stack frame of that timeframe is written as `<TF>/bars.csv` in the SOURCE representation of its
  parent window (`from_utc_series` with the parent's reviewed clock) next to a `<TF>/bars.parent.json`
  sidecar bound to the file sha, so the file inherits the parent's reviewed clock (corpus clock contract
  §13) and `CandleLoader` hands the engine exactly the stack's UTC bars. No in-process clock declaration.
  M15 uses the window file itself.
- Config: the ACTIVE version plus this timeframe's declared knob set (`TF_KNOBS`) and, for D1 / W1, the
  declared feature windows (`timeframe_stack.FEATURE_WINDOWS`), applied as run-scoped in-memory overrides
  (`production_config.config_overrides`; no config file is written, no key is added). `backtest.warmup_candles`
  is set to the warmup DERIVED from that timeframe's feature windows, which is what the runner's T-16 check
  compares against. D1 / W1 pass `warmup_through_first_sweep` (as the stack does).
- Output: `<TF>/engine/` (events, trades) and `<TF>/engine/layer_trace/`; serial, one runner at a time.

The knob values below are CONFIRMED by the owner 2026-11-23: the H1 / H4 values are the ladder's
(`research.timeframe_ladder.config_clone`), D1 / W1 extend its rule (gap reset = 2.5 bars). Parent chain:
M15 > H4 (the active version's own parent), H1 > H4 > D1 > W1, W1 its own parent.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from research.study.timeframe_stack import FEATURE_WINDOWS, STACK, StackError, THROUGH_FIRST_SWEEP, feature_cfg

# {tf: overrides on the active version}. M15 = the active version UNCHANGED (2026-11-23 review, issue 3):
# its numbers describe the configuration that trades (active parent_crt.timeframe H4, 16 HTF bars per
# range). The earlier H1 parent / 4 per range override made the stack's M15 a different engine.
PARENT_TF = {"M15": "H4", "H1": "H4", "H4": "D1", "D1": "W1", "W1": "W1"}
_ALL_SESSIONS = ["london", "new_york", "overlap", "asia", "off_session"]
TF_KNOBS: dict[str, dict[str, Any]] = {
    "M15": {},
    "H1": {"backtest.timeframe": "H1", "parent_crt.timeframe": "H4", "backtest.htf_candles_per_range": 4,
           "backtest.gap_reset_minutes": 180, "backtest.htf_clock_basis": "calendar",
           "backtest.engine_gate_enabled": False, "crt_engine.max_expansion_age_hours": 0},
    "H4": {"backtest.timeframe": "H4", "parent_crt.timeframe": "D1",
           "backtest.gap_reset_minutes": 600, "backtest.htf_clock_basis": "calendar",
           "backtest.engine_gate_enabled": False, "crt_engine.max_expansion_age_hours": 0,
           "engine_runner.allowed_sessions": _ALL_SESSIONS},
    "D1": {"backtest.timeframe": "D1", "parent_crt.timeframe": "W1",
           "backtest.gap_reset_minutes": 3600, "backtest.htf_clock_basis": "calendar",
           "backtest.engine_gate_enabled": False, "crt_engine.max_expansion_age_hours": 0,
           "engine_runner.allowed_sessions": _ALL_SESSIONS},
    "W1": {"backtest.timeframe": "W1", "parent_crt.timeframe": "W1",
           "backtest.gap_reset_minutes": 25200, "backtest.htf_clock_basis": "calendar",
           "backtest.engine_gate_enabled": False, "crt_engine.max_expansion_age_hours": 0,
           "engine_runner.allowed_sessions": _ALL_SESSIONS},
}
BARS_NAME = "bars.csv"


class StackEngineError(StackError):
    """The engine could not run on a timeframe; the message names it."""


def overrides_for(tf: str, trace_dir: Path) -> dict[str, Any]:
    """All in-memory overrides for one timeframe's engine run (knobs + feature windows + derived warmup)."""
    from features.feature_pipeline import required_warmup_rows

    over = dict(TF_KNOBS[tf])
    for key, value in FEATURE_WINDOWS[tf].items():
        over[f"feature_pipeline.{key}"] = value
    if FEATURE_WINDOWS[tf]:                                       # a declared window set: warmup follows it
        over["backtest.warmup_candles"] = int(required_warmup_rows(feature_cfg(tf)))
    over["layer_trace.output_dir"] = str(trace_dir)
    return over


def write_tf_bars(run_dir: Path, tf: str, frame: pd.DataFrame, parent_path: str | Path, instrument: str) -> Path:
    """`<TF>/bars.csv` in the parent's source representation plus its `.parent.json` sidecar."""
    import hashlib

    from data_ingestion.clock_contract import from_utc_series
    from data_ingestion.corpus_store import load

    parent = load(str(parent_path), instrument, "M15", sequence_check=False)
    out = frame[["timestamp", "open", "high", "low", "close", "volume"]].copy()
    stamps = pd.to_datetime(out["timestamp"])
    out["timestamp"] = from_utc_series(stamps, parent.clock).dt.strftime("%Y-%m-%d %H:%M:%S")
    path = Path(run_dir) / tf / BARS_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    path.with_suffix(".parent.json").write_text(json.dumps({
        "derived_from": parent.provenance(),
        "parent_dataset_id": parent.dataset_id,
        "derived_corpus_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "window_start_utc": str(stamps.iloc[0]), "window_end_utc": str(stamps.iloc[-1]),
        "selection_rule": f"{tf} bars projected from the {parent.timeframe} study window by the five-timeframe stack",
        "clock_inherited_from": parent.sha256, "rows": int(len(out)),
    }, indent=2, default=str), encoding="utf-8")
    return path


def run_engine(tf: str, bars_path: Path, out_dir: Path, instrument: str) -> dict:
    """BacktestRunner on one timeframe's bars under the active version + `tf`'s overrides."""
    import config_layer.production_config as _pc
    import runtime.backtest_v2 as _bt
    from runtime.layer_trace import LayerTraceConfig

    from research.bar_pipeline.config_scope import registry_version
    from research.study.engine_artifacts import find_events_file, funnel_counts, read_engine_artifacts

    out_dir.mkdir(parents=True, exist_ok=True)
    over = overrides_for(tf, (out_dir / "layer_trace").resolve())
    with registry_version(None) as version, _pc.config_overrides(version, over):
        if LayerTraceConfig.from_prod_config() is None:
            raise StackEngineError(f"{tf}: layer_trace is disabled in {version}")
        crt_cfg = _pc.load_prod_config_from_registry(version, instrument)
        cfg = _bt.BacktestConfig.from_prod_config(
            instrument=instrument, pip_size=_bt.MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
            crt_config=crt_cfg, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
        loader = _bt.CandleLoader(str(bars_path), instrument, timeframe=tf)
        runner = _bt.BacktestRunner(cfg, csv_path=str(bars_path),
                                    warmup_through_first_sweep=tf in THROUGH_FIRST_SWEEP)
        runner.run(loader.stream(), loader.count(), str(out_dir))
    events, trades = read_engine_artifacts(out_dir)               # exactly one events file, else raises
    events_path = find_events_file(out_dir)
    return {"timeframe": tf, "version": version, "bars": loader.count(), "overrides": over,
            "bars_path": str(bars_path), "events_path": str(events_path),
            "funnel": funnel_counts(events, len(trades))}


def no_sweep_result(tf: str, bars_path: Path, n_bars: int) -> dict:
    """The recorded result of a timeframe with no sweep in its history (owner ruling 2026-11-23): present,
    bars written, engine NOT run, zero funnel."""
    from research.study.engine_artifacts import funnel_counts
    from research.study.timeframe_stack import NO_SWEEP_STATUS

    return {"timeframe": tf, "status": NO_SWEEP_STATUS, "bars": n_bars, "overrides": None,
            "bars_path": str(bars_path), "events_path": None, "funnel": funnel_counts([], 0)}


def run_stack_engines(run_dir: Path, frames: dict, parents: dict, m15_window_path: str | Path,
                      instrument: str, *, no_sweep: frozenset = frozenset()) -> dict:
    """Run the engine on every timeframe of STACK (serial). `parents` = {tf: parent window path} for the
    projected timeframes (W1's parent is the lead-in window when there is one). A timeframe in `no_sweep`
    (status NO_SWEEP_IN_HISTORY from the stack) gets its bars written and a zero result, no engine run.
    Returns {tf: result}; raises StackEngineError naming the first timeframe that fails."""
    from research.study.timeframe_stack import THROUGH_FIRST_SWEEP

    bad = set(no_sweep) - set(THROUGH_FIRST_SWEEP)
    if bad:
        raise StackEngineError(f"stack_engine: only {sorted(THROUGH_FIRST_SWEEP)} may carry no sweep, got {sorted(bad)}")
    results: dict[str, dict] = {}
    for tf in STACK:
        try:
            bars = Path(m15_window_path) if tf == "M15" else write_tf_bars(run_dir, tf, frames[tf], parents[tf], instrument)
            if tf in no_sweep:
                results[tf] = no_sweep_result(tf, bars, len(frames[tf]))
                continue
            results[tf] = run_engine(tf, bars, Path(run_dir) / tf / "engine", instrument)
            results[tf]["status"] = "OK"
        except StackEngineError:
            raise
        except Exception as exc:                                  # noqa: BLE001 — re-raised with the timeframe named
            raise StackEngineError(f"stack_engine: {tf} could not run: {type(exc).__name__}: {exc}") from exc
    return results

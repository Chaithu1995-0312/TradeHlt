"""run.py — orchestrate load -> engine trace -> bar matrix -> HTF layer -> fixed-RR oracle.

The SEM-018 bar matrix stays where it is (`scripts/research/build_bar_matrix.py`; its line
numbers are cited by docs and other scripts) and is loaded here by path, so there is ONE
copy of the per-bar feature/state builder, not two.

Output: `results/bar_pipeline/<run_id>/`
  bar_matrix.csv       SEM-018 per-bar features + states (+ engine_state_after when traced)
  bars_with_htf.csv    bar_matrix + the last COMPLETE H1/H4/D1 candle per bar (`h4__close`, ...)
  htf_<rule>.csv       each HTF frame with `available_at` and its own features
  fixed_rr_labels.csv  HTF candidate x side x target, gross R, twin check
  manifest.json        corpus identity, registry version, calendar, code sha, stats, warnings
"""
from __future__ import annotations

import importlib.util
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.bar_pipeline.config_scope import registry_version
from research.bar_pipeline.engine_trace import run_engine_trace
from research.bar_pipeline.fixed_rr import FixedRRSpec, label_htf_candidates
from research.bar_pipeline.htf import build_htf_layer, join_htf_to_base

_ROOT = Path(__file__).resolve().parents[3]
_BAR_MATRIX_SCRIPT = _ROOT / "scripts" / "research" / "build_bar_matrix.py"


def load_bar_matrix_module():
    """The SEM-018 builder module, loaded from its script path (single source)."""
    spec = importlib.util.spec_from_file_location("_sem018_build_bar_matrix", _BAR_MATRIX_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _execution_bars(raw: pd.DataFrame):
    from research.oracle.labeler import Bar

    bars = [Bar(high=float(h), low=float(lo), close=float(c), open=float(o), index=i)
            for i, (o, h, lo, c) in enumerate(zip(raw["open"], raw["high"], raw["low"], raw["close"]))]
    return bars, list(raw["timestamp"])


def _candles(raw: pd.DataFrame):
    from config_layer.crt_engine_v2 import Candle

    return [Candle(timestamp=ts, open=float(o), high=float(h), low=float(lo), close=float(c),
                   volume=float(v), index=i)
            for i, (ts, o, h, lo, c, v) in enumerate(zip(raw["timestamp"], raw["open"], raw["high"],
                                                          raw["low"], raw["close"], raw["volume"]))]


def run_pipeline(csv_path: Path, *, instrument: str, timeframe: str = "M15",
                 registry: str | None = None, out_root: Path | None = None,
                 engine_trace: bool = True, htf_rules=("H1", "H4", "D1"),
                 spec: FixedRRSpec | None = None) -> tuple[Path, dict]:
    """Run every stage; return (run_dir, manifest)."""
    from data_ingestion.corpus_store import load as corpus_load

    t0 = time.time()
    spec = spec or FixedRRSpec()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = (out_root or _ROOT / "results" / "bar_pipeline") / f"{instrument}_{timeframe}_{stamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    bbm = load_bar_matrix_module()
    warnings: list[str] = []

    with registry_version(registry) as resolved:
        # 1. load (identity + sequence + plausibility), echoed before anything runs
        corpus = corpus_load(csv_path, instrument, timeframe, plausibility=True)
        raw = corpus.frame(parse_dates=["timestamp"]).reset_index(drop=True)
        print(f"[bar_pipeline] corpus {corpus.path} rows={corpus.n_rows} sha256={corpus.sha256} "
              f"registry={resolved}")
        if not corpus.bound:
            warnings.append("corpus is UNBOUND (no dataset_id): identity is the sha256 only")
        calendar = corpus.calendar

        # 2. engine state per bar (layer-trace run), 3. per-bar features + states
        trace = None
        if engine_trace:
            trace = run_engine_trace(Path(corpus.path), instrument=instrument, version=resolved,
                                     out_dir=run_dir / "engine_backtest")
        matrix, bm_manifest = bbm.build_bar_matrix(
            Path(corpus.path), instrument=instrument, timeframe=timeframe,
            lt_id=trace["lt_id"] if trace else None,
            layer_trace_path=trace["layer_trace_path"] if trace else None,
            no_trace_join=trace is None,
        )

        # 4. HTF layer from the same bytes, joined by completion time
        htf_frames, htf_stats = build_htf_layer(_candles(raw), calendar, rules=htf_rules)
        joined = matrix
        for rule in htf_rules:
            joined = join_htf_to_base(joined, htf_frames[rule], rule)

        # 5. oracle
        bars, base_ts = _execution_bars(raw)
        labels, rr_stats = label_htf_candidates(bars, base_ts, htf_frames, spec)

    # 6. output
    matrix.to_csv(run_dir / "bar_matrix.csv", index=False)
    joined.to_csv(run_dir / "bars_with_htf.csv", index=False)
    for rule, frame in htf_frames.items():
        frame.to_csv(run_dir / f"htf_{rule}.csv", index=False)
    labels.to_csv(run_dir / "fixed_rr_labels.csv", index=False)

    if instrument.upper() == "BTCUSD":
        warnings.append(
            "BTCUSD maps to CRYPTO only in the shadow registry's market_router; dataset_integrity "
            "still classifies it WEEKDAY (crypto = ...USDT/USDC/BUSD), so HTF buckets use the "
            f"'{getattr(calendar, 'name', calendar)}' market day, not UTC midnight")
        warnings.append("CRT profile is the CRYPTO base tuned on Binance spot; not calibrated on this CFD")
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir).replace("\\", "/"),
        "instrument": instrument,
        "timeframe": timeframe,
        "registry_version": resolved,
        "corpus": corpus.provenance(),
        "calendar": str(calendar),
        "engine_trace": ({k: str(v).replace("\\", "/") for k, v in trace.items()} if trace
                         else "DECLINED"),
        "bar_matrix": {k: bm_manifest[k] for k in (
            "rows_raw", "rows_emitted", "warmup_dropped", "schema_version", "schema_hash",
            "ontology_state_distribution", "trace_join_status", "rows_with_trace_id",
            "rows_without_trace_id", "git_sha", "tree_dirty") if k in bm_manifest},
        "engine_state_distribution": (matrix["engine_state_after"].value_counts().to_dict()
                                      if "engine_state_after" in matrix else None),
        "htf": htf_stats,
        "fixed_rr": rr_stats,
        "cost_basis": "GROSS_ONLY (BTCUSD CFD costs unmeasured; no other calibration substituted)"
                      if instrument.upper() == "BTCUSD" else "GROSS_ONLY",
        "warnings": warnings,
        "authority": "research_diagnostic_only",
        "seconds": round(time.time() - t0, 1),
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return run_dir, manifest

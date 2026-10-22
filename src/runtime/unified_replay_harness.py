"""
unified_replay_harness.py
=========================
Run execution-truth backtest (v2) and BitNet gate modes on the same dataset,
then emit one normalized comparison JSON report.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

# Ensure repo root is importable when run as script from runtime/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config_layer.config_builder import ConfigBuilder
from runtime.backtest_bitnet import run_backtest as run_backtest_bitnet
from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
from utils.console_safe import safe_print
from config_layer.strict_config import tunables as _tunables

# Config-first (2026-10-21): numbers live in the top-level `backtest_telemetry` section.
_BTT = _tunables("backtest_telemetry", ("default_pip_size", ), consumer="runtime")



INSTRUMENT_PIP = {
    "EURUSD": 0.0001,
    "GBPUSD": 0.0001,
    "USDJPY": 0.01,
    "AUDUSD": 0.0001,
    "NZDUSD": 0.0001,
    "USDCHF": 0.0001,
    "BTCUSDT": 1.0,
    "ETHUSDT": 0.01,
    "XAUUSD": 0.01,
    "US30": 1.0,
    "NAS100": 0.25,
    "SP500": 0.25,
}


def _derive_symbol_from_data_path(data_path: str) -> str:
    stem = os.path.splitext(os.path.basename(data_path))[0].upper()
    if not stem:
        return "UNKNOWN"
    return stem.split("_")[0]


def _resolve_timestamp_series(df: pd.DataFrame) -> pd.Series:
    lower_map = {str(c).strip().lower(): c for c in df.columns}

    single_candidates = ["timestamp", "datetime", "date time", "open time"]
    for key in single_candidates:
        if key in lower_map:
            return pd.to_datetime(df[lower_map[key]], errors="coerce")

    if "date" in lower_map and "time" in lower_map:
        merged = df[lower_map["date"]].astype(str) + " " + df[lower_map["time"]].astype(str)
        return pd.to_datetime(merged, errors="coerce")

    raise ValueError(
        "Could not resolve timestamp column. Expected one of "
        "timestamp/datetime/date time/open time or date+time."
    )


def _materialize_month_window_csv(data_path: str, months: int, output_dir: str) -> str:
    if months <= 0:
        raise ValueError(f"months must be > 0, got {months}")

    from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
    parent = _corpus_load(data_path, sequence_check=False)
    df = parent.frame()                       # canonical UTC `timestamp` + audit `source_timestamp`
    ts = _resolve_timestamp_series(df)
    if ts.isna().all():
        raise ValueError("Timestamp parse failed for all rows; cannot apply month filter.")

    max_ts = ts.max()
    cutoff = max_ts - pd.DateOffset(months=months)
    # CH-corpus-clock-contract-v1 (contract §13): the window is cut on canonical UTC but WRITTEN in
    # the parent's SOURCE representation, so its bytes are a true sub-range of the parent and it
    # inherits the parent's declared clock through the sidecar below (never a fresh guess — the
    # pytest tmp tree used to make a window look like a UTC corpus).
    kept = df.loc[ts >= cutoff].copy()
    window_start_utc = str(kept["timestamp"].iloc[0]) if len(kept) else ""
    window_end_utc = str(kept["timestamp"].iloc[-1]) if len(kept) else ""
    out_df = parent.to_source_rows(kept).reset_index(drop=True)

    out_dir = Path(output_dir) / "filtered_inputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(data_path).stem
    out_path = out_dir / f"{stem}_last_{months}m.csv"
    out_df.to_csv(out_path, index=False)
    # CH-corpus-ssot: a month window is a DERIVED corpus. Its parent identity is written next to
    # it so every artifact built on the window can name the authoritative corpus it came from.
    import json as _json

    import hashlib as _hashlib

    (out_path.with_suffix(".parent.json")).write_text(_json.dumps({
        "derived_from": parent.provenance(),
        "parent_dataset_id": parent.dataset_id,
        "derived_corpus_sha256": _hashlib.sha256(out_path.read_bytes()).hexdigest(),
        "window_start_utc": window_start_utc,
        "window_end_utc": window_end_utc,
        "selection_rule": f"last {months} month(s) by canonical-UTC timestamp, cutoff {cutoff}",
        "clock_inherited_from": parent.sha256,
        "rows": int(len(out_df)),
    }, indent=2, default=str), encoding="utf-8")
    return str(out_path)


def _build_backtest_v2_config(config: dict, instrument: str) -> BacktestConfig:
    # F-057 fix (2026-07-29): route through the governed loader (production JSON
    # params/crt_engine merge) instead of the bare router profile, so this
    # programmatic path matches what the CLI would build for the same instrument.
    from config_layer.production_config import load_prod_config_from_registry, PROD_VERSION
    from config_layer.strict_config import require_section
    # EPIC-84: `config` is a production config JSON; its `params` section is required.
    params = dict(require_section(config, "params", consumer="unified_replay_harness"))

    crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
    if params:
        crt_cfg = ConfigBuilder.from_existing(instrument, crt_cfg, extra_overrides=params)

    return BacktestConfig.from_prod_config(
        instrument=instrument,
        pip_size=INSTRUMENT_PIP.get(instrument, _BTT["default_pip_size"]),
        crt_config=crt_cfg,
        scorer_mode="calibrated",
        allow_router_crt_config=False,
        strategy_id="",
    )


def _summarize_bitnet_results(results: list[dict]) -> dict:
    total = len(results)
    bitnet_reject = 0
    errors = 0
    execute = 0
    reject = 0
    adapter_reject = 0
    accepted_by_score = 0
    accepted_by_fallback = 0
    accepted_by_override = 0

    for row in results:
        decision = str(row.get("decision", "")).upper()
        reason = str(row.get("reason", ""))
        raw_decision = str(row.get("bitnet_raw_decision", row.get("bitnet_decision", ""))).upper()
        final_decision = str(row.get("bitnet_decision", "")).upper()
        bitnet_error = row.get("bitnet_error")

        if decision == "BITNET_REJECT":
            bitnet_reject += 1
        elif decision == "ERROR":
            errors += 1
        elif decision == "EXECUTE":
            execute += 1
        elif decision == "REJECT":
            reject += 1

        if reason.startswith("adapter_"):
            adapter_reject += 1

        if final_decision == "ACCEPT":
            if raw_decision != "ACCEPT":
                accepted_by_override += 1
            elif bitnet_error:
                accepted_by_fallback += 1
            else:
                accepted_by_score += 1

    return {
        "rows_total": total,
        "bitnet_reject": bitnet_reject,
        "errors": errors,
        "engine_execute": execute,
        "engine_reject": reject,
        "adapter_reject": adapter_reject,
        "accepted_by_score": accepted_by_score,
        "accepted_by_fallback": accepted_by_fallback,
        "accepted_by_override": accepted_by_override,
    }


def run_unified_replay(
    config: dict,
    data_path: str,
    output_dir: str = "results/alignment",
    months: int | None = None,
) -> dict:
    effective_data_path = data_path
    if months is not None:
        effective_data_path = _materialize_month_window_csv(data_path, months, output_dir)

    instrument = _derive_symbol_from_data_path(effective_data_path)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    out_base = Path(output_dir)
    out_base.mkdir(parents=True, exist_ok=True)

    # Layer A: execution-truth metrics from backtest_v2
    bt_cfg = _build_backtest_v2_config(config, instrument)
    loader = CandleLoader(effective_data_path, instrument)
    runner_v2 = BacktestRunner(bt_cfg, csv_path=effective_data_path)
    metrics_v2 = runner_v2.run(
        loader.stream(),
        loader.count(),
        output_dir=str(out_base / f"{instrument}_{ts}_v2_truth"),
    )

    # Layer B: gate-mode comparisons (raises if BitNet model file is missing)
    modes = ["hard_gate", "score_only_audit", "force_accept_baseline"]
    gate_results = {}
    try:
        for mode in modes:
            rows = run_backtest_bitnet(config, effective_data_path, gate_mode=mode, months=None)
            gate_results[mode] = {
                "summary": _summarize_bitnet_results(rows),
                "sample_rows": rows[:25],
            }
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Unified replay requires a BitNet model but none was found: {exc}. "
            f"Train one with: python scripts/training/train_bitnet.py --csv data/*.csv"
        ) from exc

    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_path": data_path,
        "effective_data_path": effective_data_path,
        "months_window": months,
        "instrument": instrument,
        "schema_hash": config.get("schema_hash"),
        "config_version": config.get("version"),
        "execution_truth_v2": metrics_v2.to_dict(),
        "gate_modes": gate_results,
    }

    out_path = out_base / f"{instrument}_{ts}_unified_report.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    report["report_path"] = str(out_path)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Unified replay harness (v2 truth + BitNet gate modes)")
    ap.add_argument("--config", default="configs/production/v1_multi_2026_03.json")
    ap.add_argument("--data", required=True)
    ap.add_argument("--months", type=int, default=None)
    ap.add_argument("--output-dir", default="results/alignment")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        config = json.load(f)

    data_path = Path(args.data)
    if data_path.is_dir():
        csv_files = sorted(data_path.glob("*.csv"))
        if not csv_files:
            safe_print(f"No CSV files found in {data_path}")
            return 1
        reports = []
        for csv_file in csv_files:
            report = run_unified_replay(
                config,
                str(csv_file),
                output_dir=args.output_dir,
                months=args.months,
            )
            reports.append({"report_path": report.get("report_path"), "instrument": report.get("instrument")})
        safe_print(json.dumps(reports, indent=2))
    else:
        report = run_unified_replay(
            config,
            str(data_path),
            output_dir=args.output_dir,
            months=args.months,
        )
        safe_print(json.dumps({"report_path": report.get("report_path"), "instrument": report.get("instrument")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

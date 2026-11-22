"""stack_walk: engine events of every stack timeframe walked as entries (layer L3).

For each of W1 D1 H4 H1 M15 the engine's events (`stack_engine.run_engine`) become `EntryUnit`s
(`research.state_entry.extract`), are walked with the production two-target kernel and the measured
cost model (`research.state_entry.walk`, `execution.primitives.costs`) and are evaluated per timeframe
(`research.state_entry.evaluate`). Nothing is re-implemented: this module only wires the per-timeframe
bars and events into those functions and writes the run's outputs.

Contract: the new stack contract id is a DRAFT placeholder (owner names and seals it). Until it is sealed
the outputs are descriptive only (`economic_claims_allowed: false`). The evaluate constants (70/30 split,
96-bar embargo, N_MIN 30, BH q 0.10 per timeframe family) are the sealed M15 contract's and are NOT
re-decided here; on a 3-month window most cells will be INSUFFICIENT by construction, and that is reported
as it is. Every drop is counted (extract counts, walk drops); none is silent.

Outputs under `<run>/entry_walk/`: `rows.csv` (all timeframes, `timeframe` column), `metrics.json`
(per-timeframe evaluate result), `population_fingerprint.json`.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from research.study.timeframe_stack import STACK

CONTRACT_ID_DRAFT = "MC-STATEENTRY-STACK-XAUUSD-V1"       # placeholder: owner names and seals it
OUT_DIR = "entry_walk"


def geometry():
    """The production trade geometry from the ACTIVE config (as `scripts/research/state_entry_walk.py`)."""
    from config_layer.production_config import get_prod_section
    from research.state_entry.walk import Geometry

    crt = get_prod_section("crt_engine")
    return Geometry(
        sl_atr_buffer=float(crt["sl_atr_buffer"]),
        tp1_mult=float(crt["tp1_atr_multiplier"]),
        tp2_mult=float(crt["tp2_atr_multiplier"]),
        fixed_sl_atr_mult=float(get_prod_section("sl_tp_comparison")["legacy_sl_atr_mult"]),
        partial_fraction=float(get_prod_section("execution_planner")["partial_tp_fraction"]))


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def walk_stack(run_dir: Path, engines: dict, instrument: str) -> dict:
    """Walk and evaluate every timeframe in `engines` ({tf: stack_engine.run_engine result}).
    Raises when a timeframe of STACK is missing (no partial stack). Returns a small summary."""
    if instrument != "XAUUSD":
        raise ValueError(f"stack_walk: the measured cost model is XAUUSD only, got {instrument!r}")
    missing = [tf for tf in STACK if tf not in engines]
    if missing:
        raise ValueError(f"stack_walk: no engine result for {missing}; a partial stack is never walked")
    from config_layer.production_config import get_active_version
    from execution.primitives.costs import xau_measured_cost_model
    from research.state_entry.evaluate import evaluate
    from research.state_entry.extract import bars_from_candles, extract_units, load_events
    from research.state_entry.walk import walk_all
    from runtime.backtest_v2 import CandleLoader

    g, cost = geometry(), xau_measured_cost_model()
    all_rows: list[dict] = []
    metrics: dict[str, dict] = {}
    finger: dict[str, dict] = {}
    for tf in STACK:
        res = engines[tf]
        bars = bars_from_candles(CandleLoader(res["bars_path"], instrument, timeframe=tf).stream())
        units, ext_counts = extract_units(load_events(Path(res["events_path"])), bars)
        rows, drops = walk_all(units, bars, g, cost)
        for r in rows:
            r["timeframe"] = tf
        all_rows.extend(rows)
        metrics[tf] = evaluate(rows, bars, g, cost)
        finger[tf] = {"bars": len(bars), "bars_sha256": _sha(Path(res["bars_path"])),
                      "events_sha256": _sha(Path(res["events_path"])), "n_units": len(units),
                      "extract_counts": ext_counts, "walk_drops": drops, "n_rows": len(rows)}
    out = Path(run_dir) / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    if all_rows:
        with open(out / "rows.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
            w.writeheader()
            w.writerows(all_rows)
    else:
        (out / "rows.csv").write_text("", encoding="utf-8")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    (out / "population_fingerprint.json").write_text(json.dumps({
        "contract_id_draft": CONTRACT_ID_DRAFT, "economic_claims_allowed": False,
        "active_version": get_active_version(), "geometry": g.__dict__,
        "cost_model": cost.provenance() if hasattr(cost, "provenance") else str(getattr(cost, "source", "")),
        "timeframes": finger}, indent=2, default=str), encoding="utf-8")
    return {"contract_id_draft": CONTRACT_ID_DRAFT, "rows": len(all_rows),
            "units": {tf: finger[tf]["n_units"] for tf in STACK},
            "verdicts": {tf: metrics[tf]["verdict_counts"] for tf in STACK},
            "files": [f"{OUT_DIR}/rows.csv", f"{OUT_DIR}/metrics.json", f"{OUT_DIR}/population_fingerprint.json"]}

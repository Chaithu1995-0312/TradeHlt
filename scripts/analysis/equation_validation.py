"""Equation validation — run the real backtest on a short XAUUSD window and report one row per
equation term (docs/architecture/execution_state_equation.md, EQ-T*).

Observation only. The script builds config and runner exactly as `backtest_v2.main()` does, feeds
the runner only the window's candles (features still come from the full-corpus FeaturePipeline,
looked up by timestamp), then READS the run's own artifacts. It never recomputes a formula: a
check compares two things the real code wrote, or a written value against the active config.

    venv/Scripts/python.exe scripts/analysis/equation_validation.py run   [--csv <window.csv>]
    venv/Scripts/python.exe scripts/analysis/equation_validation.py check --run-dir <dir>
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

# Exact row-for-row slice of data/mt5/XAUUSD_M15.csv (verified 2026-10-29: 3,949 rows, 0 differ).
WINDOW = ROOT / "data" / "XAUUSD_W2026-03-23-to-2026-05-21.csv"
INSTRUMENT = "XAUUSD"
OUT_ROOT = ROOT / "results" / "equation_validation"


def cmd_run(args: argparse.Namespace) -> None:
    import runtime.backtest_v2 as bt
    from config_layer.production_config import PROD_VERSION, load_prod_config_from_registry

    log = bt.bt_log
    csv = Path(args.csv).resolve()
    instr, pip = bt._resolve_single_instrument(csv, INSTRUMENT)
    crt_cfg = load_prod_config_from_registry(PROD_VERSION, instr)
    cfg = bt.BacktestConfig.from_prod_config(
        instrument=instr, pip_size=pip, crt_config=crt_cfg, scorer_mode="calibrated",
        allow_router_crt_config=False, strategy_id="",
    )
    if not bt._preflight_dataset(str(csv), cfg.instrument, log):
        sys.exit("dataset rejected by preflight")
    loader = bt.CandleLoader(str(csv), cfg.instrument)
    bt._validate_htf_clock(cfg, loader.filepath, log)

    # CRTRunBinding (crt_run_binding.py:36-38) requires the FULL admitted feed, so a window is
    # a declared window corpus file, not an in-memory slice of the full corpus.
    candles = list(loader.stream())
    print(f"config={PROD_VERSION} corpus={loader.filepath} rows={len(candles)} "
          f"{candles[0].timestamp} .. {candles[-1].timestamp}")

    out = OUT_ROOT / datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out.mkdir(parents=True, exist_ok=True)
    runner = bt.BacktestRunner(cfg, csv_path=str(csv), overrides={"equation_validation": csv.name})
    runner.run(iter(candles), loader.count(), str(out))
    meta = {"config_version": PROD_VERSION, "corpus": str(loader.filepath),
            "corpus_rows": len(candles), "htf_candles_per_range": int(cfg.htf_candles_per_range),
            "first_ts": str(candles[0].timestamp), "last_ts": str(candles[-1].timestamp),
            "output_dir": str(out)}
    (out / "window.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


SHARED_TRACE = ROOT / "results" / "layer_trace" / "XAUUSD_layer_trace.jsonl"


def _jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def _trace_rows(run_dir: Path, trace_id: str) -> list[dict]:
    """This run's rows of the shared layer-trace file, cached beside the run (shared file is read only)."""
    local = run_dir / "layer_trace.jsonl"
    if not local.exists():
        needle = f'"{trace_id}'
        with SHARED_TRACE.open(encoding="utf-8") as src, local.open("w", encoding="utf-8") as dst:
            for ln in src:
                if needle in ln:
                    dst.write(ln)
    return _jsonl(local)


def _row(term: str, name: str, status: str, value, evidence: str, note: str = "") -> dict:
    return {"term": term, "check": name, "status": status, "value": value,
            "evidence": evidence, "note": note}


def cmd_check(args: argparse.Namespace) -> None:
    from config_layer.state_identity import CRTState, VALID_TRANSITIONS
    from features.feature_pipeline import required_warmup_rows

    run_dir = Path(args.run_dir).resolve()
    manifest = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((run_dir / f"{INSTRUMENT}_summary.json").read_text(encoding="utf-8"))
    events = _jsonl(run_dir / f"{INSTRUMENT}_events.jsonl")
    trace = _trace_rows(run_dir, manifest["layer_trace_id"])
    by_layer: dict[str, list[dict]] = {}
    for r in trace:
        by_layer.setdefault(r["layer"], []).append(r)
    l3 = by_layer.get("L3", [])
    n_bars = int(summary["total_candles"])
    rows: list[dict] = []

    # EQ-T01 bars in
    rows.append(_row("EQ-T01", "bars run == admitted corpus rows",
                     "PASS" if n_bars == manifest["corpus"]["rows"] else "FAIL",
                     {"run": n_bars, "corpus": manifest["corpus"]["rows"]},
                     "run_manifest.json corpus.rows; summary total_candles"))
    l0 = by_layer.get("L0", [{}])[0]
    rows.append(_row("EQ-T01", "trace L0 records corpus row count",
                     "PASS" if l0.get("corpus_rows") == n_bars else "FAIL",
                     {"trace_corpus_rows": l0.get("corpus_rows"), "note": l0.get("note")},
                     "layer_trace L0 row (backtest_v2.py:3406)"))

    # EQ-T02 features: bars without a state row are exactly the leading feature warmup
    warm = required_warmup_rows()
    first = l3[0]["bar_idx"] if l3 else None
    ok = bool(l3) and first == warm and len(l3) == n_bars - warm
    rows.append(_row("EQ-T02", "bars without features == leading warmup only",
                     "PASS" if ok else "FAIL",
                     {"warmup": warm, "first_state_bar": first, "state_rows": len(l3), "bars": n_bars},
                     "feature_pipeline.required_warmup_rows; layer_trace L3"))

    # EQ-T03 parent / HTF bias present on every evaluated bar
    l4 = by_layer.get("L4", [])
    rows.append(_row("EQ-T03", "parent bias row on every evaluated bar",
                     "PASS" if len(l4) == len(l3) and all(r["status"] == "PASS" for r in l4) else "FAIL",
                     {"L4": len(l4), "L3": len(l3),
                      "bias_values": sorted({str(r.get("output_hash")) for r in l4})},
                     "layer_trace L4 (backtest_v2.py:3878)"))

    # EQ-T04 CRT state: every recorded STATE_TRANSITION is a legal edge; dwell matches summary
    legal = {(a.name, b.name) for a, bs in VALID_TRANSITIONS.items() for b in bs}
    trans = [(e["state_from"], e["state_to"]) for e in events if e["event"] == "STATE_TRANSITION"]
    illegal = sorted({t for t in trans if t not in legal})
    rows.append(_row("EQ-T04", "every state transition is a legal edge",
                     "PASS" if not illegal else "FAIL",
                     {"transitions": len(trans), "illegal": illegal,
                      "resets": sum(e["event"] == "RESET" for e in events)},
                     "XAUUSD_events.jsonl vs state_identity.VALID_TRANSITIONS"))
    dist = summary.get("state_distribution", {})
    rows.append(_row("EQ-T04", "state dwell total == evaluated bars",
                     "PASS" if sum(dist.values()) == len(l3) else "FAIL",
                     {"state_distribution": dist, "sum": sum(dist.values()), "L3": len(l3)},
                     "summary state_distribution; layer_trace L3"))

    # EQ-T05 CRT approval: every TRADE_OPENED sits on a RETEST->EXECUTION bar
    opened = [e for e in events if e["event"] == "TRADE_OPENED"]
    to_exec = {e["candle_index"] for e in events
               if e["event"] == "STATE_TRANSITION" and e["state_to"] == CRTState.EXECUTION.name}
    rows.append(_row("EQ-T05", "each trade-open bar entered EXECUTION",
                     "PASS" if opened and all(e["candle_index"] in to_exec for e in opened)
                     else ("NOT_REACHED" if not opened else "FAIL"),
                     {"trade_opened": len(opened),
                      "filter_rejected": sum(e["event"] == "FILTER_REJECTED" for e in events),
                      "risk_rejected": sum(e["event"] == "RISK_REJECTED" for e in events)},
                     "XAUUSD_events.jsonl"))

    # EQ-T07 / EQ-T09 post-open gates: only on trade-open bars; counts agree with the summary
    l5 = by_layer.get("L5", [])
    open_ts = {r["bar_ts"] for r in l3 if "action=TRADE_OPENED" in (r.get("note") or "")}
    rows.append(_row("EQ-T09", "gates run only on trade-open bars",
                     "PASS" if l5 and all(r["bar_ts"] in open_ts for r in l5)
                     else ("NOT_REACHED" if not l5 else "FAIL"),
                     {"gate_rows": len(l5), "trade_open_bars": len(open_ts),
                      "modules": sorted({r["module"] for r in l5})},
                     "layer_trace L5 vs L3 TRADE_OPENED"))
    vetoes = [r for r in l5 if r["status"] == "REJECT"]
    rows.append(_row("EQ-T09", "veto count == summary rejected_trades",
                     "PASS" if len(vetoes) == summary["rejected_trades"] else "FAIL",
                     {"veto_rows": len(vetoes), "summary_rejected": summary["rejected_trades"],
                      "reasons": summary.get("rejection_reasons")},
                     "layer_trace L5; summary"))
    # Proposed goal ESE-G5 / EQ-T09: a vetoed trade leaves nothing behind in the engine.
    held = []
    for v in vetoes:
        after = [r for r in l3 if r["bar_ts"] > v["bar_ts"]]
        n = 0
        for r in after:
            if r.get("output_hash") != CRTState.EXECUTION.name:
                break
            n += 1
        held.append({"veto_bar": v["bar_ts"], "bars_engine_stayed_in_execution": n})
    rows.append(_row("EQ-T09", "after a veto the engine is released (proposed goal)",
                     "NOT_REACHED" if not vetoes else
                     ("PASS" if all(h["bars_engine_stayed_in_execution"] == 0 for h in held) else "FAIL"),
                     held, "layer_trace L3 after each L5 REJECT; backtest_v2.py veto block keeps "
                     "engine.state.active_trade", "goal not yet confirmed by user"))

    # EQ-T11..T13 need recorded trades
    approved = int(summary["approved_trades"])
    cap = summary.get("capital_curve", {})
    for term, name in (("EQ-T11", "risk per trade == configured risk"),
                       ("EQ-T12", "position life follows TP1/trail rules")):
        rows.append(_row(term, name, "NOT_REACHED" if approved == 0 else "TODO",
                         {"approved_trades": approved}, "summary"))
    rows.append(_row("EQ-T13", "final - initial capital == sum of trade PnL",
                     "NOT_REACHED" if approved == 0 else "TODO",
                     {"initial": cap.get("initial_capital"), "final": cap.get("final_capital")}, "summary"))

    # Terms this path does not reach (named so the gap stays visible)
    for term, why in (("EQ-T06", "trade plan: live planner not imported by backtest (L7 NOT_REACHED)"),
                      ("EQ-T08", "strategy signals: no trace layer"),
                      ("EQ-T10", "live advisory scoring: live path only")):
        rows.append(_row(term, "reached on backtest path", "NOT_REACHED", None, why))

    out = {"run_dir": str(run_dir), "config_version": manifest.get("config_version") or summary.get("config_version"),
           "layer_trace_id": manifest["layer_trace_id"], "bars": n_bars, "checks": rows}
    (run_dir / "equation_validation.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    lines = ["| Term | Check | Status | Value |", "|---|---|---|---|"]
    lines += [f"| {r['term']} | {r['check']} | {r['status']} | `{json.dumps(r['value'], default=str)[:160]}` |"
              for r in rows]
    (run_dir / "equation_validation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def _legacy_main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--csv", default=str(WINDOW), help="declared window corpus (default: last 2 months)")
    c = sub.add_parser("check")
    c.add_argument("--run-dir", required=True, help="the run_* folder written by `run`")
    args = ap.parse_args(argv)
    {"run": cmd_run, "check": cmd_check}[args.cmd](args)


# -- study envelope entry ---------------------------------------------------------------------
from research.study import StudySpec  # noqa: E402
from research.study.backtest import run_legacy_backtest_script  # noqa: E402

SPEC = StudySpec("equation_validation", workflow="W4", title="Equation validation run over a declared window")


def main(argv=None) -> int:
    """`run` executes on a study source: `--source corpus:<path>@YYYY-MM-DD..YYYY-MM-DD` (at most 3 months).

    `check --run-dir <run_*>` verifies a finished run and needs no source."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["check"]:
        _legacy_main(argv)
        return 0
    if argv[:1] == ["run"]:
        argv = argv[1:]
    return run_legacy_backtest_script(SPEC, lambda a: _legacy_main(["run", *a]), argv, default_instrument="XAUUSD",
                                      instrument_flag=None)


if __name__ == "__main__":
    raise SystemExit(main())

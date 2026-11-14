"""CRT thesis entered at the displacement close, booked on the account route (research only).

Usage (repo venv):
  venv\\Scripts\\python.exe userinvestigation\\crt_link\\run_thesis_entry.py
      --window data\\mt5\\W2024-11-22_to_2025-01-24\\XAUUSD_M15.csv
      --registry v2_htfcrt_throughput_tau55_sess59_wickedge_2026_11 --out <new dir> [--clock mt5_icmarkets_xau]

1. Runs the real CRT backtest once on the window under the registry version (ACTIVE_VERSION untouched),
   inside research.state_entry.event_link.capture_transitions (reuses run_link.run_backtest).
2. Replays each DISPLACEMENT event as an entry at that bar's close, with the engine's own stop and TP2
   (research.state_entry.thesis_entry.ThesisReplay), through research.strategy_execution.execute_frame:
   account sizing, account gate, minimum net target, measured cost and carry, TP2-only walk, controls.
One run per direction (the route's trial key carries a direction); the two are also reported pooled.
No holdout claim is taken here: this is exploration on the window the caller names.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(Path(__file__).resolve().parent)]

import pandas as pd  # noqa: E402

import run_link  # noqa: E402
from research.bar_pipeline.config_scope import registry_version  # noqa: E402
from research.state_entry.thesis_entry import ENTRY_STATE, ThesisReplay, naive_utc  # noqa: E402

TRADE_KEYS = ("direction", "opened_at", "closed_at", "exit_reason", "entry_price_raw", "strategy_stop_price",
              "effective_stop_price", "tp2_price", "position_size", "pnl_rr_net", "pnl_inr_pre_tax", "nights_held")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", required=True)
    ap.add_argument("--registry", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--instrument", default="XAUUSD")
    ap.add_argument("--clock", default=None, help="declare this clock for the window in this process only")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    window = str(Path(a.window) if Path(a.window).is_absolute() else ROOT / a.window)
    if a.clock:
        from data_ingestion.clock_registry import declare_in_process
        declare_in_process(window, a.clock, reason="run_thesis_entry: caller-declared window clock")
    sidecar = Path(window).with_suffix(".parent.json")
    meta = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}

    resolved, events, summary, _engine = run_link.run_backtest(window, a.instrument, a.registry, out)
    by_state = Counter(e.state for e in events)

    with registry_version(a.registry):
        from data_ingestion.corpus_store import load
        from features.feature_pipeline import FeaturePipeline
        from research import strategy_execution as se

        config = json.loads((ROOT / "configs/production" / f"{resolved}.json").read_bytes())
        if config["version"] != a.registry:
            raise SystemExit(f"registry file declares {config['version']}, expected {a.registry}")
        corpus = load(window, a.instrument, "M15", sequence_check=True)
        frame = corpus.frame(parse_dates=["timestamp"])
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_localize(None)
        frame["_research_position"] = range(len(frame))
        price_rows = frame.to_dict("records")
        frame.attrs["instrument"] = a.instrument
        enriched, _ = FeaturePipeline(frame, timeframe="M15").run()
        rows = enriched.to_dict("records")
        start = naive_utc(meta["eval_start"]) if meta.get("eval_start") else rows[0]["timestamp"]
        print(f"[thesis] version={resolved} window={window} sha256={corpus.sha256} rows={len(frame)} "
              f"feature_rows={len(rows)} eval_start={start}", flush=True)
        row_times = {naive_utc(r["timestamp"]) for r in rows if naive_utc(r["timestamp"]) >= naive_utc(start)}
        entry_events = [e for e in events if e.state == ENTRY_STATE]
        in_rows = [e for e in entry_events if naive_utc(e.timestamp) in row_times]
        ttl = config["setup"]["trade_ttl_candles"]
        clock_id = corpus.clock.clock_id if corpus.clock else None
        result = {"version": resolved, "window": a.window, "corpus_sha256": corpus.sha256, "rows": len(frame),
                  "eval_start": str(start), "eval_end": str(rows[-1]["timestamp"]),
                  "backtest": {k: summary.get(k) for k in ("total_setups", "approved_trades", "rejection_reasons")},
                  "engine_events": dict(by_state), "entry_state": ENTRY_STATE,
                  "entry_events": len(entry_events), "entry_events_on_evaluated_bars": len(in_rows),
                  "entry_events_by_side": dict(Counter(e.direction for e in in_rows)),
                  "entry_events_stop_status": dict(Counter(e.stop_status for e in in_rows)),
                  "entry_events_target_status": dict(Counter(e.tp2_status or "OK" for e in in_rows if e.stop is not None)),
                  "basis": "account route: account C sizing, gate with next-trade look-ahead, min net target, measured cost and carry, TP2 only, stop first",
                  "economic_claims_allowed": False, "directions": {}}
        pooled = []
        for direction in ("LONG", "SHORT", "BOTH"):   # BOTH = one account taking either side (C10.3)
            replay = ThesisReplay(events)
            journal = se.make_journal(config, a.instrument, next_trade_loss_lookahead=True)
            report = se.execute_frame(rows, replay, journal, instrument=a.instrument, direction=direction,
                                      timeframe="M15", start=start, ttl=ttl, price_rows=price_rows, clock_id=clock_id)
            controls = report.get("controls") or {}
            trades = [{k: t.get(k) for k in TRADE_KEYS} for t in report["trades"]]
            if direction != "BOTH":
                pooled += [float(t["pnl_rr_net"]) for t in report["trades"]]
            result["directions"][direction] = {
                "status": report["status"], "counters": report["counters"], "duplicates_same_bar": replay.duplicates,
                "refusals_by_reason": report["refusals_by_reason"], "statistics": report["statistics"],
                "net_inr_pre_tax": sum(float(t["pnl_inr_pre_tax"]) for t in report["trades"]),
                "exits": dict(Counter(t["exit_reason"] for t in report["trades"])),
                "controls": ({"status": controls.get("status"), "random_entry": controls.get("random_entry"),
                              "every_bar_same_side": controls.get("every_bar_same_side"), "strategy": controls.get("strategy")}
                             if direction != "BOTH" else
                             {s: {"random_entry": (controls.get(s) or {}).get("random_entry"),
                                  "strategy": (controls.get(s) or {}).get("strategy")} for s in ("LONG", "SHORT")}),
                "trades": trades}
            (out / f"report_{direction}.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
            s = report["statistics"]
            print(f"[thesis] {direction} status={report['status']} trades={s.get('trades')} avg_r={s.get('avg_r')} "
                  f"pf={s.get('profit_factor')} refusals={report['refusals_by_reason']} "
                  f"random_pct={(controls.get('random_entry') or {}).get('strategy_percentile') if direction != 'BOTH' else {s: ((controls.get(s) or {}).get('random_entry') or {}).get('strategy_percentile') for s in ('LONG', 'SHORT')}}", flush=True)
            firm = getattr(journal, "firm_rules", None)
            if firm is not None:
                # C10.1 on this run's closed trades: one 14-day trial per start, firm rules + C8d gates.
                from core.firm_rules import replay_trials
                rate = journal.account_limits["usd_inr_rate"]
                trials = replay_trials(firm, [(t["opened_at"], t["closed_at"], float(t["pnl_inr_pre_tax"]) / rate) for t in report["trades"]],
                                       own_daily_cap_usd=journal.account_limits["firm_rules"]["own_daily_cap_usd"],
                                       stop_budget_usd=journal.account_limits["firm_rules"]["stop_budget_usd"])
                result["directions"][direction]["trials"] = {k: trials[k] for k in ("starts", "all", "full_period_starts", "full_period")}
                print(f"[thesis] {direction} trials full-period {trials['full_period_starts']} {trials['full_period']}", flush=True)
        result["pooled"] = {"trades": len(pooled), "sum_r": round(sum(pooled), 4),
                            "avg_r": round(sum(pooled) / len(pooled), 4) if pooled else None,
                            "wins": sum(1 for r in pooled if r > 0),
                            "note": "the two directions are separate account runs; the pool is their trades together"}
    (out / "result.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    print("[thesis-result]", json.dumps({k: result[k] for k in ("engine_events", "entry_events_on_evaluated_bars",
          "entry_events_by_side", "entry_events_stop_status", "entry_events_target_status", "pooled")}), flush=True)


if __name__ == "__main__":
    main()

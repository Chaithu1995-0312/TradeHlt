"""Link CRT decision events on one window to TP2-only multi_tp_walk outcomes, plus a trade parity check.

Usage (repo venv):
  venv\\Scripts\\python.exe userinvestigation\\crt_link\\run_link.py --window data\\binance\\W2026-08-26_to_2026-09-30\\BTCUSDT_M15.csv
      --instrument BTCUSDT --registry v2_htfcrt_btcusd_shadow_2026_10 --out <dir>

* Runs the CRT backtest once (registry scoped with config_scope.registry_version; ACTIVE_VERSION untouched)
  inside research.state_entry.event_link.capture_transitions.
* Walk corpus = the reviewed parent named in the window's .parent.json (so walks run past the window end),
  else the window itself.
* Parity: every TRADE_OPENED is re-walked from its own recorded entry/stop/TP2 and compared with the
  ledger's pnl_rr_raw. Gross R only; no account claim.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from data_ingestion.corpus_store import load as corpus_load  # noqa: E402
from research.bar_pipeline.config_scope import registry_version  # noqa: E402
from research.oracle.labeler import Bar  # noqa: E402
from research.state_entry import event_link as el  # noqa: E402
from runtime import backtest_v2 as bt  # noqa: E402


def utc(x):
    t = pd.Timestamp(x)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def run_backtest(window, instrument, registry, out):
    with registry_version(registry) as resolved:
        if instrument == "XAUUSD":
            instr, pip = bt._resolve_single_instrument(Path(window), instrument)
        else:   # no instrument_specs entry for this symbol: skip only the CLI spec check
            instr, pip = instrument, float(bt.MultiInstrumentRunner.INSTRUMENT_PIP[instrument])
        crt = bt.load_prod_config_from_registry(resolved, instr)
        cfg = bt.BacktestConfig.from_prod_config(instrument=instr, pip_size=pip, crt_config=crt,
                                                 scorer_mode="calibrated", allow_router_crt_config=False,
                                                 strategy_id="")
        if not bt._preflight_dataset(window, cfg.instrument, bt.bt_log):
            raise SystemExit("dataset rejected")
        loader = bt.CandleLoader(window, cfg.instrument)
        bt._validate_htf_clock(cfg, loader.filepath, bt.bt_log)
        runner = bt.BacktestRunner(cfg, csv_path=window, overrides={"crt_link": "capture"})
        events, engines = [], []
        with el.capture_transitions(events, engines):
            metrics = runner.run(loader.stream(), loader.count(), str(out / "backtest"))
    if len(engines) != 1:
        raise SystemExit(f"expected one CRT engine in the run, saw {len(engines)}")
    return resolved, events, metrics.to_dict(), engines[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", required=True)
    ap.add_argument("--instrument", default="XAUUSD")
    ap.add_argument("--registry", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-forward", type=int, default=960, help="walk horizon in bars (960 M15 = 10 days)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)

    sidecar = Path(a.window).with_suffix(".parent.json")
    meta = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
    eval_start = utc(meta["eval_start"]) if meta.get("eval_start") else None
    walk_path = meta.get("derived_from", {}).get("corpus_path") or a.window
    walk_path = str(walk_path if Path(walk_path).is_absolute() else ROOT / walk_path)

    resolved, events, summary, engine = run_backtest(a.window, a.instrument, a.registry, out)

    from config_layer.crt_engine_v2 import Candle
    corpus = corpus_load(walk_path, a.instrument, "M15")
    frame = corpus.frame(parse_dates=["timestamp"]).reset_index(drop=True)
    bars = [Bar(high=float(r.high), low=float(r.low), close=float(r.close), open=float(r.open), index=i)
            for i, r in enumerate(frame.itertuples())]
    candles = [Candle(timestamp=utc(r.timestamp).to_pydatetime(), open=float(r.open), high=float(r.high),
                      low=float(r.low), close=float(r.close), volume=float(r.volume), index=i)
               for i, r in enumerate(frame.itertuples())]
    pos_by_ts = {utc(t): i for i, t in enumerate(frame["timestamp"])}

    in_eval = [e for e in events if eval_start is None or utc(e.timestamp) >= eval_start]
    position = {e.timestamp: pos_by_ts.get(utc(e.timestamp)) for e in in_eval}
    position = {k: v for k, v in position.items() if v is not None}
    rows = el.link_events(in_eval, bars, position, max_forward=a.max_forward,
                          engine=engine, candles=candles)

    # TRADE_OPENED parity: recorded levels re-walked vs the ledger's raw R
    ev_file = next((out / "backtest").rglob("*_events.jsonl"), None)
    ledger = {}
    for f in (out / "backtest").rglob("*_trades.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            ledger[r["trade_id"]] = r
    parity = []
    if ev_file:
        all_events = [json.loads(line) for line in open(ev_file, encoding="utf-8")]
        closed_at = {}   # trade id -> timestamp of its "Trade <id> closed: ..." event
        for e in all_events:
            reason = str(e.get("reason") or "")
            if reason.startswith("Trade ") and " closed" in reason:
                closed_at.setdefault(reason.split()[1], e["timestamp"])
        for e in all_events:
            if e["event"] != "TRADE_OPENED":
                continue
            md = e.get("metadata") or {}
            entry, sl, tp2 = float(e["price"]), float(md["sl"]), float(md["tp2"])
            p = pos_by_ts.get(utc(e["timestamp"]))
            w = el.walk_levels(entry, str(e["direction"]).lower(), sl, abs(tp2 - entry) / abs(entry - sl),
                               bars[p + 1:] if p is not None else [], entry_index=p or 0,
                               max_forward=a.max_forward)
            led = ledger.get(md.get("id"))
            # Engine-position walk: entry ATR + displacement origin from the EXECUTION snapshot
            # the engine produced on this same bar.
            snap = next((s for s in in_eval if s.state == "EXECUTION"
                         and utc(s.timestamp) == utc(e["timestamp"])), None)
            ew = {} if snap is None or p is None else el.walk_engine(
                entry, str(e["direction"]).lower(), sl, abs(tp2 - entry) / abs(entry - sl), engine,
                candles, p, entry_atr=snap.atr_abs, displacement_origin=snap.displacement_origin,
                max_forward=a.max_forward)
            ts_at = lambda n: (None if p is None or n is None or p + int(n) >= len(frame)
                               else str(utc(frame["timestamp"][p + int(n)])))
            row = dict(trade_id=md.get("id"), timestamp=e["timestamp"], direction=e["direction"],
                       entry=entry, sl=sl, tp2=tp2, walk_rr=w.get("rr_gross"),
                       walk_exit=w.get("exit_kind"), walk_bars=w.get("duration_candles"),
                       walk_exit_ts=ts_at(w.get("duration_candles")),
                       eng_rr=ew.get("eng_rr"), eng_exit=ew.get("eng_exit"), eng_status=ew.get("eng_status"),
                       eng_exit_ts=ts_at(ew.get("eng_bars")),
                       engine_exit_ts=str(utc(closed_at[md.get("id")])) if md.get("id") in closed_at else None,
                       in_ledger=led is not None)
            if led is not None:
                # The ledger's pnl_rr_raw divides the RAW price move by the FILL-based risk
                # (risk_denominator_id entry_fill_to_sl__v1). Re-express that same raw move on the
                # raw risk |entry_raw - sl| so both sides share one basis.
                pip = float(bt.MultiInstrumentRunner.INSTRUMENT_PIP[a.instrument])
                raw_risk = abs(float(led["entry_raw"]) - float(led["sl"]))
                row.update(ledger_rr_raw_field=float(led["pnl_rr_raw"]),
                           ledger_rr_on_raw_risk=float(led["pnl_pips_raw"]) * pip / raw_risk,
                           ledger_rr_net=float(led["pnl_rr_net"]), ledger_exit=led.get("exit_reason"),
                           ledger_risk_denominator=led.get("risk_denominator_id"))
                same = lambda rr, ts: (rr is not None and abs(row["ledger_rr_on_raw_risk"] - rr) < 1e-3
                                       and ts == row["engine_exit_ts"])
                row["match_barrier_walk"] = same(w.get("rr_gross"), row["walk_exit_ts"])
                row["match_engine_walk"] = same(ew.get("eng_rr"), row["eng_exit_ts"])
            parity.append(row)

    by = defaultdict(lambda: defaultdict(float))
    for r in rows:
        s = by[r["state"]]
        s["events"] += 1
        s["walked"] += r.get("walk_status") == "WALKED"
        if r.get("walk_status") == "WALKED":
            s["sum_R"] += r["rr_gross"]
            s["tp2"] += r["exit_kind"] == "TP_HIT"
            s["stop"] += r["exit_kind"] == "SL_HIT"
            s["timeout"] += r["exit_kind"] == "TIMEOUT"
            if r.get("eng_rr") is not None:
                s["eng_walked"] += 1
                s["eng_sum_R"] += r["eng_rr"]
                s["eng_exit:" + str(r["eng_exit"])] += 1
            elif r.get("eng_status"):
                s["eng_not_walked:" + r["eng_status"]] += 1
        else:
            s["not_walked:" + r["walk_status"]] += 1
    table = {k: {**v, "mean_R": (v["sum_R"] / v["walked"]) if v["walked"] else None} for k, v in by.items()}

    keys = sorted({k for r in rows for k in r})
    with open(out / "linked_events.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    report = dict(window=a.window, walk_corpus=corpus.path, walk_corpus_sha256=corpus.sha256,
                  instrument=a.instrument, registry=resolved, eval_start=str(eval_start),
                  max_forward=a.max_forward, basis="gross R, TP2 final, SL-first; no cost/account",
                  backtest=dict(total_setups=summary.get("total_setups"),
                                approved_trades=summary.get("approved_trades"),
                                rejection_reasons=summary.get("rejection_reasons")),
                  by_state=table, trade_parity=parity)
    (out / "report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("registry", "backtest", "by_state", "trade_parity")},
                     indent=1, default=str))


if __name__ == "__main__":
    main()

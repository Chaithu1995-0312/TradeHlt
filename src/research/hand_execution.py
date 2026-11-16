"""
hand_execution.py
=================
The hand-execution sheet: what the engine path says to place BY HAND on the active account.

The active account (FundedNext) does not allow automated orders, so nothing here sends an
order. The sheet reads ONE finished backtest_v2 run (the engine path: CRT setup ->
`build_trade` -> journal admission) and reports the trade that run left open, sized and gated
for the account by the shared authorities:

  lots        core.position_sizing.size_trade_lots on AccountRules.max_sl_inr and the stop
              distance plus a full stop's measured round-trip cost (the same call the journal,
              UltronRiskGate and the live hook make)
  firm gates  core.firm_rules.admission (own daily cap, then the overall-loss floor) on the
              account's CURRENT equity and today's closed result, which the caller supplies:
              the backtest cannot know the real account's balance

No price, stop or target is computed here: they are read from the run's TRADE_OPENED event.
A trade is an instruction only when it was admitted, is still open, and opened on the last
bar the run walked; later than that the engine's entry price is no longer on offer.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Optional

_TIMEFRAME_MINUTES = {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 60, "H4": 240, "D1": 1440}
_CLOSE_EVENTS_PREFIX = "TRADE_"
_NOT_A_CLOSE = {"TRADE_OPENED", "TRADE_ADMISSION_REJECTED", "TRADE_BUILD_REJECTED"}


class SheetError(ValueError):
    """The run folder cannot be read as a finished backtest_v2 run."""


def _ts(value: str) -> datetime:
    dt = datetime.fromisoformat(str(value).replace(" ", "T"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def load_run(run_dir: Path) -> dict[str, Any]:
    run_dir = Path(run_dir)
    manifest_path = run_dir / "run_manifest.json"
    if not manifest_path.is_file():
        raise SheetError(f"{run_dir}: no run_manifest.json (not a finished backtest_v2 run)")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    instrument = str(manifest["instrument"])
    events_path = run_dir / f"{instrument}_events.jsonl"
    if not events_path.is_file():
        raise SheetError(f"{run_dir}: no {events_path.name}")
    events = [json.loads(ln) for ln in events_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return {"manifest": manifest, "events": events, "instrument": instrument}


def trade_ledger(events: list[dict]) -> list[dict]:
    """Every TRADE_OPENED of the run with what happened to it: REFUSED (the journal's admission
    rejected it), CLOSED (a later TRADE_* close names its id), else OPEN."""
    trades: list[dict] = []
    by_id: dict[str, dict] = {}
    for e in events:
        kind = e.get("event", "")
        md = e.get("metadata") or {}
        if kind == "TRADE_OPENED":
            t = {"id": md["id"], "opened_at": e["timestamp"], "candle_index": e.get("candle_index"),
                 "direction": e["direction"], "entry": float(e["price"]), "sl": float(md["sl"]),
                 "tp2": float(md["tp2"]), "session": md.get("session_name"),
                 "entry_semantics": md.get("entry_semantics"), "status": "OPEN", "detail": None}
            trades.append(t)
            by_id[t["id"]] = t
        elif kind == "TRADE_ADMISSION_REJECTED" and md.get("id") in by_id:
            by_id[md["id"]].update(status="REFUSED", detail=md.get("admission_reason"))
        elif kind.startswith(_CLOSE_EVENTS_PREFIX) and kind not in _NOT_A_CLOSE:
            reason = str(e.get("reason") or "")
            for tid, t in by_id.items():
                if t["status"] == "OPEN" and f"Trade {tid} " in reason + " ":
                    t.update(status="CLOSED", detail=kind, closed_at=e["timestamp"])
    return trades


def _last_state(events: list[dict]) -> Optional[dict]:
    for e in reversed(events):
        if e.get("event") == "STATE_TRANSITION" and e.get("state_to"):
            return {"state": e["state_to"], "since": e["timestamp"], "reason": e.get("reason")}
    return None


def size_for_account(config: Mapping, instrument: str, entry: float, sl: float) -> dict:
    """Lots for the active account on this stop, by the shared sizing bridge."""
    from core.position_sizing import (AccountRules, instrument_spec, size_trade_lots,
                                      stop_round_trip_cost_per_unit)
    cm = config["capital_management"]
    rules = AccountRules.from_capital_management(cm, consumer="hand_execution")
    rate = float(cm["usd_to_inr_rate"])
    specs = config.get("instrument_specs")
    spec = instrument_spec(specs, instrument, consumer="hand_execution")
    stop_cost = stop_round_trip_cost_per_unit(specs, instrument, consumer="hand_execution",
                                              price=max(entry, sl)) or 0.0
    distance = abs(entry - sl)
    lots, reason = size_trade_lots(rules.max_sl_inr, rate, distance + stop_cost,
                                   float(spec["contract_size"]), float(spec["lot_step"]),
                                   float(spec["lot_min"]), float(spec["lot_max"]))
    contract = float(spec["contract_size"])
    return {"account_id": rules.account_id, "stop_budget_usd": rules.max_sl_inr / rate,
            "stop_distance": distance, "stop_cost_per_unit": stop_cost, "lots": lots,
            "size_reason": reason, "contract_size": contract,
            "loss_at_stop_usd": (None if lots is None else (distance + stop_cost) * contract * lots)}


def firm_check(config: Mapping, *, now: datetime, equity_usd: Optional[float],
               closed_today_usd: Optional[float]) -> dict:
    """core.firm_rules.admission on the real account's state. Without the two inputs the gates
    are reported as not checked (never as passed)."""
    from core.firm_rules import account_limits_usd, admission
    lim = account_limits_usd(config["capital_management"], config["ultron_risk_gate"], consumer="hand_execution")
    if lim is None:
        return {"checked": False, "why": "the active account declares no firm rules"}
    firm = lim["firm"]
    base = {"firm": firm.firm, "program": firm.program, "own_daily_cap_usd": lim["own_daily_cap_usd"],
            "stop_budget_usd": lim["stop_budget_usd"], "automated_orders_allowed": firm.automated_orders_allowed}
    if equity_usd is None or closed_today_usd is None:
        return {**base, "checked": False,
                "why": "current equity and today's closed result were not given (--equity-usd, --closed-today-usd)"}
    if not (math.isfinite(equity_usd) and math.isfinite(closed_today_usd)):
        raise ValueError("equity and today's closed result must be finite numbers")
    # The account's history as two closed results: everything before today, then today.
    before = float(equity_usd) - firm.initial_balance_usd - float(closed_today_usd)
    earlier = now - timedelta(days=7)
    trades = [(earlier, earlier, before), (now, now, float(closed_today_usd))]
    reason, measured = admission(firm, now=now, trades=trades, floating_usd=0.0,
                                 stop_budget_usd=lim["stop_budget_usd"],
                                 own_daily_cap_usd=lim["own_daily_cap_usd"])
    return {**base, "checked": True, "allowed": reason is None, "refusal": reason, "measured": measured}


def build_sheet(run_dir: Path, config: Mapping, *, now: Optional[datetime] = None,
                equity_usd: Optional[float] = None, closed_today_usd: Optional[float] = None) -> dict:
    run = load_run(run_dir)
    manifest, events, instrument = run["manifest"], run["events"], run["instrument"]
    now = now or datetime.now(timezone.utc)
    last_bar = _ts(manifest["corpus"]["end"])
    minutes = _TIMEFRAME_MINUTES.get(str(manifest.get("timeframe")))
    if minutes is None:
        raise SheetError(f"unknown timeframe {manifest.get('timeframe')!r}")
    bar = timedelta(minutes=minutes)
    ledger = trade_ledger(events)
    open_trades = [t for t in ledger if t["status"] == "OPEN"]
    trade = open_trades[-1] if open_trades else None

    sheet: dict[str, Any] = {
        "schema": "hand_execution_sheet.v1",
        "generated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run": {"run_id": manifest.get("run_id"), "dir": str(Path(run_dir)),
                "config_version": (manifest.get("fingerprint") or {}).get("config_version"),
                "provenance": manifest.get("provenance")},
        "instrument": instrument, "timeframe": manifest.get("timeframe"),
        "data": {"last_bar_utc": last_bar.strftime("%Y-%m-%d %H:%M"),
                 "last_bar_closed_utc": (last_bar + bar).strftime("%Y-%m-%d %H:%M"),
                 "bars_behind_now": max(0, int((now - (last_bar + bar)) / bar))},
        "engine_state": _last_state(events),
        "trades_in_run": {s: sum(1 for t in ledger if t["status"] == s) for s in ("OPEN", "CLOSED", "REFUSED")},
        "firm": firm_check(config, now=now, equity_usd=equity_usd, closed_today_usd=closed_today_usd),
        "instruction": None, "action": "NO_TRADE", "why": None,
    }
    if trade is None:
        sheet["why"] = "the run left no admitted open trade"
        return sheet

    bars_running = int((last_bar - _ts(trade["opened_at"])) / bar)
    sizing = size_for_account(config, instrument, trade["entry"], trade["sl"])
    risk = abs(trade["entry"] - trade["sl"])
    sheet["instruction"] = {
        "trade_id": trade["id"], "direction": trade["direction"],
        "entry_reference": trade["entry"], "entry_basis": f"close of the {trade['opened_at']} bar "
        f"({trade['entry_semantics']})", "stop": trade["sl"], "target_tp2": trade["tp2"],
        "reward_to_risk": (abs(trade["tp2"] - trade["entry"]) / risk) if risk > 0 else None,
        "bars_running": bars_running, **sizing,
    }
    if bars_running > 0:
        sheet["action"], sheet["why"] = "NO_TRADE", (
            f"the trade opened {bars_running} bar(s) before the run's last bar: the engine's entry "
            "price is no longer on offer")
    elif sheet["data"]["bars_behind_now"] > 0:
        sheet["action"], sheet["why"] = "NO_TRADE", (
            f"the run's data ends {sheet['data']['bars_behind_now']} closed bar(s) before now")
    elif sizing["lots"] is None:
        sheet["action"], sheet["why"] = "NO_TRADE", f"size refused: {sizing['size_reason']}"
    elif sheet["firm"].get("checked") and not sheet["firm"]["allowed"]:
        sheet["action"], sheet["why"] = "NO_TRADE", f"firm gate refused: {sheet['firm']['refusal']}"
    elif not sheet["firm"].get("checked"):
        sheet["action"], sheet["why"] = "PLACE_IF_GATES_PASS", sheet["firm"]["why"]
    else:
        sheet["action"], sheet["why"] = "PLACE_BY_HAND", "admitted, open on the last closed bar, sized, gates passed"
    return sheet


def render_markdown(sheet: Mapping) -> str:
    """The sheet as text a person reads before placing the order."""
    d, firm, ins = sheet["data"], sheet["firm"], sheet["instruction"]
    lines = [f"# Hand-execution sheet — {sheet['instrument']} {sheet['timeframe']}", "",
             f"**Action: {sheet['action']}** — {sheet['why']}", "",
             f"- Generated: {sheet['generated_at_utc']}",
             f"- Run: {sheet['run']['run_id']} on {sheet['run']['config_version']}",
             f"- Last bar walked: {d['last_bar_utc']} UTC (closed {d['last_bar_closed_utc']}); "
             f"{d['bars_behind_now']} closed bar(s) behind now",
             f"- Trades in this run: {sheet['trades_in_run']}"]
    st = sheet["engine_state"]
    if st:
        lines.append(f"- Engine state at the last bar: {st['state']} since {st['since']} ({st['reason']})")
    if ins:
        lines += ["", "## Order", "",
                  f"- {ins['direction']} {sheet['instrument']}, trade {ins['trade_id']}",
                  f"- Entry reference: {ins['entry_reference']:.2f} ({ins['entry_basis']})",
                  f"- Stop: {ins['stop']:.2f}",
                  f"- Target (TP2, whole position): {ins['target_tp2']:.2f}",
                  f"- Reward to risk at the reference: {ins['reward_to_risk']:.2f}",
                  f"- Lots: {ins['lots']} (account {ins['account_id']}, stop budget "
                  f"${ins['stop_budget_usd']:.2f}, stop distance {ins['stop_distance']:.2f} + "
                  f"cost {ins['stop_cost_per_unit']:.2f} per unit)"]
        if ins["loss_at_stop_usd"] is not None:
            lines.append(f"- Loss if the stop fills: ${ins['loss_at_stop_usd']:.2f}")
    lines += ["", "## Firm gates", ""]
    if firm.get("checked"):
        m = firm["measured"]
        lines += [f"- {'PASS' if firm['allowed'] else 'REFUSED: ' + str(firm['refusal'])}",
                  f"- Firm day {m['firm_day']}: closed today ${m['closed_today_usd']:.2f}; after one more stop "
                  f"${m['worst_day_after_stop_usd']:.2f} against the own cap -${firm['own_daily_cap_usd']:.2f}",
                  f"- Equity ${m['equity_usd']:.2f}; after one more stop ${m['equity_after_stop_usd']:.2f} "
                  f"against the floor ${m['max_loss_floor_usd']:.2f}"]
    else:
        lines.append(f"- NOT CHECKED: {firm.get('why')}")
    if firm.get("automated_orders_allowed") is False:
        lines.append("- This account does not allow automated orders: place and manage the order by hand.")
    return "\n".join(lines) + "\n"

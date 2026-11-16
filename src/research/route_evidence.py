"""Per-trade and per-refusal evidence rows for the research route, and the risk summary read from them
(EPIC-87 / STORY-87.6 and STORY-87.9).

One JSON line per booked trade and per account refusal, written beside each report as `evidence.jsonl`.
Each row carries: the trial it belongs to, the bars it was calculated on (decision / fill / exit, with the
timeframe and clock), the prices and the stop actually booked, the money (gross and net R, tax, INR), and what
the Account gate measured and decided when the trade was admitted or refused.

Rules:
- a quantity the report does not hold is `null` and named in `missing`; it is never filled with a zero;
- a non-finite number becomes `null` (JSON has no NaN) and is also named in `missing`;
- the summary is information only: it states no economic claim and proposes no rule (CLAUDE.md 6.5).
"""
from __future__ import annotations

import json
import math
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path

SCHEMA = "route_evidence_v1"
EVIDENCE_NAME = "evidence.jsonl"

_TRADE_FIELDS = (
    "trade_id", "exit_reason", "entry_price_raw", "sl_price", "tp2_price", "strategy_stop_price", "effective_stop_price",
    "position_size", "pnl_rr_raw", "pnl_rr_net", "pnl_rr_after_tax", "pnl_inr_pre_tax", "tax_inr", "pnl_inr_net",
    "admission_net_inr", "slippage_pips", "spread_pips", "commission_pips", "nights_held", "carry_status",
    "cost_basis", "capital_before", "capital_after", "reconciliation_status", "fill_model_id", "gapped_stop",
)
_REQUIRED = {"schema", "kind", "execution_id", "trial", "bar_time", "account_admission", "missing"}


class EvidenceError(ValueError):
    """An evidence row that is malformed or disagrees with its report."""


def _clean(row: dict, fields) -> tuple[dict, list]:
    out, missing = {}, []
    for name in fields:
        value = row.get(name)
        if value is None or (isinstance(value, float) and not math.isfinite(value)):
            out[name] = None
            missing.append(name)
        else:
            out[name] = value
    return out, missing


def _stamp(value):
    return value.isoformat(sep=" ") if isinstance(value, datetime) else value


def _trial(report: dict) -> dict:
    selection = report["selection"]
    evaluation = report["evaluation"]
    return {"instrument": report.get("instrument") or selection["instrument"], "direction": selection["direction"],
            "strategy_id": selection["strategy_id"], "fm_id": selection.get("fm_id"),
            "timeframe": evaluation["timeframe"], "method": selection.get("method"),
            "validation": report.get("validation"), "report_status": report["status"],
            "clock_id": evaluation.get("clock_id"),
            "projection": evaluation.get("projection"), "corpus_sha256": report["source"]["sha256"],
            "config_version": report["config"].get("version"), "config_sha256": report["config"].get("sha256")}


def trade_row(report: dict, trade: dict) -> dict:
    values, missing = _clean(trade, _TRADE_FIELDS)
    bars = trade["bar_time"]
    stop_widened = (values["effective_stop_price"] is not None and values["strategy_stop_price"] is not None
                    and values["effective_stop_price"] != values["strategy_stop_price"])
    return {"schema": SCHEMA, "kind": "trade", "execution_id": report["execution_id"], "trial": _trial(report),
            "bar_time": bars, "holding_bars": bars["exit_bar"]["position"] - bars["decision_bar"]["position"],
            "opened_at": _stamp(trade.get("opened_at")), "closed_at": _stamp(trade.get("closed_at")),
            **values, "stop_widened_by_risk_floor": stop_widened,
            "account_admission": trade["account_admission"], "account_limits": report["account_limits"],
            "missing": missing}


def refusal_row(report: dict, rejection: dict) -> dict:
    return {"schema": SCHEMA, "kind": "refusal", "execution_id": report["execution_id"], "trial": _trial(report),
            "bar_time": rejection["bar_time"], "reason": rejection["reason"],
            "timestamp": _stamp(rejection.get("timestamp")),
            "account_admission": rejection.get("account_admission"), "account_limits": report["account_limits"],
            "missing": [] if rejection.get("account_admission") is not None else ["account_admission"]}


def controls_row(report: dict) -> dict:
    """The cell's matched controls (STORY-87.11) as one row, so the summary and the evidence file carry them."""
    return {"schema": SCHEMA, "kind": "controls", "execution_id": report["execution_id"], "trial": _trial(report),
            "controls": report["controls"], "account_limits": report["account_limits"], "missing": []}


def rows_for(report: dict) -> list:
    """Evidence rows of one route report: trades first, then refusals, each in booking order.

    The report's status (COMPLETED / INCOMPLETE_*) is recorded in every row's trial, so an incomplete study
    cannot be read as a complete one. A scanner-attribution report has no booked trades and is refused."""
    if "account_limits" not in report or "bar_time" not in report:
        raise EvidenceError("report carries no account limits / bar-time record (not an account-booked study)")
    rows = [trade_row(report, t) for t in report["trades"]] + [refusal_row(report, r) for r in report["rejections"]]
    if report.get("controls") is not None:
        rows.append(controls_row(report))
    for row in rows:
        validate_row(row)
    if sum(r["kind"] == "trade" for r in rows) != len(report["trades"]):
        raise EvidenceError("evidence row count disagrees with the report's trades")
    return rows


def validate_row(row: dict) -> None:
    if row.get("kind") == "controls":
        absent = sorted({"schema", "kind", "execution_id", "trial", "controls", "missing"} - set(row))
        if absent or row["schema"] != SCHEMA or not isinstance(row["controls"], dict) or "status" not in row["controls"]:
            raise EvidenceError(f"controls row is malformed (missing {absent})")
        return
    absent = sorted(_REQUIRED - set(row))
    if absent:
        raise EvidenceError(f"evidence row missing {absent}")
    if row["schema"] != SCHEMA or row["kind"] not in ("trade", "refusal"):
        raise EvidenceError(f"evidence row has an unknown schema/kind: {row['schema']!r}/{row['kind']!r}")
    bars = row["bar_time"]
    if not {"timeframe", "decision_bar"} <= set(bars) or not {"bar_open_utc", "bar_close_utc"} <= set(bars["decision_bar"]):
        raise EvidenceError("evidence row has no complete decision-bar record")
    if row["trial"]["timeframe"] != bars["timeframe"]:
        raise EvidenceError(f"row timeframe {bars['timeframe']!r} disagrees with its trial {row['trial']['timeframe']!r}")


def write_evidence(folder, report: dict) -> Path:
    """Write `evidence.jsonl` atomically (a retried job replaces its own half-finished file, never another's)."""
    rows = rows_for(report)
    path = Path(folder) / EVIDENCE_NAME
    text = "".join(json.dumps(row, sort_keys=True, allow_nan=False, default=str) + "\n" for row in rows)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(path)
    return path


def read_evidence(path) -> list:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        validate_row(row)
    return rows


# --- STORY-87.9: risk summary (information only) -------------------------------------------------------------

def _day(stamp) -> str:
    return str(stamp)[:10]


def longest_losing_streak(net_r_in_time_order) -> int:
    best = run = 0
    for value in net_r_in_time_order:
        run = run + 1 if value < 0 else 0
        best = max(best, run)
    return best


def risk_summary(rows: list) -> dict:
    """Per (instrument, direction, strategy, timeframe) risk figures from evidence rows.

    Reports which account constraint refused entries and how often, the longest losing streak, the worst daily
    loss booked and the days on which the daily cap stopped trading. Nothing here is a rule or a claim."""
    groups: dict = {}
    for row in rows:
        validate_row(row)
        t = row["trial"]
        groups.setdefault((t["instrument"], t["direction"], t["strategy_id"], t["timeframe"]), []).append(row)
    out = []
    for (instrument, direction, strategy, timeframe), group in sorted(groups.items()):
        trades = sorted((r for r in group if r["kind"] == "trade"), key=lambda r: r["closed_at"] or "")
        refusals = [r for r in group if r["kind"] == "refusal"]
        limits = group[0]["account_limits"]
        capital = limits["capital_inr"]
        daily: Counter = Counter()
        for r in trades:
            if r["pnl_inr_pre_tax"] is not None and r["pnl_inr_pre_tax"] < 0 and r["closed_at"]:
                daily[_day(r["closed_at"])] += -r["pnl_inr_pre_tax"]
        daily_pct = {day: loss / capital * 100.0 for day, loss in daily.items()}
        net_r = [r["pnl_rr_net"] for r in trades if r["pnl_rr_net"] is not None]
        stops = [abs(r["entry_price_raw"] - r["effective_stop_price"]) / r["entry_price_raw"] * 100.0
                 for r in trades if r["entry_price_raw"] and r["effective_stop_price"] is not None]
        out.append({
            "instrument": instrument, "direction": direction, "strategy_id": strategy, "timeframe": timeframe,
            "account_id": limits["account_id"], "trades": len(trades), "refusals": len(refusals),
            "refusals_by_reason": dict(Counter(r["reason"] for r in refusals)),
            "refused_by_account_gate": sum(r["reason"] in ("daily_loss_limit", "next_trade_loss_limit", "over_exposure") for r in refusals),
            "days_stopped_by_daily_cap": len({_day(r["timestamp"]) for r in refusals
                                            if r["reason"] in ("daily_loss_limit", "next_trade_loss_limit")}),
            "max_daily_loss_pct_booked": max(daily_pct.values(), default=0.0),
            # The gate refuses a trade only once the day's booked loss has REACHED the cap (UltronRiskGate check 4),
            # so the trade that crosses it is admitted: a day can end above the cap by up to one full stop, unless the
            # study's next-trade-loss look-ahead was on (then only a gap through a stop can do it).
            "days_booked_over_cap": sum(pct > limits["max_daily_loss_pct"] * (1 + 1e-9) for pct in daily_pct.values()),
            "daily_loss_cap_pct": limits["max_daily_loss_pct"],
            "longest_losing_streak": longest_losing_streak(net_r),
            "stops_widened_by_risk_floor": sum(bool(r["stop_widened_by_risk_floor"]) for r in trades),
            "stop_distance_pct": ({"min": min(stops), "median": sorted(stops)[len(stops) // 2], "max": max(stops)} if stops else None),
            "rows_with_missing_fields": sum(bool(r["missing"]) for r in group),
            # Matched controls (STORY-87.11): absent (None) when the study carried none, never a made-up zero.
            "controls": next((r["controls"] for r in group if r["kind"] == "controls"), None),
        })
    return {"schema": "route_risk_summary_v1", "authority": "information only; no rule, sizing or config proposal",
            "economic_claims_allowed": False, "groups": out}

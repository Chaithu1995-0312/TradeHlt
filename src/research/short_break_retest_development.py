"""Exposed-development CLI for frozen SBR v1. Forward execution intentionally unavailable."""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import subprocess

from data_ingestion.corpus_gate import admit_corpus
from data_ingestion.ohlcv_schema import require_reviewed_clock
from research.short_break_retest import frozen_package, replay, sha256
from runtime.backtest_v2 import CandleLoader

SOURCES = (
    "src/research/short_break_retest.py",
    "src/research/short_break_retest_development.py",
    "src/features/parent_candle.py",
    "src/features/calendar_periods.py",
    "src/features/candle_math.py",
    "src/config_layer/crt_engine_v2.py",
    "src/config_layer/reviewed_lifecycle.py",
    "src/core/execution_costs.py",
    "src/core/position_sizing.py",
    "src/runtime/backtest_v2.py",
    "src/data_ingestion/corpus_gate.py",
    "src/data_ingestion/dataset_registry.py",
    "src/data_ingestion/dataset_integrity.py",
    "src/data_ingestion/ohlcv_schema.py",
    "src/data_ingestion/clock_registry.py",
)


def source_hashes(root):
    return {name: hashlib.sha256((Path(root) / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for name in SOURCES}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     default=str).encode()).hexdigest()


def drawdown(values, initial):
    peak = initial
    worst = 0.
    for value in values:
        peak = max(peak, value)
        worst = max(worst, (peak-value)/peak if peak > 0 else 0)
    return worst


def metrics(result):
    trades = result["trades"]
    wins = [t for t in trades if t["net_inr"] > 0]
    loss = -sum(t["net_inr"] for t in trades if t["net_inr"] < 0)
    n = len(trades)
    return dict(fills=n,
        candidates=sum(x["event"] == "CANDIDATE" for x in result["audit"]),
        orders=sum(x["event"] == "ORDER" for x in result["audit"]),
        distinct_entry_days=len({t["decision_available_at"][:10] for t in trades}),
        net_inr=sum(t["net_inr"] for t in trades),
        net_without_swap_credit_inr=sum(t["net_without_swap_credit_inr"] for t in trades),
        gross_inr=sum(t["gross_inr"] for t in trades),
        commission_inr=sum(t["commission_inr"] for t in trades),
        carry_inr=sum(t["carry_inr"] for t in trades),
        mean_net_r=sum(t["net_r"] for t in trades)/n if n else None,
        profit_factor=sum(t["net_inr"] for t in wins)/loss if loss else None,
        hit_rate=len(wins)/n if n else None,
        duration_basis="intrabar exits carry bar-open labels; exact intrabar execution time UNKNOWN",
        mean_duration_minutes=sum((datetime.fromisoformat(t["exit_at"]) -
            datetime.fromisoformat(t["entry_at"])).total_seconds()/60 for t in trades)/n if n else None,
        mean_risk_utilization=sum(t["planned_exposure_inr"]/t["risk_budget_inr"]
                                 for t in trades)/n if n else None,
        realized_drawdown=drawdown([t["capital_after"] for t in trades], result["capital_start"]),
        marked_close_drawdown=drawdown([x["marked"] for x in result["equity"]], result["capital_start"]),
        gap_budget_overruns=sum(t["gap_budget_excess"] for t in trades),
        unresolved=int(result["unresolved"] is not None),
        unfilled=int(result["unfilled"] is not None),
        insolvency=result["capital_end"] <= 0,
        equity_basis="M15 close liquidation-cost marks; intrabar equity drawdown UNKNOWN")


def audit_cash(result, spec):
    """Independent ledger re-derivation, not a stored outcome label."""
    capital = result["capital_start"]
    k = spec["risk"]["contract_size"] * spec["risk"]["usd_inr"]
    for trade in result["trades"]:
        cash = ((trade["entry"]-trade["exit_fill"]-trade["commission_price"]
                 + trade["carry_price"]) * trade["lots"] * k)
        if abs(cash-trade["net_inr"]) > 1e-7:
            raise ArithmeticError("cashflow re-derivation mismatch")
        if trade["planned_exposure_inr"] > trade["risk_budget_inr"]+1e-7:
            raise ArithmeticError("ordinary risk budget breach")
        if datetime.fromisoformat(trade["entry_at"]) < datetime.fromisoformat(trade["decision_available_at"]):
            raise ArithmeticError("entry predates signal availability")
        capital += cash
    if abs(capital-result["capital_end"]) > 1e-7:
        raise ArithmeticError("capital reconciliation mismatch")
    return True


def validate_binding(root, binding):
    expected = source_hashes(root)
    if binding["source_sha256"] != expected:
        raise ValueError("executable source binding drift; new binding required before run")
    spec, _ = frozen_package(root)
    pins = {"freeze_sha256": "freeze.json", "specification_sha256": "specification.json",
            "validation_plan_sha256": "validation-plan.json"}
    for key, name in pins.items():
        if binding[key] != sha256(Path(root) / "docs/research/short-break-retest-v1" / name):
            raise ValueError("preregistration binding drift: " + key)
    if (binding["strategy_id"] != spec["strategy_id"] or binding["semantic_id"] != "SEM-040"
            or binding["concept_id"] != "DEX-10" or binding["pipeline"] != "research_custom"):
        raise ValueError("pipeline/strategy identity drift")
    if binding["scope"] != "EXPOSED_DEVELOPMENT_ONLY" or binding["forward_execution_enabled"]:
        raise ValueError("forward execution is not sealed/available")
    if binding["economic_claims_allowed"]:
        raise ValueError("development binding cannot authorize economic claims")


def run_development(root, output):
    root, output = Path(root), Path(output)
    spec, plan = frozen_package(root)
    binding_path = root / "configs/research/short_break_retest_v1.executable-binding.json"
    binding = json.loads(binding_path.read_text(encoding="utf-8"))
    validate_binding(root, binding)
    declared = plan["development"]
    path = root / declared["corpus"]
    # This entry point accepts neither dates nor a replacement corpus. Reserved data unread.
    if sha256(path) != declared["sha256"]:
        raise ValueError("declared development corpus hash drift")
    clock = require_reviewed_clock(path)
    admission = admit_corpus(path, "XAUUSD", enforce=True, write_report=False)
    if not admission.bound or Path(admission.filepath).resolve() != path.resolve():
        raise ValueError("unbound or substituted development corpus")
    if admission.dataset_id != binding["dataset_id"]:
        raise ValueError("development dataset identity drift")
    bars = list(CandleLoader(str(path), "XAUUSD").stream())
    start = datetime.fromisoformat(declared["start"])
    end = datetime.fromisoformat(declared["end_exclusive"])
    if any(c.timestamp >= end for c in bars):
        raise ValueError("development file extends beyond declared exposed window")
    if output.exists() and any(output.iterdir()):
        raise ValueError("output must be a fresh directory; evidence is append-only")
    output.mkdir(parents=True, exist_ok=True)
    print(json.dumps(dict(corpus=str(path), rows=len(bars),
                          first=bars[0].timestamp.isoformat(), last=bars[-1].timestamp.isoformat(),
                          dataset_id=admission.dataset_id), sort_keys=True), flush=True)
    summary = dict(status="DEVELOPMENT_ONLY_NO_EDGE_CLAIM",
        frozen_prereg="docs/research/short-break-retest-v1/freeze.json",
        freeze_sha256=sha256(root / "docs/research/short-break-retest-v1/freeze.json"),
        binding_sha256=sha256(binding_path), source_sha256=source_hashes(root),
        source_parent_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip(),
        clock=clock.to_json(), corpus_admission=admission.report,
        corpus=declared, rows=len(bars),
        scored_rows=sum(start <= b.timestamp < end for b in bars),
        warmup_rows=200, run_cells=[], repeats=[], failures=[],
        trust=dict(mt00="UNRUN", mt01="UNRUN", economic_claims_allowed=False),
        forward_data="NOT_READ", inference="No forward inference from exposed development")
    accounts = {a["id"]: a for a in spec["risk"]["accounts"]}
    results = {}
    jobs = [(a["id"], c["id"], account) for a in plan["arms"]
            for c in plan["cost_scenarios"] for account in plan["account_ids"]]
    jobs += [tuple(item.split()) for item in plan["repeat"]]
    for i, (arm, cost_id, account_id) in enumerate(jobs):
        key = " ".join((arm,cost_id,account_id))
        filename = f"{i:02d}_{arm}_{cost_id}_{account_id}.json"
        attempt = dict(key=key, file=filename, repeat=i >= plan["cell_count_per_window"])
        try:
            scenario = next(c for c in plan["cost_scenarios"] if c["id"] == cost_id)
            result = replay(bars, spec, scenario, accounts[account_id], arm,
                            start, end, end+timedelta(days=5))
            audit_cash(result, spec)
            digest = fingerprint(result)
            payload = deepcopy(result)
            payload["metrics"] = metrics(result)
            payload["fingerprint"] = digest
            (output / filename).write_bytes((json.dumps(payload,indent=2,default=str)+"\n").encode())
            attempt.update(status="PASS_EXECUTION_ACCOUNTING", fingerprint=digest,
                           metrics=payload["metrics"],
                           trades=result["trades"], audit=result["audit"],
                           unresolved=result["unresolved"], unfilled=result["unfilled"])
            if attempt["repeat"]:
                attempt["identical"] = results[key] == digest
                if not attempt["identical"]:
                    raise ArithmeticError("repeat differs")
                summary["repeats"].append(attempt)
            else:
                results[key] = digest
                summary["run_cells"].append(attempt)
            print(key, payload["metrics"]["fills"], round(payload["metrics"]["net_inr"],2),flush=True)
        except Exception as exc:
            attempt.update(status="FAILED", error=repr(exc))
            summary["failures"].append(attempt)
            # Retain all attempts and continue independent cells.
    summary["complete_development_grid"] = (
        len(summary["run_cells"]) == plan["cell_count_per_window"]
        and len(summary["repeats"]) == len(plan["repeat"])
        and not summary["failures"])
    (output / "summary.json").write_bytes((json.dumps(summary,indent=2,default=str)+"\n").encode())
    if not summary["complete_development_grid"]:
        raise RuntimeError("development grid incomplete; see all failed attempts in summary.json")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run_development(Path(__file__).resolve().parents[2], args.output)


if __name__ == "__main__":
    main()

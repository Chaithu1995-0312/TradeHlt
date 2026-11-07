"""Adapter: research-route evidence rows -> TradeTraceRecord (EPIC-87 / STORY-87.6).

`writer.read_run` reads backtest run directories (manifest + trades CSV + events). The research route writes a
different artifact, `evidence.jsonl` beside `report.json` (see `research.route_evidence`). This module maps those
trade rows into the same closed record without changing the record's schema.

Rules (same as the rest of this package):
- read-only; the source files are never modified, and an output file is never overwritten;
- a quantity the evidence row does not hold stays null and is named in `missing`; nothing is derived locally;
- a name is mapped only where the meaning is the same. `position_size` is not called lots, `pnl_rr_net` is not
  re-based into `r_multiple`, `pnl_inr_pre_tax` is not called gross. The full source row stays verbatim in
  `source_row_json`;
- the bar-time record (timeframe, clock, decision / fill / exit bars) and the Account gate verdict have no typed
  field in schema 1.0.0, so they are carried in `measurement_basis_json` and `checks_json`. Adding typed fields
  would be a schema bump (SCHEMA_EVOLUTION_CONTRACT) and was not done here.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from research.route_evidence import EVIDENCE_NAME, read_evidence

from .record import FieldEvidence, TradeTraceRecord

# trace field -> (evidence-row key, unit). Only same-meaning pairs.
_FLOAT_FIELDS = {
    "entry_raw": ("entry_price_raw", "price"),
    "sl_price": ("sl_price", "price"),
    "tp2_price": ("tp2_price", "price"),
    "capital_base_inr": (None, "INR"),            # taken from the declared account limits, below
    "pnl_net_inr": ("pnl_inr_pre_tax", "INR"),    # cost-netted, before tax (backtest_v2 pnl_inr_pre_tax)
    "tax_inr": ("tax_inr", "INR"),
    "pnl_after_tax_inr": ("pnl_inr_net", "INR"),  # pre_tax - tax (backtest_v2:1776)
}
# Not recorded by the route, so null and named: they are never rebuilt from other columns here.
_UNRECORDED = ("entry_fill", "tp1_price", "risk_distance", "rr_tp1", "rr_tp2", "trade_allocation_inr",
               "risk_capital_inr", "lots", "lot_step", "contract_size", "round_trip_cost_inr", "exit_fill",
               "partial_fill", "pnl_gross_inr", "r_multiple")
_UNIT = {"entry_fill": "price", "tp1_price": "price", "risk_distance": "price", "rr_tp1": "ratio", "rr_tp2": "ratio",
         "trade_allocation_inr": "INR", "risk_capital_inr": "INR", "lots": "lots", "lot_step": "lots",
         "contract_size": "instrument_units/lot", "round_trip_cost_inr": "INR", "exit_fill": "price",
         "partial_fill": "price", "pnl_gross_inr": "INR", "r_multiple": "R"}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(value) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False, default=str)


def read_route_execution(execution_dir) -> tuple:
    """Build one immutable record per booked trade of a research-route execution folder.

    Refusals and the controls row are not trades and are not exported. Raises ValueError on a folder that holds no
    evidence file or whose rows disagree with each other about the execution."""
    root = Path(execution_dir).resolve()
    evidence_path = root / EVIDENCE_NAME
    if not evidence_path.is_file():
        raise ValueError(f"no {EVIDENCE_NAME} in {root}")
    rows = read_evidence(evidence_path)
    execution_ids = {r["execution_id"] for r in rows}
    if len(execution_ids) != 1:
        raise ValueError(f"evidence rows belong to {len(execution_ids)} executions, expected 1")
    (run_id,) = execution_ids
    digests = [(str(evidence_path), _sha256(evidence_path))]
    report_path = root / "report.json"
    if report_path.is_file():
        digests.append((str(report_path), _sha256(report_path)))
    records, seen = [], set()
    for row in rows:
        if row["kind"] != "trade":
            continue
        trade_id = row.get("trade_id")
        if not trade_id or trade_id in seen:
            raise ValueError("missing or duplicate trade_id")
        seen.add(trade_id)
        trial, limits = row["trial"], row["account_limits"]
        values, evidence, missing = {}, [], []
        for name, (key, unit) in _FLOAT_FIELDS.items():
            value = limits.get("capital_inr") if key is None else row.get(key)
            values[name] = None if value is None else float(value)
            source = "account_limits:capital_inr" if key is None else f"evidence:{key}"
            if values[name] is None:
                missing.append(name)
            evidence.append(FieldEvidence(name, unit, source, "NEEDS_ID",
                                          "UNAVAILABLE" if values[name] is None else "REPORTED"))
        for name in _UNRECORDED:
            values[name] = None
            missing.append(name)
            evidence.append(FieldEvidence(name, _UNIT[name], "not recorded by the research route", "NEEDS_ID", "UNAVAILABLE"))
        text = {"account_id": limits.get("account_id"), "direction": trial.get("direction"),
                "exit_reason": row.get("exit_reason"), "entry_semantics": row["bar_time"].get("fill_bar", {}).get("fill_at"),
                "sl_anchor": None, "intent": None, "tp2_policy": None}
        for name, value in text.items():
            values[name] = value or None
            if values[name] is None:
                missing.append(name)
        admission = row.get("account_admission")
        checks = {"net_target": {"status": "UNAVAILABLE", "reason": "not recorded in source artifacts"},
                  "min_rr": {"status": "UNAVAILABLE", "reason": "not recorded in source artifacts"},
                  "daily_stop": ({"status": "UNAVAILABLE", "reason": "no account_admission in the evidence row"}
                                 if admission is None else {"status": "REPORTED", "admission": admission,
                                                            "limits": limits, "source": "evidence:account_admission"})}
        basis = {"bar_time": row["bar_time"], "holding_bars": row["holding_bars"], "trial": trial,
                 "cost_basis": row.get("cost_basis"), "carry_status": row.get("carry_status"),
                 "nights_held": row.get("nights_held"),
                 "pnl_net_inr": "pnl_inr_pre_tax: cost-netted, before tax",
                 "pnl_after_tax_inr": "pnl_inr_net: pnl_inr_pre_tax minus tax_inr",
                 "r_multiple": "not set: the route's net R (pnl_rr_net) is kept in source_row_json, not re-based here"}
        records.append(TradeTraceRecord(
            trade_id=str(trade_id), run_id=run_id, instrument=trial["instrument"],
            source_row_json=_json(row), source_events_json="[]", config_context_json=_json(
                {"config_version": trial.get("config_version"), "config_sha256": trial.get("config_sha256")}),
            config_binding="UNAVAILABLE", measurement_basis_json=_json(basis),
            source_manifest_json=_json({"execution_id": run_id, "source": "research.route_evidence", "schema": row["schema"]}),
            checks_json=_json(checks), source_digests=tuple(digests), evidence=tuple(evidence),
            missing=tuple(missing), identity_status="UNVERIFIED", **values))
    return tuple(records)


def write_route_trace(execution_dir, output_path) -> tuple:
    """Validate every row first, then write a NEW JSONL; never overwrite."""
    records = read_route_execution(execution_dir)
    payload = "".join(r.to_json() + "\n" for r in records)
    with Path(output_path).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(payload)
    return records

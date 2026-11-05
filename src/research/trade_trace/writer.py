"""Read-only export from recorded run artifacts; no active-config fallback.

This adapter reports what the artifacts prove. It does not reconstruct account
selection, risk, tax or costs from today's configuration or rounded CSV prices.
Historical source records and declared measurement bases remain attached verbatim.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from functools import lru_cache

from .record import FieldEvidence, TradeTraceRecord, _reject_constant

# Output field -> exact ledger column, unit. No alias inferred from a similar name.
LEDGER_FIELDS = {
    "entry_raw": ("entry_raw", "price"), "entry_fill": ("entry_fill", "price"),
    "sl_price": ("sl", "price"), "tp1_price": ("tp1", "price"),
    "tp2_price": ("tp2", "price"), "exit_fill": ("exit_fill", "price"),
    "r_multiple": ("r_multiple", "R"),
    "risk_distance": ("risk_distance", "price"),
    "rr_tp1": ("rr_tp1", "ratio"), "rr_tp2": ("rr_tp2", "ratio"),
    "capital_base_inr": ("capital_base_inr", "INR"),
    "trade_allocation_inr": ("trade_allocation_inr", "INR"),
    "risk_capital_inr": ("risk_capital_inr", "INR"),
    "lots": ("lots", "lots"), "lot_step": ("lot_step", "lots"),
    "contract_size": ("contract_size", "instrument_units/lot"),
    "round_trip_cost_inr": ("round_trip_cost_inr", "INR"),
    "partial_fill": ("partial_fill", "price"),
    "pnl_gross_inr": ("pnl_gross_inr", "INR"),
    "pnl_net_inr": ("pnl_net_inr", "INR"), "tax_inr": ("tax_inr", "INR"),
    "pnl_after_tax_inr": ("pnl_after_tax_inr", "INR"),
}
TEXT_FIELDS = ("account_id", "direction", "entry_semantics", "sl_anchor", "intent",
               "tp2_policy", "exit_reason")
BASIS_FIELDS = ("cost_model_id", "cost_model_params_hash", "risk_denominator_id",
                "walk_kernel", "reference_level", "fill_model_id", "tie_break", "sl_refloored")


def _json(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def _load_json(data):
    return json.loads(data.decode("utf-8-sig"), parse_constant=_reject_constant)


def _registry_ids():
    """Read-only identity allowlist, independent of model/runtime imports."""
    root = Path(__file__).resolve().parents[3]
    path = root / "configs/formulas/market_ontology.yaml"
    return _read_registry_ids(str(path), path.stat().st_mtime_ns)


@lru_cache(maxsize=4)
def _read_registry_ids(path, mtime_ns):
    import yaml
    ontology = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    found = set()

    def visit(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key in {"id", "fm_id", "semantic_id", "predicate_id"} and isinstance(value, str):
                    found.add(value)
                if isinstance(key, str) and key.startswith(("FM-", "SP-", "SEM-")):
                    found.add(key)
                visit(value)
        elif isinstance(obj, list):
            for v in obj:
                visit(v)
    visit(ontology)
    return frozenset(found)


def read_run(run_dir, *, formula_bindings=None, config_path=None):
    """Build immutable traces without modifying or upgrading source evidence.

    Formula bindings {field: registered id} identify the source producer, not a
    semantic equality certification. Missing bindings remain NEEDS_ID.
    An explicitly supplied configuration is retained as UNVERIFIED context;
    neither a current file nor a config hash proves an old run used its values.
    """
    root = Path(run_dir).resolve()
    digests = []
    sources = set()

    def read(path):
        path = path.resolve()
        data = path.read_bytes()
        sources.add(path)
        digests.append((str(path), hashlib.sha256(data).hexdigest()))
        return data

    manifest_path = root / "run_manifest.json"
    manifest = _load_json(read(manifest_path))
    run_id, instrument = manifest.get("run_id"), manifest.get("instrument")
    if not isinstance(run_id, str) or not run_id or not isinstance(instrument, str) or not instrument:
        raise ValueError("manifest requires run_id and instrument")
    artifacts = manifest.get("artifacts", {})
    if not isinstance(artifacts, dict):
        raise ValueError("invalid artifacts mapping")

    def artifact(key):
        value = artifacts.get(key)
        if value in (None, ""):
            return None
        if not isinstance(value, str):
            raise ValueError(f"invalid artifact path: {key}")
        p = Path(value)
        p = p.resolve() if p.is_absolute() else (root / p).resolve()
        if not p.is_relative_to(root) or p == manifest_path:
            raise ValueError(f"artifact must be within its run directory: {key}")
        return p

    def check_identity(obj, label):
        if obj.get("run_id") not in (None, "", run_id):
            raise ValueError(f"cross-run {label}")
        if obj.get("instrument") not in (None, "", instrument):
            raise ValueError(f"cross-instrument {label}")

    check_identity(manifest.get("identity") or {}, "manifest identity")
    trades_path, events_path = artifact("trades_csv"), artifact("events")
    rows = [] if trades_path is None else list(csv.DictReader(io.StringIO(read(trades_path).decode("utf-8-sig"))))
    events = [] if events_path is None else [_load_json(line) for line in read(events_path).splitlines() if line.strip()]
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("event must be an object")
        check_identity(event, "event")
    config = {}
    if config_path is not None:
        config = _load_json(read(Path(config_path)))
        if not isinstance(config, dict):
            raise ValueError("config must be an object")
    bindings = dict(formula_bindings or {})
    if set(bindings) - set(LEDGER_FIELDS):
        raise ValueError("binding references an unknown trace quantity")
    known = _registry_ids()
    if any(v not in known for v in bindings.values()):
        raise ValueError("unknown formula binding; declare NEEDS_ID to L-A instead")
    by_trade = {}
    for event in events:
        metadata = event.get("metadata") or {}
        if not isinstance(metadata, dict):
            raise ValueError("event metadata must be an object")
        trade_id = metadata.get("id") or event.get("trade_id")
        if trade_id:
            by_trade.setdefault(str(trade_id), []).append(event)
    result = []
    seen = set()
    for row in rows:
        check_identity(row, "ledger row")
        trade_id = row.get("trade_id")
        if not trade_id or trade_id in seen:
            raise ValueError("missing or duplicate trade_id")
        seen.add(trade_id)
        selected = by_trade.get(trade_id, [])
        openings = [e for e in selected if e.get("event_type", e.get("event")) == "TRADE_OPENED"]
        if len(openings) > 1:
            raise ValueError("duplicate TRADE_OPENED evidence")
        meta = openings[0].get("metadata", {}) if openings else {}
        values = {}
        evidence = []
        missing = []
        for name, (column, unit) in LEDGER_FIELDS.items():
            value = row.get(column)
            values[name] = None if value in (None, "") else float(value)
            if values[name] is None:
                missing.append(name)
            evidence.append(FieldEvidence(name, unit, f"trades_csv:{column}",
                                          bindings.get(name, "NEEDS_ID"),
                                          "UNAVAILABLE" if values[name] is None else "REPORTED"))
        for name in TEXT_FIELDS:
            value = row.get(name) or None
            if name == "entry_semantics" and value is None:
                value = meta.get(name)
            values[name] = value
            if value is None:
                missing.append(name)
        # candidate_id is a recorded join key; timestamps never stand in for setup identity.
        setup_ids = tuple(row[k] for k in ("candidate_id", "execution_intent_id") if row.get(k))
        result.append(TradeTraceRecord(
            trade_id=trade_id, run_id=run_id, instrument=instrument, setup_ids=setup_ids,
            source_row_json=_json(row), source_events_json=_json(selected),
            config_context_json=_json({k: config[k] for k in ("capital_management", "instrument_specs") if k in config}),
            config_binding="SUPPLIED_UNVERIFIED" if config_path is not None else "UNAVAILABLE",
            measurement_basis_json=_json({k: row[k] for k in BASIS_FIELDS if row.get(k)}),
            source_manifest_json=_json(manifest),
            checks_json=_json({k: {"status": "UNAVAILABLE", "reason": "not recorded in source artifacts"}
                               for k in ("net_target", "min_rr", "daily_stop")}),
            source_digests=tuple(digests), evidence=tuple(evidence), missing=tuple(missing),
            # Hashes establish byte provenance, not historic identity certification.
            identity_status="UNVERIFIED", **values,
        ))
    return tuple(result)


def write_trace(run_dir, output_path, **kwargs):
    """Validate every row first, then write a NEW JSONL; never overwrite evidence."""
    records = read_run(run_dir, **kwargs)
    payload = "".join(r.to_json() + "\n" for r in records)
    output = Path(output_path)
    # x mode refuses overwriting a source, previous trace or other session's work.
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(payload)
    return records

"""Versioned, immutable observation record. Missing evidence is null, never zero.

Formula bindings are declarations supplied by L-A, not inferred from field names.
NEEDS_ID is an explicit absence marker, never an executable formula identity.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import json

TRACE_VERSION = "1.0.0"


@dataclass(frozen=True)
class FieldEvidence:
    field: str
    unit: str
    producer: str
    formula_id: str = "NEEDS_ID"
    status: str = "REPORTED"

    def __post_init__(self):
        if self.status not in {"REPORTED", "UNAVAILABLE"}:
            raise ValueError("unsupported evidence status")
        if not all(isinstance(v, str) and v for v in asdict(self).values()):
            raise ValueError("evidence requires nonempty strings")
        if self.formula_id != "NEEDS_ID":
            from .writer import _registry_ids
            if self.formula_id not in _registry_ids():
                raise ValueError("unknown formula identity")


@dataclass(frozen=True)
class TradeTraceRecord:
    trade_id: str
    run_id: str
    instrument: str
    account_id: str | None = None
    direction: str | None = None
    setup_ids: tuple[str, ...] = ()
    entry_raw: float | None = None
    entry_fill: float | None = None
    entry_semantics: str | None = None
    sl_price: float | None = None
    sl_anchor: str | None = None
    risk_distance: float | None = None
    intent: str | None = None
    tp1_price: float | None = None
    tp2_price: float | None = None
    tp2_policy: str | None = None
    rr_tp1: float | None = None
    rr_tp2: float | None = None
    capital_base_inr: float | None = None
    trade_allocation_inr: float | None = None
    risk_capital_inr: float | None = None
    lots: float | None = None
    lot_step: float | None = None
    contract_size: float | None = None
    round_trip_cost_inr: float | None = None
    exit_reason: str | None = None
    exit_fill: float | None = None
    partial_fill: float | None = None
    pnl_gross_inr: float | None = None
    pnl_net_inr: float | None = None
    tax_inr: float | None = None
    pnl_after_tax_inr: float | None = None
    r_multiple: float | None = None
    # JSON strings preserve nested source facts without mutable dicts in a frozen object.
    checks_json: str = "{}"
    source_row_json: str = "{}"
    source_events_json: str = "[]"
    config_context_json: str = "{}"
    measurement_basis_json: str = "{}"
    source_manifest_json: str = "{}"
    source_digests: tuple[tuple[str, str], ...] = ()
    evidence: tuple[FieldEvidence, ...] = ()
    missing: tuple[str, ...] = ()
    identity_status: str = "UNVERIFIED"
    config_binding: str = "UNAVAILABLE"
    schema_version: str = TRACE_VERSION
    economic_claims_allowed: bool = False

    def __post_init__(self):
        if self.schema_version != TRACE_VERSION or self.economic_claims_allowed is not False:
            raise ValueError("unsupported schema version or authority")
        if self.identity_status != "UNVERIFIED":
            raise ValueError("this observation adapter cannot certify source identity")
        if self.config_binding not in {"UNAVAILABLE", "SUPPLIED_UNVERIFIED"}:
            raise ValueError("unsupported config binding")
        for name in ("trade_id", "run_id", "instrument"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise ValueError(f"{name} is required")
        for name in ("setup_ids", "source_digests", "evidence", "missing"):
            if not isinstance(getattr(self, name), tuple):
                raise TypeError(f"{name} must be an immutable tuple")
        if any(not isinstance(e, FieldEvidence) for e in self.evidence):
            raise TypeError("evidence must contain FieldEvidence")
        if any(not isinstance(d, tuple) for d in self.source_digests):
            raise TypeError("source_digests must contain immutable tuples")
        # JSON Schema validates the complete public shape, including nested evidence.
        import jsonschema
        jsonschema.validate(self.to_dict(), trace_schema())
        for name, kind in (("checks_json", dict), ("source_row_json", dict),
                           ("source_events_json", list), ("config_context_json", dict),
                           ("measurement_basis_json", dict), ("source_manifest_json", dict)):
            value = json.loads(getattr(self, name), parse_constant=_reject_constant)
            if not isinstance(value, kind):
                raise ValueError(f"invalid nested JSON type: {name}")
        seen = [e.field for e in self.evidence]
        if len(set(seen)) != len(seen):
            raise ValueError("duplicate field evidence")

    def to_dict(self):
        return json.loads(json.dumps(asdict(self), allow_nan=False))

    def to_json(self):
        return json.dumps(self.to_dict(), sort_keys=True, allow_nan=False)

    @classmethod
    def from_dict(cls, value):
        value = dict(value)
        value["evidence"] = tuple(FieldEvidence(**e) for e in value.get("evidence", ()))
        for name in ("setup_ids", "missing"):
            value[name] = tuple(value.get(name, ()))
        value["source_digests"] = tuple(tuple(v) for v in value.get("source_digests", ()))
        return cls(**value)


def _reject_constant(value):
    raise ValueError(f"non-finite JSON number: {value}")


def trace_schema():
    """JSON Schema is generated from the record's one field declaration."""
    properties = {}
    for f in fields(TradeTraceRecord):
        if f.name in {"schema_version", "economic_claims_allowed"}:
            properties[f.name] = {"const": TRACE_VERSION if f.name == "schema_version" else False}
        elif f.name == "evidence":
            properties[f.name] = {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": [x.name for x in fields(FieldEvidence)],
                "properties": {x.name: ({"enum": ["REPORTED", "UNAVAILABLE"]}
                                        if x.name == "status" else
                                        {"type": "string", "minLength": 1})
                               for x in fields(FieldEvidence)},
            }}
        elif f.name == "identity_status":
            properties[f.name] = {"const": "UNVERIFIED"}
        elif f.name == "config_binding":
            properties[f.name] = {"enum": ["UNAVAILABLE", "SUPPLIED_UNVERIFIED"]}
        elif f.name == "source_digests":
            properties[f.name] = {"type": "array", "items": {
                "type": "array", "minItems": 2, "maxItems": 2,
                "items": {"type": "string"}}}
        elif f.name in {"setup_ids", "missing"}:
            properties[f.name] = {"type": "array", "items": {"type": "string"}}
        elif f.type == "float | None":
            properties[f.name] = {"type": ["number", "null"]}
        elif f.type == "str | None":
            properties[f.name] = {"type": ["string", "null"]}
        else:
            properties[f.name] = {"type": "string"}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "Research trade trace " + TRACE_VERSION,
            "type": "object", "additionalProperties": False,
            "required": list(properties), "properties": properties}

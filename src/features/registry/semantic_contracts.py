"""Definition identities and explicit, revision-qualified historical migration.

No registry declaration is evidence of implementation conformance or market edge.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from collections.abc import Mapping

ROOT = Path(__file__).resolve().parents[3]
BEHAVIOR_FIELDS = (
    "formula", "source_inputs", "lookback", "warmup", "timing", "units",
    "normalization", "encoding", "missing_value_policy", "edge_cases", "causal_availability",
)


def iter_identities(ontology: Mapping):
    for section, entries in ontology.items():
        if isinstance(entries, Mapping):
            for name, spec in entries.items():
                if isinstance(spec, Mapping) and "version" in spec and str(spec.get("id", "")).startswith("FM-"):
                    yield section, name, spec


def definition_hash(spec: Mapping) -> str:
    payload = {k: spec.get(k) for k in BEHAVIOR_FIELDS}
    payload.update({k: spec.get(k) for k in ("id", "version", "measurement_basis", "reference_selection", "lifecycle_contract")})
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def validate_semantic_contracts(ontology: Mapping) -> list[str]:
    problems, seen = [], {}
    for section, name, spec in iter_identities(ontology):
        fid = spec["id"]
        if fid in seen:
            problems.append(f"duplicate financial identity {fid}: {seen[fid]} / {section}.{name}")
        seen[fid] = f"{section}.{name}"
        if spec.get("semantic_contract_version") != "FM-STRUCTURAL-ALIGNMENT-V1":
            continue
        for field in BEHAVIOR_FIELDS:
            value = spec.get(field)
            if value is None or value == "" or value == "UNMAPPED":
                problems.append(f"{fid} {field} is not defined")
        if spec.get("semantic_equality") == "EQUAL" and spec.get("implementation_conformance") != "VERIFIED":
            problems.append(f"{fid}: declaration cannot self-certify semantic equality")
    return problems


def resolve_identity(fid: str, *, origin: str | None = None, ontology: Mapping | None = None) -> str:
    """Ambiguous historical IDs require origin; current canonical calls say CURRENT."""
    migrations = json.loads((ROOT / "configs/formulas/fm_identity_migrations.json").read_text(encoding="utf-8"))
    collisions = migrations["integration_to_current"]
    if origin == "EPIC-85-integration":
        return collisions.get(fid, fid)
    if origin in ("CURRENT", "D-working-tree"):
        return fid
    if fid in collisions:
        raise ValueError(f"AMBIGUOUS historical {fid}: specify origin/revision")
    return fid

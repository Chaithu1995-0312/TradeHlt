"""Explicit dispatch for research-only SEM-039/041; no eval or live feature binding."""
from __future__ import annotations

from features import derived_math
from features.registry._loader import load_ontology
from research.passive_benchmark import calculate as passive_account_reference

RESEARCH_FORMULAS = {
    "passive_benchmark.calculate": passive_account_reference,
    "derived_math.trailing_price_change_moments": derived_math.trailing_price_change_moments,
    "derived_math.eventual_brownian_barrier_null": derived_math.eventual_brownian_barrier_null,
}
_EXPECTED = {
    "trailing_price_change_moments": ("SEM-039", "derived_math.trailing_price_change_moments"),
    "eventual_brownian_barrier_null": ("SEM-041", "derived_math.eventual_brownian_barrier_null"),
}


def validate_research_registry(ontology=None):
    ont = ontology if ontology is not None else load_ontology()
    nodes = ont.get("regimes") or {}
    problems = []
    for name, (identifier, implementation) in _EXPECTED.items():
        node = nodes.get(name) or {}
        if node.get("id") != identifier:
            problems.append(f"research {name}: expected {identifier}")
        if node.get("impl") != implementation or implementation not in RESEARCH_FORMULAS:
            problems.append(f"research {name}: missing registered implementation")
        if "src/features/derived_math.py" not in node.get("producers", []):
            problems.append(f"research {name}: canonical producer is not declared")
    return problems


def compute_research(name: str, ontology=None, **inputs):
    ont = ontology if ontology is not None else load_ontology()
    nodes = ont.get("regimes") or {}
    if name not in nodes:
        raise KeyError(f"unknown research quantity: {name}")
    implementation = nodes[name].get("impl")
    if name not in _EXPECTED:
        raise NotImplementedError(f"{name}: no accepted numerical implementation")
    if implementation != _EXPECTED[name][1]:
        raise ValueError(f"{name}: implementation disagrees with registered research identity")
    return RESEARCH_FORMULAS[implementation](**inputs)

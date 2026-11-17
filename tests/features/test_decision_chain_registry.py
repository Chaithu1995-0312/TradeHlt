"""STORY-85.1 identity coverage, dual-proof protocol and naming regressions.

Protocol tests use explicit envelope fixtures, not measured equality claims.
Measured receipts retain L-B's scope and are replayed by its measurement tests.
"""
from __future__ import annotations
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import pytest
import yaml
from features.registry import load_ontology, validate_registry, validate_semantic_registry
from features.semantic_equivalence import (
    BEHAVIOR_FIELDS, build_decision_chain_contract, check_decision_equivalence,
    decision_producer_snapshot, validate_decision_chain_registry,
)

ROOT = Path(__file__).resolve().parents[2]
BASE = "4a50fca9437855536f92567694020e16b25380a9"
SECTIONS = ("decision_chain_formulas", "decision_chain_thresholds")


@pytest.fixture(scope="module")
def ontology():
    return load_ontology()


@pytest.fixture
def envelope(ontology):
    spec = next(iter(ontology["decision_chain_thresholds"].values()))
    ident = spec["id"]
    contract = build_decision_chain_contract(ontology)
    definition = contract["definitions"][ident]
    policy = contract["proof_contract"]
    current = decision_producer_snapshot(definition["producer"])
    source = dict(kind="source", producer=current["reference"], source_sha256=current["file_sha256"],
                  fields=list(BEHAVIOR_FIELDS))
    numeric = dict(
        absolute_tolerance=policy["absolute_tolerance"], relative_tolerance=0, declared_before_run=True,
        definition_hash=definition["definition_hash"], producer_sha256=current["file_sha256"],
        synthetic=dict(cases=6, max_abs_difference=0., boolean_disagreements=0,
                       fixture_sha256=policy["synthetic_fixture_sha256"]),
        real=dict(cases=4013, max_abs_difference=0., boolean_disagreements=0,
                  dataset_sha256=policy["dataset_sha256"], instrument="XAUUSD",
                  rows=4013, start_bar=8624, end_exclusive="2024-12-01"))
    implementation = {k: definition[k] for k in BEHAVIOR_FIELDS}
    return ident, implementation, source, numeric


def check(envelope, ontology):
    ident, impl, source, numeric = envelope
    return check_decision_equivalence(ident, impl, source_evidence=source,
                                     numerical_evidence=numeric, ontology=ontology)


def test_additive_identity_and_frozen_runtime_preservation(ontology):
    original = yaml.safe_load(subprocess.check_output(
        ["git", "show", BASE + ":configs/formulas/market_ontology.yaml"], cwd=ROOT).decode("utf-8"))
    for section, block in original.items():
        if not isinstance(block, dict):
            continue
        for name, spec in block.items():
            if isinstance(spec, dict) and "id" in spec:
                assert ontology[section][name] == spec, f"existing identity was changed: {name}"
    for section in ("primitives", "feature_compositions", "derived_metrics"):
        assert ontology[section] == original[section]
    assert validate_registry(ontology) == []
    assert validate_semantic_registry(ontology) == []


def test_all_steps_and_exactly_one_producer(ontology):
    inventory = ontology["decision_chain_inventory"]
    assert len(inventory) == 15
    assert sorted(r["row"] for r in inventory.values()) == list(range(1, 16))
    assert sum(r["verdict"] == "EQUAL" for r in inventory.values()) == 4
    assert inventory["Cost"]["formula_id"] == "SEM-015"
    assert inventory["Cost"]["verdict"] == "UNVERIFIED"
    assert all(r["formula_id"] and r["unit"] and r["producer"]["reference"] for r in inventory.values())
    for spec in ontology["decision_chain_formulas"].values():
        assert spec["producers"] == [spec["producer"]["reference"]]
        assert spec["semantic_equality"] == "UNVERIFIED"
        assert spec["producer"]["output"]


def test_52_knob_groups_cover_all_59_reviewed_sites(ontology):
    triage = [json.loads(x) for x in (ROOT/"docs/research/threshold_knob_triage.jsonl").read_text().splitlines()]
    real = [r for r in triage if r["verdict"] == "REAL_KNOB"]
    thresholds = list(ontology["decision_chain_thresholds"].values())
    assert len(real) == 59 and len(thresholds) == 52
    assert {r["knob_group"] for r in real} == {t["knob_group"] for t in thresholds}
    assert {r["threshold_id"] for r in real} == {r["threshold_id"] for t in thresholds for r in t["occurrences"]}
    formulas = {r["id"] for r in ontology["decision_chain_formulas"].values()}
    for t in thresholds:
        assert t["owning_formula_id"] in formulas
        assert t["search_range"] is None and t["range_status"] == "UNDECLARED"
        group = [r for r in real if r["knob_group"] == t["knob_group"]]
        assert all(r["unit"] == t["units"] and r["active_value"] == t["active_value"] for r in group)
        assert t["semantic_equality"] == "UNVERIFIED"


def test_registry_alias_and_source_floor(ontology):
    assert validate_decision_chain_registry(ontology) == []


@pytest.mark.parametrize("mutation", ["alias_collision", "alias_equals_name", "new_quantity", "producer_drift", "surface_drift", "unknown_owner"])
def test_registry_ratchet_mutations(ontology, mutation):
    altered = copy.deepcopy(ontology)
    first, second = list(altered["decision_chain_formulas"].values())[:2]
    if mutation == "alias_collision":
        first["aliases"] = ["mutation alias"]
        second["aliases"] = ["mutation alias"]
    elif mutation == "alias_equals_name":
        first["aliases"] = ["body_size"]
    elif mutation == "new_quantity":
        altered["decision_chain_inventory"]["UNREGISTERED"] = dict(row=16, formula_id="FM-999999")
    elif mutation == "producer_drift":
        first["producer"]["ast_sha256"] = "0" * 64
    elif mutation == "surface_drift":
        key = next(iter(altered["decision_chain_source_surface"]))
        altered["decision_chain_source_surface"][key] = "0" * 64
    else:
        next(iter(altered["decision_chain_thresholds"].values()))["owning_formula_id"] = "FM-999999"
    assert validate_decision_chain_registry(altered)


def test_dual_proof_envelope_can_equal(envelope, ontology):
    assert check(envelope, ontology)["status"] == "EQUAL"


@pytest.mark.parametrize("missing", ["source", "synthetic", "real", "all_numeric"])
def test_one_proof_is_unverified(envelope, ontology, missing):
    if missing == "source":
        envelope[2].clear()
    elif missing == "all_numeric":
        envelope[3].clear()
    else:
        envelope[3].pop(missing)
    assert check(envelope, ontology)["status"] == "UNVERIFIED"


@pytest.mark.parametrize("field", BEHAVIOR_FIELDS)
def test_all_eleven_fields_are_required(envelope, ontology, field):
    envelope[1].pop(field)
    assert check(envelope, ontology)["status"] == "UNVERIFIED"


@pytest.mark.parametrize("mutation", ["definition_hash", "producer_hash", "wrong_dataset", "wrong_slice", "wrong_fixture", "no_preregistration", "too_wide_tolerance", "nan", "empty_cases", "one_field_not_reviewed"])
def test_stale_or_incomplete_proofs_never_equal(envelope, ontology, mutation):
    _, _, source, proof = envelope
    if mutation == "definition_hash": proof["definition_hash"] = "0"*64
    elif mutation == "producer_hash": proof["producer_sha256"] = "0"*64
    elif mutation == "wrong_dataset": proof["real"]["dataset_sha256"] = "0"*64
    elif mutation == "wrong_slice": proof["real"]["start_bar"] = 0
    elif mutation == "wrong_fixture": proof["synthetic"]["fixture_sha256"] = "unreviewed"
    elif mutation == "no_preregistration": proof["declared_before_run"] = False
    elif mutation == "too_wide_tolerance": proof["absolute_tolerance"] = 1.
    elif mutation == "nan": proof["real"]["max_abs_difference"] = float("nan")
    elif mutation == "empty_cases": proof["real"]["cases"] = 0
    else: source["fields"].pop()
    assert check(envelope, ontology)["status"] == "UNVERIFIED"


@pytest.mark.parametrize("basis", ["synthetic", "real"])
def test_numeric_disagreement_is_drift_even_without_source(envelope, ontology, basis):
    envelope[2].clear()
    envelope[3][basis]["max_abs_difference"] = 1e-5
    assert check(envelope, ontology)["status"] == "DRIFT"


def test_source_disagreement_is_drift(envelope, ontology):
    envelope[1]["units"] = "incorrect unit"
    assert check(envelope, ontology)["status"] == "DRIFT"


def test_all_new_ids_ground(ontology):
    from governance.semantic_grounding import SemanticGrounder
    grounder = SemanticGrounder.load()
    ids = [r["id"] for section in SECTIONS for r in ontology[section].values()]
    for ident in ids:
        result = grounder.ground("NOUN", ident)
        assert result.status == "GROUNDED", (ident, result)


def test_existing_equality_receipts_stay_scoped(ontology):
    contract = build_decision_chain_contract(ontology)
    policy = contract["proof_contract"]
    for row in ontology["decision_chain_inventory"].values():
        if row["verdict"] != "EQUAL":
            continue
        ident = row["formula_id"]
        definition = contract["definitions"][ident]
        current = decision_producer_snapshot(definition["producer"])
        impl = {k: definition[k] for k in BEHAVIOR_FIELDS}
        source = dict(kind="source", producer=current["reference"], source_sha256=current["file_sha256"],
                      fields=list(BEHAVIOR_FIELDS))
        numerical = dict(absolute_tolerance=row["tolerance"], relative_tolerance=0, declared_before_run=True,
                         definition_hash=definition["definition_hash"], producer_sha256=current["file_sha256"],
                         **copy.deepcopy(row["numerical_proof"]))
        numerical["synthetic"]["fixture_sha256"] = policy["synthetic_fixture_sha256"]
        numerical["real"].update(dataset_sha256=policy["dataset_sha256"], instrument="XAUUSD",
                                rows=4013, start_bar=8624, end_exclusive="2024-12-01")
        assert row["scope"] and row["proof_origin"]
        assert set(row["source_proof"]) == set(BEHAVIOR_FIELDS)
        assert check_decision_equivalence(ident, impl, source_evidence=source,
                                         numerical_evidence=numerical, ontology=ontology)["status"] == "EQUAL"


def test_held_engine_accounting_is_not_fixed():
    original = subprocess.check_output(["git", "show", BASE+":src/config_layer/crt_engine_v2.py"], cwd=ROOT)
    assert (ROOT/"src/config_layer/crt_engine_v2.py").read_bytes().replace(b"\r\n",b"\n") == original.replace(b"\r\n",b"\n")


def test_compiled_context_contains_ids_thresholds_and_trace():
    import importlib.util
    p=ROOT/"scripts/context/build_context.py"
    spec=importlib.util.spec_from_file_location("la_context",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    text=mod.build()["04_DEPENDENCY_AND_INTENT.md"]
    assert "Decision-chain identity registry" in text and "Registered threshold catalog" in text
    assert "Trade trace schema" in text and "pnl_after_tax_inr" in text


def test_known_unverified_cost_is_not_an_unknown_identity(ontology):
    assert check_decision_equivalence("SEM-015", None, ontology=ontology)["status"] == "UNVERIFIED"

def test_polarity_calculation_ast_is_unchanged():
    original = ast.parse(subprocess.check_output(
        ["git", "show", BASE+":src/engines/candle_commitment.py"], cwd=ROOT).decode("utf-8"))
    current = ast.parse((ROOT/"src/engines/candle_commitment.py").read_text(encoding="utf-8"))
    class RemoveLegacyOutput(ast.NodeTransformer):
        def visit_Dict(self, node):
            self.generic_visit(node)
            pairs = [(key, value) for key, value in zip(node.keys, node.values)
                     if not (isinstance(key, ast.Constant) and key.value == "rr_ratio")]
            node.keys = [key for key, _ in pairs]
            node.values = [value for _, value in pairs]
            return node
    old_method = next(n for n in ast.walk(original) if isinstance(n, ast.FunctionDef) and n.name == "compute")
    new_method = next(n for n in ast.walk(current) if isinstance(n, ast.FunctionDef) and n.name == "compute")
    assert ast.dump(RemoveLegacyOutput().visit(old_method), include_attributes=False) == ast.dump(new_method, include_attributes=False)

def test_uncharacterized_quantity_cannot_equal_even_with_numeric_receipt(envelope, ontology):
    ident = next(iter(ontology["decision_chain_formulas"].values()))["id"]
    contract = build_decision_chain_contract(ontology)
    definition = contract["definitions"][ident]
    impl = {field: definition[field] for field in BEHAVIOR_FIELDS}
    current = decision_producer_snapshot(definition["producer"])
    source = dict(kind="source", producer=current["reference"], source_sha256=current["file_sha256"],
                  fields=list(BEHAVIOR_FIELDS))
    proof = copy.deepcopy(envelope[3])
    proof.update(definition_hash=definition["definition_hash"], producer_sha256=current["file_sha256"])
    assert check_decision_equivalence(ident, impl, source_evidence=source,
                                     numerical_evidence=proof, ontology=ontology)["status"] == "UNVERIFIED"

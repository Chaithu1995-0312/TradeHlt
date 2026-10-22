"""V-1..V-5 on concept_contracts.yaml, plus the mutation cases from the slice-1 brief."""

from __future__ import annotations

import copy

import pytest

from semantics.registry import (
    DuplicateKeyError,
    load_concept_contracts,
    load_representation_shards,
    parse_registry,
    validate_concepts,
    validate_representations,
)


def test_shipped_contracts_pass_v1_through_v5():
    assert validate_concepts(load_concept_contracts()) == []


def test_duplicate_concept_id_fails():
    # V-1: plain yaml.safe_load would silently keep the second record.
    text = "concepts:\n  GP-01: {layer: GEOMETRY}\n  GP-01: {layer: MARKET}\n"
    with pytest.raises(DuplicateKeyError, match="GP-01"):
        parse_registry(text)


def test_missing_required_field_fails():
    doc = copy.deepcopy(load_concept_contracts())
    del doc["concepts"]["MKT-E01"]["absence"]
    problems = validate_concepts(doc)
    assert any("MKT-E01" in item and "absence" in item for item in problems), problems


def test_higher_layer_input_fails():
    doc = copy.deepcopy(load_concept_contracts())
    doc["concepts"]["GP-01"]["inputs"] = ["MKT-L01"]
    problems = validate_concepts(doc)
    assert any("I-12" in item for item in problems), problems


def test_untracked_source_fails():
    doc = copy.deepcopy(load_concept_contracts())
    doc["concepts"]["GP-01"]["authority"]["sources"] = ["src/does_not_exist_semantics.py"]
    problems = validate_concepts(doc)
    assert any("not git-tracked" in item for item in problems), problems


def test_missing_identity_bearing_flag_fails():
    doc = copy.deepcopy(load_concept_contracts())
    del doc["concepts"]["MKT-C01"]["parameterization"]["k"]["identity_bearing"]
    problems = validate_concepts(doc)
    assert any("identity_bearing" in item for item in problems), problems


def test_measurement_without_units_fails():
    doc = copy.deepcopy(load_concept_contracts())
    doc["concepts"]["GP-01"]["kind"] = "MEASUREMENT"
    doc["concepts"]["GP-01"]["units"] = {}
    problems = validate_concepts(doc)
    assert any("MEASUREMENT" in item for item in problems), problems


def test_accepted_with_trading_knowledge_evidence_fails():
    doc = copy.deepcopy(load_concept_contracts())
    doc["concepts"]["GP-01"]["authority"]["evidence"] = ["TK"]
    problems = validate_concepts(doc)
    assert any("evidence" in item for item in problems), problems


def test_proposed_concept_bound_to_a_representation_fails():
    concepts = load_concept_contracts()["concepts"]
    shards = copy.deepcopy(load_representation_shards())
    crt = shards["crt_engine.yaml"]
    crt["representations"]["SweepEvent"]["concept_id"] = "GP-07"
    problems = validate_representations(concepts, shards)
    assert any("PROPOSED" in item for item in problems), problems


def test_btc_moments_cannot_lose_causal_identity():
    doc = copy.deepcopy(load_concept_contracts())
    moments = doc["concepts"]["MKT-C08"]
    assert moments["status"] == "ACCEPTED"
    assert moments["parameterization"]["lookback_changes"]["domain"] == [256]
    assert moments["parameterization"]["exclude_signal_bar"]["domain"] == [True]
    assert moments["parameterization"]["ddof"]["domain"] == [1]
    del moments["parameterization"]["exclude_signal_bar"]["identity_bearing"]
    assert any("MKT-C08" in p and "identity_bearing" in p for p in validate_concepts(doc))


def test_btc_scaling_remains_unbound_until_estimator_is_defined():
    concepts = load_concept_contracts()["concepts"]
    assert concepts["MKT-C09"]["status"] == "PROPOSED"
    shard = {"producer_id": "research_number_validation", "representations": {
        "scaling": {"concept_id": "MKT-C09", "encoding": "float", "parameterization": {}, "absence": "None"}
    }, "unmapped": {}}
    problems = validate_representations(concepts, {"research_number_validation.yaml": shard})
    assert any("PROPOSED" in p for p in problems), problems


def test_btc_eventual_null_refuses_edge_claim_binding():
    concepts = load_concept_contracts()["concepts"]
    null = concepts["TRS-09"]
    assert null["status"] == "ACCEPTED"
    assert null["parameterization"]["claim_mode"]["domain"] == ["diagnostic_only"]
    assert null["parameterization"]["horizon"]["domain"] == ["eventual"]
    params = {"direction": "long", "horizon": "eventual", "basis": "gross",
              "claim_mode": "edge", "lookback_changes": 256, "variance_ddof": 1,
              "censoring_policy": "split_boundary_censored"}
    shard = {"producer_id": "research_number_validation", "representations": {
        "null": {"concept_id": "TRS-09", "encoding": "float", "parameterization": params, "absence": "None"}
    }, "unmapped": {}}
    problems = validate_representations(concepts, {"research_number_validation.yaml": shard})
    assert any("claim_mode" in p and "domain" in p for p in problems), problems


def test_choch_variants_are_distinct_and_combination_is_or():
    concepts = load_concept_contracts()["concepts"]
    ids = ("MKT-E03", "MKT-E13", "MKT-E14")
    assert len({concepts[i]["canonical_name"] for i in ids}) == 3
    assert all(concepts[i]["status"] == "ACCEPTED" for i in ids)
    combined = concepts["MKT-E03"]
    assert combined["inputs"] == ["MKT-E13", "MKT-E14"]
    assert combined["parameterization"]["combination"]["domain"] == ["OR"]
    assert combined["parameterization"]["combination"]["identity_bearing"]
    assert concepts["MKT-E13"]["inputs"] == ["MKT-E02"]
    seq = concepts["MKT-E14"]
    assert seq["inputs"] == ["MKT-E02", "MKT-L01"]
    assert seq["parameterization"]["comparison"]["domain"] == ["strict"]
    assert seq["parameterization"]["snapshot"]["domain"] == ["previous_bar_close"]
    assert "UNDEFINED" in combined["absence"]
    assert "UNDEFINED" in concepts["MKT-E13"]["absence"]
    assert "UNDEFINED" in seq["absence"]
    assert concepts["MKT-C07"]["authority"]["lineage"] == ["FM-083"]

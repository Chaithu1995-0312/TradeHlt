"""Regressions for the audited identity collisions and execution ruler drift."""
from copy import deepcopy

import pytest

from features.registry import load_ontology
from research.study.input_selection import InputSelectionError, _column_for, candidate_inputs
from research.study.comparison_contract import (
    ComparisonContractError, _digest, freeze_contract, require_comparable,
)

CURRENT = {"normalization_basis": "atr_absolute", "sweep_semantics": "e01_lifecycle"}
COLLISIONS = {"021": "311", "055": "304", "056": "305", "057": "308", "058": "090",
              "059": "091", "060": "092", "061": "094", "065": "093", "078": "312",
              "083": "309", "100": "313", "123": "314"}


@pytest.mark.parametrize("old,new", COLLISIONS.items())
def test_retired_spelling_cannot_bind_new_formula(old, new):
    ont = load_ontology()
    candidates, _ = candidate_inputs(ont)
    by_id = {c.fm_id: c for c in candidates}
    legacy, current = by_id[f"FM-{old}"], by_id[f"FM-{new}"]
    key = (ont[current.section][current.name].get("lineage") or {}).get("vector_key")
    columns = {legacy.name, current.name}
    if isinstance(key, str):
        columns.add(key)
    assert _column_for(legacy, ont, columns, cfg=CURRENT, timeframe="H4") is None
    assert _column_for(current, ont, columns, cfg=CURRENT, timeframe="H4") == (key if isinstance(key, str) else current.name)


@pytest.mark.parametrize("cfg", [{}, {**CURRENT, "normalization_basis": "atr_relative"},
                                {**CURRENT, "sweep_semantics": "latest_level"}])
def test_unqualified_profile_is_rejected(cfg):
    ont = load_ontology()
    c = next(c for c in candidate_inputs(ont)[0] if c.fm_id == "FM-030")
    with pytest.raises(InputSelectionError, match="current"):
        _column_for(c, ont, {"ema_spread"}, cfg=cfg, timeframe="H4")


def test_missing_canonical_transport_cannot_fall_back_to_name():
    ont = load_ontology()
    c = next(c for c in candidate_inputs(ont)[0] if c.fm_id == "FM-030")
    assert _column_for(c, ont, {c.name}, cfg=CURRENT, timeframe="H4") is None


@pytest.fixture(scope="module")
def contract():
    return freeze_contract(cohort={"corpus_sha256": "synthetic", "window": "fixture",
                                  "timeframe": "H4", "direction": "long", "horizon": 6,
                                  "horizon_clock": "bars"}, exit_scope="full_engine")


def test_candidate_threshold_changes_preserve_ruler(contract):
    candidate = deepcopy(contract)
    candidate["candidate_parameters"]["body_ratio_min"] = 0.7
    require_comparable(contract, candidate)
    assert contract["basis"]["setup"]["entry_semantics"] == "approval_bar_close"
    assert contract["basis"]["geometry"]["partial_fraction"] == 0
    assert contract["execution_verified"] is False


@pytest.mark.parametrize("axis,value", [("entry_price", "legacy_retest_close"),
    ("exit_scope", "barrier_reference"), ("tie_break", "optimistic"),
    ("reference_level", "displacement_extreme"), ("stop_gap_fill", "at_stop"),
    ("first_exit_bar", "entry_bar"), ("timeout", "close_only"),
    ("source_sha256", {}), ("cost_spec", {}), ("cohort", {})])
def test_execution_or_cohort_changes_are_incomparable(contract, axis, value):
    changed = deepcopy(contract)
    changed["basis"][axis] = value
    changed["basis_sha256"] = _digest(changed["basis"])
    with pytest.raises(ComparisonContractError, match="incomparable"):
        require_comparable(contract, changed)


def test_tampered_fingerprint_rejected(contract):
    changed = deepcopy(contract)
    changed["basis"]["geometry"]["partial_fraction"] = 0.5
    with pytest.raises(ComparisonContractError, match="fingerprint"):
        require_comparable(contract, changed)


def test_execution_override_cannot_hide_as_candidate_threshold(contract):
    changed = deepcopy(contract)
    changed["candidate_parameters"]["sl_atr_buffer"] = 0.5
    with pytest.raises(ComparisonContractError, match="declared lifecycle"):
        require_comparable(contract, changed)


def test_barrier_and_full_engine_cannot_be_pooled(contract):
    barrier = freeze_contract(cohort=contract["basis"]["cohort"], exit_scope="barrier_reference")
    with pytest.raises(ComparisonContractError, match="incomparable"):
        require_comparable(contract, barrier)


def test_missing_cohort_rejected():
    with pytest.raises(ComparisonContractError, match="cohort"):
        freeze_contract(cohort={}, exit_scope="full_engine")

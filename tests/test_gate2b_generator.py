"""Adjudication decisions follow content identity and publish only complete closure."""
from __future__ import annotations
import copy
import importlib.util
import json
from pathlib import Path
import pytest

def module():
    path = Path(__file__).resolve().parents[1] / "scripts/analysis/gate2b_adjudication.py"
    spec = importlib.util.spec_from_file_location("gate2b_generator_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def fixture():
    row = {"derivation_id_or_null": "GEO-D-fixture", "occurrence_id": "GEO-O-fixture",
           "file": "tools/fixture.py", "line_span": [10, 10], "enclosing_qualname": "probe",
           "target_symbol": "fixture_metric", "feature_candidate": "F1_BODY",
           "rhs_fingerprint": "same-expression", "flags": []}
    classification = {"semantic_relation": "SAME_MATH_DIFFERENT_NAME",
        "semantic_family_id": "FAM-01-F1-BODY", "implementation_variant": "V-reviewed",
        "zero_range_policy": "n/a", "runtime_reachable": "NO", "decision_reachable": "NO",
        "research_reachable": "YES", "training_reachable": "NO", "artifact_reachable": "YES",
        "test_only": "NO", "reachability_evidence": "manual report only",
        "evidence": "source-reviewed expression", "hypothesis_comparison": "HYPOTHESIS_CONFIRMED",
        "contradiction_status": "preserve-me", "gate5_followup": ""}
    mod = module()
    decisions = {row["occurrence_id"]: {
        "source_identity": {k: row[k] for k in mod._IDENTITY_FIELDS},
        "classification": classification}}
    return mod, row, decisions

def test_line_movement_preserves_review_and_updates_location():
    mod, row, decisions = fixture()
    row["line_span"] = [99, 99]
    out, missing = mod.build_adjudication([row], decisions)
    assert not missing and out[0]["line"] == 99
    assert out[0]["contradiction_status"] == "preserve-me"

@pytest.mark.parametrize("field,value", [
    ("file", "tools/other.py"), ("rhs_fingerprint", "changed-expression"),
    ("enclosing_qualname", "other_probe"), ("target_symbol", "other_metric"),
])
def test_same_id_cannot_launder_a_changed_source_identity(field, value):
    mod, row, decisions = fixture()
    row[field] = value
    with pytest.raises(ValueError, match="source identity mismatch"):
        mod.build_adjudication([row], decisions)

def test_new_expression_cannot_inherit_by_file_line_or_symbol():
    mod, row, decisions = fixture()
    row["occurrence_id"] = "GEO-O-new"
    out, missing = mod.build_adjudication([row], decisions)
    assert not out and len(missing) == 1

def test_missing_review_does_not_overwrite_published_artifacts(tmp_path, monkeypatch):
    mod, row, decisions = fixture()
    census = tmp_path / "census.jsonl"
    primary = tmp_path / "decisions.json"
    published = tmp_path / "adjudication.jsonl"
    families = tmp_path / "families.json"
    census.write_text(json.dumps(row) + "\n", encoding="utf-8")
    primary.write_text(json.dumps({"records": {}}), encoding="utf-8")
    published.write_text("prior published record\n", encoding="utf-8")
    families.write_text("prior published family\n", encoding="utf-8")
    monkeypatch.setattr(mod, "CENSUS", census)
    monkeypatch.setattr(mod, "DECISIONS", primary)
    monkeypatch.setattr(mod, "OUT", published)
    monkeypatch.setattr(mod, "FAMOUT", families)
    assert mod.main() == 1
    assert published.read_text() == "prior published record\n"
    assert families.read_text() == "prior published family\n"

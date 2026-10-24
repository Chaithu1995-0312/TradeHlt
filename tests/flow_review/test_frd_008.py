"""FRD-008: DS-004 must agree with implementation of the same HOW keys."""
import importlib.util
from pathlib import Path
import shutil

import pytest


def _isolated_trace(tmp_path, monkeypatch):
    """Run the real scanner against a temporary snapshot of this clone."""
    repo = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "frd_trace", repo / "scripts/governance/behavioral_constant_authority_trace.py"
    )
    trace = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trace)
    from config_layer import production_config

    relatives = [
        *trace._SPINE_REL_PATHS,
        "active_models.yaml",
        "configs/formulas/market_ontology.yaml",
        "configs/production/ACTIVE_VERSION",
    ]
    version = (repo / relatives[-1]).read_text(encoding="utf-8").strip()
    relatives.append(f"configs/production/{version}.json")
    for relative in relatives:
        source = repo / relative
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    monkeypatch.setattr(trace, "_REPO", tmp_path)
    monkeypatch.setattr(trace, "JSON_PATH", tmp_path / "trace.json")
    monkeypatch.setattr(trace, "MD_PATH", tmp_path / "trace.md")
    monkeypatch.setattr(
        production_config, "_ACTIVE_VERSION_FILE",
        tmp_path / "configs/production/ACTIVE_VERSION",
    )
    return trace


@pytest.mark.xfail(strict=True, reason="FRD-008", raises=AssertionError)
def test_surplus_matches_implemented_how_keys(tmp_path, monkeypatch):
    trace = _isolated_trace(tmp_path, monkeypatch)
    doc = trace.scan()
    plans = {p["plan_id"]: p for p in doc["implementation_plans"]}
    assert plans["PLAN-001"]["recertification_status"] == "IMPLEMENTED"
    assert plans["PLAN-002"]["recertification_status"] == "IMPLEMENTED"
    assert "retest_min_depth_atr_fraction" in plans["PLAN-001"]["revision_notes"]
    assert "risk_score_weights" in plans["PLAN-002"]["revision_notes"]
    assert "score_component_weights" in plans["PLAN-002"]["revision_notes"]
    surplus = next(
        s for s in doc["declaration_surplus_records"]
        if s["declaration_surplus_id"] == "DS-004"
    )
    assert surplus["surplus_status"] != "PROVEN_NOT_IMPLEMENTED", (
        "FRD-008: DS-004 reports PROVEN_NOT_IMPLEMENTED for min_depth and "
        "risk/scoring weight keys while PLAN-001/PLAN-002 report IMPLEMENTED"
    )


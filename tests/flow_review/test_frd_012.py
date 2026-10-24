"""FRD-012: provenance and findings must agree with implemented plans."""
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


@pytest.mark.parametrize("surface", ["provenance", "FND-CL-002"])
@pytest.mark.xfail(strict=True, reason="FRD-012", raises=AssertionError)
def test_scan_narrative_matches_plan_status(tmp_path, monkeypatch, surface):
    trace = _isolated_trace(tmp_path, monkeypatch)
    doc = trace.scan()
    statuses = {
        p["plan_id"]: p["recertification_status"]
        for p in doc["implementation_plans"]
    }
    assert statuses["PLAN-001"] == statuses["PLAN-002"] == "IMPLEMENTED"
    if surface == "provenance":
        text = next(
            p["conclusion"] for p in doc["provenance_records"]
            if p["provenance_question"].startswith("IC-007 min_depth")
        )
    else:
        text = next(
            f["finding"] for f in doc["top_findings"]
            if f["id"] == "FND-CL-002"
        )
    stale = [
        phrase for phrase in ("PLAN-001 RECERTIFIED", "PLAN-002 REVISED")
        if phrase in text
    ]
    assert not stale, (
        f"FRD-012: {surface} contradicts IMPLEMENTED plan status: {text}"
    )


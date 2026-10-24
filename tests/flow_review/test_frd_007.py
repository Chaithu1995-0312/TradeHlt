"""FRD-007: generated next steps must agree with the plan table."""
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


@pytest.mark.xfail(strict=True, reason="FRD-007", raises=AssertionError)
def test_rendered_next_step_matches_implemented_plans(tmp_path, monkeypatch):
    trace = _isolated_trace(tmp_path, monkeypatch)
    doc = trace.scan()
    statuses = {
        p["plan_id"]: p["recertification_status"]
        for p in doc["implementation_plans"]
    }
    assert statuses["PLAN-001"] == statuses["PLAN-002"] == "IMPLEMENTED"
    rendered = trace.render_md(doc)
    assert "| PLAN-001 | **IMPLEMENTED** |" in rendered
    assert "| PLAN-002 | **IMPLEMENTED** |" in rendered
    next_step = rendered.split("## Next step", 1)[1]
    assert "with RECERTIFIED PLAN-001" not in next_step, (
        "FRD-007: Next step starts with RECERTIFIED PLAN-001 "
        "while its plan table says IMPLEMENTED: " + next_step.strip()
    )


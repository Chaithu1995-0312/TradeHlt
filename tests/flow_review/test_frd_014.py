"""FRD-014: a display literal cannot establish the scoring-weight anchor."""
import importlib.util
from pathlib import Path

import pytest


@pytest.mark.xfail(strict=True, reason="FRD-014", raises=AssertionError)
def test_display_literal_does_not_satisfy_scoring_weight_anchor(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "frd014_trace", repo / "scripts/governance/behavioral_constant_authority_trace.py"
    )
    trace = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trace)
    from config_layer import production_config

    monkeypatch.setattr(trace, "_REPO", tmp_path)
    monkeypatch.setattr(trace, "JSON_PATH", tmp_path / "trace.json")
    monkeypatch.setattr(trace, "MD_PATH", tmp_path / "trace.md")
    relative = "src/engines/scoring_engine.py"
    monkeypatch.setattr(trace, "_SPINE_REL_PATHS", [relative])
    path = tmp_path / relative
    path.parent.mkdir(parents=True)
    path.write_text("def display_version():\n    print(0.35)\n", encoding="utf-8")
    # Keep collection, classification, and scan's anchor calculation real.
    # Unrelated authority/plan helpers are isolated from the real repo.
    monkeypatch.setattr(trace, "_deep_traces", lambda: [])
    monkeypatch.setattr(trace, "_attach_traces", lambda scoped, deep: scoped)
    monkeypatch.setattr(trace, "_surfaces", lambda: {})
    monkeypatch.setattr(trace, "_recertify_plans", lambda adjudications: [])
    monkeypatch.setattr(trace, "_global_matches", lambda surfaces: [])
    monkeypatch.setattr(trace, "_semantic_relationships", lambda: [])
    monkeypatch.setattr(trace, "_surplus_records", lambda: [])
    monkeypatch.setattr(trace, "_repo_pin", lambda: "synthetic-fixture")
    monkeypatch.setattr(production_config, "get_active_version", lambda: "synthetic-fixture")
    examples = trace.BEHAVIORAL_CONSTANT_SCOPE_RULE["sur008_anchor"]["known_examples"]
    assert any("scoring_engine.score_weights default" in example for example in examples)
    doc = trace.scan()
    candidate, = doc["raw_candidates"]
    assert candidate["scope_status"] == "OUT_OF_SCOPE"
    assert candidate["scope_reason"] == "logging/display context"
    check, = [c for c in doc["population_summary"]["sur008_anchor_checks"]
              if c["requirement"] == "scoring_engine weights"]
    assert check["found"] is False, (
        "FRD-014: scoring_engine weights reported found with only an OUT_OF_SCOPE "
        "print(0.35), and no score_weights default or scoring computation"
    )

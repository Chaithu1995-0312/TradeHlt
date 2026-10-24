"""FRD-013: a guard threshold is behavioral even beside a loop expression."""
import importlib.util
from pathlib import Path

import pytest


@pytest.mark.xfail(strict=True, reason="FRD-013", raises=AssertionError)
def test_guard_threshold_beside_range_is_in_scope(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "frd013_trace", repo / "scripts/governance/behavioral_constant_authority_trace.py"
    )
    trace = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trace)
    monkeypatch.setattr(trace, "_REPO", tmp_path)
    monkeypatch.setattr(trace, "JSON_PATH", tmp_path / "trace.json")
    monkeypatch.setattr(trace, "MD_PATH", tmp_path / "trace.md")
    relative = "src/core/decision_engine.py"
    monkeypatch.setattr(trace, "_SPINE_REL_PATHS", [relative])
    path = tmp_path / relative
    path.parent.mkdir(parents=True)
    source = "def evaluate_guard(score):\n    return score >= 5 and any(i for i in range(3))\n"
    path.write_text(source, encoding="utf-8")
    # A mutation witness establishes the inclusion rule's guard-result criterion;
    # only the constant changes, with identical inputs and no config/data/RNG.
    original, changed = {}, {}
    exec(compile(source, str(path), "exec"), original)
    exec(compile(source.replace(">= 5", ">= 6"), str(path), "exec"), changed)
    assert original["evaluate_guard"](5) is True
    assert changed["evaluate_guard"](5) is False
    assert "guard result" in trace.BEHAVIORAL_CONSTANT_SCOPE_RULE["inclusion_test"]
    candidates = trace._enumerate_raw()
    threshold, = [c for c in candidates if c["value"] == 5]
    result = trace._classify_scope(threshold)
    assert result["scope_status"] == "IN_SCOPE", (
        "FRD-013: changing 5 changes the guard result, but line-wide range/for "
        f"matching classifies the threshold {result['scope_status']}: {result['scope_reason']}"
    )

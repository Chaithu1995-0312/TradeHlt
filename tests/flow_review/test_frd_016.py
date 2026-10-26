"""Regression proof for successful adjudication with missing evidence."""

import importlib.util
import json
from pathlib import Path
import shutil

import pytest


@pytest.mark.xfail(strict=True, reason="FRD-016", raises=AssertionError)
def test_missing_diagnostic_cannot_produce_successful_pass_package(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    monkeypatch.syspath_prepend(str(root / "src"))
    spec = importlib.util.spec_from_file_location(
        "frd016_builder", root / "scripts/governance/build_crt_architecture_adjudication_v1.py"
    )
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)

    governance = tmp_path / "docs/governance"
    governance.mkdir(parents=True)
    # Supply every other input; only the fail-reason measurement is absent.
    for relative in (
        "crt_xauusd_funnel_diagnostic-2026-07-14.json",
        "CRT_INPUT_AUTHORITY_MATRIX_V1.json",
        "CRT_TRANSITION_COVERAGE_MATRIX_V1.json",
        "xauusd_crt_baseline_trace/XAUUSD_CRT_BASELINE_TRACE_V1_FREEZE.json",
        "closure_authority_index.json",
        "crt_executable_state_graph.json",
    ):
        target = governance / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / "docs/governance" / relative, target)
    monkeypatch.setattr(builder, "ROOT", tmp_path)
    monkeypatch.setattr(builder, "PKG", governance / "crt_architecture_adjudication_v1")
    missing = governance / "crt_fail_reason_diagnostic-2026-07-14.json"
    assert not missing.exists()

    try:
        result = builder.main()
    except (FileNotFoundError, ValueError):
        # Explicit rejection before emitting a decision is a valid fail-closed result.
        assert not (builder.PKG / "ARCHITECTURE_DECISION_RECORD_V1.json").exists()
        return

    decision_path = builder.PKG / "ARCHITECTURE_DECISION_RECORD_V1.json"
    decision = json.loads(decision_path.read_text(encoding="utf-8")) if decision_path.exists() else {}
    gate = decision.get("GATES", {}).get("GATE_1_EVIDENCE_SUFFICIENCY")
    assert result != 0 and gate != "PASS" and decision.get("DECISION_STATUS") != "DECIDED", (
        f"Missing evidence must fail invocation and prevent a complete PASS decision; "
        f"got return={result}, evidence_gate={gate}, status={decision.get('DECISION_STATUS')}"
    )

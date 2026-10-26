"""Regression proof for destructive adjudication-builder reruns."""

import importlib.util
import json
from pathlib import Path
import shutil

import pytest


@pytest.mark.xfail(strict=True, reason="FRD-015", raises=AssertionError)
def test_repeated_build_preserves_input_names_and_config_ids(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    monkeypatch.syspath_prepend(str(root / "src"))
    spec = importlib.util.spec_from_file_location(
        "frd015_builder", root / "scripts/governance/build_crt_architecture_adjudication_v1.py"
    )
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)

    # Redirect only filesystem locations; all readers, writers and builders are real.
    governance = tmp_path / "docs/governance"
    governance.mkdir(parents=True)
    for relative in (
        "crt_xauusd_funnel_diagnostic-2026-07-14.json",
        "crt_fail_reason_diagnostic-2026-07-14.json",
        "CRT_TRANSITION_COVERAGE_MATRIX_V1.json",
        "xauusd_crt_baseline_trace/XAUUSD_CRT_BASELINE_TRACE_V1_FREEZE.json",
        "closure_authority_index.json",
        "crt_executable_state_graph.json",
    ):
        target = governance / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / "docs/governance" / relative, target)
    authority = governance / "CRT_INPUT_AUTHORITY_MATRIX_V1.json"
    authority.write_text(json.dumps({
        "architectural_finding": "Regression fixture in the original input schema",
        "inputs": [{
            "name": "close",
            "authority_owner_today": "RAW_OHLC_STREAM",
            "runtime_source_class": "MARKET_INPUT",
            "source_location": "candle.close",
        }],
        "config_keys": [{
            "config_key": "max_sweep_age_candles",
            "role": "sweep age policy",
            "guards": ["try_sweep_to_displacement"],
        }],
    }), encoding="utf-8")
    monkeypatch.setattr(builder, "ROOT", tmp_path)
    monkeypatch.setattr(builder, "PKG", governance / "crt_architecture_adjudication_v1")

    assert builder.main() == 0
    output = builder.PKG / authority.name
    first = json.loads(output.read_text(encoding="utf-8"))
    expected = [("CRT-IN-001", "close"), ("CRT-CFG-001", "max_sweep_age_candles")]
    assert [(row["input_id"], row["runtime_name"]) for row in first["inputs"]] == expected

    assert builder.main() == 0
    second = json.loads(output.read_text(encoding="utf-8"))
    assert [(row["input_id"], row["runtime_name"]) for row in second["inputs"]] == expected, (
        "Rebuilding must preserve runtime names and existing CRT-CFG identities"
    )

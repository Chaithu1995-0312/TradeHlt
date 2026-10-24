"""FRD-011: a missing declared spine module must prevent closure."""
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


@pytest.mark.xfail(strict=True, reason="FRD-011", raises=AssertionError)
def test_missing_declared_spine_prevents_closure(tmp_path, monkeypatch):
    trace = _isolated_trace(tmp_path, monkeypatch)
    assert len(trace._spine_paths()) == len(trace._SPINE_REL_PATHS)
    monkeypatch.setattr(
        trace, "_SPINE_REL_PATHS",
        [*trace._SPINE_REL_PATHS, "src/core/frd_missing_spine.py"],
    )
    doc = trace.scan()
    summary = doc["population_summary"]
    assert not (
        summary["CLOSURE_SCOPE_RESOLVED"]
        and summary["SPINE_MODULE_COUNT"] < len(trace._SPINE_REL_PATHS)
    ), (
        "FRD-011: missing declared spine was silently dropped; "
        f"closure=True, scanned={summary['SPINE_MODULE_COUNT']}, "
        f"declared={len(trace._SPINE_REL_PATHS)}"
    )


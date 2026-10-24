"""FRD-010: an unparseable declared spine module must prevent closure."""
import ast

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


@pytest.mark.xfail(strict=True, reason="FRD-010", raises=AssertionError)
def test_unparseable_spine_prevents_closure(tmp_path, monkeypatch):
    trace = _isolated_trace(tmp_path, monkeypatch)
    # Verify dormancy on today's complete spine before injecting malformed input.
    for path in trace._spine_paths():
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    broken = trace._spine_paths()[0]
    broken.write_text("def broken(:\n", encoding="utf-8")
    try:
        trace._enumerate_raw()
    except SyntaxError:
        return  # Rejecting malformed input is an acceptable fail-closed outcome.
    doc = trace.scan()
    assert doc["population_summary"]["CLOSURE_SCOPE_RESOLVED"] is False, (
        "FRD-010: declared malformed spine file was silently omitted; "
        "CLOSURE_SCOPE_RESOLVED=True"
    )


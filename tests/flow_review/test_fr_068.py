"""FR-068: an unknown governing flag must not silently certify execution."""
from types import SimpleNamespace

import pytest

from config_layer import model_resolver, production_bundle as bundle, production_config as prod


@pytest.mark.parametrize("config", [
    {"engine_runner": {}},
    {"engine_runner": {"rr_fusion": {"enabled": 1}}},
    {"engine_runner": {"rr_fusion": {"enabled": 0}}},
    {"engine_runner": {"rr_fusion": {"enabled": "false"}}},
], ids=["missing", "integer_one", "integer_zero", "string_false"])
@pytest.mark.xfail(strict=True, reason="FR-068")
def test_invalid_governing_flag_is_reported(config, tmp_path, monkeypatch):
    # Keep the registry/identity consistent so only the config uncertainty is at issue.
    monkeypatch.setattr(prod, "get_full_config_dict", lambda *a: config)
    monkeypatch.setattr(bundle, "list_model_families", lambda: ["rr_fusion"])
    monkeypatch.setattr(bundle, "_load_identity_doc", lambda root: {
        "rr_model": {"identity": {"identity_status": "selected_and_enabled"}}})
    monkeypatch.setattr(bundle, "resolve_model", lambda *a, **kw: SimpleNamespace(
        version="synthetic", artifact_path=tmp_path / "model", spine_wired=True,
        feature_schema_dim=1))
    monkeypatch.setattr(model_resolver, "enumerate_versions", lambda *a, **kw: [])
    result = bundle.load_production_bundle(repo_root=tmp_path, active_version="synthetic")
    member = result.members["rr_fusion"]
    assert member.config_enable_key == "engine_runner.rr_fusion.enabled"
    assert member.config_enabled is None
    assert member.divergences or not member.executes_checkpoint, (
        "unknown governing flag silently inherits identity and certifies execution", member)

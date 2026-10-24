"""FR-099: default-on applies to an absent section, not a missing registry."""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-099")
def test_layer_trace_does_not_enable_on_missing_registry(tmp_path, monkeypatch):
    from config_layer import production_config as prod
    from runtime.layer_trace import LayerTraceConfig

    monkeypatch.setattr(prod, "_get_registry_path", lambda *a, **kw: tmp_path / "missing.json")
    with pytest.raises(RuntimeError, match="PRODUCTION CONFIG NOT FOUND"):
        prod.get_prod_section("layer_trace", version="missing")
    with pytest.raises(RuntimeError, match="PRODUCTION CONFIG NOT FOUND"):
        LayerTraceConfig.from_prod_config(version="missing")

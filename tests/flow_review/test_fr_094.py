"""FR-094: missing registry is not an absent optional bridge section."""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-094")
def test_bridge_does_not_hide_missing_registry(tmp_path, monkeypatch):
    from config_layer import production_config as prod
    from runtime.bar_clock_bridge import BarClockConfig

    monkeypatch.setattr(prod, "_get_registry_path", lambda *a, **kw: tmp_path / "missing.json")
    with pytest.raises(RuntimeError, match="PRODUCTION CONFIG NOT FOUND"):
        prod.get_prod_section("bar_clock_bridge", version="missing")
    with pytest.raises(RuntimeError, match="PRODUCTION CONFIG NOT FOUND"):
        BarClockConfig.from_prod_config(version="missing")

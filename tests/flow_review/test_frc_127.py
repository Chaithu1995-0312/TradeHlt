"""FRC-127: registry routing metadata is not a model version."""
import json
import pytest
from _t040_support import sandbox, dashboard


@pytest.mark.xfail(strict=True, reason="FRC-127", raises=AssertionError)
def test_registry_metadata_is_not_a_model(dashboard, sandbox):
    models = sandbox / "models"
    models.mkdir()
    (models / "tradenet_registry.json").write_text(json.dumps({
        "v1": {"version": "v1", "model_file": "models/v1.pt"},
        "__active__": {"EURUSD": "v1"},
    }), encoding="utf-8")
    # Registry metadata shape is established by models/tradenet_registry.json.
    rows = dashboard.TradingDashboardAPI().tradenet_models_payload()["models"]
    assert [r["version"] for r in rows] == ["v1"], rows

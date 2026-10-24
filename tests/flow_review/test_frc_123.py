"""FRC-123: active status should agree with the dashboard's registry authority."""
import json
import pytest
from _t037_support import sandbox, dashboard


@pytest.mark.xfail(strict=True, reason="FRC-123", raises=AssertionError)
def test_status_active_model_agrees_with_registry(dashboard):
    d = dashboard
    run = d.MODELS_DIR / "XAUUSD" / "zz_latest"
    run.mkdir(parents=True)
    (run / "gaussian_unpromoted.json").write_text(json.dumps({"metrics": {"corr_expected_rr": 0.9}}))
    d.GAUSSIAN_REGISTRY.write_text(json.dumps({"approved": {"version": "approved", "active": True}}))
    api = d.TradingDashboardAPI()
    registry_active = api._gaussian_model_version()
    assert registry_active["version"] == "approved"
    assert api.status_payload("XAUUSD")["active_model_version"] == registry_active["version"]

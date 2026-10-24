"""FRC-119: generic registry promotion must preserve metadata like the Gaussian helper."""
import json
import pytest
from _t037_support import sandbox, dashboard


@pytest.mark.xfail(strict=True, reason="FRC-119", raises=AssertionError)
def test_promote_preserves_registry_metadata(dashboard, sandbox):
    path = sandbox / "registry.json"
    metadata = {"format_version": 1}
    path.write_text(json.dumps({"_meta": metadata, "v1": {"active": False}}))
    result = dashboard.TradingDashboardAPI()._promote_registry(path, "v1", "synthetic")
    assert result["ok"], result
    assert json.loads(path.read_text())["_meta"] == metadata

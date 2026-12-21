"""Dashboard Gaussian promotion moves only the target instrument's __active__ pointer."""
from __future__ import annotations

import json

import pytest

from src.control_plane import dashboard_api


def _entry(instrument, corr, active=False):
    return {"instrument": instrument, "active": active,
            "metrics": {"corr_expected_rr": corr, "calibration_error": 0.1}}


@pytest.fixture
def registry(tmp_path, monkeypatch):
    path = tmp_path / "models" / "gaussian_registry.json"
    path.parent.mkdir()
    path.write_text(json.dumps({
        "xau_old": _entry("XAUUSD", 0.20, active=True),
        "xau_new": _entry("XAUUSD", 0.25),
        "xau_worse": _entry("XAUUSD", 0.05),
        "eth_live": _entry("ETHUSDT", 0.30, active=True),
        "no_inst": {"active": False, "metrics": {"corr_expected_rr": 0.3}},
        "__active__": {"XAUUSD": "xau_old", "ETHUSDT": "eth_live"},
    }), encoding="utf-8")
    monkeypatch.setattr(dashboard_api, "GAUSSIAN_REGISTRY", path)
    api = dashboard_api.TradingDashboardAPI.__new__(dashboard_api.TradingDashboardAPI)
    return api, lambda: json.loads(path.read_text(encoding="utf-8"))


def test_promote_moves_the_runtime_pointer_for_that_instrument_only(registry):
    api, read = registry
    result = api.promote_model_payload("xau_new")
    assert result["ok"] and result["instrument"] == "XAUUSD"
    reg = read()
    assert reg["__active__"] == {"XAUUSD": "xau_new", "ETHUSDT": "eth_live"}
    assert reg["eth_live"]["active"] is True and reg["xau_old"]["active"] is False


def test_regression_guard_still_applies_unless_forced(registry):
    api, read = registry
    assert not api.promote_model_payload("xau_worse")["ok"]
    assert read()["__active__"]["XAUUSD"] == "xau_old"
    assert api.promote_model_payload("xau_worse", force=True)["ok"]
    assert read()["__active__"]["XAUUSD"] == "xau_worse"


@pytest.mark.parametrize("version", ["xau_old", "no_inst", "__active__", "missing"])
def test_refused_promotions_leave_the_registry_unchanged(registry, version):
    api, read = registry
    before = read()
    assert not api.promote_model_payload(version)["ok"]
    assert read() == before

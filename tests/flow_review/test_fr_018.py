"""FR-018: both reported config surfaces must belong to the requested version."""
from copy import deepcopy
import json
from pathlib import Path
import pytest


@pytest.mark.xfail(strict=True, reason="FR-018")
def test_compare_surfaces_uses_requested_router_version(monkeypatch, tmp_path):
    from config_layer import production_config as pc
    from config_layer.crt_config_provenance import compare_surfaces
    active = pc.get_active_version()
    root = Path(__file__).resolve().parents[2]
    document = json.loads((root / f"configs/production/{active}.json").read_text(encoding="utf-8"))
    requested = "FR018_requested"
    other = deepcopy(document)
    # All checked-in FOREX router profiles currently match. Give two valid versioned
    # inputs distinct profile values without editing any real production config.
    key = "body_ratio_min"
    other["market_router"]["classes"]["FOREX"][key] = 0.61
    assert document["market_router"]["classes"]["FOREX"][key] != 0.61
    (tmp_path / f"{active}.json").write_text(json.dumps(document), encoding="utf-8")
    (tmp_path / f"{requested}.json").write_text(json.dumps(other), encoding="utf-8")
    monkeypatch.setattr(pc, "_get_registry_path", lambda version, registry_dir=None: tmp_path / f"{version}.json")
    monkeypatch.setattr(pc, "PROD_VERSION", active)
    report = compare_surfaces("XAUUSD", version=requested)
    assert report["version"] == requested
    prod = pc.load_prod_config_from_registry(requested, "XAUUSD")
    expected = {k: [v, getattr(prod, k)] for k, v in other["market_router"]["classes"]["FOREX"].items()
                if getattr(prod, k) != v}
    assert report["router_profile"]["differs_from_prod"] == expected, (
        f"requested profile=0.61; reported={report['router_profile']['differs_from_prod']}; expected={expected}")

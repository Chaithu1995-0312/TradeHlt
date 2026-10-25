"""FRC-283: feature_schema v5 read-side alias maps candles_since_retest to sweep slot."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, ROOT, write_model


@pytest.mark.xfail(strict=True, reason="FRC-283", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.composition import load_legacy_composition
    obj = json.loads((ROOT / "model.json").read_text())
    m = load_legacy_composition(write_model(sandbox, obj))
    own_keys = {k: 1. for k in obj["feature_order"]}
    try:
        pred = m.predict(own_keys)
    except KeyError as exc:
        raise AssertionError(f"Artifact cannot consume its own declared keys: {exc}") from exc
    assert 0 <= pred.confidence <= 1


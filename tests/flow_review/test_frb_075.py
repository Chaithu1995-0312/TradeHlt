"""FRB-075: registered rulepack versions promise immutable thresholds."""
import pytest

from research.episodes import events


@pytest.mark.xfail(strict=True, reason="FRB-075")
def test_registered_rulepack_detaches_nested_caller_params(monkeypatch):
    monkeypatch.setattr(events, "RULEPACKS", {})
    params = {"r_thresholds": [1.0]}
    pack = events.Rulepack("frb075", ("REACHED_R",), params)
    events.register_rulepack(pack)
    original_hash = events.RULEPACKS["frb075"].hash()
    params["r_thresholds"].append(2.0)
    assert events.RULEPACKS["frb075"].hash() == original_hash, (
        "caller mutation changed a registered immutable rulepack version"
    )

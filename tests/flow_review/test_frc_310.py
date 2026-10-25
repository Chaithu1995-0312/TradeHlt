"""FRC-310: Spec C.1 identity lock: bundle train identities must survive load into metadata."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, bundle


@pytest.mark.xfail(strict=True, reason="FRC-310", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.model_bundle import load_composition_from_bundle
    root = bundle(sandbox)
    m = load_composition_from_bundle(root)
    ids = m.metadata().train_feature_identities
    assert [x.name for x in ids] == ["a", "b"], ids


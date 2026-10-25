"""FRC-311: Spec IFeatureEncoder must enforce artifact identity list/order/hash, not fill from runtime."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, features


@pytest.mark.xfail(strict=True, reason="FRC-311", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from features.feature_schema import CANONICAL_FEATURES
    from bitnet.composition import build_synthetic_bitlinear_envelope, load_bitlinear_composition
    obj = build_synthetic_bitlinear_envelope(input_dim=len(CANONICAL_FEATURES), hidden_dim=2, latent_dim=2,
        n_residual_blocks=0, feature_names=list(CANONICAL_FEATURES))
    obj["encoder"] = {"feature_order_hash": ""}
    rejected(lambda: load_bitlinear_composition(obj))


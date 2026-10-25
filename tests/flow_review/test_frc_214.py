"""FRC-214: trainer.StandardScaler requires inference to use the same saved standardisation."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-214", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training.trade_net_v2 import TradeNetV2
    import torch
    m = TradeNetV2.__new__(TradeNetV2)
    m._v1_n_features = 2
    class BrokenScaler:
        def transform_one(self, vec):
            raise ValueError("broken scaler")
    m._v1_scaler = BrokenScaler()
    seen = []
    def model(x):
        seen.append(x.tolist())
        return torch.tensor(.8)
    m._v1_model = model
    try:
        result = m._predict_legacy([1., 2.])
    except ValueError:
        return
    assert result is None and not seen, (result, seen)


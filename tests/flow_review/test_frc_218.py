"""FRC-218: trainer scaler contract requires the saved scaler for legacy inference."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-218", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import torch
    from training import trainer
    from training.trade_net_v2 import TradeNetV2
    path = sandbox / "legacy.pth"
    model = trainer._build_model()
    torch.save(model.state_dict(), path)
    (sandbox / "legacy_scaler.json").write_text("{broken", encoding="utf-8")
    m = TradeNetV2(path)
    assert m._mode == "missing", (m._mode, m._v1_scaler)


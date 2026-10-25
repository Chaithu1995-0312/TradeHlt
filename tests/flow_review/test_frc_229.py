"""FRC-229: run_gaussian_update step 3 requires a temporal training prefix."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, gaussian_pairs, stop_gaussian_at_train


@pytest.mark.xfail(strict=True, reason="FRC-229", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training.train_pipeline import run_gaussian_update
    path = gaussian_pairs(sandbox, reverse=True)
    captured, Stop = stop_gaussian_at_train(monkeypatch)
    try:
        run_gaussian_update([path], "probe", promote=False)
    except Stop:
        pass
    assert captured["y"] == [float(i % 3 - 1) for i in range(1, 31)], captured


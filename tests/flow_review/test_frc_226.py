"""FRC-226: dataset_validator promises outcome completeness; missing outcomes cannot become synthetic small wins."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, gaussian_pairs, stop_gaussian_at_train


@pytest.mark.xfail(strict=True, reason="FRC-226", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training.train_pipeline import run_gaussian_update
    path = gaussian_pairs(sandbox, missing_rr=True)
    captured, Stop = stop_gaussian_at_train(monkeypatch)
    try:
        run_gaussian_update([path], "probe", promote=False)
    except Stop:
        pass
    except ValueError:
        return
    # First source EXIT has no RR; all other outcomes are real.
    assert len(captured["y"]) < 30, captured["y"]


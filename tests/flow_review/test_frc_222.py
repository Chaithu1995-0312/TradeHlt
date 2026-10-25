"""FRC-222: train_pipeline module flow and training-calibration topic require Phase-5 before approval."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features


@pytest.mark.xfail(strict=True, reason="FRC-222", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training import train_pipeline as p
    records = [{"features": list(features().values()), "label": i % 2} for i in range(p.MIN_RECORDS_TO_TRAIN)]
    path = sandbox / "data.json"
    path.write_text(json.dumps(records))
    try:
        result = p.run_training_pipeline(str(path), lambda X, y: {"trained": True})
    except (ValueError, RuntimeError):
        return
    assert result.get("calibration", {}).get("integration_approved") is True, result


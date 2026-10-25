"""FRC-223: make_calibration_fn documents y_rr as raw pnl_rr_net, not binary labels."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features


@pytest.mark.xfail(strict=True, reason="FRC-223", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training import train_pipeline as p
    records = [{"features": list(features().values()), "label": i % 2, "pnl_rr_net": (-2. if i % 2 == 0 else 3.)}
               for i in range(p.MIN_RECORDS_TO_TRAIN)]
    path = sandbox / "data.json"
    path.write_text(json.dumps(records))
    captured = []
    def calibration(X, y):
        captured.extend(y)
        return {"integration_approved": True}
    p.run_training_pipeline(str(path), lambda X, y: {}, calibration_fn=calibration)
    assert captured == [r["pnl_rr_net"] for r in records], captured


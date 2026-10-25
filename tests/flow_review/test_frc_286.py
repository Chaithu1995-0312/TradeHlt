"""FRC-286: feature_schema supports legacy read-side aliases; shipped legacy artifact must load by declared names."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, ROOT, rejected, write_model


@pytest.mark.xfail(strict=True, reason="FRC-286", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.bitnet_runner import BitNetRunner
    path = write_model(sandbox, json.loads((ROOT / "model.json").read_text()))
    config = {"debug_mode": False, "bitnet_thresholds_path": str(sandbox / "thresholds.json"), "default_threshold": .5}
    try:
        runner = BitNetRunner(path, instrument="EURUSD", config=config)
    except RuntimeError as exc:
        raise AssertionError(f"Shipped model rejected: {exc}") from exc
    assert runner.expected_input_dim == 6


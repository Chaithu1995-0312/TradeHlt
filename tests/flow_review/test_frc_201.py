"""FRC-201: stage1 duration_bucket documents non-numeric as INVALID; replay requires a valid duration."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, stage_record, stage_transform


@pytest.mark.xfail(strict=True, reason="FRC-201", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    raw = stage_record()
    raw["duration_candles"] = "not-a-duration"
    record, reason = stage_transform(raw)
    assert record is None or (record["duration_bucket_label"] == "INVALID" and not record["metadata"]["replay_ready"]), record


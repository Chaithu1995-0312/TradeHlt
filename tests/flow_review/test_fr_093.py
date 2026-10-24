"""FR-093: a bridge described as per-run must not mix two run identities."""
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FR-093")
def test_bridge_artifact_contains_only_its_run(tmp_path):
    from runtime.bar_clock_bridge import BarClockConfig, BarClockBridgeEmitter

    cfg = BarClockConfig(True, "1.0.0", str(tmp_path), "_bar_identity.jsonl", 1)
    for run_id in ("first", "second"):
        emitter = BarClockBridgeEmitter(cfg, run_id=run_id, instrument="XAUUSD",
                                       timeframe="M15", corpus_hash="a" * 64)
        emitter.emit(candle=SimpleNamespace(timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc)),
                     bar_index=0, engine_candle_index=0)
        manifest = emitter.close()
    rows = [json.loads(line) for line in emitter.path.read_text().splitlines()]
    assert {row["run_id"] for row in rows} == {"second"}, "per-run bridge retained prior run rows"
    assert len(rows) == manifest["rows"]

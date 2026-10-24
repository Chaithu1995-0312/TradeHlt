"""FR-063: snapshot age must use one clock across warmup and engine bars."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from config_layer.crt_engine_v2 import Candle
from config_layer import production_config as prod
from features.smc.fvg import find_active_fvg
from runtime.bar_structure_snapshot import BarStructureEmitter, SnapshotConfig
from tests.helpers.crt_config import crt_engine_for_test


@pytest.mark.xfail(strict=True, reason="FR-063")
def test_fvg_age_uses_occupancy_clock_after_warmup(tmp_path, monkeypatch):
    registry_dir = Path(prod.PRODUCTION_REGISTRY_DIR).resolve()
    monkeypatch.setattr(prod, "_get_registry_path",
                        lambda version, *a, **kw: registry_dir / f"{version}.json")
    monkeypatch.chdir(tmp_path)
    cfg = SnapshotConfig(True, "1.0.0", str(tmp_path), ".jsonl", 100, True,
                         {}, 0.1, 8, True)
    emitter = BarStructureEmitter(
        cfg, run_id="synthetic", instrument="XAUUSD", timeframe="M15",
        corpus_path="synthetic", corpus_hash="0" * 64, config_version="test",
        config_hash="test", swing_window=2, smc_max_window=100,
        timestamp_basis="UTC", objective_gate_enabled=False,
        objective_gate_mode="allow_exists_only", parent_timeframe=None,
        htf_thresholds=None, feature_schema_version="test", feature_schema_hash="test")
    engine = crt_engine_for_test()
    start = datetime(2026, 1, 5, tzinfo=timezone.utc)
    # Two flat warmup bars, then a three-bar bullish gap. The middle live bar
    # occupies position 3; its engine index has a different origin.
    for i in range(2):
        emitter.emit_warmup(Candle(start + timedelta(minutes=15*i),
                                   100, 101, 99, 100, index=i), i)
    live = []
    for occupancy, (lo, hi) in enumerate([(99, 101), (100, 104), (103, 105)], 2):
        candle = Candle(start + timedelta(minutes=15*occupancy),
                        lo + 1, hi, lo, lo + 1, index=occupancy)
        engine.process_candle(candle, "HTF-test", bar_features=None)
        emitter._advance_window(candle)
        live.append(candle)
    zone = find_active_fvg(emitter._window)
    assert zone is not None
    assert zone.formed_at_index == live[1].index  # producer's index contract
    record = emitter._smc_block(live[-1].close, 1.0, 4, None, None)
    assert record["fvg_present"] is True
    assert record["fvg_age_bars"] == 1, record

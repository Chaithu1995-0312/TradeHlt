"""FR-063: snapshot zone age uses ONE clock -- the CRT engine's candle counter.

User decision 2026-10-30: zone age = number of CLOSED bars since the zone's formation bar,
measured on the engine's candle counter (the index `process_candle` stamps) on BOTH sides.
The formation bar itself is age 0. Warmup/INIT bars (never processed by the engine) are stamped
on the engine clock by counting closed bars back from the first live bar.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config_layer.crt_engine_v2 import Candle
from config_layer import production_config as prod
from features.smc.fvg import find_active_fvg
from runtime.bar_structure_snapshot import BarStructureEmitter, SnapshotConfig
from tests.helpers.crt_config import crt_engine_for_test

START = datetime(2026, 1, 5, tzinfo=timezone.utc)


def _emitter(tmp_path, monkeypatch):
    registry_dir = Path(prod.PRODUCTION_REGISTRY_DIR).resolve()
    monkeypatch.setattr(prod, "_get_registry_path",
                        lambda version, *a, **kw: registry_dir / f"{version}.json")
    monkeypatch.chdir(tmp_path)
    cfg = SnapshotConfig(True, "1.0.0", str(tmp_path), ".jsonl", 100, True,
                         {}, 0.1, 8, True)
    return BarStructureEmitter(
        cfg, run_id="synthetic", instrument="XAUUSD", timeframe="M15",
        corpus_path="synthetic", corpus_hash="0" * 64, config_version="test",
        config_hash="test", swing_window=2, smc_max_window=100,
        timestamp_basis="UTC", objective_gate_enabled=False,
        objective_gate_mode="allow_exists_only", parent_timeframe=None,
        htf_thresholds=None, feature_schema_version="test", feature_schema_hash="test")


def _bar(pos, lo, hi):
    return Candle(START + timedelta(minutes=15 * pos), lo + 1, hi, lo, lo + 1, index=pos)


def test_fvg_age_uses_engine_clock_after_warmup(tmp_path, monkeypatch):
    emitter = _emitter(tmp_path, monkeypatch)
    engine = crt_engine_for_test()
    # Two flat warmup bars (loader indexes), then a three-bar bullish gap on live bars. The
    # engine restamps live bars from its own origin, which overlaps the loader indexes.
    for i in range(2):
        emitter.emit_warmup(Candle(START + timedelta(minutes=15 * i),
                                   100, 101, 99, 100, index=i), i)
    live = []
    for occupancy, (lo, hi) in enumerate([(99, 101), (100, 104), (103, 105)], 2):
        candle = _bar(occupancy, lo, hi)
        engine.process_candle(candle, "HTF-test", bar_features=None)
        emitter._advance_window(candle)
        live.append(candle)
    window_idx = [c.index for c in emitter._window]
    assert window_idx == list(range(window_idx[0], window_idx[0] + len(window_idx)))  # one clock
    zone = find_active_fvg(emitter._window)
    assert zone is not None
    assert zone.formed_at_index == live[1].index  # engine index of the formation bar
    record = emitter._smc_block(live[-1].close, 1.0, None, None)
    assert record["fvg_present"] is True
    assert record["fvg_formed_at_index"] == live[1].index
    assert record["fvg_age_bars"] == live[-1].index - live[1].index == 1, record


def test_fvg_formed_during_warmup_ages_in_closed_bars(tmp_path, monkeypatch):
    emitter = _emitter(tmp_path, monkeypatch)
    engine = crt_engine_for_test()
    # Bullish gap [101, 103] formed in warmup at w[1]; live bars stay above it (unfilled).
    warm = [_bar(p, lo, hi) for p, (lo, hi) in enumerate([(99, 101), (100, 104), (103, 105)])]
    for i, c in enumerate(warm):
        emitter.emit_warmup(c, i)
    # As `initialise_range` does with a 16-candle seed: the counter origin is len(seed) - 1,
    # unrelated to the loader/occupancy positions above.
    engine.state.current_candle_index = 15
    live = []
    for occupancy in (3, 4):
        candle = _bar(occupancy, 104, 106)
        engine.process_candle(candle, "HTF-test", bar_features=None)
        emitter._advance_window(candle)
        live.append(candle)
    record = emitter._smc_block(live[-1].close, 1.0, None, None)
    assert record["fvg_present"] is True
    # Closed bars since the formation bar w[1]: w[2], live[0], live[1] -> 3.
    assert record["fvg_age_bars"] == 3, record
    assert [c.index for c in live] == [16, 17]
    assert record["fvg_formed_at_index"] == 14  # engine clock, counted back from live[0]=16
    # The caller's warmup candles are not mutated (observation only).
    assert [c.index for c in warm] == [0, 1, 2]

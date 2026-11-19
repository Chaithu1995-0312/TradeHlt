"""CRT consumes canonical EMA measurements; it owns no EMA recurrence."""
from datetime import datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from config_layer.crt_engine_v2 import Candle, CRTState, Direction, EngineState, Range, UltronRiskEngine
from config_layer.state_identity import RejectReason
from features.bar_feature_frame import BarFeatureFrame
from features.feature_pipeline import FeaturePipeline
from features.feature_schema import CANONICAL_FEATURE_DIM, FEATURE_INDEX_MAP
from features.market_calendar import UTC_CALENDAR
from tests.helpers.crt_config import bar_features_for_test, crt_config_for_test, crt_engine_for_test


def _engine(monkeypatch, **config):
    engine = crt_engine_for_test(crt_config_for_test(**config))
    monkeypatch.setattr(engine.reset_lg, "should_reset", lambda *a: (False, ""))
    monkeypatch.setattr(engine.constructor, "step", lambda *a: SimpleNamespace(retest_confirmed=False))
    return engine


def _candle(i=0):
    return Candle(datetime(2026, 1, 5, 8) + timedelta(minutes=15 * i),
                  open=100.0, high=106.0, low=99.0, close=105.0, volume=1.0)


def test_process_uses_real_pipeline_emas_and_ignores_legacy_periods(monkeypatch):
    candles = [_candle(i) for i in range(30)]
    for i, candle in enumerate(candles):
        candle.high = 150.0
        candle.close = 100.0 + i
    raw = pd.DataFrame({
        "timestamp": [c.timestamp for c in candles],
        "open": 100.0, "high": 150.0, "low": 99.0,
        "close": [100.0 + i for i in range(30)], "volume": 1.0, "atr_relative": 0.01,
    })
    pipeline = FeaturePipeline(raw, calendar=UTC_CALENDAR)   # the frame is synthetic: no corpus calendar tag
    pipeline.compute_canonical_ema_features()
    vectors = np.zeros((len(raw), CANONICAL_FEATURE_DIM))
    for name in ("ema_fast", "ema_slow"):
        vectors[:, FEATURE_INDEX_MAP[name]] = pipeline.df[name]
    frame = BarFeatureFrame.from_enriched(pipeline.df, vectors)
    # Deliberately incompatible legacy periods cannot change the canonical measurements.
    engine = _engine(monkeypatch, ema_fast=1, ema_slow=100)
    for candle in candles:
        supplied = frame.for_candle(candle)
        engine.process_candle(candle, "T", bar_features=supplied)
        assert engine.state.ema_fast_val == supplied["ema_fast"]
        assert engine.state.ema_slow_val == supplied["ema_slow"]
        assert engine.get_live_metrics()["live_ema_fast"] == supplied["ema_fast"]
    assert not hasattr(engine.state, "update_emas")


def test_confirmation_does_not_update_supplied_values_again(monkeypatch):
    engine = _engine(monkeypatch, soft_conf_max_candles=100)
    engine.state.current_state = CRTState.RETEST
    engine.state.evaluating_soft_conf = True
    observed = []
    def reject(state, candle):
        observed.append((state.ema_fast_val, state.ema_slow_val))
        return False, RejectReason.LOW_SCORE, 0.0
    monkeypatch.setattr(engine.risk, "approve_with_soft_conf", reject)
    for i, pair in enumerate(((101.25, 100.5), (99.75, 100.25))):
        engine.process_candle(_candle(i), "T",
                              bar_features=bar_features_for_test(ema_fast=pair[0], ema_slow=pair[1]))
    assert observed == [(101.25, 100.5), (99.75, 100.25)]


@pytest.mark.parametrize("features", [
    None, {}, {"ema_fast": 1.0}, {"ema_fast": None, "ema_slow": 1.0},
    {"ema_fast": float("nan"), "ema_slow": 1.0},
    {"ema_fast": 1.0, "ema_slow": float("inf")},
    {"ema_fast": "invalid", "ema_slow": 1.0},
])
def test_missing_current_emas_clear_previous_values_and_reject(features):
    state = EngineState()
    state.bind_canonical_emas({"ema_fast": 101.0, "ema_slow": 100.0})
    state.bind_canonical_emas(features)
    assert state.ema_fast_val is None and state.ema_slow_val is None
    risk = UltronRiskEngine(crt_config_for_test())
    assert risk.approve_with_soft_conf(state, _candle()) == (False, RejectReason.LOW_SCORE, 0.0)
    with pytest.raises(ValueError, match="canonical EMA"):
        risk.compute_soft_confirmation(_candle(), state)


def test_process_clears_ema_when_feature_row_is_absent(monkeypatch):
    engine = _engine(monkeypatch)
    engine.process_candle(_candle(), "T", bar_features=bar_features_for_test())
    engine.process_candle(_candle(1), "T", bar_features=None)
    assert engine.get_live_metrics()["live_ema_fast"] is None
    assert engine.get_live_metrics()["live_ema_slow"] is None


@pytest.mark.parametrize("direction", [Direction.LONG, Direction.SHORT])
def test_confirmation_score_reads_the_canonical_direction(direction):
    state = EngineState()
    state.direction = direction
    state.atr_abs = 2.0
    state.active_range = Range(h_ref=106.0, l_ref=99.0, equilibrium=102.5,
                              formed_at=_candle().timestamp, htf_candle_id="T", session="LONDON")
    state.displacement_candle = _candle()
    risk = UltronRiskEngine(crt_config_for_test())
    aligned = (101.0, 100.0) if direction == Direction.LONG else (100.0, 101.0)
    state.bind_canonical_emas(dict(zip(("ema_fast", "ema_slow"), aligned)))
    aligned_score = risk.compute_soft_confirmation(_candle(), state)
    state.bind_canonical_emas(dict(zip(("ema_fast", "ema_slow"), reversed(aligned))))
    assert aligned_score > risk.compute_soft_confirmation(_candle(), state)

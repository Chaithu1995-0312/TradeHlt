"""The actual ATR producer issues observations without changing its calculation."""
from dataclasses import FrozenInstanceError, fields

import pytest

from config_layer.crt_engine_v2 import EngineState
from config_layer.crt_setup_context import SETUP_FIELDS
from runtime.crt_baseline_trace import snapshot_engine_state
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_constructor import _engine, _candle


def _bars(count):
    bars = [_candle(i, 100, 101, 99, 100.5) for i in range(count)]
    for i, bar in enumerate(bars):
        bar.index = i
    return bars


@pytest.mark.parametrize("count", [0, 1, 2, 14, 15, 42, 60])
def test_wrapper_matches_canonical_value_across_warmup_and_window_sizes(count):
    engine = _engine()
    bars = _bars(count)
    expected = engine.detector.compute_atr(bars, engine.config.atr_period)
    value, observation = engine.detector.compute_atr_with_provenance(bars, engine.config.atr_period)
    assert value == expected
    if not bars:
        assert observation is None
    else:
        assert observation.value == expected
        assert observation.bar_index == bars[-1].index
        assert observation.bar_timestamp == bars[-1].timestamp
        assert observation.period == engine.config.atr_period
        assert observation.units == "price"


def test_wrapper_calls_canonical_calculation_once(monkeypatch):
    engine = _engine()
    calls = []
    bars = _bars(2)

    def compute(candles, period):
        calls.append((candles, period))
        return 2.5

    monkeypatch.setattr(engine.detector, "compute_atr", compute)
    value, observation = engine.detector.compute_atr_with_provenance(bars, 14)
    assert calls == [(bars, 14)]
    assert value == observation.value == 2.5


def test_seed_and_each_live_bar_issue_records_consumed_by_inspection():
    engine = _engine()
    bars = _bars(4)
    engine.initialise_range(bars[:2], "HTF-1", "LONDON")
    first = engine.state.atr_observation
    assert first.value == engine.state.atr_abs
    assert engine.constructor.inspect_inputs(bars[1]).accepted
    engine._buffer_cap = 2
    for bar in bars[2:]:
        previous = engine.state.atr_observation
        engine.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())
        current = engine.state.atr_observation
        assert current is not previous
        assert current.value == engine.state.atr_abs
        assert current.bar_index == bar.index == engine.state.current_candle_index
        assert current.bar_timestamp == bar.timestamp
        assert engine.constructor.inspect_inputs(bar).accepted
        stale = engine.constructor.inspect_inputs(bar, atr=previous)
        assert any(issue.code == "ATR_BAR_MISMATCH" for issue in stale.issues)
    assert len(engine.candle_buffer) == 2
    assert first.bar_index == 1
    with pytest.raises(FrozenInstanceError):
        first.value = 99


def test_warmup_zero_is_recorded_truthfully_and_strict_inspection_rejects_it():
    engine = _engine()
    bar = _bars(1)[0]
    engine.initialise_range([bar], "HTF-1", "LONDON")
    assert engine.state.atr_abs == engine.state.atr_observation.value == 0.0
    result = engine.constructor.inspect_inputs(bar)
    assert any(issue.code == "INVALID_ATR_VALUE" for issue in result.issues)
    assert not any(issue.code == "MISSING_ATR_PROVENANCE" for issue in result.issues)


def test_policy_cannot_relabel_the_actual_producer():
    engine = _engine()
    bars = _bars(2)
    engine.initialise_range(bars, "HTF-1", "LONDON")
    engine.constructor.policy["profiles"]["engine_compatible"]["atr_producer"]["id"] = "feature_atr"
    result = engine.constructor.inspect_inputs(bars[-1])
    assert engine.state.atr_observation.producer_id == "engine_sma_true_range_v1"
    assert any(issue.field == "atr.producer_id" and issue.code == "ATR_PRODUCER_MISMATCH"
               for issue in result.issues)


def test_engine_value_modified_without_new_observation_is_detected():
    engine = _engine()
    bars = _bars(2)
    engine.initialise_range(bars, "HTF-1", "LONDON")
    engine.state.atr_abs = 999.0
    result = engine.constructor.inspect_inputs(bars[-1])
    assert any(issue.code == "ATR_VALUE_MISMATCH" for issue in result.issues)


def test_observation_is_not_setup_memory_or_a_legacy_state_output():
    engine = _engine()
    field = next(f for f in fields(EngineState) if f.name == "atr_observation")
    assert field.kw_only and not field.compare and not field.repr
    assert "atr_observation" not in SETUP_FIELDS
    before = snapshot_engine_state(engine.state)
    _, observation = engine.detector.compute_atr_with_provenance(_bars(2), 14)
    engine.state.atr_observation = observation
    assert snapshot_engine_state(engine.state) == before
    assert engine.state == EngineState()
    assert "atr_observation" not in repr(engine.state)

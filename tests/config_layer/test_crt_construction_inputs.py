"""Strict input readiness is explicit, immutable and independent of legacy dispatch."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta, timezone

import pytest

from config_layer.crt_construction_inputs import (
    ATRObservation, inspect_construction_inputs,
)
from config_layer.state_identity import CRTState, Direction
from tests.test_crt_constructor import _engine, _bar, _candle


def _ready():
    engine = _engine()
    candle = _bar(engine, 2)
    engine.candle_buffer = [_candle(1, 100, 101, 99, 100), candle]
    engine.state.atr_abs = engine.detector.compute_atr(engine.candle_buffer, engine.config.atr_period)
    contract = engine.constructor.policy["profiles"]["engine_compatible"]["atr_producer"]
    atr = ATRObservation(
        value=engine.state.atr_abs, producer_id=contract["id"], period=engine.config.atr_period,
        smoothing=contract["smoothing"], warmup=contract["warmup"],
        alignment=contract["alignment"], availability=contract["availability"],
        units="price", bar_index=candle.index, bar_timestamp=candle.timestamp,
    )
    return engine, candle, atr


def _inspect(inputs, engine):
    return inspect_construction_inputs(
        inputs, atr_contract=engine.constructor.policy["profiles"]["engine_compatible"]["atr_producer"],
        atr_period=engine.config.atr_period,
    )


def test_actual_engine_atr_can_be_inspected_without_advancing_setup():
    engine, candle, atr = _ready()
    before = deepcopy(engine.state)
    admission = engine.constructor.inspect_inputs(candle, atr=atr)
    assert admission.accepted and admission.issues == ()
    assert engine.state == before
    assert admission.inputs.engine_atr_abs == atr.value
    with pytest.raises(FrozenInstanceError):
        admission.inputs.candle_close = 300
    with pytest.raises(FrozenInstanceError):
        atr.units = "relative"


@pytest.mark.parametrize("value", [None, 0, -1, float("nan"), float("inf"), True, "2.0"])
def test_strict_atr_has_no_zero_coercion_or_missing_fallback(value):
    engine, candle, atr = _ready()
    engine.state.atr_abs = value
    result = engine.constructor.inspect_inputs(candle, atr=replace(atr, value=value))
    assert not result.accepted
    assert any(issue.code == "INVALID_ATR_VALUE" for issue in result.issues)
    assert engine.state.atr_abs is value


def test_missing_provenance_is_reported_even_for_a_positive_engine_value():
    engine, candle, _ = _ready()
    result = engine.constructor.inspect_inputs(candle)
    assert [issue.code for issue in result.issues] == ["MISSING_ATR_PROVENANCE"]


@pytest.mark.parametrize("field,value,code", [
    ("producer_id", "feature_atr_times_close", "ATR_PRODUCER_MISMATCH"),
    ("smoothing", "exponential", "ATR_PRODUCER_MISMATCH"),
    ("warmup", "full_window_only", "ATR_PRODUCER_MISMATCH"),
    ("alignment", "previous_candle", "ATR_PRODUCER_MISMATCH"),
    ("availability", "intrabar", "ATR_PRODUCER_MISMATCH"),
    ("period", 7, "ATR_PERIOD_MISMATCH"),
    ("period", True, "ATR_PERIOD_MISMATCH"),
    ("units", "close_relative", "ATR_UNITS_MISMATCH"),
    ("value", 99, "ATR_VALUE_MISMATCH"),
    ("bar_index", 1, "ATR_BAR_MISMATCH"),
    ("bar_index", True, "ATR_BAR_MISMATCH"),
])
def test_matching_number_does_not_substitute_for_matching_atr_provenance(field, value, code):
    engine, candle, atr = _ready()
    result = engine.constructor.inspect_inputs(candle, atr=replace(atr, **{field: value}))
    assert not result.accepted and any(issue.code == code for issue in result.issues)


def test_previous_or_future_bar_atr_is_not_admitted():
    engine, candle, atr = _ready()
    for offset in (-15, 15):
        result = engine.constructor.inspect_inputs(
            candle, atr=replace(atr, bar_timestamp=candle.timestamp + timedelta(minutes=offset)))
        assert any(issue.code == "ATR_BAR_MISMATCH" for issue in result.issues)


@pytest.mark.parametrize("state", [CRTState.SWEEP, CRTState.DISPLACEMENT, CRTState.EXPANSION])
@pytest.mark.parametrize("direction", [Direction.NONE, None, "LONG", 1])
def test_directional_states_require_an_actual_direction(state, direction):
    engine, candle, atr = _ready()
    engine.state.current_state = state
    engine.state.direction = direction
    result = engine.constructor.inspect_inputs(candle, atr=atr)
    assert any(issue.code == "INVALID_SETUP_DIRECTION" for issue in result.issues)


def test_shadow_uses_pending_direction_and_does_not_restore_or_consume_it():
    engine, candle, atr = _ready()
    engine.state.current_state = CRTState.SHADOW_PENDING
    engine.state.direction = Direction.NONE
    engine.state.pending_displacement_dir = Direction.SHORT
    before = deepcopy(engine.state)
    result = engine.constructor.inspect_inputs(candle, atr=atr)
    assert result.accepted and result.inputs.direction == Direction.SHORT
    assert engine.state == before


@pytest.mark.parametrize("field,value,code", [
    ("candle_open", float("nan"), "INVALID_CANDLE_VALUE"),
    ("candle_close", True, "INVALID_CANDLE_VALUE"),
    ("candle_low", "99", "INVALID_CANDLE_VALUE"),
    ("candle_high", 98, "INVALID_CANDLE_BOUNDS"),
    ("candle_low", 102, "INVALID_CANDLE_BOUNDS"),
    ("candle_index", True, "INVALID_BAR_INDEX"),
    ("candle_index", -1, "INVALID_BAR_INDEX"),
    ("engine_index", 3, "BAR_INDEX_MISMATCH"),
])
def test_bad_candle_and_clock_inputs_have_specific_reasons(field, value, code):
    engine, candle, atr = _ready()
    inputs = engine.constructor.inspect_inputs(candle, atr=atr).inputs
    result = _inspect(replace(inputs, **{field: value}), engine)
    assert not result.accepted and any(issue.code == code for issue in result.issues)


def test_utc_bar_labels_are_required_without_timezone_inference():
    engine, candle, atr = _ready()
    for stamp in (None, candle.timestamp.replace(tzinfo=None),
                  candle.timestamp.astimezone(timezone(timedelta(hours=5, minutes=30)))):
        candle.timestamp = stamp
        result = engine.constructor.inspect_inputs(candle, atr=atr)
        assert any(issue.code == "INVALID_BAR_TIMESTAMP" for issue in result.issues)
        # Use the observation's untouched valid timestamp on the next iteration.
        candle.timestamp = atr.bar_timestamp


def test_inspection_is_not_an_execution_or_transition_admission():
    engine, candle, atr = _ready()
    engine.state.current_state = CRTState.EXECUTION
    result = engine.constructor.inspect_inputs(candle, atr=atr)
    assert any(issue.code == "UNSUPPORTED_INPUT_STATE" for issue in result.issues)


def test_rejected_inspection_does_not_activate_a_strict_runtime_profile():
    engine, candle, _ = _ready()
    engine.state.atr_abs = 0.0
    assert not engine.constructor.inspect_inputs(candle).accepted
    # No automatic gating or action mutation is introduced in legacy dispatch.
    action = {"action": "NONE"}
    result = engine.constructor.step(candle, action)
    assert result.state_after == "RANGE" and action == {"action": "NONE"}

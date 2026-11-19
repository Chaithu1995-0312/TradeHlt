"""Shared resolver routes real structural work through one constructor/context."""
import pytest

from config_layer.crt_constructor import CRTConstructor, PROFILE_STRICT_FOUNDING
from config_layer.crt_engine_v2 import CRTState, Direction, SweepEvent
from features.crt_construction_resolver import SharedCRTStateResolver, SharedResolverError
from tests.helpers.crt_config import approve_recording_score, bar_features_for_test
from tests.test_crt_constructor import _engine, _bar, _candle, _range, _in_expansion


def test_binding_is_idempotent_and_owns_no_second_setup_or_state_track():
    engine = _engine()
    adapter = engine.enable_shared_construction_resolver()
    assert engine.enable_shared_construction_resolver() is adapter
    assert adapter.constructor is engine.constructor
    assert adapter.context is engine.state.setup
    assert set(vars(adapter)) == {"_host", "_last_bar_index", "_last_observation"}
    engine.state.active_range = _range()
    assert adapter.context.active_range is engine.state.active_range
    engine.state.direction = Direction.SHORT
    assert adapter.context.direction == Direction.SHORT
    assert adapter.state_name == engine.state.current_state.name


def test_default_engine_does_not_select_adapter():
    assert _engine()._construction_resolver is None


@pytest.mark.parametrize("bad", ["reused", "stale", "wrong_index", "position_state", "mode_c", "foreign_constructor"])
def test_unprepared_or_unsupported_calls_cannot_advance_constructor(bad):
    engine = _engine()
    engine.state.active_range = _range()
    adapter = engine.enable_shared_construction_resolver()
    bar = _bar(engine, 1)
    engine.detector.detect_sweep = lambda *args: None
    if bad == "reused":
        adapter.resolve(bar, {"action": "NONE"})
    elif bad == "stale":
        bar = _bar(engine, 0)
    elif bad == "wrong_index":
        bar.index = 2
    elif bad == "position_state":
        engine.state.current_state = CRTState.RETEST
    elif bad == "mode_c":
        engine.decider = "resolver"
    else:
        engine.constructor = CRTConstructor(_engine())
    engine.constructor.step = lambda *args: pytest.fail("unsupported adapter call reached constructor")
    with pytest.raises(SharedResolverError):
        adapter.resolve(bar, {"action": "NONE"})


def test_binding_after_a_prepared_bar_does_not_replay_that_bar():
    engine = _engine()
    engine.state.active_range = _range()
    bar = _bar(engine, 4)
    adapter = engine.enable_shared_construction_resolver()
    with pytest.raises(SharedResolverError):
        adapter.resolve(bar, {"action": "NONE"})


def test_failed_attempt_cannot_be_reentered_on_same_bar():
    engine = _engine()
    adapter = engine.enable_shared_construction_resolver()
    bar = _bar(engine, 1)
    calls = []
    def fail(candle, action):
        calls.append(candle.index)
        raise RuntimeError("test partial handler failure")
    engine.constructor.step = fail
    with pytest.raises(RuntimeError):
        adapter.resolve(bar, {"action": "NONE"})
    with pytest.raises(SharedResolverError):
        adapter.resolve(bar, {"action": "NONE"})
    assert calls == [1]
    assert adapter.observe(timestamp=bar.timestamp)["status"] == "NO_CURRENT_STEP"


def test_mode_c_must_not_silently_select_the_new_path():
    engine = _engine()
    engine.decider = "resolver"
    with pytest.raises(ValueError, match="mode-C"):
        engine.enable_shared_construction_resolver()
    with pytest.raises(SharedResolverError):
        SharedCRTStateResolver(engine)


def test_shadow_resume_keeps_actual_two_hop_commit_and_live_context():
    engine = _engine()
    adapter = engine.enable_shared_construction_resolver()
    st = engine.state
    st.current_state = CRTState.SHADOW_PENDING
    st.active_range = _range("HTF-2")
    st.pending_displacement_candle = _candle(3, 95, 104, 94, 103)
    st.pending_displacement_dir = Direction.LONG
    st.pending_displacement_ttl = 2
    st.pending_displacement_formed_idx = 3
    st.sweep_event = SweepEvent(Direction.LONG, 89, _candle(7, 92, 93, 89, 91), candle_index=7)
    result = adapter.resolve(_bar(engine, 8), {"action": "NONE"})
    assert result is engine.constructor.last_step is adapter.last_step
    assert [(t["from"], t["to"]) for t in result.transitions] == [
        ("SHADOW_PENDING", "SWEEP"), ("SWEEP", "EXPANSION")]
    assert adapter.context is st.setup and adapter.state_name == "EXPANSION"
    assert st.pending_displacement_candle is None


def _run_confirmation(*, adapted, strict, resting):
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    st = engine.state
    st.current_candle_index = 11
    st.active_range.h_ref = 112
    st.displacement_candle.index = 9
    sweep = _candle(8, 92, 93, 89, 91)
    sweep.index = 8
    st.sweep_event = SweepEvent(Direction.LONG, 89, sweep, candle_index=8,
                                founding_reference=st.active_range.l_ref,
                                founding_range_size=st.active_range.size)
    engine.candle_buffer = [_candle(11, 100, 101, 99, 100.5)]
    if strict:
        engine.constructor = CRTConstructor(engine, profile=PROFILE_STRICT_FOUNDING)
    if resting:
        engine.entry_semantics = "resting_order"
    engine.sm.try_expansion_to_retest = lambda state, candle, atr, ev: engine.sm._commit_retest(
        state, candle, ev, reason="test committed retest", guard_operands=[])
    adapter = engine.enable_shared_construction_resolver() if adapted else None
    calls = []
    if adapter:
        resolve = adapter.resolve
        adapter.resolve = lambda *args: calls.append(args[0].index) or resolve(*args)
    founding = engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                                      bar_features=bar_features_for_test())
    assert st.evaluating_soft_conf and st.current_state == CRTState.RETEST
    assert st.cached_features and st.retest_candle.index == 12
    step = engine.constructor.last_step
    assert step.retest_confirmed
    if strict:
        assert st.construction_handover.to_dict()["payload"]["policy_id"] == step.policy_id
    engine._session_name_at = lambda candle: "LONDON"
    approve_recording_score(engine)
    approved = engine.process_candle(_candle(13, 100, 101, 99, 100.5), "HTF-1",
                                      bar_features=bar_features_for_test())
    assert st.current_state == CRTState.EXECUTION
    assert approved["action"] == ("TRADE_CONFIRMED" if resting else "TRADE_OPENED")
    assert len([e for e in st.event_log if e.event == "TRADE_OPENED"]) == 1
    if adapted:
        assert calls == [12] and adapter.last_step is step  # confirmation is not resolved again
    return founding, approved, step, [e.to_dict() for e in st.event_log], vars(st.active_trade)


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("resting", [False, True])
def test_shared_routing_preserves_constructed_setup_events_and_actual_trade_services(strict, resting):
    plain = _run_confirmation(adapted=False, strict=strict, resting=resting)
    shared = _run_confirmation(adapted=True, strict=strict, resting=resting)
    assert shared == plain

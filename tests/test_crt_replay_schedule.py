"""A selected immutable schedule is consumed once inside process_candle."""
from copy import deepcopy
from dataclasses import replace

import pytest

from config_layer.crt_engine_v2 import CRTState, Direction, SweepEvent
from config_layer.crt_setup_handover import capture_handover, HandoverError, SetupHandover, _identity
from tests.test_crt_strict_founding import _expansion
from tests.test_crt_constructor import _candle
from tests.helpers.crt_config import approve_recording_score, crt_engine_for_test, bar_features_for_test


@pytest.fixture
def scheduled():
    source, bar = _expansion(index=11)
    st = source.state
    st.active_range.h_ref = 112.0
    sweep = _candle(8, 92, 93, 89, 91)
    sweep.index = 8
    st.sweep_event = SweepEvent(Direction.LONG, 89, sweep, candle_index=8,
                                founding_reference=st.active_range.l_ref,
                                founding_range_size=st.active_range.size)
    st.displacement_candle.index = 9
    feed = [sweep, st.displacement_candle, bar]
    st.atr_abs, st.atr_observation = source.detector.compute_atr_with_provenance(feed, source.config.atr_period)
    st.bar_features = bar_features_for_test()
    source.sm.try_expansion_to_retest = lambda state, candle, atr, ev: source.sm._commit_retest(
        state, candle, ev, reason="source fixture RETEST", guard_operands=[])
    step = source.constructor.step(bar, {"action": "NONE"})
    assert step.retest_confirmed
    packet = capture_handover(source, bar, step)
    host = crt_engine_for_test(source.config, decider="resolver")
    host.state.current_candle_index = 10
    host.candle_buffer = deepcopy(feed[:-1])
    host.reset_lg.should_reset = lambda *args: (False, "")
    return host, bar, packet, source


def select(fixture, mapping=None):
    host, bar, packet, source = fixture
    host.set_typed_founding_map({bar.timestamp.isoformat(): packet} if mapping is None else mapping,
                                source_policy_id=source.constructor.policy_identity())


def test_selected_packet_commits_at_assigned_feed_bar_and_trade_path(scheduled, monkeypatch):
    host, bar, packet, source = scheduled
    supplied = {bar.timestamp.isoformat(): packet}
    select(scheduled, supplied)
    supplied.clear()
    with pytest.raises(TypeError):
        host._typed_founding_schedule.packets[bar.timestamp] = packet
    def fail(*args, **kwargs):
        pytest.fail("scheduled founding fell through to another construction")
    monkeypatch.setattr(host, "_found_retest_from_resolver", fail)
    monkeypatch.setattr(host.constructor, "step", fail)
    result = host.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())
    assert result["action"] == "RETEST_CONFIRMED"
    assert host.state.construction_handover == packet and host.state.current_state == CRTState.RETEST
    approve_recording_score(host)
    host._session_name_at = lambda candle: "LONDON"
    result = host.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1", bar_features=bar_features_for_test())
    assert result["action"] == "TRADE_OPENED" and host.state.active_trade.status == "OPEN"


def test_empty_explicit_schedule_is_maintenance_without_legacy_lookup(scheduled, monkeypatch):
    host, bar, packet, source = scheduled
    select(scheduled, {})
    calls = []
    # Return a maintenance result rather than the source's confirming fixture result.
    monkeypatch.setattr(host.constructor, "step", lambda *args: calls.append(args) or replace(
        source.constructor.last_step, retest_confirmed=False))
    result = host.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())
    assert len(calls) == 1 and result["action"] != "RETEST_CONFIRMED" and host._founding_map is None


@pytest.mark.parametrize("bad", ["key", "policy", "config", "legacy", "duplicate_selection"])
def test_invalid_source_selection_is_atomic(scheduled, bad):
    host, bar, packet, source = scheduled
    mapping = {bar.timestamp.isoformat(): packet}
    policy = source.constructor.policy_identity()
    if bad == "key":
        mapping = {"not-a-timestamp": packet}
    elif bad == "policy":
        policy = "other"
    elif bad == "config":
        host.config = replace(host.config, ema_fast=host.config.ema_fast + 1)
    elif bad == "legacy":
        host.set_founding_map({})
    else:
        select(scheduled)
    before = host._typed_founding_schedule
    with pytest.raises(HandoverError):
        host.set_typed_founding_map(mapping, source_policy_id=policy)
    assert host._typed_founding_schedule is before


def test_legacy_selection_cannot_replace_typed_selection(scheduled):
    select(scheduled)
    with pytest.raises(ValueError, match="typed founding"):
        scheduled[0].set_founding_map({})


@pytest.mark.parametrize("change", ["packet", "policy"])
def test_direct_commit_cannot_bypass_selected_source(scheduled, change):
    host, bar, packet, source = scheduled
    select(scheduled)
    policy = source.constructor.policy_identity()
    if change == "packet":
        record = packet.to_dict()
        record["payload"]["locked"]["cache"]["body_ratio"] += 0.1
        record["handover_id"] = _identity(record["payload"])
        packet = SetupHandover.from_dict(record)
    else:
        policy = "other"
    before = deepcopy(vars(host.state))
    with pytest.raises(HandoverError, match="not the selected source"):
        host.commit_recorded_founding(packet, bar, source_policy_id=policy)
    assert vars(host.state) == before


def test_bad_due_packet_is_rejected_without_constructor_or_csv_fallback(scheduled, monkeypatch):
    host, bar, packet, source = scheduled
    record = packet.to_dict()
    record["payload"]["locked"]["cache"]["body_ratio"] += 0.1
    record["handover_id"] = _identity(record["payload"])
    select(scheduled, {bar.timestamp.isoformat(): SetupHandover.from_dict(record)})
    host.constructor.step = lambda *args: pytest.fail("invalid typed founding used fallback")
    result = host.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())
    assert result["action"] == "CONSTRUCTION_REJECTED"
    assert host.state.current_state == CRTState.RANGE and host.state.construction_handover is None


def test_bad_raw_bar_is_rejected_before_any_feed_mutation(scheduled):
    host, bar, packet, source = scheduled
    select(scheduled)
    before = deepcopy(vars(host.state))
    feed = deepcopy(host.candle_buffer)
    with pytest.raises(HandoverError):
        host.process_candle(replace(bar, timestamp=bar.timestamp.replace(tzinfo=None)), "HTF-1",
                            bar_features=bar_features_for_test())
    assert vars(host.state) == before and host.candle_buffer == feed


def test_busy_source_is_recorded_once_even_when_trade_management_returns_early(scheduled):
    host, bar, packet, source = scheduled
    mapping = {bar.timestamp.isoformat(): packet}
    for index in (12, 13):
        record = packet.to_dict()
        record["payload"]["locked"]["retest"]["index"] = index
        record["payload"]["locked"]["retest"]["timestamp"] = _candle(index, 100, 101, 99, 100.5).timestamp.isoformat()
        record["payload"]["locked"]["cache"]["retest_index"] = index
        record["handover_id"] = _identity(record["payload"])
        mapping[record["payload"]["locked"]["retest"]["timestamp"]] = SetupHandover.from_dict(record)
    select(scheduled, mapping)
    host.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())
    approve_recording_score(host)
    host._session_name_at = lambda candle: "LONDON"
    host.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1", bar_features=bar_features_for_test())
    host.process_candle(_candle(13, 100, 101, 0, 100.5), "HTF-1", bar_features=bar_features_for_test())
    skips = [event for event in host.state.event_log if event.event == "RESOLVER_FOUNDING_SKIPPED"]
    assert [event.candle_index for event in skips] == [12, 13]
    assert host.state.active_trade.status != "OPEN"


def test_schedule_survives_reset_and_commits_a_later_episode(scheduled):
    host, bar, packet, source = scheduled
    second, second_bar = _expansion(index=14)
    second.state.active_range.h_ref = 112.0
    second.state.sweep_event = deepcopy(source.state.sweep_event)
    second.state.displacement_candle.index = 9
    middle = [_candle(index, 100, 101, 99, 100.5) for index in (12, 13)]
    for index, candle in zip((12, 13), middle):
        candle.index = index
    feed = [*deepcopy(host.candle_buffer), deepcopy(bar), *middle, second_bar]
    second.state.atr_abs, second.state.atr_observation = second.detector.compute_atr_with_provenance(
        feed, second.config.atr_period)
    second.state.bar_features = bar_features_for_test()
    second.sm.try_expansion_to_retest = lambda state, candle, atr, ev: second.sm._commit_retest(
        state, candle, ev, reason="second source fixture", guard_operands=[])
    step = second.constructor.step(second_bar, {"action": "NONE"})
    assert step.retest_confirmed
    second_packet = capture_handover(second, second_bar, step)
    select(scheduled, {bar.timestamp.isoformat(): packet, second_bar.timestamp.isoformat(): second_packet})
    assert host.process_candle(bar, "HTF-1", bar_features=bar_features_for_test())["action"] == "RETEST_CONFIRMED"
    host.sm.reset_to_range(host.state, "fixture episode reset", bar, host.ev_log)
    for candle in middle:
        host.process_candle(candle, "HTF-1", bar_features=bar_features_for_test())
    result = host.process_candle(second_bar, "HTF-1", bar_features=bar_features_for_test())
    assert result["action"] == "RETEST_CONFIRMED"
    ids = [event.metadata["construction_handover"]["handover_id"] for event in host.state.event_log
           if event.event == "BEGIN_SOFT_CONF"]
    assert ids == [packet.handover_id, second_packet.handover_id] and host._last_typed_replay_index == 14

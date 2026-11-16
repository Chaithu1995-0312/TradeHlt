"""Typed founding installs once, with canonical cache preflight and ordinary execution."""
from copy import deepcopy
from dataclasses import replace

import pytest

from config_layer.crt_engine_v2 import CRTState
from config_layer.crt_setup_handover import HandoverError, SetupHandover, _identity, validate_handover_lock
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_replay_admission import recipient
from tests.test_crt_constructor import _candle


@pytest.fixture
def ready(recipient):
    host, bar, packet, source = recipient
    host.state.bar_features = deepcopy(source.state.bar_features)
    return recipient


def _commit(fixture, packet=None):
    host, bar, original, source = fixture
    return host.commit_recorded_founding(original if packet is None else packet, bar,
                                         source_policy_id=source.constructor.policy_identity())


def test_commit_preserves_one_live_context_and_enters_canonical_confirmation(ready):
    host, bar, packet, source = ready
    setup = host.state.setup
    action = _commit(ready)
    assert action == {"action": "RETEST_CONFIRMED", "state_after": "RETEST"}
    st = host.state
    assert st.setup is setup and st.current_state == CRTState.RETEST and st.evaluating_soft_conf
    assert st.soft_conf_candles == 0 and st.active_trade is None
    assert st.cached_features == source.state.cached_features
    assert st.construction_handover == packet and st.replay_source_policy_id == source.constructor.policy_identity()
    assert host.constructor.profile == "engine_compatible" and host.constructor.policy_identity() is None
    assert st.sweep_event.candle is host.candle_buffer[0]
    assert st.displacement_candle is host.candle_buffer[1] and st.retest_candle is bar
    assert [event.event for event in st.event_log] == ["STATE_TRANSITION", "BEGIN_SOFT_CONF"]
    assert st.event_log[-1].metadata["construction_handover"] == packet.to_dict()
    # Linked level observation (crt-equation candidate): same handover id, the hashed payload unchanged.
    levels = st.event_log[-1].metadata["construction_handover_levels"]
    locked = packet.to_dict()["payload"]["locked"]
    assert levels["handover_id"] == packet.handover_id
    assert levels["swept_range_boundary"] == locked["sweep"]["founding_reference"]
    assert levels["sweep_wick"] == locked["sweep"]["price"]
    edge = locked["range"]["l_ref" if locked["direction"] == "LONG" else "h_ref"]
    assert levels["retest_range_edge"] == (edge if levels["retest_reference"] == "swept_edge" else None)
    assert "construction_handover_levels" not in packet.to_dict()
    validate_handover_lock(host)


def test_replay_uses_existing_approval_trade_and_event_services_without_legacy_map(ready):
    host, bar, packet, source = ready
    _commit(ready)
    assert host._founding_map is None
    host.reset_lg.should_reset = lambda *args: (False, "")
    host._session_name_at = lambda candle: "LONDON"
    calls = []
    host.risk.approve_with_soft_conf = lambda *args: calls.append(args) or (True, None, 0.8)
    action = host.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                                 bar_features=bar_features_for_test())
    assert calls and action["action"] == "TRADE_OPENED"
    assert host.state.current_state == CRTState.EXECUTION and host.state.active_trade.status == "OPEN"
    opened = next(event for event in host.state.event_log if event.event == "TRADE_OPENED")
    assert opened.metadata["construction_handover"] == packet.to_dict()


@pytest.mark.parametrize("bad", ["missing_features", "changed_features", "cache", "missing_edge", "legacy_map",
                                 "stale_config", "inspection_token"])
def test_rejected_commit_leaves_runtime_unchanged(ready, bad):
    host, bar, packet, source = ready
    inspected = host.inspect_recorded_founding(packet, bar, source_policy_id=source.constructor.policy_identity())
    if bad == "missing_features":
        host.state.bar_features = None
    elif bad == "changed_features":
        host.state.bar_features["momentum_score"] += 0.1
    elif bad == "cache":
        record = packet.to_dict()
        record["payload"]["locked"]["cache"]["body_ratio"] += 0.1
        record["handover_id"] = _identity(record["payload"])
        packet = SetupHandover.from_dict(record)
    elif bad == "missing_edge":
        graph = dict(host.sm.valid_transitions)
        graph[CRTState.RANGE] = [state for state in graph[CRTState.RANGE] if state != CRTState.RETEST]
        host.sm.valid_transitions = graph
    elif bad == "legacy_map":
        host.set_founding_map({"competing": {}})
    elif bad == "stale_config":
        host.config = replace(host.config, ema_fast=host.config.ema_fast + 1)
    else:
        packet = inspected
    before = deepcopy(vars(host.state))
    telemetry = deepcopy(vars(host.telemetry))
    setup = host.state.setup
    with pytest.raises(HandoverError):
        _commit(ready, packet)
    assert vars(host.state) == before and host.state.setup is setup and vars(host.telemetry) == telemetry


def test_duplicate_commit_is_rejected_without_duplicate_founding_events(ready):
    host, bar, packet, source = ready
    _commit(ready)
    before = deepcopy(vars(host.state))
    with pytest.raises(HandoverError, match="busy"):
        _commit(ready)
    assert vars(host.state) == before


def test_reset_does_not_allow_consumed_founding_bar_to_be_committed_again(ready):
    host, bar, packet, source = ready
    _commit(ready)
    host.sm.reset_to_range(host.state, "test reset", bar, host.ev_log)
    before = deepcopy(vars(host.state))
    with pytest.raises(HandoverError, match="already consumed"):
        _commit(ready)
    assert vars(host.state) == before and host._last_typed_replay_index == bar.index


def test_unexpected_canonical_preflight_error_does_not_consume_bar_or_mutate_state(ready, monkeypatch):
    from config_layer.crt_engine_v2 import StateMachine
    host, bar, packet, source = ready
    before = deepcopy(vars(host.state))
    def fail(*args, **kwargs):
        raise RuntimeError("canonical preparation error")
    monkeypatch.setattr(StateMachine, "_commit_retest", fail)
    with pytest.raises(HandoverError, match="canonical preparation error"):
        _commit(ready)
    assert vars(host.state) == before and host._last_typed_replay_index is None


def test_invalid_pending_replay_bar_raises_before_feed_mutation(ready):
    host, bar, packet, source = ready
    _commit(ready)
    before = deepcopy(vars(host.state))
    buffer = deepcopy(host.candle_buffer)
    bad = _candle(12, 100, 99, 98, 100.5)
    with pytest.raises(HandoverError, match="incoming confirmation bar"):
        host.process_candle(bad, "HTF-1", bar_features=bar_features_for_test())
    assert vars(host.state) == before and host.candle_buffer == buffer


@pytest.mark.parametrize("initial", [CRTState.RANGE, CRTState.EXPANSION])
def test_commit_service_exception_rolls_back_setup_events_and_telemetry(ready, monkeypatch, initial):
    host, bar, packet, source = ready
    host.state.current_state = initial
    setup = host.state.setup
    before = deepcopy(vars(host.state))
    events, transitions = host.state.event_log, host.state.transition_log
    telemetry = deepcopy(vars(host.telemetry))
    def fail(*args, **kwargs):
        raise RuntimeError("test confirmation failure")
    monkeypatch.setattr(host, "_begin_confirmation", fail)
    with pytest.raises(HandoverError, match="rolled back"):
        _commit(ready)
    assert vars(host.state) == before and host.state.setup is setup
    assert host.state.event_log is events and host.state.transition_log is transitions
    assert vars(host.telemetry) == telemetry


def test_reset_clears_typed_binding_and_keeps_legacy_missing_map_contract(ready):
    host, bar, packet, source = ready
    _commit(ready)
    host.sm.reset_to_range(host.state, "test reset", bar, host.ev_log)
    assert host.state.replay_source_policy_id is None and host.state.construction_handover is None
    with pytest.raises(RuntimeError, match="set_founding_map"):
        host.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1", bar_features=bar_features_for_test())


@pytest.mark.parametrize("change", ["policy", "profile", "decider", "cache", "config", "binding", "atr_contract"])
def test_pending_replay_drift_is_rejected_before_approval(ready, change):
    host, bar, packet, source = ready
    _commit(ready)
    if change == "policy":
        host.constructor.policy["profiles"]["strict_founding_v1"]["description"] += " changed"
    elif change == "profile":
        host.constructor.profile = "strict_founding_v1"
    elif change == "decider":
        host.decider = "engine"
    elif change == "cache":
        host.state.cached_features["body_ratio"] += 0.1
    elif change == "config":
        host.config = replace(host.config, ema_fast=host.config.ema_fast + 1)
    elif change == "binding":
        host.state.replay_source_policy_id = "other"
    else:
        host.constructor.policy["profiles"]["engine_compatible"]["atr_producer"]["id"] = "other"
    host.risk.approve_with_soft_conf = lambda *args: pytest.fail("drift reached approval")
    action = host.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1", bar_features=bar_features_for_test())
    assert action["action"] == "CONSTRUCTION_REJECTED"
    assert host.state.current_state == CRTState.RANGE
    assert host.state.replay_source_policy_id is None and host.state.construction_handover is None


def test_non_range_commit_resets_through_existing_lifecycle_service(ready):
    host, bar, packet, source = ready
    setup = host.state.setup
    host.state.current_state = CRTState.EXPANSION
    _commit(ready)
    assert host.state.setup is setup
    assert [(row["from"], row["to"]) for row in host.state.transition_log] == [
        ("EXPANSION", "RANGE"), ("RANGE", "RETEST")]

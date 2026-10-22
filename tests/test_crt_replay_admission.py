"""Typed replay admission checks a mode-C recipient without installing setup state."""
from copy import deepcopy
from dataclasses import replace, FrozenInstanceError

import pytest

from config_layer.crt_constructor import (
    PROFILE_ENGINE_COMPATIBLE, strict_source_policy_identity, CRTConstructor,
)
from config_layer.crt_setup_handover import HandoverError, SetupHandover, capture_handover, _identity
from config_layer.crt_identity_schema import derive_constructor_id
from config_layer.state_identity import CRTState
from tests.helpers.crt_config import crt_engine_for_test
from tests.test_crt_setup_handover import _committed


@pytest.fixture
def recipient():
    source, bar, step = _committed()
    packet = capture_handover(source, bar, step)
    host = crt_engine_for_test(source.config, decider="resolver", entry_semantics=source.entry_semantics)
    host.state.current_candle_index = bar.index
    host.state.atr_abs = source.state.atr_abs
    host.state.atr_observation = source.state.atr_observation
    host.candle_buffer = deepcopy([source.state.sweep_event.candle, source.state.displacement_candle, bar])
    return host, bar, packet, source


def _inspect(fixture):
    host, bar, packet, source = fixture
    return host.inspect_recorded_founding(packet, bar, source_policy_id=source.constructor.policy_identity())


def test_valid_admission_does_not_install_or_advance_any_owner(recipient, monkeypatch):
    host, bar, packet, source = recipient
    before = deepcopy(vars(host.state))
    buffer = deepcopy(host.candle_buffer)
    setup = host.state.setup
    def fail(*args, **kwargs):
        pytest.fail("inspection executed a state/trade service")
    monkeypatch.setattr(host.constructor, "step", fail)
    monkeypatch.setattr(host.sm, "reset_to_range", fail)
    monkeypatch.setattr(host.risk, "approve_with_soft_conf", fail)
    monkeypatch.setattr(host.executor, "build_trade", fail)
    result = _inspect(recipient)
    assert result.packet == packet and result.bar_index == bar.index and result.timestamp == bar.timestamp
    assert vars(host.state) == before and host.candle_buffer == buffer and host.state.setup is setup
    assert host.constructor.profile == PROFILE_ENGINE_COMPATIBLE and host.constructor.policy_identity() is None
    assert host.decider == "resolver"
    with pytest.raises(FrozenInstanceError):
        result.bar_index += 1


def test_extracted_source_identity_preserves_original_hash_contract(recipient):
    host, bar, packet, source = recipient
    policy = source.constructor.policy
    profile = source.constructor.profile
    original = derive_constructor_id({
        "construction": {"schema_version": "1.1", "profile": profile,
                         "definition": policy["profiles"][profile],
                         "rules": [rule for rule in policy["rules"] if profile in rule["supported_profiles"]]},
        "invocation": {"decider": "engine"},
    })
    assert strict_source_policy_identity(policy, decider="engine") == original
    assert source.constructor.policy_identity() == original == packet.to_dict()["payload"]["policy_id"]
    with pytest.raises(ValueError):
        strict_source_policy_identity(policy, decider="resolver")


@pytest.mark.parametrize("change", ["decider", "profile", "busy", "soft_conf", "packet_live", "trade_live",
                                    "index", "ohlc", "atr", "atr_producer", "config", "service_config",
                                    "selector", "missing_feed", "changed_feed", "duplicate_feed", "policy"])
def test_invalid_recipient_is_rejected_without_partial_state_changes(recipient, change):
    from types import SimpleNamespace
    host, bar, packet, source = recipient
    if change == "decider":
        host.decider = "engine"
    elif change == "profile":
        host.constructor = CRTConstructor(host)  # mutate profile only after valid construction
        host.constructor.profile = "strict_founding_v1"
    elif change == "busy":
        host.state.current_state = CRTState.EXECUTION
    elif change == "soft_conf":
        host.state.evaluating_soft_conf = True
    elif change == "packet_live":
        host.state.construction_handover = packet
    elif change == "trade_live":
        host.state.active_trade = SimpleNamespace(status="OPEN")
    elif change == "index":
        host.state.current_candle_index += 1
    elif change == "ohlc":
        bar = replace(bar, close=bar.close + 0.1)
        recipient = (host, bar, packet, source)
    elif change == "atr":
        host.state.atr_abs += 1
    elif change == "atr_producer":
        host.state.atr_observation = replace(host.state.atr_observation, producer_id="other")
    elif change == "config":
        host.config = replace(host.config, ema_fast=host.config.ema_fast + 1)
    elif change == "service_config":
        host.risk.config = replace(host.config, ema_fast=host.config.ema_fast + 1)
    elif change == "selector":
        host.executor.sl_anchor = "other"
    elif change == "missing_feed":
        host.candle_buffer.pop(0)
    elif change == "changed_feed":
        host.candle_buffer[0].close += 0.1
    elif change == "duplicate_feed":
        host.candle_buffer.append(deepcopy(host.candle_buffer[0]))
    else:
        host.constructor.policy["profiles"]["strict_founding_v1"]["description"] += " drift"
    before = deepcopy(vars(host.state))
    buffer = deepcopy(host.candle_buffer)
    setup = host.state.setup
    with pytest.raises(HandoverError):
        _inspect(recipient)
    assert vars(host.state) == before and host.candle_buffer == buffer and host.state.setup is setup


@pytest.mark.parametrize("change", ["direction", "sweep", "cache", "future_displacement", "future_entry",
                                    "shadow_flag", "range", "founding_atr"])
def test_rehashed_inconsistent_packet_still_fails_live_admission(recipient, change):
    host, bar, packet, source = recipient
    record = packet.to_dict()
    locked = record["payload"]["locked"]
    if change == "direction":
        locked["direction"] = "NONE"
    elif change == "sweep":
        locked["sweep"]["candle_index"] += 1
    elif change == "cache":
        locked["cache"]["retest_index"] += 1
    elif change == "future_displacement":
        locked["displacement"]["index"] = bar.index + 1
    elif change == "future_entry":
        locked["expansion_entry_index"] = bar.index + 1
    elif change == "shadow_flag":
        locked["came_from_shadow"] = "true"
    elif change == "range":
        locked["range"]["h_ref"] = locked["range"]["l_ref"]
    else:
        record["payload"]["founding_atr"]["value"] += 1
    record["handover_id"] = _identity(record["payload"])
    changed = SetupHandover.from_dict(record)
    before = deepcopy(vars(host.state))
    with pytest.raises(HandoverError):
        host.inspect_recorded_founding(changed, bar, source_policy_id=source.constructor.policy_identity())
    assert vars(host.state) == before


def test_wrong_declared_source_and_resting_recipient_are_rejected(recipient):
    host, bar, packet, source = recipient
    with pytest.raises(HandoverError, match="source policy"):
        host.inspect_recorded_founding(packet, bar, source_policy_id="different")
    host.entry_semantics = "resting_order"
    with pytest.raises(HandoverError, match="entry semantics"):
        _inspect(recipient)


def test_confirmation_close_packet_admits_and_executes_without_relabeling(recipient):
    from config_layer.crt_setup_handover import validate_handover_lock
    from tests.test_crt_constructor import _candle
    from tests.helpers.crt_config import bar_features_for_test
    host, bar, packet, source = recipient
    source.entry_semantics = host.entry_semantics = "approval_bar_close"
    # Fresh packet with the selected entry contract; do not mutate the earlier packet.
    packet = capture_handover(source, bar, source.constructor.last_step)
    host.state.bar_features = deepcopy(source.state.bar_features)
    admitted = host.inspect_recorded_founding(packet, bar, source_policy_id=source.constructor.policy_identity())
    assert admitted.packet == packet
    host.commit_recorded_founding(packet, bar, source_policy_id=source.constructor.policy_identity())
    assert host.state.active_trade is None
    validate_handover_lock(host)
    host.reset_lg.should_reset = lambda *args: (False, "")
    host._session_name_at = lambda candle: "LONDON"
    host.risk.approve_with_soft_conf = lambda *args: (True,None,0.8)
    approval = _candle(12,100.,101.,99.,100.75)
    result = host.process_candle(approval,"HTF-1",bar_features=bar_features_for_test())
    assert result["action"] == "TRADE_OPENED"
    assert host.state.active_trade.entry_price == approval.close
    assert host.state.retest_candle.close == 100.5


def test_confirmation_close_cannot_consume_a_legacy_selector_packet(recipient):
    host, bar, packet, source = recipient
    host.entry_semantics = "approval_bar_close"
    with pytest.raises(HandoverError):
        host.inspect_recorded_founding(packet,bar,source_policy_id=source.constructor.policy_identity())

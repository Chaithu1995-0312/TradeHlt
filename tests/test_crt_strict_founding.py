"""Opt-in founding admission rejects bad inputs while lifecycle rules still run."""
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest

from config_layer.crt_constructor import CRTConstructor, PROFILE_STRICT_FOUNDING
from config_layer.crt_construction_schema import ConstructionPolicyError, load_construction_policy, validate_construction_policy
from config_layer.crt_engine_v2 import CRTState, Direction, SweepEvent
from tests.helpers.crt_config import bar_features_for_test
from tests.test_crt_constructor import _engine, _bar, _candle, _range, _in_expansion, _stub_retest


def _strict(engine):
    engine.constructor = CRTConstructor(engine, profile=PROFILE_STRICT_FOUNDING)
    return engine.constructor


def _observation(engine, bar, *, warmup=False):
    previous = _candle(bar.index - 1, 100, 101, 99, 100.5)
    previous.index = bar.index - 1
    buffer = [bar] if warmup else [previous, bar]
    engine.state.atr_abs, engine.state.atr_observation = engine.detector.compute_atr_with_provenance(
        buffer, engine.config.atr_period)


def _expansion(*, warmup=False, index=15):
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    bar = _bar(engine, index)
    _observation(engine, bar, warmup=warmup)
    _strict(engine)
    return engine, bar


def _codes(step):
    return {issue.code for rejection in step.input_rejections for issue in rejection.issues}


def test_zero_atr_rejects_retest_but_expiry_and_expired_reset_still_run():
    engine, bar = _expansion(warmup=True)
    engine.sm.try_expansion_to_retest = lambda *args: pytest.fail("rejected founding handler ran")
    result = engine.constructor.step(bar, {"action": "NONE"})
    assert result.state_after == "EXPIRED" and result.fired_rule == "CR-EXPANSION-TTL"
    assert "INVALID_ATR_VALUE" in _codes(result)
    assert result.input_rejections[0].rule_id == "CR-EXPANSION-RETEST"
    assert result.profile == PROFILE_STRICT_FOUNDING and len(result.policy_id) == 64
    assert engine.constructor.last_step is result
    reset = engine.constructor.step(_bar(engine, 16), {"action": "NONE"})
    assert reset.state_after == "RANGE" and reset.fired_rule == "CR-EXPIRED-RESET"


@pytest.mark.parametrize("missing", ["direction", "displacement_candle", "active_range"])
def test_missing_setup_inputs_cannot_block_expiry(missing):
    engine, bar = _expansion()
    setattr(engine.state, missing, Direction.NONE if missing == "direction" else None)
    engine.sm.try_expansion_to_retest = lambda *args: pytest.fail("invalid setup was evaluated")
    result = engine.constructor.step(bar, {"action": "NONE"})
    assert result.state_after == "EXPIRED" and result.input_rejections


def test_valid_retest_keeps_priority_over_expiry():
    engine, bar = _expansion()
    _stub_retest(engine, passes=True)
    result = engine.constructor.step(bar, {"action": "NONE"})
    assert result.state_after == "RETEST" and result.retest_confirmed
    assert result.fired_rule == "CR-EXPANSION-RETEST" and not result.input_rejections


def test_missing_atr_before_ttl_holds_setup_with_explicit_reason():
    engine, bar = _expansion(index=11)
    engine.state.atr_observation = None
    engine.sm.try_expansion_to_retest = lambda *args: pytest.fail("missing provenance was accepted")
    action = {"action": "NONE"}
    result = engine.constructor.step(bar, action)
    assert result.state_after == "EXPANSION" and result.fired_rule is None
    assert "MISSING_ATR_PROVENANCE" in _codes(result) and action == {"action": "NONE"}
    assert result.evaluated_rules[-1] == "CR-EXPANSION-TTL"


def test_range_needs_no_prior_sweep_or_atr_and_shadow_ttl_can_clear_first():
    engine = _engine()
    engine.state.active_range = _range()
    engine.state.pending_displacement_ttl = 1
    engine.state.pending_displacement_candle = _candle(1, 100, 101, 99, 100.5)
    engine.state.pending_displacement_dir = Direction.LONG
    engine.state.pending_displacement_created_idx = 1
    calls = []
    engine.detector.detect_sweep = lambda *args: calls.append(args) or None
    result = _strict(engine).step(_bar(engine, 5), {"action": "NONE"})
    assert calls and not result.input_rejections
    assert engine.state.sweep_event is None and engine.state.pending_displacement_candle is None


def test_missing_range_rejects_before_detector_and_preserves_action():
    engine = _engine()
    engine.detector.detect_sweep = lambda *args: pytest.fail("detector received no active range")
    action = {"action": "NONE"}
    result = _strict(engine).step(_bar(engine, 5), action)
    assert result.state_after == "RANGE" and "MISSING_SETUP_INPUT" in _codes(result)
    assert action == {"action": "NONE"}


def test_shadow_leak_cleanup_runs_without_atr_or_sweep():
    engine = _engine()
    engine.state.current_state = CRTState.SHADOW_PENDING
    engine.state.pending_displacement_dir = Direction.LONG
    result = _strict(engine).step(_bar(engine, 5), {"action": "NONE"})
    assert result.action == "SHADOW_LEAK" and result.state_after == "RANGE"
    assert not result.input_rejections


def test_valid_shadow_resume_keeps_both_identity_hops_without_requiring_current_atr():
    engine = _engine()
    st = engine.state
    st.current_state = CRTState.SHADOW_PENDING
    st.active_range = _range("HTF-2")
    st.pending_displacement_candle = _candle(3, 95, 104, 94, 103)
    st.pending_displacement_candle.index = 3
    st.pending_displacement_dir = Direction.LONG
    st.pending_displacement_ttl = 2
    st.pending_displacement_formed_idx = 3
    sweep_bar = _candle(7, 92, 93, 89, 91)
    sweep_bar.index = 7
    st.sweep_event = SweepEvent(direction=Direction.LONG, price=89, candle=sweep_bar, candle_index=7)
    result = _strict(engine).step(_bar(engine, 8), {"action": "NONE"})
    assert not result.input_rejections and result.state_after == "EXPANSION"
    assert [(t["from"], t["to"]) for t in result.transitions] == [
        ("SHADOW_PENDING", "SWEEP"), ("SWEEP", "EXPANSION")]


@pytest.mark.parametrize("invalid", ["atr", "direction_mismatch"])
def test_sweep_age_cleanup_runs_when_displacement_founding_is_rejected(invalid):
    engine = _engine()
    st = engine.state
    st.current_state = CRTState.SWEEP
    st.active_range = _range()
    st.direction = Direction.LONG
    old = _candle(1, 92, 93, 89, 91)
    old.index = 1
    st.sweep_event = SweepEvent(direction=Direction.LONG, price=89, candle=old, candle_index=1)
    bar = _bar(engine, 2 + engine.config.max_sweep_age_candles)
    _observation(engine, bar, warmup=invalid == "atr")
    if invalid == "direction_mismatch":
        st.sweep_event.direction = Direction.SHORT
    engine.sm.try_sweep_to_displacement = lambda *args: pytest.fail("rejected displacement ran")
    result = _strict(engine).step(bar, {"action": "NONE"})
    assert result.state_after == "RANGE" and result.fired_rule == "CR-SWEEP-AGE-EXPIRY"
    assert result.input_rejections


def test_legacy_dispatch_does_not_enforce_strict_input_rejection():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    engine.state.atr_abs = 0
    _stub_retest(engine, passes=True)
    result = engine.constructor.step(_bar(engine, 15), {"action": "NONE"})
    assert result.state_after == "RETEST" and not result.input_rejections
    assert result.profile == "engine_compatible" and result.policy_id is None


def test_engine_calls_confirmation_after_strict_founding_accepts():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    engine.state.current_candle_index = 11
    engine.candle_buffer = [_candle(11, 100, 101, 99, 100.5)]
    sweep = _candle(8, 92, 93, 89, 91)
    sweep.index = 8
    engine.state.sweep_event = SweepEvent(Direction.LONG, 89, sweep, candle_index=8)
    engine.sm.try_expansion_to_retest = lambda state, candle, atr, ev: engine.sm._commit_retest(
        state, candle, ev, reason="test committed retest", guard_operands=[])
    _strict(engine)
    action = engine.process_candle(_candle(12, 100, 101, 99, 100.5), "HTF-1",
                                   bar_features=bar_features_for_test())
    assert action["action"] == "RETEST_CONFIRMED" and engine.state.evaluating_soft_conf
    assert engine.constructor.last_step.profile == PROFILE_STRICT_FOUNDING


def test_policy_id_is_stable_and_changes_with_actual_dispatch_order():
    engine, bar = _expansion()
    _stub_retest(engine, passes=False)
    first = engine.constructor.step(bar, {"action": "NONE"})
    _in_expansion(engine, entry_idx=10)
    second = engine.constructor.step(bar, {"action": "NONE"})
    assert first.policy_id == second.policy_id
    for rule in engine.constructor.policy["rules"]:
        if rule.get("handler") == "expansion_to_retest":
            rule["priority"] = 30
        if rule.get("handler") == "expansion_ttl":
            rule["priority"] = 20
    _in_expansion(engine, entry_idx=10)
    third = engine.constructor.step(bar, {"action": "NONE"})
    assert third.policy_id != first.policy_id
    assert "CR-EXPANSION-RETEST" not in third.evaluated_rules


@pytest.mark.parametrize("mutation", ["missing_atr_binding", "legacy_override", "relabel_kind"])
def test_policy_cannot_disable_strict_founding_guards(mutation):
    policy = deepcopy(load_construction_policy())
    rule = next(r for r in policy["rules"] if r.get("handler") == "expansion_to_retest")
    if mutation == "missing_atr_binding":
        rule["required_inputs"].remove("atr_abs")
    elif mutation == "legacy_override":
        rule["on_missing_by_profile"][PROFILE_STRICT_FOUNDING] = "legacy_skip"
    else:
        rule["kind"] = "termination"
    assert validate_construction_policy(policy)
    with pytest.raises(ConstructionPolicyError):
        CRTConstructor(_engine(), profile=PROFILE_STRICT_FOUNDING, policy=policy)


@pytest.mark.parametrize("mutation", ["nonconsuming", "no_commit", "wrong_target"])
def test_founding_commit_declarations_must_match_actual_handler(mutation):
    policy = deepcopy(load_construction_policy())
    rule = next(r for r in policy["rules"] if r.get("handler") == "expansion_to_retest")
    if mutation == "nonconsuming":
        rule["consumes_candle"] = False
    elif mutation == "no_commit":
        rule.update(commit="none", transitions=[])
    else:
        rule["transitions"] = [["EXPIRED"]]
    assert any("transition binding" in p for p in validate_construction_policy(policy))
    with pytest.raises(ConstructionPolicyError):
        CRTConstructor(_engine(), profile=PROFILE_STRICT_FOUNDING, policy=policy)


@pytest.mark.parametrize("value", [None, [], {"unknown": "reject"}, {PROFILE_STRICT_FOUNDING: "invent_zero"}])
def test_bad_missing_input_overrides_fail_closed(value):
    policy = deepcopy(load_construction_policy())
    policy["rules"][0]["on_missing_by_profile"] = value
    assert validate_construction_policy(policy)


def test_mode_c_is_not_claimed_as_strict_and_mutated_decider_fails_closed():
    engine, bar = _expansion()
    engine.decider = "resolver"
    with pytest.raises(ConstructionPolicyError):
        engine.constructor.step(bar, {"action": "NONE"})
    assert engine.constructor.last_step is None
    with pytest.raises(ConstructionPolicyError, match="does not support"):
        CRTConstructor(engine, profile=PROFILE_STRICT_FOUNDING)


@pytest.mark.parametrize("future", ["displacement", "range", "atr"])
def test_future_references_cannot_found_retest(future):
    engine, bar = _expansion()
    if future == "displacement":
        engine.state.displacement_candle.timestamp = bar.timestamp + timedelta(minutes=15)
    elif future == "range":
        engine.state.active_range.formed_at = bar.timestamp + timedelta(minutes=15)
    else:
        engine.state.atr_observation = replace(engine.state.atr_observation, bar_index=bar.index + 1)
    engine.sm.try_expansion_to_retest = lambda *args: pytest.fail("future reference was evaluated")
    result = engine.constructor.step(bar, {"action": "NONE"})
    assert result.state_after == "EXPIRED" and result.input_rejections


def test_historical_v1_policy_still_loads_and_emits_its_actual_version(tmp_path):
    import yaml
    policy = deepcopy(load_construction_policy())
    policy["schema_version"] = "1.0"
    policy["profiles"].pop(PROFILE_STRICT_FOUNDING)
    policy["profiles"]["engine_compatible"].pop("input_admission")
    for rule in policy["rules"]:
        rule["supported_profiles"] = ["engine_compatible"]
        rule.pop("on_missing_by_profile", None)
    path = tmp_path / "historical.yaml"
    path.write_text(yaml.safe_dump({"construction_policy": policy}), encoding="utf-8")
    loaded = load_construction_policy(path)
    assert loaded["schema_version"] == "1.0"
    engine = _engine()
    engine.constructor = CRTConstructor(engine, policy=loaded)
    result = engine.constructor.step(_bar(engine, 5), {"action": "NONE"})
    assert result.policy_schema_version == "1.0" and result.profile == "engine_compatible"
    with pytest.raises(ValueError, match="not implemented"):
        CRTConstructor(engine, policy=loaded, profile=PROFILE_STRICT_FOUNDING)


@pytest.mark.parametrize("version", [None, [], 1.1])
def test_malformed_schema_version_returns_a_problem(version):
    policy = deepcopy(load_construction_policy())
    policy["schema_version"] = version
    assert validate_construction_policy(policy)

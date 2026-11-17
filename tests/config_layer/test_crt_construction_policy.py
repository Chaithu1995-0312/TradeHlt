"""Executable construction-policy order and fail-closed policy admission (B3)."""
from copy import deepcopy
from types import MappingProxyType

import pytest
import yaml

from config_layer import crt_constructor as constructor_module
from config_layer import crt_construction_schema as policy_module
from config_layer.crt_constructor import CRTConstructor, HANDLERS, RuleResult
from config_layer.crt_construction_schema import (
    CONSTRUCTOR_HANDLER_IDS, ConstructionPolicyError, POLICY_SCHEMA_VERSION,
    load_construction_policy, rules_for, validate_construction_policy,
)
from config_layer.state_identity import CRTState
from tests.test_crt_constructor import _engine, _in_expansion, _stub_retest, _bar


def _policy():
    return deepcopy(load_construction_policy())


def _rule(policy, handler):
    return next(r for r in policy["rules"] if r.get("handler") == handler)


def test_default_policy_is_valid_and_handlers_are_exactly_closed():
    policy = _policy()
    assert validate_construction_policy(policy) == []
    assert set(HANDLERS) == CONSTRUCTOR_HANDLER_IDS
    assert all(callable(h) for h in HANDLERS.values())
    assert len(policy["rules"]) == 14
    with pytest.raises(TypeError):
        HANDLERS["unregistered"] = lambda *args: RuleResult()


def test_every_arrival_state_evaluates_its_declared_order(monkeypatch):
    engine = _engine()
    calls = []
    spies = {name: (lambda name: lambda self, candle, action, rule:
                    (calls.append(rule["id"]), RuleResult())[1])(name) for name in HANDLERS}
    monkeypatch.setattr(constructor_module, "HANDLERS", MappingProxyType(spies))
    for state in sorted(constructor_module.STRUCTURAL_STATES, key=lambda s: s.name):
        engine.state.current_state = state
        calls.clear()
        result = engine.constructor.step(_bar(engine, 20), {"action": "NONE"})
        expected = tuple(r["id"] for r in rules_for(engine.constructor.policy, state.name,
                                                   "engine_compatible"))
        assert result.evaluated_rules == expected == tuple(calls)
        assert result.fired_rule is None
        assert result.policy_schema_version == POLICY_SCHEMA_VERSION


def test_priority_swap_changes_real_dispatch_and_retest_vs_expiry_outcome():
    engine = _engine()
    _in_expansion(engine, entry_idx=10)
    _stub_retest(engine, passes=True)
    first = engine.constructor.step(_bar(engine, 15), {"action": "NONE"})
    assert first.state_after == "RETEST"
    assert first.fired_rule == "CR-EXPANSION-RETEST"
    assert first.evaluated_rules == ("CR-EXPANSION-STOP-GUARD", "CR-EXPANSION-RETEST")

    swapped = _policy()
    _rule(swapped, "expansion_to_retest")["priority"] = 30
    _rule(swapped, "expansion_ttl")["priority"] = 20
    _in_expansion(engine, entry_idx=10)
    engine.constructor = CRTConstructor(engine, policy=swapped)
    second = engine.constructor.step(_bar(engine, 15), {"action": "NONE"})
    assert second.state_after == "EXPIRED" and not second.retest_confirmed
    assert second.fired_rule == "CR-EXPANSION-TTL"
    assert second.evaluated_rules == ("CR-EXPANSION-STOP-GUARD", "CR-EXPANSION-TTL")


def test_nonconsuming_handler_cannot_claim_it_fired(monkeypatch):
    engine = _engine()
    engine.state.current_state = CRTState.RANGE
    handlers = dict(HANDLERS)
    handlers["shadow_ttl_tick"] = lambda *args: RuleResult(fired=True)
    monkeypatch.setattr(constructor_module, "HANDLERS", MappingProxyType(handlers))
    with pytest.raises(ConstructionPolicyError, match="non-consuming"):
        engine.constructor.step(_bar(engine, 1), {"action": "NONE"})


def test_handler_cannot_return_an_untyped_success(monkeypatch):
    engine = _engine()
    engine.state.current_state = CRTState.RANGE
    handlers = dict(HANDLERS)
    handlers["shadow_ttl_tick"] = lambda *args: True
    monkeypatch.setattr(constructor_module, "HANDLERS", MappingProxyType(handlers))
    with pytest.raises(ConstructionPolicyError, match="RuleResult"):
        engine.constructor.step(_bar(engine, 1), {"action": "NONE"})


def test_mode_c_skips_engine_founding_rule():
    engine = _engine()
    engine.decider = "resolver"
    _in_expansion(engine, entry_idx=10)
    engine.sm.try_expansion_to_retest = lambda *args: pytest.fail("engine founding in mode C")
    result = engine.constructor.step(_bar(engine, 11), {"action": "NONE"})
    assert "CR-EXPANSION-RETEST" not in result.evaluated_rules
    assert result.state_after == "EXPANSION"


def test_constructor_does_not_share_mutable_policy_with_caller():
    engine = _engine()
    policy = _policy()
    engine.constructor = CRTConstructor(engine, policy=policy)
    policy["profiles"]["engine_compatible"]["deciders"].clear()
    assert engine.constructor.policy["profiles"]["engine_compatible"]["deciders"] == ["engine", "resolver"]


def test_cached_loader_returns_a_defensive_copy():
    first = load_construction_policy()
    first["profiles"].clear()
    assert "engine_compatible" in load_construction_policy()["profiles"]


@pytest.mark.parametrize("field,value,fragment", [
    ("ops", ["op.unknown"], "registry"),
    ("handler", "eval_python", "handler"),
    ("priority", True, "priority"),
    ("from_state", "NOT_A_STATE", "from_state"),
    ("on_missing", "invent_zero", "on_missing"),
    ("required_inputs", ["future.close"], "input"),
    ("unexpected", "formula()", "unknown"),
    ("consumes_candle", "yes", "consumes_candle"),
    ("transitions", [["EXECUTION"]], "identity edge"),
])
def test_invalid_rule_values_fail_before_dispatch(field, value, fragment):
    policy = _policy()
    _rule(policy, "sweep_to_displacement")[field] = value
    problems = validate_construction_policy(policy)
    assert problems and any(fragment.lower() in p.lower() for p in problems)
    with pytest.raises(ConstructionPolicyError):
        CRTConstructor(_engine(), policy=policy)


@pytest.mark.parametrize("field,value", [
    ("ops", 4), ("ops", [{}]), ("required_inputs", 4), ("supported_profiles", [{}]),
    ("from_state", []), ("owner", []), ("handler", {}), ("on_missing", {}),
    ("transitions", [[{}]]), ("deciders", 4), ("compat_mode", []),
])
def test_malformed_rule_shapes_return_validation_problems(field, value):
    policy = _policy()
    _rule(policy, "sweep_to_displacement")[field] = value
    assert validate_construction_policy(policy)


def test_duplicate_priority_and_unknown_profile_fail():
    policy = _policy()
    _rule(policy, "expansion_ttl")["priority"] = 20
    assert any("priority" in p for p in validate_construction_policy(policy))
    with pytest.raises(ValueError, match="not implemented"):
        CRTConstructor(_engine(), profile="unimplemented")


def test_registered_but_wrong_operation_cannot_misdescribe_a_handler():
    policy = _policy()
    _rule(policy, "expansion_to_retest")["ops"] = ["op.reset.setup"]
    assert any("operation binding" in p for p in validate_construction_policy(policy))


def test_missing_handler_cannot_silently_remove_a_guard():
    policy = _policy()
    policy["rules"] = [r for r in policy["rules"] if r.get("handler") != "shadow_leak_check"]
    assert any("exactly once" in p for p in validate_construction_policy(policy))


def test_handlers_cannot_be_reassigned_to_other_arrival_states():
    policy = _policy()
    tick = _rule(policy, "shadow_ttl_tick")
    reset = _rule(policy, "expired_reset")
    tick["from_state"], reset["from_state"] = reset["from_state"], tick["from_state"]
    reset["priority"] = 30
    assert any("handler state binding" in p for p in validate_construction_policy(policy))
    with pytest.raises(ConstructionPolicyError):
        CRTConstructor(_engine(), policy=policy)


@pytest.mark.parametrize("mutation", ["empty", "outside_profile"])
def test_rule_deciders_cannot_disable_a_rule_or_expand_profile_permissions(mutation):
    policy = _policy()
    rule = _rule(policy, "sweep_to_displacement")
    if mutation == "empty":
        rule["deciders"] = []
    else:
        policy["profiles"]["engine_compatible"]["deciders"] = ["engine"]
        rule["deciders"] = ["resolver"]
    assert any("deciders" in p for p in validate_construction_policy(policy))
    with pytest.raises(ConstructionPolicyError):
        CRTConstructor(_engine(), policy=policy)


def test_transition_cannot_declare_an_empty_chain():
    policy = _policy()
    _rule(policy, "sweep_to_displacement")["transitions"] = [[]]
    assert any("non-empty" in p for p in validate_construction_policy(policy))
    with pytest.raises(ConstructionPolicyError):
        CRTConstructor(_engine(), policy=policy)


@pytest.mark.parametrize("mutation", ["absent", "not_permitted", "unversioned"])
def test_legacy_skip_requires_versioned_profile_permission(mutation):
    policy = _policy()
    rule = _rule(policy, "sweep_to_displacement")
    if mutation == "absent":
        rule.pop("compat_mode")
    elif mutation == "not_permitted":
        policy["profiles"]["engine_compatible"]["compat_modes_allowed"] = []
    else:
        policy["compat_modes"][rule["compat_mode"]]["version"] = 0
    assert validate_construction_policy(policy)


def test_dwell_cannot_declare_a_transition_or_consume():
    policy = _policy()
    rule = _rule(policy, "shadow_ttl_tick")
    rule.update(commit="transition", transitions=[["SWEEP"]], consumes_candle=True)
    problems = validate_construction_policy(policy)
    assert any("dwell" in p for p in problems)


def test_loader_rejects_invalid_yaml_policy(tmp_path):
    path = tmp_path / "policy.yaml"
    path.write_text(yaml.safe_dump({"construction_policy": {"schema_version": "99"}}),
                    encoding="utf-8")
    # The schema-registry floor reloads declaration modules; use the module's current class.
    with pytest.raises(policy_module.ConstructionPolicyError, match="invalid construction_policy"):
        load_construction_policy(path)


def test_policy_version_is_registered_without_new_debt():
    import json
    from pathlib import Path
    registry = json.loads((Path(__file__).resolve().parents[2] /
                          "docs/governance/schema_version_registry.json").read_text(encoding="utf-8"))
    schema = next(s for s in registry["schemas"] if s["schema_id"] == "CRT_CONSTRUCTION_POLICY")
    assert schema["current_version"] == POLICY_SCHEMA_VERSION
    assert not any(p["path"] == "src/config_layer/crt_construction_schema.py"
                   for p in registry["unregistered_pinned"])


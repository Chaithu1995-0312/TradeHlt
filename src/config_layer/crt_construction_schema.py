"""crt_construction_schema.py — closed schema for the CRT construction policy (CH-crt-combined-constructor B3).

The policy is the ``construction_policy`` block of ``configs/formulas/market_crt_states.yaml``. It
declares, as data, WHAT a CRT constructor evaluates and in WHICH order — which rule belongs to a
state, what kind it is, its priority, the registered operations it uses, its inputs, the profiles
it supports and what it does when an input is missing. ``CRTConstructor`` (config_layer/
crt_constructor.py) dispatches from this declaration; nothing in the policy is executable.

Schema 1.1 adds profile admission modes and explicit missing-input overrides.
Historical schema 1.0 remains readable as legacy construction only.

Deliberately NOT a general expression framework:
  * no Python, no ``eval``, no formulas in YAML — a rule names registered operations
    (``crt_transition_ops.OPS``) and one handler id from the closed set below;
  * every vocabulary here is closed; an unknown value is a problem, never a default.

Distinguished rule kinds
  founding            creates or resumes a setup (RANGE sweep founding, shadow resume)
  dwell               maintains setup memory while the state is held (shadow TTL tick)
  termination         ends or archives the setup (resets, TTL expiry, sweep age)
  observation         read-only predicate / trace; commits nothing
  confirmation_event  engine confirmation service (soft confirmation); not dispatched here
  position_event      execution service lifecycle (trade open / close); not dispatched here

``owner: constructor`` rules are dispatched by the constructor. ``owner: engine_service`` rules are
declared so the whole lifecycle is one contract and their position relative to the constructor
(``phase``) is checked, but they stay executed by the existing engine services.

Missing-input behaviour (``on_missing``)
  reject       the rule refuses with a specific reason
  legacy_skip  the engine's original behaviour: an unavailable input is consumed as-is (ATR 0.0)
               and guards that need it are skipped or degenerate. Allowed only with a named,
               versioned ``compat_mode`` that the profile explicitly permits.

``validate_construction_policy`` returns problems (like ``semantics.registry`` validators);
``load_construction_policy`` raises ``ConstructionPolicyError`` if there are any.
"""
from __future__ import annotations

from functools import lru_cache
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

import yaml

from config_layer.crt_transition_ops import EXPIRY_BOUNDARIES, OPS
from config_layer.state_identity import CRTState, VALID_TRANSITIONS

#: Schema version of the ``construction_policy`` block (registered in
#: docs/governance/schema_version_registry.json, CRT_CONSTRUCTION_POLICY).
POLICY_SCHEMA_VERSION = "1.1"
ACCEPTED_POLICY_VERSIONS = frozenset({"1.0", "1.1"})

DEFAULT_POLICY_PATH = (
    Path(__file__).resolve().parents[2] / "configs" / "formulas" / "market_crt_states.yaml"
)

RULE_KINDS = frozenset({
    "founding", "dwell", "termination", "observation", "confirmation_event", "position_event",
})
OWNERS = frozenset({"constructor", "engine_service"})
ON_MISSING = frozenset({"reject", "legacy_skip"})
COMMITS = frozenset({"transition", "reset", "none"})
PHASES = frozenset({"pre_step", "post_step"})
#: The only handlers the constructor can run. crt_constructor.HANDLERS must have exactly these keys.
CONSTRUCTOR_HANDLER_IDS = frozenset({
    "shadow_ttl_tick", "range_sweep_founding",
    "shadow_leak_check", "shadow_resume",
    "sweep_to_displacement", "sweep_age_expiry", "sweep_close_through",
    "displacement_to_expansion",
    "expansion_stop_guard", "expansion_to_retest", "expansion_ttl",
    "expired_reset",
})
# Handlers read state-specific setup fields; assigning one to another arrival state
# cannot change that implementation contract.
HANDLER_STATES = {
    "shadow_ttl_tick": "RANGE",
    "range_sweep_founding": "RANGE",
    "shadow_leak_check": "SHADOW_PENDING",
    "shadow_resume": "SHADOW_PENDING",
    "sweep_to_displacement": "SWEEP",
    "sweep_age_expiry": "SWEEP",
    "sweep_close_through": "SWEEP",
    "displacement_to_expansion": "DISPLACEMENT",
    "expansion_stop_guard": "EXPANSION",
    "expansion_to_retest": "EXPANSION",
    "expansion_ttl": "EXPANSION",
    "expired_reset": "EXPIRED",
}
HANDLER_OPERATIONS = {
    "shadow_ttl_tick": ["op.shadow.ttl_tick"],
    "range_sweep_founding": ["op.shadow.direction_matches"],
    "shadow_leak_check": ["op.shadow.direction_matches"],
    "shadow_resume": [],
    "sweep_to_displacement": ["op.displacement.from_sweep"],
    "sweep_age_expiry": ["op.sweep.age_exceeded"],
    "sweep_close_through": ["op.sweep.closed_through"],
    "displacement_to_expansion": ["op.expansion.from_displacement"],
    "expansion_stop_guard": [],
    "expansion_to_retest": ["op.retest.from_expansion"],
    "expansion_ttl": ["op.expansion.ttl_exceeded"],
    "expired_reset": [],
}
FOUNDING_INPUTS = {
    "range_sweep_founding": {"candle.ohlc", "candle.index", "candle.timestamp", "setup.active_range", "setup.shadow_memory"},
    "shadow_resume": {"candle.ohlc", "candle.index", "candle.timestamp", "setup.direction", "setup.shadow_memory", "setup.active_range"},
    "sweep_to_displacement": {"candle.ohlc", "candle.index", "candle.timestamp", "atr_abs", "setup.sweep_event", "setup.direction", "engine.config"},
    "displacement_to_expansion": {"candle.ohlc", "candle.index", "candle.timestamp", "atr_abs", "setup.displacement_candle", "setup.direction", "engine.config"},
    "expansion_to_retest": {"candle.ohlc", "candle.index", "candle.timestamp", "atr_abs", "setup.active_range", "setup.displacement_candle", "setup.direction", "engine.config", "engine.decider"},
}
FOUNDING_TRANSITIONS = {
    "range_sweep_founding": [["SWEEP"], ["SHADOW_PENDING"]],
    "shadow_resume": [["SWEEP", "EXPANSION"]],
    "sweep_to_displacement": [["DISPLACEMENT"]],
    "displacement_to_expansion": [["EXPANSION"]],
    "expansion_to_retest": [["RETEST"]],
}
#: Inputs a rule may require (the explicit contract of what a step reads).
INPUT_VOCABULARY = frozenset({
    "candle.ohlc", "candle.index", "candle.timestamp",
    "atr_abs",
    "setup.active_range", "setup.sweep_event", "setup.direction", "setup.displacement_candle",
    "setup.shadow_memory", "setup.expansion_entry",
    "engine.htf_clock_id", "engine.position_status", "engine.config", "engine.decider",
    "engine.stop_price",
})
DECIDERS = frozenset({"engine", "resolver"})
#: States the constructor handles (crt_constructor.STRUCTURAL_STATES, by name). RETEST,
#: EXECUTION and RESOLUTION belong to the confirmation and position services.
STRUCTURAL_STATE_NAMES = frozenset({
    "RANGE", "SHADOW_PENDING", "SWEEP", "DISPLACEMENT", "EXPANSION", "EXPIRED",
})

_TOP_FIELDS = frozenset({"schema_version", "profiles", "compat_modes", "rules"})
_PROFILE_FIELDS = frozenset({
    "description", "expansion_expiry_boundary", "atr_producer", "compat_modes_allowed", "deciders",
    "input_admission",
})
_ATR_FIELDS = frozenset({"id", "period_key", "smoothing", "warmup", "alignment", "availability"})
_COMPAT_FIELDS = frozenset({"version", "description"})
_RULE_COMMON = frozenset({
    "id", "kind", "owner", "from_state", "priority", "ops", "required_inputs",
    "supported_profiles", "on_missing", "commit", "transitions", "description",
})
_RULE_CONSTRUCTOR_ONLY = frozenset({"handler", "consumes_candle"})
_RULE_SERVICE_ONLY = frozenset({"evaluated_in", "phase"})
_RULE_OPTIONAL = frozenset({"compat_mode", "deciders", "note", "on_missing_by_profile"})


class ConstructionPolicyError(ValueError):
    """The construction policy is not valid; the message lists every problem."""


def _states() -> frozenset[str]:
    return frozenset(s.name for s in CRTState)


def _shape_problems(policy: dict) -> list[str]:
    """Reject malformed containers before closed-vocabulary membership checks."""
    problems: list[str] = []
    if "schema_version" in policy and not isinstance(policy["schema_version"], str):
        problems.append("schema_version: must be a string")
    for name in ("profiles", "compat_modes"):
        value = policy.get(name)
        if value is not None and (not isinstance(value, dict) or
                                  any(not isinstance(k, str) for k in value)):
            problems.append(f"{name}: must be a mapping with string keys")
    if problems:
        return problems
    for pid, spec in (policy.get("profiles") or {}).items():
        if not isinstance(spec, dict):
            problems.append(f"profiles.{pid}: must be a mapping")
            continue
        for key in ("expansion_expiry_boundary", "input_admission"):
            if key in spec and not isinstance(spec[key], str):
                problems.append(f"profiles.{pid}.{key}: must be a string")
        for key in ("compat_modes_allowed", "deciders"):
            if key in spec and (not isinstance(spec[key], list) or
                                any(not isinstance(v, str) for v in spec[key])):
                problems.append(f"profiles.{pid}.{key}: must be a list of strings")
    rules = policy.get("rules")
    if rules is not None and not isinstance(rules, list):
        problems.append("rules: must be a list")
        return problems
    for index, rule in enumerate(rules or []):
        if not isinstance(rule, dict):
            problems.append(f"rules[{index}]: must be a mapping")
            continue
        for key in ("id", "kind", "owner", "from_state", "handler", "on_missing",
                    "compat_mode", "commit", "phase"):
            if key in rule and not isinstance(rule[key], str):
                problems.append(f"rules[{index}].{key}: must be a string")
        for key in ("ops", "required_inputs", "supported_profiles", "deciders"):
            if key in rule and (not isinstance(rule[key], list) or
                                any(not isinstance(v, str) for v in rule[key])):
                problems.append(f"rules[{index}].{key}: must be a list of strings")
        overrides = rule.get("on_missing_by_profile", {})
        if not isinstance(overrides, dict) or any(
            not isinstance(k, str) or not isinstance(v, str) for k, v in overrides.items()
        ):
            problems.append(f"rules[{index}].on_missing_by_profile: must map profile names to strings")
        if "transitions" in rule and (
            not isinstance(rule["transitions"], list) or
            any(not isinstance(chain, list) or
                any(not isinstance(state, str) for state in chain)
                for chain in rule["transitions"])
        ):
            problems.append(f"rules[{index}].transitions: must be lists of state names")
    return problems


def validate_construction_policy(
    policy: Any,
    *,
    ops: Optional[Iterable[str]] = None,
    transitions: Optional[Mapping[CRTState, Iterable[CRTState]]] = None,
) -> list[str]:
    """Return every problem found (empty list = valid)."""
    problems: list[str] = []
    if not isinstance(policy, dict):
        return ["construction_policy must be a mapping"]
    shapes = _shape_problems(policy)
    if shapes:
        return shapes
    op_ids = frozenset(ops if ops is not None else OPS)
    graph = transitions if transitions is not None else VALID_TRANSITIONS
    state_names = _states()

    missing = _TOP_FIELDS - set(policy)
    if missing:
        problems.append(f"construction_policy missing {sorted(missing)}")
    extra = set(policy) - _TOP_FIELDS
    if extra:
        problems.append(f"construction_policy unknown field(s) {sorted(extra)}")
    if policy.get("schema_version") not in ACCEPTED_POLICY_VERSIONS:
        problems.append(
            f"construction_policy.schema_version {policy.get('schema_version')!r} != "
            f"an accepted version {sorted(ACCEPTED_POLICY_VERSIONS)!r}"
        )

    compat = policy.get("compat_modes")
    compat_ids: set[str] = set()
    if not isinstance(compat, dict):
        problems.append("compat_modes must be a mapping")
    else:
        for cid, spec in compat.items():
            where = f"compat_modes.{cid}"
            if not isinstance(spec, dict) or set(spec) != _COMPAT_FIELDS:
                problems.append(f"{where}: must have exactly {sorted(_COMPAT_FIELDS)}")
                continue
            if not isinstance(spec["version"], int) or isinstance(spec["version"], bool) or spec["version"] < 1:
                problems.append(f"{where}: version must be a positive int (compat modes are versioned)")
            compat_ids.add(cid)

    profiles = policy.get("profiles")
    profile_ids: set[str] = set()
    allowed: dict[str, set[str]] = {}
    if not isinstance(profiles, dict) or not profiles:
        problems.append("profiles must be a non-empty mapping")
    else:
        for pid, spec in profiles.items():
            where = f"profiles.{pid}"
            fields = _PROFILE_FIELDS - {"input_admission"} if policy.get("schema_version") == "1.0" else _PROFILE_FIELDS
            if not isinstance(spec, dict) or set(spec) != fields:
                problems.append(f"{where}: must have exactly {sorted(fields)}")
                continue
            profile_ids.add(pid)
            if spec.get("input_admission", "legacy_v1") not in ("legacy_v1", "strict_founding_v1"):
                problems.append(f"{where}: unknown input_admission policy")
            if spec.get("input_admission") == "strict_founding_v1" and spec["deciders"] != ["engine"]:
                problems.append(f"{where}: strict founding supports the engine decider only")
            if spec["expansion_expiry_boundary"] not in EXPIRY_BOUNDARIES:
                problems.append(
                    f"{where}: expansion_expiry_boundary {spec['expansion_expiry_boundary']!r} "
                    f"not in {sorted(EXPIRY_BOUNDARIES)}"
                )
            atr = spec["atr_producer"]
            if not isinstance(atr, dict) or set(atr) != _ATR_FIELDS or not all(
                isinstance(v, str) and v for v in atr.values()
            ):
                problems.append(f"{where}: atr_producer must name exactly {sorted(_ATR_FIELDS)}")
            modes = spec["compat_modes_allowed"]
            if not isinstance(modes, list) or any(m not in compat_ids for m in modes):
                problems.append(f"{where}: compat_modes_allowed must list declared compat_modes")
                modes = []
            allowed[pid] = set(modes)
            deciders = spec["deciders"]
            if not isinstance(deciders, list) or not deciders or any(d not in DECIDERS for d in deciders):
                problems.append(f"{where}: deciders must be a non-empty subset of {sorted(DECIDERS)}")

    rules = policy.get("rules")
    if not isinstance(rules, list) or not rules:
        problems.append("rules must be a non-empty list")
        return problems

    seen_ids: set[str] = set()
    seen_priority: dict[tuple[str, str], str] = {}
    for idx, rule in enumerate(rules):
        rid = rule.get("id") if isinstance(rule, dict) else None
        where = f"rules[{idx}]({rid})"
        if not isinstance(rule, dict):
            problems.append(f"{where}: must be a mapping")
            continue
        owner = rule.get("owner")
        allowed_fields = _RULE_COMMON | _RULE_OPTIONAL | (
            _RULE_CONSTRUCTOR_ONLY if owner == "constructor" else _RULE_SERVICE_ONLY
        )
        if policy.get("schema_version") == "1.0":
            allowed_fields = allowed_fields - {"on_missing_by_profile"}
        required = _RULE_COMMON | (
            _RULE_CONSTRUCTOR_ONLY if owner == "constructor" else _RULE_SERVICE_ONLY
        )
        if owner not in OWNERS:
            problems.append(f"{where}: owner {owner!r} not in {sorted(OWNERS)}")
            continue
        if required - set(rule):
            problems.append(f"{where}: missing {sorted(required - set(rule))}")
        if set(rule) - allowed_fields:
            problems.append(f"{where}: unknown field(s) {sorted(set(rule) - allowed_fields)}")
        if not isinstance(rid, str) or not rid:
            problems.append(f"{where}: id must be a non-empty string")
        elif rid in seen_ids:
            problems.append(f"{where}: duplicate rule id")
        else:
            seen_ids.add(rid)
        kind = rule.get("kind")
        if kind not in RULE_KINDS:
            problems.append(f"{where}: kind {kind!r} not in {sorted(RULE_KINDS)}")
        from_state = rule.get("from_state")
        if from_state not in state_names and not (owner == "engine_service" and from_state == "*"):
            problems.append(f"{where}: from_state {from_state!r} is not a CRT state")
        prio = rule.get("priority")
        if not isinstance(prio, int) or isinstance(prio, bool):
            problems.append(f"{where}: priority must be an int")
        else:
            # Evaluation order must be total: one priority per (state) for constructor rules,
            # one per (phase) for engine-service rules.
            scope = str(from_state) if owner == "constructor" else f"service:{rule.get('phase')}"
            slot = (scope, prio)
            if slot in seen_priority:
                problems.append(
                    f"{where}: priority {prio} repeats {seen_priority[slot]} in {scope} "
                    f"(order must be total)"
                )
            else:
                seen_priority[slot] = str(rid)

        bad_ops = [o for o in (rule.get("ops") or []) if o not in op_ids]
        if not isinstance(rule.get("ops"), list):
            problems.append(f"{where}: ops must be a list")
        elif bad_ops:
            problems.append(f"{where}: ops not in the closed registry: {bad_ops}")
        inputs = rule.get("required_inputs")
        if not isinstance(inputs, list) or any(i not in INPUT_VOCABULARY for i in inputs):
            problems.append(
                f"{where}: required_inputs must be a list within the input vocabulary "
                f"(unknown: {[i for i in (inputs or []) if i not in INPUT_VOCABULARY]})"
            )
        sup = rule.get("supported_profiles")
        if not isinstance(sup, list) or not sup or any(p not in profile_ids for p in sup):
            problems.append(f"{where}: supported_profiles must name declared profiles")
            sup = []
        on_missing = rule.get("on_missing")
        if on_missing not in ON_MISSING:
            problems.append(f"{where}: on_missing {on_missing!r} not in {sorted(ON_MISSING)}")
        cmode = rule.get("compat_mode")
        overrides = rule.get("on_missing_by_profile", {})
        if any(p not in sup or mode not in ON_MISSING for p, mode in overrides.items()):
            problems.append(f"{where}: on_missing_by_profile must name supported profiles and missing policies")
        if on_missing == "legacy_skip":
            if cmode not in compat_ids:
                problems.append(f"{where}: legacy_skip needs a declared, versioned compat_mode")
            else:
                for p in sup:
                    if overrides.get(p, on_missing) == "legacy_skip" and cmode not in allowed.get(p, set()):
                        problems.append(
                            f"{where}: profile {p} does not permit compat_mode {cmode} "
                            f"(skipped guards must be explicit per profile)"
                        )
        elif cmode is not None:
            problems.append(f"{where}: compat_mode only applies to on_missing: legacy_skip")
        for p in sup:
            effective = overrides.get(p, on_missing)
            if effective == "legacy_skip" and (cmode not in compat_ids or cmode not in allowed.get(p, set())):
                problems.append(f"{where}: effective legacy_skip is not permitted by profile {p}")
            if (kind == "founding" and profiles[p].get("input_admission") == "strict_founding_v1"
                    and effective != "reject"):
                problems.append(f"{where}: strict founding must reject missing inputs")
        if "deciders" in rule and (
            not isinstance(rule["deciders"], list)
            or not rule["deciders"]
            or any(d not in DECIDERS for d in rule["deciders"])
        ):
            problems.append(f"{where}: deciders must be a non-empty subset of {sorted(DECIDERS)}")
        elif "deciders" in rule:
            for p in sup:
                if any(d not in profiles[p]["deciders"] for d in rule["deciders"]):
                    problems.append(f"{where}: deciders exceed profile {p}'s permitted deciders")

        commit = rule.get("commit")
        hops = rule.get("transitions")
        if commit not in COMMITS:
            problems.append(f"{where}: commit {commit!r} not in {sorted(COMMITS)}")
        if not isinstance(hops, list) or any(
            not isinstance(c, list) or not all(s in state_names for s in c) for c in hops
        ):
            problems.append(f"{where}: transitions must be a list of state-name chains")
        elif any(not chain for chain in hops):
            problems.append(f"{where}: transition chains must be non-empty")
        elif commit == "none" and hops:
            problems.append(f"{where}: commit none must declare no transitions")
        elif commit in ("transition", "reset") and not hops:
            problems.append(f"{where}: commit {commit} must declare its transition chain(s)")
        elif commit == "reset" and any(c != ["RANGE"] for c in hops):
            problems.append(f"{where}: a reset commits RANGE only")
        elif commit == "transition" and from_state in state_names:
            for chain in hops:
                prev = CRTState[from_state]
                for target in chain:
                    if CRTState[target] not in graph.get(prev, ()):
                        problems.append(
                            f"{where}: hop {prev.name} -> {target} is not an identity edge "
                            f"(VALID_TRANSITIONS)"
                        )
                    prev = CRTState[target]

        if kind in ("dwell", "observation") and commit == "transition":
            problems.append(f"{where}: a {kind} rule may not commit a state transition")
        if owner == "constructor":
            if rule.get("handler") not in CONSTRUCTOR_HANDLER_IDS:
                problems.append(
                    f"{where}: handler {rule.get('handler')!r} not in the closed constructor set"
                )
            elif rule.get("ops") != HANDLER_OPERATIONS[rule["handler"]]:
                problems.append(f"{where}: operations disagree with the handler operation binding")
            if (rule.get("handler") in HANDLER_STATES and
                    from_state != HANDLER_STATES[rule["handler"]]):
                problems.append(f"{where}: from_state disagrees with the handler state binding")
            handler = rule.get("handler")
            if (handler in FOUNDING_INPUTS) != (kind == "founding"):
                problems.append(f"{where}: founding kind disagrees with the closed handler binding")
            if handler in FOUNDING_INPUTS and any(
                profiles[p].get("input_admission") == "strict_founding_v1" for p in sup
            ):
                if set(rule.get("required_inputs", [])) != FOUNDING_INPUTS[handler]:
                    problems.append(f"{where}: strict founding inputs disagree with the handler input binding")
                if (rule.get("consumes_candle") is not True or rule.get("commit") != "transition" or
                        rule.get("transitions") != FOUNDING_TRANSITIONS[handler]):
                    problems.append(f"{where}: strict founding commit disagrees with the handler transition binding")
            if not isinstance(rule.get("consumes_candle"), bool):
                problems.append(f"{where}: consumes_candle must be a bool")
            elif kind in ("dwell", "observation") and rule["consumes_candle"]:
                problems.append(f"{where}: a {kind} rule never consumes the candle")
            if kind in ("confirmation_event", "position_event"):
                problems.append(f"{where}: {kind} belongs to an engine service, not the constructor")
        else:
            if rule.get("phase") not in PHASES:
                problems.append(f"{where}: phase {rule.get('phase')!r} not in {sorted(PHASES)}")
            if not isinstance(rule.get("evaluated_in"), str) or not rule.get("evaluated_in"):
                problems.append(f"{where}: evaluated_in must name the engine service site")

    # Every profile must give every structural state at least one constructor rule.
    for p in profile_ids:
        handlers = [r.get("handler") for r in rules
                    if isinstance(r, dict) and r.get("owner") == "constructor"
                    and p in (r.get("supported_profiles") or [])]
        if set(handlers) != CONSTRUCTOR_HANDLER_IDS or len(handlers) != len(set(handlers)):
            problems.append(f"profile {p}: each closed constructor handler must occur exactly once")
        covered = {
            r.get("from_state") for r in rules
            if isinstance(r, dict) and r.get("owner") == "constructor"
            and p in (r.get("supported_profiles") or [])
        }
        for name in sorted(STRUCTURAL_STATE_NAMES - covered):
            problems.append(f"profile {p}: structural state {name} has no constructor rule")
    handler_for_state = {}
    for r in rules:
        if isinstance(r, dict) and r.get("owner") == "constructor":
            handler_for_state.setdefault(r.get("handler"), set()).add(r.get("from_state"))
    for h, states in handler_for_state.items():
        if len(states) > 1:
            problems.append(f"handler {h!r} is used for more than one state: {sorted(states)}")
    return problems


def _policy_from_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        doc = yaml.load(fh, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))  # libyaml when present: same data, faster
    if not isinstance(doc, dict) or "construction_policy" not in doc:
        raise ConstructionPolicyError(f"{path}: no construction_policy block")
    return doc["construction_policy"]


@lru_cache(maxsize=8)  # structural: cache size (performance, not behaviour)
def _load_cached(path_str: str, mtime_ns: int, size: int) -> dict:
    policy = _policy_from_yaml(Path(path_str))
    problems = validate_construction_policy(policy)
    if problems:
        raise ConstructionPolicyError(
            "invalid construction_policy:\n  " + "\n  ".join(problems)
        )
    return policy


def load_construction_policy(path: Optional[Path] = None) -> dict:
    """The validated policy. Fail-closed: any problem raises ``ConstructionPolicyError``.

    Validated source data is cached by file identity; callers receive a defensive copy."""
    p = Path(path) if path is not None else DEFAULT_POLICY_PATH
    st = p.stat()
    return deepcopy(_load_cached(str(p.resolve()), st.st_mtime_ns, st.st_size))


def rules_for(policy: Mapping[str, Any], state_name: str, profile: str) -> list[dict]:
    """Constructor rules that apply to ``state_name`` under ``profile``, in evaluation order
    (ascending priority)."""
    out = [
        r for r in policy["rules"]
        if r["owner"] == "constructor" and r["from_state"] == state_name
        and profile in r["supported_profiles"]
    ]
    return sorted(out, key=lambda r: r["priority"])

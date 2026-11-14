"""Floor: the ontology's `event_bound_inputs` bindings describe the CRT engine as it really is.

`base_inputs` names five leaves that the CRT engine records (disp_open, disp_close, retest_close,
retest_candle_index, current_candle_index). The `event_bound_inputs` section says which engine field
holds each, which method writes / clears it, which CRT state it belongs to and which other surface
keeps a copy. A declaration nothing checks is decoration, so every named thing is looked up in the real
code here. The pure data-shape check is features.registry.validate_event_bound_inputs (it cannot import
the engine: the engine imports that package).
"""
from __future__ import annotations

import ast
import copy
import dataclasses
import inspect
import textwrap

import pytest

from config_layer import crt_engine_v2 as engine
from config_layer.crt_setup_context import SetupContext
from config_layer.state_identity import CRTState
from features import crt_state_resolver as resolver
from features.registry import load_ontology, validate_event_bound_inputs, validate_registry

BOUND = {"disp_open", "disp_close", "retest_close", "retest_candle_index", "current_candle_index"}
OWNERS = {"SetupContext": SetupContext, "EngineState": engine.EngineState}
HOLDER_SURFACES = {"CRTStateMemory": resolver.CRTStateMemory}


def _assigns_attribute(cls_name: str, method: str, attr: str) -> bool:
    """True when `Class.method` assigns (or augments) some `<expr>.attr` in its own source."""
    cls = getattr(engine, cls_name, None)
    fn = getattr(cls, method, None) if cls is not None else None
    if fn is None:
        return False
    tree = ast.parse(textwrap.dedent(inspect.getsource(fn)))
    for node in ast.walk(tree):
        targets = (node.targets if isinstance(node, ast.Assign)
                   else [node.target] if isinstance(node, (ast.AugAssign, ast.AnnAssign)) else [])
        for t in targets:
            if isinstance(t, ast.Attribute) and t.attr == attr:
                return True
    return False


def engine_problems(ont: dict) -> list[str]:
    """Cross-check every binding against the live engine/resolver code. Empty == consistent."""
    problems: list[str] = []
    crt_states = {s.name for s in CRTState}
    for name, spec in (ont.get("event_bound_inputs") or {}).items():
        where = f"event_bound_inputs '{name}'"
        owner_cls = OWNERS.get(spec["memory"]["owner"])
        field = spec["memory"]["field"]
        if owner_cls is None:
            problems.append(f"{where}: unknown memory owner {spec['memory']['owner']!r}")
        elif field not in {f.name for f in dataclasses.fields(owner_cls)}:
            problems.append(f"{where}: {spec['memory']['owner']} has no field {field!r}")
        state = spec["event"]["state"]
        if state is not None and state not in crt_states:
            problems.append(f"{where}: {state!r} is not a CRTState")
        for kind in ("written_by", "cleared_by"):
            for ref in spec[kind]:
                cls_name, method = ref.split(".")
                if not _assigns_attribute(cls_name, method, field):
                    problems.append(f"{where}: {kind} {ref} does not assign .{field} in crt_engine_v2")
        for holder in spec["other_holders"]:
            cls = HOLDER_SURFACES.get(holder["surface"])
            if cls is None:
                problems.append(f"{where}: unknown holder surface {holder['surface']!r}")
            elif holder["field"] not in {f.name for f in dataclasses.fields(cls)}:
                problems.append(f"{where}: {holder['surface']} has no field {holder['field']!r}")
    return problems


@pytest.fixture(scope="module")
def ont() -> dict:
    return load_ontology()


def test_section_matches_the_registry_validators(ont):
    assert validate_event_bound_inputs(ont) == []
    assert validate_registry(ont) == []


def test_exactly_the_five_crt_bound_leaves_are_bound(ont):
    assert set(ont["event_bound_inputs"]) == BOUND
    assert BOUND <= set(ont["base_inputs"])


def test_every_binding_names_real_engine_code(ont):
    assert engine_problems(ont) == []


def test_every_fm_that_reads_a_bound_leaf_is_found(ont):
    """The leaves are consumed by FM-027 / FM-096 (retrace) and FM-070 (bars since retest)."""
    readers: dict[str, set[str]] = {k: set() for k in BOUND}
    for section, body in ont.items():
        if not isinstance(body, dict):
            continue
        for spec in body.values():
            if isinstance(spec, dict) and str(spec.get("id", "")).startswith("FM-"):
                for dep in spec.get("depends_on") or []:
                    if dep in readers:
                        readers[dep].add(spec["id"])
    assert readers["disp_open"] == readers["disp_close"] == readers["retest_close"] == {"FM-027", "FM-096"}
    assert readers["retest_candle_index"] == readers["current_candle_index"] == {"FM-070"}


# ── the checks can fail: planted breakage ─────────────────────────────────────────────────────

def _planted(ont, mutate):
    bad = copy.deepcopy(ont)
    mutate(bad["event_bound_inputs"])
    return bad


def test_planted_unknown_leaf_is_caught(ont):
    def mutate(s):
        s["ghost_open"] = copy.deepcopy(s["disp_open"])
    assert any("not a declared base_inputs leaf" in p for p in validate_event_bound_inputs(_planted(ont, mutate)))


def test_planted_missing_field_and_bad_vocab_are_caught(ont):
    def mutate(s):
        del s["disp_open"]["availability"]
        s["disp_close"]["kind"] = "tick"
    problems = validate_event_bound_inputs(_planted(ont, mutate))
    assert any("missing required field 'availability'" in p for p in problems)
    assert any("kind 'tick'" in p for p in problems)


def test_planted_on_key_is_caught(ont):
    """The YAML 1.1 trap this section hit: a bare `on:` key parses as boolean True."""
    def mutate(s):
        s["disp_open"]["event"] = {"state": "DISPLACEMENT", True: "entry into DISPLACEMENT"}
    assert any("event must be" in p for p in validate_event_bound_inputs(_planted(ont, mutate)))


def test_planted_nonexistent_writer_field_and_state_are_caught(ont):
    def mutate(s):
        s["disp_open"]["written_by"] = ["StateMachine.no_such_method"]
        s["disp_close"]["memory"] = {"owner": "SetupContext", "field": "no_such_field"}
        s["retest_close"]["event"] = {"state": "NOT_A_STATE", "when": "x"}
        s["retest_candle_index"]["other_holders"] = [
            {"surface": "CRTStateMemory", "field": "no_such_field", "equality": "UNVERIFIED"}]
    problems = engine_problems(_planted(ont, mutate))
    assert any("no_such_method" in p for p in problems)
    assert any("has no field 'no_such_field'" in p and "SetupContext" in p for p in problems)
    assert any("NOT_A_STATE" in p for p in problems)
    assert any("CRTStateMemory has no field" in p for p in problems)


def test_a_writer_that_does_not_assign_the_field_is_caught(ont):
    """reset_to_range really assigns retest_candle; process_candle really does not."""
    def mutate(s):
        s["retest_close"]["written_by"] = ["CRTEngine.process_candle"]
    problems = engine_problems(_planted(ont, mutate))
    assert any("CRTEngine.process_candle does not assign .retest_candle" in p for p in problems)

"""The published equation map (HtmlArtifacts/equation_map.html) matches what its sources give now.

Built by ``python scripts/analysis/build_equation_map.py --publish``. Its sources reach beyond the
registry (src/strategies/*.py, position sizing, the active config), so this test is deliberately NOT in
the governance GREEN_FLOOR: a strategy edit in one session must not turn the floor red for every other
session. Run it, or ``--check-published``, before relying on the page.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _builder():
    name = "build_equation_map"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, ROOT / "scripts/analysis/build_equation_map.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


@pytest.fixture(scope="module")
def bem():
    return _builder()


@pytest.fixture(scope="module")
def result(bem):
    return bem.build()


def test_published_page_matches_its_sources(bem, result):
    assert bem.published_is_current(result), (
        "HtmlArtifacts/equation_map.html is stale; run python scripts/analysis/build_equation_map.py --publish")


def test_published_page_is_reproducible(bem, result):
    data = bem.publishable(result)
    assert data["built_at_utc"] is None and data["exit"]["backend_status"] is None and data["published"]
    assert result["built_at_utc"] is not None, "the results/ build keeps its timestamp"


def test_list_cross_references_are_not_fm_nodes(bem):
    ontology = {
        "feature_compositions": {"upper_wick_ratio": {"id": "FM-011", "formula": "a/b", "depends_on": []}},
        "decision_chain_formulas": {"fraction_above_close": {"id": "FM-200", "formula": "x", "depends_on": [],
                                                             "distinct_from": [{"id": "FM-011"}]}},
    }
    nodes, _ = bem.fm_layer(ontology, [])
    assert [n["id"] for n in nodes] == ["FM-011", "FM-200"]


def test_gap_matcher_resolves_ids_and_templated_names(bem):
    ontology = {"derived_metrics": {
        "base": {"id": "FM-001", "formula": "a", "depends_on": []},
        "zones": {"id": "FM-142", "depends_on": [],
                  "formula": "For kind in {order_block, fvg}: {kind}_zone_side = +1; {kind}_zone_high = h"},
        "uses_id": {"id": "FM-002", "formula": "b", "depends_on": ["FM-001", "SP-003", "SP-014", "ghost_input"]},
    }, "structural": [{"id": "SP-003"}]}
    fm, index = bem.fm_layer(ontology, [])
    assert index["order_block_zone_side"] == "FM-142" and index["fvg_zone_high"] == "FM-142"
    crt = {"feature_states": [], "states": []}
    gaps = bem.joins_and_gaps(fm, index, crt, [], known_ids=bem.declared_ids(ontology))["gaps"]
    items = {g["item"]: g["gap"] for g in gaps}
    assert set(items) == {"SP-014", "ghost_input"}, items          # FM-001 and SP-003 resolve
    assert "no registry entry declares" in items["SP-014"]          # an undeclared id is named as such


def test_declared_base_inputs_are_not_gaps(bem):
    ontology = {"derived_metrics": {"x": {"id": "FM-001", "formula": "a", "depends_on": ["disp_open", "ghost"]}},
                "base_inputs": ["disp_open"]}
    fm, index = bem.fm_layer(ontology, [])
    crt = {"feature_states": [], "states": []}
    gaps = bem.joins_and_gaps(fm, index, crt, [], base_inputs=set(ontology["base_inputs"]))["gaps"]
    assert [g["item"] for g in gaps] == ["ghost"]


def test_real_gaps_are_not_hidden_by_the_matcher(result):
    from features.registry import load_ontology

    items = {g["item"] for g in result["gaps"]}
    assert "spread_pct" in items                                    # genuinely undeclared today
    assert "SP-014" not in items                                    # registered in the ontology (restored 2026-11-04)
    assert not any(re.fullmatch(r"FM-\d{3}", i) for i in items)     # a registered FM id is never a gap
    assert not items & set(load_ontology()["base_inputs"])          # a declared leaf is never a gap


def test_event_bound_inputs_become_crt_state_to_fm_edges(result):
    bound = result["event_bound"]
    assert set(bound) == {"disp_open", "disp_close", "retest_close", "retest_candle_index", "current_candle_index"}
    edges = {(e["from"], e["to"], e["via"]) for e in result["edges"] if e["kind"] == "event_bound_input"}
    # FM-027 / FM-096 depend on the displacement candle and the retest candle: the FM -> CRT-state edge.
    for via, state in (("disp_open", "DISPLACEMENT"), ("disp_close", "DISPLACEMENT"), ("retest_close", "RETEST")):
        assert (f"CRT:{state}", "FM-027", via) in edges and (f"CRT:{state}", "FM-096", via) in edges
    assert ("CRT:RETEST", "FM-070", "retest_candle_index") in edges
    assert ("CRT:process_candle", "FM-070", "current_candle_index") in edges      # bar-scoped: no CRT state
    assert bound["retest_close"]["read_by_fm"] == ["FM-027", "FM-096"]


def test_builder_builds_edges_from_a_synthetic_binding(bem):
    ontology = {"event_bound_inputs": {"disp_open": {"event": {"state": "DISPLACEMENT", "when": "x"}}}}
    fm = [{"id": "FM-027", "depends_on": ["disp_open", "close"]}, {"id": "FM-001", "depends_on": ["close"]}]
    bound, edges = bem.event_bound_layer(ontology, fm)
    assert edges == [{"from": "CRT:DISPLACEMENT", "to": "FM-027", "kind": "event_bound_input", "via": "disp_open"}]
    assert bound["disp_open"]["read_by_fm"] == ["FM-027"]


def test_every_registered_fm_entry_is_on_the_map(result):
    from features.registry import load_ontology

    entries = [(s, n) for s, body in load_ontology().items() if isinstance(body, dict)
               for n, spec in body.items()
               if isinstance(spec, dict) and re.fullmatch(r"FM-\d{3}", str(spec.get("id")))]
    assert result["counts"]["fm"] == len(entries)


def test_every_strategy_threshold_has_a_value(result):
    # S1-S10 also hold BaseStrategy's capital-management dict as `_cfg`; the builder once read that
    # one and published every S1-S10 threshold as null. A read threshold with no value is the defect.
    empty = {s["id"]: [k for k, v in s["config"].items() if v is None]
             for s in result["strategies"] if not s["config_error"]}
    assert not {sid: keys for sid, keys in empty.items() if keys}, empty
    s1 = next(s for s in result["strategies"] if s["id"] == "S1")
    assert "min_score" in s1["config"] and "total_capital_inr" not in s1["config"]


def test_navigation_strip_is_carried_over(bem, result, tmp_path):
    nav = '<!-- research-nav:start --><nav>x</nav><!-- research-nav:end -->'
    page = tmp_path / "equation_map.html"
    page.write_text(f"old {nav} old", encoding="utf-8")
    out = bem.render_published(result, page)
    assert nav in out and out.startswith("<!-- GENERATED")
    embedded = re.search(r'<script id="data" type="application/json">(.*?)</script>', out, re.S).group(1)
    assert json.loads(embedded.replace("<\\/", "</"))["published"] is True

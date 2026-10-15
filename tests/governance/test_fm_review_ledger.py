"""FM review-name ledger: every atlas review cell is accounted for, and adjudication is consistent.

Collection coverage (did a reviewer submit this cell) is tested separately from semantic acceptance
(what the name was accepted as)."""

from __future__ import annotations

import copy
from collections import Counter

import pytest

from features.registry import load_ontology, validate_review_ledger
from features.registry.review_ledger import (
    atlas_adjudication_payload,
    atlas_embedded_adjudication,
    atlas_submitted_cells,
    extract_atlas_reviews,
    load_review_ledger,
    normalize,
)


@pytest.fixture(scope="module")
def ledger():
    return load_review_ledger()


@pytest.fixture(scope="module")
def atlas():
    return extract_atlas_reviews()


def _rec(ledger, rid):
    return next(r for r in ledger["records"] if r["id"] == rid)


# ── consistency ──────────────────────────────────────────────────────────────────────────────
def test_ledger_validates_against_ontology(ledger):
    assert validate_review_ledger(ledger) == []


def test_unresolved_name_planted_as_alias_is_caught(ledger):
    led = copy.deepcopy(ledger)
    ont = load_ontology()
    rec = next(r for r in led["records"] if r["semantic"] == "UNRESOLVED")
    spec = next(s for sec in ("derived_metrics", "rolling_indicators", "structural_states", "primitives")
                for s in (ont.get(sec) or {}).values() if isinstance(s, dict) and s.get("id") == rec["fm_id"])
    spec["aliases"] = list(spec.get("aliases") or []) + [rec["normalized"]]
    assert any("unresolved name" in p for p in validate_review_ledger(led, ont))


def test_accepted_alias_missing_from_ontology_is_caught(ledger):
    led = copy.deepcopy(ledger)
    rec = next(r for r in led["records"] if r["semantic"] == "ALIAS_OF_EXISTING")
    rec["normalized"] = rec["exact_name"] = "zz_not_registered_anywhere"
    assert any("missing from" in p for p in validate_review_ledger(led))


def test_context_bound_name_planted_as_alias_is_caught(ledger):
    led = copy.deepcopy(ledger)
    ont = load_ontology()
    rec = next(r for r in led["records"] if r["semantic"] == "CONTEXT_BOUND")
    spec = next(s for sec in ("derived_metrics", "rolling_indicators", "structural_states", "primitives")
                for s in (ont.get(sec) or {}).values() if isinstance(s, dict) and s.get("id") == rec["fm_id"])
    spec["aliases"] = list(spec.get("aliases") or []) + [rec["normalized"]]
    assert any("context_bound name" in p for p in validate_review_ledger(led, ont))


def test_unresolved_without_blocker_is_caught(ledger):
    led = copy.deepcopy(ledger)
    rec = next(r for r in led["records"] if r["semantic"] == "UNRESOLVED")
    rec["blocker"] = ""
    assert any("needs a blocker" in p for p in validate_review_ledger(led))


def test_atlas_shows_the_ledger_adjudication(ledger):
    assert atlas_embedded_adjudication() == atlas_adjudication_payload(ledger)


# ── collection coverage ──────────────────────────────────────────────────────────────────────
def test_every_submitted_atlas_cell_is_in_the_ledger_exactly_once(ledger):
    atlas_cells = atlas_submitted_cells()
    ledger_cells = Counter((r["round"], r["reviewer"], r["fm_id"], r["exact_name"])
                           for r in ledger["records"] if r["collection"] == "SUBMITTED")
    assert set(ledger_cells) == atlas_cells
    assert max(ledger_cells.values()) == 1
    assert len(atlas_cells) == 1572


def test_missing_submissions_stay_distinguishable(ledger, atlas):
    fm_ids = [f["fm_id"] for f in atlas["formulas"]]
    for rd in ledger["rounds"]:
        n = rd["round"]
        for reviewer, info in rd["reviewers"].items():
            recs = [r for r in ledger["records"] if r["round"] == n and r["reviewer"] == reviewer]
            if info["collection"] == "REVIEWER_NOT_SUBMITTED":
                assert recs == [], (n, reviewer)
                continue
            assert sorted(r["fm_id"] for r in recs) == sorted(fm_ids), (n, reviewer)
            submitted = [r for r in recs if r["collection"] == "SUBMITTED"]
            assert len(submitted) == info["entries"], (n, reviewer)
            for r in recs:
                if r["collection"] == "ENTRY_NOT_SUPPLIED":
                    assert r["exact_name"] is None and r["semantic"] == "NOT_APPLICABLE"


def test_submitted_formula_text_is_verbatim(ledger, atlas):
    for n, reviews in atlas["rounds"].items():
        for rev in reviews:
            for fm, e in rev["entries"].items():
                rec = next(r for r in ledger["records"] if r["round"] == n
                           and r["reviewer"] == rev["reviewer"] and r["fm_id"] == fm)
                if n == 1:
                    assert rec["submitted_formula"] == "NOT_RECORDED"
                elif not str(e.get("formula") or "").strip():
                    assert rec["submitted_formula"] is None
                else:
                    assert rec["submitted_formula"] == e["formula"]


def test_exact_wording_is_kept_per_record_even_when_it_normalizes_alike(ledger):
    a = _rec(ledger, "R2-GEM-FM-001")
    b = _rec(ledger, "R1-GPT-FM-001")
    assert a["exact_name"] == "Absolute Body Size" and a["normalized"] == "absolute_body_size"
    assert b["exact_name"] == "absolute_candle_body"
    for r in ledger["records"]:
        if r["collection"] == "SUBMITTED":
            assert r["normalized"] == normalize(r["exact_name"])


def test_unkeyed_round4_material_is_preserved_unbound(ledger, atlas):
    g4 = next(r for r in atlas["rounds"][4] if r["reviewer"] == "Gemini")
    texts = {u["text"] for u in ledger["unkeyed"]}
    for item in ("raw_open", "trading_session", "volume_spike_flag", "etc."):
        assert item in texts
    assert any(t.startswith("FM-075") for t in texts)
    assert any("CSV" in t for t in texts)
    assert all(u["semantic"] == "UNRESOLVED" and u["bound_id"] is None for u in ledger["unkeyed"])
    assert "Other names" in g4["raw_text"]


# ── semantic pins (decisions that must not drift silently) ───────────────────────────────────
@pytest.mark.parametrize("rid,semantic,bound", [
    ("R1-GEM-FM-085", "CANONICAL_NAME", "FM-085"),
    ("R1-GPT-FM-085", "ALIAS_OF_EXISTING", "FM-085"),
    ("R1-GPT-FM-075", "DISTINCT_IDENTITY", "FM-130"),      # signed ATR distance = un-squashed
    ("R2-GRK-FM-126", "DISTINCT_IDENTITY", "FM-138"),
    ("R1-GEM-FM-011", "CANONICAL_NAME", "FM-011"),        # known overlap with FM-103's vector key
    # same name proposed for FM-024 and FM-028: each reviewer's own formula settles its row,
    # the name stays out of every alias list
    ("R2-GPT-FM-024", "CONTEXT_BOUND", "FM-024"),
    ("R2-GRK-FM-028", "CONTEXT_BOUND", "FM-028"),
    ("R2-GEM-FM-022", "CONTEXT_BOUND", "FM-022"),         # basis word wrong, formula is FM-022's
    ("R1-GRK-FM-098", "DISTINCT_IDENTITY", "UNK-008"),    # 'unfilled' FVG = the open UNK concept
    # user decisions 2026-10-16
    ("R1-GEM-FM-045", "DISTINCT_IDENTITY", "FM-066"),     # swing price name on the flag slot
    ("R1-GEM-FM-066", "DISTINCT_IDENTITY", "FM-140"),     # 'active' swing = nearest live level
    ("R1-GEM-FM-027", "DISTINCT_IDENTITY", "FM-096"),     # retraced share, not FM-027's kept share
    ("R2-GEM-FM-027", "CONTEXT_BOUND", "FM-096"),         # same name bound to FM-027 by DeepSeek
    ("R1-GEM-FM-114", "UNRESOLVED", None),                # harami != inside bar
    ("R4-GRK-FM-027", "CONTEXT_BOUND", "FM-027"),         # retrace name, but FM-027's own formula
])
def test_semantic_pins(ledger, rid, semantic, bound):
    rec = _rec(ledger, rid)
    assert (rec["semantic"], rec["bound_id"]) == (semantic, bound)

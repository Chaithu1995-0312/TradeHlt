"""FM review-name ledger — reviewed names, their provenance, and what each was adjudicated to.

The canonical feature atlas (HtmlArtifacts/canonical_feature_atlas.html) collects model naming
reviews of every FM identity, round by round. Collection is not acceptance. This module keeps the
two apart:

    configs/formulas/fm_review_ledger.yaml   one record per (round, reviewer, FM) cell, verbatim
                                             name + submitted formula, collection status, semantic
                                             status, bound identity, blocker
    market_ontology.yaml `aliases:`          only the names the ledger ACCEPTED (read-side, never
                                             emitted, never a vector slot)

`extract_atlas_reviews` re-reads the atlas so a floor test can prove every submitted cell is in the
ledger. `validate_review_ledger` returns a list of problems; empty == consistent.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
LEDGER_PATH = _REPO / "configs" / "formulas" / "fm_review_ledger.yaml"
ATLAS_PATH = _REPO / "HtmlArtifacts" / "canonical_feature_atlas.html"

COLLECTION_STATUSES = ("SUBMITTED", "ENTRY_NOT_SUPPLIED")
ROSTER_STATUSES = ("SUBMITTED", "PARTIAL_SUMMARY", "REVIEWER_NOT_SUBMITTED")
SEMANTIC_STATUSES = ("CANONICAL_NAME", "ALIAS_OF_EXISTING", "DISTINCT_IDENTITY", "CONTEXT_BOUND",
                     "UNRESOLVED", "NOT_APPLICABLE")
REVIEWERS = ("Gemini", "ChatGPT", "Grok", "DeepSeek")
_ROUND1_MAPS = (("Gemini", "geminiByFm"), ("ChatGPT", "chatgptByFm"), ("Grok", "grokByFm"),
                ("DeepSeek", "deepseekByFm"))
_FM_SECTIONS = ("source_inputs", "primitives", "feature_compositions", "derived_metrics",
                "rolling_indicators", "temporal_context", "structural_states")


def normalize(name: str) -> str:
    """Lowercase alphanumeric runs joined by '_' (the atlas's own word split, made an identifier)."""
    return "_".join(re.findall(r"[a-z0-9]+", str(name).lower()))


# ── atlas extraction ─────────────────────────────────────────────────────────────────────────
def _json_after(line: str, prefix: str):
    body = line[len(prefix):].rstrip().rstrip(";")
    if body.endswith(")"):
        body = body[:-1]
    return json.loads(body)


def extract_atlas_reviews(path: Path | None = None) -> dict:
    """Return {"formulas": [...], "rounds": {n: [review, ...]}} exactly as the atlas stores them.

    Each review is {"reviewer", "entries": {fm_id: {"name", "formula"?, ...}}, ...source fields}.
    Round 1 carries names only (the atlas records formula_submissions NOT_RECORDED)."""
    lines = (path or ATLAS_PATH).read_text(encoding="utf-8").split("\n")
    by_prefix = {}
    for ln in lines:
        for p in ("const geminiByFm=", "const chatgptByFm=", "const grokByFm=", "const deepseekByFm=",
                  "archive.reviews.push(", "const round3=", "const round4="):
            if ln.startswith(p):
                by_prefix[p] = ln
        if ln.startswith('<script id="fm-review-round-2"'):
            by_prefix["round2"] = re.sub(r"^<script[^>]*>", "", ln).replace("</script>", "")
    missing = [p for p in ("const geminiByFm=", "archive.reviews.push(", "const round3=",
                           "const round4=", "round2") if p not in by_prefix]
    if missing:
        raise ValueError(f"atlas layout changed; review blocks not found: {missing}")
    r2 = json.loads(by_prefix["round2"])
    push = "archive.reviews.push("
    r2_reviews = list(r2["reviews"]) + [_json_after(by_prefix[push], push)]
    r1 = []
    for reviewer, var in _ROUND1_MAPS:
        m = _json_after(by_prefix[f"const {var}="], f"const {var}=")
        r1.append({"reviewer": reviewer, "entries": {k: {"name": v} for k, v in m.items()}})
    r3 = _json_after(by_prefix["const round3="], "const round3=")
    r4 = _json_after(by_prefix["const round4="], "const round4=")
    return {"formulas": r2["formulas"], "round2_meta": {k: v for k, v in r2.items() if k not in
                                                        ("formulas", "reviews")},
            "rounds": {1: r1, 2: r2_reviews, 3: r3["reviews"], 4: r4["reviews"]},  # structural: review round ids
            "round_meta": {3: {k: v for k, v in r3.items() if k != "reviews"},  # structural: review round ids
                           4: {k: v for k, v in r4.items() if k != "reviews"}}}  # structural: review round ids


def atlas_submitted_cells(path: Path | None = None) -> set[tuple[int, str, str, str]]:
    """{(round, reviewer, fm_id, exact_name)} for every name the atlas holds."""
    atlas = extract_atlas_reviews(path)
    return {(n, r["reviewer"], fm, e["name"]) for n, revs in atlas["rounds"].items()
            for r in revs for fm, e in r["entries"].items()}


def atlas_adjudication_payload(ledger: dict) -> dict:
    """The compact adjudication view the atlas embeds as `<script id="fm-review-adjudication">`.

    cells["<round>|<reviewer>|<fm_id>"] = [semantic, bound_id, blocker_index | None]"""
    blockers: list[str] = []
    index: dict[str, int] = {}

    def bix(text):
        if not text:
            return None
        if text not in index:
            index[text] = len(blockers)
            blockers.append(text)
        return index[text]

    cells = {}
    counts: dict[str, int] = {}
    for r in ledger["records"]:
        counts[r["semantic"]] = counts.get(r["semantic"], 0) + 1
        cells[f"{r['round']}|{r['reviewer']}|{r['fm_id']}"] = [
            r["semantic"], r.get("bound_id"), bix(r.get("blocker") or r.get("rationale"))]
    return {"source": "configs/formulas/fm_review_ledger.yaml", "adjudicated": ledger.get("adjudicated"),
            "counts": counts, "blockers": blockers, "cells": cells,
            "unkeyed": [[u["id"], u["text"], u["blocker"]] for u in ledger.get("unkeyed") or []]}


def atlas_embedded_adjudication(path: Path | None = None) -> dict | None:
    for ln in (path or ATLAS_PATH).read_text(encoding="utf-8").split("\n"):
        if ln.startswith('<script id="fm-review-adjudication"'):
            return json.loads(re.sub(r"^<script[^>]*>", "", ln).replace("</script>", ""))
    return None


# ── ledger ───────────────────────────────────────────────────────────────────────────────────
def load_review_ledger(path: Path | None = None) -> dict:
    import yaml  # lazy, as in _loader
    return yaml.safe_load((path or LEDGER_PATH).read_text(encoding="utf-8"))


def _identity_names(ont: dict) -> dict[str, dict[str, set[str]]]:
    """{fm_id: {"own": {key, vector_key}, "aliases": {...}}} over every FM-bearing section."""
    out: dict[str, dict[str, set[str]]] = {}
    for section in _FM_SECTIONS:
        for key, spec in (ont.get(section) or {}).items():
            if not isinstance(spec, dict) or not str(spec.get("id", "")).startswith("FM-"):
                continue
            rec = out.setdefault(spec["id"], {"own": set(), "aliases": set()})
            rec["own"].add(key)
            vk = (spec.get("lineage") or {}).get("vector_key") or spec.get("vector_key")
            if isinstance(vk, str) and vk:
                rec["own"].add(vk)
            rec["aliases"].update(str(a) for a in (spec.get("aliases") or []))
    return out


def _node_aliases(ont: dict) -> dict[str, set[str]]:
    """{id: aliases} for every FM / SEM / UNK node that declares an `aliases` list."""
    out: dict[str, set[str]] = {}

    def walk(node):
        if isinstance(node, dict):
            i = node.get("id")
            if isinstance(i, str) and re.match(r"^(FM|SEM|UNK)-\d+$", i):
                out.setdefault(i, set()).update(str(a) for a in (node.get("aliases") or []))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(ont)
    return out


def _declared_ids(ont: dict) -> set[str]:
    ids: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            i = node.get("id")
            if isinstance(i, str) and re.match(r"^(FM|SEM|UNK)-\d+$", i):
                ids.add(i)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(ont)
    return ids


def validate_review_ledger(ledger: dict | None = None, ontology: dict | None = None) -> list[str]:
    """Consistency of the ledger with itself and with the ontology's alias lists."""
    from features.registry._loader import load_ontology
    led = ledger if ledger is not None else load_review_ledger()
    ont = ontology if ontology is not None else load_ontology()
    problems: list[str] = []
    names = _identity_names(ont)
    declared = _declared_ids(ont)
    overlaps = {frozenset(o["ids"]) for o in (led.get("known_name_overlaps") or [])}

    # 1. ontology-wide alias uniqueness: no name may resolve to two FM identities
    owner: dict[str, set[str]] = {}
    for fm, rec in names.items():
        for n in rec["own"] | rec["aliases"]:
            owner.setdefault(n, set()).add(fm)
    for n, fms in sorted(owner.items()):
        if len(fms) > 1 and frozenset(fms) not in overlaps:
            problems.append(f"name {n!r} resolves to several identities {sorted(fms)} "
                            "(not a declared known_name_overlap)")

    # 2. per-record schema + bindings
    node_aliases = _node_aliases(ont)
    accepted: dict[str, set[str]] = {}
    seen: set[str] = set()
    for rec in led.get("records") or []:
        rid = rec.get("id")
        where = f"record {rid}"
        if rid in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(rid)
        if rec.get("collection") not in COLLECTION_STATUSES:
            problems.append(f"{where}: collection {rec.get('collection')!r} not in {COLLECTION_STATUSES}")
        sem = rec.get("semantic")
        if sem not in SEMANTIC_STATUSES:
            problems.append(f"{where}: semantic {sem!r} not in {SEMANTIC_STATUSES}")
            continue
        if rec.get("collection") == "ENTRY_NOT_SUPPLIED":
            if sem != "NOT_APPLICABLE" or rec.get("exact_name") is not None:
                problems.append(f"{where}: an unsupplied cell carries no name and no semantic status")
            continue
        if sem == "NOT_APPLICABLE":
            problems.append(f"{where}: NOT_APPLICABLE is only for unsupplied cells")
        if not rec.get("exact_name"):
            problems.append(f"{where}: submitted cell without exact_name")
        if rec.get("normalized") != normalize(rec.get("exact_name") or ""):
            problems.append(f"{where}: normalized {rec.get('normalized')!r} != normalize(exact_name)")
        bound = rec.get("bound_id")
        if sem == "UNRESOLVED":
            if bound is not None:
                problems.append(f"{where}: UNRESOLVED must not bind (bound_id {bound!r})")
            if not str(rec.get("blocker") or "").strip():
                problems.append(f"{where}: UNRESOLVED needs a blocker naming the missing information")
            for r in rec.get("related_ids") or []:
                if r not in declared:
                    problems.append(f"{where}: related id {r!r} is not declared in the ontology")
            continue
        if bound not in declared:
            problems.append(f"{where}: bound_id {bound!r} is not declared in the ontology")
            continue
        if sem == "DISTINCT_IDENTITY" and bound == rec.get("fm_id"):
            problems.append(f"{where}: DISTINCT_IDENTITY must bind to a different identity")
        if sem in ("ALIAS_OF_EXISTING", "DISTINCT_IDENTITY"):
            if rec["normalized"] not in node_aliases.get(bound, set()):
                problems.append(f"{where}: {rec['normalized']!r} missing from {bound} aliases")
            accepted.setdefault(rec["normalized"], set()).add(bound)
        if sem == "CONTEXT_BOUND":
            if not str(rec.get("alias_withheld") or "").strip() or not str(rec.get("rationale") or "").strip():
                problems.append(f"{where}: CONTEXT_BOUND needs a rationale and an alias_withheld reason")
        if sem == "CANONICAL_NAME" and rec["normalized"] not in names.get(bound, {}).get("own", set()):
            problems.append(f"{where}: CANONICAL_NAME but {rec['normalized']!r} is not {bound}'s key")

    # 3. one accepted name -> one identity; an UNRESOLVED or withheld name is never an alias
    for n, ids in accepted.items():
        if len(ids) > 1:
            problems.append(f"accepted name {n!r} bound to several identities {sorted(ids)}")
    for rec in led.get("records") or []:
        if rec.get("semantic") in ("UNRESOLVED", "CONTEXT_BOUND"):
            n = rec.get("normalized")
            hit = sorted(i for i, al in node_aliases.items() if n in al)
            if hit:
                problems.append(f"record {rec.get('id')}: {rec['semantic'].lower()} name {n!r} "
                                f"is an alias of {hit}")

    # 4. unkeyed material is preserved, never bound
    for u in led.get("unkeyed") or []:
        if u.get("semantic") != "UNRESOLVED" or u.get("bound_id") is not None:
            problems.append(f"unkeyed {u.get('id')}: must stay UNRESOLVED and unbound")
        if not str(u.get("blocker") or "").strip() or not str(u.get("text") or "").strip():
            problems.append(f"unkeyed {u.get('id')}: needs verbatim text and a blocker")
    return problems

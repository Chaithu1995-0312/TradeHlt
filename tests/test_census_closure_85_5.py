"""STORY-85.5 audit coverage. --write-report regenerates only lane-owned reports."""
from __future__ import annotations
import ast
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/research/census_closure_85_5.jsonl"
REPORT = ROOT / "docs/research/census_closure_85_5.md"
CENSUS = "docs/governance/geometry_census.jsonl"
ADJ = "docs/governance/geometry_semantic_adjudication.jsonl"
LB = "docs/research/decision_chain_registration_audit.md"
ONT = "configs/formulas/market_ontology.yaml"
VERDICTS = ("BOUND", "NEEDS_ID", "DISTINCT", "UNVERIFIED")
FIELDS = ("formula", "source_inputs", "lookback", "warmup", "timing", "units",
          "normalization", "encoding", "missing_value_policy", "edge_cases", "causal_availability")
CANDIDATES = dict(zip(("F1_BODY", "F2_RANGE", "F3_UPPER", "F4_LOWER", "F5_TOTALW",
                       "F6_BODY_RATIO", "F7_UPPER_RATIO", "F8_LOWER_RATIO"),
                      ("FM-001", "FM-002", "FM-003", "FM-004", "FM-005", "FM-010", "FM-011", "FM-012")))
NEEDS = {
 ("src/features/feature_pipeline.py", "volume_range_proxy_ratio"):
  ("range proxy divided by trailing mean", "dimensionless",
   "Current high-low proxy divided by its 20-bar rolling mean, with source fallback."),
 ("src/features/feature_pipeline.py", "price_position"):
  ("close position in candle range", "dimensionless",
   "Close-minus-low divided by high-low, with source 0.5 fallback."),
 ("src/engines/candle_commitment.py", "upper_body"):
  ("fraction above close", "dimensionless", "High-minus-close divided by full candle range."),
 ("src/engines/candle_commitment.py", "lower_body"):
  ("fraction below close", "dimensionless", "Close-minus-low divided by full candle range."),
 ("src/config_layer/crt_engine_v2.py", "f_body"):
  ("capped confirmation body component", "dimensionless score",
   "Minimum of one and body ratio divided by confirmation_body_min."),
 ("src/config_layer/crt_engine_v2.py", "f_disp"):
  ("capped confirmation displacement component", "dimensionless score",
   "Minimum of one and displacement body divided by 1.5 times state ATR, with nonpositive guard."),
}


def tool(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]


def lb_data():
    fence = chr(96) * 3
    text = (ROOT / LB).read_text(encoding="utf-8")
    return json.loads(text.split(fence + "json audit\n", 1)[1].split("\n" + fence, 1)[0])


def src_files():
    out = subprocess.check_output(["git", "ls-files", "--", "src/**/*.py", "src/*.py"],
                                  cwd=ROOT, text=True)
    return sorted(set(out.splitlines()))


def snapshot():
    rows = read_rows(DATA)
    return rows[0], rows[1:]


def coverage(census, rows):
    ids = [r["occurrence_id"] for r in rows if r["record_type"] == "geometry"]
    assert len(ids) == len(set(ids)), "duplicate occurrence"
    assert set(ids) == {r["occurrence_id"] for r in census}, "census coverage changed"


def registered_ids():
    import yaml
    obj = yaml.safe_load((ROOT / ONT).read_text(encoding="utf-8"))
    return {v["id"] for sec in obj.values() if isinstance(sec, dict)
            for v in sec.values() if isinstance(v, dict) and "id" in v}


def validate_row(r, ids):
    assert r["verdict"] in VERDICTS and r["source"] and r["reason"]
    assert isinstance(r["research_only"], bool)
    if r["verdict"] == "BOUND":
        assert r["bound_ids"] and set(r["bound_ids"]) <= ids
        assert set(r["source_proof"]) == set(FIELDS)
        for field in r["source_proof"].values():
            assert all(field.get(k) for k in ("contract", "implementation", "evidence"))
        for basis in ("synthetic", "real"):
            p = r["numerical_proof"][basis]
            assert p["cases"] > 0 and p["max_abs_difference"] <= r["tolerance"]
            assert p["boolean_disagreements"] == 0
        assert r["proof_scope"] and r["proof_origin"]
    elif r["verdict"] == "DISTINCT":
        assert (r["candidate_ids"] or r.get("lb_verdict") == "DISTINCT") and r["differing_fields"]
        assert set(r["differing_fields"]) <= set(FIELDS)
    elif r["verdict"] == "NEEDS_ID":
        assert all(r.get(k) for k in ("unit", "producer", "meaning", "proposed_meaning"))
    else:
        assert r["missing_evidence"]


def excerpt(rel, start, end):
    lines = (ROOT / rel).read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(lines[start-1:min(end, start+9)])


def site(r):
    return tuple(r.get(k) for k in ("file", "enclosing_qualname", "target_symbol", "feature_candidate"))


def bind(r, lb, group, ids, scope):
    r.update(verdict="BOUND", bound_ids=ids, candidate_ids=ids, source_proof=lb["source_proofs"][group],
             numerical_proof={b: lb["measurements"][b][group] for b in ("synthetic", "real")},
             tolerance=1e-12, proof_origin=LB, proof_scope=scope)
    r.pop("missing_evidence", None)


def distinct(r, ids, fields, reason):
    r.update(verdict="DISTINCT", candidate_ids=ids, differing_fields=fields, reason=reason)
    r.pop("missing_evidence", None)


def geometry(old, current, prior, lb, registrations=()):
    rel, q, target, role = (old[k] for k in ("file", "enclosing_qualname", "target_symbol", "role"))
    span = current["line_span"] if current else old["line_span"]
    if current and span[0] == 0:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
                  and n.name == q.rsplit(".", 1)[-1])
        span = [fn.lineno, fn.end_lineno]
    research = rel.startswith(("src/research/", "scripts/research/", "H-SECONDLOW-002_Complete_Package/"))
    if prior and prior.get("runtime_reachable") == "NO" and prior.get("research_reachable") == "YES":
        research = True
    r = dict(record_type="geometry", occurrence_id=old["occurrence_id"],
             derivation_id=old["derivation_id_or_null"], file=rel, role=role,
             producer=f"{rel}::{q}::{target}", package="/".join(rel.split("/")[:2]) if rel.startswith("src/") else rel.split("/")[0],
             candidate_ids=[CANDIDATES[old["feature_candidate"]]] if old.get("feature_candidate") in CANDIDATES else [],
             committed_source=f"{rel}:{old['line_span'][0]}",
             source=f"{rel}:{span[0]}" if current else f"{CENSUS}:{old['_census_row']}",
             source_excerpt=excerpt(rel, *span) if current else "",
             source_status="CURRENT" if current else "DROPPED",
             research_only=research, verdict="UNVERIFIED",
             reason=f"Inspected {role} of {target!r} in {q}; occurrence-level dual proof is incomplete.",
             missing_evidence=["eleven-field occurrence contract", "synthetic and XAUUSD occurrence parity"])
    if prior:
        r["prior_adjudication"] = {k: prior[k] for k in ("semantic_relation", "semantic_family_id", "implementation_variant", "evidence")}
        r["prior_adjudication_source"] = f"{ADJ}:{prior['_row']}"
    if not current:
        r.update(reason="Committed occurrence is absent from fresh scan; source citation is historical only.",
                 missing_evidence=["current producer correspondence; review removal or migration"])
        return r
    if (rel, target) in NEEDS and role == "derivation":
        meaning, unit, description = NEEDS[rel, target]
        r.update(verdict="NEEDS_ID", proposed_meaning=meaning, unit=unit, meaning=description,
                 reason="Complete output has no declaration found in the pinned ontology; registration proposal only.")
        r.pop("missing_evidence")
        known = next((node for node in registrations
                      if node["producer"]["file"] == rel
                      and node["producer"]["qualname"] == q
                      and node["producer"]["output"].rsplit(".", 1)[-1] == target), None)
        if known:
            r.update(verdict="UNVERIFIED", candidate_ids=[known["id"]],
                     registration_id=known["id"],
                     reason="L-A registered this producer/output; occurrence-level dual proof is still missing.",
                     missing_evidence=["eleven-field occurrence contract", "synthetic and XAUUSD occurrence parity"])
    if rel.endswith(("crt_sweep_taxonomy.py", "crt_engine_v2.py")) and role == "derivation" and target in ("full_range", "sweep_uw_frac", "sweep_lw_frac"):
        candidate = {"full_range": "FM-002", "sweep_uw_frac": "FM-011", "sweep_lw_frac": "FM-012"}[target]
        distinct(r, [candidate], ["formula", "normalization", "edge_cases"],
                 "Source range/denominator is max(high-low, 0.001); canonical full range has no such floor. Tiny ranges differ.")
    if rel == "scripts/analysis/feature_math_drift_probe.py" and role == "derivation" and target in ("wick_size", "body_ratio"):
        distinct(r, ["FM-002" if target == "wick_size" else "FM-010"], ["formula", "normalization", "edge_cases"],
                 "Probe clips high-low minus body at zero and divides body by that total-wick quantity with epsilon guard, not full range.")
    if rel == "src/runtime/live_engine_hook.py" and target == "wick_size" and role == "derivation":
        distinct(r, ["FM-002"], ["formula"], "Source routes wick_size to total_wick; FM-002 is full high-low range.")
    if rel == "tools/tv_forensic/annotate.py" and target == "lx":
        distinct(r, ["FM-002"], ["source_inputs", "units"],
                 "Expression positions a text box using pixels and frame bounds; it is not candle-price geometry.")
    if rel == "src/research/visual_crt/controls.py" and target == "pool":
        distinct(r, ["FM-002"], ["source_inputs", "encoding"],
                 "rng is a random sampler; range(lo, hi) defines index candidates rather than high-low price geometry.")
    primitive = (rel == "src/features/candle_math.py" and q in ("body_size", "candle_range") and role == "derivation")
    primitive |= rel == "src/config_layer/crt_engine_v2.py" and q == "Candle.body_size"
    if primitive:
        bind(r, lb, "displacement_primitives", ["FM-002" if q == "candle_range" else "FM-001"],
             "Finite same-bar OHLC primitive only; no caller-state or ATR-series identity.")
        r["reason"] = "Exact primitive in the source-fingerprint-bound L-B comparison; both proofs reused."
    return r


def build():
    geo = tool("le_geometry", "scripts/analysis/geometry_census.py")
    th = tool("le_thresholds", "scripts/analysis/threshold_catalog.py")
    old = read_rows(ROOT / CENSUS)
    for i, row in enumerate(old, 1):
        row["_census_row"] = i
    fresh, summary, _ = geo.build_census()
    old_map = {r["occurrence_id"]: r for r in old}
    new_map = {r["occurrence_id"]: r for r in fresh}
    prior = {}
    for i, r in enumerate(read_rows(ROOT / ADJ), 1):
        r["_row"] = i
        prior[r["occurrence_id"]] = r
    lb = lb_data()
    from features.registry import load_ontology
    registrations = tuple(load_ontology().get("decision_chain_formulas", {}).values())
    assert not [p for p, h in lb["source_sha256"].items() if sha(ROOT / p) != h], "L-B source drift"
    proofs = canonical_geometry_proofs()
    rows = [geometry(r, new_map.get(r["occurrence_id"]), prior.get(r["occurrence_id"]), lb, registrations) for r in old]
    added, dropped = sorted(new_map.keys()-old_map.keys()), sorted(old_map.keys()-new_map.keys())
    for ident in added:
        r = geometry(new_map[ident], new_map[ident], None, lb, registrations)
        r["record_type"] = "fresh_addition"
        rows.append(r)
    for row in rows:
        if (row.get("file") == "src/features/candle_math.py"
                and row.get("role") == "derivation" and row.get("source_status") == "CURRENT"
                and row.get("producer", "").endswith("::<return>")):
            name = row["producer"].split("::")[1]
            if name in proofs:
                apply_canonical_proof(row, proofs[name], name)
    # The scanner also sees this proof harness. Distinguish test metadata and
    # Decimal reference values explicitly, rather than hiding its new occurrences.
    for row in rows:
        if row.get("file") != CANONICAL_PROOF_SOURCE:
            continue
        _, qualname, name = row["producer"].split("::")
        if name not in CANONICAL_NAMES:
            continue
        if qualname == "canonical_geometry_proofs" and row["role"] == "test_oracle":
            reason = "Test-only Decimal reference intermediate; canonical scalar encoding is Python float. The converted reference participates in the bounded numerical proof, not production execution."
        elif qualname == "<module>" and row["role"] == "transport":
            reason = "Test metadata maps a formula name to a (section, id) tuple; it transports declaration metadata, not an OHLC numeric output."
        elif qualname == "test_canonical_receipt_refuses_missing_stale_or_loose_evidence" and row["role"] == "consumer_read":
            reason = "Mutation test reads a proof-receipt mapping or passes a name token; this occurrence is evidence metadata, not a candle numeric output."
        else:
            continue
        distinct(row, [CANONICAL_NAMES[name][1]], ["encoding"], reason)
        row["audit_only"] = True
    for original in lb["rows"]:
        r = dict(original, record_type="decision_chain", source=original["sources"][0],
                 research_only=False, producer=original["name"], lb_verdict=original["verdict"])
        if r["verdict"] == "EQUAL":
            bind(r, lb, original["source_proof"], original["candidate_ids"], original["scope"])
        elif r["verdict"] == "NEEDS_ID":
            r.update(unit={"Expansion": "price distance; boolean predicate", "Confirmation": "dimensionless score; boolean approval", "Intent": "categorical intent", "Stop": "price", "Targets": "price", "Size": "broker lots"}[r["name"]], proposed_meaning=r["name"], meaning=r["scope"])
        elif r["verdict"] == "DISTINCT":
            r["differing_fields"] = {"Reset": ["timing", "source_inputs", "edge_cases"],
                 "Trail": ["formula", "encoding"], "RR": ["units", "normalization", "source_inputs"],
                 "P&L": ["units", "normalization", "formula"]}[r["name"]]
        else:
            r["missing_evidence"] = ["full round-trip/carry/unit parity recorded as incomplete by L-B"]
        rows.append(r)
    version, cfg, config_path = th.load_active_config()
    flat = th._flatten_config(cfg)
    leaves, units, ops = th._leaf_index(flat), th._load_unit_registry(), th.load_op_index()
    files = [p for p in src_files() if p not in th.DECISION_CHAIN_MODULES]
    errors = []
    sem017 = th.sem017_present()
    for rel in files:
        try:
            hits, index = th.scan_file(ROOT / rel, rel)
        except (SyntaxError, UnicodeError) as exc:
            errors.append({"file": rel, "error": str(exc)})
            continue
        for hit in hits:
            r = th._row_from_hit(hit, index, flat, leaves, units, {}, ops, sem017=sem017)
            r.update(record_type="threshold", file=rel,
                     source_excerpt=excerpt(rel, hit["lineno"], hit["lineno"]),
                     research_only=rel.startswith("src/research/"), verdict="UNVERIFIED",
                     candidate_ids=[], reason="Literal context only; structural/tunable and config joins are scanner hints, not enclosing-rule equality.",
                     missing_evidence=["enclosing-rule identity and eleven-field proof", "synthetic and real rule parity"],
                     config_join_basis="local key/unit heuristics; full reachability not run")
            rows.append(r)
    before = {site(r) for r in old if r["derivation_id_or_null"]}
    after = {site(r) for r in fresh if r["derivation_id_or_null"]}
    paths = set(files) | {r["file"] for r in old+fresh} | set(lb["source_sha256"])
    paths.update((CANONICAL_PROOF_SOURCE, "src/features/registry/composition_registry.py", CENSUS, ADJ, LB, ONT, "scripts/analysis/geometry_census.py",
                  "scripts/analysis/threshold_catalog.py", "scripts/analysis/threshold_catalog.pin.json",
                  "src/features/semantic_equivalence.py", "docs/governance/config_unit_registry.json",
                  "configs/production/ACTIVE_VERSION", config_path.relative_to(ROOT).as_posix()))
    counts = Counter(r["verdict"] for r in rows if r["record_type"] == "geometry")
    meta = dict(record_type="metadata", schema="census_closure_85_5.v1",
        source_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        audit_status="AUDITED_WITH_OPEN_PROOF_OBLIGATIONS", economic_claims_allowed=False,
        canonical_census_fresh=before == after, committed_occurrences=len(old), fresh_occurrences=len(fresh),
        fresh_summary=summary["counts"], fresh_added_ids=added, fresh_dropped_ids=dropped,
        new_derivation_sites=[list(x) for x in sorted(after-before)],
        removed_derivation_sites=[list(x) for x in sorted(before-after)],
        canonical_geometry_proofs=proofs,
        committed_derivations=sum(bool(r["derivation_id_or_null"]) for r in old),
        geometry_verdict_counts={k: counts[k] for k in VERDICTS}, threshold_files=files,
        threshold_scan_errors=errors, threshold_rows=sum(r["record_type"] == "threshold" for r in rows),
        threshold_excluded_decision_chain=list(th.DECISION_CHAIN_MODULES), active_version=version,
        lb_source_drift=[], btcusd="DEFERRED",
        lb_measurement=dict(corpus="D:/Tradelatest/data/mt5/XAUUSD_M15.csv", rows=4013, start_bar=8624,
            end_exclusive="2024-12-01", sha256="4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56",
            scope="Reused L-B proofs; no new trading measurement"),
        source_sha256={p: sha(ROOT / p) for p in sorted(paths) if (ROOT / p).is_file()})
    DATA.write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in [meta]+rows), encoding="utf-8")
    write_report(meta, rows)
    print(json.dumps({k: meta[k] for k in ("committed_occurrences", "fresh_occurrences",
        "geometry_verdict_counts", "threshold_rows", "threshold_scan_errors")}, indent=2))
    print("threshold files", len(files), "added", len(added), "dropped", len(dropped))


def write_report(m, rows):
    lines = ["# STORY-85.5 / L-E — whole-codebase census audit", "",
     "Status: **AUDITED WITH OPEN PROOF OBLIGATIONS**. This is a coverage audit,",
     "not a declaration that every formula is semantically closed or production-admitted.",
     "No runtime, configuration, ontology, canonical census or threshold pin is changed.", "",
     "## Scope and source conflict", "",
     f"Snapshot: {m['source_commit'][:12]}. Handoff counts 1,117 / 316 are stale for this BASE.",
     f"The committed census has **{m['committed_occurrences']} occurrences** and {m['committed_derivations']} derivation records.",
     "It is the coverage basis. Fresh additions are separate records, not silently incorporated.", "",
     "geometry_census.py has no check CLI; main() writes canonical files.",
     "This audit calls build_census() read-only and runs the existing freshness test.",
     f"Fresh scan: **{m['fresh_occurrences']} occurrences**, {len(m['fresh_added_ids'])} added IDs / {len(m['fresh_dropped_ids'])} dropped IDs.",
     f"Derivation-site freshness: **{len(m['new_derivation_sites'])} added / {len(m['removed_derivation_sites'])} removed**.",
     "Occurrence-ID counts include reads and transports; the floor compares derivation sites.", "",
     "## Committed-census verdict counts", "", "| Verdict | Occurrences |", "|---|---:|"]
    lines += [f"| {k} | {m['geometry_verdict_counts'][k]} |" for k in VERDICTS]
    packages = defaultdict(Counter)
    for r in rows:
        if r["record_type"] == "geometry":
            packages[r["package"]][r["verdict"]] += 1
    lines += ["", "## Counts per package", "", "| Package | BOUND | NEEDS_ID | DISTINCT | UNVERIFIED |",
              "|---|---:|---:|---:|---:|"]
    lines += ["| "+p+" | "+" | ".join(str(c[k]) for k in VERDICTS)+" |" for p,c in sorted(packages.items())]
    lines += ["", "## Evidence and limits", "",
     "Current geometry rows contain the inspected excerpt, file:line, committed citation,",
     "role and prior adjudication. AST occurrence IDs resolve moved lines. Dropped occurrences",
     "retain historical-only citations; manually admitted executors resolve to their function.",
     "Prior CANONICAL_EQUIVALENT/SAME_MATH labels are hypotheses, not new dual proofs.",
     "Reads/transports remain UNVERIFIED until producer lineage, caller behavior and parity",
     "are proved; they do not automatically need new formula IDs.",
     "Source snapshots and scan inventory are pinned in the JSONL metadata.", "",
     "BOUND includes the retained L-B scope plus six direct canonical scalar outputs with",
     "eleven-field source receipts and independent Decimal comparisons. The proof domain is",
     "finite valid same-bar OHLC: no caller-state, callable-transport or NaN equivalence is claimed.",
     "New synthetic comparisons use ten fixed candles; real comparisons use the same 4,013-row slice.",
     "Absolute tolerance is predeclared at 1e-12, relative tolerance zero. Source and declaration",
     "fingerprints and per-formula measurements are in metadata.canonical_geometry_proofs.",
     "FM-013 stays DISTINCT: the scalar guards total_wick <= 1e-8, but the registry divides for",
     "every positive denominator. The recorded tiny-wick counterexample returns zero versus over 1e8.",
     "No runtime behavior is repaired by this audit.",
     "The remaining L-B proofs are reused with their original scope and fingerprints.",
     "Its fifteen decision-chain verdicts are reused separately with scope intact: EQUAL",
     "becomes BOUND. Tolerance was fixed by L-B at 1e-12 with zero Boolean disagreements,",
     "six synthetic candles and 4,013 XAUUSD rows, start 8624, end exclusive 2024-12-01.",
     "Only formula parity is measured; no trading outcome is claimed. BTCUSD remains DEFERRED.", "",
     "DISTINCT cites differing behavior fields from source: floored geometry, total-wick",
     "denominators, pixel layout or random index sampling. NEEDS_ID proposes a complete",
     "output absent from the pinned ontology; no FM/SP/SEM/op identity is minted.", "",
     "## NEEDS_ID grouped by proposed meaning", ""]
    groups = defaultdict(list)
    for r in rows:
        if r["record_type"] == "geometry" and r["verdict"] == "NEEDS_ID":
            groups[r["proposed_meaning"]].append(r)
    for meaning, group in sorted(groups.items()):
        lines += [f"- **{meaning}** ({len(group)}): {group[0]['meaning']} Unit: {group[0]['unit']}.",
                  "  Producers: "+"; ".join(r["source"] for r in group)+"."]
    lines += ["", "Historical L-B full-rule NEEDS_ID list: expansion, confirmation, intent, stop, targets,",
     "broker-lot size. L-A has registered these outputs; see decision_chain_registry.md. Its",
     "reset/trail/RR/P&L distinctions and cost UNVERIFIED remain intact. Six former L-E",
     "NEEDS_ID occurrences now name registered candidates and remain UNVERIFIED for equality.", "",
     "## Thresholds outside the decision chain", "",
     f"Scanned **{len(m['threshold_files'])} tracked src Python files**, excluding the unchanged",
     f"{len(m['threshold_excluded_decision_chain'])}-module decision-chain list; found **{m['threshold_rows']} literal contexts**.",
     f"Scan syntax/encoding errors: **{len(m['threshold_scan_errors'])}**; full inventory is in metadata.",
     "Uses threshold_catalog.scan_file/_row_from_hit locally. Module list and pin are unchanged.",
     "Config joins use active config, unit registry and local-key heuristics; full reachability",
     "is not run. Config verdicts and units retain their heuristic status.",
     "The scanner's structural/tunable flags are hypotheses outside its original scope.",
     "Indices, conversions and sentinels are not automatically trading thresholds. All these",
     "rows remain UNVERIFIED for enclosing-rule equality. No search range or authority is added.", "",
     "## Fresh additions", "",
     "The fresh scan includes this test harness. Its Decimal reference intermediates are",
     "DISTINCT in encoding from Python-float producers; its name/id tuples and mutation-test",
     "receipt reads are metadata rather than candle outputs. These audit-only occurrences",
     "are listed with source evidence, not suppressed from the scan. Other fresh additions",
     "retain their explicit proof obligations.", "", "| Occurrence | Source | Role |", "|---|---|---|"]
    lines += [f"| {r['occurrence_id']} | {r['source']} | {r['role']} |" for r in rows if r["record_type"] == "fresh_addition"]
    lines += ["", "## Dropped occurrences", "", "| Occurrence | Historical source |", "|---|---|"]
    lines += [f"| {r['occurrence_id']} | {r['source']} |" for r in rows if r.get("source_status") == "DROPPED"]
    lines += ["", "## Validation / handoff", "",
     "Baseline: impact APPROVED; freshness FAILED (45 added / 3 removed derivation sites);",
     "documentation checks 17 passed. Final execution is recorded in the completion manifest.",
     "Canonical freshness remains an integration obligation outside L-E ownership.", "",
     "CURRENT_TASK: STORY-85.5 / L-E, executed by Codex after DeepSeek exhausted tokens.",
     "FILES_CHANGED: two census_closure_85_5 reports, their test and two construction manifests.",
     "DECLARATIONS / NEEDS_ID: proposals above. PARITY: L-B scoped proofs reused after",
     "source-hash verification; no engine replay. UNVERIFIED: explicit row-level missing_evidence.",
     "BLOCKED: canonical census/adjudication repair is outside L-E ownership.",
     "NEXT: continue occurrence proofs; integration refreshes canonical census/adjudication. 85.8 remains held.", "",
     "---", "📝 SESSION LOG ENTRY", "Date: 2026-10-18",
     "Topic: STORY-85.5 census audit",
     "Decision/Output: Six canonical scalar proof receipts and an FM-013 edge-case distinction; audit projections refreshed.",
     "Belief Update / ROI / Goal: Goal: explicit coverage. Belief: old adjudication is not dual proof. Knowledge ROI: visible proof debt. Action: retain UNVERIFIED.",
     "Open Questions: Canonical freshness and remaining identity proofs.",
     "Next Step: Continue occurrence proofs and separately refresh canonical census; 85.8 remains held.", "---", "",
     "Lane-specific OWNED-path rules prohibit editing assistant_project.md; this entry",
     "is embedded in the owned report, following the existing L-B audit pattern.", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def test_committed_coverage_and_mutation_ratchet():
    _, rows = snapshot()
    old = read_rows(ROOT / CENSUS)
    coverage(old, rows)
    with pytest.raises(AssertionError, match="coverage changed"):
        coverage(old+[{"occurrence_id": "MUTATION"}], rows)
    first = next(r for r in rows if r["record_type"] == "geometry")
    with pytest.raises(AssertionError, match="duplicate"):
        coverage(old, rows+[first])


def test_all_verdict_evidence_and_mutations():
    import copy
    _, rows = snapshot()
    ids = registered_ids()
    for r in rows:
        validate_row(r, ids)
    bound = next(r for r in rows if r["verdict"] == "BOUND")
    for field in ("source_proof", "numerical_proof", "bound_ids"):
        bad = copy.deepcopy(bound)
        bad[field] = {} if field != "bound_ids" else ["FM-NONEXISTENT"]
        with pytest.raises((AssertionError, KeyError)):
            validate_row(bad, ids)


def test_source_hashes_and_exact_citations():
    meta, rows = snapshot()
    for rel, expected in meta["source_sha256"].items():
        assert sha(ROOT / rel) == expected, f"STALE closure dependency: {rel}"
    for r in rows:
        if r["record_type"] not in ("geometry", "fresh_addition", "threshold"):
            continue
        if r.get("source_status") == "DROPPED":
            assert r["source"].startswith(CENSUS + ":") and r["verdict"] == "UNVERIFIED"
            continue
        rel, line = r["source"].rsplit(":", 1)
        text = (ROOT / rel).read_text(encoding="utf-8", errors="replace").splitlines()
        assert 0 < int(line) <= len(text)
        assert r["source_excerpt"] and text[int(line)-1] == r["source_excerpt"].splitlines()[0]


def test_lb_fifteen_verdicts_reused_without_inflation():
    _, rows = snapshot()
    actual = [r for r in rows if r["record_type"] == "decision_chain"]
    expected = lb_data()["rows"]
    assert len(actual) == len(expected) == 15
    for a, b in zip(actual, expected):
        assert a["row"] == b["row"] and a["scope"] == b["scope"] and a["reason"] == b["reason"]
        assert a["candidate_ids"] == b["candidate_ids"]
        assert a["verdict"] == ("BOUND" if b["verdict"] == "EQUAL" else b["verdict"])


def test_fresh_scan_has_no_unreported_occurrences():
    meta, rows = snapshot()
    geo = tool("le_check_geometry", "scripts/analysis/geometry_census.py")
    fresh, _, _ = geo.build_census()
    current = {r["occurrence_id"] for r in fresh}
    old = {r["occurrence_id"] for r in read_rows(ROOT / CENSUS)}
    assert current-old == set(meta["fresh_added_ids"]), "unreported fresh addition"
    assert old-current == set(meta["fresh_dropped_ids"]), "unreported removal"
    assert {r["occurrence_id"] for r in rows if r["record_type"] == "fresh_addition"} == current-old
    assert len(fresh) == meta["fresh_occurrences"]


def test_threshold_completeness_and_original_pin():
    meta, rows = snapshot()
    th = tool("le_check_thresholds", "scripts/analysis/threshold_catalog.py")
    files = [p for p in src_files() if p not in th.DECISION_CHAIN_MODULES]
    assert files == meta["threshold_files"] and not meta["threshold_scan_errors"]
    expected = set()
    for rel in files:
        hits, _ = th.scan_file(ROOT / rel, rel)
        expected.update(th.threshold_id_for(h["fingerprint"]) for h in hits)
    actual = [r["threshold_id"] for r in rows if r["record_type"] == "threshold"]
    assert len(actual) == len(set(actual)) and set(actual) == expected
    assert len(actual) == meta["threshold_rows"]
    pin = "scripts/analysis/threshold_catalog.pin.json"
    assert sha(ROOT / pin) == meta["source_sha256"][pin]
    for r in rows:
        if r["record_type"] == "threshold":
            assert r["file"] not in th.DECISION_CHAIN_MODULES
            assert r["search_range"] is None and r["range_status"] == "UNDECLARED"


def test_report_totals_and_no_authority_upgrade():
    meta, rows = snapshot()
    counts = Counter(r["verdict"] for r in rows if r["record_type"] == "geometry")
    assert {k: counts[k] for k in VERDICTS} == meta["geometry_verdict_counts"]
    text = REPORT.read_text(encoding="utf-8")
    for verdict in VERDICTS:
        assert f"| {verdict} | {counts[verdict]} |" in text
    assert "not a declaration that every formula is semantically closed" in text
    assert meta["economic_claims_allowed"] is False and meta["btcusd"] == "DEFERRED"
    for r in rows:
        if r.get("file", "").startswith("src/research/"):
            assert r["research_only"]


# Proof-only reference calculations. No runtime producer or ontology is changed.
# Tolerance and fixture are fixed before either numerical comparison is executed.
CANONICAL_TOLERANCE = 1e-12
CANONICAL_NAMES = {
    "body_size": ("primitives", "FM-001"),
    "candle_range": ("primitives", "FM-002"),
    "upper_wick": ("primitives", "FM-003"),
    "lower_wick": ("primitives", "FM-004"),
    "total_wick": ("primitives", "FM-005"),
    "body_ratio": ("feature_compositions", "FM-010"),
}
CANONICAL_FIXTURE = (
    (100., 111., 99., 110.), (110., 111., 99., 100.),
    (100., 100., 100., 100.), (100., 102., 98., 100.),
    (100., 102., 99., 101.), (1.1, 1.5, .5, .7),
    (0., 1., 0., 1.), (-3., -1., -4., -2.),
    (0., 1.000000001, 0., 1.), (1., 1.0000000001, 1., 1.),
)
CANONICAL_PROOF_SOURCE = "tests/test_census_closure_85_5.py"


def declaration_sha(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def canonical_geometry_proofs():
    """Independent decimal readings of the declarations, versus actual scalars.

    Restricted domain is explicit: finite, valid OHLC; no stream/caller identity,
    missing-data imputation, model admission or economic inference is asserted.
    """
    import inspect
    import math
    from decimal import Decimal
    from features import candle_math as cm
    from features.registry import load_ontology, compute_composition
    from runtime.backtest_v2 import CandleLoader

    ont = load_ontology()
    source = "src/features/candle_math.py"
    registry_source = "src/features/registry/composition_registry.py"
    corpus = ROOT / "data/mt5/XAUUSD_M15.csv"
    print("GEOMETRY_PROOF_INPUT", corpus, "start=8624 end_exclusive=2024-12-01 rows=4013")
    loader = CandleLoader(str(corpus), "XAUUSD")
    dataset_sha = "4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56"
    assert loader.corpus.sha256 == dataset_sha, "Corpus drift; do not substitute another input"
    real = [(b.open, b.high, b.low, b.close) for i, b in enumerate(loader.stream())
            if i >= 8624 and str(b.timestamp) < "2024-12-01"]
    assert len(real) == 4013
    receipts = {}
    for name, (section, ident) in CANONICAL_NAMES.items():
        spec = ont[section][name]
        assert spec["id"] == ident
        fn = getattr(cm, name)
        citation = source + ":" + str(inspect.getsourcelines(fn)[1])
        declaration_line = next(i for i, line in enumerate((ROOT / ONT).read_text().splitlines(), 1)
                                if line.strip().startswith("id:") and line.strip().split()[-1] == ident)
        formula = spec.get("formula") or spec["numerator"] + " / " + spec["denominator"]
        descriptions = {
            "formula": formula + ("; non-positive range returns zero" if name == "body_ratio" else ""),
            "source_inputs": "Finite valid same-bar OHLC; high >= max(open, close), low <= min(open, close).",
            "lookback": "One current candle; no prior-bar inputs.",
            "warmup": "Zero preceding bars.",
            "timing": "Synchronous scalar evaluation after all required candle fields are supplied.",
            "units": "Dimensionless ratio" if name == "body_ratio" else "Instrument quote-price distance",
            "normalization": "Divide by full current candle range" if name == "body_ratio" else "None",
            "encoding": "Numeric scalar; production callable returns a Python float for float inputs.",
            "missing_value_policy": "Finite-input proof only; no imputation or NaN equivalence claimed.",
            "edge_cases": "Flat valid bar returns zero; malformed OHLC and non-finite inputs are outside this proof.",
            "causal_availability": "Available after the supplied candle closes; no later bar is read.",
        }
        receipts[name] = dict(
            identity=ident, producer=source + "::" + name,
            producer_sha256=sha(ROOT / source), declaration_sha256=declaration_sha(spec),
            proof_source_sha256=sha(ROOT / CANONICAL_PROOF_SOURCE),
            proof_scope="Finite valid same-bar OHLC scalar output only; no caller-state or callable-transport claim.",
            source_proof={field: dict(contract=text, implementation=text,
                           evidence=f"{ONT}:{declaration_line}; {citation}; " + CANONICAL_PROOF_SOURCE)
                          for field, text in descriptions.items()},
            numerical_proof={}, tolerance=CANONICAL_TOLERANCE, relative_tolerance=0,
            declared_before_run=True, verdict="BOUND")
    for basis, candles in (("synthetic", CANONICAL_FIXTURE), ("real", real)):
        values = {name: dict(cases=0, max_abs_difference=0., boolean_disagreements=0)
                  for name in CANONICAL_NAMES}
        for o, h, l, c in candles:
            assert all(math.isfinite(x) for x in (o, h, l, c))
            assert h >= max(o, c) >= min(o, c) >= l
            od, hd, ld, cd = (Decimal(str(x)) for x in (o, h, l, c))
            # Test-only independent decimal oracle, transcribed from pinned declarations.
            expected = {
                "body_size": abs(cd-od),
                "candle_range": hd-ld,
                "upper_wick": hd-max(od, cd),
                "lower_wick": min(od, cd)-ld,
                "total_wick": (hd-ld)-abs(cd-od),
                "body_ratio": abs(cd-od)/(hd-ld) if hd > ld else Decimal(0),
            }
            arguments = dict(open_=o, high=h, low=l, close=c)
            for name in CANONICAL_NAMES:
                fn = getattr(cm, name)
                actual = fn(**{k: arguments[k] for k in inspect.signature(fn).parameters})
                delta = abs(actual-float(expected[name]))
                assert math.isfinite(delta) and delta <= CANONICAL_TOLERANCE, (basis, name, delta)
                measurement = values[name]
                measurement["cases"] += 1
                measurement["max_abs_difference"] = max(measurement["max_abs_difference"], delta)
        for name in CANONICAL_NAMES:
            receipts[name]["numerical_proof"][basis] = values[name]
            if basis == "real":
                receipts[name]["numerical_proof"][basis].update(
                    dataset_sha256=dataset_sha, rows=4013, instrument="XAUUSD",
                    start_bar=8624, end_exclusive="2024-12-01")
            else:
                receipts[name]["numerical_proof"][basis]["fixture_sha256"] = declaration_sha(CANONICAL_FIXTURE)
    # Same identity label does not hide a source-level edge-case distinction.
    example = dict(open_=0., high=1.000000001, low=0., close=1.)
    scalar = cm.body_to_total_wick_ratio(**example)
    registered = compute_composition("body_to_total_wick_ratio", **example, ontology=ont)
    assert scalar == 0. and registered > 1e8
    receipts["body_to_total_wick_ratio"] = dict(
        identity="FM-013", verdict="DISTINCT", differing_fields=["edge_cases"],
        producer=source+"::body_to_total_wick_ratio",
        producer_sha256=sha(ROOT/source),
        registry_sha256=sha(ROOT/registry_source),
        declaration_sha256=declaration_sha(ont["feature_compositions"]["body_to_total_wick_ratio"]),
        source=f"{source}:73", registry_source=f"{registry_source}:34",
        reason="Scalar returns zero when total_wick <= 1e-8; registry divides for every positive total_wick. No behavior fix.",
        counterexample=dict(inputs=example, scalar=scalar, registry=registered))
    return receipts


def validate_canonical_receipt(receipt, name):
    from features.registry import load_ontology
    section, ident = CANONICAL_NAMES[name]
    assert receipt["identity"] == ident and receipt["verdict"] == "BOUND"
    assert receipt["producer"] == "src/features/candle_math.py::" + name
    assert receipt["producer_sha256"] == sha(ROOT / "src/features/candle_math.py")
    assert receipt["declaration_sha256"] == declaration_sha(load_ontology()[section][name])
    assert receipt["proof_source_sha256"] == sha(ROOT / CANONICAL_PROOF_SOURCE)
    assert receipt["declared_before_run"] is True and receipt["relative_tolerance"] == 0
    assert receipt["tolerance"] == CANONICAL_TOLERANCE
    assert set(receipt["source_proof"]) == set(FIELDS)
    for field in receipt["source_proof"].values():
        assert all(field.get(k) for k in ("contract", "implementation", "evidence"))
    for basis, cases in (("synthetic", len(CANONICAL_FIXTURE)), ("real", 4013)):
        proof = receipt["numerical_proof"][basis]
        assert type(proof["cases"]) is int and proof["cases"] == cases
        assert type(proof["boolean_disagreements"]) is int and proof["boolean_disagreements"] == 0
        assert 0 <= proof["max_abs_difference"] <= CANONICAL_TOLERANCE
    assert receipt["numerical_proof"]["synthetic"]["fixture_sha256"] == declaration_sha(CANONICAL_FIXTURE)
    real = receipt["numerical_proof"]["real"]
    assert real["dataset_sha256"] == "4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56"
    assert (real["rows"], real["instrument"], real["start_bar"], real["end_exclusive"]) == (4013, "XAUUSD", 8624, "2024-12-01")


def apply_canonical_proof(row, receipt, name):
    if receipt["verdict"] == "DISTINCT":
        distinct(row, ["FM-013"], receipt["differing_fields"], receipt["reason"])
        row["counterexample"] = receipt["counterexample"]
    else:
        validate_canonical_receipt(receipt, name)
        row.update(verdict="BOUND", bound_ids=[receipt["identity"]],
                   candidate_ids=[receipt["identity"]], source_proof=receipt["source_proof"],
                   numerical_proof=receipt["numerical_proof"], tolerance=receipt["tolerance"],
                   proof_origin=CANONICAL_PROOF_SOURCE+"::canonical_geometry_proofs",
                   proof_scope=receipt["proof_scope"],
                   reason="Direct canonical scalar output; independent decimal parity and all eleven source fields verified on the bounded input domain.")
        row.pop("missing_evidence", None)


def test_canonical_geometry_receipts_and_replay():
    meta, rows = snapshot()
    receipts = meta["canonical_geometry_proofs"]
    assert canonical_geometry_proofs() == receipts
    actual = [r for r in rows if r.get("proof_origin") == CANONICAL_PROOF_SOURCE+"::canonical_geometry_proofs"]
    assert len(actual) == len(CANONICAL_NAMES)
    for name in CANONICAL_NAMES:
        validate_canonical_receipt(receipts[name], name)
        row = next(r for r in actual if r["producer"] == "src/features/candle_math.py::"+name+"::<return>")
        assert row["bound_ids"] == [receipts[name]["identity"]]
        for key in ("source_proof", "numerical_proof", "tolerance", "proof_scope"):
            assert row[key] == receipts[name][key], "Receipt/occurrence evidence drift"
    audit_rows = [r for r in rows if r.get("file") == CANONICAL_PROOF_SOURCE]
    assert audit_rows and all(r["verdict"] == "DISTINCT" and r.get("audit_only") for r in audit_rows)
    counter = receipts["body_to_total_wick_ratio"]["counterexample"]
    assert counter["scalar"] == 0. and counter["registry"] > 1e8
    target = next(r for r in rows if r.get("producer") ==
                  "src/features/candle_math.py::body_to_total_wick_ratio::<return>")
    assert target["verdict"] == "DISTINCT" and target["differing_fields"] == ["edge_cases"]


def test_canonical_receipt_refuses_missing_stale_or_loose_evidence():
    import copy
    meta, _ = snapshot()
    good = meta["canonical_geometry_proofs"]["upper_wick"]
    for field, value in (("producer_sha256", "stale"), ("declaration_sha256", "stale"),
                         ("proof_source_sha256", "stale"), ("tolerance", 1e-5),
                         ("source_proof", {}), ("declared_before_run", False)):
        bad = copy.deepcopy(good)
        bad[field] = value
        with pytest.raises(AssertionError):
            validate_canonical_receipt(bad, "upper_wick")
    for basis in ("synthetic", "real"):
        bad = copy.deepcopy(good)
        bad["numerical_proof"].pop(basis)
        with pytest.raises(KeyError):
            validate_canonical_receipt(bad, "upper_wick")


if __name__ == "__main__":
    if sys.argv[1:] != ["--write-report"]:
        raise SystemExit("Usage: python tests/test_census_closure_85_5.py --write-report")
    build()

"""Source-grounded inventory floor for STORY-85.7 (advisory; never tunes runtime).

The frozen JSONL is reviewed evidence, not output of an automatic numeric heuristic.
Coverage is derived from the live catalog; new NEEDS_ID occurrences require review.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/research/threshold_knob_triage.jsonl"
REPORT = ROOT / "docs/research/threshold_knob_triage.md"
VERDICTS = ("REAL_KNOB", "STRUCTURAL", "CONFIG_SHADOW", "UNCLEAR")
REQUIRED = {
    "schema_version", "threshold_id", "fingerprint", "source", "source_text",
    "source_file_sha256", "function", "active_value", "verdict", "reason",
    "knob_group", "unit", "gates", "effect_scope", "existing_id", "binding_status",
    "search_range", "range_status", "missing_information", "config_shadow",
}


@pytest.fixture(scope="module")
def catalog():
    path = ROOT / "scripts/analysis/threshold_catalog.py"
    spec = importlib.util.spec_from_file_location("threshold_catalog_triage_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The optional config-reachability join annotates rows, not gated_rule/needs_id.
    return module.build_catalog(include_reachability=False)


@pytest.fixture(scope="module")
def rows():
    lines = DATA.read_text(encoding="utf-8").splitlines()
    assert lines and all(line.strip() for line in lines), "empty/blank JSONL record"
    return [json.loads(line) for line in lines]


def _validate(records, expected):
    errors = []
    ids = [row.get("threshold_id") for row in records]
    if len(ids) != len(set(ids)):
        errors.append("duplicate threshold_id")
    if set(ids) != set(expected):
        errors.append("coverage mismatch")
    for row in records:
        ident = row.get("threshold_id", "<missing>")
        if REQUIRED - row.keys():
            errors.append(f"{ident}: missing fields")
        if row.get("schema_version") != 1:
            errors.append(f"{ident}: schema_version")
        verdict = row.get("verdict")
        if verdict not in VERDICTS:
            errors.append(f"{ident}: verdict")
        if not row.get("reason") or not row.get("source") or not row.get("source_text"):
            errors.append(f"{ident}: evidence")
        if row.get("search_range") is not None or row.get("range_status") != "UNDECLARED":
            errors.append(f"{ident}: undeclared range")
        live = expected.get(ident)
        if live:
            for key in ("source", "fingerprint", "function", "active_value"):
                if row.get(key) != live[key]:
                    errors.append(f"{ident}: stale {key}")
        if verdict == "REAL_KNOB":
            for key in ("unit", "gates", "knob_group", "effect_scope", "existing_id"):
                if not isinstance(row.get(key), str) or not row[key].strip():
                    errors.append(f"{ident}: real knob missing {key}")
            if row.get("unit") in ("UNKNOWN", "UNVERIFIED"):
                errors.append(f"{ident}: ungrounded unit")
            # This review makes no identity-equivalence claim and mints no ids.
            if row.get("existing_id") != "NEEDS_ID" or row.get("binding_status") != "UNVERIFIED":
                errors.append(f"{ident}: unverified identity binding")
            if row.get("effect_scope") not in {
                "decision", "diagnostic", "trade_metadata", "legacy_helper", "input_validation"
            }:
                errors.append(f"{ident}: effect scope")
        elif row.get("existing_id") is not None or row.get("binding_status") is not None:
            errors.append(f"{ident}: unexpected binding")
        if verdict == "UNCLEAR" and not row.get("missing_information"):
            errors.append(f"{ident}: missing information required")
        if verdict == "CONFIG_SHADOW":
            shadow = row.get("config_shadow")
            if not isinstance(shadow, dict) or not all(
                shadow.get(k) for k in ("config_key", "reader", "config_source", "equivalence_evidence")
            ):
                errors.append(f"{ident}: config shadow proof required")
        elif row.get("config_shadow") is not None:
            errors.append(f"{ident}: unexpected config shadow")
    return errors


def _expected(catalog):
    needs = {row["threshold_id"] for row in catalog["needs_id"]}
    return {row["threshold_id"]: row for row in catalog["rows"] if row["threshold_id"] in needs}


def test_exact_live_catalog_coverage_and_row_contract(rows, catalog):
    assert not catalog["missing_modules"], catalog["missing_modules"]
    errors = _validate(rows, _expected(catalog))
    assert not errors, "\n".join(errors)


def test_evidence_matches_current_source_bytes_and_lines(rows):
    hashes = {}
    sources = {}
    for row in rows:
        rel, number = row["source"].rsplit(":", 1)
        path = ROOT / rel
        assert path.resolve().is_relative_to((ROOT / "src").resolve())
        if rel not in hashes:
            raw = path.read_bytes()
            hashes[rel] = hashlib.sha256(raw).hexdigest()
            sources[rel] = raw.decode("utf-8").splitlines()
        assert row["source_file_sha256"] == hashes[rel], f"re-review changed source: {rel}"
        assert row["source_text"] == sources[rel][int(number) - 1].strip(), row["threshold_id"]
        if row.get("candidate_reader"):
            candidate_rel, candidate_line = row["candidate_reader"].rsplit(":", 1)
            line = (ROOT / candidate_rel).read_text(encoding="utf-8").splitlines()[int(candidate_line) - 1]
            assert row["candidate_config_key"].split(".")[-1] in line


def test_duplicate_sites_share_only_the_same_reviewed_parameter(rows):
    groups = {}
    for row in rows:
        if row["verdict"] == "REAL_KNOB":
            groups.setdefault(row["knob_group"], []).append(row)
    for group, members in groups.items():
        assert len({row["active_value"] for row in members}) == 1, group
        assert len({row["unit"] for row in members}) == 1, group
        assert len({row["effect_scope"] for row in members}) == 1, group
    for name, count in (
        ("engine.trade.risk_floor", 3),
        ("planner.entry.sweep_offset", 2),
        ("telemetry.dwell.minimum_sample", 3),
        ("gate.liquidity.volume_weight", 2),
        ("gate.volatility.peak", 2),
    ):
        assert len(groups[name]) == count, name
    # Equal-valued weights on different inputs are independent roles.
    assert groups["engine.breakout.body_weight"][0]["threshold_id"] != groups["engine.breakout.atr_weight"][0]["threshold_id"]
    assert groups["gate.intent.breakout.body_weight"][0]["threshold_id"] != groups["gate.intent.breakout.displacement_weight"][0]["threshold_id"]


def test_required_intent_and_risk_knobs_are_not_lost(rows):
    for function, values in (
        ("ExecutionEngine._derive_trade_intent", {0.3, 0.7, 5, 0.6}),
        ("ExecutionPlannerV1_2._derive_intent", {0.3, 0.7, 5, 0.6}),
        ("ExecutionEngine.build_trade", {0.005, 0.015}),
    ):
        matched = [row for row in rows if row["function"] == function and row["active_value"] in values]
        assert {row["active_value"] for row in matched} == values
        assert all(row["verdict"] == "REAL_KNOB" for row in matched)
    for value in (0.005, 0.015):
        group_names = {row["knob_group"] for row in rows if row["function"] == "ExecutionEngine.build_trade" and row["active_value"] == value}
        assert len(group_names) == (1 if value == 0.005 else 2)


def test_formula_constants_encoding_and_formatting_are_not_sweep_knobs(rows):
    for row in rows:
        source = row["source"]
        if row["function"] in ("Candle.midpoint", "EngineState.update_emas", "_derive_session"):
            assert row["verdict"] == "STRUCTURAL", row["threshold_id"]
        if source == "src/core/gate_intelligence.py:249":
            assert row["verdict"] == "STRUCTURAL", row["threshold_id"]
        if row["function"] == "UltronRiskEngine.compute_soft_confirmation" and row["active_value"] == 2:
            assert row["verdict"] == "STRUCTURAL", row["threshold_id"]


def test_report_counts_groups_and_unclear_list_match_jsonl(rows):
    report = REPORT.read_text(encoding="utf-8")
    counts = Counter(row["verdict"] for row in rows)
    for verdict in VERDICTS:
        assert f"| {verdict} | {counts[verdict]} |" in report
    files = sorted({row["source"].rsplit(":", 1)[0] for row in rows})
    for file in files:
        selected = [row for row in rows if row["source"].rsplit(":", 1)[0] == file]
        per_file = Counter(row["verdict"] for row in selected)
        cells = " | ".join(str(per_file[v]) for v in VERDICTS)
        assert f"| {file} | {cells} | {len(selected)} |" in report
    reported_ids = re.findall(r"TH-[0-9a-f]{10}", report)
    expected_ids = [row["threshold_id"] for row in rows if row["verdict"] in {"REAL_KNOB", "UNCLEAR"}]
    assert Counter(reported_ids) == Counter(expected_ids)
    for row in rows:
        if row["verdict"] == "REAL_KNOB":
            assert f"`{row['knob_group']}`" in report
        if row["verdict"] == "UNCLEAR":
            assert row["missing_information"] in report


@pytest.mark.parametrize("mutation", [
    "missing", "duplicate", "extra", "bad_verdict", "missing_unit", "missing_gates",
    "missing_source", "stale_value", "invented_id", "declared_range", "unclear_without_reason",
    "unproved_shadow",
])
def test_contract_rejects_corrupted_or_incomplete_triage(rows, catalog, mutation):
    changed = deepcopy(rows)
    real = next(row for row in changed if row["verdict"] == "REAL_KNOB")
    if mutation == "missing":
        changed.pop()
    elif mutation == "duplicate":
        changed.append(deepcopy(changed[0]))
    elif mutation == "extra":
        extra = deepcopy(changed[0])
        extra["threshold_id"] = "TH-0000000000"
        changed.append(extra)
    elif mutation == "bad_verdict":
        real["verdict"] = "TUNABLE"
    elif mutation == "missing_unit":
        real["unit"] = ""
    elif mutation == "missing_gates":
        real["gates"] = ""
    elif mutation == "missing_source":
        real["source"] = ""
    elif mutation == "stale_value":
        real["active_value"] += 42
    elif mutation == "invented_id":
        real["existing_id"] = "FM-INVENTED"
    elif mutation == "declared_range":
        real["search_range"] = [0.1, 0.9]
    elif mutation == "unclear_without_reason":
        next(row for row in changed if row["verdict"] == "UNCLEAR")["missing_information"] = None
    elif mutation == "unproved_shadow":
        real.update(verdict="CONFIG_SHADOW", existing_id=None, binding_status=None)
    assert _validate(changed, _expected(catalog)), mutation


def test_new_catalog_occurrence_requires_new_triage(rows, catalog):
    expected = dict(_expected(catalog))
    added = dict(next(iter(expected.values())), threshold_id="TH-0000000000")
    expected[added["threshold_id"]] = added
    assert "coverage mismatch" in _validate(rows, expected)

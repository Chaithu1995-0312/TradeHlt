"""Floor for the decision-chain threshold catalog (STORY-85.3 / EPIC-85 L-C).

The ratchet fails when a fingerprint is absent from the frozen pin. A pin entry
the scan no longer emits is reported and does not fail. Read-only on src/.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_TOOL = _REPO / "scripts" / "analysis" / "threshold_catalog.py"
_PIN = _REPO / "scripts" / "analysis" / "threshold_catalog.pin.json"

_ROW_FIELDS = {
    "threshold_id", "name", "unit", "gated_rule", "config_section",
    "config_key", "active_value", "source", "search_range", "range_status",
    "search_scale", "tunable", "fingerprint",
}

_MUST_INTENT = {0.3, 0.7, 5, 0.6}
_MUST_RISK = {0.005, 0.015}


def _load_tool():
    spec = importlib.util.spec_from_file_location("threshold_catalog", _TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def tool():
    assert _TOOL.is_file(), f"missing catalog script {_TOOL}"
    return _load_tool()


@pytest.fixture(scope="module")
def catalog(tool):
    return tool.build_catalog(include_reachability=False)


def _intent_rows(catalog):
    return [
        row for row in catalog["rows"]
        if row["function"].endswith("_derive_trade_intent")
        and row["active_value"] in _MUST_INTENT
        and row["kind"] == "compare"
    ]


def _risk_rows(catalog):
    return [
        row for row in catalog["rows"]
        if row["function"].endswith("build_trade")
        and row["active_value"] in _MUST_RISK
    ]


def test_required_row_fields(catalog):
    assert catalog["schema"] == "threshold_catalog.v2"
    assert catalog["rows"], "catalog produced zero rows"
    for row in catalog["rows"]:
        missing = _ROW_FIELDS - set(row)
        assert not missing, f"{row.get('threshold_id')} missing {missing}"
        assert row["search_range"] is None
        assert row["range_status"] == "UNDECLARED"
        assert row["search_scale"] is None
        if row["tunable"]:
            assert row["tunable_reason"] is None
        else:
            assert row["tunable_reason"]


def test_threshold_id_is_sha256_prefix(catalog):
    seen = set()
    for row in catalog["rows"]:
        digest = hashlib.sha256(row["fingerprint"].encode("utf-8")).hexdigest()[:10]
        assert row["threshold_id"] == f"TH-{digest}"
        assert len(row["threshold_id"]) == 13
        assert row["threshold_id"] not in seen
        seen.add(row["threshold_id"])
        module = Path(row["source"].split(":")[0]).stem
        assert row["name"] == (
            f"{module}.{row['function']}.{row['kind']}.{row['active_value']!r}"
        )


def test_fingerprint_ignores_line_number(catalog):
    for row in catalog["rows"]:
        assert str(row["source"].split(":")[-1]) not in row["fingerprint"].split("|")
        parts = row["fingerprint"].split("|")
        assert parts[0] == row["source"].split(":")[0]
        assert parts[1] == row["function"]
        assert parts[-1] == str(row["ordinal"])


def test_finds_derive_trade_intent_literals(catalog):
    rows = _intent_rows(catalog)
    found = {row["active_value"] for row in rows}
    assert found == _MUST_INTENT, found
    for row in rows:
        assert row["tunable"] is True
        assert row["gated_rule"] == "NEEDS_ID"
        assert row["search_range"] is None
        assert row["range_status"] == "UNDECLARED"
        assert row["source"].startswith("src/config_layer/crt_engine_v2.py:")


def test_finds_build_trade_risk_stamp(catalog):
    rows = _risk_rows(catalog)
    found = {row["active_value"] for row in rows}
    assert found == _MUST_RISK, found
    for row in rows:
        assert row["tunable"] is True
        assert row["gated_rule"] == "NEEDS_ID"
        assert row["function"].endswith("ExecutionEngine.build_trade") or row["function"].endswith(
            "build_trade"
        )
        assert row["source"].startswith("src/config_layer/crt_engine_v2.py:")


def test_trail_fraction_gates_existing_sem017(catalog):
    rows = [
        row for row in catalog["rows"]
        if row["function"].endswith("update_trade")
        and row["active_value"] == 0.5
        and row["kind"] == "arithmetic"
        and row["operator"] == "Mult"
    ]
    assert rows, "update_trade 0.5 partial/trail coefficient not catalogued"
    assert all(row["gated_rule"] == "SEM-017" for row in rows)


def test_no_invented_ontology_ids(catalog, tool):
    allowed_ops = set(tool.load_op_index().values())
    assert "op.displacement.from_sweep" in allowed_ops
    assert tool.sem017_present()
    for row in catalog["rows"]:
        rule = row["gated_rule"]
        assert rule == "NEEDS_ID" or rule == "SEM-017" or rule in allowed_ops, rule
        assert not row["threshold_id"].startswith(("FM-", "SP-", "SEM-", "F-", "CC-"))
    needs = {item["threshold_id"] for item in catalog["needs_id"]}
    assert needs == {
        row["threshold_id"] for row in catalog["rows"] if row["gated_rule"] == "NEEDS_ID"
    }


def test_ratchet_matches_pin(tool, catalog):
    pin = tool.load_pin(_PIN)
    status = tool.ratchet_status(catalog["fingerprints"], pin["fingerprints"])
    assert pin.get("schema") == "threshold_catalog.pin.v2"
    assert pin.get("modules") == list(catalog["modules"])
    assert status["new"] == [], status["new"][:8]
    assert status["ok"] is True


def test_ratchet_fails_on_new_fingerprint(tool):
    status = tool.ratchet_status(["keep", "NEW:inline:0.123"], ["keep"])
    assert status["ok"] is False
    assert status["new"] == ["NEW:inline:0.123"]
    assert status["removed"] == []


def test_ratchet_reports_removal_without_failing(tool):
    status = tool.ratchet_status(["keep"], ["keep", "GONE"])
    assert status["ok"] is True
    assert status["removed"] == ["GONE"]
    assert status["new"] == []


def test_relation_identity_and_active_config(tool, catalog):
    assert tool.relation_status(0.1, 0.3, 0.03) == "CONSISTENT"
    assert tool.relation_status(0.1, 0.3, 0.01) == "INCONSISTENT"
    assert tool.relation_status(0.1, None, 0.01) == "INCONSISTENT"

    account = catalog["account"]
    by_key = {row["config_key"]: row for row in account["rows"]}
    risk = by_key["risk_pct_per_trade"]
    sl = by_key["max_sl_fraction_of_trade"]
    relation = account["relation"]

    assert risk["active_value"] == 0.01
    assert risk["reader"].startswith("src/runtime/backtest_v2.py:")
    reader_file, reader_line = risk["reader"].split(":")
    source_line = (_REPO / reader_file).read_text(encoding="utf-8").splitlines()[
        int(reader_line) - 1
    ]
    assert 'cfg["risk_pct_per_trade"]' in source_line

    assert sl["reader"] is None
    assert sl["readers"] == []
    # Declared on the active config 2026-10-18 (user decision); still no src/ reader.
    assert sl["active_value"] == 0.3
    assert sl["design_value"] == 0.3
    assert sl["design_source"]

    assert relation["per_trade_investment_pct"] == 0.1
    assert relation["name"] == (
        "per_trade_investment_pct * max_sl_fraction_of_trade = risk_pct_per_trade"
    )
    assert relation["status"] == tool.relation_status(
        relation["per_trade_investment_pct"],
        relation["max_sl_fraction_of_trade"],
        relation["risk_pct_per_trade"],
    )
    # risk_pct_per_trade stays 0.01 by user decision: 0.1 x 0.3 = 0.03 != 0.01.
    assert relation["status"] == "INCONSISTENT"
    # Active v2_htfcrt_2026_08 has risk 0.01 and no max_sl key, so the
    # design triple 0.1 x 0.3 = 0.03 does not hold on this config.
    assert relation["status"] == "INCONSISTENT"
    assert relation["design_product"] == pytest.approx(0.03)
    assert catalog["summary"]["account_relation_status"] == "INCONSISTENT"


def test_btcusd_deferred(catalog):
    assert catalog["btcusd"] == "DEFERRED"


def test_catalog_modules_parse(catalog):
    assert catalog["missing_modules"] == []
    for rel in catalog["modules"]:
        source = (_REPO / rel).read_text(encoding="utf-8")
        ast.parse(source)

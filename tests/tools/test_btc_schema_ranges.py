"""Research guards for frozen-schema exploratory range analysis."""
import copy
import importlib.util
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("schema_ranges", ROOT/"tools/btc_chart/extract_ranges.py")
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


@pytest.fixture(scope="module")
def inputs():
    return study.read_inputs()


def test_full_schema_and_original_frozen_outcomes_reconcile(inputs):
    data, provenance = inputs
    report = study.analyze(data, provenance)
    assert report["schema_slots"] == 79
    assert [r["feature"] for r in report["feature_ranges"]] == data["features"]
    assert report["cohort"]["n"] == 163
    assert report["cohort"]["positive"] == 92
    assert report["cohort"]["sum_label_r"] == pytest.approx(19)
    assert len(report["zones"]) == 10
    assert report["zone_entry_count"] == 47
    assert report["purged_cohort"]["n"] == 24
    assert report["purged_cohort"]["sum_label_r"] == pytest.approx(-13.5)
    partitions = [report["search"]["baseline_discovery"],report["purged_cohort"],
                  report["search"]["baseline_later"]]
    assert sum(p["n"] for p in partitions) == 163
    assert sum(p["sum_label_r"] for p in partitions) == pytest.approx(19)
    assert report["economic_claims_allowed"] is False


def test_absent_distance_is_not_interpreted_as_real_zero():
    schema = ["fvg_distance","fvg_present"]
    row = dict(values=dict(fvg_distance=0.0,fvg_present=0))
    rule = dict(feature="fvg_distance",kind="category",value=0,present_guard="fvg_present")
    assert study.observed(row,"fvg_distance",schema) is None
    assert not study.matches(row,rule,schema)
    row["values"]["fvg_present"] = 1
    assert study.observed(row,"fvg_distance",schema) == 0
    assert study.matches(row,rule,schema)


def test_zones_preserve_nonaccumulation_gaps():
    rows = [dict(amd="ACCUMULATION",gross_r=1) for _ in range(7)]
    rows[3]["amd"] = "MANIPULATION"
    assert study.profitable_zones(rows) == [(0,2),(4,6)]
    rows[1]["gross_r"] = -1
    assert study.profitable_zones(rows) == [(4,6)]


def test_full_horizon_purge_prevents_train_label_overlap(inputs):
    data, _ = inputs
    all_rows = study.cohort_rows(data)
    discovery, later, split = study.partitions(all_rows)
    assert len(discovery) == 79 and len(later) == 60
    assert max(r["pos"]+40 for r in discovery) < min(r["pos"] for r in later)
    assert split["purged_h4_bars"] == 40


def test_later_features_and_outcomes_cannot_change_discovery_rules(inputs):
    data, _ = inputs
    discovery, later, _ = study.partitions(study.cohort_rows(data))
    original = study.extract(discovery,later,data["features"])
    changed = copy.deepcopy(later)
    for row in changed:
        row["gross_r"] = -99.0
        row["values"] = {k:float(v)*999 if isinstance(v,(float,int)) else v for k,v in row["values"].items()}
    rerun = study.extract(discovery,changed,data["features"])
    key = lambda c: (c["id"],c["rule"],c["discovery"])
    assert list(map(key,original["hypotheses"])) == list(map(key,rerun["hypotheses"]))
    assert original["single_rules_tested"] == rerun["single_rules_tested"]
    assert original["all_discovery_trials"] == rerun["all_discovery_trials"]
    assert all("later" not in c for c in original["all_discovery_trials"])


def test_failed_candidate_and_saturated_precision_are_retained(inputs):
    data, provenance = inputs
    report = study.analyze(data,provenance)
    hypotheses = report["search"]["hypotheses"]
    first = hypotheses[0]
    assert first["rule"]["feature"] == "ema_spread"
    assert first["discovery"]["win_rate"] == pytest.approx(.85)
    assert first["later"]["mean_gross_r"] == 0
    assert first["status"] == "FAILED_LATER_GROSS"
    saturated = next(h for h in hypotheses if h["rule"].get("feature")=="mitigation_block_distance")
    assert saturated["cautions"]
    assert "(1, 1]" not in saturated["rule_text"]
    trials = report["search"]["all_discovery_trials"]
    assert len(trials) == report["search"]["single_rules_tested"]+report["search"]["pair_rules_tested"]
    assert report["search"]["base_predicate"] == dict(amd="ACCUMULATION",direction="long")
    assert all(c["discovery"]["n"] >= 15 for c in hypotheses)


def test_saved_outputs_have_complete_coverage_and_resolvable_links(inputs):
    report = json.loads((study.OUT/"report.json").read_text(encoding="utf-8"))
    assert report == study.analyze(*inputs)
    html = study.PAGE.read_text(encoding="utf-8")
    assert "Schema monitor" in html and "not untouched holdout" in html
    assert "Purged (excluded from fitting/check)" in html
    assert len(report["feature_ranges"]) == 79
    assert report["cohort"]["n"] == 163
    for target in re.findall(r'href="([^"]+)"',html):
        path = (study.PAGE.parent/target.split("#")[0].replace("%20"," ")).resolve()
        assert path.exists(),path

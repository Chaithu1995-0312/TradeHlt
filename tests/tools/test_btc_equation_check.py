"""Frozen candidate and saved-label scheduling guards."""
import copy
import csv
import importlib.util
import json
from pathlib import Path
import re

import pytest

ROOT=Path(__file__).resolve().parents[2]
SPEC=importlib.util.spec_from_file_location("equation_check",ROOT/"tools/btc_chart/check_equation.py")
study=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def row(pos, duration=2, gross=1):
    return dict(pos=pos,duration=duration,amd="ACCUMULATION",
        values=dict(fvg_present=1,lower_wick_ratio=.35),
        number=f"H{pos}",timestamp=f"bar-{pos}",end_timestamp=f"bar-{pos+duration}",
        gross_r=gross,outcome="saved")


def test_exact_bounds_and_existing_flags():
    r=row(0)
    assert study.accepts(r,"equation")
    r["values"]["lower_wick_ratio"]=study.LOW
    assert not study.accepts(r,"equation")
    r["values"]["lower_wick_ratio"]=study.HIGH
    assert study.accepts(r,"equation")
    r["values"]["fvg_present"]=0
    assert not study.accepts(r,"equation")
    assert study.accepts(r,"accumulation")
    r["amd"]="MANIPULATION"
    assert not study.accepts(r,"accumulation")


def test_no_reentry_on_saved_ending_candle_and_no_outcome_selection():
    rows=[row(i) for i in range(8)]
    chosen,audit=study.select(rows,"equation",True)
    assert [r["pos"] for r in chosen]==[0,3,6]
    assert audit[2]["accepted"] is False
    changed=copy.deepcopy(rows)
    for r in changed:r["gross_r"]=-99
    other,_=study.select(changed,"equation",True)
    assert [r["number"] for r in chosen]==[r["number"] for r in other]
    all_rows,_=study.select(rows,"equation",False)
    assert len(all_rows)==8


def test_invalid_durations_and_time_order_fail_closed():
    for duration in (0,41,True,1.5):
        with pytest.raises(ValueError,match="duration"):
            study.select([row(0,duration)],"equation",True)
    with pytest.raises(ValueError,match="chronological"):
        study.select([row(2),row(1)],"equation",True)


def test_frozen_contract_refuses_silent_retuning(tmp_path):
    path=tmp_path/"contract.json"
    original=study.frozen_contract()
    first=study.freeze(path,original)
    assert study.freeze(path,original)==first
    changed=copy.deepcopy(original)
    changed["predicate"]["lower_wick_ratio"]["low_exclusive"]=.3
    with pytest.raises(ValueError,match="Frozen contract differs"):
        study.freeze(path,changed)
    assert json.loads(path.read_text())==original


def test_forward_state_never_claims_a_run():
    feeds=[dict(timeframe="H4",last="2026-10-08 20:00:00"),
           dict(timeframe="M15",last="2026-10-08 23:45:00")]
    status=study.forward_status(feeds)
    assert status["status"]=="NOT_RUN_DATA_UNAVAILABLE"
    assert status["executed"] is False
    feeds[0]["last"]="2026-10-15 16:00:00"
    feeds[1]["last"]="2026-10-15 19:45:00"
    status=study.forward_status(feeds)
    assert status["status"]=="NOT_RUN_REQUIRES_NEW_ADMISSION"
    assert status["executed"] is False


def test_saved_report_and_audit_match_exact_labels():
    h=study.helpers()
    data,provenance=h.read_inputs()
    report=json.loads((study.OUT/"report.json").read_text(encoding="utf-8"))
    actual,audit=study.analyze(data,provenance,report["contract_sha256"],report["data_inventory"])
    assert report==actual
    contract=study.OUT/"contract.json"
    assert study.freeze(contract,study.frozen_contract())==report["contract_sha256"]
    comparisons={(r["segment"],r["policy"],r["mode"]):r for r in report["comparisons"]}
    full=comparisons[("full_explored_period","equation","one_at_a_time")]
    later=comparisons[("later_explored_segment","equation","one_at_a_time")]
    assert (full["n"],full["positive"],full["sum_label_r"])==(23,16,8.75)
    assert (later["n"],later["positive"],later["sum_label_r"])==(11,9,6.25)
    original={x["number"]:x for x in data["hypothetical"]["rows"]}
    for item in audit:
        assert item["saved_gross_r"]==original[item["number"]]["gross_r"]
        assert item["saved_duration"]==original[item["number"]]["duration"]
    with (study.OUT/"selections.csv").open(encoding="utf-8",newline="") as stream:
        assert len(list(csv.DictReader(stream)))==len(audit)
    html=study.PAGE.read_text(encoding="utf-8")
    for href in re.findall(r'href="([^"]+)"',html):
        assert (study.PAGE.parent/href).resolve().exists()
    assert "Forward results are NOT RUN" in html
    assert report["economic_claims_allowed"] is False

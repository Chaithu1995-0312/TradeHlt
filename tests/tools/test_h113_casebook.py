"""H113 casebook checks preserve the distinction between origin and availability."""
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace
import pytest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("h113_casebook",ROOT/"tools/btc_chart/record_h113.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


@pytest.fixture(scope="module")
def case():
    return json.loads((m.OUT/"zone_context.json").read_text(encoding="utf-8"))


def test_current_canonical_check_matches_saved_entry(case):
    fresh=m.build()
    assert fresh["zones"]==case["zones"]
    assert fresh["entry_snapshot"]==case["entry_snapshot"]


def test_origin_is_not_publication(case):
    zones={z["kind"]:z for z in case["zones"]}
    assert zones["ob"]["origin"]==zones["rb_bull"]["origin"]
    assert zones["ob"]["origin"]["open_utc"]=="2026-08-16T20:00:00Z"
    assert zones["ob"]["first_recorded_availability"]["known_at_utc"]=="2026-08-17T04:00:00Z"
    assert zones["rb_bull"]["first_recorded_availability"]["known_at_utc"]=="2026-08-17T08:00:00Z"
    assert zones["fvg"]["origin"]["open_utc"]=="2026-08-17T12:00:00Z"
    assert zones["fvg"]["first_recorded_availability"]["known_at_utc"]=="2026-08-17T20:00:00Z"


def test_entry_was_not_zone_retest_or_crt_execution(case):
    b=case["entry_snapshot"]
    assert b["state"]=="RANGE" and b["action"]=="NONE"
    assert case["bearish_rejection_present"]==0
    assert all(b["low"]>z["high"] for z in case["zones"])
    assert b["values"]["fvg_present"]==1
    assert b["values"]["lower_wick_ratio"]==pytest.approx(.35305532813072205)
    assert b["values"]["pin_lower"]==b["values"]["hammer"]==b["values"]["rejection_intensity_lower"]==0


def test_source_or_presence_mismatch_is_refused(case):
    saved=case["entry_snapshot"]["zones"]
    computed={}
    for key in ("fvg","ob","rb_bull","rb_bear"):
        v=saved[key]
        computed[key]=None if v is None else SimpleNamespace(
            low=v[0],high=v[1],bullish=True,formed_at_index=v[-1])
    m.verify_zones(saved,computed)
    computed["fvg"].formed_at_index+=1
    with pytest.raises(ValueError,match="ancestry"):
        m.verify_zones(saved,computed)
    computed["fvg"]=None
    with pytest.raises(ValueError,match="presence"):
        m.verify_zones(saved,computed)


def test_all_prior_inputs_and_sources_preserved(case):
    for path,digest in case["input_and_producer_hashes"].items():
        assert m.frozen.sha(Path(path))==digest
    assert case["historical_labels_unchanged"]
    assert not case["economic_claims_allowed"]
    assert case["original"]["outcome"]=="TP1_BE_STOP"
    assert case["minute_outcome"]["outcome"]=="TP1_TP2"


def test_record_and_html_are_reproducible_and_links_resolve(case):
    note,html=m.documents(case)
    assert note==m.NOTE.read_text(encoding="utf-8")
    assert html==m.PAGE.read_text(encoding="utf-8")
    for target in re.findall(r'href="([^"]+)"',html):
        assert (m.PAGE.parent/target).resolve().is_file()
    for target in re.findall(r"\]\(([^)]+)\)",note):
        assert (m.NOTE.parent/target).resolve().is_file()
    assert "Continuing investigation" in note
    assert "M15" in note and "M5" in note and "M1" in note

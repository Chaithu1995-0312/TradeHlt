"""Executed SBR E-MT clean/seed coverage and frozen inference gates."""
from copy import deepcopy
from datetime import datetime,timedelta
import json
from pathlib import Path
import numpy as np
import pytest

from research.short_break_retest import frozen_package
from research.measurement.sbr_fixtures import (
    collect_witness,counterfactual_folds,synthetic_run,trace_calls)
from research.measurement.sbr_probes import probe_result,mutant
from research.measurement.sbr_validation import adjudicate,daily_book,moving_day_bounds
from research.measurement.sbr_seal import (
    CONTRACT_REL,validate_frozen_contract,committed_source_binding,verify_seal,population_fingerprint)

ROOT=Path(__file__).resolve().parents[2]
SPEC,PLAN=frozen_package(ROOT)
MATRIX=json.loads((ROOT/"docs/governance/e_mt_01_adversarial_mutation_matrix.json").read_text())
SEEDS=[(c["id"],s["seed_id"],s["detector_probe"]) for c in MATRIX["failure_classes"]
       for s in c["seeded_defects"]]


@pytest.fixture(scope="module")
def witness(tmp_path_factory):
    path=tmp_path_factory.mktemp("sbr-executed-conformance")
    doc=json.loads((ROOT/CONTRACT_REL).read_text())
    return collect_witness(ROOT,SPEC,PLAN,doc,path/"clean"),path,doc


@pytest.mark.parametrize("cls,seed,probe",SEEDS,ids=[s[0] for s in SEEDS])
def test_every_frozen_class_clean_green_seed_red(witness,cls,seed,probe):
    w,path,doc=witness
    clean=probe_result(probe,w,SPEC,PLAN)
    dirty=probe_result(probe,mutant(seed,w,SPEC,PLAN,ROOT,path/"mutants"),SPEC,PLAN)
    assert clean["outcome"]=="PASS",(cls,clean)
    assert dirty["outcome"]=="FAIL",(cls,dirty)
    assert dirty["witness"]


def test_corpus_and_execution_trace_is_actual(witness):
    w,_,_=witness
    assert w["development"]["rows"]==1469
    assert w["development"]["scored_rows"]==1009
    assert len(w["development"]["run_cells"])==18
    assert len(w["development"]["repeats"])==2
    for key in ["src/data_ingestion/corpus_gate.py:admit_corpus",
                "src/data_ingestion/dataset_integrity.py:validate_dataset",
                "src/runtime/backtest_v2.py:CandleLoader.stream",
                "src/core/position_sizing.py:size_trade_lots"]:
        assert w["call_counts"].get(key,0)>0,key
    assert sum(len(r["trades"]) for r in w["examples"])==18
    assert all(c["metrics"]["fills"]==0 for c in w["development"]["run_cells"])


def test_population_mixes_every_preregistered_key(witness):
    w,_,doc=witness
    binding={"code_commit":"synthetic-source-id","validation_plan_sha256":"f"*64}
    fp=population_fingerprint(doc,w,binding,SPEC,PLAN)
    assert fp["primary_rows"]==[]
    assert fp["conformance_n"]==19
    assert set(fp["composition_mutations"])==set(doc["population"]["population_hash_inputs"])
    assert all(fp["composition_mutations"].values())


@pytest.mark.parametrize("surface",["population","features","labels","costs","exits","splits","metrics"])
def test_executable_contract_cannot_retune_frozen_surfaces(surface):
    doc=json.loads((ROOT/CONTRACT_REL).read_text())
    validate_frozen_contract(ROOT,doc)
    doc[surface]["undeclared_rule"]="changed"
    with pytest.raises(ValueError,match="frozen"):
        validate_frozen_contract(ROOT,doc)


def test_no_forward_data_no_verdict():
    r=adjudicate([],PLAN,measurement_trusted=True)
    assert r["status"]=="UNTESTED"
    assert not r["production_authority"]


def test_trust_cannot_be_replaced_by_positive_returns():
    r=adjudicate(counterfactual_folds(PLAN),PLAN,measurement_trusted=False)
    assert r["status"]=="UNTRUSTED_PENDING_REPLICATION"


@pytest.mark.parametrize("value,expected",[(.5,"SUPPORTED"),(-.5,"HARMFUL"),(0,"INSUFFICIENT")])
def test_net_gate_polarity_and_precision(value,expected):
    r=adjudicate(counterfactual_folds(PLAN,value=value),PLAN,measurement_trusted=True)
    assert r["status"]==expected
    assert not r["production_authority"]


def test_diagnostic_p_and_gross_cannot_promote_negative_net():
    folds=counterfactual_folds(PLAN,value=-.5)
    for f in folds:
        f["p_value"]=1e-9
        f["IC"]=.99
        f["gross_mean_R"]=10.
    r=adjudicate(folds,PLAN,measurement_trusted=True)
    assert r["status"]=="HARMFUL"
    assert not {"p_value","IC","gross_mean_R"}.intersection(r["consumed_fields"])


def test_small_negative_sample_is_insufficient():
    r=adjudicate(counterfactual_folds(PLAN,value=-.5,n_per_fold=1),PLAN,measurement_trusted=True)
    assert r["status"]=="INSUFFICIENT"


@pytest.mark.parametrize("defect",["unresolved","insolvency","date","repeat","integrity","missing_cell","risk"])
def test_final_gate_rejects_broken_fold_or_account(defect):
    folds=counterfactual_folds(PLAN)
    f=folds[0]
    key=("SBR","BASE","baseline")
    if defect in {"unresolved","insolvency"}:f["cells"][key][defect]=True
    elif defect=="date":f["start"]="2026-10-15 00:00:00"
    elif defect=="repeat":f["repeat_identity"]=False
    elif defect=="integrity":f["integrity"]=False
    elif defect=="missing_cell":del f["cells"][key]
    else:f["cells"][("SBR","BASE","A")]["trades"][0]["risk_budget_inr"]=1
    assert adjudicate(folds,PLAN,measurement_trusted=True)["status"]!="SUPPORTED"


@pytest.mark.parametrize("defect",["increment","spread","swap","one_fold"])
def test_every_prespecified_success_conjunction_matters(defect):
    folds=counterfactual_folds(PLAN)
    if defect=="increment":
        for f in folds:
            for t in f["cells"][("NO_TOUCH_CONTROL","BASE","baseline")]["trades"]:
                t.update(net_r=.8,net_inr=80,net_without_swap_credit_inr=80)
    elif defect=="spread":
        for f in folds:
            for t in f["cells"][("SBR","SPREAD_011","baseline")]["trades"]:
                t.update(net_r=-.1,net_inr=-10,net_without_swap_credit_inr=-10)
    elif defect=="swap":
        for f in folds:
            for t in f["cells"][("SBR","BASE","baseline")]["trades"]:
                t["net_without_swap_credit_inr"]=-10
    else:
        for t in folds[0]["cells"][("SBR","BASE","baseline")]["trades"]:
            t.update(net_r=-.1,net_inr=-10,net_without_swap_credit_inr=-10)
    assert adjudicate(folds,PLAN,measurement_trusted=True)["status"]=="INSUFFICIENT"


def test_day_books_keep_zero_trade_days_and_reject_duplicate_units():
    folds=counterfactual_folds(PLAN,n_per_fold=1)
    f=folds[0];trades=f["cells"][("SBR","BASE","baseline")]["trades"]
    b=daily_book(trades,f["observed_days"])
    assert len(b)==20 and np.count_nonzero(b[:,1])==1
    with pytest.raises(ValueError,match="duplicate"):
        daily_book(trades+deepcopy(trades),f["observed_days"])


def test_bootstrap_reproducible_ratio_of_totals_and_zero_counts():
    a=np.zeros((10,3));a[0]=[2.,1,2.]
    b=np.zeros((10,3))
    one=moving_day_bounds(a,b,block_days=5,replicates=10000,seed=20261013)
    two=moving_day_bounds(a,b,block_days=5,replicates=10000,seed=20261013)
    assert one==two
    assert one["zero_count_replicates"]>0
    assert one["lower"]==one["upper"]==2.
    empty=moving_day_bounds(b,b,block_days=5,replicates=10000,seed=20261013)
    assert empty["usable"]==0 and empty["lower"] is None


def test_trace_profile_is_restored():
    import sys
    before=sys.getprofile()
    with trace_calls(ROOT) as calls:
        synthetic_run(SPEC,PLAN)
    assert sys.getprofile() is before
    assert calls["src/research/short_break_retest.py:ShortBreakRetest.on_quote"]>0


def test_sealed_contract_matches_schema_and_its_artifacts_if_present():
    import jsonschema
    doc=json.loads((ROOT/CONTRACT_REL).read_text())
    jsonschema.validate(doc,json.loads((ROOT/"docs/governance/measurement_contract.schema.json").read_text()))
    if doc["trust_status"]["mt00"]=="PASS":
        result=verify_seal(ROOT)
        assert result["classes"]==27
        assert result["forward_result"]=="UNTESTED"
    else:
        assert doc["trust_status"]["mt00"]=="UNRUN"

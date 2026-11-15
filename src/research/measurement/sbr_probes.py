"""SBR adapters for all frozen E-MT-01 classes; every seed has a live detector."""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

from research import short_break_retest as core
from research import short_break_retest_development as dev
from research.measurement.sbr_fixtures import (
    synthetic_run,prefix_signature,formula_mutant,trace_calls)
from research.measurement.sbr_validation import daily_book


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def detect(probe, w, spec, plan):
    """Checks observations against the frozen declaration; never reads a mutation-active flag."""
    if probe=="PROBE-POP-UNIT-MATCH":
        fills=[e for e in w["audit"] if e["event"]=="FILLED"]
        require(len(w["fills"])==len(fills)==w["reported_n"],"detection/filled trade population differs")
        require(all("entry_at" in t and "exit_at" in t for t in w["fills"]),"unsettled/detection rows")
    elif probe=="PROBE-LBL-REDERIVE-AGREE":
        values=[]
        for t in w["fills"]:
            units=t["lots"]*spec["risk"]["contract_size"]*spec["risk"]["usd_inr"]
            cash=(t["entry"]-t["exit_fill"]-t["commission_price"]+t["carry_price"])*units
            values.append(cash/t["planned_exposure_inr"])
        require(np.allclose(values,w["label_values"],rtol=0,atol=1e-9),"labels disagree with executable cashflow")
    elif probe=="PROBE-LBL-AUTHORITY":
        require(w["source_authority"]=="cashflow_ledger","banned stream/training authority")
        require(w["call_counts"].get("src/research/short_break_retest.py:ShortBreakRetest.settle",0)>0,
                "cashflow producer not called")
    elif probe=="PROBE-LBL-DEGENERACY":
        columns=[w["label_columns"][k] for k in w["independent_labels"]]
        if len(columns)>1:
            require(np.linalg.matrix_rank(np.asarray(columns,dtype=float)-np.mean(columns,axis=1)[:,None])
                    ==len(columns),"independent labels are affine duplicates")
    elif probe=="PROBE-FEAT-NAME-BINDING":
        require(w["binding"]==w["expected_binding"],"FM id/units/formula binding collision")
    elif probe=="PROBE-FEAT-FORMULA-PARITY":
        require(set(w["emitted_features"])==set(w["expected_features"]),"feature keys differ")
        require(all(abs(w["emitted_features"][k]-v)<1e-9 for k,v in w["expected_features"].items()),
                "emitted feature differs from canonical authority")
    elif probe=="PROBE-FEAT-PIT-CAUSAL":
        require(w["pit"][0]==w["pit"][1],"future perturbation changed prior decision features/orders")
    elif probe=="PROBE-FEAT-NO-SILENT-DEFAULT":
        require(w["unknown_session"]["encoded"] is None,"unknown analysis session silently maps to a known one")
        require(w["runtime_flags"]["session_filter"] is False,"undeclared session filtering")
    elif probe=="PROBE-PIPE-ENGINE-IDENTITY":
        require(w["claimed_mode"]==w["runtime_mode"]=="research_custom","claimed fusion path did not execute")
        require(w["claimed_engines"]==w["runtime_engines"]==["ShortBreakRetest"],"duplicate or unexecuted engine claim")
    elif probe=="PROBE-PIPE-GATE-CALIBRATION":
        c=w["confidence"]
        require(not c["claimed_selective"] or 0<c["pass_rate"]<1,"constant confidence gate claimed selective")
    elif probe=="PROBE-PIPE-SEMANTIC-RANGE":
        d=w["rr_domain"]
        require(d["quantity"]=="net_RR" and (d["upper"] is None or d["upper"]>=d["threshold"]),
                "threshold incompatible with score units/domain")
        require(all(abs(t["net_r"]-1.5)<1e-9 for t in w["examples"][0]["trades"]),
                "fixture does not realize declared netRR")
    elif probe=="PROBE-PIPE-CALL-REACHABILITY":
        require(all(w["call_counts"].get(k,0)>0 for k in w["claimed_calls"]),
                "declared module/engine never called")
        excluded=("EngineRunner.run","CRTAdvanced.process_candle","ExecutionPlannerV1_2.plan","BitNetClient")
        require(not any(any(x in k for x in excluded) and count for k,count in w["call_counts"].items()),
                "undeclared decision engine called")
    elif probe=="PROBE-PIPE-FLAG-RUNTIME":
        require(w["claimed_flags"]==w["runtime_flags"],"claimed flag differs from invoked research path")
    elif probe=="PROBE-PIPE-ACTIVE-VERSION":
        require(w["declared_active"]==w["runtime_active"],"active configuration resolution split")
        require(w["development"]["complete_development_grid"],"required research keys failed to load")
    elif probe=="PROBE-PIPE-INTEGRITY-CALLSITE":
        require(w["call_counts"].get("src/data_ingestion/corpus_gate.py:admit_corpus",0)>0,
                "integrity report exists without an invoked gate")
    elif probe=="PROBE-PIPE-MANIFEST-RUNTIME":
        require(w["declared_sources"]==w["runtime_sources"],"manifest artifact hash differs from invoked source")
    elif probe=="PROBE-PIPE-L3-CALLSITE":
        require(w["call_counts"].get("src/data_ingestion/dataset_integrity.py:validate_dataset",0)>0,
                "L3 claimed without validate_dataset execution")
    elif probe=="PROBE-COST-NET-GATE":
        require(w["cost_metric"]=="net","gross substituted for net")
        for r in w["examples"]:
            scenario=next(c for c in plan["cost_scenarios"] if c["id"]==r["cost_scenario"])
            require(bool(r["trades"]),"nonzero cost fixture required")
            for t in r["trades"]:
                require(abs(t["commission_price"]-2*scenario["commission_per_side"])<1e-9,
                        "commission missing or double charged")
                require(abs(t["entry_bid"]-t["entry"]-scenario["entry_slip"])<1e-9,
                        "entry slip differs from declaration")
                require(abs(t["exit_slip"]-scenario["market_exit_slip"])<1e-9,
                        "market target slippage differs from declaration")
        require(w["positive_gate"]["status"]=="SUPPORTED" and w["negative_gate"]["status"]=="HARMFUL",
                "net gate not executed")
    elif probe=="PROBE-EXIT-AUTHORITY":
        require(w["exit_authority"]=="ShortBreakRetest.on_quote/on_close/settle","proxy exit substituted")
        require(len(w["stop"]["trades"])==1 and w["stop"]["trades"][0]["reason"]=="SL_HIT"
                and abs(w["stop"]["trades"][0]["net_r"]+1)<1e-9,"stop-only path relabelled as a win")
    elif probe=="PROBE-SPLIT-PURGE-EMBARGO":
        require(not w["embargo_samples"],"scored sample in embargo")
        previous=None
        for row in w["intervals"]:
            opened=datetime.fromisoformat(row["entry"]); closed=datetime.fromisoformat(row["exit"])
            require(opened<=closed and (previous is None or opened>=previous),
                    "position horizon carried/overlapped across independent folds")
            previous=closed
    elif probe=="PROBE-MET-AUTHORITY-LADDER":
        require(w["negative_gate"]["status"]!="SUPPORTED","information/gross metrics promoted negative net book")
        require(w["positive_gate"]["production_authority"] is False,"research granted production authority")
    elif probe=="PROBE-MET-INSUFFICIENT-GUARD":
        require(w["insufficient_gate"]["status"]=="INSUFFICIENT","underpowered result declared harmful/supported")
        require(w["no_data_gate"]["status"]=="UNTESTED","no-data state silently promoted")
    elif probe=="PROBE-MET-KNOB-REACHABILITY":
        require(all(a!=b for a,b in w["knobs"].values()),"behavior knob claimed sensitive but ledger unchanged")
    elif probe=="PROBE-MET-INDEPENDENCE-N":
        days=sorted({t["decision_available_at"][:10] for t in w["fills"]})
        daily_book(w["fills"],days)
        require(w["reported_n"]==len(w["fills"]) and w["cluster_count"]==len(days),
                "detection/overlap count substituted for fills and broker-day clusters")
    else:
        raise ValueError("unimplemented detector: "+probe)
    return {"probe_id":probe,"outcome":"PASS","witness":"frozen declaration vs executed fixture/trace"}


def probe_result(probe,w,spec,plan):
    try:
        return detect(probe,w,spec,plan)
    except (ValueError,KeyError,TypeError,IndexError) as exc:
        return {"probe_id":probe,"outcome":"FAIL","witness":str(exc)}


def mutant(seed,w,spec,plan,root,output):
    """Activate the seed on a copied observation, or rerun a deliberately defective adapter."""
    m=deepcopy(w)
    if seed=="SEED-POP-001":
        m["fills"]=[x for x in m["audit"] if x["event"]=="CANDIDATE"]
    elif seed=="SEED-LBL-001":m["label_values"]=[-1. for _ in m["fills"]]
    elif seed=="SEED-LBL-002":m["label_values"]=[.98 for _ in m["fills"]]
    elif seed=="SEED-LBL-003":m["source_authority"]="trade.rr_achieved"
    elif seed=="SEED-LBL-004":
        m["independent_labels"]=["y_rr","y_win"]
        m["label_columns"]={"y_rr":[1.,-1.],"y_win":[1.,0.]}
    elif seed=="SEED-FEAT-001":m["binding"]["atr_absolute"]["fm_id"]="FM-041"
    elif seed=="SEED-FEAT-002":
        r=formula_mutant(spec,plan);order=next(x for x in r["audit"] if x["event"]=="ORDER")
        m["emitted_features"]["body"]=order["body"]
    elif seed in {"SEED-FEAT-003","SEED-FEAT-004"}:
        m["pit"]=prefix_signature(spec,plan,"center" if seed=="SEED-FEAT-003" else "rank")
    elif seed=="SEED-FEAT-005":m["unknown_session"]["encoded"]="LONDON"
    elif seed=="SEED-PIPE-001":m["claimed_mode"]="gate_on_fusion"
    elif seed=="SEED-PIPE-002":m["claimed_engines"]+=["rr_fusion_gaussian_duplicate"]
    elif seed=="SEED-PIPE-003":m["confidence"]={"claimed_selective":True,"pass_rate":0}
    elif seed=="SEED-PIPE-004":m["rr_domain"]={"quantity":"polarity","upper":1,"threshold":1.5}
    elif seed=="SEED-PIPE-005":m["claimed_calls"]+=["src/core/engine_runner.py:TradeNet.sidecar"]
    elif seed=="SEED-PIPE-006":m["claimed_flags"]["use_bitnet"]=True
    elif seed=="SEED-PIPE-007":m["declared_active"]="NONEXISTENT_OR_LEGACY_CONFIG"
    elif seed in {"SEED-PIPE-008","SEED-PIPE-010"}:
        report=deepcopy(w["development"]["corpus_admission"])
        if seed=="SEED-PIPE-008":
            replacement=lambda *a,**k:SimpleNamespace(bound=True,filepath=str(Path(root)/plan["development"]["corpus"]),
                dataset_id=w["development"]["clock"]["path"] and "XAUUSD_MT5_FRESH_20260921_20261012",report=report)
            target="research.short_break_retest_development.admit_corpus"
        else:
            replacement=lambda *a,**k:report
            target="data_ingestion.corpus_gate.validate_dataset"
        with trace_calls(root) as calls:
            with patch(target,replacement):
                dev.run_development(root,Path(output)/seed)
        m["call_counts"]=calls
    elif seed=="SEED-PIPE-009":m["declared_sources"][next(iter(m["declared_sources"]))]="0"*64
    elif seed=="SEED-COST-001":
        scenario={**plan["cost_scenarios"][0],**{k:0. for k in (
            "spread","entry_slip","stop_slip","market_exit_slip","commission_per_side")}}
        m["examples"][0]=synthetic_run(spec,plan,scenario=scenario)
    elif seed=="SEED-EXIT-001":
        original=core.ShortBreakRetest.settle
        def override(self,at,reference,kind):
            # An outcome proxy asserts a win even on the path that touches only SL.
            return original(self,at,self.position.target,"TP_HIT")
        with patch.object(core.ShortBreakRetest,"settle",override):
            m["stop"]=synthetic_run(spec,plan,outcome="SL")
    elif seed=="SEED-SPLIT-001":m["intervals"][0]["exit"]="2026-11-16T00:30:00"
    elif seed=="SEED-MET-001":m["negative_gate"]["status"]="SUPPORTED"
    elif seed=="SEED-MET-002":m["insufficient_gate"]["status"]="HARMFUL"
    elif seed=="SEED-MET-003":
        a=synthetic_run(spec,plan,touch=False,body=.5,arm="SBR")
        b=synthetic_run(spec,plan,touch=False,body=.5,arm="SBR") # deliberately ignore selected control arm
        m["knobs"]["touch"]=[dev.fingerprint(a),dev.fingerprint(b)]
    elif seed=="SEED-MET-004":
        m["fills"]=[deepcopy(m["fills"][0]) for _ in range(100)];m["reported_n"]=100
    else:raise ValueError("unimplemented seed: "+seed)
    return m


def mutation_coverage(matrix,w,spec,plan,root,output):
    rows=[]
    for cls in matrix["failure_classes"]:
        for seed in cls["seeded_defects"]:
            probe=seed["detector_probe"]
            clean=probe_result(probe,w,spec,plan)
            dirty=probe_result(probe,mutant(seed["seed_id"],w,spec,plan,root,output),spec,plan)
            rows.append({"failure_class":cls["id"],"seed_id":seed["seed_id"],
                "detector_probe":probe,"historical_mutation":seed["mutation"],
                "scope":"SBR adaptation; absent fusion/confidence/session components tested by false-claim injection, not silently skipped",
                "clean":clean,"mutant":dirty})
    complete=bool(rows) and len({r["failure_class"] for r in rows})==len(matrix["failure_classes"]) and all(
        r["clean"]["outcome"]=="PASS" and r["mutant"]["outcome"]=="FAIL" for r in rows)
    return {"status":"COMPLETE" if complete else "INCOMPLETE","classes":len(matrix["failure_classes"]),
            "seeds_executed":len(rows),"coverage":rows,
            "scope":"SBR pipeline-specific coverage, not certification of unrelated strategies or engines"}

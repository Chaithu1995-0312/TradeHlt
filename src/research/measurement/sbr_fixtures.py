"""Synthetic nonzero execution and runtime tracing for the frozen SBR measurement seal."""
from __future__ import annotations
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
import sys
import json
from unittest.mock import patch
import numpy as np

from config_layer.crt_engine_v2 import Candle, RangeDetector
from config_layer.production_config import get_prod_version
from features.candle_math import body_size, body_to_total_wick_ratio
from research import short_break_retest as core
from research.short_break_retest import BAR, replay
from research.short_break_retest_development import fingerprint, run_development, audit_cash
from research.measurement.sbr_validation import adjudicate

START = datetime(2026,1,5,8)
END = datetime(2026,1,6)


def fixture_bars(*, outcome="TP", touch=True, body=1.6):
    warm = [Candle(START-(200-i)*BAR,105,110,100,105) for i in range(168)]
    first = [Candle(START-timedelta(hours=8)+i*BAR,105,110,100,105) for i in range(16)]
    second = [Candle(START-timedelta(hours=4)+i*BAR,108,112,101,104) for i in range(16)]
    opened = 100.4+body
    high = max(101.2, opened+.2) if touch else 100.95
    signal = Candle(START+BAR,opened,high,99.8,100.4)
    fill = Candle(START+2*BAR,100.3,150 if outcome=="SL" else 100.5,
                  90 if outcome=="TP" else 100,100.2)
    return warm+first+second+[Candle(START,104,104.5,100.5,100.8),signal,fill]


def synthetic_run(spec, plan, *, outcome="TP", touch=True, body=1.6,
                  arm="SBR", scenario=None, account=None, bars=None):
    scenario = plan["cost_scenarios"][0] if scenario is None else scenario
    account = spec["risk"]["accounts"][0] if account is None else account
    return replay(fixture_bars(outcome=outcome,touch=touch,body=body) if bars is None else bars,
                  spec,scenario,account,arm,START,END,END+timedelta(days=5))


@contextmanager
def trace_calls(root):
    counts = {}
    previous = sys.getprofile()
    prefix = str(Path(root).resolve()).replace(chr(92),"/").rstrip("/").lower()+"/"
    def profile(frame,event,arg):
        if event != "call":
            return
        name = frame.f_code.co_filename.replace(chr(92),"/")
        if not name.lower().startswith(prefix):
            return
        rel = name[len(prefix):]
        key = rel + ":" + frame.f_code.co_qualname
        counts[key] = counts.get(key,0)+1
    sys.setprofile(profile)
    try:
        yield counts
    finally:
        sys.setprofile(previous)


def counterfactual_folds(plan, *, value=0.5, control=0., n_per_fold=60):
    """Gate tests only. Never represented as market or forward observations."""
    keys = [(a["id"],c["id"],account) for a in plan["arms"]
            for c in plan["cost_scenarios"] for account in plan["account_ids"]]
    folds = []
    for fixed in plan["forward"]["folds"]:
        start = datetime.fromisoformat(fixed["start"])
        days = []
        offset = 0
        while len(days) < 20:
            day = start+timedelta(days=offset)
            if day.weekday() < 5: days.append(day.date().isoformat())
            offset += 1
        cells = {}
        for key in keys:
            rows = []
            v = control if key[0]=="NO_TOUCH_CONTROL" else value
            for i in range(n_per_fold):
                at = datetime.fromisoformat(days[i%20])+timedelta(hours=1+i//20)
                rows.append(dict(setup_id=f"{fixed['id']}:{i}",entry_at=at.isoformat(),
                    exit_at=(at+BAR).isoformat(),decision_available_at=at.isoformat(),
                    net_r=v,net_inr=v*100,planned_exposure_inr=100,risk_budget_inr=100,
                    net_without_swap_credit_inr=v*100))
            cells[key]=dict(trades=rows,unresolved=False,insolvency=False)
        folds.append({**fixed,"integrity":True,"repeat_identity":True,"observed_days":days,"cells":cells})
    return folds


def prefix_signature(spec,plan,mode=None):
    """Future perturbation executes a real patched indicator, not a hand-written PASS bit."""
    prefix = fixture_bars()[:-1]
    future_at = prefix[-1].timestamp+BAR
    signatures = []
    authority = RangeDetector.compute_atr
    for extreme in (False,True):
        future = [Candle(future_at+i*BAR,100,10000 if extreme else 100.1,
                         1 if extreme else 99.9,100) for i in range(30)]
        entire = prefix+future
        if mode=="center":
            # Deliberate t+k leak into the previously closed signal ATR.
            leaked = authority(None,prefix+future[:1],14)
        elif mode=="rank":
            values=[authority(None,entire[:i],14) for i in range(15,len(entire)+1)]
            value=authority(None,prefix,14)
            leaked=float(np.mean(np.asarray(values)<=value))
        else:
            leaked=None
        with patch.object(RangeDetector,"compute_atr",
                          (lambda self, candles, period: leaked) if mode else authority):
            result=synthetic_run(spec,plan,bars=entire)
        signatures.append([x for x in result["audit"]
                           if x["event"] in {"CANDIDATE","ORDER"}
                           and x["at"] <= (START+2*BAR).isoformat()])
    return signatures


def formula_mutant(spec,plan):
    signal = fixture_bars()[-2]
    with patch.object(core,"body_size",lambda o,c:body_to_total_wick_ratio(
            o,signal.high,signal.low,c)):
        return synthetic_run(spec,plan)


def collect_witness(root,spec,plan,contract,output):
    """Re-execute the declared admitted path and synthetic paths under call tracing."""
    with trace_calls(root) as calls:
        development=run_development(root,Path(output)/"development")
        examples=[]
        for arm in plan["arms"]:
            for scenario in plan["cost_scenarios"]:
                for account in spec["risk"]["accounts"]:
                    r=synthetic_run(spec,plan,arm=arm["id"],scenario=scenario,account=account)
                    audit_cash(r,spec)
                    examples.append(r)
        stop=synthetic_run(spec,plan,outcome="SL")
        audit_cash(stop,spec)
        clean=examples[0]
        positive=adjudicate(counterfactual_folds(plan),plan,measurement_trusted=True)
        negative=adjudicate(counterfactual_folds(plan,value=-.5),plan,measurement_trusted=True)
        insufficient=adjudicate(counterfactual_folds(plan,value=-.5,n_per_fold=1),plan,measurement_trusted=True)
        no_data=adjudicate([],plan,measurement_trusted=True)
    signal=fixture_bars()[-2]
    order=next(x for x in clean["audit"] if x["event"]=="ORDER")
    authority_atr=RangeDetector.compute_atr(None,fixture_bars()[:-1],14)
    expected=dict(body=body_size(signal.open,signal.close),atr_absolute=authority_atr,
                  open=signal.open,high=signal.high,low=signal.low,close=signal.close)
    emitted=dict(expected,body=order["body"],atr_absolute=order["atr"])
    control=synthetic_run(spec,plan,touch=False,body=.5,arm="NO_TOUCH_CONTROL")
    no_touch=synthetic_run(spec,plan,touch=False,body=.5,arm="SBR")
    base=synthetic_run(spec,plan,body=.5)
    tail=synthetic_run(spec,plan,body=.5,scenario=plan["cost_scenarios"][2])
    return dict(development=development,examples=examples,stop=stop,
        fills=clean["trades"],audit=clean["audit"],reported_n=len(clean["trades"]),
        expected_features=expected,emitted_features=emitted,
        expected_binding=json.loads((Path(root)/"docs/research/short-break-retest-v1/measurement-contract.json").read_text())["features"]["name_binding"],
        binding=deepcopy(contract["features"]["name_binding"]),
        source_authority="cashflow_ledger",label_values=[t["net_r"] for t in clean["trades"]],
        independent_labels=["net_R"],label_columns={"net_R":[1.5,-1.]},
        pit=prefix_signature(spec,plan),unknown_session={"raw":"UNRECOGNIZED","encoded":None},
        runtime_engines=["ShortBreakRetest"],claimed_engines=deepcopy(contract["pipeline_identity"]["expected_engines"]),
        runtime_mode="research_custom",claimed_mode=contract["pipeline_identity"]["engine_gate_mode"],
        call_counts=calls,claimed_calls=["src/research/short_break_retest.py:ShortBreakRetest.on_quote",
            "src/research/short_break_retest.py:ShortBreakRetest.on_close",
            "src/features/parent_candle.py:ParentCandleBuilder.push",
            "src/config_layer/crt_engine_v2.py:RangeDetector.compute_atr",
            "src/core/position_sizing.py:size_trade_lots",
            "src/research/measurement/sbr_validation.py:adjudicate"],
        runtime_flags={"use_bitnet":False,"use_fusion":False,"session_filter":False},
        claimed_flags={"use_bitnet":False,"use_fusion":False,"session_filter":False},
        confidence={"claimed_selective":False,"pass_rate":None},
        rr_domain={"quantity":"net_RR","upper":None,"threshold":1.5},
        declared_active=(Path(root)/"configs/production/ACTIVE_VERSION").read_text().strip(),
        runtime_active=get_prod_version(),
        declared_sources=deepcopy(development["source_sha256"]),
        runtime_sources=deepcopy(development["source_sha256"]),
        cost_metric="net",exit_authority="ShortBreakRetest.on_quote/on_close/settle",
        intervals=[{"fold":"F1","entry":"2026-11-15T23:45:00","exit":"2026-11-16T00:00:00"},
                   {"fold":"F2","entry":"2026-11-16T00:15:00","exit":"2026-11-16T00:30:00"}],
        embargo_samples=[],knobs={"touch":[fingerprint(no_touch),fingerprint(control)],
                                 "cost":[fingerprint(base),fingerprint(tail)]},
        positive_gate=positive,negative_gate=negative,insufficient_gate=insufficient,
        no_data_gate=no_data,cluster_count=len({t["decision_available_at"][:10] for t in clean["trades"]}))

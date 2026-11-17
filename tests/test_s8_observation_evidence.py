"""S8 observation/model provenance while SB-07 and trading policy stay unchanged."""
from datetime import datetime, timezone
import json

import pytest

from strategies import s08_ml_ensemble as mod
from strategies.base_strategy import MissingStrategyInput
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg=dict(min_score=.45,sl_atr_mult=1.5,tp_rr_ratio=2.,min_confidence=.58,
        bitnet_weight=.4,feature_weight=.6,rsi_weight=.2,momentum_weight=.25,
        macd_weight=.2,volume_weight=.15,trend_weight=.2,conf_base=.5,conf_scale=.5,
        volume_score_scale=2.,macd_atr_scale=.1,rsi_vote_buy=45.,rsi_vote_sell=55.)
    s=mod.S08MLEnsemble("XAUUSD","M15",config=cfg)
    monkeypatch.setattr(s,"_get_lot_size",lambda _: .01)
    monkeypatch.setattr(s,"_calc_sl_inr",lambda *a:1.)
    monkeypatch.setattr(s,"_calc_tp_inr",lambda *a:2.)
    monkeypatch.setattr(mod,"_BITNET_AVAILABLE",False)
    f=dict(atr_relative=.001,rsi_14=25.,momentum_score=.9,macd_hist_z=.5,macd_hist_raw=-.1,
        volume_ratio=2.,ma_slope_z=1.,trend_bias=1.,body_ratio=.5,
        retest_depth=.2,disp_strength=.7,candles_since_sweep=3.,double_sweep=0.)
    c=dict(close=2600.,timestamp="2026-07-30T10:00:00Z")
    return s,f,c


def audit(r):
    out=OrchestratorResult(signal=r.signal,confidence=r.confidence,score=r.score,
        active_count=1,signal_count=int(r.is_actionable()),agree_count=int(r.is_actionable()),
        agreement_ratio=float(r.is_actionable()),top_result=r if r.is_actionable() else None,
        all_results=[r],pair=r.pair,timeframe=r.timeframe,elapsed_ms=0.)
    return _build_audit_record(out)["strategies"]["S8"]


@pytest.mark.parametrize("stamp,expected",[
    ("2026-07-30T10:00:00Z","2026-07-30T10:00:00+00:00"),
    ("2026-07-30T15:30:00+05:30","2026-07-30T10:00:00+00:00"),
    (datetime(2026,7,30,10),"2026-07-30T10:00:00+00:00"),
    (datetime(2026,7,30,10,tzinfo=timezone.utc),"2026-07-30T10:00:00+00:00"),
    (None,""),("invalid","")])
def test_candle_key_or_absence(setup,stamp,expected):
    s,f,c=setup
    r=s.compute(f,{**c,"timestamp":stamp})
    assert r.signal=="BUY" and r.ts==expected and r.reason==""


def test_missing_time_preserves_eligibility(setup):
    s,f,c=setup;c.pop("timestamp")
    assert s.compute(f,c).ts==""


@pytest.mark.parametrize("cause,reason",[
    ("price","INVALID_PRICE_OR_ATR"),("score","SCORE_BELOW_MINIMUM"),
    ("vote","NO_DIRECTIONAL_VOTE"),("confidence","CONFIDENCE_BELOW_MINIMUM"),
    ("sizing","SIZING_REJECTED")])
def test_all_explicit_vetoes_survive_saved_evidence(setup,monkeypatch,cause,reason):
    s,f,c=setup
    if cause=="price":c["close"]=0.
    elif cause=="score":s._cfg_s8={**s._cfg_s8,"min_score":1.}
    elif cause=="vote":
        f.update(trend_bias=0.,rsi_14=50.,momentum_score=0.,macd_hist_z=0.)
        s._cfg_s8={**s._cfg_s8,"min_score":.3}
    elif cause=="confidence":s._cfg_s8={**s._cfg_s8,"min_confidence":1.}
    else:monkeypatch.setattr(s,"_get_lot_size",lambda _:0.)
    r=s.compute(f,c)
    assert r.signal=="NO_TRADE" and r.reason==reason
    assert r.ts=="2026-07-30T10:00:00+00:00"
    restored=StrategyResult.from_dict(json.loads(r.to_json()))
    assert restored.reason==reason and restored.score_evidence==r.score_evidence
    assert audit(r)["score_evidence"]==r.score_evidence
    assert audit(r)["reason"]==reason and audit(r)["ts"]==r.ts
    if cause=="price":
        assert r.score_evidence["model_status"]=="not_attempted"
        assert r.score_evidence["effective_weights"] is None
    if cause in ("price","score"):assert r.score_evidence["votes"] is None


def test_import_unavailable_records_full_feature_weight(setup):
    s,f,c=setup;r=s.compute(f,c);e=r.score_evidence
    assert (r.score,r.confidence)==pytest.approx((.875,.9375))
    assert e["model_status"]=="import_unavailable" and not e["model_attempted"]
    assert e["model_score"] is None and e["model_error_type"] is None
    assert e["configured_weights"]=={"bitnet":.4,"feature":.6}
    assert e["effective_weights"]=={"bitnet":0.,"feature":1.}
    assert e["votes"]=={"trend":1,"rsi":1,"macd_hist_z":1,"momentum":1}


@pytest.mark.parametrize("raw",[.8,{"score":.8}])
def test_success_packet_blend_and_saved_evidence(setup,monkeypatch,raw):
    s,f,c=setup;seen=[]
    monkeypatch.setattr(mod,"_BITNET_AVAILABLE",True)
    monkeypatch.setattr(mod,"_bitnet_score",lambda packet:seen.append(packet) or raw)
    r=s.compute(f,c);e=r.score_evidence
    assert seen==[dict(body_ratio=.5,retest_depth=.2,disp_strength=.7,atr_relative=.001,
        candles_since_sweep=3,double_sweep=0.)]
    assert e["model_status"]=="succeeded" and e["model_attempted"]
    assert (e["feature_score"],e["model_score"],r.score,r.confidence)==pytest.approx((.875,.8,.845,.9225))
    assert e["effective_weights"]==e["configured_weights"]
    assert e["ensemble_score"]==r.score and e["fallback_stage"] is None
    assert StrategyResult.from_dict(json.loads(r.to_json())).score_evidence==e
    assert audit(r)["score_evidence"]==e


@pytest.mark.parametrize("stage,error",[("input_projection","MissingStrategyInput"),
    ("inference","RuntimeError"),("score_decode","KeyError")])
def test_fallback_stage_and_actual_attempt_survive(setup,monkeypatch,stage,error):
    s,f,c=setup;seen=[]
    monkeypatch.setattr(mod,"_BITNET_AVAILABLE",True)
    def fail(packet):
        seen.append(packet)
        if stage=="inference":raise RuntimeError("controlled failure")
        return {}
    monkeypatch.setattr(mod,"_bitnet_score",fail)
    if stage=="input_projection":f.pop("body_ratio")
    r=s.compute(f,c);e=r.score_evidence
    assert r.signal=="BUY" and r.reason=="" and r.score==pytest.approx(.875)
    assert e["model_status"]=="fallback_error" and e["fallback_stage"]==stage
    assert e["model_error_type"]==error
    assert e["model_attempted"]==(stage!="input_projection")==bool(seen)
    assert e["model_score"] is None and e["effective_weights"]=={"bitnet":0.,"feature":1.}
    assert audit(r)["score_evidence"]==e


def test_legacy_record_and_independent_empty_defaults(setup):
    s,f,c=setup;r=s.compute(f,c)
    old=r.to_dict();old.pop("score_evidence");old.pop("reason")
    a=StrategyResult.from_dict(old);b=StrategyResult.from_dict(old)
    assert a.score_evidence=={} and a.reason==""
    assert "score_evidence" not in audit(a)
    a.score_evidence["diagnostic"]=True
    assert b.score_evidence=={}
    assert a.is_actionable()==b.is_actionable() and a.validate() and b.validate()


@pytest.mark.parametrize("trend",[1.,-1.])
def test_buy_sell_geometry_and_labels_preserved(setup,trend):
    s,f,c=setup
    if trend<0:f.update(trend_bias=-1.,rsi_14=75.,momentum_score=-.9,macd_hist_z=-.5)
    r=s.compute(f,c)
    assert r.signal==("BUY" if trend>0 else "SELL")
    assert (r.entry,r.sl,r.tp)==pytest.approx((2600.,2596.1,2607.8) if trend>0 else (2600.,2603.9,2592.2))
    assert (r.score,r.confidence)==pytest.approx((.875,.9375))
    assert r.intent=="BREAKOUT" and r.regime=="TRENDING"


def test_countertrend_vote_does_not_prove_breakout(setup):
    s,f,c=setup;f.update(trend_bias=1.,rsi_14=50.,momentum_score=-.9,macd_hist_z=-.5,break_of_structure=0.)
    r=s.compute(f,c)
    assert (r.signal,r.intent,r.regime)==("SELL","BREAKOUT","TRENDING")
    assert r.score==pytest.approx(.775)
    assert r.score_evidence["votes"]=={"trend":1,"rsi":0,"macd_hist_z":-1,"momentum":-1}


def test_z_representation_atr_dependence_and_abstentions_preserved(setup):
    s,f,c=setup
    f.update(rsi_14=50.,momentum_score=0.,trend_bias=0.,macd_hist_raw=.1,
        macd_hist_z=-.001,volume_ratio=0.,ma_slope_z=0.)
    assert s._vote_signal(f)=="SELL"
    assert s._feature_score(f,.001,s._cfg_s8)==pytest.approx(.2)
    assert s._feature_score(f,.1,s._cfg_s8)==pytest.approx(.019933598925)
    assert s._vote_signal({**f,"macd_hist_raw":-99.})=="SELL"
    assert s._vote_signal({**f,"macd_hist_z":0.,"trend_bias":1.})=="BUY"
    assert s._vote_signal({**f,"trend_bias":1.}) is None


def test_score_threshold_equality_and_existing_numeric_failure_policy(setup):
    s,f,c=setup
    s._cfg_s8={**s._cfg_s8,"min_score":.875}
    assert s.compute(f,c).signal=="BUY"
    f.pop("momentum_score")
    with pytest.raises(MissingStrategyInput):s.compute(f,c)


def test_score_gate_still_precedes_voting(setup):
    s,f,c=setup
    f.update(trend_bias=0.,rsi_14=50.,momentum_score=0.,macd_hist_z=0.)
    r=s.compute(f,c)
    assert r.reason=="SCORE_BELOW_MINIMUM" and r.score_evidence["votes"] is None

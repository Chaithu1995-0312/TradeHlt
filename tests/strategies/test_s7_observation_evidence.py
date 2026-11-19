"""S7 observation evidence and finite guards; unresolved score/BOS policy preserved."""
from datetime import datetime, timezone

import pytest

from features.strategy_context import ZONE_KINDS
from strategies.base_strategy import MissingStrategyInput
from strategies.s07_news_sentiment import S07NewsSentiment
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg=dict(news_volatility_ratio=2.0,max_spread_pct=0.0005,zone_proximity_min=0.55,
             sl_atr_mult=1.5,tp_rr_ratio=1.5,min_confidence=0.55,base_confidence=0.55,
             trend_strength_min=0.7,trend_step=0.15,momentum_min=0.3,momentum_step=0.1,
             bos_step=0.1,volume_ratio_min=1.2,volume_step=0.05)
    s=S07NewsSentiment("XAUUSD","M15",config=cfg)
    monkeypatch.setattr(s,"_get_lot_size",lambda *a: 0.01)
    monkeypatch.setattr(s,"_calc_sl_inr",lambda *args:1.0)
    monkeypatch.setattr(s,"_calc_tp_inr",lambda *args:1.5)
    f=dict(volatility_ratio=1.,spread_pct=.0002,trend_bias=1.,ma_slope_z=0.,
           momentum_score=0.,break_of_structure=0.,volume_ratio=1.,atr_relative=5/2600.)
    f.update({f"{k}_zone_side":0. for k in ZONE_KINDS})
    f.update(fvg_zone_side=1.,fvg_zone_low=2595.,fvg_zone_high=2600.5)
    c=dict(close=2600.,timestamp="2026-07-30T10:00:00Z")
    return s,f,c


@pytest.mark.parametrize("stamp,expected",[
    ("2026-07-30T10:00:00Z","2026-07-30T10:00:00+00:00"),
    ("2026-07-30T15:30:00+05:30","2026-07-30T10:00:00+00:00"),
    (datetime(2026,7,30,10),"2026-07-30T10:00:00+00:00"),
    (datetime(2026,7,30,10,tzinfo=timezone.utc),"2026-07-30T10:00:00+00:00"),
    (None,""),("invalid","")])
def test_candle_key_or_explicit_absence(setup,stamp,expected):
    s,f,c=setup
    r=s.compute(f,{**c,"timestamp":stamp})
    assert r.signal=="BUY" and r.ts==expected and r.reason==""


def test_missing_time_keeps_eligibility(setup):
    s,f,c=setup
    c.pop("timestamp")
    assert s.compute(f,c).ts==""


@pytest.mark.parametrize("cause,reason",[
    ("spread_missing","MISSING_SPREAD"),
    ("spread_nan","NONFINITE_SPREAD"),
    ("vol_nan","NONFINITE_VOLATILITY_RATIO"),
    ("vol","VOLATILITY_AT_OR_ABOVE_MAXIMUM"),
    ("spread","SPREAD_ABOVE_MAXIMUM"),
    ("trend","NO_DIRECTIONAL_TREND"),
    ("context","ZONE_PROXIMITY_UNAVAILABLE"),
    ("proximity","ZONE_PROXIMITY_BELOW_MINIMUM"),
    ("confidence","CONFIDENCE_BELOW_MINIMUM"),
    ("price","INVALID_PRICE_OR_ATR"),
    ("sizing","SIZING_REJECTED")])
def test_veto_evidence_survives_json_and_audit(setup,monkeypatch,cause,reason):
    s,f,c=setup
    if cause=="spread_missing":f.pop("spread_pct")
    elif cause=="spread_nan":f["spread_pct"]=float("nan")
    elif cause=="vol_nan":f["volatility_ratio"]=float("nan")
    elif cause=="vol":f["volatility_ratio"]=2.
    elif cause=="spread":f["spread_pct"]=.0006
    elif cause=="trend":f["trend_bias"]=0.
    elif cause=="context":f.pop("order_block_zone_side")
    elif cause=="proximity":f["fvg_zone_side"]=0.
    elif cause=="confidence":s._cfg_s7={**s._cfg_s7,"min_confidence":.9}
    elif cause=="price":
        c["close"]=0.
        monkeypatch.setattr("features.strategy_context.zone_proximity",lambda *args:1.)
    else:monkeypatch.setattr(s,"_get_lot_size",lambda *a: 0.)
    if cause == "vol_nan":
        # Strict measured inputs fail before an observation can be constructed. Spread is
        # an explicitly observed optional field and retains its separate NO_TRADE guard.
        with pytest.raises(MissingStrategyInput, match="volatility_ratio: nonfinite"):
            s.compute(f,c)
        return
    r=s.compute(f,c)
    assert r.signal=="NO_TRADE" and r.reason==reason
    assert r.ts=="2026-07-30T10:00:00+00:00"
    restored=StrategyResult.from_dict(r.to_dict())
    assert restored.reason==reason and restored.ts==r.ts
    out=OrchestratorResult(signal="NO_TRADE",confidence=0.,score=0.,active_count=1,
        signal_count=0,agree_count=0,agreement_ratio=0.,top_result=None,all_results=[r],
        pair="XAUUSD",timeframe="M15",elapsed_ms=0.)
    evidence=_build_audit_record(out)["strategies"]["S7"]
    assert evidence["reason"]==reason and evidence["ts"]==r.ts


@pytest.mark.parametrize("key,reason",[("spread_pct","NONFINITE_SPREAD"),
                                       ("volatility_ratio","NONFINITE_VOLATILITY_RATIO")])
@pytest.mark.parametrize("value",[float("nan"),float("inf"),float("-inf")])
def test_nonfinite_guard_observations_reject(setup,key,reason,value):
    s,f,c=setup
    if key == "volatility_ratio":
        with pytest.raises(MissingStrategyInput, match="volatility_ratio: nonfinite"):
            s.compute({**f,key:value},c)
        return
    assert s.compute({**f,key:value},c).reason==reason


def test_finite_guard_and_proximity_boundaries(setup,monkeypatch):
    s,f,c=setup
    monkeypatch.setattr("features.strategy_context.zone_proximity",lambda *args:.55)
    assert s.compute({**f,"spread_pct":.0005,"volatility_ratio":1.999},c).signal=="BUY"
    assert s.compute({**f,"volatility_ratio":2.},c).signal=="NO_TRADE"
    monkeypatch.setattr("features.strategy_context.zone_proximity",lambda *args:.549)
    assert s.compute(f,c).reason=="ZONE_PROXIMITY_BELOW_MINIMUM"


@pytest.mark.parametrize("trend,side,sl,tp",[(1.,1.,2592.5,2611.25),(-1.,-1.,2607.5,2588.75)])
def test_directional_zone_and_unchanged_geometry(setup,trend,side,sl,tp):
    s,f,c=setup
    r=s.compute({**f,"trend_bias":trend,"fvg_zone_side":side},c)
    assert r.signal==("BUY" if trend>0 else "SELL")
    assert (r.entry,r.sl,r.tp,r.score,r.confidence)==(2600.,sl,tp,1.,.55)
    assert s.compute({**f,"trend_bias":trend,"fvg_zone_side":-side},c).signal=="NO_TRADE"


@pytest.mark.parametrize("bos",[-1.,1.])
def test_unsigned_bos_bonus_preserved(setup,bos):
    s,f,c=setup
    r=s.compute({**f,"break_of_structure":bos},c)
    assert r.signal=="BUY" and r.confidence==pytest.approx(.65)


@pytest.mark.parametrize("strength,score",[(-1.,1.),(0.,1.),(.000001,.000001),(.8,.8),(2.,1.)])
def test_unresolved_score_policy_preserved(setup,strength,score):
    s,f,c=setup
    assert s.compute({**f,"ma_slope_z":strength},c).score==pytest.approx(score)


def test_strict_numeric_absence_still_raises(setup):
    s,f,c=setup
    f.pop("volatility_ratio")
    with pytest.raises(MissingStrategyInput):s.compute(f,c)


def test_guard_stays_local_to_s7_and_signal_is_repeatable(setup):
    s,f,c=setup
    assert s.compute({**f,"volatility_ratio":2.},c).signal=="NO_TRADE"
    a=s.compute(f,c)
    b=s.compute(f,c)
    assert a.signal==b.signal=="BUY" and a.to_dict()==b.to_dict()

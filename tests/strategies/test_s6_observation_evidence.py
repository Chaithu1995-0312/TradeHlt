"""S6 output evidence with raw-MACD, zero handling and pre-guard state preserved."""
from datetime import datetime, timezone, timedelta

import pytest

from strategies.base_strategy import MissingStrategyInput
from strategies.s06_scalping import S06Scalping
from strategies.strategy_orchestrator import OrchestratorResult, _build_audit_record
from strategies.strategy_result import StrategyResult


@pytest.fixture
def setup(monkeypatch):
    cfg=dict(macd_hist_min=0.00002,momentum_min=0.3,sl_atr_mult=0.5,tp_rr_ratio=1.5,
             min_confidence=0.55,session_hours_start=7,session_hours_end=17,
             max_spread_pct=0.0003,max_volatility_ratio=2.0,base_confidence=0.55,
             cross_step=0.15,body_ratio_min=0.6,body_step=0.1,volume_ratio_min=1.1,
             volume_step=0.05,score_scale=5.0)
    strategy=S06Scalping("XAUUSD","M15",config=cfg)
    monkeypatch.setattr(strategy,"_get_lot_size",lambda *a: 0.01)
    monkeypatch.setattr(strategy,"_calc_sl_inr",lambda *args:1.0)
    monkeypatch.setattr(strategy,"_calc_tp_inr",lambda *args:1.5)
    features=dict(macd_hist_raw=0.001,macd_hist_z=-99.0,momentum_score=0.9,
                  hour_of_day=10.0,spread_pct=0.0001,volatility_ratio=1.0,
                  body_ratio=0.3,volume_ratio=1.0,atr_relative=0.001)
    candle=dict(close=2600.0,timestamp="2026-01-02T10:00:00Z")
    return strategy,features,candle


@pytest.mark.parametrize("timestamp,expected",[
    ("2026-01-02T10:00:00Z","2026-01-02T10:00:00+00:00"),
    ("2026-01-02T15:30:00+05:30","2026-01-02T10:00:00+00:00"),
    (datetime(2026,1,2,10),"2026-01-02T10:00:00+00:00"),
    (datetime(2026,1,2,10,tzinfo=timezone.utc),"2026-01-02T10:00:00+00:00"),
    (None,""),("bad-time","")])
def test_supplied_time_or_explicit_absence(setup,timestamp,expected):
    strategy,features,candle=setup
    result=strategy.compute(features,{**candle,"timestamp":timestamp})
    assert result.signal=="BUY" and result.ts==expected and result.reason==""


def test_missing_time_preserves_first_bar_eligibility(setup):
    strategy,features,candle=setup
    candle.pop("timestamp")
    result=strategy.compute(features,candle)
    assert result.signal=="BUY" and result.ts==""


@pytest.mark.parametrize("cause,reason",[
    ("quote","MISSING_SPREAD"),
    ("hour","OUTSIDE_SESSION_HOURS"),
    ("spread","SPREAD_ABOVE_MAXIMUM"),
    ("volatility","VOLATILITY_ABOVE_MAXIMUM"),
    ("signal","NO_MACD_MOMENTUM_SIGNAL"),
    ("price","INVALID_PRICE_OR_ATR"),
    ("confidence","CONFIDENCE_BELOW_MINIMUM"),
    ("sizing","SIZING_REJECTED")])
def test_explicit_veto_reason_and_time_survive_json_and_saved_audit(setup,monkeypatch,cause,reason):
    strategy,features,candle=setup
    if cause=="quote": features.pop("spread_pct")
    elif cause=="hour": features["hour_of_day"]=6.0
    elif cause=="spread": features["spread_pct"]=0.0004
    elif cause=="volatility": features["volatility_ratio"]=3.0
    elif cause=="signal": features["momentum_score"]=0.0
    elif cause=="price": candle["close"]=0.0
    elif cause=="confidence": strategy._cfg_s6={**strategy._cfg_s6,"min_confidence":1.0}
    else: monkeypatch.setattr(strategy,"_get_lot_size",lambda *a: 0.0)
    result=strategy.compute(features,candle)
    assert result.signal=="NO_TRADE" and result.reason==reason
    assert result.ts=="2026-01-02T10:00:00+00:00"
    assert list(strategy._macd_buf)==[0.001]  # Existing pre-guard observation is retained.
    restored=StrategyResult.from_dict(result.to_dict())
    assert (restored.ts,restored.reason)==(result.ts,reason)
    assert reason in result.to_json()
    aggregate=OrchestratorResult(signal="NO_TRADE",confidence=0.0,score=0.0,
        active_count=1,signal_count=0,agree_count=0,agreement_ratio=0.0,
        top_result=None,all_results=[result],pair="XAUUSD",timeframe="M15",elapsed_ms=0.0)
    audit=_build_audit_record(aggregate)["strategies"]["S6"]
    assert (audit["ts"],audit["reason"])==(result.ts,reason)


def test_first_bar_no_cross_and_buy_geometry_are_retained(setup):
    strategy,features,candle=setup
    result=strategy.compute(features,candle)
    assert result.signal=="BUY" and not strategy._detect_cross()
    assert result.confidence==0.55 and result.score==1.0
    assert (result.entry,result.sl,result.tp)==pytest.approx((2600.0,2598.7,2601.95))


def test_sell_uses_raw_histogram_not_z_score_and_retains_geometry(setup):
    strategy,features,candle=setup
    features.update(macd_hist_raw=-0.001,macd_hist_z=99.0,momentum_score=-0.9)
    result=strategy.compute(features,candle)
    assert result.signal=="SELL"
    assert result.confidence==0.55 and result.score==1.0
    assert (result.entry,result.sl,result.tp)==pytest.approx((2600.0,2601.3,2598.05))


@pytest.mark.parametrize("hour",[7.0,17.0])
def test_quality_limit_equality_and_whole_end_hour_are_admitted(setup,hour):
    strategy,features,candle=setup
    features.update(hour_of_day=hour,spread_pct=0.0003,volatility_ratio=2.0)
    candle["timestamp"]=f"2026-01-02T{int(hour):02d}:45:00Z"
    assert strategy.compute(features,candle).signal=="BUY"


@pytest.mark.parametrize("field,value",[("macd_hist_raw",0.00002),("momentum_score",0.3)])
def test_directional_thresholds_remain_strict(setup,field,value):
    strategy,features,candle=setup
    features[field]=value
    assert strategy.compute(features,candle).reason=="NO_MACD_MOMENTUM_SIGNAL"


@pytest.mark.parametrize("values,signal,confidence",[
    ([-0.001,0.001],"BUY",0.70),
    ([-0.001,0.0,0.001],"BUY",0.55),
    ([0.001,0.0,-0.001],"SELL",0.70)])
def test_zero_cross_convention_is_preserved(setup,values,signal,confidence):
    strategy,features,candle=setup
    for i,value in enumerate(values):
        ts=datetime(2026,1,2,10,tzinfo=timezone.utc)+timedelta(minutes=15*i)
        result=strategy.compute({**features,"macd_hist_raw":value,
            "momentum_score":0.9 if value>=0 else -0.9},{**candle,"timestamp":ts})
    assert result.signal==signal and result.confidence==pytest.approx(confidence)


@pytest.mark.parametrize("cause",["quote","hour","spread","volatility"])
def test_quality_rejected_prior_bar_still_supplies_cross_state(setup,cause):
    strategy,features,candle=setup
    prior={**features,"macd_hist_raw":-0.001,"momentum_score":-0.9}
    first_time="2026-01-02T10:00:00Z"; next_time="2026-01-02T10:15:00Z"
    if cause=="quote": prior.pop("spread_pct")
    elif cause=="hour":
        prior["hour_of_day"]=6.0; features["hour_of_day"]=7.0
        first_time="2026-01-02T06:45:00Z"; next_time="2026-01-02T07:00:00Z"
    elif cause=="spread": prior["spread_pct"]=0.0004
    else: prior["volatility_ratio"]=3.0
    assert strategy.compute(prior,{**candle,"timestamp":first_time}).signal=="NO_TRADE"
    result=strategy.compute(features,{**candle,"timestamp":next_time})
    assert result.signal=="BUY" and result.confidence==pytest.approx(0.70)
    assert list(strategy._macd_buf)==[-0.001,0.001]


def test_gap_clears_cross_bonus_without_becoming_entry_veto(setup):
    strategy,features,candle=setup
    strategy.compute({**features,"macd_hist_raw":-0.001,"momentum_score":-0.9},candle)
    result=strategy.compute(features,{**candle,"timestamp":"2026-01-02T11:00:00Z"})
    assert result.signal=="BUY" and result.confidence==0.55
    assert list(strategy._macd_buf)==[0.001]


def test_body_and_volume_bonuses_and_continuous_raw_score_are_retained(setup):
    strategy,features,candle=setup
    features.update(body_ratio=0.8,volume_ratio=1.5,macd_hist_raw=0.00006)
    result=strategy.compute(features,candle)
    assert result.confidence==pytest.approx(0.70)
    assert result.score==pytest.approx(0.60)


def test_missing_raw_input_keeps_exception_and_no_observation_semantics(setup):
    strategy,features,candle=setup
    features.pop("macd_hist_raw")
    with pytest.raises(MissingStrategyInput,match="macd_hist_raw"):
        strategy.compute(features,candle)
    assert not strategy._macd_buf and not strategy._macd_ts

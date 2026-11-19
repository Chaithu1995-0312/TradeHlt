"""Adversarial parity, split isolation and canonical M5/W1 delegation."""
import numpy as np
import pandas as pd
import pytest
from datetime import datetime, timedelta
from config_layer.crt_engine_v2 import Candle
from features.calendar_periods import aggregate_calendar
from research.resample import resample
from execution.primitives.contracts import Signal
from research.oracle.labeler import Bar
from execution.primitives.forward_walk import forward_walk
from research.number_validation.experiment import locate_first_exit, walk_selected, ADVERSE, independent_atr
from features.feature_pipeline import FeaturePipeline
import json
from pathlib import Path

@pytest.mark.parametrize("direction",["long","short"])
def test_locator_and_replay_match_full_canonical_walk(direction):
    rng=np.random.default_rng(194)
    values=rng.normal(100,2,(80,3))
    bars=[Bar(open=float(x[0]),high=float(max(x)),low=float(min(x)),close=float(x[1]),index=i)
          for i,x in enumerate(values)]
    high=np.array([b.high for b in bars]);low=np.array([b.low for b in bars])
    for end in (1,7,40,80):
        entries=np.arange(end)
        stop=np.full(end,98 if direction=="long" else 102,dtype=float)
        target=np.full(end,104 if direction=="long" else 96,dtype=float)
        hits=locate_first_exit(high,low,entries,stop,target,end,direction)
        for i in entries:
            signal=Signal("BTCUSD",datetime(2026,1,1),int(i),direction,100,1,2,2)
            actual=forward_walk(signal,bars[i+1:end],max_forward=end-i-1,adverse_fill=ADVERSE)
            status,gross,duration=walk_selected(signal,bars,int(hits[i]),end)
            assert duration==actual.duration_candles
            if actual.outcome=="TIMEOUT":
                assert status=="CENSORED" and gross is None and hits[i]==-1
            else:
                assert status==actual.outcome and gross==actual.rr_achieved

@pytest.mark.parametrize("direction,open_,high,low",[
    ("long",90,108,88),("short",110,112,92)])
def test_gap_and_same_bar_competing_touches_keep_stop_first(direction,open_,high,low):
    bars=[Bar(open=100,high=100,low=100,close=100,index=0),
          Bar(open=open_,high=high,low=low,close=100,index=1)]
    sign=1 if direction=="long" else -1
    stop=np.array([98 if sign==1 else 102.])
    target=np.array([104 if sign==1 else 96.])
    hit=locate_first_exit(np.array([b.high for b in bars]),np.array([b.low for b in bars]),
        [0],stop,target,2,direction)
    signal=Signal("BTCUSD",datetime(2026,1,1),0,direction,100,1,2,2)
    status,gross,_=walk_selected(signal,bars,int(hit[0]),2)
    assert status=="SL_HIT" and gross==-5

def test_split_boundary_excludes_a_later_hit():
    high=np.array([100,101,120]);low=np.array([100,99,80])
    result=locate_first_exit(high,low,[0],np.array([98]),np.array([104]),2,"long")
    assert result.tolist()==[-1]

def test_m1_to_m5_is_canonical_and_drops_tail():
    start=datetime(2026,1,5)
    bars=[Candle(timestamp=start+timedelta(minutes=i),open=100,high=102,low=98,
                 close=101,volume=1,index=i) for i in range(16)]
    result=resample(bars,"M5")
    assert len(result)==3 and [b.volume for b in result]==[5,5,5]
    assert result[0].timestamp==start

def test_w1_delegates_exactly_to_existing_calendar_aggregation():
    start=datetime(2026,1,5)
    bars=[Candle(timestamp=start+timedelta(days=i),open=100,high=102,low=98,
                 close=101,volume=1,index=i) for i in range(23)]
    assert resample(bars,"W1")==aggregate_calendar(bars,"W1")

def test_atr_independent_recompute_respects_absent_prior_close():
    frame=pd.DataFrame({"timestamp":pd.date_range("2026-01-01",periods=30,freq="15min"),
                       "open":100.,"high":102.,"low":98.,"close":101.,"volume":1.})
    frame.attrs["instrument"]="BTCUSD"   # same tag data_layer.load_pool sets; FeaturePipeline needs it for the D1 grid
    root=Path(__file__).resolve().parents[2]
    active=(root/"configs/production/ACTIVE_VERSION").read_text().strip()
    cfg=json.loads((root/"configs/production"/(active+".json")).read_text(encoding="utf-8"))["feature_pipeline"]
    pipe=FeaturePipeline(frame,cfg=cfg,timeframe="M15")
    pipe.compute_indicators()
    report=independent_atr(frame,cfg["atr_period"],pipe.df.atr_14_raw.to_numpy())
    assert report["status"]=="PASS"
    assert report["n_compared"]==30-cfg["atr_period"]


def test_explicit_snapshot_preserves_values_and_avoids_loader_copy(monkeypatch):
    from features.formula_registry import load_ontology
    from research.number_validation.producers import produce_moments, produce_eventual_null
    import features.registry.research_registry as registry
    snapshot=load_ontology()
    values=np.sin(np.arange(300))+np.arange(300)*0.1
    expected=produce_moments(values,280,timeframe="M1",clock_id="mt5_icmarkets_xau")
    expected_null=produce_eventual_null(expected,stop_distance=2,target_distance=4,direction="long")
    def forbidden():
        raise AssertionError("snapshot dispatch reloaded ontology")
    monkeypatch.setattr(registry,"load_ontology",forbidden)
    actual=produce_moments(values,280,timeframe="M1",clock_id="mt5_icmarkets_xau",ontology=snapshot)
    actual_null=produce_eventual_null(actual,stop_distance=2,target_distance=4,direction="long",ontology=snapshot)
    assert actual==expected and actual_null==expected_null

def test_invalid_snapshot_is_rejected():
    from features.formula_registry import load_ontology
    from research.number_validation.producers import produce_moments
    snapshot=load_ontology()
    snapshot["regimes"]["trailing_price_change_moments"]["id"]="INVALID"
    with pytest.raises(ValueError,match="invalid research ontology snapshot"):
        produce_moments(np.arange(300),280,timeframe="M1",clock_id="mt5_icmarkets_xau",ontology=snapshot)


def test_canonical_geometry_accessor_keeps_actual_atr_encoding():
    from execution.primitives.forward_walk import signal_geometry
    signal=Signal("BTCUSD",datetime(2026,1,1),0,"long",100,0.5,1.5,4)
    assert signal.atr==4
    assert signal_geometry(signal)==(2,6,98,106)
    bars=[Bar(open=100,high=100,low=100,close=100,index=0),
          Bar(open=100,high=108,low=99,close=105,index=1)]
    hit=locate_first_exit(np.array([b.high for b in bars]),np.array([b.low for b in bars]),
        [0],np.array([98]),np.array([106]),2,"long")
    assert walk_selected(signal,bars,int(hit[0]),2)[:2]==("TP_HIT",3.0)

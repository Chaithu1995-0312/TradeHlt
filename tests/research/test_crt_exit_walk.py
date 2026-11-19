"""Exit conformance: actual engine process vs opt-in CPU walk, gross ledger basis."""
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone

import pytest

from config_layer.crt_engine_v2 import Candle, CRTState, Direction, Trade
from execution.primitives.crt_exit_walk import CRTExitPolicy
from execution.primitives.multi_tp_walk import multi_tp_walk
from tests.helpers.crt_config import crt_config_for_test, crt_engine_for_test

ORIGIN = datetime(2026, 1, 1, tzinfo=timezone.utc)
# These are synthetic paths, not market entries or feature-math derivations.
CASES = [
 ("sl_first", [(100,104,94,100)], [(100,106,96,100)], None, None, "after_resting_fills", "STOPPED", 95,105),
 ("tp1_tp2", [(100,103,99,102),(102,105,101.5,104)], [(100,101,97,98),(98,98.5,95,96)], None,None,"after_resting_fills","TP1_TP2",103,97),
 ("runner_stop",[(100,103,99,102),(102,102,100,101)],[(100,101,97,98),(98,100,98,99)],None,None,"after_resting_fills","TP1_BE_STOP",101.5,98.5),
 ("structural",[(100,101,99,100.5)],[(100,101,99,99.5)],101,99,"after_resting_fills","STOPPED_STRUCTURAL",100.5,99.5),
 ("tp1_structural",[(100,103,99,100.5)],[(100,101,97,99.5)],101,99,"after_resting_fills","TP1_STRUCTURAL_STOP",101.25,98.75),
 ("absolute",[(100,103,94,100.5)],[(100,106,97,99.5)],101,99,"absolute","STOPPED_STRUCTURAL",100.5,99.5),
 ("resting_priority",[(100,103,94,100.5)],[(100,106,97,99.5)],101,99,"after_resting_fills","STOPPED",95,105),
]


def candle(index, values, offset=0):
    return Candle(timestamp=ORIGIN+timedelta(hours=4*index), open=values[0],
                  high=values[1], low=values[2], close=values[3], volume=100, index=index+offset)


def engine(*, kill=False, precedence="after_resting_fills", ttl=None, intrabar=True,
           mode="approval_bar_close"):
    return crt_engine_for_test(crt_config_for_test(displacement_origin_kill_enabled=kill,
        displacement_origin_kill_precedence=precedence), intrabar_exits=intrabar,
        trade_ttl_candles=ttl, entry_semantics=mode)


def policy(host, *, origin=None, fraction=0.5, partial=True, end=False, offset=0):
    return CRTExitPolicy(host, candle(0,(100,101,99,100),offset),1.0,origin,partial,fraction,end)


def run_case(case, side, *, fraction=0.5):
    name,long_bars,short_bars,long_origin,short_origin,precedence,reason,long_px,short_px=case
    values=long_bars if side=="long" else short_bars
    origin=long_origin if side=="long" else short_origin
    host=engine(kill=origin is not None,precedence=precedence)
    selected=policy(host,origin=origin,fraction=fraction)
    bars=[candle(i,v) for i,v in enumerate(values,1)]
    result=multi_tp_walk(100,side,95 if side=="long" else 105,
        102 if side=="long" else 98,104 if side=="long" else 96,bars,
        entry_index=0,partial_fraction=fraction,crt_policy=selected)
    return result,selected,bars


@pytest.mark.parametrize("side",["long","short"])
@pytest.mark.parametrize("case",CASES,ids=[c[0] for c in CASES])
def test_cpu_exit_matches_actual_engine_process(case,side):
    from runtime.backtest_v2 import _resolve_exit
    result,selected,bars=run_case(case,side)
    assert result.status=="CLOSED"
    assert result.outcome.outcome==case[6]
    assert result.outcome.exit_price==pytest.approx(case[7] if side=="long" else case[8])
    # Full process_candle supplies an independent orchestration route to the shared step.
    host=deepcopy(selected.engine.config)
    live=crt_engine_for_test(host,intrabar_exits=True,entry_semantics="approval_bar_close")
    trade=Trade("LIVE",Direction.LONG if side=="long" else Direction.SHORT,
                100,95 if side=="long" else 105,102 if side=="long" else 98,
                104 if side=="long" else 96,status="OPEN",opened_at=ORIGIN,
                displacement_origin=selected.displacement_origin)
    live.state.active_trade=trade
    live.state.current_state=CRTState.EXECUTION
    for c in bars:
        before=trade.status
        action=live.process_candle(deepcopy(c),"clock-flip",bar_features=None)
        if action["action"] not in ("NONE","TRADE_TP1"):
            px,reason=_resolve_exit(action["action"],trade,before,c,True,0.5,
                tp1_filled_this_bar=action.get("tp1_filled_this_bar",False))
            assert px==result.outcome.exit_price
            assert reason==result.outcome.outcome
            assert c.index==result.outcome.duration_candles
            break
    else:
        pytest.fail("actual engine did not close the position")
    assert selected.engine.state.active_trade is None  # control template stayed untouched
    assert result.y_R_net is None and result.cost_r is None


@pytest.mark.parametrize("side",["long","short"])
def test_ttl_defers_to_tp1_then_blends_runner_on_later_deadline(side):
    h=engine(ttl=1)
    values=[(100,103,99,102),(102,103,101.5,102.5)] if side=="long" else [
           (100,101,97,98),(98,98.5,97,97.5)]
    out=multi_tp_walk(100,side,95 if side=="long" else 105,
        102 if side=="long" else 98,104 if side=="long" else 96,
        [candle(i,v,77) for i,v in enumerate(values,1)],entry_index=77,
        crt_policy=policy(h,offset=77))
    assert [r["result"] for r in out.steps]==["TP1","TIMEOUT"]
    assert out.outcome.outcome=="TP1_TIMEOUT"
    assert out.outcome.duration_candles==2
    assert out.outcome.exit_price==pytest.approx(102.25 if side=="long" else 97.75)


@pytest.mark.parametrize("fraction,px",[(0.25,100.875),(0.75,101.625),(0.0,100.5)])
def test_same_bar_partial_uses_declared_ledger_fraction_once(fraction,px):
    result,_,_=run_case(CASES[4],"long",fraction=fraction)
    assert result.outcome.exit_price==px
    assert result.steps[0]["tp1_filled_this_bar"] is True


def test_limit_censors_and_declared_real_feed_end_preserves_the_partial():
    bars=[candle(1,(100,103,99,102))]
    h=engine()
    result=multi_tp_walk(100,"long",95,102,104,bars,entry_index=0,max_forward=1,
                         crt_policy=policy(h))
    assert result.status=="OPEN_AT_LIMIT" and result.outcome is None
    ended=multi_tp_walk(100,"long",95,102,104,bars,entry_index=0,max_forward=1,
                        crt_policy=policy(h,end=True))
    assert ended.status=="CLOSED_AT_FEED_END"
    assert ended.outcome.outcome=="BACKTEST_END" and ended.outcome.exit_price==102


@pytest.mark.parametrize('fraction', [0., .25, .5, .75])
@pytest.mark.parametrize('side,values,expected_by_fraction', [
    ('long', [(100,103,99,102), (102,103,101.6,102.5)], [102.5,102.375,102.25,102.125]),
    ('short', [(100,101,97,98), (98,98.4,97,97.5)], [97.5,97.625,97.75,97.875]),
])
def test_feed_end_prices_only_the_remaining_quantity(side, values, expected_by_fraction, fraction):
    h=engine()
    out=multi_tp_walk(100,side,95 if side=='long' else 105,
        102 if side=='long' else 98,104 if side=='long' else 96,
        [candle(i,v) for i,v in enumerate(values,1)], entry_index=0,
        partial_fraction=fraction,
        crt_policy=policy(h,end=True,fraction=fraction))
    assert out.status=='CLOSED_AT_FEED_END'
    assert out.outcome.exit_price==pytest.approx(expected_by_fraction[[0.,.25,.5,.75].index(fraction)])


def test_wick_or_equality_at_origin_does_not_close():
    h=engine(kill=True)
    result=multi_tp_walk(100,"long",95,102,104,
        [candle(1,(100,101,98,99))],entry_index=0,crt_policy=policy(h,origin=99))
    assert result.status=="OPEN_AT_LIMIT"


def test_close_only_uses_actual_close_and_partial_disabled_ignores_tp1():
    h=engine(intrabar=False)
    out=multi_tp_walk(100,"long",95,102,104,[candle(1,(100,103,94,100))],
                      entry_index=0,crt_policy=policy(h))
    assert out.status=="OPEN_AT_LIMIT"
    # TP2 final (2026-10-29): with the engine's partial off a TP1 touch is not an event.
    # (Previously "partial disabled" closed the whole trade at TP1.)
    h=crt_engine_for_test(crt_config_for_test(), intrabar_exits=True,
                          entry_semantics="approval_bar_close", tp1_partial=False)
    out=multi_tp_walk(100,"long",95,102,104,[candle(1,(100,103,99,102))],
                      entry_index=0,crt_policy=policy(h,partial=False))
    assert out.status=="OPEN_AT_LIMIT"
    out=multi_tp_walk(100,"long",95,102,104,[candle(1,(100,103,99,102)),candle(2,(102,104.5,101,104))],
                      entry_index=0,crt_policy=policy(h,partial=False))
    assert out.outcome.outcome=="TP2" and out.outcome.exit_price==104


def test_ledger_partial_differing_from_engine_is_refused():
    with pytest.raises(ValueError, match="tp1_partial"):
        policy(engine(), partial=False)


@pytest.mark.parametrize("mutation",["entry_bar","missing_bar","unordered","bad_ohlc","naive"])
def test_crt_walk_rejects_bad_feed_before_walking(mutation):
    h=engine()
    bars=[candle(1,(100,101,99,100)),candle(2,(100,101,99,100))]
    p=policy(h)
    if mutation=="entry_bar":bars[0]=replace(bars[0],index=0)
    elif mutation=="missing_bar":bars[1]=replace(bars[1],index=3)
    elif mutation=="unordered":bars[1]=replace(bars[1],timestamp=bars[0].timestamp)
    elif mutation=="bad_ohlc":bars[0]=replace(bars[0],low=102)
    elif mutation=="naive":bars[0]=replace(bars[0],timestamp=ORIGIN.replace(tzinfo=None))
    with pytest.raises(ValueError):
        multi_tp_walk(100,"long",95,102,104,bars,entry_index=0,max_forward=1,crt_policy=p)
    assert h.state.active_trade is None


def test_missing_origin_and_unconfirmed_route_are_refused():
    with pytest.raises(ValueError,match="origin"):
        policy(engine(kill=True))
    with pytest.raises(ValueError,match="resting"):
        policy(engine(mode="resting_order"))


def test_incompatible_oracle_policy_never_falls_back():
    with pytest.raises(ValueError,match="matching ledger"):
        multi_tp_walk(100,"long",95,102,104,[],entry_index=0,
                      partial_fraction=0.25,crt_policy=policy(engine()))

@pytest.mark.parametrize("side",["long","short"])
def test_prior_partial_structural_exit_and_ttl_priority(side):
    h=engine(kill=True,ttl=2)
    values=[(100,103.5,99,103.2),(103.2,103.3,101.5,102.5)] if side=="long" else [
        (100,101,96.5,96.8),(96.8,98.5,96.7,97.5)]
    out=multi_tp_walk(100,side,95 if side=="long" else 105,102 if side=="long" else 98,
        104 if side=="long" else 96,[candle(i,v) for i,v in enumerate(values,1)],entry_index=0,
        crt_policy=policy(h,origin=103 if side=="long" else 97))
    assert [s["result"] for s in out.steps]==["TP1","STOPPED_STRUCTURAL"]
    assert out.outcome.exit_price==pytest.approx(102.25 if side=="long" else 97.75)
    assert out.outcome.outcome=="TP1_STRUCTURAL_STOP"
    assert out.steps[-1]["tp1_filled_this_bar"] is False


def test_actual_ttl_closes_only_on_unchanged_bar_and_stops_win():
    values=[candle(1,(100,101,99,100.5)),candle(2,(100.5,101,99,100.5))]
    out=multi_tp_walk(100,"long",95,102,104,values,entry_index=0,crt_policy=policy(engine(ttl=2)))
    assert out.outcome.outcome=="TIMEOUT" and out.outcome.duration_candles==2
    assert out.outcome.exit_price==100.5
    stopped=multi_tp_walk(100,"long",95,102,104,[candle(1,(100,103,94,100))],
        entry_index=0,crt_policy=policy(engine(ttl=1)))
    assert stopped.outcome.outcome=="STOPPED"


def test_journal_sl_floor_is_disclosed_and_gross_R_uses_its_actual_denominator():
    out=multi_tp_walk(100,"long",99.9,102,104,[candle(1,(100,101,99,100))],
        entry_index=0,crt_policy=policy(engine()))
    assert out.ledger_initial_sl==99.8
    assert out.outcome.exit_price==99.9
    assert out.outcome.risk_distance==pytest.approx(0.2)
    assert out.outcome.rr_gross==pytest.approx(-0.5)
    assert out.controls["risk_basis"]=="journal_initial_sl_after_existing_floor"


def test_complete_feed_declaration_cannot_turn_a_research_limit_into_backtest_end():
    bars=[candle(1,(100,101,99,100)),candle(2,(100,101,99,100))]
    out=multi_tp_walk(100,"long",95,102,104,bars,entry_index=0,max_forward=1,
                      crt_policy=policy(engine(),end=True))
    assert out.status=="OPEN_AT_LIMIT" and out.outcome is None
    bars[0]=candle(1,(100,101,94,100))
    closed=multi_tp_walk(100,"long",95,102,104,bars,entry_index=0,max_forward=1,
                         crt_policy=policy(engine(),end=True))
    assert closed.status=="CLOSED" and closed.outcome.outcome=="STOPPED"

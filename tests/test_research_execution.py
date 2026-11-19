import copy
from datetime import datetime, timedelta
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.control_plane import research_execution as execution
from src.research.strategy_execution import execute_frame, make_journal
from features.feature_schema import CANONICAL_FEATURES
from core.position_sizing import AccountRules


def test_execution_trade_chart_uses_recorded_trade_bars_and_refuses_changed_source(tmp_path, monkeypatch):
    import pandas as pd

    path = tmp_path / 'data' / 'XAUUSD_M15.csv'
    path.parent.mkdir()
    path.touch()
    monkeypatch.setattr(execution, 'ROOT', tmp_path)
    execution_id = 'a' * 64
    stamps = pd.date_range('2025-01-02 12:00', periods=4, freq='15min')
    frame = pd.DataFrame({'timestamp': stamps, 'open': 100, 'high': 101, 'low': 99, 'close': 100})
    corpus = SimpleNamespace(sha256=execution._hash(path), clock=SimpleNamespace(clock_id='xau'),
                             frame=lambda **_: frame.copy())
    monkeypatch.setattr('data_ingestion.corpus_store.load', lambda *args, **kwargs: corpus)
    report = {
        'execution_id': execution_id,
        'selection': {'instrument': 'XAUUSD', 'method': 'account_backtest'},
        'source': {'path': 'data/XAUUSD_M15.csv', 'sha256': corpus.sha256, 'timeframe': 'M15',
                   'clock': {'status': 'RESOLVED', 'clock_id': 'xau'}},
        'evaluation': {'timeframe': 'M15', 'start_utc': stamps[1].isoformat(), 'end_utc': stamps[3].isoformat()},
        'trades': [{'trade_id': 'T1', 'entry_price_fill': 100.5, 'bar_time': {
            'timeframe': 'M15', 'clock_id': 'xau',
            'fill_bar': {'bar_open_utc': stamps[1].isoformat()},
            'exit_bar': {'bar_open_utc': stamps[2].isoformat()},
        }}],
    }
    monkeypatch.setattr(execution, 'execution_report', lambda _: {'report': report})

    chart = execution.execution_trade_chart(execution_id, 'T1')
    assert chart['bars'][0]['time'] == chart['entry_bar'] == stamps[1].isoformat()
    assert chart['exit_bar'] == stamps[2].isoformat()
    assert chart['levels']['entry_fill'] == 100.5
    booked = report['trades']
    report['trades'] = []
    window = execution.execution_trade_chart(execution_id, '')
    assert [bar['time'] for bar in window['bars']] == [stamp.isoformat() for stamp in stamps[1:]]
    assert window['trade_id'] == '' and window['entry_bar'] is None and window['levels'] == {}
    report['evaluation']['source_rows'] = 4
    with pytest.raises(ValueError, match='candle count differs'):
        execution.execution_trade_chart(execution_id, '')
    report['evaluation'].pop('source_rows')
    report['trades'] = booked
    with pytest.raises(ValueError, match='does not uniquely identify'):
        execution.execution_trade_chart(execution_id, 'T2')
    path.write_text('changed corpus', encoding='utf-8')
    with pytest.raises(ValueError, match='changed since execution'):
        execution.execution_trade_chart(execution_id, 'T1')


@pytest.fixture
def config():
    root=Path(__file__).resolve().parents[1]
    version=(root/'configs/production/ACTIVE_VERSION').read_text().strip()
    cfg=json.loads((root/'configs/production'/f'{version}.json').read_text(encoding='utf-8'))
    cfg['capital_management']['active_account']='B'
    return cfg


def rows(direction='LONG'):
    data=[]
    for i in range(5):
        row={key:0.0 for key in CANONICAL_FEATURES}
        row.update(timestamp=datetime(2026,3,2,10)+timedelta(minutes=15*i),open=2000.,close=2000.,high=2001.,low=1999.,volume=1000.,atr=5/2000,session=3.)
        data.append(row)
    if direction=='LONG':
        data[1].update(high=2010.,low=1995.)
        data[2].update(high=2021.,low=1995.)
        data[4].update(high=2001.,low=1989.)
    else:
        data[1].update(high=2005.,low=1990.)
        data[2].update(high=2005.,low=1979.)
        data[4].update(high=2011.,low=1999.)
    return data


class Signals:
    def __init__(self,direction='LONG',reject_first=False):
        self.direction=direction;self.calls=0;self.reject_first=reject_first

    def compute(self,features,candle):
        self.calls+=1
        tp=2020. if self.direction=='LONG' else 1980.
        if self.reject_first and self.calls==1:
            tp=2000.1
        return SimpleNamespace(signal='BUY' if self.direction=='LONG' else 'SELL',entry=2000.,sl=1990. if self.direction=='LONG' else 2010.,tp=tp,reason='')


@pytest.mark.parametrize('direction',['LONG','SHORT'])
def test_real_journal_tp2_only_cost_tax_budget_and_no_overlap(config,direction):
    data=rows(direction);strategy=Signals(direction)
    report=execute_frame(data,strategy,make_journal(config,'XAUUSD'),instrument='XAUUSD',direction=direction,timeframe='M15',start=data[0]['timestamp'],ttl=None)
    assert strategy.calls==5  # state advances even while a position is open
    assert report['statistics']['trades']==2
    first,second=report['trades']
    assert first['exit_reason']=='TP2' and first['candle_close']==2  # the intermediate TP1-price bar cannot close it
    assert first['pnl_inr_net']==pytest.approx(first['admission_net_inr'],abs=1e-6)
    # Tax on the year's NET profit (capital_management.tax_basis=net_profit_india_fy): the win is
    # taxed, the later loss in the same financial year credits part of that tax back.
    assert config['capital_management']['tax_basis']=='net_profit_india_fy'
    rate=config['capital_management']['tax_rate_on_profit']
    year_net=first['pnl_inr_pre_tax']+second['pnl_inr_pre_tax']
    assert first['tax_inr']>0 and second['tax_inr']<0
    assert first['tax_inr']+second['tax_inr']==pytest.approx(rate*max(year_net,0.0),abs=1e-6)
    assert second['exit_reason']=='STOPPED'
    assert -second['pnl_inr_net']<=3000.000001  # stop exit fees are inside the fixed budget
    assert second['opened_at']>first['closed_at']
    assert report['account']['compounding'] is False
    assert report['economic_claims_allowed'] is False


@pytest.mark.parametrize('direction,opening,sign',[('LONG',1970.,1),('SHORT',2030.,-1)])
def test_account_backtest_books_gap_open_and_charges_stop_cost_once(config,direction,opening,sign):
    data = rows(direction)[:2]
    data[1].update(open=opening,high=opening+2,low=opening-2,close=opening)
    journal = make_journal(config,'XAUUSD')

    report = execute_frame(
        data,Signals(direction),journal,instrument='XAUUSD',direction=direction,
        timeframe='M15',start=data[0]['timestamp'],ttl=None,
    )

    trade, = report['trades']
    assert trade['exit_reason'] == 'STOPPED'
    assert trade['exit_price_fill'] == pytest.approx(opening - sign * journal.cost_model.exit_leg_price('stop'))
    assert trade['gapped_stop'] is True
    assert trade['fill_model_id'] == 'sem016_adverse'


def test_account_refusal_does_not_block_later_setup(config):
    data=rows();strategy=Signals(reject_first=True)
    report=execute_frame(data,strategy,make_journal(config,'XAUUSD'),instrument='XAUUSD',direction='LONG',timeframe='M15',start=data[0]['timestamp'],ttl=None)
    assert report['counters']['account_rejected']==1
    assert report['trades'][0]['candle_open']==1
    assert report['rejections'][0]['reason']=='net_target_below_min'


def test_exit_checks_raw_bars_even_when_feature_rows_are_missing(config):
    raw=rows();raw[1].update(low=1989.,high=2001.)
    enriched=[dict(raw[0],_research_position=0),dict(raw[2],_research_position=2)]
    report=execute_frame(enriched,Signals(),make_journal(config,'XAUUSD'),instrument='XAUUSD',direction='LONG',timeframe='M15',start=raw[0]['timestamp'],ttl=None,price_rows=raw)
    assert report['trades'][0]['exit_reason']=='STOPPED'
    assert report['trades'][0]['candle_close']==1


def test_missing_inputs_are_visible_and_not_a_successful_zero_trade_study(config):
    class Missing:
        def compute(self,features,candle):
            raise KeyError('required quote missing')
    data=rows()
    report=execute_frame(data,Missing(),make_journal(config,'XAUUSD'),instrument='XAUUSD',direction='LONG',timeframe='M15',start=data[0]['timestamp'],ttl=None)
    assert report['status']=='INCOMPLETE_STRATEGY_INPUTS'
    assert report['statistics']['win_rate_pct'] is None
    assert report['counters']['strategy_errors']==5


def btc_confirmed(config):
    cfg=copy.deepcopy(config);cfg['instrument_specs']['BTCUSDT']['round_trip_cost']['status']='MEASURED'
    return cfg


def test_btc_spot_is_long_only_and_unconfirmed_costs_are_refused(config):
    with pytest.raises(ValueError,match='spot contract'):
        execution.account_context(btc_confirmed(config),'BTCUSDT','SHORT')
    draft=copy.deepcopy(config);draft['instrument_specs']['BTCUSDT']['round_trip_cost']['status']='UNKNOWN'
    with pytest.raises(ValueError,match='UNKNOWN'):
        execution.account_context(draft,'BTCUSDT','LONG')  # unconfirmed fees are never charged
    account=execution.account_context(btc_confirmed(config),'BTCUSDT','LONG')
    assert account['market']=='SPOT' and account['notional_cap_inr']==account['investment_inr']
    assert account['commission_basis']=='FRACTION_OF_PRICE'


@pytest.mark.parametrize('instrument',['BTCUSD','BTCUSDT.P','btcusdt','ETHUSDT'])
def test_unsupported_venue_aliases_are_refused(config,instrument):
    with pytest.raises(ValueError,match='Only instruments with a declared'):
        execution.account_context(config,instrument,'LONG')


def btc_rows():
    data=[]
    for i in range(4):
        row={key:0.0 for key in CANONICAL_FEATURES}
        row.update(timestamp=datetime(2026,3,2,8)+timedelta(hours=4*i),open=100000.,close=100000.,high=100100.,low=99900.,volume=10.,atr=0.01,session=3.)
        data.append(row)
    data[2].update(high=150000.,low=99900.)  # target hit on the bar after entry
    return data


def test_btc_spot_caps_notional_and_charges_fee_on_price(config):
    class Big:
        def compute(self,features,candle):
            return SimpleNamespace(signal='BUY',entry=100000.,sl=95000.,tp=145000.,reason='')
    cfg=btc_confirmed(config);data=btc_rows()
    journal=make_journal(cfg,'BTCUSDT')
    report=execute_frame(data[:3]+data[3:],Big(),journal,instrument='BTCUSDT',direction='LONG',timeframe='H4',start=data[1]['timestamp'],ttl=None)
    rules=execution.account_context(cfg,'BTCUSDT','LONG')
    rate=cfg['capital_management']['usd_to_inr_rate']
    for trade in report['trades']:
        assert trade['entry_price_raw']*trade['position_size']*rate<=rules['investment_inr']+1e-6  # no leverage on spot
    assert report['trades'], 'the capped spot trade must still book'
    # the fee was re-priced at the trade's highest level (0.1% of 145,000)
    assert journal.cost_model.commission==pytest.approx(0.001*145000.)


def test_cost_model_prices_fraction_fees_and_leaves_per_unit_blocks_alone(config):
    from execution.primitives.costs import ComponentCostModel
    btc=dict(config['instrument_specs']['BTCUSDT']['round_trip_cost'])
    with pytest.raises(ValueError,match='reference price'):
        ComponentCostModel.from_spec_block(btc,instrument='BTCUSDT')
    assert ComponentCostModel.from_spec_block(btc,instrument='BTCUSDT',price=60000.).commission==pytest.approx(60.)
    with pytest.raises(ValueError,match='not supported'):
        ComponentCostModel.from_spec_block({**btc,'commission_basis':'PERCENT'},instrument='BTCUSDT',price=1.)
    xau=dict(config['instrument_specs']['XAUUSD']['round_trip_cost'])
    plain=ComponentCostModel.from_spec_block(xau,instrument='XAUUSD')
    assert ComponentCostModel.from_spec_block(xau,instrument='XAUUSD',price=2500.)==plain  # byte-identical per-unit basis


def test_fraction_fee_strategy_sizing_is_priced_at_entry(config):
    from strategies.strategy_orchestrator import _STRATEGY_CLASSES
    strategy=_STRATEGY_CLASSES['S1']('BTCUSDT','M15')
    assert strategy._stop_cost_per_unit() is None  # no price: a share-of-notional fee cannot be priced
    block=config['instrument_specs']['BTCUSDT']['round_trip_cost']
    expected=2*(block['half_spread']+0.001*100000.)+block['entry_slippage']+block['stop_slippage']
    assert strategy._stop_cost_per_unit(100000.)==pytest.approx(expected)  # both legs' fee at the entry price
    # a 5,000 stop on 100,000 BTC is sized and its all-in loss stays inside the stop budget
    lots=strategy._get_lot_size(strategy._sl_pips(100000.,95000.),100000.)
    from config_layer.production_config import get_prod_section  # strategies size from the active account
    budget=AccountRules.from_capital_management(get_prod_section('capital_management'),consumer='test').max_sl_inr
    assert lots>0 and strategy._calc_sl_inr(100000.,95000.,lots)<=budget+1e-6


def test_fraction_fee_needs_a_price(config):
    with pytest.raises(ValueError,match='positive price'):
        execution.priced_specs(config['instrument_specs'],'BTCUSDT',0.0)
    assert execution.priced_specs(config['instrument_specs'],'XAUUSD',0.0) is config['instrument_specs']


def ledger_plan(tmp_path,end,start='2024-01-01T00:00:00',strategy='S2',method='account_backtest',plan_id=None,timeframe='M15'):
    request={'instrument':'XAUUSD','direction':'LONG','strategy_id':strategy,'fm_id':'FM-042','source_run_id':'r','window':'last_500','method':method}
    source={'start_utc':start,'end_utc':end}
    if timeframe is not None:
        source['timeframe']=timeframe
    plan={'request':request,'source':source,'trial_key':execution.trial_key(request,timeframe or 'M15'),
          'plan_id':plan_id or execution._token([start,end,strategy,method,timeframe])}
    folder=tmp_path/plan['plan_id'];folder.mkdir(parents=True,exist_ok=True)
    execution._write(folder/'request.json',plan)
    return plan


def test_holdout_must_start_after_every_touch_and_is_one_shot(tmp_path,monkeypatch):
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    ledger_plan(tmp_path,'2025-06-30T23:45:00Z')
    ledger_plan(tmp_path,'2026-01-01T00:00:00Z',strategy='S9')  # another strategy does not count
    request={'instrument':'XAUUSD','direction':'LONG','strategy_id':'S2','fm_id':'FM-091','source_run_id':'h','window':'full_run','method':'holdout'}
    # the saved run starts in 2024; only the evaluated bars must be untouched
    holdout={'request':request,'trial_key':execution.trial_key(request,'M15'),'plan_id':'f'*64,
             'source':{'start_utc':'2024-05-01T00:00:00','end_utc':'2026-03-01T00:00:00Z','timeframe':'M15'},
             'evaluation_window':{'start_utc':'2025-06-01T00:00:00','end_utc':'2026-03-01T00:00:00','bars':500}}
    with pytest.raises(ValueError,match='already researched'):
        execution.require_holdout_window(holdout)
    later={**holdout,'evaluation_window':{**holdout['evaluation_window'],'start_utc':'2025-07-01T00:00:00Z'}}
    execution.require_holdout_window(later)
    execution._write(execution._claim_path(later['trial_key']),{'plan_id':later['plan_id']},exclusive=True)
    execution.require_holdout_window(later)  # the claim owner may retry its own plan
    with pytest.raises(ValueError,match='already spent'):
        execution.require_holdout_window({**later,'plan_id':'e'*64,'request':{**later['request'],'fm_id':'FM-041'}})


def _holdout(timeframe,start='2025-07-01T00:00:00Z',plan_id='d'*64):
    request={'instrument':'XAUUSD','direction':'LONG','strategy_id':'S2','fm_id':'FM-091','source_run_id':'h','window':'full_run','method':'holdout'}
    return {'request':request,'trial_key':execution.trial_key(request,timeframe),'plan_id':plan_id,
            'source':{'start_utc':'2024-05-01T00:00:00','end_utc':'2026-03-01T00:00:00Z','timeframe':timeframe},
            'evaluation_window':{'start_utc':start,'end_utc':'2026-03-01T00:00:00','bars':500}}


def test_trial_key_separates_timeframes_and_requires_one():
    # STORY-87.4. Catches: one holdout covering every timeframe, or a key built without a timeframe.
    request={'instrument':'XAUUSD','direction':'LONG','strategy_id':'S2'}
    keys={tf:execution.trial_key(request,tf) for tf in execution.TIMEFRAMES}
    assert len(set(keys.values()))==len(execution.TIMEFRAMES)
    assert execution.trial_key({**request,'fm_id':'FM-001'},'H1')==keys['H1']   # FM labels stay one trial
    assert execution.legacy_trial_key(request) not in keys.values()
    for bad in (None,'W1','m15'):
        with pytest.raises(ValueError,match='Unsupported research timeframe'):
            execution.trial_key(request,bad)
    with pytest.raises(TypeError):
        execution.trial_key(request)


def test_exploration_on_one_timeframe_does_not_spend_another_timeframes_holdout(tmp_path,monkeypatch):
    # STORY-87.4. Catches: an M15 exploration blocking an H1 holdout, or an H1 touch being ignored.
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    ledger_plan(tmp_path,'2026-01-01T00:00:00Z',timeframe='M15')
    execution.require_holdout_window(_holdout('H1'))                      # M15 touches do not count for H1
    with pytest.raises(ValueError,match='XAUUSD LONG S2 M15 was already researched'):
        execution.require_holdout_window(_holdout('M15'))
    ledger_plan(tmp_path,'2026-01-01T00:00:00Z',timeframe='H1')
    with pytest.raises(ValueError,match='S2 H1 was already researched'):
        execution.require_holdout_window(_holdout('H1'))


def test_a_ledger_plan_without_a_timeframe_counts_for_every_timeframe(tmp_path,monkeypatch):
    # STORY-87.4. Catches: an old plan with no recorded timeframe being silently ignored.
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    ledger_plan(tmp_path,'2026-01-01T00:00:00Z',timeframe=None)
    for tf in ('M15','H4'):
        with pytest.raises(ValueError,match='already researched'):
            execution.require_holdout_window(_holdout(tf))


def test_a_holdout_claimed_under_the_old_key_spends_every_timeframe(tmp_path,monkeypatch):
    # STORY-87.4. Catches: the key change silently re-opening a holdout spent before 2026-11-06.
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    plan=_holdout('H4')
    execution._write(execution._claim_path(execution.legacy_trial_key(plan['request'])),{'plan_id':'c'*64},exclusive=True)
    for tf in ('M5','M15','H4'):
        with pytest.raises(ValueError,match='on every timeframe'):
            execution.require_holdout_window(_holdout(tf))


def test_a_per_timeframe_claim_spends_only_that_timeframe(tmp_path,monkeypatch):
    # STORY-87.4. Catches: a claim on one timeframe blocking another, or a forged key passing.
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    h1=_holdout('H1')
    execution._write(execution._claim_path(h1['trial_key']),{'plan_id':h1['plan_id']},exclusive=True)
    with pytest.raises(ValueError,match='already spent for XAUUSD LONG S2 H1'):
        execution.require_holdout_window(_holdout('H1',plan_id='b'*64))
    execution.require_holdout_window(_holdout('H4',plan_id='b'*64))
    forged={**_holdout('H4',plan_id='a'*64),'trial_key':h1['trial_key']}
    with pytest.raises(ValueError,match='does not match'):
        execution.require_holdout_window(forged)


def test_holdout_verdict_follows_the_preregistered_rule():
    from src.research.strategy_execution import holdout_verdict
    policy=execution.research_policy()['holdout']
    report=lambda rs,complete=True:{'status':'COMPLETED','trades':[{'pnl_rr_net':r} for r in rs],'account':{'economics_complete':complete}}
    assert holdout_verdict(report([1.0]*5),policy)['verdict']=='INSUFFICIENT_TRADES'
    assert holdout_verdict(report([1.0,-0.5]*20),policy)['verdict']=='PASS'
    assert holdout_verdict(report([1.0,-0.5]*20,False),policy)['verdict']=='PASS_PROVISIONAL_CARRY_UNMEASURED'
    assert holdout_verdict(report([1.0,-1.2]*20),policy)['verdict']=='FAIL'


@pytest.mark.parametrize('gap',[False,True])
def test_scanner_attribution_resolves_clock_rewalks_and_splits_by_agreement(config,tmp_path,monkeypatch,gap):
    from src.research import strategy_execution as worker
    data=rows()
    if gap:
        data[1].update(open=1970.,low=1968.)
    for i,row in enumerate(data):row['_research_position']=i
    scanner=tmp_path/'logs'/'opportunities.jsonl';scanner.parent.mkdir()
    lines=[{'type':'run_header'}]
    for i in (0,1):  # scanner clock runs 2h ahead of the corpus; stored outcome is wrong on purpose
        bar=data[i];stamp=bar['timestamp']+timedelta(hours=2)
        lines.append({'timestamp':str(stamp),'direction':'long','entry':bar['close'],'sl':1990.,'tp':2020.,'outcome':'SL_HIT',
                      'features':{k:bar[k] for k in ('open','high','low','close')}})
    lines.append(dict(lines[-1]))  # duplicate detection
    scanner.write_text('\n'.join(json.dumps(line) for line in lines))
    monkeypatch.setattr(worker,'ROOT',tmp_path)
    plan={'policy':{'scanner_attribution':execution.research_policy()['scanner_attribution']},'scanner':{'path':'logs/opportunities.jsonl','sha256':'x'}}
    class FirstOnly:
        calls=0
        def compute(self,features,candle):
            self.calls+=1
            return SimpleNamespace(signal='BUY' if self.calls==1 else 'NONE',entry=2000.,sl=1990.,tp=2020.,reason='')
    report=worker.scanner_attribution(plan,data,data,FirstOnly(),config,instrument='XAUUSD',direction='LONG',start=data[0]['timestamp'],end=data[-1]['timestamp'],ttl=None,timeframe='M15')
    assert report['scanner']['clock_offset_hours']==-2 and report['scanner']['clock_match']==[2,2]
    assert report['counters']['duplicate_detections']==1
    assert set(report['groups'])=={'strategy_agrees','strategy_silent'}
    assert report['groups']['strategy_agrees']['statistics']['trades']==1
    first = report['detections'][0]
    assert first['exit_kind'] == ('SL_HIT' if gap else 'TP_HIT')
    assert first['gross_r'] == pytest.approx(-3.0 if gap else 2.0)
    assert first['gapped_stop'] is gap
    assert first['fill_model_id'] == 'sem016_adverse'
    assert report['scanner']['stored_outcome_disagreements'] == (1 if gap else 2)
    # STORY-87.1: the detection records the corpus bar it was matched to, not the scanner's shifted clock.
    assert report['detections'][0]['bar_time']['decision_bar']=={'position':0,'bar_open_utc':'2026-03-02 10:00:00','bar_close_utc':'2026-03-02 10:15:00'}
    assert report['detections'][0]['bar_time']['exit_bar']['position']==report['detections'][0]['bars']
    assert report['economic_claims_allowed'] is False


def test_scanner_attribution_refuses_an_unresolved_clock(config,tmp_path,monkeypatch):
    from src.research import strategy_execution as worker
    data=rows()
    scanner=tmp_path/'opps.jsonl'
    scanner.write_text(json.dumps({'timestamp':str(data[0]['timestamp']),'direction':'long','entry':2000.,'sl':1990.,'tp':2020.,'features':{'open':1.,'high':2.,'low':0.5,'close':1.5}}))
    monkeypatch.setattr(worker,'ROOT',tmp_path)
    plan={'policy':{'scanner_attribution':execution.research_policy()['scanner_attribution']},'scanner':{'path':'opps.jsonl'}}
    with pytest.raises(ValueError,match='clock unresolved'):
        worker.scanner_attribution(plan,data,data,Signals(),config,instrument='XAUUSD',direction='LONG',start=data[0]['timestamp'],end=data[-1]['timestamp'],ttl=None,timeframe='M15')


def test_history_lists_launches_with_job_state_and_summary(tmp_path,monkeypatch):
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    plan=ledger_plan(tmp_path,'2024-06-01T00:00:00Z')
    plan['config']={'version':'v'};plan['source']['timeframe']='M15'
    folder=tmp_path/plan['plan_id'];execution._write(folder/'request.json',plan)
    execution._write(folder/'launch_claim.json',{'plan_id':plan['plan_id']})
    execution._write(folder/'job.json',{'job_id':'j1','execution_id':plan['plan_id']})
    execution._write(folder/'report.json',{'status':'COMPLETED','statistics':{'trades':0},'counters':{'account_rejected':2}})
    (tmp_path/execution.CLAIMS).mkdir()  # non-execution folders are ignored
    class Manager:
        def get_run(self,run_id):return SimpleNamespace(run_id=run_id)
        def snapshot(self,record):return {'run_id':record.run_id,'status':'succeeded'}
    rows_=execution.list_executions(Manager())['executions']
    assert len(rows_)==1 and rows_[0]['job']['status']=='succeeded'
    assert rows_[0]['request']['method']=='account_backtest' and rows_[0]['summary']['account_rejected']==2


def test_workspace_picker_uses_report_presence_and_matches_instrument(tmp_path, monkeypatch):
    monkeypatch.setattr(execution, 'OUTPUT', tmp_path)
    plan = ledger_plan(tmp_path, '2024-06-01T00:00:00Z')
    plan['config'] = {'version': 'v'}
    plan['source']['timeframe'] = 'M15'
    variants = [
        ('a', 'XAUUSD', 'account_backtest', True),
        ('b', 'XAUUSD', 'holdout', True),
        ('c', 'XAUUSD', 'scanner_results', True),
        ('d', 'BTCUSDT', 'account_backtest', True),
        ('e', 'XAUUSD', 'account_backtest', False),
    ]
    for token, instrument, method, available in variants:
        folder = tmp_path / (token * 64)
        execution._write(folder / 'request.json', {
            **plan, 'request': {**plan['request'], 'instrument': instrument, 'method': method},
        })
        if available:
            (folder / 'report.json').write_text('report body is read only on open', encoding='utf-8')

    rows = execution.list_backtest_picker('XAUUSD')['executions']
    assert {row['execution_id'] for row in rows} == {'a' * 64, 'b' * 64}
    assert all(row['report_available'] and 'summary' not in row for row in rows)
    assert execution.list_backtest_picker('ETHUSDT')['executions'] == []
    with pytest.raises(ValueError, match='valid instrument'):
        execution.list_backtest_picker('../outside')


@pytest.mark.parametrize('fault',['missing','timestamp','noninteger','duplicate'])
def test_external_price_alignment_fails_closed(config,fault):
    raw=rows(); enriched=[dict(raw[0],_research_position=0),dict(raw[2],_research_position=2)]
    if fault=='missing':enriched[0].pop('_research_position')
    if fault=='timestamp':enriched[0]['timestamp']=raw[1]['timestamp']
    if fault=='noninteger':enriched[0]['_research_position']=0.5
    if fault=='duplicate':enriched[1]['_research_position']=0
    with pytest.raises(ValueError,match='alignment'):
        execute_frame(enriched,Signals(),make_journal(config,'XAUUSD'),instrument='XAUUSD',direction='LONG',timeframe='M15',start=raw[0]['timestamp'],ttl=None,price_rows=raw)


def test_pending_orders_are_refused_instead_of_assuming_a_fill(config):
    class Pending(Signals):
        def compute(self,features,candle):
            result=super().compute(features,candle);result.entry=1999.;return result
    data=rows()
    report=execute_frame(data,Pending(),make_journal(config,'XAUUSD'),instrument='XAUUSD',direction='LONG',timeframe='M15',start=data[0]['timestamp'],ttl=None)
    assert report['statistics']['trades']==0
    assert report['counters']['unsupported_pending_entry']==4


@pytest.mark.parametrize('drift',[False,True])
def test_request_worker_normalizes_utc_preserves_raw_alignment_and_invalidates_drift(config,tmp_path,monkeypatch,drift):
    import pandas as pd
    from src.research import strategy_execution as worker
    from data_ingestion import corpus_store
    from features import feature_pipeline,strategy_context
    from strategies import strategy_orchestrator
    data=rows()
    for row in data:row['timestamp']=row['timestamp'].replace(year=2024)
    source=tmp_path/'data.csv';source.write_text('fixture bytes')
    digest=execution._hash(source)
    plan={'request':{'instrument':'XAUUSD','direction':'LONG','strategy_id':'S2','fm_id':'FM-042','source_run_id':'fixture','window':'last_500'},
          'source':{'path':'data.csv','sha256':digest,'timeframe':'M15','start_utc':data[0]['timestamp'].isoformat()+'Z','end_utc':data[-1]['timestamp'].isoformat()+'+00:00'},
          'source_hashes':{},'config':{'sha256':'fixture'},'account':{},'scope':'test fixture','max_evaluation_bars':20000}
    execution_id=execution._token(plan);plan['plan_id']=execution_id
    output=tmp_path/'results'
    monkeypatch.setattr(execution,'OUTPUT',output)
    monkeypatch.setattr(worker,'OUTPUT',output)
    monkeypatch.setattr(worker,'ROOT',tmp_path)
    request=output/execution_id/'request.json';execution._write(request,plan)
    monkeypatch.setattr(worker,'_config',lambda:(config,plan['config']))
    calls=[]
    def hashes():
        calls.append(1);return {'changed':'hash'} if drift and len(calls)>1 else {}
    monkeypatch.setattr(worker,'_source_hashes',hashes)
    def load(*args,**kwargs):
        assert kwargs['sequence_check'] is True
        return SimpleNamespace(sha256=digest,admission_decision='APPROVE',clock=SimpleNamespace(clock_id='mt5_icmarkets_xau'),frame=lambda **kw:pd.DataFrame(data))
    monkeypatch.setattr(corpus_store,'load',load)
    class Pipeline:
        def __init__(self,frame,**kwargs):self.frame=frame;self._fp_cfg={'swing_window':2}
        def run(self):return self.frame.iloc[1:].copy(),None
    monkeypatch.setattr(feature_pipeline,'FeaturePipeline',Pipeline)
    monkeypatch.setattr(strategy_context,'context_arrays',lambda *args:{})
    monkeypatch.setattr(strategy_context,'row_context_values',lambda *args:{})
    monkeypatch.setitem(strategy_orchestrator._STRATEGY_CLASSES,'S2',lambda *args:Signals())
    if drift:
        with pytest.raises(ValueError,match='invalidated'):worker.execute_request(request,'XAUUSD')
        assert not (request.parent/'report.json').exists()
    else:
        report=worker.execute_request(request,'XAUUSD')
        assert report['evaluation']['corpus_admission']=='APPROVE'
        assert report['trades'][0]['candle_open']==1
        assert report['trades'][0]['strategy_stop_price']==1990.
        # STORY-87.1: the corpus clock reaches the report and every trade's bar-time record.
        assert report['evaluation']['clock_id']==report['trades'][0]['bar_time']['clock_id']=='mt5_icmarkets_xau'
        assert report['evaluation']['timeframe']=='M15'
        assert report['evaluation']['last_bar_close_utc']=='2024-03-02 11:15:00'
        assert (request.parent/'report.json').exists()


def test_tp1_and_unmeasured_cost_basis_are_refused(config):
    cfg=copy.deepcopy(config);cfg['execution_planner']['partial_tp_breakeven_enabled']=True
    with pytest.raises(ValueError):
        execution.account_context(cfg,'XAUUSD','LONG')
    cfg=copy.deepcopy(config);cfg['backtest']['cost_basis']='simulated'
    with pytest.raises(ValueError,match='measured'):
        execution.account_context(cfg,'XAUUSD','LONG')


def test_preflight_rejects_arbitrary_execution_fields_and_invalid_ids():
    with pytest.raises(ValueError):
        execution.prepare_execution({'code':'arbitrary'})
    with pytest.raises(ValueError):
        execution.execution_report('../../outside')


def test_launch_is_idempotent_and_uncertain_launch_is_never_automatically_repeated(tmp_path,monkeypatch):
    plan={'plan_id':'a'*64,'request':{'instrument':'XAUUSD'}}
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    monkeypatch.setattr(execution,'ROOT',tmp_path)
    monkeypatch.setattr(execution,'prepare_execution',lambda body:plan)
    record=SimpleNamespace(run_id='job1')
    class Manager:
        calls=0
        def create_run(self,*args):
            self.calls+=1;return record
        def get_run(self,run_id):return record
        def snapshot(self,record):return {'run_id':record.run_id,'status':'queued'}
    manager=Manager()
    first=execution.launch_execution({'plan_id':plan['plan_id']},manager)
    second=execution.launch_execution({'plan_id':plan['plan_id']},manager)
    assert first['execution_id']==second['execution_id']
    assert second['reused'] is True and manager.calls==1
    plan['plan_id']='b'*64
    class Uncertain(Manager):
        def create_run(self,*args):
            self.calls+=1;raise OSError('submission failed at an uncertain point')
    manager=Uncertain()
    with pytest.raises(OSError):execution.launch_execution({'plan_id':plan['plan_id']},manager)
    with pytest.raises(ValueError,match='already attempted'):execution.launch_execution({'plan_id':plan['plan_id']},manager)
    assert manager.calls==1


def test_retry_requires_explicit_failed_process_exit_and_preserves_attempt(tmp_path,monkeypatch):
    plan={'plan_id':'c'*64,'request':{'instrument':'XAUUSD'}}
    monkeypatch.setattr(execution,'OUTPUT',tmp_path)
    monkeypatch.setattr(execution,'ROOT',tmp_path)
    monkeypatch.setattr(execution,'prepare_execution',lambda body:plan)
    class Manager:
        calls=0
        state='failed'
        exit_code=1
        def create_run(self,*args):
            self.calls+=1;return SimpleNamespace(run_id=f'job{self.calls}')
        def get_run(self,run_id):return SimpleNamespace(run_id=run_id)
        def snapshot(self,record):return {'run_id':record.run_id,'status':self.state,'exit_code':self.exit_code}
    manager=Manager();body={'plan_id':plan['plan_id']}
    execution.launch_execution(body,manager)
    assert execution.launch_execution(body,manager)['reused'] is True
    assert manager.calls==1
    for state,code in [('running',None),('stopped',None),('failed',None)]:
        manager.state,manager.exit_code=state,code
        with pytest.raises(ValueError,match='confirmed process exit'):
            execution.launch_execution({**body,'retry_failed':True},manager)
    manager.state,manager.exit_code='failed',1
    assert execution.launch_execution({**body,'retry_failed':True},manager)['job']['run_id']=='job2'
    assert json.loads((tmp_path/plan['plan_id']/'retry_job1.json').read_text())['job_id']=='job1'
    assert (tmp_path/plan['plan_id']/'launch_claim.json').exists()


def test_data_window_source_uses_only_clock_reviewed_exactly_named_corpora(tmp_path,monkeypatch):
    import pandas as pd
    from data_ingestion import clock_registry,corpus_store
    data=tmp_path/'data';data.mkdir()
    for name in ('BTCUSDT_M15.csv','BTCUSDT_M15_setups.csv','BTCUSDT_H1.csv','BTCUSDT_W1.csv'):(data/name).write_text('x')
    records={'data/BTCUSDT_M15.csv':SimpleNamespace(user_reviewed=True,clock_id='binance_utc',reviewed_by='u'),
             'data/BTCUSDT_W1.csv':SimpleNamespace(user_reviewed=True,clock_id='binance_utc',reviewed_by='u'),
             'data/BTCUSDT_M15_setups.csv':SimpleNamespace(user_reviewed=True,clock_id='binance_utc',reviewed_by='u'),
             'data/BTCUSDT_H1.csv':SimpleNamespace(user_reviewed=False,clock_id=None,reviewed_by=None)}
    monkeypatch.setattr(clock_registry,'load_registry',lambda:records)
    monkeypatch.setattr(execution,'ROOT',tmp_path)
    stamps=pd.date_range('2025-06-30 23:45',periods=6,freq='15min')
    monkeypatch.setattr(corpus_store,'load',lambda *a,**k:SimpleNamespace(sha256='abc',frame=lambda **kw:pd.DataFrame({'timestamp':stamps})))
    listed=execution.research_corpora('BTCUSDT')['corpora']
    assert [row['path'] for row in listed]==['data/BTCUSDT_M15.csv']  # unreviewed, derived and W1 (no bar width) files are excluded
    assert listed[0]['date_range']=={'status':'AVAILABLE','min_date':'2025-06-30','max_date':'2025-07-01','basis':'UTC'}
    source=execution._source_run('BTCUSDT','corpus:data/BTCUSDT_M15.csv@2025-07-01..2025-07-01')
    assert (source['start_utc'],source['end_utc'],source['timeframe'])==('2025-07-01T00:00:00','2025-07-01T01:00:00','M15')
    for bad in ('corpus:data/BTCUSDT_H1.csv@2025-07-01..2025-07-02','corpus:../x.csv@2025-07-01..2025-07-02','corpus:data/BTCUSDT_M15.csv@2025-07-02..2025-07-01'):
        with pytest.raises(ValueError):
            execution._source_run('BTCUSDT',bad)


def test_corpus_date_ranges_use_actual_utc_extrema_and_isolate_unreadable_files(tmp_path,monkeypatch):
    import pandas as pd
    from data_ingestion import clock_registry,corpus_store
    (tmp_path/'data').mkdir()
    records={}
    for tf in ('M15','H1','H4'):
        key=f'data/BTCUSDT_{tf}.csv'
        (tmp_path/key).write_text('fixture')
        records[key]=SimpleNamespace(user_reviewed=True,clock_id='utc',reviewed_by='user')
    monkeypatch.setattr(execution,'ROOT',tmp_path)
    monkeypatch.setattr(clock_registry,'load_registry',lambda:records)
    def load(path,instrument,timeframe,**kwargs):
        assert kwargs=={'sequence_check':False}  # range display grants no execution admission
        if timeframe=='H4':
            raise ValueError('Unreadable test file')
        stamps=[] if timeframe=='H1' else ['2025-07-02T23:30:00-02:00','2025-07-01T00:30:00+02:00']
        return SimpleNamespace(frame=lambda **kw:pd.DataFrame({'timestamp':stamps}))
    monkeypatch.setattr(corpus_store,'load',load)
    rows={row['timeframe']:row['date_range'] for row in execution.research_corpora('BTCUSDT')['corpora']}
    assert rows['M15']=={'status':'AVAILABLE','min_date':'2025-06-30','max_date':'2025-07-03','basis':'UTC'}
    assert rows['H1']['status']=='UNAVAILABLE'
    assert rows['H4']=={'status':'UNAVAILABLE','reason':'Unreadable test file'}


def test_route_lists_m5_and_a_corpus_in_a_subfolder(tmp_path,monkeypatch):
    # STORY-87.4. Catches: M5 missing from the route, or the joined corpus folder layout not being listed.
    import pandas as pd
    from data_ingestion import clock_registry,corpus_store
    records={}
    for key in ('data/mt5/XAUUSD_M5.csv','data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv'):
        (tmp_path/key).parent.mkdir(parents=True,exist_ok=True);(tmp_path/key).write_text('x')
        records[key]=SimpleNamespace(user_reviewed=True,clock_id='mt5_icmarkets_xau',reviewed_by='u')
    monkeypatch.setattr(clock_registry,'load_registry',lambda:records)
    monkeypatch.setattr(execution,'ROOT',tmp_path)
    monkeypatch.setattr(corpus_store,'load',lambda *a,**k:SimpleNamespace(frame=lambda **kw:pd.DataFrame({'timestamp':['2026-07-05 22:00:00']})))
    listed={row['path']:row['timeframe'] for row in execution.research_corpora('XAUUSD')['corpora']}
    assert listed=={'data/mt5/XAUUSD_M5.csv':'M5','data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv':'M15'}


_JOINED='data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv'


@pytest.mark.skipif(not (Path(__file__).resolve().parents[1]/_JOINED).is_file(),reason='joined XAUUSD corpus is local data (gitignored)')
def test_real_route_lists_the_joined_corpus_through_the_holdout_end():
    rows={row['path']:row for row in execution.research_corpora('XAUUSD')['corpora']}
    assert rows[_JOINED]['timeframe']=='M15' and rows[_JOINED]['clock_id']=='mt5_icmarkets_xau'
    assert rows[_JOINED]['date_range']=={'status':'AVAILABLE','min_date':'2024-05-21','max_date':'2026-10-06','basis':'UTC'}
    source=execution._source_run('XAUUSD','corpus:'+_JOINED+'@2026-07-05..2026-10-06')
    assert (source['start_utc'],source['end_utc'],source['timeframe'])==('2026-07-05T22:00:00','2026-10-06T16:45:00','M15')

"""Operational boundaries: no funded orders, external feed or real safety state touched."""
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
import dataclasses
import json
import threading
import time

import pytest

from uat import safety_state as safety


@pytest.fixture
def safe_path(tmp_path,monkeypatch):
    path=tmp_path/'kill.json'
    monkeypatch.setattr(safety,'DEFAULT_PATH',path)
    return path


def arm(path):
    return safety.command('initialize','initialize-test',reviewed=True,expected_revision=0,path=path)


def test_missing_corrupt_and_uninitialized_safety_block_entries(safe_path):
    with pytest.raises(safety.SafetyError):
        with safety.entry_guard('worker'): pass
    safe_path.write_text('{bad')
    assert safety.status()['tripped'] is True
    with pytest.raises(safety.SafetyError): safety.command('resume','resume-test',reviewed=True,expected_revision=0)


def test_halt_idempotent_and_independent_latches_preserve_loss_state(safe_path):
    safe_path.write_text(json.dumps({'tripped':False,'daily_loss_inr':123,'weekly_loss_inr':321}))
    first=safety.command('halt','halt-command')
    assert safety.command('halt','halt-command')['revision']==first['revision']
    safety.automatic('risk',True,'risk limit')
    safety.automatic('loss',True,'daily')
    safety.automatic('risk',False)
    state=safety.read()
    assert state['operator_halt'] and state['automatic_latches']=={'loss':'daily'}
    assert state['daily_loss_inr']==123
    with pytest.raises(safety.SafetyError): safety.command('resume','resume-command',reviewed=True,expected_revision=state['revision'])
    safety.automatic('loss',False)
    assert safety.read()['operator_halt'] is True


def test_halt_serializes_with_final_send_and_blocks_previously_approved_order(safe_path):
    arm(safe_path);sending=threading.Event();release=threading.Event();halt_done=threading.Event()
    def send():
        with safety.entry_guard('worker'):
            sending.set();assert release.wait(3)
    def halt(): safety.command('halt','halt-during-send');halt_done.set()
    a=threading.Thread(target=send);a.start();assert sending.wait(2)
    b=threading.Thread(target=halt);b.start();assert not halt_done.wait(.05)
    release.set();a.join(3);b.join(3);assert halt_done.is_set()
    with pytest.raises(safety.SafetyError):
        with safety.entry_guard('worker'): pytest.fail('Order after halt')
    assert safety.status()['enforcement']=='ACKNOWLEDGED'


def test_review_revision_and_worker_acknowledgement_required_for_resume(safe_path):
    arm(safe_path)
    with safety.entry_guard('worker'): pass
    state=safety.command('halt','halt-review')
    with pytest.raises(safety.SafetyError): safety.command('resume','resume-review',reviewed=True,expected_revision=state['revision'])
    with pytest.raises(safety.SafetyError):
        with safety.entry_guard('worker'): pass
    state=safety.read()
    with pytest.raises(safety.SafetyError): safety.command('resume','resume-review',reviewed=True,expected_revision=state['revision']-1)
    assert not safety.command('resume','resume-review',reviewed=True,expected_revision=state['revision'])['tripped']


def test_uat_reset_cannot_clear_operator_halt(safe_path):
    from uat.kill_switch import KillSwitch
    arm(safe_path)
    switch=KillSwitch(100,200,safe_path)
    switch.register_trade(-110)
    safety.command('halt','operator-halt')
    switch.reset()
    assert switch.is_tripped()
    assert safety.read()['daily_loss_inr']==110
    assert safety.read()['automatic_latches']=={}


def test_risk_writer_merges_shared_state_and_fresh_reads_operator_halt(safe_path,monkeypatch):
    from core import ultron_risk_gate as module
    monkeypatch.setattr(module,'_KS_STATE_PATH',safe_path)
    arm(safe_path);gate=object.__new__(module.UltronRiskGate);gate._kill_switch_tripped=False
    assert not gate.is_tripped()
    safety.command('halt','operator-risk')
    assert gate.is_tripped()
    gate._save_ks_state(False,'reset')
    assert safety.read()['operator_halt']


def test_order_manager_checks_guard_but_close_is_available(safe_path):
    from live.order_manager import OrderManager,PaperVenueExecutor
    manager=OrderManager(PaperVenueExecutor(),dry_run=True,fill_timeout_s=5,allow_partial=False,tp1_partial=False)
    plan={'execution_id':'x','symbol':'BTCUSDT','direction':1,'entry_price':100.,'stop_loss':90.,'take_profit_1':110.,'take_profit_2':120.}
    arm(safe_path)
    safety.command('halt','order-halt')
    result=manager.submit(plan,{'decision':'approve','final_position_size':.1})
    assert result.status=='REJECTED' and 'safety_halt' in result.reason
    assert manager._ex.close(-1,'BTCUSDT',.1) is True


def test_operations_require_local_origin_and_capability():
    from src.control_plane.operations import authorize,TOKEN
    headers={'Host':'localhost:8787','Origin':'http://localhost:8787','X-Operations-Token':TOKEN}
    authorize(headers,'127.0.0.1',mutation=True)
    for patch,ip in [({'Origin':'https://evil.example'},'127.0.0.1'),({'Host':'evil.example'},'127.0.0.1'),({'X-Operations-Token':'bad'},'127.0.0.1'),({},'192.168.1.2')]:
        with pytest.raises(PermissionError): authorize({**headers,**patch},ip,mutation=True)


def test_agent_runs_registered_tool_with_real_executor(tmp_path,monkeypatch):
    from src.control_plane import agent_tasks as agents
    from agent.tool_registry import REGISTRY,register_tool
    monkeypatch.setattr(agents,'OUTPUT',tmp_path)
    def register():
        if 'dashboard.run_evidence' not in REGISTRY:
            register_tool('dashboard.run_evidence',write=False)(lambda instrument,run_id:{'ok':True,'instrument':instrument,'run_id':run_id})
    monkeypatch.setattr(agents,'_tools',register)
    record={'task_id':'a'*64,'request':{'task':'inspect_run','instrument':'BTCUSDT','run_id':'saved'},'status':'QUEUED','steps':[]}
    agents._run(record)
    assert record['status']=='SUCCEEDED'
    assert record['steps'][0]['tool']=='dashboard.run_evidence'
    assert record['steps'][0]['result']['run_id']=='saved'
    assert (tmp_path/record['task_id']/'audit.jsonl').is_file()


def test_agent_failure_is_not_a_success(tmp_path,monkeypatch):
    from src.control_plane import agent_tasks as agents
    from agent.tool_registry import REGISTRY,register_tool
    if 'dashboard.research_choices' not in REGISTRY:
        register_tool('dashboard.research_choices',write=False)(lambda instrument:{'ok':False,'error':'unavailable'})
    monkeypatch.setattr(agents,'_tools',lambda:None);monkeypatch.setattr(agents,'OUTPUT',tmp_path)
    record={'task_id':'b'*64,'request':{'task':'prepare_research','instrument':'BTCUSDT'},'status':'QUEUED','steps':[]}
    agents._run(record)
    assert record['status']=='FAILED'


def test_agent_rejects_unknown_tasks_and_path_escapes():
    from src.control_plane.agent_tasks import create
    for body in [{'task':'shell','instrument':'BTCUSDT'},{'task':'inspect_run','instrument':'BTCUSDT','run_id':'../outside'}]:
        with pytest.raises(ValueError): create(body)


def test_passive_reference_uses_budget_and_cost_completeness():
    from src.control_plane.research_execution import _config
    from src.research.passive_benchmark import calculate
    config,_=_config()
    rows=[{'timestamp':datetime(2026,1,1,10),'close':100.},{'timestamp':datetime(2026,1,1,11),'close':110.}]
    from core.position_sizing import AccountRules
    rules=AccountRules.from_capital_management(config['capital_management'],consumer='test')
    report={'account':{'initial_capital_inr':rules.capital_inr,'booked_capital_inr':rules.capital_inr,'economics_complete':True}}
    result=calculate(rows=rows,config=config,instrument='BTCUSDT',report=report)
    assert result['status']=='COMPARABLE' and result['gross_return_pct']>0
    assert result['basis']['allocation_budget_inr']==rules.investment_inr
    assert result['net_return_pct']<result['gross_return_pct']
    assert result['difference_percentage_points']==pytest.approx(-result['net_return_pct'])
    rows[-1]['timestamp']=datetime(2026,1,3)
    incomplete=calculate(rows=rows,config=config,instrument='BTCUSDT',report=report)
    assert incomplete['net_return_pct'] is None and incomplete['difference_percentage_points'] is None


def test_report_metric_registered():
    from features.formula_registry import FORMULA_REGISTRY,load_ontology
    assert load_ontology()['report_metrics']['passive_account_reference']['id']=='FM-153'
    assert callable(FORMULA_REGISTRY['passive_benchmark.calculate'])


def test_paper_only_public_market_endpoints_and_profile():
    from src.research.paper_sessions import PublicMarket,start
    with pytest.raises(ValueError): PublicMarket().get('order',symbol='BTCUSDT')
    with pytest.raises(ValueError): start({'instrument':'XAUUSD','strategy_id':'S2','reviewed':True,'request_id':'paper-test'})


def test_paper_pending_fill_uses_later_quote_and_halt_refuses_it(safe_path,monkeypatch):
    from src.research import paper_sessions as paper
    arm(safe_path)
    from runtime.backtest_v2 import TradeRecord
    class Journal:
        def __init__(self): self.open_trade=None;self.cap=SimpleNamespace(current_capital=1000);self.closed=[]
        def on_trade_opened(self,trade,candle,*args):
            self.open_trade=TradeRecord(trade_id=trade.id,direction='LONG',entry_price_raw=trade.entry_price,sl_price=trade.sl_price,tp1_price=trade.tp1_price,tp2_price=trade.tp2_price)
    record={'session_id':'d'*64,'bars_seen':1,'last_closed_bar':'2026-01-01 00:00:00','config':{},'trades':[]}
    session=paper.Session.__new__(paper.Session);session.record=record;session.journal=Journal();session.config={'setup':{'trade_ttl_candles':10}};session.stop=threading.Event();session.save=lambda *a:None;session.pending={'at':datetime(2026,1,1,0,15),'sl':90.,'tp':120.,'atr':1.,'features':[]}
    monkeypatch.setattr(paper,'_config',lambda:({},{}))
    rows=[{'timestamp':'2026-01-01 00:00:00'}]
    safety.command('halt','paper-halt')
    session.tick(rows,100.,datetime(2026,1,1,0,15,1))
    assert session.journal.open_trade is None and 'halt' in record['entry_block_reason']
    assert session.pending is None


def test_canonical_paper_journal_fills_then_protective_exit_during_halt(safe_path,monkeypatch,tmp_path):
    from src.research import paper_sessions as paper
    from src.control_plane.research_execution import _config
    from src.research.strategy_execution import make_journal
    config,identity=_config();arm(safe_path)
    monkeypatch.setattr(paper,'OUTPUT',tmp_path/'paper')
    session=paper.Session.__new__(paper.Session)
    session.config=config;session.policy=paper.load_policy();session.journal=make_journal(config,'BTCUSDT');session.stop=threading.Event()
    session.record={'session_id':'e'*64,'bars_seen':1,'last_closed_bar':'2026-01-01 00:00:00','config':identity,'trades':[]}
    session.save=lambda *a:None
    from features.feature_schema import CANONICAL_FEATURES
    session.pending={'at':datetime(2026,1,1,0,15),'sl':90.,'tp':500.,'atr':1.,'features':[0.]*len(CANONICAL_FEATURES)}
    monkeypatch.setattr(paper,'_config',lambda:(config,identity))
    rows=[{'timestamp':'2026-01-01 00:00:00'}]
    session.tick(rows,100.,datetime(2026,1,1,0,15,1))
    assert session.journal.open_trade is not None
    opened=session.journal.open_trade
    assert opened.entry_price_raw==100.
    assert opened.opened_at==datetime(2026,1,1,0,15,1)
    safety.command('halt','protective-exit-halt')
    session.record['stop_entries']=True
    session.tick(rows,1.,datetime(2026,1,1,0,15,2))
    assert session.journal.open_trade is None
    assert session.record['trades'][-1]['exit_reason']=='STOPPED'
    assert session.record['status']=='STOPPED'


def test_uat_records_protective_losses_while_operator_halted(safe_path):
    from uat.kill_switch import KillSwitch
    arm(safe_path);switch=KillSwitch(100,200,safe_path)
    safety.command('halt','halt-with-open-position')
    switch.register_trade(-30)
    assert safety.read()['daily_loss_inr']==30
    assert safety.read()['operator_halt']


def test_identified_settlement_loss_is_not_counted_twice(safe_path):
    from uat.kill_switch import KillSwitch
    arm(safe_path);gate=KillSwitch(100,200,safe_path)
    at=datetime(2026,11,1,10)
    gate.register_trade(-30,outcome_id='paper-trade-1',event_time=at)
    revision=safety.read()['revision']
    gate.register_trade(-30,outcome_id='paper-trade-1',event_time=at)
    assert safety.read()['daily_loss_inr']==30
    assert safety.read()['revision']==revision


def test_passive_falling_flat_and_missing_account_basis():
    from src.control_plane.research_execution import _config
    from src.research.passive_benchmark import calculate
    config,_=_config()
    for final in (90.,100.):
        result=calculate(rows=[{'timestamp':datetime(2026,1,1,10),'close':100.},{'timestamp':datetime(2026,1,1,11),'close':final}],config=config,instrument='BTCUSDT',report={'statistics':{'avg_r':99}})
        assert result['gross_return_pct']<=0
        assert result['difference_percentage_points'] is None
        assert result['strategy_net_return_pct'] is None


def test_paper_daily_limit_uses_isolated_risk_state(safe_path,monkeypatch,tmp_path):
    from src.research import paper_sessions as paper
    from src.control_plane.research_execution import _config
    from src.research.strategy_execution import make_journal
    from config_layer.crt_engine_v2 import Trade,Direction
    arm(safe_path);config,identity=_config()
    config['ultron_risk_gate']={**config['ultron_risk_gate'],'max_daily_loss_pct':1.}
    monkeypatch.setattr(paper,'OUTPUT',tmp_path/'paper')
    session=paper.Session.__new__(paper.Session);session.config=config;session.journal=make_journal(config,'BTCUSDT')
    at=datetime.now(timezone.utc).isoformat()
    session.record={'session_id':'c'*64,'trades':[{'opened_at':at,'closed_at':at,'pnl_inr_net':-4000.}]}
    result=session.admission(Trade(id='risk-test',direction=Direction.LONG,entry_price=100,sl_price=90,tp1_price=500,tp2_price=500))
    assert result['decision']=='reject' and result['risk_reason']=='kill_switch'
    assert safety.read(tmp_path/'paper'/('c'*64)/'automatic_risk.json')['tripped']
    assert not safety.read()['tripped']  # Simulated losses never trip funded/global safety.


def test_paper_restore_preserves_open_position_balance_and_priced_costs(safe_path,monkeypatch,tmp_path):
    from src.research import paper_sessions as paper
    from src.control_plane.research_execution import _config,_write
    from runtime.backtest_v2 import TradeRecord
    config,identity=_config();arm(safe_path);monkeypatch.setattr(paper,'OUTPUT',tmp_path/'paper')
    opened=TradeRecord(trade_id='P-42',instrument='BTCUSDT',direction='LONG',entry_price_raw=100,sl_price=90,tp1_price=500,tp2_price=500,
                      position_size=.1,opened_at=datetime(2026,1,1,12),entry_price_fill=105.)
    record={'session_id':'f'*64,'strategy_id':'S2','config':identity,'trades':[],
            'open_position':dataclasses.asdict(opened),'booked_balance_inr':99000.}
    _write(tmp_path/'record.json',record)
    restored=paper.Session(json.loads((tmp_path/'record.json').read_text()),config,market=object())
    assert restored.journal.open_trade.trade_id=='P-42'
    assert restored.journal.open_trade.opened_at==datetime(2026,1,1,12)
    assert restored.journal.cap.current_capital==99000.
    assert restored.journal.cost_model.commission==pytest.approx(.5)


def test_paper_profile_rejects_changed_model_before_starting_any_worker():
    from src.research.paper_sessions import start
    from src.control_plane.research_execution import _config
    _,identity=_config()
    with pytest.raises(ValueError,match='Paper model changed'):
        start({'instrument':'BTCUSDT','strategy_id':'S2','reviewed':True,'request_id':'stale-profile-test',
               'expected_config':identity,'expected_policy_sha256':'old-model'})


def test_paper_model_cannot_enable_funded_venue(tmp_path,monkeypatch):
    from src.research import paper_sessions as paper
    policy=paper.load_policy();policy['order_venue']='LIVE'
    path=tmp_path/'policy.json';path.write_text(json.dumps(policy))
    monkeypatch.setattr(paper,'POLICY',path)
    with pytest.raises(ValueError,match='funded venues'): paper.load_policy()


def test_public_feed_filters_incomplete_bars_and_refuses_stale_quotes(monkeypatch):
    from src.research.paper_sessions import PublicMarket
    market=PublicMarket();now=time.time()*1000
    base=int(now//900000)*900000
    candles=[[base-900000,'100','101','99','100','1',base-1],[base,'100','101','99','100','1',base+899999]]
    market.get=lambda path,**kwargs: candles if path=='klines' else [{'time':int(now),'price':'100'}]
    rows,price,stamp=market.poll()
    assert len(rows)==1 and price==100.
    market.get=lambda path,**kwargs: candles if path=='klines' else [{'time':int(now-60000),'price':'100'}]
    with pytest.raises(ValueError,match='stale'): market.poll()


def test_worker_lease_is_exclusive_without_blocking_unrelated_safety_files(tmp_path):
    lease=tmp_path/'worker';entered=threading.Event();finished=threading.Event()
    def other():
        with safety.locked(lease,serialize=False): entered.set()
        finished.set()
    with safety.locked(lease,serialize=False):
        thread=threading.Thread(target=other);thread.start()
        assert not entered.wait(.05)
        with safety.locked(tmp_path/'other-safety'): pass
    assert finished.wait(3);thread.join(3)

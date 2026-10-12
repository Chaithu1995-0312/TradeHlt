# One-off calculation transcript

This records the orchestration used for the saved comparison. It calls the pinned canonical stop, exit and sizing functions; no runtime module or executable repository entry point was added. Copy the code into an ephemeral Python invocation from the isolated checkout to reproduce the evidence when its ignored source data and recorded replay streams are available.

The primary specification was saved before outcomes. The max-configured-slippage sensitivity is additional exploration; the comment has been clarified accordingly. Source and input hashes are in provenance.json. The recorded run clock and absolute input paths are specific to this checkout.

```python
import sys,pathlib,json,csv,hashlib,collections,datetime,dataclasses,statistics,math
root=pathlib.Path.cwd(); sys.path.insert(0,str(root/'src'))
from config_layer.crt_engine_v2 import Candle,EngineState,SweepEvent,ExecutionEngine,Direction,CRTConfig
from research.contracts import Signal
from research.measurement.forward_walk import forward_walk,AdverseFill,_stop_fill_price
from core.position_sizing import size_trade_lots,usd_quote_pnl_inr
out=root/'docs/analysis/evidence/entry-stop-comparison-2026-10-13'
spec=json.loads((out/'comparison-spec.json').read_text())
data=root/spec['dataset']
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(data)==spec['dataset_sha256']
rows=list(csv.DictReader(data.open()))
candles=[Candle(datetime.datetime.fromisoformat(r['timestamp']),*[float(r[k]) for k in ('open','high','low','close','volume')],index=i) for i,r in enumerate(rows)]
print('DATA',str(data),'ROWS',len(rows),'SHA256',digest(data),flush=True)
base=root/'results/replay_day1_20261012/active_config_trace'
ap=base/'arm_a/results/run_20261012_181350_XAUUSD__20260706..20260807_v2_htfcrt_2026_08_7de09f62/XAUUSD_events.jsonl'
bp=base/'arm_b/results/run_20261012_181416_XAUUSD__20260706..20260807_v2_htfcrt_2026_08_7de09f62/XAUUSD_events.jsonl'
tp=base/'streams/XAUUSD_crt_construction.jsonl'
events=[json.loads(x) for x in bp.read_text().splitlines()]
normalize=lambda p:[{k:v for k,v in json.loads(x).items() if k not in ('run_id','identity_status')} for x in p.read_text().splitlines()]
assert normalize(ap)==normalize(bp)
traces={x['timestamp']:x for x in map(json.loads,tp.read_text().splitlines())}
bytime={c.timestamp.isoformat():c for c in candles}
assert len(bytime)==len(candles)
offsets=collections.Counter(bytime[e['timestamp']].index-e['candle_index'] for e in events)
assert set(offsets)=={0,62},offsets
print('INDEX offsets verified; all joins use timestamps:',dict(offsets),flush=True)
configpath=root/'configs/production/v2_htfcrt_2026_08.json'
config=json.loads(configpath.read_text())
assert digest(configpath)=='3e4606692a68d6a38159231f745dd9c3ceb4cb88ddedad90bb9987cb9245de51'
from config_layer.config_builder import ConfigBuilder
cfg=ConfigBuilder.from_production('XAUUSD',version='v2_htfcrt_2026_08')
assert cfg.sl_atr_buffer==.2
assert config['backtest']['slippage_enabled'] is True
assert config['backtest']['simulated_spread_pct']==.0002
specs=config['instrument_specs']['XAUUSD'];fx=config['capital_management']['usd_to_inr_rate']
assert fx==84 and specs==dict(contract_size=100.0,lot_step=.01,lot_min=.01,lot_max=10.0)
executors={a:ExecutionEngine(cfg,sl_anchor=a,target_policy='fixed_r') for a in spec['stops']}
episodes=[];sw=None;current=None
for e in events:
 if e['event']=='SWEEP': sw=e
 if e.get('state_to')=='DISPLACEMENT' and e['event']=='STATE_TRANSITION':
  assert sw and sw['candle_index']<e['candle_index']
  current={'episode':f"D-{e['candle_index']}",'direction':sw['direction'],'sweep_timestamp':sw['timestamp'],'sweep_engine_index':sw['candle_index'],'displacement_confirmation':e['timestamp'],'retest_confirmation':None,'soft_score_approval_before_session_filter':None,'production_rejection':None}
  episodes.append(current)
 if e.get('state_to')=='RETEST' and e['event']=='STATE_TRANSITION':
  assert current;current['retest_confirmation']=e['timestamp']
 if e['event']=='FILTER_REJECTED':
  assert e['reason']=='off_session:OFF_SESSION'
  assert current and current['retest_confirmation']
  current['soft_score_approval_before_session_filter']=e['timestamp'];current['production_rejection']=e['reason']
episodes=[e for e in episodes if '2026-07-07'<=e['displacement_confirmation'][:10]<='2026-08-06']
assert len(episodes)==13
for e in episodes:
 for label in ('sweep_timestamp','displacement_confirmation','retest_confirmation','soft_score_approval_before_session_filter'):
  if e[label]:
   c=bytime[e[label]]
   e[label+'_candle']=dict(index=c.index,open=c.open,high=c.high,low=c.low,close=c.close)
 for label in spec['entries']:
  if e[label]:
   trace=traces[e[label]]
   e[label+'_atr']=trace['engine.live_context']['live_atr']
# Primary plus additional exploratory max-configured slippage sensitivity.
costs=[('expected',.5),('max_configured',1.)]
candidates=[];trades=[]
for cost_name,mult in costs:
 for entry_kind in spec['entries']:
  for anchor in spec['stops']:
   available_until={a['name']:-1 for a in spec['accounts']}
   for e in episodes:
    r={'cost_scenario':cost_name,'entry_kind':entry_kind,'stop_anchor':anchor,'episode':e['episode'],'direction':e['direction'],'status':'NO_STAGE','production_rejection':e['production_rejection'],'signal_bar_timestamp':e[entry_kind]}
    candidates.append(r)
    if not e[entry_kind]: continue
    c=bytime[e[entry_kind]];idx=c.index;d=1 if e['direction']=='LONG' else -1
    r.update(signal_raw_index=idx,available_at=(c.timestamp+datetime.timedelta(minutes=15)).isoformat(),stage_delay_bars=idx-bytime[e['displacement_confirmation']].index)
    if idx+1>=len(candles):r['status']='NO_NEXT_BAR';continue
    fillbar=candles[idx+1]
    if fillbar.timestamp!=c.timestamp+datetime.timedelta(minutes=15):
     r['status']='NEXT_BAR_GAP';continue
    atr=e[entry_kind+'_atr'];hs=config['backtest']['simulated_spread_pct']*fillbar.open/2
    slip=mult*config['backtest']['slippage_atr_fraction']*atr
    centry=hs+slip;cexit=hs+slip;entry=fillbar.open+d*centry
    disp=bytime[e['displacement_confirmation']];sc=bytime[e['sweep_timestamp']]
    direction=Direction.LONG if d==1 else Direction.SHORT
    state=EngineState(direction=direction,atr_abs=atr,displacement_candle=disp,sweep_event=SweepEvent(direction,sc.low if d==1 else sc.high,sc))
    rawstop=executors[anchor].stop_price(state)
    risk=d*(entry-rawstop)
    r.update(fill_timestamp=fillbar.timestamp.isoformat(),fill_raw_index=fillbar.index,entry_reference=fillbar.open,entry_filled=entry,atr=atr,half_spread=hs,entry_slippage=slip,entry_cost_price=centry,exit_cost_price=cexit,raw_stop=rawstop,raw_risk_distance=risk)
    if risk<=0:r['status']='INVALID_STOP_SIDE';continue
    risk_eff=max(risk,.2*atr)
    stop=entry-d*risk_eff
    reward=1.5*(risk_eff+cexit)+cexit
    target=entry+d*reward
    future=candles[idx+1:idx+41]
    if len(future)<40:r['status']='INSUFFICIENT_HORIZON';continue
    sig=Signal('XAUUSD',c.timestamp+datetime.timedelta(minutes=15),idx,'long' if d==1 else 'short',entry,1.,reward/risk_eff,risk_eff,{'decision_raw_index':idx,'fill_raw_index':idx+1,'clock':'next_open_fill_with_decision_information_cutoff'})
    adverse=AdverseFill(stop_slippage=0,model_gaps=True)
    oc=forward_walk(sig,future,max_forward=40,exit_model='intrabar_fixed',adverse_fill=adverse)
    band=forward_walk(sig,future,max_forward=40,exit_model='intrabar_fixed',adverse_fill=adverse,tie_break='observable_only')
    exitbar=future[oc.duration_candles-1]
    if oc.outcome=='SL_HIT':exitref=_stop_fill_price(exitbar,stop,sig.direction,adverse)
    elif oc.outcome=='TP_HIT':exitref=target
    else:exitref=exitbar.close
    exitfilled=exitref-d*cexit
    netmove=d*(exitfilled-entry)
    # Never book rounded outcome.rr_achieved as money.
    assert abs((d*(exitref-entry)/risk_eff)-oc.rr_achieved)<.00006
    plannedloss=risk_eff+cexit
    actual_net_rr=netmove/plannedloss
    if oc.outcome=='TP_HIT':assert math.isclose(actual_net_rr,1.5,abs_tol=1e-10)
    later_target=any((bar.high>=target if d==1 else bar.low<=target) for bar in future[oc.duration_candles:]) if oc.outcome=='SL_HIT' else False
    gaps=sum((b.timestamp-a.timestamp)>datetime.timedelta(minutes=15) for a,b in zip([c]+future,future))
    r.update(status='OPPORTUNITY',effective_stop=stop,target=target,risk_distance=risk_eff,planned_net_loss_price=plannedloss,planned_target_net_rr=1.5,outcome=oc.outcome,ambiguous=band.ambiguous,rr_band=band.rr_band,exit_timestamp=exitbar.timestamp.isoformat(),exit_raw_index=exitbar.index,exit_reference=exitref,exit_filled=exitfilled,duration_bars=oc.duration_candles,mfe_price=oc.mfe,mae_price=oc.mae,realized_net_rr=actual_net_rr,net_move=netmove,stop_then_target_later=later_target,horizon_end=future[-1].timestamp.isoformat(),horizon_clock_hours=(future[-1].timestamp+datetime.timedelta(minutes=15)-fillbar.timestamp).total_seconds()/3600,horizon_gaps=gaps,gapped_stop=(oc.outcome=='SL_HIT' and not math.isclose(exitref,stop,abs_tol=1e-8)))
    for a in spec['accounts']:
     t={**r,'account':a['name'],'starting_capital_inr':a['capital_inr'],'allocation_inr':a['allocation_inr'],'risk_budget_inr':a['allocation_inr']*a['allocation_risk']}
     lots,reason=size_trade_lots(t['risk_budget_inr'],fx,plannedloss,specs['contract_size'],specs['lot_step'],specs['lot_min'],specs['lot_max'])
     t['lots']=lots
     if lots is None:t['status']=reason
     elif fillbar.index<=available_until[a['name']]:t['status']='OVERLAP_SKIPPED'
     else:
      t['status']='FILLED';available_until[a['name']]=exitbar.index
      money=lambda x:usd_quote_pnl_inr(x,specs['contract_size'],lots,fx)
      t.update(planned_loss_inr=money(plannedloss),net_pnl_inr=money(netmove),modeled_cost_inr=money(centry+cexit),mfe_inr=money(oc.mfe),mae_inr=money(oc.mae),entry_notional_inr=money(fillbar.open),loss_exceeds_budget=(-money(netmove)>t['risk_budget_inr']+1e-6))
      assert t['planned_loss_inr']<=t['risk_budget_inr']+1e-6
     trades.append(t)
summary=[]
for cost_name,_ in costs:
 for entry_kind in spec['entries']:
  for anchor in spec['stops']:
   cs=[r for r in candidates if (r['cost_scenario'],r['entry_kind'],r['stop_anchor'])==(cost_name,entry_kind,anchor)]
   ss={'cost_scenario':cost_name,'entry_kind':entry_kind,'stop_anchor':anchor,'episodes':len(episodes),'stage_present':sum(r['status']!='NO_STAGE' for r in cs),'candidate_statuses':dict(collections.Counter(r['status'] for r in cs)),'accounts':{}}
   for a in spec['accounts']:
    ts=[t for t in trades if (t['cost_scenario'],t['entry_kind'],t['stop_anchor'],t['account'])==(cost_name,entry_kind,anchor,a['name'])]
    filled=[t for t in ts if t['status']=='FILLED']
    equity=a['capital_inr'];peak=equity;dd=0
    for t in filled:
     equity+=t['net_pnl_inr'];peak=max(peak,equity);dd=max(dd,peak-equity)
     t['capital_after_inr']=equity
    ss['accounts'][a['name']]={'filled':len(filled),'statuses':dict(collections.Counter(t['status'] for t in ts)),'outcomes':dict(collections.Counter(t['outcome'] for t in filled)),'ambiguous':sum(t['ambiguous'] for t in filled),'stop_then_target_later':sum(t['stop_then_target_later'] for t in filled),'net_pnl_inr':round(equity-a['capital_inr'],2),'modeled_cost_inr':round(sum(t['modeled_cost_inr'] for t in filled),2),'ending_equity_inr':round(equity,2),'max_realized_drawdown_inr':round(dd,2),'max_planned_loss_inr':round(max((t['planned_loss_inr'] for t in filled),default=0),2),'loss_exceeds_budget':sum(t['loss_exceeds_budget'] for t in filled),'gapped_stops':sum(t['gapped_stop'] for t in filled)}
   summary.append(ss)
def dump(name,x):(out/name).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def savecsv(name,x):
 fields=list(dict.fromkeys(k for r in x for k in r))
 with (out/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(x)
dump('signals.json',episodes);dump('summary.json',{'economic_claims_allowed':False,'production_trades':0,'episodes':len(episodes),'combinations':summary})
savecsv('candidates.csv',candidates);savecsv('trades.csv',trades)
sources=['src/config_layer/crt_engine_v2.py','src/config_layer/state_identity.py','src/research/measurement/forward_walk.py','src/core/position_sizing.py']
provenance={'source_head':spec['source_head'],'dataset_rows':len(rows),'dataset_first':rows[0]['timestamp'],'dataset_last':rows[-1]['timestamp'],'dataset_sha256':digest(data),'config_sha256':digest(configpath),'arm_a_events_sha256':digest(ap),'arm_b_events_sha256':digest(bp),'normalized_event_parity':True,'normalization_drops':['run_id','identity_status'],'trace_sha256':digest(tp),'engine_to_raw_index_offset':dict(offsets),'canonical_source_hashes':{p:digest(root/p) for p in sources},'comparison_spec_sha256':digest(out/'comparison-spec.json'),'validation':{'same_bar_outcomes_not_used_for_signal':True,'fill_bar_included_in_forward_outcomes':True,'all_opportunities_40_forward_bars':True,'tp_net_rr_exact':True,'planned_loss_within_budget':True,'money_does_not_use_rounded_rr':True},'limits':['Synthetic mean/bounded cost assumptions; no observed quotes or real fills.','Commission/swap excluded, margin unknown.','Frozen engine signal stream replay, not hypothetical-trade feedback into state machine.','All source period previously seen; no OOS economics.']}
dump('provenance.json',provenance)
print(json.dumps({'rows':len(candidates),'account_rows':len(trades),'summary':summary},indent=2))

```

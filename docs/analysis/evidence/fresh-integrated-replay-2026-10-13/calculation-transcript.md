# Reproduction transcript

One-off orchestration of existing read-only capture, admission, engine, stop and replay authorities. These are calculation transcripts, not new executable repository entry points. Run from the isolated checkout with its ignored data/model dependencies; do not rerun registration against records already present. The pre-outcome contract is preserved verbatim; later user approval and completion are recorded separately in summary.json. Nothing here authorizes live orders.

## Freeze pre-outcome window and impact manifest

```python
import pathlib,json,hashlib,datetime
root=pathlib.Path.cwd()
name='fresh-integrated-replay-2026-10-13'
files=[f'docs/analysis/{name}.md',f'docs/analysis/evidence/{name}/summary.json',f'docs/analysis/evidence/{name}/calculation-transcript.md',f'docs/analysis/evidence/{name}/replay-contract.json',f'docs/governance/build_manifests/CH-{name}.impact.json',f'docs/governance/build_manifests/CH-{name}.completion.json','assistant_project.md']
contract={'scope':'Capture current read-only broker evidence and run the existing integrated BacktestRunner; report reviewed timing/invalidation design coverage separately. No production redesign claimed.', 'evaluation_start_broker':'2026-09-28T00:00:00','evaluation_last_bar_open_broker':'2026-10-12T23:00:00','startup_start_broker':'2026-09-21T00:00:00','timeframe_minutes':15,'config_version':'v2_htfcrt_2026_08','config_sha256':hashlib.sha256((root/'configs/production/v2_htfcrt_2026_08.json').read_bytes()).hexdigest(),'source_head':'121fc82','cost_capture':'results/research/fresh_integrated_20261013/cost_capture','arms':['existing active configuration, observation off','same decisions, construction trace on'],'cost_policy':'Never infer missing slippage or commission as zero. Broker fill prices include spread/slippage already; only explicit commission and carry charged additionally. Historical model stays proxy if current capture insufficient.','minimum_reviewed_net_rr':1.5,'approved_design_implemented':False,'approval_pending':'New corpus hash-bound human clock review; do not bypass gate.','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
p=root/'results/research/fresh_integrated_20261013/replay-contract.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(contract,indent=2)+'\n')
manifest={'change_id':'CH-'+name,'objective':contract['scope'],'change_classes':['DOCUMENTATION_ONLY'],'affected_files':files,'required_checks_ack':['tests/test_current_findings.py','tests/test_doc_citations.py','tests/test_topic_docs.py'],'unknowns':[{'blocking':False,'question':'Current cost availability is being captured; no calibrated net estimate will be invented.'},{'blocking':False,'question':'Fresh replay requires pending human clock review; capture/preparation/report may proceed independently.'}],'rollback_boundary':'Revert this documentation/evidence commit only; raw captured data and runs remain ignored local occupancy.'}
mp=root/files[4];mp.write_text(json.dumps(manifest,indent=2)+'\n')
print('Frozen replay contract:',p)
print('Impact manifest:',mp)

```

## Capture commands and user review

```python
# Existing read-only tools:
# python scripts/research/xauusd_mt5_cost_calibration.py --tick-days 14 --history-days 90 --out-dir results/research/fresh_integrated_20261013/cost_capture
# python scripts/data/fetch_candles_mt5.py --pair XAUUSD --start 2026-09-21 --end 2026-10-13 --out data/mt5/fresh_integrated_20261013
# Repeat capture to /refetch and /confirmation; preserve original bytes.
# User explicitly answered "Approve broker-server clock" before ClockRecord registration.
# An optional --skip-ticks capture was preserved separately as INSUFFICIENT_DATA, never substituted for the complete tick capture.
# An initial confirmation request was not executed because automatic approval review hit a usage limit; retry after user continuation succeeded.
```

## Anonymized per-leg cost history

```python
import sys,pathlib,json,datetime,hashlib,collections
root=pathlib.Path.cwd();sys.path.insert(0,str(root/'src'));sys.path.insert(0,str(root))
from mt5_analytics.core.mt5_adapter import MT5Adapter
import MetaTrader5 as mt5
out=root/'results/research/fresh_integrated_20261013'
manifest=json.loads((out/'cost_capture/xauusd_mt5_cost_calibration_manifest_LATEST.json').read_text())
start,end=map(datetime.datetime.fromisoformat,manifest['history_window'])
def iso(t): return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat() if t else None
def anon(n): return hashlib.sha256(('fresh-cost-capture:'+str(n)).encode()).hexdigest()[:16]
with MT5Adapter() as adapter:
 deals=[d for d in adapter.history_deals_get(start,end) if d.get('symbol')=='XAUUSD']
 orders={o['ticket']:o for o in adapter.history_orders_get(start,end) if o.get('symbol')=='XAUUSD'}
 account=adapter.account_info()
 info=mt5.symbol_info('XAUUSD'); tick=mt5.symbol_info_tick('XAUUSD')
 context={'broker_company':account.get('company'),'broker_server':account.get('server'),'account_class':{0:'DEMO',1:'CONTEST',2:'REAL'}.get(account.get('trade_mode'),'UNKNOWN'),'currency':account.get('currency'),'leverage':account.get('leverage'),'server_utc_offset_seconds':adapter.server_utc_offset,'contract_size':info.trade_contract_size,'volume_min':info.volume_min,'volume_step':info.volume_step,'volume_max':info.volume_max,'execution_mode':info.trade_exemode,'filling_mode':info.filling_mode,'latest_tick_server_epoch':tick.time,'latest_tick_normalized_utc':iso(tick.time-adapter.server_utc_offset),'latest_bid':tick.bid,'latest_ask':tick.ask}
 records=[]
 for d in deals:
  o=orders.get(d.get('order'),{})
  typ=o.get('type')
  kind=next((n.removeprefix('ORDER_TYPE_') for n in dir(mt5) if n.startswith('ORDER_TYPE_') and getattr(mt5,n)==typ),'UNKNOWN')
  records.append({'deal_id':anon(d.get('ticket')),'order_id':anon(d.get('order')),'position_id':anon(d.get('position_id')),'fill_utc':iso(d.get('time')),'requested_setup_utc':iso(o.get('time_setup')),'deal_entry':d.get('entry'),'deal_type':d.get('type'),'deal_reason':d.get('reason'),'order_type':kind,'requested_price':o.get('price_open'),'fill_price':d.get('price'),'lots':d.get('volume'),'commission_usd':d.get('commission'),'fee_usd':d.get('fee'),'swap_usd':d.get('swap'),'arrival_bid_ask':None,'quote_age_ms':None,'arrival_reference_status':'UNMEASURED','request_reference_status':'UNAVAILABLE_ZERO_REQUEST_PRICE' if not o.get('price_open') else 'HISTORICAL_ORDER_REQUEST_NOT_ARRIVAL_QUOTE'})
 payload={'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'context':context,'history_window':manifest['history_window'],'deals':records,'first_fill_utc':min((x['fill_utc'] for x in records),default=None),'last_fill_utc':max((x['fill_utc'] for x in records),default=None),'entry_order_type_counts':dict(collections.Counter(x['order_type'] for x in records if x['deal_entry'] in [mt5.DEAL_ENTRY_IN,mt5.DEAL_ENTRY_INOUT]))}
 (out/'execution-leg-capture.json').write_text(json.dumps(payload,indent=2)+'\n')
 print(json.dumps({k:v for k,v in payload.items() if k!='deals'},indent=2))
 print('captured_leg_count',len(records))
 data=root/'data/mt5/fresh_integrated_20261013/XAUUSD_M15.csv'
 print('data_sha256',hashlib.sha256(data.read_bytes()).hexdigest())

```

## Freeze cutoff; preserve initial/refetch differences

```python
import pathlib,json,csv,hashlib,collections
root=pathlib.Path.cwd();out=root/'results/research/fresh_integrated_20261013'
raw=root/'data/mt5/fresh_integrated_20261013/refetch/XAUUSD_M15.csv'
rows=list(csv.DictReader(raw.open()))
contract=json.loads((out/'replay-contract.json').read_text())
keep=[r for r in rows if contract['startup_start_broker'].replace('T',' ')<=r['timestamp']<=contract['evaluation_last_bar_open_broker'].replace('T',' ')]
dest=root/'data/mt5/XAUUSD_W2026-09-21-to-2026-10-12.csv'
with dest.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['timestamp','open','high','low','close','volume']);w.writeheader();w.writerows(keep)
h=hashlib.sha256(dest.read_bytes()).hexdigest()
initial=list(csv.DictReader((root/'data/mt5/fresh_integrated_20261013/XAUUSD_M15.csv').open()))
by={r['timestamp']:r for r in rows}
changed=[r['timestamp'] for r in initial if by.get(r['timestamp'])!=r]
print('REFETCH_CHANGED_OVERLAP',[(t,next(r for r in initial if r['timestamp']==t),by[t]) for t in changed])
evaluation=[r for r in keep if r['timestamp']>=contract['evaluation_start_broker'].replace('T',' ')]
legs=json.loads((out/'execution-leg-capture.json').read_text())
summary={'status':'CAPTURED_REPLAY_PENDING_CLOCK_REVIEW','dataset':{'path':str(dest.relative_to(root)).replace('\\','/'),'sha256':h,'rows':len(keep),'startup_rows':len(keep)-len(evaluation),'evaluation_rows':len(evaluation),'first':keep[0]['timestamp'],'last':keep[-1]['timestamp'],'initial_fetch_rows':len(initial),'refetch_rows':len(rows),'overlap_ohlcv_changes':changed,'raw_refetch_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'excluded_after_fixed_cutoff':len(rows)-len(keep),'clock':'MT5_SERVER_NY_DST','clock_review':'PENDING','no_forming_bar':True},'cost_capture':{'ticks':2967116,'median_spread_usd_oz':0.09,'p90_spread_usd_oz':0.11,'commission_usd_oz_side':0.04,'commission_positions':11,'entry_stop_slippage_median_usd_oz':0.09,'entry_stop_slippage_p90_usd_oz':0.32,'entry_stop_fills':7,'market_slippage_measurable_fills':0,'market_entries_with_zero_request_price':4,'first_fill_utc':legs['first_fill_utc'],'last_fill_utc':legs['last_fill_utc'],'history_is_new_fills':False,'swap_long_usd_oz_night':-0.5759,'swap_short_usd_oz_night':0.39793,'triple_swap_weekday':'Wednesday','protective_sl_exit_slippage':'UNMEASURED_SEPARATELY','tp_market_exit_slippage':'UNMEASURED','arrival_quote_reference':'UNMEASURED','broker':legs['context']['broker_server'],'account_class':legs['context']['account_class']},'deal_entry_reason_type_counts':dict(collections.Counter(str((x['deal_entry'],x['deal_reason'],x['order_type'])) for x in legs['deals'])),'scope':contract['scope'],'validation_baseline':{'construction_floor_passed':136,'construction_floor_failed':1,'failure':'tests/test_session_log.py::test_session_log_entry_count_is_bounded'}}
(out/'capture-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))

```

## Confirm input and extend construction manifest

```python
import pathlib,json,csv,hashlib
root=pathlib.Path.cwd();out=root/'results/research/fresh_integrated_20261013'
s=json.loads((out/'capture-summary.json').read_text());contract=json.loads((out/'replay-contract.json').read_text())
p=root/s['dataset']['path']; initial=list(csv.DictReader(p.open()))
confirm=list(csv.DictReader((root/'data/mt5/fresh_integrated_20261013/confirmation/XAUUSD_M15.csv').open()))
confirm=[r for r in confirm if r['timestamp']<=contract['evaluation_last_bar_open_broker'].replace('T',' ')]
assert initial==confirm, 'Final frozen closed candles changed on confirmation'
print('CONFIRMED',len(initial),'rows sha256',hashlib.sha256(p.read_bytes()).hexdigest())
idx=json.loads((root/'docs/governance/dataset_identity_registry.json').read_text())
for item in idx['datasets']:
 rec=json.loads((root/item['record']).read_text());art=rec['canonical_artifact'];print('DEPENDENCY',art['path'],'present',(root/art['path']).exists(),'original_present',(pathlib.Path('D:/Tradelatest')/art['path']).exists())
mp=root/'docs/governance/build_manifests/CH-fresh-integrated-replay-2026-10-13.impact.json'
m=json.loads(mp.read_text());m['change_classes']=['DOCUMENTATION_ONLY','CORPUS_AUTHORITY_CHANGE']
extras=['configs/data_provenance/ohlcv_clock_registry.json','docs/governance/dataset_identity_registry.json','docs/governance/datasets/XAUUSD_MT5_FRESH_20260921_20261012.json','docs/governance/CORPUS_AUTHORITY.md']
m['affected_files']+=extras
classes=json.loads((root/'docs/governance/change_contracts.json').read_text())['change_classes']
m['required_checks_ack']=sorted(set(c for cls in m['change_classes'] for c in classes[cls]['required_checks']))
m['unknowns']=[{'blocking':False,'question':'Human approved broker-server clock in this chat. The final input was confirmed unchanged. Market-entry/protective-SL/market-exit slippage remains unmeasured separately; report proxy sensitivity only.'}]
m['rollback_boundary']='Revert documentation and new corpus/clock binding together; keep existing binding records and production configuration unchanged.'
mp.write_text(json.dumps(m,indent=2)+'\n')
s['dataset']['clock_review']='USER_APPROVED_2026_10_13';s['dataset']['confirmation_equal']=True
(out/'capture-summary.json').write_text(json.dumps(s,indent=2)+'\n')

```

## Register approved clock / research dataset; run integrity checks

```python
import pathlib,json,copy,datetime,sys
root=pathlib.Path.cwd();sys.path.insert(0,str(root/'src'))
out=root/'results/research/fresh_integrated_20261013';summary=json.loads((out/'capture-summary.json').read_text());d=summary['dataset'];dsid='XAUUSD_MT5_FRESH_20260921_20261012'
record=copy.deepcopy(json.loads((root/'docs/governance/datasets/XAUUSD_MT5_W20260803_20260923.json').read_text()))
record['dataset_id']=dsid;record['legacy_rewrite_target']=False
record['canonical_artifact'].update(path=d['path'],sha256=d['sha256'],rows=d['rows'],start=d['first'].replace(' ','T'),end=d['last'].replace(' ','T'))
record['timeframes']['M15'].update(path=d['path'],sha256=d['sha256'],rows=d['rows'],start=d['first'].replace(' ','T'),end=d['last'].replace(' ','T'))
for tf,slot in record['timeframes'].items():
 if tf!='M15': slot['parent_sha256']=d['sha256']
record['forensic_paths']=['data/mt5/fresh_integrated_20261013/XAUUSD_M15.csv','data/mt5/fresh_integrated_20261013/refetch/XAUUSD_M15.csv','data/mt5/fresh_integrated_20261013/confirmation/XAUUSD_M15.csv']
record['notes']=['Research replay binding, not dataset approval or production promotion. Evaluation: September28 through October12 23:00 broker-label open; preceding460bars are startup context.','Native MT5 capture via existing fetcher; user explicitly approved broker-server clock on2026-10-13. Final1469-row closed-bar input confirmed unchanged on subsequent fetch. Initial cache/refetch revisions preserved in acquisition audit.','Fresh means later than the July/August comparison, not untouched by every repository experiment.']
rel='docs/governance/datasets/'+dsid+'.json'
(root/rel).write_text(json.dumps(record,indent=2)+'\n')
idxp=root/'docs/governance/dataset_identity_registry.json';idx=json.loads(idxp.read_text());assert not any(x['dataset_id']==dsid for x in idx['datasets']);idx['datasets'].append({'dataset_id':dsid,'record':rel,'symbol':'XAUUSD','canonical_timeframe':'M15'});idxp.write_text(json.dumps(idx,indent=2)+'\n')
clockp=root/'configs/data_provenance/ohlcv_clock_registry.json';clock=json.loads(clockp.read_text());assert not any(x['path']==d['path'] for x in clock['records'])
clock['records'].append({'path':d['path'],'sha256':d['sha256'],'timezone':'MT5_SERVER_NY_DST','user_reviewed':True,'reviewed_by':'user-approved-broker-server-clock-2026-10-13','reviewed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'detector':None,'notes':'Explicit user reply: Approve broker-server clock. Same native MT5 fetcher family as earlier replay; detected live server-UTC offset+10800s. Frozen1469 closed candles verified unchanged on confirmation. No UTC relabeling or production session filter change.'})
clockp.write_text(json.dumps(clock,indent=2)+'\n')
doc=root/'docs/governance/CORPUS_AUTHORITY.md'
with doc.open('a',encoding='utf-8') as f: f.write('\n## Fresh-period research binding — 2026-10-13\n\n[XAUUSD_MT5_FRESH_20260921_20261012](datasets/XAUUSD_MT5_FRESH_20260921_20261012.json) binds1469 native M15 candles, September21 through October12 23:00 broker-label open. September28 onward is the predeclared evaluation period;460 prior candles provide startup context. The user approved the broker-server clock. This is a hash-bound UNRESOLVED research input, not economic approval or replacement of any existing dataset. See [capture and replay report](../analysis/fresh-integrated-replay-2026-10-13.md).\n')
from data_ingestion.dataset_registry import admit_csv_path
from data_ingestion.clock_registry import require_reviewed_clock
from data_ingestion.dataset_integrity import validate_dataset
ad=admit_csv_path(d['path'],'XAUUSD');assert ad.dataset_id==dsid and not ad.rewritten
clockrecord=require_reviewed_clock(ad.filepath)
report=validate_dataset(ad.filepath,instrument='XAUUSD',bar_minutes=15,write_report=False,raise_on_fail=False)
(out/'dataset-integrity.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
print('ADMITTED',ad)
print('CLOCK',clockrecord.timezone,clockrecord.reviewed_by)
print('INTEGRITY',report['decision'],report['hard_failures'],report['warnings'])
assert report['decision']!='REJECT',report

```

## Existing integrated replay, observer off/on

```python
import sys,pathlib,json,copy
root=pathlib.Path.cwd();sys.path.insert(0,str(root/'src'))
from utils.isolated_config_root import build_config_root,run_backtest
base=root/'results/research/fresh_integrated_20261013';contract=json.loads((base/'replay-contract.json').read_text());summary=json.loads((base/'capture-summary.json').read_text())
old=json.loads((root/'results/replay_day1_20261012/active_config_trace/arm_b/configs/production/v2_htfcrt_2026_08.json').read_text())
print('DATA',summary['dataset']['path'],'ROWS',summary['dataset']['rows'],'SHA256',summary['dataset']['sha256'],flush=True)
result={}
for arm,enabled in [('arm_a',False),('arm_b',True)]:
 def mutate(cfg):
  for section in ['bar_structure_snapshot','crt_construction_trace']:
   if section in old:
    cfg[section]=copy.deepcopy(old[section]);cfg[section]['enabled']=enabled;cfg[section]['output_dir']=str(base/'streams');cfg[section]['per_run_dir']=False
 rroot=build_config_root(root,base/'arms'/arm,contract['config_version'],mutate_config=mutate)
 print('START',arm,flush=True)
 result[arm]=str(run_backtest(root,rroot,summary['dataset']['path'],'XAUUSD',python=sys.executable))
 (base/'arm-paths.json').write_text(json.dumps(result,indent=2)+'\n')
 print('DONE',arm,result[arm],flush=True)

```

## Canonical cost model and output-hash verification

```python
import sys,pathlib,json,hashlib,dataclasses,math,collections
root=pathlib.Path.cwd();sys.path.insert(0,str(root/'src'))
from research.costs import ComponentCostModel,ENTRY_SLIP_PROXY_FROM_STOP
from core.position_sizing import size_trade_lots,usd_quote_pnl_inr
out=root/'results/research/fresh_integrated_20261013'
mp=out/'cost_capture/xauusd_mt5_cost_calibration_manifest_20261012T203722Z.json'
manifest=json.loads(mp.read_text())
for k,v in manifest['outputs'].items():
 if not k.endswith('_sha256'): assert hashlib.sha256(pathlib.Path(v).read_bytes()).hexdigest()==manifest['outputs'][k+'_sha256'],k
m=ComponentCostModel.from_manifest(manifest,instrument='XAUUSD',source=str(mp)+' sha256='+hashlib.sha256(mp.read_bytes()).hexdigest())
assert m.entry_slippage_basis==ENTRY_SLIP_PROXY_FROM_STOP
assert math.isclose(m.cost_price(exit_kind='SL_HIT'),.35)
assert math.isclose(m.cost_price(exit_kind='TP_HIT'),.26)
audit={'manifest_sha256':hashlib.sha256(mp.read_bytes()).hexdigest(),'output_hashes_verified':True,'component_model':dataclasses.asdict(m),'same_day_proxy_round_trip':{'SL_HIT':m.cost_price(exit_kind='SL_HIT'),'LIMIT_STYLE_TP_HIT':m.cost_price(exit_kind='TP_HIT')},'cost_provenance_limits':['Entry slippage is PROXY_FROM_STOP, not newly measured market execution.','STOP sample is7 entry STOP fills on2026-08-06, not protective SL exits.','TP limit-style0.26 is conditional; triggered-market TP/timeout requires an exit-slippage proxy or remains unknown.','Current contract swap rates do not establish historical nightly debits or exact rollover time.','Spread sample overlaps the replay evaluation period; descriptive cost sensitivity, not a sealed live cost forecast.'],'example_R0_5':{'cL':.35,'cW_limit':.26,'minimum_quote_reward':1.5*(5+.35)+.26,'target_at_long_E0_4000':4000+1.5*(5+.35)+.26}}
(out/'cost-model-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps(audit,indent=2))

```

## Sequential candle/state parity and causal rejected-setup trace

```python
import sys,pathlib,json,csv,hashlib,collections,datetime,dataclasses,copy
root=pathlib.Path.cwd();sys.path.insert(0,str(root/'src'))
from config_layer.crt_engine_v2 import Candle,EngineState,SweepEvent,ExecutionEngine,Direction
from config_layer.config_builder import ConfigBuilder
base=root/'results/research/fresh_integrated_20261013'
paths={k:pathlib.Path(v) for k,v in json.loads((base/'arm-paths.json').read_text()).items()}
readlines=lambda p:[json.loads(l) for l in p.read_text().splitlines()]
drop=lambda r,ks:{k:v for k,v in r.items() if k not in ks}
aevents=readlines(paths['arm_a']/'XAUUSD_events.jsonl');events=readlines(paths['arm_b']/'XAUUSD_events.jsonl')
assert [drop(x,{'run_id','identity_status'}) for x in aevents]==[drop(x,{'run_id','identity_status'}) for x in events]
assert [drop(x,{'run_id'}) for x in readlines(paths['arm_a']/'XAUUSD_crt_telemetry.jsonl')]==[drop(x,{'run_id'}) for x in readlines(paths['arm_b']/'XAUUSD_crt_telemetry.jsonl')]
summaries={k:json.loads((p/'XAUUSD_summary.json').read_text()) for k,p in paths.items()}
assert drop(summaries['arm_a'],{'run_id','artifact_timestamp'})==drop(summaries['arm_b'],{'run_id','artifact_timestamp'})
trace=readlines(base/'streams/XAUUSD_crt_construction.jsonl');snap=readlines(base/'streams/XAUUSD_bar_structure.jsonl')
capture=json.loads((base/'capture-summary.json').read_text())
rows=list(csv.DictReader((root/capture['dataset']['path']).open()))
cs=[Candle(datetime.datetime.fromisoformat(r['timestamp']),*[float(r[k]) for k in ['open','high','low','close','volume']],index=i) for i,r in enumerate(rows)]
by={c.timestamp.isoformat():c for c in cs};tr={r['timestamp']:r for r in trace};bs={r['timestamp']:r for r in snap}
assert len(trace)==len(snap)==len(rows)==1469
assert set(by)==set(tr)==set(bs)
for c in cs:
 r=bs[c.timestamp.isoformat()]
 assert all(float(r[k])==getattr(c,k) for k in ['open','high','low','close','volume'])
cut='2026-09-28T00:00:00';ev=[r for r in trace if r['timestamp']>=cut];ee=[r for r in events if r['timestamp']>=cut]
cfg=ConfigBuilder.from_production('XAUUSD',version='v2_htfcrt_2026_08')
ex={a:ExecutionEngine(cfg,sl_anchor=a,target_policy='fixed_r') for a in ['displacement','sweep_extreme']}
episodes=[];sw=None;current=None
for e in events:
 if e['event']=='SWEEP': sw=e
 if e['event']=='STATE_TRANSITION' and e['state_to']=='DISPLACEMENT':
  assert sw and sw['timestamp']<e['timestamp']
  current={'id':'D-'+str(e['candle_index']),'direction':sw['direction'],'sweep_timestamp':sw['timestamp'],'displacement_timestamp':e['timestamp'],'retest_timestamp':None,'rejection_timestamp':None,'rejection_reason':None}
  episodes.append(current)
 if e['event']=='STATE_TRANSITION' and e['state_to']=='RETEST':
  assert current;current['retest_timestamp']=e['timestamp']
 if e['event']=='FILTER_REJECTED':
  assert current and current['retest_timestamp'];current['rejection_timestamp']=e['timestamp'];current['rejection_reason']=e['reason']
episodes=[e for e in episodes if e['displacement_timestamp']>=cut]
for e in episodes:
 dc=by[e['displacement_timestamp']];sc=by[e['sweep_timestamp']]
 direction=Direction(e['direction']);d=1 if direction==Direction.LONG else -1
 atr=tr[e['displacement_timestamp']]['engine.live_context']['live_atr']
 st=EngineState(direction=direction,atr_abs=atr,displacement_candle=dc,sweep_event=SweepEvent(direction,sc.low if d==1 else sc.high,sc))
 e['frozen_atr']=atr;e['frozen_stops']={k:eng.stop_price(st) for k,eng in ex.items()}
 if e['retest_timestamp']:
  rt=by[e['retest_timestamp']];approval=by[e['rejection_timestamp']]
  assert bs[e['retest_timestamp']]['crt_displacement_candle_index']==next(x['candle_index'] for x in events if x['timestamp']==e['displacement_timestamp'] and x.get('state_to')=='DISPLACEMENT')
  e['age_bars']=rt.index-dc.index;e['age_hours']=(rt.timestamp-dc.timestamp).total_seconds()/3600
  e['first_closed_breaches']={}
  for anchor,stop in e['frozen_stops'].items():
   hits=[c for c in cs[dc.index+1:rt.index+1] if d*(c.close-stop)<=0]
   e['first_closed_breaches'][anchor]=({'bar_open':hits[0].timestamp.isoformat(),'known_at':(hits[0].timestamp+datetime.timedelta(minutes=15)).isoformat(),'close':hits[0].close,'level':stop} if hits else None)
  before=bs[e['retest_timestamp']]
  e['retest_reference_entry']=rt.close
  e['confirmation_available_at']=(approval.timestamp+datetime.timedelta(minutes=15)).isoformat()
  e['actual_entry']=None;e['actual_sl']=None;e['actual_tp']=None;e['actual_lots']=0
  e['frozen_opposite_range_boundary_at_displacement']=bs[e['displacement_timestamp']]['crt_range_h_ref' if d==1 else 'crt_range_l_ref']
  e['quoted_geometry_diagnostic']={}
  for anchor,eng in ex.items():
   st.atr_abs=tr[e['rejection_timestamp']]['engine.live_context']['live_atr']
   stop=eng.stop_price(st);risk=d*(rt.close-stop)
   boundary=e['frozen_opposite_range_boundary_at_displacement'];reward=d*(boundary-rt.close)
   e['quoted_geometry_diagnostic'][anchor]={'entry_basis':'rejected legacy retest-close reference, not executable fill','stop_at_confirmation_atr':stop,'correct_side_risk':risk,'structural_target_reference':boundary,'structural_reward':reward,'same_day_single_target_net_rr_limit_proxy':((reward-.26)/(risk+.35) if risk>0 and reward>0 else None),'not_an_executed_trade':True}
pairs=collections.Counter((r['engine_state_after'],r['ontology_state']) for r in ev)
capture['status']='CURRENT_PATH_INTEGRATED_REPLAY_COMPLETE'
capture['replay']={'arms':{k:str(v) for k,v in paths.items()},'evaluation_states':dict(collections.Counter(r['engine_state_after'] for r in ev)),'evaluation_actions':dict(collections.Counter(r['engine_action'] for r in ev)),'evaluation_events':dict(collections.Counter(e['event'] for e in ee)),'state_pairs':[{'engine':a,'resolver':b,'bars':n} for (a,b),n in sorted(pairs.items())],'state_agreement':sum(n for (a,b),n in pairs.items() if a==b),'state_disagreement':sum(n for (a,b),n in pairs.items() if a!=b),'normalized_events_equal':True,'normalized_telemetry_equal':True,'normalized_summary_equal':True,'event_normalization_drops':['run_id','identity_status'],'summary_normalization_drops':['run_id','artifact_timestamp'],'construction_rows':len(trace),'bar_snapshot_rows':len(snap),'all_snapshots_match_raw_ohlcv':True,'approved_trades':0,'filled_trades':0,'hypothetical_accounts':{'A':{'initial_inr':1000000,'final_inr':1000000,'fills':0},'B':{'initial_inr':100000,'final_inr':100000,'fills':0}},'zero_trade_risk_metrics':'Win rate, expectancy and profit factor are undefined; summary profit_factor999 is a sentinel, not evidence.','costs_changed_in_runtime':False,'reviewed_design_implemented':False,'episodes':episodes}
capture['cost_model_audit']=json.loads((base/'cost-model-audit.json').read_text())
capture['source_hashes']={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ['src/config_layer/crt_engine_v2.py','src/runtime/backtest_v2.py','src/features/feature_pipeline.py','src/features/crt_state_resolver.py','src/research/costs.py','configs/production/v2_htfcrt_2026_08.json']}
capture['artifact_hashes']={str(p.relative_to(root)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in [base/'streams/XAUUSD_crt_construction.jsonl',base/'streams/XAUUSD_bar_structure.jsonl',base/'execution-leg-capture.json',base/'replay-contract.json',*[p/f'XAUUSD_{typ}' for p in paths.values() for typ in ['events.jsonl','crt_telemetry.jsonl','summary.json']]]}
capture['limits']=['The existing full BacktestRunner was replayed. The approved frozen-sweep invalidation, expiry precedence, next-quote entry and1.5netRR admission have not been implemented.','No fills exercise downstream fusion/planner/sizing/exit behavior; do not claim nonzero-trade parity or calibrated profitability.','Costs were captured and audited separately; existing G1/G2 costs remain the runtime cost model. Zero fills provide nothing to reprice.','The earlier week warms state but is excluded from the1009-bar evaluation counts.','No global untouched/OOS assertion; no whole-chart ideal trade total.','Neither actual entry nor realized TP/SL exists for rejected setups; quoted geometry is an audit only.']
assert capture['replay']['approved_trades']==summaries['arm_b']['approved_trades']==0
assert len(episodes)==6
assert sum(bool(e['retest_timestamp']) for e in episodes)==2
(base/'integrated-summary.json').write_text(json.dumps(capture,indent=2)+'\n')
print(json.dumps({k:v for k,v in capture['replay'].items() if k not in ['episodes','state_pairs']},indent=2))
print('RETEST_EPISODES',json.dumps([e for e in episodes if e['retest_timestamp']],indent=2))

```

## Frozen-sweep geometry diagnostic

```python
import pathlib,json,sys,math
root=pathlib.Path.cwd();base=root/'results/research/fresh_integrated_20261013';s=json.loads((base/'integrated-summary.json').read_text())
for e in s['replay']['episodes']:
 if e['retest_timestamp']:
  d=1 if e['direction']=='LONG' else -1;entry=e['retest_reference_entry'];target=e['frozen_opposite_range_boundary_at_displacement'];stop=e['frozen_stops']['sweep_extreme']
  risk=d*(entry-stop);reward=d*(target-entry)
  e['reviewed_frozen_sweep_geometry_diagnostic']={'reference_entry':entry,'frozen_sweep_stop':stop,'opposite_boundary_reference':target,'risk':risk,'reward':reward,'net_rr_limit_style_proxy':(reward-.26)/(risk+.35),'net_rr_market_exit_stop_proxy':(reward-.35)/(risk+.35),'pre_retest_closed_breach':e['first_closed_breaches']['sweep_extreme'],'admitted_trade':False,'limitation':'Retrospective geometry diagnostic at rejected legacy entry reference; no next-quote fill, parent/objective revalidation, carry or full state feedback.'}
# Hourly spread tail measured by the existing capture.
import csv
hour=list(csv.DictReader((base/'cost_capture/spread_by_hour_20261012T203722Z.csv').open()))
s['cost_capture']['utc20_spread_p90']=float(next(r for r in hour if r['hour_utc']=='20')['p90_spread_usd']) if 'hour_utc' in hour[0] else None
(base/'integrated-summary.json').write_text(json.dumps(s,indent=2)+'\n')
print('FROZEN_SWEEP_GEOMETRY',[(e['id'],e.get('reviewed_frozen_sweep_geometry_diagnostic')) for e in s['replay']['episodes'] if e['retest_timestamp']])
print('HOUR_HEADER',hour[0].keys())

```

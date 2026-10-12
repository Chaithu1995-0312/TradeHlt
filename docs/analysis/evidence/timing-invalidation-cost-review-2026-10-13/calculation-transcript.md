# Calculation transcript

Source audit and causal breach trace. No new strategy outcome replay. Requires the saved ignored source dataset/trace streams. Historical costs are conditional declarations, not newly verified broker measurements.

```python
import pathlib,json,csv,sys,hashlib
from datetime import datetime
root=pathlib.Path.cwd();sys.path.insert(0,str(root/'src'))
from config_layer.crt_engine_v2 import Candle,EngineState,SweepEvent,ExecutionEngine,Direction
from config_layer.config_builder import ConfigBuilder
from research.costs import xau_measured_cost_model
p=root/'data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv'
rows=list(csv.DictReader(p.open()));print('DATA',p,'rows',len(rows),'sha',hashlib.sha256(p.read_bytes()).hexdigest())
cs=[Candle(datetime.fromisoformat(r['timestamp']),*[float(r[k]) for k in ('open','high','low','close','volume')],index=i) for i,r in enumerate(rows)]
bytime={c.timestamp.isoformat():c for c in cs}
tracepath=root/'results/replay_day1_20261012/active_config_trace/streams/XAUUSD_crt_construction.jsonl'
traces={x['timestamp']:x for x in map(json.loads,tracepath.read_text().splitlines())}
sig=json.loads((root/'docs/analysis/evidence/entry-stop-comparison-2026-10-13/signals.json').read_text())
cfg=ConfigBuilder.from_production('XAUUSD',version='v2_htfcrt_2026_08')
cost=xau_measured_cost_model()
print('Historical-code-model price costs',{k:cost.cost_price(exit_kind=k) for k in ('TP_HIT','SL_HIT','TIMEOUT')})
breaches=[]
for e in sig:
 if not e['retest_confirmation']:continue
 d=1 if e['direction']=='LONG' else -1
 disp=bytime[e['displacement_confirmation']];sw=bytime[e['sweep_timestamp']];rt=bytime[e['retest_confirmation']]
 print('EPISODE',e['episode'],'D',disp.timestamp,'RETEST',rt.timestamp,'hours',(rt.timestamp-disp.timestamp).total_seconds()/3600)
 for a in ('displacement','sweep_extreme'):
  ex=ExecutionEngine(cfg,sl_anchor=a,target_policy='fixed_r')
  st=EngineState(direction=Direction.LONG if d==1 else Direction.SHORT,atr_abs=e['displacement_confirmation_atr'],displacement_candle=disp,sweep_event=SweepEvent(Direction.LONG if d==1 else Direction.SHORT,sw.low if d==1 else sw.high,sw))
  frozen=ex.stop_price(st);first={}
  for c in cs[disp.index+1:rt.index+1]:
   st.atr_abs=traces[c.timestamp.isoformat()]['engine.live_context']['live_atr']
   dyn=ex.stop_price(st)
   for typ,level in (('frozen',frozen),('dynamic',dyn)):
    for mode,px in (('close',c.close),('wick',c.low if d==1 else c.high)):
     if d*(px-level)<=0 and typ+'_'+mode not in first:first[typ+'_'+mode]={'time':c.timestamp.isoformat(),'price':px,'level':level,'age_bars':c.index-disp.index}
  print(a,'frozen_level',frozen,json.dumps(first))
  breaches.append({'episode':e['episode'],'direction':e['direction'],'displacement_time':disp.timestamp.isoformat(),'retest_time':rt.timestamp.isoformat(),'retest_age_bars':rt.index-disp.index,'retest_age_hours':(rt.timestamp-disp.timestamp).total_seconds()/3600,'anchor':a,'frozen_invalidation':frozen,'first_breaches':first})
ts=list(csv.DictReader((root/'docs/analysis/evidence/entry-stop-comparison-2026-10-13/trades.csv').open()))
rr=[r for r in ts if r['cost_scenario']=='expected' and r['entry_kind']=='displacement_confirmation' and r['stop_anchor']=='displacement' and r['account']=='B' and r['status']=='FILLED']
import statistics
v=[float(r['entry_cost_price'])+float(r['exit_cost_price']) for r in rr]
print('Old roundtrip min median max',min(v),statistics.median(v),max(v),'ratios to historical SL .35',[round(x/.35,2) for x in (min(v),statistics.median(v),max(v))])

from fractions import Fraction as F
out=root/'docs/analysis/evidence/timing-invalidation-cost-review-2026-10-13';out.mkdir(parents=True,exist_ok=True)
oldcost={'min':min(v),'median':statistics.median(v),'max':max(v)}
profilepath=root/'configs/research/measurement_contracts/metals_mt5.v1.json'
profile=json.loads(profilepath.read_text())['surface_defaults']['costs']['calibration']
manifest=profile['source_manifest']
assert not (root/manifest).exists() and not (pathlib.Path('D:/Tradelatest')/manifest).exists()
examples={}
for name,win,loss in [('previous_mean',F('1.8'),F('1.8')),('historical_demo_proxy',F('.26'),F('.35'))]:
 target=F('1.5')*(F('5')+loss)+win
 assert (target-win)/(F('5')+loss)==F('1.5')
 examples[name]={'raw_reference_entry':4000,'raw_stop_long':3995,'raw_risk':5,'cost_win':float(win),'cost_loss':float(loss),'required_reference_reward':float(target),'target_long':float(F('4000')+target),'net_target_reward':float(target-win),'ordinary_net_stop_loss':float(F('5')+loss),'net_reward_to_net_loss':1.5}
trace={'economic_claims_allowed':False,'basis':'one-off source audit and causal prior-breach trace; no new strategy P&L replay','data_rows':len(rows),'data_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cost_model_source':'research.costs.xau_measured_cost_model','historical_factory_costs':{k:cost.cost_price(exit_kind=k) for k in ('TP_HIT','SL_HIT','TIMEOUT')},'historical_profile_calibration':profile,'source_manifest_present_in_isolated':False,'source_manifest_present_in_shared':False,'old_primary_roundtrip_price_cost_13_early_entries':oldcost,'ratio_old_median_to_historical_stop':oldcost['median']/.35,'ratio_old_median_to_historical_limit_target':oldcost['median']/.26,'invalidation_breaches':breaches,'examples':examples,'source_hashes':{q:hashlib.sha256((root/q).read_bytes()).hexdigest() for q in ('src/config_layer/crt_engine_v2.py','src/runtime/backtest_v2.py','src/research/costs.py','configs/research/measurement_contracts/metals_mt5.v1.json','configs/production/v2_htfcrt_2026_08.json')},'limitations':['Historical demo profile is declared measured but original calibration manifest is absent here.','Market entry slippage proxy from n=7 stop fills, not market fill measurement.','No live costs or current broker fill behavior verified.','TIMEOUT factory uses no stop slip; market-close exit needs separate calibration.','Both proposed-anchor invalidation checks are design hypotheses, not newly activated engine behavior.']}
(out/'trace.json').write_text(json.dumps(trace,indent=2)+'\n',encoding='utf-8')
assert all(b['first_breaches']['frozen_close']['time']<b['retest_time'] and b['first_breaches']['dynamic_close']['time']<b['retest_time'] for b in breaches)
print('PASS: both late episodes breached both frozen and dynamic stop anchors before retest; exact net-RR examples verified.')

```

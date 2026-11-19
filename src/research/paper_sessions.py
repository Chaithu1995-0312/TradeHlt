"""Forward research-paper sandbox. Public BTCUSDT/M15 data only; no venue orders."""
from __future__ import annotations
import dataclasses
from datetime import datetime, timezone
import hashlib
import json
import math
import os
import re
import threading
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from src.control_plane.research_execution import ROOT, _config, _write, account_context
from uat.safety_state import entry_guard, SafetyError

OUTPUT=ROOT/'results/paper_sessions'
_sessions={}
_lock=threading.RLock()
POLICY=ROOT/'configs/research/dashboard_operations.json'


def load_policy():
    policy=json.loads(POLICY.read_text(encoding='utf-8'))
    if (policy.get('schema')!=1 or policy.get('instrument')!='BTCUSDT' or policy.get('timeframe')!='M15'
            or policy.get('direction')!='LONG' or policy.get('order_venue')!='PAPER_ONLY'):
        raise ValueError('Unsupported paper profile; funded venues are unreachable')
    for key in ('poll_seconds','request_timeout_seconds','history_limit','max_quote_age_ms','max_quote_future_ms','max_signal_age_seconds'):
        if type(policy.get(key)) not in (int,float) or not math.isfinite(policy[key]) or policy[key]<=0:
            raise ValueError('Missing/invalid paper policy: '+key)
    if type(policy['history_limit']) is not int or not 100<=policy['history_limit']<=1000:
        raise ValueError('Paper history limit must fit the supported market-data request')
    return policy


def policy_hash():
    return hashlib.sha256(POLICY.read_bytes()).hexdigest()


class PublicMarket:
    """Binance market-data-only host: no credentials and no trading endpoints."""
    def __init__(self,policy=None):
        self.policy=policy or load_policy()

    def get(self,path,**params):
        if path not in ('klines','trades'): raise ValueError('Not a market-data endpoint')
        with urlopen('https://data-api.binance.vision/api/v3/'+path+'?'+urlencode(params),timeout=self.policy['request_timeout_seconds']) as response:
            raw=response.read(2*1024*1024+1)
        if len(raw)>2*1024*1024: raise ValueError('Market response too large')
        return json.loads(raw)

    def poll(self):
        import pandas as pd
        candles=self.get('klines',symbol='BTCUSDT',interval='15m',limit=self.policy['history_limit'])
        tick=self.get('trades',symbol='BTCUSDT',limit=1)[-1]
        now_ms=time.time()*1000
        if not -self.policy['max_quote_future_ms']<=now_ms-int(tick['time'])<=self.policy['max_quote_age_ms']:
            raise ValueError('Market trade timestamp stale or in the future')
        rows=[{'timestamp':pd.Timestamp(int(row[0]),unit='ms'),
               **{k:float(row[j]) for k,j in [('open',1),('high',2),('low',3),('close',4),('volume',5)]}}
              for row in candles if int(row[6])<now_ms]
        price=float(tick['price'])
        if not math.isfinite(price) or price<=0 or not rows: raise ValueError('Invalid market data')
        return rows,price,datetime.fromtimestamp(int(tick['time'])/1000,timezone.utc).replace(tzinfo=None)


def _id(value):
    if not isinstance(value,str) or not re.fullmatch('[a-f0-9]{64}',value): raise ValueError('Invalid paper session identity')
    return value


class Session:
    def __init__(self,record,config,market=None):
        from src.research.strategy_execution import make_journal
        from src.control_plane.research_capabilities import research_capabilities
        from strategies.strategy_orchestrator import _STRATEGY_CLASSES
        self.record=record;self.config=config;self.policy=load_policy();self.market=market or PublicMarket(self.policy)
        self.journal=make_journal(config,'BTCUSDT')
        self.stop=threading.Event();self.mutex=threading.RLock();self.pending=None;self.trade=None
        caps=research_capabilities();strategy=next(s for s in caps['strategies'] if s['id']==record['strategy_id'])
        sections=strategy['rules']['settings']
        if len(sections)!=1 or not sections[0]['available']: raise ValueError('Unresolved strategy configuration')
        self.strategy=_STRATEGY_CLASSES[record['strategy_id']]('BTCUSDT','M15',config=sections[0]['values'])
        if record.get('open_position'):
            from runtime.backtest_v2 import TradeRecord, TradePathStats
            values=dict(record['open_position'])
            for key in ('opened_at','closed_at'):
                if values.get(key): values[key]=datetime.fromisoformat(values[key])
            values['path']=TradePathStats(**values['path'])
            self.journal.open_trade=TradeRecord(**values)
            reprice=getattr(self.journal,'research_reprice',None)
            if reprice:
                self.journal.cost_model,self.journal._instrument_specs=reprice(max(values['entry_price_raw'],values['tp2_price']))
        self.journal.cap.current_capital=record.get('booked_balance_inr',self.journal.cap.initial_capital)
        for closed in record['trades'][-1000:]:
            self.loss_gate().register_trade(float(closed['pnl_inr_net']),
                outcome_id=record['session_id']+':'+closed['trade_id'],event_time=datetime.fromisoformat(closed['closed_at']))
        self._warmed=False

    def admission(self,trade):
        """Canonical Ultron admission with a session-local automatic loss latch."""
        from core.ultron_risk_gate import UltronRiskGate
        from core.position_sizing import AccountRules,NetTargetPolicy
        from src.control_plane.research_execution import priced_specs
        from src.research.passive_benchmark import account_change_pct
        if self.loss_gate().is_tripped():
            return {'decision':'reject','risk_reason':'paper_loss_gate_active','final_position_size':0.}
        today=datetime.now(timezone.utc).date().isoformat()
        daily=[row for row in self.record['trades'] if str(row.get('closed_at',''))[:10]==today]
        losses=sum(-min(0.,float(row['pnl_inr_net'])) for row in daily)
        cap=float(self.journal.cap.initial_capital)
        portfolio={'account_balance':self.journal.cap.current_capital,'total_open_risk_pct':0.,
                   'trades_today':sum(str(row.get('opened_at',''))[:10]==today for row in self.record['trades']),
                   'daily_loss_pct':account_change_pct(cap,cap+losses),'open_positions':0,'positions':{}}
        gate=UltronRiskGate(self.config['ultron_risk_gate'],
            instrument_specs=priced_specs(self.config['instrument_specs'],'BTCUSDT',max(trade.entry_price,trade.tp2_price)),
            usd_inr_rate=self.config['capital_management']['usd_to_inr_rate'],
            account_rules=AccountRules.from_capital_management(self.config['capital_management'],consumer='paper_session'),
            net_target_policy=NetTargetPolicy.from_capital_management(self.config['capital_management'],consumer='paper_session'),
            tp1_fraction=0.,safety_state_path=OUTPUT/self.record['session_id']/'automatic_risk.json')
        hint=self.journal.cap.position_size(trade.entry_price,trade.sl_price,self.journal.pip_size,
                                          stop_exit_cost=self.journal.cost_model.cost_price(exit_kind='SL_HIT'))
        return gate.evaluate({'execution_id':trade.id,'symbol':'BTCUSDT','direction':1,
            'entry_price':trade.entry_price,'stop_loss':trade.sl_price,'take_profit_1':trade.tp2_price,
            'take_profit_2':trade.tp2_price,'rr_ratio':trade.risk_reward_tp1,'position_size':hint,'position_size_hint':hint},portfolio)

    def loss_gate(self):
        from uat.kill_switch import KillSwitch
        policy=self.config['uat']['kill_switch']
        return KillSwitch(float(policy['daily_loss_limit_inr']),float(policy['weekly_loss_limit_inr']),
                          OUTPUT/self.record['session_id']/'automatic_loss.json')

    def save(self,event=None):
        record=self.record
        record['open_position']=dataclasses.asdict(self.journal.open_trade) if self.journal.open_trade else None
        record['booked_balance_inr']=self.journal.cap.current_capital
        record['estimated_liquidation_equity_inr']=record['booked_balance_inr']
        if self.journal.open_trade and record.get('last_price') and record.get('last_market_time'):
            from core.position_sizing import net_profit_at_target_inr
            opened=self.journal.open_trade;cm=self.journal.cost_model
            stamp=datetime.fromisoformat(record['last_market_time'])
            nights=self.journal._rollovers_crossed(opened.opened_at,stamp)
            if nights and cm.swap_long_per_night is None:
                record['estimated_liquidation_equity_inr']=None
            else:
                carry=cm.cost_price(exit_kind='TP_HIT',direction='long',nights_held=nights)-cm.cost_price(exit_kind='TP_HIT',direction='long')
                net=net_profit_at_target_inr(target_move_per_unit=record['last_price']-opened.entry_price_raw,
                    round_trip_cost_per_unit=cm.entry_leg_price()+cm.exit_leg_price('market')+carry,
                    contract_size=self.config['instrument_specs']['BTCUSDT']['contract_size'],lots=opened.position_size,
                    usd_inr_rate=self.config['capital_management']['usd_to_inr_rate'],tax_rate=self.config['capital_management']['tax_rate_on_profit'])
                record['estimated_liquidation_equity_inr']+=net
        record['updated_at']=datetime.now(timezone.utc).isoformat()
        folder=OUTPUT/record['session_id']
        # Atomic snapshot is authoritative; a crash cannot replay a fill based on a missing audit append.
        _write(folder/'session.json',record)
        if event:
            with (folder/'events.jsonl').open('a',encoding='utf-8') as handle:
                handle.write(json.dumps({'ts':record['updated_at'],**event},default=str,allow_nan=False)+'\n');handle.flush();os.fsync(handle.fileno())

    def tick(self,rows,price,timestamp):
        from config_layer.crt_engine_v2 import Candle, Direction, Trade
        from research.oracle.labeler import Bar
        from execution.primitives.multi_tp_walk import multi_tp_walk
        from features.feature_pipeline import FeaturePipeline
        from features.feature_schema import CANONICAL_FEATURES
        from features.strategy_context import context_arrays, row_context_values
        from strategies.base_strategy import BaseStrategy
        import pandas as pd
        r=self.record
        sequence_valid=all((pd.Timestamp(b['timestamp'])-pd.Timestamp(a['timestamp'])).total_seconds()==900 for a,b in zip(rows,rows[1:]))
        if not sequence_valid:
            self.pending=None
            r['entry_block_reason']='Closed-bar sequence has gaps; entries blocked'
        from uat.safety_state import observe
        try:
            blocked=observe(f'paper:{r["session_id"]}')
        except (SafetyError,OSError):
            blocked=True
        if blocked:
            self.pending=None
            r['entry_block_reason']='Global entry halt is active'
        elif r.get('entry_block_reason')=='Global entry halt is active':
            r.pop('entry_block_reason',None)
        try:
            config_changed=_config()[1]!=r['config'] or (r.get('policy_sha256') is not None and r['policy_sha256']!=policy_hash())
        except Exception:
            config_changed=True
        if config_changed:
            self.pending=None;r['stop_entries']=True
            r['entry_block_reason']='Configuration changed; new entries disabled'
        r.update(last_price=price,last_market_time=timestamp.isoformat(),feed_status='FRESH')
        if r.get('last_quote_time') and timestamp<=datetime.fromisoformat(r['last_quote_time']):
            return
        r['last_quote_time']=timestamp.isoformat()
        self.save({'kind':'MARKET_OBSERVATION','price':price,'market_time':timestamp.isoformat(),
                   'closed_bars':[row for row in rows if str(row['timestamp'])>r.get('last_closed_bar','')]})
        opened=self.journal.open_trade
        if opened:
            trade=Trade(id=opened.trade_id,direction=Direction.LONG,entry_price=opened.entry_price_raw,
                        sl_price=opened.sl_price,tp1_price=opened.tp2_price,tp2_price=opened.tp2_price)
            outcome=multi_tp_walk(opened.entry_price_raw,'long',opened.sl_price,opened.tp2_price,opened.tp2_price,
                [Bar(high=price,low=price,close=price,open=price,index=1)],partial_fraction=0.,trail_fraction=None,
                tie_break='production',max_forward=1,entry_index=0)
            ttl=timestamp-opened.opened_at
            reason='TP2' if outcome.exit_kind=='TP_HIT' else 'STOPPED' if outcome.exit_kind=='SL_HIT' else 'TIMEOUT' if ttl.total_seconds()>=900*self.config['setup']['trade_ttl_candles'] else None
            if reason:
                candle=Candle(timestamp=timestamp,open=price,high=price,low=price,close=price,volume=0.,index=r.get('bars_seen',0))
                self.journal.on_trade_closed(trade,outcome.exit_price if reason!='TIMEOUT' else price,reason,candle,candle.index,0.,0.)
                r['trades'].append(dataclasses.asdict(self.journal.closed[-1]))
                self.save({'kind':'CLOSE','reason':reason})
                self.loss_gate().register_trade(float(self.journal.closed[-1].pnl_inr_net),
                    outcome_id=r['session_id']+':'+self.journal.closed[-1].trade_id,event_time=timestamp)
        if self.pending and not self.journal.open_trade and not r.get('stop_entries'):
            signal=self.pending;self.pending=None
            if 0<(timestamp-signal['at']).total_seconds()<=self.policy['max_signal_age_seconds'] and signal['sl']<price<signal['tp']:
                try:
                    with entry_guard(f'paper:{r["session_id"]}'):
                        trade=Trade(id='P-'+str(r['bars_seen']),direction=Direction.LONG,entry_price=price,sl_price=signal['sl'],tp1_price=signal['tp'],tp2_price=signal['tp'])
                        candle=Candle(timestamp=timestamp,open=price,high=price,low=price,close=price,volume=0.,index=r['bars_seen'])
                        reprice=getattr(self.journal,'research_reprice',None)
                        if reprice: self.journal.cost_model,self.journal._instrument_specs=reprice(max(price,signal['tp']))
                        admission=self.admission(trade)
                        r['last_risk_decision']=admission
                        if admission.get('decision')=='approve':
                            self.journal.on_trade_opened(trade,candle,candle.index,0.,[],'M15','UNKNOWN',signal['atr'],0.,signal['features'])
                            if self.journal.open_trade and self.journal.open_trade.position_size>admission['final_position_size']+1e-9:
                                self.journal.open_trade=None
                                r['entry_block_reason']='Journal size exceeded final risk approval'
                        else:
                            r['entry_block_reason']=admission.get('risk_reason','Risk admission refused')
                        if self.journal.open_trade:
                            r.pop('entry_block_reason',None)
                        elif not r.get('entry_block_reason'):
                            r['entry_block_reason']=self.journal.rejections[-1].reason if self.journal.rejections else 'Account admission refused'
                        if not self.journal.open_trade: r['account_refusals']=r.get('account_refusals',0)+1
                        self.save({'kind':'FILL' if self.journal.open_trade else 'ACCOUNT_REJECT'})
                except (SafetyError,OSError) as exc:
                    r['entry_block_reason']=str(exc)
            else:
                r['entry_block_reason']='Pending paper signal expired or price left its geometry'
        if self.stop.is_set() or r.get('stop_entries'):
            r['status']='STOPPING' if self.journal.open_trade else 'STOPPED';self.save();return
        if not sequence_valid:
            self.pending=None;r.update(status='HALTED',entry_block_reason='Closed-bar sequence has gaps; entries blocked')
            self.save();return
        last=str(rows[-1]['timestamp'])
        if last==r.get('last_closed_bar'):
            r['status']='HALTED' if blocked else 'RUNNING';self.save();return
        frame=pd.DataFrame(rows);frame.attrs['instrument']='BTCUSDT'
        pipeline=FeaturePipeline(frame,timeframe='M15');enriched,_=pipeline.run()
        if enriched.empty: r['status']='WARMING_UP';self.save();return
        contexts=context_arrays(enriched,pipeline._fp_cfg['swing_window'])
        records=enriched.to_dict('records')
        result=None;lastfeatures=None
        for i,row in enumerate(records):
            if self._warmed and str(row['timestamp'])<=r.get('last_closed_bar',''): continue
            features={key:float(row[key]) for key in CANONICAL_FEATURES}
            features.update(row_context_values(contexts,i,{'instrument':'BTCUSDT','timeframe':'M15','timestamp':row['timestamp']},features))
            result=self.strategy.compute(features,{**{k:float(row[k]) for k in ('open','high','low','close','volume')},'timestamp':row['timestamp'].to_pydatetime()})
            lastfeatures=features
        was_warm=self._warmed;self._warmed=True
        r.update(last_closed_bar=last,bars_seen=r.get('bars_seen',0)+1,status='HALTED' if blocked else 'RUNNING',warmup_bars=len(rows))
        if was_warm and not blocked and result and result.signal=='BUY' and not self.journal.open_trade:
            # Only a newly completed, current bar can stage an order, never warmup/catch-up history.
            age=(pd.Timestamp(timestamp)-pd.Timestamp(rows[-1]['timestamp'])).total_seconds()-900
            if 0<=age<=self.policy['max_signal_age_seconds']:
                self.pending={'at':timestamp,'sl':float(result.sl),'tp':float(result.tp),
                              'atr':BaseStrategy._atr_price(lastfeatures,float(rows[-1]['close'])),
                              'features':[lastfeatures[k] for k in CANONICAL_FEATURES]}
        self.save()

    def run(self):
        try:
            while True:
                with self.mutex:
                    if self.stop.is_set() and not self.journal.open_trade:
                        self.record['status']='STOPPED';self.save();break
                try:
                    rows,price,stamp=self.market.poll()
                    with self.mutex: self.tick(rows,price,stamp)
                    if self.record['status']=='STOPPED': break
                except Exception as exc:
                    with self.mutex:
                        self.pending=None
                        self.record.update(feed_status='UNAVAILABLE',status='HALTED',entry_block_reason=f'{type(exc).__name__}: {exc}')
                        self.save({'kind':'FEED_OR_ENGINE_ERROR','reason':str(exc)})
                time.sleep(self.policy['poll_seconds'])
        finally:
            from uat.safety_state import unregister
            try:
                unregister(f'paper:{self.record["session_id"]}')
            except (SafetyError,OSError):
                pass  # Keep an unconfirmed acknowledgement; never fabricate a clear state.
            if getattr(self,'_lease',None): self._lease.__exit__(None,None,None)
            with _lock: _sessions.pop(self.record['session_id'],None)


def profile():
    try:
        config,identity=_config()
        policy=load_policy()
        return {'ok':True,'instrument':'BTCUSDT','timeframe':'M15','direction':'LONG','config':identity,
                'policy_sha256':policy_hash(),'policy':policy,
                'account':account_context(config,'BTCUSDT','LONG'),
                'feed':f"Binance public market data; polling every {policy['poll_seconds']} seconds; up to {policy['history_limit']} recent bars, incomplete bars excluded",
                'cost_basis':'Declared component costs; quote-observed exits; between-poll excursions are not observed'}
    except Exception as exc:
        return {'ok':False,'reason':str(exc)}


def start(body):
    if not isinstance(body,dict) or set(body)-{'instrument','strategy_id','request_id','reviewed','recover_session_id','expected_config','expected_policy_sha256'} or body.get('reviewed') is not True:
        raise ValueError('Review the paper profile before starting')
    config,identity=_config();account=account_context(config,body.get('instrument'),'LONG')
    if body.get('expected_config')!=identity: raise ValueError('Paper configuration changed; refresh and review its profile')
    policy=load_policy()
    if body.get('expected_policy_sha256')!=policy_hash(): raise ValueError('Paper model changed; refresh and review its profile')
    if body.get('instrument')!='BTCUSDT': raise ValueError('First paper profile supports BTCUSDT M15 LONG only')
    from strategies.strategy_orchestrator import _STRATEGY_CLASSES
    if body.get('strategy_id') not in _STRATEGY_CLASSES: raise ValueError('Choose a registered strategy')
    rid=body.get('request_id')
    if not isinstance(rid,str) or not 8<=len(rid)<=100: raise ValueError('Request identity required')
    session_id=body.get('recover_session_id') or hashlib.sha256(rid.encode()).hexdigest();_id(session_id)
    with _lock:
        if session_id in _sessions: return _sessions[session_id].record
        path=OUTPUT/session_id/'session.json'
        if path.exists():
            if not body.get('recover_session_id'):
                previous=json.loads(path.read_text(encoding='utf-8'))
                if previous['strategy_id']!=body['strategy_id'] or previous['config']!=identity:
                    raise ValueError('Request identity already used for another paper scope')
                return previous
            record=json.loads(path.read_text(encoding='utf-8'))
            if record['config']!=identity or record['strategy_id']!=body['strategy_id'] or record.get('policy_sha256')!=policy_hash(): raise ValueError('Recovery scope/configuration/model changed')
        else:
            record={'session_id':session_id,'instrument':'BTCUSDT','timeframe':'M15','strategy_id':body['strategy_id'],
                'status':'PREFLIGHT','feed_status':'CONNECTING','config':identity,'account':account,'trades':[],
                'policy':policy,'policy_sha256':policy_hash(),
                'scope':'Isolated registered strategy; canonical research account journal; no Fusion veto or funded venue',
                'fill_model':'Next fresh observed trade price after signal; declared component costs; quote-observed exits',
                'created_at':datetime.now(timezone.utc).isoformat()}
        from uat.safety_state import locked
        lease=locked(OUTPUT/session_id/'worker',serialize=False)
        lease.__enter__()
        try:
            session=Session(record,config);session._lease=lease
            session.save({'kind':'START_OR_RECOVER'})
        except Exception:
            lease.__exit__(None,None,None)
            raise
        _sessions[session_id]=session
        threading.Thread(target=session.run,daemon=True,name='paper-'+session_id[:8]).start()
        return record


def stop(session_id):
    _id(session_id)
    with _lock:
        session=_sessions.get(session_id)
        if session:
            with session.mutex:
                session.record['stop_entries']=True;session.pending=None;session.stop.set();session.save({'kind':'STOP_ENTRIES'})
    return {'ok':True,'status':'STOP_REQUESTED','session_id':session_id}


def list_sessions():
    rows=[]
    if OUTPUT.exists():
        for path in sorted(OUTPUT.glob('*/session.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:100]:
            try:
                record=json.loads(path.read_text(encoding='utf-8'))
                if record['status']!='STOPPED' and record['session_id'] not in _sessions: record['status']='INTERRUPTED_REQUIRES_RECOVERY'
                rows.append(record)
            except (ValueError,OSError,KeyError): continue
    return {'ok':True,'sessions':rows,'profile':'BTCUSDT M15 LONG · public live data · simulated account only'}

"""FM-153: account-budgeted passive reference. Money/cost/tax use canonical authorities."""
from __future__ import annotations
import math


from core.position_sizing import account_change_pct


def calculate(*,rows,config,instrument,report):
    from core.position_sizing import AccountRules, floor_to_lot_step, usd_quote_pnl_inr, net_profit_at_target_inr
    from src.control_plane.research_execution import priced_specs
    from src.research.strategy_execution import _cost_model, make_journal
    import pandas as pd
    if len(rows)<2:
        return {'status':'UNAVAILABLE','reason':'At least two evaluated prices required','formula_id':'FM-153'}
    rules=AccountRules.from_capital_management(config['capital_management'],consumer='passive_benchmark')
    spec=config['instrument_specs'][instrument]
    entry=float(rows[0]['close']);last=float(rows[-1]['close']);rate=float(config['capital_management']['usd_to_inr_rate'])
    if not all(math.isfinite(v) and v>0 for v in (entry,last,rate,rules.capital_inr)):
        raise ValueError('Invalid passive benchmark basis')
    lots=floor_to_lot_step(rules.investment_inr/(entry*rate*float(spec['contract_size'])),float(spec['lot_step']))
    lots=min(lots,float(spec['lot_max']))
    if lots<float(spec['lot_min']):
        return {'status':'UNAVAILABLE','reason':'Passive allocation below minimum lot','formula_id':'FM-153'}
    cm=_cost_model(priced_specs(config['instrument_specs'],instrument,max(entry,last)),instrument)
    journal=make_journal(config,instrument)
    start,end=(pd.Timestamp(rows[i]['timestamp']).to_pydatetime() for i in (0,-1))
    nights=journal._rollovers_crossed(start,end)
    complete=nights==0 or cm.swap_long_per_night is not None
    carry=cm.cost_price(exit_kind='TP_HIT',direction='long',nights_held=nights)-cm.cost_price(exit_kind='TP_HIT',direction='long') if complete else None
    cost=cm.entry_leg_price()+cm.exit_leg_price('market')+(carry or 0.)
    gross=usd_quote_pnl_inr(last-entry,float(spec['contract_size']),lots,rate)
    net=net_profit_at_target_inr(target_move_per_unit=last-entry,round_trip_cost_per_unit=cost,
        contract_size=float(spec['contract_size']),lots=lots,usd_inr_rate=rate,tax_rate=float(config['capital_management']['tax_rate_on_profit'])) if complete else None
    capital=float(rules.capital_inr)
    strategy=report.get('account',{})
    comparable=complete and strategy.get('economics_complete') is True and strategy.get('initial_capital_inr')==capital
    points=[];peak=capital;drawdown=0.
    closes=sorted(report.get('trades',[]),key=lambda trade:str(trade.get('closed_at','')))
    cursor=0;booked=capital
    for row in rows:
        timestamp=pd.to_datetime(row['timestamp'],utc=True)
        while cursor<len(closes) and pd.to_datetime(closes[cursor]['closed_at'],utc=True)<=timestamp:
            if 'capital_after' in closes[cursor]: booked=float(closes[cursor]['capital_after'])
            cursor+=1
        equity=capital+usd_quote_pnl_inr(float(row['close'])-entry,float(spec['contract_size']),lots,rate)
        peak=max(peak,equity);drawdown=max(drawdown,(peak-equity)/peak*100)
        points.append({'timestamp':str(row['timestamp']),'passive_gross_equity_inr':round(equity,2),'strategy_booked_equity_inr':round(booked,2)})
    return {'formula_id':'FM-153','status':'COMPARABLE' if comparable else 'INCOMPLETE_NET_BASIS',
        'basis':{'direction':'LONG market reference','start_utc':str(start),'end_utc':str(end),'initial_capital_inr':capital,
            'allocation_budget_inr':rules.investment_inr,'lots':lots,'price':'first evaluated close to final evaluated close',
            'residual_cash_inr':capital-usd_quote_pnl_inr(entry,float(spec['contract_size']),lots,rate),
            'cost_source':cm.source,'nights_held':nights,'tax':'positive realized net profit at liquidation',
            'strategy_curve':'Booked equity only; no unrecorded intratrade mark-to-market'},
        'gross_return_pct':account_change_pct(capital,capital+gross),'net_return_pct':None if net is None else account_change_pct(capital,capital+net),
        'strategy_net_return_pct':account_change_pct(capital,strategy['booked_capital_inr']) if 'booked_capital_inr' in strategy else None,
        'difference_percentage_points':account_change_pct(capital,strategy['booked_capital_inr'])-account_change_pct(capital,capital+net) if comparable else None,
        'passive_gross_max_drawdown_pct':drawdown,'series':points,
        'limits':['Passive reference is not suppressed by strategy entry filters or minimum-profit tests.',
                  'A historical return difference does not establish alpha.',
                  'Net comparison unavailable when carry or strategy economics are incomplete.']}


def from_report(report,config):
    """Reconstruct an independently identified comparison; never rewrite a historical report."""
    from data_ingestion.corpus_store import load
    from src.control_plane.research_execution import ROOT, project_source
    from features.formula_registry import FORMULA_REGISTRY,load_ontology
    import pandas as pd
    if report.get('selection',{}).get('method')=='scanner_results':
        return {'status':'UNAVAILABLE','reason':'Scanner attribution has no booked account equity'}
    source=report.get('source',{});instrument=report.get('selection',{}).get('instrument')
    path=(ROOT/source['path']).resolve()
    if not path.is_relative_to((ROOT/'data').resolve()): raise ValueError('Invalid corpus path')
    corpus=load(path,instrument,source['timeframe'],sequence_check=True)
    if corpus.sha256!=source['sha256']: raise ValueError('Corpus changed; comparison refused')
    frame=corpus.frame(parse_dates=['timestamp'])
    evaluation=report['evaluation']
    if evaluation.get('projection'):
        frame=project_source(corpus,frame,evaluation['projection'])
    stamps=pd.to_datetime(frame.timestamp,utc=True)
    sample=frame[(stamps>=pd.to_datetime(evaluation['start_utc'],utc=True))&(stamps<=pd.to_datetime(evaluation['end_utc'],utc=True))]
    if 'source_rows' in evaluation and len(sample)!=evaluation['source_rows']:
        raise ValueError('Evaluation bar count changed; passive reconstruction refused')
    declaration=load_ontology()['report_metrics']['passive_account_reference']
    if declaration['id']!='FM-153' or declaration['impl']!='passive_benchmark.calculate':
        raise ValueError('Passive report identity changed; comparison refused')
    result=FORMULA_REGISTRY[declaration['impl']](rows=sample.to_dict('records'),config=config,instrument=instrument,report=report)
    result['provenance']={'execution_id':report.get('execution_id'),'corpus_sha256':corpus.sha256,'config':report.get('config')}
    return result


REPORT_METRICS={'FM-153':calculate}

"""Isolated registered-strategy research worker; canonical money and exit authorities only."""
from __future__ import annotations

import argparse
from collections import Counter
import dataclasses
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path

from execution.primitives.forward_walk import AdverseFill

from src.control_plane.research_execution import (
    ROOT, OUTPUT, WINDOWS, _hash, _token, _folder, _claim_path, _plan_method,
    _source_hashes, _config, account_context, priced_specs, require_holdout_window, _write,
    plan_timeframe, project_source,
)

# The journal and scanner cost model already charge ordinary stop slippage.
_STOP_GAP_FILL = AdverseFill(stop_slippage=0.0, model_gaps=True)
_FILL_MODEL_ID = 'sem016_adverse'


def _cost_model(specs, instrument):
    from execution.primitives.costs import ComponentCostModel
    return ComponentCostModel.from_spec_block(dict(specs[instrument]['round_trip_cost']), instrument=instrument)


def make_journal(config, instrument, *, next_trade_loss_lookahead=False):
    from core.position_sizing import AccountRules, NetTargetPolicy, floor_to_lot_step
    from features.market_calendar import calendar_for_instrument
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal, MultiInstrumentRunner, ledger_tax_basis
    rules = AccountRules.from_capital_management(config['capital_management'], consumer='research_execution')
    specs = config['instrument_specs']
    spec = specs[instrument]
    rate = config['capital_management']['usd_to_inr_rate']
    fractional = spec['round_trip_cost'].get('commission_basis') == 'FRACTION_OF_PRICE'
    # A fraction-of-price fee is re-priced on every trade (execute_frame); the opening model is a placeholder.
    model = _cost_model(priced_specs(specs, instrument, 1.0), instrument)
    cap = CapitalCurve(rules.capital_inr,rules.max_sl_fraction_of_capital,False,instrument=instrument,instrument_specs=specs,usd_inr_rate=rate)
    if spec.get('market', 'CFD') == 'SPOT':
        # Spot has no leverage: the position's notional may not exceed the account's per-trade investment.
        risk_size = cap.position_size
        def spot_size(entry, sl, pip_size, *, stop_exit_cost=0.0):
            lots = risk_size(entry, sl, pip_size, stop_exit_cost=stop_exit_cost)
            ceiling = floor_to_lot_step(rules.investment_inr / (float(entry) * float(rate) * float(spec['contract_size'])), float(spec['lot_step']))
            return min(lots, ceiling) if ceiling >= float(spec['lot_min']) else 0.0
        cap.position_size = spot_size
    journal = TradeJournal(instrument,float(MultiInstrumentRunner.INSTRUMENT_PIP[instrument]),SlippageModel(0.0,42),cap,
        sl_atr_buffer=config['crt_engine']['sl_atr_buffer'],net_target_policy=NetTargetPolicy.from_capital_management(config['capital_management'],consumer='research_execution'),
        instrument_specs=specs if not fractional else priced_specs(specs, instrument, 1.0),usd_inr_rate=rate,tp1_fraction=0.0,cost_model=model,
        tax_rate=config['capital_management']['tax_rate_on_profit'],
        tax_basis=ledger_tax_basis(config['capital_management'],consumer='research_execution'),calendar=calendar_for_instrument(instrument))
    if fractional:
        def reprice(price):
            priced = priced_specs(specs, instrument, price)
            return _cost_model(priced, instrument), priced
        journal.research_reprice = reprice
    # Account-level gate limits (EPIC-87 STORY-87.5). Values come from the active account entry, else the
    # risk gate's own (AccountRules.gate_limit, the same authority UltronRiskGate uses); never copied here.
    gate = config['ultron_risk_gate']
    journal.account_limits = {
        'account_id': rules.account_id, 'capital_inr': rules.capital_inr,
        'max_daily_loss_pct': rules.gate_limit('max_daily_loss_pct', gate),
        'max_portfolio_risk_pct': rules.gate_limit('max_portfolio_risk_pct', gate),
        'trade_risk_pct': rules.max_sl_fraction_of_capital * 100.0,
        # EPIC-87 user decision 2026-11-06 (pre-registration section 5): the study also refuses a trade whose
        # full-stop loss, added to the day's booked losses, would pass the daily cap. Off for every other caller.
        'next_trade_loss_lookahead': bool(next_trade_loss_lookahead),
        'day_basis': 'UTC calendar date of the decision bar',
        'loss_basis': 'pre-tax INR losses of trades closed earlier that day; wins do not offset; percent of capital',
        'usd_inr_rate': float(rate),
    }
    # Firm rules of the active account (target_state_equation.md C8d.1/.2), when it declares them.
    # One authority for the account's own limits in the firm's currency (core.firm_rules.account_limits_usd),
    # shared with the engine backtest rail.
    from core.firm_rules import account_limits_usd
    firm_limits = account_limits_usd(config['capital_management'], gate, consumer='research_execution')
    firm = None if firm_limits is None else firm_limits['firm']
    journal.firm_rules = firm
    if firm is not None:
        cap_usd, stop_usd = firm_limits['own_daily_cap_usd'], firm_limits['stop_budget_usd']
        journal.account_limits['firm_rules'] = {
            'firm': firm.firm, 'program': firm.program, 'day_calendar': firm.day_calendar,
            'gates': 'C8d.1 day net + floating - stop >= -own cap (firm day); C8d.2-C8d.4 per trial in core.firm_rules.replay_trials',
            'daily_loss_limit_usd': firm.daily_loss_limit_usd, 'max_loss_usd': firm.max_loss_usd,
            'max_loss_buffer_usd': firm.max_loss_buffer_usd, 'own_daily_cap_usd': cap_usd, 'stop_budget_usd': stop_usd}
    return journal


def account_gate(journal, *, timestamp, open_positions):
    """Account C hard limits at admission (STORY-87.5), in UltronRiskGate's order and comparisons.

    Check 4 (daily loss): refuse when that UTC day's realised losses are >= max_daily_loss_pct of capital.
    Look-ahead (study only, `next_trade_loss_lookahead`): refuse when the day's booked losses plus this trade's
    full-stop budget (`trade_risk_pct`, an upper bound on a stop's booked loss) would pass max_daily_loss_pct, so
    a day cannot be taken past the cap by one more stop. A gap through the stop can still exceed the budget;
    those days are counted, not hidden (`days_booked_over_cap`).
    Check 5 (exposure): refuse when open risk + this trade's risk > max_portfolio_risk_pct.
    Returns the refusal reason ('daily_loss_limit' / 'next_trade_loss_limit' / 'over_exposure') or None, plus the
    measured values.
    """
    limits = journal.account_limits
    moment = _naive(timestamp)
    losses = math.fsum(-min(0.0, float(record.pnl_inr_pre_tax)) for record in journal.closed
                       if record.closed_at is not None and _naive(record.closed_at).date() == moment.date()
                       and _naive(record.closed_at) <= moment)
    daily_loss_pct = losses / limits['capital_inr'] * 100.0
    open_risk_pct = open_positions * limits['trade_risk_pct']
    potential_loss_pct = daily_loss_pct + limits['trade_risk_pct']
    measured = {'daily_loss_pct': daily_loss_pct, 'open_risk_pct': open_risk_pct, 'potential_loss_pct': potential_loss_pct}
    if daily_loss_pct >= limits['max_daily_loss_pct']:
        return 'daily_loss_limit', measured
    if limits['next_trade_loss_lookahead'] and potential_loss_pct > limits['max_daily_loss_pct']:
        return 'next_trade_loss_limit', measured
    if open_risk_pct + limits['trade_risk_pct'] > limits['max_portfolio_risk_pct']:
        return 'over_exposure', measured
    firm = getattr(journal, 'firm_rules', None)
    if firm is not None:
        # target_state_equation.md C8d.1: the firm's day (broker-server day) and its net P/L. A research run
        # spans many 14-day trials, so the overall limit (C8d.2) is applied per trial by the trial replay
        # (core.firm_rules.replay_trials), not here, where it would freeze every later trade.
        from core.firm_rules import daily_gate
        rate = limits['usd_inr_rate']
        trades = [(r.opened_at, r.closed_at, float(r.pnl_inr_pre_tax) / rate) for r in journal.closed]
        stop_usd = limits['capital_inr'] * limits['trade_risk_pct'] / 100.0 / rate
        cap_usd = limits['capital_inr'] * limits['max_daily_loss_pct'] / 100.0 / rate
        if open_positions:
            # A second admission would need the open position's floating P/L, which this route does not
            # track (it walks each trade to its exit before the next bar), so it is refused, not guessed.
            return 'over_exposure', measured
        reason, firm_measured = daily_gate(firm, now=timestamp, trades=trades, floating_usd=0.0,
                                          stop_budget_usd=stop_usd, own_daily_cap_usd=cap_usd)
        measured = {**measured, 'firm': firm_measured}
        if reason is not None:
            return reason, measured
    return None, measured


def bar_times(timestamp, timeframe):
    """One bar's open and close in canonical UTC (EPIC-87 STORY-87.1 bar-time record).

    The close is open + the timeframe's width from the ONE bar-size table
    (`features.calendar_periods.BAR_MINUTES`); a timeframe without a width is refused rather than guessed.
    """
    from features.calendar_periods import BAR_MINUTES
    if timeframe not in BAR_MINUTES:
        raise ValueError(f'No bar width for timeframe {timeframe!r}; bar-time record refused')
    opened = _naive(timestamp)
    return {'bar_open_utc': opened.isoformat(sep=' '),
            'bar_close_utc': (opened + timedelta(minutes=BAR_MINUTES[timeframe])).isoformat(sep=' ')}


def execute_frame(rows, strategy, journal, *, instrument, direction, timeframe, start, ttl, contexts=None, price_rows=None,
                  clock_id=None):
    """Observe every completed bar, admit before walking, suppress overlaps, book canonically.

    Forward prices enter only the canonical exit-label kernel after admission.
    The fixed account budget means future PnL never sizes an earlier signal.

    Every trade and refusal carries a bar-time record (STORY-87.1): the timeframe, the source clock,
    the decision bar the strategy read, the fill bar (entry is that bar's close, so it is the same
    bar) and, for trades, the exit bar. A record that disagrees with the booked trade fails closed.
    """
    from config_layer.crt_engine_v2 import Candle, Direction, Trade
    from features.feature_schema import CANONICAL_FEATURES, SESSION_MAP
    from research.oracle.labeler import Bar
    from execution.primitives.multi_tp_walk import multi_tp_walk
    from src.control_plane.backtest_lab_api import _group_stats
    from strategies.base_strategy import BaseStrategy
    from research import route_controls
    external_prices = price_rows is not None
    price_rows = rows if price_rows is None else price_rows
    previous = -1
    for i,row in enumerate(rows):
        position = row.get('_research_position') if external_prices else i
        if isinstance(position,bool) or not isinstance(position,int) or not previous < position < len(price_rows):
            raise ValueError('Missing or invalid raw-bar alignment')
        if row['timestamp'] != price_rows[position]['timestamp']:
            raise ValueError('Raw-bar timestamp alignment mismatch')
        previous = position
    bars = [Bar(high=float(r['high']),low=float(r['low']),close=float(r['close']),open=float(r['open']),index=i) for i,r in enumerate(price_rows)]
    counters, errors, geometry, busy_until = Counter(), {}, {}, -1
    first_evaluated = last_evaluated = None
    first_position = None   # first evaluated bar's position: the controls never draw before it
    attempts = {}   # position -> what the account gate measured and decided (STORY-87.5/87.6)
    for i,row in enumerate(rows):
        position = int(row.get('_research_position', i))
        features = {key:float(row[key]) for key in CANONICAL_FEATURES}
        if contexts is not None:
            features.update(contexts(i,row,features))
        candle = {key:float(row[key]) for key in ('open','high','low','close','volume')}
        timestamp = row['timestamp'].to_pydatetime() if hasattr(row['timestamp'],'to_pydatetime') else row['timestamp']
        candle['timestamp'] = timestamp
        try:
            result = strategy.compute(features,candle)
        except Exception as exc:
            counters['strategy_errors'] += 1
            if timestamp < start:
                counters['warmup_errors'] += 1
            message = type(exc).__name__ + ': ' + str(exc)
            if message in errors or len(errors) < 8:
                errors[message] = errors.get(message,0) + 1
            continue
        if timestamp < start:
            continue
        counters['evaluation_bars'] += 1
        first_evaluated = first_evaluated or timestamp
        first_position = position if first_position is None else first_position
        last_evaluated = timestamp
        if result.signal not in ('BUY','SELL'):
            counters['no_trade'] += 1
            counters['reason:' + str(result.reason or 'NO_TRADE')] += 1
            continue
        # direction 'BOTH' (target_state_equation.md C10.3, 2026-11-11): one account takes either side,
        # one trade at a time; the side of each trade is its signal's. Reached only by direct callers
        # (prepare_execution still accepts only LONG / SHORT, so trial keys are unchanged).
        side = ('LONG' if result.signal == 'BUY' else 'SHORT') if direction == 'BOTH' else direction
        if result.signal != ('BUY' if side == 'LONG' else 'SELL'):
            counters['other_direction'] += 1
            continue
        counters['directional_signals'] += 1
        if position <= busy_until:
            counters['overlap_suppressed'] += 1
            continue
        if position + 1 >= len(price_rows):
            counters['no_future_bar'] += 1
            continue
        entry,sl,tp = float(result.entry),float(result.sl),float(result.tp)
        valid = all(math.isfinite(v) for v in (entry,sl,tp)) and (sl < entry < tp if side == 'LONG' else tp < entry < sl)
        if not valid:
            counters['invalid_geometry'] += 1
            continue
        if not math.isclose(entry,candle['close'],rel_tol=0.0,abs_tol=1e-9):
            counters['unsupported_pending_entry'] += 1
            continue
        refusal, measured = account_gate(journal, timestamp=timestamp, open_positions=0 if journal.open_trade is None else 1)
        attempts[position] = {**measured, 'gate': refusal or 'PASSED'}
        if refusal is not None:
            # Recorded like every other account refusal, so it carries its bar (STORY-87.1).
            journal.on_rejected(refusal, position, timestamp, [])
            counters[refusal] += 1
            continue
        atr = BaseStrategy._atr_price(features,candle['close'])
        trade = Trade(id=f'R-{position}',direction=Direction.LONG if side=='LONG' else Direction.SHORT,entry_price=entry,sl_price=sl,tp1_price=tp,tp2_price=tp)
        opened = Candle(timestamp=timestamp,open=candle['open'],high=candle['high'],low=candle['low'],close=candle['close'],volume=candle['volume'],index=position)
        session = next((name for name,value in SESSION_MAP.items() if value==features['session']),'UNKNOWN')
        reprice = getattr(journal,'research_reprice',None)
        if reprice is not None:
            # Fraction-of-price fees are charged at the trade's highest level (conservative: never undercharged).
            journal.cost_model, journal._instrument_specs = reprice(max(entry,sl,tp))
        journal.on_trade_opened(trade,opened,position,0.0,[],timeframe,session,atr,0.0,[features[k] for k in CANONICAL_FEATURES])
        if journal.open_trade is None:
            counters['account_rejected'] += 1
            continue
        strategy_stop = sl
        effective_stop = journal.open_trade.sl_price
        if journal.open_trade.entry_price_raw != entry or journal.open_trade.tp2_price != tp:
            raise ValueError('Journal changed entry/target geometry; research walk refused')
        future = bars[position+1:]
        horizon = min(ttl,len(future)) if ttl is not None else len(future)
        outcome = multi_tp_walk(entry,side.lower(),journal.open_trade.sl_price,tp,tp,future,
            partial_fraction=0.0,trail_fraction=None,tie_break='production',max_forward=horizon,
            adverse_fill=_STOP_GAP_FILL,entry_index=position)
        end = position + outcome.duration_candles
        exit_row = price_rows[end]
        exit_ts = exit_row['timestamp'].to_pydatetime() if hasattr(exit_row['timestamp'],'to_pydatetime') else exit_row['timestamp']
        reason = 'TP2' if outcome.exit_kind == 'TP_HIT' else 'STOPPED' if outcome.exit_kind == 'SL_HIT' else 'TIMEOUT' if ttl is not None and horizon==ttl else 'BACKTEST_END'
        closed = Candle(timestamp=exit_ts,open=float(exit_row['open']),high=float(exit_row['high']),low=float(exit_row['low']),close=float(exit_row['close']),volume=float(exit_row['volume']),index=end)
        journal.on_trade_closed(trade,outcome.exit_price,reason,closed,end,atr,0.0)
        # Keep both authorities visible: proposed strategy geometry and booked risk floor.
        decision = {'position':position,**bar_times(timestamp,timeframe)}
        geometry[position] = {'strategy_stop_price':strategy_stop,'effective_stop_price':effective_stop,
            'fill_model_id':_FILL_MODEL_ID,'gapped_stop':outcome.gapped_stop,
            'account_admission':attempts[position],
            'bar_time':{'timeframe':timeframe,'clock_id':clock_id,'decision_bar':decision,
                        'fill_bar':{**decision,'fill_at':'decision_bar_close'},
                        'exit_bar':{'position':end,**bar_times(exit_ts,timeframe)}}}
        busy_until = end
    trades = [dataclasses.asdict(record) for record in journal.closed]
    for row in trades:
        row.update(geometry[row['candle_open']])
        record = row['bar_time']
        # The record must describe the bars the booking used, or the trade is not reported at all.
        if (row['candle_close'] != record['exit_bar']['position']
                or bar_times(row['opened_at'],timeframe) != {k:record['decision_bar'][k] for k in ('bar_open_utc','bar_close_utc')}
                or bar_times(row['closed_at'],timeframe) != {k:record['exit_bar'][k] for k in ('bar_open_utc','bar_close_utc')}):
            raise ValueError(f"Bar-time record disagrees with booked trade {row['trade_id']}; report refused")
    rejections = []
    for rejection in journal.rejections:
        row = dataclasses.asdict(rejection)
        bar = price_rows[rejection.candle_index]
        if _naive(bar['timestamp']) != _naive(rejection.timestamp):
            raise ValueError(f'Refusal at position {rejection.candle_index} is stamped with another bar; report refused')
        row['bar_time'] = {'timeframe':timeframe,'clock_id':clock_id,
                           'decision_bar':{'position':rejection.candle_index,**bar_times(rejection.timestamp,timeframe)}}
        row['account_admission'] = attempts.get(rejection.candle_index)
        rejections.append(row)
    incomplete = any(row.get('carry_status') == 'UNMEASURED' for row in trades)
    stats = _group_stats([{'r':row['pnl_rr_net']} for row in trades])
    return {'status':'INCOMPLETE_STRATEGY_INPUTS' if counters['strategy_errors'] > counters['warmup_errors'] else 'INCOMPLETE_CARRY_COSTS' if incomplete else 'COMPLETED',
        'counters':dict(counters),'strategy_errors':errors,'trades':trades,
        'rejections':rejections, 'statistics':stats,
        'controls':(route_controls.compute(trades,[float(r['close']) for r in price_rows],direction=direction,first_position=first_position)
                    if direction != 'BOTH' else
                    {'status':'BY_SIDE','basis':"one account taking both sides; controls computed on each side's trades",
                     **{s:route_controls.compute([r for r in trades if str(r.get('direction')).upper()==s],[float(r['close']) for r in price_rows],
                                                 direction=s,first_position=first_position) for s in ('LONG','SHORT')}}),
        'refusals_by_reason':dict(Counter(row['reason'] for row in rejections)),
        'account_limits':dict(journal.account_limits),
        'bar_time':{'timeframe':timeframe,'clock_id':clock_id,
                    'first_evaluated_bar':bar_times(first_evaluated,timeframe) if first_evaluated else None,
                    'last_evaluated_bar':bar_times(last_evaluated,timeframe) if last_evaluated else None},
        'account':{'initial_capital_inr':journal.cap.initial_capital,'booked_capital_inr':journal.cap.current_capital,
                   'economics_complete':not incomplete,'compounding':False},
        'validation':'EXPLORATORY_NOT_HOLDOUT','economic_claims_allowed':False}


def execute_request(path, instrument):
    from data_ingestion.corpus_store import load
    from features.feature_pipeline import FeaturePipeline
    from features.strategy_context import context_arrays,row_context_values
    from strategies.strategy_orchestrator import _STRATEGY_CLASSES
    import pandas as pd
    path = Path(path).resolve()
    if not path.is_relative_to(OUTPUT.resolve()) or path.name != 'request.json' or path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError('Invalid research request artifact')
    plan = json.loads(path.read_text(encoding='utf-8'))
    execution_id = plan.pop('plan_id')
    if _token(plan) != execution_id or _folder(execution_id).resolve() != path.parent:
        raise ValueError('Research request identity mismatch')
    plan['plan_id'] = execution_id
    req = plan['request']
    method = _plan_method(plan)
    max_bars = plan['max_evaluation_bars']
    if req['instrument'] != instrument or _source_hashes() != plan['source_hashes']:
        raise ValueError('Research source changed before execution')
    config,identity = _config()
    if identity != plan['config']:
        raise ValueError('Active config changed before execution')
    account_context(config,instrument,req['direction'])
    source = plan['source']
    if method == 'holdout':
        claim = _claim_path(plan['trial_key'])
        if not claim.is_file() or json.loads(claim.read_text(encoding='utf-8')).get('plan_id') != execution_id:
            raise ValueError('Holdout execution has no matching one-shot claim')
        require_holdout_window(plan)
    if method == 'scanner_results' and _hash(ROOT / plan['scanner']['path']) != plan['scanner']['sha256']:
        raise ValueError('Scanner records changed before execution')
    corpus = load(ROOT / source['path'],instrument,source['timeframe'],sequence_check=True)
    if corpus.sha256 != source['sha256']:
        raise ValueError('Corpus changed before execution')
    frame = corpus.frame(parse_dates=['timestamp'])
    frame['timestamp'] = pd.to_datetime(frame['timestamp'],utc=True).dt.tz_localize(None)
    timeframe = plan_timeframe(plan)
    if plan.get('projection') is not None:
        # STORY-87.2: evaluate the declared in-memory projection of the admitted M15 corpus.
        frame = project_source(corpus,frame,plan['projection'])
    a,b = (pd.Timestamp(value).tz_convert('UTC').tz_localize(None) if pd.Timestamp(value).tzinfo is not None else pd.Timestamp(value)
           for value in (source['start_utc'],source['end_utc']))
    from research.timeframe_build import FIRST_BAR,window_membership
    sample = frame[window_membership(frame,a,b)]
    if req['window'] != 'full_run':
        sample = sample.tail(WINDOWS[req['window']])
    if sample.empty or len(sample) > max_bars:
        raise ValueError('Empty/oversized evaluation window; choose a smaller preset')
    start,end = sample.timestamp.iloc[0],sample.timestamp.iloc[-1]
    if method == 'holdout':
        fixed = plan['evaluation_window']
        if (start.isoformat(), end.isoformat(), len(sample)) != (fixed['start_utc'], fixed['end_utc'], fixed['bars']):
            raise ValueError('Holdout bars differ from the preflight-fixed window; refused')
    warmup =plan['policy']['exploration']['warmup_bars'] if 'policy' in plan else None
    history = frame[frame.timestamp<start]
    if warmup is not None:
        # Declared warmup (recorded in the plan): state starts `warmup` bars before the window.
        history = history.tail(warmup)
    frame = pd.concat([history, sample]).copy()
    frame = frame.drop(columns=[FIRST_BAR],errors='ignore')    # window bookkeeping, not a bar field
    sample = sample.drop(columns=[FIRST_BAR],errors='ignore')
    if warmup is None and len(frame) > max_bars:
        raise ValueError(f'Feature history exceeds the {max_bars:,}-bar processing limit; no history is silently truncated')
    frame['_research_position'] = range(len(frame))
    price_rows = frame.to_dict('records')
    frame.attrs['instrument'] = instrument
    print(f"SOURCE {source['path']} sha256={corpus.sha256} rows={len(frame)} evaluation_rows={len(sample)} timeframe={timeframe}"
          f"{' (projected from ' + source['timeframe'] + ')' if plan.get('projection') else ''}",flush=True)
    pipeline = FeaturePipeline(frame,timeframe=timeframe)
    enriched,_ = pipeline.run()
    context = context_arrays(enriched,pipeline._fp_cfg['swing_window'])
    rows = enriched.to_dict('records')
    def context_for(i,row,features):
        return row_context_values(context,i,{'instrument':instrument,'timeframe':timeframe,'timestamp':row['timestamp']},features)
    strategy = _STRATEGY_CLASSES[req['strategy_id']](instrument,timeframe)
    ttl = config['setup']['trade_ttl_candles']
    if method == 'scanner_results':
        report = scanner_attribution(plan,rows,price_rows,strategy,config,instrument=instrument,direction=req['direction'],start=start,end=end,ttl=ttl,timeframe=timeframe,contexts=context_for)
    else:
        report = execute_frame(rows,strategy,make_journal(config,instrument,next_trade_loss_lookahead=True),instrument=instrument,direction=req['direction'],timeframe=timeframe,start=start,ttl=ttl,contexts=context_for,price_rows=price_rows,
                               clock_id=corpus.clock.clock_id if corpus.clock else None)
        if method == 'holdout':
            report['verdict'] = holdout_verdict(report,plan['policy']['holdout'])
    report['validation'] = plan['validation'] if 'policy' in plan else report['validation']
    if _source_hashes()!=plan['source_hashes'] or _config()[1]!=identity or _hash(ROOT/source['path'])!=source['sha256']:
        raise ValueError('Research source/config/data changed during execution; result invalidated')
    if method == 'scanner_results' and _hash(ROOT/plan['scanner']['path']) != plan['scanner']['sha256']:
        raise ValueError('Scanner records changed during execution; result invalidated')
    report.update(execution_id=execution_id,source_run_id=req['source_run_id'],selection={**req,'method':method},
        account_policy=plan['account'],source=source,config=identity,provenance=plan['source_hashes'],scope=plan['scope'],
        evaluation={'start_utc':str(start),'end_utc':str(end),'timeframe':timeframe,'projection':plan.get('projection'),
                    'clock_id':corpus.clock.clock_id if corpus.clock else None,
                    'last_bar_close_utc':bar_times(end,timeframe)['bar_close_utc'],
                    'source_rows':len(sample),'feature_history_rows':len(frame),
                    'warmup_bars_declared':warmup,'corpus_admission':corpus.admission_decision},
        measured_at=datetime.now(timezone.utc).isoformat(),
        limits=_limits(method,plan['account']))
    if method != 'scanner_results':
        from features.formula_registry import FORMULA_REGISTRY
        try:
            report['comparison']=FORMULA_REGISTRY['passive_benchmark.calculate'](rows=sample.to_dict('records'),config=config,instrument=instrument,report=report)
        except Exception as exc:
            report['comparison']={'status':'UNAVAILABLE','reason':f'{type(exc).__name__}: {exc}'}
    if method != 'scanner_results':
        # STORY-87.6: one evidence row per trade and refusal, written before the report so a failure leaves no report.
        from research.route_evidence import write_evidence
        write_evidence(path.parent,report)
    _write(path.parent/'report.json',report)
    return report


def _limits(method, account):
    notes = ['Selected FM is a dependency focus, not a new entry filter or ablation.','Isolated strategy results do not reproduce CRT/Fusion gating.',
             'Feature/strategy state starts at the declared warmup before the window; entry decisions see only completed-bar features.',
             'Missing quotes/news/context are not synthesized.','Only completed-bar close entries are supported; pending orders are refused.',
             'Unmeasured overnight carry prevents a complete net-profit claim.']
    if method != 'scanner_results':
        notes += ['Strategy stops may be widened by the canonical journal risk floor; both are recorded.',
                  'Broker margin and liquidity are not established by this research account simulation.']
    if account.get('market') == 'SPOT':
        notes.append('Spot booking: position notional is capped at the per-trade investment (no leverage); LONG only.')
    if account.get('commission_basis') == 'FRACTION_OF_PRICE':
        notes.append("Exchange fee is a share of notional, charged at the trade's highest level (slightly overcharged).")
    notes.append({'account_backtest':'Exploration on a saved window is not holdout or edge certification.',
                  'holdout':'One-shot holdout against this route\'s ledger only; studies run elsewhere in the repository are not known to it. A PASS is evidence, not production authority.',
                  'scanner_results':'Scanner detections are re-walked through the canonical exit (stored outcomes are not used); they are unsized gross/net R, not account bookings, and overlapping detections are not suppressed.'}[method])
    return notes


def holdout_verdict(report, policy):
    """Pre-registered one-shot judgement: enough trades AND a positive bootstrap lower bound on mean net R."""
    import random
    rs = [float(row['pnl_rr_net']) for row in report['trades']]
    base = {'policy': policy, 'trades': len(rs)}
    if report['status'] == 'INCOMPLETE_STRATEGY_INPUTS':
        return {**base, 'verdict': 'INCOMPLETE_STRATEGY_INPUTS'}
    if len(rs) < policy['min_trades']:
        return {**base, 'verdict': 'INSUFFICIENT_TRADES', 'mean_net_r': sum(rs)/len(rs) if rs else None}
    rng = random.Random(policy['bootstrap_seed'])
    means = sorted(sum(rng.choice(rs) for _ in rs) / len(rs) for _ in range(policy['bootstrap_resamples']))
    tail = (1 - policy['ci_level']) / 2
    lower, upper = means[int(tail * len(means))], means[min(len(means) - 1, int((1 - tail) * len(means)))]
    mean = sum(rs) / len(rs)
    passed = mean > 0 and lower > policy['min_ci_lower_net_r']
    # Unmeasured carry can only add cost, so a FAIL stands; a PASS is provisional until carry is measured.
    verdict = 'FAIL' if not passed else 'PASS' if report['account']['economics_complete'] else 'PASS_PROVISIONAL_CARRY_UNMEASURED'
    return {**base, 'verdict': verdict, 'mean_net_r': round(mean, 6), 'ci_net_r': [round(lower, 6), round(upper, 6)]}


def observe_signals(rows, strategy, *, direction, start, contexts=None):
    """The strategy's decision on every evaluation bar, keyed by raw position: AGREES / SILENT / ERROR."""
    from features.feature_schema import CANONICAL_FEATURES
    wanted = 'BUY' if direction == 'LONG' else 'SELL'
    decisions, errors = {}, Counter()
    for i,row in enumerate(rows):
        position = int(row.get('_research_position', i))
        features = {key:float(row[key]) for key in CANONICAL_FEATURES}
        if contexts is not None:
            features.update(contexts(i,row,features))
        candle = {key:float(row[key]) for key in ('open','high','low','close','volume')}
        timestamp = row['timestamp'].to_pydatetime() if hasattr(row['timestamp'],'to_pydatetime') else row['timestamp']
        candle['timestamp'] = timestamp
        try:
            result = strategy.compute(features,candle)
        except Exception as exc:
            if timestamp >= start:
                decisions[position] = 'ERROR'
                errors[type(exc).__name__ + ': ' + str(exc)] += 1
            continue
        if timestamp >= start:
            decisions[position] = 'AGREES' if result.signal == wanted else 'SILENT'
    return decisions, dict(errors.most_common(8))


def _naive(value):
    stamp = value.to_pydatetime() if hasattr(value, 'to_pydatetime') else value
    return stamp.replace(tzinfo=None) if getattr(stamp, 'tzinfo', None) is not None else stamp


def scanner_attribution(plan, rows, price_rows, strategy, config, *, instrument, direction, start, end, ttl, timeframe, contexts=None):
    """Split recorded scanner detections by whether the selected strategy agreed on that bar.

    The scanner file carries no clock identity, so the hour offset is resolved from the data
    (recorded OHLC == canonical bar) and must reach the declared match fraction. Each detection is
    re-walked through the canonical exit; the stored outcome is F-022 contaminated and only counted.
    """
    from datetime import timedelta
    from research.oracle.labeler import Bar
    from execution.primitives.multi_tp_walk import multi_tp_walk
    from src.control_plane.backtest_lab_api import _group_stats
    policy = plan['policy']['scanner_attribution']
    tolerance = float(policy['price_match_tolerance'])
    index = {_naive(row['timestamp']): position for position,row in enumerate(price_rows)}
    start, end = _naive(start), _naive(end)
    reach = timedelta(hours=max(abs(h) for h in policy['clock_offset_hours']))
    counters, records, seen = Counter(), [], set()
    with (ROOT / plan['scanner']['path']).open(encoding='utf-8', errors='replace') as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except ValueError:
                counters['unreadable_lines'] += 1
                continue
            if 'timestamp' not in record or str(record.get('direction','')).upper() != direction:
                continue
            try:
                stamp = _naive(datetime.fromisoformat(str(record['timestamp'])))
            except ValueError:
                counters['unreadable_timestamps'] += 1
                continue
            if not start - reach <= stamp <= end + reach:
                continue
            features = record.get('features') or {}
            key = (stamp, record.get('entry'), record.get('sl'), record.get('tp'))
            if key in seen:
                counters['duplicate_detections'] += 1
                continue
            seen.add(key)
            records.append({'stamp':stamp,'entry':record.get('entry'),'sl':record.get('sl'),'tp':record.get('tp'),
                            'stored_outcome':record.get('outcome'),'ohlc':tuple(features.get(k) for k in ('open','high','low','close'))})
    def same(a, b):
        return isinstance(a,(int,float)) and abs(float(a) - float(b)) <= tolerance * max(1.0, abs(float(b)))
    def matches(record, hours):
        position = index.get(record['stamp'] + timedelta(hours=hours))
        if position is None:
            return None
        bar = price_rows[position]
        return position if all(same(v, bar[k]) for v,k in zip(record['ohlc'], ('open','high','low','close'))) else False
    tally = {}
    for hours in policy['clock_offset_hours']:
        found = [matches(record, hours) for record in records]
        located = [f for f in found if f is not None]
        tally[hours] = (sum(1 for f in located if f is not False), len(located))
    hours, (hits, located) = max(tally.items(), key=lambda item: (item[1][0], -abs(item[0])))
    fraction = hits / located if located else 0.0
    if not located or fraction < policy['min_clock_match_fraction']:
        raise ValueError(f'Scanner clock unresolved: best offset {hours:+d}h matches {hits}/{located} recorded bars '
                         f"({fraction:.1%}) < required {policy['min_clock_match_fraction']:.0%}. No attribution is produced.")
    decisions, errors = observe_signals(rows, strategy, direction=direction, start=start, contexts=contexts)
    specs = config['instrument_specs']
    bars = [Bar(high=float(r['high']),low=float(r['low']),close=float(r['close']),open=float(r['open']),index=i) for i,r in enumerate(price_rows)]
    groups, details, disagreements = {}, [], 0
    for record in records:
        position = matches(record, hours)
        if position is None or position is False:
            counters['unmatched_bars'] += 1
            continue
        if not start <= _naive(price_rows[position]['timestamp']) <= end:
            continue
        counters['detections_in_window'] += 1
        try:
            entry, sl, tp = float(record['entry']), float(record['sl']), float(record['tp'])
        except (TypeError, ValueError):
            counters['invalid_geometry'] += 1
            continue
        if not (all(math.isfinite(v) for v in (entry,sl,tp)) and (sl < entry < tp if direction == 'LONG' else tp < entry < sl)):
            counters['invalid_geometry'] += 1
            continue
        if not same(entry, price_rows[position]['close']):
            counters['unsupported_pending_entry'] += 1
            continue
        future = bars[position+1:]
        if not future:
            counters['no_future_bar'] += 1
            continue
        horizon = min(ttl, len(future)) if ttl is not None else len(future)
        outcome = multi_tp_walk(entry,direction.lower(),sl,tp,tp,future,partial_fraction=0.0,trail_fraction=None,
                                tie_break='production',max_forward=horizon,adverse_fill=_STOP_GAP_FILL,
                                entry_index=position)
        model = _cost_model(priced_specs(specs, instrument, max(entry, sl, tp)), instrument)
        cost = model.cost_price(exit_kind=outcome.exit_kind, direction=direction.lower())
        net = outcome.rr_gross - cost / outcome.risk_distance
        if record['stored_outcome'] not in (None, outcome.exit_kind):
            disagreements += 1
        group = {'AGREES':'strategy_agrees','ERROR':'strategy_error'}.get(decisions.get(position), 'strategy_silent')
        groups.setdefault(group, []).append({'r': net, 'gross': outcome.rr_gross})
        if len(details) < 500:
            exit_ts = price_rows[position + outcome.duration_candles]['timestamp']
            details.append({'timestamp': str(price_rows[position]['timestamp']),
                            'bar_time': {'timeframe': timeframe,
                                         'decision_bar': {'position': position, **bar_times(price_rows[position]['timestamp'], timeframe)},
                                         'exit_bar': {'position': position + outcome.duration_candles, **bar_times(exit_ts, timeframe)}},
                            'group': group, 'entry': entry, 'sl': sl, 'tp': tp,
                            'exit_kind': outcome.exit_kind, 'stored_outcome': record['stored_outcome'],
                            'fill_model_id': _FILL_MODEL_ID, 'gapped_stop': outcome.gapped_stop,
                            'gross_r': round(outcome.rr_gross, 6), 'net_r': round(net, 6), 'bars': outcome.duration_candles})
    summary = {name: {'statistics': _group_stats(items), 'mean_gross_r': round(sum(i['gross'] for i in items)/len(items), 6)}
               for name, items in sorted(groups.items())}
    agree, silent = (summary.get(k, {}).get('statistics', {}).get('avg_r') for k in ('strategy_agrees','strategy_silent'))
    return {'status': 'INCOMPLETE_STRATEGY_INPUTS' if errors else 'COMPLETED', 'counters': dict(counters),
            'strategy_errors': errors, 'groups': summary,
            'statistics': _group_stats([item for items in groups.values() for item in items]),
            'agreement_lift_net_r': round(agree - silent, 6) if agree is not None and silent is not None else None,
            'scanner': {**plan['scanner'], 'clock_offset_hours': hours, 'clock_match': [hits, located],
                        'stored_outcome_disagreements': disagreements},
            'detections': details, 'trades': [], 'rejections': [],
            'account': {'economics_complete': False, 'compounding': False},
            'economic_claims_allowed': False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--request',required=True)
    parser.add_argument('--instrument',required=True)
    args = parser.parse_args()
    try:
        report = execute_request(args.request,args.instrument)
        print(json.dumps({'status':report['status'],'statistics':report['statistics']}),flush=True)
    except Exception as exc:
        # A failed job stays failed in JobManager; never emit a successful empty report.
        print(type(exc).__name__ + ': ' + str(exc),flush=True)
        raise


if __name__ == '__main__':
    main()

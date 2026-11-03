"""Read-only strategy recurrence and recorded entry evidence for Trading Playground.

Registered strategies determine signals. Historical FM ranges and hour buckets are
descriptive; neither becomes a fitted entry filter. No order or paper-session API.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import math

from src.control_plane.research_execution import (
    _config, _source_hashes, execution_report, research_policy, utc,
)


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def fm_snapshot(features, strategy, formulas):
    """Join recorded fields to selected registered FM identities; never compute an FM."""
    found = []
    by_id = {row['id']: row for row in formulas}
    for binding in strategy.get('bindings', []):
        fm = by_id.get(binding['fm_id'])
        if not fm or not (fm.get('selectable') or
                         binding.get('selection_basis') == 'explicit_callable' and binding.get('selectable')):
            continue
        vector = fm.get('vector_key')
        fields = list(dict.fromkeys(
            list(fm.get('runtime_fields') or []) +
            ([vector] if isinstance(vector, str) else list(vector or [])) +
            [fm['name']]
        ))
        present = [key for key in fields if key in features]
        for field in present or [None]:
            value = _number(features.get(field)) if field else None
            found.append({'fm_id': fm['id'], 'name': fm['name'], 'field': field,
                          'value': value, 'status': 'RECORDED' if value is not None else 'UNAVAILABLE'})
    return found


def analyze_report(report, catalog, identity, sources, *, min_trades):
    """Project all booked outcomes, never a winners-only strategy or optimized filter."""
    from features.calendar_periods import BAR_MINUTES
    from src.control_plane.backtest_lab_api import _group_stats

    selection = report.get('selection', {})
    strategy = next((row for row in catalog['strategies'] if row['id'] == selection.get('strategy_id')), None)
    if not strategy:
        raise ValueError('Report strategy is not in the current registry')
    if selection.get('method') == 'scanner_results':
        raise ValueError('Choose an account backtest or holdout, not scanner attribution')
    minutes = BAR_MINUTES.get(report.get('source', {}).get('timeframe'))
    if not minutes:
        raise ValueError('Report has no supported timeframe identity')
    config_current = report.get('config') == identity
    source_current = bool(report.get('provenance')) and report['provenance'] == sources
    warnings = []
    if not config_current:
        warnings.append('Active configuration differs from this report. Run a new backtest before checking recurrence.')
    if not source_current:
        warnings.append('Research source fingerprints differ or are absent. Run a new backtest before checking recurrence.')
    observations, buckets, grouped = [], defaultdict(list), defaultdict(lambda: {'wins': [], 'other': []})
    omitted = 0
    for trade in report.get('trades', []):
        net = _number(trade.get('pnl_rr_net'))
        if net is None or not trade.get('opened_at'):
            omitted += 1
            continue
        at = utc(trade['opened_at'])
        available = at + timedelta(minutes=minutes)
        buckets[available.hour].append({'r': net})
        snapshot = fm_snapshot(trade.get('features') or {}, strategy, catalog['formulas']) if config_current and source_current else []
        for fm in snapshot:
            if fm['value'] is not None:
                grouped[(fm['fm_id'], fm['name'], fm['field'])]['wins' if net > 0 else 'other'].append(fm['value'])
        observations.append({'trade_id': trade['trade_id'], 'signal_bar_open_utc': at.isoformat()+'Z',
                             'available_at_utc': available.isoformat()+'Z', 'net_r': net,
                             'outcome': 'WIN' if net > 0 else 'LOSS_OR_FLAT',
                             'entry': trade.get('entry_price_raw'), 'stop': trade.get('sl_price'),
                             'target': trade.get('tp2_price'), 'fm_values': snapshot})
    timing = [{'hour_utc': hour, **_group_stats(rows), 'sample_sufficient': len(rows) >= min_trades}
              for hour, rows in sorted(buckets.items())]
    summary = []
    for (fm_id, name, field), groups in sorted(grouped.items()):
        ranges = {key: {'count': len(values), 'min': min(values) if values else None,
                        'max': max(values) if values else None} for key, values in groups.items()}
        summary.append({'fm_id': fm_id, 'name': name, 'field': field, **ranges})
    verdict = report.get('verdict') or {}
    validated = (selection.get('method') == 'holdout' and verdict.get('verdict') == 'PASS'
                 and report.get('account', {}).get('economics_complete') is True
                 and report.get('status') == 'COMPLETED')
    if not validated:
        warnings.append('No complete passing holdout is attached. Recurrences are exploratory review candidates.')
    if omitted:
        warnings.append(f'{omitted} records lack a finite net result or entry time and were omitted.')
    return {'ok': True, 'execution_id': report.get('execution_id'), 'selection': selection,
            'source': report.get('source'), 'config': report.get('config'),
            'config_current': config_current, 'source_current': source_current,
            'validation': 'HOLDOUT_PASSED' if validated else 'EXPLORATORY',
            'statistics': _group_stats([{'r': row['net_r']} for row in observations]),
            'timing': timing, 'fm_summary': summary, 'observations': observations[-200:],
            'observation_count': len(observations), 'minimum_bucket_trades': min_trades,
            'warnings': warnings, 'timing_basis': 'UTC signal availability at candle close; not a tested time filter',
            'execution_mode': 'REVIEW_ONLY'}


def _load(execution_id):
    report = execution_report(execution_id)['report']
    if not report:
        raise ValueError('Choose a completed research report')
    return report


def analyze(execution_id):
    from src.control_plane.research_capabilities import research_capabilities
    _, identity = _config()
    return analyze_report(_load(execution_id), research_capabilities(), identity, _source_hashes(),
                          min_trades=research_policy()['holdout']['min_trades'])


def current_signal(rows, price, stamp, strategy, config, catalog, strategy_info, policy, *, now=None):
    """Replay an observed closed-bar window with canonical feature/context producers."""
    import pandas as pd
    from features.feature_pipeline import FeaturePipeline
    from features.feature_schema import CANONICAL_FEATURES
    from features.strategy_context import context_arrays, row_context_values

    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    stamp = utc(stamp)
    if not rows or _number(price) is None or price <= 0:
        raise ValueError('Missing or invalid public market observations')
    quote_age = (now - stamp).total_seconds()
    if not -policy['max_quote_future_ms']/1000 <= quote_age <= policy['max_quote_age_ms']/1000:
        raise ValueError('Public quote is stale or in the future')
    times = [utc(row['timestamp']) for row in rows]
    if any((b-a).total_seconds() != 900 for a, b in zip(times, times[1:])):
        raise ValueError('Closed-bar history has gaps, duplicates or unordered bars')
    available = times[-1] + timedelta(minutes=15)
    age = (now - available).total_seconds()
    if age < 0:
        raise ValueError('An unfinished candle cannot be used as a signal')
    if age > policy['max_signal_age_seconds']:
        return {'status': 'EXPIRED', 'available_at_utc': available.isoformat()+'Z',
                'reason': 'The latest closed-bar entry window has expired. Wait for the next M15 close.',
                'signal_id': None}
    frame = pd.DataFrame(rows)
    frame['timestamp'] = pd.to_datetime(frame['timestamp'], utc=True).dt.tz_localize(None)
    frame.attrs['instrument'] = 'BTCUSDT'
    pipeline = FeaturePipeline(frame, timeframe='M15')
    enriched, _ = pipeline.run()
    if enriched.empty or utc(enriched.iloc[-1]['timestamp']) != times[-1]:
        raise ValueError('Latest closed bar has no complete feature row')
    contexts = context_arrays(enriched, pipeline._fp_cfg['swing_window'])
    result, features = None, None
    for i, row in enumerate(enriched.to_dict('records')):
        features = {key: float(row[key]) for key in CANONICAL_FEATURES}
        features.update(row_context_values(contexts, i,
            {'instrument': 'BTCUSDT', 'timeframe': 'M15', 'timestamp': row['timestamp']}, features))
        result = strategy.compute(features, {
            **{key: float(row[key]) for key in ('open', 'high', 'low', 'close', 'volume')},
            'timestamp': row['timestamp'].to_pydatetime()})
    common = {'available_at_utc': available.isoformat()+'Z', 'signal_bar_open_utc': times[-1].isoformat()+'Z',
              'quote_time_utc': stamp.isoformat()+'Z', 'observed_price': price, 'history_bars': len(rows),
              'fm_values': fm_snapshot(features, strategy_info, catalog['formulas']),
              'signal_id': f"{strategy_info['id']}:BTCUSDT:M15:LONG:{available.isoformat()}",
              'expires_at_utc': (available+timedelta(seconds=policy['max_signal_age_seconds'])).isoformat()+'Z'}
    if result.signal != 'BUY':
        return {**common, 'status': 'NO_MATCH', 'reason': str(result.reason or 'Strategy has no LONG signal on the latest closed bar')}
    geometry = [getattr(result, key, None) for key in ('entry', 'sl', 'tp')]
    if any(_number(value) is None for value in geometry):
        raise ValueError('Strategy returned missing or non-finite trade prices')
    entry, stop, target = map(float, geometry)
    if not stop < entry < target or not stop < price < target:
        return {**common, 'status': 'INVALIDATED', 'reason': 'Current price or proposed geometry is outside the strategy stop/target'}
    if not math.isclose(entry, float(enriched.iloc[-1]['close']), rel_tol=0., abs_tol=1e-9):
        return {**common, 'status': 'UNSUPPORTED_ENTRY', 'reason': 'Pending-price entry is not supported by the validated close-entry backtest'}
    return {**common, 'status': 'MATCH_FOR_REVIEW', 'reason': str(result.reason or 'Configured strategy has reappeared'),
            'entry': entry, 'stop': stop, 'target': target,
            'account_approval': 'NOT_EVALUATED', 'execution_mode': 'REVIEW_ONLY'}


def scan(execution_id):
    from src.control_plane.research_capabilities import research_capabilities
    from src.research.paper_sessions import PublicMarket, load_policy
    from strategies.strategy_orchestrator import _STRATEGY_CLASSES

    report = _load(execution_id)
    selection, source = report['selection'], report['source']
    if (selection.get('instrument'), source.get('timeframe'), selection.get('direction')) != ('BTCUSDT', 'M15', 'LONG'):
        raise ValueError('Current public-feed checks support BTCUSDT M15 LONG. Historical evidence supports the other report scopes.')
    config, identity = _config()
    sources, catalog = _source_hashes(), research_capabilities()
    analysis = analyze_report(report, catalog, identity, sources, min_trades=research_policy()['holdout']['min_trades'])
    if not analysis['config_current'] or not analysis['source_current']:
        raise ValueError('Report source/configuration is stale. Run a new backtest before checking recurrence.')
    strategy_info = next(row for row in catalog['strategies'] if row['id'] == selection['strategy_id'])
    strategy = _STRATEGY_CLASSES[selection['strategy_id']]('BTCUSDT', 'M15')
    policy = load_policy()
    rows, price, stamp = PublicMarket(policy).poll()
    signal = current_signal(rows, price, stamp, strategy, config, catalog, strategy_info, policy)
    if _config()[1] != identity or _source_hashes() != sources:
        raise ValueError('Source/configuration changed during observation; refresh and re-run the backtest.')
    if signal.get('expires_at_utc') and utc(signal['expires_at_utc']) < datetime.now(timezone.utc).replace(tzinfo=None):
        signal.update(status='EXPIRED', reason='Entry window expired during observation; wait for the next close.')
    return {'ok': True, 'execution_id': execution_id, 'signal': signal,
            'validation': analysis['validation'], 'execution_mode': 'REVIEW_ONLY',
            'warnings': analysis['warnings'] + [
                'Current strategy state is replayed from the public feed window, not recovered from the historical backtest.',
                'FM ranges and entry-hour summaries are descriptive. They do not gate this signal.',
                'Prices are indicative. Position size, account limits and broker execution require a separate trade review.']}

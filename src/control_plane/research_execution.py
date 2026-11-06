"""Isolated, source-pinned strategy research, using canonical exits and account booking.

Three methods, all launched and monitored from the dashboard:
  account_backtest — exploration on any saved window (each launch is a ledger touch);
  holdout          — one shot per (instrument, direction, strategy, timeframe) on a window that
                     starts after every touch this route has recorded for that key (EPIC-87
                     STORY-87.4; a claim made before the timeframe joined the key covers every
                     timeframe);
  scanner_results  — re-walks recorded scanner detections and splits them by whether the
                     selected strategy agreed on that bar.
No live orders, production mutation, parameter search or model promotion. FM selection
is a registered dependency focus, not an entry-rule edit. Rules live in
configs/research/hypothesis_research_policy.json and are embedded in every plan.
"""
from __future__ import annotations

import argparse
from collections import Counter
import dataclasses
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import uuid

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / 'results/research_execution'
WINDOWS = {'last_500': 500, 'last_2000': 2000, 'full_run': None}
POLICY_PATH = ROOT / 'configs/research/hypothesis_research_policy.json'
METHODS = ('account_backtest', 'holdout', 'scanner_results')
CLAIMS = 'holdout_claims'
VALIDATION = {'account_backtest': 'EXPLORATORY_NOT_HOLDOUT', 'holdout': 'HOLDOUT_ONE_SHOT',
              'scanner_results': 'SCANNER_ATTRIBUTION_EXPLORATORY'}


def research_policy(path=None):
    """Strict read of the pre-registered research rules; a missing key is an error."""
    raw = json.loads(Path(path or POLICY_PATH).read_text(encoding='utf-8'))
    required = {'exploration': ('max_evaluation_bars', 'warmup_bars'),
                'holdout': ('min_trades', 'bootstrap_resamples', 'bootstrap_seed', 'ci_level', 'min_ci_lower_net_r'),
                'scanner_attribution': ('clock_offset_hours', 'min_clock_match_fraction', 'price_match_tolerance')}
    missing = [f'{section}.{key}' for section, keys in required.items() for key in keys if key not in raw.get(section, {})]
    if missing:
        raise KeyError(f'{POLICY_PATH.name} missing {missing}')
    return {section: {key: raw[section][key] for key in keys} for section, keys in required.items()}


def utc(value):
    """ISO timestamp (Z, offset or naive UTC) -> naive UTC datetime."""
    moment = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    return moment.astimezone(timezone.utc).replace(tzinfo=None) if moment.tzinfo is not None else moment


def trial_key(request, timeframe):
    """One trial per (instrument, direction, strategy, timeframe); FM labels are observation focuses, not variants.

    The same strategy on another timeframe is a different trial (EPIC-87 STORY-87.4): it reads different bars.
    """
    if timeframe not in TIMEFRAMES:
        raise ValueError(f'Unsupported research timeframe {timeframe!r}; expected one of {TIMEFRAMES}')
    return hashlib.sha256('|'.join((request['instrument'], request['direction'], request['strategy_id'], timeframe)).encode()).hexdigest()


def legacy_trial_key(request):
    """The key used before 2026-11-06: one trial per (instrument, direction, strategy) on every timeframe.

    A holdout claimed under it spent that strategy on all timeframes, so it still refuses every timeframe."""
    return hashlib.sha256('|'.join((request['instrument'], request['direction'], request['strategy_id'])).encode()).hexdigest()


def plan_timeframe(plan):
    """The timeframe a plan evaluates: its projection rule (STORY-87.2), else its source file's timeframe."""
    return plan.get('timeframe') or plan.get('source', {}).get('timeframe')


def _touches(item, request, timeframe):
    """Did a ledger plan research this trial? A plan without a recorded timeframe counts for every timeframe."""
    other = item['request']
    if (other['instrument'], other['direction'], other['strategy_id']) != (request['instrument'], request['direction'], request['strategy_id']):
        return False
    recorded = plan_timeframe(item)
    return recorded is None or recorded == timeframe


def _plan_method(plan):
    # Plans written before methods existed were explorations.
    return plan['request'].get('method', 'account_backtest')


def _ledger():
    """Every launched plan (request.json) of this route, oldest first. Unreadable entries fail closed."""
    if not OUTPUT.is_dir():
        return []
    plans = []
    for folder in OUTPUT.iterdir():
        if not (folder.is_dir() and re.fullmatch('[a-f0-9]{64}', folder.name) and (folder / 'request.json').is_file()):
            continue
        plans.append(json.loads((folder / 'request.json').read_text(encoding='utf-8')))
    return sorted(plans, key=lambda plan: plan['source']['end_utc'])


def _claim_path(key):
    return OUTPUT / CLAIMS / (key + '.json')


def require_holdout_window(plan):
    """One shot per trial key, and only on data this route has not already touched for that key."""
    request, timeframe = plan['request'], plan_timeframe(plan)
    key = trial_key(request, timeframe)
    if plan['trial_key'] != key:
        raise ValueError('Holdout plan carries a trial key that does not match its instrument/direction/strategy/timeframe')
    label = f"{request['instrument']} {request['direction']} {request['strategy_id']} {timeframe}"
    legacy = _claim_path(legacy_trial_key(request))
    if legacy.is_file():
        owner = json.loads(legacy.read_text(encoding='utf-8'))
        raise ValueError(f"Holdout already spent for {request['instrument']} {request['direction']} {request['strategy_id']} on every "
                         f"timeframe (claimed before timeframes were separate; execution {owner.get('plan_id')}).")
    claim = _claim_path(key)
    if claim.is_file():
        owner = json.loads(claim.read_text(encoding='utf-8'))
        if owner.get('plan_id') != plan.get('plan_id'):
            raise ValueError(f"Holdout already spent for {label} (execution {owner.get('plan_id')}). "
                             f"A strategy gets one holdout per timeframe.")
        return
    touched = [utc(item['source']['end_utc']) for item in _ledger()
               if item.get('plan_id') != plan.get('plan_id') and _touches(item, request, timeframe)]
    start = utc(plan['evaluation_window']['start_utc'])
    if touched and start <= max(touched):
        raise ValueError(f'Holdout window starts {start.isoformat()} but {label} was already researched '
                         f'through {max(touched).isoformat()}. Choose a saved run that starts after that date.')


def _hash(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(65536), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _token(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _json_value(value):
    if isinstance(value, dict):
        return {str(k): _json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _write(path, value, *, exclusive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(_json_value(value), indent=2, allow_nan=False).encode()
    if exclusive:
        with path.open('xb') as handle:
            handle.write(raw)
    else:
        temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
        temporary.write_bytes(raw)
        temporary.replace(path)


def _folder(execution_id):
    if not isinstance(execution_id, str) or not re.fullmatch('[a-f0-9]{64}', execution_id):
        raise ValueError('Invalid research execution ID')
    folder = OUTPUT / execution_id
    if not folder.resolve().is_relative_to(OUTPUT.resolve()):
        raise ValueError('Research output escapes its namespace')
    return folder


def _source_hashes():
    paths = list((ROOT / 'src').rglob('*.py'))
    paths += [p for p in (ROOT / 'configs').rglob('*') if p.is_file() and p.suffix in ('.json','.yaml','.yml','.toml')]
    paths += [ROOT / 'active_models.yaml']
    paths += [p for p in (ROOT / 'models').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    return {p.relative_to(ROOT).as_posix(): _hash(p) for p in sorted(paths)}


def _config():
    from config_layer.production_config import get_active_version
    version = get_active_version()
    if not re.fullmatch('[A-Za-z0-9_.-]+', version):
        raise ValueError('Invalid active configuration')
    path = ROOT / 'configs/production' / (version + '.json')
    raw = path.read_bytes()
    return json.loads(raw), {'version': version, 'sha256': hashlib.sha256(raw).hexdigest()}


def priced_specs(specs, instrument, price):
    """instrument_specs with a FRACTION_OF_PRICE commission resolved to price units at ``price``.

    The cost authority (research.costs.ComponentCostModel) charges per-unit price amounts; an
    exchange fee that is a share of notional is converted here, per trade, at the caller's price.
    Blocks without that basis are returned unchanged.
    """
    block = specs[instrument]['round_trip_cost']
    if block.get('commission_basis') != 'FRACTION_OF_PRICE':
        return specs
    fraction = block['commission_fraction']
    if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not 0 <= fraction < 0.01:
        raise ValueError(f'instrument_specs.{instrument}.round_trip_cost.commission_fraction must be a fraction below 1%')
    if not (isinstance(price, (int, float)) and math.isfinite(price) and price > 0):
        raise ValueError('A positive price is required to price a fraction-of-price commission')
    priced = dict(specs)
    # Once priced, the block is an ordinary per-unit block (research.costs.COMMISSION_PER_UNIT).
    priced[instrument] = {**specs[instrument], 'round_trip_cost': {**block, 'commission': fraction * float(price),
                                                                   'commission_basis': 'PRICE_UNITS_PER_UNIT'}}
    return priced


def account_context(config, instrument, direction):
    from core.position_sizing import AccountRules, NetTargetPolicy, instrument_spec, require_tp2_final
    from core.position_sizing import target_exit_round_trip_cost_per_unit
    specs = config['instrument_specs']
    # Exact declared contracts only: no aliases, FX fallback or leveraged substitution.
    if not re.fullmatch('[A-Z0-9]+', instrument or '') or not isinstance(specs.get(instrument), dict):
        raise ValueError(f'Only instruments with a declared instrument_specs contract can be booked ({", ".join(k for k in specs if not k.startswith("_"))}). No alias, FX fallback or leveraged substitution is allowed.')
    market = specs[instrument].get('market', 'CFD')
    if market == 'SPOT' and direction != 'LONG':
        raise ValueError(f'{instrument} is a spot contract: it can only be bought then sold (LONG). Shorting needs margin or derivatives, which are not declared.')
    block = specs[instrument].get('round_trip_cost', {})
    if block.get('status') != 'MEASURED':
        raise ValueError(f"{instrument} cost contract status is {block.get('status')!r}: confirm the declared fees/spread/slippage "
                         f"in the active configuration's instrument_specs.{instrument} before research can book it.")
    rules = AccountRules.from_capital_management(config['capital_management'], consumer='research_execution')
    spec = instrument_spec(specs, instrument, consumer='research_execution')
    # A fraction-of-price fee is validated at a unit reference price; each trade is re-priced at its own levels.
    target_exit_round_trip_cost_per_unit(priced_specs(specs, instrument, 1.0), instrument, consumer='research_execution')
    require_tp2_final(config['execution_planner'], consumer='research_execution')
    policy = NetTargetPolicy.from_capital_management(config['capital_management'], consumer='research_execution')
    if policy is None:
        raise ValueError('The current account minimum-net admission policy must be enabled')
    if config['backtest']['cost_basis'] != 'measured_component':
        raise ValueError('Research account execution requires the declared measured cost basis')
    ttl = config['setup']['trade_ttl_candles']
    if ttl is not None and (isinstance(ttl, bool) or not isinstance(ttl, int) or ttl < 1):
        raise ValueError('Invalid configured trade TTL')
    return {**dataclasses.asdict(rules), 'max_sl_inr': rules.max_sl_inr,
            'investment_inr': rules.investment_inr, 'minimum_net_inr': policy.min_net_target_inr(rules.capital_inr),
            'tp1_fraction': 0.0, 'compounding': False, 'cost_basis': 'measured_component',
            'market': market, 'notional_cap_inr': rules.investment_inr if market == 'SPOT' else None,
            'commission_basis': block.get('commission_basis', 'PRICE_UNITS_PER_UNIT')}


CORPUS_SOURCE = re.compile(r'corpus:(?P<path>[A-Za-z0-9_./-]+)@(?P<start>\d{4}-\d{2}-\d{2})\.\.(?P<end>\d{4}-\d{2}-\d{2})')
# Timeframes this route can read from a file. W1/MN1 follow the market calendar and have no fixed bar width
# (strategy_execution.bar_times refuses them); they join once a calendar-built corpus exists (STORY-87.2).
TIMEFRAMES = ('M5', 'M15', 'H1', 'H4', 'D1')


def research_corpora(instrument):
    """Clock-reviewed corpus files named exactly <INSTRUMENT>_<TF>.csv under data/ (no inference of either)."""
    from data_ingestion.clock_registry import load_registry
    from data_ingestion.corpus_store import load
    import pandas as pd
    if not re.fullmatch('[A-Z0-9]+', instrument or ''):
        raise ValueError('Invalid instrument')
    rows = []
    for key, record in sorted(load_registry().items()):
        name = Path(key).name
        match = re.fullmatch(re.escape(instrument) + '_(' + '|'.join(TIMEFRAMES) + r')\.csv', name)
        path = ROOT / key
        if not (match and record.user_reviewed and key.startswith('data/') and path.is_file()):
            continue
        row = {'path': key, 'timeframe': match.group(1), 'clock_id': record.clock_id,
               'reviewed_by': record.reviewed_by, 'bytes': path.stat().st_size}
        try:
            # Metadata only. Execution still performs its existing full sequence admission.
            corpus = load(path, instrument, match.group(1), sequence_check=False)
            stamps = pd.to_datetime(corpus.frame(parse_dates=['timestamp'])['timestamp'], utc=True)
            if stamps.empty or stamps.isna().any():
                raise ValueError('File has no complete timestamp range')
            row['date_range'] = {'status': 'AVAILABLE', 'min_date': stamps.min().date().isoformat(),
                                 'max_date': stamps.max().date().isoformat(), 'basis': 'UTC'}
        except Exception as exc:
            row['date_range'] = {'status': 'UNAVAILABLE', 'reason': str(exc)}
        rows.append(row)
    return {'ok': True, 'instrument': instrument, 'corpora': rows}


def _corpus_source(instrument, spec):
    """A date window cut straight from a clock-reviewed corpus, loaded through the corpus SSOT (UTC)."""
    from data_ingestion.corpus_store import load
    import pandas as pd
    match = CORPUS_SOURCE.fullmatch(spec)
    if match is None:
        raise ValueError('Data source must look like corpus:<data path>@YYYY-MM-DD..YYYY-MM-DD')
    listed = {row['path']: row for row in research_corpora(instrument)['corpora']}
    if match['path'] not in listed:
        raise ValueError(f"{match['path']} is not a clock-reviewed {instrument} corpus")
    timeframe = listed[match['path']]['timeframe']
    first, last = datetime.fromisoformat(match['start']), datetime.fromisoformat(match['end'])
    if last < first:
        raise ValueError('The data window ends before it starts')
    corpus = load(ROOT / match['path'], instrument, timeframe, sequence_check=True)
    stamps = pd.to_datetime(corpus.frame(parse_dates=['timestamp'])['timestamp'], utc=True).dt.tz_localize(None)
    # Inclusive calendar dates in UTC: the end date covers its whole day.
    stamps = stamps[(stamps >= first) & (stamps < last + pd.Timedelta(days=1))]
    if stamps.empty:
        raise ValueError(f"No {timeframe} bars in {match['path']} between {match['start']} and {match['end']}")
    return {'path': match['path'], 'sha256': corpus.sha256, 'timeframe': timeframe,
            'start_utc': stamps.iloc[0].isoformat(), 'end_utc': stamps.iloc[-1].isoformat(),
            'manifest_sha256': None, 'clock': {'status': 'RESOLVED', 'clock_id': listed[match['path']]['clock_id'],
                                               'basis': 'corpus SSOT canonical UTC'}}


def _source_run(instrument, source_run_id):
    from src.control_plane.dashboard_api import _resolve_run
    from src.charts.recorded_run_evidence import recorded_clock
    if source_run_id.startswith('corpus:'):
        return _corpus_source(instrument, source_run_id)
    run = _resolve_run(instrument, source_run_id)
    if run is None:
        raise ValueError('Select a saved run belonging to this instrument')
    manifest = json.loads((run.run_dir / 'run_manifest.json').read_text(encoding='utf-8'))
    summary = json.loads(run.summary_path.read_text(encoding='utf-8'))
    ssot = manifest['corpus']['ssot']
    if ssot.get('bound') is not True or ssot.get('instrument') != instrument:
        raise ValueError('Source run needs a bound canonical corpus manifest')
    path = Path(ssot['corpus_path'])
    if not path.is_absolute():
        path = ROOT / path
    if not path.resolve().is_relative_to((ROOT / 'data').resolve()) or not path.is_file():
        raise ValueError('Recorded corpus is unavailable or outside the repository data namespace')
    digest = _hash(path)
    if digest != ssot['corpus_sha256'] or digest != summary.get('dataset_hash'):
        raise ValueError('Recorded corpus hash no longer matches this saved run')
    clock = recorded_clock(run, summary, corpus_sha=digest)
    if clock.status != 'RESOLVED':
        raise ValueError('Source run clock is unresolved: ' + clock.note)
    timeframe = ssot['timeframe']
    if timeframe not in TIMEFRAMES:
        raise ValueError('Unsupported recorded timeframe')
    period = manifest['corpus']
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': digest, 'timeframe': timeframe,
            'start_utc': clock.convert(period['start']), 'end_utc': clock.convert(period['end']),
            'manifest_sha256': _hash(run.run_dir / 'run_manifest.json'), 'clock': clock.describe()}


def evaluation_window(source, window, instrument, projection=None):
    """The exact bars a preset evaluates: the saved run's window, then its tail. Loaded through the corpus SSOT.

    With a projection (STORY-87.2) the bars are the projected bars, so a holdout is fixed on what it evaluates."""
    from data_ingestion.corpus_store import load
    import pandas as pd
    corpus = load(ROOT / source['path'], instrument, source['timeframe'], sequence_check=True)
    if corpus.sha256 != source['sha256']:
        raise ValueError('Corpus changed since the saved run was bound')
    frame = corpus.frame(parse_dates=['timestamp'])
    frame['timestamp'] = pd.to_datetime(frame['timestamp'], utc=True).dt.tz_localize(None)
    if projection is not None:
        frame = project_source(corpus, frame, projection)
    from research.timeframe_build import window_membership
    stamps = frame.loc[window_membership(frame, utc(source['start_utc']), utc(source['end_utc'])), 'timestamp']
    if window != 'full_run':
        stamps = stamps.tail(WINDOWS[window])
    if stamps.empty:
        raise ValueError('The selected window has no bars')
    return {'start_utc': stamps.iloc[0].isoformat(), 'end_utc': stamps.iloc[-1].isoformat(), 'bars': int(len(stamps))}


def projection_for(source, timeframe, instrument):
    """The projection identity for evaluating `source` (an M15 corpus) on `timeframe`, or None for the file itself.

    CORPUS_AUTHORITY.md §3: a higher timeframe is a deterministic function of the admitted M15 artifact, never a
    second corpus, so the route projects in memory instead of reading an HTF file."""
    from data_ingestion.corpus_store import load
    from research.timeframe_build import RULES, projection_identity
    if timeframe not in TIMEFRAMES:
        raise ValueError(f'Unsupported research timeframe {timeframe!r}; expected one of {TIMEFRAMES}')
    if timeframe == source['timeframe']:
        return None
    if source['timeframe'] != 'M15' or timeframe not in RULES:
        raise ValueError(f"Only an M15 corpus can be projected (to {', '.join(r for r in RULES if r in TIMEFRAMES)}); "
                         f"this source is {source['timeframe']} and {timeframe} was asked")
    corpus = load(ROOT / source['path'], instrument, source['timeframe'], sequence_check=True)
    if corpus.sha256 != source['sha256']:
        raise ValueError('Corpus changed since the saved run was bound')
    return projection_identity(corpus, timeframe)


def project_source(corpus, frame, projection):
    """Project an admitted corpus frame as `projection` declares, refusing a parent that is not the one recorded."""
    from research.timeframe_build import project_frame, projection_identity
    if projection_identity(corpus, projection['rule']) != projection:
        raise ValueError('Projection identity changed since preflight (parent bytes, producer or calendar)')
    return project_frame(frame, projection['rule'], corpus.calendar)


def _scanner_source(instrument):
    """The scanner detection stream the dashboard shows for this instrument, bound by bytes."""
    from src.control_plane.dashboard_api import TradingDashboardAPI
    path = TradingDashboardAPI()._find_opportunity_file(instrument)
    if path is None:
        raise ValueError(f'No recorded scanner detections exist for {instrument}; run the scanner first.')
    path = Path(path).resolve()
    if not path.is_relative_to((ROOT / 'logs').resolve()) or not path.is_file():
        raise ValueError('Scanner records are outside the repository logs namespace')
    return {'path': path.relative_to(ROOT.resolve()).as_posix(), 'sha256': _hash(path), 'bytes': path.stat().st_size}


def prepare_execution(body):
    from src.control_plane.research_capabilities import research_capabilities
    allowed = {'instrument','source_run_id','strategy_id','fm_id','direction','window','method','timeframe','expected_provenance','plan_id','retry_failed'}
    if not isinstance(body, dict) or set(body) - allowed:
        raise ValueError('Unsupported research request fields')
    if 'retry_failed' in body and not isinstance(body['retry_failed'],bool):
        raise ValueError('Retry must be an explicit boolean')
    request = {key: body.get(key) for key in ('instrument','source_run_id','strategy_id','fm_id','direction','window','method')}
    if any(not isinstance(value,str) or not value or len(value)>300 for value in request.values()):
        raise ValueError('Research selections must be non-empty supported identifiers')
    if not isinstance(request['instrument'], str) or not re.fullmatch('[A-Z0-9_.-]+', request['instrument']):
        raise ValueError('Invalid instrument')
    if not isinstance(request['source_run_id'], str) or not request['source_run_id']:
        raise ValueError('An explicit saved run is required')
    if request['direction'] not in ('LONG','SHORT') or request['window'] not in WINDOWS:
        raise ValueError('Choose a supported direction and evaluation window')
    if request['method'] not in METHODS:
        raise ValueError(f'Choose a supported research method ({", ".join(METHODS)})')
    caps = research_capabilities()
    if body.get('expected_provenance') != caps['provenance']:
        raise ValueError('Capability/configuration evidence changed. Refresh the hypothesis before executing.')
    strategy = next((s for s in caps['strategies'] if s['id'] == request['strategy_id']), None)
    if strategy is None or not any(b['fm_id'] == request['fm_id'] and b['selectable'] for b in strategy['bindings']):
        raise ValueError('The selected FM is not an available dependency of this registered strategy')
    policy = research_policy()
    config, identity = _config()
    account = account_context(config, request['instrument'], request['direction'])
    source = _source_run(request['instrument'], request['source_run_id'])
    method = request['method']
    # STORY-87.2: the evaluated timeframe; absent = the source file's own timeframe (no projection).
    if 'timeframe' in body and (not isinstance(body['timeframe'], str) or body['timeframe'] not in TIMEFRAMES):
        raise ValueError(f'Choose a supported research timeframe ({", ".join(TIMEFRAMES)})')
    timeframe = body.get('timeframe') or source['timeframe']
    projection = projection_for(source, timeframe, request['instrument'])
    request['timeframe'] = timeframe
    plan = {'schema':'strategy_research_request_v1','request':request,'config':identity,
            'source':source,'account':account,'strategy_source_sha256':strategy['source_sha256'],
            'source_hashes':_source_hashes(), 'capability_provenance':caps['provenance'],
            'exit_policy':'Strategy-native final target, full position, SL-first, configured TTL or window-end market close',
            'scope':'Isolated registered strategy; no CRT/Fusion veto or live order path; selected FM is an observation focus, not an ablation',
            'validation':VALIDATION[method], 'trial_key':trial_key(request, timeframe),
            'timeframe':timeframe, 'projection':projection,
            'max_evaluation_bars':policy['exploration']['max_evaluation_bars'],
            'policy':{'exploration':policy['exploration'], **({'holdout':policy['holdout']} if method=='holdout' else {}),
                      **({'scanner_attribution':policy['scanner_attribution']} if method=='scanner_results' else {})}}
    if method == 'scanner_results':
        plan['scanner'] = _scanner_source(request['instrument'])
    if method == 'holdout':
        # A holdout is judged on the bars it actually evaluates, fixed here and re-checked by the worker.
        plan['evaluation_window'] = evaluation_window(source, request['window'], request['instrument'], projection)
    plan['plan_id'] = _token(plan)
    if method == 'holdout':
        require_holdout_window(plan)
    return plan


def launch_execution(body, manager):
    plan = prepare_execution(body)
    if body.get('plan_id') != plan['plan_id']:
        raise ValueError('Preflight scope changed; review a new execution plan')
    folder = _folder(plan['plan_id'])
    pointer = folder / 'job.json'
    if pointer.is_file():
        existing = json.loads(pointer.read_text(encoding='utf-8'))
        record = manager.get_run(existing['job_id'])
        if record is None:
            raise ValueError('Previous submission exists but job state is unavailable; inspect job history')
        snapshot = manager.snapshot(record)
        if body.get('retry_failed'):
            if snapshot['status'] != 'failed' or snapshot.get('exit_code') is None or (folder/'report.json').exists():
                raise ValueError('Retry requires a failed job with confirmed process exit and no result')
            # One retry per failed attempt; preserve the old pointer and claim as evidence.
            _write(folder/('retry_' + existing['job_id'] + '.json'),existing,exclusive=True)
            record = manager.create_run('research.strategy_hypothesis', {'request':str((folder/'request.json').relative_to(ROOT)), 'instrument':plan['request']['instrument']})
            _write(pointer,{'job_id':record.run_id,'execution_id':plan['plan_id']})
            return {'ok':True,'execution_id':plan['plan_id'],'job':manager.snapshot(record),'reused':False}
        return {'ok':True,'execution_id':plan['plan_id'],'job':snapshot,'reused':True}
    folder.mkdir(parents=True, exist_ok=True)
    try:
        _write(folder / 'launch_claim.json', {'plan_id':plan['plan_id']}, exclusive=True)
    except FileExistsError:
        raise ValueError('Submission already attempted; inspect job history before retrying an uncertain launch') from None
    _write(folder / 'request.json', plan, exclusive=True)
    if plan['request'].get('method') == 'holdout':
        # The one-shot claim is taken before any job exists; a second plan for the key is refused.
        try:
            _write(_claim_path(plan['trial_key']), {'plan_id':plan['plan_id'],'request':plan['request'],
                   'claimed_at':datetime.now(timezone.utc).isoformat()}, exclusive=True)
        except FileExistsError:
            raise ValueError('Holdout already spent for this strategy, direction and timeframe') from None
    record = manager.create_run('research.strategy_hypothesis', {'request':str((folder / 'request.json').relative_to(ROOT)), 'instrument':plan['request']['instrument']})
    _write(pointer, {'job_id':record.run_id,'execution_id':plan['plan_id']}, exclusive=True)
    return {'ok':True,'execution_id':plan['plan_id'],'job':manager.snapshot(record),'reused':False}


def _report_summary(report):
    keys = ('status', 'statistics', 'verdict', 'validation', 'evaluation', 'groups')
    summary = {key: report[key] for key in keys if key in report}
    summary['account_rejected'] = report.get('counters', {}).get('account_rejected', 0)
    if isinstance(summary.get('groups'), dict):
        summary['groups'] = {name: group.get('statistics') for name, group in summary['groups'].items()}
    return summary


def list_executions(manager, limit=200):
    """Every research launch of this route, newest first, with live job state and result summary."""
    rows = []
    if not OUTPUT.is_dir():
        return {'ok': True, 'executions': rows}
    folders = [f for f in OUTPUT.iterdir() if f.is_dir() and re.fullmatch('[a-f0-9]{64}', f.name)]
    folders.sort(key=lambda f: (f / 'launch_claim.json').stat().st_mtime if (f / 'launch_claim.json').is_file() else 0, reverse=True)
    for folder in folders[:limit]:
        row = {'execution_id': folder.name, 'job': None, 'summary': None, 'error': None}
        try:
            claim = folder / 'launch_claim.json'
            row['launched_at'] = datetime.fromtimestamp(claim.stat().st_mtime, timezone.utc).isoformat() if claim.is_file() else None
            if (folder / 'request.json').is_file():
                plan = json.loads((folder / 'request.json').read_text(encoding='utf-8'))
                row['request'] = {**plan['request'], 'method': _plan_method(plan)}
                row['source'] = {key: plan['source'][key] for key in ('timeframe', 'start_utc', 'end_utc')}
                row['timeframe'] = plan_timeframe(plan)
                row['config_version'] = plan['config'].get('version')
            row['retries'] = len(list(folder.glob('retry_*.json')))
            if (folder / 'job.json').is_file():
                pointer = json.loads((folder / 'job.json').read_text(encoding='utf-8'))
                record = manager.get_run(pointer['job_id'])
                row['job'] = manager.snapshot(record) if record is not None else {'run_id': pointer['job_id'], 'status': 'unknown'}
            if (folder / 'report.json').is_file():
                row['summary'] = _report_summary(json.loads((folder / 'report.json').read_text(encoding='utf-8')))
        except (OSError, ValueError, KeyError) as exc:
            row['error'] = f'{type(exc).__name__}: {exc}'
        rows.append(row)
    return {'ok': True, 'executions': rows}


def execution_report(execution_id):
    folder = _folder(execution_id)
    path = folder / 'report.json'
    if not path.is_file():
        return {'ok':True,'execution_id':execution_id,'report':None}
    if not path.resolve().is_relative_to(OUTPUT.resolve()) or path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('Invalid research result artifact')
    return {'ok':True,'execution_id':execution_id,'report':json.loads(path.read_text(encoding='utf-8'))}

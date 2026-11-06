"""STORY-87.6 / 87.9: evidence rows for every trade and refusal, and the information-only risk summary.

Each test names the defect it catches. Reports come from the real journal through `execute_frame` (the same
bars as test_account_limits: a LONG trade opens on bar 0 and stops on bar 1, a new UTC day starts on bar 4).
"""
import copy
import json

import pytest

from research import route_evidence as ev
from src.research.strategy_execution import make_journal
from tests.test_account_limits import _run
from tests.test_research_execution import config  # noqa: F401  (config is a fixture)


def _report(config, *, daily_cap_from_first_loss=False):
    journal = make_journal(config, 'XAUUSD')
    if daily_cap_from_first_loss:
        loss = -_run(config, make_journal(config, 'XAUUSD'))['trades'][0]['pnl_inr_pre_tax']
        journal.account_limits['max_daily_loss_pct'] = loss / journal.account_limits['capital_inr'] * 100.0
    report = _run(config, journal)
    report.update(execution_id='e' * 64, validation='EXPLORATORY_NOT_HOLDOUT',
                  selection={'instrument': 'XAUUSD', 'direction': 'LONG', 'strategy_id': 'S2', 'fm_id': 'FM-042',
                             'method': 'account_backtest'},
                  evaluation={'timeframe': 'M15', 'clock_id': 'mt5_icmarkets_xau', 'projection': None},
                  source={'sha256': 's' * 64}, config={'version': 'v2_test', 'sha256': 'c' * 64})
    return report


def test_every_trade_row_carries_its_bars_prices_money_and_gate_measurement(config):
    # Catches: a trade whose evidence cannot be placed in time, priced, or tied to the gate that admitted it.
    report = _report(config)
    rows = ev.rows_for(report)
    trades = [r for r in rows if r['kind'] == 'trade']
    assert len(trades) == len(report['trades']) == 3
    first = trades[0]
    assert first['trial'] == {**first['trial'], 'instrument': 'XAUUSD', 'direction': 'LONG', 'strategy_id': 'S2',
                              'timeframe': 'M15', 'clock_id': 'mt5_icmarkets_xau', 'report_status': report['status'],
                              'corpus_sha256': 's' * 64, 'config_version': 'v2_test'}
    assert first['bar_time']['decision_bar']['position'] == 0 and first['bar_time']['exit_bar']['position'] == 1
    assert first['holding_bars'] == 1 and first['exit_reason'] == 'STOPPED'
    assert first['effective_stop_price'] == report['trades'][0]['effective_stop_price']
    assert first['pnl_rr_net'] == report['trades'][0]['pnl_rr_net'] and first['pnl_inr_net'] == report['trades'][0]['pnl_inr_net']
    assert first['account_admission'] == {'daily_loss_pct': 0.0, 'open_risk_pct': 0.0, 'gate': 'PASSED',
                                          'potential_loss_pct': report['account_limits']['trade_risk_pct']}
    assert trades[1]['account_admission']['daily_loss_pct'] == pytest.approx(
        -report['trades'][0]['pnl_inr_pre_tax'] / report['account_limits']['capital_inr'] * 100.0)
    assert first['account_limits']['account_id'] == report['account_limits']['account_id']


def test_a_non_finite_or_absent_quantity_is_null_and_named_never_zero(config):
    # Catches: NaN reaching JSON, or a missing quantity silently recorded as 0.
    report = _report(config)
    report['trades'][0]['pnl_rr_after_tax'] = float('nan')
    report['trades'][0]['tax_inr'] = None
    row = ev.rows_for(report)[0]
    assert row['pnl_rr_after_tax'] is None and row['tax_inr'] is None
    assert {'pnl_rr_after_tax', 'tax_inr'} <= set(row['missing'])
    assert 'pnl_rr_net' not in row['missing']
    json.dumps(row, allow_nan=False)


def test_a_stop_widened_by_the_risk_floor_is_flagged(config):
    # Catches: the booked stop silently differing from the strategy's own stop.
    report = _report(config)
    assert ev.rows_for(report)[0]['stop_widened_by_risk_floor'] is False
    report['trades'][0]['effective_stop_price'] = report['trades'][0]['strategy_stop_price'] - 1.0
    assert ev.rows_for(report)[0]['stop_widened_by_risk_floor'] is True


def test_refusal_rows_name_the_constraint_and_what_the_gate_measured(config):
    # Catches: a refusal that does not say which limit stopped it or how close the account was.
    report = _report(config, daily_cap_from_first_loss=True)
    refusals = [r for r in ev.rows_for(report) if r['kind'] == 'refusal']
    assert [r['reason'] for r in refusals] == ['daily_loss_limit', 'daily_loss_limit']
    for r in refusals:
        assert r['account_admission']['gate'] == 'daily_loss_limit'
        assert r['account_admission']['daily_loss_pct'] >= r['account_limits']['max_daily_loss_pct']
        assert r['missing'] == []
    assert [r['bar_time']['decision_bar']['position'] for r in refusals] == [2, 3]


def test_a_malformed_row_or_a_scanner_report_is_refused(config):
    # Catches: rows that cannot be read back, a timeframe disagreeing with its bars, a report with no trades object.
    row = ev.rows_for(_report(config))[0]
    for broken in ({**row, 'kind': 'note'}, {k: v for k, v in row.items() if k != 'bar_time'},
                   {**row, 'trial': {**row['trial'], 'timeframe': 'H1'}}):
        with pytest.raises(ev.EvidenceError):
            ev.validate_row(broken)
    with pytest.raises(ev.EvidenceError, match='not an account-booked study'):
        ev.rows_for({'status': 'COMPLETED', 'trades': [], 'rejections': []})


def test_evidence_file_is_written_atomically_and_reads_back_identically(config, tmp_path):
    # Catches: a half-written file, an overwrite that keeps another run's rows, or rows that change on read.
    report = _report(config, daily_cap_from_first_loss=True)
    path = ev.write_evidence(tmp_path, report)
    assert path.name == 'evidence.jsonl' and not list(tmp_path.glob('*.tmp'))
    rows = ev.read_evidence(path)
    assert rows == json.loads(json.dumps(ev.rows_for(report), default=str))
    shorter = copy.deepcopy(report)
    shorter['trades'], shorter['rejections'] = shorter['trades'][:1], []
    ev.write_evidence(tmp_path, shorter)
    assert [r['kind'] for r in ev.read_evidence(path)] == ['trade', 'controls']     # one trade, plus the cell's controls row


def test_lookahead_refusals_count_as_account_gate_days(config):
    # Catches: the new refusal reason being left out of the summary, so the study under-reports what the cap stopped.
    journal = make_journal(config, 'XAUUSD', next_trade_loss_lookahead=True)
    loss = -_run(config, make_journal(config, 'XAUUSD'))['trades'][0]['pnl_inr_pre_tax']
    journal.account_limits['max_daily_loss_pct'] = (journal.account_limits['trade_risk_pct']
                                                    + loss / journal.account_limits['capital_inr'] * 50.0)
    report = _run(config, journal)
    report.update(execution_id='e' * 64, validation='EXPLORATORY_NOT_HOLDOUT',
                  selection={'instrument': 'XAUUSD', 'direction': 'LONG', 'strategy_id': 'S2', 'fm_id': 'FM-042',
                             'method': 'account_backtest'},
                  evaluation={'timeframe': 'M15', 'clock_id': 'mt5_icmarkets_xau', 'projection': None},
                  source={'sha256': 's' * 64}, config={'version': 'v2_test', 'sha256': 'c' * 64})
    (group,) = ev.risk_summary(ev.rows_for(report))['groups']
    assert group['refusals_by_reason'] == {'next_trade_loss_limit': 2}
    assert group['refused_by_account_gate'] == 2 and group['days_stopped_by_daily_cap'] == 1
    assert group['days_booked_over_cap'] == 0


def test_longest_losing_streak():
    # Catches: a streak counted across a win, or an off-by-one at the ends.
    assert ev.longest_losing_streak([]) == 0
    assert ev.longest_losing_streak([1, 1]) == 0
    assert ev.longest_losing_streak([-1, -1, 2, -1]) == 2
    assert ev.longest_losing_streak([2, -1, -3, -1, 0.5, -1, -1, -1, -1]) == 4
    assert ev.longest_losing_streak([-1, 0.0, -1]) == 1     # a flat trade is not a loss, so it breaks the streak


def test_risk_summary_reports_binding_constraints_streaks_and_daily_loss(config):
    # Catches: a summary that mixes timeframes, hides which constraint bound, or states a claim.
    report = _report(config, daily_cap_from_first_loss=True)
    summary = ev.risk_summary(ev.rows_for(report))
    assert summary['economic_claims_allowed'] is False and 'information only' in summary['authority']
    (group,) = summary['groups']
    assert (group['instrument'], group['direction'], group['strategy_id'], group['timeframe']) == ('XAUUSD', 'LONG', 'S2', 'M15')
    assert group['trades'] == 2 and group['refusals'] == 2          # bars 0 and 4 booked; bars 2 and 3 refused
    assert group['refusals_by_reason'] == {'daily_loss_limit': 2} and group['refused_by_account_gate'] == 2
    assert group['days_stopped_by_daily_cap'] == 1
    assert group['max_daily_loss_pct_booked'] == pytest.approx(group['daily_loss_cap_pct'])
    assert group['longest_losing_streak'] == 2
    assert group['days_booked_over_cap'] == 0                   # each day ends exactly AT the cap, not over it
    rows = ev.rows_for(_report(config))
    loose = ev.risk_summary(rows)['groups'][0]
    assert loose['days_booked_over_cap'] == 0                   # three stops over two UTC days stay under 4.5%
    tight = copy.deepcopy(rows)
    for r in tight:
        r['account_limits']['max_daily_loss_pct'] = 0.5         # a cap below one full stop (1.38%): every stopped day is over
    assert ev.risk_summary(tight)['groups'][0]['days_booked_over_cap'] == 2
    assert group['stop_distance_pct']['min'] > 0 and group['rows_with_missing_fields'] == 0
    other = [{**r, 'trial': {**r['trial'], 'timeframe': 'H1'},
              **({'bar_time': {**r['bar_time'], 'timeframe': 'H1'}} if 'bar_time' in r else {})}
             for r in ev.rows_for(report)]
    both = ev.risk_summary(ev.rows_for(report) + other)['groups']
    assert sorted(g['timeframe'] for g in both) == ['H1', 'M15'] and all(g['trades'] == 2 for g in both)

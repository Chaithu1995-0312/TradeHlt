"""STORY-87.5: Account C daily-loss and open-risk limits at admission on the research route.

Each test states the defect it catches. The bars straddle a UTC midnight so the daily limit's reset is visible:
a LONG trade opens on bar 0 and stops on bar 1; bars 2 and 3 are the same UTC day; bar 4 opens the next day.
"""
import copy
from datetime import datetime, timedelta

import pytest

from features.feature_schema import CANONICAL_FEATURES
from src.research.strategy_execution import account_gate, execute_frame, make_journal
from tests.test_research_execution import Signals, config  # noqa: F401  (config is a fixture)


def _rows():
    start = datetime(2026, 3, 2, 23, 0)
    data = []
    for i in range(7):
        row = {key: 0.0 for key in CANONICAL_FEATURES}
        row.update(timestamp=start + timedelta(minutes=15 * i), open=2000., close=2000., high=2001., low=1999.,
                   volume=1000., atr=5 / 2000, session=3.)
        data.append(row)
    for i in (1, 3, 5):             # the bar after each decision bar takes the 1990 stop
        data[i].update(low=1989.)
    return data


def _run(config, journal):
    data = _rows()
    return execute_frame(data, Signals(), journal, instrument='XAUUSD', direction='LONG', timeframe='M15',
                         start=data[0]['timestamp'], ttl=None, clock_id='mt5_icmarkets_xau')


def test_limits_are_read_from_the_active_account_not_copied(config):
    # Catches: Account C's 4.5% / 1.5% being hard-coded or replaced by the shared gate values.
    cfg = copy.deepcopy(config)
    cfg['capital_management']['active_account'] = 'C'
    account = cfg['capital_management']['accounts']['C']
    limits = make_journal(cfg, 'XAUUSD').account_limits
    assert limits['account_id'] == 'C'
    assert limits['max_daily_loss_pct'] == account['max_daily_loss_pct']
    assert limits['max_portfolio_risk_pct'] == account['max_portfolio_risk_pct']
    assert limits['trade_risk_pct'] == pytest.approx(
        100 * cfg['capital_management']['per_trade_investment_pct'] * account['max_sl_fraction_of_trade'])
    account['max_daily_loss_pct'] = 2.0
    assert make_journal(cfg, 'XAUUSD').account_limits['max_daily_loss_pct'] == 2.0
    # An account that declares no limit falls back to the risk gate's own value.
    b = make_journal(config, 'XAUUSD').account_limits
    assert b['max_daily_loss_pct'] == config['ultron_risk_gate']['max_daily_loss_pct']


def test_the_day_stops_once_losses_reach_the_limit_and_reopens_the_next_utc_day(config):
    # Catches: no daily limit, a '>' instead of UltronRiskGate's '>=', or a limit that never resets.
    probe = make_journal(config, 'XAUUSD')
    first_loss = -_run(config, probe)['trades'][0]['pnl_inr_pre_tax']
    assert first_loss > 0
    journal = make_journal(config, 'XAUUSD')
    journal.account_limits['max_daily_loss_pct'] = first_loss / journal.account_limits['capital_inr'] * 100.0
    report = _run(config, journal)
    assert [t['candle_open'] for t in report['trades']] == [0, 4]          # bars 2 and 3 refused, bar 4 is a new day
    refused = [r for r in report['rejections'] if r['reason'] == 'daily_loss_limit']
    assert [r['bar_time']['decision_bar']['position'] for r in refused] == [2, 3]
    assert report['counters']['daily_loss_limit'] == 2
    assert report['refusals_by_reason'] == {'daily_loss_limit': 2}
    assert report['account_limits']['day_basis'].startswith('UTC')


def test_a_loss_just_under_the_limit_does_not_stop_the_day(config):
    # Catches: the limit tripping early (losses compared with the wrong unit or sign).
    probe = make_journal(config, 'XAUUSD')
    first_loss = -_run(config, probe)['trades'][0]['pnl_inr_pre_tax']
    journal = make_journal(config, 'XAUUSD')
    journal.account_limits['max_daily_loss_pct'] = first_loss / journal.account_limits['capital_inr'] * 100.0 * 1.0001
    report = _run(config, journal)
    assert [t['candle_open'] for t in report['trades']] == [0, 2, 4]
    assert 'daily_loss_limit' not in report['refusals_by_reason']


def test_open_risk_above_the_portfolio_cap_refuses_every_trade(config):
    # Catches: the exposure check not running because the route holds one position at a time.
    journal = make_journal(config, 'XAUUSD')
    journal.account_limits['max_portfolio_risk_pct'] = journal.account_limits['trade_risk_pct'] * 0.99
    report = _run(config, journal)
    assert report['trades'] == []
    assert report['refusals_by_reason'] == {'over_exposure': 6}      # bar 6 has no next bar to walk
    assert report['counters']['no_future_bar'] == 1


def test_account_gate_compares_like_ultron_and_counts_only_earlier_same_day_losses(config):
    # Catches: a later trade's loss, a previous day's loss or a win reducing the measured daily loss.
    from types import SimpleNamespace
    journal = make_journal(config, 'XAUUSD')
    cap = journal.account_limits['capital_inr']
    journal.account_limits.update(max_daily_loss_pct=2.0, max_portfolio_risk_pct=3.0, trade_risk_pct=1.5)
    now = datetime(2026, 3, 3, 12, 0)
    journal.closed = [SimpleNamespace(closed_at=now - timedelta(hours=1), pnl_inr_pre_tax=-0.01 * cap),
                      SimpleNamespace(closed_at=now - timedelta(hours=2), pnl_inr_pre_tax=+0.05 * cap),   # a win
                      SimpleNamespace(closed_at=now - timedelta(days=1), pnl_inr_pre_tax=-0.05 * cap),    # yesterday
                      SimpleNamespace(closed_at=now + timedelta(hours=1), pnl_inr_pre_tax=-0.05 * cap)]   # later
    reason, measured = account_gate(journal, timestamp=now, open_positions=0)
    assert reason is None and measured['daily_loss_pct'] == pytest.approx(1.0)
    journal.closed.append(SimpleNamespace(closed_at=now - timedelta(minutes=5), pnl_inr_pre_tax=-0.01 * cap))
    assert account_gate(journal, timestamp=now, open_positions=0)[0] == 'daily_loss_limit'   # 2.0 >= 2.0
    journal.closed.pop()
    assert account_gate(journal, timestamp=now, open_positions=1)[0] is None                 # 1.5 + 1.5 = 3.0, not > 3.0
    assert account_gate(journal, timestamp=now, open_positions=2)[0] == 'over_exposure'


def test_the_lookahead_is_a_declared_switch_that_only_the_study_turns_on(config):
    # Catches: the look-ahead silently on for paper/equation callers, or silently off for the study.
    assert make_journal(config, 'XAUUSD').account_limits['next_trade_loss_lookahead'] is False
    assert make_journal(config, 'XAUUSD', next_trade_loss_lookahead=True).account_limits['next_trade_loss_lookahead'] is True
    # The worker turns it on for the study: see test_route_projection (the report's account_limits record it).


def test_lookahead_stops_a_day_before_the_next_full_stop_could_pass_the_cap(config):
    # Catches: a '>=' instead of '>' at the look-ahead, wins offsetting losses, or the look-ahead ignoring the cap.
    # Account C numbers: a full stop books 1.38% of capital, the per-trade budget is 1.5%, the cap 4.5%.
    from types import SimpleNamespace
    journal = make_journal(config, 'XAUUSD', next_trade_loss_lookahead=True)
    cap = journal.account_limits['capital_inr']
    journal.account_limits.update(max_daily_loss_pct=4.5, trade_risk_pct=1.5, max_portfolio_risk_pct=1.5)
    now = datetime(2026, 3, 3, 12, 0)

    def stops(n):
        return [SimpleNamespace(closed_at=now - timedelta(minutes=10 * (i + 1)), pnl_inr_pre_tax=-0.0138 * cap)
                for i in range(n)]
    journal.closed = stops(2)                         # 2.76% booked; 2.76 + 1.5 = 4.26 <= 4.5
    assert account_gate(journal, timestamp=now, open_positions=0)[0] is None
    journal.closed = stops(3)                         # 4.14% booked is under the cap, but 4.14 + 1.5 = 5.64 > 4.5
    reason, measured = account_gate(journal, timestamp=now, open_positions=0)
    assert reason == 'next_trade_loss_limit'
    assert measured['daily_loss_pct'] == pytest.approx(4.14) and measured['potential_loss_pct'] == pytest.approx(5.64)
    journal.account_limits['max_daily_loss_pct'] = 4.14 + 1.5          # exactly at the cap is allowed, as UltronRiskGate's '>'
    assert account_gate(journal, timestamp=now, open_positions=0)[0] is None
    journal.closed = stops(3) + [SimpleNamespace(closed_at=now - timedelta(minutes=1), pnl_inr_pre_tax=+0.05 * cap)]
    journal.account_limits['max_daily_loss_pct'] = 4.5
    assert account_gate(journal, timestamp=now, open_positions=0)[0] == 'next_trade_loss_limit'   # a win does not offset
    plain = make_journal(config, 'XAUUSD')
    plain.account_limits.update(max_daily_loss_pct=4.5, trade_risk_pct=1.5, max_portfolio_risk_pct=1.5)
    plain.closed = stops(3)
    assert account_gate(plain, timestamp=now, open_positions=0)[0] is None      # without the switch the 4th stop is admitted


def test_lookahead_in_a_run_refuses_the_rest_of_the_day_and_reopens_the_next(config):
    # Catches: the look-ahead computed but never applied by the frame loop, or not resetting at the UTC day.
    probe = make_journal(config, 'XAUUSD')
    first_loss = -_run(config, probe)['trades'][0]['pnl_inr_pre_tax']
    journal = make_journal(config, 'XAUUSD', next_trade_loss_lookahead=True)
    first_pct = first_loss / journal.account_limits['capital_inr'] * 100.0
    # Room for one full-stop budget, but not for a second after a real stop has been booked.
    journal.account_limits['max_daily_loss_pct'] = journal.account_limits['trade_risk_pct'] + first_pct * 0.5
    report = _run(config, journal)
    assert [t['candle_open'] for t in report['trades']] == [0, 4]
    assert report['refusals_by_reason'] == {'next_trade_loss_limit': 2}
    assert [r['bar_time']['decision_bar']['position'] for r in report['rejections']] == [2, 3]
    assert all(r['account_admission']['gate'] == 'next_trade_loss_limit' for r in report['rejections'])
    assert report['account_limits']['next_trade_loss_lookahead'] is True
    same = make_journal(config, 'XAUUSD')
    same.account_limits['max_daily_loss_pct'] = journal.account_limits['max_daily_loss_pct']
    assert [t['candle_open'] for t in _run(config, same)['trades']] == [0, 2, 4]        # the switch is what changed it

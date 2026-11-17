"""STORY-87.1: every research-route trade and refusal records the bars it was calculated on.

Each test states the defect it catches. The fixtures reuse the research-route test data:
five M15 bars from 2026-03-02 10:00 UTC; LONG trade 1 opens on bar 0 and exits on bar 2 (TP2),
trade 2 opens on bar 3 and stops on bar 4.
"""
from datetime import timedelta
from types import SimpleNamespace

import pytest

from src.research.strategy_execution import bar_times, execute_frame, make_journal
from tests.test_research_execution import Signals, config, rows  # noqa: F401  (config is a fixture)


class Recording(Signals):
    """Signals on every bar and remembers the candle each signal was computed from."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.seen = []

    def compute(self, features, candle):
        self.seen.append(candle['timestamp'])
        return super().compute(features, candle)


def _run(config, data=None, strategy=None, timeframe='M15', journal=None, **kw):
    data = rows() if data is None else data
    strategy = strategy or Recording()
    report = execute_frame(data, strategy, journal or make_journal(config, 'XAUUSD'), instrument='XAUUSD',
                           direction='LONG', timeframe=timeframe, start=data[0]['timestamp'], ttl=None,
                           clock_id='mt5_icmarkets_xau', **kw)
    return report, strategy, data


def test_decision_fill_and_exit_bars_are_the_bars_the_booking_used(config):
    # Catches: a record shifted by one bar (the F-110 class) or an exit bar that is not the closing bar.
    report, strategy, data = _run(config)
    first, second = report['trades']
    rec = first['bar_time']
    assert rec['timeframe'] == 'M15' and rec['clock_id'] == 'mt5_icmarkets_xau'
    assert rec['decision_bar'] == {'position': 0, 'bar_open_utc': '2026-03-02 10:00:00', 'bar_close_utc': '2026-03-02 10:15:00'}
    assert rec['fill_bar'] == {**rec['decision_bar'], 'fill_at': 'decision_bar_close'}
    assert rec['exit_bar'] == {'position': 2, 'bar_open_utc': '2026-03-02 10:30:00', 'bar_close_utc': '2026-03-02 10:45:00'}
    assert second['bar_time']['decision_bar']['position'] == 3 and second['bar_time']['exit_bar']['position'] == 4
    # The decision bar is the candle the strategy actually read when it emitted the signal.
    assert strategy.seen[0].isoformat(sep=' ') == rec['decision_bar']['bar_open_utc']
    assert strategy.seen[3].isoformat(sep=' ') == second['bar_time']['decision_bar']['bar_open_utc']


def test_bar_close_uses_the_timeframe_width_from_the_one_bar_size_table(config):
    # Catches: a hard-coded 15-minute width on a non-M15 run.
    data = rows()
    for i, row in enumerate(data):
        row['timestamp'] = data[0]['timestamp'] + timedelta(hours=i)
    report, _, _ = _run(config, data=data, timeframe='H1')
    rec = report['trades'][0]['bar_time']
    assert rec['decision_bar']['bar_close_utc'] == '2026-03-02 11:00:00'
    assert rec['exit_bar'] == {'position': 2, 'bar_open_utc': '2026-03-02 12:00:00', 'bar_close_utc': '2026-03-02 13:00:00'}
    assert report['bar_time']['last_evaluated_bar'] == {'bar_open_utc': '2026-03-02 14:00:00', 'bar_close_utc': '2026-03-02 15:00:00'}


def test_a_timeframe_without_a_declared_width_is_refused():
    # Catches: guessing a width (W1 and MN1 follow the market calendar, not a fixed width).
    with pytest.raises(ValueError, match="No bar width for timeframe 'W1'"):
        bar_times(rows()[0]['timestamp'], 'W1')


def test_report_records_the_first_and_last_evaluated_bars(config):
    # Catches: a report whose window cannot be traced to bars.
    report, _, _ = _run(config)
    assert report['bar_time'] == {
        'timeframe': 'M15', 'clock_id': 'mt5_icmarkets_xau',
        'first_evaluated_bar': {'bar_open_utc': '2026-03-02 10:00:00', 'bar_close_utc': '2026-03-02 10:15:00'},
        'last_evaluated_bar': {'bar_open_utc': '2026-03-02 11:00:00', 'bar_close_utc': '2026-03-02 11:15:00'}}


def test_a_refusal_records_the_bar_that_was_refused(config):
    # Catches: account refusals that cannot be placed in time (Account C evidence needs them).
    report, _, _ = _run(config, strategy=Recording(reject_first=True))
    refusal = report['rejections'][0]
    assert refusal['reason'] == 'net_target_below_min'
    assert refusal['bar_time']['decision_bar'] == {'position': 0, 'bar_open_utc': '2026-03-02 10:00:00',
                                                   'bar_close_utc': '2026-03-02 10:15:00'}


def test_a_booking_stamped_with_another_bar_fails_closed(config):
    # Catches: a journal that books a trade on a different bar than the strategy decided on.
    journal = make_journal(config, 'XAUUSD')
    original = journal.on_trade_opened

    def shifted(trade, candle, *args, **kwargs):
        moved = SimpleNamespace(**{k: getattr(candle, k) for k in ('open', 'high', 'low', 'close', 'volume', 'index')},
                                timestamp=candle.timestamp + timedelta(minutes=15))
        return original(trade, moved, *args, **kwargs)

    journal.on_trade_opened = shifted
    with pytest.raises(ValueError, match='Bar-time record disagrees'):
        _run(config, journal=journal)

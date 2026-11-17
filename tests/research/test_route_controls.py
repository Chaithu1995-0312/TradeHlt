"""STORY-87.11: matched controls (random-entry, every-bar same-side) on every route study.

Each test names the defect it catches. Closes are synthetic so the expected control values are known by hand.
"""
import copy

import pytest

from research import route_controls as rc
from research import route_evidence as ev
from research.timeframe_ladder.controls import random_seeds
from tests.test_account_limits import _run
from tests.test_research_execution import config  # noqa: F401  (config is a fixture)
from tests.research.test_route_evidence import _report
from src.research.strategy_execution import make_journal


def _trade(opened, closed, *, entry=100.0, stop=99.0, net_r=0.5, trade_id='T'):
    return {'trade_id': trade_id, 'candle_open': opened, 'candle_close': closed, 'entry_price_raw': entry,
            'effective_stop_price': stop, 'pnl_rr_net': net_r}


def _ramp(n, step=1.0):
    return [100.0 + step * i for i in range(n)]


def test_a_cell_with_no_trades_is_named_not_scored_as_zero():
    # Catches: an empty cell producing a 0.0 control that reads as "no edge" instead of "nothing to match".
    out = rc.compute([], _ramp(50), direction='LONG', first_position=0)
    assert out['status'] == 'NO_TRADES' and out['random_entry'] is None and out['every_bar_same_side'] is None
    assert 'mean' not in out['strategy'] and out['strategy']['trades'] == 0
    assert rc.compute([_trade(0, 3)], _ramp(50), direction='LONG', first_position=None)['status'] == 'UNAVAILABLE'


def test_on_a_steady_ramp_every_start_has_the_same_drift_so_the_controls_are_exact():
    # Catches: the wrong unit (R = move / stop distance), the wrong holding length, or the wrong side's sign.
    closes = _ramp(60)                                   # +1 per bar; stop distance 1.0 -> a 5-bar hold drifts +5R
    long_out = rc.compute([_trade(0, 5)], closes, direction='LONG', first_position=0)
    assert long_out['status'] == 'COMPLETED'
    assert long_out['strategy']['mean_passive_r_same_entries'] == pytest.approx(5.0)
    eb = long_out['every_bar_same_side']
    assert eb['holding_bars'] == 5 and eb['risk_fraction_of_price'] == pytest.approx(0.01)
    assert eb['n_entries'] == 60 - 5
    # risk is 1% of the entry close, and the ramp moves 5 points: R = 5 / (0.01 * close_s)
    expected = sum(5.0 / (0.01 * closes[s]) for s in range(55)) / 55
    assert eb['mean_r'] == pytest.approx(expected)
    re = long_out['random_entry']
    assert re['n_seeds'] == 100 and (re['seed_first'], re['seed_last']) == (20261005, 20261104)
    assert 4.0 < re['p05'] <= re['mean'] <= re['p95'] < 5.1            # every random start drifts about +5R
    short_out = rc.compute([_trade(0, 5)], closes, direction='SHORT', first_position=0)
    assert short_out['every_bar_same_side']['mean_r'] == pytest.approx(-expected)   # the same ramp is a loss for a short


def test_the_random_draw_never_reaches_before_the_evaluated_window():
    # Catches: control entries drawn from warm-up or training bars when the cell is a holdout window.
    closes = [1000.0] * 40 + _ramp(30)                    # flat history, then a ramp that starts at the window
    inside = rc.compute([_trade(40, 45)], closes, direction='LONG', first_position=40)
    outside = rc.compute([_trade(40, 45)], closes, direction='LONG', first_position=0)
    assert inside['random_entry']['p05'] > 4.0                          # only ramp bars were available
    assert outside['random_entry']['mean'] < inside['random_entry']['mean']   # flat bars dilute it when allowed
    assert inside['every_bar_same_side']['n_entries'] == 30 - 5


def test_the_strategy_is_ranked_among_the_random_means_and_ties_do_not_count_as_beating_them():
    # Catches: a percentile counting seeds at or below the strategy, or using the passive figure instead of net R.
    closes = _ramp(60)
    low = rc.compute([_trade(0, 5, net_r=-9.0)], closes, direction='LONG', first_position=0)
    high = rc.compute([_trade(0, 5, net_r=99.0)], closes, direction='LONG', first_position=0)
    assert low['random_entry']['strategy_percentile'] == 0.0
    assert high['random_entry']['strategy_percentile'] == 100.0
    assert low['strategy']['mean_net_r'] == -9.0 and high['strategy']['mean_net_r'] == 99.0
    assert high['strategy']['mean_net_minus_passive_r'] == pytest.approx(99.0 - 5.0)


def test_the_band_is_the_5th_and_95th_of_the_100_seed_means_not_the_extremes():
    # Catches: p05/p95 reporting the min/max seed (a band that only widens with more seeds), or off-by-one indexing.
    import random
    from research.timeframe_ladder.controls import random_entry_means
    walk = random.Random(11)
    closes = [100.0]
    for _ in range(120):
        closes.append(closes[-1] + walk.gauss(0.0, 1.0))
    trades = [_trade(0, 4), _trade(10, 13, net_r=-1.0)]
    means = sorted(random_entry_means(closes, [{'direction': 'long', 'holding': 4, 'risk': 1.0},
                                               {'direction': 'long', 'holding': 3, 'risk': 1.0}], random_seeds()))
    out = rc.compute(trades, closes, direction='LONG', first_position=0)['random_entry']
    assert (out['p05'], out['p95']) == (means[4], means[94])
    assert means[0] < out['p05'] and out['p95'] < means[-1]            # the band really is inside the extremes
    assert out['mean'] == pytest.approx(sum(means) / 100)


def test_the_seeds_are_the_program_12_seeds_and_the_result_repeats():
    # Catches: a different seed range (a one-draw control is noise, F-084) or a result that changes between runs.
    assert random_seeds()[0] == 20261005 and random_seeds()[-1] == 20261104 and len(random_seeds()) == 100
    closes = [100.0 + ((i * 37) % 11) for i in range(80)]
    first = rc.compute([_trade(0, 4), _trade(10, 13, net_r=-1.0)], closes, direction='LONG', first_position=0)
    assert first == rc.compute([_trade(0, 4), _trade(10, 13, net_r=-1.0)], closes, direction='LONG', first_position=0)
    assert first['random_entry']['mean'] != first['random_entry']['p05']


def test_a_window_too_short_for_the_holding_length_is_unavailable_with_the_reason():
    # Catches: the control silently shrinking the holding length, or raising and losing the whole report.
    out = rc.compute([_trade(0, 30)], _ramp(20), direction='LONG', first_position=0)
    assert out['status'] == 'UNAVAILABLE' and out['reason']
    bad = rc.compute([_trade(0, 3, stop=100.0)], _ramp(20), direction='LONG', first_position=0)   # zero risk distance
    assert bad['status'] == 'UNAVAILABLE' and 'no usable' in bad['reason']
    with pytest.raises(ValueError):
        rc.compute([_trade(0, 3)], _ramp(20), direction='SIDEWAYS', first_position=0)


def test_every_study_report_carries_controls_and_the_evidence_file_keeps_them(config, tmp_path):
    # Catches: controls computed but never reaching the report, the evidence rows or the risk summary.
    report = _report(config)
    controls = report['controls']
    assert controls['schema'] == rc.SCHEMA and controls['status'] in ('COMPLETED', 'UNAVAILABLE')
    assert controls['strategy']['trades'] == len(report['trades']) == 3
    rows = ev.rows_for(report)
    assert [r['kind'] for r in rows].count('controls') == 1 and rows[-1]['kind'] == 'controls'
    assert rows[-1]['controls'] == controls
    path = ev.write_evidence(tmp_path, report)
    assert ev.read_evidence(path)[-1]['controls']['status'] == controls['status']
    (group,) = ev.risk_summary(rows)['groups']
    assert group['controls'] == controls
    assert group['trades'] == 3 and group['rows_with_missing_fields'] == 0         # the extra row changes no count


def test_a_study_with_no_trades_still_has_a_summary_group_that_says_why(config):
    # Catches: a zero-trade cell vanishing from the risk summary because its only row is the controls row.
    journal = make_journal(config, 'XAUUSD')
    journal.account_limits['max_portfolio_risk_pct'] = journal.account_limits['trade_risk_pct'] * 0.99
    report = _run(config, journal)
    report.update(execution_id='e' * 64, validation='EXPLORATORY_NOT_HOLDOUT',
                  selection={'instrument': 'XAUUSD', 'direction': 'LONG', 'strategy_id': 'S2', 'fm_id': 'FM-042',
                             'method': 'account_backtest'},
                  evaluation={'timeframe': 'M15', 'clock_id': 'mt5_icmarkets_xau', 'projection': None},
                  source={'sha256': 's' * 64}, config={'version': 'v2_test', 'sha256': 'c' * 64})
    assert report['trades'] == [] and report['controls']['status'] == 'NO_TRADES'
    (group,) = ev.risk_summary(ev.rows_for(report))['groups']
    assert group['trades'] == 0 and group['controls']['status'] == 'NO_TRADES'


def test_a_malformed_controls_row_is_refused():
    # Catches: a controls row that cannot be read back being accepted.
    row = {'schema': ev.SCHEMA, 'kind': 'controls', 'execution_id': 'e', 'trial': {}, 'controls': {'status': 'COMPLETED'},
           'missing': []}
    ev.validate_row(row)
    for broken in ({k: v for k, v in row.items() if k != 'controls'}, {**row, 'controls': {}}, {**row, 'controls': 'x'}):
        with pytest.raises(ev.EvidenceError):
            ev.validate_row(broken)


def test_scanner_style_reports_without_controls_get_no_controls_row(config):
    # Catches: a fabricated controls row for a report that never computed one.
    report = copy.deepcopy(_report(config))
    del report['controls']
    assert all(r['kind'] != 'controls' for r in ev.rows_for(report))
    (group,) = ev.risk_summary(ev.rows_for(report))['groups']
    assert group['controls'] is None

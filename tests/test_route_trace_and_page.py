"""STORY-87.6 / 87.9: the route-evidence -> TradeTraceRecord adapter and the results page.

Each test names the defect it catches. Reports come from the real journal (see test_route_evidence).
"""
import copy
import json

import jsonschema
import pytest

from research import route_evidence as ev
from research import route_results_page as page
from research.trade_trace import record as rec
from research.trade_trace import route_adapter as adapter
from tests.research.test_route_evidence import _report
from tests.test_research_execution import config  # noqa: F401  (config is a fixture)

CONTROLS = {'schema': 'route_controls_v1', 'status': 'COMPLETED', 'reason': None,
            'strategy': {'trades': 3, 'mean_net_r': -0.5, 'mean_passive_r_same_entries': -0.3,
                         'mean_net_minus_passive_r': -0.2},
            'random_entry': {'n_seeds': 100, 'strategy_percentile': 25.0},
            'every_bar_same_side': {'mean_r': -0.04}}


def _folder(tmp_path, report, name='run'):
    folder = tmp_path / name
    folder.mkdir()
    ev.write_evidence(folder, report)
    return folder


# --- adapter ---------------------------------------------------------------------------------------------

def test_every_booked_trade_becomes_one_schema_valid_record_and_refusals_do_not(config, tmp_path):
    # Catches: a refusal exported as a trade, a trade dropped, or a record outside trace_schema().
    report = _report(config, daily_cap_from_first_loss=True)
    assert report['rejections']
    records = adapter.read_route_execution(_folder(tmp_path, report))
    assert [r.trade_id for r in records] == [str(t['trade_id']) for t in report['trades']]
    for r in records:
        jsonschema.validate(r.to_dict(), rec.trace_schema())
        assert r.run_id == report['execution_id'] and r.instrument == 'XAUUSD' and r.direction == 'LONG'
        assert r.account_id == report['account_limits']['account_id']
        assert r.economic_claims_allowed is False and r.identity_status == 'UNVERIFIED'


def test_prices_money_and_exit_map_only_where_the_meaning_is_the_same(config, tmp_path):
    # Catches: a net/after-tax mix-up (the two differ once tax is nonzero) or a price taken from the wrong column.
    report = _report(config)
    trade = report['trades'][0]
    trade['tax_inr'] = 125.0
    trade['pnl_inr_net'] = trade['pnl_inr_pre_tax'] - 125.0
    r = adapter.read_route_execution(_folder(tmp_path, report))[0]
    assert r.entry_raw == trade['entry_price_raw'] and r.sl_price == trade['sl_price'] and r.tp2_price == trade['tp2_price']
    assert r.pnl_net_inr == trade['pnl_inr_pre_tax'] and r.pnl_after_tax_inr == trade['pnl_inr_net']
    assert r.pnl_after_tax_inr != r.pnl_net_inr and r.tax_inr == 125.0
    assert r.exit_reason == trade['exit_reason']
    assert r.capital_base_inr == report['account_limits']['capital_inr']


def test_what_the_route_does_not_record_is_null_and_named_never_zero_or_renamed(config, tmp_path):
    # Catches: position_size passed off as lots, pnl_rr_net re-based into r_multiple, or a zero standing in for absence.
    report = _report(config)
    assert report['trades'][0]['position_size'] and report['trades'][0]['pnl_rr_net'] is not None
    r = adapter.read_route_execution(_folder(tmp_path, report))[0]
    for name in adapter._UNRECORDED:
        assert getattr(r, name) is None, name
        assert name in r.missing
    statuses = {e.field: e.status for e in r.evidence}
    assert statuses['lots'] == statuses['r_multiple'] == 'UNAVAILABLE' and statuses['entry_raw'] == 'REPORTED'
    # the route's own numbers are not lost: they stay verbatim in the source row
    assert json.loads(r.source_row_json)['pnl_rr_net'] == report['trades'][0]['pnl_rr_net']
    assert json.loads(r.source_row_json)['position_size'] == report['trades'][0]['position_size']


def test_the_bar_time_record_reaches_the_trace_unshifted(config, tmp_path):
    # Catches: decision / fill / exit bars (or timeframe / clock) dropped or shifted on the way into the trace.
    report = _report(config)
    for r, trade in zip(adapter.read_route_execution(_folder(tmp_path, report)), report['trades']):
        basis = json.loads(r.measurement_basis_json)
        assert basis['bar_time'] == json.loads(json.dumps(trade['bar_time'], default=str))
        assert basis['bar_time']['timeframe'] == 'M15' and basis['bar_time']['clock_id'] == 'mt5_icmarkets_xau'
        assert basis['holding_bars'] == trade['bar_time']['exit_bar']['position'] - trade['bar_time']['decision_bar']['position']
        assert r.entry_semantics == trade['bar_time']['fill_bar']['fill_at']


def test_the_account_gate_verdict_is_carried_and_a_missing_one_is_unavailable(config, tmp_path):
    # Catches: a trace that hides which gate admitted the trade, or invents a verdict where none was recorded.
    report = _report(config)
    first = adapter.read_route_execution(_folder(tmp_path, report, 'a'))[0]
    checks = json.loads(first.checks_json)
    assert checks['daily_stop']['status'] == 'REPORTED' and checks['daily_stop']['admission']['gate'] == 'PASSED'
    assert checks['net_target']['status'] == checks['min_rr']['status'] == 'UNAVAILABLE'
    report2 = copy.deepcopy(report)
    report2['execution_id'] = 'd' * 64
    report2['trades'][0]['account_admission'] = None
    second = adapter.read_route_execution(_folder(tmp_path, report2, 'b'))[0]
    assert json.loads(second.checks_json)['daily_stop']['status'] == 'UNAVAILABLE'


def test_a_folder_without_evidence_or_with_mixed_executions_is_refused(config, tmp_path):
    # Catches: an empty folder read as "no trades", or two executions merged into one trace.
    (tmp_path / 'empty').mkdir()
    with pytest.raises(ValueError, match='no evidence.jsonl'):
        adapter.read_route_execution(tmp_path / 'empty')
    report = _report(config)
    folder = _folder(tmp_path, report)
    other = copy.deepcopy(report)
    other['execution_id'] = 'f' * 64
    other_folder = _folder(tmp_path, other, 'other')
    with (folder / 'evidence.jsonl').open('a', encoding='utf-8') as fh:
        fh.write((other_folder / 'evidence.jsonl').read_text(encoding='utf-8').splitlines()[0] + '\n')
    with pytest.raises(ValueError, match='2 executions'):
        adapter.read_route_execution(folder)


def test_a_duplicate_trade_id_is_refused(config, tmp_path):
    # Catches: two trades sharing an id collapsing to one when joined later.
    report = _report(config)
    report['trades'][1]['trade_id'] = report['trades'][0]['trade_id']
    with pytest.raises(ValueError, match='duplicate trade_id'):
        adapter.read_route_execution(_folder(tmp_path, report))


def test_export_never_overwrites_and_never_changes_the_source(config, tmp_path):
    # Catches: a second export clobbering an earlier trace, or the export touching the evidence it read.
    folder = _folder(tmp_path, _report(config))
    before = (folder / 'evidence.jsonl').read_bytes()
    out = tmp_path / 'trace.jsonl'
    records = adapter.write_route_trace(folder, out)
    assert len(out.read_text(encoding='utf-8').splitlines()) == len(records) == 3
    assert (folder / 'evidence.jsonl').read_bytes() == before
    with pytest.raises(FileExistsError):
        adapter.write_route_trace(folder, out)


# --- results page ----------------------------------------------------------------------------------------

def test_the_page_shows_one_row_per_execution_and_never_merges_a_holdout_into_exploration(config, tmp_path):
    # Catches: an exploration run and a holdout shot of the same cell averaged into one row.
    explore = _report(config)
    holdout = copy.deepcopy(explore)
    holdout.update(execution_id='b' * 64, validation='HOLDOUT')
    explore['controls'] = CONTROLS
    executions = {r['execution_id']: ev.rows_for(r) for r in (explore, holdout)}
    html_text = page.render(executions, generated_at='t')
    assert html_text.count('<tr><td class="mono">S2 LONG</td>') == 2
    assert 'EXPLORATORY_NOT_HOLDOUT' in html_text and 'HOLDOUT' in html_text


def test_the_page_figures_equal_the_evidence_rows(config):
    # Catches: a trade count or mean net R on the page that disagrees with the rows it was built from.
    report = _report(config)
    report['controls'] = CONTROLS
    rows = ev.rows_for(report)
    cell = page.cell_summary(rows)
    net = [t['pnl_rr_net'] for t in report['trades']]
    assert cell['trades'] == len(report['trades']) == 3
    assert cell['mean_net_r'] == pytest.approx(sum(net) / len(net))
    assert cell['first_decision_bar_utc'] == min(t['bar_time']['decision_bar']['bar_open_utc'] for t in report['trades'])
    text = page.render({report['execution_id']: rows}, generated_at='t')
    assert f'{sum(net) / len(net):+.3f}' in text and '+25' not in text and '>25<' in text   # percentile shown unsigned


def test_an_absent_figure_is_a_dash_never_a_zero_and_an_incomplete_report_is_flagged(config):
    # Catches: missing controls rendered as 0, or an INCOMPLETE_* report passing as a clean result.
    report = _report(config)
    report['controls'] = None
    report['status'] = 'INCOMPLETE_CARRY_COSTS'
    text = page.render({report['execution_id']: ev.rows_for(report)}, generated_at='t')
    assert '<td class="num">-</td><td class="num">-</td><td class="num">-</td>' in text
    assert 'INCOMPLETE_CARRY_COSTS' in text and 'class="bad"' in text


def test_text_from_a_row_is_escaped_on_the_page(config):
    # Catches: a strategy or reason string breaking out of the markup.
    report = _report(config)
    report['selection']['strategy_id'] = '<script>x</script>'
    text = page.render({report['execution_id']: ev.rows_for(report)}, generated_at='t')
    assert '<script>x</script>' not in text and '&lt;script&gt;' in text


def test_write_page_refuses_to_overwrite_a_file_that_is_not_a_results_page(config, tmp_path):
    # Catches: the generator replacing someone else's artifact at the output path.
    root = tmp_path / 'root'
    root.mkdir()
    folder = root / 'e1'
    folder.mkdir()
    ev.write_evidence(folder, _report(config))
    target = tmp_path / 'other.html'
    target.write_text('<html>not mine</html>', encoding='utf-8')
    with pytest.raises(ValueError, match='not a results page'):
        page.write_page(target, root)
    fresh = tmp_path / 'results.html'
    page.write_page(fresh, root)
    page.write_page(fresh, root)   # a second run replaces its own page
    assert '<title>EPIC-87 results by cell</title>' in fresh.read_text(encoding='utf-8')


def test_a_cell_with_no_trades_shows_a_dash_for_mean_net_r_not_zero(config):
    # Catches: an empty cell's mean net R printed as a number (a zero reads as "break-even", not "unmeasured").
    report = _report(config)
    report['trades'] = []
    rows = ev.rows_for(report)
    assert page.cell_summary(rows)['mean_net_r'] is None
    text = page.render({report['execution_id']: rows}, generated_at='t')
    assert '<td class="num">0</td><td class="num">-</td>' in text


def test_collect_returns_every_execution_folder_under_its_own_id(config, tmp_path):
    # Catches: executions overwriting each other when several folders are read.
    first = _report(config)
    second = copy.deepcopy(first)
    second['execution_id'] = 'a' * 64
    for report in (first, second):
        folder = tmp_path / report['execution_id'][:4]
        folder.mkdir()
        ev.write_evidence(folder, report)
    assert set(page.collect(tmp_path)) == {'e' * 64, 'a' * 64}

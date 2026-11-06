"""STORY-87.2: in-memory higher-timeframe projections of one M15 corpus. Each test names the defect it catches.

The synthetic parent is continuous canonical-UTC M15 in January 2026 (no DST change). The fx_metals market day
starts 17:00 New York = 22:00 UTC in winter, and the MT5 broker clock reads 00:00 then.
"""
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from research import timeframe_build as tb

ROOT = Path(__file__).resolve().parents[1]


def _calendar():
    from features.market_calendar import calendar_for_instrument
    return calendar_for_instrument('XAUUSD')


def _frame(start='2026-01-05 03:00:00', days=16):
    t0 = datetime.fromisoformat(start)
    n = days * 96
    return pd.DataFrame({'timestamp': [t0 + timedelta(minutes=15 * i) for i in range(n)],
                         'open': [2000 + i * 0.01 for i in range(n)], 'high': [2001 + i * 0.01 for i in range(n)],
                         'low': [1999 + i * 0.01 for i in range(n)], 'close': [2000.5 + i * 0.01 for i in range(n)],
                         'volume': [100.0 + i % 7 for i in range(n)]})


def test_projection_is_the_canonical_producer_direct_from_m15_minus_the_leading_bucket():
    # Catches: a local re-aggregation, a cascade (H1 -> H4), or the partial first bucket kept.
    from config_layer.crt_engine_v2 import Candle
    from features.parent_candle import ParentCandleBuilder
    from research.resample import resample
    frame = _frame()
    candles = [Candle(timestamp=r.timestamp.to_pydatetime(), open=r.open, high=r.high, low=r.low, close=r.close,
                      volume=r.volume, index=i) for i, r in enumerate(frame.itertuples(index=False))]
    for rule in tb.RULES:
        got = tb.project_frame(frame, rule, _calendar())
        builder, expected = ParentCandleBuilder(rule, calendar=_calendar()), []
        for c in candles:
            if builder.push(c):
                expected.append(builder.parent_candle)
        expected = expected[1:]
        assert [(e.timestamp, e.open, e.high, e.low, e.close, e.volume) for e in expected] == \
               [(r.timestamp.to_pydatetime(), r.open, r.high, r.low, r.close, r.volume) for r in got.itertuples(index=False)], rule
        # Same OHLC contract as the batch form (CORPUS_AUTHORITY §3 "not a second authority").
        batch = resample(candles, rule, _calendar())[1:]
        assert [(b.timestamp, b.open, b.high, b.low, b.close) for b in batch] == \
               [(e.timestamp, e.open, e.high, e.low, e.close) for e in expected], rule
    h1 = tb.project_frame(frame, 'H1', _calendar())
    assert len(tb.project_frame(frame, 'H4', _calendar())) != len(tb.project_frame(h1, 'H4', _calendar()))  # no cascade equality


def test_projection_follows_the_market_calendar_in_canonical_utc():
    # Catches: bucketing on the raw UTC hour (a 2h/3h grid shift) or returning broker-clock timestamps.
    frame = _frame()
    assert {t.hour for t in tb.project_frame(frame, 'H4', _calendar()).timestamp} == {22, 2, 6, 10, 14, 18}
    assert {t.hour for t in tb.project_frame(frame, 'D1', _calendar()).timestamp} == {22}
    w1 = tb.project_frame(frame, 'W1', _calendar()).timestamp
    assert {(t.weekday(), t.hour) for t in w1} == {(6, 22)}       # Sunday 22:00 UTC = the market week's open


def test_a_week_that_starts_mid_week_is_not_a_w1_bar():
    # Catches: the parent's first, partial week (or the unfinished last week) emitted as a W1 bar.
    weeks = [t.date().isoformat() for t in tb.project_frame(_frame('2026-01-07 10:00:00', 16), 'W1', _calendar()).timestamp]
    assert weeks == ['2026-01-11']                                # the market week opening Sun 11 Jan 22:00 UTC
    with pytest.raises(tb.TimeframeBuildError, match='no complete W1 bar'):
        tb.project_frame(_frame('2026-01-07 10:00:00', 3), 'W1', _calendar())


def test_unknown_rules_are_refused():
    # Catches: a projection to a rule outside the declared set (M30, MN1 from W1, ...).
    for bad in ('M30', 'MN1', 'h4'):
        with pytest.raises(tb.TimeframeBuildError, match='rule must be one of'):
            tb.project_frame(_frame(), bad, _calendar())
        with pytest.raises(tb.TimeframeBuildError):
            tb.projection_identity(SimpleNamespace(), bad)


def test_projection_identity_names_parent_rule_and_producer():
    # Catches: a projected series that cannot be traced to its parent bytes and producer.
    corpus = SimpleNamespace(timeframe='M15', identity='sha256:' + 'a' * 64, sha256='a' * 64, calendar=_calendar())
    ident = tb.projection_identity(corpus, 'H4')
    assert ident == {'role': 'projection', 'rule': 'H4', 'parent_timeframe': 'M15', 'corpus_identity': 'sha256:' + 'a' * 64,
                     'parent_sha256': 'a' * 64, 'producer': 'features.parent_candle.ParentCandleBuilder',
                     'derivation': 'direct', 'calendar': 'fx_metals', 'partial_buckets': 'leading and trailing dropped',
                     'timestamps': 'canonical UTC'}


def test_native_parity_passes_on_identical_bars_and_names_a_differing_bar(tmp_path):
    # Catches: a parity check that cannot fail, a clock not converted back to broker time, or a widened tolerance.
    from data_ingestion.clock_contract import from_utc_scalar
    from data_ingestion.clock_registry import load_clocks
    clock = load_clocks()['mt5_icmarkets_xau']
    h4 = tb.project_frame(_frame(), 'H4', _calendar())
    rows = ['timestamp,open,high,low,close,volume'] + [
        f"{from_utc_scalar(r.timestamp.to_pydatetime(), clock):%Y-%m-%d %H:%M:%S},{r.open!r},{r.high!r},{r.low!r},{r.close!r},{r.volume!r}"
        for r in h4.itertuples(index=False)] + ['2026-02-01 00:00:00,1,1,1,1,1']      # native in-progress bar
    native = tmp_path / 'XAUUSD_H4.csv'
    native.write_text('\n'.join(rows) + '\n')
    assert tb.native_parity(h4, 'H4', native, clock)['status'] == 'PASS'
    cells = rows[5].split(',')
    cells[2] = repr(float(cells[2]) + 0.01)
    rows[5] = ','.join(cells)
    native.write_text('\n'.join(rows) + '\n')
    report = tb.native_parity(h4, 'H4', native, clock)
    assert report['status'] != 'PASS' and report['n_mismatch'] == 1
    with pytest.raises(tb.TimeframeBuildError, match='native parity'):
        tb.native_parity(tb.project_frame(_frame(), 'D1', _calendar()), 'D1', native, clock)


_PARENT = ROOT / 'data/mt5/XAUUSD_M15_2024-05-22_to_2026-10-06/XAUUSD_M15.csv'


@pytest.mark.skipif(not _PARENT.is_file(), reason='joined XAUUSD corpus is local data (gitignored)')
def test_real_projection_matches_mt5_native_h1_and_h4_exactly():
    from data_ingestion.corpus_store import load
    corpus = load(_PARENT, 'XAUUSD', 'M15', sequence_check=False)
    frame = corpus.frame(parse_dates=['timestamp'])
    counts = {rule: len(tb.project_frame(frame, rule, corpus.calendar)) for rule in tb.RULES}
    assert counts == {'H1': 14063, 'H4': 3678, 'D1': 612, 'W1': 123}
    for rule, native, n in (('H4', 'data/mt5/XAUUSD_H4.csv', 3093), ('H1', 'data/mt5/XAUUSD_H1.csv', 11826)):
        report = tb.native_parity(tb.project_frame(frame, rule, corpus.calendar), rule, ROOT / native, corpus.clock)
        assert (report['status'], report['n_agree'], report['n_mismatch']) == ('PASS', n, 0), rule


def test_window_membership_keeps_the_opening_bar_and_drops_a_bar_that_straddles_the_start():
    # Catches: label-based membership dropping the whole first trading day of a window (D1), or a bar mixing
    # pre-window data into the window.
    frame = tb.project_frame(_frame('2026-01-05 03:00:00', 6), 'D1', _calendar())       # D1 labels 22:00 UTC
    labels = [t.strftime('%d %H:%M') for t in frame.timestamp]
    assert labels[:2] == ['05 22:00', '06 22:00']
    # window opens at the first M15 bar after the market day opened: the 06 22:00 bar's children all start at 22:15
    start = datetime(2026, 1, 6, 22, 15)
    inside = frame.loc[tb.window_membership(frame, start, datetime(2026, 1, 9, 12, 0)), 'timestamp']
    assert [t.strftime('%d %H:%M') for t in inside] == ['07 22:00', '08 22:00']        # the 06 22:00 bar straddles: excluded
    start_on_open = datetime(2026, 1, 6, 22, 0)
    inside = frame.loc[tb.window_membership(frame, start_on_open, datetime(2026, 1, 9, 12, 0)), 'timestamp']
    assert [t.strftime('%d %H:%M') for t in inside] == ['06 22:00', '07 22:00', '08 22:00']
    # A bar whose first child is inside the window but whose label precedes `start` (the opening-stub case).
    stub = frame.copy()
    stub['first_bar'] = stub['timestamp'] + timedelta(hours=1)
    kept = stub.loc[tb.window_membership(stub, stub.timestamp.iloc[1] + timedelta(minutes=30), datetime(2026, 2, 1)), 'timestamp']
    assert stub.timestamp.iloc[1] in set(kept) and stub.timestamp.iloc[0] not in set(kept)
    # Fallback for a series without first_bar: label membership.
    plain = frame.drop(columns=['first_bar'])
    assert tb.window_membership(plain, frame.timestamp.iloc[1], datetime(2026, 2, 1)).sum() == len(frame) - 1

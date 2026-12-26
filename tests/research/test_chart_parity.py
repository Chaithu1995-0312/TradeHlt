"""research.chart_parity — bar-by-bar chart vs code check (2026-12-26)."""
from __future__ import annotations

from datetime import datetime, timedelta

from config_layer.crt_engine_v2 import Candle
from research import chart_parity as cp

_D = datetime(2026, 7, 7)   # a Tuesday


def _m15(day: datetime, hh: int, mm: int, o, h, l, c) -> Candle:
    return Candle(timestamp=day.replace(hour=hh, minute=mm), open=o, high=h, low=l, close=c)


def _day(day: datetime, base: float = 100.0) -> list[Candle]:
    """A full trading day of M15 bars, wall 01:00..23:45."""
    out, t = [], day.replace(hour=1)
    while t.date() == day.date():
        out.append(Candle(timestamp=t, open=base, high=base + 1, low=base - 1, close=base))
        t += timedelta(minutes=15)
    return out


def test_build_parents_matches_the_canonical_grid_and_drops_partial_periods():
    bars = _day(_D) + _day(_D + timedelta(days=1))[:8]          # day 2 ends at 02:45
    h4 = cp.build_parents(bars, "H4")
    assert [c.timestamp.hour for c in h4[:6]] == [0, 4, 8, 12, 16, 20]
    assert h4[0].open == 100.0 and h4[0].high == 101.0 and h4[0].low == 99.0
    assert all(c.timestamp.date() == _D.date() for c in h4)        # day 2's 00:00 H4 is partial
    assert len(cp.build_parents(bars, "D1")) == 1


def test_candle_rows_ok_mismatch_and_missing():
    a = [_m15(_D, 2, 0, 10, 11, 9, 10), _m15(_D, 2, 15, 10, 11, 9, 10), _m15(_D, 2, 45, 10, 11, 9, 10)]
    b = [_m15(_D, 2, 0, 10, 11, 9, 10), _m15(_D, 2, 15, 10, 12, 9, 10), _m15(_D, 2, 30, 10, 11, 9, 10),
         _m15(_D, 2, 45, 10, 11, 9, 10), _m15(_D, 3, 0, 10, 11, 9, 10)]
    rows = cp.compare_candles(a, b, check="t")
    assert [r["status"] for r in rows] == ["OK", "MISMATCH", "MISSING_IN_CHART", "OK", "INTENDED"]
    assert rows[1]["diff_fields"] == "high"
    assert rows[4]["intended_id"] == "PARTIAL_PERIOD"     # past the end of the chart's window


def test_feed_rules_mark_session_open_and_small_quote_differences():
    chart = [_m15(_D, 1, 0, 100, 101, 95, 100), _m15(_D, 3, 0, 100.2, 101, 99, 100)]
    code = [_m15(_D, 1, 0, 108, 109, 95, 100), _m15(_D, 3, 0, 100, 101, 99, 100)]
    rows = cp.compare_candles(chart, code, check="t", feeds_differ=True)
    assert [r["intended_id"] for r in rows] == ["FEED_SESSION_OPEN", "FEED_PRICE"]
    # a large difference away from the session open stays a MISMATCH
    big = cp.compare_candles([_m15(_D, 3, 0, 100, 110, 99, 100)], [_m15(_D, 3, 0, 100, 101, 99, 100)],
                             check="t", feeds_differ=True)
    assert big[0]["status"] == "MISMATCH"


def test_parent_difference_is_intended_only_if_every_differing_child_is():
    chart = _day(_D)
    code = [Candle(timestamp=c.timestamp, open=c.open, high=c.high, low=c.low, close=c.close) for c in chart]
    code[0].open = 108.0                                          # 01:00 session-open difference
    kids = cp.compare_candles(chart, code, check="m15", feeds_differ=True)
    rows = cp.compare_candles(cp.build_parents(chart, "D1"), cp.build_parents(code, "D1"), check="d1",
                              feeds_differ=True, child_rows=kids, rule="D1")
    assert rows[0]["status"] == "INTENDED" and rows[0]["intended_id"] == "FEED_SESSION_OPEN"
    code[20].high = 130.0                                         # an unexplained child difference
    kids = cp.compare_candles(chart, code, check="m15", feeds_differ=True)
    rows = cp.compare_candles(cp.build_parents(chart, "D1"), cp.build_parents(code, "D1"), check="d1",
                              feeds_differ=True, child_rows=kids, rule="D1")
    assert rows[0]["status"] == "MISMATCH"


def _h4(i, o, h, l, c):
    return Candle(timestamp=_D + timedelta(hours=4 * i), open=o, high=h, low=l, close=c, index=i)


def test_crt_labels_and_label_comparison():
    parents = [_h4(0, 100, 110, 90, 100), _h4(1, 95, 100, 89, 92), _h4(2, 92, 99, 91, 98)]
    labels = cp.crt_labels(parents)
    assert [v["crt"] for v in labels.values()] == ["C1", "C2", "C3"]
    assert labels[parents[2].timestamp]["bias_next"] == "LONG"
    assert cp.crt_labels(parents, bias_start="c2_close")[parents[1].timestamp]["bias_next"] == "LONG"
    other = cp.crt_labels([parents[0], _h4(1, 95, 100, 90.5, 92), parents[2]])   # low not below 90
    rows = cp.compare_labels(labels, other, check="h4")
    assert [r["status"] for r in rows] == ["AGREE", "DIFFER", "DIFFER"]
    assert rows[2]["cause"].startswith("follows the earlier difference")


def test_chart_labels_without_bias_column_compare_on_role_and_side():
    code = cp.crt_labels([_h4(0, 100, 110, 90, 100), _h4(1, 95, 100, 89, 92)])
    chart = {k: {"crt": v["crt"], "side": v["side"]} for k, v in code.items()}
    assert all(r["status"] == "AGREE" for r in cp.compare_labels(chart, code, check="h4"))


def test_every_intended_id_has_a_reason():
    assert set(cp.INTENDED) >= {"FEED_SESSION_OPEN", "FEED_PRICE", "PARTIAL_PERIOD", "FEED_FLIPS_LABEL",
                                "ATR_SMOOTHING"}
    assert all(len(reason) > 40 for reason in cp.INTENDED.values())


def test_repository_captures_run_end_to_end(tmp_path):
    summary = cp.run(tmp_path)
    assert summary["candles"]["h4_mt5chart_vs_code"].get("OK") == summary["candles"]["h4_mt5chart_vs_code"]["bars"]
    assert summary["labels"]["h4_mt5chart_vs_code"].get("AGREE") == summary["labels"]["h4_mt5chart_vs_code"]["candles"]
    for name, counts in summary["candles"].items():
        assert "MISMATCH" not in counts, name
    for name, counts in summary["labels"].items():
        assert "DIFFER" not in counts, name

"""Unit floor for the unused-FM scan (PREREG.md). Run: venv\\Scripts\\python.exe -m pytest userinvestigation/fm_scan -q"""
import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
sys.path.insert(0, str(HERE))
import fm_scan as fs  # noqa: E402


def test_entries_fire_only_when_the_condition_turns_true():
    m = pd.Series([False, True, True, False, True, None, True])
    assert fs.entries(m) == [1, 4, 6]


def test_price_thresholds_come_from_the_given_frame_only():
    df = pd.DataFrame({"atr_14_raw": [1.0] * 9, **{c: [float(i) for i in range(9)] for _, c, k in fs.CANDIDATES if k == "price"},
                       **{c: [0.0] * 9 for _, c, k in fs.CANDIDATES if k != "price"}})
    conds = [c for c in fs.conditions(df) if c.column == "candle_range"]
    top = next(c for c in conds if c.label == "top third")
    bottom = next(c for c in conds if c.label == "bottom third")
    assert top.lo == 6.0 and bottom.hi == 3.0
    assert list(top.mask(df)) == [x >= 6 for x in range(9)]


def test_change_of_character_zero_is_not_a_condition():
    df = pd.DataFrame({"atr_14_raw": [1.0] * 3, "change_of_character": [0.0, 1.0, -1.0],
                       **{c: [1.0] * 3 for _, c, _ in fs.CANDIDATES if c != "change_of_character"}})
    vals = sorted(c.value for c in fs.conditions(df) if c.column == "change_of_character")
    assert vals == [-1.0, 1.0]


def test_full_stop_with_cost_stays_within_the_budget():
    for entry, risk in [(7000.0, 150.0), (30000.0, 600.0), (65000.0, 900.0)]:
        lots, c = fs.money(entry, risk, 30000.0, 30000.0, 84.0, 0.312)
        if lots:
            assert (risk + c) * lots * 84.0 <= 30000.0 + 1e-6
            assert fs.net_r(-1.0, entry, risk, lots, c, 30000.0, 84.0) >= -1.0 - 1e-9


def test_tight_stop_is_skipped_by_the_min_net_rule():
    lots, _ = fs.money(60000.0, 30.0, 30000.0, 30000.0, 84.0, 0.312)   # 0.05% stop: cost swamps TP2
    assert lots is None


def _labels(admitted, dur):
    n = len(admitted)
    return dict(ts=[f"2021-01-{i + 1:02d} 00:00" for i in range(n)], m15_pos=[i * 10 for i in range(n)],
                admitted=admitted, rn_long=[1.0] * n, dur_long=dur, exit_long=["TP_HIT"] * n)


def test_skipped_alert_does_not_block_and_one_trade_at_a_time():
    L = _labels([False, True, True, True], [0, 15, 5, 5])
    trades = fs.run_rule([0, 1, 2, 3], L, "long", 0.312, 30000.0)
    # 0 skipped (not admitted) and does not block 1; 1 is busy until pos 10+15=25 -> 2 (pos 20) blocked; 3 (pos 30) taken
    assert [t["row"] for t in trades] == [1, 3]
    assert trades[0]["inr"] == pytest.approx(30000.0 * (1 - 0.312))


def test_random_control_is_deterministic_per_rule():
    trades = [dict(month="2021-01"), dict(month="2021-01"), dict(month="2021-02")]
    pool = {"2021-01": [0.1, -1.0, 1.5, -1.0, 0.3], "2021-02": [1.6, -1.0]}
    a = fs.random_control(trades, pool, "H4|long|x", draws=50)
    b = fs.random_control(trades, pool, "H4|long|x", draws=50)
    assert a == b and len(a) == 50 and a == sorted(a)


def test_benjamini_hochberg():
    p = {"a": 0.001, "b": 0.02, "c": 0.03, "d": 0.5}
    assert fs.benjamini_hochberg(p, q=0.10) == {"a", "b", "c"}
    assert fs.benjamini_hochberg({"a": 0.2, "b": 0.6}, q=0.10) == set()


def test_block_signs_marks_empty_blocks():
    s, e = pd.Timestamp("2021-01-01", tz="UTC"), pd.Timestamp("2021-05-01", tz="UTC")
    tr = [dict(rn=1.0, dt=pd.Timestamp("2021-01-10", tz="UTC")), dict(rn=-1.0, dt=pd.Timestamp("2021-04-20", tz="UTC"))]
    out = fs.block_signs(tr, s, e)
    assert out[0] == 1.0 and out[1] is None and out[2] is None and out[3] == -1.0

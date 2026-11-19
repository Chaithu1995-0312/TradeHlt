"""research.candidate_comparison.barrier — outcome classes on the spec's edge cases."""
import math

import pytest

from research.candidate_comparison import barrier as b
from research.oracle.labeler import Bar


def bar(i, o, h, l, c):
    return Bar(high=h, low=l, close=c, open=o, index=i)


def test_target_before_stop_is_win():
    fut = [bar(1, 100, 104, 99.5, 103), bar(2, 103, 112, 102, 111)]
    assert b.classify_barrier("long", 100.0, 5.0, fut, entry_index=0)["outcome"] == b.WIN


def test_stop_before_target_is_loss():
    fut = [bar(1, 100, 101, 94, 95), bar(2, 95, 112, 94, 111)]
    assert b.classify_barrier("long", 100.0, 5.0, fut, entry_index=0)["outcome"] == b.LOSS


def test_same_bar_touch_is_ambiguous_not_a_win():
    fut = [bar(1, 100, 111, 94, 100)]
    assert b.classify_barrier("long", 100.0, 5.0, fut, entry_index=0)["outcome"] == b.AMBIGUOUS


def test_short_mirror():
    fut = [bar(1, 100, 101, 89, 90)]
    assert b.classify_barrier("short", 100.0, 5.0, fut, entry_index=0)["outcome"] == b.WIN


def test_unresolved_full_horizon_is_censored():
    fut = [bar(i, 100, 101, 99, 100) for i in range(1, 41)]
    assert b.classify_barrier("long", 100.0, 5.0, fut, entry_index=0)["outcome"] == b.CENSORED_UNRESOLVED


def test_short_future_without_touch_is_insufficient():
    fut = [bar(i, 100, 101, 99, 100) for i in range(1, 6)]
    assert b.classify_barrier("long", 100.0, 5.0, fut, entry_index=0)["outcome"] == b.CENSORED_INSUFFICIENT


def test_horizon_is_forty_bars():
    fut = [bar(i, 100, 101, 99, 100) for i in range(1, 41)] + [bar(41, 100, 120, 99, 119)]
    assert b.classify_barrier("long", 100.0, 5.0, fut, entry_index=0)["outcome"] == b.CENSORED_UNRESOLVED


@pytest.mark.parametrize("atr,why", [(None, "ATR_MISSING"), (float("nan"), "ATR_NOT_FINITE"),
                                     (0.0, "ATR_NONPOSITIVE"), (-1.0, "ATR_NONPOSITIVE")])
def test_invalid_atr_is_ineligible(atr, why):
    assert b.atr_eligibility(atr) == why


def test_valid_atr_is_eligible():
    assert b.atr_eligibility(3.2) is None


def test_bounds_bracket_the_definite_expectancy():
    r = b.r_bounds({b.WIN: 2, b.LOSS: 4, b.AMBIGUOUS: 2})
    assert r["lower_bound_r"] <= r["definite_expectancy_r"] <= r["upper_bound_r"]
    assert math.isclose(r["definite_expectancy_r"], (2 * 2 - 4) / 6)


# ---- context.py: lifecycle span, state path, NOT_RECORDED discipline -----------------------
import pandas as pd

from research.candidate_comparison import context as cx


def _rec(events=(), telemetry=(), trades=None, decisions=(), position=None):
    return cx.RunRecord(list(events), list(telemetry),
                        trades if trades is not None else pd.DataFrame(), list(decisions),
                        position or {})


def test_lifecycle_span_maps_bars_to_candidate():
    pos = {pd.Timestamp("2026-01-01 00:00"): 10}
    lc = {"kind": "CANDIDATE_LIFECYCLE", "candidate_id": "CAND-1", "first_seen_ts": "2026-01-01T00:00:00+00:00",
          "first_seen_idx": 5, "last_seen_idx": 8, "entered_states": ["SWEEP"], "death_reason": "RESET_RETRACE",
          "age_candles": 3, "trade_id": None, "score_at_approval": None}
    r = _rec(telemetry=[lc], position=pos)
    assert r.candidate_at(13)["cand_death_reason"] == "RESET_RETRACE"
    assert r.candidate_at(14) is None


def test_state_path_starts_after_last_range():
    ts = lambda h: pd.Timestamp(f"2026-01-01 {h:02d}:00")
    ev = [{"event": "STATE_TRANSITION", "timestamp": f"2026-01-01T{h:02d}:00:00+00:00", "state_to": s}
          for h, s in ((1, "SWEEP"), (2, "RANGE"), (3, "SWEEP"), (4, "DISPLACEMENT"))]
    r = _rec(events=ev, position={ts(1): 1, ts(2): 2, ts(3): 3, ts(4): 4})
    p = r.state_path(4)
    assert p["state_path_len"] == 2 and p["bars_since_setup_start"] == 1


def test_unreached_engine_runner_is_not_recorded_not_blank():
    out = _rec().at("2026-01-01 05:00")
    assert out["decision_reached_engine_runner"] is False
    assert str(out["decision_final_score"]).startswith(cx.NOT_RECORDED)


def test_decision_capture_joins_by_bar_timestamp():
    d = {"timestamp": "2026-01-01 05:00:00",
         "decision": {"decision": "reject", "reason": "low_score", "threshold_used": 0.55, "final_score": 0.54},
         "record": {"engines": {}, "fusion_final_score": 0.54}}
    out = _rec(decisions=[d]).at("2026-01-01 05:00")
    assert out["decision_final_score"] == pytest.approx(0.54)
    assert '"0.55": false' in out["decision_would_pass_at"] and '"0.5": true' in out["decision_would_pass_at"]


def test_early_refusal_score_is_used_when_final_score_absent():
    d = {"timestamp": "2026-01-01 05:00:00",
         "decision": {"decision": "REJECT", "reason": "regime_range_no_direction", "score": 0.61},
         "record": {}}
    assert _rec(decisions=[d]).at("2026-01-01 05:00")["decision_final_score"] == pytest.approx(0.61)


def test_trades_rebuilt_from_event_stream_gross_r():
    ev = [{"event": "TRADE_OPENED", "timestamp": "2026-01-01T05:00:00+00:00", "direction": "SHORT",
           "price": 100.0, "metadata": {"id": "CRT-1", "sl": 105.0, "tp2": 90.0}},
          {"event": "TRADE_TP2", "timestamp": "2026-01-01T06:00:00+00:00", "metadata": {"pnl": 10.0}},
          {"event": "TRADE_OPENED", "timestamp": "2026-01-01T09:00:00+00:00", "direction": "LONG",
           "price": 100.0, "metadata": {"id": "CRT-2", "sl": 98.0, "tp2": 104.0}},
          {"event": "TRADE_STOPPED", "timestamp": "2026-01-01T10:00:00+00:00", "metadata": {"pnl": -2.0}}]
    t = cx.trades_from_events(ev)
    assert list(t["trade_id"]) == ["CRT-1", "CRT-2"]
    assert list(t["pnl_r_gross"]) == pytest.approx([2.0, -1.0])
    assert list(t["exit_reason"]) == ["TP2", "STOPPED"]

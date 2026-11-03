"""CRT decision-event -> TP2-only multi_tp_walk link (research.state_entry.event_link)."""
import pytest

from research.oracle.labeler import Bar
from research.state_entry import event_link as el


def bar(i, o, h, l, c):
    return Bar(high=h, low=l, close=c, open=o, index=i)


def test_long_reaches_tp2_is_plus_two_r():
    # entry 100, stop 95 -> r 5, tp2 110
    fut = [bar(1, 100, 104, 99, 103), bar(2, 103, 111, 102, 110)]
    out = el.walk_levels(100.0, "long", 95.0, 2.0, fut, entry_index=0, max_forward=10)
    assert out["walk_status"] == "WALKED"
    assert out["tp2"] == 110.0
    assert out["rr_gross"] == pytest.approx(2.0)


def test_tp1_touch_is_not_an_event_tp2_final():
    # touches 1R (105) then returns to the ORIGINAL stop: whole position loses 1R
    fut = [bar(1, 100, 105.5, 99, 104), bar(2, 104, 104, 94, 94.5)]
    out = el.walk_levels(100.0, "long", 95.0, 2.0, fut, entry_index=0, max_forward=10)
    assert out["rr_gross"] == pytest.approx(-1.0)


def test_same_bar_stop_and_tp2_resolves_stop_first():
    fut = [bar(1, 100, 111, 94, 100)]
    out = el.walk_levels(100.0, "long", 95.0, 2.0, fut, entry_index=0, max_forward=10)
    assert out["rr_gross"] == pytest.approx(-1.0)


def test_short_mirror_and_tp2_multiple_from_caller():
    fut = [bar(1, 100, 101, 84, 85)]
    out = el.walk_levels(100.0, "short", 105.0, 3.0, fut, entry_index=0, max_forward=10)
    assert out["tp2"] == 85.0
    assert out["rr_gross"] == pytest.approx(3.0)


def test_stop_on_wrong_side_is_refused():
    out = el.walk_levels(100.0, "long", 101.0, 2.0, [bar(1, 100, 101, 99, 100)],
                         entry_index=0, max_forward=10)
    assert out["walk_status"] == "INVALID_GEOMETRY"


def test_rows_without_engine_stop_are_kept_not_walked():
    ev = el.EventSnapshot(timestamp="t0", candle_index=0, state="SWEEP", end_state="SWEEP",
                          direction="long", close=100.0, stop=None, atr_abs=1.0,
                          tp2_multiple=2.0, stop_status=el.STOP_NONE)
    rows = el.link_events([ev], [bar(0, 100, 100, 100, 100)], {"t0": 0}, max_forward=5)
    assert rows[0]["walk_status"] == el.STOP_NONE
    assert "rr_gross" not in rows[0]


def test_engine_walk_refusal_is_reported_not_raised():
    # CRTExitPolicy refuses anything but a real CRTEngine; the link records it per row.
    out = el.walk_engine(100.0, "long", 95.0, 2.0, object(), [bar(0, 100, 100, 100, 100)], 0,
                         entry_atr=1.0, displacement_origin=99.0, max_forward=5)
    assert out["eng_status"] == "ENGINE_WALK_REFUSED"
    assert "eng_rr" not in out


def test_capture_restores_engine_methods():
    from config_layer import crt_engine_v2 as eng
    before = (eng.StateMachine._transition, eng.CRTEngine.process_candle)
    with el.capture_transitions([]):
        assert eng.CRTEngine.process_candle is not before[1]
    assert (eng.StateMachine._transition, eng.CRTEngine.process_candle) == before

"""FRB-016: kernel-only composition; dormant in published exit-sweep arms."""
from types import SimpleNamespace

import pytest

from execution.primitives.multi_tp_walk import multi_tp_walk
from execution.primitives.stop_policy import StopPolicy


class RaiseBeforeTP1(StopPolicy):
    name = "frb_raise_once"

    def stop_for_bar(self, st, current_stop):
        return current_stop if st.reached_tp1 else 100.8


@pytest.mark.xfail(strict=True, reason="FRB-016")
@pytest.mark.parametrize("tie_break", ["production", "optimistic"])
def test_tp1_does_not_loosen_policy_stop(tie_break):
    bars = [SimpleNamespace(index=1, high=101.2, low=100.9, close=101.0),
            SimpleNamespace(index=2, high=101.1, low=100.4, close=100.7)]
    outcome = multi_tp_walk(100.0, "long", 99.0, 101.0, 103.0, bars,
                            entry_index=0, trail_fraction=0.5,
                            stop_policy=RaiseBeforeTP1(), tie_break=tie_break)
    assert outcome.reached_tp1
    assert outcome.exit_kind == "SL_HIT"
    assert outcome.rr_gross == pytest.approx(0.9), "TP1 must retain the policy's 100.8 stop"

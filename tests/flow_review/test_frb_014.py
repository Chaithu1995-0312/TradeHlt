"""FRB-014: zero observed changes do not establish geometric unreachability."""
from types import SimpleNamespace

import pytest

from research.oracle.exit_sweep import sweep_cell
from research.oracle.labeler import Bar
from execution.primitives.stop_policy import BreakevenAtR, NoModification


@pytest.mark.xfail(strict=True, reason="FRB-014")
def test_reachable_policy_not_structurally_inert():
    def run(last_low, policy, baseline=None):
        bars = [Bar(high=100.1, low=99.9, close=100, open=100, index=0),
                Bar(high=101.2, low=99.5, close=101, open=100, index=1),
                Bar(high=101.1, low=last_low, close=100.8, open=101, index=2)]
        return sweep_cell(
            bars=bars, pos_list=[0], close_list=[100.0], atr_list=[1.0],
            tp1_mult_list=[2.0], ts_by_pos=[0, 1, 2], direction="long",
            sl_variant="fixed_1", policy=policy, horizon=2, tp2_mult=3.0,
            partial_fraction=0.5, sl_atr_buffer=0.0,
            cost_model=SimpleNamespace(cost_r=lambda *a, **k: 0.0),
            adverse_fill=None, nights_fn=lambda *a: 0, trail_fraction=None,
            baseline_outcomes=baseline,
        )

    # Same geometry and policy CAN bind on another admissible price path.
    other_baseline = run(99.5, NoModification())[3]
    other = run(99.5, BreakevenAtR(1.0), other_baseline)[0]
    assert other.changed_vs_fixed == 1
    baseline = run(100.5, NoModification())[3]
    observed = run(100.5, BreakevenAtR(1.0), baseline)[0]
    assert observed.n == 1
    assert observed.changed_vs_fixed == 0
    assert observed.status != "STRUCTURALLY_INERT", (
        "a geometrically reachable policy was labelled structurally inert from zero observed changes"
    )

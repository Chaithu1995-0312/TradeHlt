"""SEM-017 delegation, boundary and array-contract tests; tolerance=0."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from execution.primitives.costs import CostModel, ComponentCostModel, UnmeasuredCostError
from execution.primitives.forward_walk import AdverseFill
from execution.primitives.multi_tp_walk import multi_tp_walk
from research.trade_trace import BarrierSpec, barrier_reference


def spec(**overrides):
    values = dict(candidate_id="fixed", geometry_id="SEM-017", entry_mode="signal_close",
                  horizon_clock="bars", partial_fraction=.5, trail_fraction=.5,
                  tie_break="production", runner_stop_pricing="ledger_blend",
                  timeout_pricing="mark_to_close")
    values.update(overrides)
    return BarrierSpec(**values)


SERIES = np.array([[100, 100.5, 99.5, 100], [100, 102.5, 99.5, 102],
                   [102, 104.5, 101.5, 104], [104, 104.5, 98, 100]], float)
LEVELS = np.array([[[[98, 102, 104], [106, 98, 96]]]], float)


def run(x=SERIES, specs=None, levels=LEVELS, ends=None, **kw):
    return barrier_reference(x, [spec()] if specs is None else specs, levels,
                             np.array([[len(x) - 1]]) if ends is None else ends,
                             registered_geometry_ids={"SEM-017"},
                             cost_model=CostModel(round_trip_bps=0),
                             nights_held=np.zeros(levels.shape[:3], dtype=int),
                             observation_indices=np.array([0]), **kw)


@pytest.mark.parametrize("tie", ["production", "optimistic", "observable_only"])
@pytest.mark.parametrize("partial", [0., .5, 1.])
@pytest.mark.parametrize("mode", ["signal_close", "next_open"])
def test_exact_canonical_outcome_and_cost_parity(tie, partial, mode):
    s = spec(tie_break=tie, partial_fraction=partial, entry_mode=mode)
    batch = run(specs=[s])
    for side, direction in enumerate(("long", "short")):
        bars = [SimpleNamespace(open=r[0], high=r[1], low=r[2], close=r[3], index=i)
                for i, r in enumerate(SERIES) if i > 0]
        outcome = multi_tp_walk(100., direction, *LEVELS[0, 0, side], bars,
                                entry_index=0, max_forward=3, partial_fraction=partial,
                                tie_break=tie, trail_fraction=.5)
        assert batch.outcomes[0, 0, side] == outcome
        if not outcome.ambiguous:
            assert batch.rr_net[0, 0, side] == outcome.rr_gross
    assert not batch.outcomes.flags.writeable


def test_same_bar_ambiguity_is_not_gain_before_stop():
    x = np.array([[100, 101, 99, 100], [100, 110, 90, 101]], float)
    b = run(x=x, specs=[spec(tie_break="observable_only")])
    assert b.status[0, 0, 0] == "AMBIGUOUS"
    assert np.isnan(b.rr_net[0, 0, 0])
    assert b.field("rr_band")[0, 0, 0] is not None


def test_censored_timeout_and_no_entry_have_distinct_status():
    x = np.array([[100, 101, 99, 100]], float)
    b = run(x=x, ends=np.array([[10]]))
    assert b.status[0, 0, 0] == "CENSORED"
    assert np.isnan(b.rr_net[0, 0, 0])
    b = run(x=x, specs=[spec(entry_mode="next_open")], ends=np.array([[10]]))
    assert b.status[0, 0, 0] == "ENTRY_UNAVAILABLE"
    assert b.outcomes[0, 0, 0] is None


def test_next_open_uses_gap_price_and_walks_that_bar():
    x = np.array([[100, 101, 99, 100], [102, 105, 101, 104]], float)
    b = run(x=x, specs=[spec(entry_mode="next_open")])
    assert b.entry_indices[0, 0] == 1
    assert b.outcomes[0, 0, 0].risk_distance == 4
    assert b.outcomes[0, 0, 0].duration_candles == 1


def test_adverse_gap_fill_and_nonzero_cost():
    x = np.array([[100, 101, 99, 100], [95, 97, 94, 96]], float)
    b = run(x=x, adverse_fill=AdverseFill())
    assert b.outcomes[0, 0, 0].gapped_stop
    assert b.outcomes[0, 0, 0].rr_gross == -2.5


@pytest.mark.parametrize("bad", ["shape", "nan", "ohlc", "geometry", "ends"])
def test_invalid_inputs_fail_closed(bad):
    x, levels, ends = SERIES.copy(), LEVELS.copy(), np.array([[3]])
    if bad == "shape": x = x[:, :3]
    if bad == "nan": x[0, 0] = np.nan
    if bad == "ohlc": x[0, 1] = 0
    if bad == "geometry": levels[0, 0, 0, 0] = 110
    if bad == "ends": ends = np.array([[0]])
    with pytest.raises(ValueError):
        run(x=x, levels=levels, ends=ends)


def test_unregistered_candidates_cannot_execute():
    with pytest.raises(ValueError, match="unregistered"):
        run(specs=[spec(geometry_id="FM-001")])
    with pytest.raises(ValueError, match="identity"):
        spec(geometry_id="NEEDS_ID")


def test_eligibility_is_not_an_observed_failure():
    b = run(eligible=np.zeros((1, 1, 2), dtype=bool))
    assert (b.status == "INELIGIBLE").all()
    assert all(v is None for v in b.outcomes.flat)


def test_component_cost_and_missing_carry_are_not_silently_zero():
    cost = ComponentCostModel(.1, .02, .03, .2, None, None,
                              "XAUUSD", "SYNTHETIC", "MEASURED")
    kwargs = dict(registered_geometry_ids={"SEM-017"}, cost_model=cost,
                  nights_held=np.zeros((1, 1, 2), dtype=int), observation_indices=np.array([0]))
    batch = barrier_reference(SERIES, [spec()], LEVELS, np.array([[3]]), **kwargs)
    for side, direction in enumerate(("long", "short")):
        o = batch.outcomes[0, 0, side]
        assert batch.rr_net[0, 0, side] == cost.net_rr(
            o.rr_gross, 100., o.risk_distance, exit_kind=o.exit_kind, direction=direction)
    kwargs["nights_held"] = np.ones((1, 1, 2), dtype=int)
    with pytest.raises(UnmeasuredCostError):
        barrier_reference(SERIES, [spec()], LEVELS, np.array([[3]]), **kwargs)


def test_batch_identity_changes_with_levels_and_candidate_parameters():
    a = run()
    levels = LEVELS.copy(); levels[0, 0, 0, 2] += 1
    b = run(levels=levels)
    assert a.specification_json != b.specification_json
    assert a.specification_json != run(specs=[spec(partial_fraction=0)]).specification_json


def test_future_data_cannot_change_completed_outcome():
    x = np.vstack([SERIES, [100, 1000, 1, 100]])
    a = run(ends=np.array([[2]]))
    b = run(x=x, ends=np.array([[2]]))
    assert a.outcomes[0, 0, 0] == b.outcomes[0, 0, 0]

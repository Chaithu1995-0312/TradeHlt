"""Accepted earlier-entry and matched-risk profiles, synthetic data only."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta
import math

import pytest

from research.state_entry.extract import Bar, EntryUnit
from research.study.comparison_contract import ComparisonContractError, _digest, freeze_contract, require_comparable
from research.study.lifecycle_profiles import (
    SE1_STAGES, freeze_se1_contract, freeze_b1_contract, require_b1_benchmark,
    walk_se1, walk_b1, count_se1,
)

# Round one is sealed to the version it was accepted on, not to whatever is active.
ROUND1_VERSION = "v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11"


def cohort(direction="long", horizon=96):
    return {"corpus_sha256":"synthetic-conformance", "window":"2025-01-06..2025-01-07",
            "timeframe":"M15", "direction":direction, "horizon":horizon, "horizon_clock":"observed_bars"}


@pytest.fixture(scope="module")
def contract():
    return freeze_se1_contract(cohort=cohort("both"), version=ROUND1_VERSION)


def bars():
    t = datetime(2025, 1, 6)
    out = [Bar(timestamp=t+timedelta(minutes=15*i), open=100., high=101., low=99., close=100., index=i)
           for i in range(150)]
    out[5] = replace(out[5], high=105., low=95.)
    out[10] = replace(out[10], high=102., low=98.)
    return out


def unit(stage, direction="long", row=20):
    return EntryUnit(entry_kind=stage, direction=direction, entry_row=row, entry_price=100.,
                     setup_sweep_row=5, sweep_row=5, displacement_row=10,
                     engine_atr=999., event_ts=str(bars()[row].timestamp))


@pytest.mark.parametrize("stage", SE1_STAGES)
@pytest.mark.parametrize("direction", ["long", "short"])
def test_all_earlier_stages_use_founding_sweep_not_displacement(stage, direction, contract):
    rows, drops = walk_se1([unit(stage, direction)], bars(), contract=contract)
    assert not drops and len(rows) == 1
    row = rows[0]
    assert row["entry_kind"] == stage and row["profile_id"] == "SE-1"
    assert row["source_sweep_row"] == 5
    assert row["atr_abs"] < 4.  # decision-bar ATR, not supplied unrelated event ATR=999
    assert row["sl"] < 95. if direction == "long" else row["sl"] > 105.
    assert row["duration"] == 96
    assert row["y_gross"] == 0. and row["cost_r"] > 0.
    assert row["y_net"] == -row["cost_r"]


def test_entry_bar_is_not_walked_and_same_future_bar_stop_wins(contract):
    x = bars()
    x[20] = replace(x[20], high=120., low=90.)
    rows, _ = walk_se1([unit(SE1_STAGES[0])], x, contract=contract)
    assert rows[0]["duration"] == 96  # the entry-bar wick cannot trigger an exit
    x[21] = replace(x[21], high=200., low=1.)
    rows, _ = walk_se1([unit(SE1_STAGES[0])], x, contract=contract)
    assert rows[0]["exit_kind"] == "SL_HIT" and rows[0]["duration"] == 1


def test_occupancy_is_separate_per_stage_and_direction(contract):
    a = unit(SE1_STAGES[0])
    units = [a, replace(a, entry_row=21), unit(SE1_STAGES[0], "short", 21), unit(SE1_STAGES[1], row=21)]
    rows, drops = walk_se1(units, bars(), contract=contract)
    assert len(rows) == 3 and drops["overlap"] == 1
    counts = count_se1(units, bars(), contract=contract)
    assert counts["returns_disclosed"] is False
    assert set(counts) == {"profile_id", "counts", "drops", "returns_disclosed"}


@pytest.mark.parametrize("change", [dict(entry_row=5), dict(sweep_row=21), dict(displacement_row=21),
                                   dict(entry_price=99.), dict(direction="up")])
def test_causal_input_errors_fail_closed(change, contract):
    with pytest.raises(ComparisonContractError):
        walk_se1([replace(unit(SE1_STAGES[0]), **change)], bars(), contract=contract)


def test_insufficient_forward_is_censored_not_forced_close(contract):
    rows, drops = walk_se1([unit(SE1_STAGES[0], row=100)], bars(), contract=contract)
    assert not rows and drops["insufficient_forward_h96"] == 1


@pytest.mark.parametrize("change", [dict(timeframe="H1"), dict(horizon=24), dict(horizon_clock="wall_clock"),
                                   dict(window="fixture")])
def test_se1_rejects_undeclared_timeframe_horizon_or_window(change):
    with pytest.raises(ComparisonContractError):
        freeze_se1_contract(cohort={**cohort(), **change}, version=ROUND1_VERSION)


def test_b1_is_a_linked_benchmark_not_same_execution_basis():
    target = freeze_contract(cohort=cohort(), exit_scope="full_engine")
    baseline = freeze_b1_contract(target, risk_atr=2.)
    link = require_b1_benchmark(target, baseline)
    assert link["execution_equivalent"] is False
    assert baseline["basis"]["structural_invalidation"] == "disabled"
    assert target["basis"]["structural_invalidation"] == "engine_config"
    with pytest.raises(ComparisonContractError, match="incomparable"):
        require_comparable(target, baseline)


def test_b1_walks_all_ready_window_bars_at_matched_atr_risk():
    target = freeze_se1_contract(cohort=cohort(), version=ROUND1_VERSION)
    baseline = freeze_b1_contract(target, risk_atr=2.)
    x = bars()
    rows, drops, link = walk_b1(x, target_contract=target, benchmark_contract=baseline)
    assert len(rows) == len(x)-96-14
    assert all(row["sl_atr"] == pytest.approx(2.) for row in rows)
    assert all(row["profile_id"] == "B-1" and row["execution_equivalent"] is False for row in rows)
    assert link["reference_n"] == len(rows)
    assert link["mean_net_r"] is not None and link["mean_net_r"] < 0.
    assert drops["insufficient_forward_h96"] == 96
    assert "p_one_sided" not in link


@pytest.mark.parametrize("risk", [0., -1., math.nan, math.inf, True])
def test_b1_invalid_risk_rejected(risk):
    with pytest.raises(ComparisonContractError):
        freeze_b1_contract(freeze_se1_contract(cohort=cohort(), version=ROUND1_VERSION), risk_atr=risk)


@pytest.mark.parametrize("axis,value", [("cost_spec", {}), ("cohort", cohort("short")),
                                      ("structural_invalidation", "engine_config")])
def test_b1_cannot_hide_changed_common_axes_or_exit_policy(axis, value):
    target = freeze_se1_contract(cohort=cohort(), version=ROUND1_VERSION)
    baseline = freeze_b1_contract(target, risk_atr=1.)
    baseline["basis"][axis] = value
    baseline["basis_sha256"] = _digest(baseline["basis"])
    with pytest.raises(ComparisonContractError):
        require_b1_benchmark(target, baseline)

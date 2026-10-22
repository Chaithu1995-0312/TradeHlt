"""Independent numerical oracles and causal identity tests for SEM-039/041."""
from __future__ import annotations

import copy
import importlib.util
import math
from dataclasses import replace
from decimal import Decimal, localcontext
from pathlib import Path

import pytest

from features.formula_registry import compute_research, load_ontology, validate_registry
from research.number_validation.producers import produce_eventual_null, produce_moments
from semantics.registry import validate_all


def prices():
    out = [1000.0]
    for i in range(320):
        out.append(out[-1] + (-3, -1, 2, 5)[i % 4])
    return out


def moment_reading():
    return produce_moments(prices(), 300, timeframe="M15", clock_id="mt5_icmarkets_xau")


def independent_probability(mu, variation, a, b):
    with localcontext() as ctx:
        ctx.prec = 100
        drift, var, stop, target = map(lambda x: Decimal(str(x)), (mu, variation, a, b))
        if drift == 0:
            return float(stop / (stop + target))
        rate = 2 * drift / var
        return float((1 - (rate * stop).exp()) / ((-rate * target).exp() - (rate * stop).exp()))


def test_moments_against_independent_decimal_oracle():
    p = prices()
    r = moment_reading()
    with localcontext() as ctx:
        ctx.prec = 80
        past = list(map(lambda x: Decimal(str(x)), p[43:300]))
        changes = [past[i + 1] - past[i] for i in range(256)]
        mean = sum(changes) / 256
        variation = (sum(v * v for v in changes) - 256 * mean * mean) / 255
    assert r.value.mean_change == pytest.approx(float(mean), rel=1e-15)
    assert r.value.sample_variance == pytest.approx(float(variation), rel=1e-15)
    assert r.value.n_changes == 256
    assert r.value.latest_input_index == r.available_at == 299


def test_signal_future_and_out_of_window_changes_cannot_leak():
    p = prices()
    first = moment_reading()
    p[:43] = [float("nan")] * 43
    p[300:] = [float("nan")] * len(p[300:])
    assert produce_moments(p, 300, timeframe="M15", clock_id="mt5_icmarkets_xau") == first


def test_first_eligible_index_and_current_close_exclusion():
    p = prices()
    assert produce_moments(p, 256, timeframe="M1", clock_id="mt5_icmarkets_xau") is None
    result = produce_moments(p, 257, timeframe="M1", clock_id="mt5_icmarkets_xau")
    assert result is not None and result.available_at == 256


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -float("inf")])
def test_bad_past_input_is_absent(invalid):
    p = prices()
    p[100] = invalid
    assert produce_moments(p, 300, timeframe="M1", clock_id="mt5_icmarkets_xau") is None


def test_zero_variance_is_absent():
    assert produce_moments([3.0] * 300, 280, timeframe="H1", clock_id="mt5_icmarkets_xau") is None


@pytest.mark.parametrize("i", [-1, 999])
def test_index_outside_signal_population_fails(i):
    with pytest.raises(IndexError):
        produce_moments(prices(), i, timeframe="M1", clock_id="mt5_icmarkets_xau")


def test_provider_and_timeframe_are_not_silent_defaults():
    with pytest.raises(ValueError):
        produce_moments(prices(), 300, timeframe="M1", clock_id="binance_utc")
    with pytest.raises(ValueError):
        produce_moments(prices(), 300, timeframe="MN1", clock_id="mt5_icmarkets_xau")


@pytest.mark.parametrize("mu", [-2.0, -1e-14, 0.0, 1e-14, 2.0])
@pytest.mark.parametrize("a,b", [(0.03, 3.0), (2.0, 0.0001), (0.4, 10.0)])
def test_null_matches_high_precision_reference(mu, a, b):
    out = compute_research(
        "eventual_brownian_barrier_null",
        mean_change=mu, sample_variance=0.7, stop_distance=a, target_distance=b, direction="long",
    )
    expected = independent_probability(mu, 0.7, a, b)
    assert out.target_probability == pytest.approx(expected, rel=3e-13, abs=3e-15)
    assert out.gross_expected_r == pytest.approx(expected * (b / a) - (1 - expected), abs=2e-10)


@pytest.mark.parametrize("multiple", [1.0, 1.5, 2.0, 3.0, 5.0])
def test_zero_drift_has_zero_gross_expectation(multiple):
    out = compute_research(
        "eventual_brownian_barrier_null",
        mean_change=0.0, sample_variance=2.0, stop_distance=1.0,
        target_distance=multiple, direction="long",
    )
    assert out.target_probability == pytest.approx(1 / (1 + multiple))
    assert out.gross_expected_r == pytest.approx(0.0, abs=3e-16)


@pytest.mark.parametrize("mu,expected", [(1e308, 1.0), (-1e308, 0.0)])
def test_extreme_drift_does_not_overflow(mu, expected):
    out = compute_research(
        "eventual_brownian_barrier_null",
        mean_change=mu, sample_variance=1e-308, stop_distance=1e-308,
        target_distance=1e-308, direction="long",
    )
    assert out.target_probability == expected


def test_huge_distances_do_not_overflow_zero_drift_sum():
    out = compute_research(
        "eventual_brownian_barrier_null",
        mean_change=0.0, sample_variance=1.0, stop_distance=1e308,
        target_distance=1e308, direction="short",
    )
    assert out.target_probability == 0.5 and out.gross_expected_r == 0.0


def test_direction_changes_mean_not_variance():
    params = dict(mean_change=0.4, sample_variance=2.0, stop_distance=3.0, target_distance=3.0)
    long = compute_research("eventual_brownian_barrier_null", direction="long", **params)
    short = compute_research("eventual_brownian_barrier_null", direction="short", **params)
    assert long.target_probability + short.target_probability == pytest.approx(1.0)
    assert long.target_probability > short.target_probability


@pytest.mark.parametrize("field,value", [
    ("sample_variance", 0.0), ("sample_variance", -1.0),
    ("stop_distance", 0.0), ("target_distance", -1.0),
    ("mean_change", float("nan")), ("sample_variance", float("inf")),
])
def test_undefined_null_inputs_are_absent(field, value):
    params = dict(mean_change=0.1, sample_variance=1.0, stop_distance=1.0,
                  target_distance=2.0, direction="long")
    params[field] = value
    assert compute_research("eventual_brownian_barrier_null", **params) is None


def test_null_reading_carries_causal_and_diagnostic_identity():
    r = moment_reading()
    long = produce_eventual_null(r, stop_distance=2.0, target_distance=3.0, direction="long")
    short = produce_eventual_null(r, stop_distance=2.0, target_distance=3.0, direction="short")
    assert long.concept_id == "TRS-09"
    assert long.available_at == long.signal_index == 300
    assert long.parameterization_id != short.parameterization_id
    assert long.claim_mode == "diagnostic_only" and long.horizon == "eventual"
    assert long.net_expected_r is None


@pytest.mark.parametrize("field,value", [
    ("available_at", 300), ("parameterization_id", "forged"), ("clock_id", "binance_utc"),
])
def test_null_rejects_forged_moment_identity(field, value):
    r = replace(moment_reading(), **{field: value})
    with pytest.raises(ValueError):
        produce_eventual_null(r, stop_distance=1, target_distance=2, direction="long")


def test_proposed_scaling_is_not_computable():
    with pytest.raises(NotImplementedError):
        compute_research("volatility_time_scaling")


def test_missing_research_dispatch_is_a_registry_error():
    ontology = copy.deepcopy(load_ontology())
    del ontology["regimes"]["trailing_price_change_moments"]["impl"]
    assert any("registered implementation" in p for p in validate_registry(ontology))
    with pytest.raises(ValueError):
        compute_research("trailing_price_change_moments", ontology=ontology,
                         closes=prices(), signal_index=300)


def test_live_registry_and_meaning_plane_are_clean():
    assert validate_registry() == []
    assert validate_all() == []


@pytest.mark.parametrize("mu", [1e-320, -1e-320])
def test_subnormal_drift_uses_continuous_zero_limit(mu):
    result = compute_research(
        "eventual_brownian_barrier_null", mean_change=mu, sample_variance=1.0,
        stop_distance=2.0, target_distance=10.0, direction="long",
    )
    assert result.target_probability == pytest.approx(1 / 6, abs=1e-16)
    assert result.gross_expected_r == pytest.approx(0.0, abs=1e-15)


def test_undefined_moments_propagate_absence_not_a_fake_null():
    assert produce_eventual_null(None, stop_distance=1, target_distance=2, direction="long") is None

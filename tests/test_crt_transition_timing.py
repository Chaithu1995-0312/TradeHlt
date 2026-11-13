from datetime import datetime, timedelta, timezone

import pytest

from config_layer.crt_transition_timing import CRTTransitionTiming


LIMITS = {
    "min_sweep_to_displacement_seconds": 17550,
    "min_expansion_to_retest_seconds": 22500,
}


def test_transition_timing_uses_inclusive_bounds_for_both_stages():
    rule = CRTTransitionTiming.from_config(LIMITS)
    sweep = datetime(2026, 8, 27, tzinfo=timezone.utc)
    displacement = sweep + timedelta(seconds=17550)
    expansion = displacement + timedelta(minutes=15)
    retest = expansion + timedelta(seconds=22500)

    assert rule.rejection_reason(sweep, displacement, expansion, retest) is None
    assert rule.rejection_reason(sweep, displacement - timedelta(seconds=1), expansion, retest) == (
        "crt_transition_timing:sweep_to_displacement_below_min"
    )
    assert rule.rejection_reason(sweep, displacement, expansion, retest - timedelta(seconds=1)) == (
        "crt_transition_timing:expansion_to_retest_below_min"
    )
    assert rule.rejection_reason(sweep, None, expansion, retest) == "crt_transition_timing:unavailable"
    assert rule.rejection_reason(sweep.replace(tzinfo=None), displacement, expansion, retest) == (
        "crt_transition_timing:unavailable"
    )
    assert rule.rejection_reason(sweep, expansion, displacement, retest) == (
        "crt_transition_timing:invalid_order"
    )


@pytest.mark.parametrize("value", [{}, True, {**LIMITS, "min_expansion_to_retest_seconds": True},
                                  {**LIMITS, "min_sweep_to_displacement_seconds": 0}])
def test_transition_timing_requires_explicit_positive_integer_limits(value):
    with pytest.raises(ValueError, match="two positive integer"):
        CRTTransitionTiming.from_config(value)


def test_transition_timing_is_optional_for_existing_versions():
    assert CRTTransitionTiming.from_config(None) is None

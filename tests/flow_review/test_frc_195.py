"""FRC-195: should_update explicitly requires n >= 3 for both correlations."""
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-195", raises=AssertionError)
def test_update_gate_rejects_undersampled_correlation(sandbox):
    from src.training.evaluator import should_update
    ml = {"n_samples": 2, "corr_expected_rr": .9, "calibration_error": .1}
    gaussian = {"n_samples": 2, "corr_expected_rr": .1, "calibration_error": .5}
    approved, reason = should_update(ml, gaussian)
    assert not approved, reason

"""FRC-194: unavailable correlation cannot be fabricated from composite score."""
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-194", raises=AssertionError)
def test_reporter_does_not_receive_fabricated_correlation(sandbox):
    from src.training.evaluator import EvalResult
    seen = []

    class Reporter:
        def eval_report(self, values, **kwargs):
            seen.append(values)

    EvalResult(5, .8, .7, .6, {}, .75).print(reporter=Reporter())
    assert len(seen) == 1
    # evaluator.evaluate_gaussian defines correlation from predicted and actual RR;
    # EvalResult has neither. CLAUDE.md 6.6 forbids fabricated metrics.
    assert seen[0].get("corr_expected_rr") is None, seen[0]

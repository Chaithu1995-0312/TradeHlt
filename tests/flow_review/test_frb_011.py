"""FRB-011: None disables the TP1 stop move in the reference twin too."""
from types import SimpleNamespace

import pytest

from research.oracle.multi_tp_walk import multi_tp_walk
from research.oracle.reference_walker import reference_walk


@pytest.mark.xfail(strict=True, reason="FRB-011")
@pytest.mark.parametrize("tie_break", ["production", "optimistic"])
def test_none_trail_matches_fixed_stop(tie_break):
    bars = [SimpleNamespace(index=1, high=101.2, low=99.5, close=101.0),
            SimpleNamespace(index=2, high=101.4, low=100.2, close=101.3)]
    args = (100.0, "long", 99.0, 101.0, 103.0, bars)
    expected = multi_tp_walk(*args, entry_index=0, tie_break=tie_break, trail_fraction=None)
    assert expected.outcome == "TIMEOUT"
    assert expected.rr_gross == pytest.approx(1.15)
    actual = reference_walk(*args, entry_index=0, tie_break=tie_break, trail_fraction=None)
    assert (actual.outcome, actual.rr_gross, actual.exit_price) == (
        expected.outcome, expected.rr_gross, expected.exit_price)

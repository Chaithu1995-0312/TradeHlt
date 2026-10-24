"""FRB-056: unmeasured ceilings cannot close the exit axis."""
import pytest

from research.oracle.exit_analysis import gate_verdict


@pytest.mark.xfail(strict=True, reason="FRB-056")
@pytest.mark.parametrize("blocks", [{}, {"unmeasured": {"perfect_information_upper_bound": None}}],
                         ids=["empty", "none-ceiling"])
def test_unmeasured_exit_axis_is_not_closed(blocks):
    result = gate_verdict(blocks)
    assert result["perfect_ceiling_max"] is None
    assert result["verdict"] != "EXIT_AXIS_CLOSED", "closure requires a measured ceiling"

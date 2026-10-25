"""FRC-464: fully populated trace data has full completeness and no fallback."""
import pytest
from _t044_support import fr006_temp_patch, sandbox, completeness


@pytest.mark.xfail(strict=True, reason="FRC-464", raises=AssertionError)
def test_contract(sandbox):
    from utils import sweep_trace_logger as m
    score, penalty, reasons = completeness(m)
    assert (score, penalty, reasons) == (1., 0., [])

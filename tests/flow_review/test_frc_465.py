"""FRC-465: explicit NONE differs from absent data under the completeness contract."""
import pytest
from _t044_support import fr006_temp_patch, sandbox, completeness


@pytest.mark.xfail(strict=True, reason="FRC-465", raises=AssertionError)
def test_contract(sandbox):
    from utils import sweep_trace_logger as m
    # Paired expiry inputs isolate NONE handling from the FRC-464 denominator.
    known = completeness(m, decision="SWEEP", state_after="EXPIRED", expired=True)
    explicit_none = completeness(m, decision="NONE", state_after="EXPIRED", expired=True)
    assert explicit_none == known, "Explicit expiry decision is incorrectly charged as absent data"

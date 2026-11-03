"""FRC-466: contract adjudication; no invented expected behavior."""
import pytest
from _t044_support import fr006_temp_patch


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: _close_rejection explicitly specifies the candle (H-C)/(H-L) or (C-L)/(H-L) formula. No authoritative zero-score condition based on the swept range was established.")
def test_contract():
    pass

"""FRC-467: contract adjudication; no invented expected behavior."""
import pytest
from _t044_support import fr006_temp_patch


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: _sweep_quality_bucket declares ATR-normalized penetration but no NaN input contract or required invalid-input result. Falling through to EXTREME alone does not establish a violated contract.")
def test_contract():
    pass

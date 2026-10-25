"""FRC-447: LOSSLESS projection must preserve large integer list values."""
import pytest
from _t044_support import fr006_temp_patch, sandbox, list_roundtrip


@pytest.mark.xfail(strict=True, reason="FRC-447", raises=AssertionError)
def test_contract(sandbox):
    values = [2**53 + 1, 2**53 + 3]
    assert list_roundtrip(sandbox, values) == values

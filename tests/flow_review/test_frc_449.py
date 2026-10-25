"""FRC-449: list encoding must honor the declared nonfinite normalization."""
import pytest
from _t044_support import fr006_temp_patch, sandbox, list_roundtrip


@pytest.mark.xfail(strict=True, reason="FRC-449", raises=AssertionError)
def test_contract(sandbox):
    from utils import parquet_store as m
    values = [float("nan"), float("inf"), -float("inf"), 1.]
    assert m._encode_scalar(float("nan"), "float64") is None
    assert list_roundtrip(sandbox, values) == m._normalize(values)

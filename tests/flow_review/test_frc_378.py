"""FRC-378: routing must apply caller filters before filling its candidate cap."""
import pytest
from _t042_support import sandbox, index_pair, chunk


@pytest.mark.xfail(strict=True, reason="FRC-378", raises=AssertionError)
def test_contract(index_pair):
    memory, parquet = index_pair([
        chunk("excluded", "src/probe.py", truth_class="HISTORICAL"),
        chunk("eligible", "src/probe.py")], routing_extra_limit=1)
    expected = memory._routing_extra_chunks(["probe"], set(), set(), "CURRENT", False)
    actual = parquet._routing_extra_chunks(["probe"], set(), set(), "CURRENT", False)
    assert set(expected) == {"eligible"}, expected
    assert set(actual) == set(expected), actual

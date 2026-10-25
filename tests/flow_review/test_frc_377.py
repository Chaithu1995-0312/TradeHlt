"""FRC-377: dedicated file routing prefers paths; lexical header promises backend parity."""
import pytest
from _t042_support import sandbox, index_pair, chunk


@pytest.mark.xfail(strict=True, reason="FRC-377", raises=AssertionError)
def test_contract(index_pair):
    memory, parquet = index_pair([chunk("id", "docs/other.md", ids="F-048"),
                                  chunk("path", "src/target.py")], file_route_max_files=1)
    expected = memory._file_route_extra_chunks("target.py F-048", None, True)
    actual = parquet._file_route_extra_chunks("target.py F-048", None, True)
    assert expected[1] == {"src/target.py"}, expected
    assert actual[1] == expected[1], actual

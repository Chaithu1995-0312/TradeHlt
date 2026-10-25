"""FRC-405: lexical module promises the same BM25 formula across both backends."""
import pytest
from _t042_support import sandbox, index_pair, chunk


@pytest.mark.xfail(strict=True, reason="FRC-405", raises=AssertionError)
def test_contract(index_pair):
    memory, parquet = index_pair([chunk("a", token_count=1, text="alpha")])
    memory._postings, memory._df = {"alpha": [("a", 1)]}, {"alpha": 1}
    parquet._con.execute("CREATE TABLE postings AS SELECT 'alpha' AS term, 'a' AS chunk_id, 1 AS tf")
    args = (1.2, .75, 1, 1., None, True)
    control = memory._bm25_from_memory(["alpha"], *args)[0]
    assert control == pytest.approx(parquet._bm25_from_parquet(["alpha"], *args)[0])
    expected = memory._bm25_from_memory(["alpha", "alpha"], *args)[0]
    actual = parquet._bm25_from_parquet(["alpha", "alpha"], *args)[0]
    assert actual == pytest.approx(expected), (expected, actual)

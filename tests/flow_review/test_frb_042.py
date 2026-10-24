"""FRB-042: a source view must belong to the receiving corpus."""
import pytest

from data_ingestion.clock_contract import ClockDef, DoubleNormalizationError
from data_ingestion.corpus_store import AdmittedCorpus
from identity.hashes import sha256_bytes


@pytest.mark.xfail(strict=True, reason="FRB-042")
def test_to_source_rows_refuses_another_corpus(tmp_path):
    def corpus(close):
        blob = ("timestamp,open,high,low,close,volume\n"
                f"2024-05-22 00:15:00,100,102,99,{close},1\n").encode()
        return AdmittedCorpus(dataset_id=None, bound=False, sha256=sha256_bytes(blob),
            path=str(tmp_path / f"{close}.csv"), requested_path=f"{close}.csv", rewritten=False,
            instrument="BTCUSDT", timeframe="M15", n_rows=1,
            start="2024-05-22 00:15:00", end="2024-05-22 00:15:00",
            sequence_checked=False, data=blob,
            clock=ClockDef("test", "test", "test", "UTC", "00:00"))
    a, b = corpus(100), corpus(101)
    frame = a.frame()
    assert frame.attrs["corpus_identity"] != b.identity
    assert len(a.to_source_rows(frame)) == 1
    with pytest.raises((ValueError, DoubleNormalizationError)):
        b.to_source_rows(frame)

"""FRB-023: slash dates use the OHLCV schema parser; dormant on ISO corpora."""
import csv
import io

import pytest

from data_ingestion.clock_contract import ClockDef, to_utc_scalar
from data_ingestion.corpus_store import AdmittedCorpus
from data_ingestion.ohlcv_schema import parse_ohlcv_timestamp
from identity.hashes import sha256_bytes


@pytest.mark.xfail(strict=True, reason="FRB-023")
def test_nonidentity_clock_parses_slash_dates_day_first(tmp_path):
    stamp = "05/06/2024 10:15"
    blob = f"timestamp,open,high,low,close,volume\n{stamp},100,101,99,100,1\n".encode()
    clock = ClockDef("test", "test", "test", "UTC", "23:00")
    assert not clock.is_identity
    parsed = parse_ohlcv_timestamp(stamp)
    assert (parsed.month, parsed.day) == (6, 5)
    expected = to_utc_scalar(parsed, clock).strftime("%Y-%m-%d %H:%M:%S")
    corpus = AdmittedCorpus(dataset_id=None, bound=False, sha256=sha256_bytes(blob),
        path=str(tmp_path / "synthetic.csv"), requested_path="synthetic.csv", rewritten=False,
        instrument="XAUUSD", timeframe="M15", n_rows=1, start=stamp, end=stamp,
        sequence_checked=False, data=blob, clock=clock)
    row = next(csv.DictReader(io.StringIO(corpus.canonical_data.decode())))
    assert row["source_timestamp"] == stamp
    assert row["timestamp"] == expected, "canonical timestamp must use the schema's day-first interpretation"

"""FRC-394: broad exception handling alone does not establish wrong lookup results."""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: lookup_records deliberately falls back to JSONL, the declared system of record; no authority requires propagation or diagnostics for a failed optional Parquet lookup.")
def test_contract():
    pass

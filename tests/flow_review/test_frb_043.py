"""FRB-043: source rows must not retain the canonical UTC marker."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRB-043")
def test_source_rows_do_not_claim_utc(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion.clock_contract import ClockDef
    from data_ingestion.corpus_store import AdmittedCorpus

    stamp = "2024-05-22 01:00:00"
    blob = f"timestamp,open,high,low,close,volume\n{stamp},1,2,0,1,1\n".encode()
    corpus = AdmittedCorpus(None, False, "unused", "unused.csv", "unused.csv", False,
        "TEST", "M15", 1, stamp, stamp, False, blob,
        clock=ClockDef("test", "test", "test", "UTC", "23:00"))
    canonical = corpus.frame()
    assert canonical.loc[0, "timestamp"] != stamp
    out = corpus.to_source_rows(canonical)
    assert out.loc[0, "timestamp"] == stamp
    assert out.attrs.get("timestamp_clock") != "UTC", "source-clock cells must not be labelled canonical UTC"

"""FRB-024: frame normalization must agree with the shared day-first parser."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRB-024")
def test_normalize_frame_uses_schema_date_interpretation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    import pandas as pd
    from data_ingestion.clock_contract import ClockDef, to_utc_scalar
    from data_ingestion.corpus_store import AdmittedCorpus
    from data_ingestion.ohlcv_schema import parse_ohlcv_timestamp

    stamp = "05/06/2024 10:15"
    clock = ClockDef("test", "test", "test", "UTC", "23:00")
    corpus = AdmittedCorpus(None, False, "unused", "unused.csv", "unused.csv", False,
        "TEST", "M15", 1, stamp, stamp, False, b"", clock=clock)
    expected = pd.Timestamp(to_utc_scalar(parse_ohlcv_timestamp(stamp), clock))
    out = corpus.normalize_source_frame(pd.DataFrame({"timestamp": [stamp]}))
    assert out.loc[0, "timestamp"] == expected, "frame normalization must preserve schema day-first date meaning"

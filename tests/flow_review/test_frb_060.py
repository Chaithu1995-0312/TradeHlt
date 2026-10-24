"""FRB-060: an all-null lt_id is not exactly one bar-matrix run identity."""
import json

import pandas as pd
import pytest

from research.oracle import labeler


@pytest.mark.xfail(strict=True, reason="FRB-060")
def test_labeler_rejects_all_null_lt_id(tmp_path, monkeypatch):
    from data_ingestion import corpus_store

    matrix_dir = tmp_path / "matrix"
    matrix_dir.mkdir()
    pd.DataFrame({"timestamp": ["2026-01-01 00:00:00"], "lt_id": [None],
                  "trace_id": ["trace"], "bar_open_ts": ["2026-01-01 00:00:00"]}).to_csv(
                      matrix_dir / "bar_matrix.csv", index=False)
    (matrix_dir / "manifest.json").write_text(
        json.dumps({"corpus_path": "synthetic-only", "instrument": "TEST"}), encoding="utf-8")
    calls = []

    class ReachedCorpusLoad(Exception):
        pass

    def load(*args, **kwargs):
        calls.append(args)
        raise ReachedCorpusLoad

    monkeypatch.setattr(corpus_store, "load", load)
    result = None
    try:
        result = labeler.main(["--matrix-dir", str(matrix_dir), "--out-dir", str(tmp_path / "out")])
    except ReachedCorpusLoad:
        pass
    assert not calls, "all-null lt_id passed the identity gate and reached corpus loading"
    assert result == 2

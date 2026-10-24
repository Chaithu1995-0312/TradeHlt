"""FRB-058: a missing matrix corpus hash must fail before corpus consumption."""
import json

import pandas as pd
import pytest

from data_ingestion import corpus_store
from research.oracle import labeler


@pytest.mark.xfail(strict=True, reason="FRB-058")
def test_labeler_refuses_matrix_without_corpus_hash(tmp_path, monkeypatch):
    matrix_dir = tmp_path / "matrix"
    matrix_dir.mkdir()
    pd.DataFrame([dict(timestamp="2024-05-22 00:00:00", lt_id="test-lt",
                       trace_id="test-trace", bar_open_ts="2024-05-22 00:00:00")]).to_csv(
        matrix_dir / "bar_matrix.csv", index=False)
    (matrix_dir / "manifest.json").write_text(json.dumps(
        {"corpus_path": "synthetic.csv", "instrument": "BTCUSDT"}), encoding="utf-8")

    class ReachedUnverifiedCorpus(Exception):
        pass

    class UntiedCorpus:
        sha256 = "unrelated-corpus-hash"

        def frame(self, **kwargs):
            # Stop at the first forbidden consumption, before configs, costs or labeling.
            raise ReachedUnverifiedCorpus

    monkeypatch.setattr(corpus_store, "load", lambda *a, **k: UntiedCorpus())
    try:
        result = labeler.main(["--matrix-dir", str(matrix_dir),
                               "--out-dir", str(tmp_path / "out")])
    except ReachedUnverifiedCorpus:
        result = None
    assert result == 2, "missing corpus_sha256 allowed consumption of an untied SSOT corpus"

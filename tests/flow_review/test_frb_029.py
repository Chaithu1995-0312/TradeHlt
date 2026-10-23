"""FRB-029: recorded producer failures cannot certify recoverability as PASS."""
from types import SimpleNamespace

import pytest

from identity.certify import run_certification
from identity.hashes import sha256_bytes


@pytest.mark.xfail(strict=True, reason="FRB-029")
def test_producer_exception_prevents_pass(tmp_path, monkeypatch):
    from data_ingestion import corpus_store
    from features import feature_pipeline
    from config_layer import crt_engine_v2, production_config

    blob = b"timestamp,open,high,low,close,volume\n2024-06-05 10:15:00,100,101,99,100,1\n"
    row = dict(timestamp="2024-06-05 10:15:00", open=100, high=101, low=99, close=100, volume=1)
    corpus_path = tmp_path / "synthetic.csv"
    corpus_path.write_bytes(blob)
    corpus = SimpleNamespace(path=str(corpus_path), data=blob, sha256=sha256_bytes(blob),
                             records=lambda: [row])
    monkeypatch.setattr(corpus_store, "load", lambda *a, **k: corpus)

    def fail_pipeline(*args, **kwargs):
        raise RuntimeError("FRB-029 injected pipeline failure")

    def fail_crt(*args, **kwargs):
        raise RuntimeError("FRB-029 injected CRT failure")

    monkeypatch.setattr(feature_pipeline, "FeaturePipeline", fail_pipeline)
    monkeypatch.setattr(production_config, "get_prod_config", fail_crt)
    # Certification assigns this class attribute; keep that assignment isolated.
    monkeypatch.setattr(crt_engine_v2, "EventLogger", SimpleNamespace(_emit_enveloped=None))
    report = run_certification(corpus_path, tmp_path / "identity")
    assert any("FRB-029 injected pipeline failure" in e for e in report["errors"])
    assert any("FRB-029 injected CRT failure" in e for e in report["errors"])
    assert report["written"]["L0"] == report["queried_preserved"]["L0"] == 1
    assert report["status"] != "PASS", f"producer exceptions must prevent PASS: {report['errors']}"

"""FRC-107: build_config_pin promises a reason for every unresolved field."""
from types import SimpleNamespace

import pytest
from pathlib import Path
import shutil

@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json", "v1_multi_2026_03.json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    return tmp_path


@pytest.mark.xfail(strict=True, reason="FRC-107", raises=AssertionError)
def test_missing_clock_pin_records_why(sandbox, monkeypatch):
    from charts.chart_series import build_config_pin
    from data_ingestion import corpus_store

    corpus = SimpleNamespace(sha256="a" * 64, dataset_id="synthetic", clock=None)
    monkeypatch.setattr(corpus_store, "load", lambda *a, **kw: corpus)
    pin = build_config_pin("EURUSD", sandbox / "synthetic.csv")
    assert pin["corpus_sha256"] == corpus.sha256
    assert isinstance(pin["clock_id"], str) and pin["clock_id"].startswith("UNRESOLVED:"), pin

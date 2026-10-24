"""FRC-106: preserve the corpus-resolution failure through the chart cache reader."""
from datetime import datetime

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


@pytest.mark.xfail(strict=True, reason="FRC-106", raises=AssertionError)
def test_unresolved_corpus_is_not_reported_as_cache_miss(sandbox, monkeypatch):
    from charts import chart_api, chart_series, resolver_overlay
    from data_ingestion import corpus_store

    def unavailable(*args, **kwargs):
        raise OSError("synthetic corpus unreadable")

    monkeypatch.setattr(corpus_store, "load", unavailable)
    monkeypatch.setattr(resolver_overlay, "CACHE_ROOT", sandbox / "cache")
    pin = chart_series.build_config_pin("EURUSD", sandbox / "missing.csv")
    assert pin["corpus_sha256"].startswith("UNRESOLVED:")
    states, source, transitions = chart_api._resolver_states_full(
        "EURUSD", pin["corpus_sha256"], [datetime(2026, 10, 1)]
    )
    assert states == ["UNAVAILABLE"]
    assert transitions == 0
    # chart_api promises failures are CLOSED and VISIBLE; no_corpus_sha is
    # already the cache reader's diagnostic for a missing corpus identity.
    assert "no_corpus_sha" in source or "synthetic corpus unreadable" in source, source

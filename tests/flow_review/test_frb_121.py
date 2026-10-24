"""FRB-121: M15 must not be classified as native M1 forensic data."""
from pathlib import Path

import pytest

from data_ingestion import dataset_registry
from data_ingestion.dataset_registry import DatasetAdmissionError, admit_csv_path


@pytest.mark.xfail(strict=True, reason="FRB-121")
def test_blank_instrument_does_not_make_btc_m15_xauusd_forensic(monkeypatch):
    monkeypatch.chdir(Path(__file__).resolve().parents[2])
    # Read the real repo registry and classification rules without requiring its
    # large bound artifacts. Hash validity is orthogonal to filename classification.
    monkeypatch.setattr(dataset_registry, "_verify_artifact_hash", lambda *a, **k: None)
    explicit = admit_csv_path("data/BTCUSDT_M15.csv", "BTCUSDT")
    assert not explicit.bound
    try:
        blank = admit_csv_path("data/BTCUSDT_M15.csv", "")
    except DatasetAdmissionError as exc:
        assert "FORENSIC" not in str(exc), f"M15 misclassified as XAUUSD native forensic: {exc}"
        raise
    assert not blank.bound
    assert blank.filepath == explicit.filepath

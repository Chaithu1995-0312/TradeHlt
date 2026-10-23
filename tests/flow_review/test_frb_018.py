"""FRB-018: own-identity admission must honor requested plausibility checks."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from data_ingestion import clock_registry, corpus_gate, corpus_store, dataset_integrity, dataset_registry
from data_ingestion.clock_contract import ClockDef


@pytest.mark.xfail(strict=True, reason="FRB-018")
def test_own_identity_runs_plausibility(tmp_path, monkeypatch):
    source = tmp_path / "XAUUSD_M15_own.csv"
    source.write_text("timestamp,open,high,low,close,volume\n2024-06-05 10:15:00,100,101,99,100,1\n",
                      encoding="utf-8")
    monkeypatch.setattr(dataset_registry, "admit_csv_path", lambda *a, **k: SimpleNamespace(
        filepath=str(tmp_path / "canonical.csv"), dataset_id=None, bound=False, rewritten=True))
    validate = Mock(return_value={"decision": "APPROVE", "hard_failures": []})
    monkeypatch.setattr(dataset_integrity, "validate_dataset", validate)
    plausibility = Mock(wraps=corpus_gate._plausibility)
    monkeypatch.setattr(corpus_gate, "_plausibility", plausibility)
    monkeypatch.setattr(clock_registry, "resolve_clock", lambda *a, **k: SimpleNamespace(
        clock=ClockDef("test", "test", "test", "UTC", "00:00"), origin="in_process"))
    monkeypatch.setattr(corpus_store, "_SSOT_CACHE", {})
    corpus = corpus_store.load(source, "XAUUSD", plausibility=True)
    assert corpus.path == str(source)
    assert corpus.dataset_id is None and not corpus.rewritten
    validate.assert_called_once()
    assert plausibility.call_count == 1, "plausibility=True must invoke corpus_gate._plausibility on own bytes"
    assert str(plausibility.call_args.args[0]) == str(source)

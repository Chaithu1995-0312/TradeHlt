"""FRB-113: both admission layers must refuse a zero-row corpus."""
import pytest

from data_ingestion import clock_registry
from data_ingestion import dataset_registry
from data_ingestion.corpus_gate import admit_corpus
from data_ingestion.dataset_integrity import validate_dataset


@pytest.mark.xfail(strict=True, reason="FRB-113")
def test_header_only_csv_is_not_approved_by_either_gate(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    path = data / "FOO_M30.csv"
    path.write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")
    # FOO is unbound; unrelated registered corpora are absent in a standalone clone.
    # Keep the real path-admission function, sequence and plausibility gates.
    monkeypatch.setattr(dataset_registry, "load_bound_datasets", lambda **kwargs: {})
    clock_registry.declare_tree_in_process(tmp_path, "constructed_utc", reason="test")
    try:
        report = validate_dataset(str(path), write_report=False, raise_on_fail=False)
        admission = admit_corpus(str(path), instrument="FOO", enforce=False, write_report=False)
    finally:
        clock_registry.clear_in_process_declarations()
    decisions = (report["decision"], admission.decision)
    assert all(d != "APPROVE" for d in decisions), f"zero-row gate decisions: {decisions}"

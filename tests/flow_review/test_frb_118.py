"""FRB-118: parent-relative paths must not masquerade as exact canonical paths."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRB-118")
def test_parent_relative_path_is_not_exact_canonical_match(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion import dataset_registry

    # Non-XAU symbol isolates exact-path matching from the documented legacy rewrite.
    rec = dict(dataset_id="TEST", symbol="EURUSD",
               canonical_artifact={"path": "data/mt5/EURUSD_M15.csv"}, forensic_paths=[])
    monkeypatch.setattr(dataset_registry, "load_bound_datasets", lambda **k: {"TEST": rec})
    requested = "../data/mt5/EURUSD_M15.csv"
    result = dataset_registry.admit_csv_path(requested, "EURUSD", repo_root=tmp_path)
    assert not result.bound and result.filepath == requested, "outside relative path must follow unbound passthrough"

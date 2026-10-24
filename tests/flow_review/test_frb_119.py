"""FRB-119: forced resolver promises to reject non-M15; guard bypasses this path."""
import pytest


@pytest.mark.xfail(strict=True, reason="FRB-119")
def test_forced_m15_resolver_rejects_explicit_h4(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from data_ingestion.xauusd_phase1_candidate import (
        Phase1CandidateError, is_xauusd_m15_request, resolve_xauusd_m15_csv)

    assert not is_xauusd_m15_request("data/XAUUSD_H4.csv", "XAUUSD")
    # Disable physical artifact verification: this tests request classification only.
    with pytest.raises(Phase1CandidateError, match="non-XAUUSD-M15"):
        resolve_xauusd_m15_csv("data/XAUUSD_H4.csv", instrument="XAUUSD",
                               repo_root=tmp_path, verify=False)

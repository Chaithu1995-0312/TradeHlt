"""FRC-407: disjoint identities do not demonstrate disagreement on a shared field."""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: check_lineage_conflicts rejects disagreement on run_id or corpus_sha256; one view with only a run and another with only a SHA establish no conflicting shared value. No complete-identity requirement is declared here.")
def test_contract():
    pass

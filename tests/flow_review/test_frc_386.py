"""FRC-386: record_index accepts totals only, with no per-domain input contract."""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: snapshot's per-domain comment is unimplemented, but record_index has no domain-count argument or producer; inventing an index-event field would manufacture the contract.")
def test_contract():
    pass

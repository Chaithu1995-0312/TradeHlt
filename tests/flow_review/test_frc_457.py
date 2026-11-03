"""FRC-457: contract adjudication; no invented expected behavior."""
import pytest
from _t044_support import fr006_temp_patch


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: record_run_last_ran builds a fresh observation on each call; only started_at and first_ran_at are explicitly preserved. No contract requires preserving omitted source, instrument or artifact_path.")
def test_contract():
    pass

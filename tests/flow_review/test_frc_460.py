"""FRC-460: contract adjudication; no invented expected behavior."""
import pytest
from _t044_support import fr006_temp_patch


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: build_manifest requires present, non-None fields; _git and active_version_and_hash explicitly permit unknown for fixture/synthetic runs. No nonempty-value rule for every field is established.")
def test_contract():
    pass

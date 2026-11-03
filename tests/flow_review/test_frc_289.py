"""FRC-289: no executable behavioral authority established.

Frozen CONTRACT-A spec explicitly preserves skewed train/serve identity mapping; encoder doc calls this source bars-since-sweep while handoff calls it distinct FM-070. TruthConflict requires semantic adjudication.
"""
import pytest


@pytest.mark.skip(reason="INSUFFICIENT EVIDENCE: Frozen CONTRACT-A spec explicitly preserves skewed train/serve identity mapping; encoder doc calls this source bars-since-sweep while handoff calls it distinct FM-070. TruthConflict requires semantic adjudication.")
def test_contract():
    """Do not turn an unestablished policy into an artificial regression."""


"""FRB-013: reference_walk promises the same contract as multi_tp_walk."""
import pytest

from execution.primitives.multi_tp_walk import multi_tp_walk
from research.oracle.reference_walker import reference_walk


@pytest.mark.xfail(strict=True, reason="FRB-013")
@pytest.mark.parametrize("pricing", ["runner_stop_pricing", "timeout_pricing"])
def test_unknown_pricing_rejected(pricing):
    args = (100.0, "long", 99.0, 102.0, 103.0, [])
    kwargs = {pricing: "misspelled", "entry_index": 0}
    with pytest.raises(ValueError, match=pricing):
        multi_tp_walk(*args, **kwargs)
    with pytest.raises(ValueError, match=pricing):
        reference_walk(*args, **kwargs)

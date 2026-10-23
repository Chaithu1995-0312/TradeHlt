"""FRB-009: the reference twin shares the kernel's direction contract."""
import pytest

from research.oracle.multi_tp_walk import multi_tp_walk
from research.oracle.reference_walker import reference_walk


@pytest.mark.xfail(strict=True, reason="FRB-009")
@pytest.mark.parametrize("tie_break", ["production", "optimistic", "observable_only"])
def test_invalid_direction_rejected(tie_break):
    args = (100.0, "sideways", 101.0, 99.0, 98.0, [])
    with pytest.raises(ValueError, match="bad direction"):
        multi_tp_walk(*args, entry_index=0, tie_break=tie_break)
    with pytest.raises(ValueError, match="direction"):
        reference_walk(*args, entry_index=0, tie_break=tie_break)

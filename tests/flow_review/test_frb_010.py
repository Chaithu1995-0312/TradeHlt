"""FRB-010: wrong-side stops are construction errors in both twins."""
import pytest

from research.oracle.multi_tp_walk import multi_tp_walk
from research.oracle.reference_walker import reference_walk


@pytest.mark.xfail(strict=True, reason="FRB-010")
@pytest.mark.parametrize("tie_break", ["production", "optimistic", "observable_only"])
@pytest.mark.parametrize("direction,sl,tp1,tp2", [
    ("long", 101.0, 102.0, 104.0), ("short", 99.0, 98.0, 96.0),
])
def test_wrong_side_stop_rejected(tie_break, direction, sl, tp1, tp2):
    args = (100.0, direction, sl, tp1, tp2, [])
    with pytest.raises(ValueError, match="stop"):
        multi_tp_walk(*args, entry_index=0, tie_break=tie_break)
    with pytest.raises(ValueError, match="stop"):
        reference_walk(*args, entry_index=0, tie_break=tie_break)

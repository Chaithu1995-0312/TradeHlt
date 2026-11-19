"""FRB-012: invalid fractions and zero risk must fail before either walk."""
import pytest

from execution.primitives.multi_tp_walk import multi_tp_walk
from research.oracle.reference_walker import reference_walk


@pytest.mark.xfail(strict=True, reason="FRB-012")
@pytest.mark.parametrize("tie_break", ["production", "optimistic", "observable_only"])
@pytest.mark.parametrize("sl,partial_fraction,message", [
    (99.0, -0.1, "partial_fraction"), (99.0, 1.1, "partial_fraction"),
    (100.0, 0.5, "non-positive risk"),
])
def test_invalid_fraction_or_zero_risk_rejected(tie_break, sl, partial_fraction, message):
    args = (100.0, "long", sl, 101.0, 102.0, [])
    kwargs = dict(entry_index=0, tie_break=tie_break, partial_fraction=partial_fraction)
    with pytest.raises(ValueError, match=message):
        multi_tp_walk(*args, **kwargs)
    with pytest.raises(ValueError, match=message):
        reference_walk(*args, **kwargs)

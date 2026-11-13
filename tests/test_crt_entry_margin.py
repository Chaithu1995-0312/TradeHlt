"""S-2: entry margin to the displacement open, in R0 units (pure quantity + the five recorded trades)."""
import pytest

from config_layer.crt_entry_margin import entry_margin_r

# (direction, entry, sl, displacement_open, expected margin) from the 2026-08-06..11-06 XAUUSD run
FIVE = [
    (-1, 4600.8, 4619.823, 4615.64, +0.78),
    (+1, 4394.93, 4378.4554285714285, 4392.98, +0.12),
    (+1, 4349.3, 4346.3574285714285, 4340.84, +2.88),
    (-1, 4188.58, 4202.528285714286, 4188.59, 0.00),
    (+1, 4023.05, 4013.664714285714, 4019.16, +0.41),
]


@pytest.mark.parametrize("d,e,sl,od,want", FIVE)
def test_recorded_trades_margins(d, e, sl, od, want):
    assert entry_margin_r(d, e, sl, od) == pytest.approx(want, abs=0.01)


def test_born_dead_long_is_negative():
    # Sep 1 LONG (bar 1536): entry 4431.15, SL 4426.522, displacement open 4443.02 -> about -2.6R
    assert entry_margin_r(+1, 4431.15, 4426.522, 4443.02) == pytest.approx(-2.565, abs=0.01)


def test_short_mirror():
    assert entry_margin_r(-1, 100.0, 104.0, 98.0) == pytest.approx(-0.5)      # entry above a SHORT's origin


@pytest.mark.parametrize("args", [(0, 1.0, 0.5, 1.0), (+1, 1.0, 1.0, 1.0), (+1, 1.0, 2.0, 1.0),
                                  (+1, float("nan"), 0.5, 1.0), (+1, 1.0, 0.5, float("inf"))])
def test_unavailable_inputs_return_none(args):
    assert entry_margin_r(*args) is None

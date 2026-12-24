"""FM-368 and FM-369: whether two swings are equal is decided when the later one becomes known, and stays decided."""
import numpy as np
import pytest

from features.registry import load_ontology
from research import formation_words as words
from research import strict_words as strict
from tests.research.test_strict_words import NOISE, UP_BREAK, chart

LIMITS = dict(window=100, max_swings=8, noise_atr=NOISE)


def both(side, second_high, atr_later):
    """Swing highs at 10.2 and ``second_high`` (lows when side < 0), ATR 1 until both are known, then ``atr_later``."""
    closes = UP_BREAK + [8, second_high - 0.2, 8, 7, 7, 7]
    x = chart(closes if side > 0 else [20 - v for v in closes])
    x.atr[9:] = atr_later                              # the later swing is published on candle 8
    k = 0 if side > 0 else 1
    args = (x.c, x.atr, x.swings[k], x.swings[k + 2])
    new, old = ((words.equal_highs_at_formation_atr, strict.equal_highs_unbroken_atr) if side > 0
                else (words.equal_lows_at_formation_atr, strict.equal_lows_unbroken_atr))
    return new(*args, **LIMITS), old(*args, **LIMITS), x


@pytest.mark.parametrize("side", [1, -1])
def test_swings_that_were_not_equal_do_not_become_equal_when_candles_grow(side):
    new, old, _ = both(side, 10.35, 4.0)                # 0.15 apart, 0.1 allowed when the pair formed
    assert np.isnan(new).all()
    assert np.isfinite(old[9:]).all()                  # FM-363/364: equal only because ATR grew to 4


@pytest.mark.parametrize("side", [1, -1])
def test_equal_swings_stay_equal_when_candles_shrink(side):
    new, old, x = both(side, 10.28, 0.5)                # 0.08 apart, inside 0.1
    assert new[9] == pytest.approx(side * ((10.28 if side > 0 else 20 - 10.28) - x.c[9]) / 0.5)
    assert np.isfinite(new[9:]).all()
    assert np.isnan(old[9:]).all()                     # FM-363/364: dropped because ATR fell to 0.5


def test_later_candles_never_change_an_earlier_value():
    x = chart(20 + np.random.default_rng(7).normal(0, 0.6, 400).cumsum())
    atr = 1 + 0.5 * np.sin(np.arange(400) / 9)
    for fn, k in ((words.equal_highs_at_formation_atr, 0), (words.equal_lows_at_formation_atr, 1)):
        full = fn(x.c, atr, x.swings[k], x.swings[k + 2], **LIMITS)
        assert np.isfinite(full).any()
        for n in (150, 263, 399):
            np.testing.assert_array_equal(
                full[:n], fn(x.c[:n], atr[:n], x.swings[k][:n], x.swings[k + 2][:n], **LIMITS))


def test_the_two_words_are_registered_and_point_to_the_ones_they_replace():
    rows = {v["id"]: v for v in load_ontology()["decision_chain_formulas"].values()}
    assert [rows[n]["stricter_than"] for n in ("FM-368", "FM-369")] == ["FM-363", "FM-364"]
    assert all(hasattr(words, rows[n]["producer"]["qualname"]) and "not evidence" in rows[n]["notes"]
               for n in ("FM-368", "FM-369"))

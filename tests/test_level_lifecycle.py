"""features.level_lifecycle — the one MKT-L01 lifecycle implementation (LevelBook)."""

from __future__ import annotations

import numpy as np

from features.level_lifecycle import (
    LOWER, UPPER, LevelBook, nearest_active_levels, swing_level_sweeps,
)


def test_a_level_is_swept_once_then_consumed():
    book = LevelBook()
    key = book.add(110.0, UPPER, formed_at=0, available_at=0)
    assert book.step(0, 111.0, 99.0, 105.0).swept == (key,)
    assert book.step(1, 112.0, 104.0, 106.0).swept == ()        # SWEPT levels are not tested again
    assert book.ended[key] == ("SWEPT", 0)


def test_close_beyond_breaks_and_a_close_at_the_level_keeps_it_active():
    book = LevelBook()
    up = book.add(110.0, UPPER, formed_at=0, available_at=0)
    lo = book.add(90.0, LOWER, formed_at=0, available_at=0)
    r0 = book.step(0, 111.0, 95.0, 110.0)                        # pierce, close AT the level
    assert r0.swept == () and r0.broken == () and up not in book.ended
    r1 = book.step(1, 112.0, 95.0, 111.0)                        # close beyond -> BROKEN
    assert r1.broken == (up,) and book.ended[up] == ("BROKEN", 1)
    assert lo not in book.ended


def test_levels_wait_for_availability_and_two_sides_on_one_bar_are_two_events():
    book = LevelBook()
    up = book.add(110.0, UPPER, formed_at=0, available_at=0)
    lo = book.add(90.0, LOWER, formed_at=1, available_at=2)
    assert book.step(1, 105.0, 89.0, 100.0).swept == ()          # 90 not available on bar 1
    both = book.step(2, 111.0, 89.0, 100.0)
    assert set(both.swept) == {up, lo} and both.sides(book) == {UPPER, LOWER}


def test_older_active_level_is_still_sweepable():
    book = LevelBook()
    old = book.add(110.0, UPPER, formed_at=0, available_at=2)
    new = book.add(103.0, UPPER, formed_at=8, available_at=10)
    r = book.step(11, 111.0, 100.5, 108.0)
    assert r.swept == (old,) and r.broken == (new,)


def test_swing_level_sweeps_match_the_semantics_walker():
    from semantics.market.events import level_lifecycle
    from semantics.market.levels import swing_levels
    from semantics.types import OhlcBar

    rng = np.random.default_rng(7)
    c = 100 + np.cumsum(rng.normal(0, 1, 400))
    h = c + rng.uniform(0.1, 1.5, 400)
    lo = c - rng.uniform(0.1, 1.5, 400)
    o = c + rng.normal(0, 0.3, 400)
    levels = swing_levels(h, lo, k=2)
    life = level_lifecycle(levels, [OhlcBar(o[i], h[i], lo[i], c[i], i) for i in range(400)])
    sh = np.zeros(400)
    sl = np.zeros(400)
    for lvl in levels:
        (sh if lvl.side.value == UPPER else sl)[lvl.available_at] = 1
    up, down = swing_level_sweeps(h, lo, c, sh, sl, k=2)
    assert any(up) and any(down)
    for i, evs in enumerate(life.events):
        sides = {e.side.value for e in evs}
        assert (UPPER in sides) == bool(up[i]) and (LOWER in sides) == bool(down[i])


def _brute_nearest_active(h, lo, c, sh, sl, k):
    """Independent FM-140/141: a published level is ACTIVE at bar i when no bar from its
    availability through i has swept it (strict pierce-and-close-back) or closed beyond it."""
    n = len(c)
    levels = [(h[i - k], UPPER, i) for i in range(n) if sh[i] == 1 and i >= k]
    levels += [(lo[i - k], LOWER, i) for i in range(n) if sl[i] == 1 and i >= k]
    upper, lower = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        ups, downs = [], []
        for price, side, avail in levels:
            if avail > i:
                continue
            bars = range(avail, i + 1)
            if side == UPPER:
                dead = any((h[j] > price and c[j] < price) or c[j] > price for j in bars)
                if not dead:
                    ups.append(price)
            else:
                dead = any((lo[j] < price and c[j] > price) or c[j] < price for j in bars)
                if not dead:
                    downs.append(price)
        upper[i] = min(ups) if ups else np.nan
        lower[i] = max(downs) if downs else np.nan
    return upper, lower


def test_nearest_active_levels_match_an_independent_recompute():
    rng = np.random.default_rng(7)
    n = 400
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.uniform(0, 1.5, n)
    lo = np.minimum(o, c) - rng.uniform(0, 1.5, n)
    sh = (rng.uniform(size=n) < 0.12).astype(int)
    sl = (rng.uniform(size=n) < 0.12).astype(int)
    up, down = nearest_active_levels(h, lo, c, sh, sl, k=2)
    bu, bd = _brute_nearest_active(h, lo, c, sh, sl, 2)
    np.testing.assert_array_equal(np.isnan(up), np.isnan(bu))
    np.testing.assert_array_equal(np.isnan(down), np.isnan(bd))
    np.testing.assert_allclose(up[~np.isnan(up)], bu[~np.isnan(bu)])
    np.testing.assert_allclose(down[~np.isnan(down)], bd[~np.isnan(bd)])
    assert (~np.isnan(up)).sum() > 50 and (~np.isnan(down)).sum() > 50   # non-vacuous
    ok = ~np.isnan(up)
    assert np.all(up[ok] >= c[ok]) and np.all(down[~np.isnan(down)] <= c[~np.isnan(down)])


def test_a_level_swept_on_bar_i_is_gone_at_bar_i():
    h = np.array([10.0, 12.0, 10.0, 10.0, 13.0])
    lo = np.array([9.0, 9.0, 9.0, 9.0, 9.0])
    c = np.array([9.5, 11.0, 9.5, 9.5, 11.5])
    sh = np.array([0, 0, 0, 1, 0])          # pivot high at bar 1 (12.0), published at bar 3 (k=2)
    sl = np.zeros(5, dtype=int)
    up, _ = nearest_active_levels(h, lo, c, sh, sl, k=2)
    assert np.isnan(up[2]) and up[3] == 12.0 and np.isnan(up[4])   # bar 4: high 13 > 12, close 11.5 < 12

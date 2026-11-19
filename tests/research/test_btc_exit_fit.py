"""research.btc_exit_fit: vectorised walks are exact reductions of the scalar kernels."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from research.bar_pipeline.fixed_rr import STATUS_RESOLVED, _walk as fixed_rr_walk  # noqa: E402
from research.btc_exit_fit.walk import close_entry_grid, open_entry_grid  # noqa: E402
from research.oracle.labeler import Bar  # noqa: E402
from execution.primitives.multi_tp_walk import multi_tp_walk  # noqa: E402


def _path(n=3000, seed=7):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.5, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.15, n)          # gaps between close and next open
    h = np.maximum(o, c) + rng.exponential(0.3, n)
    l = np.minimum(o, c) - rng.exponential(0.3, n)
    atr = np.full(n, 0.8)
    return o, h, l, c, atr


STOPS, TARGETS, HORIZONS = (0.5, 1.0, 2.0), (1.0, 2.0, 3.0), (8, 24)


@pytest.mark.parametrize("direction", ["long", "short"])
def test_close_entry_matches_multi_tp_walk(direction):
    o, h, l, c, atr = _path()
    grid = close_entry_grid(o, h, l, c, atr, direction=direction, stops=STOPS, targets=TARGETS, horizons=HORIZONS)
    bars = [Bar(open=o[i], high=h[i], low=l[i], close=c[i], index=i) for i in range(len(c))]
    d = 1.0 if direction == "long" else -1.0
    rng = np.random.default_rng(1)
    checked = 0
    for (s, t, H), cell in grid.items():
        for j in rng.choice(len(cell["pos"]), 60, replace=False):
            p = int(cell["pos"][j])
            sl = c[p] - d * s * atr[p]
            tp = c[p] + d * t * s * atr[p]
            ref = multi_tp_walk(c[p], direction, sl, tp, tp, bars[p + 1:p + 1 + H], partial_fraction=0.0,
                                trail_fraction=None, max_forward=H, entry_index=p)
            assert cell["r"][j] == pytest.approx(ref.rr_gross, abs=2e-6), (s, t, H, p)
            assert int(cell["exit_k"][j]) == ref.duration_candles, (s, t, H, p)
            checked += 1
    assert checked == len(grid) * 60


@pytest.mark.parametrize("direction", ["long", "short"])
def test_open_entry_matches_fixed_rr_walk_when_resolved(direction):
    o, h, l, c, atr = _path(seed=11)
    entries = np.arange(5, 2800, 37)
    grid = open_entry_grid(o, h, l, c, entries, atr[entries], direction=direction,
                           stops=STOPS, targets=TARGETS, horizons=(40,))
    bars = [Bar(open=o[i], high=h[i], low=l[i], close=c[i], index=i) for i in range(len(c))]
    d = 1.0 if direction == "long" else -1.0
    resolved = 0
    for (s, t, H), cell in grid.items():
        for j, e in enumerate(cell["pos"]):
            e = int(e)
            sl = o[e] - d * s * atr[e]
            tp = o[e] + d * t * s * atr[e]
            ref = fixed_rr_walk(o[e], direction, sl, tp, bars, e, multi_tp_walk)
            if ref["status"] == STATUS_RESOLVED and ref["exit_pos"] - e < H:
                assert cell["r"][j] == pytest.approx(ref["r_gross"], abs=1e-9), (s, t, e)
                assert int(cell["exit_k"][j]) == ref["exit_pos"] - e
                resolved += 1
            else:   # still open at the horizon: marked to the last bar's close
                assert cell["r"][j] == pytest.approx(d * (c[e + H - 1] - o[e]) / (s * atr[e]))
    assert resolved > 100


def test_passive_control_is_identical_across_targets():
    o, h, l, c, atr = _path()
    grid = close_entry_grid(o, h, l, c, atr, direction="long", stops=(1.0,), targets=(1.0, 3.0), horizons=(24,))
    a, b = grid[(1.0, 1.0, 24)], grid[(1.0, 3.0, 24)]
    assert np.array_equal(a["pos"], b["pos"]) and np.array_equal(a["passive"], b["passive"])

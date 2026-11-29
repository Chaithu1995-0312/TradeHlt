"""Pre-run fixes of the staged searches (DC-BITNET-ROLE-GPU-01 §6, 2026-11-26), on synthetic data only.

1. rotation floor: every pool row's partner is >= SHIFT_DAYS[0] days of wall clock away (it was >= 1 row);
2. bars per day measured on the window (it was a nominal 96);
3. a missing outcome is masked out of n and the mean (it was counted as 0R), sums in float64;
4. the entry kind's event must sit on the entry bar (`stack_search.walk_rows_frame`);
5. null calibration: on pure noise the tree / stage pass rate is about NULL_ALPHA.
"""
import json
from datetime import datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from research.study import stack_search as ss
from research.study import stack_staged as st
from research.study import stack_staged_tree as tr

ROLES = {"status": "APPROVED", "directions": ["long", "short"],
         "fms": {"FM-1": {"name": "ctx_flag", "roles": ["context"], "context_states": 2},
                 "FM-2": {"name": "setup_flag", "roles": ["setup"]},
                 "FM-3": {"name": "trig_value", "roles": ["trigger"]}},
         "stacks": [{"pair": "H4->M15", "context": ["H4"], "setup": ["H1"], "trigger": "M15"}]}
KINDS = ("ENTER_SWEEP", "ENTER_DISPLACEMENT")


def _frame(start, n, minutes, cols):
    ts = pd.Series([start + timedelta(minutes=minutes * i) for i in range(n)])
    return pd.DataFrame({"ts": ts, "avail": ts + timedelta(minutes=minutes), **cols})


def _noise_window(start, rng, n15=2400, every=3):
    """Pure noise: states and outcomes independent; CRT pool = every ``every``-th M15 bar, both directions."""
    n4, n1 = n15 // 16 + 4, n15 // 4 + 4
    h4 = _frame(start - timedelta(hours=8), n4, 240, {"FM-1": rng.integers(0, 2, n4).astype(float)})
    h1 = _frame(start - timedelta(hours=2), n1, 60, {"FM-2": rng.integers(0, 2, n1).astype(float)})
    m15 = _frame(start, n15, 15, {"FM-3": rng.normal(size=n15)})
    ts = m15["ts"]
    eb = pd.concat([pd.DataFrame({"entry_ts": ts, "direction": d, "y_net": rng.normal(0, 1.0, n15), "y_gross": 0.0,
                                  "cost_r": 0.0, "exit_ts": ts + timedelta(hours=2), "entry_kind": "EVERY_BAR"})
                    for d in ("long", "short")], ignore_index=True)
    pick = np.arange(0, n15, every)
    crt = pd.concat([pd.DataFrame({"entry_ts": ts.iloc[pick].to_numpy(), "direction": d,
                                   "exit_ts": (ts.iloc[pick] + timedelta(hours=2)).to_numpy(),
                                   "entry_kind": rng.choice(KINDS, len(pick)), "y_gross": 0.0, "cost_r": 0.0,
                                   "y_net": rng.normal(0, 1.0, len(pick))}) for d in ("long", "short")],
                    ignore_index=True)
    empty = eb.iloc[:0].copy()
    return {"frame_H4": h4, "frame_H1": h1, "frame_M15": m15, "every_bar_M15": eb, "crt_M15": crt,
            "every_bar_H1": empty, "crt_H1": empty.copy()}


def _windows(seed, k=3, **kw):
    rng = np.random.default_rng(seed)
    return [_noise_window(datetime(2025, 1, 6) + timedelta(days=40 * i), rng, **kw) for i in range(k)]


def _band(rate, n, alpha):
    """Pass rate inside a 3-sigma binomial band around alpha (one rotation null per replicate)."""
    sd = np.sqrt(alpha * (1 - alpha) / n)
    return alpha - 3 * sd <= rate <= alpha + 3 * sd + 1.0 / 40   # + quantile granularity of 40 rotations


class TestRotationFloor:                                   # 0.1 s measured 2026-11-26
    def test_min_row_shift_counts_rows_in_span(self):
        ts = pd.Series(pd.date_range("2025-01-06", periods=20, freq="12h"))    # 2 rows per day
        assert st.min_row_shift(ts, 5) == 10
        assert st.min_row_shift(ts.iloc[:0], 5) == 0

    def test_track_a_partner_at_least_five_days(self):
        uni = ss.build_universe(_windows(1), ROLES)
        rep = {}
        sh = st.rotation_shifts(uni, 3, np.random.default_rng(0), 50, rep)
        C = uni["trig"]["M15"]["crt"]
        for k in range(3):
            for d in st.DIRECTIONS:
                t = C.loc[(C["window"] == k) & (C["direction"] == d), "entry_ts"].to_numpy("datetime64[ns]")
                for s in sh[("A", "M15", k, d)]:
                    gap = np.abs(t - np.roll(t, int(s)))
                    assert gap.min() >= np.timedelta64(5, "D")
        assert rep["rotation_infeasible"] == []

    def test_short_pool_marked_infeasible(self):
        uni = ss.build_universe(_windows(2, n15=600), ROLES)        # 6.25 days: a 5-day partner is impossible
        rep = {}
        sh = st.rotation_shifts(uni, 3, np.random.default_rng(0), 5, rep)
        assert "A:M15:0:long" in rep["rotation_infeasible"]
        assert (sh[("A", "M15", 0, "long")] == 0).all()

    def test_bars_per_day_measured(self):
        # 23 hours of M15 bars a day on 5 weekdays -> 92 per day with bars, not 96
        days = pd.bdate_range("2025-01-06", periods=10)
        ts = pd.Series([d + timedelta(minutes=15 * i) for d in days for i in range(92)])
        assert st.bars_per_day(ts) == pytest.approx(92.0)
        uni = ss.build_universe(_windows(3), ROLES)
        rep = {}
        sh = st.rotation_shifts(uni, 3, np.random.default_rng(0), 20, rep)
        assert rep["bars_per_day"]["M15:0"] == pytest.approx(96.0, abs=4)        # synthetic data trades 24 h
        kmin = st.min_row_shift(uni["trig"]["M15"]["bars"].query("window == 0")["entry_ts"], 5)
        n = int((uni["trig"]["M15"]["bars"]["window"] == 0).sum())
        # a 25-day shift on a 25-day window must not wrap to 0 (it did before the fold)
        assert ((sh[("B", "M15", 0)] >= kmin) & (sh[("B", "M15", 0)] <= n - kmin)).all()


class TestMaskAndPrecision:                                # 0.1 s measured 2026-11-26
    def test_missing_outcome_not_counted_as_zero(self):
        starts = np.arange(0, 60, 2)                            # 30 days, 2 rows each
        x = np.full(60, 1.0)
        x[::2] = np.nan
        M = np.ones((1, 60), np.float32)
        valid = np.isfinite(x)
        n, mean, _ = st._eval(M, np.where(valid, x, 0.0), valid, starts, 10)
        assert n[0] == 30 and mean[0] == pytest.approx(1.0)
        assert mean.dtype == np.float64

    def test_float64_sum(self):
        starts = np.arange(0, 40000, 1000)
        x = np.full(40000, 0.1)
        M = np.ones((1, 40000), np.float32)
        _, mean, _ = st._eval(M, x, None, starts, 10)
        assert abs(mean[0] - 0.1) < 1e-12


class TestEntryKindTiming:                                 # 0.1 s measured 2026-11-26
    def test_event_off_the_entry_bar_raises(self):
        bars = [SimpleNamespace(timestamp=datetime(2025, 1, 6) + timedelta(minutes=15 * i)) for i in range(4)]
        row = {"entry_kind": "ENTER_SWEEP", "direction": "long", "entry_row": 1, "y_net": 0.1, "y_gross": 0.1,
               "cost_r": 0.0, "duration": 1}
        ok = ss.walk_rows_frame([{**row, "entry_ts": "2025-01-06T00:15:00"}], bars)
        assert len(ok) == 1
        with pytest.raises(ss.StackSearchError, match="not known"):
            ss.walk_rows_frame([{**row, "entry_ts": "2025-01-06T00:30:00"}], bars)


def _stage1_pass(windows, seed, rotations):
    """Stage 1 (context) of `stack_staged` on all given windows: (track A passed?, track B passed?) for one
    noise replicate: real best positive p <= the alpha quantile of the null's best p."""
    uni = ss.build_universe(windows, ROLES)
    stack = ROLES["stacks"][0]
    opts = ss.stack_options(uni, windows, stack)
    sh = st.rotation_shifts(uni, len(windows), np.random.default_rng(seed), rotations)
    out = []
    for track in ("A", "B"):
        blocks = [st._block(uni, stack, opts, track, d, st._extend("context", track, [()], opts), tuple(range(len(windows))))
                  for d in st.DIRECTIONS]
        real = min(st._min_positive_p(m, p) for _, m, p in (b.real(30) for b in blocks))
        null = np.ones(rotations)
        for b in blocks:
            for r in range(rotations):
                null[r] = min(null[r], b.null_min(sh, r, 30))
        out.append(real <= float(np.quantile(null, st.NULL_ALPHA)))
    return out


class TestNullCalibration:                                 # ~45 s measured 2026-11-26 (2 tests)
    REPS = 100

    def test_tree_noise_pass_rate_near_alpha(self):
        hits = 0
        for i in range(self.REPS):
            out = tr.staged_tree(_windows(1000 + i, n15=2400), json.loads(json.dumps(ROLES)), firm=None, pay=None,
                                 own_daily_cap_usd=270.0, stop_budget_usd=90.0, n_min=30, rotations=40,
                                 seed=i, payout=False)
            s = out["summary"]
            hits += s["real_min_positive_p"] <= s["threshold_p"]
        assert _band(hits / self.REPS, self.REPS, tr.NULL_ALPHA), hits

    def test_staged_stage1_noise_pass_rate_near_alpha(self):
        a = b = 0
        for i in range(self.REPS):
            pa, pb = _stage1_pass(_windows(5000 + i, n15=2400), i, 40)
            a, b = a + pa, b + pb
        assert _band(a / self.REPS, self.REPS, st.NULL_ALPHA), a
        assert _band(b / self.REPS, self.REPS, st.NULL_ALPHA), b

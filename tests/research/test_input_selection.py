"""input_selection (FM walk-through step 3): candidate rule and the one-family selection test.

Synthetic rows only. A planted input that shifts net R must survive BH; pure-noise inputs must not.
"""
import numpy as np
import pandas as pd
import pytest

from research.study.input_selection import _parts, _price_unit, candidate_inputs, select


class TestCandidates:
    def test_step2_rule_on_the_registry(self):
        cands, excluded = candidate_inputs()
        ids = {c.fm_id for c in cands}
        assert len(cands) == 132                       # 142 step-2 inputs: 30 price-unit -> 20 scale-free forms
        assert set(range(315, 335)) <= {int(i[3:]) for i in ids}
        for price in ("FM-001", "FM-043", "FM-074", "FM-140", "FM-285", "FM-287", "FM-296"):
            assert price not in ids and price in excluded["price_unit_replaced_by_scale_free_form"]
        assert {"FM-011", "FM-012"} <= set(excluded["deprecated"])
        assert {"FM-030", "FM-041", "FM-256"} <= ids     # existing scale-free twins stay in

    @pytest.mark.parametrize("units,price", [("symbol price", True), ("points", True), ("price", True),
                                             ("dimensionless absolute-ATR multiples", False),
                                             ("dimensionless; atr_relative argument", False),
                                             ("fraction of price", False)])
    def test_price_unit_rule(self, units, price):
        assert _price_unit(units) is price


class TestSelect:
    @staticmethod
    def _pooled(seed=5, n=900):
        rng = np.random.default_rng(seed)
        planted = rng.normal(size=n)
        y = rng.normal(0, 1, n) + np.where(planted > np.quantile(planted, 2 / 3), 0.8, 0.0)
        return pd.DataFrame({"timeframe": "M15", "entry_kind": "ENTER_SWEEP", "direction": "long",
                             "geometry": "G", "horizon": 16, "y_net": y,
                             "FM-900": planted, "FM-901": rng.normal(size=n), "FM-902": rng.integers(0, 2, n)})

    def test_planted_input_survives_and_noise_does_not(self):
        tests, summary = select(self._pooled(), ["FM-900", "FM-901", "FM-902"])
        assert summary["family_size"] == len(tests) == 3 + 3 + 2
        assert summary["inputs_with_a_survivor"] == ["FM-900"]
        top = tests[tests["bh_survives"]].sort_values("diff").iloc[-1]
        assert top["part"] == "T3" and top["diff"] > 0.5
        assert "diff_gross" not in tests                 # rows without y_gross / cost_r: nothing invented

    def test_gross_and_cost_parts_of_a_difference(self):
        p = self._pooled()
        p["cost_r"] = np.where(p["FM-901"] > 0, 0.3, 0.1)  # a cost-only split
        p["y_gross"] = p["y_net"] + p["cost_r"]
        tests, _ = select(p, ["FM-900", "FM-901"])
        assert np.allclose(tests["diff"], tests["diff_gross"] - tests["diff_cost_r"])
        assert (tests[tests["fm_id"] == "FM-901"]["diff_cost_r"].abs() > 0).all()

    def test_small_parts_are_not_tested(self):
        tests, summary = select(self._pooled(n=60), ["FM-900"])
        assert summary["family_size"] == 0 and summary["skipped"]["part_or_rest_below_n_min"] == 3

    def test_binary_input_splits_by_value(self):
        lab = _parts(pd.Series([0, 1, 1, np.nan, 0]))
        assert [None if pd.isna(v) else v for v in lab] == ["=0.0", "=1.0", "=1.0", None, "=0.0"]


class _NoCost:
    def cost_r(self, entry, risk, *, exit_kind, direction):
        return 0.0


class TestEveryBar:
    @staticmethod
    def _bars(n=900):
        from datetime import datetime, timedelta

        from research.state_entry.extract import Bar
        rng = np.random.default_rng(3)
        c = 2000 + np.cumsum(rng.normal(0, 1, n))
        t0 = datetime(2025, 1, 1)
        return [Bar(timestamp=t0 + timedelta(minutes=15 * i), open=c[i], high=c[i] + 1, low=c[i] - 1,
                    close=c[i], index=i) for i in range(n)]

    def test_spaced_one_horizon_apart_both_directions(self):
        from datetime import date

        from research.state_entry.walk import Geometry
        from research.study.input_selection import EVERY_BAR, every_bar_rows
        g = Geometry(sl_atr_buffer=0.1, tp1_mult=1.0, tp2_mult=2.0, fixed_sl_atr_mult=1.5, partial_fraction=0.5)
        bars = self._bars()
        rows, drops = every_bar_rows(bars, date(2025, 1, 2), date(2025, 1, 5), g, _NoCost(), (4, 16, 96))
        df = pd.DataFrame(rows)
        assert set(df["entry_kind"]) == {EVERY_BAR} and set(df["geometry"]) == {"fixed_atr"}
        for (h, d), cell in df.groupby(["horizon", "direction"]):
            gaps = np.diff(np.sort(cell["entry_row"].to_numpy()))
            assert (gaps == h).all() and (cell["duration"] <= h).all()
        assert set(df["direction"]) == {"long", "short"}
        assert all(bars[r].timestamp.date() >= date(2025, 1, 2) for r in df["entry_row"])

    def test_entry_set_split(self):
        from research.study.input_selection import InputSelectionError, entry_set
        p = pd.DataFrame({"entry_kind": ["ENTER_SWEEP", "EVERY_BAR", "EVERY_BAR"]})
        assert len(entry_set(p, "crt")) == 1 and len(entry_set(p, "every_bar")) == 2
        with pytest.raises(InputSelectionError):
            entry_set(p.iloc[:1], "every_bar")


@pytest.mark.slow                      # 14.4 s measured 2026-11-24 (record_test_timings)
class TestCombine:
    @staticmethod
    def _pooled(signal, seed=11, per_window=400, windows=4):
        rng = np.random.default_rng(seed)
        n = per_window * windows
        a, b = rng.normal(size=n), rng.normal(size=n)
        y = rng.normal(0, 1, n) + signal * np.where((a > 0) & (b > 0), 1.0, 0.0)   # interaction only
        cat = rng.choice(["X", "Y"], n).astype(object)
        a_nan = a.copy()
        a_nan[::17] = np.nan
        # window i = calendar day i of 2025-01; entries spread over the day, each walked 4 h
        day = np.repeat(np.arange(windows), per_window)
        entry = (pd.Timestamp("2025-01-01") + pd.to_timedelta(day, unit="D")
                 + pd.to_timedelta(np.tile(np.linspace(0, 23.75, per_window), windows), unit="h"))
        names = [f"2025-01-{i + 1:02d}..2025-01-{i + 1:02d}" for i in range(windows)]
        return pd.DataFrame({"timeframe": "M15", "entry_kind": "EVERY_BAR", "direction": "long",
                             "geometry": "fixed_atr", "horizon": 16, "y_net": y,
                             "window": np.array(names)[day], "entry_ts": entry.astype(str),
                             "walk_end_ts": (entry + pd.Timedelta(hours=4)).astype(str),
                             "FM-900": a_nan, "FM-901": b, "FM-902": cat, "FM-903": rng.normal(size=n)})

    def test_out_of_fold_scores_find_a_planted_interaction(self):
        from research.study.input_selection import combine
        scored, tests, summary = combine(self._pooled(1.5), ["FM-900", "FM-901", "FM-902", "FM-903"])
        assert scored["score_gbm"].notna().all() and scored["score_ridge_rank"].notna().all()
        assert summary["family_size"] == 2
        gbm = tests[tests["model"] == "gbm"].iloc[0]
        assert gbm["bh_survives"] and gbm["diff"] > 0.5

    def test_noise_does_not_survive(self):
        from research.study.input_selection import combine
        _, tests, summary = combine(self._pooled(0.0), ["FM-900", "FM-901", "FM-902", "FM-903"])
        assert summary["family_size"] == 2 and summary["survivors"] == 0

    def test_a_window_alone_is_not_scored(self):
        from research.study.input_selection import oof_scores
        p = self._pooled(0.0, per_window=50, windows=1)
        scored, folds = oof_scores(p, ["FM-900"])
        assert scored["score_gbm"].isna().all() and folds["M15"]["2025-01-01..2025-01-01"].startswith("TRAIN_BELOW_N_MIN")

    def test_training_rows_walked_into_the_held_out_window_are_purged(self):
        from research.study.input_selection import _purge
        p = self._pooled(0.0, per_window=96, windows=3)
        tr = p[p["window"] != "2025-01-02..2025-01-02"]
        kept, purged = _purge(tr, "2025-01-02..2025-01-02")
        # the last 4 h of day 1 (16 of 96 entries at 15-min spacing, end >= midnight) reach into day 2
        assert purged == 16 and len(kept) == len(tr) - 16
        assert (pd.to_datetime(kept["walk_end_ts"]) < "2025-01-02").sum() == 80

    def test_rows_without_walk_end_are_refused(self):
        from research.study.input_selection import InputSelectionError, oof_scores
        with pytest.raises(InputSelectionError, match="walk_end_ts"):
            oof_scores(self._pooled(0.0).drop(columns="walk_end_ts"), ["FM-900"])

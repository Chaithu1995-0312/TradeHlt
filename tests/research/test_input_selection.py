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

    def test_small_parts_are_not_tested(self):
        tests, summary = select(self._pooled(n=60), ["FM-900"])
        assert summary["family_size"] == 0 and summary["skipped"]["part_or_rest_below_n_min"] == 3

    def test_binary_input_splits_by_value(self):
        lab = _parts(pd.Series([0, 1, 1, np.nan, 0]))
        assert [None if pd.isna(v) else v for v in lab] == ["=0.0", "=1.0", "=1.0", None, "=0.0"]

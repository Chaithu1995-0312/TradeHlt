"""FM-315..FM-334: scale-free forms of price-unit FMs (owner ruling 2026-11-23, FM-SCALE-FREE-INPUTS-V1).

Proves the declared semantic equivalence on synthetic values only: every converted value maps
back to its source exactly (size: value * atr == source; level: close - value * atr == level),
and the registry entries point at a price-unit source through the declared conversion.
"""
import inspect
import math
import random

import pytest

from features.registry import FORMULA_REGISTRY, compute_derived, load_ontology
from features.scale_free import level_distance_atr, points_over_atr, size_over_atr

IMPL = {"size_over_atr": "features.scale_free.size_over_atr",
        "level_distance_atr": "features.scale_free.level_distance_atr",
        "points_over_atr": "features.scale_free.points_over_atr"}


def _entries():
    ont = load_ontology()
    return ont, {n: s for n, s in ont["derived_metrics"].items() if s.get("scale_free_form_of")}


def _source(ont, fid):
    for sec, entries in ont.items():
        if isinstance(entries, dict):
            for name, spec in entries.items():
                if isinstance(spec, dict) and spec.get("id") == fid:
                    return sec, name, spec
    raise AssertionError(f"{fid} not in ontology")


class TestScaleFreeConversions:
    def test_size_round_trips_to_source(self):
        rng = random.Random(7)
        for _ in range(500):
            size, atr = rng.uniform(-50, 50), rng.uniform(0.01, 20)
            assert math.isclose(size_over_atr(size, atr) * atr, size, rel_tol=1e-12, abs_tol=1e-12)

    def test_level_round_trips_to_source_with_close_above_positive(self):
        rng = random.Random(11)
        for _ in range(500):
            close, level, atr = rng.uniform(1000, 3000), rng.uniform(1000, 3000), rng.uniform(0.5, 30)
            v = level_distance_atr(close, level, atr)
            assert math.isclose(close - v * atr, level, rel_tol=1e-12)
            assert (v > 0) == (close > level)

    def test_valid_zero_stays_zero(self):
        assert size_over_atr(0.0, 3.0) == 0.0
        assert level_distance_atr(2000.0, 2000.0, 3.0) == 0.0

    @pytest.mark.parametrize("args", [(1.0, 0.0), (1.0, -1.0), (math.nan, 1.0), (1.0, None), (None, 1.0),
                                      (math.inf, 1.0)])
    def test_size_unavailable(self, args):
        assert math.isnan(size_over_atr(*args))

    @pytest.mark.parametrize("args", [(2000.0, None, 1.0), (2000.0, 1990.0, 0.0), (math.nan, 1990.0, 1.0),
                                      (2000.0, 1990.0, None)])
    def test_level_unavailable(self, args):
        assert math.isnan(level_distance_atr(*args))

    def test_points_round_trip_to_source(self):
        rng = random.Random(13)
        for _ in range(500):
            pts, point, atr = rng.uniform(0, 500), rng.choice([0.01, 0.001, 0.1]), rng.uniform(0.5, 30)
            assert math.isclose(points_over_atr(pts, point, atr) * atr / point, pts, rel_tol=1e-12, abs_tol=1e-12)
        assert points_over_atr(0, 0.01, 3.0) == 0.0

    @pytest.mark.parametrize("args", [(20, 0.0, 1.0), (20, -0.01, 1.0), (20, 0.01, 0.0), (math.nan, 0.01, 1.0),
                                      (None, 0.01, 1.0), (20, None, 1.0)])
    def test_points_unavailable(self, args):
        assert math.isnan(points_over_atr(*args))


class TestScaleFreeRegistry:
    def test_twenty_entries_fm315_to_fm334(self):
        _ont, rows = _entries()
        assert sorted(int(s["id"][3:]) for s in rows.values()) == list(range(315, 335))

    def test_each_entry_binds_a_price_unit_source_through_its_conversion(self):
        ont, rows = _entries()
        for name, spec in rows.items():
            sec, src_name, src = _source(ont, spec["scale_free_form_of"])
            assert src_name in spec["depends_on"] and "atr_absolute" in spec["depends_on"], name
            assert spec["impl"] == IMPL[spec["conversion"]] and spec["impl"] in FORMULA_REGISTRY, name
            assert spec["units"] == "dimensionless absolute-ATR multiples", name
            unit = "points" if spec["conversion"] == "points_over_atr" else "price"
            assert unit in str(src["units"]).lower() and "dimensionless" not in str(src["units"]), name
            assert src.get("lifecycle") != "deprecated", name
            assert spec["semantic_equality"] == "EQUAL" and spec["implementation_conformance"] == "VERIFIED"
            assert spec["conformance_evidence"] == "tests/features/test_scale_free_inputs.py"
            if spec["conversion"] == "level_distance_atr":
                assert "close" in spec["depends_on"], name

    def test_primitive_sources_round_trip_through_the_registry(self):
        """Synthetic candle -> registered primitive (FM-001..005) -> registered conversion -> back."""
        ont, rows = _entries()
        o, h, l, c, atr = 2000.0, 2012.5, 1993.25, 2004.0, 6.4
        for name, spec in rows.items():
            sec, src_name, src = _source(ont, spec["scale_free_form_of"])
            if sec != "primitives":
                continue
            fn = FORMULA_REGISTRY[src["impl"]]
            bar = {"open_": o, "high": h, "low": l, "close": c}
            raw = fn(**{k: bar[k] for k in inspect.signature(fn).parameters})
            v = compute_derived(name, ontology=ont, size=raw, atr=atr)
            assert math.isclose(v * atr, raw, rel_tol=1e-12), name

"""config_layer.production_config.config_overrides and the spine source's ACTIVE / config_overrides fields.

Reads the active registry file (read-only); no run is executed."""
from __future__ import annotations

import json

import pytest

from config_layer import production_config as pc
from research.adapters.spine_signal_source import ProductionSpineSource


class TestConfigOverrides:
    def test_override_applies_inside_the_block_only(self):
        v = pc.get_active_version()
        before = pc.get_prod_section("feature_pipeline", v)["normalization_basis"]
        other = "atr_relative" if before != "atr_relative" else "atr_absolute"
        with pc.config_overrides(v, {"feature_pipeline.normalization_basis": other}):
            assert pc.get_prod_section("feature_pipeline", v)["normalization_basis"] == other
            assert pc.get_full_config_dict(v)["feature_pipeline"]["normalization_basis"] == other
        assert pc.get_prod_section("feature_pipeline", v)["normalization_basis"] == before

    def test_a_missing_path_is_refused_and_nothing_is_added(self):
        v = pc.get_active_version()
        with pc.config_overrides(v, {"feature_pipeline.no_such_key": 1}):
            with pytest.raises(RuntimeError, match="not present"):
                pc.get_prod_section("feature_pipeline", v)

    def test_params_and_empty_overrides_are_refused(self):
        v = pc.get_active_version()
        with pytest.raises(ValueError):
            with pc.config_overrides(v, {"params.risk_pct": 1}):
                pass
        with pytest.raises(ValueError):
            with pc.config_overrides(v, {}):
                pass

    def test_another_version_is_untouched(self):
        v = pc.get_active_version()
        with pc.config_overrides("some_other_version", {"feature_pipeline.normalization_basis": "x"}):
            assert pc.get_prod_section("feature_pipeline", v)["normalization_basis"] != "x"


def _src(tmp_path, spine: dict) -> ProductionSpineSource:
    cfg = tmp_path / f"spine_{abs(hash(json.dumps(spine, sort_keys=True)))}.json"
    cfg.write_text(json.dumps({"spine": spine}), encoding="utf-8")
    return ProductionSpineSource(config_path=str(cfg))


class TestSpineFields:
    def test_active_resolves_to_the_active_version(self, tmp_path):
        assert _src(tmp_path, {"prod_version": "ACTIVE"})._resolve_version() == pc.get_active_version()

    def test_a_named_version_stays_pinned(self, tmp_path):
        assert _src(tmp_path, {"prod_version": "v2_multi_2026_04"})._resolve_version() == "v2_multi_2026_04"

    def test_overrides_change_the_cache_tag_and_absent_means_none(self, tmp_path):
        plain = _src(tmp_path, {"prod_version": "ACTIVE"})
        arm = _src(tmp_path, {"prod_version": "ACTIVE",
                              "config_overrides": {"feature_pipeline.normalization_basis": "atr_relative"}})
        assert plain._config_overrides() == {} and plain._override_tag() == ""
        assert arm._override_tag().startswith("__ov") and arm._config_overrides()

    def test_empty_overrides_object_is_refused(self, tmp_path):
        with pytest.raises(ValueError):
            _src(tmp_path, {"prod_version": "ACTIVE", "config_overrides": {}})._config_overrides()


@pytest.mark.slow          # ~23 s measured 2026-11-21 (two FeaturePipeline runs plus one cold config read)
class TestOverrideReachesTheFeaturePipeline:
    def test_the_legacy_basis_changes_ema_spread_on_the_same_bars(self):
        import warnings
        warnings.filterwarnings("ignore")
        from features.feature_pipeline import FeaturePipeline
        from research.study import synthetic_bars

        s = synthetic_bars(seed=5, bars=900)
        v = pc.get_active_version()

        def run():
            enriched, _ = FeaturePipeline(s.frame.copy(), calendar=s.calendar, timeframe="M15").run()
            return enriched["ema_spread"].to_numpy()

        base = run()
        other = "atr_relative" if pc.get_prod_section("feature_pipeline", v)["normalization_basis"] != "atr_relative" else "atr_absolute"
        with pc.config_overrides(v, {"feature_pipeline.normalization_basis": other}):
            changed = run()
        assert base.shape == changed.shape and (base != changed).any()

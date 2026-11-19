"""Scripts migrated onto the study envelope run end-to-end on synthetic bars and write a manifest.

Each runs FeaturePipeline over the synthetic source, so this file is marked `slow` (measured run
times: docs/reference/test-class-timings.json)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from research.study import MANIFEST_NAME
from research.study.config import REPO_ROOT

pytestmark = pytest.mark.slow
SOURCE = "synthetic:seed=11,bars=700"


def _load(rel: str):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, REPO_ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _manifest(run_dir: Path) -> dict:
    return json.loads((run_dir / MANIFEST_NAME).read_text(encoding="utf-8"))


class TestZoneCensusOnEnvelope:
    def test_census_artifacts_and_manifest(self, tmp_path):
        mod = _load("scripts/research/build_zone_census.py")
        assert mod.main(["--source", SOURCE, "--out", str(tmp_path)]) == 0
        m = _manifest(tmp_path)
        assert m["status"] == "COMPLETED" and m["study"]["study_id"] == "zone_census"
        assert {a["path"] for a in m["artifacts"]} == {"zone_census.json", "zone_census.md"}
        census = json.loads((tmp_path / "zone_census.json").read_text(encoding="utf-8"))
        assert census["meta"]["source"]["kind"] == "SYNTHETIC"
        assert census["n_bars"] == m["summary"]["n_bars"] > 0


class TestSet2ProbeOnEnvelope:
    def test_probe_reports_both_bases_and_refused_gate_basis(self, tmp_path):
        mod = _load("scripts/analysis/set2_consumer_scale_probe.py")
        assert mod.main(["--source", SOURCE, "--out", str(tmp_path), "--label", "t"]) == 0
        m = _manifest(tmp_path)
        assert m["status"] == "COMPLETED" and [a["path"] for a in m["artifacts"]] == ["t.json"]
        result = json.loads((tmp_path / "t.json").read_text(encoding="utf-8"))
        assert [a["basis"] for a in result["arms"]] == ["atr_relative", "atr_absolute"]
        # The gate refuses the legacy relative ATR basis; the probe reports that instead of crashing.
        assert all("refused" in a["vol_score"]["legacy_relative"] for a in result["arms"])


ZONE_SCRIPTS = [
    ("build_boundary_hypothesis_eval", "zone_boundary_hypothesis", "boundary_hypothesis"),
    ("build_crt_zone_crosstab", "zone_crt_crosstab", "crt_zone_crosstab"),
    ("build_displacement_zone_event_study", "zone_displacement_event_study", "displacement_zone_event_study"),
    ("build_rare_zone_context_filter_eval", "zone_rare_context_filter", "rare_zone_context_filter"),
    ("build_rare_zone_detection_eval", "zone_rare_detection", "rare_zone_detection_eval"),
    ("build_rare_zone_fa_characterization", "zone_rare_fa_characterization", "rare_zone_fa"),
]


class TestZoneMappingScriptsOnEnvelope:
    """The six CRT x zone `build_*` scripts accept a loaded frame via the shared collector. A synthetic
    source needs --instrument (the CRT engine looks production config up per instrument, F-057)."""

    @pytest.mark.parametrize("script,study_id,stem", ZONE_SCRIPTS)
    def test_runs_and_writes_manifest(self, tmp_path, script, study_id, stem):
        mod = _load(f"scripts/research/{script}.py")
        assert mod.main(["--source", SOURCE, "--instrument", "XAUUSD", "--out", str(tmp_path)]) == 0
        m = _manifest(tmp_path)
        assert m["status"] == "COMPLETED" and m["study"]["study_id"] == study_id
        assert {a["path"] for a in m["artifacts"]} == {f"{stem}.json", f"{stem}.md"}
        result = json.loads((tmp_path / f"{stem}.json").read_text(encoding="utf-8"))
        source = (result.get("meta") or result).get("source") or result["source"]
        assert source["kind"] == "SYNTHETIC"

    def test_synthetic_source_without_instrument_is_refused_and_recorded(self, tmp_path):
        mod = _load("scripts/research/build_crt_zone_crosstab.py")
        with pytest.raises(Exception):
            mod.main(["--source", SOURCE, "--out", str(tmp_path)])
        assert _manifest(tmp_path)["status"] == "FAILED"

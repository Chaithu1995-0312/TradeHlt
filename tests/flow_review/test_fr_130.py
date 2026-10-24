"""FR-130: a post-fusion rejection must record the bar's adaptive outcome."""
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest


@pytest.mark.xfail(strict=True, reason="FR-130")
def test_low_fusion_reject_records_outcome(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    import logging
    from pathlib import Path
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from config_layer import production_config as prod
    root = Path(__file__).resolve().parents[2]
    version = (root / "configs/production/ACTIVE_VERSION").read_text().strip()
    config_copy = tmp_path / (version + ".json")
    config_copy.write_bytes((root / "configs/production" / (version + ".json")).read_bytes())
    monkeypatch.setattr(prod, "_get_registry_path", lambda *a, **kw: config_copy)
    import utils.logging_config as logs
    monkeypatch.setattr(logs, "LOG_DIR", tmp_path / "logs")
    from core import engine_runner as mod
    from core.convergence_controller import ConvergenceController

    runner = mod.EngineRunner.__new__(mod.EngineRunner)
    runner.config = dict(mod.ENGINE_RUNNER_DEFAULTS)
    runner.dual_cfg = dict(mod.DUAL_ENGINE_DEFAULTS)
    runner.adapter = NS(compute=Mock(return_value={"score": 1.0}))
    runner._audit = Mock()
    runner.collector = Mock()
    runner._zone_gate = NS(_zones=[])
    runner._score_component_weights = (0.25,) * 4
    runner.gaussian = NS(compute=Mock(return_value={"score": 0.1}))
    runner.gaussian_shadow = None
    runner.rr = NS(compute=Mock(return_value={"score": 0.1}))
    runner.rr_fusion = None
    runner._rr_fusion_enabled = False
    runner._last_regime = "neutral"
    runner._acceptance = Mock()
    runner._convergence = ConvergenceController()
    applied = []

    def compute(scores, **kwargs):
        result = runner._convergence.apply({k: v["score"] for k, v in scores.items()},
                                           weighted_score=0.1)
        applied.append(result)
        return result

    runner.fusion = NS(compute=compute)
    runner._compute_weighted_vote = Mock(return_value=0.5)
    monkeypatch.setattr(mod, "_emit_enveloped_jsonl", Mock())
    monkeypatch.setattr(mod, "crt_compute", Mock(return_value={"score": 0.1}))
    monkeypatch.setattr(mod, "score_zone_cluster", Mock(return_value={"score": 0.1, "passed": True}))
    result = runner.run({"close": 100.0, "direction": 1}, {})
    assert len(applied) == 1
    assert result["reason"] == "low_fusion_score"
    assert list(runner._convergence._outcome_window) == [False], "post-fusion rejected bar absent from outcome window"
    runner._acceptance.update_metrics.assert_called_once()

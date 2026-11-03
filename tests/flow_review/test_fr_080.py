"""FR-080: enabled RR-fusion fallback is observable; active config disables it.

DORMANT / INSUFFICIENT EVIDENCE: no mandatory initialization failure contract.
"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize("failure", ["import", "resolve", "construct"])
def test_enabled_rr_fusion_initialization_fallback(tmp_path, monkeypatch, failure):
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
    from config_layer import model_resolver

    for name in ("TrapValidatorEngine", "EmaMomentumKernel", "CandleCommitment"):
        monkeypatch.setattr(mod, name, Mock())
    resolver = Mock(return_value=SimpleNamespace(artifact_path=None, how_path=None))
    layer = Mock(return_value=SimpleNamespace(is_loaded=True))
    monkeypatch.setattr(model_resolver, "resolve_model", resolver)
    monkeypatch.setattr(mod, "RRFusionLayer", layer)
    if failure == "import":
        monkeypatch.setattr(mod, "RRFusionLayer", None)
        monkeypatch.setattr(mod, "_RR_FUSION_IMPORT_ERROR", ImportError("synthetic RR import"))
    elif failure == "resolve":
        resolver.side_effect = model_resolver.ModelResolveError("synthetic parity failure")
    else:
        layer.side_effect = RuntimeError("synthetic RR construction")

    class StopAfterRR(Exception):
        pass

    # Stop after the real initialization block, before unrelated model/config/log setup.
    monkeypatch.setattr(mod, "GaussianAdapter", Mock(side_effect=StopAfterRR))
    cfg = dict(mod.ENGINE_RUNNER_DEFAULTS)
    cfg.update(ultron_gate_enabled=False, signal_belief={"enabled": False},
               cognitive_layer={"enabled": False})
    cfg["rr_fusion"] = dict(enabled=True, full_feature_vector=False,
                            model_path=str(tmp_path / "rr.json"), threshold=0.5)
    runner = mod.EngineRunner.__new__(mod.EngineRunner)
    with pytest.raises(StopAfterRR):
        runner.__init__(cfg)
    if failure == "resolve":
        resolver.assert_called_once()
        assert runner._rr_resolved is None
        assert runner._rr_fusion_enabled is True
        layer.assert_called_once()
    else:
        assert runner.rr_fusion is None
        assert runner._rr_fusion_enabled is False

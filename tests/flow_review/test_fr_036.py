"""FR-036: enabled BitNet must not approve by bypassing missing cache inputs.

DORMANT on the active production profile (use_bitnet=false).
"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from test_fr_027 import isolate_imports


# Fixed in source (crt_engine_v2 rejects an incomplete BitNet cache); xfail marker removed 2026-11-18.
@pytest.mark.parametrize("cache", [None, {"body_ratio": 0.8}], ids=["none", "incomplete"])
def test_enabled_bitnet_does_not_approve_without_required_cache(tmp_path, monkeypatch, cache):
    isolate_imports(monkeypatch, tmp_path)
    from config_layer.config_builder import ConfigBuilder
    from config_layer import crt_engine_v2 as mod

    cfg = ConfigBuilder.from_production("XAUUSD", overrides={"use_bitnet": True})
    risk = mod.UltronRiskEngine(cfg)
    state = mod.EngineState()
    state.cached_features = cache
    # Isolate the preceding geometric scores, so they cannot mask the gate bypass.
    monkeypatch.setattr(risk, "compute_score", lambda state: SimpleNamespace(final=1.0))
    monkeypatch.setattr(risk, "compute_soft_confirmation", lambda candle, state: 1.0)
    score = Mock(return_value=0.0)
    monkeypatch.setattr(mod, "bitnet_score", score)
    approved, reason, final_score = risk.approve_with_soft_conf(state, None)
    assert not approved, f"BitNet enabled with cache={cache!r}: approved={approved}, score_calls={score.call_count}, S={final_score}"

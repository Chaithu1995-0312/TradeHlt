"""FR-116: a failed feature build must not be cached as ordinary warmup."""
from unittest.mock import Mock
import pytest
from test_fr_103 import sandbox
from test_fr_115 import closed_bar


@pytest.mark.xfail(strict=True, reason="FR-116")
def test_ready_retries_failed_feature_build(tmp_path, monkeypatch):
    sandbox(tmp_path, monkeypatch)
    import runtime.live_rail_feeder as mod
    monkeypatch.setattr(mod, "required_warmup_rows", lambda: 0)
    pipeline = Mock(side_effect=RuntimeError("synthetic pipeline failure"))
    monkeypatch.setattr(mod, "FeaturePipeline", pipeline)
    feeder = mod.LiveRailFeeder(symbol="XAUUSD", timeframe="M15")
    feeder.push(closed_bar())
    with pytest.raises(RuntimeError, match="synthetic pipeline failure"):
        feeder.ready()
    with pytest.raises(RuntimeError, match="synthetic pipeline failure"):
        feeder.ready()

"""FR-102: live placeholder must not suppress the history-derived fallback."""
from collections import deque
from types import ModuleType

import pytest


@pytest.mark.xfail(strict=True, reason="FR-102")
def test_failed_causal_structure_falls_back_to_double_sweep_history(tmp_path, monkeypatch):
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
    import sys
    monkeypatch.setitem(sys.modules, "MetaTrader5", ModuleType("MetaTrader5"))
    from runtime.live_engine_hook import _build_ohlcv_and_auxiliary
    from core.feature_store import FeatureStore
    from features.feature_schema import CANONICAL_FEATURES
    from features import causal_structure

    data = dict.fromkeys(CANONICAL_FEATURES, 0.0)
    data.update(open=100.0, high=102.0, low=98.0, close=101.0, volume=10.0,
                atr=1.0, ema_fast=101.0, ema_slow=100.0, session="london",
                liquidity_sweep=-1.0, macd_hist=0.0)
    ohlcv, auxiliary = _build_ohlcv_and_auxiliary(data)
    assert auxiliary["double_sweep"] == 0.0
    store = FeatureStore.__new__(FeatureStore)
    store._history = deque(maxlen=10)
    store._ohlcv_hist = deque(maxlen=10)
    store._liquidity_sweep_history = deque([1], maxlen=10)
    store._sweep_semantics = "legacy"
    store._e01 = None

    def unavailable(*args, **kwargs):
        raise RuntimeError("synthetic causal structure failure")

    monkeypatch.setattr(causal_structure, "causal_structure_at_bar", unavailable)
    frame = store.process(1, 1, ohlcv, auxiliary)
    assert list(store._liquidity_sweep_history) == [1, -1]
    assert frame.features["double_sweep"] == 1, "live zero placeholder suppressed history fallback"

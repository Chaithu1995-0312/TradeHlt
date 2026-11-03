"""Group 7a regression evidence; all runtime writes are redirected to pytest temp paths."""
import logging
from types import SimpleNamespace

import pytest


def _runtime(monkeypatch):
    # backtest_v2 installs a FileHandler during import; never open its real log.
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from pathlib import Path
    mkdir = Path.mkdir
    def safe_mkdir(path, *args, **kwargs):
        if path.name == "logs":
            return None
        return mkdir(path, *args, **kwargs)
    monkeypatch.setattr(Path, "mkdir", safe_mkdir)
    from runtime import backtest_v2
    return backtest_v2


def test_replay_builder_combines_active_base_with_supplied_params(monkeypatch, tmp_path):
    """INSUFFICIENT EVIDENCE: the builder explicitly documents this hybrid configuration."""
    _runtime(monkeypatch)
    from runtime import unified_replay_harness as replay
    from config_layer import production_config as pc
    calls = []
    active_crt = object()
    merged_crt = object()
    def load(version, instrument):
        calls.append((version, instrument))
        return active_crt
    def merge(instrument, base, extra_overrides):
        assert base is active_crt
        assert extra_overrides == {"score_threshold": 0.75}
        return merged_crt
    monkeypatch.setattr(pc, "load_prod_config_from_registry", load)
    monkeypatch.setattr(replay.ConfigBuilder, "from_existing", merge)
    monkeypatch.setattr(replay.BacktestConfig, "from_prod_config", lambda **kw: kw)
    result = replay._build_backtest_v2_config(
        {"version": "different-requested-version", "params": {"score_threshold": 0.75}}, "EURUSD")
    assert calls == [(pc.PROD_VERSION, "EURUSD")]
    assert result["crt_config"] is merged_crt


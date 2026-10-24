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


def _cli(monkeypatch, tmp_path, extra=()):
    import sys
    bt = _runtime(monkeypatch)
    cfg = SimpleNamespace(
        instrument="XAUUSD", pip_size=0.01, slippage_enabled=True,
        slippage_atr_fraction=0.1, slippage_seed=7, simulated_spread_pct=0.2,
    )
    cfg.cost_model_params_hash = bt._cost_params_hash(True, 0.1, 7, 0.2)
    monkeypatch.setattr(bt, "load_prod_config_from_registry", lambda *a: object())
    monkeypatch.setattr(bt.BacktestConfig, "from_prod_config", lambda **kw: cfg)
    monkeypatch.setattr(bt, "_preflight_dataset", lambda *a: True)
    monkeypatch.setattr(bt, "_validate_htf_clock", lambda *a: None)
    monkeypatch.setattr(bt, "CandleLoader", lambda path, symbol: SimpleNamespace(
        filepath=path, stream=lambda: iter(()), count=lambda: 0))
    seen = []
    def runner(config, **kw):
        seen.append(config)
        return SimpleNamespace(run=lambda *a: None)
    monkeypatch.setattr(bt, "BacktestRunner", runner)
    monkeypatch.setattr(sys, "argv", ["backtest_v2", "--csv",
        str(tmp_path / "XAUUSD_M15.csv"), "--output", str(tmp_path), *extra])
    return bt, cfg, seen


@pytest.mark.parametrize("flags", [("--spread", "0.7"), ("--no-slip",)])
@pytest.mark.xfail(strict=True, reason="FR-087")
def test_cli_cost_hash_matches_effective_knobs(monkeypatch, tmp_path, flags):
    bt, cfg, seen = _cli(monkeypatch, tmp_path, flags)
    bt.main()
    assert seen == [cfg]
    expected = bt._cost_params_hash(cfg.slippage_enabled, cfg.slippage_atr_fraction,
                                   cfg.slippage_seed, cfg.simulated_spread_pct)
    assert cfg.cost_model_params_hash == expected, "hash still describes pre-override cost knobs"


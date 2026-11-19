"""FRC-090: UI risk percent must reach BacktestConfig in its registered fraction unit."""
import sys
from types import SimpleNamespace
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-090", raises=AssertionError)
def test_ui_one_percent_reaches_config_as_fraction(sandbox, monkeypatch):
    from src.control_plane.registry import command_map, render_command
    from runtime import backtest_v2 as b
    # Isolate this row from FRC-087's unwanted CRT overrides.
    argv = render_command(command_map()["backtest.v2"], {
        "csv": "synthetic.csv", "instrument": "XAUUSD", "risk_pct": 1.0,   # instrument is required and exact (FRC-088)
        "sweep_age": None, "decay": None, "threshold": None})
    cfg = SimpleNamespace(instrument="XAUUSD")   # main() reads cfg.instrument before the preflight call
    monkeypatch.setattr(b, "load_prod_config_from_registry", lambda *args: object())
    monkeypatch.setattr(b.BacktestConfig, "from_prod_config", lambda **kw: cfg)
    def stop_before_dataset(*args):
        raise RuntimeError("FRC090 stop before any dataset or backtest")
    monkeypatch.setattr(b, "_preflight_dataset", stop_before_dataset)
    monkeypatch.setattr(sys, "argv", argv[1:])
    with pytest.raises(RuntimeError, match="FRC090 stop"):
        b.main()
    assert cfg.risk_pct_per_trade == 0.01

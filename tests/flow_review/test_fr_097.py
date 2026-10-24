"""FR-097: zero-trade model metrics must not adopt a preceding model's CSV."""
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FR-097")
def test_zero_trade_intrabar_does_not_reuse_close_only_ledger(tmp_path, monkeypatch):
    from runtime import exit_model_band as band

    fake = ModuleType("runtime.backtest_v2")
    fake.BacktestConfig = SimpleNamespace(from_prod_config=lambda **kw: object())

    class Loader:
        def __init__(self, *args):
            pass

        def count(self):
            return 1

        def stream(self):
            return iter(())

    class Runner:
        def __init__(self, *args, **kwargs):
            pass

        def run(self, *args, output_dir):
            import os
            if os.environ["TRUST_INTRABAR_TOUCH"] == "0":
                path = Path(output_dir) / "close_only" / "XAUUSD_trades.csv"
                path.parent.mkdir()
                path.write_text("pnl_rr_net\n2.0\n", encoding="utf-8")
            # The zero-trade intrabar run emits no ledger, as ReportWriter does.
            return SimpleNamespace(capital_curve={}, total_candles=1, max_drawdown_pct=0)

    fake.CandleLoader, fake.BacktestRunner = Loader, Runner
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    monkeypatch.setenv("TRUST_INTRABAR_TOUCH", "sentinel")
    result = band.compute_exit_model_band("unused.csv", "XAUUSD", tmp_dir=str(tmp_path))
    import os
    assert os.environ["TRUST_INTRABAR_TOUCH"] == "sentinel"
    assert result["trade_count_close_only"] == 1
    assert result["trade_count_intrabar"] == 0, "zero-trade intrabar adopted close-only ledger"

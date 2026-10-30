"""FR-025: ConfigValidator must not overwrite backtest.warmup_candles with a literal.

`validate(warmup_candles=30)` assigned 30 onto the BacktestConfig built from the
declared `backtest.warmup_candles` (78), below the T-16 floor that BacktestRunner
enforces (`required_warmup_rows()`), so every default validation REJECTed.
"""
from pathlib import Path


def test_validate_production_keeps_backtest_warmup(tmp_path, monkeypatch):
    from config_layer.config_validator import ConfigValidator
    from config_layer.production_config import get_prod_section
    import runtime.backtest_v2 as bt

    declared = int(get_prod_section("backtest")["warmup_candles"])
    seen = []

    class _Loader:
        def __init__(self, *a, **kw):
            pass

        def stream(self):
            return iter(())

        def count(self):
            return 0

    class _Runner:
        def __init__(self, cfg, **kw):
            seen.append(int(cfg.warmup_candles))
            raise RuntimeError("probe stop: runner constructed")

    monkeypatch.setattr(bt, "CandleLoader", _Loader)
    monkeypatch.setattr(bt, "BacktestRunner", _Runner)
    csv = Path(tmp_path) / "XAUUSD_M15.csv"
    csv.write_text("timestamp,open,high,low,close,volume\n", encoding="utf-8")

    report = ConfigValidator.validate_production(csv_paths={"XAUUSD": str(csv)})

    assert seen == [declared], (seen, declared, report.get("hard_failures"))

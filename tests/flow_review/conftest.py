"""Isolated behavioral probes; run with --confcutdir=tests/flow_review.

Only the four sizing helpers are stubbed. Logging is disabled to keep test
execution from writing outside the authorized review directories.
"""
import logging
from pathlib import Path

import pytest

logging.disable(logging.CRITICAL)


def pytest_addoption(parser):
    parser.addoption("--fr006-temp-patch", action="store_true",
                     help="Apply FR-006 only to source copies under pytest tmp_path")


@pytest.fixture(autouse=True)
def fr006_temp_patch(request, monkeypatch, tmp_path):
    if not request.config.getoption("--fr006-temp-patch"):
        return None
    import importlib.util
    import os
    import shutil
    import subprocess
    import sys
    import strategies

    root = Path(__file__).resolve().parents[2]
    for relative in ("src/strategies/s06_scalping.py", "src/runtime/backtest_v2.py"):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, target)
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(tmp_path.parent))
    subprocess.run(["git", "apply", str(root / "flow_review/patches/FR-006.diff")],
                   cwd=tmp_path, env=env, check=True, capture_output=True, text=True)
    name = "strategies.s06_scalping"
    spec = importlib.util.spec_from_file_location(name, tmp_path / "src/strategies/s06_scalping.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    monkeypatch.setattr(strategies, "S06Scalping", module.S06Scalping)
    print(f"FR-006 PATCH APPLIED to temporary source: {tmp_path / 'src'}")
    return tmp_path / "src"


@pytest.fixture(autouse=True)
def redirect_legacy_audit(monkeypatch, tmp_path):
    """Preserve the pre-existing audit file even when the old FR-009 sets its path."""
    import builtins
    original_open = builtins.open
    legacy = Path(__file__).with_name("fr009.audit.jsonl").resolve()

    def review_open(file, mode="r", *args, **kwargs):
        if not isinstance(file, int) and Path(file).resolve() == legacy:
            file = tmp_path / "fr009.audit.jsonl"
        return original_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", review_open)


@pytest.fixture
def bounded_orchestrator_calls(monkeypatch, tmp_path, fr006_temp_patch):
    """Wrap the real compute; never fabricate features or bypass corpus admission.

    The current checkout fails admission before runner construction. The code
    below that gate is UNVERIFIED until the registry artifacts are available.
    An audit hook refuses runtime writes outside tmp_path; it does not replace
    any trading producer, strategy, or decision.
    """
    import inspect
    import os
    import sys
    from itertools import islice
    from data_ingestion.corpus_store import load
    from data_ingestion.dataset_registry import DatasetAdmissionError

    corpus_path = Path("D:/Tradelatest/data/mt5/XAUUSD_M15.csv")
    with corpus_path.open(encoding="utf-8-sig") as source:
        rows = sum(1 for _ in source) - 1
    print(f"CORPUS {corpus_path} ROWS {rows}; SLICE [8624:10624] (2000 bars)")
    try:
        corpus = load(str(corpus_path), "XAUUSD", sequence_check=False)
    except DatasetAdmissionError as exc:
        pytest.skip(f"BLOCKED: {type(exc).__name__}: {exc}")
    assert Path(corpus.path).resolve() == corpus_path.resolve(), "corpus substitution refused"

    active = [True]
    allowed = tmp_path.resolve()

    def write_guard(event, args):
        if not active[0]:
            return
        writing = event == "os.mkdir"
        if event == "open":
            writing = (isinstance(args[1], str) and any(c in args[1] for c in "wax+"))
            writing = writing or bool(args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
        if writing and not isinstance(args[0], int):
            target = Path(args[0]).resolve()
            if not target.is_relative_to(allowed):
                raise PermissionError(f"BLOCKED: runtime write outside pytest tmp_path: {target}")

    sys.addaudithook(write_guard)
    try:
        if fr006_temp_patch is None:
            from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
        else:
            import importlib.util
            name = "runtime._fr006_temp_backtest"
            spec = importlib.util.spec_from_file_location(
                name, fr006_temp_patch / "runtime/backtest_v2.py")
            module = importlib.util.module_from_spec(spec)
            monkeypatch.setitem(sys.modules, name, module)
            spec.loader.exec_module(module)
            BacktestConfig, BacktestRunner, CandleLoader = (
                module.BacktestConfig, module.BacktestRunner, module.CandleLoader)
        from strategies.strategy_orchestrator import StrategyOrchestrator
        # Select real input rows before the real feature pipeline runs. Candle
        # iteration uses precisely the same slice; no synthetic feature vectors.
        original_frame = type(corpus).frame
        monkeypatch.setattr(type(corpus), "frame", lambda self, **kw:
                            original_frame(self, **kw).iloc[8624:10624].copy())
        cfg = BacktestConfig.from_prod_config(
            "XAUUSD", 0.01, scorer_mode="static",
            allow_router_crt_config=False, strategy_id="FR-006-review")
        monkeypatch.setenv("BACKTEST_ENGINE_GATE", "1")
        calls = []
        original_compute = StrategyOrchestrator.compute

        def spy(self, features, candle):
            caller = inspect.currentframe().f_back
            try:
                atr_abs = caller.f_locals["engine"].state.atr_abs
            finally:
                del caller
            calls.append((dict(features), dict(candle), atr_abs))
            return original_compute(self, features, candle)

        monkeypatch.setattr(StrategyOrchestrator, "compute", spy)
        runner = BacktestRunner(cfg, csv_path=str(corpus_path))
        assert runner._orch_available, "real orchestrator unavailable"
        loader = CandleLoader(str(corpus_path), "XAUUSD")
        runner.run(islice(loader.stream(), 8624, 10624), 2000, output_dir=str(tmp_path))
        return calls, cfg.simulated_spread_pct
    finally:
        active[0] = False


@pytest.fixture
def isolate_sizing(monkeypatch):
    def isolate(strategy):
        monkeypatch.setattr(strategy, "_get_lot_size", lambda *args: 0.01)
        monkeypatch.setattr(strategy, "_calc_sl_inr", lambda *args: 100.0)
        monkeypatch.setattr(strategy, "_calc_tp_inr", lambda *args: 150.0)
        monkeypatch.setattr(strategy, "_calc_roi", lambda *args: 0.01)
        return strategy
    return isolate


@pytest.fixture
def grid(isolate_sizing):
    from strategies.s05_grid import S05Grid
    return isolate_sizing(S05Grid("XAUUSD", "M15", config={
        "n_levels": 5, "proximity_atr_mult": 0.5,
        "sl_atr_mult": 1.0, "tp_rr_ratio": 1.5,
        "min_confidence": 0.5, "min_range_atr": 2.0,
    }))


@pytest.fixture
def scalper(isolate_sizing):
    from strategies.s06_scalping import S06Scalping
    return isolate_sizing(S06Scalping("XAUUSD", "M15", config={
        "macd_hist_min": 2e-5, "momentum_min": 0.1,
        "sl_atr_mult": 0.5, "tp_rr_ratio": 1.5,
        "min_confidence": 0.5, "session_hours_start": 7,
        "session_hours_end": 20, "max_spread_pct": 0.0003,
    }))


@pytest.fixture
def candle():
    return {"open": 2601.0, "high": 2606.0, "low": 2598.0,
            "close": 2602.0, "volume": 100.0}


@pytest.fixture
def scalp_features():
    return {"atr": 8.0 / 2602.0, "hour_of_day": 12.0,
            "spread_pct": 0.0001, "volatility_ratio": 1.0,
            "macd_hist_z": 1.0, "macd_hist_raw": 0.001,
            "momentum_score": 0.9, "body_ratio": 0.8,
            "volume_ratio": 1.2}

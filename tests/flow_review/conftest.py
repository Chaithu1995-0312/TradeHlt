"""Isolated behavioral probes; run with --confcutdir=tests/flow_review.

Unit probes stub four sizing helpers. The replay worker calls real producers
and strategies, with runtime output redirected into pytest tmp_path.
"""
import logging
from pathlib import Path

import pytest

logging.disable(logging.CRITICAL)


def pytest_addoption(parser):
    parser.addoption("--fr006-temp-patch", action="store_true",
                     help="Apply FR-006 only to source copies under pytest tmp_path")
    parser.addoption("--review-patch", action="append", default=[],
                     choices=["FR-006", "FR-009"],
                     help="Apply a proposed patch only to pytest temporary source copies")


@pytest.fixture(autouse=True)
def fr006_temp_patch(request, monkeypatch, tmp_path):
    patches = list(request.config.getoption("--review-patch"))
    if request.config.getoption("--fr006-temp-patch") and "FR-006" not in patches:
        patches.append("FR-006")
    import importlib.util
    import os
    import shutil
    import subprocess
    import sys
    import strategies

    root = Path(__file__).resolve().parents[2]
    relatives = ["src/runtime/backtest_v2.py"]
    if "FR-006" in patches:
        relatives.append("src/strategies/s06_scalping.py")
    for relative in relatives:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, target)
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(tmp_path.parent))
    for patch in patches:
        subprocess.run(["git", "apply", str(root / f"flow_review/patches/{patch}.diff")],
                       cwd=tmp_path, env=env, check=True, capture_output=True, text=True)
    if "FR-006" not in patches:
        return tmp_path / "src"
    name = "strategies.s06_scalping"
    spec = importlib.util.spec_from_file_location(name, tmp_path / "src/strategies/s06_scalping.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    monkeypatch.setattr(strategies, "S06Scalping", module.S06Scalping)
    print(f"PATCHES {patches} APPLIED to temporary source: {tmp_path / 'src'}")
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
def bounded_orchestrator_calls(request, tmp_path, fr006_temp_patch):
    """Run real code once per patch set; timeout/setup errors cannot become xfails."""
    import json
    import os
    import subprocess
    import sys

    patches = tuple(sorted(request.config.getoption("--review-patch")))
    key = (patches, request.config.getoption("--fr006-temp-patch"))
    cache = getattr(request.config, "_review_replay_cache", {})
    if key not in cache:
        attempts = []
        for start in (13400, 12400, 11400):
            limit = 14800 - start
            output = tmp_path / f"replay_{start}"
            command = [sys.executable, "-B", str(Path(__file__).with_name("replay_probe.py")),
                       "--output", str(output), "--source", str(fr006_temp_patch),
                       "--start", str(start), "--limit", str(limit)]
            print("REAL REPLAY COMMAND:", command)
            child = subprocess.Popen(command, cwd=Path(__file__).resolve().parents[2],
                                     env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                stdout, stderr = child.communicate(timeout=300)
            except subprocess.TimeoutExpired as exc:
                # Windows venv launchers may have a Python descendant: terminate
                # only this owned process tree so the hard cap covers the worker.
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"],
                                   capture_output=True, timeout=10)
                else:
                    child.kill()
                stdout, stderr = child.communicate(timeout=10)
                raise RuntimeError(f"BLOCKED: real replay start={start} exceeded 300 seconds\n{stdout}\n{stderr}") from exc
            result = subprocess.CompletedProcess(command, child.returncode, stdout, stderr)
            print(result.stdout)
            print(result.stderr)
            if result.returncode:
                if "REPLAY_PREFLIGHT_BLOCKED:" in result.stderr:
                    exact = next(line for line in result.stderr.splitlines()
                                 if line.startswith("RuntimeError: REPLAY_PREFLIGHT_BLOCKED:"))
                    pytest.skip(f"BLOCKED before additional replay: {exact}")
                blocker = "config_layer.model_resolver.ModelResolveError: artifact required but missing for feature_cluster_similarity"
                if blocker in result.stderr:
                    exact = next(line for line in result.stderr.splitlines() if blocker in line)
                    pytest.skip(f"BLOCKED before real replay: {exact}")
                raise RuntimeError(f"BLOCKED: real replay start={start} exit {result.returncode}\n{result.stdout}\n{result.stderr}")
            payload = json.loads((output / "captured.json").read_text(encoding="utf-8"))
            attempts.append({"start": start, "limit": limit, "captured": len(payload["calls"])})
            print("REPLAY ATTEMPTS:", attempts)
            if payload["calls"]:
                payload["attempts"] = attempts
                cache[key] = payload
                break
        if key not in cache:
            raise RuntimeError(f"BLOCKED: zero real compute calls after three attempts: {attempts}")
        request.config._review_replay_cache = cache
    payload = cache[key]
    if not payload["calls"]:
        raise RuntimeError("BLOCKED: real runner never called StrategyOrchestrator.compute")
    if not all(call["original_called"] for call in payload["calls"]):
        raise RuntimeError("Invalid replay evidence: a captured call did not invoke original compute")
    print("REPLAY EVIDENCE:", {key: value for key, value in payload.items() if key != "calls"})
    first = payload["calls"][0]
    print(f"CAPTURED={len(payload['calls'])}; FIRST ATR_PRICE={first['atr_price']}; ATR_ABS={first['atr_abs']}; TIMESTAMP={first['timestamp']}")
    return payload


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

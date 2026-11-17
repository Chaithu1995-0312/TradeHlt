"""SB-03 / Wave 2a: StrategyBarObserver — one STRATEGY computation per closed bar.

The guarantee is deliberately narrow (see the module docstring): it dedupes strategy computation, not
the caller's other per-bar state. The hook tests below separate the two layers on purpose.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from config_layer.crt_engine_v2 import Candle                            # noqa: E402
from config_layer.strict_config import ConfigKeyMissingError             # noqa: E402
from inout.live_rail.types import ClockBasis, ClosedBar, VenueName       # noqa: E402
from strategies.bar_observer import StrategyBarObserver                  # noqa: E402


class _Orch:
    def __init__(self, fail_on=None):
        self.calls, self.fail_on = [], fail_on

    def compute(self, features, candle):
        self.calls.append(candle["timestamp"])
        if candle["timestamp"] == self.fail_on:
            raise RuntimeError("strategy blew up")
        return ("result", candle["timestamp"])


def _build(ts):
    return lambda: ({"f": 1}, {"timestamp": ts})


# ── the observer on its own ──────────────────────────────────────────────────

def test_first_request_computes_and_a_repeat_is_cached_without_building():
    orch = _Orch()
    obs = StrategyBarObserver(orch, instrument="XAUUSD", timeframe="M15")
    first = obs.observe(1, _build(1))
    built = []
    again = obs.observe(1, lambda: built.append(1) or ({}, {"timestamp": 1}))
    assert again is first and orch.calls == [1] and built == []
    assert (obs.advances, obs.duplicates) == (1, 1)


def test_one_advance_per_bar_in_order():
    orch = _Orch()
    obs = StrategyBarObserver(orch, instrument="XAUUSD", timeframe="M15")
    for ts in (1, 2, 3, 3, 2):                      # a duplicate and a late repeat of a cached bar
        obs.observe(ts, _build(ts))
    assert orch.calls == [1, 2, 3] and (obs.advances, obs.duplicates) == (3, 2)


def test_a_failure_is_cached_and_never_advances_state_twice():
    orch = _Orch(fail_on=2)
    obs = StrategyBarObserver(orch, instrument="XAUUSD", timeframe="M15")
    obs.observe(1, _build(1))
    with pytest.raises(RuntimeError):
        obs.observe(2, _build(2))
    with pytest.raises(RuntimeError):
        obs.observe(2, _build(2))
    assert orch.calls == [1, 2]


def test_a_bar_older_than_the_last_observed_is_refused_but_a_cached_one_is_served():
    obs = StrategyBarObserver(_Orch(), instrument="XAUUSD", timeframe="M15", keep=2)
    for ts in (1, 2, 3):
        obs.observe(ts, _build(ts))
    assert obs.observe(3, _build(3)) == ("result", 3)       # cached
    with pytest.raises(ValueError, match="older than the last observed"):
        obs.observe(1, _build(1))                            # evicted AND older


def test_keep_must_retain_the_last_bar():
    with pytest.raises(ValueError):
        StrategyBarObserver(_Orch(), instrument="X", timeframe="M15", keep=0)


# ── live hook: the two layers a duplicate request crosses ────────────────────

def _bar(i, seed=7):
    rng = np.random.default_rng(seed + i)
    close = 2000.0 + float(np.cumsum(rng.normal(0.0, 0.4, i + 1))[-1])
    open_ = close - float(rng.normal(0.0, 0.2))
    high = max(close + abs(float(rng.normal(0.0, 0.3))), open_, close)
    low = min(close - abs(float(rng.normal(0.0, 0.3))), open_, close)
    ts = datetime(2026, 1, 2, 1, 0, tzinfo=timezone.utc) + timedelta(minutes=15 * i)
    candle = Candle(timestamp=ts, open=open_, high=high, low=low, close=close,
                    volume=float(100 + i), index=i)
    return ClosedBar(candle=candle, extras={}, symbol="XAUUSD", clock_basis=ClockBasis.BROKER_LOCAL,
                     venue=VenueName.TICKDB, n_ticks=1, period_start=ts, period_end=ts + timedelta(minutes=15))


PORTFOLIO = {"account_balance": 10_000.0, "total_open_risk_pct": 0.0, "trades_today": 0,
             "daily_loss_pct": 0.0, "open_positions": 0, "positions": {}}


@pytest.fixture
def hook_run(monkeypatch):
    """A real HookedLiveEngine + feeder, with every orchestrator compute recorded by bar timestamp."""
    from engines.live_engine import LiveEngineConfig
    from runtime import live_engine_hook as hook
    from runtime.live_rail_feeder import LiveRailFeeder
    from strategies import strategy_orchestrator as so

    calls = []
    original = so.StrategyOrchestrator.compute

    def record(self, features, candle):
        calls.append(str(candle["timestamp"]))
        return original(self, features, candle)

    monkeypatch.setattr(so.StrategyOrchestrator, "compute", record)
    monkeypatch.setattr(hook, "_orch_observer", None)        # no cache inherited from another test
    hook._load_engine_config()
    feeder = LiveRailFeeder(symbol="XAUUSD", timeframe="M15")
    engine = hook.HookedLiveEngine(LiveEngineConfig(enabled=False))

    def process(bar):
        trade_data = feeder.as_trade_data(bar, PORTFOLIO)
        try:
            engine.process(dict(trade_data), None, None, candle_idx=int(bar.candle.index), timeframe="M15")
        except ConfigKeyMissingError:
            # A LATER stage (planner config in this fixture) may refuse; the strategy observation
            # under test happens before it. Any other exception type is a real failure.
            pass

    return hook, feeder, process, calls


def test_duplicate_hook_request_dedupes_strategy_computation_but_not_featurestore(hook_run):
    """The observer cache stops a second STRATEGY computation; the same duplicate request still builds
    and appends a second FeatureStore frame first (FeatureStore.process has no dedupe guard). No
    whole-pipeline idempotence is claimed."""
    hook, feeder, process, calls = hook_run
    last = None
    for i in range(feeder.warmup_rows + 1):
        last = _bar(i)
        feeder.push(last)
    frames_before = len(hook._feature_store._history)
    process(last)
    process(last)                                            # the duplicate request
    assert calls == [str(last.candle.timestamp)]             # strategies computed once
    assert len(hook._feature_store._history) - frames_before == 2   # FeatureStore saw both


def test_fixture_parity_every_supplied_bar_is_observed_once_in_order(hook_run):
    """CONTROLLED-FIXTURE parity: when every bar is supplied to the live hook, strategy observation
    is one computation per bar, in bar order. This is NOT evidence that the live rail delivers every
    bar (LiveRailOrchestrator returns before hook.process on preflight reject, a pending settlement
    audit, or a feeder that is not ready) — that coverage stays OPEN (SB-03, 2d)."""
    hook, feeder, process, calls = hook_run
    bars = [_bar(i) for i in range(feeder.warmup_rows + 4)]
    for bar in bars[:feeder.warmup_rows]:
        feeder.push(bar)
    supplied = []
    for bar in bars[feeder.warmup_rows:]:
        feeder.push(bar)
        process(bar)
        supplied.append(str(bar.candle.timestamp))
    assert calls == supplied and len(set(calls)) == len(calls) == 4

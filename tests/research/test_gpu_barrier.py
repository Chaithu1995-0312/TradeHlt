"""Declared before execution: float64 absolute tolerance 1e-8, relative zero.

SEM-017 port source proof (11 fields, read alongside barrier.py):
formula: stop-first production / target-first optimistic; same weighted exits;
source_inputs: OHLC, absolute SL/TP1/TP2 and explicit costs;
lookback: none; warmup: none; timing: future starts observation+1;
units: price, R, bars; normalization: none;
encoding: canonical OracleOutcome and BarrierBatch;
missing_value_policy: finite inputs, explicit eligibility and unavailable entry;
edge_cases: TP1 transition excludes same-bar trail, partial zero, censoring,
gap/slip, ambiguity delegates canonical branch walker;
causal_availability: entry close/next open, no future geometry inferred.
The assertions below compare every outcome field as well as status and costs.
"""
from dataclasses import asdict
import importlib
from pathlib import Path
import numpy as np
import pytest
from execution.primitives.costs import CostModel, ComponentCostModel
from execution.primitives.forward_walk import AdverseFill
from research.trade_trace import BarrierSpec, barrier_reference
from research.gpu import barrier_backend, get_backend

ATOL = 1e-8
ROOT = Path(__file__).resolve().parents[2]


def fixture(x, specs, horizon=8):
    obs = np.arange(len(x), dtype=int)
    levels = np.empty((len(specs), len(x), 2, 3))
    for p, s in enumerate(specs):
        entry = x[:, 3] if s.entry_mode == "signal_close" else np.r_[x[1:, 0], x[-1, 3]]
        levels[p, :, 0] = entry[:, None] + np.array([-5., 5., 10.])
        levels[p, :, 1] = entry[:, None] + np.array([5., -5., -10.])
    return dict(ohlc=x, specs=specs, levels=levels,
                horizon_ends=np.tile(obs + horizon, (len(specs), 1)),
                registered_geometry_ids={"SEM-017"}, cost_model=CostModel(round_trip_bps=2),
                nights_held=np.zeros(levels.shape[:3], dtype=int))


def spec(**kw):
    d = dict(candidate_id="fixed", geometry_id="SEM-017", entry_mode="signal_close",
             horizon_clock="bars", partial_fraction=.5, trail_fraction=.5,
             tie_break="production", runner_stop_pricing="ledger_blend", timeout_pricing="mark_to_close")
    d.update(kw)
    return BarrierSpec(**d)


def compare(expected, actual):
    assert actual.specification_json == expected.specification_json
    for name in ("status", "entry_indices", "horizon_end_indices", "observation_indices"):
        np.testing.assert_array_equal(getattr(actual, name), getattr(expected, name))
    np.testing.assert_allclose(actual.rr_net, expected.rr_net, atol=ATOL, rtol=0, equal_nan=True)
    count, maximum = 0, 0.
    for a, b in zip(expected.outcomes.flat, actual.outcomes.flat):
        if a is None:
            assert b is None
            continue
        count += 1
        for key, value in asdict(a).items():
            got = getattr(b, key)
            if isinstance(value, float):
                difference = abs(got - value)
                maximum = max(maximum, difference)
                assert difference <= ATOL, (key, got, value)
            else:
                assert got == value, (key, got, value)
    return count, maximum


@pytest.mark.parametrize("backend", ["numpy", "torch"])
@pytest.mark.parametrize("tie", ["production", "optimistic", "observable_only"])
@pytest.mark.parametrize("partial,trail", [(0., None), (.5, .5), (1., 0.)])
@pytest.mark.parametrize("mode", ["signal_close", "next_open"])
@pytest.mark.parametrize("pricing", ["ledger_blend", "engine_pnl"])
def test_synthetic_parity(backend, tie, partial, trail, mode, pricing):
    rng = np.random.default_rng(856)
    close = 100 + rng.normal(size=64).cumsum()
    op = np.r_[100., close[:-1]]
    x = np.column_stack((op, np.maximum(op, close) + rng.uniform(0, 12, 64),
                         np.minimum(op, close) - rng.uniform(0, 12, 64), close))
    kw = fixture(x, [spec(tie_break=tie, partial_fraction=partial, trail_fraction=trail,
                          entry_mode=mode, runner_stop_pricing=pricing)])
    kw["adverse_fill"] = AdverseFill(stop_slippage=.2)
    a, b = barrier_reference(**kw), barrier_backend(**kw, backend=backend, device="cpu")
    count, maximum = compare(a, b)
    print("SYNTHETIC_PARITY", backend, count, "outcomes", "max_abs_difference", maximum, "atol", ATOL)


def test_cpu_fallback_and_optional_cupy(monkeypatch):
    import torch
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert get_backend("torch").device == "cpu"
    with pytest.raises(RuntimeError, match="unavailable"):
        get_backend("torch", "cuda")
    original = importlib.import_module
    def absent(name):
        if name == "cupy":
            raise ModuleNotFoundError("cupy intentionally absent")
        return original(name)
    monkeypatch.setattr(importlib, "import_module", absent)
    with pytest.raises(ModuleNotFoundError, match="cupy"):
        get_backend("cupy")
    assert get_backend("numpy").device == "cpu"


@pytest.mark.measurement
def test_xauusd_torch_parity():
    from runtime.backtest_v2 import CandleLoader
    loader = CandleLoader(str(ROOT / "data/mt5/XAUUSD_M15.csv"), "XAUUSD")
    candles = []
    for i, b in enumerate(loader.stream()):
        if str(b.timestamp) >= "2024-12-01":
            break
        if i >= 8624:
            candles.append(b)
    assert candles
    print("REAL_SOURCE", loader.filepath, "rows", len(candles), "corpus_sha256", loader.corpus.sha256)
    x = np.array([[b.open, b.high, b.low, b.close] for b in candles])
    specs = [spec(candidate_id="close"), spec(candidate_id="open", entry_mode="next_open"),
             spec(candidate_id="optimistic", tie_break="optimistic"),
             spec(candidate_id="observable", tie_break="observable_only")]
    kw = fixture(x, specs, horizon=32)
    count, maximum = compare(barrier_reference(**kw), barrier_backend(**kw, backend="torch", device="cpu"))
    print("XAUUSD_PARITY", count, "outcomes", "max_abs_difference", maximum, "atol", ATOL,
          "BTCUSD=DEFERRED; observable_only=canonical_CPU")

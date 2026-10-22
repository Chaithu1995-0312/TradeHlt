"""Isolated behavioral probes; run with --confcutdir=tests/flow_review.

Only the four sizing helpers are stubbed. Logging is disabled to keep test
execution from writing outside the authorized review directories.
"""
import logging

import pytest

logging.disable(logging.CRITICAL)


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

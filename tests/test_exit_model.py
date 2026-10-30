"""
test_exit_model.py — [trust-layer F2] governed intrabar exit model + dual-bound band.

Run: python -m pytest tests/test_exit_model.py -q
"""
from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from types import SimpleNamespace

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config_layer.config_builder import ConfigBuilder  # noqa: F401
from tests.helpers.crt_config import crt_config_for_test
from config_layer.crt_engine_v2 import CRTEngine, Direction
from runtime.exit_model_band import _band_from_models
from tests.helpers.crt_config import crt_engine_for_test, execution_engine_for_test, reset_logic_for_test  # noqa: F401


def _cfg(exit_model: str = "intrabar_touch"):
    base = crt_config_for_test()
    return dataclasses.replace(base, exit_model=exit_model)


# ── intrabar trigger fires on a wick the close does not cross ────────────────
def test_intrabar_trigger_sl_on_wick():
    # LONG: SL=99. Bar low 98.5 touches SL intrabar, but close 100 does NOT cross it.
    trade = SimpleNamespace(direction=Direction.LONG, sl_price=99.0,
                            tp1_price=105.0, tp2_price=110.0, status="OPEN")
    candle = SimpleNamespace(high=101.0, low=98.5, close=100.0)
    # Intrabar model exits at the SL level; close-only (candle.close=100) would not.
    assert crt_engine_for_test(_cfg())._intrabar_trigger_price(trade, candle)  # instance method since TP2-final (2026-10-29) == 99.0


def test_intrabar_trigger_no_touch_returns_close():
    trade = SimpleNamespace(direction=Direction.LONG, sl_price=95.0,
                            tp1_price=110.0, tp2_price=120.0, status="OPEN")
    candle = SimpleNamespace(high=101.0, low=99.0, close=100.0)  # nothing touched
    assert crt_engine_for_test(_cfg())._intrabar_trigger_price(trade, candle)  # instance method since TP2-final (2026-10-29) == 100.0


# ── exit-model resolution precedence: arg > env > config > default ───────────
def test_exit_model_default_is_intrabar(monkeypatch):
    monkeypatch.delenv("TRUST_INTRABAR_TOUCH", raising=False)
    assert crt_engine_for_test(_cfg("intrabar_touch"))._intrabar_exits is True


def test_exit_model_config_close_only(monkeypatch):
    monkeypatch.delenv("TRUST_INTRABAR_TOUCH", raising=False)
    assert crt_engine_for_test(_cfg("close_only"))._intrabar_exits is False


def test_exit_model_explicit_arg_wins(monkeypatch):
    monkeypatch.setenv("TRUST_INTRABAR_TOUCH", "0")
    # explicit arg beats env and config
    assert crt_engine_for_test(_cfg("close_only"), intrabar_exits=True)._intrabar_exits is True


def test_exit_model_env_overrides_config(monkeypatch):
    monkeypatch.setenv("TRUST_INTRABAR_TOUCH", "0")
    assert crt_engine_for_test(_cfg("intrabar_touch"))._intrabar_exits is False
    monkeypatch.setenv("TRUST_INTRABAR_TOUCH", "1")
    assert crt_engine_for_test(_cfg("close_only"))._intrabar_exits is True


# ── CH-measurement-basis-declaration: intrabar_exits public property ────────
# TradeJournal reads .intrabar_exits (not the private attribute) to resolve
# which tie_break it declares — this is the read-only surface it depends on.
def test_intrabar_exits_property_mirrors_private_attribute(monkeypatch):
    monkeypatch.delenv("TRUST_INTRABAR_TOUCH", raising=False)
    engine = crt_engine_for_test(_cfg("intrabar_touch"))
    assert engine.intrabar_exits is True
    assert engine.intrabar_exits == engine._intrabar_exits


def test_intrabar_exits_property_reflects_close_only(monkeypatch):
    monkeypatch.delenv("TRUST_INTRABAR_TOUCH", raising=False)
    engine = crt_engine_for_test(_cfg("close_only"))
    assert engine.intrabar_exits is False


def test_intrabar_exits_property_is_read_only():
    engine = crt_engine_for_test(_cfg("intrabar_touch"))
    with __import__("pytest").raises(AttributeError):
        engine.intrabar_exits = False


# ── dual-bound band: structure + guarded inflation_ratio ─────────────────────
def _m(pf: float) -> dict:
    return {"pf": pf, "expectancy": 0.1, "win_rate": 0.5,
            "trade_count": 10, "max_drawdown": 0.1, "total_return": 0.05}


def test_band_full_metric_set_and_ratio():
    b = _band_from_models(_m(0.94), _m(0.46), "BNBUSDT")
    assert b["inflation_ratio"] == round(0.94 / 0.46, 4)
    assert b["inflation_ratio"] >= 1.0
    assert b["exit_model_governing"] == "intrabar_touch"
    for key in ("pf", "expectancy", "win_rate", "trade_count",
                "max_drawdown", "total_return"):
        assert f"{key}_close_only" in b and f"{key}_intrabar" in b


def test_band_inflation_ratio_guard_intrabar_zero():
    b = _band_from_models(_m(0.94), _m(0.0), "X")
    assert b["inflation_ratio"] is None
    assert b["note"] == "intrabar PF zero"


def test_band_inflation_ratio_guard_both_zero():
    b = _band_from_models(_m(0.0), _m(0.0), "X")
    assert b["inflation_ratio"] is None
    assert b["note"] == "both PF zero"

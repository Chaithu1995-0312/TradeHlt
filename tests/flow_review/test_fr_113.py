"""FR-113: supplied same-day counters must reach the real risk wrapper."""
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from test_fr_103 import sandbox


def hook_case(tmp_path, monkeypatch):
    """Stub scoring/planning, retain process orchestration, reset and risk wrapper."""
    h = sandbox(tmp_path, monkeypatch)
    import config_layer.execution_planner as planner_mod
    data = dict(symbol="XAUUSD", timestamp=datetime(2026, 10, 24, tzinfo=timezone.utc),
                open=100.0, high=102.0, low=98.0, close=100.0, volume=1.0,
                # schema 13.0: atr = price units, atr_relative = ATR/close (F-135)
                atr=1.0, atr_relative=0.01, body_ratio=0.5, retest_depth=0.2, disp_strength=2.0,
                candles_since_sweep=1, sweep_detected=False, double_sweep=False,
                account_balance=10000.0, total_open_risk_pct=0.0, trades_today=7,
                daily_loss_pct=2.5, open_positions=0, positions={})
    monkeypatch.setattr(h.LiveEngine, "process", lambda *a, **kw: {})
    monkeypatch.setattr(h, "_build_engine_input", lambda td: dict(td))
    monkeypatch.setattr(h, "_STORE_AVAILABLE", False)
    monkeypatch.setattr(h, "_MONITOR_AVAILABLE", False)
    monkeypatch.setattr(h, "_get_regime_classifier", lambda: None)
    monkeypatch.setattr(h, "_regime_classifier", None)
    monkeypatch.setattr(h, "_get_orchestrator", lambda *a, **kw: None)
    monkeypatch.setattr(h, "_get_kill_switch", lambda: NS(is_tripped=lambda: True, trip_reason=lambda: "test"))
    cfg = dict(execution_planner={"live_sl_anchor": "current_bar",
                                 "precision_default": 2, "precision_overrides": {}},
               gate_intelligence={"gate_vol_atr_basis": "absolute"},
               crt_engine={"sl_atr_buffer": 0.2, "tp1_atr_multiplier_breakout": 1.5,
                           "tp2_atr_multiplier": 2.0},
               ultron_risk_gate={"regime_factors": {"neutral": 1.0}}, debug_mode=False)
    monkeypatch.setattr(h, "_load_engine_config", lambda: cfg)
    monkeypatch.setattr(planner_mod, "planner_config_from_production", lambda *a: cfg["execution_planner"])
    monkeypatch.setattr(h, "EngineRunner", lambda config: NS(run=lambda *a: {"final_score": 0.9}))
    plan = dict(decision="execute", trade_intent="BREAKOUT", direction=1,
                entry_price=100.0, symbol="XAUUSD", execution_id="tiny")
    monkeypatch.setattr(h, "ExecutionPlannerV1_2", lambda config: NS(plan=lambda *a: dict(plan)))
    monkeypatch.setattr(h.AccountRules, "from_capital_management",
                        lambda *a, **kw: NS(max_sl_fraction_of_capital=0.01, max_sl_inr=100.0, account_id="tiny"))
    # TP2 is the final target in every config: the hook strict-reads this key as False (user 2026-10-29).
    monkeypatch.setattr(h, "get_prod_section", lambda section: (
        {"partial_tp_breakeven_enabled": False} if section == "execution_planner" else {}))
    monkeypatch.setattr(h, "instrument_spec", lambda *a, **kw: dict(contract_size=1.0, lot_step=0.01, lot_min=0.01, lot_max=5.0))
    monkeypatch.setattr(h, "size_trade_lots", lambda *a: (0.1, "ok"))
    monkeypatch.setattr(h, "_daily_reset_tracker", h._DailyResetTracker())
    seen = []
    def evaluate(plan, state):
        seen.append(dict(state))
        return dict(decision="approve", final_position_size=0.1, allowed_risk_pct=1.0)
    gate = NS(evaluate=evaluate)
    engine = object.__new__(h.HookedLiveEngine)
    engine._ultron_gate = gate
    engine._hook_submit_orders = False
    monkeypatch.setenv("COLLECTOR_ZONEGATE_SCORE_KEY", "zone")
    lines = []
    monkeypatch.setattr(h.collector, "_log", NS(info=lines.append))
    return engine, data, seen, lines


def test_hook_passes_same_day_counters_to_ultron(tmp_path, monkeypatch):
    engine, data, seen, lines = hook_case(tmp_path, monkeypatch)
    engine.process(data, None, None)
    assert len(seen) == 1
    assert (seen[0]["trades_today"], seen[0]["daily_loss_pct"]) == (7, 2.5), "Ultron received erased counters"

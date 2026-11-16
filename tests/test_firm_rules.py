"""FundedNext rules on account C (target_state_equation.md Card 0 and C8d), checked against
hand-computed values. No market data; the firm's day boundary is the fx_metals calendar
(17:00 New York = 21:00 UTC in northern summer, 22:00 UTC in winter)."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from config_layer.strict_config import ConfigKeyMissingError
from core.firm_rules import (
    REASON_DAILY, REASON_NO_AUTOMATION, REASON_OVERALL, REASON_PASSED, REASON_PERIOD,
    FirmRules, admission, replay_trials, trial_status,
)

FIRM = {"firm": "FundedNext", "program": "Free Trial", "initial_balance_usd": 6000, "profit_target_usd": 300,
        "daily_loss_limit_usd": 300, "max_loss_usd": 600, "max_loss_buffer_usd": 90, "min_trading_days": 3,
        "period_calendar_days": 14, "day_calendar": "fx_metals", "automated_orders_allowed": False}
CAP, STOP = 270.0, 90.0
T = datetime.fromisoformat


def firm(**over):
    return FirmRules.from_account({"firm_rules": {**FIRM, **over}}, account_id="C", consumer="test")


# ── reading the rules ────────────────────────────────────────────────────────────────────────

def test_an_account_without_firm_rules_has_none():
    assert FirmRules.from_account({"label": "B"}, account_id="B", consumer="test") is None


def test_firm_rules_are_strict():
    with pytest.raises(ConfigKeyMissingError):
        FirmRules.from_account({"firm_rules": {k: v for k, v in FIRM.items() if k != "max_loss_usd"}},
                               account_id="C", consumer="test")
    with pytest.raises(ValueError, match="unknown"):
        firm(trailing=True)
    with pytest.raises(KeyError):
        firm(day_calendar="no_such_calendar")


def test_account_settings_are_checked_against_the_firm():
    f = firm()
    assert f.check_account(capital_inr=504000, usd_inr_rate=84, own_daily_cap_usd=270, stop_budget_usd=90) == []
    problems = f.check_account(capital_inr=504000, usd_inr_rate=84, own_daily_cap_usd=331.2, stop_budget_usd=90)
    assert problems and "daily" in problems[0]   # a 5.52% day would pass the firm's $300


# ── the firm's day ───────────────────────────────────────────────────────────────────────────

def test_the_firm_day_turns_at_17_00_new_york_not_utc_midnight():
    f = firm()
    assert f.day(T("2026-07-10 20:59")).isoformat() == "2026-07-10"   # 16:59 New York (EDT)
    assert f.day(T("2026-07-10 21:00")).isoformat() == "2026-07-11"   # 17:00 New York
    assert f.day(T("2026-11-10 21:59")).isoformat() == "2026-11-10"   # 16:59 New York (EST)
    assert f.day(T("2026-11-10 22:00")).isoformat() == "2026-11-11"


# ── C8d.1 / C8d.2 admission ───────────────────────────────────────────────────────────────────

def test_c8d1_refuses_when_one_more_stop_would_pass_the_own_daily_cap():
    f = firm()
    two_stops = [(T("2026-07-10 08:00"), T("2026-07-10 09:00"), -90.0), (T("2026-07-10 10:00"), T("2026-07-10 11:00"), -90.0)]
    ok, m = admission(f, now=T("2026-07-10 12:00"), trades=two_stops, floating_usd=0.0, stop_budget_usd=STOP, own_daily_cap_usd=CAP)
    assert ok is None and m["worst_day_after_stop_usd"] == -270.0          # exactly at the cap: admitted
    three = two_stops + [(T("2026-07-10 12:00"), T("2026-07-10 13:00"), -1.0)]
    reason, m = admission(f, now=T("2026-07-10 14:00"), trades=three, floating_usd=0.0, stop_budget_usd=STOP, own_daily_cap_usd=CAP)
    assert reason == REASON_DAILY and m["worst_day_after_stop_usd"] == -271.0


def test_c8d1_counts_the_days_net_so_a_win_earlier_that_day_makes_room():
    f = firm()
    day = [(T("2026-07-10 08:00"), T("2026-07-10 09:00"), 175.0), (T("2026-07-10 10:00"), T("2026-07-10 11:00"), -90.0),
           (T("2026-07-10 12:00"), T("2026-07-10 13:00"), -90.0), (T("2026-07-10 13:00"), T("2026-07-10 14:00"), -90.0)]
    reason, m = admission(f, now=T("2026-07-10 15:00"), trades=day, floating_usd=0.0, stop_budget_usd=STOP, own_daily_cap_usd=CAP)
    assert reason is None and m["closed_today_usd"] == -95.0


def test_c8d1_losses_before_the_17_00_new_york_turn_belong_to_the_previous_day():
    f = firm()
    late = [(T("2026-07-10 18:00"), T("2026-07-10 20:30"), -90.0)] * 3       # all on firm day 07-10
    reason, _ = admission(f, now=T("2026-07-10 21:15"), trades=late, floating_usd=0.0, stop_budget_usd=STOP, own_daily_cap_usd=CAP)
    assert reason is None                                                    # 21:15 UTC is firm day 07-11


def test_c8d2_keeps_one_stop_of_room_above_the_overall_limit():
    f = firm()
    losses = [(T(f"2026-07-{d:02d} 08:00"), T(f"2026-07-{d:02d} 09:00"), -85.0) for d in range(6, 12)]   # -510
    reason, m = admission(f, now=T("2026-07-13 08:00"), trades=losses, floating_usd=0.0, stop_budget_usd=STOP, own_daily_cap_usd=CAP)
    assert m["equity_usd"] == 5490.0 and m["equity_after_stop_usd"] == 5400.0 and m["max_loss_floor_usd"] == 5490.0
    assert reason == REASON_OVERALL


# ── C8d.3 / C8d.4 one trial ───────────────────────────────────────────────────────────────────

def test_c8d3_target_needs_three_trading_days():
    f = firm()
    two_days = [(T("2026-07-06 08:00"), T("2026-07-06 10:00"), 175.0), (T("2026-07-07 08:00"), T("2026-07-07 10:00"), 175.0)]
    assert trial_status(f, now=T("2026-07-07 11:00"), trades=two_days) is None          # $350 but 2 days
    third = two_days + [(T("2026-07-08 08:00"), T("2026-07-08 10:00"), -90.0)]
    assert trial_status(f, now=T("2026-07-08 11:00"), trades=third) is None             # 3 days, $260
    fourth = third + [(T("2026-07-08 12:00"), T("2026-07-08 13:00"), 175.0)]
    assert trial_status(f, now=T("2026-07-08 14:00"), trades=fourth) == REASON_PASSED  # 3 days, $435


def test_c8d4_period_ends_14_calendar_days_after_the_first_trade():
    f = firm()
    first = [(T("2026-07-06 08:00"), T("2026-07-06 10:00"), -90.0)]
    assert trial_status(f, now=T("2026-07-20 07:59"), trades=first) is None
    assert trial_status(f, now=T("2026-07-20 08:00"), trades=first) == REASON_PERIOD


def test_replay_runs_each_trial_to_pass_breach_or_timeout():
    f = firm()
    wins = [(T(f"2026-07-{d:02d} 08:00"), T(f"2026-07-{d:02d} 10:00"), 175.0) for d in (6, 7, 8)]
    out = replay_trials(f, wins, own_daily_cap_usd=CAP, stop_budget_usd=STOP)
    assert out["outcomes"][0]["result"] == "PASS" and out["outcomes"][0]["trades"] == 3
    assert out["outcomes"][1]["result"] == "TIMEOUT"           # two wins left, two days: never 3 days


# ── wiring ────────────────────────────────────────────────────────────────────────────────────

def _journal(closed):
    rec = lambda o, c, usd: SimpleNamespace(opened_at=T(o), closed_at=T(c), pnl_inr_pre_tax=usd * 84.0)
    return SimpleNamespace(
        account_limits={"capital_inr": 504000.0, "max_daily_loss_pct": 4.5, "max_portfolio_risk_pct": 1.5,
                        "trade_risk_pct": 1.5, "next_trade_loss_lookahead": False, "usd_inr_rate": 84.0},
        closed=[rec(*c) for c in closed], firm_rules=firm())


def test_research_route_applies_the_daily_gate_on_the_firm_day():
    from research.strategy_execution import account_gate
    # Two stops and a $1 loss before 17:00 New York (21:00 UTC): the UTC-day Check 4 sees 2.8% only,
    # the firm day sees -$181, so one more $90 stop would pass the $270 cap.
    j = _journal([("2026-07-10 08:00", "2026-07-10 09:00", -90.0), ("2026-07-10 10:00", "2026-07-10 11:00", -90.0),
                  ("2026-07-10 12:00", "2026-07-10 13:00", -1.0)])
    reason, measured = account_gate(j, timestamp=T("2026-07-10 14:00"), open_positions=0)
    assert reason == REASON_DAILY and measured["firm"]["worst_day_after_stop_usd"] == pytest.approx(-271.0)


def test_research_route_does_not_apply_the_overall_limit_across_trials():
    from research.strategy_execution import account_gate
    j = _journal([(f"2026-07-{d:02d} 08:00", f"2026-07-{d:02d} 09:00", -85.0) for d in range(6, 12)])  # -$510
    reason, measured = account_gate(j, timestamp=T("2026-07-13 08:00"), open_positions=0)
    assert reason is None and measured["firm"]["equity_after_stop_usd"] == pytest.approx(5400.0)


def test_mt5_bridge_refuses_new_orders_when_the_firm_forbids_automation(monkeypatch):
    from live import mt5_bridge as mb
    assert REASON_NO_AUTOMATION
    bridge = mb.MT5Bridge(enabled=True, dry_run=True, refuse_new_orders_reason=f"{REASON_NO_AUTOMATION}: FundedNext Free Trial")
    assert bridge.send_order("XAUUSD", "BUY", 0.1, 4000.0, 4100.0) is None


def test_the_firm_version_declares_the_rules_and_nothing_else_changes():
    root = Path(__file__).resolve().parents[1] / "configs/production"
    new = json.loads((root / "v2_htfcrt_throughput_tau55_sess59_wick_firm_2026_11.json").read_bytes())
    old = json.loads((root / "v2_htfcrt_throughput_tau55_sess59_wick_2026_11.json").read_bytes())
    f = FirmRules.from_capital_management(new["capital_management"], consumer="test")
    assert f is not None and f.daily_loss_limit_usd == 300 and f.max_loss_usd == 600 and not f.automated_orders_allowed
    assert FirmRules.from_capital_management(old["capital_management"], consumer="test") is None
    new["capital_management"]["accounts"]["C"].pop("firm_rules")
    for k in ("version", "config_id", "_comment_firm_version"):
        new.pop(k, None); old.pop(k, None)
    assert new == old


# ── C10.2 simulation ──────────────────────────────────────────────────────────────────────────

def test_simulate_pass_is_deterministic_and_respects_the_gates():
    from core.firm_rules import simulate_pass
    kw = dict(win_rate=0.4, win_usd=175.0, loss_usd=95.0, trades_per_day=2, trading_days=10,
              own_daily_cap_usd=CAP, stop_budget_usd=STOP, runs=2000, seed=7)
    a, b = simulate_pass(firm(), **kw), simulate_pass(firm(), **kw)
    assert a == b and sum(a["counts"].values()) == 2000
    # with the own $270 cap and one stop of room above the $600 limit, no trial can breach
    assert a["counts"]["DAILY_BREACH"] == 0 and a["counts"]["OVERALL_BREACH"] == 0


def test_simulate_pass_certain_wins_pass_on_the_third_day():
    from core.firm_rules import simulate_pass
    r = simulate_pass(firm(), win_rate=1.0, win_usd=175.0, loss_usd=95.0, trades_per_day=1, trading_days=10,
                      own_daily_cap_usd=CAP, stop_budget_usd=STOP, runs=10, seed=1)
    assert r["counts"]["PASS"] == 10                              # $350 after day 2, but 3 days needed: day 3
    r = simulate_pass(firm(), win_rate=1.0, win_usd=175.0, loss_usd=95.0, trades_per_day=1, trading_days=2,
                      own_daily_cap_usd=CAP, stop_budget_usd=STOP, runs=10, seed=1)
    assert r["counts"]["TIMEOUT"] == 10                           # only 2 trading days: never passes


# ── one authority for the account's limits; C10.5 goal row; day gate on the engine rail ──────

def _active_config():
    root = Path(__file__).resolve().parents[1] / "configs" / "production"
    return json.loads((root / f"{(root / 'ACTIVE_VERSION').read_text().strip()}.json").read_bytes())


def test_account_limits_usd_is_the_active_account_and_none_without_firm_rules():
    from core.firm_rules import account_limits_usd
    cfg = _active_config()
    # Active account is D since 2026-11-16 (user: "Account D funded next is final").
    lim = account_limits_usd(cfg["capital_management"], cfg["ultron_risk_gate"], consumer="test")
    assert lim["account_id"] == "D" and lim["firm"].program.startswith("Stellar 2-Step")
    assert lim["firm"].profit_target_usd == 480 and lim["firm"].min_trading_days == 5
    assert lim["stop_budget_usd"] == pytest.approx(90.0) and lim["own_daily_cap_usd"] == pytest.approx(270.0)
    # account C stays declared and still resolves to the free trial
    cm_c = {**cfg["capital_management"], "active_account": "C"}
    lim_c = account_limits_usd(cm_c, cfg["ultron_risk_gate"], consumer="test")
    assert lim_c["account_id"] == "C" and lim_c["firm"].program == "Free Trial"
    cm_b = {**cfg["capital_management"], "active_account": "B"}
    assert account_limits_usd(cm_b, cfg["ultron_risk_gate"], consumer="test") is None
    # an own cap above the firm's daily limit stops the run instead of being used
    cm_bad = json.loads(json.dumps(cfg["capital_management"]))
    cm_bad["accounts"]["D"]["max_daily_loss_pct"] = 5.52
    with pytest.raises(ValueError, match="daily"):
        account_limits_usd(cm_bad, cfg["ultron_risk_gate"], consumer="test")


def test_goal_row_states_count_sizes_and_replay_from_the_ledger():
    from core.firm_rules import goal_row
    trades = [(T("2026-07-06 10:00"), T("2026-07-06 12:00"), 150.0),
              (T("2026-07-07 10:00"), T("2026-07-07 11:00"), -88.0),
              (T("2026-07-08 10:00"), T("2026-07-08 12:00"), 150.0),
              (T("2026-07-09 10:00"), T("2026-07-09 12:00"), 150.0)]
    row = goal_row(firm(), trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                   span_start=T("2026-07-06 00:00"), span_end=T("2026-08-03 00:00"))
    assert row["trades_closed"] == 4 and row["span_days"] == 28.0 and row["trades_per_period"] == 2.0
    assert row["trading_days"] == 4 and row["win_rate"] == 0.75 and row["net_usd"] == 362.0
    assert (row["avg_win_usd"], row["avg_loss_usd"]) == (150.0, 88.0)
    assert row["breakeven_win_rate"] == pytest.approx(88 / 238, abs=1e-4)
    # the trial started at the first trade passes on the fourth (3 days and $362); later starts time out
    assert row["replay"]["starts"] == 4 and row["replay"]["full_period"]["PASS"] == 1
    assert row["replay"]["full_period"]["DAILY_BREACH"] == 0 and row["replay"]["pass_share"] == 0.25
    empty = goal_row(firm(), [], own_daily_cap_usd=CAP, stop_budget_usd=STOP, span_start=None, span_end=None)
    assert empty["trades_closed"] == 0 and empty["win_rate"] is None and empty["trades_per_period"] is None
    assert empty["replay"]["pass_share"] is None


def _engine_rail_journal(closed_usd_today):
    from core.firm_rules import account_limits_usd
    from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal
    cfg = _active_config()
    specs, rate = {"XAUUSD": cfg["instrument_specs"]["XAUUSD"]}, cfg["capital_management"]["usd_to_inr_rate"]
    cap = CapitalCurve(504_000.0, 0.015, False, instrument="XAUUSD", instrument_specs=specs, usd_inr_rate=rate)
    j = TradeJournal("XAUUSD", 0.01, SlippageModel(0.0, 42), cap, sl_atr_buffer=0.2, instrument_specs=specs,
                     usd_inr_rate=rate,
                     firm_limits=account_limits_usd(cfg["capital_management"], cfg["ultron_risk_gate"], consumer="test"))
    j.closed = [SimpleNamespace(opened_at=T("2026-03-02 07:00"), closed_at=T("2026-03-02 08:00"),
                                pnl_inr_pre_tax=usd * rate) for usd in closed_usd_today]
    return j


def _open_long(j):
    from config_layer.crt_engine_v2 import Candle, Direction, Trade
    from features.feature_schema import CANONICAL_FEATURES
    t = Trade(id="T1", direction=Direction.LONG, entry_price=2000.0, sl_price=1990.0, tp1_price=2020.0, tp2_price=2020.0)
    c = Candle(timestamp=T("2026-03-02 10:00"), open=2000.0, high=2001.0, low=1999.0, close=2000.0)
    j.on_trade_opened(t, c, 1, 0.5, ["RETEST"], "H1", "LONDON", atr=5.0, spread_half=0.0,
                      feature_vector=[0.0] * len(CANONICAL_FEATURES))


def test_engine_rail_journal_applies_the_firm_day_gate():
    """C8d.1 on the backtest journal: day net minus one $90 stop may not pass the $270 cap."""
    j = _engine_rail_journal([-90.0, -90.0])          # -180 - 90 = -270: exactly at the cap, admitted
    _open_long(j)
    assert j.open_trade is not None and j.rejections == []
    j = _engine_rail_journal([-90.0, -90.0, -1.0])    # -181 - 90 = -271: refused
    _open_long(j)
    assert j.open_trade is None and [r.reason for r in j.rejections] == [REASON_DAILY]
    j = _engine_rail_journal([150.0, -90.0, -90.0, -90.0])   # a win earlier that day raises the room
    _open_long(j)
    assert j.open_trade is not None


def test_engine_rail_journal_without_firm_limits_has_no_day_gate():
    j = _engine_rail_journal([-90.0] * 5)
    j.firm_limits = None
    _open_long(j)
    assert j.open_trade is not None

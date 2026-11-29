"""Defect fixes from the 2026-11-25 backtest edge audit (owner: "Fix defects", 2026-11-26). Synthetic only.

Kernel measurement: C4 open loss counted against firm limits, M4 static drawdown, M6 payout breach share,
M3 calendar-span rates, m1 undefined profit factor, m2 gap-through stop fill.
Research walker (stack contract only): C1 TP2 only, C2 resting stop arm, M2 overnight swap.
Search statistics: M5 clustered test needs CLUSTER_MIN_DAYS days and uses Student's t.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pytest

from core.firm_rules import FirmRules, goal_row, replay_trials

FIRM = {"firm": "FundedNext", "program": "Stellar 2-Step", "initial_balance_usd": 6000, "profit_target_usd": 480,
        "daily_loss_limit_usd": 300, "max_loss_usd": 600, "max_loss_buffer_usd": 90, "min_trading_days": 5,
        "period_calendar_days": 365, "day_calendar": "fx_metals", "automated_orders_allowed": False}
CAP, STOP = 270.0, 90.0
UTC = timezone.utc


def _firm():
    return FirmRules.from_account({"firm_rules": dict(FIRM)}, account_id="D", consumer="test")


def _t(s):
    return datetime.fromisoformat(s)


@pytest.fixture(autouse=True, scope="class")
def _timed(request):
    t0 = time.perf_counter()
    yield
    took = time.perf_counter() - t0
    assert took < 10.0, f"{request.cls.__name__} took {took:.1f}s: mark it slow"


class TestFirmOpenLoss:
    """C4 / M4 / M6 in core.firm_rules."""

    def test_recovered_trade_breaches_on_its_open_loss(self):
        # Closes at -$50, but was -$320 open: the firm counts the open loss -> daily breach.
        trade = (_t("2026-03-03T10:00:00"), _t("2026-03-03T12:00:00"), -50.0, -320.0)
        out = replay_trials(_firm(), [trade], own_daily_cap_usd=CAP, stop_budget_usd=STOP)
        assert out["outcomes"][0]["result"] == "DAILY_BREACH"

    def test_three_value_trade_is_judged_on_its_close(self):
        trade = (_t("2026-03-03T10:00:00"), _t("2026-03-03T12:00:00"), -50.0)
        out = replay_trials(_firm(), [trade], own_daily_cap_usd=CAP, stop_budget_usd=STOP)
        assert out["outcomes"][0]["result"] == "TIMEOUT"

    def test_open_loss_counts_earlier_closed_loss_on_the_open_day(self):
        # Day net -$200 closed, then a trade opened the same day dips -$110 open (closes next day +$40).
        trades = [(_t("2026-03-03T08:00:00"), _t("2026-03-03T09:00:00"), -200.0, -200.0),
                  (_t("2026-03-03T13:00:00"), _t("2026-03-04T13:00:00"), 40.0, -110.0)]
        out = replay_trials(_firm(), trades, own_daily_cap_usd=1000.0, stop_budget_usd=STOP)
        assert out["outcomes"][0]["result"] == "DAILY_BREACH"

    def test_static_drawdown_from_start(self):
        trades = [(_t("2026-03-03T08:00:00"), _t("2026-03-03T09:00:00"), 100.0, -10.0),
                  (_t("2026-03-04T08:00:00"), _t("2026-03-04T09:00:00"), -90.0, -150.0),
                  (_t("2026-03-05T08:00:00"), _t("2026-03-05T09:00:00"), -90.0, -90.0)]
        row = goal_row(_firm(), trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                       span_start=_t("2026-03-01T00:00:00"), span_end=_t("2026-03-31T00:00:00"))
        sd = row["static_drawdown_usd"]
        assert sd["closed"] == 80.0               # 100 - 90 - 90 = -80 from the start
        assert sd["with_open_loss"] == 80.0       # +100 then -150 open = -50; +10 then -90 = -80
        assert "adverse extreme" in row["replay"]["basis"]

    def test_payout_goal_reports_breach_share(self):
        from core.firm_rules import PayoutRules, payout_goal
        pay = PayoutRules(phase_targets_usd=(480.0, 300.0), phase_min_trading_days=(5, 5),
                          reward_share_fraction=0.8, first_reward_after_days=21, then_every_days=14,
                          min_withdrawal_usd=20.0, payout_fee_fraction=0.035)
        firm = FirmRules.from_account({"firm_rules": {**FIRM, "reward_share_fraction": 0.8}},
                                      account_id="D", consumer="test")
        trades = [(_t("2026-03-02T10:00:00"), _t("2026-03-02T11:00:00"), -320.0)]    # one day past -$300
        g = payout_goal(firm, pay, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                        data_end=_t("2026-03-31T00:00:00"))
        assert g["breach_paths"] >= 1 and g["breach_path_share"] > 0
        assert g["min_payout_pass"] is False


class TestKernelLedger:
    """m2 / M3 / m1 in runtime.backtest_v2."""

    @pytest.mark.parametrize("side,open_,fill", [("LONG", 95.0, 95.0), ("LONG", 99.5, 98.0),
                                                 ("SHORT", 105.0, 105.0), ("SHORT", 100.5, 102.0)])
    def test_stop_fills_at_the_worse_of_open_and_stop(self, side, open_, fill):
        from runtime.backtest_v2 import _resolve_exit
        sl = 98.0 if side == "LONG" else 102.0
        t = SimpleNamespace(sl_price=sl, tp1_price=0.0, tp2_price=0.0, direction=SimpleNamespace(value=side))
        candle = SimpleNamespace(open=open_, close=open_)
        assert _resolve_exit("TRADE_STOPPED", t, "OPEN", candle, False, 0.0) == (fill, "STOPPED")

    def test_rates_use_the_calendar_span(self):
        from runtime.backtest_v2 import BacktestMetrics, CapitalCurve, MetricsEngine
        eng = MetricsEngine("TEST", bar_minutes=15)
        cap = CapitalCurve(initial_capital=1000.0, risk_pct=0.01, compounding=True)
        m = BacktestMetrics(instrument="TEST")
        m.approved_trades = 3
        span = 30 * 24 * 60                       # 30 calendar days walked
        eng._roi_block(m, [SimpleNamespace(pnl_rr_net=1.0)], cap, total_candles=1000, span_minutes=span)
        assert m.trades_per_month == pytest.approx(3 / (span / (365 * 24 * 60) * 12), rel=1e-6)
        assert m.distribution["rate_span_basis"] == "calendar"
        assert m.distribution["profit_factor_defined"] is False


class TestStackWalk:
    """C1 / C2 / M2 for the stack contract; the sealed M15 contract keeps its own arm."""

    def test_stack_contract_arm_and_tp2_only(self):
        from research.state_entry.walk import PRIMARY_ARM
        from research.study.stack_walk import STACK_ARM, geometry
        assert STACK_ARM == "sl_first" and PRIMARY_ARM == "close_only"
        assert geometry().partial_fraction == 0.0

    def test_swap_nights_rule(self):
        from execution.primitives.costs import ENTRY_SLIP_PROXY_FROM_STOP, ComponentCostModel
        from features.market_calendar import get_calendar
        from research.state_entry.walk import swap_nights
        cal = get_calendar("fx_metals")
        cm = ComponentCostModel(half_spread=0.0, commission=0.0, entry_slippage=0.0, stop_slippage=0.0,
                                swap_long_per_night=-1.0, swap_short_per_night=-0.5, instrument="XAUUSD",
                                source="test", status="MEASURED", entry_slippage_basis=ENTRY_SLIP_PROXY_FROM_STOP,
                                swap_triple_weekday=2, swap_triple_multiplier=3.0)
        fri, mon = datetime(2026, 3, 6, 15, tzinfo=UTC), datetime(2026, 3, 9, 15, tzinfo=UTC)
        tue, thu = datetime(2026, 3, 3, 15, tzinfo=UTC), datetime(2026, 3, 5, 15, tzinfo=UTC)
        assert swap_nights(cal, cm, fri, mon) == 1.0      # Friday's rollover only
        assert swap_nights(cal, cm, tue, thu) == 4.0      # Tuesday 1 + Wednesday triple 3

    def test_walk_all_charges_swap_with_a_calendar(self):
        from execution.primitives.costs import ENTRY_SLIP_PROXY_FROM_STOP, ComponentCostModel
        from features.market_calendar import get_calendar
        from research.state_entry.extract import Bar, EntryUnit
        from research.state_entry.walk import GEOM_FIXED_ATR, Geometry, walk_all
        start = datetime(2026, 3, 3, 12, tzinfo=UTC)                         # Tuesday
        bars = [Bar(timestamp=start + timedelta(minutes=15 * i), open=100.0, high=100.5, low=99.5,
                    close=100.0, index=i) for i in range(200)]
        unit = EntryUnit(entry_kind="EVERY_BAR", direction="long", entry_row=20, entry_price=100.0,
                         setup_sweep_row=20, sweep_row=20, displacement_row=None, engine_atr=None)
        g = Geometry(sl_atr_buffer=0.2, tp1_mult=1.0, tp2_mult=2.0, fixed_sl_atr_mult=1.0, partial_fraction=0.0)
        cm = ComponentCostModel(half_spread=0.0, commission=0.0, entry_slippage=0.0, stop_slippage=0.0,
                                swap_long_per_night=-1.0, swap_short_per_night=-0.5, instrument="XAUUSD",
                                source="test", status="MEASURED", entry_slippage_basis=ENTRY_SLIP_PROXY_FROM_STOP,
                                swap_triple_weekday=2, swap_triple_multiplier=3.0)
        kw = dict(horizons=(96,), arms=("sl_first",), geometries=(GEOM_FIXED_ATR,))
        plain, _ = walk_all([unit], bars, g, cm, **kw)
        swapped, _ = walk_all([unit], bars, g, cm, calendar=get_calendar("fx_metals"), **kw)
        assert plain[0]["nights"] == 0.0 and swapped[0]["nights"] == 1.0
        risk = abs(plain[0]["entry"] - plain[0]["sl"])
        assert swapped[0]["cost_r"] - plain[0]["cost_r"] == pytest.approx(1.0 / risk)


class TestClusterTest:
    """M5 in research.study.stack_search."""

    def test_too_few_days_is_not_tested(self):
        from research.study import stack_search as ss
        Nd = np.zeros((1, 40), np.float32)
        Nd[0, :5] = 10                                    # 50 entries on 5 days
        Sd = Nd * 0.5
        Sd[0, 0] += 0.1
        _, _, p, G = ss._cluster_test(Nd, Sd, 30)
        assert G[0] == 5 and np.isnan(p[0])

    def test_t_not_normal(self):
        from scipy.stats import t as student_t
        from research.study import stack_search as ss
        rng = np.random.default_rng(1)
        Nd = np.ones((1, 25), np.float32)
        Sd = (rng.normal(0.3, 1.0, 25)).astype(np.float32)[None, :]
        n, mean, p, G = ss._cluster_test(Nd, Sd, 20)
        x = Sd[0].astype(float)
        z = x.mean() / (x.std(ddof=1) / np.sqrt(25))
        assert p[0] == pytest.approx(2 * student_t.sf(abs(z), 24), rel=1e-4)

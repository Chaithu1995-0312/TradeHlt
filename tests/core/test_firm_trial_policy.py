"""Review 2026-12-20 (FN-01/02/03/06/07): firm_legal trial policy and the payout money view on account D.

Synthetic trades only. Each FN test shows the legacy replay result and the firm_legal one on the same ledger,
so the legacy default stays pinned while the new policy is checked.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from config_layer.strict_config import ConfigKeyMissingError
from core.firm_rules import (LEGACY_POLICY, REASON_OVERALL, REASON_STUCK, FirmRules, PayoutRules, TrialPolicy,
                             _admit, _breach, _funded, _rows, payout_goal, replay_trials)

ROOT = Path(__file__).resolve().parents[2]
D_PATH = ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json"
CAP, STOP = 270.0, 90.0
T0 = datetime(2026, 10, 12, 8, 0)          # Monday 08:00 UTC


def _rec():
    return json.loads(D_PATH.read_text(encoding="utf-8"))


def _firm():
    return FirmRules.from_account(_rec(), account_id="D", consumer="test")


def _firm_legal():
    return TrialPolicy.from_account_record(_rec(), "firm_legal", consumer="test")


def day(n, hour=8, minutes=0):
    return T0 + timedelta(days=n, hours=hour - 8, minutes=minutes)


# ── policy record ─────────────────────────────────────────────────────────────────────────────

def test_legacy_record_policy_equals_the_code_default():
    rec_legacy = TrialPolicy.from_account_record(_rec(), "legacy", consumer="test")
    assert rec_legacy == LEGACY_POLICY


@pytest.mark.parametrize("key", ["target_lock_fillers", "min_risk_usd", "daily_limit_strict"])
def test_trial_policy_keys_are_required(key):
    rec = _rec()
    del rec["trial_policies"]["firm_legal"][key]
    with pytest.raises(ConfigKeyMissingError):
        TrialPolicy.from_account_record(rec, "firm_legal", consumer="test")


def test_trial_policy_rejects_unknown_keys_and_positive_filler_pnl():
    rec = _rec()
    rec["trial_policies"]["firm_legal"]["surprise"] = 1
    with pytest.raises(ValueError):
        TrialPolicy.from_account_record(rec, "firm_legal", consumer="test")
    rec = _rec()
    rec["trial_policies"]["firm_legal"]["filler_pnl_usd"] = 1.0
    with pytest.raises(ValueError):
        TrialPolicy.from_account_record(rec, "firm_legal", consumer="test")


# ── FN-01 target lock with minimum-lot fillers ────────────────────────────────────────────────

def test_fn01_target_on_day_one_is_locked_with_fillers_not_given_back():
    firm = _firm()
    trades = [(day(0), day(0, 12), 500.0)] + [(day(i), day(i, 12), -90.0) for i in (1, 2, 3, 4, 7)]
    legacy = replay_trials(firm, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP)["outcomes"][0]
    assert legacy["result"] == "TIMEOUT" and legacy["net_usd"] == 50.0          # the pass was given back
    legal = replay_trials(firm, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                          policy=_firm_legal())["outcomes"][0]
    assert legal["result"] == "PASS"
    assert legal["trading_days"] == 5 and legal["trades"] == 5                 # 1 real + 4 fillers
    assert legal["net_usd"] == pytest.approx(500.0 - 4 * 0.5)


def test_fn01_fillers_skip_the_weekend():
    firm = _firm()
    friday = day(4, 10)                                                         # Fri 2026-10-16
    trades = [(friday, friday + timedelta(hours=2), 500.0)]
    out = replay_trials(firm, trades, own_daily_cap_usd=CAP, stop_budget_usd=STOP, policy=_firm_legal())
    assert out["outcomes"][0]["result"] == "PASS"
    from core.firm_rules import _trial
    _, taken = _trial(firm, _rows(trades), own_daily_cap_usd=CAP, stop_budget_usd=STOP, policy=_firm_legal())
    filler_days = [firm.day(o) for o, _, _ in taken[1:]]
    assert len(filler_days) == 4 and all(d.weekday() < 5 for d in filler_days)
    assert len(set(filler_days)) == 4


# ── FN-02 size down near the floor, STUCK ─────────────────────────────────────────────────────

def _down(usd):
    """Closed losers on separate days that add up to ``usd`` (each at most a $90 stop)."""
    out, left, i = [], float(usd), 0
    while left > 0:
        x = min(90.0, left)
        out.append((day(i), day(i, 10), -x))
        left -= x
        i += 1
    return out, i


def test_fn02_legacy_refuses_near_the_floor_firm_legal_sizes_down():
    firm = _firm()
    taken, n = _down(530.0)                                                     # $70 of room left
    legacy, _ = _admit(firm, day(n + 1), [(o, c, p) for o, c, p in taken], [STOP] * len(taken),
                       own_daily_cap_usd=CAP, stop_budget_usd=STOP, policy=LEGACY_POLICY)
    assert legacy == REASON_OVERALL
    reason, scale = _admit(firm, day(n + 1), taken, [STOP] * len(taken), own_daily_cap_usd=CAP,
                           stop_budget_usd=STOP, policy=_firm_legal())
    assert reason is None and scale == pytest.approx(70.0 / 1.25 / 90.0)      # room / loss_overshoot_multiple


def test_fn02_below_min_risk_the_trial_ends_stuck():
    firm = _firm()
    losers = [(day(i), day(i, 10), -90.0) for i in range(9)]                    # full stops, one a day
    out = replay_trials(firm, losers, own_daily_cap_usd=CAP, stop_budget_usd=STOP, policy=_firm_legal())
    first = out["outcomes"][0]
    assert first["result"] == "STUCK"                                           # 6 x $90, $60/1.25 = $48, then $12 room
    assert first["trades"] == 7 and first["net_usd"] == pytest.approx(-588.0)
    assert out["all"]["STUCK"] >= 1
    taken, n = _down(580.0)                                                     # $20 of room < $30
    after = [(day(n + 1), day(n + 1, 10), 90.0)]
    reason, _ = _admit(firm, day(n + 1), taken, [STOP] * len(taken), own_daily_cap_usd=CAP,
                       stop_budget_usd=STOP, policy=_firm_legal())
    assert reason == REASON_STUCK
    legacy = replay_trials(firm, taken + after, own_daily_cap_usd=CAP, stop_budget_usd=STOP)
    assert legacy["outcomes"][0]["result"] == "TIMEOUT" and "STUCK" not in legacy["all"]


def test_fn02_min_risk_never_refuses_a_full_size_plan_below_it():
    """A plan risking $28 a trade (under min_risk $30) still trades at full size; min_risk only binds a size-down."""
    firm = _firm()
    small = 28.0
    wins = [(day(i), day(i, 10), 2 * small) for i in range(12)]
    out = replay_trials(firm, wins, own_daily_cap_usd=CAP, stop_budget_usd=small, policy=_firm_legal())
    first = out["outcomes"][0]
    assert first["result"] == "PASS" and first["trades"] >= 5
    reason, scale = _admit(firm, day(1), [], [], own_daily_cap_usd=CAP, stop_budget_usd=small, policy=_firm_legal())
    assert reason is None and scale == pytest.approx(1.0)


def test_fn02_shrunk_below_a_small_budget_is_stuck():
    firm = _firm()
    taken, n = _down(580.0)                                                     # $20 of room, /1.25 = $16 < $28 budget
    reason, _ = _admit(firm, day(n + 1), taken, [STOP] * len(taken), own_daily_cap_usd=CAP,
                       stop_budget_usd=28.0, policy=_firm_legal())
    assert reason == REASON_STUCK


def test_fn02_sized_trade_pnl_is_scaled():
    firm = _firm()
    taken, n = _down(530.0)
    win = [(day(n + 1), day(n + 1, 10), 180.0)]                                 # a 2R win at full size
    from core.firm_rules import _trial
    _, got = _trial(firm, _rows(taken + win), own_daily_cap_usd=CAP, stop_budget_usd=STOP, policy=_firm_legal())
    assert got[-1][2] == pytest.approx(180.0 * 70.0 / 1.25 / 90.0)


# ── FN-03 overlapping open loss ───────────────────────────────────────────────────────────────

def test_fn03_overlapping_open_losses_are_summed():
    firm = _firm()
    a = (day(0), day(0, 11), -80.0, -170.0)
    b = (day(0, 8, 15), day(0, 11), -80.0, -170.0)
    legacy = replay_trials(firm, [a, b], own_daily_cap_usd=CAP, stop_budget_usd=STOP)["outcomes"][0]
    assert legacy["result"] == "TIMEOUT"                                        # combined -$340 not seen
    legal = replay_trials(firm, [a, b], own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                          policy=_firm_legal())["outcomes"][0]
    assert legal["result"] == "DAILY_BREACH"


def test_fn03_admission_counts_open_trades_stops():
    firm = _firm()
    open_ = [(day(0, 8), day(0, 20), 0.0), (day(0, 9), day(0, 20), 0.0)]       # two $90 stops still open
    reason, scale = _admit(firm, day(0, 10), open_, [STOP, STOP], own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                           policy=_firm_legal())
    assert reason is None and scale == pytest.approx(90.0 / 1.25 / 90.0)        # $90 of day room left / 1.25
    three = open_ + [(day(0, 9, 30), day(0, 20), 0.0)]
    reason, _ = _admit(firm, day(0, 10), three, [STOP] * 3, own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                       policy=_firm_legal())
    assert reason is not None                                                   # no room at all


# ── FN-07 exact daily limit ───────────────────────────────────────────────────────────────────

def test_fn07_exactly_the_daily_limit_is_not_a_breach_under_firm_legal():
    firm = _firm()
    taken = [(day(0), day(0, 9), -300.0)]
    assert _breach(firm, taken, day(0, 9)) == "DAILY_BREACH"
    assert _breach(firm, taken, day(0, 9), policy=_firm_legal()) is None
    over = [(day(0), day(0, 9), -300.01)]
    assert _breach(firm, over, day(0, 9), policy=_firm_legal()) == "DAILY_BREACH"


# ── FN-06 payout options and money view ───────────────────────────────────────────────────────

def _pay(option=None):
    firm = _firm()
    return firm, PayoutRules.from_account_record(_rec(), firm, consumer="test", option=option)


def test_fn06_default_payout_rules_unchanged_but_carry_the_fee():
    _, pay = _pay()
    assert (pay.option, pay.reward_share_fraction, pay.first_reward_after_days) == ("21_days", 0.8, 21)
    assert (pay.challenge_fee_usd, pay.fee_refunded_with_first_reward) == (59.99, True)


def test_fn06_options_read_their_own_share():
    assert _pay("on_demand")[1].reward_share_fraction == 0.9
    assert _pay("three_day")[1].reward_share_fraction == 0.6
    assert _pay("21_days")[1].then_every_days == 14
    with pytest.raises(ValueError):
        _pay("weekly")


def test_fn06_option_keys_are_required():
    rec = _rec()
    del rec["phases"]["funded"]["payout_options"]["on_demand"]["best_day_max_fraction"]
    firm = _firm()
    with pytest.raises(ConfigKeyMissingError):
        PayoutRules.from_account_record(rec, firm, consumer="test", option="on_demand")


def _funded_rows(pnls, start=day(0)):
    out, d = [], start
    for p in pnls:
        while d.weekday() >= 5:
            d += timedelta(days=1)
        out.append((d, d + timedelta(hours=1), float(p)))
        d += timedelta(days=1)
    return _rows(out)


def test_fn06_on_demand_pays_once_growth_and_best_day_hold():
    firm, pay = _pay("on_demand")
    # +$50/day: $120 growth reached on day 3 ($150), best day 50 < 0.4 x 150 = 60
    out = _funded(firm, pay, _funded_rows([50, 50, 50, 50]), own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                  data_end=day(10))
    paid = [p for p in out["payouts"] if p["status"] == "PAID"]
    assert len(paid) == 1 and paid[0]["profit_usd"] == 150.0
    assert paid[0]["paid_usd"] == pytest.approx(150 * 0.9 * (1 - 0.035), abs=0.01)


def test_fn06_on_demand_refuses_a_one_day_profit():
    firm, pay = _pay("on_demand")
    out = _funded(firm, pay, _funded_rows([200]), own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=day(10))
    assert not [p for p in out["payouts"] if p["status"] == "PAID"]           # best day = 100% of profit


def test_fn06_three_day_pays_after_three_days_of_one_percent():
    firm, pay = _pay("three_day")
    out = _funded(firm, pay, _funded_rows([60, 30, 60, 60]), own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                  data_end=day(10))
    paid = [p for p in out["payouts"] if p["status"] == "PAID"]
    assert len(paid) == 1 and paid[0]["profit_usd"] == 210.0                  # day 2 ($30) does not count


def test_fn06_money_view_charges_the_fee_and_refunds_it_with_a_reward():
    firm, pay = _pay()
    losers = [(day(i), day(i, 10), -90.0) for i in range(3)]
    goal = payout_goal(firm, pay, losers, own_daily_cap_usd=CAP, stop_budget_usd=STOP, data_end=day(5))
    assert goal["expected_net_per_attempt_usd"] == pytest.approx(-59.99)
    assert goal["net_positive_path_share"] == 0.0
    assert goal["payout_option"] == "21_days" and goal["trial_policy"] == "legacy"


def test_fn06_without_a_declared_fee_there_is_no_money_view():
    rec = _rec()
    del rec["phases"]["money"]
    firm = _firm()
    pay = PayoutRules.from_account_record(rec, firm, consumer="test")
    goal = payout_goal(firm, pay, [(day(0), day(0, 10), -90.0)], own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                       data_end=day(2))
    assert "expected_net_per_attempt_usd" not in goal


# ── loss overshoot margin (2026-12-21) ────────────────────────────────────────────────────────

def test_margin_keeps_a_loss_past_its_budget_inside_the_floor():
    """Near the floor a 1.25R loss (swap / gap) breached when the trade used the whole room; with the margin
    it lands on the floor at worst."""
    firm = _firm()
    taken, n = _down(510.0)                                                     # $90 of room: legacy admits a full stop
    overshoot = [(day(n + 1), day(n + 1, 10), -90.0 * 1.25)]                    # a 1.25R loss at full size
    full = TrialPolicy(**{**_firm_legal().__dict__, "loss_overshoot_multiple": 1.0})
    assert replay_trials(firm, taken + overshoot, own_daily_cap_usd=CAP, stop_budget_usd=STOP,
                         policy=full)["outcomes"][0]["result"] == "OVERALL_BREACH"
    out = replay_trials(firm, taken + overshoot, own_daily_cap_usd=CAP, stop_budget_usd=STOP, policy=_firm_legal())
    assert out["outcomes"][0]["result"] != "OVERALL_BREACH"
    assert out["outcomes"][0]["net_usd"] == pytest.approx(-600.0)               # 90/1.25 = $72 risk, lost 1.25x


def test_margin_leaves_full_size_trades_alone_far_from_the_limits():
    firm = _firm()
    reason, scale = _admit(firm, day(0), [], [], own_daily_cap_usd=CAP, stop_budget_usd=STOP, policy=_firm_legal())
    assert reason is None and scale == 1.0


def test_loss_overshoot_multiple_below_one_is_rejected():
    with pytest.raises(ValueError):
        TrialPolicy(**{**_firm_legal().__dict__, "loss_overshoot_multiple": 0.9})


def test_landing_exactly_on_the_floor_through_float_error_is_not_a_breach():
    """2026-12-21 re-run: sized trades stopped out at exactly the remaining room summed to -600.0000000001."""
    firm = _firm()
    taken = [(day(i), day(i, 10), -x) for i, x in enumerate([90.0] * 6 + [59.9, 0.1 + 1e-10])]
    assert sum(p for _, _, p in taken) < -600.0                                   # float sum is past the floor
    assert _breach(firm, taken, taken[-1][1]) == "OVERALL_BREACH"                  # legacy: exact comparison
    assert _breach(firm, taken, taken[-1][1], policy=_firm_legal()) is None        # firm_legal: in cents
    over = taken[:-1] + [(day(7), day(7, 10), -0.11)]
    assert _breach(firm, over, over[-1][1], policy=_firm_legal()) == "OVERALL_BREACH"

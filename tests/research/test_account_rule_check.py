"""Account D as criteria: order of the tests, risk up to the cap, and trading days that are found and not set."""
import json
from dataclasses import replace

import pytest

from research import account_rule_check as arc

CONFIG = json.loads(arc.CRITERIA.read_text(encoding="utf-8"))
C = arc.load_criteria(CONFIG)
ROW = {"mean_r": 0.3, "se_by_week": 0.01, "win_rate": 0.45, "avg_win_r": 1.9, "avg_loss_r": 1.03, "spread_r": 1.45,
       "trades_per_month": 7.0, "days_by_trades": {"1": 250, "2": 20}, "stop_percentiles_usd": [20.0, 25.0, 40.0]}


def test_the_account_numbers_come_from_the_account_record():
    assert (C.firm.daily_loss_limit_usd, C.firm.max_loss_usd) == (300, 600)
    assert tuple(C.pay.phase_targets_usd) == (480, 300)
    assert C.sizing["risk_usd"] == 60


@pytest.mark.parametrize("change,status,word", [
    ({}, arc.ACCEPTED, "passes"),
    ({"mean_r": -0.01}, arc.REJECTED, "average"),
    ({"mean_r": 0.0}, arc.REJECTED, "average"),
    ({"se_by_week": 0.1}, arc.NOT_PROVEN, "proof"),
    ({"tested_differently": "another target"}, arc.NOT_TESTED, "average"),
    ({"stop_percentiles_usd": [61.0, 90.0]}, arc.REJECTED, "limits"),
])
def test_tests_run_in_order_and_the_first_failure_decides(change, status, word):
    got = arc.check("T", {**ROW, **change}, C)
    assert got.status == status and got.reason.startswith(word)


def test_one_loss_that_breaks_the_daily_limit_is_rejected():
    big = replace(C, sizing={**C.sizing, "risk_usd": 240.0})        # 240 x 1.25 = 300, the limit itself
    assert arc.losses_a_day(big) == 0
    assert arc.check("T", ROW, big).reason.startswith("limits")
    assert arc.losses_a_day(C) == 3                                 # a fourth would reach 300


def test_risk_is_whatever_whole_lots_allow_and_never_above_the_cap():
    r = arc.real_risk([20.0, 25.0, 40.0], C)
    assert r.largest <= 60 and r.smallest < r.largest
    assert r.average_stop_only == pytest.approx((2 * 20 + 2 * 25 + 1 * 40) / 3)     # 0.01 lot is one ounce
    assert arc.real_risk([20.0, 80.0], C).skipped == 0.5
    assert arc.real_risk([60.0], C) is None                         # costs would take it past the cap


def test_trading_days_are_found_and_never_below_the_minimum():
    slow, fast = arc.check("T", ROW, C), arc.check("T", {**ROW, "trades_per_month": 900.0, "days_by_trades": {"40": 10}}, C)
    assert slow.plans[0].days[0] > slow.plans[0].days[1] > 5
    assert fast.plans[0].days == (5, 5)
    half = arc.check("T", ROW, replace(C, sizing={**C.sizing, "risk_usd": 30.0}))
    assert half.plans[0].days[0] > slow.plans[0].days[0]            # less risk, more days


def test_days_and_pass_chance_never_decide():
    a = arc.check("T", {**ROW, "se_by_week": 0.1, "days_by_trades": {"9": 10}}, C)
    b = arc.check("T", {**ROW, "se_by_week": 0.1}, C)
    assert a.plans != b.plans and a.status == b.status == arc.NOT_PROVEN
    assert b.plans[0].average_r == 0 and 0.2 < b.plans[0].chance < 0.4    # luck alone passes about one in three


def test_more_rules_tried_makes_the_proof_harder():
    assert arc.cautious_low(0.3, 0.1, replace(C, rules_tried=1)) == pytest.approx(0.3 - 1.6449 * 0.1, abs=1e-4)
    assert arc.cautious_low(0.3, 0.1, C) < arc.cautious_low(0.3, 0.1, replace(C, rules_tried=10))


BOOK = "Let x be close\nRule A: a\n  Buy when all of:\n    close is above x\nRule B: b\n  Buy when all of:\n    rule A says buy\nRule C: c\n  Stop: 1 atr\n"


def test_wording_hash_follows_names_and_quoted_rules_but_not_comments():
    h = lambda text: [arc.rule_text_sha256(text, r) for r in "ABC"]
    base = h(BOOK)
    assert h("# note\n\n" + BOOK) == base
    changed = h(BOOK.replace("above x", "below x"))
    assert changed[0] != base[0] and changed[1] != base[1] and changed[2] == base[2]
    assert all(a != b for a, b in zip(h(BOOK.replace("be close", "be ema slow")), base))
    with pytest.raises(ValueError, match="not in the rule book"):
        arc.rule_text_sha256(BOOK, "Z")


def test_a_reworded_rule_is_refused_until_it_has_its_own_result(tmp_path):
    for key in ("account_record", "sizing_config", "cost_spec", "rule_results", "rule_book", "rules_tried"):
        to = tmp_path / CONFIG[key]
        to.parent.mkdir(parents=True, exist_ok=True)
        text = (arc.ROOT / CONFIG[key]).read_text(encoding="utf-8")
        to.write_text(text.replace("Target: 1.5 times the stop", "Target: 1.6 times the stop", 1) if key == "rule_book" else text,
                      encoding="utf-8")
    with pytest.raises(ValueError, match="own counted run"):
        arc.check_all(CONFIG, tmp_path)


def test_every_english_rule_is_judged_and_none_is_accepted():
    got = {v.rule: v.status for v in arc.check_all(CONFIG)}
    assert len(got) == 36 and arc.ACCEPTED not in got.values()
    assert {r for r, s in got.items() if s == arc.NOT_PROVEN} == {"G1", "N1", "N1b", "S3b"}
    assert {r for r, s in got.items() if s == arc.NOT_TESTED} == {"S16", "S17"}     # they name a price as target

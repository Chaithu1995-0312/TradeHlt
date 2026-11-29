"""CH-stack-payout-cost-inside-stop-20261127: stack payout dollars keep the round-trip cost inside the stop budget,
as production sizing does (research.hand_execution.size_for_account). Synthetic rows only."""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from research.study import stack_search as ss

T0 = datetime(2026, 1, 5, 8)
BUDGET = 90.0


def _seq(y_net, cost_r):
    n = len(y_net)
    return pd.DataFrame({"entry_ts": [T0 + timedelta(hours=i) for i in range(n)],
                         "exit_ts": [T0 + timedelta(hours=i, minutes=30) for i in range(n)],
                         "y_net": y_net, "x": y_net, "window": 0, "cost_r": cost_r})


class TestPayoutTrades:
    def test_stop_exit_loses_exactly_the_budget(self):
        # gross -1R, cost 0.06R -> y_net -1.06R; production sizes on (risk + cost): loss = budget
        usd = ss.payout_trades(_seq([-1.06], [0.06]), BUDGET)[0][2]
        assert usd == pytest.approx(-BUDGET)

    def test_old_convention_overstated_the_loss(self):
        usd = ss.payout_trades(_seq([-1.06], [0.06]), BUDGET)[0][2]
        assert -1.06 * BUDGET < usd

    def test_target_exit_is_scaled_by_the_same_size(self):
        usd = ss.payout_trades(_seq([1.95], [0.05]), BUDGET)[0][2]
        assert usd == pytest.approx(1.95 * BUDGET / 1.05)

    def test_zero_cost_is_the_plain_r_times_budget(self):
        usd = [u for *_, u in ss.payout_trades(_seq([2.0, -1.0], [0.0, 0.0]), BUDGET)]
        assert usd == pytest.approx([180.0, -90.0])

    def test_times_pass_through_in_order(self):
        s = _seq([1.0, -1.0], [0.0, 0.0])
        out = ss.payout_trades(s, BUDGET)
        assert [o for o, _, _ in out] == list(s["entry_ts"]) and [c for _, c, _ in out] == list(s["exit_ts"])

    @pytest.mark.parametrize("bad", [np.nan, -0.01, np.inf])
    def test_missing_or_negative_cost_refused(self, bad):
        with pytest.raises(ValueError):
            ss.payout_trades(_seq([-1.0], [bad]), BUDGET)

    def test_empty_sequence(self):
        assert ss.payout_trades(_seq([], []), BUDGET) == []


class TestCandidateEntriesCarryCost:
    def test_both_tracks_return_cost_r(self):
        ts = pd.date_range("2026-01-05 08:00", periods=4, freq="15min")
        bars = pd.DataFrame({"entry_ts": ts, "window": 0, "valid": True,
                             "y_long": [1.0, -1.1, 2.0, -1.05], "y_short": [-1.0, 1.0, -1.0, 1.0],
                             "x_long": 0.0, "x_short": 0.0,
                             "exit_long": ts + timedelta(minutes=30), "exit_short": ts + timedelta(minutes=30),
                             "cost_long": [0.02, 0.1, 0.03, 0.05], "cost_short": 0.04})
        crt = pd.DataFrame({"entry_ts": ts[:2], "exit_ts": ts[:2] + timedelta(minutes=30), "direction": "long",
                            "y_net": [1.0, -1.1], "x": [0.1, -0.1], "window": 0, "cost_r": [0.02, 0.1],
                            "bar": [0, 1]})
        uni = {"trig": {"M15": {"bars": bars, "crt": crt}}}
        on = np.ones(4, bool)
        opts = {"context": [("all", on)], "setup": [("all", on)], "trigger": [("all", on)]}
        stack = {"trigger": "M15"}
        b = ss.candidate_entries(uni, [], stack, "B", 0, 0, 0, "long", opts)
        a = ss.candidate_entries(uni, [], stack, "A", 0, 0, 0, "long", opts)
        assert list(b["cost_r"]) == [0.02, 0.1, 0.03, 0.05]
        assert list(a["cost_r"]) == [0.02, 0.1]

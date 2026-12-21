"""stack_search (corrected grid) on synthetic windows: point-in-time joins, excess over baseline, day
clusters, window rule, duplicate FM forms, one-at-a-time confirmation, BH array = dict."""
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from core.firm_rules import FirmRules, PayoutRules
from research.evidence.context_attribution import benjamini_hochberg, benjamini_hochberg_array
from research.study import stack_search as ss

ROOT = Path(__file__).resolve().parents[2]
REC = json.loads((ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))
FIRM = FirmRules.from_account(REC, account_id="D", consumer="test")
PAY = PayoutRules.from_account_record(REC, FIRM, consumer="test")

ROLES = {"status": "APPROVED", "directions": ["long", "short"],
         "fms": {"FM-1": {"name": "ctx_flag", "roles": ["context"], "context_states": 2},
                 "FM-2": {"name": "setup_flag", "roles": ["setup"]},
                 "FM-3": {"name": "trig_value", "roles": ["trigger"]},
                 "FM-4": {"name": "setup_flag_copy", "roles": ["setup"]}},
         "stacks": [{"pair": "H4->M15", "context": ["H4"], "setup": ["H1"], "trigger": "M15"}]}


def _frame(start, n, minutes, cols):
    ts = pd.Series([start + timedelta(minutes=minutes * i) for i in range(n)])
    return pd.DataFrame({"ts": ts, "avail": ts + timedelta(minutes=minutes), **cols})


def _window(start, rng, *, edge_r=0.6, long_drift=0.0, n15=2000):
    n4, n1 = n15 // 16 + 4, n15 // 4 + 4
    h4 = _frame(start - timedelta(hours=8), n4, 240, {"FM-1": rng.integers(0, 2, n4).astype(float)})
    s = rng.integers(0, 2, n1).astype(float)
    h1 = _frame(start - timedelta(hours=2), n1, 60, {"FM-2": s, "FM-4": s.copy()})
    m15 = _frame(start, n15, 15, {"FM-3": rng.normal(size=n15)})
    ts = m15["ts"]
    decide = (ts + timedelta(minutes=15)).to_numpy("datetime64[ns]")
    c = h4["FM-1"].to_numpy()[np.searchsorted(h4["avail"].to_numpy("datetime64[ns]"), decide, "right") - 1]
    u = h1["FM-2"].to_numpy()[np.searchsorted(h1["avail"].to_numpy("datetime64[ns]"), decide, "right") - 1]
    edge = (c == 1) & (u == 1) & (m15["FM-3"].to_numpy() > 0.43)
    y_long = long_drift + np.where(edge, edge_r + rng.normal(0, 0.3, n15), rng.normal(-0.05, 1.0, n15))
    y_short = rng.normal(-0.05, 1.0, n15)
    eb = pd.concat([pd.DataFrame({"entry_ts": ts, "direction": d, "y_net": y, "y_gross": y, "cost_r": 0.0,
                                  "exit_ts": ts + timedelta(hours=2), "entry_kind": "EVERY_BAR"})
                    for d, y in (("long", y_long), ("short", y_short))], ignore_index=True)
    crt = eb[eb["direction"] == "long"].iloc[::5].copy()
    crt["entry_kind"] = "CRT"
    h1_eb = eb.iloc[:0].copy()
    return {"frame_H4": h4, "frame_H1": h1, "frame_M15": m15, "every_bar_M15": eb, "crt_M15": crt,
            "every_bar_H1": h1_eb, "crt_H1": h1_eb.copy()}


def _run(windows):
    return ss.search(windows, json.loads(json.dumps(ROLES)), firm=FIRM, pay=PAY, own_daily_cap_usd=270.0,
                     stop_budget_usd=90.0, n_min=30, q=0.10, payout_top=2)


class TestStackSearch:
    def test_context_reads_only_closed_bars(self):
        start = datetime(2025, 1, 6)
        h4 = _frame(start, 3, 240, {"FM-1": [1.0, 0.0, 1.0]})
        code = ss.StateCode(h4["FM-1"], "x")
        decide = np.array([start + timedelta(hours=3, minutes=45), start + timedelta(hours=4)], dtype="datetime64[ns]")
        got = ss._layer_codes([{"frame_H4": h4}], "H4", "FM-1", code, [decide])
        # 03:45: the first H4 bar (00:00-04:00) is still open -> missing; 04:00: it has closed (value 1.0)
        assert got.tolist() == [-1, code.levels.index(1.0)]

    def test_planted_edge_passes_every_rule(self):
        rng = np.random.default_rng(7)
        start = datetime(2025, 1, 6)
        out = _run([_window(start + timedelta(days=40 * k), rng) for k in range(3)])
        b = out["summary"]["tracks"]["B"]
        assert b["candidates"] == 2 * 1 * 1 * 2              # FM-4 is FM-2 in another form: counted once
        assert out["summary"]["aliases"]["H4->M15"] == [{"tf": "H1", "fm": "FM-4", "same_as": "FM-2"}]
        conf = out["confirm"]
        win = conf[conf["passes"] & (conf["track"] == "B")]
        assert len(win) == 1 and b["confirmed_one_at_a_time"] == 1
        assert (win.iloc[0]["context"], win.iloc[0]["setup"], win.iloc[0]["trigger"], win.iloc[0]["direction"]) == \
            ("FM-1@H4=1.0", "FM-2@H1", "FM-3@M15", "long")
        assert {"min_payout_pass", "max_single_payout_usd", "seq_trades"} <= set(out["payout"].columns)

    def test_window_drift_alone_does_not_pass(self):
        rng = np.random.default_rng(11)
        start = datetime(2025, 1, 6)
        # no planted edge; every long gains +0.8R in two windows: a rally, not a rule
        ws = [_window(start + timedelta(days=40 * k), rng, edge_r=-0.05, long_drift=d)
              for k, d in enumerate((0.8, 0.8, 0.0))]
        out = _run(ws)
        assert out["summary"]["tracks"]["B"]["confirmed_one_at_a_time"] == 0
        assert out["summary"]["tracks"]["A"]["confirmed_one_at_a_time"] == 0

    def test_duplicate_rows_in_a_day_count_once(self):
        rng = np.random.default_rng(5)
        x = rng.normal(0.1, 1.0, 60).astype(np.float32)
        one = ss._cluster_test(np.ones((1, 60), np.float32), x[None, :], 30)
        four = ss._cluster_test(np.full((1, 60), 4, np.float32), 4 * x[None, :], 30)
        assert one[0][0] == 60 and four[0][0] == 240
        assert np.isclose(one[1][0], four[1][0]) and np.isclose(one[2][0], four[2][0])

    def test_window_rule(self):
        Nw = np.array([[10, 10, 10, 0], [10, 10, 2, 2], [10, 10, 10, 10]])
        Sw = np.array([[1.0, 1.0, -1.0, 0.0], [1.0, 1.0, 5.0, 5.0], [1.0, -1.0, -1.0, 1.0]])
        ok, cnt = ss._window_rule(Nw, Sw)
        assert ok.tolist() == [True, False, False] and cnt.tolist() == [3, 2, 4]

    def test_bh_array_matches_dict(self):
        rng = np.random.default_rng(3)
        p = np.concatenate([rng.uniform(size=300), rng.uniform(0, 1e-3, 20), [np.nan] * 5])
        d = benjamini_hochberg({i: (None if np.isnan(v) else float(v)) for i, v in enumerate(p)}, q=0.10)
        assert benjamini_hochberg_array(p, 0.10).tolist() == [d[i] for i in range(len(p))]

    def test_one_at_a_time(self):
        t0 = datetime(2025, 1, 6)
        e = pd.DataFrame({"entry_ts": [t0, t0 + timedelta(hours=1), t0 + timedelta(hours=3)],
                          "exit_ts": [t0 + timedelta(hours=2), t0 + timedelta(hours=4), t0 + timedelta(hours=5)],
                          "y_net": [1.0, 2.0, 3.0]})
        assert ss.one_at_a_time(e)["y_net"].tolist() == [1.0, 3.0]

    def test_one_at_a_time_sorts_by_entry(self):
        t0 = datetime(2025, 1, 6)
        e = pd.DataFrame({"entry_ts": [t0 + timedelta(hours=3), t0, t0 + timedelta(hours=1)],
                          "exit_ts": [t0 + timedelta(hours=5), t0 + timedelta(hours=2), t0 + timedelta(hours=4)],
                          "y_net": [3.0, 1.0, 2.0]})
        assert ss.one_at_a_time(e)["y_net"].tolist() == [1.0, 3.0]

    def test_one_at_a_time_refuses_missing_exit(self):
        t0 = datetime(2025, 1, 6)
        e = pd.DataFrame({"entry_ts": [t0, t0 + timedelta(hours=1)],
                          "exit_ts": [pd.NaT, t0 + timedelta(hours=2)], "y_net": [1.0, 2.0]})
        with pytest.raises(ValueError, match="missing"):
            ss.one_at_a_time(e)

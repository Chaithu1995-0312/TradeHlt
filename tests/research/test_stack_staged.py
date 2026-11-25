"""stack_staged on synthetic windows: window split, null-calibrated thresholds, rotation stays in window."""
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from core.firm_rules import FirmRules, PayoutRules
from research.study import stack_staged as st

ROOT = Path(__file__).resolve().parents[2]
REC = json.loads((ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))
FIRM = FirmRules.from_account(REC, account_id="D", consumer="test")
PAY = PayoutRules.from_account_record(REC, FIRM, consumer="test")
ROLES = {"status": "APPROVED", "directions": ["long", "short"],
         "fms": {"FM-1": {"name": "ctx_flag", "roles": ["context"], "context_states": 2},
                 "FM-2": {"name": "setup_flag", "roles": ["setup"]},
                 "FM-3": {"name": "trig_value", "roles": ["trigger"]}},
         "stacks": [{"pair": "H4->M15", "context": ["H4"], "setup": ["H1"], "trigger": "M15"}]}
SPLIT = {"context": (0,), "setup": (1,), "trigger": (2,)}


def _frame(start, n, minutes, cols):
    ts = pd.Series([start + timedelta(minutes=minutes * i) for i in range(n)])
    return pd.DataFrame({"ts": ts, "avail": ts + timedelta(minutes=minutes), **cols})


def _window(start, rng, *, edge_r, n15=2400):
    n4, n1 = n15 // 16 + 4, n15 // 4 + 4
    h4 = _frame(start - timedelta(hours=8), n4, 240, {"FM-1": rng.integers(0, 2, n4).astype(float)})
    h1 = _frame(start - timedelta(hours=2), n1, 60, {"FM-2": rng.integers(0, 2, n1).astype(float)})
    m15 = _frame(start, n15, 15, {"FM-3": rng.normal(size=n15)})
    ts = m15["ts"]
    decide = (ts + timedelta(minutes=15)).to_numpy("datetime64[ns]")
    c = h4["FM-1"].to_numpy()[np.searchsorted(h4["avail"].to_numpy("datetime64[ns]"), decide, "right") - 1]
    u = h1["FM-2"].to_numpy()[np.searchsorted(h1["avail"].to_numpy("datetime64[ns]"), decide, "right") - 1]
    edge = (c == 1) & (u == 1) & (m15["FM-3"].to_numpy() > 0.43)
    y_long = np.where(edge, edge_r + rng.normal(0, 0.3, n15), rng.normal(-0.05, 1.0, n15))
    y_short = rng.normal(-0.05, 1.0, n15)
    eb = pd.concat([pd.DataFrame({"entry_ts": ts, "direction": d, "y_net": y, "y_gross": y, "cost_r": 0.0,
                                  "exit_ts": ts + timedelta(hours=2), "entry_kind": "EVERY_BAR"})
                    for d, y in (("long", y_long), ("short", y_short))], ignore_index=True)
    crt = eb[eb["direction"] == "long"].iloc[::5].copy()
    crt["entry_kind"] = "CRT"
    h1_eb = eb.iloc[:0].copy()
    return {"frame_H4": h4, "frame_H1": h1, "frame_M15": m15, "every_bar_M15": eb, "crt_M15": crt,
            "every_bar_H1": h1_eb, "crt_H1": h1_eb.copy()}


def _run(edge_r, seed):
    rng = np.random.default_rng(seed)
    start = datetime(2025, 1, 6)
    ws = [_window(start + timedelta(days=40 * k), rng, edge_r=edge_r) for k in range(3)]
    return st.staged(ws, json.loads(json.dumps(ROLES)), firm=FIRM, pay=PAY, own_daily_cap_usd=270.0,
                     stop_budget_usd=90.0, n_min=30, stage_windows=SPLIT, rotations=60)


class TestStackStaged:                                     # 6.7 s measured 2026-11-25 (ledger)
    def test_planted_edge_passes_every_stage(self):
        out = _run(0.6, 7)
        s = out["summary"]["stages"]
        assert s["context"]["B"]["passed"] >= 1 and s["setup"]["B"]["passed"] >= 1
        fin = out["final"]
        win = fin[fin["final_pass"] & (fin["track"] == "B")]
        assert len(win) == 1
        assert (win.iloc[0]["context"], win.iloc[0]["setup"], win.iloc[0]["trigger"], win.iloc[0]["direction"]) == \
            ("FM-1@H4=1.0", "FM-2@H1", "FM-3@M15", "long")
        # each stage only tested its own window: stage rows carry the stage and the threshold came from the null
        assert all(s[k]["B"]["threshold_p"] is not None for k in st.STAGES)
        assert {"min_payout_pass", "max_single_payout_usd"} <= set(out["payout"].columns)

    def test_no_edge_no_final_pass(self):
        out = _run(-0.05, 11)
        assert out["summary"]["final"] == {"A": 0, "B": 0}

    def test_roll_stays_in_window(self):
        a = np.arange(10, dtype=np.float32)
        segs, w = st._segments(np.array([0, 0, 0, 0, 1, 1, 1, 1, 1, 1]))
        r = st.roll_segments(a, segs, [1, 2])
        assert w == [0, 1]
        assert r[:4].tolist() == [3, 0, 1, 2] and sorted(r[4:].tolist()) == list(range(4, 10))

    def test_window_may_serve_one_stage(self):
        with pytest.raises(Exception, match="only one stage"):
            st.staged([{}] * 2, ROLES, firm=FIRM, pay=PAY, own_daily_cap_usd=1, stop_budget_usd=1, n_min=30,
                      stage_windows={"context": (0,), "setup": (0,), "trigger": (1,)})

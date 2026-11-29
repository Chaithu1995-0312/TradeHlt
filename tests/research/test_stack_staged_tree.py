"""stack_staged_tree on synthetic windows: planted context+setup+kind edge passes, no edge does not."""
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from core.firm_rules import FirmRules, PayoutRules
from research.study import stack_staged_tree as tr

ROOT = Path(__file__).resolve().parents[2]
REC = json.loads((ROOT / "configs/research/accounts/account_d_stellar_2step_6k.json").read_text(encoding="utf-8"))
FIRM = FirmRules.from_account(REC, account_id="D", consumer="test")
PAY = PayoutRules.from_account_record(REC, FIRM, consumer="test")
ROLES = {"status": "APPROVED", "directions": ["long", "short"],
         "fms": {"FM-1": {"name": "ctx_flag", "roles": ["context"], "context_states": 2},
                 "FM-2": {"name": "setup_flag", "roles": ["setup"]},
                 "FM-3": {"name": "trig_value", "roles": ["trigger"]}},
         "stacks": [{"pair": "H4->M15", "context": ["H4"], "setup": ["H1"], "trigger": "M15"}]}
KINDS = ("ENTER_SWEEP", "ENTER_DISPLACEMENT", "ENTER_EXPANSION")


def _frame(start, n, minutes, cols):
    ts = pd.Series([start + timedelta(minutes=minutes * i) for i in range(n)])
    return pd.DataFrame({"ts": ts, "avail": ts + timedelta(minutes=minutes), **cols})


def _window(start, rng, *, edge_r, n15=2400):
    n4, n1 = n15 // 16 + 4, n15 // 4 + 4
    h4 = _frame(start - timedelta(hours=8), n4, 240, {"FM-1": rng.integers(0, 2, n4).astype(float)})
    h1 = _frame(start - timedelta(hours=2), n1, 60, {"FM-2": rng.integers(0, 2, n1).astype(float)})
    m15 = _frame(start, n15, 15, {"FM-3": rng.normal(size=n15)})
    ts = m15["ts"]
    eb = pd.concat([pd.DataFrame({"entry_ts": ts, "direction": d, "y_net": rng.normal(-0.05, 1.0, n15),
                                  "y_gross": 0.0, "cost_r": 0.0, "exit_ts": ts + timedelta(hours=2),
                                  "entry_kind": "EVERY_BAR"}) for d in ("long", "short")], ignore_index=True)
    decide = (ts + timedelta(minutes=15)).to_numpy("datetime64[ns]")
    c = h4["FM-1"].to_numpy()[np.searchsorted(h4["avail"].to_numpy("datetime64[ns]"), decide, "right") - 1]
    u = h1["FM-2"].to_numpy()[np.searchsorted(h1["avail"].to_numpy("datetime64[ns]"), decide, "right") - 1]
    pick = np.arange(0, n15, 3)
    crt = pd.DataFrame({"entry_ts": ts.iloc[pick].to_numpy(), "direction": "long",
                        "exit_ts": (ts.iloc[pick] + timedelta(hours=2)).to_numpy(),
                        "entry_kind": rng.choice(KINDS, len(pick)), "y_gross": 0.0, "cost_r": 0.0})
    edge = (c[pick] == 1) & (u[pick] == 1) & (crt["entry_kind"].to_numpy() == "ENTER_SWEEP")
    crt["y_net"] = np.where(edge, edge_r + rng.normal(0, 0.3, len(pick)), rng.normal(-0.05, 1.0, len(pick)))
    short = crt.copy()
    short["direction"] = "short"
    short["y_net"] = rng.normal(-0.05, 1.0, len(pick))
    h1_eb = eb.iloc[:0].copy()
    return {"frame_H4": h4, "frame_H1": h1, "frame_M15": m15, "every_bar_M15": eb,
            "crt_M15": pd.concat([crt, short], ignore_index=True), "every_bar_H1": h1_eb, "crt_H1": h1_eb.copy()}


def _run(edge_r, seed):
    rng = np.random.default_rng(seed)
    start = datetime(2025, 1, 6)
    ws = [_window(start + timedelta(days=40 * k), rng, edge_r=edge_r) for k in range(3)]
    return tr.staged_tree(ws, json.loads(json.dumps(ROLES)), firm=FIRM, pay=PAY, own_daily_cap_usd=270.0,
                          stop_budget_usd=90.0, n_min=30, rotations=40)


class TestStackStagedTree:                                 # 0.9 s measured 2026-11-26 (3 tests)
    def test_planted_edge_passes_tree(self):
        out = _run(0.8, 7)
        s = out["summary"]
        assert s["entry_kinds"]["M15"] == sorted(KINDS)
        fin = out["final"]
        win = fin[fin["final_pass"]]
        assert len(win) >= 1
        top = win.sort_values("p").iloc[0]
        assert (top["context"], top["setup"], top["trigger"], top["direction"]) == \
            ("FM-1@H4=1.0", "FM-2@H1", "ENTER_SWEEP", "long")
        assert s["threshold_p"] < 1.0 and s["real_min_positive_p"] <= s["threshold_p"]
        assert {"min_payout_pass", "max_single_payout_usd"} <= set(out["payout"].columns)
        # every stage tested, stages 1-2 kept at most KEEP_MAX per (pair, direction)
        st_df = out["stages"]
        assert set(st_df["stage"]) == set(tr.STAGES)
        assert st_df[st_df["kept"]].groupby(["stage", "pair", "direction"]).size().max() <= tr.KEEP_MAX

    def test_no_edge_no_final_pass(self):
        out = _run(-0.05, 11)
        assert out["summary"]["final_pass"] == 0

    def test_w1_gap_recorded(self):
        out = _run(-0.05, 3)
        g = out["summary"]["w1_gap"]["H4->M15:long"]
        assert g["w1_context_options"] == 0 and g["rows_with_w1_state_per_window"] == [0, 0, 0]
        assert sum(g["rows_per_window"]) == out["summary"]["pool_rows"]["H4->M15:long"]

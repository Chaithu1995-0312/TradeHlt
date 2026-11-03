"""Unused-FM parallel scan — the rule grammar, labels, money and gates in PREREG.md (same folder).

Pure functions. Features come from FeaturePipeline (the repo's feature authority), candles from
research.resample, the walk from multi_tp_walk, money from core.position_sizing, BTC cost and
contract from the sweep-reclaim study (crt_range). Nothing here re-derives a registered formula:
price-unit FMs are only scaled by the pipeline's own absolute ATR (FM-074 ``atr_14_raw``).
"""
from __future__ import annotations

import hashlib
import math
import random
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "userinvestigation" / "btc_crt_range"))
import crt_range as cr  # noqa: E402  (BTC cost 22 bps round trip + research contract)
from core.position_sizing import net_profit_at_target_inr, size_trade_lots, usd_quote_pnl_inr  # noqa: E402
from features.candle_math import total_wick  # noqa: E402
from research.oracle.labeler import Bar  # noqa: E402
from research.oracle.multi_tp_walk import multi_tp_walk  # noqa: E402

# ── Frozen by PREREG.md ──────────────────────────────────────────────────────
TIMEFRAMES = {"H4": 16, "H1": 4}          # M15 children per candle
STOP_ATR = 2.0                             # stop = 2 x atr_14_raw (FM-074, price units)
TP2_R = 2.0                                # TP2 only, no partial (hard rule)
HORIZON_CANDLES = 20                       # time limit, in candles of the timeframe
COST = cr.COST                             # 0.10% fee + 0.01% slippage per side
SPEC = cr.BTC_SPEC
RANDOM_DRAWS = 200
MIN_TRADES = 30
BH_Q = 0.10
BLOCKS = 4

# (fm_id, column, kind). kind: flag -> "true"; price -> column / atr_14_raw, top & bottom third;
# category -> each design-period value (change_of_character's 0 = "no event" is excluded).
CANDIDATES = (
    ("FM-045", "swing_high", "flag"),
    ("FM-046", "swing_low", "flag"),
    ("FM-069", "displacement_flag", "flag"),
    ("FM-002", "candle_range", "price"),
    ("FM-003", "upper_wick", "price"),
    ("FM-004", "lower_wick", "price"),
    ("FM-005", "total_wick", "price"),
    ("FM-040", "true_range", "price"),
    ("FM-084", "trend_strength_raw", "price"),
    ("FM-052", "session", "category"),
    ("FM-083", "change_of_character", "category"),
    ("FM-068", "rsi_state", "category"),
)
EXCLUDE_CATEGORY = {"change_of_character": {0.0}}


def add_total_wick(df):
    """FM-005 is not a pipeline column; computed per row by the registered candle_math function."""
    df["total_wick"] = [total_wick(o, h, l, c) for o, h, l, c in zip(df.open, df.high, df.low, df.close)]
    return df


@dataclass(frozen=True)
class Condition:
    fm_id: str
    column: str
    label: str            # e.g. "top third", "true", "= 2"
    kind: str
    lo: float | None = None
    hi: float | None = None
    value: float | None = None

    @property
    def cid(self) -> str:
        return f"{self.fm_id}:{self.column}:{self.label}"

    def mask(self, df):
        if self.kind == "flag":
            return df[self.column] > 0
        if self.kind == "category":
            return df[self.column] == self.value
        x = df[self.column] / df["atr_14_raw"]
        return (x >= self.lo) if self.lo is not None else (x <= self.hi)


def conditions(design_df) -> list[Condition]:
    """The fixed grammar. Thresholds and category lists come from the design period only."""
    out = []
    for fm, col, kind in CANDIDATES:
        if kind == "flag":
            out.append(Condition(fm, col, "true", kind))
        elif kind == "price":
            x = (design_df[col] / design_df["atr_14_raw"]).dropna().sort_values().to_numpy()
            q33, q67 = x[int(len(x) / 3)], x[int(2 * len(x) / 3)]
            out.append(Condition(fm, col, "top third", kind, lo=float(q67)))
            out.append(Condition(fm, col, "bottom third", kind, hi=float(q33)))
        else:
            for v in sorted(set(design_df[col].dropna().unique()) - EXCLUDE_CATEGORY.get(col, set())):
                out.append(Condition(fm, col, f"= {v:g}", kind, value=float(v)))
    return out


def entries(mask) -> list[int]:
    """Row positions where the condition turns true (true now, false on the previous candle)."""
    m = mask.fillna(False).to_numpy()
    return [i for i in range(len(m)) if m[i] and (i == 0 or not m[i - 1])]


# ── Labels: one TP2-only walk per candle and direction ────────────────────────

def walk_one(entry, side, risk, m15_bars, pos, horizon):
    s = 1.0 if side == "long" else -1.0
    o = multi_tp_walk(entry, side, entry - s * risk, entry + s * risk, entry + s * TP2_R * risk,
                      m15_bars[pos + 1:pos + 1 + horizon], entry_index=pos, partial_fraction=0.0,
                      trail_fraction=None, max_forward=horizon)
    return o.rr_gross, o.duration_candles, o.exit_kind


def money(entry, risk, budget, min_net, fx, tax):
    """Fees inside the stop (user 2026-11-01). Returns (lots, cost_price) or (None, cost) if skipped."""
    c = COST.cost_r(entry, risk) * risk
    lots, _ = size_trade_lots(budget, fx, risk + c, SPEC["contract_size"], SPEC["lot_step"],
                              SPEC["lot_min"], SPEC["lot_max"])
    if lots is None or net_profit_at_target_inr(
            target_move_per_unit=TP2_R * risk, round_trip_cost_per_unit=c, contract_size=SPEC["contract_size"],
            lots=lots, usd_inr_rate=fx, tax_rate=tax) < min_net:
        return None, c
    return lots, c


def net_r(rg, entry, risk, lots, c, budget, fx):
    """Rupee result before tax / stop budget: 1R = everything a full stop loses."""
    return usd_quote_pnl_inr(rg * risk - c, SPEC["contract_size"], lots, fx) / budget


# ── Rules: one trade at a time, skipped alerts do not block ──────────────────

def run_rule(entry_rows, labels, side, tax, budget):
    """`labels`: dict of arrays keyed by column, indexed by candle row. Returns the trade list."""
    busy, trades = -1, []
    for i in entry_rows:
        if labels["m15_pos"][i] <= busy or not labels["admitted"][i]:
            continue
        rn = labels[f"rn_{side}"][i]
        busy = labels["m15_pos"][i] + labels[f"dur_{side}"][i]
        pre = rn * budget
        trades.append(dict(row=i, ts=labels["ts"][i], rn=rn, inr=pre * (1 - tax) if pre > 0 else pre,
                           exit=labels[f"exit_{side}"][i], month=labels["ts"][i][:7]))
    return trades


def seed_of(rule_id: str) -> int:
    return int(hashlib.sha256(rule_id.encode()).hexdigest()[:8], 16)


def random_control(trades, pool_by_month, rule_id, draws=RANDOM_DRAWS):
    """Same number of entries per month, drawn from that month's admitted candles, same direction."""
    rng = random.Random(seed_of(rule_id))
    need = {}
    for t in trades:
        need[t["month"]] = need.get(t["month"], 0) + 1
    means = []
    for _ in range(draws):
        vals = []
        for mth, k in need.items():
            pool = pool_by_month.get(mth, [])
            vals += rng.sample(pool, min(k, len(pool)))
        means.append(sum(vals) / len(vals) if vals else 0.0)
    return sorted(means)


def p_value(rule_mean, n, pool):
    """One-sided normal approximation against the direction's admitted-candle pool (for BH)."""
    if n == 0 or len(pool) < 2:
        return 1.0
    mu, sd = statistics.fmean(pool), statistics.pstdev(pool)
    if sd == 0:
        return 1.0
    z = (rule_mean - mu) / (sd / math.sqrt(n))
    return 0.5 * math.erfc(z / math.sqrt(2))


def benjamini_hochberg(pvals: dict, q=BH_Q) -> set:
    order = sorted(pvals.items(), key=lambda kv: kv[1])
    m, cut = len(order), -1
    for k, (_, p) in enumerate(order, 1):
        if p <= q * k / m:
            cut = k
    return {rid for rid, _ in order[:cut]} if cut > 0 else set()


def block_signs(trades, start, end, blocks=BLOCKS):
    """Mean R per equal time block of the period; a block with no trades counts as not positive."""
    span = (end - start) / blocks
    edges = [start + span * b for b in range(blocks + 1)]
    out = []
    for b in range(blocks):
        v = [t["rn"] for t in trades if edges[b] <= t["dt"] < edges[b + 1]]
        out.append(sum(v) / len(v) if v else None)
    return out


def make_bars(m15_candles):
    return [Bar(high=c.high, low=c.low, close=c.close, open=c.open, index=c.index) for c in m15_candles]

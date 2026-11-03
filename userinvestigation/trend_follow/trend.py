"""Donchian trend-following on BTCUSDT, two exits — the rules in PREREG.md (same folder).

Pure functions. Entry geometry is research arithmetic on candle highs/lows declared in PREREG.md;
the TP2 walk is multi_tp_walk (via fm_scan.walk_one), money is core.position_sizing (via fm_scan),
cost and contract are the sweep-reclaim study's.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "fm_scan"))
import fm_scan as fs  # noqa: E402
from core.position_sizing import usd_quote_pnl_inr  # noqa: E402

TIMEFRAMES = {"D1": 96, "H4": 16}        # M15 children per candle
ENTRY_LOOKBACK = 20
EXIT_LOOKBACK = 10
STOP_ATR = 2.0
TP2_R = 2.0
HORIZON_A = 30                           # candles, exit A time limit
HORIZON_B = 250                          # candles, exit B cap
FUNDING_PER_8H = 0.0001
RANDOM_DRAWS = 200


def signals(df) -> list[tuple[int, str]]:
    """Fresh Donchian-20 breakouts: (row, side). Channels use the PREVIOUS candles only."""
    hh = df.high.rolling(ENTRY_LOOKBACK).max().shift(1)
    ll = df.low.rolling(ENTRY_LOOKBACK).min().shift(1)
    up = (df.close > hh).to_numpy()
    dn = (df.close < ll).to_numpy()
    out = []
    for i in range(1, len(df)):
        if up[i] and not up[i - 1]:
            out.append((i, "long"))
        elif dn[i] and not dn[i - 1]:
            out.append((i, "short"))
    return out


def walk_b(i, side, entry, stop, df, m15_bars):
    """Exit B: original stop on M15 children (filled at the stop), else the first candle close beyond
    the opposite 10-candle channel, else the close of candle i + HORIZON_B. Returns (exit_price,
    m15_bars_held, kind). Candle j's channel uses candles j-10..j-1."""
    pos = df.m15_pos.iat[i]
    s = 1.0 if side == "long" else -1.0
    last = min(len(df) - 1, i + HORIZON_B)
    for j in range(i + 1, last + 1):
        for k in range(df.m15_pos.iat[j - 1] + 1, df.m15_pos.iat[j] + 1):
            b = m15_bars[k]
            if (b.low <= stop) if s > 0 else (b.high >= stop):
                return stop, k - pos, "SL_HIT"
        lo = df.low.iloc[j - EXIT_LOOKBACK:j].min()
        hi = df.high.iloc[j - EXIT_LOOKBACK:j].max()
        c = df.close.iat[j]
        if (c < lo) if s > 0 else (c > hi):
            return c, df.m15_pos.iat[j] - pos, "CHANNEL"
    return df.close.iat[last], df.m15_pos.iat[last] - pos, "CAP"


def net_r(rg, entry, risk, lots, cost_price, m15_held, budget, fx):
    """Rupee result before tax / stop budget, after round-trip cost and funding."""
    funding = entry * FUNDING_PER_8H * (m15_held * 0.25) / 8.0
    return usd_quote_pnl_inr(rg * risk - cost_price - funding, fs.SPEC["contract_size"], lots, fx) / budget


def random_direction(rn_long, rn_short, seed, draws=RANDOM_DRAWS) -> list[float]:
    """Mean R per draw when each taken entry gets a random side (same entries, same sizing)."""
    rng = random.Random(seed)
    out = []
    for _ in range(draws):
        v = [a if rng.random() < 0.5 else b for a, b in zip(rn_long, rn_short)]
        out.append(sum(v) / len(v) if v else 0.0)
    return sorted(out)

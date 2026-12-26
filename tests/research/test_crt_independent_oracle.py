"""Second, independent implementation of the CRT calculations, checked against the engine on the
gold chart data in the repository (2026-12-26, owner: "Add 2 to 4 after parity").

The oracle below is written in plain pandas / plain Python from the written rules
(docs/architecture/execution_state_equation.md Card 1 and Card 11), without importing the engine's
helpers. Two separate versions rarely share one bug, so every bar must agree exactly.

Data: MT5 IC Markets M15 (2,645 bars) and native H4 (174 bars), 2026-06-29..08-07, and TradingView
OANDA M15 (2,116 bars), 2026-07-07..08-06, all in broker time (New York + 7 h, the market calendar's
wall clock). Chart captures, not the trading corpus.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from config_layer.crt_engine_v2 import Candle, RangeDetector
from config_layer.parent_crt import ParentCRTTrack
from features.parent_candle import ParentCandleBuilder
from runtime.crt_bar_driver import HTFBuilder

ROOT = Path(__file__).resolve().parents[2]
CAPTURES_SKIP = pytest.mark.skipif(
    not (ROOT / "docs/analysis/evidence/tradingview-replay-day1-2026-10-12/mt5-refetch-M15.csv").exists(),
    reason="chart captures not present")


# ── data ────────────────────────────────────────────────────────────────────────────────────────

def _mt5_m15() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "docs/analysis/evidence/tradingview-replay-day1-2026-10-12/mt5-refetch-M15.csv")
    return df.rename(columns={"raw_server_timestamp": "ts"}).assign(ts=lambda d: pd.to_datetime(d.ts))[
        ["ts", "open", "high", "low", "close"]]


def _mt5_h4() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "docs/analysis/evidence/tradingview-replay-day1-2026-10-12/mt5-refetch-H4.csv")
    return df.rename(columns={"raw_server_timestamp": "ts"}).assign(ts=lambda d: pd.to_datetime(d.ts))[
        ["ts", "open", "high", "low", "close"]]


def _tv_m15() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "docs/analysis/evidence/tradingview-2026-10-12/candle-comparison.csv")
    return pd.DataFrame({"ts": pd.to_datetime(df.broker), "open": df.tv_O, "high": df.tv_H,
                         "low": df.tv_L, "close": df.tv_C})


def _candles(df: pd.DataFrame) -> list[Candle]:
    return [Candle(timestamp=r.ts.to_pydatetime(), open=float(r.open), high=float(r.high), low=float(r.low),
                   close=float(r.close), index=i) for i, r in enumerate(df.itertuples())]


# ── oracle: written from the rules, no engine helpers ───────────────────────────────────────────

def oracle_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    prev_close = df.close.shift(1)
    tr = pd.concat([df.high - df.low, (df.high - prev_close).abs(), (df.low - prev_close).abs()], axis=1).max(axis=1)
    tr.iloc[0] = float("nan")                        # the first bar has no previous close
    atr = tr.rolling(period, min_periods=1).mean()   # mean of what exists, up to `period`
    return atr.fillna(0.0)


def oracle_parents(df: pd.DataFrame, hours: int) -> pd.DataFrame:
    """Bucket on the wall clock (00:00, 04:00, ... for H4; the day for D1), first/max/min/last.
    Buckets the data does not fully cover at either end are dropped."""
    key = df.ts.dt.floor(f"{hours}h")
    g = df.groupby(key).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                            close=("close", "last"), first=("ts", "min"), last=("ts", "max"))
    starts_ok = (g["first"] - g.index) <= pd.Timedelta(hours=1)          # 00:00-01:00 is the daily break
    ends_ok = (g.index + pd.Timedelta(hours=hours) - g["last"]) <= pd.Timedelta(minutes=15)
    ends_ok |= g["last"].dt.strftime("%H:%M") == "23:45"                   # day ends at 23:45
    keep = starts_ok & ends_ok
    return g[keep][["open", "high", "low", "close"]].reset_index(names="ts")


def oracle_crt(df: pd.DataFrame, bias_start: str = "c3_close") -> list[tuple]:
    """C1/C2/C3 per closed candle, the swept side and the bias held after it closes."""
    out, state, ref_h, ref_l, side, sweep_px = [], None, None, None, "", None
    for r in df.itertuples():
        if state is None or state == "C3":
            state, ref_h, ref_l, side, sweep_px = "C1", r.high, r.low, "", None
        elif state == "C1":
            took_high, took_low = r.high > ref_h, r.low < ref_l
            if took_high and not took_low and r.close < ref_h:
                state, side, sweep_px = "C2", "SHORT", r.high
            elif took_low and not took_high and r.close > ref_l:
                state, side, sweep_px = "C2", "LONG", r.low
            else:
                state, ref_h, ref_l, side, sweep_px = "C1", r.high, r.low, "", None
        elif state == "C2":
            up = r.close > r.open and r.close > sweep_px
            down = r.close < r.open and r.close < sweep_px
            if (side == "LONG" and up) or (side == "SHORT" and down):
                state = "C3"
            else:
                state, ref_h, ref_l, side, sweep_px = "C1", r.high, r.low, "", None
        live = state == "C3" or (bias_start == "c2_close" and state == "C2")
        out.append((r.ts.to_pydatetime(), state, side, side if live else "NONE"))
    return out


def engine_crt(candles: list[Candle], bias_start: str = "c3_close") -> list[tuple]:
    role = {"RANGE_C1": "C1", "MANIPULATION_C2": "C2", "DISTRIBUTION_C3": "C3"}
    t, out = ParentCRTTrack(bias_start=bias_start), []
    for c in candles:
        st = t.on_parent_close(c)
        out.append((c.timestamp, role[st.name], t.sweep.direction.name if t.sweep else "", t.bias.name))
    return out


# ── engine vs oracle ────────────────────────────────────────────────────────────────────────────

@CAPTURES_SKIP
def test_atr_every_bar_mt5_m15():
    df = _mt5_m15()
    bars = _candles(df)
    det = RangeDetector(None)
    engine = [det.compute_atr(bars[max(0, i - 15):i + 1], 14) if i >= 15 else det.compute_atr(bars[:i + 1], 14)
              for i in range(len(bars))]
    oracle = oracle_atr(df).tolist()
    diffs = [(i, e, o) for i, (e, o) in enumerate(zip(engine, oracle)) if abs(e - o) > 1e-9]
    assert not diffs, diffs[:5]
    assert len(engine) == 2645


@CAPTURES_SKIP
@pytest.mark.parametrize("rule, hours", [("H4", 4), ("D1", 24)])
def test_parent_candles_mt5_and_tradingview(rule, hours):
    for df in (_mt5_m15(), _tv_m15()):
        b, engine = ParentCandleBuilder(rule, keep=10_000), {}
        for c in _candles(df):
            b.push(c)
        for p in b.parent_history:
            engine[p.timestamp] = (p.open, p.high, p.low, p.close)
        oracle = {r.ts.to_pydatetime(): (r.open, r.high, r.low, r.close) for r in oracle_parents(df, hours).itertuples()}
        common = set(engine) & set(oracle)
        assert len(common) >= len(oracle) - 1                       # the engine holds back the last open period
        assert all(engine[k] == oracle[k] for k in common)


@CAPTURES_SKIP
def test_native_mt5_h4_equals_the_oracle_h4():
    oracle = oracle_parents(_mt5_m15(), 4).set_index("ts")
    native = _mt5_h4().set_index("ts")
    common = oracle.index.intersection(native.index)
    assert len(common) == 173
    assert (oracle.loc[common] == native.loc[common]).all().all()


@CAPTURES_SKIP
@pytest.mark.parametrize("bias_start", ["c3_close", "c2_close"])
def test_crt_labels_every_parent_candle(bias_start):
    frames = {"mt5 native H4": _mt5_h4(), "tv H4": oracle_parents(_tv_m15(), 4),
              "mt5 D1": oracle_parents(_mt5_m15(), 24), "tv D1": oracle_parents(_tv_m15(), 24)}
    for name, df in frames.items():
        assert engine_crt(_candles(df), bias_start) == oracle_crt(df, bias_start), name


@CAPTURES_SKIP
def test_reset_range_window_is_the_previous_h4_candle():
    """Fix 2: at each calendar H4 flip, the HTF window handed to the engine has the high and low of
    the H4 candle that just closed."""
    df = _mt5_m15()
    oracle = oracle_parents(df, 4).set_index("ts")
    htf, seen = HTFBuilder(16, "XAUUSD", clock_basis="calendar", calendar_rule="H4"), 0
    for c in _candles(df):
        if htf.push(c):
            w = htf.completed_window
            start = w[0].timestamp.replace(minute=0, hour=w[0].timestamp.hour // 4 * 4)
            if start in oracle.index:
                assert (max(x.high for x in w), min(x.low for x in w)) == (oracle.loc[start, "high"], oracle.loc[start, "low"])
                assert c not in w                                      # never the current bar
                seen += 1
    assert seen >= 170

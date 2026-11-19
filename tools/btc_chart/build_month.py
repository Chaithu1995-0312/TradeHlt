"""One-month BTCUSDT cards comparison.

Live FeaturePipeline (schema 9.0). Window is the last month in the reviewed
Binance file: 2026-09-08 00:00 through 2026-10-08 23:45 UTC.

Volume is Binance base size on the canonical `volume` column. MT5 BTCUSD tick
counts are joined on canonical UTC and kept on `mt5_tick_count`. The XAU
measured dollar cost is not used. The pay section uses the flat 12 bps ruler
in execution.primitives.costs, on the same 1-ATR stop / 2-ATR target / 16-bar shape as
the gold page.

Observation only. No production authority.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "xau_chart"))

from data_ingestion.corpus_store import load as corpus_load  # noqa: E402
from features.feature_pipeline import FeaturePipeline  # noqa: E402
from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, SCHEMA_VERSION  # noqa: E402
from execution.primitives.costs import DEFAULT_ROUND_TRIP_BPS, CostModel  # noqa: E402
import amd_btc  # noqa: E402
import smc_zone_prices as SZ  # noqa: E402

BINANCE = ROOT / "data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv"
MT5 = ROOT / "data/research/btc_mt5_pool_20261014/BTCUSD_M15.csv"
MONTH_START = pd.Timestamp("2026-09-08 00:00:00")
MONTH_END = pd.Timestamp("2026-10-08 23:45:00")
CONTEXT_START = pd.Timestamp("2026-08-20 00:00:00")
STOP, TGT, H = 1.0, 2.0, 16
TICK = 0.01
COST = CostModel(round_trip_bps=DEFAULT_ROUND_TRIP_BPS)
PATTERNS = (
    "hammer", "shooting_star", "doji_material", "engulfing_bull", "engulfing_bear",
    "pin_lower", "pin_upper", "inside_bar", "morning_star", "higher_low", "lower_high",
    "sideways", "rejection_bull_present", "rejection_bear_present",
)


def _frame(path: Path, instrument: str) -> pd.DataFrame:
    admitted = corpus_load(path, instrument=instrument, timeframe="M15", sequence_check=False)
    df = admitted.frame(parse_dates=["timestamp"]).copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    if getattr(df["timestamp"].dt, "tz", None) is not None:
        df["timestamp"] = df["timestamp"].dt.tz_convert("UTC").dt.tz_localize(None)
    return df.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)


def _nz(s: pd.Series) -> int:
    return int((pd.to_numeric(s, errors="coerce").fillna(0) != 0).sum())


def _pay(df: pd.DataFrame) -> tuple[dict, list[dict]]:
    c = df["close"].to_numpy(float)
    h = df["high"].to_numpy(float)
    lo = df["low"].to_numpy(float)
    ts = df["timestamp"]
    atr_abs = df["atr"].to_numpy(float) * c
    n = len(c)
    out = {}
    long_rows: list[dict] = []
    for name, sgn in (("long", 1.0), ("short", -1.0)):
        gross, net, wins = [], [], []
        for i in range(n):
            a, e = atr_abs[i], c[i]
            if not (a > 0) or i + H >= n:
                continue
            g = None
            for j in range(i + 1, i + H + 1):
                hit_stop = lo[j] <= e - STOP * a if sgn > 0 else h[j] >= e + STOP * a
                hit_tgt = h[j] >= e + TGT * a if sgn > 0 else lo[j] <= e - TGT * a
                if hit_stop:
                    g = -1.0
                    break
                if hit_tgt:
                    g = TGT / STOP
                    break
            if g is None:
                g = sgn * (c[i + H] - e) / (STOP * a)
            cost_r = COST.cost_r(e, STOP * a)
            # A 2 ATR target clears the flat ruler when its price distance
            # exceeds the round-trip price cost (12 bps of the entry).
            target_clears = (TGT * a) > (DEFAULT_ROUND_TRIP_BPS / 10_000.0) * e
            gross.append(g)
            net.append(g - cost_r)
            wins.append(1.0 if g == TGT / STOP and target_clears else 0.0)
            if name == "long":
                if g == -1.0:
                    result = "stop"
                elif g == TGT / STOP:
                    result = "target"
                else:
                    result = "mtm"
                long_rows.append({
                    "timestamp": ts.iloc[i].strftime("%Y-%m-%d %H:%M"),
                    "entry": e,
                    "sl": e - STOP * a,
                    "tp": e + TGT * a,
                    "result": result,
                    "gross_r": g,
                    "net_r": g - cost_r,
                    "target_clears": bool(target_clears),
                })
        g_arr, n_arr, w_arr = map(np.asarray, (gross, net, wins))
        out[name] = {
            "n": int(len(g_arr)),
            "win_rate": float(w_arr.mean()) if len(w_arr) else None,
            "gross_r": float(g_arr.mean()) if len(g_arr) else None,
            "net_r": float(n_arr.mean()) if len(n_arr) else None,
        }
    return out, long_rows


def _oracle(bars: list[list]) -> dict:
    def chain(direction: str) -> list:
        trades, i, n = [], 0, len(bars)
        while i < n - 1:
            entry = bars[i][4]
            fut = bars[i + 1:]
            if direction == "long":
                best = max(x[2] for x in fut)
                j = next(k for k, x in enumerate(fut) if x[2] == best)
                worst = min(x[3] for x in fut[: j + 1])
                tp, sl = best, min(entry, worst) - TICK
            else:
                best = min(x[3] for x in fut)
                j = next(k for k, x in enumerate(fut) if x[3] == best)
                worst = max(x[2] for x in fut[: j + 1])
                tp, sl = best, max(entry, worst) + TICK
            reward, risk = abs(tp - entry), abs(entry - sl)
            cost_px = (DEFAULT_ROUND_TRIP_BPS / 10_000.0) * entry
            if reward - cost_px <= 0 or risk <= 0:
                i += 1
                continue
            jb = i + 1 + j
            trades.append({
                "dir": direction,
                "entry_t": bars[i][0],
                "exit_t": bars[jb][0],
                "entry": entry,
                "sl": sl,
                "tp": tp,
                "R_gross": round(reward / risk, 2),
                "R_net": round((reward - cost_px) / risk, 2),
            })
            i = jb
        return trades

    out = {}
    for direction in ("long", "short"):
        trades = chain(direction)
        out[direction] = {
            "n": len(trades),
            "max_gross_r": max((t["R_gross"] for t in trades), default=None),
            "trades": trades,
        }
    return out


def _link_longs(oracle_trades: list[dict], bar_rows: list[dict]) -> list[dict]:
    """Join each hindsight long to the every-bar long on the same entry time."""
    by_ts = {row["timestamp"]: row for row in bar_rows}
    linked = []
    for trade in oracle_trades:
        bar = by_ts.get(trade["entry_t"])
        linked.append({
            "entry_t": trade["entry_t"],
            "exit_t": trade["exit_t"],
            "entry": trade["entry"],
            "oracle_sl": trade["sl"],
            "oracle_tp": trade["tp"],
            "oracle_R_gross": trade["R_gross"],
            "oracle_R_net": trade["R_net"],
            "bar_sl": None if bar is None else bar["sl"],
            "bar_tp": None if bar is None else bar["tp"],
            "bar_result": None if bar is None else bar["result"],
            "bar_gross_r": None if bar is None else bar["gross_r"],
            "bar_net_r": None if bar is None else bar["net_r"],
        })
    return linked


def _last_day(info: list, states, raw: pd.DataFrame) -> dict:
    month_days = [d for d in info if MONTH_START.date().isoformat() <= d["day"] <= MONTH_END.date().isoformat()]
    if not month_days:
        return {}
    day = month_days[-1]
    counts: dict[str, int] = {}
    ts = raw["timestamp"]
    mask = (ts >= MONTH_START) & (ts <= MONTH_END)
    for i in raw.index[mask]:
        name = states[i] or "NONE"
        counts[name] = counts.get(name, 0) + 1
    events = []
    for kind, t, dr in day["events"]:
        events.append([kind, str(raw["timestamp"].iloc[t]), int(dr)])
    return {
        "day": day["day"],
        "state_counts": counts,
        "P0": day["P0"],
        "PDH": day["PDH"],
        "PDL": day["PDL"],
        "D1_ATR": day["D1_ATR"],
        "events": events,
        "n_days": len(month_days),
    }


def build() -> dict:
    print("load binance", BINANCE, flush=True)
    spot = _frame(BINANCE, "BTCUSDT")
    print("load mt5", MT5, flush=True)
    cfd = _frame(MT5, "BTCUSD")
    ticks = cfd[["timestamp", "volume"]].rename(columns={"volume": "mt5_tick_count"})
    ctx = spot[(spot["timestamp"] >= CONTEXT_START) & (spot["timestamp"] <= MONTH_END)].copy()
    ctx = ctx.merge(ticks, on="timestamp", how="left")
    month_mask = (ctx["timestamp"] >= MONTH_START) & (ctx["timestamp"] <= MONTH_END)
    matched = int(ctx.loc[month_mask, "mt5_tick_count"].notna().sum())
    month_n_raw = int(month_mask.sum())
    print(f"context {len(ctx)} month raw {month_n_raw} tick matches {matched}", flush=True)

    pipe_df = ctx[["timestamp", "open", "high", "low", "close", "volume", "mt5_tick_count"]].copy()
    pipe_df.attrs["instrument"] = "BTCUSDT"
    print("feature pipeline", flush=True)
    enriched, vectors = FeaturePipeline(pipe_df).run()
    if "mt5_tick_count" not in enriched.columns:
        raise SystemExit("pipeline dropped mt5_tick_count")
    if "volume" not in CANONICAL_FEATURES or "mt5_tick_count" in CANONICAL_FEATURES:
        raise SystemExit("volume slot identity drifted")
    both = enriched["mt5_tick_count"].notna()
    same = int((enriched.loc[both, "volume"] == enriched.loc[both, "mt5_tick_count"]).sum())
    month = enriched[(enriched["timestamp"] >= MONTH_START) & (enriched["timestamp"] <= MONTH_END)].reset_index(drop=True)
    print(f"pipeline rows {len(enriched)} vectors {vectors.shape} month {len(month)} identical vol/tick {same}", flush=True)

    raw = ctx.reset_index(drop=True)
    raw["utc"] = raw["timestamp"]
    print("amd", flush=True)
    states, _triggers, info, asia_end = amd_btc.run(raw)
    amd = _last_day(info, states, raw)
    amd["asia_end_hour_utc"] = asia_end

    print("smc", flush=True)
    zp, k, mw = SZ.zone_prices(raw[["timestamp", "open", "high", "low", "close"]])
    by_ts = {raw["timestamp"].iloc[i]: zp[i] for i in range(len(raw))}
    mis = {kk: 0 for kk in SZ.KINDS}
    checked = 0
    for _, row in month.iterrows():
        rec = by_ts.get(row["timestamp"])
        if rec is None:
            continue
        atr_abs = float(row["atr"]) * float(row["close"])
        rebuilt = SZ.parity(rec, float(row["close"]), atr_abs)
        checked += 1
        for kk, feat in (("ob", "order_block_distance"), ("fvg", "fvg_distance"),
                         ("brk", "breaker_distance"), ("mit", "mitigation_block_distance")):
            if abs(rebuilt[kk] - float(row[feat])) > 1e-3:
                mis[kk] += 1
    last_rec = by_ts.get(month["timestamp"].iloc[-1], {})

    def zone_pair(key):
        z = last_rec.get(key)
        if not z:
            return None
        return [round(float(z[0]), 2), round(float(z[1]), 2)]

    print("pay", flush=True)
    pay, long_rows = _pay(month)
    bars = []
    for _, row in month.iterrows():
        bars.append([
            row["timestamp"].strftime("%Y-%m-%d %H:%M"),
            float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"]),
        ])
    oracle = _oracle(bars)
    linked_longs = _link_longs(oracle["long"].pop("trades"), long_rows)
    oracle["short"].pop("trades")
    last = month.iloc[-1]
    o, h, l, c = map(float, (last["open"], last["high"], last["low"], last["close"]))
    body = abs(c - o)
    rng = h - l
    lower = min(o, c) - l
    upper = h - max(o, c)
    active = (ROOT / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    counts = {name: _nz(month[name]) for name in (
        "higher_high", "lower_low", "higher_low", "lower_high", "break_of_structure",
        "change_of_character", "liquidity_sweep", "sweep_detected", "inside_bar",
        "disp_strength",
    ) if name in month.columns}
    counts.update({name: _nz(month[name]) for name in PATTERNS if name in month.columns})
    present = [name for name in PATTERNS if name in CANONICAL_FEATURES]
    missing = [name for name in PATTERNS if name not in CANONICAL_FEATURES]
    last24 = bars[-24:]
    summary = {
        "meta": {
            "symbol": "BTCUSDT",
            "timeframe": "M15",
            "clock": "binance_utc",
            "window": [str(MONTH_START), str(MONTH_END)],
            "month_bars": int(len(month)),
            "month_raw_bars": month_n_raw,
            "context_bars": int(len(ctx)),
            "schema_version": SCHEMA_VERSION,
            "schema_hash": SCHEMA_HASH,
            "n_features": len(CANONICAL_FEATURES),
            "vector_shape": list(vectors.shape),
            "active_version": active,
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "binance_path": str(BINANCE),
            "mt5_path": str(MT5),
        },
        "volume": {
            "canonical_column": "volume",
            "canonical_meaning": "Binance base-asset size",
            "tick_column": "mt5_tick_count",
            "tick_meaning": "MT5 BTCUSD CFD tick count, joined on canonical UTC",
            "month_tick_matches": matched,
            "month_raw_bars": month_n_raw,
            "rows_where_values_equal": same,
            "in_canonical_vector": False,
        },
        "cost": {
            "ruler": "execution.primitives.costs.CostModel",
            "round_trip_bps": DEFAULT_ROUND_TRIP_BPS,
            "stop_atr": STOP,
            "target_atr": TGT,
            "horizon_bars": H,
            "xau_dollars_reused": False,
        },
        "pay": pay,
        "oracle": oracle,
        "amd": {
            "asia_end_hour_utc": amd.get("asia_end_hour_utc"),
            "n_days": amd.get("n_days"),
            "state_counts": amd.get("state_counts"),
            "last_day": {k: amd.get(k) for k in ("day", "P0", "PDH", "PDL", "D1_ATR", "events")},
        },
        "smc": {
            "k": k,
            "max_window": mw,
            "parity_checked": checked,
            "parity_mismatch": mis,
            "end": {
                "ob": zone_pair("ob"),
                "fvg": zone_pair("fvg"),
                "brk": zone_pair("brk"),
                "mit": zone_pair("mit"),
                "rb_bull": zone_pair("rb_bull"),
                "rb_bear": zone_pair("rb_bear"),
            },
        },
        "counts": counts,
        "patterns_present": present,
        "patterns_absent": missing,
        "linked_longs": linked_longs,
        "long_row_count": len(long_rows),
        "last_bar": {
            "timestamp": str(last["timestamp"]),
            "open": o, "high": h, "low": l, "close": c,
            "body": body, "range": rng, "lower_wick": lower, "upper_wick": upper,
            "body_ratio": float(last["body_ratio"]),
            "atr": float(last["atr"]),
            "atr_price": float(last["atr"]) * c,
            "volume": float(last["volume"]),
            "mt5_tick_count": None if pd.isna(last["mt5_tick_count"]) else float(last["mt5_tick_count"]),
            "break_of_structure": float(last["break_of_structure"]),
            "change_of_character": float(last["change_of_character"]),
            "higher_high": float(last["higher_high"]),
            "lower_low": float(last["lower_low"]),
            "liquidity_sweep": float(last["liquidity_sweep"]),
            "hammer": float(last["hammer"]) if "hammer" in last else None,
            "shooting_star": float(last["shooting_star"]) if "shooting_star" in last else None,
            "doji_material": float(last["doji_material"]) if "doji_material" in last else None,
            "pin_lower": float(last["pin_lower"]) if "pin_lower" in last else None,
            "inside_bar": float(last["inside_bar"]) if "inside_bar" in last else None,
        },
        "last24": last24,
        "_long_rows": long_rows,
    }
    return summary


def _r(x, n=4):
    if x is None:
        return "—"
    return f"{x:.{n}f}"


def _px(value) -> str:
    if value is None:
        return "—"
    return f"{float(value):.2f}"


def _linked_table(rows: list[dict]) -> str:
    body = []
    for rec in rows:
        body.append(
            "<tr>"
            f"<td>{rec['entry_t']}</td><td>{rec['exit_t']}</td>"
            f"<td>{_px(rec['entry'])}</td>"
            f"<td>{_px(rec['oracle_tp'])}</td><td>{_px(rec['oracle_sl'])}</td>"
            f"<td>{_px(rec['bar_tp'])}</td><td>{_px(rec['bar_sl'])}</td>"
            f"<td>{rec['bar_result'] or '—'}</td>"
            "</tr>"
        )
    joined = "\n".join(body)
    return (
        "<table><thead><tr><th>Entry time</th><th>Oracle exit</th><th>Entry</th>"
        "<th>Oracle TP</th><th>Oracle SL</th><th>Every-bar TP</th><th>Every-bar SL</th>"
        "<th>Every-bar result</th></tr></thead><tbody>"
        f"{joined}</tbody></table>"
    )


def write_html(summary: dict, path: Path) -> None:
    m = summary["meta"]
    v = summary["volume"]
    pay = summary["pay"]
    last = summary["last_bar"]
    amd = summary["amd"]
    smc = summary["smc"]
    counts = summary["counts"]
    end = smc["end"]
    pdl = amd["last_day"].get("PDL")
    pdh = amd["last_day"].get("PDH")
    events = amd["last_day"].get("events") or []
    event_txt = ", ".join(f"{e[0]} {e[1][11:16]} ({e[2]:+d})" for e in events) or "none"
    bars_js = json.dumps([[b[0][11:16], b[1], b[2], b[3], b[4]] for b in summary["last24"]])
    pdl_js = "null" if pdl is None else f"{float(pdl):.2f}"
    rb = end.get("rb_bull")
    rb_js = "null" if not rb else json.dumps(rb)
    o, h, l, c = (float(last[k]) for k in ("open", "high", "low", "close"))
    body = float(last["body"])
    rng = float(last["range"]) or 1.0
    lower = float(last["lower_wick"])
    upper = float(last["upper_wick"])
    hammer_need = 2.0 * body
    pin_max = 0.25 * rng
    page = f"""<!doctype html><html><head><meta charset=utf8>
<title>Cards vs BTCUSDT month</title>
<style>
:root {{ --bg:#eef0f4; --surface:#fff; --rule:#e3e7ef; --ink:#151a24; --muted:#5b6475; --pen:#2743c9; --up:#14965a; --down:#d23a3a; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui, sans-serif; padding:24px 16px 48px; }}
.wrap {{ max-width:1040px; margin:0 auto; display:flex; flex-direction:column; gap:18px; }}
h1 {{ font-size:1.8rem; margin:0; }} h2 {{ margin:0; }}
table {{ border-collapse:collapse; width:100%; font-size:.9rem; background:var(--surface); }}
th,td {{ text-align:left; vertical-align:top; padding:8px 10px; border-bottom:1px solid var(--rule); }}
.st {{ font:600 .72rem ui-monospace,monospace; padding:2px 6px; border-radius:4px; }}
.ok {{ background:#e3f4ea; color:#0f6b40; }} .part {{ background:#fff1d6; color:#7a5300; }}
.no {{ background:#fde6e6; color:#a12828; }} .only {{ background:#e6eafc; color:#2743c9; }}
.cols {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:12px; }}
.cols article, .warn, ol li {{ background:var(--surface); border:1px solid var(--rule); border-radius:8px; padding:12px 14px; }}
.warn {{ background:#fff4dc; }}
svg text {{ font:11px ui-monospace,monospace; fill:#5b6475; }}
</style></head><body><div class="wrap">
<header>
<p style="letter-spacing:.12em;text-transform:uppercase;color:var(--pen);font:500 .72rem ui-monospace,monospace">Comparison · BTCUSDT M15 · {m['window'][0][:10]} – {m['window'][1][:10]} UTC</p>
<h1>The study cards, held up against one month of BTCUSDT</h1>
<p style="color:var(--muted)">Same card list as the gold page. This page measures Binance BTCUSDT spot for one month through the live feature pipeline. MT5 enters only as a separate tick-count column.</p>
</header>
<section>
<h2>What was measured</h2>
<ul>
<li>Spot file <code>{m['binance_path']}</code>, clock <code>{m['clock']}</code>. Month bars after warm-up: <b>{m['month_bars']}</b>. Schema <b>{m['schema_version']}</b>, {m['n_features']} features, hash <code>{m['schema_hash']}</code>. Active config <code>{m['active_version']}</code>.</li>
<li>Tick file <code>{m['mt5_path']}</code> is BTCUSD CFD, clock <code>mt5_icmarkets_xau</code>, converted to UTC by the corpus loader. Matches on the month: <b>{v['month_tick_matches']}</b> of {v['month_raw_bars']} raw bars. Rows where the two numbers are equal: <b>{v['rows_where_values_equal']}</b>.</li>
<li><code>volume</code> is Binance base size and is the canonical slot. <code>mt5_tick_count</code> is stored beside it and is not a canonical slot. <code>volume_ratio</code> is computed from Binance volume.</li>
<li>Cost ruler: flat <b>{summary['cost']['round_trip_bps']:.0f} bps</b> round trip (<code>execution.primitives.costs.CostModel</code>). The gold $0.26/oz model is not used. Stop 1 ATR, target 2 ATR, horizon 16 bars. The last 16 bars of the file cannot finish that walk.</li>
<li>The live ASIA window is 00:00–{amd.get('asia_end_hour_utc')}:00 UTC and overlaps LONDON from 07:00. The day-state uses that ASIA end as one pool boundary. It does not split the overlap into a second label.</li>
<li>Built {m['generated_utc']}.</li>
</ul>
</section>
<section>
<h2>Card by card</h2>
<table><thead><tr><th>Card</th><th>Idea</th><th>On this month</th><th>Status</th></tr></thead><tbody>
<tr><td>01</td><td>Candle anatomy</td><td>Last bar body {body:.2f} of range {rng:.2f}, body_ratio {_r(last['body_ratio'])}. atr column { _r(last['atr'], 6) } (close-relative); price ATR {_r(last['atr_price'], 2)}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>02</td><td>Buyers vs sellers</td><td>Colour, body, disp_strength, momentum_score on every bar. Active config normalization_basis is atr_absolute.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>03</td><td>Hammer</td><td>Column hammer is on. Non-zero on {counts.get('hammer', 0)} of {m['month_bars']} bars. Last bar flag {last['hammer']}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>04</td><td>Shooting star</td><td>Column shooting_star is on. Non-zero on {counts.get('shooting_star', 0)} bars. Last bar flag {last['shooting_star']}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>05</td><td>Doji</td><td>Column doji_material is on. Non-zero on {counts.get('doji_material', 0)} bars. Last bar flag {last['doji_material']}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>06</td><td>Confirmation candles</td><td>engulfing_bull {counts.get('engulfing_bull', 0)}, engulfing_bear {counts.get('engulfing_bear', 0)}, pin_lower {counts.get('pin_lower', 0)}, pin_upper {counts.get('pin_upper', 0)}, morning_star {counts.get('morning_star', 0)}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>07</td><td>Reversal signals</td><td>The pattern columns above are the reversal names on the live vector. Last bar hammer {last['hammer']}, pin_lower {last['pin_lower']}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>08</td><td>Highs and lows</td><td>higher_high {counts.get('higher_high', 0)}, lower_low {counts.get('lower_low', 0)}, higher_low {counts.get('higher_low', 0)}, lower_high {counts.get('lower_high', 0)}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>09</td><td>BOS and CHoCH</td><td>break_of_structure non-zero {counts.get('break_of_structure', 0)}, change_of_character non-zero {counts.get('change_of_character', 0)}. Last bar BOS {last['break_of_structure']}, CHoCH {last['change_of_character']}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>10</td><td>Support and resistance</td><td>liquidity_sweep non-zero {counts.get('liquidity_sweep', 0)}, sweep_detected {counts.get('sweep_detected', 0)}. Last AMD day PDH {_r(pdh, 2)} PDL {_r(pdl, 2)}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>11</td><td>Fair value gap</td><td>SMC parity mismatches {json.dumps(smc['parity_mismatch'])} over {smc['parity_checked']} bars. Open FVG at the end: {end.get('fvg')}.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>12</td><td>Entry confirmations</td><td>inside_bar {counts.get('inside_bar', 0)}. Momentum and breakout columns are on the vector. The pay test below is every bar, not a pattern entry.</td><td><span class="st ok">SHOWN</span></td></tr>
<tr><td>13</td><td>Risk</td><td>Every-bar 1:2 after 12 bps: long net {_r(pay['long']['net_r'])} R (gross {_r(pay['long']['gross_r'])}, win {_r(pay['long']['win_rate'])}, n {pay['long']['n']}); short net {_r(pay['short']['net_r'])} R (gross {_r(pay['short']['gross_r'])}, win {_r(pay['short']['win_rate'])}, n {pay['short']['n']}). Card 1:3 is not this test.</td><td><span class="st part">PARTLY</span></td></tr>
<tr><td>—</td><td>BTC day-state</td><td>Separate from gold AMD. Asia pool ends at {amd.get('asia_end_hour_utc')}:00 UTC. Days with a 00:00 bar are kept, including weekends. Pivot marks inside a day use the gold tool's centered 5-bar window. Month state counts {json.dumps(amd.get('state_counts'))}. Last day {amd['last_day'].get('day')}: {event_txt}.</td><td><span class="st only">PAGE ONLY</span></td></tr>
<tr><td>—</td><td>Oracle trades</td><td>Hindsight chain, kept when the excursion clears 12 bps. The stop is 0.01 beyond the best price that still reaches the target, so a path that barely goes against the entry prints a very large R. Long {summary['oracle']['long']['n']} (max gross R {summary['oracle']['long']['max_gross_r']}), short {summary['oracle']['short']['n']} (max gross R {summary['oracle']['short']['max_gross_r']}). Each long is joined to the every-bar levels on the same entry bar in the table below.</td><td><span class="st only">PAGE ONLY</span></td></tr>
<tr><td>—</td><td>Two volume series</td><td>Last bar Binance volume {_r(last['volume'], 4)}, MT5 tick count {_r(last['mt5_tick_count'], 0)}.</td><td><span class="st only">PAGE ONLY</span></td></tr>
</tbody></table>
</section>
<div class="cols">
<article><h2>Agree</h2><p>Structure, levels, fair-value gaps, and the candle-pattern columns are on the live vector. SMC distances were rebuilt from the same zone walk the gold page uses. Mismatches: {json.dumps(smc['parity_mismatch'])}.</p></article>
<article><h2>Part ways</h2><p>The pay numbers are this month of BTCUSDT under 12 bps, not the gold page's two-year $0.26 result. Long net {_r(pay['long']['net_r'])} R, short net {_r(pay['short']['net_r'])} R. Gross sits beside them so the cost's size is visible.</p></article>
<article><h2>BTC-specific</h2><p>Day-state Asia end is the live feature session, not gold's 06:00. Weekend UTC days stay in. Tick count is a second column from the BTCUSD CFD file. It is not renamed to volume.</p></article>
</div>
<section>
<h2>The last bar</h2>
<p style="color:var(--muted)">{last['timestamp']} UTC, close {c:.2f}. Last 24 M15 bars. Previous-day low and the bullish rejection block are drawn when the month's last day has them. This describes the bar.</p>
<div><svg id="lastbars" viewBox="0 0 760 300" width="100%"></svg></div>
<ol>
<li><b>Structure.</b> Last bar higher_high {last['higher_high']}, lower_low {last['lower_low']}, BOS {last['break_of_structure']}, CHoCH {last['change_of_character']}. Cards 08, 09.</li>
<li><b>Levels.</b> Last day PDH {_r(pdh, 2)}, PDL {_r(pdl, 2)}. Sweep flag on the last bar: {last['liquidity_sweep']}. End zones OB {end.get('ob')}, FVG {end.get('fvg')}, breaker {end.get('brk')}. Cards 10, 11.</li>
<li><b>The candle.</b> O {o:.2f} H {h:.2f} L {l:.2f} C {c:.2f}. Lower wick {lower:.2f}, body {body:.2f}, upper wick {upper:.2f}. A hammer needs a lower wick of at least 2× body ({hammer_need:.2f}). A pin bar needs body at most 25% of range ({pin_max:.2f}). Pipeline hammer flag {last['hammer']}, pin_lower {last['pin_lower']}. Cards 01, 03.</li>
<li><b>Confirmation.</b> Pattern columns are on this page. The window ends on this bar, so the next bar is outside the month. Cards 06, 07, 12.</li>
<li><b>Risk.</b> 1-ATR stop about {_r(last['atr_price'], 2)} price units, 2-ATR target about {_r(2*last['atr_price'], 2)}. Round-trip cost at this close is {DEFAULT_ROUND_TRIP_BPS:.0f} bps, about {_r(c * DEFAULT_ROUND_TRIP_BPS / 10_000.0, 2)} price units. Card 13.</li>
</ol>
</section>
<section>
<h2>Longs, entry, TP, SL</h2>
<p style="color:var(--muted)">Both long books share the entry close. The every-bar book places SL one ATR under that close and TP two ATR above it, then walks 16 bars. The oracle book places TP at the furthest later high and SL 0.01 beyond the lowest low on the way there. {summary.get('long_row_count', 0)} every-bar longs are in <code>tools/btc_chart/btc_month_longs_every_bar.csv</code>. The {summary['oracle']['long']['n']} oracle longs are joined below and in <code>tools/btc_chart/btc_month_longs_linked.csv</code>.</p>
{_linked_table(summary.get('linked_longs') or [])}
</section>
<div class="warn"><b>One month, one feed, teaching comparison.</b> These counts are the month above. They are not a two-year gold result and they are not a promotion case. Oracle trades are hindsight. The 12 bps ruler is the repo's flat crypto cost, not a measured Binance fee schedule.</div>
</div>
<script>
const bars={bars_js};
const pdl={pdl_js};
const rb={rb_js};
const W=760,H=300,L=64,Rm=16,T=16,B=34;
const lows=bars.map(b=>b[3]), highs=bars.map(b=>b[2]);
let lo=Math.min(...lows), hi=Math.max(...highs);
if(pdl!=null){{lo=Math.min(lo,pdl);hi=Math.max(hi,pdl);}}
if(rb){{lo=Math.min(lo,rb[0]);hi=Math.max(hi,rb[1]);}}
const pad=(hi-lo)*0.08||1; lo-=pad; hi+=pad;
const y=p=>T+(hi-p)/(hi-lo)*(H-T-B);
const dx=(W-L-Rm)/bars.length, bw=dx*0.55;
const span=hi-lo, step=span>8000?1000:span>2000?250:span>800?100:25;
let s='';
for(let p=Math.ceil(lo/step)*step;p<hi;p+=step){{s+=`<line x1="${{L}}" x2="${{W-Rm}}" y1="${{y(p)}}" y2="${{y(p)}}" stroke="#e3e7ef"/><text x="${{L-6}}" y="${{y(p)+4}}" text-anchor="end">${{p}}</text>`;}}
if(pdl!=null) s+=`<line x1="${{L}}" x2="${{W-Rm}}" y1="${{y(pdl)}}" y2="${{y(pdl)}}" stroke="#d23a3a" stroke-dasharray="5 4"/><text x="${{L}}" y="${{y(pdl)-4}}">PDL ${{pdl.toFixed(0)}}</text>`;
if(rb) s+=`<rect x="${{L+19*dx}}" y="${{y(rb[1])}}" width="${{W-Rm-(L+19*dx)}}" height="${{Math.max(1,y(rb[0])-y(rb[1]))}}" fill="rgba(20,150,90,.16)" stroke="#14965a" stroke-dasharray="3 3"/>`;
bars.forEach((b,i)=>{{const x=L+i*dx+dx/2, up=b[4]>=b[1], col=up?'#14965a':'#d23a3a';
  const top=y(Math.max(b[1],b[4])), bh=Math.max(1.5,Math.abs(y(b[1])-y(b[4])));
  s+=`<line x1="${{x}}" x2="${{x}}" y1="${{y(b[2])}}" y2="${{y(b[3])}}" stroke="${{col}}"/><rect x="${{x-bw/2}}" y="${{top}}" width="${{bw}}" height="${{bh}}" fill="${{col}}"/>`;
  if(i%4===0||i===bars.length-1) s+=`<text x="${{x}}" y="${{H-12}}" text-anchor="middle">${{b[0]}}</text>`;
}});
document.getElementById('lastbars').innerHTML=s;
</script>
</body></html>"""
    path.write_text(page, encoding="utf-8")


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    summary = build()
    long_rows = summary.pop("_long_rows")
    linked = summary["linked_longs"]
    out_json = HERE / "btc_month_summary.json"
    out_html = ROOT / "docs/artifacts/2026-10-15_cards-vs-btc-page.html"
    every_csv = HERE / "btc_month_longs_every_bar.csv"
    link_csv = HERE / "btc_month_longs_linked.csv"
    _write_csv(every_csv, long_rows, [
        "timestamp", "entry", "sl", "tp", "result", "gross_r", "net_r", "target_clears",
    ])
    _write_csv(link_csv, linked, [
        "entry_t", "exit_t", "entry", "oracle_tp", "oracle_sl",
        "oracle_R_gross", "oracle_R_net",
        "bar_tp", "bar_sl", "bar_result", "bar_gross_r", "bar_net_r",
    ])
    out_json.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    write_html(summary, out_html)
    print("wrote", out_json)
    print("wrote", out_html)
    print("wrote", every_csv)
    print("wrote", link_csv)
    print("pay", json.dumps(summary["pay"]))
    print("linked", len(linked), "bar_matches", sum(row["bar_sl"] is not None for row in linked))


if __name__ == "__main__":
    main()

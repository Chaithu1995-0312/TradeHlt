"""Same long join as the M15 month, on Binance BTCUSDT H4.

Entry is the H4 close. Every-bar SL is 1 ATR under it and TP is 2 ATR above
it, walked for 16 H4 bars. The oracle TP is the furthest later high and the
oracle SL is 0.01 under the lowest low on the way there. The two books are
joined on the entry timestamp.

Spot OHLC and canonical volume stay on the Binance H4 file. MT5 BTCUSD H4
tick count is a sibling column. Flat 12 bps. Observation only.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

import build_month as bm
from research.resample import bucket_floor  # noqa: E402  (src is on sys.path via build_month)

BINANCE = bm.ROOT / "data/binance/btcusdt_2020_2026/BTCUSDT_H4.csv"
MT5_M15 = bm.ROOT / "data/research/btc_mt5_pool_20261014/BTCUSD_M15.csv"
MONTH_END = pd.Timestamp("2026-10-08 20:00:00")


def _frame(path, instrument: str, timeframe: str) -> pd.DataFrame:
    admitted = bm.corpus_load(path, instrument=instrument, timeframe=timeframe, sequence_check=False)
    df = admitted.frame(parse_dates=["timestamp"]).copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    if getattr(df["timestamp"].dt, "tz", None) is not None:
        df["timestamp"] = df["timestamp"].dt.tz_convert("UTC").dt.tz_localize(None)
    return df.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)


def _html(summary: dict) -> str:
    rows = []
    for rec in summary["linked_longs"]:
        rows.append(
            "<tr>"
            f"<td>{rec['entry_t']}</td><td>{rec['exit_t']}</td>"
            f"<td>{bm._px(rec['entry'])}</td>"
            f"<td>{bm._px(rec['oracle_tp'])}</td><td>{bm._px(rec['oracle_sl'])}</td>"
            f"<td>{bm._px(rec['bar_tp'])}</td><td>{bm._px(rec['bar_sl'])}</td>"
            f"<td>{rec['bar_result'] or '—'}</td>"
            "</tr>"
        )
    body = "\n".join(rows)
    pay = summary["pay"]["long"]
    return f"""<!doctype html><html><head><meta charset=utf8>
<title>BTCUSDT H4 long join</title>
<style>
body {{ margin:0; background:#eef0f4; color:#151a24; font:15px/1.5 system-ui,sans-serif; padding:24px 16px 48px; }}
.wrap {{ max-width:1100px; margin:0 auto; }}
table {{ border-collapse:collapse; width:100%; font-size:.88rem; background:#fff; }}
th,td {{ text-align:left; padding:6px 8px; border-bottom:1px solid #e3e7ef; }}
</style></head><body><div class="wrap">
<h1>BTCUSDT H4 longs, joined</h1>
<p>Window {summary['window'][0]} through {summary['window'][1]} UTC.
Binance H4 opens at 00, 04, 08, 12, 16, 20 UTC. Month bars {summary['month_bars']}.
Every-bar longs {pay['n']}. Oracle longs {summary['oracle_long_n']}, joined {summary['bar_matches']}.
Tick column is the sum of UTC M15 BTCUSD tick counts inside each Binance H4 window
({summary['tick_bars_with_m15']} bars have at least one M15 tick). The MT5 H4 file
opens at 01, 05, 09, 13, 17, 21 UTC, so it is a different candle and is not used as this bar's tick count.</p>
<p>Every-bar SL is 1 ATR under the close and TP is 2 ATR above it, over the next 16 H4 bars.
Oracle TP is the furthest later high. Oracle SL is 0.01 under the low on the way to that high.
Flat 12 bps. Gross mean {pay['gross_r']:.4f} R, net mean {pay['net_r']:.4f} R.</p>
<table><thead><tr>
<th>Entry time</th><th>Oracle exit</th><th>Entry</th>
<th>Oracle TP</th><th>Oracle SL</th><th>Every-bar TP</th><th>Every-bar SL</th>
<th>16-bar result</th>
</tr></thead><tbody>
{body}
</tbody></table>
</div></body></html>"""


def main() -> None:
    print("load h4", BINANCE, flush=True)
    spot = _frame(BINANCE, "BTCUSDT", "H4")
    print("load m15 ticks", MT5_M15, flush=True)
    m15 = _frame(MT5_M15, "BTCUSD", "M15")
    m15 = m15[(m15["timestamp"] >= bm.CONTEXT_START) & (m15["timestamp"] <= bm.MONTH_END)].copy()
    # Binance H4 windows are the plain UTC grid, so no calendar (the corpus calendar would give
    # the MT5 01/05 UTC grid this join deliberately does not use).
    m15["h4_open"] = m15["timestamp"].map(lambda t: bucket_floor(t, "H4"))
    tick_sum = (
        m15.groupby("h4_open")["volume"]
        .sum(min_count=1)
        .rename("mt5_tick_count")
        .reset_index()
        .rename(columns={"h4_open": "timestamp"})
    )
    ctx = spot[(spot["timestamp"] >= bm.CONTEXT_START) & (spot["timestamp"] <= MONTH_END)].copy()
    ctx = ctx.merge(tick_sum, on="timestamp", how="left")
    month_mask = (ctx["timestamp"] >= bm.MONTH_START) & (ctx["timestamp"] <= MONTH_END)
    print(
        f"context {len(ctx)} month raw {int(month_mask.sum())} "
        f"tick matches {int(ctx.loc[month_mask, 'mt5_tick_count'].notna().sum())}",
        flush=True,
    )
    pipe_df = ctx[["timestamp", "open", "high", "low", "close", "volume", "mt5_tick_count"]].copy()
    pipe_df.attrs["instrument"] = "BTCUSDT"
    enriched, vectors = bm.FeaturePipeline(pipe_df, timeframe="H4").run()
    if "mt5_tick_count" not in enriched.columns or "mt5_tick_count" in bm.CANONICAL_FEATURES:
        raise SystemExit("tick column identity drifted")
    month = enriched[(enriched["timestamp"] >= bm.MONTH_START) & (enriched["timestamp"] <= MONTH_END)]
    month = month.reset_index(drop=True)
    print(f"pipeline vectors {vectors.shape} month {len(month)}", flush=True)
    pay, long_rows = bm._pay(month)
    bars = [
        [row["timestamp"].strftime("%Y-%m-%d %H:%M"), float(row["open"]), float(row["high"]),
         float(row["low"]), float(row["close"])]
        for _, row in month.iterrows()
    ]
    oracle = bm._oracle(bars)
    linked = bm._link_longs(oracle["long"].pop("trades"), long_rows)
    oracle["short"].pop("trades")
    summary = {
        "symbol": "BTCUSDT",
        "timeframe": "H4",
        "clock": "binance_utc",
        "window": [str(bm.MONTH_START), str(MONTH_END)],
        "month_bars": int(len(month)),
        "vector_shape": list(vectors.shape),
        "schema_version": bm.SCHEMA_VERSION,
        "pay": pay,
        "oracle_long_n": oracle["long"]["n"],
        "oracle_short_n": oracle["short"]["n"],
        "bar_matches": sum(row["bar_sl"] is not None for row in linked),
        "tick_bars_with_m15": int(month["mt5_tick_count"].notna().sum()) if "mt5_tick_count" in month.columns else 0,
        "linked_longs": linked,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    every_csv = bm.HERE / "btc_h4_longs_every_bar.csv"
    link_csv = bm.HERE / "btc_h4_longs_linked.csv"
    out_json = bm.HERE / "btc_h4_longs_summary.json"
    out_html = bm.ROOT / "docs/artifacts/2026-10-15_btc-h4-long-join.html"
    bm._write_csv(every_csv, long_rows, [
        "timestamp", "entry", "sl", "tp", "result", "gross_r", "net_r", "target_clears",
    ])
    bm._write_csv(link_csv, linked, [
        "entry_t", "exit_t", "entry", "oracle_tp", "oracle_sl",
        "oracle_R_gross", "oracle_R_net",
        "bar_tp", "bar_sl", "bar_result", "bar_gross_r", "bar_net_r",
    ])
    public = {k: v for k, v in summary.items() if k != "linked_longs"}
    public["linked_long_n"] = len(linked)
    out_json.write_text(json.dumps(public, indent=2, default=str), encoding="utf-8")
    out_html.write_text(_html(summary), encoding="utf-8")
    print("wrote", every_csv)
    print("wrote", link_csv)
    print("wrote", out_html)
    print("pay", json.dumps(pay))
    print("oracle", oracle["long"]["n"], oracle["short"]["n"], "matched", public["linked_long_n"])


if __name__ == "__main__":
    main()

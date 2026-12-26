# Chart vs code parity: XAUUSD, July to August 2026

Created 2026-12-26 on branch `claude/crt-chart-alignment`. Read-only research check; no engine,
config or registry change, no trading claim. Code: `src/research/chart_parity.py`. Rerun:

```text
PYTHONPATH=src python -m research.chart_parity --out docs/analysis/evidence/chart-parity-2026-12-26
```

## Charts used (already in the repository)

| Chart | File | Timeframe | Window (broker time) | Bars |
|---|---|---|---|---:|
| TradingView OANDA:XAUUSD | `tradingview-2026-10-12/candle-comparison.csv` (`tv_*`) | M15 | 2026-07-07 01:00 to 08-06 23:45 | 2,116 |
| MT5 bars the code ran on, same slots | same file (`engine_*`) | M15 | same | 2,116 |
| MT5 ICMarketsSC-Demo, native H4 | `tradingview-replay-day1-2026-10-12/mt5-refetch-H4.csv` | H4 | 2026-06-29 00:00 to 08-07 | 174 |
| MT5 ICMarketsSC-Demo, M15 | `tradingview-replay-day1-2026-10-12/mt5-refetch-M15.csv` | M15 | 2026-06-29 01:00 to 08-07 | 2,645 |

There is no native TradingView H4 or D1 file and no chart with CRT labels drawn on it; H4 and D1 on
the TradingView side are built from its M15 bars on the same 17:00 New York grid.

## Result

| Check | Bars | Same | Intended difference | Unexplained |
|---|---:|---:|---:|---:|
| H4 candles: MT5's own H4 chart vs H4 the code builds from MT5 M15 (06-29 00:00 to 08-06 20:00) | 173 | 173 | 0 | 0 |
| H4 CRT labels (C1/C2/C3, side, bias) on those two | 173 | 173 | 0 | 0 |
| M15 candles: TradingView vs MT5 | 2,116 | 0 within 0.01 | 2,116 | 0 |
| H4 candles: TradingView vs code | 138 | 0 within 0.01 | 138 | 0 |
| D1 candles: TradingView vs code | 23 | 0 within 0.01 | 23 | 0 |
| H4 CRT labels: TradingView vs code | 138 | 136 | 2 | 0 |
| D1 CRT labels: TradingView vs code | 23 | 21 | 2 | 0 |

On the same feed (MT5), the code's candles and CRT readings match the chart exactly. Against
TradingView, every difference comes from the two brokers' prices, not from the code:

- 2,098 M15 bars differ by quote noise (sum of |O|+|H|+|L|+|C| at most 2.96; mean 0.45 over all 2,116 bars).
- 18 M15 bars at the 01:00 session open differ by more (open by up to 8.38), as recorded in F-080.
- 4 CRT readings differ because of those prices:
  - **H4 2026-07-09 20:00:** TradingView's high 4138.06 is 2.5 cents above the previous H4 high
    4138.035, so TradingView shows a C2 SHORT; on MT5 the high 4138.05 stays under 4138.06, so no
    sweep. The 07-10 00:00 reading follows from it.
  - **D1 2026-07-14:** MT5's 07-13 session open (4099.36 vs TradingView 4090.98) lifts MT5's daily
    high to 4103.68, so on MT5 07-14 takes only the low (C2 LONG); on TradingView it takes both sides,
    which is no sweep. On MT5 07-15 is then C3 and the daily bias is LONG for 07-16; on TradingView none.

## Intended differences (the closed list in `chart_parity.INTENDED`)

| Id | Reason |
|---|---|
| FEED_SESSION_OPEN | TradingView OANDA and MT5 IC Markets print the 01:00 session-open candle from their own first ticks (F-080). The code follows the MT5 feed it trades on. |
| FEED_PRICE | Quote differences between the two brokers within 3.0 on the sum of the four OHLC deltas (`tools/tv_forensic` tolerance). |
| PARTIAL_PERIOD | A period still open or cut by the capture window; the code builds a parent candle only once all its bars exist. |
| FEED_FLIPS_LABEL | The same CRT rule on two brokers' candles; a price difference moved a candle across C1's high or low. |
| ATR_SMOOTHING | Engine ATR is the simple mean of 14 true ranges (MT5's ATR); TradingView's ATR uses Wilder smoothing. Not compared bar by bar. |

Any other difference is reported as MISMATCH and has to be fixed or added to this list with a reason.

## Not covered yet

- The M15 CRT engine's own states (RANGE, SWEEP, DISPLACEMENT, ...) are not compared with a chart,
  because no chart in the repository carries those labels. Earlier work compared the engine with the
  resolver on these bars (`tradingview-replay-day1-2026-10-12/month-state-comparison.csv`).
- Labels a person draws on a chart. `compare_labels` accepts them; see the format below.

## Format for a chart export

Put each export in its own folder under `docs/analysis/evidence/` (the check reads chart captures
only from there). One CSV per timeframe, comma separated, header row, broker (MT5 server) time:

```text
timestamp,open,high,low,close
2026-07-07 01:00:00,4166.38,4167.70,4161.47,4166.05
```

MT5 "Export bars" output (`<DATE>`, `<TIME>` columns) is also fine once its two time columns are
joined into `timestamp`. A TradingView export in UNIX time needs its time zone stated. Optional label
columns for chart readings: `crt` (C1, C2 or C3) and `side` (LONG or SHORT, for C2 and C3).

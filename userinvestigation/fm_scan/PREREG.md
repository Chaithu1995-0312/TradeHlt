# Pre-registration — Unused-FM parallel scan, BTCUSDT (2026-11-01)

Written before any outcome of this scan was computed. Design:
`docs/implementation_plan/unused-fm-parallel-scan-design-2026-11-01.md`.
User decision 2026-11-01: "BTCUSDT first". Defaults taken for the open choices (stated in chat):
account A, H4 and H1, Tier A + verified Tier B, no ontology edit.

## Data
- `data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` through `corpus_store.load` (sha 73777a93…).
- H4 and H1 candles from `research.resample`; features from `FeaturePipeline(timeframe=H4|H1)`.
- Design: entries whose candle closes in [2020-01-01, 2025-01-01). Holdout: [2025-01-01, 2026-10-09),
  run once, only for rules that pass every design gate (`run.py holdout` refuses otherwise and
  refuses a second run).

## Candidates (frozen)
| FM | column | kind |
|---|---|---|
| FM-045 | swing_high | flag |
| FM-046 | swing_low | flag |
| FM-069 | displacement_flag | flag |
| FM-002 | candle_range | price |
| FM-003 | upper_wick | price |
| FM-004 | lower_wick | price |
| FM-005 | total_wick (candle_math.total_wick) | price |
| FM-040 | true_range | price |
| FM-084 | trend_strength_raw | price |
| FM-052 | session | category |
| FM-083 | change_of_character | category (0 = no event, excluded) |
| FM-068 | rsi_state | category |

Excluded, with reason: raw OHLC (inputs); FM-130..139 (monotone rescales of distance FMs that
strategies already read); FM-149..152, FM-066/067, FM-140/141 (level prices; their information
enters through used distance FMs); FM-071..073 (series-percentile encoders with no causal
producer in the pipeline); FM-013 (no registered executor); Tier C setup-bound FMs.

**Lookahead gate (before outcomes):** `run.py prefix` rebuilds H4 features on three prefixes of
the M15 corpus and compares the last 299 complete candles with the full run. A candidate with any
mismatch is dropped before labels are evaluated.

## Rule grammar
- flag → condition "true".
- price → value / `atr_14_raw` (FM-074); conditions "top third" (≥ 67th percentile) and
  "bottom third" (≤ 33rd percentile); percentiles from design-period candles of that timeframe.
- category → each value seen in the design period.
- Every condition × {long, short} × {H4, H1} is one rule. Entry at the close of the candle on
  which the condition turns true (true now, false on the previous candle).

## Trade and money
- Stop = 2 × `atr_14_raw` at the entry candle. Target = TP2 at 2R only, no partial. Time limit
  20 candles. Walked on M15 children with `multi_tp_walk` (stop first when a candle touches both).
- Cost 0.10% fee + 0.01% slippage per side (22 bps round trip), as the sweep-reclaim study.
- Account A: lots sized on stop distance + round-trip cost so a full stop loses at most ₹30,000
  (fees inside, user 2026-11-01). Skip the alert if TP2 cannot net ₹30,000 after cost and 31.2%
  tax; a skipped alert does not block the next one. One trade at a time per rule.
- 1R = ₹30,000 all-in. ₹ after tax: 31.2% on each winning trade.

## Gates (design period; all must hold)
1. n ≥ 30 trades.
2. ₹ net after cost and tax > 0.
3. Mean R > 95th percentile of 200 random-entry draws (same direction, same number of entries
   per calendar month, drawn from that month's admitted candles; seed from the rule id).
4. Mean R > drift control (mean R of every admitted candle in the same direction and period).
5. Benjamini–Hochberg at q = 0.10 across all rules of the run; p from a one-sided normal
   approximation of the rule mean against the direction's admitted-candle pool.
6. Mean R > 0 in at least 3 of 4 equal time blocks of the design period (an empty block fails).

Holdout pass: n ≥ 30, ₹ net > 0, mean R > random p95. Nothing is re-tuned after any result.

## Execution
Process pool over FMs (workers = CPU cores − 1); labels built once per timeframe in parallel
chunks; seeds per rule so results do not depend on worker count. No backtest logs. A slice run
(`--slice`) inside the design period is allowed for timing; it is not a result.

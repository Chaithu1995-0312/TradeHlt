# Engine-exit test: rules written before any result (2026-11-25)

Question: do the unfiltered M15 and H1 entry pools make money under the engine's own exit?

- Data: the 7 train windows of the V2 train freeze, walked on the joined train bars (cut the day before the
  holdout). The holdout is not opened.
- Pool: the audit's pool rule (structural events, one row per window + timeframe + bar + direction, first kind
  kept) with EXECUTION_LEGACY removed (stale retest-bar price, F-110), so the approval-bar entry stands instead.
- Exit: the engine's own position service (`execution.primitives.crt_exit_walk`): TP2 only, resting stop,
  structural kill after resting fills, no time limit. A trade still open at the end of the train bars closes at
  the last close. A stop that the bar opens beyond fills at the open.
- Rows with no displacement candle (ENTER_SWEEP and similar) have no structural kill, as in the engine.
- Costs: measured entry leg + exit leg by order type (target = limit, stop = stop, else market), plus config swap.
- R = result / |entry - stop|.
- PRIMARY stop: the engine's active anchor, `sweep_extreme` (stop beyond the sweep wick + sl_atr_buffer x ATR).
  SECONDARY (shown, does not decide): the research's earlier displacement-candle stop under the same exit.
  Added to the plan because the active config showed the research anchor is not the engine's.
- PASS (per timeframe, PRIMARY only): the lower end of the 97.5% interval of mean net R after swap, resampling
  whole days (window + date), 10,000 resamples, is above 0.
- Gate before reading any pool number: the 14 booked engine trades must match on exit reason, exit time, raw exit
  price, stop and gross R.
- A pass is a screen on reused data, not a proven edge.

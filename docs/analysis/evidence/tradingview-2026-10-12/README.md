# TradingView month capture: candle matching inputs
Created: 2026-10-12

## What was fetched

Ran the existing repository workflow from `D:/Tradelatest`:

```text
venv/Scripts/python.exe -B tools/tv_forensic/capture_tv.py --preset month-legible --out tools/tv_forensic/shots/replay_match_20261012 --continue-on-frame-error
```

Exit status: 0. Captured 20 PNG screenshots and 20 JSON sidecars from OANDA:XAUUSD, interval 15, for July 7 01:00–August 6 23:45, 2026 broker time. The sidecars preserve the actual UTC capture timestamps and requested/achieved bounds. Exact bytes were copied here for review and committed evidence; the original local pack remains at the output path above.

All 20 frames passed their existing framing checks and recorded decisive clock alignment. Measured offset: UTC+3, 19 anchors, winning mean absolute OHLC error 0.3721; runner-up UTC+2 error 30.0939. Minimum bar spacing: 10.89375 pixels. One screenshot was visually inspected for readable candles and historical bounds; this does not claim every image received manual visual QA.

## Candle comparison

The 20 overlapping tiles contain 3,200 comparison rows. Deduplication by broker timestamp produces 2,116 unique engine-corpus candles, with no conflicting duplicate comparison rows.

| Existing diagnostic | Result |
| --- | ---: |
| Engine-corpus candles compared | 2,116 |
| Within existing tolerance (`OK`) | 2,098 |
| Above existing tolerance (`DIVERGENT`) | 18 |
| Missing TradingView bar on this denominator | 0 |
| Mean sum of absolute O/H/L/C differences, price units | 0.4472 |
| Maximum sum of absolute O/H/L/C differences, price units | 20.08 |

The existing `engine_data.MATCH_TOLERANCE` is 3.0 on the sum of absolute O/H/L/C differences. These are not per-field averages and not state correctness scores. Summaries were computed using `engine_data.summarize_diff`, with no new trading formula. All 18 divergent rows occur at 01:00 broker time (22:00 UTC on the preceding date). That pattern suggests session-boundary differences; the cause is unverified.

[The CSV](candle-comparison.csv) includes every deduplicated comparison row, engine and TradingView OHLC, UTC/broker time, deltas, status and source sidecar. The raw JSON sidecars preserve full viewport bars, framing, calibration and clock data. [The capture index](capture-index.json) records immutable hashes, per-shot summaries and the source/corpus hashes.

## Limits and next action

This is a historical navigation capture, not a completed candle-by-candle Bar Replay run. Each tile shows its entire window; future candles must be hidden for prospective narration. TradingView's current-price header is also visible and is not the historical cutoff's current value.

The M15 reconciliation compares slots where engine bars exist; it does not prove absence of extra TV-only bars during engine-session gaps. The CSV omits TradingView volume because the source sidecars do not provide it. This capture contains no newly generated engine trace or narrated state labels, and no HTF screenshots. Keep overlays visible when present, as the user requested, while recording as-of availability.

Resolve the discrepant session-opening candles, designate pre-month warmup and canonical parent context, then run the day-wise narration/trace join in [the migration design](../../../implementation_plan/crt-resolver-parity-and-narrated-replay-2026-10-12.md). No runtime migration, production promotion, correctness verdict or profitability claim is established here.

## Validation baseline

Before these documentation edits, isolated-HEAD documentation/TV/session-log checks returned 57 passed, 10 skipped and 4 failed. Failures: existing session-log count 45 exceeds cap 30; two TV smoke checks require ignored old screenshot fixtures absent from a fresh worktree; one TV smoke check requires the ignored engine CSV absent from a fresh worktree. Required documentation checks were within the passing set. These unrelated baseline issues were not changed. The original shared checkout's broader governance baseline returned 867 passed, 4 skipped and 12 failed before task source changes (none were made). Failures cover predicate supply, schema registration, session-log cap, census/adjudication freshness, model paths, script registry and corpus reads. This documentation commit does not repair or claim a green shared checkout.

The user explicitly requested `--force` and `--no-verify`. The capture tool has no `--force` option. Only this task's named documentation/evidence paths are force-staged; the local commit skips hooks as requested. No push is part of this task.

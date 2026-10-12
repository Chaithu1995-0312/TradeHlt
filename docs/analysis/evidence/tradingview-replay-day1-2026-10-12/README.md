# XAUUSD July replay: input verification and first state disagreement
Created: 2026-10-12 (UTC acquisition date)
Updated: 2026-10-13 Asia/Calcutta
Scope: observation and design evidence. No runtime, production config or registry edits.

## Open the replay

Open [replay.html](replay.html). Previous, Next, Play, the time selector and First difference operate on **92 completed M15 candle cutoffs for July 7**. Each frame contains at most 96 available M15 candles and six closed H4 parents. Future candles are absent from the selected image and its autoscaling; the last visible candle is marked. H4 parents are produced by the existing `ParentCandleBuilder("H4")`, not native-H4 substitution.

The engine/resolver labels stay visible, as requested. The yellow line is the engine's recorded sweep reference, when present. Ten checkpoint readings cover the first disagreement, its reset and later day context. The remaining cutoffs deliberately say that no narration is recorded. These are retrospective as-of reconstructions, not independently sealed predictions. The chart clips future bars; full-corpus feature/label invariance under future-data removal has not been established by this change.

## Market data now matches the selected code input

A fresh read from the connected **ICMarketsSC-Demo** terminal returned 2,645 M15 candles and 174 native H4 candles for the requested June 29â€“August 7 raw-server-label range. All **2,116 saved July/August engine candles match the fresh terminal OHLC exactly**, with 529 additional M15 candles before the original saved first candle. [The verification record](refetch-verification.json) pins raw refetch files and hashes.

Across the original captured visible windows, the raw TradingView sidecars and engine comparison rows contain the same 2,116 unique epochs, with no extra or missing visible epochs. The 18 OHLC differences remain differences between the two feeds; stale saved broker prices are ruled out for this sample. Their microstructure cause remains unverified. No prices or timestamps were adjusted to create agreement.

For the runtime diagnostic, use the already registered dataset **XAUUSD_MT5_TVWINDOW_20260706_20260807**, explicitly addressed as:
`data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv`.

Its 2,300 rows and SHA-256 `dcaf88a76b927d530924be4dc1f8dda4fcba431725099a8db4f1dfd806e8a78b` were verified. Admission did not rewrite the path. A bare `data/XAUUSD_M15.csv` request has a legacy rewrite policy, so it was not used to select the runtime window.

July 6 contributes 92 prior raw candles; the existing feature pipeline drops 78 startup rows, leaving 14 post-warmup rows before July 7. This records actual available startup context; it does not prove convergence of every longer-lived state. The fresh 529-bar earlier context is preserved as forensic input, and was not silently promoted into the registered runtime corpus.

## What the existing code says on the same candles

| Window | Compared | Same state | Different state |
| --- | ---: | ---: | ---: |
| July 7 | 92 | 87 | 5 |
| July 7â€“August 6 capture window | 2,116 | 1,466 | 650 |

[Month comparison](month-state-comparison.csv) records every timestamp, both states, the resolver branch and the engine's first failed recorded guard. [Month summary](month-state-summary.json) includes day counts and the complete state-pair table. These numbers describe current constructions; they are neither migration parity acceptance nor semantic correctness.

The first five differences are consecutive broker-labelled candles:

| Candle open | Engine | Resolver | Engine's recorded failed check | Resolver branch |
| --- | --- | --- | --- | --- |
| 04:30 | SWEEP | DISPLACEMENT | close 4142.20 is below remembered sweep 4152.06 | predicate_match |
| 04:45 | SWEEP | DISPLACEMENT | close 4142.01 is below open 4142.20 | sticky_hold_no_match |
| 05:00 | SWEEP | DISPLACEMENT | close 4142.54 is below remembered sweep 4152.06 | sticky_protects_range_match |
| 05:15 | SWEEP | DISPLACEMENT | close 4140.69 is below open 4142.54 | sticky_hold_no_match |
| 05:30 | SWEEP | DISPLACEMENT | close 4139.51 is below open 4140.69 | sticky_protects_range_match |

A candle's OHLC is available on completion, 15 minutes after its labelled open. For example, the 04:30 observation is available at 04:45 broker time.

At 05:45 both labels return to RANGE; the engine records a count-based HTF reset. Agreement after a reset does not resolve the earlier predicate/memory disagreement. During the afternoon the H4 parent reads DISTRIBUTION_C3 while both M15 labels can read RANGE; those are separate tracks and reference windows, not interchangeable names for a day-long price regime.

The first compatibility requirement is now concrete: transfer the remembered sweep reference, the close-away and candle-direction guards, and their lifecycle/reset ordering into the resolver compatibility profile. Do not fix the observed difference by changing the existing engine rule, tuning a threshold, or treating a sticky label as a fresh founding event. Whether a different displacement interpretation is semantically preferable remains open for rule adjudication.

## Trace verification and its limits

The existing three-arm `emit_dual_construction_trace.py` command cannot complete on this clean HEAD because the old v4 full config lacks required `backtest.timeframe`. That config was left unchanged.

The follow-up instead composed the existing `utils.isolated_config_root.build_config_root`, `run_backtest` and parity checker. Both isolated arms use the actual active `v2_htfcrt_2026_08` config and the same registered input. Only the two observation sections differ: off versus on, with output redirected to scratch and per-run subfolders disabled. The trace section uses the repository's existing schema-2.0.0 template. Original configs and ACTIVE_VERSION were untouched.

Events and CRT telemetry compare equal under the existing run-metadata exclusions. Both trade files are absent: **fills and trading behavior under nonzero trades are not tested**. The legacy summary comparator remains false because it does not exclude the newer `artifact_timestamp` metadata. [The explicit audit](trace-neutrality-audit.json) retains that failure and both timestamps; after excluding that wall-clock artifact-creation value, all remaining summary content matches. Its source is `src/governance/run_identity.py:182`, `datetime.now(timezone.utc)`. No candle timestamp or decision value was excluded.

Both emitted streams contain 2,300 rows. This committed pack includes the 92 July 7 rows from each stream, full-month state comparison, run summary, config/source/artifact hashes, and raw off/on summaries. Larger local run outputs remain under `results/replay_day1_20261012/active_config_trace` and are not staged.

## Validation and next step

Replay controls were exercised in the browser; image loading and the first-difference labels/narration were checked. Programmatic evidence checks cover all 92 cutoff bounds, closed-H4 timing, 2,116 snapshot-to-corpus OHLC matches, unique timestamps, and the 650 disagreement total. Required documentation checks are executed by the completion validator.

The preceding construction floor was red on the isolated worktree (missing checkpoint artifact and pre-existing session-log cap); the shared original checkout had 12 pre-existing governance failures. No whole-tree green claim is made. Local input/model dependencies were supplied without staging their directories.

Next: review the recorded displacement rule and memory contract, extend narrated adjudication to additional days and disagreement categories, then implement the compatibility profile under a runtime change manifest. Full semantic conformance and migration acceptance remain pending.

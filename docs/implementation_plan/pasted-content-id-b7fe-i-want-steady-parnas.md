# Plan: save the number-validation design + group-level formula health review

## Context

The user asked for two things:
1. **Save the design**: the five-layer design (L0 bars W1→M1, L1 feature recheck, L2 parameter grid, L3 RR walk on GPU, L4 record) plus the two equations (volatility time-scaling, drift-adjusted barrier null).
2. **Review every formula chart in the divergence report** (https://claude.ai/artifact/AZnzfViBRctbrFARiCdBrt, data `results/divergence_h4.json`, 59 formulas, 3,017 H4 bars). Say which charts are **aligned** and which are **contaminated**, rolled up to group level.

This review is the first slice of the design's L1 layer, done on H4. It tells us which numbers can be trusted before any parameter grid or RR walk uses them.

The previous plan in this file (candle-theory card extraction) is done. It was committed or recorded earlier and is replaced here.

## Classification used (four classes; "different" alone is not "wrong", CLAUDE.md §6.8)

| Class | Meaning |
|---|---|
| **ALIGNED** | The chart's line equals an independent recompute, and any alternative definition changes 0 decisions. Float32-precision gaps with 0 decision changes count as aligned. |
| **DEFINITION OPEN** | The code is faithful to its registered formula, but the common or textbook definition gives different decisions. This is a choice for the user, not contamination. |
| **CONTAMINATED** | The value does not mean what its name, docstring or contract says, because of an implementation, data or meaning defect. |
| **CLEANED** | Was contaminated and is already fixed by a recorded decision. |

## Preliminary group verdicts (from `results/divergence_h4.json`, read 2026-10-14)

| Group | Formulas | Trunk vs recompute | Verdict | Why |
|---|---|---|---|---|
| ohlcv | open/high/low/close/volume | 0/3,017 | **ALIGNED** | H4 equals the M15 buckets on 3,095/3,095 bars, with 0 impossible candles. The short 00:00 bar is a property of the feed. |
| trend | ema_fast/slow, ema_spread, trend_bias, trend_strength_z | 0 (ema_spread 2,525 float32 gaps, max 2.6e-05 ATR, 0 sign changes) | **ALIGNED** | The SMA-seed alternative changes 0 decisions. |
| momentum | rsi_14, momentum_score, macd ×4 | 0 | **DEFINITION OPEN** | Wilder RSI changes the 30/70 zone on 588 bars (19%); the user chose "research, record both". momentum_score Wilder changes 57 bars (2%). MACD is aligned. |
| volatility | atr, volatility_ratio, volatility_regime | 0 | **DEFINITION OPEN, high impact** | Wilder ATR changes 711 decisions and the regime on 462 bars (15%). ATR sets the stop in the RR layer, so this is the top priority. |
| volume | volume_ratio, volume_spike | 0 | **CONTAMINATED (data)** + open | The volume column is MT5 tick volume, not traded volume (F-099). The spike threshold fires on 26% of bars, against 11% and 1% for the fixed 1.5×/2.0× definitions. |
| session | hour_of_day, session | 0 | **CLEANED** + small open item | Hour was wrong on 100% of bars and session on 67%, until the clock decision (F-120). The bar-majority label differs on 176 bars (6%), still open. |
| structure | swings, HH/LL/HL/LH, sideways, BOS, sweeps | 0 | **DEFINITION OPEN, severe** | The swing-sequence HH/LL differs on 49% / 38% of bars. Strict pivots change 1–3 bars. Legacy sweep FM-058 was decided earlier. |
| displacement | disp_strength, retest_depth, candles_since_sweep | 0 (retest_depth 1,210 float32 gaps, 0 flag changes) | **ALIGNED** + open | A retest measured to the swept level differs on 768 bars (25%). |
| liquidity | liquidity_distance, pressure | 0 | **CONTAMINATED (meaning)** — to confirm in source | The class differs on 1,131 bars (37%), and the branch note says the trunk's nearest level is often already swept or broken, i.e. distance to a dead level. |
| smc | OB/FVG/breaker/mitigation/PDH/PDL/EQH/EQL distance + present, CHoCH | 0 | **CONTAMINATED (implementation)** + open | The PDH/PDL calendar is untagged UTC: pdh differs on 59% and pdl on 53% of bars, with 481 side changes. A 300-bar window truncation changes 1,199 presence values. Docstrings say "nearest" but the code finds the most recent zone. EQH/EQL tolerances are code literals. OB, FVG and CHoCH definitions are open (461 / 343 / 179). |
| rejection | FM-124..127 | 0 | **CONTAMINATED (implementation)** + open | The 300-bar window changes 251 bars. The textbook invalidation changes 320 / 475. A second copy of the rule lives in `tools/xau_chart`. |
| crt | crt_state_resolved | 0 | **ALIGNED but near-constant** | On H4 the resolver gives RANGE 3,011 and SWEEP 6. It was built for M15, so on H4 it carries almost no information. |

Recorded user decisions on the page db: only `h4-clock` (adopt) and `rsi_14-wilder` (research). Every other branch is undecided.

**Coverage gap:** the report covers 59 formulas, but the schema is now **9.0 with 79 features**. The unchecked slots (candle-pattern features and the new rejection slots, as far as can be seen) must be listed in step 2.

## Steps

1. **Save the design**: write `docs/research/multi_timeframe_number_validation_design.md`.
   - Status: DESIGN, not sealed.
   - Contents: L0–L4, both equations with their sanity checks, the data inventory (no M1/D1/W1 on disk; M5 since 2025-10-06; W1 has about 104 bars), the GPU-later note (torch is CPU now), and the rule that both equations are registered as ontology nodes before any code.
   - Link it from `docs/research/preregistration-program-12-timeframe-ladder.md` with one line, so it extends the existing ladder instead of competing with it.
2. **Confirm each CONTAMINATED verdict in source** (read-only): `src/features/smc/levels.py` (PDH/PDL day calendar vs the F-120 17:00 NY market calendar), the window-300 constant in `src/features/smc/*` and `rejection.py`, and the liquidity nearest-level code in `src/features/feature_pipeline.py`. Downgrade any verdict the source does not support. List the 20 schema slots the report does not cover.
3. **Add a "Formula health by group" section** to the report: `tools/feature_audit/render_divergence.py` builds it from the existing JSON, with no new data.
   - A table: group → verdict → formulas → evidence numbers → link to each branch panel.
   - A colour per class: aligned / open / contaminated / cleaned.
   - A newer artifact version exists (published by another session). Read it first with `Artifact read`, merge onto it, then republish to the same URL.
4. **Record**: session log entry; memory update to `project_feature_audit_divergence_branches.md` (group verdicts + the 79-vs-59 gap). Each confirmed contamination is presented to the user as a candidate finding, not written into `docs/current-findings.md` until they agree (§6.2 gate).

## Not in scope

No feature code changes, no config changes, and no branch decisions on the user's behalf. No grid, no RR walk and no GPU work yet; those are later layers of the saved design.

## Verification

- The design doc renders, and its link from the Program 12 prereg resolves.
- Every number in the group table equals the value in `results/divergence_h4.json` (a script asserts it while rendering).
- The republished page shows the new section; the existing decisions (`h4-clock`, `rsi_14-wilder`) still load.
- Source citations for each contamination verdict are recorded as `path:line`.

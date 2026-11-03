# Unused-FM Parallel Scan — Design

> Created: 2026-11-01 · Status: BTCUSDT run DONE 2026-11-01 (0 of 98 rules pass; holdout unspent) —
> `docs/analysis/btc-unused-fm-scan-2026-11-01.md` · Owner: claude
> Request (user, 2026-11-01): "You prepare that we can generate on unused FM parallel. Design document for this"

## 1. Goal

For every FM (registered formula) that no strategy uses today, automatically generate a small,
fixed set of trade rules, test all of them in parallel under the real account rules, and report
which ones (if any) make money after fees and tax on data they never saw.

Reading of the request: "generate" means generate trade hypotheses from the unused FMs;
"parallel" means many FMs tested at once, as independent jobs. If the intent was different
(e.g. generate new strategies by hand, or run alongside Codex's hypothesis screen), see §12.

## 2. Which FMs are "unused" (measured 2026-11-01)

Source: Codex's new `src/control_plane/research_capabilities.py` (read-only scan of the 17
registered strategies), run against the working tree. Schema 9.0, 79 vector slots, 134 FMs.

| | Count |
|---|---|
| FMs a strategy reads | 72 |
| FMs no strategy reads (raw scan) | 62 |

The raw scan has two blind spots, so the 62 is too high:

1. **Config-swapped identities.** On the active config `v2_htfcrt_2026_08`, seven slots emit a
   different FM than the ontology marks active (`normalization_basis: atr_absolute`,
   `sweep_semantics: e01_lifecycle`): FM-030/031 (`ema_spread`, `momentum_score`), FM-090..093
   (sweep slots), FM-095 (`retest_depth`). Strategies read those slots by name, so these FMs
   ARE used; the scan credits the old ids (FM-021/022/023/055/056/058/059) instead.
2. **Computed feature names.** S11 reads `zone + "_present"` / `zone + "_distance"` for
   order block, FVG, breaker and mitigation block. So FM-075..078 and FM-097..100 are used.

After both corrections, the candidates fall into three tiers:

| Tier | Meaning | FMs |
|---|---|---|
| **A** | Has a vector slot, value known at bar close, no strategy reads it | FM-045 `swing_high` (23), FM-046 `swing_low` (24), FM-002 `candle_range` (28), FM-052 `session` (31), FM-083 `change_of_character` (47) |
| **B** | Registered, no slot, can likely be computed at bar close from slot inputs through the registry | wicks FM-003/004/005/013, FM-040 `true_range`, FM-074 `atr_absolute`, FM-084 `trend_strength_raw`, ATR-scaled zone/level distances FM-130..139, level prices FM-149..152, nearest active swing levels FM-140/141, FM-066/067 last swing prices, FM-068 `rsi_state`, FM-069 `displacement_flag`, FM-071 `body_commitment`, FM-072 `atr_magnitude`, FM-073 `momentum_magnitude` |
| **C** | Lifecycle/setup-bound (only meaningful inside a CRT setup) or no producer | FM-027/028/029/096 displacement metrics, FM-061/094 retest flags, FM-070 `candles_since_retest_state`, FM-142 `active_zone_bounds` |

Raw OHLC slots 0–3 (FM-085..088) are inputs, not conditions, and are excluded.

**UNVERIFIED:** whether every Tier-B FM can be computed at bar close without lookahead. Step 1
(§9) checks each one through `features.formula_registry`; any that cannot is moved to Tier C.
Tier C is out of scope for v1 (it needs a setup to exist first, which is the CRT engine's job).

## 3. What we already know (sets the expectation)

- **F-086** (2026-08-21): every one of the 48 v5.0 slots, all ontology states and CRT states was
  tested on XAUUSD M15 by simulating a trade at every bar. The vocabulary carries real
  information (6–8× a permutation null) but **0 of 84 state cells make money** on any arm.
  Single features: best |AUC − 0.5| = 0.048.
- **F-087**: the exit is not the problem; gross expectancy at every bar is ≈ 0 and cost decides
  the result (wider stops cost less in R).
- **F-097**: 0 of 22 context families add expectancy beyond the CRT state.
- **BTC sweep-reclaim (2026-10-31/11-01)**: −0.10R (H4) / −0.15R (H1) per trade with fees inside
  the stop.

So the most likely result of this scan is "nothing passes". It is still worth running because
(a) it is cheap once the label table exists, (b) several Tier-A/B FMs (swing levels, change of
character, ATR-scaled distances, magnitudes) were either outside F-086's scope or have changed
meaning since, and (c) a clean, pre-registered null closes the "what about the unused FMs?"
question for good.

## 4. How rules are generated from one FM (fixed grammar, no free search)

Each FM gets the same small menu. Thresholds come from the design period only.

| FM kind | Generated conditions |
|---|---|
| Numeric (magnitude, ratio) | value in top third · value in bottom third |
| Distance to a level/zone (ATR-scaled) | within 0.5 ATR · within 1.0 ATR |
| Boolean / flag | true · false |
| Categorical (`session`, `rsi_state`) | each category |

Each condition × **long** and **short** = one rule. Entry at the bar's close when the condition
turns true (first bar of a run, not every bar of it). Stop: `fixed_atr` geometry (wide stop,
lowest cost per F-087). Target: **TP2 at 2R only, no partial** (hard rule). Time limit: 40 bars
on M15.

Rough size: ~30 Tier-A/B FMs × ~2–4 conditions × 2 directions ≈ **150–250 rules** per
instrument/timeframe. The number is fixed before any result is seen and recorded in the
pre-registration.

No combinations of two FMs in v1. Combinations multiply the test count (and the false
positives) by ~100×. They can follow only for FMs that pass alone.

## 5. How each rule is tested (same money rules as the trade log)

1. **Label table, built once.** For every bar and both directions: the TP2-only walk
   (`multi_tp_walk`, `partial_fraction=0`, stop checked first on a candle that touches both) →
   gross R, exit time, exit kind. The rule tests below only filter this table, so the walk runs
   once per instrument, not once per rule.
2. **Sizing, account A or B** (`core.position_sizing`): lots sized on stop distance **plus the
   stop's round-trip cost** (fees inside the ₹30,000 / ₹3,000 limit, user rule reconfirmed
   2026-11-01). Skip the alert if TP2 cannot net the minimum (₹30,000 / ₹3,000) after cost and
   31.2% tax. **A skipped alert does not block the next one.**
3. **One trade at a time per rule**, in date order.
4. **Money**: ₹ after cost and tax per trade; R where 1R = the all-in stop budget.

## 6. Controls and pass gates (pre-registered)

Every rule is compared with:

- **Random entry, same count, same direction, same months** — 200 draws; the rule must beat the
  95th percentile.
- **Passive drift** — always-long / always-short over the same bars (gold and BTC both drifted up;
  a long rule that only rides drift is not an edge).

A rule passes the design period only if **all** hold:

1. n ≥ 30 trades,
2. ₹ net > 0 after cost and tax,
3. beats both controls,
4. survives **Benjamini–Hochberg at q = 0.10** across every rule in the run,
5. same sign in at least 3 of 4 time blocks of the design period.

Survivors (if any) then get **one** run on the holdout. The holdout pass needs n ≥ 30, ₹ net > 0,
and beating the random control again. Nothing is re-tuned after the holdout.

## 7. Data and holdout

| Instrument | Data | Holdout status |
|---|---|---|
| XAUUSD M15 | `data/mt5/XAUUSD_M15.csv` via `corpus_store.load` | **22 May – 6 Oct 2026 already spent** by the H1 PDL-sweep and H4 lower-wick preregs. Only bars after 2026-10-06 are untouched (a few weeks), so XAUUSD would need a forward paper period instead of a historical holdout. |
| BTCUSDT M15 → H1/H4 | `data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv` | 2025-01-01 → 2026-10-08 **unspent** (the sweep-reclaim runner refused it). Design 2020–2024. |

Default proposal: run BTCUSDT (clean holdout) and XAUUSD (design only + forward paper).
The user picks (§12).

## 8. Parallel execution

- **Unit of work = one FM** (all its conditions and both directions). Jobs are independent: same
  label table, read-only.
- **Runner:** a process pool over FMs (`concurrent.futures.ProcessPoolExecutor`, workers =
  CPU cores − 1). Each worker loads the label table once (memory-mapped Parquet), writes one small
  JSON result, and never writes a backtest log. This keeps disk use flat (user rule: no
  full-corpus backtest runs that fill D:).
- **Deterministic:** fixed seeds for the random control per rule (`seed = hash(rule_id)`), so a
  rerun or a different worker count gives byte-identical results.
- **Slice first:** run on a 2-month slice to check timings and outputs, then the full design
  period.
- **GPU is optional.** `research.gpu.exit_parity` already batches the exit step on torch/CUDA
  with a CPU reference. The label build is ~47k bars × 2 directions (XAUUSD) or ~175k (BTC), so
  CPU is enough. The GPU path is only worth wiring if the scan later grows to combinations.
- **Separate from Codex's work:** results go to `results/research/fm_scan/<run_id>/`, code to its
  own module. Nothing in Codex's `research_capabilities.py` or the dashboard is edited. The
  hypothesis screen can later read the scan's result file to show each FM's evidence status.

## 9. Build steps

| # | Step | Reuses |
|---|---|---|
| 0 | Fix the ontology active flags for the 7 config-selected slots (otherwise the unused list and every FM label in the report are wrong). Separate change, needs approval. | `configs/formulas/market_ontology.yaml` |
| 1 | Freeze the candidate list: Tier A + verified Tier B; record FM ids, formula hashes, the grammar and the rule count. | `features.formula_registry`, `research_capabilities` |
| 2 | Write `PREREG.md` (grammar, gates, controls, periods, q-value, seeds) before any outcome. | prereg pattern from `userinvestigation/btc_crt_range/` |
| 3 | Rebuild the label table: TP2-only, schema 9.0, current clock contract. The stored `results/research/oracle_labels/XAUUSD_M15/labels.csv` is **stale** (built 2026-09-29 with `partial_tp_fraction 0.5`, schema 6.0). | `research.oracle.labeler`, `multi_tp_walk`, `corpus_store`, `FeaturePipeline` |
| 4 | Rule evaluator: mask → first-bar entries → sizing/skip → one-at-a-time → ₹/R. | `core.position_sizing` (`size_trade_lots`, `stop_round_trip_cost_per_unit`, `net_profit_at_target_inr`, `AccountRules`, `NetTargetPolicy`) |
| 5 | Controls + gates + BH-FDR. | `research.oracle.scan` (`effective_n`, `block_bootstrap_mean_ci`, `controls`) |
| 6 | Parallel runner + slice run, then full design run. | — |
| 7 | Report page (same style as the BTC trade log: per-rule R list, long/short split, alerts). | trade-log page template |
| 8 | Holdout run for survivors only (BTC), or forward paper (XAUUSD). | holdout lock pattern from `btc_crt_range/run.py` |

Tests: rule evaluator (sizing all-in ≤ budget, skip does not block, one-at-a-time), determinism
(two runs byte-identical, 1 vs N workers identical), no lookahead (thresholds from the design
period only; entry bar < exit bar), and the holdout lock refusing a second run.

## 10. What this can and cannot tell us

- **Can:** whether any single unused FM, used as a plain entry condition, makes money under the
  account rules after fees and tax, on unseen data.
- **Cannot:** say anything about FM combinations, CRT-setup-bound FMs (Tier C), or other
  instruments. A null does not prove the FM is useless inside a strategy; it shows it is not an
  entry signal on its own.
- **Risk:** with ~200 rules, about 10 will look good in the design period by luck alone. The
  BH-FDR gate, the random control and the holdout exist for exactly that; none of them may be
  loosened after results are seen.

## 11. Effort

Steps 1–2: half a day. Step 3: label rebuild, ~1 hour of compute per instrument. Steps 4–6:
about a day including tests. Step 7: half a day. A full scan run is minutes once labels exist.

## 12. Decisions needed before building

1. **Scope of "unused":** only the corrected Tier A + B list above, or also the FMs whose meaning
   changed since F-086 (sweep E01, signed retrace, ATR-absolute momentum)?
2. **Instruments:** BTCUSDT (clean holdout) only, XAUUSD (forward paper) only, or both?
3. **Timeframes:** M15 only, or also H1/H4 (cost per trade is smaller on higher timeframes)?
4. **Account:** A (₹10L, ₹30,000 stop) or B (₹1L, ₹3,000 stop)? The minimum-net rule decides
   which setups can be taken, so results differ.
5. **Step 0 first?** Fix the ontology active flags before the scan (recommended), or let the
   scan use corrected ids internally and fix the ontology separately.

# W4 open items: design plan (2026-11-21)

| Field | Value |
|---|---|
| Status | **DESIGN PLAN. Nothing in it is built.** Each item starts only after the decisions in section 4 are answered. |
| Date | 2026-11-21 |
| Ordered by | Owner, 2026-11-21 ("design plan for open plans") |
| Supersedes | The open parts of [w4-pending-items-fix-plan-2026-11-20.md](w4-pending-items-fix-plan-2026-11-20.md) (W-A, W-C, W-D are done; see section 1) |
| Related | [timeframe-stack design](w4-timeframe-stack-linked-design-2026-11-20.md), tracker `HtmlArtifacts/study_envelope_w4_20261120.html` |
| Authority | Research only. No production authority, no active-config edit (CLAUDE.md 6.5). |

## 1. Where things stand (verified 2026-11-21)

| Closed | Evidence |
|---|---|
| P1 cause (zero setups) | Same code and window: active config 0 RETEST, `v2_htfcrt_2026_08` 1 RETEST + 1 TRADE_OPENED. `ACTIVE_VERSION` changed in `9881a850`. One window only. |
| P7 tracker in a browser | 13 sections, no overflow at 1009 px. Phone width not checked. |
| P9 historical-version pin | `ACTIVE` token + `spine.config_overrides` + `production_config.config_overrides` (commit `50152bf1`). Arms ran with 0 entries. |
| P11 `run_bar_pipeline`, `run_candidate_comparison` | `strict_corpus` windows under `data/`; layer-trace file archived and rebuilt. |
| Stack L0/L1 | `timeframe_stack.py`: all five timeframes with features on a real XAUUSD window; W1 uses a 26-week lead-in (`d7a2f143`). |

| Still open | Section |
|---|---|
| Engine per timeframe (L2) | 2.1 |
| Entry walk, new contract id, `timeframe_ladder` fold-in (L3) | 2.2 |
| P6 run times | 2.3 |
| P2 re-runs on windows with setups | 2.4 |
| P3 `atr` meaning (two parallel trees) | 2.5 |
| P5 `feature_trace_report` classification | 2.6 |
| P4 `run_h_msip_001` full run | 2.7 |
| P8 pre-existing test failures | 2.8 |
| Shared layer-trace corruption risk | 2.9 |

## 2. Designs

### 2.1 Engine per timeframe (L2)

**Goal.** For one study window, run the CRT engine on M15, H1, H4, D1 and W1 (owner: engine on all five). All five in one run folder; no partial run.

**What exists.** `research.timeframe_ladder.config_clone` builds per-timeframe clones for H1 and H4 (`backtest.timeframe`, `parent_crt.timeframe`, `gap_reset_minutes`, TTL, sessions). The active version has `backtest.timeframe = M15`, `parent_crt.timeframe = H4`, `gap_reset_minutes = 120`, `htf_clock_basis = calendar`, `htf_candles_per_range = 16`. Resampled bars carry `available_at` (stack builder).

**Design.**
1. **Bars per timeframe as a corpus file.** Write each projected frame (`<TF>/bars.csv`, canonical OHLCV schema, `research.resample.write_csv`) next to its sidecar `<TF>/bars.parent.json` that names the M15 window as parent, bound to the file sha. `clock_registry._inherit_from_parent` then gives the file the parent's reviewed clock with no in-process declaration (the ladder's `declare_in_process` is not used). **To verify before building:** the sidecar loader reads `derived_from.corpus_path` and `corpus_sha256` and checks the parent exists with that sha; I have not checked whether it accepts a parent of a different timeframe.
2. **Clones.** Extend `knob_specs` to M15, H1, H4, D1, W1, one declared knob set each, applied as in-memory overrides on the active version (`config_overrides`, built this week) instead of writing clone JSON files. Parent chain M15 to H1, H1 to H4, H4 to D1, D1 to W1; W1 is its own parent (owner-confirmed defaults). Each clone also carries its feature-window identity (`FW-<TF>-*`) from the stack.
3. **Per-timeframe feature windows reach the engine.** The engine reads `feature_pipeline` through `get_prod_section`, so the D1 and W1 window overrides apply the same way; `warmup_candles` must equal the derived warmup for that timeframe or the runner refuses (T-16). `warmup_through_first_sweep` is a pipeline argument, not config, so the runner needs a way to pass it for D1/W1. **Open design point (needs the code read):** where `BacktestRunner` builds its `FeaturePipeline`.
4. **Engine run.** `BacktestRunner(cfg_TF, csv_path=<TF>/bars.csv)` per timeframe, output under `<TF>/engine/`, events and `layer_trace` run-scoped. Serial, not parallel (see 2.9).
5. **Fail closed.** Any timeframe that cannot run raises and names itself; the stack run fails as a whole.

**Risks.** The engine's bar-size guards (CH-timeframe-ssot) were written for M15/H1/H4/D1; W1 is now in `BAR_MINUTES` but nothing else has been exercised on W1. Expect fixes at each guard (gap-reset, `modal_bar_minutes` on a weekly series with holiday gaps, session filters that read UTC hours).

**Done when.** One real XAUUSD 3-month run produces five `events.jsonl` files and a cross-timeframe funnel (counts of sweep, displacement, expansion, retest, trade per timeframe), or a named failing guard per timeframe.

**BUILT 2026-11-21** (`src/research/study/stack_engine.py`, run by `scripts/research/timeframe_stack.py`; no skip flag). Answers to the two open points: the sidecar does not check the parent's timeframe, so each `<TF>/bars.csv` names the M15 window (W1: the lead-in window) as its parent and is written in the parent's source clock (`from_utc_series`), no in-process declaration; `BacktestRunner` built its `FeaturePipeline` with no way to pass `warmup_through_first_sweep`, so it gained a constructor argument (default False, unchanged for every other caller). Guards found and fixed on the way: (1) the active version's `shared_native` route admitted only M15 and H4 (a test refused H1); **owner ruling 2026-11-21: generalized to M15 H1 H4 D1 W1**, with the actual-bar-size check applied to every timeframe above M15; (2) `dataset_integrity._TF_MINUTES` lacked W1 (MetricsEngine bar length); (3) `HTFBuilder` calendar ids crashed on W1 keys (tuple, not date). Real window 2026-02-01..2026-04-30: W1 39 bars 0 sweeps, D1 64 bars 1 sweep, H4 383 bars 8/1/1/0/0 (sweep/displacement/expansion/retest/trade), H1 1468 bars 23/9/7/0/0, M15 5865 bars 59/40/27/4/1. Knob values are PROPOSED (ladder values for H1/H4; D1/W1 gap reset 2.5 bars; parent chain M15>H1>H4>D1>W1, so the M15 run uses an H1 parent where production uses H4); owner to confirm. Parity with the production M15 run was not measured.

### 2.2 Entry walk, new contract id, `timeframe_ladder` (L3)

**Goal.** Walk engine events of every timeframe as entries with the production trade object and measured cost, and fold `timeframe_ladder` in.

**Design.**
1. **New measurement-contract id** (owner ruling): drafted as `MC-STATEENTRY-STACK-XAUUSD-V1` (placeholder; owner names and seals it). The old `MC-STATEENTRY-XAUUSD-M15-V1` stays tied to its original corpus and is not re-measured.
2. **Reuse, do not copy.** `research.state_entry.extract` / `walk` / `evaluate` take the per-timeframe events and bars. `multi_tp_walk` and `xau_measured_cost_model` are the walk and cost.
3. **Contract content to settle with the owner:** the population definition per timeframe, the train/holdout split on a 3-month window (the old split was designed for a long corpus), the family size and the multiplicity rule (BH q is used today).
4. **`timeframe_ladder`.** Mark the sealed-month script superseded in the registry (not one-off, not deleted); keep its slice-2 result as history; port its stop floor and controls only if the contract needs them.

**Done when.** The contract draft exists and is sealed by the owner, one real run writes `rows.csv` and `metrics.json` into the run folder, and the registry rows are updated.

**BUILT 2026-11-22, contract still a DRAFT** (`src/research/study/stack_walk.py`, called by `scripts/research/timeframe_stack.py`). Reuses `state_entry.extract` / `walk` / `evaluate`, `multi_tp_walk` and `xau_measured_cost_model`; evaluates per timeframe (BH family per timeframe); writes `entry_walk/rows.csv`, `metrics.json`, `population_fingerprint.json` (`contract_id_draft: MC-STATEENTRY-STACK-XAUUSD-V1`, `economic_claims_allowed: false`). The sealed M15 contract's constants (70/30 split, 96-bar embargo, N_MIN 30, q 0.10) are reused UNCHANGED; the 3-month train/holdout rule and the id name remain the owner's (Q2). Real window 2026-02-01..2026-04-30: units W1 0, D1 1, H4 10, H1 39, M15 134; 4862 rows; every cell INSUFFICIENT (expected at this size; horizons 96 to 480 bars also drop on short series, all counted). `state_entry_walk.py` migrated onto the envelope (and its engine run now writes its layer trace per run); `timeframe_ladder.py` marked RETIRED in the registry (superseded, not deleted). Not done: owner seal of the contract; porting the ladder's stop floor/controls (only if the contract needs them).

**REVIEW FIXES 2026-11-23 (DRAFT rules, owner seals with Q2).** (1) Embargo: the 96-bar M15 embargo is 1 day; each timeframe now uses that 1 day in its own bars (`stack_walk.embargo_bars_for`: M15 96, H1 24, H4 6, D1 1, W1 1); a bar-count 96 put D1's gap at 96 days and W1's at ~1.8 years. Horizons stay bar counts of each timeframe (dropped and counted when the series is short). (2) Multiplicity: ONE BH family (q 0.10) pooled across all five timeframes (`evaluate.train_family` + `evaluate(..., survive=...)`); with no keyword `evaluate` is the sealed M15 contract unchanged. (3) M15 engine runs the ACTIVE version unchanged (parent H4, 16 per range; the H1 / 4 override is removed). (4) Engine artifacts are read strictly (exactly one events file; `research.study.engine_artifacts`, 591bf57b). Re-run on the real window: M15 64 sweeps / 7 retests / 3 trades; units W1 0, D1 1, H4 10, H1 39, M15 145; 5,176 rows; pooled family size 0, all 313 cells INSUFFICIENT.

**OPTION B 2026-11-23 (owner: "B with a fresh fetch to today", "Approved both", then option A for no-sweep).** Corpus: fresh MT5 fetch (broker serves about 2 years of M15: 2024-11-22..2026-11-20) joined onto the reviewed 2024-05-22..2026-10-06 file (44,036 overlapping bars byte-identical) -> `data/mt5/XAUUSD_M15_2024-05-22_to_2026-11-20/XAUUSD_M15.csv` (59,267 rows), clocks declared with the owner's approval. Rule (`research.study.stack_pooled`, `scripts/research/timeframe_stack_pooled.py`): 7 back-to-back train windows 2024-11-21..2026-08-19 pooled (rows inside each window only), one BH family across the stack, train result frozen; 2026-08-20 gap; holdout 2026-08-21..2026-11-20 reserved at the freeze and run once under an exclusive claim. **No-sweep ruling (option A):** a D1 / W1 frame with no sweep in its whole history (4 of 7 train windows in the 2024-25 uptrend; verified on the stack's own bars) stays PRESENT with status `NO_SWEEP_IN_HISTORY`, bars recorded, engine not run, 0 entry units (`feature_pipeline.NoSweepInFrameError` -> `htf.NO_SWEEP_STATUS`); any other missing feature row still fails the run.

**V2 2026-11-24 (owner: "Both", on the F-137 limits).** Draft id now `MC-STATEENTRY-STACK-XAUUSD-V2`; the V1 freeze stays in place, unclaimed. This supersedes "horizons stay bar counts" above. (1) Horizons are wall-clock: the sealed M15 horizons as the same span in each timeframe's bars, ceil, merged (`stack_walk.horizons_for`: H1 1-120, H4 1 3 6 12 30, D1 1 2 5, W1 1). (2) A train entry walks on into the later train runs' bars (`stack_pooled.forward_candles`: M15 joined, agreeing on overlap, no gap, projected by `research.resample`), cut at the day before the holdout (`train_cutoff`, 2026-08-20). (3) Rows carry `walk_end_ts`; `input_selection.oof_scores` purges training rows that walk into the held-out window. Result: F-138.

### 2.3 P6 run times

**Design.** Use `duration_s` from each `study_manifest.json` (already written). Add `docs/governance/study_run_times.json` (script, window, rows, duration_s, date, note). A serial runner `scripts/maintenance/time_study_scripts.py` runs one script at a time on a fixed 2-week window and, separately, a 3-month window, and refuses to start while another backtest process is running. Each script needs its argument set recorded once (some need `--label`, `--off-config`); that list is the first deliverable and is where I expect surprises.

**Cost.** The single XAUUSD 3-month backtest is 94.9 s; the stack run is 74 s; scripts that run arms take 1 to 3 minutes per 2-week window. The 3-month pass over about 45 scripts is hours. I state the estimate before running.

**Done when.** Every migrated script has a measured row or a "failed: reason" row, and the tracker section is generated from the table.

### 2.4 P2 re-runs on windows with setups

**Problem.** The active config produced 0 retests on the windows tried. Scripts that ended on empty results are proven to run, not proven correct.

**Design.** Find windows where the active config yields at least one RETEST and one TRADE_OPENED by scanning 3-month windows over the corpus with the probe built for P1 (30 s per 2-week window), then re-run the P2 scripts on those windows. If no 3-month window yields a trade under the active config, that is itself the result and goes to the owner (it bears on whether the active config is meant to be this selective). **Selection caution:** choosing windows because they have trades is a selection effect; the windows are used to exercise code, not to report performance.

**Done when.** Each P2 script has a run on a window with setups, with a pass or an exact failure recorded.

### 2.5 P3 `atr` meaning: two parallel trees (owner ruling 2026-11-20)

**Design.** Build both variants of `feature_math_decision_flip_probe` (bare `atr` as close-relative, and as price-unit), run both on the same windows, and compare trade outcomes in R. Rules to keep the choice honest (from the standing rules "judge by trade outcome", "measure on a subset first"):
- The metric is named before running. **Needs the owner:** metric and the two windows (one to choose, one to confirm).
- Both variants run on identical bars and the identical walk; the only difference is the `atr` definition.
- The window used to choose is not the window used to confirm.
- The result informs the decision; the intended meaning is still recorded by the owner (CLAUDE.md 6.8: the reviewer does not pick the meaning).

**Done when.** Two trees, one comparison table, one recorded owner decision.

### 2.6 P5 `feature_trace_report` classification

**Problem.** 40 of the 79 schema slots have no normalization label (SMC distances and presence flags, candle-pattern slots, rejection and structure flags). Three stale references are already fixed.

**Design.** Add one classification per slot from its producer, not from a guess:
- `*_distance` slots: `features.smc` uses `signed_atr_distance` (ATR-normalised, signed); `_geometry.py:314` also has a `tanh` squash for some; each label must say which. Read each function.
- `*_present`, pattern flags (`hammer`, `doji_*`, `engulfing_*`, `inside_bar`, `morning_star`, `higher_low`, `lower_high`, `sideways`): categorical or binary (label "NONE: enumerated state").
- Ratios and intensities (`upper_wick_ratio`, `rejection_intensity_*`, `compression_ratio`, `engulfing_strength`): per-slot, with the clip or cap from `feature_pipeline.candle_patterns`.

Then the startup coverage assertion (every slot resolves to one label) is run against all 79. Documentation of existing behavior only; no formula changes.

**Done when.** The report runs on the 100-bar slice and the coverage assertion passes for all 79 slots.

### 2.7 P4 `run_h_msip_001` full run

`main()` rewrites frozen evidence, the findings doc and the hypothesis seed, so it is not run for verification. **Design:** a dry-run harness that calls `build_panel()` (the part the calendar change touched) and stops, with output to a scratch directory. Needs a small refactor of the script's `main()` or a separate probe module; either changes a frozen script, so it is the owner's call.

### 2.8 P8 pre-existing test failures

**Design.** Reproduce each failure on a clean checkout without this week's changes, then classify: stale test, real regression, or owner-gated. Fix only what the owner approves. Includes `test_disp_strength_nonzero_without_bos` (reproduced failing without my change). Per the owner's rule this is last.

### 2.9 Shared layer-trace risk

**BUILT 2026-11-21 (owner chose Q1 b).** `research.bar_pipeline.engine_trace.run_engine_trace` now writes the trace to `<run>/layer_trace/<SYM>_layer_trace.jsonl` through an in-memory `layer_trace.output_dir` override and returns the emitter's own path. Both callers (`run_bar_pipeline`, `run_candidate_comparison`) already use the returned path, so no reader changed. Test: `tests/research/test_engine_trace_per_run.py` (slow, 16 s; shared file checked untouched). Direct `backtest_v2` runs outside the study envelope still use the shared file; not changed.

`results/layer_trace/XAUUSD_layer_trace.jsonl` is one shared append-only file; concurrent runs interleaved writes and produced 116 corrupt lines in 6.5 M. The file was archived and rebuilt, but the cause stays. **Design options:** (a) make `build_bar_matrix` read run-scoped rows only and tolerate nothing else (the join already filters by run id, but it must parse every line first), (b) write the layer trace per run (`results/studies/<id>/<run>/layer_trace.jsonl`), (c) keep the shared file and serialize engine runs. Option (b) is the cleanest and the stack's per-timeframe engine runs make it more urgent; it touches the emitter (`runtime.layer_trace`) and every reader of the shared file.

## 3. Order and dependencies

1. **2.9 first** (per-run layer trace), because 2.1 runs five engines per study and would re-trigger the corruption.
2. **2.1** (engine per timeframe), then **2.2** (entry walk and contract).
3. **2.4** after 2.1 (it reuses the P1 probe; independent of the stack, can run in parallel with 2.1 design reading).
4. **2.3** after 2.1 and 2.2 so the stack scripts are in the timing table.
5. **2.5, 2.6, 2.7, 2.8** are independent of the stack; 2.5 waits for the owner's metric.

## 4. Decisions needed from the owner

| # | Decision | Recommendation |
|---|---|---|
| Q1 | **2.9:** per-run layer trace (b), run-scoped read (a), or serialize runs (c)? | (b). |
| Q2 | **2.2:** name of the new contract id, and who seals it; train/holdout rule for a 3-month window. | I draft the contract, you name and seal. |
| Q3 | **2.5:** the metric and the two windows. | Mean net R per trade on a window chosen for the first, a different 3-month window for the second. Your call. |
| Q4 | **2.7:** may I refactor the frozen `run_h_msip_001.py` so its panel build can run without writing frozen outputs? | No refactor; leave P4 as "inputs verified". |
| Q5 | **2.4:** if no 3-month window gives trades under the active config, is that a finding to report to you (yes) or should I use `v2_htfcrt_2026_08` for the P2 re-runs? | Report; do not substitute a version. |
| Q6 | **2.3:** run the 3-month timing pass now (hours of serial runs), or only the 2-week pass? | 2-week pass now, 3-month pass when the stack is done. |

## 5. Not verified

- Section 2.1 step 1 (whether the sidecar accepts a parent of another timeframe) and step 3 (where `BacktestRunner` builds its `FeaturePipeline`) are unread. They decide the shape of 2.1.
- Cost figures in 2.3 are from this week's runs; none was measured on an idle machine.
- The slot grouping in 2.6 comes from slot names and the SMC code I read; the candle-pattern and rejection slots are not read.

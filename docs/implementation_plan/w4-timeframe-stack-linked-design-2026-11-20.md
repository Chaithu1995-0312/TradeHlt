# W4 timeframe-stack study — linked design (bar_pipeline, candidate_comparison, state_entry_walk, timeframe_ladder)

| Field | Value |
|---|---|
| Status | **DESIGN — nothing built, nothing run.** Code only after the owner confirms §7. |
| Date | 2026-11-20 |
| Ordered by | Owner, 2026-11-20 (three rulings, §1) |
| Authority | Research only. No production authority, no active-config edit (CLAUDE.md §6.5). |
| Parent plan | [w4-backtest-envelope-migration-plan-2026-11-20.md](w4-backtest-envelope-migration-plan-2026-11-20.md) |
| Tracker | `HtmlArtifacts/study_envelope_w4_20261120.html` (P11) |
| Prior program | [Program 12 timeframe ladder](../research/preregistration-program-12-timeframe-ladder.md), [multi-timeframe number validation](../research/multi_timeframe_number_validation_design.md) |

## 1. Owner rulings this design follows

1. **The time-bar stack is W1, D1, H4, H1, M15.** A study run covers **all five, mandatory. No partial studies.**
2. **The engine runs on all five** (not only as context layers).
3. **`state_entry_walk` is re-registered under a NEW measurement-contract id.** The old id `MC-STATEENTRY-XAUUSD-M15-V1` stays tied to its original corpus.
4. `timeframe_ladder` is **incorporated**, not marked one-off. Its sealed one-month slice-2 result stays history.

Carried over: research uses at most a 3-month corpus window (study envelope); synthetic data only inside tests; BNBUSDT is skipped for now (XAUUSD only).

## 2. What each script does today (verified by reading the scripts)

| Script | Timeframes it touches | Engine run | Output |
|---|---|---|---|
| `run_bar_pipeline` | M15 base + H1/H4/D1 resampled layer | optional M15 engine trace | `results/bar_pipeline/…`: bar matrix, fixed-RR oracle |
| `run_candidate_comparison` | M15 base + H4 layer | M15 engine trace | three candidate populations, two exit bases |
| `state_entry_walk` | M15 only | one M15 `BacktestRunner` | engine events walked as entries (`multi_tp_walk`, cost model, train/holdout) |
| `timeframe_ladder` | H1, H4 projected from a sealed one-month M15 parent | `BacktestRunner` at H1 and at H4 through config clones | funnel (`funnel.json`, a docs page) |

None of the four covers the five-timeframe stack, so under ruling 1 **none is a valid study as written**.

## 3. How they link

Shared pieces: `research.resample` (the one H1/H4/D1 bar source, with `available_at` = when the candle was complete), `multi_tp_walk` (the production trade object), `xau_measured_cost_model`, and the study envelope (window, clock, run folder, manifest).

```
study envelope: --source corpus:<M15 parent>@start..end      (one window, clock inherited)
   │
   ├─ L0 BARS      M15 (window) → H1 → H4 → D1 → W1   via research.resample, on the corpus calendar
   │                 each higher bar carries available_at
   ├─ L1 FEATURES  FeaturePipeline per timeframe (calendar passed explicitly)      [bar_pipeline]
   ├─ L2 ENGINE    BacktestRunner per timeframe, config clone per timeframe        [timeframe_ladder clones]
   │                 events.jsonl per timeframe
   ├─ L3 ENTRIES   engine events → entries → multi_tp_walk + cost model            [state_entry_walk, new contract id]
   │                 fixed-RR oracle + candidate populations on the same bars      [bar_pipeline, candidate_comparison]
   └─ L4 RECORD    one run folder, five timeframe sections + one cross-timeframe funnel
```

One run = one window = one run folder. Every layer reads the same five bar sets, so the four scripts' numbers become comparable on the same bytes.

## 4. Gaps found (each verified in source; owner decisions in §7)

| # | Gap | Evidence |
|---|---|---|
| G1 | **No W1 bar size in the engine's bar-size table.** `calendar_periods.BAR_MINUTES` has M1..M30 and the hour grid (H1, H4, D1). `W1` exists only as a calendar rule (`CALENDAR_RULES = ("W1", "MN1")`). The study envelope's `corpus_timeframes` is M1, M5, M15, M30, H1, H4, D1: no W1. | `src/features/calendar_periods.py:61-68`, `configs/research/study_envelope.json:5` |
| G2 | **A 3-month window is too short for the engine on D1 and W1.** Active `backtest.warmup_candles` = 78. A 3-month window holds about 65 D1 bars and about 13 W1 bars, both under 78. (Counts are my arithmetic, not measured on the corpus.) | active config `backtest` section |
| G3 | **No D1 or W1 config clone.** The ladder's `knob_specs` handles H1 and H4 only and raises for anything else; its docstring says "No D1 file". The H1 clone's parent timeframe is H4; the H4 clone's is D1. D1 would need a parent, and W1 has none. | `src/research/timeframe_ladder/config_clone.py:43-63` |
| G4 | **Ladder is pinned to one sealed month**: path, n=2116, sha asserted, and it declares its own clock in-process. | `scripts/research/timeframe_ladder.py`, `research/timeframe_ladder/run.py` |
| G5 | **Historical registries lack `backtest.timeframe`** (tracker P9). A clone sets it explicitly, so the clone route avoids G5 for the five timeframes. | tracker P9 |
| G6 | **Zero trades on H1/H4** in the slice-2 run: no EXPANSION, RETEST or TRADE_OPENED in either events file. A linked run will show empty funnels until this is understood. Cause not re-checked here. | `docs/research/program12-slice2-zero-trade-trace.md` |
| G7 | **`state_entry_walk` uses a fixed output folder** and a contract population tied to its original corpus. | script |

## 5. Proposed shape

1. **One new study, `timeframe_stack`** (workflow W4), on the study envelope. It takes `--source corpus:…@start..end`, builds the five bar sets, and runs L1 to L4 for every timeframe. A run that cannot produce all five fails closed with the missing timeframe named; there is no partial output mode and no flag to skip a timeframe.
2. **Reuse, do not copy:** `research.resample`, the ladder's clone mechanism (extended to M15, D1, W1), `bar_pipeline` features and fixed-RR labels, the candidate-comparison populations, `state_entry` extraction and walk. The four existing scripts become thin entry points to the same code, or are retired in the registry once the new study covers them (owner choice, §7 Q4).
3. **New measurement-contract id** for the entry walk (ruling 3). Draft only; sealing is the owner's step.
4. **Run folder** `results/studies/timeframe_stack/<run_id>/`: `inputs/` (window and sidecar), `W1/ D1/ H4/ H1/ M15/` (bars, features, engine events, entries), `funnel.json` (one cross-timeframe funnel), `study_manifest.json` (corpus sha, active version, clone sha per timeframe).
5. **Tests** synthetic only; time each class.

## 6. Order of work (after confirmation)

1. Resolve G1/G2/G3 (needs §7 Q1 to Q3).
2. Extend the clone mechanism to M15, D1, W1; add W1 to the bar-size table if the owner agrees.
3. Build the five-timeframe bar set on the envelope window.
4. Wire L1 to L4 per timeframe; one real XAUUSD 3-month run.
5. Re-register the entry walk under the new contract id; update the registry rows and tracker.

## 7. Decisions needed from the owner

| # | Decision | Why it matters | My recommendation |
|---|---|---|---|
| Q1 | **Engine on W1/D1 needs more bars than a 3-month window gives (G2).** Options: (a) allow a longer window for this one study; (b) keep 3 months and lower warmup for D1/W1 clones (a governed config change on a clone only); (c) accept D1/W1 runs that report "insufficient bars" and treat that as the finding. | Ruling "no partial studies" and ruling "3-month window" conflict here. | (b) with the clone carrying its own warmup, recorded in the manifest; (c) otherwise fails the no-partial rule. This is a real conflict: please decide. |
| Q2 | **Add W1 to the bar-size table (CH-timeframe-ssot-v1) and to `corpus_timeframes`?** It is a governed table. | Engine on W1 is impossible without it (G1). | Yes, as its own reviewed change. |
| Q3 | **Parent timeframe for each clone.** H1→H4 and H4→D1 exist. Proposed: M15→H1, D1→W1, W1→none (or W1 itself). | The engine's parent-CRT gate needs a parent. | Confirm the chain. |
| Q4 | **Existing four scripts:** keep as thin entry points, or retire once `timeframe_stack` covers them? | Registry counts and `--check`. | Keep as entry points for now. |
| Q5 | **New contract id** name and the sealing step. | Ruling 3. | I draft; you seal. |

## 8. Not verified

- W1 and D1 bar counts in §4 are arithmetic from a 3-month span, not measured on the corpus.
- I read the four scripts and the entry points of the modules they call, not the modules in full.
- G6's cause is not investigated.
- The multi-timeframe number-validation design (2026-10-14) overlaps (W1 to M1 down to the RR layer); I have not reconciled the two. It is the likely owner of the M5/M1 extension.

## 9. Owner decision on Q1 (2026-11-20): option (b), shorter warmup on the D1/W1 clones

Recorded. The finding below was read in source before writing this section and **changes what (b) means**.

- `backtest.warmup_candles` is not a free number. The canonical feature warmup is derived: `required_warmup_rows()` = `ma_periods[0] + (trend_strength_window - 1) + (zscore_window - 1)`, which is 20 + 9 + 49 = **78** on the active config (`src/features/feature_pipeline.py:295`).
- `BacktestRunner` **refuses to start** when its configured warmup is shorter than that value (T-16, 2026-07-23), and `config_validator` rejects such a config (`src/config_layer/config_validator.py:378`).
- So a clone cannot simply set a smaller `warmup_candles`. To honour (b) the D1/W1 clones must **also shrink the feature windows** (`ma_periods[0]`, `trend_strength_window`, `zscore_window`), so the derived warmup falls under the bars the window can supply (about 65 D1, about 13 W1; my arithmetic, not measured).
- That is a meaning change for the feature slots on those timeframes. Standing ruling (schema 11/12): a slot name carries one common meaning. A D1 `ma_slope_z` with a 5-bar z-score is not the same measurement as an M15 one.

**Needs your confirmation before any build (new Q6):** do the D1/W1 clones carry their own declared feature-window set (named per timeframe, recorded in the manifest, never reusing the M15 slot names for different windows), or should the D1/W1 engine runs use only features whose windows already fit? I recommend the first, as a per-timeframe feature configuration declared in the clone and registered as a new governed identity. Nothing is implemented; the W1 bar-size table change (Q2) is still open.

## 10. Owner decision on Q6 (2026-11-20): per-timeframe feature windows

Recorded. D1 and W1 clones carry their own declared feature-window set (`ma_periods[0]`, `trend_strength_window`, `zscore_window` and any other window the derived warmup depends on). Each set is:
- named per timeframe and registered as a new governed identity, so the M15 slot names are never reused for different windows;
- recorded in the run manifest with the derived `required_warmup_rows()` for that timeframe;
- sized so the derived warmup is below the bars a 3-month window supplies (about 65 D1, about 13 W1; arithmetic, not measured).

Not decided and not built: the actual window values (to be derived, not guessed), whether H1/H4/M15 keep the active windows unchanged (my default: yes), and the registration route for the new identity. Still open from §7: Q2 (W1 in the bar-size table), Q3 (parent chain), Q4 (existing four scripts), Q5 (new contract id).

## 11. Build status 2026-11-20 (defaults for Q2 to Q4 confirmed by the owner)

**Built (L0 bars and L1 features only; engine L2 and entries L3 not started):**
- `W1` added to the bar-size table `features.calendar_periods.BAR_MINUTES` (7 days; `resample` already builds W1 through `aggregate_calendar`). Q2 done. 31 existing timeframe-guard and calendar tests pass.
- `build_htf_frame` / `_htf_features` take an optional per-timeframe `cfg` (`research/bar_pipeline/htf.py`).
- New `src/research/study/timeframe_stack.py`: `STACK = (W1, D1, H4, H1, M15)`, `FEATURE_WINDOWS` (D1 and W1 declare their own window sets with identity ids `FW-D1-V1`, `FW-W1-V1`; M15/H1/H4 use the active windows, ids `FW-*-ACTIVE`), `build_stack` (all-or-nothing, raises `StackError` naming the timeframe), `write_stack`.
- New `tests/research/test_timeframe_stack.py`: 5 tests pass (synthetic data only; the slow class is about 28 s).

**BLOCKER found (measured on synthetic bars, not yet on the real corpus):** D1 and W1 get **no feature row** even with the shorter declared windows (derived warmup 18 and 8). `FeaturePipeline.finalize()` rejects non-finite canonical values after warmup, and `candles_since_sweep` is not finite until the first sweep. On M15/H1/H4 the first sweep arrives inside the 78-row warmup, so they pass. On D1 the NaN positions were rows 18 to 22 (67 candles); on W1 rows 8 to 16 (29 candles, so a real 13-bar W1 window cannot clear it). The first-sweep position is data-dependent, so a smaller warmup number cannot fix it. This is the already-recorded pending item "candles_since_sweep pre-sweep NaN" (memory: live continuation of backtest), now blocking the D1/W1 legs of a full-stack run.

**Not built:** the study script `scripts/research/timeframe_stack.py`, the per-timeframe engine clones (M15/H1/H4/D1/W1), the entry walk, the new contract id. No real XAUUSD run was made.

**Decision needed (Q7):** how D1/W1 handle pre-sweep `candles_since_sweep`. Options: (a) fix the feature itself (pre-sweep value becomes a defined sentinel plus the existing `candles_since_sweep_valid` flag, which already exists at `feature_pipeline.py:1273`; a governed feature-identity change); (b) D1/W1 clones declare a warmup that is the data-dependent first-sweep row (not a fixed number; fails closed if no sweep occurs); (c) D1/W1 exclude `candles_since_sweep` from their canonical set (a per-timeframe feature set, larger change).

## 12. Q7 decided 2026-11-20: option (b), data-dependent warmup (F-131 kept intact)

Owner first chose (a) (define the pre-sweep value), then, shown the F-131 conflict (2026-11-16: pre-sweep `candles_since_sweep` stays PENDING, neither batch NaN nor live 0.0 to change), chose **(b)**.

**Built:** `FeaturePipeline(..., warmup_through_first_sweep=False)` (opt-in, default off, every production caller unchanged). When on, `finalize()` extends the warmup to the first row where `candles_since_sweep_valid` is true; a frame with no sweep raises. The pre-sweep value is not defined anywhere. `timeframe_stack.THROUGH_FIRST_SWEEP = {D1, W1}`; M15/H1/H4 unchanged.

**Measured on synthetic bars (not real data):** D1 on 67 candles gives 44 feature rows (derived warmup 18), on 208 gives 185. W1 on 9 candles has no sweep and the stack fails closed naming W1; on 29 candles W1 gives 12 rows. So a real 3-month window (about 13 W1 bars) may fail the full stack on W1 when no sweep occurs; that is a fail-closed result, not a defect. Tests: 8 in `tests/research/test_timeframe_stack.py` pass; `tests/test_feature_pipeline.py::test_disp_strength_nonzero_without_bos` fails with and without this change (pre-existing).

**Next (not started):** study script `scripts/research/timeframe_stack.py`, engine clones per timeframe (L2), entry walk and new contract id (L3), real XAUUSD run.

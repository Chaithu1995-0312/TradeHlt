# W4 (production-spine replay / backtest) scripts onto the study envelope — implementation plan

Date: 2026-11-20 · Status: **PLANNED** (nothing implemented; Phase 0 needs owner approval)
Parent: [research-workflow-coverage-plan-2026-11-19.md](research-workflow-coverage-plan-2026-11-19.md) §8
(study envelope, `CH-study-envelope-20261119`). Registry: `docs/governance/study_registry.json`.

## 0. Revision 2026-11-20 (owner rulings): supersedes §2 and Phase 0

Owner rulings, 2026-11-20:
- "Backtestrunner must use hisotrical data for 3 months"
- "Only tests need to use synthetic data", with the follow-up choice to refuse synthetic sources
  outside tests.

Correction: **no kernel bridge is needed.** §2 rejected option D because the temp file would have
"no clock record". That was wrong. The repository already has one window authority,
`data_ingestion.corpus_window.derive_window` (`src/data_ingestion/corpus_window.py:41`), used by
the dashboard Backtest Lab and `backtest_v2 --start/--end`. Its window file carries a
`.parent.json` sidecar, and `clock_registry._inherit_from_parent` uses it to inherit the parent's
reviewed clock (corpus clock contract §13). Phase 0 is therefore **dropped**, and decisions 1–2 in
§7 are void.

What replaces it:
- `src/research/study/backtest.py`:
  - `backtest_window(run, data, cfg)` cuts the study window with `derive_window`, using the
    runner's own `warmup_candles` / `htf_candles_per_range` / `htf_clock_basis`, into the run
    folder's `inputs/`;
  - `run_backtest(...)` runs `BacktestRunner(cfg, csv_path=window)` and records `active_version`,
    `config_version`, `pinned` and the window in the manifest `notes.backtests`.
- `research.study.sources.load_source` refuses `synthetic:` unless pytest is running.

Decisions 3–4 in §7 are applied: the 23 registry-only rows are set in `study_registry.json`, and
historical pins stay explicit.

**New finding (measured 2026-11-20):** one `BacktestRunner` run on 300 synthetic bars took 178.6 s.
Of that, 124.6 s was 196 calls to `features.registry._loader.load_ontology`. The YAML parse is
cached, but every call returns `copy.deepcopy` of the whole ontology (about 0.64 s each), and
`composition_registry.compute_composition` calls it on each sweep→displacement check. A further
46 s was `training_trigger._drift_gate_open`. These costs scale with sweep events, not bars.
A real 3-month run, `corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30` on `ACTIVE_VERSION`
`v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11`, unpinned:
- `run_backtest` took **405.6 s**;
- the window held **5,865 rows**, of which **78 are warmup** (first bar 2026-01-30 02:30 UTC);
- the run folder took **740 KB**;
- the manifest was COMPLETED, with the window CSV and `.parent.json` sidecar recorded as artifacts.

A Wave 2 sweep with N arms costs about N × 7 minutes per real run. A cache fix in the feature layer is production code
under the feature-layer mutation freeze, so it needs owner approval.

## 1. Scope

W4 is the largest workflow in the study registry. After the zone-mapping family moved
(commit 5ed88e0f), **61 W4 entry scripts are still LEGACY**, holding 26,257 lines (36 in
`scripts/analysis/`, 25 in `scripts/research/`). This plan says how each one reaches one of
two end states:

- `envelope: ENVELOPE`: the script reads `--source` (a corpus window of at most 3 months, or
  synthetic bars) and writes `results/studies/<study_id>/<run_id>/` with `study_manifest.json`;
- or a hand-set registry `status` / `workflow_override` with a note saying why it is not migrated.

Out of scope: the other workflows, changes to research conclusions, and parity work (owner
ruling 2026-11-19: "We can ignore parity").

Survey method: AST and text scan of each script's flags, loaders and spine calls, done on
2026-11-20. Scratch tools: `w4_survey.py` and `w4_families.py` in the session scratchpad.

Survey facts (verified 2026-11-20):

| Fact | Count of 61 |
|---|---|
| Load bars through `CandleLoader` (whole corpus file) | 42 |
| Name a hard-coded `data/*.csv` path | 29 |
| Pin a literal historical config version, not `ACTIVE_VERSION` (§4.0) | 10 |
| Write under `results/` outside `results/studies/` | 52 |
| Referenced by at least one test | 19 |
| Currently modified in the working tree (other sessions) | 0 |

## 2. The blocking design issue: `BacktestRunner` cannot take a window

The envelope hands a script a **bounded window** (`StudyData.frame`). `BacktestRunner`
(`src/runtime/backtest_v2.py:3044`) only builds features from a **whole corpus file**.
It runs `BacktestRunner(cfg, csv_path=...)`, which calls `corpus_store.load(csv_path)` and
builds the FeaturePipeline frame from that whole corpus. `CandleLoader(filepath)` does the
same, although `CandleLoader.from_admitted_corpus(corpus)` (`:1290`) already accepts an
in-memory corpus.

| Option | What it costs | Verdict |
|---|---|---|
| **A. Windowed corpus bridge (kernel side)** | Two kernel changes. (1) `corpus_store.window_view(corpus, start, end, warmup_bars)` returns an `AdmittedCorpus` holding only the window's bytes plus lead-in bars, with its own `sha256`, `parent_sha256` and window recorded. (2) `BacktestRunner(cfg, corpus=...)` as an alternative to `csv_path=`; everything after admission already reads `self.corpus`. Plus `corpus_store.from_frame(...)`, an identity-only, unbound UTC corpus for synthetic bars. | **Recommended.** It is small, and it lives on the kernel side, so it adds no kernel→research import. It is production code, so it needs approval and the construction protocol (§3.3b). |
| B. Run the whole file, then filter trades to the window | No kernel change | Rejected. It breaks the 3-month rule and the no-full-corpus-runs rule (full runs fill D:). |
| C. Programmatic `BacktestRunner(cfg)` with no csv_path | No kernel change | Rejected. That path has no features, and the CRT engine needs canonical features at RETEST (EPIC-84 A3b), so results would be wrong. |
| D. Write the window to a temporary CSV in the run folder | No kernel change | Rejected. The temp file has no human-reviewed clock record, and faking one bypasses the clock contract. |

Open sub-questions for Phase 0:
- **Warmup length is UNKNOWN.** Find it from the FeaturePipeline's longest lookback and the
  CRT engine's initialisation (`warmup_candles`, HTF seed), and put it in
  `configs/research/study_envelope.json` (no silent default, §6.5). Trades that open before
  the window start are excluded and counted in the manifest.
- **Identity.** A window view is a derived object, not a stored corpus. It must not be admitted
  as an L0 corpus. The manifest records the parent `sha256` and the window. Check this against
  `CANONICAL_LAYER_IDENTITY_CONTRACT.md` (CLOSED) before coding; if it conflicts, that is
  a TruthConflict and needs a decision.
- **Byte-identity guard.** With `csv_path=`, behaviour must not change. The test is that the same
  corpus gives an identical ledger through `csv_path=` and through `corpus=load(csv_path)`.

## 3. Families and end states

| Family | Scripts | Lines | End state | Wave |
|---|---|---|---|---|
| **C** CRT / feature replay on a frame | 12 | 8,333 | migrate. The pattern is the zone family's: the owning module accepts a loaded frame plus calendar. | 1 (no kernel change) |
| **R** Misclassified (stats / resample) | 6 | 1,116 | `workflow_override` W6/W7, migrated with those workflows | 1 (registry only) |
| **B** `BacktestRunner` probes with `main()` | 13 | 6,215 | migrate through the shared harness | 2 (after Phase 0) |
| **B′** `p1`–`p4` module-level probes (no `main()`) | 7 | 2,759 | wrap in `main()`, then migrate as B | 2 |
| **M** Model shadow / evidence (multi-instrument) | 5 | 1,107 | migrate, one `--source` per run (a wrapper loops instruments) | 3 |
| **X** Hard-coded long window (6 months, 2 years, BTC H4) | 6 | 2,415 | `crt_guard_ablation_run` → migrate (it is parameterised). The other 5 → `ONE_OFF` (finished studies; their windows break the 3-month rule) | 3 |
| **P** Parity / A-B / one-off gates | 9 | 3,474 | `ONE_OFF` (parity is ignored). `promotion_dryrun` → `workflow_override` W8 (governance, not a study) | 1 (registry only) |
| **O** Other (`e1_retest_depth_max_probe`, `xauusd_phase1_finish_validation`) | 2 | 555 | `ONE_OFF` (the first is a sibling of the parity sweep; the second is a finished Phase-1 validation) | 1 (registry only) |
| **L** Library (`crt_occupancy_lib.py`, imported by its smoke script) | 1 | 283 | `workflow_override` W8 with a note "library" (`STATUS` has no LIBRARY value) | 1 (registry only) |

Totals: **38 migrate** (C 12 + B 13 + B′ 7 + M 5 + 1 from X) and **23 registry-only**
(R 6 + P 9 + O 2 + 5 from X + L 1). Together these are all 61.

Family members (from the survey):
- **C:** `link001_choch_measurement`, `run_h_msip_001`, `run_h_msip_002`,
  `xauusd_episode_semantic_reconstruction`, `crt_episode_number_trace`,
  `crt_fail_reason_diagnostic`, `feature_math_decision_flip_probe`, `run_crt_trace_workflow`,
  `session_filter_funnel_probe`, `trade_intent_ownership_shadow`,
  `xauusd_crt_transition_trace`, `xauusd_excel_feature_state_trace`.
- **B:** `crt_occupancy_feeder_smoke`, `execution_planner_replay`, `consensus_sweep`,
  `crt_xauusd_runtime_trace`, `detection_sweep`, `equation_validation`, `f048_decision_probe`,
  `phase1_resolver_replay_evidence`, `phase1_shadow_memory_subsystem_probe`, `session_sweep`,
  `shadow_cross_range_restoration_probe`, `soft_conf_ema_double_update_probe`,
  `xauusd_crt_baseline_trace`.
- **B′:** `p1_sweep_memory_diag`, `p2_disp_exemption_diag`, `p3a_zone_attribution_diag`,
  `p3b_session_relax_diag`, `p3c1_build_trade_audit`, `p3c_zone_relax_diag`,
  `p4_execution_intent_attribution`.
- **M:** `bitnet_shadow_diagnostic`, `dimensional_mix_shadow_diagnostic`,
  `gate_measurement_m_gate_01`, `model_shadow_protocol`, `model_evidence_survey`.
- **X:** `htf_objective_gate_shadow`, `htf_parent_telemetry_extract`, `mode_c_btcusdt_h4_study`,
  `crt_guard_ablation_6m`, `crt_guard_ablation_run`, `crt_predicate_failure_census_6m`.
- **P:** `crt_parity_sweep`, `live_path_replay`, `parity_v5`, `phase6e_shadow_ab`,
  `promotion_dryrun`, `verify_m5_resample_parity`, `bnb_ema_gate_ab`, `ledger_parity`,
  `pit_swing_gateon_ab`.
- **R:** `build_resampled_data`, `m5_mtf_information`, `phase_e_structural_asymmetry`,
  `transition_information`, `process_characterizer`, `process_diagnostics`.

`C` scripts that load through `CandleLoader` (`crt_fail_reason_diagnostic`,
`xauusd_crt_transition_trace`) need the Phase 0 corpus too. Move them into Wave 2 if their
frame path is not enough.

## 4. Phases

**Phase 0: kernel bridge (owner approval required; construction protocol §3.3b).**
1. Write an impact manifest covering `data_ingestion/corpus_store.py`,
   `runtime/backtest_v2.py`, `configs/research/study_envelope.json` and the affected topic docs
   and citations (§6.3 / §6.4).
2. Add `window_view`, `from_frame` and `BacktestRunner(corpus=)`. Every change is additive; the
   `csv_path=` path stays untouched.
3. Tests, all on synthetic data except one: a window view keeps only the requested bars plus
   the lead-in; identity records the parent; the `csv_path` and `corpus` ledgers are
   byte-identical on a small fixture corpus; a synthetic corpus runs through `BacktestRunner`.
4. Measure the warmup length and record it in the config.

**Phase 1: shared harness and Wave 1 (no kernel change; can start before Phase 0 is approved).**
1. Move Family C onto the envelope. Each owning module gets a frame entry point; the script is
   a thin `body()`. The pattern is in commit 5ed88e0f.
2. Set the 23 registry-only rows (R, P, O, L, five of X) with `status` / `workflow_override`
   and a one-line note each. These hand fields survive regeneration.
3. Write `research.study.backtest.run_window(run, data, *, config_version=None, overrides=None)`
   for Wave 2. It resolves config from `ACTIVE_VERSION` (§4.0) unless the script declares a pin.
   It records `active_version`, `config_version` and `pinned: true/false` in the manifest. It
   sends `output_dir` and the runner's logs into the run folder.

**Phase 2: Wave 2 (B and B′, 20 scripts, after Phase 0).** Each script drops `--csv`,
`--instrument` and hard-coded paths, and gets `--source`. Its body calls `run_window`. Scripts
with a historical pin keep the pin, now explicit and recorded; nothing switches config silently.

**Phase 3: Wave 3 (M and `crt_guard_ablation_run`, 6 scripts).** Multi-instrument scripts take
one source per run. `model_shadow_protocol --months` is replaced by the source window.

## 5. Per-script recipe (each migrated script)

1. Read the script and the module it calls. Name the data input and the outputs.
2. Add a frame or corpus entry point to the owning module if there is none. Keep the old
   function as a thin delegate (as `map_corpus_frame` → `map_frame` was done).
3. Rewrite the CLI as `SPEC` + `body()` + `main(argv)`. Keep the script's own printed summary.
   Put every artifact through `run.write_*`.
4. Add `--instrument` only where the CRT engine needs a production-config key and the source is
   synthetic (F-057 refuses unknown symbols; never add SYNTHETIC to the production symbol map).
5. Test: one parametrised synthetic smoke per family file under `tests/research/`, marked
   `slow` where a class takes 10 s or more. Record the time in
   `docs/reference/test-class-timings.json` with `record_test_timings.py`.
6. Run `research_workflow_census.py --write`, then `--check`.

Expected test cost (an estimate, not measured): the zone family took about 10 s per script on
700 synthetic bars. `BacktestRunner` on the same bars is **UNVERIFIED**; Phase 0 measures it
before Wave 2's tests are sized.

## 6. Acceptance criteria

- All 61 W4 rows are either `ENVELOPE` or carry `status` / `workflow_override` with a note.
- `research_workflow_census.py --check` passes, and `test_study_registry.py` passes.
- `test_runtime_boundary.py` passes without new exception entries; the bridge is kernel-side.
- No migrated script can read more than `max_window_months`; every manifest records its source
  identity and config version.
- Every migrated script has a passing synthetic test, and the test class times are in the
  timings ledger.
- Phase 0 only: the `csv_path` ledger is byte-identical to the `corpus` ledger, and doc
  citations and topics are synced.

## 7. Decisions needed

1. **Approve Phase 0**, the kernel bridge (`window_view`, `from_frame`, `BacktestRunner(corpus=)`),
   as an additive production-code change. Without it, Wave 2 and Wave 3 (26 scripts) cannot
   run inside the 3-month rule.
2. **Window identity:** a derived view recorded with its parent `sha256`, never admitted as a
   stored corpus. Confirm, or name a different rule.
3. **Registry-only rows:** mark the 5 long-window scripts and the 9 parity/A-B scripts
   `ONE_OFF` rather than migrating them.
4. **Historical pins:** the 10 scripts pinning an old config version keep the pin (recorded in
   the manifest) rather than moving to `ACTIVE_VERSION`. Moving them would change what they measure.

## 8. Coordination

Codex's open task (2026-11-19, `CH-behavior-rulings-20261119`, uncommitted, last write 23:55
IST) touches `src/features/market_context.py`, tests and docs. None of the 61 scripts, nor
`backtest_v2.py`, `corpus_store.py` or `src/research/study/`, are modified in the working tree.
Re-check `git status` before each wave and commit only explicit paths.

## History

- 2026-11-20: plan written from the AST/text survey of the 61 LEGACY W4 rows.

## Progress: Wave 2 (2026-11-20)

19 of the 20 Wave 2 scripts run on the envelope. `research.study.backtest.run_legacy_backtest_script`
takes `--source corpus:<path>@YYYY-MM-DD..YYYY-MM-DD`, cuts the 3-month window (plus warmup) with
`derive_window`, and runs the script's own logic on it through `--csv`; the other arguments stay the
script's. Module-level scripts (`p1`–`p4`, `p3c1`) re-run themselves through `runpy` on the window.
Real 3-month run: `crt_occupancy_feeder_smoke` on 2026-02-01..2026-04-30 (5,865 rows, 78 warmup) COMPLETED in 219 s.

- `xauusd_crt_baseline_trace` is not migrated: it is pinned to the full-corpus sha256, which a window cannot
  satisfy. Registry status `ONE_OFF`.
- `crt_occupancy_feeder_smoke --limit N` fails whenever N is below the feed count (the CRT run binding needs the full
  admitted feed). The failure predates the migration; run it with a large `--limit`.
- Not run end to end on real data (each is about 7 minutes per BacktestRunner pass; sweeps multiply it): the other 18
  scripts are covered by the adapter tests and by `tests/research/test_study_backtest_scripts.py` (entry point,
  W4 spec, synthetic refused outside tests).
- Wave 3 (12 frame-based CRT replay, 6 multi-instrument) is next.

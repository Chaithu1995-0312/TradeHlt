# W4 BacktestRunner scripts on 3-month historical windows (synthetic only in tests)

## Context

61 W4 (backtest / spine replay) scripts are still LEGACY in `docs/governance/study_registry.json`.
The plan in `docs/implementation_plan/w4-backtest-envelope-migration-plan-2026-11-20.md` (written
2026-11-20) asked for a kernel change: a windowed-corpus bridge plus `BacktestRunner(corpus=)`.
The owner has now ruled:

- **BacktestRunner runs use historical data, 3 months.**
- **Only tests use synthetic data.** Study scripts run from the command line refuse a synthetic
  source (owner choice: "refuse outside tests").

Re-reading the code shows **no kernel change is needed**. The existing
`data_ingestion/corpus_window.derive_window` (`src/data_ingestion/corpus_window.py:41`)
already cuts a dated window from an admitted corpus. It pulls the start back by the warmup bars,
aligns to the HTF grid, writes the rows in the parent's source representation, and writes a
`.parent.json` sidecar. Through that sidecar `clock_registry._inherit_from_parent`
(`src/data_ingestion/clock_registry.py:313`) lets the window inherit the parent's reviewed
clock (contract §13). The dashboard (`control_plane/backtest_lab_api.py:470-495`) and
`backtest_v2 --start/--end` (`src/runtime/backtest_v2.py:6176-6200`) already use it. The
window is a normal corpus file, so `BacktestRunner(cfg, csv_path=window)` and
`CandleLoader(window)` work unchanged.

For tests, `tests/conftest.py:55` already declares the pytest tmp tree as `constructed_utc`. A
synthetic CSV written there is admitted, and the same file outside pytest is refused by the
clock gate.

The earlier plan's "Option D rejected (no clock record)" was wrong. Phase 0 (the kernel bridge) is
dropped, and the repo plan doc is corrected in the same change.

## Approach

### 1. Envelope: historical window for BacktestRunner — new `src/research/study/backtest.py`
- `backtest_window(run, data) -> dict`:
  - **corpus source:**
    - reload the parent with `corpus_store.load(data.identity["path"], instrument, sequence_check=False)`;
    - read `warmup_candles`, `htf_candles_per_range` and `htf_clock_basis` from
      `get_prod_section("backtest")` with `require_all`, copying `backtest_lab_api.py:477-479`
      so there is no silent default;
    - call `derive_window(parent, instrument, start_day, end_day, ..., out_dir=run.dir / "inputs",
      selection_rule="study <study_id> <spec>")`;
    - register the window CSV and its sidecar as run artifacts;
    - return `{path, sha256, rows, warmup_bars, first_utc, last_utc}`.
  - **synthetic source (tests only):**
    - write `data.frame` to `run.dir/inputs/SYNTHETIC_M15.csv` (in tests, `run.dir` is `tmp_path`,
      which is already clock-declared);
    - a `ClockProvenanceError` is re-raised with a message saying synthetic bars are for tests.
- `run_backtest(run, data, *, instrument, config_version=None, overrides=None) -> (metrics, runner)`:
  - builds `BacktestConfig` the way the scripts do today;
  - config comes from `ACTIVE_VERSION` through `config_layer.production_config` (§4.0) unless the
    script declares a pin;
  - runs `BacktestRunner(cfg, csv_path=window).run(CandleLoader(window, instrument).stream(), ...,
    output_dir=run.dir / "backtest")`;
  - the manifest summary records `active_version`, `config_version`, `pinned`, the window and the
    parent `sha256`.
- Reuse: `derive_window`, `corpus_store.load`, `get_prod_section`, `require_all`,
  `BacktestConfig` / `BacktestRunner` / `CandleLoader` from `runtime.backtest_v2`. Do not copy
  the window rule.

### 2. Envelope: refuse synthetic outside tests — `src/research/study/sources.py`
- `load_source`: a `synthetic:` spec raises `StudySourceError` unless pytest is running
  (`PYTEST_CURRENT_TEST` in the environment). The message: "synthetic bars are for tests; use
  `corpus:<path>@YYYY-MM-DD..YYYY-MM-DD` (at most 3 months)".
- Update the docstrings in `sources.py` / `envelope.py`, and the examples in the six zone scripts,
  which currently show `--source synthetic:...` as a CLI example.
- Add tests in `tests/research/test_study_envelope.py`:
  - synthetic is refused when `PYTEST_CURRENT_TEST` is removed with `monkeypatch.delenv`;
  - synthetic is accepted under pytest.

### 3. Wave 1: registry-only rows (no code)
Set `status` / `workflow_override` and a note for 23 rows in `study_registry.json`. These hand
fields survive `research_workflow_census.py --write`.
- **P, parity / A-B (9) → `ONE_OFF`:** `promotion_dryrun` gets `workflow_override` W8 instead,
  because it is governance, not a study.
- **O (2) → `ONE_OFF`.**
- **X, long windows (5) → `ONE_OFF`:**
  - `htf_objective_gate_shadow`
  - `htf_parent_telemetry_extract`
  - `mode_c_btcusdt_h4_study`
  - `crt_guard_ablation_6m`
  - `crt_predicate_failure_census_6m`
- **R (6) → `workflow_override` W6 / W7.**
- **L (1), `crt_occupancy_lib` → W8, note "library".**

### 4. Wave 2: BacktestRunner probes (B 13 + B′ 7), one script at a time
The recipe, with `scripts/analysis/ledger_parity.py`-style scripts as the template:
- drop `--csv`, `--instrument` as the data path, and hard-coded `data/*.csv` paths;
- write `SPEC` + `body()` + `main(argv)` + `study_parser`;
- the body calls `backtest_window` / `run_backtest`;
- keep `--instrument` only as the config key;
- keep each script's printed summary;
- keep an existing literal config pin, now explicit and recorded.

`p1`–`p4` are module-level code and are wrapped in `main()` first. Representative scripts:
- `scripts/analysis/session_sweep.py`
- `scripts/analysis/detection_sweep.py`
- `scripts/analysis/f048_decision_probe.py`
- `scripts/analysis/p3b_session_relax_diag.py`
- `scripts/research/execution_planner_replay.py`

### 5. Wave 3: frame-based CRT replay (C 12) and multi-instrument (M 5 + `crt_guard_ablation_run`)
- **C:** the zone-family pattern (commit 5ed88e0f). The owning module accepts a loaded frame plus
  calendar. Scripts that use `CandleLoader` (`crt_fail_reason_diagnostic`,
  `xauusd_crt_transition_trace`) use `backtest_window` instead.
- **M:** one `--source` per run; `model_shadow_protocol --months` is replaced by the source window.

### 6. Docs, registry, logs (each wave)
- Correct `docs/implementation_plan/w4-backtest-envelope-migration-plan-2026-11-20.md`:
  - drop Phase 0;
  - record the owner rulings and the `derive_window` route.
- Regenerate the registry with `research_workflow_census.py --write`, then run `--check`.
- Record test class timings with `scripts/maintenance/record_test_timings.py`.
- Session log entry in `assistant_project.md`.
- Commit explicit paths only. Codex's uncommitted behavior-rulings files (`market_context.py`,
  `system_flow_atlas.html`, and others) are not touched; re-check `git status` before each wave.

## Critical files
- New: `src/research/study/backtest.py`, `tests/research/test_study_backtest.py`
- Edit: `src/research/study/sources.py`, `src/research/study/__init__.py` (exports),
  `docs/governance/study_registry.json`, the W4 scripts per wave, and the W4 plan doc
- Not touched: `src/runtime/backtest_v2.py`, `src/data_ingestion/*` (reused as they are)

## Verification
1. `tests/research/test_study_backtest.py` (synthetic, under pytest):
   - write synthetic bars, call `backtest_window` + `run_backtest` with `--instrument XAUUSD`;
   - assert the manifest records the window, the sidecar exists and `metrics` are returned;
   - a synthetic source with `PYTEST_CURRENT_TEST` unset raises `StudySourceError`;
   - time the class and mark it `slow` if it takes 10 s or more.
2. One real 3-month historical run per wave, on the CLI, for example:
   ```
   venv/Scripts/python.exe scripts/analysis/session_sweep.py --source corpus:data/mt5/XAUUSD_M15.csv@2026-02-01..2026-04-30 --instrument XAUUSD
   ```
   Check:
   - `study_manifest.json` is COMPLETED;
   - `inputs/XAUUSD_W2026-02-01-to-2026-04-30-r*.csv` and its `.parent.json` exist;
   - the window holds about 3 months plus `warmup_candles` bars;
   - the disk used under `results/studies/` is small.
3. A synthetic source from the CLI is refused with the new message.
4. Scoped tests pass, by file name:
   - `test_study_envelope.py`
   - `test_study_registry.py`
   - `test_study_migrated_scripts.py`
   - `test_runtime_boundary.py`
   - `tests/data_ingestion/test_corpus_window.py`
   - each migrated script's own test
   - `research_workflow_census.py --check` is clean.

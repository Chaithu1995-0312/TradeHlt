# Research, training and analysis workflows: census and code-coverage design plan

Date: 2026-11-19. Status: **IN PROGRESS** — study envelope, study registry and timing ledger built (section 8); coverage phases P1–P5 not started.

## 1. Question

How many workflows do `scripts/research/`, `scripts/training/` and `scripts/analysis/` contain? How does each one reach the shared code in `src/`? How should code coverage be designed for them, given the research-framework unification work already done?

## 2. Method (AST only, nothing executed)

Three scratch tools, copied with their outputs to the Codex workspace `outputs/test-validation-plan/research-workflows/`:

| Tool | What it does |
|---|---|
| `census.py` | Parses every `*.py` file in the three folders (376 including package modules, 0 parse errors): entry shape, direct imports, call names, artifact writes, and whether it uses `ast`/`inspect`, reads `src/`/`docs/`, or reads `results/`/`logs/`/JSONL. |
| `trace.py` | Follows each of the 368 top-level entry scripts' imports **transitively** through research-owned code (sibling scripts + `src/research/**`). Records which production-spine modules it reaches. |
| `cluster.py` | Assigns each script to one workflow by rule (below). Joins the coverage union `coverage-union-after-root/result.json`, which was measured 2026-11-18 before today's test repairs. |

Each stage means "the traced import closure touches this module":

| Stage | Modules |
|---|---|
| LOAD | `data_ingestion.corpus_store`, `corpus_gate`, `research.bar_pipeline` |
| FEATURES | `features.feature_pipeline`, `features.bar_feature_frame` |
| STATE | `features.crt_state_resolver`, `config_layer.crt_engine_v2`, `engines.crt_engine` |
| BACKTEST | `runtime.backtest_v2`, `runtime.backtest_bitnet`, `governance.strategy_backtest`, `research.strategy_execution` |
| WALK | `research.measurement`, `research.oracle`, `semantics.trading.outcome` |
| COST | `research.costs`, `research.mt5_cost_calibration`, `governance.measurement_basis` |
| CONTRACT | `governance.measurement_contract*`, `research.contracts`, `research.experiment_spec` |
| FRAMEWORK | `research.runner`, `registry`, `hypotheses`, `controls`, `qualification`, `cli` |
| TRAIN | `training.*`, `core.model_registry`, sklearn, torch, BitNet trainer |

Workflow rule, first match wins:
1. TRAIN, or the script lives in `scripts/training`: **W1**.
2. FRAMEWORK: **W2**.
3. CONTRACT together with WALK or COST, or WALK alone: **W3**.
4. BACKTEST or scoring: **W4**.
5. STATE or FEATURES only: **W5**.
6. LOAD or STATS only: **W6**.
7. Fetch or live alert: **W7**.
8. Uses `ast`/`inspect`, or reads source or docs without reading results: **W9**.
9. Reads `results/`, `logs/` or JSONL: **W10**.
10. Anything else: **W8**.

This is a rule-based classification. Some placements are approximate:
- A zone study that imports sklearn lands in W1.
- A few studies that read a `docs/` path land in W9, for example `rerun_xau_metals_m4.py`.

The per-script assignment is in `workflows.json`.

## 3. Findings

### 3.1 Shape of the folders

| | research | training | analysis | total |
|---|---|---|---|---|
| Entry scripts (top level) | 195 | 13 | 160 | 368 |
| Lines | | | | 136,843 |
| Statement coverage of the folder | 4% | 8% | 18% | |

Analysis specifics:
- **71 of its 160 scripts touch no runtime stage at all.** These are the repository's self-analysis tools (censuses, lints, code maps, registry generators) and analysers of run artifacts and logs. W9 and W10 were added for them.
- **20 analysis scripts depend on `src/research/probes`**, the probe library extracted in the 2026-09 consolidation. It is only 114 of 315 statements covered (36%).
- **6 analysis scripts import a sibling script**, led by `xauusd_excel_feature_state_trace.py` (4). Across all three folders there are 21 such scripts.
- **Most imported production modules from analysis:** `runtime.backtest_v2` (175 import sites), `features.feature_schema` (119), `config_layer.production_config` (118), `features.feature_pipeline` (95), `config_layer.crt_engine_v2` (87), `data_ingestion.corpus_store` (62).

### 3.2 The ten workflows

| # | Workflow | Scripts | Lines | Families (individual flows) | Script statements covered | Scripts any test touches |
|---|---|---|---|---|---|---|
| W1 | Model training / offline model evaluation | 57 | 22,736 | 41 | 703/11,425 (6.2%) | 7 |
| W2 | Hypothesis framework (registry, runner, controls, qualification) | 27 | 7,406 | 6 | 31/3,611 (0.9%) | 1 |
| W3 | Measurement-contract trade study (signal, walk, cost, verdict) | 31 | 11,317 | 22 | 150/4,744 (3.2%) | 2 |
| W4 | Production-spine replay / backtest | 68 | 26,846 | 57 | 414/12,468 (3.3%) | 5 |
| W5 | Feature / CRT-state characterization (no outcome) | 55 | 25,675 | 42 | 1,833/10,739 (17.1%) | 16 |
| W6 | Market-process statistics | 15 | 5,755 | 12 | 0/2,763 (0%) | 0 |
| W7 | Data / live ingestion | 5 | 1,329 | 4 | 0/649 (0%) | 0 |
| W8 | Inspection, reporting, one-off helpers | 13 | 2,714 | 13 | 61/1,316 (4.6%) | 1 |
| W9 | Repository static census / lint / code maps | 49 | 18,622 | 45 | 2,950/8,136 (36.3%) | 17 |
| W10 | Run-artifact / log analysis | 48 | 14,443 | 43 | 605/6,833 (8.9%) | 4 |
| | **Total** | **368** | **136,843** | **285** | | **53** |

An **individual flow** is one workflow plus one research family. Its key is the first non-shared `src/research` package, or else the filename stem. There are **285** of them: 145 from research and training, and 140 from analysis.

Where each folder sits:

| Workflow | research | training | analysis |
|---|---|---|---|
| W1 | 38 | 13 | 6 |
| W2 | 27 | | |
| W3 | 25 | | 6 |
| W4 | 31 | | 37 |
| W5 | 23 | | 32 |
| W6 | 8 | | 7 |
| W7 | 5 | | |
| W8 | 3 | | 10 |
| W9 | 11 | | 38 |
| W10 | 24 | | 24 |

What this shows:
- **W2 is already unified.** Its 27 scripts reduce to 6 families, and 20 of them are the `candle_state` qualify drivers running one full chain.
- **W4 (backtest replay) is the largest workflow,** with 68 scripts in 57 families. 37 of those scripts are analysis probes that call `runtime.backtest_v2` directly.
- **W9 is the best covered (36%),** because many of its tools are already exercised by the GREEN_FLOOR (`behavior_census`, `feature_math_lint`, `script_census`, `threshold_catalog`, …). They are the repository's own gates.
- **W6 and W7 have no coverage at all.**

### 3.3 Coverage of the shared code these workflows run through

| Module | Statements | Branches |
|---|---|---|
| `features/feature_pipeline` | 96% | 80% |
| `config_layer/crt_engine_v2` | 86% | 80% |
| `runtime/backtest_v2` | 75% | 65% |
| `features/crt_state_resolver` | 73% | 60% |
| `data_ingestion/corpus_store` | 72% | 49% |
| `research/qualification` | 98% | 95% |
| `research/mc_kit` | 99% | 96% |
| `research/candle_state` | 95% | 84% |
| `research/hypotheses` | 90% | 68% |
| `research/runner` | 79% | 64% |
| `research/oracle` | 73% | 70% |
| `research/costs` | 75% | 59% |
| `research/measurement` (walk authority) | 55% | 45% |
| `semantics/trading/outcome` | 62% | 34% |
| `research/clean_labels` | 56% | 33% |
| `research/bar_pipeline` | 56% | 60% |
| `research/provenance` | 57% | 30% |
| `research/zone_mapping` | 41% | 32% |
| `research/probes` (analysis probe library) | 36% | – |
| `research/adapters` | 26% | 7% |
| `research/strategy_execution` (**the UI research worker**) | **42%** | **32%** |
| `control_plane/research_execution` (**the UI research route**) | **23%** | **9%** |
| `scripts/research` (195 files) | 4% | 3% |
| `scripts/training` (13 files) | 8% | 4% |
| `scripts/analysis` (168 files) | 18% | 20% |

The key gap is the unified research route. On 2026-11-01 you made the dashboard route (`control_plane/research_execution` and `research/strategy_execution`) the single place where research starts. It is the **least-covered** part of the spine. The production core it calls is already 73–96% covered.

## 4. How this fits the earlier unification work

- **Research framework consolidation (2026-09-14, Phases 0–3).**
  - It covered `scripts/analysis` and `scripts/research` together: 317 files and 118k lines at the time.
  - The rule was shim in place and dedup only. Unique logic is never moved, because 314 of 317 scripts are cited by path.
  - Phase 2 hit a measured dedup ceiling: `_print_table` and `_run_family` are unique per driver.
  - Phase 3 added `research/mc_kit` (99% covered) and migrated only what full reads proved identical.
  - The extracted `research/probes` library dates from that work, and is now 36% covered.
  - This plan keeps that rule: no mass moves, and every migration needs byte-identity proof (`ab_run.py`).
- **UI research route (2026-11-01).** It is the intended single front door for new research. Coverage should therefore go first to the route and its worker, not to the 368 legacy entry scripts.
- **Research SSOT framework v0.1.** This is the plan-only intent → DAG → evidence prototype, with 34 tests in `tests/harness/`.
  - It already scans `scripts/analysis`, `scripts/research` and `src/research` for writes, and its manifest node model matches the stage chain above.
  - It stays standalone. This plan proposes using the stage chain as its node vocabulary, not wiring it into runtime.
- **Codex entry → outcome → exit contracts** (`ENTRY-EXIT-COVERAGE.md`, `BOUNDARY-REVIEW.md`). Each workflow below gets explicit success, refusal and failure exits in the same style.

## 5. Design

### 5.1 Principles

1. **Cover shared code, not scripts.** A script is covered when its workflow's golden flow runs through the shared `src/` path it uses. Script-level coverage percentage is not a goal in itself.
2. **Use a declared denominator.**
   - Every script gets one tag in a reviewed inventory: `WRAPPER` (thin CLI over `src`), `UNIQUE` (logic only in the script), `GATE` (a repository check that a floor runs; mostly W9), `ONE_OFF` (finished study, evidence frozen) or `RETIRED`.
   - `ONE_OFF` and `RETIRED` leave the active denominator through the inventory. They are never removed with a broad `omit`, and never deleted. Archiving goes through the archive manifest.
3. **Golden flows on a fixed slice.** Each runtime workflow (W1–W7) gets one end-to-end run on a small clock-reviewed XAUUSD M15 slice in `tmp_path`, with mocked clocks. This follows "no full-corpus runs" and "measure on a subset first".
4. **Golden files for W9 and W10.**
   - **W9 tools:** run them over a small fixture tree (a few `src`/`docs` files) and compare the output to a checked-in expected file.
   - **W10 analysers:** run them over a small fixture run directory (`events.jsonl`, `trades.csv`, manifest).
   - Both kinds are deterministic and fast, and need no corpus.
5. **Assert entry, outcome and exit, not just execution.**
   - Every golden flow asserts its success artifact schema and its determinism (same input → same artifact hash).
   - Each flow also asserts one refusal (a missing or unreviewed input fails closed) and one failure exit (a dependency error is visible, not a silent pass).
6. **No circular oracles.** Walk results are cross-checked against `oracle/reference_walker.py` (a deliberate second implementation), never against the code under test.

### 5.2 Phases

| Phase | Work | Exit |
|---|---|---|
| **P0 Freeze the census** | Promote the three AST tools into one registered script (`scripts/analysis/research_workflow_census.py`, SITS-registered) emitting `workflows.json` for all three folders. A floor test pins workflow counts so a new script cannot appear unclassified. | Census reproducible from the repo; ratchet test green. |
| **P1 Unified research route** | Tests for `control_plane/research_execution` and `research/strategy_execution`: plan build from `hypothesis_research_policy.json`, preflight, exploration run, scanner attribution, history listing, and **holdout refusal without spending a claim** (claims written only under `tmp_path`). | Route ≥ 80% statements / ≥ 70% branches; holdout ledger untouched by tests. |
| **P2 Stage contracts** | Raise the weak shared stages: `measurement` (walk authority, CLAUDE.md §3.5), `semantics/trading/outcome`, `research/probes`, `adapters`, `zone_mapping`, `clean_labels` (clock-join refusal), `bar_pipeline` (HTF projection), `provenance`. | Each ≥ 80% statements, with refusal branches covered. |
| **P3 One golden flow per workflow** | 10 tests (W1–W10). W1–W7 each run a representative `WRAPPER` script through its real `src` path on the fixed slice: W2 one `candle_state` qualify driver, W3 one MC-* trade study, W4 one `backtest_v2` probe, W1 a small offline train/eval, W7 a fetch with mocked transport (no network). W9/W10 use the golden-file fixtures from 5.1. | All 10 green and deterministic; slow ones marked `slow`. |
| **P4 Classify and shrink** | Tag all 368 scripts (P0 inventory). For each `UNIQUE` family worth keeping, extract the logic into `src/research/<family>` behind the existing script path (shim in place), with byte-identity proof via `ab_run.py`. Untangle the 21 script-to-script imports first. The 37 analysis probes that call `backtest_v2` directly are the largest candidate group for one shared probe harness. | Every active script is `WRAPPER`, `GATE`, or `UNIQUE` with a documented reason. |
| **P5 Ratchet** | Per-workflow coverage floors in the existing coverage workflow, raised as each phase lands and never lowered. | Floors enforced in CI. |

### 5.3 Order and cost

- **P1 first.** It is the route you chose, it is the weakest, and it is small (about 960 statements).
- **P2 next.** About 5,300 statements of shared code serve dozens of scripts each.
- **P3** gives each of the 10 workflows a live end-to-end check. W9 and W10 are the cheapest because they need no corpus.
- **P4** is the long tail. Earlier phases showed dedup savings are small, so effort should go only to families still in use.

## 6. Decisions needed from you

1. **Denominator.** May `ONE_OFF` studies (finished, with frozen evidence) leave the active coverage denominator through the reviewed inventory? This needs your answer before any 100% claim.
2. **P1 holdout tests.** These would write claims only to `tmp_path`, and the real `results/research_execution/holdout_claims/` would never be touched. Is that sufficient, or should the route take an injected claims directory?
3. **Script-to-script imports (21).** Extract them into `src/research` (P4), or accept them as-is?
4. **Analysis probe harness.** Should the 37 analysis probes that call `backtest_v2` directly share one probe harness in `src/research/probes` (P4)? Or should they stay as they are and be tagged `ONE_OFF` where finished?

## 7. Caveats

- Coverage numbers come from the 2026-11-18 cumulative union, which is provisional. They exclude `flow_review` and the slow or held-back files, and predate today's fixture repairs.
- Workflow and family boundaries are rule-based (section 2), not a human review. Treat the 285-flow count as a census figure that P0's inventory review will refine.
- "Scripts any test touches" counts scripts with any covered line. It does not mean their behaviour is asserted.

## 8. Study envelope and registry (built 2026-11-19, `CH-study-envelope-20261119`)

User rules, 2026-11-19:
- Tests use synthetic data only.
- Research and analysis runs use at most **3 months** of corpus until the framework is complete.
- Every new test class gets a measured run time, so slow ones can be filtered out.
- Parity is not required for this migration.

| Piece | Where | What it does |
|---|---|---|
| Config | `configs/research/study_envelope.json` | `max_window_months: 3`, output root, synthetic defaults, slow-class threshold (10 s). Strict: a missing key raises. |
| Sources | `src/research/study/sources.py` | `--source corpus:<path>@YYYY-MM-DD..YYYY-MM-DD` (clock-reviewed file only, loaded through `corpus_store.load`, window ≤ 3 months, admitted path and dataset id recorded) or `--source synthetic:seed=<n>,bars=<n>` (deterministic random walk, UTC calendar, marked as no evidence). |
| Envelope | `src/research/study/envelope.py` | `StudySpec` (id, workflow W1–W10, family) + `run_study(spec, body)`. One run folder `results/studies/<study_id>/<run_id>/`. `study_manifest.json` records argv, git commit, ACTIVE_VERSION, config hash, source identity, every artifact's sha256, duration, and status. On failure it records FAILED with the error and re-raises. |
| Registry | `src/research/study/registry.py`, CLI `scripts/analysis/research_workflow_census.py --write / --check`, file `docs/governance/study_registry.json` | All 369 entry scripts. For each: SITS id, workflow, family, stages, data loading, engine, sibling imports, envelope status. Hand fields `status` (ACTIVE / ONE_OFF / RETIRED), `workflow_override` and `notes` survive regeneration. |
| Test timing | `src/research/study/test_timing.py`, CLI `scripts/maintenance/record_test_timings.py`, ledger `docs/reference/test-class-timings.json` | Sums JUnit times per `file::class` and flags classes ≥ 10 s as `slow`. `--list-slow` prints them. |

Migrated onto the envelope:
- `scripts/research/build_zone_census.py`, through a new `map_frame` in `research.zone_mapping.build_corpus_zone_map`. The path-based `map_corpus_frame` is kept.
- `scripts/analysis/set2_consumer_scale_probe.py`. A gate ATR basis that is now refused is reported instead of crashing the probe.

Tests:
- 62 pass: `tests/research/test_study_envelope.py`, `test_test_timing.py`, `test_study_registry.py` and `test_study_migrated_scripts.py`.
- The last file's two classes take 14–15 s each, so they are marked `slow`; all other classes take under 0.3 s.

Registry counts:

| W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| 57 | 27 | 31 | 68 | 55 | 15 | 5 | 13 | 50 | 48 | 369 |

2 of the 369 are on the envelope.

### 8.1 Progress (2026-11-20)

8 of the 369 are on the envelope after commit 5ed88e0f (the six zone-mapping `build_*` scripts).
The remaining 61 W4 scripts have their own plan:
[w4-backtest-envelope-migration-plan-2026-11-20.md](w4-backtest-envelope-migration-plan-2026-11-20.md).

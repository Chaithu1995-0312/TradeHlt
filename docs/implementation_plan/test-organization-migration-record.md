# Test organization — migration record

Plan: [`test-organization-implementation-plan-2026-11-17.md`](test-organization-implementation-plan-2026-11-17.md).
One row per moved module. Old path → new path is one-to-one; file names, test names and
assertions are unchanged.

## Batch status

| Batch | Date | Modules | Destination | Status |
|---|---|---|---|---|
| P1 pilot | 2026-11-17 | 6 | `tests/research/` | DONE — collection and outcomes match baseline |
| P2 domain batches | 2026-11-18 | 232 moved, 324 remain at root | per subsystem | DONE (first pass) — collection identical, no outcome regressions |
| P2 held-back follow-up | 2026-11-18 | 6 moved, 318 remain at root | analysis, config_layer, core, runtime | DONE locally — 36 cases preserved and pass; uncommitted |
| P3 Claude audit families | 2026-11-18 | 4 modules + 1 support module | config_layer, features, engines, integration; helpers | VERIFIED locally — 66 cases and workbook metadata preserved; uncommitted |
| P3 Grok audit families | 2026-11-18 | 9 modules + 1 support module | config_layer, execution, integration, semantics, production_configs, features, data_ingestion; helpers | VERIFIED locally — 140 cases and workbook metadata preserved; uncommitted |
| P3 manual exception | 2026-11-18 | `tests/manual/live_smoke.py` | retained under manual | REVIEWED — mt5_analytics owner, real-terminal opt-in, default pytest collects zero cases |
| P3 active research suites | 2026-11-18 | 4 modules | tests/research | VERIFIED locally — 22 cases pass before/after; assertions preserved; inherited fixture additions reviewed; uncommitted |
| P3 frontend suites | 2026-11-18 | 10 JavaScript files | tests/frontend/crt_dashboard and shared | VERIFIED locally — 11 native Node cases and standalone Playground browser smoke pass before/after; two live-dashboard MCP functions retained opt-in; uncommitted |
| P3 source-embedded BitNet smoke | 2026-11-18 | 1 source module split into 2 test modules | tests/bitnet and tests/manual | VERIFIED locally — original seven cases retained; five passes preserved, one obsolete import repaired, one unavailable training-API check remains failing and opt-in |
| P3 standalone research framework | 2026-11-18 | 1 module, 34 cases | tests/harness | VERIFIED locally — cases/assertions/outcomes preserved; harness floor expands from 57 to 91 passing cases; native unittest and six CLI scenarios pass |

## Standalone research framework (2026-11-18)

The active prototype's
`researcharctitecuredocs/research_ssot_framework_v0.1/research_ssot_framework/tests/test_core.py`
now lives at `tests/harness/test_research_ssot_framework.py`; the empty retired test
package initializer was removed. Source imports and the example-root reference are
the only executable changes to the test module. All 34 cases, assertion ASTs and
per-phase outcomes are preserved, with reviewed shared safety/clock fixture additions.

The existing whole-folder harness CI selection intentionally grows from 57 to 91
cases, preserving all former members with no duplicates. All 91 pass. The centralized
suite also runs with native unittest from the standalone package directory. Package
source, CLI, example manifest and pyproject remain unchanged. Six CLI scenarios cover
the five commands plus invalid-manifest refusal: the example remains blocked and
inventory does not execute inspected fixture code.

Separate prototype coverage measures all three package source modules, including
the checked CLI scenarios: 553/601 statements (92.01%) and 284/330 branches (86.06%),
zero exclusions. This does not alter the configured production coverage scope or
certify all prototype behavior. The pre-hardening archived copy remains historical.

## Source-embedded BitNet smoke (2026-11-18)

`src/bitnet/_smoke_test.py` was test-only code with no runtime caller. Six supported
runtime cases now live in `tests/bitnet/test_smoke.py`. The original
`test_train_pipeline_has_bitnet` is retained in
`tests/manual/bitnet_training_legacy_smoke.py`; it is still an explicitly failing
diagnostic because the old root training file and `run_bitnet_search` API are absent.
It was outside default discovery before and remains opt-in. No skip/xfail or replacement
training-API assertion was introduced.

Baseline: five pass, two fail. After: six supported cases pass and the one legacy
case still fails. The only outcome change is the zone-gate check, whose old
`live_engine` import now names the canonical `engines.live_engine` module. All seven
assertion bodies are otherwise preserved; shared test safety/clock fixture additions
are recorded. The six supported cases intentionally enter default discovery.

The old self-test leaves configured-source coverage inventory. This changes the source
denominator from 1,440 to 1,439 files and must not be presented as a production coverage
gain. Runtime/training implementations and configuration remain unchanged.

## Frontend suites (2026-11-18)

Eight files from `ui_kits/crt_dashboard/tests/` now live in `tests/frontend/crt_dashboard/`;
`ui_kits/shared/appearance.test.cjs` and `appearance.smoke.js` now live in
`tests/frontend/shared/`. File names and assertions are preserved. Only asset-import
and asset-root paths change; real UI implementations and bundles stay unchanged.
Historical build manifests and session records retain their original paths.

The seven offline Node files report eleven cases before/after, with matching identities
and outcomes. The standalone Playground smoke passes before/after using installed
Chromium, its existing API fixtures, and an external screenshot redirect. The two MCP
browser functions retain their original entry points and remain opt-in; dashboard/run
prerequisites were unavailable for their live journeys in this batch. Their preservation
and syntax checks do not count as completed browser journeys.

`node tests/frontend/run.cjs` is the repeatable offline entry point. Native Node coverage
is scoped to the shared appearance module and uses line/branch/function metrics; JSX VM
and browser coverage remain pending. Python coverage and CI selections are unchanged.

## Active research suites (2026-11-18)

| Old path | New path |
|---|---|
| `userinvestigation/btc_crt_range/test_crt_range.py` | `tests/research/test_crt_range.py` |
| `userinvestigation/fm_scan/test_fm_scan.py` | `tests/research/test_fm_scan.py` |
| `userinvestigation/orb/test_orb.py` | `tests/research/test_orb.py` |
| `userinvestigation/trend_follow/test_trend.py` | `tests/research/test_trend.py` |

All 22 synthetic cases pass before and after relocation, with matching case identities,
markers and setup/call/teardown outcomes. Only study import paths and two command docstrings
change. Study implementations, assertions and economic assumptions stay unchanged.
The suites intentionally enter default discovery and inherit `tests/conftest.py`'s safety-state
isolation and test clock declarations; the exact fixture additions are recorded in the external
validation evidence. Existing curated CI file selections stay unchanged. Archived verification
payloads, embedded framework copies, BitNet smoke and frontend suites still require dispositions.

## P3 Grok audit families and manual disposition (2026-11-18)

| Old path | New path | Owning behavior |
|---|---|---|
| `tests/Grok/test_A_crt_journeys.py` | `tests/config_layer/test_A_crt_journeys.py` | CRT state-machine journeys |
| `tests/Grok/test_B_provenance.py` | `tests/execution/test_B_provenance.py` | Execution geometry and provenance |
| `tests/Grok/test_C_parity.py` | `tests/integration/test_C_parity.py` | Cross-implementation session/scale parity |
| `tests/Grok/test_D_semantic_os.py` | `tests/semantics/test_D_semantic_os.py` | Semantic grounding and fail-closed identity |
| `tests/Grok/test_E_config_split_brain.py` | `tests/production_configs/test_E_config_split_brain.py` | Production-config authority and consumption |
| `tests/Grok/test_F_unit_scale.py` | `tests/config_layer/test_F_unit_scale.py` | CRT price/ATR/range unit contracts |
| `tests/Grok/test_G_time_semantics.py` | `tests/features/test_G_time_semantics.py` | Feature clocks, sessions and DST |
| `tests/Grok/test_H_ingestion.py` | `tests/data_ingestion/test_H_ingestion.py` | Candle input/sequence validity |
| `tests/Grok/test_I_parent_htf_journeys.py` | `tests/config_layer/test_I_parent_htf_journeys.py` | Parent/M15 state-graph separation |
| `tests/Grok/_fixtures.py` | `tests/helpers/grok_auditor.py` | Synthetic builders and independent comparison helper |

All 140 Grok cases pass before and after. ASTs match except the helper import relocation,
including the earlier A/B risk-policy repairs. Exact node-ID multisets, fixture definitions,
marker names and per-case setup/call/teardown outcomes match. Pytest reordered fixture
groups after package removal; execution order is not claimed identical. All 140 workbook
rows match by node ID after path normalization and sorting the referred-file lists; no
intent, case, attribution or parametrization fields were lost. Both audit workbooks and
selector checks pass (24 cases). Both authors now use exact file membership in SCR-359.

Family D intentionally joins the existing whole-folder semantics gate: collection grows
from 199 to 210 cases, preserving every original member and adding exactly its 11 cases.
The other eight moves introduce no new whole-folder gate membership. No gate selector,
conftest, assertion, production calculation or execution restriction was changed.

The retired Grok package initializer was removed. Its synthetic fixtures remain test
support; the mirrored session lookup is retained as an independent comparison helper,
not promoted into production during a relocation. Historical generated workbooks and
dated snapshots retain provenance; temporary workbook generation verifies current paths.

`tests/manual/live_smoke.py` is retained in its existing home. Owner: `mt5_analytics`.
Reason: real-terminal availability, deal/candle reads and structural execution-boundary
checks are a manual release probe. Default collection produces zero cases (pytest exit 5,
the expected no-tests status). It was not executed against MT5 again in this batch; prior
live results remain historical and do not establish nonempty real-trade reconstruction.

Evidence: `C:/Users/Hi/Documents/Codex/2026-11-18/chec/outputs/test-validation-plan/grok-migration/`.
Change record: `CH-p3-grok-domain-migration-20261118`. Original P3 author/manual disposition
is complete locally; the user's external/frontend extension and global integration remain
pending. Root count remains 318; no shared-index staging or commit.

## P3 Claude audit-family relocation (2026-11-18)

| Old path | New path | Owning behavior |
|---|---|---|
| `tests/Claude/test_J_directional_displacement.py` | `tests/config_layer/test_J_directional_displacement.py` | Directional displacement state-machine guards |
| `tests/Claude/test_K_smc_identity.py` | `tests/features/test_K_smc_identity.py` | Feature/schema identity and SMC meaning |
| `tests/Claude/test_L_schema_artifact_staleness.py` | `tests/engines/test_L_schema_artifact_staleness.py` | Model-scoring schema fail-open/fail-closed contracts |
| `tests/Claude/test_M_reachability_vs_certification.py` | `tests/integration/test_M_reachability_vs_certification.py` | Cross-layer runtime reachability and certification boundaries |
| `tests/Claude/_fixtures.py` | `tests/helpers/claude_auditor.py` | Synthetic test builders; no production formula ownership |

The retired Claude package initializer was removed. The only test-code change is J's helper
import. All four test ASTs and the helper AST otherwise match the pre-move working copies,
including the earlier K schema and M citation repairs. No new conftest or default execution
restriction was introduced. `tests/integration/` was created for its first cross-layer suite;
no existing whole-folder governance selector was broadened.

Before/after: 66 cases pass, with identical parametrized node-ID multisets, fixture definitions,
marker names and setup/call/teardown outcomes after exact path normalization. All 66 successful
workbook rows also match after normalizing test/helper paths: family letters J–M, method/case
identity, intent/source/failure descriptions, author attribution and parametrization remain.

The existing SCR-359 workbook generator now supports exact file membership independently of
its legacy directory discovery. Empty/missing/duplicate selections fail before starting pytest;
collection keeps only selected file identities. Grok retains directory discovery. No parallel
test registry, wrapper test copies, production math or new script identity was introduced.
Historical workbooks and dated manifests retain their original provenance. Current workbooks
are validated through temporary generation in the workbook floors.

Evidence: `C:/Users/Hi/Documents/Codex/2026-11-18/chec/outputs/test-validation-plan/claude-migration/`.
Change record: `CH-p3-claude-domain-migration-20261118`. Root count remains 318. Grok families
A–I, the opt-in manual script, external/frontend classification and global integration remain
separate pending work; this batch does not establish full P3/P5 closure.

## P2 held-back follow-up (2026-11-18)

The six root modules previously restored during the shared-index commit collision were clean
before this batch. They are now relocated as follows; filenames, test names, assertions and
parametrization are unchanged. Three repository-root expressions changed from `parents[1]`
to `parents[2]` to preserve the same resolved paths. Complete ASTs match after reversing only
that location adjustment. The canonical EMA test retains `atr_relative` and `UTC_CALENDAR`.

| Old path | New path | Owning behavior |
|---|---|---|
| `tests/test_gen_call_flows.py` | `tests/analysis/test_gen_call_flows.py` | Static call-flow analysis and review packets |
| `tests/test_crt_canonical_ema.py` | `tests/config_layer/test_crt_canonical_ema.py` | CRT consumption of canonical EMA measurements |
| `tests/test_crt_transition_timing.py` | `tests/config_layer/test_crt_transition_timing.py` | CRT transition timing configuration contract |
| `tests/test_firm_rules_reward_share.py` | `tests/core/test_firm_rules_reward_share.py` | Declared firm payout rules |
| `tests/test_gross_r_equation.py` | `tests/runtime/test_gross_r_equation.py` | Backtest journal and gross-R reporting |
| `tests/test_ledger_reward_split.py` | `tests/core/test_ledger_reward_split.py` | Ledger payout split and phase checks |

Measured against dirty HEAD `d0d3d602c0280e48b221b88d88cd092028602b22`, using
`D:\Tradelatest\venv\Scripts\python.exe`. Before: 36 passed; after: 36 passed, no skips or
failures. Node-ID multisets, fixture names/definition origins/scopes, marker names and all
setup/call/teardown outcomes match after exact file-path normalization. No duplicate test
basenames exist in the current `tests/` tree. Monitored source/config inputs and HEAD stayed
unchanged during comparison. Destination folders introduce no additional conftest.

Active path searches found one living design-document example, updated in this batch.
`docs/current-findings.md` already names the new canonical EMA path. Historical manifests,
archives and generated snapshot inventories retain the paths of their original evidence.
No runtime code, CI selector, pytest configuration or global fixture changed. This batch is
not committed and does not establish P2/P3/P5 completion.

Machine-readable collection, fixture and outcome evidence:
`C:/Users/Hi/Documents/Codex/2026-11-18/chec/outputs/test-validation-plan/heldback-migration/`.
Change record: `CH-test-heldback-migration-20261118`.

Integration checks: the four destination folders collect 1,890 cases without collection
errors. Required documentation/construction checks yield 32 passes and two failures in the
shared unstaged tree: the moved EMA evidence path is not yet tracked in Git's index, and
`docs/architecture/entry-exit-map.md` has an unrelated stale citation to the modified
`src/core/engine_runner.py`. With only the six renames staged in an external temporary index,
the same checks yield 33 passes and only that citation failure. The real Git index checksum
is unchanged. This is integration-preview evidence, not a shared-tree green-floor claim.

## P0 baseline (2026-11-17)

- Branch `semanticos_impl`, HEAD `903b16c4`, working tree **dirty** (247 paths from other work,
  including 50 modified root test modules). Measured on that working tree, not on a clean HEAD.
- Interpreter `D:\Tradelatest\venv` (Python 3.12). Command:
  `venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider -rA <paths>`.
- Root test modules before the pilot: 562 (static listing). Static scan of each module recorded:
  uncommitted changes, `parents[` / `__file__` / `sys.path` use, imports from `tests` or sibling
  test modules, duplicate file names, and literal-path consumers outside historical records.
  Result: every root module has some literal-path reference, mostly historical (build manifests,
  session logs, provenance ledgers, `multi_llm/build_queue.jsonl`, `.grok/` inventories). Active
  consumers that a move must update include `scripts/maintenance/check_governance_invariants.py`
  (GREEN_FLOOR), `scripts/governance/construction_protocol.py`,
  `scripts/governance/build_fm_ownership_matrix.py`,
  `scripts/governance/build_g001_consumer_attribution.py`,
  `scripts/research/feature_formula_coverage_report.py`, the geometry census / adjudication files
  under `docs/governance/`, `docs/CODEBASE_SEMANTIC_NAMES.md` and `CLAUDE.md`.
- Exhaustive per-module ownership, the full collected-node baseline and current failure counts
  are **not** recorded yet. They are prerequisites for each P2 batch.

## Selection rule for the pilot

Modules were eligible only if: no uncommitted changes; no `parents[` / `__file__` / `sys.path`;
no imports from other test modules; no active path consumer other than the navigation catalog;
destination has no conftest change and no same-named file; destination is not a directory-level
CI selector (`tests/governance/` and `tests/semantics/` are part of GREEN_FLOOR, so a move there
would change gate membership).

## P1 pilot — moved modules

Owner for all six: `src/research/zone_mapping/` (each module imports only
`research.zone_mapping.*`). Markers: none. Fixtures: root conftest only (unchanged ancestry —
`tests/research/` has no conftest). CI / floor membership: none before or after.

| Old path | New path | Collected node IDs |
|---|---|---|
| `tests/test_rare_zone_context_filter_eval.py` | `tests/research/test_rare_zone_context_filter_eval.py` | `test_context_precision_sweep_beats_range` |
| `tests/test_rare_zone_detection_eval.py` | `tests/research/test_rare_zone_detection_eval.py` | `test_precision_recall_synthetic`, `test_evaluate_all_includes_baselines` |
| `tests/test_rare_zone_fa_characterization.py` | `tests/research/test_rare_zone_fa_characterization.py` | `test_classify_range_to_sweep_and_tp_disp`, `test_characterize_partitions_fa_by_zone` |
| `tests/test_boundary_hypothesis_eval.py` | `tests/research/test_boundary_hypothesis_eval.py` | `test_boundary_enrichment_when_disp_has_low_margin` |
| `tests/test_displacement_zone_event_study.py` | `tests/research/test_displacement_zone_event_study.py` | `test_find_displacement_starts_and_rare_entry_before` |
| `tests/test_crt_zone_crosstab.py` | `tests/research/test_crt_zone_crosstab.py` | `test_crosstab_counts_lift_and_entries` |

Validation (same interpreter and options before and after):

- Collection: 8 node IDs before, 8 after; identical after replacing the `tests/` prefix with
  `tests/research/`. No collection errors, no collection-time skips.
- Outcomes: 8 passed before, 8 passed after (same node IDs).
- `tests/research/` as a whole collects 1,822 tests with no errors after the move.

Consumers updated: `docs/CODEBASE_SEMANTIC_NAMES.md` (6 rows). Left as historical records, not
rewritten: `multi_llm/build_queue.jsonl`, `.grok/excel_file_list.json`,
`.grok/infra_file_citations.md`, `docs/research/fm_equation_reuse_strategy_model_20261103/*_manifest.json`,
`scripts/evaluation/measure_file_route_report.json` (generated report), and
`src/tradelatest.egg-info/SOURCES.txt` (generated by pip).

Rollback: `git mv` each new path back to its old path and revert the 6 catalog rows.

## P2 domain batch (2026-11-18)

- Moved **232** root modules into subsystem folders (renames only; file names, test names and assertions unchanged). Root modules left: 324.
- Per module, in the moved file only: each `__file__`-anchored path gained one level (`parents[N]` → `N+1`, one more `.parent`, one more `os.path.dirname`). Imports of moved modules were rewritten to `tests.<folder>.<module>`; `tests/<file>.py` path strings were rewritten in tests and in the living docs that cite them.
- History was not rewritten: `assistant_project.md`, `docs/analysis/`, `archive/`, build manifests, `multi_llm/`, egg-info, dated governance snapshots, generated evaluation reports.
- Held back because another session had uncommitted edits in them (or in a file that names them): `test_crt_constructor`, `test_crt_replay_admission`, `test_crt_shared_resolver`, `test_crt_shared_trace`, `test_crt_strict_founding`, `test_entry_chain`, `test_tp1_partial_ledger`. Move them once that work is committed. Six more (`test_gen_call_flows`, `test_crt_canonical_ema`, `test_crt_transition_timing`, `test_firm_rules_reward_share`, `test_gross_r_equation`, `test_ledger_reward_split`) were moved and then put back, because another session was committing them at their root paths while this batch was being committed.

Modules moved per folder: `config_layer/` 35, `research/` 31, `runtime/` 25, `features/` 20, `control_plane/` 15, `engines/` 13, `core/` 11, `strategies/` 13, `analysis/` 7, `training/` 7, `charts/` 7, `agent/` 5, `utils/` 5, `retrieval/` 5, `multi_llm/` 4, `data_ingestion/` 4, `inout/` 3, `bitnet/` 3, `maintenance/` 2, `portfolio/` 2, `live/` 2, `execution/` 2, `expansion/` 2, `msip/` 2, `analytics/` 1, `identity/` 1, `metrics/` 1, `regime/` 1, `interpreters/` 1, `scanner/` 1, `journal/` 1.

Retained at the root (reason, count):

- path cited by machine-read/governed file: 221
- dest governance/ is whole-folder in GREEN_FLOOR (would add to floor): 38
- repo-wide test (inventory: ROOT): 30
- exact path in GREEN_FLOOR/GOVERNED_FILES or its pins: 22

The 38 modules whose owner folder is `tests/governance/` stay at the root until the owner decides whether they should join the GREEN_FLOOR (that folder is a whole-folder gate).

Validation (same interpreter and options before and after, on the dirty working tree):

- Collection, whole suite: 12,935 node IDs before, 12,935 after; 0 differences once each node ID is keyed by file name.
- Outcomes, the 262 modules the move touched (4,453 tests): no test that passed before fails after. 82 changed outcome, all failed → passed, all in CRT replay / entry-chain / fusion-veto / journal / TP1-ledger modules whose source another session edited between the two runs (5 of the 11 modules are on the held list). Before: 4,016 passed / 384 failed / 29 errors; after: 4,098 / 302 / 29.
- `test_context_compiler`, `test_topic_docs`, `test_doc_citations`, `test_current_findings`, `test_governance_invariant_check`: 30 of 30 pass.

Rollback: `git mv` each new path back (table below), and revert the same commit's content edits (path anchors, imports, path strings).

| Old path | New path |
|---|---|
| `tests/test_acceptance_controller.py` | `tests/runtime/test_acceptance_controller.py` |
| `tests/test_account_overrides.py` | `tests/config_layer/test_account_overrides.py` |
| `tests/test_agent_executor_confirm.py` | `tests/agent/test_agent_executor_confirm.py` |
| `tests/test_agent_intent_router.py` | `tests/agent/test_agent_intent_router.py` |
| `tests/test_agent_plan_compiler.py` | `tests/agent/test_agent_plan_compiler.py` |
| `tests/test_agent_tool_registry.py` | `tests/agent/test_agent_tool_registry.py` |
| `tests/test_alphavantage_candle_fetcher.py` | `tests/inout/test_alphavantage_candle_fetcher.py` |
| `tests/test_analytics.py` | `tests/analytics/test_analytics.py` |
| `tests/test_analytics_evidence_class_census.py` | `tests/analysis/test_analytics_evidence_class_census.py` |
| `tests/test_analyze_fusion_shadow.py` | `tests/runtime/test_analyze_fusion_shadow.py` |
| `tests/test_auto_tuner_multi.py` | `tests/training/test_auto_tuner_multi.py` |
| `tests/test_backtest_admission_trace.py` | `tests/runtime/test_backtest_admission_trace.py` |
| `tests/test_backtest_bitnet_console_encoding.py` | `tests/runtime/test_backtest_bitnet_console_encoding.py` |
| `tests/test_backtest_lab_api.py` | `tests/control_plane/test_backtest_lab_api.py` |
| `tests/test_backtest_payload_integrity.py` | `tests/runtime/test_backtest_payload_integrity.py` |
| `tests/test_backtest_transition_path_window.py` | `tests/runtime/test_backtest_transition_path_window.py` |
| `tests/test_backtest_v2_direction_mapping.py` | `tests/runtime/test_backtest_v2_direction_mapping.py` |
| `tests/test_band_tables.py` | `tests/research/test_band_tables.py` |
| `tests/test_bar_clock_bridge.py` | `tests/runtime/test_bar_clock_bridge.py` |
| `tests/test_bar_time_record.py` | `tests/research/test_bar_time_record.py` |
| `tests/test_bitnet_contract_c_trainer.py` | `tests/bitnet/test_bitnet_contract_c_trainer.py` |
| `tests/test_bitnet_population_label_audit.py` | `tests/bitnet/test_bitnet_population_label_audit.py` |
| `tests/test_bitnet_r25_kill_test.py` | `tests/bitnet/test_bitnet_r25_kill_test.py` |
| `tests/test_breakout_override_mandatory.py` | `tests/config_layer/test_breakout_override_mandatory.py` |
| `tests/test_capital_curve_sizing_bridge.py` | `tests/runtime/test_capital_curve_sizing_bridge.py` |
| `tests/test_chart_api.py` | `tests/charts/test_chart_api.py` |
| `tests/test_cli_matrix_sync.py` | `tests/control_plane/test_cli_matrix_sync.py` |
| `tests/test_config_builder_no_defaults.py` | `tests/config_layer/test_config_builder_no_defaults.py` |
| `tests/test_config_consumer_graph.py` | `tests/analysis/test_config_consumer_graph.py` |
| `tests/test_config_layer_missing_keys.py` | `tests/config_layer/test_config_layer_missing_keys.py` |
| `tests/test_console_safe.py` | `tests/utils/test_console_safe.py` |
| `tests/test_consolidation_due.py` | `tests/maintenance/test_consolidation_due.py` |
| `tests/test_context_compiler.py` | `tests/multi_llm/test_context_compiler.py` |
| `tests/test_context_pack.py` | `tests/multi_llm/test_context_pack.py` |
| `tests/test_context_report_providers.py` | `tests/control_plane/test_context_report_providers.py` |
| `tests/test_control_plane_doc_alignment.py` | `tests/control_plane/test_control_plane_doc_alignment.py` |
| `tests/test_control_plane_registry.py` | `tests/control_plane/test_control_plane_registry.py` |
| `tests/test_control_plane_tutorial.py` | `tests/control_plane/test_control_plane_tutorial.py` |
| `tests/test_convergence_controller.py` | `tests/runtime/test_convergence_controller.py` |
| `tests/test_corpus_gate.py` | `tests/data_ingestion/test_corpus_gate.py` |
| `tests/test_corpus_join.py` | `tests/data_ingestion/test_corpus_join.py` |
| `tests/test_corpus_window.py` | `tests/data_ingestion/test_corpus_window.py` |
| `tests/test_correlation_engine_rolling.py` | `tests/portfolio/test_correlation_engine_rolling.py` |
| `tests/test_cost_model_ids_l5_rem_cost_04.py` | `tests/identity/test_cost_model_ids_l5_rem_cost_04.py` |
| `tests/test_cross_family_run_join.py` | `tests/research/test_cross_family_run_join.py` |
| `tests/test_crt_artifact_binding.py` | `tests/charts/test_crt_artifact_binding.py` |
| `tests/test_crt_atr_provenance.py` | `tests/config_layer/test_crt_atr_provenance.py` |
| `tests/test_crt_config_completeness.py` | `tests/config_layer/test_crt_config_completeness.py` |
| `tests/test_crt_config_completeness_census.py` | `tests/analysis/test_crt_config_completeness_census.py` |
| `tests/test_crt_confirmation_preflight.py` | `tests/config_layer/test_crt_confirmation_preflight.py` |
| `tests/test_crt_construction_inputs.py` | `tests/config_layer/test_crt_construction_inputs.py` |
| `tests/test_crt_construction_policy.py` | `tests/config_layer/test_crt_construction_policy.py` |
| `tests/test_crt_engine_no_defaults.py` | `tests/config_layer/test_crt_engine_no_defaults.py` |
| `tests/test_crt_fail_reason_counters.py` | `tests/runtime/test_crt_fail_reason_counters.py` |
| `tests/test_crt_one_position.py` | `tests/config_layer/test_crt_one_position.py` |
| `tests/test_crt_parity_classifier.py` | `tests/research/test_crt_parity_classifier.py` |
| `tests/test_crt_recorded_foundings.py` | `tests/charts/test_crt_recorded_foundings.py` |
| `tests/test_crt_replay_source.py` | `tests/runtime/test_crt_replay_source.py` |
| `tests/test_crt_route_constraint.py` | `tests/config_layer/test_crt_route_constraint.py` |
| `tests/test_crt_shared_chart.py` | `tests/charts/test_crt_shared_chart.py` |
| `tests/test_crt_threshold_authority_census.py` | `tests/analysis/test_crt_threshold_authority_census.py` |
| `tests/test_crt_threshold_refs.py` | `tests/features/test_crt_threshold_refs.py` |
| `tests/test_crt_transition_ops.py` | `tests/config_layer/test_crt_transition_ops.py` |
| `tests/test_dashboard_operations.py` | `tests/control_plane/test_dashboard_operations.py` |
| `tests/test_dashboard_run_scope.py` | `tests/control_plane/test_dashboard_run_scope.py` |
| `tests/test_dataset_integrity.py` | `tests/data_ingestion/test_dataset_integrity.py` |
| `tests/test_dataset_validator_strict_config.py` | `tests/features/test_dataset_validator_strict_config.py` |
| `tests/test_decision_chain_registry.py` | `tests/features/test_decision_chain_registry.py` |
| `tests/test_discover_zones_subset.py` | `tests/research/test_discover_zones_subset.py` |
| `tests/test_discussion.py` | `tests/multi_llm/test_discussion.py` |
| `tests/test_dot_graph_context.py` | `tests/control_plane/test_dot_graph_context.py` |
| `tests/test_duckdb_query.py` | `tests/utils/test_duckdb_query.py` |
| `tests/test_ema_momentum_kernel_slot.py` | `tests/engines/test_ema_momentum_kernel_slot.py` |
| `tests/test_epic84_lb_strict_core.py` | `tests/core/test_epic84_lb_strict_core.py` |
| `tests/test_epic84_lc_live_strict_config.py` | `tests/live/test_epic84_lc_live_strict_config.py` |
| `tests/test_epic84_lf_strict.py` | `tests/config_layer/test_epic84_lf_strict.py` |
| `tests/test_evaluator.py` | `tests/training/test_evaluator.py` |
| `tests/test_exchange_session_windows.py` | `tests/config_layer/test_exchange_session_windows.py` |
| `tests/test_execution_loop.py` | `tests/execution/test_execution_loop.py` |
| `tests/test_execution_planner_replay.py` | `tests/research/test_execution_planner_replay.py` |
| `tests/test_expansion_engine.py` | `tests/expansion/test_expansion_engine.py` |
| `tests/test_expansion_geometry.py` | `tests/config_layer/test_expansion_geometry.py` |
| `tests/test_expansion_governance_bridge.py` | `tests/expansion/test_expansion_governance_bridge.py` |
| `tests/test_experiment_spec.py` | `tests/research/test_experiment_spec.py` |
| `tests/test_extract_metrics.py` | `tests/metrics/test_extract_metrics.py` |
| `tests/test_f057_f058_config_authority.py` | `tests/config_layer/test_f057_f058_config_authority.py` |
| `tests/test_feature_contract_v1.py` | `tests/features/test_feature_contract_v1.py` |
| `tests/test_feature_semantic_fixes_v7.py` | `tests/features/test_feature_semantic_fixes_v7.py` |
| `tests/test_finalize_survivorship.py` | `tests/features/test_finalize_survivorship.py` |
| `tests/test_firm_rules.py` | `tests/core/test_firm_rules.py` |
| `tests/test_flow_explorer.py` | `tests/control_plane/test_flow_explorer.py` |
| `tests/test_flow_manifests.py` | `tests/analysis/test_flow_manifests.py` |
| `tests/test_fm021_retest_depth_certification.py` | `tests/features/test_fm021_retest_depth_certification.py` |
| `tests/test_fm058_boundary_is_not_sp001.py` | `tests/features/test_fm058_boundary_is_not_sp001.py` |
| `tests/test_fm_rereview_fixes.py` | `tests/features/test_fm_rereview_fixes.py` |
| `tests/test_fusion_and_validator_regression.py` | `tests/core/test_fusion_and_validator_regression.py` |
| `tests/test_fusion_veto_lifecycle.py` | `tests/core/test_fusion_veto_lifecycle.py` |
| `tests/test_gate2b_generator.py` | `tests/analysis/test_gate2b_generator.py` |
| `tests/test_gate_sync.py` | `tests/config_layer/test_gate_sync.py` |
| `tests/test_gaussian_registry_retry_cache.py` | `tests/engines/test_gaussian_registry_retry_cache.py` |
| `tests/test_gaussian_update_pipeline.py` | `tests/training/test_gaussian_update_pipeline.py` |
| `tests/test_goal_alignment.py` | `tests/research/test_goal_alignment.py` |
| `tests/test_goal_metrics.py` | `tests/runtime/test_goal_metrics.py` |
| `tests/test_goal_schema.py` | `tests/config_layer/test_goal_schema.py` |
| `tests/test_goal_validator.py` | `tests/config_layer/test_goal_validator.py` |
| `tests/test_grok_agentic_ai.py` | `tests/agent/test_grok_agentic_ai.py` |
| `tests/test_hand_execution.py` | `tests/research/test_hand_execution.py` |
| `tests/test_historical_zone_mapper.py` | `tests/research/test_historical_zone_mapper.py` |
| `tests/test_historical_zone_mapper_corpus_parity.py` | `tests/research/test_historical_zone_mapper_corpus_parity.py` |
| `tests/test_htf_reset_displacement_exempt.py` | `tests/config_layer/test_htf_reset_displacement_exempt.py` |
| `tests/test_htf_reset_sweep_exempt.py` | `tests/config_layer/test_htf_reset_sweep_exempt.py` |
| `tests/test_hummingbot_candle_fetcher.py` | `tests/inout/test_hummingbot_candle_fetcher.py` |
| `tests/test_journal_refusal_lifecycle.py` | `tests/runtime/test_journal_refusal_lifecycle.py` |
| `tests/test_jsonl_to_parquet_family.py` | `tests/maintenance/test_jsonl_to_parquet_family.py` |
| `tests/test_jsonl_writer.py` | `tests/utils/test_jsonl_writer.py` |
| `tests/test_layer_trace_trade_id.py` | `tests/runtime/test_layer_trace_trade_id.py` |
| `tests/test_ledger_tax_basis.py` | `tests/runtime/test_ledger_tax_basis.py` |
| `tests/test_live_engine_strict_config.py` | `tests/engines/test_live_engine_strict_config.py` |
| `tests/test_live_integration.py` | `tests/live/test_live_integration.py` |
| `tests/test_live_sl_anchor.py` | `tests/runtime/test_live_sl_anchor.py` |
| `tests/test_market_calendar_closures.py` | `tests/features/test_market_calendar_closures.py` |
| `tests/test_market_reality_contract.py` | `tests/features/test_market_reality_contract.py` |
| `tests/test_market_shape.py` | `tests/features/test_market_shape.py` |
| `tests/test_mode_c_resolver_founding.py` | `tests/features/test_mode_c_resolver_founding.py` |
| `tests/test_model_registry.py` | `tests/core/test_model_registry.py` |
| `tests/test_model_resolver_enumeration.py` | `tests/config_layer/test_model_resolver_enumeration.py` |
| `tests/test_model_runners_adapters.py` | `tests/research/test_model_runners_adapters.py` |
| `tests/test_model_runners_execution_plan.py` | `tests/research/test_model_runners_execution_plan.py` |
| `tests/test_model_shadow_protocol.py` | `tests/research/test_model_shadow_protocol.py` |
| `tests/test_msip_shadow_integration_pipeline.py` | `tests/msip/test_msip_shadow_integration_pipeline.py` |
| `tests/test_msip_shadow_isolation_imports.py` | `tests/msip/test_msip_shadow_isolation_imports.py` |
| `tests/test_mt5_demo.py` | `tests/research/test_mt5_demo.py` |
| `tests/test_net_target_rule.py` | `tests/core/test_net_target_rule.py` |
| `tests/test_ohlcv_open_close_label.py` | `tests/research/test_ohlcv_open_close_label.py` |
| `tests/test_ohlcv_tick_attribution.py` | `tests/research/test_ohlcv_tick_attribution.py` |
| `tests/test_ohlcv_volume_semantics.py` | `tests/research/test_ohlcv_volume_semantics.py` |
| `tests/test_ontology_config_parity.py` | `tests/features/test_ontology_config_parity.py` |
| `tests/test_opportunity_bands.py` | `tests/research/test_opportunity_bands.py` |
| `tests/test_overnight_swap.py` | `tests/research/test_overnight_swap.py` |
| `tests/test_paper_happy_flow.py` | `tests/runtime/test_paper_happy_flow.py` |
| `tests/test_parent_crt_chart.py` | `tests/charts/test_parent_crt_chart.py` |
| `tests/test_parquet_store.py` | `tests/utils/test_parquet_store.py` |
| `tests/test_perp_funding_fetcher.py` | `tests/inout/test_perp_funding_fetcher.py` |
| `tests/test_phase5_calibration.py` | `tests/training/test_phase5_calibration.py` |
| `tests/test_portfolio_allocator.py` | `tests/portfolio/test_portfolio_allocator.py` |
| `tests/test_position_sizing.py` | `tests/core/test_position_sizing.py` |
| `tests/test_prod_config_missing_key.py` | `tests/config_layer/test_prod_config_missing_key.py` |
| `tests/test_production_bundle.py` | `tests/config_layer/test_production_bundle.py` |
| `tests/test_query_trace.py` | `tests/analysis/test_query_trace.py` |
| `tests/test_recorded_setup_chart_alignment.py` | `tests/charts/test_recorded_setup_chart_alignment.py` |
| `tests/test_regime_classifier.py` | `tests/regime/test_regime_classifier.py` |
| `tests/test_regime_observer.py` | `tests/interpreters/test_regime_observer.py` |
| `tests/test_resample_completeness.py` | `tests/research/test_resample_completeness.py` |
| `tests/test_research_capabilities.py` | `tests/control_plane/test_research_capabilities.py` |
| `tests/test_research_readiness.py` | `tests/control_plane/test_research_readiness.py` |
| `tests/test_reset_geometry.py` | `tests/config_layer/test_reset_geometry.py` |
| `tests/test_resolver_supply.py` | `tests/features/test_resolver_supply.py` |
| `tests/test_retest_reference.py` | `tests/config_layer/test_retest_reference.py` |
| `tests/test_retrieval_lexical_parquet.py` | `tests/retrieval/test_retrieval_lexical_parquet.py` |
| `tests/test_retrieval_no_derived_sources.py` | `tests/retrieval/test_retrieval_no_derived_sources.py` |
| `tests/test_retrieval_provenance.py` | `tests/retrieval/test_retrieval_provenance.py` |
| `tests/test_retrieval_supersession.py` | `tests/retrieval/test_retrieval_supersession.py` |
| `tests/test_retrieval_truth_tiers.py` | `tests/retrieval/test_retrieval_truth_tiers.py` |
| `tests/test_reviewed_lifecycle.py` | `tests/config_layer/test_reviewed_lifecycle.py` |
| `tests/test_roi_gaps.py` | `tests/runtime/test_roi_gaps.py` |
| `tests/test_roi_metrics.py` | `tests/runtime/test_roi_metrics.py` |
| `tests/test_route_controls.py` | `tests/research/test_route_controls.py` |
| `tests/test_route_evidence.py` | `tests/research/test_route_evidence.py` |
| `tests/test_route_projection.py` | `tests/research/test_route_projection.py` |
| `tests/test_rr_confidence_gate.py` | `tests/config_layer/test_rr_confidence_gate.py` |
| `tests/test_run_id_last_ran.py` | `tests/utils/test_run_id_last_ran.py` |
| `tests/test_run_linkage.py` | `tests/control_plane/test_run_linkage.py` |
| `tests/test_run_trace.py` | `tests/runtime/test_run_trace.py` |
| `tests/test_runtime_missing_keys.py` | `tests/runtime/test_runtime_missing_keys.py` |
| `tests/test_s16_exact_target_context.py` | `tests/strategies/test_s16_exact_target_context.py` |
| `tests/test_s1_observation_evidence.py` | `tests/strategies/test_s1_observation_evidence.py` |
| `tests/test_s2_observation_evidence.py` | `tests/strategies/test_s2_observation_evidence.py` |
| `tests/test_s3_observation_evidence.py` | `tests/strategies/test_s3_observation_evidence.py` |
| `tests/test_s4_canonical_observation.py` | `tests/strategies/test_s4_canonical_observation.py` |
| `tests/test_s5_observation_evidence.py` | `tests/strategies/test_s5_observation_evidence.py` |
| `tests/test_s6_observation_evidence.py` | `tests/strategies/test_s6_observation_evidence.py` |
| `tests/test_s7_observation_evidence.py` | `tests/strategies/test_s7_observation_evidence.py` |
| `tests/test_s9_observation_evidence.py` | `tests/strategies/test_s9_observation_evidence.py` |
| `tests/test_scanner_ranker.py` | `tests/scanner/test_scanner_ranker.py` |
| `tests/test_session_hour_aliases.py` | `tests/features/test_session_hour_aliases.py` |
| `tests/test_session_override.py` | `tests/config_layer/test_session_override.py` |
| `tests/test_set2_consumer_scale.py` | `tests/core/test_set2_consumer_scale.py` |
| `tests/test_shape_statistics.py` | `tests/research/test_shape_statistics.py` |
| `tests/test_signal_audit.py` | `tests/core/test_signal_audit.py` |
| `tests/test_signal_belief_tracker.py` | `tests/core/test_signal_belief_tracker.py` |
| `tests/test_sl_anchor_sweep_extreme.py` | `tests/config_layer/test_sl_anchor_sweep_extreme.py` |
| `tests/test_stack_version.py` | `tests/config_layer/test_stack_version.py` |
| `tests/test_stage1_dataset_builder.py` | `tests/training/test_stage1_dataset_builder.py` |
| `tests/test_strategy_bar_observer.py` | `tests/strategies/test_strategy_bar_observer.py` |
| `tests/test_strategy_consensus_runtime.py` | `tests/strategies/test_strategy_consensus_runtime.py` |
| `tests/test_strategy_live_context_boundary.py` | `tests/runtime/test_strategy_live_context_boundary.py` |
| `tests/test_strategy_order_boundary.py` | `tests/runtime/test_strategy_order_boundary.py` |
| `tests/test_strategy_playground.py` | `tests/control_plane/test_strategy_playground.py` |
| `tests/test_strategy_price_fm_registration.py` | `tests/features/test_strategy_price_fm_registration.py` |
| `tests/test_strategy_registry.py` | `tests/strategies/test_strategy_registry.py` |
| `tests/test_strategy_result_account_risk.py` | `tests/strategies/test_strategy_result_account_risk.py` |
| `tests/test_strict_config.py` | `tests/config_layer/test_strict_config.py` |
| `tests/test_structural_profiles.py` | `tests/features/test_structural_profiles.py` |
| `tests/test_target_recommendations.py` | `tests/config_layer/test_target_recommendations.py` |
| `tests/test_tp1_partial_off.py` | `tests/execution/test_tp1_partial_off.py` |
| `tests/test_track_from_events.py` | `tests/charts/test_track_from_events.py` |
| `tests/test_trade_provenance_ledger.py` | `tests/journal/test_trade_provenance_ledger.py` |
| `tests/test_tradenet_v2_pipeline.py` | `tests/engines/test_tradenet_v2_pipeline.py` |
| `tests/test_train_pipeline.py` | `tests/training/test_train_pipeline.py` |
| `tests/test_trainer.py` | `tests/training/test_trainer.py` |
| `tests/test_trap_validator.py` | `tests/engines/test_trap_validator.py` |
| `tests/test_trap_validator_engine_strict_config.py` | `tests/engines/test_trap_validator_engine_strict_config.py` |
| `tests/test_trend_strength_certification.py` | `tests/features/test_trend_strength_certification.py` |
| `tests/test_turn_ledger.py` | `tests/multi_llm/test_turn_ledger.py` |
| `tests/test_ultron_wrapper.py` | `tests/core/test_ultron_wrapper.py` |
| `tests/test_unified_replay_harness.py` | `tests/runtime/test_unified_replay_harness.py` |
| `tests/test_validator_session_overrides.py` | `tests/config_layer/test_validator_session_overrides.py` |
| `tests/test_vector_fixture_freshness.py` | `tests/features/test_vector_fixture_freshness.py` |
| `tests/test_workflow_dag_coverage.py` | `tests/control_plane/test_workflow_dag_coverage.py` |
| `tests/test_xau_metals_protocol_v1.py` | `tests/research/test_xau_metals_protocol_v1.py` |
| `tests/test_xauusd_gaussian_econ_ledger_e1.py` | `tests/research/test_xauusd_gaussian_econ_ledger_e1.py` |
| `tests/test_xauusd_gaussian_econ_units_e0.py` | `tests/research/test_xauusd_gaussian_econ_units_e0.py` |
| `tests/test_xauusd_gaussian_m4_e2.py` | `tests/research/test_xauusd_gaussian_m4_e2.py` |
| `tests/test_zone_census.py` | `tests/research/test_zone_census.py` |
| `tests/test_zone_cluster_threshold_rename.py` | `tests/engines/test_zone_cluster_threshold_rename.py` |
| `tests/test_zone_gate_alignment.py` | `tests/engines/test_zone_gate_alignment.py` |
| `tests/test_zone_gate_instrumentation.py` | `tests/engines/test_zone_gate_instrumentation.py` |
| `tests/test_zone_gate_min_samples.py` | `tests/engines/test_zone_gate_min_samples.py` |
| `tests/test_zone_gate_top_k.py` | `tests/engines/test_zone_gate_top_k.py` |
| `tests/test_zone_label_audit.py` | `tests/research/test_zone_label_audit.py` |
| `tests/test_zone_runner_integration.py` | `tests/engines/test_zone_runner_integration.py` |
| `tests/test_zone_session_projection.py` | `tests/engines/test_zone_session_projection.py` |

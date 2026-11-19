# Test organization implementation plan

Date: 2026-11-17
Status: IN PROGRESS — P0 static baseline, P1 pilot and P4 navigation done. P2 first pass moved 232 modules; its six-module follow-up leaves 318 root modules. P3 author/manual review is complete locally: all A–M audit families moved by subsystem and the manual MT5 script retained opt-in. Full P2 reconciliation, the user's external/frontend extension and P5 closure remain pending. Record: [`test-organization-migration-record.md`](test-organization-migration-record.md).
Task classification: OBSERVATION_ONLY for this document.
Scope: Organize existing test cases so developers can find, maintain and run them by subsystem without changing their assertions or application behavior.

## 1. Outcome and boundaries

Use subsystem folders as the primary organization and pytest markers as the secondary execution classification. Preserve established domain folders and migrate the loose root tests in small batches.

The initial request produced this implementation document only. The user subsequently authorized implementation; completed batches and their evidence are recorded in the linked migration record. Production logic, financial formulas, account restrictions and configuration are outside the relocation scope.

## 2. Verified current state

Snapshot of the current working tree, inspected on 2026-11-17:

| Observation | Primary evidence |
|---|---|
| 1,207 test module files; 562 directly in the tests root | Static file listing: `rg --files tests -g 'test_*.py' -g '*_test.py'`; root count uses paths with exactly two components |
| Existing domain folders already contain substantial suites | Same listing: flow_review 402, research 122, semantics 27, governance 22, mt5_analytics 15 |
| Pytest discovers tests under tests and adds src, scripts and the repository root to its import path | `pyproject.toml`, `[tool.pytest.ini_options]` |
| Registered markers already cover unit, contract, research_integrity, market_network, broker_mt5_ro, exec_dry_run, ui_playwright, shadow_economic, capital_micro, slow and measurement | `pyproject.toml`, markers list |
| Root collection policy includes two ignored inout modules and opt-in measurement handling | `tests/conftest.py`, collect_ignore, pytest_addoption and pytest_collection_modifyitems |
| Root autouse fixtures manage corpus clock declarations and safety state isolation | `tests/conftest.py` |
| Some tests use imports from tests.helpers and depth-dependent repository paths | `tests/test_execution_planner.py`: DEFAULT_CONFIG import and parents[1] config path |
| Some domain fixtures depend on folder depth or adjacent resources | `tests/flow_review/conftest.py`, `tests/flow_review_agent/conftest.py`, `tests/harness/conftest.py` |
| Governance CI selects a curated floor through a maintenance script | `.github/workflows/governance.yml`; GREEN_FLOOR in `scripts/maintenance/check_governance_invariants.py` |
| ERP CI selects explicit harness/research paths and excludes slow tests | `.github/workflows/erp-test-harness.yml` |
| Frontend tests also exist outside tests | `ui_kits/crt_dashboard/tests/` and `ui_kits/shared/appearance.test.cjs` |
| Testing reference documentation needs reconciliation | `docs/reference/testing.md` states 411 Python files, omits "." from its pytest path excerpt and says the root conftest declares no fixtures; the current file listing and configuration differ |

Counts are module files, not collected test cases or parametrized pytest node IDs. They include files visible to rg in this working tree and are not a tracked-only inventory. No tests were executed to establish these observations. Current pass/fail counts, runtime, duplicate behavior and marker completeness remain unmeasured.

The working tree contains existing staged and unstaged changes, including source and test files. Preserve them. Do not present a later measurement as a clean-HEAD baseline without recording which tree was measured.

## 3. Proposed folder design

Retain the existing domain-first pattern. The following is a target sketch, not a complete current directory listing:

```text
tests/
  conftest.py                 # Common collection policy and truly global isolation
  README.md                   # Navigation, placement rules and run commands
  helpers/                    # Reusable helper functions, no discovered test modules
  fixtures/                   # Shared immutable fixture data
  golden/                     # Expected outputs and snapshots
  analytics/
  config_layer/
  data_ingestion/
  engines/
  execution/
  features/
  governance/
  portfolio/
  regime/
  replay/
  research/
  runtime/
  semantics/
  agent/                      # Proposed home for agent routing/executor tests
  control_plane/              # Proposed home for API/dashboard/backend tests
  training/                   # Proposed home for training/BitNet tests
  strategies/                 # Proposed home for strategy tests
  utilities/                  # Proposed home for shared utility tests
  integration/                # Only tests spanning several subsystem boundaries
  flow_review/                # Retain established review identifiers
  flow_review_agent/
  harness/
  mt5_analytics/
  ...                         # Retain other valid existing domains
```

Do not create empty folders just to match this sketch. Create a proposed folder only when its first reviewed batch needs it. Do not replace the established domain folders with a second unit/integration hierarchy.

Placement rules:

1. Choose the subsystem whose public behavior the test asserts, rather than the first module it imports.
2. Keep schema, determinism and contract tests beside their owning subsystem and apply the existing contract marker where appropriate.
3. Use integration only when the asserted behavior crosses several owners and has no clear primary owner.
4. Keep regression cases with their owner. Retain finding, story, FR and FRC identifiers in names/docstrings when they convey traceability.
5. Place fixture data near its consumer unless several domains genuinely share it.
6. Keep frontend tests with the frontend toolchain; include their location in navigation rather than moving JavaScript into Python folders.
7. Review tests/Claude and tests/Grok individually by asserted behavior. Their directory names alone do not establish whether their content is obsolete or duplicated.
8. Root tests should have a documented repository-wide reason to remain there; otherwise assign an owner during the inventory phase.

### Candidate first mappings

These are proposals requiring body/import review before any move:

| Current path | Proposed path |
|---|---|
| tests/test_feature_pipeline.py | tests/features/test_feature_pipeline.py |
| tests/test_execution_planner.py | tests/config_layer/test_execution_planner.py |
| tests/test_governance_invariant_check.py | tests/governance/test_governance_invariant_check.py |
| tests/test_current_findings.py | tests/governance/test_current_findings.py |
| tests/test_doc_citations.py | tests/governance/test_doc_citations.py |

Keep filenames and test function/class names stable in the first migration. Check destination collisions first. A filename resemblance is not evidence that two tests are redundant.

## 4. Inventory and migration record

Before implementation, produce a reviewed inventory with one row per test module:

- Old path, proposed path, owning subsystem and reason for placement.
- Collected node IDs including parametrization, collection errors and collection-time skips.
- Markers, required environment/dependencies, network/broker/capital access and measurement evidence.
- Fixtures used, conftest ancestry, autouse fixtures and adjacent resources.
- Imports between test modules, package names, sys.path manipulation and repository-root calculations.
- CI/floor membership and every literal path or node-ID consumer.
- Migration batch, disposition and unresolved questions.

Maintain a one-to-one old-path to new-path mapping. Put shared helpers in a distinct record; count them separately from discovered test modules. Inventory non-Python test runners separately.

Do not build a permanent test registry or a custom runner for the first migration. A checked-in migration table and a short tests README are sufficient unless implementation exposes a concrete need.

## 5. Execution classification

Reuse the existing marker vocabulary and keep domain ownership independent from execution mode.

- Apply unit only after confirming isolation and dependencies.
- Apply contract and research_integrity according to the behavior asserted.
- Preserve slow and measurement classifications and measurement opt-in behavior.
- Preserve owner authorization boundaries for shadow_economic and capital_micro.
- Record market_network, broker_mt5_ro, exec_dry_run and ui_playwright requirements explicitly.

Marker registration is not proof of enforcement. Audit actual collection hooks and command selectors before describing any profile as safe or offline. In particular, the observed root hook handles measurement; this document does not establish that every other sensitive marker is automatically excluded.

Do not introduce strict marker mode, bulk-mark everything as unit, broaden default execution or silently change skip/xfail conditions during relocation.

## 6. Implementation phases

| Phase | Work | Exit condition |
|---|---|---|
| P0: Baseline | Record branch/commit, dirty-tree paths, interpreter, dependencies, collection policy and selected test results. Build inventory and reference map. | Every proposed move has an owner; baseline collection failures and test failures are recorded separately. |
| P1: Pilot | Move 5–10 reviewed, isolated root modules into one existing domain. Preserve filenames, assertions and marker policy. Update all active path references in the same batch. | Collection, fixtures and affected selected tests match baseline after path normalization. |
| P2: Domain batches | Migrate root tests by subsystem, initially 10–25 modules per batch. Review collision-prone or path-sensitive cases separately. | Each batch passes the checks in section 8; no unexplained disappearance, duplication or changed fixture scope. |
| P3: Exceptional suites | Review author-named folders, manual tests and ambiguous cross-domain cases. Preserve established flow_review, harness and research organization unless a specific issue justifies a move. | Every exception has a documented owner/disposition; no deletion based on naming alone. |
| P4: Navigation | Add tests README, update testing reference and maintained command examples. Document domain runs, environment requirements and established CI entry points. | Examples resolve and documentation agrees with current configuration. |
| P5: Closure | Verify complete inventory reconciliation, reference updates, required floors and rollback record. | All acceptance criteria met; unresolved baseline failures remain visible. |

These phases were proposed by the initial document. Consult the current status and migration record for execution evidence; creating the plan itself did not execute them.

## 7. Relocation hazards and handling

| Hazard | Required handling |
|---|---|
| Hardcoded pytest paths in workflows, scripts, contracts, hooks or docs | Search for each old path and relevant node IDs before moving. Update active consumers atomically. Preserve historical evidence as historical rather than rewriting its provenance. |
| GREEN_FLOOR paths and its policy tests | Update the selector and its policy assertions together. Preserve selected cases, including directory expansion; never reduce the floor to get a green result. |
| parents[n] and relative file opens | Inspect every moved file and referenced helper. Correct location-dependent resolution without changing fixture data or application behavior. |
| Changed conftest ancestry | Compare fixture definitions, autouse scope and overrides before/after. Avoid moving fixtures merely for tidiness. |
| Same test basename in different folders | Check the active pytest import mode and package boundaries. Resolve demonstrable collisions deliberately; do not globally change import mode as a shortcut. |
| Imports from tests or sibling modules | Update consumers in the same batch; keep reusable helpers importable. Do not leave duplicate wrapper test modules that collect twice. |
| Existing collection failures or missing optional dependencies | Record baseline errors and compare affected subsets. Do not hide them through new ignore patterns or broadly added skips. |
| Concurrent work | Recheck the dirty tree before each batch and stop on overlapping changes. Use an isolated worktree for future implementation when appropriate. |
| Restricted execution | Establish explicit authorization and selector exclusions before executing owner-gated or externally connected cases. Collection itself can import modules with side effects; inspect those imports first. |

Search active references beyond tests, including .github, hooks, scripts, docs, pyproject.toml and change_contracts.json. A simple directory move is incomplete until its consumers are accounted for.

## 8. Validation procedure for future implementation

Use the repository venv explicitly. The following are planned commands, not results:

```powershell
& .\venv\Scripts\python.exe -B -m pytest --collect-only -q -p no:cacheprovider <reviewed-batch-paths>
& .\venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider <reviewed-authorized-batch-paths>
& .\venv\Scripts\python.exe -B scripts/maintenance/check_governance_invariants.py --all
& .\venv\Scripts\python.exe -B scripts/governance/construction_protocol.py check
& .\venv\Scripts\python.exe -B scripts/governance/construction_protocol.py validate-completion <completion-manifest>
```

Replace placeholders with the reviewed selection; these are not copy-ready commands until then. Also run the ERP workflow selection when its members or shared fixtures change. Run affected frontend checks only if frontend references change.

For each batch:

1. Capture before/after collected node IDs with identical environment and options.
2. Normalize only file-path prefixes through the approved migration map. Compare multisets, preserving parametrized IDs and duplicate detection.
3. Compare collection errors and collection-time skips separately; equal totals alone are insufficient.
4. Check fixture resolution and compare executed outcomes, skip/xfail reasons and failures for the selected authorized cases.
5. Run affected CI selections and policy checks. Compare directory-based membership as well as explicit paths.
6. Search active consumers for stale paths and inspect the final diff for unintended assertion, config or production edits.

The existing CI files describe known full-suite failures. Their present count has not been measured here. Retain the curated governance and ERP gates; use a full-suite run only as a separately scheduled diagnostic with logs and applicable authorization.

## 9. Acceptance criteria and rollback

Implementation is complete only when:

- Every baseline test module is mapped to its destination or a documented retained location.
- Every collected case reconciles after approved path normalization; no unexplained losses or double collection.
- Assertions, parametrization, fixture isolation and execution restrictions are preserved.
- Each active CI/floor selector still resolves and retains its baseline membership.
- Affected test results introduce no new failures against the recorded baseline.
- Maintained documentation points to current paths and clearly identifies opt-in cases.
- Required construction validation succeeds; any baseline blockers are reported without a completion claim.

Use one focused change per domain batch. Roll back only that batch's moves and related consumer updates. Preserve unrelated staged/unstaged work. Do not reset the shared working tree or discard tests to simplify rollback.

## 10. Governance record for this document

Change ID: CH-test-organization-plan-20261117.
Class: DOCUMENTATION_ONLY.
Owning surface: this implementation plan.
Authorities inspected: CLAUDE.md, docs/knowledge-map.md, construction protocol and change contracts, pytest configuration, collection fixtures, CI selectors and representative tests.
Affected file: docs/implementation_plan/test-organization-implementation-plan-2026-11-17.md.
Required documentation checks acknowledged: tests/test_current_findings.py, tests/test_doc_citations.py, tests/test_topic_docs.py.
Rollback boundary: remove or revise only this new document.
Blocking unknowns for drafting: none. Implementation unknowns: exhaustive module ownership, active path consumers, fixture changes, collection baseline and current failures; resolve in P0 before moves.

This embedded record preserves the single-document scope. It is not a validated BUILD_IMPACT_MANIFEST or BUILD_COMPLETION_MANIFEST. Governed implementation must create the protocol's machine-readable artifacts and resolve its applicable change classes before editing tests, fixtures, selectors or contracts. No construction-completion or test-pass claim is made by this plan.

## 11. Session log entry

Date: 2026-11-17.
Topic: Test organization implementation document.
Decision/Output: Proposed domain-first organization, migration batches, fixture/path safeguards, validation criteria and rollback.
Belief Update / ROI / Goal: Goal: make tests discoverable and maintainable. Evidence: root concentration and existing domain structure support an incremental migration. Action: inventory and pilot before bulk moves.
Open Questions: Exhaustive ownership and measured collection/outcome baseline remain implementation prerequisites.
Original next step: execute P0 when implementation is requested. Implementation was subsequently authorized; current batch status is recorded above.

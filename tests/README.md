# tests/

Python tests for Tradelatest. Pytest collects everything under this folder (`pyproject.toml`
`[tool.pytest.ini_options]`: `testpaths = ["tests"]`, `pythonpath = ["src", "scripts", "."]`).
Full reference: [`docs/reference/testing.md`](../docs/reference/testing.md).
Organization plan and move record:
[`docs/implementation_plan/test-organization-implementation-plan-2026-11-17.md`](../docs/implementation_plan/test-organization-implementation-plan-2026-11-17.md) ·
[`docs/implementation_plan/test-organization-migration-record.md`](../docs/implementation_plan/test-organization-migration-record.md).

## Where a test goes

Folders are by **subsystem** (the owner of the behaviour the test asserts). Markers say **how** a
test runs. The two are independent.

1. Put the test in the folder of the subsystem whose public behaviour it asserts — not the first
   module it imports. Example: a test of `src/research/zone_mapping/*` goes in `tests/research/`.
2. Schema, determinism and contract tests stay with their owner (mark them `contract`).
3. Use a cross-subsystem folder only when the behaviour has no single owner.
4. Keep finding / story / FR / FRC identifiers in file names and docstrings.
5. Keep fixture data next to the test that uses it unless several folders share it
   (`tests/fixtures/`, `tests/golden/`). Shared helper code lives in `tests/helpers/`.
6. 324 older tests still sit directly in `tests/` (2026-11-18; reasons per module in
   `docs/implementation_plan/test-organization-migration-record.md`). They are being moved in reviewed batches;
   do not add new tests at the top level.

There are no `__init__.py` files in most folders, so pytest imports each test by its **file
name**. Two test files with the same name in different folders will collide — check before adding.

## Folders with their own conftest

| Folder | conftest |
|---|---|
| `tests/` | collection policy (`collect_ignore`, `--run-measurement`), autouse clock and kill-switch isolation, `canonical_vectors` fixture, archived-ledger skip |
| `tests/flow_review/`, `tests/flow_review_agent/`, `tests/harness/`, `tests/mt5_analytics/` | folder-specific fixtures |

`tests/Claude/` and `tests/Grok/` are packages (they have `__init__.py`) named after the model that
wrote them; review them by what they assert, not by the folder name.

## Running

Use the repository venv (`venv\Scripts\python.exe`, not `.venv`).

| What | Command |
|---|---|
| The governance gate (pre-commit and CI) | `venv\Scripts\python.exe scripts/maintenance/check_governance_invariants.py --all` |
| Construction floor | `venv\Scripts\python.exe scripts/governance/construction_protocol.py check` |
| One folder | `venv\Scripts\python.exe -m pytest -q tests/research` |
| One test | `venv\Scripts\python.exe -m pytest tests/research/test_crt_zone_crosstab.py::test_crosstab_counts_lift_and_entries -v` |

The whole suite is **not** a gate: it has known failures and takes over an hour. Run it only in
the background with output redirected to a log.

## Markers that change what runs

Registered in `pyproject.toml`. Only `measurement` is handled automatically: the root conftest
skips it unless you pass `--run-measurement` or `-m measurement` (those tests read gitignored
`results/` evidence). No other marker is excluded by default — select or deselect them yourself.
`shadow_economic` and `capital_micro` are owner-gated; `market_network`, `broker_mt5_ro`,
`exec_dry_run` and `ui_playwright` need network, a running MT5 terminal or a browser.

## Tests outside this folder

Dashboard JavaScript tests live with the frontend: `ui_kits/crt_dashboard/tests/` and
`ui_kits/shared/appearance.test.cjs`.

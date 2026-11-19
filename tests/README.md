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
6. 318 older test modules still sit directly in `tests/` (2026-11-18; reasons per module in
   `docs/implementation_plan/test-organization-migration-record.md`). They are being moved in reviewed batches;
   do not add new tests at the top level.

There are no `__init__.py` files in most folders, so pytest imports each test by its **file
name**. Two test files with the same name in different folders will collide — check before adding.

## Folders with their own conftest

| Folder | conftest |
|---|---|
| `tests/` | collection policy (`collect_ignore`, `--run-measurement`), autouse clock and kill-switch isolation, `canonical_vectors` fixture, archived-ledger skip |
| `tests/flow_review/`, `tests/flow_review_agent/`, `tests/harness/`, `tests/mt5_analytics/` | folder-specific fixtures |

Audit families A–M now live by owning subsystem; both authors' synthetic support modules
are under `helpers/`. Family letters and Claude/Grok attribution remain in their intent
workbooks, whose generator selects exact files across subsystem folders. Family D's 11
semantic-grounding cases intentionally join the existing `tests/semantics/` CI floor.
The manual MT5 script stays opt-in at `tests/manual/live_smoke.py`: it requires a real
terminal, is not named for default pytest discovery, and is not an offline CI test.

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

The active standalone research SSOT prototype's 34 cases now live in
`tests/harness/test_research_ssot_framework.py`. They import the original experiment
source and examples under `researcharctitecuredocs/`; its CLI and package stay separate
from the trading runtime. These cases intentionally join the whole-folder harness CI floor.

The former `src/bitnet/_smoke_test.py` now has six supported runtime checks in
`tests/bitnet/test_smoke.py`. Its original training-API check is preserved separately
in `tests/manual/bitnet_training_legacy_smoke.py`: it still fails because the old
root training file/API is absent. That diagnostic remains explicit opt-in, as it was
outside default discovery before; it has no skip/xfail marker and is not counted as passing.

The four synthetic study suites for CRT range, unused-FM scanning, London opening range,
and trend following now live in `tests/research/test_crt_range.py`, `test_fm_scan.py`,
`test_orb.py`, and `test_trend.py`. Their research implementations remain under
`userinvestigation/`; the tests import those originals. They now join default discovery
and inherit the shared safety-state isolation and test clock fixtures.

Dashboard and shared-appearance JavaScript tests now live under `tests/frontend/`.
Run `node tests/frontend/run.cjs` for the seven offline Node files; the three browser
smokes stay opt-in. See [frontend/README.md](frontend/README.md) for commands and scope.

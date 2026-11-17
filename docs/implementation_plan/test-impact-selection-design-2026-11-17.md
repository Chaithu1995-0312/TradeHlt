# Test impact selection — design

Date: 2026-11-17
Status: DESIGN — agreed direction: select by **imports** (user decision 2026-11-17). Nothing built.
Task classification: OBSERVATION_ONLY for this document.
Scope: For a given change, decide which existing tests can be affected by it and run only those,
without weakening the governance floor or claiming more than the selection proves.
Related: [`test-organization-implementation-plan-2026-11-17.md`](test-organization-implementation-plan-2026-11-17.md)
(folder reorganization — independent of this design; selection does not depend on it).

## 1. Problem

- The pre-commit hook runs the whole governance floor (`GREEN_FLOOR` in
  `scripts/maintenance/check_governance_invariants.py`) whenever a governed path is staged. On
  2026-11-17 one such commit took 17 min 56 s for 973 tests, regardless of the size of the change.
- Outside the floor nothing says which of the 12,935 collected tests a change can affect. The
  choice today is guessing or a full run of over an hour.
- Running the right subset is a lookup problem: given changed files, find the tests that reach them.

## 2. Measured current state (2026-11-17, working tree of `semanticos_impl`)

| Fact | Value | How measured |
|---|---|---|
| Collected tests | 12,935 in 1,207 test files | `pytest --collect-only -q tests` |
| `src/` modules (excl. `__init__`) | 669 | file walk |
| `src/` modules with a same-named `test_<module>.py` | 205 | name match |
| Test files whose name matches no `src/` module | 1,002 | name match |
| — named by story/rule (descriptive) | 656 | name pattern |
| — `frc_<n>` / `fr_<n>` flow-review | 233 / 93 | name pattern |
| — letter / epic / finding-named | 20 | name pattern |
| Of the 1,002: import `src` code in the file itself | 757 (median 1 module, p90 5, max 23) | AST, all imports incl. function-local and `src.`-prefixed |
| Of the 1,002: no `src` import in the file | 245 — reach code through conftest fixtures, helper modules (`_t0xx_support.py`, `*_probe.py`) | AST + reading samples |
| Of the 1,002: read files (JSON/YAML/`open`/`read_text`) | 372 | regex |
| Of the 1,002: run scripts (`subprocess`/`runpy`) | 35 | regex |
| conftest files | 5: `tests/`, `flow_review/`, `flow_review_agent/`, `harness/`, `mt5_analytics/` | file walk |
| pytest import path | `pythonpath = ["src", "scripts", "."]`, no `__init__.py` in most test folders | `pyproject.toml` |
| Existing `src` import graph | `scripts/analysis/gen_code_map.py` → `graph.dot` (module-level, stdlib `ast`, handles relative and `src.`-prefixed imports, walks all nodes so function-local imports count). Last committed 2026-10-01. `src/` only — no tests, no `scripts/` | reading the script |
| pyan call graph | `pyan_call_flow.dot` (function-level, not used by this design) | file present |

Conclusion from the numbers: names and folders can map at most a minority of tests; the mapping has
to come from what each test actually imports, followed through `src/`, fixtures and helpers.

## 3. Decision: imports, not calls

A test that does not import a module — directly, through `src/`, a fixture, or a helper — cannot run
that module's code in-process. So the import closure is a safe over-approximation for Python code.
pyan's call graph is finer but guesses calls and misses registry/string dispatch, which this repo
uses widely (strategy registries, `PLAN_REGISTRY`, engines resolved by name); a missed call there
means a skipped test. pyan stays useful for explaining a selection, not for deciding it.

## 4. Design

### 4.1 The dependency map

One map, rebuilt from source on every run (no committed artifact that can go stale):

| Edge | From → to | Source |
|---|---|---|
| E1 | `src` module → `src` module it imports | reuse `gen_code_map.py`'s collector (`_collect` / `_edges_for` / `_resolve`), not a second parser |
| E2 | `scripts` module → module it imports | same collector over `scripts/` (tests import scripts directly: `scripts` is on `pythonpath`) |
| E3 | test file → module it imports | AST over every `tests/**/*.py`: top-level and function-local imports, `src.`-prefixed, `tests.<x>` and bare sibling imports (`from test_x import`, `from _t042_support import`) |
| E4 | test file → conftest files above it | path ancestry; a test inherits every import of every conftest on its path (conservative; see §8 for the precise variant) |
| E5 | test file → helper module | E3 already covers helpers because they are imported; helpers' own imports follow E1–E3 |
| E6 | test file → script it runs | literal script paths in `subprocess` / `runpy` calls → that script's module (E2) |
| E7 | test file → data file it reads | (a) generated: string literals in the test that resolve to tracked repo files (`.json .jsonl .yaml .yml .md .csv .toml`); (b) declared: the lookup file (§4.3) for paths built at runtime |

### 4.2 Selection

Input: the changed paths (`git diff --cached --name-only` for a commit; `git diff <base>...` for a branch).

| Changed path | Tests selected |
|---|---|
| a test file | that file |
| a conftest | every test under its folder |
| a helper under `tests/` | every test that imports it (reverse E3/E5) |
| a `.py` under `src/` or `scripts/` | every test whose import closure (E3→E1/E2, E4, E6) reaches it |
| a data file | tests from E7 (generated + lookup file) |
| `pyproject.toml`, `tests/conftest.py`, `hooks/`, the selector itself | **FULL** — run everything selection would otherwise rely on |
| anything not matched above | **fallback**: the owning folder's tests if a folder rule applies, else FULL; never "nothing" |

The governance floor is handled separately (§5); selection never removes a floor test from a run
the floor policy requires.

### 4.3 The lookup file (only for what scanning cannot see)

Location: `tests/impact_map.yaml` (proposed; see §7 decision 2). It holds only edges the scan cannot
derive, each with a reason:

```yaml
# path glob (changed file)  ->  tests to run, and why the scan can't see it
- changed: "configs/production/*.json"
  tests: ["tests/production_configs/", "tests/config_layer/"]
  why: "configs are resolved by ACTIVE_VERSION at runtime, not by a literal path"
- changed: "configs/formulas/market_ontology.yaml"
  tests: ["tests/test_formula_registry.py", "tests/test_feature_lineage.py"]
  why: "loaded through features.registry by name"
```

(Entries above are illustrations of the shape, not a reviewed list.) Every entry must resolve to
existing paths; the check in §4.6 fails otherwise.

### 4.4 Output

The selector (proposed `scripts/maintenance/select_tests.py`) prints:

1. the pytest selection (paths/node IDs), ready to pass to pytest;
2. for each selected test, the shortest reason chain, e.g.
   `src/retrieval/config.py ← src/retrieval/vector_store.py ← tests/flow_review/_t042_support.py ← tests/flow_review/test_frc_401.py`;
3. the IDs the selected tests guard (`FR-`, `FRC-`, `F-`, `STORY-` from file names and docstrings),
   so a change reads as "touches tests guarding FRC-401, F-074" rather than "12 tests";
4. which selected tests are strict `xfail` (`fr_<n>` defect pins) — one that starts passing means the
   change fixed that defect and the pin needs its decision, so it is reported, not just counted;
5. the mode: `SELECTED` / `FALLBACK(<reason>)` / `FULL(<reason>)`.

### 4.5 Fail-closed rules

- A parse failure in any file → FULL, naming the file.
- A changed `.py` file the map has no node for → FALLBACK, naming it.
- An empty selection for a non-empty change → FALLBACK; the selector never prints "nothing to run".
- `importlib.import_module(<non-literal>)`, `__import__`, or `exec` in a file on the path → that
  file's dependents are treated as reaching the whole package it lives in.

### 4.6 Checks that keep it honest (a pytest floor for the selector)

1. Every lookup-file entry resolves to existing tracked paths.
2. Every `src/` module is reached by at least one test, or is listed in an explicit
   untested-modules list (shrink-only ratchet, like the repo's existing ratchets). This turns
   "unmapped" into a visible number instead of a silent gap.
3. Recall replay (§6) stays at its recorded level.
4. The selector's own code and the lookup file select FULL when changed.

### 4.7 Backstop

Selection makes each check fast; it is not proof the rest still passes. A scheduled full run (in the
background, output to a log) catches what selection missed. Each miss found that way becomes either a
new generated edge rule or a lookup-file entry, so misses do not repeat.

## 5. Where it plugs in

- **CLAUDE.md rule (the user's plan):** before committing, run
  `venv\Scripts\python.exe scripts/maintenance/select_tests.py --staged`, run what it prints, and
  report the mode and the selection — never "tests pass" for unselected tests. A `FALLBACK`/`FULL`
  mode is reported with its reason.
- **Pre-commit floor:** unchanged unless decision 1 (§7) says otherwise.
- **CI:** unchanged. CI keeps the whole floor (E-001F: a gate that can be skipped enforces nothing).

## 6. Validation before trusting it

1. **Timing:** build the map and select for a one-file change; target well under a minute on this
   repo. Record the measured time.
2. **Recall replay over history:** for the last N commits that touched `src/` and a test together,
   check that the selection for the `src/` part includes the tests changed in the same commit.
   Record the hit rate.
3. **Known breakage replay:** `7518e3ea` removed `hybrid_alpha` from `RetrievalConfig` and broke
   `tests/flow_review/test_frc_401.py` (fixed in `c702b444`). A selection for
   `src/retrieval/config.py` must include `test_frc_401.py`. This case goes through a helper
   (`_t042_support.py`) and a fixture, so it exercises E3–E5.
4. **Size:** median selection size over the replayed commits vs 12,935, to confirm it actually saves
   time.

## 7. Decisions for the user

1. **Floor in pre-commit.** (a) keep running the whole floor when a governed path is staged, selection
   covers only non-floor tests — safest; or (b) pre-commit runs only the floor tests the change
   selects, CI keeps the whole floor — faster commits, floor misses caught in CI.
2. **Lookup file location.** `tests/impact_map.yaml` (easy to edit) or
   `docs/governance/test_impact_map.yaml` (editing it triggers the floor).
3. **Fixture precision.** Start with E4 conservative (a test inherits all conftest imports on its
   path), or resolve fixtures per test (fewer tests selected, more work, §8).
4. **Full-run cadence** for the backstop (e.g. nightly, or before each merge to `main`).

## 8. Known limits

| Limit | Effect | Handling |
|---|---|---|
| Dispatch by string (registries, `importlib` with a variable) | import closure can miss the real target | §4.5 package widening; lookup file for known registries |
| Paths built at runtime (configs via `ACTIVE_VERSION`, `results/` evidence) | E7(a) misses them | lookup file; `measurement` tests are skipped by default anyway |
| Order-dependent tests or shared global state | a test may fail only when run with others | backstop full run |
| Tests that write live repo files (e.g. `test_stack_version.py` rewrites the ontology and restores it) | unrelated to selection, but unsafe with concurrent sessions | report separately; not fixed by this design |
| Conservative E4 | `flow_review/` tests all inherit `flow_review/conftest.py` imports, so a change to a module that conftest imports selects the whole folder | decision 3 |
| Non-Python consumers (frontend tests under other folders) | outside `tests/` | out of scope |

## 9. Phases

| Phase | Work | Exit |
|---|---|---|
| S0 | Build the map only; print coverage numbers (modules reached, unreached) and build time | numbers recorded |
| S1 | Selector CLI with §4.2 rules, §4.4 output, §4.5 fail-closed | known-breakage replay passes |
| S2 | Lookup file + §4.6 checks + untested-modules ratchet | checks green |
| S3 | Recall replay and size measurement (§6) | hit rate and median size recorded |
| S4 | CLAUDE.md rule | rule added |
| S5 | Pre-commit change, only if decision 1 = (b) | user decision |

## 10. Governance record for this document

Change ID: CH-test-impact-selection-design-20261117.
Class: DOCUMENTATION_ONLY.
Affected file: this document.
Authorities inspected: `scripts/maintenance/check_governance_invariants.py`, `scripts/analysis/gen_code_map.py`,
`pyproject.toml`, the five conftest files, sampled tests in `tests/`, `tests/flow_review/`, `tests/Claude/`.
Implementation (S0+) is a separate task and needs its own construction-protocol manifests; a new
script under `scripts/` also needs SITS registration (CLAUDE.md §3.1 step 1b). No test-pass or
selection-accuracy claim is made here; §2 figures are measurements of the 2026-11-17 working tree.

# EPIC-86 — Codex as the single worker agent: safe agentic harness (`flow_review/agent/`)

## Context
EPIC-86 (flow-by-flow semantic review) ran on an ad-hoc file handoff: Grok + Codex runners, six polling Claude
lane sessions, free-text Markdown replies parsed by LLMs. It produced 1,376 bug rows but only 19 fixes, and burned
tokens on triple verification, polling, error stubs (202 Grok HTTP 402 stubs, 25 of which overwrote genuine replies),
quota crashes (Codex usage limit after ~25 min, twice), sandbox failures (`.git` unwritable), a day-long stalled run
and task-id collisions. The user decided (2026-10-26):
- **Codex is the only worker agent**, used as a **parallel implementor alongside Claude** (Claude = orchestrator and
  verifier; Codex = reviews, tests and code changes in its own clone).
- The harness lives in **`flow_review/` tooling only** (not `src/`, not SITS-registered).
- Grok and the Claude lane sessions are retired from the loop (sessions archived later, nothing deleted).

Outcome: a small, deterministic, fail-closed harness where every Codex task has a typed contract, every result is
machine-validated, every code change is verified by tests before it reaches `semanticos_impl`, and cost is bounded.

## Definition of "perfect" (acceptance criteria — implementation is done only when all hold)
1. **Typed contract.** Every task is a JSON file validated against a schema; every Codex result is JSON produced
   with `codex exec --output-schema` and re-validated by the harness. Malformed → rejected, never half-recorded.
2. **Fail closed.** Usage limit, auth error, timeout, crash, empty output or schema failure → the task stays queued
   or is marked `FAILED` with the reason; **no stub is ever written as a result**; an existing result is never
   overwritten.
3. **Least privilege.** REVIEW runs `-s read-only` on the main repo. TEST and IMPLEMENT run `-s workspace-write`
   only inside the disposable clone `C:/Tradelatest-codex-clone`. Codex never writes the main tree, never commits,
   never pushes, never reads `.env`.
4. **Diff gate.** Before any Codex change is applied to the main tree the harness checks: every changed path is
   inside the task's `allowed_paths`; no path matches the deny list (`.env*`, `configs/production/**`,
   `.git/**`, `data/**`, `models/**`, CI/hooks); no secret-like strings (reuse the existing secret patterns, see
   Reuse); diff size under the task limit. Any failure → `REJECTED`, nothing applied.
5. **Verification by tests, once.** The harness itself (not an LLM) runs the task's tests: TEST tasks must FAIL
   with `--runxfail` and XFAIL normally; IMPLEMENT tasks must turn the named failing test(s) green and keep the
   task's regression set green. Only then is the patch applied with `git apply` and committed by the harness
   (`--no-verify`, `[nolog]`, trailer).
6. **Human authority preserved.** IMPLEMENT tasks for `src/` changes require an approval record
   (`approvals.jsonl`: bug id, approver "user", date, scope) — no approval, no task. Claude may queue tasks; only
   the user approves fixes.
7. **Bounded cost / backpressure.** Concurrency per task type in config; on a usage-limit error the runner parses
   the provider's "try again at HH:MM" and sleeps until then (or exits with that time), it never spins.
8. **Auditable.** Append-only `events.jsonl` (task queued/started/result/validated/applied/rejected, with sha256 of
   prompt, result and diff); `status` reproduces every count from files; the coverage page reads it.
9. **Deterministic and idempotent.** Re-running any command makes no duplicate tasks, ids, commits or rows;
   ids are allocated atomically; locks are released in `finally`.
10. **Tested.** Unit tests drive the harness with a fake `codex` executable (no network): every rule above has a
    test, including path escape (`..`), deny-list hit, secret in diff, stub suppression, quota sleep, schema
    rejection, stale-lock recovery and no-overwrite.

## Design
```
flow_review/agent/
  config.json        # all knobs (strict: missing key = error): codex path glob, clone path, model, effort,
                     # timeouts, workers per type, deny list, diff limits, reset-time regex
  schemas/           # task.schema.json, review_result.schema.json, test_result.schema.json,
                     # implement_result.schema.json (passed to codex --output-schema)
  harness.py         # library: Task/Result dataclasses, load+validate, id allocation, locks, ledger, diff gate,
                     # test runner, apply/commit, quota parsing. No CLI logic.
  cli.py             # thin argparse: queue-review | queue-tests | queue-implement | run [--loop] | status | verify
  tasks/  results/  events.jsonl  approvals.jsonl
tests/flow_review_agent/  # unit tests with tests/flow_review_agent/fake_codex.py
```
Task types (one schema each):
- **REVIEW** (read-only, main repo): input = packet path; output JSON = list of findings
  `{flow, file, line, contract_violated, breaking_input, severity, confidence}`. Harness dedupes against existing
  rows (same file+line+claim hash) and appends new rows to the tier's `bugs*.jsonl` as `UNSURE` — no Claude
  cross-check for Low rows; Medium+ rows are auto-queued as TEST tasks.
- **TEST** (clone, workspace-write, `allowed_paths = tests/flow_review/test_fr*_NNN.py`): output = files + node ids.
  Harness copies the test into the main tree only after it FAILs with `--runxfail` there; sets `codex_test`,
  verdict `CONFIRMED`; a passing test → `FALSE ALARM` candidate, not imported.
- **IMPLEMENT** (clone, workspace-write, `allowed_paths` from the approval, e.g. one `src/` file + its test):
  output = summary + changed files. Harness exports `git diff` from the clone, runs the diff gate, applies it to a
  temporary worktree-free copy check (`git apply --check`), runs the failing test + regression set on the main tree
  with the patch applied, then commits; on any failure `git apply -R` restores the tree.
- Claude works the same queue in parallel: it can claim an IMPLEMENT task (`claimed_by: claude`), so Claude and
  Codex never edit the same task; tasks touching overlapping `allowed_paths` are serialized by the harness.

## Reuse (do not re-invent)
- Codex binary discovery, clone refresh, usage-error detection, never-overwrite, raw-output retention:
  `flow_review/handoff/run_codex.py`, `run_codex_review.py` (copy the logic into `harness.py`, fixing their
  defects: timeout stub in `run_codex.py:46`, non-`finally` marker unlink at `:47`, no return-code check).
- Append-only, hash-verified ledger pattern: `src/multi_llm/turn_ledger.py` (`TurnLedger.append`, `verify`,
  sha256[:16]) and `src/agent/audit.py` (args/result hashes) — follow the same shape for `events.jsonl`.
- Deterministic ranking: `flow_review/triage.py`; status page: `flow_review/gen_status_page.py` (extend to read
  `events.jsonl`).
- Packets: `scripts/analysis/pack_flow_review.py --batch <tier> --n 6`; ledgers `flow_review/ledger*.jsonl`
  (status ladder in `flow_review/gen_ledger.py` — never move status backwards).
- Secret patterns: the repo's existing secret scan used for F-071 commits (find with `grep -rn "secret" scripts/`
  during implementation; if none exists, a small pattern list in config).
- Test loading pattern for scripts: `tests/analysis/test_gen_call_flows.py` (`importlib.util.spec_from_file_location`).

## Implementation plan for Sonnet (same session, in order; each step ends green)
1. **Freeze the old loop.** Stop nothing running; mark `flow_review/handoff/README.md` as legacy (pointer to the
   new harness). Do not delete or move existing inbox/outbox files.
2. **Config + schemas.** Write `flow_review/agent/config.json` and the four schemas. Unit test: config loader
   raises on any missing key; schemas load.
3. **Harness core** (`harness.py`): dataclasses, `load_task/validate`, atomic id allocation
   (`tasks/.ids.lock` with `os.open(O_CREAT|O_EXCL)` + `finally` release + stale-lock age check), events ledger
   (append + verify), never-overwrite writes (`O_EXCL`). Tests for each.
4. **Codex invocation** (`run_task`): build argv `codex exec -C <dir> -s <mode> --output-schema <schema>
   -o <result.tmp> -m <model> -c model_reasoning_effort=<effort> --ephemeral -` with prompt on stdin; capture
   stdout/stderr to `results/<id>.log`; classify outcome = OK / QUOTA(reset time) / AUTH / TIMEOUT / CRASH /
   SCHEMA_FAIL. Only OK + schema-valid renames `.tmp` → `results/<id>.json`. Tests with `fake_codex.py`
   (modes: ok, quota, auth, hang, garbage, crash).
5. **Diff gate + verification** (`gate_diff`, `run_pytest`, `apply_and_commit`): allowed/deny paths with
   `Path.resolve()` (blocks `..`), secret scan, size limit; pytest runner with explicit expectation
   (`expect="fail_runxfail"` / `"pass"`); `git apply --check`, apply, test, commit or `git apply -R`. Tests: escape,
   deny, secret, oversize, test-did-not-fail, regression red → reverted.
6. **Task builders** (`queue-review`, `queue-tests`, `queue-implement`): REVIEW from packet files of flows still
   `PACKET_ISSUED`; TEST from Medium+ rows with no `codex_test`; IMPLEMENT only for bug ids present in
   `approvals.jsonl`. Idempotent (re-run = no new tasks). Tests.
7. **Runner** (`run [--loop] [--types ...]`): per-type worker pools from config, overlap-serialization on
   `allowed_paths`, quota sleep-until-reset, two-empty-scans exit. Results flow into rows/ledgers (REVIEW → new
   rows; TEST → `codex_test`/verdict; IMPLEMENT → `fix_status`). Tests with the fake binary end to end.
8. **Status + page.** `cli.py status` (counts from files only) and extend `gen_status_page.py` with an "Agent
   harness" table from `events.jsonl`.
9. **Pilot on real Codex, small:** 1 REVIEW (one Tier D packet), 1 TEST (one untested Medium row), 1 IMPLEMENT only
   if the user has approved a bug by then (e.g. FR-107/FR-112). Record results; adjust config, not code.
10. **Retire the old loop:** archive the Grok/lane runners' use in README; leave files in place.

## Verification
- `venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/flow_review_agent` — all green; covers every
  acceptance criterion 1–10 with the fake Codex binary.
- `python flow_review/agent/cli.py status` matches hand counts of `tasks/`, `results/`, `events.jsonl`.
- Pilot: one real REVIEW result validates against the schema; one real TEST imports a test that fails with
  `--runxfail`; a forced bad IMPLEMENT diff (path outside `allowed_paths`) is REJECTED and the main tree is
  unchanged (`git status` clean for `src/`).
- Re-run every queue command twice: no new tasks, ids or commits the second time.
- `git log` shows only harness commits with `[nolog]` and the trailer; nothing pushed.

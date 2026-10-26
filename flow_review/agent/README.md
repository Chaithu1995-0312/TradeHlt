# EPIC-86 Codex harness (`flow_review/agent/`)

Codex is the only worker agent; Claude orchestrates and verifies; the user approves every fix.
Replaces the file handoff in `flow_review/handoff/` (legacy, kept as record).

## Commands (`venv\Scripts\python.exe flow_review\agent\cli.py ...`)
| Command | What it does |
|---|---|
| `queue-review [--tier A]` | one REVIEW task per packet in `flow_review/packets/` that still has flows below CROSSCHECKED |
| `queue-tests [--tier A]` | TEST tasks (8 rows each) for open Medium+ rows without a failing test |
| `approve --bug FR-107 --message "<user's words>" --paths ... --target ... --regression ...` | record the user's approval; **only after the user approved that bug in chat** |
| `queue-implement` | IMPLEMENT tasks for `approvals.jsonl` entries only |
| `run [--types REVIEW TEST IMPLEMENT] [--max N] [--loop]` | run queued tasks; on a usage limit it stops (or sleeps until the reset time with `--loop`) |
| `status` / `verify` | counts from files; event-chain and result-schema checks |

## Guarantees (each has a test in `tests/flow_review_agent/`)
- Tasks and Codex results are JSON validated against `schemas/`; Codex runs with `--output-schema`.
- Failures (quota, auth, timeout, crash, empty or invalid output) never write a result and never overwrite one;
  rejected output is kept as `results/<id>.rejected*.txt`.
- REVIEW is read-only on the main repo. TEST and IMPLEMENT run workspace-write in the disposable clone only; Codex
  never commits or pushes (its sandbox cannot write `.git`).
- Diff gate before anything reaches the main tree: path escape, deny list (`.env`, `configs/production`, `data`,
  `models`, `.git`, CI), `allowed_paths`, size limit, secret patterns.
- Verification is by tests, run by the harness: a TEST file must fail with `--runxfail` and be a clean strict xfail
  normally; an IMPLEMENT patch must make the target green and keep the regression set green, else it is reversed.
- IMPLEMENT exists only for user approvals. `events.jsonl` is an append-only hash chain.

## Files
`config.json` (all knobs, strict) · `schemas/` · `harness.py` (core) · `pipeline.py` (builders, ingestion, runner) ·
`cli.py` · runtime state: `tasks/`, `results/`, `events.jsonl`, `approvals.jsonl` (gitignored, except approvals).

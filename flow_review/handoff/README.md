# EPIC-86 file handoff (Claude <-> Codex <-> Grok) — LEGACY

> **LEGACY since 2026-10-26.** Superseded by the typed, fail-closed Codex harness in `flow_review/agent/`
> (`README.md` there). Codex is the only worker agent; Grok and the Claude lane sessions are retired from the loop.
> Nothing in this folder is deleted or moved: its tasks, replies and logs stay as the record of the first sweep.

All three agents can read this repo, so tasks and replies travel as files instead of copy-paste.
Claude writes tasks and cross-checks replies. Codex and Grok only do what a task file says.

## Layout (all under `flow_review/handoff/`)
- `inbox/codex/`  task files for Codex
- `inbox/grok/`   task files for Grok
- `outbox/`       replies, one per task: `<task id>.reply.md`
- `status.py`     prints every task as QUEUED / REPLIED / CHECKED (run: `venv\Scripts\python.exe flow_review\handoff\status.py`)

## Task file
Name: `T-<agent>-<nnn>_<slug>.md` (agent = `codex` or `grok`). The first lines are:

    id: T-grok-001
    to: grok
    created: 2026-10-24
    reply_to: flow_review/handoff/outbox/T-grok-001.reply.md

followed by the instructions. Large content is referenced by path (for example a packet file in
`flow_review/packets/`), never pasted.

## What the agent does
1. Look in your inbox folder. A task with no reply file in `outbox/` is yours. Take the lowest number.
2. Do exactly what the task says. Do not start other work.
3. Write the reply to the `reply_to` path (one file, UTF-8, LF). Required last line: `STATUS: DONE`
   or `STATUS: BLOCKED - <reason>`. Then look for the next task.
4. Codex also commits its tests (tests only) and puts the commit sha at the top of the reply.

## Rules for everyone
- Review and tests only. Never edit `src/`, `configs/`, or `flow_review/bugs*.jsonl`. Never push. Never delete files.
  Never read `.env`.
- A reply is a hypothesis. Claude re-runs every test and re-checks every claim against source before logging it.
- Fixes need the user's per-bug approval and are never part of a task file.

## Claude's side
Claude watches `outbox/`, cross-checks, logs rows in `bugs*.jsonl`, updates the ledgers, writes the next task files,
and reports only status and approval questions to the user. The coverage auditor audits this folder too.

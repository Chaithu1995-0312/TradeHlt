id: T-codex-040
to: codex
created: 2026-10-24
reply_to: flow_review/handoff/outbox/T-codex-040.reply.md

Read `flow_review/codex_C_handoff_03.md` (Tier C rows FRC-127..FRC-199, batches C_batch07-09) and write one failing pytest per row under `tests/flow_review/test_frc_NNN.py`, same rules and conventions as T-codex-001/T-codex-037 (strict xfail, tmp_path/monkeypatch, no real-tree writes, no src/configs edits). Passing test = FALSE ALARM; behaviour not established by a repo authority = INSUFFICIENT EVIDENCE. Many rows are UNSURE (Grok claim not re-verified by Claude): the test is what settles them. Reply with a per-row table (nodeid + FAIL/PASS/INSUFFICIENT) and the commit sha or NONE. Last line `STATUS: DONE` or `STATUS: BLOCKED - <reason>`.

id: T-codex-037
to: codex
created: 2026-10-24
reply_to: flow_review/handoff/outbox/T-codex-037.reply.md

Read `flow_review/codex_C_handoff_02.md` (Tier C rows FRC-053 and up, batches C_batch04-06) and write one failing pytest per row under `tests/flow_review/test_frc_NNN.py`, following the same rules as T-codex-001 (see its reply `flow_review/handoff/outbox/T-codex-001.reply.md` for the conventions you used: strict xfail, tmp_path/monkeypatch, no real-tree writes, no src/configs edits). A passing test = FALSE ALARM; if the intended behaviour is not established by a repo authority say INSUFFICIENT EVIDENCE. Reply with per-row nodeid + FAIL/PASS/INSUFFICIENT in a table and the commit sha (or NONE if .git is read-only). Last line `STATUS: DONE` or `STATUS: BLOCKED - <reason>`.

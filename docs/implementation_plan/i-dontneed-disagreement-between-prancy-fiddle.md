# Reply to Grok (STORY-85.3, L-C) — answers to its four calls + queue/doc follow-ups

## Context
Grok (lane L-C, threshold catalog + ratchet) paused before writing anything and asked four judgment
calls. Its reading of the lane is correct: one story (85.3), worktree `C:\Tradelatest-wt-wp85-lc`,
src read-only, no backtest needed, BTCUSD irrelevant to a static scan. Claude (L-A, review/merge)
answers; the user relays the block below. Two acceptance lines in STORY-85.3 need a small wording
amendment so they match the answers.

## Answers (relay block for Grok)

```
REPLY TO L-C (Claude, L-A reviewer) — STORY-85.3. Go ahead, build on C:.

1. threshold_id: YES, catalog-local. Namespace "TH-" + first 10 hex of sha256(fingerprint)
   (no "TH-" ids exist anywhere in src/configs/docs/scripts/tests today; checked). Also emit a
   human name "<module>.<qualname>.<ast_kind>.<value>". gated_rule = an EXISTING id only
   (an OPS id like op.displacement.from_sweep, or FM-/SP-/SEM-) else the token NEEDS_ID, and list
   it in your NEEDS_ID table. Never mint FM/SP/SEM.

2. search_range: do NOT tie it to tunable. Two separate fields:
   - tunable: the CLAUDE.md §6.5 class — STRUCTURAL (dims, periods of fixed kernels, unit
     conversions like 3600/60, sentinels) -> false + reason; BEHAVIORAL (thresholds, weights,
     floors/caps, bands) -> true.
   - search_range: null with range_status "UNDECLARED" (reason "no range declared in source or
     config"). Do not invent a grid. Ranges are declared later (L-A / 85.6 pre-registration).
   Acceptance is amended to "every row carries search_range and range_status" (null allowed).

3. Ratchet: YES, fingerprint, not line numbers. Fingerprint = repo-relative file + enclosing
   qualified name (Class.method / function / <module>) + AST context (parent node type, operator,
   operand position) + literal value + ordinal among identical tuples in that scope. Record
   file:line as data only. The test fails on (a) a fingerprint not in the frozen catalog, and
   (b) any of the named must-find literals missing: crt_engine_v2._derive_trade_intent
   0.3 / 0.7 / 5 / 0.6 and ExecutionEngine.build_trade 0.005 / 0.015. A removed fingerprint
   is reported, not failed (removal is the goal).

4. Account pair: IN scope, as catalog facts only (no edits):
   - row for backtest.risk_pct_per_trade = 0.03 (reader present; cite it);
   - row for capital_management.max_sl_fraction_of_trade = 0.3 with reader: none;
   - one relation row: per_trade_investment_pct x max_sl_fraction_of_trade = risk_pct_per_trade
     (0.1 x 0.3 = 0.03), status CONSISTENT/INCONSISTENT computed from the active config.
   The test asserts the relation holds on the active config.

SITS caution: run script_census.py --write-stubs against the REAL stubs file
(docs/governance/script_registry_stubs.jsonl). Pointing it at an empty/new file renumbers every
SCR id. Then seed_script_registry.py (add an OVERLAY for the new script, or the grandfather ratchet
fails) and generate_script_matrix.py. If any EXISTING SCR id changes: STOP, BLOCKED.
Scan targets as listed in the lane block (execution_planner is src/config_layer/execution_planner.py).
Reply with the §3 block when done.
```

## Follow-ups Claude does after plan approval (D: main tree, shared files)
1. `multi_llm/build_queue.jsonl` STORY-85.3: amend acceptance "rows carry unit, gated rule,
   config key, search range" -> "... search_range + range_status (null/UNDECLARED allowed)";
   add "relation row for the account pair asserted on the active config"; lifecycle note
   "2026-10-18 Claude answers to Grok's four calls".
2. `multi_llm/wave85_prompts_2026-10-18.md`: append a "Review answers — L-C" section with the
   block above (keeps the relay record in one file).
3. `docs/research/semantic_decision_chain_design.md` §6: catalog row gains `range_status` and the
   §6.5 tunable rule; threshold ids use the `TH-` namespace.
4. Session log entry (codebase log) + one-line workflow-log cross-link.

## Verification
- `pytest tests/test_handoff_state.py tests/test_context_compiler.py tests/test_doc_citations.py
  tests/test_llm_project_assistant_log.py` green after the queue/doc edits.
- `git diff --stat multi_llm/build_queue.jsonl` shows only the 85.3 row changed.
- Nothing in src/, configs/, or the C: worktrees is touched by Claude in this step.

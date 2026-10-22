# EPIC-85 Wave 1 and 2: semantic decision chain, threshold catalog, trade trace, GPU (prompts for the user to relay)

**Design:** [`docs/research/semantic_decision_chain_design.md`](../docs/research/semantic_decision_chain_design.md) (DESIGN, 2026-10-18).
**Stories:** STORY-85.1 … 85.6 in `multi_llm/build_queue.jsonl`.
**BASE:** `75ef95ed` on `semanticos_impl`. Worktrees created 2026-10-18 on **C:** (D: has under 1 GB
free; one checkout is 592 MB): `C:\Tradelatest-wt-wp85-lb`, `-lc`, `-ld` on branches `lane/wp85-<lane>`.
`data\mt5` in each is a junction to `D:\Tradelatest\data\mt5`; lb and ld also carry copies of the
BTCUSD pool and the untracked model files. Self-check passed: each imports its own `src`, XAUUSD loads
(47,275 rows).

**BTCUSD is not loadable at this BASE:** its clock records exist only as another session's uncommitted
edit to `configs/data_provenance/ohlcv_clock_registry.json`. Until they are committed, parity and G1
checks use the XAUUSD slice and a synthetic series; BTCUSD runs are deferred, not skipped silently.

**Send in wave 1:** L-B, L-C, L-D (independent packages). L-A is Claude's own lane.
**Wave 2 (L-E, L-F) is HELD** until wave 1 is merged.

**Rules (user, 2026-10-18):** one meaning, one producer; formula and threshold are separate; the
GPU only explores registered formulas; every trade writes the same trace record. RR means economic
reward:risk. GPU code is backend-agnostic (NumPy reference + torch/CuPy backend + parity test);
this machine has no GPU.

## Common rules (paste on top of every lane prompt)

```
COMMON RULES (EPIC-85, BASE 75ef95ed)
- Work ONLY in your worktree. Edit ONLY files under your OWNED paths plus their tests.
  Anything else: STOP, reply "BLOCKED: <file> <why>".
- NEVER edit configs/production/* or configs/formulas/market_ontology.yaml. If you need a config
  key or a new FM/SP id, add a row to your DECLARATIONS table (what, where, value that runs today,
  source file:line). Claude registers ids and applies declarations in one commit.
- NEVER invent ids (FM-, SP-, SEM-, F-, CC-). Use only ids that exist in the ontology; a quantity
  without one goes in your NEEDS_ID table.
- SEMANTIC EQUALITY (user 2026-10-18): two things are EQUAL only with BOTH proofs: (1) the 11
  behaviour fields of src/features/semantic_equivalence.py agree in source (formula, source_inputs,
  lookback, warmup, timing, units, normalization, encoding, missing_value_policy, edge_cases,
  causal_availability); (2) the same numbers on a fixed synthetic series AND the XAUUSD 2-month
  slice, tolerance stated before the run. One proof only = UNVERIFIED. A shared name, width or alias
  is never evidence.
- ALIASES: one alias string belongs to exactly one id. Never propose an alias that already resolves
  to another id or equals another id's name.
- Python: D:\Tradelatest\venv\Scripts\python.exe with PYTHONPATH=<worktree>\src.
  Self-check: python -c "import runtime.backtest_v2 as m; print(m.__file__)" prints a path in
  your worktree.
- NEVER delete files, never `git worktree remove`, never `git clean`. Never read .env.
  data\mt5 in your worktree is a JUNCTION to the real corpus: never delete anything through it.
- Runs: no full-corpus backtests (they fill D:). Use the XAUUSD 2-month slice (start bar 8624,
  end 2024-12-01). The BTCUSD pool is NOT loadable at this BASE (clock record uncommitted): do not
  work around the clock gate; report BTCUSD checks as DEFERRED.
- Behaviour must not change in wave 1: engine events and the trade ledger stay IDENTICAL on the
  XAUUSD slice. Nothing is tuned to pass.
- Every factual claim cites file:line or the exact command + its output. Unverified = say UNVERIFIED.
- Finish:
    git -C <worktree> add <your files>
    git -C <worktree> commit --no-verify -m "EPIC-85 <lane>: ..."
  (The hook's python lacks jsonschema.) Then reply with the §3 block:
  CURRENT_TASK / FILES_CHANGED / COMMANDS_RUN+OUTPUT / DECLARATIONS / NEEDS_ID / TESTS+OUTPUT /
  PARITY verdict / UNVERIFIED / BLOCKED.
```

## Lanes

| Wave | Lane | Agent | Story | Owned | Output |
|---|---|---|---|---|---|
| 1 | L-A | Claude | 85.1 | `configs/formulas/*`, `configs/production/*` declarations, `src/features/semantic_equivalence.py` extension, merges | ids for every decision-chain quantity; RR rename; equality contract extended beyond vector slots; alias-uniqueness test |
| 1 | L-B | DeepSeek | 85.2 | `docs/research/decision_chain_registration_audit.md` (new), its test | each inventory row → existing id, NEEDS_ID, or distinct-quantity reason |
| 1 | L-C | Grok coding | 85.3 | `scripts/analysis/threshold_catalog.py` (new), `tests/test_threshold_catalog.py` | catalog JSON + ratchet over decision-chain modules |
| 1 | L-D | Codex | 85.4 | `src/research/trade_trace/` (new), its tests | trade-trace record schema + reference writer from a backtest run; G1 NumPy reference kernel |
| 2 | L-E | DeepSeek | 85.5 | census closure docs/registry rows (HELD) | every geometry-census occurrence bound / registered / adjudicated |
| 2 | L-F | Codex | 85.6 | `src/research/gpu/` (new, HELD) | torch/CuPy backend + CPU parity; G2 batched engine runner |

## Paste blocks (Common rules first, then one block)

```
ROLE: Auditor, STORY-85.2 (L-B). Worktree: C:\Tradelatest-wt-wp85-lb (branch lane/wp85-lb)
OWNED: docs/research/decision_chain_registration_audit.md (new) and
  tests/test_decision_chain_registration_audit.py (new).
INPUT: section 4 of docs/research/semantic_decision_chain_design.md (15 rows).
TASK: for every row, read the producer in source and the ontology
  (configs/formulas/market_ontology.yaml, concept_contracts.yaml). Decide one of:
  EQUAL <existing id> (BOTH proofs from COMMON RULES: field-by-field table + parity numbers) /
  UNVERIFIED <candidate id> (one proof only: say which is missing) / NEEDS_ID (no id expresses it) /
  DISTINCT (an id with the same name means something else: show the differing fields).
  Decide explicitly: reset retrace vs FM-096 (bar differs: retest bar vs every bar) and
  range-edge sweep vs FM-090 (reference differs: HTF range edge vs swing level).
  Parity runs are read-only scratch: no file outside your owned two.
TEST: the audit table parses; every row has a verdict, a source file:line, and for EQUAL the
  parity tolerance and max abs difference.
NO code changes outside the two owned files.
```

```
ROLE: Executor, STORY-85.3 (L-C). Worktree: C:\Tradelatest-wt-wp85-lc (branch lane/wp85-lc)
OWNED: scripts/analysis/threshold_catalog.py (new), tests/test_threshold_catalog.py (new).
  Register the script (SITS): script_census.py --write-stubs -> seed_script_registry.py ->
  generate_script_matrix.py, and list the registry files in FILES_CHANGED.
TASK: AST-scan numeric literals in comparisons, arithmetic and call arguments in the decision-chain
  modules (src/config_layer/crt_engine_v2.py, crt_constructor.py, crt_transition_ops.py,
  retest_geometry.py, expansion_geometry.py, reset_geometry.py, src/core/position_sizing.py,
  src/core/ultron_risk_gate.py, src/core/gate_intelligence.py, src/config_layer/execution_planner.py,
  src/runtime/backtest_v2.py, src/runtime/live_engine_hook.py). Join with config keys read
  (scripts/analysis/config_reachability.py) and units (docs/governance/config_unit_registry.json).
  Row fields: threshold_id, name, unit, gated_rule, config_section, config_key (or null), active
  value, source file:line, search_range, search_scale, tunable (+ reason when false).
  Must find at least: crt_engine_v2.py:2643-2647 (0.3, 0.7, 5, 0.6) and the build_trade risk stamp
  (0.005, 0.015). Ratchet: a new untracked literal in those modules fails the test.
READ-ONLY on src/. No config edits (declarations only).
```

```
ROLE: Executor, STORY-85.4 (L-D). Worktree: C:\Tradelatest-wt-wp85-ld (branch lane/wp85-ld)
OWNED: src/research/trade_trace/** (new) and tests/research/test_trade_trace*.py (new).
TASK A: the trade-trace record of design section 7 as a frozen dataclass + JSON schema + version.
  A reference writer builds records from an existing backtest run directory (events.jsonl,
  trades.csv, run_manifest.json, active config capital_management/instrument_specs). Formula fields
  carry the id L-A assigns; until then write NEEDS_ID and list it.
TASK B: the G1 NumPy reference kernel for the barrier study (design section 8, D01-D07): input
  ohlc[T,4] + params[P,k]; output gain-before-stop outcomes per (param, bar, side) with time to hit.
  Reuse research.forward_walk / multi_tp_walk semantics and research.costs; no new arithmetic
  without an id. Prove it equals multi_tp_walk on a fixed synthetic series and on the XAUUSD slice (BTCUSD DEFERRED).
NO GPU code in this lane (that is 85.6). No change to engine or backtest behaviour.
```

```
ROLE: Executor, STORY-85.5 (L-E) — HELD until wave 1 is merged.
```

```
ROLE: Executor, STORY-85.6 (L-F) — HELD until 85.3 and 85.4 are merged.
```

## Review answers — L-C (STORY-85.3), 2026-10-18

Grok asked four calls before writing code (threshold id namespace, search range, ratchet key,
account pair). Claude's answers, relayed as-is:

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

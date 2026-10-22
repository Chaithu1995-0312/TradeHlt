# EPIC-85 Wave 2: L-E census closure and L-F GPU backend (prompts for the user to relay)

Released by the user 2026-10-18 after wave 1 merged on `lane/wp85-wave1` at `4d94a021`
(L-B 85.2, L-C 85.3, L-D 85.4 and `capital_management.max_sl_fraction_of_trade = 0.3`). The green
floor there is 17 failed / 888 passed, the same set as BASE `75ef95ed`, so nothing new.

| Lane | Story | Agent | Worktree / branch | BASE |
|---|---|---|---|---|
| L-E | 85.5 | Codex (in place of DeepSeek, out of tokens) | `C:\Tradelatest-wt-wp85-le` / `lane/wp85-le` | `4d94a021` |
| L-F | 85.6 | Codex | `C:\Tradelatest-wt-wp85-lf` / `lane/wp85-lf` | `4d94a021` |

Both worktrees have the `data\mt5` junction to `D:\Tradelatest\data\mt5`. The two lanes own disjoint
paths and can run at the same time.

**Paste order for each lane:** the "Common rules" block of `multi_llm/wave85_prompts_2026-10-18.md`,
then the override line below, then that lane's block.

```
OVERRIDE for wave 2: BASE is 4d94a021 on lane/wp85-wave1 (not 75ef95ed). Execute now; do not
discuss first. If your workspace is read-only, reply "BLOCKED: read-only workspace" and stop.
Known pre-existing floor reds (17, do not fix): see the commit message of c5a6203a.
```

## L-E (STORY-85.5): whole-codebase census closure

```
ROLE: Executor, STORY-85.5 (L-E). Worktree: C:\Tradelatest-wt-wp85-le (branch lane/wp85-le)
OWNED: docs/research/census_closure_85_5.jsonl (new), docs/research/census_closure_85_5.md (new),
  tests/test_census_closure_85_5.py (new), and the two construction manifests
  docs/governance/build_manifests/CH-story-85-5-*.{impact,completion}.json. Read-only everywhere else, including
  docs/governance/geometry_census*.json(l), geometry_semantic_adjudication.jsonl and the ontology.
INPUT: (a) docs/governance/geometry_census.jsonl (1,117 occurrences; summary in
  geometry_census_summary.json: 316 derivations, 8 UNKNOWN), joined to
  geometry_semantic_adjudication.jsonl; (b) threshold rows OUTSIDE the decision chain: run
  scripts/analysis/threshold_catalog.py over the rest of src/ in a test-local or report-local way
  (do NOT change the catalog's module list or its pin; report the count you scanned).
  First run scripts/analysis/geometry_census.py in check mode and report whether the committed
  census is FRESH at this BASE (test_geometry_census_is_fresh is a known red); work from the
  committed census, and list any occurrence the fresh run adds or drops instead of rewriting it.
TASK: close every occurrence with exactly one verdict and the file:line you read:
  BOUND        equals an existing id (FM-/SP-/SEM-/op.) - BOTH proofs of the Common rules
               (11 behaviour fields + numbers on synthetic and the XAUUSD slice); one proof = UNVERIFIED.
  NEEDS_ID     a real quantity with no id; give unit, producer, one-sentence meaning. Do not mint.
  DISTINCT     differs from the nearest id; write the reason (which of the 11 fields differ).
  UNVERIFIED   evidence incomplete; say what is missing.
  Research-only code is in scope but carries no runtime authority; tag it research_only=true.
  Reuse the L-B audit's verdicts (docs/research/decision_chain_registration_audit.md) for the 15
  decision-chain rows instead of redoing them.
TESTS: every census occurrence id appears exactly once; verdict in the 4-value set; every BOUND
  row names an existing id and both proofs; the test fails when the census gains an occurrence
  the closure does not cover.
REPORT: counts per verdict, per top-level package, and the NEEDS_ID list grouped by proposed meaning.
No src/, config or ontology edit. No behaviour change. XAUUSD 2-month slice only; BTCUSD DEFERRED.
```

## L-F (STORY-85.6): GPU backend + CPU parity; G2 batched engine runner

```
ROLE: Executor, STORY-85.6 (L-F). Worktree: C:\Tradelatest-wt-wp85-lf (branch lane/wp85-lf)
OWNED: src/research/gpu/** (new), tests/research/test_gpu_*.py (new) and the two construction
  manifests docs/governance/build_manifests/CH-story-85-6-*.{impact,completion}.json. Read-only everywhere
  else, including src/research/trade_trace/ (the L-D reference) and the engine.
CONTEXT: design section 8 of docs/research/semantic_decision_chain_design.md. The NumPy reference
  is src/research/trade_trace/kernel.py barrier_reference(...) with BarrierSpec / BarrierBatch;
  it is the truth. This machine has NO GPU; torch is installed in the venv (CPU), CuPy is not.
TASK A (G1 backend): a backend-agnostic array module (numpy | torch | cupy selected at call time,
  cupy optional-import) that computes the same outputs as barrier_reference. Parity: tolerance
  declared in the test BEFORE the run; compare on a fixed synthetic series AND the XAUUSD 2-month
  slice (start bar 8624, end 2024-12-01) on CPU torch. BTCUSD DEFERRED (clock record uncommitted).
  Report the max abs difference and the number of outcomes compared.
TASK B (G2 batched runner): run many complete CRT engines side by side, one per parameter set.
  The per-bar state machine stays the CPU reference; batching is across parameter sets only.
  Parity: a batch of N sets must give, per set, the SAME events and trade ledger as N separate
  single runs on the XAUUSD slice (byte-identical). Output per set is the L-D trade-trace record.
  Time the CPU reference per set and record it (design U11.4: batch size is set from this timing).
NO SEARCH RUN: parameter sets in this lane are fixtures for parity and timing only. Do not run a
  grid, do not report any cell's outcome as evidence. The real search needs the 85.7 knob triage,
  declared ranges, a pre-registered grid, an untouched holdout and BH-FDR (85.6 acceptance).
TESTS: G1 parity (synthetic + XAUUSD slice), CPU fallback when no CUDA device, G2 batch-equals-
  single parity, cupy-absent path. No engine, config or ontology edit.
```

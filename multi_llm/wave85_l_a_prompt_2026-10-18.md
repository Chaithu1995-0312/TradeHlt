# EPIC-85 L-A (STORY-85.1): registration authority, assigned to Codex (prompt for the user to relay)

Reassigned from Claude to Codex by the user on 2026-10-18. Worktree `C:\Tradelatest-wt-wp85-la`, branch
`lane/wp85-la`, BASE `3d61df36` on `lane/wp85-wave1`: L-B audit, L-C catalog, L-D trade trace and
L-G knob triage are merged. The `data\mt5` junction is in place.

**What this lane is:** the one place where new ids are minted. Every other lane's NEEDS_ID list ends
here. That is why this block overrides the Common rules' "never edit the ontology / never mint ids"
for this lane only.

**Paste order:** the "Common rules" block of `multi_llm/wave85_prompts_2026-10-18.md`, then the wave-2
override line of `multi_llm/wave85_wave2_prompts_2026-10-18.md` (use BASE 3d61df36), then:

```
ROLE: Executor, STORY-85.1 (L-A, registration authority). Worktree: C:\Tradelatest-wt-wp85-la
  (branch lane/wp85-la). Execute now; do not discuss first.
OVERRIDE (this lane only): you MAY add new entries to configs/formulas/market_ontology.yaml and
  mint new FM-/SP- ids, following the file's own next-free-id order. Additive only: never edit or
  renumber an existing id. Never add keys under the frozen runtime sections (primitives /
  feature_compositions / derived_metrics) except flat additive entries. Never edit
  configs/production/*.
OWNED: configs/formulas/market_ontology.yaml (new entries), src/features/semantic_equivalence.py
  (extend), tests/test_decision_chain_registry.py (new), docs/research/decision_chain_registry.md
  (new), plus the rename sites in TASK C and their tests.
INPUTS (read first):
  - docs/research/semantic_decision_chain_design.md section 4 (15 rows) and 3b (equality rules).
  - docs/research/decision_chain_registration_audit.md (L-B: 4 EQUAL, 6 NEEDS_ID, 4 DISTINCT,
    1 UNVERIFIED, all with file:line).
  - docs/research/threshold_knob_triage.jsonl (L-G: 59 REAL_KNOB rows in 52 knob_groups).
TASK A (ids): every section-4 row gets an id, a unit and exactly one producer.
  EQUAL rows bind to the existing id. NEEDS_ID rows get a new FM/SP id. DISTINCT rows get a new id
  plus a written "differs from <id> in <fields>" line. The UNVERIFIED row (Cost, SEM-015) stays
  UNVERIFIED unless you produce both proofs.
  Each of the 52 REAL_KNOB groups gets a threshold identity naming its owning formula id, its unit
  and today's value. search_range stays null (85.6 declares ranges).
TASK B (equality contract): extend semantic_equivalence.py so decision-chain quantities and
  thresholds can carry an EQUAL verdict: source MATCH on the 11 fields + numeric parity on
  synthetic and the XAUUSD slice. One proof = UNVERIFIED.
TASK C (RR rename, design U4): RR means economic reward:risk only. Rename or prefix the two other
  objects that share the name (the candle-polarity RR engine score and UltronRiskGate's
  min_rr_ratio threshold) so no symbol called RR means something else. Rename only; numbers must
  not move. Update every import and citation the same commit.
TASK D (ratchets): (1) a test that fails when a new decision-chain quantity appears without an
  id; (2) a registry-wide test that no alias string resolves to two ids or equals another id's
  name; (3) each new id grounds via
  `python scripts/governance/query_semantic_os.py --ground --kind NOUN --token <id>`.
  Then run `python scripts/context/build_context.py` (Compile) and include the regenerated
  context/*.md.
PARITY GATE (blocking): XAUUSD 2-month slice (start bar 8624, end 2024-12-01): engine events and
  the trade ledger byte-identical before vs after. Record both SHA-256 values. BTCUSD DEFERRED.
OUT OF SCOPE: the runner-pnl and 50% split defects are STORY-85.8 (a behaviour change, held).
  Do not fix them here; register the Trail and P&L rows as they behave today.
REPORT: §3 block plus a table of section-4 row -> id -> unit -> producer -> verdict, and the
  52 knob groups -> threshold id.
```

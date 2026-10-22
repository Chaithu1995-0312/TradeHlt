# Semantic decision chain, threshold catalog, trade trace and GPU search — design

> **Status: DESIGN, not sealed** (2026-10-18). No code, config or ontology change is made by this
> document. It extends, and does not replace:
> - [`multi_timeframe_number_validation_design.md`](multi_timeframe_number_validation_design.md)
>   (layers L0–L4; this document fills in L2 parameter grid and L3 RR walk on GPU);
> - the GPU barrier-study conversation record, design notes D01–D07
>   ([`HtmlArtifacts/gpu_research_conversation.html`](../../HtmlArtifacts/gpu_research_conversation.html));
> - the entry/SL/TP and account traces
>   ([`entry_sl_tp_investigation.html`](../../HtmlArtifacts/entry_sl_tp_investigation.html),
>   [`accountmonitor.html`](../../HtmlArtifacts/accountmonitor.html)).
>
> Lanes and relay prompts: [`multi_llm/wave85_prompts_2026-10-18.md`](../../multi_llm/wave85_prompts_2026-10-18.md).
> Stories: EPIC-85 in `multi_llm/build_queue.jsonl`.
> Grants no authority (CLAUDE.md §6.5). No economic claim.

## 1. What the user asked for (2026-10-18, own words condensed)

1. Semantic cleanliness through the code.
2. Every formula registered, so an LLM cannot invent one.
3. Every threshold tunable and kept separate from the formula it gates.
4. A GPU tries different arithmetic sequences and numeric values.
5. Entry, SL, TP, RR, account and PnL linked in one schema (the "trade trace"), built from the
   pieces already gathered in `userinvestigation/` and `HtmlArtifacts/`.

Earlier intent this builds on: the GPU study design (D01–D07: BTCUSD M15 pool first, every bar then
events, gain before stop, 7/8/14-day horizons on both clocks, ATR / percentage / zone barriers,
signal-close vs next-open entry); the account rules (two INR accounts 10 lakh and 1 lakh, 10% of
capital per trade, max SL 30% of the trade, min net target 30% after round-trip cost and 31.2% tax,
daily stop after 3 losses); the FM review rounds 1–4 and the GPU pass on the review ledger.

## 2. Decisions recorded (user, 2026-10-18)

| # | Decision |
|---|---|
| U1 | Document both scopes and run them in sequence: **wave 1 = decision chain**, **wave 2 = whole codebase**. |
| U2 | Design **both** GPU targets now: the barrier study (G1) and the CRT threshold sweep (G2). Codex is already analysing the same. |
| U3 | The schema is the **trade trace**: entry → SL → TP → RR → account → PnL. |
| U4 | **RR = economic reward:risk** (target distance / stop distance). The candle-polarity engine and `min_rr_ratio` get names that say what they are. |
| U5 | GPU code is **backend-agnostic**: NumPy reference + torch/CuPy backend + CPU-vs-GPU parity test. This machine has no NVIDIA GPU (no `nvidia-smi`; torch `2.14.0+cpu`). |
| U6 | Lanes: Claude = registration authority + declarations + review/merge; DeepSeek = registration audit; Grok coding = threshold catalog; Codex = GPU kernels + trade-trace record. |
| U7 | Extend the existing docs; one wave prompt file; stories in the build queue. |
| U8 | **Semantic equality needs two proofs**: the behaviour fields agree in source AND the two implementations compute the same numbers on a fixed synthetic series and a real slice. Either proof alone stays `UNVERIFIED`. |
| U9 | **LLMs read through Semantic OS grounding** (the authority; refuses unproven claims) **plus the compiled context digest** (`context/*.md`, `Compile` trigger) for LLMs without repo access. |
| U10 | **Alias rule, stricter**: same meaning with different names = one id plus aliases; same name with different meaning = separate ids; unproven = `UNMAPPED`. **An alias string belongs to exactly one id** — no alias is shared across ids or fields. |
| U11 | Section 10 defaults accepted: expansion distance and the 1.618 extension get new FM ids; reset retrace vs FM-096 is decided by the U8 proof in the L-B audit; account chosen per run in config; G2 batch size set after the CPU reference is timed; G2 on XAUUSD first, G1 on BTCUSD. |

## 3. Four rules

- **R1 One meaning, one producer.** Every quantity that decides a state, an entry, a stop, a
  target, a size or a PnL is a registered identity (FM / SP / SEM / OPS id) with units and one
  producer. A second implementation is the defect, not reuse of the first (user rule 2026-09-28).
- **R2 Formula and threshold are separate objects.** A formula id never embeds a number that could
  be tuned. Every such number is a catalog row with a config key, a unit and a search range.
- **R3 The GPU only explores registered space.** A "different arithmetic" is a registered formula
  variant (for example ATR period 7 / 8 / 14 as one formula family with a period parameter). The
  search never composes arithmetic that has no id.
- **R4 Every trade writes the same trace.** Engine, backtest ledger, live rail and GPU study emit
  one record shape (section 7), so their numbers are comparable field by field.

## 3b. Semantic equality (U8–U10)

The code is meant to be read and used by LLMs, so equality must be proven, never inferred from a
shared name, width or alias.

- **Instrument to extend:** `src/features/semantic_equivalence.py` (contract
  `FEATURE-SEMANTIC-EQUIVALENCE-V1`). It compares 11 behaviour fields — formula, source inputs,
  lookback, warmup, timing, units, normalization, encoding, missing-value policy, edge cases, causal
  availability — and returns `MATCH / DRIFT / UNMAPPED / AMBIGUOUS / UNVERIFIED`; only source
  evidence can support `MATCH`. Today it covers feature-vector slots only. Wave 1 extends the same
  contract to every decision-chain quantity (section 4) and every catalog threshold (section 6).
- **Second proof (U8):** a source `MATCH` is promoted to `EQUAL` only after a numeric parity run:
  same outputs on a fixed synthetic series and on the XAUUSD 2-month slice (tolerance declared before
  the run). A failed parity run is `DRIFT`, whatever the source says.
- **Alias uniqueness (U10):** a registry-wide test fails when one alias string resolves to two ids,
  or when an alias equals another id's canonical name. The FM review rounds' `CONTEXT_BOUND` rule
  (a name withheld from every alias list when reviewers tie it to different formulas) stays.
- **LLM access (U9):** every registered quantity and threshold is reachable through
  `query_semantic_os.py --ground` (`CONCEPT` / `REPRESENTATION` / `NOUN`); anything not proven
  returns `UNKNOWN` or `REFUSED`. The `Compile` step folds the registry, catalog and trade-trace
  schema into `context/*.md` as a derived view, never hand-edited.

## 4. Wave 1 — the decision chain (registration inventory)

Read from source on 2026-10-18 (working tree, `semanticos_impl` at `75ef95ed`).

| Step | Quantity | Where it lives | Status | Action |
|---|---|---|---|---|
| Range | M15 structural range at a reset (`h_ref`/`l_ref`, last `atr_period` bars) | `crt_engine_v2.detect_m15_structural_range` | registered as M15-SLR (CT-009) | none; name it "M15 range", not "HTF range" |
| Sweep | range-edge sweep: high > `h_ref` and close < `h_ref` (mirror LONG) | `_swept_high` / `_swept_low` | **no id**; FM-090..093 test swing levels (different quantity) | register an SP predicate |
| Displacement | body size, body ratio, bar range, direction away from sweep | `crt_transition_ops.evaluate_sweep_to_displacement` | FM-001, FM-010, FM-002, SP-002; ATR = FM-074 | none |
| Expansion | distance beyond displacement close in ATR | `expansion_geometry` (OPS) | **no FM** | register FM; bar-direction test should use SP-002 |
| Retest | signed depth band, FM-028 strength | `retest_geometry` | SP-003 (`definition_deferred`), FM-028 | encode SP-003 when operators allow subtraction |
| Reset | retrace of displacement body; 1.618 extension level | `reset_geometry` | retrace has FM-096's shape on a different bar; extension **no id** | equality check vs FM-096, register both |
| Confirmation | score S = G^α × C^β, time penalty / bonus | `UltronRiskEngine.approve_with_soft_conf` | census: `INDEPENDENT_UNGOVERNED_QUANTITY` | register S and its terms |
| Intent | liq_sweep / pullback / breakout / reversal | `ExecutionEngine._derive_trade_intent` | **no id**; inline thresholds | register as a classifier identity |
| Stop | displacement extreme (or sweep wick) ± `sl_atr_buffer` × ATR | `ExecutionEngine.stop_price` | **no id** | register FM |
| Targets | TP1 = intent multiplier × R; TP2 = 2R or structural opposite edge | `ExecutionEngine.build_trade` | **no id** | register FM family |
| Trail | stop to entry + 0.5 × (TP1 − entry) after TP1 | `ExecutionEngine.update_trade` | named SEM-017 path in `multi_tp_walk`; engine copy inline | one authority |
| RR | economic RR = |TP − entry| / |entry − SL| | `UltronRiskGate` (`min_rr_ratio`), planner | three objects share the name (tracker K13) | rename per U4, register RR |
| Size | lots from risk capital / stop distance | `position_sizing.size_trade_lots`, `CapitalCurve.position_size` | function authority, no FM | register FM |
| Cost | round-trip cost per unit | `research.costs.ComponentCostModel` (SEM-015) | registered SEM | none |
| PnL | gross → net → after-tax INR, R multiple | `CapitalCurve.apply_trade`, `NetTargetPolicy` | partial; engine `trade.pnl` is price units and books the post-TP1 runner as 0 at the moved stop | register; fix the engine field |

Acceptance for wave 1: every row has an id, a unit and one producer; every reuse of an existing
id carries an `EQUAL` verdict (source `MATCH` + numeric parity, U8); no alias resolves to two ids
(U10); a ratchet test fails if a new decision-chain quantity appears without an id; engine and
backtest ledgers unchanged (byte-identical on the XAUUSD 2-month slice; the BTCUSD pool is added once
its clock record — today another session's uncommitted edit — is committed).

## 5. Wave 2 — the whole codebase

Starts only after wave 1 is merged. Work list = the geometry census (1,117 occurrences,
316 derivations, 8 `UNKNOWN`; `docs/governance/geometry_census_summary.json`) plus the threshold
catalog rows outside the decision chain. Each occurrence closes as: bound to an existing id,
registered as a new id, or adjudicated as distinct (written reason). Research-only code is in
scope but carries no runtime authority.

## 6. Threshold catalog

**The current instrument is blind to inline numbers.** `scripts/analysis/behavior_census.py`
reports `crt_engine_v2` as `CONFIG_DRIVEN` with no behavioral constants, while
`_derive_trade_intent` compares against inline `0.3`, `0.7`, `5` and `0.6`
(`crt_engine_v2.py:2643-2647`). The census reads named constants, not numbers inside comparisons,
arithmetic or call arguments. Per §6.5, fix the instrument before ranking on it.

Inline numbers already seen in the decision chain (not exhaustive):

| Where | Numbers | Role |
|---|---|---|
| `_derive_trade_intent` | 0.3, 0.7, 5, 0.6 | pullback band, sweep recency, breakout body |
| displacement score (`crt_engine_v2.py:2183-2186`) | 3.0, 0.5, 0.5 | ATR scaling, component weights |
| `build_trade` risk stamp | 0.005, 0.015 | risk floor and cap |
| `update_trade` | 0.5 | trail fraction (SEM-017) |
| `approve_with_soft_conf` | 0.10, 0.10 | time penalty, bonus |

Catalog row: `threshold_id` (catalog-local `TH-` + 10 hex of the fingerprint hash; never an
FM/SP/SEM id), name, unit, the rule it gates (an existing id, else `NEEDS_ID`), config section and
key, active value, source `file:line` (data only, not the key), `search_range` (min, max, step or
list) with `range_status` (`UNDECLARED` until a pre-registration declares it; no grid is invented
by the scanner), `search_scale` (linear / log), and `tunable` from the §6.5 class (STRUCTURAL →
false with a reason; BEHAVIORAL → true). Tunability and range existence are separate fields.

Ratchet key = file + enclosing qualified name + AST context (parent node, operator, operand
position) + value + ordinal; a new fingerprint fails, a removed one is reported. (Answers to the
L-C lane's four calls, 2026-10-18; recorded in the wave-85 prompts file.)

Generator: an AST scan of comparison, arithmetic and call-argument literals over the decision-chain
modules, joined with `config_reachability.py` (which keys are read and used) and
`config_unit_registry.json` (units). Ratchet: a new untracked literal in a decision-chain module
fails the test.

**One rule, two numbers:** the account rule "max SL 30% of a 10% trade" is enforced only through
`backtest.risk_pct_per_trade: 0.03`; `capital_management.max_sl_fraction_of_trade: 0.3` has no
reader in `src/`. The catalog should derive one from the other, not hold both by hand.

## 7. Trade trace record

One row per trade, written by the engine, the backtest ledger, the live rail and the GPU study.

| Field | Unit | Formula / producer |
|---|---|---|
| `trade_id`, `run_id`, `instrument`, `account_id` | — | run identity; account A (10 lakh) or B (1 lakh) |
| `setup_ids` | — | sweep / displacement / retest bar ids (founding provenance) |
| `entry_raw`, `entry_fill`, `entry_semantics` | price | RETEST close; fill adds spread/slippage |
| `sl_price`, `sl_anchor` | price | stop FM (section 4) |
| `risk_distance` | price | |entry_fill − sl_price| |
| `intent`, `tp1_price`, `tp2_price`, `tp2_policy` | price | target FM family |
| `rr_tp1`, `rr_tp2` | ratio | economic RR (U4) |
| `capital_base_inr`, `trade_allocation_inr`, `risk_capital_inr` | INR | account rules |
| `lots`, `lot_step`, `contract_size` | lots | size FM; instrument spec |
| `round_trip_cost_inr` | INR | SEM-015 |
| `exit_reason`, `exit_fill`, `partial_fill` | price | TP1 partial, trail, TP2, SL, timeout |
| `pnl_gross_inr`, `pnl_net_inr`, `tax_inr`, `pnl_after_tax_inr` | INR | PnL FM |
| `r_multiple` | R | pnl_net / risk capital |
| `checks` | — | net-target, min-RR, daily-stop verdicts with reasons |

Known joins to fix: live and backtest put the stop on different candles (`live_sl_anchor`);
choosing account A or B is not wired; three RR meanings (U4).

## 8. GPU search

**Backend contract (U5).** Each kernel is a pure function over arrays:
`kernel(ohlc[T, 4], params[P, k], registered_ids) -> outcomes[P, T, side]`. One NumPy reference
implementation is the truth. The torch/CuPy backend must match it on a fixed synthetic and a fixed
real slice (tolerance declared up front). Without a GPU the same code runs on CPU.

**G1 — barrier study (vectorizes per bar).** The D01–D07 design: every bar, then FVG formation /
first revisit / rejection events; entry at signal close and at next open; horizons 7 / 8 / 14 on
calendar and trading-session clocks; barrier families ATR multiple / percentage / zone level;
outcome = gain before stop, with full time curves. Uses `multi_tp_walk` semantics (SEM-017) and the
SEM-015 cost model. This is layer L3 of the number-validation design.

**G2 — CRT threshold sweep (parallel across parameter sets).** The engine walks bars in order, so a
GPU can only run many complete engines side by side, one per threshold set from the catalog. The
per-bar state machine stays on the CPU reference; the backend batches parameter sets. Output is the
trade trace per set.

**Search discipline (both).** Pre-register the grid, the outcome and the decision rule before any
run. Keep an untouched holdout. Correct for multiple comparisons (BH-FDR, as in F-097). Report every
cell, including nulls. The prior record (F-015, F-086, F-087) says winners from a large grid are
expected by chance; a cell is evidence only after the holdout.

## 9. Waves and lanes

| Wave | Lane | Agent | Owns | Depends on |
|---|---|---|---|---|
| 1 | L-A | Claude | ontology/registry entries, config declarations, review and merge | — |
| 1 | L-B | DeepSeek | registration audit of the decision-chain inventory (section 4): each row to an id or a written distinct-quantity reason | L-A ids |
| 1 | L-C | Grok coding | threshold catalog generator + ratchet (section 6) | — |
| 1 | L-D | Codex | trade-trace record schema + writers (section 7); G1 kernel reference | L-A ids for formula fields |
| 2 | L-E | DeepSeek | whole-codebase census closure (section 5) | wave 1 merged |
| 2 | L-F | Codex | G1 GPU backend + parity; G2 batched engine runner | L-C catalog, L-D record |

## 10. Open questions — resolved 2026-10-18 (U11)

1. Expansion distance and the 1.618 extension: **new FM ids** (registered by L-A).
2. Reset retrace vs FM-096: **decided by the U8 equality proof** in the L-B audit (`EQUAL` → bind;
   otherwise a separate id).
3. Account selection: **per run, in config**.
4. G2 batch size: **set after the CPU reference is timed** (85.6); host still any GPU machine.
5. G2 instrument: **XAUUSD first**; G1 stays on the BTCUSD pool.

No design question is open. Remaining unknowns are measured, not decided: the CPU timing for G2 and
the L-B audit verdicts.

## 11. Out of scope

No production behavior change in wave 1 (byte-identical gate). No promotion, no G001 claim, no
re-enabling of `rr_fusion` or BitNet. Fixing the engine's `trade.pnl` field and wiring account
selection are behavior changes that need their own authorized turn.

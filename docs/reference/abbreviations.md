# Abbreviations & ID Prefixes

> Navigation aid only. Built 2026-11-12 by a grep census of `CLAUDE.md`, `docs/governance`,
> `configs/formulas`, `docs/memory`. **Source wins on conflict.** Entries marked *(inferred)*
> were read from usage, not from a definition, and are UNVERIFIED. Ground a specific id with
> `python scripts/governance/query_semantic_os.py --ground --kind NOUN --token <id>`.

## Core ID families

| Abbrev | Means | Lives in |
|---|---|---|
| **FM-0NN** | Formula/feature-math ID in the market ontology; stable ID with version + lifecycle (FM-010 `body_ratio`, FM-041 ATR, FM-074 `atr_absolute`, FM-090..093 sweep lifecycle) | `configs/formulas/market_ontology.yaml` |
| **UNK-0NN** | Explicit "unknown" ontology node (recorded instead of a TODO, CLAUDE.md §6.6); shares one namespace with FM and SEM | `market_ontology.yaml` (`canonical_unknowns`) |
| **SEM-0NN** | Semantic registry entry: a defined meaning or research object (SEM-011 M15 structural range, SEM-031 Sujan steelman) | `market_ontology.yaml` |
| **FAM-NN-…** | Geometry **family**: group of derivation sites computing the same math (F-049 Gate-2B; 22 families / 123 variants; ids like `FAM-01-F1-BODY`, `FAM-12-F2-RANGE`). *Verified:* `docs/governance/geometry_family_registry.json` | geometry census |
| **MKT-X0N** | Concept contract in layer `MARKET`. The letter is the concept **type**, verified by each entry's `kind` (and the type table in `SEMANTIC_OS_V2_MEANING_PLANE.md` §3): **L** = LEVEL (liquidity_level, derived_level), **Z** = ZONE (range, fvg, order_block, retest_band), **E** = EVENT (sweep, structure_break, choch, …), **C** = CONDITION (structural_trend, momentum_bias, session; some are MEASUREMENT), **P** = EPISODE / EPISODE_STAGE (crt_episode, with stage ids like `MKT-P01.SWEPT`). | `configs/formulas/concept_contracts.yaml` |
| **F-0NN** | Finding in `docs/current-findings.md` (indexed in CLAUDE.md Repository Truths Index) | |
| **CN-0NN** | Semantic OS **Concept** (CN-001 Canonical Feature Vector) | `docs/governance/semantic_os/concepts.yaml` |
| **CT-0NN** | Semantic OS **Contract** — a constraint on behaviour: inputs, outputs, guarantees, non-guarantees, tests (CT-001 vector emission, CT-008 closed semantic environment, CT-009 CRT object relations) | `.../contracts.yaml` |
| **BD-0NN** | Semantic OS **Boundary** — an architectural seam (a glob plus an invariant), not a file list (BD-001 Feature Vector Emission) | `.../boundaries.yaml` |
| **JN-0NN** | Semantic OS **Journey** (JN-001 One Candle Journey, the 7-step candle walk) | `.../journeys.yaml` |
| **TRS-0N** | Concept contract in layer `TRADING` (thesis, objective, invalidation, entry, stop, target, cost, outcome — roles and plans, never market facts) | `concept_contracts.yaml` |
| **DEX-0N** | Concept contract in layer `DECISION_EXECUTION` (signal, decision, execution_spec, execution/position lifecycle, fills; DEX-01 position_size) | `concept_contracts.yaml` |
| **GP-0N** | **Geometry Primitive** — concept contract with `layer: GEOMETRY`, `kind: PRIMITIVE` (GP-01 pierce, GP-02 beyond, GP-04 pierce_and_reject, GP-06 directional_impulse, GP-07 in_band, …). *CORRECTED: earlier guess "grounding principle" was wrong.* | `concept_contracts.yaml` |
| **SP-0NN** | **Structural Predicate** (SP-001 swept_boundary, SP-002 directional_impulse, SP-003 retest_band); meaning lives in `market_ontology.yaml` `structural_predicates`, `src/structure/predicates.py` is only the conforming implementation | `src/structure/predicates.py` |
| **SPP-0NN** | **Structural Profile** — the "founding" half of the kernel: names what box a predicate is evaluated against (SPP-001 = live CRT M15 range, SEM-011) | `configs/formulas/structure_profiles.yaml` |

Layer order (a layer may reference only its own or lower layers, I-12): **GEOMETRY (GP) → MARKET (MKT) → TRADING (TRS) → DECISION_EXECUTION (DEX)**. *Verified:* `SEMANTIC_OS_V2_MEANING_PLANE.md` §3.

## Governance and audit IDs

| Abbrev | Means |
|---|---|
| **GD-001..010** | Geometry/feature-math divergences from the F-047 ownership-lint census; append-only retirement ledger (GD-001 = live-hook `body/total_wick`) |
| **IC-0NN** | **Ambiguous — two unrelated series share this prefix** (TruthConflict-shaped naming collision, §6.2 rule 3; no winner picked). (a) **Information Class** (ERP research): IC-001 static entry-time OHLCV information (COMPLETE), IC-002 entry evolution, IC-003/003B trajectory/shape library. *Verified:* `docs/research-readiness/erp-information-class-boundary.md`. (b) **Governance cleanup items** from the three-authority surplus census / behavioral-constant trace (IC-001/002 numeric defaults in WHO, IC-007 `min_depth`, IC-008 WHO-vs-HOW drift). *CORRECTED 2026-11-12: earlier text said the repo never spells out "IC" for series (b); it does — the census JSON field is `implementation_candidate_id` (`three_authority_surplus_census.py:286`, `implementation_candidate_ledger`), so (b) = **Implementation Candidate**.* Always qualify which one. |
| **PLAN-0NN** | Planned remediation of an IC/SUR item, with a status such as IMPLEMENTED or REVISED (PLAN-001 `min_depth`, PLAN-002 F-052). *Verified:* `behavioral_constant_authority_trace-2026-07-11.md` |
| **SUR-0NN** | Surplus-census record: numeric defaults duplicated across WHO / HOW / WHAT authorities |
| **WHO-NUM-0NN** | Numeric default declared under the WHO authority (a duplicate of a HOW value) |
| **WHAT / WHO / HOW / CODE** | The four declaration authorities (frozen model, `three_authority_declaration_surplus_census-2026-07-11.md`): **WHAT** = `market_ontology.yaml` (FM identity, formulas); **WHO** = `active_models.yaml` (models, states, transitions, config *names*, no numbers); **HOW** = production JSON + `CRTConfig` (threshold values, TTLs, flags); **CODE** = `crt_engine_v2` + `features/*` (guards, enums, callables) |
| **ADJ- / DEBT- / DUP-** | Adjudication record / tracked debt item / duplicate-data record |
| **BC-N, BC-RAW** | OHLCV blocking conditions (BC-4 tick-volume residual, F-099/F-100); CX-/FC-/SEED-OHLCV = contract / failure-class / seed items of that audit |
| **MC-… / MP-…** | Sealed measurement contract / per-asset-class measurement profile |
| **mt00 / mt01** | E-MT-00 / E-MT-01 adversarial mutation-matrix probes (UNRUN / 0 of 27 built) |
| **RF-…** | Research-family registry rows |
| **CH-…** | Named change/construction records |
| **EPIC-NN / STORY-NN.N** | Backlog items |
| **SITS** | **Implementation Traceability System** — the script registry/census (`src/governance/script_census.py`; "register it the same turn", CLAUDE.md §3.1 1b) |
| **SCR-0NNN / MOD-0NNN** | Script registry id / module inventory id |
| **RR-FEAT / RR-LAB / RR-GOV** | RR-model lineage audit groups |
| **C<n>.<row>, W.<n>** | Equation-card row keys: `C7.2` = Card 7 row 2, `C8a.3` = Card 8 first table row 3, `C8d.*` / `C10.*` = rows that exist only in the target document, `W.*` = whole-walk rows. Cards 1–9 and 11 are in `docs/architecture/execution_state_equation.md` §12, Cards 0 and 10 in `target_state_equation.md`; key scheme in `tools/equation_monitor/rows.py` |
| **EQC-NN** | Equation-card registration gap (an equation that runs in code without a registry identity, or an undecided rule on a card). *Verified:* `execution_state_equation.md` §12.1 |
| **ESE-NN / ESE-GN** | Issue ids of the Execution State Equation document (§11 issue tracker) and its numbered semantic goals (§10: ESE-G0 "one authority per quantity" … ESE-G6 evidence). *Verified:* same document |
| **EQV-NN / EQ-TNN** | Equation-validation run findings, and the equation terms that `scripts/analysis/equation_validation.py` checks one row each. *Verified:* `execution_state_equation.md` §11.1 |
| **CR-NN** | Cost-reconciliation defect ledger (admission estimate vs booked money). *Verified:* `execution_state_equation.md` §13.3 |
| **FR-NNN** | Flow-review finding (EPIC-86), one regression test each in `tests/flow_review/test_fr_NNN.py` (FR-008 = the engine gate fails closed) |
| **RC-NNN / RC-Closure** | **Two uses.** `RC-001` is a reasoning-capability node in `market_ontology.yaml` (`reasoning_capabilities`). `RC-Closure` in the equation cards names the rule "a retest on the last allowed bar counts"; its expansion is *(inferred)* and UNVERIFIED |

## Trading and runtime shorthand

- **CRT** — candle-range-theory state machine: RANGE → SWEEP → DISPLACEMENT → EXPANSION → RETEST → EXECUTION → RESOLUTION, plus SHADOW_PENDING and EXPIRED.
- **G001** — goal-layer objective; "No G001" = no demonstrated improvement, so no authority.
- **TP1/TP2/TP3, SL, RR, MFE** — take-profits, stop-loss, reward:risk, max favourable excursion.
- **PF, OOS, ATR, EMA, HTF, M15/H1/H4** — profit factor, out-of-sample, average true range, moving average, higher timeframe, bar sizes.
- **PIT** — point-in-time (no lookahead). **SSOT** — single source of truth. **ERP** — **Edge Research Platform** (`docs/research-readiness/edge-research-platform-*`); the story library/harness is one part of it. *CORRECTED: earlier guess "story-library/test harness" was too narrow.*
- **MIAR** — Model Intent Authority Register. **MPA** — Measurement Provenance Architecture.
- **OHLC / OHLCV** — open, high, low, close (and volume) of a bar. **TTL** — time to live: how many bars a setup or a remembered displacement stays valid. **ROI** — return on investment. **EA** — Expert Advisor, an automated trading program (banned on the FundedNext Free Trial). **MCP** — Model Context Protocol, the connector type used to read FundedNext.
- **Equation symbols** (`O H L C`, `h`, `l`, `A`, `d`, `s`, `D_C`, `Rb`, `bP`, `G`, `Cf`, `S`, `E`, `SL`, `r`, `m1`, `K`, `F`, `τ` …) — one table, one meaning per symbol: `docs/architecture/execution_state_equation.md` §12 Notation.
- **Status tokens** — AUDITED, CLOSED, FROZEN, INERT, PROMOTE/REJECT/INSUFFICIENT, UNRUN: see the Closure & Authority Index in `CLAUDE.md`.

## Open (UNVERIFIED)

The IC prefix collision (ERP Information Class vs governance Implementation Candidate, IC-001..009) is still unresolved; rename to `CLN-` proposed and approved for census only, not yet executed.

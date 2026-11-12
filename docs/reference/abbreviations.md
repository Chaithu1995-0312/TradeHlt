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
| **MKT-X0N** | Concept contract in layer `MARKET`. Letter groups verified by `canonical_name`: **L** liquidity_level / derived_level, **Z** range / fvg / order_block, **E** sweep / structure_break / choch, **C** structural_position / structural_trend / momentum_bias, **P** crt_episode. The letter's spelled-out word is not stated in the repo; the groupings are. | `configs/formulas/concept_contracts.yaml` |
| **F-0NN** | Finding in `docs/current-findings.md` (indexed in CLAUDE.md Repository Truths Index) | |
| **CN-0NN** | Semantic OS **Concept** (CN-001 Canonical Feature Vector) | `docs/governance/semantic_os/concepts.yaml` |
| **CT-0NN** | Semantic OS **Contract** — a constraint on behaviour: inputs, outputs, guarantees, non-guarantees, tests (CT-001 vector emission, CT-008 closed semantic environment, CT-009 CRT object relations) | `.../contracts.yaml` |
| **BD-0NN** | Semantic OS **Boundary** — an architectural seam (a glob plus an invariant), not a file list (BD-001 Feature Vector Emission) | `.../boundaries.yaml` |
| **JN-0NN** | Semantic OS **Journey** (JN-001 One Candle Journey, the 7-step candle walk) | `.../journeys.yaml` |
| **DEX-0N / TRS-0N** | Concept contracts: execution (position, fill, approval) / thesis-trade layer | `concept_contracts.yaml` |
| **GP-0N** | **Geometry Primitive** — concept contract with `layer: GEOMETRY`, `kind: PRIMITIVE` (GP-01 pierce, GP-02 beyond, GP-04 pierce_and_reject, GP-06 directional_impulse, GP-07 in_band, …). *CORRECTED: earlier guess "grounding principle" was wrong.* | `concept_contracts.yaml` |
| **SP-0NN** | **Structural Predicate** (SP-001 swept_boundary, SP-002 directional_impulse, SP-003 retest_band); meaning lives in `market_ontology.yaml` `structural_predicates`, `src/structure/predicates.py` is only the conforming implementation | `src/structure/predicates.py` |
| **SPP-0NN** | **Structural Profile** — the "founding" half of the kernel: names what box a predicate is evaluated against (SPP-001 = live CRT M15 range, SEM-011) | `configs/formulas/structure_profiles.yaml` |

## Governance and audit IDs

| Abbrev | Means |
|---|---|
| **GD-001..010** | Geometry/feature-math divergences from the F-047 ownership-lint census; append-only retirement ledger (GD-001 = live-hook `body/total_wick`) |
| **IC-0NN** | Cleanup candidate from the three-authority surplus census (IC-001/002 strip numeric defaults, IC-008 WHO-vs-HOW drift, IC-007 `min_depth`). The spelled-out word is not stated in the repo. |
| **PLAN-0NN** | Planned remediation of an IC/SUR item, with a status such as IMPLEMENTED or REVISED (PLAN-001 `min_depth`, PLAN-002 F-052). *Verified:* `behavioral_constant_authority_trace-2026-07-11.md` |
| **SUR-0NN** | Surplus-census record: numeric defaults duplicated across WHO / HOW / WHAT authorities |
| **WHO-NUM-0NN** | Numeric declaration under the WHO authority (WHO = detection definition, HOW = runtime/config value) |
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

## Trading and runtime shorthand

- **CRT** — candle-range-theory state machine: RANGE → SWEEP → DISPLACEMENT → EXPANSION → RETEST → EXECUTION → RESOLUTION, plus SHADOW_PENDING and EXPIRED.
- **G001** — goal-layer objective; "No G001" = no demonstrated improvement, so no authority.
- **TP1/TP2/TP3, SL, RR, MFE** — take-profits, stop-loss, reward:risk, max favourable excursion.
- **PF, OOS, ATR, EMA, HTF, M15/H1/H4** — profit factor, out-of-sample, average true range, moving average, higher timeframe, bar sizes.
- **PIT** — point-in-time (no lookahead). **SSOT** — single source of truth. **ERP** — **Edge Research Platform** (`docs/research-readiness/edge-research-platform-*`); the story library/harness is one part of it. *CORRECTED: earlier guess "story-library/test harness" was too narrow.*
- **MIAR** — Model Intent Authority Register. **MPA** — Measurement Provenance Architecture.
- **Status tokens** — AUDITED, CLOSED, FROZEN, INERT, PROMOTE/REJECT/INSUFFICIENT, UNRUN: see the Closure & Authority Index in `CLAUDE.md`.

## Open (UNVERIFIED)

The spelled-out word behind each MKT letter (L/Z/E/C/P) and behind IC; the DEX/TRS/WHO/HOW/WHAT layer definitions were not re-read.

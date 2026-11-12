# Semantic OS v2 — Meaning Plane (Ontology v2)

> **Status:** FROZEN v2.0.0 architecture (user + architecture-review accepted 2026-10-02); v2.0.1
> clarifications in §12; slice 2 (Trading) decisions in §13. PROPOSED
> concepts stay open by design (I-18). Implementation is sliced; slice 1 = Geometry + Market.
> **Authority:** meaning authority (CLAUDE.md §6.6). Grants **no** runtime authority (§6.5).
> **Charter it extends:** [`SEMANTIC_OS_CONTRACT.md`](SEMANTIC_OS_CONTRACT.md) (system plane, advisory).
> **Machine artifacts:** [`concept_contracts.yaml`](../../configs/formulas/concept_contracts.yaml) ·
> [`representation_registry/`](../../configs/formulas/representation_registry/) ·
> [`terminal_reason_map.yaml`](../../configs/formulas/terminal_reason_map.yaml)

## 1. Purpose

Every observation, inference, decision and result has exactly one declared meaning, one identity,
one authority, and a traceable path from representation to meaning. **Code is evidence, not
authority** for meaning: where code and a concept contract disagree, the difference is recorded as a
divergence and resolved later by an authorised change — never silently, never by editing history.

## 2. Planes

| Plane | Contents | Authority |
|---|---|---|
| System (exists) | CN concepts, BD boundaries, CT behaviour contracts, journeys, file identities (`docs/governance/semantic_os/`) | Advisory |
| **Meaning (this doc)** | Market ontology → concept contracts → REP registry → implementation | Meaning authority (§6.6) |
| Evidence (exists) | Findings, MPA provenance, research family registry, JSONL claim catalog (`CC-*`) | Evidence only |
| Grounding (exists; to extend) | `query_semantic_os.py --ground`, later `--kind CONCEPT/REPRESENTATION` | Claim gate (§6.7) |

"Contract" alone means a system-plane `CT-*` contract. Meaning-plane records are **concept contracts**.

## 3. Layers and types

A layer may reference only its own or lower layers (I-12).

| Layer | Types | Must never represent |
|---|---|---|
| GEOMETRY | PRIMITIVE (GP-01…07) | Meaning |
| MARKET | LEVEL, ZONE, EVENT, CONDITION, EPISODE, EPISODE_STAGE | Roles, policy, position state |
| TRADING | THESIS, OBJECTIVE (role), INVALIDATION (role+rule), ENTRY, STOP (role), TARGET (role), COST, OUTCOME | Market facts; fills |
| DECISION / EXECUTION | SIGNAL, DECISION, EXECUTION_SPEC, EXECUTION (position lifecycle, fills) | Market meaning |
| cross-cutting | MEASUREMENT (lives in its subject's layer), REPRESENTATION, CONCEPT CONTRACT | — |

**Market rule.** Market concepts are determined by observable market and time inputs only. Data
availability, producer construction and policy decisions never masquerade as market events.

**Three role distinctions.** (1) A LEVEL is not its role: the same `h_ref` is the OBJECTIVE of a LONG
thesis and the INVALIDATION of a SHORT one (`htf_state.resolve_objective`). (2) A market event
(50% retrace) ≠ a thesis invalidation (FAILED) ≠ a position stop (displacement extreme ± buffer) —
the engine already suppresses all resets once a position is open (`crt_engine_v2.py:2874-2877`).
(3) An EPISODE_STAGE ≠ a position lifecycle state.

## 4. Geometry primitives

| Id | Name | UPPER rule (LOWER mirrors) | Equality |
|---|---|---|---|
| GP-01 | PIERCE | `high > L` | not a pierce |
| GP-02 | BEYOND | `close > L` | not beyond |
| GP-03 | REACH | `close >= L` | reached |
| GP-04 | PIERCE_AND_REJECT | `high > L and close < L` (SP-001) | close == L is neither GP-02 nor GP-04 |
| GP-05 | OVERLAP | `low <= zone_high and high >= zone_low` | edges inclusive |
| GP-06 | DIRECTIONAL_IMPULSE | SP-002 / F-074 | — |
| GP-07 | IN_BAND | **PROPOSED** as a generic primitive. OQ7 resolved signed 2026-10-16 (user decision, CH-crt-combined-constructor): the CRT retest band is MKT-Z06, ACCEPTED, = `config_layer/retest_geometry.py` | — |

Prices compare at instrument precision with no hidden epsilon; a tolerance is a declared
identity-bearing parameter. Gap bars are evaluated as given (no interpolated trade-through).

## 5. Identity contract

```
SEMANTIC        = (concept_id, kind, reference, timeframe, clock, availability_rule)
PARAMETERIZATION= identity-bearing parameter values            -> parameterization_id
SETTINGS        = config_hash / config_version                 (lineage only)
REPRESENTATION  = SEMANTIC + parameterization_id + producer_id + encoding + schema_version
INSTANCE        = SEMANTIC + parameterization_id + instance_key(anchor, side, parent)
```

| Change | Result |
|---|---|
| settings change, no identity-bearing value changes | settings lineage only |
| identity-bearing value changes (e.g. W 5→10, tie rule) — even if only one value is configured | new `parameterization_id` |
| two values coexist at runtime | two REPRESENTATION identities |
| different producer | new REPRESENTATION identity; producers are never equal (L3 §7.2) |
| different encoding / schema | new REPRESENTATION identity |

`reference` is a founding rule or an anchor object (range equilibrium ≠ 50% displacement retracement).
`parameterization_id` uses the same canonical-JSON sha256 as `crt_identity_schema.derive_constructor_id`.
This is the frozen L3 contract's own vocabulary: parameterization = identity, settings = lineage.

## 6. Concept contracts

One record per concept id in `concept_contracts.yaml`: definition, layer, kind, status, identity,
parameterization (each parameter declares `identity_bearing`; `legacy_values` only with a recorded
divergence), inputs, rule, units, lifecycle, absence, authority{evidence, sources, lineage},
divergences, version. Representations and consumers are **not** stored there: the REP registry is
the single source for representation → concept, and consumers are derived from code (I-14).

- **ACCEPTED** = contractually definable from an identified REPO source or an explicit USER_DECISION.
  It does **not** mean empirically validated, economically useful, or universal trading knowledge.
- **PROPOSED** = zero representations, zero consumers (I-18).

## 7. Representation registry

Sharded by producer under `configs/formulas/representation_registry/`. Every representation resolves
to exactly one concept id with parameterization, encoding, absence rule and schema version. Every
canonical slot / enum member appears exactly once: as a representation, an L0 raw observation, a
deprecated representation, or in a shrink-only `unmapped` ratchet.

## 8. Terminal authority

Every episode termination carries `terminal_authority ∈ {MARKET, OBSERVATION, PRODUCER, DECISION,
EXECUTION}`, a `terminal_class` and a `reason_code`, and keeps the legacy reason verbatim.
`terminal_reason_map.yaml` maps the engine's existing reason strings at read time.

Measured on the active-config XAUUSD trace (`run_20260930_163142`, 2,887 RESET events, 0 unmapped):
MARKET/EXPIRED 2,467 · MARKET/FAILED 166 · MARKET/SPENT 109 · OBSERVATION 121 · DECISION/FILTERED 20 ·
EXECUTION/POSITION_CLOSED 4. The engine's CRT series is therefore policy- and observation-shaped (I-3a).

## 9. Invariants

| # | Invariant |
|---|---|
| I-1 | An EVENT never becomes a persistent CONDITION (or the reverse) without a new identity |
| I-2 | A representation cannot redefine its concept: name, value and contract agree |
| I-3 | A decision never redefines a market observation; it may terminate an episode, recorded only as `DECISION` |
| I-3a | A series shaped by non-market terminations declares that shaping |
| I-4 | Every MEASUREMENT declares unit, normalisation basis and missing rule |
| I-5 | Historical representations are immutable; access via versioned aliases (`RECOMPUTE != RECOVER`) |
| I-6 | `available_at` ≤ the bar of any use; a fill is observable after its decision |
| I-7 | Absence is explicitly distinguishable from every valid value |
| I-8 | One concept, one predicate composition; implementations differ only by declared parameters |
| I-9 | One label, one rule — or the divergence is recorded |
| I-10 | A role never overwrites the status of its level |
| I-11 | Every tradable episode declares both thesis invalidation and position stop |
| I-12 | Layers reference only lower layers |
| I-13 | Unreachable semantics are marked, never asserted |
| I-14 | Producers and consumers are mechanically verified |
| I-15 | An outcome names its walk and cost model |
| I-16 | Clock-dependent concepts declare their clock |
| I-17 | Settings never enter semantic identity; identity-bearing value changes produce a new `parameterization_id` |
| I-18 | No canonical meaning by familiar name; PROPOSED concepts have 0 representations and 0 consumers |
| I-19 | Frozen governance contracts change only through their own amendment mechanism |

## 10. Decisions record

| Id | Decision |
|---|---|
| D-1 | `MKT-C07 break_against_momentum` = FM-083's documented meaning; `MKT-E03 choch` was PROPOSED; resolved 2026-10-16 in section 19: distinct MKT-E13/MKT-E14, combined OR |
| D-2 | I-3 as worded above (decisions may terminate, never masquerade) |
| D-3 | Parameterization vs settings (§5) |
| D-4 | L3 CRT-state identity reopens as **v2.0.0** under its own change id (new topology without EXECUTION/RESOLUTION on the market track; `episode_id`) — deferred |
| D-5 | Ontology scope v2 takes BOS/CHoCH/pivot semantics; `market_ontology.yaml:40` exclusion becomes SUPERSEDED — separate change id, deferred |
| D-6 | Artifact topology: ontology → concept contracts → REP registry → implementation |
| D-7 | I-7 as worded above |
| O-1 | No parity oracle on existing code (user, 2026-10-02): acceptance is contract compliance; existing modules are called, never edited, by the meaning-plane package |
| O-4 | TTL expiry → PRODUCER |
| O-5 | Claude authors registries, this spec and the handoff brief; coding LLMs implement; Claude reviews against contracts (user, 2026-10-02; CLAUDE.md §13.8 update pending user decision) |

## 11. Deferred / PROPOSED

~~`MKT-E03 choch`~~ (resolved in section 19) · `MKT-C02 structural_trend` · `GP-07 in_band` / `MKT-Z06 retest_band` (OQ7) · zone
state FILLED · `MKT-E02` consumption `once_per_level` · parent-track C1/C2/C3 stage mapping · M15
objective and objective-based targets · ~~Trading and Decision/Execution concept contracts~~ (done: slice 2 §13, slice 3 §14) ·
grounding `--kind CONCEPT/REPRESENTATION` · L3 v2.0.0 · ontology scope v2.

## 12. Amendments

Clarifications only (v2.0.1, 2026-10-02, from the slice-1 independent audit). They state what the
frozen text left implicit; no concept, invariant or decision above changes meaning (I-19).

| Id | Section | Clarification |
|---|---|---|
| A-1 | §5 | For MKT-P01 the `instance_key` is (anchor = bar of the first stage after AWAITING_SWEEP, side = none, parent = `run_id`). This is the "run_id + first non-AWAITING bar" key of the slice-1 brief, expressed in §5 terms. |
| A-2 | §6 | Optional record fields, not validated in slice 1: `lifecycle.proposed_states` (states named but PROPOSED, never emitted), `lifecycle.entry_events` / `exit_events` (stage records; tokens may name a concept id or a lifecycle step such as `founding` or `termination`), `parameterization.<p>.applies_to` (the founding values a parameter applies to), `parameterization.<p>.default_ref` (the config key that usually supplies the value — documentation only; a missing identity-bearing value is still an error, never a default). |
| A-3 | §6 | A parameter `domain` written `CONCEPT.param` takes its domain from that concept's parameter. |
| A-4 | §5, §7 | A REP parameter value written `section.key` binds the parameter to settings. It is valid only if the key resolves in the active config to an in-domain value; each resolved value is its own parameterization (I-17). |
| A-5 | §8 | `terminal_reason_map.yaml` declares both the authority and the class vocabulary; at equal match length an `exact` entry beats a `prefix` entry. |
| A-6 | §6, §11 | Consumer derivation (I-14, and I-18's "0 consumers") has no slice-1 mechanism; it arrives with grounding `--kind CONCEPT/REPRESENTATION`. Slice 1 enforces only "0 representations". |
| A-7 | §6 | Optional `aliases` list on a concept record: earlier canonical names kept for history (MKT-E09 `retest_entry` → `retest_touch`). An alias is never a second concept. |
| A-8 | §6 | Optional `roles` mapping on a THESIS record names the concepts it binds (I-11). Optional `decide_in` + `decision` on a divergence name a deferred decision and the slice that must settle it. |
| A-9 | §13 | Slice-2 review (2026-10-02). A role's availability is separate from its firing's: TRS-03 is knowable on the MKT-E04 bar, MKT-E10 on the breach bar. One displacement move, from the sweep reference price to the MKT-E04 close, serves both invalidation and extension (user); the engine's body-based inclusive retrace is a TRS-03 divergence. A component cost depends on the walk's actual exit, so it is available on the exit bar. A net outcome's identity names `cost_source`. `forward_walk_oco` leaves the TRS-08 walk domain (user). TRS-06 cites `ExecutionEngine._derive_trade_intent`, not `CRTEngine`. |

## 13. Slice 2 — Trading layer (user decisions 2026-10-02)

Concept contracts TRS-01…08 (thesis, objective, invalidation, entry, stop, target, cost, outcome).

| Id | Decision |
|---|---|
| D2-1 | A thesis is born on the MKT-E04 displacement bar, not on the sweep. A sweep without displacement is an episode, not a failed thesis. |
| D2-2 | Invalidation (ends the thesis) and stop (ends the position) are separate and both required (I-11). Whether an invalidation while the position is open closes the position is **deferred to slice 3** as a recorded divergence with `decide_in: slice_3`; the validator fails once slice-3 records exist and it is still open. **Settled in slice 3 (D3-1).** |
| D2-3 | Objectives and targets are roles (I-10). `fixed_r` targets are plan-derived (Trading layer); `structural_tp2` places a TARGET role on a MKT-L01 level. Multipliers are in R. |
| D2-4 | TRS-04 contract value is `resting_order`; `approval_bar_legacy` is a legacy value with an I-6 divergence (F-110). |
| D2-5 | An outcome's identity carries its walk, its basis (gross / net) and, for net, its cost model (I-15). |
| D2-6 | The exit schedule (partial fractions, stop management after TP1), fills, position lifecycle and approval are Decision/Execution — slice 3. |
| D2-7 | Trade intent (`liq_sweep`, `pullback`, `breakout`, `reversal`) is an identity-bearing parameter of TRS-06 target 1, not a concept. |
| D2-8 | Slice 2 is implemented by Grok and reviewed by Claude; no separate audit (user). |

Amendment A-11 (§13, user decision 2026-11-10): TRS-04 `entry_semantics` gains a second contract
value, `displacement_close`: the plan is decided and filled at the close of the MKT-E04 bar on which
the thesis is born (D2-1). Reason: the retest entry occurs about once a month on XAUUSD M15, too
rarely to measure. It is a research replay only (`research.state_entry.thesis_entry`, representation
shard `research_thesis_entry`); the engine's `setup.entry_semantics` values are unchanged and no
engine or live entry uses it. D2-4 stands for the engine. No economic claim.

Amendment A-12 (§13, user decision 2026-11-11): TRS-04 `approval_bar_close` moves from a legacy
value to a contract value. The plan is decided and filled at the close of the approving bar and
exits are walked from the next bar, so I-6 holds. It is the active config's entry since 2026-10-23
(F-124) and every current measurement uses it; `resting_order` stays a contract value. This
refines D2-4, which predates the confirmation-close entry. `approval_bar_legacy` stays legacy (F-110).

## 14. Slice 3 — Decision/Execution layer (user decisions 2026-10-02)

Concept contracts DEX-01…09: position_size, portfolio_admission, fill, approval, position,
exit_schedule, exit_rule, carry, position_result. Order of one position: plan → size → admission →
fill → approval (before the fill under `approval_bar_legacy`, after it under `resting_order`) →
position under its schedule and rules → carry → result.

| Id | Decision |
|---|---|
| D3-1 | **D2-2 settled as a policy, not a rule.** DEX-07 `on_invalidation ∈ {hold, close_on_invalidation, close_on_origin}` is identity-bearing. The TRS-03 invalidation is always recorded on the thesis, whatever the value. The active engine is `close_on_origin` (SEM-021, `after_resting_fills`). No value carries an economic claim. The TRS-03 divergence now reads `decided_in: slice_3`. |
| D3-2 | Scope: the core seven concepts plus overnight carry (DEX-08) and portfolio admission (DEX-02). |
| D3-3 | A night is a broker-server rollover: each later broker date with bars, up to the exit bar's date. The triple-swap weekday comes from the swap calibration; if swap or that weekday is unmeasured and a night is crossed, carry is None, never 0. |
| D3-4 | A plan over a portfolio cap is FILTERED (`portfolio_cap`), never trimmed. A filter or a position close ends only that plan or position; the thesis keeps its own lifecycle. |
| D3-5 | Caps: `max_concurrent_positions` and `max_open_risk` (a fraction of equity). One thesis may found several positions, and they may overlap. |
| D3-6 | Risk is a fraction everywhere in the contract; percent-valued settings are recorded divergences (F-111). `PortfolioAllocator` is not called: it trims risk and sizes from confidence, a different meaning (recorded on DEX-02). |
| D3-7 | DEX-09 `walk ∈ {bar_replay, broker_fills}` keeps backtest and live results apart (F-010, F-103). A `bar_replay` result under `hold` with no TTL must equal `multi_tp_walk` with the same exit schedule. |
| D3-8 | Slice 3 is implemented by Claude, by user decision (2026-10-02, "You implement"), as a one-slice exception to O-5 like slice 1's fixes. Same brief, same rules. |

Amendment A-10 (§6): an optional `decided_in` + `resolution` on a divergence records a settled
deferral; only `decide_in` counts as open (V-16).

## 15. Grounding the meaning plane (user decisions 2026-10-02)

Before 2026-10-02 no v2 concept or representation was groundable (`--kind NOUN --token sweep` and
`--token MKT-E01` both UNKNOWN). Grounding (CLAUDE.md §6.7, `governance.semantic_grounding`) gains
two claim kinds and two relations. It reads the v2 registries through `semantics.registry`
loaders (one parser, I-8) and grants no runtime authority.

| Claim | Token | GROUNDED payload | Other outcomes |
|---|---|---|---|
| `CONCEPT` | concept id (incl. stage ids such as `MKT-P01.SWEPT`), `canonical_name`, or alias (A-7); names case-insensitive, ids exact | id, name, layer, kind, status, definition, rule, parameters, inputs, divergences (surface + disposition), its representations, its derived consumers | no match → UNKNOWN; a name/alias matching two concepts → AMBIGUOUS |
| `REPRESENTATION` | `producer:key` (e.g. `crt_engine:Trade.pnl`) or a bare key that is unique across shards | concept id, parameterization, encoding, absence, `divergence_ref`, producer, schema version | unmapped key → UNKNOWN with the recorded reason; deprecated key → **REFUSED** (I-13: marked dead, never asserted); a bare key in two shards → AMBIGUOUS |
| `RELATIONSHIP represents` | source = a representation token, target = a concept id | GROUNDED iff the representation's `concept_id` is the target | otherwise UNKNOWN |
| `RELATIONSHIP input_of` | source, target = concept ids | GROUNDED iff source is in the target's `inputs` | otherwise UNKNOWN |

| Id | Decision |
|---|---|
| G-1 | A PROPOSED concept is GROUNDED as a named concept; the payload carries `status: PROPOSED` and a caveat that its rule is not accepted and nothing may bind to it. Asserting its rule as fact is the error, not naming it. |
| G-2 | Unmapped → UNKNOWN (no meaning yet, reason quoted); deprecated → REFUSED. |
| G-3 | `NOUN` stays the v1 Semantic OS vocabulary and never falls through to v2: a v2 claim uses `--kind CONCEPT` / `REPRESENTATION`. No silent cross-match between the two vocabularies. |
| G-4 | Consumers (I-14) are derived mechanically, evidence class HEURISTIC: modules under `src/` (outside `src/semantics/`) whose AST reads a representation's symbol — `Class.attr` keys by attribute name, enum members by `Enum.MEMBER`, feature slots by string constant. A homonym can produce a false consumer, so it never grants PROVEN. |
| G-5 | I-18's consumer half (A-6) becomes checkable: V-19 — no PROPOSED concept id appears as a string constant anywhere in `src/semantics/`. |
| G-6 | CLAUDE.md §6.7 gains the two command lines; the agent tool `truth.ground_claim` lists the two kinds. |

## 16. Integration run 1 → normalisations (user decisions 2026-10-03)

The first Semantic OS integration run (`scripts/governance/semantic_os_integration.py` on the one-month
XAUUSD slice, `results/semantic_os_integration/20261002T192245Z`) observed the real backtest bar by bar
(replay gate PASS, 279/279 events) and left 3 UNEXPLAINED rows in 2 defect classes, neither found by the
earlier manual reviews. Both are settled here as **semantic normalisations, not trading claims**.

| Id | Decision |
|---|---|
| R1-A | **One displacement reference price.** MKT-E01 carries `sweep_extreme` (the sweep bar's high when the UPPER level is swept, low when the LOWER is). It is the only definition: MKT-E04 (GP-06 sweep price), TRS-03 (retracement move start) and MKT-E11 (extension move start) consume it. Before this, MKT-E04 said "sweep extreme" while the TRS-03/MKT-E11 implementation used the swept level. The engine already uses the wick (`crt_engine_v2.py:2913`). Second-order fix: the TRS-03 divergence had misnamed the engine's extension origin as "sweep level"; it is CORRECTED, not deleted. PROVISIONAL until re-verified by run 2. |
| R1-B | **A clock rollover is context, not a termination, once the episode is EXTENDED.** MKT-E12 expires a thesis only while its episode is at MKT-P01.DISPLACED (`trading.thesis.mark_expired(..., extended_at=)`). From EXTENDED on the thesis ends by TRS-03, MKT-E11, or the expansion TTL (PRODUCER, O-4), and the invalidation and extension still apply after the flip. The engine stops evaluating them after the flip (`crt_engine_v2.py:2882-2891`): that difference is a RECORDED divergence on TRS-03 and MKT-E11. PROVISIONAL until re-verified by run 2. |
| R1-C | C5/C6 (trade plan, position) run on a deterministic **trade-exercising** real slice, not the full corpus by default. |
| R1-D | The integration run never reports P&L, PF, win rate, expectancy or strategy quality. |

**R1-C result (2026-10-03).** Selected from engine output only (`results/semantic_os_integration/r1c_scan/selection.json`):
the full corpus has 3 engine trades, all LONG; the window 2024-11-13 20:00 → 2025-02-25 16:30 (6,559 bars,
`XAUUSD_W2024-11-13-to-2025-02-25-r11536.csv`) reproduces CRT-0002 STOPPED and CRT-0003 TP1→TP2 exactly. SHORT and
`TP1_BE_STOP` do not occur in the corpus and stay covered by synthetic tests only. A slice must start on the
count-HTF grid (MKT-E12 divergence recorded). Integration run `20261002T205937Z` on it: replay gate PASS (1,114
events), 0 unexplained disagreements among the claims exercised, C5/C6 decided on both trades (entry, stop,
targets, exit reason and bar all AGREE; entry bar EXPECTED per the recorded `approval_bar_legacy` divergence).
R1-A and R1-B therefore survive semantic conformance testing on two corpora. That is not a trading truth, and they
stay PROVISIONAL until the user promotes them.


## 17. BTC exploratory research quantities (user decisions 2026-10-15)

| Id | Decision |
|---|---|
| BTC-R1 | SEM-039 / MKT-C08 define causal trailing price-change moments: 256 changes from 257 preceding closes, signal excluded, sample variance ddof=1. Undefined inputs remain absent. |
| BTC-R2 | SEM-040 / MKT-C09 declare the proposed volatility power law. H estimation and population/completeness rules are unspecified, so MKT-C09 stays PROPOSED and no representation or consumer may bind it. |
| BTC-R3 | SEM-041 / TRS-09 define the diagnostic eventual continuous-path Brownian barrier null, with the exact zero-drift limit. Gross only; no measured BTC cost assumption. |
| BTC-R4 | The empirical gap-aware walk stops at split boundaries. Censored outcomes are not zero and are not dropped to establish a null-adjusted edge. TRS-09 claim_mode permits diagnostic_only, never an edge claim. |
| BTC-R5 | Registration is declaration-only: no numerical producer exists, so there is no code item to map or append to an unmapped ratchet. Future producers require mappings, stable numerical evaluation, parity and causal tests before computation. |

The registered experiment definition is `docs/research/btc_mtf_rr_exploratory_definition_v2.json`,
a source-hash-bound copy of the reviewed data-folder definition. It is not a run result.
No production config or frozen feature formula changes. No empirical validation, promotion or G001 authority.


## 18. BTC numerical foundation (2026-10-15)

SEM-039 and SEM-041 are implemented in canonical derived_math, dispatched through compute_research,
and mapped by research_number_validation. The wrapper carries concept, parameterization and input
availability identities. SEM-040 / MKT-C09 remain PROPOSED and unbound. The eventual null is gross
and diagnostic-only: it does not certify a split-censored, gap-aware empirical edge.
Numerical conformance does not advance the nodes to market VALIDATED or grant production authority.


## 19. Distinct structural CHoCH identities (user decision 2026-10-16)

| Identity | Accepted meaning |
|---|---|
| MKT-E13 choch_previous_break | Current MKT-E02 event opposite the latest strictly earlier event in the same identity context. |
| MKT-E14 choch_swing_sequence | Current MKT-E02 event against strict HH/HL or LH/LL established by the last two confirmed pivots of each side available at t-1. |
| MKT-E03 choch (version 2) | OR of E13 and E14 for the same structure-break event; one output event, with previous_break / swing_sequence / both provenance. |

The human chose both variants as distinct identities and explicitly selected **either (OR)**.
The earlier MKT-E03 proposal is resolved in place; neither variant aliases the other.
The existing accepted onset MKT-E02 supplies the current break; repeated structural-position
bars are not new events. Compare previous events before updating their history. Sequence
comparisons inherit structure_sequence's strict pivot-price comparisons, use confirmed
MKT-L01 founding and freeze the t-1 snapshot, so same-bar confirmations cannot rewrite history.
Equal highs/lows or mixed comparisons establish neither an up nor a down sequence.

Absent current break means no event. Missing required history means UNDEFINED eligibility,
not a negative observation. A known positive branch makes OR true even if the other is
UNDEFINED; otherwise an unknown branch keeps combined eligibility UNDEFINED. Retain both
branch statuses and matching trigger IDs. Both variants use the same current break direction;
do not sum +1/+1 into +2. No cross-timeframe or cross-founding OR.

Declaration-only: these three concepts currently have no numerical producer or representation.
No FM ID or vector slot is invented to stand in for an unimplemented event detector. FM-083
remains MKT-C07 break_against_momentum; its callable and live routing are unchanged.
Future implementation must map its producer, preserve missing-history status, use canonical
MKT-E02 / MKT-L01 authorities, and validate event timing and OR cases before runtime integration.


## 20. CRT execution-display mapping boundaries (user decision 2026-10-17)

Change: `CH-crt-b6d-execution-mapping`. The user authorized resolution after the
conditional legacy-display mapping was discussed. This is a representation amendment,
not the deferred D-4 topology change. The engine's twelve-state graph, transitions,
pricing, fill/exit services and historical events remain unchanged. DEX-05 is refined
in place to record version 2; its accepted definition, rule, inputs and OPEN / PARTIAL /
CLOSED lifecycle are unchanged. No concept, feature slot, FM ID or new parameter is minted.

| Decision | Boundary |
|---|---|
| CRT-MAP-1 | `crt_engine:CRTState.EXECUTION` and `crt_engine:CRTState.RESOLUTION` are conditional legacy display representations of accepted DEX-05 (DECISION_EXECUTION). They are never MKT-P01 episode stages. Parameterization is empty, as for Trade.status; no new identity-bearing setting is introduced. |
| CRT-MAP-2 | Actual same-position fill/status evidence establishes a lifecycle: filled OPEN means OPEN; TP1 means PARTIAL; a terminal status with filled-position/close evidence means CLOSED. A PENDING plan, bare enum label, ambiguous join, missing fill or unknown status does not establish a position instance. Availability is no earlier than the relevant fill/update bar and its actual evidence; never promote the earlier same-bar approval transition to a fill. |
| CRT-MAP-3 | RESOLUTION is not equivalent to CLOSED. The current engine visits RESOLUTION and resets to RANGE after TP1 while the runner remains live. A final runner close can occur after that RANGE reset. A resting order can be OPEN in RETEST before soft confirmation. Presence and absence of these labels therefore cannot establish position presence, lifecycle or complete closure on their own. |
| CRT-MAP-4 | Legacy `Post-resolution reset` / POST_RESOLUTION classification and event reason strings are preserved as recorded producer/episode evidence. They do not independently prove DEX-05 POSITION_CLOSED; TP1 is a counterexample. STOPPED also needs prior-partial history to distinguish STOP from TRAIL_STOP; do not invent exit reasons from one status. |
| CRT-MAP-5 | `Trade.closed_at` is a timestamp only when actually stamped. The scalar engine exit services do not stamp it, so terminal status can coexist with None. Missing closed_at proves neither OPEN nor the absence of a close; no timestamp is backfilled. This producer divergence is recorded on DEX-05 and its field representation. |
| CRT-MAP-6 | Enum-only `project_events` PositionMark objects continue to carry concept_id=None: those raw markers lack same-position fill/status context and make no position-instance assertion. Registry grounding identifies the conditional display representation; it does not upgrade raw marker evidence. Contextual instance projection and market/position topology separation remain separate consumer/runtime work. |
| CRT-MAP-7 | Only GAP-COMPOSED-003 (missing execution-state registry mapping) is closed. Its former entry and the DEX-05 v1 record are preserved in the B6d completion audit. The four other required gaps and runtime_eligible=false remain. Old revision-2 documents that retain the historical gap still validate; declaration schema/revision, constructor IDs and past records are unchanged. |

Source evidence is the engine's approval/build/open ordering, its TP1 update followed
by `try_execution_to_resolution` and `reset_to_range`, and its resting-fill path.
Executable counterexamples live in `tests/governance/test_crt_position_mapping.py`;
closed-gap compatibility and remaining-gap enforcement are in
`tests/test_crt_composed_identity.py`. The meaning gate must validate and ground both
representations before mapping closure is claimed. No market-corpus study is required
or run for these synthetic contract-boundary cases. This grants no production authority.

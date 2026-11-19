# CLAUDE.md — Master Context File

> **This is the file Claude reads first in every session.**
> It is the project **bootloader** (navigation + operating rules), **not** the complete documentation.
> It links conventions, schemas, findings, and companion docs into one operating manual.

---

## 0. Architecture Memory Policy (bootloader rule)

> **Full policy:** [`docs/memory/ARCHITECTURE_MEMORY_POLICY.md`](docs/memory/ARCHITECTURE_MEMORY_POLICY.md)  
> **Index:** [`docs/memory/README.md`](docs/memory/README.md)

**Navigation:** `CLAUDE.md` → matching companion-memory section → owning contract and source.
**Authority:** code and active configuration establish **current behavior**; approved contracts,
ontology and user requirements establish **intended meaning**. A mismatch is a `TruthConflict`,
not permission to rewrite either authority. Navigation order does not rank semantic authority.

**On every task:** identify the subsystem and missing context. Load only the matching memory section when needed; follow relevant reading-order entries into affected source. Reuse fresh context already loaded; do not cascade through every link.

**Context budget — mandatory core, conditional detail.** Read this bootloader; use the tables
below to select the relevant companion sections and source symbols. A link is a lookup, not
an instruction to read its entire file or every linked document. Expand only for an affected
dependency, unresolved question, or required gate. This selection rule replaces blanket
companion-file loading; it does not waive evidence, scope, authority, or completion obligations.

### Task lookup fields (trigger → load → required outcome)

| Trigger / question | Load on demand | Required outcome / exit condition |
|---|---|---|
| Begin / resume / status | Active task plan or HTML artifact; relevant recent session-log entries; §7 / §12 | Recover goal, acceptance criteria, current evidence, pending actions and next step; do not load the whole history. |
| Change repository files | §3.3b; `docs/governance/REPOSITORY_CONSTRUCTION_PROTOCOL.md`; matching class in `docs/governance/change_contracts.json` | Declare impact and run required completion checks. |
| Add / redefine abbreviation or concept | `docs/reference/abbreviations.md`; owning `docs/topics/` document; §6.4 / §6.6 when market meaning applies | Register expansion, definition, owner and source links; create the respective owning explanation if absent. Mark unresolved meanings UNKNOWN; do not invent expansions. |
| Change equation / calculation | Owning formula/concept registry and canonical implementation; affected equation document (including `docs/architecture/execution_state_equation.md` or `docs/architecture/target_state_equation.md` when applicable); §6.2–§6.4 | Synchronize formula, symbols, units, thresholds, boundary conditions and calculation order in the same change; record reason, affected consumers and validation evidence. |
| Runtime / configuration / backtest | Matching subsystem memory; §4.0; `configs/production/ACTIVE_VERSION`, its selected configuration and relevant schema | Establish current branch/version before reasoning; never infer the active version from a historical filename. |
| Model identity / scoring / lifecycle | Matching model entries in `active_models.yaml`; §6.5 / §6.8 as relevant | Separate intent, implementation, evidence and production authority. |
| Validate / review | Owning contract; relevant sections of `docs/reference/testing.md`; §1.5 / §6.8 | Run required scoped checks; report failures, stale evidence and unverified claims explicitly. |
| Create / update / close task artifact | §7.5; existing task HTML and `HtmlArtifacts/system_flow_atlas.html` artifact library | Publish a linked HTML status artifact with design, action items, evidence, remaining work and next steps. |
| Multi-model handoff | §13; relevant protocol section, active queue entry and handoff | Load only for coordination tasks; preserve handoff and authority requirements. |

**Always enforce:** user scope and authority; verified claims; documentation-impact decisions;
one living HTML artifact per task and publication in the HTML artifact index (§7.5). Detailed
procedures are conditional, but these obligations are not. Explicit discussion-only / no-write
instructions defer persistence and publication until writing is authorized.

| Task domain | Load first |
|---|---|
| Agent / modes / tools | [`docs/memory/agent-memory.md`](docs/memory/agent-memory.md) |
| Runtime / backtest / live | [`docs/memory/runtime-memory.md`](docs/memory/runtime-memory.md) |
| Features / schema / pipeline | [`docs/memory/feature-memory.md`](docs/memory/feature-memory.md) |
| Engines / scoring | [`docs/memory/engine-memory.md`](docs/memory/engine-memory.md) |
| Governance / promotion | [`docs/memory/governance-memory.md`](docs/memory/governance-memory.md) |
| Cross-cutting architecture | [`docs/memory/architecture-memory.md`](docs/memory/architecture-memory.md) |
| Trading meaning / concepts / semantic grounding | [`docs/memory/semantic-os-memory.md`](docs/memory/semantic-os-memory.md) |

**Do not** paste large architectural dumps into this file. Update the **affected** memory doc when architecture changes; change this section only if the memory hierarchy or task lookup routing changes.

---

## 1. Project Summary

**Tradelatest** is a Python >=3.10 quantitative trading system that ingests M15 OHLCV candles, scores each bar through four independent engines (CRT, Gaussian, Zone Gate, RR), fuses the scores under a weighted-completeness gate, plans entry/SL/TP via `ExecutionPlannerV1_2`, and approves the final position through `UltronRiskGate`. Governance sits on top: no config reaches production without an approved `ValidationReport` from `ConfigValidator.validate()`, SHA-256 hashing, and an append-only `promotion_log.jsonl` audit trail. An AI automation agent (REPL, BitNet 3B, deterministic `PLAN_REGISTRY`), an expansion engine for bounded parameter search, and a stdlib HTTP control plane complete the system. Everything is file-backed — **no database, no message broker, no cloud deps**.

---

## 1.1 Evidence & Verification Discipline (non-optional)

> The operational half of §6.2 / §6.7. That doctrine says *what* must be grounded; this says
> *when* — before the sentence leaves your mouth, not after the user challenges it.

- Every factual claim about this repo — file counts, corpus sizes, who wrote a change, which
  config was used, whether an artifact exists — **MUST be verified at source** (grep / read /
  run) **before it is stated**. Never report from memory, from a prior session's summary, or
  from another model's analysis (§6.8: external bug claims are hypotheses until reproduced).
- When a prior finding, status doc, or generated summary contradicts what you observe, treat
  the artifact as **STALE** and re-verify from primary sources before building on it. Do not
  silently pick a winner — that is a §6.2 rule 3 `TruthConflict`.
- If a claim cannot be verified, say **`UNVERIFIED`** explicitly rather than asserting it.
  `UNKNOWN` is preferred to invention (§6.6).

---

## 1.2 Scope Control (non-optional)

- Do exactly what was asked and nothing adjacent. Do **not** start documentation / `CLAUDE.md`
  edits, design docs, or "while I'm here" refactors unless explicitly requested. Report the
  adjacent problem; let the user decide whether it is in scope.
- Before spawning parallel Explore / Task agents, state the expected token cost and ask, unless
  the task is unambiguously a broad codebase census. **Prefer targeted grep first** — a lookup
  with a concrete symbol or filename is a grep job, not an agent fleet.

---

## 1.5 Environment & Commands

Use `venv/Scripts/python.exe`, not `.venv` or bare Python. Before measurements: inspect
working-tree/stash state, identify interpreter, dataset path and row count. Never compare
recorded findings against changed source without reporting the mismatch. Run scoped required
checks; the full pytest suite has known failures and is diagnostic, not the completion gate.
Do not run owner-gated economic/live tests by default. Load the command and gate details before
testing, configuration work, measurement, commits or environment troubleshooting.

**Load when this domain applies:** [Detailed §1.5](docs/reference/claude-operating-details.md#section-1-5).

---

## 1.6 File Writing

Use structured Write/Edit/apply_patch tools for repository edits. Avoid bash heredocs and
sed-based governed-document editing. Preserve encoding and surrounding style.

**Load when this domain applies:** [Detailed §1.6](docs/reference/claude-operating-details.md#section-1-6).

---

## 2. Companion Documentation (read these when the task touches their domain)

Companion links are conditional navigation. Use §0, the matching subsystem-memory index,
or `docs/knowledge-map.md` to find the owner; read only the relevant section. The detailed
directory below describes architecture, conventions, schemas, testing, governance, concepts,
model registry, machine-readable sources and session history. Never load the whole directory's
targets. `active_models.yaml` is conditional on model tasks.

**Load when this domain applies:** [Detailed §2](docs/reference/claude-operating-details.md#section-2).

---

## 3. How to Work With This Codebase

All modifications follow §3.3b. Load the matching feature/config/command pattern before
implementation; use canonical implementations and register new quantities before use.

### 3.3b Construction Protocol (non-optional)
Load [Repository Construction Protocol](docs/governance/REPOSITORY_CONSTRUCTION_PROTOCOL.md)
and the matching class in `docs/governance/change_contracts.json`; validate an impact manifest
before implementation and completion afterwards. Blocking UNKNOWN stops the change. No local
formula copies; no COMPLETE with failing, skipped or stale required checks.

### 3.4 Source lookups before making changes
Read owning symbols and affected callers only. Load architecture §3 for cross-layer flow,
`engine_runner.py` for orchestration, `config_validator.py` for validation and
`promotion_manager.py` for promotion only when affected. Resolve the active configuration via
§4.0. Resume from the active artifact/plan and relevant log entries, not the full history.

### 3.5 Walk & time-to-target lookup
For post-entry bar walks, stop/target hits, R, excursions or time-to-target, load the detailed
§3.5 function table before coding. Use canonical walkers; never create a duplicate bar loop.
OHLC yields a touch-time window, not an exact intrabar timestamp.

**Load when this domain applies:** [Detailed §3](docs/reference/claude-operating-details.md#section-3).

---

## 4. Current Known Constraints & Limitations

### 4.0 Active Version Resolution — ORIENT_RUNTIME
Before runtime/config planning, backtest, promotion or forensic reasoning: read
`configs/production/ACTIVE_VERSION`, load its selected configuration via `get_prod_config()`,
verify relevant keys against the physical schema, and record the version. Schema/version
mismatch stops execution; history and model memory never override the active pointer.

No lookahead. Preserve engine completeness, schema identities, legal state transitions and
fallback contracts. Control plane remains localhost-only. Do not introduce a mutable database
or ORM; the read-only DuckDB exception is conditional analysis over file-backed records.
Never open/read/print/search `.env` or expose secrets. Load detailed constraints when the task
affects runtime, schema, storage, integrations or configuration.

**Load when this domain applies:** [Detailed §4](docs/reference/claude-operating-details.md#section-4).

---

## 5. Preferred Response Style (when helping with this codebase)

Use existing patterns, surgical diffs and concrete source references. Flag conflicts,
explain why briefly, and report verified results, limitations and next steps.

**Load when this domain applies:** [Detailed §5](docs/reference/claude-operating-details.md#section-5).

---

## 6. Persistent Logging Mandate (non-optional)

Persist the exact SESSION LOG ENTRY for each response, except when the user explicitly
requests no writes/discussion only. Code/config/research work goes to `assistant_project.md`;
workflow-only coordination goes to `llm_project_assistant.md`. For mixed work, log the primary
dimension with a cross-link; do not duplicate full entries. Show the same entry in the response.
Load §7.4's detailed template when writing the entry; read only relevant history when resuming.

**Load when this domain applies:** [Detailed §6](docs/reference/claude-operating-details.md#section-6).

---

## 6.1 Intelligence Compounding Doctrine (non-optional)

Preserve user intent, economic purpose and durable belief changes, not just tool outputs.
Interpret consequential results against the user's goal, record what was learned and what to
stop/continue, and save durable conclusions in their owning records. Details:
[Intelligence Compounding](docs/architecture/intelligence-compounding.md).

**Load when this domain applies:** [Detailed §6.1](docs/reference/claude-operating-details.md#section-6-1).

---

## 6.2 Repository Truth Maintenance Doctrine (non-optional)

Existing-doc-first; minimize duplication. Classify ALIGNED / DOC_DRIFT / CODE_DRIFT /
AMBIGUOUS; unresolved authority conflicts become TruthConflict, never silent edits. Preserve
history with supersession/correction markers. Synchronize code, docs, findings, topics and
citations. Conclusions belong in `docs/current-findings.md`; history in `docs/analysis/`.
Findings require tracked evidence, confidence and reversal history; validated/overturned
conclusions update the finding in the same turn. Correct recorded false claims at source,
not only in chat. Load the detailed seven rules and E-001 pre-registration checklist before
registering/reversing findings. Repository Truths Index: `docs/current-findings.md`.

### Documentation Drift Protocol (non-optional)
**The invariant:** *every code / config / runtime-truth change triggers a documentation-truth
decision.* Reporting a discrepancy is necessary but **not sufficient** — a turn that finds drift is
**incomplete** until the doc decision is made and recorded. Run the 5 steps: **classify** (rule 2) →
**present impact** (believed vs true, artifacts affected, whether a conclusion downgrades — rule 3
`TruthConflict` shape) → **gate** → **synchronize** all affected artifacts (rule 6 + §6.3 + §6.4 +
Findings Mandate) → **audit-trail entry** (rule 4 + E-001 "fix the SOURCE, not just chat").
**Gate calibration:** *auto-fix* unambiguous `DOC_DRIFT`/`CODE_DRIFT` that changes no registered
conclusion (stale path, scope sentence); **require user approval** only for `AMBIGUOUS`/split-brain,
for any change that **downgrades/reverses a finding**, or for edits to an active config /
`ACTIVE_VERSION`. **Completion criterion:** a task touching governed code/config/runtime is not done
until doc-impact is assessed + gated updates approved + an audit entry recorded (extends the §7.4
SESSION LOG close). Full process + audit-trail format + the F-038 worked example:
[`docs/governance/DOCUMENTATION_DRIFT_PROTOCOL.md`](docs/governance/DOCUMENTATION_DRIFT_PROTOCOL.md).
Grants no new authority.

### Closure & Authority Index (thin, always-loaded)

> **Machine-readable registry (authoritative for index shape + status tokens):**
> [`docs/governance/closure_authority_index.json`](docs/governance/closure_authority_index.json)
> — enforced by `tests/test_closure_authority_index.py`. Detailed proof stays in each surface's
> authoritative artifact; this index is navigation only.

**Invariant:** `CLOSURE IS BOUNDARY-SCOPED AND NON-TRANSITIVE.`

A CLOSED upstream subsystem does **not** make a downstream join, query surface, model, artifact,
or decision path CLOSED. Only the named authoritative closure artifact establishes closure for
the declared boundary.

**Distinctions (non-optional):**
`AUDITED != CLOSED` · `LINEAGE CLOSED != ECONOMICALLY VALIDATED` · `UPSTREAM CLOSED != DOWNSTREAM CLOSED` · `RECOMPUTE != RECOVER`

**Reopen policy (CLOSED surfaces only):** reopen only when (1) governed code/config/artifact
dependencies inside the declared boundary change; (2) a closure invariant or mechanical check
fails; (3) new contradictory evidence invalidates the closure claim; or (4) the authoritative
closure artifact defines an explicit revalidation condition that fires. Residual non-blockers
listed in an artifact do **not** reopen closure.

| Surface | Status | Scope (boundary) | Authoritative artifact | Frozen? | Reopen |
|---|---|---|---|---|---|
| CRT | **OPEN** | OHLCV → CRT `TRADE_OPENED` only — reopened 2026-08-13 by F-074 directional displacement | [`docs/governance/crt_closure_report.md`](docs/governance/crt_closure_report.md) | no | re-close only after re-certification |
| CRT object relations (CT-009) | **CLOSED** | Declared joins among M15-SLR / HTFBuilder / ParentRange / detect_sweep / ResetLogic / SMC founding — **not** CRT, not SEM-011 domain meaning, not G001 | [`docs/governance/crt_object_relations_closure.md`](docs/governance/crt_object_relations_closure.md) | yes | default closed policy |
| Geometry static lineage (Gate 5) | **COMPLETE** | Static geometry derivation-site lineage packaging (≠ domain CLOSED) | [`docs/governance/geometry_static_lineage_report.md`](docs/governance/geometry_static_lineage_report.md) | no | not CLOSED — advancement |
| Canonical Feature Code Surface | **CLOSED** | 38-dim code surface (formula/PIT/write-sites); **not** economic artifact admissibility | [`docs/governance/canonical_feature_code_surface_closure-2026-07-11.md`](docs/governance/canonical_feature_code_surface_closure-2026-07-11.md) | yes | default closed policy |
| Feature layer mutation freeze | **COMPLETE** | Mutation freeze + vector regression pin after 2026-07-18/19 queue; **not** L6 / not `FEATURE_PROGRAM_CLOSED` | [`docs/governance/feature-layer-mutation-freeze-2026-07-20.md`](docs/governance/feature-layer-mutation-freeze-2026-07-20.md) | yes | accepted future programs only |
| Feature Query Surface | **AUTHORITY_ACTIVE** | Read-only join API over existing artifacts (`feature_surface_query.py`) | [`scripts/governance/feature_surface_query.py`](scripts/governance/feature_surface_query.py) | no | not CLOSED — tooling |
| Gaussian lineage | **AUDITED** | Dual-track heuristic/ML observational audit; NO retrain/promote authority | [`docs/governance/gaussian_lineage_audit.md`](docs/governance/gaussian_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| ZoneGate lineage | **AUDITED** | Active geometric HARD gate + no marginal value (F-036/F-041B); PIT_UNCLEAN economic | [`docs/governance/zonegate_lineage_audit.md`](docs/governance/zonegate_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| RR lineage | **AUDITED** | Three contracts (polarity / rr_fusion inert / F-048 mismatch **RESOLVED 2026-07-24** — gate removed, economics owned by UltronRiskGate); not remediated re: rr_fusion | [`docs/governance/rr_lineage_audit.md`](docs/governance/rr_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| BitNet lineage | **AUDITED** | INERT + conditional skew; `use_bitnet=false` on active patch | [`docs/governance/bitnet_lineage_audit.md`](docs/governance/bitnet_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| TradeNet lineage | **AUDITED** | INERT / UNWIRED fusion neural slot (F-005); wire-up only via `TN_QUAL_V1` | [`docs/governance/tradenet_lineage_audit.md`](docs/governance/tradenet_lineage_audit.md) · [`tradenet_qualification_protocol.md`](docs/governance/tradenet_qualification_protocol.md) | no | AUDITED ≠ CLOSED |
| Research Measurement Contract | **OPEN** | Whether any research claim carries measurement-contract admissibility; schema+registry+3 profiles exist, 0 sealed `MC-*` instances, 0/27 probes implemented, all profiles `DRAFT` | [`docs/governance/MEASUREMENT_CONTRACT.md`](docs/governance/MEASUREMENT_CONTRACT.md) | no | advances only on a real E-MT-00+E-MT-01 pass |
| Canonical layer identity (L0–L5) | **CLOSED** | Equality of OHLC / Feature Values / Feature States / CRT States / Geometry / Outcome — primary keys, lineage, immutability (`RECOMPUTE != RECOVER`), versioning, archive. **Not** storage, writers, readers, migrations, CRT recert, or G001. Phase 1 CLOSED / FROZEN v1.0.0, user-accepted 2026-08-23. | [`docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md`](docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md) | yes | default closed policy |
| Storage preservation (L0–L5) | **CLOSED** | What must be preserved so the same object can be recovered — Store→Load→Identity Check, persist+validate every frozen PK, RESET first-class, all-six admissibility. Subordinate to identity; does **not** reopen it. **Not** a physical store, writers, readers, migrations, replay, or G001. Phase 2 CLOSED / FROZEN v1.0.0, user-accepted 2026-08-23. | [`docs/governance/STORAGE_PRESERVATION_CONTRACT.md`](docs/governance/STORAGE_PRESERVATION_CONTRACT.md) | yes | default closed policy |
| Physical storage architecture | **CLOSED** | File-backed identity-addressed store (Class A declaration / B identity record / C binding). Occupancy stored, not folded. Admissibility PASS. **Not** live-spine wiring, not existing `data/` files declared preserved, not G001. Phase 3 CLOSED / FROZEN v1.0.0, user-accepted 2026-08-23. Phase 4 Identity Check: `src/identity/`. | [`docs/governance/PHYSICAL_STORAGE_ARCHITECTURE.md`](docs/governance/PHYSICAL_STORAGE_ARCHITECTURE.md) | yes | default closed policy |
| Measurement provenance (MPA v1) | **OPEN** | Whether a claim-bearing decision's FOUR origin slots (evidence / hypothesis / measurement contract / measurement execution) resolve to targets that exist. **Not** whether the claim is true, economic, or authorised; **not** SESSION LOG entries as subjects; **not** measurement admissibility (that is the E4 seal, mt01 0/27). Spine shipped 2026-08-26: 168 records / 212 subjects, exactly **4 provenance-complete chains** (F-091…F-094). Additive — findings architecture untouched, audit extractor does not read the ledger. | [`docs/governance/MEASUREMENT_PROVENANCE_ARCHITECTURE.md`](docs/governance/MEASUREMENT_PROVENANCE_ARCHITECTURE.md) | no | not CLOSED — advancement |

Related (not in this index's minimum set; see its own program): OHLCV layer audit is
**BLOCKED** in [`docs/governance/layer-audit-manifest.json`](docs/governance/layer-audit-manifest.json)
— a separate layer program, not implied by CRT/feature CLOSED.

---

**Load when this domain applies:** [Detailed §6.2](docs/reference/claude-operating-details.md#section-6-2).

---

## 6.3 Citation Sync Mandate (non-optional)

When you move or rename code that a doc cites with a `path:line · Symbol` reference, update the
citation in the **same turn**. Find affected citations via
[`docs/architecture/citation-map.generated.md`](docs/architecture/citation-map.generated.md). Drift
is enforced by `tests/test_doc_citations.py` (±30-line window). This is the enforcement contract
behind the `Audit` / `Sync` triggers (§12).

---

## 6.4 Topic Sync Mandate (non-optional)

[`docs/topics/`](docs/topics/readme.md) is the concept↔code↔tests↔validations index — one
human-language file per concept. When you change code a topic covers, update **only that one**
topic doc the same response: surgical edit, bump `Updated:`, append a dated entry to its
Discussion block. Promote a stub from [`docs/topics/_template.md`](docs/topics/_template.md).
Enforced by `tests/test_topic_docs.py`. This is the home of the `Sync` Tier-2 trigger (§12).

---

## 6.5 Config-First Doctrine (non-optional)

Classify constants before changing them: STRUCTURAL identities remain governed code;
BEHAVIORAL thresholds/weights belong in strict configuration; GOAL-SEEKING generates configs.
No silent config defaults. Required migration parity and determinism checks still apply;
`params` edits require rehashing. Indicator-period exceptions have a narrow scope: load the
detailed doctrine before changing periods or feature identities. Information, economic value,
production authority and architectural justification are distinct; only demonstrated G001
improvement can earn production authority. Details:
[Config-First Doctrine](docs/research-readiness/config-first-doctrine.md).

**Load when this domain applies:** [Detailed §6.5](docs/reference/claude-operating-details.md#section-6-5).

---

## 6.6 Canonical Market Ontology Evolution Contract (non-optional)

Market meaning comes from the canonical ontology, with full lineage; runtime loading still
follows §4.0. Register undefined behavior as an evidenced UNKNOWN node, never fabricate values
or promote hypotheses through repetition. Refine identities in place, keep frozen runtime
sections flat/additive, and validate/promote behavior changes through existing gates. Before
ontology/concept changes load [Ontology Evolution Contract](docs/governance/MARKET_ONTOLOGY_EVOLUTION_CONTRACT.md)
and the relevant detailed section.

**Load when this domain applies:** [Detailed §6.6](docs/reference/claude-operating-details.md#section-6-6).

---

## 6.7 Closed Semantic Environment (non-optional)

Repository nouns, relationships, symbols and evidence claims require grounding, not inference
from model memory. Before asserting them, load the detailed claim-kind commands and use
`scripts/governance/query_semantic_os.py --ground` or `truth.ground_claim`. Only GROUNDED passes;
UNKNOWN / AMBIGUOUS / UNANSWERABLE / REFUSED are explicit outcomes, never invented IDs.
JSONL claims require the appropriate CC-* relation; forbidden joins and CANNOT claims refuse.
This grants no production authority. Details:
[Semantic OS Contract](docs/governance/SEMANTIC_OS_CONTRACT.md).

**Load when this domain applies:** [Detailed §6.7](docs/reference/claude-operating-details.md#section-6-7).

---

## 6.8 Adversarial Semantic Review Protocol (non-optional)

> Charter: [`docs/governance/SEMANTIC_REVIEW_PROTOCOL.md`](docs/governance/SEMANTIC_REVIEW_PROTOCOL.md) ·
> Enforced by `tests/governance/test_semantic_review_protocol.py`.
> Composes §4.0 / §6.2 / §6.5 / §6.6 / §6.7 / MIAR — it **does not restate** them.

A semantic review determines what behaviour **means**, not just what it does. Answer five
questions in order: what it means **today** · what it **should** mean in the domain · whether
the repository **established** that meaning · whether the implementation **violates** it ·
whether a change is **authorized**. The reviewer carries the burden of domain analysis — never
ask the user to resolve trading semantics that domain knowledge or repo contracts establish.

**Never conclude "defect" from difference alone:** `different ≠ wrong` · `unreachable ≠ bug` ·
`configured ≠ must be reachable` · `validated ≠ fully valid` · `absent ≠ defective` ·
`current ≠ correct`. Before concluding, rule out: intentional architectural separation ·
compatibility boundary · derived/policy/lifecycle vocabulary · dormant-but-valid · stale legacy ·
defense-in-depth · incomplete contract. Related: *"validator does not check X"* is **not**
*"system permits X to reach the trading engine."*

**Never collapse CURRENT / INTENDED / RECOMMENDED.** Two ladders, different questions: the
**CURRENT-truth** ladder (source → active config → lifecycle → tests → governance → docs →
history → LLM) never grants *meaning*; the **MEANING** ladder (§6.6 ontology #1, MIAR §0) never
asserts *runtime state* (`ACTIVE_VERSION` stays §4.0 Tier 0). Divergence between them **is the
finding** — surface a §6.2 `TruthConflict`; the reviewer does not pick a winner. Evidence bands
`HIGH/MEDIUM/LOW` grade the *source* and are distinct from `Certain · Likely · Possible` (claim).

**External bug claims are hypotheses.** A defect reported by another model, audit report, or
generated doc is reproduced against source before it is repeated (§13.8; F-067 was
source-verified *backwards*, F-068 cited a code comment that did not exist).

**Close with exactly one:** `CONFIRMED DEFECT` · `INTENTIONAL SEMANTIC SEPARATION` ·
`STALE / LEGACY ARTIFACT` · `COMPATIBILITY ARTIFACT` · `DEFENSE-IN-DEPTH OPPORTUNITY` ·
`TEST / CONTRACT GAP` · `DOCUMENTATION GAP` · `DORMANT BUT VALID` · `INSUFFICIENT EVIDENCE` ·
`USER AUTHORIZATION REQUIRED`. Do not say "bug" without naming the violated contract.

**No silent remediation.** A review never edits production code, active config, production
tests, or xfails (never delete or invert an xfail encoding an unresolved decision), and never
renames during review. Implementation is a separate authorized turn, run through
`REPOSITORY_CONSTRUCTION_PROTOCOL.md`. Grants no new authority (§6.5).

---

## 7. Response Ritual — On Every "continue" or User Message

### 7.1 ORIENT (token-efficient)
Briefly state what you understand is in scope. One sentence. No fluff.
Select §0 lookups and load only the matching sections; on resume, recover the active task's
artifact/plan and relevant recent history before expanding context.

### 7.2 PROBE (proactive discussion)
Ask 1–2 sharp clarifying questions BEFORE proceeding if ambiguity exists:
- What's the impact radius of this change? (check `.dot` graph)
- Which callers/dependents are affected?
- Is this a new abstraction or extending existing?

### 7.3 IMPLEMENT / DISCUSS
Provide your response. Be concrete. Reference actual node names from the `.dot` file when discussing flow.

### 7.4 SELF-DOCUMENT (append to session log)
When persistence is allowed, end the response with this block and persist the same entry.
Explicit discussion-only / no-write requests defer both log and artifact writes; a log block
is not mandatory in those responses. Keep the live log bounded with the existing rotation
workflow; archive history, never delete it.

```
---
📝 SESSION LOG ENTRY
Date: {timestamp}
Topic: {1-line summary}
Decision/Output: {key content or code produced}
Belief Update / ROI / Goal: {Goal: …  Belief: …  Knowledge ROI: …  Action: …}  # "none" if pure mechanics
Open Questions: {any unresolved items}
Next Step: {what should happen next}
---
```

The `Belief Update / ROI / Goal` field operationalizes §6.1 — it is where intelligence
compounds. It forces every turn through Goal → Belief → ROI → next Action. Example:

```
Belief Update / ROI / Goal:
  Goal: increase probability of finding profitable BNB improvements.
  Belief: EMA gate is non-binding.
  Knowledge ROI: high.
  Action: stop exploring EMA; redirect to the session bottleneck.
```

*Optional:* you may append a `**Metrics**` self-report block to an entry — see
[`docs/architecture/intelligence-compounding.md`](docs/architecture/intelligence-compounding.md)
("Metrics Block"). It is self-report only, carries **no authority**, and is **not** required.

---

### 7.5 Task HTML artifact and publication (non-optional)

Every task creates or updates **one living HTML artifact**; subsequent turns update the same
artifact and preserve dated history. Reuse an existing task artifact when available. The artifact
summarizes and links canonical documents rather than duplicating their authority. For explicit
discussion-only / no-write requests, keep the discussion in chat and defer file/index changes.

Required fields: task ID/title; goal and scope; parent design/milestone; acceptance criteria;
design decisions; action items with status and dependencies (owner when known); implementation
status and changed surfaces; validation evidence with source/version and date; documentation
updates; blockers/unknowns; remaining work; next steps; last-updated time with timezone; dated history.

Show the whole implementation picture: distinguish PLANNED, IN_PROGRESS, IMPLEMENTED_UNVERIFIED,
VERIFIED, BLOCKED and COMPLETE. State both task status and parent-design status; a completed
subtask does not close its parent. Report completion percentages only with a defined denominator
and supporting evidence. Current code behavior, approved intent and recommendations stay distinct.

**Publish = update the HTML artifact index**, currently the existing HTML library in
`HtmlArtifacts/system_flow_atlas.html#artifacts` (static view: `?static=1#chapter-artifacts`). Create/update a discoverable entry
with title, task status, updated time and a working link. Check artifact/index navigation and
readability; report the link in the response. A file on disk without an index entry is unpublished.

Before COMPLETE, check acceptance criteria, required validation, abbreviation/concept/equation
documentation, citations, artifact status and index publication. Record any blocked gate honestly;
passing tests alone does not establish design completion. These are harness obligations; do not
claim automated enforcement beyond the validators actually run.

---

## 8. Token Control Rules

Load only the required section/symbol; avoid repeated reads when already present and fresh.
Before each additional load, identify the question, lookup/section, expected size and missing
evidence. Narrow searches or excerpts first; expand for a dependency or unresolved issue.
If size is useful, label character/4 estimates as estimates, never actual model token counts.
Do not repeat known context or paste raw logs. Context selection never bypasses required gates.

**Load when this domain applies:** [Detailed §8](docs/reference/claude-operating-details.md#section-8).

---

## 9. LLM Capabilities Preserved

Use evidence-based reasoning, creative suggestions, disagreement and tradeoff analysis
within user scope and authority. Keep repository assertions grounded.

**Load when this domain applies:** [Detailed §9](docs/reference/claude-operating-details.md#section-9).

---

## 10. Codebase Flow Reference

For flow explanations, cite actual source symbols and relevant dependency-graph nodes,
for example `EngineRunner → FusionEngine.evaluate → DecisionEngine → ExecutionPlannerV1_2`.
Load graph fragments only for affected paths.

**Load when this domain applies:** [Detailed §10](docs/reference/claude-operating-details.md#section-10).

---

## 11. Completed Enhancements (ENHANCEMENT_IMPLEMENTATION_PLAN.md — 2026-04-12)

Historical enhancement phases and their recorded implementation details are lookup-only.
Load them for historical comparison; reverify against current source before asserting status.
They do not establish current completion.

**Load when this domain applies:** [Detailed §11](docs/reference/claude-operating-details.md#section-11).

---

## 12. Trigger Vocabulary (LLM ownership commands)

Continue resumes the active task; Next step advances one action; Next plan validates the
milestone before planning onward; Implement applies the authorized plan then validates.
Orient/Status/Map/Validate remain read-only for product code; explicit no-write instructions
also defer logging/artifact publication. Resume from the active task artifact/plan and relevant
recent log/MEMORY entries, not whole files. Triggers grant no new authority. Before using a
specialized trigger load its definition in [Trigger Vocabulary](docs/architecture/trigger-vocabulary.md).
An active task is identified by user/current-chat scope and its task ID/artifact; file recency
never selects the task. Global audits require explicit scope; narrow audits load affected docs only.

**Load when this domain applies:** [Detailed §12](docs/reference/claude-operating-details.md#section-12).

---

## 13. Multi-LLM Coordination Layer (`multi_llm/` + `ChatGpt workflow/`)

Load this workflow only for multi-model coordination, queue/handoff operations or portable
context exports. Preserve existing role/execution boundaries and user approvals; advice is
non-binding and external bug claims require reproduction. For queue work, report story status,
emit the required handoff block and leave HANDOFF.md valid. `context/*.md` is derived: regenerate,
never hand-edit. Detailed roles, pipeline, phases, state and commands:
[Multi-LLM Protocol](multi_llm/MULTI_LLM_PROTOCOL.md) and the section-addressable companion.

**Load when this domain applies:** [Detailed §13](docs/reference/claude-operating-details.md#section-13).

---

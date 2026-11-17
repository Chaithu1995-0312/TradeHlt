# Lookup closure contract review

Date: 2026-11-17 (Asia/Calcutta)  
Reviewed: `llm-lookup-closure-contract-2026-11-17.md`  
Disposition: suitable target design; not ready to replace agent entry points  
Scope: design review and candidate assertion enumeration, not proof certification

## Evidence check before recommendations

| Checkable premise | Primary source | Result and limitation |
|---|---|---|
| Concept, representation and terminal-map loaders exist | `src/semantics/registry.py`, load_concept_contracts/load_representation_shards/load_terminal_reason_map | CONFIRMED by source inspection; not a claim that validation tests passed |
| Concept grounding supplies a registry payload with caveats | `src/governance/concept_grounding.py`, ground_concept | CONFIRMED; its PROVEN label concerns that grounding contract, not unrestricted sentence truth |
| Consumer discovery is heuristic | `src/semantics/consumers.py`, module contract and AST matcher | CONFIRMED; actual reachability needs separate evidence |
| Decision equivalence checks consume evidence attestations | `src/features/semantic_equivalence.py`, check_decision_equivalence | CONFIRMED; function explicitly limits what the provenance envelope establishes |
| Canonical slot order is derived from ontology lineage | `src/features/feature_schema.py`, _generate_canonical_features | CONFIRMED by source; enumeration follows the declared vector_key/vector_index inputs |
| StrategyRegistry reads saved packages from a configurable/default directory | `src/strategies/strategy_registry.py`, DEFAULT_STRATEGIES_DIR and list_paths | CONFIRMED by source; saved packages and executable strategy modules are distinct inventories |
| The contract identifies the exact CRT debt document | Contract sections 8 and 16 | NOT ESTABLISHED: neither gives a unique source path/version for the earlier debt counts |
| Current repository-wide closure is measurable from these sources alone | Required inventory/proof obligations in contract sections 2, 5, 10 and 14 | NOT ESTABLISHED; structural enumeration does not certify the asserted semantic relationships |

This source review does not assert passing test behavior. The user's instruction to
review and then inventory authorizes the following documentation artifacts; there is
no additional approval checkpoint for their preparation.

## Review findings and proposed resolutions

Review IDs below are local to this document, not registered semantic/debt IDs.

| ID | Priority before adoption | Finding | Required resolution |
|---|---|---|---|
| R1 | Blocking | Sections 2 and 9 require five checks but allow non-executable claims without a Phi proof. Applicability is not operationally defined. | Register assertion classes before assessment. For identity, status and historical claims use their specific authority checks; exact Phi proof remains mandatory for executable mapping claims. An inapplicable check needs an independently justified profile rule, never an ad hoc model-selected N/A. |
| R2 | Blocking | Q can consist of compound questions, while response truth uses atomic assertions. Counting templates would reward broad or coarse grouping. | Label this inventory candidate questions/obligations, then deterministically decompose before freezing an atomic denominator. Version U, question Q and atom set separately. Never mix their counts. |
| R3 | Blocking | The contract requires current snapshot hashes but does not define an atomic snapshot under concurrent edits. | Record per-file raw-byte hashes, capture source-path membership and HEAD, detect changes during reads, and rerun under a frozen validation snapshot before certification. A clean post-read check is necessary but is not proof of atomic capture. |
| R4 | Blocking | Reader and meaning-change event identity remain underspecified in section 11. | Define reader as consumer symbol plus representation/adapter, configuration/version and interpretation contract. Register how old/new reader states are compared. Same-turn notification applies when the changed reader is encountered or changed by the task; background universal notification needs separate infrastructure. |
| R5 | Blocking | Accepted design, registry-declared meaning and observed behavior can disagree. A single status field would blur these authorities. | Track declared status, reconciled acceptance, implementation status, proof status and freshness separately. Grounding a PROPOSED concept's existence must not assert its proposed predicate as accepted. |
| R6 | Blocking | A candidate registry census cannot establish the complete required relationship universe. | Independently reconcile source inventories, caller/consumer relationships, missing identities, dynamic paths, config branches and non-src surfaces. Preserve scope gaps as open subjects and reject repository-wide 100% until reconciled. |
| R7 | Blocking | SGR profile, external vocabulary and proof profiles are deferred, but they are admission prerequisites. | Permit inventory and source inspection during bootstrap. Keep certification blocked until profiles exist; missing tools must not stop discovery or fabricate a score. Define this transition in the adopted bootloader. |
| R8 | Required | Truth-record composition can introduce assertions absent from selected rows; self-segmentation can omit qualifiers. | Validate the full final answer against the independent required-assertion set, not only retrieved rows. Exercise omission, negation, last/first, direction and forbidden-join controls. |
| R9 | Required | Named debt retention and mapping admission are correctly separated, but stable identity allocation is unspecified. | Inventory uses a local namespace derived from kind and source identity. Allocate official sentence/debt IDs only through a chosen authority; reconcile splits/merges and duplicate declarations explicitly. |
| R10 | Required | Section 8 cannot reconcile eleven/twelve debts without the exact document and sentence revision. | Retain an open identification obligation. Do not manufacture items from eight broad categories or certify those earlier counts. |
| R11 | Required | Replacement could discard instruction-parser contracts, findings indexes and logging obligations. | Inventory current instruction consumers and migrate every retained obligation before replacement; verify repository/global Codex target separately. |

The hard mapping rule is retained. These resolutions make its applicability and evidence
boundary explicit; none permits accepting a required mapping while its atoms remain open.

## Candidate inventory delivered

See `../analysis/llm_lookup_inventory_20261117/README.md` and `snapshot.json` for
measured counts, source hashes, limitations and diagnostics. `universe.jsonl` enumerates
subjects; `assertions.jsonl` gives source-addressed question/assertion obligations.
The exact extraction procedure is retained in `generation.md` as a documentation recipe.

Enumerated families include concept contracts and inputs, recorded divergences,
representation statuses, ontology identities and vector slots, terminal reasons,
declared consumer edges, active configuration leaf paths, source modules and AST-defined
symbols, strategy-source candidates, and design/policy-document candidates.

Configuration values are not exported. The active configuration is read for key/type
enumeration and its raw source hash; `.env` is never read. Accepted design status and
strategy identity are obligations to reconcile, not inferred from filenames or comments.

All generated obligations start NOT_ASSESSED. The five condition fields preserve pending
work. No row receives GROUNDED, EQUAL, VERIFIED or CLOSED merely through enumeration.
An unassessed row is neither a failed test nor proof that equivalent code does not exist.

## Next assessment order

1. Reconcile declared subjects, duplicate IDs, parser failures and snapshot drift.
2. Freeze assertion-class applicability and split compound questions into atomic requirements.
3. Assess one connected vertical path: canonical vector slots -> representation bindings
   -> actual strategy readers -> applicable accepted design -> composed mapping claims.
4. Resolve direction/temporal selectors, config effects and label boundaries on that path.
5. Extend the same evidence rules to the remaining enumerated subjects and explicit scope gaps.
6. Run response-composition, omission, drift and silence checks before certifying a percentage.

This is a payment order, not a smaller final target. Open subjects remain visible while
work proceeds. The contract itself remains unchanged pending incorporation of these
review resolutions through the later shared-instruction migration.

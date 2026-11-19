# Template completeness review and set expansion — 2026-11-17

**Decision: keep the denominator NOT_FROZEN.** The template-level review and bounded
source expansion are complete for this revision. Independent semantic completeness,
per-instance signoff and several required membership universes remain open.

This is a same-agent review of the earlier generated decomposition. It is not an
independent domain acceptance, an executable equivalence certificate, or a measurement
of current lookup closure. No row is marked semantically VERIFIED.

## What was checked

The review compares every one of the 55 kind/requirement groups with its original full
question and controlled facets. The machine-readable review records each question,
semantic units, affected parent count and amendment. Nineteen groups had no additional
template omission identified; that finding does not prove their instances complete.

Primary assessment inputs are the original assertions/universe, v1 rules and atom records,
and the registered assertion classes. Registry/AST expansion uses only bytes matching
the original inventory's source hashes. The manifest records excluded drift explicitly.

## Findings and amendments

| Finding | Evidence in the original decomposition | Revision |
|---|---|---|
| Accepted meaning lacked a distinct acceptance obligation | Generic meaning, active-config meaning and source-symbol contract facets | Add acceptance_decision; also require acceptance for a module's accepted designs |
| Conflicts were not enumerated | Authority reconciliation and design authority offered reconciled status without conflict membership | Add conflict_set |
| Independent design lists lost the requirement-to-implementation relationship | requirement_set and four separate symbol/identity/reader/evidence sets | Add requirement_binding_set, including per-requirement implementation status |
| Reader lists lost reader-specific interpretation | Consumers, transformations, configuration and timing were independent requirements | Add reader_interpretation_binding_set |
| Dependency lists lost edge-specific conditions | Source-symbol dependencies and divergence scope | Add dependency_binding_set |
| Composed claims lacked operation-to-operand bindings and explicit validation | Slot and strategy composition rules | Add composition_binding_set, composition_validation and term provenance |
| Reason patterns were detached from emitting branches | emitter_set plus reason_variant_set | Add emitter_variant_binding_set |
| Policy conclusions were detached from decisions and conditions | Active-config permitted/forbidden conclusions and affected decisions | Add policy_decision_binding_set |
| Parameterization remained one component | Rules containing parameters | Retain the parameterization contract and add parameter_set |
| Mapping term provenance was absent from the decomposition | Equality and composition rules, document prose | Add term_provenance_set; preserve UNKNOWN/debt/remedy roles |
| Full-domain checks omitted explicit dimensions in some mapping templates | Non-slot equality rules | Add direction and warmup obligations; applicability remains pending |
| Inventories could hide unexpanded collections | sentence_inventory, prose_atom_inventory, dynamic_surface_inventory and scope_inventory were components | Retype as collections and include them in the expansion ledger |

All 36 affected groups and all original parent links are accounted for in the overlay.
The revised rules define the required roles for each relationship tuple. Unknown roles
stay UNKNOWN. A cross-product of separate lists is forbidden: it would invent bindings.

A member of a tuple collection is still a candidate structured requirement. Before factual
response scoring, each asserted tuple role and its relation must be atomized and verified.
Counting an entire relationship tuple as one factual response atom is not authorized here.

## What the expansion establishes

- Declared concept divergences, explicit parameter keys and registry identity references
  have concrete source-linked members where present.
- Structured qualifiers are enumerated as field candidates. Free-text rule and note
  qualifiers remain unresolved; a scalar field may itself contain multiple assertions.
- Signature arguments and explicit return/yield occurrences are enumerated in their
  bounded AST views. Implicit inputs, global state, effects and runtime outputs remain open.
- Caller candidates require a unique definition name and a direct same-file name call.
  Lexical binding/shadowing and actual reachability remain unproved.
- Literal key accesses remain key-use candidates. No arbitrary key access is certified as
  a configuration consumer, and no config leaf name is treated as a full config path.
- Slot-string occurrences retain homonym/docstring/inactive-code caveats.
- Design mentions remain textual candidates; a file mention does not bind every symbol
  in that file to the design, and no mention establishes acceptance.
- Declared branch/slot positions have explicit partial reader tuples. Version, transform,
  timing, units, configuration and activation remain UNKNOWN unless separately evidenced.

Every member has a source locator, source hash, observation hash, method and collection link.
Every member obligation remains NOT_ASSESSED with all five checks unassessed. Observation
hashes support traceability; they are not Phi equivalence evidence.

All collection requirements have a ledger row, including those with no safe resolver.
No missing result is converted to an empty set or NOT_APPLICABLE. A fully enumerated
declared list is only a bounded projection of the required semantic universe.

## Validation and its limits

The extraction checks exact revised parent/facet coverage and member lineage and executes
eight negative controls: dropped collection, dropped member, stale member source,
fabricated closure, fabricated independent reviewer, fabricated member verification,
wrong membership lineage and a changed review question. All eight were rejected.

A separate read-only artifact audit is provided in generation.md. Its source/AST checks
validate observations and bounded projections; they do not certify meaning or runtime
relationships. The manifest pins this report, the recipe and data artifacts so prose
or recipe changes invalidate the same evidence binding.

One source is excluded for drift from the original snapshot:
docs/implementation_plan/test-organization-implementation-plan-2026-11-17.md.
Its obligations are retained as blocked. The snapshot is content-hashed, not atomic.

## Why freezing remains blocked

1. Template review is same-agent. Independent template, parent-instance and domain signoff
   has not been recorded.
2. Unresolved collection resolvers and negative-space membership remain visible in the ledger.
   Dynamic readers, arbitrary callers, accepted-design bindings and policy scopes cannot
   be inferred from names.
3. Sentence/atom spans, per-term provenance, external vocabulary, config variants, non-src
   surfaces and the other original scope gaps remain open.
4. Applicability, grounding/proof profiles and the source snapshot need independent decisions.
5. Relationship tuples need their missing roles reconciled and their assertions atomized.

Freeze must follow universe reconciliation, not successful semantic scoring. Failed and
open requirements remain in the frozen denominator. Nothing in this review authorizes
dropping difficult rows, treating abstention as closure, or reporting a percentage.

The next useful gate is to adjudicate the unresolved collection families and establish
their finite universes, then obtain independent completeness/applicability decisions.
CLAUDE.md and AGENTS.md replacement remains downstream of that work.


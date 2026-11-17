# Lookup assertion classes — assessment authority v1

Date: 2026-11-17 (Asia/Calcutta)  
Machine authority: `llm_lookup_assertion_classes.json`  
Scope: lookup assessment and atomization artifacts  
Status: registered declarative classes; runtime/agent admission integration not implemented

This register answers review findings R1 and R2 in
`../implementation_plan/llm-lookup-closure-review-2026-11-17.md` at the declaration and
structural-decomposition layer. It does not close independent applicability review,
semantic completeness, proof evidence, or the repository-wide denominator.

LA-* IDs belong to this lookup-assessment register. They do not allocate market
concept IDs, FM/SEM identities, or SemanticGrounder CC claim classes. No existing
meaning or runtime admission authority is replaced. Machine data here is PRIMARY;
the atom files are derived from it and the pinned original candidate inventory.

## Registered classes and evidence methods

| Class | Single component being established | Evidence required |
|---|---|---|
| LA-AUTHORITY | Governing source or acceptance decision | Resolved authority and decision lineage; conflicts explicit |
| LA-STATUS | One declared, reconciled, activation or implementation status | Pinned declaration and current evidence appropriate to the asserted status |
| LA-SCOPE | One boundary of the assertion | Accepted scope, exclusions and snapshot |
| LA-DEFINITION | One accepted meaning component | Registered definition entails the component, including its qualifiers |
| LA-IMPLEMENTATION | One producer or observed behavior component | Exact symbol/adapters, relevant executed behavior evidence when certified |
| LA-RELATION | One typed relation or complete relation set | Endpoint resolution, relation semantics, reachability and transformations |
| LA-DOMAIN | One domain component | Accepted input, parameter, timing, unit, state or absence constraints |
| LA-EQUIVALENCE | Equality of a specified predicate pair on a declared domain | Exact scoped Phi proof, relevant negative controls and executed coverage |
| LA-EVIDENCE | One verification-method or evidence property | Actual executed proof/check records, their limits, and dependency hashes |
| LA-POLICY | One permitted/prohibited inference or governing boundary | Accepted authority, trigger and reader scope |
| LA-DESIGN | One requirement or design-to-implementation binding | Acceptance/version evidence plus explicit symbol/identity/reader/evidence binding |
| LA-DEBT | One unresolved component and its closure requirement | Named obligation, affected assertion and required remediation evidence |
| LA-COVERAGE | Completeness of one specified finite set | Independent census/reconciliation and omission controls |

Every class requires discovery, meaning, mapping, composition and freshness checks.
For non-executable assertions, mapping means authority-to-component entailment. It
does not require inventing an executable predicate for a historical status or a path.
For executable mapping assertions, the mapping method is exact Phi equivalence on the
declared domain. No lower class may be substituted to avoid that obligation.

Hashes bind evidence; they do not establish correctness. A referenced test file is not
a passing execution. Sample agreement and caller attestations are not unrestricted proof.
AST references are not actual-consumer proof. Source inspection supports only the behavior
and scope inspected. Do not assert a PROPOSED rule as accepted.

## Atomic requirement shape

An atomic requirement contains exactly one subject, one controlled predicate and one
unknown object slot, with source context inherited from the pinned inventory. For example:

    subject = <registered subject or local inventory subject>
    predicate = has_direction_rule
    object = <to be established>

This is an obligation to establish a fact, not a fact whose truth is already known.
The generated rows therefore have null object values, empty evidence, and NOT_ASSESSED
status. Class methods describe what must be supplied later; structural generation does
not run those semantic checks.

Facet names and predicate signatures are controlled by the versioned decomposition
rules. Each facet belongs to exactly one class. The same subject/facet requirement may
support several parent questions; it has one atom ID with every parent link retained.
No original question is dropped, silently answered, or counted as verified by deduplication.

Set-valued predicates (for example has_consumer_set) are single requirements for an exact
complete set. Their members must be enumerated and checked before denominator freezing.
They are not an excuse to count multiple factual claims as one TRUTH atom. The full
sentence/atom layer for source prose remains a separate open inventory obligation.

## Applicability and conditional mapping

Default applicability is REQUIRED. The generator leaves applicability pending independent
review. A NOT_APPLICABLE decision requires an independent reviewer, reason, source,
scope and decision hash. It is never inferred merely from missing evidence.

Executable equality is conditional on an executable mapping actually being asserted.
An unmapped or deprecated record may support a verified status/refusal assertion while
supporting no accepted executable binding. Keep the equality obligation visible until
its independently justified applicability decision; do not invent a concept binding.
Inactive subjects retain historical-scope obligations. Their status alone does not
remove them from the inventory.

Metadata configuration keys are not assumed to be runtime controls. Their interpretation,
usage and applicability need source evidence just like other keys. No configuration
value is copied into this new register or atomization output.

## Structural versus semantic completeness

Parent coverage proves that every original obligation has the facets prescribed by its
template, linked both ways and pinned to the original text hash. It does not prove the
template preserved every natural-language qualifier. Each parent retains a pending
independent completeness decision and an explicitly unassessed residual-terms field.

Negative controls exercise structural failures: dropping a parent or required facet,
using an unknown class or changed predicate, fabricating verification, unjustified N/A,
weakening equality conditions, and using stale parent text. These are structural controls,
not a substitute for domain-specific negative controls against incorrect mappings.

## Denominator release gate

Do not freeze the denominator until all of the following are established:

1. Input inventory completeness and source snapshot are independently reconciled.
2. Template decomposition preserves each parent's full required meaning.
3. Complete-set slots are expanded into explicit members with completeness evidence.
4. Applicability decisions are recorded with their required justification.
5. Original scope gaps and unresolved assertion-class coverage are reconciled.
6. Evidence requirements and admissible proof methods are registered before scoring.

Freeze fixes the required denominator before semantic assessment. Passing results are
not a prerequisite for inclusion and failed/open assertions cannot be removed to improve
the score. Freeze readiness and 100% lookup closure are separate decisions.

This task registers classes and produces atomic requirement records. It does not freeze
the denominator, certify mappings, implement sentence-level response scoring, or change
CLAUDE.md/AGENTS.md. Missing SGR profiles still block mapping admission.

## Artifacts and reproduction

See `../analysis/llm_lookup_atoms_20261117/README.md` for measured counts,
`assessment_manifest.json` for hashes and executed structural controls, and `generation.md`
for the exact replay recipe. The original inventory is preserved without regeneration.
Source changes since its snapshot are reported instead of silently overwriting provenance.

Changes to these classes or decomposition rules require regeneration, independent review,
and a new evidence binding. They cannot retroactively turn prior unassessed rows into truth.

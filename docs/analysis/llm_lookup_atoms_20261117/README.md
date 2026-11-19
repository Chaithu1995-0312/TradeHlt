# Atomic lookup requirements — candidate v1

Status: NOT_FROZEN. LOOKUP CLOSURE UNMEASURED.

Registered 13 declarative assessment classes.
Decomposed every one of 26,254 original obligations into 104,085 unique typed atomic
requirements with 104,447 parent/atom links across 55 input template groups.
Shared subject/facet atoms are deduplicated; every original parent link is retained.

| Assertion class | Unique atomic requirements |
|---|---:|
| LA-AUTHORITY | 1307 |
| LA-COVERAGE | 1965 |
| LA-DEBT | 984 |
| LA-DEFINITION | 13666 |
| LA-DESIGN | 11342 |
| LA-DOMAIN | 12865 |
| LA-EQUIVALENCE | 664 |
| LA-EVIDENCE | 2110 |
| LA-IMPLEMENTATION | 9793 |
| LA-POLICY | 5737 |
| LA-RELATION | 36644 |
| LA-SCOPE | 2328 |
| LA-STATUS | 4680 |

## Artifacts

- ../../governance/llm_lookup_assertion_classes.json: authoritative assessment classes.
- decomposition_rules.json: controlled facets and exact per-template expansions.
- atoms.jsonl: one subject/predicate/object-slot requirement per row, unassessed.
- parent_coverage.jsonl: lineage and semantic completeness state for every parent.
- assessment_manifest.json: pinned inputs, outputs, counts, diagnostics and controls.
- generation.md: exact replayable atomization and validation recipe.

These are atomic requirements, not answered facts or the full sentence-atom inventory
of repository prose. Every object value is null. A complete-set slot such as consumer_set
requires explicit member enumeration before freezing and does not count all members
as one verified factual atom in TRUTH.

All five checks use the registered class-specific method. Non-executable metadata uses
authority-to-component entailment. Executable mapping equality requires exact scoped
Phi proof. No missing check is silently N/A. Conditional equality for an unmapped,
deprecated, PROPOSED or metadata subject remains pending independent applicability;
a refusal/status answer can be verified without asserting that an unregistered mapping exists.

## Checks and remaining gates

Baseline integrity passed. All 8 adversarial mutations were rejected:
dropped parent, dropped facet, unknown class, changed predicate, fabricated VERIFIED,
unjustified N/A, weakened equality condition and stale parent question.

These checks establish structural decomposition, not natural-language no-omission.
Every parent still needs independent completeness/entailment review. The original scope
gaps remain open. Set membership, actual source sentence atomization, SGR, proof evidence,
applicability decisions and a reconciled snapshot block freezing.

Source drift since the original inventory: 1 files; paths are recorded in
assessment_manifest.json. This extraction consumes the original pinned inventory; it
does not silently regenerate it from changing source.

## Next gate

Independently review per-template semantics, expand complete-set objects into concrete
members, record justified applicability decisions, reconcile scope gaps and source
snapshot, then propose a frozen denominator before scoring. Failed/open assertions remain
in the denominator; passing results are not a prerequisite for inclusion.

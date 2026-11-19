# Required assertion inventory — candidate v0

Generated from working-tree bytes on 2026-11-17. Source hashes and generation time are in snapshot.json.

**Lookup closure: UNMEASURED. Denominator: CANDIDATE_NOT_FROZEN.**
This is the enumeration step, not semantic verification. All 26,254 assertion obligations remain
NOT_ASSESSED. No source behavior, concept predicate, or accepted design is certified by these rows.

## Counts

| Kind | Universe subjects | Required question/assertion obligations |
|---|---:|---:|
| active_config_leaf | 1659 | 4977 |
| authority_document | 6 | 6 |
| concept | 69 | 345 |
| concept_input_edge | 125 | 125 |
| declared_consumer_edge | 12 | 24 |
| design_policy_document_candidate | 563 | 1689 |
| ontology_identity | 362 | 2172 |
| recorded_divergence | 98 | 196 |
| representation_deprecated | 4 | 20 |
| representation_representations | 87 | 435 |
| representation_unmapped | 51 | 255 |
| scope_gap | 10 | 10 |
| source_module | 803 | 803 |
| source_symbol | 7293 | 14586 |
| strategy_source_candidate | 17 | 85 |
| terminal_reason | 26 | 52 |
| vector_slot | 79 | 474 |

Total: 11,264 subjects and 26,254 obligations. Read 1,386 source documents/files.
Parse errors: 0. Files detected changing during extraction: 0.
These counts describe this explicit enumeration algorithm, not a complete repository-wide meaning surface.

## Files and interpretation

- universe.jsonl: source-derived subjects, source locators, observed declarations and local inventory IDs.
- assertions.jsonl: concrete questions/obligations for those subjects and five unassessed checks.
- snapshot.json: source hashes, output hashes/counts, gaps, parser diagnostics, snapshot limitations.
- generation.md: exact extraction code and replay instructions.

Local lookup-u/lookup-q/inventory-gap IDs are audit IDs only, not registered semantic IDs.
Observed fields are declarations copied for lookup; they do not establish truth or current reachability.
Templates intentionally create candidate obligations; composite questions still require later atomic
decomposition. Do not use this row count as a finalized atom denominator.
A path/locator and source hash are navigational evidence, not an equivalence proof.

## Scope limitations that block repository-wide 100%

- **inventory-gap:ALL_PROSE_ATOMS**: Documents are enumerated but their sentences/atoms and accepted-design requirements are not yet enumerated.
- **inventory-gap:DYNAMIC_REACHABILITY**: Static symbol inventory does not resolve dynamic calls, runtime/generated objects or actual reader edges.
- **inventory-gap:STRATEGY_IDENTITY**: Strategy module candidates are not a complete named/versioned strategy registry reconciliation. configs/strategies existence is recorded separately.
- **inventory-gap:EXTERNAL_VOCABULARY**: External-term universe, definitions and internal mappings have not been enumerated.
- **inventory-gap:CONFIG_VARIANTS**: Only active JSON leaves are enumerated. Alternative versions, environment variable NAMES, default paths and conditional branches need their own inventories. No .env is read.
- **inventory-gap:NON_SRC_SURFACES**: scripts, UI, hooks, tests, model artifacts and generated runtime evidence need additional subject-level inventories.
- **inventory-gap:RELATIONSHIP_COMPLETENESS**: Input and declared representation edges are candidates; complete cross-object question catalogue and independent denominator review remain open.
- **inventory-gap:PROFILE_BOOTSTRAP**: Assertion-class applicability and proof/grounding profiles require registration; all checks remain NOT_ASSESSED.
- **inventory-gap:CRT_DEBT_DOCUMENT**: The exact CRT document behind the earlier eleven/twelve debt counts has not been uniquely identified.
- **inventory-gap:POLICY_LABEL_EXTRACTION**: Reason map is inventoried; policy/label scopes embedded in source and prose are not fully extracted.

## Freeze and payment order

1. Independently reconcile enumerated paths and identities against authoritative inventories.
2. Resolve parse errors and concurrent changes; establish an atomic or locked validation snapshot.
3. Reconcile actual strategy IDs and design acceptance/supersession. No missing directory implies no strategies.
4. Expand policy/label, external vocabulary, non-src and config-variant inventories; preserve all open subjects.
5. Atomize required questions under versioned assertion-class profiles; justify applicability before evaluation.
6. Review/freeze U and Q and their hashes; record later additions/removals as denominator revisions.
7. Assess discovery and meaning first, then mapping, composition and freshness. Cite proof/negative controls.
8. Mark closure only on executed evidence. Debt disposition never becomes an answered assertion.

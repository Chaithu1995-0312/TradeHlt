# Independent universe and applicability review packet

Status: candidate definitions only. Denominator NOT_FROZEN; lookup closure UNMEASURED.

## Scope and measured inputs

{
  "families": 48,
  "families_with_unresolved": 45,
  "collections": 74258,
  "original_unresolved": 53524,
  "applicability_strata": 129,
  "source_files": 4283,
  "anchors": 412749,
  "domains": 25,
  "ast_nodes": 3092271,
  "effective_requirements": 130285
}

Each original collection has one binding and one independently reviewable stratum. No original obligation is removed. All family definitions, source boundaries, context hashes, typed carrier counts, applicability defaults and residuals are explicit.

The admitted corpus supplements the prior src-only scan with git-listed tests/scripts and selected governance/formula/measurement sources. This is still not a repository-wide or runtime census. Original changed contexts are marked ORIGINAL_CHANGED, not silently rebound.

## Requested decisions

For every family, separately decide (1) finite candidate carrier validity and its explicit source scope, (2) completeness of the full required semantic set, and (3) applicability for every exact stratum of original obligations. Accept/reject/defer with reasons and primary-source references. A finite superset is not the required membership set; a rejection/deferment is a valid review outcome. Do not approve all semantic completeness merely because source bytes are finite.

Applicability defaults to REQUIRED under the registered classes. Empty/missing/proposed/deprecated records are not N/A evidence. Any N/A needs a per-stratum/source/condition-specific reason, independent reviewer identity, scope, evidence and decision hash. No missing evidence or unavailable external vocabulary can pay debt or reduce the denominator.

## Material semantic risks

- Prefix patterns may represent infinitely many reason strings; a finite pattern list needs a proved quotient before claiming runtime-variant completeness.
- Dynamic calls/readers/objects and config inputs need explicit abstractions and coverage proofs.
- Text intervals are not sentence boundaries, factual atoms or complete term-provenance tags. Implicit or non-contiguous assertions remain open.
- Candidate evidence-file lines do not establish that a test/proof ran.
- Original scope gaps, external vocab and ungoverned/non-src artifacts remain open; supplemental paths do not automatically close them.
- Tuple role carriers are not asserted relationships; typed edges need source-bound membership evidence.

## Family inventory

| Family | Collections | Previously unresolved | Carrier domains |
|---|---:|---:|---|
| affected_assertion_set | 98 | 98 | requirements |
| affected_decision_set | 1659 | 1659 | decision_sites, requirements |
| boundary_set | 569 | 568 | text_spans, registry_fields |
| caller_set | 7293 | 4377 | call_sites, source_symbols |
| comparison_rule_set | 79 | 79 | comparison_sites, registry_fields |
| composed_claim_set | 79 | 79 | requirements, text_spans |
| composition_binding_set | 96 | 96 | expression_sites, identity_subjects, requirements |
| configuration_set | 7435 | 5367 | config_leaves, registry_fields, expression_sites |
| conflict_set | 569 | 568 | requirements, text_spans, registry_fields |
| consumer_set | 2340 | 2187 | ast_nodes, identity_subjects, registry_fields |
| dependency_binding_set | 7391 | 7391 | ast_nodes, source_symbols, config_leaves |
| design_set | 8527 | 7840 | design_documents, text_spans, registry_fields |
| divergence_set | 69 | 0 | divergences, registry_fields, text_spans |
| dynamic_surface_inventory | 803 | 803 | ast_nodes, registry_fields |
| emitter_set | 26 | 26 | call_sites, registry_fields |
| emitter_variant_binding_set | 26 | 26 | call_sites, terminal_patterns, decision_sites |
| entry_rule_set | 17 | 17 | decision_sites, registry_fields, text_spans |
| evidence_gap_set | 675 | 675 | requirements, checks, scope_gaps |
| executed_evidence_set | 669 | 669 | proof_record_files, proof_record_lines, registry_fields |
| forbidden_conclusion_set | 1685 | 1685 | requirements, text_spans, registry_fields |
| input_set | 7310 | 756 | signature_inputs, ast_nodes, registry_fields |
| interpretation_contract_set | 79 | 79 | identity_subjects, registry_fields, text_spans |
| loader_set | 1659 | 1659 | source_symbols, call_sites, registry_fields |
| open_debt_set | 98 | 96 | divergences, requirements, checks, scope_gaps |
| outcome_claim_set | 17 | 17 | requirements, text_spans, registry_fields |
| output_set | 7293 | 0 | explicit_outputs, ast_nodes, registry_fields |
| parameter_set | 789 | 633 | signature_inputs, registry_fields, config_leaves |
| permitted_conclusion_set | 1659 | 1659 | requirements, text_spans, registry_fields |
| policy_decision_binding_set | 1659 | 1659 | decision_sites, requirements, text_spans, registry_fields |
| prose_atom_inventory | 563 | 562 | text_spans, classes, requirements, identity_subjects |
| qualifier_set | 669 | 72 | registry_fields, text_spans |
| reader_interpretation_binding_set | 2242 | 2207 | ast_nodes, identity_subjects, registry_fields |
| reason_variant_set | 26 | 0 | terminal_patterns, call_sites, text_spans |
| registry_identity_set | 600 | 434 | identity_subjects, registry_fields |
| requirement_binding_set | 563 | 562 | requirements, source_symbols, identity_subjects, text_spans, registry_fields |
| requirement_evidence_set | 563 | 562 | requirements, proof_record_files, proof_record_lines, registry_fields |
| requirement_identity_set | 563 | 562 | requirements, identity_subjects, registry_fields |
| requirement_reader_set | 563 | 562 | requirements, ast_nodes, identity_subjects |
| requirement_set | 563 | 562 | document_spans, registry_fields |
| requirement_symbol_set | 563 | 562 | requirements, source_symbols, ast_nodes |
| schema_set | 1659 | 1659 | registry_fields, source_symbols, ast_nodes |
| scope_inventory | 10 | 10 | scope_gaps, files, subjects, requirements |
| selector_rule_set | 96 | 96 | decision_sites, registry_fields, text_spans |
| sentence_inventory | 563 | 562 | document_spans |
| supersession_set | 569 | 568 | design_documents, requirements, text_spans, registry_fields |
| term_provenance_set | 1244 | 1243 | text_spans, identity_subjects, registry_fields, requirements |
| threshold_rule_set | 79 | 79 | comparison_sites, decision_sites, config_leaves, registry_fields |
| transformation_set | 1892 | 1892 | expression_sites, registry_fields |

## Review authority and deliverable

Write review_decisions.json yourself. Pin hashes for universe_contracts.json, source_manifest.json, domains.json, family_coverage.json, collection_bindings.jsonl, anchors.jsonl, validation.json, generation.md and this packet. Include your agent identity, review scope/limits, adversarial probes, per-family carrier and semantic-completeness decisions, and per-stratum applicability decisions tied to context_rows_sha256 and set_ids_sha256. Use APPROVE/REJECT/DEFER for carrier/completeness and REQUIRED/NOT_APPLICABLE/DEFER for applicability. Independence means separately authored review, not a claim of human acceptance or universal Phi proof. Do not change the generation inputs, registries, corpus or source code. Never mark a semantic atom verified through this review.

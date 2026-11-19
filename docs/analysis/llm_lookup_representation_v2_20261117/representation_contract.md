# Lookup representation contract v2

Date: 2026-11-17 (Asia/Calcutta). Scope: assessment records and snapshot replay.
These types do not allocate market concepts or admit factual mappings. Records remain
UNASSESSED until the independent semantic/equivalence gates pass.

## Source identity and retained bytes

Every source reference includes snapshot_id, path, file SHA-256, address kind and typed
address. AST addresses use ast.walk ordinals under the pinned parser/grammar profile;
FIELD addresses use escaped JSON pointers and duplicate-key-rejecting parsers. SPAN
addresses use Unicode codepoint offsets after UTF-8-sig decoding with original newline
characters preserved. All resolution reads the verified archive, never the live worktree.

A snapshot is a declared composite file tree. Capture checks two complete collections
and records HEAD/catalog changes; it does not claim an OS-atomic production state.
Its identity is the SHA-256 of the canonical sorted path/hash/length table. The archive
retains the exact bytes and has its own SHA-256. Existing sealed bytes are never rewritten.
Later edits create another snapshot/version; read-only verification rejects tampering.

The admitted corpus preserves the prior frontier, adds eligible new paths, and retains
the audit inputs needed to reconcile original subjects and obligations. .env files,
external data/results/runtime logs/model binaries and this capture's own manifests are
excluded explicitly. Source history whose bytes were never retained is marked unavailable.
No old executable proof transfers merely because a declaration can be found again.

## Closed reference and value types

AST references declare the expected node type. FIELD references declare the expected
JSON type; decoded values must equal the retained field's value and hash. Registered
concept/formula/strategy/external references name their registry entry and version.
Registration alone does not prove an executable meaning. Missing or unregistered
identities use an UNRESOLVED slot with a named debt; no fabricated identity or null N/A.

Compound sets are canonical, duplicate-free lists of existing typed references, bounded
by the finite admitted reference domain. Ordered source paths preserve order and encode
loops once as LOOP_SITE references; they never unroll arbitrary runtime iterations.
Their member lists use source occurrences and are bounded by source node counts.
A field containing a list/structure can be referenced as a complete typed field value.

## Decisions resolving the nine deferrals

1. composition_binding_set: operand_ids is an ordered list of occurrence/value pairs.
   Occurrences must exactly match the operator's syntactic children in source order.
   Repeated semantic operands are permitted (x+x); positions remain distinct. Arity is
   derived from the retained operator. Starred/keyword expansion is one syntactic
   operand plus an explicit unresolved-expansion debt, never a claimed runtime arity.

2. dependency_binding_set: directed source and target endpoints both admit retained
   AST declarations and factory call sites, including supplemental code. Edge identity
   includes direction, endpoint versions, roles and conditions. Transform paths are
   ordered source occurrences; timing/configuration/conditions are typed finite sets.
   Loops are graph sites, not repeated unrollings. Membership/dataflow still needs proof.

3. emitter_variant_binding_set: members denote STATIC_EMITTER_TO_PATTERN_CLASS bindings.
   They do not enumerate runtime strings. Match mode and terminal authority decode the
   exact chosen reason-map entry. Quotient Q(s) is the output entry index of the retained
   match_terminal implementation, or UNMATCHED: at most entries+1 classes, possibly empty.
   This finite codomain definition covers all strings for which the matcher is defined;
   proving an emitter's output belongs to a class remains a separate binding obligation.

4. policy_decision_binding_set: policy and authority endpoints are typed registry/source
   records; conclusions reference source-anchored registered atom records. PERMIT/FORBID
   is a closed disposition vocabulary. Conditions/scopes are finite source-reference
   sets, with unresolved parts retained as debt. Arbitrary generated conclusions are
   outside admission until persisted, atomized and registered.

5. prose_atom_inventory: an atom has one subject reference, one controlled predicate ID,
   one object reference, polarity and source regions. Qualifiers are separate linked
   atoms; qualifier cycles are rejected. Implicit claims require context regions and
   named debt. Non-contiguous regions are ordered, non-overlapping and source-bounded.

6. reader_interpretation_binding_set: reader identity is distinct from its version.
   A reader origin is a declaration or factory site; a factory identity abstracts the
   static site, with runtime-instance coverage still open. Version binds snapshot,
   source hash, selectors and config references. Position/key, units, timing and
   activation decode retained fields or source expressions. Missing quantities stay debt.

7. requirement_binding_set: LKREQ document-requirement IDs are distinct from lookup-atom
   assessment-obligation IDs. A requirement points to its source sentence and primary atom;
   explicit crosswalks connect it to assessment obligations. Acceptance and implementation
   are separate states and proofs. Bound symbols/identities/readers/evidence are typed sets.

8. sentence_inventory: source units and sentences are different records. The source-unit
   policy accounts for each Markdown line (heading, list, table, fence/code, paragraph,
   HTML, formatting or whitespace). All nonempty content remains a segmentation candidate.
   A sentence record selects reviewed or candidate regions within one document and records
   unit kind, EXPLICIT/IMPLICIT mode and boundary evidence. Punctuation is a proposal only:
   decimals, abbreviations, inline code/math, lists/tables and uncertain boundaries require
   a boundary-review receipt before becoming REVIEWED. No source unit is silently treated
   as a complete sentence, discarded, or marked semantically verified.

9. term_provenance_set: sentence/atom identities, term roles and provenance tiers are closed
   types. Terms use explicit or implicit multi-region anchors. CODE_AST, CONCEPT_REGISTRY,
   FORMULA_REGISTRY, STRATEGY_REGISTRY and EXTERNAL_REGISTRY targets are mechanically resolved.
   MODEL_PRIOR_DEBT and UNRESOLVED always require named debt with a proposed remedy.
   External entries have EXT-LKP IDs and PROPOSED/ACCEPTED status; only an independently
   accepted definition can support an accepted mapping. The initial external registry
   is empty, which leaves external meanings open rather than certifying their absence.

## Stable logical identities and versioned bindings

LKS sentence, LKA atom, LKREQ requirement, LKR reader, LKP policy and LKD debt IDs are
minted from their first source-anchored logical keys and then persisted. Snapshot IDs
are excluded from logical identity seeds. Versions bind exact snapshot/source/record
hashes. Changing code or paying debt does not mint another sentence_id. Text edits
require explicit identity-continuation and meaning-change decisions; hashes alone
never authorize continuity or declare meaning unchanged.

An atom's identity describes its source claim/mentions; its resolved code/concept
bindings live in versioned provenance records. Before/after versions are queried under
the same sentence_id. A debt payment needs a registered verified receipt bound to the
new code/registry hashes, Phi check, negative controls and coverage. This assessment
profile has no verified receipt entries; fabricated PAID or REVIEWED transitions fail.

All logical IDs must exist in the checked record registry; unrestricted UUIDs do not
define admissible members. Missing predicates use an unresolved source-claim/debt record,
never a newly invented accepted predicate.

## Finite representation bounds

For each frozen file of L codepoints, a region has 0 <= start < end <= L. A canonical
multi-region set has at most L disjoint nonempty regions; (1+L(L+1)/2)^L is a finite
upper bound, not a sentence or atom count. AST operands use source-derived arity.
Other source-reference sets have size at most the finite admitted reference domain.
Logical record keys draw from these anchors, closed vocabularies and controlled
predicate IDs. Compound roles are source addresses/decoded source values, not arbitrary
future strings. Incomplete/debt records remain open requirements, not verified members.

Source-index completeness, representation admissibility, semantic membership, Phi
equivalence and response TRUTH remain separate checks. This revision cannot freeze
the denominator or count schema-valid examples as factual truth rows.



## CORRECTED 2026-11-17 — pre-admission profile revision 2.1

The original sealed v2 source and manifest remain byte-identical. Revision 2.1 changes
only this contract, the assessment schema and its decision descriptor; runtime source
bytes are inherited unchanged from the retained parent. The active-snapshot pointer is
hash-bound to the new manifest. No moving-worktree reads construct the overlay.

Zero-arity source operators are admissible: a zero-argument Call or empty source
Tuple/List has operand_ids=[], with source-derived arity exactly zero.

All set-valued roles, including dependency timing and reader units/timing/activation,
are canonical duplicate-free finite sets. Ordered transform paths and operand
occurrences retain their separate source-order/arity rules. Reference strings and
array pointers are canonical; version histories have consecutive ordinals and
distinct binding-content states, preventing arbitrary repeated version encodings.

Atom regions must be contained in their declared sentence-context union. Term and
debt regions must be contained in the owning atom and sentence. Term/debt sentence_id
must equal atom.sentence_id; document requirements must own their primary atom.
Implicit/non-contiguous context is declared in the parent regions, not silently
borrowed from elsewhere. Qualifier atoms share the declaring sentence context.

An unresolved reader slot's debt remedy_targets must contain both the exact
LOGICAL(reader,reader_id) reference and a FIELD reference to the retained schema's
/$defs/reader_binding/properties/<slot>. These two already typed targets jointly
encode owner and slot. An unrelated debt or another slot's debt cannot satisfy it.

The trusted receipt catalog is fixed empty in this assessment profile. PAID,
REVIEWED, identity-continuation and accepted-external receipt references are therefore
blocked. These tests establish blocking for missing receipts; they do not establish
authenticity, Phi sufficiency or scope checking for future nonempty receipt catalogs.
Any receipt issuer/admission implementation requires a separately reviewed profile.

# LLM lookup closure: design and future shared instruction contract

Date: 2026-11-17 (Asia/Calcutta)  
Document status: DRAFT FOR REVIEW; documentation delivered, enforcement not certified  
Target: 100% evidenced lookup closure over a declared, versioned repository surface  
Adoption: future replacement inputs for repository CLAUDE.md and Codex AGENTS.md  
Change: CH-llm-lookup-closure-design-20261117

## 1. Purpose and scope

An agent looking up a repository question must discover the applicable implementation,
accepted design, registered meaning, evidence, and limitations, then produce an answer
whose assertions follow from those authorities. The target is complete lookup closure,
not simply retrieval coverage or a high proportion of citations.

This document specifies the target and the work needed to establish it. It does not
replace current instruction files, register concepts, implement validators, certify
existing mappings, or grant production authority. Proposed record fields and statuses
below are schema requirements, not claims that those schemas already exist.

Keep accepted design discoverable during lookup even when its implementation is absent.
Report intent and implementation separately. Source establishes observed behavior;
accepted contracts establish intended meaning. A disagreement is a recorded conflict,
not permission to silently redefine either authority.

The scope is repository lookup and factual explanation. Creative proposals and user
preferences must be labeled as proposals or decisions; their factual premises still
require evidence. Semantic certification grants no economic, trading, or promotion authority.

## 2. What 100% means

Create an independently enumerated universe U for a pinned repository snapshot. It must
include all in-scope concepts, formula/feature slots, strategy identities, configuration
semantics, producers, consumers, accepted designs, policy boundaries, label scopes,
and required relationships. Include legacy, inactive, deprecated, and unmapped surfaces
with their actual status. Do not omit difficult objects to improve the denominator.

Derive required assertions Q from U and a reviewed question/relationship catalogue before
running agent evaluations. Q must include composition questions, not just noun definitions.
A finite benchmark is evidence for its declared scope, not proof that every possible
natural-language question has been covered.

For each required assertion q, establish all five conditions:

| Condition | Required result |
|---|---|
| Discovery | All applicable authorities and dependencies are reachable from the lookup |
| Meaning | Terms, relations, qualifiers, identity parameters, and scope resolve |
| Mapping | The registered rule and asserted implementation relationship are established |
| Composition | The entire assertion follows, including negation, order, conditions, and joins |
| Freshness | The evidence binds to the current relevant source, config, registry, and design snapshot |

    Closure(U,Q,snapshot) = 100 * count(q passing all five) / count(Q)

Do not compute closure from only the facts the agent chose to mention. A response that
omits nine required assertions and verifies one has not closed the lookup.

| Measurement | Numerator | Meaning of 100% |
|---|---|---|
| Inventory disposition | U entries with explicit disposition | Every enumerated item accounted for, including gaps |
| Lookup closure | Q assertions passing all five conditions | Every required assertion is answerable and verified |
| Response TRUTH | Verified factual atoms in emitted answer | Every emitted factual atom passes its applicable check |
| Mapping SGR | Weighted grounded vocabulary atoms | Grounding profile satisfied; does not establish equivalence |

A named debt, justified abstention, or P0 question may satisfy disposition but does not
close the unanswered assertion. A proved negative answer can close an assertion when
the claimed absence is supported by a complete relevant inventory. An empty search
result does not establish absence.

Repository-wide 100% requires complete U, reviewed Q, no unresolved required assertions,
successful retrieval and composition checks, and current evidence. Report per-subsystem
progress during implementation; do not relabel one closed subsystem as repository closure.
Missing inventory or denominator means UNMEASURED. Zero required assertions means N/A.

The target is operational closure under a declared coverage model. Do not claim a
mathematical guarantee over arbitrary questions or all future code changes.

## 3. Authority and required lookup bundle

Each lookup must reconcile:

1. User-authorized scope and accepted meaning decisions.
2. Accepted concept contracts and formula/representation authorities.
3. Applicable accepted design, supersession, and implementation requirements.
4. Actual producer, consumer, configuration, and lifecycle behavior.
5. Executed evidence and its method, domain, assumptions, and hashes.
6. Recorded divergences, debts, legacy markers, and forbidden conclusions.

Plans, session logs, digests, generated summaries, and retrieval ranks are navigation
or historical evidence; none independently proves current behavior or correctness.
An accepted design is normative intent, not proof that implementation exists.

The response bundle must answer: what it means, where it is computed, who consumes it,
what was intended, what is implemented, what proves the relationship, and what remains open.
Do not load unrelated documentation merely to increase vocabulary overlap.

Runtime/config assertions must resolve the active version through
`configs/production/ACTIVE_VERSION`, its loader, and the current code schema. Include
uncommitted relevant content in the snapshot; a commit hash alone is insufficient.

## 4. Architecture and design discoverability

Provide a derived, task-scoped architecture digest with these required fields:

| Group | Required contents |
|---|---|
| Identity | Snapshot identity, generator version, dependency manifest and hashes |
| Vocabulary | Slot names, concept/formula/strategy IDs, aliases and ambiguity sets |
| Structure | Producer, consumer, symbol locator, dependency and relationship edges |
| Design | Design ID/version/status, authority, requirements, non-goals and supersession |
| Implementation | Bound symbols, current status, checks and evidence references |
| Limits | Policy boundaries, label scopes, known divergences and open debt |

Accepted designs must be indexed by affected symbol, concept, slot, strategy, and boundary.
The same lookup must retrieve intended behavior and implementation status. A plan found
by keyword without its status or superseding decision is an incomplete result.

Use explicit registries and structural source inventory to establish coverage. AST
scans can assist inventory and symbol verification, but dynamic dispatch, generated
symbols, external artifacts, and conditional loading need explicit coverage rules.
Unresolved reachability remains a gap. Hash validation detects stale digest inputs.

The digest is a view over authorities, not another manually maintained source of meaning.
Index and record locations are to be selected after examining existing authority schemas;
this design does not authorize competing registries for already-owned objects.

## 5. Hard semantic mapping admission

Preserve the user's acceptance rule:

    Accept(A) iff SGR(A) >= theta[type(A)]
                 and for every asserted mapping atom k:
                     Phi[concept(k)] == rule[k]

Expand its executable obligation as:

    Registered(concept(k)) and Accepted(concept(k))
    and forall x in D[k]: Phi[concept(k)](x) == rule[k](x)

Every concept asserted in a mapping must resolve to an accepted registered concept
whose definition entails the assertion. Every mapping predicate must establish
extensional equality on its declared domain. Do not approve a stronger natural-language
claim than the domain and evidence support.

Domain D must specify inputs, parameterization, units, normalization, timing, availability,
warmup, absence, exceptional cases, and relevant histories/state transitions. Encodings
and projections require explicit registered transformations and a verified composition.
For numeric outputs specify equality semantics; approximate parity must be identified
as approximate and cannot silently satisfy an exact-equality claim.

Permitted exact-proof methods must be registered with their limits: for example,
exhaustion over a genuinely finite domain, a checked formal argument for a supported
subset, or a justified reduction to an already certified canonical authority with
verified adapters. No general-purpose checker can decide arbitrary program equivalence.

Test agreement, source review, negative controls, and hashes are necessary evidence
where the admission profile requires them; finite sampled agreement alone is not a
universal proof. A wrapper calling the same function can still alter parameters or timing.
Unknown proof results, incomplete domains, unsupported constructs, and stale proofs fail
admission. Preserve them as evidence with honest labels.

## 6. Weighted grounding and external vocabulary

    SGR(A) = 100 * sum(weight[k] * grounded[k]) / sum(weight[k])

Grounding is binary per atom under a versioned profile. A supporting reference must
resolve and support the atom's actual use. Slot names, concept IDs, and strategy IDs
receive greater weight than generic vocabulary. Keyword repetition, irrelevant IDs,
and citations without entailment must not increase the score.

Register each artifact type's theta, weights, alias policy, normalization, duplicate
treatment, external-vocabulary treatment, and non-assertive exclusions. Numeric values
are intentionally not invented here: missing profiles block future admission. Increasing
SGR cannot compensate for one failed mandatory equivalence obligation.

External vocabulary requires an explicit definition, source/version, aliases, scope,
internal relationships, and known differences. Its registration establishes a home for
a domain term; it does not prove internal behavior or earn implementation credit.

Validate per-term provenance against relevant AST symbols, internal registries, and the
external-vocabulary registry. Also check relational and compositional entailment. AST
existence checks cannot perform the latter by themselves.

## 7. Sentence, atom and debt records

Each governed sentence has a stable sentence_id and append-only revisions. Each revision
records its text, hash, atomization version, atom spans, and dependencies. Split/merge
operations retain predecessor/successor links rather than erasing identity history.

Each atom records subject, relation, object, qualifiers, scope, authority/provenance,
concept or symbol binding, verification method/result, and evidence hashes. Resolve
temporal selectors, directions, quantifiers, negation, exceptions, conditions, and joins.
Grounding nouns while leaving their relation unsupported is insufficient.

Provenance must distinguish repository symbols, registered definitions, external
definitions, explicit user decisions, verified derivations, and unsupported model-supplied
content. Do not claim access to model training history: observable missing provenance
is what can be recorded and repaired.

An atom with no sufficient retrieved or supplied authority becomes named semantic debt.
Debt records require sentence/revision/atom IDs, unresolved assertion, available evidence,
reason, proposed remedy, owner or UNASSIGNED, blocking scope, status and closure evidence.
Official IDs must use the established allocation mechanism once selected.

Illustrative example, not a statement about an existing mapping:

    sentence_id: <stable allocated ID>
    text: "direction of the last break"
    open_atoms: [direction, last]
    disposition: DRAFT_WITH_DEBT
    remedy: locate the direction rule and temporal selector; if needed, extract
            canonical functions through a separately authorized change; register
            their bindings and verify the composed selection rule

The sentence can be retained for review with debt, but cannot be accepted as verified
truth while required atoms remain open. After payment, query the before/after under
the same sentence_id. Do not overwrite old text, evidence, or failed proof results.

## 8. Policy boundaries, labels and legacy debt

Register policies and label scopes as first-class meaning-bearing records: authority,
subject, trigger, conditions, timing, producer/consumer, configuration, allowed conclusions,
forbidden inferences, and evidence. Prefer extending an existing authority over creating
a duplicate store. Labels do not establish the events their names suggest.

The initial audit must account for the user-supplied categories:

- reason strings and their terminal authority;
- configuration keys and their actual semantics;
- dual-sweep asymmetry and intended policy;
- approval-bar versus handover/fill;
- review label versus measured outcome;
- window provenance;
- inactive-candidate status;
- unbooked versus refused scope.

These are audit categories, not eight certified defects. The earlier counts of eleven
document debts and twelve open debts require an itemized source audit and reconciliation.
Do not invent missing items or carry forward those counts as current measurements.

Keep formula IDs, TRS contracts, source authorities, hashes and honest legacy markers
where present and verified. The purpose is to verify and connect their claims, not to
rewrite history or silently repair runtime behavior.

## 9. Truth records and answer composition

A record enters the verified truth store only after applicable concept/definition
admission, Phi-to-code proof, negative control, executed coverage requirements, source
binding, and drift checks pass. Non-executable assertions use an explicitly registered
assertion-class method; they must not receive a fabricated Phi proof.

Evidence profiles must state required branches, boundary cases, proof assumptions,
negative controls, and failure conditions. Do not report test-file existence as execution.
A negative control must show rejection of a materially incorrect binding.

Keep drafts, failed candidates, open debts, stale records, and admitted records distinct.
Truth cards are file-addressable evidence records the agent cites. Their schema must
link sentence/atom IDs to authority, scope, source hashes, proof, tests, admission,
and invalidation. A truth card summarizes verification; its presence alone is not proof.

Assemble factual answers by selecting admitted rows and composing only through checked
templates or validated derivations. New paraphrases, joins, comparisons, and causal
claims require atom-level verification. Connective text must not introduce unchecked facts.
Every required assertion from Q must be answered or explicitly reported open; omission
cannot improve closure. Keep proposal content visibly separate from factual certification.

## 10. Response envelope and independent measurement

Every governed response carries a harness-computed envelope:

    TRUTH x% = 100 * verified emitted factual atoms / all emitted factual atoms

Include numerator/denominator, atomization version, evidence-tier counts, per-atom
citations, stale/debt counts, and an exportable audit reference. Tiers distinguish exact
proof, scoped observational evidence, external definition, historical assertion, and
unverified material; only an atom meeting its assertion-class method enters the numerator.

Report lookup closure over the frozen required Q separately from response TRUTH and SGR.
Register exclusions for non-assertive text; unsupported qualifiers cannot be excluded.
An accurate assertion that debt exists does not verify the proposition inside that debt.

Do not let the answer-generating model silently define both the complete atom set and
its own correctness. Require versioned segmentation rules, independent checks of omitted
atoms, and adversarial review of denominator completeness. Automated entailment judgments
remain method-limited and must expose uncertainty.

No usable harness/denominator means TRUTH UNMEASURED and LOOKUP CLOSURE UNMEASURED.
No agent-estimated percentages. Zero emitted factual atoms means TRUTH N/A.
An envelope measures admitted evidence coverage, not probability of correctness.

The export must support response -> sentence -> atom -> truth record -> source hash
-> predicate/authority -> proof/check -> execution evidence, plus the frozen Q showing
which required assertions were omitted or remained open.

## 11. Meaning-change events and silence

P0: When required equivalence cannot be proved, issue a blocking question identifying
the assertion, missing evidence or conflicting authorities, affected action, and needed
decision/remedy. Block only dependent certification/action and continue useful independent
work. A user can decide intent or authorize repair; approval cannot manufacture proof.

P1: When an affected reader's meaning is established to have changed, emit a card in the
same turn: reader identity, old/new meaning, sentence/mapping IDs, changed dependency,
consequence, evidence and admission status. A source hash change alone is not proof of
a meaning change. Retain enough prior evidence to compare readers across snapshots.

If change is established but replacement equivalence is unresolved, report the established
change and the P0 without certifying the unproved replacement. Emit no semantic alert
when neither event applies. The ordinary answer and envelope remain visible.

Deduplicate by event identity (reader, old/new meaning versions, dependency snapshot),
not by suppressing newly affected readers. Test unchanged lookups, formatting edits,
unrelated source edits, relevant semantic changes, unknown equivalence, stale evidence,
repeat events, and multiple readers. Do not claim a tested silence contract before runs exist.

## 12. Freshness and document pinning

Pin governed prose alongside code, registry, external-definition, config and evidence
dependencies. A prose edit triggers impact analysis even when no code changes.
Classify text-only meaning preservation, established meaning change, or unknown meaning.
Invalidate dependent admissions until the required revalidation passes.

Track transitive dependencies including selectors, config branches, adapters, timing,
and inactive/active status. A source hash match cannot validate an untracked dependency.
Preserve historical truth cards with their original snapshots; never present them as current.

## 13. Source anchors inspected for this design

These are navigation anchors, not an executed certification report or repository census.

| Existing source | Inspected role | Limit on inference |
|---|---|---|
| `src/semantics/registry.py` | Concept/representation loaders and structural validators | Structural validity is not universal predicate equivalence |
| `src/governance/concept_grounding.py` | Concept and representation resolution, caveats and payloads | Registry lookup does not prove complete sentence entailment |
| `src/semantics/consumers.py` | AST-based consumer discovery | Explicitly heuristic; homonyms and unresolved dispatch need care |
| `src/features/semantic_equivalence.py` | Definition/source-bound comparison and evidence-envelope checks | Caller attestations and measured agreement are not unrestricted proof |
| `docs/knowledge-map.md` | Navigation among designs, findings, topics and other records | Navigation claims require current source verification |
| `docs/memory/semantic-os-memory.md` | Semantic authority and workflow navigation | Memory is not current certification evidence |
| `scripts/governance/construction_protocol.py` | Change impact/completion validation | Whole-workspace changes can affect task completion checks |

Current closure is UNMEASURED. Earlier figures such as 38%, 78%, 85%, 100%, formula
proof counts, and time estimates are not adopted as verified baselines by this design.

## 14. Delivery stages and exit criteria

| Stage | Work | Required exit evidence |
|---|---|---|
| A: Baseline | Enumerate U, required Q, authority graph, designs and gaps for pinned snapshot | Reviewed inventory, reproducible counts, no silent exclusions; closure may remain open |
| B: Discoverability | Bind designs, symbols, consumers, policy boundaries and external terms; build digest | Every U item reachable or explicit debt; tested retrieval over Q |
| C: Mapping | Register predicates/domains; verify identities, adapters and composition | Per-assertion proof records, negative controls, executed checks and debt ledger |
| D: Sentences | Stable sentence/revision IDs, complete atoms, provenance and before/after debt | Denominator completeness checks; no unsupported atom admitted |
| E: Responses | Truth-store selection, checked composition, envelopes, exports and events | End-to-end benchmark and adversarial mutation suite; measured omission/refusal behavior |
| F: Adoption | Shared policy and tool-specific bootloaders; current consumers migrated | Both agent entry points tested, legacy obligations retained, construction checks satisfied |

Stages produce measurable progress toward the same 100% target; they do not reduce
the final admission requirements. Gap payment must be reviewed under its own change
scope, not silently bundled into this documentation task.

Adversarial fixtures must include nonexistent symbols, homonyms, conflicting concepts,
ambiguous aliases, wrong units, direction reversal, wrong last/first selection, availability
shifts, active/inactive confusion, forbidden joins, stale proofs, altered prose, registry
definition changes, duplicate vocabulary padding, and answers omitting difficult requirements.
Use deterministic checks where possible. If a model-based check is necessary, version
its prompt/model/configuration and report its observed limits rather than universal assurance.

Release snapshot closure only when inventory completeness, every Q assertion, exact mapping
obligations, sentence coverage, freshness, adversarial rejection, and both entry-point
evaluations pass. A single unresolved required assertion prevents 100%. Report raw counts,
scope, snapshot and check results so the claim is reproducible.

## 15. Future CLAUDE.md and Codex AGENTS.md adoption

The shared policy must have one canonical source, with thin tool-specific entry points
that load it plus relevant subsystem context. Both entry points must use the same
semantic admission and closure definitions. Avoid manually maintained copies that drift.

Before replacement, inventory current obligations and their consumers: operating rules,
runtime/config authority, construction lifecycle, test floors, findings and closure indexes,
logging, citation/topic synchronization, generated context and handoff requirements.
Give every retained obligation an authoritative destination and update parser/test consumers
in the same governed migration. Do not simply delete existing indexes to shorten prompts.

Resolve what the user means by Codex's default AGENTS.md at adoption: repository scope
versus user/global scope. Verify the actual target before writing; repository policy must
not accidentally impose trading-specific rules on unrelated workspaces. This task creates
no global instructions and changes neither current bootloader.

Candidate shared bootloader wording, to adopt only with honest implementation status:

> For each repository lookup, load the applicable design, registered meaning, source,
> consumers and evidence. Resolve every asserted mapping term and qualifier. Certify a
> mapping only when its concept definition entails the assertion, its executable predicate
> equals the asserted rule on the declared domain, and its artifact SGR clears the
> registered threshold. Preserve unresolved atoms as named debt with stable sentence IDs;
> debt does not count as closure. Retrieve verified truth records and validate any new
> composition. Report the harness-computed response TRUTH separately from closure over
> the independently enumerated required assertions. Emit a same-turn P1 for established
> reader-meaning changes and a blocking P0 when equivalence cannot be proved; otherwise
> emit no semantic alert. Missing machinery or denominator means UNMEASURED. Never invent
> proof, IDs, evidence, or percentages. Follow the existing construction and authority rules.

## 16. Decisions reserved for implementation

- Freeze the first inventory snapshot and required-assertion catalogue, then expand to
  the complete repository without losing open items from the denominator.
- Select existing authorities to extend and establish schemas/locations for missing records.
- Register artifact-type thresholds, weights, assertion classes and admissible proof methods.
- Establish supported proof domains and the workflow for unsupported equivalence questions.
- Assign debt ownership and audit the referenced CRT document to reconcile its debt counts.
- Select the actual Codex instruction target and migrate current instruction consumers.

These decisions do not block review of this document. They block the relevant future
implementation or certification step. Document delivery is not lookup closure.

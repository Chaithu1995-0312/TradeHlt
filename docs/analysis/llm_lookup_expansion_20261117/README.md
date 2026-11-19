# Lookup template review and set expansion

**Denominator: NOT_FROZEN. Lookup closure: UNMEASURED.**

Reviewed all **55** original template groups; **36** needed amendments. The revision
adds **26,200** unique requirements, producing **130,285** effective requirement slots
when combined with the original inventory. These are requirements, not verified facts.

Expanded the candidate sets into **64,255 source-linked member observations** and
one unassessed membership obligation per observation. Source references, declared
parameters and AST occurrences do not establish semantic membership or completeness.

Read [the review](review.md) for findings, limits and the freeze decision. Exact counts,
hashes and extraction diagnostics are in [manifest.json](manifest.json).

## Artifacts

| Artifact | Purpose |
|---|---|
| template_review.json | All 55 groups, reviewed meaning units, original question, amendments and review limits |
| amended_rules.json | Version 2 decomposition, collection types and required tuple roles |
| amendments.jsonl | Added subject/facet requirements and additional links to existing shared requirements |
| parent_amendments.jsonl | Original-question hashes and per-parent revision lineage |
| set_requirements.jsonl | Every collection requirement, concrete members, extraction scope and unresolved completeness |
| members.jsonl | Registry declarations and AST/text candidates with source locators and hashes |
| member_obligations.jsonl | One unassessed membership requirement per candidate observation |
| manifest.json | Pinned inputs, outputs, source drift, counts, controls and freeze blockers |
| generation.md | Reproducible extraction and separate read-only artifact audit |

The original inventory and atomization snapshots are preserved. To read the effective
candidate inventory, union original atoms with the amendments by atom_id, merge parent_ids,
and apply the object types in amended_rules.json. Overlay rows are not all new IDs.
Never add row counts without this union: 69 overlay rows refer to existing shared atoms.

Collection completeness and individual membership are different obligations. An empty
declared projection is scoped to that source list or AST view; an unresolved set has
unknown membership. Neither is a verified semantic empty set. Member requirements are
additional candidates, not a released TRUTH or lookup denominator.

The recipe excludes broad cross-file name matching, config leaf-name matching and
file-level design mentions attributed to individual symbols. Remaining occurrences
retain their explicit candidate classification. No runtime code or agent bootloader
is changed by these artifacts.


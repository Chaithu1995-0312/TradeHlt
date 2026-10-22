# Plan — Adjudicate & register all four atlas review rounds into the FM system

## Context
`HtmlArtifacts/canonical_feature_atlas.html` holds four rounds of model naming reviews for the
121 registered FM ids (FM-001…FM-139). It is a collection surface only (statuses
`PROPOSALS_UNADJUDICATED` / `COLLECTION_ONLY`). The user wants every reviewed name, its meaning,
its submitted formula text and its reviewer/round provenance preserved in the FM system, with
names classified as alias of an existing identity, distinct identity, or unresolved — without
per-feature approval and without changing runtime behaviour or vector slots.

Measured inventory (extracted from atlas lines 46/50/51/52/53 + round-1 `*ByFm` maps):

| Round | Gemini | ChatGPT | Grok | DeepSeek | Formula text |
|---|---|---|---|---|---|
| 1 | 111 | 111 | 111 | 79 | none recorded (`NOT_RECORDED`) |
| 2 | 121 | 121 (Codex-authored) | 121 | 121 | yes |
| 3 | 121 | not submitted | 121 (names only) | 121 | Gemini/DeepSeek |
| 4 | 71 `PARTIAL_SUMMARY` + grouped ranges + unkeyed "Other names…etc." | not submitted | 121 | 121 | DeepSeek/Grok |

= **1,572 submitted entries**, 1,122 exact strings, **1,030 normalized names**; 116 already
registered on the same FM. Collisions found up front: 4 names proposed for two FMs
(e.g. `order_block_signed_atr_distance` → FM-075 and FM-130; `candle_range_in_absolute_atr` →
FM-024 and FM-028), 16 names that would shadow another FM's existing key/alias, and one
pre-existing key overlap (`upper_wick_ratio`/`lower_wick_ratio` = FM-011/012 compositions **and**
FM-103/104 vector slots, which differ in zero-range behaviour).

Existing mechanism (precedent commit `5f8a06af`): flat `aliases:` list on the ontology FM entry,
read-side only, never emitted; a genuinely different quantity gets a new FM id with an impl in
`src/features/registry/derived_registry.py`, `active: false`, no vector slot (FM-130..139 raw ATR
distance); an undefined concept becomes a `canonical_unknowns` UNK node (UNK-008). That commit
stored no reviewer/round provenance and no exact wording — this plan adds that.

## Approach

### 1. Provenance ledger (new companion registry, authoritative for review names)
`configs/formulas/fm_review_ledger.yaml` — loaded/validated by `features.registry`, sibling of
`concept_contracts.yaml`. Keeps ~1.6k records out of the frozen, concurrently-edited ontology
sections; the ontology carries only the resulting aliases/identities.

- Header: per round → date, source (atlas line/source_file, sha256 where supplied), status,
  reviewer roster with `SUBMITTED | PARTIAL_SUMMARY | REVIEWER_NOT_SUBMITTED`.
- One record per (round, reviewer, fm_id) cell, **including empty cells** so missing submissions
  stay distinguishable:
  `round, reviewer, author(if stated), fm_id, collection: SUBMITTED|ENTRY_NOT_SUPPLIED|REVIEWER_NOT_SUBMITTED,
  exact_name (verbatim), normalized_alias, submitted_formula (verbatim | NOT_RECORDED | null),
  semantic: ALIAS_OF_EXISTING | CANONICAL_NAME | DISTINCT_IDENTITY | UNRESOLVED,
  bound_id (FM-/SEM-/UNK- or null), rationale, blocker (UNRESOLVED only: exact missing info)`.
- Unkeyed round-4 Gemini material (grouped ranges `FM-075–082: *_distance_tanh …`, "Other names
  … etc.", missing CSV) → `UNRESOLVED` records with `fm_id: null` and blockers
  "no per-FM name supplied" / "list truncated ('etc.'), CSV not attached". Mechanical exact matches
  to existing names are recorded as evidence only, never as a binding.

### 2. Classification rubric (applied per FM, all names of that FM read together)
Compare each name + submitted formula against the registered formula, units, normalization,
window, direction/sign, availability timing, absence/zero behaviour, encoding.
- **Same quantity, wording explains it** → `ALIAS_OF_EXISTING`; `normalized_alias` (lowercase
  snake tokens) added to that FM's `aliases:`; if it equals the key/vector_key → `CANONICAL_NAME`.
  Several exact spellings normalizing to one alias each keep their own record.
- **Real difference** (e.g. FM-045 "delayed_swing_high_flag" = flag not price; FM-027
  "retracement_fraction"/"penetration" read against the F-117 kept-share defect; un-squashed vs
  tanh distances) → bind to an existing identity that already is that quantity (e.g. FM-096,
  FM-130..139), else register a new identity: FM-140+ in the owning section with formula + impl
  reusing registered deps/impls, `active: false`, no `vector_key`, parity test (pattern of
  `features/smc/raw_distance.py`). If no faithful impl exists from registered inputs →
  declaration-only SEM node (pattern SEM-040: formula text, `producers: []`).
- **Truncated/prose-only/contradictory/ambiguous** (e.g. "Causal centered rolling-max swing high",
  a name colliding across FMs, `upper_wick_ratio` FM-011 vs FM-103) → `UNRESOLVED` with blocker;
  no alias registered anywhere.
- Alias admission guard: an alias is written only if it maps to exactly one identity across all
  rounds and does not equal any other FM's key, vector_key or alias.
- Escalate to the user only if a submission's intended quantity materially forks and source
  evidence can't settle it; otherwise keep UNRESOLVED and continue.

Order of work: `source_inputs` (FM-085..089) → `primitives` → `feature_compositions` →
`derived_metrics` → `migration_candidates` → `rolling_indicators` → `temporal_context` →
`structural_states`. Ledger skeleton is generated once from the atlas by a scratchpad script;
adjudication is filled per section.

### 3. Ontology / registry edits
- `configs/formulas/market_ontology.yaml`: append aliases (comment pointing to the ledger);
  new FM/SEM/UNK nodes. Concurrent uncommitted WIP exists in this file (regimes SEM-039/040,
  FM-051/052 aliases) — edit around it, never revert it; commit only on request, staging own hunks.
- `src/features/registry/review_ledger.py` (or within `registry/__init__.py` pattern):
  `load_review_ledger()`, `validate_review_ledger()` — schema, enums, every non-null `bound_id`
  exists, every `ALIAS_OF_EXISTING` alias present on its FM, global alias uniqueness across **all**
  FM sections (feature_surface_query only indexes 3 sections), UNRESOLVED ⇒ non-empty blocker,
  no alias for UNRESOLVED names, pre-existing key overlap listed as an explicit exception.
- New impls (if any) in `derived_math.py`/feature module + `derived_registry.py` entry.
- `validate_registry()` / `validate_semantic_registry()` must stay `[]`.

### 4. Atlas, docs, governance
- Atlas: embed `<script id="fm-review-adjudication" type="application/json">` generated from the
  ledger; review-ledger rows show semantic status / bound id / blocker; formulas list gains any
  new FM ids. Round data blocks unchanged (collection stays separate from acceptance).
  `HtmlArtifacts/fm_id_values.html`: add rows for new FM ids only.
- Docs: `docs/reference/schemas.md` (ledger schema section), `docs/memory/feature-memory.md`
  pointer; topic doc if one covers feature naming (§6.4).
- Construction protocol: `docs/governance/build_manifests/CH-fm-review-adjudication-20261015.impact.json`
  (classes FEATURE_IDENTITY_CHANGE, DERIVED_METRIC_CHANGE if new impls, SEMANTIC_REGISTRY_CHANGE)
  → completion manifest → `construction_protocol.py validate-completion`.
- Regenerate geometry census / adjudication only if the FEATURE_IDENTITY_CHANGE checks require it.
- SESSION LOG entry in `assistant_project.md`. No findings change (no conclusion validated/overturned).

## Critical files
`configs/formulas/market_ontology.yaml`, new `configs/formulas/fm_review_ledger.yaml`,
`src/features/registry/__init__.py` (+ new `review_ledger.py`), `src/features/registry/derived_registry.py`,
`src/features/derived_math.py` (only if new formulas), `HtmlArtifacts/canonical_feature_atlas.html`,
`HtmlArtifacts/fm_id_values.html`, `docs/reference/schemas.md`, new `tests/governance/test_fm_review_ledger.py`.

## Verification
1. Baseline first: `venv/Scripts/python.exe scripts/maintenance/check_governance_invariants.py --all`
   (record pre-existing reds).
2. New floor `tests/governance/test_fm_review_ledger.py`: re-extracts every (round, reviewer,
   fm_id, exact_name) cell from the atlas and asserts 1:1 coverage with the ledger (1,572
   submitted + every empty cell + unkeyed round-4 material); validator returns `[]`; alias
   collision cases above are UNRESOLVED/redirected, not aliased.
3. `validate_registry()==[]`, `validate_semantic_registry()==[]`; `tests/test_formula_registry.py`,
   `test_feature_lineage.py`, `test_geometry_census.py`, `test_gate2b_closure.py`,
   `test_semantic_registry.py`, `test_feature_surface_query.py`, `test_feature_math_lint.py`.
4. Parity tests for any new FM impl (independent recompute on XAUUSD slice).
5. Runtime unchanged: `SCHEMA_HASH`/`FEATURE_ORDER_HASH` and XAUUSD vector freeze-pin test
   unchanged; params hash unchanged.
6. Governance floor re-run: no new reds vs baseline; `construction_protocol.py validate-completion`.
7. Open atlas in the browser pane: adjudication panel renders, counts match the ledger.

Deliverable report: per round × reviewer counts by collection/semantic status; aliases added per
FM; new identities; unresolved list with blockers; validation results; remaining work.

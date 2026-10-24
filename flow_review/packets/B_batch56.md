
============================== PACKET B-0068 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0068 (tier B) - root governance.provenance_derivation:d1_contract_content_hash
- Intended behaviour (spec):
  [governance.provenance_derivation] (authority: src/governance/provenance_derivation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_derivation.py — the backfill engine (MPA v1, Phase 3).
  - **The rule this module exists to obey:** backfill writes `DERIVED` or `ATTESTED`. It NEVER writes `EXPLICIT`, and it never converts a recorded UNKNOWN into anything. An unresolvable slot is OMITTED, and the omission is the result.
  - That is the 2026-08-26 audit's cardinal rule — *"GAPS ARE THE RESULT. No edge is backfilled, guessed, or filled from a sibling artifact"* — honoured rather than argued with. The audit measures the ORIGINAL records and is not modified; this module writes a SEPARATE, additive ledger of links a named rule or a named person stands behind. Two instruments. The audit's UNKNOWN percentages stay byte-identical after a backfill run, and `tests/test_provenance_ledger.py` asserts exactly that.
  - **Every rule is named, versioned, and re-runnable.** A DERIVED binding carries `rule_id` + `rule_version` + the inputs it consumed, so anyone can re-compute it and get the same answer. A rule that cannot be re-run is a guess wearing a label, and `provenance_record._validate_binding` rejects a binding naming an unregistered rule.
  - **Rules are not equally strong, and the weak ones say so.** D3/D4 reconstruct a hypothesis through `hypothesis_registry`, whose 18-of-20 records were authored on 2026-07-03 about work already completed. Reproducible is not contemporaneous. Those bindings carry that caveat in their `derivation.inputs` so a reader cannot mistake a reconstruction for a record.
  [governance.provenance_resolver] (authority: src/governance/provenance_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_resolver.py — read-only slot resolution over the EXISTING record systems (Phase 2).
  - Answers, for one claim-bearing decision, "what does its own record already say?" — without writing anything and without touching the findings architecture. The resolver only ever produces EXPLICIT bindings or nothing: it reports what a subject literally carries. Backfill (DERIVED/ATTESTED) is a separate module, `provenance_derivation.py`, so the two can never be confused.
  - Result shape deliberately mirrors `src/validation_access/ladder.py` (`RungResult` / `LadderResult`): per-slot `status` + `summary` + `details` + `blockers` + `evidence_paths`, and an `overall_status` with an `authority_note`. Reusing that shape means an operator reading a provenance chain reads the same object they already read for the validation ladder.
  - Sources, all pre-existing and unmodified:
  - FINDING docs/current-findings.md (Contract: / Family: / Evidence:) DECISION docs/governance/build_manifests/*.impact.json (objective / affected_files) PROMOTION configs/promotion_log.jsonl (10 keys, ZERO evidence binding) CLOSURE docs/governance/closure_authority_index.json (authoritative_artifact)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): d1_contract_content_hash -> contract_ids_and_hashes -> _rel -> _rule
- Called from: governance.provenance_derivation:d2_execution_by_contract, governance.provenance_derivation:d3_hypothesis_backlink, governance.provenance_derivation:d4_family_claim_cell, governance.provenance_derivation:d5_manifest_affected_files, governance.provenance_resolver:resolve_closure

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_derivation:d1_contract_content_hash  (src/governance/provenance_derivation.py:66-90)
   66| def d1_contract_content_hash(subject_type: str, subject_id: str,
   67|                              chain: R.ChainResult) -> Optional[dict]:
   68|     """A bare 64-hex `Contract:` resolves to the sealed instance whose FILE bytes hash to it.
   69| 
   70|     Proven exactly on this repository: all six bare-sha256 Contract fields (F-081, F-090..F-094)
   71|     matched a sealed instance byte-for-byte. The audit reported them as resolving to nothing only
   72|     because its extractor resolves by ID; the links were exact the whole time.
   73|     """
   74|     if subject_type != "FINDING":
   75|         return None
   76|     slot = chain.slots["contract"]
   77|     sha = slot.details.get("sha256")
   78|     if not sha:
   79|         return None
   80|     _, by_hash = R.contract_ids_and_hashes()
   81|     cid = by_hash.get(sha)
   82|     if not cid:
   83|         return None
   84|     ids, _ = R.contract_ids_and_hashes()
   85|     return build_binding(
   86|         slot="contract", target_id=cid, resolution=DERIVED, resolves=True,
   87|         witness=sha,
   88|         target_sha256=sha,
   89|         derivation=_rule("D1_CONTRACT_CONTENT_HASH", [f"sha256({ids[cid]})=={sha}"]),
   90|     )

### governance.provenance_resolver:contract_ids_and_hashes  (src/governance/provenance_resolver.py:151-167)
  151| def contract_ids_and_hashes() -> tuple[dict[str, str], dict[str, str]]:
  152|     """({contract_id: rel_path}, {content_sha256: contract_id}) over every MC-*/MP-* on disk."""
  153|     ids: dict[str, str] = {}
  154|     hashes: dict[str, str] = {}
  155|     if not MC_DIR.is_dir():
  156|         return ids, hashes
  157|     for p in sorted(MC_DIR.rglob("*.json")):
  158|         try:
  159|             raw = p.read_bytes()
  160|             body = json.loads(raw.decode("utf-8"))
  161|         except (OSError, ValueError):
  162|             continue
  163|         cid = body.get("contract_id") or body.get("profile_id")
  164|         if isinstance(cid, str) and cid.startswith(("MC-", "MP-")):
  165|             ids[cid] = _rel(p)
  166|             hashes[hashlib.sha256(raw).hexdigest()] = cid
  167|     return ids, hashes

### governance.provenance_derivation:_rule  (src/governance/provenance_derivation.py:55-60)
   55| def _rule(rule_id: str, inputs: list[str], caveat: str = "") -> dict:
   56|     """Assemble the derivation block. `rule_version` comes from the registry, never the caller."""
   57|     block = {"rule_id": rule_id, "rule_version": DERIVATION_RULES[rule_id], "inputs": list(inputs)}
   58|     if caveat:
   59|         block["caveat"] = caveat
   60|     return block
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_record:build_binding  src/governance/provenance_record.py:149  `def build_binding(`  - Assemble one validated slot binding. `target_kind` is derived from the slot, never passed.
TRIVIAL (omitted, <= 4 lines): _rel

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET B-0069 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0069 (tier B) - root governance.provenance_derivation:d3_hypothesis_backlink
- Intended behaviour (spec):
  [governance.provenance_derivation] (authority: src/governance/provenance_derivation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_derivation.py — the backfill engine (MPA v1, Phase 3).
  - **The rule this module exists to obey:** backfill writes `DERIVED` or `ATTESTED`. It NEVER writes `EXPLICIT`, and it never converts a recorded UNKNOWN into anything. An unresolvable slot is OMITTED, and the omission is the result.
  - That is the 2026-08-26 audit's cardinal rule — *"GAPS ARE THE RESULT. No edge is backfilled, guessed, or filled from a sibling artifact"* — honoured rather than argued with. The audit measures the ORIGINAL records and is not modified; this module writes a SEPARATE, additive ledger of links a named rule or a named person stands behind. Two instruments. The audit's UNKNOWN percentages stay byte-identical after a backfill run, and `tests/test_provenance_ledger.py` asserts exactly that.
  - **Every rule is named, versioned, and re-runnable.** A DERIVED binding carries `rule_id` + `rule_version` + the inputs it consumed, so anyone can re-compute it and get the same answer. A rule that cannot be re-run is a guess wearing a label, and `provenance_record._validate_binding` rejects a binding naming an unregistered rule.
  - **Rules are not equally strong, and the weak ones say so.** D3/D4 reconstruct a hypothesis through `hypothesis_registry`, whose 18-of-20 records were authored on 2026-07-03 about work already completed. Reproducible is not contemporaneous. Those bindings carry that caveat in their `derivation.inputs` so a reader cannot mistake a reconstruction for a record.
  [governance.provenance_resolver] (authority: src/governance/provenance_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_resolver.py — read-only slot resolution over the EXISTING record systems (Phase 2).
  - Answers, for one claim-bearing decision, "what does its own record already say?" — without writing anything and without touching the findings architecture. The resolver only ever produces EXPLICIT bindings or nothing: it reports what a subject literally carries. Backfill (DERIVED/ATTESTED) is a separate module, `provenance_derivation.py`, so the two can never be confused.
  - Result shape deliberately mirrors `src/validation_access/ladder.py` (`RungResult` / `LadderResult`): per-slot `status` + `summary` + `details` + `blockers` + `evidence_paths`, and an `overall_status` with an `authority_note`. Reusing that shape means an operator reading a provenance chain reads the same object they already read for the validation ladder.
  - Sources, all pre-existing and unmodified:
  - FINDING docs/current-findings.md (Contract: / Family: / Evidence:) DECISION docs/governance/build_manifests/*.impact.json (objective / affected_files) PROMOTION configs/promotion_log.jsonl (10 keys, ZERO evidence binding) CLOSURE docs/governance/closure_authority_index.json (authoritative_artifact)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): d3_hypothesis_backlink -> hypotheses
- Called from: governance.provenance_resolver:resolve_closure, governance.provenance_resolver:resolve_decision, governance.provenance_resolver:resolve_finding, governance.provenance_resolver:resolve_promotion

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_derivation:d3_hypothesis_backlink  (src/governance/provenance_derivation.py:133-149)
  133| def d3_hypothesis_backlink(subject_type: str, subject_id: str,
  134|                            chain: R.ChainResult) -> Optional[dict]:
  135|     """`hypothesis_registry.findings[]` names this finding, but the finding never cited the H-id."""
  136|     if subject_type != "FINDING":
  137|         return None
  138|     if chain.slots["hypothesis"].bindings:
  139|         return None  # already EXPLICIT — never overwrite a stronger class
  140|     for h in R.hypotheses():
  141|         if subject_id in (h.get("findings") or []):
  142|             return build_binding(
  143|                 slot="hypothesis", target_id=str(h["id"]), resolution=DERIVED, resolves=True,
  144|                 witness=f"hypothesis_registry[{h['id']}].findings contains {subject_id}",
  145|                 derivation=_rule("D3_HYPOTHESIS_BACKLINK",
  146|                                  [f"data/hypothesis_registry.jsonl:{h['id']}"],
  147|                                  _BACKSEED_CAVEAT),
  148|             )
  149|     return None

### governance.provenance_resolver:hypotheses  (src/governance/provenance_resolver.py:190-206)
  190| def hypotheses() -> list[dict]:
  191|     try:
  192|         text = HYPOTHESIS_REGISTRY.read_text(encoding="utf-8")
  193|     except OSError:
  194|         return []
  195|     rows = []
  196|     for raw in text.splitlines():
  197|         raw = raw.strip()
  198|         if not raw:
  199|             continue
  200|         try:
  201|             rec = json.loads(raw)
  202|         except ValueError:
  203|             continue
  204|         if isinstance(rec, dict) and str(rec.get("id", "")).startswith("H-"):
  205|             rows.append(rec)
  206|     return rows
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_record:build_binding  src/governance/provenance_record.py:149  `def build_binding(`  - Assemble one validated slot binding. `target_kind` is derived from the slot, never passed.
- governance.provenance_derivation:_rule  src/governance/provenance_derivation.py:55  `def _rule(rule_id: str, inputs: list[str], caveat: str = "") -> dict:`  - Assemble the derivation block. `rule_version` comes from the registry, never the caller.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET B-0070 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0070 (tier B) - root governance.provenance_derivation:d4_family_claim_cell
- Intended behaviour (spec):
  [governance.provenance_derivation] (authority: src/governance/provenance_derivation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_derivation.py — the backfill engine (MPA v1, Phase 3).
  - **The rule this module exists to obey:** backfill writes `DERIVED` or `ATTESTED`. It NEVER writes `EXPLICIT`, and it never converts a recorded UNKNOWN into anything. An unresolvable slot is OMITTED, and the omission is the result.
  - That is the 2026-08-26 audit's cardinal rule — *"GAPS ARE THE RESULT. No edge is backfilled, guessed, or filled from a sibling artifact"* — honoured rather than argued with. The audit measures the ORIGINAL records and is not modified; this module writes a SEPARATE, additive ledger of links a named rule or a named person stands behind. Two instruments. The audit's UNKNOWN percentages stay byte-identical after a backfill run, and `tests/test_provenance_ledger.py` asserts exactly that.
  - **Every rule is named, versioned, and re-runnable.** A DERIVED binding carries `rule_id` + `rule_version` + the inputs it consumed, so anyone can re-compute it and get the same answer. A rule that cannot be re-run is a guess wearing a label, and `provenance_record._validate_binding` rejects a binding naming an unregistered rule.
  - **Rules are not equally strong, and the weak ones say so.** D3/D4 reconstruct a hypothesis through `hypothesis_registry`, whose 18-of-20 records were authored on 2026-07-03 about work already completed. Reproducible is not contemporaneous. Those bindings carry that caveat in their `derivation.inputs` so a reader cannot mistake a reconstruction for a record.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): d4_family_claim_cell -> d6_finding_evidence_paths [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_derivation:d4_family_claim_cell  (src/governance/provenance_derivation.py:152-179)
  152| def d4_family_claim_cell(subject_type: str, subject_id: str,
  153|                          chain: R.ChainResult) -> Optional[dict]:
  154|     """An `RF-*` family cell's `claims[]` names this finding — a family-level QUESTION, not an H-*.
  155| 
  156|     Weaker than D3 and typed as such: the target is `RF-<family>.<layer>`, never an `H-*`, because
  157|     a research family poses a question and does not state a falsifiable hypothesis.
  158|     """
  159|     if subject_type != "FINDING" or chain.slots["hypothesis"].bindings:
  160|         return None
  161|     try:
  162|         reg = json.loads(R.FAMILY_REGISTRY.read_text(encoding="utf-8"))
  163|     except (OSError, ValueError):
  164|         return None
  165|     for fam in reg.get("families") or []:
  166|         for layer, cell in (fam.get("cells") or {}).items():
  167|             if subject_id in (cell.get("claims") or []):
  168|                 target = f"{fam['family_id']}.{layer}"
  169|                 return build_binding(
  170|                     slot="hypothesis", target_id=target, resolution=DERIVED, resolves=True,
  171|                     witness=f"research_family_registry[{target}].claims contains {subject_id}",
  172|                     derivation=_rule(
  173|                         "D4_FAMILY_CLAIM_CELL",
  174|                         [f"docs/governance/research_family_registry.json:{target}"],
  175|                         "A family cell poses a QUESTION about an object; it is not a falsifiable "
  176|                         "hypothesis. Weaker than D3.",
  177|                     ),
  178|                 )
  179|     return None

### governance.provenance_derivation:d6_finding_evidence_paths  (src/governance/provenance_derivation.py:210-219)
  210| def d6_finding_evidence_paths(subject_type: str, subject_id: str,
  211|                               chain: R.ChainResult) -> list[dict]:
  212|     """Tracked evidence paths in a finding's block that the EXPLICIT pass did not already bind.
  213| 
  214|     Untracked paths are NOT bound: 39 of 374 finding evidence refs point at nothing from any other
  215|     clone, and a derived binding to one would assert a link that does not exist off this machine.
  216|     """
  217|     if subject_type != "FINDING" or chain.slots["evidence"].bindings:
  218|         return []
  219|     return []  # the EXPLICIT pass already scans the block; nothing further is derivable
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_record:build_binding  src/governance/provenance_record.py:149  `def build_binding(`  - Assemble one validated slot binding. `target_kind` is derived from the slot, never passed.
- governance.provenance_derivation:_rule  src/governance/provenance_derivation.py:55  `def _rule(rule_id: str, inputs: list[str], caveat: str = "") -> dict:`  - Assemble the derivation block. `rule_version` comes from the registry, never the caller.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET B-0071 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0071 (tier B) - root governance.provenance_derivation:d5_manifest_affected_files
- Intended behaviour (spec):
  [governance.provenance_derivation] (authority: src/governance/provenance_derivation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_derivation.py — the backfill engine (MPA v1, Phase 3).
  - **The rule this module exists to obey:** backfill writes `DERIVED` or `ATTESTED`. It NEVER writes `EXPLICIT`, and it never converts a recorded UNKNOWN into anything. An unresolvable slot is OMITTED, and the omission is the result.
  - That is the 2026-08-26 audit's cardinal rule — *"GAPS ARE THE RESULT. No edge is backfilled, guessed, or filled from a sibling artifact"* — honoured rather than argued with. The audit measures the ORIGINAL records and is not modified; this module writes a SEPARATE, additive ledger of links a named rule or a named person stands behind. Two instruments. The audit's UNKNOWN percentages stay byte-identical after a backfill run, and `tests/test_provenance_ledger.py` asserts exactly that.
  - **Every rule is named, versioned, and re-runnable.** A DERIVED binding carries `rule_id` + `rule_version` + the inputs it consumed, so anyone can re-compute it and get the same answer. A rule that cannot be re-run is a guess wearing a label, and `provenance_record._validate_binding` rejects a binding naming an unregistered rule.
  - **Rules are not equally strong, and the weak ones say so.** D3/D4 reconstruct a hypothesis through `hypothesis_registry`, whose 18-of-20 records were authored on 2026-07-03 about work already completed. Reproducible is not contemporaneous. Those bindings carry that caveat in their `derivation.inputs` so a reader cannot mistake a reconstruction for a record.
  [governance.provenance_record] (authority: src/governance/provenance_record.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_record.py — the Provenance Spine's append-only record (MPA v1, Phase 1).
  - Closes the hole the 2026-08-26 research-DAG audit measured: the repository had no PLACE to record why a decision was made. Provenance lived as free text scattered across artifacts never designed to carry it, so `originating_measurement_basis` was 100% UNKNOWN and `DECISION_PROMOTION` — the only surface that changes what production runs — was 96.67% UNKNOWN.
  - A record binds one claim-bearing decision to four typed slots:
  - EVIDENCE · HYPOTHESIS · MEASUREMENT CONTRACT · MEASUREMENT EXECUTION
  - **The contract/execution split is the point.** The audit had ONE `originating_measurement_basis` slot, so naming a contract and running it were indistinguishable (its `U4_DECLARED_NOT_EXECUTED` rule fired 56 times). Separating them makes "declared but never executed" a queryable state instead of a footnote — the same F-083 defect class, promoted to a first-class field.
  [governance.provenance_resolver] (authority: src/governance/provenance_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_resolver.py — read-only slot resolution over the EXISTING record systems (Phase 2).
  - Answers, for one claim-bearing decision, "what does its own record already say?" — without writing anything and without touching the findings architecture. The resolver only ever produces EXPLICIT bindings or nothing: it reports what a subject literally carries. Backfill (DERIVED/ATTESTED) is a separate module, `provenance_derivation.py`, so the two can never be confused.
  - Result shape deliberately mirrors `src/validation_access/ladder.py` (`RungResult` / `LadderResult`): per-slot `status` + `summary` + `details` + `blockers` + `evidence_paths`, and an `overall_status` with an `authority_note`. Reusing that shape means an operator reading a provenance chain reads the same object they already read for the validation ladder.
  - Sources, all pre-existing and unmodified:
  - FINDING docs/current-findings.md (Contract: / Family: / Evidence:) DECISION docs/governance/build_manifests/*.impact.json (objective / affected_files) PROMOTION configs/promotion_log.jsonl (10 keys, ZERO evidence binding) CLOSURE docs/governance/closure_authority_index.json (authoritative_artifact)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): d5_manifest_affected_files -> tracked_paths -> _is_evidence -> _sha256
- Called from: governance.provenance_resolver:_resolve_contract, governance.provenance_resolver:_resolve_evidence, governance.provenance_resolver:resolve_closure, governance.provenance_resolver:resolve_decision, governance.provenance_resolver:resolve_finding

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_derivation:d5_manifest_affected_files  (src/governance/provenance_derivation.py:185-207)
  185| def d5_manifest_affected_files(subject_type: str, subject_id: str,
  186|                                chain: R.ChainResult) -> list[dict]:
  187|     """Evidence-class, git-tracked paths in a manifest's `affected_files[]` that were not cited."""
  188|     if subject_type != "DECISION" or chain.slots["evidence"].bindings:
  189|         return []
  190|     path = R.MANIFEST_DIR / f"{subject_id}.impact.json"
  191|     try:
  192|         body = json.loads(path.read_text(encoding="utf-8"))
  193|     except (OSError, ValueError):
  194|         return []
  195|     tracked = tracked_paths()
  196|     out = []
  197|     for rel in body.get("affected_files") or []:
  198|         p = str(rel).replace("\\", "/")
  199|         if not R._is_evidence(p) or p not in tracked:
  200|             continue
  201|         out.append(build_binding(
  202|             slot="evidence", target_id=p, resolution=DERIVED, resolves=True, witness=p,
  203|             target_sha256=_sha256(_ROOT / p),
  204|             derivation=_rule("D5_MANIFEST_AFFECTED_FILES",
  205|                              [f"{subject_id}.impact.json:affected_files"]),
  206|         ))
  207|     return out

### governance.provenance_record:tracked_paths  (src/governance/provenance_record.py:125-143)
  125| def tracked_paths(root: Path = _ROOT) -> frozenset[str]:
  126|     """Every git-TRACKED path, as forward-slash repo-relative strings.
  127| 
  128|     Deliberately `git ls-files`, not a filesystem walk: an untracked evidence path points at
  129|     nothing from any other clone. Same instrument as
  130|     `measurement_result_log.scanned_instance_paths` and the findings evidence-resolvability gate —
  131|     the F-071 class this repository keeps re-encountering. This session found MC-ASYM and
  132|     MC-MRPRIOR untracked and therefore invisible to the F-083 gate; that must not recur here.
  133| 
  134|     Fails CLOSED to an empty set: with no git, nothing resolves, rather than everything.
  135|     """
  136|     try:
  137|         out = subprocess.run(
  138|             ["git", "ls-files"], capture_output=True, text=True, timeout=120,
  139|             check=False, cwd=root,
  140|         ).stdout
  141|     except (OSError, subprocess.SubprocessError):
  142|         return frozenset()
  143|     return frozenset(line.strip().replace("\\", "/") for line in out.splitlines() if line.strip())
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_record:build_binding  src/governance/provenance_record.py:149  `def build_binding(`  - Assemble one validated slot binding. `target_kind` is derived from the slot, never passed.
- governance.provenance_derivation:_rule  src/governance/provenance_derivation.py:55  `def _rule(rule_id: str, inputs: list[str], caveat: str = "") -> dict:`  - Assemble the derivation block. `rule_version` comes from the registry, never the caller.
TRIVIAL (omitted, <= 4 lines): _is_evidence, _sha256

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET B-0072 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0072 (tier B) - root governance.provenance_derivation:derive
- Intended behaviour (spec):
  [governance.provenance_derivation] (authority: src/governance/provenance_derivation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_derivation.py — the backfill engine (MPA v1, Phase 3).
  - **The rule this module exists to obey:** backfill writes `DERIVED` or `ATTESTED`. It NEVER writes `EXPLICIT`, and it never converts a recorded UNKNOWN into anything. An unresolvable slot is OMITTED, and the omission is the result.
  - That is the 2026-08-26 audit's cardinal rule — *"GAPS ARE THE RESULT. No edge is backfilled, guessed, or filled from a sibling artifact"* — honoured rather than argued with. The audit measures the ORIGINAL records and is not modified; this module writes a SEPARATE, additive ledger of links a named rule or a named person stands behind. Two instruments. The audit's UNKNOWN percentages stay byte-identical after a backfill run, and `tests/test_provenance_ledger.py` asserts exactly that.
  - **Every rule is named, versioned, and re-runnable.** A DERIVED binding carries `rule_id` + `rule_version` + the inputs it consumed, so anyone can re-compute it and get the same answer. A rule that cannot be re-run is a guess wearing a label, and `provenance_record._validate_binding` rejects a binding naming an unregistered rule.
  - **Rules are not equally strong, and the weak ones say so.** D3/D4 reconstruct a hypothesis through `hypothesis_registry`, whose 18-of-20 records were authored on 2026-07-03 about work already completed. Reproducible is not contemporaneous. Those bindings carry that caveat in their `derivation.inputs` so a reader cannot mistake a reconstruction for a record.
  [governance.provenance_resolver] (authority: src/governance/provenance_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_resolver.py — read-only slot resolution over the EXISTING record systems (Phase 2).
  - Answers, for one claim-bearing decision, "what does its own record already say?" — without writing anything and without touching the findings architecture. The resolver only ever produces EXPLICIT bindings or nothing: it reports what a subject literally carries. Backfill (DERIVED/ATTESTED) is a separate module, `provenance_derivation.py`, so the two can never be confused.
  - Result shape deliberately mirrors `src/validation_access/ladder.py` (`RungResult` / `LadderResult`): per-slot `status` + `summary` + `details` + `blockers` + `evidence_paths`, and an `overall_status` with an `authority_note`. Reusing that shape means an operator reading a provenance chain reads the same object they already read for the validation ladder.
  - Sources, all pre-existing and unmodified:
  - FINDING docs/current-findings.md (Contract: / Family: / Evidence:) DECISION docs/governance/build_manifests/*.impact.json (objective / affected_files) PROMOTION configs/promotion_log.jsonl (10 keys, ZERO evidence binding) CLOSURE docs/governance/closure_authority_index.json (authoritative_artifact)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): derive -> resolve -> d2_execution_by_contract -> executions_by_contract
- Called from: governance.provenance_resolver:resolve_closure, governance.provenance_resolver:resolve_decision, governance.provenance_resolver:resolve_finding, governance.provenance_resolver:resolve_promotion, scripts.governance.provenance_query:_record_one

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_derivation:derive  (src/governance/provenance_derivation.py:243-279)
  243| def derive(subject_type: str, subject_id: str,
  244|            chain: Optional[R.ChainResult] = None) -> dict[str, Any]:
  245|     """Return {slot: binding|[bindings]} for slots the EXPLICIT pass left empty. Never EXPLICIT.
  246| 
  247|     Ordered first-match-wins per slot, mirroring the audit's own classifier design so a slot can
  248|     never accumulate two competing derivations.
  249|     """
  250|     chain = chain or R.resolve(subject_type, subject_id)
  251|     forbidden = FORBIDDEN.get(subject_type, {})
  252|     out: dict[str, Any] = {}
  253| 
  254|     for slot, rule_id, fn in SINGLE_RULES:
  255|         if slot in out or rule_id in forbidden:
  256|             continue
  257|         if chain.slots[slot].bindings:
  258|             continue  # EXPLICIT already present — a weaker class never overwrites a stronger one
  259|         binding = fn(subject_type, subject_id, chain)
  260|         if binding:
  261|             out[slot] = binding
  262| 
  263|     # D2 runs after D1 so a content-hash-derived contract can carry its execution with it.
  264|     if not chain.slots["execution"].bindings and "D2_EXECUTION_BY_CONTRACT" not in forbidden:
  265|         binding = d2_execution_by_contract(
  266|             subject_type, subject_id, chain,
  267|             contract_binding=out.get("contract"),
  268|         )
  269|         if binding:
  270|             out["execution"] = binding
  271| 
  272|     for slot, rule_id, fn in LIST_RULES:
  273|         if slot in out or rule_id in forbidden:
  274|             continue
  275|         bindings = fn(subject_type, subject_id, chain)
  276|         if bindings:
  277|             out[slot] = bindings
  278| 
  279|     return out

### governance.provenance_resolver:resolve  (src/governance/provenance_resolver.py:488-497)
  488| def resolve(subject_type: str, subject_id: str) -> ChainResult:
  489|     dispatch = {
  490|         "FINDING": resolve_finding,
  491|         "DECISION": resolve_decision,
  492|         "PROMOTION": resolve_promotion,
  493|         "CLOSURE": resolve_closure,
  494|     }
  495|     if subject_type not in dispatch:
  496|         raise ValueError(f"unknown subject_type {subject_type!r}")
  497|     return dispatch[subject_type](subject_id)

### governance.provenance_derivation:d2_execution_by_contract  (src/governance/provenance_derivation.py:96-121)
   96| def d2_execution_by_contract(subject_type: str, subject_id: str,
   97|                              chain: R.ChainResult,
   98|                              contract_binding: Optional[dict] = None) -> Optional[dict]:
   99|     """A result-log line for the (possibly D1-derived) contract id proves the run EXECUTED.
  100| 
  101|     Reads `configs/research/measurement_result_log.jsonl` — the one already-wired gate. An absent
  102|     line is NOT an error here: it is the declared-but-unexecuted state, and it is recorded by
  103|     returning None so the slot stays honestly empty.
  104|     """
  105|     binding = contract_binding or (chain.slots["contract"].bindings[0]
  106|                                    if chain.slots["contract"].bindings else None)
  107|     if not binding or not binding.get("resolves"):
  108|         return None
  109|     cid = binding["target_id"]
  110|     found = R.executions_by_contract().get(cid)
  111|     lines = found if found else []
  112|     if not lines:
  113|         return None
  114|     line = lines[-1]
  115|     run_id = str(line.get("run_id"))
  116|     return build_binding(
  117|         slot="execution", target_id=f"MX-{run_id}", resolution=DERIVED, resolves=True,
  118|         witness=f"{cid} run {run_id} mt00={line.get('trust_mt00')}",
  119|         derivation=_rule("D2_EXECUTION_BY_CONTRACT",
  120|                          [f"measurement_result_log.jsonl:{cid}:{run_id}"]),
  121|     )

### governance.provenance_resolver:executions_by_contract  (src/governance/provenance_resolver.py:170-187)
  170| def executions_by_contract() -> dict[str, list[dict]]:
  171|     """{contract_id: [result-log line, ...]} — the MEASUREMENT EXECUTION slot's source."""
  172|     out: dict[str, list[dict]] = {}
  173|     try:
  174|         text = RESULT_LOG.read_text(encoding="utf-8")
  175|     except OSError:
  176|         return out
  177|     for raw in text.splitlines():
  178|         raw = raw.strip()
  179|         if not raw:
  180|             continue
  181|         try:
  182|             rec = json.loads(raw)
  183|         except ValueError:
  184|             continue
  185|         if isinstance(rec, dict) and rec.get("kind") == "MEASUREMENT_RESULT":
  186|             out.setdefault(str(rec.get("contract_id")), []).append(rec)
  187|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_record:build_binding  src/governance/provenance_record.py:149  `def build_binding(`  - Assemble one validated slot binding. `target_kind` is derived from the slot, never passed.
- governance.provenance_derivation:_rule  src/governance/provenance_derivation.py:55  `def _rule(rule_id: str, inputs: list[str], caveat: str = "") -> dict:`  - Assemble the derivation block. `rule_version` comes from the registry, never the caller.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET B-0073 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0073 (tier B) - root governance.provenance_derivation:merged_slots
- Intended behaviour (spec):
  [governance.provenance_derivation] (authority: src/governance/provenance_derivation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_derivation.py — the backfill engine (MPA v1, Phase 3).
  - **The rule this module exists to obey:** backfill writes `DERIVED` or `ATTESTED`. It NEVER writes `EXPLICIT`, and it never converts a recorded UNKNOWN into anything. An unresolvable slot is OMITTED, and the omission is the result.
  - That is the 2026-08-26 audit's cardinal rule — *"GAPS ARE THE RESULT. No edge is backfilled, guessed, or filled from a sibling artifact"* — honoured rather than argued with. The audit measures the ORIGINAL records and is not modified; this module writes a SEPARATE, additive ledger of links a named rule or a named person stands behind. Two instruments. The audit's UNKNOWN percentages stay byte-identical after a backfill run, and `tests/test_provenance_ledger.py` asserts exactly that.
  - **Every rule is named, versioned, and re-runnable.** A DERIVED binding carries `rule_id` + `rule_version` + the inputs it consumed, so anyone can re-compute it and get the same answer. A rule that cannot be re-run is a guess wearing a label, and `provenance_record._validate_binding` rejects a binding naming an unregistered rule.
  - **Rules are not equally strong, and the weak ones say so.** D3/D4 reconstruct a hypothesis through `hypothesis_registry`, whose 18-of-20 records were authored on 2026-07-03 about work already completed. Reproducible is not contemporaneous. Those bindings carry that caveat in their `derivation.inputs` so a reader cannot mistake a reconstruction for a record.
  [governance.provenance_resolver] (authority: src/governance/provenance_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_resolver.py — read-only slot resolution over the EXISTING record systems (Phase 2).
  - Answers, for one claim-bearing decision, "what does its own record already say?" — without writing anything and without touching the findings architecture. The resolver only ever produces EXPLICIT bindings or nothing: it reports what a subject literally carries. Backfill (DERIVED/ATTESTED) is a separate module, `provenance_derivation.py`, so the two can never be confused.
  - Result shape deliberately mirrors `src/validation_access/ladder.py` (`RungResult` / `LadderResult`): per-slot `status` + `summary` + `details` + `blockers` + `evidence_paths`, and an `overall_status` with an `authority_note`. Reusing that shape means an operator reading a provenance chain reads the same object they already read for the validation ladder.
  - Sources, all pre-existing and unmodified:
  - FINDING docs/current-findings.md (Contract: / Family: / Evidence:) DECISION docs/governance/build_manifests/*.impact.json (objective / affected_files) PROMOTION configs/promotion_log.jsonl (10 keys, ZERO evidence binding) CLOSURE docs/governance/closure_authority_index.json (authoritative_artifact)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): merged_slots -> ChainResult.bindings_by_slot [i]
- Called from: scripts.governance.provenance_query:_record_one, scripts.governance.provenance_query:cmd_attest, scripts.governance.provenance_query:cmd_backfill

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_derivation:merged_slots  (src/governance/provenance_derivation.py:282-292)
  282| def merged_slots(chain: R.ChainResult, derived: dict[str, Any]) -> dict[str, Any]:
  283|     """EXPLICIT bindings from the chain, plus DERIVED ones only where the chain had none."""
  284|     merged = chain.bindings_by_slot()
  285|     for slot, value in derived.items():
  286|         existing = merged.get(slot)
  287|         if slot == "evidence":
  288|             if not existing:
  289|                 merged[slot] = value if isinstance(value, list) else [value]
  290|         elif existing is None:
  291|             merged[slot] = value
  292|     return merged

### governance.provenance_resolver:ChainResult.bindings_by_slot  (src/governance/provenance_resolver.py:111-117)
  111|     def bindings_by_slot(self) -> dict[str, Any]:
  112|         """Shape accepted by provenance_record.build_record."""
  113|         out: dict[str, Any] = {}
  114|         for slot in SLOTS:
  115|             found = self.slots[slot].bindings
  116|             out[slot] = found if slot == "evidence" else (found[0] if found else None)
  117|         return out

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


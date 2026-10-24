
============================== PACKET B-0112 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0112 (tier B) - root governance.semantic_query:SemanticIndex.get_boundary
- Intended behaviour (spec):
  [governance.semantic_query] (authority: src/governance/semantic_query.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_query — L5, the Semantic Query Engine.
  - Generalizes ``scripts/governance/feature_surface_query.py`` beyond the feature surface. Where that tool answers questions about a FEATURE, this answers questions about a CONCEPT, a BOUNDARY, a JOURNEY, or an OBJECT, by joining the hand-authored semantic layer to every registry that already exists.
  - Three properties carried over deliberately from the feature-surface prototype:
  - 1. **Every row carries an evidence class.** ``PROVEN`` / ``HEURISTIC`` / ``TEXT_REFERENCE``. An ``Answer`` also reports ``weakest_evidence_class`` so nobody over-trusts the aggregate. 2. **Ambiguity fails closed.** A name that resolves to more than one record raises ``AmbiguousAliasError`` rather than silently picking the first. 3. **A question that cannot be answered honestly returns PARTIAL or UNANSWERABLE**, with the reason attached. Verdicts are never inflated to look complete.
  - ``QUESTION_REGISTRY`` is a CLOSED slug vocabulary — there is no natural-language parsing here, for the same reason CLAUDE.md §3.3 keeps agent planning deterministic.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticIndex.get_boundary -> SemanticIndex.resolve -> SemanticIndex._alias_map -> AmbiguousAliasError.__init__ -> SemanticIndex.get_journey [i] -> SemanticIndex.get_object [i] -> SemanticIndex.search [i] -> SemanticIndex.summary [i]
- Called from: governance.semantic_query:SemanticIndex.get_concept

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_query:SemanticIndex.resolve  (src/governance/semantic_query.py:214-225)
  214|     def resolve(self, text: str) -> str:
  215|         """Name/alias/id -> a single record id. Raises ``AmbiguousAliasError`` on a tie."""
  216|         token = str(text).strip()
  217|         for table in (self.registry.concepts, self.registry.boundaries, self.registry.journeys):
  218|             if token in table:
  219|                 return token
  220|         hits = self._alias_map().get(token.lower(), [])
  221|         if len(hits) == 1:
  222|             return hits[0]
  223|         if len(hits) > 1:
  224|             raise AmbiguousAliasError(text, hits)
  225|         raise KeyError(f"no semantic record matches {text!r}")

### governance.semantic_query:SemanticIndex._alias_map  (src/governance/semantic_query.py:198-212)
  198|     def _alias_map(self) -> dict[str, list[str]]:
  199|         out: dict[str, list[str]] = {}
  200|         for cid, concept in self.registry.concepts.items():
  201|             for key in [concept.get("name", "")] + list(concept.get("aliases") or []):
  202|                 if key:
  203|                     out.setdefault(str(key).strip().lower(), []).append(cid)
  204|         for bid, boundary in self.registry.boundaries.items():
  205|             name = boundary.get("name")
  206|             if name:
  207|                 out.setdefault(str(name).strip().lower(), []).append(bid)
  208|         for jid, journey in self.registry.journeys.items():
  209|             name = journey.get("name")
  210|             if name:
  211|                 out.setdefault(str(name).strip().lower(), []).append(jid)
  212|         return out

### governance.semantic_query:SemanticIndex.search  (src/governance/semantic_query.py:258-265)
  258|     def search(self, text: str) -> list[dict]:
  259|         needle = str(text).strip().lower()
  260|         hits: list[dict] = []
  261|         for record in self.registry.records:
  262|             blob = json.dumps(record, ensure_ascii=False).lower()
  263|             if needle in blob:
  264|                 hits.append({"id": record["id"], "kind": record["kind"], "name": record.get("name")})
  265|         return sorted(hits, key=lambda r: r["id"])

### governance.semantic_query:SemanticIndex.summary  (src/governance/semantic_query.py:267-274)
  267|     def summary(self) -> dict:
  268|         out = dict(self.registry.summary())
  269|         out["objects"] = len(self.objects)
  270|         out["objects_source"] = self.meta.get("objects_source")
  271|         out["warnings"] = self.meta.get("warnings", [])
  272|         out["findings_loaded"] = len(self._findings)
  273|         out["hypotheses_loaded"] = len(self._hypotheses)
  274|         return out
TRIVIAL (omitted, <= 4 lines): SemanticIndex.get_boundary, AmbiguousAliasError.__init__, SemanticIndex.get_journey, SemanticIndex.get_object

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], ?.summary[12]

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


============================== PACKET B-0113 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0113 (tier B) - root governance.semantic_query:SemanticIndex.sources
- Intended behaviour (spec):
  [governance.semantic_query] (authority: src/governance/semantic_query.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_query — L5, the Semantic Query Engine.
  - Generalizes ``scripts/governance/feature_surface_query.py`` beyond the feature surface. Where that tool answers questions about a FEATURE, this answers questions about a CONCEPT, a BOUNDARY, a JOURNEY, or an OBJECT, by joining the hand-authored semantic layer to every registry that already exists.
  - Three properties carried over deliberately from the feature-surface prototype:
  - 1. **Every row carries an evidence class.** ``PROVEN`` / ``HEURISTIC`` / ``TEXT_REFERENCE``. An ``Answer`` also reports ``weakest_evidence_class`` so nobody over-trusts the aggregate. 2. **Ambiguity fails closed.** A name that resolves to more than one record raises ``AmbiguousAliasError`` rather than silently picking the first. 3. **A question that cannot be answered honestly returns PARTIAL or UNANSWERABLE**, with the reason attached. Verdicts are never inflated to look complete.
  - ``QUESTION_REGISTRY`` is a CLOSED slug vocabulary — there is no natural-language parsing here, for the same reason CLAUDE.md §3.3 keeps agent planning deterministic.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticIndex.sources -> SemanticIndex.answer [i] -> _row -> _q_guarantees [i] -> _q_owner [i] -> SemanticIndex.concepts_citing_ontology [i] -> _q_disproved [i] -> _q_authoritative [i]
- Called from: governance.semantic_query:_q_writers, scripts.governance.query_semantic_os:main

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_query:SemanticIndex.sources  (src/governance/semantic_query.py:277-289)
  277|     def sources(self) -> dict[str, str]:
  278|         return {
  279|             "concepts/boundaries/journeys": "docs/governance/semantic_os/*.yaml",
  280|             "objects": "data/semantic_os/objects.jsonl",
  281|             "findings": "data/findings.jsonl",
  282|             "hypotheses": "data/hypothesis_registry.jsonl",
  283|             "closure": "docs/governance/closure_authority_index.json",
  284|             "change_contracts": "docs/governance/change_contracts.json",
  285|             "config_graph": "docs/architecture/config-consumer-graph.generated.json",
  286|             "citations": "docs/architecture/citation-map.generated.md",
  287|             "ontology": "configs/formulas/market_ontology.yaml",
  288|             "feature_surface": "scripts/governance/feature_surface_query.py",
  289|         }

### governance.semantic_query:SemanticIndex.answer  (src/governance/semantic_query.py:293-311)
  293|     def answer(self, slug: str, target: str) -> Answer:
  294|         handler = QUESTION_REGISTRY.get(slug)
  295|         if handler is None:
  296|             raise KeyError(f"unknown question {slug!r}; known: {sorted(QUESTION_REGISTRY)}")
  297|         try:
  298|             return handler(self, target)
  299|         except AmbiguousAliasError as exc:
  300|             return Answer(
  301|                 question=slug, target=target, verdict=AMBIGUOUS,
  302|                 rows=[_row(f"candidate {c}", PROVEN, ["docs/governance/semantic_os/"], c)
  303|                       for c in exc.candidates],
  304|                 caveats=["Resolution failed closed rather than picking a candidate."],
  305|                 unanswerable_reason=str(exc),
  306|             )
  307|         except KeyError as exc:
  308|             return Answer(
  309|                 question=slug, target=target, verdict=UNANSWERABLE,
  310|                 unanswerable_reason=str(exc),
  311|             )

### governance.semantic_query:_row  (src/governance/semantic_query.py:90-96)
   90| def _row(claim: str, evidence_class: str, artifacts: list[str], detail: Any = None) -> dict:
   91|     return {
   92|         "claim": claim,
   93|         "evidence_class": evidence_class,
   94|         "artifacts": sorted(set(artifacts)),
   95|         "detail": detail,
   96|     }

### governance.semantic_query:_q_guarantees  (src/governance/semantic_query.py:316-377)
  316| def _q_guarantees(idx: SemanticIndex, target: str) -> Answer:
  317|     """"What guarantees X?" — the DECLARED enforcement set. Completeness is never provable."""
  318|     needle = str(target).replace("_", " ").strip().lower()
  319|     rows: list[dict] = []
  320|     matched_boundaries: set[str] = set()
  321| 
  322|     for cid, concept in sorted(idx.registry.concepts.items()):
  323|         tags = {str(t).replace("_", " ").lower() for t in concept.get("semantic_tags") or []}
  324|         inv_hit = [i for i in concept.get("invariants") or [] if needle in str(i).lower()]
  325|         if needle in tags or inv_hit:
  326|             for inv in (inv_hit or concept.get("invariants") or []):
  327|                 rows.append(_row(f"{cid} invariant: {inv}", PROVEN,
  328|                                  ["docs/governance/semantic_os/concepts.yaml"], cid))
  329|             owner = concept.get("owner_boundary")
  330|             if owner:
  331|                 matched_boundaries.add(owner)
  332|             for mode in concept.get("failure_modes") or []:
  333|                 if mode.get("detection"):
  334|                     rows.append(_row(
  335|                         f"{cid} detection for {mode['mode']}: {mode['detection']}",
  336|                         PROVEN, ["docs/governance/semantic_os/concepts.yaml"], mode.get("finding"),
  337|                     ))
  338| 
  339|     for bid in sorted(matched_boundaries):
  340|         boundary = idx.registry.boundaries.get(bid) or {}
  341|         rows.append(_row(f"{bid} protects: {boundary.get('invariant_protected')}", PROVEN,
  342|                          ["docs/governance/semantic_os/boundaries.yaml"], bid))
  343|         contract = boundary.get("contract") or {}
  344|         guarantees = contract.get("guarantees")
  345|         for guarantee in guarantees if isinstance(guarantees, list) else []:
  346|             rows.append(_row(f"{bid} guarantees: {guarantee}", PROVEN,
  347|                              ["docs/governance/semantic_os/boundaries.yaml"], bid))
  348|         non_guarantees = contract.get("non_guarantees")
  349|         for non in non_guarantees if isinstance(non_guarantees, list) else []:
  350|             rows.append(_row(f"{bid} explicitly does NOT guarantee: {non}", PROVEN,
  351|                              ["docs/governance/semantic_os/boundaries.yaml"], bid))
  352|         enforced = contract.get("enforced_by_tests")
  353|         for test_path in enforced if isinstance(enforced, list) else []:
  354|             exists = (_ROOT / test_path).is_file()
  355|             rows.append(_row(
  356|                 f"{bid} enforced by {test_path}" + ("" if exists else " (MISSING ON DISK)"),
  357|                 PROVEN if exists else TEXT_REFERENCE, [test_path], bid,
  358|             ))
  359|         for member in idx.boundary_members(bid):
  360|             obj = idx.objects.get(member) or {}
  361|             for test in obj.get("tests_importing") or []:
  362|                 rows.append(_row(f"{test} imports {member}", PROVEN, [test], member))
  363| 
  364|     if not rows:
  365|         return Answer("guarantees", target, UNANSWERABLE,
  366|                       unanswerable_reason=f"no concept declares a tag or invariant matching {target!r}")
  367| 
  368|     return Answer(
  369|         "guarantees", target, PARTIAL, rows,
  370|         caveats=[
  371|             "This is the DECLARED enforcement set. No artifact in this repository can prove "
  372|             "exhaustiveness — 'nothing else can violate this invariant' is not a provable claim "
  373|             "here, so the verdict is PARTIAL by construction and never ANSWERED.",
  374|             "A test that imports a member is evidence of exercise, not of behavioural coverage; "
  375|             "there is no coverage data in this repo.",
  376|         ],
  377|     )

### governance.semantic_query:_q_owner  (src/governance/semantic_query.py:380-444)
  380| def _q_owner(idx: SemanticIndex, target: str) -> Answer:
  381|     """"Who owns X?" — fails closed when a quantity has several legitimate owners."""
  382|     rows: list[dict] = []
  383|     candidates: list[str] = []
  384|     token = str(target).strip()
  385| 
  386|     if re.match(r"^(FM|SEM|UNK|RC|IND)-\d+$", token):
  387|         candidates = idx.concepts_citing_ontology(token)
  388|         if not candidates:
  389|             surface = idx.feature_surface
  390|             reason = (
  391|                 f"no concept cites ontology id {token}"
  392|                 + ("" if surface is not None else "; feature surface unavailable for fallback")
  393|             )
  394|             return Answer("owner", target, UNANSWERABLE, unanswerable_reason=reason)
  395|     else:
  396|         try:
  397|             candidates = [idx.resolve(token)]
  398|         except AmbiguousAliasError:
  399|             raise
  400|         except KeyError:
  401|             needle = token.replace("_", " ").lower()
  402|             candidates = [
  403|                 cid for cid, c in sorted(idx.registry.concepts.items())
  404|                 if needle in str(c.get("name", "")).lower()
  405|                 or any(needle in str(a).lower() for a in c.get("aliases") or [])
  406|                 or any(needle in str(k).lower() for k in c.get("retrieval_keywords") or [])
  407|             ]
  408|             if not candidates:
  409|                 return Answer("owner", target, UNANSWERABLE,
  410|                               unanswerable_reason=f"nothing resolves {token!r}")
  411| 
  412|     for cid in candidates:
  413|         record = idx.registry.concepts.get(cid) or idx.registry.boundaries.get(cid)
  414|         if record is None:
  415|             continue
  416|         if record.get("kind") == "boundary":
  417|             bid = cid
  418|         else:
  419|             rows.append(_row(f"{cid} canonical_source = {record.get('canonical_source')}", PROVEN,
  420|                              [record.get("canonical_source") or ""], cid))
  421|             bid = record.get("owner_boundary")
  422|         boundary = idx.registry.boundaries.get(bid) if bid else None
  423|         if boundary:
  424|             rows.append(_row(
  425|                 f"{bid} owner = {boundary.get('owner')} ({boundary.get('owner_symbol')}) "
  426|                 f"[authority_layer {boundary.get('authority_layer')}]",
  427|                 PROVEN, [boundary.get("owner") or ""], bid,
  428|             ))
  429|         obj = idx.objects.get((record.get("canonical_source") or "")) or {}
  430|         surface = obj.get("owner_surface")
  431|         if surface:
  432|             rows.append(_row(
  433|                 f"module_attribution owner_surface = {surface}"
  434|                 + (" (registry declares no attribution — NOT an answer)" if surface == "UNATTRIBUTED" else ""),
  435|                 PROVEN, ["docs/governance/module_attribution_stubs.jsonl"], surface,
  436|             ))
  437| 
  438|     verdict = AMBIGUOUS if len(candidates) > 1 else (ANSWERED if rows else UNANSWERABLE)
  439|     caveats = ["Boundary `owner` is the authoritative answer; module_attribution cannot answer "
  440|                "ownership today (it reports UNATTRIBUTED on every row)."]
  441|     if verdict == AMBIGUOUS:
  442|         caveats.insert(0, f"{len(candidates)} distinct owners claim this quantity: {candidates}. "
  443|                           "Reported as AMBIGUOUS rather than picking one.")
  444|     return Answer("owner", target, verdict, rows, caveats=caveats)

### governance.semantic_query:_q_disproved  (src/governance/semantic_query.py:489-552)
  489| def _q_disproved(idx: SemanticIndex, target: str) -> Answer:
  490|     """"Which research disproved this?" — strongest where the concept DECLARES falsified_by."""
  491|     rid = idx.resolve(target)
  492|     concept = idx.registry.concepts.get(rid)
  493|     if concept is None:
  494|         return Answer("disproved", target, UNANSWERABLE,
  495|                       unanswerable_reason=f"{rid} is not a concept")
  496| 
  497|     rows: list[dict] = []
  498|     declared = False
  499|     for assumption in concept.get("assumptions") or []:
  500|         fid = assumption.get("falsified_by")
  501|         if not fid:
  502|             continue
  503|         declared = True
  504|         finding = idx._findings.get(fid, {})
  505|         rows.append(_row(
  506|             f"assumption {assumption.get('status')}: {assumption.get('assumption')} "
  507|             f"-> {fid} {finding.get('title', '(title unavailable)')}",
  508|             PROVEN, ["docs/current-findings.md"],
  509|             {"finding": fid, "status": finding.get("status"),
  510|              "confidence": finding.get("confidence"), "reversal": finding.get("reversal")},
  511|         ))
  512|     for mode in concept.get("failure_modes") or []:
  513|         fid = mode.get("finding")
  514|         if fid:
  515|             declared = True
  516|             finding = idx._findings.get(fid, {})
  517|             rows.append(_row(
  518|                 f"failure mode {mode['mode']} observed by {fid}: {finding.get('title', '')}",
  519|                 PROVEN, ["docs/current-findings.md"], fid,
  520|             ))
  521|     for fid in concept.get("research_findings") or []:
  522|         finding = idx._findings.get(fid, {})
  523|         rows.append(_row(f"cited finding {fid}: {finding.get('title', '')}", PROVEN,
  524|                          ["docs/current-findings.md"], fid))
  525|     for hid in concept.get("hypotheses") or []:
  526|         hyp = idx._hypotheses.get(hid, {})
  527|         if hyp.get("status") == "falsified":
  528|             declared = True
  529|             rows.append(_row(
  530|                 f"hypothesis {hid} FALSIFIED: {hyp.get('statement', '')}", PROVEN,
  531|                 ["data/hypothesis_registry.jsonl"], hyp.get("findings"),
  532|             ))
  533| 
  534|     if not declared:
  535|         for keyword in concept.get("retrieval_keywords") or []:
  536|             needle = str(keyword).lower()
  537|             for fid, finding in sorted(idx._findings.items()):
  538|                 if needle in str(finding.get("title", "")).lower():
  539|                     rows.append(_row(
  540|                         f"keyword {keyword!r} appears in {fid}: {finding.get('title')}",
  541|                         TEXT_REFERENCE, ["data/findings.jsonl"], fid,
  542|                     ))
  543| 
  544|     verdict = ANSWERED if declared else (PARTIAL if rows else UNANSWERABLE)
  545|     caveats = []
  546|     if not declared:
  547|         caveats.append(
  548|             "The concept declares no falsified_by / hypothesis link, so this degraded to a keyword "
  549|             "scan over the findings corpus — TEXT_REFERENCE, not evidence of falsification."
  550|         )
  551|     return Answer("disproved", target, verdict, rows, caveats=caveats,
  552|                   unanswerable_reason=None if rows else "no declared or textual link found")

### governance.semantic_query:_q_authoritative  (src/governance/semantic_query.py:555-601)
  555| def _q_authoritative(idx: SemanticIndex, target: str) -> Answer:
  556|     """"What modules are authoritative for this concept?" — ranked, with membership != authority."""
  557|     rid = idx.resolve(target)
  558|     concept = idx.registry.concepts.get(rid)
  559|     if concept is None:
  560|         return Answer("authoritative", target, UNANSWERABLE,
  561|                       unanswerable_reason=f"{rid} is not a concept")
  562|     rows: list[dict] = []
  563| 
  564|     canonical = concept.get("canonical_source")
  565|     if canonical:
  566|         rows.append(_row(f"TIER 1 canonical_source: {canonical}", PROVEN, [canonical], canonical))
  567| 
  568|     bid = concept.get("owner_boundary")
  569|     boundary = idx.registry.boundaries.get(bid) if bid else None
  570|     if boundary:
  571|         rows.append(_row(
  572|             f"TIER 1 boundary owner: {boundary.get('owner')} :: {boundary.get('owner_symbol')}",
  573|             PROVEN, [boundary.get("owner") or ""], bid,
  574|         ))
  575|         for ev in boundary.get("evidence") or []:
  576|             if ev.get("type") == "code":
  577|                 rows.append(_row(
  578|                     f"TIER 2 drift-verified evidence: {ev.get('path')} :: {ev.get('symbol')}",
  579|                     PROVEN, [ev.get("path") or ""], ev,
  580|                 ))
  581|         for member in idx.boundary_members(bid):
  582|             rows.append(_row(f"TIER 3 boundary member: {member}", PROVEN, [member], member))
  583| 
  584|     surface_id = concept.get("closure_surface_id")
  585|     if surface_id:
  586|         surface = idx._closure.get(surface_id, {})
  587|         rows.append(_row(
  588|             f"closure surface {surface_id} = {surface.get('status', 'UNKNOWN')} "
  589|             f"(scope: {surface.get('scope_boundary', 'n/a')})",
  590|             PROVEN, ["docs/governance/closure_authority_index.json"], surface.get("status"),
  591|         ))
  592| 
  593|     return Answer(
  594|         "authoritative", target, ANSWERED if rows else UNANSWERABLE, rows,
  595|         caveats=[
  596|             "Ranked: canonical_source and boundary owner are authority; boundary MEMBERSHIP is not "
  597|             "— a file can sit inside a seam without being authoritative for it.",
  598|             "CLOSURE IS BOUNDARY-SCOPED AND NON-TRANSITIVE: never infer authority for this concept "
  599|             "from an upstream surface being CLOSED.",
  600|         ],
  601|     )
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_query:SemanticIndex.boundary_members  src/governance/semantic_query.py:233  `def boundary_members(self, boundary_id: str) -> list[str]:`
TRIVIAL (omitted, <= 4 lines): SemanticIndex.concepts_citing_ontology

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


============================== PACKET B-0114 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0114 (tier B) - root governance.semantic_query:_q_writers
- Intended behaviour (spec):
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
  [governance.semantic_query] (authority: src/governance/semantic_query.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_query — L5, the Semantic Query Engine.
  - Generalizes ``scripts/governance/feature_surface_query.py`` beyond the feature surface. Where that tool answers questions about a FEATURE, this answers questions about a CONCEPT, a BOUNDARY, a JOURNEY, or an OBJECT, by joining the hand-authored semantic layer to every registry that already exists.
  - Three properties carried over deliberately from the feature-surface prototype:
  - 1. **Every row carries an evidence class.** ``PROVEN`` / ``HEURISTIC`` / ``TEXT_REFERENCE``. An ``Answer`` also reports ``weakest_evidence_class`` so nobody over-trusts the aggregate. 2. **Ambiguity fails closed.** A name that resolves to more than one record raises ``AmbiguousAliasError`` rather than silently picking the first. 3. **A question that cannot be answered honestly returns PARTIAL or UNANSWERABLE**, with the reason attached. Verdicts are never inflated to look complete.
  - ``QUESTION_REGISTRY`` is a CLOSED slug vocabulary — there is no natural-language parsing here, for the same reason CLAUDE.md §3.3 keeps agent planning deterministic.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _q_writers -> required_checks_for_classes
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_query:_q_writers  (src/governance/semantic_query.py:447-486)
  447| def _q_writers(idx: SemanticIndex, target: str) -> Answer:
  448|     """"What can modify X?" — module-level reach only. An import edge is NOT a mutation."""
  449|     rid = idx.resolve(target)
  450|     record = idx.registry.concepts.get(rid) or idx.registry.boundaries.get(rid) or {}
  451|     bid = rid if record.get("kind") == "boundary" else record.get("owner_boundary")
  452|     if not bid:
  453|         return Answer("writers", target, UNANSWERABLE,
  454|                       unanswerable_reason=f"{rid} has no owning boundary")
  455|     boundary = idx.registry.boundaries.get(bid) or {}
  456|     members = idx.boundary_members(bid)
  457|     rows: list[dict] = []
  458| 
  459|     for member in members:
  460|         obj = idx.objects.get(member) or {}
  461|         for importer in obj.get("imported_by") or []:
  462|             rows.append(_row(f"{importer} imports {member}", PROVEN, [importer], member))
  463|         for key in obj.get("config_keys") or []:
  464|             rows.append(_row(f"{member} reads config key {key} (READ_AND_USED)", PROVEN,
  465|                              ["docs/architecture/config-consumer-graph.generated.json"], key))
  466|         for key in obj.get("config_keys_heuristic") or []:
  467|             rows.append(_row(f"{member} may read config key {key} (weaker verdict)", HEURISTIC,
  468|                              ["docs/architecture/config-consumer-graph.generated.json"], key))
  469| 
  470|     from governance.semantic_os import required_checks_for_classes
  471| 
  472|     checks = required_checks_for_classes(boundary.get("change_classes") or [])
  473|     for check in checks:
  474|         rows.append(_row(f"changing {bid} requires {check}", PROVEN,
  475|                          ["docs/governance/change_contracts.json"], check))
  476| 
  477|     return Answer(
  478|         "writers", target, PARTIAL if rows else UNANSWERABLE, rows,
  479|         caveats=[
  480|             "Import edge != mutation. These are MODULE-level reach relationships; this repo has no "
  481|             "reliable call-level graph, so 'which function writes which field' is not answerable.",
  482|             "Config rows are PROVEN only where the reachability report says READ_AND_USED; "
  483|             "weaker verdicts are name-based and marked HEURISTIC.",
  484|         ],
  485|         unanswerable_reason=None if rows else f"{bid} resolves to no members",
  486|     )

### governance.semantic_os:required_checks_for_classes  (src/governance/semantic_os.py:347-356)
  347| def required_checks_for_classes(classes: Iterable[str], path: Path = _CONTRACTS) -> list[str]:
  348|     """Union of ``required_checks`` across the given change classes (L6 reuses this)."""
  349|     data = _read_json(path) or {}
  350|     contracts = data.get("change_classes") or {}
  351|     out: set[str] = set()
  352|     for name in classes:
  353|         entry = contracts.get(name)
  354|         if isinstance(entry, dict):
  355|             out |= set(entry.get("required_checks") or [])
  356|     return sorted(out)
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_query:_row  src/governance/semantic_query.py:90  `def _row(claim: str, evidence_class: str, artifacts: list[str], detail: Any = None) -> dict:`
- governance.semantic_query:SemanticIndex.boundary_members  src/governance/semantic_query.py:233  `def boundary_members(self, boundary_id: str) -> list[str]:`
- governance.semantic_os:_read_json  src/governance/semantic_os.py:229  `def _read_json(path: Path) -> Any:`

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


============================== PACKET B-0115 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0115 (tier B) - root governance.expansion_integration:ExpansionGovernanceBridge.run
- Intended behaviour (spec):
  [governance.shadow_promotion_gate] (authority: src/governance/shadow_promotion_gate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - governance/shadow_promotion_gate.py ════════════════════════════════════════════════════════════════════════════ Shadow Promotion Gate
  - Stages a candidate config, runs a shadow backtest, and promotes the candidate to active only if it meets two conditions: 1. Shadow run produced >= min_shadow_trades trades (sample-size guard). 2. Shadow PnL exceeds the baseline PnL.
  - Configuration ───────────── All tunable parameters are read from the governance config section:
  - { "governance": { "min_shadow_trades": 30, ← minimum trades required to consider promoting "shadow_data_csv": "...", ← backtest input data "shadow_output_csv": "...", ← backtest output trades } }
  - The `governance_config` dict is typically the `governance` sub-section of configs/production/v1_multi_2026_03.json.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ShadowPromotionGate._load_governance_config -> ShadowPromotionGate._validate_min_shadow_trades [i] -> ShadowPromotionGate.promote_if_superior [i] -> ExpansionGovernanceBridge._log_history [i]
- Called from: governance.expansion_integration:ExpansionGovernanceBridge._stage_candidate, governance.expansion_integration:ExpansionGovernanceBridge.run, governance.orchestrator:GovernanceOrchestrator.run, governance.shadow_promotion_gate:ShadowPromotionGate.__init__

CODE (only these functions are under review; STUBS are context only)
### governance.shadow_promotion_gate:ShadowPromotionGate._load_governance_config  (src/governance/shadow_promotion_gate.py:94-111)
   94|     def _load_governance_config(self) -> dict:
   95|         """Read the governance sub-section from the active production config."""
   96|         if not self.active_config_path.exists():
   97|             log.warning(
   98|                 "ShadowPromotionGate: active config not found at %s. "
   99|                 "Using defaults.", self.active_config_path
  100|             )
  101|             return {}
  102|         try:
  103|             with open(self.active_config_path, encoding="utf-8") as f:
  104|                 cfg = json.load(f)
  105|             return require(cfg, "governance", section_name="governance", consumer="shadow_promotion_gate")
  106|         except Exception as e:
  107|             log.warning(
  108|                 "ShadowPromotionGate: failed to load governance config (%s). "
  109|                 "Using defaults.", e
  110|             )
  111|             return {}

### governance.shadow_promotion_gate:ShadowPromotionGate._validate_min_shadow_trades  (src/governance/shadow_promotion_gate.py:114-131)
  114|     def _validate_min_shadow_trades(value) -> int:
  115|         """
  116|         Validate and coerce min_shadow_trades.
  117| 
  118|         Raises ValueError if the value is not a positive integer.
  119|         """
  120|         try:
  121|             n = int(value)
  122|         except (TypeError, ValueError):
  123|             raise ValueError(
  124|                 f"ShadowPromotionGate: min_shadow_trades must be a positive integer, "
  125|                 f"got {value!r} ({type(value).__name__})"
  126|             )
  127|         if n < 1:
  128|             raise ValueError(
  129|                 f"ShadowPromotionGate: min_shadow_trades must be >= 1, got {n}"
  130|             )
  131|         return n

### governance.shadow_promotion_gate:ShadowPromotionGate.promote_if_superior  (src/governance/shadow_promotion_gate.py:187-247)
  187|     def promote_if_superior(
  188|         self,
  189|         baseline_pnl: float,
  190|         shadow_pnl:   float,
  191|         n_shadow_trades: int,
  192|     ) -> dict:
  193|         """
  194|         Promote the candidate config if it passes both gates:
  195|           1. Sample-size gate: n_shadow_trades >= min_shadow_trades.
  196|           2. Performance gate: shadow_pnl > baseline_pnl.
  197| 
  198|         Parameters
  199|         ----------
  200|         baseline_pnl     : PnL of the current active config on the same data.
  201|         shadow_pnl       : PnL produced by execute_shadow_test().
  202|         n_shadow_trades  : trade count produced by execute_shadow_test().
  203| 
  204|         Returns
  205|         -------
  206|         dict with keys:
  207|           promoted : bool
  208|           reason   : human-readable explanation
  209|         """
  210|         log.info(
  211|             "ShadowGate evaluation: n_trades=%d (min=%d) "
  212|             "shadow_pnl=%.4f baseline_pnl=%.4f",
  213|             n_shadow_trades, self.min_shadow_trades,
  214|             shadow_pnl, baseline_pnl,
  215|         )
  216| 
  217|         # Gate 1 — minimum trade count
  218|         if n_shadow_trades < self.min_shadow_trades:
  219|             reason = (
  220|                 f"Promotion BLOCKED — insufficient shadow trades: "
  221|                 f"{n_shadow_trades} < min_shadow_trades={self.min_shadow_trades}. "
  222|                 f"Increase shadow data window or lower min_shadow_trades in governance config."
  223|             )
  224|             log.warning(reason)
  225|             self.candidate_path.unlink(missing_ok=True)
  226|             return {"promoted": False, "reason": reason}
  227| 
  228|         # Gate 2 — performance
  229|         if shadow_pnl > baseline_pnl:
  230|             reason = (
  231|                 f"Candidate promoted: shadow_pnl={shadow_pnl:.4f} "
  232|                 f"> baseline_pnl={baseline_pnl:.4f} "
  233|                 f"(n_trades={n_shadow_trades})"
  234|             )
  235|             log.info(reason)
  236|             shutil.copy(self.candidate_path, self.active_config_path)
  237|             self.candidate_path.unlink(missing_ok=True)
  238|             return {"promoted": True, "reason": reason}
  239|         else:
  240|             reason = (
  241|                 f"Candidate NOT promoted: shadow_pnl={shadow_pnl:.4f} "
  242|                 f"<= baseline_pnl={baseline_pnl:.4f} "
  243|                 f"(n_trades={n_shadow_trades})"
  244|             )
  245|             log.info(reason)
  246|             self.candidate_path.unlink(missing_ok=True)
  247|             return {"promoted": False, "reason": reason}

### governance.expansion_integration:ExpansionGovernanceBridge._log_history  (src/governance/expansion_integration.py:320-327)
  320|     def _log_history(self, entry: dict) -> None:
  321|         """Append one entry to logs/expansion_history.jsonl."""
  322|         self._history_log.parent.mkdir(parents=True, exist_ok=True)
  323|         try:
  324|             with open(self._history_log, "a", encoding="utf-8") as f:
  325|                 f.write(json.dumps(entry) + "\n")
  326|         except Exception as exc:
  327|             log.warning("History log write failed: %s", exc)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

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


============================== PACKET B-0116 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0116 (tier B) - root governance.orchestrator:GovernanceOrchestrator.run
- Intended behaviour (spec):
  [governance.shadow_promotion_gate] (authority: src/governance/shadow_promotion_gate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - governance/shadow_promotion_gate.py ════════════════════════════════════════════════════════════════════════════ Shadow Promotion Gate
  - Stages a candidate config, runs a shadow backtest, and promotes the candidate to active only if it meets two conditions: 1. Shadow run produced >= min_shadow_trades trades (sample-size guard). 2. Shadow PnL exceeds the baseline PnL.
  - Configuration ───────────── All tunable parameters are read from the governance config section:
  - { "governance": { "min_shadow_trades": 30, ← minimum trades required to consider promoting "shadow_data_csv": "...", ← backtest input data "shadow_output_csv": "...", ← backtest output trades } }
  - The `governance_config` dict is typically the `governance` sub-section of configs/production/v1_multi_2026_03.json.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ShadowPromotionGate.stage_candidate -> ShadowPromotionGate.execute_shadow_test [i]
- Called from: agent.modes.governance_mode:_shadow_stage, governance.orchestrator:GovernanceOrchestrator.run

CODE (only these functions are under review; STUBS are context only)
### governance.shadow_promotion_gate:ShadowPromotionGate.stage_candidate  (src/governance/shadow_promotion_gate.py:135-150)
  135|     def stage_candidate(self, candidate_patch: dict) -> None:
  136|         """Write the candidate config to disk for the shadow backtest."""
  137|         with open(self.active_config_path, encoding="utf-8") as f:
  138|             base_config = json.load(f)
  139| 
  140|         if "decision_engine" not in base_config:
  141|             base_config["decision_engine"] = {}
  142| 
  143|         if "fusion_min_score" in candidate_patch:
  144|             base_config["fusion_min_score"] = candidate_patch["fusion_min_score"]
  145|         if "decision_engine" in candidate_patch:
  146|             base_config["decision_engine"].update(candidate_patch["decision_engine"])
  147| 
  148|         with open(self.candidate_path, "w", encoding="utf-8") as f:
  149|             json.dump(base_config, f, indent=4)
  150|         log.info("Candidate config staged at %s", self.candidate_path)

### governance.shadow_promotion_gate:ShadowPromotionGate.execute_shadow_test  (src/governance/shadow_promotion_gate.py:152-185)
  152|     def execute_shadow_test(self) -> tuple[float, int]:
  153|         """
  154|         Run the shadow backtest and return (total_pnl, n_trades).
  155| 
  156|         Returns
  157|         -------
  158|         (total_pnl, n_trades)
  159|           total_pnl : sum of pnl_rr_net across all shadow trades
  160|           n_trades  : number of trade rows in the shadow output CSV
  161| 
  162|         Raises
  163|         ------
  164|         subprocess.CalledProcessError  if the backtest script fails.
  165|         FileNotFoundError              if the output CSV is not produced.
  166|         """
  167|         cmd = [
  168|             "python", self.backtest_script,
  169|             "--config", str(self.candidate_path),
  170|             "--data",   self.data_csv,
  171|             "--output", self.output_csv,
  172|         ]
  173|         subprocess.run(cmd, check=True)
  174| 
  175|         output_path = Path(self.output_csv)
  176|         if not output_path.exists():
  177|             raise FileNotFoundError(
  178|                 f"Shadow backtest did not produce output CSV: {self.output_csv}"
  179|             )
  180| 
  181|         shadow_trades = pd.read_csv(self.output_csv)
  182|         n_trades  = len(shadow_trades)
  183|         total_pnl = float(shadow_trades["pnl_rr_net"].sum()) if n_trades > 0 else 0.0
  184|         log.info("Shadow test complete: n_trades=%d total_pnl=%.4f", n_trades, total_pnl)
  185|         return total_pnl, n_trades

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


============================== PACKET B-0117 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0117 (tier B) - root governance.strategy_backtest:StrategyMetrics.to_dict
- Intended behaviour (spec):
  [governance.strategy_backtest] (authority: src/governance/strategy_backtest.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - strategy_backtest.py ================================================================================ StrategyBacktester — per-strategy historical performance measurement.
  - Loads M15 OHLCV CSV data, runs the FeaturePipeline to derive indicators, then simulates each of the 10 strategies candle-by-candle. Trades are forward- simulated: for each BUY/SELL signal the next max_forward_candles bars are scanned to see if price hits TP (win) or SL (loss) first.
  - Returns per-strategy metrics compatible with MultiStrategyValidator and the governance ValidationReport format.
  - Usage ----- from governance.strategy_backtest import StrategyBacktester
  - bt = StrategyBacktester(pair="EURUSD", timeframe="M15") results = bt.run("data/EURUSD_M15.csv") # results: {strategy_id: StrategyMetrics}
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StrategyMetrics.to_dict
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-118: Candle-pattern observations (pin / hammer / shooting star / doji variants / engulfing / inside bar / compression / rejection intensity) are 

CODE (only these functions are under review; STUBS are context only)
### governance.strategy_backtest:StrategyMetrics.to_dict  (src/governance/strategy_backtest.py:91-104)
   91|     def to_dict(self) -> dict:
   92|         return {
   93|             "strategy_id":    self.strategy_id,
   94|             "trades":         self.trade_count,
   95|             "wins":           self.win_count,
   96|             "losses":         self.loss_count,
   97|             "timeouts":       self.timeout_count,
   98|             "win_rate":       self.win_rate,
   99|             "profit_factor":  self.profit_factor,
  100|             "expectancy_inr": self.expectancy_inr,
  101|             "total_pnl_inr":  round(self.total_pnl_inr, 2),
  102|             "max_drawdown":   round(self.max_drawdown, 2),
  103|             "score":          self.score,
  104|         }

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


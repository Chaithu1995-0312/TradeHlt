
============================== PACKET B-0094 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0094 (tier B) - root governance.semantic_grounding:SemanticGrounder.ground
- Intended behaviour (spec):
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticGrounder.ground -> _unanswerable -> SemanticGrounder.ground_noun -> _unknown -> SemanticGrounder._ground_object_path -> _norm_path -> _hit -> SemanticGrounder.ground_evidence
- Called from: agent.modes.truth_mode:_ground_claim, governance.concept_grounding:ground_concept, governance.concept_grounding:ground_meaning_relation, governance.concept_grounding:ground_representation, governance.semantic_grounding:SemanticGrounder._ground_agent_audit_ran
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_grounding:SemanticGrounder.ground  (src/governance/semantic_grounding.py:418-452)
  418|     def ground(
  419|         self,
  420|         claim_kind: str,
  421|         token: str,
  422|         *,
  423|         source: str = "",
  424|         target: str = "",
  425|         symbol: str = "",
  426|         relation: str = "",
  427|     ) -> Grounding:
  428|         kind = str(claim_kind or "").strip().upper()
  429|         if kind not in CLAIM_KINDS:
  430|             return _unanswerable(
  431|                 str(claim_kind),
  432|                 token,
  433|                 f"unknown claim kind {claim_kind!r}; closed set: {sorted(CLAIM_KINDS)}",
  434|             )
  435|         if kind == "NOUN":
  436|             return self.ground_noun(token)
  437|         if kind == "RELATIONSHIP":
  438|             rel = relation or token
  439|             return self.ground_relationship(rel, source, target)
  440|         if kind == "IMPLEMENTATION":
  441|             return self.ground_implementation(token, symbol=symbol or None)
  442|         if kind == "JSONL":
  443|             return self.ground_jsonl(token, relation=relation, source=source, target=target)
  444|         if kind == "CONCEPT":
  445|             from governance.concept_grounding import ground_concept
  446| 
  447|             return ground_concept(self.meaning_plane, token)
  448|         if kind == "REPRESENTATION":
  449|             from governance.concept_grounding import ground_representation
  450| 
  451|             return ground_representation(self.meaning_plane, token)
  452|         return self.ground_evidence(token)

### governance.semantic_grounding:_unanswerable  (src/governance/semantic_grounding.py:275-282)
  275| def _unanswerable(kind: str, token: str, reason: str) -> Grounding:
  276|     return Grounding(
  277|         claim_kind=kind,
  278|         token=token,
  279|         status=UNANSWERABLE,
  280|         ungrounded_reason=reason,
  281|         caveats=["The claim kind or relation is outside the closed vocabulary, or no join is defined."],
  282|     )

### governance.semantic_grounding:SemanticGrounder.ground_noun  (src/governance/semantic_grounding.py:456-595)
  456|     def ground_noun(self, token: str) -> Grounding:
  457|         raw = str(token or "").strip()
  458|         if not raw:
  459|             return _unknown("NOUN", token, "empty noun")
  460| 
  461|         obj_match = _OBJ_RE.match(raw)
  462|         if obj_match:
  463|             return self._ground_object_path(obj_match.group(1), display=raw)
  464| 
  465|         try:
  466|             record = self.registry.get(raw)
  467|         except KeyError:
  468|             record = None
  469|         if record is not None:
  470|             kind = record.get("kind") or "semantic_record"
  471|             artifact = {
  472|                 "concept": "docs/governance/semantic_os/concepts.yaml",
  473|                 "boundary": "docs/governance/semantic_os/boundaries.yaml",
  474|                 "journey": "docs/governance/semantic_os/journeys.yaml",
  475|                 "contract": "docs/governance/semantic_os/contracts.yaml",
  476|                 "file_identity": "docs/governance/semantic_os/file_identities.yaml",
  477|             }.get(kind, "docs/governance/semantic_os/")
  478|             payload = {
  479|                 "id": record.get("id"),
  480|                 "kind": kind,
  481|                 "name": record.get("name") or record.get("semantic_name"),
  482|                 "status": record.get("status"),
  483|                 "authority": record.get("authority"),
  484|             }
  485|             if kind == "file_identity":
  486|                 payload["physical_path"] = record.get("physical_path")
  487|                 payload["filename_semantic_status"] = record.get("filename_semantic_status")
  488|             return _hit(
  489|                 "NOUN",
  490|                 raw,
  491|                 authority=artifact,
  492|                 record_id=str(record.get("id")),
  493|                 record_kind=str(kind),
  494|                 evidence_class=PROVEN,
  495|                 artifacts=[artifact],
  496|                 payload=payload,
  497|             )
  498| 
  499|         if _ONTOLOGY_ID_RE.match(raw):
  500|             if raw in self.ontology_ids:
  501|                 # RC-9: cite the file that ACTUALLY declares the id. Hard-coding the main
  502|                 # ontology would be a false citation for a sibling-declared SPP-*.
  503|                 declaring = self.ontology_id_sources.get(
  504|                     raw, "configs/formulas/market_ontology.yaml"
  505|                 )
  506|                 return _hit(
  507|                     "NOUN",
  508|                     raw,
  509|                     authority=declaring,
  510|                     record_id=raw,
  511|                     record_kind="ontology_id",
  512|                     evidence_class=PROVEN,
  513|                     artifacts=[declaring],
  514|                     payload={"id": raw, "namespace": raw.split("-", 1)[0]},
  515|                 )
  516|             return _unknown("NOUN", raw, f"ontology id {raw} is not declared")
  517| 
  518|         if _FINDING_ID_RE.match(raw):
  519|             return self.ground_evidence(raw)
  520| 
  521|         if _HYPOTHESIS_ID_RE.match(raw):
  522|             return self.ground_evidence(raw)
  523| 
  524|         if raw in self.closure_ids:
  525|             return _hit(
  526|                 "NOUN",
  527|                 raw,
  528|                 authority="docs/governance/closure_authority_index.json",
  529|                 record_id=raw,
  530|                 record_kind="closure_surface",
  531|                 evidence_class=PROVEN,
  532|                 artifacts=["docs/governance/closure_authority_index.json"],
  533|                 payload={"surface_id": raw},
  534|             )
  535| 
  536|         if raw in self.change_classes:
  537|             return _hit(
  538|                 "NOUN",
  539|                 raw,
  540|                 authority="docs/governance/change_contracts.json",
  541|                 record_id=raw,
  542|                 record_kind="change_class",
  543|                 evidence_class=PROVEN,
  544|                 artifacts=["docs/governance/change_contracts.json"],
  545|                 payload={"change_class": raw},
  546|             )
  547| 
  548|         if raw in IDENTITY_KINDS:
  549|             return _hit(
  550|                 "NOUN",
  551|                 raw,
  552|                 authority="docs/governance/SEMANTIC_OS_V1_DESIGN.md",
  553|                 record_id=raw,
  554|                 record_kind="identity_kind",
  555|                 evidence_class=PROVEN,
  556|                 artifacts=["docs/governance/SEMANTIC_OS_V1_DESIGN.md"],
  557|                 payload={"identity_kind": raw, "layer": "L0"},
  558|                 caveats=["L0 kinds are reasoning labels, not file types."],
  559|             )
  560| 
  561|         if raw in {"ACTIVE_VERSION", "active_version"}:
  562|             version = None
  563|             if _ACTIVE_VERSION.is_file():
  564|                 version = _ACTIVE_VERSION.read_text(encoding="utf-8").strip() or None
  565|             if version is None:
  566|                 return _unknown("NOUN", raw, "ACTIVE_VERSION pointer missing or empty")
  567|             return _hit(
  568|                 "NOUN",
  569|                 raw,
  570|                 authority="configs/production/ACTIVE_VERSION",
  571|                 record_id=version,
  572|                 record_kind="ConfigIdentity",
  573|                 evidence_class=PROVEN,
  574|                 artifacts=["configs/production/ACTIVE_VERSION"],
  575|                 payload={"active_version": version},
  576|             )
  577| 
  578|         path = _norm_path(raw)
  579|         if path.endswith(".py") or path.startswith(("src/", "scripts/", "tests/")):
  580|             impl = self.ground_implementation(path)
  581|             if impl.status == GROUNDED:
  582|                 impl.claim_kind = "NOUN"
  583|                 impl.token = raw
  584|                 return impl
  585| 
  586|         try:
  587|             resolved = self.index.resolve(raw)
  588|         except AmbiguousAliasError as exc:
  589|             return _ambiguous("NOUN", raw, exc.candidates)
  590|         except KeyError:
  591|             resolved = None
  592|         if resolved:
  593|             return self.ground_noun(resolved)
  594| 
  595|         return _unknown("NOUN", raw, f"no authority record matches {raw!r}")

### governance.semantic_grounding:_unknown  (src/governance/semantic_grounding.py:254-261)
  254| def _unknown(kind: str, token: str, reason: str, caveats: Optional[list[str]] = None) -> Grounding:
  255|     return Grounding(
  256|         claim_kind=kind,
  257|         token=token,
  258|         status=UNKNOWN,
  259|         ungrounded_reason=reason,
  260|         caveats=list(caveats or ["UNKNOWN is the honest answer — do not invent a record."]),
  261|     )

### governance.semantic_grounding:SemanticGrounder._ground_object_path  (src/governance/semantic_grounding.py:597-625)
  597|     def _ground_object_path(self, path: str, display: str) -> Grounding:
  598|         key = _norm_path(path)
  599|         obj = self.index.objects.get(key)
  600|         disk = (_ROOT / key).is_file()
  601|         # S-1 (semantic + screenshot layer review, 2026-08-16): this used to
  602|         # proceed to GROUNDED whenever EITHER the file was on disk OR a
  603|         # (possibly stale, gitignored, regenerable) projection row existed for
  604|         # it -- so a file that was deleted or renamed after the projection was
  605|         # last built would still ground as PROVEN with on_disk:False. Fail
  606|         # closed on disk absence, matching this module's own docstring
  607|         # ("IMPLEMENTATION a path ... that must exist on disk") and CT-008
  608|         # ("Unknown tokens fail closed").
  609|         if not disk:
  610|             return _unknown("NOUN", display, f"no disk file for {key!r}")
  611|         payload = {"path": key, "on_disk": disk}
  612|         if obj:
  613|             payload["classes"] = obj.get("classes") or []
  614|             payload["functions"] = (obj.get("functions") or [])[:20]
  615|             payload["semantic_id"] = obj.get("semantic_id")
  616|         return _hit(
  617|             "NOUN",
  618|             display,
  619|             authority="data/semantic_os/objects.jsonl" if obj else "disk",
  620|             record_id=f"OBJ:{key}",
  621|             record_kind="object",
  622|             evidence_class=PROVEN,
  623|             artifacts=[key],
  624|             payload=payload,
  625|         )

### governance.semantic_grounding:_hit  (src/governance/semantic_grounding.py:228-251)
  228| def _hit(
  229|     kind: str,
  230|     token: str,
  231|     *,
  232|     authority: str,
  233|     record_id: str,
  234|     record_kind: str,
  235|     evidence_class: str,
  236|     artifacts: list[str],
  237|     payload: dict,
  238|     caveats: Optional[list[str]] = None,
  239| ) -> Grounding:
  240|     return Grounding(
  241|         claim_kind=kind,
  242|         token=token,
  243|         status=GROUNDED,
  244|         authority=authority,
  245|         record_id=record_id,
  246|         record_kind=record_kind,
  247|         evidence_class=evidence_class,
  248|         artifacts=sorted(set(artifacts)),
  249|         payload=payload,
  250|         caveats=list(caveats or []),
  251|     )

### governance.semantic_grounding:SemanticGrounder.ground_evidence  (src/governance/semantic_grounding.py:879-995)
  879|     def ground_evidence(self, token: str) -> Grounding:
  880|         raw = str(token or "").strip()
  881|         if not raw:
  882|             return _unknown("EVIDENCE", token, "empty evidence token")
  883| 
  884|         if _FINDING_ID_RE.match(raw):
  885|             if raw not in self.finding_ids:
  886|                 return _unknown("EVIDENCE", raw, f"finding {raw} is not in docs/current-findings.md")
  887|             row = self.findings_rows.get(raw, {})
  888|             status = row.get("status")
  889|             payload = {
  890|                 "id": raw,
  891|                 "title": row.get("title"),
  892|                 "status": status,
  893|                 "confidence": row.get("confidence"),
  894|                 "in_living_doc": True,
  895|                 "jsonl_row": bool(row),
  896|             }
  897|             # S-2 (semantic + screenshot layer review, 2026-08-16): `valid_finding_ids`
  898|             # is documented "terminal included; existence only" — a SUPERSEDED
  899|             # finding grounds exactly like a fresh VALIDATED one, both PROVEN,
  900|             # with the terminality visible only if a caller happens to read
  901|             # `payload["status"]` unprompted. Surface it as a caveat so it
  902|             # can't be missed by a caller that only checks GROUNDED/PROVEN.
  903|             caveats: list[str] = []
  904|             if not row:
  905|                 caveats.append(
  906|                     "Living-doc id is real; generated findings.jsonl row is absent this checkout."
  907|                 )
  908|             if status and status.upper() in {"SUPERSEDED", "RETIRED", "KILLED", "FROZEN"}:
  909|                 caveats.append(
  910|                     f"Finding status is {status} — this is TERMINAL, not the living "
  911|                     f"conclusion (CLAUDE.md 6.2 rule 4: superseded rows are kept, not "
  912|                     f"deleted). Do not cite as current evidence without checking "
  913|                     f"its Reversal/Supersedes fields in docs/current-findings.md."
  914|                 )
  915|             return _hit(
  916|                 "EVIDENCE",
  917|                 raw,
  918|                 authority="docs/current-findings.md",
  919|                 record_id=raw,
  920|                 record_kind="finding",
  921|                 evidence_class=PROVEN,
  922|                 artifacts=["docs/current-findings.md"]
  923|                 + (["data/findings.jsonl"] if row else []),
  924|                 payload=payload,
  925|                 caveats=caveats,
  926|             )
  927| 
  928|         if _HYPOTHESIS_ID_RE.match(raw):
  929|             hyp = self.hypotheses.get(raw)
  930|             if hyp is None:
  931|                 return _unknown(
  932|                     "EVIDENCE",
  933|                     raw,
  934|                     f"hypothesis {raw} is not in data/hypothesis_registry.jsonl (generated; may be unseeded)",
  935|                 )
  936|             return _hit(
  937|                 "EVIDENCE",
  938|                 raw,
  939|                 authority="data/hypothesis_registry.jsonl",
  940|                 record_id=raw,
  941|                 record_kind="hypothesis",
  942|                 evidence_class=PROVEN,
  943|                 artifacts=["data/hypothesis_registry.jsonl"],
  944|                 payload={
  945|                     "id": raw,
  946|                     "status": hyp.get("status"),
  947|                     "statement": hyp.get("statement"),
  948|                 },
  949|             )
  950| 
  951|         if raw in self.closure_ids:
  952|             surfaces = {}
  953|             try:
  954|                 surfaces = {
  955|                     s["surface_id"]: s
  956|                     for s in (json.loads(_CLOSURE.read_text(encoding="utf-8")).get("surfaces") or [])
  957|                     if s.get("surface_id")
  958|                 }
  959|             except Exception:  # noqa: BLE001
  960|                 surfaces = {}
  961|             surface = surfaces.get(raw, {"surface_id": raw})
  962|             return _hit(
  963|                 "EVIDENCE",
  964|                 raw,
  965|                 authority="docs/governance/closure_authority_index.json",
  966|                 record_id=raw,
  967|                 record_kind="closure_surface",
  968|                 evidence_class=PROVEN,
  969|                 artifacts=["docs/governance/closure_authority_index.json"],
  970|                 payload={
  971|                     "surface_id": raw,
  972|                     "status": surface.get("status"),
  973|                     "scope_boundary": surface.get("scope_boundary"),
  974|                 },
  975|                 caveats=["CLOSURE IS BOUNDARY-SCOPED AND NON-TRANSITIVE."],
  976|             )
  977| 
  978|         test_key = _norm_path(raw)
  979|         if test_key.startswith("tests/") and test_key.endswith(".py"):
  980|             disk = _ROOT / test_key
  981|             if disk.is_file():
  982|                 return _hit(
  983|                     "EVIDENCE",
  984|                     test_key,
  985|                     authority="disk",
  986|                     record_id=test_key,
  987|                     record_kind="test_module",
  988|                     evidence_class=PROVEN,
  989|                     artifacts=[test_key],
  990|                     payload={"path": test_key, "on_disk": True},
  991|                     caveats=["A test file existing is not behavioural coverage."],
  992|                 )
  993|             return _unknown("EVIDENCE", test_key, f"test path {test_key} is not on disk")
  994| 
  995|         return _unknown("EVIDENCE", raw, f"no evidence authority matches {raw!r}")
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_grounding:SemanticGrounder.ground_relationship  src/governance/semantic_grounding.py:629  `def ground_relationship(self, relation: str, source: str, target: str) -> Grounding:`
- governance.semantic_grounding:SemanticGrounder.ground_implementation  src/governance/semantic_grounding.py:812  `def ground_implementation(self, path: str, symbol: Optional[str] = None) -> Grounding:`
- governance.semantic_grounding:SemanticGrounder.ground_jsonl  src/governance/semantic_grounding.py:999  `def ground_jsonl(`  - Fail closed over the JSONL claim catalog. May this stream CLOSE this claim?
- governance.concept_grounding:ground_concept  src/governance/concept_grounding.py:103  `def ground_concept(plane: MeaningPlane, token: str) -> Grounding:`
- governance.concept_grounding:ground_representation  src/governance/concept_grounding.py:141  `def ground_representation(plane: MeaningPlane, token: str) -> Grounding:`
- governance.semantic_grounding:_ambiguous  src/governance/semantic_grounding.py:264  `def _ambiguous(kind: str, token: str, candidates: list[str]) -> Grounding:`
TRIVIAL (omitted, <= 4 lines): _norm_path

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


============================== PACKET B-0095 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0095 (tier B) - root governance.semantic_grounding:SemanticGrounder.ground
- Intended behaviour (spec):
  [governance.concept_grounding] (authority: src/governance/concept_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Grounding for the Semantic OS v2 meaning plane (SEMANTIC_OS_V2_MEANING_PLANE.md §15).
  - Two claim kinds and two relations, reached through SemanticGrounder.ground:
  - CONCEPT concept id (incl. stage ids), canonical_name or alias -> the concept contract REPRESENTATION `producer:key` or a bare key unique across shards -> the representation represents representation --represents--> concept input_of concept --input_of--> concept
  - The registries are read through `semantics.registry` loaders (one parser, I-8). G-1: a PROPOSED concept grounds with a caveat. G-2: unmapped -> UNKNOWN, deprecated -> REFUSED. G-3: NOUN never falls through to here. G-4: consumers are HEURISTIC. Advisory only; grants no runtime authority (CLAUDE.md §6.5).
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticGrounder.ground_implementation -> _file_symbols -> SemanticOSRegistry.identity_by_path [i] -> _ambiguous -> SemanticGrounder.ground_relationship [i] -> ground_meaning_relation -> ground_representation -> MeaningPlane.resolve_representation [i]
- Called from: governance.concept_grounding:ground_concept, governance.semantic_grounding:SemanticGrounder._ground_envelope_shape, governance.semantic_grounding:SemanticGrounder.ground, governance.semantic_grounding:SemanticGrounder.ground_noun
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_grounding:SemanticGrounder.ground_implementation  (src/governance/semantic_grounding.py:812-875)
  812|     def ground_implementation(self, path: str, symbol: Optional[str] = None) -> Grounding:
  813|         key = _norm_path(path)
  814|         if not key:
  815|             return _unknown("IMPLEMENTATION", path, "empty path")
  816|         disk_path = _ROOT / key
  817|         on_disk = disk_path.is_file()
  818|         obj = self.index.objects.get(key)
  819|         identity_id = None
  820|         try:
  821|             identity_id = self.registry.identity_by_path().get(key)
  822|         except Exception:  # noqa: BLE001
  823|             identity_id = None
  824| 
  825|         # S-1 (semantic + screenshot layer review, 2026-08-16): this used to
  826|         # only bail when BOTH disk and the projection missed, so a path that
  827|         # existed solely as a stale `data/semantic_os/objects.jsonl` row (that
  828|         # file is gitignored, regenerable, and was 8 days staler than
  829|         # concepts.yaml when this was found) proceeded to a GROUNDED /
  830|         # evidence_class=PROVEN hit with `on_disk: False` in its own payload —
  831|         # a claim about a file that does not exist, backed by the module's
  832|         # strongest evidence tier. Contradicts this function's own docstring
  833|         # contract ("a path ... that must exist on disk") and CT-008 ("Unknown
  834|         # tokens fail closed"). The projection alone is never sufficient;
  835|         # disk presence is now required regardless of what the projection
  836|         # says, and symbol lookup (a few lines below) no longer falls back to
  837|         # trusting the projection's stale symbol list when the file is absent.
  838|         if not on_disk:
  839|             return _unknown("IMPLEMENTATION", key, f"no file on disk at {key!r}")
  840| 
  841|         payload: dict[str, Any] = {
  842|             "path": key,
  843|             "on_disk": on_disk,
  844|             "object_present": obj is not None,
  845|             "semantic_id": identity_id,
  846|         }
  847|         artifacts = [key]
  848|         if identity_id:
  849|             artifacts.append("docs/governance/semantic_os/file_identities.yaml")
  850| 
  851|         if symbol:
  852|             names = _file_symbols(disk_path)
  853|             if symbol not in names:
  854|                 return _unknown(
  855|                     "IMPLEMENTATION",
  856|                     f"{key}::{symbol}",
  857|                     f"symbol {symbol!r} is not defined in {key}",
  858|                 )
  859|             payload["symbol"] = symbol
  860|             payload["symbol_present"] = True
  861| 
  862|         if obj:
  863|             payload["classes"] = obj.get("classes") or []
  864|             payload["parse_error"] = obj.get("parse_error")
  865| 
  866|         return _hit(
  867|             "IMPLEMENTATION",
  868|             f"{key}::{symbol}" if symbol else key,
  869|             authority="disk+ast",
  870|             record_id=f"OBJ:{key}",
  871|             record_kind="implementation",
  872|             evidence_class=PROVEN,
  873|             artifacts=artifacts,
  874|             payload=payload,
  875|         )

### governance.semantic_grounding:_file_symbols  (src/governance/semantic_grounding.py:179-188)
  179| def _file_symbols(path: Path) -> set[str]:
  180|     try:
  181|         tree = ast.parse(path.read_text(encoding="utf-8"))
  182|     except (OSError, SyntaxError):
  183|         return set()
  184|     names: set[str] = set()
  185|     for node in ast.walk(tree):
  186|         if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
  187|             names.add(node.name)
  188|     return names

### governance.semantic_os:SemanticOSRegistry.identity_by_path  (src/governance/semantic_os.py:560-569)
  560|     def identity_by_path(self) -> dict[str, str]:
  561|         """``physical_path -> canonical file_identity id`` (curated + derived; deterministic)."""
  562|         out: dict[str, str] = {}
  563|         for rid, identity in sorted(self.file_identities.items()):
  564|             if identity.get("canonical") is not True:
  565|                 continue
  566|             path = str(identity.get("physical_path") or "").replace("\\", "/")
  567|             if path:
  568|                 out[path] = rid
  569|         return out

### governance.semantic_grounding:_ambiguous  (src/governance/semantic_grounding.py:264-272)
  264| def _ambiguous(kind: str, token: str, candidates: list[str]) -> Grounding:
  265|     return Grounding(
  266|         claim_kind=kind,
  267|         token=token,
  268|         status=AMBIGUOUS,
  269|         payload={"candidates": sorted(candidates)},
  270|         ungrounded_reason=f"alias {token!r} is AMBIGUOUS — candidates: {sorted(candidates)}",
  271|         caveats=["Resolution failed closed rather than picking a candidate."],
  272|     )

### governance.semantic_grounding:SemanticGrounder.ground_relationship  (src/governance/semantic_grounding.py:629-681)
  629|     def ground_relationship(self, relation: str, source: str, target: str) -> Grounding:
  630|         rel = str(relation or "").strip().lower()
  631|         if rel not in RELATION_KINDS:
  632|             return _unanswerable(
  633|                 "RELATIONSHIP",
  634|                 rel,
  635|                 f"unknown relation {relation!r}; closed set: {sorted(RELATION_KINDS)}",
  636|             )
  637|         src_raw = str(source or "").strip()
  638|         dst_raw = str(target or "").strip()
  639|         if not src_raw or not dst_raw:
  640|             return _unknown(
  641|                 "RELATIONSHIP",
  642|                 rel,
  643|                 "relationship requires grounded source and target",
  644|             )
  645|         if rel in MEANING_RELATIONS:
  646|             from governance.concept_grounding import ground_meaning_relation
  647| 
  648|             return ground_meaning_relation(self.meaning_plane, rel, src_raw, dst_raw)
  649|         src = self.ground_noun(src_raw)
  650|         dst = self.ground_noun(dst_raw)
  651|         token = f"{src_raw} --{rel}--> {dst_raw}"
  652|         if src.status != GROUNDED:
  653|             return _unknown("RELATIONSHIP", token, f"source not grounded: {src.ungrounded_reason}")
  654|         if dst.status != GROUNDED:
  655|             return _unknown("RELATIONSHIP", token, f"target not grounded: {dst.ungrounded_reason}")
  656| 
  657|         held, evidence_class, artifacts, detail = self._relation_holds(rel, src, dst)
  658|         if held is None:
  659|             return _unanswerable("RELATIONSHIP", token, detail)
  660|         if not held:
  661|             return _unknown(
  662|                 "RELATIONSHIP",
  663|                 token,
  664|                 detail or "join not present in any authority",
  665|                 caveats=["Endpoints exist; the typed join does not. Do not invent the edge."],
  666|             )
  667|         return _hit(
  668|             "RELATIONSHIP",
  669|             token,
  670|             authority=artifacts[0] if artifacts else "semantic_os",
  671|             record_id=token,
  672|             record_kind=rel,
  673|             evidence_class=evidence_class or PROVEN,
  674|             artifacts=artifacts,
  675|             payload={
  676|                 "relation": rel,
  677|                 "source": src.record_id,
  678|                 "target": dst.record_id,
  679|                 "detail": detail,
  680|             },
  681|         )

### governance.concept_grounding:ground_meaning_relation  (src/governance/concept_grounding.py:181-208)
  181| def ground_meaning_relation(plane: MeaningPlane, relation: str, source: str, target: str) -> Grounding:
  182|     token = f"{source} --{relation}--> {target}"
  183|     if relation == "represents":
  184|         src = ground_representation(plane, source)
  185|         if src.status != GROUNDED:
  186|             return _unknown("RELATIONSHIP", token, f"source not grounded: {src.ungrounded_reason}")
  187|         dst = ground_concept(plane, target)
  188|         if dst.status != GROUNDED:
  189|             return _unknown("RELATIONSHIP", token, f"target not grounded: {dst.ungrounded_reason}")
  190|         if src.payload["concept_id"] != dst.record_id:
  191|             return _unknown("RELATIONSHIP", token,
  192|                             f"{src.record_id} represents {src.payload['concept_id']}, not {dst.record_id}")
  193|         return _hit("RELATIONSHIP", token, authority="representation_registry",
  194|                     record_id=f"{src.record_id}->{dst.record_id}", record_kind="represents",
  195|                     evidence_class=PROVEN, artifacts=src.artifacts,
  196|                     payload={"representation": src.record_id, "concept_id": dst.record_id})
  197|     src = ground_concept(plane, source)
  198|     if src.status != GROUNDED:
  199|         return _unknown("RELATIONSHIP", token, f"source not grounded: {src.ungrounded_reason}")
  200|     dst = ground_concept(plane, target)
  201|     if dst.status != GROUNDED:
  202|         return _unknown("RELATIONSHIP", token, f"target not grounded: {dst.ungrounded_reason}")
  203|     if src.record_id not in dst.payload["inputs"]:
  204|         return _unknown("RELATIONSHIP", token, f"{src.record_id} is not an input of {dst.record_id}")
  205|     return _hit("RELATIONSHIP", token, authority="concept_contracts",
  206|                 record_id=f"{src.record_id}->{dst.record_id}", record_kind="input_of",
  207|                 evidence_class=PROVEN, artifacts=[_CONCEPTS_FILE],
  208|                 payload={"input": src.record_id, "concept_id": dst.record_id})

### governance.concept_grounding:ground_representation  (src/governance/concept_grounding.py:141-178)
  141| def ground_representation(plane: MeaningPlane, token: str) -> Grounding:
  142|     _status, found = plane.resolve_representation(token)
  143|     if not found:
  144|         return _unknown("REPRESENTATION", token, f"no representation shard declares {token!r}")
  145|     if len(found) > 1:
  146|         return _ambiguous("REPRESENTATION", token, [f"{p}:{k}" for _n, p, k, _v in found])
  147|     from semantics.consumers import representation_consumers
  148| 
  149|     shard_file, producer, key, (section, value) = found[0]
  150|     rid = f"{producer}:{key}"
  151|     artifact = f"{_SHARD_DIR}/{shard_file}"
  152|     if section == "unmapped":
  153|         return _unknown("REPRESENTATION", token, f"{rid} is unmapped: {value}")
  154|     if section == "deprecated":
  155|         return Grounding(
  156|             claim_kind="REPRESENTATION", token=token, status=REFUSED,
  157|             authority="representation_registry", record_id=rid, record_kind="representation",
  158|             artifacts=[artifact], payload={"deprecated": value},
  159|             ungrounded_reason=f"{rid} is deprecated (I-13: marked dead, never asserted): {value}",
  160|             caveats=["REFUSED is not GROUNDED and not UNKNOWN — do not assert this representation."],
  161|         )
  162|     payload = {
  163|         "representation": rid,
  164|         "producer": producer,
  165|         "schema_version": plane.shards[shard_file].get("schema_version"),
  166|         "concept_id": value.get("concept_id"),
  167|         "parameterization": dict(value.get("parameterization") or {}),
  168|         "encoding": value.get("encoding"),
  169|         "absence": value.get("absence"),
  170|         "divergence_ref": value.get("divergence_ref"),
  171|         "consumers": representation_consumers(producer, key),
  172|         "consumers_evidence_class": HEURISTIC,
  173|     }
  174|     return _hit(
  175|         "REPRESENTATION", token, authority="representation_registry", record_id=rid,
  176|         record_kind="representation", evidence_class=PROVEN, artifacts=[artifact],
  177|         payload=payload, caveats=[_CONSUMER_CAVEAT],
  178|     )

### governance.concept_grounding:MeaningPlane.resolve_representation  (src/governance/concept_grounding.py:85-98)
   85|     def resolve_representation(self, token: str) -> tuple[str, list[tuple[str, str, str, Any]]]:
   86|         """('ok'|'none', [(shard_file, producer, key, (section, value))]) over representations,
   87|         deprecated and unmapped."""
   88|         raw = str(token or "").strip()
   89|         producer, _, key = raw.partition(":") if ":" in raw else ("", "", raw)
   90|         found = []
   91|         for name, shard in self.shards.items():
   92|             if producer and shard.get("producer_id") != producer:
   93|                 continue
   94|             for section in ("representations", "deprecated", "unmapped"):
   95|                 entries = shard.get(section) or {}
   96|                 if key in entries:
   97|                     found.append((name, str(shard.get("producer_id")), key, (section, entries[key])))
   98|         return ("ok" if found else "none"), found
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_grounding:_norm_path  src/governance/semantic_grounding.py:154  `def _norm_path(raw: str) -> str:`
- governance.semantic_grounding:_unknown  src/governance/semantic_grounding.py:254  `def _unknown(kind: str, token: str, reason: str, caveats: Optional[list[str]] = None) -> Grounding:`
- governance.semantic_grounding:_hit  src/governance/semantic_grounding.py:228  `def _hit(`
- governance.semantic_grounding:_unanswerable  src/governance/semantic_grounding.py:275  `def _unanswerable(kind: str, token: str, reason: str) -> Grounding:`
- governance.semantic_grounding:SemanticGrounder.ground_noun  src/governance/semantic_grounding.py:456  `def ground_noun(self, token: str) -> Grounding:`
- governance.semantic_grounding:SemanticGrounder._relation_holds  src/governance/semantic_grounding.py:683  `def _relation_holds(`
- governance.concept_grounding:ground_concept  src/governance/concept_grounding.py:103  `def ground_concept(plane: MeaningPlane, token: str) -> Grounding:`
- semantics.consumers:representation_consumers  src/semantics/consumers.py:86  `def representation_consumers(producer: str, key: str) -> list[str]:`  - Modules that read this representation (HEURISTIC).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
governance.semantic_grounding.Grounding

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


============================== PACKET B-0096 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0096 (tier B) - root governance.semantic_grounding:SemanticGrounder.ground
- Intended behaviour (spec):
  [governance.jsonl_claim_catalog] (authority: src/governance/jsonl_claim_catalog.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - JSONL claim catalog — loader + admissibility over the PRIMARY CAN/CANNOT vocabulary.
  - Reads ``docs/governance/jsonl_claim_catalog.yaml`` (PRIMARY, hand-authored) and renders the GENERATED projection ``data/jsonl_claim_catalog.jsonl``. Same PRIMARY -> GENERATED discipline as ``governance.findings_export`` (CLAUDE.md machine-readable truth table): the YAML is the authority, the JSONL is regenerated and never hand-edited, and rendering twice is byte-identical.
  - This module answers *admissibility* only — "may this stream close this claim class?" It is deliberately NOT the grounder: ``ADMITTED`` is not ``GROUNDED``. ``SemanticGrounder.ground_jsonl`` (PR-2) layers the per-class extra checks on top and owns the final status.
  - SCOPE (CLAUDE.md §6.5): advisory. Cataloguing a stream neither identifies it nor grants it authority. ``catalog_stream_status`` is the identity-contract §11 census label and is NEVER an ``identity.check.CheckResult.status`` — the two vocabularies are named apart on purpose.
  - Schema doc: ``docs/reference/schemas.md`` §9.15. Spec: ``docs/governance/JSONL_CLAIM_SURFACE.md``.
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticGrounder.ground_jsonl -> SemanticGrounder._jsonl_catalog -> _refused -> SemanticGrounder._ground_measurement_contract -> _contained_repo_path -> SemanticGrounder._ground_agent_audit_ran -> _read_jsonl_lines -> Catalog.stream_for_path [i]
- Called from: governance.semantic_grounding:SemanticGrounder._ground_bar_structure_snapshot, governance.semantic_grounding:SemanticGrounder._ground_committed_stream, governance.semantic_grounding:SemanticGrounder._ground_finding_export, governance.semantic_grounding:SemanticGrounder._ground_generated_registry, governance.semantic_grounding:SemanticGrounder.ground
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_grounding:SemanticGrounder.ground_jsonl  (src/governance/semantic_grounding.py:999-1121)
  999|     def ground_jsonl(
 1000|         self,
 1001|         token: str,
 1002|         *,
 1003|         relation: str = "",
 1004|         source: str = "",
 1005|         target: str = "",
 1006|     ) -> Grounding:
 1007|         """Fail closed over the JSONL claim catalog. May this stream CLOSE this claim?
 1008| 
 1009|         ``token``    stream path or STR-* id. Empty is legal ONLY for a join-only call (both
 1010|                      ``source`` and ``target`` set). Never opened raw — see ``_contained_repo_path``.
 1011|         ``relation`` REQUIRED CC-* id. Missing or non-CC-* is UNANSWERABLE: catalog existence is
 1012|                      not a check.
 1013|         ``source`` / ``target``  join endpoints (``STR-*`` | ``producer:engine`` |
 1014|                      ``producer:resolver`` | ``family:*``) when BOTH are non-empty. For
 1015|                      ``CC-AGENT-AUDIT-RAN`` only, ``source`` is the tool name and ``target`` must
 1016|                      be empty.
 1017| 
 1018|         Steps 1-7 are normative and ordered; see docs/governance/JSONL_CLAIM_SURFACE.md §6.
 1019|         """
 1020|         from governance.jsonl_claim_catalog import (
 1021|             ADMITTED,
 1022|             NOT_ADMITTED,
 1023|             UNKNOWN_CLASS,
 1024|             UNKNOWN_STREAM,
 1025|             CatalogError,
 1026|             load_catalog,
 1027|         )
 1028| 
 1029|         raw_token = str(token or "").strip()
 1030|         rel = str(relation or "").strip()
 1031|         src = str(source or "").strip()
 1032|         dst = str(target or "").strip()
 1033| 
 1034|         try:
 1035|             catalog = self._jsonl_catalog()
 1036|         except CatalogError as exc:  # fail closed — a broken catalog never grounds
 1037|             return _unanswerable("JSONL", raw_token, f"claim catalog is unusable: {exc}")
 1038| 
 1039|         # 1. relation required.
 1040|         if not rel.startswith("CC-"):
 1041|             return _unanswerable(
 1042|                 "JSONL",
 1043|                 raw_token,
 1044|                 "kind=JSONL requires relation=CC-*; catalog existence is not a check",
 1045|             )
 1046| 
 1047|         # 2. closed vocabulary — never invent a CC-id.
 1048|         row = catalog.claim_class(rel)
 1049|         if row is None:
 1050|             return _unanswerable("JSONL", raw_token, f"unknown claim class {rel!r}; the catalog is closed")
 1051| 
 1052|         # 3. join first: two individually-true lines joined illegally is still a hallucination.
 1053|         #    A forbidden join REFUSES even when `relation` is a CAN. Token may be empty here.
 1054|         if src and dst:
 1055|             join_id = catalog.join_cc(src, dst)
 1056|             if join_id is not None:
 1057|                 return _refused(
 1058|                     raw_token,
 1059|                     join_id,
 1060|                     f"forbidden join {src!r} x {dst!r} — this pair cannot form one object",
 1061|                     payload={"source": src, "target": dst, "requested_relation": rel},
 1062|                 )
 1063| 
 1064|         # 4. polarity CANNOT is always REFUSED (a stream's forbidden_cc is documentation only).
 1065|         if row["polarity"] == "CANNOT":
 1066|             return _refused(
 1067|                 raw_token,
 1068|                 rel,
 1069|                 f"{rel}: {row['why']}",
 1070|                 catalog_stream_status=row["catalog_stream_status"],
 1071|                 payload={"llm_claim": row["llm_claim"], "against": row["against"],
 1072|                          "findings": list(row["findings"])},
 1073|             )
 1074| 
 1075|         # ---- CAN classes from here on ----
 1076| 
 1077|         # 5. token grammar. The three CC-MC-* classes take an MC-* id or an instances/ path and
 1078|         #    resolve through the instance JSON + result log; that grammar ships in PR-3.
 1079|         if rel in _MC_CLAIM_CLASSES:
 1080|             return self._ground_measurement_contract(raw_token, rel)
 1081| 
 1082|         if rel == "CC-AGENT-AUDIT-RAN":
 1083|             return self._ground_agent_audit_ran(catalog, raw_token, src, dst)
 1084| 
 1085|         if rel == "CC-FINDING-EXPORT":
 1086|             return self._ground_finding_export(catalog, raw_token)
 1087| 
 1088|         # Join-only leftover: step 3 did not refuse and there is nothing to resolve.
 1089|         if not raw_token:
 1090|             return _unanswerable("JSONL", raw_token, "token required unless the call is join-only")
 1091| 
 1092|         stream = catalog.stream_for_path(raw_token)
 1093| 
 1094|         # 6. allowed_cc — this stream may simply not close this CAN.
 1095|         verdict = catalog.admissibility(stream, rel)
 1096|         if verdict == UNKNOWN_CLASS:  # unreachable after step 2; kept so the matrix stays total
 1097|             return _unanswerable("JSONL", raw_token, f"unknown claim class {rel!r}")
 1098|         if verdict == UNKNOWN_STREAM:
 1099|             return _unknown(
 1100|                 "JSONL",
 1101|                 raw_token,
 1102|                 f"{raw_token!r} is not a catalogued stream — do not treat it as a check",
 1103|             )
 1104|         if verdict == NOT_ADMITTED:
 1105|             return _unanswerable(
 1106|                 "JSONL",
 1107|                 raw_token,
 1108|                 f"stream {stream['id']} does not close {rel} (allowed_cc: {stream['allowed_cc']})",
 1109|             )
 1110|         assert verdict == ADMITTED  # noqa: S101 - the matrix is total; a new member is a bug
 1111| 
 1112|         # 7. class-specific extra checks. ADMITTED alone never grounds.
 1113|         if rel == "CC-ENVELOPE-SHAPE":
 1114|             return self._ground_envelope_shape(stream, raw_token)
 1115|         if rel == "CC-PROMOTION-LOG":
 1116|             return self._ground_committed_stream(stream, raw_token, rel)
 1117|         if rel in ("CC-HYPOTHESIS-REGISTRY", "CC-SCRIPT-REGISTRY", "CC-SEMANTIC-OS"):
 1118|             return self._ground_generated_registry(stream, raw_token, rel)
 1119|         if rel == "CC-CTX-RUN-SCOPED-OBSERVATION":
 1120|             return self._ground_bar_structure_snapshot(stream, raw_token, rel)
 1121|         return _unknown("JSONL", raw_token, f"no extra check implemented for {rel}")

### governance.semantic_grounding:SemanticGrounder._jsonl_catalog  (src/governance/semantic_grounding.py:1125-1133)
 1125|     def _jsonl_catalog(self):
 1126|         """Cached catalog handle. Loaded lazily so non-JSONL callers never pay for PyYAML."""
 1127|         cached = getattr(self, "_jsonl_catalog_cache", None)
 1128|         if cached is None:
 1129|             from governance.jsonl_claim_catalog import load_catalog
 1130| 
 1131|             cached = load_catalog()
 1132|             self._jsonl_catalog_cache = cached
 1133|         return cached

### governance.semantic_grounding:_refused  (src/governance/semantic_grounding.py:285-313)
  285| def _refused(
  286|     token: str,
  287|     cc_id: str,
  288|     reason: str,
  289|     *,
  290|     catalog_stream_status: Optional[str] = None,
  291|     payload: Optional[dict] = None,
  292| ) -> Grounding:
  293|     """A NAMED refusal: this JSONL may not close this claim.
  294| 
  295|     ``record_id`` is the CC-* id, which already exists in the catalog — so this does not violate
  296|     "never invent a record_id on a non-GROUNDED result". ``evidence_class`` stays TEXT_REFERENCE:
  297|     a refusal is never PROVEN evidence for a market fact.
  298|     """
  299|     return Grounding(
  300|         claim_kind="JSONL",
  301|         token=token,
  302|         status=REFUSED,
  303|         record_id=cc_id,
  304|         record_kind="claim_class",
  305|         evidence_class=TEXT_REFERENCE,
  306|         payload=dict(payload or {}),
  307|         ungrounded_reason=reason,
  308|         caveats=[
  309|             "REFUSED is not GROUNDED and not UNKNOWN — do not use this JSONL as a check.",
  310|         ],
  311|         refusal_class=cc_id,
  312|         catalog_stream_status=catalog_stream_status,
  313|     )

### governance.semantic_grounding:SemanticGrounder._ground_measurement_contract  (src/governance/semantic_grounding.py:1135-1282)
 1135|     def _ground_measurement_contract(self, raw_token: str, rel: str) -> Grounding:
 1136|         """The three CC-MC-* classes. Token is an MC-* id or a contained instances/ path.
 1137| 
 1138|         Resolved through the instance JSON + the committed result log — deliberately NOT through
 1139|         ``stream_for_path``: an instance is a contract document, not a catalogued JSONL stream.
 1140| 
 1141|         SHAPE is not EXECUTION (F-083). ``CC-MC-SCHEMA-SHAPE`` grounds on a valid document even
 1142|         when ``mt00`` is ``UNRUN``; ``CC-MC-RESULT-BINDING`` refuses while UNRUN and grounds only
 1143|         against a real result line. A ``FAIL`` or ``PARTIAL`` run with an honest line GROUNDS —
 1144|         that means the run EXECUTED, not that the experiment passed.
 1145|         """
 1146|         import json as _json
 1147| 
 1148|         from governance import measurement_result_log as _mrl
 1149|         from governance.measurement_result_log import classify_l5_basis, sha256_file
 1150| 
 1151|         INSTANCE_DIR = _mrl.INSTANCE_DIR
 1152|         lines_for_contract = _mrl.lines_for_contract
 1153| 
 1154|         # -- token grammar --
 1155|         path: Optional[Path] = None
 1156|         if raw_token.startswith("MC-"):
 1157|             candidate = INSTANCE_DIR / f"{raw_token}.json"
 1158|             if candidate.exists():
 1159|                 path = candidate
 1160|         elif "measurement_contracts/instances/" in _norm_path(raw_token):
 1161|             path = _contained_repo_path(raw_token)
 1162|         else:
 1163|             return _unanswerable(
 1164|                 "JSONL",
 1165|                 raw_token,
 1166|                 f"{rel} token must be an MC-* id or a path under "
 1167|                 "configs/research/measurement_contracts/instances/",
 1168|             )
 1169|         if path is None or not path.exists():
 1170|             return _unknown("JSONL", raw_token, f"no measurement-contract instance for {raw_token!r}")
 1171| 
 1172|         try:
 1173|             doc = _json.loads(path.read_text(encoding="utf-8"))
 1174|         except (OSError, ValueError) as exc:
 1175|             return _unknown("JSONL", raw_token, f"instance is unreadable: {exc}")
 1176| 
 1177|         contract_id = doc.get("contract_id") or path.stem
 1178|         trust = doc.get("trust_status") or {}
 1179|         # The frozen schema's key is `mt01_matrix_coverage`; `trust_status` is
 1180|         # additionalProperties:false, so a bare `mt01` cannot exist.
 1181|         mt00 = trust.get("mt00")
 1182|         rel_path = str(path.relative_to(_ROOT)).replace("\\", "/")
 1183| 
 1184|         # -- CC-MC-DECLARED-UNEXECUTED is a CANNOT and never reaches here (step 4 refused it) --
 1185| 
 1186|         if rel == "CC-MC-SCHEMA-SHAPE":
 1187|             missing = [k for k in ("schema_version", "contract_id", "evidence_artifacts",
 1188|                                    "trust_status") if k not in doc]
 1189|             if missing:
 1190|                 return _unknown("JSONL", raw_token, f"instance is missing required keys: {missing}")
 1191|             if mt00 not in ("UNRUN", "PASS", "FAIL", "PARTIAL"):
 1192|                 return _unknown("JSONL", raw_token, f"trust_status.mt00 is not an honest token: {mt00!r}")
 1193|             return _hit(
 1194|                 "JSONL",
 1195|                 raw_token,
 1196|                 authority=rel_path,
 1197|                 record_id=contract_id,
 1198|                 record_kind="measurement_contract",
 1199|                 evidence_class=TEXT_REFERENCE,
 1200|                 artifacts=[rel_path],
 1201|                 payload={
 1202|                     "contract_id": contract_id,
 1203|                     "trust_mt00": mt00,
 1204|                     "proves": "the document validates against the frozen contract schema",
 1205|                     "does_not_prove": "that the measurement ever ran (see CC-MC-RESULT-BINDING)",
 1206|                     "authority": "research",
 1207|                 },
 1208|                 caveats=["Shape is not execution — UNRUN is a legal, honest shape (F-083)."],
 1209|             )
 1210| 
 1211|         # -- CC-MC-RESULT-BINDING --
 1212|         if mt00 == "UNRUN":
 1213|             return _refused(
 1214|                 raw_token,
 1215|                 "CC-MC-DECLARED-UNEXECUTED",
 1216|                 f"{contract_id}: trust_status.mt00 is UNRUN — the measurement has not executed",
 1217|                 payload={"contract_id": contract_id, "trust_mt00": mt00},
 1218|             )
 1219| 
 1220|         lines = lines_for_contract(contract_id)
 1221|         if not lines:
 1222|             return _refused(
 1223|                 raw_token,
 1224|                 "CC-MC-DECLARED-UNEXECUTED",
 1225|                 f"{contract_id}: mt00={mt00!r} but no line in configs/research/"
 1226|                 "measurement_result_log.jsonl — declared, not evidenced (F-083)",
 1227|                 payload={"contract_id": contract_id, "trust_mt00": mt00},
 1228|             )
 1229| 
 1230|         line = lines[-1]
 1231|         hashes = line.get("artifact_hashes") or {}
 1232|         for key, declared in (doc.get("evidence_artifacts") or {}).items():
 1233|             if not declared:
 1234|                 continue
 1235|             if declared not in hashes:
 1236|                 return _refused(
 1237|                     raw_token,
 1238|                     "CC-MC-DECLARED-UNEXECUTED",
 1239|                     f"{contract_id}: evidence_artifacts.{key} ({declared}) is unbound by the result line",
 1240|                     payload={"contract_id": contract_id, "unbound_artifact": declared},
 1241|                 )
 1242|             actual = sha256_file(_ROOT / declared)
 1243|             if actual != hashes[declared]:
 1244|                 return _refused(
 1245|                     raw_token,
 1246|                     "CC-MC-DECLARED-UNEXECUTED",
 1247|                     f"{contract_id}: evidence_artifacts.{key} ({declared}) hash does not match the "
 1248|                     "result line",
 1249|                     payload={"contract_id": contract_id, "artifact": declared},
 1250|                 )
 1251| 
 1252|         basis_status = classify_l5_basis(line.get("l5_basis"))
 1253|         if basis_status == "UNIDENTIFIED":
 1254|             return _refused(
 1255|                 raw_token,
 1256|                 "CC-L5-UNIDENTIFIED",
 1257|                 f"{contract_id}: the run-level l5_basis is incomplete or carries an illegal token",
 1258|                 payload={"contract_id": contract_id, "basis_status": basis_status},
 1259|             )
 1260| 
 1261|         return _hit(
 1262|             "JSONL",
 1263|             raw_token,
 1264|             authority="configs/research/measurement_result_log.jsonl",
 1265|             record_id=contract_id,
 1266|             record_kind="measurement_result",
 1267|             evidence_class=TEXT_REFERENCE,
 1268|             artifacts=[rel_path, "configs/research/measurement_result_log.jsonl"],
 1269|             payload={
 1270|                 "contract_id": contract_id,
 1271|                 "trust_mt00": mt00,
 1272|                 "basis_status": basis_status,
 1273|                 "run_id": line.get("run_id"),
 1274|                 "authority": "research",
 1275|                 "proves": "the measurement EXECUTED and its declared artifacts hash-match",
 1276|                 "does_not_prove": "that it passed, or that its result is economic",
 1277|             },
 1278|             caveats=[
 1279|                 "GROUNDED means EXECUTED, not PASSED — a FAIL or PARTIAL run grounds here too.",
 1280|                 "A run-level basis is not an L5 object and is never PRESERVED.",
 1281|             ],
 1282|         )

### governance.semantic_grounding:_contained_repo_path  (src/governance/semantic_grounding.py:316-333)
  316| def _contained_repo_path(raw: str, root: Path = _ROOT) -> Optional[Path]:
  317|     """Resolve a repo-relative token inside the repo, or None. NEVER opens the file.
  318| 
  319|     Absolute tokens, NUL bytes and ``..`` escapes return None so the caller can answer UNKNOWN
  320|     without touching the filesystem. On Windows ``root / "C:/Users/x"`` would otherwise resolve
  321|     outside the repo entirely, which ``is_absolute()`` closes before ``resolve()`` is reached.
  322|     """
  323|     if not raw or "\x00" in raw:
  324|         return None
  325|     candidate = Path(str(raw).strip().replace("\\", "/"))
  326|     if candidate.is_absolute():
  327|         return None
  328|     try:
  329|         resolved = (root / candidate).resolve()
  330|         resolved.relative_to(root.resolve())
  331|     except (OSError, ValueError):
  332|         return None
  333|     return resolved

### governance.semantic_grounding:SemanticGrounder._ground_agent_audit_ran  (src/governance/semantic_grounding.py:1321-1364)
 1321|     def _ground_agent_audit_ran(self, catalog, raw_token: str, src: str, dst: str) -> Grounding:
 1322|         """`source` is the TOOL NAME. Missing file is UNKNOWN (not clone-visible), never REFUSED."""
 1323|         if dst:
 1324|             return _unanswerable("JSONL", raw_token, "CC-AGENT-AUDIT-RAN takes no target")
 1325|         if not src:
 1326|             return _unanswerable(
 1327|                 "JSONL", raw_token, "CC-AGENT-AUDIT-RAN requires source=<tool name>"
 1328|             )
 1329|         stream = catalog.stream_for_path(raw_token) if raw_token else None
 1330|         if stream is None or stream["id"] != "STR-AGENT-AUDIT":
 1331|             return _unanswerable(
 1332|                 "JSONL",
 1333|                 raw_token,
 1334|                 "CC-AGENT-AUDIT-RAN token must be logs/agent_audit.jsonl or STR-AGENT-AUDIT",
 1335|             )
 1336|         # Read the ALLOWLISTED catalog path, never the raw token.
 1337|         path = _contained_repo_path(stream["path"])
 1338|         if path is None or not path.exists():
 1339|             return _unknown(
 1340|                 "JSONL",
 1341|                 raw_token,
 1342|                 f"{stream['path']} is absent — runtime_untracked, not clone-visible",
 1343|                 caveats=["Absence is not a refusal; this stream is gitignored (F-071)."],
 1344|             )
 1345|         for record in _read_jsonl_lines(path):
 1346|             if record.get("tool") == src or record.get("tool_name") == src:
 1347|                 return _hit(
 1348|                     "JSONL",
 1349|                     raw_token,
 1350|                     authority=stream["path"],
 1351|                     record_id="CC-AGENT-AUDIT-RAN",
 1352|                     record_kind="claim_class",
 1353|                     evidence_class=TEXT_REFERENCE,
 1354|                     artifacts=[stream["path"]],
 1355|                     payload={
 1356|                         "tool_name": src,
 1357|                         "timestamp": record.get("timestamp"),
 1358|                         "success": record.get("success"),
 1359|                         "proves": "the tool ran in THIS checkout",
 1360|                         "does_not_prove": "that its result was correct",
 1361|                     },
 1362|                     caveats=["Session-local evidence — another clone cannot reproduce it."],
 1363|                 )
 1364|         return _unknown("JSONL", raw_token, f"no {src!r} invocation in {stream['path']}")

### governance.semantic_grounding:_read_jsonl_lines  (src/governance/semantic_grounding.py:161-176)
  161| def _read_jsonl_lines(path: Path):
  162|     """Yield parsed JSONL records, skipping malformed lines. Never raises."""
  163|     try:
  164|         with path.open("r", encoding="utf-8") as handle:
  165|             for line in handle:
  166|                 line = line.strip()
  167|                 if not line:
  168|                     continue
  169|                 try:
  170|                     record = json.loads(line)
  171|                 except ValueError:
  172|                     continue
  173|                 if isinstance(record, dict):
  174|                     yield record
  175|     except OSError:
  176|         return

### governance.jsonl_claim_catalog:Catalog.stream_for_path  (src/governance/jsonl_claim_catalog.py:122-144)
  122|     def stream_for_path(self, raw: str) -> Optional[dict]:
  123|         """Resolve a token to its stream row: STR-* id, exact path, glob, or a primary_source.
  124| 
  125|         Never opens the token. Exact and primary-source matches win over globs so that a
  126|         committed registry is never captured by a ``**`` runtime pattern.
  127|         """
  128|         token = _norm_path(raw)
  129|         if not token:
  130|             return None
  131|         direct = self._by_stream_id.get(token.strip())
  132|         if direct is not None:
  133|             return direct
  134|         for row in self.streams:
  135|             if _norm_path(row["path"]) == token:
  136|                 return row
  137|         for row in self.streams:
  138|             primary = row.get("primary_source")
  139|             if primary and _norm_path(primary) == token:
  140|                 return row
  141|         for row in self.streams:
  142|             if row["family"] in GLOB_FAMILIES and fnmatch(token, _norm_path(row["path"])):
  143|                 return row
  144|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_grounding:_unanswerable  src/governance/semantic_grounding.py:275  `def _unanswerable(kind: str, token: str, reason: str) -> Grounding:`
- governance.semantic_grounding:SemanticGrounder._ground_finding_export  src/governance/semantic_grounding.py:1284  `def _ground_finding_export(self, catalog, raw_token: str) -> Grounding:`  - GROUNDs from the PRIMARY markdown, which is clone-visible.
- governance.semantic_grounding:_unknown  src/governance/semantic_grounding.py:254  `def _unknown(kind: str, token: str, reason: str, caveats: Optional[list[str]] = None) -> Grounding:`
- governance.semantic_grounding:SemanticGrounder._ground_envelope_shape  src/governance/semantic_grounding.py:1366  `def _ground_envelope_shape(self, stream: dict, raw_token: str) -> Grounding:`  - Proves the SCHEMA carries the envelope keys — from committed sources only.
- governance.semantic_grounding:SemanticGrounder._ground_committed_stream  src/governance/semantic_grounding.py:1392  `def _ground_committed_stream(self, stream: dict, raw_token: str, rel: str) -> Grounding:`  - A committed audit stream: prove the file is present and non-empty in this clone.
- governance.semantic_grounding:SemanticGrounder._ground_generated_registry  src/governance/semantic_grounding.py:1508  `def _ground_generated_registry(self, stream: dict, raw_token: str, rel: str) -> Grounding:`  - A GENERATED registry: the PRIMARY source is the authority, the projection is a view.
- governance.semantic_grounding:SemanticGrounder._ground_bar_structure_snapshot  src/governance/semantic_grounding.py:1418  `def _ground_bar_structure_snapshot(self, stream: dict, raw_token: str, rel: str) -> Grounding:`  - CC-CTX-RUN-SCOPED-OBSERVATION: the identity that separates this stream from the
- governance.jsonl_claim_catalog:Catalog.claim_class  src/governance/jsonl_claim_catalog.py:115  `def claim_class(self, cc_id: str) -> Optional[dict]:`  - The CC-* row, or None when the id is outside the closed vocabulary.
- governance.jsonl_claim_catalog:Catalog.join_cc  src/governance/jsonl_claim_catalog.py:146  `def join_cc(self, source_str: str, target_str: str) -> Optional[str]:`  - The CC-* refusal id for a forbidden join, else None. Order-insensitive.
- governance.jsonl_claim_catalog:Catalog.admissibility  src/governance/jsonl_claim_catalog.py:157  `def admissibility(self, stream: Optional[dict], cc_id: str) -> str:`  - May this stream close this claim class? ``ADMITTED`` is NOT ``GROUNDED``.
- governance.jsonl_claim_catalog:load_catalog  src/governance/jsonl_claim_catalog.py:278  `def load_catalog(path: Path = _CATALOG_YAML) -> Catalog:`  - Load + validate the PRIMARY YAML. Raises CatalogError on any structural defect.
- governance.semantic_grounding:_norm_path  src/governance/semantic_grounding.py:154  `def _norm_path(raw: str) -> str:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
lines_for_contract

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


============================== PACKET B-0097 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0097 (tier B) - root governance.semantic_grounding:SemanticGrounder.ground
- Intended behaviour (spec):
  [governance.jsonl_claim_catalog] (authority: src/governance/jsonl_claim_catalog.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - JSONL claim catalog — loader + admissibility over the PRIMARY CAN/CANNOT vocabulary.
  - Reads ``docs/governance/jsonl_claim_catalog.yaml`` (PRIMARY, hand-authored) and renders the GENERATED projection ``data/jsonl_claim_catalog.jsonl``. Same PRIMARY -> GENERATED discipline as ``governance.findings_export`` (CLAUDE.md machine-readable truth table): the YAML is the authority, the JSONL is regenerated and never hand-edited, and rendering twice is byte-identical.
  - This module answers *admissibility* only — "may this stream close this claim class?" It is deliberately NOT the grounder: ``ADMITTED`` is not ``GROUNDED``. ``SemanticGrounder.ground_jsonl`` (PR-2) layers the per-class extra checks on top and owns the final status.
  - SCOPE (CLAUDE.md §6.5): advisory. Cataloguing a stream neither identifies it nor grants it authority. ``catalog_stream_status`` is the identity-contract §11 census label and is NEVER an ``identity.check.CheckResult.status`` — the two vocabularies are named apart on purpose.
  - Schema doc: ``docs/reference/schemas.md`` §9.15. Spec: ``docs/governance/JSONL_CLAIM_SURFACE.md``.
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticGrounder._ground_finding_export -> SemanticGrounder._ground_envelope_shape [i] -> SemanticGrounder._ground_committed_stream [i] -> SemanticGrounder._ground_generated_registry [i] -> SemanticGrounder._ground_bar_structure_snapshot [i] -> Catalog.claim_class -> Catalog.join_cc [i] -> Catalog.admissibility [i]
- Called from: governance.semantic_grounding:SemanticGrounder.ground_jsonl
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_grounding:SemanticGrounder._ground_finding_export  (src/governance/semantic_grounding.py:1284-1319)
 1284|     def _ground_finding_export(self, catalog, raw_token: str) -> Grounding:
 1285|         """GROUNDs from the PRIMARY markdown, which is clone-visible.
 1286| 
 1287|         Deliberately does NOT require gitignored ``data/findings.jsonl`` — that projection is
 1288|         enrichment (see ``ground_evidence``), and a fresh clone must still be able to run this.
 1289|         """
 1290|         stream = catalog.stream_for_path(raw_token)
 1291|         if stream is None or stream["id"] != "STR-FINDINGS-EXPORT":
 1292|             return _unanswerable(
 1293|                 "JSONL",
 1294|                 raw_token,
 1295|                 "CC-FINDING-EXPORT token must be docs/current-findings.md, data/findings.jsonl, "
 1296|                 "or STR-FINDINGS-EXPORT",
 1297|             )
 1298|         primary = _contained_repo_path(stream["primary_source"])
 1299|         if primary is None or not primary.exists():
 1300|             return _unknown("JSONL", raw_token, "PRIMARY findings doc is not readable")
 1301|         count = len(self.finding_ids)
 1302|         if not count:
 1303|             return _unknown("JSONL", raw_token, "no finding ids parsed from the PRIMARY doc")
 1304|         return _hit(
 1305|             "JSONL",
 1306|             raw_token,
 1307|             authority=stream["primary_source"],
 1308|             record_id="CC-FINDING-EXPORT",
 1309|             record_kind="claim_class",
 1310|             evidence_class=TEXT_REFERENCE,
 1311|             artifacts=[stream["primary_source"]],
 1312|             payload={
 1313|                 "proves": "the finding id exists in the living conclusions doc",
 1314|                 "does_not_prove": "that the conclusion is true, current, or economic",
 1315|                 "finding_count": count,
 1316|                 "authority": "research",
 1317|             },
 1318|             caveats=["Existence only — a registered conclusion is not a validated one."],
 1319|         )

### governance.semantic_grounding:SemanticGrounder._ground_envelope_shape  (src/governance/semantic_grounding.py:1366-1390)
 1366|     def _ground_envelope_shape(self, stream: dict, raw_token: str) -> Grounding:
 1367|         """Proves the SCHEMA carries the envelope keys — from committed sources only.
 1368| 
 1369|         Does not require the gitignored stream file and does not prove any occupancy.
 1370|         """
 1371|         fabric = _ROOT / "src" / "events" / "event_fabric.py"
 1372|         if not fabric.exists():
 1373|             return _unknown("JSONL", raw_token, "src/events/event_fabric.py is absent")
 1374|         if "make_event_envelope" not in _file_symbols(fabric):
 1375|             return _unknown("JSONL", raw_token, "make_event_envelope not found in event_fabric.py")
 1376|         return _hit(
 1377|             "JSONL",
 1378|             raw_token,
 1379|             authority="docs/reference/schemas.md §9.4 + src/events/event_fabric.py",
 1380|             record_id="CC-ENVELOPE-SHAPE",
 1381|             record_kind="claim_class",
 1382|             evidence_class=TEXT_REFERENCE,
 1383|             artifacts=["docs/reference/schemas.md", "src/events/event_fabric.py"],
 1384|             payload={
 1385|                 "stream_id": stream["id"],
 1386|                 "proves": "the stream's SCHEMA carries the event-fabric envelope keys",
 1387|                 "does_not_prove": "that any line exists, or any occupancy the stream would imply",
 1388|             },
 1389|             caveats=["Shape of the contract only — never occupancy."],
 1390|         )

### governance.semantic_grounding:SemanticGrounder._ground_committed_stream  (src/governance/semantic_grounding.py:1392-1416)
 1392|     def _ground_committed_stream(self, stream: dict, raw_token: str, rel: str) -> Grounding:
 1393|         """A committed audit stream: prove the file is present and non-empty in this clone."""
 1394|         path = _contained_repo_path(stream["path"])
 1395|         if path is None or not path.exists():
 1396|             return _unknown("JSONL", raw_token, f"{stream['path']} is absent from this checkout")
 1397|         lines = sum(1 for _ in _read_jsonl_lines(path))
 1398|         if not lines:
 1399|             return _unknown("JSONL", raw_token, f"{stream['path']} carries no records")
 1400|         return _hit(
 1401|             "JSONL",
 1402|             raw_token,
 1403|             authority=stream["path"],
 1404|             record_id=rel,
 1405|             record_kind="claim_class",
 1406|             evidence_class=TEXT_REFERENCE,
 1407|             artifacts=[stream["path"]],
 1408|             payload={
 1409|                 "stream_id": stream["id"],
 1410|                 "record_count": lines,
 1411|                 "proves": "an audited governance event was recorded",
 1412|                 "does_not_prove": "that the promoted or recorded object is profitable",
 1413|                 "authority": "governance",
 1414|             },
 1415|             caveats=["An audit line records that something happened, not that it was good."],
 1416|         )

### governance.semantic_grounding:SemanticGrounder._ground_generated_registry  (src/governance/semantic_grounding.py:1508-1531)
 1508|     def _ground_generated_registry(self, stream: dict, raw_token: str, rel: str) -> Grounding:
 1509|         """A GENERATED registry: the PRIMARY source is the authority, the projection is a view."""
 1510|         primary = stream.get("primary_source")
 1511|         primary_path = _contained_repo_path(primary) if primary else None
 1512|         if primary_path is None or not primary_path.exists():
 1513|             return _unknown(
 1514|                 "JSONL", raw_token, f"PRIMARY source {primary!r} is absent — cannot ground the view"
 1515|             )
 1516|         return _hit(
 1517|             "JSONL",
 1518|             raw_token,
 1519|             authority=primary,
 1520|             record_id=rel,
 1521|             record_kind="claim_class",
 1522|             evidence_class=TEXT_REFERENCE,
 1523|             artifacts=[primary],
 1524|             payload={
 1525|                 "stream_id": stream["id"],
 1526|                 "proves": "the registry is generated from a committed PRIMARY source",
 1527|                 "does_not_prove": "that any entry in it is validated or correct",
 1528|                 "authority": "inventory",
 1529|             },
 1530|             caveats=["Registration is inventory, never authority (CLAUDE.md §6.5)."],
 1531|         )

### governance.semantic_grounding:SemanticGrounder._ground_bar_structure_snapshot  (src/governance/semantic_grounding.py:1418-1506)
 1418|     def _ground_bar_structure_snapshot(self, stream: dict, raw_token: str, rel: str) -> Grounding:
 1419|         """CC-CTX-RUN-SCOPED-OBSERVATION: the identity that separates this stream from the
 1420|         unidentified ones must be PRESENT, not merely declared.
 1421| 
 1422|         `logs/crt_transitions.jsonl` is `CC-L3-GLOBAL-UNIDENTIFIED` for two concrete reasons —
 1423|         an empty instrument and no RESET record — so a claim of the form "the state at bar i was
 1424|         X" cannot be grounded against it. This class is the same claim against a stream that
 1425|         DOES carry identity, so the check verifies exactly the properties that difference rests
 1426|         on rather than trusting the catalog row:
 1427| 
 1428|           - the file exists and carries records;
 1429|           - `instrument`, `corpus_sha256` and `run_id` are populated on the first record;
 1430|           - the file describes ONE run of ONE corpus (a concatenation of two runs would make
 1431|             `bar_index` ambiguous and silently re-create the unidentified failure mode);
 1432|           - `bar_index` is gapless from 0, which is what makes it an occupancy series.
 1433| 
 1434|         Grounding this proves the stream can support "the engine state at this bar of this run".
 1435|         It proves nothing about whether that state is useful, correct, or profitable — the
 1436|         sibling `CC-CTX-NOT-DECISION` refuses that claim outright.
 1437|         """
 1438|         path = _contained_repo_path(raw_token)
 1439|         if path is None or not path.exists():
 1440|             return _unknown(
 1441|                 "JSONL", raw_token,
 1442|                 f"{raw_token} is absent from this checkout (the stream is runtime-untracked; "
 1443|                 "produce it with scripts/research/emit_bar_structure_snapshots.py)",
 1444|             )
 1445|         first = None
 1446|         instruments, corpora, runs = set(), set(), set()
 1447|         indices = []
 1448|         # `_read_jsonl_lines` yields already-PARSED dicts, not raw strings.
 1449|         for rec in _read_jsonl_lines(path):
 1450|             if first is None:
 1451|                 first = rec
 1452|             instruments.add(rec.get("instrument"))
 1453|             corpora.add(rec.get("corpus_sha256"))
 1454|             runs.add(rec.get("run_id"))
 1455|             idx = rec.get("bar_index")
 1456|             if isinstance(idx, int):
 1457|                 indices.append(idx)
 1458|         if first is None:
 1459|             return _unknown("JSONL", raw_token, f"{raw_token} carries no records")
 1460| 
 1461|         missing = [k for k in ("instrument", "corpus_sha256", "run_id") if not first.get(k)]
 1462|         if missing:
 1463|             return _unknown(
 1464|                 "JSONL", raw_token,
 1465|                 f"identity fields absent/empty: {missing} — this stream is UNIDENTIFIED and "
 1466|                 "cannot close a per-bar state claim",
 1467|             )
 1468|         if len(runs) != 1 or len(corpora) != 1 or len(instruments) != 1:
 1469|             return _unknown(
 1470|                 "JSONL", raw_token,
 1471|                 f"stream mixes {len(runs)} runs / {len(corpora)} corpora / "
 1472|                 f"{len(instruments)} instruments — bar_index is ambiguous across them",
 1473|             )
 1474|         gapless = bool(indices) and sorted(indices) == list(range(len(indices)))
 1475|         if not gapless:
 1476|             return _unknown(
 1477|                 "JSONL", raw_token,
 1478|                 "bar_index is not a gapless 0..N-1 series — the stream has coverage holes and "
 1479|                 "is not an occupancy series",
 1480|             )
 1481|         return _hit(
 1482|             "JSONL",
 1483|             raw_token,
 1484|             authority=f"{stream['path']} (SEM-035)",
 1485|             record_id=rel,
 1486|             record_kind="claim_class",
 1487|             evidence_class=TEXT_REFERENCE,
 1488|             artifacts=[raw_token],
 1489|             payload={
 1490|                 "stream_id": stream["id"],
 1491|                 "instrument": first.get("instrument"),
 1492|                 "run_id": first.get("run_id"),
 1493|                 "corpus_sha256": first.get("corpus_sha256"),
 1494|                 "bars": len(indices),
 1495|                 "proves": "this stream identifies the run, instrument and corpus, and covers "
 1496|                           "every bar, so a per-bar ENGINE state can be resolved from it",
 1497|                 "does_not_prove": "that the state is correct, useful, or profitable; nor "
 1498|                                   "anything about the resolver state (that join is "
 1499|                                   "CC-L3-FORBIDDEN-JOIN)",
 1500|                 "authority": "research",
 1501|             },
 1502|             caveats=[
 1503|                 "Observation only. CC-CTX-NOT-DECISION refuses any claim that a context "
 1504|                 "feature influenced a decision.",
 1505|             ],
 1506|         )

### governance.jsonl_claim_catalog:Catalog.join_cc  (src/governance/jsonl_claim_catalog.py:146-155)
  146|     def join_cc(self, source_str: str, target_str: str) -> Optional[str]:
  147|         """The CC-* refusal id for a forbidden join, else None. Order-insensitive."""
  148|         src, dst = str(source_str or "").strip(), str(target_str or "").strip()
  149|         if not src or not dst:
  150|             return None
  151|         for row in self.forbidden_joins:
  152|             a, b = row["source_str"], row["target_str"]
  153|             if (src == a and dst == b) or (src == b and dst == a):
  154|                 return row["cc_id"]
  155|         return None

### governance.jsonl_claim_catalog:Catalog.admissibility  (src/governance/jsonl_claim_catalog.py:157-171)
  157|     def admissibility(self, stream: Optional[dict], cc_id: str) -> str:
  158|         """May this stream close this claim class? ``ADMITTED`` is NOT ``GROUNDED``.
  159| 
  160|         CANNOT is always REFUSED — a stream that omits it from ``forbidden_cc`` does not soften
  161|         it (``forbidden_cc`` is documentation). A CAN outside the stream's ``allowed_cc`` is
  162|         NOT_ADMITTED: that stream does not close that claim.
  163|         """
  164|         row = self.claim_class(cc_id)
  165|         if row is None:
  166|             return UNKNOWN_CLASS
  167|         if row["polarity"] == "CANNOT":
  168|             return REFUSED
  169|         if stream is None:
  170|             return UNKNOWN_STREAM
  171|         return ADMITTED if row["id"] in stream["allowed_cc"] else NOT_ADMITTED
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_grounding:_unanswerable  src/governance/semantic_grounding.py:275  `def _unanswerable(kind: str, token: str, reason: str) -> Grounding:`
- governance.semantic_grounding:_contained_repo_path  src/governance/semantic_grounding.py:316  `def _contained_repo_path(raw: str, root: Path = _ROOT) -> Optional[Path]:`  - Resolve a repo-relative token inside the repo, or None. NEVER opens the file.
- governance.semantic_grounding:_unknown  src/governance/semantic_grounding.py:254  `def _unknown(kind: str, token: str, reason: str, caveats: Optional[list[str]] = None) -> Grounding:`
- governance.semantic_grounding:_hit  src/governance/semantic_grounding.py:228  `def _hit(`
- governance.jsonl_claim_catalog:Catalog.stream_for_path  src/governance/jsonl_claim_catalog.py:122  `def stream_for_path(self, raw: str) -> Optional[dict]:`  - Resolve a token to its stream row: STR-* id, exact path, glob, or a primary_source.
- governance.semantic_grounding:_file_symbols  src/governance/semantic_grounding.py:179  `def _file_symbols(path: Path) -> set[str]:`
- governance.semantic_grounding:_read_jsonl_lines  src/governance/semantic_grounding.py:161  `def _read_jsonl_lines(path: Path):`  - Yield parsed JSONL records, skipping malformed lines. Never raises.
TRIVIAL (omitted, <= 4 lines): Catalog.claim_class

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


============================== PACKET B-0098 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0098 (tier B) - root governance.semantic_query:SemanticIndex.load
- Intended behaviour (spec):
  [governance.semantic_identity] (authority: src/governance/semantic_identity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_identity — Tier-3 derivation for the Semantic File Identity Layer.
  - Pure, dependency-light module. Computes the machine-derived (Tier 3, LOW confidence) slice of ``file_identity`` records for every code-universe path NOT already claimed by a curated (Tier 1/2) record in ``docs/governance/semantic_os/file_identities.yaml``.
  - Why Tier 3 is generated here rather than materialized in the YAML: a Tier-3 row asserts nothing a human decided — it is a pure path transform. Writing ~700+ of them into a tracked, hand-authored file is exactly the "generated content in a hand-authored source" anti-pattern ``SemanticOSRegistry.validate_no_derived_in_source`` exists to prevent; a deleted file would leave a dangling ``physical_path`` if materialized; and ``git diff`` on the curated YAML then shows only human decisions. See ``docs/governance/SEMANTIC_FILE_IDENTITY_REPORT.md`` §3.
  - Importable only by ``governance.semantic_os`` and ``governance.semantic_objects`` — this module is never on the runtime spine (enforced by ``tests/test_semantic_identity.py:: test_identity_layer_touches_no_runtime_module``).
  [governance.semantic_objects] (authority: src/governance/semantic_objects.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_objects — the GENERATED Object layer of the Semantic OS.
  - Every Python file in the repository becomes one Object record. **Nothing here is hand-authored.** Purpose, dependencies, consumers, config keys, tests, ownership, and entry points are all computed by joining artifacts that already exist, and every emitted field carries an explicit evidence class so a reader can tell a proven edge from a name-match.
  - PROVEN derived from the artifact that owns the fact (AST, an exact-path registry join) HEURISTIC a curated classification, or a name-based match that could be wrong TEXT_REFERENCE a textual hit — evidence that a string appears, nothing more
  - The universe is **disk enumeration**, never an artifact's row count. Artifacts are *enrichments*. This matters: the encyclopedia's 813 rows are stale against 844 code files on disk, and ``module_attribution`` covers 463 of 472 ``src/`` modules. Taking any of them as the denominator would silently under-report. ``coverage_report()`` publishes each gap instead of hiding it.
  - Import edges come from a fresh ``ast`` walk (``ast_import_census``), NOT from ``graph.dot``. ``graph.dot`` is ``src/``-scoped AND independently stale (measured 2026-08-08: 347 nodes vs 472 files), so it is kept only as a corroborating cross-check in ``graph_dot_agreement``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _tier3_record -> derive_semantic_name -> resolve_identity_index [i] -> _source_facts [i] -> _is_main_guard -> _kind_for [i]
- Called from: governance.semantic_identity:derive_tier3_identities, governance.semantic_objects:build_objects

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_identity:_tier3_record  (src/governance/semantic_identity.py:88-116)
   88| def _tier3_record(rid: str, path: str, derivation: str) -> dict:
   89|     return {
   90|         "id": rid,
   91|         "kind": "file_identity",
   92|         "semantic_name": derive_semantic_name(rid),
   93|         "physical_path": path,
   94|         "status": "ACTIVE",
   95|         "authority": "advisory",
   96|         "tier": 3,
   97|         "confidence": "LOW",
   98|         "provenance": "DERIVED",
   99|         "derivation": derivation,
  100|         "canonical": True,
  101|         "role": "UNKNOWN",
  102|         "semantic_layer": "UNCLASSIFIED",
  103|         "filename_semantic_status": "UNKNOWN",
  104|         "filename_status_reason": (
  105|             f"Not reviewed. Slug derived from path by {derivation} — no human has read this "
  106|             "file's source."
  107|         ),
  108|         "aliases": [],
  109|         "concept_ids": [],
  110|         "miar_entry": None,
  111|         "summary_50": "",
  112|         "why_this_identity": "",
  113|         "evidence": [],
  114|         "supersedes": None,
  115|         "superseded_by": None,
  116|     }

### governance.semantic_identity:derive_semantic_name  (src/governance/semantic_identity.py:80-85)
   80| def derive_semantic_name(rid: str) -> str:
   81|     """Title-cased display name from the id's last segment (dedup suffix stripped)."""
   82|     slug_part = rid.rsplit(".", 1)[-1]
   83|     base = _DEDUP_SUFFIX_RE.sub("", slug_part)
   84|     words = [w for w in base.split("_") if w]
   85|     return " ".join(w.capitalize() for w in words) or slug_part

### governance.semantic_identity:resolve_identity_index  (src/governance/semantic_identity.py:153-170)
  153| def resolve_identity_index(curated: dict[str, dict], derived: Iterable[dict]) -> dict[str, dict]:
  154|     """``physical_path -> canonical file_identity record``. The single join point for OBJ + Excel.
  155| 
  156|     Curated always wins on a path collision (there should never be one — ``derive_tier3_identities``
  157|     already skips curated paths — but this keeps the join defensive rather than order-dependent).
  158|     """
  159|     out: dict[str, dict] = {}
  160|     for rid, record in sorted(curated.items()):
  161|         if record.get("canonical") is not True:
  162|             continue
  163|         path = str(record.get("physical_path") or "").replace("\\", "/")
  164|         if path:
  165|             out[path] = record
  166|     for record in sorted(derived, key=lambda r: r["id"]):
  167|         path = record.get("physical_path")
  168|         if path and path not in out:
  169|             out[path] = record
  170|     return out

### governance.semantic_objects:_source_facts  (src/governance/semantic_objects.py:322-356)
  322| def _source_facts(rel_path: str, root: Path = _ROOT) -> dict:
  323|     raw = b""
  324|     try:
  325|         raw = (root / rel_path).read_bytes()
  326|     except Exception:  # noqa: BLE001
  327|         pass
  328|     tree, err = _parse(rel_path, root)
  329|     facts = {
  330|         "bytes": len(raw),
  331|         "sha256": hashlib.sha256(raw).hexdigest() if raw else None,
  332|         "classes": [],
  333|         "functions": [],
  334|         "has_main": False,
  335|         "parse_error": err or None,
  336|         "docstring_line1": None,
  337|         "dynamic_import_risk": False,
  338|     }
  339|     text = raw.decode("utf-8-sig", errors="replace")
  340|     facts["dynamic_import_risk"] = bool(
  341|         re.search(r"\bimportlib\b|\b__import__\s*\(", text)
  342|     )
  343|     if tree is None:
  344|         return facts
  345|     facts["has_main"] = any(_is_main_guard(node) for node in tree.body)
  346|     facts["classes"] = sorted(
  347|         n.name for n in tree.body if isinstance(n, ast.ClassDef)
  348|     )
  349|     facts["functions"] = sorted(
  350|         n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
  351|     )
  352|     doc = ast.get_docstring(tree)
  353|     if doc:
  354|         first = doc.strip().splitlines()[0].strip()
  355|         facts["docstring_line1"] = first or None
  356|     return facts

### governance.semantic_objects:_is_main_guard  (src/governance/semantic_objects.py:310-319)
  310| def _is_main_guard(node: ast.stmt) -> bool:
  311|     """True for a top-level ``if __name__ == "__main__":`` block (AST, not a text scan)."""
  312|     if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
  313|         return False
  314|     test = node.test
  315|     left_is_name = isinstance(test.left, ast.Name) and test.left.id == "__name__"
  316|     if not left_is_name or not test.comparators:
  317|         return False
  318|     right = test.comparators[0]
  319|     return isinstance(right, ast.Constant) and right.value == "__main__"

### governance.semantic_objects:_kind_for  (src/governance/semantic_objects.py:167-174)
  167| def _kind_for(rel_path: str) -> str:
  168|     if rel_path.startswith("src/"):
  169|         return "module"
  170|     if rel_path.startswith("tests/"):
  171|         return "test"
  172|     if rel_path.startswith("scripts/"):
  173|         return "script"
  174|     return "root_script"
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_objects:_parse  src/governance/semantic_objects.py:232  `def _parse(rel_path: str, root: Path = _ROOT) -> tuple[Optional[ast.Module], str]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], ?.sha256[2]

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


============================== PACKET B-0099 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0099 (tier B) - root governance.semantic_identity:validate_projection
- Intended behaviour (spec):
  [governance.semantic_identity] (authority: src/governance/semantic_identity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_identity — Tier-3 derivation for the Semantic File Identity Layer.
  - Pure, dependency-light module. Computes the machine-derived (Tier 3, LOW confidence) slice of ``file_identity`` records for every code-universe path NOT already claimed by a curated (Tier 1/2) record in ``docs/governance/semantic_os/file_identities.yaml``.
  - Why Tier 3 is generated here rather than materialized in the YAML: a Tier-3 row asserts nothing a human decided — it is a pure path transform. Writing ~700+ of them into a tracked, hand-authored file is exactly the "generated content in a hand-authored source" anti-pattern ``SemanticOSRegistry.validate_no_derived_in_source`` exists to prevent; a deleted file would leave a dangling ``physical_path`` if materialized; and ``git diff`` on the curated YAML then shows only human decisions. See ``docs/governance/SEMANTIC_FILE_IDENTITY_REPORT.md`` §3.
  - Importable only by ``governance.semantic_os`` and ``governance.semantic_objects`` — this module is never on the runtime spine (enforced by ``tests/test_semantic_identity.py:: test_identity_layer_touches_no_runtime_module``).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_projection
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_identity:validate_projection  (src/governance/semantic_identity.py:173-211)
  173| def validate_projection(
  174|     curated: dict[str, dict], derived: list[dict], paths: Iterable[str]
  175| ) -> list[str]:
  176|     """Projection-level invariants the per-record schema validator cannot see on its own.
  177| 
  178|     (a) no derived id collides with a curated id (would silently shadow a human decision);
  179|     (b) derived ids are unique among themselves;
  180|     (c) curated ∪ derived paths == the full path universe (total coverage, no gaps, no strays).
  181|     """
  182|     errors: list[str] = []
  183|     curated_ids = set(curated)
  184|     derived_ids = [r["id"] for r in derived]
  185| 
  186|     dup_curated = sorted(set(derived_ids) & curated_ids)
  187|     if dup_curated:
  188|         errors.append(f"derived id(s) collide with curated id(s): {dup_curated}")
  189| 
  190|     seen: dict[str, int] = {}
  191|     for rid in derived_ids:
  192|         seen[rid] = seen.get(rid, 0) + 1
  193|     dup_within = sorted(r for r, n in seen.items() if n > 1)
  194|     if dup_within:
  195|         errors.append(f"derived id(s) collide with each other: {dup_within}")
  196| 
  197|     curated_paths = {
  198|         str(r.get("physical_path") or "").replace("\\", "/") for r in curated.values()
  199|     }
  200|     derived_paths = {r["physical_path"] for r in derived}
  201|     universe = {p.replace("\\", "/") for p in paths}
  202|     covered = curated_paths | derived_paths
  203| 
  204|     missing = sorted(universe - covered)
  205|     if missing:
  206|         errors.append(f"{len(missing)} path(s) have no file_identity at all (sample {missing[:5]})")
  207|     extra = sorted(covered - universe)
  208|     if extra:
  209|         errors.append(f"file_identity references path(s) outside the universe (sample {extra[:5]})")
  210| 
  211|     return errors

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


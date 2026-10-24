
============================== PACKET B-0074 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0074 (tier B) - root governance.provenance_derivation:attestation_binding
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): attestation_binding -> build_binding -> _validate_binding
- Called from: governance.provenance_derivation:d1_contract_content_hash, governance.provenance_derivation:d2_execution_by_contract, governance.provenance_derivation:d3_hypothesis_backlink, governance.provenance_derivation:d4_family_claim_cell, governance.provenance_derivation:d5_manifest_affected_files

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_derivation:attestation_binding  (src/governance/provenance_derivation.py:295-302)
  295| def attestation_binding(*, slot: str, target_id: str, by: str, utc: str,
  296|                         basis: str, authority: str, resolves: bool = True) -> dict:
  297|     """Build one ATTESTED binding. All four attestation fields are required and validated."""
  298|     return build_binding(
  299|         slot=slot, target_id=target_id, resolution=ATTESTED, resolves=resolves,
  300|         witness=basis,
  301|         attestation={"by": by, "utc": utc, "basis": basis, "authority": authority},
  302|     )

### governance.provenance_record:build_binding  (src/governance/provenance_record.py:149-174)
  149| def build_binding(
  150|     *,
  151|     slot: str,
  152|     target_id: str,
  153|     resolution: str,
  154|     resolves: bool,
  155|     witness: str = "",
  156|     target_sha256: Optional[str] = None,
  157|     derivation: Optional[Mapping[str, Any]] = None,
  158|     attestation: Optional[Mapping[str, Any]] = None,
  159| ) -> dict:
  160|     """Assemble one validated slot binding. `target_kind` is derived from the slot, never passed."""
  161|     if slot not in SLOTS:
  162|         raise ProvenanceError(f"unknown slot {slot!r}; expected one of {list(SLOTS)}")
  163|     binding = {
  164|         "target_kind": TARGET_KINDS[slot],
  165|         "target_id": target_id,
  166|         "resolution": resolution,
  167|         "resolves": bool(resolves),
  168|         "witness": witness,
  169|         "target_sha256": target_sha256,
  170|         "derivation": dict(derivation) if derivation is not None else None,
  171|         "attestation": dict(attestation) if attestation is not None else None,
  172|     }
  173|     _validate_binding(slot, binding)
  174|     return binding

### governance.provenance_record:_validate_binding  (src/governance/provenance_record.py:177-227)
  177| def _validate_binding(slot: str, b: Mapping[str, Any]) -> None:
  178|     if b.get("target_kind") != TARGET_KINDS[slot]:
  179|         raise ProvenanceError(
  180|             f"{slot}: target_kind {b.get('target_kind')!r} != {TARGET_KINDS[slot]!r}")
  181|     if not str(b.get("target_id") or "").strip():
  182|         raise ProvenanceError(f"{slot}: target_id is required")
  183| 
  184|     resolution = b.get("resolution")
  185|     if resolution not in RESOLUTIONS:
  186|         raise ProvenanceError(
  187|             f"{slot}: resolution must be one of {sorted(RESOLUTIONS)} — UNKNOWN is recorded by "
  188|             f"OMITTING the binding, never by asserting it"
  189|         )
  190| 
  191|     derivation, attestation = b.get("derivation"), b.get("attestation")
  192| 
  193|     # INVARIANT 1: DERIVED <=> a registered, versioned rule.
  194|     if resolution == DERIVED:
  195|         if not isinstance(derivation, Mapping):
  196|             raise ProvenanceError(f"{slot}: resolution=DERIVED requires a derivation block")
  197|         rule_id = derivation.get("rule_id")
  198|         if rule_id not in DERIVATION_RULES:
  199|             raise ProvenanceError(
  200|                 f"{slot}: derivation.rule_id {rule_id!r} is not a registered rule "
  201|                 f"{sorted(DERIVATION_RULES)} — an unnameable rule cannot be re-run, and a backfill "
  202|                 f"that cannot be re-run is a guess"
  203|             )
  204|         if derivation.get("rule_version") != DERIVATION_RULES[rule_id]:
  205|             raise ProvenanceError(
  206|                 f"{slot}: derivation.rule_version {derivation.get('rule_version')!r} != registered "
  207|                 f"{DERIVATION_RULES[rule_id]!r} for {rule_id}"
  208|             )
  209|     elif derivation is not None:
  210|         raise ProvenanceError(f"{slot}: derivation present but resolution is {resolution!r}")
  211| 
  212|     # INVARIANT 2: ATTESTED <=> all four attestation fields, non-empty.
  213|     if resolution == ATTESTED:
  214|         if not isinstance(attestation, Mapping):
  215|             raise ProvenanceError(f"{slot}: resolution=ATTESTED requires an attestation block")
  216|         missing = [f for f in _ATTESTATION_FIELDS if not str(attestation.get(f) or "").strip()]
  217|         if missing:
  218|             raise ProvenanceError(
  219|                 f"{slot}: attestation missing {missing} — an attestation is a claim someone stands "
  220|                 f"behind, so it records who, when, on what basis, and under whose authority"
  221|             )
  222|     elif attestation is not None:
  223|         raise ProvenanceError(f"{slot}: attestation present but resolution is {resolution!r}")
  224| 
  225|     digest = b.get("target_sha256")
  226|     if digest is not None and not (isinstance(digest, str) and len(digest) == 64):
  227|         raise ProvenanceError(f"{slot}: target_sha256 is not a sha256 hex digest")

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


============================== PACKET B-0075 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0075 (tier B) - root governance.provenance_record:build_record
- Intended behaviour (spec):
  [governance.provenance_record] (authority: src/governance/provenance_record.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_record.py — the Provenance Spine's append-only record (MPA v1, Phase 1).
  - Closes the hole the 2026-08-26 research-DAG audit measured: the repository had no PLACE to record why a decision was made. Provenance lived as free text scattered across artifacts never designed to carry it, so `originating_measurement_basis` was 100% UNKNOWN and `DECISION_PROMOTION` — the only surface that changes what production runs — was 96.67% UNKNOWN.
  - A record binds one claim-bearing decision to four typed slots:
  - EVIDENCE · HYPOTHESIS · MEASUREMENT CONTRACT · MEASUREMENT EXECUTION
  - **The contract/execution split is the point.** The audit had ONE `originating_measurement_basis` slot, so naming a contract and running it were indistinguishable (its `U4_DECLARED_NOT_EXECUTED` rule fired 56 times). Separating them makes "declared but never executed" a queryable state instead of a footnote — the same F-083 defect class, promoted to a first-class field.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_record -> append_record [i] -> _validate_line -> _as_list -> classify_chain -> current_record [i] -> records_for -> iter_records
- Called from: governance.provenance_resolver:_chain, scripts.governance.provenance_query:_record_one, scripts.governance.provenance_query:cmd_attest, scripts.governance.provenance_query:cmd_backfill, scripts.governance.provenance_query:cmd_ledger

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_record:build_record  (src/governance/provenance_record.py:271-318)
  271| def build_record(
  272|     *,
  273|     timestamp: str,
  274|     subject_type: str,
  275|     subject_id: str,
  276|     source_path: str,
  277|     source_sha256: Optional[str] = None,
  278|     slots: Optional[Mapping[str, Any]] = None,
  279|     notes: str = "",
  280| ) -> dict:
  281|     """Assemble a validated record. `chain_class`/`chain_complete` are DERIVED, never supplied."""
  282|     if subject_type not in SUBJECT_TYPES:
  283|         raise ProvenanceError(
  284|             f"subject_type {subject_type!r} not in {sorted(SUBJECT_TYPES)}")
  285| 
  286|     normalised: dict[str, Any] = {}
  287|     for slot in SLOTS:
  288|         bindings = _as_list((slots or {}).get(slot))
  289|         for b in bindings:
  290|             _validate_binding(slot, b)
  291|         if slot in SINGLE_VALUED and len(bindings) > 1:
  292|             raise ProvenanceError(f"{slot} holds at most one binding, got {len(bindings)}")
  293|         normalised[slot] = bindings if slot == "evidence" else (bindings[0] if bindings else None)
  294| 
  295|     chain_class, chain_complete = classify_chain(normalised)
  296|     stamp = re.sub(r"[^0-9T]", "", timestamp.split(".")[0]).rstrip("Z")[:15]
  297|     slug = re.sub(r"[^A-Za-z0-9._:-]", "-", subject_id)[:48].strip("-") or "unknown"
  298| 
  299|     record = {
  300|         "record_id": f"PV-{stamp}Z-{subject_type}-{slug}",
  301|         "timestamp": timestamp,
  302|         "kind": KIND,
  303|         "schema": SCHEMA,
  304|         "subject": {
  305|             "type": subject_type,
  306|             "id": subject_id,
  307|             "source_path": source_path,
  308|             "source_sha256": source_sha256,
  309|         },
  310|         "slots": normalised,
  311|         "chain_class": chain_class,
  312|         "chain_complete": chain_complete,
  313|         "authority": "research",
  314|         "grants_authority": False,
  315|         "notes": notes,
  316|     }
  317|     _validate_line(record)
  318|     return record

### governance.provenance_record:append_record  (src/governance/provenance_record.py:369-378)
  369| def append_record(record: Mapping[str, Any], path: Optional[Path] = None) -> None:
  370|     """Append one validated record. Append-only — a correction is a NEW record, never an edit."""
  371|     path = LEDGER if path is None else path
  372|     _validate_line(record)
  373|     path.parent.mkdir(parents=True, exist_ok=True)
  374|     if not path.exists():
  375|         path.write_text(json.dumps(META_LINE, ensure_ascii=False, sort_keys=True) + "\n",
  376|                         encoding="utf-8")
  377|     with path.open("a", encoding="utf-8") as handle:
  378|         handle.write(json.dumps(dict(record), ensure_ascii=False, sort_keys=True) + "\n")

### governance.provenance_record:_validate_line  (src/governance/provenance_record.py:321-366)
  321| def _validate_line(line: Mapping[str, Any]) -> None:
  322|     if line.get("kind") != KIND:
  323|         raise ProvenanceError(f"kind must be {KIND!r}")
  324|     if line.get("schema") != SCHEMA:
  325|         raise ProvenanceError(f"schema must be {SCHEMA!r}")
  326|     for key in ("record_id", "timestamp"):
  327|         if not str(line.get(key) or "").strip():
  328|             raise ProvenanceError(f"{key} is required")
  329|     if not _RECORD_ID_RE.match(str(line.get("record_id"))):
  330|         raise ProvenanceError(f"record_id {line.get('record_id')!r} is malformed")
  331| 
  332|     subject = line.get("subject")
  333|     if not isinstance(subject, Mapping):
  334|         raise ProvenanceError("subject block is required")
  335|     if subject.get("type") not in SUBJECT_TYPES:
  336|         raise ProvenanceError(f"subject.type must be one of {sorted(SUBJECT_TYPES)}")
  337|     for key in ("id", "source_path"):
  338|         if not str(subject.get(key) or "").strip():
  339|             raise ProvenanceError(f"subject.{key} is required")
  340| 
  341|     # PINNED: this surface never grants authority (CLAUDE.md §6.5). Provenance completeness is not
  342|     # validity. A chain being recoverable says nothing about whether the claim it leads to is true.
  343|     if line.get("grants_authority") is not False:
  344|         raise ProvenanceError("grants_authority is const false on a provenance record")
  345|     if line.get("authority") != "research":
  346|         raise ProvenanceError("authority is const 'research' on a provenance record")
  347| 
  348|     slots = line.get("slots")
  349|     if not isinstance(slots, Mapping):
  350|         raise ProvenanceError("slots block is required")
  351|     for slot in SLOTS:
  352|         for b in _as_list(slots.get(slot)):
  353|             _validate_binding(slot, b)
  354| 
  355|     # INVARIANT 3: the computed classification is the only classification.
  356|     expected_class, expected_complete = classify_chain(slots)
  357|     if line.get("chain_class") != expected_class:
  358|         raise ProvenanceError(
  359|             f"chain_class {line.get('chain_class')!r} disagrees with the bindings "
  360|             f"({expected_class!r}) — it is DERIVED, never caller-supplied"
  361|         )
  362|     if line.get("chain_complete") is not expected_complete:
  363|         raise ProvenanceError(
  364|             f"chain_complete {line.get('chain_complete')!r} disagrees with the bindings "
  365|             f"({expected_complete!r}) — it is DERIVED, never caller-supplied"
  366|         )

### governance.provenance_record:_as_list  (src/governance/provenance_record.py:258-265)
  258| def _as_list(value: Any) -> list[dict]:
  259|     if value is None:
  260|         return []
  261|     if isinstance(value, Mapping):
  262|         return [dict(value)]
  263|     if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
  264|         return [dict(v) for v in value]
  265|     raise ProvenanceError(f"slot value must be a binding, a list of bindings, or None: {value!r}")

### governance.provenance_record:classify_chain  (src/governance/provenance_record.py:233-255)
  233| def classify_chain(slots: Mapping[str, Any]) -> tuple[str, bool]:
  234|     """Return (chain_class, chain_complete). DERIVED, never caller-supplied.
  235| 
  236|     `chain_complete` requires every one of the four slots to carry at least one binding that
  237|     RESOLVES. A binding that names a target which does not exist is recorded (so the dangling
  238|     citation is visible) but does not complete the chain — the audit's own rule that a dangling
  239|     citation never scores EXPLICIT.
  240|     """
  241|     resolving: list[str] = []
  242|     complete = True
  243|     for slot in SLOTS:
  244|         bindings = _as_list(slots.get(slot))
  245|         ok = [b for b in bindings if b.get("resolves")]
  246|         if not ok:
  247|             complete = False
  248|             continue
  249|         resolving.extend(str(b.get("resolution")) for b in ok)
  250| 
  251|     if not resolving:
  252|         return UNKNOWN, False
  253|     # Weakest present wins.
  254|     weakest = max(resolving, key=lambda r: RESOLUTION_ORDER.index(r))
  255|     return weakest, complete

### governance.provenance_record:records_for  (src/governance/provenance_record.py:400-407)
  400| def records_for(subject_type: str, subject_id: str,
  401|                 path: Optional[Path] = None) -> list[dict]:
  402|     """Every record for one subject, in append order — the last is the current correction."""
  403|     return [
  404|         r for r in iter_records(path)
  405|         if (r.get("subject") or {}).get("type") == subject_type
  406|         and (r.get("subject") or {}).get("id") == subject_id
  407|     ]

### governance.provenance_record:iter_records  (src/governance/provenance_record.py:381-397)
  381| def iter_records(path: Optional[Path] = None) -> Iterator[dict]:
  382|     """Yield non-meta records in append order. A missing ledger yields nothing."""
  383|     path = LEDGER if path is None else path
  384|     try:
  385|         text = path.read_text(encoding="utf-8")
  386|     except OSError:
  387|         return
  388|     for raw in text.splitlines():
  389|         raw = raw.strip()
  390|         if not raw:
  391|             continue
  392|         try:
  393|             record = json.loads(raw)
  394|         except ValueError:
  395|             continue
  396|         if isinstance(record, dict) and record.get("kind") == KIND:
  397|             yield record
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_record:_validate_binding  src/governance/provenance_record.py:177  `def _validate_binding(slot: str, b: Mapping[str, Any]) -> None:`
TRIVIAL (omitted, <= 4 lines): current_record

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


============================== PACKET B-0076 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0076 (tier B) - root governance.provenance_resolver:ChainResult.to_dict
- Intended behaviour (spec):
  [governance.provenance_resolver] (authority: src/governance/provenance_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_resolver.py — read-only slot resolution over the EXISTING record systems (Phase 2).
  - Answers, for one claim-bearing decision, "what does its own record already say?" — without writing anything and without touching the findings architecture. The resolver only ever produces EXPLICIT bindings or nothing: it reports what a subject literally carries. Backfill (DERIVED/ATTESTED) is a separate module, `provenance_derivation.py`, so the two can never be confused.
  - Result shape deliberately mirrors `src/validation_access/ladder.py` (`RungResult` / `LadderResult`): per-slot `status` + `summary` + `details` + `blockers` + `evidence_paths`, and an `overall_status` with an `authority_note`. Reusing that shape means an operator reading a provenance chain reads the same object they already read for the validation ladder.
  - Sources, all pre-existing and unmodified:
  - FINDING docs/current-findings.md (Contract: / Family: / Evidence:) DECISION docs/governance/build_manifests/*.impact.json (objective / affected_files) PROMOTION configs/promotion_log.jsonl (10 keys, ZERO evidence binding) CLOSURE docs/governance/closure_authority_index.json (authoritative_artifact)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ChainResult.to_dict -> resolve_finding [i] -> resolve_decision [i] -> resolve_promotion [i] -> all_subjects [i] -> finding_blocks -> promotion_lines -> closure_surfaces
- Called from: governance.provenance_resolver:resolve_closure, scripts.governance.provenance_query:cmd_backfill, scripts.governance.provenance_query:cmd_coverage, scripts.governance.provenance_query:cmd_unresolved

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_resolver:resolve_finding  (src/governance/provenance_resolver.py:385-400)
  385| def resolve_finding(fid: str, *, blocks: Optional[dict[str, str]] = None) -> ChainResult:
  386|     blocks = blocks if blocks is not None else finding_blocks()
  387|     text = blocks.get(fid, "")
  388|     fields = {k.lower(): v for k, v in _FIELD_RE.findall(text)}
  389|     tracked = tracked_paths()
  390|     ids, _ = contract_ids_and_hashes()
  391|     known_h = {h["id"] for h in hypotheses()}
  392| 
  393|     contract = _resolve_contract(fields.get("contract"), ids, tracked)
  394|     slots = {
  395|         "evidence": _resolve_evidence(text, [], tracked),
  396|         "hypothesis": _resolve_hypothesis(text, known_h),
  397|         "contract": contract,
  398|         "execution": _resolve_execution(contract, executions_by_contract()),
  399|     }
  400|     return _chain("FINDING", fid, _rel(FINDINGS_DOC), _sha256(FINDINGS_DOC), slots)

### governance.provenance_resolver:resolve_decision  (src/governance/provenance_resolver.py:403-421)
  403| def resolve_decision(change_id: str) -> ChainResult:
  404|     path = MANIFEST_DIR / f"{change_id}.impact.json"
  405|     try:
  406|         body = json.loads(path.read_text(encoding="utf-8"))
  407|         text = path.read_text(encoding="utf-8")
  408|     except (OSError, ValueError):
  409|         body, text = {}, ""
  410|     tracked = tracked_paths()
  411|     ids, _ = contract_ids_and_hashes()
  412|     known_h = {h["id"] for h in hypotheses()}
  413| 
  414|     contract = _resolve_contract(body.get("measurement_contract"), ids, tracked)
  415|     slots = {
  416|         "evidence": _resolve_evidence(text, body.get("affected_files") or [], tracked),
  417|         "hypothesis": _resolve_hypothesis(text, known_h),
  418|         "contract": contract,
  419|         "execution": _resolve_execution(contract, executions_by_contract()),
  420|     }
  421|     return _chain("DECISION", change_id, _rel(path), _sha256(path), slots)

### governance.provenance_resolver:resolve_promotion  (src/governance/provenance_resolver.py:440-460)
  440| def resolve_promotion(timestamp: str) -> ChainResult:
  441|     """A promotion line's natural key is its `timestamp`. The line schema is NEVER modified."""
  442|     line = next((r for r in promotion_lines() if r.get("timestamp") == timestamp), {})
  443|     text = json.dumps(line, ensure_ascii=False)
  444|     tracked = tracked_paths()
  445|     ids, _ = contract_ids_and_hashes()
  446| 
  447|     contract = _resolve_contract(None, ids, tracked)
  448|     slots = {
  449|         "evidence": _resolve_evidence(text, [], tracked),
  450|         "hypothesis": _resolve_hypothesis(text, {h["id"] for h in hypotheses()}),
  451|         "contract": contract,
  452|         "execution": _resolve_execution(contract, executions_by_contract()),
  453|     }
  454|     for slot in slots.values():
  455|         if slot.status == ABSENT:
  456|             slot.blockers.append(
  457|                 "a promotion line carries no field that could bind it to evidence — nothing to "
  458|                 "derive FROM (see MPA §G: ATTESTED is the only honest path here)"
  459|             )
  460|     return _chain("PROMOTION", timestamp, _rel(PROMOTION_LOG), _sha256(PROMOTION_LOG), slots)

### governance.provenance_resolver:all_subjects  (src/governance/provenance_resolver.py:500-510)
  500| def all_subjects() -> list[tuple[str, str]]:
  501|     """Every subject the four record systems currently contain."""
  502|     out: list[tuple[str, str]] = []
  503|     out.extend(("FINDING", fid) for fid in sorted(finding_blocks()))
  504|     out.extend(("DECISION", p.name[: -len(".impact.json")])
  505|                for p in sorted(MANIFEST_DIR.glob("*.impact.json")))
  506|     out.extend(("PROMOTION", str(r.get("timestamp"))) for r in promotion_lines()
  507|                if r.get("timestamp"))
  508|     out.extend(("CLOSURE", str(s.get("surface_id"))) for s in closure_surfaces()
  509|                if s.get("surface_id"))
  510|     return out

### governance.provenance_resolver:finding_blocks  (src/governance/provenance_resolver.py:137-148)
  137| def finding_blocks() -> dict[str, str]:
  138|     """{F-id: block text} from the AUTHORITATIVE doc. Read-only; the doc is never modified."""
  139|     try:
  140|         text = FINDINGS_DOC.read_text(encoding="utf-8")
  141|     except OSError:
  142|         return {}
  143|     marks = [(m.group(1), m.start()) for m in _FINDING_HEAD_RE.finditer(text)]
  144|     out: dict[str, str] = {}
  145|     for i, (fid, start) in enumerate(marks):
  146|         end = marks[i + 1][1] if i + 1 < len(marks) else len(text)
  147|         out[fid] = text[start:end]
  148|     return out

### governance.provenance_resolver:promotion_lines  (src/governance/provenance_resolver.py:424-437)
  424| def promotion_lines() -> list[dict]:
  425|     try:
  426|         text = PROMOTION_LOG.read_text(encoding="utf-8")
  427|     except OSError:
  428|         return []
  429|     rows = []
  430|     for raw in text.splitlines():
  431|         raw = raw.strip()
  432|         if raw:
  433|             try:
  434|                 rows.append(json.loads(raw))
  435|             except ValueError:
  436|                 continue
  437|     return rows
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_record:tracked_paths  src/governance/provenance_record.py:125  `def tracked_paths(root: Path = _ROOT) -> frozenset[str]:`  - Every git-TRACKED path, as forward-slash repo-relative strings.
- governance.provenance_resolver:contract_ids_and_hashes  src/governance/provenance_resolver.py:151  `def contract_ids_and_hashes() -> tuple[dict[str, str], dict[str, str]]:`  - ({contract_id: rel_path}, {content_sha256: contract_id}) over every MC-*/MP-* on disk.
- governance.provenance_resolver:hypotheses  src/governance/provenance_resolver.py:190  `def hypotheses() -> list[dict]:`
- governance.provenance_resolver:_resolve_contract  src/governance/provenance_resolver.py:297  `def _resolve_contract(contract_field: Optional[str], ids: dict[str, str],`  - EXPLICIT contract = the record names an MC-*/MP-* id that exists.
- governance.provenance_resolver:_resolve_evidence  src/governance/provenance_resolver.py:234  `def _resolve_evidence(text: str, declared: Iterable[str], tracked: frozenset[str],`  - EXPLICIT evidence = a path the subject's own record names, that is evidence-class AND tracked.
- governance.provenance_resolver:_resolve_hypothesis  src/governance/provenance_resolver.py:275  `def _resolve_hypothesis(text: str, known: set[str]) -> SlotResult:`  - EXPLICIT hypothesis = the subject literally cites an H-id that exists.
- governance.provenance_resolver:_resolve_execution  src/governance/provenance_resolver.py:337  `def _resolve_execution(contract_slot: SlotResult, execs: dict[str, list[dict]]) -> SlotResult:`  - EXECUTION resolves only through an already-EXPLICIT contract.
- governance.provenance_resolver:executions_by_contract  src/governance/provenance_resolver.py:170  `def executions_by_contract() -> dict[str, list[dict]]:`  - {contract_id: [result-log line, ...]} — the MEASUREMENT EXECUTION slot's source.
- governance.provenance_resolver:_chain  src/governance/provenance_resolver.py:371  `def _chain(subject_type: str, subject_id: str, source_path: str,`
- governance.provenance_resolver:_rel  src/governance/provenance_resolver.py:130  `def _rel(path: Path) -> str:`
- governance.provenance_resolver:_sha256  src/governance/provenance_resolver.py:123  `def _sha256(path: Path) -> Optional[str]:`
TRIVIAL (omitted, <= 4 lines): ChainResult.to_dict, closure_surfaces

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


============================== PACKET B-0077 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0077 (tier B) - root governance.provenance_resolver:resolve_closure
- Intended behaviour (spec):
  [governance.provenance_resolver] (authority: src/governance/provenance_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance_resolver.py — read-only slot resolution over the EXISTING record systems (Phase 2).
  - Answers, for one claim-bearing decision, "what does its own record already say?" — without writing anything and without touching the findings architecture. The resolver only ever produces EXPLICIT bindings or nothing: it reports what a subject literally carries. Backfill (DERIVED/ATTESTED) is a separate module, `provenance_derivation.py`, so the two can never be confused.
  - Result shape deliberately mirrors `src/validation_access/ladder.py` (`RungResult` / `LadderResult`): per-slot `status` + `summary` + `details` + `blockers` + `evidence_paths`, and an `overall_status` with an `authority_note`. Reusing that shape means an operator reading a provenance chain reads the same object they already read for the validation ladder.
  - Sources, all pre-existing and unmodified:
  - FINDING docs/current-findings.md (Contract: / Family: / Evidence:) DECISION docs/governance/build_manifests/*.impact.json (objective / affected_files) PROMOTION configs/promotion_log.jsonl (10 keys, ZERO evidence binding) CLOSURE docs/governance/closure_authority_index.json (authoritative_artifact)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): resolve_closure -> _resolve_contract -> _sha256 -> _slot_from_bindings -> _resolve_evidence -> _resolve_hypothesis -> _resolve_execution -> _chain
- Called from: governance.provenance_resolver:resolve_decision, governance.provenance_resolver:resolve_finding, governance.provenance_resolver:resolve_promotion

CODE (only these functions are under review; STUBS are context only)
### governance.provenance_resolver:resolve_closure  (src/governance/provenance_resolver.py:470-485)
  470| def resolve_closure(surface_id: str) -> ChainResult:
  471|     surface = next((s for s in closure_surfaces() if s.get("surface_id") == surface_id), {})
  472|     text = json.dumps(surface, ensure_ascii=False)
  473|     declared = [surface["authoritative_artifact"]] if surface.get("authoritative_artifact") else []
  474|     tracked = tracked_paths()
  475|     ids, _ = contract_ids_and_hashes()
  476| 
  477|     contract = _resolve_contract(None, ids, tracked)
  478|     slots = {
  479|         "evidence": _resolve_evidence(text, declared, tracked,
  480|                                       declared_are_authoritative=True),
  481|         "hypothesis": _resolve_hypothesis(text, {h["id"] for h in hypotheses()}),
  482|         "contract": contract,
  483|         "execution": _resolve_execution(contract, executions_by_contract()),
  484|     }
  485|     return _chain("CLOSURE", surface_id, _rel(CLOSURE_INDEX), _sha256(CLOSURE_INDEX), slots)

### governance.provenance_resolver:_resolve_contract  (src/governance/provenance_resolver.py:297-334)
  297| def _resolve_contract(contract_field: Optional[str], ids: dict[str, str],
  298|                       tracked: Optional[frozenset[str]] = None) -> SlotResult:
  299|     """EXPLICIT contract = the record names an MC-*/MP-* id that exists.
  300| 
  301|     A bare sha256 is NOT resolved here — that is rule D1 (content-hash resolution), backfill.
  302|     `UNKNOWN` written literally in the field is honest absence, not a target.
  303|     """
  304|     value = (contract_field or "").strip()
  305|     if not value or value == UNKNOWN:
  306|         return SlotResult("contract", ABSENT,
  307|                           "Contract field absent or literally UNKNOWN (honest)")
  308|     if _SHA_RE.match(value):
  309|         return SlotResult("contract", ABSENT,
  310|                           "Contract is a bare sha256 — content-hash resolution is rule D1 "
  311|                           "(DERIVED), never EXPLICIT",
  312|                           details={"sha256": value})
  313|     # A contract must be GIT-TRACKED to resolve, exactly as an evidence path must. Until
  314|     # 2026-08-27 this checked the filesystem only, so an untracked instance resolved on the author's
  315|     # machine and vanished in every other clone — and the resolver could not warn about the very
  316|     # gap it exists to surface. MC-ASYM (F-091) and MC-MRPRIOR (F-094) were in exactly that state:
  317|     # two of the repository's four provenance-complete chains were complete on one disk only.
  318|     # Same instrument as measurement_result_log.scanned_instance_paths, which was already
  319|     # git-ls-files-based; this closes the inconsistency between the two.
  320|     tracked = tracked_paths() if tracked is None else tracked
  321|     rel = ids.get(value)
  322|     is_tracked = bool(rel) and rel in tracked
  323|     binding = build_binding(
  324|         slot="contract", target_id=value, resolution=EXPLICIT, resolves=is_tracked,
  325|         witness=f"- Contract: {value}",
  326|         target_sha256=_sha256(_ROOT / rel) if is_tracked else None,
  327|     )
  328|     result = _slot_from_bindings("contract", [binding], f"names {value}")
  329|     if rel and not is_tracked:
  330|         result.blockers.append(
  331|             f"{rel} exists on disk but is UNTRACKED — it resolves to nothing from any other "
  332|             f"clone (F-071 class)"
  333|         )
  334|     return result

### governance.provenance_resolver:_slot_from_bindings  (src/governance/provenance_resolver.py:218-231)
  218| def _slot_from_bindings(slot: str, bindings: list[dict], summary: str,
  219|                         details: Optional[dict] = None) -> SlotResult:
  220|     if not bindings:
  221|         return SlotResult(slot, ABSENT, summary, [], [], details or {})
  222|     resolving = [b for b in bindings if b["resolves"]]
  223|     if resolving:
  224|         return SlotResult(slot, PASS, summary, bindings, [], details or {})
  225|     return SlotResult(
  226|         slot, PARTIAL,
  227|         summary + " — named, but nothing resolves",
  228|         bindings,
  229|         [f"{b['target_id']} does not resolve" for b in bindings],
  230|         details or {},
  231|     )

### governance.provenance_resolver:_resolve_evidence  (src/governance/provenance_resolver.py:234-272)
  234| def _resolve_evidence(text: str, declared: Iterable[str], tracked: frozenset[str],
  235|                       *, declared_are_authoritative: bool = False) -> SlotResult:
  236|     """EXPLICIT evidence = a path the subject's own record names, that is evidence-class AND tracked.
  237| 
  238|     An untracked path is recorded with `resolves: false` rather than dropped: a dangling citation
  239|     must stay visible (39 of 374 finding evidence refs are untracked today).
  240| 
  241|     `declared_are_authoritative` distinguishes the audit's own two rules. A path in a DEDICATED
  242|     field that exists to name the evidence — a closure surface's `authoritative_artifact` — IS the
  243|     evidence whatever tree it lives in, so the prefix filter is bypassed for it (rule
  244|     E1_STRUCTURED_FIELD). A manifest's `affected_files[]` is a list of change TARGETS and keeps the
  245|     filter (rule E2 plus the audit's `src/`-and-`configs/`-are-not-evidence precedence). Applying
  246|     one rule to both surfaces is what left every closure with zero evidence.
  247|     """
  248|     candidates: list[str] = []
  249|     for path in declared:
  250|         p = str(path).replace("\\", "/")
  251|         keep = (not p.startswith(EVIDENCE_EXCLUDE_PREFIXES)) if declared_are_authoritative \
  252|             else _is_evidence(p)
  253|         if keep and p not in candidates:
  254|             candidates.append(p)
  255|     for m in _PATH_RE.finditer(text or ""):
  256|         p = m.group(1).replace("\\", "/")
  257|         if _is_evidence(p) and p not in candidates:
  258|             candidates.append(p)
  259| 
  260|     bindings = []
  261|     for p in candidates:
  262|         resolves = p in tracked
  263|         bindings.append(build_binding(
  264|             slot="evidence", target_id=p, resolution=EXPLICIT, resolves=resolves,
  265|             witness=p,
  266|             target_sha256=_sha256(_ROOT / p) if resolves else None,
  267|         ))
  268|     return _slot_from_bindings(
  269|         "evidence", bindings,
  270|         f"{len(bindings)} evidence-class path(s) cited by the record itself",
  271|         {"untracked": [b["target_id"] for b in bindings if not b["resolves"]]},
  272|     )

### governance.provenance_resolver:_resolve_hypothesis  (src/governance/provenance_resolver.py:275-294)
  275| def _resolve_hypothesis(text: str, known: set[str]) -> SlotResult:
  276|     """EXPLICIT hypothesis = the subject literally cites an H-id that exists.
  277| 
  278|     The registry BACK-LINK (hypothesis.findings[] naming this finding) is deliberately NOT resolved
  279|     here: that is rule D3, a reconstruction through a registry whose 18-of-20 records were authored
  280|     on one day about completed work. Reproducible is not contemporaneous, so it belongs to
  281|     derivation, not to EXPLICIT.
  282|     """
  283|     cited = []
  284|     for m in _HID_RE.finditer(text or ""):
  285|         if m.group(0) not in cited:
  286|             cited.append(m.group(0))
  287|     if not cited:
  288|         return SlotResult("hypothesis", ABSENT, "no H-id cited by the record itself")
  289|     hid = cited[0]
  290|     binding = build_binding(
  291|         slot="hypothesis", target_id=hid, resolution=EXPLICIT, resolves=hid in known, witness=hid,
  292|     )
  293|     return _slot_from_bindings("hypothesis", [binding], f"cites {hid}",
  294|                                {"also_cited": cited[1:]})

### governance.provenance_resolver:_resolve_execution  (src/governance/provenance_resolver.py:337-365)
  337| def _resolve_execution(contract_slot: SlotResult, execs: dict[str, list[dict]]) -> SlotResult:
  338|     """EXECUTION resolves only through an already-EXPLICIT contract.
  339| 
  340|     A contract that resolves but has no result line is the F-083 shape made queryable: DECLARED but
  341|     NEVER EXECUTED. It returns UNRESOLVED with that exact blocker rather than silence.
  342|     """
  343|     if contract_slot.status != PASS or not contract_slot.bindings:
  344|         return SlotResult("execution", ABSENT,
  345|                           "no resolved contract to execute against")
  346|     cid = contract_slot.bindings[0]["target_id"]
  347|     lines = execs.get(cid) or []
  348|     if not lines:
  349|         return SlotResult(
  350|             "execution", ABSENT,
  351|             f"{cid} is declared but has NO result line — declared-but-unexecuted (F-083)",
  352|             blockers=[f"{cid}: no line in configs/research/measurement_result_log.jsonl"],
  353|         )
  354|     line = lines[-1]
  355|     run_id = str(line.get("run_id"))
  356|     binding = build_binding(
  357|         slot="execution", target_id=f"MX-{run_id}", resolution=EXPLICIT, resolves=True,
  358|         witness=f"{cid} run {run_id} mt00={line.get('trust_mt00')}",
  359|     )
  360|     return _slot_from_bindings(
  361|         "execution", [binding],
  362|         f"{cid} executed: mt00={line.get('trust_mt00')} "
  363|         f"mt01={line.get('trust_mt01_matrix_coverage')}",
  364|         {"economic_claims_allowed": line.get("economic_claims_allowed", False)},
  365|     )

### governance.provenance_resolver:_chain  (src/governance/provenance_resolver.py:371-382)
  371| def _chain(subject_type: str, subject_id: str, source_path: str,
  372|            source_sha256: Optional[str], slots: dict[str, SlotResult]) -> ChainResult:
  373|     from governance.provenance_record import classify_chain
  374| 
  375|     shaped = {
  376|         s: (slots[s].bindings if s == "evidence"
  377|             else (slots[s].bindings[0] if slots[s].bindings else None))
  378|         for s in SLOTS
  379|     }
  380|     chain_class, complete = classify_chain(shaped)
  381|     return ChainResult(subject_type, subject_id, source_path, source_sha256,
  382|                        slots, chain_class, complete)
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_resolver:closure_surfaces  src/governance/provenance_resolver.py:463  `def closure_surfaces() -> list[dict]:`
- governance.provenance_record:tracked_paths  src/governance/provenance_record.py:125  `def tracked_paths(root: Path = _ROOT) -> frozenset[str]:`  - Every git-TRACKED path, as forward-slash repo-relative strings.
- governance.provenance_resolver:contract_ids_and_hashes  src/governance/provenance_resolver.py:151  `def contract_ids_and_hashes() -> tuple[dict[str, str], dict[str, str]]:`  - ({contract_id: rel_path}, {content_sha256: contract_id}) over every MC-*/MP-* on disk.
- governance.provenance_resolver:hypotheses  src/governance/provenance_resolver.py:190  `def hypotheses() -> list[dict]:`
- governance.provenance_resolver:executions_by_contract  src/governance/provenance_resolver.py:170  `def executions_by_contract() -> dict[str, list[dict]]:`  - {contract_id: [result-log line, ...]} — the MEASUREMENT EXECUTION slot's source.
- governance.provenance_resolver:_rel  src/governance/provenance_resolver.py:130  `def _rel(path: Path) -> str:`
- governance.provenance_record:build_binding  src/governance/provenance_record.py:149  `def build_binding(`  - Assemble one validated slot binding. `target_kind` is derived from the slot, never passed.
- governance.provenance_resolver:_is_evidence  src/governance/provenance_resolver.py:209  `def _is_evidence(path: str) -> bool:`
- governance.provenance_record:classify_chain  src/governance/provenance_record.py:233  `def classify_chain(slots: Mapping[str, Any]) -> tuple[str, bool]:`  - Return (chain_class, chain_complete). DERIVED, never caller-supplied.
TRIVIAL (omitted, <= 4 lines): _sha256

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


============================== PACKET B-0078 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0078 (tier B) - root governance.run_identity:dataset_hash
- Intended behaviour (spec):
  [governance.run_identity] (authority: src/governance/run_identity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - run_identity.py — the canonical Run-Identity authority (EFAP Stage 0/2).
  - The single source of truth for a run's identity record and for the join gate that prevents Run A + Run B artifacts from being treated as one object.
  - Identity record (written as ``run_identity.json`` inside every run dir and carried on every derived report):
  - run_id: <run_YYYYMMDD_HHMMSS_INSTRUMENT> — minted once per run config_version: <ACTIVE_VERSION> — human config version config_hash: <sha256 from config registry meta> dataset_hash: <sha256 of the consumed CSV/candle range (registered formula, never inlined / never invented)> artifact_timestamp: <UTC ISO8601> identity_status: VERIFIED | UNVERIFIED
  - VERIFIED ⇔ all five data fields present and non-empty. UNVERIFIED ⇔ any field missing/unprovable (e.g. historic pre-2026-09-16 runs that never recorded hashes). RECOMPUTE != RECOVER: an UNVERIFIED record is never silently upgraded, and UNVERIFIED inherits down to every derived report built on it.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): dataset_hash -> RunIdentity.is_verified [i] -> RunIdentity.to_dict [i] -> build_identity [i] -> _verified
- Called from: runtime.backtest_v2:BacktestRunner.run

CODE (only these functions are under review; STUBS are context only)
### governance.run_identity:build_identity  (src/governance/run_identity.py:171-195)
  171| def build_identity(
  172|     run_id: str,
  173|     config_version: str,
  174|     config_hash: str,
  175|     dataset_hash: str,
  176|     artifact_timestamp: str | None = None,
  177| ) -> RunIdentity:
  178|     """Construct an identity record, computing ``identity_status``.
  179| 
  180|     VERIFIED requires every data field present AND non-empty. Any missing/unprovable
  181|     field ⇒ UNVERIFIED (never fabricated — RECOMPUTE != RECOVER)."""
  182|     ts = artifact_timestamp or datetime.now(timezone.utc).isoformat()
  183|     status = (
  184|         VERIFIED
  185|         if _verified(run_id, config_version, config_hash, dataset_hash, ts)
  186|         else UNVERIFIED
  187|     )
  188|     return RunIdentity(
  189|         run_id=run_id,
  190|         config_version=config_version,
  191|         config_hash=config_hash,
  192|         dataset_hash=dataset_hash,
  193|         artifact_timestamp=ts,
  194|         identity_status=status,
  195|     )
TRIVIAL (omitted, <= 4 lines): dataset_hash, RunIdentity.is_verified, RunIdentity.to_dict, _verified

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


============================== PACKET B-0079 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0079 (tier B) - root governance.run_identity:_main
- Intended behaviour (spec):
  [governance.run_identity] (authority: src/governance/run_identity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - run_identity.py — the canonical Run-Identity authority (EFAP Stage 0/2).
  - The single source of truth for a run's identity record and for the join gate that prevents Run A + Run B artifacts from being treated as one object.
  - Identity record (written as ``run_identity.json`` inside every run dir and carried on every derived report):
  - run_id: <run_YYYYMMDD_HHMMSS_INSTRUMENT> — minted once per run config_version: <ACTIVE_VERSION> — human config version config_hash: <sha256 from config registry meta> dataset_hash: <sha256 of the consumed CSV/candle range (registered formula, never inlined / never invented)> artifact_timestamp: <UTC ISO8601> identity_status: VERIFIED | UNVERIFIED
  - VERIFIED ⇔ all five data fields present and non-empty. UNVERIFIED ⇔ any field missing/unprovable (e.g. historic pre-2026-09-16 runs that never recorded hashes). RECOMPUTE != RECOVER: an UNVERIFIED record is never silently upgraded, and UNVERIFIED inherits down to every derived report built on it.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _main -> validate_join_artifacts -> can_join -> RunIdentity.from_json_file -> RunIdentity.from_dict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.run_identity:_main  (src/governance/run_identity.py:144-166)
  144| def _main(argv: list[str] | None = None) -> int:
  145|     import argparse
  146| 
  147|     ap = argparse.ArgumentParser(prog="run_identity", description="EFAP run-identity gate")
  148|     sub = ap.add_subparsers(dest="cmd", required=True)
  149| 
  150|     pj = sub.add_parser("validate-join", help="deny/allow a join between two run_identity.json records")
  151|     pj.add_argument("left", help="path to a run_identity.json")
  152|     pj.add_argument("right", help="path to a run_identity.json")
  153| 
  154|     pm = sub.add_parser("show", help="print one run_identity.json record")
  155|     pm.add_argument("path", help="path to a run_identity.json")
  156| 
  157|     args = ap.parse_args(argv)
  158|     if args.cmd == "validate-join":
  159|         ok, reason = validate_join_artifacts(args.left, args.right)
  160|         print(reason)
  161|         return 0 if ok else 1
  162|     if args.cmd == "show":
  163|         r = RunIdentity.from_json_file(args.path)
  164|         print(json.dumps(r.to_dict(), indent=2))
  165|         return 0
  166|     return 2

### governance.run_identity:validate_join_artifacts  (src/governance/run_identity.py:136-141)
  136| def validate_join_artifacts(left_path: "str | Path", right_path: "str | Path") -> tuple[bool, str]:
  137|     """Convenience: can_join() over two on-disk ``run_identity.json`` records."""
  138|     return can_join(
  139|         RunIdentity.from_json_file(left_path),
  140|         RunIdentity.from_json_file(right_path),
  141|     )

### governance.run_identity:can_join  (src/governance/run_identity.py:106-133)
  106| def can_join(a: RunIdentity, b: RunIdentity) -> tuple[bool, str]:
  107|     """EFAP Stage-2 join gate. Returns (allowed, reason).
  108| 
  109|     Deny order is load-bearing: any UNVERIFIED operand denies FIRST (closes the
  110|     historical-run loophole), then run identity, then config identity. Each deny
  111|     reason carries a canonical machine-readable code after ``[CODE]``.
  112|     """
  113|     if a.identity_status != VERIFIED:
  114|         return False, (
  115|             f"JOIN DENIED [{DENY_UNVERIFIED_OPERAND}]: "
  116|             f"left artifact identity_status={a.identity_status} (not VERIFIED)"
  117|         )
  118|     if b.identity_status != VERIFIED:
  119|         return False, (
  120|             f"JOIN DENIED [{DENY_UNVERIFIED_OPERAND}]: "
  121|             f"right artifact identity_status={b.identity_status} (not VERIFIED)"
  122|         )
  123|     if a.run_id != b.run_id:
  124|         return False, (
  125|             f"JOIN DENIED [{DENY_RUN_ID_MISMATCH}]: "
  126|             f"cross-run join {a.run_id!r} != {b.run_id!r}"
  127|         )
  128|     if a.config_hash != b.config_hash:
  129|         return False, (
  130|             f"JOIN DENIED [{DENY_CONFIG_HASH_MISMATCH}]: "
  131|             f"config_hash mismatch {a.config_hash[:8]} != {b.config_hash[:8]}"
  132|         )
  133|     return True, f"JOIN ALLOWED [{ALLOW_REASON_CODE}]: {a.run_id}"

### governance.run_identity:RunIdentity.from_dict  (src/governance/run_identity.py:91-99)
   91|     def from_dict(cls, d: dict) -> "RunIdentity":
   92|         return cls(
   93|             run_id=str(d.get("run_id") or ""),
   94|             config_version=str(d.get("config_version") or ""),
   95|             config_hash=str(d.get("config_hash") or ""),
   96|             dataset_hash=str(d.get("dataset_hash") or ""),
   97|             artifact_timestamp=str(d.get("artifact_timestamp") or ""),
   98|             identity_status=str(d.get("identity_status") or UNVERIFIED),
   99|         )
TRIVIAL (omitted, <= 4 lines): RunIdentity.from_json_file

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls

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


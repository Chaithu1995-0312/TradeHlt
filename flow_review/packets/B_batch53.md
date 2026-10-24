
============================== PACKET B-0050 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0050 (tier B) - root governance.jsonl_claim_catalog:export
- Intended behaviour (spec):
  [governance.jsonl_claim_catalog] (authority: src/governance/jsonl_claim_catalog.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - JSONL claim catalog — loader + admissibility over the PRIMARY CAN/CANNOT vocabulary.
  - Reads ``docs/governance/jsonl_claim_catalog.yaml`` (PRIMARY, hand-authored) and renders the GENERATED projection ``data/jsonl_claim_catalog.jsonl``. Same PRIMARY -> GENERATED discipline as ``governance.findings_export`` (CLAUDE.md machine-readable truth table): the YAML is the authority, the JSONL is regenerated and never hand-edited, and rendering twice is byte-identical.
  - This module answers *admissibility* only — "may this stream close this claim class?" It is deliberately NOT the grounder: ``ADMITTED`` is not ``GROUNDED``. ``SemanticGrounder.ground_jsonl`` (PR-2) layers the per-class extra checks on top and owns the final status.
  - SCOPE (CLAUDE.md §6.5): advisory. Cataloguing a stream neither identifies it nor grants it authority. ``catalog_stream_status`` is the identity-contract §11 census label and is NEVER an ``identity.check.CheckResult.status`` — the two vocabularies are named apart on purpose.
  - Schema doc: ``docs/reference/schemas.md`` §9.15. Spec: ``docs/governance/JSONL_CLAIM_SURFACE.md``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): export -> load_catalog -> _validate -> _norm_path -> Catalog.__init__ -> render
- Called from: governance.jsonl_claim_catalog:Catalog.stream_for_path, governance.semantic_grounding:SemanticGrounder._jsonl_catalog

CODE (only these functions are under review; STUBS are context only)
### governance.jsonl_claim_catalog:export  (src/governance/jsonl_claim_catalog.py:300-305)
  300| def export(out: Path = DEFAULT_OUT, catalog: Optional[Catalog] = None) -> int:
  301|     """Write the derived view. Returns the record count (excluding the meta line)."""
  302|     cat = catalog if catalog is not None else load_catalog()
  303|     out.parent.mkdir(parents=True, exist_ok=True)
  304|     out.write_text(render(cat), encoding="utf-8")
  305|     return len(cat.records())

### governance.jsonl_claim_catalog:load_catalog  (src/governance/jsonl_claim_catalog.py:278-286)
  278| def load_catalog(path: Path = _CATALOG_YAML) -> Catalog:
  279|     """Load + validate the PRIMARY YAML. Raises CatalogError on any structural defect."""
  280|     import yaml  # lazy: keeps importers PyYAML-free until the catalog is actually needed
  281| 
  282|     if not path.exists():
  283|         raise CatalogError(f"PRIMARY catalog missing: {path}")
  284|     data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
  285|     _validate(data)
  286|     return Catalog(data)

### governance.jsonl_claim_catalog:_validate  (src/governance/jsonl_claim_catalog.py:184-275)
  184| def _validate(data: dict[str, Any]) -> None:
  185|     """Structural gate. Raises CatalogError — the loader never returns a partial catalog."""
  186|     if data.get("schema_version") != SCHEMA_VERSION:
  187|         raise CatalogError(f"schema_version must be {SCHEMA_VERSION!r}, got {data.get('schema_version')!r}")
  188|     if data.get("authority") != "advisory":
  189|         raise CatalogError("authority is PINNED to 'advisory' — this surface never grants G001")
  190|     for section in ("streams", "claim_classes", "forbidden_joins"):
  191|         if not isinstance(data.get(section), list) or not data[section]:
  192|             raise CatalogError(f"section {section!r} must be a non-empty list")
  193|     if "generated_by" in data:
  194|         raise CatalogError("generated_by belongs on the GENERATED meta line, not the PRIMARY YAML")
  195| 
  196|     classes: dict[str, dict] = {}
  197|     for row in data["claim_classes"]:
  198|         missing = [k for k in _REQUIRED_CLASS_KEYS if k not in row]
  199|         if missing:
  200|             raise CatalogError(f"claim_class {row.get('id')!r} missing keys: {missing}")
  201|         cc_id = row["id"]
  202|         if not cc_id.startswith("CC-"):
  203|             raise CatalogError(f"claim_class id must start with 'CC-': {cc_id!r}")
  204|         if cc_id in classes:
  205|             raise CatalogError(f"duplicate claim_class id {cc_id!r}")
  206|         if row["polarity"] not in POLARITIES:
  207|             raise CatalogError(f"{cc_id}: polarity must be CAN|CANNOT, got {row['polarity']!r}")
  208|         if row["catalog_stream_status"] not in CATALOG_STREAM_STATUSES:
  209|             raise CatalogError(f"{cc_id}: bad catalog_stream_status {row['catalog_stream_status']!r}")
  210|         classes[cc_id] = row
  211|     cannot_ids = {i for i, r in classes.items() if r["polarity"] == "CANNOT"}
  212| 
  213|     seen_streams: set[str] = set()
  214|     for row in data["streams"]:
  215|         missing = [k for k in _REQUIRED_STREAM_KEYS if k not in row]
  216|         if missing:
  217|             raise CatalogError(f"stream {row.get('id')!r} missing keys: {missing}")
  218|         sid = row["id"]
  219|         if not sid.startswith("STR-"):
  220|             raise CatalogError(f"stream id must start with 'STR-': {sid!r}")
  221|         if sid in seen_streams:
  222|             raise CatalogError(f"duplicate stream id {sid!r}")
  223|         seen_streams.add(sid)
  224|         if row["family"] not in FAMILIES:
  225|             raise CatalogError(f"{sid}: unknown family {row['family']!r}")
  226|         if row["catalog_stream_status"] not in CATALOG_STREAM_STATUSES:
  227|             raise CatalogError(f"{sid}: bad catalog_stream_status {row['catalog_stream_status']!r}")
  228|         path = _norm_path(row["path"])
  229|         has_glob = any(ch in path for ch in "*?[")
  230|         if has_glob and row["family"] not in GLOB_FAMILIES:
  231|             raise CatalogError(
  232|                 f"{sid}: family {row['family']!r} requires an exact path, got glob {path!r}"
  233|             )
  234|         for key in ("allowed_cc", "forbidden_cc"):
  235|             unknown = [c for c in row[key] if c not in classes]
  236|             if unknown:
  237|                 raise CatalogError(f"{sid}: {key} references unknown class(es) {unknown}")
  238|         # The load-bearing invariant: a CANNOT can never be admitted by a stream.
  239|         illegal = sorted(set(row["allowed_cc"]) & cannot_ids)
  240|         if illegal:
  241|             raise CatalogError(
  242|                 f"{sid}: allowed_cc lists CANNOT class(es) {illegal} — a refusal cannot be admitted"
  243|             )
  244|         stray = sorted(set(row["forbidden_cc"]) - cannot_ids)
  245|         if stray:
  246|             raise CatalogError(
  247|                 f"{sid}: forbidden_cc must be a subset of CANNOT ids, got {stray}"
  248|             )
  249| 
  250|     for row in data["forbidden_joins"]:
  251|         missing = [k for k in _REQUIRED_JOIN_KEYS if k not in row]
  252|         if missing:
  253|             raise CatalogError(f"forbidden_join {row} missing keys: {missing}")
  254|         if row["cc_id"] not in classes:
  255|             raise CatalogError(f"forbidden_join references unknown class {row['cc_id']!r}")
  256|         if classes[row["cc_id"]]["polarity"] != "CANNOT":
  257|             raise CatalogError(f"forbidden_join {row['cc_id']!r} must be a CANNOT class")
  258|         for endpoint in (row["source_str"], row["target_str"]):
  259|             legal = (
  260|                 endpoint in PRODUCER_ENDPOINTS
  261|                 or endpoint in seen_streams
  262|                 or (endpoint.startswith("family:") and endpoint.split(":", 1)[1] in FAMILIES)
  263|             )
  264|             if not legal:
  265|                 raise CatalogError(f"forbidden_join endpoint outside the closed grammar: {endpoint!r}")
  266| 
  267|     # A pair must resolve to exactly one refusal id (no specialized/generic overlap).
  268|     pairs: dict[frozenset[str], str] = {}
  269|     for row in data["forbidden_joins"]:
  270|         key = frozenset({row["source_str"], row["target_str"]})
  271|         if key in pairs and pairs[key] != row["cc_id"]:
  272|             raise CatalogError(
  273|                 f"overlapping forbidden_joins for {sorted(key)}: {pairs[key]} vs {row['cc_id']}"
  274|             )
  275|         pairs[key] = row["cc_id"]

### governance.jsonl_claim_catalog:_norm_path  (src/governance/jsonl_claim_catalog.py:93-98)
   93| def _norm_path(raw: str) -> str:
   94|     """Slash-normalize and strip a leading './'. Does not resolve, does not open."""
   95|     text = str(raw or "").strip().replace("\\", "/")
   96|     while text.startswith("./"):
   97|         text = text[2:]
   98|     return text

### governance.jsonl_claim_catalog:Catalog.__init__  (src/governance/jsonl_claim_catalog.py:104-111)
  104|     def __init__(self, data: dict[str, Any]) -> None:
  105|         self.schema_version: str = data["schema_version"]
  106|         self.authority: str = data["authority"]
  107|         self.streams: list[dict] = list(data["streams"])
  108|         self.claim_classes: list[dict] = list(data["claim_classes"])
  109|         self.forbidden_joins: list[dict] = list(data["forbidden_joins"])
  110|         self._by_stream_id = {s["id"]: s for s in self.streams}
  111|         self._by_cc_id = {c["id"]: c for c in self.claim_classes}

### governance.jsonl_claim_catalog:render  (src/governance/jsonl_claim_catalog.py:292-297)
  292| def render(catalog: Optional[Catalog] = None) -> str:
  293|     """Meta line + one line per record. Deterministic: no timestamps, sorted keys."""
  294|     cat = catalog if catalog is not None else load_catalog()
  295|     lines = [json.dumps(META_LINE, ensure_ascii=False, sort_keys=True)]
  296|     lines.extend(json.dumps(rec, ensure_ascii=False, sort_keys=True) for rec in cat.records())
  297|     return "\n".join(lines) + "\n"

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.records[7]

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


============================== PACKET B-0051 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0051 (tier B) - root governance.measurement_basis:Basis.as_dict
- Intended behaviour (spec):
  [governance.measurement_basis] (authority: src/governance/measurement_basis.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - measurement_basis.py — the declared measurement-basis vocabulary + comparator (CH-measurement-basis-declaration, Phase 3 of the identity-chain program).
  - WHY THIS EXISTS --------------- The join spine (``identity_spine.py`` / invariant I8) made a spine bar and an oracle label JOINABLE: both carry ``lt_id``/``trace_id``/``bar_open_ts``. Joinable is not comparable. Two rows can name the exact same bar and still be two different measurements, because the number on each was produced under a different ruler:
  - axis spine (trades.csv) labeler (labels.csv) cost_model_id stamped (CH-cost-model- absent (id lives only in a identity-stamp) sidecar manifest.json) tie_break absent stamped (labeler.py) reference_level absent partial (sl_geom column) walk_kernel implicit (backtest_ledger) implicit (multi_tp_walk) fill_model_id implicit (engine_intrabar) stamped (adverse-fill flag)
  - The repo already has a basis triple — ``identity.tokens.L5_BASIS = ("walk_kernel", "cost_model_id", "fill_model_id")`` — enforced against closed vocabularies. Its defect is that two of those three axes are COARSER than the quantities that actually move the number: ``walk_kernel`` does not distinguish ``tie_break`` (measured +0.0866R on 6.81% of units, SEM-017), and no axis distinguishes ``reference_level`` (moves ``risk_distance``, hence every R, SEM-017). So two L5 records can carry an IDENTICAL declared basis and still be non-comparable. That is this module's failure class: not "skipped != a
  - This module does not unify the rulers (that is deliberately deferred — see the plan's follow-up backlog item 1). It only names them precisely enough that two rows can be mechanically compared, and refuses comparison — rather than silently returning a number — whenever they are not the same ruler.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Basis.as_dict -> require_comparable [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.measurement_basis:Basis.as_dict  (src/governance/measurement_basis.py:158-166)
  158|     def as_dict(self) -> dict:
  159|         return {
  160|             "walk_kernel": self.walk_kernel,
  161|             "cost_model_id": self.cost_model_id,
  162|             "fill_model_id": self.fill_model_id,
  163|             "tie_break": self.tie_break,
  164|             "reference_level": self.reference_level,
  165|             "sl_refloored": self.sl_refloored,
  166|         }

### governance.measurement_basis:require_comparable  (src/governance/measurement_basis.py:247-257)
  247| def require_comparable(a: Basis, b: Basis) -> None:
  248|     """Raise unless ``can_compare`` returns ``ALLOW_SAME_BASIS``.
  249| 
  250|     The gated counterpart to ``can_compare`` — for a caller that wants a numeric
  251|     comparison to be a hard error on mismatch rather than a verdict it must check
  252|     itself. Mirrors the ``check_run(require_all=...)`` / ``can_compare`` two-surface
  253|     pattern already used for the identity-chain invariants.
  254|     """
  255|     verdict, rationale = can_compare(a, b)
  256|     if verdict != ALLOW_SAME_BASIS:
  257|         raise RuntimeError(f"require_comparable: {verdict} — {rationale}")
STUBS (callees outside this flow - signature + first docstring line only)
- governance.measurement_basis:can_compare  src/governance/measurement_basis.py:224  `def can_compare(a: Basis, b: Basis) -> tuple[str, str]:`  - Whether two rows' declared bases permit a numeric comparison between them.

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


============================== PACKET B-0052 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0052 (tier B) - root governance.measurement_result_log:build_result_line
- Intended behaviour (spec):
  [governance.measurement_result_log] (authority: src/governance/measurement_result_log.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Measurement result log — the committed record that a sealed MC-* contract actually EXECUTED.
  - Closes the F-083 silent gap: a `measurement_contract.schema.json` instance can declare an `evidence_artifacts` map and a `trust_status.mt00` of `PASS` while the run never happened, and nothing in the repository could tell the two apart. `tests/test_measurement_contract.py` validates contract SHAPE; it never compares an instance to the artifacts its run produced.
  - This module adds the missing half: an append-only committed log (sibling of `configs/promotion_log.jsonl`) binding a `contract_id` to artifact SHA-256 hashes and an optional run-level basis declaration. A scanned instance whose `mt00` is not `UNRUN` must have a line here.
  - **A result line is NOT an L5 object.** Do not call `identity_check("L5", line["l5_basis"])` — `identity.check._check_l5` requires a full L4 parent plus the L5 payload (`y_R_gross`, `mfe`, `mae`, `duration_bars`, `exit_reason`), which do not exist at run grain. Calling it would mark every line `UNIDENTIFIED` and `CC-MC-RESULT-BINDING` could never ground. `basis_status` is `UNIDENTIFIED | BASIS_DECLARED | N_A` and is never `PRESERVED`.
  - **Import discipline (AST-pinned by tests/test_measurement_result_log.py):** import `identity.tokens` DIRECTLY. Never `import identity` — `identity/__init__.py` re-exports `identity_check`, and pulling the check machinery in here is the grain error this module exists to avoid. Never import a walk / cost / fill kernel.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_result_line -> append_measurement_result [i] -> _validate_line -> classify_l5_basis
- Called from: governance.semantic_grounding:SemanticGrounder._ground_measurement_contract

CODE (only these functions are under review; STUBS are context only)
### governance.measurement_result_log:build_result_line  (src/governance/measurement_result_log.py:152-183)
  152| def build_result_line(
  153|     *,
  154|     timestamp: str,
  155|     contract_id: str,
  156|     run_id: str,
  157|     trust_mt00: str,
  158|     trust_mt01_matrix_coverage: str,
  159|     artifact_hashes: Mapping[str, str],
  160|     declared_artifacts_exist: bool,
  161|     l5_basis: Optional[Mapping[str, Any]] = None,
  162|     ontology_ids: Optional[list[str]] = None,
  163|     notes: str = "",
  164| ) -> dict:
  165|     """Assemble a validated result line. `basis_status` is derived, never caller-supplied."""
  166|     line = {
  167|         "timestamp": timestamp,
  168|         "kind": KIND,
  169|         "contract_id": contract_id,
  170|         "run_id": run_id,
  171|         "trust_mt00": trust_mt00,
  172|         "trust_mt01_matrix_coverage": trust_mt01_matrix_coverage,
  173|         "economic_claims_allowed": False,
  174|         "authority": "research",
  175|         "ontology_ids": list(ontology_ids or []),
  176|         "artifact_hashes": dict(artifact_hashes),
  177|         "declared_artifacts_exist": bool(declared_artifacts_exist),
  178|         "l5_basis": dict(l5_basis) if l5_basis is not None else None,
  179|         "basis_status": classify_l5_basis(l5_basis),
  180|         "notes": notes,
  181|     }
  182|     _validate_line(line)
  183|     return line

### governance.measurement_result_log:append_measurement_result  (src/governance/measurement_result_log.py:186-195)
  186| def append_measurement_result(line: Mapping[str, Any], path: Optional[Path] = None) -> None:
  187|     """Append one validated line. Append-only — a correction is a NEW line, never an overwrite."""
  188|     path = RESULT_LOG if path is None else path
  189|     _validate_line(line)
  190|     path.parent.mkdir(parents=True, exist_ok=True)
  191|     if not path.exists():
  192|         path.write_text(json.dumps(META_LINE, ensure_ascii=False, sort_keys=True) + "\n",
  193|                         encoding="utf-8")
  194|     with path.open("a", encoding="utf-8") as handle:
  195|         handle.write(json.dumps(dict(line), ensure_ascii=False, sort_keys=True) + "\n")

### governance.measurement_result_log:_validate_line  (src/governance/measurement_result_log.py:121-149)
  121| def _validate_line(line: Mapping[str, Any]) -> None:
  122|     if line.get("kind") != KIND:
  123|         raise ResultLogError(f"kind must be {KIND!r}")
  124|     for key in ("timestamp", "contract_id", "run_id"):
  125|         if not str(line.get(key) or "").strip():
  126|             raise ResultLogError(f"{key} is required")
  127|     if line.get("trust_mt00") not in MT00_VALUES:
  128|         raise ResultLogError(f"trust_mt00 must be one of {sorted(MT00_VALUES)}")
  129|     if line.get("trust_mt01_matrix_coverage") not in MT01_VALUES:
  130|         raise ResultLogError(f"trust_mt01_matrix_coverage must be one of {sorted(MT01_VALUES)}")
  131|     # PINNED: this surface never grants economic authority (CLAUDE.md §6.5).
  132|     if line.get("economic_claims_allowed") is not False:
  133|         raise ResultLogError("economic_claims_allowed is const false on a result line")
  134|     if line.get("authority") != "research":
  135|         raise ResultLogError("authority is const 'research' on a result line")
  136|     basis_status = line.get("basis_status")
  137|     if basis_status not in BASIS_STATUSES:
  138|         raise ResultLogError(f"basis_status must be one of {sorted(BASIS_STATUSES)}")
  139|     if basis_status == "PRESERVED":  # defensive; PRESERVED is not in BASIS_STATUSES
  140|         raise ResultLogError("PRESERVED is an identity CheckResult status, never a basis_status")
  141|     expected = classify_l5_basis(line.get("l5_basis"))
  142|     if basis_status != expected:
  143|         raise ResultLogError(f"basis_status {basis_status!r} disagrees with the basis ({expected!r})")
  144|     hashes = line.get("artifact_hashes")
  145|     if not isinstance(hashes, dict):
  146|         raise ResultLogError("artifact_hashes must be a dict of repo-relative path -> sha256")
  147|     for path, digest in hashes.items():
  148|         if not isinstance(digest, str) or len(digest) != 64:
  149|             raise ResultLogError(f"artifact_hashes[{path!r}] is not a sha256 hex digest")

### governance.measurement_result_log:classify_l5_basis  (src/governance/measurement_result_log.py:93-106)
   93| def classify_l5_basis(basis: Optional[Mapping[str, Any]]) -> str:
   94|     """Classify a RUN-LEVEL basis declaration. Never calls identity_check, never PRESERVED."""
   95|     if basis is None:
   96|         return N_A
   97|     if not isinstance(basis, Mapping):
   98|         return UNIDENTIFIED
   99|     for key, vocab in _L5_BASIS_REQUIRED:
  100|         value = basis.get(key)
  101|         if value in (None, "") or value not in vocab:
  102|             return UNIDENTIFIED
  103|     timeframe = basis.get("timeframe")
  104|     if timeframe not in (None, "") and timeframe not in TIMEFRAMES:
  105|         return UNIDENTIFIED
  106|     return BASIS_DECLARED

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


============================== PACKET B-0053 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0053 (tier B) - root governance.measurement_result_log:audit_all
- Intended behaviour (spec):
  [governance.measurement_result_log] (authority: src/governance/measurement_result_log.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Measurement result log — the committed record that a sealed MC-* contract actually EXECUTED.
  - Closes the F-083 silent gap: a `measurement_contract.schema.json` instance can declare an `evidence_artifacts` map and a `trust_status.mt00` of `PASS` while the run never happened, and nothing in the repository could tell the two apart. `tests/test_measurement_contract.py` validates contract SHAPE; it never compares an instance to the artifacts its run produced.
  - This module adds the missing half: an append-only committed log (sibling of `configs/promotion_log.jsonl`) binding a `contract_id` to artifact SHA-256 hashes and an optional run-level basis declaration. A scanned instance whose `mt00` is not `UNRUN` must have a line here.
  - **A result line is NOT an L5 object.** Do not call `identity_check("L5", line["l5_basis"])` — `identity.check._check_l5` requires a full L4 parent plus the L5 payload (`y_R_gross`, `mfe`, `mae`, `duration_bars`, `exit_reason`), which do not exist at run grain. Calling it would mark every line `UNIDENTIFIED` and `CC-MC-RESULT-BINDING` could never ground. `basis_status` is `UNIDENTIFIED | BASIS_DECLARED | N_A` and is never `PRESERVED`.
  - **Import discipline (AST-pinned by tests/test_measurement_result_log.py):** import `identity.tokens` DIRECTLY. Never `import identity` — `identity/__init__.py` re-exports `identity_check`, and pulling the check machinery in here is the grain error this module exists to avoid. Never import a walk / cost / fill kernel.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): audit_all -> audit_instance -> lines_for_contract -> iter_result_lines -> sha256_file -> scanned_instance_paths
- Called from: governance.semantic_grounding:SemanticGrounder._ground_measurement_contract

CODE (only these functions are under review; STUBS are context only)
### governance.measurement_result_log:audit_instance  (src/governance/measurement_result_log.py:256-301)
  256| def audit_instance(path: Path, root: Path = _ROOT, log: Optional[Path] = None) -> dict:
  257|     """F-083 verdict for one instance: is a non-UNRUN claim backed by a real result line?
  258| 
  259|     Returns ``{contract_id, mt00, ok, problems}``. ``mt00 == UNRUN`` is always ``ok`` — UNRUN is
  260|     honest and needs no result line. There is no "not applicable" status.
  261|     """
  262|     problems: list[str] = []
  263|     try:
  264|         doc = json.loads(path.read_text(encoding="utf-8"))
  265|     except (OSError, ValueError) as exc:
  266|         return {"contract_id": path.stem, "mt00": None, "ok": False,
  267|                 "problems": [f"unreadable instance: {exc}"]}
  268| 
  269|     contract_id = doc.get("contract_id") or path.stem
  270|     mt00 = (doc.get("trust_status") or {}).get("mt00")
  271| 
  272|     if mt00 == "UNRUN":
  273|         return {"contract_id": contract_id, "mt00": mt00, "ok": True, "problems": []}
  274|     if contract_id in _F083_GRANDFATHER:
  275|         return {"contract_id": contract_id, "mt00": mt00, "ok": True,
  276|                 "problems": ["grandfathered (shrink-only pin)"]}
  277| 
  278|     lines = lines_for_contract(contract_id, log)
  279|     if not lines:
  280|         problems.append(
  281|             f"trust_status.mt00={mt00!r} but no result line in {RESULT_LOG.name} — F-083: "
  282|             "declared-but-unexecuted is indistinguishable from executed"
  283|         )
  284|         return {"contract_id": contract_id, "mt00": mt00, "ok": False, "problems": problems}
  285| 
  286|     line = lines[-1]
  287|     if not line.get("declared_artifacts_exist"):
  288|         problems.append("result line reports declared_artifacts_exist=false")
  289|     hashes = line.get("artifact_hashes") or {}
  290|     for key, declared in (doc.get("evidence_artifacts") or {}).items():
  291|         if not declared:
  292|             continue
  293|         if declared not in hashes:
  294|             problems.append(f"evidence_artifacts.{key} ({declared}) has no artifact_hashes entry")
  295|             continue
  296|         actual = sha256_file(root / declared)
  297|         if actual is None:
  298|             problems.append(f"evidence_artifacts.{key} ({declared}) is not readable")
  299|         elif actual != hashes[declared]:
  300|             problems.append(f"evidence_artifacts.{key} ({declared}) hash mismatch")
  301|     return {"contract_id": contract_id, "mt00": mt00, "ok": not problems, "problems": problems}

### governance.measurement_result_log:lines_for_contract  (src/governance/measurement_result_log.py:217-223)
  217| def lines_for_contract(contract_id: str, path: Optional[Path] = None) -> list[dict]:
  218|     """Every result line for a contract, in append order (last is the current correction).
  219| 
  220|     ``path`` resolves at CALL time so the log location stays overridable (module-level default
  221|     arguments would freeze it at import).
  222|     """
  223|     return [r for r in iter_result_lines(path) if r.get("contract_id") == contract_id]

### governance.measurement_result_log:iter_result_lines  (src/governance/measurement_result_log.py:198-214)
  198| def iter_result_lines(path: Optional[Path] = None) -> Iterator[dict]:
  199|     """Yield non-meta result records. Missing file yields nothing."""
  200|     path = RESULT_LOG if path is None else path
  201|     try:
  202|         text = path.read_text(encoding="utf-8")
  203|     except OSError:
  204|         return
  205|     for raw in text.splitlines():
  206|         raw = raw.strip()
  207|         if not raw:
  208|             continue
  209|         try:
  210|             record = json.loads(raw)
  211|         except ValueError:
  212|             continue
  213|         if isinstance(record, dict) and record.get("kind") == KIND:
  214|             yield record

### governance.measurement_result_log:sha256_file  (src/governance/measurement_result_log.py:109-118)
  109| def sha256_file(path: Path) -> Optional[str]:
  110|     """SHA-256 of a file, or None when it is unreadable. Never raises."""
  111|     try:
  112|         digest = hashlib.sha256()
  113|         with path.open("rb") as handle:
  114|             for chunk in iter(lambda: handle.read(65536), b""):
  115|                 digest.update(chunk)
  116|         return digest.hexdigest()
  117|     except OSError:
  118|         return None

### governance.measurement_result_log:scanned_instance_paths  (src/governance/measurement_result_log.py:229-253)
  229| def scanned_instance_paths(root: Path = _ROOT) -> list[Path]:
  230|     """TRACKED `instances/MC-*.json` only.
  231| 
  232|     Deliberately `git ls-files`, not a filesystem glob: three instances are untracked today and one
  233|     of them backs a published finding, so a disk-based universe gives a different verdict in every
  234|     clone — the F-071 class this surface exists to prevent. Same instrument as
  235|     `tests/test_current_findings.py`'s evidence-resolvability gate.
  236| 
  237|     Out of scan by construction: `drafts/`, the MP-* profiles, and the parent-directory
  238|     `MC-CPR-L0-XAUUSD-M15-UTC-V1.json` (`mt00: PARTIAL`), which is not rewritten.
  239|     """
  240|     rel = "configs/research/measurement_contracts/instances"
  241|     try:
  242|         out = subprocess.run(
  243|             ["git", "ls-files", f"{rel}/MC-*.json"],
  244|             capture_output=True, text=True, timeout=60, check=False, cwd=root,
  245|         ).stdout
  246|     except (OSError, subprocess.SubprocessError):
  247|         return []
  248|     paths = []
  249|     for name in out.splitlines():
  250|         name = name.strip()
  251|         if name:
  252|             paths.append(root / name)
  253|     return sorted(paths)
TRIVIAL (omitted, <= 4 lines): audit_all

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


============================== PACKET B-0054 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0054 (tier B) - root governance.module_attribution:ModuleAttributionRegistry.__init__
- Intended behaviour (spec):
  [governance.module_attribution] (authority: src/governance/module_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Module attribution registry core — governance-surface ownership for every ``src/`` module.
  - Sibling of :mod:`governance.script_registry` (which does the same job for runnable paths and sits at 371/371). The denominator here is ``src/**/*.py``; the claim this registry supports is:
  - 100% ATTRIBUTED = every src/ module is claimed by exactly one surface.
  - That is deliberately **not** "every surface is CLOSED". Statuses stay honestly mixed and advance only through the Closure & Authority Index (``docs/governance/closure_authority_index.json``), never through this ledger.
  - Inventory/governance authority only — grants no production, activation, or economic authority (CLAUDE.md §6.5). Never import from the trading spine (engine_runner / live_engine_hook / backtest_v2).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModuleAttributionRegistry.__init__ -> ModuleAttributionRegistry.load -> ModuleAttributionRegistry.records [i] -> ModuleAttributionRegistry.get [i] -> ModuleAttributionRegistry.coverage_against_disk [i] -> ModuleAttributionRegistry.summary [i]
- Called from: scripts.analysis.module_census:main

CODE (only these functions are under review; STUBS are context only)
### governance.module_attribution:ModuleAttributionRegistry.coverage_against_disk  (src/governance/module_attribution.py:170-192)
  170|     def coverage_against_disk(self, discovered_paths: set[str]) -> dict:
  171|         """The ratchet's core comparison: disk vs ledger, both directions."""
  172|         disc = {normalize_posix(p) for p in discovered_paths}
  173|         registered = {normalize_posix(r.get("module_path", "")) for r in self._records}
  174|         registered.discard("")
  175|         unregistered = sorted(disc - registered)
  176|         missing_on_disk = sorted(registered - disc)
  177|         attributed = sorted(
  178|             normalize_posix(r.get("module_path", ""))
  179|             for r in self._records
  180|             if r.get("owner_surface") not in (UNATTRIBUTED, None, "")
  181|         )
  182|         return {
  183|             "discovered": len(disc),
  184|             "registered": len(registered),
  185|             "unregistered": unregistered,
  186|             "missing_on_disk": missing_on_disk,
  187|             "attributed": len(attributed),
  188|             "unattributed": sorted(disc - set(attributed)),
  189|             "attribution_pct": round(100.0 * len(attributed) / len(disc), 2) if disc else 0.0,
  190|             "enumeration_ok": not unregistered and not missing_on_disk,
  191|             "attribution_ok": len(attributed) == len(disc),
  192|         }

### governance.module_attribution:ModuleAttributionRegistry.summary  (src/governance/module_attribution.py:196-212)
  196|     def summary(self) -> dict:
  197|         def _tally(key: str) -> dict:
  198|             out: dict[str, int] = {}
  199|             for rec in self._records:
  200|                 out[str(rec.get(key))] = out.get(str(rec.get(key)), 0) + 1
  201|             return dict(sorted(out.items()))
  202| 
  203|         return {
  204|             "total": len(self._records),
  205|             "by_regime": _tally("regime"),
  206|             "by_grade": _tally("grade"),
  207|             "by_reachability": _tally("reachability"),
  208|             "by_owner_surface": _tally("owner_surface"),
  209|             "economically_validated_count": sum(
  210|                 1 for r in self._records if r.get("economically_validated") is True
  211|             ),
  212|         }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).
TRIVIAL (omitted, <= 4 lines): ModuleAttributionRegistry.__init__, ModuleAttributionRegistry.load, ModuleAttributionRegistry.records, ModuleAttributionRegistry.get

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


============================== PACKET B-0055 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0055 (tier B) - root governance.module_attribution:ModuleAttributionRegistry.by_path
- Intended behaviour (spec):
  [governance.module_attribution] (authority: src/governance/module_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Module attribution registry core — governance-surface ownership for every ``src/`` module.
  - Sibling of :mod:`governance.script_registry` (which does the same job for runnable paths and sits at 371/371). The denominator here is ``src/**/*.py``; the claim this registry supports is:
  - 100% ATTRIBUTED = every src/ module is claimed by exactly one surface.
  - That is deliberately **not** "every surface is CLOSED". Statuses stay honestly mixed and advance only through the Closure & Authority Index (``docs/governance/closure_authority_index.json``), never through this ledger.
  - Inventory/governance authority only — grants no production, activation, or economic authority (CLAUDE.md §6.5). Never import from the trading spine (engine_runner / live_engine_hook / backtest_v2).
  [governance.script_registry] (authority: src/governance/script_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ScriptRegistry — inventory / debt visibility for scripts (SITS).
  - One JSONL line per script at ``data/script_registry.jsonl`` (GENERATED), seeded from hybrid PRIMARY truth: committed stubs (``docs/governance/script_registry_stubs.jsonl``) + optional Python overlays in ``scripts/governance/seed_script_registry.py``.
  - Sibling of ``governance.hypothesis_registry`` / ``governance.framework_registry``: same persistence (``utils.jsonl_writer``), same closed-schema / pinned-authority discipline.
  - Authority (CLAUDE.md §6.5): every record's ``authority`` is the pinned literal ``"inventory"``. This registry grants **no** promote / economic / production authority.
  - Schema: ``docs/reference/schemas.md §9.8``. Design: ``docs/implementation_plan/script-implementation-traceability-sits-design.md``. Enforced by ``tests/test_script_registry.py``. Query/CI: ``python scripts/governance/query_scripts.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModuleAttributionRegistry.by_path -> normalize_posix
- Called from: governance.module_attribution:ModuleAttributionRegistry.coverage_against_disk, governance.module_attribution:ModuleAttributionRegistry.validate_all, governance.module_attribution:new_stub_record, governance.module_census:discover_modules, governance.module_census:package_of

CODE (only these functions are under review; STUBS are context only)
### governance.module_attribution:ModuleAttributionRegistry.by_path  (src/governance/module_attribution.py:161-166)
  161|     def by_path(self, module_path: str) -> dict:
  162|         target = normalize_posix(module_path)
  163|         for rec in self._records:
  164|             if normalize_posix(rec.get("module_path", "")) == target:
  165|                 return dict(rec)
  166|         raise KeyError(target)

### governance.script_registry:normalize_posix  (src/governance/script_registry.py:89-94)
   89| def normalize_posix(path: str | Path) -> str:
   90|     """Repo-relative POSIX path (forward slashes, no leading ./)."""
   91|     s = str(path).replace("\\", "/").strip()
   92|     while s.startswith("./"):
   93|         s = s[2:]
   94|     return s.lstrip("/")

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


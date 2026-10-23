
============================== PACKET B-0014 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0014 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): corpus_sha256 -> load -> admit_csv_path -> load_bound_datasets -> load_registry_index -> load_dataset_record -> _validate_record -> _validate_against_schema
- Called from: analytics.sl_tp_comparator:SLTPComparator.load_candles_from_csv, charts.chart_series:build_config_pin, charts.resolver_overlay:build_and_cache, data_ingestion.corpus_gate:admit_corpus, data_ingestion.corpus_store:_bound_record
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.corpus_store:load  (src/data_ingestion/corpus_store.py:707-836)
  707| def load(
  708|     path: "str | Path",
  709|     instrument: str = "",
  710|     timeframe: str = "M15",
  711|     *,
  712|     sequence_check: bool = True,
  713|     plausibility: bool = False,
  714| ) -> AdmittedCorpus:
  715|     """Return THE authoritative corpus for `path` (see the block comment above).
  716| 
  717|     sequence_check=True runs corpus_gate.admit_corpus (identity + sequence/integrity, REJECT
  718|     raises); False admits identity only (dataset_registry.admit_csv_path), the level the
  719|     backtest CandleLoader has always used — its run-level preflight does the sequence check.
  720|     """
  721|     from data_ingestion.dataset_registry import admit_csv_path
  722| 
  723|     requested = str(path)
  724|     if not instrument:
  725|         # No caller hint: take the symbol from the filename (`{SYMBOL}_{TF}...csv`). An empty
  726|         # instrument makes the registry judge every file against the XAUUSD record (it would
  727|         # treat EURUSD_M15.csv as a native-HTF forensic request).
  728|         instrument = Path(requested).stem.split("_")[0].upper()
  729|     try:
  730|         adm = admit_csv_path(requested, instrument)
  731|     except Phase1CandidateError as exc:
  732|         raise DatasetAdmissionError(str(exc)) from exc
  733|     admitted = Path(adm.filepath)
  734|     req = Path(requested)
  735|     dataset_id, bound, rewritten = adm.dataset_id, adm.bound, bool(adm.rewritten)
  736|     own_identity = (
  737|         rewritten and req.exists() and req.resolve() != admitted.resolve()
  738|         and (adm.dataset_id is None or str(req.resolve()) not in _declared_aliases(adm.dataset_id))
  739|     )
  740|     if own_identity:
  741|         # An existing, different, undeclared file is its OWN corpus — not the rewrite target.
  742|         logger.warning("corpus SSOT: %s is its own corpus (not rewritten to %s)", requested, admitted)
  743|         admitted, dataset_id, bound, rewritten = req, None, False, False
  744|     elif rewritten:
  745|         logger.warning("corpus SSOT: %s resolved to declared %s (%s)", requested, admitted, dataset_id)
  746| 
  747|     from dataclasses import replace as _replace
  748| 
  749|     def _view(c: AdmittedCorpus) -> AdmittedCorpus:
  750|         """Same bytes/identity; per-request fields reflect THIS request."""
  751|         if c.requested_path == requested and c.rewritten == rewritten:
  752|             return c
  753|         return _replace(c, requested_path=requested, rewritten=rewritten)
  754| 
  755|     st = admitted.stat()
  756|     key = (str(admitted.resolve()), st.st_size, st.st_mtime_ns)
  757|     hit = _SSOT_CACHE.get(key)
  758|     if hit is not None and (hit.sequence_checked or not sequence_check) and not plausibility:
  759|         return _view(hit)
  760| 
  761|     decision = "IDENTITY_ONLY"
  762|     if sequence_check or plausibility:
  763|         if own_identity:
  764|             # admit_corpus would follow the legacy rewrite; validate THIS file's own contract.
  765|             from data_ingestion.dataset_integrity import validate_dataset
  766|             from data_ingestion.ohlcv_schema import DatasetIntegrityError
  767| 
  768|             rep = validate_dataset(str(admitted), instrument=instrument or None,
  769|                                    raise_on_fail=False, write_report=False)
  770|             decision = rep.get("decision", "UNKNOWN")
  771|             if decision == "REJECT":
  772|                 raise DatasetIntegrityError(
  773|                     f"{admitted}: own-identity corpus REJECTED by validate_dataset: "
  774|                     f"{rep.get('hard_failures')}"
  775|                 )
  776|         else:
  777|             decision = admit_corpus(
  778|                 requested, instrument, write_report=False, check_plausibility=plausibility
  779|             ).decision
  780|         sequence_check = True
  781|         if hit is not None:   # same bytes already in memory: only the check level is upgraded
  782|             if not hit.sequence_checked:
  783|                 hit = _replace(hit, sequence_checked=True, admission_decision=decision)
  784|                 _SSOT_CACHE[key] = hit
  785|             return _view(hit)
  786| 
  787|     data = admitted.read_bytes()
  788|     sha = hashlib.sha256(data).hexdigest()
  789|     text = data.decode("utf-8-sig")
  790|     lines = [ln for ln in text.splitlines() if ln.strip()]
  791|     if not lines:
  792|         raise CorpusStoreError(f"admitted corpus is empty: {admitted}")
  793|     header = [h.strip().strip('"').lower() for h in lines[0].split(",")]
  794|     ts_col = header.index("timestamp") if "timestamp" in header else 0
  795|     n_rows = len(lines) - 1
  796|     start = lines[1].split(",")[ts_col].strip() if n_rows else ""
  797|     end = lines[-1].split(",")[ts_col].strip() if n_rows else ""
  798| 
  799|     if bound and dataset_id:
  800|         art = _bound_record(dataset_id).get("canonical_artifact") or {}
  801|         if art.get("sha256") and art["sha256"] != sha:
  802|             raise CorpusStoreError(
  803|                 f"{dataset_id}: bytes read hash {sha[:16]}.. != registered {art['sha256'][:16]}.."
  804|             )
  805|         if art.get("rows") is not None and int(art["rows"]) != n_rows:
  806|             raise CorpusStoreError(f"{dataset_id}: {n_rows} rows read != registered {art['rows']}")
  807|         for k, v in (("start", start), ("end", end)):
  808|             if art.get(k) and _norm_ts(art[k]) != _norm_ts(v):
  809|                 raise CorpusStoreError(f"{dataset_id}: {k} {v!r} != registered {art[k]!r}")
  810| 
  811|     # CH-corpus-clock-contract-v1: a corpus without an explicit, configured clock identity cannot
  812|     # enter the research system. The registry record (and, for a bound dataset, the dataset
  813|     # record) must name the same provider/broker/clock_id as the configured clock.
  814|     from data_ingestion.clock_registry import resolve_clock
  815|     from data_ingestion.clock_contract import to_utc_scalar
  816|     from data_ingestion.ohlcv_schema import parse_ohlcv_timestamp
  817| 
  818|     resolved = resolve_clock(admitted, dataset=_bound_record(dataset_id) if (bound and dataset_id) else None)
  819| 
  820|     def _utc_cell(cell: str) -> str:
  821|         if not cell or resolved.clock.is_identity:
  822|             return cell
  823|         return to_utc_scalar(parse_ohlcv_timestamp(cell), resolved.clock).strftime("%Y-%m-%d %H:%M:%S")
  824| 
  825|     corpus = AdmittedCorpus(
  826|         dataset_id=dataset_id, bound=bound, sha256=sha, path=str(admitted),
  827|         requested_path=requested, rewritten=rewritten,
  828|         instrument=instrument or (dataset_id or ""), timeframe=timeframe,
  829|         n_rows=n_rows, start=_utc_cell(start), end=_utc_cell(end),
  830|         sequence_checked=sequence_check, data=data,
  831|         admission_decision=decision,
  832|         clock=resolved.clock, clock_origin=resolved.origin,
  833|         source_start=start, source_end=end,
  834|     )
  835|     _SSOT_CACHE[key] = corpus
  836|     return corpus

### data_ingestion.dataset_registry:admit_csv_path  (src/data_ingestion/dataset_registry.py:320-405)
  320| def admit_csv_path(
  321|     filepath: str | Path,
  322|     instrument: str = "",
  323|     *,
  324|     repo_root: Optional[Path] = None,
  325| ) -> Admission:
  326|     """R3 admission for CandleLoader (multi-dataset).
  327| 
  328|     Resolution order (fail-closed at every step, never a silent pick):
  329|       1. Path exactly matches a bound record's canonical_artifact.path -> admit that
  330|          record directly. This lets a NEW dataset be addressed by its own explicit path
  331|          even when its filename would otherwise trip the legacy XAUUSD_M15* heuristic.
  332|       2. is_xauusd_m15_request AND exactly one bound record carries
  333|          legacy_rewrite_target:true -> rewrite to that record's canonical artifact
  334|          (preserves the pre-multi-dataset behaviour verbatim: any XAUUSD_M15* request,
  335|          including one that also happens to be a forensic_paths entry, silently
  336|          resolves to the legacy target). Zero legacy targets -> falls through.
  337|       3. Path is a declared forensic_paths entry (or matches the native-HTF-token
  338|          heuristic) of ANY bound record -> reject.
  339|       4. Otherwise unbound passthrough.
  340|     """
  341|     root = repo_root or _REPO_ROOT
  342|     original = str(filepath)
  343|     try:
  344|         datasets = load_bound_datasets(repo_root=root)
  345|     except DatasetAdmissionError:
  346|         raise
  347|     except Phase1CandidateError as exc:
  348|         raise DatasetAdmissionError(str(exc)) from exc
  349| 
  350|     rel = _rel_posix(filepath, root)
  351| 
  352|     # Step 1: exact canonical-artifact-path match wins over every heuristic below --
  353|     # this is what lets a NEW dataset be addressed by its own explicit path even when
  354|     # its filename would otherwise trip the legacy XAUUSD_M15* heuristic in step 2.
  355|     for rec in datasets.values():
  356|         if rel == _posix(rec["canonical_artifact"]["path"]):
  357|             return Admission(
  358|                 filepath=str(root / rec["canonical_artifact"]["path"]),
  359|                 dataset_id=rec["dataset_id"],
  360|                 bound=True,
  361|                 rewritten=False,
  362|             )
  363| 
  364|     # Step 2: legacy bare-XAUUSD_M15* rewrite -- exactly one legacy_rewrite_target.
  365|     # load_bound_datasets already fails closed if more than one record claims it.
  366|     # MUST run before step 3 (forensic): the pre-multi-dataset behaviour rewrote ANY
  367|     # XAUUSD_M15*-named request unconditionally, including ones that also appear in
  368|     # some record's forensic_paths (e.g. data/XAUUSD_M15.csv is both) -- preserved
  369|     # verbatim rather than newly forensic-rejected.
  370|     if is_xauusd_m15_request(filepath, instrument):
  371|         legacy = next((r for r in datasets.values() if r.get("legacy_rewrite_target")), None)
  372|         if legacy is not None:
  373|             try:
  374|                 guarded = guard_xauusd_csv_path(filepath, instrument or "XAUUSD", repo_root=root)
  375|             except Phase1CandidateError as exc:
  376|                 raise DatasetAdmissionError(
  377|                     f"{legacy['dataset_id']} canonical M15 admission failed: {exc}"
  378|                 ) from exc
  379|             return Admission(
  380|                 filepath=str(guarded),
  381|                 dataset_id=legacy["dataset_id"],
  382|                 bound=True,
  383|                 rewritten=_posix(guarded) != _posix(original)
  384|                 and Path(guarded).resolve() != Path(original).resolve()
  385|                 if Path(original).exists() or Path(original).is_absolute()
  386|                 else _posix(guarded) != _posix(original),
  387|             )
  388| 
  389|     # Step 3: FORENSIC rejection against every bound record, not just one.
  390|     for rec in datasets.values():
  391|         if _is_forensic_request(filepath, instrument, rec, root):
  392|             raise DatasetAdmissionError(
  393|                 f"{rec['dataset_id']}: {filepath} is FORENSIC / NOT_ADMITTED. "
  394|                 f"H1/H4/D1/W1/MN1 are direct ParentCandleBuilder projections of admitted M15 "
  395|                 f"(parent_timeframe_source={rec.get('parent_timeframe_source')}). "
  396|                 f"Do not load native HTF CSVs as corpus authority."
  397|             )
  398| 
  399|     # Step 4: unbound passthrough.
  400|     return Admission(
  401|         filepath=original,
  402|         dataset_id=None,
  403|         bound=False,
  404|         rewritten=False,
  405|     )

### data_ingestion.dataset_registry:load_bound_datasets  (src/data_ingestion/dataset_registry.py:238-259)
  238| def load_bound_datasets(*, repo_root: Optional[Path] = None) -> dict[str, dict]:
  239|     root = repo_root or _REPO_ROOT
  240|     index = load_registry_index(root / "docs" / "governance" / "dataset_identity_registry.json")
  241|     out: dict[str, dict] = {}
  242|     for row in index.get("datasets") or []:
  243|         rec = load_dataset_record(row["record"], repo_root=root)
  244|         if rec.get("dataset_id") != row.get("dataset_id"):
  245|             raise DatasetAdmissionError(
  246|                 f"registry dataset_id {row.get('dataset_id')!r} != record {rec.get('dataset_id')!r}"
  247|             )
  248|         _validate_record(rec, root=root)
  249|         out[rec["dataset_id"]] = rec
  250|     # R3 multi-dataset: at most one bound record may claim the legacy bare-XAUUSD_M15*
  251|     # rewrite target. Two claimants is ambiguity that must fail closed at load time,
  252|     # not be silently resolved by iteration order inside admit_csv_path.
  253|     legacy = [ds_id for ds_id, rec in out.items() if rec.get("legacy_rewrite_target")]
  254|     if len(legacy) > 1:
  255|         raise DatasetAdmissionError(
  256|             f"ambiguous legacy_rewrite_target: {len(legacy)} bound records claim it {legacy}; "
  257|             "exactly one is required"
  258|         )
  259|     return out

### data_ingestion.dataset_registry:load_registry_index  (src/data_ingestion/dataset_registry.py:78-88)
   78| def load_registry_index(path: Optional[Path] = None) -> dict:
   79|     p = path or REGISTRY_PATH
   80|     if not p.is_file():
   81|         raise DatasetAdmissionError(f"dataset identity registry missing: {p}")
   82|     raw = json.loads(p.read_text(encoding="utf-8"))
   83|     if raw.get("unbound_load_policy") != "path_passthrough":
   84|         raise DatasetAdmissionError(
   85|             f"unbound_load_policy {raw.get('unbound_load_policy')!r} "
   86|             "!= path_passthrough (R3 v1)"
   87|         )
   88|     return raw

### data_ingestion.dataset_registry:load_dataset_record  (src/data_ingestion/dataset_registry.py:91-96)
   91| def load_dataset_record(record_rel: str, *, repo_root: Optional[Path] = None) -> dict:
   92|     root = repo_root or _REPO_ROOT
   93|     p = root / record_rel
   94|     if not p.is_file():
   95|         raise DatasetAdmissionError(f"dataset record missing: {p}")
   96|     return json.loads(p.read_text(encoding="utf-8"))

### data_ingestion.dataset_registry:_validate_record  (src/data_ingestion/dataset_registry.py:148-235)
  148| def _validate_record(raw: dict, *, root: Path) -> None:
  149|     _validate_against_schema(raw)
  150|     required = (
  151|         "dataset_id",
  152|         "symbol",
  153|         "source_family",
  154|         "provider",
  155|         "broker",
  156|         "clock_id",
  157|         "clock_basis",
  158|         "volume_semantic",
  159|         "decision_status",
  160|         "canonical_artifact",
  161|         "timeframes",
  162|         "load_policy",
  163|         "explicitly_not",
  164|     )
  165|     missing = [k for k in required if k not in raw]
  166|     if missing:
  167|         raise DatasetAdmissionError(f"dataset record missing {missing}")
  168|     if raw["decision_status"] == "APPROVED":
  169|         raise DatasetAdmissionError(
  170|             "R3 v1 forbids APPROVED dataset records; XAUUSD stays "
  171|             "FROZEN_CANDIDATE_PENDING_PHASE1_VALIDATION"
  172|         )
  173|     bans = set(raw.get("explicitly_not") or ())
  174|     need = {"AUTHORITATIVE", "VALIDATED", "ECONOMICALLY_ADMISSIBLE", "APPROVED"}
  175|     if need - bans:
  176|         raise DatasetAdmissionError(
  177|             f"dataset {raw['dataset_id']} must explicitly_not {sorted(need)}"
  178|         )
  179|     art = raw["canonical_artifact"]
  180|     if art.get("timeframe") != "M15" or not art.get("admitted"):
  181|         raise DatasetAdmissionError(
  182|             f"{raw['dataset_id']}: canonical_artifact must be admitted M15"
  183|         )
  184|     if raw["dataset_id"] == "XAUUSD_MT5_PHASE1_20260521":
  185|         # Verbatim pre-multi-dataset check: this one record stays pinned to the exact
  186|         # frozen constants, never to a recomputed hash (the file must literally be the
  187|         # Phase-1 bytes, matching xauusd_phase1_candidate's own hardcoded mirror).
  188|         if art.get("sha256") != PHASE1_SHA256:
  189|             raise DatasetAdmissionError(
  190|                 f"{raw['dataset_id']}: canonical sha256 != Phase-1 XAUUSD pin"
  191|             )
  192|         if art.get("path") != PHASE1_PHYSICAL_PATH.as_posix():
  193|             raise DatasetAdmissionError(
  194|                 f"{raw['dataset_id']}: canonical path != {PHASE1_PHYSICAL_PATH.as_posix()}"
  195|             )
  196|     else:
  197|         # Any other bound record (R3 multi-dataset): the declared sha256 must match the
  198|         # recomputed hash of the declared path -- fail-closed, not a self-declared string.
  199|         _verify_artifact_hash(art, root=root, context=raw["dataset_id"])
  200|     tfs = raw["timeframes"]
  201|     m15 = tfs.get("M15") or {}
  202|     if m15.get("role") != "canonical_artifact" or not m15.get("admitted"):
  203|         raise DatasetAdmissionError(f"{raw['dataset_id']}: M15 must be canonical_artifact")
  204|     parent_hash = art["sha256"]
  205|     for rule in PROJECTION_RULES:
  206|         slot = tfs.get(rule)
  207|         if not slot:
  208|             raise DatasetAdmissionError(f"{raw['dataset_id']}: missing projection slot {rule}")
  209|         if slot.get("role") != "projection":
  210|             raise DatasetAdmissionError(f"{raw['dataset_id']}: {rule} role must be projection")
  211|         if slot.get("derivation") != "direct":
  212|             raise DatasetAdmissionError(f"{raw['dataset_id']}: {rule} must be derivation: direct")
  213|         if slot.get("parent") != "M15":
  214|             raise DatasetAdmissionError(f"{raw['dataset_id']}: {rule} parent must be M15")
  215|         if slot.get("parent_sha256") != parent_hash:
  216|             raise DatasetAdmissionError(f"{raw['dataset_id']}: {rule} parent_sha256 drift")
  217|         if slot.get("producer") != PRODUCER_ID:
  218|             raise DatasetAdmissionError(
  219|                 f"{raw['dataset_id']}: {rule} producer must be {PRODUCER_ID}"
  220|             )
  221|         if slot.get("path"):
  222|             raise DatasetAdmissionError(
  223|                 f"{raw['dataset_id']}: projection {rule} must not have a file path"
  224|             )
  225|         if slot.get("admitted"):
  226|             raise DatasetAdmissionError(
  227|                 f"{raw['dataset_id']}: projection {rule} must not be admitted as a file"
  228|             )
  229|         if rule == "MN1" and slot.get("parent") == "W1":
  230|             raise DatasetAdmissionError("W1 forbidden as parent of MN1")
  231|     policy = raw["load_policy"]
  232|     if not policy.get("require_hash_match"):
  233|         raise DatasetAdmissionError("load_policy.require_hash_match must be true")
  234|     if not policy.get("reject_forensic_as_canonical"):
  235|         raise DatasetAdmissionError("load_policy.reject_forensic_as_canonical must be true")

### data_ingestion.dataset_registry:_validate_against_schema  (src/data_ingestion/dataset_registry.py:116-125)
  116| def _validate_against_schema(raw: dict, *, schema_path: Optional[Path] = None) -> None:
  117|     """Fail-closed schema validation -- makes the declared vocabulary load-bearing."""
  118|     schema = _load_schema(schema_path)
  119|     try:
  120|         jsonschema.validate(raw, schema)
  121|     except jsonschema.ValidationError as exc:
  122|         raise DatasetAdmissionError(
  123|             f"{raw.get('dataset_id', '<unknown>')}: schema validation failed at "
  124|             f"{'/'.join(str(p) for p in exc.path) or '<root>'}: {exc.message}"
  125|         ) from exc
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:_declared_aliases  src/data_ingestion/corpus_store.py:694  `def _declared_aliases(dataset_id: str) -> set:`
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- data_ingestion.corpus_gate:admit_corpus  src/data_ingestion/corpus_gate.py:234  `def admit_corpus(`  - Admit one historical OHLCV corpus, or fail closed.
- data_ingestion.corpus_store:_bound_record  src/data_ingestion/corpus_store.py:701  `def _bound_record(dataset_id: str) -> dict:`
- data_ingestion.corpus_store:_norm_ts  src/data_ingestion/corpus_store.py:690  `def _norm_ts(s: str) -> str:`
- data_ingestion.clock_registry:resolve_clock  src/data_ingestion/clock_registry.py:349  `def resolve_clock(`  - Resolve the configured clock a corpus file is declared on, or raise `ClockProvenanceError`.
- data_ingestion.clock_contract:to_utc_scalar  src/data_ingestion/clock_contract.py:170  `def to_utc_scalar(ts: datetime, clock: ClockDef) -> datetime:`  - Source-clock wall time -> naive UTC wall time. Ambiguous / nonexistent instants raise.
- data_ingestion.ohlcv_schema:parse_ohlcv_timestamp  src/data_ingestion/ohlcv_schema.py:182  `def parse_ohlcv_timestamp(raw: str) -> datetime:`  - Parse a raw timestamp string against the canonical formats. Raises
- data_ingestion.dataset_registry:_rel_posix  src/data_ingestion/dataset_registry.py:68  `def _rel_posix(path: Path | str, repo_root: Path) -> str:`
- data_ingestion.dataset_registry:_posix  src/data_ingestion/dataset_registry.py:64  `def _posix(path: Path | str) -> str:`
- data_ingestion.xauusd_phase1_candidate:is_xauusd_m15_request  src/data_ingestion/xauusd_phase1_candidate.py:200  `def is_xauusd_m15_request(filepath: str | Path, instrument: str = "") -> bool:`  - True when the load request is for XAUUSD M15 OHLCV (any physical path).
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
TRIVIAL (omitted, <= 4 lines): corpus_sha256

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], ?.validate[7], data_ingestion.dataset_registry.DatasetAdmissionError, data_ingestion.ohlcv_schema.DatasetIntegrityError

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


============================== PACKET B-0008 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0008 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.clock_contract] (authority: src/data_ingestion/clock_contract.py module docstring; F-066, F-120)
  - A clock is IANA `timezone` + `server_midnight_local`; one uniform rule local = server_wall - ((24h - server_midnight_local) mod 24h); utc = zoneinfo(timezone).localize(local). DST comes only from IANA rules.
  - No seasonal fixed offsets anywhere; the registry schema REJECTS offset-valued fields; observed_utc_offsets is evidence only and never read by the converter.
  - normalize_view() is the only entry that converts source-clock timestamps to canonical UTC and refuses an already-canonical view (DoubleNormalizationError).
  - Nothing is inferred; a dataset with no configured clock identity does not enter the research system.
  [data_ingestion.clock_registry] (authority: src/data_ingestion/clock_registry.py module docstring; F-066)
  - Records, per corpus, WHICH CLOCK the timestamps are on and whether a human REVIEWED the declaration; a provenance gate, not a converter (never relabels timestamps).
  - require_reviewed_clock() raises unless a record exists, its SHA-256 matches the file on disk, and user_reviewed is true. No TTY branch and no environment escape hatch (fail-closed; a re-fetched corpus changes SHA and needs re-review).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _inherit_from_parent -> _sidecar_path -> sha256_file -> _unreviewed_message [i] -> require_exact_identity [i] -> ClockDef.triple [i] -> derive_weekly_mask [i] -> _slot
- Called from: data_ingestion.clock_registry:resolve_clock, data_ingestion.dataset_integrity:validate_dataset, data_ingestion.session_autoderive:is_tradable_by_mask, scripts.analysis.xauusd_strict_reject_forensic:main, scripts.data.fetch_and_verify_binance:_declare_clock
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.clock_registry:_inherit_from_parent  (src/data_ingestion/clock_registry.py:313-346)
  313| def _inherit_from_parent(path: str | os.PathLike, registry: Optional[Path],
  314|                          _depth: int = 0) -> Optional[ResolvedClock]:
  315|     """Derived-window lineage (contract §13): a window written by the replay harness names its
  316|     parent in a `.parent.json` sidecar bound to THIS file's sha. The window inherits the parent's
  317|     DECLARED clock through that explicit lineage — nothing is inferred from the bytes."""
  318|     sc = _sidecar_path(path)
  319|     if _depth > 4 or not sc.exists():
  320|         return None
  321|     try:
  322|         meta = json.loads(sc.read_text(encoding="utf-8"))
  323|     except (OSError, json.JSONDecodeError):
  324|         return None
  325|     src = meta.get("derived_from") or {}
  326|     bound = meta.get("derived_corpus_sha256")
  327|     parent_path, parent_sha = src.get("corpus_path"), src.get("corpus_sha256")
  328|     if not (bound and parent_path and parent_sha):
  329|         return None
  330|     if bound != sha256_file(path):
  331|         raise ClockProvenanceError(
  332|             f"{path}: derived-window sidecar {sc.name} is bound to a different file sha "
  333|             f"({str(bound)[:12]}.. != actual); a window must be re-derived, its clock is not inherited.")
  334|     pp = Path(parent_path)
  335|     pp = pp if pp.is_absolute() else _REPO_ROOT / pp
  336|     if not pp.exists() or sha256_file(pp) != parent_sha:
  337|         raise ClockProvenanceError(
  338|             f"{path}: parent corpus {parent_path} is missing or its sha changed; the window's "
  339|             f"clock lineage is broken.")
  340|     parent = resolve_clock(pp, registry=registry, _depth=_depth + 1)
  341|     rec = ClockRecord(path=normalize_key(path), sha256=bound, timezone="", user_reviewed=True,
  342|                       reviewed_by=f"inherited from {parent.record.path}", reviewed_at=utcnow_iso(),
  343|                       notes=f"derived window of {parent_path} ({parent_sha[:12]}..)",
  344|                       provider=parent.clock.provider, broker=parent.clock.broker,
  345|                       clock_id=parent.clock.clock_id)
  346|     return ResolvedClock(parent.clock, rec, "inherited_parent")

### data_ingestion.clock_registry:sha256_file  (src/data_ingestion/clock_registry.py:100-106)
  100| def sha256_file(path: str | os.PathLike) -> str:
  101|     """Streaming SHA-256 — corpora reach hundreds of MB, so never read whole-file."""
  102|     h = hashlib.sha256()
  103|     with open(path, "rb") as fh:
  104|         while chunk := fh.read(_SHA_CHUNK):
  105|             h.update(chunk)
  106|     return h.hexdigest()

### data_ingestion.clock_registry:_unreviewed_message  (src/data_ingestion/clock_registry.py:438-452)
  438| def _unreviewed_message(key: str, path: Any, *, reason: str,
  439|                         detector: Optional[dict] = None) -> str:
  440|     guess = ""
  441|     if detector:
  442|         guess = (f"\n  detector guess : {detector.get('verdict', 'n/a')} "
  443|                  f"(confidence {detector.get('confidence', 'n/a')}) - ADVISORY ONLY")
  444|     return (
  445|         f"Clock provenance UNREVIEWED for {key} ({reason}).\n"
  446|         f"  file           : {path}{guess}\n"
  447|         f"This corpus's timestamps have no human-reviewed timezone declaration, so the session\n"
  448|         f"filter, time_score and hour-of-day features would run on an assumed clock (see F-066).\n"
  449|         f"Execution stops here by design.\n"
  450|         f"Review it:\n"
  451|         f"  python scripts/governance/review_ohlcv_clocks.py --review {key}"
  452|     )

### data_ingestion.clock_contract:require_exact_identity  (src/data_ingestion/clock_contract.py:157-166)
  157| def require_exact_identity(clock: ClockDef, *, provider: Optional[str], broker: Optional[str],
  158|                            clock_id: Optional[str], where: str) -> None:
  159|     """The declared provider/broker/clock_id must EXACTLY match the configured clock."""
  160|     declared = (provider, broker, clock_id)
  161|     if declared != clock.triple():
  162|         raise ClockProvenanceError(
  163|             f"{where}: declared (provider, broker, clock_id)={declared} does not exactly match the "
  164|             f"configured clock {clock.clock_id!r} = {clock.triple()}. No guessing: fix the declaration "
  165|             f"or the clock definition."
  166|         )

### data_ingestion.session_autoderive:derive_weekly_mask  (src/data_ingestion/session_autoderive.py:35-57)
   35| def derive_weekly_mask(
   36|     timestamps: Iterable[datetime], *, presence_min: float = 0.5,
   37| ) -> frozenset[WeeklySlot]:
   38|     """Set of (weekday, minute_of_day) slots the provider NORMALLY trades.
   39| 
   40|     For each slot, presence ratio = (distinct ISO weeks with a bar at that slot) / (distinct ISO
   41|     weeks in which that weekday appears at all). A slot is tradable iff ratio >= presence_min. The
   42|     weekday-specific denominator makes partial first/last weeks harmless.
   43|     """
   44|     slot_weeks: dict[WeeklySlot, set] = defaultdict(set)
   45|     weekday_weeks: dict[int, set] = defaultdict(set)
   46|     for dt in timestamps:
   47|         iso = dt.isocalendar()
   48|         wk = (iso[0], iso[1])
   49|         slot_weeks[_slot(dt)].add(wk)
   50|         weekday_weeks[dt.weekday()].add(wk)
   51| 
   52|     mask: set[WeeklySlot] = set()
   53|     for slot, weeks in slot_weeks.items():
   54|         denom = len(weekday_weeks[slot[0]]) or 1
   55|         if len(weeks) / denom >= presence_min:
   56|             mask.add(slot)
   57|     return frozenset(mask)
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.clock_registry:resolve_clock  src/data_ingestion/clock_registry.py:349  `def resolve_clock(`  - Resolve the configured clock a corpus file is declared on, or raise `ClockProvenanceError`.
- data_ingestion.clock_registry:normalize_key  src/data_ingestion/clock_registry.py:83  `def normalize_key(path: str | os.PathLike) -> str:`  - Registry key: repo-relative POSIX path, case-preserved.
- data_ingestion.clock_registry:utcnow_iso  src/data_ingestion/clock_registry.py:252  `def utcnow_iso() -> str:`
TRIVIAL (omitted, <= 4 lines): _sidecar_path, ClockDef.triple, _slot

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], data_ingestion.ohlcv_schema.ClockProvenanceError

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


============================== PACKET B-0011 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0011 (tier B) - root data_ingestion.corpus_store:ensure_fresh
- Intended behaviour (spec):
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ensure_fresh -> status -> _default_csv_path -> _parquet_path -> _manifest_path -> _fingerprint -> _sha256_file -> build
- Called from: data_ingestion.corpus_store:read, scripts.analysis.feature_38_lineage_census:main, scripts.analysis.feature_pipeline_fc05_closure:main
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.corpus_store:ensure_fresh  (src/data_ingestion/corpus_store.py:291-320)
  291| def ensure_fresh(
  292|     instrument: str,
  293|     timeframe: str = "M15",
  294|     *,
  295|     csv_path: Optional[str] = None,
  296|     strict: bool = True,
  297|     log: Optional[logging.Logger] = None,
  298| ) -> str:
  299|     """`build()` only if the cache is not already FRESH; returns the resulting `status()`
  300|     value (always FRESH on success — never returns having left the cache STALE/ABSENT).
  301| 
  302|     Convenience for the common "read this corpus, building the cache the first time" call
  303|     site shape — every caller doing this by hand as `if status(...) != FRESH: build(...)`
  304|     is the same four lines repeated; this is that, named once. Never silently masks a build
  305|     failure: `build()`'s own exceptions propagate unchanged.
  306|     """
  307|     log = log or logger
  308|     current = status(instrument, timeframe, csv_path=csv_path, strict=strict)
  309|     if current == FRESH:
  310|         return FRESH
  311|     log.info("[corpus_store] cache %s for %s %s -- building", current, instrument, timeframe)
  312|     build(instrument, timeframe, csv_path=csv_path, log=log)
  313|     rebuilt = status(instrument, timeframe, csv_path=csv_path, strict=strict)
  314|     if rebuilt != FRESH:
  315|         raise CorpusStoreError(
  316|             f"ensure_fresh({instrument}, {timeframe}): status is {rebuilt!r} immediately "
  317|             "after build() — build() should always leave the cache FRESH; this indicates a "
  318|             "bug in build()/status(), not a transient condition to retry."
  319|         )
  320|     return rebuilt

### data_ingestion.corpus_store:status  (src/data_ingestion/corpus_store.py:166-187)
  166| def status(instrument: str, timeframe: str = "M15", *, csv_path: Optional[str] = None,
  167|            strict: bool = False) -> str:
  168|     """FRESH / STALE / ABSENT / UNAVAILABLE, without building or reading anything."""
  169|     if not _PARQUET_AVAILABLE:
  170|         return UNAVAILABLE
  171|     csv = Path(csv_path or _default_csv_path(instrument, timeframe))
  172|     ppath, mpath = _parquet_path(csv), _manifest_path(csv)
  173|     if not csv.exists() or not ppath.exists() or not mpath.exists():
  174|         return ABSENT
  175|     try:
  176|         manifest = json.loads(mpath.read_text(encoding="utf-8"))
  177|     except (OSError, json.JSONDecodeError):
  178|         return STALE
  179|     if manifest.get("manifest_version") != MANIFEST_VERSION:
  180|         return STALE
  181|     recorded = manifest.get("source", {})
  182|     current = _fingerprint(csv, with_hash=strict)
  183|     if recorded.get("size") != current["size"] or recorded.get("mtime_ns") != current["mtime_ns"]:
  184|         return STALE
  185|     if strict and recorded.get("sha256") != current.get("sha256"):
  186|         return STALE
  187|     return FRESH

### data_ingestion.corpus_store:_fingerprint  (src/data_ingestion/corpus_store.py:158-163)
  158| def _fingerprint(path: Path, *, with_hash: bool) -> dict:
  159|     st = path.stat()
  160|     fp = {"size": st.st_size, "mtime_ns": st.st_mtime_ns}
  161|     if with_hash:
  162|         fp["sha256"] = _sha256_file(path)
  163|     return fp

### data_ingestion.corpus_store:_sha256_file  (src/data_ingestion/corpus_store.py:147-155)
  147| def _sha256_file(path: Path) -> str:
  148|     h = hashlib.sha256()
  149|     with path.open("rb") as fh:
  150|         while True:
  151|             block = fh.read(_HASH_CHUNK)
  152|             if not block:
  153|                 break
  154|             h.update(block)
  155|     return h.hexdigest()

### data_ingestion.corpus_store:build  (src/data_ingestion/corpus_store.py:190-288)
  190| def build(
  191|     instrument: str,
  192|     timeframe: str = "M15",
  193|     *,
  194|     csv_path: Optional[str] = None,
  195|     log: Optional[logging.Logger] = None,
  196| ) -> BuildResult:
  197|     """Admit the CSV, stream it through the SAME parser `validate_dataset` used, and
  198|     write the Parquet cache + manifest. The one legitimate CSV read in this module."""
  199|     log = log or logger
  200|     if not _PARQUET_AVAILABLE:
  201|         raise CorpusStoreError(
  202|             f"pyarrow required to build a corpus Parquet cache: {_PARQUET_IMPORT_ERROR}. "
  203|             "Install it with `pip install tradelatest[parquet]`."
  204|         )
  205|     requested = csv_path or _default_csv_path(instrument, timeframe)
  206|     try:
  207|         admission = admit_corpus(requested, instrument, write_report=False)
  208|     except (DatasetAdmissionError, Phase1CandidateError) as exc:
  209|         raise CorpusStoreError(f"corpus admission failed (R3 fail-closed): {exc}") from exc
  210| 
  211|     admitted = Path(admission.filepath)
  212|     symbol_col = admission.dataset_id or instrument.upper()
  213| 
  214|     rows: dict[str, list] = {c: [] for c in _STORE_COLUMNS}
  215|     for _line_num, ts, o, h, l, c, v in _stream_candles(admitted):
  216|         rows["symbol"].append(symbol_col)
  217|         rows["timestamp"].append(ts)
  218|         rows["open"].append(o)
  219|         rows["high"].append(h)
  220|         rows["low"].append(l)
  221|         rows["close"].append(c)
  222|         rows["volume"].append(v)
  223|     n = len(rows["timestamp"])
  224|     if n == 0:
  225|         raise CorpusStoreError(f"{admitted}: zero rows parsed — refusing to write an empty cache")
  226|     # Clock contract: the cache serves CANONICAL UTC, normalized once from the file's declared
  227|     # (configured) clock - the parsed stamps above are SOURCE-clock wall times.
  228|     import pandas as _pd
  229|     from data_ingestion.clock_contract import to_utc_series as _to_utc
  230|     from data_ingestion.clock_registry import resolve_clock as _resolve_clock
  231|     _resolved = _resolve_clock(admitted)
  232|     if not _resolved.clock.is_identity:
  233|         rows["timestamp"] = [t.to_pydatetime() for t in
  234|                              _to_utc(_pd.Series(_pd.to_datetime(rows["timestamp"])), _resolved.clock)]
  235| 
  236|     table = pa.table({
  237|         "symbol": pa.array(rows["symbol"], type=pa.string()),
  238|         "timestamp": pa.array(rows["timestamp"], type=pa.timestamp("us")),
  239|         "open": pa.array(rows["open"], type=pa.float64()),
  240|         "high": pa.array(rows["high"], type=pa.float64()),
  241|         "low": pa.array(rows["low"], type=pa.float64()),
  242|         "close": pa.array(rows["close"], type=pa.float64()),
  243|         "volume": pa.array(rows["volume"], type=pa.float64()),
  244|     })
  245| 
  246|     ppath, mpath = _parquet_path(admitted), _manifest_path(admitted)
  247|     ppath.parent.mkdir(parents=True, exist_ok=True)
  248|     pq.write_table(table, ppath)
  249| 
  250|     # `_fingerprint(..., with_hash=True)` computes the freshness-check sha256 with THIS
  251|     # module's own `_sha256_file` (bare hex digest). `admission.file_hash` is a SEPARATE
  252|     # value from `dataset_integrity._sha256_file`, which prefixes "sha256:" — a different
  253|     # string format for the same bytes. Comparing across the two formats on a later `read()`
  254|     # would report a spurious STALE on every build, so the freshness field always uses this
  255|     # module's own hash; the admission's hash is recorded only as separate provenance.
  256|     source_fp = _fingerprint(admitted, with_hash=True)
  257|     manifest = {
  258|         "manifest_version": MANIFEST_VERSION,
  259|         "timestamp_clock": "UTC",
  260|         "clock_id": _resolved.clock.clock_id,
  261|         "instrument": instrument.upper(),
  262|         "timeframe": timeframe,
  263|         "symbol": symbol_col,
  264|         "rows": n,
  265|         "source": {
  266|             "path": str(admitted),
  267|             **source_fp,  # size, mtime_ns, sha256 (bare hex) — the freshness-check triple
  268|         },
  269|         "admission_file_hash": admission.file_hash,  # provenance only, DIFFERENT format
  270|         "dataset_id": admission.dataset_id,
  271|         "bound": admission.bound,
  272|         "rewritten": admission.rewritten,
  273|         "requested_path": requested,
  274|         "admission_decision": admission.decision,
  275|         "built_at": datetime.now(timezone.utc).isoformat(),
  276|     }
  277|     mpath.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
  278| 
  279|     log.info(
  280|         "[corpus_store] built %s (%d rows) from %s -> %s",
  281|         symbol_col, n, admitted, ppath,
  282|     )
  283|     return BuildResult(
  284|         instrument=instrument.upper(), timeframe=timeframe,
  285|         parquet_path=str(ppath), manifest_path=str(mpath), rows=n,
  286|         csv_path=str(admitted), csv_sha256=source_fp["sha256"],
  287|         dataset_id=admission.dataset_id, admission_decision=admission.decision,
  288|     )
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_gate:admit_corpus  src/data_ingestion/corpus_gate.py:234  `def admit_corpus(`  - Admit one historical OHLCV corpus, or fail closed.
- data_ingestion.dataset_integrity:_stream_candles  src/data_ingestion/dataset_integrity.py:564  `def _stream_candles(`  - Yield (line, ts, open, high, low, close, volume) for each data row. Resolves
- data_ingestion.clock_registry:resolve_clock  src/data_ingestion/clock_registry.py:349  `def resolve_clock(`  - Resolve the configured clock a corpus file is declared on, or raise `ClockProvenanceError`.
- data_ingestion.clock_contract:to_utc_series  src/data_ingestion/clock_contract.py:205  `def to_utc_series(ts, clock: ClockDef):`  - Vectorized `to_utc_scalar` for a naive datetime64 pandas Series (index preserved).
TRIVIAL (omitted, <= 4 lines): _default_csv_path, _parquet_path, _manifest_path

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


============================== PACKET B-0012 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0012 (tier B) - root data_ingestion.corpus_store:AdmittedCorpus.canonical_data
- Intended behaviour (spec):
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
  [data_ingestion.clock_contract] (authority: src/data_ingestion/clock_contract.py module docstring; F-066, F-120)
  - A clock is IANA `timezone` + `server_midnight_local`; one uniform rule local = server_wall - ((24h - server_midnight_local) mod 24h); utc = zoneinfo(timezone).localize(local). DST comes only from IANA rules.
  - No seasonal fixed offsets anywhere; the registry schema REJECTS offset-valued fields; observed_utc_offsets is evidence only and never read by the converter.
  - normalize_view() is the only entry that converts source-clock timestamps to canonical UTC and refuses an already-canonical view (DoubleNormalizationError).
  - Nothing is inferred; a dataset with no configured clock identity does not enter the research system.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AdmittedCorpus.canonical_data -> _timestamp_column -> normalize_view -> to_utc_series
- Called from: data_ingestion.corpus_store:AdmittedCorpus.normalize_source_frame, data_ingestion.corpus_store:AdmittedCorpus.to_source_rows, data_ingestion.corpus_store:build, features.market_calendar:CalendarSpec.to_utc_series, tools.feature_audit.h4_loader:load_h4_utc
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.corpus_store:AdmittedCorpus.canonical_data  (src/data_ingestion/corpus_store.py:542-596)
  542|     def canonical_data(self) -> bytes:
  543|         """The corpus as consumers see it: `timestamp` = canonical UTC, `source_timestamp` = the
  544|         cell as written in the file (audit / broker-time comparison only). Built ONCE from the
  545|         source bytes by the one normalizer (`clock_contract.normalize_view`).
  546| 
  547|         The rebuild is LINE-PRESERVING: blank lines, malformed rows and unparseable timestamp
  548|         cells pass through untouched, so every integrity defect the source has is still visible
  549|         to the downstream readers' own fail-closed checks (a pandas round-trip would silently
  550|         drop a mid-file blank line or normalize away a short row)."""
  551|         import pandas as pd
  552| 
  553|         if self.clock is None:
  554|             raise ClockProvenanceError(
  555|                 f"{self.path}: corpus was admitted without a clock; refusing to expose timestamps")
  556|         text = self.data.decode("utf-8-sig").replace("\r\n", "\n")
  557|         lines = text.split("\n")
  558|         hdr_i = next((i for i, ln in enumerate(lines) if ln.strip()), None)
  559|         if hdr_i is None:
  560|             raise CorpusStoreError(f"{self.path}: corpus has no header")
  561| 
  562|         def _fields(ln: str) -> list:
  563|             return next(_csv.reader([ln]))
  564| 
  565|         def _join(fs: list) -> str:
  566|             if any('"' in f or "," in f for f in fs):
  567|                 buf = _io.StringIO()
  568|                 _csv.writer(buf, lineterminator="").writerow(fs)
  569|                 return buf.getvalue()
  570|             return ",".join(fs)
  571| 
  572|         header = _fields(lines[hdr_i])
  573|         tcol = _timestamp_column(header)
  574|         tidx = header.index(tcol)
  575|         rows: list = []          # (line index, fields) for well-shaped data rows
  576|         for i in range(hdr_i + 1, len(lines)):
  577|             if not lines[i].strip():
  578|                 continue
  579|             fs = _fields(lines[i])
  580|             if len(fs) == len(header):
  581|                 rows.append((i, fs))
  582|         out_lines = list(lines)
  583|         out_lines[hdr_i] = _join(header + ["source_timestamp"])
  584|         cells = pd.Series([fs[tidx] for _, fs in rows], dtype=str)
  585|         if self.clock.is_identity or cells.empty:
  586|             canon = list(cells)                   # identity clock: values unchanged, never re-parsed
  587|         else:
  588|             parsed = pd.to_datetime(cells.str.strip(), errors="coerce")
  589|             good = parsed.notna()
  590|             conv = normalize_view(CLOCK_STATE_SOURCE, self.clock, parsed[good]).dt.strftime("%Y-%m-%d %H:%M:%S")
  591|             canon_s = cells.copy()
  592|             canon_s[good] = conv                  # unparseable cells stay as written -> downstream raises
  593|             canon = list(canon_s)
  594|         for (i, fs), c in zip(rows, canon):
  595|             out_lines[i] = _join(fs[:tidx] + [c] + fs[tidx + 1:] + [fs[tidx]])
  596|         return "\n".join(out_lines).encode("utf-8")

### data_ingestion.corpus_store:_timestamp_column  (src/data_ingestion/corpus_store.py:495-503)
  495| def _timestamp_column(columns: list) -> str:
  496|     """The single timestamp column of a corpus header (fail-closed on split date/time files)."""
  497|     low = {str(c).strip().lower(): c for c in columns}
  498|     for alias in OHLCV_TIMESTAMP_SINGLE_ALIASES:
  499|         if alias in low:
  500|             return low[alias]
  501|     raise CorpusStoreError(
  502|         f"corpus has no single timestamp column (looked for {OHLCV_TIMESTAMP_SINGLE_ALIASES}); "
  503|         f"split date+time files cannot be normalized to UTC by the clock contract")

### data_ingestion.clock_contract:normalize_view  (src/data_ingestion/clock_contract.py:232-238)
  232| def normalize_view(state: str, clock: ClockDef, ts):
  233|     """Normalize a SOURCE-state timestamp Series to canonical UTC. Refuses canonical input."""
  234|     if state != CLOCK_STATE_SOURCE:
  235|         raise DoubleNormalizationError(
  236|             f"timestamps are already {state!r}; they cannot be passed through source-clock "
  237|             f"normalization ({clock.clock_id}) again.")
  238|     return to_utc_series(ts, clock)

### data_ingestion.clock_contract:to_utc_series  (src/data_ingestion/clock_contract.py:205-220)
  205| def to_utc_series(ts, clock: ClockDef):
  206|     """Vectorized `to_utc_scalar` for a naive datetime64 pandas Series (index preserved)."""
  207|     import pandas as pd
  208| 
  209|     if getattr(ts.dt, "tz", None) is not None:
  210|         raise ClockNormalizationError("to_utc_series expects naive source-clock timestamps")
  211|     if clock.is_identity:
  212|         return ts
  213|     local = ts - clock.shift
  214|     try:
  215|         aware = local.dt.tz_localize(clock.timezone, ambiguous="raise", nonexistent="raise")
  216|     except Exception as exc:  # pytz/zoneinfo raise their own AmbiguousTimeError/NonExistentTimeError
  217|         raise ClockNormalizationError(
  218|             f"clock {clock.clock_id!r}: a source timestamp is ambiguous/nonexistent in {clock.timezone}: {exc}"
  219|         ) from exc
  220|     return aware.dt.tz_convert("UTC").dt.tz_localize(None)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
data_ingestion.ohlcv_schema.ClockProvenanceError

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


============================== PACKET B-0013 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0013 (tier B) - root data_ingestion.corpus_store:AdmittedCorpus.normalize_source_frame
- Intended behaviour (spec):
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AdmittedCorpus.normalize_source_frame -> AdmittedCorpus.calendar [i] -> AdmittedCorpus.provenance [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.corpus_store:AdmittedCorpus.normalize_source_frame  (src/data_ingestion/corpus_store.py:641-653)
  641|     def normalize_source_frame(self, df):
  642|         """The once-only guard, made reachable: a frame that is already canonical UTC cannot be
  643|         pushed through source-clock normalization again."""
  644|         if df.attrs.get("timestamp_clock") == CANONICAL_TIMEZONE:
  645|             raise DoubleNormalizationError(
  646|                 "frame is already canonical UTC; it cannot be normalized from the source clock again")
  647|         tcol = _timestamp_column(list(df.columns))
  648|         import pandas as pd
  649| 
  650|         out = df.copy()
  651|         out[tcol] = normalize_view(CLOCK_STATE_SOURCE, self.clock, pd.to_datetime(out[tcol]))
  652|         out.attrs["timestamp_clock"] = CANONICAL_TIMEZONE
  653|         return out

### data_ingestion.corpus_store:AdmittedCorpus.provenance  (src/data_ingestion/corpus_store.py:661-684)
  661|     def provenance(self) -> dict:
  662|         """The identity block every artifact derived from this corpus should carry."""
  663|         return {
  664|             "corpus_identity": self.identity,
  665|             "dataset_id": self.dataset_id,
  666|             "corpus_sha256": self.sha256,
  667|             "corpus_path": Path(self.path).as_posix(),
  668|             "requested_path": Path(self.requested_path).as_posix(),
  669|             "rewritten": self.rewritten,
  670|             "bound": self.bound,
  671|             "instrument": self.instrument,
  672|             "timeframe": self.timeframe,
  673|             "n_rows": self.n_rows,
  674|             "start": self.start,
  675|             "end": self.end,
  676|             "source_start": self.source_start,
  677|             "source_end": self.source_end,
  678|             "timestamp_clock": CANONICAL_TIMEZONE,
  679|             "clock": ({**self.clock.describe(), "origin": self.clock_origin}
  680|                       if self.clock else None),
  681|             "sequence_checked": self.sequence_checked,
  682|             "admission_decision": self.admission_decision,
  683|             "authority": "data_ingestion.corpus_store.load",
  684|         }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:_timestamp_column  src/data_ingestion/corpus_store.py:495  `def _timestamp_column(columns: list) -> str:`  - The single timestamp column of a corpus header (fail-closed on split date/time files).
- data_ingestion.clock_contract:normalize_view  src/data_ingestion/clock_contract.py:232  `def normalize_view(state: str, clock: ClockDef, ts):`  - Normalize a SOURCE-state timestamp Series to canonical UTC. Refuses canonical input.
- features.market_calendar:calendar_for_instrument  src/features/market_calendar.py:107  `def calendar_for_instrument(symbol: Optional[str]) -> CalendarSpec:`
TRIVIAL (omitted, <= 4 lines): AdmittedCorpus.calendar

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.describe[9], data_ingestion.clock_contract.DoubleNormalizationError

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


============================== PACKET B-0019 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0019 (tier B) - root data_ingestion.dataset_integrity:_scan
- Intended behaviour (spec):
  [data_ingestion.dataset_integrity] (authority: src/data_ingestion/dataset_integrity.py module docstring; F-039)
  - Whole-dataset SEQUENCE integrity: path consistency ({symbol}_{timeframe}.csv under a canonical root), duplicate timestamps, strictly increasing order, no future timestamps, MODAL inter-bar delta == timeframe (mode, not mean), missing-candle THRESHOLD gate.
  - Small gaps are reported (not raised); large corruption (missing > max_missing_pct, single gap > max_single_gap_candles, gap span > max_gap_span_minutes) raises DatasetIntegrityError.
  - ohlcv_schema owns single-ROW correctness; this module owns whole-SEQUENCE correctness. HARD violations raise DatasetIntegrityError; a fingerprint report is written per file.
  - validate_dataset is a pre-flight gate NOT run by every CandleLoader.stream() consumer (F-039).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _scan -> _universe_cli [i] -> validate_universe -> _max_decision -> _write_universe
- Called from: runtime.backtest_v2:MultiInstrumentRunner.run_all
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.dataset_integrity:_scan  (src/data_ingestion/dataset_integrity.py:854-874)
  854| def _scan(data_dir: str) -> int:
  855|     """Report-only sweep (P0 recon). Never raises; prints a per-file summary and
  856|     returns the number of files with HARD violations."""
  857|     root = Path(data_dir)
  858|     files = sorted(root.glob("*.csv"))
  859|     if not files:
  860|         print(f"No *.csv files under {root}")
  861|         return 0
  862|     violations = 0
  863|     for fp in files:
  864|         rep = validate_dataset(str(fp), write_report=False, raise_on_fail=False)
  865|         sev = rep["severity"]
  866|         if rep["decision"] == "REJECT":
  867|             violations += 1
  868|         safe_print(f"  [{sev:<5}] {fp.name:<28} {rep['decision']:<8} "
  869|                    f"rows={rep.get('rows', 0)} "
  870|                    f"miss={rep.get('missing_pct', 0):.2%} "
  871|                    + ("| " + "; ".join(rep["hard_failures"]) if rep["hard_failures"] else "")
  872|                    + ("  (warn: " + "; ".join(rep["warnings"]) + ")" if rep["warnings"] else ""))
  873|     safe_print(f"\n{len(files)} file(s) scanned, {violations} with HARD violations.")
  874|     return violations

### data_ingestion.dataset_integrity:_universe_cli  (src/data_ingestion/dataset_integrity.py:877-891)
  877| def _universe_cli(data_dir: str) -> int:
  878|     """Cross-file (L3) report. Prints duplicate/overlap summary; returns the number
  879|     of exact-duplicate groups (→ exit 1 if any)."""
  880|     res = validate_universe(data_dir)
  881|     rep = res["report"]
  882|     s = rep["summary"]
  883|     safe_print(f"  files={s['n_files']} approve={s['n_approve']} warn={s['n_warn']} "
  884|                f"reject={s['n_reject']} dup_groups={s['n_duplicate_groups']} "
  885|                f"overlaps={s['n_overlaps']}")
  886|     for d in rep["exact_duplicates"]:
  887|         safe_print(f"  [FATAL] exact duplicate {d['files']} -- {d['resolution']}")
  888|     for o in rep["overlaps"]:
  889|         safe_print(f"  [WARN ] overlap {o['symbol']} {o['files']} {o['overlap_window']}")
  890|     safe_print(f"\n  universe report -> {_REPORT_DIR / 'universe.json'}")
  891|     return s["n_duplicate_groups"]

### data_ingestion.dataset_integrity:validate_universe  (src/data_ingestion/dataset_integrity.py:730-840)
  730| def validate_universe(data_dir: str, *, write_report: bool = True) -> dict:
  731|     """Cross-file (L3) intelligence over a data directory. Runs the per-file
  732|     validator (L1/L2) for each CSV, then computes cross-file findings:
  733| 
  734|       • exact-duplicate SHA-256 groups → HARD REJECT every member (acts on the
  735|         hash FACT only — no winner selection, no filename interpretation). Governed
  736|         by `duplicate_resolution_mode` (only `reject_all` implemented).
  737|       • same-instrument overlapping date ranges → WARN (ambiguous: could be an
  738|         intended shard/extension or an accidental copy — never blocks).
  739| 
  740|     Returns {"report": <universe dict>, "decisions": {filepath: decision}}. The
  741|     effective per-file decision is the most-severe of its L1/L2 result and any L3
  742|     finding. Never raises (advisory by design, except the exact-dup REJECT)."""
  743|     cfg = _cfg()
  744|     mode = str(require_all(
  745|         cfg, ["duplicate_resolution_mode"],
  746|         section_name="dataset_integrity", consumer="validate_universe",
  747|     )["duplicate_resolution_mode"])
  748|     if mode != "reject_all":
  749|         logger.warning(
  750|             "duplicate_resolution_mode '%s' not implemented — using 'reject_all'.", mode
  751|         )
  752|         mode = "reject_all"
  753| 
  754|     files = sorted(Path(data_dir).glob("*.csv"))
  755|     per_file: list[dict] = []
  756|     decisions: dict[str, str] = {}
  757|     by_hash: dict[str, list[str]] = {}
  758|     by_symbol: dict[str, list[tuple[str, Optional[str], Optional[str]]]] = {}
  759| 
  760|     for fp in files:
  761|         rep = validate_dataset(str(fp), write_report=write_report, raise_on_fail=False)
  762|         symbol, _tf = _parse_symbol_tf(fp)        # single filename parser
  763|         decisions[str(fp)] = rep.get("decision", DatasetDecision.APPROVE.value)
  764|         per_file.append({
  765|             "name": fp.name, "symbol": symbol, "file_hash": rep.get("file_hash"),
  766|             "first_timestamp": rep.get("first_timestamp"),
  767|             "last_timestamp": rep.get("last_timestamp"),
  768|             "rows": rep.get("rows", 0), "decision": rep.get("decision"),
  769|             "stats": rep.get("stats"),
  770|         })
  771|         fh = rep.get("file_hash")
  772|         if fh:
  773|             by_hash.setdefault(fh, []).append(str(fp))
  774|         if symbol:
  775|             by_symbol.setdefault(symbol, []).append(
  776|                 (str(fp), rep.get("first_timestamp"), rep.get("last_timestamp"))
  777|             )
  778| 
  779|     # ── exact-duplicate groups (HARD REJECT all) ───────────────────────────────
  780|     exact_duplicates: list[dict] = []
  781|     warnings: list[str] = []
  782|     for fh, group in by_hash.items():
  783|         if len(group) > 1:
  784|             names = [Path(g).name for g in group]
  785|             exact_duplicates.append({
  786|                 "file_hash": fh, "files": names, "severity": "FATAL",
  787|                 "resolution": "manual resolution required",
  788|             })
  789|             for g in group:
  790|                 decisions[g] = _max_decision(decisions[g], DatasetDecision.REJECT.value)
  791|             msg = f"identical SHA-256 across {names} — REJECT all ({mode})"
  792|             warnings.append(msg)
  793|             logger.error("[universe] %s", msg)
  794| 
  795|     # ── same-instrument overlapping periods (WARN) ─────────────────────────────
  796|     overlaps: list[dict] = []
  797|     for sym, items in by_symbol.items():
  798|         dated = [(f, datetime.fromisoformat(a), datetime.fromisoformat(b))
  799|                  for f, a, b in items if a and b]
  800|         for i in range(len(dated)):
  801|             for j in range(i + 1, len(dated)):
  802|                 f1, a1, b1 = dated[i]
  803|                 f2, a2, b2 = dated[j]
  804|                 lo, hi = max(a1, a2), min(b1, b2)
  805|                 if lo <= hi:
  806|                     overlaps.append({
  807|                         "symbol": sym,
  808|                         "files": [Path(f1).name, Path(f2).name],
  809|                         "overlap_window": [lo.isoformat(), hi.isoformat()],
  810|                         "severity": "WARN",
  811|                     })
  812|                     for f in (f1, f2):
  813|                         decisions[f] = _max_decision(decisions[f], DatasetDecision.WARN.value)
  814|                     warnings.append(
  815|                         f"{sym}: {Path(f1).name} and {Path(f2).name} overlap "
  816|                         f"{lo.isoformat()}..{hi.isoformat()}"
  817|                     )
  818| 
  819|     vals = list(decisions.values())
  820|     summary = {
  821|         "n_files": len(files),
  822|         "n_approve": sum(1 for v in vals if v == "APPROVE"),
  823|         "n_warn": sum(1 for v in vals if v == "WARN"),
  824|         "n_reject": sum(1 for v in vals if v == "REJECT"),
  825|         "n_duplicate_groups": len(exact_duplicates),
  826|         "n_overlaps": len(overlaps),
  827|     }
  828|     report = {
  829|         "files": per_file,
  830|         "exact_duplicates": exact_duplicates,
  831|         "overlaps": overlaps,
  832|         "warnings": warnings,
  833|         "duplicate_resolution_mode": mode,
  834|         "summary": summary,
  835|         "universe_validator_version": UNIVERSE_VALIDATOR_VERSION,
  836|         "evaluated_at": _utcnow_naive().isoformat() + "Z",
  837|     }
  838|     if write_report:
  839|         _write_universe(report)
  840|     return {"report": report, "decisions": decisions}

### data_ingestion.dataset_integrity:_write_universe  (src/data_ingestion/dataset_integrity.py:843-850)
  843| def _write_universe(report: dict) -> None:
  844|     _REPORT_DIR.mkdir(parents=True, exist_ok=True)
  845|     out = _REPORT_DIR / "universe.json"
  846|     try:
  847|         with open(out, "w", encoding="utf-8") as f:
  848|             json.dump(report, f, indent=2, sort_keys=True)
  849|     except OSError as exc:
  850|         logger.warning("Could not write universe report %s: %s", out, exc)
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- data_ingestion.dataset_integrity:_cfg  src/data_ingestion/dataset_integrity.py:256  `def _cfg() -> dict:`
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- data_ingestion.dataset_integrity:_parse_symbol_tf  src/data_ingestion/dataset_integrity.py:496  `def _parse_symbol_tf(path: Path) -> tuple[Optional[str], Optional[str]]:`  - `BTCUSDT_M15.csv` → ("BTCUSDT", "M15"). Last underscore splits symbol/tf.
- data_ingestion.dataset_integrity:_utcnow_naive  src/data_ingestion/dataset_integrity.py:64  `def _utcnow_naive() -> datetime:`  - Naive UTC 'now' (parsed CSV timestamps are tz-naive, assumed UTC).
TRIVIAL (omitted, <= 4 lines): _max_decision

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



============================== PACKET C-0163 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0163 (tier C) - root retrieval.index_store:IndexStore.build
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): IndexStore.build -> IndexStore._file_fingerprint -> classify_status -> IndexStore._chunk_to_row -> tokenize -> IndexStore._term_freqs -> IndexStore._load_registry_records -> IndexStore._write_jsonl
- Called from: retrieval.lexical:LexicalIndex.search

CODE (only these functions are under review; STUBS are context only)
### retrieval.index_store:IndexStore.build  (src/retrieval/index_store.py:91-169)
   91|     def build(self, *, rebuild: bool = False) -> IndexBuildReport:
   92|         """Discover → chunk → write JSONL → project Parquet → write manifest."""
   93|         t0 = time.time()
   94|         index_dir = self.config.index_dir
   95|         index_dir.mkdir(parents=True, exist_ok=True)
   96| 
   97|         prev_manifest = self._load_manifest() if not rebuild else {}
   98|         file_fps = prev_manifest.get("files", {}) if isinstance(prev_manifest, dict) else {}
   99| 
  100|         docs = self.corpus.discover()
  101|         chunk_rows: list[dict[str, Any]] = []
  102|         posting_rows: list[dict[str, Any]] = []
  103|         new_files: dict[str, dict[str, Any]] = {}
  104|         skipped = 0
  105| 
  106|         for doc in docs:
  107|             rel = doc.metadata.get("filepath") or str(
  108|                 doc.path.relative_to(self.config.repo_root).as_posix()
  109|             )
  110|             fp = self._file_fingerprint(doc.path, doc.content_sha)
  111|             new_files[rel] = fp
  112|             if not rebuild and file_fps.get(rel) == fp:
  113|                 skipped += 1
  114|                 # Still need prior chunks for a full rewrite of streams when
  115|                 # doing incremental: for v1 we rebuild streams from scratch
  116|                 # each call but skip re-reading unchanged files' chunk work
  117|                 # only when rebuild=False AND we keep prior chunk dump.
  118|                 # Simpler contract: always rewrite streams from current docs;
  119|                 # fingerprint is recorded for future true delta builds.
  120|                 pass
  121| 
  122|             status = classify_status(doc.content)
  123|             chunks = self.chunker.chunk(doc)
  124|             for ch in chunks:
  125|                 row = self._chunk_to_row(ch, doc, status)
  126|                 chunk_rows.append(row)
  127|                 for term, tf in self._term_freqs(ch.text).items():
  128|                     posting_rows.append(
  129|                         {"term": term, "chunk_id": row["chunk_id"], "tf": tf}
  130|                     )
  131| 
  132|         record_rows = self._load_registry_records()
  133| 
  134|         chunks_path = self.config.chunks_jsonl()
  135|         postings_path = self.config.postings_jsonl()
  136|         records_path = self.config.records_jsonl()
  137| 
  138|         self._write_jsonl(chunks_path, chunk_rows)
  139|         self._write_jsonl(postings_path, posting_rows)
  140|         self._write_jsonl(records_path, record_rows)
  141| 
  142|         self._project_parquet(chunks_path)
  143|         self._project_parquet(postings_path)
  144|         self._project_parquet(records_path)
  145| 
  146|         manifest = {
  147|             "version": 1,
  148|             "built_at": time.time(),
  149|             "rebuild": rebuild,
  150|             "docs": len(docs),
  151|             "chunks": len(chunk_rows),
  152|             "records": len(record_rows),
  153|             "postings": len(posting_rows),
  154|             "files": new_files,
  155|         }
  156|         self.config.index_manifest().write_text(
  157|             json.dumps(manifest, indent=2, sort_keys=True) + "\n",
  158|             encoding="utf-8",
  159|         )
  160| 
  161|         return IndexBuildReport(
  162|             docs=len(docs),
  163|             chunks=len(chunk_rows),
  164|             records=len(record_rows),
  165|             postings=len(posting_rows),
  166|             skipped_unchanged=skipped,
  167|             elapsed_s=round(time.time() - t0, 3),
  168|             index_dir=str(index_dir),
  169|         )

### retrieval.index_store:IndexStore._file_fingerprint  (src/retrieval/index_store.py:326-335)
  326|     def _file_fingerprint(path: Path, content_sha: str) -> dict[str, Any]:
  327|         try:
  328|             st = path.stat()
  329|             return {
  330|                 "size": st.st_size,
  331|                 "mtime_ns": st.st_mtime_ns,
  332|                 "sha256": content_sha,
  333|             }
  334|         except OSError:
  335|             return {"sha256": content_sha}

### retrieval.truth_tier:classify_status  (src/retrieval/truth_tier.py:254-292)
  254| def classify_status(text: str) -> StatusAssignment:
  255|     """Extract a lifecycle status from chunk text using anchored surface markers.
  256| 
  257|     Defaults to LIVE. A non-LIVE status requires positive evidence, and the
  258|     matched text is returned so the demotion is auditable. When markers
  259|     disagree the result is CONFLICTED -- surfaced for a human, never resolved
  260|     here (6.2 rule 3: never silently resolve a conflict).
  261| 
  262|     This is a *surface-marker* reader, not a semantic judge. It can be wrong;
  263|     that is why `status_evidence` travels with every assignment.
  264|     """
  265|     if not text:
  266|         return StatusAssignment(status="LIVE")
  267| 
  268|     found: dict[str, str] = {}
  269|     for label, pattern in _STATUS_PATTERNS:
  270|         match = pattern.search(text)
  271|         if not match:
  272|             continue
  273|         status = match.group(1).upper() if label.startswith("__") else label
  274|         found.setdefault(status, match.group(0).strip()[:120])
  275| 
  276|     if not found:
  277|         return StatusAssignment(status="LIVE")
  278| 
  279|     markers = tuple(sorted(found))
  280|     # OPEN/CLOSED/RESOLVED are progress states and coexist legitimately with a
  281|     # demotion marker; only a clash between two *demoting* states is a conflict.
  282|     demoting = [s for s in markers if s in NON_LIVE_STATUSES]
  283|     if len(demoting) > 1:
  284|         return StatusAssignment(
  285|             status="CONFLICTED",
  286|             status_evidence="; ".join(found[s] for s in demoting),
  287|             markers_found=markers,
  288|         )
  289|     chosen = demoting[0] if demoting else markers[0]
  290|     return StatusAssignment(
  291|         status=chosen, status_evidence=found[chosen], markers_found=markers
  292|     )

### retrieval.index_store:IndexStore._chunk_to_row  (src/retrieval/index_store.py:185-234)
  185|     def _chunk_to_row(self, ch: Chunk, doc: Document, status) -> dict[str, Any]:
  186|         text = ch.text
  187|         conf = ""
  188|         validated = ""
  189|         revalidate = ""
  190|         # Carry findings confidence markers when present in the chunk text.
  191|         m_conf = re.search(
  192|             r"(?im)^\s*\**\s*Confidence\s*\**\s*[:|]\s*\**\s*([^\n*|]+)",
  193|             text,
  194|         )
  195|         if m_conf:
  196|             conf = m_conf.group(1).strip()
  197|         m_val = re.search(
  198|             r"(?im)^\s*\**\s*Validated\s*\**\s*[:|]\s*\**\s*([^\n*|]+)",
  199|             text,
  200|         )
  201|         if m_val:
  202|             validated = m_val.group(1).strip()
  203|         m_re = re.search(
  204|             r"(?im)^\s*\**\s*Revalidate-by\s*\**\s*[:|]\s*\**\s*([^\n*|]+)",
  205|             text,
  206|         )
  207|         if m_re:
  208|             revalidate = m_re.group(1).strip()
  209| 
  210|         ids = extract_ids(text)
  211|         symbols = ch.metadata.get("symbols") or doc.metadata.get("symbols", "")
  212|         filepath = ch.metadata.get("filepath") or doc.metadata.get("filepath", "")
  213|         content_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
  214|         tokens = tokenize(text)
  215|         return {
  216|             "chunk_id": ch.chunk_id,
  217|             "filepath": filepath,
  218|             "start_line": int(ch.start_line),
  219|             "end_line": int(ch.end_line),
  220|             "text": text,
  221|             "content_sha": content_sha,
  222|             "truth_class": getattr(doc, "truth_class", ch.domain),
  223|             "authority_rank": int(getattr(doc, "authority_rank", 99)),
  224|             "tier_rule": getattr(doc, "tier_rule", ch.metadata.get("tier_rule", "")),
  225|             "lifecycle_status": status.status,
  226|             "status_evidence": status.status_evidence,
  227|             "heading": ch.heading or "",
  228|             "symbols": symbols,
  229|             "ids": ",".join(ids),
  230|             "confidence": conf,
  231|             "validated": validated,
  232|             "revalidate_by": revalidate,
  233|             "token_count": len(tokens),
  234|         }

### retrieval.index_store:IndexStore._load_registry_records  (src/retrieval/index_store.py:242-293)
  242|     def _load_registry_records(self) -> list[dict[str, Any]]:
  243|         rows: list[dict[str, Any]] = []
  244|         for rel in self.config.registry_sources:
  245|             path = self.config.repo_root / rel
  246|             if not path.is_file():
  247|                 continue
  248|             try:
  249|                 raw = path.read_text(encoding="utf-8", errors="replace")
  250|             except OSError:
  251|                 continue
  252|             for i, line in enumerate(raw.splitlines(), 1):
  253|                 line = line.strip()
  254|                 if not line:
  255|                     continue
  256|                 try:
  257|                     obj = json.loads(line)
  258|                 except json.JSONDecodeError:
  259|                     continue
  260|                 if not isinstance(obj, dict):
  261|                     continue
  262|                 rid = str(
  263|                     obj.get("id")
  264|                     or obj.get("finding_id")
  265|                     or obj.get("script_id")
  266|                     or obj.get("hypothesis_id")
  267|                     or f"{path.name}:{i}"
  268|                 )
  269|                 status = str(
  270|                     obj.get("status")
  271|                     or obj.get("lifecycle")
  272|                     or obj.get("lifecycle_status")
  273|                     or "UNKNOWN"
  274|                 ).upper()
  275|                 rows.append(
  276|                     {
  277|                         "id": rid,
  278|                         "type": path.stem,
  279|                         "status": status,
  280|                         "confidence": str(obj.get("confidence", obj.get("Confidence", ""))),
  281|                         "conclusion": str(
  282|                             obj.get("conclusion")
  283|                             or obj.get("summary")
  284|                             or obj.get("title")
  285|                             or obj.get("description")
  286|                             or ""
  287|                         )[:2000],
  288|                         "filepath": rel,
  289|                         "source_line": i,
  290|                         "raw_json": json.dumps(obj, sort_keys=True)[:8000],
  291|                     }
  292|                 )
  293|         return rows
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.index_store:IndexStore._load_manifest  src/retrieval/index_store.py:316  `def _load_manifest(self) -> dict[str, Any]:`
- retrieval.index_store:IndexStore._project_parquet  src/retrieval/index_store.py:301  `def _project_parquet(self, src: Path) -> None:`
- retrieval.corpus:CorpusDiscoverer.discover  src/retrieval/corpus.py:77  `def discover(self) -> list[Document]:`  - Walk the repository and return all indexable documents.
- retrieval.chunking:Chunker.chunk  src/retrieval/chunking.py:68  `def chunk(self, doc: Document) -> list[Chunk]:`  - Chunk a single document into semantically-meaningful pieces.
- retrieval.config:RetrievalConfig.chunks_jsonl  src/retrieval/config.py:125  `def chunks_jsonl(self) -> Path:`  - System-of-record chunk stream (JSONL, per repo convention).
- retrieval.config:RetrievalConfig.postings_jsonl  src/retrieval/config.py:129  `def postings_jsonl(self) -> Path:`  - Inverted-index posting stream (term, chunk_id, tf).
- retrieval.config:RetrievalConfig.records_jsonl  src/retrieval/config.py:133  `def records_jsonl(self) -> Path:`  - Typed registry records (findings, script registry, ...).
- retrieval.config:RetrievalConfig.index_manifest  src/retrieval/config.py:137  `def index_manifest(self) -> Path:`  - Per-source-file fingerprints, enabling real incremental indexing.
- retrieval.truth_tier:extract_ids  src/retrieval/truth_tier.py:317  `def extract_ids(text: str, limit: int = 40) -> tuple[str, ...]:`  - Extract governed ids (F-/FM-/SEM-/CC-/CT-/MC-...) from chunk text.
TRIVIAL (omitted, <= 4 lines): tokenize, IndexStore._term_freqs, IndexStore._write_jsonl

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


============================== PACKET C-0164 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0164 (tier C) - root retrieval.index_store:IndexStore.build
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): IndexStore._project_parquet -> parquet_available -> compact_jsonl -> _scan_source -> _ColumnProbe.__init__ -> _build_plan -> _kind_name -> _ColumnProbe.policy [i]
- Called from: research.evidence.driver:_load_cols, research.evidence.driver:run, research.sujan_manipulation.parquet_check:cross_check, retrieval.index_store:IndexStore.build, runtime.bar_structure_snapshot:BarStructureEmitter.close

CODE (only these functions are under review; STUBS are context only)
### retrieval.index_store:IndexStore._project_parquet  (src/retrieval/index_store.py:301-314)
  301|     def _project_parquet(self, src: Path) -> None:
  302|         if not src.exists() or src.stat().st_size == 0:
  303|             return
  304|         try:
  305|             from utils.parquet_store import compact_jsonl, parquet_available
  306|         except ImportError:
  307|             return
  308|         if not parquet_available():
  309|             return
  310|         try:
  311|             compact_jsonl(src, verify=False)
  312|         except Exception:
  313|             # Projection is optional; JSONL remains SoR.
  314|             return

### utils.parquet_store:compact_jsonl  (src/utils/parquet_store.py:442-524)
  442| def compact_jsonl(
  443|     src: "Path | str",
  444|     dest: "Path | str | None" = None,
  445|     *,
  446|     partition_by: "str | None" = None,
  447|     skip_predicate: "Callable[[dict], bool] | None" = None,
  448|     compression: str = "zstd",
  449|     verify: bool = False,
  450| ) -> dict:
  451|     """Build a Parquet projection of *src*. Returns the manifest.
  452| 
  453|     `partition_by` splits output into `<dest>/<key>=<value>/part-0.parquet` subdirectories
  454|     so a reader can skip whole files; the partition column is ALSO retained in-file so the
  455|     projection stays self-describing. `skip_predicate(rec) -> True` drops a record from the
  456|     projection entirely (used for the `run_header` line in `opportunities.jsonl`).
  457| 
  458|     `verify=True` re-reads the projection and compares every reconstructed record against
  459|     the source. That comparison is what makes "lossless" a fact rather than a claim.
  460|     """
  461|     if not _PARQUET_AVAILABLE:
  462|         raise RuntimeError(
  463|             f"pyarrow is required to build a Parquet projection: {_PARQUET_IMPORT_ERROR}. "
  464|             "Install it with `pip install tradelatest[parquet]`."
  465|         )
  466|     src = Path(src)
  467|     if not src.exists():
  468|         raise FileNotFoundError(src)
  469|     out = Path(dest) if dest is not None else projection_path(src)
  470| 
  471|     scan = _scan_source(src, skip_predicate)
  472|     plan = _build_plan(scan)
  473|     if not plan:
  474|         raise ValueError(f"{src} produced no columns (empty or unparseable)")
  475| 
  476|     _rmtree(out)
  477|     writer = _PartitionedWriter(out, _arrow_schema(plan), partition_by, compression)
  478|     buf: list[dict] = []
  479|     written = 0
  480|     try:
  481|         for rec in iter_jsonl(src):
  482|             if not isinstance(rec, dict):
  483|                 continue
  484|             if skip_predicate is not None and skip_predicate(rec):
  485|                 continue
  486|             buf.append(rec)
  487|             if len(buf) >= _CHUNK_ROWS:
  488|                 writer.write(buf, plan)
  489|                 written += len(buf)
  490|                 buf = []
  491|         if buf:
  492|             writer.write(buf, plan)
  493|             written += len(buf)
  494|     finally:
  495|         partitions = writer.close()
  496| 
  497|     manifest = {
  498|         "manifest_version": MANIFEST_VERSION,
  499|         "source_path": src.name,
  500|         "source": _fingerprint(src, with_hash=True),
  501|         "rows": written,
  502|         "columns": plan,
  503|         "partition_by": partition_by,
  504|         "partitions": partitions,
  505|         "compression": compression,
  506|         "layout": "dataset" if partition_by else "file",
  507|         "bytes_in": src.stat().st_size,
  508|         "bytes_out": _tree_size(out),
  509|     }
  510|     def _persist() -> None:
  511|         manifest_path(src).write_text(
  512|             json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
  513|         )
  514| 
  515|     # `verify_projection` reads the manifest off disk (projection_status -> _load_manifest),
  516|     # so it cannot run before the first write. The SECOND write is the point: previously
  517|     # `verified` was attached only to the returned in-memory dict, so a MISMATCHed projection
  518|     # left an on-disk manifest byte-indistinguishable from a verified one -- a failed check
  519|     # was indistinguishable from an absent one (the F-056/F-079/F-083/F-085 silent-gap class).
  520|     _persist()
  521|     if verify:
  522|         manifest["verified"] = verify_projection(src, skip_predicate=skip_predicate)
  523|         _persist()
  524|     return manifest

### utils.parquet_store:_scan_source  (src/utils/parquet_store.py:234-251)
  234| def _scan_source(src: Path, skip_predicate: "Callable[[dict], bool] | None") -> dict:
  235|     """Full pass over *src* deciding the column policy for every key."""
  236|     probes: dict[str, _ColumnProbe] = {}
  237|     child_probes: dict[str, dict[str, _ColumnProbe]] = {}
  238|     rows = 0
  239|     for rec in iter_jsonl(src):
  240|         if not isinstance(rec, dict):
  241|             continue
  242|         if skip_predicate is not None and skip_predicate(rec):
  243|             continue
  244|         rows += 1
  245|         for k, v in rec.items():
  246|             probes.setdefault(k, _ColumnProbe()).observe(v)
  247|             if isinstance(v, dict):
  248|                 bucket = child_probes.setdefault(k, {})
  249|                 for ck, cv in v.items():
  250|                     bucket.setdefault(ck, _ColumnProbe()).observe(cv)
  251|     return {"rows": rows, "probes": probes, "child_probes": child_probes}

### utils.parquet_store:_ColumnProbe.__init__  (src/utils/parquet_store.py:164-178)
  164|     def __init__(self) -> None:
  165|         self.rows_present = 0
  166|         self.explicit_null = False
  167|         self.scalar_kinds: set[str] = set()
  168|         self.saw_dict = False
  169|         self.saw_list = False
  170|         self.numeric_list_only = True
  171|         self.dict_keysets: set[tuple] = set()
  172|         self.dict_scalar_only = True
  173|         # Key ORDER of flattened dicts is load-bearing: replay_memory_engine builds its
  174|         # feature vector with `features_dict.values()`, so re-emitting the same keys in a
  175|         # different order silently scrambles the vector. Track first-seen order, and
  176|         # whether every occurrence agreed on it.
  177|         self.dict_key_orders: set[tuple] = set()
  178|         self.first_key_order: "tuple | None" = None

### utils.parquet_store:_build_plan  (src/utils/parquet_store.py:254-286)
  254| def _build_plan(scan: dict) -> dict:
  255|     """Turn probes into a serialisable column plan (the manifest's `columns` block)."""
  256|     rows = scan["rows"]
  257|     plan: dict[str, dict] = {}
  258|     for key, probe in scan["probes"].items():
  259|         policy = probe.policy()
  260|         # Three null regimes, and a reader MUST be told which one it is looking at:
  261|         #   always present            -> a null column value is an explicit JSON null
  262|         #   sometimes absent, never null -> a null column value means the key was absent
  263|         #   both                      -> ambiguous, so carry a presence mask
  264|         always_present = probe.rows_present == rows
  265|         entry: dict[str, Any] = {
  266|             "policy": policy,
  267|             "always_present": always_present,
  268|             "mask": not always_present and probe.explicit_null,
  269|         }
  270|         if policy == _FLATTEN:
  271|             children = scan["child_probes"].get(key, {})
  272|             # SOURCE order, never sorted — see _ColumnProbe.dict_key_orders for why.
  273|             order = list(probe.first_key_order or sorted(children.keys()))
  274|             entry["children"] = order
  275|             entry["key_order_stable"] = len(probe.dict_key_orders) <= 1
  276|             entry["child_types"] = {ck: _kind_name(children[ck]) for ck in order if ck in children}
  277|             # The parent dict itself can be absent; its children cannot express that.
  278|             entry["mask"] = not always_present
  279|             # ...nor can they express a parent that is present but explicitly null: it
  280|             # flattens to the same all-null children a real all-null dict produces. That is
  281|             # the third null regime named above, and it needs its own bit.
  282|             entry["null_mask"] = probe.explicit_null
  283|         elif policy == _SCALAR:
  284|             entry["type"] = _kind_name(probe)
  285|         plan[key] = entry
  286|     return plan

### utils.parquet_store:_kind_name  (src/utils/parquet_store.py:223-231)
  223| def _kind_name(probe: _ColumnProbe) -> str:
  224|     kinds = probe.scalar_kinds
  225|     if kinds <= {"bool"} and kinds:
  226|         return "bool"
  227|     if kinds <= {"int"} and kinds:
  228|         return "int64"
  229|     if kinds <= {"float"} and kinds:
  230|         return "float64"
  231|     return "string"

### utils.parquet_store:_ColumnProbe.policy  (src/utils/parquet_store.py:202-220)
  202|     def policy(self) -> str:
  203|         """Resolve to one column policy. Ambiguity always degrades to lossless JSON text."""
  204|         if sum([self.saw_dict, self.saw_list, bool(self.scalar_kinds)]) > 1:
  205|             return _JSON
  206|         if self.saw_dict:
  207|             # Flattening is only safe (and only enables pruning) when every occurrence
  208|             # carries the SAME keys and every leaf is a scalar.
  209|             if len(self.dict_keysets) == 1 and self.dict_scalar_only:
  210|                 return _FLATTEN
  211|             return _JSON
  212|         if self.saw_list:
  213|             return _LIST_F64 if self.numeric_list_only else _JSON
  214|         kinds = self.scalar_kinds
  215|         if not kinds:
  216|             return _SCALAR  # all-null (or always-absent) column
  217|         if kinds <= {"bool"} or kinds <= {"int"} or kinds <= {"float"} or kinds <= {"str"}:
  218|             return _SCALAR
  219|         # int+float in one column would silently coerce ints to floats -> not round-trippable.
  220|         return _JSON
STUBS (callees outside this flow - signature + first docstring line only)
- utils.parquet_store:projection_path  src/utils/parquet_store.py:89  `def projection_path(src: "Path | str") -> Path:`  - Sidecar location for *src*: `foo.jsonl` -> `foo.parquet` (file or dataset dir).
- utils.parquet_store:_rmtree  src/utils/parquet_store.py:425  `def _rmtree(path: Path) -> None:`
- utils.parquet_store:_PartitionedWriter.__init__  src/utils/parquet_store.py:387  `def __init__(self, root: Path, schema, partition_by: "str | None", compression: str) -> None:`
- utils.parquet_store:_arrow_schema  src/utils/parquet_store.py:298  `def _arrow_schema(plan: dict):`
- utils.jsonl_writer:iter_jsonl  src/utils/jsonl_writer.py:54  `def iter_jsonl(path: "Path | str") -> Iterator[dict]:`  - Stream well-formed JSON lines (memory-friendly for large ledgers).
- utils.parquet_store:_fingerprint  src/utils/parquet_store.py:113  `def _fingerprint(path: Path, *, with_hash: bool) -> dict:`
- utils.parquet_store:_tree_size  src/utils/parquet_store.py:434  `def _tree_size(path: Path) -> int:`
- utils.parquet_store:manifest_path  src/utils/parquet_store.py:94  `def manifest_path(src: "Path | str") -> Path:`  - Sidecar manifest for *src*: `foo.jsonl` -> `foo.parquet.manifest.json`.
- utils.parquet_store:verify_projection  src/utils/parquet_store.py:694  `def verify_projection(`  - Compare the projection record-for-record against the source. The correctness gate.
TRIVIAL (omitted, <= 4 lines): parquet_available

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.observe[3]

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


============================== PACKET C-0165 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0165 (tier C) - root retrieval.lexical:_as_float
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _as_float -> LexicalIndex._record_matches [i]
- Called from: retrieval.lexical:LexicalIndex._lookup_records_parquet, retrieval.lexical:LexicalIndex.lookup_records

CODE (only these functions are under review; STUBS are context only)
### retrieval.lexical:_as_float  (src/retrieval/lexical.py:80-86)
   80| def _as_float(value: Any, default: float = 0.0) -> float:
   81|     if value is None or value == "":
   82|         return default
   83|     try:
   84|         return float(value)
   85|     except (TypeError, ValueError):
   86|         return default

### retrieval.lexical:LexicalIndex._record_matches  (src/retrieval/lexical.py:1089-1095)
 1089|     def _record_matches(row: dict[str, Any], q_ids: set[str], q_lower: str) -> bool:
 1090|         rid = _as_str(row.get("id"), "")
 1091|         if q_ids and rid in q_ids:
 1092|             return True
 1093|         if rid and rid.lower() in q_lower:
 1094|             return True
 1095|         return False
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.lexical:_as_str  src/retrieval/lexical.py:60  `def _as_str(value: Any, default: str = "") -> str:`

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


============================== PACKET C-0166 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0166 (tier C) - root retrieval.lexical:LexicalIndex.search
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LexicalIndex._postings_jsonl -> LexicalIndex._load_parquet [i] -> duckdb_available -> open_views -> _validate_view_name -> _sql_quote -> assert_view_lineage -> read_view_lineage
- Called from: retrieval.lexical:LexicalIndex._lookup_records_parquet, retrieval.lexical:LexicalIndex._postings_parquet, retrieval.lexical:LexicalIndex.load, scripts.analysis.phase1_resolver_replay_evidence:_load_live_rows, scripts.analysis.phase1_shadow_create_economic_census:load_bar_features
KNOWN (already recorded - do NOT re-report these):
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated

CODE (only these functions are under review; STUBS are context only)
### retrieval.lexical:LexicalIndex._load_parquet  (src/retrieval/lexical.py:362-384)
  362|     def _load_parquet(self, chunks_pq: Path, postings_pq: Path) -> None:
  363|         from utils.duckdb_query import duckdb_available, open_views
  364| 
  365|         if not duckdb_available():
  366|             raise RuntimeError(
  367|                 "duckdb is required for Parquet lexical query. "
  368|                 "Install it with `pip install tradelatest[parquet]` "
  369|                 "(or `pip install duckdb pyarrow`)."
  370|             )
  371|         globs = {
  372|             "chunks": str(chunks_pq).replace("\\", "/"),
  373|             "postings": str(postings_pq).replace("\\", "/"),
  374|         }
  375|         self._con = open_views(globs, read_only=True)
  376|         row = self._con.execute(
  377|             "SELECT COUNT(*)::BIGINT, "
  378|             "COALESCE(AVG(COALESCE(TRY_CAST(token_count AS DOUBLE), 0.0)), 0.0) "
  379|             "FROM chunks"
  380|         ).fetchone()
  381|         self._n_docs = int(row[0] or 0)
  382|         self._avgdl = float(row[1] or 0.0)
  383|         self._backend = "parquet"
  384|         self._loaded = True

### utils.duckdb_query:open_views  (src/utils/duckdb_query.py:370-424)
  370| def open_views(
  371|     table_globs: dict[str, str],
  372|     *,
  373|     read_only: bool = True,
  374|     check_lineage: bool = True,
  375| ) -> "_duckdb_mod.DuckDBPyConnection":
  376|     """Open an in-memory DuckDB connection with one VIEW per name→glob entry.
  377| 
  378|     Each entry becomes::
  379| 
  380|         CREATE VIEW {name} AS SELECT * FROM read_parquet('{glob}')
  381| 
  382|     *glob* may point at a single ``.parquet`` file or a hive-style partitioned
  383|     directory glob (e.g. ``.../XAUUSD_crt_telemetry.parquet/kind=*/*.parquet``).
  384|     Paths are embedded with single-quote escaping; forward slashes are preferred.
  385| 
  386|     ``read_only`` (default ``True``) returns a wrapped connection that refuses every write
  387|     and administrative operation — both the SQL-text kind (``COPY``/``ATTACH``/``INSERT``/…)
  388|     and the DuckDB Relation-API kind (``.to_parquet()``/``.insert_into()``/…), which carries
  389|     no SQL text at all and is a distinct surface a caller could reach even with `read_only`
  390|     SQL screening alone. ``read_only=False`` returns the raw, unwrapped `DuckDBPyConnection`
  391|     for a caller with an actual documented reason to need one (none exist in this repo
  392|     today; the parameter still defaults closed).
  393| 
  394|     ``check_lineage`` (default ``True``) runs `assert_view_lineage` over the just-created
  395|     views before returning, so a caller gets fail-closed lineage checking without having to
  396|     know to ask for it — closing the gap where only one of `open_views`'s five call sites
  397|     called it. Set `check_lineage=False` only when the caller runs its own richer,
  398|     family-aware lineage check afterward (`query_trace.py` does, for `bar_matrix`'s
  399|     sidecar-manifest lineage, which this generic function cannot see).
  400|     """
  401|     if not _DUCKDB_AVAILABLE:
  402|         raise RuntimeError(
  403|             f"duckdb is required to open Parquet query views: {_DUCKDB_IMPORT_ERROR}. "
  404|             "Install it with `pip install tradelatest[parquet]`."
  405|         )
  406|     if not table_globs:
  407|         raise ValueError("table_globs must contain at least one name→glob entry")
  408| 
  409|     con = _duckdb.connect(database=":memory:")
  410|     for name, glob in table_globs.items():
  411|         _validate_view_name(name)
  412|         if not isinstance(glob, str) or not glob.strip():
  413|             raise ValueError(f"glob for view {name!r} must be a non-empty string")
  414|         # Normalize Windows separators so DuckDB glob matching is consistent.
  415|         glob_posix = glob.replace("\\", "/")
  416|         sql = (
  417|             f"CREATE VIEW {name} AS SELECT * FROM read_parquet({_sql_quote(glob_posix)})"
  418|         )
  419|         con.execute(sql)
  420| 
  421|     if check_lineage:
  422|         assert_view_lineage(con, table_globs.keys())
  423| 
  424|     return _ReadOnlyConnection(con) if read_only else con

### utils.duckdb_query:_validate_view_name  (src/utils/duckdb_query.py:101-106)
  101| def _validate_view_name(name: str) -> str:
  102|     if not _VIEW_NAME_RE.match(name):
  103|         raise ValueError(
  104|             f"invalid view name {name!r}: must match {_VIEW_NAME_RE.pattern}"
  105|         )
  106|     return name

### utils.duckdb_query:assert_view_lineage  (src/utils/duckdb_query.py:356-365)
  356| def assert_view_lineage(
  357|     con: Any, view_names: Iterable[str], *, verbose: bool = False
  358| ) -> dict:
  359|     """Convenience: `read_view_lineage` every named view, then `check_lineage_conflicts`
  360|     the combined report. What `open_views(check_lineage=True)` (the default) calls
  361|     internally; exposed directly for a caller (`query_trace.py`) that wants to fold in its
  362|     own family-specific lineage records — e.g. `bar_matrix`'s sidecar manifest — before the
  363|     conflict check runs, via `read_view_lineage` + a manual merge + `check_lineage_conflicts`."""
  364|     report = {name: read_view_lineage(con, name) for name in view_names}
  365|     return check_lineage_conflicts(report, verbose=verbose)

### utils.duckdb_query:read_view_lineage  (src/utils/duckdb_query.py:260-289)
  260| def read_view_lineage(con: Any, view_name: str) -> dict:
  261|     """Read `run_id`/`corpus_sha256` straight out of one already-open view's DATA (never
  262|     trusted from a path or a directory name). Generic core, extracted from
  263|     `query_trace.assert_view_lineage` so every `open_views` caller gets the same check, not
  264|     only the `query_trace.py` CLI — this module has no `bar_matrix`-style non-projection
  265|     family concept, so a view with neither column is reported `attributable: False`, which
  266|     is the correct generic answer (a family-aware caller, i.e. `query_trace.py`, layers its
  267|     own richer per-family lineage reading — e.g. `bar_matrix`'s sidecar manifest.json — on
  268|     top of this, via `check_lineage=False` on `open_views` plus its own follow-up call)."""
  269|     cols = {r[0] for r in con.execute(f"describe {view_name}").fetchall()}
  270|     run_ids: list[str] = []
  271|     shas: list[str] = []
  272|     if "run_id" in cols:
  273|         run_ids = [
  274|             r[0] for r in con.execute(
  275|                 f"select distinct run_id from {view_name} where run_id is not null"
  276|             ).fetchall()
  277|         ]
  278|     if "corpus_sha256" in cols:
  279|         shas = [
  280|             r[0] for r in con.execute(
  281|                 f"select distinct corpus_sha256 from {view_name} "
  282|                 "where corpus_sha256 is not null"
  283|             ).fetchall()
  284|         ]
  285|     return {
  286|         "run_ids": run_ids,
  287|         "corpus_shas": shas,
  288|         "attributable": bool(run_ids or shas),
  289|     }
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.lexical:LexicalIndex._index_dir  src/retrieval/lexical.py:281  `def _index_dir(self) -> Path:`
- utils.duckdb_query:check_lineage_conflicts  src/utils/duckdb_query.py:292  `def check_lineage_conflicts(report: dict[str, dict], *, verbose: bool = False) -> dict:`  - Refuse-or-pass over an ALREADY-BUILT `{name: lineage_record}` report (each record
TRIVIAL (omitted, <= 4 lines): LexicalIndex._postings_jsonl, duckdb_available, _sql_quote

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


============================== PACKET C-0167 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0167 (tier C) - root retrieval.lexical:LexicalIndex.search
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LexicalIndex.search -> LexicalIndex.ensure_loaded -> LexicalIndex.load -> LexicalIndex._close -> LexicalIndex._chunks_parquet -> LexicalIndex._chunks_jsonl -> LexicalIndex._index_dir -> LexicalIndex._postings_parquet
- Called from: retrieval.lexical:LexicalIndex._postings_jsonl, retrieval.lexical:LexicalIndex._records_jsonl, scripts._tmp_measure_rag_ranking:measure

CODE (only these functions are under review; STUBS are context only)
### retrieval.lexical:LexicalIndex.search  (src/retrieval/lexical.py:421-515)
  421|     def search(
  422|         self,
  423|         query: str,
  424|         top_k: int | None = None,
  425|         truth_class_filter: str | None = None,
  426|         include_historical: bool = True,
  427|     ) -> list[LexicalHit]:
  428|         """Two-stage retrieve: large BM25+routing pool, then rerank to top_k.
  429| 
  430|         Candidate generation (eval 2026-09-11): raising N finds gold files but
  431|         median rank stays deep — so we fetch candidate_n (default ~600), union
  432|         cheap ID/stem/filepath/symbol/heading routing hits, plus query-aware
  433|         file routing (path/basename/alias → capped files with file_route_boost),
  434|         then rerank with stem boost, short-chunk/json-record penalty, and
  435|         file-level aggregation. Truth classes stay partitioned; DuckDB/Parquet
  436|         remains the query backend.
  437|         """
  438|         self.ensure_loaded()
  439|         k = top_k or self.config.top_k_default
  440|         k1 = self.config.bm25_k1
  441|         b = self.config.bm25_b
  442|         N = max(self._n_docs, 1)
  443|         avgdl = self._avgdl or 1.0
  444|         candidate_n = max(int(self.config.candidate_n), k)
  445| 
  446|         q_terms = tokenize(query)
  447|         q_ids = set(_ID_IN_QUERY.findall(query))
  448|         q_ids.update(extract_ids(query))
  449|         q_lower = query.lower()
  450|         q_stems = set(q_terms)
  451|         # Underscore identifiers often survive tokenize; keep raw ID tokens too.
  452|         q_stems.update(x.lower() for x in q_ids)
  453| 
  454|         if self._backend == "parquet":
  455|             scores, chunks = self._bm25_from_parquet(
  456|                 q_terms, k1, b, N, avgdl, truth_class_filter, include_historical
  457|             )
  458|         else:
  459|             scores, chunks = self._bm25_from_memory(
  460|                 q_terms, k1, b, N, avgdl, truth_class_filter, include_historical
  461|             )
  462| 
  463|         # Stage 1a: top candidate_n by raw BM25 (before boosts).
  464|         ranked_cids = sorted(scores.keys(), key=lambda c: -scores[c])[:candidate_n]
  465|         pool: set[str] = set(ranked_cids)
  466| 
  467|         # Stage 1b: union cheap routing adds (IDs / stems / filepath / symbols).
  468|         extra = self._routing_extra_chunks(
  469|             q_terms=q_terms,
  470|             q_ids=q_ids,
  471|             q_stems=q_stems,
  472|             truth_class_filter=truth_class_filter,
  473|             include_historical=include_historical,
  474|         )
  475|         for cid, chunk in extra.items():
  476|             if not self._passes_filters(chunk, truth_class_filter, include_historical):
  477|                 continue
  478|             chunks[cid] = chunk
  479|             scores.setdefault(cid, 0.0)
  480|             pool.add(cid)
  481| 
  482|         # Stage 1c: query-aware file routing (path/basename/alias → file pool).
  483|         file_extra, routed_files = self._file_route_extra_chunks(
  484|             query=query,
  485|             truth_class_filter=truth_class_filter,
  486|             include_historical=include_historical,
  487|         )
  488|         for cid, chunk in file_extra.items():
  489|             if not self._passes_filters(chunk, truth_class_filter, include_historical):
  490|                 continue
  491|             chunks[cid] = chunk
  492|             scores.setdefault(cid, 0.0)
  493|             pool.add(cid)
  494| 
  495|         # Stage 2: finish scoring + file aggregation, then truncate to top_k.
  496|         hits: list[LexicalHit] = []
  497|         for cid in pool:
  498|             chunk = chunks.get(cid)
  499|             if chunk is None:
  500|                 continue
  501|             hits.append(
  502|                 self._finish_hit(
  503|                     cid,
  504|                     chunk,
  505|                     scores.get(cid, 0.0),
  506|                     q_ids,
  507|                     q_lower,
  508|                     q_stems,
  509|                     routed_files=routed_files,
  510|                 )
  511|             )
  512| 
  513|         hits = self._apply_file_aggregation(hits)
  514|         hits.sort(key=lambda h: -h.score)
  515|         return hits[:k]

### retrieval.lexical:LexicalIndex.load  (src/retrieval/lexical.py:316-360)
  316|     def load(self) -> None:
  317|         self._close()
  318|         self._chunks.clear()
  319|         self._postings.clear()
  320|         self._df.clear()
  321|         self._avgdl = 0.0
  322|         self._n_docs = 0
  323|         self._backend = ""
  324|         self._loaded = False
  325| 
  326|         chunks_pq = self._chunks_parquet()
  327|         postings_pq = self._postings_parquet()
  328|         if chunks_pq.exists() and postings_pq.exists():
  329|             self._load_parquet(chunks_pq, postings_pq)
  330|             return
  331| 
  332|         chunks_jsonl = self._chunks_jsonl()
  333|         postings_jsonl = self._postings_jsonl()
  334|         jsonl_ok = chunks_jsonl.is_file() and postings_jsonl.is_file()
  335|         jsonl_bytes = 0
  336|         if jsonl_ok:
  337|             jsonl_bytes = chunks_jsonl.stat().st_size + postings_jsonl.stat().st_size
  338| 
  339|         if jsonl_ok and jsonl_bytes <= _JSONL_FALLBACK_MAX_BYTES:
  340|             self._load_jsonl(chunks_jsonl, postings_jsonl)
  341|             return
  342| 
  343|         missing = []
  344|         if not chunks_pq.exists():
  345|             missing.append(str(chunks_pq))
  346|         if not postings_pq.exists():
  347|             missing.append(str(postings_pq))
  348|         hint = (
  349|             f"Lexical Parquet sidecars missing under {self._index_dir()}. "
  350|             f"Expected files: {', '.join(missing) if missing else 'chunks.parquet and postings.parquet'}. "
  351|             "JSONL is the build system-of-record and is not loaded into RAM at query time. "
  352|             "Project sidecars with: python scripts/rag_index.py index --rebuild "
  353|             "(or utils.parquet_store.compact_jsonl on chunks.jsonl and postings.jsonl)."
  354|         )
  355|         if jsonl_ok:
  356|             hint += (
  357|                 f" JSONL is present ({jsonl_bytes} bytes) but exceeds the "
  358|                 f"{_JSONL_FALLBACK_MAX_BYTES}-byte fixture fallback cap."
  359|             )
  360|         raise FileNotFoundError(hint)

### retrieval.lexical:LexicalIndex._close  (src/retrieval/lexical.py:305-312)
  305|     def _close(self) -> None:
  306|         con = self._con
  307|         self._con = None
  308|         if con is not None:
  309|             try:
  310|                 con.close()
  311|             except Exception:
  312|                 pass
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.index_store:tokenize  src/retrieval/index_store.py:40  `def tokenize(text: str) -> list[str]:`  - Lowercase alphanumeric/_ tokens, drop stopwords and length<=2.
- retrieval.truth_tier:extract_ids  src/retrieval/truth_tier.py:317  `def extract_ids(text: str, limit: int = 40) -> tuple[str, ...]:`  - Extract governed ids (F-/FM-/SEM-/CC-/CT-/MC-...) from chunk text.
- retrieval.lexical:LexicalIndex._bm25_from_parquet  src/retrieval/lexical.py:547  `def _bm25_from_parquet(`
- retrieval.lexical:LexicalIndex._bm25_from_memory  src/retrieval/lexical.py:517  `def _bm25_from_memory(`
- retrieval.lexical:LexicalIndex._routing_extra_chunks  src/retrieval/lexical.py:902  `def _routing_extra_chunks(`  - Cheap candidate *adds* via ID / stem / filepath / symbols / heading.
- retrieval.lexical:LexicalIndex._passes_filters  src/retrieval/lexical.py:610  `def _passes_filters(`
- retrieval.lexical:LexicalIndex._file_route_extra_chunks  src/retrieval/lexical.py:738  `def _file_route_extra_chunks(`  - Dedicated file-routing stage: path/basename/alias → capped file pool.
- retrieval.lexical:LexicalIndex._finish_hit  src/retrieval/lexical.py:622  `def _finish_hit(`
- retrieval.lexical:LexicalIndex._apply_file_aggregation  src/retrieval/lexical.py:1008  `def _apply_file_aggregation(self, hits: list[LexicalHit]) -> list[LexicalHit]:`  - Boost chunks from files with multiple matching spans (truth files).
- retrieval.lexical:LexicalIndex._load_parquet  src/retrieval/lexical.py:362  `def _load_parquet(self, chunks_pq: Path, postings_pq: Path) -> None:`
- retrieval.lexical:LexicalIndex._postings_jsonl  src/retrieval/lexical.py:288  `def _postings_jsonl(self) -> Path:`
- retrieval.lexical:LexicalIndex._load_jsonl  src/retrieval/lexical.py:386  `def _load_jsonl(self, chunks_path: Path, postings_path: Path) -> None:`
TRIVIAL (omitted, <= 4 lines): LexicalIndex.ensure_loaded, LexicalIndex._chunks_parquet, LexicalIndex._chunks_jsonl, LexicalIndex._index_dir, LexicalIndex._postings_parquet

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


============================== PACKET C-0168 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0168 (tier C) - root retrieval.lexical:LexicalIndex.search
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LexicalIndex._file_route_from_memory -> LexicalIndex._finish_hit [i] -> is_non_live -> _is_json_record_noise -> LexicalIndex._apply_file_aggregation [i]
- Called from: retrieval.divergence:detect_divergences, retrieval.lexical:LexicalIndex._file_route_extra_chunks, retrieval.lexical:LexicalIndex.search

CODE (only these functions are under review; STUBS are context only)
### retrieval.lexical:LexicalIndex._file_route_from_memory  (src/retrieval/lexical.py:847-899)
  847|     def _file_route_from_memory(
  848|         self,
  849|         stems: list[str],
  850|         route_ids: list[str],
  851|         truth_class_filter: str | None,
  852|         include_historical: bool,
  853|         max_files: int,
  854|         per_file: int,
  855|     ) -> tuple[dict[str, dict[str, Any]], set[str]]:
  856|         extra: dict[str, dict[str, Any]] = {}
  857|         per_fp: dict[str, int] = {}
  858|         id_set = set(route_ids)
  859| 
  860|         matched_fps: list[str] = []
  861|         matched_set: set[str] = set()
  862|         for stem in stems:
  863|             for _cid, chunk in self._chunks.items():
  864|                 if not self._passes_filters(chunk, truth_class_filter, include_historical):
  865|                     continue
  866|                 fp = _as_str(chunk.get("filepath"), "")
  867|                 fp_key = _norm_path_key(fp)
  868|                 if not fp_key or fp_key in matched_set:
  869|                     continue
  870|                 if _stem_as_path_component(fp, stem):
  871|                     matched_set.add(fp_key)
  872|                     matched_fps.append(fp_key)
  873|             if len(matched_fps) >= max_files:
  874|                 break
  875| 
  876|         if id_set:
  877|             for _cid, chunk in self._chunks.items():
  878|                 ids_raw = _as_str(chunk.get("ids"), "")
  879|                 if not any(gid in ids_raw for gid in id_set):
  880|                     continue
  881|                 fp_key = _norm_path_key(_as_str(chunk.get("filepath"), ""))
  882|                 if fp_key and fp_key not in matched_set:
  883|                     matched_set.add(fp_key)
  884|                     matched_fps.append(fp_key)
  885| 
  886|         routed = set(matched_fps[:max_files])
  887| 
  888|         for cid, chunk in self._chunks.items():
  889|             if not self._passes_filters(chunk, truth_class_filter, include_historical):
  890|                 continue
  891|             fp_key = _norm_path_key(_as_str(chunk.get("filepath"), ""))
  892|             if fp_key not in routed:
  893|                 continue
  894|             if per_fp.get(fp_key, 0) >= per_file:
  895|                 continue
  896|             extra[cid] = chunk
  897|             per_fp[fp_key] = per_fp.get(fp_key, 0) + 1
  898| 
  899|         return extra, routed

### retrieval.lexical:LexicalIndex._finish_hit  (src/retrieval/lexical.py:622-734)
  622|     def _finish_hit(
  623|         self,
  624|         cid: str,
  625|         chunk: dict[str, Any],
  626|         bm25: float,
  627|         q_ids: set[str],
  628|         q_lower: str,
  629|         q_stems: set[str] | None = None,
  630|         routed_files: set[str] | None = None,
  631|     ) -> LexicalHit:
  632|         score = bm25
  633|         stems = q_stems or set()
  634| 
  635|         tc = _as_str(chunk.get("truth_class"), "REFERENCE") or "REFERENCE"
  636|         score *= float(self.config.truth_class_weights.get(tc, 1.0))
  637| 
  638|         status = _as_str(chunk.get("lifecycle_status"), "LIVE") or "LIVE"
  639|         if is_non_live(status):
  640|             score *= float(self.config.non_live_penalty)
  641| 
  642|         chunk_ids = {
  643|             x.strip() for x in _as_str(chunk.get("ids"), "").split(",") if x.strip()
  644|         }
  645|         if q_ids and chunk_ids & q_ids:
  646|             score += float(self.config.exact_id_boost)
  647| 
  648|         symbols = _as_str(chunk.get("symbols"), "").lower()
  649|         if symbols:
  650|             for sym in symbols.split(","):
  651|                 sym = sym.strip()
  652|                 if sym and (sym in q_lower or q_lower in sym or sym in stems):
  653|                     score += float(self.config.symbol_boost)
  654|                     break
  655| 
  656|         heading = _as_str(chunk.get("heading"), "").lower()
  657|         if heading and (heading in q_lower or q_lower in heading):
  658|             score += float(self.config.heading_boost)
  659| 
  660|         filepath = _as_str(chunk.get("filepath"), "")
  661|         path_parts = _path_components(filepath)
  662|         if stems and path_parts and (stems & path_parts):
  663|             # Prefer living code/docs whose basename matches a query token
  664|             # over 1-line JSON keys that only share the token in text.
  665|             score += float(self.config.stem_boost)
  666| 
  667|         if routed_files:
  668|             fp_key = _norm_path_key(filepath)
  669|             if fp_key and fp_key in routed_files:
  670|                 score += float(self.config.file_route_boost)
  671| 
  672|         max_tok = int(self.config.short_chunk_max_tokens)
  673|         tok = _as_int(chunk.get("token_count"), 0)
  674|         stem_hit = bool(stems and path_parts and (stems & path_parts))
  675|         if _is_json_record_noise(chunk, max_tok):
  676|             score *= float(self.config.json_record_penalty)
  677|         elif 0 < tok <= max_tok and not stem_hit:
  678|             # Demote short non-stem snippets (config keys) without punishing
  679|             # living modules whose basename already matched the query.
  680|             score *= float(self.config.short_chunk_penalty)
  681| 
  682|         rank = _as_int(chunk.get("authority_rank"), 99)
  683|         score *= 1.0 / (1.0 + 0.03 * rank)
  684| 
  685|         start_line = _as_int(chunk.get("start_line"), 0)
  686|         end_line = _as_int(chunk.get("end_line"), 0)
  687|         filepath = _as_str(chunk.get("filepath"), "")
  688|         heading_raw = _as_str(chunk.get("heading"), "")
  689|         symbols_raw = _as_str(chunk.get("symbols"), "")
  690|         ids_raw = _as_str(chunk.get("ids"), "")
  691|         sha = _as_str(chunk.get("content_sha"), "")
  692|         evidence = _as_str(chunk.get("status_evidence"), "")
  693|         confidence = _as_str(chunk.get("confidence"), "")
  694|         validated = _as_str(chunk.get("validated"), "")
  695|         revalidate_by = _as_str(chunk.get("revalidate_by"), "")
  696| 
  697|         meta = {
  698|             "filepath": filepath,
  699|             "truth_class": tc,
  700|             "authority_rank": str(rank),
  701|             "lifecycle_status": status,
  702|             "status_evidence": evidence,
  703|             "heading": heading_raw,
  704|             "symbols": symbols_raw,
  705|             "ids": ids_raw,
  706|             "content_sha": sha,
  707|             "start_line": str(start_line),
  708|             "end_line": str(end_line),
  709|             "confidence": confidence,
  710|             "validated": validated,
  711|             "revalidate_by": revalidate_by,
  712|             "domain": tc,  # back-compat
  713|         }
  714|         return LexicalHit(
  715|             chunk_id=cid,
  716|             text=_as_str(chunk.get("text"), ""),
  717|             score=score,
  718|             bm25=bm25,
  719|             filepath=filepath,
  720|             start_line=start_line,
  721|             end_line=end_line,
  722|             truth_class=tc,
  723|             authority_rank=rank,
  724|             lifecycle_status=status,
  725|             status_evidence=evidence,
  726|             heading=heading_raw,
  727|             symbols=symbols_raw,
  728|             ids=ids_raw,
  729|             content_sha=sha,
  730|             confidence=confidence,
  731|             validated=validated,
  732|             revalidate_by=revalidate_by,
  733|             metadata=meta,
  734|         )

### retrieval.lexical:_is_json_record_noise  (src/retrieval/lexical.py:106-121)
  106| def _is_json_record_noise(chunk: dict[str, Any], max_tokens: int) -> bool:
  107|     """True for governance one-liners / json-record keys that crowd living code."""
  108|     heading = _as_str(chunk.get("heading"), "").lower().strip()
  109|     if heading in {"json-record", "json_record", "jsonl-record", "json-key"}:
  110|         return True
  111|     tok = _as_int(chunk.get("token_count"), 0)
  112|     text = _as_str(chunk.get("text"), "").strip()
  113|     if tok <= 0:
  114|         tok = len(text.split()) if text else 0
  115|     if tok == 0 or tok > max_tokens:
  116|         return False
  117|     if text.startswith('"') and ":" in text[:48]:
  118|         return True
  119|     if text.startswith("{") and len(text) < 96 and ":" in text:
  120|         return True
  121|     return False

### retrieval.lexical:LexicalIndex._apply_file_aggregation  (src/retrieval/lexical.py:1008-1030)
 1008|     def _apply_file_aggregation(self, hits: list[LexicalHit]) -> list[LexicalHit]:
 1009|         """Boost chunks from files with multiple matching spans (truth files).
 1010| 
 1011|         Stray JSONL one-liners rarely co-occur; living modules / findings docs do.
 1012|         """
 1013|         boost = float(self.config.file_agg_boost)
 1014|         if boost <= 0.0 or len(hits) < 2:
 1015|             return hits
 1016|         by_fp: dict[str, list[LexicalHit]] = {}
 1017|         for h in hits:
 1018|             by_fp.setdefault(h.filepath or "", []).append(h)
 1019|         out: list[LexicalHit] = []
 1020|         for fp, group in by_fp.items():
 1021|             n = len(group)
 1022|             if n <= 1 or not fp:
 1023|                 out.extend(group)
 1024|                 continue
 1025|             factor = 1.0 + boost * math.log1p(n)
 1026|             max_s = max(h.score for h in group) or 1.0
 1027|             for h in group:
 1028|                 local = 1.0 + 0.15 * boost * (h.score / max_s)
 1029|                 out.append(replace(h, score=h.score * factor * local))
 1030|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.lexical:LexicalIndex._passes_filters  src/retrieval/lexical.py:610  `def _passes_filters(`
- retrieval.lexical:_as_str  src/retrieval/lexical.py:60  `def _as_str(value: Any, default: str = "") -> str:`
- retrieval.lexical:_norm_path_key  src/retrieval/lexical.py:171  `def _norm_path_key(filepath: str) -> str:`
- retrieval.lexical:_stem_as_path_component  src/retrieval/lexical.py:175  `def _stem_as_path_component(filepath: str, stem: str) -> bool:`  - True when stem matches a path component / basename, not a JSON substring.
- retrieval.lexical:_path_components  src/retrieval/lexical.py:90  `def _path_components(filepath: str) -> set[str]:`  - Basename, stem, and path components (lowercase) for stem/basename boosts.
- retrieval.lexical:_as_int  src/retrieval/lexical.py:68  `def _as_int(value: Any, default: int = 0) -> int:`
TRIVIAL (omitted, <= 4 lines): is_non_live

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


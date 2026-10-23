
============================== PACKET C-0169 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0169 (tier C) - root retrieval.lexical:LexicalIndex.search
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LexicalIndex._routing_from_parquet -> LexicalIndex._routing_from_memory [i] -> _path_components -> LexicalIndex._file_route_extra_chunks [i] -> extract_file_route_signals -> LexicalIndex._file_route_from_parquet -> _norm_path_key -> _stem_as_path_component
- Called from: retrieval.lexical:LexicalIndex._file_route_from_memory, retrieval.lexical:LexicalIndex._finish_hit, retrieval.lexical:LexicalIndex._routing_extra_chunks, retrieval.lexical:LexicalIndex.search

CODE (only these functions are under review; STUBS are context only)
### retrieval.lexical:LexicalIndex._routing_from_parquet  (src/retrieval/lexical.py:935-976)
  935|     def _routing_from_parquet(
  936|         self,
  937|         extra: dict[str, dict[str, Any]],
  938|         q_ids: set[str],
  939|         route_terms: list[str],
  940|         limit: int,
  941|     ) -> None:
  942|         con = self._con
  943|         cols = None
  944| 
  945|         def _ingest(rows: list) -> None:
  946|             nonlocal cols
  947|             if cols is None:
  948|                 cols = [d[0] for d in con.description]
  949|             for row in rows:
  950|                 chunk = dict(zip(cols, row))
  951|                 cid = _as_str(chunk.get("chunk_id"), "")
  952|                 if cid and cid not in extra:
  953|                     extra[cid] = chunk
  954|                 if len(extra) >= limit:
  955|                     return
  956| 
  957|         for gid in list(q_ids)[:8]:
  958|             if len(extra) >= limit:
  959|                 break
  960|             rows = con.execute(
  961|                 "SELECT * FROM chunks WHERE ids ILIKE ? LIMIT 40",
  962|                 [f"%{gid}%"],
  963|             ).fetchall()
  964|             _ingest(rows)
  965| 
  966|         for term in route_terms:
  967|             if len(extra) >= limit:
  968|                 break
  969|             pat = f"%{term}%"
  970|             rows = con.execute(
  971|                 "SELECT * FROM chunks WHERE "
  972|                 "filepath ILIKE ? OR symbols ILIKE ? OR heading ILIKE ? "
  973|                 "LIMIT 40",
  974|                 [pat, pat, pat],
  975|             ).fetchall()
  976|             _ingest(rows)

### retrieval.lexical:LexicalIndex._routing_from_memory  (src/retrieval/lexical.py:978-1006)
  978|     def _routing_from_memory(
  979|         self,
  980|         extra: dict[str, dict[str, Any]],
  981|         q_ids: set[str],
  982|         route_terms: list[str],
  983|         truth_class_filter: str | None,
  984|         include_historical: bool,
  985|         limit: int,
  986|     ) -> None:
  987|         for cid, chunk in self._chunks.items():
  988|             if len(extra) >= limit:
  989|                 break
  990|             if not self._passes_filters(chunk, truth_class_filter, include_historical):
  991|                 continue
  992|             ids_raw = _as_str(chunk.get("ids"), "")
  993|             fp = _as_str(chunk.get("filepath"), "").lower()
  994|             sym = _as_str(chunk.get("symbols"), "").lower()
  995|             heading = _as_str(chunk.get("heading"), "").lower()
  996|             path_parts = _path_components(fp)
  997|             hit = False
  998|             if q_ids and any(gid in ids_raw for gid in q_ids):
  999|                 hit = True
 1000|             elif route_terms and (
 1001|                 any(t in fp or t in sym or t in heading for t in route_terms)
 1002|                 or bool(path_parts & set(route_terms))
 1003|             ):
 1004|                 hit = True
 1005|             if hit:
 1006|                 extra[cid] = chunk

### retrieval.lexical:_path_components  (src/retrieval/lexical.py:90-103)
   90| def _path_components(filepath: str) -> set[str]:
   91|     """Basename, stem, and path components (lowercase) for stem/basename boosts."""
   92|     parts: set[str] = set()
   93|     for raw in filepath.replace("\\", "/").split("/"):
   94|         p = raw.strip()
   95|         if not p:
   96|             continue
   97|         low = p.lower()
   98|         parts.add(low)
   99|         if "." in p:
  100|             stem = p.rsplit(".", 1)[0].lower()
  101|             if stem:
  102|                 parts.add(stem)
  103|     return parts

### retrieval.lexical:LexicalIndex._file_route_extra_chunks  (src/retrieval/lexical.py:738-765)
  738|     def _file_route_extra_chunks(
  739|         self,
  740|         query: str,
  741|         truth_class_filter: str | None,
  742|         include_historical: bool,
  743|     ) -> tuple[dict[str, dict[str, Any]], set[str]]:
  744|         """Dedicated file-routing stage: path/basename/alias → capped file pool.
  745| 
  746|         Returns (extra_chunks, routed_filepath_keys). Existing ID/stem ILIKE
  747|         routing remains as Stage 1b extras; this stage prefers path-component
  748|         matches so architecture questions reach TRADING_SYSTEM_FRAMEWORK.md.
  749|         """
  750|         stems, route_ids = extract_file_route_signals(query)
  751|         max_files = int(self.config.file_route_max_files)
  752|         per_file = int(self.config.file_route_chunks_per_file)
  753|         if max_files <= 0 or per_file <= 0:
  754|             return {}, set()
  755| 
  756|         if self._backend == "parquet" and self._con is not None:
  757|             return self._file_route_from_parquet(stems, route_ids, max_files, per_file)
  758|         return self._file_route_from_memory(
  759|             stems,
  760|             route_ids,
  761|             truth_class_filter,
  762|             include_historical,
  763|             max_files,
  764|             per_file,
  765|         )

### retrieval.lexical:extract_file_route_signals  (src/retrieval/lexical.py:201-261)
  201| def extract_file_route_signals(query: str) -> tuple[list[str], list[str]]:
  202|     """Return (stems_or_fragments, governed_ids) extracted from the query.
  203| 
  204|     Stems are ordered: explicit paths/basenames first, then alias expansions,
  205|     then snake/Camel/SCREAMING tokens. Keep small — caller caps file count.
  206|     """
  207|     q = query or ""
  208|     q_lower = q.lower()
  209|     stems: list[str] = []
  210|     seen: set[str] = set()
  211| 
  212|     def _add(s: str) -> None:
  213|         s2 = (s or "").strip().replace("\\", "/")
  214|         if not s2:
  215|             return
  216|         key = s2.lower()
  217|         if key in seen:
  218|             return
  219|         # Drop trailing slash for dir fragments but keep path shape
  220|         seen.add(key)
  221|         stems.append(s2)
  222| 
  223|     for m in _EXPLICIT_PATH_RE.finditer(q):
  224|         p = m.group("path").replace("\\", "/")
  225|         _add(p)
  226|         base = p.rsplit("/", 1)[-1]
  227|         _add(base)
  228|         if "." in base:
  229|             _add(base.rsplit(".", 1)[0])
  230| 
  231|     for m in _BASENAME_RE.finditer(q):
  232|         base = m.group("base")
  233|         _add(base)
  234|         if "." in base:
  235|             _add(base.rsplit(".", 1)[0])
  236| 
  237|     # Alias expansions (phrase / keyword → high-traffic gold stems)
  238|     # Longer phrases first.
  239|     alias_keys = sorted(_FILE_ROUTE_ALIASES.keys(), key=len, reverse=True)
  240|     for key in alias_keys:
  241|         if key in q_lower:
  242|             for target in _FILE_ROUTE_ALIASES[key]:
  243|                 _add(target)
  244| 
  245|     for rx in (_SCREAMING_RE, _SNAKE_RE, _CAMEL_RE):
  246|         for m in rx.finditer(q):
  247|             tok = m.group(1)
  248|             if len(tok) < 4:
  249|                 continue
  250|             if tok.lower() in _FILE_ROUTE_STOPWORDS:
  251|                 continue
  252|             _add(tok)
  253|             # CamelCase → snake-ish stem for path matching
  254|             if rx is _CAMEL_RE:
  255|                 snake = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", tok).lower()
  256|                 if snake != tok.lower():
  257|                     _add(snake)
  258| 
  259|     ids = set(_ID_IN_QUERY.findall(q))
  260|     ids.update(extract_ids(q))
  261|     return stems, sorted(ids)

### retrieval.lexical:LexicalIndex._file_route_from_parquet  (src/retrieval/lexical.py:767-845)
  767|     def _file_route_from_parquet(
  768|         self,
  769|         stems: list[str],
  770|         route_ids: list[str],
  771|         max_files: int,
  772|         per_file: int,
  773|     ) -> tuple[dict[str, dict[str, Any]], set[str]]:
  774|         con = self._con
  775|         extra: dict[str, dict[str, Any]] = {}
  776|         routed: set[str] = set()
  777|         per_fp: dict[str, int] = {}
  778|         cols: list[str] | None = None
  779| 
  780|         def _ingest(rows: list, *, mark_route: bool) -> None:
  781|             nonlocal cols
  782|             if cols is None:
  783|                 cols = [d[0] for d in con.description]
  784|             for row in rows:
  785|                 chunk = dict(zip(cols, row))
  786|                 cid = _as_str(chunk.get("chunk_id"), "")
  787|                 fp = _as_str(chunk.get("filepath"), "")
  788|                 fp_key = _norm_path_key(fp)
  789|                 if not cid or not fp_key:
  790|                     continue
  791|                 if mark_route:
  792|                     if fp_key not in routed and len(routed) >= max_files:
  793|                         continue
  794|                     routed.add(fp_key)
  795|                 elif fp_key not in routed:
  796|                     continue
  797|                 if per_fp.get(fp_key, 0) >= per_file:
  798|                     continue
  799|                 if cid in extra:
  800|                     continue
  801|                 extra[cid] = chunk
  802|                 per_fp[fp_key] = per_fp.get(fp_key, 0) + 1
  803| 
  804|         for gid in route_ids[:8]:
  805|             rows = con.execute(
  806|                 "SELECT * FROM chunks WHERE ids ILIKE ? LIMIT ?",
  807|                 [f"%{gid}%", max(per_file * 2, 8)],
  808|             ).fetchall()
  809|             _ingest(rows, mark_route=True)
  810| 
  811|         for stem in stems:
  812|             if len(routed) >= max_files:
  813|                 break
  814|             stem_l = stem.lower().replace("\\", "/").strip()
  815|             if len(stem_l) < 3:
  816|                 continue
  817|             if "/" in stem_l:
  818|                 forward_pats = [f"%{stem_l}%"]
  819|             else:
  820|                 forward_pats = [
  821|                     f"%/{stem_l}.%",
  822|                     f"%/{stem_l}.py",
  823|                     f"%/{stem_l}.md",
  824|                     f"%/{stem_l}.yaml",
  825|                     f"%/{stem_l}.yml",
  826|                     f"%/{stem_l}/%",
  827|                     f"{stem_l}.%",
  828|                 ]
  829|             clauses = " OR ".join(
  830|                 ["lower(replace(filepath, '\\\\', '/')) LIKE ?"] * len(forward_pats)
  831|             )
  832|             lim = max(per_file * max_files, per_file)
  833|             sql = f"SELECT * FROM chunks WHERE ({clauses}) LIMIT {lim}"
  834|             rows = con.execute(sql, forward_pats).fetchall()
  835|             if cols is None and rows:
  836|                 cols = [d[0] for d in con.description]
  837|             filtered = []
  838|             for row in rows:
  839|                 chunk = dict(zip(cols, row))
  840|                 fp = _as_str(chunk.get("filepath"), "")
  841|                 if _stem_as_path_component(fp, stem_l):
  842|                     filtered.append(row)
  843|             _ingest(filtered, mark_route=True)
  844| 
  845|         return extra, routed

### retrieval.lexical:_stem_as_path_component  (src/retrieval/lexical.py:175-198)
  175| def _stem_as_path_component(filepath: str, stem: str) -> bool:
  176|     """True when stem matches a path component / basename, not a JSON substring."""
  177|     if not stem or not filepath:
  178|         return False
  179|     stem_l = stem.lower().strip().replace("\\", "/")
  180|     if len(stem_l) < 3:
  181|         return False
  182|     fp = _norm_path_key(filepath)
  183|     # Directory / path-fragment aliases (e.g. docs/architecture)
  184|     if "/" in stem_l:
  185|         return stem_l in fp or fp.endswith(stem_l.rstrip("/")) or f"/{stem_l.strip('/')}/" in f"/{fp}/"
  186|     # Basename / stem as path component
  187|     name = fp.rsplit("/", 1)[-1]
  188|     name_stem = name.rsplit(".", 1)[0] if "." in name else name
  189|     if stem_l == name or stem_l == name_stem:
  190|         return True
  191|     if f"/{stem_l}." in f"/{fp}":
  192|         return True
  193|     for ext in (".py", ".md", ".yaml", ".yml", ".json", ".toml", ".txt"):
  194|         if fp.endswith(f"/{stem_l}{ext}") or name == f"{stem_l}{ext}":
  195|             return True
  196|     # Path component exact match (folder named like the stem)
  197|     parts = [p for p in fp.split("/") if p]
  198|     return stem_l in parts
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.lexical:_as_str  src/retrieval/lexical.py:60  `def _as_str(value: Any, default: str = "") -> str:`
- retrieval.lexical:LexicalIndex._passes_filters  src/retrieval/lexical.py:610  `def _passes_filters(`
- retrieval.lexical:LexicalIndex._file_route_from_memory  src/retrieval/lexical.py:847  `def _file_route_from_memory(`
- retrieval.truth_tier:extract_ids  src/retrieval/truth_tier.py:317  `def extract_ids(text: str, limit: int = 40) -> tuple[str, ...]:`  - Extract governed ids (F-/FM-/SEM-/CC-/CT-/MC-...) from chunk text.
TRIVIAL (omitted, <= 4 lines): _norm_path_key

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


============================== PACKET C-0171 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0171 (tier C) - root retrieval.monitor:Monitor.record_relevance
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Monitor.record_relevance -> Monitor.snapshot [i] -> Monitor.log_path [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### retrieval.monitor:Monitor.record_relevance  (src/retrieval/monitor.py:93-137)
   93|     def record_relevance(
   94|         self,
   95|         query: str,
   96|         result_chunk_ids: list[str],
   97|         relevant_chunk_ids: list[str],
   98|     ) -> dict[str, float]:
   99|         """Record relevance feedback for accuracy metrics.
  100| 
  101|         Args:
  102|             query: The search query.
  103|             result_chunk_ids: IDs of chunks that were retrieved.
  104|             relevant_chunk_ids: IDs of chunks known to be relevant (ground truth).
  105| 
  106|         Returns:
  107|             dict with recall@K and MRR values.
  108|         """
  109|         if not relevant_chunk_ids:
  110|             return {"recall_at_k": 0.0, "mrr": 0.0}
  111| 
  112|         relevant_set = set(relevant_chunk_ids)
  113|         retrieved_set = set(result_chunk_ids)
  114| 
  115|         # Recall@K
  116|         hits = len(retrieved_set & relevant_set)
  117|         recall = hits / len(relevant_set) if relevant_set else 0.0
  118| 
  119|         # MRR
  120|         mrr = 0.0
  121|         for i, cid in enumerate(result_chunk_ids, 1):
  122|             if cid in relevant_set:
  123|                 mrr = 1.0 / i
  124|                 break
  125| 
  126|         event = {
  127|             "event": "relevance",
  128|             "timestamp": time.time(),
  129|             "query": query[:200],
  130|             "recall_at_k": round(recall, 4),
  131|             "mrr": round(mrr, 4),
  132|             "num_relevant": len(relevant_chunk_ids),
  133|             "num_retrieved": len(result_chunk_ids),
  134|         }
  135|         self._append_log(event)
  136| 
  137|         return {"recall_at_k": recall, "mrr": mrr}

### retrieval.monitor:Monitor.snapshot  (src/retrieval/monitor.py:141-184)
  141|     def snapshot(self) -> MetricsSnapshot:
  142|         """Build a current metrics snapshot."""
  143|         current_commit = self._get_current_commit()
  144|         query_events = [q for q in self._queries if q.get("event") == "latency"]
  145|         latencies = [q["latency_s"] for q in query_events if q.get("latency_s")]
  146| 
  147|         # Compute recall/MRR from stored relevance events
  148|         relevance_events = [q for q in self._queries if q.get("event") == "relevance"]
  149|         avg_recall = (
  150|             sum(e.get("recall_at_k", 0.0) for e in relevance_events) / len(relevance_events)
  151|             if relevance_events else 0.0
  152|         )
  153|         avg_mrr = (
  154|             sum(e.get("mrr", 0.0) for e in relevance_events) / len(relevance_events)
  155|             if relevance_events else 0.0
  156|         )
  157| 
  158|         # Compute staleness
  159|         try:
  160|             result = subprocess.run(
  161|                 ["git", "rev-list", "--count", f"{self._indexed_commit}..HEAD"],
  162|                 capture_output=True, text=True, timeout=5,
  163|                 cwd=self.config.repo_root,
  164|             )
  165|             staleness = int(result.stdout.strip()) if result.returncode == 0 else 0
  166|         except Exception:
  167|             staleness = 0
  168| 
  169|         # Per-domain chunk count (from last index event)
  170|         per_domain: dict[str, int] = {}
  171| 
  172|         return MetricsSnapshot(
  173|             total_docs_indexed=self._index_events[-1]["num_docs"] if self._index_events else 0,
  174|             total_chunks_indexed=self._index_events[-1]["num_chunks"] if self._index_events else 0,
  175|             last_index_time=self._index_events[-1]["timestamp"] if self._index_events else 0.0,
  176|             total_queries=len(self._queries),
  177|             avg_query_latency_ms=(sum(latencies) / len(latencies) * 1000) if latencies else 0.0,
  178|             recall_at_k=avg_recall,
  179|             mrr=avg_mrr,
  180|             embedding_staleness_commits=staleness,
  181|             current_commit_hash=current_commit[:12] if current_commit else "",
  182|             indexed_commit_hash=self._indexed_commit[:12] if self._indexed_commit else "",
  183|             per_domain_chunks=per_domain,
  184|         )
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.monitor:Monitor._append_log  src/retrieval/monitor.py:204  `def _append_log(self, event: dict) -> None:`  - Append a JSON event to the metrics log file.
- retrieval.monitor:Monitor._get_current_commit  src/retrieval/monitor.py:192  `def _get_current_commit(self) -> str:`  - Get the current git commit hash.
TRIVIAL (omitted, <= 4 lines): Monitor.log_path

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


============================== PACKET C-0172 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0172 (tier C) - root retrieval.retriever:Retriever.retrieve
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Retriever.retrieve -> _hit_to_hybrid -> detect_divergences -> _symbols_of -> LexicalIndex.lookup_records [i] -> LexicalIndex._records_parquet -> LexicalIndex._records_jsonl -> LexicalIndex._lookup_records_parquet
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### retrieval.retriever:Retriever.retrieve  (src/retrieval/retriever.py:100-165)
  100|     def retrieve(
  101|         self,
  102|         query: str,
  103|         top_k: int | None = None,
  104|         domain_filter: str | None = None,
  105|         min_score: float = 0.0,
  106|         max_tokens: int | None = None,
  107|         ensure_domains: list[str] | None = None,
  108|         include_historical: bool = True,
  109|     ) -> ContextAssembly:
  110|         t0 = time.time()
  111|         k = top_k or self.config.top_k_default
  112| 
  113|         hits = self.index.search(
  114|             query,
  115|             top_k=k * 2 if ensure_domains else k,
  116|             truth_class_filter=domain_filter,
  117|             include_historical=include_historical,
  118|         )
  119|         hybrid = [_hit_to_hybrid(h) for h in hits]
  120| 
  121|         if min_score > 0.0:
  122|             hybrid = [h for h in hybrid if h.score >= min_score]
  123| 
  124|         if ensure_domains:
  125|             present = {h.truth_class for h in hybrid}
  126|             for tc in ensure_domains:
  127|                 if tc in present:
  128|                     continue
  129|                 extra = self.index.search(
  130|                     query, top_k=1, truth_class_filter=tc, include_historical=True
  131|                 )
  132|                 hybrid.extend(_hit_to_hybrid(h) for h in extra)
  133|             hybrid.sort(key=lambda r: -r.score)
  134|             hybrid = hybrid[:k]
  135|         else:
  136|             hybrid = hybrid[:k]
  137| 
  138|         total_tokens = 0
  139|         truncated: list[HybridResult] = []
  140|         for hr in hybrid:
  141|             estimated = max(len(hr.text) // 4, 1)
  142|             if max_tokens and total_tokens + estimated > max_tokens:
  143|                 break
  144|             total_tokens += estimated
  145|             truncated.append(hr)
  146| 
  147|         by_class: dict[str, list[HybridResult]] = {}
  148|         for hr in truncated:
  149|             by_class.setdefault(hr.truth_class or hr.domain or "UNKNOWN", []).append(hr)
  150| 
  151|         flags = detect_divergences(truncated, repo_root=self.config.repo_root)
  152|         registry_hits = self.index.lookup_records(query)
  153| 
  154|         elapsed = time.time() - t0
  155|         return ContextAssembly(
  156|             query=query,
  157|             chunks=truncated,
  158|             total_chunks=len(truncated),
  159|             total_tokens=total_tokens,
  160|             retrieval_time_ms=round(elapsed * 1000, 2),
  161|             domains_covered=set(by_class),
  162|             by_truth_class=by_class,
  163|             divergence_flags=flags,
  164|             registry_hits=registry_hits,
  165|         )

### retrieval.retriever:_hit_to_hybrid  (src/retrieval/retriever.py:62-84)
   62| def _hit_to_hybrid(h: LexicalHit) -> HybridResult:
   63|     return HybridResult(
   64|         chunk_id=h.chunk_id,
   65|         text=h.text,
   66|         score=h.score,
   67|         keyword_score=h.bm25,
   68|         domain=h.truth_class,
   69|         filepath=h.filepath,
   70|         heading=h.heading,
   71|         start_line=h.start_line,
   72|         end_line=h.end_line,
   73|         truth_class=h.truth_class,
   74|         authority_rank=h.authority_rank,
   75|         lifecycle_status=h.lifecycle_status,
   76|         status_evidence=h.status_evidence,
   77|         content_sha=h.content_sha,
   78|         confidence=h.confidence,
   79|         validated=h.validated,
   80|         revalidate_by=h.revalidate_by,
   81|         ids=h.ids,
   82|         symbols=h.symbols,
   83|         metadata=h.metadata,
   84|     )

### retrieval.divergence:detect_divergences  (src/retrieval/divergence.py:49-165)
   49| def detect_divergences(
   50|     hits: Sequence[Any],
   51|     *,
   52|     repo_root: Path | None = None,
   53| ) -> list[DivergenceFlag]:
   54|     """Run the four mechanical checks over top-K hits."""
   55|     flags: list[DivergenceFlag] = []
   56| 
   57|     # 1. co_retrieval_divergence
   58|     by_symbol: dict[str, dict[str, list[str]]] = {}
   59|     for hit in hits:
   60|         tc = getattr(hit, "truth_class", None) or getattr(hit, "domain", "") or ""
   61|         cid = getattr(hit, "chunk_id", "")
   62|         for sym in _symbols_of(hit):
   63|             by_symbol.setdefault(sym, {}).setdefault(tc, []).append(cid)
   64|     for sym, class_map in by_symbol.items():
   65|         if len(class_map) >= 2:
   66|             classes = sorted(class_map)
   67|             cids = [c for lst in class_map.values() for c in lst]
   68|             flags.append(
   69|                 DivergenceFlag(
   70|                     kind="co_retrieval_divergence",
   71|                     symbol_or_id=sym,
   72|                     truth_classes=classes,
   73|                     chunk_ids=cids,
   74|                     detail=f"{sym} appears in truth classes {classes}",
   75|                     conflict={
   76|                         "type": "TruthConflict",
   77|                         "symbol": sym,
   78|                         "classes": {
   79|                             tc: class_map[tc] for tc in classes
   80|                         },
   81|                         "resolution": None,
   82|                         "note": "retriever does not pick a winner",
   83|                     },
   84|                 )
   85|             )
   86| 
   87|     # 2. superseded_hit
   88|     for hit in hits:
   89|         status = str(getattr(hit, "lifecycle_status", "LIVE") or "LIVE")
   90|         if is_non_live(status):
   91|             flags.append(
   92|                 DivergenceFlag(
   93|                     kind="superseded_hit",
   94|                     symbol_or_id=getattr(hit, "chunk_id", ""),
   95|                     truth_classes=[getattr(hit, "truth_class", "")],
   96|                     chunk_ids=[getattr(hit, "chunk_id", "")],
   97|                     detail=(
   98|                         f"{status}: {getattr(hit, 'status_evidence', '')}".strip(": ")
   99|                     ),
  100|                 )
  101|             )
  102| 
  103|     # 3. stale_citation — path:line that no longer resolves (±30 window check)
  104|     if repo_root is not None:
  105|         for hit in hits:
  106|             text = getattr(hit, "text", "") or ""
  107|             for m in _PATH_LINE_RE.finditer(text):
  108|                 rel = m.group("path")
  109|                 line_no = int(m.group("line"))
  110|                 target = repo_root / rel
  111|                 if not target.is_file():
  112|                     flags.append(
  113|                         DivergenceFlag(
  114|                             kind="stale_citation",
  115|                             symbol_or_id=f"{rel}:{line_no}",
  116|                             chunk_ids=[getattr(hit, "chunk_id", "")],
  117|                             detail=f"cited path missing: {rel}",
  118|                         )
  119|                     )
  120|                     continue
  121|                 try:
  122|                     n_lines = sum(1 for _ in target.open(encoding="utf-8", errors="replace"))
  123|                 except OSError:
  124|                     flags.append(
  125|                         DivergenceFlag(
  126|                             kind="stale_citation",
  127|                             symbol_or_id=f"{rel}:{line_no}",
  128|                             chunk_ids=[getattr(hit, "chunk_id", "")],
  129|                             detail=f"cited path unreadable: {rel}",
  130|                         )
  131|                     )
  132|                     continue
  133|                 # ±30 window must still land inside the file
  134|                 if line_no < 1 or line_no > n_lines:
  135|                     flags.append(
  136|                         DivergenceFlag(
  137|                             kind="stale_citation",
  138|                             symbol_or_id=f"{rel}:{line_no}",
  139|                             chunk_ids=[getattr(hit, "chunk_id", "")],
  140|                             detail=(
  141|                                 f"line {line_no} outside file ({n_lines} lines)"
  142|                             ),
  143|                         )
  144|                     )
  145| 
  146|     # 4. confidence_carry
  147|     for hit in hits:
  148|         conf = getattr(hit, "confidence", "") or ""
  149|         validated = getattr(hit, "validated", "") or ""
  150|         revalidate = getattr(hit, "revalidate_by", "") or ""
  151|         if conf or validated or revalidate:
  152|             flags.append(
  153|                 DivergenceFlag(
  154|                     kind="confidence_carry",
  155|                     symbol_or_id=getattr(hit, "chunk_id", ""),
  156|                     truth_classes=[getattr(hit, "truth_class", "")],
  157|                     chunk_ids=[getattr(hit, "chunk_id", "")],
  158|                     detail=(
  159|                         f"Confidence={conf!r}; Validated={validated!r}; "
  160|                         f"Revalidate-by={revalidate!r}"
  161|                     ),
  162|                 )
  163|             )
  164| 
  165|     return flags

### retrieval.divergence:_symbols_of  (src/retrieval/divergence.py:33-46)
   33| def _symbols_of(hit: Any) -> set[str]:
   34|     out: set[str] = set()
   35|     ids = getattr(hit, "ids", "") or ""
   36|     for part in str(ids).split(","):
   37|         part = part.strip()
   38|         if part:
   39|             out.add(part)
   40|     symbols = getattr(hit, "symbols", "") or ""
   41|     for part in str(symbols).split(","):
   42|         part = part.strip()
   43|         if part:
   44|             out.add(part)
   45|     # also pull F-/FM- etc from text lightly via ids already populated
   46|     return out

### retrieval.lexical:LexicalIndex.lookup_records  (src/retrieval/lexical.py:1033-1060)
 1033|     def lookup_records(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
 1034|         """Exact id / substring lookup over typed registry records."""
 1035|         q_ids = set(_ID_IN_QUERY.findall(query))
 1036|         q_ids.update(extract_ids(query))
 1037|         q_lower = query.lower()
 1038| 
 1039|         rec_pq = self._records_parquet()
 1040|         if rec_pq.exists():
 1041|             try:
 1042|                 return self._lookup_records_parquet(rec_pq, q_ids, q_lower, limit)
 1043|             except Exception:
 1044|                 pass
 1045| 
 1046|         path = self._records_jsonl()
 1047|         if not path.is_file():
 1048|             return []
 1049|         out: list[dict[str, Any]] = []
 1050|         with path.open(encoding="utf-8") as fh:
 1051|             for line in fh:
 1052|                 line = line.strip()
 1053|                 if not line:
 1054|                     continue
 1055|                 row = json.loads(line)
 1056|                 if self._record_matches(row, q_ids, q_lower):
 1057|                     out.append(row)
 1058|                 if len(out) >= limit:
 1059|                     break
 1060|         return out

### retrieval.lexical:LexicalIndex._lookup_records_parquet  (src/retrieval/lexical.py:1062-1086)
 1062|     def _lookup_records_parquet(
 1063|         self,
 1064|         rec_pq: Path,
 1065|         q_ids: set[str],
 1066|         q_lower: str,
 1067|         limit: int,
 1068|     ) -> list[dict[str, Any]]:
 1069|         from utils.duckdb_query import duckdb_available, open_views
 1070| 
 1071|         if not duckdb_available():
 1072|             raise RuntimeError("duckdb unavailable")
 1073|         con = open_views({"records": str(rec_pq).replace("\\", "/")}, read_only=True)
 1074|         try:
 1075|             rows = con.execute("SELECT * FROM records").fetchall()
 1076|             cols = [d[0] for d in con.description]
 1077|         finally:
 1078|             con.close()
 1079|         out: list[dict[str, Any]] = []
 1080|         for rec in rows:
 1081|             row = dict(zip(cols, rec))
 1082|             if self._record_matches(row, q_ids, q_lower):
 1083|                 out.append(row)
 1084|             if len(out) >= limit:
 1085|                 break
 1086|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.truth_tier:is_non_live  src/retrieval/truth_tier.py:332  `def is_non_live(status: str) -> bool:`  - True when a status must never be ranked silently beside live truth.
- retrieval.truth_tier:extract_ids  src/retrieval/truth_tier.py:317  `def extract_ids(text: str, limit: int = 40) -> tuple[str, ...]:`  - Extract governed ids (F-/FM-/SEM-/CC-/CT-/MC-...) from chunk text.
- retrieval.lexical:LexicalIndex._record_matches  src/retrieval/lexical.py:1089  `def _record_matches(row: dict[str, Any], q_ids: set[str], q_lower: str) -> bool:`
- retrieval.lexical:LexicalIndex._index_dir  src/retrieval/lexical.py:281  `def _index_dir(self) -> Path:`
- utils.duckdb_query:duckdb_available  src/utils/duckdb_query.py:91  `def duckdb_available() -> bool:`  - True when duckdb imported. Callers degrade or skip when False.
- utils.duckdb_query:open_views  src/utils/duckdb_query.py:370  `def open_views(`  - Open an in-memory DuckDB connection with one VIEW per name→glob entry.
TRIVIAL (omitted, <= 4 lines): LexicalIndex._records_parquet, LexicalIndex._records_jsonl

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET C-0173 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0173 (tier C) - root retrieval.vector_store:VectorStore.add_chunks
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): VectorStore.add_chunks -> VectorStore._get_collection -> VectorStore._get_client -> VectorStore.persist [i] -> VectorStore._build_keyword_index -> VectorStore.count [i] -> VectorStore.delete_collection [i]
- Called from: retrieval.vector_store:VectorStore.hybrid_search

CODE (only these functions are under review; STUBS are context only)
### retrieval.vector_store:VectorStore.add_chunks  (src/retrieval/vector_store.py:87-135)
   87|     def add_chunks(
   88|         self,
   89|         chunks: list[Chunk],
   90|         embeddings: list[list[float]],
   91|         doc: Document,
   92|     ) -> None:
   93|         """Add a batch of chunks (with pre-computed embeddings) to the store."""
   94|         if not chunks or not embeddings:
   95|             return
   96|         assert len(chunks) == len(embeddings), "chunks/embeddings length mismatch"
   97| 
   98|         collection = self._get_collection()
   99|         ids: list[str] = []
  100|         metadatas: list[dict] = []
  101|         documents: list[str] = []
  102| 
  103|         for chunk, emb in zip(chunks, embeddings):
  104|             cid = chunk.chunk_id
  105|             ids.append(cid)
  106|             documents.append(chunk.text)
  107|             meta = {
  108|                 "chunk_id": cid,
  109|                 "domain": chunk.domain,
  110|                 "filepath": str(doc.path.relative_to(self.config.repo_root)),
  111|                 "filename": doc.path.name,
  112|                 "heading": chunk.heading,
  113|                 "start_line": str(chunk.start_line),
  114|                 "end_line": str(chunk.end_line),
  115|             }
  116|             # Add any extra metadata from the chunk
  117|             for k, v in chunk.metadata.items():
  118|                 if k not in meta:
  119|                     meta[k] = v
  120|             metadatas.append(meta)
  121| 
  122|             # Store for keyword index
  123|             self._chunk_texts[cid] = chunk.text
  124|             self._chunk_metadata[cid] = meta
  125| 
  126|         # Use upsert with batching to respect ChromaDB's max batch size
  127|         max_batch = 1000
  128|         for batch_start in range(0, len(ids), max_batch):
  129|             batch_end = batch_start + max_batch
  130|             collection.upsert(
  131|                 embeddings=embeddings[batch_start:batch_end],
  132|                 documents=documents[batch_start:batch_end],
  133|                 metadatas=metadatas[batch_start:batch_end],
  134|                 ids=ids[batch_start:batch_end],
  135|             )

### retrieval.vector_store:VectorStore._get_collection  (src/retrieval/vector_store.py:361-377)
  361|     def _get_collection(self):
  362|         if self._collection is None:
  363|             import chromadb
  364|             client = self._get_client()
  365|             # Use no default embedding function since we pass pre-computed embeddings
  366|             try:
  367|                 self._collection = client.get_collection(
  368|                     "tradelatest_rag",
  369|                     embedding_function=None,
  370|                 )
  371|             except Exception:
  372|                 self._collection = client.create_collection(
  373|                     name="tradelatest_rag",
  374|                     embedding_function=None,
  375|                     metadata={"hnsw:space": "cosine"},
  376|                 )
  377|         return self._collection

### retrieval.vector_store:VectorStore._get_client  (src/retrieval/vector_store.py:352-359)
  352|     def _get_client(self):
  353|         if self._client is None:
  354|             import chromadb
  355|             self.config.chroma_path.mkdir(parents=True, exist_ok=True)
  356|             self._client = chromadb.PersistentClient(
  357|                 path=str(self.config.chroma_path),
  358|             )
  359|         return self._client

### retrieval.vector_store:VectorStore._build_keyword_index  (src/retrieval/vector_store.py:186-217)
  186|     def _build_keyword_index(self) -> None:
  187|         """Build an inverted index for keyword search (TF-IDF style)."""
  188|         import math
  189|         self._keyword_index.clear()
  190|         num_docs = len(self._chunk_texts)
  191|         if num_docs == 0:
  192|             return
  193| 
  194|         # Term frequency per document
  195|         tf: dict[str, dict[str, int]] = {}
  196|         df: dict[str, int] = {}  # document frequency
  197| 
  198|         for cid, text in self._chunk_texts.items():
  199|             terms = self._tokenize(text)
  200|             tf[cid] = {}
  201|             seen_terms = set()
  202|             for term in terms:
  203|                 tf[cid][term] = tf[cid].get(term, 0) + 1
  204|                 if term not in seen_terms:
  205|                     df[term] = df.get(term, 0) + 1
  206|                     seen_terms.add(term)
  207| 
  208|         # Compute TF-IDF scores
  209|         for cid, term_counts in tf.items():
  210|             max_tf = max(term_counts.values()) if term_counts else 1
  211|             for term, count in term_counts.items():
  212|                 tf_val = count / max_tf
  213|                 idf_val = math.log((num_docs + 1) / (df.get(term, 0) + 1)) + 1
  214|                 score = tf_val * idf_val
  215|                 if term not in self._keyword_index:
  216|                     self._keyword_index[term] = []
  217|                 self._keyword_index[term].append((cid, score))

### retrieval.vector_store:VectorStore.delete_collection  (src/retrieval/vector_store.py:341-348)
  341|     def delete_collection(self) -> None:
  342|         """Delete the entire collection (for full rebuild)."""
  343|         client = self._get_client()
  344|         try:
  345|             client.delete_collection("tradelatest_rag")
  346|         except Exception:
  347|             pass
  348|         self._collection = None
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.vector_store:VectorStore._tokenize  src/retrieval/vector_store.py:380  `def _tokenize(text: str) -> list[str]:`  - Tokenize text into lowercase terms for keyword search.
TRIVIAL (omitted, <= 4 lines): VectorStore.persist, VectorStore.count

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


============================== PACKET C-0174 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0174 (tier C) - root retrieval.vector_store:VectorStore.hybrid_search
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): VectorStore.hybrid_search -> VectorStore._require_keyword_index_loaded -> Embedder.__init__ -> VectorStore._keyword_search -> VectorStore._tokenize -> VectorStore._structural_boost -> VectorStore._fuse_results -> Embedder.embed [i]
- Called from: retrieval.vector_store:VectorStore._build_keyword_index

CODE (only these functions are under review; STUBS are context only)
### retrieval.vector_store:VectorStore.hybrid_search  (src/retrieval/vector_store.py:143-182)
  143|     def hybrid_search(
  144|         self,
  145|         query: str,
  146|         top_k: int = 10,
  147|         domain_filter: str | None = None,
  148|     ) -> list[SearchResult]:
  149|         """Hybrid search: semantic + keyword + structural boost.
  150| 
  151|         Args:
  152|             query: The search query string.
  153|             top_k: Number of results to return.
  154|             domain_filter: Optional domain to restrict results to.
  155| 
  156|         Returns:
  157|             Ranked list of SearchResult objects.
  158|         """
  159|         self._require_keyword_index_loaded()
  160|         collection = self._get_collection()
  161| 
  162|         # 1. Semantic search via ChromaDB (use our own embedder for query encoding)
  163|         from retrieval.embedding import Embedder
  164|         embedder = Embedder(self.config)
  165|         query_embedding = embedder.embed(query)
  166| 
  167|         where = {"domain": domain_filter} if domain_filter else None
  168|         sem_results = collection.query(
  169|             query_embeddings=[query_embedding],
  170|             n_results=top_k * 2,  # fetch more for fusion
  171|             where=where,
  172|         )
  173| 
  174|         # 2. Keyword search (BM25-style)
  175|         kw_results = self._keyword_search(query, top_k=top_k * 2, domain_filter=domain_filter)
  176| 
  177|         # 3. Structural boost: exact symbol/heading matches
  178|         struct_boost = self._structural_boost(query)
  179| 
  180|         # 4. Fusion: combine scores
  181|         fused = self._fuse_results(sem_results, kw_results, struct_boost, top_k)
  182|         return fused

### retrieval.vector_store:VectorStore._require_keyword_index_loaded  (src/retrieval/vector_store.py:67-83)
   67|     def _require_keyword_index_loaded(self) -> None:
   68|         """Fail loud when hybrid search would silently degrade to semantic-only.
   69| 
   70|         `_chunk_texts` / `_keyword_index` are only populated in `add_chunks()` +
   71|         `persist()`. A fresh process that opens an on-disk Chroma collection has
   72|         neither, so `_keyword_search` returned {} and results were labelled
   73|         "hybrid" while being semantic-only. That defect must never be invisible.
   74|         """
   75|         if not self._chunk_texts or not self._keyword_index:
   76|             raise RuntimeError(
   77|                 "VectorStore keyword index is not loaded in this process. "
   78|                 "hybrid_search would silently degrade to semantic-only. "
   79|                 "Rebuild via add_chunks()+persist(), or use the DuckDB/Parquet "
   80|                 "lexical index (retrieval.index_store / lexical). "
   81|                 f"chunk_texts={len(self._chunk_texts)} "
   82|                 f"keyword_terms={len(self._keyword_index)}"
   83|             )

### retrieval.vector_store:VectorStore._keyword_search  (src/retrieval/vector_store.py:219-243)
  219|     def _keyword_search(
  220|         self,
  221|         query: str,
  222|         top_k: int = 10,
  223|         domain_filter: str | None = None,
  224|     ) -> dict[str, float]:
  225|         """BM25-style keyword search over the inverted index."""
  226|         query_terms = self._tokenize(query)
  227|         scores: dict[str, float] = {}
  228| 
  229|         for term in query_terms:
  230|             for cid, score in self._keyword_index.get(term, []):
  231|                 if domain_filter:
  232|                     meta = self._chunk_metadata.get(cid, {})
  233|                     if meta.get("domain") != domain_filter:
  234|                         continue
  235|                 scores[cid] = scores.get(cid, 0) + score
  236| 
  237|         # Normalize by query length
  238|         if query_terms:
  239|             scores = {k: v / len(query_terms) for k, v in scores.items()}
  240| 
  241|         # Return top_k
  242|         sorted_scores = sorted(scores.items(), key=lambda x: -x[1])[:top_k]
  243|         return dict(sorted_scores)

### retrieval.vector_store:VectorStore._tokenize  (src/retrieval/vector_store.py:380-399)
  380|     def _tokenize(text: str) -> list[str]:
  381|         """Tokenize text into lowercase terms for keyword search."""
  382|         text = text.lower()
  383|         # Split on non-alphanumeric characters (keep underscores)
  384|         terms = re.findall(r'[a-z0-9_]+', text)
  385|         # Filter very short terms and common stopwords
  386|         stopwords = {
  387|             "the", "a", "an", "is", "are", "was", "were", "be", "been",
  388|             "being", "have", "has", "had", "do", "does", "did", "will",
  389|             "would", "could", "should", "may", "might", "shall", "can",
  390|             "to", "of", "in", "for", "on", "with", "at", "by", "from",
  391|             "as", "into", "through", "during", "before", "after", "above",
  392|             "below", "between", "out", "off", "over", "under", "again",
  393|             "further", "then", "once", "here", "there", "when", "where",
  394|             "why", "how", "all", "each", "every", "both", "few", "more",
  395|             "most", "other", "some", "such", "no", "nor", "not", "only",
  396|             "own", "same", "so", "than", "too", "very", "just", "because",
  397|             "but", "and", "or", "if", "while", "that", "this", "it", "its",
  398|         }
  399|         return [t for t in terms if len(t) > 2 and t not in stopwords]

### retrieval.vector_store:VectorStore._structural_boost  (src/retrieval/vector_store.py:245-264)
  245|     def _structural_boost(self, query: str) -> dict[str, float]:
  246|         """Detect exact symbol/heading matches and return boost scores."""
  247|         boost: dict[str, float] = {}
  248|         query_lower = query.lower()
  249| 
  250|         for cid, meta in self._chunk_metadata.items():
  251|             # Check heading match
  252|             heading = meta.get("heading", "").lower()
  253|             if heading and (heading in query_lower or query_lower in heading):
  254|                 boost[cid] = boost.get(cid, 0) + self.config.structural_boost
  255| 
  256|             # Check symbol match (Python class/function names)
  257|             symbols = meta.get("symbols", "").lower()
  258|             if symbols:
  259|                 for sym in symbols.split(","):
  260|                     sym = sym.strip()
  261|                     if sym and (sym in query_lower or query_lower in sym):
  262|                         boost[cid] = boost.get(cid, 0) + self.config.structural_boost
  263| 
  264|         return boost

### retrieval.vector_store:VectorStore._fuse_results  (src/retrieval/vector_store.py:268-332)
  268|     def _fuse_results(
  269|         self,
  270|         sem_results: dict,
  271|         kw_scores: dict[str, float],
  272|         struct_boost: dict[str, float],
  273|         top_k: int,
  274|     ) -> list[SearchResult]:
  275|         """Fuse semantic + keyword + structural scores into a single ranked list."""
  276|         alpha = self.config.hybrid_alpha
  277|         fused: dict[str, dict] = {}
  278| 
  279|         # Semantic results
  280|         if sem_results.get("ids"):
  281|             for i, cid_list in enumerate(sem_results["ids"]):
  282|                 for j, cid in enumerate(cid_list):
  283|                     sem_score = 1.0 - (j / max(len(cid_list), 1))  # rank-based
  284|                     if cid not in fused:
  285|                         fused[cid] = {"sem": 0.0, "kw": 0.0, "struct": 0.0, "text": "", "meta": {}}
  286|                     fused[cid]["sem"] = max(fused[cid]["sem"], sem_score)
  287|                     if sem_results.get("documents") and sem_results["documents"][i]:
  288|                         fused[cid]["text"] = sem_results["documents"][i][j]
  289|                     if sem_results.get("metadatas") and sem_results["metadatas"][i]:
  290|                         fused[cid]["meta"] = sem_results["metadatas"][i][j]
  291| 
  292|         # Keyword scores
  293|         for cid, kw_score in kw_scores.items():
  294|             if cid not in fused:
  295|                 fused[cid] = {"sem": 0.0, "kw": 0.0, "struct": 0.0, "text": "", "meta": {}}
  296|             fused[cid]["kw"] = kw_score
  297|             if not fused[cid]["text"]:
  298|                 fused[cid]["text"] = self._chunk_texts.get(cid, "")
  299|             if not fused[cid]["meta"]:
  300|                 fused[cid]["meta"] = self._chunk_metadata.get(cid, {})
  301| 
  302|         # Structural boost
  303|         for cid, boost in struct_boost.items():
  304|             if cid not in fused:
  305|                 fused[cid] = {"sem": 0.0, "kw": 0.0, "struct": 0.0, "text": "", "meta": {}}
  306|             fused[cid]["struct"] = boost
  307|             if not fused[cid]["text"]:
  308|                 fused[cid]["text"] = self._chunk_texts.get(cid, "")
  309|             if not fused[cid]["meta"]:
  310|                 fused[cid]["meta"] = self._chunk_metadata.get(cid, {})
  311| 
  312|         # Compute combined score
  313|         results: list[SearchResult] = []
  314|         for cid, scores in fused.items():
  315|             combined = (
  316|                 alpha * scores["sem"]
  317|                 + (1 - alpha) * scores["kw"]
  318|                 + scores["struct"]
  319|             )
  320|             meta = scores.get("meta", {})
  321|             results.append(SearchResult(
  322|                 chunk_id=cid,
  323|                 text=scores["text"],
  324|                 score=combined,
  325|                 domain=meta.get("domain", ""),
  326|                 filepath=meta.get("filepath", ""),
  327|                 heading=meta.get("heading", ""),
  328|                 metadata=meta,
  329|             ))
  330| 
  331|         results.sort(key=lambda r: -r.score)
  332|         return results[:top_k]
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.vector_store:VectorStore._get_collection  src/retrieval/vector_store.py:361  `def _get_collection(self):`
- replay.replay_memory_engine:ReplayMemoryEngine.query  src/replay/replay_memory_engine.py:183  `def query(self, feature_vector: list, cluster_id: int) -> dict:`  - Query memory for a cluster-conditioned intelligence summary.
- retrieval.embedding:Embedder._get_model  src/retrieval/embedding.py:56  `def _get_model(self):`  - Lazy-load the SentenceTransformer model.
TRIVIAL (omitted, <= 4 lines): Embedder.__init__, Embedder.embed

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


============================== PACKET C-0212 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0212 (tier C) - root retrieval.lexical:LexicalIndex.search
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): check_lineage_conflicts -> LexicalIndex._load_jsonl [i] -> LexicalIndex._bm25_from_parquet [i] -> _as_str -> LexicalIndex._passes_filters -> _as_int -> LexicalIndex._bm25_from_memory [i] -> LexicalIndex._routing_extra_chunks [i]
- Called from: retrieval.lexical:LexicalIndex._file_route_from_memory, retrieval.lexical:LexicalIndex._file_route_from_parquet, retrieval.lexical:LexicalIndex._finish_hit, retrieval.lexical:LexicalIndex._record_matches, retrieval.lexical:LexicalIndex._routing_from_memory
KNOWN (already recorded - do NOT re-report these):
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated

CODE (only these functions are under review; STUBS are context only)
### utils.duckdb_query:check_lineage_conflicts  (src/utils/duckdb_query.py:292-353)
  292| def check_lineage_conflicts(report: dict[str, dict], *, verbose: bool = False) -> dict:
  293|     """Refuse-or-pass over an ALREADY-BUILT `{name: lineage_record}` report (each record
  294|     shaped like `read_view_lineage`'s return). Kept separate from `read_view_lineage` so a
  295|     family-aware caller (bar_matrix's sidecar-manifest lineage, which carries no run_id/
  296|     corpus_sha256 COLUMN at all) can merge its own per-name records into the SAME conflict
  297|     check `open_views` runs internally — one definition of what counts as a conflict, not
  298|     two that could silently diverge. Raises `LineageConflictError` when:
  299|       * any single view spans MORE THAN ONE run_id or corpus_sha256;
  300|       * two ATTRIBUTABLE views disagree on run_id or corpus_sha256.
  301|     A view carrying neither column is UNATTRIBUTABLE — reported by name (when `verbose`),
  302|     never silently treated as compatible with the attributable views."""
  303|     internally_split = {
  304|         name: r for name, r in report.items()
  305|         if len(r["run_ids"]) > 1 or len(r["corpus_shas"]) > 1
  306|     }
  307|     if internally_split:
  308|         lines = [
  309|             f"    {name}: run_ids={r['run_ids']} corpus_shas={r['corpus_shas']}"
  310|             for name, r in internally_split.items()
  311|         ]
  312|         raise LineageConflictError(
  313|             "view(s) span MORE THAN ONE run — a family's projection directory holds "
  314|             "records from different emits:\n" + "\n".join(lines) +
  315|             "\n  --run-dir alone cannot catch this; it scopes by PATH, not by the "
  316|             "run_id/corpus_sha256 actually inside the files."
  317|         )
  318| 
  319|     attributable = {name: r for name, r in report.items() if r["attributable"]}
  320|     run_id_sets = {
  321|         name: frozenset(r["run_ids"]) for name, r in attributable.items() if r["run_ids"]
  322|     }
  323|     sha_sets = {
  324|         name: frozenset(r["corpus_shas"]) for name, r in attributable.items() if r["corpus_shas"]
  325|     }
  326|     if len(set(run_id_sets.values())) > 1:
  327|         raise LineageConflictError(
  328|             "attributable views disagree on run_id:\n" +
  329|             "\n".join(f"    {name}: {sorted(v)}" for name, v in run_id_sets.items()) +
  330|             "\n  Views from different runs do not join safely — the join would return "
  331|             "rows silently pairing the wrong records, or zero rows, either way without "
  332|             "saying so."
  333|         )
  334|     if len(set(sha_sets.values())) > 1:
  335|         raise LineageConflictError(
  336|             "attributable views disagree on corpus_sha256:\n" +
  337|             "\n".join(f"    {name}: {sorted(v)}" for name, v in sha_sets.items())
  338|         )
  339| 
  340|     if verbose:
  341|         unattributable = sorted(name for name, r in report.items() if not r["attributable"])
  342|         run_id = next(iter(next(iter(run_id_sets.values()), frozenset())), None)
  343|         corpus = next(iter(next(iter(sha_sets.values()), frozenset())), None)
  344|         print(
  345|             f"lineage: run_id={run_id or 'n/a'}  "
  346|             f"corpus={((corpus or '')[:12] + '...') if corpus else 'n/a'}"
  347|             f"  views={','.join(sorted(attributable))}"
  348|         )
  349|         print(
  350|             f"         UNATTRIBUTABLE (no run identity in-record): "
  351|             f"{','.join(unattributable) or '(none)'}"
  352|         )
  353|     return report

### retrieval.lexical:LexicalIndex._load_jsonl  (src/retrieval/lexical.py:386-413)
  386|     def _load_jsonl(self, chunks_path: Path, postings_path: Path) -> None:
  387|         with chunks_path.open(encoding="utf-8") as fh:
  388|             for line in fh:
  389|                 line = line.strip()
  390|                 if not line:
  391|                     continue
  392|                 row = json.loads(line)
  393|                 self._chunks[row["chunk_id"]] = row
  394| 
  395|         with postings_path.open(encoding="utf-8") as fh:
  396|             for line in fh:
  397|                 line = line.strip()
  398|                 if not line:
  399|                     continue
  400|                 row = json.loads(line)
  401|                 term = row["term"]
  402|                 cid = row["chunk_id"]
  403|                 tf = int(row["tf"])
  404|                 self._postings.setdefault(term, []).append((cid, tf))
  405| 
  406|         for term, posting in self._postings.items():
  407|             self._df[term] = len({cid for cid, _ in posting})
  408| 
  409|         lengths = [int(c.get("token_count") or 0) for c in self._chunks.values()]
  410|         self._n_docs = len(self._chunks)
  411|         self._avgdl = (sum(lengths) / self._n_docs) if self._n_docs else 0.0
  412|         self._backend = "jsonl"
  413|         self._loaded = True

### retrieval.lexical:LexicalIndex._bm25_from_parquet  (src/retrieval/lexical.py:547-607)
  547|     def _bm25_from_parquet(
  548|         self,
  549|         q_terms: list[str],
  550|         k1: float,
  551|         b: float,
  552|         N: int,
  553|         avgdl: float,
  554|         truth_class_filter: str | None,
  555|         include_historical: bool,
  556|     ) -> tuple[dict[str, float], dict[str, dict[str, Any]]]:
  557|         scores: dict[str, float] = {}
  558|         used: dict[str, dict[str, Any]] = {}
  559|         uniq = list(dict.fromkeys(q_terms))
  560|         if not uniq:
  561|             return scores, used
  562| 
  563|         df_rows = self._con.execute(
  564|             "SELECT term, COUNT(DISTINCT chunk_id)::BIGINT AS df "
  565|             "FROM postings WHERE term IN (SELECT UNNEST(?::VARCHAR[])) "
  566|             "GROUP BY term",
  567|             [uniq],
  568|         ).fetchall()
  569|         df_map = {_as_str(term): int(df or 0) for term, df in df_rows}
  570| 
  571|         posting_rows = self._con.execute(
  572|             "SELECT term, chunk_id, CAST(tf AS INTEGER) AS tf "
  573|             "FROM postings WHERE term IN (SELECT UNNEST(?::VARCHAR[]))",
  574|             [uniq],
  575|         ).fetchall()
  576|         if not posting_rows:
  577|             return scores, used
  578| 
  579|         chunk_rows = self._con.execute(
  580|             "SELECT * FROM chunks WHERE chunk_id IN ("
  581|             "  SELECT DISTINCT chunk_id FROM postings "
  582|             "  WHERE term IN (SELECT UNNEST(?::VARCHAR[]))"
  583|             ")",
  584|             [uniq],
  585|         ).fetchall()
  586|         cols = [d[0] for d in self._con.description]
  587|         chunks_by_id = {
  588|             _as_str(row[cols.index("chunk_id")]): dict(zip(cols, row))
  589|             for row in chunk_rows
  590|         }
  591| 
  592|         for term, cid, tf in posting_rows:
  593|             term_s = _as_str(term)
  594|             cid_s = _as_str(cid)
  595|             chunk = chunks_by_id.get(cid_s)
  596|             if chunk is None:
  597|                 continue
  598|             if not self._passes_filters(chunk, truth_class_filter, include_historical):
  599|                 continue
  600|             df = df_map.get(term_s, 0)
  601|             idf = math.log(1.0 + (N - df + 0.5) / (df + 0.5))
  602|             dl = _as_int(chunk.get("token_count"), 0) or 1
  603|             tf_i = _as_int(tf, 0)
  604|             tf_norm = (tf_i * (k1 + 1.0)) / (tf_i + k1 * (1.0 - b + b * dl / avgdl))
  605|             scores[cid_s] = scores.get(cid_s, 0.0) + idf * tf_norm
  606|             used[cid_s] = chunk
  607|         return scores, used

### retrieval.lexical:_as_str  (src/retrieval/lexical.py:60-65)
   60| def _as_str(value: Any, default: str = "") -> str:
   61|     if value is None:
   62|         return default
   63|     if isinstance(value, bytes):
   64|         return value.decode("utf-8", errors="replace")
   65|     return str(value)

### retrieval.lexical:LexicalIndex._passes_filters  (src/retrieval/lexical.py:610-620)
  610|     def _passes_filters(
  611|         chunk: dict[str, Any],
  612|         truth_class_filter: str | None,
  613|         include_historical: bool,
  614|     ) -> bool:
  615|         tc = _as_str(chunk.get("truth_class"), "")
  616|         if truth_class_filter and tc != truth_class_filter:
  617|             return False
  618|         if not include_historical and tc == "HISTORICAL":
  619|             return False
  620|         return True

### retrieval.lexical:_as_int  (src/retrieval/lexical.py:68-77)
   68| def _as_int(value: Any, default: int = 0) -> int:
   69|     if value is None or value == "":
   70|         return default
   71|     try:
   72|         return int(value)
   73|     except (TypeError, ValueError):
   74|         try:
   75|             return int(float(value))
   76|         except (TypeError, ValueError):
   77|             return default

### retrieval.lexical:LexicalIndex._bm25_from_memory  (src/retrieval/lexical.py:517-545)
  517|     def _bm25_from_memory(
  518|         self,
  519|         q_terms: list[str],
  520|         k1: float,
  521|         b: float,
  522|         N: int,
  523|         avgdl: float,
  524|         truth_class_filter: str | None,
  525|         include_historical: bool,
  526|     ) -> tuple[dict[str, float], dict[str, dict[str, Any]]]:
  527|         scores: dict[str, float] = {}
  528|         used: dict[str, dict[str, Any]] = {}
  529|         for term in q_terms:
  530|             posting = self._postings.get(term)
  531|             if not posting:
  532|                 continue
  533|             df = self._df.get(term, 0)
  534|             idf = math.log(1.0 + (N - df + 0.5) / (df + 0.5))
  535|             for cid, tf in posting:
  536|                 chunk = self._chunks.get(cid)
  537|                 if chunk is None:
  538|                     continue
  539|                 if not self._passes_filters(chunk, truth_class_filter, include_historical):
  540|                     continue
  541|                 dl = int(chunk.get("token_count") or 0) or 1
  542|                 tf_norm = (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / avgdl))
  543|                 scores[cid] = scores.get(cid, 0.0) + idf * tf_norm
  544|                 used[cid] = chunk
  545|         return scores, used

### retrieval.lexical:LexicalIndex._routing_extra_chunks  (src/retrieval/lexical.py:902-933)
  902|     def _routing_extra_chunks(
  903|         self,
  904|         q_terms: list[str],
  905|         q_ids: set[str],
  906|         q_stems: set[str],
  907|         truth_class_filter: str | None,
  908|         include_historical: bool,
  909|     ) -> dict[str, dict[str, Any]]:
  910|         """Cheap candidate *adds* via ID / stem / filepath / symbols / heading.
  911| 
  912|         These union into the BM25 pool; they do not replace BM25. Candidate-gen
  913|         sweep showed symbol/ID routing was cheap (+1.1% at N=500) but unused at
  914|         query time — wire it here as adds only.
  915|         """
  916|         limit = int(self.config.routing_extra_limit)
  917|         extra: dict[str, dict[str, Any]] = {}
  918|         route_terms: list[str] = []
  919|         for t in list(q_stems) + list(q_terms):
  920|             t = (t or "").strip().lower()
  921|             if len(t) < 3:
  922|                 continue
  923|             if t not in route_terms:
  924|                 route_terms.append(t)
  925|         route_terms = route_terms[:12]
  926| 
  927|         if self._backend == "parquet" and self._con is not None:
  928|             self._routing_from_parquet(extra, q_ids, route_terms, limit)
  929|         else:
  930|             self._routing_from_memory(
  931|                 extra, q_ids, route_terms, truth_class_filter, include_historical, limit
  932|             )
  933|         return extra
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.lexical:LexicalIndex._routing_from_parquet  src/retrieval/lexical.py:935  `def _routing_from_parquet(`
- retrieval.lexical:LexicalIndex._routing_from_memory  src/retrieval/lexical.py:978  `def _routing_from_memory(`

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


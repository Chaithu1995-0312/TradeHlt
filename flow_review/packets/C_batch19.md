
============================== PACKET C-0155 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0155 (tier C) - root retrieval.chunking:chunk_document
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): chunk_document -> Chunker.chunk [i] -> Chunker._chunk_python -> Chunker._chunk_with_overlap -> Chunker._chunk_markdown -> Chunker._chunk_yaml -> Chunker._chunk_json -> Chunker._chunk_paragraph
- Called from: retrieval.index_store:IndexStore.build

CODE (only these functions are under review; STUBS are context only)
### retrieval.chunking:Chunker.chunk  (src/retrieval/chunking.py:68-92)
   68|     def chunk(self, doc: Document) -> list[Chunk]:
   69|         """Chunk a single document into semantically-meaningful pieces."""
   70|         ext = doc.path.suffix.lower()
   71|         lines = doc.content.splitlines()
   72| 
   73|         if ext == ".py":
   74|             chunks = self._chunk_python(doc, lines)
   75|         elif ext == ".md":
   76|             chunks = self._chunk_markdown(doc, lines)
   77|         elif ext in (".yaml", ".yml"):
   78|             chunks = self._chunk_yaml(doc, lines)
   79|         elif ext in (".json", ".jsonl"):
   80|             chunks = self._chunk_json(doc, lines)
   81|         else:
   82|             chunks = self._chunk_paragraph(doc, lines)
   83| 
   84|         # Apply max-chars post-processing: if a chunk is too large,
   85|         # split it further at paragraph boundaries.
   86|         final: list[Chunk] = []
   87|         for c in chunks:
   88|             if len(c) <= self.config.chunk_max_chars:
   89|                 final.append(c)
   90|             else:
   91|                 final.extend(self._split_oversized(c))
   92|         return final

### retrieval.chunking:Chunker._chunk_python  (src/retrieval/chunking.py:96-179)
   96|     def _chunk_python(self, doc: Document, lines: list[str]) -> list[Chunk]:
   97|         """Chunk Python source using AST class/function boundaries."""
   98|         chunks: list[Chunk] = []
   99|         content = doc.content
  100|         try:
  101|             tree = ast.parse(content, filename=str(doc.path))
  102|         except SyntaxError:
  103|             # Fallback to line-level splitting
  104|             return self._chunk_with_overlap(doc, lines)
  105| 
  106|         # Get top-level nodes sorted by line number
  107|         nodes = [n for n in ast.walk(tree)
  108|                  if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef,
  109|                                    ast.AsyncFunctionDef))
  110|                  and hasattr(n, 'lineno') and hasattr(n, 'end_lineno')]
  111|         nodes.sort(key=lambda n: n.lineno)
  112| 
  113|         prev_end = 1
  114|         for node in nodes:
  115|             start = node.lineno
  116|             end = node.end_lineno or start
  117|             if isinstance(node, ast.Module):
  118|                 continue  # handled via module docstring below
  119| 
  120|             # Extract module-level docstring as its own chunk if not covered
  121|             if start > prev_end and prev_end == 1:
  122|                 docstring_lines = lines[0:start - 1]
  123|                 docstring_text = "\n".join(d.strip() for d in docstring_lines if d.strip())
  124|                 if docstring_text:
  125|                     chunks.append(Chunk(
  126|                         doc_path=doc.path,
  127|                         domain=doc.domain,
  128|                         chunk_id=f"{doc.path}::docstring",
  129|                         text=docstring_text,
  130|                         start_line=1,
  131|                         end_line=start - 1,
  132|                         heading="module-docstring",
  133|                         metadata={**doc.metadata},
  134|                     ))
  135| 
  136|             # Extract function/class docstring
  137|             docstring = ast.get_docstring(node) or ""
  138|             body_start = start
  139|             if docstring and content.count(docstring, content.find(node.name)) > 0:
  140|                 body_start = start + docstring.count("\n") + 1
  141| 
  142|             chunk_lines = lines[start - 1:end]
  143|             chunk_text = "\n".join(chunk_lines)
  144|             name = node.name
  145| 
  146|             # Ensure unique chunk IDs by appending line number
  147|             unique_id = f"{doc.path}::{name}::L{start}"
  148|             chunks.append(Chunk(
  149|                 doc_path=doc.path,
  150|                 domain=doc.domain,
  151|                 chunk_id=unique_id,
  152|                 text=chunk_text,
  153|                 start_line=start,
  154|                 end_line=end,
  155|                 heading=name,
  156|                 metadata={
  157|                     **doc.metadata,
  158|                     "construct_type": type(node).__name__,
  159|                     "construct_name": name,
  160|                 },
  161|             ))
  162|             prev_end = end + 1
  163| 
  164|         # Lines after last construct
  165|         if prev_end <= len(lines):
  166|             tail = "\n".join(lines[prev_end - 1:]).strip()
  167|             if tail:
  168|                 chunks.append(Chunk(
  169|                     doc_path=doc.path,
  170|                     domain=doc.domain,
  171|                     chunk_id=f"{doc.path}::tail",
  172|                     text=tail,
  173|                     start_line=prev_end,
  174|                     end_line=len(lines),
  175|                     heading="<module-tail>",
  176|                     metadata={**doc.metadata},
  177|                 ))
  178| 
  179|         return chunks

### retrieval.chunking:Chunker._chunk_with_overlap  (src/retrieval/chunking.py:314-334)
  314|     def _chunk_with_overlap(self, doc: Document, lines: list[str]) -> list[Chunk]:
  315|         """Split into chunks delimited by blank lines, with configurable overlap."""
  316|         chunks: list[Chunk] = []
  317|         paragraphs = re.split(r'\n\s*\n', doc.content)
  318|         start_line = 1
  319|         for para in paragraphs:
  320|             para_lines = para.splitlines()
  321|             end_line = start_line + len(para_lines) - 1
  322|             text = para.strip()
  323|             if text:
  324|                 chunks.append(Chunk(
  325|                     doc_path=doc.path,
  326|                     domain=doc.domain,
  327|                     chunk_id=f"{doc.path}::L{start_line}",
  328|                     text=text,
  329|                     start_line=start_line,
  330|                     end_line=end_line,
  331|                     metadata={**doc.metadata},
  332|                 ))
  333|             start_line = end_line + 2
  334|         return chunks

### retrieval.chunking:Chunker._chunk_markdown  (src/retrieval/chunking.py:183-227)
  183|     def _chunk_markdown(self, doc: Document, lines: list[str]) -> list[Chunk]:
  184|         """Chunk Markdown at heading (## or ###) boundaries."""
  185|         chunks: list[Chunk] = []
  186|         current_chunk: list[str] = []
  187|         current_heading = ""
  188|         start_line = 1
  189| 
  190|         for i, line in enumerate(lines, 1):
  191|             heading_match = re.match(r'^(#{2,3})\s+(.+)$', line)
  192|             if heading_match:
  193|                 if current_chunk:
  194|                     text = "\n".join(current_chunk).strip()
  195|                     if text:
  196|                         chunks.append(Chunk(
  197|                             doc_path=doc.path,
  198|                             domain=doc.domain,
  199|                             chunk_id=f"{doc.path}::{current_heading or 'preamble'}::L{start_line}",
  200|                             text=text,
  201|                             start_line=start_line,
  202|                             end_line=i - 1,
  203|                             heading=current_heading,
  204|                             metadata={**doc.metadata},
  205|                         ))
  206|                 current_chunk = [line]
  207|                 current_heading = heading_match.group(2).strip()
  208|                 start_line = i
  209|             else:
  210|                 current_chunk.append(line)
  211| 
  212|         # Last chunk
  213|         if current_chunk:
  214|             text = "\n".join(current_chunk).strip()
  215|             if text:
  216|                 chunks.append(Chunk(
  217|                     doc_path=doc.path,
  218|                     domain=doc.domain,
  219|                     chunk_id=f"{doc.path}::{current_heading or 'tail'}::L{start_line}",
  220|                     text=text,
  221|                     start_line=start_line,
  222|                     end_line=len(lines),
  223|                     heading=current_heading,
  224|                     metadata={**doc.metadata},
  225|                 ))
  226| 
  227|         return chunks

### retrieval.chunking:Chunker._chunk_yaml  (src/retrieval/chunking.py:231-273)
  231|     def _chunk_yaml(self, doc: Document, lines: list[str]) -> list[Chunk]:
  232|         """Chunk YAML at top-level key boundaries."""
  233|         chunks: list[Chunk] = []
  234|         current: list[str] = []
  235|         current_key = ""
  236|         start_line = 1
  237| 
  238|         for i, line in enumerate(lines, 1):
  239|             key_match = re.match(r'^(\w[\w_]*):', line)
  240|             if key_match and not line.startswith((" ", "\t")):
  241|                 if current:
  242|                     text = "\n".join(current).strip()
  243|                     if text:
  244|                         chunks.append(Chunk(
  245|                             doc_path=doc.path,
  246|                             domain=doc.domain,
  247|                             chunk_id=f"{doc.path}::{current_key}::L{start_line}",
  248|                             text=text,
  249|                             start_line=start_line,
  250|                             end_line=i - 1,
  251|                             heading=current_key,
  252|                             metadata={**doc.metadata, "yaml_key": current_key},
  253|                         ))
  254|                 current = [line]
  255|                 current_key = key_match.group(1)
  256|                 start_line = i
  257|             else:
  258|                 current.append(line)
  259| 
  260|         if current:
  261|             text = "\n".join(current).strip()
  262|             if text:
  263|                 chunks.append(Chunk(
  264|                     doc_path=doc.path,
  265|                     domain=doc.domain,
  266|                     chunk_id=f"{doc.path}::{current_key or 'root'}::L{start_line}",
  267|                     text=text,
  268|                     start_line=start_line,
  269|                     end_line=len(lines),
  270|                     heading=current_key,
  271|                     metadata={**doc.metadata, "yaml_key": current_key},
  272|                 ))
  273|         return chunks

### retrieval.chunking:Chunker._chunk_json  (src/retrieval/chunking.py:277-306)
  277|     def _chunk_json(self, doc: Document, lines: list[str]) -> list[Chunk]:
  278|         """Chunk JSONL/JSON. Registry JSONL files are typed records via index_store ? not per-line chunks."""
  279|         # Registries are typed records (see RetrievalConfig.registry_sources).
  280|         # Per-line chunking here produced the 85% governance-JSONL index skew.
  281|         try:
  282|             rel = doc.path.relative_to(self.config.repo_root).as_posix()
  283|         except ValueError:
  284|             rel = doc.metadata.get("filepath", "")
  285|         registry = set(self.config.registry_sources)
  286|         if rel in registry:
  287|             return []  # handled by IndexStore._load_registry_records
  288|         # Also skip if corpus already excluded registries; belt-and-braces for direct callers.
  289|         if rel.endswith(".jsonl") and any(rel.endswith(Path(r).name) or rel == r for r in registry):
  290|             return []
  291|         chunks: list[Chunk] = []
  292|         for i, line in enumerate(lines, 1):
  293|             stripped = line.strip()
  294|             if stripped:
  295|                 text = stripped[:self.config.chunk_max_chars] if len(stripped) > self.config.chunk_max_chars else stripped
  296|                 chunks.append(Chunk(
  297|                     doc_path=doc.path,
  298|                     domain=doc.domain,
  299|                     chunk_id=f"{doc.path}::L{i}",
  300|                     text=text,
  301|                     start_line=i,
  302|                     end_line=i,
  303|                     heading="json-record",
  304|                     metadata={**doc.metadata, "line": str(i)},
  305|                 ))
  306|         return chunks
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.config:build_default_config  src/retrieval/config.py:154  `def build_default_config() -> RetrievalConfig:`  - Build a RetrievalConfig from the literals that ran when fields had defaults.
- retrieval.chunking:Chunker.__init__  src/retrieval/chunking.py:65  `def __init__(self, config: RetrievalConfig) -> None:`
- retrieval.chunking:Chunker._split_oversized  src/retrieval/chunking.py:338  `def _split_oversized(self, chunk: Chunk) -> list[Chunk]:`  - Split an oversized chunk at paragraph boundaries.
TRIVIAL (omitted, <= 4 lines): chunk_document, Chunker._chunk_paragraph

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


============================== PACKET C-0156 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0156 (tier C) - root retrieval.claude_integration:get_formatted_context
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_formatted_context -> get_context -> format_context -> Retriever.format_compact [i]
- Called from: retrieval.claude_integration:rag_grounded, scripts.rag_index:cmd_query

CODE (only these functions are under review; STUBS are context only)
### retrieval.claude_integration:get_formatted_context  (src/retrieval/claude_integration.py:59-67)
   59| def get_formatted_context(
   60|     query: str,
   61|     top_k: int | None = None,
   62|     domain_filter: str | None = None,
   63|     max_tokens: int = 2000,
   64|     compact: bool = False,
   65| ) -> str:
   66|     ctx = get_context(query, top_k, domain_filter, max_tokens)
   67|     return format_context(ctx, compact=compact)

### retrieval.claude_integration:get_context  (src/retrieval/claude_integration.py:36-49)
   36| def get_context(
   37|     query: str,
   38|     top_k: int | None = None,
   39|     domain_filter: str | None = None,
   40|     max_tokens: int = 2000,
   41|     ensure_domains: list[str] | None = None,
   42| ) -> ContextAssembly:
   43|     pipe = _get_pipeline()
   44|     return pipe.retrieve_assembly(
   45|         query=query,
   46|         top_k=top_k or pipe.config.top_k_default,
   47|         domain_filter=domain_filter,
   48|         max_tokens=max_tokens,
   49|     )

### retrieval.retriever:Retriever.format_compact  (src/retrieval/retriever.py:228-250)
  228|     def format_compact(self, ctx: ContextAssembly) -> str:
  229|         lines = [
  230|             "## RAG: " + ctx.query,
  231|             (
  232|                 f"({ctx.total_chunks} spans / {', '.join(sorted(ctx.domains_covered))}, "
  233|                 f"{ctx.retrieval_time_ms}ms, flags={len(ctx.divergence_flags)})"
  234|             ),
  235|             "",
  236|         ]
  237|         for i, chunk in enumerate(ctx.chunks[:5], 1):
  238|             excerpt = chunk.text[:200].replace("\n", " ")
  239|             marker = (
  240|                 f" [{chunk.lifecycle_status}]"
  241|                 if chunk.lifecycle_status not in ("", "LIVE")
  242|                 else ""
  243|             )
  244|             lines.append(
  245|                 f"{i}. `{chunk.filepath}` [{chunk.truth_class}]{marker} "
  246|                 f"L{chunk.start_line}-{chunk.end_line} — {excerpt}…"
  247|             )
  248|         if len(ctx.chunks) > 5:
  249|             lines.append(f"… and {len(ctx.chunks) - 5} more")
  250|         return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.claude_integration:_get_pipeline  src/retrieval/claude_integration.py:29  `def _get_pipeline() -> RetrievalPipeline:`
- retrieval:RetrievalPipeline.retrieve_assembly  src/retrieval/__init__.py:110  `def retrieve_assembly(`
- retrieval.retriever:Retriever.format_for_claude  src/retrieval/retriever.py:167  `def format_for_claude(self, ctx: ContextAssembly) -> str:`  - Tier-partitioned prompt block — never a blended paragraph.
TRIVIAL (omitted, <= 4 lines): format_context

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


============================== PACKET C-0157 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0157 (tier C) - root retrieval.claude_integration:GroundingGate.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GroundingGate.__init__ -> _get_pipeline -> GroundingGate.is_active [i] -> _env_required -> rag_grounded [i]
- Called from: retrieval.claude_integration:format_context, retrieval.claude_integration:get_context, scripts.rag_index:cmd_verify

CODE (only these functions are under review; STUBS are context only)
### retrieval.claude_integration:rag_grounded  (src/retrieval/claude_integration.py:197-212)
  197| def rag_grounded(task_fn: Callable) -> Callable:
  198|     import functools
  199| 
  200|     @functools.wraps(task_fn)
  201|     def wrapper(*args, **kwargs):
  202|         task_desc = kwargs.get("task_description", args[0] if args else "")
  203|         if task_desc:
  204|             ctx = get_context(str(task_desc))
  205|             kwargs["_rag_context"] = ctx
  206|             kwargs["_rag_context_str"] = format_context(ctx)
  207|         else:
  208|             kwargs["_rag_context"] = None
  209|             kwargs["_rag_context_str"] = ""
  210|         return task_fn(*args, **kwargs)
  211| 
  212|     return wrapper
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval:RetrievalPipeline.__init__  src/retrieval/__init__.py:74  `def __init__(self, config: RetrievalConfig | None = None) -> None:`
- retrieval.config:build_default_config  src/retrieval/config.py:154  `def build_default_config() -> RetrievalConfig:`  - Build a RetrievalConfig from the literals that ran when fields had defaults.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- retrieval.claude_integration:get_context  src/retrieval/claude_integration.py:36  `def get_context(`
- retrieval.claude_integration:format_context  src/retrieval/claude_integration.py:52  `def format_context(ctx: ContextAssembly, compact: bool = False) -> str:`
TRIVIAL (omitted, <= 4 lines): GroundingGate.__init__, _get_pipeline, GroundingGate.is_active, _env_required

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


============================== PACKET C-0158 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0158 (tier C) - root retrieval.claude_integration:EnterpriseGate.verify
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EnterpriseGate.verify -> GroundingGate.verify -> extract_ids -> _ground_ids -> RetrievalPipeline.retrieve_assembly [i] -> Monitor.record_query [i] -> Monitor._append_log -> Monitor.record_query_latency [i]
- Called from: retrieval.claude_integration:get_context, retrieval.corpus:CorpusDiscoverer._read_document, retrieval.index_store:IndexStore._chunk_to_row, retrieval.lexical:LexicalIndex.lookup_records, retrieval.lexical:LexicalIndex.search
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### retrieval.claude_integration:EnterpriseGate.verify  (src/retrieval/claude_integration.py:180-194)
  180|     def verify(  # type: ignore[override]
  181|         self,
  182|         task_description: str,
  183|         proposed_code_or_recommendation: str = "",
  184|         min_chunks: int = 1,
  185|         ground: bool = True,
  186|     ) -> dict:
  187|         result = GroundingGate.verify(self, task_description, ground=ground)
  188|         # Preserve old keys for callers that still expect them
  189|         result["grounded"] = not bool(result.get("refused")) and result.get("spans", 0) >= min_chunks
  190|         result["retrieved_chunks"] = [c.chunk_id for c in self.pipeline.retrieve_assembly(task_description).chunks]
  191|         result["score"] = 1.0 if result["grounded"] else 0.0
  192|         result["reason"] = result.get("note", "")
  193|         _ = proposed_code_or_recommendation  # intentionally unused — substring theater removed
  194|         return result

### retrieval.claude_integration:GroundingGate.verify  (src/retrieval/claude_integration.py:140-173)
  140|     def verify(self, query: str, ground: bool = True) -> dict[str, Any]:
  141|         ctx = self.pipeline.retrieve_assembly(query, top_k=10)
  142|         ids: list[str] = []
  143|         for ch in ctx.chunks:
  144|             ids.extend([x for x in (ch.ids or "").split(",") if x])
  145|         ids.extend(extract_ids(query))
  146|         # de-dupe preserve order
  147|         seen: set[str] = set()
  148|         uniq: list[str] = []
  149|         for i in ids:
  150|             if i not in seen:
  151|                 seen.add(i)
  152|                 uniq.append(i)
  153| 
  154|         grounded = _ground_ids(uniq) if ground and uniq else []
  155|         refused = [g for g in grounded if g.get("status") == "REFUSED"]
  156|         return {
  157|             "ok": True,
  158|             "query": query,
  159|             "spans": len(ctx.chunks),
  160|             "truth_classes": sorted(ctx.domains_covered),
  161|             "divergence_flags": [
  162|                 {"kind": f.kind, "detail": f.detail, "symbol_or_id": f.symbol_or_id}
  163|                 for f in ctx.divergence_flags
  164|             ],
  165|             "ids": uniq,
  166|             "grounding": grounded,
  167|             "refused": refused,
  168|             "note": (
  169|                 "REFUSED must never be smoothed into prose"
  170|                 if refused
  171|                 else "retrieval is not grounding; statuses are verbatim"
  172|             ),
  173|         }

### retrieval.truth_tier:extract_ids  (src/retrieval/truth_tier.py:317-329)
  317| def extract_ids(text: str, limit: int = 40) -> tuple[str, ...]:
  318|     """Extract governed ids (F-/FM-/SEM-/CC-/CT-/MC-...) from chunk text.
  319| 
  320|     Returns a sorted, deduplicated tuple capped at *limit* so a pathological
  321|     document cannot bloat the index. These are join keys for the grounding
  322|     step, not claims -- presence of an id asserts nothing about it.
  323|     """
  324|     if not text:
  325|         return ()
  326|     hits: set[str] = set()
  327|     for pattern in _ID_PATTERNS:
  328|         hits.update(pattern.findall(text))
  329|     return tuple(sorted(hits)[:limit])

### retrieval.claude_integration:_ground_ids  (src/retrieval/claude_integration.py:70-126)
   70| def _ground_ids(ids: list[str]) -> list[dict[str, Any]]:
   71|     """Route each id through semantic_grounding; never invent a status."""
   72|     results: list[dict[str, Any]] = []
   73|     try:
   74|         from governance import semantic_grounding as sg  # type: ignore
   75|     except Exception as exc:  # noqa: BLE001
   76|         return [
   77|             {
   78|                 "id": i,
   79|                 "status": "UNANSWERABLE",
   80|                 "detail": f"semantic_grounding import failed: {exc}",
   81|             }
   82|             for i in ids
   83|         ]
   84| 
   85|     # Prefer a public API if present; otherwise report UNKNOWN rather than faking.
   86|     ground_fn = None
   87|     for name in ("ground", "ground_id", "verify_id", "lookup", "adjudicate"):
   88|         cand = getattr(sg, name, None)
   89|         if callable(cand):
   90|             ground_fn = cand
   91|             break
   92| 
   93|     for i in ids:
   94|         if ground_fn is None:
   95|             results.append(
   96|                 {
   97|                     "id": i,
   98|                     "status": "UNKNOWN",
   99|                     "detail": "semantic_grounding has no callable ground/lookup API",
  100|                 }
  101|             )
  102|             continue
  103|         try:
  104|             raw = ground_fn(i)
  105|         except Exception as exc:  # noqa: BLE001
  106|             results.append({"id": i, "status": "UNANSWERABLE", "detail": str(exc)})
  107|             continue
  108| 
  109|         status = None
  110|         detail = ""
  111|         if isinstance(raw, dict):
  112|             status = (
  113|                 raw.get("status")
  114|                 or raw.get("verdict")
  115|                 or raw.get("grounding_status")
  116|             )
  117|             detail = str(raw.get("detail") or raw.get("reason") or raw)
  118|         else:
  119|             status = str(raw)
  120|             detail = str(raw)
  121|         status_u = str(status or "UNKNOWN").upper()
  122|         # Never smooth REFUSED
  123|         if "REFUSED" in status_u:
  124|             status_u = "REFUSED"
  125|         results.append({"id": i, "status": status_u, "detail": detail, "raw": raw})
  126|     return results

### retrieval:RetrievalPipeline.retrieve_assembly  (src/retrieval/__init__.py:110-125)
  110|     def retrieve_assembly(
  111|         self,
  112|         query: str,
  113|         top_k: int = 10,
  114|         domain_filter: str | None = None,
  115|         max_tokens: int | None = None,
  116|     ) -> ContextAssembly:
  117|         ctx = self.retriever.retrieve(
  118|             query,
  119|             top_k=top_k,
  120|             domain_filter=domain_filter,
  121|             max_tokens=max_tokens,
  122|         )
  123|         self.monitor.record_query(query, len(ctx.chunks))
  124|         self.monitor.record_query_latency(query, ctx.retrieval_time_ms / 1000.0)
  125|         return ctx

### retrieval.monitor:Monitor.record_query  (src/retrieval/monitor.py:71-80)
   71|     def record_query(self, query: str, num_results: int) -> None:
   72|         """Record a query event (call from RetrievalPipeline.retrieve)."""
   73|         event = {
   74|             "event": "query",
   75|             "timestamp": time.time(),
   76|             "query": query[:200],  # truncate for privacy
   77|             "num_results": num_results,
   78|         }
   79|         self._queries.append(event)
   80|         self._append_log(event)

### retrieval.monitor:Monitor._append_log  (src/retrieval/monitor.py:204-211)
  204|     def _append_log(self, event: dict) -> None:
  205|         """Append a JSON event to the metrics log file."""
  206|         try:
  207|             self._log_path.parent.mkdir(parents=True, exist_ok=True)
  208|             with self._log_path.open("a", encoding="utf-8") as f:
  209|                 f.write(json.dumps(event) + "\n")
  210|         except OSError:
  211|             pass  # best-effort logging

### retrieval.monitor:Monitor.record_query_latency  (src/retrieval/monitor.py:82-91)
   82|     def record_query_latency(self, query: str, elapsed_s: float) -> None:
   83|         """Record query latency (call from the retriever)."""
   84|         event = {
   85|             "event": "latency",
   86|             "timestamp": time.time(),
   87|             "query": query[:200],
   88|             "latency_s": round(elapsed_s, 4),
   89|         }
   90|         self._queries.append(event)
   91|         self._append_log(event)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.retrieve[2]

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


============================== PACKET C-0161 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0161 (tier C) - root retrieval.corpus:CorpusDiscoverer.discover_domain
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CorpusDiscoverer.discover_domain -> CorpusDiscoverer.discover_class -> CorpusDiscoverer.discover -> CorpusDiscoverer._relative -> CorpusDiscoverer._should_exclude -> classify_path -> CorpusDiscoverer._read_document -> CorpusDiscoverer._enrich_python
- Called from: retrieval.index_store:IndexStore.build, scripts.rag_index:cmd_discover, scripts.research.feature_region_oos_study:study_instrument

CODE (only these functions are under review; STUBS are context only)
### retrieval.corpus:CorpusDiscoverer.discover  (src/retrieval/corpus.py:77-113)
   77|     def discover(self) -> list[Document]:
   78|         """Walk the repository and return all indexable documents.
   79| 
   80|         Deterministic: paths are globbed, de-duplicated, and sorted before
   81|         reading, so two runs over an unchanged tree return an identical list.
   82|         """
   83|         candidates: set[Path] = set()
   84|         for pattern in self.config.include_patterns:
   85|             for path in self.config.repo_root.glob(pattern):
   86|                 if path.is_file():
   87|                     candidates.add(path)
   88| 
   89|         docs: list[Document] = []
   90|         seen_hashes: dict[str, Path] = {}
   91| 
   92|         for path in sorted(candidates):
   93|             rel = self._relative(path)
   94|             if rel is None or self._should_exclude(rel):
   95|                 continue
   96|             # Registries are loaded as typed records by index_store, not chunked
   97|             # as text — this is what kills the 85% governance-JSONL skew.
   98|             if rel in self.config.registry_sources:
   99|                 continue
  100|             assignment = classify_path(rel)
  101|             if not assignment.indexable:
  102|                 continue
  103|             doc = self._read_document(path, rel, assignment)
  104|             if doc is None:
  105|                 continue
  106|             # Content-hash dedupe: the backstop for any near-duplicate copy the
  107|             # path exclusions missed. First path wins (sorted order => stable).
  108|             if doc.content_sha in seen_hashes:
  109|                 continue
  110|             seen_hashes[doc.content_sha] = path
  111|             docs.append(doc)
  112| 
  113|         return docs

### retrieval.corpus:CorpusDiscoverer._relative  (src/retrieval/corpus.py:126-131)
  126|     def _relative(self, path: Path) -> str | None:
  127|         """Repo-relative POSIX path, or None if the path escapes the root."""
  128|         try:
  129|             return path.relative_to(self.config.repo_root).as_posix()
  130|         except ValueError:
  131|             return None

### retrieval.corpus:CorpusDiscoverer._should_exclude  (src/retrieval/corpus.py:133-164)
  133|     def _should_exclude(self, rel: str) -> bool:
  134|         """Segment- and prefix-precise exclusion against a repo-relative path.
  135| 
  136|         A pattern matches when it is a path prefix, a whole path segment, or a
  137|         filename suffix (e.g. ".generated.md"). Crucially it is NOT a bare
  138|         substring test against the absolute path, which is what previously
  139|         dropped `session-log-archive/` via the "archive" rule.
  140|         """
  141|         segments = rel.split("/")
  142|         for pattern in self.config.exclude_patterns:
  143|             pat = pattern.replace("\\", "/").strip()
  144|             if not pat:
  145|                 continue
  146|             if pat.endswith("/"):
  147|                 if rel.startswith(pat) or f"/{pat}" in f"/{rel}":
  148|                     return True
  149|                 continue
  150|             if pat.startswith("."):
  151|                 # Suffix rule (".generated.md") or dot-segment (".venv").
  152|                 if rel.endswith(pat) or pat in segments:
  153|                     return True
  154|                 continue
  155|             if "/" in pat:
  156|                 if rel == pat or rel.startswith(pat + "/") or f"/{pat}/" in f"/{rel}":
  157|                     return True
  158|                 continue
  159|             if pat in segments:
  160|                 return True
  161|             # Filename-fragment rule (e.g. "master_crypto_training").
  162|             if pat in segments[-1]:
  163|                 return True
  164|         return False

### retrieval.truth_tier:classify_path  (src/retrieval/truth_tier.py:198-217)
  198| def classify_path(rel_path: str) -> TierAssignment:
  199|     """Classify a repo-relative path into its truth class and authority rank.
  200| 
  201|     Args:
  202|         rel_path: Repo-relative path. Windows separators are normalised.
  203| 
  204|     Returns:
  205|         TierAssignment. `indexable` is False for DERIVED sources and for
  206|         anything no rule matched.
  207|     """
  208|     norm = rel_path.replace("\\", "/").lstrip("./")
  209|     for rule_id, pattern, truth_class, rank in _COMPILED_RULES:
  210|         if pattern.search(norm):
  211|             return TierAssignment(
  212|                 truth_class=truth_class,
  213|                 authority_rank=rank,
  214|                 rule=rule_id,
  215|                 indexable=(truth_class != "DERIVED"),
  216|             )
  217|     return UNCLASSIFIED

### retrieval.corpus:CorpusDiscoverer._read_document  (src/retrieval/corpus.py:166-196)
  166|     def _read_document(self, path: Path, rel: str, assignment) -> Document | None:
  167|         """Read a file into a classified Document, or None if unusable."""
  168|         try:
  169|             if path.stat().st_size > self.config.max_file_bytes:
  170|                 return None
  171|             content = path.read_text(encoding="utf-8", errors="replace")
  172|         except OSError:
  173|             return None
  174|         if len(content.strip()) < 10:
  175|             return None
  176| 
  177|         doc = Document(
  178|             path=path,
  179|             truth_class=assignment.truth_class,
  180|             authority_rank=assignment.authority_rank,
  181|             tier_rule=assignment.rule,
  182|             content=content,
  183|             content_sha=hashlib.sha256(content.encode("utf-8")).hexdigest(),
  184|             ids=extract_ids(content),
  185|             metadata={
  186|                 "filepath": rel,
  187|                 "filename": path.name,
  188|                 "extension": path.suffix,
  189|                 "truth_class": assignment.truth_class,
  190|                 "authority_rank": str(assignment.authority_rank),
  191|                 "tier_rule": assignment.rule,
  192|             },
  193|         )
  194|         if path.suffix == ".py":
  195|             self._enrich_python(doc)
  196|         return doc

### retrieval.corpus:CorpusDiscoverer._enrich_python  (src/retrieval/corpus.py:198-215)
  198|     def _enrich_python(self, doc: Document) -> None:
  199|         """Extract class/function names from a Python module for symbol search.
  200| 
  201|         Exact symbol matching is the single highest-value signal for this
  202|         corpus — queries here are overwhelmingly symbol-shaped
  203|         ("UltronRiskGate", "rr_fusion", "compute_crt_levels").
  204|         """
  205|         try:
  206|             tree = ast.parse(doc.content, filename=str(doc.path))
  207|         except (SyntaxError, ValueError):
  208|             return
  209|         names: list[str] = []
  210|         for node in ast.walk(tree):
  211|             if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
  212|                 names.append(node.name)
  213|         if names:
  214|             # Deterministic and capped, so the metadata cannot bloat the index.
  215|             doc.metadata["symbols"] = ",".join(sorted(set(names))[:80])
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.truth_tier:extract_ids  src/retrieval/truth_tier.py:317  `def extract_ids(text: str, limit: int = 40) -> tuple[str, ...]:`  - Extract governed ids (F-/FM-/SEM-/CC-/CT-/MC-...) from chunk text.
TRIVIAL (omitted, <= 4 lines): CorpusDiscoverer.discover_domain, CorpusDiscoverer.discover_class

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


============================== PACKET C-0162 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0162 (tier C) - root retrieval.embedding:Embedder.embed_batch
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Embedder.embed_batch -> Embedder._get_model -> Embedder.embed_dim [i]
- Called from: retrieval.embedding:Embedder.embed

CODE (only these functions are under review; STUBS are context only)
### retrieval.embedding:Embedder.embed_batch  (src/retrieval/embedding.py:36-48)
   36|     def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
   37|         """Embed a batch of texts into vectors.
   38| 
   39|         Batching improves throughput via GPU/CPU parallelism.
   40|         """
   41|         model = self._get_model()
   42|         vectors = model.encode(
   43|             list(texts),
   44|             batch_size=self.config.index_batch_size,
   45|             normalize_embeddings=True,
   46|             show_progress_bar=False,
   47|         )
   48|         return [v.tolist() for v in vectors]

### retrieval.embedding:Embedder._get_model  (src/retrieval/embedding.py:56-68)
   56|     def _get_model(self):
   57|         """Lazy-load the SentenceTransformer model."""
   58|         if self._model is None:
   59|             from sentence_transformers import SentenceTransformer
   60|             t0 = time.time()
   61|             self._model = SentenceTransformer(
   62|                 self._model_name,
   63|                 cache_folder=str(self.config.repo_root / "data" / "models"),
   64|             )
   65|             elapsed = time.time() - t0
   66|             # Log model load time (accessible via monitor)
   67|             self._load_time = elapsed
   68|         return self._model
TRIVIAL (omitted, <= 4 lines): Embedder.embed_dim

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


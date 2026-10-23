
============================== PACKET C-0102 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0102 (tier C) - root control_plane.retrieval_api:KnowledgeAPI.status_payload
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.retrieval_api] (authority: src/control_plane/retrieval_api.py module docstring)
  - KnowledgeAPI: truth-tier RAG surface; returns {"ok": bool, ...} and never raises to the HTTP layer; pipeline is dependency-injected when provided.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): KnowledgeAPI.status_payload -> KnowledgeAPI._pipe -> RetrievalPipeline.__init__ -> build_default_config -> CorpusDiscoverer.__init__ -> Chunker.__init__ -> IndexStore.__init__ -> LexicalIndex.__init__
- Called from: control_plane.retrieval_api:KnowledgeAPI.search_payload, retrieval.chunking:chunk_document, retrieval.claude_integration:_get_pipeline, retrieval.retriever:Retriever.__init__, scripts._tmp_measure_rag_ranking:measure
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### control_plane.retrieval_api:KnowledgeAPI.status_payload  (src/control_plane/retrieval_api.py:34-40)
   34|     def status_payload(self) -> dict[str, Any]:
   35|         try:
   36|             pipe = self._pipe()
   37|             st = pipe.index_store.status()
   38|             return {"ok": True, **st}
   39|         except Exception as exc:  # noqa: BLE001 — API never raises
   40|             return {"ok": False, "error": str(exc)}

### control_plane.retrieval_api:KnowledgeAPI._pipe  (src/control_plane/retrieval_api.py:26-32)
   26|     def _pipe(self) -> Any:
   27|         if self._pipeline is not None:
   28|             return self._pipeline
   29|         from retrieval import RetrievalPipeline
   30| 
   31|         self._pipeline = RetrievalPipeline()
   32|         return self._pipeline

### retrieval:RetrievalPipeline.__init__  (src/retrieval/__init__.py:74-89)
   74|     def __init__(self, config: RetrievalConfig | None = None) -> None:
   75|         self.config = config or build_default_config()
   76|         self.corpus = CorpusDiscoverer(self.config)
   77|         self.chunker = Chunker(self.config)
   78|         self.index_store = IndexStore(self.config)
   79|         self.lexical = LexicalIndex(self.config)
   80|         self.monitor = Monitor(self.config)
   81|         self.retriever = Retriever(self.lexical, self.config)
   82|         # Legacy attribute kept so old callers referencing pipe.store don't crash
   83|         # on attribute access; hybrid_search will fail loud if invoked.
   84|         self.store = None
   85|         if VectorStore is not None:
   86|             try:
   87|                 self.store = VectorStore(self.config)
   88|             except Exception:
   89|                 self.store = None

### retrieval.config:build_default_config  (src/retrieval/config.py:154-257)
  154| def build_default_config() -> RetrievalConfig:
  155|     """Build a RetrievalConfig from the literals that ran when fields had defaults.
  156| 
  157|     Environment overrides stay one-argument reads: an unset variable leaves the
  158|     literal. A present variable replaces that one field.
  159|     """
  160|     cfg = RetrievalConfig(
  161|         repo_root=_REPO_ROOT,
  162|         index_dir=_REPO_ROOT / "data" / "rag",
  163|         metrics_log_path=None,
  164|         chroma_path=_REPO_ROOT / "data" / "chroma_db",
  165|         embedding_model="all-MiniLM-L6-v2",
  166|         embedding_dim=384,
  167|         chunk_max_chars=1500,
  168|         chunk_overlap_chars=200,
  169|         top_k_default=10,
  170|         bm25_k1=1.2,
  171|         bm25_b=0.75,
  172|         exact_id_boost=4.0,
  173|         symbol_boost=2.5,
  174|         heading_boost=1.5,
  175|         truth_class_weights={
  176|             "CURRENT": 1.25,
  177|             "RECORDED": 1.20,
  178|             "INTENDED": 1.15,
  179|             "REFERENCE": 1.00,
  180|             "HISTORICAL": 0.55,
  181|             "DERIVED": 0.0,
  182|         },
  183|         non_live_penalty=0.35,
  184|         candidate_n=600,
  185|         stem_boost=4.0,
  186|         short_chunk_penalty=0.4,
  187|         short_chunk_max_tokens=8,
  188|         json_record_penalty=0.35,
  189|         file_agg_boost=0.35,
  190|         routing_extra_limit=120,
  191|         file_route_boost=7.0,
  192|         file_route_max_files=8,
  193|         file_route_chunks_per_file=6,
  194|         include_patterns=[
  195|             "CLAUDE.md",
  196|             "README.md",
  197|             "active_models.yaml",
  198|             "assistant_project.md",
  199|             "llm_project_assistant.md",
  200|             "docs/**/*.md",
  201|             "docs/governance/**/*.yaml",
  202|             "docs/governance/**/*.yml",
  203|             "docs/governance/**/*.json",
  204|             "configs/formulas/**/*.yaml",
  205|             "configs/formulas/**/*.yml",
  206|             "configs/production/ACTIVE_VERSION",
  207|             "configs/production/*.json",
  208|             "configs/**/*.yaml",
  209|             "configs/**/*.json",
  210|             "src/**/*.py",
  211|             "tests/**/*.py",
  212|             "scripts/**/*.py",
  213|         ],
  214|         exclude_patterns=[
  215|             "__pycache__",
  216|             ".git",
  217|             ".pytest_cache",
  218|             "node_modules",
  219|             "venv",
  220|             ".venv",
  221|             ".claude/worktrees",
  222|             "msip_1_verification_package",
  223|             "reports/_ours_backup",
  224|             ".grok/scratch-design",
  225|             "context/",
  226|             ".generated.md",
  227|             "logs/",
  228|             "data/chroma_db",
  229|             "data/rag",
  230|             "data/mt5",
  231|             "master_crypto_training",
  232|         ],
  233|         registry_sources=[
  234|             "data/findings.jsonl",
  235|             "data/hypothesis_registry.jsonl",
  236|             "data/framework_registry.jsonl",
  237|             "data/script_registry.jsonl",
  238|             "data/jsonl_claim_catalog.jsonl",
  239|         ],
  240|         max_file_bytes=2_000_000,
  241|         index_batch_size=32,
  242|         monitor_window=1000,
  243|     )
  244|     if os.environ.get("RAG_INDEX_DIR"):
  245|         cfg.index_dir = Path(os.environ["RAG_INDEX_DIR"])
  246|     if os.environ.get("RAG_CHROMA_PATH"):
  247|         cfg.chroma_path = Path(os.environ["RAG_CHROMA_PATH"])
  248|     if os.environ.get("RAG_EMBEDDING_MODEL"):
  249|         cfg.embedding_model = os.environ["RAG_EMBEDDING_MODEL"]
  250|     if os.environ.get("RAG_TOP_K"):
  251|         cfg.top_k_default = int(os.environ["RAG_TOP_K"])
  252|     if os.environ.get("RAG_CANDIDATE_N"):
  253|         try:
  254|             cfg.candidate_n = max(1, int(os.environ["RAG_CANDIDATE_N"]))
  255|         except ValueError:
  256|             pass
  257|     return cfg

### retrieval.lexical:LexicalIndex.__init__  (src/retrieval/lexical.py:267-277)
  267|     def __init__(self, config: RetrievalConfig) -> None:
  268|         self.config = config
  269|         # Memory path (tiny JSONL fixtures only). Empty on the Parquet path.
  270|         self._chunks: dict[str, dict[str, Any]] = {}
  271|         self._postings: dict[str, list[tuple[str, int]]] = {}  # term -> [(cid, tf)]
  272|         self._df: dict[str, int] = {}
  273|         self._avgdl: float = 0.0
  274|         self._n_docs: int = 0
  275|         self._loaded = False
  276|         self._con: Any = None  # duckdb connection when parquet-backed
  277|         self._backend: str = ""  # "parquet" | "jsonl"
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.index_store:IndexStore.status  src/retrieval/index_store.py:171  `def status(self) -> dict[str, Any]:`  - Return index presence + counts without opening DuckDB.
- retrieval.monitor:Monitor.__init__  src/retrieval/monitor.py:48  `def __init__(self, config: RetrievalConfig) -> None:`
- retrieval.retriever:Retriever.__init__  src/retrieval/retriever.py:90  `def __init__(`
- retrieval.vector_store:VectorStore.__init__  src/retrieval/vector_store.py:57  `def __init__(self, config: RetrievalConfig) -> None:`
TRIVIAL (omitted, <= 4 lines): CorpusDiscoverer.__init__, Chunker.__init__, IndexStore.__init__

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


============================== PACKET C-0103 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0103 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.dot_graph_context] (authority: src/control_plane/dot_graph_context.py module docstring)
  - Resolves which flow a run belongs to and loads that flow's dependency-graph slice (flow_graphs/<flow>.dot from flow_context/<flow>.json); with no flow match, falls back to a bounded 1-hop neighbourhood of the executed modules from the global graph.dot. Edges are ARCHITECTURAL, not runtime call edges.
  [control_plane.run_trace_api] (authority: src/control_plane/run_trace_api.py module docstring)
  - Read-only API behind the Live Run Trace page: reads <root>/<run_id>/manifest.json and <INSTR>_bar_structure.jsonl (live runs from JSONL, parquet after close when present).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _run_dir -> _load_manifest -> bars [i] -> read_jsonl_from -> _tail_jsonl_lines [i] -> resolve_flow_for_command [i] -> _load_manifests -> _file_to_module
- Called from: control_plane.dot_graph_context:_executed_modules, control_plane.dot_graph_context:get_flow, control_plane.dot_graph_context:list_flows, control_plane.dot_graph_context:resolve_flow, control_plane.run_trace_api:run_meta

CODE (only these functions are under review; STUBS are context only)
### control_plane.run_trace_api:_run_dir  (src/control_plane/run_trace_api.py:35-42)
   35| def _run_dir(run_id: str, root: Optional[Path] = None) -> Path:
   36|     # run_id comes from a query string: refuse anything that could escape the root.
   37|     if not run_id or not _RUN_ID_RE.match(run_id):
   38|         raise KeyError(f"invalid run_id {run_id!r}")
   39|     d = _root(root) / run_id
   40|     if not (d / "manifest.json").is_file():
   41|         raise KeyError(f"no run-trace manifest for {run_id!r}")
   42|     return d

### control_plane.run_trace_api:bars  (src/control_plane/run_trace_api.py:113-139)
  113| def bars(run_id: str, offset: int = 0, limit: int = 1000, root: Optional[Path] = None,
  114|          cursor: str = "auto") -> dict:
  115|     """`cursor`: "byte" (JSONL tail), "row" (Parquet row index), or "auto" (row when the run is
  116|     finished with a verified projection, else byte). A client that started tailing a live run
  117|     keeps sending "byte", so the run finishing mid-session never changes the cursor's unit."""
  118|     d = _run_dir(run_id, root)
  119|     m = _load_manifest(d)
  120|     limit = max(1, min(int(limit), MAX_LIMIT))
  121|     jsonl = d / m.get("jsonl", "")
  122|     use_row = cursor == "row" or (
  123|         cursor == "auto" and m.get("status") == "finished"
  124|         and bool((m.get("parquet") or {}).get("verified"))
  125|     )
  126|     if use_row:
  127|         # Finished + verified projection: `offset` is a ROW index here, and iter_records falls
  128|         # back to JSONL by itself if the projection turns out stale.
  129|         from itertools import islice
  130|         from utils.parquet_store import iter_records, projection_status
  131| 
  132|         start = max(0, int(offset))
  133|         rows = list(islice(iter_records(jsonl), start, start + limit))
  134|         return {"run_id": run_id, "source": f"parquet:{projection_status(jsonl)}",
  135|                 "cursor": "row", "rows": rows, "next_offset": start + len(rows),
  136|                 "status": m.get("status"), "total_rows": m.get("rows")}
  137|     rows, nxt = read_jsonl_from(jsonl, int(offset), limit)
  138|     return {"run_id": run_id, "source": "jsonl", "cursor": "byte", "rows": rows,
  139|             "next_offset": nxt, "status": m.get("status"), "total_rows": m.get("rows")}

### control_plane.run_trace_api:read_jsonl_from  (src/control_plane/run_trace_api.py:83-110)
   83| def read_jsonl_from(path: Path, offset: int, limit: int) -> tuple[list[dict], int]:
   84|     """Complete lines from `offset`, at most `limit`. Returns (rows, next_offset).
   85| 
   86|     Binary read so offsets are true byte positions. A final line without '\\n' is an append in
   87|     progress: it is not consumed, and next_offset stops before it.
   88|     """
   89|     rows: list[dict] = []
   90|     if not path.is_file():
   91|         return rows, offset
   92|     size = path.stat().st_size
   93|     if offset > size:  # file was replaced/truncated -> restart
   94|         offset = 0
   95|     with path.open("rb") as fh:
   96|         fh.seek(offset)
   97|         pos = offset
   98|         while len(rows) < limit:
   99|             line = fh.readline()
  100|             if not line or not line.endswith(b"\n"):
  101|                 break
  102|             pos += len(line)
  103|             s = line.strip()
  104|             if not s:
  105|                 continue
  106|             try:
  107|                 rows.append(json.loads(s))
  108|             except json.JSONDecodeError:
  109|                 continue
  110|     return rows, pos

### control_plane.server:_tail_jsonl_lines  (src/control_plane/server.py:67-91)
   67| def _tail_jsonl_lines(path: Path, limit: int) -> list[dict]:
   68|     """
   69|     Read the last ``limit`` valid JSON lines from a JSONL file.
   70|     Returns newest-first. Malformed lines are skipped silently.
   71|     Used by /api/agent/* endpoints.
   72|     """
   73|     if not path.exists() or not path.is_file():
   74|         return []
   75|     try:
   76|         with open(path, "r", encoding="utf-8") as f:
   77|             lines = f.readlines()
   78|     except Exception:
   79|         return []
   80|     out: list[dict] = []
   81|     for line in reversed(lines):
   82|         line = line.strip()
   83|         if not line:
   84|             continue
   85|         try:
   86|             out.append(json.loads(line))
   87|         except Exception:
   88|             continue
   89|         if len(out) >= limit:
   90|             break
   91|     return out

### control_plane.dot_graph_context:resolve_flow_for_command  (src/control_plane/dot_graph_context.py:199-220)
  199| def resolve_flow_for_command(command_id: str, repo_root: Path,
  200|                              script: str | None = None) -> dict[str, Any] | None:
  201|     """
  202|     Map a Workflow-DAG node (a command id) to its flow manifest.
  203| 
  204|     Primary: the manifest whose curated ``command_ids`` contains the id (SSOT).
  205|     Fallback: the command's ``script`` mapped via `_file_to_module` to a flow's member module.
  206|     Returns the manifest or None (unmapped → caller falls open to run-only). Fail-open.
  207|     """
  208|     if not command_id:
  209|         return None
  210|     manifests = _load_manifests(repo_root)
  211|     for man in manifests:
  212|         if command_id in (man.get("command_ids") or []):
  213|             return man
  214|     if script:
  215|         mod = _file_to_module(script, repo_root)
  216|         if mod:
  217|             for man in manifests:
  218|                 if mod in set(man.get("modules", [])):
  219|                     return man
  220|     return None

### control_plane.dot_graph_context:_load_manifests  (src/control_plane/dot_graph_context.py:85-92)
   85| def _load_manifests(repo_root: Path) -> list[dict[str, Any]]:
   86|     out: list[dict[str, Any]] = []
   87|     for path in sorted((repo_root / "flow_context").glob("*.json")):
   88|         try:
   89|             out.append(json.loads(path.read_text(encoding="utf-8")))
   90|         except (OSError, json.JSONDecodeError):
   91|             continue
   92|     return out

### control_plane.dot_graph_context:_file_to_module  (src/control_plane/dot_graph_context.py:37-55)
   37| def _file_to_module(file_path: str, repo_root: Path) -> str | None:
   38|     """
   39|     Map an executed source file to its `graph.dot` node name.
   40| 
   41|     `…/src/control_plane/foo.py` -> `control_plane.foo`;  `…/src/core/__init__.py` -> `core`.
   42|     Files outside `src/` (e.g. a `scripts/` entry point) have no graph node -> None.
   43|     """
   44|     parts = Path(file_path).as_posix().split("/")
   45|     if "src" not in parts:
   46|         return None
   47|     idx = len(parts) - 1 - parts[::-1].index("src")   # last 'src' segment
   48|     rel = parts[idx + 1:]
   49|     if not rel:
   50|         return None
   51|     rel = list(rel)
   52|     rel[-1] = rel[-1][:-3] if rel[-1].endswith(".py") else rel[-1]
   53|     if rel and rel[-1] == "__init__":
   54|         rel = rel[:-1]
   55|     return ".".join(rel) if rel else None
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.run_trace_api:_root  src/control_plane/run_trace_api.py:31  `def _root(root: Optional[Path]) -> Path:`
- utils.parquet_store:iter_records  src/utils/parquet_store.py:594  `def iter_records(`  - Stream records from *path*, preferring a FRESH Parquet projection.
- utils.parquet_store:projection_status  src/utils/parquet_store.py:121  `def projection_status(src: "Path | str", *, strict: bool = False) -> str:`  - FRESH / STALE / ABSENT / UNAVAILABLE for the projection of *src*.
TRIVIAL (omitted, <= 4 lines): _load_manifest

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


============================== PACKET C-0104 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0104 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.code_context_extractor] (authority: src/control_plane/code_context_extractor.py module docstring)
  - AST-based extraction of the functions/classes likely executed in a run, from (1) the main script path in command_line (all top-level symbols) and (2) file paths in stdout/stderr tracebacks (only the hit functions). Pure stdlib, no src.* imports.
  [control_plane.dot_graph_context] (authority: src/control_plane/dot_graph_context.py module docstring)
  - Resolves which flow a run belongs to and loads that flow's dependency-graph slice (flow_graphs/<flow>.dot from flow_context/<flow>.json); with no flow match, falls back to a bounded 1-hop neighbourhood of the executed modules from the global graph.dot. Edges are ARCHITECTURAL, not runtime call edges.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _resolve_context_provider -> _make_llm_caller [i] -> list_flows [i] -> get_flow [i] -> build_module_code_context [i] -> module_neighbors [i] -> module_role [i] -> extract_code_context [i]
- Called from: control_plane.server:create_handler

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:_resolve_context_provider  (src/control_plane/server.py:30-46)
   30| def _resolve_context_provider() -> str:
   31|     """CONTEXT_REPORT_PROVIDER overrides when set. Otherwise context_report.provider."""
   32|     import os as _os
   33|     if "CONTEXT_REPORT_PROVIDER" in _os.environ:
   34|         present = str(_os.environ["CONTEXT_REPORT_PROVIDER"]).strip()
   35|         if present:
   36|             return present
   37|     from src.config_layer.production_config import get_prod_section
   38|     try:
   39|         section = get_prod_section("context_report")
   40|     except Exception as exc:
   41|         raise ConfigKeyMissingError(
   42|             ["context_report"], section="<root>", consumer="server",
   43|         ) from exc
   44|     return str(require(
   45|         section, "provider", section_name="context_report", consumer="server",
   46|     ))

### control_plane.server:_make_llm_caller  (src/control_plane/server.py:49-60)
   49| def _make_llm_caller(provider: str):
   50|     """Free BitNet-local → Groq caller for the local/groq providers; None otherwise."""
   51|     if provider not in ("local", "groq"):
   52|         return None
   53|     from src.config_layer.llm_inference_client import llm_chat
   54| 
   55|     def _caller(system, prompt):
   56|         return llm_chat(
   57|             [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
   58|             max_tokens=1024,
   59|         )
   60|     return _caller

### control_plane.dot_graph_context:list_flows  (src/control_plane/dot_graph_context.py:274-279)
  274| def list_flows(repo_root: Path) -> list[dict[str, Any]]:
  275|     """All flows (manifest subset) for the explorer list. Modules stay start→end ordered."""
  276|     out: list[dict[str, Any]] = []
  277|     for man in _load_manifests(repo_root):
  278|         out.append({k: man.get(k) for k in _FLOW_LIST_KEYS})
  279|     return sorted(out, key=lambda m: m.get("flow") or "")

### control_plane.dot_graph_context:module_neighbors  (src/control_plane/dot_graph_context.py:313-319)
  313| def module_neighbors(module: str, repo_root: Path) -> dict[str, list[str]]:
  314|     """Module's architectural I/O from the GLOBAL graph: depends_on + imported_by. Fail-open."""
  315|     try:
  316|         edges = _parse_edges((repo_root / "graph.dot").read_text(encoding="utf-8"))
  317|     except OSError:
  318|         return {"module": module, "depends_on": [], "imported_by": []}
  319|     return _neighbors(module, edges)

### control_plane.dot_graph_context:module_role  (src/control_plane/dot_graph_context.py:295-310)
  295| def module_role(module: str, repo_root: Path) -> str | None:
  296|     """First non-empty line of a module's docstring (mirrors gen_code_map._module_role)."""
  297|     path = _module_to_path(module, repo_root)
  298|     if not path:
  299|         return None
  300|     try:
  301|         tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
  302|     except (OSError, SyntaxError):
  303|         return None
  304|     doc = ast.get_docstring(tree)
  305|     if not doc:
  306|         return None
  307|     for line in doc.splitlines():
  308|         if line.strip():
  309|             return line.strip()
  310|     return None

### control_plane.code_context_extractor:extract_code_context  (src/control_plane/code_context_extractor.py:94-175)
   94| def extract_code_context(
   95|     command_line: list[str],
   96|     stdout: str,
   97|     stderr: str,
   98|     repo_root: Path,
   99| ) -> list[dict[str, Any]]:
  100|     """
  101|     Public API.  Returns up to _MAX_SYMBOLS code blocks most relevant to this run.
  102| 
  103|     Priority order:
  104|       1. Functions/classes in traceback-referenced files at the exact hit line (highest signal)
  105|       2. All top-level symbols from the main script
  106|       3. Functions in traceback files not directly hit by a line reference
  107| 
  108|     Each dict: {file, symbol, kind, start_line, end_line, code, source}
  109|       source: "traceback" | "main_script"
  110|     """
  111|     seen: dict[str, dict] = {}   # (file, symbol) → entry
  112| 
  113|     # ── Phase 1: parse traceback file references ──────────────────────────────
  114|     combined = (stdout or "") + "\n" + (stderr or "")
  115|     tb_hits: dict[str, set[int]] = {}   # path_str → set of line numbers
  116|     for m in _TB_RE.finditer(combined):
  117|         raw_path, lineno_str = m.group(1), m.group(2)
  118|         p = Path(raw_path)
  119|         if not p.is_absolute():
  120|             p = repo_root / p
  121|         key = str(p)
  122|         tb_hits.setdefault(key, set()).add(int(lineno_str))
  123| 
  124|     # Extract hit symbols from traceback files
  125|     for path_str, linenos in tb_hits.items():
  126|         p = Path(path_str)
  127|         if not p.exists():
  128|             continue
  129|         try:
  130|             source = p.read_text(encoding="utf-8", errors="replace")
  131|         except OSError:
  132|             continue
  133|         symbols = _ast_symbols(source, p)
  134|         for ln in linenos:
  135|             for sym in _symbols_hitting_line(symbols, ln):
  136|                 key = (sym["file"], sym["symbol"])
  137|                 if key not in seen:
  138|                     seen[key] = {**sym, "source": "traceback"}
  139| 
  140|     # ── Phase 2: main script — all top-level symbols ──────────────────────────
  141|     main_script = _find_script_path(command_line, repo_root)
  142|     if main_script:
  143|         try:
  144|             source = main_script.read_text(encoding="utf-8", errors="replace")
  145|             for sym in _ast_symbols(source, main_script):
  146|                 key = (sym["file"], sym["symbol"])
  147|                 if key not in seen:
  148|                     seen[key] = {**sym, "source": "main_script"}
  149|         except OSError:
  150|             pass
  151| 
  152|     # ── Phase 3: remaining traceback symbols not already captured ─────────────
  153|     for path_str in tb_hits:
  154|         p = Path(path_str)
  155|         if not p.exists():
  156|             continue
  157|         try:
  158|             source = p.read_text(encoding="utf-8", errors="replace")
  159|         except OSError:
  160|             continue
  161|         for sym in _ast_symbols(source, p):
  162|             key = (sym["file"], sym["symbol"])
  163|             if key not in seen:
  164|                 seen[key] = {**sym, "source": "traceback_file"}
  165| 
  166|     if not seen:
  167|         return []
  168| 
  169|     # ── Sort: traceback hits first, then by code size (descending) ────────────
  170|     priority = {"traceback": 0, "main_script": 1, "traceback_file": 2}
  171|     ordered = sorted(
  172|         seen.values(),
  173|         key=lambda s: (priority.get(s["source"], 9), -(s["end_line"] - s["start_line"])),
  174|     )
  175|     return ordered[:_MAX_SYMBOLS]
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.llm_inference_client:llm_chat  src/config_layer/llm_inference_client.py:185  `def llm_chat(`  - Multi-turn chat with the local inference server, with Groq fallback.
- control_plane.dot_graph_context:_load_manifests  src/control_plane/dot_graph_context.py:85  `def _load_manifests(repo_root: Path) -> list[dict[str, Any]]:`
- control_plane.dot_graph_context:_module_to_path  src/control_plane/dot_graph_context.py:223  `def _module_to_path(module: str, repo_root: Path) -> Path | None:`
- control_plane.dot_graph_context:_top_level_symbols  src/control_plane/dot_graph_context.py:232  `def _top_level_symbols(path: Path) -> list[dict[str, Any]]:`
- control_plane.dot_graph_context:_parse_edges  src/control_plane/dot_graph_context.py:68  `def _parse_edges(dot_text: str) -> list[tuple[str, str]]:`  - Return architectural import edges (src depends_on dst) from a .dot file's text.
- control_plane.dot_graph_context:_neighbors  src/control_plane/dot_graph_context.py:73  `def _neighbors(module: str, edges: list[tuple[str, str]]) -> dict[str, list[str]]:`  - depends_on = outgoing imports; imported_by = incoming (upstream consumers / impact radius).
- control_plane.code_context_extractor:_ast_symbols  src/control_plane/code_context_extractor.py:57  `def _ast_symbols(source: str, path: Path) -> list[dict[str, Any]]:`  - Parse source into an AST and return all top-level function/class definitions
- control_plane.code_context_extractor:_symbols_hitting_line  src/control_plane/code_context_extractor.py:89  `def _symbols_hitting_line(symbols: list[dict], lineno: int) -> list[dict]:`  - Return symbols whose line range contains lineno.
- control_plane.code_context_extractor:_find_script_path  src/control_plane/code_context_extractor.py:28  `def _find_script_path(command_line: list[str], repo_root: Path) -> Path | None:`  - Locate the main Python script from a command_line list.
TRIVIAL (omitted, <= 4 lines): get_flow, build_module_code_context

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


============================== PACKET C-0106 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0106 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.report_api] (authority: src/control_plane/report_api.py module docstring)
  - RunReportAPI: Excel generation + Groq LLM analysis for run-history reports; stdlib + openpyxl + urllib; no src.* imports; operates on raw dicts from server routes.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneAPI.run_payload -> JobManager.get_run -> ControlPlaneAPI.logs_payload [i] -> JobManager.read_logs [i] -> ControlPlaneAPI.artifacts_payload [i] -> RunReportAPI.excel_bytes [i] -> ControlPlaneAPI.monitors_payload [i] -> JobManager.live_monitors [i]
- Called from: control_plane.jobs:JobManager.stop_run, control_plane.server:create_handler

CODE (only these functions are under review; STUBS are context only)
### control_plane.jobs:JobManager.read_logs  (src/control_plane/jobs.py:208-216)
  208|     def read_logs(self, run_id: str) -> dict[str, str]:
  209|         record = self.get_run(run_id)
  210|         if not record:
  211|             raise KeyError(f"Run not found: {run_id}")
  212|         out: dict[str, str] = {}
  213|         for key, path in record.log_paths.items():
  214|             p = Path(path)
  215|             out[key] = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
  216|         return out

### control_plane.server:ControlPlaneAPI.artifacts_payload  (src/control_plane/server.py:128-142)
  128|     def artifacts_payload(self, run_id: str) -> dict[str, Any]:
  129|         run = self.manager.get_run(run_id)
  130|         if not run:
  131|             raise KeyError(f"Run not found: {run_id}")
  132|         artifacts: list[dict[str, Any]] = []
  133|         for path in run.artifact_paths:
  134|             p = Path(path)
  135|             artifacts.append(
  136|                 {
  137|                     "path": str(p),
  138|                     "exists": p.exists(),
  139|                     "size": p.stat().st_size if p.exists() and p.is_file() else None,
  140|                 }
  141|             )
  142|         return {"run_id": run_id, "artifacts": artifacts}

### control_plane.report_api:RunReportAPI.excel_bytes  (src/control_plane/report_api.py:70-154)
   70|     def excel_bytes(
   71|         self,
   72|         run: dict[str, Any],
   73|         logs: dict[str, str],
   74|         artifacts: list[dict[str, Any]],
   75|     ) -> bytes:
   76|         """
   77|         Build an xlsx workbook with 4 sheets:
   78|           Sheet 1 — Summary   (run metadata + args)
   79|           Sheet 2 — Stdout    (one line per row)
   80|           Sheet 3 — Stderr    (one line per row)
   81|           Sheet 4 — Artifacts (path / exists / size)
   82| 
   83|         Returns raw bytes suitable for HTTP response.
   84|         Raises RuntimeError if openpyxl is missing.
   85|         """
   86|         try:
   87|             import openpyxl
   88|             from openpyxl.styles import Font, PatternFill
   89|         except ImportError:
   90|             raise RuntimeError(
   91|                 "openpyxl not installed. Run: pip install openpyxl"
   92|             )
   93| 
   94|         wb = openpyxl.Workbook()
   95| 
   96|         # ── Sheet 1: Summary ─────────────────────────────────────────
   97|         ws1 = wb.active
   98|         ws1.title = "Summary"
   99|         hdr_font = Font(bold=True, color="FFFFFF")
  100|         hdr_fill = PatternFill("solid", fgColor="0D3349")
  101| 
  102|         for col, h in enumerate(["Field", "Value"], 1):
  103|             c = ws1.cell(row=1, column=col, value=h)
  104|             c.font = hdr_font
  105|             c.fill = hdr_fill
  106| 
  107|         summary_rows: list[tuple[str, Any]] = [
  108|             ("Run ID",     run.get("run_id", "")),
  109|             ("Command",    run.get("command_id", "")),
  110|             ("Status",     run.get("status", "")),
  111|             ("Exit Code",  run.get("exit_code", "")),
  112|             ("Started At", run.get("started_at", "")),
  113|             ("Ended At",   run.get("ended_at", "")),
  114|             ("PID",        run.get("pid", "")),
  115|             ("Error",      run.get("error") or ""),
  116|         ]
  117|         # Flatten args dict into individual rows
  118|         for k, v in (run.get("args") or {}).items():
  119|             summary_rows.append((f"arg:{k}", str(v)))
  120| 
  121|         for row_idx, (field, val) in enumerate(summary_rows, 2):
  122|             ws1.cell(row=row_idx, column=1, value=field)
  123|             ws1.cell(row=row_idx, column=2, value=str(val) if val is not None else "")
  124| 
  125|         ws1.column_dimensions["A"].width = 22
  126|         ws1.column_dimensions["B"].width = 60
  127| 
  128|         # ── Sheet 2: Stdout ──────────────────────────────────────────
  129|         ws2 = wb.create_sheet("Stdout")
  130|         stdout = (logs.get("stdout") or "").strip()
  131|         for i, line in enumerate(stdout.splitlines(), 1):
  132|             ws2.cell(row=i, column=1, value=line)
  133|         ws2.column_dimensions["A"].width = 120
  134| 
  135|         # ── Sheet 3: Stderr ──────────────────────────────────────────
  136|         ws3 = wb.create_sheet("Stderr")
  137|         stderr = (logs.get("stderr") or "").strip()
  138|         for i, line in enumerate(stderr.splitlines(), 1):
  139|             ws3.cell(row=i, column=1, value=line)
  140|         ws3.column_dimensions["A"].width = 120
  141| 
  142|         # ── Sheet 4: Artifacts ───────────────────────────────────────
  143|         ws4 = wb.create_sheet("Artifacts")
  144|         for col, h in enumerate(["Path", "Exists", "Size (bytes)"], 1):
  145|             ws4.cell(row=1, column=col, value=h).font = Font(bold=True)
  146|         for row_idx, art in enumerate(artifacts, 2):
  147|             ws4.cell(row=row_idx, column=1, value=art.get("path", ""))
  148|             ws4.cell(row=row_idx, column=2, value=str(art.get("exists", "")))
  149|             ws4.cell(row=row_idx, column=3, value=art.get("size", ""))
  150|         ws4.column_dimensions["A"].width = 60
  151| 
  152|         buf = io.BytesIO()
  153|         wb.save(buf)
  154|         return buf.getvalue()

### control_plane.server:ControlPlaneAPI.monitors_payload  (src/control_plane/server.py:144-154)
  144|     def monitors_payload(self, run_id: str) -> dict[str, Any]:
  145|         run = self.manager.get_run(run_id)
  146|         if not run:
  147|             raise KeyError(f"Run not found: {run_id}")
  148|         fields = self.manager.live_monitors(run_id)
  149|         return {
  150|             "run_id": run_id,
  151|             "command_id": run.command_id,
  152|             "status": run.status,
  153|             "fields": fields,
  154|         }

### control_plane.jobs:JobManager.live_monitors  (src/control_plane/jobs.py:421-438)
  421|     def live_monitors(self, run_id: str) -> list[dict[str, Any]]:
  422|         """Return monitor field values for a run.
  423| 
  424|         For terminal runs (succeeded/failed/stopped), returns the stored
  425|         final snapshot so we don't re-read files that may have rotated.
  426|         For active runs (running/queued), recomputes from live sources.
  427|         """
  428|         record = self.get_run(run_id)
  429|         if record is None:
  430|             raise KeyError(f"Run not found: {run_id}")
  431|         specs = self._monitor_specs.get(record.command_id, ())
  432|         if not specs:
  433|             return []
  434|         if record.status in ("succeeded", "failed", "stopped") and record.monitor_snapshot:
  435|             return record.monitor_snapshot
  436|         return extract_fields(
  437|             specs, record.args, record.run_id, self._repo_root, self._state_dir
  438|         )
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.monitors:extract_fields  src/control_plane/monitors.py:283  `def extract_fields(`
TRIVIAL (omitted, <= 4 lines): ControlPlaneAPI.run_payload, JobManager.get_run, ControlPlaneAPI.logs_payload

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7], ?.snapshot[3]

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


============================== PACKET C-0107 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0107 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.context_report] (authority: src/control_plane/context_report.py module docstring)
  - ContextReportAPI: stateless, optional-import guard for anthropic, operates on raw dicts passed from server routes; consumes the flow-context layer (dot_graph_context) to situate executed code in its subsystem.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneAPI.dashboard_payload -> JobManager.dashboard_snapshot [i] -> ControlPlaneAPI.monitor_history_payload [i] -> JobManager.monitor_history [i] -> ContextReportAPI.context_analysis [i] -> _build_prompt -> _parse_sections -> _load_dotenv
- Called from: control_plane.server:create_handler

CODE (only these functions are under review; STUBS are context only)
### control_plane.jobs:JobManager.dashboard_snapshot  (src/control_plane/jobs.py:440-480)
  440|     def dashboard_snapshot(self) -> list[dict[str, Any]]:
  441|         """For each monitored command, return its most recent run's field values.
  442| 
  443|         Returns list of {command_id, run_id, status, started_at, fields}.
  444|         Commands with no runs yet are included with empty fields.
  445|         """
  446|         # Find the most recent run per command_id (list_runs is already sorted desc)
  447|         per_cmd: dict[str, RunRecord] = {}
  448|         for rec in self.list_runs():
  449|             if rec.command_id in self._monitor_specs and rec.command_id not in per_cmd:
  450|                 per_cmd[rec.command_id] = rec
  451| 
  452|         out: list[dict[str, Any]] = []
  453|         for cmd_id, specs in self._monitor_specs.items():
  454|             rec = per_cmd.get(cmd_id)
  455|             if rec is None:
  456|                 out.append({
  457|                     "command_id": cmd_id,
  458|                     "run_id": None,
  459|                     "status": None,
  460|                     "started_at": None,
  461|                     "fields": [],
  462|                 })
  463|                 continue
  464|             if rec.status in ("succeeded", "failed", "stopped") and rec.monitor_snapshot:
  465|                 fields = rec.monitor_snapshot
  466|             else:
  467|                 try:
  468|                     fields = extract_fields(
  469|                         specs, rec.args, rec.run_id, self._repo_root, self._state_dir
  470|                     )
  471|                 except Exception:
  472|                     fields = []
  473|             out.append({
  474|                 "command_id": cmd_id,
  475|                 "run_id": rec.run_id,
  476|                 "status": rec.status,
  477|                 "started_at": rec.started_at,
  478|                 "fields": fields,
  479|             })
  480|         return out

### control_plane.jobs:JobManager.monitor_history  (src/control_plane/jobs.py:482-497)
  482|     def monitor_history(self, command_id: str, limit: int = 50) -> list[dict[str, Any]]:
  483|         """Return the last *limit* history entries for a command from its JSONL file."""
  484|         path = self._history_dir / f"{command_id}.jsonl"
  485|         if not path.exists():
  486|             return []
  487|         lines = path.read_text(encoding="utf-8").splitlines()
  488|         out: list[dict[str, Any]] = []
  489|         for raw in lines[-limit:]:
  490|             raw = raw.strip()
  491|             if not raw:
  492|                 continue
  493|             try:
  494|                 out.append(json.loads(raw))
  495|             except Exception:
  496|                 continue
  497|         return out

### control_plane.context_report:ContextReportAPI.context_analysis  (src/control_plane/context_report.py:276-354)
  276|     def context_analysis(
  277|         self,
  278|         run: dict[str, Any],
  279|         logs: dict[str, str],
  280|         artifacts: list[dict[str, Any]],
  281|         code_context: list[dict[str, Any]],
  282|         graph_context: dict[str, Any] | None = None,
  283|         provider: str = "export",
  284|         llm_caller: "Any" = None,
  285|     ) -> dict[str, Any]:
  286|         """
  287|         Build the architecture-analyst prompt and produce the 5-section report.
  288| 
  289|         `provider` selects who answers the prompt (zero-cost by default):
  290|           - "export" (default): NO LLM call — returns the prompt + system for pasting into Claude
  291|             Code (use your subscription, not metered API). `source="export"`.
  292|           - "local" / "groq": call the injected `llm_caller(system, prompt) -> str` (the server wires
  293|             this over `llm_inference_client.llm_chat`: BitNet-local → Groq free-tier). Keeps this
  294|             module free of `src.*` imports.
  295|           - "api": call the Anthropic API (`claude-haiku-4-5`) — metered; only if ANTHROPIC_API_KEY.
  296| 
  297|         `graph_context` feeds the prompt's PIPELINE FLOW section and is surfaced in the response.
  298|         Fail-open: when it is unavailable the analyst still runs on code + logs.
  299|         """
  300|         prompt = _build_prompt(run, logs, artifacts, code_context, graph_context)
  301|         flow = (graph_context or {}).get("flow")
  302| 
  303|         # ── export: hand the prompt to Claude Code; no LLM call, no cost ──────────
  304|         if provider == "export":
  305|             return {
  306|                 "ok":                 True,
  307|                 "source":             "export",
  308|                 "system":             _SYSTEM_PROMPT,
  309|                 "prompt":             prompt,
  310|                 "flow":               flow,
  311|                 "code_context_count": len(code_context),
  312|                 "graph_context":      graph_context,
  313|             }
  314| 
  315|         # ── local / groq: injected free LLM caller (no src.* import here) ─────────
  316|         if provider in ("local", "groq"):
  317|             if llm_caller is None:
  318|                 return {"ok": False, "error": f"provider '{provider}' requires an llm_caller"}
  319|             try:
  320|                 raw = (llm_caller(_SYSTEM_PROMPT, prompt) or "").strip()
  321|             except Exception as exc:
  322|                 return {"ok": False, "error": f"local/groq LLM error: {exc}"}
  323|             if not raw:
  324|                 return {"ok": False, "error": f"provider '{provider}' returned no output "
  325|                                               "(BitNet server down and/or GROQ_API_KEY unset)"}
  326|             return _parse_sections(raw, code_context, graph_context, model=provider)
  327| 
  328|         # ── api: metered Anthropic call (opt-in) ─────────────────────────────────
  329|         if provider == "api":
  330|             _load_dotenv()
  331|             api_key = _env_required("ANTHROPIC_API_KEY", "context_report").strip()
  332|             if not api_key:
  333|                 return {"ok": False,
  334|                         "error": "ANTHROPIC_API_KEY not set in environment (add to .env or export)"}
  335|             try:
  336|                 import anthropic  # optional-import guard
  337|             except ImportError:
  338|                 return {"ok": False,
  339|                         "error": "anthropic package not installed. Run: pip install anthropic"}
  340|             try:
  341|                 client = anthropic.Anthropic(api_key=api_key)
  342|                 message = client.messages.create(
  343|                     model=_MODEL,
  344|                     max_tokens=_MAX_TOKENS,
  345|                     temperature=_TEMPERATURE,
  346|                     system=_SYSTEM_PROMPT,
  347|                     messages=[{"role": "user", "content": prompt}],
  348|                 )
  349|                 raw = message.content[0].text.strip()
  350|             except Exception as exc:
  351|                 return {"ok": False, "error": f"Claude API error: {exc}"}
  352|             return _parse_sections(raw, code_context, graph_context, model=_MODEL)
  353| 
  354|         return {"ok": False, "error": f"unknown context-report provider: {provider!r}"}

### control_plane.context_report:_build_prompt  (src/control_plane/context_report.py:104-217)
  104| def _build_prompt(
  105|     run: dict[str, Any],
  106|     logs: dict[str, str],
  107|     artifacts: list[dict[str, Any]],
  108|     code_context: list[dict[str, Any]],
  109|     graph_context: dict[str, Any] | None = None,
  110| ) -> str:
  111|     parts: list[str] = []
  112| 
  113|     # ── Run metadata ──────────────────────────────────────────────────────────
  114|     started  = run.get("started_at", "")
  115|     ended    = run.get("ended_at", "")
  116|     if started and ended:
  117|         try:
  118|             from datetime import datetime
  119|             dur_s = (
  120|                 datetime.fromisoformat(ended) - datetime.fromisoformat(started)
  121|             ).total_seconds()
  122|             duration = f"{int(dur_s)}s"
  123|         except Exception:
  124|             duration = "unknown"
  125|     else:
  126|         duration = "unknown"
  127| 
  128|     args_str = "  ".join(f"{k}={v}" for k, v in (run.get("args") or {}).items())
  129|     cmdline  = " ".join(run.get("command_line") or run.get("cmdline", "").split())
  130| 
  131|     parts.append("=== RUN METADATA ===")
  132|     parts.append(f"command   : {run.get('command_id', '')}")
  133|     parts.append(f"status    : {run.get('status', '')}  exit_code={run.get('exit_code', '')}")
  134|     parts.append(f"duration  : {duration}")
  135|     parts.append(f"cli       : {cmdline}")
  136|     if args_str:
  137|         parts.append(f"args      : {args_str}")
  138|     if run.get("error"):
  139|         parts.append(f"error     : {run['error']}")
  140| 
  141|     # ── Stdout ────────────────────────────────────────────────────────────────
  142|     stdout = (logs.get("stdout") or "").strip()
  143|     parts.append("\n=== STDOUT (last chars) ===")
  144|     if stdout:
  145|         tail = stdout[-_STDOUT_CHARS:]
  146|         if len(stdout) > _STDOUT_CHARS:
  147|             parts.append(f"[truncated — showing last {_STDOUT_CHARS} chars]")
  148|         parts.append(tail)
  149|     else:
  150|         parts.append("(empty)")
  151| 
  152|     # ── Stderr ────────────────────────────────────────────────────────────────
  153|     stderr = (logs.get("stderr") or "").strip()
  154|     parts.append("\n=== STDERR (last chars) ===")
  155|     if stderr:
  156|         tail = stderr[-_STDERR_CHARS:]
  157|         if len(stderr) > _STDERR_CHARS:
  158|             parts.append(f"[truncated — showing last {_STDERR_CHARS} chars]")
  159|         parts.append(tail)
  160|     else:
  161|         parts.append("(empty)")
  162| 
  163|     # ── Artifacts ─────────────────────────────────────────────────────────────
  164|     parts.append("\n=== ARTIFACTS ===")
  165|     if artifacts:
  166|         parts.append(f"{'path':<60}  exists   size")
  167|         parts.append("-" * 80)
  168|         for a in artifacts:
  169|             parts.append(
  170|                 f"{str(a.get('path','')):<60}  {str(a.get('exists','')):<7}  {a.get('size','')}"
  171|             )
  172|     else:
  173|         parts.append("(none)")
  174| 
  175|     # ── Code context ──────────────────────────────────────────────────────────
  176|     if code_context:
  177|         parts.append("\n=== EXECUTED CODE CONTEXT ===")
  178|         for sym in code_context:
  179|             rel = sym.get("file", "")
  180|             try:
  181|                 rel = str(Path(rel).relative_to(_REPO_ROOT))
  182|             except ValueError:
  183|                 pass
  184|             parts.append(f"\n[{rel} | {sym.get('kind','def')} {sym.get('symbol','')} | line {sym.get('start_line','')}]")
  185|             code = sym.get("code", "")[:_CODE_CHARS_PER_SYMBOL]
  186|             parts.append(f"```python\n{code}\n```")
  187|     else:
  188|         parts.append("\n=== EXECUTED CODE CONTEXT ===")
  189|         parts.append("(no code context extracted — script path not found or AST parse failed)")
  190| 
  191|     # ── Pipeline flow (dependency graph slice) ────────────────────────────────
  192|     # Edges are ARCHITECTURAL: "A depends on B" (import), never runtime order.
  193|     gc = graph_context or {}
  194|     if gc.get("available"):
  195|         flow = gc.get("flow")
  196|         if flow:
  197|             parts.append(f"\n=== PIPELINE FLOW ({flow}) ===")
  198|             parts.append(f"flow      : {flow} — {gc.get('title', flow)}")
  199|             if gc.get("doc"):
  200|                 parts.append(f"flow doc  : {gc['doc']}")
  201|         else:
  202|             parts.append("\n=== PIPELINE FLOW (global neighbourhood) ===")
  203|             parts.append("(no curated flow matched — showing the 1-hop dependency neighbourhood)")
  204|         touched = gc.get("touched_modules") or []
  205|         if touched:
  206|             parts.append(f"executed modules: {', '.join(touched)}")
  207|         parts.append("dependency edges (\"A depends on B\" — architectural, NOT runtime order):")
  208|         edges = gc.get("edges") or []
  209|         for src, dst in edges:
  210|             parts.append(f"  {src} depends on {dst}")
  211|         if not edges:
  212|             parts.append("  (no edges in slice)")
  213|     else:
  214|         parts.append("\n=== PIPELINE FLOW ===")
  215|         parts.append("(flow graph unavailable — analyse from executed code + logs only)")
  216| 
  217|     return "\n".join(parts)

### control_plane.context_report:_parse_sections  (src/control_plane/context_report.py:224-265)
  224| def _parse_sections(raw: str, code_context: list[dict[str, Any]],
  225|                     graph_context: dict[str, Any] | None, model: str) -> dict[str, Any]:
  226|     """Strip markdown fences, parse the 5-key analyst JSON, coerce values to strings.
  227| 
  228|     Shared by the `api` and `local`/`groq` providers so every backend yields the same shape.
  229|     """
  230|     # Strip a ```json … ``` fence if the model wrapped the JSON.
  231|     if raw.startswith("```"):
  232|         raw = raw.split("```", 2)[1]
  233|         if raw.startswith("json"):
  234|             raw = raw[4:]
  235|         raw = raw.strip()
  236|         if raw.endswith("```"):
  237|             raw = raw[:-3].strip()
  238| 
  239|     try:
  240|         sections = json.loads(raw)
  241|     except json.JSONDecodeError as exc:
  242|         return {
  243|             "ok": True,
  244|             "sections": {k: (raw if k == "executive_summary" else "") for k in _FLOW_KEYS},
  245|             "model": model,
  246|             "code_context_count": len(code_context),
  247|             "graph_context": graph_context,
  248|             "parse_warning": f"JSON decode failed ({exc}); showing raw response",
  249|         }
  250| 
  251|     # The 5 analyst keys are strings — coerce a stray list/None defensively.
  252|     for key in _FLOW_KEYS:
  253|         val = sections.get(key, "")
  254|         if isinstance(val, list):
  255|             sections[key] = "\n".join(f"- {v}" for v in val)
  256|         elif not isinstance(val, str):
  257|             sections[key] = "" if val is None else str(val)
  258| 
  259|     return {
  260|         "ok": True,
  261|         "sections": sections,
  262|         "model": model,
  263|         "code_context_count": len(code_context),
  264|         "graph_context": graph_context,
  265|     }

### control_plane.context_report:_load_dotenv  (src/control_plane/context_report.py:86-101)
   86| def _load_dotenv() -> None:
   87|     env_path = _REPO_ROOT / ".env"
   88|     if not env_path.exists():
   89|         return
   90|     try:
   91|         for line in env_path.read_text(encoding="utf-8").splitlines():
   92|             line = line.strip()
   93|             if not line or line.startswith("#") or "=" not in line:
   94|                 continue
   95|             key, _, val = line.partition("=")
   96|             key = key.strip()
   97|             val = val.strip().strip('"').strip("'")
   98|             if key and key not in os.environ:
   99|                 os.environ[key] = val
  100|     except Exception:
  101|         pass
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.jobs:JobManager.list_runs  src/control_plane/jobs.py:190  `def list_runs(self, query: str = "") -> list[RunRecord]:`
- control_plane.monitors:extract_fields  src/control_plane/monitors.py:283  `def extract_fields(`
- control_plane.context_report:_env_required  src/control_plane/context_report.py:24  `def _env_required(name: str, consumer: str) -> str:`
TRIVIAL (omitted, <= 4 lines): ControlPlaneAPI.dashboard_payload, ControlPlaneAPI.monitor_history_payload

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


============================== PACKET C-0108#1/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0108#1/3 (tier C) - root control_plane.server:ControlPlaneAPI.ui_html
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneAPI.ui_html -> ControlPlaneServer.manager [i] -> ControlPlaneServer.api [i] -> ControlPlaneServer.base_url [i] -> ControlPlaneServer.stop [i] -> find_free_port [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:ControlPlaneAPI.ui_html  (src/control_plane/server.py:175-993)  [WINDOW 175-524 of a 819-line function: names defined above line 175 are out of view - list them under Need to see, do not guess]
  175|     def ui_html(self) -> str:
  176|         return """<!doctype html>
  177| <html lang="en">
  178| <head>
  179|   <meta charset="utf-8" />
  180|   <meta name="viewport" content="width=device-width, initial-scale=1" />
  181|   <title>CRT Control Plane</title>
  182|   <style>
  183|     :root{
  184|       --bg:#0f1724;--panel:#122033;--line:#23364e;--text:#e6edf7;--muted:#9fb0c8;
  185|       --accent:#0ea5a3;--warn:#f59e0b;--ok:#22c55e;--bad:#ef4444
  186|     }
  187|     .dash-link{font-size:13px;color:var(--accent);text-decoration:none;padding:5px 10px;border:1px solid var(--accent);border-radius:6px}
  188|     .dash-link:hover{background:rgba(14,165,163,.12)}
  189|     *{box-sizing:border-box}
  190|     body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:linear-gradient(120deg,#0f1724,#1a2438);color:var(--text)}
  191|     header{padding:14px 18px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;background:rgba(0,0,0,.18)}
  192|     h1{font-size:18px;margin:0}
  193|     .top-controls{display:flex;gap:8px;align-items:center}
  194|     .wrap{display:grid;grid-template-columns:310px 380px 1fr;gap:14px;padding:14px;min-height:calc(100vh - 56px)}
  195|     .panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden}
  196|     .panel h2{font-size:14px;margin:0;padding:10px 12px;border-bottom:1px solid var(--line)}
  197|     .body{padding:10px 12px}
  198|     .small{font-size:12px;color:var(--muted)}
  199|     .helper{border:1px dashed var(--line);border-radius:8px;padding:8px;margin-top:8px}
  200|     .helper strong{display:block;font-size:12px;margin-bottom:4px}
  201|     label{display:block;font-size:12px;color:var(--muted);margin-top:8px}
  202|     input,select,textarea,button{width:100%;padding:8px 10px;border-radius:8px;border:1px solid var(--line);background:#0d1626;color:var(--text)}
  203|     button{cursor:pointer;background:#0c3342;border-color:#15607d}
  204|     button:hover{filter:brightness(1.12)}
  205|     .grid2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  206|     .status{font-size:12px;padding:2px 7px;border-radius:20px;border:1px solid}
  207|     .st-running{color:var(--warn);border-color:var(--warn)}
  208|     .st-succeeded{color:var(--ok);border-color:var(--ok)}
  209|     .st-failed,.st-stopped{color:var(--bad);border-color:var(--bad)}
  210|     .st-queued{color:var(--muted);border-color:var(--muted)}
  211|     .hist{max-height:330px;overflow:auto}
  212|     table{width:100%;border-collapse:collapse}
  213|     th,td{border-bottom:1px solid var(--line);padding:6px 4px;font-size:12px;text-align:left}
  214|     pre{background:#091121;border:1px solid var(--line);padding:8px;border-radius:8px;max-height:260px;overflow:auto;white-space:pre-wrap}
  215|     .artifact{display:flex;justify-content:space-between;gap:8px;font-size:12px;padding:5px 0;border-bottom:1px dashed var(--line)}
  216|     .stage{border:1px solid var(--line);border-radius:8px;padding:8px;margin-bottom:8px}
  217|     .stage h3{font-size:13px;margin:0 0 6px 0}
  218|     .stage-item{font-size:12px;margin:4px 0;padding:6px;background:#0f1b2e;border:1px solid var(--line);border-radius:6px}
  219|     .stage-item .actions{display:flex;gap:6px;margin-top:5px}
  220|     .chip{font-size:11px;border:1px solid var(--line);border-radius:16px;padding:1px 8px;color:var(--muted)}
  221|     .completed{color:var(--ok);border-color:var(--ok)}
  222|     #playbookPanel{max-height:calc(100vh - 120px);overflow:auto}
  223|     #tourOverlay{position:fixed;inset:0;background:rgba(3,8,15,.64);display:none;z-index:999}
  224|     #tourCard{position:fixed;right:20px;bottom:20px;width:380px;background:#0f1b2e;border:1px solid var(--line);border-radius:12px;padding:14px;z-index:1000;display:none}
  225|     #tourCard h3{margin:0 0 6px 0;font-size:14px}
  226|     #tourCard p{margin:0 0 8px 0;font-size:12px;color:var(--muted);line-height:1.5}
  227|     #tourStage{display:inline-block;font-size:10px;padding:2px 8px;border-radius:12px;background:rgba(14,165,163,.15);color:var(--accent);border:1px solid var(--accent);margin-bottom:6px}
  228|     #tourProgress{height:3px;background:var(--line);border-radius:3px;margin-bottom:8px}
  229|     #tourProgressBar{height:100%;background:var(--accent);border-radius:3px;transition:width .3s}
  230|     #tourLoadBtn{background:rgba(14,165,163,.12);border:1px solid var(--accent);color:var(--accent);font-size:11px;margin-bottom:8px;width:100%;padding:6px 10px;border-radius:8px;cursor:pointer}
  231|     #tourLoadBtn:hover{background:rgba(14,165,163,.28)}
  232|     .tour-nav{display:flex;gap:6px;align-items:center}
  233|     #tourSkipBtn{font-size:10px;color:var(--muted);background:transparent;border:none;flex:0 0 auto;width:auto;padding:2px 4px;cursor:pointer;text-decoration:underline}
  234|     .tour-target{outline:2px solid var(--accent);outline-offset:2px;border-radius:8px}
  235|     .report-btn{font-size:10px;padding:2px 7px;width:auto;background:rgba(14,165,163,.10);border:1px solid var(--accent);color:var(--accent);border-radius:4px;cursor:pointer;white-space:nowrap}
  236|     .report-btn:hover{background:rgba(14,165,163,.25)}
  237|     #reportModal{display:none;position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:24px;width:560px;max-width:95vw;max-height:82vh;overflow-y:auto;z-index:201}
  238|     #reportOverlay{display:none;position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:200}
  239|     #reportLlmOut{display:none;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:12px;font-size:12px;white-space:pre-wrap;line-height:1.55;max-height:340px;overflow-y:auto;margin-top:10px}
  240|     @media (max-width: 1100px){
  241|       .wrap{grid-template-columns:1fr}
  242|       #playbookPanel{max-height:none}
  243|     }
  244|     .dash-card{border:1px solid var(--line);border-radius:10px;padding:10px;background:#0f1b2e}
  245|     .dash-card h3{font-size:13px;margin:0 0 6px 0;display:flex;justify-content:space-between;align-items:center;gap:8px}
  246|     .dash-empty{color:var(--muted);font-size:12px;padding:4px}
  247|     .dash-field-err{color:var(--bad);font-size:11px}
  248|     #monitorsTable{margin-top:4px}
  249|     #monitorsTable td:last-child{font-family:monospace;color:var(--accent)}
  250|   </style>
  251| </head>
  252| <body>
  253|   <header>
  254|     <h1>CRT Web Control Plane</h1>
  255|     <div class="top-controls">
  256|       <span class="small">Data Prep → Tuning → Validation/Promotion → Replay/Backtest → Live Runner</span>
  257|       <button id="dashboardBtn" style="width:auto">Dashboard</button>
  258|       <button id="helpBtn" style="width:auto">Help / Start Tour</button>
  259|     </div>
  260|   </header>
  261|   <main class="wrap">
  262|     <section class="panel" id="playbookPanel">
  263|       <h2>Tutorial / Playbook</h2>
  264|       <div class="body">
  265|         <div class="small">Workflow checklist and command navigation.</div>
  266|         <div id="playbookStages" style="margin-top:8px"></div>
  267|       </div>
  268|     </section>
  269|     <section class="panel" id="launcherPanel">
  270|       <h2>Command Launcher</h2>
  271|       <div class="body">
  272|         <label>Category</label>
  273|         <select id="category"></select>
  274|         <label>Command</label>
  275|         <select id="command"></select>
  276|         <div id="desc" class="small" style="margin-top:6px"></div>
  277|         <div class="helper"><strong>When to run this</strong><div id="helperWhen" class="small"></div></div>
  278|         <div class="helper"><strong>Minimum required fields</strong><div id="helperMinFields" class="small"></div></div>
  279|         <div class="helper"><strong>What artifacts to check next</strong><div id="helperArtifacts" class="small"></div></div>
  280|         <div id="formArea"></div>
  281|         <label>Resolved CLI Preview</label>
  282|         <pre id="preview"></pre>
  283|         <div class="grid2">
  284|           <button id="runBtn">Run Command</button>
  285|           <button id="stopBtn">Stop Latest Run</button>
  286|         </div>
  287|       </div>
  288|       <h2>Run History</h2>
  289|       <div class="body" id="historyPanel">
  290|         <input id="search" placeholder="Search by run id / command / args" />
  291|         <div class="hist">
  292|           <table>
  293|             <thead><tr><th>Run</th><th>Command</th><th>Status</th><th>Report</th></tr></thead>
  294|             <tbody id="history"></tbody>
  295|           </table>
  296|         </div>
  297|       </div>
  298|     </section>
  299|     <section class="panel" id="inspectorPanel">
  300|       <h2>Run Inspector</h2>
  301|       <div class="body">
  302|         <div id="runMeta" class="small"></div>
  303|         <h3 style="font-size:13px;margin:8px 0">Monitored Fields</h3>
  304|         <div id="monitorsHint" class="small"></div>
  305|         <table id="monitorsTable" style="display:none">
  306|           <thead><tr><th>Field</th><th>Value</th></tr></thead>
  307|           <tbody id="monitorsBody"></tbody>
  308|         </table>
  309|         <h3 style="font-size:13px;margin:8px 0">Stdout</h3>
  310|         <pre id="stdout"></pre>
  311|         <h3 style="font-size:13px;margin:8px 0">Stderr</h3>
  312|         <pre id="stderr"></pre>
  313|         <h3 style="font-size:13px;margin:8px 0">Artifacts</h3>
  314|         <div id="artifacts"></div>
  315|       </div>
  316|     </section>
  317|   </main>
  318| 
  319|   <main class="wrap dashboard" id="dashboardWrap" style="display:none;grid-template-columns:1fr">
  320|     <section class="panel">
  321|       <h2>Monitoring Dashboard — latest per command</h2>
  322|       <div class="body">
  323|         <div class="small" style="margin-bottom:8px">Most recent run per monitored command. Auto-refreshes every 2 s for running jobs.</div>
  324|         <div id="dashboardGrid" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px"></div>
  325|       </div>
  326|     </section>
  327|   </main>
  328| 
  329|   <div id="tourOverlay"></div>
  330|   <div id="tourCard">
  331|     <span id="tourStage"></span>
  332|     <div id="tourProgress"><div id="tourProgressBar" style="width:0%"></div></div>
  333|     <h3 id="tourTitle">Tour</h3>
  334|     <p id="tourText"></p>
  335|     <button id="tourLoadBtn" style="display:none">Load Command →</button>
  336|     <div class="tour-nav">
  337|       <button id="tourBackBtn" style="flex:1">← Back</button>
  338|       <button id="tourNextBtn" style="flex:1">Next →</button>
  339|       <button id="tourSkipBtn">skip</button>
  340|     </div>
  341|   </div>
  342| 
  343|   <!-- Run Report Modal -->
  344|   <div id="reportOverlay" onclick="closeReport()"></div>
  345|   <div id="reportModal">
  346|     <h3 style="margin:0 0 14px;font-size:15px;color:var(--text)">📋 Run Report &mdash; <span id="reportRunId" style="font-family:monospace;color:var(--accent)"></span></h3>
  347|     <div style="display:flex;gap:10px;flex-wrap:wrap">
  348|       <button id="reportExcelBtn" onclick="downloadExcel()">📊 Download Excel</button>
  349|       <button id="reportLlmBtn" onclick="runLlmAnalysis()">🤖 LLM Analysis</button>
  350|     </div>
  351|     <div id="reportLlmOut"></div>
  352|     <div style="text-align:right;margin-top:14px">
  353|       <button onclick="closeReport()" style="background:transparent;border:1px solid var(--line);color:var(--muted);width:auto;padding:4px 14px">✕ Close</button>
  354|     </div>
  355|   </div>
  356| 
  357|   <script>
  358|     let data={commands:[],categories:[],workflow_stages:[]};
  359|     let latestRunId=null;
  360|     let selectedRunId=null;
  361|     let currentView="runs";
  362|     let monitorsPollTimer=null;
  363|     const el = (id)=>document.getElementById(id);
  364|     const TUTORIAL_VERSION="v2";
  365|     const LS_TUTORIAL_SEEN="tutorial_seen";
  366|     const LS_TUTORIAL_DISMISSED="tutorial_dismissed_version";
  367|     const LS_PLAYBOOK_COMPLETED="playbook_completed";
  368|     const LS_TOUR_PROGRESS="tutorial_progress";
  369| 
  370|     const TOUR_STEPS = [
  371|       { title:"Pipeline Overview", stage:"", commandId:null, target:"#playbookPanel",
  372|         text:"CRT Control Plane orchestrates 5 stages: Data Prep → Tuning → Validation & Promotion → Replay & Backtest → Live Runner. The Playbook panel (left) tracks your progress through each stage." },
  373|       { title:"Prepare Data", stage:"Data Prep", commandId:"data.prepare_data", target:"#launcherPanel",
  374|         text:"Download and validate M15 OHLCV CSVs per instrument. Run this first before any tuning. Output: data/*.csv" },
  375|       { title:"Build Dataset", stage:"Data Prep", commandId:"data.unified_data_builder", target:"#formArea",
  376|         text:"Merges multi-instrument CSVs and applies feature engineering. Output feeds the tuner. Run after Prepare Data." },
  377|       { title:"Tune Parameters", stage:"Tuning", commandId:"tuning.auto_tuner_multi", target:"#formArea",
  378|         text:"Searches the parameter space across all instruments. Output: results/tuner/checkpoint_multi.json — required input for Promotion Manager." },
  379|       { title:"Validate Config", stage:"Validation & Promotion", commandId:"validation.config_validator", target:"#formArea",
  380|         text:"Hard gates: min 10 trades, max 35% drawdown, min fitness 0.15. Soft gates: win rate, expectancy, cross-instrument variance. Returns a ValidationReport — required for promotion." },
  381|       { title:"Promote Config", stage:"Validation & Promotion", commandId:"promotion.manager", target:"#formArea",
  382|         text:"The only path to production. Requires an approved ValidationReport. SHA-256 hashes the config, appends to promotion_log.jsonl, archives the previous version." },
  383|       { title:"Governance", stage:"Validation & Promotion", commandId:"governance.orchestrator", target:"#formArea",
  384|         text:"LLM-driven reflection on live logs after promotion. Detects drift, flags anomalies, suggests hyperparameter tuning. Use --compressed-summary for faster processing." },
  385|       { title:"Capture Baseline", stage:"Replay & Backtest", commandId:"baseline.capture", target:"#formArea",
  386|         text:"Snapshot current state: schema hash, model registry, config SHA-256, validation metrics. Label with --label so you can compare before/after a promotion." },
  387|       { title:"Backtest v2", stage:"Replay & Backtest", commandId:"backtest.v2", target:"#formArea",
  388|         text:"Full CRT backtest candle-by-candle through 4 engines (CRT → Gaussian → Zone Gate → RR). Gaussian scorer loads dynamically from active model registry. No lookahead — deterministic." },
  389|       { title:"BitNet Gate", stage:"Replay & Backtest", commandId:"backtest.bitnet", target:"#formArea",
  390|         text:"BitNet 3B gate overlay. Runs a 3-bit quantised LLM as a tie-breaker filter on top of the 4-engine fusion score. Test gate behaviour before live deployment." },
  391|       { title:"Unified Replay", stage:"Replay & Backtest", commandId:"replay.unified", target:"#formArea",
  392|         text:"Replay a historical run with the current config on identical data. Compare before/after a promotion without running a full new backtest." },
  393|       { title:"Go Live", stage:"Live Runner", commandId:"live.inout_runner", target:"#formArea",
  394|         text:"INOUT Live Runner connects to the live feed. Start only after Config Validator → Promotion → Baseline check all pass. Monitor stdout/stderr live in the Inspector." },
  395|       { title:"Trading Dashboard", stage:"", commandId:null, target:"#dashboardBtn",
  396|         text:"Click Dashboard for the live trading view: active model health, kill switch, 24h trade count, opportunity win rates by session, equity curve, and calibration history." }
  397|     ];
  398|     let tourIndex=0;
  399| 
  400|     function getCompletedState(){
  401|       try { return JSON.parse(localStorage.getItem(LS_PLAYBOOK_COMPLETED) || "{}"); }
  402|       catch(_) { return {}; }
  403|     }
  404|     function setCompletedState(state){
  405|       localStorage.setItem(LS_PLAYBOOK_COMPLETED, JSON.stringify(state));
  406|     }
  407|     function setCompleted(commandId, value){
  408|       const state=getCompletedState();
  409|       state[commandId]=!!value;
  410|       setCompletedState(state);
  411|       renderPlaybook();
  412|     }
  413| 
  414|     function groupByCategory(category){
  415|       return data.commands.filter(c=>c.category===category);
  416|     }
  417|     function statusClass(status){
  418|       return "status st-"+status;
  419|     }
  420|     function validateArg(id, minVal, maxVal){
  421|       const node=el(id);
  422|       const errNode=el("err_"+id);
  423|       if(!node||!errNode){return true;}
  424|       if(node.value.trim()===""){errNode.style.display="none";node.style.borderColor="";return true;}
  425|       const v=parseFloat(node.value);
  426|       if(isNaN(v)){
  427|         errNode.textContent="Must be a number";errNode.style.display="";
  428|         node.style.borderColor="var(--bad)";return false;
  429|       }
  430|       if(minVal!==null&&minVal!==undefined&&v<minVal){
  431|         errNode.textContent=`Min: ${minVal}`;errNode.style.display="";
  432|         node.style.borderColor="var(--bad)";return false;
  433|       }
  434|       if(maxVal!==null&&maxVal!==undefined&&v>maxVal){
  435|         errNode.textContent=`Max: ${maxVal}`;errNode.style.display="";
  436|         node.style.borderColor="var(--bad)";return false;
  437|       }
  438|       errNode.style.display="none";node.style.borderColor="";return true;
  439|     }
  440| 
  441|     function inferInstrument(filePath){
  442|       if(!filePath){return "";}
  443|       const base=filePath.split("/").pop().replace(/[.]csv$/i,"");
  444|       const parts=base.split("_");
  445|       return parts[0]||"";
  446|     }
  447| 
  448|     function onFilePickerChange(selectId, instrumentArgKey){
  449|       const sel=el(selectId);
  450|       if(!sel){return;}
  451|       const instr=el("arg_"+instrumentArgKey);
  452|       if(instr){
  453|         const inferred=inferInstrument(sel.value).toUpperCase();
  454|         if(inferred) instr.value=inferred;
  455|       }
  456|       updatePreview();
  457|     }
  458| 
  459|     async function populateFilePicker(id, glob){
  460|       const sel=el(id);
  461|       if(!sel){return;}
  462|       try{
  463|         const resp=await fetch(`/files?glob=${encodeURIComponent(glob)}`);
  464|         const payload=await resp.json();
  465|         const files=payload.files||[];
  466|         const placeholder=sel.getAttribute("data-required")==="true"?
  467|           `<option value="">— select a file —</option>`:
  468|           `<option value="">— none (use data_dir) —</option>`;
  469|         sel.innerHTML=placeholder+files.map(f=>`<option value="${f}">${f}</option>`).join("");
  470|       }catch(_){
  471|         sel.innerHTML=`<option value="">Error loading files</option>`;
  472|       }
  473|       sel.dispatchEvent(new Event("change"));
  474|     }
  475| 
  476|     function argInputHtml(arg){
  477|       const id="arg_"+arg.key;
  478|       const reqMark=arg.required?` <span style="color:var(--bad)">*</span>`:"";
  479|       const helpHtml=arg.help?`<div class="small" style="color:var(--muted);margin-top:2px">${arg.help}</div>`:"";
  480|       let inner;
  481|       if(arg.kind==="bool"){
  482|         inner=`<label><input id="${id}" type="checkbox" ${arg.default?"checked":""}/> ${arg.key}</label>${helpHtml}`;
  483|       } else if(arg.kind==="choice"){
  484|         const opts=(arg.choices||[]).map(c=>`<option value="${c}" ${arg.default===c?"selected":""}>${c}</option>`).join("");
  485|         inner=`<label>${arg.key}${reqMark}</label><select id="${id}">${opts}</select>${helpHtml}`;
  486|       } else if(arg.kind==="file"){
  487|         const glob=arg.file_glob||"data/*.csv";
  488|         inner=`<label>${arg.key}${reqMark}</label><select id="${id}" data-glob="${glob}" data-required="${arg.required}"><option value="">Loading...</option></select>${helpHtml}`;
  489|       } else if(arg.kind==="file-multi"){
  490|         const glob=arg.file_glob||"logs/*.jsonl";
  491|         inner=`<label>${arg.key}${reqMark}</label><select id="${id}" multiple size="5" data-glob="${glob}" data-kind="file-multi" style="height:auto;min-height:90px;padding:4px;border-radius:6px"><option value="" disabled>Loading…</option></select><div class="small" style="color:var(--muted);margin-top:3px">Hold Ctrl / ⌘ to select multiple files</div>${helpHtml}`;
  492|       } else {
  493|         let val=(arg.default===null||arg.default===undefined)?"":String(arg.default);
  494|         if(!val&&arg.auto_default==="date_version"){
  495|           const _d=new Date();
  496|           val=`v5_auto_${_d.getFullYear()}_${String(_d.getMonth()+1).padStart(2,"0")}`;
  497|         }
  498|         if(arg.kind==="int"||arg.kind==="float"){
  499|           const minAttr=(arg.min_val!==null&&arg.min_val!==undefined)?` min="${arg.min_val}"`:"";
  500|           const maxAttr=(arg.max_val!==null&&arg.max_val!==undefined)?` max="${arg.max_val}"`:"";
  501|           const stepAttr=arg.kind==="float"?` step="any"`:` step="1"`;
  502|           const placeholder=(arg.min_val!==null&&arg.min_val!==undefined&&arg.max_val!==null&&arg.max_val!==undefined)?`${arg.min_val} – ${arg.max_val}`:"";
  503|           const oninput=`oninput="validateArg('${id}',${arg.min_val===null||arg.min_val===undefined?'null':arg.min_val},${arg.max_val===null||arg.max_val===undefined?'null':arg.max_val})"`;
  504|           inner=`<label>${arg.key}${reqMark}</label><input id="${id}" type="number" value="${val}"${minAttr}${maxAttr}${stepAttr} placeholder="${placeholder}" ${oninput} />${helpHtml}<div id="err_${id}" class="small" style="color:var(--bad);display:none"></div>`;
  505|         } else {
  506|           inner=`<label>${arg.key}${reqMark}</label><input id="${id}" type="text" value="${val}" placeholder="${arg.kind==='list'?'comma,separated,values':''}" />${helpHtml}`;
  507|         }
  508|       }
  509|       return `<div id="wrapper_arg_${arg.key}">${inner}</div>`;
  510|     }
  511| 
  512|     function selectedCommand(){
  513|       const id=el("command").value;
  514|       return data.commands.find(c=>c.id===id);
  515|     }
  516|     function selectCommandById(commandId){
  517|       const cmd=data.commands.find(c=>c.id===commandId);
  518|       if(!cmd){return;}
  519|       el("category").value=cmd.category;
  520|       const cmds=groupByCategory(cmd.category);
  521|       el("command").innerHTML=cmds.map(c=>`<option value="${c.id}">${c.title}</option>`).join("");
  522|       el("command").value=commandId;
  523|       renderForm(cmd);
  524|     }
TRIVIAL (omitted, <= 4 lines): ControlPlaneServer.manager, ControlPlaneServer.api, ControlPlaneServer.base_url, find_free_port

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.bind[2]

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


============================== PACKET C-0108#2/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0108#2/3 (tier C) - root control_plane.server:ControlPlaneAPI.ui_html
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneAPI.ui_html -> ControlPlaneServer.manager [i] -> ControlPlaneServer.api [i] -> ControlPlaneServer.base_url [i] -> ControlPlaneServer.stop [i] -> find_free_port [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:ControlPlaneAPI.ui_html  (src/control_plane/server.py:175-993)  [WINDOW 495-844 of a 819-line function: names defined above line 495 are out of view - list them under Need to see, do not guess]
  175|     def ui_html(self) -> str:
  176|         return """<!doctype html>
  177| <html lang="en">
  178| <head>
  179|   <meta charset="utf-8" />
  180|   <meta name="viewport" content="width=device-width, initial-scale=1" />
  181|   <title>CRT Control Plane</title>
  ...
  495|           const _d=new Date();
  496|           val=`v5_auto_${_d.getFullYear()}_${String(_d.getMonth()+1).padStart(2,"0")}`;
  497|         }
  498|         if(arg.kind==="int"||arg.kind==="float"){
  499|           const minAttr=(arg.min_val!==null&&arg.min_val!==undefined)?` min="${arg.min_val}"`:"";
  500|           const maxAttr=(arg.max_val!==null&&arg.max_val!==undefined)?` max="${arg.max_val}"`:"";
  501|           const stepAttr=arg.kind==="float"?` step="any"`:` step="1"`;
  502|           const placeholder=(arg.min_val!==null&&arg.min_val!==undefined&&arg.max_val!==null&&arg.max_val!==undefined)?`${arg.min_val} – ${arg.max_val}`:"";
  503|           const oninput=`oninput="validateArg('${id}',${arg.min_val===null||arg.min_val===undefined?'null':arg.min_val},${arg.max_val===null||arg.max_val===undefined?'null':arg.max_val})"`;
  504|           inner=`<label>${arg.key}${reqMark}</label><input id="${id}" type="number" value="${val}"${minAttr}${maxAttr}${stepAttr} placeholder="${placeholder}" ${oninput} />${helpHtml}<div id="err_${id}" class="small" style="color:var(--bad);display:none"></div>`;
  505|         } else {
  506|           inner=`<label>${arg.key}${reqMark}</label><input id="${id}" type="text" value="${val}" placeholder="${arg.kind==='list'?'comma,separated,values':''}" />${helpHtml}`;
  507|         }
  508|       }
  509|       return `<div id="wrapper_arg_${arg.key}">${inner}</div>`;
  510|     }
  511| 
  512|     function selectedCommand(){
  513|       const id=el("command").value;
  514|       return data.commands.find(c=>c.id===id);
  515|     }
  516|     function selectCommandById(commandId){
  517|       const cmd=data.commands.find(c=>c.id===commandId);
  518|       if(!cmd){return;}
  519|       el("category").value=cmd.category;
  520|       const cmds=groupByCategory(cmd.category);
  521|       el("command").innerHTML=cmds.map(c=>`<option value="${c.id}">${c.title}</option>`).join("");
  522|       el("command").value=commandId;
  523|       renderForm(cmd);
  524|     }
  525| 
  526|     function renderHelpers(cmd){
  527|       const notes=(cmd.quickstart_notes||[]);
  528|       el("helperWhen").textContent = notes.length ? notes[0] : "No quickstart note available.";
  529|       const required = (cmd.args_schema||[]).filter(a=>a.required).map(a=>a.flag?`${a.flag}`:a.key);
  530|       el("helperMinFields").textContent = required.length ? required.join(", ") : "No mandatory flags for default command mode.";
  531|       const art=(cmd.artifacts||[]);
  532|       el("helperArtifacts").textContent = art.length ? art.join(", ") : "No explicit artifact pattern declared.";
  533|     }
  534| 
  535|     function renderForm(cmd){
  536|       el("desc").textContent=cmd.description;
  537|       renderHelpers(cmd);
  538|       const html=(cmd.args_schema||[]).map(arg=>argInputHtml(arg)).join("");
  539|       el("formArea").innerHTML=html;
  540|       // Find sibling instrument arg key (if any) relative to each file picker
  541|       const instrArg=(cmd.args_schema||[]).find(a=>a.key==="instrument");
  542|       const instrKey=instrArg?instrArg.key:null;
  543|       const hasFilePicker=(cmd.args_schema||[]).some(a=>a.kind==="file");
  544|       // Make instrument INPUT read-only when a file picker drives it (leave SELECT dropdowns interactive)
  545|       if(hasFilePicker&&instrKey){
  546|         const instrEl=el("arg_"+instrKey);
  547|         if(instrEl&&instrEl.tagName==="INPUT"){instrEl.readOnly=true;instrEl.style.opacity="0.7";instrEl.title="Auto-filled from CSV selection";}
  548|       }
  549|       (cmd.args_schema||[]).forEach(arg=>{
  550|         if(arg.kind==="file"){
  551|           const selEl=el("arg_"+arg.key);
  552|           if(!selEl){return;}
  553|           // Wire instrument auto-fill on change
  554|           if(instrKey){
  555|             selEl.onchange=()=>onFilePickerChange("arg_"+arg.key, instrKey);
  556|           } else {
  557|             selEl.onchange=updatePreview;
  558|           }
  559|           // Populate options from server
  560|           populateFilePicker("arg_"+arg.key, arg.file_glob||"data/*.csv");
  561|         }
  562|       });
  563|       // Populate file-multi pickers
  564|       (cmd.args_schema||[]).forEach(arg=>{
  565|         if(arg.kind==="file-multi"){
  566|           populateFilePicker("arg_"+arg.key, arg.file_glob||"logs/*.jsonl");
  567|           const sel=el("arg_"+arg.key);
  568|           if(sel) sel.addEventListener("change", updatePreview);
  569|         }
  570|       });
  571|       // compress_logs: auto-derive output path from selected log file
  572|       const logsArgDef=(cmd.args_schema||[]).find(a=>a.key==="logs"&&a.kind==="file-multi");
  573|       const outArgDef=(cmd.args_schema||[]).find(a=>a.auto_default==="compressed_from_logs");
  574|       if(logsArgDef&&outArgDef){
  575|         const logsSel=el("arg_logs");
  576|         const outEl=el("arg_output");
  577|         if(logsSel&&outEl){
  578|           logsSel.addEventListener("change",()=>{
  579|             const first=Array.from(logsSel.selectedOptions).map(o=>o.value)[0]||"";
  580|             if(first){
  581|               const base=first.split("/").pop().replace(/^opportunities_/,"").replace(/[.]jsonl$/,"");
  582|               outEl.value=`logs/compressed_${base}.json`;
  583|             }
  584|             updatePreview();
  585|           });
  586|         }
  587|       }
  588|       // ── applies_to conditional visibility ─────────────────────────────
  589|       const subArgDef=(cmd.args_schema||[]).find(a=>a.positional&&a.kind==="choice");
  590|       if(subArgDef){
  591|         const subEl=el("arg_"+subArgDef.key);
  592|         function applyConditionalVisibility(){
  593|           const val=subEl?subEl.value:"";
  594|           (cmd.args_schema||[]).forEach(arg=>{
  595|             if(!arg.applies_to||!arg.applies_to.length) return;
  596|             const wrapper=el("wrapper_arg_"+arg.key);
  597|             if(wrapper){ wrapper.style.display=arg.applies_to.includes(val)?"":"none"; }
  598|           });
  599|           updatePreview();
  600|         }
  601|         if(subEl) subEl.addEventListener("change",applyConditionalVisibility);
  602|         applyConditionalVisibility();
  603|       }
  604|       updatePreview();
  605|     }
  606| 
  607|     function collectArgs(cmd){
  608|       const args={};
  609|       const subArg=(cmd.args_schema||[]).find(a=>a.key==="subcommand");
  610|       const selectedSub=subArg?(() => {
  611|         const n=el("arg_subcommand");
  612|         return n ? n.value : (subArg.default||null);
  613|       })():null;
  614|       (cmd.args_schema||[]).forEach(arg=>{
  615|         if((arg.applies_to||[]).length && selectedSub && !arg.applies_to.includes(selectedSub)){ return; }
  616|         const node=el("arg_"+arg.key);
  617|         if(!node){return;}
  618|         if(arg.kind==="bool"){ args[arg.key]=!!node.checked; return; }
  619|         if(arg.kind==="file-multi"){ args[arg.key]=Array.from(node.selectedOptions).map(o=>o.value).filter(Boolean); return; }
  620|         const raw=(node.value||"").trim();
  621|         if(raw===""){ if(arg.required){ args[arg.key]=null; } return; }
  622|         if(arg.kind==="int"){ args[arg.key]=parseInt(raw,10); return; }
  623|         if(arg.kind==="float"){ args[arg.key]=parseFloat(raw); return; }
  624|         if(arg.kind==="list"){ args[arg.key]=raw.split(",").map(v=>v.trim()).filter(Boolean); return; }
  625|         args[arg.key]=raw;
  626|       });
  627|       return args;
  628|     }
  629| 
  630|     function updatePreview(){
  631|       const cmd=selectedCommand();
  632|       if(!cmd){return;}
  633|       const args=collectArgs(cmd);
  634|       const selectedSub=args.subcommand || null;
  635|       let preview=`${cmd.mode==='module'?'python -m '+cmd.script:'python '+cmd.script}`;
  636|       (cmd.args_schema||[]).forEach(arg=>{
  637|         if((arg.applies_to||[]).length && selectedSub && !arg.applies_to.includes(selectedSub)){ return; }
  638|         const v=args[arg.key];
  639|         if(v===undefined||v===null||v===""){ return; }
  640|         if(arg.positional){ preview+=` ${v}`; return; }
  641|         if(arg.kind==="bool"){ if(v){ preview+=` ${arg.flag}`; } return; }
  642|         if(arg.kind==="list"){ if(v.length){ preview+=` ${arg.flag} ${v.join(" ")}`; } return; }
  643|         if(arg.kind==="file-multi"){ if(v&&v.length){ preview+=` ${arg.flag} ${v.join(" ")}`; } return; }
  644|         preview+=` ${arg.flag} ${v}`;
  645|       });
  646|       el("preview").textContent=preview;
  647|     }
  648| 
  649|     function renderPlaybook(){
  650|       const completeState=getCompletedState();
  651|       const stages=data.workflow_stages||[];
  652|       const byStage=(stage)=>data.commands.filter(c=>(c.workflow_stage||c.category)===stage);
  653|       const html=stages.map(stage=>{
  654|         const items=byStage(stage).map(cmd=>{
  655|           const completed=!!completeState[cmd.id];
  656|           const next=(cmd.recommended_next_command_ids||[]).join(", ");
  657|           return `<div class="stage-item">
  658|             <div><strong>${cmd.title}</strong> <span class="chip ${completed?"completed":""}">${completed?"Completed":"Pending"}</span></div>
  659|             <div class="small">${cmd.description}</div>
  660|             <div class="small">${next?`Suggested next: ${next}`:"Suggested next: -"}</div>
  661|             <div class="actions">
  662|               <button style="width:auto" data-jump="${cmd.id}">Jump</button>
  663|               <button style="width:auto" data-toggle="${cmd.id}">${completed?"Mark pending":"Mark complete"}</button>
  664|             </div>
  665|           </div>`;
  666|         }).join("");
  667|         return `<div class="stage"><h3>${stage}</h3>${items || '<div class="small">No commands</div>'}</div>`;
  668|       }).join("");
  669|       el("playbookStages").innerHTML=html;
  670|       el("playbookStages").querySelectorAll("[data-jump]").forEach(btn=>{
  671|         btn.onclick=()=>selectCommandById(btn.getAttribute("data-jump"));
  672|       });
  673|       el("playbookStages").querySelectorAll("[data-toggle]").forEach(btn=>{
  674|         const id=btn.getAttribute("data-toggle");
  675|         btn.onclick=()=>setCompleted(id, !getCompletedState()[id]);
  676|       });
  677|     }
  678| 
  679|     async function refreshCommands(){
  680|       const resp=await fetch("/commands");
  681|       data=await resp.json();
  682|       const catSel=el("category");
  683|       catSel.innerHTML=data.categories.map(c=>`<option value="${c}">${c}</option>`).join("");
  684|       catSel.onchange=()=>{
  685|         const cmds=groupByCategory(catSel.value);
  686|         el("command").innerHTML=cmds.map(c=>`<option value="${c.id}">${c.title}</option>`).join("");
  687|         renderForm(selectedCommand());
  688|       };
  689|       catSel.dispatchEvent(new Event("change"));
  690|       el("command").onchange=()=>renderForm(selectedCommand());
  691|       renderPlaybook();
  692|     }
  693| 
  694|     function fmtMonitorValue(f){
  695|       if(f.error){ return `<span class="dash-field-err" title="${f.error.replace(/"/g,'&quot;')}">err</span>`; }
  696|       const v=f.value;
  697|       if(v===null||v===undefined){ return "—"; }
  698|       const unit=f.unit?` ${f.unit}`:"";
  699|       if(f.format==="float"&&typeof v==="number"){ return `${v.toFixed(4)}${unit}`; }
  700|       if(f.format==="timestamp"&&typeof v==="string"){ return v.replace("T"," ").replace(/[.][^Z]*/,"")+" UTC"; }
  701|       return `${v}${unit}`;
  702|     }
  703| 
  704|     async function refreshMonitors(runId){
  705|       try{
  706|         const resp=await fetch(`/runs/${runId}/monitors`);
  707|         const payload=await resp.json();
  708|         const tbody=el("monitorsBody");
  709|         const hint=el("monitorsHint");
  710|         const tbl=el("monitorsTable");
  711|         const fields=payload.fields||[];
  712|         if(!fields.length){
  713|           tbl.style.display="none";
  714|           hint.textContent="No tracked fields configured for this command.";
  715|           return;
  716|         }
  717|         hint.textContent="";
  718|         tbl.style.display="";
  719|         tbody.innerHTML=fields.map(f=>`<tr><td>${f.label}</td><td>${fmtMonitorValue(f)}</td></tr>`).join("");
  720|       }catch(_){}
  721|     }
  722| 
  723|     function startMonitorsPoll(runId, status){
  724|       if(monitorsPollTimer){ clearInterval(monitorsPollTimer); monitorsPollTimer=null; }
  725|       refreshMonitors(runId);
  726|       if(status==="running"||status==="queued"){
  727|         monitorsPollTimer=setInterval(()=>refreshMonitors(runId),2000);
  728|       }
  729|     }
  730| 
  731|     async function refreshDashboard(){
  732|       if(currentView!=="dashboard"){ return; }
  733|       try{
  734|         const resp=await fetch("/monitors/dashboard");
  735|         const payload=await resp.json();
  736|         const cmdMeta={};
  737|         (data.commands||[]).forEach(c=>{ cmdMeta[c.id]=c; });
  738|         const grid=el("dashboardGrid");
  739|         const cmds=payload.commands||[];
  740|         if(!cmds.length){
  741|           grid.innerHTML=`<div class="dash-empty">No monitored commands configured. Add entries to configs/control_plane/monitors.json.</div>`;
  742|           return;
  743|         }
  744|         grid.innerHTML=cmds.map(entry=>{
  745|           const cmd=cmdMeta[entry.command_id]||{title:entry.command_id};
  746|           const statusCls=entry.status?`st-${entry.status}`:"st-queued";
  747|           const runLabel=entry.run_id?entry.run_id.slice(0,8):"—";
  748|           const tsLabel=entry.started_at?(entry.started_at.replace("T"," ").replace(/[.][^Z]*/,"")+" UTC"):"no runs yet";
  749|           const rows=(entry.fields||[]).map(f=>`<tr><td>${f.label}</td><td>${fmtMonitorValue(f)}</td></tr>`).join("")
  750|             ||`<tr><td colspan="2" class="dash-empty">No data yet — run this command first.</td></tr>`;
  751|           return `<div class="dash-card">
  752|             <h3><span>${cmd.title}</span><span class="status ${statusCls}">${entry.status||"no runs"}</span></h3>
  753|             <div class="small" style="margin-bottom:4px">Run ${runLabel} &bull; ${tsLabel}</div>
  754|             <table><tbody>${rows}</tbody></table>
  755|           </div>`;
  756|         }).join("");
  757|       }catch(_){}
  758|     }
  759| 
  760|     function setView(view){
  761|       currentView=view;
  762|       document.querySelector("main.wrap:not(.dashboard)").style.display=(view==="runs")?"grid":"none";
  763|       el("dashboardWrap").style.display=(view==="dashboard")?"grid":"none";
  764|       el("dashboardBtn").textContent=(view==="dashboard")?"← Back to Runs":"Dashboard";
  765|       if(view==="dashboard"){ refreshDashboard(); }
  766|     }
  767| 
  768|     async function refreshRuns(){
  769|       const q=encodeURIComponent((el("search").value||"").trim());
  770|       const resp=await fetch(`/runs?q=${q}`);
  771|       const payload=await resp.json();
  772|       el("history").innerHTML=payload.runs.map(r=>`<tr onclick="inspectRun('${r.run_id}')"><td>${r.run_id.slice(0,8)}</td><td>${r.command_id}</td><td><span class="${statusClass(r.status)}">${r.status}</span></td><td><button class="report-btn" onclick="event.stopPropagation();showReport('${r.run_id}')">📋 Report</button></td></tr>`).join("");
  773|       if(selectedRunId){
  774|         const present=payload.runs.find(r=>r.run_id===selectedRunId);
  775|         if(present){ inspectRun(selectedRunId, false); }
  776|       }
  777|     }
  778|     async function inspectRun(runId, updateSelection=true){
  779|       if(updateSelection){ selectedRunId=runId; }
  780|       const runResp=await fetch(`/runs/${runId}`);
  781|       const runPayload=await runResp.json();
  782|       const run=runPayload.run;
  783|       el("runMeta").textContent=`${run.command_id} | status=${run.status} | exit=${run.exit_code} | started=${run.started_at||'-'} | ended=${run.ended_at||'-'}`;
  784|       startMonitorsPoll(runId, run.status);
  785|       const logsResp=await fetch(`/runs/${runId}/logs`);
  786|       const logs=await logsResp.json();
  787|       el("stdout").textContent=logs.logs.stdout||"";
  788|       el("stderr").textContent=logs.logs.stderr||"";
  789|       const artResp=await fetch(`/runs/${runId}/artifacts`);
  790|       const arts=await artResp.json();
  791|       el("artifacts").innerHTML=(arts.artifacts||[]).map(a=>`<div class="artifact"><span>${a.path}</span><span>${a.exists?'exists':'missing'}</span></div>`).join("");
  792|     }
  793|     async function runCommand(){
  794|       const cmd=selectedCommand();
  795|       let valid=true;
  796|       (cmd.args_schema||[]).forEach(arg=>{
  797|         if(arg.kind==="int"||arg.kind==="float"){
  798|           if(!validateArg("arg_"+arg.key,
  799|               (arg.min_val===null||arg.min_val===undefined)?null:arg.min_val,
  800|               (arg.max_val===null||arg.max_val===undefined)?null:arg.max_val)){valid=false;}
  801|         }
  802|         if(arg.required){
  803|           const node=el("arg_"+arg.key);
  804|           if(node&&node.type!=="checkbox"&&!node.value.trim()){
  805|             const errNode=el("err_arg_"+arg.key);
  806|             if(errNode){errNode.textContent="Required";errNode.style.display="";}
  807|             node.style.borderColor="var(--bad)";valid=false;
  808|           }
  809|         }
  810|       });
  811|       if(!valid){return;}
  812|       const args=collectArgs(cmd);
  813|       const resp=await fetch(`/commands/${cmd.id}/runs`, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({args})});
  814|       const payload=await resp.json();
  815|       latestRunId=payload.run.run_id;
  816|       selectedRunId=latestRunId;
  817|       await refreshRuns();
  818|       await inspectRun(latestRunId);
  819|       setCompleted(cmd.id, true);
  820|     }
  821|     async function stopLatest(){
  822|       if(!latestRunId){ return; }
  823|       await fetch(`/runs/${latestRunId}/stop`, {method:"POST"});
  824|       await refreshRuns();
  825|       await inspectRun(latestRunId);
  826|     }
  827| 
  828|     function clearTourTarget(){
  829|       document.querySelectorAll(".tour-target").forEach(n=>n.classList.remove("tour-target"));
  830|     }
  831|     function showTourStep(idx){
  832|       if(idx<0||idx>=TOUR_STEPS.length){ endTour(true); return; }
  833|       tourIndex=idx;
  834|       const step=TOUR_STEPS[idx];
  835|       localStorage.setItem(LS_TOUR_PROGRESS, String(idx));
  836|       const pct=Math.round((idx/(TOUR_STEPS.length-1))*100);
  837|       el("tourProgressBar").style.width=pct+"%";
  838|       const badge=el("tourStage");
  839|       if(step.stage){ badge.textContent=step.stage; badge.style.display="inline-block"; }
  840|       else { badge.style.display="none"; }
  841|       el("tourTitle").textContent=`Step ${idx+1}/${TOUR_STEPS.length}: ${step.title}`;
  842|       el("tourText").textContent=step.text;
  843|       const loadBtn=el("tourLoadBtn");
  844|       if(step.commandId){ loadBtn.style.display="block"; loadBtn.textContent=`Load: ${step.title} →`; }
TRIVIAL (omitted, <= 4 lines): ControlPlaneServer.manager, ControlPlaneServer.api, ControlPlaneServer.base_url, find_free_port

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.bind[2]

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


============================== PACKET C-0108#3/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0108#3/3 (tier C) - root control_plane.server:ControlPlaneAPI.ui_html
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneAPI.ui_html -> ControlPlaneServer.manager [i] -> ControlPlaneServer.api [i] -> ControlPlaneServer.base_url [i] -> ControlPlaneServer.stop [i] -> find_free_port [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:ControlPlaneAPI.ui_html  (src/control_plane/server.py:175-993)  [WINDOW 815-993 of a 819-line function: names defined above line 815 are out of view - list them under Need to see, do not guess]
  175|     def ui_html(self) -> str:
  176|         return """<!doctype html>
  177| <html lang="en">
  178| <head>
  179|   <meta charset="utf-8" />
  180|   <meta name="viewport" content="width=device-width, initial-scale=1" />
  181|   <title>CRT Control Plane</title>
  ...
  815|       latestRunId=payload.run.run_id;
  816|       selectedRunId=latestRunId;
  817|       await refreshRuns();
  818|       await inspectRun(latestRunId);
  819|       setCompleted(cmd.id, true);
  820|     }
  821|     async function stopLatest(){
  822|       if(!latestRunId){ return; }
  823|       await fetch(`/runs/${latestRunId}/stop`, {method:"POST"});
  824|       await refreshRuns();
  825|       await inspectRun(latestRunId);
  826|     }
  827| 
  828|     function clearTourTarget(){
  829|       document.querySelectorAll(".tour-target").forEach(n=>n.classList.remove("tour-target"));
  830|     }
  831|     function showTourStep(idx){
  832|       if(idx<0||idx>=TOUR_STEPS.length){ endTour(true); return; }
  833|       tourIndex=idx;
  834|       const step=TOUR_STEPS[idx];
  835|       localStorage.setItem(LS_TOUR_PROGRESS, String(idx));
  836|       const pct=Math.round((idx/(TOUR_STEPS.length-1))*100);
  837|       el("tourProgressBar").style.width=pct+"%";
  838|       const badge=el("tourStage");
  839|       if(step.stage){ badge.textContent=step.stage; badge.style.display="inline-block"; }
  840|       else { badge.style.display="none"; }
  841|       el("tourTitle").textContent=`Step ${idx+1}/${TOUR_STEPS.length}: ${step.title}`;
  842|       el("tourText").textContent=step.text;
  843|       const loadBtn=el("tourLoadBtn");
  844|       if(step.commandId){ loadBtn.style.display="block"; loadBtn.textContent=`Load: ${step.title} →`; }
  845|       else { loadBtn.style.display="none"; }
  846|       clearTourTarget();
  847|       const node=document.querySelector(step.target);
  848|       if(node){ node.classList.add("tour-target"); node.scrollIntoView({behavior:"smooth",block:"center"}); }
  849|       el("tourOverlay").style.display="block";
  850|       el("tourCard").style.display="block";
  851|       el("tourBackBtn").disabled=idx===0;
  852|       el("tourNextBtn").textContent=idx===TOUR_STEPS.length-1?"✓ Finish":"Next →";
  853|     }
  854|     function startTour(force=false){
  855|       const seen=localStorage.getItem(LS_TUTORIAL_SEEN)==="1";
  856|       const dismissed=localStorage.getItem(LS_TUTORIAL_DISMISSED)===(TUTORIAL_VERSION);
  857|       if(!force && (seen || dismissed)){ return; }
  858|       const saved=Number(localStorage.getItem(LS_TOUR_PROGRESS) || "0");
  859|       showTourStep(Number.isFinite(saved)?saved:0);
  860|     }
  861|     function endTour(markSeen){
  862|       clearTourTarget();
  863|       el("tourOverlay").style.display="none";
  864|       el("tourCard").style.display="none";
  865|       if(markSeen){
  866|         localStorage.setItem(LS_TUTORIAL_SEEN, "1");
  867|         localStorage.removeItem(LS_TOUR_PROGRESS);
  868|       }
  869|     }
  870|     function skipTour(){
  871|       localStorage.setItem(LS_TUTORIAL_DISMISSED, TUTORIAL_VERSION);
  872|       endTour(true);
  873|     }
  874| 
  875|     el("runBtn").onclick=runCommand;
  876|     el("stopBtn").onclick=stopLatest;
  877|     el("search").oninput=refreshRuns;
  878|     el("dashboardBtn").onclick=()=>setView(currentView==="dashboard"?"runs":"dashboard");
  879|     setInterval(refreshDashboard, 2000);
  880|     el("helpBtn").onclick=()=>{
  881|       localStorage.removeItem(LS_TUTORIAL_SEEN);
  882|       localStorage.removeItem(LS_TUTORIAL_DISMISSED);
  883|       localStorage.setItem(LS_TOUR_PROGRESS, "0");
  884|       startTour(true);
  885|     };
  886|     el("tourNextBtn").onclick=()=>{ if(tourIndex===TOUR_STEPS.length-1){ endTour(true); } else { showTourStep(tourIndex+1); } };
  887|     el("tourBackBtn").onclick=()=>showTourStep(Math.max(0,tourIndex-1));
  888|     el("tourSkipBtn").onclick=skipTour;
  889|     el("tourLoadBtn").onclick=()=>{ const s=TOUR_STEPS[tourIndex]; if(s&&s.commandId) selectCommandById(s.commandId); };
  890| 
  891|     document.addEventListener("input", (evt)=>{ if(evt.target.id && evt.target.id.startsWith("arg_")) updatePreview(); });
  892|     refreshCommands().then(async ()=>{
  893|       await refreshRuns();
  894|       startTour(false);
  895|     });
  896|     setInterval(refreshRuns, 2000);
  897| 
  898|     // ── Run Report Modal ─────────────────────────────────────────────
  899|     let _reportRunId = null;
  900| 
  901|     function showReport(runId){
  902|       _reportRunId = runId;
  903|       el("reportRunId").textContent = runId.slice(0, 8);
  904|       el("reportLlmOut").style.display = "none";
  905|       el("reportLlmOut").textContent = "";
  906|       el("reportLlmBtn").disabled = false;
  907|       el("reportLlmBtn").textContent = "🤖 LLM Analysis";
  908|       el("reportExcelBtn").disabled = false;
  909|       el("reportOverlay").style.display = "block";
  910|       el("reportModal").style.display = "block";
  911|     }
  912| 
  913|     function closeReport(){
  914|       el("reportOverlay").style.display = "none";
  915|       el("reportModal").style.display = "none";
  916|       _reportRunId = null;
  917|     }
  918| 
  919|     async function downloadExcel(){
  920|       if(!_reportRunId) return;
  921|       const btn = el("reportExcelBtn");
  922|       const out = el("reportLlmOut");
  923|       btn.disabled = true;
  924|       btn.textContent = "⏳ Building…";
  925|       try {
  926|         const resp = await fetch(`/runs/${_reportRunId}/report/excel`);
  927|         if(!resp.ok){
  928|           // Server returned an error — show message in output area
  929|           let errText = "";
  930|           try { const j=await resp.json(); errText=j.error||JSON.stringify(j); } catch(_){ errText=await resp.text(); }
  931|           out.style.display = "block";
  932|           out.textContent = "Excel error (" + resp.status + "): " + errText;
  933|           btn.disabled = false;
  934|           btn.textContent = "📊 Download Excel";
  935|           return;
  936|         }
  937|         const blob = await resp.blob();
  938|         const url  = URL.createObjectURL(blob);
  939|         const a    = document.createElement("a");
  940|         a.href     = url;
  941|         a.download = `run_${_reportRunId.slice(0,8)}_report.xlsx`;
  942|         document.body.appendChild(a);
  943|         a.click();
  944|         document.body.removeChild(a);
  945|         URL.revokeObjectURL(url);
  946|         btn.textContent = "✓ Downloaded";
  947|         setTimeout(()=>{ btn.textContent="📊 Download Excel"; btn.disabled=false; }, 2000);
  948|       } catch(e){
  949|         out.style.display = "block";
  950|         out.textContent = "Network error: " + e.message;
  951|         btn.disabled = false;
  952|         btn.textContent = "📊 Download Excel";
  953|       }
  954|     }
  955| 
  956|     async function runLlmAnalysis(){
  957|       if(!_reportRunId) return;
  958|       const btn = el("reportLlmBtn");
  959|       const out = el("reportLlmOut");
  960|       btn.disabled = true;
  961|       btn.textContent = "⏳ Analysing…";
  962|       out.style.display = "block";
  963|       out.textContent = "Calling Groq API — this may take up to 30 s…";
  964|       try {
  965|         const resp = await fetch(`/runs/${_reportRunId}/report/llm`, {method:"POST"});
  966|         const data = await resp.json();
  967|         if(data.ok){
  968|           // Render bullet lines: lines starting with • get a styled div
  969|           const lines = data.analysis.split("\\n");
  970|           out.innerHTML = lines.map(l=>{
  971|             const t = l.trim();
  972|             if(!t) return "";
  973|             if(t.startsWith("•")){
  974|               return `<div style="margin:4px 0;padding-left:14px;text-indent:-14px">${t}</div>`;
  975|             }
  976|             return `<div style="margin:2px 0;color:var(--muted)">${t}</div>`;
  977|           }).filter(Boolean).join("");
  978|           btn.textContent = "✓ Done";
  979|         } else {
  980|           out.textContent = "Error: " + (data.error || "unknown error");
  981|           btn.disabled = false;
  982|           btn.textContent = "🤖 Retry";
  983|         }
  984|       } catch(e){
  985|         out.textContent = "Network error: " + e.message;
  986|         btn.disabled = false;
  987|         btn.textContent = "🤖 Retry";
  988|       }
  989|     }
  990|   </script>
  991| </body>
  992| </html>
  993| """
TRIVIAL (omitted, <= 4 lines): ControlPlaneServer.manager, ControlPlaneServer.api, ControlPlaneServer.base_url, find_free_port

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.bind[2]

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


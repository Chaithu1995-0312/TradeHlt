
============================== PACKET C-0020 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0020 (tier C) - root agent.modes.log_query_mode:_log_get_trade
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.log_query] (authority: src/agent/log_query.py and agent/modes/log_query_mode.py module docstrings)
  - Agent-readable query layer over the execution memory: logs/index/{run,instrument,trade}_index.jsonl with logs/run_{RUN_ID}/{instr}/{instr}_fusion.jsonl as primary source of truth.
  - log.get_run / log.get_trade / log.query are write=False; if log_query is not importable, handlers return an error dict rather than raising.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _log_get_trade -> get_trade -> _iter_jsonl_from_offset -> _scan_fusion_paths
- Called from: agent.log_query:get_instrument, agent.log_query:query

CODE (only these functions are under review; STUBS are context only)
### agent.modes.log_query_mode:_log_get_trade  (src/agent/modes/log_query_mode.py:58-64)
   58| def _log_get_trade(trade_id: str) -> dict:
   59|     if not _LQ_AVAILABLE:
   60|         return {"status": "error", "error": "log_query module not available"}
   61|     result = _log_query.get_trade(trade_id)
   62|     if result is None:
   63|         return {"status": "not_found", "trade_id": trade_id}
   64|     return result

### agent.log_query:get_trade  (src/agent/log_query.py:207-247)
  207| def get_trade(trade_id: str) -> Optional[dict]:
  208|     """
  209|     Return the ENTRY record for *trade_id*, or ``None`` if not found.
  210| 
  211|     Strategy
  212|     --------
  213|     1. Look up the trade in ``logs/index/trade_index.jsonl``
  214|        → seek to the stored byte offset in the fusion JSONL
  215|        → return the first ENTRY record whose trade_id matches.
  216|     2. On index miss (or seek miss), fall back to a one-level path scan
  217|        across all fusion JSONL files.
  218| 
  219|     Returns the full ENTRY record dict, including the ``_ctx`` envelope if
  220|     the record was written after the Phase M enhancement.
  221|     """
  222|     if not trade_id:
  223|         return None
  224| 
  225|     # Index first
  226|     for idx_rec in _iter_jsonl(_TRADE_INDEX_PATH):
  227|         if idx_rec.get("trade_id") != trade_id:
  228|             continue
  229|         log_path = Path(idx_rec.get("log_path", ""))
  230|         offset   = int(idx_rec.get("offset", 0))
  231|         # Try seek-then-scan from stored offset
  232|         for record in _iter_jsonl_from_offset(log_path, offset):
  233|             if record.get("trade_id") == trade_id and record.get("event") == "ENTRY":
  234|                 return record
  235|         # Seek may have overshot — full scan of that specific file
  236|         for record in _iter_jsonl(log_path):
  237|             if record.get("trade_id") == trade_id and record.get("event") == "ENTRY":
  238|                 return record
  239|         return None  # index pointed to a real path but trade not found there
  240| 
  241|     # Fallback: scan all known fusion files (no recursion)
  242|     for path in _scan_fusion_paths(None, None):
  243|         for record in _iter_jsonl(path):
  244|             if record.get("trade_id") == trade_id and record.get("event") == "ENTRY":
  245|                 return record
  246| 
  247|     return None

### agent.log_query:_iter_jsonl_from_offset  (src/agent/log_query.py:71-95)
   71| def _iter_jsonl_from_offset(path: Path, offset: int) -> Iterator[dict]:
   72|     """
   73|     Stream JSONL from a byte offset.
   74|     Degrades to full scan if seek fails (e.g. offset is stale or 0).
   75|     Never raises.
   76|     """
   77|     if not path.is_file():
   78|         return
   79|     try:
   80|         with path.open("r", encoding="utf-8") as fh:
   81|             if offset > 0:
   82|                 try:
   83|                     fh.seek(offset)
   84|                 except OSError:
   85|                     fh.seek(0)
   86|             for line in fh:
   87|                 line = line.strip()
   88|                 if not line:
   89|                     continue
   90|                 try:
   91|                     yield json.loads(line)
   92|                 except json.JSONDecodeError:
   93|                     continue
   94|     except OSError:
   95|         return

### agent.log_query:_scan_fusion_paths  (src/agent/log_query.py:102-139)
  102| def _scan_fusion_paths(
  103|     instrument: Optional[str],
  104|     run_id: Optional[str],
  105| ) -> list[Path]:
  106|     """
  107|     Locate fusion JSONL files without recursive scanning.
  108| 
  109|     Pattern: logs/run_{run_id}/{instrument}/{instrument}_fusion.jsonl
  110| 
  111|     One glob level: logs/run_*/  — then one iterdir() inside.
  112|     """
  113|     results: list[Path] = []
  114|     if not _LOGS_DIR.is_dir():
  115|         return results
  116| 
  117|     if run_id:
  118|         run_dirs = [_LOGS_DIR / f"run_{run_id}"]
  119|     else:
  120|         # Single glob — not recursive
  121|         run_dirs = [d for d in _LOGS_DIR.glob("run_*") if d.is_dir()]
  122| 
  123|     for rd in run_dirs:
  124|         if not rd.is_dir():
  125|             continue
  126|         if instrument:
  127|             candidate = rd / instrument / f"{instrument}_fusion.jsonl"
  128|             if candidate.is_file():
  129|                 results.append(candidate)
  130|         else:
  131|             # One iterdir() level — no further recursion
  132|             for instr_dir in rd.iterdir():
  133|                 if not instr_dir.is_dir():
  134|                     continue
  135|                 candidate = instr_dir / f"{instr_dir.name}_fusion.jsonl"
  136|                 if candidate.is_file():
  137|                     results.append(candidate)
  138| 
  139|     return results
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
- agent.log_query:_iter_jsonl  src/agent/log_query.py:50  `def _iter_jsonl(path: Path) -> Iterator[dict]:`  - Stream JSONL records one at a time.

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


============================== PACKET C-0021 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0021 (tier C) - root agent.modes.log_query_mode:_log_query_fn
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.log_query] (authority: src/agent/log_query.py and agent/modes/log_query_mode.py module docstrings)
  - Agent-readable query layer over the execution memory: logs/index/{run,instrument,trade}_index.jsonl with logs/run_{RUN_ID}/{instr}/{instr}_fusion.jsonl as primary source of truth.
  - log.get_run / log.get_trade / log.query are write=False; if log_query is not importable, handlers return an error dict rather than raising.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _log_query_fn -> query -> get_instrument
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.modes.log_query_mode:_log_query_fn  (src/agent/modes/log_query_mode.py:80-94)
   80| def _log_query_fn(
   81|     instrument: Optional[str] = None,
   82|     run_id: Optional[str] = None,
   83|     trade_id: Optional[str] = None,
   84|     limit: int = 50,
   85| ) -> dict:
   86|     if not _LQ_AVAILABLE:
   87|         return {"status": "error", "error": "log_query module not available"}
   88|     records = _log_query.query(
   89|         instrument=instrument,
   90|         run_id=run_id,
   91|         trade_id=trade_id,
   92|         limit=limit,
   93|     )
   94|     return {"status": "ok", "count": len(records), "records": records}

### agent.log_query:query  (src/agent/log_query.py:250-341)
  250| def query(
  251|     instrument: Optional[str] = None,
  252|     run_id: Optional[str] = None,
  253|     trade_id: Optional[str] = None,
  254|     limit: int = 50,
  255| ) -> list[dict]:
  256|     """
  257|     Query ENTRY records across the execution memory layer.
  258| 
  259|     Hierarchy (most specific wins)
  260|     ───────────────────────────────
  261|     trade_id   → return exactly that one trade (delegates to get_trade)
  262|     run_id     → all ENTRY records for that run
  263|     instrument → all ENTRY records for that instrument across all runs
  264|     (none)     → most recent ``limit`` ENTRY records across all runs
  265| 
  266|     Returns
  267|     -------
  268|     list[dict]
  269|         ENTRY records sorted by ``timestamp`` descending (most recent first),
  270|         capped at *limit*. EXIT and REJECT records are never returned here;
  271|         use ``get_trade(trade_id)`` and then stream the fusion JSONL for the
  272|         full lifecycle.
  273| 
  274|     Notes
  275|     -----
  276|     * Streams line-by-line; stops each file as soon as *limit* is reached.
  277|     * Never loads full files into memory.
  278|     * Capped at 500 even if a higher limit is requested.
  279|     """
  280|     limit = max(1, min(limit, 500))
  281| 
  282|     if trade_id:
  283|         rec = get_trade(trade_id)
  284|         return [rec] if rec is not None else []
  285| 
  286|     # Resolve fusion JSONL paths ─────────────────────────────────────────────
  287|     if instrument or run_id:
  288|         instr_records = get_instrument(instrument or "", run_id) if instrument else []
  289| 
  290|         # run_id-only: look up instrument via run_index
  291|         if not instr_records and run_id:
  292|             run_rec = get_run(run_id)
  293|             if run_rec:
  294|                 instr_records = [{
  295|                     "instrument":  run_rec.get("instrument", ""),
  296|                     "run_id":      run_id,
  297|                     "log_dir":     run_rec.get("log_dir", ""),
  298|                     "trade_count": 0,
  299|                     "offset":      0,
  300|                 }]
  301| 
  302|         # Resolve index records → actual JSONL paths
  303|         paths: list[Path] = []
  304|         for ir in instr_records:
  305|             log_dir = ir.get("log_dir", "")
  306|             instr   = ir.get("instrument", "")
  307|             if log_dir and instr:
  308|                 p = Path(log_dir) / f"{instr}_fusion.jsonl"
  309|                 if p.is_file():
  310|                     paths.append(p)
  311| 
  312|         if not paths:
  313|             # Final fallback: one-level scan
  314|             paths = _scan_fusion_paths(instrument, run_id)
  315|     else:
  316|         paths = _scan_fusion_paths(None, None)
  317| 
  318|     # Stream ENTRY records ────────────────────────────────────────────────────
  319|     results: list[dict] = []
  320|     for path in paths:
  321|         if len(results) >= limit:
  322|             break
  323|         for record in _iter_jsonl(path):
  324|             if record.get("event") != "ENTRY":
  325|                 continue
  326|             # Post-filter by instrument / run_id if they came in as constraints
  327|             if instrument and record.get("instrument") != instrument:
  328|                 ctx = record.get("_ctx", {})
  329|                 if ctx.get("instrument") != instrument:
  330|                     continue
  331|             if run_id:
  332|                 ctx = record.get("_ctx", {})
  333|                 if ctx.get("run_id") != run_id:
  334|                     continue
  335|             results.append(record)
  336|             if len(results) >= limit:
  337|                 break
  338| 
  339|     # Sort descending by timestamp and cap
  340|     results.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
  341|     return results[:limit]

### agent.log_query:get_instrument  (src/agent/log_query.py:164-204)
  164| def get_instrument(
  165|     instrument: str,
  166|     run_id: Optional[str] = None,
  167| ) -> list[dict]:
  168|     """
  169|     Return instrument index records for *instrument* (optionally filtered by *run_id*).
  170| 
  171|     Index first; falls back to a path scan and reconstructs minimal index records
  172|     if the instrument_index has no entries for this instrument.
  173| 
  174|     Returns a list of index records — not trade records.
  175|     Use ``query(instrument=...)`` to get trade ENTRY records.
  176|     """
  177|     if not instrument:
  178|         return []
  179| 
  180|     # Index first
  181|     results = [
  182|         rec for rec in _iter_jsonl(_INSTRUMENT_INDEX_PATH)
  183|         if rec.get("instrument") == instrument
  184|         and (run_id is None or rec.get("run_id") == run_id)
  185|     ]
  186|     if results:
  187|         return results
  188| 
  189|     # Fallback: one-level path scan
  190|     paths = _scan_fusion_paths(instrument, run_id)
  191|     fallback: list[dict] = []
  192|     for p in paths:
  193|         try:
  194|             inferred_run_id = p.parent.parent.name.removeprefix("run_")
  195|         except Exception:  # noqa: BLE001
  196|             inferred_run_id = ""
  197|         fallback.append({
  198|             "instrument":  instrument,
  199|             "run_id":      inferred_run_id,
  200|             "log_dir":     str(p.parent),
  201|             "trade_count": 0,
  202|             "offset":      0,
  203|         })
  204|     return fallback
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
- agent.log_query:get_trade  src/agent/log_query.py:207  `def get_trade(trade_id: str) -> Optional[dict]:`  - Return the ENTRY record for *trade_id*, or ``None`` if not found.
- agent.log_query:get_run  src/agent/log_query.py:146  `def get_run(run_id: str) -> Optional[dict]:`  - Return the run index record for *run_id*, or ``None`` if not found.
- agent.log_query:_scan_fusion_paths  src/agent/log_query.py:102  `def _scan_fusion_paths(`  - Locate fusion JSONL files without recursive scanning.
- agent.log_query:_iter_jsonl  src/agent/log_query.py:50  `def _iter_jsonl(path: Path) -> Iterator[dict]:`  - Stream JSONL records one at a time.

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


============================== PACKET C-0022 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0022 (tier C) - root agent.modes.ops_mode:_throughput_snapshot
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.modes.ops_mode] (authority: src/agent/modes/ops_mode.py module docstring)
  - OpsDoctor tools: ops.throughput_snapshot (scan logs/results for recent trade/run signals), ops.funnel_diagnose, ops.fail_reasons, ops.incident_pack (WRITE results/incidents/{ts}_{instrument}.json). Never places trades; never mutates production configs.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _throughput_snapshot -> _tail_jsonl -> _funnel_diagnose [i] -> _fail_reasons [i] -> _incident_pack [i] -> _now_slug
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.modes.ops_mode:_throughput_snapshot  (src/agent/modes/ops_mode.py:63-113)
   63| def _throughput_snapshot(instrument: str = "", n: int = 40) -> dict:
   64|     n = max(5, min(int(n or 40), 200))
   65|     inst = (instrument or "").upper()
   66|     candidates = [
   67|         _REPO / "logs" / "collector.jsonl",
   68|         _REPO / "logs" / "agent_audit.jsonl",
   69|         _REPO / "logs" / "agent_findings.jsonl",
   70|     ]
   71|     # results/** summary-ish json
   72|     results_hits: List[str] = []
   73|     results_root = _REPO / "results"
   74|     if results_root.exists():
   75|         for p in results_root.rglob("*.json"):
   76|             name = p.name.lower()
   77|             if inst and inst.lower() not in str(p).lower() and inst.lower() not in name:
   78|                 continue
   79|             if any(k in name for k in ("summary", "metric", "report", "checkpoint")):
   80|                 results_hits.append(str(p.relative_to(_REPO)).replace("\\", "/"))
   81|                 if len(results_hits) >= 15:
   82|                     break
   83| 
   84|     log_tails: Dict[str, Any] = {}
   85|     for path in candidates:
   86|         key = path.name
   87|         rows = _tail_jsonl(path, n)
   88|         if inst:
   89|             filtered = []
   90|             for r in rows:
   91|                 blob = json.dumps(r, default=str).upper()
   92|                 if inst in blob:
   93|                     filtered.append(r)
   94|             rows = filtered or rows[-min(5, len(rows)):]
   95|         log_tails[key] = {"count": len(rows), "sample": rows[-5:]}
   96| 
   97|     trade_like = 0
   98|     for rows in log_tails.values():
   99|         for r in rows.get("sample") or []:
  100|             blob = json.dumps(r, default=str).lower()
  101|             if "trade" in blob or "entry" in blob or "pnl" in blob:
  102|                 trade_like += 1
  103| 
  104|     return {
  105|         "status": "ok",
  106|         "instrument": inst or None,
  107|         "trade_like_signals": trade_like,
  108|         "results_artifacts": results_hits,
  109|         "logs": {k: {"count": v["count"]} for k, v in log_tails.items()},
  110|         "log_samples": log_tails,
  111|         "ops.complete": False,
  112|         "note": "Descriptive snapshot only — not an economic claim.",
  113|     }

### agent.modes.ops_mode:_tail_jsonl  (src/agent/modes/ops_mode.py:34-51)
   34| def _tail_jsonl(path: Path, n: int = 50) -> List[dict]:
   35|     if not path.exists() or not path.is_file():
   36|         return []
   37|     try:
   38|         lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
   39|     except OSError as exc:
   40|         logger.debug("tail %s: %s", path, exc)
   41|         return []
   42|     out: List[dict] = []
   43|     for line in lines[-n:]:
   44|         line = line.strip()
   45|         if not line:
   46|             continue
   47|         try:
   48|             out.append(json.loads(line))
   49|         except json.JSONDecodeError:
   50|             out.append({"raw": line[:500]})
   51|     return out

### agent.modes.ops_mode:_funnel_diagnose  (src/agent/modes/ops_mode.py:125-173)
  125| def _funnel_diagnose(instrument: str = "", run_dir: str = "") -> dict:
  126|     script = _REPO / "scripts" / "analysis" / "crt_funnel_diagnostic.py"
  127|     if not script.exists():
  128|         return {"status": "error", "error": f"missing script {script}", "ops.complete": False}
  129| 
  130|     rd = run_dir.strip()
  131|     if not rd and instrument:
  132|         # Best-effort: newest results/<INSTR>* directory
  133|         root = _REPO / "results"
  134|         if root.exists():
  135|             matches = sorted(
  136|                 [p for p in root.rglob("*") if p.is_dir() and instrument.upper() in p.name.upper()],
  137|                 key=lambda p: p.stat().st_mtime,
  138|                 reverse=True,
  139|             )
  140|             if matches:
  141|                 rd = str(matches[0])
  142| 
  143|     if not rd:
  144|         return {
  145|             "status": "ok",
  146|             "skipped": True,
  147|             "reason": "no run_dir — pass run_dir= or produce a backtest results folder first",
  148|             "instrument": instrument or None,
  149|             "hint": "python scripts/analysis/crt_funnel_diagnostic.py --run-dir <path>",
  150|         }
  151| 
  152|     cmd = [sys.executable, str(script), "--run-dir", rd]
  153|     try:
  154|         proc = subprocess.run(
  155|             cmd,
  156|             capture_output=True,
  157|             text=True,
  158|             timeout=120,
  159|             cwd=str(_REPO),
  160|         )
  161|     except subprocess.TimeoutExpired:
  162|         return {"status": "error", "error": "funnel diagnostic timed out (120s)", "run_dir": rd}
  163|     except OSError as exc:
  164|         return {"status": "error", "error": str(exc), "run_dir": rd}
  165| 
  166|     return {
  167|         "status": "ok" if proc.returncode == 0 else "error",
  168|         "returncode": proc.returncode,
  169|         "run_dir": rd,
  170|         "stdout_tail": (proc.stdout or "")[-2000:],
  171|         "stderr_tail": (proc.stderr or "")[-1000:],
  172|         "error": None if proc.returncode == 0 else (proc.stderr or proc.stdout or "non-zero exit")[-500:],
  173|     }

### agent.modes.ops_mode:_fail_reasons  (src/agent/modes/ops_mode.py:184-224)
  184| def _fail_reasons(instrument: str = "") -> dict:
  185|     gov = _REPO / "docs" / "governance"
  186|     artifacts: List[Path] = []
  187|     if gov.exists():
  188|         artifacts = sorted(
  189|             gov.glob("crt_fail_reason*.json"),
  190|             key=lambda p: p.stat().st_mtime,
  191|             reverse=True,
  192|         )
  193|     if not artifacts:
  194|         return {
  195|             "status": "ok",
  196|             "skipped": True,
  197|             "reason": "no crt_fail_reason*.json under docs/governance/",
  198|             "hint": "python scripts/analysis/crt_fail_reason_diagnostic.py",
  199|         }
  200|     path = artifacts[0]
  201|     try:
  202|         payload = json.loads(path.read_text(encoding="utf-8"))
  203|     except (OSError, json.JSONDecodeError) as exc:
  204|         return {"status": "error", "error": str(exc), "path": str(path)}
  205| 
  206|     # Keep payload bounded
  207|     summary: Any = payload
  208|     if isinstance(payload, dict):
  209|         summary = {
  210|             k: payload[k]
  211|             for k in list(payload.keys())[:20]
  212|         }
  213|         if "top fails" in str(payload).lower() or "top_fails" in payload:
  214|             summary["top_fails"] = payload.get("top_fails") or payload.get("top fails")
  215|     try:
  216|         path_s = str(path.relative_to(_REPO)).replace("\\", "/")
  217|     except ValueError:
  218|         path_s = str(path)
  219|     return {
  220|         "status": "ok",
  221|         "path": path_s,
  222|         "artifact": summary,
  223|         "instrument": instrument or None,
  224|     }

### agent.modes.ops_mode:_incident_pack  (src/agent/modes/ops_mode.py:237-285)
  237| def _incident_pack(instrument: str = "", notes: str = "", prior_json: str = "") -> dict:
  238|     prior: dict = {}
  239|     if prior_json:
  240|         try:
  241|             prior = json.loads(prior_json)
  242|         except json.JSONDecodeError:
  243|             prior = {"raw": prior_json[:2000]}
  244| 
  245|     inst = (instrument or prior.get("instrument") or "UNKNOWN").upper()
  246|     out_dir = _REPO / "results" / "incidents"
  247|     out_dir.mkdir(parents=True, exist_ok=True)
  248|     slug = _now_slug()
  249|     rel = f"results/incidents/{slug}_{inst}.json"
  250|     path = _REPO / Path(rel)
  251| 
  252|     pack = {
  253|         "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  254|         "product": "GrokAgenticAI",
  255|         "specialist": "OpsDoctor",
  256|         "instrument": inst,
  257|         "notes": notes or "",
  258|         "prior": prior,
  259|         "authority": "ops_diagnostic_only",
  260|         "disclaimer": "Not an economic promote claim; not a living finding.",
  261|     }
  262|     path.write_text(json.dumps(pack, indent=2, default=str), encoding="utf-8")
  263|     md_rel = str(Path(rel).with_suffix(".md")).replace("\\", "/")
  264|     md_path = _REPO / Path(md_rel)
  265|     md_path.write_text(
  266|         f"# Incident pack — {inst}\n\n"
  267|         f"- Product: GrokAgenticAI / OpsDoctor\n"
  268|         f"- Time: {pack['ts']}\n"
  269|         f"- Authority: diagnostic only\n\n"
  270|         f"## Notes\n{notes or '_none_'}\n\n"
  271|         f"## Prior metrics (JSON)\n```json\n{json.dumps(prior, indent=2, default=str)[:8000]}\n```\n",
  272|         encoding="utf-8",
  273|     )
  274|     try:
  275|         path_out = str(path.relative_to(_REPO)).replace("\\", "/")
  276|     except ValueError:
  277|         path_out = rel
  278|     return {
  279|         "status": "ok",
  280|         "incident_pack": True,
  281|         "incident_path": path_out,
  282|         "markdown_path": md_rel,
  283|         "ops.complete": True,
  284|         "instrument": inst,
  285|     }
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
TRIVIAL (omitted, <= 4 lines): _now_slug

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


============================== PACKET C-0025 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0025 (tier C) - root agent.plan_compiler:Plan.filter
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.plan_compiler] (authority: agent-reference.md 5, 5.5)
  - PlanCompiler.build(intent_key) is a pure PLAN_REGISTRY lookup returning an ordered Plan; an unknown intent_key returns an ask_user Plan. Every registered intent has >= 1 step.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Plan.filter -> PlanCompiler.build [i] -> PlanCompiler.filter [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### agent.plan_compiler:Plan.filter  (src/agent/plan_compiler.py:29-34)
   29|     def filter(self, skip: set) -> "Plan":
   30|         """Return a new Plan with steps whose tool name is not in skip."""
   31|         return Plan(
   32|             intent_key=self.intent_key,
   33|             steps=[s for s in self.steps if s.tool not in skip],
   34|         )

### agent.plan_compiler:PlanCompiler.build  (src/agent/plan_compiler.py:155-170)
  155|     def build(intent_key: str) -> Plan:
  156|         """
  157|         Return a deterministic Plan for the given intent_key.
  158|         Returns a plan with intent_key='ask_user' and empty steps if unknown.
  159|         Steps are fresh copies — default_args cannot leak between calls.
  160|         """
  161|         steps = PLAN_REGISTRY.get(intent_key)
  162|         if steps is None:
  163|             return _ASK_PLAN
  164|         return Plan(
  165|             intent_key=intent_key,
  166|             steps=[ToolStep(
  167|                 tool=s.tool,
  168|                 default_args={k: v for k, v in s.default_args.items()},
  169|             ) for s in steps],
  170|         )
TRIVIAL (omitted, <= 4 lines): PlanCompiler.filter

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


============================== PACKET C-0026 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0026 (tier C) - root agent.state:_new_session_id
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.state] (authority: src/agent/state.py module docstring (agent-reference.md 7 says the opposite: in-memory only - code wins per agent-memory.md))
  - AgentState holds conversation memory, tool-call log and pending confirmations; persisted to logs/agent_sessions/<session_id>.json after every turn.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _new_session_id -> AgentState.confirmed [i] -> AgentState.save [i] -> AgentState._to_dict -> AgentState.load [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.state:AgentState.confirmed  (src/agent/state.py:46-51)
   46|     def confirmed(self, tool_name: str) -> bool:
   47|         """True if this tool was confirmed in the current turn."""
   48|         return any(
   49|             c.get("tool") == tool_name and c.get("confirmed")
   50|             for c in self.pending_confirmations
   51|         )

### agent.state:AgentState._to_dict  (src/agent/state.py:74-93)
   74|     def _to_dict(self) -> dict:
   75|         return {
   76|             "session_id": self.session_id,
   77|             "mode": self.mode,
   78|             "intent_key": self.intent_key,
   79|             "plan_id": self.plan_id,
   80|             "messages": self.messages,
   81|             "tool_calls": [
   82|                 {
   83|                     "tool": tc.tool,
   84|                     "args": tc.args,
   85|                     "outcome": tc.outcome,
   86|                     "latency_ms": tc.latency_ms,
   87|                     "error": tc.error,
   88|                 }
   89|                 for tc in self.tool_calls
   90|             ],
   91|             "pending_confirmations": self.pending_confirmations,
   92|             "mode_context": self.mode_context,
   93|         }

### agent.state:AgentState.load  (src/agent/state.py:60-72)
   60|     def load(cls, session_id: str, session_dir: str = "logs/agent_sessions") -> "AgentState":
   61|         path = Path(session_dir) / f"{session_id}.json"
   62|         with open(path) as f:
   63|             data = json.load(f)
   64|         state = cls(session_id=data["session_id"])
   65|         state.mode = data.get("mode")
   66|         state.intent_key = data.get("intent_key")
   67|         state.plan_id = data.get("plan_id")
   68|         state.messages = data.get("messages", [])
   69|         state.tool_calls = [ToolCall(**tc) for tc in data.get("tool_calls", [])]
   70|         state.pending_confirmations = data.get("pending_confirmations", [])
   71|         state.mode_context = data.get("mode_context", {})
   72|         return state
TRIVIAL (omitted, <= 4 lines): _new_session_id, AgentState.save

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


============================== PACKET C-0027 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0027 (tier C) - root agent.tool_registry:get_tool
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.tool_registry] (authority: src/agent/tool_registry.py module docstring; agent-reference.md 3, 11)
  - REGISTRY is the global dict name -> ToolSpec; @register_tool registers a handler; get_tool(name) resolves it; get_schema_text() renders TOOL_SCHEMA for LLM prompts.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_tool -> get_schema_text [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.tool_registry:get_schema_text  (src/agent/tool_registry.py:63-76)
   63| def get_schema_text(mode: Optional[str] = None) -> str:
   64|     """
   65|     Generate tool schema text for injection into LLM prompts.
   66|     If mode given, only include tools relevant to that mode.
   67|     """
   68|     lines = []
   69|     for spec in REGISTRY.values():
   70|         args = ", ".join(
   71|             f"{k}:{v.get('type', 'any')}{'*' if v.get('required') else ''}"
   72|             for k, v in spec.args_schema.items()
   73|         )
   74|         write_tag = " [WRITE — requires confirm]" if spec.write else ""
   75|         lines.append(f"- {spec.name}({args}){write_tag}: {spec.description}")
   76|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): get_tool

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


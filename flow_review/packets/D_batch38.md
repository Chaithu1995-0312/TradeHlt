EPIC-86 TIER D batch 38 (wave D1): 6 flows, ~1268 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0338 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0338 (tier D) - root scripts.groq_bridge.ingest_response:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _print_session_list -> _load_registry -> _get_session -> _update_session -> _save_registry -> _update_trace_row -> _apply_config_changes
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.groq_bridge.ingest_response:main  (scripts/groq_bridge/ingest_response.py:335-542)
  335| def main() -> None:
  336|     parser = argparse.ArgumentParser(
  337|         description="Ingest Groq response and manage retrospective sessions."
  338|     )
  339|     parser.add_argument("--session", help="Session ID (RETRO_...)")
  340|     parser.add_argument("--response-file", help="Path to file containing Groq's JSON response")
  341|     parser.add_argument("--list-sessions", action="store_true", help="List all sessions")
  342|     parser.add_argument("--show", action="store_true", help="Show insights for a session")
  343|     parser.add_argument(
  344|         "--record-score",
  345|         type=float,
  346|         metavar="SCORE",
  347|         help="Record post-backtest validation score (e.g. 0.612)",
  348|     )
  349|     parser.add_argument(
  350|         "--apply-config",
  351|         action="store_true",
  352|         help="Apply config changes from session insights to production JSON",
  353|     )
  354|     parser.add_argument(
  355|         "--apply-to-training",
  356|         action="store_true",
  357|         help=(
  358|             "Treat the response as LLM hypertuning suggestions and forward "
  359|             "them to scripts/groq_bridge/apply_llm_suggestions.py. "
  360|             "The response must include hyperparameter keys matching the "
  361|             "target model (gaussian/zone/rr)."
  362|         ),
  363|     )
  364|     parser.add_argument(
  365|         "--target-model",
  366|         choices=("gaussian", "zone", "rr"),
  367|         default=None,
  368|         help="Target model for --apply-to-training (default: gaussian).",
  369|     )
  370|     parser.add_argument(
  371|         "--opportunities",
  372|         default=None,
  373|         help="Path to opportunity log forwarded to apply_llm_suggestions.py "
  374|              "(required when --apply-to-training is set).",
  375|     )
  376|     parser.add_argument(
  377|         "--version",
  378|         default=None,
  379|         help="Model version label forwarded to apply_llm_suggestions.py.",
  380|     )
  381|     parser.add_argument(
  382|         "--groq-model",
  383|         default="llama-3.3-70b-versatile",
  384|         help="Groq model name for logging (default: llama-3.3-70b-versatile)",
  385|     )
  386|     args = parser.parse_args()
  387| 
  388|     _LOGS_BRIDGE.mkdir(parents=True, exist_ok=True)
  389| 
  390|     if args.list_sessions:
  391|         _print_session_list(_load_registry())
  392|         return
  393| 
  394|     if not args.session:
  395|         parser.error("--session is required (unless using --list-sessions)")
  396| 
  397|     session_id = args.session
  398|     session = _get_session(session_id)
  399|     if session is None:
  400|         print(f"ERROR: session '{session_id}' not found in registry.", file=sys.stderr)
  401|         print("Run --list-sessions to see available sessions.", file=sys.stderr)
  402|         sys.exit(1)
  403| 
  404|     # Show existing insights
  405|     if args.show:
  406|         if not _INSIGHTS_FILE.exists():
  407|             print("No insights file found yet.")
  408|             return
  409|         with open(_INSIGHTS_FILE, encoding="utf-8") as f:
  410|             for line in f:
  411|                 obj = json.loads(line.strip())
  412|                 if obj.get("session_id") == session_id:
  413|                     print(json.dumps(obj, indent=2))
  414|                     return
  415|         print(f"No insights found for session {session_id}")
  416|         return
  417| 
  418|     # Record score
  419|     if args.record_score is not None:
  420|         score_after = args.record_score
  421|         baseline = session.get("baseline_score") or session.get("avg_score_before")
  422|         roi_delta = round(score_after - baseline, 4) if baseline else None
  423|         status = "VALIDATED" if (roi_delta is not None and roi_delta > 0) else "REJECTED"
  424|         updates = {"score_after": score_after, "roi_delta": roi_delta, "status": status}
  425|         _update_session(session_id, updates)
  426|         _update_trace_row(session_id, updates)
  427|         icon = "OK" if status == "VALIDATED" else "FAIL"
  428|         print(f"[{icon}] Session {session_id}: score_after={score_after:.4f} "
  429|               f"roi_delta={roi_delta:+.4f} -> status={status}")
  430|         return
  431| 
  432|     # Apply config changes
  433|     if args.apply_config:
  434|         if not _INSIGHTS_FILE.exists():
  435|             print("ERROR: no insights file. Ingest a response first.", file=sys.stderr)
  436|             sys.exit(1)
  437|         insight = None
  438|         with open(_INSIGHTS_FILE, encoding="utf-8") as f:
  439|             for line in f:
  440|                 obj = json.loads(line.strip())
  441|                 if obj.get("session_id") == session_id:
  442|                     insight = obj
  443|         if insight is None:
  444|             print(f"ERROR: no insights for session {session_id}.", file=sys.stderr)
  445|             sys.exit(1)
  446|         changes = insight.get("config_changes", [])
  447|         if not changes:
  448|             print("No config_changes in this session's insights.")
  449|             return
  450|         print(f"Applying {len(changes)} config changes from session {session_id}...")
  451|         _apply_config_changes(changes, session_id)
  452|         _update_session(session_id, {
  453|             "insights_applied": True,
  454|             "status": "INSIGHTS_APPLIED",
  455|             "config_version_after": f"v1_multi_2026_03_retro_{session_id}",
  456|         })
  457|         _update_trace_row(session_id, {"status": "INSIGHTS_APPLIED"})
  458|         print(f"\nSession status: INSIGHTS_APPLIED")
  459|         print(f"Next: re-run backtest, then:")
  460|         print(f"  python scripts/groq_bridge/ingest_response.py "
  461|               f"--session {session_id} --record-score <new_score>")
  462|         return
  463| 
  464|     # Ingest response
  465|     if not args.response_file:
  466|         parser.error("--response-file is required to ingest a response")
  467| 
  468|     response_path = Path(args.response_file)
  469|     if not response_path.exists():
  470|         print(f"ERROR: response file not found: {response_path}", file=sys.stderr)
  471|         sys.exit(1)
  472| 
  473|     raw = response_path.read_text(encoding="utf-8")
  474|     print(f"Parsing Groq response from: {response_path}")
  475| 
  476|     try:
  477|         parsed = _extract_json(raw)
  478|     except ValueError as e:
  479|         print(f"ERROR: {e}", file=sys.stderr)
  480|         sys.exit(1)
  481| 
  482|     # ── Hypertuning branch — forward to apply_llm_suggestions.py ─────────────
  483|     if args.apply_to_training:
  484|         target = args.target_model or "gaussian"
  485|         if not args.opportunities:
  486|             print(
  487|                 "ERROR: --apply-to-training requires --opportunities <path>.",
  488|                 file=sys.stderr,
  489|             )
  490|             sys.exit(2)
  491|         applier = (
  492|             _REPO_ROOT / "scripts" / "groq_bridge" / "apply_llm_suggestions.py"
  493|         )
  494|         version_label = args.version or f"llm_{target}_{session_id}"
  495|         cmd = [
  496|             sys.executable, str(applier),
  497|             "--target-model", target,
  498|             "--suggestions-file", str(response_path),
  499|             "--opportunities", args.opportunities,
  500|             "--version", version_label,
  501|         ]
  502|         print("Forwarding to apply_llm_suggestions.py:", " ".join(cmd))
  503|         rc = subprocess.call(cmd, cwd=_REPO_ROOT)
  504|         _update_session(session_id, {
  505|             "status": "TRAINING_TRIGGERED" if rc == 0 else "TRAINING_FAILED",
  506|             "target_model": target,
  507|             "version_label": version_label,
  508|         })
  509|         sys.exit(rc)
  510| 
  511|     missing = _validate_response(parsed)
  512|     if missing:
  513|         print(f"WARNING: response is missing keys: {missing}")
  514|         print("Proceeding with partial insights.")
  515| 
  516|     changes = parsed.get("config_changes", [])
  517|     top_engine = parsed.get("top_engine_signal", {})
  518|     insights_summary = (
  519|         f"top_engine={top_engine.get('engine','?')} "
  520|         f"fusion_min={parsed.get('recommended_fusion_min','?')} "
  521|         f"changes={len(changes)}"
  522|     )
  523| 
  524|     saved_response = _LOGS_BRIDGE / f"response_{session_id}.txt"
  525|     saved_response.write_text(raw, encoding="utf-8")
  526| 
  527|     _append_insight(session_id, parsed, session, args.groq_model)
  528| 
  529|     _update_session(session_id, {
  530|         "status": "RESPONSE_RECEIVED",
  531|         "response_file": str(saved_response),
  532|         "groq_model": args.groq_model,
  533|         "insights_summary": insights_summary,
  534|     })
  535| 
  536|     _update_trace_row(session_id, {"status": "RESPONSE_RECEIVED"})
  537| 
  538|     print(f"\nSession {session_id} -> RESPONSE_RECEIVED")
  539|     print(f"Response saved: {saved_response}")
  540|     print(f"Insights logged: {_INSIGHTS_FILE}")
  541| 
  542|     _print_action_items(parsed, session)

### scripts.groq_bridge.ingest_response:_print_session_list  (scripts/groq_bridge/ingest_response.py:313-328)
  313| def _print_session_list(records: list[dict]) -> None:
  314|     if not records:
  315|         print("No sessions registered yet.")
  316|         return
  317|     print(f"\n{'Session ID':<45} {'Date':<12} {'Instr':<8} {'Trades':<7} {'Status':<20} {'ROI Delta'}")
  318|     print("-" * 110)
  319|     for r in records:
  320|         sid = r.get("session_id", "")[:44]
  321|         ts = r.get("ts", "")[:10]
  322|         instr = r.get("instrument", "?")[:7]
  323|         n = r.get("trades_analyzed", "?")
  324|         status = r.get("status", "?")[:19]
  325|         delta = r.get("roi_delta")
  326|         delta_str = f"+{delta:.3f}" if delta and delta > 0 else (f"{delta:.3f}" if delta else "-")
  327|         print(f"{sid:<45} {ts:<12} {instr:<8} {str(n):<7} {status:<20} {delta_str}")
  328|     print()

### scripts.groq_bridge.ingest_response:_load_registry  (scripts/groq_bridge/ingest_response.py:60-72)
   60| def _load_registry() -> list[dict]:
   61|     if not _REGISTRY_FILE.exists():
   62|         return []
   63|     records = []
   64|     with open(_REGISTRY_FILE, encoding="utf-8") as f:
   65|         for line in f:
   66|             line = line.strip()
   67|             if line:
   68|                 try:
   69|                     records.append(json.loads(line))
   70|                 except json.JSONDecodeError:
   71|                     pass
   72|     return records

### scripts.groq_bridge.ingest_response:_update_session  (scripts/groq_bridge/ingest_response.py:89-99)
   89| def _update_session(session_id: str, updates: dict) -> bool:
   90|     records = _load_registry()
   91|     found = False
   92|     for r in records:
   93|         if r.get("session_id") == session_id:
   94|             r.update(updates)
   95|             found = True
   96|             break
   97|     if found:
   98|         _save_registry(records)
   99|     return found

### scripts.groq_bridge.ingest_response:_update_trace_row  (scripts/groq_bridge/ingest_response.py:172-188)
  172| def _update_trace_row(session_id: str, updates: dict) -> None:
  173|     if not _TRACE_INDEX.exists():
  174|         return
  175|     lines = _TRACE_INDEX.read_text(encoding="utf-8").splitlines(keepends=True)
  176|     new_lines = []
  177|     for line in lines:
  178|         if session_id in line:
  179|             status = updates.get("status", "UPDATED")
  180|             score_after = updates.get("score_after")
  181|             roi_delta = updates.get("roi_delta")
  182|             line = re.sub(
  183|                 r"\|\s*\w+\s*\|?\s*$",
  184|                 f"| {score_after or '-'} | {f'+{roi_delta:.3f}' if roi_delta and roi_delta > 0 else (f'{roi_delta:.3f}' if roi_delta else '-')} | {status} |\n",
  185|                 line,
  186|             )
  187|         new_lines.append(line)
  188|     _TRACE_INDEX.write_text("".join(new_lines), encoding="utf-8")

### scripts.groq_bridge.ingest_response:_apply_config_changes  (scripts/groq_bridge/ingest_response.py:195-257)
  195| def _apply_config_changes(config_changes: list[dict], session_id: str) -> None:
  196|     if not _PROD_CONFIG.exists():
  197|         print(f"  ERROR: production config not found at {_PROD_CONFIG}")
  198|         return
  199| 
  200|     cfg = json.loads(_PROD_CONFIG.read_text(encoding="utf-8"))
  201| 
  202|     applied = []
  203|     skipped = []
  204|     for change in config_changes:
  205|         param = change.get("param", "")
  206|         to_val = change.get("to")
  207|         rationale = change.get("rationale", "")
  208| 
  209|         found = False
  210|         for section_key, section in cfg.items():
  211|             if isinstance(section, dict) and param in section:
  212|                 old_val = section[param]
  213|                 section[param] = to_val
  214|                 applied.append((section_key, param, old_val, to_val, rationale))
  215|                 found = True
  216|                 break
  217| 
  218|         if not found:
  219|             skipped.append(param)
  220| 
  221|     if not applied:
  222|         print("  No config changes could be applied (params not found in any section).")
  223|         print(f"  Skipped params: {skipped}")
  224|         return
  225| 
  226|     # Archive current config before modifying
  227|     archive_name = _PROD_CONFIG.stem + f"_retro_{session_id}" + _PROD_CONFIG.suffix
  228|     archive_path = _PROD_CONFIG.parent / archive_name
  229|     archive_path.write_text(_PROD_CONFIG.read_text(encoding="utf-8"), encoding="utf-8")
  230|     print(f"  Config archived: {archive_path.name}")
  231| 
  232|     _PROD_CONFIG.write_text(
  233|         json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
  234|     )
  235| 
  236|     for section_key, param, old_val, to_val, rationale in applied:
  237|         print(f"  APPLIED [{section_key}] {param}: {old_val} -> {to_val}")
  238|         if rationale:
  239|             print(f"    Rationale: {rationale}")
  240| 
  241|     if skipped:
  242|         print(f"  SKIPPED (not found in config): {', '.join(skipped)}")
  243| 
  244|     if _HASH_SCRIPT.exists():
  245|         print("  Recomputing config hash...")
  246|         result = subprocess.run(
  247|             [sys.executable, str(_HASH_SCRIPT)],
  248|             capture_output=True,
  249|             text=True,
  250|             cwd=_REPO_ROOT,
  251|         )
  252|         if result.returncode == 0:
  253|             print("  Hash recomputed OK")
  254|         else:
  255|             print(f"  WARNING: hash recomputation failed:\n{result.stderr[:300]}")
  256|     else:
  257|         print(f"  Run manually: python {_HASH_SCRIPT}")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.groq_bridge.ingest_response:_extract_json  scripts/groq_bridge/ingest_response.py:116  `def _extract_json(raw: str) -> dict:`  - Extract JSON from Groq response -- handles markdown code fences.
- scripts.groq_bridge.ingest_response:_validate_response  scripts/groq_bridge/ingest_response.py:144  `def _validate_response(parsed: dict) -> list[str]:`
- scripts.groq_bridge.ingest_response:_append_insight  scripts/groq_bridge/ingest_response.py:152  `def _append_insight(session_id: str, parsed: dict, session: dict, groq_model: str) -> None:`
- scripts.groq_bridge.ingest_response:_print_action_items  scripts/groq_bridge/ingest_response.py:264  `def _print_action_items(parsed: dict, session: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): _get_session, _save_registry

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


============================== PACKET D-0341 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0341 (tier D) - root scripts.groq_bridge.prepare_retrospective:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _build_target_model_prompt -> _fmt_corr_pairs -> _make_session_id -> _register_session -> _load_summary_json -> _is_trades_csv -> _load_trades_csv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.groq_bridge.prepare_retrospective:main  (scripts/groq_bridge/prepare_retrospective.py:615-839)
  615| def main() -> None:
  616|     parser = argparse.ArgumentParser(
  617|         description="Prepare a Groq retrospective prompt from backtest output files."
  618|     )
  619|     parser.add_argument(
  620|         "--source",
  621|         default=None,
  622|         help=(
  623|             "Path to source file. Best choice: results/<run>/EURUSD_trades.csv. "
  624|             "Also accepts: EURUSD_summary.json, EURUSD_events.jsonl, results.csv. "
  625|             "Mutually exclusive with --compressed-summary."
  626|         ),
  627|     )
  628|     parser.add_argument(
  629|         "--compressed-summary",
  630|         default=None,
  631|         help=(
  632|             "Path to a pre-computed summary JSON produced by "
  633|             "scripts/analysis/compress_logs_for_llm.py. When set, the prompt "
  634|             "is built directly from the summary."
  635|         ),
  636|     )
  637|     parser.add_argument(
  638|         "--target-model",
  639|         default=None,
  640|         choices=("gaussian", "zone", "rr"),
  641|         help=(
  642|             "When --compressed-summary is set, ask the LLM for hyperparameters "
  643|             "for this specific model. Drives the prompt template."
  644|         ),
  645|     )
  646|     parser.add_argument(
  647|         "--output",
  648|         default=None,
  649|         help="Optional explicit output path for the prompt. Defaults to "
  650|              "logs/groq_bridge/pending_{session_id}.txt",
  651|     )
  652|     parser.add_argument(
  653|         "--summary",
  654|         default=None,
  655|         help="Optional: path to EURUSD_summary.json to enrich the prompt with aggregate stats.",
  656|     )
  657|     parser.add_argument(
  658|         "--last-n",
  659|         type=int,
  660|         default=200,
  661|         help="Max number of recent trades/rows to analyze (default: 200)",
  662|     )
  663|     parser.add_argument(
  664|         "--instrument",
  665|         default="UNKNOWN",
  666|         help="Instrument label for session ID (default: UNKNOWN)",
  667|     )
  668|     parser.add_argument(
  669|         "--dry-run",
  670|         action="store_true",
  671|         help="Print prompt preview without writing files or registering session",
  672|     )
  673|     args = parser.parse_args()
  674| 
  675|     if args.compressed_summary and args.source:
  676|         print("ERROR: --compressed-summary is mutually exclusive with --source",
  677|               file=sys.stderr)
  678|         sys.exit(2)
  679|     if not args.compressed_summary and not args.source:
  680|         print("ERROR: provide either --compressed-summary or --source",
  681|               file=sys.stderr)
  682|         sys.exit(2)
  683| 
  684|     # ── Compressed-summary branch: skips raw log parsing entirely ─────────────
  685|     if args.compressed_summary:
  686|         cs_path = Path(args.compressed_summary)
  687|         if not cs_path.is_absolute():
  688|             cs_path = _REPO_ROOT / cs_path
  689|         if not cs_path.exists():
  690|             print(f"ERROR: compressed summary not found: {cs_path}", file=sys.stderr)
  691|             sys.exit(1)
  692|         compressed = json.loads(cs_path.read_text(encoding="utf-8"))
  693|         prompt = _build_target_model_prompt(
  694|             compressed, args.target_model or "gaussian", args.instrument,
  695|         )
  696|         n_items = compressed.get("summary", {}).get("n_total", 0)
  697|         mode = f"hypertune:{args.target_model or 'gaussian'}"
  698|         stats = {"mode": mode, "total": n_items,
  699|                  "win_rate": 0.0, "expectancy": 0.0}
  700| 
  701|         prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
  702|         if args.dry_run:
  703|             print(f"\n===== DRY RUN ({mode}, {n_items} records) =====")
  704|             print(prompt[:1000])
  705|             print(f"...\n[dry-run: {len(prompt)} chars total]")
  706|             return
  707| 
  708|         session_id = _make_session_id(args.instrument, n_items)
  709|         if args.output:
  710|             prompt_file = Path(args.output)
  711|             if not prompt_file.is_absolute():
  712|                 prompt_file = _REPO_ROOT / prompt_file
  713|             prompt_file.parent.mkdir(parents=True, exist_ok=True)
  714|         else:
  715|             _LOGS_BRIDGE.mkdir(parents=True, exist_ok=True)
  716|             prompt_file = _LOGS_BRIDGE / f"pending_{session_id}.txt"
  717|         prompt_file.write_text(prompt, encoding="utf-8")
  718| 
  719|         _register_session(session_id, args.instrument, n_items, prompt_file,
  720|                           prompt_hash, stats)
  721|         print(f"\nSESSION ID : {session_id}\n  Mode     : {mode}\n  Prompt   : {prompt_file}")
  722|         return
  723| 
  724|     source_path = Path(args.source)
  725|     if not source_path.is_absolute():
  726|         source_path = _REPO_ROOT / source_path
  727| 
  728|     if not source_path.exists():
  729|         print(f"ERROR: source file not found: {source_path}", file=sys.stderr)
  730|         print("\nTip: Pass the trades CSV from your latest run, e.g.:", file=sys.stderr)
  731|         print("  --source results/run_20260507_012430_EURUSD/EURUSD_trades.csv", file=sys.stderr)
  732|         sys.exit(1)
  733| 
  734|     # Load optional summary JSON
  735|     summary = None
  736|     if args.summary:
  737|         summary_path = Path(args.summary)
  738|         if not summary_path.is_absolute():
  739|             summary_path = _REPO_ROOT / summary_path
  740|         if summary_path.exists():
  741|             summary = _load_summary_json(summary_path)
  742|             print(f"Loaded summary: {summary_path}")
  743|         else:
  744|             print(f"WARNING: summary file not found: {summary_path}", file=sys.stderr)
  745| 
  746|     # Auto-detect format and load
  747|     suffix = source_path.suffix.lower()
  748|     print(f"Loading from: {source_path}")
  749| 
  750|     if suffix == ".csv" and _is_trades_csv(source_path):
  751|         rows = _load_trades_csv(source_path, args.last_n)
  752|         source_label = f"{source_path.name} (last {len(rows)} trades — EURUSD_trades format)"
  753|         stats = _compute_trades_stats(rows, summary)
  754|         prompt = _build_trades_prompt(stats, args.instrument, source_label)
  755|         mode = "trades"
  756| 
  757|     elif suffix == ".csv":
  758|         rows = _load_legacy_csv(source_path, args.last_n)
  759|         source_label = f"{source_path.name} (last {len(rows)} signals — legacy results.csv)"
  760|         stats = _compute_legacy_stats(rows)
  761|         prompt = _build_legacy_prompt(stats, args.instrument, source_label)
  762|         mode = "legacy"
  763| 
  764|     elif suffix == ".jsonl":
  765|         rows = _load_events_jsonl(source_path, args.last_n)
  766|         source_label = f"{source_path.name} (last {len(rows)} events)"
  767|         # Reuse legacy stats as best-effort for events
  768|         stats = {"mode": "events", "total": len(rows), "win_rate": 0.0, "expectancy": 0.0}
  769|         prompt = (
  770|             f"You are a trading analyst. Analyze these {len(rows)} raw backtest events "
  771|             f"from {source_label} for the {args.instrument} instrument.\n\n"
  772|             + "\n".join(json.dumps(r) for r in rows[:30])
  773|             + "\n\n[Respond in the standard JSON format with config_changes, trap_pattern, etc.]"
  774|         )
  775|         mode = "events"
  776| 
  777|     elif suffix == ".json":
  778|         summary = _load_summary_json(source_path)
  779|         rows = []
  780|         source_label = f"{source_path.name} (summary only)"
  781|         stats = {
  782|             "mode": "summary_only",
  783|             "total": summary.get("approved_trades", 0),
  784|             "win_rate": summary.get("win_rate", 0.0),
  785|             "expectancy": summary.get("avg_rr_net", 0.0),
  786|             "wins": summary.get("wins", 0),
  787|             "losses": summary.get("losses", 0),
  788|             "total_pnl": summary.get("total_pnl_rr_net", 0.0),
  789|             "avg_win_rr": 0.0, "avg_loss_rr": 0.0,
  790|             "max_win": 0.0, "max_loss": 0.0,
  791|             "feature_delta": {}, "session_wins": {}, "session_losses": {},
  792|             "dir_wins": {}, "dir_losses": {},
  793|             "exit_reasons": {}, "avg_duration_wins": 0, "avg_duration_losses": 0,
  794|             "risk_score_wins": 0.0, "risk_score_losses": 0.0,
  795|             "top_wins": [], "top_losses": [], "summary": summary,
  796|         }
  797|         prompt = _build_trades_prompt(stats, args.instrument, source_label)
  798|         mode = "summary"
  799|     else:
  800|         print(f"ERROR: unsupported file type: {suffix}", file=sys.stderr)
  801|         sys.exit(1)
  802| 
  803|     if not rows and mode not in ("summary", "summary_only"):
  804|         print("ERROR: no usable rows found in source file.", file=sys.stderr)
  805|         sys.exit(1)
  806| 
  807|     n_items = len(rows) if rows else stats.get("total", 0)
  808|     prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
  809| 
  810|     if args.dry_run:
  811|         print(f"\n===== DRY RUN ({mode} mode, {n_items} records) =====")
  812|         print(prompt[:1000])
  813|         print(f"...\n[dry-run: {len(prompt)} chars total, no files written]")
  814|         return
  815| 
  816|     session_id  = _make_session_id(args.instrument, n_items)
  817|     _LOGS_BRIDGE.mkdir(parents=True, exist_ok=True)
  818|     prompt_file = _LOGS_BRIDGE / f"pending_{session_id}.txt"
  819|     prompt_file.write_text(prompt, encoding="utf-8")
  820| 
  821|     _register_session(session_id, args.instrument, n_items, prompt_file, prompt_hash, stats)
  822|     _update_trace_index(session_id, args.instrument, n_items, stats)
  823| 
  824|     print(f"\n{'='*65}")
  825|     print(f"  SESSION ID  : {session_id}")
  826|     print(f"  Mode        : {mode}  ({n_items} records)")
  827|     if mode == "trades":
  828|         print(f"  Win rate    : {stats['win_rate']:.1%}  "
  829|               f"Expectancy: {stats['expectancy']:+.4f}R")
  830|     print(f"  Prompt file : {prompt_file}")
  831|     print(f"  Registry    : {_REGISTRY_FILE}")
  832|     print(f"{'='*65}")
  833|     print("\nNEXT STEPS:")
  834|     print(f"  1. Open and copy: {prompt_file}")
  835|     print("  2. Paste into Groq at https://console.groq.com/playground")
  836|     print("  3. Copy Groq's JSON response into a text file, then run:")
  837|     print(f"     python scripts/groq_bridge/ingest_response.py ^")
  838|     print(f"       --session {session_id} ^")
  839|     print(f"       --response-file <path_to_response.txt>")

### scripts.groq_bridge.prepare_retrospective:_build_target_model_prompt  (scripts/groq_bridge/prepare_retrospective.py:79-135)
   79| def _build_target_model_prompt(compressed: dict, target: str, instrument: str) -> str:
   80|     """Build an LLM prompt requesting hyperparameters for a specific model.
   81| 
   82|     Schema of `compressed`: {summary, data, anomalies} (output of
   83|     scripts/analysis/compress_logs_for_llm.py).
   84|     """
   85|     summary = compressed.get("summary", {})
   86|     data = compressed.get("data", {})
   87|     n_total = summary.get("n_total", 0)
   88|     counts_outcome = summary.get("counts_outcome", {})
   89|     top_pos = data.get("top_positive_corr", [])
   90|     top_neg = data.get("top_negative_corr", [])
   91|     delta = data.get("top_tp_minus_sl_delta", [])
   92| 
   93|     common_header = (
   94|         f"[SYSTEM] You are the Tradelatest hypertuning agent. Output ONLY a "
   95|         f"single JSON object — no prose. Be deterministic.\n\n"
   96|         f"[DATA SOURCE] compressed opportunity summary for {instrument}\n"
   97|         f"records={n_total}  outcomes={counts_outcome}  "
   98|         f"rr_mean={summary.get('rr_mean')}  rr_std={summary.get('rr_std')}\n\n"
   99|         f"[TOP FEATURE CORRELATIONS WITH RR]\n"
  100|         f"positive: {_fmt_corr_pairs(top_pos)}\n"
  101|         f"negative: {_fmt_corr_pairs(top_neg)}\n"
  102|         f"tp_minus_sl_delta: {_fmt_corr_pairs(delta)}\n\n"
  103|     )
  104| 
  105|     if target == "gaussian":
  106|         return common_header + (
  107|             "[TASK] Suggest hyperparameters for the GaussianNB retraining pass.\n"
  108|             "[OUTPUT FORMAT]\n"
  109|             "{\n"
  110|             "  \"feature_subset\": [<canonical feature names to keep>],\n"
  111|             "  \"class_weights\": [<float per class — length must equal n_classes>],\n"
  112|             "  \"rr_buckets\":    [<ascending rr upper-bound edges>]\n"
  113|             "}"
  114|         )
  115|     if target == "zone":
  116|         return common_header + (
  117|             "[TASK] Suggest clustering hyperparameters for zone discovery.\n"
  118|             "[OUTPUT FORMAT]\n"
  119|             "{\n"
  120|             "  \"n_clusters\":      <int>,\n"
  121|             "  \"min_samples\":     <int>,\n"
  122|             "  \"feature_weights\": [<float per feature in CANONICAL_FEATURE_ORDER>]\n"
  123|             "}"
  124|         )
  125|     if target == "rr":
  126|         return common_header + (
  127|             "[TASK] Suggest hyperparameters for the RR fusion model.\n"
  128|             "[OUTPUT FORMAT]\n"
  129|             "{\n"
  130|             "  \"ridge_alpha\":                  <float>,\n"
  131|             "  \"confidence_bypass_threshold\":  <float>,\n"
  132|             "  \"drift_threshold\":              <float>\n"
  133|             "}"
  134|         )
  135|     raise ValueError(f"Unknown target_model: {target}")

### scripts.groq_bridge.prepare_retrospective:_register_session  (scripts/groq_bridge/prepare_retrospective.py:560-585)
  560| def _register_session(
  561|     session_id: str, instrument: str, n_trades: int,
  562|     prompt_file: Path, prompt_hash: str, stats: dict,
  563| ) -> None:
  564|     _LOGS_BRIDGE.mkdir(parents=True, exist_ok=True)
  565|     win_rate = stats.get("win_rate", stats.get("accept_rate", 0.0))
  566|     record = {
  567|         "session_id": session_id,
  568|         "ts": datetime.now(timezone.utc).isoformat(),
  569|         "instrument": instrument,
  570|         "trades_analyzed": n_trades,
  571|         "win_rate_before": round(win_rate, 4),
  572|         "expectancy_before": round(stats.get("expectancy", 0.0), 4),
  573|         "baseline_score": None,
  574|         "prompt_hash": prompt_hash,
  575|         "prompt_file": str(prompt_file),
  576|         "response_file": None,
  577|         "insights_applied": False,
  578|         "config_version_before": "v1_multi_2026_03",
  579|         "config_version_after": None,
  580|         "score_after": None,
  581|         "roi_delta": None,
  582|         "status": "PENDING_RESPONSE",
  583|     }
  584|     with open(_REGISTRY_FILE, "a", encoding="utf-8") as f:
  585|         f.write(json.dumps(record) + "\n")

### scripts.groq_bridge.prepare_retrospective:_load_trades_csv  (scripts/groq_bridge/prepare_retrospective.py:149-161)
  149| def _load_trades_csv(path: Path, last_n: int) -> list[dict]:
  150|     """Load EURUSD_trades.csv — the best source for Groq retrospective."""
  151|     rows = []
  152|     with open(path, newline="", encoding="utf-8") as f:
  153|         for row in csv.DictReader(f):
  154|             try:
  155|                 row["_pnl"] = float(row.get("pnl_rr_net", 0) or 0)
  156|                 row["_win"] = row["_pnl"] > 0
  157|             except (ValueError, TypeError):
  158|                 row["_pnl"] = 0.0
  159|                 row["_win"] = False
  160|             rows.append(row)
  161|     return rows[-last_n:]
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.groq_bridge.prepare_retrospective:_compute_trades_stats  scripts/groq_bridge/prepare_retrospective.py:208  `def _compute_trades_stats(rows: list[dict], summary: dict | None) -> dict[str, Any]:`
- scripts.groq_bridge.prepare_retrospective:_build_trades_prompt  scripts/groq_bridge/prepare_retrospective.py:366  `def _build_trades_prompt(stats: dict, instrument: str, source_label: str) -> str:`  - Rich prompt built from EURUSD_trades.csv — uses actual PnL outcomes.
- scripts.groq_bridge.prepare_retrospective:_load_legacy_csv  scripts/groq_bridge/prepare_retrospective.py:164  `def _load_legacy_csv(path: Path, last_n: int) -> list[dict]:`  - Load legacy results.csv (signal log, no PnL outcomes).
- scripts.groq_bridge.prepare_retrospective:_compute_legacy_stats  scripts/groq_bridge/prepare_retrospective.py:307  `def _compute_legacy_stats(rows: list[dict]) -> dict[str, Any]:`  - Stats for the old results.csv signal log (no PnL data).
- scripts.groq_bridge.prepare_retrospective:_build_legacy_prompt  scripts/groq_bridge/prepare_retrospective.py:498  `def _build_legacy_prompt(stats: dict, instrument: str, source_label: str) -> str:`  - Prompt for legacy results.csv (no PnL outcomes).
- scripts.groq_bridge.prepare_retrospective:_load_events_jsonl  scripts/groq_bridge/prepare_retrospective.py:175  `def _load_events_jsonl(path: Path, last_n: int) -> list[dict]:`  - Load EURUSD_events.jsonl — large file, sample only.
- scripts.groq_bridge.prepare_retrospective:_update_trace_index  scripts/groq_bridge/prepare_retrospective.py:588  `def _update_trace_index(session_id: str, instrument: str, n_trades: int, stats: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): _fmt_corr_pairs, _make_session_id, _load_summary_json, _is_trades_csv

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


============================== PACKET D-0342 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0342 (tier D) - root scripts.live.run_live_rail:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla

CODE (only these functions are under review; STUBS are context only)
### scripts.live.run_live_rail:main  (scripts/live/run_live_rail.py:34-214)
   34| def main(argv: list[str] | None = None) -> int:
   35|     ap = argparse.ArgumentParser(
   36|         description="Paper run of LiveRailOrchestrator (not ACTIVE_VERSION, never live)."
   37|     )
   38|     ap.add_argument(
   39|         "--config",
   40|         required=True,
   41|         help="JSON file containing a live_rail section (experimental only)",
   42|     )
   43|     ap.add_argument(
   44|         "--paper",
   45|         action="store_true",
   46|         help="Required. Sets LIVE_ENGINE_ENABLED=1 for this process only.",
   47|     )
   48|     ap.add_argument(
   49|         "--arm",
   50|         choices=("tickdb", "bars", "ticks"),
   51|         default="tickdb",
   52|         help="tickdb: configured fixture. bars/ticks: historical corpus replay.",
   53|     )
   54|     ap.add_argument("--corpus", default=None, help="OHLCV CSV for --arm bars|ticks")
   55|     ap.add_argument("--limit", type=int, default=None, help="Cap corpus rows")
   56|     ap.add_argument("--report", default="logs/live_rail.jsonl", help="Audit JSONL path")
   57|     ap.add_argument(
   58|         "--report-dir",
   59|         default=None,
   60|         help="Per-run directory; writes audit.jsonl + summary.json (overrides --report)",
   61|     )
   62|     ap.add_argument(
   63|         "--crt-occupancy-sidecar",
   64|         action="store_true",
   65|         help=(
   66|             "REM-CRT-02 research: after paper rail, also run CRT occupancy feeder "
   67|             "into report-dir/crt_occupancy/ (requires --paper and --report-dir). "
   68|             "Additive chart/alert dual-write only; production path unchanged when absent."
   69|         ),
   70|     )
   71|     ap.add_argument(
   72|         "--crt-csv",
   73|         default=None,
   74|         help=(
   75|             "CSV for CRT occupancy sidecar (default: --corpus if set, else "
   76|             f"{_CRT_CSV_DEFAULT})"
   77|         ),
   78|     )
   79|     args = ap.parse_args(argv)
   80| 
   81|     if not args.paper:
   82|         print(
   83|             "refuse: pass --paper (sets LIVE_ENGINE_ENABLED=1 in-process only; no live book)",
   84|             file=sys.stderr,
   85|         )
   86|         return 2
   87|     if args.arm in ("bars", "ticks") and not args.corpus:
   88|         print(f"refuse: --arm {args.arm} requires --corpus", file=sys.stderr)
   89|         return 2
   90|     if args.crt_occupancy_sidecar and not args.report_dir:
   91|         print(
   92|             "refuse: --crt-occupancy-sidecar requires --report-dir "
   93|             "(writes report-dir/crt_occupancy/ + SIDECAR_META.json)",
   94|             file=sys.stderr,
   95|         )
   96|         return 2
   97|     os.environ["LIVE_ENGINE_ENABLED"] = "1"
   98| 
   99|     cfg_path = Path(args.config)
  100|     if not cfg_path.is_file():
  101|         print(f"refuse: config not found: {cfg_path}", file=sys.stderr)
  102|         return 2
  103|     payload = json.loads(cfg_path.read_text(encoding="utf-8"))
  104|     section = payload.get("live_rail") if isinstance(payload, dict) else None
  105|     if not isinstance(section, dict):
  106|         print("refuse: config has no live_rail section", file=sys.stderr)
  107|         return 2
  108| 
  109|     if args.report_dir:
  110|         run_dir = Path(args.report_dir)
  111|         run_dir.mkdir(parents=True, exist_ok=True)
  112|         report_path = run_dir / "audit.jsonl"
  113|         if report_path.exists():
  114|             print(f"refuse: {report_path} exists (use a fresh --report-dir)", file=sys.stderr)
  115|             return 2
  116|     else:
  117|         run_dir = None
  118|         report_path = Path(args.report)
  119| 
  120|     from inout.live_rail.config import LiveRailConfig
  121|     from runtime.live_rail_orchestrator import LiveRailOrchestrator, summarize_audit
  122| 
  123|     cfg = LiveRailConfig.from_prod_config(section)
  124| 
  125|     if args.arm == "bars":
  126|         from inout.live_rail.ohlcv_replay_port import load_corpus_bars
  127| 
  128|         orch = LiveRailOrchestrator.from_config(cfg, report_path=report_path)
  129|         bars = load_corpus_bars(Path(args.corpus), cfg, limit=args.limit)
  130|         rc = asyncio.run(orch.run_bars(bars))
  131|     elif args.arm == "ticks":
  132|         from inout.live_rail.ohlcv_replay_port import OhlcvTickReplayPort
  133| 
  134|         replay = OhlcvTickReplayPort(cfg, Path(args.corpus), limit=args.limit)
  135|         orch = LiveRailOrchestrator.from_config(cfg, report_path=report_path, port=replay)
  136|         rc = asyncio.run(orch.run_until_exhausted())
  137|     else:
  138|         orch = LiveRailOrchestrator.from_config(cfg, report_path=report_path)
  139|         rc = asyncio.run(orch.run_until_exhausted())
  140| 
  141|     counts = summarize_audit(report_path)
  142|     summary = {
  143|         "arm": args.arm,
  144|         "corpus": args.corpus,
  145|         "limit": args.limit,
  146|         "exit": int(rc),
  147|         "closed_bars": orch.closed_bars_seen,
  148|         "process_attempts": orch.process_attempts,
  149|         "process_calls": orch.process_calls,
  150|         "audit_counts": counts,
  151|         "crt_occupancy_sidecar": bool(args.crt_occupancy_sidecar),
  152|     }
  153| 
  154|     sidecar_info = None
  155|     if args.crt_occupancy_sidecar:
  156|         # Research dual-write AFTER paper rail drain — additive occupancy only.
  157|         # Does not touch Ultron/orders path; BACKTEST_ENGINE_GATE scoped inside lib.
  158|         assert run_dir is not None
  159|         logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
  160|         research_dir = _ROOT / "scripts" / "research"
  161|         if str(research_dir) not in sys.path:
  162|             sys.path.insert(0, str(research_dir))
  163|         from crt_occupancy_lib import (  # noqa: WPS433
  164|             CSV_DEFAULT,
  165|             run_crt_occupancy_feeder,
  166|             write_sidecar_meta,
  167|         )
  168| 
  169|         crt_csv = args.crt_csv or args.corpus or CSV_DEFAULT
  170|         crt_limit = int(args.limit) if args.limit is not None else 500
  171|         instrument = getattr(cfg, "symbol", None) or "XAUUSD"
  172|         crt_dir = run_dir / "crt_occupancy"
  173|         feeder_result = run_crt_occupancy_feeder(
  174|             out_dir=crt_dir,
  175|             limit=crt_limit,
  176|             csv=crt_csv,
  177|             instrument=instrument,
  178|             source="paper_rail_sidecar",
  179|             verify=True,
  180|         )
  181|         meta_path = write_sidecar_meta(
  182|             paper_run_dir=run_dir,
  183|             crt_occupancy_dir=crt_dir,
  184|             events_path=feeder_result["events_path"],
  185|             feeder_result=feeder_result,
  186|             arm=args.arm,
  187|             corpus=crt_csv,
  188|             limit=crt_limit,
  189|         )
  190|         sidecar_info = {
  191|             "crt_occupancy_dir": str(crt_dir).replace("\\", "/"),
  192|             "events_path": feeder_result["events_path"],
  193|             "n_events": feeder_result["n_events"],
  194|             "sidecar_meta": str(meta_path).replace("\\", "/"),
  195|             "crt_limit": crt_limit,
  196|             "crt_csv": crt_csv,
  197|         }
  198|         summary["crt_occupancy"] = sidecar_info
  199| 
  200|     if run_dir is not None:
  201|         (run_dir / "summary.json").write_text(
  202|             json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
  203|         )
  204|     print(
  205|         f"exit={rc} arm={args.arm} closed_bars={orch.closed_bars_seen} "
  206|         f"process_attempts={orch.process_attempts} process_calls={orch.process_calls} "
  207|         f"audit={counts} report={report_path}"
  208|     )
  209|     if sidecar_info is not None:
  210|         print(
  211|             f"crt_sidecar events={sidecar_info['n_events']} "
  212|             f"path={sidecar_info['events_path']} meta={sidecar_info['sidecar_meta']}"
  213|         )
  214|     return int(rc)
STUBS (callees outside this flow - signature + first docstring line only)
- inout.live_rail.ohlcv_replay_port:load_corpus_bars  src/inout/live_rail/ohlcv_replay_port.py:93  `def load_corpus_bars(`  - Arm A: corpus rows -> ClosedBar, bypassing BarBuilder.
- inout.live_rail.ohlcv_replay_port:OhlcvTickReplayPort.__init__  src/inout/live_rail/ohlcv_replay_port.py:175  `def __init__(`
- runtime.live_rail_orchestrator:summarize_audit  src/runtime/live_rail_orchestrator.py:331  `def summarize_audit(report_path: Path) -> dict[str, int]:`  - Tally audit records by kind. Reporting only -- no decision reads this.
- runtime.live_rail_orchestrator:LiveRailOrchestrator.from_config  src/runtime/live_rail_orchestrator.py:101  `def from_config(`  - ``port`` overrides the configured venue (file-backed replay ports only).
- runtime.live_rail_orchestrator:LiveRailOrchestrator.run_bars  src/runtime/live_rail_orchestrator.py:202  `async def run_bars(self, bars) -> int:`  - Arm A: inject already-closed bars. No tick port, no BarBuilder.
- runtime.live_rail_orchestrator:LiveRailOrchestrator.run_until_exhausted  src/runtime/live_rail_orchestrator.py:177  `async def run_until_exhausted(self) -> int:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], run_crt_occupancy_feeder, write_sidecar_meta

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


============================== PACKET D-0364 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0364 (tier D) - root scripts.multi_llm.initiate_plan:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> initiate_one -> build_context_bundle -> _load_manifest -> _utc_now -> _read_capped -> _stub_for_kind -> _proposal_stub
- Called from: scripts.multi_llm.initiate_plan:append_ledger, scripts.multi_llm.initiate_plan:write_prompt

CODE (only these functions are under review; STUBS are context only)
### scripts.multi_llm.initiate_plan:main  (scripts/multi_llm/initiate_plan.py:368-413)
  368| def main(argv: list[str] | None = None) -> int:
  369|     p = argparse.ArgumentParser(
  370|         description="Initiate Research Lane plan package for one LLM (no API call)."
  371|     )
  372|     p.add_argument(
  373|         "--model",
  374|         "-m",
  375|         required=True,
  376|         help="deepseek | grok | gemini | claude | chatgpt | all",
  377|     )
  378|     p.add_argument("--cycle", "-c", default=None, help="Cycle id (default RC-YYYYmmdd-HHMM)")
  379|     p.add_argument("--focus", "-f", default="", help="Optional focus string for the plan")
  380|     p.add_argument("--no-ledger", action="store_true", help="Do not append research_cycle_ledger.jsonl")
  381|     p.add_argument("--manifest", default=None, help="Cycle-scoped context manifest (default: context_manifest.json)")
  382|     p.add_argument("--kind", default="PROPOSAL", choices=list(KINDS), help="Package kind (default PROPOSAL)")
  383|     p.add_argument("--prompt", default=None, help="Bespoke role prompt (default: prompts/PLAN_DESIGN_PROMPT.md)")
  384|     p.add_argument(
  385|         "--max-chars-per-file",
  386|         type=int,
  387|         default=None,
  388|         help="Cap each context file (default from manifest)",
  389|     )
  390|     args = p.parse_args(argv)
  391| 
  392|     cycle_id = args.cycle or datetime.now(timezone.utc).strftime("RC-%Y%m%d-%H%M")
  393|     models = list(MODELS) if args.model.lower() == "all" else [args.model.lower()]
  394| 
  395|     print(f"cycle_id={cycle_id}")
  396|     for m in models:
  397|         out = initiate_one(
  398|             m,
  399|             cycle_id,
  400|             args.focus,
  401|             no_ledger=args.no_ledger,
  402|             max_chars=args.max_chars_per_file,
  403|             manifest_path=Path(args.manifest).resolve() if args.manifest else None,
  404|             kind=args.kind,
  405|             prompt_path=Path(args.prompt).resolve() if args.prompt else None,
  406|         )
  407|         rel = out.relative_to(REPO).as_posix()
  408|         print(f"  [{m}] -> {rel}/")
  409|         print(f"       PROMPT: {rel}/PROMPT_FOR_{m.upper()}.md")
  410|         print(f"       PACKAGE:  {rel}/{args.kind}.md")
  411|         print(f"       CONTEXT: {rel}/CONTEXT_BUNDLE.md")
  412|     print("Done. Paste PROMPT + CONTEXT_BUNDLE into the chosen model; do not full-repo scan.")
  413|     return 0

### scripts.multi_llm.initiate_plan:initiate_one  (scripts/multi_llm/initiate_plan.py:304-365)
  304| def initiate_one(
  305|     model: str,
  306|     cycle_id: str,
  307|     focus: str,
  308|     *,
  309|     no_ledger: bool,
  310|     max_chars: int | None,
  311|     manifest_path: Path | None = None,
  312|     kind: str = "PROPOSAL",
  313|     prompt_path: Path | None = None,
  314| ) -> Path:
  315|     if model not in MODELS:
  316|         raise SystemExit(f"Unknown model '{model}'. Choose: {', '.join(MODELS)}")
  317|     meta = MODELS[model]
  318|     out_dir = PROPOSALS_ROOT / model / cycle_id
  319|     out_dir.mkdir(parents=True, exist_ok=True)
  320| 
  321|     ctx = build_context_bundle(out_dir, max_chars=max_chars, manifest_path=manifest_path)
  322|     proposal_path = out_dir / (kind + ".md")
  323|     proposal_path.write_text(
  324|         _stub_for_kind(model, cycle_id, focus, meta, kind), encoding="utf-8"
  325|     )
  326|     proposal_rel = proposal_path.relative_to(REPO).as_posix()
  327|     write_prompt(
  328|         out_dir, model, cycle_id, focus, proposal_rel, meta, prompt_path=prompt_path
  329|     )
  330| 
  331|     readme = out_dir / "README.md"
  332|     readme.write_text(
  333|         f"""# Plan initiation — `{model}` / `{cycle_id}`
  334| 
  335| ## How to use
  336| 1. Open `PROMPT_FOR_{model.upper()}.md`
  337| 2. Attach or paste `CONTEXT_BUNDLE.md` (curated docs only)
  338| 3. Send to **{model}**
  339| 4. Replace `{kind}.md` with the model's filled {kind}
  340| 5. Optional: run critic model with a new `--model deepseek` package, or fill CRITIQUE template
  341| 
  342| ## Files
  343| - `CONTEXT_INDEX.md` — doc list ({ctx['n_docs']} entries; missing={ctx['missing']}, truncated={ctx['truncated']})
  344| - `CONTEXT_BUNDLE.md` — concatenated context
  345| - `PROMPT_FOR_{model.upper()}.md` — plan design prompt
  346| - `{kind}.md` — model-separated {kind} package (fill)
  347| 
  348| ## Commands
  349| ```bash
  350| PYTHONPATH=src python scripts/multi_llm/initiate_plan.py --model {model} --cycle {cycle_id} --kind {kind}
  351| ```
  352| """,
  353|         encoding="utf-8",
  354|     )
  355| 
  356|     if not no_ledger:
  357|         append_ledger(
  358|             model,
  359|             cycle_id,
  360|             proposal_rel,
  361|             out_dir.relative_to(REPO).as_posix(),
  362|             kind=kind,
  363|         )
  364| 
  365|     return out_dir

### scripts.multi_llm.initiate_plan:build_context_bundle  (scripts/multi_llm/initiate_plan.py:109-163)
  109| def build_context_bundle(
  110|     out_dir: Path,
  111|     max_chars: int | None = None,
  112|     manifest_path: Path | None = None,
  113| ) -> dict:
  114|     man = _load_manifest(manifest_path)
  115|     used_manifest = manifest_path or MANIFEST
  116|     default_cap = int(man.get("max_chars_per_file_default", 120000))
  117|     cap = max_chars if max_chars is not None else default_cap
  118|     docs = sorted(man.get("docs", []), key=lambda d: int(d.get("priority", 99)))
  119| 
  120|     index_lines = [
  121|         "# CONTEXT_INDEX — "
  122|         + str(man.get("description", "curated docs (no full-repo scan)")),
  123|         "",
  124|         f"Generated: {_utc_now()}",
  125|         f"Manifest: `{used_manifest.relative_to(REPO).as_posix()}`",
  126|         "",
  127|         "| # | path | role | status |",
  128|         "|---|---|---|---|",
  129|     ]
  130|     bundle_parts = [
  131|         f"# CONTEXT_BUNDLE\n\nGenerated: {_utc_now()}\n\n"
  132|         "Use ONLY this bundle + PROMPT. Do not invent repo files not listed.\n"
  133|     ]
  134|     missing = 0
  135|     truncated = 0
  136|     for i, doc in enumerate(docs, 1):
  137|         rel = doc["path"]
  138|         role = doc.get("role", "")
  139|         path = REPO / rel
  140|         body, was_trunc = _read_capped(path, cap)
  141|         if body.startswith("\n<!-- MISSING"):
  142|             missing += 1
  143|             status = "MISSING"
  144|         elif was_trunc:
  145|             truncated += 1
  146|             status = "TRUNCATED"
  147|         else:
  148|             status = "OK"
  149|         index_lines.append(f"| {i} | `{rel}` | {role} | {status} |")
  150|         bundle_parts.append(f"\n\n{'='*72}\n# SOURCE: {rel}\n# ROLE: {role}\n{'='*72}\n\n")
  151|         bundle_parts.append(body)
  152| 
  153|     index_path = out_dir / "CONTEXT_INDEX.md"
  154|     bundle_path = out_dir / "CONTEXT_BUNDLE.md"
  155|     index_path.write_text("\n".join(index_lines) + "\n", encoding="utf-8")
  156|     bundle_path.write_text("".join(bundle_parts), encoding="utf-8")
  157|     return {
  158|         "index_path": index_path,
  159|         "bundle_path": bundle_path,
  160|         "n_docs": len(docs),
  161|         "missing": missing,
  162|         "truncated": truncated,
  163|     }

### scripts.multi_llm.initiate_plan:_read_capped  (scripts/multi_llm/initiate_plan.py:100-106)
  100| def _read_capped(path: Path, max_chars: int) -> tuple[str, bool]:
  101|     if not path.is_file():
  102|         return f"\n<!-- MISSING: {path} -->\n", True
  103|     text = path.read_text(encoding="utf-8", errors="replace")
  104|     if len(text) > max_chars:
  105|         return text[:max_chars] + f"\n\n<!-- TRUNCATED at {max_chars} chars: {path} -->\n", True
  106|     return text, False

### scripts.multi_llm.initiate_plan:_stub_for_kind  (scripts/multi_llm/initiate_plan.py:221-234)
  221| def _stub_for_kind(model: str, cycle_id: str, focus: str, meta: dict, kind: str) -> str:
  222|     """PROPOSAL keeps the historical inline stub; other kinds read templates/<KIND>.md."""
  223|     if kind == "PROPOSAL":
  224|         return _proposal_stub(model, cycle_id, focus, meta)
  225|     tpl = TEMPLATES / (kind + ".md")
  226|     if not tpl.is_file():
  227|         raise FileNotFoundError(f"Missing package template: {tpl}")
  228|     nl = chr(10)
  229|     header = (
  230|         "<!-- INITIATED  model={m}  cycle={c}  kind={k}  at {t}" + nl
  231|         + "     focus: {f}" + nl
  232|         + "     Fill every section from the model reply; keep the yaml block. -->" + nl + nl
  233|     ).format(m=model, c=cycle_id, k=kind, t=_utc_now(), f=focus or "(none)")
  234|     return header + tpl.read_text(encoding="utf-8")

### scripts.multi_llm.initiate_plan:_proposal_stub  (scripts/multi_llm/initiate_plan.py:166-218)
  166| def _proposal_stub(model: str, cycle_id: str, focus: str, meta: dict) -> str:
  167|     pid = f"{cycle_id}-PROP-{model.upper()}"
  168|     return f"""# PROPOSAL — {model}
  169| 
  170| ```yaml
  171| schema_version: "1.0"
  172| package_id: {pid}
  173| kind: PROPOSAL
  174| cycle_id: {cycle_id}
  175| created_at: {_utc_now()}
  176| author_role: {meta['author_role']}
  177| author_model: {model}
  178| claim_type: process
  179| status: PROPOSED
  180| promise_rung_max_claim: PL-0
  181| ```
  182| 
  183| ## Summary
  184| <!-- {model}: fill after reading CONTEXT_BUNDLE + PROMPT -->
  185| _INITIATED empty — model must complete this section._
  186| 
  187| ## Binds
  188| - entrypoint: (TBD by model)
  189| - lens: n/a
  190| - ACTIVE_VERSION: (from context if stated)
  191| - instruments: []
  192| - phase: P1
  193| - focus: {focus or "default next phase from phased plan"}
  194| 
  195| ## Why it might work
  196| -
  197| 
  198| ## Why it might fail
  199| -
  200| 
  201| ## Falsifier
  202| -
  203| 
  204| ## H1 / H2 / H3 risks
  205| -
  206| 
  207| ## Controls / gates
  208| -
  209| 
  210| ## Stop condition
  211| -
  212| 
  213| ## Work packages (ordered)
  214| 1.
  215| 
  216| ## Out of scope
  217| -
  218| """
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.multi_llm.initiate_plan:write_prompt  scripts/multi_llm/initiate_plan.py:246  `def write_prompt(`
- scripts.multi_llm.initiate_plan:append_ledger  scripts/multi_llm/initiate_plan.py:278  `def append_ledger(`
TRIVIAL (omitted, <= 4 lines): _load_manifest, _utc_now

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


============================== PACKET D-0365 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0365 (tier D) - root scripts.portfolio.replay_allocator:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_ledger
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.portfolio.replay_allocator:main  (scripts/portfolio/replay_allocator.py:45-71)
   45| def main() -> int:
   46|     ap = argparse.ArgumentParser(description=__doc__)
   47|     ap.add_argument("--ledger", required=True, help="closed-trade ledger JSONL path")
   48|     ap.add_argument("--out", default=None, help="optional JSON output path for the full result")
   49|     args = ap.parse_args()
   50| 
   51|     ledger = Path(args.ledger)
   52|     if not ledger.exists():
   53|         raise SystemExit(f"ledger not found: {ledger}")
   54| 
   55|     result = replay_allocator(_load_ledger(ledger))
   56|     d = result.to_dict()
   57| 
   58|     print(f"records={d['n_records']} allocated={d['n_allocated']} rejected={d['n_rejected']}")
   59|     print(f"reason_histogram={d['reason_histogram']}")
   60|     print(f"allocator_pnl={d['allocator_pnl']:+.5f}  "
   61|           f"take_every_pnl={d['take_every_pnl']:+.5f}  "
   62|           f"(base_risk={d['take_every_base_risk']:.5f})")
   63|     print(f"allocator_config={d['allocator_config']}")
   64|     print("NOTE: SHADOW ONLY - no authority (F-013 allocator is orphaned from the live spine).")
   65| 
   66|     if args.out:
   67|         out = Path(args.out)
   68|         out.parent.mkdir(parents=True, exist_ok=True)
   69|         out.write_text(json.dumps(d, indent=2), encoding="utf-8")
   70|         print(f"wrote {out}")
   71|     return 0

### scripts.portfolio.replay_allocator:_load_ledger  (scripts/portfolio/replay_allocator.py:31-42)
   31| def _load_ledger(path: Path) -> list[dict]:
   32|     records = []
   33|     with path.open("r", encoding="utf-8") as fh:
   34|         for ln, line in enumerate(fh, 1):
   35|             line = line.strip()
   36|             if not line:
   37|                 continue
   38|             try:
   39|                 records.append(json.loads(line))
   40|             except json.JSONDecodeError as e:
   41|                 raise SystemExit(f"{path}:{ln}: invalid JSON: {e}")
   42|     return records
STUBS (callees outside this flow - signature + first docstring line only)
- portfolio.replay:replay_allocator  src/portfolio/replay.py:91  `def replay_allocator(records: Sequence[Mapping], *,`  - Replay a closed-trade ledger through PortfolioAllocator. Read-only, deterministic.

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


============================== PACKET D-0368 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0368 (tier D) - root scripts.research._build_xauusd_library_and_eval:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_corpus -> select_exemplars -> has_engines -> write_library_md -> format_exemplar_narrative -> get_feature_dict -> write_exemplars_jsonl
- Called from: scripts.research._build_xauusd_library_and_eval:compute_auc, scripts.research._build_xauusd_library_and_eval:compute_calibration, scripts.research._build_xauusd_library_and_eval:compute_ic, scripts.research._build_xauusd_library_and_eval:write_evaluation_md

CODE (only these functions are under review; STUBS are context only)
### scripts.research._build_xauusd_library_and_eval:main  (scripts/research/_build_xauusd_library_and_eval.py:380-396)
  380| def main():
  381|     log.info("=" * 60)
  382|     log.info("Phase 3+4: Representative Library + Engine Evaluation")
  383|     log.info("=" * 60)
  384| 
  385|     traces = load_corpus(CORPUS_PATH)
  386|     log.info("Loaded %d traces", len(traces))
  387| 
  388|     log.info("\n--- Phase 3: Building Representative Library ---")
  389|     exemplars = select_exemplars(traces)
  390|     write_library_md(exemplars, LIBRARY_MD_PATH)
  391|     write_exemplars_jsonl(exemplars, EXEMPLARS_PATH)
  392| 
  393|     log.info("\n--- Phase 4: Engine Descriptive Evaluation ---")
  394|     write_evaluation_md(traces, EVAL_MD_PATH)
  395| 
  396|     log.info("\nAll done.")

### scripts.research._build_xauusd_library_and_eval:select_exemplars  (scripts/research/_build_xauusd_library_and_eval.py:63-145)
   63| def select_exemplars(traces: list[dict]) -> list[dict]:
   64|     exemplars = []
   65|     seen_ids = set()
   66| 
   67|     def add(t):
   68|         if t["trade_id"] not in seen_ids:
   69|             seen_ids.add(t["trade_id"])
   70|             exemplars.append(t)
   71| 
   72|     # 1. Best TP_HIT per family
   73|     for family in ["expansion_breakout", "mean_reversion"]:
   74|         candidates = [t for t in traces if t["family"] == family and t["outcome"] == "TP_HIT" and has_engines(t)]
   75|         if candidates:
   76|             add(max(candidates, key=lambda t: t["rr_achieved"]))
   77| 
   78|     # 2. Worst SL_HIT per family
   79|     for family in ["expansion_breakout", "mean_reversion"]:
   80|         candidates = [t for t in traces if t["family"] == family and t["outcome"] == "SL_HIT" and has_engines(t)]
   81|         if candidates:
   82|             add(min(candidates, key=lambda t: t["rr_achieved"]))
   83| 
   84|     # 3. Near-miss losers (SL_HIT with MFE >= p75)
   85|     sl_traces = [t for t in traces if t["outcome"] == "SL_HIT" and has_engines(t)]
   86|     if sl_traces:
   87|         mfe_vals = [t["mfe"] for t in sl_traces if t["mfe"] is not None]
   88|         if mfe_vals:
   89|             p75 = float(np.percentile(mfe_vals, 75))
   90|             near_misses = [t for t in sl_traces if t["mfe"] is not None and t["mfe"] >= p75]
   91|             for t in near_misses[:3]:
   92|                 add(t)
   93| 
   94|     # 4. Typical TIMEOUT per family
   95|     for family in ["expansion_breakout", "mean_reversion"]:
   96|         candidates = [t for t in traces if t["family"] == family and t["outcome"] == "TIMEOUT" and has_engines(t)]
   97|         if candidates:
   98|             median_dur = float(np.median([t["duration_candles"] for t in candidates]))
   99|             add(min(candidates, key=lambda t: abs(t["duration_candles"] - median_dur)))
  100| 
  101|     # 5. High-confidence correct (engines agree)
  102|     for outcome in ["TP_HIT", "SL_HIT"]:
  103|         candidates = [t for t in traces if t["outcome"] == outcome and has_engines(t)]
  104|         scored = []
  105|         for t in candidates:
  106|             scores = [t["engine_crt_score"], t["engine_gaussian_score"],
  107|                       t["engine_zone_score"], t["engine_rr_score"]]
  108|             if all(s >= 0.6 for s in scores) or all(s < 0.4 for s in scores):
  109|                 scored.append((t["engine_disagreement"], t))
  110|         scored.sort(key=lambda x: x[0])
  111|         for _, t in scored[:2]:
  112|             add(t)
  113| 
  114|     # 6. High-disagreement cases
  115|     all_with_engines = [t for t in traces if has_engines(t)]
  116|     by_disagreement = sorted(all_with_engines, key=lambda t: t["engine_disagreement"], reverse=True)
  117|     for t in by_disagreement[:5]:
  118|         add(t)
  119| 
  120|     # 7. Boundary cases (fusion near 0.5)
  121|     boundary = [t for t in all_with_engines if abs(t.get("fusion_composite", 0) - 0.5) < 0.05]
  122|     for t in boundary[:5]:
  123|         add(t)
  124| 
  125|     # 8. Spine trace
  126|     for t in traces:
  127|         if t["family"] == "spine" and t["trade_id"] not in seen_ids:
  128|             add(t)
  129| 
  130|     # 9. Longest/shortest duration per outcome
  131|     for outcome in ["TP_HIT", "SL_HIT", "TIMEOUT"]:
  132|         candidates = [t for t in traces if t["outcome"] == outcome and has_engines(t)]
  133|         if candidates:
  134|             add(max(candidates, key=lambda t: t["duration_candles"]))
  135|             add(min(candidates, key=lambda t: t["duration_candles"]))
  136| 
  137|     # 10. Per-family per-direction median
  138|     for family in ["expansion_breakout", "mean_reversion"]:
  139|         for direction in ["long", "short"]:
  140|             candidates = [t for t in traces if t["family"] == family and t["direction"] == direction and has_engines(t)]
  141|             if candidates:
  142|                 add(candidates[len(candidates) // 2])
  143| 
  144|     log.info("Selected %d exemplars", len(exemplars))
  145|     return exemplars

### scripts.research._build_xauusd_library_and_eval:write_library_md  (scripts/research/_build_xauusd_library_and_eval.py:172-199)
  172| def write_library_md(exemplars: list[dict], path: str):
  173|     lines = [
  174|         "# XAUUSD Representative Trace Library",
  175|         "",
  176|         BANNER,
  177|         "",
  178|         f"Curated exemplar set: **{len(exemplars)}** traces selected from the full corpus of 23,447.",
  179|         "Each exemplar represents a distinct category for human/LLM inspection.",
  180|         "",
  181|         "---",
  182|         "## Exemplar Index",
  183|         "",
  184|         "| # | Trade ID | Family | Direction | Outcome | R | Duration | Fusion | Disagreement |",
  185|         "|---|----------|--------|-----------|---------|---|----------|--------|--------------|",
  186|     ]
  187|     for i, t in enumerate(exemplars):
  188|         fusion = f"{t.get('fusion_composite', 0):.3f}/{t.get('fusion_decision', 'N/A')}"
  189|         lines.append(
  190|             f"| {i+1} | {t['trade_id']} | {t['family']} | {t['direction']} | "
  191|             f"{t['outcome']} | {t['rr_achieved']:.2f} | {t['duration_candles']} | "
  192|             f"{fusion} | {t.get('engine_disagreement', 0):.3f} |"
  193|         )
  194|     lines.extend(["", "---", "## Exemplar Narratives", ""])
  195|     for i, t in enumerate(exemplars):
  196|         lines.extend([f"### Exemplar {i+1}: {t['trade_id']}", "", format_exemplar_narrative(t), "", "---", ""])
  197|     with open(path, "w", encoding="utf-8") as f:
  198|         f.write("\n".join(lines))
  199|     log.info("Wrote library to %s", path)

### scripts.research._build_xauusd_library_and_eval:format_exemplar_narrative  (scripts/research/_build_xauusd_library_and_eval.py:148-169)
  148| def format_exemplar_narrative(t: dict) -> str:
  149|     features = get_feature_dict(t)
  150|     parts = [
  151|         f"**{t['trade_id']}** - {t['family']} / {t['direction']} / {t['outcome']}",
  152|         f"Entry at {t['entry_timestamp']} (index {t['entry_index']}), price {t['entry']:.2f}.",
  153|         f"Duration: {t['duration_candles']} candles. R achieved: {t['rr_achieved']:.2f}.",
  154|         f"MFE={t['mfe']:.2f}, MAE={t['mae']:.2f}.",
  155|     ]
  156|     if has_engines(t):
  157|         parts.append(
  158|             f"Engine scores: CRT={t['engine_crt_score']:.3f}, "
  159|             f"Gaussian={t['engine_gaussian_score']:.3f}, "
  160|             f"Zone={t['engine_zone_score']:.3f}, "
  161|             f"RR={t['engine_rr_score']:.3f}. "
  162|             f"Fusion={t['fusion_composite']:.3f} ({t['fusion_decision']}), "
  163|             f"disagreement={t['engine_disagreement']:.3f}."
  164|         )
  165|     key_feats = ["body_ratio", "disp_strength", "retest_depth", "atr",
  166|                  "rsi_14", "volume_ratio", "sweep_detected", "trend_bias"]
  167|     feat_strs = [f"{k}={features.get(k, 0):.4f}" for k in key_feats]
  168|     parts.append("Key features: " + ", ".join(feat_strs))
  169|     return "\n\n".join(parts)

### scripts.research._build_xauusd_library_and_eval:get_feature_dict  (scripts/research/_build_xauusd_library_and_eval.py:43-54)
   43| def get_feature_dict(trace: dict) -> dict:
   44|     d = {}
   45|     for feat in CANONICAL_FEATURES:
   46|         val = trace.get(f"feature_{feat}")
   47|         if val is not None:
   48|             try:
   49|                 d[feat] = float(val)
   50|             except (TypeError, ValueError):
   51|                 d[feat] = 0.0
   52|         else:
   53|             d[feat] = 0.0
   54|     return d
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research._build_xauusd_library_and_eval:write_evaluation_md  scripts/research/_build_xauusd_library_and_eval.py:250  `def write_evaluation_md(traces: list[dict], path: str):`
TRIVIAL (omitted, <= 4 lines): load_corpus, has_engines, write_exemplars_jsonl

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
add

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


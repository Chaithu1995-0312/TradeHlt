
============================== PACKET C-0008 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0008 (tier C) - root agent.cli:main
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.agent_core] (authority: src/agent/agent_core.py module docstring; agent-reference.md 10)
  - Per turn: strip "Ask GrokAgenticAI" prefix and detect specialist; IntentRouter classifies; specialist intents (OpsDoctor / CampaignRunner) go to GoalLoop; legacy intents go to the PlanCompiler linear plan; write tools pause for y/N; session summary + intent log written on close.
  [agent.grok_agentic] (authority: src/agent/grok_agentic.py module docstring)
  - Registry of specialist agents differentiated by goal + tool allowlist: OpsDoctor (read-only diagnosis), CampaignRunner (tune -> validate -> confirm-promote -> backtest), TruthJanitor (hygiene pack). Planning stays bounded: seed recipes + optional branch tables.
  [agent.state] (authority: src/agent/state.py module docstring (agent-reference.md 7 says the opposite: in-memory only - code wins per agent-memory.md))
  - AgentState holds conversation memory, tool-call log and pending confirmations; persisted to logs/agent_sessions/<session_id>.json after every turn.
  [charts.chart_series] (authority: src/charts/chart_series.py module docstring)
  - Pure series builder; the series file is the AUTHORITY for a chart export, the PNG is a view of it.
  - Timeframe ladder is DELEGATED: M15/H1/H4/D1 via research.resample.resample (causal: drops the trailing partial bucket, never fabricates candles across gaps); W1/MN1 via features.calendar_periods.aggregate_calendar.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): list_specialists -> help_banner -> AgentCore.turn [i] -> AgentCore._reply -> AgentState.add_message [i] -> strip_product_prefix -> ChartSeries.end [i] -> detect_specialist
- Called from: agent.agent_core:AgentCore._turn_goal, agent.cli:main, control_plane.monitors:_walk_jsonpath

CODE (only these functions are under review; STUBS are context only)
### agent.grok_agentic:help_banner  (src/agent/grok_agentic.py:261-271)
  261| def help_banner() -> str:
  262|     lines = [
  263|         f"{PRODUCT_NAME} — multi-agent kitchen (async; not the candle spine)",
  264|         "Say:  Ask GrokAgenticAI <goal>",
  265|         "Specialists:",
  266|     ]
  267|     for s in SPECIALISTS.values():
  268|         lines.append(f"  · {s.display_name:16} ({s.key}) — {s.description}")
  269|     lines.append("Legacy pipeline/copilot/governance intents still work without a specialist.")
  270|     lines.append("Writes: confirm-gated. Promotion: ValidationReport APPROVE only. No live orders from OpsDoctor.")
  271|     return "\n".join(lines)

### agent.agent_core:AgentCore.turn  (src/agent/agent_core.py:81-211)
   81|     def turn(self, user_input: str) -> str:
   82|         """Process one user turn. Returns agent response string."""
   83|         t0 = time.monotonic()
   84|         self.state.add_message("user", user_input)
   85| 
   86|         raw = user_input.strip()
   87|         lower = raw.lower()
   88|         if lower in ("help", "?", "agents", "specialists", PRODUCT_NAME.lower()):
   89|             return self._reply(help_banner())
   90| 
   91|         body = strip_product_prefix(raw)
   92|         specialist_key = detect_specialist(raw) or detect_specialist(body)
   93| 
   94|         # 1. Classify intent (on body so brand prefix does not confuse regex)
   95|         classification = self.intent_router.classify(body or raw, self.state.messages)
   96|         intent_key     = classification.get("intent_key", "ask_user")
   97|         mode           = classification.get("mode")
   98| 
   99|         # Specialist forces intent when NL named the agent clearly
  100|         if specialist_key and specialist_key in (
  101|             "ops_doctor",
  102|             "campaign_runner",
  103|             "truth_janitor",
  104|         ):
  105|             forced = {
  106|                 "ops_doctor": "ops_diagnose",
  107|                 "campaign_runner": "campaign_run",
  108|                 "truth_janitor": "truth_janitor",
  109|             }[specialist_key]
  110|             intent_key = forced
  111|             mode = {
  112|                 "ops_doctor": "ops",
  113|                 "campaign_runner": "pipeline",
  114|                 "truth_janitor": "truth",
  115|             }[specialist_key]
  116| 
  117|         if intent_key == "ask_user" and specialist_key is None:
  118|             msg = (
  119|                 f"{PRODUCT_NAME} — need more detail.\n"
  120|                 f"{help_banner()}\n"
  121|                 "Legacy: tune / validate / promote / backtest | advise signal | governance run"
  122|             )
  123|             return self._reply(msg)
  124| 
  125|         # 2. Update state
  126|         self.state.mode       = mode
  127|         self.state.intent_key = intent_key
  128|         self.state.plan_id    = f"{self.state.session_id}_p{int(time.time())}"
  129| 
  130|         # 3. GrokAgenticAI specialist path (GoalLoop)
  131|         if intent_key in INTENT_TO_SPECIALIST:
  132|             return self._turn_goal(raw, body or raw, intent_key, t0)
  133| 
  134|         # 4. Legacy linear plan
  135|         plan = PlanCompiler.build(intent_key)
  136|         skip = self._parse_skip(user_input)
  137|         if skip:
  138|             plan = PlanCompiler.filter(plan, skip)
  139| 
  140|         if not plan.steps:
  141|             return self._reply("Nothing to execute after applying skip constraints.")
  142| 
  143|         steps_str = " → ".join(s.tool for s in plan.steps)
  144|         print(f"\n{PRODUCT_NAME}: plan={{{steps_str}}}")
  145| 
  146|         results: List[Tuple[str, Any]] = []
  147|         write_confirmed = False
  148| 
  149|         for i, step in enumerate(plan.steps):
  150|             if i >= self._max_iters:
  151|                 print(f"  [max_iterations={self._max_iters} reached]")
  152|                 break
  153| 
  154|             from agent.tool_registry import REGISTRY
  155|             spec = REGISTRY.get(step.tool)
  156|             if spec is None:
  157|                 print(f"  step {i+1} {step.tool} — UNKNOWN TOOL, skipping")
  158|                 continue
  159| 
  160|             filled = self.arg_filler.fill(
  161|                 tool_name=step.tool,
  162|                 args_schema=spec.args_schema,
  163|                 current_args={k: v for k, v in step.default_args.items()},
  164|                 conversation=self.state.messages,
  165|             )
  166|             if filled.get("clarify"):
  167|                 return self._reply(filled["clarify"])
  168| 
  169|             args = filled["args"]
  170|             print(f"  step {i+1}/{len(plan.steps)} {step.tool}...", end=" ", flush=True)
  171| 
  172|             result = self.executor.dispatch(step.tool, args, confirmed=False)
  173| 
  174|             if isinstance(result, PendingConfirmation):
  175|                 print(f"\n{result.preview}")
  176|                 confirm = input("  Confirm? y/N: ").strip().lower()
  177|                 if confirm == "y":
  178|                     write_confirmed = True
  179|                     result = self.executor.dispatch(step.tool, args, confirmed=True)
  180|                     print("  confirmed.")
  181|                 else:
  182|                     self.executor.dispatch_denied(step.tool, args)
  183|                     print("  denied.")
  184|                     break
  185|             elif isinstance(result, str) and result.startswith("REFUSED:"):
  186|                 print(f"\n  {result}")
  187|                 break
  188|             else:
  189|                 print("done")
  190| 
  191|             results.append((step.tool, result))
  192| 
  193|         total_ms = int((time.monotonic() - t0) * 1000)
  194|         metrics  = self._extract_metrics(results)
  195|         outcome  = self._derive_outcome(plan.steps)
  196| 
  197|         self.audit.write_session_summary(
  198|             session_id=self.state.session_id,
  199|             plan_id=self.state.plan_id,
  200|             intent=user_input,
  201|             intent_key=intent_key,
  202|             mode=mode,
  203|             plan_steps=[s.tool for s in plan.steps],
  204|             outcome=outcome,
  205|             metrics=metrics,
  206|             write_confirmed=write_confirmed,
  207|             total_latency_ms=total_ms,
  208|         )
  209| 
  210|         summary = self._build_summary(results, outcome)
  211|         return self._reply(summary)

### agent.grok_agentic:strip_product_prefix  (src/agent/grok_agentic.py:188-206)
  188| def strip_product_prefix(text: str) -> str:
  189|     """Remove 'Ask GrokAgenticAI' / brand prefixes so routing sees the goal text."""
  190|     t = text.strip()
  191|     lower = t.lower()
  192|     for alias in sorted(PRODUCT_ALIASES, key=len, reverse=True):
  193|         if lower.startswith(alias):
  194|             rest = t[len(alias):].lstrip(" \t:,-")
  195|             return rest if rest else t
  196|     # Mid-string "ask GrokAgenticAI to …"
  197|     m = re.search(
  198|         r"(?i)\bask\s+grok\s*agentic\s*ai\s+(?:to\s+)?",
  199|         t,
  200|     )
  201|     if m:
  202|         return t[m.end():].strip() or t
  203|     m2 = re.search(r"(?i)\bgrokagenticai\s*[:\-]?\s*", t)
  204|     if m2 and m2.start() == 0:
  205|         return t[m2.end():].strip() or t
  206|     return t

### agent.grok_agentic:detect_specialist  (src/agent/grok_agentic.py:209-216)
  209| def detect_specialist(text: str) -> Optional[str]:
  210|     """Return specialist key from NL, or None."""
  211|     body = strip_product_prefix(text)
  212|     lower = body.lower()
  213|     for pattern, key in _SPECIALIST_ALIASES:
  214|         if re.search(pattern, lower):
  215|             return key
  216|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- agent.agent_core:AgentCore._turn_goal  src/agent/agent_core.py:213  `def _turn_goal(self, raw: str, body: str, intent_key: str, t0: float) -> str:`  - Run OpsDoctor / CampaignRunner via GoalLoop.
- agent.agent_core:AgentCore._parse_skip  src/agent/agent_core.py:287  `def _parse_skip(self, text: str) -> set:`
- agent.agent_core:AgentCore._extract_metrics  src/agent/agent_core.py:295  `def _extract_metrics(self, results: List[Tuple[str, Any]]) -> dict:`
- agent.agent_core:AgentCore._derive_outcome  src/agent/agent_core.py:305  `def _derive_outcome(self, steps) -> str:`
- agent.agent_core:AgentCore._build_summary  src/agent/agent_core.py:317  `def _build_summary(self, results: List[Tuple[str, Any]], outcome: str) -> str:`
- agent.tool_planner:ArgFiller.fill  src/agent/tool_planner.py:64  `def fill(`  - Returns {"args": dict, "clarify": str | None}.
- agent.executor:Executor.dispatch  src/agent/executor.py:57  `def dispatch(self, tool_name: str, args: dict, confirmed: bool = False) -> Any:`  - Dispatch a tool call.
- agent.executor:Executor.dispatch_denied  src/agent/executor.py:129  `def dispatch_denied(self, tool_name: str, args: dict) -> None:`  - Record a denied write-tool confirmation in state + audit.
- agent.audit:AuditLogger.write_session_summary  src/agent/audit.py:97  `def write_session_summary(`
TRIVIAL (omitted, <= 4 lines): list_specialists, AgentCore._reply, AgentState.add_message, ChartSeries.end

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.classify[4], ?.save[7], ?.search[4]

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


============================== PACKET C-0010 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0010 (tier C) - root agent.groq_client:_load_dotenv
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.groq_client] (authority: src/agent/groq_client.py module docstring; CLAUDE.md 4 (.env never read by assistants - runtime reads are the client's own job))
  - Agent-tier Groq client for post-run reasoning (findings synthesizer); distinct from config_layer.llm_inference_client.llm_chat (BitNet-local, hot-path).
  - stdlib urllib only; circuit-breaker on consecutive failures; empty-string fallback so callers degrade gracefully; JSONL request log at logs/agent_llm_requests.jsonl, REDACTED.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_dotenv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.groq_client:_load_dotenv  (src/agent/groq_client.py:42-64)
   42| def _load_dotenv(start: Path = Path(__file__).resolve()) -> None:
   43|     """Walk up from *start* until a .env file is found; inject KEY=VALUE pairs
   44|     into os.environ without overwriting vars already set in the process env."""
   45|     for parent in [start, *start.parents]:
   46|         dotenv = parent / ".env"
   47|         if dotenv.is_file():
   48|             try:
   49|                 for raw in dotenv.read_text(encoding="utf-8").splitlines():
   50|                     line = raw.strip()
   51|                     if not line or line.startswith("#"):
   52|                         continue
   53|                     line = line.removeprefix("export").strip()
   54|                     if "=" not in line:
   55|                         continue
   56|                     key, _, val = line.partition("=")
   57|                     key = key.strip()
   58|                     val = val.split("#")[0].strip().strip("\"'")
   59|                     if key and key not in os.environ:
   60|                         os.environ[key] = val
   61|                 logger.debug("Loaded .env from %s", dotenv)
   62|             except Exception as exc:
   63|                 logger.debug("Could not load .env at %s: %s", dotenv, exc)
   64|             return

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


============================== PACKET C-0014 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0014 (tier C) - root agent.modes.copilot_mode:_advise_resize
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.modes.copilot_mode] (authority: src/agent/modes/copilot_mode.py module docstring; agent-reference.md 2, 3.3)
  - Every copilot tool is READ-ONLY; the copilot never places or cancels trades. UltronRiskGate remains the final pre-execution authority.
  - Tools: engine.run, fusion.explain, planner.plan, risk.check, advise.veto, advise.resize, collector.tail (advise.* only recommend).
  [agent.tool_registry] (authority: src/agent/tool_registry.py module docstring; agent-reference.md 3, 11)
  - REGISTRY is the global dict name -> ToolSpec; @register_tool registers a handler; get_tool(name) resolves it; get_schema_text() renders TOOL_SCHEMA for LLM prompts.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _advise_resize -> register_tool
- Called from: agent.modes.copilot_mode:_advise_veto, agent.modes.copilot_mode:_collector_tail, agent.modes.copilot_mode:_engine_run, agent.modes.copilot_mode:_fusion_explain, agent.modes.copilot_mode:_planner_plan

CODE (only these functions are under review; STUBS are context only)
### agent.modes.copilot_mode:_advise_resize  (src/agent/modes/copilot_mode.py:192-211)
  192| def _advise_resize(scores_json: str) -> dict:
  193|     try:
  194|         scores = json.loads(scores_json)
  195|         fusion = float(scores.get("fusion", scores.get("final_score", 0.5)))
  196|         # Simple heuristic: scale factor by fusion quality
  197|         if fusion >= 0.75:
  198|             factor = 1.0
  199|         elif fusion >= 0.6:
  200|             factor = 0.75
  201|         elif fusion >= 0.5:
  202|             factor = 0.5
  203|         else:
  204|             factor = 0.0
  205|         return {
  206|             "suggested_factor": factor,
  207|             "fusion_score": fusion,
  208|             "note": "Apply multiplier to base position size. Operator applies manually.",
  209|         }
  210|     except Exception as exc:
  211|         return {"suggested_factor": 0.5, "error": str(exc)}

### agent.tool_registry:register_tool  (src/agent/tool_registry.py:34-54)
   34| def register_tool(
   35|     name: str,
   36|     description: str = "",
   37|     write: bool = False,
   38|     args_schema: Optional[dict] = None,
   39|     allowlist: bool = True,
   40| ) -> Callable:
   41|     """Decorator to register a function as an agent tool."""
   42|     def decorator(fn: Callable) -> Callable:
   43|         if name in REGISTRY:
   44|             raise ValueError(f"Tool '{name}' already registered")
   45|         REGISTRY[name] = ToolSpec(
   46|             name=name,
   47|             description=description or (fn.__doc__ or "").split("\n")[0].strip(),
   48|             args_schema=args_schema or {},
   49|             handler=fn,
   50|             write=write,
   51|             allowlist=allowlist,
   52|         )
   53|         return fn
   54|     return decorator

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


============================== PACKET C-0015 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0015 (tier C) - root agent.modes.findings_mode:_findings_synthesize
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.registry] (authority: docs/reference/control-plane.md Components; CLAUDE.md 3.3 (CommandSpec: name / category / argv template / params); docs/reference/cli-matrix.md (generated from the registry))
  - CommandSpec entries drive the UI and the CLI matrix; the command line built for a run must follow the spec argv template with caller-supplied params merged over declared defaults.
  - docs/reference/cli-matrix.md is auto-generated from the registry and is authoritative for how to run a command.
  [agent.findings_synthesizer] (authority: src/agent/findings_synthesizer.py module docstring; src/agent/modes/findings_mode.py docstring)
  - Pulls run record + log tails + a relevant source slice, sends a REDACTED prompt to GroqClient, appends a structured finding to logs/agent_findings.jsonl. Invoked on demand by findings.synthesize only (no background poller).
  - findings.synthesize is write=True (appends a line) and inherits the Executor confirm-gate; findings.list_recent / explain are read-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _findings_synthesize -> synthesize_finding -> _now_iso -> _append_finding -> _load_run_record -> _tail_text -> _resolve_script_path -> command_map
- Called from: control_plane.jobs:JobManager.__init__, control_plane.server:create_handler

CODE (only these functions are under review; STUBS are context only)
### agent.findings_synthesizer:synthesize_finding  (src/agent/findings_synthesizer.py:173-282)
  173| def synthesize_finding(run_id: str) -> dict:
  174|     """
  175|     Produce a finding for one run and append it to logs/agent_findings.jsonl.
  176| 
  177|     Always returns a dict (even when synthesis is unavailable). Never raises.
  178|     """
  179|     if not run_id or not isinstance(run_id, str):
  180|         finding = {
  181|             "ts": _now_iso(), "run_id": str(run_id), "status": "invalid_input",
  182|             "summary": "", "anomalies": [], "recommended_next": [],
  183|             "error": "run_id must be a non-empty string",
  184|         }
  185|         _append_finding(finding)
  186|         return finding
  187| 
  188|     # Load run record
  189|     run = _load_run_record(run_id)
  190|     if run is None:
  191|         finding = {
  192|             "ts": _now_iso(), "run_id": run_id, "status": "run_not_found",
  193|             "summary": "", "anomalies": [], "recommended_next": [],
  194|             "error": f"No run record found for run_id={run_id}",
  195|         }
  196|         _append_finding(finding)
  197|         return finding
  198| 
  199|     # Pull config for caps
  200|     try:
  201|         from config_layer.production_config import get_prod_section
  202|         agent_cfg = get_prod_section("agent")
  203|     except Exception as exc:
  204|         raise ConfigKeyMissingError(
  205|             ["agent"], section="<root>", consumer="findings_synthesizer",
  206|         ) from exc
  207|     findings_cfg = require_section(agent_cfg, "findings", consumer="findings_synthesizer")
  208|     if not require(findings_cfg, "enabled", section_name="agent.findings", consumer="findings_synthesizer"):
  209|         finding = {
  210|             "ts": _now_iso(), "run_id": run_id, "status": "disabled_in_config",
  211|             "summary": "", "anomalies": [], "recommended_next": [],
  212|             "error": "agent.findings.enabled=false",
  213|         }
  214|         _append_finding(finding)
  215|         return finding
  216| 
  217|     log_tail_lines = int(require(
  218|         findings_cfg, "log_tail_lines",
  219|         section_name="agent.findings", consumer="findings_synthesizer",
  220|     ))
  221|     max_source_chars = int(require(
  222|         findings_cfg, "max_source_chars",
  223|         section_name="agent.findings", consumer="findings_synthesizer",
  224|     ))
  225|     groq_cfg = require_section(agent_cfg, "groq", consumer="findings_synthesizer")
  226|     model_name = require(
  227|         groq_cfg, "model", section_name="agent.groq", consumer="findings_synthesizer",
  228|     )
  229| 
  230|     # Gather context
  231|     log_paths = run.get("log_paths") or {}
  232|     stdout_tail = _tail_text(log_paths.get("stdout"), log_tail_lines)
  233|     stderr_tail = _tail_text(log_paths.get("stderr"), log_tail_lines)
  234| 
  235|     script_path = _resolve_script_path(run)
  236|     src_head, src_tail = _source_slice(script_path, max_source_chars)
  237| 
  238|     prompt = _build_prompt(run, stdout_tail, stderr_tail, src_head, src_tail)
  239|     system = (
  240|         "Be terse, technical, and concrete. Anomalies must reference specific "
  241|         "stderr lines, exit codes, or args. Recommended_next must reference "
  242|         "real CRT command IDs (e.g. data.prepare_data, training.auto_train)."
  243|     )
  244| 
  245|     # Call Groq
  246|     from agent.groq_client import GroqClient
  247|     client = GroqClient()
  248|     t0 = time.monotonic()
  249|     response = client.chat(prompt=prompt, system=system, max_tokens=1024)
  250|     latency_ms = int((time.monotonic() - t0) * 1000)
  251| 
  252|     if not response:
  253|         finding = {
  254|             "ts": _now_iso(), "run_id": run_id,
  255|             "command_id": run.get("command_id"), "status": "synthesis_unavailable",
  256|             "summary": "", "anomalies": [], "recommended_next": [],
  257|             "prompt_hash": _hash16(prompt),
  258|             "response_hash": None,
  259|             "model": model_name,
  260|             "latency_ms": latency_ms,
  261|             "error": "Groq client returned empty (key missing, circuit open, or network)",
  262|         }
  263|         _append_finding(finding)
  264|         return finding
  265| 
  266|     parsed = _parse_json_object(response)
  267|     finding = {
  268|         "ts": _now_iso(),
  269|         "run_id": run_id,
  270|         "command_id": run.get("command_id"),
  271|         "status": run.get("status"),
  272|         "summary": str(parsed.get("summary", "")).strip()[:1000],
  273|         "anomalies": [str(a)[:300] for a in (parsed.get("anomalies") or [])][:10],
  274|         "recommended_next": [str(r)[:300] for r in (parsed.get("recommended_next") or [])][:10],
  275|         "prompt_hash": _hash16(prompt),
  276|         "response_hash": _hash16(response),
  277|         "model": model_name,
  278|         "latency_ms": latency_ms,
  279|         "error": None if parsed else "LLM returned non-JSON or malformed JSON",
  280|     }
  281|     _append_finding(finding)
  282|     return finding

### agent.findings_synthesizer:_load_run_record  (src/agent/findings_synthesizer.py:85-109)
   85| def _load_run_record(run_id: str) -> dict | None:
   86|     """
   87|     Locate a run record JSON in results/{INSTRUMENT}/*.json by run_id.
   88|     Falls back to legacy logs/control_plane/runs/{run_id}.json.
   89|     """
   90|     root = Path("D:/Tradelatest")
   91|     for results_dir in [root / "results", Path("results")]:
   92|         if not results_dir.exists():
   93|             continue
   94|         for jf in results_dir.glob(f"**/*{run_id[:8]}*.json"):
   95|             try:
   96|                 payload = json.loads(jf.read_text(encoding="utf-8"))
   97|                 if payload.get("_run_record") and payload.get("run_id", "").startswith(run_id[:8]):
   98|                     return payload
   99|             except Exception:
  100|                 continue
  101|     # Legacy
  102|     for legacy in [root / "logs/control_plane/runs", Path("logs/control_plane/runs")]:
  103|         legacy_file = legacy / f"{run_id}.json"
  104|         if legacy_file.exists():
  105|             try:
  106|                 return json.loads(legacy_file.read_text(encoding="utf-8"))
  107|             except Exception:
  108|                 continue
  109|     return None

### agent.findings_synthesizer:_tail_text  (src/agent/findings_synthesizer.py:45-57)
   45| def _tail_text(path: str | None, lines: int) -> str:
   46|     if not path:
   47|         return ""
   48|     p = Path(path)
   49|     if not p.exists() or not p.is_file():
   50|         return ""
   51|     try:
   52|         with open(p, "r", encoding="utf-8", errors="replace") as f:
   53|             buf = f.readlines()
   54|         return "".join(buf[-lines:])
   55|     except Exception as exc:
   56|         logger.debug("tail %s failed: %s", path, exc)
   57|         return ""

### agent.findings_synthesizer:_resolve_script_path  (src/agent/findings_synthesizer.py:285-304)
  285| def _resolve_script_path(run: dict) -> str | None:
  286|     """
  287|     Best-effort: find the script source for this run.
  288|     Priority: command_line[1] (path arg) → registry lookup by command_id.
  289|     """
  290|     cmd_line = run.get("command_line") or []
  291|     if isinstance(cmd_line, list) and len(cmd_line) >= 2:
  292|         candidate = str(cmd_line[1])
  293|         # Skip the Python executable; the second positional is usually the script
  294|         if candidate.endswith(".py") or "scripts" in candidate or "/src/" in candidate or "\\src\\" in candidate:
  295|             return candidate
  296|     # Registry fallback
  297|     try:
  298|         from control_plane.registry import command_map, core_command_specs
  299|         spec = command_map(core_command_specs()).get(run.get("command_id", ""))
  300|         if spec is not None:
  301|             return spec.script
  302|     except Exception:
  303|         pass
  304|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- agent.findings_synthesizer:_source_slice  src/agent/findings_synthesizer.py:60  `def _source_slice(script_path: str | None, max_chars: int) -> tuple[str, str]:`  - Return (head, tail) text from a script file — head=first 200 lines,
- agent.findings_synthesizer:_build_prompt  src/agent/findings_synthesizer.py:118  `def _build_prompt(`  - Compact diagnostic prompt — explicit JSON output contract.
- agent.groq_client:GroqClient.__init__  src/agent/groq_client.py:155  `def __init__(self, cfg: dict | None = None):`
- agent.findings_synthesizer:_hash16  src/agent/findings_synthesizer.py:41  `def _hash16(s: str) -> str:`
- agent.findings_synthesizer:_parse_json_object  src/agent/findings_synthesizer.py:158  `def _parse_json_object(text: str) -> dict:`  - Extract first JSON object from LLM reply. Tolerant of leading prose.
- agent.groq_client:GroqClient.chat  src/agent/groq_client.py:184  `def chat(self, prompt: str, system: str = "", max_tokens: int | None = None) -> str:`
- control_plane.registry:core_command_specs  src/control_plane/registry.py:206  `def core_command_specs() -> tuple[CommandSpec, ...]:`
TRIVIAL (omitted, <= 4 lines): _findings_synthesize, _now_iso, _append_finding, command_map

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


============================== PACKET C-0017 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0017 (tier C) - root agent.modes.findings_mode:_findings_explain
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.findings_synthesizer] (authority: src/agent/findings_synthesizer.py module docstring; src/agent/modes/findings_mode.py docstring)
  - Pulls run record + log tails + a relevant source slice, sends a REDACTED prompt to GroqClient, appends a structured finding to logs/agent_findings.jsonl. Invoked on demand by findings.synthesize only (no background poller).
  - findings.synthesize is write=True (appends a line) and inherits the Executor confirm-gate; findings.list_recent / explain are read-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _findings_explain -> explain -> list_recent
- Called from: agent.modes.findings_mode:_findings_list_recent

CODE (only these functions are under review; STUBS are context only)
### agent.findings_synthesizer:explain  (src/agent/findings_synthesizer.py:331-336)
  331| def explain(run_id: str) -> dict | None:
  332|     """Return the most recent finding for a given run_id, or None."""
  333|     for f in list_recent(limit=500):
  334|         if f.get("run_id", "").startswith(run_id[:8]):
  335|             return f
  336|     return None

### agent.findings_synthesizer:list_recent  (src/agent/findings_synthesizer.py:307-328)
  307| def list_recent(limit: int = 10) -> list[dict]:
  308|     """Return the most recent N findings from logs/agent_findings.jsonl."""
  309|     p = Path(_FINDINGS_LOG)
  310|     if not p.exists():
  311|         return []
  312|     try:
  313|         with open(p, "r", encoding="utf-8") as f:
  314|             lines = f.readlines()
  315|     except Exception:
  316|         return []
  317|     out: list[dict] = []
  318|     for line in reversed(lines):
  319|         line = line.strip()
  320|         if not line:
  321|             continue
  322|         try:
  323|             out.append(json.loads(line))
  324|         except Exception:
  325|             continue
  326|         if len(out) >= limit:
  327|             break
  328|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
TRIVIAL (omitted, <= 4 lines): _findings_explain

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


============================== PACKET C-0019 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0019 (tier C) - root agent.modes.log_query_mode:_log_get_run
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.log_query] (authority: src/agent/log_query.py and agent/modes/log_query_mode.py module docstrings)
  - Agent-readable query layer over the execution memory: logs/index/{run,instrument,trade}_index.jsonl with logs/run_{RUN_ID}/{instr}/{instr}_fusion.jsonl as primary source of truth.
  - log.get_run / log.get_trade / log.query are write=False; if log_query is not importable, handlers return an error dict rather than raising.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _log_get_run -> get_run -> _iter_jsonl
- Called from: agent.log_query:get_instrument, agent.log_query:get_trade, agent.log_query:query

CODE (only these functions are under review; STUBS are context only)
### agent.modes.log_query_mode:_log_get_run  (src/agent/modes/log_query_mode.py:39-45)
   39| def _log_get_run(run_id: str) -> dict:
   40|     if not _LQ_AVAILABLE:
   41|         return {"status": "error", "error": "log_query module not available"}
   42|     result = _log_query.get_run(run_id)
   43|     if result is None:
   44|         return {"status": "not_found", "run_id": run_id}
   45|     return result

### agent.log_query:get_run  (src/agent/log_query.py:146-161)
  146| def get_run(run_id: str) -> Optional[dict]:
  147|     """
  148|     Return the run index record for *run_id*, or ``None`` if not found.
  149| 
  150|     Reads ``logs/index/run_index.jsonl`` only — no file scanning.
  151| 
  152|     Returns the most recent entry when the same run_id appears more than once
  153|     (can happen if BacktestRunner is instantiated multiple times in one process).
  154|     """
  155|     if not run_id:
  156|         return None
  157|     result = None
  158|     for rec in _iter_jsonl(_RUN_INDEX_PATH):
  159|         if rec.get("run_id") == run_id:
  160|             result = rec  # keep latest
  161|     return result

### agent.log_query:_iter_jsonl  (src/agent/log_query.py:50-68)
   50| def _iter_jsonl(path: Path) -> Iterator[dict]:
   51|     """
   52|     Stream JSONL records one at a time.
   53|     Skips blank lines and malformed JSON. Never raises.
   54|     """
   55|     if not path.is_file():
   56|         return
   57|     try:
   58|         with path.open("r", encoding="utf-8") as fh:
   59|             for line in fh:
   60|                 line = line.strip()
   61|                 if not line:
   62|                     continue
   63|                 try:
   64|                     yield json.loads(line)
   65|                 except json.JSONDecodeError:
   66|                     continue
   67|     except OSError:
   68|         return
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.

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


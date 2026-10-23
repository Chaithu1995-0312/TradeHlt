
============================== PACKET C-0001 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0001 (tier C) - root agent.cli:main
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.agent_core] (authority: src/agent/agent_core.py module docstring; agent-reference.md 10)
  - Per turn: strip "Ask GrokAgenticAI" prefix and detect specialist; IntentRouter classifies; specialist intents (OpsDoctor / CampaignRunner) go to GoalLoop; legacy intents go to the PlanCompiler linear plan; write tools pause for y/N; session summary + intent log written on close.
  [agent.tool_planner] (authority: src/agent/tool_planner.py module docstring)
  - ArgFiller uses the LLM only to fill missing REQUIRED args for a single ToolStep from conversation context; it is not asked to pick tools or order.
  - LLM contract: {"args": {...}, "clarify": null} or {"args": {}, "clarify": "<question>"}.
  [agent.goal_loop] (authority: src/agent/goal_loop.py module docstring)
  - GoalLoop runs a specialist AgentGoal under the existing Executor fences: seed recipe -> dispatch (allowlist / path / confirm) -> observe -> Mode-B branch (campaign) -> stop on success / fail_fast / max_steps.
  - The LLM never chooses arbitrary tools (Mode D forbidden).
  [agent.grok_agentic] (authority: src/agent/grok_agentic.py module docstring)
  - Registry of specialist agents differentiated by goal + tool allowlist: OpsDoctor (read-only diagnosis), CampaignRunner (tune -> validate -> confirm-promote -> backtest), TruthJanitor (hygiene pack). Planning stays bounded: seed recipes + optional branch tables.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AgentCore._turn_goal -> extract_instruments -> build_goal -> GoalLoop.__init__ -> ArgFiller.fill [i] -> _extract_json -> AgentCore._llm_chat [i] -> AuditLogger.write_session_summary [i]
- Called from: agent.agent_core:AgentCore.turn, agent.intent_router:IntentRouter._llm_classify, agent.modes.copilot_mode:_advise_veto, tools.tv_forensic.ui_fallback:fill_react_input

CODE (only these functions are under review; STUBS are context only)
### agent.agent_core:AgentCore._turn_goal  (src/agent/agent_core.py:213-277)
  213|     def _turn_goal(self, raw: str, body: str, intent_key: str, t0: float) -> str:
  214|         """Run OpsDoctor / CampaignRunner via GoalLoop."""
  215|         from agent.tool_registry import REGISTRY
  216|         from .grok_agentic import extract_instruments
  217| 
  218|         specialist_key = INTENT_TO_SPECIALIST[intent_key]
  219|         instruments = extract_instruments(body) or extract_instruments(raw)
  220|         goal = build_goal(
  221|             specialist_key,
  222|             objective=body,
  223|             instruments=instruments,
  224|             context={
  225|                 "include_promote": "promot" in body.lower(),
  226|                 "include_backtest": not any(
  227|                     p in body.lower() for p in ("skip backtest", "no backtest")
  228|                 ),
  229|             },
  230|         )
  231|         self.state.mode_context["goal"] = goal.to_dict()
  232|         print(
  233|             f"\n{PRODUCT_NAME}/{goal.specialist}: goal_id={goal.goal_id} "
  234|             f"kind={goal.kind} instruments={goal.instruments or ['—']}"
  235|         )
  236| 
  237|         def _fill(tool_name: str, schema: dict, base_args: dict) -> dict:
  238|             return self.arg_filler.fill(
  239|                 tool_name=tool_name,
  240|                 args_schema=schema,
  241|                 current_args=dict(base_args),
  242|                 conversation=self.state.messages,
  243|             )
  244| 
  245|         def _schema(tool_name: str) -> Optional[dict]:
  246|             spec = REGISTRY.get(tool_name)
  247|             return spec.args_schema if spec else None
  248| 
  249|         loop = GoalLoop(
  250|             dispatch=self.executor.dispatch,
  251|             dispatch_denied=self.executor.dispatch_denied,
  252|             fill_args=_fill,
  253|             get_tool_schema=_schema,
  254|         )
  255|         gr = loop.run(goal)
  256| 
  257|         # Enrich incident pack with prior metrics if last step was pack-only
  258|         total_ms = int((time.monotonic() - t0) * 1000)
  259|         metrics = dict(gr.metrics)
  260|         metrics["goal_id"] = goal.goal_id
  261|         metrics["specialist"] = goal.specialist
  262|         metrics["product"] = PRODUCT_NAME
  263| 
  264|         self.audit.write_session_summary(
  265|             session_id=self.state.session_id,
  266|             plan_id=self.state.plan_id,
  267|             intent=raw,
  268|             intent_key=intent_key,
  269|             mode=self.state.mode,
  270|             plan_steps=gr.steps_run,
  271|             outcome=gr.outcome,
  272|             metrics=metrics,
  273|             write_confirmed=gr.write_confirmed,
  274|             total_latency_ms=total_ms,
  275|             _ctx={"goal_id": goal.goal_id, "specialist": goal.specialist, "product": PRODUCT_NAME},
  276|         )
  277|         return self._reply(gr.summary)

### agent.grok_agentic:extract_instruments  (src/agent/grok_agentic.py:219-233)
  219| def extract_instruments(text: str) -> List[str]:
  220|     """Best-effort instrument tokens (A-Z + optional USDT/USD suffix)."""
  221|     found = re.findall(
  222|         r"\b([A-Z]{2,10}(?:USDT|USD|EUR|GBP|JPY)?)\b",
  223|         text.upper(),
  224|     )
  225|     # Drop common English false positives
  226|     stop = {"ASK", "RUN", "THE", "FOR", "AND", "UNTIL", "WITH", "FROM", "JSON", "CSV", "API"}
  227|     out = []
  228|     for tok in found:
  229|         if tok in stop:
  230|             continue
  231|         if tok not in out:
  232|             out.append(tok)
  233|     return out

### agent.grok_agentic:build_goal  (src/agent/grok_agentic.py:236-258)
  236| def build_goal(
  237|     specialist_key: str,
  238|     objective: str,
  239|     *,
  240|     instruments: Optional[List[str]] = None,
  241|     context: Optional[dict] = None,
  242| ) -> AgentGoal:
  243|     spec = SPECIALISTS[specialist_key]
  244|     goal_id = f"ga_{spec.key}_{int(time.time())}_{uuid.uuid4().hex[:6]}"
  245|     return AgentGoal(
  246|         goal_id=goal_id,
  247|         kind=spec.goal_kind,
  248|         objective=objective,
  249|         agent_name=PRODUCT_NAME,
  250|         specialist=spec.display_name,
  251|         instruments=list(instruments or []),
  252|         success=list(spec.default_success),
  253|         fail_fast=list(spec.default_fail_fast),
  254|         autonomy=spec.autonomy,
  255|         max_steps=spec.max_steps,
  256|         seed_intent=spec.seed_intent,
  257|         context=dict(context or {}),
  258|     )

### agent.goal_loop:GoalLoop.__init__  (src/agent/goal_loop.py:56-69)
   56|     def __init__(
   57|         self,
   58|         *,
   59|         dispatch: DispatchFn,
   60|         dispatch_denied: DeniedFn,
   61|         fill_args: FillArgsFn,
   62|         confirm_fn: Optional[ConfirmFn] = None,
   63|         get_tool_schema: Callable[[str], Optional[dict]],
   64|     ):
   65|         self._dispatch = dispatch
   66|         self._dispatch_denied = dispatch_denied
   67|         self._fill_args = fill_args
   68|         self._confirm_fn = confirm_fn
   69|         self._get_tool_schema = get_tool_schema

### agent.tool_planner:ArgFiller.fill  (src/agent/tool_planner.py:64-110)
   64|     def fill(
   65|         self,
   66|         tool_name: str,
   67|         args_schema: dict,
   68|         current_args: dict,
   69|         conversation: List[dict],
   70|     ) -> Dict[str, Any]:
   71|         """
   72|         Returns {"args": dict, "clarify": str | None}.
   73|         "args"    : merged current_args + LLM-filled values
   74|         "clarify" : question to surface to user (if LLM can't infer an arg)
   75|         """
   76|         required_missing = [
   77|             k for k, v in args_schema.items()
   78|             if v.get("required") and k not in current_args
   79|         ]
   80|         if not required_missing:
   81|             return {"args": current_args, "clarify": None}
   82| 
   83|         schema_lines = "\n".join(
   84|             f"  {k}: {v.get('type','any')} — {v.get('desc','')}"
   85|             for k, v in args_schema.items()
   86|             if k in required_missing
   87|         )
   88|         user_msg = (
   89|             f"Tool: {tool_name}\n"
   90|             f"Missing required arguments:\n{schema_lines}\n\n"
   91|             "Extract these from the conversation. "
   92|             'Respond ONLY with JSON: {"args": {...}, "clarify": null}'
   93|         )
   94| 
   95|         messages = [{"role": "system", "content": _SYSTEM_PROMPT}]
   96|         messages.extend(conversation[-4:])
   97|         messages.append({"role": "user", "content": user_msg})
   98| 
   99|         raw = self._llm_chat(messages, max_tokens=128, temperature=0.0)
  100|         if not raw:
  101|             logger.warning("ArgFiller: empty LLM response for '%s'", tool_name)
  102|             return {"args": current_args, "clarify": None}
  103| 
  104|         parsed = _extract_json(raw)
  105|         if not parsed:
  106|             logger.warning("ArgFiller: JSON parse failed for '%s': %s", tool_name, raw[:80])
  107|             return {"args": current_args, "clarify": None}
  108| 
  109|         merged = {**parsed.get("args", {}), **current_args}
  110|         return {"args": merged, "clarify": parsed.get("clarify")}

### agent.tool_planner:_extract_json  (src/agent/tool_planner.py:32-52)
   32| def _extract_json(text: str) -> Optional[dict]:
   33|     """Extract first balanced JSON object from text. Handles trailing commas."""
   34|     depth, start = 0, -1
   35|     for i, ch in enumerate(text):
   36|         if ch == "{":
   37|             if depth == 0:
   38|                 start = i
   39|             depth += 1
   40|         elif ch == "}":
   41|             depth -= 1
   42|             if depth == 0 and start >= 0:
   43|                 fragment = text[start: i + 1]
   44|                 try:
   45|                     return json.loads(fragment)
   46|                 except json.JSONDecodeError:
   47|                     cleaned = re.sub(r",\s*([}\]])", r"\1", fragment)
   48|                     try:
   49|                         return json.loads(cleaned)
   50|                     except Exception:
   51|                         return None
   52|     return None

### agent.audit:AuditLogger.write_session_summary  (src/agent/audit.py:97-129)
   97|     def write_session_summary(
   98|         self,
   99|         *,
  100|         session_id: str,
  101|         plan_id: Optional[str],
  102|         intent: str,
  103|         intent_key: Optional[str],
  104|         mode: Optional[str],
  105|         plan_steps: List[str],
  106|         outcome: str,
  107|         metrics: dict,
  108|         write_confirmed: bool,
  109|         total_latency_ms: int,
  110|         _ctx: Optional[dict] = None,
  111|     ) -> None:
  112|         record = {
  113|             "ts": _now_iso(),
  114|             "session_id": session_id,
  115|             "plan_id": plan_id,
  116|             "intent": intent,
  117|             "intent_key": intent_key,
  118|             "mode": mode,
  119|             "plan_steps": plan_steps,
  120|             "outcome": outcome,
  121|             "metrics": metrics,
  122|             "write_confirmed": write_confirmed,
  123|             "total_latency_ms": total_latency_ms,
  124|         }
  125|         if _ctx is not None:
  126|             record["_ctx"] = _ctx
  127|         _append(self.audit_path, record)
  128|         _append(self.intent_path, record)
  129|         logger.debug("Session summary: %s → %s (%dms)", session_id, outcome, total_latency_ms)
STUBS (callees outside this flow - signature + first docstring line only)
- agent.agent_core:AgentCore._reply  src/agent/agent_core.py:281  `def _reply(self, msg: str) -> str:`
- config_layer.llm_inference_client:llm_chat  src/config_layer/llm_inference_client.py:185  `def llm_chat(`  - Multi-turn chat with the local inference server, with Groq fallback.
- agent.audit:_now_iso  src/agent/audit.py:38  `def _now_iso() -> str:`
- agent.audit:_append  src/agent/audit.py:42  `def _append(path: str, record: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): AgentCore._llm_chat

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
agent.goal.AgentGoal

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


============================== PACKET C-0002 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0002 (tier C) - root agent.cli:main
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.agent_core] (authority: src/agent/agent_core.py module docstring; agent-reference.md 10)
  - Per turn: strip "Ask GrokAgenticAI" prefix and detect specialist; IntentRouter classifies; specialist intents (OpsDoctor / CampaignRunner) go to GoalLoop; legacy intents go to the PlanCompiler linear plan; write tools pause for y/N; session summary + intent log written on close.
  [agent.executor] (authority: src/agent/executor.py module docstring; agent-reference.md 6, 9)
  - Safety layers applied in order: (1) allowlist - tool must be in REGISTRY with allowlist=True or listed in write_tools_enabled; (2) path guard - write-tool args must not reference paths outside configs/production/, logs/, results/; (3) confirm gate - write=True tools return PendingConfirmation until the operator answers y/N.
  - An audit record is written for every dispatch (success, fail, denied, refused).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _now_iso -> _append [i] -> AgentCore._parse_skip [i] -> AgentCore._extract_metrics [i] -> AgentCore._derive_outcome [i] -> AgentCore._build_summary [i] -> Executor.dispatch [i] -> Executor._refuse
- Called from: agent.agent_core:AgentCore.turn, agent.audit:AuditLogger.write_session_summary, agent.audit:AuditLogger.write_step

CODE (only these functions are under review; STUBS are context only)
### agent.agent_core:AgentCore._parse_skip  (src/agent/agent_core.py:287-293)
  287|     def _parse_skip(self, text: str) -> set:
  288|         skip = set()
  289|         t = text.lower()
  290|         for phrases, tool in _SKIP_RULES:
  291|             if any(p in t for p in phrases):
  292|                 skip.add(tool)
  293|         return skip

### agent.agent_core:AgentCore._extract_metrics  (src/agent/agent_core.py:295-303)
  295|     def _extract_metrics(self, results: List[Tuple[str, Any]]) -> dict:
  296|         metrics: Dict[str, Any] = {}
  297|         for _, res in results:
  298|             if isinstance(res, dict):
  299|                 for k in ("fitness", "trades", "win_rate", "drawdown",
  300|                           "max_drawdown_pct", "expectancy_rr", "approved_trades"):
  301|                     if k in res:
  302|                         metrics[k] = res[k]
  303|         return metrics

### agent.agent_core:AgentCore._derive_outcome  (src/agent/agent_core.py:305-315)
  305|     def _derive_outcome(self, steps) -> str:
  306|         outcomes = [tc.outcome for tc in self.state.tool_calls[-len(steps):]]
  307|         if not outcomes:
  308|             return "no_op"
  309|         if "denied" in outcomes:
  310|             return "denied"
  311|         if all(o == "success" for o in outcomes):
  312|             return "success"
  313|         if any(o == "success" for o in outcomes):
  314|             return "partial"
  315|         return "fail"

### agent.agent_core:AgentCore._build_summary  (src/agent/agent_core.py:317-324)
  317|     def _build_summary(self, results: List[Tuple[str, Any]], outcome: str) -> str:
  318|         completed = [tool for tool, _ in results]
  319|         if not completed:
  320|             return f"No steps completed. Session {self.state.session_id}."
  321|         return (
  322|             f"Completed [{outcome}]: {' → '.join(completed)}. "
  323|             f"Session {self.state.session_id}."
  324|         )

### agent.executor:Executor.dispatch  (src/agent/executor.py:57-127)
   57|     def dispatch(self, tool_name: str, args: dict, confirmed: bool = False) -> Any:
   58|         """
   59|         Dispatch a tool call.
   60| 
   61|         Returns:
   62|           - PendingConfirmation  if write=True and not confirmed
   63|           - "REFUSED: <reason>"  if path guard or allowlist blocks
   64|           - tool result (any)    on success
   65|         """
   66|         from agent.tool_registry import REGISTRY
   67|         from agent.state import ToolCall
   68| 
   69|         if tool_name not in REGISTRY:
   70|             return self._refuse(tool_name, args, f"unknown tool '{tool_name}'")
   71| 
   72|         spec = REGISTRY[tool_name]
   73| 
   74|         # 1. Allowlist check for non-default tools
   75|         if not spec.allowlist and tool_name not in self._write_enabled:
   76|             return self._refuse(tool_name, args, "not in write_tools_enabled config")
   77| 
   78|         # 2. Path guard on write tools
   79|         if spec.write:
   80|             for v in args.values():
   81|                 if isinstance(v, str) and ("/" in v or "\\" in v):
   82|                     if not _path_allowed(v):
   83|                         return self._refuse(
   84|                             tool_name, args,
   85|                             f"path '{v}' outside allowed write roots (configs/production/, logs/, results/)"
   86|                         )
   87| 
   88|         # 3. Confirm gate
   89|         if spec.write and not confirmed:
   90|             preview = (
   91|                 f"  Tool   : {spec.name}\n"
   92|                 f"  Args   : {args}\n"
   93|                 f"  Impact : {spec.description}\n"
   94|                 f"  [WRITE — requires confirmation]"
   95|             )
   96|             return PendingConfirmation(tool=tool_name, args=args, preview=preview)
   97| 
   98|         # 4. Execute
   99|         t0 = time.monotonic()
  100|         result, outcome, error = None, "success", None
  101|         try:
  102|             result = spec.handler(**args)
  103|         except Exception as exc:
  104|             outcome, error = "fail", str(exc)
  105|             logger.error("Tool %s failed: %s", tool_name, exc)
  106|         latency_ms = int((time.monotonic() - t0) * 1000)
  107| 
  108|         tc = ToolCall(tool=tool_name, args=args, result=result,
  109|                       outcome=outcome, latency_ms=latency_ms, error=error)
  110|         self.state.tool_calls.append(tc)
  111|         self.audit.write_step(
  112|             session_id=self.state.session_id,
  113|             plan_id=self.state.plan_id,
  114|             step_index=self._step_index,
  115|             mode=self.state.mode,
  116|             intent_key=self.state.intent_key,
  117|             tool=tool_name,
  118|             args=args,
  119|             result=result,
  120|             write=spec.write,
  121|             confirmed=confirmed if spec.write else None,
  122|             outcome=outcome,
  123|             latency_ms=latency_ms,
  124|             error=error,
  125|         )
  126|         self._step_index += 1
  127|         return result

### agent.executor:Executor._refuse  (src/agent/executor.py:153-174)
  153|     def _refuse(self, tool_name: str, args: dict, reason: str) -> str:
  154|         from agent.state import ToolCall
  155|         logger.warning("Refusing '%s': %s", tool_name, reason)
  156|         tc = ToolCall(tool=tool_name, args=args, outcome="refused", error=reason)
  157|         self.state.tool_calls.append(tc)
  158|         self.audit.write_step(
  159|             session_id=self.state.session_id,
  160|             plan_id=self.state.plan_id,
  161|             step_index=self._step_index,
  162|             mode=self.state.mode,
  163|             intent_key=self.state.intent_key,
  164|             tool=tool_name,
  165|             args=args,
  166|             result=None,
  167|             write=True,
  168|             confirmed=False,
  169|             outcome="refused",
  170|             latency_ms=0,
  171|             error=reason,
  172|         )
  173|         self._step_index += 1
  174|         return f"REFUSED: {reason}"
STUBS (callees outside this flow - signature + first docstring line only)
- agent.executor:_path_allowed  src/agent/executor.py:34  `def _path_allowed(path: str) -> bool:`
- agent.audit:AuditLogger.write_step  src/agent/audit.py:57  `def write_step(`
TRIVIAL (omitted, <= 4 lines): _now_iso, _append

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
agent.state.ToolCall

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


============================== PACKET C-0003 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0003 (tier C) - root agent.cli:main
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.executor] (authority: src/agent/executor.py module docstring; agent-reference.md 6, 9)
  - Safety layers applied in order: (1) allowlist - tool must be in REGISTRY with allowlist=True or listed in write_tools_enabled; (2) path guard - write-tool args must not reference paths outside configs/production/, logs/, results/; (3) confirm gate - write=True tools return PendingConfirmation until the operator answers y/N.
  - An audit record is written for every dispatch (success, fail, denied, refused).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AuditLogger.write_step -> _sha256_short -> _path_allowed [i] -> Executor.dispatch_denied [i]
- Called from: agent.agent_core:AgentCore.turn, agent.executor:Executor._refuse, agent.executor:Executor.dispatch

CODE (only these functions are under review; STUBS are context only)
### agent.audit:AuditLogger.write_step  (src/agent/audit.py:57-95)
   57|     def write_step(
   58|         self,
   59|         *,
   60|         session_id: str,
   61|         plan_id: Optional[str],
   62|         step_index: int,
   63|         mode: Optional[str],
   64|         intent_key: Optional[str],
   65|         tool: str,
   66|         args: dict,
   67|         result: Any,
   68|         write: bool,
   69|         confirmed: Optional[bool],
   70|         outcome: str,
   71|         latency_ms: int,
   72|         error: Optional[str] = None,
   73|         _ctx: Optional[dict] = None,
   74|     ) -> None:
   75|         record = {
   76|             "ts": _now_iso(),
   77|             "session_id": session_id,
   78|             "plan_id": plan_id,
   79|             "step_index": step_index,
   80|             "mode": mode,
   81|             "intent_key": intent_key,
   82|             "tool": tool,
   83|             "args_hash": _sha256_short(args),
   84|             "result_hash": _sha256_short(result) if result is not None else None,
   85|             "write": write,
   86|             "confirmed": confirmed,
   87|             "outcome": outcome,
   88|             "latency_ms": latency_ms,
   89|             "error": error,
   90|         }
   91|         # Phase M: optional execution-memory envelope. Callers that don't pass
   92|         # _ctx continue to work identically — the key is simply absent.
   93|         if _ctx is not None:
   94|             record["_ctx"] = _ctx
   95|         _append(self.audit_path, record)

### agent.executor:Executor.dispatch_denied  (src/agent/executor.py:129-151)
  129|     def dispatch_denied(self, tool_name: str, args: dict) -> None:
  130|         """Record a denied write-tool confirmation in state + audit."""
  131|         from agent.tool_registry import REGISTRY
  132|         from agent.state import ToolCall
  133| 
  134|         spec = REGISTRY.get(tool_name)
  135|         tc = ToolCall(tool=tool_name, args=args, outcome="denied")
  136|         self.state.tool_calls.append(tc)
  137|         self.audit.write_step(
  138|             session_id=self.state.session_id,
  139|             plan_id=self.state.plan_id,
  140|             step_index=self._step_index,
  141|             mode=self.state.mode,
  142|             intent_key=self.state.intent_key,
  143|             tool=tool_name,
  144|             args=args,
  145|             result=None,
  146|             write=True,
  147|             confirmed=False,
  148|             outcome="denied",
  149|             latency_ms=0,
  150|         )
  151|         self._step_index += 1
STUBS (callees outside this flow - signature + first docstring line only)
- agent.audit:_now_iso  src/agent/audit.py:38  `def _now_iso() -> str:`
- agent.audit:_append  src/agent/audit.py:42  `def _append(path: str, record: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): _sha256_short, _path_allowed

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], agent.state.ToolCall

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


============================== PACKET C-0004 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0004 (tier C) - root agent.cli:main
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.agent_core] (authority: src/agent/agent_core.py module docstring; agent-reference.md 10)
  - Per turn: strip "Ask GrokAgenticAI" prefix and detect specialist; IntentRouter classifies; specialist intents (OpsDoctor / CampaignRunner) go to GoalLoop; legacy intents go to the PlanCompiler linear plan; write tools pause for y/N; session summary + intent log written on close.
  [agent.cli] (authority: src/agent/cli.py module docstring; agent-memory.md Entry points)
  - Interactive REPL (python -m src.agent.cli [--resume <session>] [--agent ops_doctor|campaign_runner]); drives AgentCore.turn.
  - Config comes from production JSON key "agent"; soft defaults if absent apply in the CLI only (agent-memory.md contract 4).
  [agent.intent_router] (authority: agent-reference.md 4.1, 4.2)
  - classify(): regex fast path first (confidence 0.85 on match); LLM fallback only if regex missed, accepted only if confidence >= confidence_floor (0.6); otherwise degenerate {mode: None, intent_key: ask_user, confidence: 0.0}.
  - The router returns {mode, intent_key, confidence} and never selects tools.
  [agent.tool_planner] (authority: src/agent/tool_planner.py module docstring)
  - ArgFiller uses the LLM only to fill missing REQUIRED args for a single ToolStep from conversation context; it is not asked to pick tools or order.
  - LLM contract: {"args": {...}, "clarify": null} or {"args": {}, "clarify": "<question>"}.
  [agent.executor] (authority: src/agent/executor.py module docstring; agent-reference.md 6, 9)
  - Safety layers applied in order: (1) allowlist - tool must be in REGISTRY with allowlist=True or listed in write_tools_enabled; (2) path guard - write-tool args must not reference paths outside configs/production/, logs/, results/; (3) confirm gate - write=True tools return PendingConfirmation until the operator answers y/N.
  - An audit record is written for every dispatch (success, fail, denied, refused).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_config -> AgentCore.__init__ -> AuditLogger.__init__ -> Executor.__init__ -> IntentRouter.__init__ -> IntentRouter._load_patterns -> ArgFiller.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.cli:main  (src/agent/cli.py:60-158)
   60| def main() -> None:
   61|     parser = argparse.ArgumentParser(
   62|         description="GrokAgenticAI — multi-agent kitchen REPL (OpsDoctor, CampaignRunner, …)",
   63|     )
   64|     parser.add_argument("--resume", metavar="SESSION_ID", help="Resume a prior session")
   65|     parser.add_argument(
   66|         "--agent",
   67|         metavar="SPECIALIST",
   68|         choices=["ops_doctor", "campaign_runner", "truth_janitor"],
   69|         help="Pin specialist for this session (prefix each turn)",
   70|     )
   71|     parser.add_argument(
   72|         "-c", "--command",
   73|         metavar="TEXT",
   74|         help="Run one shot command then exit (non-interactive)",
   75|     )
   76|     args = parser.parse_args()
   77| 
   78|     config = _load_config()
   79|     if not require(config, "enabled", section_name="agent", consumer="cli"):
   80|         print("Agent disabled in config (agent.enabled=false).")
   81|         sys.exit(0)
   82| 
   83|     from agent.agent_core import AgentCore
   84|     from agent.grok_agentic import PRODUCT_NAME, help_banner, list_specialists
   85|     from agent.state import AgentState
   86| 
   87|     core = AgentCore(config)
   88| 
   89|     if args.resume:
   90|         try:
   91|             core.state = AgentState.load(
   92|                 args.resume,
   93|                 session_dir=require(config, "session_dir", section_name="agent", consumer="cli"),
   94|             )
   95|             print(f"[resumed session {args.resume}]")
   96|         except FileNotFoundError:
   97|             print(f"[session {args.resume} not found — starting fresh]")
   98| 
   99|     print(f"{PRODUCT_NAME}  session={core.state.session_id}")
  100|     specs = ", ".join(s.display_name for s in list_specialists())
  101|     print(f"Specialists: {specs}")
  102|     if args.agent:
  103|         print(f"Pinned agent: {args.agent}")
  104|     print("Say: Ask GrokAgenticAI <goal>  |  help  |  exit")
  105|     print("Examples:")
  106|     print("  Ask GrokAgenticAI OpsDoctor diagnose throughput on BNBUSDT")
  107|     print("  Ask GrokAgenticAI CampaignRunner tune EURUSD until validate")
  108|     print("  Ask GrokAgenticAI TruthJanitor run repo hygiene")
  109|     print("  tune and promote EURUSD   (legacy linear plan)\n")
  110| 
  111|     def _maybe_pin(text: str) -> str:
  112|         if not args.agent:
  113|             return text
  114|         # Avoid double-prefix if user already named the specialist
  115|         low = text.lower()
  116|         if args.agent.replace("_", " ") in low or args.agent in low:
  117|             return text
  118|         pin = {
  119|             "ops_doctor": "OpsDoctor",
  120|             "campaign_runner": "CampaignRunner",
  121|             "truth_janitor": "TruthJanitor",
  122|         }.get(args.agent, args.agent)
  123|         return f"Ask GrokAgenticAI {pin} {text}"
  124| 
  125|     if args.command:
  126|         try:
  127|             core.turn(_maybe_pin(args.command.strip()))
  128|         except Exception as exc:
  129|             print(f"[error] {exc}")
  130|             import logging
  131|             logging.getLogger("AgentCLI").exception("Turn error: %s", exc)
  132|             sys.exit(1)
  133|         print(f"\nSession {core.state.session_id} saved to {config.get('session_dir')}.")
  134|         return
  135| 
  136|     while True:
  137|         try:
  138|             user_input = input("> ").strip()
  139|         except (EOFError, KeyboardInterrupt):
  140|             print("\nExiting.")
  141|             break
  142| 
  143|         if user_input.lower() in ("exit", "quit", "q"):
  144|             break
  145|         if not user_input:
  146|             continue
  147|         if user_input.lower() in ("help", "?", "agents"):
  148|             print(help_banner())
  149|             continue
  150| 
  151|         try:
  152|             core.turn(_maybe_pin(user_input))
  153|         except Exception as exc:
  154|             print(f"[error] {exc}")
  155|             import logging
  156|             logging.getLogger("AgentCLI").exception("Turn error: %s", exc)
  157| 
  158|     print(f"\nSession {core.state.session_id} saved to {config.get('session_dir')}.")

### agent.cli:_load_config  (src/agent/cli.py:32-57)
   32| def _load_config() -> dict:
   33|     try:
   34|         from config_layer.production_config import get_prod_section
   35|         return get_prod_section("agent")
   36|     except (KeyError, RuntimeError):
   37|         return {
   38|             "enabled": True,
   39|             "product_name": "GrokAgenticAI",
   40|             "server_url": "http://127.0.0.1:8080/completion",
   41|             "chat_max_tokens": 512,
   42|             "chat_temperature": 0.2,
   43|             "max_iterations_per_turn": 6,
   44|             "intent_router": {
   45|                 "use_llm": True,
   46|                 "llm_confidence_floor": 0.6,
   47|                 "regex_fallback_table": "src/agent/prompts/intent_patterns.json",
   48|             },
   49|             "write_tools_enabled": [],
   50|             "copilot_auto_narrate": False,
   51|             "audit_log_path": "logs/agent_audit.jsonl",
   52|             "session_dir": "logs/agent_sessions",
   53|             "goal_loop": {
   54|                 "enabled": True,
   55|                 "specialists": ["ops_doctor", "campaign_runner"],
   56|             },
   57|         }

### agent.agent_core:AgentCore.__init__  (src/agent/agent_core.py:50-72)
   50|     def __init__(self, config: dict):
   51|         self._cfg = config
   52|         audit_path  = require(config, "audit_log_path", section_name="agent", consumer="agent_core")
   53|         intent_path = "logs/agent_intent_log.jsonl"
   54|         self._session_dir = require(config, "session_dir", section_name="agent", consumer="agent_core")
   55|         self._max_iters   = require(config, "max_iterations_per_turn", section_name="agent", consumer="agent_core")
   56| 
   57|         self.audit  = AuditLogger(audit_path=audit_path, intent_path=intent_path)
   58|         self.state  = AgentState()
   59|         self.executor = Executor(
   60|             state=self.state,
   61|             audit=self.audit,
   62|             write_tools_enabled=require(config, "write_tools_enabled", section_name="agent", consumer="agent_core"),
   63|         )
   64| 
   65|         ir_cfg = require(config, "intent_router", section_name="agent", consumer="agent_core")
   66|         self.intent_router = IntentRouter(
   67|             llm_chat_fn=self._llm_chat,
   68|             patterns_path=require(ir_cfg, "regex_fallback_table", section_name="agent", consumer="agent_core"),
   69|             use_llm=require(ir_cfg, "use_llm", section_name="agent", consumer="agent_core"),
   70|             confidence_floor=require(ir_cfg, "llm_confidence_floor", section_name="agent", consumer="agent_core"),
   71|         )
   72|         self.arg_filler = ArgFiller(llm_chat_fn=self._llm_chat)

### agent.audit:AuditLogger.__init__  (src/agent/audit.py:49-55)
   49|     def __init__(
   50|         self,
   51|         audit_path: str = _DEFAULT_AUDIT_LOG,
   52|         intent_path: str = _DEFAULT_INTENT_LOG,
   53|     ):
   54|         self.audit_path  = audit_path
   55|         self.intent_path = intent_path

### agent.executor:Executor.__init__  (src/agent/executor.py:46-55)
   46|     def __init__(
   47|         self,
   48|         state: Any,
   49|         audit: Any,
   50|         write_tools_enabled: Optional[List[str]] = None,
   51|     ):
   52|         self.state = state
   53|         self.audit = audit
   54|         self._write_enabled: Set[str] = set(write_tools_enabled or [])
   55|         self._step_index = 0

### agent.intent_router:IntentRouter.__init__  (src/agent/intent_router.py:56-67)
   56|     def __init__(
   57|         self,
   58|         llm_chat_fn: Callable,
   59|         patterns_path: str = _PATTERNS_PATH,
   60|         use_llm: bool = True,
   61|         confidence_floor: float = 0.6,
   62|     ):
   63|         self._llm_chat = llm_chat_fn
   64|         self._use_llm = use_llm
   65|         self._floor = confidence_floor
   66|         self._patterns: dict = {}
   67|         self._load_patterns(patterns_path)

### agent.intent_router:IntentRouter._load_patterns  (src/agent/intent_router.py:69-74)
   69|     def _load_patterns(self, path: str) -> None:
   70|         try:
   71|             with open(path) as f:
   72|                 self._patterns = json.load(f)
   73|         except (FileNotFoundError, json.JSONDecodeError) as exc:
   74|             logger.warning("IntentRouter: cannot load patterns (%s) — regex disabled", exc)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- agent.grok_agentic:list_specialists  src/agent/grok_agentic.py:180  `def list_specialists() -> List[SpecialistSpec]:`
- agent.grok_agentic:help_banner  src/agent/grok_agentic.py:261  `def help_banner() -> str:`
- agent.agent_core:AgentCore.turn  src/agent/agent_core.py:81  `def turn(self, user_input: str) -> str:`  - Process one user turn. Returns agent response string.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): ArgFiller.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
agent.state.AgentState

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


============================== PACKET C-0006 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0006 (tier C) - root agent.goal_loop:GoalLoop.run
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.goal] (authority: src/agent/goal.py module docstring)
  - AgentGoal / SuccessCriterion are goal-oriented campaign contracts. Meeting success criteria means the CAMPAIGN completed; it does NOT grant production/promotion authority (CLAUDE.md 6.5).
  [agent.goal_loop] (authority: src/agent/goal_loop.py module docstring)
  - GoalLoop runs a specialist AgentGoal under the existing Executor fences: seed recipe -> dispatch (allowlist / path / confirm) -> observe -> Mode-B branch (campaign) -> stop on success / fail_fast / max_steps.
  - The LLM never chooses arbitrary tools (Mode D forbidden).
  [agent.recipes] (authority: src/agent/recipes/*.py module docstrings; grok_agentic.py docstring)
  - OpsDoctor seed recipe: fixed READ-ONLY chain + incident pack. TruthJanitor seed recipe: hygiene checks then rollup pack. CampaignRunner: seed + Mode-B branch table (metric -> next tools).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): eval_any -> eval_criterion -> _get_nested -> campaign_next_tools [i] -> eval_all [i] -> GoalLoop._summary [i]
- Called from: agent.goal_loop:GoalLoop.run

CODE (only these functions are under review; STUBS are context only)
### agent.goal:eval_criterion  (src/agent/goal.py:91-115)
   91| def eval_criterion(crit: SuccessCriterion, metrics: Dict[str, Any]) -> bool:
   92|     """Pure predicate — no I/O."""
   93|     val = _get_nested(metrics, crit.metric)
   94|     op = crit.op
   95|     if op == "exists":
   96|         return val is not None
   97|     if val is None:
   98|         return False
   99|     if op == "eq":
  100|         return val == crit.value
  101|     if op == "ne":
  102|         return val != crit.value
  103|     if op == "gte":
  104|         try:
  105|             return float(val) >= float(crit.value)
  106|         except (TypeError, ValueError):
  107|             return False
  108|     if op == "lte":
  109|         try:
  110|             return float(val) <= float(crit.value)
  111|         except (TypeError, ValueError):
  112|             return False
  113|     if op == "contains":
  114|         return crit.value in val if val is not None else False
  115|     return False

### agent.goal:_get_nested  (src/agent/goal.py:79-88)
   79| def _get_nested(metrics: Dict[str, Any], key: str) -> Any:
   80|     """Support dotted keys: validation.decision"""
   81|     if key in metrics:
   82|         return metrics[key]
   83|     cur: Any = metrics
   84|     for part in key.split("."):
   85|         if not isinstance(cur, dict) or part not in cur:
   86|             return None
   87|         cur = cur[part]
   88|     return cur

### agent.recipes.campaign_pipeline:campaign_next_tools  (src/agent/recipes/campaign_pipeline.py:43-59)
   43| def campaign_next_tools(last_tool: str, metrics: dict) -> Optional[List[str]]:
   44|     """
   45|     Return extra tools to queue after an observation, or None for no branch.
   46|     Empty list means "stop branching" (continue remaining seed / end).
   47|     """
   48|     decision = str(metrics.get("validation.decision") or metrics.get("decision") or "").upper()
   49|     status = str(metrics.get("status") or "").lower()
   50| 
   51|     if last_tool == "validator.validate" and decision:
   52|         key = (last_tool, decision)
   53|         if key in _BRANCHES:
   54|             return list(_BRANCHES[key])
   55|     if status == "error":
   56|         key = (last_tool, "error")
   57|         if key in _BRANCHES:
   58|             return list(_BRANCHES[key])
   59|     return None

### agent.goal_loop:GoalLoop._summary  (src/agent/goal_loop.py:309-327)
  309|     def _summary(goal: AgentGoal, result: GoalResult) -> str:
  310|         brand = goal.agent_name or "GrokAgenticAI"
  311|         specialist = goal.specialist or "agent"
  312|         chain = " → ".join(result.steps_run) if result.steps_run else "(none)"
  313|         bits = [
  314|             f"{brand}/{specialist} goal={goal.goal_id}",
  315|             f"outcome={result.outcome}",
  316|             f"success_met={result.success_met}",
  317|             f"steps=[{chain}]",
  318|         ]
  319|         if result.metrics.get("incident_path"):
  320|             bits.append(f"incident={result.metrics['incident_path']}")
  321|         if result.metrics.get("hygiene_path"):
  322|             bits.append(f"hygiene={result.metrics['hygiene_path']}")
  323|         if result.metrics.get("validation.decision"):
  324|             bits.append(f"validation={result.metrics['validation.decision']}")
  325|         if result.metrics.get("last_error"):
  326|             bits.append(f"error={result.metrics['last_error']}")
  327|         return " | ".join(bits)
TRIVIAL (omitted, <= 4 lines): eval_any, eval_all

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


============================== PACKET C-0007 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0007 (tier C) - root agent.goal_loop:GoalLoop.run
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.plan_compiler] (authority: agent-reference.md 5, 5.5)
  - PlanCompiler.build(intent_key) is a pure PLAN_REGISTRY lookup returning an ordered Plan; an unknown intent_key returns an ask_user Plan. Every registered intent has >= 1 step.
  [agent.goal] (authority: src/agent/goal.py module docstring)
  - AgentGoal / SuccessCriterion are goal-oriented campaign contracts. Meeting success criteria means the CAMPAIGN completed; it does NOT grant production/promotion authority (CLAUDE.md 6.5).
  [agent.goal_loop] (authority: src/agent/goal_loop.py module docstring)
  - GoalLoop runs a specialist AgentGoal under the existing Executor fences: seed recipe -> dispatch (allowlist / path / confirm) -> observe -> Mode-B branch (campaign) -> stop on success / fail_fast / max_steps.
  - The LLM never chooses arbitrary tools (Mode D forbidden).
  [agent.recipes] (authority: src/agent/recipes/*.py module docstrings; grok_agentic.py docstring)
  - OpsDoctor seed recipe: fixed READ-ONLY chain + incident pack. TruthJanitor seed recipe: hygiene checks then rollup pack. CampaignRunner: seed + Mode-B branch table (metric -> next tools).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GoalLoop.run -> GoalLoop._seed_steps -> ops_seed_steps -> _s -> truth_seed_steps -> campaign_seed_steps -> extract_metrics_from_result -> merge_metrics
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### agent.goal_loop:GoalLoop.run  (src/agent/goal_loop.py:71-279)
   71|     def run(self, goal: AgentGoal) -> GoalResult:
   72|         t0 = time.monotonic()
   73|         steps = self._seed_steps(goal)
   74|         observations: List[Observation] = []
   75|         write_confirmed = False
   76|         re_tune_budget = 1  # CampaignRunner: at most one REJECT→retune cycle
   77|         result = GoalResult(goal=goal)
   78| 
   79|         # Allowlist for specialist
   80|         allow: Optional[Set[str]] = None
   81|         for key, spec in SPECIALISTS.items():
   82|             if spec.display_name == goal.specialist or spec.seed_intent == goal.seed_intent:
   83|                 if spec.enforce_allowlist:
   84|                     allow = set(spec.tool_allowlist)
   85|                 break
   86| 
   87|         i = 0
   88|         while i < len(steps) and len(observations) < goal.max_steps:
   89|             if time.monotonic() - t0 > goal.max_wall_s:
   90|                 logger.warning("goal %s wall-clock exceeded", goal.goal_id)
   91|                 break
   92| 
   93|             step = steps[i]
   94|             i += 1
   95| 
   96|             if allow is not None and step.tool not in allow:
   97|                 observations.append(
   98|                     Observation(
   99|                         step_index=len(observations),
  100|                         tool=step.tool,
  101|                         outcome="refused",
  102|                         metrics={"status": "refused", "error": "outside specialist allowlist"},
  103|                         error="outside specialist allowlist",
  104|                     )
  105|                 )
  106|                 continue
  107| 
  108|             schema = self._get_tool_schema(step.tool) or {}
  109|             step_args = {k: v for k, v in step.default_args.items()}
  110|             filled = self._fill_args(step.tool, schema, step_args)
  111|             if filled.get("clarify"):
  112|                 result.outcome = "clarify"
  113|                 result.summary = str(filled["clarify"])
  114|                 result.observations = observations
  115|                 return result
  116| 
  117|             args = filled["args"] if "args" in filled else {k: v for k, v in step.default_args.items()}
  118|             # Inject instruments from goal when useful
  119|             if goal.instruments and "instrument" in (schema or {}) and not args.get("instrument"):
  120|                 args["instrument"] = goal.instruments[0]
  121|             if goal.instruments and "instruments" in args and not args.get("instruments"):
  122|                 args["instruments"] = " ".join(goal.instruments)
  123| 
  124|             print(f"  [{goal.specialist or 'GrokAgenticAI'}] step {len(observations)+1} {step.tool}...", end=" ", flush=True)
  125| 
  126|             out = self._dispatch(step.tool, args, False)
  127| 
  128|             # PendingConfirmation duck-type
  129|             if type(out).__name__ == "PendingConfirmation" or (
  130|                 hasattr(out, "preview") and hasattr(out, "tool")
  131|             ):
  132|                 preview = getattr(out, "preview", str(out))
  133|                 print(f"\n{preview}")
  134|                 confirmed = False
  135|                 if goal.autonomy == "preapproved_writes" and step.tool in goal.preapproved_tools:
  136|                     confirmed = True
  137|                     print("  preapproved write.")
  138|                 elif self._confirm_fn:
  139|                     confirmed = self._confirm_fn(step.tool, args, preview)
  140|                 else:
  141|                     ans = input("  Confirm? y/N: ").strip().lower()
  142|                     confirmed = ans == "y"
  143| 
  144|                 if confirmed:
  145|                     write_confirmed = True
  146|                     out = self._dispatch(step.tool, args, True)
  147|                     print("  confirmed.")
  148|                 else:
  149|                     self._dispatch_denied(step.tool, args)
  150|                     print("  denied.")
  151|                     observations.append(
  152|                         Observation(
  153|                             step_index=len(observations),
  154|                             tool=step.tool,
  155|                             outcome="denied",
  156|                             metrics={"status": "denied"},
  157|                         )
  158|                     )
  159|                     result.outcome = "denied"
  160|                     break
  161|             elif isinstance(out, str) and out.startswith("REFUSED:"):
  162|                 print(f"\n  {out}")
  163|                 observations.append(
  164|                     Observation(
  165|                         step_index=len(observations),
  166|                         tool=step.tool,
  167|                         outcome="refused",
  168|                         metrics={"status": "refused", "error": out},
  169|                         error=out,
  170|                     )
  171|                 )
  172|                 break
  173|             else:
  174|                 print("done")
  175| 
  176|             outcome = "success"
  177|             err = None
  178|             if isinstance(out, dict) and out.get("status") == "error":
  179|                 outcome = "fail"
  180|                 err = str(out.get("error", "error"))
  181| 
  182|             metrics = extract_metrics_from_result(step.tool, out)
  183|             # Propagate goal context for incident pack
  184|             if goal.instruments:
  185|                 metrics.setdefault("instrument", goal.instruments[0])
  186|             obs = Observation(
  187|                 step_index=len(observations),
  188|                 tool=step.tool,
  189|                 outcome=outcome,  # type: ignore[arg-type]
  190|                 metrics=metrics,
  191|                 error=err,
  192|                 raw_status=str(metrics.get("status", "")),
  193|             )
  194|             observations.append(obs)
  195| 
  196|             merged = merge_metrics(observations)
  197|             if goal.fail_fast and eval_any(goal.fail_fast, merged):
  198|                 # Don't fail-fast on expected validator REJECT (branch handles it)
  199|                 if not (
  200|                     step.tool == "validator.validate"
  201|                     and str(merged.get("validation.decision", "")).upper() == "REJECT"
  202|                 ):
  203|                     result.fail_fast_met = True
  204|                     result.outcome = "fail_fast"
  205|                     break
  206| 
  207|             # Mode-B campaign branches (REJECT → one retune cycle)
  208|             if goal.kind == "campaign_pipeline":
  209|                 extra = campaign_next_tools(step.tool, metrics)
  210|                 if extra is not None and extra:
  211|                     if "tuner.run_multi" in extra:
  212|                         if re_tune_budget <= 0:
  213|                             print("  [CampaignRunner] re-tune budget exhausted — stopping")
  214|                             result.outcome = "reject_exhausted"
  215|                             break
  216|                         re_tune_budget -= 1
  217|                         inst_s = " ".join(goal.instruments)
  218|                         tail: List[ToolStep] = [
  219|                             ToolStep(
  220|                                 tool="tuner.run_multi",
  221|                                 default_args={"data_dir": "data/", "instruments": inst_s},
  222|                             ),
  223|                             ToolStep(
  224|                                 tool="validator.validate",
  225|                                 default_args={"data_dir": "data/"},
  226|                             ),
  227|                         ]
  228|                         if goal.context.get("include_promote"):
  229|                             tail.append(
  230|                                 ToolStep(
  231|                                     tool="promotion.promote_from_checkpoint",
  232|                                     default_args={"data_dir": "data/"},
  233|                                 )
  234|                             )
  235|                         if goal.context.get("include_backtest", True):
  236|                             tail.append(ToolStep(tool="backtest.run_v2", default_args={}))
  237|                         steps = steps[:i] + tail
  238| 
  239|             merged_now = merge_metrics(observations)
  240|             if goal.success and eval_all(goal.success, merged_now):
  241|                 result.success_met = True
  242|                 result.outcome = "success"
  243|                 break
  244| 
  245|             # Soft success: ops incident pack written
  246|             if goal.kind == "ops_diagnose" and metrics.get("incident_pack"):
  247|                 result.success_met = True
  248|                 result.outcome = "success"
  249|                 break
  250| 
  251|             # Soft success: truth hygiene pack written
  252|             if goal.kind == "truth_janitor" and metrics.get("hygiene_pack"):
  253|                 result.success_met = True
  254|                 result.outcome = "success"
  255|                 break
  256| 
  257|         result.observations = observations
  258|         result.metrics = merge_metrics(observations)
  259|         result.write_confirmed = write_confirmed
  260|         result.steps_run = [o.tool for o in observations]
  261|         if result.outcome in ("no_op",):
  262|             if not observations:
  263|                 result.outcome = "no_op"
  264|             elif all(o.outcome == "success" for o in observations):
  265|                 result.outcome = "success"
  266|                 # Ops complete flag
  267|                 if goal.kind == "ops_diagnose":
  268|                     result.metrics["ops.complete"] = True
  269|                     result.success_met = True
  270|                 if goal.kind == "truth_janitor":
  271|                     result.metrics["truth.complete"] = True
  272|                     result.success_met = True
  273|             elif any(o.outcome == "success" for o in observations):
  274|                 result.outcome = "partial"
  275|             else:
  276|                 result.outcome = "fail"
  277| 
  278|         result.summary = self._summary(goal, result)
  279|         return result

### agent.goal_loop:GoalLoop._seed_steps  (src/agent/goal_loop.py:281-306)
  281|     def _seed_steps(self, goal: AgentGoal) -> List[ToolStep]:
  282|         inst = goal.instruments[0] if goal.instruments else ""
  283|         instruments_str = " ".join(goal.instruments)
  284|         if goal.kind == "ops_diagnose" or goal.seed_intent == "ops_diagnose":
  285|             return ops_seed_steps(instrument=inst)
  286|         if goal.kind == "truth_janitor" or goal.seed_intent == "truth_janitor":
  287|             return truth_seed_steps()
  288|         if goal.kind == "campaign_pipeline" or goal.seed_intent in (
  289|             "campaign_run",
  290|             "campaign_tune_validate",
  291|         ):
  292|             include_promote = bool(goal.context.get("include_promote", False))
  293|             include_backtest = bool(goal.context.get("include_backtest", True))
  294|             # "promote" in objective
  295|             obj = (goal.objective or "").lower()
  296|             if "promot" in obj:
  297|                 include_promote = True
  298|             if "skip backtest" in obj or "no backtest" in obj:
  299|                 include_backtest = False
  300|             return campaign_seed_steps(
  301|                 include_promote=include_promote,
  302|                 include_backtest=include_backtest,
  303|                 instruments=instruments_str,
  304|             )
  305|         # Fallback empty
  306|         return []

### agent.recipes.ops_diagnose:ops_seed_steps  (src/agent/recipes/ops_diagnose.py:10-27)
   10| def ops_seed_steps(instrument: str = "") -> List[ToolStep]:
   11|     """
   12|     Deterministic Ops Doctor plan.
   13| 
   14|     1. throughput snapshot (logs/results)
   15|     2. funnel diagnostic (optional run-dir from context)
   16|     3. fail-reason summary (best-effort)
   17|     4. collector tail
   18|     5. write incident pack under results/incidents/
   19|     """
   20|     inst = instrument or ""
   21|     return [
   22|         _s("ops.throughput_snapshot", instrument=inst),
   23|         _s("ops.funnel_diagnose", instrument=inst),
   24|         _s("ops.fail_reasons", instrument=inst),
   25|         _s("collector.tail", n_rows=30),
   26|         _s("ops.incident_pack", instrument=inst),
   27|     ]

### agent.recipes.truth_janitor:truth_seed_steps  (src/agent/recipes/truth_janitor.py:10-26)
   10| def truth_seed_steps() -> List[ToolStep]:
   11|     """
   12|     Deterministic Truth Janitor plan (read-first, pack last).
   13| 
   14|     1. construction protocol check
   15|     2. feature math ownership lint
   16|     3. script census summary
   17|     4. citation floor (pytest)
   18|     5. hygiene pack under results/hygiene/
   19|     """
   20|     return [
   21|         _s("truth.construction_check"),
   22|         _s("truth.feature_math_lint"),
   23|         _s("truth.script_census"),
   24|         _s("truth.citation_floor"),
   25|         _s("truth.hygiene_pack"),
   26|     ]

### agent.recipes.campaign_pipeline:campaign_seed_steps  (src/agent/recipes/campaign_pipeline.py:10-30)
   10| def campaign_seed_steps(
   11|     *,
   12|     include_promote: bool = False,
   13|     include_backtest: bool = True,
   14|     include_live_dry: bool = False,
   15|     data_dir: str = "data/",
   16|     instruments: str = "",
   17| ) -> List[ToolStep]:
   18|     """Default campaign: tune → validate → optional promote → optional backtest."""
   19|     steps: List[ToolStep] = [
   20|         _s("tuner.run_multi", data_dir=data_dir, instruments=instruments),
   21|         _s("validator.validate", data_dir=data_dir),
   22|     ]
   23|     if include_promote:
   24|         steps.append(_s("promotion.promote_from_checkpoint", data_dir=data_dir))
   25|     if include_backtest:
   26|         # instrument CSV resolved later by ArgFiller / context
   27|         steps.append(_s("backtest.run_v2"))
   28|     if include_live_dry:
   29|         steps.append(_s("live_hook.dry_run"))
   30|     return steps

### agent.goal:extract_metrics_from_result  (src/agent/goal.py:146-166)
  146| def extract_metrics_from_result(tool: str, result: Any) -> Dict[str, Any]:
  147|     """Normalize tool results into flat-ish metrics for criteria / branching."""
  148|     metrics: Dict[str, Any] = {"tool": tool}
  149|     if not isinstance(result, dict):
  150|         metrics["raw_type"] = type(result).__name__
  151|         return metrics
  152|     metrics.update({k: v for k, v in result.items() if not str(k).startswith("_")})
  153|     # Common ValidationReport shapes
  154|     decision = result.get("decision") or (result.get("report") or {}).get("decision")
  155|     if decision is not None:
  156|         metrics["validation.decision"] = decision
  157|         metrics["decision"] = decision
  158|     if "status" in result:
  159|         metrics["status"] = result["status"]
  160|     if result.get("status") == "error":
  161|         metrics["error"] = result.get("error", "error")
  162|     # Incident pack
  163|     if "incident_path" in result:
  164|         metrics["incident_path"] = result["incident_path"]
  165|         metrics["incident_pack"] = True
  166|     return metrics

### agent.goal:merge_metrics  (src/agent/goal.py:118-131)
  118| def merge_metrics(observations: List[Observation]) -> Dict[str, Any]:
  119|     """Later observations overwrite earlier keys; also keep last tool names."""
  120|     out: Dict[str, Any] = {}
  121|     tools: List[str] = []
  122|     for obs in observations:
  123|         tools.append(obs.tool)
  124|         out.update(obs.metrics)
  125|         if obs.error:
  126|             out["last_error"] = obs.error
  127|         out["last_tool"] = obs.tool
  128|         out["last_outcome"] = obs.outcome
  129|     out["tools_run"] = tools
  130|     out["n_steps"] = len(observations)
  131|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- agent.goal:eval_any  src/agent/goal.py:134  `def eval_any(criteria: List[SuccessCriterion], metrics: Dict[str, Any]) -> bool:`
- agent.recipes.campaign_pipeline:campaign_next_tools  src/agent/recipes/campaign_pipeline.py:43  `def campaign_next_tools(last_tool: str, metrics: dict) -> Optional[List[str]]:`  - Return extra tools to queue after an observation, or None for no branch.
- agent.goal:eval_all  src/agent/goal.py:140  `def eval_all(criteria: List[SuccessCriterion], metrics: Dict[str, Any]) -> bool:`
- agent.goal_loop:GoalLoop._summary  src/agent/goal_loop.py:309  `def _summary(goal: AgentGoal, result: GoalResult) -> str:`
TRIVIAL (omitted, <= 4 lines): _s

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
agent.goal.Observation, agent.plan_compiler.ToolStep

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



============================== PACKET C-0011 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0011 (tier C) - root agent.modes.findings_mode:_findings_synthesize
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.groq_client] (authority: src/agent/groq_client.py module docstring; CLAUDE.md 4 (.env never read by assistants - runtime reads are the client's own job))
  - Agent-tier Groq client for post-run reasoning (findings synthesizer); distinct from config_layer.llm_inference_client.llm_chat (BitNet-local, hot-path).
  - stdlib urllib only; circuit-breaker on consecutive failures; empty-string fallback so callers degrade gracefully; JSONL request log at logs/agent_llm_requests.jsonl, REDACTED.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GroqClient._circuit_open -> _append_request_log [i] -> _now_iso [i] -> _short_hash [i] -> GroqClient._key_present [i] -> redact [i] -> _compile_redactors
- Called from: agent.groq_client:GroqClient.chat

CODE (only these functions are under review; STUBS are context only)
### agent.groq_client:_append_request_log  (src/agent/groq_client.py:136-143)
  136| def _append_request_log(record: dict) -> None:
  137|     """Fire-and-forget JSONL append; never raises."""
  138|     try:
  139|         Path(_REQUEST_LOG).parent.mkdir(parents=True, exist_ok=True)
  140|         with open(_REQUEST_LOG, "a", encoding="utf-8") as f:
  141|             f.write(json.dumps(record, ensure_ascii=False) + "\n")
  142|     except Exception as exc:
  143|         logger.debug("agent_llm_requests append failed: %s", exc)

### agent.groq_client:GroqClient._key_present  (src/agent/groq_client.py:170-181)
  170|     def _key_present(self) -> bool:
  171|         if not self._api_key:
  172|             if not self._missing_key_logged:
  173|                 env = require(self.cfg, "api_key_env", section_name="agent", consumer="groq_client")
  174|                 logger.warning(
  175|                     "GroqClient: %s not set — findings synthesis disabled. "
  176|                     "Add it to repo-root .env: %s=gsk_...",
  177|                     env, env,
  178|                 )
  179|                 self._missing_key_logged = True
  180|             return False
  181|         return True

### agent.groq_client:redact  (src/agent/groq_client.py:127-133)
  127| def redact(text: str, patterns: Iterable[str] = _DEFAULT_REDACT) -> str:
  128|     """Mask secret values in any prompt before logging or send."""
  129|     if not text:
  130|         return text
  131|     for rx in _compile_redactors(patterns):
  132|         text = rx.sub(lambda m: m.group(1) + "***REDACTED***" + (m.group(2) if m.lastindex and m.lastindex >= 2 else ""), text)
  133|     return text

### agent.groq_client:_compile_redactors  (src/agent/groq_client.py:112-124)
  112| def _compile_redactors(patterns: Iterable[str]) -> list[re.Pattern]:
  113|     """
  114|     Build redactors that mask values for any matched key in JSON-like text.
  115|     Matches either ``"key": "value"`` (JSON) or ``KEY=value`` (env-style).
  116|     """
  117|     compiled = []
  118|     for p in patterns:
  119|         key = re.escape(p)
  120|         # "key": "...."
  121|         compiled.append(re.compile(rf'("{key}"\s*:\s*")[^"]*(")', re.IGNORECASE))
  122|         # KEY=value (line-oriented)
  123|         compiled.append(re.compile(rf'(\b{key}\s*=\s*)\S+', re.IGNORECASE))
  124|     return compiled
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): GroqClient._circuit_open, _now_iso, _short_hash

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


============================== PACKET C-0012 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0012 (tier C) - root agent.intent_router:IntentRouter.classify
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.intent_router] (authority: agent-reference.md 4.1, 4.2)
  - classify(): regex fast path first (confidence 0.85 on match); LLM fallback only if regex missed, accepted only if confidence >= confidence_floor (0.6); otherwise degenerate {mode: None, intent_key: ask_user, confidence: 0.0}.
  - The router returns {mode, intent_key, confidence} and never selects tools.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): IntentRouter.classify -> IntentRouter._regex_classify -> IntentRouter._llm_classify
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.intent_router:IntentRouter.classify  (src/agent/intent_router.py:76-94)
   76|     def classify(self, user_input: str, conversation: List[dict]) -> dict:
   77|         """
   78|         Returns: {"mode": str | None, "intent_key": str, "confidence": float}
   79|         intent_key == "ask_user" means unclassified.
   80|         """
   81|         # 1. Regex (no LLM)
   82|         result = self._regex_classify(user_input)
   83|         if result and result["confidence"] >= self._floor:
   84|             logger.debug("regex → %s (%.2f)", result["intent_key"], result["confidence"])
   85|             return result
   86| 
   87|         # 2. LLM
   88|         if self._use_llm:
   89|             result = self._llm_classify(user_input, conversation)
   90|             if result and result["confidence"] >= self._floor:
   91|                 logger.debug("llm → %s (%.2f)", result["intent_key"], result["confidence"])
   92|                 return result
   93| 
   94|         return {"mode": None, "intent_key": "ask_user", "confidence": 0.0}

### agent.intent_router:IntentRouter._regex_classify  (src/agent/intent_router.py:96-104)
   96|     def _regex_classify(self, text: str) -> Optional[dict]:
   97|         import re
   98|         text_lower = text.lower()
   99|         for intent_key, entry in self._patterns.items():
  100|             mode = entry.get("mode")
  101|             for pattern in entry.get("patterns", []):
  102|                 if re.search(pattern, text_lower):
  103|                     return {"mode": mode, "intent_key": intent_key, "confidence": 0.85}
  104|         return None

### agent.intent_router:IntentRouter._llm_classify  (src/agent/intent_router.py:106-136)
  106|     def _llm_classify(self, user_input: str, conversation: List[dict]) -> Optional[dict]:
  107|         intent_list = "\n".join(f"  {k}" for k in _ALL_INTENT_KEYS)
  108|         system = _LLM_SYSTEM.replace("{INTENT_LIST}", intent_list)
  109| 
  110|         messages = [{"role": "system", "content": system}]
  111|         messages.extend(conversation[-2:])
  112|         messages.append({"role": "user", "content": user_input})
  113| 
  114|         from config_layer.llm_inference_client import llm_chat
  115|         raw = llm_chat(messages, max_tokens=64, temperature=0.0)
  116|         if not raw:
  117|             return None
  118| 
  119|         parsed = _extract_json(raw)
  120|         if not parsed:
  121|             return None
  122| 
  123|         intent_key = parsed.get("intent_key", "ask_user")
  124|         if intent_key not in _ALL_INTENT_KEYS and intent_key != "ask_user":
  125|             logger.warning("LLM returned unknown intent_key '%s', using ask_user", intent_key)
  126|             intent_key = "ask_user"
  127| 
  128|         confidence = float(parsed.get("confidence", 0.5))
  129|         mode = next(
  130|             (m for m, keys in _MODE_INTENTS.items() if intent_key in keys),
  131|             None
  132|         )
  133|         if mode == "cross":
  134|             mode = None
  135| 
  136|         return {"mode": mode, "intent_key": intent_key, "confidence": confidence}
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.llm_inference_client:llm_chat  src/config_layer/llm_inference_client.py:185  `def llm_chat(`  - Multi-turn chat with the local inference server, with Groq fallback.
- agent.tool_planner:_extract_json  src/agent/tool_planner.py:32  `def _extract_json(text: str) -> Optional[dict]:`  - Extract first balanced JSON object from text. Handles trailing commas.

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


============================== PACKET C-0013 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0013 (tier C) - root agent.modes.copilot_mode:_engine_run
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.modes.copilot_mode] (authority: src/agent/modes/copilot_mode.py module docstring; agent-reference.md 2, 3.3)
  - Every copilot tool is READ-ONLY; the copilot never places or cancels trades. UltronRiskGate remains the final pre-execution authority.
  - Tools: engine.run, fusion.explain, planner.plan, risk.check, advise.veto, advise.resize, collector.tail (advise.* only recommend).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _engine_run -> _fusion_explain [i] -> _planner_plan [i] -> _risk_check [i] -> _advise_veto [i] -> _collector_tail [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.modes.copilot_mode:_engine_run  (src/agent/modes/copilot_mode.py:34-45)
   34| def _engine_run(instrument: str, features: str = "") -> dict:
   35|     try:
   36|         from core.engine_runner import EngineRunner
   37|         from config_layer.production_config import get_prod_config
   38|         cfg    = get_prod_config(instrument)
   39|         runner = EngineRunner(cfg)
   40|         feat   = json.loads(features) if features else {}
   41|         result = runner.run(feat, context={"instrument": instrument})
   42|         return result if isinstance(result, dict) else {"status": "ok", "result": str(result)}
   43|     except Exception as exc:
   44|         logger.error("engine.run: %s", exc)
   45|         return {"status": "error", "error": str(exc)}

### agent.modes.copilot_mode:_fusion_explain  (src/agent/modes/copilot_mode.py:59-70)
   59| def _fusion_explain(instrument: str, engine_result: str = "") -> dict:
   60|     try:
   61|         from core.fusion_engine import FusionEngine
   62|         from config_layer.production_config import get_prod_config
   63|         cfg    = get_prod_config(instrument)
   64|         fe     = FusionEngine(cfg)
   65|         er     = json.loads(engine_result) if engine_result else {}
   66|         result = fe.compute(er, cfg) if hasattr(fe, "compute") else {}
   67|         return result if isinstance(result, dict) else {"status": "ok", "fusion": str(result)}
   68|     except Exception as exc:
   69|         logger.error("fusion.explain: %s", exc)
   70|         return {"status": "error", "error": str(exc)}

### agent.modes.copilot_mode:_planner_plan  (src/agent/modes/copilot_mode.py:85-103)
   85| def _planner_plan(instrument: str, decision_json: str = "", features_json: str = "") -> dict:
   86|     try:
   87|         from config_layer.execution_planner import (
   88|             ExecutionPlannerV1_2,
   89|             planner_config_from_production,
   90|         )
   91|         from config_layer.production_config import get_full_config_dict, get_prod_config
   92|         cfg      = get_prod_config(instrument)
   93|         decision = json.loads(decision_json) if decision_json else {}
   94|         features = json.loads(features_json) if features_json else {}
   95|         # EPIC-84: the planner's own declared section. Before, this passed a CRTConfig object,
   96|         # which is not a dict, so the planner ran on DEFAULT_CONFIG code values entirely.
   97|         planner  = ExecutionPlannerV1_2(
   98|             planner_config_from_production(get_full_config_dict(), instrument))
   99|         plan     = planner.plan(decision, features, cfg)
  100|         return plan if isinstance(plan, dict) else {"status": "ok", "plan": str(plan)}
  101|     except Exception as exc:
  102|         logger.error("planner.plan: %s", exc)
  103|         return {"status": "error", "error": str(exc)}

### agent.modes.copilot_mode:_risk_check  (src/agent/modes/copilot_mode.py:117-128)
  117| def _risk_check(instrument: str, trade_json: str = "") -> dict:
  118|     try:
  119|         from core.ultron_risk_gate import UltronRiskGate
  120|         from config_layer.production_config import get_prod_config
  121|         cfg   = get_prod_config(instrument)
  122|         gate  = UltronRiskGate(cfg)
  123|         trade = json.loads(trade_json) if trade_json else {}
  124|         result = gate.check_trade(trade) if hasattr(gate, "check_trade") else {}
  125|         return result if isinstance(result, dict) else {"status": "ok"}
  126|     except Exception as exc:
  127|         logger.error("risk.check: %s", exc)
  128|         return {"status": "error", "error": str(exc)}

### agent.modes.copilot_mode:_advise_veto  (src/agent/modes/copilot_mode.py:142-179)
  142| def _advise_veto(scores_json: str, instrument: str = "") -> dict:
  143|     try:
  144|         from config_layer.llm_inference_client import llm_chat
  145|         scores = json.loads(scores_json)
  146|         scores_text = "\n".join(f"  {k}: {v}" for k, v in scores.items())
  147|         messages = [
  148|             {
  149|                 "role": "system",
  150|                 "content": (
  151|                     "You are the CRT signal co-pilot. You only advise — you never trade.\n"
  152|                     "Review the component scores and identify the weakest element.\n"
  153|                     "Output ONLY JSON: "
  154|                     '{"action": "TAKE|VETO|RESIZE", "factor": <0.0-1.5>, '
  155|                     '"why": "<≤25 words explaining the decision>"}'
  156|                 ),
  157|             },
  158|             {
  159|                 "role": "user",
  160|                 "content": (
  161|                     f"Instrument: {instrument or 'unknown'}\n"
  162|                     f"Component scores:\n{scores_text}\n\n"
  163|                     "What is your advice?"
  164|                 ),
  165|             },
  166|         ]
  167|         raw = llm_chat(messages, max_tokens=128, temperature=0.3)
  168|         from agent.tool_planner import _extract_json
  169|         parsed = _extract_json(raw) if raw else None
  170|         if parsed:
  171|             return {
  172|                 "action": parsed.get("action", "TAKE"),
  173|                 "factor": float(parsed.get("factor", 1.0)),
  174|                 "why":    parsed.get("why", ""),
  175|             }
  176|         return {"action": "TAKE", "factor": 1.0, "why": "LLM unavailable — defaulting to TAKE"}
  177|     except Exception as exc:
  178|         logger.error("advise.veto: %s", exc)
  179|         return {"action": "TAKE", "factor": 1.0, "why": f"error: {exc}"}

### agent.modes.copilot_mode:_collector_tail  (src/agent/modes/copilot_mode.py:224-239)
  224| def _collector_tail(n: int = 20) -> dict:
  225|     try:
  226|         log_path = Path("logs/collector.jsonl")
  227|         if not log_path.exists():
  228|             return {"status": "ok", "lines": [], "note": "collector.jsonl not found"}
  229|         with open(log_path) as f:
  230|             lines = f.readlines()
  231|         tail = []
  232|         for line in lines[-n:]:
  233|             try:
  234|                 tail.append(json.loads(line))
  235|             except json.JSONDecodeError:
  236|                 tail.append({"raw": line.strip()})
  237|         return {"status": "ok", "count": len(tail), "lines": tail}
  238|     except Exception as exc:
  239|         return {"status": "error", "error": str(exc)}
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
- config_layer.production_config:get_prod_config  src/config_layer/production_config.py:272  `def get_prod_config(instrument: str) -> CRTConfig:`  - Build the production CRTConfig for the given instrument.
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`
- core.fusion_engine:FusionEngine.__init__  src/core/fusion_engine.py:308  `def __init__(`
- config_layer.execution_planner:ExecutionPlannerV1_2.__init__  src/config_layer/execution_planner.py:176  `def __init__(self, config: dict[str, Any]) -> None:`
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
- config_layer.execution_planner:ExecutionPlannerV1_2.plan  src/config_layer/execution_planner.py:189  `def plan(`  - Build a trade execution plan.
- core.ultron_risk_gate:UltronRiskGate.__init__  src/core/ultron_risk_gate.py:128  `def __init__(`  - Parameters
- config_layer.llm_inference_client:llm_chat  src/config_layer/llm_inference_client.py:185  `def llm_chat(`  - Multi-turn chat with the local inference server, with Groq fallback.
- agent.tool_planner:_extract_json  src/agent/tool_planner.py:32  `def _extract_json(text: str) -> Optional[dict]:`  - Extract first balanced JSON object from text. Handles trailing commas.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET C-0018 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0018 (tier C) - root agent.modes.governance_mode:_reflection_load_merge
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.modes.governance_mode] (authority: src/agent/modes/governance_mode.py module docstring; agent-reference.md 2, 3.4)
  - Only governance.run_loop is write=True (may promote via ShadowPromotionGate). All other tools are read-only or write scratch files only.
  - Promotion goes through the gate; the agent never writes a promotion directly.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _reflection_load_merge -> _reflection_generate_prompt [i] -> _meta_governor_dry_run [i] -> _shadow_stage [i] -> _governance_run_loop [i] -> _audit_tail [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### agent.modes.governance_mode:_reflection_load_merge  (src/agent/modes/governance_mode.py:33-45)
   33| def _reflection_load_merge(
   34|     collector_log: str = "logs/collector.jsonl",
   35|     trades_csv: str = "logs/trades.csv",
   36| ) -> dict:
   37|     try:
   38|         from governance.reflection_buffer_advanced import ReflectionBuffer
   39|         rb   = ReflectionBuffer()
   40|         rows = rb.load_and_merge(collector_log=collector_log, trades_csv=trades_csv)
   41|         count = len(rows) if hasattr(rows, "__len__") else -1
   42|         return {"status": "ok", "rows": count}
   43|     except Exception as exc:
   44|         logger.error("reflection.load_merge: %s", exc)
   45|         return {"status": "error", "error": str(exc)}

### agent.modes.governance_mode:_reflection_generate_prompt  (src/agent/modes/governance_mode.py:59-72)
   59| def _reflection_generate_prompt(
   60|     collector_log: str = "logs/collector.jsonl",
   61|     trades_csv: str = "logs/trades.csv",
   62| ) -> dict:
   63|     try:
   64|         from governance.reflection_buffer_advanced import ReflectionBuffer
   65|         rb = ReflectionBuffer()
   66|         rb.load_and_merge(collector_log=collector_log, trades_csv=trades_csv)
   67|         prompt = rb.generate_prompt_payload() if hasattr(rb, "generate_prompt_payload") else ""
   68|         Path("logs/meta_prompt.txt").write_text(str(prompt))
   69|         return {"status": "ok", "prompt_length": len(str(prompt))}
   70|     except Exception as exc:
   71|         logger.error("reflection.generate_prompt: %s", exc)
   72|         return {"status": "error", "error": str(exc)}

### agent.modes.governance_mode:_meta_governor_dry_run  (src/agent/modes/governance_mode.py:86-102)
   86| def _meta_governor_dry_run(
   87|     collector_log: str = "logs/collector.jsonl",
   88|     trades_csv: str = "logs/trades.csv",
   89| ) -> dict:
   90|     try:
   91|         from governance.bitnet_governance_executor import MetaGovernorExecutor
   92|         from governance.reflection_buffer_advanced import ReflectionBuffer
   93|         rb = ReflectionBuffer()
   94|         rb.load_and_merge(collector_log=collector_log, trades_csv=trades_csv)
   95|         prompt = rb.generate_prompt_payload() if hasattr(rb, "generate_prompt_payload") else ""
   96|         mge    = MetaGovernorExecutor()
   97|         raw    = mge.run_inference(str(prompt)) if hasattr(mge, "run_inference") else ""
   98|         patch  = mge.extract_and_validate_config(raw) if hasattr(mge, "extract_and_validate_config") else {}
   99|         return {"status": "ok", "proposed_patch": patch, "raw_preview": str(raw)[:300]}
  100|     except Exception as exc:
  101|         logger.error("meta_governor.dry_run: %s", exc)
  102|         return {"status": "error", "error": str(exc)}

### agent.modes.governance_mode:_shadow_stage  (src/agent/modes/governance_mode.py:115-124)
  115| def _shadow_stage(patch_json: str) -> dict:
  116|     try:
  117|         patch = json.loads(patch_json)
  118|         from governance.shadow_promotion_gate import ShadowPromotionGate
  119|         gate = ShadowPromotionGate()
  120|         result = gate.stage_candidate(patch) if hasattr(gate, "stage_candidate") else {}
  121|         return result if isinstance(result, dict) else {"status": "ok", "patch": patch}
  122|     except Exception as exc:
  123|         logger.error("shadow.stage_candidate: %s", exc)
  124|         return {"status": "error", "error": str(exc)}

### agent.modes.governance_mode:_governance_run_loop  (src/agent/modes/governance_mode.py:139-155)
  139| def _governance_run_loop(
  140|     collector_log: str = "logs/collector.jsonl",
  141|     trades_csv: str = "logs/trades.csv",
  142|     baseline_pnl: float = 0.0,
  143| ) -> dict:
  144|     try:
  145|         from governance.orchestrator import GovernanceOrchestrator
  146|         orch   = GovernanceOrchestrator()
  147|         result = orch.run(
  148|             collector_log=collector_log,
  149|             trades_csv=trades_csv,
  150|             baseline_pnl=baseline_pnl,
  151|         ) if hasattr(orch, "run") else {}
  152|         return result if isinstance(result, dict) else {"status": "ok"}
  153|     except Exception as exc:
  154|         logger.error("governance.run_loop: %s", exc)
  155|         return {"status": "error", "error": str(exc)}

### agent.modes.governance_mode:_audit_tail  (src/agent/modes/governance_mode.py:168-183)
  168| def _audit_tail(n: int = 20) -> dict:
  169|     try:
  170|         log_path = Path("logs/governance_audit.jsonl")
  171|         if not log_path.exists():
  172|             return {"status": "ok", "lines": [], "note": "governance_audit.jsonl not found"}
  173|         with open(log_path) as f:
  174|             lines = f.readlines()
  175|         tail = []
  176|         for line in lines[-n:]:
  177|             try:
  178|                 tail.append(json.loads(line))
  179|             except json.JSONDecodeError:
  180|                 tail.append({"raw": line.strip()})
  181|         return {"status": "ok", "count": len(tail), "lines": tail}
  182|     except Exception as exc:
  183|         return {"status": "error", "error": str(exc)}
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
- governance.reflection_buffer_advanced:ReflectionBuffer.__init__  src/governance/reflection_buffer_advanced.py:7  `def __init__(`
- governance.reflection_buffer_advanced:ReflectionBuffer.load_and_merge  src/governance/reflection_buffer_advanced.py:21  `def load_and_merge(self) -> pd.DataFrame:`
- governance.reflection_buffer_advanced:ReflectionBuffer.generate_prompt_payload  src/governance/reflection_buffer_advanced.py:64  `def generate_prompt_payload(self, df: pd.DataFrame, output_path="logs/meta_prompt.txt"):`
- governance.bitnet_governance_executor:MetaGovernorExecutor.__init__  src/governance/bitnet_governance_executor.py:8  `def __init__(`
- governance.bitnet_governance_executor:MetaGovernorExecutor.run_inference  src/governance/bitnet_governance_executor.py:18  `def run_inference(self, prompt_path="logs/meta_prompt.txt") -> str:`
- governance.bitnet_governance_executor:MetaGovernorExecutor.extract_and_validate_config  src/governance/bitnet_governance_executor.py:34  `def extract_and_validate_config(self, raw_output: str) -> dict:`
- governance.shadow_promotion_gate:ShadowPromotionGate.__init__  src/governance/shadow_promotion_gate.py:55  `def __init__(`  - Parameters
- governance.shadow_promotion_gate:ShadowPromotionGate.stage_candidate  src/governance/shadow_promotion_gate.py:135  `def stage_candidate(self, candidate_patch: dict) -> None:`  - Write the candidate config to disk for the shadow backtest.
- governance.orchestrator:GovernanceOrchestrator.__init__  src/governance/orchestrator.py:74  `def __init__(`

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


============================== PACKET C-0023 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0023 (tier C) - root agent.modes.pipeline_mode:_tuner_run_multi
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.modes.pipeline_mode] (authority: src/agent/modes/pipeline_mode.py module docstring; agent-reference.md 2, 3.2)
  - Tools: tuner.run_multi, validator.validate, promotion.promote_from_checkpoint, backtest.run_v2, live_hook.dry_run, live_hook.enable. write=True tools are confirmed per call by the Executor.
  - Existing quality gates (ConfigValidator hard gates, ShadowPromotionGate) run inside the handler and are NOT bypassed.
  - live_hook.dry_run is paper only (hook_submit_orders=False) and refuses if the feeder is not ready.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _tuner_run_multi -> _validator_validate [i] -> _promotion_promote [i] -> _backtest_run [i] -> _live_dry_run [i] -> _live_enable [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s

CODE (only these functions are under review; STUBS are context only)
### agent.modes.pipeline_mode:_tuner_run_multi  (src/agent/modes/pipeline_mode.py:38-51)
   38| def _tuner_run_multi(data_dir: str = "data/", instruments: str = "", n_iter: int = 50) -> dict:
   39|     cmd = [sys.executable, "scripts/training/auto_tuner_multi.py",
   40|            "--data-dir", data_dir, "--n-iter", str(n_iter)]
   41|     if instruments:
   42|         cmd += ["--instruments"] + instruments.split()
   43|     logger.info("Running tuner: %s", " ".join(cmd))
   44|     proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
   45|     if proc.returncode != 0:
   46|         raise RuntimeError(f"Tuner failed (rc={proc.returncode}): {proc.stderr[-500:]}")
   47|     checkpoint = Path("results/tuner/checkpoint_multi.json")
   48|     if checkpoint.exists():
   49|         with open(checkpoint) as f:
   50|             return json.load(f)
   51|     return {"status": "ok", "checkpoint": str(checkpoint)}

### agent.modes.pipeline_mode:_validator_validate  (src/agent/modes/pipeline_mode.py:66-87)
   66| def _validator_validate(
   67|     checkpoint_path: str = "results/tuner/checkpoint_multi.json",
   68|     data_dir: str = "data/",
   69|     config_id: str = "candidate",
   70| ) -> dict:
   71|     try:
   72|         from config_layer.config_validator import ConfigValidator
   73|         cp = Path(checkpoint_path)
   74|         if not cp.exists():
   75|             return {"status": "error", "error": f"Checkpoint not found: {checkpoint_path}"}
   76|         with open(cp) as f:
   77|             checkpoint = json.load(f)
   78|         params = checkpoint.get("params", checkpoint.get("best_params", {}))
   79|         csv_paths = {
   80|             p.stem.split("_M15")[0]: str(p)
   81|             for p in Path(data_dir).glob("*_M15.csv")
   82|         }
   83|         report = ConfigValidator().validate(params, csv_paths, config_id)
   84|         return report if isinstance(report, dict) else {"status": "ok", "report": str(report)}
   85|     except Exception as exc:
   86|         logger.error("validator.validate: %s", exc)
   87|         return {"status": "error", "error": str(exc)}

### agent.modes.pipeline_mode:_promotion_promote  (src/agent/modes/pipeline_mode.py:102-120)
  102| def _promotion_promote(
  103|     checkpoint_path: str = "results/tuner/checkpoint_multi.json",
  104|     version: str = "",
  105|     data_dir: str = "data/",
  106| ) -> dict:
  107|     if not version:
  108|         raise ValueError("version is required for promotion")
  109|     try:
  110|         from governance.promotion_manager import PromotionManager
  111|         pm = PromotionManager()
  112|         result = pm.promote_from_tuner_checkpoint(
  113|             checkpoint_path=checkpoint_path,
  114|             version=version,
  115|             data_dir=data_dir,
  116|         )
  117|         return result if isinstance(result, dict) else {"status": "ok", "version": version}
  118|     except Exception as exc:
  119|         logger.error("promotion.promote: %s", exc)
  120|         return {"status": "error", "error": str(exc)}

### agent.modes.pipeline_mode:_backtest_run  (src/agent/modes/pipeline_mode.py:134-144)
  134| def _backtest_run(csv_path: str, instrument: str = "") -> dict:
  135|     try:
  136|         from runtime.backtest_v2 import BacktestRunner
  137|         from config_layer.production_config import get_prod_config
  138|         inst = instrument or Path(csv_path).stem.split("_M15")[0]
  139|         cfg  = get_prod_config(inst)
  140|         runner = BacktestRunner(cfg)
  141|         return runner.run(csv_path=csv_path)
  142|     except Exception as exc:
  143|         logger.error("backtest.run_v2: %s", exc)
  144|         return {"status": "error", "error": str(exc)}

### agent.modes.pipeline_mode:_live_dry_run  (src/agent/modes/pipeline_mode.py:164-280)
  164| def _live_dry_run(
  165|     instrument: str,
  166|     bars_jsonl: str = "",
  167|     tick_json: str = "",
  168|     timeframe: str = "M15",
  169| ) -> dict:
  170|     """Rewrite (PR-4d): feeder → HookedLiveEngine.process. Not a rename.
  171| 
  172|     HookedLiveEngine does not take a production-config dict and has no one-tick simulator.
  173|     """
  174|     from datetime import datetime, timedelta
  175| 
  176|     from config_layer.crt_engine_v2 import Candle
  177|     from config_layer.production_config import get_prod_section
  178|     from engines.live_engine import LiveEngineConfig
  179|     from inout.live_rail.types import ClockBasis, ClosedBar, VenueName
  180|     from runtime.live_engine_hook import HookedLiveEngine
  181|     from runtime.live_rail_feeder import LiveRailFeeder
  182| 
  183|     def _parse_ts(raw: object) -> datetime:
  184|         ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
  185|         if ts.tzinfo is None:
  186|             raise ValueError("naive timestamp refused (F-066)")
  187|         return ts
  188| 
  189|     def _bar_from_row(row: dict, index: int) -> ClosedBar:
  190|         ts = _parse_ts(row.get("ts") or row.get("timestamp"))
  191|         candle = Candle(
  192|             timestamp=ts,
  193|             open=float(row["open"]),
  194|             high=float(row["high"]),
  195|             low=float(row["low"]),
  196|             close=float(row["close"]),
  197|             volume=float(row.get("volume", 0.0)),
  198|             index=index,
  199|         )
  200|         return ClosedBar(
  201|             candle=candle,
  202|             extras={},
  203|             symbol=instrument,
  204|             clock_basis=ClockBasis.BROKER_LOCAL,
  205|             venue=VenueName.TICKDB,
  206|             n_ticks=1,
  207|             period_start=ts,
  208|             period_end=ts + timedelta(minutes=15),
  209|         )
  210| 
  211|     rows: list[dict] = []
  212|     if bars_jsonl:
  213|         path = Path(bars_jsonl)
  214|         if not path.is_file():
  215|             return {"status": "error", "error": f"bars_jsonl not found: {bars_jsonl}"}
  216|         for line in path.read_text(encoding="utf-8").splitlines():
  217|             if line.strip():
  218|                 rows.append(json.loads(line))
  219|     if tick_json:
  220|         extra = json.loads(tick_json)
  221|         if isinstance(extra, list):
  222|             rows.extend(extra)
  223|         else:
  224|             rows.append(extra)
  225|     if not rows:
  226|         return {
  227|             "status": "error",
  228|             "error": "feeder_not_ready",
  229|             "detail": "bars_jsonl or tick_json required; a single missing history is a refuse",
  230|         }
  231| 
  232|     from runtime.live_rail_orchestrator import build_crt_shadow_if_configured
  233|     feeder = LiveRailFeeder(symbol=instrument, timeframe=timeframe or "M15",
  234|                             crt_shadow=build_crt_shadow_if_configured(instrument))
  235|     last: ClosedBar | None = None
  236|     for i, row in enumerate(rows):
  237|         last = _bar_from_row(row, i)
  238|         feeder.push(last)
  239|     if last is None or not feeder.ready():
  240|         return {
  241|             "status": "error",
  242|             "error": "feeder_not_ready",
  243|             "n_bars": len(rows),
  244|             "warmup_rows": feeder.warmup_rows,
  245|             "need": feeder.warmup_rows + 1,
  246|         }
  247| 
  248|     ep = get_prod_section("execution_planner")
  249|     if "default_account_balance" not in ep:
  250|         return {
  251|             "status": "error",
  252|             "error": "execution_planner.default_account_balance missing",
  253|         }
  254|     portfolio = {
  255|         "account_balance": float(ep["default_account_balance"]),
  256|         "total_open_risk_pct": 0.0,
  257|         "trades_today": 0,
  258|         "daily_loss_pct": 0.0,
  259|         "open_positions": 0,
  260|         "positions": {},
  261|     }
  262|     trade_data = feeder.as_trade_data(last, portfolio)
  263|     hook = HookedLiveEngine(
  264|         LiveEngineConfig(enabled=False),
  265|         hook_submit_orders=False,
  266|     )
  267|     try:
  268|         result = hook.process(
  269|             trade_data,
  270|             gaussian_model=None,
  271|             scaler=None,
  272|             candle_idx=int(last.candle.index),
  273|             timeframe=timeframe or "M15",
  274|         )
  275|     except Exception as exc:
  276|         logger.error("live_hook.dry_run process failed: %s", exc)
  277|         return {"status": "error", "error": str(exc), "hook_submit_orders": False}
  278|     if not isinstance(result, dict):
  279|         return {"status": "error", "error": "process_returned_non_dict"}
  280|     return {"status": "ok", "hook_submit_orders": False, "result": result}

### agent.modes.pipeline_mode:_live_enable  (src/agent/modes/pipeline_mode.py:294-301)
  294| def _live_enable(enable: bool = True) -> dict:
  295|     cfg_path = Path("configs/production") / "live_toggle.json"
  296|     cfg_path.parent.mkdir(parents=True, exist_ok=True)
  297|     state = {"live_toggle": enable}
  298|     with open(cfg_path, "w") as f:
  299|         json.dump(state, f)
  300|     logger.info("live_toggle set to %s", enable)
  301|     return {"status": "ok", "live_toggle": enable, "path": str(cfg_path)}
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
- governance.promotion_manager:PromotionManager.promote_from_tuner_checkpoint  src/governance/promotion_manager.py:171  `def promote_from_tuner_checkpoint(`  - Full automated workflow:
- config_layer.production_config:get_prod_config  src/config_layer/production_config.py:272  `def get_prod_config(instrument: str) -> CRTConfig:`  - Build the production CRTConfig for the given instrument.
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- runtime.live_rail_feeder:LiveRailFeeder.__init__  src/runtime/live_rail_feeder.py:99  `def __init__(self, *, symbol: str, timeframe: str, crt_shadow=None) -> None:`  - `crt_shadow`: a `runtime.crt_bar_driver.CRTShadowEngine`, only when
- runtime.live_rail_orchestrator:build_crt_shadow_if_configured  src/runtime/live_rail_orchestrator.py:50  `def build_crt_shadow_if_configured(symbol: str):`  - The feeder's shadow CRT engine when `execution_planner.live_sl_anchor` is
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- runtime.live_engine_hook:HookedLiveEngine.__init__  src/runtime/live_engine_hook.py:868  `def __init__(`
- runtime.live_rail_feeder:LiveRailFeeder.ready  src/runtime/live_rail_feeder.py:138  `def ready(self) -> bool:`
- runtime.live_rail_feeder:LiveRailFeeder.as_trade_data  src/runtime/live_rail_feeder.py:142  `def as_trade_data(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.process[4], ?.push[6], ?.validate[7], _parse_ts, config_layer.config_validator.ConfigValidator, config_layer.crt_engine_v2.Candle, engines.live_engine.LiveEngineConfig, governance.promotion_manager.PromotionManager, inout.live_rail.types.ClosedBar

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


============================== PACKET C-0024 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0024 (tier C) - root agent.modes.truth_mode:_ground_claim
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.modes.truth_mode] (authority: src/agent/modes/truth_mode.py module docstring; agent-reference.md 3.6; CLAUDE.md 6.7)
  - TruthJanitor tools are read-first: truth.ground_claim (closed Semantic OS grounder, fail closed), construction_check, feature_math_lint, script_census, citation_floor; truth.hygiene_pack is the only WRITE (results/hygiene/, confirm-gated).
  - Never mutates production configs or ACTIVE_VERSION. A non-GROUNDED verdict must not be reported as grounded; callers read grounding_status, not the envelope status (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ground_claim -> _construction_check [i] -> _feature_math_lint [i] -> _script_census [i] -> _citation_floor [i] -> _run -> _hygiene_pack [i] -> _now_slug
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### agent.modes.truth_mode:_ground_claim  (src/agent/modes/truth_mode.py:105-143)
  105| def _ground_claim(
  106|     kind: str,
  107|     token: str = "",
  108|     relation: str = "",
  109|     source: str = "",
  110|     target: str = "",
  111|     symbol: str = "",
  112| ) -> dict:
  113|     try:
  114|         from governance.semantic_grounding import SemanticGrounder
  115| 
  116|         # kind=JSONL passes `token` AS-IS — an omitted token is legal for a join-only call.
  117|         jsonl = str(kind or "").strip().upper() == "JSONL"
  118|         hit = SemanticGrounder.load().ground(
  119|             kind,
  120|             token if jsonl else (token or relation),
  121|             source=source,
  122|             target=target,
  123|             symbol=symbol,
  124|             relation=relation,
  125|         )
  126|         out = hit.to_dict()
  127|         # Copy the grounding status BEFORE the envelope clobbers `status` with "ok". Without this
  128|         # a REFUSED verdict would survive only as `passed: False`, which reads identically to an
  129|         # UNKNOWN — the F-079 silent-gap class. The envelope contract itself is unchanged.
  130|         out["grounding_status"] = hit.status
  131|         out["status"] = "ok"
  132|         out["passed"] = hit.status == "GROUNDED"
  133|         out["truth.complete"] = False
  134|         return out
  135|     except Exception as exc:  # noqa: BLE001
  136|         logger.error("truth.ground_claim: %s", exc)
  137|         return {
  138|             "status": "error",
  139|             "error": str(exc),
  140|             "passed": False,
  141|             "grounding_status": "UNANSWERABLE",
  142|             "truth.complete": False,
  143|         }

### agent.modes.truth_mode:_construction_check  (src/agent/modes/truth_mode.py:154-170)
  154| def _construction_check(timeout_s: int = 240) -> dict:
  155|     script = _REPO / "scripts" / "governance" / "construction_protocol.py"
  156|     if not script.exists():
  157|         return {"status": "error", "error": f"missing {script}", "passed": False}
  158|     out = _run(
  159|         [sys.executable, str(script), "check"],
  160|         timeout_s=max(30, min(int(timeout_s or 240), 900)),
  161|     )
  162|     out["check"] = "construction_protocol"
  163|     out["truth.complete"] = False
  164|     # Soft parse: look for PASS/FAIL tokens in output
  165|     blob = (out.get("stdout_tail") or "") + (out.get("stderr_tail") or "")
  166|     out["signals"] = {
  167|         "mentions_pass": "PASS" in blob.upper() or "OK" in blob.upper(),
  168|         "mentions_fail": "FAIL" in blob.upper() or "DENIED" in blob.upper(),
  169|     }
  170|     return out

### agent.modes.truth_mode:_feature_math_lint  (src/agent/modes/truth_mode.py:182-192)
  182| def _feature_math_lint(check: bool = True, timeout_s: int = 120) -> dict:
  183|     script = _REPO / "scripts" / "analysis" / "feature_math_lint.py"
  184|     if not script.exists():
  185|         return {"status": "error", "error": f"missing {script}", "passed": False}
  186|     argv = [sys.executable, str(script)]
  187|     if check:
  188|         argv.append("--check")
  189|     out = _run(argv, timeout_s=max(30, min(int(timeout_s or 120), 600)))
  190|     out["check"] = "feature_math_lint"
  191|     out["truth.complete"] = False
  192|     return out

### agent.modes.truth_mode:_script_census  (src/agent/modes/truth_mode.py:203-239)
  203| def _script_census(timeout_s: int = 180) -> dict:
  204|     """
  205|     Observe-only census. Writes JSON under results/hygiene/ (allowed root).
  206|     Does NOT --write-stubs (that would be a SITS mutation needing a separate confirmed tool).
  207|     """
  208|     script = _REPO / "scripts" / "analysis" / "script_census.py"
  209|     if not script.exists():
  210|         return {"status": "error", "error": f"missing {script}", "passed": False}
  211| 
  212|     out_dir = _REPO / "results" / "hygiene"
  213|     out_dir.mkdir(parents=True, exist_ok=True)
  214|     json_path = out_dir / f"script_census_{_now_slug()}.json"
  215|     rel = f"results/hygiene/{json_path.name}"
  216| 
  217|     argv = [
  218|         sys.executable,
  219|         str(script),
  220|         "--json",
  221|         str(json_path),
  222|     ]
  223|     out = _run(argv, timeout_s=max(30, min(int(timeout_s or 180), 600)))
  224|     out["check"] = "script_census"
  225|     out["census_json"] = rel if json_path.exists() else None
  226|     out["passed"] = bool(out.get("passed") and json_path.exists())
  227|     if json_path.exists():
  228|         try:
  229|             summary = json.loads(json_path.read_text(encoding="utf-8"))
  230|             if isinstance(summary, dict):
  231|                 # Keep small
  232|                 out["census_keys"] = list(summary.keys())[:30]
  233|                 for k in ("total", "count", "scripts", "n_scripts", "paths"):
  234|                     if k in summary:
  235|                         out[f"census_{k}"] = summary[k] if not isinstance(summary[k], list) else len(summary[k])
  236|         except (OSError, json.JSONDecodeError) as exc:
  237|             out["census_parse_error"] = str(exc)
  238|     out["truth.complete"] = False
  239|     return out

### agent.modes.truth_mode:_citation_floor  (src/agent/modes/truth_mode.py:250-271)
  250| def _citation_floor(timeout_s: int = 180) -> dict:
  251|     test_path = _REPO / "tests" / "test_doc_citations.py"
  252|     if not test_path.exists():
  253|         return {
  254|             "status": "ok",
  255|             "skipped": True,
  256|             "reason": "tests/test_doc_citations.py not found",
  257|             "passed": True,
  258|             "check": "citation_floor",
  259|         }
  260|     argv = [
  261|         sys.executable,
  262|         "-m",
  263|         "pytest",
  264|         str(test_path),
  265|         "-q",
  266|         "--tb=no",
  267|     ]
  268|     out = _run(argv, timeout_s=max(30, min(int(timeout_s or 180), 600)))
  269|     out["check"] = "citation_floor"
  270|     out["truth.complete"] = False
  271|     return out

### agent.modes.truth_mode:_run  (src/agent/modes/truth_mode.py:39-72)
   39| def _run(
   40|     argv: List[str],
   41|     *,
   42|     timeout_s: int = 180,
   43|     cwd: Optional[Path] = None,
   44| ) -> dict:
   45|     try:
   46|         proc = subprocess.run(
   47|             argv,
   48|             capture_output=True,
   49|             text=True,
   50|             timeout=timeout_s,
   51|             cwd=str(cwd or _REPO),
   52|         )
   53|     except subprocess.TimeoutExpired:
   54|         return {
   55|             "status": "error",
   56|             "error": f"timeout after {timeout_s}s",
   57|             "cmd": argv,
   58|             "returncode": -1,
   59|         }
   60|     except OSError as exc:
   61|         return {"status": "error", "error": str(exc), "cmd": argv, "returncode": -1}
   62| 
   63|     ok = proc.returncode == 0
   64|     return {
   65|         "status": "ok" if ok else "fail",
   66|         "returncode": proc.returncode,
   67|         "cmd": argv,
   68|         "stdout_tail": (proc.stdout or "")[-3000:],
   69|         "stderr_tail": (proc.stderr or "")[-1500:],
   70|         "error": None if ok else ((proc.stderr or proc.stdout or "non-zero exit")[-800:]),
   71|         "passed": ok,
   72|     }

### agent.modes.truth_mode:_hygiene_pack  (src/agent/modes/truth_mode.py:283-374)
  283| def _hygiene_pack(notes: str = "", prior_json: str = "") -> dict:
  284|     prior: dict = {}
  285|     if prior_json:
  286|         try:
  287|             prior = json.loads(prior_json)
  288|         except json.JSONDecodeError:
  289|             prior = {"raw": prior_json[:4000]}
  290| 
  291|     out_dir = _REPO / "results" / "hygiene"
  292|     out_dir.mkdir(parents=True, exist_ok=True)
  293|     slug = _now_slug()
  294|     rel = f"results/hygiene/pack_{slug}.json"
  295|     path = _REPO / Path(rel)
  296| 
  297|     # Derive overall gate from prior tool metrics if present
  298|     checks: Dict[str, Any] = {}
  299|     if isinstance(prior, dict):
  300|         # Flatten common keys from merge_metrics-style blobs
  301|         for key in (
  302|             "construction_protocol",
  303|             "feature_math_lint",
  304|             "script_census",
  305|             "citation_floor",
  306|             "passed",
  307|             "returncode",
  308|             "status",
  309|             "census_json",
  310|             "check",
  311|         ):
  312|             if key in prior:
  313|                 checks[key] = prior[key]
  314|         # tools_run list if present
  315|         if "tools_run" in prior:
  316|             checks["tools_run"] = prior["tools_run"]
  317| 
  318|     pack = {
  319|         "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  320|         "product": "GrokAgenticAI",
  321|         "specialist": "TruthJanitor",
  322|         "notes": notes or "",
  323|         "prior": prior,
  324|         "checks": checks,
  325|         "authority": "governance_hygiene_only",
  326|         "disclaimer": (
  327|             "Not a finding registration; not a promotion; does not edit docs/, "
  328|             "configs/production/, or ontology. Operator may act on recommendations."
  329|         ),
  330|         "recommendations": [
  331|             "If construction_check failed: open REPOSITORY_CONSTRUCTION_PROTOCOL.md and run validate-completion for the active manifest.",
  332|             "If feature_math_lint failed: do not invent formulas — register via ontology/registry first.",
  333|             "If script_census shows unregistered scripts: SITS flow (census --write-stubs → seed → matrix) with confirm.",
  334|             "If citation_floor failed: update citations in the same turn as code moves (CLAUDE.md §6.3).",
  335|             "DOC_DRIFT auto-fix only when unambiguous; AMBIGUOUS/finding reverse requires User approval (§6.2).",
  336|         ],
  337|     }
  338|     path.write_text(json.dumps(pack, indent=2, default=str), encoding="utf-8")
  339|     md_rel = str(Path(rel).with_suffix(".md")).replace("\\", "/")
  340|     md_path = _REPO / Path(md_rel)
  341|     md_body = (
  342|         f"# Hygiene pack — TruthJanitor\n\n"
  343|         f"- Product: GrokAgenticAI / TruthJanitor\n"
  344|         f"- Time: {pack['ts']}\n"
  345|         f"- Authority: governance hygiene only\n\n"
  346|         f"## Notes\n{notes or '_none_'}\n\n"
  347|         f"## Recommendations\n"
  348|         + "\n".join(f"- {r}" for r in pack["recommendations"])
  349|         + f"\n\n## Prior metrics\n```json\n{json.dumps(prior, indent=2, default=str)[:8000]}\n```\n"
  350|     )
  351|     md_path.write_text(md_body, encoding="utf-8")
  352| 
  353|     try:
  354|         path_out = str(path.relative_to(_REPO)).replace("\\", "/")
  355|     except ValueError:
  356|         path_out = rel
  357| 
  358|     # Overall pass if no hard fail in prior status fields
  359|     overall = True
  360|     if isinstance(prior, dict):
  361|         if prior.get("status") in ("error", "fail", "fatal"):
  362|             overall = False
  363|         if prior.get("passed") is False:
  364|             overall = False
  365| 
  366|     return {
  367|         "status": "ok",
  368|         "hygiene_pack": True,
  369|         "hygiene_path": path_out,
  370|         "markdown_path": md_rel,
  371|         "truth.complete": True,
  372|         "hygiene.passed": overall,
  373|         "authority": "governance_hygiene_only",
  374|     }
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_registry:register_tool  src/agent/tool_registry.py:34  `def register_tool(`  - Decorator to register a function as an agent tool.
- governance.semantic_grounding:SemanticGrounder.ground  src/governance/semantic_grounding.py:418  `def ground(`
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


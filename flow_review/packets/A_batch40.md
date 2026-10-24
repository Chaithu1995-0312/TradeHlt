
============================== PACKET A-0039 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0039 (tier A) - root config_layer.insight_reporter:InsightReporter.backtest_summary
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): InsightReporter.backtest_summary -> _safe_fmt -> InsightReporter._generate -> llm_insight -> build_insight_prompt -> _fallback_insight -> InsightReporter._record
- Called from: config_layer.insight_reporter:InsightReporter.eval_report, config_layer.insight_reporter:InsightReporter.regime_alert, config_layer.insight_reporter:InsightReporter.session_summary, config_layer.insight_reporter:InsightReporter.trade_decision

CODE (only these functions are under review; STUBS are context only)
### config_layer.insight_reporter:InsightReporter.backtest_summary  (src/config_layer/insight_reporter.py:237-266)
  237|     def backtest_summary(
  238|         self,
  239|         metrics: Dict[str, Any],
  240|     ) -> str:
  241|         """
  242|         Narrate an overall backtest result.
  243| 
  244|         Parameters
  245|         ----------
  246|         metrics : dict from backtest run. Expected keys:
  247|                   total_trades, win_rate, expectancy_rr, max_drawdown_pct,
  248|                   sharpe (optional), expansions (optional), retests (optional)
  249| 
  250|         Returns
  251|         -------
  252|         str — narrative string
  253|         """
  254|         context = {
  255|             "symbol":           self.symbol,
  256|             "total_trades":     _safe_fmt(metrics.get("total_trades", metrics.get("approved_trades"))),
  257|             "win_rate":         _safe_fmt(metrics.get("win_rate")),
  258|             "expectancy_rr":    _safe_fmt(metrics.get("expectancy_rr")),
  259|             "max_drawdown_pct": _safe_fmt(metrics.get("max_drawdown_pct")),
  260|             "sharpe":           _safe_fmt(metrics.get("sharpe")),
  261|             "expansions":       _safe_fmt(metrics.get("expansions")),
  262|             "retests":          _safe_fmt(metrics.get("retests")),
  263|         }
  264|         narrative = self._generate("backtest_summary", context)
  265|         self._record("BACKTEST", narrative)
  266|         return narrative

### config_layer.insight_reporter:_safe_fmt  (src/config_layer/insight_reporter.py:58-67)
   58| def _safe_fmt(value: Any, fmt: str = "") -> Any:
   59|     """Return formatted value or 'N/A' if None."""
   60|     if value is None:
   61|         return "N/A"
   62|     if fmt:
   63|         try:
   64|             return format(value, fmt)
   65|         except (TypeError, ValueError):
   66|             return str(value)
   67|     return value

### config_layer.insight_reporter:InsightReporter._generate  (src/config_layer/insight_reporter.py:347-353)
  347|     def _generate(self, report_type: str, context: dict) -> str:
  348|         """Call LLM or fallback, return narrative string."""
  349|         if self.enabled:
  350|             narrative = llm_insight(context, report_type)
  351|         else:
  352|             narrative = _fallback_insight(context, report_type)
  353|         return narrative

### config_layer.llm_narrative:llm_insight  (src/config_layer/llm_narrative.py:149-212)
  149| def llm_insight(
  150|     context: dict,
  151|     report_type: str,
  152|     endpoint: str = SERVER_URL,
  153|     max_tokens: int = _INSIGHT_MAX_TOKENS,
  154|     timeout: float = 8.0,
  155| ) -> str:
  156|     """
  157|     Call the local inference server for a narrative insight report.
  158| 
  159|     Unlike llm_score() which returns a float, this returns a natural-language
  160|     string. Used by insight_reporter.py for trade/session/eval narration.
  161| 
  162|     Parameters
  163|     ----------
  164|     context     : dict with values for the prompt template
  165|     report_type : one of 'trade_decision', 'session_summary', 'eval_report',
  166|                   'backtest_summary', 'regime_alert'
  167|     endpoint    : inference server URL (default: SERVER_URL)
  168|     max_tokens  : max tokens to generate (default: from config)
  169|     timeout     : request timeout in seconds (default: 8.0)
  170| 
  171|     Returns
  172|     -------
  173|     str — generated narrative, or a static fallback string on failure
  174|     """
  175|     try:
  176|         prompt = build_insight_prompt(context, report_type)
  177|     except Exception as e:
  178|         logger.error("llm_insight: failed to build prompt: %s", e)
  179|         return _fallback_insight(context, report_type)
  180| 
  181|     payload = {
  182|         "prompt": prompt,
  183|         "n_predict": max_tokens,
  184|         "temperature": _INSIGHT_TEMPERATURE,
  185|         "stop": ["\n\n", "---"],
  186|         "cache_prompt": False,
  187|     }
  188| 
  189|     data = json.dumps(payload).encode("utf-8")
  190|     req = urllib.request.Request(
  191|         endpoint, data=data, headers={"Content-Type": "application/json"}
  192|     )
  193| 
  194|     try:
  195|         with urllib.request.urlopen(req, timeout=timeout) as response:
  196|             result = json.loads(response.read().decode("utf-8"))
  197|             raw = result.get("content", "").strip()
  198|             if raw:
  199|                 logger.debug("LLM insight (%s): %s...", report_type, raw[:120])
  200|                 return raw
  201|             logger.warning("llm_insight: empty response from server, using fallback")
  202|             return _fallback_insight(context, report_type)
  203| 
  204|     except urllib.error.URLError as e:
  205|         if isinstance(e.reason, TimeoutError):
  206|             logger.warning("llm_insight: server timed out (>%ss), using fallback", timeout)
  207|         else:
  208|             logger.warning("llm_insight: server unreachable (%s), using fallback", e)
  209|         return _fallback_insight(context, report_type)
  210|     except Exception as e:
  211|         logger.error("llm_insight: unexpected error: %s, using fallback", e)
  212|         return _fallback_insight(context, report_type)

### config_layer.llm_narrative:build_insight_prompt  (src/config_layer/llm_narrative.py:111-146)
  111| def build_insight_prompt(context: dict, report_type: str) -> str:
  112|     """
  113|     Build a generative narrative prompt for the local LLM.
  114| 
  115|     Parameters
  116|     ----------
  117|     context     : dict of values matching the template's {placeholders}
  118|     report_type : one of 'trade_decision', 'session_summary', 'eval_report',
  119|                   'backtest_summary', 'regime_alert'
  120| 
  121|     Returns
  122|     -------
  123|     str — formatted prompt ready for the inference server
  124| 
  125|     Raises
  126|     ------
  127|     ValueError  if report_type is not in _INSIGHT_PROMPTS
  128|     """
  129|     template = _INSIGHT_PROMPTS.get(report_type)
  130|     if template is None:
  131|         raise ValueError(
  132|             f"Unknown report_type '{report_type}'. "
  133|             f"Valid types: {list(_INSIGHT_PROMPTS.keys())}"
  134|         )
  135|     safe_ctx = {k: (v if v is not None else "N/A") for k, v in context.items()}
  136|     # Fill any missing placeholders with "N/A"
  137|     all_keys = re.findall(r"\{(\w+)\}", template)
  138|     for k in all_keys:
  139|         safe_ctx.setdefault(k, "N/A")
  140|     try:
  141|         return template.format_map(safe_ctx)
  142|     except Exception as e:
  143|         logger.warning(
  144|             "build_insight_prompt: format error for report_type='%s': %s", report_type, e
  145|         )
  146|         return template.format_map({k: "N/A" for k in all_keys})

### config_layer.llm_narrative:_fallback_insight  (src/config_layer/llm_narrative.py:215-257)
  215| def _fallback_insight(context: dict, report_type: str) -> str:
  216|     """
  217|     Static fallback when the LLM server is unavailable.
  218|     Mirrors what a static logger would have produced.
  219|     """
  220|     if report_type == "trade_decision":
  221|         return (
  222|             f"Trade decision: {context.get('decision', 'N/A')} "
  223|             f"(reason: {context.get('reason', 'N/A')}). "
  224|             f"Gaussian={context.get('ema_momentum_kernel_score', 'N/A')}, "
  225|             f"ML expected RR={context.get('ml_expected_rr', 'N/A')}, "
  226|             f"win prob={context.get('ml_win_prob', 'N/A')}."
  227|         )
  228|     elif report_type == "session_summary":
  229|         return (
  230|             f"Session {context.get('session', 'N/A')} on {context.get('symbol', 'N/A')}: "
  231|             f"{context.get('approved_trades', 'N/A')} approved trades, "
  232|             f"win rate {context.get('win_rate', 'N/A')}, "
  233|             f"net RR {context.get('net_rr', 'N/A')}, "
  234|             f"max drawdown {context.get('max_drawdown', 'N/A')}."
  235|         )
  236|     elif report_type == "eval_report":
  237|         return (
  238|             f"Model evaluation ({context.get('model_type', 'N/A')}): "
  239|             f"n={context.get('n_samples', 'N/A')}, "
  240|             f"corr(expected_rr, pnl)={context.get('corr_expected_rr', 'N/A')}, "
  241|             f"calibration error={context.get('calibration_error', 'N/A')}."
  242|         )
  243|     elif report_type == "backtest_summary":
  244|         return (
  245|             f"Backtest {context.get('symbol', 'N/A')}: "
  246|             f"{context.get('total_trades', 'N/A')} trades, "
  247|             f"win rate {context.get('win_rate', 'N/A')}, "
  248|             f"expectancy {context.get('expectancy_rr', 'N/A')}, "
  249|             f"max drawdown {context.get('max_drawdown_pct', 'N/A')}."
  250|         )
  251|     elif report_type == "regime_alert":
  252|         return (
  253|             f"Regime shift: {context.get('prev_regime', 'N/A')} → "
  254|             f"{context.get('curr_regime', 'N/A')} "
  255|             f"on {context.get('symbol', 'N/A')} ({context.get('session', 'N/A')})."
  256|         )
  257|     return f"[{report_type}] " + str(context)

### config_layer.insight_reporter:InsightReporter._record  (src/config_layer/insight_reporter.py:355-362)
  355|     def _record(self, tag: str, narrative: str) -> None:
  356|         """Log and accumulate a report entry."""
  357|         ts = datetime.now().strftime("%H:%M:%S")
  358|         log.info(f"[{tag}] {narrative}")
  359|         if self.verbose:
  360|             print(f"\n[InsightReporter | {tag} | {ts}]\n{narrative}\n")
  361|         entry = f"## [{tag}] — {ts}\n\n{narrative}"
  362|         self._entries.append(entry)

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


============================== PACKET A-0040 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0040 (tier A) - root config_layer.llm_inference_client:_load_dotenv
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_dotenv -> _require_lg [i] -> llm_chat [i] -> _groq_available -> _groq_request -> __getattr__ [i]
- Called from: agent.agent_core:AgentCore._llm_chat, agent.intent_router:IntentRouter._llm_classify, agent.modes.copilot_mode:_advise_veto, config_layer.llm_scorer:_groq_score, config_layer.llm_scorer:llm_score

CODE (only these functions are under review; STUBS are context only)
### config_layer.llm_inference_client:_load_dotenv  (src/config_layer/llm_inference_client.py:36-66)
   36| def _load_dotenv(start: Path = Path(__file__).resolve()) -> None:
   37|     """
   38|     Walk up from *start* until a .env file is found, then inject any
   39|     KEY=VALUE pairs into os.environ (existing env vars are NOT overwritten).
   40| 
   41|     Supports:
   42|       - KEY=VALUE  and  KEY="VALUE"  and  KEY='VALUE'
   43|       - Inline # comments after the value
   44|       - Blank lines and full-line # comments are ignored
   45|       - export KEY=VALUE  prefix is stripped
   46|     """
   47|     for parent in [start, *start.parents]:
   48|         dotenv = parent / ".env"
   49|         if dotenv.is_file():
   50|             try:
   51|                 for raw in dotenv.read_text(encoding="utf-8").splitlines():
   52|                     line = raw.strip()
   53|                     if not line or line.startswith("#"):
   54|                         continue
   55|                     line = line.removeprefix("export").strip()
   56|                     if "=" not in line:
   57|                         continue
   58|                     key, _, val = line.partition("=")
   59|                     key = key.strip()
   60|                     val = val.split("#")[0].strip().strip("\"'")
   61|                     if key and key not in os.environ:
   62|                         os.environ[key] = val
   63|                 logger.debug("Loaded .env from %s", dotenv)
   64|             except Exception as exc:
   65|                 logger.debug("Could not load .env at %s: %s", dotenv, exc)
   66|             return  # stop at first .env found

### config_layer.llm_inference_client:llm_chat  (src/config_layer/llm_inference_client.py:185-281)
  185| def llm_chat(
  186|     messages: list[dict],
  187|     max_tokens: int = _CHAT_MAX_TOKENS,
  188|     stop: list[str] | None = None,
  189|     temperature: float = _CHAT_TEMPERATURE,
  190|     endpoint: str = SERVER_URL,
  191| ) -> str:
  192|     """
  193|     Multi-turn chat with the local inference server, with Groq fallback.
  194| 
  195|     Flattens a messages list to BitNet-compatible prompt format
  196|     (<|system|> / <|user|> / <|assistant|> markers).
  197| 
  198|     Parameters
  199|     ----------
  200|     messages    : list of {"role": "system"|"user"|"assistant", "content": str}
  201|     max_tokens  : max tokens to generate
  202|     stop        : stop sequences (defaults to _CHAT_STOP_SEQS)
  203|     temperature : sampling temperature (0.0 = deterministic)
  204|     endpoint    : inference server URL
  205| 
  206|     Returns
  207|     -------
  208|     str — raw model output; "" on all-backend failure so callers handle gracefully
  209|     """
  210|     global FAIL_COUNT
  211| 
  212|     parts = []
  213|     for msg in messages:
  214|         role = msg.get("role", "user")
  215|         content = msg.get("content", "")
  216|         if role == "system":
  217|             parts.append(f"<|system|>\n{content}")
  218|         elif role == "user":
  219|             parts.append(f"<|user|>\n{content}")
  220|         elif role == "assistant":
  221|             parts.append(f"<|assistant|>\n{content}")
  222|     parts.append("<|assistant|>")  # open assistant turn
  223|     prompt = "\n".join(parts)
  224| 
  225|     # Debug: print full prompt being sent to LLM
  226|     print("\n" + "=" * 80)
  227|     print("📤 LLM FULL INPUT PAYLOAD:")
  228|     print(prompt)
  229|     print("=" * 80 + "\n")
  230| 
  231|     # ── Try primary endpoint ────────────────────────────────────────────────
  232|     try:
  233|         payload = {
  234|             "prompt": prompt,
  235|             "n_predict": max_tokens,
  236|             "temperature": temperature,
  237|             "stop": stop if stop is not None else _CHAT_STOP_SEQS,
  238|             "cache_prompt": False,
  239|         }
  240|         data = json.dumps(payload).encode("utf-8")
  241|         req = urllib.request.Request(
  242|             endpoint, data=data, headers={"Content-Type": "application/json"}
  243|         )
  244|         with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
  245|             result = json.loads(response.read().decode("utf-8"))
  246|             raw = result.get("content", "").strip()
  247|             logger.debug("llm_chat (%d chars): %s", len(raw), raw[:80])
  248|             FAIL_COUNT = 0
  249|             return raw
  250|     except (urllib.error.URLError, TimeoutError):
  251|         pass
  252| 
  253|     # ── Groq fallback ───────────────────────────────────────────────────────
  254|     if _groq_available():
  255|         logger.debug("llm_chat: local server unreachable, falling back to Groq cloud")
  256|         raw = _groq_request(
  257|             messages=messages,
  258|             max_tokens=max_tokens,
  259|             temperature=temperature,
  260|             stop=stop if stop is not None else _CHAT_STOP_SEQS,
  261|         )
  262|         if raw:
  263|             logger.debug("llm_chat (Groq) (%d chars): %s", len(raw), raw[:80])
  264|             FAIL_COUNT = 0
  265|             return raw
  266|         logger.debug("llm_chat: Groq fallback also failed")
  267| 
  268|     # ── All endpoints failed ────────────────────────────────────────────────
  269|     FAIL_COUNT += 1
  270|     if FAIL_COUNT == _FAIL_COUNT_DISABLE:
  271|         logger.warning(
  272|             "llm_chat: all endpoints unreachable after %d attempts. "
  273|             "Circuit breaker activated. Suppressing future warnings.",
  274|             _FAIL_COUNT_DISABLE,
  275|         )
  276|     elif FAIL_COUNT < _FAIL_COUNT_DISABLE:
  277|         logger.warning(
  278|             "llm_chat: server unreachable, attempt %d/%d, returning empty string",
  279|             FAIL_COUNT, _FAIL_COUNT_DISABLE,
  280|         )
  281|     return ""

### config_layer.llm_inference_client:_groq_available  (src/config_layer/llm_inference_client.py:115-125)
  115| def _groq_available() -> bool:
  116|     """Return True iff Groq fallback is enabled AND an API key is present."""
  117|     if not _GROQ_FALLBACK_ENABLED:
  118|         return False
  119|     if not _GROQ_API_KEY:
  120|         logger.warning(
  121|             "llama_gate: GROQ_API_KEY not set — Groq fallback disabled. "
  122|             "Add it to the .env file at the repo root: GROQ_API_KEY=gsk_..."
  123|         )
  124|         return False
  125|     return True

### config_layer.llm_inference_client:_groq_request  (src/config_layer/llm_inference_client.py:128-172)
  128| def _groq_request(
  129|     messages: list[dict],
  130|     max_tokens: int,
  131|     temperature: float,
  132|     stop: list[str] | None = None,
  133| ) -> str:
  134|     """
  135|     POST to the Groq chat-completions endpoint via stdlib urllib (no openai package).
  136| 
  137|     Returns the assistant content string, or "" on any error.
  138|     """
  139|     payload: dict = {
  140|         "model": _GROQ_MODEL,
  141|         "messages": messages,
  142|         "max_tokens": max_tokens,
  143|         "temperature": temperature,
  144|     }
  145|     if stop:
  146|         payload["stop"] = stop
  147| 
  148|     data = json.dumps(payload).encode("utf-8")
  149|     req = urllib.request.Request(
  150|         _GROQ_ENDPOINT,
  151|         data=data,
  152|         headers={
  153|             "Content-Type": "application/json",
  154|             "Authorization": f"Bearer {_GROQ_API_KEY}",
  155|             # Cloudflare 1010 blocks Python's default urllib UA — mimic the Groq SDK
  156|             "User-Agent": "groq-python/0.9.0",
  157|         },
  158|     )
  159|     try:
  160|         with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as resp:
  161|             body = json.loads(resp.read().decode("utf-8"))
  162|             return body["choices"][0]["message"]["content"].strip()
  163|     except urllib.error.HTTPError as exc:
  164|         logger.error(
  165|             "_groq_request: HTTP %s — %s",
  166|             exc.code,
  167|             exc.read().decode("utf-8", errors="replace")[:200],
  168|         )
  169|         return ""
  170|     except Exception as exc:
  171|         logger.error("_groq_request: failed: %s", exc)
  172|         return ""

### config_layer.llm_inference_client:__getattr__  (src/config_layer/llm_inference_client.py:309-341)
  309| def __getattr__(name: str):  # noqa: N807 — PEP 562 module-level __getattr__
  310|     """Lazy backward-compat re-export; triggered by ``from llm_inference_client import X``."""
  311|     import sys as _sys
  312|     _mod = _sys.modules[__name__]
  313| 
  314|     if name in _SCORER_NAMES:
  315|         from config_layer.llm_scorer import (       # noqa: PLC0415
  316|             build_prompt, llm_score, llm_score_safe, llm_score_batch,
  317|             llm_score_cached, cached_llm_score, LLMEndpointUnavailableError,
  318|             _groq_score,
  319|         )
  320|         # Cache on the module object so subsequent access is O(1) dict lookup.
  321|         _mod.build_prompt              = build_prompt
  322|         _mod.llm_score                 = llm_score
  323|         _mod.llm_score_safe            = llm_score_safe
  324|         _mod.llm_score_batch           = llm_score_batch
  325|         _mod.llm_score_cached          = llm_score_cached
  326|         _mod.cached_llm_score          = cached_llm_score
  327|         _mod.LLMEndpointUnavailableError = LLMEndpointUnavailableError
  328|         _mod._groq_score               = _groq_score
  329|         return locals()[name]
  330| 
  331|     if name in _NARRATIVE_NAMES:
  332|         from config_layer.llm_narrative import (    # noqa: PLC0415
  333|             _INSIGHT_PROMPTS, build_insight_prompt, llm_insight, _fallback_insight,
  334|         )
  335|         _mod._INSIGHT_PROMPTS      = _INSIGHT_PROMPTS
  336|         _mod.build_insight_prompt  = build_insight_prompt
  337|         _mod.llm_insight           = llm_insight
  338|         _mod._fallback_insight     = _fallback_insight
  339|         return locals()[name]
  340| 
  341|     raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _require_lg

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


============================== PACKET A-0041 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0041 (tier A) - root config_layer.llm_scorer:llm_score_batch
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): llm_score_batch -> llm_score -> build_prompt -> _append_llm_audit -> _groq_score
- Called from: config_layer.llm_scorer:cached_llm_score, config_layer.llm_scorer:llm_score_safe, scripts.training.auto_tuner_gemini_gate:fitness, scripts.training.auto_tuner_multi:fitness_single

CODE (only these functions are under review; STUBS are context only)
### config_layer.llm_scorer:llm_score_batch  (src/config_layer/llm_scorer.py:226-268)
  226| def llm_score_batch(
  227|     metrics_list: list[dict],
  228|     endpoint: str = SERVER_URL,
  229|     fail_on_unavailable: bool = False,
  230| ) -> list[float]:
  231|     """
  232|     Score a batch of metrics dicts via the LLM inference server.
  233| 
  234|     Returns list[float] of length len(metrics_list), each in [0.0, 1.0].
  235|     Raises LLMEndpointUnavailableError if fail_on_unavailable=True and the
  236|     endpoint is unreachable after all items are scored.
  237|     """
  238|     if not metrics_list:
  239|         return []
  240| 
  241|     scores: list[float] = []
  242|     for metrics in metrics_list:
  243|         try:
  244|             scores.append(llm_score(metrics, endpoint=endpoint))
  245|         except Exception as exc:
  246|             logger.error("llm_score_batch: unexpected error scoring item: %s", exc)
  247|             scores.append(1.0)  # fail-open neutral
  248| 
  249|     if fail_on_unavailable and scores:
  250|         probe_payload = json.dumps(
  251|             {"prompt": "test", "n_predict": 1, "temperature": 0.0}
  252|         ).encode("utf-8")
  253|         probe_req = urllib.request.Request(
  254|             endpoint,
  255|             data=probe_payload,
  256|             headers={"Content-Type": "application/json"},
  257|         )
  258|         try:
  259|             with urllib.request.urlopen(probe_req, timeout=_PROBE_TIMEOUT):
  260|                 pass
  261|         except Exception as probe_exc:
  262|             raise LLMEndpointUnavailableError(
  263|                 f"llm_score_batch: LLM endpoint '{endpoint}' is unavailable. "
  264|                 f"Probe failed: {probe_exc}. "
  265|                 "Either start the inference server or set fail_on_unavailable=False."
  266|             ) from probe_exc
  267| 
  268|     return scores

### config_layer.llm_scorer:llm_score  (src/config_layer/llm_scorer.py:112-223)
  112| def llm_score(metrics: dict, endpoint: str = SERVER_URL) -> float:
  113|     """
  114|     Score a metrics dict via the local inference server with Groq fallback.
  115| 
  116|     Returns 1.0 on failure (fail-open). Every call is appended to
  117|     logs/llm_audit.jsonl regardless of outcome.
  118| 
  119|     Fallback chain:
  120|         1. Local llama.cpp server (SERVER_URL)
  121|         2. Groq cloud API  ← if groq_fallback_enabled=true and local fails
  122|         3. fail-open 1.0   ← if both unavailable
  123|     """
  124|     from config_layer.llm_inference_client import _GROQ_FALLBACK_ENABLED, _GROQ_API_KEY
  125| 
  126|     prompt = build_prompt(metrics)
  127|     _t0 = _time.time()
  128| 
  129|     # ── 1. Try local llama.cpp ──────────────────────────────────────────────
  130|     payload = {
  131|         "prompt": prompt,
  132|         "n_predict": _SCORE_N_PREDICT,
  133|         "temperature": _SCORE_TEMPERATURE,
  134|         "cache_prompt": True,
  135|     }
  136|     data = json.dumps(payload).encode("utf-8")
  137|     req = urllib.request.Request(
  138|         endpoint, data=data, headers={"Content-Type": "application/json"}
  139|     )
  140| 
  141|     _local_error: str | None = None
  142|     try:
  143|         with urllib.request.urlopen(req, timeout=_REQUEST_TIMEOUT) as response:
  144|             result = json.loads(response.read().decode("utf-8"))
  145|             raw_output = result.get("content", "").strip()
  146|             logger.debug("Local LLM raw output: '%s'", raw_output)
  147| 
  148|             match = re.search(r"\b(0\.\d+|1\.0|0\.0)\b", raw_output)
  149|             if match:
  150|                 score = max(0.0, min(1.0, float(match.group(1))))
  151|                 _append_llm_audit({
  152|                     "ts":            _time.strftime("%Y-%m-%dT%H:%M:%S"),
  153|                     "elapsed_ms":    round((_time.time() - _t0) * 1000, 1),
  154|                     "source":        "local",
  155|                     "endpoint":      endpoint,
  156|                     "model":         "llama.cpp-local",
  157|                     "status":        "ok",
  158|                     "input_metrics": metrics,
  159|                     "prompt":        prompt,
  160|                     "raw_output":    raw_output,
  161|                     "parsed_score":  score,
  162|                 })
  163|                 logger.info("llm_score [local] → %.4f  raw='%s'", score, raw_output)
  164|                 return score
  165|             logger.warning("Local LLM: could not parse float from '%s'.", raw_output)
  166|             _local_error = f"parse_failed: '{raw_output}'"
  167| 
  168|     except urllib.error.URLError as e:
  169|         _local_error = (
  170|             f"{'timeout' if isinstance(e.reason, TimeoutError) else 'url_error'}: {e}"
  171|         )
  172|         logger.warning("Local LLM unavailable (%s) — trying Groq fallback.", _local_error)
  173|     except Exception as e:
  174|         _local_error = f"exception: {e}"
  175|         logger.error("Local LLM unexpected error (%s) — trying Groq fallback.", _local_error)
  176| 
  177|     # ── 2. Groq fallback ───────────────────────────────────────────────────
  178|     if _groq_available():
  179|         groq_score_val, groq_raw = _groq_score(prompt)
  180|         if groq_raw:
  181|             _append_llm_audit({
  182|                 "ts":            _time.strftime("%Y-%m-%dT%H:%M:%S"),
  183|                 "elapsed_ms":    round((_time.time() - _t0) * 1000, 1),
  184|                 "source":        "groq",
  185|                 "endpoint":      f"groq:{_GROQ_MODEL}",
  186|                 "model":         _GROQ_MODEL,
  187|                 "status":        "ok",
  188|                 "input_metrics": metrics,
  189|                 "prompt":        prompt,
  190|                 "raw_output":    groq_raw,
  191|                 "parsed_score":  groq_score_val,
  192|                 "local_error":   _local_error,
  193|             })
  194|             logger.info(
  195|                 "llm_score [groq:%s] → %.4f  raw='%s'",
  196|                 _GROQ_MODEL, groq_score_val, groq_raw,
  197|             )
  198|             return groq_score_val
  199|         logger.warning("llm_score: Groq also failed — falling to fail-open.")
  200| 
  201|     # ── 3. fail-open neutral ────────────────────────────────────────────────
  202|     # Neutral = 1.0 (multiplier no-op), not 0.5 — the documented contract
  203|     # (module docstring, CLAUDE.md §4, tests/test_llm_connectivity.py). The LLM is an
  204|     # advisory tie-breaker; a failed backend must NOT pull the fused score toward 0.
  205|     logger.warning(
  206|         "llm_score: all backends failed (local=%s, groq_enabled=%s, groq_key_set=%s). "
  207|         "Returning 1.0 (fail-open neutral).",
  208|         _local_error, _GROQ_FALLBACK_ENABLED, bool(_GROQ_API_KEY),
  209|     )
  210|     _append_llm_audit({
  211|         "ts":            _time.strftime("%Y-%m-%dT%H:%M:%S"),
  212|         "elapsed_ms":    round((_time.time() - _t0) * 1000, 1),
  213|         "source":        "failopen",
  214|         "endpoint":      endpoint,
  215|         "model":         None,
  216|         "status":        "failopen",
  217|         "input_metrics": metrics,
  218|         "prompt":        prompt,
  219|         "raw_output":    None,
  220|         "parsed_score":  1.0,
  221|         "local_error":   _local_error,
  222|     })
  223|     return 1.0

### config_layer.llm_scorer:build_prompt  (src/config_layer/llm_scorer.py:59-74)
   59| def build_prompt(metrics: dict) -> str:
   60|     """Constructs a strict, zero-shot prompt forcing a numeric output in [0.0, 1.0]."""
   61|     return (
   62|         "You are a strict quantitative trading risk evaluator. "
   63|         "Review the following backtest metrics and output a single float between "
   64|         "0.0 (terrible, high risk of overfitting) and 1.0 (excellent, robust). "
   65|         "Do not include any other text, explanations, or formatting.\n\n"
   66|         "Metrics:\n"
   67|         f"Win Rate: {metrics.get('win_rate', 0):.2%}\n"
   68|         f"Expectancy: {metrics.get('expectancy_rr', 0):.2f}R\n"
   69|         f"Trades: {metrics.get('approved_trades', 0)}\n"
   70|         f"Max Drawdown: {metrics.get('max_drawdown_pct', 0):.2%}\n"
   71|         f"Expansions to Retests Ratio: {metrics.get('retests', 0)} / "
   72|         f"{max(metrics.get('expansions', 1), 1)}\n\n"
   73|         "Score:"
   74|     )

### config_layer.llm_inference_client:_append_llm_audit  (src/config_layer/llm_inference_client.py:175-182)
  175| def _append_llm_audit(record: dict) -> None:
  176|     """Append one JSONL line to the LLM audit log (fire-and-forget, never raises)."""
  177|     try:
  178|         Path(_LLM_AUDIT_LOG).parent.mkdir(parents=True, exist_ok=True)
  179|         with open(_LLM_AUDIT_LOG, "a", encoding="utf-8") as _f:
  180|             _f.write(json.dumps(record) + "\n")
  181|     except Exception as _exc:
  182|         logger.debug("llm_audit write failed: %s", _exc)

### config_layer.llm_scorer:_groq_score  (src/config_layer/llm_scorer.py:77-109)
   77| def _groq_score(prompt: str) -> tuple[float, str]:
   78|     """
   79|     Call Groq cloud API to score a prompt string via stdlib urllib.
   80| 
   81|     Returns (score, raw_output) — score in [0.0, 1.0], or (1.0, "") on failure.
   82|     Raises nothing.
   83|     """
   84|     if not _groq_available():
   85|         return 1.0, ""  # fail-open neutral (see docstring; CLAUDE.md §4)
   86| 
   87|     # Late-bind _groq_request through the parent module so that monkeypatch
   88|     # on llm_inference_client._groq_request (the standard test pattern) is
   89|     # visible here at call time, not just at module-load time.
   90|     import config_layer.llm_inference_client as _client
   91|     _groq_req = getattr(_client, "_groq_request", _groq_request)
   92| 
   93|     raw = _groq_req(
   94|         messages=[{"role": "user", "content": prompt}],
   95|         max_tokens=_GROQ_SCORE_MAX_TOKENS,
   96|         temperature=_GROQ_SCORE_TEMPERATURE,
   97|     )
   98|     logger.debug("_groq_score raw output: '%s'", raw)
   99| 
  100|     if not raw:
  101|         return 1.0, ""  # fail-open neutral
  102| 
  103|     match = re.search(r"\b(0\.\d+|1\.0|0\.0)\b", raw)
  104|     if match:
  105|         score = max(0.0, min(1.0, float(match.group(1))))
  106|         logger.info("_groq_score → %.4f  (model=%s  raw='%s')", score, _GROQ_MODEL, raw)
  107|         return score, raw
  108|     logger.warning("_groq_score: could not parse float from '%s'. Returning 1.0 (fail-open neutral).", raw)
  109|     return 1.0, raw
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.llm_inference_client:_groq_available  src/config_layer/llm_inference_client.py:115  `def _groq_available() -> bool:`  - Return True iff Groq fallback is enabled AND an API key is present.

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


============================== PACKET A-0044 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0044 (tier A) - root config_layer.market_router:get_crt_config
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_crt_config
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with

CODE (only these functions are under review; STUBS are context only)
### config_layer.market_router:get_crt_config  (src/config_layer/market_router.py:89-116)
   89| def get_crt_config(instrument: str) -> CRTConfig:
   90|     """
   91|     INTERNAL USE ONLY. NOT CALLED since EPIC-84 (2026-09-28): ConfigBuilder no longer uses a
   92|     router base, because a class profile is a partial field set and CRTConfig has no code
   93|     defaults to fill the rest. Constructing from an incomplete profile raises TypeError.
   94|     Use ConfigBuilder.from_production(instrument) instead. Kept (never delete) for history.
   95|     """
   96|     import traceback
   97|     stack = traceback.extract_stack()
   98|     # Allow calls only from config_builder.py
   99|     callers = [frame.filename for frame in stack]
  100|     if not any("config_builder" in f for f in callers):
  101|         raise RuntimeError(
  102|             "Direct get_crt_config() usage is FORBIDDEN.\n"
  103|             "Use: from config_builder import ConfigBuilder\n"
  104|             "     cfg = ConfigBuilder.build(instrument)"
  105|         )
  106| 
  107|     market_type = classify_market(instrument)
  108|     cfg = _load_router_cfg()
  109|     classes: Dict[str, dict] = cfg["classes"]
  110|     if market_type not in classes:
  111|         raise UnknownInstrumentError(
  112|             f"market_router.classes has no profile for class {market_type!r} "
  113|             f"(instrument={instrument!r}). Known classes: {sorted(classes)}. "
  114|             "Add it to configs/production/<ACTIVE_VERSION>.json market_router.classes."
  115|         )
  116|     return CRTConfig(**classes[market_type])
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.market_router:classify_market  src/config_layer/market_router.py:59  `def classify_market(instrument: str) -> str:`  - Return the market class (e.g. "FOREX" / "CRYPTO") for `instrument`.
- config_layer.market_router:_load_router_cfg  src/config_layer/market_router.py:43  `def _load_router_cfg() -> dict:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.state_identity.CRTConfig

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


============================== PACKET A-0045 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0045 (tier A) - root config_layer.model_paths:ModelPaths.resolve
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModelPaths.resolve
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.model_paths:ModelPaths.resolve  (src/config_layer/model_paths.py:46-54)
   46|     def resolve(cls, rel: str | Path, *, repo_root: Path | None = None) -> Path:
   47|         """Join a models-relative or repo-relative path under optional repo_root."""
   48|         p = Path(str(rel).replace("\\", "/"))
   49|         if p.is_absolute():
   50|             return p
   51|         base = repo_root if repo_root is not None else Path(".")
   52|         # Strip leading "models/" if already under ROOT to avoid double-join mistakes
   53|         # when callers pass registry model_file values.
   54|         return (base / p).resolve() if repo_root is not None else (base / p)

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


============================== PACKET A-0047 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0047 (tier A) - root config_layer.model_resolver:enumerate_all
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): enumerate_all -> enumerate_versions -> _norm -> _load_json -> _registry_active_version -> _is_model_entry -> _artifact_from_entry -> _declared_feature_dim
- Called from: config_layer.model_resolver:resolve_model, config_layer.model_resolver:resolve_version, config_layer.model_resolver:resolve_zone_gate_runtime, config_layer.production_bundle:load_production_bundle

CODE (only these functions are under review; STUBS are context only)
### config_layer.model_resolver:enumerate_all  (src/config_layer/model_resolver.py:513-518)
  513| def enumerate_all(
  514|     *,
  515|     repo_root: Path | None = None,
  516| ) -> dict[str, list[RegistryEntry]]:
  517|     """Full discovery surface: every family -> every version. The research matrix axis."""
  518|     return {fam: enumerate_versions(fam, repo_root=repo_root) for fam in list_model_families()}

### config_layer.model_resolver:enumerate_versions  (src/config_layer/model_resolver.py:461-510)
  461| def enumerate_versions(
  462|     family: str,
  463|     *,
  464|     instrument: Optional[str] = None,
  465|     repo_root: Path | None = None,
  466| ) -> list[RegistryEntry]:
  467|     """All versions in a family's registry, sorted by version (deterministic).
  468| 
  469|     `instrument` only affects which row is flagged `selected` for per-instrument
  470|     families (ema_momentum_kernel); it never filters the enumeration.
  471|     """
  472|     root = (repo_root or _REPO_ROOT).resolve()
  473|     fam = family.strip().lower()
  474|     if fam not in _REGISTRY_PATH:
  475|         raise ModelResolveError(
  476|             f"unknown model family {family!r}; expected one of {sorted(_REGISTRY_PATH)}"
  477|         )
  478| 
  479|     reg_path = _norm(_REGISTRY_PATH[fam], repo_root=root)
  480|     assert reg_path is not None
  481|     reg = _load_json(reg_path)
  482|     active = _registry_active_version(
  483|         reg, instrument=instrument, per_instrument=(fam == "ema_momentum_kernel")
  484|     )
  485| 
  486|     rows: list[RegistryEntry] = []
  487|     for key, entry in reg.items():
  488|         if not _is_model_entry(key, entry):
  489|             continue
  490|         version = str(entry.get("version") or key)
  491|         artifact = _artifact_from_entry(reg, key, repo_root=root)
  492|         lifecycle = entry.get("lifecycle")
  493|         rows.append(
  494|             RegistryEntry(
  495|                 family=fam,
  496|                 version=version,
  497|                 registry_path=reg_path,
  498|                 artifact_path=artifact,
  499|                 artifact_exists=bool(artifact and artifact.exists()),
  500|                 selected=(active is not None and version == active),
  501|                 lifecycle=str(lifecycle) if lifecycle else (
  502|                     "production" if version == active else "unspecified"
  503|                 ),
  504|                 instrument=entry.get("instrument"),
  505|                 declared_feature_dim=_declared_feature_dim(entry),
  506|                 trained_at=entry.get("trained_at"),
  507|                 meta={"registry_key": str(key)},
  508|             )
  509|         )
  510|     return sorted(rows, key=lambda r: r.version)

### config_layer.model_resolver:_norm  (src/config_layer/model_resolver.py:81-89)
   81| def _norm(p: Path | str | None, *, repo_root: Path) -> Optional[Path]:
   82|     if p is None:
   83|         return None
   84|     path = Path(str(p).replace("\\", "/"))
   85|     if not path.is_absolute():
   86|         path = (repo_root / path).resolve()
   87|     else:
   88|         path = path.resolve()
   89|     return path

### config_layer.model_resolver:_load_json  (src/config_layer/model_resolver.py:92-99)
   92| def _load_json(path: Path) -> dict:
   93|     if not path.exists():
   94|         return {}
   95|     try:
   96|         data = json.loads(path.read_text(encoding="utf-8"))
   97|     except Exception as exc:
   98|         raise ModelResolveError(f"cannot read registry {path}: {exc}") from exc
   99|     return data if isinstance(data, dict) else {}

### config_layer.model_resolver:_registry_active_version  (src/config_layer/model_resolver.py:114-143)
  114| def _registry_active_version(
  115|     reg: dict,
  116|     *,
  117|     instrument: Optional[str] = None,
  118|     per_instrument: bool = False,
  119| ) -> Optional[str]:
  120|     if per_instrument:
  121|         amap = reg.get("__active__")
  122|         if isinstance(amap, dict) and instrument and instrument in amap:
  123|             return str(amap[instrument])
  124|         if isinstance(amap, dict) and amap:
  125|             # no instrument: first map value (deterministic sorted)
  126|             return str(amap[sorted(amap.keys())[0]])
  127|         # fall back to entry-level active + instrument
  128|         matches = [
  129|             str(e.get("version") or ver)
  130|             for ver, e in reg.items()
  131|             if not str(ver).startswith("__")
  132|             and isinstance(e, dict)
  133|             and e.get("active")
  134|             and (instrument is None or e.get("instrument") == instrument)
  135|         ]
  136|         return matches[0] if matches else None
  137| 
  138|     for ver, e in reg.items():
  139|         if str(ver).startswith("__") or not isinstance(e, dict):
  140|             continue
  141|         if e.get("active"):
  142|             return str(e.get("version") or ver)
  143|     return None

### config_layer.model_resolver:_is_model_entry  (src/config_layer/model_resolver.py:419-424)
  419| def _is_model_entry(key: str, entry: Any) -> bool:
  420|     return (
  421|         not str(key).startswith("__")
  422|         and isinstance(entry, dict)
  423|         and bool(entry.get("model_file"))
  424|     )

### config_layer.model_resolver:_artifact_from_entry  (src/config_layer/model_resolver.py:146-153)
  146| def _artifact_from_entry(reg: dict, version: str, *, repo_root: Path) -> Optional[Path]:
  147|     entry = reg.get(version) or {}
  148|     if not isinstance(entry, dict):
  149|         return None
  150|     mf = entry.get("model_file")
  151|     if not mf:
  152|         return None
  153|     return _norm(str(mf), repo_root=repo_root)

### config_layer.model_resolver:_declared_feature_dim  (src/config_layer/model_resolver.py:427-436)
  427| def _declared_feature_dim(entry: Mapping[str, Any]) -> Optional[int]:
  428|     """Feature width the artifact was TRAINED against, however the family declares it."""
  429|     n = entry.get("n_features")
  430|     if isinstance(n, int):
  431|         return n
  432|     for key in ("feature_order", "feature_schema"):
  433|         seq = entry.get(key)
  434|         if isinstance(seq, (list, tuple)):
  435|             return len(seq)
  436|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.model_resolver:list_model_families  src/config_layer/model_resolver.py:456  `def list_model_families() -> list[str]:`  - Every resolvable family, deterministically ordered.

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


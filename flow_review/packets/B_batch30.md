
============================== PACKET B-0268 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0268 (tier B) - root research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.execution_plan] (authority: src/research/model_runners/adapters/execution_plan.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Stage-5 execution-plan adapter (A5) — the full candle -> executable-trade chain.
  - RETRACTION NOTE (2026-07-29) --------------------------- This adapter was previously registered BLOCKED_BY_DESIGN on the reasoning that "ExecutionPlanner does not produce SL/TP/RR". That statement is true of ``ExecutionPlannerV1_2.plan()`` **in isolation**, but it described a COMPONENT and presented it as the PIPELINE. The composition that yields a complete executable trade lives in ``src/runtime/live_engine_hook.py`` ``process()``:
  - :860 trade_plan = planner.plan(engine_outputs, engine_input, trade_context) :891 _crt = compute_crt_levels(entry, direction, low, high, atr, ...) :902 trade_plan["stop_loss"] / ["take_profit_1"] / ["take_profit_2"] :914 trade_plan["rr_ratio"] = |TP1 - entry| / |entry - SL| <- TRUE geometric RR :919 trade_plan["rr_source"] = "sl_tp_geometry" :923 trade_plan["position_size_hint"] = (balance * risk_pct/100) / risk_dist
  - This adapter mirrors that exact order. The second original objection — "selected_direction requires RegimeGovernor, so this means re-implementing EngineRunner.run()" — was also overstated: the governor's *selection* step is a pure deterministic function of (regime, dual_results) with no state (``core/regime_governor.py:214-246``); only its ``allow`` decision uses the rolling-percentile / daily-quota machinery, which this adapter does not need.
  - DECLARED DIVERGENCES from the live path (all surfaced in ``artifact_info``; none silent) --------------------------------------------------------------------------------------- 1. ``account_balance`` is read from ``execution_planner.default_account_balance`` (a declared config constant), NOT from a live portfolio/broker balance. 2. ``UltronRiskGate`` is NOT invoked — this adapter stops at the trade plan, which is the object Ultron consumes. No approval is implied. 3. No MT5 / order placement of any kind. 4. RegimeGovernor's ``allow`` gate (percentile band + daily quota) is not applied; only it
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExecutionPlanAdapter.score_bar -> _select_direction -> _json_safe -> ExecutionPlanAdapter._tp_multipliers
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.score_bar  (src/research/model_runners/adapters/execution_plan.py:221-328)
  221|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  222|         require_feature_keys(bar.features, _REQUIRED_FEATURES)
  223|         feats = {k: float(bar.features[k]) for k in bar.features}
  224| 
  225|         decision_native = self._decision.score_bar(bar)
  226|         regime = detect_regime(feats, self._dual_cfg)
  227|         dual = {
  228|             "breakout": breakout_engine(feats, self._dual_cfg),
  229|             "trap": trap_engine(feats, self._dual_cfg),
  230|         }
  231|         sel = _select_direction(regime, dual)
  232|         # _select_direction guarantees `direction` on the selected engine.
  233|         if "direction" not in sel["selected"]:
  234|             raise KeyError("selected engine output missing 'direction'")
  235|         selected_direction = int(sel["selected"]["direction"])
  236| 
  237|         # DecisionAdapter always emits these three; treat absence as a contract break.
  238|         for field in ("decision", "confidence", "input_final_score"):
  239|             if field not in decision_native:
  240|                 raise KeyError(f"decision adapter output missing {field!r}")
  241|         engine_result = {
  242|             "decision": str(decision_native["decision"]),
  243|             "selected_direction": selected_direction,
  244|             "selected_engine": sel["engine"],
  245|             "confidence": float(decision_native["confidence"]),
  246|             "regime": regime,
  247|             "final_score": float(decision_native["input_final_score"]),
  248|         }
  249|         trade_context = {
  250|             "symbol": self._instrument,
  251|             "signal": selected_direction,
  252|             "score": engine_result["final_score"],
  253|             "account_balance": self._balance,
  254|         }
  255| 
  256|         trade_plan = self._planner.plan(engine_result, feats, trade_context)
  257|         if not isinstance(trade_plan, dict):
  258|             raise TypeError(
  259|                 f"ExecutionPlanner.plan must return dict, got {type(trade_plan)}"
  260|             )
  261| 
  262|         out: dict[str, Any] = dict(trade_plan)
  263|         out["engine_decision"] = engine_result["decision"]
  264|         out["selected_direction"] = selected_direction
  265|         out["selected_engine"] = sel["engine"]
  266|         out["selection_reason"] = sel["reason"]
  267|         out["regime"] = regime
  268|         out["semantic"] = "stage5_execution_plan"
  269| 
  270|         # SL/TP/RR/size only exist on an executing plan — exactly as live gates it.
  271|         if "decision" not in trade_plan:
  272|             raise KeyError("ExecutionPlanner.plan result missing 'decision'")
  273|         if str(trade_plan["decision"]).lower() != "execute":
  274|             out["levels_computed"] = False
  275|             return _json_safe(out)
  276| 
  277|         # trade_intent is guaranteed on an executing plan (set before the gate);
  278|         # explicit branch rather than a soft default so a contract break is loud.
  279|         if "trade_intent" not in trade_plan:
  280|             raise KeyError("executing plan missing 'trade_intent'")
  281|         intent = str(trade_plan["trade_intent"]).upper()
  282|         tp1_mult, tp2_mult = self._tp_multipliers(intent)
  283|         # F-072: compute_crt_levels requires price-unit ATR; feats["atr"] (FM-041) is
  284|         # close-relative (atr_14_raw/close). Recover the registered absolute form
  285|         # (FM-074, atr_absolute == atr_14_raw) the same way execution_planner.py does.
  286|         atr_abs = feats["atr"] * feats["close"]
  287|         crt = compute_crt_levels(
  288|             entry=float(trade_plan["entry_price"]),
  289|             direction=int(trade_plan["direction"]),
  290|             low=feats["low"],
  291|             high=feats["high"],
  292|             atr=atr_abs,
  293|             sl_atr_buffer=self._sl_atr_buffer,
  294|             tp1_mult=tp1_mult,
  295|             tp2_mult=tp2_mult,
  296|         )
  297|         out["stop_loss"] = float(crt["sl"])
  298|         out["take_profit_1"] = float(crt["tp1"])
  299|         out["take_profit_2"] = float(crt["tp2"])
  300| 
  301|         entry_px = float(trade_plan["entry_price"])
  302|         risk_px = abs(entry_px - out["stop_loss"])
  303|         if risk_px > 0:
  304|             out["rr_ratio"] = round(abs(out["take_profit_1"] - entry_px) / risk_px, 6)
  305|             out["rr_ratio_tp2"] = round(
  306|                 abs(out["take_profit_2"] - entry_px) / risk_px, 6
  307|             )
  308|         else:
  309|             out["rr_ratio"] = 0.0
  310|             out["rr_ratio_tp2"] = 0.0
  311|         out["rr_source"] = "sl_tp_geometry"
  312| 
  313|         out["risk_percent"] = self._risk_percent
  314|         risk_dist = float(crt["risk_dist"])
  315|         out["position_size_hint"] = (
  316|             round((self._balance * self._risk_percent / 100.0) / risk_dist, 4)
  317|             if risk_dist > 0
  318|             else None
  319|         )
  320|         out["risk_dist"] = risk_dist
  321|         out["tp1_mult_used"] = tp1_mult
  322|         out["tp2_mult_used"] = tp2_mult
  323|         out["levels_computed"] = True
  324|         # `score` is the planner's own gate score when present — never synthesised.
  325|         gate = trade_plan.get("gate")
  326|         if isinstance(gate, dict) and "final_score" in gate:
  327|             out["score"] = float(gate["final_score"])
  328|         return _json_safe(out)

### research.model_runners.adapters.execution_plan:_select_direction  (src/research/model_runners/adapters/execution_plan.py:62-109)
   62| def _select_direction(regime: str, dual: dict[str, dict]) -> dict[str, Any]:
   63|     """Reproduce RegimeGovernor's stateless engine-selection rule.
   64| 
   65|     Source: core/regime_governor.py:214-246 — trend -> breakout, range -> trap,
   66|     neutral -> higher-scoring engine. Deterministic; no rolling state involved.
   67| 
   68|     Strict throughout: this package bans soft-default lookups, and both dual
   69|     engines always emit `score`/`direction` (engine_runner.py:176-186, :209-217),
   70|     so a missing key is a real contract break, not a defaultable absence.
   71|     """
   72|     for name in ("breakout", "trap"):
   73|         if name not in dual:
   74|             raise KeyError(f"dual results missing {name!r} engine output")
   75|     breakout = dual["breakout"]
   76|     trap = dual["trap"]
   77|     for name, res in (("breakout", breakout), ("trap", trap)):
   78|         for field in ("score", "direction"):
   79|             if field not in res:
   80|                 raise KeyError(f"{name} engine output missing {field!r}")
   81| 
   82|     if regime == "trend":
   83|         return {
   84|             "engine": "breakout",
   85|             "selected": dict(breakout),
   86|             "reason": "regime_trend",
   87|         }
   88|     if regime == "range":
   89|         return {"engine": "trap", "selected": dict(trap), "reason": "regime_range"}
   90| 
   91|     b_score = float(breakout["score"])
   92|     t_score = float(trap["score"])
   93|     if b_score >= t_score:
   94|         chosen = {
   95|             "engine": "breakout",
   96|             "score": b_score,
   97|             "direction": int(breakout["direction"]),
   98|         }
   99|     else:
  100|         chosen = {
  101|             "engine": "trap",
  102|             "score": t_score,
  103|             "direction": int(trap["direction"]),
  104|         }
  105|     return {
  106|         "engine": chosen["engine"],
  107|         "selected": chosen,
  108|         "reason": "regime_neutral_resolved",
  109|     }

### research.model_runners.adapters.execution_plan:_json_safe  (src/research/model_runners/adapters/execution_plan.py:331-344)
  331| def _json_safe(payload: dict[str, Any]) -> dict[str, Any]:
  332|     """Flatten only what the writer cannot serialise; invent nothing."""
  333|     out: dict[str, Any] = {}
  334|     for k, v in payload.items():
  335|         if isinstance(v, (str, int, float, bool, list, type(None))):
  336|             out[k] = v
  337|         elif isinstance(v, dict):
  338|             out[k] = {
  339|                 sk: (sv if isinstance(sv, (str, int, float, bool, type(None))) else str(sv))
  340|                 for sk, sv in v.items()
  341|             }
  342|         else:
  343|             out[k] = str(v)
  344|     return out

### research.model_runners.adapters.execution_plan:ExecutionPlanAdapter._tp_multipliers  (src/research/model_runners/adapters/execution_plan.py:201-219)
  201|     def _tp_multipliers(self, intent: str) -> tuple[float, float]:
  202|         """Per-intent TP multipliers, same resolution order as the live hook.
  203| 
  204|         A per-intent key may legitimately be absent (only four intents declare
  205|         one; UNKNOWN does not), so that lookup is an explicit membership branch —
  206|         NOT a `.get(k, literal)`. The base keys are strict: their absence is a
  207|         config error, not a defaultable condition.
  208|         """
  209|         key = f"tp1_atr_multiplier_{intent.lower()}"
  210|         if key in self._crt_cfg:
  211|             tp1 = float(self._crt_cfg[key])
  212|         else:
  213|             tp1 = float(
  214|                 require_key(self._crt_cfg, "tp1_atr_multiplier", path="crt_engine")
  215|             )
  216|         tp2 = float(
  217|             require_key(self._crt_cfg, "tp2_atr_multiplier", path="crt_engine")
  218|         )
  219|         return tp1, tp2
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.substrate:require_feature_keys  src/research/model_runners/substrate.py:161  `def require_feature_keys(`
- core.engine_runner:detect_regime  src/core/engine_runner.py:204  `def detect_regime(features: dict, cfg: dict) -> str:`
- core.engine_runner:breakout_engine  src/core/engine_runner.py:225  `def breakout_engine(features: dict, cfg: dict) -> dict:`
- core.engine_runner:trap_engine  src/core/engine_runner.py:249  `def trap_engine(features: dict, cfg: dict) -> dict:`
- core.gate_intelligence:compute_crt_levels  src/core/gate_intelligence.py:24  `def compute_crt_levels(`  - Compute SL, TP1, TP2 using the CRT engine formula.
- config_layer.execution_planner:ExecutionPlannerV1_2.plan  src/config_layer/execution_planner.py:189  `def plan(`  - Build a trade execution plan.
- research.model_runners.require_config:require_key  src/research/model_runners/require_config.py:13  `def require_key(mapping: Mapping[str, Any], key: str, *, path: str) -> Any:`  - Return mapping[key] or raise KeyError('missing production config: path.key').

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.score_bar[17]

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


============================== PACKET B-0269 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0269 (tier B) - root research.model_runners.adapters.feature_cluster_similarity:ZoneGateAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.feature_cluster_similarity] (authority: src/research/model_runners/adapters/feature_cluster_similarity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Production ZoneGate cluster scorer adapter.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ZoneGateAdapter.score_bar -> _json_safe_zone
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.feature_cluster_similarity:ZoneGateAdapter.score_bar  (src/research/model_runners/adapters/feature_cluster_similarity.py:106-126)
  106|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  107|         missing = [k for k in CANONICAL_FEATURES if k not in bar.features]
  108|         if missing:
  109|             raise KeyError(
  110|                 f"feature_cluster_similarity requires full canonical features; missing={missing[:8]}..."
  111|             )
  112|         feat = {k: float(bar.features[k]) for k in CANONICAL_FEATURES}
  113|         native = score_zone_cluster(
  114|             feat,
  115|             self._gate,
  116|             feature_cluster_similarity_cluster_threshold=self._feature_cluster_similarity_cluster_threshold,
  117|             cluster_min_n=self._cluster_min_n,
  118|             cluster_spread_max=self._cluster_spread_max,
  119|             execution_mode=self._execution_mode,
  120|             zone_debug_config=None,
  121|         )
  122|         if not isinstance(native, dict):
  123|             raise TypeError(
  124|                 f"score_zone_cluster must return dict, got {type(native)}"
  125|             )
  126|         return _json_safe_zone(native, emit_vectors=self._emit_vectors)

### research.model_runners.adapters.feature_cluster_similarity:_json_safe_zone  (src/research/model_runners/adapters/feature_cluster_similarity.py:129-159)
  129| def _json_safe_zone(
  130|     native: dict[str, Any], *, emit_vectors: bool
  131| ) -> dict[str, Any]:
  132|     """Ensure zone result is JSON-serializable without inventing fields.
  133| 
  134|     R2: the scored vector is the model's INPUT, not its output, and is fully
  135|     derivable from the bar. Emitting all 39 floats on every bar bloats artifacts
  136|     (~2.7M redundant floats on a 70k-bar run), so it is opt-in via
  137|     ``model_runners.emit_vectors``. ``vector_len`` is always kept so the width
  138|     is auditable either way.
  139|     """
  140|     out: dict[str, Any] = {}
  141|     for k, v in native.items():
  142|         if k == "vector" and isinstance(v, list):
  143|             out["vector_len"] = len(v)
  144|             if emit_vectors:
  145|                 out["vector"] = v
  146|         elif isinstance(v, (str, int, float, bool)) or v is None:
  147|             out[k] = v
  148|         elif isinstance(v, list):
  149|             out[k] = v
  150|         elif isinstance(v, dict):
  151|             out[k] = {
  152|                 sk: sv
  153|                 for sk, sv in v.items()
  154|                 if isinstance(sv, (str, int, float, bool, list, type(None)))
  155|                 or sv is None
  156|             }
  157|         else:
  158|             out[k] = str(v)
  159|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- engines.zone_cluster_score:score_zone_cluster  src/engines/zone_cluster_score.py:26  `def score_zone_cluster(`  - Score one feature dict against a loaded BitNetZoneGate.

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


============================== PACKET B-0270 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0270 (tier B) - root research.model_runners.adapters.fusion_compute:FusionComputeAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.fusion_compute] (authority: src/research/model_runners/adapters/fusion_compute.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Compose four live engines → FusionEngine.compute (no DecisionEngine).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FusionComputeAdapter.score_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.fusion_compute:FusionComputeAdapter.score_bar  (src/research/model_runners/adapters/fusion_compute.py:137-165)
  137|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  138|         crt_n = self._crt.score_bar(bar)
  139|         g_n = self._gauss.score_bar(bar)
  140|         z_n = self._zone.score_bar(bar)
  141|         rr_n = self._rr.score_bar(bar)
  142|         engine_results = {
  143|             "crt": crt_n,
  144|             "ema_momentum_kernel": g_n,
  145|             "feature_cluster_similarity": z_n,
  146|             "candle_commitment": rr_n,
  147|         }
  148|         fused = self._fusion.compute(engine_results)
  149|         if not isinstance(fused, dict):
  150|             raise TypeError(f"FusionEngine.compute must return dict, got {type(fused)}")
  151|         out = dict(fused)
  152|         out["component_native"] = {
  153|             "crt": crt_n,
  154|             "ema_momentum_kernel": g_n,
  155|             "feature_cluster_similarity": {
  156|                 k: z_n[k]
  157|                 for k in z_n
  158|                 if k in ("score", "passed", "best_zone_id", "cluster_score")
  159|             },
  160|             "candle_commitment": rr_n,
  161|         }
  162|         out["weights_used"] = dict(self._weights)
  163|         if "score" not in out and "final_score" in out:
  164|             out["score"] = out["final_score"]
  165|         return out

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.score_bar[17]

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


============================== PACKET B-0271 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0271 (tier B) - root research.model_runners.adapters.gaussian:GaussianAdapter.engine
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.gaussian] (authority: src/research/model_runners/adapters/gaussian.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Live EmaMomentumKernel adapter (spine gaussian slot).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GaussianAdapter.engine -> GaussianAdapter.score_bar [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.gaussian:GaussianAdapter.engine  (src/research/model_runners/adapters/gaussian.py:35-42)
   35|     def engine(self) -> EmaMomentumKernel:
   36|         """Public accessor for the wrapped live engine (R5).
   37| 
   38|         ``fusion_compute`` must hand the same engine instance to
   39|         ``core.fusion_engine.GaussianAdapter``; it previously reached in via
   40|         ``._engine``, which coupled it to this class's private layout.
   41|         """
   42|         return self._engine

### research.model_runners.adapters.gaussian:GaussianAdapter.score_bar  (src/research/model_runners/adapters/gaussian.py:44-61)
   44|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
   45|         require_feature_keys(
   46|             bar.features, ("ema_fast", "ema_slow", "momentum_score")
   47|         )
   48|         # Engine asserts full canonical feature count.
   49|         if len(bar.features) < len(CANONICAL_FEATURES):
   50|             raise ValueError(
   51|                 f"gaussian requires full canonical feature dict "
   52|                 f"(have {len(bar.features)}, need >= {len(CANONICAL_FEATURES)})"
   53|             )
   54|         # Convert Mapping to plain dict for engine
   55|         feat = {k: float(bar.features[k]) for k in bar.features}
   56|         native = self._engine.compute(feat)
   57|         if not isinstance(native, dict):
   58|             raise TypeError(
   59|                 f"EmaMomentumKernel.compute must return dict, got {type(native)}"
   60|             )
   61|         return native
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.substrate:require_feature_keys  src/research/model_runners/substrate.py:161  `def require_feature_keys(`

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


============================== PACKET B-0272 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0272 (tier B) - root research.model_runners.runner:run_model
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.envelope_net] (authority: src/research/model_runners/adapters/envelope_net.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - EnvelopeNet offline adapter — requires --artifact (bundle dir or envelope_bundle.json).
  - Uses 38-dim LEGACY feature order (TN_ENV_CLEAN_L2 / ENV_OFFLINE_TRAIN_V1). Does not depend on production fusion flags.
  [research.model_runners.adapters.gaussian_ml] (authority: src/research/model_runners/adapters/gaussian_ml.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - OFF-spine ML Gaussian (GaussianNB) adapter.
  - The fusion slot is fixed to EmaMomentumKernel. This adapter does not read engine_runner and is not a fusion slot. Scoring requires an explicit ``--artifact`` path to a trained GaussianNB bundle under models/.
  [research.model_runners.envelope] (authority: src/research/model_runners/envelope.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Output envelope schemas for model_runners (single serialization authority).
  [research.model_runners.schema_resolver] (authority: src/research/model_runners/schema_resolver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Single live->trained feature-schema authority for model_runners (R1).
  - Problem this closes ------------------- Before this module three adapters each answered "which features was this model trained on, and in what order?" independently:
  - * ``rr_trained`` — a local ``_v3_order_from_v4()`` with hardcoded rename literals * ``envelope`` — ``research.clean_labels.builder.LEGACY_FEATURE_NAMES`` * ``nb_outcome_classifier`` — ``meta['feature_schema_resolved']`` via ``gaussian_schema_contract``
  - Two of those produce a **38-name** order that disagree on NAMING (``rr_trained`` renames ``macd_hist_z``->``macd_hist`` and ``candle_range``->``wick_size``; ``envelope`` keeps the live v4 names). Same dimension, different convention, no shared authority — so "which schema is this artifact?" was only answerable by opening and diffing JSON.
  - Contract -------- 1. A schema is identified by a stable ``schema_id`` (see ``SCHEMA_REGISTRY``) or is **declared by the artifact itself** (``resolve_declared``). 2. Every trained name resolves to a live canonical name. The alias table is ``features.feature_schema.SCHEMA_V3_ALIASES`` — the single alias authority. This module never defines its own rename literals. 3. Vectors are built **by name, in trained order** (never positional slicing of the ambient live vector, never zero-fill, never pad/truncate). 4. No defaults anywhere: an unknown ``schema_id``, an unresolvable trained name, a duplicate
  [research.model_runners.substrate] (authority: src/research/model_runners/substrate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Historical OHLCV + FeaturePipeline substrate (one load path).
  - Warmup policy (invariant): FeaturePipeline runs on the full loaded CSV; scoring window is applied after enrichment.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GaussianMLAdapter.__init__ -> resolve_declared -> resolve_trained_name -> identify_registered -> EnvelopeNetAdapter.__init__ [i] -> iter_bar_contexts [i] -> parse_formats [i] -> make_run_id [i]
- Called from: research.model_runners.adapters:build_adapter, research.model_runners.runner:run_model
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.__init__  (src/research/model_runners/adapters/gaussian_ml.py:20-97)
   20|     def __init__(
   21|         self,
   22|         *,
   23|         contract: ModelContract,
   24|         prod_config: dict[str, Any],
   25|         artifact: Path,
   26|         instrument: str,
   27|         repo_root: Path,
   28|     ):
   29|         self.contract = contract
   30|         _ = prod_config  # intentionally unused — not a fusion slot
   31|         if not instrument:
   32|             raise ValueError("instrument is required for nb_outcome_classifier")
   33|         if artifact is None:
   34|             raise ValueError("nb_outcome_classifier requires --artifact")
   35|         art = artifact if artifact.is_absolute() else (repo_root / artifact)
   36|         if not art.is_file():
   37|             # also accept path relative to models/
   38|             alt = repo_root / "models" / artifact
   39|             if alt.is_file():
   40|                 art = alt
   41|             else:
   42|                 raise FileNotFoundError(f"nb_outcome_classifier artifact missing: {artifact}")
   43| 
   44|         # load_gaussian_model expects path relative to models/ (no models/ prefix)
   45|         rel = art.resolve().relative_to((repo_root / "models").resolve())
   46|         from training.trainer import load_gaussian_model
   47| 
   48|         model, scaler, meta = load_gaussian_model(str(rel).replace("\\", "/"))
   49|         if model is None or scaler is None:
   50|             raise RuntimeError(f"load_gaussian_model returned empty for {rel}")
   51|         if not isinstance(meta, dict):
   52|             raise RuntimeError(f"nb_outcome_classifier meta missing for {rel}")
   53|         resolved = list(meta.get("feature_schema_resolved") or meta.get("feature_schema") or [])
   54|         if not resolved:
   55|             raise RuntimeError(
   56|                 f"nb_outcome_classifier artifact lacks feature_schema_resolved: {art}"
   57|             )
   58|         n_feat = int(getattr(model, "n_features", 0))
   59|         if n_feat != len(resolved):
   60|             raise RuntimeError(
   61|                 f"nb_outcome_classifier n_features={n_feat} != resolved schema len {len(resolved)}"
   62|             )
   63| 
   64|         # R1/A8: route the artifact-declared schema through the single resolver so
   65|         # the trained order is reported under a stable id (matching a known
   66|         # generation when it equals one) instead of an ad-hoc per-adapter list.
   67|         saved = list(meta.get("feature_schema") or resolved)
   68|         schema = resolve_declared(saved)
   69|         registered_id = identify_registered(schema.live_names)
   70|         if registered_id is not None:
   71|             schema = resolve_declared(saved, schema_id=registered_id)
   72|         schema.assert_model_width(n_feat)
   73|         if list(schema.live_names) != list(resolved):
   74|             raise RuntimeError(
   75|                 "nb_outcome_classifier schema resolver disagrees with loader-resolved order: "
   76|                 f"resolver={list(schema.live_names)[:5]}... "
   77|                 f"loader={list(resolved)[:5]}..."
   78|             )
   79| 
   80|         self._model = model
   81|         self._scaler = scaler
   82|         self._schema = schema
   83|         self._instrument = instrument
   84|         self.config_sections_read: list[str] = []
   85|         self.config_keys_read: list[str] = []
   86|         self.artifact_info = {
   87|             "path": str(art),
   88|             "sha256": sha256_file(art),
   89|             "n_features": n_feat,
   90|             "feature_schema_resolved_dim": len(resolved),
   91|             "schema_alignment": meta.get("schema_alignment"),
   92|             "feature_order_hash": meta.get("feature_order_hash"),
   93|             "spine_active": False,
   94|             "note": "offline model_id nb_outcome_classifier — not a fusion slot",
   95|             "prod_removed_selector_ignored": True,
   96|             **schema.to_manifest(),
   97|         }

### research.model_runners.schema_resolver:resolve_declared  (src/research/model_runners/schema_resolver.py:305-336)
  305| def resolve_declared(
  306|     saved_schema: Sequence[str], *, schema_id: str | None = None
  307| ) -> ResolvedSchema:
  308|     """Resolve an artifact-declared feature_schema list to live names.
  309| 
  310|     Used by artifacts that self-describe (e.g. trained GaussianNB bundles).
  311|     Order is preserved. Unresolvable or duplicate-collapsing names raise.
  312|     """
  313|     if not saved_schema:
  314|         raise SchemaResolutionError(
  315|             "artifact declared an empty feature_schema — cannot name-align"
  316|         )
  317|     trained = tuple(str(n) for n in saved_schema)
  318|     live: list[str] = []
  319|     missing: list[str] = []
  320|     for n in trained:
  321|         try:
  322|             live.append(resolve_trained_name(n))
  323|         except SchemaResolutionError:
  324|             missing.append(n)
  325|     if missing:
  326|         raise SchemaResolutionError(
  327|             f"artifact feature_schema has name(s) absent from the live schema: "
  328|             f"{missing}. Known aliases: {dict(_READ_ALIASES)}. Remap or retrain."
  329|         )
  330|     resolved_id = schema_id if schema_id else f"artifact_declared_{len(trained)}"
  331|     return ResolvedSchema(
  332|         schema_id=resolved_id,
  333|         trained_names=trained,
  334|         live_names=tuple(live),
  335|         source="artifact",
  336|     )

### research.model_runners.schema_resolver:resolve_trained_name  (src/research/model_runners/schema_resolver.py:291-302)
  291| def resolve_trained_name(name: str) -> str:
  292|     """Map one trained name to its live canonical name. Unresolvable raises."""
  293|     if name in CANONICAL_FEATURES:
  294|         return name
  295|     alias = _READ_ALIASES.get(name)
  296|     if alias is not None and alias in CANONICAL_FEATURES:
  297|         return alias
  298|     raise SchemaResolutionError(
  299|         f"trained feature {name!r} is absent from the live canonical schema "
  300|         f"(dim={CANONICAL_FEATURE_DIM}) and has no SCHEMA_V3_ALIASES/SCHEMA_V5_ALIASES target. "
  301|         f"Remap or retrain."
  302|     )

### research.model_runners.schema_resolver:identify_registered  (src/research/model_runners/schema_resolver.py:339-349)
  339| def identify_registered(live_names: Sequence[str]) -> str | None:
  340|     """Return the registry schema_id whose live order matches, else None.
  341| 
  342|     Lets an artifact-declared schema be reported under a stable id when it
  343|     happens to equal a known generation.
  344|     """
  345|     target = tuple(live_names)
  346|     for sid, schema in SCHEMA_REGISTRY.items():
  347|         if schema.live_names == target:
  348|             return sid
  349|     return None

### research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.__init__  (src/research/model_runners/adapters/envelope_net.py:24-66)
   24|     def __init__(
   25|         self,
   26|         *,
   27|         contract: ModelContract,
   28|         prod_config: dict[str, Any],
   29|         artifact: Path,
   30|         repo_root: Path,
   31|     ):
   32|         self.contract = contract
   33|         _ = prod_config
   34|         if artifact is None:
   35|             raise ValueError("envelope requires --artifact (bundle dir or envelope_bundle.json)")
   36|         path = artifact if artifact.is_absolute() else (repo_root / artifact)
   37|         if path.is_file() and path.name == "envelope_bundle.json":
   38|             bundle_dir = path.parent
   39|         elif path.is_dir():
   40|             bundle_dir = path
   41|         else:
   42|             raise FileNotFoundError(f"envelope artifact not found: {path}")
   43| 
   44|         bundle, models = load_shadow_bundle(bundle_dir)
   45|         self._models = models
   46|         self._bundle = bundle
   47|         self._schema = resolve_named(_SCHEMA_ID)
   48|         bundle_json = bundle_dir / "envelope_bundle.json"
   49|         self.config_sections_read: list[str] = []
   50|         self.config_keys_read: list[str] = []
   51|         self.artifact_info = {
   52|             "path": str(bundle_dir),
   53|             "bundle_sha256": sha256_file(bundle_json) if bundle_json.is_file() else None,
   54|             "charter_id": bundle.get("charter_id"),
   55|             "signal_rollup": bundle.get("signal_rollup"),
   56|             "feature_dim": self._schema.dim,
   57|             "feature_names": list(self._schema.live_names),
   58|             "spine_active": False,
   59|             "miar_alignment": "DESIGN_ONLY",
   60|             "note": (
   61|                 "observe-only EnvelopeNet; decision_weight conceptually 0. "
   62|                 "MIAR: registered as a DESIGN_ONLY concept (no production intent, "
   63|                 "no wired consumer) — see docs/governance/miar_registry.json."
   64|             ),
   65|             **self._schema.to_manifest(),
   66|         }

### research.model_runners.substrate:iter_bar_contexts  (src/research/model_runners/substrate.py:140-158)
  140| def iter_bar_contexts(window_df: pd.DataFrame) -> Iterator[BarContext]:
  141|     """Yield BarContext for each enriched row (features via build_features)."""
  142|     for i, row in window_df.iterrows():
  143|         features = build_features(row)
  144|         ohlcv = {
  145|             "open": float(features["open"]),
  146|             "high": float(features["high"]),
  147|             "low": float(features["low"]),
  148|             "close": float(features["close"]),
  149|             "volume": float(features["volume"]),
  150|         }
  151|         ts = row["timestamp"]
  152|         ts_str = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)
  153|         yield BarContext(
  154|             bar_index=int(i),
  155|             timestamp=ts_str,
  156|             ohlcv=ohlcv,
  157|             features=features,
  158|         )

### research.model_runners.envelope:parse_formats  (src/research/model_runners/envelope.py:135-146)
  135| def parse_formats(raw: str | None) -> tuple[str, ...]:
  136|     if raw is None:
  137|         return DEFAULT_FORMATS
  138|     parts = tuple(p.strip() for p in raw.split(",") if p.strip())
  139|     if not parts:
  140|         raise ValueError("--format was empty after parse")
  141|     unknown = [p for p in parts if p not in ALLOWED_FORMATS]
  142|     if unknown:
  143|         raise ValueError(
  144|             f"unknown format(s) {unknown}; allowed={sorted(ALLOWED_FORMATS)}"
  145|         )
  146|     return parts
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- research.model_runners.require_config:sha256_file  src/research/model_runners/require_config.py:76  `def sha256_file(path: Path) -> str:`
- research.model_runners.schema_resolver:ResolvedSchema.assert_model_width  src/research/model_runners/schema_resolver.py:184  `def assert_model_width(self, model_n_features: int) -> None:`  - Fail closed when the artifact's width disagrees with this schema.
- research.model_runners.schema_resolver:ResolvedSchema.to_manifest  src/research/model_runners/schema_resolver.py:193  `def to_manifest(self) -> dict:`  - Machine-readable stamp for RunManifest.artifact (A8).
- research.envelope_offline.shadow:load_shadow_bundle  src/research/envelope_offline/shadow.py:67  `def load_shadow_bundle(bundle_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:`  - Load envelope_bundle.json + head models. Validates charter gates.
- research.model_runners.schema_resolver:resolve_named  src/research/model_runners/schema_resolver.py:281  `def resolve_named(schema_id: str) -> ResolvedSchema:`  - Return a fixed registered schema by id. Unknown id raises (no default).
- features.feature_pipeline:build_features  src/features/feature_pipeline.py:365  `def build_features(row: "pd.Series") -> dict:`  - Compute every canonical feature from a single enriched DataFrame row.
TRIVIAL (omitted, <= 4 lines): make_run_id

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


============================== PACKET B-0273 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0273 (tier B) - root research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.gaussian_ml] (authority: src/research/model_runners/adapters/gaussian_ml.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - OFF-spine ML Gaussian (GaussianNB) adapter.
  - The fusion slot is fixed to EmaMomentumKernel. This adapter does not read engine_runner and is not a fusion slot. Scoring requires an explicit ``--artifact`` path to a trained GaussianNB bundle under models/.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GaussianMLAdapter.score_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.score_bar  (src/research/model_runners/adapters/gaussian_ml.py:99-121)
   99|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  100|         # R1: name-anchored extraction in trained order via the single authority.
  101|         vec = self._schema.build_vector(bar.features)
  102| 
  103|         if len(vec) != self._model.n_features:
  104|             raise RuntimeError(
  105|                 f"nb_outcome_classifier dim mismatch got={len(vec)} "
  106|                 f"expected={self._model.n_features}"
  107|             )
  108| 
  109|         scaled = self._scaler.transform_one(vec)
  110|         expected_rr, confidence, probs = self._model.predict_expected_rr(scaled)
  111|         score = 1.0 / (1.0 + math.exp(-float(expected_rr)))
  112|         score = max(0.0, min(1.0, score))
  113|         return {
  114|             "score": round(score, 4),
  115|             "reason": "ml_gaussian_offline",
  116|             "expected_rr": round(float(expected_rr), 4),
  117|             "confidence": round(float(confidence), 4),
  118|             "n_features": int(self._model.n_features),
  119|             "semantic": "gaussian_nb_ml_offline",
  120|             "prod_removed_selector_ignored": True,
  121|         }
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.schema_resolver:ResolvedSchema.build_vector  src/research/model_runners/schema_resolver.py:163  `def build_vector(self, features: Mapping[str, float]) -> list[float]:`  - Name-anchored extraction in trained order. Missing key raises.
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).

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


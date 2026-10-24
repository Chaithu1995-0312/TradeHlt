
============================== PACKET A-0084 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0084 (tier A) - root core.engine_runner:EngineRunner.run
- Intended behaviour (spec):
  [core.engine_runner] (authority: CLAUDE.md 1, 4 (mandatory engines); F-037, F-070)
  - EXPECTED_ENGINES = {crt, gaussian, zone_gate, rr}; all four are mandatory.
  - Fusion is gated by weighted completeness; a missing engine must not produce silent partial fusion.
  - EngineRunner is the scoring/filter authority; the planner only consumes its outputs.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): detect_regime -> _trend_confirmed -> _signed_direction -> _emit_enveloped_jsonl [i] -> EngineRunner._evaluate_fusion_path [i] -> EngineRunner._compute_weighted_vote [i] -> breakout_engine [i] -> trap_engine [i]
- Called from: core.engine_runner:EngineRunner.run, research.model_runners.adapters.dual_engine:BreakoutAdapter.score_bar, research.model_runners.adapters.dual_engine:RegimeAdapter.score_bar, research.model_runners.adapters.dual_engine:TrapAdapter.score_bar, research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.score_bar
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### core.engine_runner:detect_regime  (src/core/engine_runner.py:204-222)
  204| def detect_regime(features: dict, cfg: dict) -> str:
  205|     # NOTE (2026-07-31): local named `ema_spread_abs`, NOT `trend_strength_z` — this is abs(ema_spread),
  206|     # an unrelated regime-detection quantity distinct from the ontology's registered FM-064
  207|     # `trend_strength_z` (a rolling z-score of the ma_20 slope). The two shared a bare name before
  208|     # FM-064 was registered; renaming this local resolves that collision (zero behavior change —
  209|     # only the local variable's name differs, not its value or the threshold comparison below).
  210|     ema_spread_abs = abs(_safe_float(features.get("ema_spread"), 0.0))
  211|     momentum = abs(_safe_float(features.get("momentum_score"), 0.0))
  212|     volatility = _safe_float(features.get("volatility_ratio"), 1.0)
  213| 
  214|     if (
  215|         ema_spread_abs >= _safe_float(_cfg_require(cfg, "trend_strength_threshold", "dual_engine"), 0.0)
  216|         and momentum >= _safe_float(_cfg_require(cfg, "momentum_threshold", "dual_engine"), 0.0)
  217|         and _trend_confirmed(features, cfg)
  218|     ):
  219|         return "trend"
  220|     if volatility <= _safe_float(_cfg_require(cfg, "range_volatility_threshold", "dual_engine"), 0.0):
  221|         return "range"
  222|     return "neutral"

### core.engine_runner:_trend_confirmed  (src/core/engine_runner.py:181-201)
  181| def _trend_confirmed(features: dict, cfg: dict) -> bool:
  182|     """Optional second trend gate (2026-10-07, Set-2 consumer-scale program, Decision 4).
  183| 
  184|     `dual_engine.regime_trend_confirmation`:
  185|       none (default; an ABSENT key means "none", the declared legacy arm — same convention as
  186|             `gate_intelligence.gate_vol_atr_basis`) — no extra condition, byte-identical.
  187|       trend_strength_z — also require |FM-064 trend_strength_z| > `regime_trend_strength_z_threshold`
  188|             AND sign(trend_strength_z) == sign(ema_spread). A missing/NaN z fails the gate.
  189|     Tunability only — grants no authority (§6.5); measured as a shadow arm before any arming.
  190|     """
  191|     mode = cfg.get("regime_trend_confirmation", "none")
  192|     if mode not in _REGIME_TREND_CONFIRMATIONS:
  193|         raise ValueError(
  194|             f"dual_engine.regime_trend_confirmation must be one of {_REGIME_TREND_CONFIRMATIONS}, got {mode!r}"
  195|         )
  196|     if mode == "none":
  197|         return True
  198|     thr = _safe_float(_cfg_require(cfg, "regime_trend_strength_z_threshold", "dual_engine"), 0.0)
  199|     z = _safe_float(features.get("trend_strength_z"), 0.0)
  200|     spread = _safe_float(features.get("ema_spread"), 0.0)
  201|     return abs(z) > thr and _signed_direction(z) == _signed_direction(spread)

### core.engine_runner:_signed_direction  (src/core/engine_runner.py:170-175)
  170| def _signed_direction(value: float) -> int:
  171|     if value > 0:
  172|         return 1
  173|     if value < 0:
  174|         return -1
  175|     return 0

### core.engine_runner:_emit_enveloped_jsonl  (src/core/engine_runner.py:67-83)
   67| def _emit_enveloped_jsonl(event_type_name: str, instrument: str, payload: dict, path: "_Path") -> None:
   68|     """M2 curated telemetry: append one canonical envelope to `path`. Observation only —
   69|     never gates a decision. Fail-open: any error (incl. absent event fabric) is swallowed
   70|     so the decision path is never disrupted."""
   71|     try:
   72|         from events.event_fabric import make_event_envelope, EventType  # noqa: PLC0415
   73|         env = make_event_envelope(
   74|             event_type = EventType[event_type_name].value,
   75|             instrument = instrument,
   76|             source     = "EngineRunner",
   77|             payload    = payload,
   78|         )
   79|         path.parent.mkdir(parents=True, exist_ok=True)
   80|         with open(path, "a", encoding="utf-8") as fh:
   81|             fh.write(_json.dumps(env) + "\n")
   82|     except Exception:  # noqa: BLE001
   83|         pass

### core.engine_runner:EngineRunner._evaluate_fusion_path  (src/core/engine_runner.py:626-644)
  626|     def _evaluate_fusion_path(self, input_data: dict, context: dict) -> dict:
  627|         """
  628|         Optional evaluate() path adapter.
  629|         Returns a dict contract so callers can merge it into compute() payloads.
  630|         """
  631|         raw_idx = (context or {}).get("candle_idx", input_data.get("candle_idx", 0))
  632|         try:
  633|             candle_idx = int(raw_idx)
  634|         except (TypeError, ValueError):
  635|             candle_idx = 0
  636| 
  637|         eval_result = self.fusion.evaluate(
  638|             features=input_data,
  639|             signal=context or {},
  640|             candle_idx=candle_idx,
  641|         )
  642|         eval_dict = eval_result.to_dict()
  643|         eval_dict["missing_engines"] = []
  644|         return eval_dict

### core.engine_runner:EngineRunner._compute_weighted_vote  (src/core/engine_runner.py:604-624)
  604|     def _compute_weighted_vote(self, engine_results: dict) -> float:
  605|         """
  606|         Weighted directional vote: Σ(w_i * direction_i * confidence_i).
  607|         Maps [-1, 1] → [0, 1]. Advisory only — logged but does not override
  608|         fusion result unless config["use_weighted_vote"] is True.
  609|         Weights are read from FusionConfig so they stay in sync with compute().
  610|         """
  611|         cfg = self.fusion.cfg  # FusionConfig — every weight is a required field (EPIC-84)
  612|         weights = {
  613|             "crt": float(cfg.weight_crt),
  614|             "ema_momentum_kernel": float(cfg.weight_ema_momentum_kernel),
  615|             "feature_cluster_similarity": float(cfg.weight_feature_cluster_similarity),
  616|             "candle_commitment": float(cfg.weight_candle_commitment),
  617|         }
  618|         total = 0.0
  619|         for name, w in weights.items():
  620|             s = float((engine_results.get(name) or {}).get("score", 0.5))
  621|             direction  = 1 if s >= 0.5 else -1
  622|             confidence = abs(s - 0.5) * 2.0
  623|             total += w * direction * confidence
  624|         return max(0.0, min(1.0, (total + 1.0) / 2.0))

### core.engine_runner:breakout_engine  (src/core/engine_runner.py:225-246)
  225| def breakout_engine(features: dict, cfg: dict) -> dict:
  226|     trend = _safe_float(features.get("trend_bias"), 0.0)
  227|     momentum = abs(_safe_float(features.get("momentum_score"), 0.0))
  228|     spread = abs(_safe_float(features.get("ema_spread"), 0.0))
  229|     min_score = _safe_float(_cfg_require(cfg, "breakout_min_score", "dual_engine"), 0.0)
  230| 
  231|     score = min(1.0, max(0.0, (spread + momentum) / 2.0))
  232|     direction = _signed_direction(trend)
  233|     if score < min_score:
  234|         direction = 0
  235| 
  236|     return {
  237|         "engine": "breakout",
  238|         "score": float(score),
  239|         "direction": int(direction),
  240|         "reason": "trend_follow" if direction != 0 else "weak_breakout",
  241|         "meta": {
  242|             "trend_bias": float(trend),
  243|             "momentum": float(momentum),
  244|             "ema_spread": float(spread),
  245|         },
  246|     }

### core.engine_runner:trap_engine  (src/core/engine_runner.py:249-279)
  249| def trap_engine(features: dict, cfg: dict) -> dict:
  250|     sweep = _safe_float(features.get("sweep_detected"), 0.0)
  251|     disp = max(0.0, _safe_float(features.get("disp_strength"), 0.0))
  252|     trend = _safe_float(features.get("trend_bias"), 0.0)
  253|     min_score = _safe_float(_cfg_require(cfg, "trap_min_score", "dual_engine"), 0.0)
  254| 
  255|     if sweep <= 0:
  256|         return {
  257|             "engine": "trap",
  258|             "score": 0.0,
  259|             "direction": 0,
  260|             "reason": "no_sweep",
  261|             "meta": {"trend_bias": float(trend)},
  262|         }
  263| 
  264|     score = min(1.0, disp)
  265|     direction = -_signed_direction(trend)
  266|     if score < min_score:
  267|         direction = 0
  268| 
  269|     return {
  270|         "engine": "trap",
  271|         "score": float(score),
  272|         "direction": int(direction),
  273|         "reason": "liquidity_trap" if direction != 0 else "weak_trap",
  274|         "meta": {
  275|             "sweep_detected": int(sweep),
  276|             "disp_strength": float(disp),
  277|             "trend_bias": float(trend),
  278|         },
  279|     }
STUBS (callees outside this flow - signature + first docstring line only)
- core.engine_runner:_safe_float  src/core/engine_runner.py:163  `def _safe_float(value, default: float = 0.0) -> float:`
- core.engine_runner:_cfg_require  src/core/engine_runner.py:148  `def _cfg_require(cfg: dict, key: str, section: str = "") -> object:`  - Strict config accessor — raises KeyError if key is absent.
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10]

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


============================== PACKET A-0085 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0085 (tier A) - root core.engine_runner:EngineRunner.run
- Intended behaviour (spec):
  [core.engine_runner] (authority: CLAUDE.md 1, 4 (mandatory engines); F-037, F-070)
  - EXPECTED_ENGINES = {crt, gaussian, zone_gate, rr}; all four are mandatory.
  - Fusion is gated by weighted completeness; a missing engine must not produce silent partial fusion.
  - EngineRunner is the scoring/filter authority; the planner only consumes its outputs.
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _regime_governor_legacy -> SignalAuditRecorder.start_bar [i] -> SignalAuditRecorder.record_zone [i] -> RRFusionLayer.score_dict [i] -> _empty_canonical_features -> SignalAuditRecorder.record_engines [i] -> SignalAuditRecorder.record_fusion [i] -> AcceptanceController.get_thresholds [i]
- Called from: core.engine_runner:EngineRunner.run, scripts.analysis.rr_confidence_probe:main
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### core.engine_runner:_regime_governor_legacy  (src/core/engine_runner.py:282-350)
  282| def _regime_governor_legacy(regime: str, dual_results: dict, cfg: dict) -> dict:
  283|     # LEGACY free-function version of RegimeGovernor.
  284|     # Used by EngineRunner when ultron_gate_enabled=false (backtest/training path).
  285|     # No percentile gate, no daily quota. Prefer RegimeGovernor class for live trading.
  286|     breakout = dual_results.get("breakout", {})
  287|     trap = dual_results.get("trap", {})
  288|     neutral_min = _safe_float(_cfg_require(cfg, "neutral_min_score", "dual_engine"), 0.0)
  289| 
  290|     if regime == "trend":
  291|         selected = breakout
  292|         gate_reason = "regime_trend"
  293|     elif regime == "range":
  294|         selected = trap
  295|         gate_reason = "regime_range"
  296|     else:
  297|         b_score = _safe_float(breakout.get("score"), 0.0)
  298|         t_score = _safe_float(trap.get("score"), 0.0)
  299|         b_dir = int(breakout.get("direction", 0))
  300|         t_dir = int(trap.get("direction", 0))
  301| 
  302|         if b_score < neutral_min and t_score < neutral_min:
  303|             return {"allow": False, "reason": "neutral_low_confidence", "selected": None}
  304| 
  305|         # PRIORITY RESOLUTION: Both engines passed - select highest score
  306|         if b_score > t_score:
  307|             selected = {
  308|                 "engine": "breakout",
  309|                 "score": b_score,
  310|                 "direction": b_dir
  311|             }
  312|             resolution_reason = "breakout_higher_score"
  313| 
  314|         elif t_score > b_score:
  315|             selected = {
  316|                 "engine": "trap",
  317|                 "score": t_score,
  318|                 "direction": t_dir
  319|             }
  320|             resolution_reason = "trap_higher_score"
  321| 
  322|         else:
  323|             selected = {
  324|                 "engine": "trap",
  325|                 "score": t_score,
  326|                 "direction": t_dir
  327|             }
  328|             resolution_reason = "equal_score_trap_default"
  329| 
  330|         confidence = max(b_score, t_score)
  331| 
  332|         logger.info(
  333|             f"ULTRON_RESOLUTION: breakout={b_score:.4f} "
  334|             f"trap={t_score:.4f} selected={selected['engine']} "
  335|             f"reason={resolution_reason} "
  336|             f"direction_conflict={b_dir != t_dir} "
  337|             f"confidence={confidence:.4f}"
  338|         )
  339| 
  340|         gate_reason = "regime_neutral_resolved"
  341| 
  342|     direction = int(selected.get("direction", 0))
  343|     if direction == 0:
  344|         return {"allow": False, "reason": f"{gate_reason}_no_direction", "selected": selected}
  345| 
  346|     return {
  347|         "allow": True,
  348|         "reason": gate_reason,
  349|         "selected": selected,
  350|     }

### core.signal_audit:SignalAuditRecorder.start_bar  (src/core/signal_audit.py:109-123)
  109|     def start_bar(self, bar_id: str, timestamp: str, price: float) -> None:
  110|         if not self.debug_mode:
  111|             return
  112|         self._current = {
  113|             "bar_id":    str(bar_id),
  114|             "timestamp": str(timestamp),
  115|             "price":     float(price),
  116|             "zone":      {},
  117|             "engines":   {},
  118|             "fusion":    {},
  119|             "risk":      {},
  120|             "decision":  None,
  121|             "reason":    None,
  122|             "force_pass_override": False,
  123|         }

### core.signal_audit:SignalAuditRecorder.record_zone  (src/core/signal_audit.py:125-138)
  125|     def record_zone(self, zone_result: dict) -> None:
  126|         if not self.debug_mode:
  127|             return
  128|         safe = zone_result or {}
  129|         self._current["zone"] = {
  130|             "passed":              bool(safe.get("passed", False)),
  131|             "score":               float(safe.get("score", 0.0)),
  132|             "reason":              str(safe.get("reason", "")),
  133|             "force_pass_override": bool(safe.get("force_pass_override", False)),
  134|             "real_passed":         safe.get("real_passed"),
  135|         }
  136|         self._current["force_pass_override"] = bool(safe.get("force_pass_override", False))
  137|         if safe.get("passed"):
  138|             self._zone_passes += 1

### config_layer.rr.rr_fusion:RRFusionLayer.score_dict  (src/config_layer/rr/rr_fusion.py:207-257)
  207|     def score_dict(
  208|         self,
  209|         depth: float,
  210|         body: float,
  211|         disp: float,
  212|         ema_momentum_kernel_score: float,
  213|         gaussian_p_win: float,
  214|         is_asia: float,
  215|         is_london: float,
  216|         is_newyork: float,
  217|         hour: int,
  218|         threshold: Optional[float] = None,
  219|     ) -> Dict[str, Any]:
  220|         if not self._enabled:
  221|             return _passthrough(ema_momentum_kernel_score, gaussian_p_win, "disabled")
  222|         if not self._loaded:
  223|             return _passthrough(ema_momentum_kernel_score, gaussian_p_win, "model_not_loaded")
  224| 
  225|         if depth > _DRIFT_THRESHOLD or body > _DRIFT_THRESHOLD or disp > _DRIFT_THRESHOLD:
  226|             return _passthrough(ema_momentum_kernel_score, gaussian_p_win, "drift_detected")
  227| 
  228|         features = _empty_canonical_features()
  229|         features["retest_depth"] = float(depth)
  230|         features["body_ratio"] = float(body)
  231|         features["disp_strength"] = float(disp)
  232| 
  233|         thr = threshold if threshold is not None else self._threshold
  234|         try:
  235|             vector = build_feature_vector(features)
  236|             return self._engine.predict(  # type: ignore[union-attr]
  237|                 features=vector,
  238|                 ema_momentum_kernel_score=float(ema_momentum_kernel_score),
  239|                 gaussian_p_win=float(gaussian_p_win),
  240|                 threshold=thr,
  241|             )
  242|         except FeatureDimensionError as exc:
  243|             warnings.warn(f"[RRFusionLayer] {exc}")
  244|             try:
  245|                 from utils.integrity_events import emit_integrity_event
  246|                 emit_integrity_event(
  247|                     "RR_FEATURE_DIM_MISMATCH",
  248|                     "ERROR",
  249|                     "rr_fusion",
  250|                     {"error": str(exc), "action": "predict_refused"},
  251|                 )
  252|             except Exception:
  253|                 pass
  254|             return _passthrough(ema_momentum_kernel_score, gaussian_p_win, "feature_dimension_mismatch")
  255|         except Exception as exc:
  256|             warnings.warn(f"[RRFusionLayer] Inference error: {exc}")
  257|             return _passthrough(ema_momentum_kernel_score, gaussian_p_win, "inference_error")

### core.signal_audit:SignalAuditRecorder.record_engines  (src/core/signal_audit.py:140-147)
  140|     def record_engines(self, engine_results: dict) -> None:
  141|         if not self.debug_mode:
  142|             return
  143|         safe = engine_results or {}
  144|         self._current["engines"] = {
  145|             name: {"score": float((result or {}).get("score", 0.0))}
  146|             for name, result in safe.items()
  147|         }

### core.signal_audit:SignalAuditRecorder.record_fusion  (src/core/signal_audit.py:149-161)
  149|     def record_fusion(self, fusion_result: dict) -> None:
  150|         if not self.debug_mode:
  151|             return
  152|         safe = fusion_result or {}
  153|         self._current["fusion"] = {
  154|             "final_score": float(safe.get("final_score", 0.0)),
  155|             "variance":    safe.get("variance"),
  156|             "entropy":     safe.get("entropy"),
  157|             "threshold":   safe.get("threshold"),
  158|             "accepted":    safe.get("accepted"),
  159|         }
  160|         if float(safe.get("final_score", 0.0)) >= 0.5:
  161|             self._fusion_passes += 1

### core.acceptance_controller:AcceptanceController.get_thresholds  (src/core/acceptance_controller.py:182-187)
  182|     def get_thresholds(self) -> dict:
  183|         """
  184|         Return current thresholds for injection into DecisionEngine config.
  185|         Always returns a valid dict — never raises.
  186|         """
  187|         return self.compute_thresholds()
STUBS (callees outside this flow - signature + first docstring line only)
- core.engine_runner:_safe_float  src/core/engine_runner.py:163  `def _safe_float(value, default: float = 0.0) -> float:`
- core.engine_runner:_cfg_require  src/core/engine_runner.py:148  `def _cfg_require(cfg: dict, key: str, section: str = "") -> object:`  - Strict config accessor — raises KeyError if key is absent.
- config_layer.rr.rr_fusion:_passthrough  src/config_layer/rr/rr_fusion.py:39  `def _passthrough(ema_momentum_kernel_score: float, gaussian_p_win: float, reason: str) -> Dict[str, Any]:`
- features.feature_pipeline:build_feature_vector  src/features/feature_pipeline.py:407  `def build_feature_vector(features: dict) -> list:`  - Convert a canonical feature dict to a deterministically-ordered list.
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- core.acceptance_controller:AcceptanceController.compute_thresholds  src/core/acceptance_controller.py:147  `def compute_thresholds(self) -> dict:`  - Compute statistically-derived thresholds from current history.
TRIVIAL (omitted, <= 4 lines): _empty_canonical_features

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


============================== PACKET A-0086#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0086#1/2 (tier A) - root core.engine_runner:EngineRunner.run
- Intended behaviour (spec):
  [core.engine_runner] (authority: CLAUDE.md 1, 4 (mandatory engines); F-037, F-070)
  - EXPECTED_ENGINES = {crt, gaussian, zone_gate, rr}; all four are mandatory.
  - Fusion is gated by weighted completeness; a missing engine must not produce silent partial fusion.
  - EngineRunner is the scoring/filter authority; the planner only consumes its outputs.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EngineRunner.run -> EngineRunner._reject -> _safe_float -> _cfg_require -> score_zone_cluster -> compute_weighted_cluster_score -> run_feature_cluster_similarity -> filter_canonical_inputs
- Called from: core.engine_runner:EngineRunner.__init__, core.engine_runner:_regime_governor_legacy, core.engine_runner:_trend_confirmed, core.engine_runner:breakout_engine, core.engine_runner:detect_regime
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### core.engine_runner:EngineRunner.run  (src/core/engine_runner.py:646-1192)  [WINDOW 646-995 of a 547-line function: names defined above line 646 are out of view - list them under Need to see, do not guess]
  646|     def run(self, input_data: dict, context: dict, actual_pnl: float | None = None) -> dict:
  647|         # ------------------------------------------------------------------ #
  648|         # Step 1: Adapter gating                                              #
  649|         # ------------------------------------------------------------------ #
  650|         merged = {**input_data, **(context or {})}
  651|         adapter_result = self.adapter.compute(merged)
  652| 
  653|         # Audit: start bar record (no-op when debug_mode=False)
  654|         bar_id    = str(input_data.get("bar_id", id(input_data)))
  655|         timestamp = str(input_data.get("timestamp", ""))
  656|         price     = float(input_data.get("close", input_data.get("price", 0.0)))
  657|         self._audit.start_bar(bar_id, timestamp, price)
  658| 
  659|         # Use <= 0.0 to guard against floating-point values like -0.0 or tiny
  660|         # negatives from future adapter extensions, without relying on == 0.0.
  661|         if adapter_result.get("score", 1.0) <= 0.0:
  662|             reason = adapter_result.get("reason", "adapter_rejected")
  663|             self._audit.finalize("REJECT", reason)
  664|             self._audit.flush()
  665|             return self._reject(
  666|                 reason,
  667|                 input_data=input_data,
  668|                 actual_pnl=actual_pnl,
  669|                 adapter_result=adapter_result,
  670|             )
  671| 
  672|         # ------------------------------------------------------------------ #
  673|         # Step 2: Run ALL engines unconditionally                             #
  674|         # ------------------------------------------------------------------ #
  675|         
  676|         zonegate_input = {**input_data, **(context or {})}
  677| 
  678|         _zone_threshold = float(_cfg_require(self.config, "feature_cluster_similarity_cluster_threshold", "engine_runner"))
  679|         _exec_mode = str(_cfg_require(self.config, "feature_cluster_similarity_execution_mode", "engine_runner"))
  680|         _debug_mode = bool(_cfg_require(self.config, "debug_mode", "engine_runner"))
  681|         # feature_cluster_similarity cluster-aggregation knobs (fail-fast nested read — §6.5 A1 rule)
  682|         _zone_gate_cfg = _cfg_require(self.config, "feature_cluster_similarity", "engine_runner")
  683|         _cluster_min_n = int(_cfg_require(_zone_gate_cfg, "cluster_min_n", "engine_runner.feature_cluster_similarity"))
  684|         _cluster_spread_max = float(_cfg_require(_zone_gate_cfg, "cluster_spread_max", "engine_runner.feature_cluster_similarity"))
  685|         _zone_debug_config = {
  686|             "zones_loaded_count": len(getattr(self._zone_gate, "_zones", []) or []),
  687|             "inside_zone":        False,
  688|             "zone_strength":      float(zonegate_input.get("zone_strength",  0.0)),
  689|             "zone_freshness":     float(zonegate_input.get("zone_freshness", 0.0)),
  690|             "distance_to_nearest":zonegate_input.get("zone_distance"),
  691|         } if _debug_mode else None
  692| 
  693|         # Hard-path cluster score — shared helper (HistoricalZoneMapper parity).
  694|         # Soft mode still applied below as a score-only override.
  695|         _zone_scored = score_zone_cluster(
  696|             zonegate_input,
  697|             self._zone_gate,
  698|             feature_cluster_similarity_cluster_threshold=_zone_threshold,
  699|             cluster_min_n=_cluster_min_n,
  700|             cluster_spread_max=_cluster_spread_max,
  701|             execution_mode=_exec_mode,
  702|             zone_debug_config=_zone_debug_config,
  703|         )
  704|         zone_raw = dict(_zone_scored.get("meta") or {})
  705|         if "score" not in zone_raw:
  706|             zone_raw["score"] = _zone_scored["score"]
  707|             zone_raw["passed"] = _zone_scored["passed"]
  708| 
  709|         # Soft zone scoring (optional override of score only — pass/fail still from hard gate)
  710|         _zone_mode = str(_cfg_require(self.config, "feature_cluster_similarity_mode", "engine_runner"))
  711|         if _zone_mode == "soft":
  712|             soft_score = _compute_soft_zone_score(zonegate_input)
  713|             zone_raw = {**zone_raw, "score": soft_score}
  714| 
  715|         # Audit: record zone result
  716|         self._audit.record_zone(zone_raw)
  717| 
  718|         zone_result = {
  719|             "engine": "feature_cluster_similarity",
  720|             "score": float(zone_raw.get("score", 0.0)),
  721|             "direction": 1 if zone_raw.get("passed") else 0,
  722|             "meta": zone_raw,
  723|         }
  724|         # [IC-007 / PLAN-002] inject the HOW-owned engines-path weights (previously context={}
  725|         # meant the CODE default tuple in engines.crt_engine always won — the dual-path gap).
  726|         crt_result = crt_compute(
  727|             trade_id="Test:", features=input_data,
  728|             context={"score_component_weights": self._score_component_weights},
  729|         )
  730|         # Extract CRT-determined direction so the gaussian engine can apply
  731|         # feature mirroring for short trades (MLGaussianEngine / direction-aware path).
  732|         # input_data["direction"] is an int (1=LONG, -1=SHORT) set by backtest_v2.py
  733|         # lines 1639-1641 before calling engine_runner.run().
  734|         # EPIC-84 STORY-84.2: direction is a per-trade value. It no longer falls back to
  735|         # "long" when absent/unusable — the candle is REJECTED with a named reason and the
  736|         # engine keeps running (``signal_dir`` remains the accepted alias).
  737|         _dir_key = "direction" if "direction" in input_data else "signal_dir"
  738|         if not missing_keys(input_data, (_dir_key,)):
  739|             try:
  740|                 _dir_raw = int(input_data[_dir_key])
  741|             except (TypeError, ValueError):
  742|                 _dir_raw = 0
  743|         else:
  744|             _dir_raw = None
  745|         if not _dir_raw:
  746|             reason = (
  747|                 missing_reason("input_data", ["direction"]) if _dir_raw is None
  748|                 else "input_data_invalid_direction"
  749|             )
  750|             self._audit.finalize("REJECT", reason)
  751|             self._audit.flush()
  752|             return self._reject(
  753|                 reason,
  754|                 input_data=input_data,
  755|                 actual_pnl=actual_pnl,
  756|                 adapter_result=adapter_result,
  757|             )
  758|         _gauss_dir = "short" if _dir_raw < 0 else "long"
  759|         gaussian_result = self.gaussian.compute(input_data, direction=_gauss_dir)
  760| 
  761|         # Shadow ML comparison (shadow_ml mode only).
  762|         # Heuristic score already in gaussian_result["score"] → enters fusion unchanged.
  763|         # ML score attached under ["shadow"] → logged to engines_raw, never in fusion.
  764|         if self.gaussian_shadow is not None:
  765|             try:
  766|                 _sh = self.gaussian_shadow.compute(input_data, direction=_gauss_dir)
  767|                 gaussian_result["shadow"] = {
  768|                     "score":     _sh["score"],
  769|                     "reason":    _sh.get("reason", "shadow_ml"),
  770|                     "meta":      _sh.get("meta", {}),
  771|                     "delta":     round(_sh["score"] - gaussian_result["score"], 4),
  772|                     "agreement": bool((_sh["score"] >= 0.5) == (gaussian_result["score"] >= 0.5)),
  773|                 }
  774|             except Exception as _se:
  775|                 logger.debug("EngineRunner: shadow gaussian compute failed — %s", _se)
  776| 
  777|         rr_result = self.rr.compute(input_data)
  778|         base_rr_score = _safe_float(rr_result.get("score"), 0.0)
  779| 
  780|         # Optional RR enhancement layer: after CandleCommitment, before FusionEngine.
  781|         if self.rr_fusion and self.rr_fusion.is_loaded:
  782|             try:
  783|                 _rr_thr = float(_cfg_require(
  784|                     _cfg_require(self.config, "rr_fusion", "engine_runner"),
  785|                     "threshold", "engine_runner.rr_fusion"
  786|                 ))
  787|                 if self._rr_fusion_full_vector:
  788|                     # F-038 Fix A: feed the FULL canonical vector so the model evaluates real inputs
  789|                     # (RRFusionLayer.score → build_feature_vector → predict), instead of the 3-feature
  790|                     # score_dict stub that forces a ~100% low-confidence gaussian bypass.
  791|                     _g = _safe_float(gaussian_result.get("score"), 0.5)
  792|                     _rr_trade = {k: _safe_float(input_data.get(k), 0.0) for k in CANONICAL_FEATURES}
  793|                     _rr_trade["ema_momentum_kernel_score"] = _g
  794|                     _rr_trade["gaussian_p_win"] = _g
  795|                     rr_fusion_result = self.rr_fusion.score(_rr_trade, threshold=_rr_thr)
  796|                 else:
  797|                     rr_fusion_result = self.rr_fusion.score_dict(
  798|                         depth=_safe_float(input_data.get("retest_depth"), 0.0),
  799|                         body=_safe_float(input_data.get("body_ratio"), 0.0),
  800|                         disp=_safe_float(input_data.get("disp_strength"), 0.0),
  801|                         ema_momentum_kernel_score=_safe_float(gaussian_result.get("score"), 0.5),
  802|                         gaussian_p_win=_safe_float(gaussian_result.get("score"), 0.5),
  803|                         is_asia=_safe_float(input_data.get("is_asia"), 0.0),
  804|                         is_london=_safe_float(input_data.get("is_london"), 0.0),
  805|                         is_newyork=_safe_float(input_data.get("is_newyork"), 0.0),
  806|                         hour=int(_safe_float(input_data.get("hour"), _safe_float((context or {}).get("hour"), 0.0))),
  807|                         threshold=_rr_thr,
  808|                     )
  809|                 fused_rr_score = float(rr_fusion_result.get("final_score", rr_result.get("score", 0.0)))
  810|                 if not math.isfinite(fused_rr_score):
  811|                     raise ValueError("rr_fusion produced non-finite final_score")
  812|                 rr_result = {
  813|                     **rr_result,
  814|                     "score": max(0.0, min(1.0, fused_rr_score)),
  815|                     "rr_fusion": rr_fusion_result,
  816|                 }
  817|                 logger.debug(
  818|                     "EngineRunner: rr_fusion applied base_rr=%.4f fused_rr=%.4f status=%s",
  819|                     base_rr_score,
  820|                     _safe_float(rr_result.get("score"), 0.0),
  821|                     str(rr_fusion_result.get("status", "unknown")),
  822|                 )
  823|             except Exception as exc:
  824|                 logger.warning("EngineRunner: rr_fusion failed, using base RR: %s", exc)
  825| 
  826|         engine_results = {
  827|             "crt": crt_result,
  828|             "ema_momentum_kernel": gaussian_result,
  829|             "feature_cluster_similarity": zone_result,
  830|             "candle_commitment": rr_result,
  831|         }
  832| 
  833|         # 5th engine — StrategyOrchestrator consensus (injected via context dict).
  834|         # live_engine_hook calls StrategyOrchestrator BEFORE EngineRunner and injects
  835|         # the consensus score under context["strategy_consensus_score"].
  836|         # FusionEngine picks it up only when FusionConfig.weight_strategy_consensus > 0.
  837|         _consensus_score = _safe_float(
  838|             (context or {}).get("strategy_consensus_score"), -1.0
  839|         )
  840|         if _consensus_score >= 0.0:
  841|             engine_results["strategy_consensus"] = {
  842|                 "score": max(0.0, min(1.0, _consensus_score)),
  843|                 "direction": int((context or {}).get("strategy_consensus_direction", 0)),
  844|             }
  845| 
  846|         # Audit: record all engine scores
  847|         self._audit.record_engines(engine_results)
  848| 
  849|         # ------------------------------------------------------------------ #
  850|         # Step 3: Engine completeness check                                   #
  851|         # ------------------------------------------------------------------ #
  852|         missing_engines = EXPECTED_ENGINES - engine_results.keys()
  853|         if missing_engines:
  854|             reason = f"incomplete_engine_execution:{sorted(missing_engines)}"
  855|             logger.error(f"EngineRunner: {reason}")
  856|             return self._reject(
  857|                 reason,
  858|                 input_data=input_data,
  859|                 actual_pnl=actual_pnl,
  860|                 adapter_result=adapter_result,
  861|                 engine_results=engine_results,
  862|             )
  863| 
  864|         # ------------------------------------------------------------------ #
  865|         # Step 4: Fusion                                                      #
  866|         # ------------------------------------------------------------------ #
  867|         # Detect regime up-front so fusion weights can adapt to it. Same value
  868|         # is reused at Step 6 by RegimeGovernor — avoids a second computation.
  869|         current_regime = detect_regime(input_data, self.dual_cfg)
  870|         # M2 — emit REGIME_CLASSIFICATION on change only (regime is a deterministic
  871|         # function of features and stable across many bars; per-bar emission would be
  872|         # noise). Observation-only; does not feed fusion.
  873|         if current_regime != self._last_regime:
  874|             _emit_enveloped_jsonl(
  875|                 "REGIME_CLASSIFICATION",
  876|                 str(input_data.get("instrument", "")),
  877|                 {"regime": current_regime, "prev_regime": self._last_regime},
  878|                 _REGIME_CLASSIFICATION_LOG,
  879|             )
  880|             self._last_regime = current_regime
  881|         fusion_result = self.fusion.compute(engine_results, regime=current_regime)
  882|         use_evaluate = bool(getattr(self, "_fusion_use_evaluate", False))
  883|         compare_evaluate = bool(getattr(self, "_fusion_compare_evaluate", False))
  884|         if use_evaluate or compare_evaluate:
  885|             try:
  886|                 eval_fusion = self._evaluate_fusion_path(input_data, context)
  887|                 if compare_evaluate:
  888|                     fusion_result["evaluate_shadow"] = eval_fusion
  889|                 if use_evaluate:
  890|                     fusion_result = {
  891|                         **fusion_result,
  892|                         "final_score": _safe_float(eval_fusion.get("final_score"), 0.0),
  893|                         "evaluate_used": True,
  894|                         "evaluate_action": eval_fusion.get("action"),
  895|                         "evaluate_risk_mult": _safe_float(eval_fusion.get("risk_mult"), 0.0),
  896|                         "evaluate_llm_fired": bool(eval_fusion.get("llm_fired", False)),
  897|                     }
  898|             except Exception as exc:
  899|                 logger.warning("EngineRunner: fusion.evaluate path failed, falling back to compute(): %s", exc)
  900| 
  901|         # Audit: record fusion result
  902|         self._audit.record_fusion(fusion_result)
  903| 
  904|         # Advisory: weighted engine vote (logged but advisory only)
  905|         _weighted_vote = self._compute_weighted_vote(engine_results)
  906|         if _debug_mode:
  907|             logger.debug("EngineRunner weighted_vote=%.4f", _weighted_vote)
  908| 
  909|         # Also reject if fusion itself detected missing engines (defensive)
  910|         if fusion_result.get("missing_engines"):
  911|             reason = f"fusion_missing_engines:{fusion_result['missing_engines']}"
  912|             logger.error(f"EngineRunner: {reason}")
  913|             self._audit.finalize("REJECT", reason)
  914|             self._audit.flush()
  915|             return self._reject(
  916|                 reason,
  917|                 input_data=input_data,
  918|                 actual_pnl=actual_pnl,
  919|                 adapter_result=adapter_result,
  920|                 engine_results=engine_results,
  921|             )
  922| 
  923|         # ------------------------------------------------------------------ #
  924|         # Step 5: Fusion baseline decision                                    #
  925|         # ------------------------------------------------------------------ #
  926|         final_score = _safe_float(fusion_result.get("final_score"), 0.0)
  927|         fusion_threshold = _safe_float(_cfg_require(self.dual_cfg, "fusion_min_score", "engine_runner.dual_engine"), 0.0)
  928|         fusion_rejected = final_score < fusion_threshold
  929| 
  930|         logger.info(
  931|             f"FUSION_GATE: score={final_score:.4f} threshold={fusion_threshold:.4f} "
  932|             f"rejected={fusion_rejected} reached_ultron={not fusion_rejected}"
  933|         )
  934| 
  935|         if fusion_rejected:
  936|             reason = "low_fusion_score"
  937|             return self._reject(
  938|                 reason,
  939|                 input_data=input_data,
  940|                 actual_pnl=actual_pnl,
  941|                 adapter_result=adapter_result,
  942|                 engine_results=engine_results,
  943|                 fusion_result=fusion_result,
  944|             )
  945| 
  946|         # ------------------------------------------------------------------ #
  947|         # Step 5b: Belief gate — temporal conviction accumulator              #
  948|         # Accumulates post-fusion score over consecutive same-direction        #
  949|         # candles before allowing DecisionEngine to proceed.                  #
  950|         # Gate: abs(belief) >= HIGH_CONVICTION OR confirm_count >= MIN_CONFS  #
  951|         # Registry injected by BacktestRunner/LiveRunner — never owned here.  #
  952|         # ------------------------------------------------------------------ #
  953|         _belief_registry = context.get("belief_registry")
  954|         _fusion_dir = int(context.get("strategy_consensus_direction", 0))
  955|         if _belief_registry is not None and self._belief_enabled:
  956|             _instrument   = str(context.get("instrument", "UNKNOWN"))
  957|             _timeframe    = str(context.get("timeframe", "M15"))
  958|             _tracker      = _belief_registry.get(_instrument, _timeframe)
  959|             _belief_state = _tracker.update(final_score, _fusion_dir)
  960|             logger.debug(
  961|                 "BELIEF_GATE: instrument=%s tf=%s belief=%.4f direction=%d "
  962|                 "confirm_count=%d approved=%s reason=%s",
  963|                 _instrument, _timeframe, _belief_state.belief, _fusion_dir,
  964|                 _belief_state.confirm_count, _belief_state.approved, _belief_state.reason,
  965|             )
  966|             if not _belief_state.approved:
  967|                 return {
  968|                     "decision":      "HOLD",
  969|                     "stage":         "BELIEF_GATE",
  970|                     "reason":        _belief_state.reason,
  971|                     "belief":        round(_belief_state.belief, 4),
  972|                     "confirm_count": _belief_state.confirm_count,
  973|                 }
  974| 
  975|         # ------------------------------------------------------------------ #
  976|         # Step 6: Dual-engine regime gate (RegimeGovernor)                    #
  977|         # Controlled by engine_runner.ultron_gate_enabled in production JSON. #
  978|         # false → training/backtest path (no quota or percentile filtering).  #
  979|         # true  → live trading path (full RegimeGovernor active).             #
  980|         # ------------------------------------------------------------------ #
  981|         regime = current_regime  # already computed before Step 4 fusion
  982|         dual_results = {
  983|             "breakout": breakout_engine(input_data, self.dual_cfg),
  984|             "trap":     trap_engine(input_data, self.dual_cfg),
  985|         }
  986| 
  987|         if getattr(self, "_regime_governor_enabled", False):
  988|             # Extract candle date for daily quota boundary
  989|             from datetime import datetime as _dt, date as _date
  990|             _ts_raw = input_data.get("timestamp", "")
  991|             try:
  992|                 _candle_date = _dt.fromisoformat(str(_ts_raw)).date() if _ts_raw else _date.today()
  993|             except (ValueError, TypeError):
  994|                 _candle_date = _date.today()
  995|             # Lazy-init guard (supports test runners created via __new__)
STUBS (callees outside this flow - signature + first docstring line only)
- engines.feature_cluster_similarity:_compute_soft_zone_score  src/engines/feature_cluster_similarity.py:95  `def _compute_soft_zone_score(`  - Soft zone score: Z = w1*exp(-distance) + w2*freshness + w3*strength
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
- core.engine_runner:detect_regime  src/core/engine_runner.py:204  `def detect_regime(features: dict, cfg: dict) -> str:`
- core.engine_runner:_emit_enveloped_jsonl  src/core/engine_runner.py:67  `def _emit_enveloped_jsonl(event_type_name: str, instrument: str, payload: dict, path: "_Path") -> None:`  - M2 curated telemetry: append one canonical envelope to `path`. Observation only —
- core.engine_runner:EngineRunner._evaluate_fusion_path  src/core/engine_runner.py:626  `def _evaluate_fusion_path(self, input_data: dict, context: dict) -> dict:`  - Optional evaluate() path adapter.
- core.engine_runner:EngineRunner._compute_weighted_vote  src/core/engine_runner.py:604  `def _compute_weighted_vote(self, engine_results: dict) -> float:`  - Weighted directional vote: Σ(w_i * direction_i * confidence_i).
- core.engine_runner:breakout_engine  src/core/engine_runner.py:225  `def breakout_engine(features: dict, cfg: dict) -> dict:`
- core.engine_runner:trap_engine  src/core/engine_runner.py:249  `def trap_engine(features: dict, cfg: dict) -> dict:`
- core.engine_runner:_regime_governor_legacy  src/core/engine_runner.py:282  `def _regime_governor_legacy(regime: str, dual_results: dict, cfg: dict) -> dict:`
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
TRIVIAL (omitted, <= 4 lines): _safe_float, filter_canonical_inputs

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.check[4], ?.compute[28], ?.emit[11], ?.evaluate[10], ?.finalize[2], cognitive.cognitive_bus.DecisionSnapshot, core.regime_governor.RegimeGovernor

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


============================== PACKET A-0086#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0086#2/2 (tier A) - root core.engine_runner:EngineRunner.run
- Intended behaviour (spec):
  [core.engine_runner] (authority: CLAUDE.md 1, 4 (mandatory engines); F-037, F-070)
  - EXPECTED_ENGINES = {crt, gaussian, zone_gate, rr}; all four are mandatory.
  - Fusion is gated by weighted completeness; a missing engine must not produce silent partial fusion.
  - EngineRunner is the scoring/filter authority; the planner only consumes its outputs.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EngineRunner.run -> EngineRunner._reject -> _safe_float -> _cfg_require -> score_zone_cluster -> compute_weighted_cluster_score -> run_feature_cluster_similarity -> filter_canonical_inputs
- Called from: core.engine_runner:EngineRunner.__init__, core.engine_runner:_regime_governor_legacy, core.engine_runner:_trend_confirmed, core.engine_runner:breakout_engine, core.engine_runner:detect_regime
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### core.engine_runner:EngineRunner.run  (src/core/engine_runner.py:646-1192)  [WINDOW 966-1192 of a 547-line function: names defined above line 966 are out of view - list them under Need to see, do not guess]
  646|     def run(self, input_data: dict, context: dict, actual_pnl: float | None = None) -> dict:
  647|         # ------------------------------------------------------------------ #
  648|         # Step 1: Adapter gating                                              #
  649|         # ------------------------------------------------------------------ #
  650|         merged = {**input_data, **(context or {})}
  651|         adapter_result = self.adapter.compute(merged)
  652| 
  ...
  966|             if not _belief_state.approved:
  967|                 return {
  968|                     "decision":      "HOLD",
  969|                     "stage":         "BELIEF_GATE",
  970|                     "reason":        _belief_state.reason,
  971|                     "belief":        round(_belief_state.belief, 4),
  972|                     "confirm_count": _belief_state.confirm_count,
  973|                 }
  974| 
  975|         # ------------------------------------------------------------------ #
  976|         # Step 6: Dual-engine regime gate (RegimeGovernor)                    #
  977|         # Controlled by engine_runner.ultron_gate_enabled in production JSON. #
  978|         # false → training/backtest path (no quota or percentile filtering).  #
  979|         # true  → live trading path (full RegimeGovernor active).             #
  980|         # ------------------------------------------------------------------ #
  981|         regime = current_regime  # already computed before Step 4 fusion
  982|         dual_results = {
  983|             "breakout": breakout_engine(input_data, self.dual_cfg),
  984|             "trap":     trap_engine(input_data, self.dual_cfg),
  985|         }
  986| 
  987|         if getattr(self, "_regime_governor_enabled", False):
  988|             # Extract candle date for daily quota boundary
  989|             from datetime import datetime as _dt, date as _date
  990|             _ts_raw = input_data.get("timestamp", "")
  991|             try:
  992|                 _candle_date = _dt.fromisoformat(str(_ts_raw)).date() if _ts_raw else _date.today()
  993|             except (ValueError, TypeError):
  994|                 _candle_date = _date.today()
  995|             # Lazy-init guard (supports test runners created via __new__)
  996|             if not hasattr(self, "_regime_governor"):
  997|                 self._regime_governor = RegimeGovernor()
  998|             gate_result = self._regime_governor.evaluate(
  999|                 regime, dual_results, self.dual_cfg, _candle_date
 1000|             )
 1001|             gate_result["regime"] = regime
 1002| 
 1003|             if not gate_result.get("allow", False):
 1004|                 reason = f"ultron_gate:{gate_result.get('reason', 'blocked')}"
 1005|                 return self._reject(
 1006|                     reason,
 1007|                     input_data=input_data,
 1008|                     actual_pnl=actual_pnl,
 1009|                     adapter_result=adapter_result,
 1010|                     engine_results=engine_results,
 1011|                     fusion_result=fusion_result,
 1012|                     dual_results=dual_results,
 1013|                     gate_result=gate_result,
 1014|                 )
 1015|         else:
 1016|             # Training / backtest pass-through — no quota cap, no percentile gate.
 1017|             # Still respects regime-aware selection and low-confidence neutral rejection
 1018|             # via _regime_governor_legacy() so downstream metadata stays consistent with live.
 1019|             gate_result = _regime_governor_legacy(regime, dual_results, self.dual_cfg)
 1020|             gate_result["regime"] = regime
 1021| 
 1022|             if not gate_result.get("allow", False):
 1023|                 reason = f"ultron_gate:{gate_result.get('reason', 'blocked')}"
 1024|                 return self._reject(
 1025|                     reason,
 1026|                     input_data=input_data,
 1027|                     actual_pnl=actual_pnl,
 1028|                     adapter_result=adapter_result,
 1029|                     engine_results=engine_results,
 1030|                     fusion_result=fusion_result,
 1031|                     dual_results=dual_results,
 1032|                     gate_result=gate_result,
 1033|                 )
 1034| 
 1035|         # ------------------------------------------------------------------ #
 1036|         # Step 7: DecisionEngine — FINAL authority (Issue 5 fix)             #
 1037|         # DecisionEngine.evaluate() is the ONLY place that emits             #
 1038|         # "execute" or "reject". EngineRunner NEVER returns "Approved".      #
 1039|         # ------------------------------------------------------------------ #
 1040|         selected = gate_result.get("selected", {})
 1041|         p_win = _safe_float(
 1042|             engine_results.get("ema_momentum_kernel", {}).get("score"), 0.5
 1043|         )
 1044|         zone_gate_ctx = {
 1045|             "valid": bool(zone_result.get("passed", False)),
 1046|             "score": _safe_float(zone_result.get("score"), 0.0),
 1047|         }
 1048|         # F-048 RESOLVED 2026-07-24 — RR ownership split, DecisionEngine is semantic-only:
 1049|         #   A — CandleCommitment polarity score feeds FusionEngine averaging (weight_candle_commitment), upstream of here.
 1050|         #   C — DecisionEngine has NO economic RR gate anymore, so it reads no rr/rr_semantic here.
 1051|         #   D — True RR is enforced by UltronRiskGate after SL/TP (live_engine_hook).
 1052|         #   B — rr_fusion stays off unless explicitly enabled (shadow/inert by default).
 1053|         # candle_polarity retained on the ctx for the collector audit record ONLY (non-decision);
 1054|         # the former "rr"/"rr_semantic" shim keys are gone — nothing consumes them now.
 1055|         _polarity = _safe_float(
 1056|             engine_results.get("candle_commitment", {}).get("candle_polarity"),
 1057|             _safe_float(
 1058|                 engine_results.get("candle_commitment", {}).get("rr_ratio"),
 1059|                 _safe_float(engine_results.get("candle_commitment", {}).get("score"), 0.0),
 1060|             ),
 1061|         )
 1062|         fusion_ctx = {
 1063|             "candle_polarity": _polarity,   # audit only — not read by DecisionEngine
 1064|             "weak_component": max(
 1065|                 0.0,
 1066|                 1.0 - _safe_float(fusion_result.get("final_score"), 0.0),
 1067|             ),
 1068|         }
 1069| 
 1070|         # Inject adaptive thresholds into config — DecisionEngine reads from config
 1071|         adaptive_thresholds = self._acceptance.get_thresholds()
 1072|         effective_config = {**self.config, **adaptive_thresholds}
 1073| 
 1074|         decision_result = self.decision.evaluate(
 1075|             score=final_score,
 1076|             p_win=p_win,
 1077|             feature_cluster_similarity=zone_gate_ctx,
 1078|             fusion=fusion_ctx,
 1079|             config=effective_config,
 1080|         )
 1081|         # Attach routing metadata (read-only — does NOT change the decision)
 1082|         decision_result["regime"] = regime
 1083|         decision_result["selected_engine"] = selected.get("engine")
 1084|         decision_result["selected_direction"] = selected.get("direction", 0)
 1085|         decision_result["dual_score"] = _safe_float(selected.get("score"), 0.0)
 1086|         decision_result["gate_reason"] = gate_result.get("reason", "")
 1087|         decision_result["final_score"] = final_score
 1088|         decision_result["reject_stage"] = (
 1089|             "decision" if str(decision_result.get("decision", "")).lower() == "reject" else "none"
 1090|         )
 1091| 
 1092|         # ------------------------------------------------------------------ #
 1093|         # Step 8: Log full record                                             #
 1094|         # ------------------------------------------------------------------ #
 1095|         self.collector.log({
 1096|             "adapter": adapter_result,
 1097|             "engines": engine_results,
 1098|             "fusion": fusion_result,
 1099|             "dual_engines": dual_results,
 1100|             "gate": gate_result,
 1101|             "final_score": final_score,
 1102|             "decision": decision_result.get("decision", "UNKNOWN"),
 1103|             "reason": decision_result.get("reason", ""),
 1104|             "reject_stage": decision_result.get("reject_stage", "none"),
 1105|             "missing_engines": [],
 1106|             "features": input_data,
 1107|             "pnl": actual_pnl,
 1108|         })
 1109| 
 1110|         # Update adaptive controllers (per-bar, stateful per session)
 1111|         accepted = str(decision_result.get("decision", "")).lower() == "execute"
 1112|         self._acceptance.update_metrics(
 1113|             engine_scores={
 1114|                 name: float((result or {}).get("score", 0.0))
 1115|                 for name, result in engine_results.items()
 1116|             },
 1117|             fusion_score=final_score,
 1118|             accepted=accepted,
 1119|         )
 1120|         self._acceptance.adjust_thresholds()
 1121|         self._convergence.record_outcome(accepted)
 1122| 
 1123|         # Finalize audit (no-op when debug_mode=False)
 1124|         self._audit.finalize(
 1125|             decision=str(decision_result.get("decision", "UNKNOWN")),
 1126|             reason=str(decision_result.get("reason", "")),
 1127|         )
 1128|         self._audit.flush()
 1129| 
 1130|         # M2 — FEATURE_SNAPSHOT on decision bars (one per scored decision; same cadence
 1131|         # as DECISION_SNAPSHOT below). Curated, not per-bar: this point is reached only
 1132|         # after fusion + decision, so the feature vector is complete and was scored.
 1133|         # Observation-only; never feeds a decision.
 1134|         _emit_enveloped_jsonl(
 1135|             "FEATURE_SNAPSHOT",
 1136|             str(input_data.get("instrument", "")),
 1137|             {
 1138|                 "decision": str(decision_result.get("decision", "")),
 1139|                 "regime":   current_regime,
 1140|                 "features": dict(input_data),
 1141|             },
 1142|             _FEATURE_SNAPSHOT_LOG,
 1143|         )
 1144| 
 1145|         # ── Fire-and-forget: emit decision snapshot to async CognitiveBus ─────
 1146|         # Executes AFTER all decision logic is complete. Non-blocking.
 1147|         # Drops silently on queue full. cognitive key is NOT in return dict.
 1148|         if getattr(self, "_cognitive_bus", None) is not None:
 1149|             try:
 1150|                 import uuid as _uuid  # noqa
 1151|                 import time as _t      # noqa
 1152|                 from cognitive.cognitive_bus import DecisionSnapshot as _DS  # noqa
 1153|                 from events.event_fabric import make_event_envelope, EventType  # noqa
 1154|                 _did = _uuid.uuid4().hex[:8]
 1155|                 _env = make_event_envelope(
 1156|                     event_type = EventType.DECISION_SNAPSHOT,
 1157|                     instrument = str(input_data.get("instrument", "")),
 1158|                     source     = "EngineRunner",
 1159|                     payload    = {
 1160|                         "decision_id": _did,
 1161|                         "decision":    str(decision_result.get("decision", "")),
 1162|                         "score":       round(float(decision_result.get("final_score", 0.0)), 4),
 1163|                         "cluster_id":  int(
 1164|                             engine_results.get("feature_cluster_similarity", {}).get("cluster_id", -1)
 1165|                             if isinstance(engine_results.get("feature_cluster_similarity"), dict) else -1
 1166|                         ),
 1167|                     },
 1168|                 )
 1169|                 _zone_r = engine_results.get("feature_cluster_similarity") or {}
 1170|                 _gauss_r = engine_results.get("ema_momentum_kernel") or {}
 1171|                 _rr_r   = engine_results.get("candle_commitment") or {}
 1172|                 self._cognitive_bus.emit(_DS(
 1173|                     decision_id     = _did,
 1174|                     event_id        = _env["event_id"],
 1175|                     generation      = _env["generation"],
 1176|                     timestamp       = _env["timestamp"],
 1177|                     instrument      = str(input_data.get("instrument", "")),
 1178|                     schema_hash     = _env["schema_hash"],
 1179|                     features        = dict(input_data),
 1180|                     zone_result     = dict(_zone_r) if isinstance(_zone_r, dict) else {},
 1181|                     gaussian_result = dict(_gauss_r) if isinstance(_gauss_r, dict) else {},
 1182|                     rr_result       = dict(_rr_r)   if isinstance(_rr_r, dict) else {},
 1183|                     fusion_result   = dict(fusion_result) if isinstance(fusion_result, dict) else {},
 1184|                     decision        = str(decision_result.get("decision", "")),
 1185|                     cluster_id      = int(
 1186|                         _zone_r.get("cluster_id", -1) if isinstance(_zone_r, dict) else -1
 1187|                     ),
 1188|                 ))
 1189|             except Exception:
 1190|                 pass  # cognitive bus emit never blocks or raises
 1191| 
 1192|         return decision_result
STUBS (callees outside this flow - signature + first docstring line only)
- engines.feature_cluster_similarity:_compute_soft_zone_score  src/engines/feature_cluster_similarity.py:95  `def _compute_soft_zone_score(`  - Soft zone score: Z = w1*exp(-distance) + w2*freshness + w3*strength
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
- core.engine_runner:detect_regime  src/core/engine_runner.py:204  `def detect_regime(features: dict, cfg: dict) -> str:`
- core.engine_runner:_emit_enveloped_jsonl  src/core/engine_runner.py:67  `def _emit_enveloped_jsonl(event_type_name: str, instrument: str, payload: dict, path: "_Path") -> None:`  - M2 curated telemetry: append one canonical envelope to `path`. Observation only —
- core.engine_runner:EngineRunner._evaluate_fusion_path  src/core/engine_runner.py:626  `def _evaluate_fusion_path(self, input_data: dict, context: dict) -> dict:`  - Optional evaluate() path adapter.
- core.engine_runner:EngineRunner._compute_weighted_vote  src/core/engine_runner.py:604  `def _compute_weighted_vote(self, engine_results: dict) -> float:`  - Weighted directional vote: Σ(w_i * direction_i * confidence_i).
- core.engine_runner:breakout_engine  src/core/engine_runner.py:225  `def breakout_engine(features: dict, cfg: dict) -> dict:`
- core.engine_runner:trap_engine  src/core/engine_runner.py:249  `def trap_engine(features: dict, cfg: dict) -> dict:`
- core.engine_runner:_regime_governor_legacy  src/core/engine_runner.py:282  `def _regime_governor_legacy(regime: str, dual_results: dict, cfg: dict) -> dict:`
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
TRIVIAL (omitted, <= 4 lines): _safe_float, filter_canonical_inputs

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.check[4], ?.compute[28], ?.emit[11], ?.evaluate[10], ?.finalize[2], cognitive.cognitive_bus.DecisionSnapshot, core.regime_governor.RegimeGovernor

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


============================== PACKET A-0087 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0087 (tier A) - root core.feature_store:FeatureFrame.to_dict
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeatureFrame.to_dict -> FeatureStore.get_history [i] -> FeatureStore._compute_derived [i] -> FeatureStore._validate_schema [i] -> FeatureStore.validate_or_raise [i]
- Called from: core.feature_store:FeatureStore.process
KNOWN (already recorded - do NOT re-report these):
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin

CODE (only these functions are under review; STUBS are context only)
### core.feature_store:FeatureFrame.to_dict  (src/core/feature_store.py:31-41)
   31|     def to_dict(self) -> Dict:
   32|         """Convert to JSON‑serialisable dict for logging."""
   33|         ts = self.timestamp
   34|         if hasattr(ts, "isoformat"):
   35|             ts = ts.isoformat()
   36|         return {
   37|             "candle_idx": self.candle_idx,
   38|             "timestamp": ts,
   39|             "features": self.features,
   40|             "_data_integrity": self.integrity,
   41|         }

### core.feature_store:FeatureStore._compute_derived  (src/core/feature_store.py:178-200)
  178|     def _compute_derived(self, d: Dict, candle_idx: int) -> None:
  179|         """Compute derived canonical features that are not supplied directly."""
  180|         # double_sweep: prefer causal_structure result; still track history for callers
  181|         if "liquidity_sweep" in d:
  182|             try:
  183|                 val = int(d["liquidity_sweep"])
  184|                 self._liquidity_sweep_history.append(val)
  185|             except (TypeError, ValueError):
  186|                 pass  # ignore non-numeric
  187| 
  188|         # If causal_structure already set double_sweep, keep it; else derive from history
  189|         if "double_sweep" not in d or d.get("double_sweep") is None:
  190|             if self._liquidity_sweep_history:
  191|                 has_pos = any(v > 0 for v in self._liquidity_sweep_history if isinstance(v, (int, float)))
  192|                 has_neg = any(v < 0 for v in self._liquidity_sweep_history if isinstance(v, (int, float)))
  193|                 d["double_sweep"] = 1 if (has_pos and has_neg) else 0
  194|             else:
  195|                 d["double_sweep"] = 0
  196| 
  197|         # Ensure volume_ratio is present
  198|         if "volume_ratio" not in d:
  199|             d["volume_ratio"] = 1.0
  200|             logger.warning("volume_ratio missing, set to 1.0")

### core.feature_store:FeatureStore._validate_schema  (src/core/feature_store.py:214-219)
  214|     def _validate_schema(self, d: Dict) -> None:
  215|         """Internal schema check used by process()."""
  216|         missing = [k for k in CANONICAL_FEATURES if k not in d]
  217|         if missing:
  218|             raise ValueError(f"FeatureStore: missing canonical keys: {missing}")
  219|         validate_features(d, CANONICAL_FEATURES)

### core.feature_store:FeatureStore.validate_or_raise  (src/core/feature_store.py:202-212)
  202|     def validate_or_raise(self, features: Dict) -> None:
  203|         """
  204|         Public contract enforcer — call before passing any feature dict to an engine.
  205|         Raises FeatureValidationError (subclass of ValueError) on schema mismatch.
  206|         """
  207|         missing = [k for k in CANONICAL_FEATURES if k not in features]
  208|         if missing:
  209|             raise FeatureValidationError(
  210|                 f"FeatureStore: missing canonical keys: {missing}"
  211|             )
  212|         validate_features(features, CANONICAL_FEATURES)
STUBS (callees outside this flow - signature + first docstring line only)
- features.schema_validator:validate_features  src/features/schema_validator.py:21  `def validate_features(features: dict, schema: tuple) -> None:`  - Strict key-set validator — fail fast on ANY mismatch.
TRIVIAL (omitted, <= 4 lines): FeatureStore.get_history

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


============================== PACKET A-0088 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0088 (tier A) - root core.feature_store:FeatureStore.process
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeatureStore.process -> FeatureStore._merge_inputs -> FeatureStore._ensure_required -> FeatureStore._apply_causal_structure -> causal_structure_at_bar -> _resolve_double_sweep_window -> resolve_double_sweep_window -> resolve_sweep_semantics
- Called from: core.feature_store:FeatureStore.__init__, features.causal_structure:causal_structure_series
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at

CODE (only these functions are under review; STUBS are context only)
### core.feature_store:FeatureStore.process  (src/core/feature_store.py:80-119)
   80|     def process(
   81|         self,
   82|         candle_idx: int,
   83|         timestamp: Any,
   84|         ohlcv: Dict[str, float],
   85|         auxiliary: Optional[Dict[str, float]] = None,
   86|     ) -> FeatureFrame:
   87|         """
   88|         Main entry point.
   89| 
   90|         Args:
   91|             candle_idx: 0‑based index of the candle.
   92|             timestamp: datetime or numeric timestamp.
   93|             ohlcv: must contain 'open', 'high', 'low', 'close', 'volume'.
   94|             auxiliary: any pre‑computed features (e.g., atr, ema_fast, etc.).
   95| 
   96|         Returns:
   97|             FeatureFrame with every CANONICAL_FEATURES key and the integrity sentinel.
   98|             (48 names under schema v5.0, F-076 — `_validate_schema` checks against the constant,
   99|             never a literal; this docstring said "33" from the v2.0 era.)
  100|         """
  101|         raw = self._merge_inputs(ohlcv, auxiliary or {})
  102|         self._ensure_required(raw)
  103|         # FC1-A: publish delayed-confirmed structure from history (same as batch)
  104|         self._apply_causal_structure(raw, ohlcv)
  105|         self._compute_derived(raw, candle_idx)
  106|         self._validate_schema(raw)
  107|         raw["_data_integrity"] = "real"
  108|         if "volume_ratio" not in raw:
  109|             raw["volume_ratio"] = 1.0
  110|         if "double_sweep" not in raw:
  111|             raw["double_sweep"] = 0
  112|         frame = FeatureFrame(
  113|             candle_idx=candle_idx,
  114|             timestamp=timestamp,
  115|             features=raw,
  116|             integrity="real",
  117|         )
  118|         self._history.append(frame)
  119|         return frame

### core.feature_store:FeatureStore._merge_inputs  (src/core/feature_store.py:129-134)
  129|     def _merge_inputs(self, ohlcv: Dict, auxiliary: Dict) -> Dict:
  130|         merged = ohlcv.copy()
  131|         for k, v in auxiliary.items():
  132|             if k not in merged:
  133|                 merged[k] = v
  134|         return merged

### core.feature_store:FeatureStore._ensure_required  (src/core/feature_store.py:136-141)
  136|     def _ensure_required(self, d: Dict) -> None:
  137|         """Check that raw required fields are present."""
  138|         required = {"open", "high", "low", "close", "volume", "atr", "ema_fast", "ema_slow", "session"}
  139|         missing = required - set(d.keys())
  140|         if missing:
  141|             raise ValueError(f"FeatureStore: missing required fields: {missing}")

### core.feature_store:FeatureStore._apply_causal_structure  (src/core/feature_store.py:143-176)
  143|     def _apply_causal_structure(self, d: Dict, ohlcv: Dict[str, float]) -> None:
  144|         """Overwrite structure dims with FC1-A delayed-confirmed values from OHLCV history."""
  145|         atr = float(d.get("atr", 0.0) or 0.0)
  146|         self._ohlcv_hist.append(
  147|             {
  148|                 "high": float(ohlcv["high"]),
  149|                 "low": float(ohlcv["low"]),
  150|                 "close": float(ohlcv["close"]),
  151|                 "atr": atr,
  152|             }
  153|         )
  154|         try:
  155|             from features.causal_structure import causal_structure_at_bar
  156| 
  157|             highs = [r["high"] for r in self._ohlcv_hist]
  158|             lows = [r["low"] for r in self._ohlcv_hist]
  159|             closes = [r["close"] for r in self._ohlcv_hist]
  160|             atrs = [r["atr"] for r in self._ohlcv_hist]
  161|             struct = causal_structure_at_bar(
  162|                 highs, lows, closes, atrs,
  163|                 liquidity_sweep_history=list(self._liquidity_sweep_history),
  164|                 sweep_semantics=self._sweep_semantics,
  165|             )
  166|             # Only CANONICAL structure keys — skip internal _last_swing_* helpers
  167|             for key, val in struct.items():
  168|                 if key.startswith("_"):
  169|                     continue
  170|                 d[key] = val
  171|             if self._e01 is not None:
  172|                 # FM-090..093 from the carried lifecycle (features.level_lifecycle owns the math).
  173|                 d.update(self._e01.step(highs, lows, closes[-1],
  174|                                         struct.get("swing_high") == 1.0, struct.get("swing_low") == 1.0))
  175|         except Exception as exc:
  176|             logger.warning("FeatureStore: causal structure failed (%s); leaving feeder values", exc)

### features.causal_structure:causal_structure_at_bar  (src/features/causal_structure.py:227-267)
  227| def causal_structure_at_bar(
  228|     highs: Sequence[float],
  229|     lows: Sequence[float],
  230|     closes: Sequence[float],
  231|     atrs: Sequence[float],
  232|     *,
  233|     k: int | None = None,
  234|     liquidity_sweep_history: Sequence[int] | None = None,
  235|     double_sweep_window: int | None = None,
  236|     sweep_semantics: str | None = None,
  237| ) -> Dict[str, float]:
  238|     """Structure features for the last bar of the provided history.
  239| 
  240|     `k=None` / `double_sweep_window=None` / `sweep_semantics=None` resolve from config; pass an
  241|     explicit value to override. In "e01_lifecycle" mode the sweep keys are computed over THIS
  242|     window only; FeatureStore overwrites them from its own carried LevelBook.
  243|     """
  244|     # Resolve once so the series computation and the history-window slice below cannot disagree.
  245|     double_sweep_window = _resolve_double_sweep_window(double_sweep_window)
  246|     if sweep_semantics is None:
  247|         from features.feature_pipeline import resolve_sweep_semantics
  248|         sweep_semantics = resolve_sweep_semantics()
  249|     series = causal_structure_series(
  250|         np.asarray(highs, dtype=float),
  251|         np.asarray(lows, dtype=float),
  252|         np.asarray(closes, dtype=float),
  253|         np.asarray(atrs, dtype=float),
  254|         k=k,
  255|         double_sweep_window=double_sweep_window,
  256|         sweep_semantics=sweep_semantics,
  257|     )
  258|     # Prefer store's double_sweep history window if provided (matches FeatureStore maxlen).
  259|     # Legacy FM-060 only: the signed history cannot carry FM-092's per-side events.
  260|     if liquidity_sweep_history is not None and sweep_semantics == "latest_unconsumed":
  261|         hist = list(liquidity_sweep_history) + [int(series["liquidity_sweep"][-1])]
  262|         hist = hist[-double_sweep_window:]
  263|         has_pos = any(v > 0 for v in hist)
  264|         has_neg = any(v < 0 for v in hist)
  265|         series["double_sweep"][-1] = 1.0 if (has_pos and has_neg) else 0.0
  266| 
  267|     return {name: float(arr[-1]) for name, arr in series.items()}

### features.causal_structure:_resolve_double_sweep_window  (src/features/causal_structure.py:42-52)
   42| def _resolve_double_sweep_window(w: int | None) -> int:
   43|     """Double-sweep lookback: explicit arg wins, else the single config source of truth.
   44| 
   45|     Lives here (not at each call site) so batch and live cannot resolve it differently. Uses the
   46|     same deferred function-local import as `_resolve_k` to avoid a module-level
   47|     ``features -> config_layer`` edge.
   48|     """
   49|     if w is not None:
   50|         return int(w)
   51|     from features.feature_pipeline import resolve_double_sweep_window
   52|     return resolve_double_sweep_window()

### features.feature_pipeline:resolve_double_sweep_window  (src/features/feature_pipeline.py:269-281)
  269| def resolve_double_sweep_window(cfg: Optional[dict] = None) -> int:
  270|     """THE single source of truth for the `double_sweep` lookback window (T-7, 2026-07-19).
  271| 
  272|     Tier 3 BEHAVIORAL — `double_sweep` carries no FM id, so tuning this redefines no registered
  273|     identity. It is nonetheless resolved through one function because the window is consumed on
  274|     BOTH sides of the batch/live boundary (``compute_structure_liquidity`` and, via
  275|     ``causal_structure``, the live ``FeatureStore``); before T-7 the live side defaulted to a
  276|     literal 5 and silently ignored config.
  277|     """
  278|     if cfg is None:
  279|         from config_layer.production_config import get_prod_section
  280|         cfg = get_prod_section("feature_pipeline")
  281|     return int(_require_fp_cfg(cfg, "double_sweep_window"))

### features.feature_pipeline:resolve_sweep_semantics  (src/features/feature_pipeline.py:238-247)
  238| def resolve_sweep_semantics(cfg: Optional[dict] = None) -> str:
  239|     """THE single source of truth for the sweep identity (batch pipeline, live FeatureStore and
  240|     the causal_structure twin all resolve it here, so batch and live cannot disagree)."""
  241|     if cfg is None:
  242|         from config_layer.production_config import get_prod_section
  243|         cfg = get_prod_section("feature_pipeline")
  244|     value = _require_fp_cfg(cfg, "sweep_semantics")
  245|     if value not in _SWEEP_SEMANTICS:
  246|         raise ValueError(f"feature_pipeline.sweep_semantics={value!r} is not one of {_SWEEP_SEMANTICS}")
  247|     return value
STUBS (callees outside this flow - signature + first docstring line only)
- core.feature_store:FeatureStore._compute_derived  src/core/feature_store.py:178  `def _compute_derived(self, d: Dict, candle_idx: int) -> None:`  - Compute derived canonical features that are not supplied directly.
- core.feature_store:FeatureStore._validate_schema  src/core/feature_store.py:214  `def _validate_schema(self, d: Dict) -> None:`  - Internal schema check used by process().
- features.causal_structure:causal_structure_series  src/features/causal_structure.py:73  `def causal_structure_series(`  - Full-series causal structure matching FeaturePipeline production binding.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:_require_fp_cfg  src/features/feature_pipeline.py:186  `def _require_fp_cfg(cfg: dict, key: str) -> object:`  - Strict accessor for the `feature_pipeline` config section.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.step[5]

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


============================== PACKET A-0089 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0089 (tier A) - root core.fusion_engine:ScoreNormalizer.n_samples
- Intended behaviour (spec):
  [core.fusion_engine] (authority: CLAUDE.md 1 (scores fused under a weighted-completeness gate))
  - Fuses the four engine scores under a weighted-completeness gate.
  - Weights and thresholds are config values, not code literals.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ScoreNormalizer.n_samples -> EngineHealthTracker.push [i] -> FusionConfig.from_section [i] -> FusionResult.to_dict [i] -> GaussianAdapter.score [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-005: TradeNet v2 is BUILT but unwired (fusion neural slot is a stub)

CODE (only these functions are under review; STUBS are context only)
### core.fusion_engine:FusionConfig.from_section  (src/core/fusion_engine.py:184-213)
  184|     def from_section(cls, section: dict) -> "FusionConfig":
  185|         """Strict constructor from the ``fusion_engine`` config section (no defaults)."""
  186|         v = require_all(section, cls.REQUIRED_KEYS,
  187|                         section_name="fusion_engine", consumer="FusionConfig")
  188|         rfw = v["regime_fusion_weights"]
  189|         if not isinstance(rfw, dict):
  190|             raise TypeError(
  191|                 "fusion_engine.regime_fusion_weights must be a mapping, got "
  192|                 f"{type(rfw).__name__}"
  193|             )
  194|         return cls(
  195|             gaussian_weight=float(v["gaussian_weight"]),
  196|             neural_weight=float(v["neural_weight"]),
  197|             llm_weight=float(v["llm_weight"]),
  198|             llm_lower_band=float(v["llm_lower_band"]),
  199|             llm_upper_band=float(v["llm_upper_band"]),
  200|             enable_llm=bool(v["enable_llm"]),
  201|             tier_full=float(v["tier_full"]),
  202|             tier_half=float(v["tier_half"]),
  203|             tier_quarter=float(v["tier_quarter"]),
  204|             weight_crt=float(v["weight_crt"]),
  205|             weight_ema_momentum_kernel=float(v["weight_ema_momentum_kernel"]),
  206|             weight_feature_cluster_similarity=float(v["weight_feature_cluster_similarity"]),
  207|             weight_candle_commitment=float(v["weight_candle_commitment"]),
  208|             weight_strategy_consensus=float(v["weight_strategy_consensus"]),
  209|             regime_fusion_weights={str(k): dict(w) for k, w in rfw.items()},
  210|             min_consensus_signals=int(v["min_consensus_signals"]),
  211|             min_consensus_agreement=float(v["min_consensus_agreement"]),
  212|             conflict_resolution_policy=str(v["conflict_resolution_policy"]),
  213|         )

### core.fusion_engine:FusionResult.to_dict  (src/core/fusion_engine.py:238-251)
  238|     def to_dict(self) -> dict:
  239|         return {
  240|             "final_score":      round(self.final_score,      4),
  241|             "ema_momentum_kernel": round(self.gaussian,         4),
  242|             "neural":           round(self.neural,    4) if self.neural is not None else None,
  243|             "llm":              round(self.llm,       4) if self.llm    is not None else None,
  244|             "llm_fired":        self.llm_fired,
  245|             "action":           self.action,
  246|             "risk_mult":        round(self.risk_mult,        4),
  247|             # FIX 5
  248|             "normalized_score": round(self.normalized_score, 4),
  249|             "threshold_used":   round(self.threshold_used,   4),
  250|             "reject_stage":     self.reject_stage,
  251|         }

### core.fusion_engine:GaussianAdapter.score  (src/core/fusion_engine.py:268-287)
  268|     def score(self, features: dict, candle_idx: int = 0) -> float:
  269|         """
  270|         Returns a float in [0, 1].
  271|         features : raw cached_features dict from crt_engine_v2 (may include atr_vol).
  272|         Falls back to 0.5 (neutral) if scorer returns None or raises.
  273| 
  274|         CRTGaussianScorer.compute() and CRTCalibratedScorer.compute() both
  275|         accept the raw dict directly — no conversion needed for the Gaussian path.
  276|         The feature_builder is used only by the neural layer (via neural_fn).
  277|         """
  278|         try:
  279|             result = self._scorer.compute(features, candle_idx)
  280|             if result is None:
  281|                 return 0.5
  282|             if isinstance(result, dict):
  283|                 return _clamp(float(result.get("final", result.get("score", 0.5))))
  284|             return _clamp(float(result))
  285|         except Exception as e:
  286|             logger.warning(f"GaussianAdapter.score() failed: {e}. Returning 0.5.")
  287|             return 0.5
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- core.fusion_engine:_clamp  src/core/fusion_engine.py:101  `def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:`
TRIVIAL (omitted, <= 4 lines): ScoreNormalizer.n_samples, EngineHealthTracker.push

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], cls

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


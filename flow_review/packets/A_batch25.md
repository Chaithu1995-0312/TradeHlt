
============================== PACKET A-0319 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0319 (tier A) - root strategies.strategy_orchestrator:OrchestratorResult.is_actionable
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): OrchestratorResult.is_actionable -> OrchestratorResult.to_engine_dict [i] -> OrchestratorResult.to_dict [i] -> StrategyOrchestrator.compute [i] -> StrategyOrchestrator._aggregate -> _append_audit -> _build_audit_record -> StrategyOrchestrator.strategy_ids [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.strategy_orchestrator:OrchestratorResult.to_engine_dict  (src/strategies/strategy_orchestrator.py:184-195)
  184|     def to_engine_dict(self) -> dict:
  185|         """Format compatible with FusionEngine.fuse_strategy_results()."""
  186|         return {
  187|             "signal":          self.signal,
  188|             "confidence":      self.confidence,
  189|             "score":           self.score,
  190|             "signal_count":    self.signal_count,
  191|             "agree_count":     self.agree_count,
  192|             "agreement_ratio": self.agreement_ratio,
  193|             "pair":            self.pair,
  194|             "timeframe":       self.timeframe,
  195|         }

### strategies.strategy_orchestrator:OrchestratorResult.to_dict  (src/strategies/strategy_orchestrator.py:197-204)
  197|     def to_dict(self) -> dict:
  198|         d = asdict(self)
  199|         d["top_result"] = self.top_result.to_dict() if self.top_result else None
  200|         d["all_results"] = [r.to_dict() for r in self.all_results]
  201|         # Phase B: hypotheses contain StrategyIntent objects with lazy Callable fields.
  202|         # Use StrategyIntent.to_dict() which materialises evidence and is JSON-safe.
  203|         d["hypotheses"] = [h.to_dict() for h in self.hypotheses]
  204|         return d

### strategies.strategy_orchestrator:StrategyOrchestrator.compute  (src/strategies/strategy_orchestrator.py:247-271)
  247|     def compute(self, features: dict, candle: dict) -> OrchestratorResult:
  248|         """
  249|         Run all enabled strategies on the current candle.
  250| 
  251|         Returns OrchestratorResult with consensus signal, weighted scores,
  252|         and full per-strategy audit trail.
  253|         """
  254|         t0 = time.perf_counter()
  255|         all_results: List[StrategyResult] = []
  256| 
  257|         for sid, strategy in self._strategies.items():
  258|             try:
  259|                 result = strategy.compute(features, candle)
  260|             except Exception as exc:
  261|                 if self._cfg["fail_open"]:
  262|                     logger.warning("Strategy %s raised %s — substituting NO_TRADE", sid, exc)
  263|                     result = StrategyResult.no_trade(
  264|                         strategy_id=sid, pair=self.pair, timeframe=self.timeframe
  265|                     )
  266|                 else:
  267|                     raise
  268|             all_results.append(result)
  269| 
  270|         elapsed_ms = (time.perf_counter() - t0) * 1000.0
  271|         return self._aggregate(all_results, elapsed_ms, features)

### strategies.strategy_orchestrator:StrategyOrchestrator._aggregate  (src/strategies/strategy_orchestrator.py:279-379)
  279|     def _aggregate(
  280|         self,
  281|         all_results: List[StrategyResult],
  282|         elapsed_ms: float,
  283|         features: Optional[dict] = None,
  284|     ) -> OrchestratorResult:
  285|         cfg = self._cfg
  286|         min_signals: int = int(cfg["min_signal_strategies"])
  287|         min_agree: float = float(cfg["min_agreement_ratio"])
  288|         weights: dict = cfg["weights"]
  289| 
  290|         actionable = [r for r in all_results if r.is_actionable()]
  291|         active_count = len(all_results)
  292|         signal_count = len(actionable)
  293| 
  294|         # Phase B: build StrategyIntent for every result (builder returns None for NO_TRADE).
  295|         # Runs before the gates so ALL strategies are represented in hypotheses,
  296|         # including those filtered by the completeness/consensus gate.
  297|         _feat = features or {}
  298|         _intent_builder = StrategyIntentBuilder()
  299|         for _r in all_results:
  300|             if _r.intent_obj is None:
  301|                 _r.intent_obj = _intent_builder.build(_r, _feat)
  302|         _hypotheses: List[StrategyIntent] = [
  303|             _r.intent_obj for _r in all_results if _r.intent_obj is not None
  304|         ]
  305| 
  306|         def _no_trade(reason: str) -> OrchestratorResult:
  307|             return OrchestratorResult(
  308|                 signal="NO_TRADE", confidence=0.0, score=0.0,
  309|                 active_count=active_count, signal_count=signal_count,
  310|                 agree_count=0, agreement_ratio=0.0,
  311|                 top_result=None, all_results=all_results,
  312|                 pair=self.pair, timeframe=self.timeframe,
  313|                 elapsed_ms=elapsed_ms, gate_reason=reason,
  314|             )
  315| 
  316|         # Completeness gate
  317|         if signal_count < min_signals:
  318|             result = _no_trade(f"completeness_gate: {signal_count}/{min_signals} strategies fired")
  319|             _append_audit(_build_audit_record(result))
  320|             return result
  321| 
  322|         # Count votes per direction
  323|         buy_results  = [r for r in actionable if r.signal == "BUY"]
  324|         sell_results = [r for r in actionable if r.signal == "SELL"]
  325|         consensus_signal = "BUY" if len(buy_results) >= len(sell_results) else "SELL"
  326|         agree_results = buy_results if consensus_signal == "BUY" else sell_results
  327|         agree_count = len(agree_results)
  328|         agreement_ratio = agree_count / signal_count
  329| 
  330|         # Consensus gate
  331|         if agreement_ratio < min_agree:
  332|             result = _no_trade(
  333|                 f"consensus_gate: {agreement_ratio:.0%} agreement < {min_agree:.0%} required"
  334|             )
  335|             _append_audit(_build_audit_record(result))
  336|             return result
  337| 
  338|         # Weighted score + confidence over agreeing results
  339|         total_weight = 0.0
  340|         weighted_score = 0.0
  341|         weighted_conf = 0.0
  342|         for r in agree_results:
  343|             w = float(weights.get(r.strategy_id, 1.0 / len(agree_results)))
  344|             weighted_score += r.score * w
  345|             weighted_conf += r.confidence * w
  346|             total_weight += w
  347| 
  348|         if total_weight > 0.0:
  349|             weighted_score /= total_weight
  350|             weighted_conf /= total_weight
  351| 
  352|         top_result = max(agree_results, key=lambda r: r.confidence)
  353| 
  354|         logger.info(
  355|             "Orchestrator %s %s: %s signal_count=%d agree=%d/%d ratio=%.0f%% "
  356|             "score=%.3f conf=%.2f elapsed=%.1fms",
  357|             self.pair, self.timeframe, consensus_signal,
  358|             signal_count, agree_count, signal_count,
  359|             agreement_ratio, weighted_score, weighted_conf, elapsed_ms,
  360|         )
  361| 
  362|         result = OrchestratorResult(
  363|             signal=consensus_signal,
  364|             confidence=min(weighted_conf, 1.0),
  365|             score=min(weighted_score, 1.0),
  366|             active_count=active_count,
  367|             signal_count=signal_count,
  368|             agree_count=agree_count,
  369|             agreement_ratio=agreement_ratio,
  370|             top_result=top_result,
  371|             all_results=all_results,
  372|             pair=self.pair,
  373|             timeframe=self.timeframe,
  374|             elapsed_ms=elapsed_ms,
  375|             gate_reason="",
  376|             hypotheses=_hypotheses,
  377|         )
  378|         _append_audit(_build_audit_record(result))
  379|         return result

### strategies.strategy_orchestrator:_append_audit  (src/strategies/strategy_orchestrator.py:103-109)
  103| def _append_audit(record: dict) -> None:
  104|     try:
  105|         _AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
  106|         with open(_AUDIT_PATH, "a", encoding="utf-8") as fh:
  107|             fh.write(json.dumps(record) + "\n")
  108|     except Exception as exc:
  109|         logger.debug("strategy_audit write failed (ignored): %s", exc)

### strategies.strategy_orchestrator:_build_audit_record  (src/strategies/strategy_orchestrator.py:112-134)
  112| def _build_audit_record(r: "OrchestratorResult") -> dict:
  113|     return {
  114|         "kind":            "STRATEGY_RESULT",
  115|         "ts":              r.ts,
  116|         "pair":            r.pair,
  117|         "timeframe":       r.timeframe,
  118|         "signal":          r.signal,
  119|         "confidence":      round(r.confidence, 4),
  120|         "score":           round(r.score, 4),
  121|         "signal_count":    r.signal_count,
  122|         "agree_count":     r.agree_count,
  123|         "agreement_ratio": round(r.agreement_ratio, 4),
  124|         "gate_reason":     r.gate_reason,
  125|         "elapsed_ms":      round(r.elapsed_ms, 2),
  126|         "strategies": {
  127|             s.strategy_id: {
  128|                 "signal":     s.signal,
  129|                 "confidence": round(s.confidence, 4),
  130|                 "score":      round(s.score, 4),
  131|             }
  132|             for s in r.all_results
  133|         },
  134|     }
STUBS (callees outside this flow - signature + first docstring line only)
- strategies.strategy_result:StrategyResult.no_trade  src/strategies/strategy_result.py:176  `def no_trade(`  - Standard NO_TRADE sentinel — every strategy uses this instead of None.
TRIVIAL (omitted, <= 4 lines): OrchestratorResult.is_actionable, StrategyOrchestrator.strategy_ids

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.compute[28], ?.is_actionable[2], strategies.intent_builder.StrategyIntentBuilder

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


============================== PACKET A-0321 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0321 (tier A) - root strategies.strategy_registry:StrategyRegistry.save
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StrategyRegistry.save -> StrategyRegistry.load [i] -> StrategyRegistry._path_for -> StrategyRegistry.list_versions [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.strategy_registry:StrategyRegistry.save  (src/strategies/strategy_registry.py:38-46)
   38|     def save(self, package: StrategyPackage) -> Path:
   39|         """Persist a package snapshot. Overwrites an existing (name, version) file —
   40|         callers that want append-only history should bump `version`."""
   41|         self.dir.mkdir(parents=True, exist_ok=True)
   42|         path = self._path_for(package.name, package.version)
   43|         with open(path, "w", encoding="utf-8") as f:
   44|             json.dump(package.to_dict(), f, indent=2, default=str)
   45|             f.write("\n")
   46|         return path

### strategies.strategy_registry:StrategyRegistry.load  (src/strategies/strategy_registry.py:48-55)
   48|     def load(self, name: str, version: str) -> StrategyPackage:
   49|         path = self._path_for(name, version)
   50|         if not path.is_file():
   51|             raise StrategyNotFoundError(
   52|                 f"No strategy package at {path}. Known packages: {[p.stem for p in self.list_paths()]}"
   53|             )
   54|         with open(path, encoding="utf-8") as f:
   55|             return StrategyPackage.from_dict(json.load(f))

### strategies.strategy_registry:StrategyRegistry.list_versions  (src/strategies/strategy_registry.py:62-80)
   62|     def list_versions(self) -> list[dict]:
   63|         """Return [{"name", "version", "config_version", "config_hash"}] for every
   64|         saved package — the strategy-version <-> production-config-version/hash map
   65|         (§14.C 'Mapping: strategy version <-> production config version / hash')."""
   66|         out = []
   67|         for p in self.list_paths():
   68|             try:
   69|                 pkg = StrategyPackage.from_dict(json.loads(p.read_text(encoding="utf-8")))
   70|             except Exception:
   71|                 continue
   72|             out.append({
   73|                 "name":           pkg.name,
   74|                 "version":        pkg.version,
   75|                 "config_version": pkg.provenance.get("parent_config"),
   76|                 "config_hash":    pkg.provenance.get("config_hash"),
   77|                 "content_hash":   pkg.content_hash(),
   78|                 "path":           str(p),
   79|             })
   80|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- strategies.strategy_registry:StrategyRegistry.list_paths  src/strategies/strategy_registry.py:57  `def list_paths(self) -> list[Path]:`
TRIVIAL (omitted, <= 4 lines): StrategyRegistry._path_for

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.content_hash[2]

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


============================== PACKET A-0323 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0323 (tier A) - root strategies.strategy_result:StrategyResult.validate
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StrategyResult.validate -> StrategyResult.to_json [i] -> StrategyResult.to_dict -> StrategyResult.from_dict [i] -> StrategyResult.is_actionable [i] -> StrategyResult.__repr__ [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.strategy_result:StrategyResult.validate  (src/strategies/strategy_result.py:93-149)
   93|     def validate(self) -> bool:
   94|         """
   95|         Validates all fields. Raises ValueError on first violation.
   96| 
   97|         Returns True when valid (callers can use: assert result.validate()).
   98|         """
   99|         errors: list[str] = []
  100| 
  101|         if not (0.0 <= self.score <= 1.0):
  102|             errors.append(f"score={self.score!r} not in [0, 1]")
  103| 
  104|         if not (0.0 <= self.confidence <= 1.0):
  105|             errors.append(f"confidence={self.confidence!r} not in [0, 1]")
  106| 
  107|         if self.intent not in VALID_INTENTS:
  108|             errors.append(f"intent={self.intent!r} not in {sorted(VALID_INTENTS)}")
  109| 
  110|         if self.signal not in VALID_SIGNALS:
  111|             errors.append(f"signal={self.signal!r} not in {sorted(VALID_SIGNALS)}")
  112| 
  113|         if self.regime not in VALID_REGIMES:
  114|             errors.append(f"regime={self.regime!r} not in {sorted(VALID_REGIMES)}")
  115| 
  116|         if self.strategy_id not in VALID_STRATEGY_IDS:
  117|             errors.append(
  118|                 f"strategy_id={self.strategy_id!r} not in {sorted(VALID_STRATEGY_IDS)}"
  119|             )
  120| 
  121|         if self.signal == "BUY" and self.entry > 0.0:
  122|             if not (self.sl < self.entry < self.tp):
  123|                 errors.append(
  124|                     f"BUY geometry violated: sl={self.sl} < entry={self.entry} < tp={self.tp}"
  125|                 )
  126| 
  127|         if self.signal == "SELL" and self.entry > 0.0:
  128|             if not (self.tp < self.entry < self.sl):
  129|                 errors.append(
  130|                     f"SELL geometry violated: tp={self.tp} < entry={self.entry} < sl={self.sl}"
  131|                 )
  132| 
  133|         if self.sl_inr > _MAX_SL_INR:
  134|             errors.append(
  135|                 f"sl_inr={self.sl_inr:.2f} exceeds max allowed INR {_MAX_SL_INR:.0f}"
  136|             )
  137| 
  138|         if self.roi_min > self.roi_max:
  139|             errors.append(
  140|                 f"roi_min={self.roi_min} > roi_max={self.roi_max}"
  141|             )
  142| 
  143|         if errors:
  144|             raise ValueError(
  145|                 f"StrategyResult validation failed [{self.strategy_id}]:\n"
  146|                 + "\n".join(f"  • {e}" for e in errors)
  147|             )
  148| 
  149|         return True

### strategies.strategy_result:StrategyResult.to_dict  (src/strategies/strategy_result.py:153-164)
  153|     def to_dict(self) -> Dict[str, Any]:
  154|         """Returns a plain dict safe for JSON serialisation and LLMLogger.
  155| 
  156|         Phase-B fields (intent_obj, capabilities) are excluded:
  157|         - intent_obj contains a lazy Callable (_evidence_factory) — use
  158|           result.intent_obj.to_dict() explicitly when serialising intents.
  159|         - capabilities is a frozenset — internal-use only, not JSON-safe.
  160|         """
  161|         d = asdict(self)
  162|         d.pop("intent_obj", None)
  163|         d.pop("capabilities", None)
  164|         return d

### strategies.strategy_result:StrategyResult.__repr__  (src/strategies/strategy_result.py:206-211)
  206|     def __repr__(self) -> str:
  207|         return (
  208|             f"StrategyResult({self.strategy_id} | {self.signal} | "
  209|             f"{self.pair} {self.timeframe} | conf={self.confidence:.2f} "
  210|             f"| sl_inr=INR{self.sl_inr:.0f})"
  211|         )
TRIVIAL (omitted, <= 4 lines): StrategyResult.to_json, StrategyResult.from_dict, StrategyResult.is_actionable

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


============================== PACKET A-0053 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0053 (tier A) - root features.crt_state_resolver:CRTStateResolver.resolve_batch
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_retrace_extension -> CRTStateResolver._tick_shadow_ttl [i] -> CRTStateResolver._resolve_from_features [i] -> CRTStateResolver._retest_entry_allowed -> CRTStateResolver._atr_abs -> CRTStateResolver._check_expired -> CRTStateResolver._check_resolution -> CRTStateResolver._find_state_def
- Called from: config_layer.crt_transition_ops:evaluate_setup_reset, features.crt_state_resolver:CRTStateResolver._displacement_entry_allowed, features.crt_state_resolver:CRTStateResolver._expansion_entry_allowed, features.crt_state_resolver:CRTStateResolver._setup_reset_hit, features.crt_state_resolver:CRTStateResolver._sticky_age_expired
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### config_layer.reset_geometry:evaluate_retrace_extension  (src/config_layer/reset_geometry.py:25-63)
   25| def evaluate_retrace_extension(
   26|     *,
   27|     direction: int,
   28|     close: float,
   29|     disp_open: Optional[float],
   30|     disp_close: Optional[float],
   31|     sweep_price: Optional[float],
   32|     retrace_reset_pct: float,
   33|     extension_reset_fib: float,
   34| ) -> tuple[bool, str]:
   35|     """Return ``(reset, reason)``. ``direction``: +1 LONG, -1 SHORT, 0 NONE.
   36| 
   37|     ``disp_open``/``disp_close`` None = no displacement candle (both rules skipped);
   38|     ``sweep_price`` None = no sweep (extension skipped).
   39|     """
   40|     if disp_open is None or disp_close is None:
   41|         return False, ""
   42| 
   43|     move = abs(disp_close - disp_open)
   44|     retrace = 0.0
   45|     if move > 0 and direction > 0 and close < disp_close:
   46|         retrace = (disp_close - close) / move
   47|     elif move > 0 and direction < 0 and close > disp_close:
   48|         retrace = (close - disp_close) / move
   49|     if retrace >= retrace_reset_pct:
   50|         return True, f"50% retrace hit (retrace={retrace:.3f})"
   51| 
   52|     if sweep_price is not None:
   53|         extension_size = abs(disp_close - sweep_price) * extension_reset_fib
   54|         if direction > 0:
   55|             ext_level = sweep_price + extension_size
   56|             if close >= ext_level:
   57|                 return True, f"1.618 extension hit @ {ext_level:.5f}"
   58|         else:
   59|             ext_level = sweep_price - extension_size
   60|             if close <= ext_level:
   61|                 return True, f"1.618 extension hit @ {ext_level:.5f}"
   62| 
   63|     return False, ""

### features.crt_state_resolver:CRTStateResolver._tick_shadow_ttl  (src/features/crt_state_resolver.py:1319-1340)
 1319|     def _tick_shadow_ttl(self) -> None:
 1320|         """Decrement pending-displacement TTL; expire when exhausted.
 1321| 
 1322|         Engine skips the creating bar (pending_displacement_created_idx) so a
 1323|         configured TTL of N yields N usable bars after HTF fall-through.
 1324|         """
 1325|         if not self._memory.pending_displacement_active:
 1326|             return
 1327|         if self._memory.candle_index == self._memory.pending_displacement_created_idx:
 1328|             return
 1329|         if self._memory.pending_displacement_ttl > 0:
 1330|             self._memory.pending_displacement_ttl -= 1
 1331|             if self._memory.pending_displacement_ttl <= 0:
 1332|                 self._memory.pending_displacement_active = False
 1333|                 self._memory.pending_displacement_formed_idx = -1
 1334|                 self._memory.pending_displacement_dir = "NONE"
 1335|                 self._memory.pending_displacement_range = 0.0
 1336|                 self._memory.pending_displacement_created_idx = -1
 1337|                 self._memory.pending_sweep_candle_index = -1
 1338|                 self._memory.pending_sweep_price = None
 1339|                 self._memory.pending_displacement_open = None
 1340|                 self._memory.pending_displacement_close = None

### features.crt_state_resolver:CRTStateResolver._resolve_from_features  (src/features/crt_state_resolver.py:1641-1831)
 1641|     def _resolve_from_features(
 1642|         self,
 1643|         feature_states: dict[str, str],
 1644|         timestamp: Optional[Any] = None,
 1645|         raw_features: Optional[Mapping[str, float]] = None,
 1646|     ) -> str:
 1647|         """Evaluate feature states against CRT state predicates.
 1648| 
 1649|         First-match order: most specific states evaluated first.
 1650|         Memory-only states (EXPIRED, RESOLUTION) are resolved from current
 1651|         memory when their conditions are met.
 1652|         Continuous thresholds (body_ratio, retest_depth) further gate
 1653|         DISPLACEMENT / RETEST / EXECUTION when raw values are present.
 1654|         """
 1655|         raw = dict(raw_features or {})
 1656| 
 1657|         # Check memory-only states first (these check current memory, not features)
 1658|         if self._memory.current_state == "EXPANSION":
 1659|             # STORY-83.11a: the engine's own strict geometry, reused (config_layer.retest_geometry).
 1660|             # Checked BEFORE the TTL expiry, the engine's order ("RC-Closure: RETEST has
 1661|             # priority=4 > EXPIRED priority=3", crt_engine_v2 EXPANSION branch).
 1662|             if self._retest_entry_allowed(raw):
 1663|                 self._last_funnel_site = "expansion_retest_geometry"
 1664|                 return "RETEST"
 1665|             if self._check_expired(timestamp):
 1666|                 self._last_funnel_site = "ttl_expiry"
 1667|                 return "EXPIRED"
 1668|             # B1f: continuous mid-dwell hold. Engine stays in EXPANSION until
 1669|             # try_expansion_to_retest (strict geometry — now reused above, STORY-83.11a) or
 1670|             # TTL/RESET — NOT until pipeline retest_flag (fires on a large fraction of bars and
 1671|             # was promoting EXP→RETEST→RANGE mid-episode, opening ~2k FN holes).
 1672|             self._last_funnel_site = "expansion_dwell_hold"
 1673|             return "EXPANSION"
 1674| 
 1675|         if self._memory.current_state == "EXECUTION":
 1676|             if self._check_resolution(feature_states):
 1677|                 self._last_funnel_site = "execution_resolution"
 1678|                 return "RESOLUTION"
 1679|             # Cap EXECUTION dwell at soft_conf_max_candles (trade lifecycle
 1680|             # is not fully modelled; avoid multi-thousand-bar EXECUTION).
 1681|             if self._sticky_age_expired("EXECUTION"):
 1682|                 self._last_funnel_site = "execution_age_resolution"
 1683|                 return "RESOLUTION"
 1684| 
 1685|         # SWEEP age expiry → RANGE (engine: max_sweep_age during SWEEP handling)
 1686|         if self._memory.current_state == "SWEEP" and self._sticky_age_expired("SWEEP"):
 1687|             self._last_funnel_site = "sweep_age_expiry"
 1688|             return "RANGE"
 1689| 
 1690|         # ── B1d: shadow + HTF-range SWEEP founding (engine RANGE/SHADOW branches)
 1691|         #
 1692|         # Engine:
 1693|         #   RANGE + pending + matching sweep → SHADOW_PENDING (same bar)
 1694|         #   next bar SHADOW_PENDING → try_shadow_pending_to_expansion (→ EXP)
 1695|         # Do NOT auto-SHADOW on pending alone (pre-B1d bug), and do NOT re-found
 1696|         # SWEEP from SHADOW_PENDING (that stole ~42/60 engine EXP entries).
 1697|         cur = self._memory.current_state
 1698|         sweep_sig = (
 1699|             self._detect_htf_range_sweep(raw)
 1700|             if self._sweep_geometry == "htf_range"
 1701|             else 0
 1702|         )
 1703| 
 1704|         if self.record_resolver_evidence and self.last_resolver_evidence is not None:
 1705|             # RC-003: the founding signal, filled in only once this branch is
 1706|             # reached. Under pipeline_swing it stays None -- absent, not zero.
 1707|             self.last_resolver_evidence["sweep_sig"] = int(sweep_sig)
 1708| 
 1709|         if cur == "SHADOW_PENDING":
 1710|             if self._memory.pending_displacement_active:
 1711|                 # Engine SHADOW branch: collapse to EXPANSION (strength skipped)
 1712|                 self._last_funnel_site = "shadow_collapse_expansion"
 1713|                 return "EXPANSION"
 1714|             # SHADOW_LEAK equivalent
 1715|             self._last_funnel_site = "shadow_leak_range"
 1716|             return "RANGE"
 1717| 
 1718|         if (
 1719|             self._sweep_geometry == "htf_range"
 1720|             and cur == "RANGE"
 1721|             and sweep_sig != 0
 1722|             and self._sweep_entry_allowed(raw)
 1723|         ):
 1724|             if self._memory.pending_displacement_active and self._shadow_dir_matches(
 1725|                 sweep_sig
 1726|             ):
 1727|                 self._last_funnel_site = "htf_founding_shadow"
 1728|                 return "SHADOW_PENDING"
 1729|             # SP-001 geometry founding: this is the branch that bypasses the SWEEP
 1730|             # `when:` block entirely (market_crt_states.yaml SWEEP notes declare it).
 1731|             self._last_funnel_site = "htf_founding_sweep"
 1732|             return "SWEEP"
 1733| 
 1734|         # ── B1c/B1g/B1h: continuous-only funnel (engine StateMachine, not pipeline flags)
 1735|         # B1g: do NOT promote SWEEP→EXPANSION on pending alone. Engine shadow
 1736|         # collapse is SHADOW_PENDING→EXP only; SWEEP+stale-pending was creating
 1737|         # ~400-bar FP EXP over-holds while engine was still SWEEP/RANGE.
 1738|         # B1h: continuous DISPLACEMENT→EXPANSION is OFF by default
 1739|         # (thresholds.continuous_disp_to_expansion=false). Residual 128 FP were
 1740|         # all 1-bar DISP dwells that met ATR-extension but engine RESET→RANGE
 1741|         # without ever taking EXP; research EXP entry is inject-owned
 1742|         # (DISPLACEMENT>EXPANSION / SWEEP>EXPANSION) + SHADOW collapse above.
 1743|         if cur == "SWEEP":
 1744|             if self._displacement_entry_allowed(raw):
 1745|                 self._last_funnel_site = "funnel_displacement"
 1746|                 return "DISPLACEMENT"
 1747|         thr = self._config.get("thresholds", {})
 1748|         # EPIC-84 FLAGGED, NOT FIXED: continuous_disp_to_expansion IS declared
 1749|         # in configs/formulas/market_crt_states.yaml (`true` since 2026-10-16, USER;
 1750|         # was `false`) — this is the flag F-069 (VALIDATED/Certain,
 1751|         # docs/current-findings.md) documents as a construction difference.
 1752|         # The soft .get() read is left as it was; the gate behind it is now the
 1753|         # engine's own rule (config_layer.expansion_geometry).
 1754|         if (
 1755|             cur == "DISPLACEMENT"
 1756|             and bool(thr.get("continuous_disp_to_expansion", False))
 1757|             and self._expansion_entry_allowed(raw)
 1758|         ):
 1759|             self._last_funnel_site = "funnel_expansion"
 1760|             return "EXPANSION"
 1761| 
 1762|         # Evaluate config-defined states in order (with funnel-entry override)
 1763|         matched: list[str] = []
 1764|         for state_def in self._config["states"]:
 1765|             name = state_def["name"]
 1766|             when = state_def.get("when", {})
 1767|             requires_memory = state_def.get("requires_memory", False)
 1768| 
 1769|             # Skip memory-only states if we're evaluating from features alone
 1770|             # (they require the _apply_transition_validity pass)
 1771|             if requires_memory and not when:
 1772|                 continue
 1773| 
 1774|             # B1/B1c: under htf_range, founding SWEEP + funnel promotions are
 1775|             # continuous-gate owned above. Skip pipeline when-block re-entry for
 1776|             # SWEEP/DISPLACEMENT/EXPANSION when not already dwelling there
 1777|             # (sticky dwell uses the sticky-hold path below).
 1778|             if self._sweep_geometry == "htf_range":
 1779|                 if name == "SWEEP" and cur != "SWEEP":
 1780|                     continue
 1781|                 if name == "DISPLACEMENT" and cur != "DISPLACEMENT":
 1782|                     continue
 1783|                 if name == "EXPANSION" and cur != "EXPANSION":
 1784|                     continue
 1785| 
 1786|             # Check discrete predicates
 1787|             if not self._predicates_match(when, feature_states):
 1788|                 continue
 1789| 
 1790|             # Continuous threshold gates (engine-grade filters)
 1791|             if not self._continuous_gates_pass(name, raw):
 1792|                 continue
 1793| 
 1794|             matched.append(name)
 1795| 
 1796|         if matched:
 1797|             # Funnel-entry rule: from RANGE, a bar that matches both SWEEP and
 1798|             # DISPLACEMENT must enter SWEEP first (engine: sweep event then
 1799|             # subsequent-bar displacement). Config first-match would otherwise
 1800|             # skip SWEEP because DISPLACEMENT is listed earlier.
 1801|             if (
 1802|                 self._memory.current_state in ("RANGE", "SHADOW_PENDING")
 1803|                 and "SWEEP" in matched
 1804|             ):
 1805|                 self._last_funnel_site = "funnel_entry_sweep_override"
 1806|                 return "SWEEP"
 1807|             # Passive RANGE predicate match must NOT kill sticky dwell mid-window.
 1808|             # Narrative termination is owned by lifecycle RESET (HTF/gap) and
 1809|             # sticky age expiry — not by the ground-state when-block.
 1810|             if (
 1811|                 matched[0] == "RANGE"
 1812|                 and self._memory.current_state in self._STICKY_STATES
 1813|                 and not self._sticky_age_expired(self._memory.current_state)
 1814|             ):
 1815|                 self._last_funnel_site = "sticky_protects_range_match"
 1816|                 return self._memory.current_state
 1817|             self._last_funnel_site = "predicate_match"
 1818|             return matched[0]
 1819| 
 1820|         # Sticky hold: if no new predicate matched, keep dwelling in the
 1821|         # current sticky state so multi-bar engine dwell is approximated.
 1822|         # Age expiry is enforced in _apply_transition_validity (entry indices
 1823|         # set only on transition — see _update_memory).
 1824|         if self._memory.current_state in self._STICKY_STATES:
 1825|             self._last_funnel_site = "sticky_hold_no_match"
 1826|             return self._memory.current_state
 1827| 
 1828|         # Predicate exhaustion -> ground state. Deliberately NOT the same site as
 1829|         # `sweep_age_expiry` above: same output "RANGE", opposite reasons.
 1830|         self._last_funnel_site = "ground_state_fallthrough"
 1831|         return "RANGE"

### features.crt_state_resolver:CRTStateResolver._retest_entry_allowed  (src/features/crt_state_resolver.py:2153-2192)
 2153|     def _retest_entry_allowed(self, raw: Mapping[str, float]) -> bool:
 2154|         """EXPANSION -> RETEST by the engine's OWN rule (STORY-83.11a).
 2155| 
 2156|         Calls ``config_layer.retest_geometry.evaluate_retest_geometry``, the function
 2157|         ``StateMachine.try_expansion_to_retest`` itself calls, so there is one rule, not two.
 2158|         Inputs come from resolver memory (the frozen range, the displacement direction and
 2159|         range) and this bar (close, atr). Fail-closed when any is missing: no range, unknown
 2160|         direction, no close, no ATR -> not a retest. Differences from the engine that remain
 2161|         and are declared, not hidden: ATR is the vector's ``atr`` (x close) rather than the
 2162|         engine's own ``atr_abs``; and on a shadow-resume EXPANSION the displacement range is
 2163|         unknown (memory was reset), so the [PATCH 7] strength check is skipped.
 2164|         """
 2165|         from config_layer.retest_geometry import evaluate_retest_geometry
 2166| 
 2167|         mem = self._memory
 2168|         if not mem.range_ready:
 2169|             return False
 2170|         direction = mem.displacement_direction
 2171|         if direction == 0:
 2172|             return False
 2173|         close = raw.get("close")
 2174|         if close is None:
 2175|             return False
 2176|         atr_abs = self._atr_abs(raw)
 2177|         if atr_abs is None:
 2178|             return False
 2179|         thr = self._config.get("thresholds", {})
 2180|         disp_range = mem.displacement_candle_range if mem.displacement_candle_range > 0 else None
 2181|         geo = evaluate_retest_geometry(
 2182|             is_long=(direction > 0),
 2183|             close=float(close), h_ref=mem.range_h_ref, l_ref=mem.range_l_ref,
 2184|             atr=atr_abs,
 2185|             displacement_range=disp_range,
 2186|             displacement_atr=atr_abs,
 2187|             retest_depth_max=float(thr["retest_depth_max"]),
 2188|             retest_atr_depth_fraction=float(thr["retest_atr_depth_fraction"]),
 2189|             retest_min_depth_atr_fraction=float(thr["retest_min_depth_atr_fraction"]),
 2190|             max_displacement_strength=float(thr["max_displacement_strength"]),
 2191|         )
 2192|         return geo.passed

### features.crt_state_resolver:CRTStateResolver._atr_abs  (src/features/crt_state_resolver.py:2131-2151)
 2131|     def _atr_abs(self, raw: Mapping[str, float]) -> Optional[float]:
 2132|         """Resolve absolute ATR from the feature vector.
 2133| 
 2134|         Canonical ``atr`` is typically relative (atr/close). Engine gates use
 2135|         atr_abs in price units. When ``expansion_atr_is_relative`` is true
 2136|         (default), multiply by close.
 2137|         """
 2138|         atr = raw.get("atr")
 2139|         if atr is None:
 2140|             return None
 2141|         thr = self._config.get("thresholds", {})
 2142|         # EPIC-84 FLAGGED, NOT FIXED: same reasoning as
 2143|         # continuous_disp_to_expansion above — expansion_atr_is_relative IS
 2144|         # declared in configs/formulas/market_crt_states.yaml (currently
 2145|         # `true`, matching this default); left unchanged given F-069's
 2146|         # documented sensitivity of this exact threshold cluster.
 2147|         relative = bool(thr.get("expansion_atr_is_relative", True))
 2148|         close = raw.get("close")
 2149|         if relative and close is not None and close > 0:
 2150|             return float(atr) * float(close)
 2151|         return float(atr)

### features.crt_state_resolver:CRTStateResolver._check_expired  (src/features/crt_state_resolver.py:2423-2449)
 2423|     def _check_expired(self, timestamp: Optional[Any] = None) -> bool:
 2424|         """Check if the EXPANSION TTL has been exceeded.
 2425| 
 2426|         Returns True if the expansion has been active for too many candles
 2427|         or too many hours.
 2428|         """
 2429|         thresholds = self._config.get("thresholds", {})
 2430|         max_candles = thresholds["max_expansion_age_candles"]
 2431|         max_hours = thresholds["max_expansion_age_hours"]
 2432| 
 2433|         # Check candle-based TTL
 2434|         if max_candles > 0:
 2435|             age = self._memory.candle_index - self._memory.expansion_entry_index
 2436|             if age >= max_candles:
 2437|                 return True
 2438| 
 2439|         # Check hour-based TTL (if timestamp available)
 2440|         if max_hours > 0 and timestamp is not None and self._memory.expansion_entry_ts is not None:
 2441|             try:
 2442|                 delta = timestamp - self._memory.expansion_entry_ts
 2443|                 hours = delta.total_seconds() / 3600
 2444|                 if hours >= max_hours:
 2445|                     return True
 2446|             except (TypeError, AttributeError):
 2447|                 pass  # cannot compute — skip hour check
 2448| 
 2449|         return False

### features.crt_state_resolver:CRTStateResolver._check_resolution  (src/features/crt_state_resolver.py:2451-2460)
 2451|     def _check_resolution(self, feature_states: dict[str, str]) -> bool:
 2452|         """Check if a trade should resolve.
 2453| 
 2454|         For feature-only resolution, we consider the trade resolved when
 2455|         the engine would reset to RANGE (no sweep, no displacement, etc.).
 2456|         This is a heuristic — actual resolution requires trade PnL tracking.
 2457|         """
 2458|         # If the bar is in RANGE and we had a trade active → resolved
 2459|         range_conditions = self._find_state_def("RANGE").get("when", {})
 2460|         return self._predicates_match(range_conditions, feature_states)

### features.crt_state_resolver:CRTStateResolver._find_state_def  (src/features/crt_state_resolver.py:2462-2467)
 2462|     def _find_state_def(self, name: str) -> dict:
 2463|         """Find a state definition by name."""
 2464|         for sd in self._config["states"]:
 2465|             if sd["name"] == name:
 2466|                 return sd
 2467|         return {}
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:CRTStateResolver._sticky_age_expired  src/features/crt_state_resolver.py:2268  `def _sticky_age_expired(self, state: str) -> bool:`  - Return True if the sticky state's age window has been exceeded.
- features.crt_state_resolver:CRTStateResolver._detect_htf_range_sweep  src/features/crt_state_resolver.py:1974  `def _detect_htf_range_sweep(self, raw: Mapping[str, float]) -> int:`  - Engine RangeDetector.detect_sweep geometry.
- features.crt_state_resolver:CRTStateResolver._sweep_entry_allowed  src/features/crt_state_resolver.py:1880  `def _sweep_entry_allowed(self, raw: Mapping[str, float]) -> bool:`  - Engine-grade SWEEP entry funnel (try_range_to_sweep).
- features.crt_state_resolver:CRTStateResolver._shadow_dir_matches  src/features/crt_state_resolver.py:1998  `def _shadow_dir_matches(self, sweep_sig: int) -> bool:`  - Engine: confirming sweep.direction == pending_displacement_dir.
- features.crt_state_resolver:CRTStateResolver._displacement_entry_allowed  src/features/crt_state_resolver.py:2008  `def _displacement_entry_allowed(self, raw: Mapping[str, float]) -> bool:`  - Engine-grade DISPLACEMENT entry (try_sweep_to_displacement).
- features.crt_state_resolver:CRTStateResolver._expansion_entry_allowed  src/features/crt_state_resolver.py:2082  `def _expansion_entry_allowed(self, raw: Mapping[str, float]) -> bool:`  - Engine-grade EXPANSION entry (try_displacement_to_expansion + shadow).
- features.crt_state_resolver:CRTStateResolver._predicates_match  src/features/crt_state_resolver.py:2194  `def _predicates_match(`  - Check if all predicates in ``when`` match.
- features.crt_state_resolver:CRTStateResolver._continuous_gates_pass  src/features/crt_state_resolver.py:1833  `def _continuous_gates_pass(self, state_name: str, raw: Mapping[str, float]) -> bool:`  - Apply continuous thresholds from config for selected states.
- config_layer.retest_geometry:evaluate_retest_geometry  src/config_layer/retest_geometry.py:49  `def evaluate_retest_geometry(`  - Evaluate the EXPANSION->RETEST geometry. Checks run in the engine's order.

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


============================== PACKET A-0137 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0137 (tier A) - root features.bar_feature_frame:BarFeatureFrame.from_csv
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BarFeatureFrame.from_csv -> BarFeatureFrame.from_ohlcv_df [i] -> BarFeatureFrame.from_candles [i] -> BarFeatureFrame.from_enriched
- Called from: identity.certify:run_certification, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features, research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels, research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars, runtime.live_rail_feeder:LiveRailFeeder._ensure_features

CODE (only these functions are under review; STUBS are context only)
### features.bar_feature_frame:BarFeatureFrame.from_csv  (src/features/bar_feature_frame.py:45-63)
   45|     def from_csv(cls, csv_path: str) -> "BarFeatureFrame":
   46|         """Build the frame from an OHLCV CSV exactly as BacktestRunner does (same header
   47|         normalisation, same date+time merge, same schema check, same FeaturePipeline)."""
   48|         import pandas as pd
   49| 
   50|         from data_ingestion.ohlcv_schema import require_ohlcv_columns
   51|         from features.feature_pipeline import FeaturePipeline
   52| 
   53|         from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   54|         raw_df = _corpus_load(csv_path, sequence_check=False).frame()
   55|         raw_df.columns = [c.strip().lower() for c in raw_df.columns]
   56|         if "timestamp" not in raw_df.columns:
   57|             if "date" in raw_df.columns and "time" in raw_df.columns:
   58|                 raw_df["timestamp"] = raw_df["date"].astype(str) + " " + raw_df["time"].astype(str)
   59|             elif "date" in raw_df.columns:
   60|                 raw_df["timestamp"] = raw_df["date"]
   61|         require_ohlcv_columns(raw_df.columns, source=f"BarFeatureFrame {csv_path}")
   62|         enriched_df, vectors = FeaturePipeline(raw_df).run()
   63|         return cls.from_enriched(enriched_df, vectors)

### features.bar_feature_frame:BarFeatureFrame.from_ohlcv_df  (src/features/bar_feature_frame.py:66-77)
   66|     def from_ohlcv_df(cls, df) -> "BarFeatureFrame":
   67|         """Build the frame from an OHLCV DataFrame the caller already loaded (columns
   68|         timestamp/open/high/low/close/volume, any case). Same FeaturePipeline as every path."""
   69|         import pandas as pd
   70| 
   71|         from features.feature_pipeline import FeaturePipeline
   72| 
   73|         raw = df.copy()
   74|         raw.columns = [str(c).strip().lower() for c in raw.columns]
   75|         raw["timestamp"] = pd.to_datetime(raw["timestamp"]).dt.strftime(_TS_FMT)
   76|         enriched_df, vectors = FeaturePipeline(raw).run()
   77|         return cls.from_enriched(enriched_df, vectors)

### features.bar_feature_frame:BarFeatureFrame.from_candles  (src/features/bar_feature_frame.py:80-95)
   80|     def from_candles(cls, candles) -> "BarFeatureFrame":
   81|         """Build the frame from the SAME candle sequence a caller feeds the engine (scripts that
   82|         hold a candle list rather than a CSV path). Same FeaturePipeline as every other path."""
   83|         import pandas as pd
   84| 
   85|         from features.feature_pipeline import FeaturePipeline
   86| 
   87|         rows = [
   88|             {"timestamp": c.timestamp.strftime(_TS_FMT), "open": c.open, "high": c.high,
   89|              "low": c.low, "close": c.close, "volume": c.volume}
   90|             for c in candles
   91|         ]
   92|         if not rows:
   93|             raise ValueError("BarFeatureFrame.from_candles needs at least one candle")
   94|         enriched_df, vectors = FeaturePipeline(pd.DataFrame(rows)).run()
   95|         return cls.from_enriched(enriched_df, vectors)

### features.bar_feature_frame:BarFeatureFrame.from_enriched  (src/features/bar_feature_frame.py:37-42)
   37|     def from_enriched(cls, enriched_df, feature_vectors) -> "BarFeatureFrame":
   38|         """From FeaturePipeline.run()'s (enriched_df, feature_vectors) pair."""
   39|         import pandas as pd
   40| 
   41|         ts = pd.to_datetime(enriched_df["timestamp"])
   42|         return cls(feature_vectors, {t.strftime(_TS_FMT): i for i, t in enumerate(ts)})
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], cls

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


============================== PACKET A-0138 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0138 (tier A) - root features.broker_clock:mt5_server_to_utc
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): mt5_server_to_utc -> mt5_server_offset_hours -> _ny_is_dst_on_date -> mt5_server_to_utc_scalar [i]
- Called from: data_ingestion.clock_detector:_t1_seasonal_step, data_ingestion.clock_detector:_t4_ny_vs_eu
KNOWN (already recorded - do NOT re-report these):
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess

CODE (only these functions are under review; STUBS are context only)
### features.broker_clock:mt5_server_to_utc  (src/features/broker_clock.py:88-97)
   88| def mt5_server_to_utc(broker_timestamps: pd.Series) -> pd.Series:
   89|     """Convert a Series of MT5 broker-server-time timestamps (tz-naive) to true UTC
   90|     (tz-naive, UTC wall-clock values -- callers that need it explicit can localize after).
   91| 
   92|     Does NOT mutate its input. Callers must keep the raw broker `timestamp` column around
   93|     separately for OHLCV identity/hash purposes -- this function is for deriving session/
   94|     hour-of-day semantics only, never for re-labeling the corpus's own timestamp column.
   95|     """
   96|     offsets_h = mt5_server_offset_hours(broker_timestamps)
   97|     return broker_timestamps - pd.to_timedelta(offsets_h, unit="h")

### features.broker_clock:mt5_server_offset_hours  (src/features/broker_clock.py:75-85)
   75| def mt5_server_offset_hours(broker_timestamps: pd.Series) -> pd.Series:
   76|     """Per-row hours to SUBTRACT from an MT5 broker-server timestamp to reach true UTC.
   77| 
   78|     3 when New York observes EDT (summer) -- broker runs EEST (UTC+3).
   79|     2 when New York observes EST (winter) -- broker runs EET  (UTC+2).
   80|     """
   81|     dates = broker_timestamps.dt.date
   82|     unique_dates = pd.Index(dates.unique())
   83|     dst_by_date = {d: _ny_is_dst_on_date(d) for d in unique_dates}
   84|     is_dst = dates.map(dst_by_date)
   85|     return is_dst.map({True: 3, False: 2}).astype(np.int8)

### features.broker_clock:_ny_is_dst_on_date  (src/features/broker_clock.py:61-72)
   61| def _ny_is_dst_on_date(d) -> bool:
   62|     """Whether America/New_York observes DST at local noon on calendar date `d`.
   63| 
   64|     Noon is used (not midnight) so the query always lands well inside the day, never in the
   65|     2 AM local transition-ambiguous hour itself -- this is a date-level lookup, not an
   66|     instant-level one, and the daily-boundary invariant proven above confirms the broker's own
   67|     calendar date is a safe proxy for "which DST regime applies," except within the transition
   68|     weekend itself (already empirically verified to resolve correctly, see module docstring).
   69|     """
   70|     probe = datetime(d.year, d.month, d.day, 12, 0, tzinfo=_NY)
   71|     dst = probe.dst()
   72|     return dst is not None and dst.total_seconds() != 0

### features.broker_clock:mt5_server_to_utc_scalar  (src/features/broker_clock.py:100-109)
  100| def mt5_server_to_utc_scalar(ts: datetime) -> datetime:
  101|     """Scalar counterpart to mt5_server_to_utc — one candle at a time (CRT engine's per-bar
  102|     session filter, which cannot use the vectorized Series path). Reuses `_ny_is_dst_on_date`
  103|     (already `lru_cache`d) so the DST rule has one source, not two.
  104| 
  105|     Same MT5-only scope caveat as the vectorized function: never call this on a genuinely-UTC
  106|     (Binance) timestamp — see the module docstring's SCOPE section.
  107|     """
  108|     offset_h = 3 if _ny_is_dst_on_date(ts.date()) else 2
  109|     return ts - timedelta(hours=offset_h)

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


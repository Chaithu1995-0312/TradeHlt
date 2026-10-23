
============================== PACKET A-0033 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0033 (tier A) - root runtime.live_engine_hook:HookedLiveEngine.process
- Intended behaviour (spec):
  [config_layer.execution_planner] (authority: CLAUDE.md 11 (Phase 4), F-072, F-108)
  - Derives entry/SL/TP/RR/TTL from accepted signals; intent-specific TP multipliers and TTLs come from config.
  - SL/TP distances need a PRICE-UNIT ATR: canonical `atr` is close-relative (FM-041), price-unit is atr*close (FM-074).
  - Intent labels include REVERSAL and CONTINUATION; UNKNOWN is a rejection (F-108).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _planner_require -> ExecutionPlannerV1_2._compute_entry [i] -> GateIntelligence.__init__ [i] -> GateIntelligence.decide [i] -> GateIntelligence._intent_score -> GateIntelligence._vol_score -> GateIntelligence._liquidity_score -> GateIntelligence._structure_score
- Called from: config_layer.execution_planner:ExecutionPlannerV1_2.plan, scripts.analysis.set2_consumer_scale_probe:measure
KNOWN (already recorded - do NOT re-report these):
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-108: The live-rail planner had no with-trend intent label — 32–41% of bars fell to UNKNOWN and were rejected; three tests had encoded the hole as
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang

CODE (only these functions are under review; STUBS are context only)
### config_layer.execution_planner:_planner_require  (src/config_layer/execution_planner.py:147-154)
  147| def _planner_require(config: dict, key: str) -> Any:
  148|     """Strict accessor — raises KeyError if key absent from execution_planner config."""
  149|     if key not in config:
  150|         raise KeyError(
  151|             f"Required config key '{key}' missing from execution_planner config. "
  152|             f"Add it to configs/production/v1_multi_2026_03.json under 'execution_planner'."
  153|         )
  154|     return config[key]

### config_layer.execution_planner:ExecutionPlannerV1_2._compute_entry  (src/config_layer/execution_planner.py:446-480)
  446|     def _compute_entry(
  447|         self,
  448|         intent: str,
  449|         features: dict[str, Any],
  450|         direction: int,
  451|     ) -> tuple[str, float, str]:
  452|         """
  453|         Returns (entry_type, entry_price, reason).
  454|         """
  455|         close = float(features["close"])
  456|         atr = float(features["atr"])
  457|         # F-072: `atr` (FM-041) is close-relative (atr_14_raw/close); every price-unit offset
  458|         # below needs the absolute form (FM-074, `atr_absolute` = atr_14_raw). No absolute-ATR
  459|         # key is in _REQUIRED_FEATURE_KEYS, so recover it the registered way: FM-074 == FM-041 * close.
  460|         atr_abs = atr * close
  461|         low = float(features["low"])
  462|         high = float(features["high"])
  463| 
  464|         if intent == "PULLBACK":
  465|             ema_fast = float(features["ema_fast"])
  466|             ema_slow = float(features["ema_slow"])
  467|             price = ema_fast if direction == 1 else ema_slow
  468|             label = "fast" if direction == 1 else "slow"
  469|             return "LIMIT", price, f"limit at EMA_{label} ({price:.5f})"
  470| 
  471|         if intent == "LIQ_SWEEP":
  472|             if direction == 1:
  473|                 price = low + 0.1 * atr_abs
  474|                 return "LIMIT", price, f"limit beyond sweep low wick ({price:.5f})"
  475|             else:
  476|                 price = high - 0.1 * atr_abs
  477|                 return "LIMIT", price, f"limit beyond sweep high wick ({price:.5f})"
  478| 
  479|         # BREAKOUT, REVERSAL, UNKNOWN → market at close
  480|         return "MARKET", close, f"market execution at close ({close:.5f})"

### core.gate_intelligence:GateIntelligence.__init__  (src/core/gate_intelligence.py:139-152)
  139|     def __init__(self, config: dict[str, Any] | None = None) -> None:
  140|         m: dict[str, Any] = {**self._CONFIG_DEFAULTS}
  141|         if isinstance(config, dict):
  142|             m.update(config)
  143|         self._w_intent    = float(m["gate_weight_intent"])
  144|         self._w_vol       = float(m["gate_weight_vol"])
  145|         self._w_liquidity = float(m["gate_weight_liquidity"])
  146|         self._w_structure = float(m["gate_weight_structure"])
  147|         self._threshold   = float(m["gate_approval_threshold"])
  148|         self._vol_atr_basis = str(m.get("gate_vol_atr_basis", "legacy_relative"))
  149|         if self._vol_atr_basis not in self.VOL_ATR_BASES:
  150|             raise ValueError(
  151|                 f"gate_vol_atr_basis must be one of {self.VOL_ATR_BASES}, got {self._vol_atr_basis!r}"
  152|             )

### core.gate_intelligence:GateIntelligence.decide  (src/core/gate_intelligence.py:156-220)
  156|     def decide(
  157|         self,
  158|         features: dict[str, Any],
  159|         intent: str,
  160|         direction: int,
  161|     ) -> dict[str, Any]:
  162|         """
  163|         Evaluate the signal and return approve/reject with component breakdown.
  164| 
  165|         Parameters
  166|         ----------
  167|         features  : canonical feature dict (same dict passed to ExecutionPlannerV1_2)
  168|         intent    : one of BREAKOUT / PULLBACK / LIQ_SWEEP / REVERSAL / UNKNOWN
  169|         direction : 1 (long) or -1 (short)
  170| 
  171|         Returns
  172|         -------
  173|         {
  174|           "approved":    bool,
  175|           "final_score": float,          # weighted sum in [0.0, 1.0]
  176|           "components": {
  177|               "intent_score":    float,
  178|               "vol_score":       float,
  179|               "liquidity_score": float,
  180|               "structure_score": float,
  181|           },
  182|           "reason": str,
  183|         }
  184|         """
  185|         s_i = self._intent_score(features, intent)
  186|         s_v = self._vol_score(features)
  187|         s_l = self._liquidity_score(features, direction)
  188|         s_s = self._structure_score(features, direction)
  189| 
  190|         final = min(1.0, max(0.0,
  191|             self._w_intent    * s_i
  192|             + self._w_vol       * s_v
  193|             + self._w_liquidity * s_l
  194|             + self._w_structure * s_s
  195|         ))
  196| 
  197|         approved = final >= self._threshold
  198| 
  199|         if approved:
  200|             reason = (
  201|                 f"approved: score={final:.4f} >= threshold={self._threshold}"
  202|             )
  203|         else:
  204|             reason = (
  205|                 f"rejected: score={final:.4f} < threshold={self._threshold} "
  206|                 f"[intent={s_i:.3f} vol={s_v:.3f} "
  207|                 f"liq={s_l:.3f} struct={s_s:.3f}]"
  208|             )
  209| 
  210|         return {
  211|             "approved":    approved,
  212|             "final_score": round(final, 6),
  213|             "components": {
  214|                 "intent_score":    round(s_i, 6),
  215|                 "vol_score":       round(s_v, 6),
  216|                 "liquidity_score": round(s_l, 6),
  217|                 "structure_score": round(s_s, 6),
  218|             },
  219|             "reason": reason,
  220|         }

### core.gate_intelligence:GateIntelligence._intent_score  (src/core/gate_intelligence.py:224-260)
  224|     def _intent_score(self, features: dict[str, Any], intent: str) -> float:
  225|         """
  226|         How strongly do features confirm the declared intent?
  227| 
  228|         BREAKOUT  : body_ratio (candle conviction) + disp_strength (momentum)
  229|         PULLBACK  : retest_depth centred on 0.5 (triangular) × recency decay
  230|         LIQ_SWEEP : sweep_detected (0.5) + double_sweep bonus (0.5)
  231|         REVERSAL  : low momentum score (counter-trend, so invert |momentum|)
  232|         UNKNOWN   : always 0.0
  233|         """
  234|         body   = float(features.get("body_ratio",          0.0))
  235|         disp   = float(features.get("disp_strength",        0.0))
  236|         depth  = float(features.get("retest_depth",         0.0))
  237|         csr    = int(  features.get("candles_since_sweep", 99))
  238|         mom    = float(features.get("momentum_score",       0.0))
  239|         sweep  = bool( features.get("sweep_detected",       False))
  240|         dsweep = bool( features.get("double_sweep",         False))
  241| 
  242|         if intent == "BREAKOUT":
  243|             disp_component = min(1.0, max(0.0, disp / 3.0))
  244|             score = 0.5 * min(1.0, max(0.0, body)) + 0.5 * disp_component
  245|             return min(1.0, max(0.0, score))
  246| 
  247|         if intent == "PULLBACK":
  248|             # Triangular peak at depth=0.5, zero at 0 or 1
  249|             depth_score = min(1.0, max(0.0, 1.0 - abs(depth - 0.5) * 2.0))
  250|             recency     = min(1.0, max(0.0, 1.0 - csr / 10.0))
  251|             return min(1.0, max(0.0, 0.6 * depth_score + 0.4 * recency))
  252| 
  253|         if intent == "LIQ_SWEEP":
  254|             return min(1.0, max(0.0, 0.5 * float(sweep) + 0.5 * float(dsweep)))
  255| 
  256|         if intent == "REVERSAL":
  257|             # Strong reversal = low or opposite momentum
  258|             return min(1.0, max(0.0, 1.0 - min(1.0, abs(mom))))
  259| 
  260|         return 0.0  # UNKNOWN or unrecognised

### core.gate_intelligence:GateIntelligence._vol_score  (src/core/gate_intelligence.py:262-285)
  262|     def _vol_score(self, features: dict[str, Any]) -> float:
  263|         """
  264|         Bar range vs ATR quality.
  265| 
  266|         Tent function peaking at ratio=1.0 (bar range == ATR):
  267|             ratio <= 1.0 : score = ratio          (ramps 0→1)
  268|             ratio >  1.0 : score = 1 - (r-1)/2   (decays 1→0 at ratio=3)
  269|         Zero if atr <= 0 or bar range <= 0.
  270|         """
  271|         atr = float(features.get("atr", 0.0))
  272|         if atr <= 0:
  273|             return 0.0
  274|         atr_denom = atr  # distinct local: `atr` is the registered close-relative FM-041 name
  275|         if self._vol_atr_basis == "absolute":
  276|             close = float(features.get("close", 0.0))
  277|             if close <= 0:
  278|                 return 0.0
  279|             atr_denom = atr * close  # FM-074 atr_absolute (F-109)
  280|         bar_range = float(features.get("high", 0.0)) - float(features.get("low", 0.0))
  281|         if bar_range <= 0:
  282|             return 0.0
  283|         r = bar_range / atr_denom
  284|         score = r if r <= 1.0 else 1.0 - (r - 1.0) / 2.0
  285|         return min(1.0, max(0.0, score))

### core.gate_intelligence:GateIntelligence._liquidity_score  (src/core/gate_intelligence.py:287-319)
  287|     def _liquidity_score(self, features: dict[str, Any], direction: int) -> float:
  288|         """
  289|         Structural liquidity sweep evidence + volume spike.
  290| 
  291|         Sweep extent (50%):
  292|             LONG  : (lowest_low_20 - lowest_low_5) / atr  — positive = sweep below 20-bar low
  293|             SHORT : (highest_high_5 - highest_high_20) / atr — positive = sweep above 20-bar high
  294|         Volume spike (50%):
  295|             vol / vol_ma20 / 2.0 → saturates at 1.0 when volume = 2× average
  296|         """
  297|         atr  = float(features.get("atr",            1.0))
  298|         vol  = float(features.get("volume",          0.0))
  299|         # SEM-004 (2026-07-31 semantic layer audit, H7): `volume_ma20` is never emitted by either
  300|         # production feature builder (live_engine_hook.py / backtest_v2.py), so `vm20` is always
  301|         # 0.0 here and `vol_score` below is a structural constant zero -- the "50% volume" half of
  302|         # this method's documented blend never actually contributes. Declaration only; wiring
  303|         # volume_ma20 in would change live decision scores and is a separate, authorized
  304|         # behavior-change program, not a documentation fix. See market_ontology.yaml SEM-004.
  305|         vm20 = float(features.get("volume_ma20",     0.0))
  306|         ll20 = float(features.get("lowest_low_20",   0.0))
  307|         ll5  = float(features.get("lowest_low_5",    0.0))
  308|         hh20 = float(features.get("highest_high_20", 0.0))
  309|         hh5  = float(features.get("highest_high_5",  0.0))
  310| 
  311|         vol_score = min(1.0, max(0.0, (vol / vm20) / 2.0)) if vm20 > 0 else 0.0
  312| 
  313|         if atr <= 0:
  314|             return vol_score * 0.5
  315| 
  316|         extent = ((ll20 - ll5) if direction == 1 else (hh5 - hh20)) / atr
  317|         sweep_score = min(1.0, max(0.0, extent))
  318| 
  319|         return min(1.0, max(0.0, 0.5 * sweep_score + 0.5 * vol_score))

### core.gate_intelligence:GateIntelligence._structure_score  (src/core/gate_intelligence.py:321-341)
  321|     def _structure_score(self, features: dict[str, Any], direction: int) -> float:
  322|         """
  323|         EMA alignment + displacement quality.
  324| 
  325|         EMA alignment (60%):
  326|             LONG  : ema_fast > ema_slow → 1.0, else 0.0
  327|             SHORT : ema_fast < ema_slow → 1.0, else 0.0
  328|         Displacement quality (40%):
  329|             min(1.0, disp_strength / 3.0)
  330|         """
  331|         ef   = float(features.get("ema_fast",      0.0))
  332|         es   = float(features.get("ema_slow",      0.0))
  333|         disp = float(features.get("disp_strength", 0.0))
  334| 
  335|         aligned = (
  336|             1.0 if (direction == 1 and ef > es) or (direction == -1 and ef < es)
  337|             else 0.0
  338|         )
  339|         disp_quality = min(1.0, max(0.0, disp / 3.0))
  340| 
  341|         return min(1.0, max(0.0, 0.6 * aligned + 0.4 * disp_quality))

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


============================== PACKET A-0065 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0065 (tier A) - root runtime.baseline_capture:main
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _sha256_file -> _ontology_behavior_slice [i] -> _sha256_json [i] -> ProductionBundle.executing_families [i] -> get_active [i] -> _count_entries [i] -> _read_json
- Called from: config_layer.stack_version:compute_stack_version, runtime.baseline_capture:build_manifest
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### config_layer.stack_version:_sha256_file  (src/config_layer/stack_version.py:69-76)
   69| def _sha256_file(path: Path) -> Optional[str]:
   70|     if not path.exists() or not path.is_file():
   71|         return None
   72|     h = hashlib.sha256()
   73|     with path.open("rb") as f:
   74|         for chunk in iter(lambda: f.read(1024 * 1024), b""):
   75|             h.update(chunk)
   76|     return h.hexdigest()

### config_layer.stack_version:_ontology_behavior_slice  (src/config_layer/stack_version.py:84-104)
   84| def _ontology_behavior_slice(ontology: Mapping[str, Any]) -> dict:
   85|     """Deterministic {section: {feature_id: {frozen_key: value}}} slice.
   86| 
   87|     Only `_ONTOLOGY_FROZEN_KEYS` fields survive per entry — additive-only fields
   88|     (taxonomy/semantics/lineage/notes/known_issue/states/...) are excluded by
   89|     construction, which is what buys churn-free `behavior_hash` versioning.
   90|     """
   91|     out: dict[str, dict] = {}
   92|     for section in _ONTOLOGY_BEHAVIOR_SECTIONS:
   93|         block = ontology.get(section)
   94|         if not isinstance(block, Mapping):
   95|             continue
   96|         section_out: dict[str, dict] = {}
   97|         for feat_id, entry in block.items():
   98|             if not isinstance(entry, Mapping):
   99|                 continue
  100|             section_out[str(feat_id)] = {
  101|                 k: entry.get(k) for k in _ONTOLOGY_FROZEN_KEYS if k in entry
  102|             }
  103|         out[section] = section_out
  104|     return out

### runtime.baseline_capture:_read_json  (src/runtime/baseline_capture.py:56-62)
   56| def _read_json(path: Path) -> dict[str, Any] | None:
   57|     if not path.exists():
   58|         return None
   59|     try:
   60|         return json.loads(path.read_text(encoding="utf-8"))
   61|     except Exception:
   62|         return None
TRIVIAL (omitted, <= 4 lines): _sha256_json, ProductionBundle.executing_families, get_active, _count_entries

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.get_active[4], ?.sha256[2]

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


============================== PACKET A-0068 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0068 (tier A) - root runtime.crt_bar_driver:CRTShadowEngine.from_prod_config
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _validate_model_id -> freeze_bundle [i] -> build_runtime_transition_graph_from_bundle [i] -> build_runtime_transition_graph -> _name_to_state -> RangeDetector.__init__ [i] -> TelemetryCollector.__init__ [i] -> StateMachine.__init__ [i]
- Called from: config_layer.crt_engine_v2:CRTEngine.__init__, config_layer.state_contract_loader:load_and_validate_state_contracts, scripts.analysis.fm027_displacement_retrace_certification:run_battery
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### config_layer.state_contract_loader:_validate_model_id  (src/config_layer/state_contract_loader.py:108-114)
  108| def _validate_model_id(model_id: str, known: frozenset[str]) -> None:
  109|     if model_id not in known:
  110|         raise StateContractError(
  111|             f"eligible_models entry {model_id!r}: unknown model ID — not present "
  112|             f"as a top-level model block in active_models.yaml. "
  113|             f"Known={sorted(known)}"
  114|         )

### config_layer.state_contract:freeze_bundle  (src/config_layer/state_contract.py:73-86)
   73| def freeze_bundle(
   74|     contracts: dict[str, StateContract],
   75|     transitions: dict[str, tuple[str, ...]],
   76|     *,
   77|     schema_version: str,
   78|     source_path: str,
   79| ) -> StateContractBundle:
   80|     """Build a bundle with MappingProxyType maps (immutable view)."""
   81|     return StateContractBundle(
   82|         schema_version=schema_version,
   83|         contracts=MappingProxyType(dict(contracts)),
   84|         transitions=MappingProxyType({k: tuple(v) for k, v in transitions.items()}),
   85|         source_path=source_path,
   86|     )

### config_layer.state_topology:build_runtime_transition_graph  (src/config_layer/state_topology.py:44-93)
   44| def build_runtime_transition_graph(
   45|     transitions: Mapping[str, Sequence[str]],
   46| ) -> Mapping[CRTState, tuple[CRTState, ...]]:
   47|     """
   48|     Convert string-keyed WHO transitions into an immutable CRTState graph.
   49| 
   50|     Fail-closed on unknown state names or empty source set.
   51|     """
   52|     if not transitions:
   53|         raise StateTopologyError("transition graph is empty")
   54| 
   55|     graph: dict[CRTState, tuple[CRTState, ...]] = {}
   56|     for src_name, targets in transitions.items():
   57|         if not isinstance(src_name, str):
   58|             raise StateTopologyError(
   59|                 f"transition source must be str, got {type(src_name).__name__}"
   60|             )
   61|         src = _name_to_state(src_name)
   62|         if not isinstance(targets, (list, tuple)):
   63|             raise StateTopologyError(
   64|                 f"valid_transitions.{src_name} must be a sequence, "
   65|                 f"got {type(targets).__name__}"
   66|             )
   67|         ordered: list[CRTState] = []
   68|         seen: set[CRTState] = set()
   69|         for t_name in targets:
   70|             if not isinstance(t_name, str):
   71|                 raise StateTopologyError(
   72|                     f"valid_transitions.{src_name} target must be str, got {t_name!r}"
   73|                 )
   74|             dst = _name_to_state(t_name)
   75|             if dst in seen:
   76|                 raise StateTopologyError(
   77|                     f"valid_transitions.{src_name}: duplicate target {t_name!r}"
   78|                 )
   79|             seen.add(dst)
   80|             ordered.append(dst)
   81|         graph[src] = tuple(ordered)
   82| 
   83|     # Every CRTState must appear as a source (complete identity set)
   84|     code_states = set(CRTState)
   85|     declared = set(graph)
   86|     if declared != code_states:
   87|         raise StateTopologyError(
   88|             f"state identity set incomplete: "
   89|             f"missing={sorted(s.name for s in code_states - declared)} "
   90|             f"extra={sorted(s.name for s in declared - code_states)}"
   91|         )
   92| 
   93|     return MappingProxyType(graph)

### config_layer.state_topology:_name_to_state  (src/config_layer/state_topology.py:34-41)
   34| def _name_to_state(name: str) -> CRTState:
   35|     try:
   36|         return CRTState[name]
   37|     except KeyError as exc:
   38|         raise StateTopologyError(
   39|             f"Unknown CRT state identity {name!r} — not a CRTState member. "
   40|             f"Known={sorted(s.name for s in CRTState)}"
   41|         ) from exc

### config_layer.crt_engine_v2:TelemetryCollector.__init__  (src/config_layer/crt_engine_v2.py:400-437)
  400|     def __init__(self) -> None:
  401|         self._transition_counts: dict[str, int] = {}
  402|         self._state_entered_idx: int = 0
  403|         # CH-timeframe-ssot-v1: minutes per bar for the bars->hours estimate in on_expansion_ended. 15 is the
  404|         # M15 value every caller has always had; the backtest runner sets the declared timeframe's size.
  405|         self.bar_minutes: int = 15
  406|         # Per-expansion episode running state
  407|         self._expansion_active: bool = False
  408|         self._expansion_start_idx: int = 0
  409|         self._expansion_max_depth: float = 0.0
  410|         self._expansion_ceiling_at_max: float = 0.0
  411|         self._expansion_time_to_max: int = 0
  412|         # Expansion dwell histogram (candles spent in EXPANSION per episode)
  413|         self._expansion_dwells: list[int] = []
  414|         self._expansion_start_ts: Optional[datetime] = None   # Phase 3a — wall-clock entry time
  415|         # Phase 3b RC1: last candle seen while EXPANSION active — for correct RUN_END closure.
  416|         # Without this, open episodes at flush() collapse to zero duration (start=end).
  417|         self._last_expansion_seen_idx: int = 0
  418|         self._last_expansion_seen_ts: Optional[datetime] = None
  419|         # Phase 3b RC-Closure: track the reason of the first (highest-priority) closure call.
  420|         # Allows on_expansion_ended() to reject duplicate lower-priority late calls.
  421|         self._expansion_ended_reason: str = ""
  422|         # Closure priority: higher number wins when multiple reasons apply simultaneously.
  423|         # Order: RETEST (execution success) > EXPIRED (TTL) > RESET (interrupted) > RUN_END (flush)
  424|         self._CLOSURE_PRIORITY: dict[str, int] = {
  425|             "QUALIFIED": 4,   # Retest fired — structure delivered
  426|             "EXPIRED":   3,   # TTL guard fired
  427|             "RESET":     2,   # HTF or other reset interrupted (any non-QUALIFIED/EXPIRED reason)
  428|             "RUN_END":   1,   # Flush at end of run
  429|         }
  430|         # Accumulated records by type
  431|         self._expansion_records: list[dict] = []
  432|         self._reset_records:     list[dict] = []
  433|         self._candidate_records: list[dict] = []
  434|         self._decision_records:  list[dict] = []
  435|         self._retest_replay_records: list[dict] = []
  436|         # Active candidate lifecycle (one at a time)
  437|         self._active_candidate: Optional[dict] = None

### config_layer.crt_engine_v2:StateMachine.__init__  (src/config_layer/crt_engine_v2.py:1039-1062)
 1039|     def __init__(
 1040|         self,
 1041|         config: CRTConfig,
 1042|         telemetry: Optional["TelemetryCollector"] = None,
 1043|         valid_transitions: Optional[Mapping[CRTState, Sequence[CRTState]]] = None,
 1044|     ):
 1045|         self.config = config
 1046|         self.telemetry = telemetry
 1047|         self.log = logging.getLogger("CRT.StateMachine")
 1048|         # CH-feature-semantic-fixes-v7 (2026-10-08): which identity fills cached_features
 1049|         # ["displacement_retrace"] at RETEST. Strict (no default): "legacy_kept_fraction" = FM-027,
 1050|         # byte-identical to before; "signed_retrace" = FM-096. Resolved once (hot loop).
 1051|         from config_layer.production_config import get_prod_section
 1052|         self._retrace_fm = retrace_fm_for(get_prod_section("setup")["retrace_semantics"])
 1053|         # Optional CRT baseline trace hooks (default None — zero behavior change).
 1054|         self.trace_hooks = None
 1055|         # Phase-Topology: instance graph (WHO-loaded when provided; else module seed).
 1056|         if valid_transitions is None:
 1057|             from config_layer.state_topology import module_seed_transition_graph
 1058|             self.valid_transitions: Mapping[CRTState, Sequence[CRTState]] = (
 1059|                 module_seed_transition_graph()
 1060|             )
 1061|         else:
 1062|             self.valid_transitions = valid_transitions
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:retrace_fm_for  src/config_layer/crt_engine_v2.py:41  `def retrace_fm_for(semantics: str) -> str:`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.state_topology:module_seed_transition_graph  src/config_layer/state_topology.py:101  `def module_seed_transition_graph() -> Mapping[CRTState, tuple[CRTState, ...]]:`  - Immutable view of the module-level VALID_TRANSITIONS seed.
TRIVIAL (omitted, <= 4 lines): build_runtime_transition_graph_from_bundle, RangeDetector.__init__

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


============================== PACKET A-0069 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0069 (tier A) - root runtime.crt_bar_driver:CRTShadowEngine.from_prod_config
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _validate_state_set -> _code_states -> _validate_transition_graph [i] -> _code_transitions -> _resolve_fm [i] -> _crt_config_field_names [i] -> _validate_config_key [i] -> _canonical_model_ids [i]
- Called from: config_layer.state_contract_loader:load_and_validate_state_contracts

CODE (only these functions are under review; STUBS are context only)
### config_layer.state_contract_loader:_validate_state_set  (src/config_layer/state_contract_loader.py:127-136)
  127| def _validate_state_set(contract_ids: set[str]) -> None:
  128|     code = _code_states()
  129|     if contract_ids != code:
  130|         missing = code - contract_ids
  131|         extra = contract_ids - code
  132|         raise StateContractError(
  133|             f"state_contracts state-set parity failed: "
  134|             f"missing={sorted(missing)} extra={sorted(extra)} "
  135|             f"code={sorted(code)} declared={sorted(contract_ids)}"
  136|         )

### config_layer.state_contract_loader:_validate_transition_graph  (src/config_layer/state_contract_loader.py:139-194)
  139| def _validate_transition_graph(yaml_trans: dict[str, list]) -> dict[str, tuple[str, ...]]:
  140|     """Parity-check active_models.yaml's valid_transitions against the code seed.
  141| 
  142|     SEMANTICS CHANGED 2026-08-31 (CH-crt-state-generation-v1): the code seed
  143|     (state_identity.VALID_TRANSITIONS) is now GENERATED from this same YAML block, so this is a
  144|     FRESHNESS check on the committed generated artifact, not an independent cross-record
  145|     comparison. It still fails closed and still catches the case that matters at runtime -- a
  146|     stale generated module -- but it no longer constitutes independent corroboration.
  147|     Independent guards: tests/test_crt_state_generated_parity.py (hand-transcribed anchor) and
  148|     the market_crt_states.yaml floors (a different file). See
  149|     scripts/maintenance/gen_crt_state_identity.py.
  150|     """
  151|     if not isinstance(yaml_trans, dict):
  152|         raise StateContractError("crt.runtime.valid_transitions must be a mapping")
  153|     code = _code_transitions()
  154|     declared: dict[str, set[str]] = {}
  155|     for src, targets in yaml_trans.items():
  156|         if not isinstance(src, str):
  157|             raise StateContractError(f"transition source must be str, got {type(src)}")
  158|         if not isinstance(targets, (list, tuple)):
  159|             raise StateContractError(
  160|                 f"valid_transitions.{src} must be a list, got {type(targets).__name__}"
  161|             )
  162|         seen: set[str] = set()
  163|         for t in targets:
  164|             if not isinstance(t, str):
  165|                 raise StateContractError(
  166|                     f"valid_transitions.{src} target must be str, got {t!r}"
  167|                 )
  168|             if t in seen:
  169|                 raise StateContractError(
  170|                     f"valid_transitions.{src}: duplicate transition to {t!r}"
  171|                 )
  172|             seen.add(t)
  173|         declared[src] = seen
  174| 
  175|     code_set = {k: set(v) for k, v in code.items()}
  176|     if declared != code_set:
  177|         # Detailed mismatch
  178|         all_keys = set(declared) | set(code_set)
  179|         parts = []
  180|         for k in sorted(all_keys):
  181|             if declared.get(k) != code_set.get(k):
  182|                 parts.append(
  183|                     f"{k}: declared={sorted(declared.get(k, set()))} "
  184|                     f"code={sorted(code_set.get(k, set()))}"
  185|                 )
  186|         raise StateContractError(
  187|             "transition graph parity failed (YAML valid_transitions vs "
  188|             f"VALID_TRANSITIONS): {'; '.join(parts)}"
  189|         )
  190|     # Preserve YAML declaration order for targets
  191|     ordered: dict[str, tuple[str, ...]] = {}
  192|     for src, targets in yaml_trans.items():
  193|         ordered[src] = tuple(targets)
  194|     return ordered

### config_layer.state_contract_loader:_resolve_fm  (src/config_layer/state_contract_loader.py:69-76)
   69| def _resolve_fm(fm_id: str) -> Any:
   70|     """Validate FM id resolves through Phase-2 fm_resolve (ontology + registry)."""
   71|     from features.fm_resolve import FMResolveError, resolve_fm
   72| 
   73|     try:
   74|         return resolve_fm(fm_id)
   75|     except FMResolveError as exc:
   76|         raise StateContractError(str(exc)) from exc

### config_layer.state_contract_loader:_validate_config_key  (src/config_layer/state_contract_loader.py:85-98)
   85| def _validate_config_key(key: str, crt_fields: frozenset[str]) -> str:
   86|     """
   87|     Returns status token; raises StateContractError if key does not exist.
   88| 
   89|     Status:
   90|       CONFIG_KEY_EXISTS — field on CRTConfig (runtime HOW binding for CRT)
   91|     """
   92|     if key not in crt_fields:
   93|         raise StateContractError(
   94|             f"config_key {key!r}: CONFIG_KEY_MISSING — not a CRTConfig field "
   95|             f"(runtime HOW binding). Known CRTConfig fields are the Phase-1 "
   96|             f"config_key authority."
   97|         )
   98|     return "CONFIG_KEY_EXISTS"
STUBS (callees outside this flow - signature + first docstring line only)
- features.fm_resolve:resolve_fm  src/features/fm_resolve.py:114  `def resolve_fm(fm_id: str) -> ResolvedFM:`  - Resolve an FM id to a callable binding. Fail-closed.
TRIVIAL (omitted, <= 4 lines): _code_states, _code_transitions, _crt_config_field_names, _canonical_model_ids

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


============================== PACKET A-0072 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0072 (tier A) - root runtime.crt_bar_driver:CRTShadowEngine.from_prod_config
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): module_seed_transition_graph -> UltronRiskEngine.__init__ [i] -> ExecutionEngine.__init__ [i] -> ResetLogic.__init__ [i] -> EventLogger.__init__ [i] -> CRTConstructor.__init__ [i] -> HTFBuilder.__init__ [i]
- Called from: config_layer.crt_engine_v2:CRTEngine.__init__, config_layer.crt_engine_v2:StateMachine.__init__, identity.certify:run_certification, research.synthetic.ontology:crt_path_is_legal, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### config_layer.state_topology:module_seed_transition_graph  (src/config_layer/state_topology.py:101-110)
  101| def module_seed_transition_graph() -> Mapping[CRTState, tuple[CRTState, ...]]:
  102|     """
  103|     Immutable view of the module-level VALID_TRANSITIONS seed.
  104| 
  105|     Used when StateMachine is constructed without a WHO-loaded graph
  106|     (unit tests / legacy call sites). Production CRTEngine always loads WHO first.
  107|     """
  108|     return MappingProxyType(
  109|         {src: tuple(targets) for src, targets in VALID_TRANSITIONS.items()}
  110|     )

### config_layer.crt_engine_v2:UltronRiskEngine.__init__  (src/config_layer/crt_engine_v2.py:2125-2132)
 2125|     def __init__(self, config: CRTConfig):
 2126|         self.config = config
 2127|         self.log = logging.getLogger("CRT.UltronRisk")
 2128|         self._news_active      = False
 2129|         self._current_spread_pct = 0.0
 2130|         # [K23 F2] None = static UTC windows (config.session_windows).
 2131|         # Set by CRTEngine when backtest.session_window_basis == "exchange_local".
 2132|         self.exchange_windows = None

### config_layer.crt_engine_v2:ExecutionEngine.__init__  (src/config_layer/crt_engine_v2.py:2486-2509)
 2486|     def __init__(
 2487|         self,
 2488|         config: CRTConfig,
 2489|         *,
 2490|         sl_anchor: str,
 2491|         target_policy: str,
 2492|     ):
 2493|         self.config = config
 2494|         # [K23 F3] Not a CRTConfig field (census pins); fed from backtest.sl_anchor.
 2495|         # "displacement" = legacy; "sweep_extreme" = swept wick extreme -/+ sl_atr_buffer*atr.
 2496|         if sl_anchor not in ("displacement", "sweep_extreme"):
 2497|             raise ValueError(f"sl_anchor must be 'displacement' or 'sweep_extreme', got {sl_anchor!r}")
 2498|         self.sl_anchor = sl_anchor
 2499|         # [STORY-83.11 §3.2 key 2] Not a CRTConfig field; fed from setup.target_policy.
 2500|         # "fixed_r" = legacy (TP1/TP2 as R-multiples). "structural_tp2" = TP2 is the opposite
 2501|         # side of the active range (§3.4 key 2); TP1 stays R-based either way (§10 Q2a).
 2502|         if target_policy not in ("fixed_r", "structural_tp2"):
 2503|             raise ValueError(
 2504|                 f"target_policy must be 'fixed_r' or 'structural_tp2', got {target_policy!r}"
 2505|             )
 2506|         self.target_policy = target_policy
 2507|         self.log = logging.getLogger("CRT.Execution")
 2508|         self._trade_counter = 0
 2509|         self.last_build_attempt: Optional[BuildAttempt] = None

### config_layer.crt_engine_v2:ResetLogic.__init__  (src/config_layer/crt_engine_v2.py:2916-2921)
 2916|     def __init__(self, config: CRTConfig, *, htf_reset_exempt_sweep: bool):
 2917|         self.config = config
 2918|         # [K23 F4] Not a CRTConfig field (that census pins every field): sourced from
 2919|         # backtest.htf_reset_exempt_sweep via CRTEngine. False = legacy rule.
 2920|         self.htf_reset_exempt_sweep = bool(htf_reset_exempt_sweep)
 2921|         self.log = logging.getLogger("CRT.Reset")

### runtime.crt_bar_driver:HTFBuilder.__init__  (src/runtime/crt_bar_driver.py:42-73)
   42|     def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,
   43|                  clock_basis: str = "count", calendar_rule: Optional[str] = None,
   44|                  calendar=None):
   45|         # G2 (2026-09-10): config-gated clock basis, default "count" (byte-identical to
   46|         # pre-G2 behaviour — a pure bar counter, `current_htf_id` flips every Nth pushed
   47|         # candle regardless of what timeframe that count is meant to represent). "calendar"
   48|         # derives the id from `features.calendar_periods.period_key` instead — PIT-clean
   49|         # (a pure function of the current bar's own timestamp; no lookahead) and immune to
   50|         # the count clock's measured phase drift (a trading day's bar count need not be a
   51|         # multiple of `candles_per_htf` — XAUUSD M15 is 92 bars/day, and 92 mod 16 = 12, so
   52|         # the count clock never re-tiles the day and rollovers drift across all 24 hours).
   53|         # Only `current_htf_id`/`completed_window`/`seed_candles()` change meaning under
   54|         # "calendar" — every existing "count" consumer is untouched.
   55|         if clock_basis not in ("count", "calendar"):
   56|             raise ValueError(
   57|                 f"HTFBuilder: unknown clock_basis {clock_basis!r} (expected 'count' or 'calendar')"
   58|             )
   59|         if clock_basis == "calendar" and not calendar_rule:
   60|             raise ValueError("HTFBuilder: clock_basis='calendar' requires calendar_rule")
   61|         self.candles_per_htf = candles_per_htf
   62|         self.instrument      = instrument
   63|         self._clock_basis    = clock_basis
   64|         self._calendar_rule  = calendar_rule
   65|         # CH-corpus-clock-contract-v1: candles are canonical UTC; the calendar (market day
   66|         # start) defines the period keys. The key stays in the calendar WALL frame, so the
   67|         # HTFCAL ids are unchanged from the broker-time era.
   68|         self._calendar       = calendar
   69|         self._cal_key        = None   # calendar basis only; mirrors ParentCandleBuilder._cur_key
   70|         self._buffer:      list[Candle] = []
   71|         self._htf_idx:     int  = 0
   72|         self._complete:    list[Candle] = []
   73|         self._complete_id: str  = "HTF-INIT"
TRIVIAL (omitted, <= 4 lines): EventLogger.__init__, CRTConstructor.__init__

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


============================== PACKET A-0090 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0090 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [core.fusion_engine] (authority: CLAUDE.md 1 (scores fused under a weighted-completeness gate))
  - Fuses the four engine scores under a weighted-completeness gate.
  - Weights and thresholds are config values, not code literals.
  [core.decision_engine] (authority: CLAUDE.md F-048 (RESOLVED 2026-07-24))
  - Semantic approval only: score, p_win, zone, weak-component checks.
  - Economic reward:risk is NOT evaluated here; it is owned solely by UltronRiskGate (decision_engine.rr_threshold is retained-but-RETIRED).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FusionEngine.__init__ -> ScoreNormalizer.__init__ -> EngineHealthTracker.__init__ -> DecisionEngine.__init__ [i] -> DynamicThreshold.__init__ -> Collector.__init__ [i] -> resolve_zone_gate_runtime [i] -> get_zone_gate [i]
- Called from: agent.modes.copilot_mode:_fusion_explain, core.engine_runner:EngineRunner.__init__, journal.trade_logger:TradeLogger.log, research.model_runners.adapters.decision:DecisionAdapter.__init__, research.model_runners.adapters.feature_cluster_similarity:ZoneGateAdapter.__init__
KNOWN (already recorded - do NOT re-report these):
- F-005: TradeNet v2 is BUILT but unwired (fusion neural slot is a stub)
- F-013: The multi-signal scan→allocate→ExecutionLoop path is BUILT but ORPHANED (live runs the single-candle spine)
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### core.fusion_engine:FusionEngine.__init__  (src/core/fusion_engine.py:308-332)
  308|     def __init__(
  309|         self,
  310|         gaussian_adapter: GaussianAdapter,
  311|         neural_fn:  Optional[Callable[[dict], float]] = None,
  312|         llm_fn:     Optional[Callable[[dict], float]] = None,
  313|         config:     Optional[FusionConfig] = None,
  314|         convergence_controller=None,
  315|     ) -> None:
  316|         if config is None:
  317|             # EPIC-84 STORY-84.2: no FusionConfig() default — the fusion_engine section is required.
  318|             raise ConfigKeyMissingError(
  319|                 ["<section>"], section="fusion_engine", consumer="FusionEngine",
  320|             )
  321|         self.gaussian     = gaussian_adapter
  322|         self.neural       = neural_fn
  323|         self.llm_fn       = llm_fn
  324|         self.cfg          = config
  325|         self._convergence = convergence_controller
  326|         if self.llm_fn is None:
  327|             self.cfg.enable_llm = False
  328|         # FIX 2 — rolling score normaliser
  329|         self._normalizer      = ScoreNormalizer()
  330|         # FIX 3 — per-engine dead-engine trackers
  331|         self._health_neural   = EngineHealthTracker()
  332|         self._health_zonegate = EngineHealthTracker()

### core.decision_engine:DecisionEngine.__init__  (src/core/decision_engine.py:107-134)
  107|     def __init__(self, config=None, fallback_n: int | None = None):
  108|         if config is None:
  109|             raise ValueError(
  110|                 "DecisionEngine requires a config dict. "
  111|                 "Pass the decision_engine section from v1_multi_2026_03.json."
  112|             )
  113|         if isinstance(config, dict):
  114|             require_all(config, self._REQUIRED_KEYS,
  115|                         section_name="decision_engine", consumer="DecisionEngine")
  116|         self.config = config
  117|         self.score_threshold          = _require_decision_cfg(config, "score_threshold")
  118|         self.p_win_threshold          = _require_decision_cfg(config, "p_win_threshold")
  119|         # rr_threshold intentionally NOT read (F-048 resolved): DecisionEngine owns no economic
  120|         # RR gate. The config key is retained-but-RETIRED; economic RR = ultron_risk_gate.min_rr_ratio.
  121|         self.weak_link_weight         = _require_decision_cfg(config, "weak_link_weight")
  122|         self.weak_component_threshold = _require_decision_cfg(config, "weak_component_threshold")
  123|         # FIX 1 — dynamic threshold replaces static score_threshold for score check.
  124|         # BEHAVIORAL knobs read fail-fast from config (no silent defaults): the percentile
  125|         # + clamp bounds were previously hardcoded module constants in dynamic_threshold.py.
  126|         self._dynamic_threshold = DynamicThreshold(
  127|             int(_require_decision_cfg(config, "threshold_window")),
  128|             percentile=int(_require_decision_cfg(config, "threshold_percentile")),
  129|             t_min=_require_decision_cfg(config, "threshold_min"),
  130|             t_max=_require_decision_cfg(config, "threshold_max"),
  131|         )
  132|         # FIX 4 — fallback_top_n: explicit arg overrides the (required) config key.
  133|         _cfg_fallback_n = int(_require_decision_cfg(config, "fallback_top_n"))
  134|         self._fallback_n = fallback_n if fallback_n is not None else _cfg_fallback_n

### core.dynamic_threshold:DynamicThreshold.__init__  (src/core/dynamic_threshold.py:39-50)
   39|     def __init__(
   40|         self,
   41|         window: int = 1000,
   42|         *,
   43|         percentile: int,
   44|         t_min: float,
   45|         t_max: float,
   46|     ) -> None:
   47|         self._scores: deque[float] = deque(maxlen=window)
   48|         self._percentile = int(percentile)
   49|         self._t_min = float(t_min)
   50|         self._t_max = float(t_max)

### config_layer.model_resolver:resolve_zone_gate_runtime  (src/config_layer/model_resolver.py:370-391)
  370| def resolve_zone_gate_runtime(
  371|     how_path: str | Path | None = None,
  372|     *,
  373|     repo_root: Path | None = None,
  374| ) -> ResolvedModel:
  375|     """
  376|     Spine helper: resolve ZoneGate with fail-closed artifact + HOW parity.
  377| 
  378|     When ``how_path`` is omitted, uses ModelPaths.ZONE_GATE_RUNTIME_ALIAS and still
  379|     requires registry-active model_file to match that alias.
  380|     """
  381|     root = (repo_root or _REPO_ROOT).resolve()
  382|     default = _norm(ModelPaths.ZONE_GATE_RUNTIME_ALIAS, repo_root=root)
  383|     path = how_path if how_path is not None else default
  384|     return resolve_model(
  385|         "feature_cluster_similarity",
  386|         how_path=path,
  387|         require_artifact=True,
  388|         require_how_match=True,
  389|         require_identity_parity=True,
  390|         repo_root=root,
  391|     )

### engines.live_engine:get_zone_gate  (src/engines/live_engine.py:415-444)
  415| def get_zone_gate(
  416|     path: str = ZONE_REGISTRY_PATH,
  417|     min_samples: int = 50,
  418|     top_n: int = 3,
  419| ) -> "BitNetZoneGate":
  420|     """
  421|     Get (or create) the singleton BitNetZoneGate.
  422| 
  423|     Lazy-loads on first call. Subsequent calls return the same instance.
  424|     Call get_zone_gate().reload() to force refresh from disk.
  425| 
  426|     Parameters
  427|     ----------
  428|     path        : Path to zone registry JSON.
  429|     min_samples : Minimum total training samples required before the gate is
  430|                   active.  Registries with fewer samples auto-bypass.
  431|                   Mirrors ``engine_runner.feature_cluster_similarity_min_samples`` in the prod config.
  432|     top_n       : Number of top-scoring zones returned as ``top_scores`` for the
  433|                   downstream cluster-weighting step.  Mirrors
  434|                   ``engine_runner.feature_cluster_similarity.top_k`` in the prod config; the spine
  435|                   always supplies it via fail-fast _cfg_require (default 3 here
  436|                   preserves the historical behaviour for standalone callers).
  437|     """
  438|     global _ZONE_GATE
  439|     if _ZONE_GATE is None:
  440|         _ZONE_GATE = BitNetZoneGate(
  441|             zone_path=path,
  442|             config={"feature_cluster_similarity_min_samples": min_samples, "zone_gate_top_k": top_n},
  443|         )
  444|     return _ZONE_GATE
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- core.decision_engine:_require_decision_cfg  src/core/decision_engine.py:71  `def _require_decision_cfg(config: Any, key: str) -> float:`  - Strict config accessor — raises if key missing.
- config_layer.model_resolver:_norm  src/config_layer/model_resolver.py:81  `def _norm(p: Path | str | None, *, repo_root: Path) -> Optional[Path]:`
- config_layer.model_resolver:resolve_model  src/config_layer/model_resolver.py:246  `def resolve_model(`  - Resolve a model family to its registry-active artifact.
- engines.live_engine:BitNetZoneGate.__init__  src/engines/live_engine.py:100  `def __init__(`  - Parameters
TRIVIAL (omitted, <= 4 lines): ScoreNormalizer.__init__, EngineHealthTracker.__init__, Collector.__init__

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


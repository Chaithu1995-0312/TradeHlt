
============================== PACKET A-0016 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0016 (tier A) - root runtime.crt_bar_driver:CRTBarDriver.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UltronRiskEngine.approve_with_soft_conf -> UltronRiskEngine.compute_soft_confirmation -> TelemetryCollector.on_candidate_score [i] -> TelemetryCollector.on_decision_distance [i] -> StateMachine.try_retest_to_execution [i]
- Called from: config_layer.crt_engine_v2:CRTEngine.process_candle, scripts.analysis.p3c_zone_relax_diag:_process_zone_relax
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
### config_layer.crt_engine_v2:UltronRiskEngine.approve_with_soft_conf  (src/config_layer/crt_engine_v2.py:2295-2381)
 2295|     def approve_with_soft_conf(
 2296|         self,
 2297|         state: EngineState,
 2298|         conf_candle: Candle,
 2299|     ) -> tuple[bool, Optional[RejectReason], float]:
 2300|         """
 2301|         Replaces the binary approve() during the soft-confirmation window.
 2302|         Returns (approved, reason, final_S).
 2303| 
 2304|         S = G^α × C^β   (geometric fusion, strictly bounded [0,1])
 2305|         Tier 1: S ≥ tier_1_threshold → full risk
 2306|         Tier 2: S ≥ tier_2_threshold → half risk
 2307|         """
 2308|         # Hard gates (unchanged)
 2309|         if self._news_active:
 2310|             return False, RejectReason.NEWS_FILTER, 0.0
 2311|         if self._current_spread_pct > self.config.max_spread_pct:
 2312|             return False, RejectReason.HIGH_SPREAD, 0.0
 2313| 
 2314|         # Structural score G (Ultron base)
 2315|         #rs = self.compute_score(state)
 2316| 
 2317|         rs = self.compute_score(state)
 2318|         state.risk_score = rs
 2319| 
 2320|         # -----------------------------
 2321|         # BitNet Validation Layer
 2322|         # -----------------------------
 2323|         # CH-002: CRT cache uses FM-027/028 keys; BitNet model input schema still
 2324|         # expects legacy training names (retest_depth/disp_strength). Map only at
 2325|         # the BitNet call boundary — do not re-emit collision keys on the cache.
 2326|         # FM-070 (2026-07-31): same pattern for candles_since_retest_state, which resolves the
 2327|         # name collision with the pipeline's FM-065 (bars-since-SWEEP, renamed to
 2328|         # `candles_since_sweep` at schema v6.0 — the two names are now disjoint at the source).
 2329|         required = ["body_ratio", "displacement_retrace", "displacement_atr_ratio"]
 2330| 
 2331|         if state.cached_features and all(k in state.cached_features for k in required):
 2332|             features = state.cached_features.copy()
 2333|             features["atr"] = state.atr_abs
 2334|             features["candles_since_retest_state"] = _FM_CRT["FM-070"](
 2335|                 state.current_candle_index, state.retest_candle_index
 2336|             )
 2337| 
 2338|             if self.config.use_bitnet:
 2339|                 # P1 BitNet registry governance: fail-closed when enabled without
 2340|                 # an active selection (Exists≠Selected≠Enabled).
 2341|                 try:
 2342|                     from bitnet.bitnet_registry import assert_serve_allowed
 2343|                     assert_serve_allowed(use_bitnet=True)
 2344|                 except Exception as _bn_reg_exc:
 2345|                     self.log.error(
 2346|                         "BitNet registry serve contract failed: %s", _bn_reg_exc
 2347|                     )
 2348|                     raise
 2349|                 _bn_in = dict(features)
 2350|                 _bn_in["retest_depth"] = float(features["displacement_retrace"])
 2351|                 _bn_in["disp_strength"] = float(features["displacement_atr_ratio"])
 2352|                 _bn_in["candles_since_retest"] = float(features["candles_since_retest_state"])
 2353|                 bn_score = bitnet_score(_bn_in)
 2354|                 self.log.info(f"BitNetMain Score: {bn_score:.4f}")
 2355|                 if bn_score < self.config.bitnet_main_threshold:
 2356|                     self.log.warning(f"REJECTED BY BITNET MAIN (score={bn_score:.3f})")
 2357|                     return False, RejectReason.LOW_SCORE, 0.0
 2358| # else: BitNet is disabled – no check
 2359|         state.risk_score = rs
 2360|         G = rs.final
 2361| 
 2362|         # Confirmation score C
 2363|         C = self.compute_soft_confirmation(conf_candle, state)
 2364| 
 2365|         # Geometric fusion
 2366|         S = (G ** self.config.conf_alpha) * (C ** self.config.conf_beta)
 2367| 
 2368|         self.log.info(
 2369|             f"FusionScore | S={S:.3f} = G={G:.3f}^{self.config.conf_alpha} "
 2370|             f"× C={C:.3f}^{self.config.conf_beta}"
 2371|         )
 2372| 
 2373|         if S >= self.config.tier_1_threshold:
 2374|             self.log.info(f"APPROVED TIER 1 | S={S:.3f}")
 2375|             return True, None, S
 2376|         elif S >= self.config.tier_2_threshold:
 2377|             self.log.info(f"APPROVED TIER 2 | S={S:.3f}")
 2378|             return True, None, S
 2379|         else:
 2380|             self.log.warning(f"REJECTED | S={S:.3f} < tier_2={self.config.tier_2_threshold}")
 2381|             return False, RejectReason.LOW_SCORE, S

### config_layer.crt_engine_v2:UltronRiskEngine.compute_soft_confirmation  (src/config_layer/crt_engine_v2.py:2240-2293)
 2240|     def compute_soft_confirmation(
 2241|         self, candle: Candle, state: EngineState
 2242|     ) -> float:
 2243|         """
 2244|         Continuous confirmation score C ∈ [conf_floor, 1.0].
 2245| 
 2246|         Components:
 2247|           f_body — body ratio vs target (rewards conviction, caps exhaustion)
 2248|           f_mom  — EMA-spread momentum (smoothed directional velocity)
 2249|           f_dist — Gaussian distance decay from retest boundary
 2250|           f_disp — structural inheritance from displacement candle
 2251| 
 2252|         C = 0.7 × linear_blend + 0.3 × min(f_body, f_mom)  [Weak-Link Penalty]
 2253|         """
 2254|         w_body, w_mom, w_dist, w_disp = self.config.conf_weights
 2255| 
 2256|         # 1. Body ratio — normalised to confirmation_body_min target
 2257|         f_body = min(1.0, candle.body_ratio / self.config.confirmation_body_min)
 2258| 
 2259|         # 2. Smoothed momentum — EMA fast/slow spread normalised by ATR
 2260|         dir_mult = 1.0 if state.direction == Direction.LONG else -1.0
 2261|         mom_delta = (state.ema_fast_val - state.ema_slow_val) * dir_mult
 2262|         f_mom = max(0.0, min(1.0, mom_delta / state.atr_abs)) if state.atr_abs > 0 else 0.0
 2263| 
 2264|         # 3. Non-linear distance decay — Gaussian penalty for late entries
 2265|         rng = state.active_range
 2266|         static_ceiling  = self.config.retest_depth_max * rng.size
 2267|         atr_ceiling     = self.config.retest_atr_depth_fraction * state.atr_abs if state.atr_abs > 0 else static_ceiling
 2268|         adaptive_ceiling = max(static_ceiling, atr_ceiling)
 2269|         if state.direction == Direction.LONG:
 2270|             depth = abs(candle.close - rng.l_ref)
 2271|         else:
 2272|             depth = abs(rng.h_ref - candle.close)
 2273|         f_dist = math.exp(-((depth / adaptive_ceiling) ** 2)) if adaptive_ceiling > 0 else 0.0
 2274| 
 2275|         # 4. Displacement strength — structural inheritance
 2276|         disp      = state.displacement_candle
 2277|         disp_move = abs(disp.close - disp.open) if disp else 0.0
 2278|         f_disp    = min(1.0, disp_move / (1.5 * state.atr_abs)) if state.atr_abs > 0 else 0.0
 2279| 
 2280|         # Linear blend
 2281|         C_linear = (w_body * f_body) + (w_mom * f_mom) + (w_dist * f_dist) + (w_disp * f_disp)
 2282| 
 2283|         # Weak-link penalty: min(body, mom) drags down a hiding bad signal
 2284|         weak_link = min(f_body, f_mom)
 2285|         C = (1.0 - self.config.weak_link_weight) * C_linear + self.config.weak_link_weight * weak_link
 2286| 
 2287|         C = max(self.config.conf_floor, C)
 2288| 
 2289|         self.log.debug(
 2290|             f"SoftConf | C={C:.3f} body={f_body:.2f} mom={f_mom:.2f} "
 2291|             f"dist={f_dist:.2f} disp={f_disp:.2f}"
 2292|         )
 2293|         return C

### config_layer.crt_engine_v2:TelemetryCollector.on_decision_distance  (src/config_layer/crt_engine_v2.py:772-797)
  772|     def on_decision_distance(
  773|         self,
  774|         candle_index: int,
  775|         score_actual: float,
  776|         score_threshold: float,
  777|         accepted: bool,
  778|         rejection_reason: str,
  779|         soft_conf_candle_num: int,
  780|         candle_ts: Optional[datetime] = None,   # Phase 3 — bar-open clock for the frozen PK
  781|     ) -> None:
  782|         """Called after every S-score computation inside the soft-conf window."""
  783|         self._decision_records.append({
  784|             "kind":               "DECISION_DISTANCE",
  785|             "candle_index":       candle_index,
  786|             "candidate_id":       (
  787|                 self._active_candidate["candidate_id"]
  788|                 if self._active_candidate else None
  789|             ),
  790|             "bar_ts":             (candle_ts.isoformat() if candle_ts is not None else None),
  791|             "score_actual":       score_actual,
  792|             "score_threshold":    score_threshold,
  793|             "decision_distance":  abs(score_actual - score_threshold),
  794|             "accepted":           accepted,
  795|             "rejection_reason":   rejection_reason,
  796|             "soft_conf_candle_num": soft_conf_candle_num,
  797|         })

### config_layer.crt_engine_v2:StateMachine.try_retest_to_execution  (src/config_layer/crt_engine_v2.py:2005-2013)
 2005|     def try_retest_to_execution(
 2006|         self, state: EngineState, candle: Optional[Candle] = None,
 2007|         ev_logger: Optional[EventLogger] = None
 2008|     ) -> bool:
 2009|         return self._transition(
 2010|             state, CRTState.EXECUTION,
 2011|             "Risk approved → entering execution",
 2012|             candle, ev_logger,
 2013|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:UltronRiskEngine.compute_score  src/config_layer/crt_engine_v2.py:2204  `def compute_score(self, state: EngineState) -> RiskScore:`
- bitnet.bitnet_registry:assert_serve_allowed  src/bitnet/bitnet_registry.py:246  `def assert_serve_allowed(*, use_bitnet: bool, registry_path: Path | str | None = None) -> None:`  - Module-level helper for CRT / hooks.
- bitnet.bitnet_inference:bitnet_score  src/bitnet/bitnet_inference.py:325  `def bitnet_score(features: dict) -> float:`  - Input:  CRT features dict (canonical keys only)
- config_layer.crt_engine_v2:StateMachine._transition  src/config_layer/crt_engine_v2.py:1075  `def _transition(`
TRIVIAL (omitted, <= 4 lines): TelemetryCollector.on_candidate_score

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


============================== PACKET A-0018 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0018 (tier A) - root runtime.crt_bar_driver:CRTBarDriver.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExecutionEngine._remember_build -> ExecutionEngine._next_id [i] -> ExecutionEngine.open_trade [i] -> TelemetryCollector.active_candidate_id [i] -> CRTEngine._flatten_if_resting [i] -> ExecutionEngine.close_unconfirmed [i] -> activation_allows [i] -> CRTEngine._record_accepted [i]
- Called from: config_layer.crt_engine_v2:CRTEngine._place_resting_order, config_layer.crt_engine_v2:CRTEngine.process_candle, config_layer.crt_engine_v2:ExecutionEngine.build_trade, scripts.analysis.p3c_zone_relax_diag:_process_zone_relax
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
### config_layer.crt_engine_v2:ExecutionEngine._remember_build  (src/config_layer/crt_engine_v2.py:2511-2526)
 2511|     def _remember_build(
 2512|         self,
 2513|         result: str,
 2514|         reason: Optional[str],
 2515|         computed_sl: Optional[float],
 2516|         entry: Optional[float],
 2517|         direction: Optional[Direction],
 2518|     ) -> None:
 2519|         name = direction.name if isinstance(direction, Direction) else None
 2520|         self.last_build_attempt = BuildAttempt(
 2521|             result=result,
 2522|             reason=reason,
 2523|             computed_sl=computed_sl,
 2524|             entry=entry,
 2525|             direction=name,
 2526|         )

### config_layer.crt_engine_v2:CRTEngine._flatten_if_resting  (src/config_layer/crt_engine_v2.py:3556-3572)
 3556|     def _flatten_if_resting(self, candle: Candle, reason: str) -> bool:
 3557|         """entry_semantics="resting_order" only: close the live resting order at this bar's CLOSE
 3558|         because its setup was not confirmed. Returns True when an order was flattened (the caller
 3559|         then reports the bar as TRADE_UNCONFIRMED), False for legacy semantics or when no live
 3560|         order exists -- so legacy callers are untouched."""
 3561|         if self.entry_semantics != "resting_order":
 3562|             return False
 3563|         trade = self.state.active_trade
 3564|         if trade is None or trade.status not in ("OPEN", "TP1"):
 3565|             return False
 3566|         self.executor.close_unconfirmed(trade, candle.close)
 3567|         self.ev_log.record(
 3568|             "TRADE_UNCONFIRMED", candle,
 3569|             reason=f"Trade {trade.id} closed: UNCONFIRMED ({reason})",
 3570|             metadata={"pnl": trade.pnl, "unconfirmed_reason": reason},
 3571|         )
 3572|         return True

### config_layer.crt_engine_v2:ExecutionEngine.close_unconfirmed  (src/config_layer/crt_engine_v2.py:2884-2907)
 2884|     def close_unconfirmed(self, trade: Trade, exit_price: float) -> str:
 2885|         """[entry-chain 2026-10-01, entry_semantics="resting_order"] Flatten a resting order whose
 2886|         setup was NOT confirmed (soft-confirmation timed out, or an approved setup failed a
 2887|         session / zone / parent-bias / objective / shadow filter).
 2888| 
 2889|         The order filled at the RETEST close and has lived through the confirmation window; an
 2890|         unconfirmed setup is therefore closed at the bar's own CLOSE, exactly like
 2891|         `close_timeout` -- a deadline/decision is not a level the market quoted, so there is no
 2892|         price to book other than the close. A runner that already banked its TP1 partial keeps it
 2893|         and only the open leg is closed here (same accounting as `close_timeout`).
 2894|         """
 2895|         if trade.status not in ("OPEN", "TP1"):
 2896|             return "UNCHANGED"
 2897|         pnl_direction = 1 if trade.direction == Direction.LONG else -1
 2898|         if trade.status == "TP1":
 2899|             runner_pnl = 0.5 * pnl_direction * (exit_price - trade.entry_price)
 2900|             trade.pnl = trade.partial_pnl + runner_pnl
 2901|         else:
 2902|             trade.pnl = pnl_direction * (exit_price - trade.entry_price)
 2903|         trade.status = "UNCONFIRMED"
 2904|         self.log.info(
 2905|             f"Trade UNCONFIRMED | {trade.id} | close={exit_price:.5f} PnL={trade.pnl:.5f}"
 2906|         )
 2907|         return "UNCONFIRMED"

### config_layer.htf_state:activation_allows  (src/config_layer/htf_state.py:145-151)
  145| def activation_allows(status: ObjectiveStatus, mode: str) -> bool:
  146|     if mode != "allow_exists_only":
  147|         raise ValueError(
  148|             f"objective_gate.mode={mode!r} is not implemented "
  149|             "(only 'allow_exists_only' exists)"
  150|         )
  151|     return status is ObjectiveStatus.EXISTS

### config_layer.crt_engine_v2:CRTEngine._record_accepted  (src/config_layer/crt_engine_v2.py:3599-3655)
 3599|     def _record_accepted(self, candle: Candle, trade: Trade, effective_s: float,
 3600|                          shadow_ctx: dict, shadow_disp_br: float, action: dict) -> None:
 3601|         """Candidate ACCEPTED telemetry, the RETEST_REPLAY row and the Phase-3b temporal integrity
 3602|         events -- extracted VERBATIM from the legacy open path so the resting-order confirm path
 3603|         records exactly the same facts, in the same order, from one copy."""
 3604|         # [TELEMETRY] Close candidate as ACCEPTED — Phase 4b: include shadow_context; Phase 3:
 3605|         # candle_ts + trade_id so the ACCEPTED row resolves to the frozen PK and
 3606|         # joins to trades.csv / L8; the returned candidate_id rides on `action`
 3607|         # so the runner can stamp trades.csv.candidate_id (chain invariant 4/5).
 3608|         _acc_cid = self.telemetry.on_candidate_accepted(
 3609|             candle.index,
 3610|             score_at_approval=effective_s,
 3611|             candle_ts=candle.timestamp,
 3612|             trade_id=trade.id,
 3613|             shadow_context=shadow_ctx if self.state._came_from_shadow else {},
 3614|             shadow_displacement_br=shadow_disp_br,
 3615|         )
 3616|         if _acc_cid is not None:
 3617|             action["candidate_id"] = _acc_cid
 3618|         self._emit_retest_replay(candle, effective_s, accepted=True, reject_reason=None)
 3619| 
 3620|         # ── Phase 3b: Temporal integrity events ───────────────────
 3621|         _struct_age = candle.index - self.state._expansion_entry_idx
 3622| 
 3623|         # TEMPORAL_PARADOX (CRITICAL): last-resort guard — trade opened
 3624|         # after TTL should have expired. If this fires, the TTL check
 3625|         # has a gap (e.g. RETEST priority override let a stale trade through).
 3626|         if (self.config.max_expansion_age_candles > 0
 3627|                 and _struct_age > self.config.max_expansion_age_candles):
 3628|             emit_integrity_event(
 3629|                 "TEMPORAL_PARADOX", "CRITICAL", "crt_engine",
 3630|                 {
 3631|                     "candidate_id":  f"CAND-{self.state._expansion_entry_idx}",
 3632|                     "structure_age": _struct_age,
 3633|                     "max_allowed":   self.config.max_expansion_age_candles,
 3634|                     "shadow_used":   self.state._came_from_shadow,
 3635|                     "candle_index":  candle.index,
 3636|                 },
 3637|             )
 3638|             # Note: trade is NOT cancelled here — RETEST > EXPIRED by design.
 3639|             # TEMPORAL_PARADOX is informational: it shows TTL was overridden
 3640|             # by a valid retest. Investigate if count > 0 after production run.
 3641| 
 3642|         # TEMPORAL_STALE_WIN (WARNING): trade opened from expansion older than
 3643|         # P95 (342 candles). Trade still executes — this labels it for training.
 3644|         _warn_age = self.config.expansion_age_warn_candles
 3645|         if _warn_age > 0 and _struct_age > _warn_age:
 3646|             emit_integrity_event(
 3647|                 "TEMPORAL_STALE_WIN", "WARNING", "crt_engine",
 3648|                 {
 3649|                     "candidate_id":   f"CAND-{self.state._expansion_entry_idx}",
 3650|                     "structure_age":  _struct_age,
 3651|                     "warn_threshold": _warn_age,
 3652|                     "shadow_used":    self.state._came_from_shadow,
 3653|                     "candle_index":   candle.index,
 3654|                 },
 3655|             )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:CRTEngine._emit_retest_replay  src/config_layer/crt_engine_v2.py:3398  `def _emit_retest_replay(self, candle: "Candle", score: float, *,`  - [S0 telemetry, emit-only] Record a TERMINAL RETEST->EXECUTION decision (selected or
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- config_layer.crt_engine_v2:TelemetryCollector.on_candidate_accepted  src/config_layer/crt_engine_v2.py:715  `def on_candidate_accepted(`  - Called when TRADE_OPENED fires — candidate lifecycle ends as ACCEPTED.
TRIVIAL (omitted, <= 4 lines): ExecutionEngine._next_id, ExecutionEngine.open_trade, TelemetryCollector.active_candidate_id

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.record[3]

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


============================== PACKET A-0020 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0020 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTEngine.initialise_range -> RangeDetector.detect_htf_range [i] -> RangeDetector.detect_m15_structural_range -> from_child_window -> RangeDetector.compute_atr [i] -> BarStructureEmitter.note_parent_closed [i] -> TradeJournal.observe_open_bar [i] -> CRTBarDriver.gap_reset [i]
- Called from: config_layer.crt_engine_v2:CRTEngine.process_candle, identity.certify:run_certification, research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.__init__, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features, research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_engine_v2:CRTEngine.initialise_range  (src/config_layer/crt_engine_v2.py:3252-3271)
 3252|     def initialise_range(
 3253|         self, candles: list[Candle], htf_candle_id: str, session: str
 3254|     ) -> None:
 3255|         # B2 (2026-07-24): seed-candle indices come from the loader's ingestion stamp (the single
 3256|         # ingestion authority). The former `if c.index == 0: c.index = i` re-stamp is REMOVED — it
 3257|         # depended on the loader leaving `index` at 0 as an "unstamped" sentinel, a fragile cross-
 3258|         # module coupling. For the one-time seed window (initialise_range runs exactly once, first
 3259|         # HTF range) the loader's global 0-based index equals the old enumerate position, so this
 3260|         # is behaviour-preserving; the spine still re-stamps via process_candle.
 3261|         # A defensive fallback covers callers that build Candles WITHOUT the loader (research
 3262|         # scripts, tests) and leave the default index=0 across the whole list.
 3263|         if all(c.index == 0 for c in candles):
 3264|             for i, c in enumerate(candles):
 3265|                 c.index = i
 3266|         self.state.active_range = self.detector.detect_htf_range(candles, htf_candle_id, session)
 3267|         self.state.atr_abs = self.detector.compute_atr(candles, self.config.atr_period)
 3268|         # [PATCH 1] Bounded buffer
 3269|         cap = self._buffer_cap
 3270|         self.candle_buffer = candles[-cap:]
 3271|         self.state.current_candle_index = len(candles) - 1

### config_layer.crt_engine_v2:RangeDetector.detect_m15_structural_range  (src/config_layer/crt_engine_v2.py:935-949)
  935|     def detect_m15_structural_range(
  936|         self, candles: list[Candle], clock_id: str, session: str
  937|     ) -> Range:
  938|         """Build the M15 structural liquidity range (sweep envelope).
  939| 
  940|         ``clock_id`` is the HTFBuilder reset-clock tag, not a claim that
  941|         this envelope equals that count window. Geometry is delegated to
  942|         ``m15_structural_range.from_child_window`` (max high / min low).
  943|         """
  944|         r = _m15_range_from_children(candles, clock_id, session)
  945|         self.log.info(
  946|             f"M15-SLR | H={r.h_ref:.5f} L={r.l_ref:.5f} EQ={r.equilibrium:.5f} "
  947|             f"Session={session} clock={clock_id} n={r.child_count}"
  948|         )
  949|         return r

### config_layer.m15_structural_range:from_child_window  (src/config_layer/m15_structural_range.py:70-93)
   70| def from_child_window(
   71|     candles: list,
   72|     clock_id: str,
   73|     session: str = "UNKNOWN",
   74|     formed_at: datetime | None = None,
   75| ) -> M15StructuralLiquidityRange:
   76|     """Build the envelope from a child-candle list. Same identities as the
   77|     former ``RangeDetector.detect_htf_range`` body: h=max high, l=min low,
   78|     eq=(h+l)/2. Callers choose *which* children; this function does not.
   79|     """
   80|     if not candles:
   81|         raise ValueError("M15 structural liquidity range requires at least one child candle")
   82|     h_ref = max(c.high for c in candles)
   83|     l_ref = min(c.low for c in candles)
   84|     ts = formed_at if formed_at is not None else candles[-1].timestamp
   85|     return M15StructuralLiquidityRange(
   86|         h_ref=h_ref,
   87|         l_ref=l_ref,
   88|         equilibrium=(h_ref + l_ref) / 2,
   89|         formed_at=ts,
   90|         htf_candle_id=clock_id,
   91|         session=session,
   92|         child_count=len(candles),
   93|     )

### config_layer.crt_engine_v2:RangeDetector.compute_atr  (src/config_layer/crt_engine_v2.py:957-970)
  957|     def compute_atr(self, candles: list[Candle], period: int) -> float:
  958|         if len(candles) < 2:
  959|             return 0.0
  960|         trs = []
  961|         for i in range(1, len(candles)):
  962|             prev_close = candles[i - 1].close
  963|             tr = max(
  964|                 candles[i].high - candles[i].low,
  965|                 abs(candles[i].high - prev_close),
  966|                 abs(candles[i].low  - prev_close),
  967|             )
  968|             trs.append(tr)
  969|         window = trs[-period:] if len(trs) >= period else trs
  970|         return sum(window) / len(window)

### runtime.bar_structure_snapshot:BarStructureEmitter.note_parent_closed  (src/runtime/bar_structure_snapshot.py:431-438)
  431|     def note_parent_closed(self, closed: bool) -> None:
  432|         """Record whether a parent candle closed on this bar.
  433| 
  434|         `BacktestRunner` discards `ParentCRTFeed.push`'s return value; this captures it so the
  435|         record can distinguish "the parent state changed on this bar" from "it is unchanged and
  436|         carried forward". Purely a note — nothing reads it back into a decision.
  437|         """
  438|         self._parent_closed_this_bar = bool(closed)

### runtime.backtest_v2:TradeJournal.observe_open_bar  (src/runtime/backtest_v2.py:1190-1217)
 1190|     def observe_open_bar(self, candle: "Candle") -> None:
 1191|         """[Metrics V2 — Layer A] Update the open trade's path stats from ONE bar.
 1192| 
 1193|         OBSERVATION-ONLY — must never read or alter exit/SL/TP state (the engine
 1194|         owns the governing intrabar_fixed exit). No-lookahead: uses only this bar's
 1195|         high/low. The caller invokes it once per candle for bars strictly after
 1196|         entry (the entry bar opens later in its own iteration) and including the
 1197|         exit bar (which closes later in its iteration) — so MFE/MAE span the exact
 1198|         same bar range as research.measurement.forward_walk (the oracle).
 1199|         """
 1200|         rec = self.open_trade
 1201|         if rec is None:
 1202|             return
 1203|         p = rec.path
 1204|         p.bars_observed += 1
 1205|         entry = rec.entry_price_raw
 1206|         if rec.direction == "LONG":
 1207|             fav = candle.high - entry
 1208|             adv = candle.low - entry
 1209|         else:
 1210|             fav = entry - candle.low
 1211|             adv = entry - candle.high
 1212|         if fav > p.mfe_price:               # floored at 0 (mfe_price starts 0.0)
 1213|             p.mfe_price = fav
 1214|             p.bars_to_peak = p.bars_observed
 1215|         if adv < p.mae_price:               # capped at 0 (mae_price starts 0.0)
 1216|             p.mae_price = adv
 1217|             p.bars_to_trough = p.bars_observed

### runtime.crt_bar_driver:CRTBarDriver.gap_reset  (src/runtime/crt_bar_driver.py:360-373)
  360|     def gap_reset(self, candle: Candle,
  361|                   before_reset: Optional[Callable[[str], None]] = None) -> bool:
  362|         """[G4] Gap detection and the engine reset it forces. Returns True when it fired.
  363| 
  364|         `before_reset(reason)` runs between detection and the reset: the backtest closes its
  365|         own journal trade there (it needs the engine's active trade, which the reset clears).
  366|         """
  367|         fired, reason = self.gap_detector.check(candle)
  368|         if fired:
  369|             if before_reset is not None:
  370|                 before_reset(reason)
  371|             engine = self.engine
  372|             engine.sm.reset_to_range(engine.state, reason, candle, engine.ev_log)
  373|         return fired
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:StateMachine.reset_to_range  src/config_layer/crt_engine_v2.py:2022  `def reset_to_range(`
TRIVIAL (omitted, <= 4 lines): RangeDetector.detect_htf_range

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.check[4]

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


============================== PACKET A-0021 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0021 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTEngine.set_founding_map -> ConstructionTraceEmitter.new_gate_hooks [i] -> CRTBaselineTraceHooks.__init__ -> LayerTraceEmitter.emit_not_reached_once [i] -> LayerTraceEmitter._write -> LayerTraceEmitter.flush -> CRTBarDriver.advance [i] -> HTFBuilder.seed_candles [i]
- Called from: identity.certify:run_certification, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features, research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels, research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars, runtime.backtest_v2:BacktestRunner.run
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
### config_layer.crt_engine_v2:CRTEngine.set_founding_map  (src/config_layer/crt_engine_v2.py:3287-3297)
 3287|     def set_founding_map(self, founding_map: dict) -> None:
 3288|         """Mode C (decider="resolver"): install the resolver's founding rows.
 3289| 
 3290|         ``founding_map`` is ``{bar timestamp isoformat: row}`` from
 3291|         ``charts.resolver_overlay.load_founding_map``; each row carries ``direction``
 3292|         ("LONG"/"SHORT"/"NONE"), ``h_ref``, ``l_ref`` and the ``sweep_ts`` /
 3293|         ``displacement_ts`` timestamps. It is run input (like the corpus), not a Setup key.
 3294|         """
 3295|         if self.decider != "resolver":
 3296|             raise ValueError("set_founding_map is only meaningful with decider='resolver'")
 3297|         self._founding_map = founding_map

### runtime.crt_construction_trace:ConstructionTraceEmitter.new_gate_hooks  (src/runtime/crt_construction_trace.py:276-290)
  276|     def new_gate_hooks(self):
  277|         """A fresh `CRTBaselineTraceHooks`, or None if `record_engine_gates` is false.
  278| 
  279|         Caller attaches the result to `engine.baseline_trace` and toggles `.enabled` per bar
  280|         (mirrors the established pattern in `scripts/analysis/xauusd_crt_baseline_trace.py`).
  281|         A caller that never calls this and never attaches anything is unaffected — the engine's
  282|         own `self.baseline_trace` defaults to None regardless of this module's existence.
  283|         """
  284|         if not self.cfg.record_engine_gates:
  285|             return None
  286|         from runtime.crt_baseline_trace import CRTBaselineTraceHooks
  287| 
  288|         hooks = CRTBaselineTraceHooks()
  289|         hooks.enabled = True
  290|         return hooks

### runtime.crt_baseline_trace:CRTBaselineTraceHooks.__init__  (src/runtime/crt_baseline_trace.py:91-104)
   91|     def __init__(self) -> None:
   92|         self.enabled: bool = False
   93|         self._guard_order: int = 0
   94|         self.guards: list[GuardRec] = []
   95|         self.events_at_start: int = 0
   96|         self.state_before: Optional[str] = None
   97|         self.state_after: Optional[str] = None
   98|         self.snapshot_before: dict = {}
   99|         self.snapshot_after: dict = {}
  100|         self.action: dict = {}
  101|         self.crt_inputs: list[dict] = []
  102|         self.config_reads: list[dict] = []
  103|         self.warnings: list[str] = []
  104|         self.exceptions: list[str] = []

### runtime.layer_trace:LayerTraceEmitter.emit_not_reached_once  (src/runtime/layer_trace.py:276-297)
  276|     def emit_not_reached_once(self, *, layer: str, module: str, note: str) -> None:
  277|         """One run-scoped row (bar_idx=-1) recording that a layer/plane was never reached on this
  278|         rail — e.g. L7 on the backtest rail (module docstring). Distinguishes "this plane does not
  279|         exist on this rail" from "this bar had nothing to say about it"."""
  280|         if not self.cfg.enabled:
  281|             return
  282|         rec = OrderedDict(self._identity)
  283|         rec["trace_id"] = f"{self.run_id}:RUN_SCOPED"
  284|         rec["span_id"] = f"{self.run_id}:RUN_SCOPED:{layer}"
  285|         rec["bar_idx"] = -1
  286|         rec["bar_ts"] = None
  287|         rec["trade_id"] = None
  288|         rec["emitted_by"] = EMITTED_BY
  289|         rec["plane"] = LAYER_PLANE[layer]
  290|         rec["layer"] = layer
  291|         rec["module"] = module
  292|         rec["status"] = "NOT_REACHED"
  293|         rec["input_hash"] = None
  294|         rec["output_hash"] = None
  295|         rec["artifact_path"] = None
  296|         rec["note"] = note
  297|         self._write(rec)

### runtime.layer_trace:LayerTraceEmitter.flush  (src/runtime/layer_trace.py:305-312)
  305|     def flush(self) -> None:
  306|         if not self._buffer:
  307|             return
  308|         self._path.parent.mkdir(parents=True, exist_ok=True)
  309|         with self._path.open("a", encoding="utf-8", newline="\n") as fh:
  310|             for rec in self._buffer:
  311|                 fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
  312|         self._buffer.clear()

### runtime.crt_bar_driver:CRTBarDriver.advance  (src/runtime/crt_bar_driver.py:321-358)
  321|     def advance(self, candle: Candle) -> str:
  322|         """Clock the bar in. Returns WARMUP, INIT or READY; only READY bars reach the engine."""
  323|         engine = self.engine
  324|         self.candle_idx += 1
  325|         self.htf.push(candle)
  326|         self.parent_closed = None
  327|         if self.parent_feed is not None:
  328|             self.parent_closed = self.parent_feed.push(candle)
  329|         # [Phase 0b] Update HTF window position counter
  330|         if self.htf.current_htf_id != self._prev_htf_id:
  331|             self.htf_pos       = 1
  332|             self._prev_htf_id  = self.htf.current_htf_id
  333|             self.htf_remaining = self._htf_candles_per_range - 1
  334|         else:
  335|             self.htf_pos      += 1
  336|             self.htf_remaining = max(0, self.htf_remaining - 1)
  337|         engine.state.htf_remaining_candles = self.htf_remaining
  338|         engine.state.htf_window_candles = self._htf_candles_per_range   # CH-timeframe-ssot-v2
  339|         engine.state.bar_minutes = self._bar_minutes   # CH-timeframe-ssot-v1: declared bar size
  340|         engine.telemetry.bar_minutes = self._bar_minutes
  341| 
  342|         # ── Warmup ─────────────────────────────────────────────
  343|         if not self.warmup_done:
  344|             if self.candle_idx < self._warmup_candles:
  345|                 return WARMUP
  346|             self.warmup_done = True
  347| 
  348|         # ── Initialise ─────────────────────────────────────────
  349|         if not self.initialised:
  350|             if self.htf.seed_candles():
  351|                 # `session_label` is the CRT-engine session LABEL, not the canonical feature
  352|                 # `session` (FM-052, int8). Distinct quantity, distinct type.
  353|                 session_label = self._session_fn(candle.timestamp)
  354|                 engine.initialise_range(self.htf.seed_candles(), self.htf.current_htf_id, session_label)
  355|                 self.initialised = True
  356|                 self._log.info(f"  Engine init @ candle {self.candle_idx} | HTF={self.htf.current_htf_id}")
  357|             return INIT
  358|         return READY
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
TRIVIAL (omitted, <= 4 lines): LayerTraceEmitter._write, HTFBuilder.seed_candles

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.push[6]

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


============================== PACKET A-0022 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0022 (tier A) - root runtime.crt_bar_driver:CRTBarDriver.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTEngine._begin_confirmation -> CRTEngine._place_resting_order -> CRTEngine._reject_failed_build -> CRTEngine._emit_retest_replay -> TelemetryCollector.on_retest_replay [i] -> ExecutionEngine._derive_trade_intent -> CRTEngine._session_name_at -> ExecutionEngine.build_trade [i]
- Called from: config_layer.crt_engine_v2:CRTEngine._record_accepted, config_layer.crt_engine_v2:CRTEngine.process_candle, scripts.analysis.crt_episode_number_trace:_build_geometry, scripts.analysis.p3c1_build_trade_audit:_build_trade_audited, scripts.analysis.p3c_zone_relax_diag:_process_zone_relax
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
### config_layer.crt_engine_v2:CRTEngine._begin_confirmation  (src/config_layer/crt_engine_v2.py:3487-3514)
 3487|     def _begin_confirmation(self, candle: Candle, action: dict) -> None:
 3488|         """Confirmation service entry for a RETEST the constructor confirmed on this bar.
 3489| 
 3490|         Opens the soft-confirmation window (replaces the binary 5-candle gate) and, under
 3491|         ``resting_order``, places the order at this bar's close. Moved verbatim out of the
 3492|         EXPANSION branch when the dispatch became CRTConstructor.step (B2)."""
 3493|         # One position at a time. After TP1 the state resets to RANGE while the runner (status
 3494|         # TP1) is still live, so construction can confirm a new RETEST during it. Opening the
 3495|         # window here would overwrite state.active_trade and orphan that runner. The live trade
 3496|         # is not ours to flatten; the new setup is refused and reset.
 3497|         _live = self.state.active_trade
 3498|         if _live is not None and _live.status in ("OPEN", "TP1"):
 3499|             self.ev_log.record("CONFIRMATION_FAILED", candle, reason="position_already_live",
 3500|                                metadata={"active_trade": _live.id, "active_status": _live.status})
 3501|             self.sm.reset_to_range(self.state, "position_already_live", candle, self.ev_log)
 3502|             action["action"] = "CONFIRMATION_FAILED"
 3503|             action["state_after"] = self.state.current_state.name
 3504|             return
 3505|         self.state.evaluating_soft_conf = True
 3506|         self.state.soft_conf_candles    = 0
 3507|         self.ev_log.record(
 3508|             "BEGIN_SOFT_CONF", candle,
 3509|             reason="Retest locked — evaluating soft confirmation manifold"
 3510|         )
 3511|         if self.entry_semantics == "resting_order":
 3512|             # [entry-chain] the order fills at THIS bar's close (the retest close); the
 3513|             # soft-confirmation bars that follow are walked for SL/TP.
 3514|             self._place_resting_order(candle, action)

### config_layer.crt_engine_v2:CRTEngine._place_resting_order  (src/config_layer/crt_engine_v2.py:3516-3554)
 3516|     def _place_resting_order(self, candle: Candle, action: dict) -> None:
 3517|         """entry_semantics="resting_order": fill the order at the RETEST close, on the bar that
 3518|         founded the RETEST (called right after BEGIN_SOFT_CONF). The soft-confirmation bars that
 3519|         follow are walked for SL/TP by the trade-management block, which runs before the state
 3520|         machine. No score exists yet, so `build_trade` stamps the floor risk_pct (0.5%); that
 3521|         stamp is not used for sizing (the ledger sizes from backtest.risk_pct_per_trade).
 3522|         """
 3523|         trade = self.executor.build_trade(self.state, self.risk)
 3524|         if trade is None:
 3525|             self._reject_failed_build(candle, 0.0, action)
 3526|             return
 3527|         self.executor.open_trade(trade, candle.timestamp)
 3528|         # [STORY-83.11 §10 Q3d] N counts the entry bar (the RETEST bar for a resting order).
 3529|         trade.open_candle_index = self.state.current_candle_index
 3530|         self.state.active_trade = trade
 3531|         self.ev_log.record(
 3532|             "TRADE_OPENED", candle,
 3533|             direction=trade.direction.value,
 3534|             price=trade.entry_price,
 3535|             metadata={
 3536|                 "id": trade.id,
 3537|                 "session_name": self._session_name_at(candle),
 3538|                 "S_score": None,   # the order is placed before any confirmation score exists
 3539|                 "sl": trade.sl_price,
 3540|                 "tp1": trade.tp1_price,
 3541|                 "tp2": trade.tp2_price,
 3542|                 "risk_pct": trade.risk_pct,
 3543|                 "entry_semantics": "resting_order",
 3544|             },
 3545|         )
 3546|         action["action"]       = "TRADE_OPENED"
 3547|         action["trade_id"]     = trade.id
 3548|         action["risk_pct"]     = trade.risk_pct
 3549|         action["live_metrics"] = self.get_live_metrics()
 3550|         # The candidate lifecycle stays open until approval (ACCEPTED) or a reset; the trade row
 3551|         # still carries its candidate_id from the bar it fills on.
 3552|         _cid = self.telemetry.active_candidate_id()
 3553|         if _cid is not None:
 3554|             action["candidate_id"] = _cid

### config_layer.crt_engine_v2:CRTEngine._reject_failed_build  (src/config_layer/crt_engine_v2.py:3574-3597)
 3574|     def _reject_failed_build(self, candle: Candle, score: float, action: dict) -> None:
 3575|         """`build_trade` refused an otherwise-approved setup: record why, count it, reset.
 3576| 
 3577|         The state used to be left in EXECUTION with no trade, no event and no reset (the engine
 3578|         then idled until the next HTF reset) and the run summary reported 0 rejected -- a silent
 3579|         gap (same class as F-079/F-083/F-102). The refusal reason is `last_build_attempt.reason`.
 3580|         """
 3581|         attempt = self.executor.last_build_attempt
 3582|         reason = attempt.reason if attempt is not None and attempt.reason else "unknown"
 3583|         self.ev_log.record(
 3584|             "TRADE_BUILD_REJECTED", candle,
 3585|             reason=f"build_trade refused: {reason}",
 3586|             metadata={
 3587|                 "build_reason": reason,
 3588|                 "computed_sl": attempt.computed_sl if attempt is not None else None,
 3589|                 "entry": attempt.entry if attempt is not None else None,
 3590|             },
 3591|         )
 3592|         # Telemetry BEFORE reset_to_range -- the reset nulls the geometry this record needs.
 3593|         self._emit_retest_replay(candle, score, accepted=False, reject_reason="BUILD_REJECTED")
 3594|         self.sm.reset_to_range(self.state, f"trade_build_rejected:{reason}", candle, self.ev_log)
 3595|         action["action"] = "TRADE_BUILD_REJECTED"
 3596|         action["reason"] = f"trade_build_rejected:{reason}"
 3597|         action["state_after"] = self.state.current_state.name

### config_layer.crt_engine_v2:CRTEngine._emit_retest_replay  (src/config_layer/crt_engine_v2.py:3398-3442)
 3398|     def _emit_retest_replay(self, candle: "Candle", score: float, *,
 3399|                             accepted: bool, reject_reason: Optional[str]) -> None:
 3400|         """[S0 telemetry, emit-only] Record a TERMINAL RETEST->EXECUTION decision (selected or
 3401|         rejected) so the offline selection-effect study (scripts/research/phase_s_selection_effect.py)
 3402|         can compare selected vs rejected retests. Behavior-neutral: appends ONLY to the off-spine
 3403|         RETEST_REPLAY telemetry (never the trades ledger, never a decision/state change). Defensive —
 3404|         any field error is swallowed so telemetry can never affect the trading path."""
 3405|         # EPIC-84: fields read strictly. Every call site is a terminal RETEST->EXECUTION
 3406|         # decision, so the RETEST guard guarantees displacement/retest candles and the cache.
 3407|         # The old getattr/`if ... else 0.0` fallbacks could only fabricate values; a failure is
 3408|         # now LOGGED (telemetry still never affects the trading path).
 3409|         try:
 3410|             st = self.state
 3411|             disp = st.displacement_candle
 3412|             rt = st.retest_candle
 3413|             self.telemetry.on_retest_replay(
 3414|                 candle_index=candle.index,
 3415|                 timestamp=str(candle.timestamp),
 3416|                 direction=(1 if st.direction == Direction.LONG else -1),
 3417|                 entry=float(rt.close),
 3418|                 disp_low=float(disp.low),
 3419|                 disp_high=float(disp.high),
 3420|                 # NOTE the attribute is `atr_abs` (absolute price units), not `atr` — the
 3421|                 # canonical FM-041 `atr` is close-relative. A string-based getattr with a 0.0
 3422|                 # default silently returned 0.0 here after the rename; kept explicit so a future
 3423|                 # rename fails loudly at the attribute rather than degrading telemetry to zero.
 3424|                 # Direct attribute access — no `or` default. `atr_abs` is a non-optional
 3425|                 # EngineState float field, so a fallback here could only ever MASK a rename
 3426|                 # (which is exactly how the old getattr(st, "atr", 0.0) silently zeroed this
 3427|                 # telemetry). No silent fallback.
 3428|                 atr=float(st.atr_abs),
 3429|                 sl_atr_buffer=float(self.config.sl_atr_buffer),
 3430|                 tp1_mult=float(self.config.tp1_atr_multiplier),
 3431|                 tp2_mult=float(self.config.tp2_atr_multiplier),
 3432|                 # EngineState has NO `intent` attribute: the old getattr(st, "intent", "")
 3433|                 # recorded "" on every RETEST_REPLAY row. The intent is the one build_trade
 3434|                 # derives from the RETEST cache.
 3435|                 intent=self.executor._derive_trade_intent(
 3436|                     st.cached_features, self.config.breakout_disp_threshold, st.direction),
 3437|                 score=float(score),
 3438|                 accepted=accepted,
 3439|                 reject_reason=reject_reason,
 3440|             )
 3441|         except Exception as _replay_err:
 3442|             self.log.warning(f"RETEST_REPLAY telemetry skipped: {_replay_err!r}")

### config_layer.crt_engine_v2:TelemetryCollector.on_retest_replay  (src/config_layer/crt_engine_v2.py:799-843)
  799|     def on_retest_replay(
  800|         self,
  801|         *,
  802|         candle_index: int,
  803|         timestamp: str,
  804|         direction: int,
  805|         entry: float,
  806|         disp_low: float,
  807|         disp_high: float,
  808|         atr: float,
  809|         sl_atr_buffer: float,
  810|         tp1_mult: float,
  811|         tp2_mult: float,
  812|         intent: str,
  813|         score: float,
  814|         accepted: bool,
  815|         reject_reason: Optional[str],
  816|     ) -> None:
  817|         """Additive, measure-only telemetry for the execution-planner replay experiment.
  818| 
  819|         Records a retest decision point's geometry + intent + score + accept/reject so the
  820|         offline experiment (scripts/research/execution_planner_replay.py) can reconstruct
  821|         structure-vs-vanilla SL/TP and run the 2x2 attribution. OFF-SPINE: there is no
  822|         production caller, so _retest_replay_records stays empty in normal backtests and
  823|         flush() output is unchanged (replay determinism + ledger byte-identity preserved).
  824|         Explicit signature (not **kwargs) so the schema is self-documenting and a future
  825|         field change fails loudly. Mirrors on_decision_distance.
  826|         """
  827|         self._retest_replay_records.append({
  828|             "kind":          "RETEST_REPLAY",
  829|             "candle_index":  candle_index,
  830|             "timestamp":     timestamp,
  831|             "direction":     direction,
  832|             "entry":         entry,
  833|             "disp_low":      disp_low,
  834|             "disp_high":     disp_high,
  835|             "atr":           atr,
  836|             "sl_atr_buffer": sl_atr_buffer,
  837|             "tp1_mult":      tp1_mult,
  838|             "tp2_mult":      tp2_mult,
  839|             "intent":        intent,
  840|             "score":         score,
  841|             "accepted":      accepted,
  842|             "reject_reason": reject_reason,
  843|         })

### config_layer.crt_engine_v2:ExecutionEngine._derive_trade_intent  (src/config_layer/crt_engine_v2.py:2588-2619)
 2588|     def _derive_trade_intent(inputs: dict, breakout_disp_threshold: float,
 2589|                              direction: "Direction") -> str:
 2590|         """Classify trade intent for TP1 multiplier selection (EPIC-84 A3b).
 2591| 
 2592|         All seven INTENT_INPUT_KEYS are read strictly (a missing key raises KeyError): the engine
 2593|         supplies them from its RETEST cache, which now carries the three canonical bar features
 2594|         it used to lack (sweep_detected / candles_since_sweep / momentum_score). The legacy
 2595|         retest_depth / disp_strength / disp_str aliases are gone; a caller holding other
 2596|         quantities (the oracle's pipeline proxies) maps them explicitly at its own call site.
 2597| 
 2598|         Pullback is DIRECTION-AWARE (user decision 2026-09-28): the RETEST bar's momentum must
 2599|         point in the trade's direction (LONG > 0, SHORT < 0). Before A3b the three keys were
 2600|         never supplied, so pullback was unreachable and liq_sweep rested on double_sweep alone.
 2601|         """
 2602|         if direction == Direction.LONG:
 2603|             sign = 1.0
 2604|         elif direction == Direction.SHORT:
 2605|             sign = -1.0
 2606|         else:
 2607|             raise ValueError(f"_derive_trade_intent needs LONG or SHORT, got {direction!r}")
 2608|         if bool(inputs["sweep_detected"]) or bool(inputs["double_sweep"]):
 2609|             return "liq_sweep"
 2610|         rd = float(inputs["displacement_retrace"])
 2611|         csr = int(inputs["candles_since_sweep"])
 2612|         mom = float(inputs["momentum_score"])
 2613|         if 0.3 <= rd <= 0.7 and csr <= 5 and mom * sign > 0:
 2614|             return "pullback"
 2615|         body = float(inputs["body_ratio"])
 2616|         disp = float(inputs["displacement_atr_ratio"])
 2617|         if body > 0.6 and disp > breakout_disp_threshold:
 2618|             return "breakout"
 2619|         return "reversal"

### config_layer.crt_engine_v2:CRTEngine._session_name_at  (src/config_layer/crt_engine_v2.py:3446-3471)
 3446|     def _session_name_at(self, candle: Candle) -> str:
 3447|         """Session label for `candle` under the declared session basis -- a verbatim extraction of
 3448|         the soft-confirmation session filter so the resting-order open event reuses the one
 3449|         resolution instead of a second copy.
 3450| 
 3451|         CH-corpus-clock-contract-v1: self.config.session_windows is authored in UTC (see
 3452|         CRTConfig.session_windows's own "(UTC)" comment) and candle.timestamp is canonical UTC
 3453|         (the corpus SSOT normalized the source clock once), so they are compared directly. (F-066
 3454|         history: before the clock contract the timestamp was broker-server time and a
 3455|         `session_timestamp_basis` switch converted it here; that key is retired.)
 3456|         """
 3457|         _sess_name = "OFF_SESSION"
 3458|         if self._exchange_windows is not None:
 3459|             # [K23 F2] exact per-date exchange windows; first declared match wins
 3460|             # (so a London/NY overlap resolves to the earlier-declared session).
 3461|             from features.broker_clock import exchange_sessions_at as _esa
 3462|             _hits = _esa(candle.timestamp, self._exchange_windows)
 3463|             if _hits:
 3464|                 _sess_name = _hits[0]
 3465|         else:
 3466|             _ts_time = candle.timestamp.time()   # canonical UTC vs UTC-authored windows
 3467|             for _name, (_start, _end) in self.config.session_windows.items():
 3468|                 if _start <= _ts_time <= _end:
 3469|                     _sess_name = _name
 3470|                     break
 3471|         return _sess_name

### config_layer.crt_engine_v2:ExecutionEngine.build_trade  (src/config_layer/crt_engine_v2.py:2621-2765)
 2621|     def build_trade(
 2622|         self, state: EngineState, risk_engine: Optional[UltronRiskEngine] = None
 2623|     ) -> Optional[Trade]:
 2624|         self.last_build_attempt = None
 2625|         if state.active_range is None or state.sweep_event is None:
 2626|             self.log.error("Cannot build trade: missing range or sweep.")
 2627|             self._remember_build("REJECTED", "missing_range_or_sweep", None, None, None)
 2628|             return None
 2629| 
 2630|         rng       = state.active_range
 2631|         direction = state.direction
 2632| 
 2633|         atr = state.atr_abs
 2634|         entry = state.retest_candle.close
 2635| 
 2636|         # ── SL anchored to displacement candle extreme ────────────────────────
 2637|         # The displacement candle is the structural event that created the move.
 2638|         # It doesn't drift with HTF range refreshes (unlike sweep_event.price or
 2639|         # active_range boundaries which update every 16 candles).
 2640|         # CRT doctrine: SL beyond the displacement candle = trade is structurally invalid.
 2641|         if state.displacement_candle is None:
 2642|             self.log.error("Cannot build trade: no displacement candle.")
 2643|             self._remember_build("REJECTED", "missing_displacement", None, entry, direction)
 2644|             return None
 2645| 
 2646|         if self.sl_anchor == "sweep_extreme":
 2647|             # [K23 F3] Stop where the sweep idea is invalidated: beyond the swept wick extreme.
 2648|             if state.sweep_event is None or direction not in (Direction.LONG, Direction.SHORT):
 2649|                 self.log.error("Cannot build trade: sweep_extreme anchor needs a sweep event.")
 2650|                 self._remember_build("REJECTED", "missing_sweep_extreme", None, entry, direction)
 2651|                 return None
 2652|         elif direction not in (Direction.LONG, Direction.SHORT):
 2653|             self.log.error("Cannot build trade: direction NONE.")
 2654|             self._remember_build("REJECTED", "invalid_direction", None, entry, direction)
 2655|             return None
 2656|         # [Phase-2] TP levels anchored to actual risk distance (1R and 2R): the risk distance is
 2657|         # computed AFTER sl is set so it is always consistent. The stop arithmetic itself lives in
 2658|         # `stop_price` (entry-chain 2026-10-01) so the RETEST stop guard reads the SAME formula
 2659|         # this method trades -- one authority, no second copy.
 2660|         sl = self.stop_price(state)
 2661| 
 2662|         # ── Inverted SL guard ──────────────────────────────────────────────
 2663|         # Rejects when SL lands on the wrong side of entry — happens when the
 2664|         # sweep is extremely close to the range boundary, making risk_distance
 2665|         # near-zero and position_size overflow to catastrophic levels.
 2666|         if direction == Direction.LONG and sl >= entry:
 2667|             self.log.warning(
 2668|                 f"Trade REJECTED: inverted SL on LONG "
 2669|                 f"(entry={entry:.5f} sl={sl:.5f} sweep={state.sweep_event.price:.5f})"
 2670|             )
 2671|             self._remember_build("REJECTED", "inverted_sl_long", sl, entry, direction)
 2672|             return None
 2673|         if direction == Direction.SHORT and sl <= entry:
 2674|             self.log.warning(
 2675|                 f"Trade REJECTED: inverted SL on SHORT "
 2676|                 f"(entry={entry:.5f} sl={sl:.5f} sweep={state.sweep_event.price:.5f})"
 2677|             )
 2678|             self._remember_build("REJECTED", "inverted_sl_short", sl, entry, direction)
 2679|             return None
 2680| 
 2681|         # [Phase-2] Anchor TP1 and TP2 to actual risk distance (R-multiples)
 2682|         # TP1 uses per-intent multiplier; TP2 uses tp2_atr_multiplier (default 2R).
 2683|         risk_dist  = abs(entry - sl)
 2684|         if state.cached_features is None:
 2685|             self.log.error("Cannot build trade: no cached RETEST features.")
 2686|             self._remember_build("REJECTED", "missing_cached_features", None, entry, direction)
 2687|             return None
 2688|         _intent    = self._derive_trade_intent(
 2689|             state.cached_features, self.config.breakout_disp_threshold, direction
 2690|         )
 2691|         _tp1_key   = f"tp1_atr_multiplier_{_intent}"
 2692|         _tp1_mult  = getattr(self.config, _tp1_key)   # every intent has a declared CRTConfig field
 2693|         _tp2_mult  = self.config.tp2_atr_multiplier
 2694|         if direction == Direction.LONG:
 2695|             tp1 = entry + _tp1_mult * risk_dist
 2696|             tp2 = entry + _tp2_mult * risk_dist
 2697|         else:
 2698|             tp1 = entry - _tp1_mult * risk_dist
 2699|             tp2 = entry - _tp2_mult * risk_dist
 2700| 
 2701|         # [STORY-83.11 §3.2 key 2 / §3.4 key 2] structural_tp2: TP2 = the opposite side of the
 2702|         # range frozen at build time (§10 Q2c — `rng` is already bound above, the same object
 2703|         # ResetLogic protects from a reset on an open trade). TP1 is UNCHANGED (§10 Q2a — only
 2704|         # TP2 moves). No inverted-TP guard exists for `fixed_r`'s TP2 today because a fixed
 2705|         # R-multiple can never invert; a structural level CAN (entry already past the opposite
 2706|         # side, or a range narrower than the risk leg) — §10 Q2b: reject rather than clamp or
 2707|         # silently fall back to fixed_r, which would make one label cover two policies.
 2708|         if self.target_policy == "structural_tp2":
 2709|             if direction == Direction.LONG:
 2710|                 _structural_tp2 = rng.h_ref
 2711|                 _inverted = _structural_tp2 <= entry
 2712|                 _too_close = (_structural_tp2 - entry) < risk_dist
 2713|             else:
 2714|                 _structural_tp2 = rng.l_ref
 2715|                 _inverted = _structural_tp2 >= entry
 2716|                 _too_close = (entry - _structural_tp2) < risk_dist
 2717|             if _inverted or _too_close:
 2718|                 _reason = "structural_tp2_inverted" if _inverted else "structural_tp2_too_close"
 2719|                 self.log.warning(
 2720|                     f"Trade REJECTED: {_reason} "
 2721|                     f"(entry={entry:.5f} structural_tp2={_structural_tp2:.5f} "
 2722|                     f"risk_dist={risk_dist:.5f} h_ref={rng.h_ref:.5f} l_ref={rng.l_ref:.5f})"
 2723|                 )
 2724|                 self._remember_build("REJECTED", _reason, sl, entry, direction)
 2725|                 return None
 2726|             tp2 = _structural_tp2
 2727| 
 2728|         # [PATCH: Proportional sizing — priority order]
 2729|         # 1. Gaussian scorer already wrote risk_pct onto the Trade object via runner
 2730|         #    (runner calls engine.state.active_trade.risk_pct = ... before journaling)
 2731|         # 2. Ultron RiskScore is available → use band table
 2732|         # 3. Fallback: minimum viable risk (0.5% — never 0)
 2733|         if state.risk_score and risk_engine:
 2734|             risk_pct = risk_engine.resolve_risk_pct(state.risk_score.final)
 2735|             if risk_pct == 0.0:
 2736|                 risk_pct = 0.005   # floor — score below all bands still gets minimum
 2737|         elif state.risk_score:
 2738|             # No Ultron engine passed but score exists — map linearly
 2739|             raw = state.risk_score.final
 2740|             risk_pct = max(0.005, min(0.015, raw * 0.015))
 2741|         else:
 2742|             risk_pct = 0.005   # warmup / no-score default
 2743| 
 2744|         trade = Trade(
 2745|             id=self._next_id(),
 2746|             direction=direction,
 2747|             entry_price=entry,
 2748|             sl_price=sl,
 2749|             tp1_price=tp1,
 2750|             tp2_price=tp2,
 2751|             risk_pct=risk_pct,
 2752|             runner_active=True,
 2753|             cached_features=state.cached_features,   # persists through state reset
 2754|             displacement_origin=(
 2755|                 float(state.displacement_candle.open)
 2756|                 if state.displacement_candle is not None else None
 2757|             ),                                   # [SEM-021] persists through state reset
 2758|         )
 2759|         self.log.info(
 2760|             f"Trade built | {trade.id} | Dir={direction.value} "
 2761|             f"Entry={entry:.5f} SL={sl:.5f} TP1={tp1:.5f} TP2={tp2:.5f} "
 2762|             f"RR={trade.risk_reward_tp1:.2f} risk_pct={risk_pct:.3f}"
 2763|         )
 2764|         self._remember_build("OPENED", None, sl, entry, direction)
 2765|         return trade
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:StateMachine.reset_to_range  src/config_layer/crt_engine_v2.py:2022  `def reset_to_range(`
- config_layer.crt_engine_v2:CRTEngine.get_live_metrics  src/config_layer/crt_engine_v2.py:4119  `def get_live_metrics(self) -> dict:`  - Return the engine's current live indicator state for execution auditing.
- config_layer.crt_engine_v2:ExecutionEngine.open_trade  src/config_layer/crt_engine_v2.py:2767  `def open_trade(self, trade: Trade, timestamp: datetime) -> None:`
- config_layer.crt_engine_v2:TelemetryCollector.active_candidate_id  src/config_layer/crt_engine_v2.py:698  `def active_candidate_id(self) -> Optional[str]:`  - Id of the candidate whose lifecycle is still open, without closing it. Used by the
- features.broker_clock:exchange_sessions_at  src/features/broker_clock.py:162  `def exchange_sessions_at(`  - Names of every session whose EXCHANGE-local window contains this bar, in declared order.
- config_layer.crt_engine_v2:ExecutionEngine._remember_build  src/config_layer/crt_engine_v2.py:2511  `def _remember_build(`
- config_layer.crt_engine_v2:ExecutionEngine.stop_price  src/config_layer/crt_engine_v2.py:2533  `def stop_price(self, state: EngineState) -> Optional[float]:`  - The stop `build_trade` would place for the CURRENT state, or None when it cannot be
- config_layer.crt_engine_v2:ExecutionEngine._next_id  src/config_layer/crt_engine_v2.py:2528  `def _next_id(self) -> str:`  - Fallback sequential ID — used internally before entry price is known.
- config_layer.crt_engine_v2:UltronRiskEngine.resolve_risk_pct  src/config_layer/crt_engine_v2.py:2228  `def resolve_risk_pct(self, final_score: float) -> float:`  - [PATCH: Proportional sizing] Map score to position risk %.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.record[3]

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


============================== PACKET A-0023 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0023 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): state_risk_score -> BacktestRunner._construction_trace_feature_dict [i] -> make_trace_id [i] -> BacktestRunner._session [i] -> SessionLabeler.__init__ -> _crt_direction_to_int [i] -> _resolve_exit [i] -> BacktestRunner._print_summary [i]
- Called from: runtime.backtest_v2:BacktestRunner.run, runtime.crt_bar_driver:CRTBarDriver.build
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:BacktestRunner._construction_trace_feature_dict  (src/runtime/backtest_v2.py:2964-2996)
 2964|     def _construction_trace_feature_dict(self, candle) -> Optional[dict]:
 2965|         """Canonical name->value feature dict for THIS bar, or None on a lookup miss.
 2966| 
 2967|         Deliberately non-raising (unlike the T-16 fail-closed lookup at trade-open): this is an
 2968|         observation sidecar, and a missing feature row is itself information the emitter
 2969|         records (`divergence_pair` carries `NO_FEATURES`), not a reason to abort the backtest.
 2970|         """
 2971|         if self.feature_vectors is None or not self.feature_ts_to_idx:
 2972|             return None
 2973|         try:
 2974|             idx = self.feature_ts_to_idx.get(
 2975|                 candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"), -1
 2976|             )
 2977|             if idx < 0:
 2978|                 return None
 2979|             row = self.feature_vectors[idx]
 2980|             feat = {name: float(row[i]) for i, name in enumerate(CANONICAL_FEATURES)}
 2981|             extra = getattr(self, "_resolver_extra_arrays", None)
 2982|             if extra is None:
 2983|                 # Attribute never populated (e.g. a construction path that bypassed the
 2984|                 # FeaturePipeline branch in __init__) -- cannot supply the resolver's
 2985|                 # required non-vector features. Graceful skip, not a partial dict that
 2986|                 # would raise PredicateValidationError downstream.
 2987|                 return None
 2988|             for col, arr in extra.items():
 2989|                 if arr is None:
 2990|                     # Required-but-absent (RISK: see __init__ comment) -- graceful skip,
 2991|                     # never a fabricated 0.0.
 2992|                     return None
 2993|                 feat[col] = float(arr[idx])
 2994|             return feat
 2995|         except Exception:  # noqa: BLE001
 2996|             return None

### runtime.backtest_v2:BacktestRunner._session  (src/runtime/backtest_v2.py:4503-4509)
 4503|     def _session(self, ts: datetime) -> str:
 4504|         # The CRT-engine session LABEL; one authority (runtime.crt_bar_driver.SessionLabeler).
 4505|         if getattr(self, "_session_labeler", None) is None:
 4506|             self._session_labeler = SessionLabeler(
 4507|                 self.cfg.session_window_basis, self.cfg.exchange_session_windows,
 4508|                 self.crt_cfg.session_windows)
 4509|         return self._session_labeler(ts)

### runtime.crt_bar_driver:SessionLabeler.__init__  (src/runtime/crt_bar_driver.py:207-212)
  207|     def __init__(self, session_window_basis: str,
  208|                  exchange_session_windows: Optional[dict], session_windows: dict):
  209|         self._basis = session_window_basis
  210|         self._exchange_session_windows = exchange_session_windows
  211|         self._session_windows = session_windows
  212|         self._exchange_windows_parsed = None

### runtime.backtest_v2:_crt_direction_to_int  (src/runtime/backtest_v2.py:2375-2384)
 2375| def _crt_direction_to_int(direction: Direction) -> Optional[int]:
 2376|     """Map CRTEngine's string-valued Direction enum to EngineRunner's signed-int
 2377|     convention (1=LONG, -1=SHORT, None=no direction). `int(direction.value)` is a
 2378|     latent bug — Direction.value is "LONG"/"SHORT"/"NONE", not a number — see
 2379|     task_d0134aa6 / assistant_project.md 2026-09-30."""
 2380|     if direction == Direction.LONG:
 2381|         return 1
 2382|     if direction == Direction.SHORT:
 2383|         return -1
 2384|     return None

### runtime.backtest_v2:_resolve_exit  (src/runtime/backtest_v2.py:1627-1700)
 1627| def _resolve_exit(
 1628|     action: str, t, trade_status: str, candle: "Candle",
 1629|     partial_tp_enabled: bool, partial_tp_fraction: float,
 1630| ) -> tuple[float, str]:
 1631|     """Resolve (exit_raw, reason) for a closing TRADE_* action from CRTEngine.process_candle.
 1632| 
 1633|     Exact-matched on `action == "TRADE_STOPPED_STRUCTURAL"` first — NOT folded into the
 1634|     substring-matched "STOPPED" branch below — because a structural kill
 1635|     (ExecutionEngine.close_structural(), crt_engine_v2.py:2523-2547, the SEM-021
 1636|     displacement-origin-invalidation exit) is a materially different event from an ordinary
 1637|     stop-loss touch (ExecutionEngine.update_trade()). close_structural's own docstring is
 1638|     explicit that it "Books at exit_price (the bar CLOSE), never at the displacement origin —
 1639|     booking at the origin would assume a fill at a level the bar may never have offered"; the SL
 1640|     price is exactly that kind of assumed level for this exit type, so booking a structural kill
 1641|     at t.sl_price under the reason "STOPPED" would both misprice it and erase the distinction
 1642|     from the ledger. Extracted to a pure function so this dispatch logic is unit-testable
 1643|     without a full BacktestRunner loop — see tests/test_displacement_origin_kill.py.
 1644|     """
 1645|     if action == "TRADE_STOPPED_STRUCTURAL":
 1646|         if trade_status == "TP1" and partial_tp_enabled:
 1647|             # Mirrors close_structural's own TP1-status accounting (crt_engine_v2.py:2537-2539):
 1648|             # the partial fill is kept, only the runner is closed — at the bar's close.
 1649|             exit_raw = (
 1650|                 partial_tp_fraction * t.tp1_price
 1651|                 + (1.0 - partial_tp_fraction) * candle.close
 1652|             )
 1653|             return exit_raw, "TP1_STRUCTURAL_STOP"
 1654|         return candle.close, "STOPPED_STRUCTURAL"
 1655|     if action == "TRADE_TIMEOUT":
 1656|         # [STORY-83.11 §6, §10 Q3c] TIMEOUT_MARK_TO_CLOSE: books at the bar's own close, exactly
 1657|         # like STOPPED_STRUCTURAL — a deadline is not a level the market ever quoted, so there
 1658|         # is no "exit price" to blend toward other than the close itself. Same TP1-partial
 1659|         # accounting as STOPPED_STRUCTURAL: the partial stays booked, only the runner leg blends.
 1660|         if trade_status == "TP1" and partial_tp_enabled:
 1661|             exit_raw = (
 1662|                 partial_tp_fraction * t.tp1_price
 1663|                 + (1.0 - partial_tp_fraction) * candle.close
 1664|             )
 1665|             return exit_raw, "TP1_TIMEOUT"
 1666|         return candle.close, "TIMEOUT"
 1667|     if action == "TRADE_UNCONFIRMED":
 1668|         # [entry-chain 2026-10-01, entry_semantics="resting_order"] A resting order whose setup was
 1669|         # not confirmed is flattened at the bar's own CLOSE (ExecutionEngine.close_unconfirmed) --
 1670|         # like a timeout, no level the market quoted, so the close is the only price to book. Same
 1671|         # TP1-partial accounting as TIMEOUT: a banked partial stays, only the runner leg blends.
 1672|         if trade_status == "TP1" and partial_tp_enabled:
 1673|             exit_raw = (
 1674|                 partial_tp_fraction * t.tp1_price
 1675|                 + (1.0 - partial_tp_fraction) * candle.close
 1676|             )
 1677|             return exit_raw, "TP1_UNCONFIRMED"
 1678|         return candle.close, "UNCONFIRMED"
 1679|     if "STOPPED" in action:
 1680|         if trade_status == "TP1" and partial_tp_enabled:
 1681|             # Runner stopped at breakeven; blend exit = f@TP1 + (1-f)@entry.
 1682|             # f is execution_planner.partial_tp_fraction (was a hardcoded 0.5
 1683|             # while the config key was strict-read at :1854 and then discarded —
 1684|             # a config illusion: editing the key had zero effect on output).
 1685|             exit_raw = (
 1686|                 partial_tp_fraction * t.tp1_price
 1687|                 + (1.0 - partial_tp_fraction) * t.sl_price
 1688|             )
 1689|             return exit_raw, "TP1_BE_STOP"
 1690|         return t.sl_price, "STOPPED"
 1691|     if "TP2" in action:
 1692|         if trade_status == "TP1" and partial_tp_enabled:
 1693|             # Runner reached TP2; blend exit = f@TP1 + (1-f)@TP2 (same key as above)
 1694|             exit_raw = (
 1695|                 partial_tp_fraction * t.tp1_price
 1696|                 + (1.0 - partial_tp_fraction) * t.tp2_price
 1697|             )
 1698|             return exit_raw, "TP1_TP2"
 1699|         return t.tp2_price, "TP2"
 1700|     return t.tp1_price, "TP1"

### runtime.backtest_v2:BacktestRunner._print_summary  (src/runtime/backtest_v2.py:4511-4534)
 4511|     def _print_summary(
 4512|         self,
 4513|         m: BacktestMetrics,
 4514|         shadow_sweep_count: int = 0,
 4515|         shadow_expansion_count: int = 0,
 4516|         shadow_leak_count: int = 0,
 4517|     ) -> None:
 4518|         self.log.info("─" * 55)
 4519|         self.log.info(f"  {m.instrument} | {m.approved_trades} trades | "
 4520|                       f"WR={m.win_rate:.1%} | AvgRR={m.avg_rr_net:.2f}R | "
 4521|                       f"PnL(net)={m.total_pnl_rr_net:+.2f}R | "
 4522|                       f"MaxDD={m.max_drawdown_pct:.1%}")
 4523|         if shadow_sweep_count > 0 or shadow_expansion_count > 0 or shadow_leak_count > 0:
 4524|             _leak_tag = "OK" if shadow_leak_count == 0 else f"FAIL ({shadow_leak_count})"
 4525|             self.log.info("─" * 55)
 4526|             self.log.info("  COUNTERFACTUAL COMPARISON (shadow displacement path)")
 4527|             self.log.info(f"    Shadow resume attempts : {shadow_sweep_count}")
 4528|             self.log.info(f"    Shadow expansions      : {shadow_expansion_count}")
 4529|             self.log.info(f"    SHADOW_LEAK            : {shadow_leak_count} [{_leak_tag}]")
 4530|             if shadow_leak_count > 0:
 4531|                 self.log.warning(
 4532|                     "  SHADOW_LEAK > 0 — replay is invalid; investigate before promotion."
 4533|                 )
 4534|         self.log.info("─" * 55)
TRIVIAL (omitted, <= 4 lines): state_risk_score, make_trace_id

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


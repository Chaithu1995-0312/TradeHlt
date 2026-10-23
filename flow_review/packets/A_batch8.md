
============================== PACKET A-0274 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0274 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTBarDriver.apply_spread -> CRTEngine.get_live_metrics [i] -> TelemetryCollector.on_displacement_htf_position [i] -> FeatureMonitor.detect_drift_severity [i] -> CRTEngine.dump_event_log [i] -> ReportWriter.finalize_folder [i] -> ReportWriter.write_all [i] -> ReportWriter._write_run_identity_manifest
- Called from: config_layer.crt_engine_v2:CRTEngine._place_resting_order, config_layer.crt_engine_v2:CRTEngine.process_candle, runtime.backtest_v2:BacktestRunner.run, runtime.crt_bar_driver:CRTBarDriver.step, runtime.live_engine_hook:HookedLiveEngine.process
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
### runtime.crt_bar_driver:CRTBarDriver.apply_spread  (src/runtime/crt_bar_driver.py:375-380)
  375|     def apply_spread(self, candle: Candle) -> None:
  376|         if self._spread_pct > 0:
  377|             self.engine.set_spread(
  378|                 candle.close * (1 - self._spread_pct / 2),
  379|                 candle.close * (1 + self._spread_pct / 2),
  380|             )

### config_layer.crt_engine_v2:CRTEngine.get_live_metrics  (src/config_layer/crt_engine_v2.py:4119-4177)
 4119|     def get_live_metrics(self) -> dict:
 4120|         """
 4121|         Return the engine's current live indicator state for execution auditing.
 4122| 
 4123|         These values are DISTINCT from Universe-A (FeaturePipeline) canonical
 4124|         features and serve a different purpose:
 4125| 
 4126|           live_atr        – raw price-unit ATR used to size SL/TP at entry.
 4127|                             Cross-checking this against sl_price and tp1_price
 4128|                             in the CSV immediately verifies position sizing.
 4129|           live_ema_fast/slow – EMA-2 / EMA-5 from the soft-confirmation manifold.
 4130|                             These are the *actual momentum signals* that drove the
 4131|                             RETEST → EXECUTION approval, not the EMA-9/EMA-21
 4132|                             reported in the canonical feature vector.
 4133|           cached_*        – geometry features computed by StateMachine at RETEST.
 4134|                             These are the exact feature values that passed
 4135|                             UltronRiskEngine.approve_with_soft_conf() — i.e. the
 4136|                             decision inputs for the trade that was just opened.
 4137| 
 4138|         Called immediately after TRADE_OPENED so state reflects entry-candle values.
 4139|         Safe to call at any time. EPIC-84 (no fallbacks): before the first RETEST there is no
 4140|         cache, and every cached_* field is None ("not available") instead of a fabricated
 4141|         0.0 / "" / False.
 4142|         """
 4143|         # H6 (2026-07-31): read the canonical FM-027/FM-028 keys ONLY. `cached_features` is
 4144|         # populated exclusively under these names (see :1600-1624 -- both the zeroed pre-RETEST
 4145|         # dict and the populated post-RETEST dict always carry displacement_retrace/
 4146|         # displacement_atr_ratio, never the legacy retest_depth/disp_strength/disp_str names), so
 4147|         # the previous cross-collision fallback chain (`cf.get("displacement_retrace",
 4148|         # cf.get("retest_depth", 0.0))`) could never actually resolve through its inner branch --
 4149|         # it just re-opened the FM-027/FM-021 and FM-028/FM-020 name collision CH-002 closed on
 4150|         # the cache, for a journal reader who might reasonably (but wrongly) infer that a
 4151|         # cached_retest_depth value could sometimes mean the pipeline's FM-021 quantity. A `0.0`
 4152|         # fallback covered the one real case (cache absent / pre-init). EPIC-84: that case now
 4153|         # reports None; a present cache always carries all six keys (RETEST guard) -> strict.
 4154|         cf = self.state.cached_features
 4155|         if cf is None:
 4156|             _retrace = _disp_atr = _body = _session = _dsweep = None
 4157|         else:
 4158|             _retrace = float(cf["displacement_retrace"])
 4159|             _disp_atr = float(cf["displacement_atr_ratio"])
 4160|             _body = float(cf["body_ratio"])
 4161|             _session = str(cf["session"])
 4162|             _dsweep = bool(cf["double_sweep"])
 4163|         return {
 4164|             # ── Universe-B raw execution indicators ──────────────────────────
 4165|             "live_atr":              self.state.atr_abs,
 4166|             "live_ema_fast":         self.state.ema_fast_val,
 4167|             "live_ema_slow":         self.state.ema_slow_val,
 4168|             # ── Decision features at RETEST (CH-002 / F-050 identities) ──────
 4169|             "cached_displacement_retrace":   _retrace,   # FM-027
 4170|             "cached_body_ratio":             _body,
 4171|             "cached_displacement_atr_ratio": _disp_atr,  # FM-028
 4172|             # Legacy journal aliases (same values) — prefer FM names above
 4173|             "cached_retest_depth":   _retrace,
 4174|             "cached_disp_strength":  _disp_atr,
 4175|             "cached_session":        _session,
 4176|             "cached_double_sweep":   _dsweep,
 4177|         }

### features.feature_monitor:FeatureMonitor.detect_drift_severity  (src/features/feature_monitor.py:180-228)
  180|     def detect_drift_severity(
  181|         self,
  182|         features: Dict[str, float],
  183|         soft_threshold: float | None = None,
  184|         hard_threshold: float | None = None,
  185|     ) -> str:
  186|         """
  187|         Return drift severity: 'none', 'soft', or 'hard'.
  188| 
  189|         Thresholds default to the instance values (set from config at construction:
  190|         feature_monitor.soft_drift_z / hard_drift_z); pass explicitly to override.
  191| 
  192|         Args:
  193|             features:       canonical feature dict
  194|             soft_threshold: Z-score for soft drift (default: instance soft_threshold)
  195|             hard_threshold: Z-score for hard drift (default: instance hard_threshold)
  196| 
  197|         Returns:
  198|             'hard'  â€” strongly out-of-distribution (consider rejecting trade)
  199|             'soft'  â€” mildly out-of-distribution (reduce confidence)
  200|             'none'  â€” within expected distribution
  201|         """
  202|         if soft_threshold is None:
  203|             soft_threshold = self.soft_threshold
  204|         if hard_threshold is None:
  205|             hard_threshold = self.hard_threshold
  206| 
  207|         stats = self._compute_stats()
  208|         if stats is None:
  209|             return "none"
  210| 
  211|         mean, std = stats
  212|         vals = [
  213|             features.get("retest_depth",  0.0),
  214|             features.get("body_ratio",    0.0),
  215|             features.get("disp_strength", 0.0),
  216|         ]
  217| 
  218|         max_z = 0.0
  219|         for i in range(3):
  220|             z = abs(vals[i] - mean[i]) / std[i]
  221|             if z > max_z:
  222|                 max_z = z
  223| 
  224|         if max_z > hard_threshold:
  225|             return "hard"
  226|         if max_z > soft_threshold:
  227|             return "soft"
  228|         return "none"

### runtime.backtest_v2:ReportWriter.finalize_folder  (src/runtime/backtest_v2.py:2055-2069)
 2055|     def finalize_folder(self, start: Any = None, end: Any = None) -> Path:
 2056|         """[CH-run-identity-range-folder-manifest] materialise the run dir (lazy mode).
 2057| 
 2058|         Recomputes the stem from the **walked first/last candle** (`start`/`end`: datetime or
 2059|         "YYYY-MM-DD HH:MM:SS" string; None or falsy → no range suffix, legacy base shape) and
 2060|         `mkdir`s the (now final) `self.output_dir`. Idempotent (None-safe, `exist_ok=True`).
 2061| 
 2062|         Called once, after the walk, BEFORE any artifact write — so every write lands inside the
 2063|         walked-suffixed folder. Replaces whatever stem was guessed at construction (in `run()`,
 2064|         construction was `lazy_folder=True`, so nothing was guessed — the dir did not exist).
 2065|         """
 2066|         self.output_dir = Path(self.output_dir.parent) / self._folder_stem(
 2067|             self.run_id, self.instrument, (start, end), self._cfg_descriptor or "")
 2068|         self.output_dir.mkdir(parents=True, exist_ok=True)
 2069|         return self.output_dir

### runtime.backtest_v2:ReportWriter.write_all  (src/runtime/backtest_v2.py:2018-2046)
 2018|     def write_all(self, metrics: BacktestMetrics, journal: TradeJournal,
 2019|                   events: list[dict], run_id: Optional[str] = None,
 2020|                   cost_model_id: str = "", cost_model_params_hash: str = "",
 2021|                   risk_denominator_id: str = "", run_identity: Optional[dict] = None
 2022|                   ) -> dict[str, str]:
 2023|         """`run_id` (2026-09-16, user-authorized): the canonical output-content id — see the
 2024|         call site's own comment in `BacktestRunner.run()` (F-101 context). Optional so any other
 2025|         existing caller of `write_all` is unaffected (stamps nothing when omitted).
 2026| 
 2027|         `cost_model_id` / `cost_model_params_hash` / `risk_denominator_id`
 2028|         (CH-cost-model-identity-stamp): stamped onto summary.json and report.txt.
 2029|         Optional/empty defaults keep any other caller unaffected.
 2030| 
 2031|         `run_identity` (EFAP, 2026-09-19): an already-minted identity record
 2032|         (6-field dict from `governance.run_identity.build_identity`). The writer is a pure
 2033|         SINK — it stamps the record verbatim, never recomputes status. When present it is
 2034|         written as `run_identity.json`, carried on summary.json + the report.txt header, and
 2035|         its `identity_status` is repeated on every trades.csv/events row so derived layers
 2036|         inherit the status of their source run."""
 2037|         paths = {}
 2038|         if run_identity:
 2039|             paths["identity"] = self._write_run_identity_manifest(run_identity)
 2040|         paths["summary"]    = self._write_summary(metrics, run_id, cost_model_id,
 2041|                                                   cost_model_params_hash, risk_denominator_id,
 2042|                                                   run_identity)
 2043|         paths["trades_csv"] = self._write_trades(journal, run_id, run_identity)
 2044|         paths["events"]     = self._write_events(events, run_id, run_identity)
 2045|         paths["report"]     = self._write_report(metrics, cost_model_id, run_identity)
 2046|         return paths
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_monitor:FeatureMonitor._compute_stats  src/features/feature_monitor.py:114  `def _compute_stats(self) -> Optional[Tuple[List[float], List[float]]]:`  - Compute (mean, std) per feature from the rolling buffer.
- runtime.backtest_v2:ReportWriter._folder_stem  src/runtime/backtest_v2.py:1986  `def _folder_stem(run_id: str, instrument: str,`  - One deterministic folder-name recipe: `run_<UTC>_<INSTR>` + optional
- runtime.backtest_v2:ReportWriter._write_summary  src/runtime/backtest_v2.py:2110  `def _write_summary(self, m: BacktestMetrics, run_id: Optional[str] = None,`
- runtime.backtest_v2:ReportWriter._write_trades  src/runtime/backtest_v2.py:2133  `def _write_trades(self, journal: TradeJournal, run_id: Optional[str] = None,`
- runtime.backtest_v2:ReportWriter._write_events  src/runtime/backtest_v2.py:2154  `def _write_events(self, events: list[dict], run_id: Optional[str] = None,`
- runtime.backtest_v2:ReportWriter._write_report  src/runtime/backtest_v2.py:2170  `def _write_report(self, m: BacktestMetrics, cost_model_id: str = "",`
TRIVIAL (omitted, <= 4 lines): TelemetryCollector.on_displacement_htf_position, CRTEngine.dump_event_log, ReportWriter._write_run_identity_manifest

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.set_spread[2]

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


============================== PACKET A-0275#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0275#1/2 (tier A) - root runtime.crt_bar_driver:CRTBarDriver.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTBarDriver.step -> CRTBarDriver.process -> CRTEngine.process_candle [i] -> snapshot_engine_state -> CRTEngine._intrabar_trigger_price -> CRTEngine._displacement_origin_kill -> CRTEngine._baseline_trace_finish -> CRTEngine._found_retest_from_resolver
- Called from: identity.certify:run_certification, research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.score_bar, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features, research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels, research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars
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
### config_layer.crt_engine_v2:CRTEngine.process_candle  (src/config_layer/crt_engine_v2.py:3657-4115)  [WINDOW 3657-4006 of a 459-line function: names defined above line 3657 are out of view - list them under Need to see, do not guess]
 3657|     def process_candle(
 3658|         self, candle: Candle, htf_candle_id: str,
 3659|         parent_state: Optional[Direction] = None,
 3660|         parent_objective=None,
 3661|         *,
 3662|         bar_features: Optional[dict],
 3663|     ) -> dict:
 3664|         """`parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
 3665|         `parent_objective`: ObjectiveStatus from htf_state.resolve_objective.
 3666|         Both default None. Bias veto requires parent_crt.enabled.
 3667|         Objective activation requires parent_crt.objective_gate.enabled (default
 3668|         false — unused kwarg is ledger-neutral)."""
 3669|         # [EPIC-84 A3b] this bar's canonical features (required argument; None = the caller has
 3670|         # no feature row for this bar, which rejects any RETEST on it -- never a fallback value).
 3671|         self.state.bar_features = bar_features
 3672|         # Drop the previous bar's build attempt before any early return.
 3673|         self.executor.last_build_attempt = None
 3674|         # Optional baseline trace: capture state_before (no behavior change when None/disabled).
 3675|         _bt = self.baseline_trace
 3676|         if _bt is not None and _bt.enabled:
 3677|             try:
 3678|                 from runtime.crt_baseline_trace import snapshot_engine_state
 3679|                 _bt.reset_bar()
 3680|                 _bt.state_before = self.state.current_state.name
 3681|                 _bt.snapshot_before = snapshot_engine_state(self.state)
 3682|                 _bt.events_at_start = len(self.state.event_log)
 3683|                 self.sm.trace_hooks = _bt
 3684|             except Exception:
 3685|                 pass
 3686|         else:
 3687|             self.sm.trace_hooks = None
 3688| 
 3689|         # [PATCH 4] Auto-assign candle index
 3690|         self.state.current_candle_index += 1
 3691|         candle.index = self.state.current_candle_index
 3692| 
 3693|         # [PATCH 1] Bounded ATR buffer
 3694|         cap = self._buffer_cap
 3695|         self.candle_buffer.append(candle)
 3696|         if len(self.candle_buffer) > cap:
 3697|             self.candle_buffer = self.candle_buffer[-cap:]
 3698| 
 3699|         self.state.atr_abs = self.detector.compute_atr(self.candle_buffer, self.config.atr_period)
 3700| 
 3701|         # Keep EMA state warm every candle — ready when confirmation window opens
 3702|         self.state.update_emas(
 3703|             candle.close,
 3704|             fast=self.config.ema_fast,
 3705|             slow=self.config.ema_slow,
 3706|         )
 3707| 
 3708|         action = {
 3709|             "candle":       candle.timestamp,
 3710|             "candle_index": candle.index,
 3711|             "state":        self.state.current_state.name,
 3712|             "action":       "NONE",
 3713|         }
 3714| 
 3715|         # ── Reset check ───────────────────────────────────────
 3716|         should_reset, reset_reason = self.reset_lg.should_reset(self.state, candle, htf_candle_id)
 3717|         if should_reset:
 3718|             if self.state.active_trade and self.state.active_trade.status == "OPEN":
 3719|                 self.log.warning("Active trade aborted on reset.")
 3720|                 self.state.active_trade.status = "STOPPED"
 3721|                 self.ev_log.record("TRADE_ABORTED", candle, reason="reset forced close")
 3722|             # The reset path does not resolve a session label for the re-seeded range; it is
 3723|             # recorded as "UNKNOWN" (the value the old parameter default supplied, EPIC-84:
 3724|             # now stated explicitly at the call site instead of hidden in the signature).
 3725|             self.state.active_range = self.detector.detect_htf_range(
 3726|                 self.candle_buffer[-self.config.atr_period:], htf_candle_id, "UNKNOWN"
 3727|             )
 3728|             self.sm.reset_to_range(self.state, reset_reason, candle, self.ev_log)
 3729|             action["action"] = "RESET"
 3730|             action["reason"] = reset_reason
 3731|             # ── [DEADLOCK FIX] Fall through to state machine so a sweep on the
 3732|             # freshly-seeded range can fire on THIS same candle. Without this,
 3733|             # every reset creates a 1-candle blind spot where valid sweeps are missed.
 3734|             # Do NOT return early — let the RANGE branch below run.
 3735| 
 3736|         # ── Active trade management ───────────────────────────
 3737|         if self.state.active_trade and self.state.active_trade.status in ("OPEN", "TP1"):
 3738|             # [trust-layer F2, 2026-06-10] GOVERNED exit model (resolved once in
 3739|             # __init__ → self._intrabar_exits). intrabar_touch (default): SL/TP fire on a
 3740|             # high/low wick touch with conservative SL-before-TP same-bar ordering, then
 3741|             # drive the partial-TP state machine via the level price. close_only (legacy
 3742|             # optimistic bound): trigger only when candle.close crosses the level. Exit
 3743|             # booking uses the level price (backtest_v2.py:2003/2010/2012) either way, so
 3744|             # fills stay consistent.
 3745|             _t = self.state.active_trade
 3746|             if self._intrabar_exits:
 3747|                 _trigger_price = self._intrabar_trigger_price(_t, candle)
 3748|             else:
 3749|                 _trigger_price = candle.close
 3750| 
 3751|             # [SEM-021] Displacement-origin invalidation. Evaluated HERE rather than inside
 3752|             # ExecutionEngine.update_trade because this is where the CANDLE is in scope --
 3753|             # the rule needs the bar's CLOSE specifically, while update_trade takes a single
 3754|             # scalar trigger price. Keeping update_trade's signature stable also matters
 3755|             # because the research parity floors bind to it.
 3756|             _kill = self._displacement_origin_kill(_t, candle)
 3757|             if _kill and self.config.displacement_origin_kill_precedence == "absolute":
 3758|                 result = self.executor.close_structural(_t, candle.close)
 3759|             else:
 3760|                 result = self.executor.update_trade(_t, _trigger_price)
 3761|                 # after_resting_fills: resting orders (TP2/SL/TP1) fill intrabar and are
 3762|                 # mechanically prior, so the kill only speaks once they have been resolved --
 3763|                 # and it strictly PREEMPTS the SEM-017 half-way trail, so a bar that reached
 3764|                 # TP1 and closed through the origin books the partial and then exits the
 3765|                 # runner instead of arming the trail.
 3766|                 if _kill and result in ("UNCHANGED", "TP1"):
 3767|                     result = self.executor.close_structural(_t, candle.close)
 3768| 
 3769|             # [STORY-83.11 §6] Trade TTL. Checked LAST, only if nothing else fired this bar
 3770|             # (result == "UNCHANGED"): a real SL/TP/structural-kill fill that happens to land
 3771|             # on the deadline bar still wins, because it is a fill the market actually offered,
 3772|             # not a deadline. `trade_ttl_candles is None` (default) skips this entirely --
 3773|             # byte-identical to before this key existed (§6.4 parity requirement). §10 Q3c:
 3774|             # TIMEOUT_MARK_TO_CLOSE — books at the bar's own close, never a trail.
 3775|             if (
 3776|                 result == "UNCHANGED"
 3777|                 and self.trade_ttl_candles is not None
 3778|                 and (self.state.current_candle_index - _t.open_candle_index)
 3779|                     >= self.trade_ttl_candles
 3780|             ):
 3781|                 result = self.executor.close_timeout(_t, candle.close)
 3782| 
 3783|             if result in ("STOPPED", "TP2", "TP1", "STOPPED_STRUCTURAL", "TIMEOUT"):
 3784|                 self.ev_log.record(
 3785|                     f"TRADE_{result}", candle,
 3786|                     reason=f"Trade {self.state.active_trade.id} closed: {result}",
 3787|                     metadata={"pnl": self.state.active_trade.pnl},
 3788|                 )
 3789|                 # [entry-chain] A resting order that SL/TP closes while the setup is still in RETEST
 3790|                 # (confirmation not yet decided) has no legal RETEST->RESOLUTION edge (RETEST only
 3791|                 # reaches EXECUTION|RANGE). Skip the hop and reset directly; the TRADE_* event
 3792|                 # above already records the close. Legacy trades are always in EXECUTION here.
 3793|                 if not (self.entry_semantics == "resting_order"
 3794|                         and self.state.current_state == CRTState.RETEST):
 3795|                     self.sm.try_execution_to_resolution(
 3796|                         self.state, f"Trade closed: {result}", candle, self.ev_log
 3797|                     )
 3798|                 self.sm.reset_to_range(self.state, "Post-resolution reset", candle, self.ev_log)
 3799|                 action["action"] = f"TRADE_{result}"
 3800|                 action["state_after"] = self.state.current_state.name
 3801|                 return self._baseline_trace_finish(action)
 3802| 
 3803|         # ── [STORY-83.11b] Mode C: RETEST founded by the resolver on this bar ──
 3804|         # decider="engine" (default) never enters this block -- byte-identical to before.
 3805|         if self.decider == "resolver" and self._found_retest_from_resolver(
 3806|                 candle, htf_candle_id, action):
 3807|             return self._baseline_trace_finish(action)
 3808| 
 3809|         # ── State machine processing ──────────────────────────
 3810|         # The structural dispatch (RANGE -> SWEEP/SHADOW -> DISPLACEMENT -> EXPANSION -> RETEST,
 3811|         # sweep-age and TTL exits, EXPIRED) is CRTConstructor.step, moved unchanged
 3812|         # (config_layer/crt_constructor.py, CH-crt-combined-constructor B2). It builds on the
 3813|         # state's single SetupContext. A confirmed RETEST comes back as retest_confirmed and
 3814|         # opens this engine's confirmation service below.
 3815|         s = self.state.current_state
 3816| 
 3817|         if s in _STRUCTURAL_STATES:
 3818|             step = self.constructor.step(candle, action)
 3819|             if step.retest_confirmed:
 3820|                 self._begin_confirmation(candle, action)
 3821| 
 3822|         # ── SOFT CONFIRMATION MANIFOLD (replaces binary awaiting_confirmation) ──
 3823|         elif self.state.evaluating_soft_conf:
 3824| 
 3825|             self.state.soft_conf_candles += 1
 3826|             # Update EMA state every candle (used by compute_soft_confirmation)
 3827|             self.state.update_emas(
 3828|                 candle.close,
 3829|                 fast=self.config.ema_fast,
 3830|                 slow=self.config.ema_slow,
 3831|             )
 3832| 
 3833|             # ── Evaluate geometric fusion score on this candle ──
 3834|             approved, reason, final_S = self.risk.approve_with_soft_conf(
 3835|                 self.state, candle
 3836|             )
 3837| 
 3838|             # ── Phase 4b: Shadow age-decay gate ──────────────────────────────
 3839|             # Applies only to shadow candidates (state._came_from_shadow == True).
 3840|             # effective_S = final_S × exp(−λ × candidate_age_at_entry)
 3841|             # If effective_S < tier_2_threshold, override approval to rejected.
 3842|             _effective_S        = final_S
 3843|             _freshness_mult     = 1.0
 3844|             _shadow_ctx: dict   = {}
 3845|             _shadow_disp_br     = 0.0
 3846|             if self.state._came_from_shadow:
 3847|                 _cand_age = (
 3848|                     self.state._expansion_entry_idx - self.state._displacement_entry_idx
 3849|                 )
 3850|                 _lambda = self.config.shadow_age_penalty_lambda
 3851|                 _norm   = self.config.shadow_age_norm_candles  # Phase 4b Variant B
 3852|                 if _lambda > 0.0:
 3853|                     # Variant B (normalised) when norm > 0; Variant A (raw) when norm == 0.
 3854|                     # Normalised: λ=1.0 means "at max shadow age (norm candles), score → 1/e".
 3855|                     _age_input      = (_cand_age / _norm) if _norm > 0 else _cand_age
 3856|                     _freshness_mult = math.exp(-_lambda * _age_input)
 3857|                     _effective_S    = final_S * _freshness_mult
 3858|                     # Override: if decay pushed score below threshold, un-approve
 3859|                     if approved and _effective_S < self.config.tier_2_threshold:
 3860|                         approved = False
 3861|                         reason   = RejectReason.LOW_SCORE
 3862|                 _shadow_ctx = {
 3863|                     "age":                  _cand_age,
 3864|                     "age_normalised":       round(_cand_age / _norm, 3) if _norm > 0 else None,
 3865|                     "htf_alignment":        self.state._shadow_htf_alignment,
 3866|                     "freshness_multiplier": round(_freshness_mult, 4),
 3867|                     "score_before":         round(final_S, 4),
 3868|                     "score_after":          round(_effective_S, 4),
 3869|                     "lambda":               _lambda,
 3870|                     "norm_candles":         _norm,
 3871|                     "variant":              "B_normalised" if _norm > 0 else "A_raw",
 3872|                 }
 3873|                 # Pending displacement body_ratio (stored at expansion entry for Phase 5 label)
 3874|                 _pdc = self.state.pending_displacement_candle   # already cleared; use cached value
 3875|                 # Note: pending_displacement_candle is None here (cleared at SHADOW_EXPANSION_CONFIRMED).
 3876|                 # shadow_displacement_br must be computed at expansion entry if needed for Phase 5.
 3877|                 # For Phase 4b, we log 0.0; Phase 5 can add a _shadow_displacement_br field to EngineState.
 3878|                 _shadow_disp_br = 0.0
 3879|             # ─────────────────────────────────────────────────────────────────
 3880| 
 3881|             # [TELEMETRY] Track S-score and decision gap every soft-conf evaluation
 3882|             self.telemetry.on_candidate_score(_effective_S)
 3883|             self.telemetry.on_decision_distance(
 3884|                 candle_index=candle.index,
 3885|                 score_actual=_effective_S,
 3886|                 score_threshold=self.config.tier_2_threshold,
 3887|                 accepted=approved,
 3888|                 rejection_reason=(
 3889|                     reason.value if reason else ("APPROVED" if approved else "UNKNOWN")
 3890|                 ),
 3891|                 soft_conf_candle_num=self.state.soft_conf_candles,
 3892|                 candle_ts=candle.timestamp,   # Phase 3 — bar-open clock for the frozen PK
 3893|             )
 3894| 
 3895|             if approved:
 3896|                 self.state.evaluating_soft_conf = False
 3897| 
 3898|                 # ── Range position filter (kept from binary gate) ──
 3899|                 rng = self.state.active_range
 3900|                 entry_price = self.state.retest_candle.close
 3901|                 mid = (rng.h_ref + rng.l_ref) / 2
 3902|                 if self.state.direction == Direction.LONG and entry_price > mid:
 3903|                     self.ev_log.record("FILTER_REJECTED", candle, reason="Not in discount zone")
 3904|                     # EPIC-84: telemetry BEFORE reset_to_range -- the reset nulls the geometry
 3905|                     # this record needs (displacement/retest/cached_features).
 3906|                     self._emit_retest_replay(candle, _effective_S, accepted=False, reject_reason="ZONE")
 3907|                     _flat = self._flatten_if_resting(candle, "Not in discount zone")
 3908|                     self.sm.reset_to_range(self.state, "Not in discount zone", candle, self.ev_log)
 3909|                     action["action"] = "TRADE_UNCONFIRMED" if _flat else "FILTER_REJECTED"
 3910|                     action["reason"] = "Not in discount zone"
 3911| 
 3912|                 elif self.state.direction == Direction.SHORT and entry_price < mid:
 3913|                     self.ev_log.record("FILTER_REJECTED", candle, reason="Not in premium zone")
 3914|                     self._emit_retest_replay(candle, _effective_S, accepted=False, reject_reason="ZONE")
 3915|                     _flat = self._flatten_if_resting(candle, "Not in premium zone")
 3916|                     self.sm.reset_to_range(self.state, "Not in premium zone", candle, self.ev_log)
 3917|                     action["action"] = "TRADE_UNCONFIRMED" if _flat else "FILTER_REJECTED"
 3918|                     action["reason"] = "Not in premium zone"
 3919| 
 3920|                 # ── Parent-timeframe bias gate (CH-htfcrt-parent-candle-smc-v1, 2026-08-15) ──
 3921|                 # Fires only when parent_crt.enabled is true AND a caller passed a
 3922|                 # non-NONE parent_state that disagrees with the M15 setup direction.
 3923|                 # BacktestRunner threads ParentCRTFeed.bias (CH-parent-crt-caller-wire).
 3924|                 # enabled=false (v2_multi_2026_04) keeps this elif unreachable.
 3925|                 elif (
 3926|                     self._parent_crt_enabled
 3927|                     and parent_state is not None
 3928|                     and parent_state != Direction.NONE
 3929|                     and self.state.direction != parent_state
 3930|                 ):
 3931|                     self.ev_log.record(
 3932|                         "FILTER_REJECTED", candle,
 3933|                         reason=f"Against parent-timeframe bias ({parent_state.value})",
 3934|                     )
 3935|                     self._emit_retest_replay(candle, _effective_S, accepted=False, reject_reason="PARENT_BIAS")
 3936|                     _flat = self._flatten_if_resting(
 3937|                         candle, f"Against parent-timeframe bias ({parent_state.value})")
 3938|                     self.sm.reset_to_range(
 3939|                         self.state, f"Against parent-timeframe bias ({parent_state.value})",
 3940|                         candle, self.ev_log,
 3941|                     )
 3942|                     action["action"] = "TRADE_UNCONFIRMED" if _flat else "FILTER_REJECTED"
 3943|                     action["reason"] = f"Against parent-timeframe bias ({parent_state.value})"
 3944| 
 3945|                 elif (
 3946|                     self._objective_gate_enabled
 3947|                     and parent_objective is not None
 3948|                     and not _activation_allows(parent_objective, self._objective_gate_mode)
 3949|                 ):
 3950|                     self.ev_log.record(
 3951|                         "FILTER_REJECTED", candle,
 3952|                         reason=f"Against parent-timeframe objective ({parent_objective.value})",
 3953|                     )
 3954|                     self._emit_retest_replay(
 3955|                         candle, _effective_S, accepted=False, reject_reason="PARENT_OBJECTIVE",
 3956|                     )
 3957|                     _flat = self._flatten_if_resting(
 3958|                         candle, f"Against parent-timeframe objective ({parent_objective.value})")
 3959|                     self.sm.reset_to_range(
 3960|                         self.state,
 3961|                         f"Against parent-timeframe objective ({parent_objective.value})",
 3962|                         candle, self.ev_log,
 3963|                     )
 3964|                     action["action"] = "TRADE_UNCONFIRMED" if _flat else "FILTER_REJECTED"
 3965|                     action["reason"] = (
 3966|                         f"Against parent-timeframe objective ({parent_objective.value})"
 3967|                     )
 3968| 
 3969|                 else:
 3970|                     # ── Override final score with fusion S for downstream sizing ──
 3971|                     if self.state.risk_score:
 3972|                         self.state.risk_score.score_override = final_S
 3973| 
 3974|                     # ── Session filter (mirrors engine_runner.allowed_sessions) ──
 3975|                     # Skip trade open if candle's session is not in the allowed set.
 3976|                     # Live mode would reject anyway via adapter_engine; doing it here
 3977|                     # avoids burning a CRT setup on a session that won't trade.
 3978|                     # Clock contract: session_windows (UTC-authored) vs candle.timestamp
 3979|                     # (canonical UTC) — see _session_name_at.
 3980|                     _sess_name = self._session_name_at(candle)
 3981|                     if _sess_name not in self.config.allowed_sessions:
 3982|                         self.ev_log.record(
 3983|                             "FILTER_REJECTED", candle,
 3984|                             reason=f"off_session:{_sess_name}",
 3985|                             metadata={"session_name": _sess_name},
 3986|                         )
 3987|                         self._emit_retest_replay(candle, _effective_S, accepted=False,
 3988|                                                  reject_reason="OFF_SESSION")
 3989|                         _flat = self._flatten_if_resting(candle, f"off_session:{_sess_name}")
 3990|                         self.sm.reset_to_range(
 3991|                             self.state, "off_session_filter",
 3992|                             candle, self.ev_log,
 3993|                         )
 3994|                         action["action"] = "TRADE_UNCONFIRMED" if _flat else "FILTER_REJECTED"
 3995|                         action["reason"] = f"off_session:{_sess_name}"
 3996|                         action["state_after"] = self.state.current_state.name
 3997|                         return self._baseline_trace_finish(action)
 3998| 
 3999|                     # ── Phase 4b: shadow_advisory_only hard block ─────────────
 4000|                     # Shadow still tracks telemetry; EXECUTION is suppressed.
 4001|                     if self.config.shadow_advisory_only and self.state._came_from_shadow:
 4002|                         emit_integrity_event("SHADOW_ADVISORY_BLOCK", "INFO", "crt_engine", {
 4003|                             "candidate_id":         f"CAND-{self.state._expansion_entry_idx}",
 4004|                             "score_before":         round(final_S, 4),
 4005|                             "score_after":          round(_effective_S, 4),
 4006|                             "freshness_multiplier": round(_freshness_mult, 4),
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.crt_bar_driver:CRTBarDriver.advance  src/runtime/crt_bar_driver.py:321  `def advance(self, candle: Candle) -> str:`  - Clock the bar in. Returns WARMUP, INIT or READY; only READY bars reach the engine.
- runtime.crt_bar_driver:CRTBarDriver.gap_reset  src/runtime/crt_bar_driver.py:360  `def gap_reset(self, candle: Candle,`  - [G4] Gap detection and the engine reset it forces. Returns True when it fired.
- runtime.crt_bar_driver:CRTBarDriver.apply_spread  src/runtime/crt_bar_driver.py:375  `def apply_spread(self, candle: Candle) -> None:`
- config_layer.crt_engine_v2:CRTEngine._begin_confirmation  src/config_layer/crt_engine_v2.py:3487  `def _begin_confirmation(self, candle: Candle, action: dict) -> None:`  - Confirmation service entry for a RETEST the constructor confirmed on this bar.
- config_layer.crt_engine_v2:CRTEngine._emit_retest_replay  src/config_layer/crt_engine_v2.py:3398  `def _emit_retest_replay(self, candle: "Candle", score: float, *,`  - [S0 telemetry, emit-only] Record a TERMINAL RETEST->EXECUTION decision (selected or
- config_layer.crt_engine_v2:CRTEngine._flatten_if_resting  src/config_layer/crt_engine_v2.py:3556  `def _flatten_if_resting(self, candle: Candle, reason: str) -> bool:`  - entry_semantics="resting_order" only: close the live resting order at this bar's CLOSE
- config_layer.htf_state:activation_allows  src/config_layer/htf_state.py:145  `def activation_allows(status: ObjectiveStatus, mode: str) -> bool:`
- config_layer.crt_engine_v2:CRTEngine._session_name_at  src/config_layer/crt_engine_v2.py:3446  `def _session_name_at(self, candle: Candle) -> str:`  - Session label for `candle` under the declared session basis -- a verbatim extraction of
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- config_layer.crt_engine_v2:CRTEngine._record_accepted  src/config_layer/crt_engine_v2.py:3599  `def _record_accepted(self, candle: Candle, trade: Trade, effective_s: float,`  - Candidate ACCEPTED telemetry, the RETEST_REPLAY row and the Phase-3b temporal integrity
- config_layer.crt_engine_v2:CRTEngine._reject_failed_build  src/config_layer/crt_engine_v2.py:3574  `def _reject_failed_build(self, candle: Candle, score: float, action: dict) -> None:`  - `build_trade` refused an otherwise-approved setup: record why, count it, reset.
- config_layer.crt_engine_v2:CRTEngine.get_live_metrics  src/config_layer/crt_engine_v2.py:4119  `def get_live_metrics(self) -> dict:`  - Return the engine's current live indicator state for execution auditing.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.record[3], ?.reset_bar[2], ?.step[5]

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


============================== PACKET A-0275#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0275#2/2 (tier A) - root runtime.crt_bar_driver:CRTBarDriver.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTBarDriver.step -> CRTBarDriver.process -> CRTEngine.process_candle [i] -> snapshot_engine_state -> CRTEngine._intrabar_trigger_price -> CRTEngine._displacement_origin_kill -> CRTEngine._baseline_trace_finish -> CRTEngine._found_retest_from_resolver
- Called from: identity.certify:run_certification, research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.score_bar, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features, research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels, research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars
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
### config_layer.crt_engine_v2:CRTEngine.process_candle  (src/config_layer/crt_engine_v2.py:3657-4115)  [WINDOW 3977-4115 of a 459-line function: names defined above line 3977 are out of view - list them under Need to see, do not guess]
 3657|     def process_candle(
 3658|         self, candle: Candle, htf_candle_id: str,
 3659|         parent_state: Optional[Direction] = None,
 3660|         parent_objective=None,
 3661|         *,
 3662|         bar_features: Optional[dict],
 3663|     ) -> dict:
  ...
 3977|                     # avoids burning a CRT setup on a session that won't trade.
 3978|                     # Clock contract: session_windows (UTC-authored) vs candle.timestamp
 3979|                     # (canonical UTC) — see _session_name_at.
 3980|                     _sess_name = self._session_name_at(candle)
 3981|                     if _sess_name not in self.config.allowed_sessions:
 3982|                         self.ev_log.record(
 3983|                             "FILTER_REJECTED", candle,
 3984|                             reason=f"off_session:{_sess_name}",
 3985|                             metadata={"session_name": _sess_name},
 3986|                         )
 3987|                         self._emit_retest_replay(candle, _effective_S, accepted=False,
 3988|                                                  reject_reason="OFF_SESSION")
 3989|                         _flat = self._flatten_if_resting(candle, f"off_session:{_sess_name}")
 3990|                         self.sm.reset_to_range(
 3991|                             self.state, "off_session_filter",
 3992|                             candle, self.ev_log,
 3993|                         )
 3994|                         action["action"] = "TRADE_UNCONFIRMED" if _flat else "FILTER_REJECTED"
 3995|                         action["reason"] = f"off_session:{_sess_name}"
 3996|                         action["state_after"] = self.state.current_state.name
 3997|                         return self._baseline_trace_finish(action)
 3998| 
 3999|                     # ── Phase 4b: shadow_advisory_only hard block ─────────────
 4000|                     # Shadow still tracks telemetry; EXECUTION is suppressed.
 4001|                     if self.config.shadow_advisory_only and self.state._came_from_shadow:
 4002|                         emit_integrity_event("SHADOW_ADVISORY_BLOCK", "INFO", "crt_engine", {
 4003|                             "candidate_id":         f"CAND-{self.state._expansion_entry_idx}",
 4004|                             "score_before":         round(final_S, 4),
 4005|                             "score_after":          round(_effective_S, 4),
 4006|                             "freshness_multiplier": round(_freshness_mult, 4),
 4007|                             "htf_alignment":        self.state._shadow_htf_alignment,
 4008|                             "candle_index":         candle.index,
 4009|                         })
 4010|                         self._emit_retest_replay(candle, _effective_S, accepted=False,
 4011|                                                  reject_reason="SHADOW_ADVISORY")
 4012|                         _flat = self._flatten_if_resting(candle, "shadow_advisory_only")
 4013|                         self.sm.reset_to_range(
 4014|                             self.state, "shadow_advisory_only", candle, self.ev_log
 4015|                         )
 4016|                         action["action"] = "TRADE_UNCONFIRMED" if _flat else "SHADOW_ADVISORY_BLOCK"
 4017|                         return self._baseline_trace_finish(action)
 4018|                     # ─────────────────────────────────────────────────────────
 4019| 
 4020|                     if self.entry_semantics == "resting_order":
 4021|                         # [entry-chain] The order is already live (placed at the RETEST bar by
 4022|                         # `_place_resting_order`; a bar that closed it would have returned in the
 4023|                         # trade-management block above). Approval only CONFIRMS it: move to
 4024|                         # EXECUTION, close the candidate lifecycle ACCEPTED, emit no second
 4025|                         # TRADE_OPENED. `active_trade` is live by construction in this branch.
 4026|                         _live = self.state.active_trade
 4027|                         if _live is None or _live.status not in ("OPEN", "TP1"):
 4028|                             # Unreachable by construction (a closed order resets the setup before
 4029|                             # confirmation can run). Fail loudly rather than confirm nothing.
 4030|                             raise RuntimeError(
 4031|                                 "entry_semantics='resting_order' invariant violated: soft "
 4032|                                 "confirmation approved with no live resting order "
 4033|                                 f"(active_trade={'None' if _live is None else _live.status})"
 4034|                             )
 4035|                         self.sm.try_retest_to_execution(self.state, candle, self.ev_log)
 4036|                         self.ev_log.record(
 4037|                             "TRADE_CONFIRMED", candle,
 4038|                             reason=f"Soft confirmation approved: resting order {_live.id} confirmed",
 4039|                             metadata={"id": _live.id, "S_score": _effective_S},
 4040|                         )
 4041|                         action["action"]   = "TRADE_CONFIRMED"
 4042|                         action["trade_id"] = _live.id
 4043|                         self._record_accepted(candle, _live, _effective_S, _shadow_ctx,
 4044|                                               _shadow_disp_br, action)
 4045|                         action["state_after"] = self.state.current_state.name
 4046|                         return self._baseline_trace_finish(action)
 4047| 
 4048|                     # [entry-chain 2026-10-01] Build BEFORE the EXECUTION transition. The state
 4049|                     # used to move to EXECUTION first and `build_trade` ran after it; a refusal
 4050|                     # (e.g. inverted SL, 2024-06-03) then left the engine in EXECUTION with no
 4051|                     # trade, no event and no reset, and the summary reported 0 rejected. `build_trade`
 4052|                     # reads no `current_state`, so for a successful build the event order and every
 4053|                     # value are unchanged (STATE_TRANSITION, then TRADE_OPENED).
 4054|                     trade = self.executor.build_trade(self.state, self.risk)
 4055|                     if trade is None:
 4056|                         self._reject_failed_build(candle, _effective_S, action)
 4057|                         return self._baseline_trace_finish(action)
 4058|                     self.sm.try_retest_to_execution(self.state, candle, self.ev_log)
 4059| 
 4060|                     if trade:
 4061|                         self.executor.open_trade(trade, candle.timestamp)
 4062|                         # [STORY-83.11 §10 Q3d] N counts the entry bar: a TTL of N forces
 4063|                         # closure going into bar open_candle_index + N (matches
 4064|                         # pending_displacement_ttl_candles's counting convention, F-068).
 4065|                         trade.open_candle_index = self.state.current_candle_index
 4066|                         self.state.active_trade = trade
 4067|                         self.ev_log.record(
 4068|                             "TRADE_OPENED", candle,
 4069|                             direction=trade.direction.value,
 4070|                             price=trade.entry_price,
 4071|                             metadata={
 4072|                                 "id": trade.id,
 4073|                                 "session_name": _sess_name,
 4074|                                 "S_score": _effective_S,   # Phase 4b: log penalised score
 4075|                                 "sl": trade.sl_price,
 4076|                                 "tp1": trade.tp1_price,
 4077|                                 "tp2": trade.tp2_price,
 4078|                                 "risk_pct": trade.risk_pct,
 4079|                             },
 4080|                         )
 4081|                         action["action"]       = "TRADE_OPENED"
 4082|                         action["trade_id"]     = trade.id
 4083|                         action["risk_pct"]     = trade.risk_pct
 4084|                         # Embed live engine state so the backtest never needs to
 4085|                         # reach back into a static batch array for audit columns.
 4086|                         action["live_metrics"] = self.get_live_metrics()
 4087|                         # [TELEMETRY] candidate ACCEPTED + replay + temporal integrity events:
 4088|                         # shared with the resting-order confirm path (`_record_accepted`).
 4089|                         self._record_accepted(candle, trade, _effective_S, _shadow_ctx,
 4090|                                               _shadow_disp_br, action)
 4091| 
 4092|             elif self.state.soft_conf_candles >= self.config.soft_conf_max_candles:
 4093|                 # Evaluation window expired — no qualifying manifold found
 4094|                 self.state.evaluating_soft_conf = False
 4095|                 self.ev_log.record(
 4096|                     "CONFIRMATION_FAILED", candle,
 4097|                     reason=f"Soft confirmation not met within {self.config.soft_conf_max_candles} candles"
 4098|                 )
 4099|                 self._emit_retest_replay(candle, _effective_S, accepted=False,
 4100|                                          reject_reason="LOW_SCORE")
 4101|                 _flat = self._flatten_if_resting(candle, "Soft confirmation timeout")
 4102|                 self.sm.reset_to_range(
 4103|                     self.state, "Soft confirmation timeout", candle, self.ev_log
 4104|                 )
 4105|                 action["action"] = "TRADE_UNCONFIRMED" if _flat else "CONFIRMATION_FAILED"
 4106|                 if _flat:
 4107|                     action["reason"] = "Soft confirmation timeout"
 4108| 
 4109|             else:
 4110|                 # Still within window — continue evaluating
 4111|                 action["action"] = "EVALUATING_SOFT_CONF"
 4112|             
 4113| 
 4114|         action["state_after"] = self.state.current_state.name
 4115|         return self._baseline_trace_finish(action)
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.crt_bar_driver:CRTBarDriver.advance  src/runtime/crt_bar_driver.py:321  `def advance(self, candle: Candle) -> str:`  - Clock the bar in. Returns WARMUP, INIT or READY; only READY bars reach the engine.
- runtime.crt_bar_driver:CRTBarDriver.gap_reset  src/runtime/crt_bar_driver.py:360  `def gap_reset(self, candle: Candle,`  - [G4] Gap detection and the engine reset it forces. Returns True when it fired.
- runtime.crt_bar_driver:CRTBarDriver.apply_spread  src/runtime/crt_bar_driver.py:375  `def apply_spread(self, candle: Candle) -> None:`
- config_layer.crt_engine_v2:CRTEngine._begin_confirmation  src/config_layer/crt_engine_v2.py:3487  `def _begin_confirmation(self, candle: Candle, action: dict) -> None:`  - Confirmation service entry for a RETEST the constructor confirmed on this bar.
- config_layer.crt_engine_v2:CRTEngine._emit_retest_replay  src/config_layer/crt_engine_v2.py:3398  `def _emit_retest_replay(self, candle: "Candle", score: float, *,`  - [S0 telemetry, emit-only] Record a TERMINAL RETEST->EXECUTION decision (selected or
- config_layer.crt_engine_v2:CRTEngine._flatten_if_resting  src/config_layer/crt_engine_v2.py:3556  `def _flatten_if_resting(self, candle: Candle, reason: str) -> bool:`  - entry_semantics="resting_order" only: close the live resting order at this bar's CLOSE
- config_layer.htf_state:activation_allows  src/config_layer/htf_state.py:145  `def activation_allows(status: ObjectiveStatus, mode: str) -> bool:`
- config_layer.crt_engine_v2:CRTEngine._session_name_at  src/config_layer/crt_engine_v2.py:3446  `def _session_name_at(self, candle: Candle) -> str:`  - Session label for `candle` under the declared session basis -- a verbatim extraction of
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- config_layer.crt_engine_v2:CRTEngine._record_accepted  src/config_layer/crt_engine_v2.py:3599  `def _record_accepted(self, candle: Candle, trade: Trade, effective_s: float,`  - Candidate ACCEPTED telemetry, the RETEST_REPLAY row and the Phase-3b temporal integrity
- config_layer.crt_engine_v2:CRTEngine._reject_failed_build  src/config_layer/crt_engine_v2.py:3574  `def _reject_failed_build(self, candle: Candle, score: float, action: dict) -> None:`  - `build_trade` refused an otherwise-approved setup: record why, count it, reset.
- config_layer.crt_engine_v2:CRTEngine.get_live_metrics  src/config_layer/crt_engine_v2.py:4119  `def get_live_metrics(self) -> dict:`  - Return the engine's current live indicator state for execution auditing.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.record[3], ?.reset_bar[2], ?.step[5]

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


============================== PACKET A-0276 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0276 (tier A) - root runtime.crt_bar_driver:CRTShadowEngine.from_prod_config
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTShadowEngine.from_prod_config -> CRTBarDriver.build -> CRTBarDriver.build_engine -> CRTEngine.__init__ -> load_and_validate_state_contracts -> _load_yaml -> parse_state_contract -> _as_str_tuple
- Called from: (none in repo - entry point or dead code)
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
### runtime.crt_bar_driver:CRTShadowEngine.from_prod_config  (src/runtime/crt_bar_driver.py:428-444)
  428|     def from_prod_config(cls, instrument: str) -> "CRTShadowEngine":
  429|         """Built from the active production config the way the backtest CLI builds its engine."""
  430|         from config_layer.production_config import PROD_VERSION, load_prod_config_from_registry
  431|         from features.market_calendar import calendar_for_instrument
  432|         from runtime.backtest_v2 import BacktestConfig, MultiInstrumentRunner
  433| 
  434|         crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
  435|         bt_cfg = BacktestConfig.from_prod_config(
  436|             instrument=instrument,
  437|             pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
  438|             crt_config=crt_cfg,
  439|             scorer_mode="static",          # journal-side scorer only; never reaches the engine
  440|             allow_router_crt_config=False,
  441|             strategy_id="",
  442|         )
  443|         return cls(CRTBarDriver.build(bt_cfg, crt_cfg, calendar_for_instrument(instrument),
  444|                                       log=logging.getLogger("CRT.LiveShadow")))

### runtime.crt_bar_driver:CRTBarDriver.build  (src/runtime/crt_bar_driver.py:270-302)
  270|     def build(cls, bt_cfg, crt_cfg: CRTConfig, calendar, *, sweep_tracer=None,
  271|               log: Optional[logging.Logger] = None) -> "CRTBarDriver":
  272|         """Engine + clocks from a `BacktestConfig` and its `CRTConfig`, as the backtest builds them."""
  273|         from features.calendar_periods import BAR_MINUTES
  274|         from runtime.parent_crt_feed import ParentCRTFeed
  275| 
  276|         engine = cls.build_engine(bt_cfg, crt_cfg, sweep_tracer=sweep_tracer)
  277|         # F-075 caller: calendar-true parent CRT. None when parent_crt.enabled is false.
  278|         # Built BEFORE `htf` because [G2] "calendar" clock basis reuses `parent_feed.rule`.
  279|         parent_feed = ParentCRTFeed.from_prod_config(calendar)
  280|         if bt_cfg.htf_clock_basis == "calendar" and parent_feed is None:
  281|             raise ValueError(
  282|                 "BacktestConfig.htf_clock_basis='calendar' requires parent_crt.enabled=true "
  283|                 "(no timeframe to derive the calendar clock from)."
  284|             )
  285|         htf = HTFBuilder(
  286|             bt_cfg.htf_candles_per_range, bt_cfg.instrument,
  287|             clock_basis=bt_cfg.htf_clock_basis,
  288|             calendar_rule=parent_feed.rule if parent_feed is not None else None,
  289|             calendar=calendar,
  290|         )
  291|         return cls(
  292|             engine, htf=htf, parent_feed=parent_feed,
  293|             gap_reset_minutes=bt_cfg.gap_reset_minutes, gap_reset_enabled=bt_cfg.gap_reset_enabled,
  294|             warmup_candles=bt_cfg.warmup_candles,
  295|             htf_candles_per_range=bt_cfg.htf_candles_per_range,
  296|             bar_minutes=BAR_MINUTES[bt_cfg.timeframe],   # CH-timeframe-ssot-v1
  297|             simulated_spread_pct=bt_cfg.simulated_spread_pct,
  298|             session_fn=SessionLabeler(bt_cfg.session_window_basis,
  299|                                       bt_cfg.exchange_session_windows,
  300|                                       crt_cfg.session_windows),
  301|             log=log,
  302|         )

### runtime.crt_bar_driver:CRTBarDriver.build_engine  (src/runtime/crt_bar_driver.py:305-319)
  305|     def build_engine(bt_cfg, crt_cfg: CRTConfig, *, sweep_tracer=None) -> CRTEngine:
  306|         """The `CRTEngine` a `BacktestConfig` declares (every behaviour key passed explicitly)."""
  307|         return CRTEngine(
  308|             crt_cfg, sweep_tracer=sweep_tracer,
  309|             htf_reset_exempt_sweep=bt_cfg.htf_reset_exempt_sweep,   # [K23 F4]
  310|             sl_anchor=bt_cfg.sl_anchor,                             # [K23 F3]
  311|             exchange_session_windows=(                              # [K23 F2]
  312|                 bt_cfg.exchange_session_windows
  313|                 if bt_cfg.session_window_basis == "exchange_local" else None),
  314|             target_policy=bt_cfg.target_policy,                     # [STORY-83.11]
  315|             trade_ttl_candles=bt_cfg.trade_ttl_candles,             # [STORY-83.11]
  316|             decider=bt_cfg.decider,                                 # [STORY-83.11]
  317|             entry_semantics=bt_cfg.entry_semantics,                 # [entry-chain 2026-10-01]
  318|             retest_stop_guard=bt_cfg.retest_stop_guard,             # [entry-chain 2026-10-01]
  319|         )

### config_layer.crt_engine_v2:CRTEngine.__init__  (src/config_layer/crt_engine_v2.py:2975-3130)
 2975|     def __init__(self, config: CRTConfig,
 2976|                  sweep_tracer: Optional[SweepTraceLogger] = None,
 2977|                  intrabar_exits: Optional[bool] = None,
 2978|                  *,
 2979|                  htf_reset_exempt_sweep: bool,
 2980|                  sl_anchor: str,
 2981|                  exchange_session_windows: Optional[dict],
 2982|                  target_policy: str,
 2983|                  trade_ttl_candles: Optional[int],
 2984|                  decider: str,
 2985|                  entry_semantics: str,
 2986|                  retest_stop_guard: bool):
 2987|         # EPIC-84 (no defaults): every behaviour argument is required and declared. None stays a
 2988|         # declared value where it means "off" (exchange_session_windows=None: static windows;
 2989|         # trade_ttl_candles=None: no time-stop). Production callers use CRTEngine.from_setup.
 2990|         # Config MUST be provided (ConfigBuilder.from_production / load_prod_config_from_registry).
 2991|         # There is no fallback config (EPIC-84: no defaults).
 2992|         if config is None:
 2993|             raise ValueError(
 2994|                 "CRTEngine requires an explicit CRTConfig. "
 2995|                 "Use ConfigBuilder.from_production(instrument) to create one."
 2996|             )
 2997|         self.config    = config
 2998|         # [trust-layer F2] Resolve the exit-trigger model ONCE (not per candle).
 2999|         # Precedence: explicit arg > env TRUST_INTRABAR_TOUCH (ad-hoc override) >
 3000|         # crt_engine.exit_model config > default intrabar_touch.
 3001|         import os as _os
 3002|         _env = _os.environ.get("TRUST_INTRABAR_TOUCH")
 3003|         if intrabar_exits is not None:
 3004|             self._intrabar_exits = bool(intrabar_exits)
 3005|         elif _env is not None:
 3006|             self._intrabar_exits = (_env == "1")
 3007|         else:
 3008|             self._intrabar_exits = (str(self.config.exit_model) == "intrabar_touch")
 3009|         # Phase-1 state contracts: load + validate once at construction (WHO declarations).
 3010|         # Phase-Topology: legal transition graph is built from the loaded WHO bundle and
 3011|         # injected into StateMachine (Python try_* guards unchanged; no model dispatch).
 3012|         from config_layer.state_contract_loader import load_and_validate_state_contracts
 3013|         from config_layer.state_topology import build_runtime_transition_graph_from_bundle
 3014|         self.state_contracts = load_and_validate_state_contracts()
 3015|         self.runtime_transitions = build_runtime_transition_graph_from_bundle(
 3016|             self.state_contracts
 3017|         )
 3018|         self.detector  = RangeDetector(self.config)
 3019|         self.telemetry = TelemetryCollector()
 3020|         self.sm        = StateMachine(
 3021|             self.config, self.telemetry, valid_transitions=self.runtime_transitions
 3022|         )
 3023|         self.risk      = UltronRiskEngine(self.config)
 3024|         self.executor = ExecutionEngine(
 3025|             self.config, sl_anchor=sl_anchor, target_policy=target_policy,  # [K23 F3] / [83.11]
 3026|         )
 3027|         # [STORY-83.11 §3.2 key 3] Not a CRTConfig field; fed from setup.trade_ttl_candles.
 3028|         # None (default) = no time-stop = today. See §6 for the seam/pricing/counting contract
 3029|         # (§10 Q3): checked here in process_candle (§6.2 engine-side seam), NOT inside
 3030|         # ExecutionEngine.update_trade — that signature is deliberately kept stable because
 3031|         # research parity floors bind to it (see the SEM-021 kill comment just above its call
 3032|         # site). A dedicated `close_timeout` mirrors `close_structural`'s shape instead.
 3033|         if trade_ttl_candles is not None and (
 3034|             not isinstance(trade_ttl_candles, int)
 3035|             or isinstance(trade_ttl_candles, bool)
 3036|             or trade_ttl_candles < 1
 3037|         ):
 3038|             raise ValueError(
 3039|                 f"trade_ttl_candles must be an int >= 1 or None, got {trade_ttl_candles!r}"
 3040|             )
 3041|         self.trade_ttl_candles = trade_ttl_candles
 3042|         # [STORY-83.11 §3.2 key 4 / §5] Not a CRTConfig field; fed from setup.decider.
 3043|         # "engine" (default) = today: the state machine founds the trade. "resolver" = mode C
 3044|         # (STORY-83.11b): the CRTStateResolver founds the RETEST -- range, sweep, displacement
 3045|         # and retest candle -- handed over through the founding sidecar
 3046|         # (charts.resolver_overlay.load_founding_map -> set_founding_map), and the engine's own
 3047|         # soft-confirmation / UltronRiskEngine.approve_with_soft_conf / build_trade path decides
 3048|         # execution unchanged (reuse of the one risk authority, not a second copy). In this
 3049|         # mode the engine skips its own EXPANSION->RETEST founding. A comparison arm, never a
 3050|         # parity claim (F-069).
 3051|         if decider not in ("engine", "resolver"):
 3052|             raise ValueError(f"decider must be 'engine' or 'resolver', got {decider!r}")
 3053|         self.decider = decider
 3054|         # [entry-chain 2026-10-01] Not CRTConfig fields; fed from setup.entry_semantics /
 3055|         # setup.retest_stop_guard.
 3056|         #   entry_semantics "approval_bar_legacy" = today: the trade is BUILT at the RETEST close
 3057|         #     but OPENED one bar later, on the soft-confirmation approval bar, which is never
 3058|         #     walked for SL/TP. "resting_order" = the order fills at the RETEST close and every
 3059|         #     soft-confirmation bar is walked; an unconfirmed setup is flattened at that bar's close.
 3060|         #   retest_stop_guard False = today. True = an EXPANSION whose bar CLOSE reaches the stop a
 3061|         #     trade built on that bar would use (ExecutionEngine.stop_price) ends the setup, so a
 3062|         #     RETEST can only be founded on a setup whose stop has never been breached.
 3063|         if entry_semantics not in ("approval_bar_legacy", "resting_order"):
 3064|             raise ValueError(
 3065|                 "entry_semantics must be 'approval_bar_legacy' or 'resting_order', "
 3066|                 f"got {entry_semantics!r}"
 3067|             )
 3068|         if not isinstance(retest_stop_guard, bool):
 3069|             raise ValueError(f"retest_stop_guard must be a bool, got {retest_stop_guard!r}")
 3070|         if entry_semantics == "resting_order" and decider == "resolver":
 3071|             # Mode C founds its RETEST in `_found_retest_from_resolver`, a separate comparison
 3072|             # arm (never a parity claim, F-069). Resting-order placement is only wired at the
 3073|             # engine's own RETEST commit; fail closed rather than run mode C with legacy timing.
 3074|             raise ValueError(
 3075|                 "entry_semantics='resting_order' is not supported with decider='resolver' "
 3076|                 "(mode C founds its RETEST outside the engine's RETEST commit)"
 3077|             )
 3078|         self.entry_semantics = entry_semantics
 3079|         self._retest_stop_guard = retest_stop_guard
 3080|         # Mode C only: {bar timestamp (isoformat) -> founding row}. None until set_founding_map.
 3081|         self._founding_map: Optional[dict] = None
 3082|         # Candle buffer cap. "engine": atr_period * atr_buffer_multiplier (today, 42 on v5) --
 3083|         # unchanged. "resolver": widened to also span a full SWEEP -> (DISPLACEMENT) -> EXPANSION
 3084|         # -> RETEST lifetime, because the handed-over sweep/displacement candles are looked up
 3085|         # here by timestamp and an EXPANSION can last up to max_expansion_age_candles. ATR is
 3086|         # unaffected (compute_atr windows the last atr_period true ranges).
 3087|         _atr_cap = config.atr_period * config.atr_buffer_multiplier
 3088|         self._buffer_cap = _atr_cap if decider == "engine" else (
 3089|             _atr_cap + config.max_sweep_age_candles + config.max_expansion_age_candles
 3090|             + config.pending_displacement_ttl_candles
 3091|         )
 3092|         self.reset_lg = ResetLogic(self.config, htf_reset_exempt_sweep=htf_reset_exempt_sweep)
 3093|         # [K23 F2] Not a CRTConfig field (census pins); fed from backtest.exchange_session_windows.
 3094|         # None = legacy static windows. Set = each session is defined in its own exchange zone
 3095|         # and resolved per date via features.broker_clock (filter AND score_time share it).
 3096|         self._exchange_windows = None
 3097|         if exchange_session_windows is not None:
 3098|             from features.broker_clock import parse_exchange_session_windows
 3099|             self._exchange_windows = parse_exchange_session_windows(exchange_session_windows)
 3100|             # Fail-closed: an allowed session that no window can ever produce would silently
 3101|             # never admit. OVERLAP is exempt — a derived name the legacy filter never emits
 3102|             # either (only session_windows keys are matched), so it is inert in both modes.
 3103|             _unproducible = [s for s in self.config.allowed_sessions
 3104|                              if s not in self._exchange_windows and s != "OVERLAP"]
 3105|             if _unproducible:
 3106|                 raise ValueError(
 3107|                     f"allowed_sessions {_unproducible} have no exchange_session_windows entry "
 3108|                     f"(declared: {list(self._exchange_windows)}); they could never be admitted.")
 3109|             self.risk.exchange_windows = self._exchange_windows
 3110|         self.state    = EngineState()
 3111|         self.ev_log   = EventLogger(self.state)    # [PATCH 4]
 3112|         # B2: the structural dispatch; builds on self.state.setup (the one SetupContext).
 3113|         self.constructor = CRTConstructor(self)
 3114|         self.candle_buffer: list[Candle] = []
 3115|         self._sweep_tracer = sweep_tracer           # Layer 0 sweep trace (optional)
 3116|         self.log = logging.getLogger("CRT.Orchestrator")
 3117|         # Optional baseline bar-trace hooks (default None — production behavior unchanged).
 3118|         self.baseline_trace = None
 3119|         # CH-corpus-clock-contract-v1: candle timestamps are canonical UTC and
 3120|         # `config.session_windows` is authored in UTC, so the session filter compares them
 3121|         # directly — there is no basis selector and no per-candle conversion any more.
 3122|         from config_layer.production_config import get_prod_section
 3123|         # CH-htfcrt-parent-candle-smc-v1 (2026-08-15): resolve ONCE (hot loop). enabled:false (v2_multi_2026_04) means process_candle's
 3124|         # parent_state gate below is a structural no-op regardless of what a caller passes —
 3125|         # byte-identical behavior on this config. See config comment "_comment_parent_crt".
 3126|         _pc = get_prod_section("parent_crt")
 3127|         self._parent_crt_enabled = bool(_pc["enabled"])
 3128|         _og = _pc["objective_gate"]
 3129|         self._objective_gate_enabled = bool(_og["enabled"])
 3130|         self._objective_gate_mode = str(_og["mode"])

### config_layer.state_contract_loader:load_and_validate_state_contracts  (src/config_layer/state_contract_loader.py:199-314)
  199| def load_and_validate_state_contracts(
  200|     path: Path | str | None = None,
  201|     *,
  202|     force_reload: bool = False,
  203| ) -> StateContractBundle:
  204|     """
  205|     Load + fully validate state contracts from active_models.yaml.
  206| 
  207|     Fail-closed. Caches the validated bundle process-wide unless force_reload.
  208|     """
  209|     global _CACHE
  210|     if _CACHE is not None and not force_reload and path is None:
  211|         return _CACHE
  212| 
  213|     am_path = Path(path) if path is not None else _DEFAULT_ACTIVE_MODELS
  214|     doc = _load_yaml(am_path)
  215| 
  216|     try:
  217|         crt = doc["crt"]
  218|         runtime = crt["runtime"]
  219|     except (KeyError, TypeError) as exc:
  220|         raise StateContractError(
  221|             "active_models.yaml missing crt.runtime — cannot locate state_contracts"
  222|         ) from exc
  223| 
  224|     schema_ver = runtime.get("state_contract_schema_version")
  225|     if schema_ver is None:
  226|         raise StateContractError(
  227|             "crt.runtime.state_contract_schema_version is required "
  228|             f"(expected {SCHEMA_VERSION!r})"
  229|         )
  230|     if str(schema_ver) != SCHEMA_VERSION:
  231|         raise StateContractError(
  232|             f"state_contract_schema_version={schema_ver!r} unsupported; "
  233|             f"expected {SCHEMA_VERSION!r}"
  234|         )
  235| 
  236|     raw_contracts = runtime.get("state_contracts")
  237|     if raw_contracts is None:
  238|         raise StateContractError("crt.runtime.state_contracts is required")
  239|     if not isinstance(raw_contracts, dict):
  240|         raise StateContractError(
  241|             f"crt.runtime.state_contracts must be a mapping, got {type(raw_contracts).__name__}"
  242|         )
  243|     if not raw_contracts:
  244|         raise StateContractError("crt.runtime.state_contracts is empty")
  245| 
  246|     # ── Parse each state ────────────────────────────────────────────────────
  247|     contracts: dict[str, StateContract] = {}
  248|     for state_id, body in raw_contracts.items():
  249|         if not isinstance(state_id, str):
  250|             raise StateContractError(
  251|                 f"state_contracts key must be str, got {type(state_id).__name__}"
  252|             )
  253|         contracts[state_id] = parse_state_contract(state_id, body)
  254| 
  255|     # ── State-set parity ────────────────────────────────────────────────────
  256|     _validate_state_set(set(contracts))
  257| 
  258|     # ── Transition graph parity (declaration only) ──────────────────────────
  259|     yaml_trans = runtime.get("valid_transitions")
  260|     if yaml_trans is None:
  261|         raise StateContractError(
  262|             "crt.runtime.valid_transitions is required for transition-graph parity"
  263|         )
  264|     transitions = _validate_transition_graph(yaml_trans)
  265| 
  266|     # Graph keys must match contract states
  267|     if set(transitions) != set(contracts):
  268|         raise StateContractError(
  269|             "valid_transitions keys must equal state_contracts keys: "
  270|             f"trans={sorted(transitions)} contracts={sorted(contracts)}"
  271|         )
  272| 
  273|     # ── FM resolution (Phase-2 shared fm_resolve) ───────────────────────────
  274|     for sc in contracts.values():
  275|         for fm_id in sc.required_fm:
  276|             if not fm_id.startswith("FM-"):
  277|                 raise StateContractError(
  278|                     f"state_contracts.{sc.state_id}.required_fm: {fm_id!r} "
  279|                     f"is not an FM ID (expected FM-0NN form)"
  280|                 )
  281|             _resolve_fm(fm_id)
  282| 
  283|     # ── Config keys ─────────────────────────────────────────────────────────
  284|     crt_fields = _crt_config_field_names()
  285|     for sc in contracts.values():
  286|         for key in sc.config_keys:
  287|             _validate_config_key(key, crt_fields)
  288| 
  289|     # ── Model IDs (no dispatch) ─────────────────────────────────────────────
  290|     model_ids = _canonical_model_ids(doc)
  291|     for sc in contracts.values():
  292|         for mid in sc.eligible_models:
  293|             _validate_model_id(mid, model_ids)
  294| 
  295|     # Deterministic key order: CRTState enum order
  296|     ordered_contracts = {
  297|         s.name: contracts[s.name] for s in CRTState if s.name in contracts
  298|     }
  299| 
  300|     bundle = freeze_bundle(
  301|         ordered_contracts,
  302|         transitions,
  303|         schema_version=str(schema_ver),
  304|         source_path=str(am_path.resolve()),
  305|     )
  306|     log.info(
  307|         "State contracts loaded: states=%d schema=%s path=%s",
  308|         len(bundle.contracts),
  309|         bundle.schema_version,
  310|         bundle.source_path,
  311|     )
  312|     if path is None:
  313|         _CACHE = bundle
  314|     return bundle

### config_layer.state_contract_loader:_load_yaml  (src/config_layer/state_contract_loader.py:54-66)
   54| def _load_yaml(path: Path) -> dict:
   55|     try:
   56|         import yaml
   57|     except ImportError as exc:  # pragma: no cover
   58|         raise StateContractError(
   59|             "PyYAML is required to load state contracts from active_models.yaml"
   60|         ) from exc
   61|     if not path.exists():
   62|         raise StateContractError(f"active_models path not found: {path}")
   63|     data = yaml.safe_load(path.read_text(encoding="utf-8"))
   64|     if not isinstance(data, dict):
   65|         raise StateContractError(f"{path}: root must be a mapping")
   66|     return data

### config_layer.state_contract:parse_state_contract  (src/config_layer/state_contract.py:123-147)
  123| def parse_state_contract(state_id: str, raw: object) -> StateContract:
  124|     """Parse one state block; fail-closed on unknown fields / bad types."""
  125|     if not isinstance(raw, dict):
  126|         raise TypeError(
  127|             f"state_contracts.{state_id} must be a mapping, got {type(raw).__name__}"
  128|         )
  129|     unknown = set(raw.keys()) - ALLOWED_STATE_CONTRACT_FIELDS
  130|     if unknown:
  131|         raise ValueError(
  132|             f"state_contracts.{state_id}: unknown field(s) {sorted(unknown)}; "
  133|             f"allowed={sorted(ALLOWED_STATE_CONTRACT_FIELDS)}"
  134|         )
  135|     for req in ALLOWED_STATE_CONTRACT_FIELDS:
  136|         if req not in raw:
  137|             raise ValueError(
  138|                 f"state_contracts.{state_id}: missing required field {req!r}"
  139|             )
  140|     return StateContract(
  141|         state_id=state_id,
  142|         required_fm=_as_str_tuple(raw["required_fm"], field="required_fm", state_id=state_id),
  143|         config_keys=_as_str_tuple(raw["config_keys"], field="config_keys", state_id=state_id),
  144|         eligible_models=_as_str_tuple(
  145|             raw["eligible_models"], field="eligible_models", state_id=state_id
  146|         ),
  147|     )

### config_layer.state_contract:_as_str_tuple  (src/config_layer/state_contract.py:89-120)
   89| def _as_str_tuple(values: Sequence[object], *, field: str, state_id: str) -> tuple[str, ...]:
   90|     if not isinstance(values, (list, tuple)):
   91|         raise TypeError(
   92|             f"state_contracts.{state_id}.{field} must be a list, got {type(values).__name__}"
   93|         )
   94|     out: list[str] = []
   95|     seen: set[str] = set()
   96|     for i, v in enumerate(values):
   97|         if isinstance(v, bool) or isinstance(v, (int, float)):
   98|             raise ValueError(
   99|                 f"state_contracts.{state_id}.{field}[{i}] must be a string id, "
  100|                 f"not a numeric/boolean value ({v!r}) — thresholds/formulas forbidden"
  101|             )
  102|         if not isinstance(v, str):
  103|             raise TypeError(
  104|                 f"state_contracts.{state_id}.{field}[{i}] must be str, got {type(v).__name__}"
  105|             )
  106|         if not v.strip():
  107|             raise ValueError(f"state_contracts.{state_id}.{field}[{i}] is empty")
  108|         # Reject formula / expression injection
  109|         if any(ch in v for ch in ("=", "*", "/", "(", ")", " ", "\t", "\n")):
  110|             raise ValueError(
  111|                 f"state_contracts.{state_id}.{field}[{i}]={v!r} looks like an "
  112|                 f"expression/formula — only bare IDs allowed"
  113|             )
  114|         if v in seen:
  115|             raise ValueError(
  116|                 f"state_contracts.{state_id}.{field}: duplicate id {v!r}"
  117|             )
  118|         seen.add(v)
  119|         out.append(v)
  120|     return tuple(out)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- features.market_calendar:calendar_for_instrument  src/features/market_calendar.py:107  `def calendar_for_instrument(symbol: Optional[str]) -> CalendarSpec:`
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- runtime.crt_bar_driver:SessionLabeler.__init__  src/runtime/crt_bar_driver.py:207  `def __init__(self, session_window_basis: str,`
- config_layer.state_topology:build_runtime_transition_graph_from_bundle  src/config_layer/state_topology.py:96  `def build_runtime_transition_graph_from_bundle(bundle) -> Mapping[CRTState, tuple[CRTState, ...]]:`  - Build graph from a StateContractBundle.transitions mapping.
- config_layer.crt_engine_v2:RangeDetector.__init__  src/config_layer/crt_engine_v2.py:931  `def __init__(self, config: CRTConfig):`
- config_layer.crt_engine_v2:TelemetryCollector.__init__  src/config_layer/crt_engine_v2.py:400  `def __init__(self) -> None:`
- config_layer.crt_engine_v2:StateMachine.__init__  src/config_layer/crt_engine_v2.py:1039  `def __init__(`
- config_layer.crt_engine_v2:UltronRiskEngine.__init__  src/config_layer/crt_engine_v2.py:2125  `def __init__(self, config: CRTConfig):`
- config_layer.crt_engine_v2:ExecutionEngine.__init__  src/config_layer/crt_engine_v2.py:2486  `def __init__(`
- config_layer.crt_engine_v2:ResetLogic.__init__  src/config_layer/crt_engine_v2.py:2916  `def __init__(self, config: CRTConfig, *, htf_reset_exempt_sweep: bool):`
- features.broker_clock:parse_exchange_session_windows  src/features/broker_clock.py:133  `def parse_exchange_session_windows(raw: Mapping[str, Mapping[str, str]]) -> dict[str, ExchangeWindow]:`  - Validate + parse `backtest.exchange_session_windows`. Fail-closed: never guesses.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], cls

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


============================== PACKET A-0277 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0277 (tier A) - root runtime.crt_baseline_trace:CRTBaselineTraceHooks.reset_bar
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTBaselineTraceHooks.reset_bar -> CRTBaselineTraceHooks.record_guard [i] -> _jsonable -> build_bar_record [i] -> classify_output [i] -> sha256_file [i] -> git_meta [i]
- Called from: runtime.crt_construction_trace:ConstructionTraceEmitter.emit, scripts.analysis.xauusd_crt_baseline_trace:effective_config_snapshot, scripts.analysis.xauusd_crt_baseline_trace:main, scripts.analysis.xauusd_crt_transition_trace:deep_jsonable, scripts.analysis.xauusd_crt_transition_trace:effective_config_snapshot

CODE (only these functions are under review; STUBS are context only)
### runtime.crt_baseline_trace:CRTBaselineTraceHooks.reset_bar  (src/runtime/crt_baseline_trace.py:106-117)
  106|     def reset_bar(self) -> None:
  107|         self._guard_order = 0
  108|         self.guards = []
  109|         self.crt_inputs = []
  110|         self.config_reads = []
  111|         self.warnings = []
  112|         self.exceptions = []
  113|         self.state_before = None
  114|         self.state_after = None
  115|         self.snapshot_before = {}
  116|         self.snapshot_after = {}
  117|         self.action = {}

### runtime.crt_baseline_trace:CRTBaselineTraceHooks.record_guard  (src/runtime/crt_baseline_trace.py:119-193)
  119|     def record_guard(
  120|         self,
  121|         *,
  122|         guard_id: str,
  123|         guard_name: str,
  124|         source_location: str,
  125|         from_state: str,
  126|         candidate_to_state: str,
  127|         result: bool,
  128|         operator: str = "",
  129|         operands: Optional[list[dict]] = None,
  130|         thresholds: Optional[list[dict]] = None,
  131|         short_circuit_status: str = "NONE",
  132|         failure_reason: Optional[str] = None,
  133|     ) -> None:
  134|         if not self.enabled:
  135|             return
  136|         self._guard_order += 1
  137|         ops = [
  138|             OperandRec(**{**o, "runtime_value": _jsonable(o.get("runtime_value"))})
  139|             if isinstance(o, dict)
  140|             else o
  141|             for o in (operands or [])
  142|         ]
  143|         ths = [
  144|             ThresholdRec(**{**t, "runtime_value": _jsonable(t.get("runtime_value"))})
  145|             if isinstance(t, dict)
  146|             else t
  147|             for t in (thresholds or [])
  148|         ]
  149|         self.guards.append(
  150|             GuardRec(
  151|                 evaluation_order=self._guard_order,
  152|                 guard_id=guard_id,
  153|                 guard_name=guard_name,
  154|                 source_location=source_location,
  155|                 from_state=from_state,
  156|                 candidate_to_state=candidate_to_state,
  157|                 operands=ops,  # type: ignore[arg-type]
  158|                 operator=operator,
  159|                 thresholds=ths,  # type: ignore[arg-type]
  160|                 result=result,
  161|                 short_circuit_status=short_circuit_status,
  162|                 failure_reason=failure_reason,
  163|             )
  164|         )
  165|         # collect inputs/config from operands/thresholds
  166|         for o in operands or []:
  167|             if not isinstance(o, dict):
  168|                 continue
  169|             self.crt_inputs.append(
  170|                 {
  171|                     "name": o.get("name"),
  172|                     "runtime_value": _jsonable(o.get("runtime_value")),
  173|                     "source_class": o.get("source_class"),
  174|                     "source_name": o.get("source_name"),
  175|                     "source_location": o.get("source_location"),
  176|                     "formula_id": o.get("formula_id"),
  177|                     "feature_id": o.get("feature_id"),
  178|                     "config_key": o.get("config_key"),
  179|                     "provenance_status": o.get("provenance_status", "PROVEN"),
  180|                 }
  181|             )
  182|         for t in thresholds or []:
  183|             if not isinstance(t, dict):
  184|                 continue
  185|             self.config_reads.append(
  186|                 {
  187|                     "config_key": t.get("config_key"),
  188|                     "effective_value": _jsonable(t.get("runtime_value")),
  189|                     "name": t.get("name"),
  190|                     "config_source": t.get("config_source"),
  191|                     "read_location": t.get("read_location"),
  192|                 }
  193|             )

### runtime.crt_baseline_trace:_jsonable  (src/runtime/crt_baseline_trace.py:24-47)
   24| def _jsonable(v: Any) -> Any:
   25|     if v is None or isinstance(v, (str, int, bool)):
   26|         return v
   27|     if isinstance(v, float):
   28|         if math.isnan(v) or math.isinf(v):
   29|             return {"__nonfinite__": True, "repr": repr(v)}
   30|         return v
   31|     if hasattr(v, "name"):  # Enum
   32|         try:
   33|             return v.name
   34|         except Exception:
   35|             pass
   36|     if hasattr(v, "isoformat"):
   37|         try:
   38|             return v.isoformat()
   39|         except Exception:
   40|             pass
   41|     if isinstance(v, (list, tuple)):
   42|         return [_jsonable(x) for x in v]
   43|     if isinstance(v, dict):
   44|         return {str(k): _jsonable(val) for k, val in v.items()}
   45|     if dataclasses.is_dataclass(v) and not isinstance(v, type):
   46|         return _jsonable(asdict(v))
   47|     return repr(v)

### runtime.crt_baseline_trace:build_bar_record  (src/runtime/crt_baseline_trace.py:250-379)
  250| def build_bar_record(
  251|     *,
  252|     identity: dict,
  253|     raw_bar: dict,
  254|     canonical_features: dict,
  255|     hooks: CRTBaselineTraceHooks,
  256|     effective_config: dict,
  257|     events_emitted: list,
  258|     output_classification: str,
  259| ) -> dict:
  260|     guards = []
  261|     for g in hooks.guards:
  262|         guards.append(
  263|             {
  264|                 "evaluation_order": g.evaluation_order,
  265|                 "guard_id": g.guard_id,
  266|                 "guard_name": g.guard_name,
  267|                 "source_location": g.source_location,
  268|                 "from_state": g.from_state,
  269|                 "candidate_to_state": g.candidate_to_state,
  270|                 "operands": [asdict(o) if dataclasses.is_dataclass(o) else o for o in g.operands],
  271|                 "operator": g.operator,
  272|                 "thresholds": [asdict(t) if dataclasses.is_dataclass(t) else t for t in g.thresholds],
  273|                 "result": g.result,
  274|                 "short_circuit_status": g.short_circuit_status,
  275|                 "failure_reason": g.failure_reason,
  276|             }
  277|         )
  278| 
  279|     true_guards = [g for g in guards if g.get("result") is True]
  280|     selected = None
  281|     transition_selected = False
  282|     if hooks.state_before != hooks.state_after:
  283|         transition_selected = True
  284|         selected = {
  285|             "transition_selected": True,
  286|             "from_state": hooks.state_before,
  287|             "to_state": hooks.state_after,
  288|             "selection_location": "CRTEngine.process_candle / StateMachine",
  289|             "winning_guard_id": true_guards[-1]["guard_id"] if true_guards else None,
  290|             "selection_reason": (hooks.action or {}).get("action"),
  291|         }
  292|     else:
  293|         selected = {
  294|             "transition_selected": False,
  295|             "from_state": hooks.state_before,
  296|             "to_state": hooks.state_after,
  297|             "selection_location": "CRTEngine.process_candle",
  298|             "winning_guard_id": None,
  299|             "selection_reason": (hooks.action or {}).get("action"),
  300|         }
  301| 
  302|     missing = []
  303|     for k, ok in [
  304|         ("raw_bar", bool(raw_bar)),
  305|         ("canonical_features", bool(canonical_features.get("feature_count") == 38)),
  306|         ("state_before", hooks.state_before is not None),
  307|         ("state_after", hooks.state_after is not None),
  308|     ]:
  309|         if not ok:
  310|             missing.append(k)
  311| 
  312|     nonfinite = []
  313|     vals = canonical_features.get("values_by_name") or {}
  314|     for name, v in vals.items():
  315|         if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
  316|             nonfinite.append(name)
  317|         if isinstance(v, dict) and v.get("__nonfinite__"):
  318|             nonfinite.append(name)
  319| 
  320|     status = "COMPLETE"
  321|     if missing or nonfinite:
  322|         status = "PARTIAL"
  323|     if hooks.exceptions:
  324|         status = "FAILED"
  325| 
  326|     unknown_prov = [
  327|         i for i in hooks.crt_inputs if i.get("provenance_status") == "UNKNOWN"
  328|     ]
  329| 
  330|     return {
  331|         "trace_identity": identity,
  332|         "raw_bar": raw_bar,
  333|         "canonical_features": canonical_features,
  334|         "crt_inputs": {"inputs": hooks.crt_inputs},
  335|         "effective_config": effective_config,
  336|         "state_transition": {
  337|             "state_before": hooks.state_before,
  338|             "state_after": hooks.state_after,
  339|             "state_changed": hooks.state_before != hooks.state_after,
  340|             "persistent_state_snapshot_before": hooks.snapshot_before,
  341|             "persistent_state_snapshot_after": hooks.snapshot_after,
  342|             "guards_evaluated": guards,
  343|             "selected_transition": selected,
  344|             "action": hooks.action,
  345|         },
  346|         "outputs": {
  347|             "returned_value": hooks.action,
  348|             "events_emitted": events_emitted,
  349|             "trade_output": (hooks.snapshot_after or {}).get("active_trade"),
  350|             "rejection": None
  351|             if "REJECT" not in str((hooks.action or {}).get("action", "")).upper()
  352|             and "FILTER" not in str((hooks.action or {}).get("action", "")).upper()
  353|             else hooks.action,
  354|             "diversion": None
  355|             if (hooks.action or {}).get("action") not in ("RESET", "SWEEP_EXPIRED", "SHADOW_LEAK", "EXPANSION_EXPIRED")
  356|             else hooks.action,
  357|             "output_classification": output_classification,
  358|         },
  359|         "integrity": {
  360|             "trace_complete": status == "COMPLETE",
  361|             "raw_bar_complete": "raw_bar" not in missing,
  362|             "canonical_feature_complete": "canonical_features" not in missing,
  363|             "canonical_feature_count": canonical_features.get("feature_count"),
  364|             "crt_input_provenance_complete": len(unknown_prov) == 0,
  365|             "effective_config_complete": bool(effective_config),
  366|             "state_before_captured": hooks.state_before is not None,
  367|             "guards_complete": True,  # all observed evaluation points recorded
  368|             "state_after_captured": hooks.state_after is not None,
  369|             "outputs_complete": bool(hooks.action is not None),
  370|             "missing_fields": missing,
  371|             "unknown_provenance": unknown_prov,
  372|             "nonfinite_features": nonfinite,
  373|             "exceptions": hooks.exceptions,
  374|             "warnings": hooks.warnings,
  375|             "status": status,
  376|             "evaluated_guard_count": len(guards),
  377|             "true_guard_count": len(true_guards),
  378|         },
  379|     }

### runtime.crt_baseline_trace:classify_output  (src/runtime/crt_baseline_trace.py:382-404)
  382| def classify_output(action: dict) -> str:
  383|     a = str((action or {}).get("action") or "NONE")
  384|     if a == "NONE":
  385|         return "NO_OUTPUT"
  386|     if "TRADE_OPENED" in a or a.startswith("TRADE_"):
  387|         if "OPENED" in a:
  388|             return "TRADE_OPENED"
  389|         return "TRADE_EVENT"
  390|     if "REJECT" in a or a == "FILTER_REJECTED":
  391|         return "REJECTED"
  392|     if a in ("RESET", "SWEEP_EXPIRED", "SHADOW_LEAK", "EXPANSION_EXPIRED", "EXPANSION_TTL_RESET"):
  393|         return "DIVERTED"
  394|     if a in (
  395|         "SWEEP_DETECTED",
  396|         "DISPLACEMENT_CONFIRMED",
  397|         "EXPANSION_CONFIRMED",
  398|         "RETEST_CONFIRMED",
  399|         "SHADOW_SWEEP_DETECTED",
  400|         "SHADOW_EXPANSION_CONFIRMED",
  401|         "BEGIN_SOFT_CONF",
  402|     ):
  403|         return "TRADE_CANDIDATE" if "RETEST" in a or "DISPLACEMENT" in a or "EXPANSION" in a else "STATE_EVENT"
  404|     return "STATE_EVENT"

### runtime.crt_baseline_trace:sha256_file  (src/runtime/crt_baseline_trace.py:407-412)
  407| def sha256_file(path: Path) -> str:
  408|     h = hashlib.sha256()
  409|     with path.open("rb") as f:
  410|         for chunk in iter(lambda: f.read(1 << 20), b""):
  411|             h.update(chunk)
  412|     return h.hexdigest()

### runtime.crt_baseline_trace:git_meta  (src/runtime/crt_baseline_trace.py:415-431)
  415| def git_meta(root: Path) -> dict:
  416|     import subprocess
  417| 
  418|     def run(args: list[str]) -> str:
  419|         try:
  420|             r = subprocess.run(args, cwd=str(root), capture_output=True, text=True, check=True)
  421|             return r.stdout.strip()
  422|         except Exception:
  423|             return "UNKNOWN"
  424| 
  425|     commit = run(["git", "rev-parse", "HEAD"])
  426|     dirty = run(["git", "status", "--porcelain"])
  427|     return {
  428|         "repository_commit": commit,
  429|         "dirty_worktree_status": "DIRTY" if dirty else "CLEAN",
  430|         "dirty_worktree_detail_lines": len(dirty.splitlines()) if dirty and dirty != "UNKNOWN" else 0,
  431|     }

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], run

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


============================== PACKET A-0278 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0278 (tier A) - root runtime.crt_construction_trace:ConstructionTraceConfig.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConstructionTraceConfig.from_prod_config -> _require -> ConstructionTraceEmitter.path [i] -> ConstructionTraceEmitter.rows_written [i] -> ConstructionTraceEmitter.agreement_rate [i] -> ConstructionTraceEmitter.emit_warmup [i] -> ConstructionTraceEmitter.close [i] -> ConstructionTraceEmitter.flush
- Called from: runtime.crt_construction_trace:ConstructionTraceEmitter._write
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 

CODE (only these functions are under review; STUBS are context only)
### runtime.crt_construction_trace:ConstructionTraceConfig.from_prod_config  (src/runtime/crt_construction_trace.py:162-200)
  162|     def from_prod_config(cls, version: Optional[str] = None) -> Optional["ConstructionTraceConfig"]:
  163|         """None when the section is absent (v3 and earlier) or `enabled` is false.
  164| 
  165|         Mirrors `bar_structure_snapshot.SnapshotConfig.from_prod_config`'s discipline exactly:
  166|         absent section -> None (predates this feature), present-but-incomplete -> fail fast.
  167|         """
  168|         from config_layer.production_config import get_prod_section
  169| 
  170|         try:
  171|             section = get_prod_section("crt_construction_trace", version=version)
  172|         except (RuntimeError, KeyError):
  173|             return None
  174|         if not bool(_require(section, "enabled")):
  175|             return None
  176|         declared = str(_require(section, "schema_version"))
  177|         if declared != TRACE_SCHEMA_VERSION:
  178|             raise ValueError(
  179|                 f"crt_construction_trace.schema_version={declared!r} does not match this "
  180|                 f"module's TRACE_SCHEMA_VERSION={TRACE_SCHEMA_VERSION!r}. A schema change is "
  181|                 "a governed edit, not a config typo."
  182|             )
  183|         injection = str(_require(section, "injection"))
  184|         if injection != _ONTOLOGY_INJECTION:
  185|             raise ValueError(
  186|                 f"crt_construction_trace.injection={injection!r} is not allowed — this module "
  187|                 f"hard-pins {_ONTOLOGY_INJECTION!r} (see module docstring RISK 1). The config "
  188|                 "key exists so intent is legible in the JSON, not to make injection selectable."
  189|             )
  190|         return cls(
  191|             enabled=True,
  192|             schema_version=declared,
  193|             output_dir=str(_require(section, "output_dir")),
  194|             filename_suffix=str(_require(section, "filename_suffix")),
  195|             flush_every=int(_require(section, "flush_every")),
  196|             ontology_source=str(_require(section, "ontology_source")),
  197|             record_engine_gates=bool(_require(section, "record_engine_gates")),
  198|             emit_on_warmup_bars=bool(_require(section, "emit_on_warmup_bars")),
  199|             record_resolver_engine=bool(_require(section, "record_resolver_engine")),
  200|         )

### runtime.crt_construction_trace:_require  (src/runtime/crt_construction_trace.py:137-144)
  137| def _require(section: dict, key: str) -> Any:
  138|     """Strict config accessor — CLAUDE.md §6.5 forbids silent defaults for new behavioural keys."""
  139|     if key not in section:
  140|         raise KeyError(
  141|             f"crt_construction_trace.{key} is required (no silent default). "
  142|             "Add it to the production config crt_construction_trace section."
  143|         )
  144|     return section[key]

### runtime.crt_construction_trace:ConstructionTraceEmitter.emit_warmup  (src/runtime/crt_construction_trace.py:294-326)
  294|     def emit_warmup(self, bar_index: int, timestamp) -> None:
  295|         """Identity-only row for a warmup bar, so `bar_index` stays gapless (mirrors
  296|         `bar_structure_snapshot.emit_warmup`'s reasoning)."""
  297|         if not self.cfg.enabled or not self.cfg.emit_on_warmup_bars:
  298|             return
  299|         rec = OrderedDict(self._identity)
  300|         rec["bar_index"] = int(bar_index)
  301|         rec["timestamp"] = timestamp.isoformat() if timestamp is not None else None
  302|         rec["emitted_by"] = EMITTED_BY
  303|         rec["phase"] = "WARMUP"
  304|         rec["engine_state_before"] = None
  305|         rec["engine_state_after"] = None
  306|         rec["engine_action"] = None
  307|         rec["engine_reason"] = None
  308|         rec["ontology_state"] = None
  309|         rec["agree"] = None
  310|         rec["divergence_pair"] = None
  311|         rec["engine_gates"] = None
  312|         # v2.0.0: same columns as a LIVE row, all None — a warmup bar is identity-only, and a
  313|         # uniform row shape means a reader never has to branch on `phase` to parse a record.
  314|         rec["agree_scope"] = "m15_ontology_injection_none"
  315|         rec["engine.crt_state"] = None
  316|         rec["engine.transitions"] = None
  317|         rec["engine.live_context"] = None
  318|         rec["resolver.feature_vector"] = None
  319|         rec["resolver.l2_map"] = None
  320|         rec["resolver.predicate_affinity"] = None
  321|         rec["resolver.continuous_passed"] = None
  322|         rec["resolver.projected_site"] = None
  323|         rec["resolver.supply_ok"] = None
  324|         rec["resolver.missing_when"] = None
  325|         rec["producer_id"] = "resolver_engine_v1"
  326|         self._write(rec)

### runtime.crt_construction_trace:ConstructionTraceEmitter.close  (src/runtime/crt_construction_trace.py:483-493)
  483|     def close(self) -> dict:
  484|         """Flush and return a small run manifest."""
  485|         self.flush()
  486|         return {
  487|             "path": str(self._path),
  488|             "rows": self._rows,
  489|             "schema_version": self.cfg.schema_version,
  490|             "identity": dict(self._identity),
  491|             "agreement_rate": self.agreement_rate,
  492|             "compared_count": self._compared_count,
  493|         }

### runtime.crt_construction_trace:ConstructionTraceEmitter.flush  (src/runtime/crt_construction_trace.py:474-481)
  474|     def flush(self) -> None:
  475|         if not self._buffer:
  476|             return
  477|         self._path.parent.mkdir(parents=True, exist_ok=True)
  478|         with self._path.open("a", encoding="utf-8", newline="\n") as fh:
  479|             for rec in self._buffer:
  480|                 fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
  481|         self._buffer.clear()
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- runtime.crt_construction_trace:ConstructionTraceEmitter._write  src/runtime/crt_construction_trace.py:468  `def _write(self, rec: "OrderedDict[str, Any]") -> None:`
TRIVIAL (omitted, <= 4 lines): ConstructionTraceEmitter.path, ConstructionTraceEmitter.rows_written, ConstructionTraceEmitter.agreement_rate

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


============================== PACKET A-0279 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0279 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConstructionTraceEmitter.__init__ -> BacktestRunner._build_bar_clock_bridge [i] -> BarClockBridgeEmitter.__init__ -> BacktestRunner._build_layer_trace_emitter [i] -> mint_run_id -> LayerTraceEmitter.__init__ -> BacktestRunner._layer_trace_corpus_rows -> BacktestRunner._layer_trace_code_sha
- Called from: runtime.backtest_v2:BacktestRunner._build_construction_trace_emitter, runtime.backtest_v2:BacktestRunner.run
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again

CODE (only these functions are under review; STUBS are context only)
### runtime.crt_construction_trace:ConstructionTraceEmitter.__init__  (src/runtime/crt_construction_trace.py:220-255)
  220|     def __init__(
  221|         self,
  222|         cfg: ConstructionTraceConfig,
  223|         *,
  224|         run_id: str,
  225|         instrument: str,
  226|         timeframe: str,
  227|         corpus_path: str,
  228|         corpus_hash: str,
  229|         config_version: str,
  230|         config_hash: str,
  231|         ontology_version: Any,
  232|     ) -> None:
  233|         from features.crt_state_resolver import CRTStateResolver
  234| 
  235|         self.cfg = cfg
  236|         self._resolver = CRTStateResolver(instrument=instrument, config_path=cfg.ontology_source)
  237|         self._path = Path(cfg.output_dir) / f"{instrument}{cfg.filename_suffix}"
  238|         self._identity = OrderedDict(
  239|             [
  240|                 ("schema_version", cfg.schema_version),
  241|                 ("run_id", run_id),
  242|                 ("instrument", instrument),
  243|                 ("timeframe", timeframe),
  244|                 ("corpus_path", corpus_path),
  245|                 ("corpus_sha256", corpus_hash),
  246|                 ("config_version", config_version),
  247|                 ("config_hash", config_hash),
  248|                 ("ontology_source", cfg.ontology_source),
  249|                 ("ontology_version", ontology_version),
  250|             ]
  251|         )
  252|         self._buffer: list = []
  253|         self._rows = 0
  254|         self._agree_count = 0
  255|         self._compared_count = 0

### runtime.backtest_v2:BacktestRunner._build_bar_clock_bridge  (src/runtime/backtest_v2.py:2921-2962)
 2921|     def _build_bar_clock_bridge(self, run_id: str):
 2922|         """Construct the per-run bar-clock bridge emitter (`bar_identity.jsonl`), or None.
 2923| 
 2924|         Same discipline as `_build_bar_structure_emitter`/`_build_construction_trace_emitter`:
 2925|         None on ANY problem (section absent, disabled, construction error), observation-only,
 2926|         never lets the sidecar take the backtest down. Enabled ONLY by an explicit
 2927|         `bar_clock_bridge` production-config section with `enabled: true` — every pre-existing
 2928|         config predates the section and therefore gets None (the normal path).
 2929|         """
 2930|         try:
 2931|             from runtime.bar_clock_bridge import (
 2932|                 BarClockBridgeEmitter,
 2933|                 BarClockConfig,
 2934|             )
 2935|             from runtime.bar_structure_snapshot import corpus_sha256 as _bc_corpus_sha256
 2936| 
 2937|             cfg = BarClockConfig.from_prod_config()
 2938|             if cfg is None:
 2939|                 return None
 2940| 
 2941|             emitter = BarClockBridgeEmitter(
 2942|                 cfg,
 2943|                 run_id=run_id,
 2944|                 instrument=self.cfg.instrument,
 2945|                 timeframe="M15",
 2946|                 # Same NO_CORPUS_FILE sentinel discipline as the snapshot emitter — a bridge
 2947|                 # record can never LOOK corpus-bound while carrying no corpus binding.
 2948|                 corpus_hash=(
 2949|                     _bc_corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"
 2950|                 ),
 2951|             )
 2952|             self.log.info(
 2953|                 "BarClockBridge ENABLED (observation only) | schema=%s | -> %s",
 2954|                 cfg.schema_version, emitter.path,
 2955|             )
 2956|             return emitter
 2957|         except Exception as exc:  # noqa: BLE001
 2958|             self.log.warning(
 2959|                 "BarClockBridge disabled (construction failed, backtest unaffected): %s",
 2960|                 exc,
 2961|             )
 2962|             return None

### runtime.bar_clock_bridge:BarClockBridgeEmitter.__init__  (src/runtime/bar_clock_bridge.py:97-120)
   97|     def __init__(
   98|         self,
   99|         cfg: BarClockConfig,
  100|         *,
  101|         run_id: str,
  102|         instrument: str,
  103|         timeframe: str,
  104|         corpus_hash: str,
  105|     ) -> None:
  106|         self.cfg = cfg
  107|         self.run_id = run_id
  108|         self._buffer: list = []
  109|         self._rows = 0
  110|         self._path = Path(cfg.output_dir) / f"{instrument}{cfg.filename_suffix}"
  111|         self._identity = OrderedDict(
  112|             [
  113|                 ("schema_version", cfg.schema_version),
  114|                 ("emitted_by", EMITTED_BY),
  115|                 ("run_id", run_id),
  116|                 ("instrument", instrument),
  117|                 ("timeframe", timeframe),
  118|                 ("corpus_sha256", corpus_hash),
  119|             ]
  120|         )

### runtime.backtest_v2:BacktestRunner._build_layer_trace_emitter  (src/runtime/backtest_v2.py:2755-2816)
 2755|     def _build_layer_trace_emitter(self, report_writer_run_id: str,
 2756|                                    canonical_run_id: str = ""):
 2757|         """Construct the cross-layer LayerProof emitter, or None when not enabled.
 2758| 
 2759|         Mirrors `_build_bar_structure_emitter`'s discipline exactly: returns None on ANY
 2760|         problem (section absent, disabled, construction error) after logging, and never lets
 2761|         an observation sidecar take the backtest down with it. Absent `layer_trace` section is
 2762|         the normal path for every config as of this module's introduction.
 2763| 
 2764|         `canonical_run_id` (CH-run-identity-range-folder-manifest): the output-content
 2765|         canonical id is RECORDED in `preexisting_run_ids` so the layer trace can self-link
 2766|         back to the summary/trades/events id family — F-101 records, never clock-joins.
 2767|         """
 2768|         try:
 2769|             from datetime import datetime, timezone
 2770|             from runtime.layer_trace import LayerTraceConfig, LayerTraceEmitter, mint_run_id
 2771|             from runtime.bar_structure_snapshot import corpus_sha256
 2772|             from utils.logging_config import RUN_ID as _preexisting_logging_run_id
 2773| 
 2774|             cfg = LayerTraceConfig.from_prod_config()
 2775|             if cfg is None:
 2776|                 return None
 2777| 
 2778|             from features.feature_schema import SCHEMA_HASH
 2779| 
 2780|             run_id = mint_run_id(self.cfg.instrument, datetime.now(timezone.utc))
 2781|             emitter = LayerTraceEmitter(
 2782|                 cfg,
 2783|                 run_id=run_id,
 2784|                 instrument=self.cfg.instrument,
 2785|                 timeframe="M15",
 2786|                 active_version=PROD_VERSION,
 2787|                 config_hash=self._bar_structure_config_hash(),
 2788|                 schema_hash=SCHEMA_HASH,
 2789|                 dataset_id=getattr(self, "dataset_id", "") or "",
 2790|                 corpus_path=str(self.csv_path or ""),
 2791|                 # `self.total_candles` never existed on BacktestRunner (it lives on the
 2792|                 # metrics object, set after the walk) — every run recorded 0. Count the
 2793|                 # corpus file's data rows instead; -1 = unreadable, never a fake 0.
 2794|                 corpus_rows=self._layer_trace_corpus_rows(),
 2795|                 corpus_sha256=(corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"),
 2796|                 code_sha=self._layer_trace_code_sha(),
 2797|                 tree_dirty=self._layer_trace_tree_dirty(),
 2798|                 rail="backtest",
 2799|                 preexisting_run_ids={
 2800|                     "utils.logging_config.RUN_ID": _preexisting_logging_run_id,
 2801|                     "runtime.ReportWriter.run_id": report_writer_run_id,
 2802|                     "runtime.BacktestRunner.canonical_run_id": canonical_run_id,
 2803|                 },
 2804|             )
 2805|             self.log.info(
 2806|                 "LayerTrace ENABLED (observation only) | run_id=%s | -> %s",
 2807|                 run_id, emitter.path,
 2808|             )
 2809|             return emitter
 2810|         except Exception as exc:  # noqa: BLE001
 2811|             # WARNING, not DEBUG: layer_trace is default-ON, so a construction failure means a
 2812|             # run silently has no trace — indistinguishable from "trace not configured" (F-105).
 2813|             self.log.warning(
 2814|                 "LayerTrace disabled (construction failed, backtest unaffected): %s", exc,
 2815|             )
 2816|             return None

### runtime.layer_trace:mint_run_id  (src/runtime/layer_trace.py:156-162)
  156| def mint_run_id(instrument: str, minted_at_utc) -> str:
  157|     """Canonical `run_id`, minted exactly once per run. UTC, unlike two of the three pre-existing
  158|     ids (`utils.logging_config.RUN_ID` and `ReportWriter`'s self-generated fallback are both naive
  159|     local time — see module docstring). Format kept parallel to the pre-existing ids so it reads
  160|     as "the same kind of thing", not a fourth incompatible scheme.
  161|     """
  162|     return f"lt_{minted_at_utc.strftime('%Y%m%d_%H%M%S')}_{instrument}"

### runtime.layer_trace:LayerTraceEmitter.__init__  (src/runtime/layer_trace.py:179-223)
  179|     def __init__(
  180|         self,
  181|         cfg: LayerTraceConfig,
  182|         *,
  183|         run_id: str,
  184|         instrument: str,
  185|         timeframe: str,
  186|         active_version: str,
  187|         config_hash: str,
  188|         schema_hash: str,
  189|         dataset_id: str,
  190|         corpus_path: str,
  191|         corpus_rows: int,
  192|         corpus_sha256: str,
  193|         code_sha: str,
  194|         tree_dirty: bool,
  195|         rail: str,
  196|         preexisting_run_ids: dict,
  197|     ) -> None:
  198|         self.cfg = cfg
  199|         self.run_id = run_id
  200|         self._path = Path(cfg.output_dir) / f"{instrument}{cfg.filename_suffix}"
  201|         self._identity = OrderedDict(
  202|             [
  203|                 ("schema_version", cfg.schema_version),
  204|                 ("run_id", run_id),
  205|                 ("rail", rail),
  206|                 ("instrument", instrument),
  207|                 ("timeframe", timeframe),
  208|                 ("active_version", active_version),
  209|                 ("config_hash", config_hash),
  210|                 ("schema_hash", schema_hash),
  211|                 ("dataset_id", dataset_id),
  212|                 ("corpus_path", corpus_path),
  213|                 ("corpus_rows", int(corpus_rows)),
  214|                 ("corpus_sha256", corpus_sha256),
  215|                 ("code_sha", code_sha),
  216|                 ("tree_dirty", bool(tree_dirty)),
  217|                 # H1 evidence: the pre-existing ids this run ALSO minted, captured at their own
  218|                 # mint sites by the caller. Never collapsed here — see module docstring.
  219|                 ("preexisting_run_ids", dict(preexisting_run_ids)),
  220|             ]
  221|         )
  222|         self._buffer: list = []
  223|         self._rows = 0

### runtime.backtest_v2:BacktestRunner._layer_trace_corpus_rows  (src/runtime/backtest_v2.py:2818-2823)
 2818|     def _layer_trace_corpus_rows(self) -> int:
 2819|         """Data rows in the corpus file (lines minus the header). -1 when there is no file or
 2820|         it cannot be read — a sentinel, so an unknown count never reads as an empty corpus."""
 2821|         if not self.csv_path or getattr(self, "corpus", None) is None:
 2822|             return -1
 2823|         return self.corpus.n_rows   # CH-corpus-ssot

### runtime.backtest_v2:BacktestRunner._layer_trace_code_sha  (src/runtime/backtest_v2.py:2826-2837)
 2826|     def _layer_trace_code_sha() -> str:
 2827|         """Best-effort `git rev-parse HEAD` — H1 evidence, never fatal. `"UNKNOWN"` on any
 2828|         failure (git absent, not a repo, subprocess error)."""
 2829|         try:
 2830|             import subprocess
 2831| 
 2832|             out = subprocess.run(
 2833|                 ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5,
 2834|             )
 2835|             return out.stdout.strip() if out.returncode == 0 else "UNKNOWN"
 2836|         except Exception:  # noqa: BLE001
 2837|             return "UNKNOWN"
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- runtime.bar_structure_snapshot:corpus_sha256  src/runtime/bar_structure_snapshot.py:216  `def corpus_sha256(path: "Path | str") -> str:`  - SHA-256 of the corpus, so a record can never be silently re-attributed to a different
- runtime.backtest_v2:BacktestRunner._bar_structure_config_hash  src/runtime/backtest_v2.py:2747  `def _bar_structure_config_hash(self) -> str:`
- runtime.backtest_v2:BacktestRunner._layer_trace_tree_dirty  src/runtime/backtest_v2.py:2840  `def _layer_trace_tree_dirty() -> bool:`  - Best-effort `git status --porcelain` non-emptiness — H1/preflight evidence, never

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33]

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


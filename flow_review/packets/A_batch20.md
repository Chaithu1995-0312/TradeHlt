
============================== PACKET A-0122 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0122 (tier A) - root engines.live_engine:LiveEngineConfig.validate
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveEngineConfig.validate -> _AlertState._setup_hash -> _AlertState.record [i] -> LiveEngine.__init__ [i] -> _AlertState.__init__ -> alert_from_scores [i] -> LiveEngineConfig.from_env
- Called from: engines.live_engine:_AlertState.should_alert
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### engines.live_engine:LiveEngineConfig.validate  (src/engines/live_engine.py:521-530)
  521|     def validate(self) -> list[str]:
  522|         """Return list of config warnings (non-fatal)."""
  523|         issues = []
  524|         if not self.bot_token:
  525|             issues.append("TELEGRAM_BOT_TOKEN not set — alerts will be logged only")
  526|         if not self.chat_id:
  527|             issues.append("TELEGRAM_CHAT_ID not set — alerts will be logged only")
  528|         if not self.enabled:
  529|             issues.append("LIVE_ENGINE_ENABLED=0 — engine is in DRY RUN mode")
  530|         return issues

### engines.live_engine:LiveEngine.__init__  (src/engines/live_engine.py:828-838)
  828|     def __init__(self, config: Optional[LiveEngineConfig] = None) -> None:
  829|         self.config = config or LiveEngineConfig()
  830|         self._state = _AlertState(
  831|             cooldown_seconds = self.config.alert_cooldown_seconds,
  832|             dedup_candles    = self.config.dedup_candles,
  833|         )
  834| 
  835|         # Warn about missing config at startup
  836|         issues = self.config.validate()
  837|         for issue in issues:
  838|             log.warning(f"LiveEngine config: {issue}")

### engines.live_engine:alert_from_scores  (src/engines/live_engine.py:1113-1169)
 1113| def alert_from_scores(
 1114|     symbol:      str,
 1115|     expected_rr: float,
 1116|     confidence:  float,
 1117|     ml_score:    Optional[float] = None,
 1118|     regime:      str = "NEUTRAL",
 1119|     session:     str = "UNKNOWN",
 1120|     time_decay:  float = 1.0,
 1121|     config:      Optional[LiveEngineConfig] = None,
 1122|     timeframe:   str = "M15",
 1123| ) -> dict:
 1124|     """
 1125|     Send a Telegram alert directly from pre-computed scores.
 1126|     Useful when Gaussian and ML inference are run outside LiveEngine.
 1127| 
 1128|     Returns result dict.
 1129|     """
 1130|     cfg = config or LiveEngineConfig.from_env()
 1131| 
 1132|     decision, reason = decide_trade(
 1133|         expected_rr = expected_rr,
 1134|         confidence  = confidence,
 1135|         ml_score    = ml_score,
 1136|         threshold   = cfg.rr_threshold,
 1137|         conf_min    = cfg.confidence_min,
 1138|         conf_strong = cfg.confidence_strong,
 1139|         ml_override = cfg.ml_override_threshold,
 1140|     )
 1141| 
 1142|     msg = format_alert_message(
 1143|         symbol       = symbol,
 1144|         expected_rr  = expected_rr,
 1145|         confidence   = confidence,
 1146|         decision     = decision,
 1147|         reason       = reason,
 1148|         ml_score     = ml_score,
 1149|         regime       = regime,
 1150|         session      = session,
 1151|         time_decay   = time_decay,
 1152|         timeframe    = timeframe,
 1153|     )
 1154| 
 1155|     sent, err = send_telegram_alert(msg, cfg.bot_token, cfg.chat_id)
 1156| 
 1157|     entry = {
 1158|         "timestamp":   time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
 1159|         "symbol":      symbol,
 1160|         "decision":    decision,
 1161|         "reason":      reason,
 1162|         "expected_rr": round(expected_rr, 4),
 1163|         "confidence":  round(confidence, 4),
 1164|         "ml_score":    round(ml_score, 4) if ml_score is not None else None,
 1165|         "sent":        sent,
 1166|         "suppressed_reason": None if sent else f"telegram_error: {err}",
 1167|     }
 1168|     _log_alert(entry)
 1169|     return entry

### engines.live_engine:LiveEngineConfig.from_env  (src/engines/live_engine.py:494-519)
  494|     def from_env(cls) -> "LiveEngineConfig":
  495|         """EPIC-84: every behavioural tunable is required — a missing one used
  496|         to silently substitute a magic-number literal (e.g. LIVE_RR_THRESHOLD
  497|         absent -> 1.5); it now raises ConfigKeyMissingError naming it.
  498| 
  499|         TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID stay genuinely optional: this
  500|         class's own validate() already documents their absence as a supported,
  501|         non-fatal "alerts logged only" mode (unlike TelegramBridge in
  502|         src/live, this module has no production config section to declare
  503|         them in — env is its only source).
  504|         """
  505|         from config_layer.strict_config import ConfigKeyMissingError, missing_keys
  506|         absent = missing_keys(os.environ, cls._ENV_REQUIRED)
  507|         if absent:
  508|             raise ConfigKeyMissingError(absent, section="env", consumer="LiveEngineConfig.from_env")
  509|         return cls(
  510|             bot_token              = os.environ.get("TELEGRAM_BOT_TOKEN", ""),
  511|             chat_id                = os.environ.get("TELEGRAM_CHAT_ID",   ""),
  512|             enabled                = os.environ["LIVE_ENGINE_ENABLED"] == "1",
  513|             rr_threshold           = float(os.environ["LIVE_RR_THRESHOLD"]),
  514|             confidence_min         = float(os.environ["LIVE_CONF_MIN"]),
  515|             confidence_strong      = float(os.environ["LIVE_CONF_STRONG"]),
  516|             ml_override_threshold  = float(os.environ["LIVE_ML_OVERRIDE"]),
  517|             alert_cooldown_seconds = int(os.environ["LIVE_COOLDOWN_SECONDS"]),
  518|             dedup_candles          = int(os.environ["LIVE_DEDUP_CANDLES"]),
  519|         )
STUBS (callees outside this flow - signature + first docstring line only)
- engines.live_engine:decide_trade  src/engines/live_engine.py:537  `def decide_trade(`  - Deterministic decision engine. Returns (decision, reason).
- engines.live_engine:format_alert_message  src/engines/live_engine.py:639  `def format_alert_message(`  - Format clean, actionable Telegram alert message.
- engines.live_engine:send_telegram_alert  src/engines/live_engine.py:590  `def send_telegram_alert(`  - Send a Telegram message. Fail-safe — never raises.
- engines.live_engine:_log_alert  src/engines/live_engine.py:732  `def _log_alert(entry: dict) -> None:`  - Append alert entry to logs/live_alerts.jsonl (fail-safe).
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _AlertState._setup_hash, _AlertState.record, _AlertState.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7], cls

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


============================== PACKET A-0123 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0123 (tier A) - root engines.live_engine:LiveEngine.dry_run
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveEngine.dry_run -> LiveEngine.process -> _log_alert -> decide_trade -> format_alert_message -> send_telegram_alert -> _maybe_telegram_training_alert -> _AlertState.should_alert [i]
- Called from: engines.live_engine:alert_from_scores
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### engines.live_engine:LiveEngine.dry_run  (src/engines/live_engine.py:1084-1106)
 1084|     def dry_run(
 1085|         self,
 1086|         trade_data:     dict,
 1087|         gaussian_model,
 1088|         scaler,
 1089|         neural_fn       = None,
 1090|         candle_idx:     int = 0,
 1091|         timeframe:      str = "M15",
 1092|     ) -> dict:
 1093|         """
 1094|         Run the full pipeline without sending Telegram — for testing/backtesting.
 1095|         All validation, inference, and decision logic still executes.
 1096|         """
 1097|         orig = self.config.enabled
 1098|         self.config.enabled = True  # override kill switch so pipeline runs
 1099|         orig_token = self.config.bot_token
 1100|         self.config.bot_token = ""  # blank token → send_telegram_alert returns (False, not_configured)
 1101| 
 1102|         try:
 1103|             return self.process(trade_data, gaussian_model, scaler, neural_fn, candle_idx, timeframe)
 1104|         finally:
 1105|             self.config.enabled   = orig
 1106|             self.config.bot_token = orig_token

### engines.live_engine:LiveEngine.process  (src/engines/live_engine.py:840-1082)
  840|     def process(
  841|         self,
  842|         trade_data:     dict,
  843|         gaussian_model,
  844|         scaler,
  845|         neural_fn       = None,
  846|         candle_idx:     int   = 0,
  847|         timeframe:      str   = "M15",
  848|     ) -> dict:
  849|         """
  850|         Full live inference pipeline for one trade setup.
  851| 
  852|         Parameters
  853|         ----------
  854|         trade_data     : dict with CRT trade fields (see dataset_builder.build_feature_vector)
  855|         gaussian_model : GaussianNBModel from load_active_gaussian_scorer()
  856|         scaler         : StandardScaler from load_active_gaussian_scorer()
  857|         neural_fn      : optional neural callable (from load_active_neural_fn()) — None = skip
  858|         candle_idx     : current candle index for dedup tracking
  859|         timeframe      : label for the alert message
  860| 
  861|         Returns
  862|         -------
  863|         dict: {decision, reason, expected_rr, confidence, ml_score, sent, suppressed_reason}
  864|         """
  865|         # EPIC-84 trade-time rule: symbol (identity) and session (a canonical
  866|         # feature — also hard-required by TrapValidatorEngine.CANONICAL_REQUIRED)
  867|         # are read before any downstream validation; a trade_data missing either
  868|         # is REJECTED here rather than silently alerted on as "UNKNOWN". regime
  869|         # stays a genuinely optional contextual tag (KEPT below — not a
  870|         # canonical feature, no established "always present" contract).
  871|         from config_layer.strict_config import missing_keys, missing_reason
  872|         _absent = missing_keys(trade_data, ("symbol", "session"))
  873|         if _absent:
  874|             _reason = missing_reason("trade_data", _absent)
  875|             log.warning(f"LiveEngine.process: REJECTED — {_reason}")
  876|             return {
  877|                 "timestamp":        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  878|                 "symbol":           str(trade_data.get("symbol", "")),
  879|                 "decision":         "BLOCK",
  880|                 "reason":           _reason,
  881|                 "expected_rr":      0.0,
  882|                 "confidence":       0.0,
  883|                 "ml_score":         None,
  884|                 "ml_info":          None,
  885|                 "probabilities":    None,
  886|                 "sent":             False,
  887|                 "suppressed_reason": None,
  888|             }
  889| 
  890|         symbol  = str(trade_data["symbol"])
  891|         session = str(trade_data["session"])
  892|         # EPIC-84 KEPT: regime is not a canonical feature and has no
  893|         # established "always present" contract elsewhere — "NEUTRAL" is a
  894|         # legitimate catch-all classification, not a masked required value.
  895|         regime  = str(trade_data.get("regime",  "NEUTRAL"))
  896| 
  897|         result = {
  898|             "timestamp":        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  899|             "symbol":           symbol,
  900|             "decision":         "BLOCK",
  901|             "reason":           "not_processed",
  902|             "expected_rr":      0.0,
  903|             "confidence":       0.0,
  904|             "ml_score":         None,
  905|             "ml_info":          None,
  906|             "probabilities":    None,
  907|             "sent":             False,
  908|             "suppressed_reason": None,
  909|         }
  910| 
  911|         # ── Kill switch ───────────────────────────────────────────────────────
  912|         if not self.config.enabled:
  913|             log.debug(f"LiveEngine disabled (kill switch) — skipping {symbol}")
  914|             result["suppressed_reason"] = "kill_switch_disabled"
  915|             _log_alert(result)
  916|             return result
  917| 
  918|         # ── Step 1: Build + validate feature vector ───────────────────────────
  919|         try:
  920|             from features.dataset_builder import build_feature_vector, validate_feature_vector
  921|             from features.feature_schema import CANONICAL_FEATURES
  922|             vec = build_feature_vector(trade_data, lambda_decay=0.05)
  923|             validate_feature_vector(vec, context="LiveEngine.process")
  924|         except Exception as e:
  925|             log.error(f"Feature build failed for {symbol}: {e}")
  926|             result["reason"] = f"feature_error: {e}"
  927|             _log_alert(result)
  928|             return result
  929| 
  930|         # Snapshot the canonical feature dict + a stable alert_id into the
  931|         # result so logs/live_alerts.jsonl carries the decision context.
  932|         # ingest_live_outcomes.py pairs outcomes against alert_id later.
  933|         feature_snapshot = {
  934|             k: float(trade_data[k])
  935|             for k in CANONICAL_FEATURES
  936|             if k in trade_data
  937|         }
  938|         result["features"]  = feature_snapshot
  939|         # EPIC-84 KEPT: direction/candle_ts feed only the dedup alert_id hash
  940|         # and result reporting below, not the trade decision itself (that was
  941|         # already computed from the Gaussian model's expected_rr/confidence);
  942|         # neither is a canonical feature with an established required contract.
  943|         result["direction"] = str(trade_data.get("direction", ""))
  944|         result["candle_ts"] = trade_data.get("timestamp") or trade_data.get("candle_ts")
  945|         # Stable per-(symbol, candle_ts, regime, direction) ID — collisions only
  946|         # within the same decision context, which is the dedup level we want.
  947|         _id_seed = f"{symbol}|{result['candle_ts']}|{regime}|{session}|{result['direction']}"
  948|         result["alert_id"] = hashlib.sha1(_id_seed.encode("utf-8")).hexdigest()[:16]
  949| 
  950|         # ── Step 2: Scale ─────────────────────────────────────────────────────
  951|         try:
  952|             vec_scaled = scaler.transform_one(vec)
  953|         except Exception as e:
  954|             log.error(f"Scaler transform failed for {symbol}: {e}")
  955|             result["reason"] = f"scaler_error: {e}"
  956|             _log_alert(result)
  957|             return result
  958| 
  959|         # ── Step 3: Gaussian inference ────────────────────────────────────────
  960|         try:
  961|             expected_rr, confidence, probabilities = gaussian_model.predict_expected_rr(vec_scaled)
  962|             result["expected_rr"]   = round(expected_rr,  4)
  963|             result["confidence"]    = round(confidence,   4)
  964|             result["probabilities"] = [round(p, 4) for p in probabilities]
  965|         except Exception as e:
  966|             log.error(f"Gaussian inference failed for {symbol}: {e}")
  967|             result["reason"] = f"gaussian_error: {e}"
  968|             _log_alert(result)
  969|             return result
  970| 
  971|         # ── Step 4: RR Pattern Miner advisory score (fail-open) ───────────────
  972|         # Uses RRFusionLayer as primary ML source; falls back to neural_fn if
  973|         # the RR model is not loaded. Neither source can override CRT/Gaussian.
  974|         ml_score = None
  975|         ml_info  = None
  976|         try:
  977|             from config_layer.rr.rr_fusion import get_fusion_layer as _get_rr_layer
  978|             _rr_layer = _get_rr_layer()
  979|             if _rr_layer.is_loaded:
  980|                 # Augment trade_data with Gaussian results for fusion formula.
  981|                 # ema_momentum_kernel_score = Gaussian confidence (0-1 normalized).
  982|                 # gaussian_p_win = max class probability from Gaussian model.
  983|                 _aug = dict(trade_data)
  984|                 _aug["ema_momentum_kernel_score"] = confidence
  985|                 _aug["gaussian_p_win"] = (
  986|                     max(probabilities) if probabilities else 0.5
  987|                 )
  988|                 ml_info  = _rr_layer.score(_aug, threshold=self.config.confidence_min)
  989|                 ml_score = ml_info.get("final_score")
  990|         except Exception as e:
  991|             log.debug(f"RR fusion skipped for {symbol}: {e}")
  992| 
  993|         # Fallback: legacy neural_fn if RR model not available
  994|         if ml_score is None and neural_fn is not None:
  995|             try:
  996|                 ml_score = float(neural_fn(vec))
  997|                 ml_score = max(0.0, min(1.0, ml_score))
  998|             except Exception as e:
  999|                 log.debug(f"ML inference (neural_fn) skipped for {symbol}: {e}")
 1000|                 ml_score = None
 1001| 
 1002|         result["ml_score"] = round(ml_score, 4) if ml_score is not None else None
 1003|         result["ml_info"]  = ml_info
 1004| 
 1005|         # ── Step 5: Decision ──────────────────────────────────────────────────
 1006|         decision, reason = decide_trade(
 1007|             expected_rr  = expected_rr,
 1008|             confidence   = confidence,
 1009|             ml_score     = ml_score,
 1010|             threshold    = self.config.rr_threshold,
 1011|             conf_min     = self.config.confidence_min,
 1012|             conf_strong  = self.config.confidence_strong,
 1013|             ml_override  = self.config.ml_override_threshold,
 1014|         )
 1015|         result["decision"] = decision
 1016|         result["reason"]   = reason
 1017| 
 1018|         # ── Step 6: Cooldown + dedup filter ──────────────────────────────────
 1019|         if decision in ("BLOCK",):
 1020|             # Blocked by decision logic — don't even check cooldown
 1021|             _log_alert(result)
 1022|             return result
 1023| 
 1024|         ok_to_alert, suppress_reason = self._state.should_alert(symbol, session, regime, candle_idx)
 1025|         if not ok_to_alert:
 1026|             result["suppressed_reason"] = suppress_reason
 1027|             log.debug(f"Alert suppressed for {symbol}: {suppress_reason}")
 1028|             _log_alert(result)
 1029|             return result
 1030| 
 1031|         # ── Step 7: Format message ────────────────────────────────────────────
 1032|         # EPIC-84 KEPT: the trade decision (decision/reason/expected_rr/
 1033|         # confidence) is already final by this point — time_decay only affects
 1034|         # the displayed alert text below, not whether or what fires.
 1035|         time_decay = float(trade_data.get("time_decay_feature",
 1036|                     math.exp(-0.05 * int(trade_data.get("candles_since_sweep", 0)))))
 1037| 
 1038|         message = format_alert_message(
 1039|             symbol        = symbol,
 1040|             expected_rr   = expected_rr,
 1041|             confidence     = confidence,
 1042|             decision       = decision,
 1043|             reason         = reason,
 1044|             ml_score       = ml_score,
 1045|             probabilities  = probabilities,
 1046|             regime         = regime,
 1047|             session        = session,
 1048|             time_decay     = time_decay,
 1049|             timeframe      = timeframe,
 1050|         )
 1051| 
 1052|         # ── Step 8: Send Telegram ─────────────────────────────────────────────
 1053|         sent, err = send_telegram_alert(
 1054|             message   = message,
 1055|             bot_token = self.config.bot_token,
 1056|             chat_id   = self.config.chat_id,
 1057|         )
 1058|         result["sent"] = sent
 1059| 
 1060|         if sent:
 1061|             self._state.record(symbol, session, regime, candle_idx)
 1062|             log.info(
 1063|                 f"Alert sent | {symbol} | {decision} | "
 1064|                 f"RR={expected_rr:.2f} conf={confidence:.0%}"
 1065|             )
 1066|         else:
 1067|             log.warning(f"Alert NOT sent for {symbol}: {err}")
 1068|             result["suppressed_reason"] = f"telegram_error: {err}"
 1069| 
 1070|         # ── Step 9: Audit log ─────────────────────────────────────────────────
 1071|         _log_alert(result)
 1072| 
 1073|         # ── Step 10: Throttled training-trigger evaluation ────────────────────
 1074|         # Cheap per-candle (counter increment); full disk-walk + Telegram only
 1075|         # on every Nth call. Never raises.
 1076|         _maybe_telegram_training_alert(
 1077|             symbol     = symbol,
 1078|             instrument = symbol,
 1079|             bot_token  = self.config.bot_token,
 1080|             chat_id    = self.config.chat_id,
 1081|         )
 1082|         return result

### engines.live_engine:_log_alert  (src/engines/live_engine.py:732-739)
  732| def _log_alert(entry: dict) -> None:
  733|     """Append alert entry to logs/live_alerts.jsonl (fail-safe)."""
  734|     try:
  735|         LOGS_DIR.mkdir(parents=True, exist_ok=True)
  736|         with ALERT_LOG_PATH.open("a", encoding="utf-8") as f:
  737|             f.write(json.dumps(entry) + "\n")
  738|     except Exception as e:
  739|         log.warning(f"Audit log write failed: {e}")

### engines.live_engine:decide_trade  (src/engines/live_engine.py:537-583)
  537| def decide_trade(
  538|     expected_rr:  float,
  539|     confidence:   float,
  540|     ml_score:     Optional[float],
  541|     threshold:    float = 1.5,
  542|     conf_min:     float = 0.55,
  543|     conf_strong:  float = 0.60,
  544|     ml_override:  float = 0.75,
  545| ) -> tuple[str, str]:
  546|     """
  547|     Deterministic decision engine. Returns (decision, reason).
  548| 
  549|     Decision ladder (evaluated top-to-bottom, first match wins):
  550|       1. confidence < conf_min             → BLOCK  (low_confidence)
  551|       2. rr >= threshold AND conf >= strong → EXECUTE (strong_setup)
  552|       3. rr >= threshold AND conf < strong  → WARN   (rr_good_but_low_conf)
  553|       4. ml_score > ml_override AND rr < t  → WATCH  (ml_disagrees_positive)
  554|       5. otherwise                          → BLOCK  (no_edge)
  555| 
  556|     Parameters
  557|     ----------
  558|     expected_rr  : Gaussian expected risk/reward
  559|     confidence   : max P(class) from Gaussian
  560|     ml_score     : optional neural/ML score (None if not available)
  561|     threshold    : minimum expected_rr to execute (default 1.5)
  562|     conf_min     : below this → always block (default 0.55)
  563|     conf_strong  : threshold for 'strong' confidence (default 0.60)
  564|     ml_override  : ML score that triggers WATCH even if rr below threshold
  565|     """
  566|     # Rule 1: Hard block on low confidence
  567|     if confidence < conf_min:
  568|         return "BLOCK", "low_confidence"
  569| 
  570|     # Rule 2: Strong setup — both RR and confidence meet bars
  571|     if expected_rr >= threshold and confidence >= conf_strong:
  572|         return "EXECUTE", "strong_setup"
  573| 
  574|     # Rule 3: RR good but confidence borderline
  575|     if expected_rr >= threshold and confidence < conf_strong:
  576|         return "WARN", "rr_good_but_low_conf"
  577| 
  578|     # Rule 4: ML has strong positive view despite weak Gaussian
  579|     if ml_score is not None and ml_score > ml_override and expected_rr < threshold:
  580|         return "WATCH", "ml_disagrees_positive"
  581| 
  582|     # Default: no clear edge
  583|     return "BLOCK", "no_edge"

### engines.live_engine:format_alert_message  (src/engines/live_engine.py:639-683)
  639| def format_alert_message(
  640|     symbol:      str,
  641|     expected_rr: float,
  642|     confidence:  float,
  643|     decision:    str,
  644|     reason:      str,
  645|     ml_score:    Optional[float] = None,
  646|     probabilities: Optional[list] = None,
  647|     regime:      str = "UNKNOWN",
  648|     session:     str = "UNKNOWN",
  649|     time_decay:  float = 1.0,
  650|     timeframe:   str = "M15",
  651| ) -> str:
  652|     """
  653|     Format clean, actionable Telegram alert message.
  654|     """
  655|     icon = _DECISION_ICONS.get(decision, "❓")
  656|     ml_line = f"🧠 *ML Score:* `{ml_score:.2f}`\n" if ml_score is not None else ""
  657| 
  658|     prob_line = ""
  659|     if probabilities and len(probabilities) == 4:
  660|         p_loss, p_small, p_mid, p_big = [round(p, 2) for p in probabilities]
  661|         prob_line = (
  662|             f"📉 Loss `{p_loss:.0%}`  "
  663|             f"📊 Small `{p_small:.0%}`  "
  664|             f"📈 Mid `{p_mid:.0%}`  "
  665|             f"🔥 Big `{p_big:.0%}`\n"
  666|         )
  667| 
  668|     msg = (
  669|         f"🚨 *TRADE SETUP DETECTED*\n\n"
  670|         f"*Symbol:* `{symbol}`  ·  *TF:* `{timeframe}`\n\n"
  671|         f"📊 *Gaussian Analysis:*\n"
  672|         f"  RR: `{expected_rr:.2f}`\n"
  673|         f"  Confidence: `{confidence:.0%}`\n"
  674|         f"{prob_line}"
  675|         f"\n{ml_line}"
  676|         f"⚖️ *Decision:* {icon} `{decision}`\n"
  677|         f"*Reason:* `{reason}`\n\n"
  678|         f"🔥 Regime: `{regime}`\n"
  679|         f"⏱ Session: `{session}`\n"
  680|         f"⌛ Time Decay: `{time_decay:.2f}`\n\n"
  681|         f"👉 _Accept within 30s or skip_"
  682|     )
  683|     return msg

### engines.live_engine:send_telegram_alert  (src/engines/live_engine.py:590-625)
  590| def send_telegram_alert(
  591|     message:   str,
  592|     bot_token: str,
  593|     chat_id:   str,
  594|     timeout:   int = 5,
  595| ) -> tuple[bool, Optional[str]]:
  596|     """
  597|     Send a Telegram message. Fail-safe — never raises.
  598| 
  599|     Returns (success: bool, error: str | None)
  600|     """
  601|     if not bot_token or not chat_id:
  602|         log.debug("Telegram not configured — message suppressed (bot_token or chat_id missing)")
  603|         return False, "not_configured"
  604| 
  605|     try:
  606|         import requests  # type: ignore
  607|         url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
  608|         payload = {
  609|             "chat_id":    chat_id,
  610|             "text":       message,
  611|             "parse_mode": "Markdown",
  612|         }
  613|         resp = requests.post(url, json=payload, timeout=timeout)
  614|         if resp.status_code == 200:
  615|             return True, None
  616|         else:
  617|             err = f"HTTP {resp.status_code}: {resp.text[:200]}"
  618|             log.warning(f"Telegram send failed: {err}")
  619|             return False, err
  620|     except ImportError:
  621|         log.warning("requests not installed — Telegram alert skipped")
  622|         return False, "requests_not_installed"
  623|     except Exception as e:
  624|         log.warning(f"Telegram exception: {e}")
  625|         return False, str(e)

### engines.live_engine:_maybe_telegram_training_alert  (src/engines/live_engine.py:752-804)
  752| def _maybe_telegram_training_alert(
  753|     symbol:     str,
  754|     instrument: str,
  755|     bot_token:  str,
  756|     chat_id:    str,
  757| ) -> None:
  758|     """Throttled TrainingTrigger evaluation. On fire: send a Telegram message
  759|     with the pre-filled CLI command and emit TRAINING_RECOMMENDED.
  760| 
  761|     Cheap counter path runs every call; the heavy gate check + Telegram +
  762|     emit only fires once per _BYPASS_CHECK_EVERY_N invocations. Never raises
  763|     — failure to evaluate the trigger must not break the live decision loop.
  764|     """
  765|     global _BYPASS_CHECK_COUNTER
  766|     _BYPASS_CHECK_COUNTER += 1
  767|     if _BYPASS_CHECK_COUNTER < _BYPASS_CHECK_EVERY_N:
  768|         return
  769|     _BYPASS_CHECK_COUNTER = 0
  770|     try:
  771|         from training.training_trigger import TrainingTrigger
  772|         from utils.integrity_events import emit_integrity_event
  773|         trig = TrainingTrigger.from_prod_config()
  774|         if not trig.should_trigger():
  775|             return
  776|         run_id = time.strftime("%Y%m%d_%H%M%S")
  777|         cli_cmd = (
  778|             "python scripts/auto_train_from_opportunities.py "
  779|             f"--instruments {instrument} --refresh-zones "
  780|             f"--promote-if-approved --run-id {run_id}"
  781|         )
  782|         message = (
  783|             "📊 *Training Recommended*\n"
  784|             f"Symbol: `{symbol}`\n"
  785|             "RR fusion bypass threshold exceeded.\n\n"
  786|             "Run:\n"
  787|             f"`{cli_cmd}`"
  788|         )
  789|         sent, err = send_telegram_alert(
  790|             message=message, bot_token=bot_token, chat_id=chat_id,
  791|         )
  792|         emit_integrity_event(
  793|             "TRAINING_RECOMMENDED", "WARNING", "live_engine",
  794|             {"instrument":     instrument,
  795|              "symbol":         symbol,
  796|              "trigger_source": "live_rr_drift",
  797|              "telegram_sent":  bool(sent),
  798|              "telegram_error": err,
  799|              "cli_cmd":        cli_cmd,
  800|              "run_id":         run_id},
  801|         )
  802|         trig.mark_fired()
  803|     except Exception as exc:  # noqa: BLE001 — never block the live loop
  804|         log.debug("TrainingTrigger live-check failed (non-fatal): %s", exc)

### engines.live_engine:_AlertState.should_alert  (src/engines/live_engine.py:703-720)
  703|     def should_alert(self, symbol: str, session: str, regime: str, candle_idx: int = 0) -> tuple[bool, str]:
  704|         now = time.time()
  705| 
  706|         # Cooldown check
  707|         last = self._last_time.get(symbol, 0.0)
  708|         if now - last < self._cooldown:
  709|             wait = int(self._cooldown - (now - last))
  710|             return False, f"cooldown ({wait}s remaining)"
  711| 
  712|         # Duplicate setup check
  713|         h = self._setup_hash(symbol, session, regime)
  714|         last_setup = self._last_setup.get(symbol)
  715|         if last_setup:
  716|             last_h, last_cidx = last_setup
  717|             if last_h == h and (candle_idx - last_cidx) < self._dedup:
  718|                 return False, f"duplicate_setup (same structure within {self._dedup} candles)"
  719| 
  720|         return True, "ok"
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- training.training_trigger:TrainingTrigger.should_trigger  src/training/training_trigger.py:140  `def should_trigger(self) -> bool:`  - Return True iff all three gates open. Logs the gate-by-gate reasoning.
- training.training_trigger:TrainingTrigger.mark_fired  src/training/training_trigger.py:153  `def mark_fired(self) -> None:`  - Persist {last_fired_ts, last_sample_count} so subsequent calls see
- engines.live_engine:_AlertState._setup_hash  src/engines/live_engine.py:699  `def _setup_hash(self, symbol: str, session: str, regime: str) -> str:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.record[3], config_layer.rr.rr_fusion.get_fusion_layer, features.dataset_builder.build_feature_vector, features.dataset_builder.validate_feature_vector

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


============================== PACKET A-0124 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0124 (tier A) - root engines.llm_engine:compute
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute -> llm_score_safe
- Called from: engines.scoring_engine:ScoringEngine.score

CODE (only these functions are under review; STUBS are context only)
### engines.llm_engine:compute  (src/engines/llm_engine.py:17-39)
   17| def compute(trade_id: str, features: dict, context: dict) -> dict:
   18|     try:
   19|         score = float(llm_score_safe(features))
   20|         out = {"score": round(score, 6)}
   21|     except Exception as e:
   22|         out = {"score": 0.5, "reason": str(e)}
   23| 
   24|     # EPIC-84 KEPT: diagnostic log only (llm_score_safe(features) above
   25|     # received the full features dict — any required-field validation is its
   26|     # concern, out of this wrapper's scope); must not itself raise on
   27|     # malformed input the try/except already handled.
   28|     _log.info(json.dumps({
   29|         "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
   30|         "id": trade_id,
   31|         "engine": "llm",
   32|         "in": {
   33|             "body_ratio": features.get("body_ratio", 0.0),
   34|             "retest_depth": features.get("retest_depth", 0.0),
   35|             "displacement": features.get("displacement", 0.0),
   36|         },
   37|         "out": out,
   38|     }))
   39|     return out

### config_layer.llm_scorer:llm_score_safe  (src/config_layer/llm_scorer.py:282-308)
  282| def llm_score_safe(metrics: dict) -> float:
  283|     """Circuit-breaker wrapper: returns 0.5 (neutral abstention) after _FAIL_COUNT_DISABLE failures.
  284| 
  285|     Callers should check llm_scorer.CIRCUIT_OPEN to distinguish a genuine 0.5
  286|     score from a fallback neutral returned because the gate is disabled.
  287|     """
  288|     global FAIL_COUNT, CIRCUIT_OPEN
  289|     try:
  290|         score = llm_score(metrics)
  291|         FAIL_COUNT = 0
  292|         return score
  293|     except Exception as _exc:
  294|         FAIL_COUNT += 1
  295|         if FAIL_COUNT > _FAIL_COUNT_DISABLE:
  296|             if not CIRCUIT_OPEN:
  297|                 CIRCUIT_OPEN = True
  298|                 logger.error(
  299|                     "LLM scoring circuit OPEN after %d failures — gate disabled, "
  300|                     "returning neutral 0.5 for all subsequent calls. Last error: %s",
  301|                     FAIL_COUNT, _exc,
  302|                 )
  303|             return 0.5  # circuit open — gate disabled
  304|         logger.warning(
  305|             "LLM scoring failure %d/%d — returning neutral 0.5. Error: %s",
  306|             FAIL_COUNT, _FAIL_COUNT_DISABLE, _exc,
  307|         )
  308|         return 0.5  # transient failure — gate still active
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.llm_scorer:llm_score  src/config_layer/llm_scorer.py:112  `def llm_score(metrics: dict, endpoint: str = SERVER_URL) -> float:`  - Score a metrics dict via the local inference server with Groq fallback.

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


============================== PACKET A-0125 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0125 (tier A) - root engines.ml_gaussian_engine:MLGaussianEngine.__init__
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MLGaussianEngine.__init__ -> MLGaussianEngine._load_model -> GaussianModelRegistry.__init__
- Called from: engines.ml_gaussian_engine:MLGaussianEngine.compute, research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### engines.ml_gaussian_engine:MLGaussianEngine.__init__  (src/engines/ml_gaussian_engine.py:39-52)
   39|     def __init__(self, config: dict, preload: bool = False):
   40|         self.config = config
   41|         self._model = None
   42|         self._scaler = None
   43|         self._model_version: Optional[str] = None
   44|         self._load_failed: bool = False
   45|         self._semantic_refused: bool = False
   46|         self._semantic_refusal: Optional[BaseException] = None
   47|         # P0 name-anchored contract: live names in the order the model was trained.
   48|         self._feature_schema_resolved: Optional[list] = None
   49|         self._schema_alignment: Optional[str] = None
   50| 
   51|         if preload:
   52|             self._load_model()

### engines.ml_gaussian_engine:MLGaussianEngine._load_model  (src/engines/ml_gaussian_engine.py:54-187)
   54|     def _load_model(self) -> None:
   55|         """
   56|         Load GaussianNBModel + StandardScaler from the active registry entry.
   57|         Sets self._load_failed = True on an ordinary exception (fail-open).
   58|         FeatureSemanticIncompatible is stored and re-raised by compute().
   59|         """
   60|         from features.semantic_equivalence import FeatureSemanticIncompatible
   61|         try:
   62|             import os
   63|             from core.model_registry import GaussianModelRegistry
   64|             from training.trainer import load_gaussian_model
   65| 
   66|             registry = GaussianModelRegistry()
   67| 
   68|             # Instrument-aware lookup: GAUSSIAN_INSTRUMENT env var takes priority,
   69|             # then config["instrument"] key, then legacy EURUSD fallback.
   70|             _instrument = os.getenv("GAUSSIAN_INSTRUMENT") or (
   71|                 self.config.get("instrument") if isinstance(self.config, dict) else None
   72|             )
   73|             active_version = (
   74|                 registry.get_active_version(_instrument) if _instrument else None
   75|             ) or registry.get_active_gaussian()
   76| 
   77|             if _instrument and active_version:
   78|                 logger.info(
   79|                     "MLGaussianEngine: instrument-aware lookup '%s' → version '%s'",
   80|                     _instrument, active_version,
   81|                 )
   82| 
   83|             if active_version is None:
   84|                 logger.warning(
   85|                     "MLGaussianEngine: no active Gaussian model in registry. "
   86|                     "Falling back to 0.5."
   87|                 )
   88|                 self._load_failed = True
   89|                 return
   90| 
   91|             reg_data = registry._load()
   92|             entry = reg_data.get(active_version, {})
   93|             # EPIC-84 KEPT: legacy on-disk registry entry normalization (same
   94|             # pattern as ema_momentum_kernel's GaussianRegistry), not a
   95|             # config-authoring fallback.
   96|             model_file = entry.get("model_file", f"{active_version}.json")
   97| 
   98|             # Strip leading "models/" prefix: load_gaussian_model prepends MODELS_DIR
   99|             # internally, so passing a path already rooted at "models/" doubles it.
  100|             from pathlib import Path as _Path
  101|             _mf = _Path(model_file)
  102|             if _mf.parts and _mf.parts[0].lower() == "models":
  103|                 model_file = str(_Path(*_mf.parts[1:]))
  104| 
  105|             model, scaler, _meta = load_gaussian_model(model_file)
  106| 
  107|             self._model = model
  108|             self._scaler = scaler
  109|             self._model_version = active_version
  110|             self._load_failed = False
  111|             if isinstance(_meta, dict):
  112|                 # EPIC-84 KEPT: feeds the explicit refusal check immediately
  113|                 # below ("refuse rather than truncate") — not a silent accept.
  114|                 self._feature_schema_resolved = list(
  115|                     _meta.get("feature_schema_resolved") or []
  116|                 )
  117|                 self._schema_alignment = _meta.get("schema_alignment")
  118|             if not self._feature_schema_resolved:
  119|                 # Contract requires a resolved order — refuse rather than truncate.
  120|                 logger.warning(
  121|                     "MLGaussianEngine: no feature_schema_resolved for version='%s' — "
  122|                     "refusing load (name-anchored contract).",
  123|                     active_version,
  124|                 )
  125|                 self._model = None
  126|                 self._scaler = None
  127|                 self._load_failed = True
  128|                 return
  129| 
  130|             # STORY-1.6: register under the *registry version id* used at compute().
  131|             # load_gaussian_model registers under the model file path only.
  132|             # Hash registration remains for telemetry; name-anchored extract is
  133|             # the scoring authority (hash mismatch no longer forces 0.5 fallback).
  134|             from features.feature_schema import FeatureSchemaRegistry
  135|             _hash = None
  136|             if isinstance(_meta, dict):
  137|                 _hash = _meta.get("feature_order_hash")
  138|             if not _hash:
  139|                 try:
  140|                     import json as _json
  141|                     from training.trainer import MODELS_DIR
  142|                     _bundle = _json.loads((MODELS_DIR / model_file).read_text(encoding="utf-8"))
  143|                     _hash = _bundle.get("feature_order_hash")
  144|                 except Exception:
  145|                     _hash = None
  146|             if _hash:
  147|                 FeatureSchemaRegistry.register(active_version, str(_hash))
  148|                 logger.info(
  149|                     "MLGaussianEngine: registered schema hash for version='%s' "
  150|                     "(informational; scoring uses name-anchored order)",
  151|                     active_version,
  152|                 )
  153| 
  154|             logger.info(
  155|                 "MLGaussianEngine: loaded model version='%s' n_features=%d "
  156|                 "alignment=%s resolved_dim=%d",
  157|                 active_version,
  158|                 model.n_features,
  159|                 self._schema_alignment,
  160|                 len(self._feature_schema_resolved),
  161|             )
  162| 
  163|         except FeatureSemanticIncompatible as exc:
  164|             logger.error(
  165|                 "MLGaussianEngine: semantic contract refused load — %s. "
  166|                 "compute() will raise; neutral 0.5 is not a substitute.",
  167|                 exc,
  168|             )
  169|             self._model = None
  170|             self._scaler = None
  171|             self._feature_schema_resolved = None
  172|             self._schema_alignment = None
  173|             self._load_failed = False
  174|             self._semantic_refused = True
  175|             self._semantic_refusal = exc
  176|             return
  177| 
  178|         except Exception as exc:
  179|             logger.warning(
  180|                 "MLGaussianEngine: model load failed — %s. "
  181|                 "Will return 0.5 fallback on all compute() calls.", exc,
  182|             )
  183|             self._model = None
  184|             self._scaler = None
  185|             self._feature_schema_resolved = None
  186|             self._schema_alignment = None
  187|             self._load_failed = True
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- core.model_registry:GaussianModelRegistry.get_active_gaussian  src/core/model_registry.py:637  `def get_active_gaussian(self) -> Optional[str]:`  - Legacy: returns active version for the default instrument (EURUSD).
TRIVIAL (omitted, <= 4 lines): GaussianModelRegistry.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?._load[7], ?.get_active_version[2], ?.register[4]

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


============================== PACKET A-0126 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0126 (tier A) - root engines.ml_gaussian_engine:MLGaussianEngine.compute
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MLGaussianEngine.compute -> FeatureSemanticIncompatible.__init__ -> extract_model_feature_vector
- Called from: features.semantic_equivalence:require_artifact_compatible, features.semantic_equivalence:require_training_feature_contract, scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_trained, scripts.analysis.run_gaussian_xauusd_2m:main, scripts.research.run_xau_metals_protocol_v1:score_candidates

CODE (only these functions are under review; STUBS are context only)
### engines.ml_gaussian_engine:MLGaussianEngine.compute  (src/engines/ml_gaussian_engine.py:189-296)
  189|     def compute(self, input_data: dict, candle_idx: int = 0, direction: str = "long") -> dict:
  190|         """
  191|         Compute ML-based Gaussian score from a canonical feature dict.
  192| 
  193|         Pipeline (P0 name-anchored contract, 2026-07-22):
  194|           1. Lazy model load (schema resolved at load)
  195|           2. Build vector by **trained name order** (resolved live names) —
  196|              never ambient extract + silent truncate
  197|           3. If direction='short', mirror directional features in that order
  198|           4. Require len(vec) == model.n_features (exact)
  199|           5. Scale + predict_expected_rr + sigmoid map to score
  200| 
  201|         Returns dict with: score, reason, meta (on success)
  202|         """
  203|         _fallback = {"score": 0.5, "reason": "ml_gaussian_fallback"}
  204| 
  205|         if self._model is None and not self._load_failed and not self._semantic_refused:
  206|             self._load_model()
  207| 
  208|         if self._semantic_refused:
  209|             from features.semantic_equivalence import FeatureSemanticIncompatible
  210|             refusal = self._semantic_refusal
  211|             if isinstance(refusal, FeatureSemanticIncompatible):
  212|                 raise refusal
  213|             raise FeatureSemanticIncompatible(
  214|                 "UNVERIFIED",
  215|                 "MLGaussianEngine semantic load was refused without a stored status",
  216|             )
  217| 
  218|         if self._model is None or self._load_failed:
  219|             return _fallback
  220| 
  221|         if not self._feature_schema_resolved:
  222|             return {
  223|                 "score": 0.5,
  224|                 "reason": "ml_gaussian_no_resolved_schema",
  225|             }
  226| 
  227|         try:
  228|             from features.gaussian_schema_contract import (
  229|                 GaussianSchemaError,
  230|                 extract_model_feature_vector,
  231|             )
  232| 
  233|             try:
  234|                 vec = extract_model_feature_vector(
  235|                     input_data, self._feature_schema_resolved
  236|                 )
  237|             except GaussianSchemaError as gse:
  238|                 logger.warning(
  239|                     "MLGaussianEngine: name-anchored extract failed — %s", gse
  240|                 )
  241|                 return {
  242|                     "score": 0.5,
  243|                     "reason": "ml_gaussian_schema_extract_failed",
  244|                     "meta": {"error": str(gse)},
  245|                 }
  246| 
  247|             # Mirror directional features for short trades so the model (trained in
  248|             # long perspective via --mirror-short-features) scores correctly.
  249|             if direction == "short":
  250|                 try:
  251|                     from core.model_registry import _mirror_features_for_short
  252|                     vec = _mirror_features_for_short(
  253|                         vec, self._feature_schema_resolved
  254|                     )
  255|                 except Exception as _me:
  256|                     logger.debug("MLGaussianEngine: short mirroring skipped — %s", _me)
  257| 
  258|             # P0 FAIL-CLOSED: exact width only — never silent truncate (schema v4).
  259|             if len(vec) != self._model.n_features:
  260|                 logger.error(
  261|                     "MLGaussianEngine: feature vector length %d != model.n_features %d. "
  262|                     "Refusing silent truncate — returning 0.5 fallback.",
  263|                     len(vec), self._model.n_features,
  264|                 )
  265|                 return {
  266|                     "score": 0.5,
  267|                     "reason": "ml_gaussian_dim_mismatch",
  268|                     "meta": {
  269|                         "got": len(vec),
  270|                         "expected": self._model.n_features,
  271|                     },
  272|                 }
  273| 
  274|             scaled = self._scaler.transform_one(vec)
  275|             expected_rr, confidence, probs = self._model.predict_expected_rr(scaled)
  276| 
  277|             score = 1.0 / (1.0 + math.exp(-expected_rr))
  278|             score = max(0.0, min(1.0, score))
  279| 
  280|             return {
  281|                 "score": round(score, 4),
  282|                 "reason": "ml_gaussian",
  283|                 "meta": {
  284|                     "expected_rr":   round(expected_rr, 4),
  285|                     "confidence":    round(confidence, 4),
  286|                     "model_version": self._model_version,
  287|                     "schema_alignment": self._schema_alignment,
  288|                     "n_features": self._model.n_features,
  289|                 },
  290|             }
  291| 
  292|         except Exception as exc:
  293|             logger.warning(
  294|                 "MLGaussianEngine.compute() failed — %s. Returning 0.5 fallback.", exc
  295|             )
  296|             return _fallback

### features.semantic_equivalence:FeatureSemanticIncompatible.__init__  (src/features/semantic_equivalence.py:76-81)
   76|     def __init__(self, status: str, message: str, details: Optional[dict] = None):
   77|         if status not in STATUSES or status == "MATCH":
   78|             raise ValueError(f"refusal status must be a non-MATCH conformance status, got {status!r}")
   79|         self.status = status
   80|         self.details = details or {}
   81|         super().__init__(f"{status}: {message}")

### features.gaussian_schema_contract:extract_model_feature_vector  (src/features/gaussian_schema_contract.py:122-143)
  122| def extract_model_feature_vector(
  123|     features: Mapping[str, object],
  124|     trained_order: Sequence[str],
  125| ) -> List[float]:
  126|     """Build the model input vector in **trained name order** from a feature dict.
  127| 
  128|     ``trained_order`` must already be **resolved** live names (see
  129|     ``resolve_trained_feature_schema``). Missing keys raise — never zero-fill.
  130|     """
  131|     if not trained_order:
  132|         raise GaussianSchemaError("trained_order is empty — refusing extract")
  133|     try:
  134|         return [float(features[name]) for name in trained_order]
  135|     except KeyError as exc:
  136|         raise GaussianSchemaError(
  137|             f"Live feature dict missing '{exc.args[0]}' required by the Gaussian "
  138|             f"model's trained order. Pipeline must emit all resolved names."
  139|         ) from exc
  140|     except (TypeError, ValueError) as exc:
  141|         raise GaussianSchemaError(
  142|             f"Gaussian feature coercion failed: {exc}"
  143|         ) from exc
STUBS (callees outside this flow - signature + first docstring line only)
- engines.ml_gaussian_engine:MLGaussianEngine._load_model  src/engines/ml_gaussian_engine.py:54  `def _load_model(self) -> None:`  - Load GaussianNBModel + StandardScaler from the active registry entry.
- core.model_registry:_mirror_features_for_short  src/core/model_registry.py:715  `def _mirror_features_for_short(x: list, feature_order) -> list:`  - Mirror a 35-dim feature vector from short perspective to long perspective.
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314]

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


============================== PACKET A-0127 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0127 (tier A) - root engines.scoring_engine:compute_gaussian_score
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_gaussian_score -> ScoringEngine.attach_reporter [i] -> ScoringEngine.compute [i]
- Called from: bitnet._smoke_test:test_gaussian_scoring, bitnet._smoke_test:test_scoring_engine_api

CODE (only these functions are under review; STUBS are context only)
### engines.scoring_engine:compute_gaussian_score  (src/engines/scoring_engine.py:64-99)
   64| def compute_gaussian_score(features: list, params: dict) -> float:
   65|     """
   66|     Compute weighted Gaussian score from a feature vector and zone params.
   67|     """
   68|     try:
   69|         from bitnet.zone_cosine_searcher import compute_gaussian_score as _cgs
   70| 
   71|         return _cgs(features, params)
   72|     except ImportError:
   73|         # EPIC-84 KEPT: this whole branch is the optional-import fail-open
   74|         # fallback for when bitnet.zone_cosine_searcher is unavailable (only
   75|         # exercised today by src/bitnet/_smoke_test.py). Forcing these to
   76|         # raise on absence would turn a graceful degraded-score path into a
   77|         # hard crash when an optional dependency is missing — contrary to
   78|         # this repo's documented optional-import error mode.
   79|         mu = params.get("mu", {})
   80|         sigma = params.get("sigma", {})
   81|         weights = params.get("weights", {})
   82|         fidxs = params.get("feature_indices", {"depth": 0, "body": 1, "disp": 2})
   83| 
   84|         total = 0.0
   85|         total_w = 0.0
   86|         for fname, fidx in fidxs.items():
   87|             if fidx >= len(features):
   88|                 continue
   89|             x = features[fidx]
   90|             m = mu.get(fname, 0.5)
   91|             s = sigma.get(fname, 0.2)
   92|             w = weights.get(fname, 1.0 / max(len(fidxs), 1))
   93|             if s <= 0:
   94|                 continue
   95|             g = math.exp(-((x - m) ** 2) / (2.0 * s**2))
   96|             total += w * g
   97|             total_w += w
   98| 
   99|         return total / total_w if total_w > 0 else 0.0

### engines.scoring_engine:ScoringEngine.compute  (src/engines/scoring_engine.py:130-162)
  130|     def compute(self, features: dict) -> Dict:
  131|         """
  132|         Canonical scoring path.
  133|         Returns score and p_win in [0,1].
  134|         """
  135|         if not isinstance(features, dict):
  136|             raise TypeError("ScoringEngine input must be dict")
  137| 
  138|         #validate_features(features, CANONICAL_FEATURES)
  139|         validate_feature_values(features)
  140| 
  141|         body = max(0.0, min(1.0, float(features["body_ratio"])))
  142|         retest_depth = max(0.0, min(1.0, float(features["retest_depth"])))
  143|         disp_strength = max(0.0, float(features["disp_strength"]))
  144| 
  145|         disp_score = min(disp_strength / 2.0, 1.0)
  146|         retest_score = math.exp(-((retest_depth - 0.4) ** 2) / 0.08)
  147| 
  148|         score = 0.4 * body + 0.4 * disp_score + 0.2 * retest_score
  149|         score = max(0.0, min(1.0, float(score)))
  150|         p_win = 1.0 / (1.0 + math.exp(-4.5 * (score - 0.5)))
  151|         p_win = max(0.0, min(1.0, float(p_win)))
  152| 
  153|         print(f"[SCORE] {score:.4f} p_win={p_win:.4f}")
  154|         return {
  155|             "score": round(score, 6),
  156|             "p_win": round(p_win, 4),
  157|             "components": {
  158|                 "body": round(body, 4),
  159|                 "disp": round(disp_score, 4),
  160|                 "retest": round(retest_score, 4),
  161|             },
  162|         }
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.zone_cosine_searcher:compute_gaussian_score  src/bitnet/zone_cosine_searcher.py:222  `def compute_gaussian_score(`  - Score a feature vector against a zone dict loaded from zone_registry.json.
- features.schema_validator:validate_feature_values  src/features/schema_validator.py:46  `def validate_feature_values(features: dict) -> None:`  - Validate all feature values are finite floats (no NaN, no None, no inf).
TRIVIAL (omitted, <= 4 lines): ScoringEngine.attach_reporter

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


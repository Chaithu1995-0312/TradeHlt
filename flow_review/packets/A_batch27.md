
============================== PACKET A-0148 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0148 (tier A) - root features.confirmation_state:armed_setups
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): armed_setups -> wait_for_next_series [i] -> wait_for_next_candle
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.confirmation_state:wait_for_next_series  (src/features/confirmation_state.py:44-58)
   44| def wait_for_next_series(long_flags, short_flags, contiguous, open_, close) -> np.ndarray:
   45|     """Per-bar state. Bar i confirms the setups on bar i-1 when the two bars are contiguous."""
   46|     long_flags = np.asarray(long_flags)
   47|     short_flags = np.asarray(short_flags)
   48|     contiguous = np.asarray(contiguous, dtype=bool)
   49|     open_ = np.asarray(open_, dtype=float)
   50|     close = np.asarray(close, dtype=float)
   51|     n = len(close)
   52|     out = np.zeros(n, dtype=np.int8)
   53|     for i in range(1, n):
   54|         out[i] = wait_for_next_candle(
   55|             bool(long_flags[i - 1]), bool(short_flags[i - 1]),
   56|             bool(contiguous[i]), float(open_[i]), float(close[i]),
   57|         )
   58|     return out

### features.confirmation_state:wait_for_next_candle  (src/features/confirmation_state.py:28-41)
   28| def wait_for_next_candle(setup_long, setup_short, contiguous, open_, close) -> int:
   29|     """Confirm a setup that was armed on the previous bar.
   30| 
   31|     Returns +1 long, -1 short, or 0. `contiguous` is false across a session or weekend
   32|     gap, which expires the pending setup. This function does not read the current bar's
   33|     pattern: the caller passes the previous bar's setups.
   34|     """
   35|     if not contiguous:
   36|         return 0
   37|     if close > open_ and setup_long:
   38|         return 1
   39|     if close < open_ and setup_short:
   40|         return -1
   41|     return 0
TRIVIAL (omitted, <= 4 lines): armed_setups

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


============================== PACKET A-0149 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0149 (tier A) - root features.crt_feature_builder:build_bitnet_features
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_bitnet_features -> _require -> ema_spread
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-050: `retest_depth` had TWO mathematical definitions under one name — CRT emission renamed to FM-027/FM-028 [REMEDIATED CH-002]
- F-117: Four feature semantic defects fixed and activated (user-authorized): FM-027 retrace was the share KEPT and abs-folded failed setups into the

CODE (only these functions are under review; STUBS are context only)
### features.crt_feature_builder:build_bitnet_features  (src/features/crt_feature_builder.py:79-316)
   79| def build_bitnet_features(trade: dict, candle: dict, state: dict) -> dict:
   80|     """
   81|     Build full canonical feature vector for BitNet from trade, candle and state.
   82| 
   83|     Parameters
   84|     ----------
   85|     trade : dict
   86|         CRT trade output: entry, sl, tp
   87|     candle : dict
   88|         Raw OHLCV + indicator data
   89|     state : dict
   90|         Market state features from FeatureStore / pipeline
   91| 
   92|     Returns
   93|     -------
   94|     dict
   95|         Feature dict with ALL CANONICAL_FEATURES keys, all float values
   96|     """
   97|     features = {}
   98| 
   99|     # --------------------------
  100|     # OHLCV (MANDATORY)
  101|     # --------------------------
  102|     features["open"]     = float(candle["open"])
  103|     features["high"]     = float(candle["high"])
  104|     features["low"]      = float(candle["low"])
  105|     features["close"]    = float(candle["close"])
  106|     features["volume"]   = float(candle["volume"])
  107| 
  108|     # --------------------------
  109|     # Volume / Flow
  110|     # --------------------------
  111|     features["volume_ratio"]       = float(_require(candle, "volume_ratio", "candle"))
  112|     features["double_sweep"]       = float(_require(state, "double_sweep", "state"))
  113| 
  114|     # --------------------------
  115|     # Trend
  116|     # --------------------------
  117|     features["ema_fast"]           = float(_require(candle, "ema_fast", "candle"))
  118|     features["ema_slow"]           = float(_require(candle, "ema_slow", "candle"))
  119|     # FM-022 via derived_math (2026-07-11 lint hardening): the old bare
  120|     # `ema_fast - ema_slow` was a name collision with the canonical
  121|     # (fast - slow)/atr definition. Dead builder (F-046: 0 callers) routed to
  122|     # canonical math like its geometry block, so it cannot diverge if revived.
  123|     _atr_for_spread = float(_require(candle, "atr", "candle"))
  124|     features["ema_spread"]         = derived_math.ema_spread(
  125|         features["ema_fast"], features["ema_slow"], _atr_for_spread
  126|     ) if _atr_for_spread > 0 else 0.0
  127| 
  128|     # --------------------------
  129|     # Trend Bias / Strength
  130|     # --------------------------
  131|     trend_bias = _require(state, "trend_bias", "state")
  132|     # T-16: an UNRECOGNISED trend label used to fall to 0.0 — which is TREND_MAP["neutral"], so
  133|     # "we don't understand this feeder's label" was indistinguishable from "the feeder said
  134|     # neutral". Raise instead; the legal domain is exactly TREND_MAP's keys.
  135|     _trend_key = str(trend_bias).strip().lower()
  136|     if _trend_key not in TREND_MAP:
  137|         raise ValueError(
  138|             f"crt_feature_builder: unrecognised trend_bias {trend_bias!r} "
  139|             f"(legal: {sorted(TREND_MAP)}). Not defaulting to neutral — that would silently "
  140|             "encode an unknown label as a real reading."
  141|         )
  142|     features["trend_bias"]         = TREND_MAP[_trend_key]
  143|     features["trend_strength_z"]     = float(_require(state, "trend_strength_z", "state"))
  144| 
  145|     # --------------------------
  146|     # Momentum
  147|     # --------------------------
  148|     features["momentum_score"]     = float(_require(state, "momentum_score", "state"))
  149| 
  150|     # --------------------------
  151|     # Volatility
  152|     # --------------------------
  153|     features["atr"]                = float(_require(candle, "atr", "candle"))
  154|     features["volatility_ratio"]   = float(_require(state, "volatility_ratio", "state"))
  155| 
  156|     # --------------------------
  157|     # Indicators
  158|     # --------------------------
  159|     features["rsi_14"]             = float(_require(candle, "rsi_14", "candle"))
  160|     features["macd_line"]          = float(_require(candle, "macd_line", "candle"))
  161|     features["macd_signal"]        = float(_require(candle, "macd_signal", "candle"))
  162|     # v4.0 MACD SPLIT (schema v3.0 emitted ONE `macd_hist` whose value was the Z-SCORED one —
  163|     # compute_normalization overwrote it in place, contradicting FM-049's declared formula).
  164|     # BOTH are TRANSCRIBED, never re-derived here. Computing `macd_line - macd_signal` locally
  165|     # would re-derive registered FM-049 outside the registry — caught by feature_math_lint
  166|     # (its `impl` is feature_pipeline.compute_indicators, a vectorized pipeline stage with no
  167|     # scalar counterpart to route through, so there is nothing legitimate to call). This module
  168|     # is a transcriber: the feeder owns the math. A feeder still on the v3.0 spelling supplies
  169|     # `macd_hist`, which WAS the z-scored series, so that is where it maps.
  170|     features["macd_hist_raw"]      = float(_require(candle, "macd_hist_raw", "candle"))
  171|     features["macd_hist_z"]        = float(candle.get("macd_hist_z", _require(candle, "macd_hist", "candle")))
  172| 
  173|     # --------------------------
  174|     # Structure
  175|     # --------------------------
  176|     features["sweep_detected"]     = float(_require(state, "sweep_detected", "state"))
  177|     features["liquidity_sweep"]    = float(_require(state, "liquidity_sweep", "state"))
  178|     features["break_of_structure"] = float(_require(state, "break_of_structure", "state"))
  179| 
  180|     # --------------------------
  181|     # Swing
  182|     # --------------------------
  183|     features["swing_high"]         = float(_require(state, "swing_high", "state"))
  184|     features["swing_low"]          = float(_require(state, "swing_low", "state"))
  185|     features["higher_high"]        = float(_require(state, "higher_high", "state"))
  186|     features["lower_low"]          = float(_require(state, "lower_low", "state"))
  187| 
  188|     # --------------------------
  189|     # Candle Anatomy
  190|     # --------------------------
  191|     # Phase-3a: geometry via resolve_fm (FM-001 / FM-002 / FM-010), same identities as
  192|     # candle_math / composition path. body_ratio = body_size / candle_range, bounded [0,1].
  193|     # (Previously computed body_size / total_wick here — corrected 2026-07-05.)
  194|     # v4.0: slot name is candle_range (high - low); misnomer wick_size is read-side alias only.
  195|     o, h, l, c = features["open"], features["high"], features["low"], features["close"]
  196|     features["body_size"]          = float(_FM_BUILDER["FM-001"](o, c))
  197|     features["candle_range"]       = float(_FM_BUILDER["FM-002"](h, l))
  198|     features["body_ratio"]         = float(_FM_BUILDER["FM-010"](o, h, l, c))
  199| 
  200|     # --------------------------
  201|     # Regime
  202|     # --------------------------
  203|     features["volatility_regime"]  = float(_require(state, "volatility_regime", "state"))
  204| 
  205|     # --------------------------
  206|     # Time / Session
  207|     # --------------------------
  208|     # T-16: PRESENCE is strict (an absent `session` is a feeder defect, not a value), but a
  209|     # SUPPLIED-yet-unrecognised label keeps the deliberate out-of-band SESSION_UNKNOWN sentinel
  210|     # + integrity event below. Those are two different failures and stay distinguishable:
  211|     # "the feeder never sent it" raises; "the feeder sent something we don't recognise" is a
  212|     # data-quality signal that must remain visible rather than abort a batch.
  213|     raw_session = _require(candle, "session", "candle")
  214|     # T-15 (2026-07-20): local renamed session -> session_label. Assigning to a
  215|     # bare name `session` was flagged by feature_math_lint as a re-derivation of
  216|     # FM-052 after temporal_context registration — false positive: this is string
  217|     # NORMALIZATION of a feeder-supplied label, not the int8 hour-bucket feature.
  218|     # Module remains 0-caller dead code (F-046); rename keeps the floor honest.
  219|     session_label = str(raw_session).strip().lower()
  220|     if session_label in SESSION_MAP:
  221|         features["session"] = SESSION_MAP[session_label]
  222|     else:
  223|         # Explicit out-of-band encoding (no longer silently mapped to 0.0=london).
  224|         features["session"] = SESSION_UNKNOWN
  225|         emit_integrity_event(
  226|             "SESSION_UNKNOWN",
  227|             "WARNING",
  228|             "crt_feature_builder",
  229|             {
  230|                 "raw_session":   repr(raw_session),
  231|                 "normalized":    session_label,
  232|                 "encoded_value": SESSION_UNKNOWN,
  233|             },
  234|         )
  235|         # EPIC-84 KEPT: opt-in debug strictness toggle (default off), not a
  236|         # behavioral value substitution — and this module is documented
  237|         # 0-caller dead code (F-046, comment above), so unreachable today.
  238|         if os.environ.get("STRICT_SESSION_VALIDATION", "false").lower() == "true":
  239|             raise ValueError(f"Unknown session value: {raw_session!r}")
  240|     features["hour_of_day"]        = float(_require(candle, "hour_of_day", "candle"))
  241| 
  242|     # --------------------------
  243|     # CRT Trade Specific
  244|     # --------------------------
  245|     features["disp_strength"]      = float(_require(state, "disp_strength", "state"))
  246|     features["retest_depth"]       = float(_require(state, "retest_depth", "state"))
  247|     features["candles_since_sweep"] = float(_require(state, "candles_since_sweep", "state"))
  248| 
  249|     # --------------------------
  250|     # Liquidity / Volume (schema v3.0 tail, indices 36-38)
  251|     # --------------------------
  252|     # Absent from this builder since v2.0 — the reason it would AssertionError against any
  253|     # post-v2 CANONICAL_FEATURES. Sourced from `state` (the FeatureStore/pipeline-supplied
  254|     # market-state dict) like every other derived structural feature above; this builder is a
  255|     # TRANSCRIBER, it does not compute liquidity geometry.
  256|     features["liquidity_distance"]       = float(_require(state, "liquidity_distance", "state"))
  257|     features["liquidity_pressure_score"] = float(_require(state, "liquidity_pressure_score", "state"))
  258|     features["volume_spike"]             = float(_require(candle, "volume_spike", "candle"))
  259| 
  260|     # --------------------------
  261|     # SMC primitives (schema v5.0 tail, indices 39-47) — CH-htfcrt-parent-candle-smc-v1
  262|     # (2026-08-15). Same TRANSCRIBER contract as the liquidity/volume block above: sourced
  263|     # from `state` (the FeatureStore/pipeline-supplied market-state dict), not computed here.
  264|     # --------------------------
  265|     features["order_block_distance"]      = float(_require(state, "order_block_distance", "state"))
  266|     features["fvg_distance"]              = float(_require(state, "fvg_distance", "state"))
  267|     features["breaker_distance"]          = float(_require(state, "breaker_distance", "state"))
  268|     features["mitigation_block_distance"] = float(_require(state, "mitigation_block_distance", "state"))
  269|     features["pdh_distance"]              = float(_require(state, "pdh_distance", "state"))
  270|     features["pdl_distance"]              = float(_require(state, "pdl_distance", "state"))
  271|     features["eqh_distance"]              = float(_require(state, "eqh_distance", "state"))
  272|     features["eql_distance"]              = float(_require(state, "eql_distance", "state"))
  273|     features["change_of_character"]       = float(_require(state, "change_of_character", "state"))
  274|     # Schema v7.0 tail, indices 48-53 (CH-feature-semantic-fixes-v7): presence flags, same
  275|     # transcriber contract -- sourced from `state`, never computed or defaulted here.
  276|     for _flag in ("order_block_present", "fvg_present", "breaker_present",
  277|                   "mitigation_block_present", "eqh_present", "eql_present"):
  278|         features[_flag] = float(_require(state, _flag, "state"))
  279|     # Schema v8.0 tail, indices 54-70 (CH-candle-pattern-observations-v8): candle-pattern
  280|     # observations, same transcriber contract.
  281|     from features.candle_patterns import PATTERN_COLUMNS as _pattern_cols
  282|     for _flag in _pattern_cols:
  283|         features[_flag] = float(_require(state, _flag, "state"))
  284|     # Schema v9.0 tail. Not added through PATTERN_COLUMNS (morning_star is outside that tuple).
  285|     for _name in CANONICAL_FEATURES[SCHEMA_V8_FEATURE_DIM:]:
  286|         features[_name] = float(_require(state, _name, "state"))
  287| 
  288|     # --------------------------
  289|     # NaN Guard
  290|     # --------------------------
  291|     _nan_replaced = 0
  292|     for k, v in features.items():
  293|         if np.isnan(v) or np.isinf(v):
  294|             logger.warning("NaN/inf detected in %s → setting to 0.0", k)
  295|             features[k] = 0.0
  296|             _nan_replaced += 1
  297| 
  298|     # --------------------------
  299|     # STRICT SCHEMA VALIDATION
  300|     # --------------------------
  301|     output_keys = set(features.keys())
  302|     canonical_keys = set(CANONICAL_FEATURES)
  303| 
  304|     if output_keys != canonical_keys:
  305|         missing = canonical_keys - output_keys
  306|         extra   = output_keys - canonical_keys
  307|         raise AssertionError(f"Feature schema mismatch!\nMissing: {missing}\nExtra: {extra}")
  308| 
  309|     # Data-completeness signal: fraction of non-zero canonical features after NaN guard.
  310|     # Stored as _quality so gate callers can abstain on thin/empty inputs.
  311|     # BitNetRunner and other canonical-key consumers ignore this key safely.
  312|     total = len(CANONICAL_FEATURES)
  313|     non_zero = sum(1 for k in CANONICAL_FEATURES if features[k] != 0.0)
  314|     features["_quality"] = round(non_zero / total, 4) if total else 0.0
  315| 
  316|     return features

### features.crt_feature_builder:_require  (src/features/crt_feature_builder.py:54-76)
   54| def _require(d: dict, key: str, source: str) -> object:
   55|     """Strict FEEDER accessor — raises if the key is absent (T-16, CLAUDE.md Section 6.5).
   56| 
   57|     Sibling of the ten `_require`-style accessors already in this repo
   58|     (`runtime/backtest_v2._require_bt_cfg`, `features/feature_pipeline._require_fp_cfg`,
   59|     `runtime/live_engine_hook._require_cfg`, ...). Same rule, applied one layer out: these are
   60|     FEEDER dicts (trade / candle / state) rather than config sections, but the failure mode is
   61|     identical — a soft `.get(key, 0.0)` makes "the feeder never supplied this" indistinguishable
   62|     from "the feeder measured exactly zero", and a zero-filled canonical feature is not a neutral
   63|     input, it is a fabricated observation that scores downstream as if measured.
   64| 
   65|     This module previously used `.get(key, 0.0)` for all 33 reads. That was a coherent-but-unsafe
   66|     transcriber contract; it is now strict throughout. Deliberately NOT half-converted: mixing
   67|     strict and soft reads in one builder would raise on some absent keys while silently
   68|     zero-filling others, which is a worse contract than either extreme.
   69|     """
   70|     if key not in d or d[key] is None:
   71|         raise KeyError(
   72|             f"crt_feature_builder: required {source} key {key!r} is absent. "
   73|             "No silent zero-fill — supply the value or fix the feeder "
   74|             "(CLAUDE.md Section 6.5: a missing key is an error, not a default)."
   75|         )
   76|     return d[key]
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): ema_spread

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


============================== PACKET A-0150 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0150 (tier A) - root features.crt_state_resolver:coerce_crt_field
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): coerce_crt_field -> CRTStateResolver.apply_crt_config [i] -> _crt_config_version -> CRTStateResolver._install_crtconfig_thresholds -> CRTStateResolver._load_lifecycle -> CRTStateResolver.config_source [i] -> CRTStateResolver.config_version [i] -> CRTStateResolver.variant_id [i]
- Called from: features.crt_state_resolver:CRTStateResolver.__init__, scripts.research.validate_crt_state_resolver:interactive_tune
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:coerce_crt_field  (src/features/crt_state_resolver.py:148-155)
  148| def coerce_crt_field(field: str, value: object) -> object:
  149|     if isinstance(value, bool):
  150|         return value
  151|     if field in _CRT_INT_FIELDS:
  152|         return int(value)  # type: ignore[arg-type]
  153|     if isinstance(value, (int, float)):
  154|         return float(value)
  155|     return value

### features.crt_state_resolver:CRTStateResolver.apply_crt_config  (src/features/crt_state_resolver.py:519-531)
  519|     def apply_crt_config(self, crt_config: object, *, source: str | None = None) -> None:
  520|         """Point this instance at a new CRTConfig and refresh the cached reads."""
  521|         self._crt_config = crt_config
  522|         if source is not None:
  523|             self._config_source = source
  524|         self._config_version = _crt_config_version(crt_config)
  525|         self._install_crtconfig_thresholds()
  526|         self._lifecycle = self._load_lifecycle()
  527|         thr0 = self._config.get("thresholds", {})
  528|         self._range_atr_period = int(thr0["range_atr_period"])
  529|         if self._range_atr_period < 1:
  530|             raise ConfigLoadError("thresholds.range_atr_period must be >= 1")
  531|         self._ohlc_buffer_cap = max(self._range_atr_period * 3, 48)

### features.crt_state_resolver:_crt_config_version  (src/features/crt_state_resolver.py:131-145)
  131| def _crt_config_version(cfg: object) -> str | None:
  132|     """Version stamped on the object, or on its provenance record when the
  133|     frozen CRTConfig itself has no version field."""
  134|     direct = getattr(cfg, "version", None)
  135|     if direct:
  136|         return str(direct)
  137|     try:
  138|         from config_layer.crt_config_provenance import get_provenance
  139|         from config_layer.state_identity import CRTConfig
  140|     except ImportError:
  141|         return None
  142|     if not isinstance(cfg, CRTConfig):
  143|         return None
  144|     version = get_provenance(cfg).version
  145|     return str(version) if version else None

### features.crt_state_resolver:CRTStateResolver._install_crtconfig_thresholds  (src/features/crt_state_resolver.py:509-517)
  509|     def _install_crtconfig_thresholds(self) -> None:
  510|         """Copy CRTConfig fields into the resolver's existing threshold names."""
  511|         thr = self._config.setdefault("thresholds", {})
  512|         life = thr.setdefault("lifecycle", {})
  513|         cfg = self._crt_config
  514|         for yaml_key, field_name in SHARED_THRESHOLD_TO_CRT.items():
  515|             thr[yaml_key] = getattr(cfg, field_name)
  516|         for yaml_key, field_name in SHARED_LIFECYCLE_TO_CRT.items():
  517|             life[yaml_key] = getattr(cfg, field_name)

### features.crt_state_resolver:CRTStateResolver._load_lifecycle  (src/features/crt_state_resolver.py:1085-1111)
 1085|     def _load_lifecycle(self) -> dict[str, Any]:
 1086|         """Load lifecycle block from thresholds. Boolean/minute defaults match the active backtest; the HTF window
 1087|         has NO default (CH-timeframe-ssot-v2): it used to default to 4 while the active config says 16, so a
 1088|         thresholds block without it must now say which window it means."""
 1089|         thr = self._config.get("thresholds", {})
 1090|         life = thr.get("lifecycle") or {}
 1091|         if "htf_candles_per_range" not in life:
 1092|             raise ValueError(
 1093|                 "CRTStateResolver: thresholds.lifecycle.htf_candles_per_range is required (no default). It is the HTF "
 1094|                 "window in bars and must equal backtest.htf_candles_per_range of the config the engine is run with."
 1095|             )
 1096|         return {
 1097|             "htf_reset_enabled": bool(life.get("htf_reset_enabled", True)),
 1098|             "htf_candles_per_range": int(life["htf_candles_per_range"]),
 1099|             "htf_protect_states": set(
 1100|                 life.get("htf_protect_states") or ["EXPANSION", "RETEST"]
 1101|             ),
 1102|             "htf_protect_execution": bool(life.get("htf_protect_execution", True)),
 1103|             "gap_reset_enabled": bool(life.get("gap_reset_enabled", True)),
 1104|             "gap_reset_minutes": float(life.get("gap_reset_minutes", 120)),
 1105|             "shadow_on_htf_displacement_reset": bool(
 1106|                 life.get("shadow_on_htf_displacement_reset", True)
 1107|             ),
 1108|             "pending_displacement_ttl_candles": int(
 1109|                 life["pending_displacement_ttl_candles"]
 1110|             ),
 1111|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_config_provenance:get_provenance  src/config_layer/crt_config_provenance.py:129  `def get_provenance(cfg: CRTConfig) -> CRTConfigProvenance:`  - Return provenance or UNKNOWN if never stamped (this process).
TRIVIAL (omitted, <= 4 lines): CRTStateResolver.config_source, CRTStateResolver.config_version, CRTStateResolver.variant_id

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


============================== PACKET A-0151 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0151 (tier A) - root features.crt_state_resolver:CRTStateResolver.enabled_links
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTStateResolver.enabled_links -> CRTStateResolver.waived_when_features [i] -> CRTStateResolver.required_when_features [i] -> CRTStateResolver.counts [i] -> CRTStateResolver.memory [i] -> CRTStateResolver.transition_count [i] -> CRTStateResolver.lifecycle_stats [i] -> CRTStateResolver.reset_counts [i]
- Called from: charts.resolver_overlay:build_and_cache, research.rc003_distinct_object.driver:build_populations, scripts.analysis.phase1_resolver_replay_evidence:run_resolver_memory_replay, scripts.research.run_crt_state_on_mt5_xauusd:main, scripts.research.validate_crt_state_resolver:interactive_tune
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:CRTStateResolver.waived_when_features  (src/features/crt_state_resolver.py:557-564)
  557|     def waived_when_features(self) -> frozenset[str]:
  558|         """Features whose absence this instance tolerates.
  559| 
  560|         Exposed because otherwise a lax run's output is indistinguishable from a
  561|         strict one's -- reintroducing the silent gap one level up. A research
  562|         script constructing a lax resolver should print this into its report.
  563|         """
  564|         return self._waived_when_features

### features.crt_state_resolver:CRTStateResolver.required_when_features  (src/features/crt_state_resolver.py:567-573)
  567|     def required_when_features(self) -> frozenset[str]:
  568|         """Features every resolve() call must supply for THIS variant.
  569| 
  570|         Exposed so a run's actual input contract is readable rather than
  571|         inferred from the YAML plus a link set held somewhere else.
  572|         """
  573|         return self._required_when_features

### features.crt_state_resolver:CRTStateResolver.lifecycle_stats  (src/features/crt_state_resolver.py:592-600)
  592|     def lifecycle_stats(self) -> dict[str, int]:
  593|         """HTF / gap / forced reset counters since construction or last memory reset."""
  594|         return {
  595|             "htf_reset_count": self._memory.htf_reset_count,
  596|             "gap_reset_count": self._memory.gap_reset_count,
  597|             "forced_reset_count": self._memory.forced_reset_count,
  598|             "setup_reset_count": self._memory.setup_reset_count,
  599|             "last_reset_reason": self._memory.last_reset_reason,
  600|         }
TRIVIAL (omitted, <= 4 lines): CRTStateResolver.enabled_links, CRTStateResolver.counts, CRTStateResolver.memory, CRTStateResolver.transition_count, CRTStateResolver.reset_counts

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


============================== PACKET A-0152 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0152 (tier A) - root features.crt_state_resolver:CRTStateResolver.reset_memory
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTStateResolver.reset_memory -> CRTStateResolver.seed_ohlc [i] -> CRTStateResolver._apply_transition_validity [i] -> CRTStateResolver._update_memory [i] -> CRTStateResolver._sweep_price_of -> build_htf_id_timeline [i]
- Called from: charts.resolver_overlay:build_and_cache, features.crt_state_resolver:CRTStateResolver.resolve, research.rc003_distinct_object.driver:build_populations, scripts.analysis.phase1_resolver_replay_evidence:run_resolver_memory_replay, scripts.research.build_bar_matrix:build_bar_matrix
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:CRTStateResolver.seed_ohlc  (src/features/crt_state_resolver.py:611-650)
  611|     def seed_ohlc(
  612|         self,
  613|         open_: float,
  614|         high: float,
  615|         low: float,
  616|         close: float,
  617|         *,
  618|         htf_id: Optional[str] = None,
  619|     ) -> None:
  620|         """Push one pre-resolution OHLC bar into HTF-range memory (no state emit).
  621| 
  622|         Mirrors BacktestRunner warmup: HTFBuilder accumulates candles before
  623|         ``initialise_range``. Call for every raw bar *before* the first
  624|         ``resolve`` so ``active_range`` matches the engine's seed window.
  625| 
  626|         B1b: during warmup the engine does **not** rebuild active_range on HTF
  627|         change — only ``initialise_range(seed_candles)`` after warmup. We mirror
  628|         HTFBuilder non-overlapping windows and freeze only in
  629|         ``finalize_seed_range``.
  630| 
  631|         Research-shadow only. No-op for ``sweep_geometry=pipeline_swing``.
  632|         """
  633|         if self._sweep_geometry != "htf_range":
  634|             return
  635|         o, h, l, c = float(open_), float(high), float(low), float(close)
  636|         self._push_bar_ohlc(o, h, l, c)
  637|         # HTFBuilder.push equivalent (non-overlapping completed windows)
  638|         cph = int(self._lifecycle["htf_candles_per_range"])
  639|         if cph < 1:
  640|             cph = 1
  641|         self._memory.seed_window_buf.append((o, h, l, c))
  642|         if htf_id is not None:
  643|             self._memory.active_htf_id = str(htf_id)
  644|         if len(self._memory.seed_window_buf) >= cph:
  645|             self._memory.last_completed_seed = self._memory.seed_window_buf[:cph]
  646|             self._memory.last_completed_seed_htf_id = (
  647|                 str(htf_id) if htf_id is not None else self._memory.active_htf_id
  648|             )
  649|             # Drop completed window (HTFBuilder clears buffer on complete)
  650|             self._memory.seed_window_buf = self._memory.seed_window_buf[cph:]

### features.crt_state_resolver:CRTStateResolver._apply_transition_validity  (src/features/crt_state_resolver.py:2214-2263)
 2214|     def _apply_transition_validity(self, target: str) -> str:
 2215|         """Ensure the resolved state is a valid transition from current memory.
 2216| 
 2217|         Sticky dwell (engine-equivalent):
 2218|           - SWEEP / DISPLACEMENT / EXPANSION / RETEST persist across bars that
 2219|             no longer fire their entry predicates, until a *forward* transition
 2220|             or an age-based invalidate (thresholds.max_sweep_age_candles /
 2221|             expansion TTL). RANGE is NOT auto-reached on every non-match —
 2222|             that was collapsing multi-bar engine dwell into single-bar spikes.
 2223|           - RANGE remains reachable from sticky states only when the age window
 2224|             has expired (invalidate) or the target is an explicit valid edge.
 2225|         """
 2226|         current = self._memory.current_state
 2227|         if current == target:
 2228|             # Same-state hold: still check sticky age expiry
 2229|             if current in self._STICKY_STATES and self._sticky_age_expired(current):
 2230|                 self._transition_count += 1
 2231|                 return "RANGE"
 2232|             return target
 2233| 
 2234|         valid_targets = self._config["valid_transitions"].get(current, [])
 2235| 
 2236|         # Forward / lateral transitions declared in the graph.
 2237|         # RANGE from a sticky state is only taken on age expiry (or lifecycle
 2238|         # RESET, which bypasses this method via _force_range_reset). This keeps
 2239|         # multi-bar SWEEP/EXPANSION dwell intact inside an HTF window.
 2240|         if target in valid_targets:
 2241|             if (
 2242|                 target == "RANGE"
 2243|                 and current in self._STICKY_STATES
 2244|                 and not self._sticky_age_expired(current)
 2245|             ):
 2246|                 return current
 2247|             self._transition_count += 1
 2248|             return target
 2249| 
 2250|         # Not a declared edge: hold sticky state while age remains, else RANGE
 2251|         if current in self._STICKY_STATES:
 2252|             if self._sticky_age_expired(current):
 2253|                 self._transition_count += 1
 2254|                 return "RANGE"
 2255|             return current
 2256| 
 2257|         # Non-sticky (RANGE / SHADOW_PENDING / EXPIRED / RESOLUTION):
 2258|         # RANGE is always a valid soft reset from these
 2259|         if target == "RANGE":
 2260|             self._transition_count += 1
 2261|             return target
 2262| 
 2263|         return current

### features.crt_state_resolver:CRTStateResolver._update_memory  (src/features/crt_state_resolver.py:2307-2414)
 2307|     def _update_memory(
 2308|         self,
 2309|         resolved: str,
 2310|         features: dict[str, float],
 2311|         timestamp: Optional[Any] = None,
 2312|     ) -> None:
 2313|         """Update state memory after resolution.
 2314| 
 2315|         Entry indices are set only on *transition into* a state (not on every
 2316|         dwell bar) so sticky age windows actually expire.
 2317|         """
 2318|         prev = self._memory.current_state
 2319|         entered = prev != resolved
 2320|         self._memory.current_state = resolved
 2321| 
 2322|         if resolved == "SWEEP" and entered:
 2323|             self._memory.sweep_candle_index = self._memory.candle_index
 2324|             # Engine: SellSideSweep (high) → SHORT (−1), BuySide → LONG (+1)
 2325|             if self._sweep_geometry == "htf_range":
 2326|                 sig = self._detect_htf_range_sweep(features)
 2327|                 if sig != 0:
 2328|                     # sig +1 = sell-side = SHORT; −1 = buy-side = LONG
 2329|                     self._memory.displacement_direction = -1 if sig > 0 else 1
 2330|                 self._memory.sweep_price = self._sweep_price_of(sig, features)
 2331| 
 2332|         if resolved == "DISPLACEMENT" and entered:
 2333|             self._memory.displacement_candle_index = self._memory.candle_index
 2334|             self._memory.displacement_candle_close = float(features.get("close", 0.0) or 0.0)
 2335|             _o = features.get("open")
 2336|             self._memory.displacement_candle_open = float(_o) if _o is not None else None
 2337|             # STORY-83.11a: high-low of the displacement bar (engine Candle.wick_size), kept in
 2338|             # memory because EXPANSION can outlast the OHLC buffer. Unknown -> 0.0 (check skipped).
 2339|             _h, _l = features.get("high"), features.get("low")
 2340|             self._memory.displacement_candle_range = (
 2341|                 float(_h) - float(_l) if _h is not None and _l is not None else 0.0
 2342|             )
 2343|             # Direction from candle body (engine Direction.LONG/SHORT); keep
 2344|             # sweep-direction fallback already stored at SWEEP entry.
 2345|             o = features.get("open")
 2346|             c = features.get("close")
 2347|             if o is not None and c is not None and c != o:
 2348|                 self._memory.displacement_direction = 1 if c > o else -1
 2349|             elif self._memory.displacement_direction == 0:
 2350|                 tb = features.get("trend_bias", 0.0)
 2351|                 self._memory.displacement_direction = (
 2352|                     1 if tb > 0 else (-1 if tb < 0 else 0)
 2353|                 )
 2354| 
 2355|         if resolved == "EXPANSION" and entered:
 2356|             self._memory.expansion_entry_index = self._memory.candle_index
 2357|             self._memory.expansion_entry_ts = timestamp
 2358|             # Shadow resume consumes pending displacement (engine clears on confirm)
 2359|             if self._memory.pending_displacement_active:
 2360|                 # STORY-83.11a: engine try_shadow_pending_to_expansion (crt_engine_v2.py:1118-1119)
 2361|                 # RESTORES state.displacement_candle and state.direction from the pending memory
 2362|                 # before collapsing to EXPANSION. The resolver used to discard them here, leaving
 2363|                 # direction 0 for the whole shadow-resumed EXPANSION, so the reused RETEST geometry
 2364|                 # could never be evaluated. Restore the two fields that geometry reads.
 2365|                 _pdir = self._memory.pending_displacement_dir
 2366|                 if _pdir in ("LONG", "SHORT"):
 2367|                     self._memory.displacement_direction = 1 if _pdir == "LONG" else -1
 2368|                 self._memory.displacement_candle_range = self._memory.pending_displacement_range
 2369|                 # Mode-C founding (2026-10-16): the reset wiped both bar indices, so every
 2370|                 # shadow-resumed founding row had empty sweep_ts/displacement_ts and the engine
 2371|                 # rejected it (resolver_founding_bar_missing). Restore them the way the engine
 2372|                 # does: prior-window displacement candle + the new window's confirming sweep.
 2373|                 # Nothing that picks a state reads these two indices here (SWEEP age is only
 2374|                 # checked while in SWEEP), so the state track does not change.
 2375|                 self._memory.displacement_candle_index = self._memory.pending_displacement_formed_idx
 2376|                 self._memory.sweep_candle_index = self._memory.pending_sweep_candle_index
 2377|                 self._memory.pending_sweep_candle_index = -1
 2378|                 # Same pair for the retrace / extension reset: the engine restores the whole
 2379|                 # displacement candle and keeps the confirming sweep as sweep_event.
 2380|                 self._memory.displacement_candle_open = self._memory.pending_displacement_open
 2381|                 if self._memory.pending_displacement_close is not None:
 2382|                     self._memory.displacement_candle_close = self._memory.pending_displacement_close
 2383|                 self._memory.sweep_price = self._memory.pending_sweep_price
 2384|                 self._memory.pending_displacement_open = None
 2385|                 self._memory.pending_displacement_close = None
 2386|                 self._memory.pending_sweep_price = None
 2387|                 self._memory.pending_displacement_active = False
 2388|                 self._memory.pending_displacement_ttl = 0
 2389|                 self._memory.pending_displacement_formed_idx = -1
 2390|                 self._memory.pending_displacement_dir = "NONE"
 2391|                 self._memory.pending_displacement_range = 0.0
 2392| 
 2393|         if resolved == "RETEST" and entered:
 2394|             self._memory.retest_candle_index = self._memory.candle_index
 2395| 
 2396|         if resolved == "EXECUTION" and entered:
 2397|             self._memory.trade_active = True
 2398| 
 2399|         if resolved == "RESOLUTION":
 2400|             self._memory.trade_active = False
 2401| 
 2402|         if resolved == "RANGE" and prev == "SHADOW_PENDING":
 2403|             # Shadow expired — clear pending memory
 2404|             self._memory.pending_displacement_active = False
 2405|             self._memory.pending_sweep_candle_index = -1
 2406|             self._memory.pending_sweep_price = None
 2407| 
 2408|         if resolved == "SHADOW_PENDING" and entered:
 2409|             self._memory.pending_displacement_active = True
 2410|             self._memory.pending_sweep_candle_index = self._memory.candle_index
 2411|             self._memory.pending_sweep_price = (
 2412|                 self._sweep_price_of(self._detect_htf_range_sweep(features), features)
 2413|                 if self._sweep_geometry == "htf_range" else None
 2414|             )

### features.crt_state_resolver:build_htf_id_timeline  (src/features/crt_state_resolver.py:2472-2516)
 2472| def build_htf_id_timeline(
 2473|     n_bars: int,
 2474|     *,
 2475|     candles_per_htf: int = 4,
 2476|     instrument: str = "UNKNOWN",
 2477| ) -> list[str]:
 2478|     """Build per-bar HTF window ids using the engine's HTFBuilder semantics.
 2479| 
 2480|     Byte-equivalent to ``runtime.backtest_v2.HTFBuilder``:
 2481|       - buffer candles until ``candles_per_htf`` is reached
 2482|       - on complete: ``{instrument}-HTF-{idx:06d}`` (1-based idx)
 2483|       - until first complete: id remains ``HTF-INIT``
 2484| 
 2485|     Used to **phase-lock** the resolver's HTF RESET clock to the engine so
 2486|     SWEEP↔RANGE off-diagonal cells are not inflated by warmup/index phase
 2487|     drift (FeaturePipeline drops ~78 warmup bars; internal counters would
 2488|     otherwise restart at 0 on the enriched slice).
 2489| 
 2490|     Args:
 2491|         n_bars: Length of the *raw* OHLCV stream (pre-warmup-drop).
 2492|         candles_per_htf: ``backtest.htf_candles_per_range`` (prod default 4).
 2493|         instrument: Prefix for HTF ids (e.g. ``XAUUSD``).
 2494| 
 2495|     Returns:
 2496|         List of length ``n_bars``; entry *i* is the HTF id *after* pushing
 2497|         candle *i* (0-based), matching ``htf.current_htf_id`` at the end of
 2498|         that bar's backtest iteration.
 2499|     """
 2500|     if n_bars < 0:
 2501|         raise ValueError(f"n_bars must be >= 0, got {n_bars}")
 2502|     if candles_per_htf <= 0:
 2503|         raise ValueError(f"candles_per_htf must be > 0, got {candles_per_htf}")
 2504| 
 2505|     ids: list[str] = []
 2506|     buffer_len = 0
 2507|     htf_idx = 0
 2508|     current_id = "HTF-INIT"
 2509|     for _ in range(n_bars):
 2510|         buffer_len += 1
 2511|         if buffer_len >= candles_per_htf:
 2512|             htf_idx += 1
 2513|             current_id = f"{instrument}-HTF-{htf_idx:06d}"
 2514|             buffer_len = 0
 2515|         ids.append(current_id)
 2516|     return ids
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:CRTStateResolver._push_bar_ohlc  src/features/crt_state_resolver.py:1899  `def _push_bar_ohlc(self, open_: float, high: float, low: float, close: float) -> None:`
- features.crt_state_resolver:CRTStateResolver._sticky_age_expired  src/features/crt_state_resolver.py:2268  `def _sticky_age_expired(self, state: str) -> bool:`  - Return True if the sticky state's age window has been exceeded.
- features.crt_state_resolver:CRTStateResolver._detect_htf_range_sweep  src/features/crt_state_resolver.py:1974  `def _detect_htf_range_sweep(self, raw: Mapping[str, float]) -> int:`  - Engine RangeDetector.detect_sweep geometry.
TRIVIAL (omitted, <= 4 lines): CRTStateResolver.reset_memory, CRTStateResolver._sweep_price_of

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


============================== PACKET A-0153 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0153 (tier A) - root features.crt_state_resolver:CRTStateResolver.resolve_batch
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTStateResolver.resolve_batch -> CRTStateResolver.resolve -> CRTStateResolver._normalize_features -> CRTStateResolver._push_bar_ohlc_from_features -> CRTStateResolver._push_bar_ohlc -> CRTStateResolver.finalize_seed_range -> CRTStateResolver._rebuild_active_range -> CRTStateResolver._classify_l2_map
- Called from: features.crt_state_resolver:CRTStateResolver.resolve_metadata, features.crt_state_resolver:CRTStateResolver.seed_ohlc, scripts.research.build_bar_matrix:build_bar_matrix, scripts.research.crt_range_rebuild_probe:run_resolver_range_timeline, scripts.research.crt_resolver_economic_comparison:drive_resolver_with_memory
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:CRTStateResolver.resolve_batch  (src/features/crt_state_resolver.py:954-972)
  954|     def resolve_batch(
  955|         self,
  956|         feature_vectors: list[Sequence[float] | Mapping[str, float]],
  957|         timestamps: Optional[list[Any]] = None,
  958|         *,
  959|         htf_ids: Optional[list[Optional[str]]] = None,
  960|         force_resets: Optional[list[bool]] = None,
  961|     ) -> list[str]:
  962|         """Resolve CRT states for a batch of bars.
  963| 
  964|         Maintains state memory across the batch (sequential resolution).
  965|         """
  966|         states: list[str] = []
  967|         for i, fv in enumerate(feature_vectors):
  968|             ts = timestamps[i] if timestamps else None
  969|             hid = htf_ids[i] if htf_ids else None
  970|             fr = force_resets[i] if force_resets else False
  971|             states.append(self.resolve(fv, ts, htf_id=hid, force_reset=fr))
  972|         return states

### features.crt_state_resolver:CRTStateResolver.resolve  (src/features/crt_state_resolver.py:679-952)
  679|     def resolve(
  680|         self,
  681|         features: Mapping[str, float] | Sequence[float],
  682|         timestamp: Optional[Any] = None,
  683|         *,
  684|         htf_id: Optional[str] = None,
  685|         force_reset: bool = False,
  686|         reset_reason: Optional[str] = None,
  687|         engine_reset: bool = False,
  688|         engine_state_to: Optional[str] = None,
  689|     ) -> str:
  690|         """Resolve the CRT state for one bar.
  691| 
  692|         Args:
  693|             features: Either a canonical 39-dim feature vector OR a dict of
  694|                       feature_name → value.
  695|             timestamp: Optional bar timestamp (EXPIRED TTL + gap detection).
  696|             htf_id: Optional external HTF window id. When omitted, the resolver
  697|                     advances an internal HTF counter every
  698|                     ``lifecycle.htf_candles_per_range`` bars (engine HTFBuilder).
  699|             force_reset: Unconditional RESET → RANGE (external gap / event replay).
  700|             reset_reason: Optional reason string recorded on force_reset.
  701|             engine_reset: Research-shadow only. When True, treat this bar as an
  702|                 engine ``RESET`` event: force RANGE and rebuild active_range from
  703|                 ``ohlc_buffer[-range_atr_period:]`` unless the reason is a
  704|                 session-gap (backtest gap path does not rebuild range). Use when
  705|                 replaying ``events.jsonl`` so freeze bars match the engine.
  706|             engine_state_to: Research-shadow only. Engine ``STATE_TRANSITION``
  707|                 ``state_to`` on this bar (timestamp-joined). Used to:
  708|                   * promote into EXPANSION when engine does (DISP/SHADOW path)
  709|                   * exit EXPANSION when engine leaves (cuts FP over-hold)
  710| 
  711|         Returns:
  712|             CRT state name (one of the states defined in config).
  713| 
  714|         Raises:
  715|             PredicateValidationError: If features are missing or invalid.
  716|         """
  717|         # CH-resolution-site: clear per-bar provenance FIRST, so a path that
  718|         # somehow fails to set a site reports None (visible) rather than last
  719|         # bar's value (silent, and wrong in exactly the way this instrument
  720|         # exists to detect).
  721|         self._last_funnel_site = None
  722|         self._last_injection_site = None
  723| 
  724|         # Normalize to dict
  725|         feat_dict = self._normalize_features(features)
  726| 
  727|         # B1: append OHLC before lifecycle (engine appends to candle_buffer first,
  728|         # then rebuilds active_range on HTF reset from buffer including this bar).
  729|         if self._sweep_geometry == "htf_range":
  730|             self._push_bar_ohlc_from_features(feat_dict)
  731|             if not self._memory.range_ready and len(self._memory.ohlc_buffer) >= int(
  732|                 self._lifecycle["htf_candles_per_range"]
  733|             ):
  734|                 # Late seed if caller skipped seed_ohlc/finalize_seed_range
  735|                 self.finalize_seed_range()
  736| 
  737|         # Get feature states (vector-bound + whatever non-vector identities the caller supplied)
  738|         feature_states: dict[str, str] = self._classify_l2_map(feat_dict)
  739| 
  740|         if self.record_resolver_evidence:
  741|             # sweep_sig is filled in later by _detect_htf_range_sweep (htf_range
  742|             # mode only); left None here so an absent value is distinguishable
  743|             # from a computed zero.
  744|             self.last_resolver_evidence = {
  745|                 "feature_states": dict(feature_states),
  746|                 "sweep_geometry": self._sweep_geometry,
  747|                 "sweep_sig": None,
  748|                 "range_h_ref": float(self._memory.range_h_ref),
  749|                 "range_l_ref": float(self._memory.range_l_ref),
  750|                 "range_ready": bool(self._memory.range_ready),
  751|             }
  752| 
  753|         # ── Supply contract for `when:`-named features ────────────────
  754|         # `classify()` above already fails closed for every VECTOR-BOUND stateful
  755|         # feature. The non-vector ones (lineage.vector_key: []) arrive only via the
  756|         # pass above, i.e. only if the caller supplied them. There are SIX of them in
  757|         # the encoder's vocabulary -- FM-061 retest_flag, FM-068 rsi_state, FM-069
  758|         # displacement_flag, FM-071 body_commitment, FM-072 atr_magnitude, FM-073
  759|         # momentum_magnitude -- not the three this comment listed until 2026-09-05.
  760|         # Only the first three are named in a `when:` clause on the current variant,
  761|         # so `_required_when_features` covers three; the other three are still
  762|         # classifiable names, which is exactly why the overwrite loop above is
  763|         # sensitive to WHAT THE CALLER PASSED. `features.resolver_supply` is the
  764|         # producer-side contract that makes that supply set declarable and stable --
  765|         # see its module docstring for the 17,563-bar divergence this caused, and do
  766|         # not re-derive the count here; read it from FeatureStateEncoder.
  767|         # Absent, they made
  768|         # _predicates_match return False silently, indistinguishable from
  769|         # "present but did not match": a state simply never fired and the run
  770|         # looked clean. Closing that asymmetry is the point of this check.
  771|         #
  772|         # Tested against the CALLER'S keys, not feature_states: classify_value
  773|         # returns an X_UNMAPPED(...) marker for an out-of-domain value, which is
  774|         # a VALUE failure that should fail the predicate normally -- not a SUPPLY
  775|         # failure. The two must stay distinguishable.
  776|         missing = self._required_when_features - feat_dict.keys() - self._waived_when_features
  777|         if missing:
  778|             raise PredicateValidationError(self._missing_supply_message(missing))
  779| 
  780|         # Update memory candle index
  781|         self._memory.candle_index += 1
  782| 
  783|         # Always advance current HTF id (even if gap/force fires this bar)
  784|         self._advance_htf(htf_id)
  785| 
  786|         # ── Lifecycle: gap / HTF / forced / engine-event RESET ───────────
  787|         # Engine order: gap check → process_candle (which may HTF-reset).
  788|         # HTF reset uses range_htf_id (frozen with active_range), NOT merely
  789|         # "id advanced this bar" — so protected EXPANSION leaves a stale
  790|         # range_htf_id that fires RESET on the first unprotected bar after.
  791|         #
  792|         # engine_reset: optional research replay of events.jsonl RESET bars so
  793|         # range freezes share the engine's candle_buffer[-atr_period:] sequence.
  794|         if engine_reset:
  795|             # B1d: Engine ResetLogic suppresses HTF reset while EXPANSION/RETEST
  796|             # (and active trade). Never force-kill protected narrative from a
  797|             # mis-ordered injection — only non-HTF resets (retrace/gap/extension)
  798|             # may interrupt EXPANSION.
  799|             rsn = (reset_reason or "").lower()
  800|             is_htf = "htf" in rsn
  801|             protect = set(self._lifecycle["htf_protect_states"])
  802|             if self._lifecycle["htf_protect_execution"]:
  803|                 protect.add("EXECUTION")
  804|             if is_htf and self._memory.current_state in protect:
  805|                 engine_reset = False
  806|             else:
  807|                 force_reset = True
  808|                 if reset_reason is None:
  809|                     reset_reason = "engine_reset_event"
  810| 
  811|         did_reset, reason, reset_kind = self._apply_lifecycle_resets(
  812|             timestamp=timestamp,
  813|             force_reset=force_reset,
  814|             reset_reason=reset_reason,
  815|         )
  816|         if did_reset:
  817|             if self._sweep_geometry == "htf_range":
  818|                 # Engine process_candle rebuilds range on should_reset
  819|                 # (HTF / retrace / extension). Session-gap in backtest_v2 only
  820|                 # calls reset_to_range (no rebuild). Forced engine-event replay:
  821|                 # rebuild unless reason looks like a session gap.
  822|                 do_rebuild = False
  823|                 if reset_kind == "htf":
  824|                     do_rebuild = True
  825|                 elif reset_kind == "forced":
  826|                     rsn = (reason or "").lower()
  827|                     do_rebuild = not (
  828|                         "session gap" in rsn or "gap detected" in rsn
  829|                     )
  830|                 # gap kind: no rebuild
  831|                 if do_rebuild:
  832|                     self._rebuild_active_range(
  833|                         self._range_atr_period,
  834|                         htf_id=self._memory.active_htf_id,
  835|                     )
  836|             else:
  837|                 resolved = "RANGE"
  838|                 # Stage 1: this returns from resolve() and NEVER enters the funnel,
  839|                 # so it needs its own site or these bars carry a stale/None one.
  840|                 # `else:` => pipeline_swing only; under htf_range the reset rebuilds
  841|                 # the range and falls through, so 0 here on the active config is
  842|                 # expected, not a broken recorder.
  843|                 self._last_funnel_site = "lifecycle_reset_range"
  844|                 self._last_injection_site = None
  845|                 self._publish_resolution_evidence(
  846|                     funnel_state=resolved, validity_state=resolved, final_state=resolved
  847|                 )
  848|                 self._memory.last_timestamp = timestamp
  849|                 self._counts[resolved] = self._counts.get(resolved, 0) + 1
  850|                 return resolved
  851| 
  852|         # 2026-10-16: the engine's retrace / 1.618 extension reset during EXPANSION, through
  853|         # the SAME rule (config_layer.reset_geometry) ResetLogic.should_reset calls. Applied only
  854|         # where the engine applies it to EXPANSION: no reset fired this bar and the HTF clock has
  855|         # not flipped since the range froze (after a flip ResetLogic returns before these rules,
  856|         # "protect from all"). On a reset the range is rebuilt and the bar falls through to the
  857|         # funnel, as the engine's [DEADLOCK FIX] fall-through does.
  858|         # DISPLACEMENT too (2026-10-16): the engine runs should_reset before every
  859|         # DISPLACEMENT->EXPANSION attempt, and DISPLACEMENT has no HTF protection.
  860|         if (
  861|             not did_reset
  862|             and self._memory.current_state in ("DISPLACEMENT", "EXPANSION")
  863|             and self._setup_reset_applies()
  864|         ):
  865|             hit, why = self._setup_reset_hit(feat_dict)
  866|             if hit:
  867|                 self._force_range_reset(why, kind="setup")
  868|                 if self._sweep_geometry == "htf_range":
  869|                     self._rebuild_active_range(
  870|                         self._range_atr_period, htf_id=self._memory.active_htf_id,
  871|                     )
  872| 
  873|         # Tick pending-displacement TTL (shadow memory)
  874|         self._tick_shadow_ttl()
  875| 
  876|         # Resolve state through predicate evaluation (+ continuous thresholds)
  877|         resolved = self._resolve_from_features(feature_states, timestamp, feat_dict)
  878|         _funnel_state = resolved
  879| 
  880|         # Apply transition validity from memory
  881|         resolved = self._apply_transition_validity(resolved)
  882|         _validity_state = resolved
  883| 
  884|         # B1e/B1g/B1h research: honour engine STATE_TRANSITION for EXP + SHADOW
  885|         # entry/exit. engine_state_to may be "FROM>TO" (B1g) or bare "TO" (legacy).
  886|         if engine_state_to:
  887|             raw_to = str(engine_state_to)
  888|             if ">" in raw_to:
  889|                 eng_from, eng_to = raw_to.split(">", 1)
  890|             else:
  891|                 eng_from, eng_to = "", raw_to
  892|             cur_pre = self._memory.current_state
  893|             # B1h: engine RANGE→SHADOW_PENDING founding bar. Continuous path often
  894|             # takes plain SWEEP (pending/dir not yet aligned); force SHADOW so the
  895|             # next bar's SWEEP>EXPANSION collapse can fire (43/60 engine EXP).
  896|             if eng_to == "SHADOW_PENDING" and cur_pre in (
  897|                 "RANGE", "SWEEP", "SHADOW_PENDING"
  898|             ):
  899|                 resolved = "SHADOW_PENDING"
  900|                 self._last_injection_site = "engine_injection_shadow_pending"
  901|             elif eng_to == "EXPANSION":
  902|                 # Only promote along engine-legal edges.
  903|                 # Engine shadow collapse is logged as SWEEP>EXPANSION while the
  904|                 # resolver (after B1h SHADOW inject) sits in SHADOW_PENDING —
  905|                 # allow that pair (not only cur==SWEEP).
  906|                 if eng_from:
  907|                     if eng_from in ("DISPLACEMENT", "SHADOW_PENDING", "SWEEP") and cur_pre in (
  908|                         "DISPLACEMENT", "SHADOW_PENDING", "SWEEP"
  909|                     ):
  910|                         if eng_from == "SWEEP" and cur_pre in ("SWEEP", "SHADOW_PENDING"):
  911|                             resolved = "EXPANSION"
  912|                             self._last_injection_site = "engine_injection_expansion"
  913|                         elif eng_from in ("DISPLACEMENT", "SHADOW_PENDING"):
  914|                             resolved = "EXPANSION"
  915|                             self._last_injection_site = "engine_injection_expansion"
  916|                 elif cur_pre in ("DISPLACEMENT", "SHADOW_PENDING"):
  917|                     # legacy bare TO: never from SWEEP (B1g FP guard)
  918|                     resolved = "EXPANSION"
  919|                     self._last_injection_site = "engine_injection_expansion"
  920|             elif cur_pre == "EXPANSION" and eng_to in (
  921|                 "RETEST", "EXPIRED", "RANGE", "RESOLUTION", "SWEEP"
  922|             ):
  923|                 if eng_to in ("RESOLUTION", "SWEEP"):
  924|                     resolved = "RANGE"
  925|                 else:
  926|                     resolved = eng_to
  927|                 self._last_injection_site = "engine_injection_expansion_exit"
  928|             # B1h: engine leaves DISPLACEMENT→RANGE (HTF reset) without EXP —
  929|             # if continuous path still produced EXP, leave inject is handled by
  930|             # engine_reset; here honour direct DISP→RANGE / SWEEP→RANGE leaves.
  931|             elif cur_pre in ("DISPLACEMENT", "SWEEP", "SHADOW_PENDING") and eng_to == "RANGE":
  932|                 if eng_from in ("", cur_pre) or eng_from == cur_pre:
  933|                     resolved = "RANGE"
  934|                     self._last_injection_site = "engine_injection_range_leave"
  935| 
  936|         # CH-resolution-site: publish stage-aware provenance BEFORE _update_memory
  937|         # mutates current_state (the sites above are relative to the PRE-update
  938|         # state, so recording after would describe a different bar).
  939|         self._publish_resolution_evidence(
  940|             funnel_state=_funnel_state,
  941|             validity_state=_validity_state,
  942|             final_state=resolved,
  943|         )
  944| 
  945|         # Update memory based on resolved state
  946|         self._update_memory(resolved, feat_dict, timestamp)
  947|         self._memory.last_timestamp = timestamp
  948| 
  949|         # Count
  950|         self._counts[resolved] = self._counts.get(resolved, 0) + 1
  951| 
  952|         return resolved

### features.crt_state_resolver:CRTStateResolver._normalize_features  (src/features/crt_state_resolver.py:1596-1607)
 1596|     def _normalize_features(
 1597|         self, features: Mapping[str, float] | Sequence[float]
 1598|     ) -> dict[str, float]:
 1599|         """Normalize features to a name→value dict."""
 1600|         if isinstance(features, Mapping):
 1601|             return dict(features)
 1602|         # Sequence — assume canonical 39-dim
 1603|         if len(features) != len(CANONICAL_FEATURES):
 1604|             raise PredicateValidationError(
 1605|                 f"Expected {len(CANONICAL_FEATURES)}-dim canonical vector, got {len(features)}"
 1606|             )
 1607|         return dict(zip(CANONICAL_FEATURES, features))

### features.crt_state_resolver:CRTStateResolver._push_bar_ohlc_from_features  (src/features/crt_state_resolver.py:1905-1912)
 1905|     def _push_bar_ohlc_from_features(self, raw: Mapping[str, float]) -> None:
 1906|         o = raw.get("open")
 1907|         h = raw.get("high")
 1908|         l = raw.get("low")
 1909|         c = raw.get("close")
 1910|         if o is None or h is None or l is None or c is None:
 1911|             return
 1912|         self._push_bar_ohlc(float(o), float(h), float(l), float(c))

### features.crt_state_resolver:CRTStateResolver.finalize_seed_range  (src/features/crt_state_resolver.py:652-677)
  652|     def finalize_seed_range(self) -> None:
  653|         """After ``seed_ohlc`` stream, set active_range like engine ``initialise_range``.
  654| 
  655|         Uses the last **completed** HTFBuilder window (``seed_candles``), NOT
  656|         ``buffer[-htf_candles:]`` of the continuous stream (those can include an
  657|         incomplete open window — a pre-B1b seed bug that desynced h_ref/l_ref).
  658|         """
  659|         if self._sweep_geometry != "htf_range":
  660|             return
  661|         window = self._memory.last_completed_seed
  662|         if not window:
  663|             # Fallback: incomplete stream — last cph of continuous buffer
  664|             cph = int(self._lifecycle["htf_candles_per_range"])
  665|             self._rebuild_active_range(
  666|                 cph if cph > 0 else self._range_atr_period,
  667|                 htf_id=self._memory.active_htf_id or "",
  668|             )
  669|             return
  670|         highs = [b[1] for b in window]
  671|         lows = [b[2] for b in window]
  672|         self._memory.range_h_ref = max(highs)
  673|         self._memory.range_l_ref = min(lows)
  674|         self._memory.range_ready = self._memory.range_h_ref > self._memory.range_l_ref
  675|         self._memory.range_htf_id = self._memory.last_completed_seed_htf_id or (
  676|             self._memory.active_htf_id or ""
  677|         )

### features.crt_state_resolver:CRTStateResolver._rebuild_active_range  (src/features/crt_state_resolver.py:1914-1935)
 1914|     def _rebuild_active_range(
 1915|         self, period: int, *, htf_id: Optional[str] = None
 1916|     ) -> None:
 1917|         """Freeze h_ref/l_ref from the last ``period`` OHLC bars (engine detect_htf_range).
 1918| 
 1919|         Also stamps ``range_htf_id`` (engine ``Range.htf_candle_id``) so subsequent
 1920|         HTF advances compare against the freeze, not the pre-rebuild current id.
 1921|         """
 1922|         buf = self._memory.ohlc_buffer
 1923|         if not buf or period < 1:
 1924|             self._memory.range_ready = False
 1925|             return
 1926|         window = buf[-period:] if len(buf) >= period else buf[:]
 1927|         highs = [b[1] for b in window]
 1928|         lows = [b[2] for b in window]
 1929|         self._memory.range_h_ref = max(highs)
 1930|         self._memory.range_l_ref = min(lows)
 1931|         self._memory.range_ready = self._memory.range_h_ref > self._memory.range_l_ref
 1932|         if htf_id is not None:
 1933|             self._memory.range_htf_id = str(htf_id)
 1934|         elif self._memory.active_htf_id:
 1935|             self._memory.range_htf_id = self._memory.active_htf_id

### features.crt_state_resolver:CRTStateResolver._classify_l2_map  (src/features/crt_state_resolver.py:1609-1639)
 1609|     def _classify_l2_map(self, feat_dict: Mapping[str, float]) -> dict[str, str]:
 1610|         """The full L2 feature-state map for one bar.
 1611| 
 1612|         Extracted verbatim from `resolve()` so `resolve()` and `resolve_metadata()` cannot
 1613|         drift apart — the two-step construction here is load-bearing and easy to get wrong:
 1614| 
 1615|         1. `_encoder.classify()` covers only the VECTOR-BOUND stateful identities (13 of the
 1616|            encoder's 19). It fails closed on a missing one.
 1617|         2. The remaining 6 are non-vector (`lineage.vector_key: []` — retest_flag, rsi_state,
 1618|            displacement_flag, body_commitment, atr_magnitude, momentum_magnitude). They exist
 1619|            only if the CALLER supplied them, so they are classified opportunistically from the
 1620|            caller's keys and overlaid. A reader who assumes `classify()` alone returns all 19
 1621|            gets a 13-key map and a predicate that silently never fires.
 1622|         """
 1623|         try:
 1624|             feature_states: dict[str, str] = self._encoder.classify(feat_dict)
 1625|         except KeyError as e:
 1626|             raise PredicateValidationError(
 1627|                 f"Missing required features for state resolution: {e}"
 1628|             ) from e
 1629| 
 1630|         # Also classify non-vector stateful features that the predicates reference
 1631|         non_vector_features = {}
 1632|         for fname in feat_dict:
 1633|             try:
 1634|                 non_vector_features[fname] = self._encoder.classify_value(fname, feat_dict[fname])
 1635|             except KeyError:
 1636|                 pass  # not a stateful feature — skip
 1637| 
 1638|         feature_states.update(non_vector_features)
 1639|         return feature_states
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:CRTStateResolver._missing_supply_message  src/features/crt_state_resolver.py:1576  `def _missing_supply_message(self, missing: set[str]) -> str:`  - Explain WHICH feature is missing, WHY it is required, and WHO emits it.
- features.crt_state_resolver:CRTStateResolver._advance_htf  src/features/crt_state_resolver.py:1190  `def _advance_htf(self, htf_id: Optional[str]) -> str:`  - Advance current HTF id (``active_htf_id``). Returns the new id.
- features.crt_state_resolver:CRTStateResolver._apply_lifecycle_resets  src/features/crt_state_resolver.py:1113  `def _apply_lifecycle_resets(`  - Apply forced / gap / HTF resets. Returns (did_reset, reason, kind).
- features.crt_state_resolver:CRTStateResolver._publish_resolution_evidence  src/features/crt_state_resolver.py:1937  `def _publish_resolution_evidence(`  - Copy this bar's decision provenance into ``last_resolver_evidence``.
- features.crt_state_resolver:CRTStateResolver._setup_reset_applies  src/features/crt_state_resolver.py:1294  `def _setup_reset_applies(self) -> bool:`  - ResetLogic order: after an HTF flip an EXPANSION is protected from every reset.
- features.crt_state_resolver:CRTStateResolver._setup_reset_hit  src/features/crt_state_resolver.py:1300  `def _setup_reset_hit(self, raw: Mapping[str, float]) -> tuple[bool, str]:`  - The engine's retrace / extension rule on this bar's close (reset_geometry).
- features.crt_state_resolver:CRTStateResolver._force_range_reset  src/features/crt_state_resolver.py:1222  `def _force_range_reset(self, reason: str, *, kind: str) -> None:`  - RESET → RANGE, clearing sticky narrative memory (engine reset_to_range).
- features.crt_state_resolver:CRTStateResolver._tick_shadow_ttl  src/features/crt_state_resolver.py:1319  `def _tick_shadow_ttl(self) -> None:`  - Decrement pending-displacement TTL; expire when exhausted.
- features.crt_state_resolver:CRTStateResolver._resolve_from_features  src/features/crt_state_resolver.py:1641  `def _resolve_from_features(`  - Evaluate feature states against CRT state predicates.
- features.crt_state_resolver:CRTStateResolver._apply_transition_validity  src/features/crt_state_resolver.py:2214  `def _apply_transition_validity(self, target: str) -> str:`  - Ensure the resolved state is a valid transition from current memory.
- features.crt_state_resolver:CRTStateResolver._update_memory  src/features/crt_state_resolver.py:2307  `def _update_memory(`  - Update state memory after resolution.
TRIVIAL (omitted, <= 4 lines): CRTStateResolver._push_bar_ohlc

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.classify_value[2]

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


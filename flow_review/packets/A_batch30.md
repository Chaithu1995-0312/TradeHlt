
============================== PACKET A-0166 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0166 (tier A) - root features.feature_monitor:FeatureMonitor.update
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeatureMonitor.update -> FeatureMonitor.summary [i] -> FeatureMonitor.stats -> FeatureMonitor._compute_stats -> FeatureMonitor.reset [i] -> FeatureMonitor.__len__ [i] -> FeatureMonitor.__repr__ [i]
- Called from: features.feature_monitor:FeatureMonitor.detect_drift, features.feature_monitor:FeatureMonitor.detect_drift_severity
KNOWN (already recorded - do NOT re-report these):
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance

CODE (only these functions are under review; STUBS are context only)
### features.feature_monitor:FeatureMonitor.update  (src/features/feature_monitor.py:91-111)
   91|     def update(self, features: Dict[str, float]) -> None:
   92|         """
   93|         Add a canonical feature dict to the rolling window.
   94| 
   95|         Args:
   96|             features: dict with keys retest_depth, body_ratio, disp_strength
   97| 
   98|         EPIC-84 KEPT (here and the matching sites in detect_drift()/
   99|         summary() below): this class is diagnostic drift/distribution
  100|         monitoring only (module docstring) — never a trading decision. A
  101|         missing feature value degrading to 0.0 in the rolling buffer keeps
  102|         the monitor running rather than crashing observability on a
  103|         malformed input.
  104|         """
  105|         row = [
  106|             features.get("retest_depth",  0.0),
  107|             features.get("body_ratio",    0.0),
  108|             features.get("disp_strength", 0.0),
  109|         ]
  110|         self._buffer.append(row)
  111|         self._n_total += 1

### features.feature_monitor:FeatureMonitor.stats  (src/features/feature_monitor.py:231-270)
  231|     def stats(self) -> Dict[str, Any]:
  232|         """
  233|         Return distribution statistics for the current rolling window.
  234| 
  235|         Returns:
  236|             dict with keys: mean, std, min, max (each a list of 3 floats),
  237|             plus n_samples, n_total, n_drift_detected.
  238|             Returns empty dict if fewer than _MIN_SAMPLES_FOR_DRIFT samples.
  239|         """
  240|         n = len(self._buffer)
  241|         if n < _MIN_SAMPLES_FOR_DRIFT:
  242|             return {
  243|                 "n_samples": n,
  244|                 "n_total": self._n_total,
  245|                 "n_drift_detected": self._n_drift_detected,
  246|                 "status": f"insufficient_data (need {_MIN_SAMPLES_FOR_DRIFT})",
  247|             }
  248| 
  249|         k = 3
  250|         buf_list = list(self._buffer)
  251| 
  252|         minimums = [min(row[i] for row in buf_list) for i in range(k)]
  253|         maximums = [max(row[i] for row in buf_list) for i in range(k)]
  254| 
  255|         stats_result = self._compute_stats()
  256|         if stats_result is None:
  257|             return {}
  258|         mean, std = stats_result
  259| 
  260|         return {
  261|             "features":          _CANONICAL,
  262|             "mean":              [round(v, 6) for v in mean],
  263|             "std":               [round(v, 6) for v in std],
  264|             "min":               [round(v, 6) for v in minimums],
  265|             "max":               [round(v, 6) for v in maximums],
  266|             "n_samples":         n,
  267|             "window_size":       self.window_size,
  268|             "n_total":           self._n_total,
  269|             "n_drift_detected":  self._n_drift_detected,
  270|         }

### features.feature_monitor:FeatureMonitor._compute_stats  (src/features/feature_monitor.py:114-138)
  114|     def _compute_stats(self) -> Optional[Tuple[List[float], List[float]]]:
  115|         """
  116|         Compute (mean, std) per feature from the rolling buffer.
  117| 
  118|         Returns None if the buffer has fewer than _MIN_SAMPLES_FOR_DRIFT samples.
  119|         Std of 0.0 is replaced with 1.0 to prevent divide-by-zero.
  120|         """
  121|         n = len(self._buffer)
  122|         if n < _MIN_SAMPLES_FOR_DRIFT:
  123|             return None
  124| 
  125|         k = 3  # number of features
  126|         sums   = [0.0] * k
  127|         sums_sq = [0.0] * k
  128| 
  129|         for row in self._buffer:
  130|             for i in range(k):
  131|                 sums[i]    += row[i]
  132|                 sums_sq[i] += row[i] * row[i]
  133| 
  134|         mean = [sums[i] / n for i in range(k)]
  135|         var  = [max(0.0, sums_sq[i] / n - mean[i] ** 2) for i in range(k)]
  136|         std  = [math.sqrt(v) if v > 0.0 else 1.0 for v in var]
  137| 
  138|         return mean, std

### features.feature_monitor:FeatureMonitor.__repr__  (src/features/feature_monitor.py:288-293)
  288|     def __repr__(self) -> str:
  289|         return (
  290|             f"FeatureMonitor(window_size={self.window_size}, "
  291|             f"n={len(self._buffer)}, "
  292|             f"n_drift={self._n_drift_detected})"
  293|         )
TRIVIAL (omitted, <= 4 lines): FeatureMonitor.summary, FeatureMonitor.reset, FeatureMonitor.__len__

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


============================== PACKET A-0167 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0167 (tier A) - root features.feature_pipeline:__getattr__
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): __getattr__
- Called from: (none in repo - entry point or dead code)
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
### features.feature_pipeline:__getattr__  (src/features/feature_pipeline.py:322-336)
  322| def __getattr__(name: str):
  323|     """PEP 562 lazy module attribute — resolves `SWING_WINDOW` from config on first access.
  324| 
  325|     Deliberately lazy rather than a module-level assignment: resolving at import would create a
  326|     module-execution-time ``features -> config_layer`` edge, which is precisely the cycle risk
  327|     the deferred imports elsewhere in this file guard against (``config_layer.rr.rr_dataset_builder``
  328|     and ``config_layer.crt_engine_v2`` import ``features.*`` in the other direction).
  329| 
  330|     Nine modules do ``from features.feature_pipeline import SWING_WINDOW``; PEP 562 keeps that
  331|     import working while making the value CONFIG-DERIVED rather than an independent literal, so
  332|     importers and the pipeline can no longer disagree.
  333|     """
  334|     if name == "SWING_WINDOW":
  335|         return resolve_swing_window()
  336|     raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:resolve_swing_window  src/features/feature_pipeline.py:250  `def resolve_swing_window(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the swing half-window `k` (PHASE B, 2026-07-19).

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


============================== PACKET A-0169 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0169 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeaturePipeline.compute_canonical_trend_features -> FeaturePipeline.compute_canonical_structure_features [i] -> FeaturePipeline.compute_canonical_temporal_features [i] -> FeaturePipeline.compute_liquidity_distance [i] -> FeaturePipeline.promote_volume_spike [i] -> FeaturePipeline.compute_canonical_session [i] -> FeaturePipeline.compute_smc_features [i] -> ParentCandleBuilder.__init__
- Called from: features.feature_pipeline:FeaturePipeline.run, research.visual_crt.driver:run_arm, runtime.bar_structure_snapshot:BarStructureEmitter.__init__, runtime.parent_crt_feed:ParentCRTFeed.__init__, scripts.analysis.feature_semantic_adjudication_pass_a:_run_pipeline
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
### features.feature_pipeline:FeaturePipeline.compute_canonical_trend_features  (src/features/feature_pipeline.py:1058-1064)
 1058|     def compute_canonical_trend_features(self) -> None:
 1059|         """Compute trend_bias from EMA fast/slow state."""
 1060|         df = self.df
 1061|         df["trend_bias"] = np.where(
 1062|             df["ema_fast"] > df["ema_slow"], 1,
 1063|             np.where(df["ema_fast"] < df["ema_slow"], -1, 0)
 1064|         ).astype(np.float32)

### features.feature_pipeline:FeaturePipeline.compute_canonical_structure_features  (src/features/feature_pipeline.py:1066-1127)
 1066|     def compute_canonical_structure_features(self) -> None:
 1067|         """Compute sweep_detected, displacement_flag, retest_flag, double_sweep."""
 1068|         df = self.df
 1069| 
 1070|         df["sweep_detected"] = (df["liquidity_sweep"] != 0).astype(np.int8)
 1071|         # Trap-first displacement marker: strong candle body vs total wick/range.
 1072|         # Multiplier: config feature_pipeline.displacement_strong_body_mult (Tier 3 —
 1073|         # `displacement_flag` is non-canonical, no FM id).
 1074|         strong_body = df["body_size"] > (
 1075|             df["candle_range"] * self._fp_cfg["displacement_strong_body_mult"]
 1076|         )
 1077|         df["displacement_flag"] = np.where(
 1078|             strong_body & (df["atr"] > 0),
 1079|             1,
 1080|             0,
 1081|         ).astype(np.int8)
 1082| 
 1083|         # Retest: after a sweep, price returns close to fast EMA within ATR-based band.
 1084|         # Rolling window so retests up to N bars after the sweep are captured (was a 1-bar
 1085|         # .shift(1) which forced the counter to 1 always).
 1086|         # Config: feature_pipeline.retest_lookback / retest_atr_band_mult. `retest_flag` is an
 1087|         # internal (non-vector) column registered as FM-061; it reads liquidity_sweep, so under
 1088|         # sweep_semantics == "e01_lifecycle" it is FM-094 and the retest_depth it gates is FM-095.
 1089|         _RETEST_LOOKBACK = self._fp_cfg["retest_lookback"]
 1090|         recent_sweep = (
 1091|             (df["liquidity_sweep"] != 0)
 1092|             .rolling(window=_RETEST_LOOKBACK, min_periods=1)
 1093|             .max()
 1094|             .astype(bool)
 1095|         )
 1096|         near_fast_ema = (df["close"] - df["ema_fast"]).abs() <= (
 1097|             self._fp_cfg["retest_atr_band_mult"] * df["atr"] * df["close"]
 1098|         )
 1099|         df["retest_flag"] = (recent_sweep & near_fast_ema).astype(np.int8)
 1100| 
 1101|         # Double sweep: both sweep directions seen in a short recent window.
 1102|         # Config: feature_pipeline.double_sweep_window (Tier 3 — `double_sweep` is unregistered).
 1103|         # T-7 CLOSED (2026-07-19): the LIVE path (core/feature_store.py ->
 1104|         # causal_structure.causal_structure_at_bar) now resolves the same key through
 1105|         # resolve_double_sweep_window() instead of a signature literal, so batch and live are a
 1106|         # single source. Parity floor: tests/test_fc1a_swing_causal.py.
 1107|         window = self._fp_cfg["double_sweep_window"]
 1108|         if self._fp_cfg["sweep_semantics"] == SWEEP_E01_LIFECYCLE:
 1109|             # FM-092 (MKT-C04 v2): per-side MKT-E01 events, so a two-sided bar counts.
 1110|             up_events = df["_e01_sweep_upper"] == 1
 1111|             down_events = df["_e01_sweep_lower"] == 1
 1112|         else:
 1113|             up_events = df["liquidity_sweep"] > 0
 1114|             down_events = df["liquidity_sweep"] < 0
 1115|         seen_up = (
 1116|             up_events
 1117|             .rolling(window=window, min_periods=1)
 1118|             .max()
 1119|             .astype(bool)
 1120|         )
 1121|         seen_down = (
 1122|             down_events
 1123|             .rolling(window=window, min_periods=1)
 1124|             .max()
 1125|             .astype(bool)
 1126|         )
 1127|         df["double_sweep"] = (seen_up & seen_down).astype(np.int8)

### features.feature_pipeline:FeaturePipeline.compute_canonical_temporal_features  (src/features/feature_pipeline.py:1129-1182)
 1129|     def compute_canonical_temporal_features(self) -> None:
 1130|         """Compute candles_since_sweep, retest_depth, disp_strength."""
 1131|         df = self.df
 1132| 
 1133|         # np.nan fallbacks — finalize() drops these rows; 0.0 would silently
 1134|         # inject invalid samples during the ATR warmup period.
 1135|         df["disp_strength"] = np.where(
 1136|             (df["atr"] > 0) & (df["close"] > 0),
 1137|             df["body_size"] / (df["atr"] * df["close"]),
 1138|             np.nan,
 1139|         ).astype(np.float32)
 1140|         # TUNABLE STRUCTURAL — these bounds ARE part of FM-020's registered formula
 1141|         # ("clip(body_size / (atr * close), 0.0, 3.0)"); changing them redefines the identity.
 1142|         df["disp_strength"] = df["disp_strength"].clip(
 1143|             lower=self._fp_cfg["disp_strength_clip_low"],
 1144|             upper=self._fp_cfg["disp_strength_clip_high"],
 1145|         ).astype(np.float32)
 1146| 
 1147|         # retest_depth is only defined when retest_flag == 1; on every other bar
 1148|         # the feature is semantically "no retest", which we encode as 0.0 (NOT NaN).
 1149|         # NaN would propagate into finalize()'s dropna(subset=CANONICAL_FEATURES)
 1150|         # and silently delete ~52% of bars — breaking the timestamp → row-index map
 1151|         # the backtest loop uses (see backtest_v2.py:1500-1530). ATR-warmup rows are
 1152|         # still cleanly dropped via the NaN fallbacks in disp_strength / ema_spread
 1153|         # / momentum_score, so no invalid warm-up samples leak through.
 1154|         df["retest_depth"] = np.where(
 1155|             (df["retest_flag"] == 1) & (df["atr"] > 0) & (df["close"] > 0),
 1156|             (df["close"] - df["ema_fast"]).abs() / (df["atr"] * df["close"]),
 1157|             0.0,
 1158|         ).astype(np.float32)
 1159|         # TUNABLE STRUCTURAL — bounds are part of FM-021's registered formula.
 1160|         df["retest_depth"] = df["retest_depth"].clip(
 1161|             lower=self._fp_cfg["retest_depth_clip_low"],
 1162|             upper=self._fp_cfg["retest_depth_clip_high"],
 1163|         ).astype(np.float32)
 1164| 
 1165|         # Count bars since the last liquidity sweep (the event that SET UP the
 1166|         # retest), not since the retest_flag itself.  Previously this used
 1167|         # retest_flag.cumsum(), which made cumcount()=0 at every retest candle
 1168|         # (the retest_flag candle IS the first candle of its group) — giving
 1169|         # zero variance in training data.  Grouping by sweep events instead
 1170|         # yields N=2–5 at a typical retest candle, producing a meaningful signal.
 1171|         # Guard: `liquidity_sweep` may be absent in minimal test DataFrames or
 1172|         # partial pipeline runs; fall back to retest_flag grouping in that case.
 1173|         if "liquidity_sweep" in df.columns:
 1174|             sweep_groups = (df["liquidity_sweep"] != 0).astype(int).cumsum()
 1175|         else:
 1176|             sweep_groups = df["retest_flag"].eq(1).cumsum()
 1177|         bars_since_sweep = df.groupby(sweep_groups).cumcount()
 1178|         df["candles_since_sweep"] = np.where(
 1179|             sweep_groups > 0,
 1180|             bars_since_sweep,
 1181|             0,
 1182|         ).astype(np.int16)

### features.feature_pipeline:FeaturePipeline.compute_liquidity_distance  (src/features/feature_pipeline.py:1184-1241)
 1184|     def compute_liquidity_distance(self) -> None:
 1185|         """
 1186|         Compute ATR-normalised distance to nearest liquidity level.
 1187| 
 1188|         No lookahead: all reference levels use .shift(1) so they reflect
 1189|         the state BEFORE the current bar opens.
 1190| 
 1191|         Populates:
 1192|           liquidity_distance       — abs(close - nearest_level) / (atr * close);
 1193|                                      NaN when atr=0 or no level available
 1194|           liquidity_pressure_score — exp(-0.5 * liquidity_distance), clipped [0, 1];
 1195|                                      higher = price is closer to a sweep zone
 1196| 
 1197|         Live safety note (FC1-A):
 1198|           Production last_swing_*_price are causal-delayed (available_at=t+k).
 1199|           This method shifts them again by 1 so refs are pre-open state. Live
 1200|           FeatureStore re-derives the same causal structure from OHLCV history.
 1201|         """
 1202|         df = self.df
 1203| 
 1204|         # Reference levels (all trailing — no lookahead)
 1205|         ref_high = df["last_swing_high_price"].shift(1)
 1206|         ref_low  = df["last_swing_low_price"].shift(1)
 1207| 
 1208|         # Last BOS level: carry forward the price level at which BOS occurred.
 1209|         bos_level = pd.Series(np.nan, index=df.index)
 1210|         bos_bullish = df["break_of_structure"] == 1
 1211|         bos_bearish = df["break_of_structure"] == -1
 1212|         bos_level.loc[bos_bullish] = ref_high.loc[bos_bullish]
 1213|         bos_level.loc[bos_bearish] = ref_low.loc[bos_bearish]
 1214|         bos_level = bos_level.ffill()
 1215| 
 1216|         # ATR in absolute price units (atr column is close-relative; multiply back).
 1217|         # Guard: atr_safe is NaN when atr is 0 or NaN — produces NaN distance.
 1218|         atr_abs  = df["atr"] * df["close"]
 1219|         atr_safe = atr_abs.where(atr_abs > 0, np.nan)
 1220| 
 1221|         # Candidate distances (non-negative, ATR-normalised)
 1222|         dist_high = (df["close"] - ref_high).abs() / atr_safe
 1223|         dist_low  = (df["close"] - ref_low).abs()  / atr_safe
 1224|         dist_bos  = (df["close"] - bos_level).abs() / atr_safe
 1225| 
 1226|         # Nearest of the three candidates
 1227|         nearest = pd.concat([dist_high, dist_low, dist_bos], axis=1).min(axis=1)
 1228|         df["liquidity_distance"] = nearest.clip(lower=0.0).astype(np.float32)
 1229| 
 1230|         # Pressure score: exp(decay × distance) → high score when price near liquidity.
 1231|         # TUNABLE STRUCTURAL — the decay coefficient and the NaN sentinel are both written into
 1232|         # FM-026's registered formula ("clip(exp(-0.5 * liquidity_distance), 0.0, 1.0); nan
 1233|         # distance -> treated as 10.0"); changing either redefines the identity.
 1234|         df["liquidity_pressure_score"] = (
 1235|             np.exp(
 1236|                 self._fp_cfg["liquidity_decay_coeff"]
 1237|                 * df["liquidity_distance"].fillna(self._fp_cfg["liquidity_nan_sentinel"])
 1238|             )
 1239|         ).clip(0.0, 1.0).astype(np.float32)
 1240| 
 1241|         self.df = df

### features.feature_pipeline:FeaturePipeline.promote_volume_spike  (src/features/feature_pipeline.py:1243-1275)
 1243|     def promote_volume_spike(self) -> None:
 1244|         """
 1245|         Replace fixed-threshold volume_spike with adaptive 75th-percentile threshold.
 1246| 
 1247|         Rationale: fixed 1.5× threshold is not forex-safe across instruments with
 1248|         different volume characteristics. Adaptive percentile adjusts to the
 1249|         instrument's own distribution.
 1250| 
 1251|         Overwrites the 'volume_spike' column (computed earlier in
 1252|         compute_volume_features() with a fixed threshold).
 1253| 
 1254|         Falls back to fixed 1.5× threshold when rolling window has < 20 samples.
 1255|         No lookahead: rolling window uses trailing only (no center=True).
 1256|         """
 1257|         df = self.df
 1258| 
 1259|         # Tier 3 BEHAVIORAL — `volume_spike` has no FM id. Note _FIXED_FALLBACK reads the SAME
 1260|         # config key as the seed threshold in compute_volume_features(); one concept, one key.
 1261|         _ADAPTIVE_WINDOW     = self._fp_cfg["volume_spike_adaptive_window"]
 1262|         _FIXED_FALLBACK      = self._fp_cfg["volume_spike_fixed_fallback"]
 1263|         _MIN_SAMPLES         = self._fp_cfg["volume_spike_min_samples"]
 1264|         _PERCENTILE          = self._fp_cfg["volume_spike_percentile"]
 1265| 
 1266|         vol_ratio = df["volume_ratio"]
 1267|         rolling_thresh = vol_ratio.rolling(
 1268|             window=_ADAPTIVE_WINDOW, min_periods=_MIN_SAMPLES
 1269|         ).quantile(_PERCENTILE / 100.0)
 1270| 
 1271|         # Where rolling threshold is available use adaptive; else use fixed fallback
 1272|         threshold = rolling_thresh.where(rolling_thresh.notna(), _FIXED_FALLBACK)
 1273|         df["volume_spike"] = (vol_ratio > threshold).astype(np.int8)
 1274| 
 1275|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_smc_features  (src/features/feature_pipeline.py:1282-1432)
 1282|     def compute_smc_features(self) -> None:
 1283|         """CH-htfcrt-parent-candle-smc-v1 (2026-08-15): the 9 SMC (smart-money-concepts)
 1284|         primitives — order_block_distance, fvg_distance, breaker_distance,
 1285|         mitigation_block_distance, pdh_distance, pdl_distance, eqh_distance, eql_distance,
 1286|         change_of_character.
 1287| 
 1288|         UNLIKE every other `compute_*` method in this class, this is NOT vectorized: the
 1289|         underlying `features.smc.*` functions are pure, window-based `Candle` scanners
 1290|         (deliberately isolated from pandas/config, per `research.weekly_sweep`'s reimplement-
 1291|         rather-than-couple precedent — see `features/smc/_geometry.py`'s LAYERING note). This
 1292|         method runs ONE Python loop building a trailing `Candle` window (bounded by
 1293|         `smc_max_window`, oldest candles dropped) plus a parallel D1 `ParentCandleBuilder` for
 1294|         PDH/PDL, calling the already-unit-tested `features.smc` functions at each closed bar.
 1295|         Known cost: O(n * smc_max_window * swing_window) — a one-time feature-build cost, not
 1296|         a per-backtest cost (pipeline output is typically cached). A vectorized reimplementation
 1297|         is a legitimate future optimization but was deliberately NOT attempted here: reusing the
 1298|         already-adversarially-tested pure functions verbatim is safer than a second, unverified
 1299|         vectorized reimplementation of the same OB/FVG/breaker/mitigation geometry.
 1300| 
 1301|         `change_of_character` is the one exception — it is a pure per-row algebraic combination
 1302|         of the ALREADY-COMPUTED `break_of_structure`/`trend_bias` columns (see
 1303|         `features.smc.choch`'s module doc on why this does not reopen the ontology's BOS/CHoCH
 1304|         detection-state-machine exclusion) and is vectorized normally alongside the loop.
 1305| 
 1306|         No lookahead: the Candle window and D1 builder are built incrementally in chronological
 1307|         row order, so row i only ever sees candles/D1-closes from rows < i (`ParentCandleBuilder`
 1308|         additionally never exposes an in-progress D1 period — see its own no-lookahead tests).
 1309|         """
 1310|         from config_layer.crt_engine_v2 import Candle
 1311|         from features.parent_candle import ParentCandleBuilder
 1312|         from features.smc.breaker import breaker_distance, breaker_present
 1313|         from features.smc.choch import change_of_character
 1314|         from features.smc.fvg import fvg_distance, fvg_present
 1315|         from features.smc.levels import eqh_eql_distance, eqh_eql_present, pdh_pdl_distance
 1316|         from features.smc.mitigation import mitigation_block_distance, mitigation_block_present
 1317|         from features.smc.order_block import (
 1318|             _find_break_events, order_block_distance, order_block_present,
 1319|         )
 1320|         from features.smc.rejection import (
 1321|             rejection_bear_distance, rejection_bear_present,
 1322|             rejection_bull_distance, rejection_bull_present,
 1323|         )
 1324| 
 1325|         df = self.df
 1326|         n = len(df)
 1327|         k = resolve_swing_window(self._fp_cfg)
 1328|         max_window = int(self._fp_cfg["smc_max_window"])
 1329| 
 1330|         opens = df["open"].to_numpy()
 1331|         highs = df["high"].to_numpy()
 1332|         lows = df["low"].to_numpy()
 1333|         closes = df["close"].to_numpy()
 1334|         # atr column is close-relative (normalization_basis governs this elsewhere); the SMC
 1335|         # primitives need ABSOLUTE (price-unit) ATR, same F-072/FM-074 atr_absolute pattern
 1336|         # `compute_liquidity_distance` already uses just above.
 1337|         atr_abs = (df["atr"] * df["close"]).to_numpy()
 1338|         timestamps = df["timestamp"].to_numpy()
 1339| 
 1340|         ob_d = np.zeros(n, dtype=np.float32)
 1341|         fvg_d = np.zeros(n, dtype=np.float32)
 1342|         brk_d = np.zeros(n, dtype=np.float32)
 1343|         mit_d = np.zeros(n, dtype=np.float32)
 1344|         pdh_d = np.zeros(n, dtype=np.float32)
 1345|         pdl_d = np.zeros(n, dtype=np.float32)
 1346|         eqh_d = np.zeros(n, dtype=np.float32)
 1347|         eql_d = np.zeros(n, dtype=np.float32)
 1348|         # Schema v7.0 (CH-feature-semantic-fixes-v7): the *_distance slots emit 0.0 both at a zone
 1349|         # edge and when NO zone exists; these flags say which (1 = an active zone/cluster exists).
 1350|         # Decided by the SAME finder the distance measures to, so present==0 => distance==0.
 1351|         ob_p = np.zeros(n, dtype=np.float32)
 1352|         fvg_p = np.zeros(n, dtype=np.float32)
 1353|         brk_p = np.zeros(n, dtype=np.float32)
 1354|         mit_p = np.zeros(n, dtype=np.float32)
 1355|         eqh_p = np.zeros(n, dtype=np.float32)
 1356|         eql_p = np.zeros(n, dtype=np.float32)
 1357|         # Schema v9.0 rejection block (FM-124..127). Zeros, not NaN: finalize() drops a
 1358|         # canonical column that is NaN, and a missing block is a real zero.
 1359|         rej_bull_p = np.zeros(n, dtype=np.float32)
 1360|         rej_bear_p = np.zeros(n, dtype=np.float32)
 1361|         rej_bull_d = np.zeros(n, dtype=np.float32)
 1362|         rej_bear_d = np.zeros(n, dtype=np.float32)
 1363| 
 1364|         window: list = []
 1365|         d1_builder = ParentCandleBuilder("D1", keep=2, calendar=self.calendar)
 1366| 
 1367|         for i in range(n):
 1368|             ts = pd.Timestamp(timestamps[i]).to_pydatetime()
 1369|             c = Candle(
 1370|                 timestamp=ts, open=float(opens[i]), high=float(highs[i]), low=float(lows[i]),
 1371|                 close=float(closes[i]), volume=0.0, index=i,
 1372|             )
 1373|             window.append(c)
 1374|             if len(window) > max_window:
 1375|                 window = window[-max_window:]
 1376|             d1_builder.push(c)
 1377| 
 1378|             atr_i = float(atr_abs[i]) if not np.isnan(atr_abs[i]) else 0.0
 1379| 
 1380|             # One break-event scan per bar shared by OB / breaker / mitigation (pure, so passing it
 1381|             # back is identical to recomputing it -- pinned by tests/test_smc_break_event_memo.py).
 1382|             ev = _find_break_events(window, k)
 1383|             ob_d[i] = order_block_distance(window, k, atr_i, ev)
 1384|             fvg_d[i] = fvg_distance(window, atr_i)
 1385|             brk_d[i] = breaker_distance(window, k, atr_i, ev)
 1386|             mit_d[i] = mitigation_block_distance(window, k, atr_i, ev)
 1387|             ob_p[i] = order_block_present(window, k, ev)
 1388|             fvg_p[i] = fvg_present(window)
 1389|             brk_p[i] = breaker_present(window, k, ev)
 1390|             mit_p[i] = mitigation_block_present(window, k, ev)
 1391|             pdh, pdl = pdh_pdl_distance(float(closes[i]), d1_builder.parent_history, atr_i)
 1392|             pdh_d[i] = pdh
 1393|             pdl_d[i] = pdl
 1394|             eqh, eql = eqh_eql_distance(window, k, atr_i)
 1395|             eqh_d[i] = eqh
 1396|             eql_d[i] = eql
 1397|             eqh_p[i], eql_p[i] = eqh_eql_present(window, k, atr_i)
 1398|             rej_bull_p[i] = rejection_bull_present(window, k)
 1399|             rej_bear_p[i] = rejection_bear_present(window, k)
 1400|             rej_bull_d[i] = rejection_bull_distance(window, k, atr_i)
 1401|             rej_bear_d[i] = rejection_bear_distance(window, k, atr_i)
 1402| 
 1403|         # One defragmenting copy (values unchanged): by here the frame has had >100 single-column
 1404|         # inserts, and pandas warns on every further one (the 15 SMC columns below).
 1405|         df = df.copy()
 1406|         df["order_block_distance"] = ob_d
 1407|         df["fvg_distance"] = fvg_d
 1408|         df["breaker_distance"] = brk_d
 1409|         df["mitigation_block_distance"] = mit_d
 1410|         df["pdh_distance"] = pdh_d
 1411|         df["pdl_distance"] = pdl_d
 1412|         df["eqh_distance"] = eqh_d
 1413|         df["eql_distance"] = eql_d
 1414|         df["order_block_present"] = ob_p
 1415|         df["fvg_present"] = fvg_p
 1416|         df["breaker_present"] = brk_p
 1417|         df["mitigation_block_present"] = mit_p
 1418|         df["eqh_present"] = eqh_p
 1419|         df["eql_present"] = eql_p
 1420|         df["rejection_bull_present"] = rej_bull_p
 1421|         df["rejection_bear_present"] = rej_bear_p
 1422|         df["rejection_bull_distance"] = rej_bull_d
 1423|         df["rejection_bear_distance"] = rej_bear_d
 1424| 
 1425|         # change_of_character: vectorized, pure algebra over already-computed columns.
 1426|         df["change_of_character"] = [
 1427|             change_of_character(float(b), float(t))
 1428|             for b, t in zip(df["break_of_structure"].to_numpy(), df["trend_bias"].to_numpy())
 1429|         ]
 1430|         df["change_of_character"] = df["change_of_character"].astype(np.float32)
 1431| 
 1432|         self.df = df

### features.parent_candle:ParentCandleBuilder.__init__  (src/features/parent_candle.py:70-82)
   70|     def __init__(self, rule: str, keep: int = 1, calendar=None):
   71|         if rule not in SUPPORTED_RULES:
   72|             raise ValueError(f"ParentCandleBuilder: unsupported rule '{rule}' (expected one of {SUPPORTED_RULES})")
   73|         self.rule = rule
   74|         # CH-corpus-clock-contract-v1: candles arrive on canonical UTC; `calendar` (a
   75|         # features.market_calendar.CalendarSpec) defines where the market day starts. None =
   76|         # bucket the timestamps as given (UTC / constructed data).
   77|         self.calendar = calendar
   78|         self._keep = max(1, int(keep))
   79|         self._buffer: list = []
   80|         self._cur_key = None
   81|         self._history: deque = deque(maxlen=self._keep)
   82|         self._period_idx = 0
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:resolve_swing_window  src/features/feature_pipeline.py:250  `def resolve_swing_window(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the swing half-window `k` (PHASE B, 2026-07-19).
- features.smc.order_block:_find_break_events  src/features/smc/order_block.py:40  `def _find_break_events(bars: "Sequence[Candle]", k: int) -> list[tuple[int, bool]]:`  - All (position, bullish) structural-break events in `bars`, oldest-first. A break at
- features.smc.order_block:order_block_distance  src/features/smc/order_block.py:101  `def order_block_distance(`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.fvg:fvg_distance  src/features/smc/fvg.py:66  `def fvg_distance(window: "Sequence[Candle]", atr: float) -> float:`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.breaker:breaker_distance  src/features/smc/breaker.py:83  `def breaker_distance(`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.mitigation:mitigation_block_distance  src/features/smc/mitigation.py:76  `def mitigation_block_distance(`  - Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
- features.smc.order_block:order_block_present  src/features/smc/order_block.py:91  `def order_block_present(`  - FM-097 (schema v7.0): 1.0 if an active (unmitigated) order block exists as of `window[-1]`,
- features.smc.fvg:fvg_present  src/features/smc/fvg.py:60  `def fvg_present(window: "Sequence[Candle]") -> float:`  - FM-098 (schema v7.0): 1.0 if an unfilled FVG exists as of `window[-1]`, else 0.0
- features.smc.breaker:breaker_present  src/features/smc/breaker.py:74  `def breaker_present(`  - FM-099 (schema v7.0): 1.0 if an un-retested breaker exists as of `window[-1]`, else 0.0
- features.smc.mitigation:mitigation_block_present  src/features/smc/mitigation.py:67  `def mitigation_block_present(`  - FM-100 (schema v7.0): 1.0 if a live mitigation block exists as of `window[-1]`, else 0.0
- features.smc.levels:pdh_pdl_distance  src/features/smc/levels.py:26  `def pdh_pdl_distance(close: float, d1_parent_history: "Sequence[Candle]", atr: float) -> tuple[float, float]:`  - (pdh_distance, pdl_distance) — signed, ATR-normalized, tanh-bounded distances from
- features.smc.levels:eqh_eql_distance  src/features/smc/levels.py:77  `def eqh_eql_distance(`  - (eqh_distance, eql_distance) — signed, ATR-normalized, tanh-bounded distances from
TRIVIAL (omitted, <= 4 lines): FeaturePipeline.compute_canonical_session

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.push[6], config_layer.crt_engine_v2.Candle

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


============================== PACKET A-0170 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0170 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeaturePipeline.run -> FeaturePipeline.compute_price_features -> FeaturePipeline.compute_volume_features -> FeaturePipeline.compute_indicators -> FeaturePipeline.compute_trend_features -> FeaturePipeline.compute_volatility_regime -> FeaturePipeline.compute_context -> set_series_config
- Called from: scripts.analysis.feature_pipeline_fc05_closure:vol_regime_adjudication, scripts.analysis.feature_semantic_adjudication_pass_a:_run_pipeline, scripts.analysis.fm021_retest_depth_certification:run_battery, scripts.analysis.hour_of_day_certification:run_battery, scripts.analysis.session_certification:pipeline_session_from_timestamps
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
### features.feature_pipeline:FeaturePipeline.run  (src/features/feature_pipeline.py:1559-1628)
 1559|     def run(self) -> tuple:
 1560|         """
 1561|         Execute the full pipeline in canonical feature order.
 1562| 
 1563|         Returns
 1564|         -------
 1565|         df : pd.DataFrame
 1566|             Enriched, NaN-free DataFrame with all len(CANONICAL_FEATURES) canonical features
 1567|             (79 under schema v9.0).
 1568|         vectors : np.ndarray, shape (N, len(CANONICAL_FEATURES)), dtype float32
 1569|             Feature matrix in canonical CANONICAL_FEATURES order.
 1570|         """
 1571|         # Base computations (OHLCV + indicators)
 1572|         self.compute_price_features()
 1573|         self.compute_volume_features()
 1574|         self.compute_indicators()
 1575|         self.compute_trend_features()
 1576|         self.compute_volatility_regime()
 1577|         self.compute_context()
 1578|         self.compute_structure_liquidity()
 1579|         self.compute_normalization()
 1580| 
 1581|         # Canonical feature computation (MUST run after base)
 1582|         self.compute_canonical_price_features()
 1583|         self.compute_canonical_volatility_features()
 1584|         self.compute_canonical_ema_features()
 1585|         self.compute_canonical_trend_features()
 1586|         self.compute_canonical_structure_features()
 1587|         self.compute_canonical_temporal_features()
 1588|         self.compute_liquidity_distance()     # v3.0: index 35 + 36 (after structure)
 1589|         self.promote_volume_spike()           # v3.0: index 37 (adaptive percentile)
 1590|         self.compute_canonical_session()
 1591|         self.compute_smc_features()           # v5.0: indices 39-47 (9 SMC primitives)
 1592|         self.compute_candle_patterns()        # v8.0 slots 54-70; v9.0 morning_star at 71
 1593| 
 1594|         # Finalize and build vectors
 1595|         df = self.finalize()
 1596|         self.log_critical_feature_health()
 1597|         vectors = self.build_feature_vector()
 1598| 
 1599|         # ── FeatureMonitor: update rolling window, log drift summary ─────────
 1600|         # Monitor tracks the 3 primary CRT features (retest_depth, body_ratio,
 1601|         # disp_strength) that are most predictive of distribution shift.
 1602|         _drift_cols = {"retest_depth", "body_ratio", "disp_strength"}
 1603|         _available  = _drift_cols.intersection(df.columns)
 1604|         if _available == _drift_cols:
 1605|             n_drift = 0
 1606|             for _, row in df[list(_drift_cols)].iterrows():
 1607|                 feat = row.to_dict()
 1608|                 self.monitor.update(feat)
 1609|                 if self.monitor.detect_drift(feat):
 1610|                     n_drift += 1
 1611|             if n_drift > 0:
 1612|                 logger.warning(
 1613|                     "FeatureMonitor: %d/%d rows flagged as drift in this batch "
 1614|                     "(Z > %.1f on retest_depth/body_ratio/disp_strength).",
 1615|                     n_drift, len(df), 2.5,
 1616|                 )
 1617|             else:
 1618|                 logger.info(
 1619|                     "FeatureMonitor: batch clean — 0/%d rows flagged for drift.", len(df)
 1620|                 )
 1621|             logger.debug("FeatureMonitor stats: %s", self.monitor.summary())
 1622|         else:
 1623|             logger.warning(
 1624|                 "FeatureMonitor: skipped — missing columns %s.",
 1625|                 _drift_cols - _available,
 1626|             )
 1627| 
 1628|         return df, vectors

### features.feature_pipeline:FeaturePipeline.compute_price_features  (src/features/feature_pipeline.py:511-526)
  511|     def compute_price_features(self) -> None:
  512|         df = self.df
  513| 
  514|         df["prev_close"] = df["close"].shift(1)
  515|         df["delta_close"] = df["close"] - df["prev_close"]
  516| 
  517|         df["candle_body"] = df["close"] - df["open"]
  518|         df["upper_wick"] = df["high"] - np.maximum(df["open"], df["close"])
  519|         df["lower_wick"] = np.minimum(df["open"], df["close"]) - df["low"]
  520| 
  521|         df["direction"] = np.where(
  522|             df["close"] > df["open"], 1,
  523|             np.where(df["close"] < df["open"], -1, 0)
  524|         ).astype(np.int8)
  525| 
  526|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_volume_features  (src/features/feature_pipeline.py:536-578)
  536|     def compute_volume_features(self) -> None:
  537|         df = self.df
  538| 
  539|         raw_vol = pd.to_numeric(df["volume"], errors="coerce")
  540|         # Detect FX "dead volume": all zeros or all NaN after numeric coercion
  541|         vol_is_dead = bool(raw_vol.fillna(0.0).max() == 0)
  542| 
  543|         # Always emit explicit proxy identity (formula: high - low).
  544|         proxy = df["high"] - df["low"]
  545|         df["volume_range_proxy"] = proxy.astype(np.float64)
  546| 
  547|         if vol_is_dead:
  548|             logger.info(
  549|                 "compute_volume_features: volume column is all-zero/NaN — "
  550|                 "preserving source volume identity; emitting volume_range_proxy "
  551|                 "(high-low) as FEAT-VOLUME_RANGE_PROXY (no same-name substitution)."
  552|             )
  553| 
  554|         # volume_ratio / volume_spike bind to SOURCE volume only (FEAT-VOLUME family).
  555|         # Window: config feature_pipeline.volume_ma_window (Tier 3 BEHAVIORAL).
  556|         _vol_win = self._fp_cfg["volume_ma_window"]
  557|         df["volume_ma20"] = raw_vol.rolling(_vol_win).mean()
  558|         df["volume_ratio"] = np.where(
  559|             df["volume_ma20"] > 0,
  560|             raw_vol / df["volume_ma20"],
  561|             1.0,
  562|         )
  563|         # Proxy-derived ratio available only under an explicit name (not volume_ratio).
  564|         proxy_ma20 = proxy.rolling(_vol_win).mean()
  565|         df["volume_range_proxy_ratio"] = np.where(
  566|             proxy_ma20 > 0,
  567|             proxy / proxy_ma20,
  568|             1.0,
  569|         )
  570| 
  571|         # Fixed-threshold seed; promote_volume_spike() later overwrites this with the adaptive
  572|         # percentile version. SAME constant as that method's fallback -> ONE config key
  573|         # (feature_pipeline.volume_spike_fixed_fallback), deliberately not two.
  574|         df["volume_spike"] = (
  575|             df["volume_ratio"] > self._fp_cfg["volume_spike_fixed_fallback"]
  576|         ).astype(np.int8)
  577| 
  578|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_indicators  (src/features/feature_pipeline.py:583-656)
  583|     def compute_indicators(self) -> None:
  584|         df = self.df
  585|         _cfg = self._fp_cfg
  586|         _rsi_p, _atr_p = _cfg["rsi_period"], _cfg["atr_period"]
  587|         _ma_periods = _cfg["ma_periods"]
  588|         _bb_p, _bb_std_mult = _cfg["bb_period"], _cfg["bb_std"]
  589|         _macd_fast, _macd_slow, _macd_sig = _cfg["macd_fast"], _cfg["macd_slow"], _cfg["macd_signal"]
  590| 
  591|         # ── Moving Averages ───────────────────────────────────────────
  592|         # ma_200 is NOT a canonical feature and is currently consumed by nothing.
  593|         # RESTORED 2026-07-19 by explicit decision after a brief removal: kept
  594|         # available for future features and to keep the survivorship-budget rationale
  595|         # below coherent. NOTE it does NOT affect warmup drop -- finalize() drops on
  596|         # CANONICAL_FEATURES only, and ma_200 is not one, so its 199-row NaN tail has
  597|         # never contributed to the drop count (measured canonical warmup: 78 rows,
  598|         # identical with or without it).
  599|         df["ma_20"] = df["close"].rolling(_ma_periods[0]).mean()
  600|         df["ma_50"] = df["close"].rolling(_ma_periods[1]).mean()
  601|         df["ma_200"] = df["close"].rolling(_ma_periods[2]).mean()
  602| 
  603|         # ── RSI ───────────────────────────────────────────────────────
  604|         # RS = avg_gain / avg_loss, RSI = 100 − 100/(1+RS).
  605|         # NOTE (B0/B1 identity clarification 2026-07-12): avg_gain/avg_loss are SIMPLE rolling means
  606|         # (rolling(period).mean()) — this is SMA-smoothed RSI, NOT Wilder's recursive EWMA smoothing.
  607|         # The RS *ratio form* matches Wilder; the *averaging* does not. Authoritative identity:
  608|         # configs/formulas/market_ontology.yaml rolling_indicators.rsi_14 (FM-042, smoothing_method=SMA).
  609|         # Do NOT silently switch to Wilder EWMA — it changes trained-artifact inputs and gate thresholds.
  610|         # Period is config-driven (feature_pipeline.rsi_period, CLAUDE.md Section 6.5 exception
  611|         # 2026-07-18) — the overbought/oversold THRESHOLDS below (70/30) are NOT in that exception's
  612|         # scope and remain hardcoded.
  613|         # Correct range is strictly [0, 100]; clip guards the 1e-9 denominator edge.
  614|         # Prior bug: formula 100*(gain−loss)/(gain+loss) produced [−100, 100] with
  615|         # mean≈0 and std≈52 — confirmed in gaussian_v5_tradenet scaler statistics.
  616|         delta = df["close"].diff()
  617|         gain = delta.clip(lower=0).rolling(_rsi_p).mean()
  618|         loss = (-delta.clip(upper=0)).rolling(_rsi_p).mean()
  619|         rs = gain / (loss + 1e-9)
  620|         df["rsi_14"] = (100.0 - (100.0 / (1.0 + rs))).clip(0.0, 100.0)
  621| 
  622|         # rsi_state thresholds: config feature_pipeline.rsi_overbought / rsi_oversold.
  623|         # Tier 3 BEHAVIORAL — `rsi_state` is NON-canonical and is not part of FM-042's formula,
  624|         # so tuning these does not redefine a registered identity.
  625|         df["rsi_state"] = np.where(
  626|             df["rsi_14"] > self._fp_cfg["rsi_overbought"], 1,
  627|             np.where(df["rsi_14"] < self._fp_cfg["rsi_oversold"], -1, 0)
  628|         ).astype(np.int8)
  629| 
  630|         # ── ATR ───────────────────────────────────────────────────────
  631|         # Period is config-driven (feature_pipeline.atr_period).
  632|         tr1 = df["high"] - df["low"]
  633|         tr2 = (df["high"] - df["close"].shift(1)).abs()
  634|         tr3 = (df["low"]  - df["close"].shift(1)).abs()
  635|         df["true_range"] = np.maximum(tr1, np.maximum(tr2, tr3))
  636|         df["atr_14_raw"] = df["true_range"].rolling(_atr_p).mean()
  637|         df["atr_14"] = df["atr_14_raw"]
  638| 
  639|         # ── Bollinger Bands ──────────────────────────────────────────
  640|         # Period/std multiplier are config-driven (feature_pipeline.bb_period/bb_std).
  641|         bb_ma = df["close"].rolling(_bb_p).mean()
  642|         bb_std = df["close"].rolling(_bb_p).std(ddof=1)
  643|         df["bb_upper"] = bb_ma + _bb_std_mult * bb_std
  644|         df["bb_lower"] = bb_ma - _bb_std_mult * bb_std
  645|         df["bb_width_raw"] = df["bb_upper"] - df["bb_lower"]
  646|         df["bb_position"] = (df["close"] - df["bb_lower"]) / (df["bb_width_raw"] + 1e-9)
  647| 
  648|         # ── MACD ─────────────────────────────────────────────────────
  649|         # Fast/slow/signal spans are config-driven (feature_pipeline.macd_fast/slow/signal).
  650|         ema_fast_macd = df["close"].ewm(span=_macd_fast, adjust=False).mean()
  651|         ema_slow_macd = df["close"].ewm(span=_macd_slow, adjust=False).mean()
  652|         df["macd_line"] = ema_fast_macd - ema_slow_macd
  653|         df["macd_signal"] = df["macd_line"].ewm(span=_macd_sig, adjust=False).mean()
  654|         df["macd_hist_raw"] = df["macd_line"] - df["macd_signal"]   # FM-049 (v4.0: raw, not overwritten)
  655| 
  656|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_trend_features  (src/features/feature_pipeline.py:661-671)
  661|     def compute_trend_features(self) -> None:
  662|         df = self.df
  663|         # Window is config-driven (feature_pipeline.trend_strength_window).
  664|         _trend_window = self._fp_cfg["trend_strength_window"]
  665| 
  666|         df["price_vs_ma20_raw"] = df["close"] - df["ma_20"]
  667|         df["price_vs_ma50_raw"] = df["close"] - df["ma_50"]
  668|         df["ma_slope_20"] = df["ma_20"].diff()
  669|         df["trend_strength_raw"] = df["ma_slope_20"].rolling(_trend_window).mean()   # FM-084
  670| 
  671|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_volatility_regime  (src/features/feature_pipeline.py:676-735)
  676|     def compute_volatility_regime(self) -> None:
  677|         """Emit three distinct volatility-rank identities (Phase-1 + FC1-D).
  678| 
  679|         Production vector column ``volatility_regime`` binds to
  680|         **ROLLING_CAUSAL** ATR percentile terciles (N=200) — FC1-D (2026-07-11),
  681|         per FC-0.5 adjudication (``SEPARATE_LOCAL_VOLATILITY_CONTEXT_FEATURE``).
  682|         Semantic: local ATR-percentile context, **not** latent Regime Detection.
  683| 
  684|         GLOBAL_BATCH rank remains on ``volatility_regime_global_batch`` only
  685|         (research/legacy; non-PIT full-frame rank). Expanding remains a distinct
  686|         causal column. Env ``TRUST_VOLREGIME_CAUSAL`` may dual-emit research_view
  687|         but must NOT mutate production or identity columns.
  688|         """
  689|         df = self.df
  690|         atr = df["atr_14"]
  691|         # TUNABLE STRUCTURAL — config-driven, but changing these redefines FM-050; requires
  692|         # ontology formula sync + artifact re-certification. (Was the FC-0.5 adjudicated N=200.)
  693|         _ROLL_N = self._fp_cfg["volatility_percentile_window"]
  694|         _terc_lo = self._fp_cfg["volatility_tercile_low"]
  695|         _terc_hi = self._fp_cfg["volatility_tercile_high"]
  696| 
  697|         def _tercile(atr_pct: pd.Series) -> pd.Series:
  698|             return np.select(
  699|                 [atr_pct < _terc_lo, atr_pct < _terc_hi],
  700|                 [0, 1],
  701|                 default=2,
  702|             ).astype(np.int8)
  703| 
  704|         # GLOBAL_BATCH — research/legacy only (non-PIT full-frame rank)
  705|         global_pct = atr.rank(pct=True, method="average")
  706|         df["volatility_regime_global_batch"] = _tercile(global_pct)
  707| 
  708|         # EXPANDING_CAUSAL — distinct identity (long-memory; not production)
  709|         expand_pct = atr.expanding(min_periods=1).rank(pct=True)
  710|         df["volatility_regime_expanding_causal"] = _tercile(expand_pct)
  711| 
  712|         # ROLLING_CAUSAL — production bind (FC1-D)
  713|         roll_pct = atr.rolling(_ROLL_N, min_periods=1).rank(pct=True)
  714|         df["volatility_regime_rolling_causal"] = _tercile(roll_pct)
  715|         df["volatility_regime"] = df["volatility_regime_rolling_causal"]
  716| 
  717|         # Research convenience: env may *select which column to copy* into a
  718|         # shadow view, but must not rewrite production or identity columns.
  719|         import os as _os
  720|         _vr_mode = _os.environ.get("TRUST_VOLREGIME_CAUSAL", "").strip().lower()
  721|         if _vr_mode == "expanding":
  722|             df["volatility_regime_research_view"] = df["volatility_regime_expanding_causal"]
  723|         elif _vr_mode in ("rolling", "global", "global_batch"):
  724|             # rolling is already production; global is legacy view
  725|             if _vr_mode in ("global", "global_batch"):
  726|                 df["volatility_regime_research_view"] = df["volatility_regime_global_batch"]
  727|             else:
  728|                 df["volatility_regime_research_view"] = df["volatility_regime_rolling_causal"]
  729|         elif _vr_mode:
  730|             logger.warning(
  731|                 "compute_volatility_regime: unknown TRUST_VOLREGIME_CAUSAL=%r — ignored",
  732|                 _vr_mode,
  733|             )
  734| 
  735|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_context  (src/features/feature_pipeline.py:740-763)
  740|     def compute_context(self) -> None:
  741|         df = self.df
  742| 
  743|         df["timestamp"] = pd.to_datetime(df["timestamp"])
  744|         # `timestamp` is canonical UTC (corpus SSOT). Day-of-week follows the market CALENDAR
  745|         # (the day starts at the calendar's day_start, e.g. 17:00 New York for FX/metals).
  746|         df["day_of_week"] = self.calendar.wall_series(df["timestamp"]).dt.dayofweek.astype(np.int8)
  747| 
  748|         # hour_of_day/session (FM-052) are UTC hours: the windows in `session_windows_utc` are
  749|         # authored in UTC and the timestamp IS UTC — no conversion happens here (clock contract).
  750|         df["hour_of_day"] = df["timestamp"].dt.hour.astype(np.int8)
  751| 
  752|         # FM-052 session encoding — v4.0 window model {ASIA, LONDON, NEWYORK, OVERLAP, CLOSED}.
  753|         # The math is NOT inlined here: features/session_classifier.py is the single owner, and it
  754|         # also owns the (deliberately separate) session FILTER vocabulary. Inlining it here is how
  755|         # the v3.0 encoding drifted away from feature_schema.SESSION_MAP by a permutation.
  756|         from features import session_classifier as _sc
  757|         _sc.set_series_config(self._fp_cfg)
  758|         try:
  759|             df["session"] = _sc.classify_session_feature_series(df["hour_of_day"])
  760|         finally:
  761|             _sc.set_series_config(None)
  762| 
  763|         self.df = df
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:FeaturePipeline.compute_structure_liquidity  src/features/feature_pipeline.py:768  `def compute_structure_liquidity(self) -> None:`  - Structure + liquidity with explicit swing identity split (FC1-A).
- features.feature_pipeline:FeaturePipeline.compute_normalization  src/features/feature_pipeline.py:893  `def compute_normalization(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_canonical_price_features  src/features/feature_pipeline.py:927  `def compute_canonical_price_features(self) -> None:`  - Compute body_ratio, candle_range, body_size, price_position from OHLC.
- features.feature_pipeline:FeaturePipeline.compute_canonical_volatility_features  src/features/feature_pipeline.py:956  `def compute_canonical_volatility_features(self) -> None:`  - Compute atr, range_size, volatility_ratio.
- features.feature_pipeline:FeaturePipeline.compute_canonical_ema_features  src/features/feature_pipeline.py:1003  `def compute_canonical_ema_features(self) -> None:`  - Compute ema_fast, ema_slow, ema_spread, momentum_score.
- features.feature_pipeline:FeaturePipeline.compute_canonical_trend_features  src/features/feature_pipeline.py:1058  `def compute_canonical_trend_features(self) -> None:`  - Compute trend_bias from EMA fast/slow state.
- features.feature_pipeline:FeaturePipeline.compute_canonical_structure_features  src/features/feature_pipeline.py:1066  `def compute_canonical_structure_features(self) -> None:`  - Compute sweep_detected, displacement_flag, retest_flag, double_sweep.
- features.feature_pipeline:FeaturePipeline.compute_canonical_temporal_features  src/features/feature_pipeline.py:1129  `def compute_canonical_temporal_features(self) -> None:`  - Compute candles_since_sweep, retest_depth, disp_strength.
- features.feature_pipeline:FeaturePipeline.compute_liquidity_distance  src/features/feature_pipeline.py:1184  `def compute_liquidity_distance(self) -> None:`  - Compute ATR-normalised distance to nearest liquidity level.
- features.feature_pipeline:FeaturePipeline.promote_volume_spike  src/features/feature_pipeline.py:1243  `def promote_volume_spike(self) -> None:`  - Replace fixed-threshold volume_spike with adaptive 75th-percentile threshold.
- features.feature_pipeline:FeaturePipeline.compute_canonical_session  src/features/feature_pipeline.py:1277  `def compute_canonical_session(self) -> None:`  - Ensure session is int-encoded properly.
- features.feature_pipeline:FeaturePipeline.compute_smc_features  src/features/feature_pipeline.py:1282  `def compute_smc_features(self) -> None:`  - CH-htfcrt-parent-candle-smc-v1 (2026-08-15): the 9 SMC (smart-money-concepts)
TRIVIAL (omitted, <= 4 lines): set_series_config

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.rank[2], ?.select[3], ?.summary[12]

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


============================== PACKET A-0171 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0171 (tier A) - root features.feature_schema:_generate_canonical_features
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _generate_canonical_features -> _feature_order_hash [i] -> SchemaObject.__init__ [i] -> SchemaObject.__getitem__ [i] -> SchemaObject.get [i] -> SchemaObject.__contains__ [i] -> SchemaObject.keys [i] -> SchemaObject.values [i]
- Called from: scripts.analysis.feature_38_lineage_census:main
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin
- F-116: S5 and S6 have read a different vocabulary/scale than the columns they load since their first commit — consumer-contract defects, not regres

CODE (only these functions are under review; STUBS are context only)
### features.feature_schema:_generate_canonical_features  (src/features/feature_schema.py:109-139)
  109| def _generate_canonical_features() -> tuple:
  110|     ont = load_ontology()
  111|     slots: dict = {}
  112|     for section in _ITERATED_SECTIONS:
  113|         for name, spec in (ont.get(section) or {}).items():
  114|             # EPIC-84 KEPT: an ontology entry with no `lineage`/`vector_key`
  115|             # legitimately does not participate in the canonical feature
  116|             # vector (it's `continue`d below) — not every entry does.
  117|             lin = spec.get("lineage") or {}
  118|             vk, vi = lin.get("vector_key"), lin.get("vector_index")
  119|             if not isinstance(vk, str) or not vk:
  120|                 continue
  121|             if not isinstance(vi, int):
  122|                 raise RuntimeError(
  123|                     f"feature_schema: ontology entry {section}.{name} declares vector_key "
  124|                     f"{vk!r} but vector_index is not an int ({vi!r})."
  125|                 )
  126|             if vi in slots:
  127|                 raise RuntimeError(
  128|                     f"feature_schema: vector_index {vi} claimed by both "
  129|                     f"{slots[vi]!r} ({section}.{name}'s predecessor) and {vk!r} ({section}.{name})."
  130|                 )
  131|             slots[vi] = vk
  132|     n = len(slots)
  133|     missing = [i for i in range(n) if i not in slots]
  134|     if missing:
  135|         raise RuntimeError(
  136|             f"feature_schema: ontology vector_index is not contiguous 0..{n - 1} — "
  137|             f"missing indices {missing}. Every canonical slot must declare a vector_key."
  138|         )
  139|     return tuple(slots[i] for i in range(n))

### features.feature_schema:SchemaObject.__init__  (src/features/feature_schema.py:288-303)
  288|     def __init__(self, name: str, n_features: int, version: str, features: list):
  289|         self._data = {
  290|             "name":       name,
  291|             "n_features": n_features,
  292|             "version":    version,
  293|             "features":   features,
  294|         }
  295|         self.name          = name
  296|         self.n_features    = n_features
  297|         self.version       = version
  298|         self.features      = features
  299|         self.feature_names = features  # alias
  300|         # Stable checksum of the feature list
  301|         self.checksum = hashlib.md5(
  302|             json.dumps(features, sort_keys=True).encode()
  303|         ).hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
TRIVIAL (omitted, <= 4 lines): _feature_order_hash, SchemaObject.__getitem__, SchemaObject.get, SchemaObject.__contains__, SchemaObject.keys, SchemaObject.values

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


============================== PACKET A-0172 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0172 (tier A) - root features.feature_schema:SchemaObject.items
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SchemaObject.items -> SchemaObject.__repr__ [i] -> FeatureSchemaRegistry.register [i] -> FeatureSchemaRegistry.check_compatibility [i] -> FeatureSchemaRegistry.registered_versions [i] -> assert_schema_version [i] -> _build_fm_id_to_name [i] -> feature_name [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin
- F-116: S5 and S6 have read a different vocabulary/scale than the columns they load since their first commit — consumer-contract defects, not regres

CODE (only these functions are under review; STUBS are context only)
### features.feature_schema:FeatureSchemaRegistry.check_compatibility  (src/features/feature_schema.py:392-417)
  392|     def check_compatibility(cls, version: str, fail_closed: bool = True) -> bool:
  393|         """
  394|         Returns True  if stored hash == runtime hash (same schema, no truncation needed).
  395|         Returns False if mismatch (schema migration; caller should truncate to model dim).
  396|         Returns False if version was never registered and fail_closed=True (default).
  397|         Returns True  if version was never registered and fail_closed=False (legacy opt-in).
  398|         """
  399|         stored = cls._registry.get(version)
  400|         if stored is None:
  401|             if fail_closed:
  402|                 _logging.getLogger("FeatureSchemaRegistry").warning(
  403|                     "Unknown model version=%s has no registered schema hash — "
  404|                     "rejecting (fail_closed=True). Register with FeatureSchemaRegistry.register().",
  405|                     version,
  406|                 )
  407|                 return False
  408|             return True  # explicit opt-in to fail-open (legacy callers only)
  409|         if stored != FEATURE_ORDER_HASH:
  410|             _logging.getLogger("FeatureSchemaRegistry").warning(
  411|                 "Schema mismatch for model=%s: stored_hash=%s runtime_hash=%s "
  412|                 "— model was trained on a different feature ordering; "
  413|                 "truncation will be applied.",
  414|                 version, stored, FEATURE_ORDER_HASH,
  415|             )
  416|             return False
  417|         return True

### features.feature_schema:assert_schema_version  (src/features/feature_schema.py:444-459)
  444| def assert_schema_version(model_type: str, version: str) -> None:
  445|     """
  446|     Assert that the registered schema for model_type matches the given version.
  447| 
  448|     Raises
  449|     ------
  450|     SchemaVersionError
  451|         If the versions do not match.
  452|     """
  453|     schema = schema_for_model(model_type)
  454|     registered = schema.get("version", "unknown")
  455|     if registered != version:
  456|         raise SchemaVersionError(
  457|             f"Schema version mismatch for '{model_type}': "
  458|             f"expected '{version}', got '{registered}'"
  459|         )

### features.feature_schema:_build_fm_id_to_name  (src/features/feature_schema.py:476-487)
  476| def _build_fm_id_to_name() -> dict:
  477|     ont = load_ontology()
  478|     out: dict = {}
  479|     for section in _ITERATED_SECTIONS:
  480|         for name, spec in (ont.get(section) or {}).items():
  481|             # EPIC-84 KEPT: see the scope note above — a non-vector identity
  482|             # legitimately has no lineage.vector_key.
  483|             vk = (spec.get("lineage") or {}).get("vector_key")
  484|             fid = spec.get("id")
  485|             if isinstance(vk, str) and vk and isinstance(fid, str) and fid:
  486|                 out[fid] = vk
  487|     return out

### features.feature_schema:feature_name  (src/features/feature_schema.py:497-509)
  497| def feature_name(fm_id: str) -> str:
  498|     """Current canonical name for a vector-bound feature identity, e.g. feature_name('FM-021').
  499| 
  500|     Raises KeyError (loud, not a default) if `fm_id` is unknown or is not bound to a vector slot —
  501|     a caller reaching for a name that does not exist has a bug, not a value to fall back on.
  502|     """
  503|     try:
  504|         return _FM_ID_TO_NAME[fm_id]
  505|     except KeyError:
  506|         raise KeyError(
  507|             f"feature_name: {fm_id!r} is not a vector-bound canonical feature identity "
  508|             f"(known: {sorted(_FM_ID_TO_NAME)})"
  509|         ) from None
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_schema:schema_for_model  src/features/feature_schema.py:425  `def schema_for_model(model_type: str):`  - Return the SchemaObject for a given model type.
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
TRIVIAL (omitted, <= 4 lines): SchemaObject.items, SchemaObject.__repr__, FeatureSchemaRegistry.register, FeatureSchemaRegistry.registered_versions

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


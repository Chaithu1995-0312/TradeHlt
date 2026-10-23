
============================== PACKET A-0254 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0254 (tier A) - root runtime.backtest_v2:TradeJournal.on_trade_opened
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeJournal.on_trade_opened -> CapitalCurve.position_size [i] -> legacy_oz_size_units
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:TradeJournal.on_trade_opened  (src/runtime/backtest_v2.py:1219-1312)
 1219|     def on_trade_opened(
 1220|         self, trade: Trade, candle: Candle, candle_index: int,
 1221|         risk_score: float, state_path: list, htf_id: str,
 1222|         session: str, atr: float, spread_half: float, feature_vector,
 1223|         live_metrics: dict = None,   # Universe-B live state from CRTEngine.get_live_metrics()
 1224|         bitnet_score: float = 0.0,
 1225|         bitnet_decision: str = "",
 1226|         shadow_used: bool = False,   # [Phase 2b] True if trade came via SHADOW_PENDING path
 1227|     ) -> None:
 1228|         # [G1+G2] Realistic entry fill from a single slippage draw.
 1229|         # NOTE (trust-layer F3, 2026-06-10): the prior code called
 1230|         # compute_fill_prices() here and discarded all four results, then re-drew
 1231|         # entry_slip — burning an extra entry+exit draw per trade-open and leaving
 1232|         # the used entry/exit slips unpaired. Exit slippage is drawn independently
 1233|         # at close time in on_trade_closed(), so entry-open consumes exactly one
 1234|         # entry_slip draw. Deterministic given slippage_seed; this changes the RNG
 1235|         # draw sequence (and thus the ledger) — see backtest-trust-audit-2026-06-10.
 1236|         feature_map = {name: feature_vector[i] for i, name in enumerate(CANONICAL_FEATURES)}
 1237|         e_slip = self.slip.entry_slip(atr, trade.direction)
 1238|         entry_fill = trade.entry_price + e_slip + spread_half
 1239| 
 1240|         # [FIX-SL] Dynamic SL: if slippage eats into the SL distance so that
 1241|         # abs(entry_fill - sl_price) < sl_atr_buffer * ATR, extend the SL outward from
 1242|         # entry_fill to restore the minimum distance.  Prevents near-zero SL → runaway
 1243|         # position size.  The buffer now READS crt_engine.sl_atr_buffer (threaded via
 1244|         # the resolved CRTConfig) instead of duplicating it as a 0.2 literal.
 1245|         _min_sl_dist = self.sl_atr_buffer * atr
 1246|         _raw_sl_dist = abs(entry_fill - trade.sl_price)
 1247|         if atr > 0 and _raw_sl_dist < _min_sl_dist:
 1248|             effective_sl = (
 1249|                 entry_fill - _min_sl_dist
 1250|                 if trade.direction == Direction.LONG
 1251|                 else entry_fill + _min_sl_dist
 1252|             )
 1253|             self.log.warning(
 1254|                 "SL adjusted %.6f→%.6f (fill=%.6f, sl_dist=%.8f < min=%.8f)",
 1255|                 trade.sl_price, effective_sl, entry_fill, _raw_sl_dist, _min_sl_dist,
 1256|             )
 1257|             # [CH-measurement-basis-declaration] the row-level disclosure this branch
 1258|             # was previously only a log line for: a log is not an artifact.
 1259|             _sl_was_refloored = True
 1260|         else:
 1261|             effective_sl = trade.sl_price
 1262|             _sl_was_refloored = False
 1263| 
 1264|         # [G3] Position size from capital curve using effective (fill-adjusted) SL
 1265|         size = self.cap.position_size(entry_fill, effective_sl, self.pip_size)
 1266| 
 1267|         lm = live_metrics or {}
 1268|         self.open_trade = TradeRecord(
 1269|             trade_id              = trade.id,
 1270|             instrument            = self.instrument,
 1271|             direction             = trade.direction.value,
 1272|             entry_price_raw       = trade.entry_price,
 1273|             sl_price              = effective_sl,  # fill-adjusted; used for RR calc
 1274|             tp1_price             = trade.tp1_price,
 1275|             tp2_price             = trade.tp2_price,
 1276|             entry_price_fill      = entry_fill,
 1277|             opened_at             = candle.timestamp,
 1278|             candle_open           = candle_index,
 1279|             risk_score            = risk_score,
 1280|             risk_pct              = trade.risk_pct,
 1281|             state_path            = state_path[:],
 1282|             htf_id                = htf_id,
 1283|             session               = session,
 1284|             capital_before        = self.cap.current_capital,
 1285|             position_size         = size,
 1286|             week_of_year          = self.calendar.wall(candle.timestamp).isocalendar()[1],
 1287|             day_of_week           = self.calendar.wall(candle.timestamp).weekday(),
 1288|             hour_of_day           = candle.timestamp.hour,   # canonical UTC hour
 1289|             features              = feature_map,
 1290|             # ── Universe-B live audit fields ─────────────────────────────────
 1291|             live_atr              = float(lm.get("live_atr",             0.0)),
 1292|             live_ema_fast         = float(lm.get("live_ema_fast",        0.0)),
 1293|             live_ema_slow         = float(lm.get("live_ema_slow",        0.0)),
 1294|             cached_retest_depth   = float(lm.get("cached_retest_depth",  0.0)),
 1295|             cached_body_ratio     = float(lm.get("cached_body_ratio",    0.0)),
 1296|             cached_disp_strength  = float(lm.get("cached_disp_strength", 0.0)),
 1297|             cached_session        = str(lm.get("cached_session",         "")),
 1298|             cached_double_sweep   = bool(lm.get("cached_double_sweep",   False)),
 1299|             bitnet_score_at_entry    = float(bitnet_score),
 1300|             bitnet_decision_at_entry = str(bitnet_decision),
 1301|             shadow_used              = shadow_used,
 1302|         )
 1303|         # ── [CH-cost-model-identity-stamp] ─────────────────────────────
 1304|         self.open_trade.cost_model_id           = self.cost_model_id
 1305|         self.open_trade.cost_model_params_hash  = self.cost_model_params_hash
 1306|         self.open_trade.risk_denominator_id     = self.risk_denominator_id
 1307|         # ── [CH-measurement-basis-declaration] ──────────────────────────
 1308|         self.open_trade.walk_kernel      = BACKTEST_WALK_KERNEL
 1309|         self.open_trade.reference_level  = self.reference_level
 1310|         self.open_trade.fill_model_id    = ENGINE_FILL_MODEL_ID
 1311|         self.open_trade.tie_break        = self.tie_break
 1312|         self.open_trade.sl_refloored     = _sl_was_refloored

### runtime.backtest_v2:CapitalCurve.position_size  (src/runtime/backtest_v2.py:708-726)
  708|     def position_size(self, entry: float, sl: float, pip_size: float) -> float:
  709|         """
  710|         Size to risk exactly `current_risk_amount` on this trade.
  711| 
  712|         With a declared instrument spec: broker LOTS via the shared sizing bridge
  713|         (``size_trade_lots`` — floors to the lot step, rejects below lot_min to 0.0,
  714|         never rounds up). Without one: the pre-D11 raw-unit math, unchanged.
  715|         """
  716|         risk_distance = abs(entry - sl)
  717|         if risk_distance == 0:
  718|             return 0.0
  719|         if self._spec is not None:
  720|             lots, _reason = size_trade_lots(
  721|                 self.current_risk_amount, float(self._usd_inr_rate), risk_distance,
  722|                 float(self._spec["contract_size"]), float(self._spec["lot_step"]),
  723|                 float(self._spec["lot_min"]), float(self._spec["lot_max"]),
  724|             )
  725|             return lots if lots is not None else 0.0
  726|         return legacy_oz_size_units(self.current_risk_amount, risk_distance)

### core.position_sizing:legacy_oz_size_units  (src/core/position_sizing.py:189-200)
  189| def legacy_oz_size_units(risk_capital_inr: float, price_risk_distance: float) -> float:
  190|     """The PRE-D11 sizing math, retained ONLY for the backtest rail.
  191| 
  192|     ``risk_amount / price_distance`` in instrument units, booked into an INR-labelled
  193|     curve as if 1 USD = 1 INR. This is the defect F-110 describes; it survives here
  194|     only so that instruments with no declared ``instrument_specs`` entry keep producing
  195|     byte-identical ledgers instead of silently changing basis. The backtest stamps
  196|     ``sizing_basis: "legacy_oz"`` on the run and logs a WARNING.
  197| 
  198|     NEVER call this from the live rail.
  199|     """
  200|     return risk_capital_inr / price_risk_distance
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:SlippageModel.entry_slip  src/runtime/backtest_v2.py:793  `def entry_slip(self, atr: float, direction: Direction) -> float:`
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).
- core.position_sizing:size_trade_lots  src/core/position_sizing.py:91  `def size_trade_lots(`  - Convert an INR risk budget into a broker-legal LOT size.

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


============================== PACKET A-0255 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0255 (tier A) - root runtime.backtest_v2:TradeJournal.on_trade_closed
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeJournal.on_trade_closed -> CapitalCurve.apply_trade [i] -> usd_quote_pnl_inr
- Called from: strategies.base_strategy:BaseStrategy._calc_sl_inr, strategies.base_strategy:BaseStrategy._calc_tp_inr
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:TradeJournal.on_trade_closed  (src/runtime/backtest_v2.py:1314-1385)
 1314|     def on_trade_closed(
 1315|         self, trade: Trade, exit_price_raw: float,
 1316|         exit_reason: str, candle: Candle, candle_index: int,
 1317|         atr: float, spread_half: float,
 1318|     ) -> Optional[TradeRecord]:
 1319|         if self.open_trade is None:
 1320|             return None
 1321| 
 1322|         rec = self.open_trade
 1323|         direction = Direction.LONG if rec.direction == "LONG" else Direction.SHORT
 1324| 
 1325|         # [G1+G2] Realistic exit fill
 1326|         x_slip = self.slip.exit_slip(atr, direction)
 1327|         exit_fill = exit_price_raw + x_slip - spread_half
 1328| 
 1329|         rec.exit_price_fill = exit_fill
 1330|         rec.exit_reason     = exit_reason
 1331|         rec.closed_at       = candle.timestamp
 1332|         rec.candle_close    = candle_index
 1333| 
 1334|         # Pip calculations
 1335|         price_move_raw = (exit_price_raw - rec.entry_price_raw) if direction == Direction.LONG \
 1336|                          else (rec.entry_price_raw - exit_price_raw)
 1337|         price_move_net = (exit_fill - rec.entry_price_fill) if direction == Direction.LONG \
 1338|                          else (rec.entry_price_fill - exit_fill)
 1339| 
 1340|         rec.pnl_pips_raw  = price_move_raw / self.pip_size
 1341|         rec.pnl_pips_net  = price_move_net / self.pip_size
 1342| 
 1343|         risk_pips = abs(rec.entry_price_fill - rec.sl_price) / self.pip_size
 1344|         rec.pnl_rr_raw = (price_move_raw / self.pip_size) / risk_pips if risk_pips > 0 else 0.0
 1345|         rec.pnl_rr_net = (price_move_net / self.pip_size) / risk_pips if risk_pips > 0 else 0.0
 1346| 
 1347|         # Cost breakdown
 1348|         rec.slippage_pips = abs(rec.entry_price_fill - rec.entry_price_raw - spread_half) / self.pip_size \
 1349|                             + abs(x_slip) / self.pip_size
 1350|         rec.spread_pips   = (spread_half * 2) / self.pip_size
 1351| 
 1352|         # [Metrics V2 — Layer A→close] derive path efficiency from observed MFE/MAE.
 1353|         # Everything stays on the RAW (entry_price_raw) basis the MFE was tracked on,
 1354|         # so capture/giveback are consistent with the observed excursion and the
 1355|         # forward_walk oracle. realized_raw = price_move_raw (entry_raw-relative).
 1356|         p = rec.path
 1357|         risk_price_raw = abs(rec.entry_price_raw - rec.sl_price)
 1358|         if risk_price_raw > 0:
 1359|             p.mfe_rr = p.mfe_price / risk_price_raw
 1360|             p.mae_rr = p.mae_price / risk_price_raw
 1361|         if p.mfe_price > 0:
 1362|             p.capture_ratio = price_move_raw / p.mfe_price
 1363|             p.giveback      = (p.mfe_price - price_move_raw) / p.mfe_price
 1364|         _dur = rec.duration_candles
 1365|         if _dur > 0:
 1366|             p.time_efficiency = p.bars_to_peak / _dur
 1367|         if p.mfe_rr > 0:
 1368|             p.adverse_efficiency = abs(p.mae_rr) / p.mfe_rr
 1369| 
 1370|         # [G3] Apply to capital curve
 1371|         pnl_per_unit = (exit_fill - rec.entry_price_fill) if direction == Direction.LONG \
 1372|                        else (rec.entry_price_fill - exit_fill)
 1373|         self.cap.apply_trade(pnl_per_unit, rec.position_size)
 1374|         rec.capital_after = self.cap.current_capital
 1375| 
 1376|         self.closed.append(rec)
 1377|         self.open_trade = None
 1378| 
 1379|         self.log.debug(
 1380|             f"CLOSE | {rec.trade_id} | {exit_reason} | "
 1381|             f"raw={rec.pnl_rr_raw:.2f}R net={rec.pnl_rr_net:.2f}R | "
 1382|             f"slip={rec.slippage_pips:.1f}p spread={rec.spread_pips:.1f}p | "
 1383|             f"capital={rec.capital_after:,.0f}"
 1384|         )
 1385|         return rec

### runtime.backtest_v2:CapitalCurve.apply_trade  (src/runtime/backtest_v2.py:728-743)
  728|     def apply_trade(self, pnl_per_unit: float, position_size: float) -> float:
  729|         """
  730|         Record a closed trade. Returns new capital.
  731|         pnl_per_unit: (exit_fill - entry_fill) × direction_sign, per unit held.
  732|         """
  733|         if self._spec is not None:
  734|             dollar_pnl = usd_quote_pnl_inr(
  735|                 pnl_per_unit, float(self._spec["contract_size"]), position_size,
  736|                 float(self._usd_inr_rate),
  737|             )
  738|         else:
  739|             dollar_pnl = pnl_per_unit * position_size
  740|         self.current_capital += dollar_pnl
  741|         self.peak_capital = max(self.peak_capital, self.current_capital)
  742|         self.equity_curve.append(self.current_capital)
  743|         return self.current_capital

### core.position_sizing:usd_quote_pnl_inr  (src/core/position_sizing.py:203-219)
  203| def usd_quote_pnl_inr(
  204|     price_move_usd_per_unit: float,
  205|     contract_size: float,
  206|     lots: float,
  207|     usd_inr_rate: float,
  208| ) -> float:
  209|     """INR money from a USD-quoted price move.
  210| 
  211|     ``USD/unit × units/lot × lots × INR/USD``. One identity, one place: the live rail
  212|     and the backtest rail derive money the same way, so a booked P&L can never again be
  213|     ounces × dollars labelled INR.
  214| 
  215|     Applies to USD-QUOTED instruments (XAUUSD, and the USD-quoted FX majors). A
  216|     non-USD-quoted pair (USDJPY/USDCHF/USDCAD) would need ITS quote currency's INR rate
  217|     — declared nowhere — so those instruments must not be routed here.
  218|     """
  219|     return price_move_usd_per_unit * contract_size * lots * usd_inr_rate
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:SlippageModel.exit_slip  src/runtime/backtest_v2.py:797  `def exit_slip(self, atr: float, direction: Direction) -> float:`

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


============================== PACKET A-0256 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0256 (tier A) - root runtime.backtest_v2:BacktestMetrics.win_rate
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BacktestMetrics.win_rate -> BacktestMetrics.avg_rr_net [i] -> BacktestMetrics.approval_rate [i] -> BacktestMetrics.to_dict [i] -> ReportWriter.write_abort_marker [i] -> CRTCalibratedScorer.compute [i] -> CRTGaussianScorer.compute [i] -> BacktestRunner.export_features [i]
- Called from: scripts.training.auto_tuner:_prebuilt_features, scripts.training.auto_tuner_gemini_gate:_prebuilt_features, scripts.training.auto_tuner_multi:_prebuilt_features, semantics.integration.observe:runner_features
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:BacktestMetrics.to_dict  (src/runtime/backtest_v2.py:1557-1603)
 1557|     def to_dict(self) -> dict:
 1558|         return {
 1559|             "instrument":          self.instrument,
 1560|             "total_candles":       self.total_candles,
 1561|             "gap_resets":          self.gap_resets,
 1562|             "total_setups":        self.total_setups,
 1563|             "approved_trades":     self.approved_trades,
 1564|             "rejected_trades":     self.rejected_trades,
 1565|             "approval_rate":       round(self.approval_rate, 4),
 1566|             "win_rate":            round(self.win_rate, 4),
 1567|             "avg_rr_net":          round(self.avg_rr_net, 4),
 1568|             "total_pnl_rr_raw":    round(self.total_pnl_rr_raw, 4),
 1569|             "total_pnl_rr_net":    round(self.total_pnl_rr_net, 4),
 1570|             "max_drawdown_rr":     round(self.max_drawdown_rr, 4),
 1571|             "max_drawdown_pct":    round(self.max_drawdown_pct, 4),
 1572|             "max_win_streak":      self.max_win_streak,
 1573|             "max_loss_streak":     self.max_loss_streak,
 1574|             "tp1_hits":            self.tp1_hits,
 1575|             "tp2_hits":            self.tp2_hits,
 1576|             "avg_trade_duration":  round(self.avg_trade_duration, 1),
 1577|             "rejection_reasons":   dict(self.rejection_reasons),
 1578|             "state_distribution":  dict(self.state_distribution),
 1579|             "monthly_pnl":         {k: round(v, 4) for k, v in self.monthly_pnl.items()},
 1580|             "capital_curve":       self.capital_curve,
 1581|             "distribution":        self.distribution,
 1582|             # ── ROI / returns telemetry (additive, measure-only) ──────────────
 1583|             "total_return_pct":      round(self.total_return_pct, 6),
 1584|             "annualized_return_pct": round(self.annualized_return_pct, 6),
 1585|             "profit_factor":         round(self.profit_factor, 4),
 1586|             "return_to_max_dd":      round(self.return_to_max_dd, 4),
 1587|             "trades_per_month":      round(self.trades_per_month, 4),
 1588|             "gross_win_rr":          round(self.gross_win_rr, 4),
 1589|             "gross_loss_rr":         round(self.gross_loss_rr, 4),
 1590|             "funnel_counts":         dict(self.funnel_counts),
 1591|             "config_version":      PROD_VERSION,
 1592|             "htf_candles_per_range": self.htf_candles_per_range,   # [G3]
 1593|             "htf_clock_basis":       self.htf_clock_basis,         # [G3]
 1594|             "htf_reset_exempt_sweep": self.htf_reset_exempt_sweep, # [K23 F4]
 1595|             "sl_anchor":             self.sl_anchor,               # [K23 F3]
 1596|             "session_window_basis":  self.session_window_basis,    # [K23 F2]
 1597|             "target_policy":         self.target_policy,           # [STORY-83.11]
 1598|             "trade_ttl_candles":     self.trade_ttl_candles,       # [STORY-83.11]
 1599|             "entry_semantics":       self.entry_semantics,         # [entry-chain 2026-10-01]
 1600|             "retest_stop_guard":     self.retest_stop_guard,       # [entry-chain 2026-10-01]
 1601|             "corpus_start":          self.corpus_start,            # [CH-run-identity-range-folder-manifest]
 1602|             "corpus_end":            self.corpus_end,
 1603|         }

### runtime.backtest_v2:ReportWriter.write_abort_marker  (src/runtime/backtest_v2.py:2071-2109)
 2071|     def write_abort_marker(self, exc: BaseException) -> Path:
 2072|         """[CH-run-identity-range-folder-manifest] best-effort evidence of a run that did NOT
 2073|         reach the post-loop finish line (Python exceptions incl. KeyboardInterrupt / SystemExit).
 2074| 
 2075|         Writes `run_aborted.json` inside `self.output_dir`. Never masks the original exception —
 2076|         always returns the marker path only; the caller still re-raises `exc`.
 2077| 
 2078|         Marker contents include partial walked bounds (`walked_candles`, `walked_start_ts`,
 2079|         `walked_end_ts`) so triaging an aborted run does not require reading the log. A run that
 2080|         never reached a single candle has `walked_candles=0` and empty bounds (still an honest
 2081|         marker; the folder is a legacy-base shape, not a lied-about range).
 2082| 
 2083|         HARDCODED LIMIT: this covers Python exceptions only. An OOM / SIGKILL mid-walk runs no
 2084|         `except`/`finally`, so neither `finalize_folder` nor this marker fires — no folder, no
 2085|         trace on disk. The operator's `backtest_debug.log` / process logs are the only evidence for
 2086|         those kills. This is an accepted tradeoff of the lazy-folder design (see
 2087|         docs/architecture/run-identity-governance.md)."""
 2088|         try:
 2089|             import json as _json
 2090|             from datetime import datetime, timezone
 2091|             _d = {
 2092|                 "run_id": self.run_id,
 2093|                 "instrument": self.instrument,
 2094|                 "aborted_at_utc": datetime.now(timezone.utc).isoformat(),
 2095|                 "walked_candles": int(self._walked_candles or 0),
 2096|                 "walked_start_ts": str(self._walked_first_ts) if self._walked_first_ts else "",
 2097|                 "walked_end_ts": str(self._walked_last_ts) if self._walked_last_ts else "",
 2098|                 "config_descriptor": getattr(self, '_cfg_descriptor', '') or "",
 2099|                 "exception_type": (type(exc).__module__ + "." + type(exc).__qualname__) if type(exc).__module__ != "builtins" else type(exc).__name__,
 2100|                 "exception_message": str(exc),
 2101|                 "note": ("Python exception (incl. KeyboardInterrupt / SystemExit) — abort marker "
 2102|                          "written; hard kills (OOM/SIGKILL) leave no folder (lazy-folder tradeoff)."),
 2103|             }
 2104|             p = self.output_dir / "run_aborted.json"
 2105|             with open(p, "w", encoding="utf-8") as _f:
 2106|                 _json.dump(_d, _f, indent=2, default=str)
 2107|             return p
 2108|         except Exception:  # noqa: BLE001 — marker is best-effort; never fail the re-raise path
 2109|             return Path(self.output_dir) / "run_aborted.json"

### runtime.backtest_v2:BacktestRunner.export_features  (src/runtime/backtest_v2.py:2998-3004)
 2998|     def export_features(self) -> tuple:
 2999|         """The built feature frame, for reuse by other runners on the SAME csv_path
 3000|         (`prebuilt_features=`). Raises when this runner has none."""
 3001|         if self.feature_vectors is None:
 3002|             raise RuntimeError("export_features(): this runner has no feature frame (no csv_path)")
 3003|         return (self.feature_vectors, self.feature_ts_to_idx,
 3004|                 getattr(self, "_resolver_extra_arrays", None))
TRIVIAL (omitted, <= 4 lines): BacktestMetrics.win_rate, BacktestMetrics.avg_rr_net, BacktestMetrics.approval_rate, CRTCalibratedScorer.compute, CRTGaussianScorer.compute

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


============================== PACKET A-0257 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0257 (tier A) - root runtime.backtest_v2:MetricsEngine.compute
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _v2_percentile -> _top_n_contribution_pct [i] -> DistributionAnalyser.analyse [i] -> DistributionAnalyser._rolling_win_rate -> DistributionAnalyser._clustering_score -> DistributionAnalyser._score_outcome_correlation
- Called from: runtime.backtest_v2:MetricsEngine._metrics_v2_block, runtime.backtest_v2:MetricsEngine.compute
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:_v2_percentile  (src/runtime/backtest_v2.py:1614-1624)
 1614| def _v2_percentile(xs: list[float], p: float) -> Optional[float]:
 1615|     if not xs:
 1616|         return None
 1617|     s = sorted(xs)
 1618|     if len(s) == 1:
 1619|         return float(s[0])
 1620|     rank = (p / 100.0) * (len(s) - 1)
 1621|     lo = int(rank)
 1622|     hi = min(lo + 1, len(s) - 1)
 1623|     frac = rank - lo
 1624|     return float(s[lo] + (s[hi] - s[lo]) * frac)

### runtime.backtest_v2:_top_n_contribution_pct  (src/runtime/backtest_v2.py:1712-1718)
 1712| def _top_n_contribution_pct(rrs: list[float], n: int = 5) -> Optional[float]:
 1713|     """Share of GROSS winning R contributed by the top-n winners (concentration)."""
 1714|     wins = sorted((r for r in rrs if r > 0), reverse=True)
 1715|     gross = sum(wins)
 1716|     if gross <= 0:
 1717|         return None
 1718|     return sum(wins[:n]) / gross

### runtime.backtest_v2:DistributionAnalyser.analyse  (src/runtime/backtest_v2.py:836-930)
  836|     def analyse(self, trades: list[TradeRecord]) -> dict:
  837|         if not trades:
  838|             return {}
  839| 
  840|         # Session breakdown
  841|         session_stats = defaultdict(lambda: {"trades": 0, "wins": 0, "pnl_rr": 0.0})
  842|         for t in trades:
  843|             s = t.session or "UNKNOWN"
  844|             session_stats[s]["trades"] += 1
  845|             session_stats[s]["wins"]   += int(t.is_winner)
  846|             session_stats[s]["pnl_rr"] += t.pnl_rr_net
  847| 
  848|         # Day-of-week breakdown
  849|         dow_stats = defaultdict(lambda: {"trades": 0, "wins": 0, "pnl_rr": 0.0})
  850|         for t in trades:
  851|             if t.opened_at:
  852|                 dow = self.DOW[t.opened_at.weekday()]   # report breakdown is in canonical UTC
  853|                 dow_stats[dow]["trades"] += 1
  854|                 dow_stats[dow]["wins"]   += int(t.is_winner)
  855|                 dow_stats[dow]["pnl_rr"] += t.pnl_rr_net
  856| 
  857|         # Hour-of-day breakdown
  858|         hour_stats = defaultdict(lambda: {"trades": 0, "pnl_rr": 0.0})
  859|         for t in trades:
  860|             if t.opened_at:
  861|                 h = t.opened_at.hour
  862|                 hour_stats[h]["trades"] += 1
  863|                 hour_stats[h]["pnl_rr"] += t.pnl_rr_net
  864| 
  865|         # Regime: rolling 10-trade win rate
  866|         regime = self._rolling_win_rate(trades, window=10)
  867| 
  868|         # Clustering: check if losses cluster in time
  869|         loss_indices = [i for i, t in enumerate(trades) if not t.is_winner]
  870|         clustering_score = self._clustering_score(loss_indices, len(trades))
  871| 
  872|         # Score vs outcome correlation
  873|         score_corr = self._score_outcome_correlation(trades)
  874| 
  875|         # Build session win rates
  876|         session_wr = {}
  877|         for sess, stats in session_stats.items():
  878|             n = stats["trades"]
  879|             session_wr[sess] = {
  880|                 "trades":  n,
  881|                 "win_rate": round(stats["wins"] / n, 4) if n > 0 else 0.0,
  882|                 "pnl_rr":  round(stats["pnl_rr"], 4),
  883|                 "avg_rr":  round(stats["pnl_rr"] / n, 4) if n > 0 else 0.0,
  884|             }
  885| 
  886|         dow_wr = {}
  887|         for dow, stats in dow_stats.items():
  888|             n = stats["trades"]
  889|             dow_wr[dow] = {
  890|                 "trades":  n,
  891|                 "win_rate": round(stats["wins"] / n, 4) if n > 0 else 0.0,
  892|                 "pnl_rr":  round(stats["pnl_rr"], 4),
  893|             }
  894| 
  895|         best_hour = max(hour_stats, key=lambda h: hour_stats[h]["pnl_rr"]) \
  896|                     if hour_stats else None
  897|         worst_hour = min(hour_stats, key=lambda h: hour_stats[h]["pnl_rr"]) \
  898|                      if hour_stats else None
  899| 
  900|         # Best and worst trades
  901|         best  = max(trades, key=lambda t: t.pnl_rr_net)
  902|         worst = min(trades, key=lambda t: t.pnl_rr_net)
  903| 
  904|         return {
  905|             "session_breakdown":     session_wr,
  906|             "day_of_week_breakdown": dow_wr,
  907|             "best_hour_utc":         best_hour,
  908|             "worst_hour_utc":        worst_hour,
  909|             "rolling_win_rate":      regime,
  910|             "loss_clustering_score": round(clustering_score, 4),
  911|             "score_outcome_corr":    round(score_corr, 4),
  912|             "best_trade": {
  913|                 "id": best.trade_id, "rr": best.pnl_rr_net,
  914|                 "session": best.session, "opened_at": best.opened_at.isoformat() if best.opened_at else "",
  915|             },
  916|             "worst_trade": {
  917|                 "id": worst.trade_id, "rr": worst.pnl_rr_net,
  918|                 "session": worst.session, "opened_at": worst.opened_at.isoformat() if worst.opened_at else "",
  919|             },
  920|             "cost_analysis": {
  921|                 "total_slippage_pips": round(sum(t.slippage_pips for t in trades), 2),
  922|                 "total_spread_pips":   round(sum(t.spread_pips   for t in trades), 2),
  923|                 "avg_cost_per_trade":  round(
  924|                     (sum(t.slippage_pips + t.spread_pips for t in trades)) / len(trades), 2
  925|                 ),
  926|                 "raw_vs_net_pnl_rr_delta": round(
  927|                     sum(t.pnl_rr_raw for t in trades) - sum(t.pnl_rr_net for t in trades), 4
  928|                 ),
  929|             },
  930|         }

### runtime.backtest_v2:DistributionAnalyser._rolling_win_rate  (src/runtime/backtest_v2.py:932-940)
  932|     def _rolling_win_rate(self, trades: list[TradeRecord], window: int) -> list[float]:
  933|         if len(trades) < window:
  934|             return []
  935|         rates = []
  936|         for i in range(window, len(trades) + 1):
  937|             window_trades = trades[i - window:i]
  938|             wr = sum(1 for t in window_trades if t.is_winner) / window
  939|             rates.append(round(wr, 3))
  940|         return rates

### runtime.backtest_v2:DistributionAnalyser._clustering_score  (src/runtime/backtest_v2.py:942-954)
  942|     def _clustering_score(self, loss_indices: list[int], total: int) -> float:
  943|         """
  944|         0.0 = losses perfectly spread. 1.0 = all losses clustered together.
  945|         Uses average gap between consecutive losses vs expected gap.
  946|         """
  947|         if len(loss_indices) < 2 or total == 0:
  948|             return 0.0
  949|         gaps = [loss_indices[i+1] - loss_indices[i] for i in range(len(loss_indices)-1)]
  950|         expected_gap = total / max(len(loss_indices), 1)
  951|         avg_gap = sum(gaps) / len(gaps)
  952|         # Score 0 when avg_gap == expected_gap, approaches 1 when avg_gap << expected_gap
  953|         score = max(0.0, 1.0 - avg_gap / expected_gap) if expected_gap > 0 else 0.0
  954|         return min(score, 1.0)

### runtime.backtest_v2:DistributionAnalyser._score_outcome_correlation  (src/runtime/backtest_v2.py:956-970)
  956|     def _score_outcome_correlation(self, trades: list[TradeRecord]) -> float:
  957|         """Pearson correlation between risk_score and pnl_rr_net."""
  958|         if len(trades) < 3:
  959|             return 0.0
  960|         scores   = [t.risk_score for t in trades]
  961|         outcomes = [t.pnl_rr_net for t in trades]
  962|         n = len(scores)
  963|         mean_s = sum(scores) / n
  964|         mean_o = sum(outcomes) / n
  965|         cov  = sum((s - mean_s) * (o - mean_o) for s, o in zip(scores, outcomes)) / n
  966|         std_s = math.sqrt(sum((s - mean_s)**2 for s in scores) / n)
  967|         std_o = math.sqrt(sum((o - mean_o)**2 for o in outcomes) / n)
  968|         if std_s == 0 or std_o == 0:
  969|             return 0.0
  970|         return cov / (std_s * std_o)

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


============================== PACKET A-0258 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0258 (tier A) - root runtime.backtest_v2:MetricsEngine.compute
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MetricsEngine.compute -> MetricsEngine._roi_block -> MetricsEngine._attach_goal_report -> MetricsEngine._max_dd_rr -> MetricsEngine._streaks -> MetricsEngine._metrics_v2_block -> _planned_rr -> _v2_mean
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:MetricsEngine.compute  (src/runtime/backtest_v2.py:1726-1785)
 1726|     def compute(
 1727|         self, journal: TradeJournal, capital: CapitalCurve,
 1728|         total_candles: int, state_counts: dict, gap_resets: int,
 1729|         htf_candles_per_range: int = 0, htf_clock_basis: str = "count",
 1730|         htf_reset_exempt_sweep: bool = False,
 1731|         sl_anchor: str = "displacement",
 1732|         session_window_basis: str = "broker_static",
 1733|         target_policy: str = "fixed_r",
 1734|         trade_ttl_candles: Optional[int] = None,
 1735|         entry_semantics: str = "approval_bar_legacy",
 1736|         retest_stop_guard: bool = False,
 1737|     ) -> BacktestMetrics:
 1738|         trades = journal.closed
 1739|         m = BacktestMetrics(instrument=self.instrument)
 1740|         m.total_candles    = total_candles
 1741|         m.gap_resets       = gap_resets
 1742|         m.htf_candles_per_range = htf_candles_per_range   # [G3]
 1743|         m.htf_clock_basis       = htf_clock_basis         # [G3]
 1744|         m.htf_reset_exempt_sweep = htf_reset_exempt_sweep  # [K23 F4]
 1745|         m.sl_anchor              = sl_anchor               # [K23 F3]
 1746|         m.session_window_basis   = session_window_basis    # [K23 F2]
 1747|         m.target_policy          = target_policy           # [STORY-83.11]
 1748|         m.trade_ttl_candles      = trade_ttl_candles       # [STORY-83.11]
 1749|         m.entry_semantics        = entry_semantics         # [entry-chain 2026-10-01]
 1750|         m.retest_stop_guard      = retest_stop_guard       # [entry-chain 2026-10-01]
 1751|         m.approved_trades  = len(trades)
 1752|         m.rejected_trades  = len(journal.rejections)
 1753|         m.total_setups     = m.approved_trades + m.rejected_trades
 1754|         m.state_distribution = dict(state_counts)
 1755|         for r in journal.rejections:
 1756|             m.rejection_reasons[r.reason] += 1
 1757|         m.capital_curve = capital.to_dict()
 1758|         m.funnel_counts = dict(state_counts)   # CRT-state funnel for sweep attribution
 1759| 
 1760|         if not trades:
 1761|             self._roi_block(m, trades, capital, total_candles)   # ROI on zero-trade run
 1762|             return m
 1763| 
 1764|         m.wins           = sum(1 for t in trades if t.pnl_rr_net > 0)
 1765|         m.losses         = sum(1 for t in trades if t.pnl_rr_net <= 0)
 1766|         # A partial-TP close is reported as "TP1_<final>" (TP1_TP2, TP1_BE_STOP, ...) once the TP1
 1767|         # partial is actually booked, so TP1 was reached for every TP1_* reason.
 1768|         m.tp1_hits       = sum(1 for t in trades
 1769|                                if t.exit_reason in ("TP1", "TP2") or t.exit_reason.startswith("TP1_"))
 1770|         m.tp2_hits       = sum(1 for t in trades if t.exit_reason in ("TP2", "TP1_TP2"))
 1771|         m.total_pnl_rr_raw = sum(t.pnl_rr_raw for t in trades)
 1772|         m.total_pnl_rr_net = sum(t.pnl_rr_net for t in trades)
 1773|         m.avg_trade_duration = sum(t.duration_candles for t in trades) / len(trades)
 1774|         m.max_drawdown_rr = self._max_dd_rr([t.pnl_rr_net for t in trades])
 1775|         m.max_drawdown_pct = capital.max_drawdown_pct
 1776|         m.max_win_streak, m.max_loss_streak = self._streaks([t.pnl_rr_net > 0 for t in trades])
 1777| 
 1778|         for t in trades:
 1779|             if t.opened_at:
 1780|                 m.monthly_pnl[t.opened_at.strftime("%Y-%m")] += t.pnl_rr_net
 1781| 
 1782|         m.distribution = self.dist.analyse(trades)  # [G5]
 1783|         self._roi_block(m, trades, capital, total_candles)   # ROI / returns telemetry
 1784|         self._metrics_v2_block(m, trades)                    # [Metrics V2 — Layer B]
 1785|         return m

### runtime.backtest_v2:MetricsEngine._roi_block  (src/runtime/backtest_v2.py:1787-1820)
 1787|     def _roi_block(self, m: BacktestMetrics, trades: list,
 1788|                    cap: "CapitalCurve", total_candles: int) -> None:
 1789|         """Post-hoc ROI / returns telemetry. Additive, measure-only — never gated.
 1790| 
 1791|         Reads only t.pnl_rr_net per trade. PF uses gross win / |gross loss| in R;
 1792|         when there are no losses the inf-sentinel is used. annualized_return_pct is
 1793|         span-aware (M15 candles → years), so IS/OOS rates are comparable.
 1794|         """
 1795|         m.gross_win_rr  = sum(t.pnl_rr_net for t in trades if t.pnl_rr_net > 0)
 1796|         m.gross_loss_rr = sum(t.pnl_rr_net for t in trades if t.pnl_rr_net <= 0)  # ≤0
 1797|         if m.gross_loss_rr < 0:
 1798|             m.profit_factor = round(m.gross_win_rr / abs(m.gross_loss_rr), 4)
 1799|         else:
 1800|             m.profit_factor = _ROI_DEFAULTS["profit_factor_inf_sentinel"]
 1801| 
 1802|         m.total_return_pct = cap.total_return_pct
 1803|         max_dd = cap.max_drawdown_pct
 1804|         m.return_to_max_dd = round(m.total_return_pct / max_dd, 6) if max_dd > 0 else 0.0
 1805| 
 1806|         # span-aware CAGR: years = total_candles × 15 min / minutes-in-a-year
 1807|         years = (total_candles * 15) / (365 * 24 * 60) if total_candles > 0 else 0.0
 1808|         if years > 0 and (1.0 + m.total_return_pct) > 0:
 1809|             m.annualized_return_pct = (1.0 + m.total_return_pct) ** (1.0 / years) - 1.0
 1810|         else:
 1811|             m.annualized_return_pct = 0.0
 1812| 
 1813|         # span-derived trade frequency (Goal Layer): trades / calendar-month & week
 1814|         months = years * 12.0
 1815|         weeks  = (total_candles * 15) / (7 * 24 * 60) if total_candles > 0 else 0.0
 1816|         m.trades_per_month = round(m.approved_trades / months, 6) if months > 0 else 0.0
 1817|         m.trades_per_week  = round(m.approved_trades / weeks, 6) if weeks > 0 else 0.0
 1818| 
 1819|         # ── Goal Layer telemetry (additive, measure-only — never gates here) ──────
 1820|         self._attach_goal_report(m)

### runtime.backtest_v2:MetricsEngine._attach_goal_report  (src/runtime/backtest_v2.py:1885-1904)
 1885|     def _attach_goal_report(self, m: BacktestMetrics) -> None:
 1886|         """Compare measured metrics against the active GoalSpec and attach the
 1887|         report to `m.distribution["goal_report"]`. Measure-only: enforcement (if
 1888|         ever) lives in the promotion authority, never in this hot path. Failure to
 1889|         load/evaluate is non-blocking — telemetry must never break a backtest."""
 1890|         try:
 1891|             from config_layer.goal_validator import GoalValidator
 1892|             report = GoalValidator.evaluate({
 1893|                 "trades_per_month": m.trades_per_month,
 1894|                 "win_rate":         m.win_rate,
 1895|                 "max_drawdown_pct": m.max_drawdown_pct,
 1896|                 "expectancy_r":     m.avg_rr_net,   # realized E[R] in R units
 1897|                 # [Metrics V2 — Phase 5] avg_rr bound = REALIZED avg RR (avg_rr_net),
 1898|                 # the meaningful outcome. avg_planned_rr is emitted as advisory
 1899|                 # telemetry in distribution['metrics_v2'].rr, NOT a goal bound.
 1900|                 "avg_rr":           m.avg_rr_net,
 1901|             })
 1902|             m.distribution["goal_report"] = report.to_dict()
 1903|         except Exception as exc:   # pragma: no cover - telemetry must never block
 1904|             bt_log.warning("Goal report attach failed (non-blocking): %s", exc)

### runtime.backtest_v2:MetricsEngine._max_dd_rr  (src/runtime/backtest_v2.py:1906-1912)
 1906|     def _max_dd_rr(self, pnl: list[float]) -> float:
 1907|         eq = peak = dd = 0.0
 1908|         for p in pnl:
 1909|             eq += p
 1910|             peak = max(peak, eq)
 1911|             dd = max(dd, peak - eq)
 1912|         return dd

### runtime.backtest_v2:MetricsEngine._streaks  (src/runtime/backtest_v2.py:1914-1920)
 1914|     def _streaks(self, wins: list[bool]) -> tuple[int, int]:
 1915|         mw = ml = cw = cl = 0
 1916|         for w in wins:
 1917|             if w: cw += 1; cl = 0
 1918|             else: cl += 1; cw = 0
 1919|             mw = max(mw, cw); ml = max(ml, cl)
 1920|         return mw, ml

### runtime.backtest_v2:MetricsEngine._metrics_v2_block  (src/runtime/backtest_v2.py:1822-1883)
 1822|     def _metrics_v2_block(self, m: BacktestMetrics, trades: list) -> None:
 1823|         """[Metrics V2 — Layer B] Aggregate RR / concentration / distribution /
 1824|         survival / efficiency telemetry from the closed-trade ledger. Additive,
 1825|         measure-only (mirrors _roi_block). Stored at m.distribution['metrics_v2']
 1826|         so the hot-loop dataclass stays lean (decision 5). Reproduced independently
 1827|         by metrics_oracle.metrics_v2_block for the parity gate."""
 1828|         if not trades:
 1829|             return
 1830|         rrs       = [t.pnl_rr_net for t in trades]
 1831|         planned   = [v for v in (_planned_rr(t) for t in trades) if v is not None]
 1832|         durations = [t.duration_candles for t in trades]
 1833|         # per-session counts (group by the trade's recorded session label)
 1834|         sessions: dict = defaultdict(int)
 1835|         for t in trades:
 1836|             sessions[t.session or "UNKNOWN"] += 1
 1837|         # survival / efficiency from the Layer-A path stats
 1838|         captures  = [t.path.capture_ratio for t in trades if t.path.capture_ratio is not None]
 1839|         givebacks = [t.path.giveback for t in trades if t.path.giveback is not None]
 1840|         time_eff  = [t.path.time_efficiency for t in trades if t.path.time_efficiency is not None]
 1841|         adv_eff   = [t.path.adverse_efficiency for t in trades if t.path.adverse_efficiency is not None]
 1842|         btp       = [t.path.bars_to_peak for t in trades]
 1843|         mfe_rrs   = [t.path.mfe_rr for t in trades]
 1844|         mae_rrs   = [t.path.mae_rr for t in trades]
 1845| 
 1846|         def _r(x):
 1847|             return None if x is None else round(x, 6)
 1848| 
 1849|         m.distribution["metrics_v2"] = {
 1850|             "rr": {
 1851|                 "avg_realized_rr": _r(_v2_mean(rrs)),
 1852|                 "avg_planned_rr":  _r(_v2_mean(planned)),
 1853|                 "median_rr":       _r(_v2_percentile(rrs, 50)),
 1854|                 "rr_p10":          _r(_v2_percentile(rrs, 10)),
 1855|                 "rr_p50":          _r(_v2_percentile(rrs, 50)),
 1856|                 "rr_p90":          _r(_v2_percentile(rrs, 90)),
 1857|             },
 1858|             "concentration": {
 1859|                 "largest_winner_rr": _r(max((r for r in rrs if r > 0), default=0.0)),
 1860|                 "largest_loser_rr":  _r(min((r for r in rrs if r <= 0), default=0.0)),
 1861|                 "top5_win_contribution_pct": _r(_top_n_contribution_pct(rrs, 5)),
 1862|             },
 1863|             "distribution": {
 1864|                 "trades_per_week":    m.trades_per_week,
 1865|                 "trades_per_month":   m.trades_per_month,
 1866|                 "trades_per_session": dict(sessions),
 1867|                 "median_duration":    _r(_v2_percentile(durations, 50)),
 1868|             },
 1869|             "survival": {
 1870|                 "median_capture_ratio": _r(_v2_percentile(captures, 50)),
 1871|                 "median_giveback":      _r(_v2_percentile(givebacks, 50)),
 1872|                 "median_bars_to_peak":  _r(_v2_percentile(btp, 50)),
 1873|                 "mfe_rr_p50": _r(_v2_percentile(mfe_rrs, 50)),
 1874|                 "mfe_rr_p90": _r(_v2_percentile(mfe_rrs, 90)),
 1875|                 "mae_rr_p50": _r(_v2_percentile(mae_rrs, 50)),
 1876|                 "mae_rr_p90": _r(_v2_percentile(mae_rrs, 90)),
 1877|             },
 1878|             "efficiency": {
 1879|                 "median_time_efficiency":    _r(_v2_percentile(time_eff, 50)),
 1880|                 "time_efficiency_p90":       _r(_v2_percentile(time_eff, 90)),
 1881|                 "median_adverse_efficiency": _r(_v2_percentile(adv_eff, 50)),
 1882|             },
 1883|         }

### runtime.backtest_v2:_planned_rr  (src/runtime/backtest_v2.py:1703-1709)
 1703| def _planned_rr(t) -> Optional[float]:
 1704|     """Planned reward:risk from the entry/SL/TP1 geometry (direction-agnostic via
 1705|     abs). None when the risk leg is degenerate."""
 1706|     risk = abs(t.entry_price_raw - t.sl_price)
 1707|     if risk <= 0:
 1708|         return None
 1709|     return abs(t.tp1_price - t.entry_price_raw) / risk
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:DistributionAnalyser.analyse  src/runtime/backtest_v2.py:836  `def analyse(self, trades: list[TradeRecord]) -> dict:`
- runtime.backtest_v2:_v2_percentile  src/runtime/backtest_v2.py:1614  `def _v2_percentile(xs: list[float], p: float) -> Optional[float]:`
- runtime.backtest_v2:_top_n_contribution_pct  src/runtime/backtest_v2.py:1712  `def _top_n_contribution_pct(rrs: list[float], n: int = 5) -> Optional[float]:`  - Share of GROSS winning R contributed by the top-n winners (concentration).
TRIVIAL (omitted, <= 4 lines): _v2_mean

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


============================== PACKET A-0259 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0259 (tier A) - root runtime.backtest_v2:BacktestRunner.run
- Intended behaviour (spec):
  [runtime.backtest_v2] (authority: CLAUDE.md 1, 4 (no lookahead), 6.5 (no silent config defaults); F-056, F-058, F-103)
  - Streams candle-by-candle; a feature builder that peeks ahead is a defect (no lookahead).
  - Behavioural knobs come from strict reads of the active config; a missing key/section must raise, never fall back to a literal (F-056, F-058).
  - Backtest reaches CRT/ParentCRT/HTFState but never ExecutionPlannerV1_2 or UltronRiskGate (F-103).
  - The engine gate (4-engine fusion) is enabled by backtest.engine_gate_enabled (strict-required key); env var is an override that must warn on disagreement (F-058).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReportWriter._folder_stem -> _corpus_range_from_csv [i] -> BacktestRunner._build_bar_structure_emitter [i] -> BarStructureEmitter.__init__ -> BarStructureEmitter._write_manifest -> corpus_sha256 -> BacktestRunner._bar_structure_config_hash -> BacktestRunner._build_construction_trace_emitter [i]
- Called from: runtime.backtest_v2:BacktestRunner._build_bar_clock_bridge, runtime.backtest_v2:BacktestRunner._build_layer_trace_emitter, runtime.backtest_v2:BacktestRunner.run, runtime.backtest_v2:ReportWriter.__init__, runtime.backtest_v2:ReportWriter.finalize_folder
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-056: `backtest_v2` had three trade-affecting constants declared in NO config — one was a config illusion (read-then-discarded); all three now dec
- F-057: CRTConfig resolution split-brain on the programmatic entry path — RESOLVED: `crt_config is None` now routes through the governed loader with
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### runtime.backtest_v2:ReportWriter._folder_stem  (src/runtime/backtest_v2.py:1986-2008)
 1986|     def _folder_stem(run_id: str, instrument: str,
 1987|                      walked_range: tuple[str, str] | tuple[datetime, datetime] | None = None,
 1988|                      config_descriptor: str = "") -> str:
 1989|         """One deterministic folder-name recipe: `run_<UTC>_<INSTR>` + optional
 1990|         `__<start8>..<end8>` + optional `_<config_descriptor>`.
 1991| 
 1992|         `walked_range` is the post-walk first/last candle (datetime or "YYYY-MM-DD HH:MM:SS",
 1993|         date8-normalized by slicing [:10] then stripping "-"). None or falsy → no range suffix
 1994|         (legacy base shape, e.g. run_20260916_172925_XAUUSD_<cfg_descriptor>). This is what
 1995|         `finalize_folder()` feeds; it is NOT a pre-walk CSV estimate — that lives in the manifest
 1996|         as `corpus_file_bounds` only.
 1997| 
 1998|         e.g. run_20260916_172925_XAUUSD__20240522..20260521_v2_htfcrt_2026_08_3ca7549e
 1999|         """
 2000|         stem = f"{run_id}_{instrument}"
 2001|         if walked_range and all(walked_range):
 2002|             _s = str(walked_range[0])[:10].replace("-", "")
 2003|             _e = str(walked_range[1])[:10].replace("-", "")
 2004|             if _s and _e:
 2005|                 stem += f"__{_s}..{_e}"
 2006|         if config_descriptor:
 2007|             stem += f"_{config_descriptor}"
 2008|         return stem

### runtime.backtest_v2:_corpus_range_from_csv  (src/runtime/backtest_v2.py:1923-1941)
 1923| def _corpus_range_from_csv(filepath: Optional[str]) -> Optional[tuple[str, str]]:
 1924|     """[CH-run-identity-range-folder-manifest] First/last `timestamp` cell of the corpus CSV.
 1925| 
 1926|     Cheap two-row read (header + first data row; last row found by scanning backwards from
 1927|     EOF), so the run folder can carry the corpus range BEFORE the candle walk starts. The
 1928|     summary-level `corpus_start/end` come from the ACTUAL walked candles; this is the
 1929|     pre-walk estimate for folder naming. Returns None on any problem (no path, unreadable,
 1930|     no timestamp header) — callers fall back to the old unsuffixed folder name.
 1931|     """
 1932|     if not filepath:
 1933|         return None
 1934|     try:
 1935|         # CH-corpus-ssot (2026-10-08): the range is a property of the authoritative corpus.
 1936|         from data_ingestion.corpus_store import load as _load_corpus
 1937| 
 1938|         c = _load_corpus(filepath, sequence_check=False)
 1939|         return (c.start, c.end) if c.start and c.end else None
 1940|     except Exception:  # noqa: BLE001 — fail-open: old unsuffixed folder on any problem
 1941|         return None

### runtime.backtest_v2:BacktestRunner._build_bar_structure_emitter  (src/runtime/backtest_v2.py:2667-2745)
 2667|     def _build_bar_structure_emitter(self, run_id: str, total_candles: Optional[int] = None):
 2668|         """Construct the per-bar snapshot emitter, or None when it is not enabled.
 2669| 
 2670|         Returns None on ANY problem (section absent, disabled, or construction error) after
 2671|         logging. v2_htfcrt_2026_08 has no `bar_structure_snapshot` section at all, so None is
 2672|         the normal path for every config that predates v3.
 2673|         """
 2674|         try:
 2675|             from runtime.bar_structure_snapshot import (
 2676|                 BarStructureEmitter,
 2677|                 SnapshotConfig,
 2678|                 corpus_sha256,
 2679|             )
 2680| 
 2681|             cfg = SnapshotConfig.from_prod_config()
 2682|             if cfg is None:
 2683|                 return None
 2684| 
 2685|             from config_layer.production_config import get_prod_section
 2686|             from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, SCHEMA_VERSION
 2687| 
 2688|             # Live Run Trace: the manifest carries the resolved config + corpus row count so the
 2689|             # UI has schema and config before the first bar. Only built when per_run_dir is on.
 2690|             _manifest_extra = None
 2691|             if cfg.per_run_dir:
 2692|                 try:
 2693|                     from config_layer.production_config import get_full_config_dict
 2694|                     _resolved = get_full_config_dict()
 2695|                 except Exception:  # noqa: BLE001
 2696|                     _resolved = None
 2697|                 _manifest_extra = {
 2698|                     "config": _resolved,
 2699|                     # every bar the loop will walk (warmup included) -- the progress denominator
 2700|                     "corpus_rows": (int(total_candles) if total_candles else None),
 2701|                     "feature_rows": (len(self.feature_ts_to_idx) if self.feature_ts_to_idx else None),
 2702|                 }
 2703| 
 2704|             fp = get_prod_section("feature_pipeline")
 2705|             try:
 2706|                 parent = get_prod_section("parent_crt")
 2707|             except (RuntimeError, KeyError):
 2708|                 parent = {}
 2709|             obj_gate = parent.get("objective_gate", {}) or {}
 2710| 
 2711|             emitter = BarStructureEmitter(
 2712|                 cfg,
 2713|                 run_id=run_id,
 2714|                 instrument=self.cfg.instrument,
 2715|                 timeframe="M15",
 2716|                 corpus_path=str(self.csv_path or ""),
 2717|                 # A missing corpus (the programmatic no-CSV path) is recorded as the literal
 2718|                 # sentinel rather than an empty string, so a record can never LOOK identified
 2719|                 # while carrying no corpus binding.
 2720|                 corpus_hash=(corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"),
 2721|                 config_version=PROD_VERSION,
 2722|                 config_hash=self._bar_structure_config_hash(),
 2723|                 swing_window=int(fp["swing_window"]),
 2724|                 smc_max_window=int(fp["smc_max_window"]),
 2725|                 timestamp_basis="canonical_utc",
 2726|                 objective_gate_enabled=bool(obj_gate.get("enabled", False)),
 2727|                 objective_gate_mode=str(obj_gate.get("mode", "")),
 2728|                 parent_timeframe=parent.get("timeframe"),
 2729|                 htf_thresholds=parent.get("htf_state"),
 2730|                 feature_schema_version=SCHEMA_VERSION,
 2731|                 feature_schema_hash=SCHEMA_HASH,
 2732|                 feature_names=(tuple(CANONICAL_FEATURES) if cfg.include_features else None),
 2733|                 manifest_extra=_manifest_extra,
 2734|             )
 2735|             self.log.info(
 2736|                 "BarStructureSnapshot ENABLED (observation only) | schema=%s | -> %s",
 2737|                 cfg.schema_version, emitter.path,
 2738|             )
 2739|             return emitter
 2740|         except Exception as exc:  # noqa: BLE001
 2741|             self.log.warning(
 2742|                 "BarStructureSnapshot disabled (construction failed, backtest unaffected): %s",
 2743|                 exc,
 2744|             )
 2745|             return None

### runtime.bar_structure_snapshot:BarStructureEmitter.__init__  (src/runtime/bar_structure_snapshot.py:298-381)
  298|     def __init__(
  299|         self,
  300|         cfg: SnapshotConfig,
  301|         *,
  302|         run_id: str,
  303|         instrument: str,
  304|         timeframe: str,
  305|         corpus_path: str,
  306|         corpus_hash: str,
  307|         config_version: str,
  308|         config_hash: str,
  309|         swing_window: int,
  310|         smc_max_window: int,
  311|         timestamp_basis: str,
  312|         objective_gate_enabled: bool,
  313|         objective_gate_mode: str,
  314|         parent_timeframe: Optional[str],
  315|         htf_thresholds: Optional[dict],
  316|         feature_schema_version: str,
  317|         feature_schema_hash: str,
  318|         feature_names: Optional[tuple] = None,
  319|         manifest_extra: Optional[dict] = None,
  320|     ) -> None:
  321|         self.cfg = cfg
  322|         self._k = int(swing_window)
  323|         self._max_window = int(smc_max_window)
  324|         self._window: list = []
  325|         from features.market_calendar import calendar_for_instrument
  326|         # bars are canonical UTC; the D1 grid follows the INSTRUMENT's market calendar
  327|         self._d1 = ParentCandleBuilder("D1", keep=2, calendar=calendar_for_instrument(instrument))
  328|         self._buffer: list = []
  329|         self._rows = 0
  330|         self._feature_names = tuple(feature_names) if feature_names else ()
  331|         if cfg.include_features and not self._feature_names:
  332|             raise ValueError("families.features is on but no feature_names were supplied")
  333|         if cfg.per_run_dir:
  334|             self._run_dir: Optional[Path] = Path(cfg.output_dir) / run_id
  335|             self._path = self._run_dir / f"{instrument}{cfg.filename_suffix}"
  336|         else:
  337|             self._run_dir = None
  338|             self._path = Path(cfg.output_dir) / f"{instrument}{cfg.filename_suffix}"
  339|         self._identity = OrderedDict(
  340|             [
  341|                 ("schema_version", cfg.schema_version),
  342|                 ("run_id", run_id),
  343|                 ("instrument", instrument),
  344|                 ("timeframe", timeframe),
  345|                 ("corpus_path", corpus_path),
  346|                 ("corpus_sha256", corpus_hash),
  347|                 ("config_version", config_version),
  348|                 ("config_hash", config_hash),
  349|                 ("feature_schema_version", feature_schema_version),
  350|                 ("feature_schema_hash", feature_schema_hash),
  351|             ]
  352|         )
  353|         self._timestamp_basis = timestamp_basis
  354|         self._objective_gate_enabled = objective_gate_enabled
  355|         self._objective_gate_mode = objective_gate_mode
  356|         self._parent_timeframe = parent_timeframe
  357|         self._htf_thresholds = htf_thresholds
  358|         self._parent_closed_this_bar = False
  359|         self._manifest: Optional[dict] = None
  360|         if self._run_dir is not None:
  361|             from datetime import datetime, timezone
  362|             self._manifest = {
  363|                 "manifest_version": "1.0.0",
  364|                 "emitted_by": EMITTED_BY,
  365|                 "status": "running",
  366|                 "started_at": datetime.now(timezone.utc).isoformat(),
  367|                 "finished_at": None,
  368|                 "rows": 0,
  369|                 "jsonl": self._path.name,
  370|                 "identity": dict(self._identity),
  371|                 "feature_schema": {
  372|                     "version": feature_schema_version,
  373|                     "hash": feature_schema_hash,
  374|                     "names": list(self._feature_names),
  375|                 },
  376|                 "features_in_rows": bool(cfg.include_features),
  377|                 "parquet": None,
  378|             }
  379|             if manifest_extra:
  380|                 self._manifest.update(manifest_extra)
  381|             self._write_manifest()

### runtime.bar_structure_snapshot:BarStructureEmitter._write_manifest  (src/runtime/bar_structure_snapshot.py:383-417)
  383|     def _write_manifest(self) -> None:
  384|         """Atomic replace so a live reader never sees a half-written manifest.
  385| 
  386|         BUG FOUND 2026-09-28 (RUNTIME, full-corpus run): `Path.replace` onto an existing
  387|         destination can raise `PermissionError: [WinError 5]` on Windows when a concurrent
  388|         reader (the run-trace UI polling `/api/run_trace/meta`, an AV scanner, an indexer) has
  389|         the destination open at that instant -- POSIX's atomic-rename-over-an-open-file
  390|         guarantee does not hold there. That exception propagated out of `emit()` -> `_write()`
  391|         and killed the whole backtest: an observation sidecar took the real run down with it,
  392|         the exact failure this module's own docstring says must never happen. Retried with a
  393|         short backoff (transient locks clear in well under a second); if it still fails, the
  394|         manifest write is skipped for this flush and retried on the NEXT one -- the JSONL rows
  395|         (the actual data) are never affected, only the small summary manifest a live reader
  396|         polls. Never raises.
  397|         """
  398|         if self._run_dir is None or self._manifest is None:
  399|             return
  400|         try:
  401|             self._run_dir.mkdir(parents=True, exist_ok=True)
  402|             tmp = self._run_dir / "manifest.json.tmp"
  403|             tmp.write_text(json.dumps(self._manifest, indent=2, ensure_ascii=False, default=str),
  404|                            encoding="utf-8")
  405|             import time as _time
  406|             last_exc = None
  407|             for attempt in range(5):
  408|                 try:
  409|                     tmp.replace(self._run_dir / "manifest.json")
  410|                     return
  411|                 except OSError as exc:  # WinError 5 (locked by a reader) and friends
  412|                     last_exc = exc
  413|                     _time.sleep(0.05 * (attempt + 1))
  414|             logger.warning("run-trace manifest write skipped this flush (%s): %s",
  415|                           self._run_dir.name, last_exc)
  416|         except Exception as exc:  # noqa: BLE001 -- observation must never break the real run
  417|             logger.warning("run-trace manifest write failed (%s): %s", self._run_dir.name, exc)

### runtime.bar_structure_snapshot:corpus_sha256  (src/runtime/bar_structure_snapshot.py:216-222)
  216| def corpus_sha256(path: "Path | str") -> str:
  217|     """SHA-256 of the corpus, so a record can never be silently re-attributed to a different
  218|     corpus. CH-corpus-ssot (2026-10-08): taken from the corpus SSOT (`corpus_store.load`), the
  219|     same object the run's CandleLoader consumed — never a separate file read."""
  220|     from data_ingestion.corpus_store import corpus_sha256 as _ssot_sha256
  221| 
  222|     return _ssot_sha256(path)

### runtime.backtest_v2:BacktestRunner._bar_structure_config_hash  (src/runtime/backtest_v2.py:2747-2753)
 2747|     def _bar_structure_config_hash(self) -> str:
 2748|         from config_layer.production_config import get_full_config_dict
 2749| 
 2750|         try:
 2751|             return str(get_full_config_dict().get("config_hash", ""))
 2752|         except Exception:  # noqa: BLE001
 2753|             return ""

### runtime.backtest_v2:BacktestRunner._build_construction_trace_emitter  (src/runtime/backtest_v2.py:2878-2918)
 2878|     def _build_construction_trace_emitter(self, run_id: str):
 2879|         """Construct the engine-vs-ontology dual-construction trace emitter, or None.
 2880| 
 2881|         Mirrors `_build_bar_structure_emitter`'s discipline exactly: returns None on ANY
 2882|         problem (section absent, disabled, construction error) after logging, and never lets
 2883|         an observation sidecar take the backtest down with it.
 2884|         """
 2885|         try:
 2886|             from runtime.crt_construction_trace import ConstructionTraceConfig, ConstructionTraceEmitter
 2887|             from runtime.bar_structure_snapshot import corpus_sha256
 2888| 
 2889|             cfg = ConstructionTraceConfig.from_prod_config()
 2890|             if cfg is None:
 2891|                 return None
 2892| 
 2893|             import yaml as _yaml
 2894|             with open(cfg.ontology_source, encoding="utf-8") as _fh:
 2895|                 _ontology_version = _yaml.safe_load(_fh).get("version")
 2896| 
 2897|             emitter = ConstructionTraceEmitter(
 2898|                 cfg,
 2899|                 run_id=run_id,
 2900|                 instrument=self.cfg.instrument,
 2901|                 timeframe="M15",
 2902|                 corpus_path=str(self.csv_path or ""),
 2903|                 corpus_hash=(corpus_sha256(self.csv_path) if self.csv_path else "NO_CORPUS_FILE"),
 2904|                 config_version=PROD_VERSION,
 2905|                 config_hash=self._bar_structure_config_hash(),
 2906|                 ontology_version=_ontology_version,
 2907|             )
 2908|             self.log.info(
 2909|                 "CRTConstructionTrace ENABLED (observation only) | schema=%s | -> %s",
 2910|                 cfg.schema_version, emitter.path,
 2911|             )
 2912|             return emitter
 2913|         except Exception as exc:  # noqa: BLE001
 2914|             self.log.warning(
 2915|                 "CRTConstructionTrace disabled (construction failed, backtest unaffected): %s",
 2916|                 exc,
 2917|             )
 2918|             return None
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.parent_candle:ParentCandleBuilder.__init__  src/features/parent_candle.py:70  `def __init__(self, rule: str, keep: int = 1, calendar=None):`
- features.market_calendar:calendar_for_instrument  src/features/market_calendar.py:107  `def calendar_for_instrument(symbol: Optional[str]) -> CalendarSpec:`
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
- data_ingestion.corpus_store:corpus_sha256  src/data_ingestion/corpus_store.py:839  `def corpus_sha256(path: "str | Path", instrument: str = "") -> str:`  - sha256 of the authoritative corpus for `path` (SSOT; never a separate file read).
- runtime.crt_construction_trace:ConstructionTraceEmitter.__init__  src/runtime/crt_construction_trace.py:220  `def __init__(`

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


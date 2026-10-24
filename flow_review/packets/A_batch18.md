
============================== PACKET A-0110 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0110 (tier A) - root core.types:assert_approve_before_order
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_approve_before_order -> assert_engine_runner_output [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.types:assert_approve_before_order  (src/core/types.py:113-122)
  113| def assert_approve_before_order(gate_result: Dict[str, Any]) -> None:
  114|     """
  115|     Call this immediately before any MT5Bridge.place_order() invocation.
  116|     Raises SpineContractError if gate_result does not carry APPROVE.
  117|     """
  118|     if gate_result.get("decision") != "APPROVE":
  119|         raise SpineContractError(
  120|             f"MT5Bridge.place_order() called without UltronRiskGate APPROVE. "
  121|             f"gate_result['decision'] = {gate_result.get('decision')!r}"
  122|         )

### core.types:assert_engine_runner_output  (src/core/types.py:125-131)
  125| def assert_engine_runner_output(result: Dict[str, Any]) -> None:
  126|     """Lightweight sanity check that a dict looks like EngineRunnerOutput."""
  127|     decision = result.get("decision", "")
  128|     if decision not in ("execute", "reject"):
  129|         raise SpineContractError(
  130|             f"EngineRunnerOutput.decision must be 'execute' or 'reject', got {decision!r}"
  131|         )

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


============================== PACKET A-0111 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0111 (tier A) - root core.ultron_live_adapter:LivePortfolioState.to_ultron_dict
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LivePortfolioState.to_ultron_dict -> UltronLiveAdapter.state [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.ultron_live_adapter:LivePortfolioState.to_ultron_dict  (src/core/ultron_live_adapter.py:40-48)
   40|     def to_ultron_dict(self) -> dict[str, Any]:
   41|         return {
   42|             "account_balance": float(self.account_balance),
   43|             "total_open_risk_pct": float(self.total_open_risk_pct),
   44|             "trades_today": int(self.trades_today),
   45|             "daily_loss_pct": float(self.daily_loss_pct),
   46|             "open_positions": int(self.open_positions),
   47|             "positions": {k: True for k in self.positions},
   48|         }
TRIVIAL (omitted, <= 4 lines): UltronLiveAdapter.state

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


============================== PACKET A-0112 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0112 (tier A) - root core.ultron_risk_gate:UltronRiskGate.is_tripped
- Intended behaviour (spec):
  [core.ultron_risk_gate] (authority: CLAUDE.md 1, F-048, F-082, F-111)
  - Final position approval; returns a structured APPROVE/REJECT.
  - Owns cost-taxed min_rr_ratio, evaluated after the planner's SL/TP (economic RR).
  - Percent-unit convention: `_pct` here is a PERCENT (backtest/portfolio_validation use a fraction) - mixing the two is a defect (F-111).
  - Spread/slippage tax keys are optional and only act when > 0 (F-082).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UltronRiskGate.is_tripped -> UltronRiskGate._load_ks_state -> UltronRiskGate.reset_kill_switch [i]
- Called from: core.ultron_risk_gate:UltronRiskGate.__init__, scripts.research.live_path_replay:_replay
KNOWN (already recorded - do NOT re-report these):
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### core.ultron_risk_gate:UltronRiskGate._load_ks_state  (src/core/ultron_risk_gate.py:174-182)
  174|     def _load_ks_state(self) -> bool:
  175|         """Read persisted kill-switch flag from disk.  Fail-open: returns False."""
  176|         try:
  177|             if _KS_STATE_PATH.exists():
  178|                 state = json.loads(_KS_STATE_PATH.read_text(encoding="utf-8"))
  179|                 return bool(state.get("tripped", False))
  180|         except Exception:
  181|             pass
  182|         return False

### core.ultron_risk_gate:UltronRiskGate.reset_kill_switch  (src/core/ultron_risk_gate.py:203-213)
  203|     def reset_kill_switch(self) -> None:
  204|         """
  205|         Clear the persisted kill-switch state — operator admin action.
  206| 
  207|         Call this at the start of a new trading day or after manual review
  208|         confirms the risk condition has been resolved.  The gate will resume
  209|         approving trades on the next evaluate() call after reset.
  210|         """
  211|         self._kill_switch_tripped = False
  212|         self._save_ks_state(False, reason="reset_by_operator")
  213|         logger.warning("UltronRiskGate: kill switch reset by operator call.")
STUBS (callees outside this flow - signature + first docstring line only)
- core.ultron_risk_gate:UltronRiskGate._save_ks_state  src/core/ultron_risk_gate.py:184  `def _save_ks_state(self, tripped: bool, reason: str = "") -> None:`  - Atomically persist kill-switch state.  Fail-open: never raises.
TRIVIAL (omitted, <= 4 lines): UltronRiskGate.is_tripped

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


============================== PACKET A-0113 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0113 (tier A) - root core.ultron_risk_gate:UltronRiskGate.evaluate
- Intended behaviour (spec):
  [core.ultron_risk_gate] (authority: CLAUDE.md 1, F-048, F-082, F-111)
  - Final position approval; returns a structured APPROVE/REJECT.
  - Owns cost-taxed min_rr_ratio, evaluated after the planner's SL/TP (economic RR).
  - Percent-unit convention: `_pct` here is a PERCENT (backtest/portfolio_validation use a fraction) - mixing the two is a defect (F-111).
  - Spread/slippage tax keys are optional and only act when > 0 (F-082).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UltronRiskGate.evaluate -> UltronRiskGate._reject -> UltronRiskGate._save_ks_state -> instrument_spec -> size_trade_lots -> floor_to_lot_step
- Called from: core.position_sizing:has_instrument_spec, core.ultron_risk_gate:UltronRiskGate.reset_kill_switch, runtime.backtest_v2:CapitalCurve.__init__, runtime.backtest_v2:CapitalCurve.position_size, runtime.live_engine_hook:HookedLiveEngine.process
KNOWN (already recorded - do NOT re-report these):
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-115: Every strategy sized and placed stops from the CLOSE-RELATIVE `atr` as if it were a price distance, and rounded lots to nearest instead of f

CODE (only these functions are under review; STUBS are context only)
### core.ultron_risk_gate:UltronRiskGate.evaluate  (src/core/ultron_risk_gate.py:217-495)
  217|     def evaluate(
  218|         self,
  219|         trade: dict[str, Any],
  220|         portfolio_state: dict[str, Any],
  221|     ) -> dict[str, Any]:
  222|         """
  223|         Evaluate a trade plan against portfolio risk constraints.
  224| 
  225|         Parameters
  226|         ----------
  227|         trade : dict
  228|             Output from ExecutionPlannerV1_2.plan() with decision == "execute".
  229|             Required keys:
  230|                 execution_id, entry_price, stop_loss, rr_ratio, risk_percent,
  231|                 expires_at, position_size_hint (may be None).
  232|         portfolio_state : dict
  233|             Current portfolio snapshot.
  234|             Required keys:
  235|                 account_balance (float)   — total account balance in base currency
  236|                 total_open_risk_pct (float) — sum of risk% for all open positions
  237|                 trades_today (int)        — count of trades taken today
  238|                 daily_loss_pct (float)    — realized loss today as % of balance
  239|                 open_positions (int)      — number of currently open positions
  240| 
  241|         Returns
  242|         -------
  243|         dict with keys:
  244|             decision           : "approve" | "reject"
  245|             execution_id       : str
  246|             final_position_size: float  (BROKER LOTS; 0.0 on reject)
  247|             risk_reason        : str
  248|             portfolio_state    : dict with updated total_risk and open_positions
  249|         """
  250|         # ── Gate disabled (backtest / testing bypass) ────────────────────────
  251|         if self.config["disabled"]:
  252|             logger.info("UltronRiskGate: DISABLED — pass-through (no risk checks applied)")
  253|             # The pass-through size is a per-trade value: absent -> REJECT, never 0.0.
  254|             _missing_size = missing_keys(trade, ("position_size",))
  255|             if _missing_size:
  256|                 return self._reject(trade, missing_reason("trade", _missing_size), portfolio_state)
  257|             return {
  258|                 "decision": "approve",
  259|                 "risk_reason": "gate_disabled",
  260|                 "execution_id": trade.get("execution_id", "UNKNOWN"),
  261|                 "final_position_size": float(trade["position_size"]),
  262|                 "portfolio_state": portfolio_state,
  263|             }
  264| 
  265|         execution_id = trade.get("execution_id", "UNKNOWN")
  266| 
  267|         # ── Check 0: Persisted kill-switch state (FRAG-1 fix) ────────────────
  268|         # Guards against callers that reset daily_loss_pct between calls to
  269|         # bypass the stateless Check 4.  The flag is cleared only via
  270|         # reset_kill_switch() — an explicit operator action.
  271|         if self._kill_switch_tripped:
  272|             logger.warning(
  273|                 "UltronRiskGate: kill switch ACTIVE (persisted) — "
  274|                 "blocking execution_id=%s. Call reset_kill_switch() to re-enable.",
  275|                 execution_id,
  276|             )
  277|             return self._reject(trade, "kill_switch_active", portfolio_state)
  278| 
  279|         # ── Check 0b: per-trade payload completeness (EPIC-84 STORY-84.2) ────
  280|         # A value the trade or portfolio snapshot must carry is never substituted by a
  281|         # literal: the trade is REJECTED with a named reason; the engine keeps running.
  282|         _missing_trade = missing_keys(trade, self._REQUIRED_TRADE_KEYS)
  283|         if _missing_trade:
  284|             return self._reject(trade, missing_reason("trade", _missing_trade), portfolio_state)
  285|         _missing_ps = missing_keys(portfolio_state, self._REQUIRED_PORTFOLIO_KEYS)
  286|         if _missing_ps:
  287|             return self._reject(
  288|                 trade, missing_reason("portfolio_state", _missing_ps), portfolio_state,
  289|             )
  290| 
  291|         # ── Check 1: TTL ─────────────────────────────────────────────────────
  292|         expires_at_raw = trade.get("expires_at")
  293|         if expires_at_raw:
  294|             try:
  295|                 expires_at = datetime.fromisoformat(str(expires_at_raw))
  296|                 # Make timezone-aware if naive
  297|                 if expires_at.tzinfo is None:
  298|                     expires_at = expires_at.replace(tzinfo=timezone.utc)
  299|                 now = datetime.now(timezone.utc)
  300|                 if now > expires_at:
  301|                     return self._reject(trade, "expired_signal", portfolio_state)
  302|             except (ValueError, TypeError):
  303|                 # Malformed timestamp — treat as expired for safety
  304|                 return self._reject(trade, "malformed_expires_at", portfolio_state)
  305| 
  306|         # ── Check 2: RR floor (with spread+slippage tax) ────────────────────
  307|         rr_ratio   = float(trade["rr_ratio"])
  308|         min_rr     = float(self.config["min_rr_ratio"])
  309|         # Execution cost tax: deduct spread+slippage as a fraction of sl_distance.
  310|         # Only applied when both pip_size > 0 and cost pips > 0.
  311|         spread_pips   = float(self.config["spread_pips"])
  312|         slippage_pips = float(self.config["slippage_pips"])
  313|         pip_size      = float(self.config["pip_size"])
  314|         total_cost_pips = spread_pips + slippage_pips
  315|         if total_cost_pips > 0 and pip_size > 0:
  316|             entry = float(trade["entry_price"])
  317|             sl    = float(trade["stop_loss"])
  318|             sl_distance = abs(entry - sl)
  319|             if sl_distance > 0:
  320|                 cost_as_rr_fraction = (total_cost_pips * pip_size) / sl_distance
  321|                 rr_ratio = max(0.0, rr_ratio - cost_as_rr_fraction)
  322|         if rr_ratio < min_rr:
  323|             return self._reject(trade, "rr_too_low_after_costs", portfolio_state)
  324| 
  325|         # ── Check 2.5: Per-symbol duplicate position guard (FRAG-2) ──────────
  326|         # Only enforced when the caller populates portfolio_state["positions"].
  327|         # Legacy callers that omit "positions" are unaffected (empty dict = skip).
  328|         instrument = trade.get("symbol", trade.get("instrument", ""))
  329|         if instrument:
  330|             open_pos_map = portfolio_state.get("positions", {})
  331|             if open_pos_map.get(instrument):
  332|                 logger.warning(
  333|                     "UltronRiskGate: position already open for %s — "
  334|                     "rejecting duplicate (FRAG-2).", instrument,
  335|                 )
  336|                 return self._reject(trade, "position_already_open", portfolio_state)
  337| 
  338|         # ── Check 3: Daily trade limit ────────────────────────────────────────
  339|         trades_today = int(portfolio_state["trades_today"])
  340|         if trades_today >= int(self.config["max_trades_per_day"]):
  341|             return self._reject(trade, "daily_limit", portfolio_state)
  342| 
  343|         # ── Check 4: Kill switch (daily loss) ────────────────────────────────
  344|         daily_loss = float(portfolio_state["daily_loss_pct"])
  345|         if daily_loss >= float(self.config["max_daily_loss_pct"]):
  346|             # FRAG-1: persist flag so subsequent calls are blocked even if the
  347|             # caller resets daily_loss_pct to 0.  Cleared only by reset_kill_switch().
  348|             self._kill_switch_tripped = True
  349|             self._save_ks_state(
  350|                 True,
  351|                 reason=(
  352|                     f"daily_loss_pct={daily_loss:.2f}% >= "
  353|                     f"max_daily_loss_pct={self.config['max_daily_loss_pct']}%"
  354|                 ),
  355|             )
  356|             logger.error(
  357|                 "UltronRiskGate: kill switch TRIPPED — daily_loss=%.2f%% >= limit=%.2f%%. "
  358|                 "State persisted to %s. Call reset_kill_switch() to re-enable.",
  359|                 daily_loss, float(self.config["max_daily_loss_pct"]), _KS_STATE_PATH,
  360|             )
  361|             return self._reject(trade, "kill_switch", portfolio_state)
  362| 
  363|         # ── Check 5: Portfolio exposure cap ──────────────────────────────────
  364|         open_risk = float(portfolio_state["total_open_risk_pct"])
  365|         risk_percent = float(trade["risk_percent"])
  366|         max_risk_trade = float(self.config["max_risk_per_trade_pct"])
  367|         # Cap the allowed risk to max per-trade limit
  368|         allowed_risk = min(risk_percent, max_risk_trade)
  369| 
  370|         max_portfolio = float(self.config["max_portfolio_risk_pct"])
  371|         if open_risk + allowed_risk > max_portfolio:
  372|             return self._reject(trade, "over_exposure", portfolio_state)
  373| 
  374|         # ── Check 6: Valid SL distance ────────────────────────────────────────
  375|         entry = float(trade["entry_price"])
  376|         sl = float(trade["stop_loss"])
  377|         risk_per_unit = abs(entry - sl)
  378|         if risk_per_unit == 0.0:
  379|             return self._reject(trade, "invalid_sl_distance", portfolio_state)
  380| 
  381|         # ── Check 6b: Minimum SL distance enforcement (FRAG-6) ───────────────
  382|         # Prevents trades where the SL is so tight that spread + slippage
  383|         # would consume the entire risk distance.  Only enforced when
  384|         # min_sl_pips > 0 and pip_size > 0 (0.0 = disabled, backtest default).
  385|         min_sl_pips = float(self.config["min_sl_pips"])
  386|         if min_sl_pips > 0 and pip_size > 0:
  387|             sl_pips = risk_per_unit / pip_size
  388|             # Effective minimum: the larger of min_sl_pips and 2× spread
  389|             min_from_spread = spread_pips * 2.0
  390|             effective_min_sl_pips = max(min_sl_pips, min_from_spread)
  391|             if sl_pips < effective_min_sl_pips:
  392|                 logger.warning(
  393|                     "UltronRiskGate: SL too tight — sl_pips=%.2f < effective_min=%.2f "
  394|                     "(min_sl_pips=%.2f, spread×2=%.2f). Rejecting (FRAG-6).",
  395|                     sl_pips, effective_min_sl_pips, min_sl_pips, min_from_spread,
  396|                 )
  397|                 return self._reject(trade, "sl_distance_too_tight", portfolio_state)
  398| 
  399|         # ── Check 7: Position sizing (final, in BROKER LOTS) ──────────────────
  400|         # D11 (2026-09-30): the risk budget is in the DEPOSIT currency (INR). It is
  401|         # converted USD-side, turned into instrument units and then into LOTS by the
  402|         # ONE shared bridge — the same function the live hook's position_size_hint and
  403|         # the backtest CapitalCurve call. A budget that cannot buy the broker's
  404|         # minimum lot REJECTS this trade; it is never rounded up.
  405|         balance = float(portfolio_state["account_balance"])   # INR (deposit currency)
  406|         risk_capital_inr = balance * (allowed_risk / 100.0)
  407|         if risk_capital_inr <= 0:
  408|             return self._reject(trade, "position_size_zero", portfolio_state)
  409| 
  410|         # `missing_keys` only checks key PRESENCE — self._usd_inr_rate/_instrument_specs
  411|         # are always present as attributes (possibly None/{}), so it would never catch
  412|         # an unconfigured gate and Check 7 would crash on float(None) below instead of
  413|         # rejecting. Check the actual sizing-context values directly.
  414|         missing_sizing = [
  415|             name for name, value in (
  416|                 ("usd_inr_rate", self._usd_inr_rate),
  417|                 ("instrument_specs", self._instrument_specs),
  418|             ) if not value
  419|         ]
  420|         if missing_sizing:
  421|             return self._reject(
  422|                 trade, missing_reason("sizing", missing_sizing), portfolio_state,
  423|             )
  424|         instrument = str(trade.get("symbol", trade.get("instrument", "")))
  425|         try:
  426|             spec = instrument_spec(
  427|                 self._instrument_specs, instrument, consumer="UltronRiskGate",
  428|             )
  429|         except (ConfigKeyMissingError, TypeError) as exc:
  430|             # An undeclared instrument fails CLOSED: a size is never guessed from a
  431|             # missing contract spec (F-110). Reason names the exact key.
  432|             logger.error(
  433|                 "UltronRiskGate: no declared broker contract spec for %r — rejecting "
  434|                 "(sizing is never guessed). %s", instrument, exc,
  435|             )
  436|             keys = list(getattr(exc, "missing", ()) or ()) or [instrument or "<instrument>"]
  437|             return self._reject(trade, missing_reason(SPEC_SECTION, keys), portfolio_state)
  438| 
  439|         lots, size_reason = size_trade_lots(
  440|             risk_capital_inr,
  441|             float(self._usd_inr_rate),
  442|             risk_per_unit,
  443|             float(spec["contract_size"]),
  444|             float(spec["lot_step"]),
  445|             float(spec["lot_min"]),
  446|             float(spec["lot_max"]),
  447|         )
  448|         if lots is None:
  449|             logger.warning(
  450|                 "UltronRiskGate: sizing REJECT (%s) — execution_id=%s instrument=%s "
  451|                 "risk=%.2f INR (=%.4f USD) stop_distance=%.6f contract_size=%s "
  452|                 "lot_min=%s. Below the broker minimum lot is never rounded up.",
  453|                 size_reason, execution_id, instrument, risk_capital_inr,
  454|                 risk_capital_inr / float(self._usd_inr_rate), risk_per_unit,
  455|                 spec["contract_size"], spec["lot_min"],
  456|             )
  457|             return self._reject(
  458|                 trade, size_reason or REASON_SIZE_BELOW_MIN_LOT, portfolio_state,
  459|             )
  460| 
  461|         # A caller-supplied hint is a CEILING — it may only REDUCE the size — and it is
  462|         # denominated in LOTS by the same bridge (live hook: position_size_hint). It is
  463|         # floored onto the broker's step grid here so a sub-step hint can never be
  464|         # rounded UP by the venue's own lot rounding.
  465|         final_size = lots
  466|         hint = trade.get("position_size_hint")
  467|         if hint is not None:
  468|             try:
  469|                 hint = float(hint)
  470|             except (TypeError, ValueError):
  471|                 hint = None
  472|             if hint is not None:
  473|                 if hint <= 0:
  474|                     return self._reject(trade, "position_size_zero", portfolio_state)
  475|                 hint_lots = floor_to_lot_step(hint, float(spec["lot_step"]))
  476|                 if hint_lots < float(spec["lot_min"]):
  477|                     return self._reject(
  478|                         trade, REASON_SIZE_BELOW_MIN_LOT, portfolio_state,
  479|                     )
  480|                 final_size = min(hint_lots, lots)
  481| 
  482|         final_size = round(final_size, 6)
  483| 
  484|         # ── Approve ───────────────────────────────────────────────────────────
  485|         return {
  486|             "decision":            "approve",
  487|             "execution_id":        execution_id,
  488|             "final_position_size": final_size,
  489|             "risk_reason":         "ok",
  490|             "allowed_risk_pct":    allowed_risk,
  491|             "portfolio_state": {
  492|                 "total_risk":     round(open_risk + allowed_risk, 4),
  493|                 "open_positions": int(portfolio_state["open_positions"]),
  494|             },
  495|         }

### core.ultron_risk_gate:UltronRiskGate._reject  (src/core/ultron_risk_gate.py:499-513)
  499|     def _reject(
  500|         self,
  501|         trade: dict[str, Any],
  502|         reason: str,
  503|         portfolio_state: dict[str, Any],
  504|     ) -> dict[str, Any]:
  505|         """Build a standardised REJECT response."""
  506|         return {
  507|             "decision":            "reject",
  508|             "execution_id":        trade.get("execution_id", "UNKNOWN"),
  509|             "final_position_size": 0.0,
  510|             "risk_reason":         reason,
  511|             "allowed_risk_pct":    0.0,
  512|             "portfolio_state":     portfolio_state,
  513|         }

### core.ultron_risk_gate:UltronRiskGate._save_ks_state  (src/core/ultron_risk_gate.py:184-197)
  184|     def _save_ks_state(self, tripped: bool, reason: str = "") -> None:
  185|         """Atomically persist kill-switch state.  Fail-open: never raises."""
  186|         try:
  187|             _KS_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
  188|             state = {
  189|                 "tripped":    tripped,
  190|                 "reason":     reason,
  191|                 "updated_at": datetime.now(timezone.utc).isoformat(),
  192|             }
  193|             tmp = _KS_STATE_PATH.with_suffix(".tmp")
  194|             tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
  195|             os.replace(tmp, _KS_STATE_PATH)
  196|         except Exception as exc:
  197|             logger.warning("UltronRiskGate: kill-switch state persistence failed: %s", exc)

### core.position_sizing:instrument_spec  (src/core/position_sizing.py:143-172)
  143| def instrument_spec(
  144|     instrument_specs: Mapping | None,
  145|     instrument: str,
  146|     *,
  147|     consumer: str = "position_sizing",
  148| ) -> dict[str, Any]:
  149|     """STRICT: the declared broker spec for ``instrument``.
  150| 
  151|     Raises ``ConfigKeyMissingError`` — naming the exact key — when the section is
  152|     absent, the instrument is undeclared, or one of :data:`INSTRUMENT_SPEC_KEYS` is
  153|     missing. There is no default table and no fallback: an undeclared instrument fails
  154|     closed on the live rail, or takes the explicitly-stamped legacy path on the
  155|     backtest rail.
  156|     """
  157|     if not isinstance(instrument_specs, Mapping) or instrument not in instrument_specs:
  158|         raise ConfigKeyMissingError(
  159|             [instrument or "<instrument>"],
  160|             section=SPEC_SECTION, consumer=consumer,
  161|         )
  162|     spec = instrument_specs[instrument]
  163|     if not isinstance(spec, Mapping):
  164|         raise TypeError(
  165|             f"{SPEC_SECTION}.{instrument} must be a mapping, got {type(spec).__name__}"
  166|         )
  167|     missing = [k for k in INSTRUMENT_SPEC_KEYS if k not in spec]
  168|     if missing:
  169|         raise ConfigKeyMissingError(
  170|             [f"{instrument}.{k}" for k in missing], section=SPEC_SECTION, consumer=consumer,
  171|         )
  172|     return {k: spec[k] for k in INSTRUMENT_SPEC_KEYS}

### core.position_sizing:size_trade_lots  (src/core/position_sizing.py:91-140)
   91| def size_trade_lots(
   92|     risk_capital_inr: float,
   93|     usd_inr_rate: float,
   94|     price_risk_distance: float,
   95|     contract_size: float,
   96|     lot_step: float,
   97|     lot_min: float,
   98|     lot_max: float,
   99| ) -> tuple[float | None, str | None]:
  100|     """Convert an INR risk budget into a broker-legal LOT size.
  101| 
  102|     Parameters
  103|     ----------
  104|     risk_capital_inr : float
  105|         Risk budget in the account's DEPOSIT currency (INR). Callers compute it as
  106|         ``balance_inr × risk_percent / 100`` (Ultron, live hook) or
  107|         ``CapitalCurve.current_risk_amount`` (backtest).
  108|     usd_inr_rate : float
  109|         Declared ``capital_management.usd_to_inr_rate``. XAUUSD is USD-quoted, so the
  110|         risk budget must be converted before it faces a USD price distance.
  111|     price_risk_distance : float
  112|         ``|entry - stop_loss|`` in PRICE units, computed BY THE CALLER (this module
  113|         performs no price arithmetic).
  114|     contract_size : float
  115|         Units of the instrument per 1.00 lot (XAUUSD: 100 oz).
  116|     lot_step, lot_min, lot_max : float
  117|         Broker volume grid, minimum and maximum.
  118| 
  119|     Returns
  120|     -------
  121|     (lots, None)   on success — ``lots`` is already on the broker's step grid and
  122|                    clamped to ``lot_max``.
  123|     (None, reason) when the risk budget cannot buy ``lot_min``; the caller REJECTS the
  124|                    trade (reason ``size_below_min_lot``). Callers must never substitute
  125|                    a default size.
  126| 
  127|     Preconditions (owned by the CALLERS' guards)
  128|     -------------------------------------------
  129|     Positive ``usd_inr_rate``, ``price_risk_distance``, ``contract_size`` and
  130|     ``lot_step``. Ultron rejects ``risk_per_unit == 0`` in its Check 6; the live hook
  131|     guards ``risk_dist > 0``; the spec values come from the declared
  132|     ``instrument_specs`` section. Kept out of this function on purpose so that the
  133|     sizing math has exactly two outcomes.
  134|     """
  135|     risk_usd = risk_capital_inr / usd_inr_rate
  136|     size_units = risk_usd / price_risk_distance
  137|     lots = floor_to_lot_step(size_units / contract_size, lot_step)
  138|     if lots < lot_min:
  139|         return (None, REASON_SIZE_BELOW_MIN_LOT)
  140|     return (min(lots, lot_max), None)

### core.position_sizing:floor_to_lot_step  (src/core/position_sizing.py:81-88)
   81| def floor_to_lot_step(lots: float, lot_step: float) -> float:
   82|     """Largest multiple of ``lot_step`` that does not exceed ``lots``.
   83| 
   84|     The broker's volume grid is a floor, never a round: 0.0299 lots at a 0.01 step is
   85|     0.02 lots, NOT 0.03. ``math.floor`` (not ``round``) is load-bearing — ``round``
   86|     would round half-away-from-zero and could risk MORE than the budget.
   87|     """
   88|     return math.floor(lots / lot_step) * lot_step
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`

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


============================== PACKET A-0114 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0114 (tier A) - root core.ultron_risk_gate_wrapper:UltronRiskGateWrapper.evaluate
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UltronRiskGateWrapper.evaluate
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.ultron_risk_gate_wrapper:UltronRiskGateWrapper.evaluate  (src/core/ultron_risk_gate_wrapper.py:92-145)
   92|     def evaluate(
   93|         self,
   94|         trade:           dict[str, Any],
   95|         portfolio_state: dict[str, Any],
   96|         regime:          str = _DEFAULT_REGIME,
   97|     ) -> dict[str, Any]:
   98|         """
   99|         1. Warn (once per session) if regime was not explicitly passed.
  100|         2. Deep-copy trade dict to avoid mutating caller's dict.
  101|         3. Apply regime_factor to risk_percent in the copy.
  102|         4. Unconditionally call self._gate.evaluate() and return its result.
  103|         5. Optionally log scaling decision as structured JSON (debug_mode).
  104| 
  105|         The returned dict is the gate's output verbatim — no fields added,
  106|         removed, or modified.
  107|         """
  108|         # --- Warn on accidental defaults ---
  109|         if regime == _DEFAULT_REGIME and not self._warned_default:
  110|             _LOG.warning(
  111|                 "UltronRiskGateWrapper: regime not explicitly passed — "
  112|                 "defaulting to '%s' (factor=%.2f). "
  113|                 "Check EngineRunner.run() return value for 'regime' key.",
  114|                 _DEFAULT_REGIME,
  115|                 self._factors.get(_DEFAULT_REGIME, 1.0),
  116|             )
  117|             self._warned_default = True
  118| 
  119|         # --- Regime pre-scaling (never mutates caller's dict) ---
  120|         factor       = self._factors.get(regime, 1.0)
  121|         trade_copy   = copy.deepcopy(trade)
  122|         # risk_percent is a per-trade value: when absent it is NOT invented (was 0.0) — the copy
  123|         # is forwarded unchanged and UltronRiskGate REJECTs it with
  124|         # config_key_missing:trade.risk_percent (SR-1: the wrapper has no reject path).
  125|         if "risk_percent" in trade_copy:
  126|             original_risk = float(trade_copy["risk_percent"])
  127|             scaled_risk   = original_risk * factor
  128|             trade_copy["risk_percent"] = scaled_risk
  129|         else:
  130|             original_risk = None
  131|             scaled_risk   = None
  132| 
  133|         # --- Debug logging ---
  134|         if self.debug_mode:
  135|             _LOG.debug(json.dumps({
  136|                 "event":          "risk_gate_pre_scaling",
  137|                 "regime":         regime,
  138|                 "factor":         factor,
  139|                 "original_risk":  original_risk,
  140|                 "scaled_risk":    scaled_risk,
  141|                 "execution_id":   trade.get("execution_id", ""),
  142|             }))
  143| 
  144|         # --- SR-1: Unconditionally delegate to real gate ---
  145|         return self._gate.evaluate(trade_copy, portfolio_state)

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


============================== PACKET A-0119 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0119 (tier A) - root core.engine_runner:EngineRunner.run
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _extract_vector -> _log_zone_debug [i] -> _compute_soft_zone_score [i] -> compute [i] -> compute_scores -> _json_serializable -> missing_keys [i] -> missing_reason [i]
- Called from: core.engine_runner:EngineRunner.run, core.ultron_risk_gate:UltronRiskGate.evaluate, engines.feature_cluster_similarity:run_feature_cluster_similarity, engines.live_engine:LiveEngine.process, engines.live_engine:LiveEngineConfig.from_env
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned

CODE (only these functions are under review; STUBS are context only)
### engines.feature_cluster_similarity:_extract_vector  (src/engines/feature_cluster_similarity.py:181-218)
  181| def _extract_vector(features: dict, feature_order: list | None = None) -> list:
  182|     """Build the scoring vector in the order the ZONE MODEL was trained on.
  183| 
  184|     `feature_order` is the registry's own top-level name list (`models/zone_registry.json`
  185|     -> `feature_order`). When supplied it is AUTHORITATIVE: the vector is assembled by NAME, so a
  186|     schema that reorders or extends `CANONICAL_FEATURE_ORDER` cannot silently misalign the model's
  187|     `mu`/`sigma`. When absent (legacy registries) the ambient canonical order is used, which is only
  188|     safe while the schema is unchanged since training.
  189| 
  190|     SILENT TRUNCATION REMOVED (2026-07-22, schema-v4 safety net). This function used to do:
  191| 
  192|         if len(vector) > CANONICAL_FEATURE_DIM:   # v2.0(35) -> v3.0(38) back-compat
  193|             vector = vector[:CANONICAL_FEATURE_DIM]
  194| 
  195|     i.e. it quietly dropped trailing features and kept scoring. That is a mis-scoring path, not a
  196|     compatibility path: ZoneGate is the only LIVE hard gate (F-041), so on the next schema change it
  197|     would have decided confidently against a misaligned vector with no error and no log at INFO.
  198|     Length mismatch is now a hard ValueError, which `run_feature_cluster_similarity` converts to a BLOCK
  199|     (fail-closed) rather than a pass.
  200|     """
  201|     keys = list(feature_order) if feature_order else CANONICAL_KEYS
  202|     try:
  203|         vector = [float(features[k]) for k in keys]
  204|     except KeyError as exc:
  205|         raise ValueError(
  206|             f"Feature {exc} required by the zone model's feature_order is absent from the "
  207|             f"feature dict — the registry must be remapped or retrained."
  208|         ) from exc
  209|     except (TypeError, ValueError) as exc:
  210|         raise ValueError(f"Feature value coercion failed: {exc}") from exc
  211| 
  212|     expected = len(keys)
  213|     if len(vector) != expected:
  214|         raise ValueError(
  215|             f"Vector length mismatch: expected {expected}, got {len(vector)}. "
  216|             f"Refusing to truncate or pad — a resized vector must be remapped, not trimmed."
  217|         )
  218|     return vector

### engines.feature_cluster_similarity:_log_zone_debug  (src/engines/feature_cluster_similarity.py:61-88)
   61| def _log_zone_debug(
   62|     raw_features: dict,
   63|     zone_debug_config: dict,
   64|     score: float,
   65|     passed: bool,
   66|     threshold: float,
   67|     execution_mode: str,
   68| ) -> None:
   69|     """Log a structured JSON debug record at DEBUG level.
   70| 
   71|     EPIC-84 KEPT (all fields below): zone_debug_config is documented as an
   72|     "optional dict with per-bar debug metadata" (module docstring); this
   73|     function only builds a DEBUG-level log record, never a trading decision —
   74|     absence of any field here is legitimate, not a config-authoring gap.
   75|     """
   76|     record = {
   77|         "price":              float(raw_features.get("close", raw_features.get("price", 0.0))),
   78|         "zones_loaded":       int(zone_debug_config.get("zones_loaded_count", 0)),
   79|         "distance_to_nearest":zone_debug_config.get("distance_to_nearest"),
   80|         "inside_zone":        bool(zone_debug_config.get("inside_zone", False)),
   81|         "zone_strength":      float(zone_debug_config.get("zone_strength", 0.0)),
   82|         "zone_freshness":     float(zone_debug_config.get("zone_freshness", 0.0)),
   83|         "score":              round(score, 4),
   84|         "threshold":          round(threshold, 4),
   85|         "passed":             passed,
   86|         "execution_mode":     execution_mode,
   87|     }
   88|     _debug_logger.debug(json.dumps(record))

### engines.feature_cluster_similarity:_compute_soft_zone_score  (src/engines/feature_cluster_similarity.py:95-114)
   95| def _compute_soft_zone_score(
   96|     raw_features: dict,
   97|     w1: float = 0.5,
   98|     w2: float = 0.3,
   99|     w3: float = 0.2,
  100| ) -> float:
  101|     """
  102|     Soft zone score: Z = w1*exp(-distance) + w2*freshness + w3*strength
  103|     Returns float clamped to [0, 1].
  104| 
  105|     EPIC-84 KEPT: neutral priors (max distance, mid freshness/strength) for
  106|     when zone geometry is unavailable — matches this module's own stated
  107|     "fail-open on registry errors" design (module docstring), not a masked
  108|     required config value.
  109|     """
  110|     distance  = float(raw_features.get("zone_distance",  1.0))
  111|     freshness = float(raw_features.get("zone_freshness", 0.5))
  112|     strength  = float(raw_features.get("zone_strength",  0.5))
  113|     Z = w1 * math.exp(-max(distance, 0.0)) + w2 * freshness + w3 * strength
  114|     return max(0.0, min(1.0, Z))

### engines.crt_engine:compute  (src/engines/crt_engine.py:17-74)
   17| def compute(trade_id: str, features: dict, context: dict) -> dict:
   18|     try:
   19|         _raw_weights = context.get("score_component_weights")
   20|         if _raw_weights is None:
   21|             raise KeyError(
   22|                 "score_component_weights missing from context — PLAN-002 requires explicit HOW weights. "
   23|                 "Callers must pass context={'score_component_weights': [w1,w2,w3,w4]}"
   24|             )
   25|         _score_weights = tuple(_raw_weights)
   26|         # EPIC-84: candles_since_sweep/sweep_detected keep their existing
   27|         # features-then-context lookup priority, but a value absent from BOTH
   28|         # now raises (caught by the except below -> score=0.0 REJECT with the
   29|         # reason) instead of silently assuming 0 / False, matching every
   30|         # other required field in this call which already uses bare indexing.
   31|         if "candles_since_sweep" in features:
   32|             _candles_since_sweep = features["candles_since_sweep"]
   33|         elif "candles_since_sweep" in context:
   34|             _candles_since_sweep = context["candles_since_sweep"]
   35|         else:
   36|             raise KeyError("candles_since_sweep missing from features and context")
   37|         if "sweep_detected" in features:
   38|             _sweep_detected = features["sweep_detected"]
   39|         elif "sweep_detected" in context:
   40|             _sweep_detected = context["sweep_detected"]
   41|         else:
   42|             raise KeyError("sweep_detected missing from features and context")
   43|         result = compute_scores(
   44|             body_ratio=float(features["body_ratio"]),
   45|             move=float(features["disp_strength"]),
   46|             atr=float(features["atr"]),
   47|             retest_depth=float(features["retest_depth"]),
   48|             candles_since_sweep=int(_candles_since_sweep),
   49|             sweep_detected=bool(_sweep_detected),
   50|             double_sweep=bool(features["double_sweep"]),
   51|             score_weights=_score_weights,
   52|         )
   53|         # EPIC-84 KEPT: compute_scores() always returns both "final" and
   54|         # "score" (see engines.scoring_engine.compute_scores) — unreachable
   55|         # default, not a live fallback.
   56|         out = {"score": result.get("final", result.get("score", 0.0))}
   57|     except Exception as e:
   58|         out = {"score": 0.0, "reason": str(e)}
   59| 
   60|     # EPIC-84 KEPT: diagnostic log only, always runs (even after the except
   61|     # branch above, when features may genuinely lack these keys) — must not
   62|     # itself raise on the same malformed input the try/except already REJECTED.
   63|     _log.info(json.dumps(_json_serializable({
   64|         "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
   65|         "id": trade_id,
   66|         "engine": "crt",
   67|         "in": {
   68|             "body_ratio": features.get("body_ratio", 0.0),
   69|             "retest_depth": features.get("retest_depth", 0.0),
   70|             "displacement": features.get("displacement", 0.0),
   71|         },
   72|         "out": out,
   73|     })))
   74|     return out

### engines.scoring_engine:compute_scores  (src/engines/scoring_engine.py:19-61)
   19| def compute_scores(
   20|     body_ratio: float,
   21|     move: float,
   22|     atr: float,
   23|     retest_depth: float,
   24|     candles_since_sweep: int,
   25|     sweep_detected: bool,
   26|     double_sweep: bool,
   27|     lambda_decay: float = 0.05,
   28|     score_weights: tuple = (0.35, 0.25, 0.20, 0.20),
   29| ) -> dict:
   30|     """
   31|     Canonical CRT scoring function.
   32| 
   33|     All sub-scores are bounded to [0, 1]. Decay is applied once.
   34|     score_weights: (sweep, breakout, retest, time) — configurable via crt_engine.score_component_weights.
   35|     """
   36|     # FM-029 disp_strength_atr_rescale (GD-004 closure): the caller passes the FM-020 feature as
   37|     # `move`, so this is a DISTINCT rescaled quantity — resolved via FORMULA_REGISTRY (Phase-3b).
   38|     disp_strength_atr_rescale = _FM_SCORING["FM-029"](move, atr)
   39| 
   40|     if not sweep_detected:
   41|         s_sweep = 0.0
   42|     elif double_sweep:
   43|         s_sweep = 1.0
   44|     else:
   45|         s_sweep = 0.7
   46| 
   47|     s_breakout = 0.5 * min(body_ratio, 1.0) + 0.5 * min(disp_strength_atr_rescale / 2.0, 1.0)
   48|     s_retest = math.exp(-((retest_depth - 0.5) ** 2) / 0.04)
   49|     s_time = math.exp(-lambda_decay * max(0, candles_since_sweep))
   50| 
   51|     w_sweep, w_breakout, w_retest, w_time = score_weights
   52|     s_final = w_sweep * s_sweep + w_breakout * s_breakout + w_retest * s_retest + w_time * s_time
   53| 
   54|     return {
   55|         "sweep": round(s_sweep, 4),
   56|         "breakout": round(s_breakout, 4),
   57|         "retest": round(s_retest, 4),
   58|         "time": round(s_time, 4),
   59|         "final": round(s_final, 4),
   60|         "score": round(s_final, 4),
   61|     }

### engines.crt_engine:_json_serializable  (src/engines/crt_engine.py:77-88)
   77| def _json_serializable(obj):
   78|     if isinstance(obj, np.floating):
   79|         return float(obj)
   80|     if isinstance(obj, np.integer):
   81|         return int(obj)
   82|     if isinstance(obj, np.ndarray):
   83|         return obj.tolist()
   84|     if isinstance(obj, dict):
   85|         return {k: _json_serializable(v) for k, v in obj.items()}
   86|     if isinstance(obj, (list, tuple)):
   87|         return [_json_serializable(i) for i in obj]
   88|     return obj
TRIVIAL (omitted, <= 4 lines): missing_keys, missing_reason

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


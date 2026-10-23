
============================== PACKET C-0120 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0120 (tier C) - root interpreters.reference:NullInterpreter._observe
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): NullInterpreter._observe -> NullInterpreter.explain [i] -> ConstantDirectionInterpreter.__init__ [i] -> ConstantDirectionInterpreter._observe [i] -> ConstantDirectionInterpreter.explain [i] -> MovingAverageCrossInterpreter.__init__ [i] -> MovingAverageCrossInterpreter._observe [i] -> MovingAverageCrossInterpreter.explain [i]
- Called from: scripts.research.qualify_interpreter:_build_interpreter

CODE (only these functions are under review; STUBS are context only)
### interpreters.reference:ConstantDirectionInterpreter.__init__  (src/interpreters/reference.py:47-54)
   47|     def __init__(self, direction: Direction = Direction.LONG, *, cadence: int = 5,
   48|                  sl_atr_mult: float = 1.0, tp_atr_mult: float = 2.0, atr_period: int = 14):
   49|         self.direction = direction
   50|         self.cadence = max(1, int(cadence))
   51|         self.sl_atr_mult = float(sl_atr_mult)
   52|         self.tp_atr_mult = float(tp_atr_mult)
   53|         self.atr_period = int(atr_period)
   54|         self.name = f"const_{direction.value.lower()}"

### interpreters.reference:ConstantDirectionInterpreter._observe  (src/interpreters/reference.py:56-76)
   56|     def _observe(self, window: Sequence[Candle], features: dict,
   57|                  ctx: dict) -> Tuple[list[InterpreterEvent], float]:
   58|         bar = window[-1]
   59|         idx = getattr(bar, "index", None)
   60|         if idx is None or idx % self.cadence != 0:
   61|             return [], 0.0          # non-directional silence between cadence bars
   62|         a = atr(window, self.atr_period)
   63|         if a <= 0:
   64|             a = 1.0                 # degenerate window → unit ATR (still a valid trade geometry)
   65|         ev = InterpreterEvent(
   66|             kind=EventKind.BREAKOUT,
   67|             confidence=1.0,
   68|             strength=0.5,
   69|             direction=self.direction,
   70|             entry=bar.close,
   71|             sl_atr_mult=self.sl_atr_mult,
   72|             tp_atr_mult=self.tp_atr_mult,
   73|             atr=a,
   74|             meta={"cadence": self.cadence},
   75|         )
   76|         return [ev], 1.0

### interpreters.reference:ConstantDirectionInterpreter.explain  (src/interpreters/reference.py:78-83)
   78|     def explain(self) -> dict:
   79|         return {
   80|             "observation": f"constant {self.direction.value} breakout every {self.cadence} bars",
   81|             "reasoning": "control interpreter — no economic edge claimed",
   82|             "unknowns": [],
   83|         }

### interpreters.reference:MovingAverageCrossInterpreter.__init__  (src/interpreters/reference.py:107-119)
  107|     def __init__(self, *, fast_period: int = 10, slow_period: int = 30,
  108|                  sl_atr_mult: float = 1.0, tp_atr_mult: float = 2.0, atr_period: int = 14):
  109|         if fast_period >= slow_period:
  110|             raise ValueError("fast_period must be < slow_period")
  111|         self.fast_period = int(fast_period)
  112|         self.slow_period = int(slow_period)
  113|         self.sl_atr_mult = float(sl_atr_mult)
  114|         self.tp_atr_mult = float(tp_atr_mult)
  115|         self.atr_period = int(atr_period)
  116|         self.name = f"ma_cross_{fast_period}_{slow_period}"
  117|         self._last_explain: dict = {
  118|             "observation": "no cross yet", "reasoning": "", "unknowns": [],
  119|         }

### interpreters.reference:MovingAverageCrossInterpreter._observe  (src/interpreters/reference.py:121-162)
  121|     def _observe(self, window: Sequence[Candle], features: dict,
  122|                  ctx: dict) -> Tuple[list[InterpreterEvent], float]:
  123|         # Need the slow window on BOTH the current and previous bar to detect a cross.
  124|         if len(window) < self.slow_period + 1:
  125|             return [], 0.0
  126| 
  127|         prev_fast = sma(window[:-1], self.fast_period)
  128|         prev_slow = sma(window[:-1], self.slow_period)
  129|         cur_fast = sma(window, self.fast_period)
  130|         cur_slow = sma(window, self.slow_period)
  131| 
  132|         crossed_up = prev_fast <= prev_slow and cur_fast > cur_slow
  133|         crossed_down = prev_fast >= prev_slow and cur_fast < cur_slow
  134|         if not (crossed_up or crossed_down):
  135|             return [], 0.0
  136| 
  137|         bar = window[-1]
  138|         a = atr(window, self.atr_period)
  139|         if a <= 0:
  140|             a = 1.0
  141|         sep = abs(cur_fast - cur_slow) / a          # MA separation in ATR units
  142|         conf = min(sep, 1.0)                          # bounded ∈ [0,1]
  143|         direction = Direction.LONG if crossed_up else Direction.SHORT
  144|         self._last_explain = {
  145|             "observation": f"{'up' if crossed_up else 'down'} cross "
  146|                            f"(fast={cur_fast:.6f} slow={cur_slow:.6f})",
  147|             "reasoning": f"SMA{self.fast_period} crossed "
  148|                          f"{'above' if crossed_up else 'below'} SMA{self.slow_period}",
  149|             "unknowns": [],
  150|         }
  151|         ev = InterpreterEvent(
  152|             kind=EventKind.BREAKOUT,
  153|             confidence=conf,
  154|             strength=conf,                           # for a MA cross, separation ⇒ both
  155|             direction=direction,
  156|             entry=bar.close,
  157|             sl_atr_mult=self.sl_atr_mult,
  158|             tp_atr_mult=self.tp_atr_mult,
  159|             atr=a,
  160|             meta={"fast": cur_fast, "slow": cur_slow, "sep_atr": sep},
  161|         )
  162|         return [ev], conf
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- research.indicators:sma  src/research/indicators.py:31  `def sma(window: Sequence, period: int, field: str = "close") -> float:`  - Simple moving average of `field` over the last `period` bars. 0.0 if empty.
TRIVIAL (omitted, <= 4 lines): NullInterpreter._observe, NullInterpreter.explain, MovingAverageCrossInterpreter.explain

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
interpreters.contract.InterpreterEvent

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


============================== PACKET C-0121 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0121 (tier C) - root interpreters.regime_observer:RegimeLabeler.label_at
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RegimeLabeler.label_at -> MarkovRegimeForecaster.forecast_series [i] -> RegimeObserver.__init__ [i] -> RegimeObserver._observe [i] -> RegimeObserver.explain [i]
- Called from: research.hypotheses.weekly_sweep_reversal:WeeklySweepReversal.detect, scripts.research.qualify_regime_transition:_predicted_series
KNOWN (already recorded - do NOT re-report these):
- F-030: Contemporaneous volatility-regime LEVEL conditioning is economically non-consumable in spot directional architectures
- F-043: A forward Markov P^H regime-transition forecast is REDUNDANT with the current vol level and persistence — Program 4b CLOSED

CODE (only these functions are under review; STUBS are context only)
### interpreters.regime_observer:RegimeObserver._observe  (src/interpreters/regime_observer.py:220-238)
  220|     def _observe(self, window, features, ctx):
  221|         bars = list(window)
  222|         atrs = self._labeler._trailing_atr(bars)
  223|         if atrs.size == 0 or not np.any(atrs > 0.0):
  224|             ev = InterpreterEvent(kind=EventKind.OBSERVATION, confidence=0.0, strength=0.0,
  225|                                   meta={"regime": "UNKNOWN"})
  226|             return [ev], 0.0
  227|         av = float(atrs[-1])
  228|         pos_atrs = atrs[atrs > 0.0]
  229|         lo = float(np.percentile(pos_atrs, _LOW_PCT))
  230|         hi = float(np.percentile(pos_atrs, _HIGH_PCT))
  231|         regime = "C" if av <= lo else ("N" if av <= hi else "E")
  232|         span = max(float(pos_atrs.max()) - float(pos_atrs.min()), 1e-12)
  233|         strength = min(1.0, max(0.0, (av - float(pos_atrs.min())) / span))
  234|         # Confidence: full only once the configured trailing window is available.
  235|         confidence = 1.0 if atrs.size >= self._labeler.tercile_window else 0.5
  236|         ev = InterpreterEvent(kind=EventKind.OBSERVATION, confidence=confidence,
  237|                               strength=strength, meta={"regime": regime})
  238|         return [ev], confidence

### interpreters.regime_observer:RegimeObserver.explain  (src/interpreters/regime_observer.py:240-245)
  240|     def explain(self) -> dict:
  241|         return {
  242|             "observation": "volatility-regime classification (C/N/E) from trailing ATR terciles",
  243|             "reasoning": "non-directional; trailing-window only (no global-rank lookahead)",
  244|             "unknowns": ["whether the regime is economically consumable by a directional strategy"],
  245|         }
STUBS (callees outside this flow - signature + first docstring line only)
- interpreters.regime_observer:RegimeLabeler.label_series  src/interpreters/regime_observer.py:73  `def label_series(self, candles: Sequence) -> list[str | None]:`  - Label every bar by absolute index. `None` where the trailing window is not yet
- interpreters.regime_observer:MarkovRegimeForecaster._forecast_and_confidence  src/interpreters/regime_observer.py:136  `def _forecast_and_confidence(`
- interpreters.regime_observer:RegimeLabeler._trailing_atr  src/interpreters/regime_observer.py:58  `def _trailing_atr(self, candles: Sequence) -> np.ndarray:`  - ATR at each bar i (i in [0, n)), each from a trailing window only.
TRIVIAL (omitted, <= 4 lines): RegimeLabeler.label_at, MarkovRegimeForecaster.forecast_series, RegimeObserver.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
interpreters.contract.InterpreterEvent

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


============================== PACKET C-0122 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0122 (tier C) - root interpreters.regime_observer:MarkovRegimeForecaster.confidence_series
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarkovRegimeForecaster.confidence_series -> MarkovRegimeForecaster._forecast_and_confidence -> MarkovRegimeForecaster._labeler -> RegimeLabeler.label_series [i] -> RegimeLabeler._trailing_atr
- Called from: interpreters.regime_observer:MarkovRegimeForecaster.forecast_series, interpreters.regime_observer:RegimeLabeler.label_at, interpreters.regime_observer:RegimeObserver._observe, scripts.research.build_bar_matrix:build_bar_matrix, scripts.research.qualify_regime_conditioning:_label_series
KNOWN (already recorded - do NOT re-report these):
- F-030: Contemporaneous volatility-regime LEVEL conditioning is economically non-consumable in spot directional architectures
- F-043: A forward Markov P^H regime-transition forecast is REDUNDANT with the current vol level and persistence — Program 4b CLOSED

CODE (only these functions are under review; STUBS are context only)
### interpreters.regime_observer:MarkovRegimeForecaster._forecast_and_confidence  (src/interpreters/regime_observer.py:136-174)
  136|     def _forecast_and_confidence(
  137|         self, candles: Sequence
  138|     ) -> tuple[list[str | None], list[float | None]]:
  139|         states = self._labeler().label_series(candles)
  140|         n = len(states)
  141|         idx = {g: i for i, g in enumerate(REGIMES)}
  142|         k = len(REGIMES)
  143|         forecasts: list[str | None] = [None] * n
  144|         confidences: list[float | None] = [None] * n
  145| 
  146|         counts = np.zeros((k, k), dtype=float)
  147|         window: deque[tuple[int, int]] = deque()   # trailing completed (from_idx, to_idx) pairs
  148| 
  149|         for t in range(n):
  150|             if t >= 1:
  151|                 a, b = states[t - 1], states[t]     # the transition (t-1 -> t) just completed
  152|                 if a is not None and b is not None:
  153|                     ai, bi = idx[a], idx[b]
  154|                     window.append((ai, bi))
  155|                     counts[ai, bi] += 1.0
  156|                     if len(window) > self.w_markov:
  157|                         oa, ob = window.popleft()
  158|                         counts[oa, ob] -= 1.0
  159| 
  160|             if states[t] is None or not window:
  161|                 continue    # unlabeled current state, or no completed transition observed yet
  162| 
  163|             row_sums = counts.sum(axis=1, keepdims=True)
  164|             matrix = np.full((k, k), 1.0 / k, dtype=float)
  165|             np.divide(counts, row_sums, out=matrix, where=row_sums > 0)
  166|             p_h = np.linalg.matrix_power(matrix, self.h)
  167| 
  168|             v_t = np.zeros(k, dtype=float)
  169|             v_t[idx[states[t]]] = 1.0
  170|             projected = v_t @ p_h
  171|             best = int(np.argmax(projected))
  172|             forecasts[t] = REGIMES[best]
  173|             confidences[t] = float(projected[best])
  174|         return forecasts, confidences

### interpreters.regime_observer:RegimeLabeler.label_series  (src/interpreters/regime_observer.py:73-93)
   73|     def label_series(self, candles: Sequence) -> list[str | None]:
   74|         """Label every bar by absolute index. `None` where the trailing window is not yet
   75|         full (those bars are excluded from all cells AND from the unconditioned baseline).
   76| 
   77|         At bar i: terciles are computed over atr[i-tercile_window+1 : i+1] (trailing only),
   78|         then atr[i] is classified C/N/E. Strictly no-lookahead — only past+current bars."""
   79|         atrs = self._trailing_atr(candles)
   80|         n = atrs.size
   81|         labels: list[str | None] = [None] * n
   82|         w = self.tercile_window
   83|         for i in range(n):
   84|             if i + 1 < w:
   85|                 continue                       # trailing window not yet full
   86|             window = atrs[i - w + 1: i + 1]
   87|             av = float(atrs[i])
   88|             if av <= 0.0 or not np.any(window > 0.0):
   89|                 continue                       # degenerate / flat — leave unlabeled
   90|             lo = float(np.percentile(window, _LOW_PCT))
   91|             hi = float(np.percentile(window, _HIGH_PCT))
   92|             labels[i] = "C" if av <= lo else ("N" if av <= hi else "E")
   93|         return labels

### interpreters.regime_observer:RegimeLabeler._trailing_atr  (src/interpreters/regime_observer.py:58-71)
   58|     def _trailing_atr(self, candles: Sequence) -> np.ndarray:
   59|         """ATR at each bar i (i in [0, n)), each from a trailing window only.
   60| 
   61|         Mirrors `process_characterization.atr_series` (which starts at i=1); here we
   62|         keep a full-length array aligned 1:1 with candle index so a lookup by
   63|         `signal.entry_index` is direct. atr[0] is 0.0 (no prior bar)."""
   64|         bars = list(candles)
   65|         n = len(bars)
   66|         if n == 0:
   67|             return np.empty(0, dtype=float)
   68|         out = np.zeros(n, dtype=float)
   69|         for i in range(1, n):
   70|             out[i] = atr(bars[max(0, i - self.atr_period): i + 1], self.atr_period)
   71|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): MarkovRegimeForecaster.confidence_series, MarkovRegimeForecaster._labeler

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


============================== PACKET C-0202 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0202 (tier C) - root uat.kill_switch:KillSwitch.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): KillSwitch.from_prod_config -> KillSwitch.is_tripped [i] -> KillSwitch.reset [i] -> KillSwitch._save_state -> KillSwitch.status_dict [i]
- Called from: uat.kill_switch:KillSwitch.register_trade

CODE (only these functions are under review; STUBS are context only)
### uat.kill_switch:KillSwitch.from_prod_config  (src/uat/kill_switch.py:92-99)
   92|     def from_prod_config(cls) -> "KillSwitch":
   93|         uat_cfg = get_prod_section("uat")
   94|         cfg = require_section(uat_cfg, "kill_switch", consumer="KillSwitch")
   95|         return cls(
   96|             daily_limit_inr  = float(require(cfg, "daily_loss_limit_inr", section_name="uat.kill_switch", consumer="kill_switch")),
   97|             weekly_limit_inr = float(require(cfg, "weekly_loss_limit_inr", section_name="uat.kill_switch", consumer="kill_switch")),
   98|             state_file       = Path(require(cfg, "state_file", section_name="uat.kill_switch", consumer="kill_switch")),
   99|         )

### uat.kill_switch:KillSwitch.reset  (src/uat/kill_switch.py:165-174)
  165|     def reset(self) -> None:
  166|         """
  167|         Operator reset — clears trip state but preserves loss accumulators.
  168|         Must be called explicitly; never auto-resets.
  169|         """
  170|         self._state["tripped"]     = False
  171|         self._state["trip_reason"] = ""
  172|         self._state["trip_ts"]     = ""
  173|         self._save_state()
  174|         logger.info("KillSwitch manually reset by operator.")

### uat.kill_switch:KillSwitch._save_state  (src/uat/kill_switch.py:211-217)
  211|     def _save_state(self) -> None:
  212|         try:
  213|             self._state_path.write_text(
  214|                 json.dumps(self._state, indent=2), encoding="utf-8"
  215|             )
  216|         except OSError as exc:
  217|             logger.error("KillSwitch: failed to persist state: %s", exc)

### uat.kill_switch:KillSwitch.status_dict  (src/uat/kill_switch.py:176-187)
  176|     def status_dict(self) -> dict:
  177|         return {
  178|             "tripped":          self._state["tripped"],
  179|             "trip_reason":      self._state["trip_reason"],
  180|             "trip_ts":          self._state["trip_ts"],
  181|             "daily_loss_inr":   round(self._state["daily_loss_inr"], 2),
  182|             "weekly_loss_inr":  round(self._state["weekly_loss_inr"], 2),
  183|             "daily_limit_inr":  self.daily_limit,
  184|             "weekly_limit_inr": self.weekly_limit,
  185|             "current_day":      self._state["current_day"],
  186|             "current_week":     self._state["current_week"],
  187|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): KillSwitch.is_tripped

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


============================== PACKET C-0203 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0203 (tier C) - root uat.monte_carlo:MonteCarloEngine.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MonteCarloEngine.from_prod_config -> MonteCarloEngine.run [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### uat.monte_carlo:MonteCarloEngine.from_prod_config  (src/uat/monte_carlo.py:142-150)
  142|     def from_prod_config(cls) -> "MonteCarloEngine":
  143|         uat_cfg = get_prod_section("uat")
  144|         cfg = require_section(uat_cfg, "monte_carlo", consumer="MonteCarloEngine")
  145|         return cls(
  146|             n_simulations       = int(require(cfg, "n_simulations", section_name="uat.monte_carlo", consumer="monte_carlo")),
  147|             initial_capital_inr = float(require(cfg, "initial_capital_inr", section_name="uat.monte_carlo", consumer="monte_carlo")),
  148|             ruin_threshold_pct  = float(require(cfg, "ruin_threshold_pct", section_name="uat.monte_carlo", consumer="monte_carlo")),
  149|             random_seed         = require(cfg, "random_seed", section_name="uat.monte_carlo", consumer="monte_carlo"),
  150|         )

### uat.monte_carlo:MonteCarloEngine.run  (src/uat/monte_carlo.py:152-267)
  152|     def run(self, trades: List[TradeOutcome], strategy_id: str = "ALL") -> MonteCarloResult:
  153|         """
  154|         Run N Monte Carlo simulations on the given trade list.
  155| 
  156|         Returns MonteCarloResult with full distribution statistics.
  157|         """
  158|         n = len(trades)
  159| 
  160|         if n < self.MIN_TRADES:
  161|             logger.warning(
  162|                 "MonteCarloEngine: only %d trades — minimum %d required. "
  163|                 "Returning INSUFFICIENT_DATA.", n, self.MIN_TRADES
  164|             )
  165|             return MonteCarloResult(
  166|                 strategy=strategy_id, n_simulations=0, n_trades=n,
  167|                 p_ruin=0.0, p_ruin_pass=True,
  168|                 initial_capital_inr=self.initial_capital_inr,
  169|                 ruin_threshold_inr=self.ruin_threshold_inr,
  170|                 median_equity_inr=self.initial_capital_inr,
  171|                 pct5_equity_inr=self.initial_capital_inr,
  172|                 pct95_equity_inr=self.initial_capital_inr,
  173|                 avg_max_drawdown_pct=0.0, worst_loss_streak_p95=0,
  174|                 equity_percentiles={}, status="INSUFFICIENT_DATA",
  175|             )
  176| 
  177|         pnls = [t.pnl_inr for t in trades]
  178|         final_equities: List[float] = []
  179|         max_drawdowns: List[float] = []
  180|         loss_streaks: List[int] = []
  181|         ruin_count = 0
  182| 
  183|         # Store sampled equity curves for 3 representative percentile sims
  184|         _sample_curves: List[List[float]] = []
  185| 
  186|         for sim_idx in range(self.n_simulations):
  187|             shuffled = self._rng.choices(pnls, k=n)
  188|             equity = self.initial_capital_inr
  189|             peak = equity
  190|             max_dd = 0.0
  191|             ruined = False
  192|             cur_streak = 0
  193|             worst_streak = 0
  194|             curve: List[float] = [equity]
  195| 
  196|             for pnl in shuffled:
  197|                 equity += pnl
  198|                 curve.append(round(equity, 2))
  199|                 if equity > peak:
  200|                     peak = equity
  201|                 dd = (peak - equity) / peak if peak > 0 else 0.0
  202|                 max_dd = max(max_dd, dd)
  203|                 if pnl < 0:
  204|                     cur_streak += 1
  205|                     worst_streak = max(worst_streak, cur_streak)
  206|                 else:
  207|                     cur_streak = 0
  208|                 if equity <= self.ruin_threshold_inr:
  209|                     ruined = True
  210|                     break
  211| 
  212|             if ruined:
  213|                 ruin_count += 1
  214|             final_equities.append(equity)
  215|             max_drawdowns.append(max_dd * 100.0)
  216|             loss_streaks.append(worst_streak)
  217| 
  218|             # Sample ~3 curves (at 5th, 50th, 95th percentile positions)
  219|             if sim_idx in (
  220|                 int(self.n_simulations * 0.05),
  221|                 int(self.n_simulations * 0.50),
  222|                 int(self.n_simulations * 0.95),
  223|             ):
  224|                 # Downsample curve to max 20 points for token efficiency
  225|                 step = max(1, len(curve) // 20)
  226|                 _sample_curves.append(curve[::step])
  227| 
  228|         p_ruin = ruin_count / self.n_simulations
  229|         sorted_eq = sorted(final_equities)
  230|         i5  = int(self.n_simulations * 0.05)
  231|         i50 = int(self.n_simulations * 0.50)
  232|         i95 = int(self.n_simulations * 0.95)
  233|         sorted_streaks = sorted(loss_streaks)
  234| 
  235|         status = "PASSED" if p_ruin <= 0.05 else "FAILED"
  236| 
  237|         equity_percentiles = {
  238|             "p05": _sample_curves[0] if len(_sample_curves) > 0 else [],
  239|             "p50": _sample_curves[1] if len(_sample_curves) > 1 else [],
  240|             "p95": _sample_curves[2] if len(_sample_curves) > 2 else [],
  241|         }
  242| 
  243|         result = MonteCarloResult(
  244|             strategy=strategy_id,
  245|             n_simulations=self.n_simulations,
  246|             n_trades=n,
  247|             p_ruin=round(p_ruin, 4),
  248|             p_ruin_pass=p_ruin <= 0.05,
  249|             initial_capital_inr=self.initial_capital_inr,
  250|             ruin_threshold_inr=self.ruin_threshold_inr,
  251|             median_equity_inr=round(sorted_eq[i50], 2),
  252|             pct5_equity_inr=round(sorted_eq[i5], 2),
  253|             pct95_equity_inr=round(sorted_eq[i95], 2),
  254|             avg_max_drawdown_pct=round(
  255|                 sum(max_drawdowns) / self.n_simulations, 2
  256|             ),
  257|             worst_loss_streak_p95=sorted_streaks[i95],
  258|             equity_percentiles=equity_percentiles,
  259|             status=status,
  260|         )
  261|         logger.info(
  262|             "MonteCarlo %s: n=%d p_ruin=%.1f%% median=INR%.0f p5=INR%.0f p95=INR%.0f status=%s",
  263|             strategy_id, n, p_ruin,
  264|             result.median_equity_inr, result.pct5_equity_inr, result.pct95_equity_inr,
  265|             status,
  266|         )
  267|         return result
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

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


============================== PACKET C-0204 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0204 (tier C) - root uat.uat_runner:UATRunner.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UATRunner.__init__ -> _load_uat_cfg -> MonteCarloEngine.__init__ -> KillSwitch.__init__ -> KillSwitch._load_state -> KillSwitch._default_state -> _today -> _this_week
- Called from: uat.kill_switch:KillSwitch.register_trade, uat.uat_runner:UATRunner.from_prod_config, uat.uat_runner:UATRunner.run_area_6

CODE (only these functions are under review; STUBS are context only)
### uat.uat_runner:UATRunner.__init__  (src/uat/uat_runner.py:84-128)
   84|     def __init__(
   85|         self,
   86|         pair: str,
   87|         timeframe: str,
   88|         output_dir: Path,
   89|         config: Optional[dict] = None,
   90|     ) -> None:
   91|         self.pair       = pair.upper().replace("/", "")
   92|         self.timeframe  = timeframe.upper()
   93|         self.output_dir = Path(output_dir)
   94|         self.output_dir.mkdir(parents=True, exist_ok=True)
   95|         self._cfg       = config if config is not None else _load_uat_cfg()
   96|         orch_cfg = (
   97|             self._cfg["strategy_orchestrator"]
   98|             if "strategy_orchestrator" in self._cfg else None
   99|         )
  100|         self._orch      = StrategyOrchestrator(self.pair, self.timeframe, config=orch_cfg)
  101|         mc = require_section(self._cfg, "monte_carlo", consumer="UATRunner")
  102|         self._mc        = MonteCarloEngine(
  103|             n_simulations=int(require(
  104|                 mc, "n_simulations", section_name="uat.monte_carlo", consumer="UATRunner",
  105|             )),
  106|             initial_capital_inr=float(require(
  107|                 mc, "initial_capital_inr", section_name="uat.monte_carlo", consumer="UATRunner",
  108|             )),
  109|             ruin_threshold_pct=float(require(
  110|                 mc, "ruin_threshold_pct", section_name="uat.monte_carlo", consumer="UATRunner",
  111|             )),
  112|             random_seed=require(
  113|                 mc, "random_seed", section_name="uat.monte_carlo", consumer="UATRunner",
  114|             ),
  115|         )
  116|         ks = require_section(self._cfg, "kill_switch", consumer="UATRunner")
  117|         self._ks        = KillSwitch(
  118|             daily_limit_inr=float(require(
  119|                 ks, "daily_loss_limit_inr", section_name="uat.kill_switch", consumer="UATRunner",
  120|             )),
  121|             weekly_limit_inr=float(require(
  122|                 ks, "weekly_loss_limit_inr", section_name="uat.kill_switch", consumer="UATRunner",
  123|             )),
  124|             state_file=Path(require(
  125|                 ks, "state_file", section_name="uat.kill_switch", consumer="UATRunner",
  126|             )),
  127|         )
  128|         self._loggers:  Dict[int, LLMStructuredLogger] = {}

### uat.monte_carlo:MonteCarloEngine.__init__  (src/uat/monte_carlo.py:129-139)
  129|     def __init__(
  130|         self,
  131|         n_simulations: int,
  132|         initial_capital_inr: float,
  133|         ruin_threshold_pct: float,
  134|         random_seed: Optional[int],
  135|     ) -> None:
  136|         self.n_simulations       = n_simulations
  137|         self.initial_capital_inr = initial_capital_inr
  138|         self.ruin_threshold_inr  = initial_capital_inr * (1.0 - ruin_threshold_pct)
  139|         self._rng                = random.Random(random_seed)

### uat.kill_switch:KillSwitch.__init__  (src/uat/kill_switch.py:79-89)
   79|     def __init__(
   80|         self,
   81|         daily_limit_inr: float,
   82|         weekly_limit_inr: float,
   83|         state_file: Path,
   84|     ) -> None:
   85|         self.daily_limit  = daily_limit_inr
   86|         self.weekly_limit = weekly_limit_inr
   87|         self._state_path  = Path(state_file)
   88|         self._state_path.parent.mkdir(parents=True, exist_ok=True)
   89|         self._state       = self._load_state()

### uat.kill_switch:KillSwitch._load_state  (src/uat/kill_switch.py:203-209)
  203|     def _load_state(self) -> dict:
  204|         if self._state_path.exists():
  205|             try:
  206|                 return json.loads(self._state_path.read_text(encoding="utf-8"))
  207|             except (json.JSONDecodeError, OSError):
  208|                 logger.warning("KillSwitch: corrupt state file — resetting.")
  209|         return self._default_state()

### uat.kill_switch:KillSwitch._default_state  (src/uat/kill_switch.py:220-229)
  220|     def _default_state() -> dict:
  221|         return {
  222|             "tripped":          False,
  223|             "trip_reason":      "",
  224|             "trip_ts":          "",
  225|             "daily_loss_inr":   0.0,
  226|             "weekly_loss_inr":  0.0,
  227|             "current_day":      _today(),
  228|             "current_week":     _this_week(),
  229|         }
STUBS (callees outside this flow - signature + first docstring line only)
- strategies.strategy_orchestrator:StrategyOrchestrator.__init__  src/strategies/strategy_orchestrator.py:225  `def __init__(`
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): _load_uat_cfg, _today, _this_week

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


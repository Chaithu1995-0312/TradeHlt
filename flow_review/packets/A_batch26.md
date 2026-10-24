
============================== PACKET A-0140 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0140 (tier A) - root features.calendar_periods:aggregate_calendar
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): aggregate_calendar -> calendar_key -> _iso_week_key -> _month_key -> _emit -> period_start -> bucket_start -> _iso_week_start
- Called from: charts.chart_series:to_timeframe, features.calendar_periods:period_key, features.parent_candle:ParentCandleBuilder.push, research.sujan_crt.geometry:closed_parents
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de

CODE (only these functions are under review; STUBS are context only)
### features.calendar_periods:aggregate_calendar  (src/features/calendar_periods.py:200-230)
  200| def aggregate_calendar(candles: "Sequence[Candle]", rule: str, calendar=None) -> "list[Candle]":
  201|     """Aggregate chronologically-ordered `candles` into `rule` ∈ {"W1", "MN1"} parent candles.
  202| 
  203|     Input MUST be time-ordered (same contract as `resample.resample`). Emits a period only
  204|     when a later period's first candle has arrived; drops the trailing partial period
  205|     unconditionally — never fabricates a period, never flushes an in-progress one. Returns a
  206|     fresh list whose `index` is the emitted-series position (0..len-1).
  207| 
  208|     Deliberately NOT chainable onto another calendar aggregation's output — see the module
  209|     docstring's associativity carve-out. Always call this on the base M15 (or a resampled
  210|     hour-grid, e.g. D1) stream, never on a prior `aggregate_calendar(..., "W1")` result.
  211|     """
  212|     if rule not in CALENDAR_RULES:
  213|         raise ValueError(f"aggregate_calendar: unsupported rule '{rule}' (expected one of {CALENDAR_RULES})")
  214| 
  215|     out: "list[Candle]" = []
  216|     cur_key: tuple[int, int] | None = None
  217|     cur_children: "list[Candle]" = []
  218| 
  219|     for c in candles:
  220|         key = calendar_key(calendar.wall(c.timestamp) if calendar is not None else c.timestamp, rule)
  221|         if cur_key is None:
  222|             cur_key = key
  223|         elif key != cur_key:
  224|             out.append(_emit(cur_children, cur_key, rule, len(out), calendar))
  225|             cur_key = key
  226|             cur_children = []
  227|         cur_children.append(c)
  228| 
  229|     # Trailing (cur_key) period intentionally NOT flushed — no later candle proves it closed.
  230|     return out

### features.calendar_periods:calendar_key  (src/features/calendar_periods.py:118-124)
  118| def calendar_key(ts: datetime, rule: str) -> tuple[int, int]:
  119|     """The (bucket-defining) calendar key for `ts` under `rule` ∈ {"W1", "MN1"}."""
  120|     if rule == "W1":
  121|         return _iso_week_key(ts)
  122|     if rule == "MN1":
  123|         return _month_key(ts)
  124|     raise ValueError(f"calendar_key: unsupported rule '{rule}' (expected one of {CALENDAR_RULES})")

### features.calendar_periods:_emit  (src/features/calendar_periods.py:178-197)
  178| def _emit(children: "Sequence[Candle]", key: tuple[int, int], rule: str, index: int,
  179|           calendar=None) -> "Candle":
  180|     """Aggregate a non-empty list of child candles into one calendar-period parent candle.
  181| 
  182|     Identical aggregation contract to `resample._emit`: open=first.open, high=max, low=min,
  183|     close=last.close, volume=Decimal-exact sum (grouping-invariant), timestamp=period start.
  184|     """
  185|     from config_layer.crt_engine_v2 import Candle
  186| 
  187|     ordered = list(children)
  188|     vol = sum((Decimal(str(c.volume)) for c in ordered), Decimal(0))
  189|     return Candle(
  190|         timestamp=period_start(key, rule, calendar),
  191|         open=ordered[0].open,
  192|         high=max(c.high for c in ordered),
  193|         low=min(c.low for c in ordered),
  194|         close=ordered[-1].close,
  195|         volume=float(vol),
  196|         index=index,
  197|     )

### features.calendar_periods:period_start  (src/features/calendar_periods.py:166-175)
  166| def period_start(key, rule: str, calendar=None) -> datetime:
  167|     """Inverse of `period_key`: the canonical bucket-start timestamp for `key` under `rule`
  168|     (UTC when a `calendar` is given — the wall-frame key is mapped back through it)."""
  169|     if rule in HOUR_GRID_HOURS:
  170|         start = key   # hour-grid: the key already IS the bucket-start timestamp
  171|     elif rule in CALENDAR_RULES:
  172|         start = bucket_start(key, rule)
  173|     else:
  174|         raise ValueError(f"period_start: unsupported rule '{rule}' (expected one of {ALL_PERIOD_RULES})")
  175|     return calendar.to_utc(start) if calendar is not None else start
STUBS (callees outside this flow - signature + first docstring line only)
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).
- features.calendar_periods:_month_start  src/features/calendar_periods.py:113  `def _month_start(year: int, month: int) -> datetime:`  - 1st of the month, 00:00 — the MN1 bucket's canonical timestamp.
TRIVIAL (omitted, <= 4 lines): _iso_week_key, _month_key, bucket_start, _iso_week_start

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.to_utc[2], config_layer.crt_engine_v2.Candle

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


============================== PACKET A-0142 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0142 (tier A) - root features.candle_patterns:upper_wick_ratio
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): upper_wick_ratio -> lower_wick_ratio [i] -> pin_lower [i] -> pin_upper [i] -> hammer [i] -> shooting_star [i] -> dragonfly_doji [i] -> gravestone_doji [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-118: Candle-pattern observations (pin / hammer / shooting star / doji variants / engulfing / inside bar / compression / rejection intensity) are 

CODE (only these functions are under review; STUBS are context only)
### features.candle_patterns:hammer  (src/features/candle_patterns.py:128-135)
  128| def hammer(open_, high, low, close, prior_low_min, atr_absolute, p: CandlePatternParams) -> bool:
  129|     """Lower-wick probe at/below the prior `swing_lookback`-bar low (current bar excluded)."""
  130|     if not (prior_low_min == prior_low_min):
  131|         return False
  132|     _b, u, _d = wick_ratios(open_, high, low, close)
  133|     return (_cm.lower_wick(open_, low, close) >= p.probe_wick_body_multiple * _cm.body_size(open_, close)
  134|             and u <= p.probe_opposite_wick_max and low <= prior_low_min
  135|             and size_gate(high, low, atr_absolute, p))

### features.candle_patterns:shooting_star  (src/features/candle_patterns.py:138-145)
  138| def shooting_star(open_, high, low, close, prior_high_max, atr_absolute, p: CandlePatternParams) -> bool:
  139|     """Upper-wick probe at/above the prior `swing_lookback`-bar high (current bar excluded)."""
  140|     if not (prior_high_max == prior_high_max):
  141|         return False
  142|     _b, _u, d = wick_ratios(open_, high, low, close)
  143|     return (_cm.upper_wick(open_, high, close) >= p.probe_wick_body_multiple * _cm.body_size(open_, close)
  144|             and d <= p.probe_opposite_wick_max and high >= prior_high_max
  145|             and size_gate(high, low, atr_absolute, p))
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_patterns:wick_ratios  src/features/candle_patterns.py:90  `def wick_ratios(open_: float, high: float, low: float, close: float) -> tuple[float, float, float]:`  - (body, upper wick, lower wick) as shares of the bar range; (0,0,0) on a zero-range bar.
- features.candle_patterns:size_gate  src/features/candle_patterns.py:108  `def size_gate(high: float, low: float, atr_absolute: float, p: CandlePatternParams) -> bool:`  - Material-range gate: range > 0 and range >= k * ATR (price units). False while ATR is undefined.
- features.candle_math:lower_wick  src/features/candle_math.py:40  `def lower_wick(open_: float, low: float, close: float) -> float:`  - Lower rejection wick: min(open, close) - low.
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- features.candle_math:upper_wick  src/features/candle_math.py:35  `def upper_wick(open_: float, high: float, close: float) -> float:`  - Upper rejection wick: high - max(open, close).
TRIVIAL (omitted, <= 4 lines): upper_wick_ratio, lower_wick_ratio, pin_lower, pin_upper, dragonfly_doji, gravestone_doji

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


============================== PACKET A-0143 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0143 (tier A) - root features.candle_patterns:doji_material
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): doji_material -> wick_ratios -> upper_wick -> lower_wick -> size_gate
- Called from: features.candle_math:total_wick, features.candle_patterns:dragonfly_doji, features.candle_patterns:gravestone_doji, features.candle_patterns:hammer, features.candle_patterns:lower_wick_ratio
KNOWN (already recorded - do NOT re-report these):
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-118: Candle-pattern observations (pin / hammer / shooting star / doji variants / engulfing / inside bar / compression / rejection intensity) are 

CODE (only these functions are under review; STUBS are context only)
### features.candle_patterns:wick_ratios  (src/features/candle_patterns.py:90-97)
   90| def wick_ratios(open_: float, high: float, low: float, close: float) -> tuple[float, float, float]:
   91|     """(body, upper wick, lower wick) as shares of the bar range; (0,0,0) on a zero-range bar."""
   92|     rng = _cm.candle_range(high, low)
   93|     if rng <= 0:
   94|         return 0.0, 0.0, 0.0
   95|     return (_cm.body_size(open_, close) / rng,
   96|             _cm.upper_wick(open_, high, close) / rng,
   97|             _cm.lower_wick(open_, low, close) / rng)

### features.candle_patterns:size_gate  (src/features/candle_patterns.py:108-113)
  108| def size_gate(high: float, low: float, atr_absolute: float, p: CandlePatternParams) -> bool:
  109|     """Material-range gate: range > 0 and range >= k * ATR (price units). False while ATR is undefined."""
  110|     rng = _cm.candle_range(high, low)
  111|     if not (atr_absolute == atr_absolute) or rng <= 0:   # NaN-safe
  112|         return False
  113|     return rng >= p.size_gate_atr_k * atr_absolute
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
TRIVIAL (omitted, <= 4 lines): doji_material, upper_wick, lower_wick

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


============================== PACKET A-0144 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0144 (tier A) - root features.candle_patterns:inside_bar
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): inside_bar -> compression_ratio [i] -> rejection_intensity_signed [i] -> rejection_intensity_lower [i] -> rejection_intensity_upper [i] -> morning_star [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-118: Candle-pattern observations (pin / hammer / shooting star / doji variants / engulfing / inside bar / compression / rejection intensity) are 

CODE (only these functions are under review; STUBS are context only)
### features.candle_patterns:compression_ratio  (src/features/candle_patterns.py:185-190)
  185| def compression_ratio(high, low, prev_high, prev_low, contiguous: bool, p: CandlePatternParams) -> float:
  186|     """range / previous range, clipped to [0, cap]; neutral 1.0 when undefined or across a gap."""
  187|     prev_rng = _cm.candle_range(prev_high, prev_low)
  188|     if not contiguous or not (prev_rng > 0):
  189|         return 1.0
  190|     return min(max(_cm.candle_range(high, low) / prev_rng, 0.0), p.compression_ratio_cap)

### features.candle_patterns:rejection_intensity_signed  (src/features/candle_patterns.py:193-199)
  193| def rejection_intensity_signed(open_, high, low, close, atr_absolute, p: CandlePatternParams) -> float:
  194|     """Lower-wick share minus upper-wick share in [-1, +1]; 0 on non-material bars.
  195|     Positive = lower-wick rejection geometry, negative = upper-wick (geometry, not direction)."""
  196|     if not size_gate(high, low, atr_absolute, p):
  197|         return 0.0
  198|     _b, u, d = wick_ratios(open_, high, low, close)
  199|     return min(max(d - u, -1.0), 1.0)

### features.candle_patterns:rejection_intensity_lower  (src/features/candle_patterns.py:202-207)
  202| def rejection_intensity_lower(open_, high, low, close, atr_absolute, p: CandlePatternParams) -> float:
  203|     """Excess of lower-wick share over body share, in [0, 1]; 0 on non-material bars."""
  204|     if not size_gate(high, low, atr_absolute, p):
  205|         return 0.0
  206|     b, _u, d = wick_ratios(open_, high, low, close)
  207|     return min(max(d - b, 0.0), 1.0)

### features.candle_patterns:rejection_intensity_upper  (src/features/candle_patterns.py:210-215)
  210| def rejection_intensity_upper(open_, high, low, close, atr_absolute, p: CandlePatternParams) -> float:
  211|     """Excess of upper-wick share over body share, in [0, 1]; 0 on non-material bars."""
  212|     if not size_gate(high, low, atr_absolute, p):
  213|         return 0.0
  214|     b, u, _d = wick_ratios(open_, high, low, close)
  215|     return min(max(u - b, 0.0), 1.0)

### features.candle_patterns:morning_star  (src/features/candle_patterns.py:218-239)
  218| def morning_star(
  219|     open0, high0, low0, close0,
  220|     open1, high1, low1, close1,
  221|     open2, high2, low2, close2,
  222|     contiguous_01: bool, contiguous_12: bool, p: CandlePatternParams,
  223| ) -> bool:
  224|     """Three contiguous bars: big bearish, small middle, big bullish. Known on the third bar.
  225| 
  226|     Shape only. No ATR gate and no trend argument. The middle bar's color is free.
  227|     Thresholds are inclusive. A zero-range middle has body_ratio 0, so it counts as small.
  228|     A zero-range third fails the big-body test. Not an evening star.
  229|     """
  230|     if not (contiguous_01 and contiguous_12):
  231|         return False
  232|     b0 = _cm.body_ratio(open0, high0, low0, close0)
  233|     b1 = _cm.body_ratio(open1, high1, low1, close1)
  234|     b2 = _cm.body_ratio(open2, high2, low2, close2)
  235|     return bool(
  236|         close0 < open0 and b0 >= p.morning_star_body_min
  237|         and b1 <= p.morning_star_mid_max
  238|         and close2 > open2 and b2 >= p.morning_star_body_min
  239|     )
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.candle_patterns:size_gate  src/features/candle_patterns.py:108  `def size_gate(high: float, low: float, atr_absolute: float, p: CandlePatternParams) -> bool:`  - Material-range gate: range > 0 and range >= k * ATR (price units). False while ATR is undefined.
- features.candle_patterns:wick_ratios  src/features/candle_patterns.py:90  `def wick_ratios(open_: float, high: float, low: float, close: float) -> tuple[float, float, float]:`  - (body, upper wick, lower wick) as shares of the bar range; (0,0,0) on a zero-range bar.
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
TRIVIAL (omitted, <= 4 lines): inside_bar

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


============================== PACKET A-0145 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0145 (tier A) - root features.candle_patterns:engulfing_strength
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): engulfing_strength -> engulfing_bull -> engulfing_bear
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-118: Candle-pattern observations (pin / hammer / shooting star / doji variants / engulfing / inside bar / compression / rejection intensity) are 

CODE (only these functions are under review; STUBS are context only)
### features.candle_patterns:engulfing_strength  (src/features/candle_patterns.py:242-248)
  242| def engulfing_strength(open_, close, prev_open, prev_close, contiguous: bool, p: CandlePatternParams) -> float:
  243|     """Body / previous body on an engulfing bar, capped; 0 otherwise (the previous body is > 0 by
  244|     construction of the pattern, so the ratio is always defined when it fires)."""
  245|     if not (engulfing_bull(open_, close, prev_open, prev_close, contiguous)
  246|             or engulfing_bear(open_, close, prev_open, prev_close, contiguous)):
  247|         return 0.0
  248|     return min(_cm.body_size(open_, close) / _cm.body_size(prev_open, prev_close), p.engulfing_strength_cap)
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
TRIVIAL (omitted, <= 4 lines): engulfing_bull, engulfing_bear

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


============================== PACKET A-0146 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0146 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_all -> _prior_extreme -> _prev -> CandlePatternParams.from_cfg [i] -> FeaturePipeline.finalize [i] -> FeaturePipeline.log_critical_feature_health [i] -> FeaturePipeline.build_feature_vector [i] -> FeatureMonitor.detect_drift [i]
- Called from: features.feature_pipeline:FeaturePipeline.compute_candle_patterns, features.feature_pipeline:FeaturePipeline.run, scripts.analysis.pit_swing_gateon_ab:_BaseWrappedPipeline.run, scripts.research.rr_l2_feature_truth:_run_pipeline, scripts.research.xau_1009_prereg_h4_lowerwick_3r:h4_patterns
KNOWN (already recorded - do NOT re-report these):
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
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

CODE (only these functions are under review; STUBS are context only)
### features.candle_patterns:compute_all  (src/features/candle_patterns.py:295-383)
  295| def compute_all(o, h, l, c, atr_absolute, contiguous, p: CandlePatternParams) -> dict:
  296|     """Vectorized mirror of the scalar identities. Inputs are 1-D arrays of equal length;
  297|     returns {column: float32 array} for PATTERN_COLUMNS plus morning_star (flags as 0.0/1.0).
  298|     morning_star is not a member of PATTERN_COLUMNS."""
  299|     o = np.asarray(o, dtype=float)
  300|     h = np.asarray(h, dtype=float)
  301|     l = np.asarray(l, dtype=float)
  302|     c = np.asarray(c, dtype=float)
  303|     atr = np.asarray(atr_absolute, dtype=float)
  304|     contig = np.asarray(contiguous, dtype=bool)
  305| 
  306|     rng = h - l
  307|     body = np.abs(c - o)
  308|     upper = h - np.maximum(o, c)
  309|     lower = np.minimum(o, c) - l
  310|     pos = rng > 0
  311|     b_hat = np.zeros_like(rng)
  312|     u_hat = np.zeros_like(rng)
  313|     d_hat = np.zeros_like(rng)
  314|     np.divide(body, rng, out=b_hat, where=pos)
  315|     np.divide(upper, rng, out=u_hat, where=pos)
  316|     np.divide(lower, rng, out=d_hat, where=pos)
  317| 
  318|     with np.errstate(invalid="ignore"):
  319|         gate = pos & ~np.isnan(atr) & (rng >= p.size_gate_atr_k * atr)
  320| 
  321|     k = p.swing_lookback
  322|     prior_low = _prior_extreme(l, k, np.min)
  323|     prior_high = _prior_extreme(h, k, np.max)
  324| 
  325|     o1, h1, l1, c1 = _prev(o), _prev(h), _prev(l), _prev(c)
  326|     body1 = np.abs(c1 - o1)
  327|     rng1 = h1 - l1
  328| 
  329|     with np.errstate(invalid="ignore"):
  330|         pin_lo = (d_hat >= p.pin_wick_min) & (b_hat <= p.pin_body_max) & (u_hat <= p.pin_opposite_wick_max) & gate
  331|         pin_up = (u_hat >= p.pin_wick_min) & (b_hat <= p.pin_body_max) & (d_hat <= p.pin_opposite_wick_max) & gate
  332|         ham = ((lower >= p.probe_wick_body_multiple * body) & (u_hat <= p.probe_opposite_wick_max)
  333|                & ~np.isnan(prior_low) & (l <= prior_low) & gate)
  334|         star = ((upper >= p.probe_wick_body_multiple * body) & (d_hat <= p.probe_opposite_wick_max)
  335|                 & ~np.isnan(prior_high) & (h >= prior_high) & gate)
  336|         doji = (b_hat <= p.doji_body_max) & (np.abs(u_hat - d_hat) <= p.doji_wick_asymmetry_max) & gate
  337|         dragon = (b_hat <= p.doji_extreme_body_max) & (d_hat >= p.doji_extreme_wick_min) & gate
  338|         grave = (b_hat <= p.doji_extreme_body_max) & (u_hat >= p.doji_extreme_wick_min) & gate
  339|         eng_bull = contig & (c1 < o1) & (c > o) & (o <= c1) & (c >= o1) & (body > body1)
  340|         eng_bear = contig & (c1 > o1) & (c < o) & (o >= c1) & (c <= o1) & (body > body1)
  341|         inside = contig & (h <= h1) & (l >= l1)
  342| 
  343|     comp = np.ones_like(rng)
  344|     ok = contig & (rng1 > 0)
  345|     np.divide(rng, rng1, out=comp, where=ok)
  346|     comp = np.where(ok, np.clip(comp, 0.0, p.compression_ratio_cap), 1.0)
  347| 
  348|     eng = eng_bull | eng_bear
  349|     strength = np.zeros_like(rng)
  350|     np.divide(body, body1, out=strength, where=eng)
  351|     strength = np.where(eng, np.minimum(strength, p.engulfing_strength_cap), 0.0)
  352| 
  353|     rej_signed = np.where(gate, np.clip(d_hat - u_hat, -1.0, 1.0), 0.0)
  354|     rej_lower = np.where(gate, np.clip(d_hat - b_hat, 0.0, 1.0), 0.0)
  355|     rej_upper = np.where(gate, np.clip(u_hat - b_hat, 0.0, 1.0), 0.0)
  356| 
  357|     # morning_star: bar i-2 big bearish, bar i-1 small, bar i big bullish, both joins contiguous.
  358|     b_mid = _prev(b_hat)
  359|     b_first = _prev(b_mid)
  360|     o_first = _prev(_prev(o))
  361|     c_first = _prev(_prev(c))
  362|     contig_prev = np.zeros(len(contig), dtype=bool)
  363|     if len(contig) > 1:
  364|         contig_prev[1:] = contig[:-1]
  365|     with np.errstate(invalid="ignore"):
  366|         morning = (
  367|             contig & contig_prev
  368|             & (c_first < o_first) & (b_first >= p.morning_star_body_min)
  369|             & (b_mid <= p.morning_star_mid_max)
  370|             & (c > o) & (b_hat >= p.morning_star_body_min)
  371|         )
  372| 
  373|     cols = {
  374|         "upper_wick_ratio": u_hat, "lower_wick_ratio": d_hat,
  375|         "pin_lower": pin_lo, "pin_upper": pin_up, "hammer": ham, "shooting_star": star,
  376|         "doji_material": doji, "dragonfly_doji": dragon, "gravestone_doji": grave,
  377|         "engulfing_bull": eng_bull, "engulfing_bear": eng_bear, "inside_bar": inside,
  378|         "compression_ratio": comp,
  379|         "rejection_intensity_signed": rej_signed, "rejection_intensity_lower": rej_lower,
  380|         "engulfing_strength": strength, "rejection_intensity_upper": rej_upper,
  381|         "morning_star": morning,
  382|     }
  383|     return {k2: np.asarray(v, dtype=np.float32) for k2, v in cols.items()}

### features.candle_patterns:_prior_extreme  (src/features/candle_patterns.py:285-292)
  285| def _prior_extreme(a: np.ndarray, k: int, fn) -> np.ndarray:
  286|     """fn (min/max) over bars i-k .. i-1 (current bar excluded); NaN until k prior bars exist."""
  287|     n = len(a)
  288|     out = np.full(n, np.nan)
  289|     if n > k:
  290|         win = np.lib.stride_tricks.sliding_window_view(a, k)   # win[j] = a[j : j+k]
  291|         out[k:] = fn(win[: n - k], axis=1)
  292|     return out

### features.candle_patterns:CandlePatternParams.from_cfg  (src/features/candle_patterns.py:78-85)
   78|     def from_cfg(cls, block: dict) -> "CandlePatternParams":
   79|         """Strict: every key of `feature_pipeline.candle_patterns` is required (no silent default)."""
   80|         missing = [k for k in _PARAM_KEYS if k not in block]
   81|         if missing:
   82|             raise KeyError(f"Required config key(s) feature_pipeline.candle_patterns.{missing} missing")
   83|         vals = {k: block[k] for k in _PARAM_KEYS}
   84|         vals["swing_lookback"] = int(vals["swing_lookback"])
   85|         return cls(**vals)

### features.feature_pipeline:FeaturePipeline.finalize  (src/features/feature_pipeline.py:1437-1483)
 1437|     def finalize(self) -> pd.DataFrame:
 1438|         n_before = len(self.df)
 1439|         df = self.df
 1440|         df = df.replace([np.inf, -np.inf], np.nan)
 1441|         df = df.dropna(subset=list(CANONICAL_FEATURES)).reset_index(drop=True)
 1442|         n_after    = len(df)
 1443|         drop_count = n_before - n_after
 1444|         drop_pct   = 100.0 * drop_count / max(n_before, 1)
 1445| 
 1446|         # Structured telemetry — trendable; catches gradual degradation across runs.
 1447|         _fp_log = logging.getLogger("FeaturePipeline")
 1448|         _fp_log.info(
 1449|             "finalize | rows_before=%d rows_after=%d drop=%d drop_pct=%.2f%%",
 1450|             n_before, n_after, drop_count, drop_pct,
 1451|             extra={
 1452|                 "event":       "FEATURE_FINALIZE",
 1453|                 "rows_before": n_before,
 1454|                 "rows_after":  n_after,
 1455|                 "drop_count":  drop_count,
 1456|                 "drop_pct":    round(drop_pct, 2),
 1457|             },
 1458|         )
 1459| 
 1460|         # Survivorship guard (absolute budget, not survival ratio).
 1461|         # Ratio permits ~5k silent loss on 100k datasets; absolute budget does not.
 1462|         # CORRECTED 2026-07-18: the old rationale here ("ma_200(200) + z-score(50) +
 1463|         # swing edges(4) = ~300") was never load-bearing — ma_200 is NOT a canonical
 1464|         # column, so its 199-row NaN tail never reached this dropna. MEASURED canonical
 1465|         # warmup is 78 rows (rolling(50) z-score stacked on trend_strength_raw/macd_hist_raw),
 1466|         # constant across dataset sizes (verified at 3,949 / 47,275 / 50,169 rows).
 1467|         # 300 is therefore a deliberately generous ceiling, NOT a derived sum.
 1468|         # T-16 (2026-07-23): that measured 78 now has a DERIVED source —
 1469|         # `required_warmup_rows()` above computes it from ma_periods[0]/trend_strength_window/
 1470|         # zscore_window. This budget still does not track it (it is a generous ceiling by
 1471|         # design); the consumer that MUST track it is BacktestRunner's warmup assert.
 1472|         # Beyond that, any large drop indicates an unintended NaN in CANONICAL_FEATURES.
 1473|         _warmup_budget = 300
 1474|         _allowed_drop  = max(_warmup_budget, int(n_before * 0.02))  # 2% OR warmup, whichever larger
 1475|         if drop_count > _allowed_drop:
 1476|             _fp_log.error(
 1477|                 "finalize(): drop count %d exceeds allowed budget %d (%.1f%% of input). "
 1478|                 "Likely unintended NaN in CANONICAL_FEATURES. Check recent feature additions.",
 1479|                 drop_count, _allowed_drop, drop_pct,
 1480|             )
 1481| 
 1482|         self.df = df
 1483|         return df

### features.feature_pipeline:FeaturePipeline.log_critical_feature_health  (src/features/feature_pipeline.py:1485-1514)
 1485|     def log_critical_feature_health(self) -> None:
 1486|         """Log zero-rate, NaN-rate, and range stats for critical canonical features."""
 1487|         df = self.df
 1488|         critical = [
 1489|             "retest_depth",
 1490|             "disp_strength",
 1491|             "trend_bias",
 1492|             "momentum_score",
 1493|             "ema_spread",
 1494|             "atr",
 1495|             "liquidity_distance",       # v3.0
 1496|             "volume_spike",             # v3.0
 1497|         ]
 1498|         for col in critical:
 1499|             if col not in df.columns:
 1500|                 logger.warning("Feature health check skipped missing column: %s", col)
 1501|                 continue
 1502| 
 1503|             s = pd.to_numeric(df[col], errors="coerce")
 1504|             nan_rate = float(s.isna().mean())
 1505|             zero_rate = float(s.abs().lt(1e-12).mean())
 1506|             logger.info(
 1507|                 "FeatureHealth %s | zero_rate=%.2f%% nan_rate=%.2f%% min=%.6g max=%.6g mean=%.6g",
 1508|                 col,
 1509|                 zero_rate * 100.0,
 1510|                 nan_rate * 100.0,
 1511|                 float(s.min(skipna=True)),
 1512|                 float(s.max(skipna=True)),
 1513|                 float(s.mean(skipna=True)),
 1514|             )

### features.feature_pipeline:FeaturePipeline.build_feature_vector  (src/features/feature_pipeline.py:1519-1554)
 1519|     def build_feature_vector(self) -> np.ndarray:
 1520|         """
 1521|         Build the (N, len(CANONICAL_FEATURES)) feature matrix from the enriched DataFrame
 1522|         (48 under schema v6.0; dim fixed at v5.0, F-076; the docstring no longer hardcodes the
 1523|         dim -- see the SCHEMA_VERSION migration history in features/feature_schema.py).
 1524| 
 1525|         Uses CANONICAL_FEATURES from features.feature_schema — NOT a local list.
 1526|         """
 1527|         df = self.df
 1528| 
 1529|         # Assertion 1: all canonical columns present
 1530|         missing = [c for c in CANONICAL_FEATURES if c not in df.columns]
 1531|         if missing:
 1532|             raise ValueError(
 1533|                 f"FeaturePipeline.build_feature_vector: missing columns: {missing}"
 1534|             )
 1535| 
 1536|         vectors = df[list(CANONICAL_FEATURES)].astype(np.float32).values
 1537| 
 1538|         # Assertion 2: correct shape
 1539|         expected_width = len(CANONICAL_FEATURES)
 1540|         if vectors.shape[1] != expected_width:
 1541|             raise ValueError(
 1542|                 f"FeaturePipeline: vector width mismatch — "
 1543|                 f"expected {expected_width}, got {vectors.shape[1]}"
 1544|             )
 1545| 
 1546|         # Assertion 3: no NaN
 1547|         nan_count = np.isnan(vectors).sum()
 1548|         if nan_count > 0:
 1549|             raise ValueError(
 1550|                 f"FeaturePipeline: feature vector contains {nan_count} NaN value(s). "
 1551|                 "Check warmup period or input data quality."
 1552|             )
 1553| 
 1554|         return vectors

### features.feature_monitor:FeatureMonitor.detect_drift  (src/features/feature_monitor.py:141-177)
  141|     def detect_drift(
  142|         self,
  143|         features: Dict[str, float],
  144|         threshold: float = DEFAULT_DRIFT_THRESHOLD,
  145|     ) -> bool:
  146|         """
  147|         Return True if any canonical feature is a Z-score outlier.
  148| 
  149|         Args:
  150|             features:  canonical feature dict
  151|             threshold: Z-score threshold (default 2.5 = soft drift)
  152| 
  153|         Returns:
  154|             True if drift detected, False otherwise or if too few samples.
  155|         """
  156|         stats = self._compute_stats()
  157|         if stats is None:
  158|             return False  # Not enough data yet
  159| 
  160|         mean, std = stats
  161|         vals = [
  162|             features.get("retest_depth",  0.0),
  163|             features.get("body_ratio",    0.0),
  164|             features.get("disp_strength", 0.0),
  165|         ]
  166| 
  167|         for i in range(3):
  168|             z = abs(vals[i] - mean[i]) / std[i]
  169|             if z > threshold:
  170|                 self._n_drift_detected += 1
  171|                 log.debug(
  172|                     "[FeatureMonitor] Drift on %s: value=%.4f mean=%.4f std=%.4f z=%.2f",
  173|                     _CANONICAL[i], vals[i], mean[i], std[i], z,
  174|                 )
  175|                 return True
  176| 
  177|         return False
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_monitor:FeatureMonitor._compute_stats  src/features/feature_monitor.py:114  `def _compute_stats(self) -> Optional[Tuple[List[float], List[float]]]:`  - Compute (mean, std) per feature from the rolling buffer.
TRIVIAL (omitted, <= 4 lines): _prev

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


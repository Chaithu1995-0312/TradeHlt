
============================== PACKET A-0213 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0213 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _find_break_events -> detect_causal_swings -> order_block_distance [i] -> find_active_order_block -> _origin_candle -> is_mitigated -> signed_atr_distance -> fvg_distance [i]
- Called from: features.feature_pipeline:FeaturePipeline.compute_smc_features, features.smc.breaker:breaker_distance, features.smc.breaker:find_active_breaker, features.smc.fvg:find_active_fvg, features.smc.levels:eqh_eql_distance
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### features.smc.order_block:_find_break_events  (src/features/smc/order_block.py:40-52)
   40| def _find_break_events(bars: "Sequence[Candle]", k: int) -> list[tuple[int, bool]]:
   41|     """All (position, bullish) structural-break events in `bars`, oldest-first. A break at
   42|     position `i` is `bars[i].close` clearing the most recent swing confirmed strictly before
   43|     `i` (using only `bars[:i]` — no lookahead)."""
   44|     events: list[tuple[int, bool]] = []
   45|     n = len(bars)
   46|     for i in range(2 * k + 1, n):
   47|         sh, sl = detect_causal_swings(bars[:i], k)
   48|         if sh is not None and bars[i].close > sh.price:
   49|             events.append((i, True))
   50|         elif sl is not None and bars[i].close < sl.price:
   51|             events.append((i, False))
   52|     return events

### features.smc._geometry:detect_causal_swings  (src/features/smc/_geometry.py:46-76)
   46| def detect_causal_swings(window: "Sequence[Candle]", k: int) -> tuple[Optional[SwingPoint], Optional[SwingPoint]]:
   47|     """Most recent CONFIRMED swing high and swing low visible in `window` (oldest-first,
   48|     ending at the current bar). A candidate at local window-position `j` is confirmed once at
   49|     least `k` later bars exist in `window` (so `j <= len(window) - 1 - k`), and is a strict
   50|     local extreme over `[j-k, j+k]` (ties broken toward the earliest occurrence — matches
   51|     `causal_structure`'s `.max()`/`.min()` equality convention).
   52| 
   53|     Returns (None, None) components independently — a swing high may be confirmed while no
   54|     swing low is, or vice versa. Pure; only inspects `window`.
   55|     """
   56|     bars = list(window)
   57|     n = len(bars)
   58|     if n < 2 * k + 1:
   59|         return None, None
   60| 
   61|     last_high: Optional[SwingPoint] = None
   62|     last_low: Optional[SwingPoint] = None
   63|     # Scan from the most recent confirmable candidate backward so the FIRST match found is the
   64|     # most recent confirmed swing (what every caller wants).
   65|     for j in range(n - 1 - k, k - 1, -1):
   66|         lo = j - k
   67|         hi = j + k + 1
   68|         seg_h = [b.high for b in bars[lo:hi]]
   69|         seg_l = [b.low for b in bars[lo:hi]]
   70|         if last_high is None and bars[j].high == max(seg_h):
   71|             last_high = SwingPoint(index=bars[j].index, price=bars[j].high, kind="high")
   72|         if last_low is None and bars[j].low == min(seg_l):
   73|             last_low = SwingPoint(index=bars[j].index, price=bars[j].low, kind="low")
   74|         if last_high is not None and last_low is not None:
   75|             break
   76|     return last_high, last_low

### features.smc.order_block:order_block_distance  (src/features/smc/order_block.py:101-114)
  101| def order_block_distance(
  102|     window: "Sequence[Candle]", k: int, atr: float,
  103|     break_events: Optional[list[tuple[int, bool]]] = None,
  104| ) -> float:
  105|     """Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
  106|     active (unmitigated) order block's near edge. `0.0` if none exists. Positive = price is on
  107|     the favorable side of the zone (above a bullish OB's top, below a bearish OB's bottom)."""
  108|     zone = find_active_order_block(window, k, break_events)
  109|     if zone is None:
  110|         return 0.0
  111|     close = window[-1].close
  112|     if zone.bullish:
  113|         return signed_atr_distance(close, zone.high, atr, favorable_sign=1)
  114|     return signed_atr_distance(close, zone.low, atr, favorable_sign=-1)

### features.smc.order_block:find_active_order_block  (src/features/smc/order_block.py:55-88)
   55| def find_active_order_block(
   56|     window: "Sequence[Candle]", k: int,
   57|     break_events: Optional[list[tuple[int, bool]]] = None,
   58| ) -> Optional[Zone]:
   59|     """The most recent UNMITIGATED order block as of `window[-1]`. Pure; only inspects
   60|     `window`. Returns None if no break event has ever occurred, or every OB formed so far has
   61|     since been mitigated.
   62| 
   63|     `break_events` is an optional PRECOMPUTED `_find_break_events(window, k)` result. It exists
   64|     only so a caller that needs several of the three break-event families on the SAME window
   65|     (order block / breaker / mitigation block) can pay for that scan once instead of three
   66|     times — `_find_break_events` is pure, so passing its own output back in is by construction
   67|     identical to recomputing it. Omitting it (the default) reproduces the original behaviour
   68|     bit-for-bit; `tests/test_smc_break_event_memo.py` pins that equivalence.
   69|     """
   70|     bars = list(window)
   71|     if not bars:
   72|         return None
   73|     events = _find_break_events(bars, k) if break_events is None else break_events
   74|     for break_pos, bullish in reversed(events):
   75|         origin_pos = _origin_candle(bars, break_pos, bullish)
   76|         if origin_pos is None:
   77|             continue
   78|         origin = bars[origin_pos]
   79|         zone = Zone(high=origin.high, low=origin.low, formed_at_index=origin.index, bullish=bullish)
   80|         # Mitigated by any bar strictly AFTER the CONFIRMING BREAK (not after the origin
   81|         # candle) — the break candle itself almost always geometrically overlaps the origin's
   82|         # range (price starts near the zone and moves away from it), so scanning from
   83|         # origin_pos+1 would misread the very candle that confirms the OB as also mitigating
   84|         # it. An OB only becomes a trackable "live" zone once the break confirms it.
   85|         mitigated = any(is_mitigated(zone, b) for b in bars[break_pos + 1:])
   86|         if not mitigated:
   87|             return zone
   88|     return None

### features.smc.order_block:_origin_candle  (src/features/smc/order_block.py:25-37)
   25| def _origin_candle(bars: "Sequence[Candle]", break_pos: int, bullish: bool) -> Optional[int]:
   26|     """Scan backward from `break_pos - 1` for the nearest opposite-colored candle (the OB
   27|     origin). Bullish break -> look for a bearish (close<open) origin; bearish break -> bullish
   28|     (close>open) origin. Returns its position in `bars`, or None if none precedes the break."""
   29|     want_bearish_origin = bullish
   30|     for j in range(break_pos - 1, -1, -1):
   31|         c = bars[j]
   32|         is_bearish = c.close < c.open
   33|         if want_bearish_origin and is_bearish:
   34|             return j
   35|         if (not want_bearish_origin) and (c.close > c.open):
   36|             return j
   37|     return None

### features.smc._geometry:signed_atr_distance  (src/features/smc/_geometry.py:104-115)
  104| def signed_atr_distance(close: float, zone_edge: float, atr: float, *, favorable_sign: int) -> float:
  105|     """ATR-normalized, tanh-bounded signed distance from `close` to `zone_edge`.
  106| 
  107|     `favorable_sign` is +1 if being ABOVE the edge is the "inside/favorable" reading (e.g. a
  108|     bullish support zone: price above its top edge is fine, price crossing below is a break),
  109|     -1 for the opposite. Returns `0.0` (not NaN) when `atr` is non-positive — matches the
  110|     repo's existing NaN-discipline for degenerate ATR (feature_pipeline.py's `_valid` guards).
  111|     """
  112|     if atr is None or atr <= 0:
  113|         return 0.0
  114|     raw = favorable_sign * (close - zone_edge) / atr
  115|     return math.tanh(raw)

### features.smc.fvg:fvg_distance  (src/features/smc/fvg.py:66-75)
   66| def fvg_distance(window: "Sequence[Candle]", atr: float) -> float:
   67|     """Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
   68|     active (unfilled) FVG's near edge. `0.0` if none exists."""
   69|     zone = find_active_fvg(window)
   70|     if zone is None:
   71|         return 0.0
   72|     close = window[-1].close
   73|     if zone.bullish:
   74|         return signed_atr_distance(close, zone.high, atr, favorable_sign=1)
   75|     return signed_atr_distance(close, zone.low, atr, favorable_sign=-1)
STUBS (callees outside this flow - signature + first docstring line only)
- features.smc.fvg:find_active_fvg  src/features/smc/fvg.py:40  `def find_active_fvg(window: "Sequence[Candle]") -> Optional[Zone]:`  - The most recent UNFILLED FVG as of `window[-1]`. Pure; only inspects `window`.
TRIVIAL (omitted, <= 4 lines): is_mitigated

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
features.smc._geometry.Zone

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


============================== PACKET A-0214 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0214 (tier A) - root features.smc.raw_distance:atr_distance_from_tanh
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): atr_distance_from_tanh
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.smc.raw_distance:atr_distance_from_tanh  (src/features/smc/raw_distance.py:26-32)
   26| def atr_distance_from_tanh(distance: float) -> float:
   27|     """FM-130..139: signed distance in ATR units, `atanh(clip(distance, -c, c))`.
   28| 
   29|     0.0 for 0.0 (no zone, or price on the edge). NaN stays NaN."""
   30|     if math.isnan(distance):
   31|         return math.nan
   32|     return math.atanh(max(-_CLIP, min(_CLIP, float(distance))))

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


============================== PACKET A-0215 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0215 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): rejection_bull_present -> find_live_rejection_blocks -> rejection_bear_present [i] -> rejection_bull_distance [i] -> rejection_bear_distance [i] -> change_of_character [i] -> FeaturePipeline.compute_candle_patterns [i] -> contiguous_mask
- Called from: features.feature_pipeline:FeaturePipeline.compute_smc_features, features.feature_pipeline:FeaturePipeline.run, runtime.bar_structure_snapshot:BarStructureEmitter._choch_block, scripts.research.xau_1009_prereg_h4_lowerwick_3r:h4_patterns, semantics.market.conditions:break_against_momentum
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
### features.smc.rejection:find_live_rejection_blocks  (src/features/smc/rejection.py:28-58)
   28| def find_live_rejection_blocks(
   29|     window: "Sequence[Candle]", k: int,
   30| ) -> tuple[Optional[Zone], Optional[Zone]]:
   31|     """(bullish block, bearish block) still live as of window[-1]. Either may be None."""
   32|     bars = list(window)
   33|     n = len(bars)
   34|     bull: Optional[Zone] = None
   35|     bear: Optional[Zone] = None
   36|     if k < 0 or n < 2 * k + 1:
   37|         return None, None
   38|     for j in range(n - 1 - k, k - 1, -1):
   39|         seg = bars[j - k: j + k + 1]
   40|         c = bars[j]
   41|         later = bars[j + k + 1:]
   42|         if bear is None and c.high == max(b.high for b in seg):
   43|             wick = _cm.upper_wick(c.open, c.high, c.close)
   44|             if wick > 0:
   45|                 body_top = c.high - wick
   46|                 dead = any(b.close > c.high or b.high >= body_top for b in later)
   47|                 if not dead:
   48|                     bear = Zone(high=c.high, low=body_top, formed_at_index=c.index, bullish=False)
   49|         if bull is None and c.low == min(b.low for b in seg):
   50|             wick = _cm.lower_wick(c.open, c.low, c.close)
   51|             if wick > 0:
   52|                 body_bottom = c.low + wick
   53|                 dead = any(b.close < c.low or b.low <= body_bottom for b in later)
   54|                 if not dead:
   55|                     bull = Zone(low=c.low, high=body_bottom, formed_at_index=c.index, bullish=True)
   56|         if bull is not None and bear is not None:
   57|             break
   58|     return bull, bear

### features.smc.rejection:rejection_bull_distance  (src/features/smc/rejection.py:73-82)
   73| def rejection_bull_distance(window: "Sequence[Candle]", k: int, atr: float) -> float:
   74|     """FM-126: signed ATR distance from the close to the bullish block's near edge (body bottom).
   75| 
   76|     0.0 when no block exists, so present == 0 implies distance == 0. Favorable side is above
   77|     that edge, matching order_block_distance on a bullish zone.
   78|     """
   79|     bull, _bear = find_live_rejection_blocks(window, k)
   80|     if bull is None or not window:
   81|         return 0.0
   82|     return signed_atr_distance(window[-1].close, bull.high, atr, favorable_sign=1)

### features.smc.rejection:rejection_bear_distance  (src/features/smc/rejection.py:85-94)
   85| def rejection_bear_distance(window: "Sequence[Candle]", k: int, atr: float) -> float:
   86|     """FM-127: signed ATR distance from the close to the bearish block's near edge (body top).
   87| 
   88|     0.0 when no block exists. Favorable side is below that edge, matching order_block_distance
   89|     on a bearish zone.
   90|     """
   91|     _bull, bear = find_live_rejection_blocks(window, k)
   92|     if bear is None or not window:
   93|         return 0.0
   94|     return signed_atr_distance(window[-1].close, bear.low, atr, favorable_sign=-1)

### features.smc.choch:change_of_character  (src/features/smc/choch.py:20-31)
   20| def change_of_character(break_of_structure: float, trend_bias: float) -> float:
   21|     """Signed {-1, 0, +1}: the direction of a genuine character change, or 0.0 when there is
   22|     no break event, no defined trend to change FROM (`trend_bias == 0`), or the break agrees
   23|     with the prevailing trend (ordinary BOS continuation, not CHoCH).
   24| 
   25|     `break_of_structure` and `trend_bias` are expected in the same {-1, 0, +1}-ish signed
   26|     convention the canonical vector already uses for both features."""
   27|     if break_of_structure == 0 or trend_bias == 0:
   28|         return 0.0
   29|     if (break_of_structure > 0) != (trend_bias > 0):
   30|         return break_of_structure
   31|     return 0.0

### features.feature_pipeline:FeaturePipeline.compute_candle_patterns  (src/features/feature_pipeline.py:983-1001)
  983|     def compute_candle_patterns(self) -> None:
  984|         """Schema v8.0 slots 54-70 plus morning_star at slot 71 (FM-103..FM-120).
  985| 
  986|         All math lives in `features.candle_patterns` (the registered authority); this stage only
  987|         supplies its inputs: OHLC, the canonical price-unit ATR (FM-074 `atr_14_raw`, never the
  988|         close-relative `atr`), and the bar-contiguity mask from `timestamp` (two-bar patterns are
  989|         not formed across session/weekend gaps). Thresholds: `feature_pipeline.candle_patterns`.
  990|         """
  991|         df = self.df
  992|         params = _cp.CandlePatternParams.from_cfg(self._fp_cfg["candle_patterns"])
  993|         contiguous = _cp.contiguous_mask(pd.to_datetime(df["timestamp"]).to_numpy())
  994|         cols = _cp.compute_all(
  995|             df["open"].to_numpy(), df["high"].to_numpy(), df["low"].to_numpy(),
  996|             df["close"].to_numpy(), df["atr_14_raw"].to_numpy(), contiguous, params,
  997|         )
  998|         for name in _cp.PATTERN_COLUMNS:
  999|             df[name] = cols[name]
 1000|         # FM-120 is computed with the pattern block and is not a member of PATTERN_COLUMNS.
 1001|         df["morning_star"] = cols["morning_star"]

### features.candle_patterns:contiguous_mask  (src/features/candle_patterns.py:264-275)
  264| def contiguous_mask(timestamps) -> np.ndarray:
  265|     """True where row i-1 is the immediately preceding bar: timestamp gap == the frame's modal
  266|     positive bar interval. Row 0 (and any frame with < 2 rows) is False."""
  267|     from features.calendar_periods import modal_gap_ns   # CH-timeframe-ssot-v1: the one measurer
  268| 
  269|     ts = np.asarray(timestamps, dtype="datetime64[ns]").astype(np.int64)
  270|     out = np.zeros(len(ts), dtype=bool)
  271|     modal = modal_gap_ns(ts.astype("datetime64[ns]"))
  272|     if modal is None:
  273|         return out
  274|     out[1:] = np.diff(ts) == modal
  275|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:upper_wick  src/features/candle_math.py:35  `def upper_wick(open_: float, high: float, close: float) -> float:`  - Upper rejection wick: high - max(open, close).
- features.candle_math:lower_wick  src/features/candle_math.py:40  `def lower_wick(open_: float, low: float, close: float) -> float:`  - Lower rejection wick: min(open, close) - low.
- features.smc._geometry:signed_atr_distance  src/features/smc/_geometry.py:104  `def signed_atr_distance(close: float, zone_edge: float, atr: float, *, favorable_sign: int) -> float:`  - ATR-normalized, tanh-bounded signed distance from `close` to `zone_edge`.
- features.candle_patterns:compute_all  src/features/candle_patterns.py:295  `def compute_all(o, h, l, c, atr_absolute, contiguous, p: CandlePatternParams) -> dict:`  - Vectorized mirror of the scalar identities. Inputs are 1-D arrays of equal length;
- features.candle_patterns:CandlePatternParams.from_cfg  src/features/candle_patterns.py:78  `def from_cfg(cls, block: dict) -> "CandlePatternParams":`  - Strict: every key of `feature_pipeline.candle_patterns` is required (no silent default).
- features.calendar_periods:modal_gap_ns  src/features/calendar_periods.py:71  `def modal_gap_ns(timestamps, min_share: float = 0.0) -> "int | None":`  - Most common positive gap between consecutive timestamps, in nanoseconds (the measured bar
TRIVIAL (omitted, <= 4 lines): rejection_bull_present, rejection_bear_present

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
features.smc._geometry.Zone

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


============================== PACKET A-0015 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0015 (tier A) - root config_layer.crt_constructor:CRTConstructor.step
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StateMachine.try_sweep_to_displacement -> evaluate_sweep_to_displacement -> directional_impulse -> StateMachine.try_displacement_to_expansion [i] -> evaluate_displacement_to_expansion -> CRTEngine._expansion_stop_breach [i] -> ExecutionEngine.stop_price [i] -> StateMachine.try_expansion_to_retest [i]
- Called from: config_layer.crt_constructor:CRTConstructor.step, config_layer.crt_engine_v2:ExecutionEngine.build_trade, config_layer.parent_crt:ParentCRTTrack._directional_impulse_confirmed, features.crt_state_resolver:CRTStateResolver._expansion_entry_allowed, research.sujan_crt.geometry:detect_displacement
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
### config_layer.crt_engine_v2:StateMachine.try_sweep_to_displacement  (src/config_layer/crt_engine_v2.py:1188-1530)
 1188|     def try_sweep_to_displacement(
 1189|         self, state: EngineState, candle: Candle,
 1190|         ev_logger: Optional[EventLogger] = None
 1191|     ) -> bool:
 1192|         """
 1193|         [PATCH 2] Sweep age check — invalidate if sweep is too old.
 1194|         [PATCH 3] Displacement requires body_ratio AND ATR size.
 1195|         [CH-directional-displacement-contract] Impulse must travel away from
 1196|         the swept side: LONG = bullish close above sweep.price; SHORT = bearish
 1197|         close below sweep.price.
 1198|         """
 1199|         _loc = "crt_engine_v2.StateMachine.try_sweep_to_displacement"
 1200| 
 1201|         # Directional displacement contract (CH-directional-displacement-contract,
 1202|         # user-authorized 2026-08-13). Sweep side sets the intended impulse:
 1203|         #   LONG  = sell-side / range-low sweep  → displacement must be UP
 1204|         #   SHORT = buy-side  / range-high sweep → displacement must be DOWN
 1205|         # Matches build_trade doctrine ("Swept LOW → displaced UP"). Unsigned
 1206|         # energy-only displacement is no longer a legal SWEEP→DISPLACEMENT.
 1207|         direction = (
 1208|             state.sweep_event.direction
 1209|             if state.sweep_event is not None
 1210|             else state.direction
 1211|         )
 1212|         # The rule itself is config_layer.crt_transition_ops (CH-crt-combined-constructor B1,
 1213|         # shared with the resolver and the combined constructor); each failure below only emits
 1214|         # the trace and log it always emitted.
 1215|         _sw = state.sweep_event
 1216|         geo = _OPS.evaluate_sweep_to_displacement(
 1217|             direction=(1 if direction == Direction.LONG
 1218|                        else -1 if direction == Direction.SHORT else 0),
 1219|             open_=candle.open, close=candle.close,
 1220|             body_ratio=candle.body_ratio, candle_range=candle.wick_size,
 1221|             sweep_price=_sw.price if _sw is not None else None,
 1222|             current_index=state.current_candle_index,
 1223|             sweep_index=_sw.candle_index if _sw is not None else None,
 1224|             atr_abs=state.atr_abs,
 1225|             atr_min_displacement=self.config.atr_min_displacement,
 1226|             max_sweep_age_candles=self.config.max_sweep_age_candles,
 1227|             body_ratio_min=self.config.body_ratio_min,
 1228|             atr_multiplier_min=self.config.atr_multiplier_min,
 1229|         )
 1230|         move, thr_move = geo.move, geo.min_move
 1231|         if geo.failure_reason == _OPS.FAIL_DIRECTION_NONE:
 1232|             self._trace_guard(
 1233|                 guard_id="G_SWEEP_DISP_DIR_NONE",
 1234|                 guard_name="displacement_direction_present",
 1235|                 source_location=_loc,
 1236|                 from_state="SWEEP",
 1237|                 candidate_to_state="DISPLACEMENT",
 1238|                 result=False,
 1239|                 operator="direction in {LONG, SHORT}",
 1240|                 operands=[{
 1241|                     "name": "direction", "runtime_value": getattr(direction, "value", str(direction)),
 1242|                     "source_class": "STATE_MEMORY",
 1243|                     "source_name": "sweep_event.direction or state.direction",
 1244|                     "source_location": _loc, "formula_id": None, "feature_id": None, "config_key": None,
 1245|                 }],
 1246|                 thresholds=[],
 1247|                 short_circuit_status="FAIL_RETURN",
 1248|                 failure_reason="direction_none",
 1249|             )
 1250|             return False
 1251| 
 1252|         is_long = direction == Direction.LONG
 1253|         if geo.failure_reason == _OPS.FAIL_LONG_NOT_BULLISH:
 1254|             self._trace_guard(
 1255|                 guard_id="G_SWEEP_DISP_DIR_LONG",
 1256|                 guard_name="long_displacement_must_be_bullish",
 1257|                 source_location=_loc,
 1258|                 from_state="SWEEP",
 1259|                 candidate_to_state="DISPLACEMENT",
 1260|                 result=False,
 1261|                 operator="close > open when LONG",
 1262|                 operands=[
 1263|                     {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1264|                      "source_name": "candle.close", "source_location": _loc,
 1265|                      "formula_id": None, "feature_id": "close", "config_key": None},
 1266|                     {"name": "open", "runtime_value": candle.open, "source_class": "RAW_OHLC",
 1267|                      "source_name": "candle.open", "source_location": _loc,
 1268|                      "formula_id": None, "feature_id": "open", "config_key": None},
 1269|                 ],
 1270|                 thresholds=[],
 1271|                 short_circuit_status="FAIL_RETURN",
 1272|                 failure_reason="long_displacement_not_bullish",
 1273|             )
 1274|             self.log.debug(
 1275|                 f"Displacement REJECTED: LONG requires bullish bar "
 1276|                 f"(open={candle.open:.5f} close={candle.close:.5f})"
 1277|             )
 1278|             return False
 1279|         if geo.failure_reason == _OPS.FAIL_SHORT_NOT_BEARISH:
 1280|             self._trace_guard(
 1281|                 guard_id="G_SWEEP_DISP_DIR_SHORT",
 1282|                 guard_name="short_displacement_must_be_bearish",
 1283|                 source_location=_loc,
 1284|                 from_state="SWEEP",
 1285|                 candidate_to_state="DISPLACEMENT",
 1286|                 result=False,
 1287|                 operator="close < open when SHORT",
 1288|                 operands=[
 1289|                     {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1290|                      "source_name": "candle.close", "source_location": _loc,
 1291|                      "formula_id": None, "feature_id": "close", "config_key": None},
 1292|                     {"name": "open", "runtime_value": candle.open, "source_class": "RAW_OHLC",
 1293|                      "source_name": "candle.open", "source_location": _loc,
 1294|                      "formula_id": None, "feature_id": "open", "config_key": None},
 1295|                 ],
 1296|                 thresholds=[],
 1297|                 short_circuit_status="FAIL_RETURN",
 1298|                 failure_reason="short_displacement_not_bearish",
 1299|             )
 1300|             self.log.debug(
 1301|                 f"Displacement REJECTED: SHORT requires bearish bar "
 1302|                 f"(open={candle.open:.5f} close={candle.close:.5f})"
 1303|             )
 1304|             return False
 1305| 
 1306|         if state.sweep_event is not None:
 1307|             sweep_px = state.sweep_event.price
 1308|             if geo.failure_reason == _OPS.FAIL_LONG_NOT_ABOVE_SWEEP:
 1309|                 self._trace_guard(
 1310|                     guard_id="G_SWEEP_DISP_AWAY_LONG",
 1311|                     guard_name="long_displacement_closes_above_sweep",
 1312|                     source_location=_loc,
 1313|                     from_state="SWEEP",
 1314|                     candidate_to_state="DISPLACEMENT",
 1315|                     result=False,
 1316|                     operator="close > sweep.price when LONG",
 1317|                     operands=[
 1318|                         {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1319|                          "source_name": "candle.close", "source_location": _loc,
 1320|                          "formula_id": None, "feature_id": "close", "config_key": None},
 1321|                         {"name": "sweep_price", "runtime_value": sweep_px, "source_class": "STATE_MEMORY",
 1322|                          "source_name": "sweep_event.price", "source_location": _loc,
 1323|                          "formula_id": None, "feature_id": None, "config_key": None},
 1324|                     ],
 1325|                     thresholds=[],
 1326|                     short_circuit_status="FAIL_RETURN",
 1327|                     failure_reason="long_close_not_above_sweep",
 1328|                 )
 1329|                 self.log.debug(
 1330|                     f"Displacement REJECTED: LONG close={candle.close:.5f} "
 1331|                     f"<= sweep={sweep_px:.5f}"
 1332|                 )
 1333|                 return False
 1334|             if geo.failure_reason == _OPS.FAIL_SHORT_NOT_BELOW_SWEEP:
 1335|                 self._trace_guard(
 1336|                     guard_id="G_SWEEP_DISP_AWAY_SHORT",
 1337|                     guard_name="short_displacement_closes_below_sweep",
 1338|                     source_location=_loc,
 1339|                     from_state="SWEEP",
 1340|                     candidate_to_state="DISPLACEMENT",
 1341|                     result=False,
 1342|                     operator="close < sweep.price when SHORT",
 1343|                     operands=[
 1344|                         {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1345|                          "source_name": "candle.close", "source_location": _loc,
 1346|                          "formula_id": None, "feature_id": "close", "config_key": None},
 1347|                         {"name": "sweep_price", "runtime_value": sweep_px, "source_class": "STATE_MEMORY",
 1348|                          "source_name": "sweep_event.price", "source_location": _loc,
 1349|                          "formula_id": None, "feature_id": None, "config_key": None},
 1350|                     ],
 1351|                     thresholds=[],
 1352|                     short_circuit_status="FAIL_RETURN",
 1353|                     failure_reason="short_close_not_below_sweep",
 1354|                 )
 1355|                 self.log.debug(
 1356|                     f"Displacement REJECTED: SHORT close={candle.close:.5f} "
 1357|                     f">= sweep={sweep_px:.5f}"
 1358|                 )
 1359|                 return False
 1360| 
 1361|         if geo.failure_reason == _OPS.FAIL_MOVE_BELOW_ATR_MIN:
 1362|             self._trace_guard(
 1363|                 guard_id="G_SWEEP_DISP_MOVE",
 1364|                 guard_name="displacement_min_body_move",
 1365|                 source_location=_loc,
 1366|                 from_state="SWEEP",
 1367|                 candidate_to_state="DISPLACEMENT",
 1368|                 result=False,
 1369|                 operator="move >= atr_min_displacement * atr",
 1370|                 operands=[
 1371|                     {"name": "move", "runtime_value": move, "source_class": "CRT_LOCAL_DERIVED",
 1372|                      "source_name": "abs(close-open)", "source_location": _loc,
 1373|                      "formula_id": None, "feature_id": None, "config_key": None},
 1374|                     {"name": "atr", "runtime_value": state.atr_abs, "source_class": "CRT_LOCAL_DERIVED",
 1375|                      # NOT FM-041: FM-041 `atr` is CLOSE-RELATIVE (atr_14_raw/close); state.atr_abs
 1376|                      # is the ABSOLUTE-price SMA(period) of true_range (FM-040) with no first-class
 1377|                      # FM id of its own. Mislabeled FM-041 here until 2026-07-31 (Semantic Layer
 1378|                      # Certification Audit, Tier 1 item 5) -- same bug class FM-050 fixed 2026-07-19.
 1379|                      "source_name": "RangeDetector.compute_atr (absolute ATR, SMA of FM-040 true_range)",
 1380|                      "source_location": _loc,
 1381|                      "formula_id": None, "feature_id": None, "config_key": None},
 1382|                 ],
 1383|                 thresholds=[{
 1384|                     "name": "atr_min_displacement * atr",
 1385|                     "runtime_value": thr_move,
 1386|                     "config_key": "atr_min_displacement",
 1387|                     "config_source": "CRTConfig",
 1388|                     "read_location": _loc,
 1389|                 }],
 1390|                 short_circuit_status="FAIL_RETURN",
 1391|                 failure_reason="move_below_atr_min_displacement",
 1392|             )
 1393|             self.log.debug(f"Displacement REJECTED: move={move:.5f} < threshold")
 1394|             return False
 1395|         # [PATCH 2] Stale sweep guard
 1396|         if state.sweep_event is not None:
 1397|             age = geo.sweep_age
 1398|             if geo.failure_reason == _OPS.FAIL_SWEEP_EXPIRED:
 1399|                 self._trace_guard(
 1400|                     guard_id="G_SWEEP_DISP_AGE",
 1401|                     guard_name="sweep_max_age",
 1402|                     source_location=_loc,
 1403|                     from_state="SWEEP",
 1404|                     candidate_to_state="DISPLACEMENT",
 1405|                     result=False,
 1406|                     operator="age <= max_sweep_age_candles",
 1407|                     operands=[
 1408|                         {"name": "age", "runtime_value": age, "source_class": "STATE_MEMORY",
 1409|                          "source_name": "current_candle_index - sweep_event.candle_index",
 1410|                          "source_location": _loc, "formula_id": None, "feature_id": None, "config_key": None},
 1411|                     ],
 1412|                     thresholds=[{
 1413|                         "name": "max_sweep_age_candles",
 1414|                         "runtime_value": self.config.max_sweep_age_candles,
 1415|                         "config_key": "max_sweep_age_candles",
 1416|                         "config_source": "CRTConfig",
 1417|                         "read_location": _loc,
 1418|                     }],
 1419|                     short_circuit_status="FAIL_RETURN",
 1420|                     failure_reason="sweep_expired",
 1421|                 )
 1422|                 self.log.info(
 1423|                     f"Sweep invalidated: age={age} > max={self.config.max_sweep_age_candles}. "
 1424|                     f"Resetting to RANGE."
 1425|                 )
 1426|                 if ev_logger:
 1427|                     ev_logger.record(
 1428|                         "SWEEP_EXPIRED", candle,
 1429|                         reason=f"age={age} exceeded max_sweep_age_candles={self.config.max_sweep_age_candles}",
 1430|                     )
 1431|                 return False
 1432| 
 1433|         if geo.failure_reason == _OPS.FAIL_BODY_RATIO_BELOW_MIN:
 1434|             self._trace_guard(
 1435|                 guard_id="G_SWEEP_DISP_BODY",
 1436|                 guard_name="body_ratio_min",
 1437|                 source_location=_loc,
 1438|                 from_state="SWEEP",
 1439|                 candidate_to_state="DISPLACEMENT",
 1440|                 result=False,
 1441|                 operator="body_ratio >= body_ratio_min",
 1442|                 operands=[{
 1443|                     "name": "body_ratio", "runtime_value": candle.body_ratio,
 1444|                     "source_class": "CRT_LOCAL_DERIVED",
 1445|                     "source_name": "Candle.body_ratio (FM-010 path)",
 1446|                     "source_location": _loc, "formula_id": "FM-010",
 1447|                     "feature_id": "body_ratio", "config_key": None,
 1448|                 }],
 1449|                 thresholds=[{
 1450|                     "name": "body_ratio_min",
 1451|                     "runtime_value": self.config.body_ratio_min,
 1452|                     "config_key": "body_ratio_min",
 1453|                     "config_source": "CRTConfig",
 1454|                     "read_location": _loc,
 1455|                 }],
 1456|                 short_circuit_status="FAIL_RETURN",
 1457|                 failure_reason="body_ratio_below_min",
 1458|             )
 1459|             self.log.debug(
 1460|                 f"Displacement REJECTED: body_ratio={candle.body_ratio:.3f} "
 1461|                 f"< {self.config.body_ratio_min}"
 1462|             )
 1463|             return False
 1464| 
 1465|         if geo.failure_reason == _OPS.FAIL_WICK_BELOW_ATR_MULT:
 1466|             self._trace_guard(
 1467|                 guard_id="G_SWEEP_DISP_WICK",
 1468|                 guard_name="wick_atr_multiplier_min",
 1469|                 source_location=_loc,
 1470|                 from_state="SWEEP",
 1471|                 candidate_to_state="DISPLACEMENT",
 1472|                 result=False,
 1473|                 operator="wick_size >= atr_multiplier_min * atr",
 1474|                 operands=[
 1475|                     {"name": "wick_size", "runtime_value": candle.wick_size,
 1476|                      "source_class": "CRT_LOCAL_DERIVED",
 1477|                      "source_name": "Candle.wick_size (FM-002 candle_range)",
 1478|                      "source_location": _loc, "formula_id": "FM-002",
 1479|                      "feature_id": "wick_size", "config_key": None},
 1480|                     {"name": "atr", "runtime_value": state.atr_abs,
 1481|                      "source_class": "CRT_LOCAL_DERIVED",
 1482|                      # NOT FM-041 (close-relative) -- see the comment at the sibling site above
 1483|                      # (Semantic Layer Certification Audit, Tier 1 item 5).
 1484|                      "source_name": "RangeDetector.compute_atr (absolute ATR, SMA of FM-040 true_range)",
 1485|                      "source_location": _loc, "formula_id": None,
 1486|                      "feature_id": None, "config_key": None},
 1487|                 ],
 1488|                 thresholds=[{
 1489|                     "name": "atr_multiplier_min * atr",
 1490|                     "runtime_value": self.config.atr_multiplier_min * state.atr_abs,
 1491|                     "config_key": "atr_multiplier_min",
 1492|                     "config_source": "CRTConfig",
 1493|                     "read_location": _loc,
 1494|                 }],
 1495|                 short_circuit_status="FAIL_RETURN",
 1496|                 failure_reason="wick_below_atr_multiplier",
 1497|             )
 1498|             self.log.debug(
 1499|                 f"Displacement REJECTED: wick={candle.wick_size:.5f} "
 1500|                 f"< {self.config.atr_multiplier_min}×ATR"
 1501|             )
 1502|             return False
 1503| 
 1504|         self._trace_guard(
 1505|             guard_id="G_SWEEP_DISP_PASS",
 1506|             guard_name="sweep_to_displacement_all_pass",
 1507|             source_location=_loc,
 1508|             from_state="SWEEP",
 1509|             candidate_to_state="DISPLACEMENT",
 1510|             result=True,
 1511|             operator="ALL_PRIOR_GUARDS_PASS",
 1512|             operands=[
 1513|                 {"name": "move", "runtime_value": move, "source_class": "CRT_LOCAL_DERIVED",
 1514|                  "source_name": "abs(close-open)", "source_location": _loc,
 1515|                  "formula_id": None, "feature_id": None, "config_key": None},
 1516|                 {"name": "body_ratio", "runtime_value": candle.body_ratio,
 1517|                  "source_class": "CRT_LOCAL_DERIVED",
 1518|                  "source_name": "Candle.body_ratio", "source_location": _loc,
 1519|                  "formula_id": "FM-010", "feature_id": "body_ratio", "config_key": None},
 1520|             ],
 1521|             thresholds=[],
 1522|             short_circuit_status="NONE",
 1523|             failure_reason=None,
 1524|         )
 1525|         state.displacement_candle = candle
 1526|         return self._transition(
 1527|             state, CRTState.DISPLACEMENT,
 1528|             f"Displacement | body_ratio={candle.body_ratio:.3f} wick={candle.wick_size:.5f}",
 1529|             candle, ev_logger,
 1530|         )

### config_layer.crt_transition_ops:evaluate_sweep_to_displacement  (src/config_layer/crt_transition_ops.py:55-102)
   55| def evaluate_sweep_to_displacement(
   56|     *,
   57|     direction: int,
   58|     open_: float,
   59|     close: float,
   60|     body_ratio: float,
   61|     candle_range: float,
   62|     sweep_price: Optional[float],
   63|     current_index: int,
   64|     sweep_index: Optional[int],
   65|     atr_abs: float,
   66|     atr_min_displacement: float,
   67|     max_sweep_age_candles: int,
   68|     body_ratio_min: float,
   69|     atr_multiplier_min: float,
   70| ) -> DisplacementCheck:
   71|     """The SWEEP->DISPLACEMENT test, in the engine's order (first failure wins).
   72| 
   73|     ``sweep_price`` / ``sweep_index`` None = no sweep event (the engine then skips the
   74|     away-from-sweep and age checks). ``body_ratio`` and ``candle_range`` are the bar's FM-010 /
   75|     FM-002 values (the engine's ``Candle.body_ratio`` / ``Candle.wick_size``).
   76|     """
   77|     move = body_size(open_, close)
   78|     min_move = atr_min_displacement * atr_abs
   79|     if direction == 0:
   80|         return DisplacementCheck(FAIL_DIRECTION_NONE, move, min_move)
   81|     is_long = direction > 0
   82|     # Body direction alone is SP-002 with an unreachable sweep level (F-074 authority, not a copy).
   83|     if not directional_impulse(open_, close, float("-inf") if is_long else float("inf"),
   84|                                is_long=is_long):
   85|         return DisplacementCheck(FAIL_LONG_NOT_BULLISH if is_long else FAIL_SHORT_NOT_BEARISH,
   86|                                  move, min_move)
   87|     if sweep_price is not None and not directional_impulse(open_, close, sweep_price,
   88|                                                            is_long=is_long):
   89|         return DisplacementCheck(
   90|             FAIL_LONG_NOT_ABOVE_SWEEP if is_long else FAIL_SHORT_NOT_BELOW_SWEEP, move, min_move)
   91|     if move < min_move:
   92|         return DisplacementCheck(FAIL_MOVE_BELOW_ATR_MIN, move, min_move)
   93|     age = None
   94|     if sweep_index is not None:
   95|         age = current_index - sweep_index
   96|         if sweep_age_exceeded(current_index, sweep_index, max_sweep_age_candles):
   97|             return DisplacementCheck(FAIL_SWEEP_EXPIRED, move, min_move, age)
   98|     if body_ratio < body_ratio_min:
   99|         return DisplacementCheck(FAIL_BODY_RATIO_BELOW_MIN, move, min_move, age)
  100|     if atr_abs > 0 and candle_range < atr_multiplier_min * atr_abs:
  101|         return DisplacementCheck(FAIL_WICK_BELOW_ATR_MULT, move, min_move, age)
  102|     return DisplacementCheck(None, move, min_move, age)

### structure.predicates:directional_impulse  (src/structure/predicates.py:95-121)
   95| def directional_impulse(
   96|     open_: float,
   97|     close: float,
   98|     sweep_price: float,
   99|     *,
  100|     is_long: bool,
  101| ) -> bool:
  102|     """The F-074 directional displacement contract (user-authorized 2026-08-13).
  103| 
  104|     The impulse must travel AWAY from the swept side, on its own body, and CLEAR the level
  105|     that was swept:
  106| 
  107|         LONG  (a low was swept):  close > open  AND  close > sweep_price
  108|         SHORT (a high was swept): close < open  AND  close < sweep_price
  109| 
  110|     Unsigned energy-only displacement is not legal — a large bar in the wrong direction is a
  111|     rejection of the setup, not a confirmation of it. This is what F-074 changed.
  112| 
  113|     `is_long` is INHERITED from the sweep that produced `sweep_price`; it is never re-derived
  114|     from this bar. Re-deriving it would reintroduce the exact defect F-074 closed.
  115| 
  116|     Magnitude gates (body quality, ATR-relative size, sweep age) are the CALLER's and are
  117|     deliberately absent here — see the module docstring.
  118|     """
  119|     if is_long:
  120|         return close > open_ and close > sweep_price
  121|     return close < open_ and close < sweep_price

### config_layer.crt_engine_v2:StateMachine.try_displacement_to_expansion  (src/config_layer/crt_engine_v2.py:1532-1713)
 1532|     def try_displacement_to_expansion(
 1533|         self, state: EngineState, candle: Candle,
 1534|         ev_logger: Optional[EventLogger] = None
 1535|     ) -> bool:
 1536|         """
 1537|         [PATCH 3] Strengthened expansion guard.
 1538|         Requires: close > displacement_close AND close_distance ≥ 0.2 × ATR
 1539|         (in addition to directional close > open check).
 1540|         """
 1541|         _loc = "crt_engine_v2.StateMachine.try_displacement_to_expansion"
 1542|         # The rule itself is config_layer.expansion_geometry (shared with CRTStateResolver,
 1543|         # 2026-10-16); each failure below only emits the trace it always emitted.
 1544|         _disp = state.displacement_candle
 1545|         geo = evaluate_displacement_to_expansion(
 1546|             direction=(1 if state.direction == Direction.LONG
 1547|                        else -1 if state.direction == Direction.SHORT else 0),
 1548|             open_=candle.open, close=candle.close,
 1549|             disp_close=_disp.close if _disp is not None else None,
 1550|             atr_abs=state.atr_abs,
 1551|             expansion_atr_min_distance=self.config.expansion_atr_min_distance,
 1552|         )
 1553|         if geo.failure_reason == _XG.FAIL_NO_DISPLACEMENT:
 1554|             self._trace_guard(
 1555|                 guard_id="G_DISP_EXP_NO_DISP",
 1556|                 guard_name="displacement_candle_present",
 1557|                 source_location=_loc,
 1558|                 from_state="DISPLACEMENT",
 1559|                 candidate_to_state="EXPANSION",
 1560|                 result=False,
 1561|                 operator="displacement_candle is not None",
 1562|                 operands=[{"name": "displacement_candle", "runtime_value": None,
 1563|                            "source_class": "STATE_MEMORY", "source_name": "state.displacement_candle",
 1564|                            "source_location": _loc, "formula_id": None, "feature_id": None, "config_key": None}],
 1565|                 thresholds=[],
 1566|                 short_circuit_status="FAIL_RETURN",
 1567|                 failure_reason="no_displacement_candle",
 1568|             )
 1569|             return False
 1570| 
 1571|         disp_close = state.displacement_candle.close
 1572|         is_long  = state.direction == Direction.LONG
 1573|         is_short = state.direction == Direction.SHORT
 1574| 
 1575|         # Basic directional check
 1576|         if geo.failure_reason == _XG.FAIL_LONG_NOT_BULLISH:
 1577|             self._trace_guard(
 1578|                 guard_id="G_DISP_EXP_DIR_LONG",
 1579|                 guard_name="long_requires_bullish_close",
 1580|                 source_location=_loc, from_state="DISPLACEMENT", candidate_to_state="EXPANSION",
 1581|                 result=False, operator="close > open when LONG",
 1582|                 operands=[
 1583|                     {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1584|                      "source_name": "candle.close", "source_location": _loc,
 1585|                      "formula_id": None, "feature_id": "close", "config_key": None},
 1586|                     {"name": "open", "runtime_value": candle.open, "source_class": "RAW_OHLC",
 1587|                      "source_name": "candle.open", "source_location": _loc,
 1588|                      "formula_id": None, "feature_id": "open", "config_key": None},
 1589|                 ],
 1590|                 thresholds=[], short_circuit_status="FAIL_RETURN",
 1591|                 failure_reason="long_not_bullish_bar",
 1592|             )
 1593|             return False
 1594|         if geo.failure_reason == _XG.FAIL_SHORT_NOT_BEARISH:
 1595|             self._trace_guard(
 1596|                 guard_id="G_DISP_EXP_DIR_SHORT",
 1597|                 guard_name="short_requires_bearish_close",
 1598|                 source_location=_loc, from_state="DISPLACEMENT", candidate_to_state="EXPANSION",
 1599|                 result=False, operator="close < open when SHORT",
 1600|                 operands=[
 1601|                     {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1602|                      "source_name": "candle.close", "source_location": _loc,
 1603|                      "formula_id": None, "feature_id": "close", "config_key": None},
 1604|                     {"name": "open", "runtime_value": candle.open, "source_class": "RAW_OHLC",
 1605|                      "source_name": "candle.open", "source_location": _loc,
 1606|                      "formula_id": None, "feature_id": "open", "config_key": None},
 1607|                 ],
 1608|                 thresholds=[], short_circuit_status="FAIL_RETURN",
 1609|                 failure_reason="short_not_bearish_bar",
 1610|             )
 1611|             return False
 1612| 
 1613|         # [PATCH 3] close must extend beyond displacement close
 1614|         if is_long and geo.failure_reason == _XG.FAIL_NOT_BEYOND_DISP_CLOSE:
 1615|             self._trace_guard(
 1616|                 guard_id="G_DISP_EXP_EXT_LONG",
 1617|                 guard_name="long_extends_beyond_disp_close",
 1618|                 source_location=_loc, from_state="DISPLACEMENT", candidate_to_state="EXPANSION",
 1619|                 result=False, operator="close > disp_close",
 1620|                 operands=[
 1621|                     {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1622|                      "source_name": "candle.close", "source_location": _loc,
 1623|                      "formula_id": None, "feature_id": "close", "config_key": None},
 1624|                     {"name": "disp_close", "runtime_value": disp_close, "source_class": "STATE_MEMORY",
 1625|                      "source_name": "displacement_candle.close", "source_location": _loc,
 1626|                      "formula_id": None, "feature_id": None, "config_key": None},
 1627|                 ],
 1628|                 thresholds=[], short_circuit_status="FAIL_RETURN",
 1629|                 failure_reason="close_not_beyond_disp_close",
 1630|             )
 1631|             self.log.debug(
 1632|                 f"Expansion REJECTED: close={candle.close:.5f} ≤ disp_close={disp_close:.5f}"
 1633|             )
 1634|             return False
 1635|         if is_short and geo.failure_reason == _XG.FAIL_NOT_BEYOND_DISP_CLOSE:
 1636|             self._trace_guard(
 1637|                 guard_id="G_DISP_EXP_EXT_SHORT",
 1638|                 guard_name="short_extends_beyond_disp_close",
 1639|                 source_location=_loc, from_state="DISPLACEMENT", candidate_to_state="EXPANSION",
 1640|                 result=False, operator="close < disp_close",
 1641|                 operands=[
 1642|                     {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1643|                      "source_name": "candle.close", "source_location": _loc,
 1644|                      "formula_id": None, "feature_id": "close", "config_key": None},
 1645|                     {"name": "disp_close", "runtime_value": disp_close, "source_class": "STATE_MEMORY",
 1646|                      "source_name": "displacement_candle.close", "source_location": _loc,
 1647|                      "formula_id": None, "feature_id": None, "config_key": None},
 1648|                 ],
 1649|                 thresholds=[], short_circuit_status="FAIL_RETURN",
 1650|                 failure_reason="close_not_beyond_disp_close",
 1651|             )
 1652|             self.log.debug(
 1653|                 f"Expansion REJECTED: close={candle.close:.5f} ≥ disp_close={disp_close:.5f}"
 1654|             )
 1655|             return False
 1656| 
 1657|         # [PATCH 3] ATR-distance guard
 1658|         if state.atr_abs > 0:
 1659|             distance = geo.distance
 1660|             min_distance = geo.min_distance
 1661|             if geo.failure_reason == _XG.FAIL_DISTANCE_BELOW_ATR_MIN:
 1662|                 self._trace_guard(
 1663|                     guard_id="G_DISP_EXP_ATR_DIST",
 1664|                     guard_name="expansion_atr_min_distance",
 1665|                     source_location=_loc, from_state="DISPLACEMENT", candidate_to_state="EXPANSION",
 1666|                     result=False, operator="abs(close-disp_close) >= expansion_atr_min_distance * atr",
 1667|                     operands=[
 1668|                         {"name": "distance", "runtime_value": distance, "source_class": "CRT_LOCAL_DERIVED",
 1669|                          "source_name": "abs(close-disp_close)", "source_location": _loc,
 1670|                          "formula_id": None, "feature_id": None, "config_key": None},
 1671|                         {"name": "atr", "runtime_value": state.atr_abs, "source_class": "CRT_LOCAL_DERIVED",
 1672|                          # NOT FM-041 (close-relative) -- Semantic Layer Certification Audit, Tier 1 item 5.
 1673|                          "source_name": "state.atr_abs (absolute ATR, SMA of FM-040 true_range)",
 1674|                          "source_location": _loc,
 1675|                          "formula_id": None, "feature_id": None, "config_key": None},
 1676|                     ],
 1677|                     thresholds=[{
 1678|                         "name": "expansion_atr_min_distance * atr",
 1679|                         "runtime_value": min_distance,
 1680|                         "config_key": "expansion_atr_min_distance",
 1681|                         "config_source": "CRTConfig",
 1682|                         "read_location": _loc,
 1683|                     }],
 1684|                     short_circuit_status="FAIL_RETURN",
 1685|                     failure_reason="distance_below_atr_min",
 1686|                 )
 1687|                 self.log.debug(
 1688|                     f"Expansion REJECTED: distance={distance:.5f} "
 1689|                     f"< {self.config.expansion_atr_min_distance}×ATR={min_distance:.5f}"
 1690|                 )
 1691|                 return False
 1692| 
 1693|         self._trace_guard(
 1694|             guard_id="G_DISP_EXP_PASS",
 1695|             guard_name="displacement_to_expansion_all_pass",
 1696|             source_location=_loc, from_state="DISPLACEMENT", candidate_to_state="EXPANSION",
 1697|             result=True, operator="ALL_PRIOR_GUARDS_PASS",
 1698|             operands=[
 1699|                 {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
 1700|                  "source_name": "candle.close", "source_location": _loc,
 1701|                  "formula_id": None, "feature_id": "close", "config_key": None},
 1702|                 {"name": "disp_close", "runtime_value": disp_close, "source_class": "STATE_MEMORY",
 1703|                  "source_name": "displacement_candle.close", "source_location": _loc,
 1704|                  "formula_id": None, "feature_id": None, "config_key": None},
 1705|             ],
 1706|             thresholds=[], short_circuit_status="NONE", failure_reason=None,
 1707|         )
 1708|         label = "Bullish" if is_long else "Bearish"
 1709|         return self._transition(
 1710|             state, CRTState.EXPANSION,
 1711|             f"{label} expansion | close={candle.close:.5f} disp_close={disp_close:.5f}",
 1712|             candle, ev_logger,
 1713|         )

### config_layer.expansion_geometry:evaluate_displacement_to_expansion  (src/config_layer/expansion_geometry.py:43-69)
   43| def evaluate_displacement_to_expansion(
   44|     *,
   45|     direction: int,
   46|     open_: float,
   47|     close: float,
   48|     disp_close: Optional[float],
   49|     atr_abs: float,
   50|     expansion_atr_min_distance: float,
   51| ) -> ExpansionGeometry:
   52|     """``direction``: +1 LONG, -1 SHORT, 0 NONE. ``disp_close`` None = no displacement candle."""
   53|     if disp_close is None:
   54|         return ExpansionGeometry(FAIL_NO_DISPLACEMENT)
   55|     if direction > 0 and not (close > open_):
   56|         return ExpansionGeometry(FAIL_LONG_NOT_BULLISH)
   57|     if direction < 0 and not (close < open_):
   58|         return ExpansionGeometry(FAIL_SHORT_NOT_BEARISH)
   59|     if direction > 0 and close <= disp_close:
   60|         return ExpansionGeometry(FAIL_NOT_BEYOND_DISP_CLOSE)
   61|     if direction < 0 and close >= disp_close:
   62|         return ExpansionGeometry(FAIL_NOT_BEYOND_DISP_CLOSE)
   63|     if atr_abs > 0:
   64|         distance = abs(close - disp_close)
   65|         min_distance = expansion_atr_min_distance * atr_abs
   66|         if distance < min_distance:
   67|             return ExpansionGeometry(FAIL_DISTANCE_BELOW_ATR_MIN, distance, min_distance)
   68|         return ExpansionGeometry(None, distance, min_distance)
   69|     return ExpansionGeometry(None)

### config_layer.crt_engine_v2:CRTEngine._expansion_stop_breach  (src/config_layer/crt_engine_v2.py:3473-3485)
 3473|     def _expansion_stop_breach(self, candle: Candle) -> Optional[float]:
 3474|         """retest_stop_guard: the stop price when `candle`'s CLOSE has reached it, else None.
 3475| 
 3476|         The stop is `ExecutionEngine.stop_price` -- the SAME formula `build_trade` trades -- at
 3477|         this bar's ATR. LONG breaches at close <= stop, SHORT at close >= stop (the same
 3478|         comparison `update_trade` uses for an SL touch).
 3479|         """
 3480|         stop = self.executor.stop_price(self.state)
 3481|         if stop is None:
 3482|             return None
 3483|         if self.state.direction == Direction.LONG:
 3484|             return stop if candle.close <= stop else None
 3485|         return stop if candle.close >= stop else None

### config_layer.crt_engine_v2:ExecutionEngine.stop_price  (src/config_layer/crt_engine_v2.py:2533-2556)
 2533|     def stop_price(self, state: EngineState) -> Optional[float]:
 2534|         """The stop `build_trade` would place for the CURRENT state, or None when it cannot be
 2535|         derived (no displacement candle, direction NONE, or `sweep_extreme` without a sweep).
 2536| 
 2537|         Pure: reads state, writes nothing, never touches `last_build_attempt`. Uses the bar's
 2538|         current ATR (`state.atr_abs`), exactly as `build_trade` does when it is called on that
 2539|         bar -- so a guard evaluated each bar asks "would a trade built NOW have its stop here?".
 2540|         """
 2541|         direction = state.direction
 2542|         if state.displacement_candle is None or direction not in (Direction.LONG, Direction.SHORT):
 2543|             return None
 2544|         atr = state.atr_abs
 2545|         if self.sl_anchor == "sweep_extreme":
 2546|             # [K23 F3] Stop where the sweep idea is invalidated: beyond the swept wick extreme.
 2547|             if state.sweep_event is None:
 2548|                 return None
 2549|             _sc = state.sweep_event.candle
 2550|             return (_sc.low - self.config.sl_atr_buffer * atr) if direction == Direction.LONG \
 2551|                 else (_sc.high + self.config.sl_atr_buffer * atr)
 2552|         if direction == Direction.LONG:
 2553|             # Swept LOW → displaced UP → SL below displacement candle low
 2554|             return state.displacement_candle.low - self.config.sl_atr_buffer * atr
 2555|         # Swept HIGH → displaced DOWN → SL above displacement candle high
 2556|         return state.displacement_candle.high + self.config.sl_atr_buffer * atr

### config_layer.crt_engine_v2:StateMachine.try_expansion_to_retest  (src/config_layer/crt_engine_v2.py:1715-1884)
 1715|     def try_expansion_to_retest(
 1716|         self, state: EngineState, candle: Candle, atr: float,
 1717|         ev_logger: Optional[EventLogger] = None
 1718|     ) -> bool:
 1719|         """
 1720|         [PATCH 5] Adaptive retest depth.
 1721|         Ceiling = max(range-based, ATR-based)
 1722|         This prevents over-filtering in low-vol and under-filtering in high-vol.
 1723|         """
 1724|         _loc = "crt_engine_v2.StateMachine.try_expansion_to_retest"
 1725|         if state.active_range is None:
 1726|             self._trace_guard(
 1727|                 guard_id="G_EXP_RET_NO_RANGE",
 1728|                 guard_name="active_range_present",
 1729|                 source_location=_loc, from_state="EXPANSION", candidate_to_state="RETEST",
 1730|                 result=False, operator="active_range is not None",
 1731|                 operands=[{"name": "active_range", "runtime_value": None, "source_class": "STATE_MEMORY",
 1732|                            "source_name": "state.active_range", "source_location": _loc,
 1733|                            "formula_id": None, "feature_id": None, "config_key": None}],
 1734|                 thresholds=[], short_circuit_status="FAIL_RETURN",
 1735|                 failure_reason="no_active_range",
 1736|             )
 1737|             return False
 1738| 
 1739|         rng = state.active_range
 1740| 
 1741|         # [STORY-83.11a] The geometry test ([PATCH 5] adaptive ceiling, [IC-007] min-depth floor,
 1742|         # [PATCH 7] displacement strength) lives in config_layer.retest_geometry so the resolver
 1743|         # calls the SAME rule. This method keeps tracing/telemetry/state commits; the numbers and
 1744|         # the check order are the extracted function's, unchanged.
 1745|         _disp_check = state.displacement_candle
 1746|         _geo = evaluate_retest_geometry(
 1747|             is_long=(state.direction == Direction.LONG),
 1748|             close=candle.close, h_ref=rng.h_ref, l_ref=rng.l_ref, atr=atr,
 1749|             displacement_range=(_disp_check.wick_size if _disp_check is not None else None),
 1750|             displacement_atr=state.atr_abs,
 1751|             retest_depth_max=self.config.retest_depth_max,
 1752|             retest_atr_depth_fraction=self.config.retest_atr_depth_fraction,
 1753|             retest_min_depth_atr_fraction=self.config.retest_min_depth_atr_fraction,
 1754|             max_displacement_strength=self.config.max_displacement_strength,
 1755|         )
 1756|         static_ceiling   = _geo.static_ceiling
 1757|         atr_ceiling      = _geo.atr_ceiling
 1758|         adaptive_ceiling = _geo.adaptive_ceiling
 1759|         depth_abs        = _geo.depth_abs
 1760|         min_depth        = _geo.min_depth
 1761|         # [TELEMETRY] Track every retrace attempt regardless of outcome (RC1: pass candle_ts)
 1762|         if self.telemetry:
 1763|             self.telemetry.on_expansion_retrace_check(
 1764|                 state.current_candle_index, depth_abs, adaptive_ceiling,
 1765|                 candle_ts=candle.timestamp,
 1766|             )
 1767|         if _geo.failure_reason == FAIL_DEPTH_BELOW_MIN:
 1768|             self._trace_guard(
 1769|                 guard_id="G_EXP_RET_MIN_DEPTH",
 1770|                 guard_name="retest_min_depth_floor",
 1771|                 source_location=_loc, from_state="EXPANSION", candidate_to_state="RETEST",
 1772|                 result=False, operator="depth_abs >= retest_min_depth_atr_fraction * atr",
 1773|                 operands=[
 1774|                     {"name": "depth_abs", "runtime_value": depth_abs, "source_class": "CRT_LOCAL_DERIVED",
 1775|                      "source_name": "close - range boundary", "source_location": _loc,
 1776|                      "formula_id": None, "feature_id": None, "config_key": None},
 1777|                     {"name": "atr", "runtime_value": atr, "source_class": "CRT_LOCAL_DERIVED",
 1778|                      # NOT FM-041 (close-relative) -- Semantic Layer Certification Audit, Tier 1 item 5.
 1779|                      "source_name": "state.atr_abs / arg (absolute ATR, SMA of FM-040 true_range)",
 1780|                      "source_location": _loc,
 1781|                      "formula_id": None, "feature_id": None, "config_key": None},
 1782|                 ],
 1783|                 thresholds=[{
 1784|                     "name": "min_depth",
 1785|                     "runtime_value": min_depth,
 1786|                     "config_key": "retest_min_depth_atr_fraction",
 1787|                     "config_source": "CRTConfig",
 1788|                     "read_location": _loc,
 1789|                 }],
 1790|                 short_circuit_status="FAIL_RETURN",
 1791|                 failure_reason="depth_below_min",
 1792|             )
 1793|             return False
 1794| 
 1795|         # Existing ceiling check
 1796|         if _geo.failure_reason == FAIL_DEPTH_ABOVE_CEILING:
 1797|             self._trace_guard(
 1798|                 guard_id="G_EXP_RET_CEILING",
 1799|                 guard_name="retest_adaptive_ceiling",
 1800|                 source_location=_loc, from_state="EXPANSION", candidate_to_state="RETEST",
 1801|                 result=False, operator="depth_abs <= adaptive_ceiling",
 1802|                 operands=[
 1803|                     {"name": "depth_abs", "runtime_value": depth_abs, "source_class": "CRT_LOCAL_DERIVED",
 1804|                      "source_name": "close - range boundary", "source_location": _loc,
 1805|                      "formula_id": None, "feature_id": None, "config_key": None},
 1806|                     {"name": "adaptive_ceiling", "runtime_value": adaptive_ceiling,
 1807|                      "source_class": "CRT_LOCAL_DERIVED",
 1808|                      "source_name": "max(static_ceiling, atr_ceiling)", "source_location": _loc,
 1809|                      "formula_id": None, "feature_id": None, "config_key": None},
 1810|                 ],
 1811|                 thresholds=[
 1812|                     {"name": "retest_depth_max", "runtime_value": self.config.retest_depth_max,
 1813|                      "config_key": "retest_depth_max", "config_source": "CRTConfig",
 1814|                      "read_location": _loc},
 1815|                     {"name": "retest_atr_depth_fraction", "runtime_value": self.config.retest_atr_depth_fraction,
 1816|                      "config_key": "retest_atr_depth_fraction", "config_source": "CRTConfig",
 1817|                      "read_location": _loc},
 1818|                 ],
 1819|                 short_circuit_status="FAIL_RETURN",
 1820|                 failure_reason="depth_above_ceiling",
 1821|             )
 1822|             self.log.debug(
 1823|                 f"Retest REJECTED: depth_abs={depth_abs:.5f} > "
 1824|                 f"adaptive_ceiling={adaptive_ceiling:.5f} "
 1825|                 f"(static={static_ceiling:.5f} atr={atr_ceiling:.5f})"
 1826|             )
 1827|             return False
 1828| 
 1829|         # ── [PATCH 7] Displacement strength ceiling ───────────────────────────
 1830|         # Check BEFORE committing retest state (cheap early exit).
 1831|         # displacement_atr_ratio (FM-028: wick_size ≡ candle_range per F-046, / ATR) >
 1832|         # max_displacement_strength → overextended move. GD-005 closure: math owned by derived_math.
 1833|         # FM-028 ratio computed inside evaluate_retest_geometry via the same registered callable
 1834|         # (features.fm_resolve FM-028, identity == derived_math.displacement_atr_ratio); None when
 1835|         # skipped (no displacement candle or atr_abs <= 0), exactly the prior guard.
 1836|         if _geo.displacement_atr_ratio is not None:
 1837|             _displacement_atr_ratio = _geo.displacement_atr_ratio
 1838|             if _geo.failure_reason == FAIL_OVEREXTENDED_DISPLACEMENT:
 1839|                 self._trace_guard(
 1840|                     guard_id="G_EXP_RET_DISP_STRENGTH",
 1841|                     guard_name="max_displacement_strength",
 1842|                     source_location=_loc, from_state="EXPANSION", candidate_to_state="RETEST",
 1843|                     result=False, operator="displacement_atr_ratio <= max_displacement_strength",
 1844|                     operands=[{
 1845|                         "name": "displacement_atr_ratio", "runtime_value": _displacement_atr_ratio,
 1846|                         "source_class": "CRT_LOCAL_DERIVED",
 1847|                         "source_name": "FM-028(disp.wick_size, atr)",
 1848|                         "source_location": _loc, "formula_id": "FM-028",
 1849|                         "feature_id": "displacement_atr_ratio", "config_key": None,
 1850|                     }],
 1851|                     thresholds=[{
 1852|                         "name": "max_displacement_strength",
 1853|                         "runtime_value": self.config.max_displacement_strength,
 1854|                         "config_key": "max_displacement_strength",
 1855|                         "config_source": "CRTConfig",
 1856|                         "read_location": _loc,
 1857|                     }],
 1858|                     short_circuit_status="FAIL_RETURN",
 1859|                     failure_reason="overextended_displacement",
 1860|                 )
 1861|                 self.log.debug(
 1862|                     f"Retest REJECTED [PATCH 7]: displacement_atr_ratio={_displacement_atr_ratio:.3f} > "
 1863|                     f"max_displacement_strength={self.config.max_displacement_strength:.3f} "
 1864|                     f"— overextended impulse, retest unlikely to sustain"
 1865|                 )
 1866|                 return False
 1867| 
 1868|         # [STORY-83.11b] Everything from here on (cache inputs, retest commit, cached_features,
 1869|         # transition) is `_commit_retest`, shared with the mode-C resolver founding path
 1870|         # (CRTEngine._found_retest_from_resolver) -- one copy, not two. Guard operands and the
 1871|         # transition reason are built here, from this path's own geometry, exactly as before.
 1872|         return self._commit_retest(
 1873|             state, candle, ev_logger,
 1874|             reason=f"Retest | depth_abs={depth_abs:.5f} ceiling={adaptive_ceiling:.5f}",
 1875|             guard_operands=[
 1876|                 {"name": "depth_abs", "runtime_value": depth_abs, "source_class": "CRT_LOCAL_DERIVED",
 1877|                  "source_name": "close - range boundary", "source_location": _loc,
 1878|                  "formula_id": None, "feature_id": None, "config_key": None},
 1879|                 {"name": "adaptive_ceiling", "runtime_value": adaptive_ceiling,
 1880|                  "source_class": "CRT_LOCAL_DERIVED",
 1881|                  "source_name": "max(static, atr ceiling)", "source_location": _loc,
 1882|                  "formula_id": None, "feature_id": None, "config_key": None},
 1883|             ],
 1884|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:StateMachine._trace_guard  src/config_layer/crt_engine_v2.py:1064  `def _trace_guard(self, **kwargs) -> None:`  - Observation-only; never alters control flow. No-op when hooks inactive.
- config_layer.crt_engine_v2:StateMachine._transition  src/config_layer/crt_engine_v2.py:1075  `def _transition(`
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- config_layer.crt_transition_ops:sweep_age_exceeded  src/config_layer/crt_transition_ops.py:50  `def sweep_age_exceeded(current_index: int, sweep_index: int, max_sweep_age_candles: int) -> bool:`  - Engine [PATCH 2]: a sweep older than ``max_sweep_age_candles`` bars is stale (strict >).
- config_layer.retest_geometry:evaluate_retest_geometry  src/config_layer/retest_geometry.py:49  `def evaluate_retest_geometry(`  - Evaluate the EXPANSION->RETEST geometry. Checks run in the engine's order.
- config_layer.crt_engine_v2:StateMachine._commit_retest  src/config_layer/crt_engine_v2.py:1886  `def _commit_retest(`  - Commit a confirmed RETEST: inputs check, retest candle, cached_features, transition.
- config_layer.crt_engine_v2:TelemetryCollector.on_expansion_retrace_check  src/config_layer/crt_engine_v2.py:469  `def on_expansion_retrace_check(`  - Called once per candle in try_expansion_to_retest(), before filtering.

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


============================== PACKET A-0017 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0017 (tier A) - root config_layer.crt_engine_v2:UltronRiskEngine.approve
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UltronRiskEngine.approve -> UltronRiskEngine.compute_score -> UltronRiskEngine.score_sweep -> UltronRiskEngine.score_breakout -> UltronRiskEngine.score_retest -> UltronRiskEngine.score_time -> exchange_sessions_at -> UltronRiskEngine.compute_decay_factor
- Called from: config_layer.crt_engine_v2:CRTEngine._session_name_at, config_layer.crt_engine_v2:UltronRiskEngine.approve_with_soft_conf, research.k23_table.heuristics:compute_heuristics, runtime.crt_bar_driver:SessionLabeler.__call__
KNOWN (already recorded - do NOT re-report these):
- F-004: BitNet is a hard rejection gate WHEN ENABLED (`use_bitnet`); inert on the active config
- F-007: Active production config is v4_multi_2026_06 (governed)
- F-016: On the `patch` branch the active production config is v2_multi_2026_04 (pre-TP3 engine); v4 applies only to the TP3 code line
- F-017: Session policy is NOT a promotable BNBUSDT lever under realistic exits + OOS
- F-018: Active config (patch) lags HEAD code — config↔code split-brain blocks data-gate governance
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 
- F-068: Shadow-memory TTL off-by-one — the `[DEADLOCK FIX]` reset fall-through meant a configured TTL of N yielded only N−1 usable bars; fixed
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_engine_v2:UltronRiskEngine.approve  (src/config_layer/crt_engine_v2.py:2385-2466)
 2385|     def approve(self, state: EngineState) -> tuple[bool, Optional[RejectReason]]:
 2386| 
 2387|         # HARD GATES
 2388|         if self._news_active:
 2389|             self.log.warning(f"REJECTED: {RejectReason.NEWS_FILTER.value}")
 2390|             return False, RejectReason.NEWS_FILTER
 2391| 
 2392|         if self._current_spread_pct > self.config.max_spread_pct:
 2393|             self.log.warning(
 2394|                 f"REJECTED: {RejectReason.HIGH_SPREAD.value} "
 2395|                 f"(spread={self._current_spread_pct:.4f})"
 2396|             )
 2397|             return False, RejectReason.HIGH_SPREAD
 2398| 
 2399|         # BASE SCORE
 2400|         #rs = self.compute_score(state)
 2401|         
 2402| 
 2403|         rs = self.compute_score(state)
 2404|         state.risk_score = rs
 2405| 
 2406|         # -----------------------------
 2407|         # BitNet Validation Layer
 2408|         # -----------------------------
 2409|         # FM-070 (2026-07-31): candles_since_retest_state resolves the historical name
 2410|         # collision with the pipeline's FM-065 (bars-since-SWEEP) — same CH-002 alias pattern.
 2411|         required = ["body_ratio", "displacement_retrace", "displacement_atr_ratio"]
 2412| 
 2413|         if state.cached_features and all(k in state.cached_features for k in required):
 2414|             features = state.cached_features.copy()
 2415|             features["atr"] = state.atr_abs
 2416|             features["candles_since_retest_state"] = _FM_CRT["FM-070"](
 2417|                 state.current_candle_index, state.retest_candle_index
 2418|             )
 2419| 
 2420|             if not hasattr(state, "bitnet_main_score"):
 2421|                 _bn_in = dict(features)
 2422|                 _bn_in["retest_depth"] = float(features["displacement_retrace"])
 2423|                 _bn_in["disp_strength"] = float(features["displacement_atr_ratio"])
 2424|                 _bn_in["candles_since_retest"] = float(features["candles_since_retest_state"])
 2425|                 state.bitnet_main_score = bitnet_score(_bn_in)
 2426| 
 2427|             bitnet_main_score = state.bitnet_main_score
 2428| 
 2429|             self.log.info(f"BitNetMain Score: {bitnet_main_score:.4f}")
 2430| 
 2431|             if bitnet_main_score < self.config.bitnet_main_threshold:
 2432|                 self.log.warning(f"REJECTED BY BITNET MAIN (score={bitnet_main_score:.3f})")
 2433|                 return False, RejectReason.LOW_SCORE, 0.0
 2434|         state.risk_score = rs
 2435| 
 2436|         penalty = 0.0
 2437|         bonus = 0.0
 2438| 
 2439|         # SESSION PENALTY (SOFT)
 2440|         ref_candle = state.retest_candle or state.displacement_candle
 2441|         if ref_candle and self.score_time(ref_candle.timestamp) == 0.0:
 2442|             penalty += 0.10   # reduced
 2443| 
 2444|         # DOUBLE SWEEP
 2445|         if state.sweep_event:
 2446|             if state.sweep_event.double_confirmed:
 2447|                 bonus += 0.10
 2448|             
 2449| 
 2450|         adjusted_score = rs.final - penalty + bonus
 2451| 
 2452|         if adjusted_score < self.config.score_threshold:
 2453|             self.log.warning(
 2454|                 f"REJECTED: {RejectReason.LOW_SCORE.value} "
 2455|                 f"(raw={rs.final:.3f} adjusted={adjusted_score:.3f} "
 2456|                 f"penalty={penalty:.3f} bonus={bonus:.3f})"
 2457|             )
 2458|             return False, RejectReason.LOW_SCORE
 2459| 
 2460|         self.log.info(
 2461|             f"APPROVED | raw={rs.final:.3f} adjusted={adjusted_score:.3f} "
 2462|             f"penalty={penalty:.3f} bonus={bonus:.3f} "
 2463|             f"risk_pct={self.resolve_risk_pct(adjusted_score):.3f}"
 2464|         )
 2465| 
 2466|         return True, None

### config_layer.crt_engine_v2:UltronRiskEngine.compute_score  (src/config_layer/crt_engine_v2.py:2204-2226)
 2204|     def compute_score(self, state: EngineState) -> RiskScore:
 2205|         # [PLAN-002] HOW-owned weights (default tuple == legacy literals → parity)
 2206|         rs = RiskScore(weights=tuple(self.config.risk_score_weights))
 2207|         if state.sweep_event and state.active_range:
 2208|             rs.sweep_score = self.score_sweep(state.sweep_event, state.active_range)
 2209|         if state.displacement_candle:
 2210|             rs.breakout_score = self.score_breakout(state.displacement_candle, state.atr_abs)
 2211|         if state.retest_candle and state.active_range:
 2212|             rs.retest_score = self.score_retest(
 2213|                 state.retest_candle, state.active_range, state.direction, state.atr_abs
 2214|             )
 2215|         ref_candle = state.retest_candle or state.displacement_candle
 2216|         if ref_candle:
 2217|             rs.time_score = self.score_time(ref_candle.timestamp)
 2218| 
 2219|         rs.decay_factor = self.compute_decay_factor(state)   # [PATCH 6]
 2220| 
 2221|         self.log.info(
 2222|             f"RiskScore | sweep={rs.sweep_score:.3f} breakout={rs.breakout_score:.3f} "
 2223|             f"retest={rs.retest_score:.3f} time={rs.time_score:.3f} "
 2224|             f"decay={rs.decay_factor:.3f} FINAL={rs.final:.3f}"
 2225|         )
 2226|         return rs

### config_layer.crt_engine_v2:UltronRiskEngine.score_sweep  (src/config_layer/crt_engine_v2.py:2144-2150)
 2144|     def score_sweep(self, sweep: SweepEvent, active_range: Range) -> float:
 2145|         base = 0.6
 2146|         double_bonus = 0.4 if sweep.double_confirmed else 0.0
 2147|         ref = active_range.h_ref if sweep.direction == Direction.SHORT else active_range.l_ref
 2148|         overshoot = abs(sweep.price - ref)
 2149|         proximity_penalty = min(overshoot / active_range.size, 0.2) if active_range.size > 0 else 0.2
 2150|         return min(max(0.0, base + double_bonus - proximity_penalty), 1.0)

### config_layer.crt_engine_v2:UltronRiskEngine.score_retest  (src/config_layer/crt_engine_v2.py:2158-2173)
 2158|     def score_retest(self, retest_candle: Candle, active_range: Range, direction: Direction, atr: float) -> float:
 2159|         """
 2160|         [PATCH 5] Adaptive depth ceiling used in scoring too.
 2161|         Depth from boundary → lower = better.
 2162|         """
 2163|         if direction == Direction.LONG:
 2164|             depth_abs = retest_candle.close - active_range.l_ref
 2165|         else:
 2166|             depth_abs = active_range.h_ref - retest_candle.close
 2167| 
 2168|         static_ceiling  = self.config.retest_depth_max * active_range.size
 2169|         atr_ceiling      = self.config.retest_atr_depth_fraction * atr if atr > 0 else static_ceiling
 2170|         adaptive_ceiling = max(static_ceiling, atr_ceiling)
 2171| 
 2172|         score = max(0.0, 1.0 - depth_abs / adaptive_ceiling) if adaptive_ceiling > 0 else 0.0
 2173|         return score

### config_layer.crt_engine_v2:UltronRiskEngine.score_time  (src/config_layer/crt_engine_v2.py:2175-2186)
 2175|     def score_time(self, timestamp: datetime) -> float:
 2176|         if self.exchange_windows is not None:   # [K23 F2] exact per-date exchange windows
 2177|             from features.broker_clock import exchange_sessions_at
 2178|             matches = len(exchange_sessions_at(timestamp, self.exchange_windows))
 2179|         else:
 2180|             t = timestamp.time()
 2181|             matches = sum(1 for start, end in self.config.session_windows.values() if start <= t <= end)
 2182|         if matches >= 2:
 2183|             return 1.0
 2184|         if matches == 1:
 2185|             return 0.8
 2186|         return 0.0

### features.broker_clock:exchange_sessions_at  (src/features/broker_clock.py:162-181)
  162| def exchange_sessions_at(
  163|     utc_ts: datetime, windows: Mapping[str, ExchangeWindow]
  164| ) -> tuple[str, ...]:
  165|     """Names of every session whose EXCHANGE-local window contains this bar, in declared order.
  166| 
  167|     CH-corpus-clock-contract-v1: `utc_ts` is the bar's CANONICAL UTC timestamp (the corpus SSOT
  168|     already normalized the source clock, once). It is mapped to each session's own IANA zone, so
  169|     the London/EU-DST and NY/US-DST shifts (and the US/EU mismatch weeks) are exact per instant.
  170|     Half-open ``open <= t < close`` because MT5 stamps are bar OPEN (F-098): the bar opening at
  171|     the close time belongs to the next period. No broker conversion happens here any more.
  172|     """
  173|     utc = utc_ts
  174|     if utc.tzinfo is None:
  175|         utc = utc.replace(tzinfo=timezone.utc)
  176|     hits = []
  177|     for name, w in windows.items():
  178|         local_t = utc.astimezone(w.tz).time()
  179|         if w.open <= local_t < w.close:
  180|             hits.append(name)
  181|     return tuple(hits)

### config_layer.crt_engine_v2:UltronRiskEngine.compute_decay_factor  (src/config_layer/crt_engine_v2.py:2188-2202)
 2188|     def compute_decay_factor(self, state: EngineState) -> float:
 2189|         """
 2190|         [PATCH 6] Exponential decay based on candles elapsed since retest confirmation.
 2191|         decay = exp(-lambda * candles_since_retest)
 2192|         At 0 candles: factor=1.0. At 10 candles (λ=0.10): factor≈0.37.
 2193|         """
 2194|         candles_elapsed = state.current_candle_index - state.retest_candle_index
 2195|         if candles_elapsed <= 0:
 2196|             return 1.0
 2197|         factor = math.exp(-self.config.score_decay_lambda * candles_elapsed)
 2198|         self.log.debug(
 2199|             f"DecayFactor | elapsed={candles_elapsed} λ={self.config.score_decay_lambda} "
 2200|             f"factor={factor:.4f}"
 2201|         )
 2202|         return factor
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.bitnet_inference:bitnet_score  src/bitnet/bitnet_inference.py:325  `def bitnet_score(features: dict) -> float:`  - Input:  CRT features dict (canonical keys only)
- config_layer.crt_engine_v2:UltronRiskEngine.resolve_risk_pct  src/config_layer/crt_engine_v2.py:2228  `def resolve_risk_pct(self, final_score: float) -> float:`  - [PATCH: Proportional sizing] Map score to position risk %.
TRIVIAL (omitted, <= 4 lines): UltronRiskEngine.score_breakout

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


============================== PACKET A-0019 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0019 (tier A) - root config_layer.crt_engine_v2:CRTEngine.from_production
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTEngine.from_production -> CRTEngine.from_setup -> CRTEngine.intrabar_exits [i] -> CRTEngine.get_state_contract [i] -> CRTEngine.set_news [i] -> UltronRiskEngine.set_news_flag [i] -> CRTEngine.set_spread [i]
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
### config_layer.crt_engine_v2:CRTEngine.from_production  (src/config_layer/crt_engine_v2.py:3135-3145)
 3135|     def from_production(cls, config: CRTConfig, version: Optional[str] = None, *,
 3136|                         sweep_tracer: Optional[SweepTraceLogger] = None,
 3137|                         intrabar_exits: Optional[bool] = None) -> "CRTEngine":
 3138|         """Engine whose behaviour keys come from the declared production config ``version``
 3139|         (ACTIVE_VERSION when None) via ``Setup.from_prod_config`` -- fail closed on any
 3140|         missing key. ``config`` is the CRTConfig (e.g. ConfigBuilder.from_production)."""
 3141|         from config_layer.production_config import get_active_version
 3142|         from config_layer.setup import Setup
 3143| 
 3144|         return cls.from_setup(config, Setup.from_prod_config(version or get_active_version()),
 3145|                               sweep_tracer=sweep_tracer, intrabar_exits=intrabar_exits)

### config_layer.crt_engine_v2:CRTEngine.from_setup  (src/config_layer/crt_engine_v2.py:3148-3164)
 3148|     def from_setup(cls, config: CRTConfig, setup, *,
 3149|                    sweep_tracer: Optional[SweepTraceLogger] = None,
 3150|                    intrabar_exits: Optional[bool] = None) -> "CRTEngine":
 3151|         """Engine for a resolved ``config_layer.setup.Setup`` (every behaviour key declared).
 3152| 
 3153|         Build the Setup with ``Setup.from_prod_config(version)``; the CRTConfig with
 3154|         ``ConfigBuilder.from_production(instrument, version)``.
 3155|         """
 3156|         return cls(config, sweep_tracer, intrabar_exits,
 3157|                    htf_reset_exempt_sweep=setup.htf_reset_exempt_sweep,
 3158|                    sl_anchor=setup.sl_anchor,
 3159|                    exchange_session_windows=setup.exchange_session_windows,
 3160|                    target_policy=setup.target_policy,
 3161|                    trade_ttl_candles=setup.trade_ttl_candles,
 3162|                    decider=setup.decider,
 3163|                    entry_semantics=setup.entry_semantics,
 3164|                    retest_stop_guard=setup.retest_stop_guard)

### config_layer.crt_engine_v2:CRTEngine.intrabar_exits  (src/config_layer/crt_engine_v2.py:3167-3176)
 3167|     def intrabar_exits(self) -> bool:
 3168|         """The RESOLVED exit-trigger model this instance actually runs (read-only).
 3169| 
 3170|         [CH-measurement-basis-declaration] Exposes ``self._intrabar_exits`` (resolved
 3171|         once at construction — see the precedence comment above) so a caller can
 3172|         declare the same tie_break the engine actually applied, rather than assuming
 3173|         it from the config's own ``exit_model`` key, which the env-var override can
 3174|         silently disagree with.
 3175|         """
 3176|         return self._intrabar_exits

### config_layer.crt_engine_v2:CRTEngine.get_state_contract  (src/config_layer/crt_engine_v2.py:3178-3184)
 3178|     def get_state_contract(self, state_id: Optional[str] = None):
 3179|         """Return the Phase-1 StateContract for ``state_id`` or the current SM state.
 3180| 
 3181|         Inspection only — does not resolve features or dispatch models.
 3182|         """
 3183|         sid = state_id or self.state.current_state.name
 3184|         return self.state_contracts.get(sid)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
TRIVIAL (omitted, <= 4 lines): CRTEngine.set_news, UltronRiskEngine.set_news_flag, CRTEngine.set_spread

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.set_spread[2], cls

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


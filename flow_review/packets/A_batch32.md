
============================== PACKET A-0179 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0179 (tier A) - root features.level_lifecycle:LevelBook.add
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LevelBook.add -> LevelBook.step [i] -> LiveSweepState.step [i] -> nearest_active_levels [i] -> LevelBook.active_prices [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.level_lifecycle:LevelBook.add  (src/features/level_lifecycle.py:56-63)
   56|     def add(self, price: float, side: str, *, formed_at: int, available_at: int) -> int:
   57|         if side not in (UPPER, LOWER):
   58|             raise ValueError(f"LevelBook: side {side!r}")
   59|         key = len(self.levels)
   60|         self.levels.append(BookLevel(key, float(price), side, int(formed_at), int(available_at)))
   61|         self._pending.append(key)
   62|         self._pending.sort(key=lambda j: (self.levels[j].available_at, j))
   63|         return key

### features.level_lifecycle:LevelBook.step  (src/features/level_lifecycle.py:65-84)
   65|     def step(self, i: int, high: float, low: float, close: float) -> StepResult:
   66|         while self._pending and self.levels[self._pending[0]].available_at <= i:
   67|             self._active.append(self._pending.pop(0))
   68|         swept, broken, keep = [], [], []
   69|         for j in self._active:
   70|             lvl = self.levels[j]
   71|             if lvl.side == UPPER:
   72|                 is_swept, is_broken = swept_high(high, close, lvl.price), close > lvl.price
   73|             else:
   74|                 is_swept, is_broken = swept_low(low, close, lvl.price), close < lvl.price
   75|             if is_swept:
   76|                 swept.append(j)
   77|                 self.ended[j] = ("SWEPT", i)
   78|             elif is_broken:
   79|                 broken.append(j)
   80|                 self.ended[j] = ("BROKEN", i)
   81|             else:
   82|                 keep.append(j)
   83|         self._active = keep
   84|         return StepResult(tuple(swept), tuple(broken))

### features.level_lifecycle:LiveSweepState.step  (src/features/level_lifecycle.py:106-128)
  106|     def step(self, highs: Sequence[float], lows: Sequence[float], close: float,
  107|              swing_high: bool, swing_low: bool) -> dict:
  108|         """`highs`/`lows` = the OHLC history ending at this bar (only the last k+1 are read);
  109|         `swing_high`/`swing_low` = this bar's FC1-A causal publication flags."""
  110|         self.bar += 1
  111|         i, k = self.bar, self.k
  112|         if len(highs) > k:
  113|             if swing_high:
  114|                 self.book.add(highs[-1 - k], UPPER, formed_at=i - k, available_at=i)
  115|             if swing_low:
  116|                 self.book.add(lows[-1 - k], LOWER, formed_at=i - k, available_at=i)
  117|         sides = self.book.step(i, highs[-1], lows[-1], close).sides(self.book)
  118|         up, down = UPPER in sides, LOWER in sides
  119|         self._up = (self._up + [up])[-self.window:]
  120|         self._down = (self._down + [down])[-self.window:]
  121|         if up or down:
  122|             self.last_event = i
  123|         return {
  124|             "liquidity_sweep": 1.0 if up else (-1.0 if down else 0.0),           # FM-090
  125|             "sweep_detected": 1.0 if (up or down) else 0.0,                       # FM-091
  126|             "double_sweep": 1.0 if (any(self._up) and any(self._down)) else 0.0,  # FM-092
  127|             "candles_since_sweep": 0.0 if self.last_event is None else float(i - self.last_event),  # FM-093
  128|         }

### features.level_lifecycle:nearest_active_levels  (src/features/level_lifecycle.py:164-191)
  164| def nearest_active_levels(high: Sequence[float], low: Sequence[float], close: Sequence[float],
  165|                           swing_high: Sequence[float], swing_low: Sequence[float], *, k: int):
  166|     """FM-140 / FM-141: price of the nearest still-ACTIVE swing level on each side, per bar.
  167| 
  168|     Same book as `swing_level_sweeps` (swing_pivot(k) levels, MKT-L01 lifecycle), read after bar i
  169|     is stepped, so a level swept or broken on bar i is already gone. An ACTIVE upper level is never
  170|     below the close (a close above it breaks it), so the nearest upper level is the lowest active
  171|     upper price; the nearest lower level is the highest active lower price. NaN when a side has no
  172|     active level. Returns float64 arrays (upper, lower).
  173|     """
  174|     h = np.asarray(high, dtype=float)
  175|     lo = np.asarray(low, dtype=float)
  176|     c = np.asarray(close, dtype=float)
  177|     sh = np.asarray(swing_high)
  178|     sl = np.asarray(swing_low)
  179|     n = len(c)
  180|     book = LevelBook()
  181|     upper = np.full(n, np.nan)
  182|     lower = np.full(n, np.nan)
  183|     for i in range(n):
  184|         _publish_swings(book, i, h, lo, sh, sl, k)
  185|         book.step(i, h[i], lo[i], c[i])
  186|         ups, downs = book.active_prices(UPPER), book.active_prices(LOWER)
  187|         if ups:
  188|             upper[i] = min(ups)
  189|         if downs:
  190|             lower[i] = max(downs)
  191|     return upper, lower
STUBS (callees outside this flow - signature + first docstring line only)
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
- features.level_lifecycle:StepResult.sides  src/features/level_lifecycle.py:42  `def sides(self, book: "LevelBook") -> set:`
- features.level_lifecycle:_publish_swings  src/features/level_lifecycle.py:156  `def _publish_swings(book: LevelBook, i: int, h, lo, sh, sl, k: int) -> None:`  - Add the swing_pivot(k) levels published at bar i (FC1-A: pivot at i-k, available at i).
TRIVIAL (omitted, <= 4 lines): LevelBook.active_prices

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.step[5]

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


============================== PACKET A-0180 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0180 (tier A) - root features.magnitude_states:MagnitudeStateEncoder.__init__
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MagnitudeStateEncoder.__init__ -> MagnitudeStateEncoder.magnitude_features [i] -> MagnitudeStateEncoder.spec [i]
- Called from: scripts.research.build_bar_matrix:build_bar_matrix, scripts.research.xauusd_episode_semantic_reconstruction:main

CODE (only these functions are under review; STUBS are context only)
### features.magnitude_states:MagnitudeStateEncoder.__init__  (src/features/magnitude_states.py:106-182)
  106|     def __init__(
  107|         self,
  108|         ontology: dict | None = None,
  109|         state_encoder: FeatureStateEncoder | None = None,
  110|     ):
  111|         ont = ontology if ontology is not None else load_ontology()
  112|         self._state_encoder = (
  113|             state_encoder if state_encoder is not None else FeatureStateEncoder(ont)
  114|         )
  115|         specs: dict[str, MagnitudeBandSpec] = {}
  116| 
  117|         for section in _ITERATED_SECTIONS:
  118|             for name, spec in (ont.get(section) or {}).items():
  119|                 if not isinstance(spec, dict):
  120|                     continue
  121|                 edges = spec.get("band_edges")
  122|                 if edges is None:
  123|                     continue
  124|                 if name not in MAGNITUDE_STATE_NAMES:
  125|                     # Allow future banded identities only when listed — fail closed on surprise.
  126|                     raise ValueError(
  127|                         f"ontology {section}.{name}: has band_edges but is not in "
  128|                         f"MAGNITUDE_STATE_NAMES {MAGNITUDE_STATE_NAMES}"
  129|                     )
  130|                 if not isinstance(edges, (list, tuple)) or len(edges) < 1:
  131|                     raise ValueError(
  132|                         f"ontology {section}.{name}: band_edges must be a non-empty list"
  133|                     )
  134|                 edge_t = tuple(float(e) for e in edges)
  135|                 src = spec.get("source_feature")
  136|                 if not isinstance(src, str) or not src:
  137|                     raise ValueError(
  138|                         f"ontology {section}.{name}: source_feature required for magnitude bands"
  139|                     )
  140|                 transform = str(spec.get("source_transform") or "identity")
  141|                 if transform not in _VALID_TRANSFORMS:
  142|                     raise ValueError(
  143|                         f"ontology {section}.{name}: source_transform {transform!r} "
  144|                         f"not in {sorted(_VALID_TRANSFORMS)}"
  145|                     )
  146|                 states = spec.get("states") or []
  147|                 if not states:
  148|                     raise ValueError(
  149|                         f"ontology {section}.{name}: magnitude identity requires non-empty states"
  150|                     )
  151|                 n_bins = len(edge_t) + 1
  152|                 if len(states) != n_bins:
  153|                     raise ValueError(
  154|                         f"ontology {section}.{name}: expected {n_bins} states for "
  155|                         f"{len(edge_t)} edges, got {len(states)}"
  156|                     )
  157|                 # Must be registered with FeatureStateEncoder as non-vector stateful.
  158|                 if name not in self._state_encoder.stateful_features:
  159|                     raise ValueError(
  160|                         f"ontology {section}.{name}: states not loaded by FeatureStateEncoder"
  161|                     )
  162|                 if self._state_encoder.spec(name).vector_index is not None:
  163|                     raise ValueError(
  164|                         f"ontology {section}.{name}: magnitude states must be non-vector "
  165|                         "(continuous source stays on its own vector slot)"
  166|                     )
  167|                 specs[name] = MagnitudeBandSpec(
  168|                     name=name,
  169|                     fm_id=str(spec.get("id") or ""),
  170|                     section=section,
  171|                     source_feature=src,
  172|                     source_transform=transform,
  173|                     band_edges=edge_t,
  174|                     n_bins=n_bins,
  175|                 )
  176| 
  177|         missing = [n for n in MAGNITUDE_STATE_NAMES if n not in specs]
  178|         if missing:
  179|             raise ValueError(
  180|                 f"MagnitudeStateEncoder: ontology missing banded identities {missing}"
  181|             )
  182|         self._specs = specs
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
TRIVIAL (omitted, <= 4 lines): MagnitudeStateEncoder.magnitude_features, MagnitudeStateEncoder.spec

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.spec[3]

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


============================== PACKET A-0181 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0181 (tier A) - root features.magnitude_states:MagnitudeStateEncoder.classify_features
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MagnitudeStateEncoder.classify_features -> MagnitudeStateEncoder.classify_value -> MagnitudeStateEncoder.continuous_to_code -> percentile_rank -> bin_ordered
- Called from: scripts.research.build_bar_matrix:build_bar_matrix, scripts.research.xauusd_episode_semantic_reconstruction:_reconstruct_one

CODE (only these functions are under review; STUBS are context only)
### features.magnitude_states:MagnitudeStateEncoder.classify_features  (src/features/magnitude_states.py:236-265)
  236|     def classify_features(
  237|         self,
  238|         features: Mapping[str, float],
  239|         *,
  240|         series_context: Mapping[str, Sequence[float]] | None = None,
  241|     ) -> dict[str, str]:
  242|         """Classify all magnitude identities from a feature map (+ optional series).
  243| 
  244|         Missing *source* features RAISE (no silent skip). Percentile transforms without
  245|         series_context[source] become X_UNMAPPED rather than inventing ranks.
  246|         """
  247|         series_context = series_context or {}
  248|         out: dict[str, str] = {}
  249|         missing_src: list[str] = []
  250|         for name, ms in self._specs.items():
  251|             if ms.source_feature not in features:
  252|                 missing_src.append(f"{name}←{ms.source_feature}")
  253|                 continue
  254|             series = series_context.get(ms.source_feature)
  255|             out[name] = self.classify_value(
  256|                 name,
  257|                 float(features[ms.source_feature]),
  258|                 series=series,
  259|             )
  260|         if missing_src:
  261|             raise KeyError(
  262|                 f"classify_features(): required source features absent: {missing_src} "
  263|                 "(no defaults — pass continuous measurements for every magnitude identity)"
  264|             )
  265|         return out

### features.magnitude_states:MagnitudeStateEncoder.classify_value  (src/features/magnitude_states.py:223-234)
  223|     def classify_value(
  224|         self,
  225|         name: str,
  226|         continuous_value: float,
  227|         *,
  228|         series: Sequence[float] | None = None,
  229|     ) -> str:
  230|         """Continuous measurement → declared magnitude state name (or X_ marker)."""
  231|         code = self.continuous_to_code(name, continuous_value, series=series)
  232|         if code is None:
  233|             return f"{X_PREFIX}UNMAPPED({continuous_value!r})"
  234|         return self._state_encoder.classify_value(name, float(code))

### features.magnitude_states:MagnitudeStateEncoder.continuous_to_code  (src/features/magnitude_states.py:191-221)
  191|     def continuous_to_code(
  192|         self,
  193|         name: str,
  194|         continuous_value: float,
  195|         *,
  196|         series: Sequence[float] | None = None,
  197|     ) -> int | None:
  198|         """Return integer bin code, or None when the transform cannot be evaluated."""
  199|         ms = self._specs[name]
  200|         v = float(continuous_value)
  201|         if not math.isfinite(v):
  202|             return None
  203|         transform = ms.source_transform
  204|         if transform == "identity":
  205|             x = v
  206|         elif transform == "series_percentile":
  207|             if series is None:
  208|                 return None
  209|             x = percentile_rank(v, series)
  210|             if not math.isfinite(x):
  211|                 return None
  212|         elif transform == "abs_series_percentile":
  213|             if series is None:
  214|                 return None
  215|             abs_series = [abs(float(s)) for s in series]
  216|             x = percentile_rank(abs(v), abs_series)
  217|             if not math.isfinite(x):
  218|                 return None
  219|         else:
  220|             raise ValueError(f"unknown transform {transform!r}")
  221|         return bin_ordered(x, ms.band_edges)

### features.magnitude_states:percentile_rank  (src/features/magnitude_states.py:82-92)
   82| def percentile_rank(value: float, series: Sequence[float]) -> float:
   83|     """Midrank percentile in [0, 1] of *value* among finite *series* members.
   84| 
   85|     Fail-closed: empty / all-non-finite series → nan (caller emits X_ marker).
   86|     """
   87|     vals = [float(x) for x in series if math.isfinite(float(x))]
   88|     if not vals or not math.isfinite(value):
   89|         return float("nan")
   90|     less = sum(1 for x in vals if x < value)
   91|     equal = sum(1 for x in vals if x == value)
   92|     return (less + 0.5 * equal) / len(vals)

### features.magnitude_states:bin_ordered  (src/features/magnitude_states.py:56-79)
   56| def bin_ordered(value: float, edges: Sequence[float]) -> int:
   57|     """Map a finite scalar into bin index using ascending half-open edges.
   58| 
   59|     edges = [e0, e1, ..., e_{k-1}] → k+1 bins:
   60|       0: x < e0
   61|       1: e0 <= x < e1
   62|       ...
   63|       k: x >= e_{k-1}
   64|     """
   65|     if not math.isfinite(value):
   66|         raise ValueError(f"bin_ordered requires finite value, got {value!r}")
   67|     if not edges:
   68|         raise ValueError("bin_ordered requires non-empty edges")
   69|     prev = None
   70|     for i, e in enumerate(edges):
   71|         ef = float(e)
   72|         if not math.isfinite(ef):
   73|             raise ValueError(f"non-finite band edge {e!r}")
   74|         if prev is not None and ef < prev:
   75|             raise ValueError(f"band_edges must be non-decreasing, got {list(edges)}")
   76|         prev = ef
   77|         if value < ef:
   78|             return i
   79|     return len(edges)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify_value[2]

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


============================== PACKET A-0184 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0184 (tier A) - root features.market_context:ContextDimension.to_dict
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ContextDimension.to_dict -> TemporalContext.to_dict [i] -> MarketContext.describe [i] -> MarketContext.to_dict [i] -> MarketContextBuilder.dimensions [i] -> MarketContextBuilder.unresolved_continuous [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.market_context:ContextDimension.to_dict  (src/features/market_context.py:111-129)
  111|     def to_dict(self) -> dict:
  112|         return {
  113|             "category": self.category,
  114|             "status": self.status,
  115|             "observed_count": self.observed_count,
  116|             "known_count": self.known_count,
  117|             "expected_vector_bound": list(self.expected_vector_bound),
  118|             "absent_optional": list(self.absent_optional),
  119|             "features": {
  120|                 f: {
  121|                     "state": rec.state,
  122|                     "known": rec.known,
  123|                     "source": rec.source,
  124|                     "fm_id": rec.fm_id,
  125|                     "vector_bound": rec.vector_bound,
  126|                 }
  127|                 for f, rec in self.features.items()
  128|             },
  129|         }

### features.market_context:TemporalContext.to_dict  (src/features/market_context.py:143-152)
  143|     def to_dict(self) -> dict:
  144|         return {
  145|             "observed_time_context": dict(self.observed_time_context),
  146|             "session_owner": self.session_owner,
  147|             "causality": self.causality,
  148|             "inferred_episode_causality": self.causality,  # alias for contract wording
  149|             "causality_note": self.causality_note,
  150|             "session_state": self.session_state,
  151|             "session_known": self.session_known,
  152|         }

### features.market_context:MarketContext.describe  (src/features/market_context.py:172-187)
  172|     def describe(self) -> str:
  173|         """Multi-line human rendering — the literal 'what is happening in the market?' answer."""
  174|         lines = []
  175|         for category, feats in self.dimensions.items():
  176|             parts = ", ".join(f"{state} ({feat})" for feat, state in feats.items())
  177|             lines.append(f"{category}: {parts}")
  178|         if self.temporal is not None:
  179|             lines.append(
  180|                 f"Temporal: observed={self.temporal.observed_time_context}; "
  181|                 f"causality={self.temporal.causality}"
  182|             )
  183|         lines.append(
  184|             f"Completeness: {self.completeness} "
  185|             f"({self.completeness_ratio:.2f}); unknown_dimensions={list(self.unknown_dimensions)}"
  186|         )
  187|         return "\n".join(lines)

### features.market_context:MarketContext.to_dict  (src/features/market_context.py:189-212)
  189|     def to_dict(self) -> dict:
  190|         """JSON-ready structured contract (does not invent meaning)."""
  191|         structured_dims: dict = {}
  192|         for cat, feats in self.dimensions.items():
  193|             if cat in self.dimension_records:
  194|                 structured_dims[cat] = self.dimension_records[cat].to_dict()
  195|             else:
  196|                 structured_dims[cat] = {"features": feats, "status": "LEGACY_FLAT"}
  197|         return {
  198|             "dimensions": structured_dims,
  199|             "dimensions_flat": self.dimensions,
  200|             "dimension_records": {
  201|                 cat: rec.to_dict() for cat, rec in self.dimension_records.items()
  202|             },
  203|             "signature": self.signature,
  204|             "context_hash": self.context_hash,
  205|             "x_markers": list(self.x_markers),
  206|             "completeness": self.completeness,
  207|             "completeness_ratio": self.completeness_ratio,
  208|             "unknown_dimensions": list(self.unknown_dimensions),
  209|             "unresolved_continuous": list(self.unresolved_continuous),
  210|             "provenance": list(self.provenance),
  211|             "temporal": self.temporal.to_dict() if self.temporal else None,
  212|         }
TRIVIAL (omitted, <= 4 lines): MarketContextBuilder.dimensions, MarketContextBuilder.unresolved_continuous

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


============================== PACKET A-0185 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0185 (tier A) - root features.market_context:MarketContextBuilder.build_from_features
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarketContextBuilder.build_from_features -> MarketContextBuilder.build -> _source_for -> ContextDimension.to_flat [i] -> MarketContextBuilder.build_with_magnitude [i]
- Called from: features.market_context:MarketContextBuilder.build_from_vector, scripts.research.build_bar_matrix:build_bar_matrix, scripts.research.xauusd_episode_semantic_reconstruction:_reconstruct_one

CODE (only these functions are under review; STUBS are context only)
### features.market_context:MarketContextBuilder.build  (src/features/market_context.py:274-427)
  274|     def build(
  275|         self,
  276|         states: Mapping[str, str],
  277|         *,
  278|         extra_provenance: Sequence[str] | None = None,
  279|     ) -> MarketContext:
  280|         """Aggregate a {feature: state} mapping (encoder output) into a MarketContext.
  281| 
  282|         Optional non-vector states (magnitude twins, rsi_state, flags) are included when
  283|         present. They are NEVER invented when absent.
  284|         """
  285|         unknown = sorted(set(states) - self._allowed)
  286|         if unknown:
  287|             raise KeyError(
  288|                 f"build(): keys are not declared stateful identities: {unknown} "
  289|                 "(the ontology defines the allowed set — no silent drop)"
  290|             )
  291|         missing = sorted(self._required - set(states))
  292|         if missing:
  293|             raise KeyError(
  294|                 f"build(): required vector-bound states absent: {missing} "
  295|                 "(no defaults — classify the full canonical input first)"
  296|             )
  297| 
  298|         x_markers: list[str] = []
  299|         dimensions_flat: dict[str, dict[str, str]] = {}
  300|         dimension_records: dict[str, ContextDimension] = {}
  301|         unknown_dims: list[str] = []
  302|         known_vector_bound = 0
  303|         provenance_set: set[str] = {
  304|             "features.market_context.MarketContextBuilder",
  305|             "configs/formulas/market_ontology.yaml#taxonomy.category",
  306|             "features.feature_states.FeatureStateEncoder",
  307|         }
  308| 
  309|         for category in self._dimension_order:
  310|             expected_vb = tuple(
  311|                 n for n in self._by_category[category]
  312|                 if self._encoder.spec(n).vector_index is not None
  313|             )
  314|             optional_names = tuple(
  315|                 n for n in self._by_category[category]
  316|                 if self._encoder.spec(n).vector_index is None
  317|             )
  318|             feats_rec: dict[str, DimensionFeatureState] = {}
  319|             for name in self._by_category[category]:
  320|                 if name not in states:
  321|                     continue  # allowed-but-absent non-vector identity: not invented
  322|                 state = states[name]
  323|                 sf = self._encoder.spec(name)
  324|                 is_x = state.startswith(X_PREFIX)
  325|                 if is_x:
  326|                     x_markers.append(f"{name}={state}")
  327|                 elif state not in sf.value_to_state.values():
  328|                     raise ValueError(
  329|                         f"build(): {name}={state!r} is neither a declared state of {sf.fm_id} "
  330|                         f"nor an {X_PREFIX} marker — refusing to describe garbage"
  331|                     )
  332|                 src = _source_for(name)
  333|                 provenance_set.add(src)
  334|                 if name == "session":
  335|                     provenance_set.add(
  336|                         "features.session_classifier (FM-052 owner; not reimplemented here)"
  337|                     )
  338|                 rec = DimensionFeatureState(
  339|                     feature=name,
  340|                     state=state,
  341|                     known=not is_x,
  342|                     source=src,
  343|                     fm_id=sf.fm_id,
  344|                     vector_bound=sf.vector_index is not None,
  345|                     category=category,
  346|                 )
  347|                 feats_rec[name] = rec
  348|                 if rec.vector_bound and rec.known:
  349|                     known_vector_bound += 1
  350| 
  351|             absent_optional = tuple(n for n in optional_names if n not in feats_rec)
  352|             known_count = sum(1 for r in feats_rec.values() if r.known)
  353|             observed_count = len(feats_rec)
  354|             if observed_count == 0:
  355|                 status = DIM_STATUS_EMPTY
  356|                 unknown_dims.append(category)
  357|             elif known_count == 0:
  358|                 status = DIM_STATUS_DRIFT
  359|                 unknown_dims.append(category)
  360|             elif any(n not in feats_rec for n in expected_vb):
  361|                 # Should not happen: vector-bound are required globally.
  362|                 status = DIM_STATUS_PARTIAL
  363|             else:
  364|                 status = DIM_STATUS_POPULATED
  365| 
  366|             dim = ContextDimension(
  367|                 category=category,
  368|                 features=feats_rec,
  369|                 status=status,
  370|                 observed_count=observed_count,
  371|                 known_count=known_count,
  372|                 expected_vector_bound=expected_vb,
  373|                 absent_optional=absent_optional,
  374|             )
  375|             dimension_records[category] = dim
  376|             if feats_rec:
  377|                 dimensions_flat[category] = dim.to_flat()
  378| 
  379|         # Temporal: observe Time dimension only; never invent causality.
  380|         time_rec = dimension_records.get("Time")
  381|         observed_time: dict[str, str] = time_rec.to_flat() if time_rec and time_rec.features else {}
  382|         sess_state = observed_time.get("session")
  383|         sess_known = bool(
  384|             sess_state is not None and not str(sess_state).startswith(X_PREFIX)
  385|         )
  386|         temporal = TemporalContext(
  387|             observed_time_context=observed_time,
  388|             session_owner="features.session_classifier",
  389|             causality=_TEMPORAL_CAUSALITY_UNKNOWN,
  390|             causality_note=_TEMPORAL_CAUSALITY_NOTE,
  391|             session_state=sess_state,
  392|             session_known=sess_known,
  393|         )
  394| 
  395|         n_required = len(self._required) or 1
  396|         ratio = known_vector_bound / n_required
  397|         if known_vector_bound == len(self._required) and not x_markers:
  398|             completeness = COMPLETENESS_COMPLETE
  399|         else:
  400|             completeness = COMPLETENESS_PARTIAL
  401| 
  402|         # Signature remains the flat description substrate (backward-compatible hash).
  403|         # Magnitude / optional states that the caller supplied DO enter the signature when
  404|         # present — they are part of the honest description. Vector-only builds keep prior
  405|         # signatures when only vector-bound states are passed (backward compatible).
  406|         signature = "|".join(
  407|             f"{category}[" + ",".join(f"{f}={s}" for f, s in feats.items()) + "]"
  408|             for category, feats in dimensions_flat.items()
  409|         )
  410| 
  411|         prov = tuple(sorted(provenance_set))
  412|         if extra_provenance:
  413|             prov = tuple(sorted(set(prov) | set(extra_provenance)))
  414| 
  415|         return MarketContext(
  416|             dimensions=dimensions_flat,
  417|             signature=signature,
  418|             context_hash=hashlib.sha256(signature.encode()).hexdigest()[:16],
  419|             x_markers=tuple(x_markers),
  420|             dimension_records=dimension_records,
  421|             completeness=completeness,
  422|             completeness_ratio=ratio,
  423|             unknown_dimensions=tuple(unknown_dims),
  424|             unresolved_continuous=self._unresolved_continuous,
  425|             provenance=prov,
  426|             temporal=temporal,
  427|         )

### features.market_context:_source_for  (src/features/market_context.py:215-220)
  215| def _source_for(name: str) -> str:
  216|     if name in _MAGNITUDE_FEATURES:
  217|         return SRC_MAGNITUDE_STATES
  218|     if name == "session":
  219|         return SRC_SESSION_CLASSIFIER
  220|     return SRC_FEATURE_STATES

### features.market_context:MarketContextBuilder.build_with_magnitude  (src/features/market_context.py:437-471)
  437|     def build_with_magnitude(
  438|         self,
  439|         vector_states: Mapping[str, str],
  440|         magnitude_states: Mapping[str, str] | None = None,
  441|         *,
  442|         extra_states: Mapping[str, str] | None = None,
  443|     ) -> MarketContext:
  444|         """Merge vector-bound + magnitude (and other optional) states into one context.
  445| 
  446|         Magnitude states are NOT required. Absence leaves CandleGeometry/Momentum/Volatility
  447|         partial on optional magnitude twins — never fabricates LowCommitment/etc.
  448|         """
  449|         merged: dict[str, str] = dict(vector_states)
  450|         if magnitude_states:
  451|             for k, v in magnitude_states.items():
  452|                 if k not in self._allowed:
  453|                     raise KeyError(
  454|                         f"build_with_magnitude(): {k!r} is not a declared stateful identity"
  455|                     )
  456|                 merged[k] = v
  457|         if extra_states:
  458|             for k, v in extra_states.items():
  459|                 if k not in self._allowed:
  460|                     raise KeyError(
  461|                         f"build_with_magnitude(): {k!r} is not a declared stateful identity"
  462|                     )
  463|                 merged[k] = v
  464|         return self.build(
  465|             merged,
  466|             extra_provenance=(
  467|                 ("features.magnitude_states.MagnitudeStateEncoder",)
  468|                 if magnitude_states
  469|                 else ()
  470|             ),
  471|         )
TRIVIAL (omitted, <= 4 lines): MarketContextBuilder.build_from_features, ContextDimension.to_flat

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.sha256[2], ?.spec[3]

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


============================== PACKET A-0186 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0186 (tier A) - root features.market_reality_contract:MarketRealityContract.dimension_names
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarketRealityContract.dimension_names -> MarketRealityContract.dimensions_with_evidence [i] -> MarketRealityContract.any_capability_granted [i] -> load_market_reality_contract [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### features.market_reality_contract:MarketRealityContract.dimensions_with_evidence  (src/features/market_reality_contract.py:59-71)
   59|     def dimensions_with_evidence(self) -> list[str]:
   60|         """Dimension names whose `evidence` list is non-empty — i.e. at least one canonical
   61|         or registered feature currently supports them (still `enabled: false` regardless).
   62| 
   63|         EPIC-84 KEPT: a dimension with no declared `evidence` key legitimately
   64|         belongs in the "no evidence" bucket this method filters for — not a
   65|         masked required value. load_market_reality_contract() itself (below)
   66|         is already strict ("never repairs, never falls back to a default").
   67|         """
   68|         return sorted(
   69|             name for name, spec in self.dimensions.items()
   70|             if (spec.get("evidence") or [])
   71|         )

### features.market_reality_contract:load_market_reality_contract  (src/features/market_reality_contract.py:79-158)
   79| def load_market_reality_contract(path: "Path | str | None" = None) -> MarketRealityContract:
   80|     """Load and validate the Market Reality contract. Raises `MarketRealityContractError` on
   81|     any structural violation — never repairs, never falls back to a default."""
   82|     import yaml
   83| 
   84|     p = Path(path) if path is not None else _DEFAULT_PATH
   85|     if not p.exists():
   86|         raise MarketRealityContractError(f"market reality contract not found: {p}")
   87| 
   88|     doc = yaml.safe_load(p.read_text(encoding="utf-8"))
   89|     if not isinstance(doc, dict):
   90|         raise MarketRealityContractError(f"{p}: root must be a mapping, got {type(doc).__name__}")
   91| 
   92|     for key in ("schema_version", "authority", "enabled", "mode", "dimensions",
   93|                 "temporal_derivations", "authority_capabilities"):
   94|         if key not in doc:
   95|             raise MarketRealityContractError(f"{p}: missing required top-level key {key!r}")
   96| 
   97|     who_authority = doc["authority"]
   98|     if not isinstance(who_authority, str) or not who_authority:
   99|         raise MarketRealityContractError(
  100|             f"{p}: top-level `authority` must be a non-empty string (WHO-layer marker), "
  101|             f"got {who_authority!r} — a duplicate `authority:` key elsewhere in the file "
  102|             f"would silently produce this (the exact 2026-08-15 defect this loader guards)."
  103|         )
  104| 
  105|     capabilities = doc["authority_capabilities"]
  106|     if not isinstance(capabilities, dict):
  107|         raise MarketRealityContractError(
  108|             f"{p}: `authority_capabilities` must be a mapping, got {type(capabilities).__name__}"
  109|         )
  110|     if any(bool(v) for v in capabilities.values()):
  111|         raise MarketRealityContractError(
  112|             f"{p}: authority_capabilities grants a capability (expected all-False, fail-closed): "
  113|             f"{capabilities!r}"
  114|         )
  115| 
  116|     if doc["enabled"] is not False:
  117|         raise MarketRealityContractError(
  118|             f"{p}: top-level `enabled` must be exactly False (fail-closed contract) — "
  119|             f"got {doc['enabled']!r}. Flipping this is a deliberate, reviewed activation "
  120|             f"decision, not something this loader will silently pass through."
  121|         )
  122| 
  123|     dimensions = doc["dimensions"]
  124|     if not isinstance(dimensions, dict) or not dimensions:
  125|         raise MarketRealityContractError(f"{p}: `dimensions` must be a non-empty mapping")
  126| 
  127|     problems: list[str] = []
  128|     for name, spec in dimensions.items():
  129|         if not isinstance(spec, dict):
  130|             problems.append(f"dimensions.{name}: not a mapping")
  131|             continue
  132|         missing = [f for f in _REQUIRED_DIMENSION_FIELDS if f not in spec]
  133|         if missing:
  134|             problems.append(f"dimensions.{name}: missing fields {missing}")
  135|         if spec.get("enabled") is not False:
  136|             problems.append(f"dimensions.{name}: enabled must be False, got {spec.get('enabled')!r}")
  137|     if problems:
  138|         raise MarketRealityContractError(f"{p}: dimension contract violations:\n" + "\n".join(problems))
  139| 
  140|     temporal_derivations = doc["temporal_derivations"]
  141|     if not isinstance(temporal_derivations, dict) or not temporal_derivations:
  142|         raise MarketRealityContractError(f"{p}: `temporal_derivations` must be a non-empty mapping")
  143|     for name, spec in temporal_derivations.items():
  144|         if not isinstance(spec, dict) or spec.get("enabled") is not False:
  145|             problems.append(f"temporal_derivations.{name}: enabled must be False")
  146|     if problems:
  147|         raise MarketRealityContractError(f"{p}: temporal_derivation violations:\n" + "\n".join(problems))
  148| 
  149|     return MarketRealityContract(
  150|         schema_version=doc["schema_version"],
  151|         who_authority=who_authority,
  152|         enabled=doc["enabled"],
  153|         mode=doc["mode"],
  154|         dimensions=dimensions,
  155|         temporal_derivations=temporal_derivations,
  156|         authority_capabilities=capabilities,
  157|         raw=doc,
  158|     )
TRIVIAL (omitted, <= 4 lines): MarketRealityContract.dimension_names, MarketRealityContract.any_capability_granted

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


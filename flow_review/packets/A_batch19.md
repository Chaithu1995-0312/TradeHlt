
============================== PACKET A-0147 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0147 (tier A) - root core.feature_store:FeatureStore.process
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): causal_structure_series -> _resolve_k -> resolve_swing_window -> _centered_flags -> swing_level_sweeps -> _publish_swings -> StepResult.sides [i] -> swing_sequence_states
- Called from: core.feature_store:FeatureStore.__init__, features.causal_structure:causal_structure_at_bar, features.feature_pipeline:FeaturePipeline.compute_smc_features, features.feature_pipeline:FeaturePipeline.compute_structure_liquidity, features.feature_pipeline:__getattr__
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
### features.causal_structure:causal_structure_series  (src/features/causal_structure.py:73-224)
   73| def causal_structure_series(
   74|     high: np.ndarray,
   75|     low: np.ndarray,
   76|     close: np.ndarray,
   77|     atr: np.ndarray,
   78|     *,
   79|     k: int | None = None,
   80|     double_sweep_window: int | None = None,
   81|     sweep_semantics: str | None = None,
   82| ) -> Dict[str, np.ndarray]:
   83|     """
   84|     Full-series causal structure matching FeaturePipeline production binding.
   85| 
   86|     Used for parity tests and online FeatureStore (call with history, take last row).
   87| 
   88|     `k=None` / `double_sweep_window=None` / `sweep_semantics=None` resolve from config (single
   89|     source of truth); pass an explicit value to override. `sweep_semantics="e01_lifecycle"`
   90|     selects FM-090/091/092 (the lifecycle over THESE bars only: a caller holding a truncated
   91|     window must carry the lifecycle itself, as FeatureStore does).
   92|     """
   93|     k = _resolve_k(k)
   94|     double_sweep_window = _resolve_double_sweep_window(double_sweep_window)
   95|     if sweep_semantics is None:
   96|         from features.feature_pipeline import resolve_sweep_semantics
   97|         sweep_semantics = resolve_sweep_semantics()
   98|     high = np.asarray(high, dtype=float)
   99|     low = np.asarray(low, dtype=float)
  100|     close = np.asarray(close, dtype=float)
  101|     atr = np.asarray(atr, dtype=float)
  102|     n = len(high)
  103|     if not (len(low) == len(close) == len(atr) == n):
  104|         raise ValueError("causal_structure_series: length mismatch")
  105| 
  106|     sh_c, sl_c = _centered_flags(high, low, k)
  107| 
  108|     # causal flags = centered shifted by k
  109|     sh = np.zeros(n, dtype=np.int8)
  110|     sl = np.zeros(n, dtype=np.int8)
  111|     if n > k:
  112|         sh[k:] = sh_c[: n - k]
  113|         sl[k:] = sl_c[: n - k]
  114| 
  115|     # last prices: ffill high/low at centered pivots, then shift k
  116|     last_h_c = np.full(n, np.nan)
  117|     last_l_c = np.full(n, np.nan)
  118|     cur_h = np.nan
  119|     cur_l = np.nan
  120|     for j in range(n):
  121|         if sh_c[j]:
  122|             cur_h = high[j]
  123|         if sl_c[j]:
  124|             cur_l = low[j]
  125|         last_h_c[j] = cur_h
  126|         last_l_c[j] = cur_l
  127| 
  128|     last_h = np.full(n, np.nan)
  129|     last_l = np.full(n, np.nan)
  130|     if n > k:
  131|         last_h[k:] = last_h_c[: n - k]
  132|         last_l[k:] = last_l_c[: n - k]
  133| 
  134|     ref_h = np.roll(last_h, 1)
  135|     ref_l = np.roll(last_l, 1)
  136|     ref_h[0] = np.nan
  137|     ref_l[0] = np.nan
  138| 
  139|     # Match feature_pipeline: comparisons with NaN refs are False
  140|     higher_high = np.where(~np.isnan(ref_h) & (high > ref_h), 1, 0).astype(np.int8)
  141|     lower_low = np.where(~np.isnan(ref_l) & (low < ref_l), 1, 0).astype(np.int8)
  142| 
  143|     # break_of_structure: np.where(close > ref_high, 1, np.where(close < ref_low, -1, 0))
  144|     bos = np.zeros(n, dtype=np.int8)
  145|     for i in range(n):
  146|         if not np.isnan(ref_h[i]) and close[i] > ref_h[i]:
  147|             bos[i] = 1
  148|         elif not np.isnan(ref_l[i]) and close[i] < ref_l[i]:
  149|             bos[i] = -1
  150| 
  151|     sweep = np.zeros(n, dtype=np.int8)
  152|     for i in range(n):
  153|         if not np.isnan(ref_h[i]) and high[i] > ref_h[i] and close[i] <= ref_h[i]:
  154|             sweep[i] = 1
  155|         elif not np.isnan(ref_l[i]) and low[i] < ref_l[i] and close[i] >= ref_l[i]:
  156|             sweep[i] = -1
  157| 
  158|     if sweep_semantics == "e01_lifecycle":
  159|         # FM-090: MKT-E01 on every ACTIVE swing level (features.level_lifecycle), UPPER-first slot.
  160|         from features.level_lifecycle import swing_level_sweeps
  161|         up_ev, down_ev = swing_level_sweeps(high, low, close, sh, sl, k=k)
  162|         sweep = np.where(up_ev == 1, 1, np.where(down_ev == 1, -1, 0)).astype(np.int8)
  163|     elif sweep_semantics == "latest_unconsumed":
  164|         up_ev, down_ev = (sweep > 0).astype(np.int8), (sweep < 0).astype(np.int8)
  165|     else:
  166|         raise ValueError(f"causal_structure_series: sweep_semantics {sweep_semantics!r}")
  167| 
  168|     sweep_detected = (sweep != 0).astype(np.int8)
  169| 
  170|     # FM-060 reads the signed slot (identical to up_ev/down_ev in legacy mode); FM-092 reads the
  171|     # per-side events, so a two-sided bar counts.
  172|     double_sweep = np.zeros(n, dtype=np.int8)
  173|     for i in range(n):
  174|         lo = max(0, i - double_sweep_window + 1)
  175|         if up_ev[lo : i + 1].any() and down_ev[lo : i + 1].any():
  176|             double_sweep[i] = 1
  177| 
  178|     # BOS level ffill
  179|     bos_level = np.full(n, np.nan)
  180|     for i in range(n):
  181|         if bos[i] == 1 and not np.isnan(ref_h[i]):
  182|             bos_level[i] = ref_h[i]
  183|         elif bos[i] == -1 and not np.isnan(ref_l[i]):
  184|             bos_level[i] = ref_l[i]
  185|         elif i > 0:
  186|             bos_level[i] = bos_level[i - 1]
  187| 
  188|     liq_dist = np.full(n, 10.0, dtype=np.float64)
  189|     liq_press = np.full(n, 0.0, dtype=np.float64)
  190|     for i in range(n):
  191|         levels = []
  192|         for v in (ref_h[i], ref_l[i], bos_level[i]):
  193|             if v == v:
  194|                 levels.append(float(v))
  195|         d = float(_FM_CAUSAL["FM-025"](float(close[i]), float(atr[i]), *levels))
  196|         if d != d:
  197|             d = 10.0
  198|         liq_dist[i] = d
  199|         liq_press[i] = float(_FM_CAUSAL["FM-026"](d))
  200| 
  201|     # FM-121..123 on the raw NaN last-price arrays, before the 0-fill of the underscore internals.
  202|     from features.structure_sequence import swing_sequence_states
  203|     seq_hl, seq_lh, seq_side = swing_sequence_states(sh, sl, last_h, last_l)
  204| 
  205|     return {
  206|         "swing_high": sh.astype(np.float64),
  207|         "swing_low": sl.astype(np.float64),
  208|         "higher_high": higher_high.astype(np.float64),
  209|         "lower_low": lower_low.astype(np.float64),
  210|         "higher_low": seq_hl.astype(np.float64),
  211|         "lower_high": seq_lh.astype(np.float64),
  212|         "sideways": seq_side.astype(np.float64),
  213|         "break_of_structure": bos.astype(np.float64),
  214|         "liquidity_sweep": sweep.astype(np.float64),
  215|         "sweep_detected": sweep_detected.astype(np.float64),
  216|         "double_sweep": double_sweep.astype(np.float64),
  217|         "liquidity_distance": liq_dist,
  218|         "liquidity_pressure_score": liq_press,
  219|         # Internal refs (not CANONICAL_FEATURES — FeatureStore must not inject these)
  220|         "_last_swing_high_price": np.where(np.isnan(last_h), 0.0, last_h),
  221|         "_last_swing_low_price": np.where(np.isnan(last_l), 0.0, last_l),
  222|         "_sweep_upper": up_ev.astype(np.float64),
  223|         "_sweep_lower": down_ev.astype(np.float64),
  224|     }

### features.causal_structure:_resolve_k  (src/features/causal_structure.py:34-39)
   34| def _resolve_k(k: int | None) -> int:
   35|     """Swing half-window: explicit arg wins, else the single config source of truth."""
   36|     if k is not None:
   37|         return int(k)
   38|     from features.feature_pipeline import resolve_swing_window
   39|     return resolve_swing_window()

### features.feature_pipeline:resolve_swing_window  (src/features/feature_pipeline.py:250-266)
  250| def resolve_swing_window(cfg: Optional[dict] = None) -> int:
  251|     """THE single source of truth for the swing half-window `k` (PHASE B, 2026-07-19).
  252| 
  253|     `swing_window` is TUNABLE STRUCTURAL with the largest blast radius in the feature layer: it
  254|     sets BOTH the pivot half-window (rolling width ``2k+1``) AND the FC1-A causal publication
  255|     delay (``available_at = t+k``) — i.e. WHEN a feature becomes knowable, not merely how it is
  256|     sized. It also defines ``lookback`` on FM-045/FM-046.
  257| 
  258|     **Provenance rule (why this function exists):** every governance/certification script that
  259|     records a `swing_window` fact MUST resolve it through here — never re-declare the literal —
  260|     so an artifact can never assert a value the pipeline did not actually use. Changing this
  261|     value invalidates artifacts certified against the old one: re-certification, not a re-run.
  262|     """
  263|     if cfg is None:
  264|         from config_layer.production_config import get_prod_section
  265|         cfg = get_prod_section("feature_pipeline")
  266|     return int(_require_fp_cfg(cfg, "swing_window"))

### features.causal_structure:_centered_flags  (src/features/causal_structure.py:55-70)
   55| def _centered_flags(high: np.ndarray, low: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
   56|     """Centered pivot flags (may use future relative to each index — batch definition)."""
   57|     n = len(high)
   58|     w = 2 * k + 1
   59|     sh = np.zeros(n, dtype=np.int8)
   60|     sl = np.zeros(n, dtype=np.int8)
   61|     for j in range(k, n - k):
   62|         window_h = high[j - k : j + k + 1]
   63|         window_l = low[j - k : j + k + 1]
   64|         if len(window_h) < w:
   65|             continue
   66|         if high[j] == window_h.max():
   67|             sh[j] = 1
   68|         if low[j] == window_l.min():
   69|             sl[j] = 1
   70|     return sh, sl

### features.level_lifecycle:swing_level_sweeps  (src/features/level_lifecycle.py:131-153)
  131| def swing_level_sweeps(high: Sequence[float], low: Sequence[float], close: Sequence[float],
  132|                        swing_high: Sequence[float], swing_low: Sequence[float], *, k: int):
  133|     """Per-bar MKT-E01 events on swing_pivot(k) levels, by side.
  134| 
  135|     `swing_high[i] == 1` means a pivot high formed at i-k is published at bar i (FC1-A causal), so
  136|     the level is `high[i-k]` with available_at = i; the same for lows. Returns int8 arrays
  137|     (up, down): 1 where at least one UPPER / LOWER level was swept on that bar.
  138|     """
  139|     h = np.asarray(high, dtype=float)
  140|     lo = np.asarray(low, dtype=float)
  141|     c = np.asarray(close, dtype=float)
  142|     sh = np.asarray(swing_high)
  143|     sl = np.asarray(swing_low)
  144|     n = len(c)
  145|     book = LevelBook()
  146|     up = np.zeros(n, dtype=np.int8)
  147|     down = np.zeros(n, dtype=np.int8)
  148|     for i in range(n):
  149|         _publish_swings(book, i, h, lo, sh, sl, k)
  150|         sides = book.step(i, h[i], lo[i], c[i]).sides(book)
  151|         up[i] = UPPER in sides
  152|         down[i] = LOWER in sides
  153|     return up, down

### features.level_lifecycle:_publish_swings  (src/features/level_lifecycle.py:156-161)
  156| def _publish_swings(book: LevelBook, i: int, h, lo, sh, sl, k: int) -> None:
  157|     """Add the swing_pivot(k) levels published at bar i (FC1-A: pivot at i-k, available at i)."""
  158|     if sh[i] == 1 and i - k >= 0:
  159|         book.add(h[i - k], UPPER, formed_at=i - k, available_at=i)
  160|     if sl[i] == 1 and i - k >= 0:
  161|         book.add(lo[i - k], LOWER, formed_at=i - k, available_at=i)

### features.structure_sequence:swing_sequence_states  (src/features/structure_sequence.py:17-55)
   17| def swing_sequence_states(swing_high, swing_low, last_swing_high_price, last_swing_low_price):
   18|     """Return int8 arrays (higher_low, lower_high, sideways), each 0 or 1, never NaN."""
   19|     sh = np.asarray(swing_high)
   20|     sl = np.asarray(swing_low)
   21|     last_h = np.asarray(last_swing_high_price, dtype=float)
   22|     last_l = np.asarray(last_swing_low_price, dtype=float)
   23|     n = len(sl)
   24|     if not (len(sh) == len(last_h) == len(last_l) == n):
   25|         raise ValueError("swing_sequence_states: arrays must share one length")
   26| 
   27|     higher_low = np.zeros(n, dtype=np.int8)
   28|     lower_high = np.zeros(n, dtype=np.int8)
   29|     sideways = np.zeros(n, dtype=np.int8)
   30|     seq_hh = seq_hl = seq_lh = seq_ll = False
   31|     highs_known = lows_known = False
   32| 
   33|     for i in range(n):
   34|         if i > 0 and sl[i] == 1:
   35|             new, old = last_l[i], last_l[i - 1]
   36|             if np.isfinite(new) and np.isfinite(old):
   37|                 seq_hl = bool(new > old)
   38|                 seq_ll = bool(new < old)
   39|                 lows_known = True
   40|         if i > 0 and sh[i] == 1:
   41|             new, old = last_h[i], last_h[i - 1]
   42|             if np.isfinite(new) and np.isfinite(old):
   43|                 seq_hh = bool(new > old)
   44|                 seq_lh = bool(new < old)
   45|                 highs_known = True
   46|         if lows_known and seq_hl:
   47|             higher_low[i] = 1
   48|         if highs_known and seq_lh:
   49|             lower_high[i] = 1
   50|         if highs_known and lows_known:
   51|             up = seq_hh and bool(higher_low[i])
   52|             down = bool(lower_high[i]) and seq_ll
   53|             if not up and not down:
   54|                 sideways[i] = 1
   55|     return higher_low, lower_high, sideways
STUBS (callees outside this flow - signature + first docstring line only)
- features.causal_structure:_resolve_double_sweep_window  src/features/causal_structure.py:42  `def _resolve_double_sweep_window(w: int | None) -> int:`  - Double-sweep lookback: explicit arg wins, else the single config source of truth.
- features.feature_pipeline:resolve_sweep_semantics  src/features/feature_pipeline.py:238  `def resolve_sweep_semantics(cfg: Optional[dict] = None) -> str:`  - THE single source of truth for the sweep identity (batch pipeline, live FeatureStore and
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:_require_fp_cfg  src/features/feature_pipeline.py:186  `def _require_fp_cfg(cfg: dict, key: str) -> object:`  - Strict accessor for the `feature_pipeline` config section.
TRIVIAL (omitted, <= 4 lines): StepResult.sides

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


============================== PACKET A-0115 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0115 (tier A) - root engines.candle_commitment:CandleCommitment.compute
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CandleCommitment.compute
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s

CODE (only these functions are under review; STUBS are context only)
### engines.candle_commitment:CandleCommitment.compute  (src/engines/candle_commitment.py:43-87)
   43|     def compute(self, input_data: dict) -> dict:
   44|         try:
   45|             close = float(input_data["close"])
   46|             high  = float(input_data["high"])
   47|             low   = float(input_data["low"])
   48| 
   49|             # Sanity: high must be >= close >= low
   50|             if not (high >= close >= low):
   51|                 return {
   52|                     "score":           0.0,
   53|                     "candle_polarity": 0.0,
   54|                     "reason":          f"invalid_price_structure:h={high},c={close},l={low}",
   55|                 }
   56| 
   57|             candle_range = high - low
   58|             if candle_range < _EPS:
   59|                 # Degenerate doji — no structure to score
   60|                 return {
   61|                     "score":           0.0,
   62|                     "candle_polarity": 0.0,
   63|                     "reason":          "doji_zero_range",
   64|                 }
   65| 
   66|             # Fraction of the candle above and below the close
   67|             upper_body = (high  - close) / candle_range  # 1.0 when close at low  (bull pin)
   68|             lower_body = (close - low)   / candle_range  # 1.0 when close at high (bear pin)
   69| 
   70|             # Polarity: peaks at 1.0 when close is at either extreme
   71|             polarity = max(upper_body, lower_body)
   72| 
   73|             return {
   74|                 "score":           round(polarity, 4),
   75|                 "candle_polarity": round(polarity, 4),
   76|                 # Keep legacy field name so any callers reading "rr_ratio" still work
   77|                 "rr_ratio":        round(polarity, 4),
   78|                 "reason":          f"candle_polarity:{round(polarity, 4)}",
   79|                 "semantic":        "candle_structure_quality",  # not forward RR
   80|             }
   81| 
   82|         except KeyError as e:
   83|             logger.error("CandleCommitment missing key: %s", e)
   84|             return {"score": 0.0, "candle_polarity": 0.0, "rr_ratio": 0.0, "reason": f"missing_key:{e}"}
   85|         except (TypeError, ValueError) as e:
   86|             logger.error("CandleCommitment value error: %s", e)
   87|             return {"score": 0.0, "candle_polarity": 0.0, "rr_ratio": 0.0, "reason": f"value_error:{e}"}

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


============================== PACKET A-0116 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0116 (tier A) - root engines.ema_momentum_kernel:GaussianRegistry.load
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GaussianRegistry.load -> _normalize_registry_entry -> GaussianRegistry._resolve_with_fallback -> GaussianRegistry._artifact_exists -> GaussianRegistry.active_version [i] -> GaussianRegistry.active_entry [i] -> GaussianRegistry.mu [i] -> GaussianRegistry.sigma [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### engines.ema_momentum_kernel:GaussianRegistry.load  (src/engines/ema_momentum_kernel.py:91-139)
   91|     def load(self) -> "GaussianRegistry":
   92|         if not os.path.exists(self.registry_path):
   93|             raise FileNotFoundError(
   94|                 f"GaussianRegistry: registry not found at '{self.registry_path}'."
   95|             )
   96| 
   97|         with open(self.registry_path, "r", encoding="utf-8") as f:
   98|             raw = json.load(f)
   99| 
  100|         if not isinstance(raw, dict):
  101|             raise ValueError(
  102|                 f"GaussianRegistry: registry must be a JSON object, got {type(raw).__name__}"
  103|             )
  104| 
  105|         # Skip meta keys (e.g. "__active__") when normalising version entries.
  106|         self._entries = {
  107|             v: _normalize_registry_entry(v, entry)
  108|             for v, entry in raw.items()
  109|             if not v.startswith("__") and isinstance(entry, dict)
  110|         }
  111| 
  112|         # EPIC-84 KEPT: the "Legacy fallback" branch right below explicitly
  113|         # handles a registry with no __active__ pointer at all — a real,
  114|         # documented legacy-format case, not a masked required value.
  115|         active_map = raw.get("__active__", {}) if isinstance(raw.get("__active__"), dict) else {}
  116|         requested_version = active_map.get(self.instrument)
  117| 
  118|         if requested_version is None:
  119|             # Legacy fallback: scan entry-level active flag scoped by instrument.
  120|             matches = [
  121|                 v for v, e in self._entries.items()
  122|                 if e.get("active") and raw.get(v, {}).get("instrument") == self.instrument
  123|             ]
  124|             if matches:
  125|                 if len(matches) > 1:
  126|                     logger.warning(
  127|                         "GaussianRegistry[%s]: multiple active versions %s — using first: %s",
  128|                         self.instrument, matches, matches[0],
  129|                     )
  130|                 requested_version = matches[0]
  131| 
  132|         if requested_version is None:
  133|             raise RuntimeError(
  134|                 f"GaussianRegistry: no active version for instrument "
  135|                 f"{self.instrument!r} in {self.registry_path}"
  136|             )
  137| 
  138|         self._active_version = self._resolve_with_fallback(requested_version)
  139|         return self

### engines.ema_momentum_kernel:_normalize_registry_entry  (src/engines/ema_momentum_kernel.py:46-67)
   46| def _normalize_registry_entry(version: str, entry: dict) -> dict:
   47|     """Normalize one on-disk registry entry (schema may predate any of these
   48|     fields — see F-060: all current gaussian_registry.json entries lack
   49|     mu/sigma, by design of this normalizer, not a bug in it).
   50| 
   51|     EPIC-84 KEPT (every default below): this function's entire purpose is
   52|     backfilling legacy/incomplete registry-file entries with safe values —
   53|     not a production config read. Changing these literals would change live
   54|     Gaussian scoring behaviour (F-060), which needs separately authorized
   55|     work with measured ΔG001 (CLAUDE.md §6.5), not a mechanical L-C fix.
   56|     """
   57|     model_file = entry.get("model_file") or f"{version}.json"
   58|     return {
   59|         "version":    entry.get("version", version),
   60|         "model_file": model_file,
   61|         "active":     bool(entry.get("active", False)),
   62|         "metrics":    entry.get("metrics", {}),
   63|         "mu":         float(entry.get("mu", 0.0)),
   64|         "sigma":      float(entry.get("sigma", 1.0)),
   65|         "feature_schema": entry.get("feature_schema", []),
   66|         "trained_at": entry.get("trained_at", "unknown"),
   67|     }

### engines.ema_momentum_kernel:GaussianRegistry._resolve_with_fallback  (src/engines/ema_momentum_kernel.py:158-182)
  158|     def _resolve_with_fallback(self, requested: str) -> str:
  159|         if self._artifact_exists(requested):
  160|             return requested
  161| 
  162|         logger.warning(
  163|             "GaussianRegistry: SAFE MODE — active version '%s' artifact is MISSING. "
  164|             "Attempting fallback versions %s.", requested, _FALLBACK_PRIORITY,
  165|         )
  166| 
  167|         for candidate in _FALLBACK_PRIORITY:
  168|             if candidate == requested:
  169|                 continue
  170|             if candidate not in self._entries:
  171|                 continue
  172|             if self._artifact_exists(candidate):
  173|                 logger.warning(
  174|                     "GaussianRegistry: FALLBACK ACTIVE — using version '%s' "
  175|                     "(requested '%s' artifact missing).", candidate, requested,
  176|                 )
  177|                 return candidate
  178| 
  179|         raise RuntimeError(
  180|             f"GaussianRegistry: FAIL CLOSED — active version '{requested}' "
  181|             f"and all fallback versions {_FALLBACK_PRIORITY} have missing artifacts."
  182|         )

### engines.ema_momentum_kernel:GaussianRegistry._artifact_exists  (src/engines/ema_momentum_kernel.py:141-156)
  141|     def _artifact_exists(self, version: str) -> bool:
  142|         # EPIC-84 KEPT: same legacy-registry normalization reasoning as
  143|         # _normalize_registry_entry above (entries here already passed
  144|         # through it; the `{}` fallback covers a version key not present at
  145|         # all, e.g. querying artifact existence for an unregistered version).
  146|         entry = self._entries.get(version, {})
  147|         model_file = entry.get("model_file", f"{version}.json")
  148|         # Strip leading "models/" prefix: registry stores full path (e.g. "models/BNBUSDT/..."),
  149|         # but self.models_dir is already "models" — joining doubles the prefix.
  150|         # Same fix applied to ml_gaussian_engine.py.
  151|         from pathlib import Path as _Path
  152|         _mf = _Path(model_file)
  153|         if _mf.parts and _mf.parts[0].lower() == "models":
  154|             model_file = str(_Path(*_mf.parts[1:]))
  155|         path = os.path.join(self.models_dir, model_file)
  156|         return os.path.exists(path)
TRIVIAL (omitted, <= 4 lines): GaussianRegistry.active_version, GaussianRegistry.active_entry, GaussianRegistry.mu, GaussianRegistry.sigma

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


============================== PACKET A-0117 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0117 (tier A) - root engines.ema_momentum_kernel:EmaMomentumKernel.mu
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EmaMomentumKernel.mu -> EmaMomentumKernel.sigma [i] -> EmaMomentumKernel.compute [i] -> EmaMomentumKernel._ensure_registry -> EmaMomentumKernel._load_registry -> GaussianRegistry.__init__
- Called from: engines.ema_momentum_kernel:EmaMomentumKernel.__init__, scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_heuristic
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### engines.ema_momentum_kernel:EmaMomentumKernel.mu  (src/engines/ema_momentum_kernel.py:337-344)
  337|     def mu(self) -> float:
  338|         if self._mu_override is not None:
  339|             return self._mu_override
  340|         if not self._registry_resolved:
  341|             self._ensure_registry()
  342|         if self._registry is not None:
  343|             return self._registry.mu
  344|         return 0.0

### engines.ema_momentum_kernel:EmaMomentumKernel.sigma  (src/engines/ema_momentum_kernel.py:347-354)
  347|     def sigma(self) -> float:
  348|         if self._sigma_override is not None:
  349|             return self._sigma_override
  350|         if not self._registry_resolved:
  351|             self._ensure_registry()
  352|         if self._registry is not None:
  353|             return self._registry.sigma
  354|         return 1.0

### engines.ema_momentum_kernel:EmaMomentumKernel.compute  (src/engines/ema_momentum_kernel.py:356-416)
  356|     def compute(self, input_data: dict, candle_idx: int = 0, direction: str = "long") -> dict:
  357|         """
  358|         Compute Gaussian probability score from canonical feature dict.
  359| 
  360|         direction is accepted for API compatibility with MLGaussianEngine but is
  361|         intentionally ignored — the heuristic Gaussian kernel is direction-agnostic.
  362| 
  363|         Args:
  364|             input_data: dict with at least ema_fast, ema_slow, momentum_score
  365|             candle_idx: unused, accepted for interface compatibility
  366| 
  367|         Returns:
  368|             dict with 'score' (float in [0,1]) and 'reason' (str)
  369|         """
  370|         self._ensure_registry()
  371| 
  372|         assert isinstance(input_data, dict), "EmaMomentumKernel input must be dict"
  373|         assert len(input_data) >= len(CANONICAL_FEATURES), (
  374|             f"EmaMomentumKernel: input has {len(input_data)} features, "
  375|             f"expected at least {len(CANONICAL_FEATURES)}"
  376|         )
  377| 
  378|         try:
  379|             ema_fast = input_data["ema_fast"]
  380|             ema_slow = input_data["ema_slow"]
  381|             momentum = input_data["momentum_score"]
  382|         except KeyError as e:
  383|             raise RuntimeError(
  384|                 f"EmaMomentumKernel missing canonical feature: {e}"
  385|             ) from e
  386| 
  387|         if ema_fast == ema_slow and momentum == 0.0:
  388|             logger.warning(
  389|                 "EmaMomentumKernel: neutral_synthetic_condition detected; returning 0.5"
  390|             )
  391|             return {"score": 0.5, "reason": "neutral_synthetic_condition"}
  392| 
  393|         if ema_slow == 0:
  394|             raise RuntimeError(
  395|                 "EmaMomentumKernel: ema_slow is 0 — cannot compute EMA ratio"
  396|             )
  397| 
  398|         ema_diff = (ema_fast - ema_slow) / ema_slow
  399|         momentum_norm = math.tanh(momentum)
  400|         x = (ema_diff + momentum_norm) / 2.0
  401| 
  402|         mu = self.mu
  403|         sigma = self.sigma
  404| 
  405|         exponent = -((x - mu) ** 2) / (2 * sigma ** 2)
  406|         score = math.exp(exponent)
  407| 
  408|         return {
  409|             "score": round(score, 4),
  410|             "reason": "gaussian_computed",
  411|             "meta": {
  412|                 "mu": mu,
  413|                 "sigma": sigma,
  414|                 "x": round(x, 6),
  415|             },
  416|         }

### engines.ema_momentum_kernel:EmaMomentumKernel._ensure_registry  (src/engines/ema_momentum_kernel.py:311-334)
  311|     def _ensure_registry(self) -> None:
  312|         """Lazy-load once; re-load only on registry mtime advance (hot-reload)."""
  313|         if self._mu_override is not None:
  314|             # Explicit config mu: registry is irrelevant for scoring.
  315|             return
  316|         if not self._registry_resolved:
  317|             self._load_registry()
  318|             self._watcher.mark_loaded()
  319|             return
  320|         # Resolved (hit or miss): only re-attempt when the file changes.
  321|         if self._watcher.needs_reload():
  322|             prev = self._loaded_version
  323|             prev_err = self._registry_load_error
  324|             self._registry = None
  325|             self._registry_resolved = False
  326|             self._load_registry()
  327|             self._watcher.mark_loaded()
  328|             if self._loaded_version != prev or self._registry_load_error != prev_err:
  329|                 logger.info(
  330|                     "EmaMomentumKernel[%s]: reloaded after mtime change — "
  331|                     "version '%s' -> '%s' (error=%s)",
  332|                     self._instrument, prev, self._loaded_version,
  333|                     self._registry_load_error,
  334|                 )

### engines.ema_momentum_kernel:EmaMomentumKernel._load_registry  (src/engines/ema_momentum_kernel.py:271-309)
  271|     def _load_registry(self) -> None:
  272|         # EPIC-84 KEPT: same canonical-default reasoning as __init__ above.
  273|         registry_path = self.config.get("gaussian_registry_path", GAUSSIAN_REGISTRY_PATH)
  274|         try:
  275|             self._registry = GaussianRegistry(
  276|                 registry_path, instrument=self._instrument
  277|             ).load()
  278|             self._loaded_version = self._registry.active_version
  279|             self._registry_resolved = True
  280|             self._registry_load_error = None
  281|             logger.info(
  282|                 "EmaMomentumKernel[%s]: loaded registry — active version '%s'",
  283|                 self._instrument, self._loaded_version,
  284|             )
  285|         except (FileNotFoundError, RuntimeError) as exc:
  286|             try:
  287|                 from utils.integrity_events import emit_integrity_event
  288|                 emit_integrity_event(
  289|                     "GAUSSIAN_NO_MODEL", "WARNING", "ema_momentum_kernel",
  290|                     {"instrument": self._instrument, "error": str(exc)},
  291|                 )
  292|             except Exception:
  293|                 pass
  294|             logger.warning(
  295|                 "EmaMomentumKernel[%s]: registry load failed (%s). "
  296|                 "Using config/default mu=%.2f, sigma=%.2f. "
  297|                 "Will not retry until registry file mtime advances.",
  298|                 self._instrument, exc,
  299|                 # EPIC-84 KEPT: log-display only — _mu_override/_sigma_override
  300|                 # are Optional[float] where None means "no override" (a
  301|                 # declared value, not a default); this just renders the
  302|                 # effective fallback scalars for the warning message.
  303|                 self._mu_override or 0.0,
  304|                 self._sigma_override or 1.0,
  305|             )
  306|             self._registry = None
  307|             self._loaded_version = None
  308|             self._registry_resolved = True  # cache the miss — stop the retry storm
  309|             self._registry_load_error = str(exc)

### engines.ema_momentum_kernel:GaussianRegistry.__init__  (src/engines/ema_momentum_kernel.py:82-89)
   82|     def __init__(self, registry_path: str = GAUSSIAN_REGISTRY_PATH,
   83|                  models_dir: str = GAUSSIAN_MODELS_DIR,
   84|                  *, instrument: str):
   85|         self.registry_path = registry_path
   86|         self.models_dir = models_dir
   87|         self.instrument = instrument
   88|         self._entries: dict = {}
   89|         self._active_version: Optional[str] = None
STUBS (callees outside this flow - signature + first docstring line only)
- utils.registry_refresh:RegistryWatcher.mark_loaded  src/utils/registry_refresh.py:65  `def mark_loaded(self) -> None:`  - Latch the current mtime without signalling a reload.
- utils.registry_refresh:RegistryWatcher.needs_reload  src/utils/registry_refresh.py:46  `def needs_reload(self) -> bool:`  - Return True iff the watched file's mtime advanced since last check.
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.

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


============================== PACKET A-0118 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0118 (tier A) - root engines.feature_cluster_similarity:get_zone_gate_counters
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_zone_gate_counters -> reset_zone_gate_counters [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF

CODE (only these functions are under review; STUBS are context only)
### engines.feature_cluster_similarity:get_zone_gate_counters  (src/engines/feature_cluster_similarity.py:41-47)
   41| def get_zone_gate_counters() -> dict:
   42|     """Return a copy of the current session counters (read-only)."""
   43|     return {
   44|         "total_pass":        _ZONE_COUNTERS["total_pass"],
   45|         "total_block":       _ZONE_COUNTERS["total_block"],
   46|         "block_reason_dist": dict(_ZONE_COUNTERS["block_reason_dist"]),
   47|     }
TRIVIAL (omitted, <= 4 lines): reset_zone_gate_counters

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


============================== PACKET A-0120 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0120 (tier A) - root engines.live_engine:get_feature_cluster_similarity_registry_path
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_feature_cluster_similarity_registry_path -> BitNetZoneGate.from_path [i] -> BitNetZoneGate.disabled [i] -> BitNetZoneGate.is_loaded [i] -> BitNetZoneGate.check [i] -> BitNetZoneGate.reload -> BitNetZoneGate._load_registry -> BitNetZoneGate._validate_feature_order
- Called from: engines.live_engine:BitNetZoneGate.__init__
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### engines.live_engine:get_feature_cluster_similarity_registry_path  (src/engines/live_engine.py:55-65)
   55| def get_feature_cluster_similarity_registry_path(instrument: str, base_dir: str = "models/bitnet") -> str:
   56|     """
   57|     Return the per-instrument BitNet registry path if it exists,
   58|     otherwise fall back to the global registry.
   59|     """
   60|     inst = (instrument or "").upper()
   61|     if inst:
   62|         cand = os.path.join(base_dir, inst, "zone_registry.json")
   63|         if os.path.exists(cand):
   64|             return cand
   65|     return ZONE_REGISTRY_PATH

### engines.live_engine:BitNetZoneGate.check  (src/engines/live_engine.py:275-402)
  275|     def check(self, features: list) -> dict:
  276|         """
  277|         Gate an incoming trade based on its feature vector.
  278| 
  279|         Parameters
  280|         ----------
  281|         features : list[float] — 11-dim feature vector from rr_dataset_builder
  282| 
  283|         Returns
  284|         -------
  285|         dict:
  286|             allowed   : bool  — True = trade passes the gate
  287|             score     : float — best Gaussian score across all zones
  288|             threshold : float — threshold of the zone that was tested
  289|             zone_id   : str   — ID of the best-matching zone
  290|             reason    : str   — human-readable gate decision reason
  291|         """
  292|         # Hot-reload: if zone_registry.json was rewritten since last check,
  293|         # refresh in place. Cheap stat() per candle.
  294|         if self.enabled and self._watcher.needs_reload():
  295|             log.info("BitNetZoneGate: registry changed at %s; reloading", self._zone_path)
  296|             self.reload()
  297| 
  298|         # Gate explicitly disabled → always allow
  299|         if not self.enabled:
  300|             return {
  301|                 "allowed":   True,
  302|                 "score":     1.0,
  303|                 "threshold": 0.0,
  304|                 "zone_id":   None,
  305|                 "reason":    "gate_disabled",
  306|             }
  307| 
  308|         # Underpowered registry → auto-bypass (avoid spurious rejections from
  309|         # a registry built on too few / cross-instrument training samples).
  310|         if self._underpowered:
  311|             return {
  312|                 "allowed":   True,
  313|                 "score":     1.0,
  314|                 "threshold": 0.0,
  315|                 "zone_id":   None,
  316|                 "reason":    "underpowered_zone_registry",
  317|                 "top_scores": [],
  318|             }
  319| 
  320|         # No zones loaded → CRITICAL log + fail-CLOSED.
  321|         #
  322|         # NAMING CORRECTED (was "no_zones_fail_open", which stated the opposite of the
  323|         # behaviour): omitting `top_scores` below makes zone_cluster_score._model_fn fall
  324|         # through to `result.get("score", 0.5)` → 0.0, which fails any positive
  325|         # feature_cluster_similarity_cluster_threshold (0.25 on the active config) → every candle BLOCKS.
  326|         # The omission is deliberate and load-bearing — do not add `top_scores` here
  327|         # without deciding the pass/block question explicitly.
  328|         #
  329|         # Contrast with the two branches above, which DO pass: `gate_disabled` and
  330|         # `underpowered_zone_registry` both return score 1.0. Blocking on an empty
  331|         # registry is the intended asymmetry — an unloadable registry must not silently
  332|         # admit unfiltered trades.
  333|         if not self._zones:
  334|             log.critical(
  335|                 "BitNetZoneGate: no zones loaded — gate is BLOCKING all trades "
  336|                 "(fail-closed). Run BitNetSearchEngine.run_search() + save_zones() "
  337|                 "first. No trade can pass the zone gate until the registry loads."
  338|             )
  339|             return {
  340|                 "allowed":   False,
  341|                 "score":     0.0,
  342|                 "threshold": 0.0,
  343|                 "zone_id":   "none",
  344|                 "reason":    "no_zones_fail_closed",
  345|             }
  346| 
  347|         # Score against all zones; allow if ANY zone passes
  348|         try:
  349|             from bitnet.zone_cosine_searcher import compute_gaussian_score as _cgs
  350|         except ImportError:
  351|             return {
  352|                 "allowed": True, "score": 1.0, "threshold": 0.0,
  353|                 "zone_id": "none", "reason": "bitnet_unavailable",
  354|             }
  355| 
  356|         best_score    = 0.0
  357|         best_zone_id  = "none"
  358|         best_thresh   = 0.0
  359|         allowed       = False
  360|         all_scores: list = []
  361| 
  362|         # NOTE: the per-zone `allowed`/`reason` decision computed below is part of this
  363|         # method's standalone return contract, but it is BYPASSED by the live spine. The
  364|         # real gate decision is made in engines.zone_cluster_score.score_zone_cluster:
  365|         #   compute_weighted_cluster_score(top_scores) >= feature_cluster_similarity_cluster_threshold.
  366| 
  367|         # `top_scores` (length = self._top_n, config: engine_runner.feature_cluster_similarity.top_k) is the
  368|         # only field the live path consumes from this result.
  369|         for zone in self._zones:
  370|             try:
  371|                 score  = _cgs(features, zone)
  372|                 # EPIC-84 KEPT: per the comment above, this loop's
  373|                 # allowed/threshold/id fields feed only the standalone
  374|                 # (non-live-consumed) return contract; also inside a
  375|                 # try/except whose own except is a debug-log-only fallback.
  376|                 thresh = float(zone.get("threshold", 0.7))
  377|                 zid    = zone.get("id", "unknown")
  378|                 all_scores.append(float(score))
  379| 
  380|                 if score > best_score:
  381|                     best_score   = score
  382|                     best_zone_id = zid
  383|                     best_thresh  = thresh
  384| 
  385|                 if score >= thresh:
  386|                     allowed = True
  387|                     # Don't break — we want the best_score logged
  388|             except Exception as e:
  389|                 log.debug(f"Zone scoring error for {zone.get('id', '?')}: {e}")
  390| 
  391|         # Return top-k scores for nearest-neighbour cluster weighting (k = self._top_n)
  392|         top_scores = sorted(all_scores, reverse=True)[: self._top_n]
  393| 
  394|         reason = "zone_passed" if allowed else "zone_rejected"
  395|         return {
  396|             "allowed":    allowed,
  397|             "score":      round(best_score,  4),
  398|             "threshold":  round(best_thresh, 4),
  399|             "zone_id":    best_zone_id,
  400|             "reason":     reason,
  401|             "top_scores": top_scores,
  402|         }

### engines.live_engine:BitNetZoneGate._load_registry  (src/engines/live_engine.py:227-268)
  227|     def _load_registry(self, path: str) -> None:
  228|         """Load zone registry from JSON. Fail-safe: empty zones on any error.
  229| 
  230|         EXCEPTION: `ZoneFeatureOrderError` is deliberately NOT caught — see _validate_feature_order.
  231|         """
  232|         try:
  233|             from bitnet.zone_cosine_searcher import load_zone_registry
  234|             self._validate_feature_order(path)
  235|             zones = load_zone_registry(path)
  236|             # Validate expected BitNet schema (mu/sigma/weights/threshold)
  237|             valid = [
  238|                 z for z in zones
  239|                 if isinstance(z, dict)
  240|                 and "mu" in z
  241|                 and "sigma" in z
  242|                 and "weights" in z
  243|                 and "threshold" in z
  244|             ]
  245|             if zones and not valid:
  246|                 log.warning(
  247|                     "BitNetZoneGate: invalid zone registry schema (missing mu/sigma/weights/threshold); "
  248|                     "gate disabled (fail-open)"
  249|                 )
  250|                 self._zones = []
  251|             else:
  252|                 if len(valid) != len(zones):
  253|                     log.warning(
  254|                         f"BitNetZoneGate: filtered {len(zones) - len(valid)} invalid zones "
  255|                         f"from registry {path}"
  256|                     )
  257|                 self._zones = valid
  258|         except ZoneFeatureOrderError:
  259|             # Vector-alignment failure — NEVER fail open. A hard gate scoring a misaligned vector
  260|             # is worse than no gate, because it decides confidently and wrongly.
  261|             raise
  262|         except ImportError:
  263|             # bitnet module not yet installed — fail open
  264|             log.warning("BitNetZoneGate: bitnet module not available, gate disabled")
  265|             self._zones = []
  266|         except Exception as e:
  267|             log.warning(f"BitNetZoneGate: registry load error ({e}), gate disabled")
  268|             self._zones = []

### engines.live_engine:BitNetZoneGate._validate_feature_order  (src/engines/live_engine.py:185-225)
  185|     def _validate_feature_order(self, path: str) -> None:
  186|         """Read + validate the registry's `feature_order` against the live schema (FAIL-CLOSED).
  187| 
  188|         WHY THIS EXISTS (2026-07-22). `models/zone_registry.json` has always stored a
  189|         `feature_order` name list alongside the zone vectors, but NOTHING read it: the scoring
  190|         vector was built from the ambient `CANONICAL_FEATURE_ORDER` and
  191|         `feature_cluster_similarity._extract_vector` SILENTLY TRUNCATED anything longer (a v2.0(35)->v3.0(38)
  192|         back-compat path). ZoneGate is the only LIVE hard gate (F-041, feature_cluster_similarity_mode=hard) and every
  193|         other trained consumer is inert or off (F-004/F-005/F-038/F-060), so a schema change that
  194|         reordered or extended the vector would have made this gate score against misaligned
  195|         `mu`/`sigma` and raise nothing at all.
  196| 
  197|         A misalignment is NOT fail-open. Failing open would silently disable a hard gate; failing
  198|         closed per-bar would be a silent outage. So this raises ONCE, at load, and refuses to
  199|         construct — the process does not start rather than mis-decide.
  200|         """
  201|         try:
  202|             with open(path, encoding="utf-8") as fh:
  203|                 raw = json.load(fh)
  204|         except (OSError, json.JSONDecodeError):
  205|             return   # generic load failure is handled (fail-open) by the caller's except blocks
  206| 
  207|         order = raw.get("feature_order")
  208|         if not order:
  209|             log.warning(
  210|                 "BitNetZoneGate: registry %s has no `feature_order`; falling back to the ambient "
  211|                 "canonical order. This is only safe while the schema is unchanged since training.",
  212|                 path,
  213|             )
  214|             return
  215| 
  216|         from features.feature_schema import CANONICAL_FEATURE_ORDER
  217|         live = set(CANONICAL_FEATURE_ORDER)
  218|         missing = [n for n in order if n not in live]
  219|         if missing:
  220|             raise ZoneFeatureOrderError(
  221|                 f"zone registry {path} was trained on feature(s) absent from the live schema: "
  222|                 f"{missing}. The registry must be remapped or retrained before this gate can "
  223|                 f"score — refusing to start rather than score against a misaligned vector."
  224|             )
  225|         self.feature_order = list(order)
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.zone_cosine_searcher:compute_gaussian_score  src/bitnet/zone_cosine_searcher.py:222  `def compute_gaussian_score(`  - Score a feature vector against a zone dict loaded from zone_registry.json.
- utils.registry_refresh:RegistryWatcher.needs_reload  src/utils/registry_refresh.py:46  `def needs_reload(self) -> bool:`  - Return True iff the watched file's mtime advanced since last check.
- bitnet.zone_cosine_searcher:load_zone_registry  src/bitnet/zone_cosine_searcher.py:353  `def load_zone_registry(path: str) -> List[dict]:`  - Load ``zone_registry.json`` and return a list of zone dicts.
TRIVIAL (omitted, <= 4 lines): BitNetZoneGate.from_path, BitNetZoneGate.disabled, BitNetZoneGate.is_loaded, BitNetZoneGate.reload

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


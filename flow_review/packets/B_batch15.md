
============================== PACKET B-0145 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0145 (tier B) - root research.candle_state.m5_incremental:coarse_key
- Intended behaviour (spec):
  [research.candle_state.m5_incremental] (authority: src/research/candle_state/m5_incremental.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - m5_incremental.py — Program-9 Stage-1 kernels: M5-base keys + the incremental gate.
  - Program 9 (docs/research/preregistration-program-9.md) asks two Stage-1 questions:
  - Gate A (raw) — does the M5-base conjunction K5 = "M5=…|M15=…|H1=…|H4=…" carry information about the forward target? (Program-4 machinery, wall-clock-rescaled thresholds.) Gate B (incremental) — does K5 carry information BEYOND the coarse key K15 (= K5 with the M5 component stripped — the M15-base information causally available at the same M5 instant)?
  - Gate B is the F-043 lesson made structural: a statistically real signal that is fully explained by already-known information earns the first-class FAIL verdict `M15_REDUNDANT`, never a PASS. The null is a WITHIN-K15-CELL permutation of the target: it preserves every K15-level association exactly and destroys only the M5 refinement — conditional-MI significance by stratified permutation (mirrors the Program-4b/F-043 within-tercile 5th control pattern).
  - Pure & deterministic: numpy + the audited IG/permutation primitives (`conditional_entropy_grid.partition_stat` / `seed_for`, same as `info_robustness`).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): coarse_key -> within_coarse_permutation_p [i] -> stage1_verdict [i]
- Called from: scripts.research.m5_mtf_information:_analyze, scripts.research.m5_mtf_information:_pooled, scripts.research.m5_mtf_information:_program_block

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.m5_incremental:within_coarse_permutation_p  (src/research/candle_state/m5_incremental.py:58-119)
   58| def within_coarse_permutation_p(
   59|     cells_fine: Sequence[str],
   60|     cells_coarse: Sequence[str],
   61|     target: np.ndarray,
   62|     valid: np.ndarray,
   63|     *,
   64|     n_permutations: int,
   65|     name: str,
   66| ) -> float:
   67|     """Add-one p-value of IG(target | fine) under the WITHIN-coarse-cell shuffle null.
   68| 
   69|     Shuffling the target only among bars sharing the same coarse cell preserves every
   70|     coarse-level association byte-exactly and destroys only the fine refinement, so a
   71|     small p means the fine partition carries information the coarse one does not
   72|     (conditional-MI significance by stratified permutation). Seeded via `seed_for(name)`
   73|     — deterministic across runs. Returns 1.0 on degenerate input.
   74|     """
   75|     fine = [c for c, v in zip(cells_fine, valid.tolist()) if v]
   76|     coarse = [c for c, v in zip(cells_coarse, valid.tolist()) if v]
   77|     ups = np.asarray([int(t) for t, v in zip(target.tolist(), valid.tolist()) if v],
   78|                      dtype=np.int64)
   79|     total = int(ups.size)
   80|     if total == 0 or n_permutations <= 0:
   81|         return 1.0
   82| 
   83|     # Fine partition as contiguous ids (the audited `permutation_pvalue` pattern —
   84|     # `_partition_entropy_from_ids` is vectorised; string recounts per draw would be
   85|     # O(n) Python per permutation). Cell memberships never change under the shuffle,
   86|     # so per-cell totals and H_unconditional are computed once.
   87|     f_uniq = sorted(set(fine))
   88|     f_map = {c: i for i, c in enumerate(f_uniq)}
   89|     fids = np.fromiter((f_map[c] for c in fine), dtype=np.int64, count=total)
   90|     fk = len(f_uniq)
   91|     f_cell_total = np.bincount(fids, minlength=fk).astype(float)
   92|     total_up = int(ups.sum())
   93|     h_uncond = _entropy_bits([[total_up, total - total_up]])
   94|     up_f = ups.astype(float)
   95|     ig_obs = h_uncond - _partition_entropy_from_ids(fids, up_f, f_cell_total, fk)
   96|     if ig_obs != ig_obs:                       # NaN-guard (degenerate partition)
   97|         return 1.0
   98| 
   99|     # Integer group ids for the coarse strata (sorted-unique => deterministic).
  100|     g_uniq = sorted(set(coarse))
  101|     g_map = {c: i for i, c in enumerate(g_uniq)}
  102|     gids = np.fromiter((g_map[c] for c in coarse), dtype=np.int64, count=total)
  103|     # Positions grouped by stratum, original order within each stratum.
  104|     group_order = np.argsort(gids, kind="stable")
  105| 
  106|     rng = np.random.default_rng(seed_for(name))
  107|     ge = 0
  108|     perm = np.empty_like(up_f)
  109|     for _ in range(n_permutations):
  110|         # Random order WITHIN each stratum: sort by (gid, random key). Assigning the
  111|         # values at `perm_order` onto the positions at `group_order` shuffles the
  112|         # target uniformly within every coarse cell and never across cells.
  113|         r = rng.random(total)
  114|         perm_order = np.lexsort((r, gids))
  115|         perm[group_order] = up_f[perm_order]
  116|         ig = h_uncond - _partition_entropy_from_ids(fids, perm, f_cell_total, fk)
  117|         if ig >= ig_obs:
  118|             ge += 1
  119|     return (ge + 1) / (n_permutations + 1)

### research.candle_state.m5_incremental:stage1_verdict  (src/research/candle_state/m5_incremental.py:122-130)
  122| def stage1_verdict(gate_a_pass: bool, incremental_p: float,
  123|                    *, alpha: float = SIGNIFICANCE_ALPHA) -> str:
  124|     """Combine Gate A (raw information) and Gate B (incremental beyond M15) into the
  125|     frozen Stage-1 verdict: PASS / M15_REDUNDANT / FAIL (pre-reg D6)."""
  126|     if not gate_a_pass:
  127|         return VERDICT_FAIL
  128|     if incremental_p > alpha:
  129|         return VERDICT_M15_REDUNDANT
  130|     return VERDICT_PASS
STUBS (callees outside this flow - signature + first docstring line only)
- research.conditional_entropy_grid:_entropy_bits  src/research/conditional_entropy_grid.py:132  `def _entropy_bits(rows) -> float:`  - H(direction | partition) in bits via the audited primitive; rows = [[up, down], ...].
- research.conditional_entropy_grid:_partition_entropy_from_ids  src/research/conditional_entropy_grid.py:217  `def _partition_entropy_from_ids(ids: np.ndarray, ups: np.ndarray, cell_total: np.ndarray, k: int) -> float:`  - Weighted H(dir | cell) in bits, vectorised, given fixed cell ids + per-cell totals.
- research.conditional_entropy_grid:seed_for  src/research/conditional_entropy_grid.py:185  `def seed_for(*parts) -> int:`
TRIVIAL (omitted, <= 4 lines): coarse_key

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


============================== PACKET B-0146 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0146 (tier B) - root research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.__init__
- Intended behaviour (spec):
  [research.candle_state.encoder] (authority: src/research/candle_state/encoder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - encoder.py — CandleStateEncoder: a candle window -> discrete state + continuous features.
  - Pure, no-lookahead: `encode(window)` reads only `window` (past + current bar), never future bars — mirroring `research.indicators` discipline. It reuses the audited research ATR (`research.indicators.atr`) so the true-range definition is byte-identical to what every hypothesis/control already uses.
  - The state vocabulary is the user's Stage-1 alphabet, split into four orthogonal axes so the multi-timeframe conjunction can pick the aspect that matters per timeframe:
  - * direction — BULL_STRONG | BULL_WEAK | BEAR_STRONG | BEAR_WEAK | DOJI (body sign + size) * vol — COMPRESSION | NORMAL | EXPANSION (current TR / trailing ATR) * structure — INSIDE_BAR | OUTSIDE_BAR | NORMAL (range vs previous bar) * trend — UP | DOWN | FLAT (close vs trailing SMA)
  - All thresholds are constructor args (declared in the Program-4b/c/d pre-registration, NOT a production config — this is research land, like `conditional_entropy_grid`). Defaults are the pre-registered values. NO magic numbers leak into call sites.
  [research.candle_state.mtf_conjunction] (authority: src/research/candle_state/mtf_conjunction.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - mtf_conjunction.py — MultiTFConjunctionBuilder: M15 window -> {M15,H1,H4} state key.
  - The genuinely-untested frontier: does the SIMULTANEOUS conjunction of the M15 state AND the last-closed H1 state AND the last-closed H4 state carry information a single timeframe does not?
  - NO-LOOKAHEAD IS STRUCTURAL (not asserted, guaranteed by construction): * `detect()` already hands us only `window` = bars up to & including the current M15 bar. * `research.resample` emits a higher-timeframe bucket ONLY when the first child of the NEXT bucket arrives, and drops the trailing in-progress bucket unconditionally. The current M15 bar lives in the in-progress H1/H4 bucket, so that bucket is dropped — the last emitted H1/H4 candle is the most recent FULLY-CLOSED hour/4-hour, whose close is already known. We can never see a not-yet-closed higher-timeframe bar.
  - Pure & deterministic: reuses `research.resample.resample` + `CandleStateEncoder` verbatim; no config, no I/O, no spine import.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiTFConjunctionBuilder.__init__ -> CandleStateEncoder.__init__
- Called from: research.hypotheses.compression_box_straddle:CompressionBoxStraddle.__init__, research.hypotheses.compression_breakout:CompressionBreakout.__init__, research.hypotheses.weekly_sweep_reversal:WeeklySweepReversal.__init__, scripts.research.build_bar_matrix:build_bar_matrix, scripts.research.m5_mtf_information:main

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.__init__  (src/research/candle_state/mtf_conjunction.py:47-64)
   47|     def __init__(
   48|         self,
   49|         encoder: CandleStateEncoder | None = None,
   50|         *,
   51|         rules: Sequence[str] = ("H1", "H4"),
   52|         htf_window: int = 60,
   53|         base_label: str = "M15",
   54|         calendar=None,
   55|     ):
   56|         # CH-corpus-clock-contract-v1: bars are canonical UTC; `calendar` (the instrument's
   57|         # features.market_calendar) cuts the H1/H4 grid. None = UTC grid (constructed data).
   58|         self.calendar = calendar
   59|         self.encoder = encoder or CandleStateEncoder()
   60|         self.rules = tuple(rules)
   61|         self.htf_window = htf_window
   62|         # Label of the BASE timeframe in the conjunction key. Default "M15" keeps every
   63|         # Program-4 key byte-identical; Program 9 passes "M5" with rules ("M15","H1","H4").
   64|         self.base_label = base_label

### research.candle_state.encoder:CandleStateEncoder.__init__  (src/research/candle_state/encoder.py:72-93)
   72|     def __init__(
   73|         self,
   74|         *,
   75|         atr_period: int = 14,
   76|         sma_period: int = 20,
   77|         volume_window: int = 50,
   78|         body_strong_pct: float = 0.6,   # body_pct >= this => *_STRONG
   79|         doji_body_pct: float = 0.1,     # body_pct <= this => DOJI
   80|         compression_atr_ratio: float = 0.7,  # tr/atr <= this => COMPRESSION
   81|         expansion_atr_ratio: float = 1.5,    # tr/atr >= this => EXPANSION
   82|         trend_flat_pct: float = 0.001,  # |close/sma - 1| <= this => FLAT
   83|         lookback: int = 5,              # bars for range_expansion + inside/outside comparison
   84|     ):
   85|         self.atr_period = atr_period
   86|         self.sma_period = sma_period
   87|         self.volume_window = volume_window
   88|         self.body_strong_pct = body_strong_pct
   89|         self.doji_body_pct = doji_body_pct
   90|         self.compression_atr_ratio = compression_atr_ratio
   91|         self.expansion_atr_ratio = expansion_atr_ratio
   92|         self.trend_flat_pct = trend_flat_pct
   93|         self.lookback = lookback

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


============================== PACKET B-0147 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0147 (tier B) - root research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.build
- Intended behaviour (spec):
  [research.candle_state.encoder] (authority: src/research/candle_state/encoder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - encoder.py — CandleStateEncoder: a candle window -> discrete state + continuous features.
  - Pure, no-lookahead: `encode(window)` reads only `window` (past + current bar), never future bars — mirroring `research.indicators` discipline. It reuses the audited research ATR (`research.indicators.atr`) so the true-range definition is byte-identical to what every hypothesis/control already uses.
  - The state vocabulary is the user's Stage-1 alphabet, split into four orthogonal axes so the multi-timeframe conjunction can pick the aspect that matters per timeframe:
  - * direction — BULL_STRONG | BULL_WEAK | BEAR_STRONG | BEAR_WEAK | DOJI (body sign + size) * vol — COMPRESSION | NORMAL | EXPANSION (current TR / trailing ATR) * structure — INSIDE_BAR | OUTSIDE_BAR | NORMAL (range vs previous bar) * trend — UP | DOWN | FLAT (close vs trailing SMA)
  - All thresholds are constructor args (declared in the Program-4b/c/d pre-registration, NOT a production config — this is research land, like `conditional_entropy_grid`). Defaults are the pre-registered values. NO magic numbers leak into call sites.
  [research.candle_state.mtf_conjunction] (authority: src/research/candle_state/mtf_conjunction.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - mtf_conjunction.py — MultiTFConjunctionBuilder: M15 window -> {M15,H1,H4} state key.
  - The genuinely-untested frontier: does the SIMULTANEOUS conjunction of the M15 state AND the last-closed H1 state AND the last-closed H4 state carry information a single timeframe does not?
  - NO-LOOKAHEAD IS STRUCTURAL (not asserted, guaranteed by construction): * `detect()` already hands us only `window` = bars up to & including the current M15 bar. * `research.resample` emits a higher-timeframe bucket ONLY when the first child of the NEXT bucket arrives, and drops the trailing in-progress bucket unconditionally. The current M15 bar lives in the in-progress H1/H4 bucket, so that bucket is dropped — the last emitted H1/H4 candle is the most recent FULLY-CLOSED hour/4-hour, whose close is already known. We can never see a not-yet-closed higher-timeframe bar.
  - Pure & deterministic: reuses `research.resample.resample` + `CandleStateEncoder` verbatim; no config, no I/O, no spine import.
  [research.resample] (authority: src/research/resample.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - resample.py — deterministic calendar OHLCV resampler (Program 3 harness; Program 9 adds the minute-grid "M15" rule so an M5 base can build the M5->{M15,H1,H4} ladder).
  - Behaviour-agnostic, measure-only. Takes a chronologically-ordered list of M15 `Candle`s and aggregates them into higher-timeframe candles by CALENDAR boundary (floor-to-hour for H1, floor-to-4h-aligned-to-00:00 for H4). The output candles are re-read by the SAME `CandleLoader` the rest of the research harness uses, so the audited measurement spine (`forward_walk` intrabar_fixed + `CostModel` + the M4 gate) consumes resampled files with zero changes.
  - WHY A SEPARATE FILE (additive, isolated): Program 3 is a NEW horizon ontology, not a Program-1 parameter pass. It must not touch `runner.py` / `forward_walk.py` / `qualification.py` or any live-spine module. This resampler only produces input data.
  - THE LOAD-BEARING INVARIANT — CAUSALITY (no exceptions) ------------------------------------------------------ A bucket is emitted ONLY when the first child of the NEXT bucket arrives. The current (in-progress) bucket is never finalized from inside itself, and the TRAILING partial bucket is dropped UNCONDITIONALLY (it is never flushed because no later candle triggers it). This is conservative on purpose — it is impossible to leak a not-yet-closed bar's information into a higher-timeframe candle, and it makes the resampler associative (see below). At most one trailing bucket per file is dropped,
  - NEVER FABRICATE CANDLES. Only the M15 children that actually exist in a bucket are aggregated (intra-hour gaps -> fewer children, still a valid bucket). A weekend/holiday gap simply yields no bucket for the empty spans: Friday's bucket flushes when the next (Monday) candle arrives, and no synthetic bars are emitted between them.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiTFConjunctionBuilder.build -> MultiTFConjunctionBuilder._htf_state -> resample -> bucket_floor -> _bucket_start -> _bucket_start_minutes -> _emit -> CandleState.token [i]
- Called from: charts.chart_series:downsample_states, charts.chart_series:to_timeframe, research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.key_series, research.timeframe_ladder.parity:project, scripts.research.build_resampled_data:main
KNOWN (already recorded - do NOT re-report these):
- F-027: Coarser timeframes (H1/H4) do NOT rescue the directional edge — the M15 null replicates
- F-040: The volatility-EXPANSION / compression→expansion TRANSITION channel (F-030's untested successor) is INFORMATIVE but NOT economically consuma

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.build  (src/research/candle_state/mtf_conjunction.py:72-92)
   72|     def build(self, m15_window: Sequence) -> Conjunction:
   73|         bars = list(m15_window)
   74|         if not bars:
   75|             raise ValueError("MultiTFConjunctionBuilder.build: empty window")
   76|         m15_state = self.encoder.encode(bars)
   77|         states: dict[str, CandleState | None] = {}
   78|         for rule in self.rules:
   79|             states[rule] = self._htf_state(bars, rule)
   80| 
   81|         parts = [f"{self.base_label}={m15_state.token()}"]
   82|         for rule in self.rules:
   83|             st = states.get(rule)
   84|             parts.append(f"{rule}={st.token() if st is not None else _MISSING}")
   85|         key = "|".join(parts)
   86| 
   87|         return Conjunction(
   88|             m15=m15_state,
   89|             h1=states.get("H1"),
   90|             h4=states.get("H4"),
   91|             key=key,
   92|         )

### research.resample:resample  (src/research/resample.py:134-165)
  134| def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:
  135|     """Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
  136| 
  137|     Input MUST be time-ordered (the `CandleLoader` guarantees this and raises on
  138|     out-of-order/duplicate timestamps). Emits a bucket only when a later bucket's first
  139|     candle arrives; drops the trailing partial bucket. Returns a fresh list whose
  140|     `index` is the emitted-series position (0..len-1).
  141|     """
  142|     if rule not in _RULE_HOURS and rule not in _RULE_MINUTES:
  143|         raise ValueError(
  144|             f"resample: unsupported rule '{rule}' "
  145|             f"(expected one of {sorted(_RULE_HOURS) + sorted(_RULE_MINUTES)})")
  146| 
  147|     out: list[Candle] = []
  148|     cur_start = None
  149|     cur_children: list[Candle] = []
  150| 
  151|     for c in candles:
  152|         start = bucket_floor(c.timestamp, rule, calendar)
  153|         if cur_start is None:
  154|             cur_start = start
  155|         elif start != cur_start:
  156|             # First child of a later bucket has arrived -> the previous bucket is closed.
  157|             out.append(_emit(cur_children, calendar.to_utc(cur_start) if calendar is not None else cur_start,
  158|                              len(out)))
  159|             cur_start = start
  160|             cur_children = []
  161|         cur_children.append(c)
  162| 
  163|     # The final (cur_start) bucket is intentionally NOT flushed — drop the trailing
  164|     # partial bucket unconditionally (no later candle proves it is closed).
  165|     return out

### research.resample:bucket_floor  (src/research/resample.py:95-113)
   95| def bucket_floor(ts, rule: str, calendar=None):
   96|     """Bucket start of `ts` under `rule` — the one public floor for all supported rules.
   97| 
   98|     Hour rules dispatch to the original `_bucket_start` (identical values by
   99|     construction); minute rules to `_bucket_start_minutes`.
  100| 
  101|     `calendar` (CH-corpus-clock-contract-v1, a `features.market_calendar.CalendarSpec`): `ts` is
  102|     canonical UTC and the floor is taken on the calendar WALL time (the market day starts at wall
  103|     00:00); the returned bucket start is a wall-frame key — map it back with `calendar.to_utc`
  104|     (as `resample` does for labels). `None` = floor `ts` as given."""
  105|     if calendar is not None:
  106|         ts = calendar.wall(ts)
  107|     if rule in _RULE_HOURS:
  108|         return _bucket_start(ts, _RULE_HOURS[rule])
  109|     if rule in _RULE_MINUTES:
  110|         return _bucket_start_minutes(ts, _RULE_MINUTES[rule])
  111|     raise ValueError(
  112|         f"bucket_floor: unsupported rule '{rule}' "
  113|         f"(expected one of {sorted(_RULE_HOURS) + sorted(_RULE_MINUTES)})")

### research.resample:_emit  (src/research/resample.py:116-131)
  116| def _emit(children: list[Candle], start, index: int) -> Candle:
  117|     """Aggregate a non-empty list of child candles into one HTF candle.
  118| 
  119|     open=first.open, high=max, low=min, close=last.close, volume=Decimal-exact sum,
  120|     timestamp=bucket start, index=stream position in the emitted series.
  121|     """
  122|     vol = sum((Decimal(str(c.volume)) for c in children), Decimal(0))
  123|     return Candle(
  124|         timestamp=start,
  125|         open=children[0].open,
  126|         high=max(c.high for c in children),
  127|         low=min(c.low for c in children),
  128|         close=children[-1].close,
  129|         volume=float(vol),
  130|         index=index,
  131|     )
STUBS (callees outside this flow - signature + first docstring line only)
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).
TRIVIAL (omitted, <= 4 lines): MultiTFConjunctionBuilder._htf_state, _bucket_start, _bucket_start_minutes, CandleState.token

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


============================== PACKET B-0148 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0148 (tier B) - root research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.key_series
- Intended behaviour (spec):
  [research.candle_state.mtf_conjunction] (authority: src/research/candle_state/mtf_conjunction.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - mtf_conjunction.py — MultiTFConjunctionBuilder: M15 window -> {M15,H1,H4} state key.
  - The genuinely-untested frontier: does the SIMULTANEOUS conjunction of the M15 state AND the last-closed H1 state AND the last-closed H4 state carry information a single timeframe does not?
  - NO-LOOKAHEAD IS STRUCTURAL (not asserted, guaranteed by construction): * `detect()` already hands us only `window` = bars up to & including the current M15 bar. * `research.resample` emits a higher-timeframe bucket ONLY when the first child of the NEXT bucket arrives, and drops the trailing in-progress bucket unconditionally. The current M15 bar lives in the in-progress H1/H4 bucket, so that bucket is dropped — the last emitted H1/H4 candle is the most recent FULLY-CLOSED hour/4-hour, whose close is already known. We can never see a not-yet-closed higher-timeframe bar.
  - Pure & deterministic: reuses `research.resample.resample` + `CandleStateEncoder` verbatim; no config, no I/O, no spine import.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiTFConjunctionBuilder.key_series
- Called from: scripts.research.m5_mtf_information:_analyze, scripts.research.m5_mtf_information:_pooled, scripts.research.transition_information:_analyze, scripts.research.transition_information:_pooled

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.mtf_conjunction:MultiTFConjunctionBuilder.key_series  (src/research/candle_state/mtf_conjunction.py:95-140)
   95|     def key_series(self, m15_candles: Sequence) -> list[str]:
   96|         """Per-bar conjunction `key` for an entire M15 series in O(n log n).
   97| 
   98|         Equivalent to calling `build(candles[:t+1]).key` for every t, but it resamples each
   99|         higher timeframe ONCE and maps each M15 bar to its last CLOSED HTF bucket by timestamp
  100|         (the bucket strictly before the in-progress one — exactly what `build` drops). Verified
  101|         against `build` in tests. Used by the Stage-1 driver on long (~70k-bar) series.
  102|         """
  103|         import bisect
  104| 
  105|         bars = list(m15_candles)
  106|         n = len(bars)
  107|         # Trailing M15 encoder state per bar (incremental window slice; matches encode()).
  108|         # `win` is the MINIMAL trailing length that makes the capped slice byte-identical to the
  109|         # full-prefix encode (encode internally slices to each indicator's own lookback).
  110|         enc = self.encoder
  111|         m15_tokens: list[str] = []
  112|         win = max(enc.atr_period + 1, enc.sma_period, enc.volume_window, enc.lookback + 1)
  113|         for t in range(n):
  114|             lo = max(0, t - win + 1)
  115|             m15_tokens.append(self.encoder.encode(bars[lo:t + 1]).token())
  116| 
  117|         # Per-rule: resample once, encode each HTF bar with a trailing window, then for each
  118|         # M15 bar pick the last HTF bucket whose start < floor(current bar, rule).
  119|         htf_tokens: dict[str, list[str]] = {}
  120|         for rule in self.rules:
  121|             htf = resample(bars, rule, self.calendar)
  122|             starts = [c.timestamp for c in htf]
  123|             states = [self.encoder.encode(htf[max(0, i - self.htf_window + 1):i + 1]).token()
  124|                       for i in range(len(htf))]
  125|             col: list[str] = []
  126|             for t in range(n):
  127|                 floor_t = bucket_floor(bars[t].timestamp, rule, self.calendar)
  128|                 if self.calendar is not None:        # bucket labels (`starts`) are UTC
  129|                     floor_t = self.calendar.to_utc(floor_t)
  130|                 j = bisect.bisect_left(starts, floor_t) - 1   # last start strictly < floor_t
  131|                 col.append(states[j] if j >= 0 else _MISSING)
  132|             htf_tokens[rule] = col
  133| 
  134|         keys: list[str] = []
  135|         for t in range(n):
  136|             parts = [f"{self.base_label}={m15_tokens[t]}"]
  137|             for rule in self.rules:
  138|                 parts.append(f"{rule}={htf_tokens[rule][t]}")
  139|             keys.append("|".join(parts))
  140|         return keys
STUBS (callees outside this flow - signature + first docstring line only)
- research.resample:resample  src/research/resample.py:134  `def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:`  - Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
- research.resample:bucket_floor  src/research/resample.py:95  `def bucket_floor(ts, rule: str, calendar=None):`  - Bucket start of `ts` under `rule` — the one public floor for all supported rules.
- research.candle_state.encoder:CandleState.token  src/research/candle_state/encoder.py:63  `def token(self) -> str:`  - Compact per-timeframe label for conjunction keys: direction+vol (the two axes

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.to_utc[2]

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


============================== PACKET B-0149 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0149 (tier B) - root research.candle_state.reporting:report
- Intended behaviour (spec):
  [research.candle_state.reporting] (authority: src/research/candle_state/reporting.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - reporting.py — REPORTING-ONLY trade metrics (win-rate, losing streak, rolling-10).
  - The user wants WR ≥ 70%, max losing streak ≤ 3, and a rolling 10-trade window check surfaced alongside every result. Per the approved plan these are **reporting only** — they NEVER gate a promotion. The promote authority remains the expectancy-first `QualificationGate` (intrabar_fixed + 12bps). Nothing in this module imports or touches `research.qualification`; these functions consume a list of per-trade NET R floats and return a dict.
  - Pure & deterministic: stdlib only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): report -> win_rate -> streak_metrics -> rolling_window_metrics
- Called from: scripts.research.qualify_m5_straddle:_run_group, scripts.research.qualify_transitions:_run_group

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.reporting:report  (src/research/candle_state/reporting.py:69-78)
   69| def report(net_rrs: Sequence[float]) -> dict:
   70|     """Convenience rollup of all reporting-only metrics for one trade sequence."""
   71|     rrs = list(net_rrs)
   72|     return {
   73|         "n": len(rrs),
   74|         "win_rate": round(win_rate(rrs), 6),
   75|         "win_rate_ge_70pct": bool(win_rate(rrs) >= 0.70),   # reporting flag only
   76|         **streak_metrics(rrs),
   77|         "rolling_10": rolling_window_metrics(rrs),
   78|     }

### research.candle_state.reporting:win_rate  (src/research/candle_state/reporting.py:17-22)
   17| def win_rate(net_rrs: Sequence[float]) -> float:
   18|     """Fraction of trades with net R > 0. 0.0 for an empty list."""
   19|     rrs = list(net_rrs)
   20|     if not rrs:
   21|         return 0.0
   22|     return sum(1 for r in rrs if r > 0.0) / len(rrs)

### research.candle_state.reporting:streak_metrics  (src/research/candle_state/reporting.py:25-43)
   25| def streak_metrics(net_rrs: Sequence[float]) -> dict:
   26|     """Max consecutive losing / winning run over the (chronological) trade sequence."""
   27|     max_loss = max_win = cur_loss = cur_win = 0
   28|     for r in net_rrs:
   29|         if r > 0.0:
   30|             cur_win += 1
   31|             cur_loss = 0
   32|         elif r < 0.0:
   33|             cur_loss += 1
   34|             cur_win = 0
   35|         else:                       # exactly flat: breaks both runs
   36|             cur_loss = cur_win = 0
   37|         max_loss = max(max_loss, cur_loss)
   38|         max_win = max(max_win, cur_win)
   39|     return {
   40|         "max_losing_streak": max_loss,
   41|         "max_winning_streak": max_win,
   42|         "max_losing_streak_ok": bool(max_loss <= 3),   # reporting flag only
   43|     }

### research.candle_state.reporting:rolling_window_metrics  (src/research/candle_state/reporting.py:46-66)
   46| def rolling_window_metrics(net_rrs: Sequence[float], *, window: int = 10, min_wins: int = 7) -> dict:
   47|     """Rolling `window`-trade analysis. Reports the worst window's win count and whether any
   48|     window falls below `min_wins` wins (the user's "no window worse than 7W/3L" check).
   49|     Reporting only — never gates."""
   50|     rrs = list(net_rrs)
   51|     n = len(rrs)
   52|     wins = [1 if r > 0.0 else 0 for r in rrs]
   53|     if n < window:
   54|         return {"n_windows": 0, "worst_window_wins": None,
   55|                 "all_windows_ok": None, "window": window, "min_wins": min_wins}
   56|     worst = window
   57|     for i in range(0, n - window + 1):
   58|         w = sum(wins[i:i + window])
   59|         worst = min(worst, w)
   60|     return {
   61|         "n_windows": n - window + 1,
   62|         "worst_window_wins": worst,
   63|         "all_windows_ok": bool(worst >= min_wins),     # reporting flag only
   64|         "window": window,
   65|         "min_wins": min_wins,
   66|     }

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


============================== PACKET B-0150 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0150 (tier B) - root research.candle_state.transition_target:atr_per_bar
- Intended behaviour (spec):
  [research.candle_state.transition_target] (authority: src/research/candle_state/transition_target.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - transition_target.py — non-directional FORWARD target labelers (Stage-1 only).
  - Program 4b/4c/4d targets are deliberately NON-DIRECTIONAL — they ask "does *something* happen" (volatility expands / range expands / the state persists / a regime transition occurs), never "does price go up or down." That is the whole point: the directional channel is falsified (F-019…F-027/F-035); these probe a different information channel (F-030's untested TRANSITION successor).
  - Each labeler returns `(target, valid)` aligned 1:1 with the input bars: * target[t] ∈ {0,1} — the forward event at bar t (0 where invalid) * valid[t] ∈ {F,T} — whether bar t has a well-defined forward target
  - Pure & deterministic: numpy + stdlib. ATR reuses `research.indicators.atr` (identical TR def).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): atr_per_bar -> vol_expansion_target [i] -> range_expansion_target [i] -> _range_per_bar -> persistence_target [i] -> regime_transition_target [i]
- Called from: scripts.research.m5_mtf_information:_analyze, scripts.research.m5_mtf_information:_pooled, scripts.research.m5_mtf_information:_targets, scripts.research.transition_information:_analyze, scripts.research.transition_information:_pooled

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.transition_target:atr_per_bar  (src/research/candle_state/transition_target.py:25-32)
   25| def atr_per_bar(candles: Sequence, period: int = 14) -> np.ndarray:
   26|     """Trailing ATR at each bar (atr over the trailing `period`+1 window). atrs[t]=0 in warmup."""
   27|     bars = list(candles)
   28|     n = len(bars)
   29|     out = np.zeros(n, dtype=float)
   30|     for t in range(1, n):
   31|         out[t] = _atr(bars[max(0, t - period): t + 1], period)
   32|     return out

### research.candle_state.transition_target:vol_expansion_target  (src/research/candle_state/transition_target.py:40-54)
   40| def vol_expansion_target(atrs: np.ndarray, *, k: int, theta: float) -> tuple[np.ndarray, np.ndarray]:
   41|     """target[t]=1 iff mean(ATR over t+1..t+k) / ATR[t] > theta (forward vol expansion)."""
   42|     a = np.asarray(atrs, dtype=float)
   43|     n = a.size
   44|     target = np.zeros(n, dtype=np.int64)
   45|     valid = np.zeros(n, dtype=bool)
   46|     for t in range(n - k):
   47|         if a[t] <= 0.0:
   48|             continue
   49|         fwd = a[t + 1: t + 1 + k]
   50|         if fwd.size < k or np.any(fwd <= 0.0):
   51|             continue
   52|         valid[t] = True
   53|         target[t] = 1 if (fwd.mean() / a[t]) > theta else 0
   54|     return target, valid

### research.candle_state.transition_target:range_expansion_target  (src/research/candle_state/transition_target.py:57-71)
   57| def range_expansion_target(candles: Sequence, *, k: int, theta: float) -> tuple[np.ndarray, np.ndarray]:
   58|     """target[t]=1 iff mean(range over t+1..t+k) / range[t] > theta (forward range expansion)."""
   59|     r = _range_per_bar(candles)
   60|     n = r.size
   61|     target = np.zeros(n, dtype=np.int64)
   62|     valid = np.zeros(n, dtype=bool)
   63|     for t in range(n - k):
   64|         if r[t] <= 0.0:
   65|             continue
   66|         fwd = r[t + 1: t + 1 + k]
   67|         if fwd.size < k:
   68|             continue
   69|         valid[t] = True
   70|         target[t] = 1 if (fwd.mean() / r[t]) > theta else 0
   71|     return target, valid

### research.candle_state.transition_target:persistence_target  (src/research/candle_state/transition_target.py:75-90)
   75| def persistence_target(cell_labels: Sequence[str], *, k: int) -> tuple[np.ndarray, np.ndarray]:
   76|     """target[t]=1 iff the cell label is unchanged across t+1..t+k (the state persists k bars).
   77| 
   78|     Non-directional: it asks whether the *conjunction state itself* is sticky, conditioned on
   79|     which state it is (the cell). NA cells are invalid (warmup)."""
   80|     labels = list(cell_labels)
   81|     n = len(labels)
   82|     target = np.zeros(n, dtype=np.int64)
   83|     valid = np.zeros(n, dtype=bool)
   84|     for t in range(n - k):
   85|         cur = labels[t]
   86|         if not cur or cur.endswith("=NA") or "=NA" in cur:
   87|             continue
   88|         valid[t] = True
   89|         target[t] = 1 if all(labels[t + j] == cur for j in range(1, k + 1)) else 0
   90|     return target, valid

### research.candle_state.transition_target:regime_transition_target  (src/research/candle_state/transition_target.py:94-108)
   94| def regime_transition_target(
   95|     vol_labels: Sequence[str], *, k: int, from_state: str = "COMPRESSION", to_state: str = "EXPANSION",
   96| ) -> tuple[np.ndarray, np.ndarray]:
   97|     """Among bars currently in `from_state`, target[t]=1 iff `to_state` occurs within the next k
   98|     bars (a forward regime CHANGE). valid only where current vol == from_state."""
   99|     labels = list(vol_labels)
  100|     n = len(labels)
  101|     target = np.zeros(n, dtype=np.int64)
  102|     valid = np.zeros(n, dtype=bool)
  103|     for t in range(n - k):
  104|         if labels[t] != from_state:
  105|             continue
  106|         valid[t] = True
  107|         target[t] = 1 if any(labels[t + j] == to_state for j in range(1, k + 1)) else 0
  108|     return target, valid
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): _range_per_bar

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



============================== PACKET B-0139 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0139 (tier B) - root research.band_validation:validate_partitions
- Intended behaviour (spec):
  [research.band_validation] (authority: src/research/band_validation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - band_validation.py — do candidate band thresholds correspond to STABLE BEHAVIORAL REGIMES?
  - WHY THIS EXISTS (user directive 2026-07-24) Quantile edges partition a continuous feature by FREQUENCY. Frequency is not meaning: a cut at the 20th percentile is arbitrary unless the market actually BEHAVES differently on either side. This module decides whether a candidate partition's semantic labels ("StrongBull" ...) are earned by behavior — before any ontology freeze. The existing volatility_regime terciles (0.33/0.66) were only ever certified for computational parity, never behaviorally; this does not repeat that.
  - THREE BEHAVIORAL BATTERIES (per candidate partition) 1. PERSISTENCE — do band labels persist (k-bar stickiness) far above an i.i.d.-shuffle null? A regime is temporally coherent; bar-to-bar flicker is not a regime. 2. TRANSITION — is the between-band transition matrix ADJACENCY-DOMINANT (ordered), i.e. the mean band-distance of transitions is smaller than a shuffle null? An ordered partition of a continuous process rarely jumps StrongBull->StrongBear. 3. FORWARD-RET — are per-band forward returns MONOTONE in band index, with adjacent-band CIs SEPARATED at each claimed boundary, and the orderin
  - AUTHORITY (§6.5 — read before citing) DESCRIPTIVE ONLY, Authority-Ladder Level <= 1. A PASS licenses the semantic LABEL (naming honesty) — it is NOT an economic-edge claim and grants NO trading/production authority. Whether a band carries tradeable edge is a separate question owned by the M4 qualification gate.
  - FORWARD RETURN IS DIRECTION-AGNOSTIC ATR-UNIT DRIFT (not forward_walk SL/TP) Bands are bar-level descriptions with no declared trade direction; simulating a directional trade would invent policy. We measure signed forward drift (close[t+h]-close[t])/ATR_abs[t] — the same rationale shape_statistics.py documents — from the RAW price path, never opportunities.jsonl (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_partitions -> evaluate_partition -> assign_bands -> persistence_battery -> _codes -> _persistence_rate -> _run_lengths -> _seed_from_key
- Called from: research.band_validation:forward_return_battery, research.band_validation:transition_battery, scripts.research.validate_fm030_bands:main

CODE (only these functions are under review; STUBS are context only)
### research.band_validation:validate_partitions  (src/research/band_validation.py:403-426)
  403| def validate_partitions(values: Sequence[float], fwd_ret: Sequence[float], years: Sequence[int],
  404|                         specs: Sequence[BandSpec], params: BandValidationParams) -> BandValidationReport:
  405|     """Run every candidate partition; recommend the behaviorally-best (most supported boundaries,
  406|     tie-broken by monotonicity), or None if all NOT_SUPPORTED."""
  407|     if not (len(values) == len(fwd_ret) == len(years)):
  408|         raise ValueError(
  409|             f"length mismatch: values={len(values)} fwd_ret={len(fwd_ret)} years={len(years)}")
  410|     verdicts = [evaluate_partition(values, fwd_ret, years, s, params) for s in specs]
  411| 
  412|     eligible = [v for v in verdicts if v.verdict in ("FROZEN_ELIGIBLE", "MERGE_RECOMMENDED")]
  413|     recommended = None
  414|     if eligible:
  415|         best = max(eligible, key=lambda v: (len(v.supported_edges),
  416|                                             v.forward_return.get("spearman_rho") or 0.0))
  417|         recommended = best.name
  418| 
  419|     return BandValidationReport(
  420|         n_bars=len(values), fwd_horizon=params.fwd_horizon, partitions=tuple(verdicts),
  421|         recommended=recommended,
  422|         params={"k_persist": params.k_persist, "fwd_horizon": params.fwd_horizon,
  423|                 "n_perm": params.n_perm, "alpha": params.alpha, "rho_min": params.rho_min,
  424|                 "stab_min": params.stab_min, "min_cell": params.min_cell, "seed": params.seed,
  425|                 "ci": {"n_boot": params.ci.n_boot, "alpha": params.ci.alpha, "seed": params.ci.seed}},
  426|     )

### research.band_validation:evaluate_partition  (src/research/band_validation.py:351-386)
  351| def evaluate_partition(values: Sequence[float], fwd_ret: Sequence[float], years: Sequence[int],
  352|                        spec: BandSpec, params: BandValidationParams) -> PartitionVerdict:
  353|     labels = assign_bands(values, spec)
  354|     order = list(spec.labels)
  355|     pb = persistence_battery(labels, order, k=params.k_persist, n_perm=params.n_perm,
  356|                              seed=_seed_from_key(f"{params.seed}|persist|{spec.name}"))
  357|     tb = transition_battery(labels, order, n_perm=params.n_perm,
  358|                             seed=_seed_from_key(f"{params.seed}|trans|{spec.name}"))
  359|     fb = forward_return_battery(labels, fwd_ret, years, order, ci=params.ci,
  360|                                 min_cell=params.min_cell, rho_min=params.rho_min,
  361|                                 stab_min=params.stab_min,
  362|                                 seed=_seed_from_key(f"{params.seed}|fwd|{spec.name}"))
  363| 
  364|     persistence_pass = bool(np.isfinite(pb["p"]) and pb["p"] < params.alpha
  365|                             and pb["real_rate"] > pb["null_mean"])
  366|     transition_pass = bool(np.isfinite(tb["p"]) and tb["p"] < params.alpha
  367|                            and tb["real_mean_distance"] < tb["null_mean_distance"])
  368| 
  369|     supported = tuple(fb["supported_edges"])
  370|     n_edges = len(spec.edges)
  371|     core_pass = persistence_pass and transition_pass and fb["monotonic_pass"] and fb["stability_pass"]
  372| 
  373|     if not core_pass:
  374|         fails = [n for n, ok in (("persistence", persistence_pass), ("transition", transition_pass),
  375|                                  ("monotonic", fb["monotonic_pass"]),
  376|                                  ("stability", fb["stability_pass"])) if not ok]
  377|         verdict, reason = "NOT_SUPPORTED", f"failed: {','.join(fails)}"
  378|     elif len(supported) == n_edges:
  379|         verdict, reason = "FROZEN_ELIGIBLE", "all boundaries behaviorally separated"
  380|     elif len(supported) >= 1:
  381|         verdict, reason = "MERGE_RECOMMENDED", (
  382|             f"{len(supported)}/{n_edges} boundaries separated; merge the rest")
  383|     else:
  384|         verdict, reason = "NOT_SUPPORTED", "no boundary separates forward return (all CIs overlap)"
  385| 
  386|     return PartitionVerdict(spec.name, verdict, pb, tb, fb, supported, reason)

### research.band_validation:assign_bands  (src/research/band_validation.py:126-136)
  126| def assign_bands(values: Sequence[float], spec: BandSpec) -> list[str | None]:
  127|     """Map each finite value to its band label; non-finite -> None (excluded downstream)."""
  128|     v = np.asarray(values, dtype=np.float64)
  129|     edges = np.asarray(spec.edges, dtype=np.float64)
  130|     out: list[str | None] = []
  131|     for x in v:
  132|         if not np.isfinite(x):
  133|             out.append(None)
  134|             continue
  135|         out.append(spec.labels[int(np.searchsorted(edges, x, side="right"))])
  136|     return out

### research.band_validation:persistence_battery  (src/research/band_validation.py:189-211)
  189| def persistence_battery(labels: Sequence[str | None], order: Sequence[str], *, k: int,
  190|                         n_perm: int, seed: int) -> dict:
  191|     """Real k-bar persistence rate vs an i.i.d.-shuffle null (destroys temporal order, keeps the
  192|     marginal). p = P(null_rate >= real_rate); a low p means the bands are genuinely sticky."""
  193|     lab = list(labels)
  194|     codes = _codes(lab, order)
  195|     real, m = _persistence_rate(codes, k)
  196| 
  197|     rng = np.random.default_rng(seed)
  198|     ge = 0
  199|     null_rates = []
  200|     for _ in range(n_perm):
  201|         r, _m = _persistence_rate(rng.permutation(codes), k)
  202|         r = 0.0 if r != r else r                       # nan-safe
  203|         null_rates.append(r)
  204|         if r >= real:
  205|             ge += 1
  206|     p = (ge + 1) / (n_perm + 1)
  207|     null_mean = float(np.mean(null_rates)) if null_rates else float("nan")
  208|     runs = _run_lengths(lab)
  209|     mean_dwell = {b: float(np.mean(v)) for b, v in runs.items()}
  210|     return {"real_rate": real, "null_mean": null_mean, "p": p, "n_valid": int(m),
  211|             "mean_dwell": mean_dwell}

### research.band_validation:_persistence_rate  (src/research/band_validation.py:149-161)
  149| def _persistence_rate(codes: np.ndarray, k: int) -> tuple[float, int]:
  150|     """Fraction of valid bars whose label is unchanged across the next k bars. Matches
  151|     persistence_target: base bar must be labelled (code != -1); any future != base ⇒ not persistent."""
  152|     n = codes.size
  153|     if n <= k:
  154|         return float("nan"), 0
  155|     base = codes[:n - k]
  156|     valid = base != -1
  157|     unchanged = np.ones(n - k, dtype=bool)
  158|     for j in range(1, k + 1):
  159|         unchanged &= (codes[j:n - k + j] == base)
  160|     m = int(valid.sum())
  161|     return (float(unchanged[valid].mean()) if m > 0 else float("nan")), m

### research.band_validation:_run_lengths  (src/research/band_validation.py:176-186)
  176| def _run_lengths(labels: Sequence[str | None]) -> dict[str, list[int]]:
  177|     runs: dict[str, list[int]] = {}
  178|     cur, length = None, 0
  179|     for lab in list(labels) + [object()]:  # sentinel flush
  180|         if lab == cur:
  181|             length += 1
  182|         else:
  183|             if cur is not None and length > 0:
  184|                 runs.setdefault(cur, []).append(length)
  185|             cur, length = lab, 1
  186|     return runs
STUBS (callees outside this flow - signature + first docstring line only)
- research.band_validation:transition_battery  src/research/band_validation.py:216  `def transition_battery(labels: Sequence[str | None], order: Sequence[str], *, n_perm: int,`  - Real mean band-distance of transitions vs a shuffle null. Ordered/adjacency-dominant bands
- research.band_validation:forward_return_battery  src/research/band_validation.py:261  `def forward_return_battery(labels: Sequence[str | None], fwd_ret: Sequence[float],`  - Per-band forward-return mean + bootstrap CI; monotonicity in band index; adjacent-boundary
TRIVIAL (omitted, <= 4 lines): _codes, _seed_from_key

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


============================== PACKET B-0140 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0140 (tier B) - root research.candle_state.encoder:CandleStateEncoder.encode
- Intended behaviour (spec):
  [research.candle_state.encoder] (authority: src/research/candle_state/encoder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - encoder.py — CandleStateEncoder: a candle window -> discrete state + continuous features.
  - Pure, no-lookahead: `encode(window)` reads only `window` (past + current bar), never future bars — mirroring `research.indicators` discipline. It reuses the audited research ATR (`research.indicators.atr`) so the true-range definition is byte-identical to what every hypothesis/control already uses.
  - The state vocabulary is the user's Stage-1 alphabet, split into four orthogonal axes so the multi-timeframe conjunction can pick the aspect that matters per timeframe:
  - * direction — BULL_STRONG | BULL_WEAK | BEAR_STRONG | BEAR_WEAK | DOJI (body sign + size) * vol — COMPRESSION | NORMAL | EXPANSION (current TR / trailing ATR) * structure — INSIDE_BAR | OUTSIDE_BAR | NORMAL (range vs previous bar) * trend — UP | DOWN | FLAT (close vs trailing SMA)
  - All thresholds are constructor args (declared in the Program-4b/c/d pre-registration, NOT a production config — this is research land, like `conditional_entropy_grid`). Defaults are the pre-registered values. NO magic numbers leak into call sites.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CandleStateEncoder._range_expansion
- Called from: research.candle_state.encoder:CandleStateEncoder.encode

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.encoder:CandleStateEncoder._range_expansion  (src/research/candle_state/encoder.py:165-177)
  165|     def _range_expansion(self, window) -> float:
  166|         bars = window[-(self.lookback + 1):]
  167|         if len(bars) < 2:
  168|             return 1.0
  169|         cur = float(bars[-1].high) - float(bars[-1].low)
  170|         prior = [float(b.high) - float(b.low) for b in bars[:-1]]
  171|         prior = [r for r in prior if r > 0.0]
  172|         if not prior:
  173|             return 1.0
  174|         mean_prior = sum(prior) / len(prior)
  175|         if mean_prior <= 0.0:
  176|             return 1.0
  177|         return cur / mean_prior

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


============================== PACKET B-0141 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0141 (tier B) - root research.candle_state.encoder:CandleStateEncoder.encode
- Intended behaviour (spec):
  [research.candle_state.encoder] (authority: src/research/candle_state/encoder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - encoder.py — CandleStateEncoder: a candle window -> discrete state + continuous features.
  - Pure, no-lookahead: `encode(window)` reads only `window` (past + current bar), never future bars — mirroring `research.indicators` discipline. It reuses the audited research ATR (`research.indicators.atr`) so the true-range definition is byte-identical to what every hypothesis/control already uses.
  - The state vocabulary is the user's Stage-1 alphabet, split into four orthogonal axes so the multi-timeframe conjunction can pick the aspect that matters per timeframe:
  - * direction — BULL_STRONG | BULL_WEAK | BEAR_STRONG | BEAR_WEAK | DOJI (body sign + size) * vol — COMPRESSION | NORMAL | EXPANSION (current TR / trailing ATR) * structure — INSIDE_BAR | OUTSIDE_BAR | NORMAL (range vs previous bar) * trend — UP | DOWN | FLAT (close vs trailing SMA)
  - All thresholds are constructor args (declared in the Program-4b/c/d pre-registration, NOT a production config — this is research land, like `conditional_entropy_grid`). Defaults are the pre-registered values. NO magic numbers leak into call sites.
  [research.indicators] (authority: src/research/indicators.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - indicators.py — small, dependency-light technical helpers for hypotheses/controls.
  - Pure stdlib, no lookahead: every helper consumes only the bars it is given (the past window up to and including the current bar). Hypotheses call these inside detect().
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CandleStateEncoder.encode -> CandleStateEncoder._geometry -> CandleStateEncoder._direction -> CandleStateEncoder._vol -> CandleStateEncoder._structure -> CandleStateEncoder._trend -> sma -> CandleStateEncoder._volume_z
- Called from: interpreters.reference:MovingAverageCrossInterpreter._observe, research.forensics:_record, research.hypotheses.mean_reversion:MeanReversion.detect

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.encoder:CandleStateEncoder.encode  (src/research/candle_state/encoder.py:180-204)
  180|     def encode(self, window: Sequence) -> CandleState:
  181|         """Encode the bar at the end of `window`. Requires a non-empty window."""
  182|         bars = list(window)
  183|         if not bars:
  184|             raise ValueError("CandleStateEncoder.encode: empty window")
  185|         bar = bars[-1]
  186|         prev = bars[-2] if len(bars) >= 2 else None
  187| 
  188|         body_pct, upper, lower = self._geometry(bar)
  189|         a = atr(bars, self.atr_period)
  190|         cur_tr = float(bar.high) - float(bar.low)
  191|         atr_ratio = (cur_tr / a) if a > 0.0 else 0.0
  192| 
  193|         return CandleState(
  194|             direction=self._direction(bar, body_pct),
  195|             vol=self._vol(atr_ratio),
  196|             structure=self._structure(bar, prev),
  197|             trend=self._trend(bar, bars),
  198|             body_pct=round(body_pct, 6),
  199|             upper_wick_pct=round(upper, 6),
  200|             lower_wick_pct=round(lower, 6),
  201|             volume_z=round(self._volume_z(bars), 6),
  202|             atr_ratio=round(atr_ratio, 6),
  203|             range_expansion_ratio=round(self._range_expansion(bars), 6),
  204|         )

### research.candle_state.encoder:CandleStateEncoder._geometry  (src/research/candle_state/encoder.py:97-107)
   97|     def _geometry(bar) -> tuple[float, float, float]:
   98|         """(body_pct, upper_wick_pct, lower_wick_pct); 0/0/0 for a zero-range bar."""
   99|         hi, lo = float(bar.high), float(bar.low)
  100|         rng = hi - lo
  101|         if rng <= 0.0:
  102|             return 0.0, 0.0, 0.0
  103|         o, c = float(bar.open), float(bar.close)
  104|         body = abs(c - o) / rng
  105|         upper = (hi - max(o, c)) / rng
  106|         lower = (min(o, c) - lo) / rng
  107|         return body, upper, lower

### research.candle_state.encoder:CandleStateEncoder._direction  (src/research/candle_state/encoder.py:109-115)
  109|     def _direction(self, bar, body_pct: float) -> str:
  110|         if body_pct <= self.doji_body_pct:
  111|             return DIR_DOJI
  112|         strong = body_pct >= self.body_strong_pct
  113|         if bool(bar.is_bullish):
  114|             return DIR_BULL_STRONG if strong else DIR_BULL_WEAK
  115|         return DIR_BEAR_STRONG if strong else DIR_BEAR_WEAK

### research.candle_state.encoder:CandleStateEncoder._vol  (src/research/candle_state/encoder.py:117-124)
  117|     def _vol(self, atr_ratio: float) -> str:
  118|         if atr_ratio <= 0.0:
  119|             return VOL_NORMAL
  120|         if atr_ratio <= self.compression_atr_ratio:
  121|             return VOL_COMPRESSION
  122|         if atr_ratio >= self.expansion_atr_ratio:
  123|             return VOL_EXPANSION
  124|         return VOL_NORMAL

### research.candle_state.encoder:CandleStateEncoder._structure  (src/research/candle_state/encoder.py:126-135)
  126|     def _structure(self, bar, prev) -> str:
  127|         if prev is None:
  128|             return STRUCT_NORMAL
  129|         hi, lo = float(bar.high), float(bar.low)
  130|         ph, pl = float(prev.high), float(prev.low)
  131|         if hi <= ph and lo >= pl:
  132|             return STRUCT_INSIDE
  133|         if hi >= ph and lo <= pl:
  134|             return STRUCT_OUTSIDE
  135|         return STRUCT_NORMAL

### research.candle_state.encoder:CandleStateEncoder._trend  (src/research/candle_state/encoder.py:137-148)
  137|     def _trend(self, bar, window) -> str:
  138|         if len(window) < self.sma_period:
  139|             return TREND_FLAT
  140|         ma = sma(window, self.sma_period)
  141|         if ma <= 0.0:
  142|             return TREND_FLAT
  143|         dev = float(bar.close) / ma - 1.0
  144|         if dev > self.trend_flat_pct:
  145|             return TREND_UP
  146|         if dev < -self.trend_flat_pct:
  147|             return TREND_DOWN
  148|         return TREND_FLAT

### research.indicators:sma  (src/research/indicators.py:31-36)
   31| def sma(window: Sequence, period: int, field: str = "close") -> float:
   32|     """Simple moving average of `field` over the last `period` bars. 0.0 if empty."""
   33|     bars = list(window)[-period:]
   34|     if not bars:
   35|         return 0.0
   36|     return sum(float(getattr(b, field)) for b in bars) / len(bars)

### research.candle_state.encoder:CandleStateEncoder._volume_z  (src/research/candle_state/encoder.py:150-163)
  150|     def _volume_z(self, window) -> float:
  151|         vols = [float(b.volume) for b in window[-self.volume_window:]]
  152|         if len(vols) < 2:
  153|             return 0.0
  154|         prior = vols[:-1]   # trailing stats exclude the current bar (no self-leak)
  155|         n = len(prior)
  156|         if n < 1:
  157|             return 0.0
  158|         mean = sum(prior) / n
  159|         var = sum((v - mean) ** 2 for v in prior) / n
  160|         std = var ** 0.5
  161|         if std <= 0.0:
  162|             return 0.0
  163|         return (vols[-1] - mean) / std
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- research.candle_state.encoder:CandleStateEncoder._range_expansion  src/research/candle_state/encoder.py:165  `def _range_expansion(self, window) -> float:`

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


============================== PACKET B-0142 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0142 (tier B) - root research.candle_state.info_robustness:permutation_p
- Intended behaviour (spec):
  [research.candle_state.info_robustness] (authority: src/research/candle_state/info_robustness.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - info_robustness.py — Stage-1 information-robustness kernels (FROZEN thresholds in pre-reg).
  - A conjunction may show a significant in-sample information gain by luck. Before it earns a Stage-2 economic test it must survive three pre-registered robustness gates (Program 4b/c/d pre-registration):
  - 1. mi_stability — MI/IG retention from train (2024) to test (2025) ≥ 50%. 2. info_half_life — IG must still be ≥ 50% of its horizon-1 value at horizon ≥ 4 bars. 3. cross_market — crypto PASS + FX PASS ⇒ UNIVERSAL; crypto PASS + FX FAIL ⇒ DOMAIN_SPECIFIC; else ⇒ REJECTED.
  - All three reuse the audited information-gain primitive (`conditional_entropy_grid.partition_stat`, which itself reuses the audited entropy primitive). Pure & deterministic: numpy + stdlib.
  [research.conditional_entropy_grid] (authority: src/research/conditional_entropy_grid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - conditional_entropy_grid.py — Phase B (B1): where, if anywhere, does next-direction become conditionally predictable?
  - MEASURE-ONLY, fully spine-free (candle-only proxies — no CRT/sweep/telemetry labels; that is B2). Generalises `process_diagnostics.direction_conditional_entropy` (vol-band only) to a configurable partition `session x vol-tercile x momentum-regime`, measured at multiple horizons, across instruments.
  - The inferential object is the PARTITION, not the cell (the key statistical discipline): * per cell we report H(sign r_{t+h} | cell), n, p_up -> EXPLANATORY (interpretation) * per (instrument, horizon) PARTITION we test the information gain IG = H(sign r_{t+h}) - H(sign r_{t+h} | partition) against a label-permutation null (shuffle the direction labels, preserving cell cardinalities), so adding cells cannot trivially "win" -> INFERENTIAL (p-value) The caller (driver) BH-corrects the partition p-values within each family (per-instrument vs pooled) and only then interprets cells inside significan
  - Pure & deterministic: numpy + stdlib, seeded permutations, no wall-clock, no spine import. Reuses the audited entropy primitive `process_diagnostics._conditional_entropy_bits`, the research ATR, and the same tercile cuts as `process_characterization`.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): permutation_p -> permutation_pvalue -> _partition_entropy_from_ids -> seed_for
- Called from: research.candle_state.m5_incremental:within_coarse_permutation_p, scripts.research.m5_mtf_information:_pooled, scripts.research.m5_mtf_information:_program_block, scripts.research.phase_b_conditional_entropy:main, scripts.research.transition_information:_analyze

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.info_robustness:permutation_p  (src/research/candle_state/info_robustness.py:40-47)
   40| def permutation_p(cells: Sequence[str], target: np.ndarray, valid: np.ndarray,
   41|                   *, n_permutations: int, name: str) -> float:
   42|     """Add-one permutation p-value of the partition's IG (reuses the audited test)."""
   43|     labels = [c for c, v in zip(cells, valid.tolist()) if v]
   44|     ups = np.asarray([int(t) for t, v in zip(target.tolist(), valid.tolist()) if v], dtype=np.int64)
   45|     if ups.size == 0:
   46|         return 1.0
   47|     return permutation_pvalue(labels, ups, n_permutations, seed_for(name))

### research.conditional_entropy_grid:permutation_pvalue  (src/research/conditional_entropy_grid.py:189-214)
  189| def permutation_pvalue(labels: Sequence[str], ups: np.ndarray, n_permutations: int, seed: int) -> float:
  190|     """Label-permutation test of the PARTITION's information gain. Null = direction is
  191|     independent of the cell (shuffle `ups`, preserving cell cardinalities). Deterministic.
  192|     Returns add-one p = (#(IG_perm >= IG_obs) + 1)/(n_perm + 1); 1.0 if degenerate."""
  193|     total = int(ups.size)
  194|     if total == 0 or n_permutations <= 0:
  195|         return 1.0
  196|     # Map cells -> contiguous ids; precompute fixed per-cell totals.
  197|     uniq = sorted(set(labels))
  198|     cid = {c: i for i, c in enumerate(uniq)}
  199|     ids = np.fromiter((cid[l] for l in labels), dtype=np.int64, count=total)
  200|     k = len(uniq)
  201|     cell_total = np.bincount(ids, minlength=k).astype(float)
  202|     total_up = float(ups.sum())
  203|     h_uncond = _entropy_bits([[int(total_up), total - int(total_up)]])
  204|     ig_obs = h_uncond - _partition_entropy_from_ids(ids, ups.astype(float), cell_total, k)
  205| 
  206|     rng = np.random.default_rng(seed)
  207|     up_f = ups.astype(float)
  208|     ge = 0
  209|     for _ in range(n_permutations):
  210|         perm = rng.permutation(up_f)
  211|         ig = h_uncond - _partition_entropy_from_ids(ids, perm, cell_total, k)
  212|         if ig >= ig_obs:
  213|             ge += 1
  214|     return (ge + 1) / (n_permutations + 1)

### research.conditional_entropy_grid:_partition_entropy_from_ids  (src/research/conditional_entropy_grid.py:217-229)
  217| def _partition_entropy_from_ids(ids: np.ndarray, ups: np.ndarray, cell_total: np.ndarray, k: int) -> float:
  218|     """Weighted H(dir | cell) in bits, vectorised, given fixed cell ids + per-cell totals."""
  219|     up = np.bincount(ids, weights=ups, minlength=k)
  220|     total = cell_total.sum()
  221|     if total <= 0:
  222|         return float("nan")
  223|     with np.errstate(divide="ignore", invalid="ignore"):
  224|         p = np.where(cell_total > 0, up / cell_total, 0.0)
  225|         # binary entropy in bits; 0 at p in {0,1}
  226|         term = np.zeros_like(p)
  227|         m = (p > 0.0) & (p < 1.0)
  228|         term[m] = -(p[m] * np.log2(p[m]) + (1 - p[m]) * np.log2(1 - p[m]))
  229|     return float(np.sum((cell_total / total) * term))
STUBS (callees outside this flow - signature + first docstring line only)
- research.conditional_entropy_grid:_entropy_bits  src/research/conditional_entropy_grid.py:132  `def _entropy_bits(rows) -> float:`  - H(direction | partition) in bits via the audited primitive; rows = [[up, down], ...].
TRIVIAL (omitted, <= 4 lines): seed_for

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


============================== PACKET B-0143 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0143 (tier B) - root research.candle_state.info_robustness:mi_stability
- Intended behaviour (spec):
  [research.candle_state.info_robustness] (authority: src/research/candle_state/info_robustness.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - info_robustness.py — Stage-1 information-robustness kernels (FROZEN thresholds in pre-reg).
  - A conjunction may show a significant in-sample information gain by luck. Before it earns a Stage-2 economic test it must survive three pre-registered robustness gates (Program 4b/c/d pre-registration):
  - 1. mi_stability — MI/IG retention from train (2024) to test (2025) ≥ 50%. 2. info_half_life — IG must still be ≥ 50% of its horizon-1 value at horizon ≥ 4 bars. 3. cross_market — crypto PASS + FX PASS ⇒ UNIVERSAL; crypto PASS + FX FAIL ⇒ DOMAIN_SPECIFIC; else ⇒ REJECTED.
  - All three reuse the audited information-gain primitive (`conditional_entropy_grid.partition_stat`, which itself reuses the audited entropy primitive). Pure & deterministic: numpy + stdlib.
  [research.conditional_entropy_grid] (authority: src/research/conditional_entropy_grid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - conditional_entropy_grid.py — Phase B (B1): where, if anywhere, does next-direction become conditionally predictable?
  - MEASURE-ONLY, fully spine-free (candle-only proxies — no CRT/sweep/telemetry labels; that is B2). Generalises `process_diagnostics.direction_conditional_entropy` (vol-band only) to a configurable partition `session x vol-tercile x momentum-regime`, measured at multiple horizons, across instruments.
  - The inferential object is the PARTITION, not the cell (the key statistical discipline): * per cell we report H(sign r_{t+h} | cell), n, p_up -> EXPLANATORY (interpretation) * per (instrument, horizon) PARTITION we test the information gain IG = H(sign r_{t+h}) - H(sign r_{t+h} | partition) against a label-permutation null (shuffle the direction labels, preserving cell cardinalities), so adding cells cannot trivially "win" -> INFERENTIAL (p-value) The caller (driver) BH-corrects the partition p-values within each family (per-instrument vs pooled) and only then interprets cells inside significan
  - Pure & deterministic: numpy + stdlib, seeded permutations, no wall-clock, no spine import. Reuses the audited entropy primitive `process_diagnostics._conditional_entropy_bits`, the research ATR, and the same tercile cuts as `process_characterization`.
  [research.process_diagnostics] (authority: src/research/process_diagnostics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - process_diagnostics.py — significance tests over the Phase-1 process fingerprint.
  - MEASURE-ONLY, BNBUSDT-scoped research (decoupled from the live spine: no config, no governance, no decision path). Phase 1 (`process_characterization.py`) described the series; this module turns each "it looks like X" into a statistic with a verdict, and answers the real open question: *after volatility state is known, is there any (even nonlinear) information left in direction?* ACF/Hurst catch only linear structure — mutual information + conditional entropy catch what they miss.
  - Four diagnostics: 1. Ljung-Box Q — is the linear autocorrelation jointly zero? (returns / e^2 / ATR) 2. ARCH-LM — is there volatility clustering? (LM = T*R^2 on lagged e^2) 3. Mutual information — nonlinear dependence ACF cannot see (3 pairs, vs shuffled surrogate) 4. Direction entropy — H(sign r_{t+1} | sign r_t) within the same vol band (coin-flip test)
  - Pure & deterministic: numpy + stdlib only (no scipy — chi^2 verdicts use a hardcoded critical-value table; OLS via numpy.linalg.lstsq; MI via contingency counts). Composes the Phase-1 series builders rather than recomputing them. The thin CLI (`scripts/analysis/process_diagnostics.py`) owns all I/O.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): mi_stability -> information_gain -> partition_stat -> _cell_counts -> _entropy_bits -> _conditional_entropy_bits
- Called from: research.candle_state.m5_incremental:within_coarse_permutation_p, research.conditional_entropy_grid:permutation_pvalue, research.process_diagnostics:direction_conditional_entropy, scripts.research.m5_mtf_information:_pooled, scripts.research.m5_mtf_information:_program_block

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.info_robustness:mi_stability  (src/research/candle_state/info_robustness.py:50-63)
   50| def mi_stability(
   51|     cells_train: Sequence[str], target_train: np.ndarray, valid_train: np.ndarray,
   52|     cells_test: Sequence[str], target_test: np.ndarray, valid_test: np.ndarray,
   53| ) -> dict:
   54|     """IG on train vs test; retention = IG_test / IG_train. PASS iff retention ≥ MI_RETENTION_MIN."""
   55|     ig_train = information_gain(cells_train, target_train, valid_train)
   56|     ig_test = information_gain(cells_test, target_test, valid_test)
   57|     retention = (ig_test / ig_train) if ig_train > 0.0 else 0.0
   58|     return {
   59|         "ig_train": round(ig_train, 6),
   60|         "ig_test": round(ig_test, 6),
   61|         "retention": round(retention, 6),
   62|         "passed": bool(ig_train > 0.0 and retention >= MI_RETENTION_MIN),
   63|     }

### research.candle_state.info_robustness:information_gain  (src/research/candle_state/info_robustness.py:30-37)
   30| def information_gain(cells: Sequence[str], target: np.ndarray, valid: np.ndarray) -> float:
   31|     """IG (bits) of `target` given the partition `cells`, over valid bars only. 0.0 if empty."""
   32|     labels = [c for c, v in zip(cells, valid.tolist()) if v]
   33|     ups = np.asarray([int(t) for t, v in zip(target.tolist(), valid.tolist()) if v], dtype=np.int64)
   34|     if ups.size == 0:
   35|         return 0.0
   36|     ig = partition_stat(labels, ups).information_gain
   37|     return float(ig) if ig == ig else 0.0   # NaN-guard

### research.conditional_entropy_grid:partition_stat  (src/research/conditional_entropy_grid.py:164-182)
  164| def partition_stat(labels: Sequence[str], ups: np.ndarray) -> PartitionStat:
  165|     counts = _cell_counts(labels, ups)
  166|     total_up = int(ups.sum())
  167|     total = int(ups.size)
  168|     total_down = total - total_up
  169|     h_uncond = _entropy_bits([[total_up, total_down]]) if total else float("nan")
  170|     rows = [[up, dn] for (up, dn) in counts.values()]
  171|     h_cond = _entropy_bits(rows) if rows else float("nan")
  172|     ig = (h_uncond - h_cond) if (total and rows) else float("nan")
  173|     cells = [
  174|         CellStat(cell=k, n=up + dn, p_up=round(up / (up + dn), 6) if (up + dn) else 0.0,
  175|                  h_cell=round(_entropy_bits([[up, dn]]), 6))
  176|         for k, (up, dn) in counts.items()
  177|     ]
  178|     return PartitionStat(
  179|         n=total, p_up=round(total_up / total, 6) if total else 0.0,
  180|         h_unconditional=round(h_uncond, 6), h_conditional=round(h_cond, 6),
  181|         information_gain=round(ig, 6), cells=cells,
  182|     )

### research.conditional_entropy_grid:_cell_counts  (src/research/conditional_entropy_grid.py:155-161)
  155| def _cell_counts(labels: Sequence[str], ups: np.ndarray) -> dict[str, tuple[int, int]]:
  156|     """{cell: (n_up, n_down)} — deterministic (insertion via sorted unique labels)."""
  157|     counts: dict[str, list[int]] = {}
  158|     for lab, u in zip(labels, ups.tolist()):
  159|         c = counts.setdefault(lab, [0, 0])
  160|         c[0 if u else 1] += 1
  161|     return {k: (v[0], v[1]) for k, v in sorted(counts.items())}

### research.process_diagnostics:_conditional_entropy_bits  (src/research/process_diagnostics.py:176-191)
  176| def _conditional_entropy_bits(contingency: np.ndarray) -> float:
  177|     """H(Y|X) over a 2x2 (dir_t, dir_{t+1}) count matrix, normalized by log(2) -> [0,1].
  178|     1.0 == Y independent & uniform given X (coin-flip). NaN if empty."""
  179|     total = contingency.sum()
  180|     if total <= 0:
  181|         return float("nan")
  182|     h = 0.0
  183|     for row in contingency:
  184|         rt = row.sum()
  185|         if rt <= 0:
  186|             continue
  187|         for c in row:
  188|             if c > 0:
  189|                 p = c / rt
  190|                 h += (rt / total) * (-p * math.log(p))
  191|     return h / math.log(2)
TRIVIAL (omitted, <= 4 lines): _entropy_bits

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


============================== PACKET B-0144 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0144 (tier B) - root research.candle_state.info_robustness:info_half_life
- Intended behaviour (spec):
  [research.candle_state.info_robustness] (authority: src/research/candle_state/info_robustness.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - info_robustness.py — Stage-1 information-robustness kernels (FROZEN thresholds in pre-reg).
  - A conjunction may show a significant in-sample information gain by luck. Before it earns a Stage-2 economic test it must survive three pre-registered robustness gates (Program 4b/c/d pre-registration):
  - 1. mi_stability — MI/IG retention from train (2024) to test (2025) ≥ 50%. 2. info_half_life — IG must still be ≥ 50% of its horizon-1 value at horizon ≥ 4 bars. 3. cross_market — crypto PASS + FX PASS ⇒ UNIVERSAL; crypto PASS + FX FAIL ⇒ DOMAIN_SPECIFIC; else ⇒ REJECTED.
  - All three reuse the audited information-gain primitive (`conditional_entropy_grid.partition_stat`, which itself reuses the audited entropy primitive). Pure & deterministic: numpy + stdlib.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): info_half_life -> cross_market [i]
- Called from: scripts.research.m5_mtf_information:_pooled, scripts.research.m5_mtf_information:_program_block, scripts.research.m5_mtf_information:main, scripts.research.transition_information:_analyze, scripts.research.transition_information:_pooled

CODE (only these functions are under review; STUBS are context only)
### research.candle_state.info_robustness:info_half_life  (src/research/candle_state/info_robustness.py:66-86)
   66| def info_half_life(ig_by_horizon: dict[int, float], *, min_bars: int = HALF_LIFE_MIN_BARS) -> dict:
   67|     """Decay curve of IG across horizons. half_life = largest horizon h with IG(h) ≥ 0.5·IG(h0)
   68|     where h0 is the smallest horizon. PASS iff half_life ≥ `min_bars` (default = the frozen
   69|     Program-4 M15 threshold; Program 9 passes its wall-clock-matched M5 rescale, 12 bars)."""
   70|     if not ig_by_horizon:
   71|         return {"curve": {}, "half_life_bars": 0, "passed": False}
   72|     horizons = sorted(ig_by_horizon)
   73|     h0 = horizons[0]
   74|     base = ig_by_horizon[h0]
   75|     half = 0
   76|     if base > 0.0:
   77|         for h in horizons:
   78|             if ig_by_horizon[h] >= 0.5 * base:
   79|                 half = h
   80|             else:
   81|                 break
   82|     return {
   83|         "curve": {str(h): round(ig_by_horizon[h], 6) for h in horizons},
   84|         "half_life_bars": half,
   85|         "passed": bool(base > 0.0 and half >= min_bars),
   86|     }

### research.candle_state.info_robustness:cross_market  (src/research/candle_state/info_robustness.py:89-95)
   89| def cross_market(crypto_pass: bool, fx_pass: bool) -> str:
   90|     """Pre-registered cross-market policy → UNIVERSAL | DOMAIN_SPECIFIC | REJECTED."""
   91|     if crypto_pass and fx_pass:
   92|         return "UNIVERSAL"
   93|     if crypto_pass and not fx_pass:
   94|         return "DOMAIN_SPECIFIC"
   95|     return "REJECTED"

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



============================== PACKET B-0341 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0341 (tier B) - root research.secondlow_v1.regime_metrics:regime_metrics_at_purge
- Intended behaviour (spec):
  [research.secondlow_v1.regime_metrics] (authority: src/research/secondlow_v1/regime_metrics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Lightweight volatility regime descriptors at purge time (descriptive only).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): regime_metrics_at_purge -> compute_regime_series -> _parkinson_variance
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.secondlow_v1.regime_metrics:regime_metrics_at_purge  (src/research/secondlow_v1/regime_metrics.py:49-78)
   49| def regime_metrics_at_purge(df: pd.DataFrame, purge_pos: int) -> RegimeMetricRow | None:
   50|     work = compute_regime_series(df)
   51|     atr14 = float(work["atr_14"].iloc[purge_pos])
   52|     atr100 = float(work["atr_100"].iloc[purge_pos])
   53|     atr200 = float(work["atr_200"].iloc[purge_pos])
   54|     pk20 = float(work["parkinson_vol_20"].iloc[purge_pos])
   55|     pk100 = float(work["parkinson_vol_100"].iloc[purge_pos])
   56|     p70 = work["atr_p70_threshold_200"].iloc[purge_pos]
   57|     above_p70 = bool(work["atr_percentile_proxy"].iloc[purge_pos] == 1.0)
   58| 
   59|     if not all(np.isfinite(v) and v > 0 for v in [atr14, atr100, atr200, pk20, pk100]):
   60|         return None
   61| 
   62|     atr_r100 = atr14 / atr100
   63|     atr_r200 = atr14 / atr200
   64|     pk_ratio = pk20 / pk100
   65| 
   66|     return RegimeMetricRow(
   67|         purge_time=work.index[purge_pos],
   68|         atr_14=atr14,
   69|         atr_100=atr100,
   70|         atr_200=atr200,
   71|         atr_ratio_14_over_100=atr_r100,
   72|         atr_ratio_14_over_200=atr_r200,
   73|         parkinson_vol_20=pk20,
   74|         parkinson_vol_100=pk100,
   75|         parkinson_ratio_20_over_100=pk_ratio,
   76|         atr_above_p70_threshold_200=above_p70,
   77|         binary_high_atr_ratio_1_2=atr_r100 > 1.2,
   78|     )

### research.secondlow_v1.regime_metrics:compute_regime_series  (src/research/secondlow_v1/regime_metrics.py:35-46)
   35| def compute_regime_series(df: pd.DataFrame) -> pd.DataFrame:
   36|     out = df.copy()
   37|     out["atr_14"] = compute_true_range_atr(out, period=14)
   38|     out["atr_100"] = compute_true_range_atr(out, period=100)
   39|     out["atr_200"] = compute_true_range_atr(out, period=200)
   40|     pk = _parkinson_variance(out["high"], out["low"])
   41|     out["parkinson_vol_20"] = np.sqrt(pk.rolling(20, min_periods=10).mean())
   42|     out["parkinson_vol_100"] = np.sqrt(pk.rolling(100, min_periods=50).mean())
   43|     rolling200 = out["atr_14"].rolling(200, min_periods=100)
   44|     out["atr_p70_threshold_200"] = rolling200.quantile(0.70)
   45|     out["atr_percentile_proxy"] = (out["atr_14"] >= out["atr_p70_threshold_200"]).astype(float)
   46|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.secondlow_v1.detector:compute_true_range_atr  src/research/secondlow_v1/detector.py:79  `def compute_true_range_atr(df: pd.DataFrame, period: int = ATR_PERIOD) -> pd.Series:`
TRIVIAL (omitted, <= 4 lines): _parkinson_variance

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


============================== PACKET B-0342 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0342 (tier B) - root research.selection_effect:fold_reason
- Intended behaviour (spec):
  [research.selection_effect] (authority: src/research/selection_effect.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - selection_effect.py — Phase S1 pure core: the spine's RETEST selection effect.
  - Measures ΔE = E[net-RR | selected retests] − E[net-RR | rejected retests], decomposed by reject-reason class and **pooled by EFFECT, not raw entries** (weight w_i = min(n_sel, n_rej)) so per-instrument microstructure never mixes (respects F-009). Significance is a **stratified permutation** — labels are shuffled WITHIN each instrument (preserving per-instrument counts), then the effect is pooled — so a result cannot be manufactured by cross-instrument imbalance.
  - Pure & deterministic: numpy + stdlib, seeded permutations, no spine import, no I/O. The driver (scripts/research/phase_s_selection_effect.py) supplies net-RR via the governing forward_walk(intrabar_fixed)+CostModel and owns all backtest/harvest/disk work.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): fold_reason -> delta_e [i] -> _mean -> seed_for [i] -> stratified_permutation_p [i] -> pooled_delta -> sign_consistency [i]
- Called from: scripts.research.phase_s_selection_effect:_class_block, scripts.research.phase_s_selection_effect:_harvest

CODE (only these functions are under review; STUBS are context only)
### research.selection_effect:fold_reason  (src/research/selection_effect.py:22-29)
   22| def fold_reason(reason, reason_classes: dict) -> str:
   23|     """Fold a RETEST_REPLAY.reject_reason into a selection-skill class. accepted → 'ACCEPTED'."""
   24|     if reason is None:
   25|         return "ACCEPTED"
   26|     for cls, tokens in reason_classes.items():
   27|         if reason in tokens:
   28|             return cls
   29|     return "OTHER"

### research.selection_effect:stratified_permutation_p  (src/research/selection_effect.py:63-85)
   63| def stratified_permutation_p(groups: Sequence[tuple], n_permutations: int, seed: int) -> tuple[float, float, int]:
   64|     """One-sided stratified-permutation test of the pooled ΔE (H1: selected > rejected).
   65|     Within each instrument, shuffle the selected/rejected labels (preserve counts), pool, repeat
   66|     (seeded → deterministic). Returns (ΔE_obs, p_value, n_instruments_used)."""
   67|     used = [(np.asarray(sel, float), np.asarray(rej, float))
   68|             for sel, rej in groups if len(sel) > 0 and len(rej) > 0]
   69|     if not used:
   70|         return float("nan"), 1.0, 0
   71|     obs, _ = pooled_delta([(s, r) for s, r in used])
   72|     pools = [np.concatenate([s, r]) for s, r in used]
   73|     nsel = [len(s) for s, _ in used]
   74|     weights = [float(min(len(s), len(r))) for s, r in used]
   75|     W = sum(weights)
   76|     rng = np.random.default_rng(seed)
   77|     ge = 0
   78|     for _ in range(n_permutations):
   79|         num = 0.0
   80|         for pool, ns, w in zip(pools, nsel, weights):
   81|             perm = rng.permutation(pool)
   82|             num += w * (perm[:ns].mean() - perm[ns:].mean())
   83|         if (num / W) >= obs:
   84|             ge += 1
   85|     return obs, (ge + 1) / (n_permutations + 1), len(used)

### research.selection_effect:pooled_delta  (src/research/selection_effect.py:48-60)
   48| def pooled_delta(groups: Sequence[tuple]) -> tuple[float, float]:
   49|     """Pool ΔE_i across instruments, weight w_i = min(n_sel, n_rej). Instruments with either
   50|     side empty are skipped. `groups` = list of (selected_rr, rejected_rr). Returns (ΔE_pooled, ΣW)."""
   51|     num = 0.0
   52|     den = 0.0
   53|     for sel, rej in groups:
   54|         ns, nr = len(sel), len(rej)
   55|         if ns == 0 or nr == 0:
   56|             continue
   57|         w = float(min(ns, nr))
   58|         num += w * (_mean(sel) - _mean(rej))
   59|         den += w
   60|     return (num / den if den > 0 else float("nan")), den
TRIVIAL (omitted, <= 4 lines): delta_e, _mean, seed_for, sign_consistency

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


============================== PACKET B-0343 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0343 (tier B) - root research.shape_statistics:CellStats.to_dict
- Intended behaviour (spec):
  [research.shape_statistics] (authority: src/research/shape_statistics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Historical Statistics layer — Layer 6 of the semantic pipeline (roadmap Phase 5, statistics).
  - "Statistics summarize." For every Market Shape (Layer 5), this module measures how the market historically behaved AFTER bars carrying that shape: forward return and path excursions over explicit horizons, in ATR units.
  - WHY THIS LIVES IN research/ AND NOT features/ The computation is FORWARD-LOOKING BY DESIGN — bar t's statistics read bars t+1..t+h. That is outcome measurement (a label), never a feature. Keeping it out of src/features/ makes the no-lookahead boundary structural: nothing on the feature path can import "just a helper" from here by accident.
  - WHY DIRECTION-AGNOSTIC HORIZON STATS AND NOT forward_walk SL/TP OUTCOMES research.measurement.forward_walk simulates a TRADE and therefore requires a direction and an exit geometry. Shapes are bar-level descriptions with no declared trade direction; assigning one per shape would be policy invention. The profile instead reports, per (shape, horizon): fwd_ret — (close[t+h] − close[t]) / ATR_abs[t] signed drift up_exc — (max(high[t+1..t+h]) − close[t]) / ATR_abs[t] best upside reached down_exc — (close[t] − min(low[t+1..t+h])) / ATR_abs[t] worst downside reached All in ATR units, so cells are com
  - AUTHORITY (E-001 / §6.5 — read before citing numbers from this module) DESCRIPTIVE ONLY, Authority-Ladder Level ≤ 1 (information). No significance testing lives here — qualification is the M4 gate's job, and a well-populated cell is NOT evidence of an edge. Cells below `min_samples` carry insufficient=True and support NO claim of any kind. The optional bootstrap CI (BootstrapSpec) describes SAMPLING UNCERTAINTY on a cell mean; it is still a description — a CI excluding zero is NOT a significance test and NOT an edge claim, and `insufficient` continues to govern whether any claim is licensed.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CellStats.to_dict -> ShapeProfile.to_dict [i] -> ShapeStatisticsBuilder.__init__ [i] -> ShapeStatisticsBuilder.profile [i] -> _cell
- Called from: scripts.research.shape_statistics_survey:main

CODE (only these functions are under review; STUBS are context only)
### research.shape_statistics:CellStats.to_dict  (src/research/shape_statistics.py:99-108)
   99|     def to_dict(self) -> dict:
  100|         return {
  101|             "n": self.n, "insufficient": self.insufficient,
  102|             "fwd_ret_mean": self.fwd_ret_mean, "fwd_ret_median": self.fwd_ret_median,
  103|             "fwd_ret_std": self.fwd_ret_std, "pct_positive": self.pct_positive,
  104|             "up_exc_mean": self.up_exc_mean, "down_exc_mean": self.down_exc_mean,
  105|             "fwd_ret_ci_lo": self.fwd_ret_ci_lo, "fwd_ret_ci_hi": self.fwd_ret_ci_hi,
  106|             "ci_method": self.ci_method, "ci_n_boot": self.ci_n_boot,
  107|             "ci_alpha": self.ci_alpha, "ci_seed": self.ci_seed,
  108|         }

### research.shape_statistics:ShapeProfile.to_dict  (src/research/shape_statistics.py:124-134)
  124|     def to_dict(self) -> dict:
  125|         return {
  126|             "authority": "DESCRIPTIVE_ONLY_LEVEL_1_INFORMATION",
  127|             "bars_raw": self.bars_raw, "bars_usable": self.bars_usable,
  128|             "excluded": self.excluded, "x_marker_bars": self.x_marker_bars,
  129|             "horizons": list(self.horizons), "min_samples": self.min_samples,
  130|             "by_family": {k: {h: c.to_dict() for h, c in v.items()}
  131|                           for k, v in self.by_family.items()},
  132|             "by_name": {k: {h: c.to_dict() for h, c in v.items()}
  133|                         for k, v in self.by_name.items()},
  134|         }

### research.shape_statistics:ShapeStatisticsBuilder.profile  (src/research/shape_statistics.py:178-277)
  178|     def profile(self, raw: pd.DataFrame, *, horizons: Sequence[int],
  179|                 min_samples: int, ci: BootstrapSpec | None = None) -> ShapeProfile:
  180|         """Build the historical profile of one OHLCV corpus.
  181| 
  182|         Args:
  183|             raw: OHLCV frame with a `timestamp` column (the FeaturePipeline input contract).
  184|             horizons: forward horizons in bars — required, positive, strictly increasing.
  185|             min_samples: cell-size floor below which insufficient=True — required, positive.
  186|             ci: optional bootstrap-CI request. ``None`` (default) OMITS CIs by design (an
  187|                 explicit opt-out, not a silent numeric default); pass a fully-specified
  188|                 ``BootstrapSpec`` to attach a reproducible CI on every cell's fwd_ret_mean.
  189|         """
  190|         horizons = tuple(int(h) for h in horizons)
  191|         if not horizons or any(h <= 0 for h in horizons):
  192|             raise ValueError(f"horizons must be non-empty positive ints, got {horizons}")
  193|         if list(horizons) != sorted(set(horizons)):
  194|             raise ValueError(f"horizons must be strictly increasing/unique, got {horizons}")
  195|         if int(min_samples) <= 0:
  196|             raise ValueError(f"min_samples must be positive, got {min_samples}")
  197|         min_samples = int(min_samples)
  198| 
  199|         # ── run the pipeline with a carried raw-position join key ────────────
  200|         from features.feature_pipeline import FeaturePipeline  # deferred: heavy import
  201| 
  202|         work = raw.reset_index(drop=True).copy()
  203|         n_raw = len(work)
  204|         work[_POS_COL] = np.arange(n_raw, dtype=np.int64)
  205|         df, vectors = FeaturePipeline(work).run()
  206|         if _POS_COL not in df.columns:
  207|             raise RuntimeError(
  208|                 f"{_POS_COL} did not survive FeaturePipeline.run() — the raw-position join "
  209|                 "contract broke; refusing to guess row alignment"
  210|             )
  211|         pos = df[_POS_COL].to_numpy(dtype=np.int64)
  212|         if len(pos) != len(vectors):
  213|             raise RuntimeError(
  214|                 f"pipeline frame ({len(pos)}) and vector matrix ({len(vectors)}) disagree"
  215|             )
  216| 
  217|         raw_high = work["high"].to_numpy(dtype=np.float64)
  218|         raw_low = work["low"].to_numpy(dtype=np.float64)
  219|         raw_close = work["close"].to_numpy(dtype=np.float64)
  220|         # ATR in absolute price units at the signal bar (PIT: the bar's own value).
  221|         atr_abs = (df["atr"].to_numpy(dtype=np.float64)
  222|                    * df["close"].to_numpy(dtype=np.float64))
  223| 
  224|         # ── per-bar shape + forward path, explicit exclusions only ───────────
  225|         warmup_dropped = n_raw - len(pos)
  226|         non_positive_atr = 0
  227|         tail_no_horizon: dict[int, int] = {h: 0 for h in horizons}
  228|         x_marker_bars = 0
  229| 
  230|         fam_cells: dict[str, dict[int, list]] = {}
  231|         name_cells: dict[str, dict[int, list]] = {}
  232| 
  233|         for i in range(len(pos)):
  234|             a = atr_abs[i]
  235|             if not (a > 0.0):
  236|                 non_positive_atr += 1
  237|                 continue
  238|             shape = self._clf.classify_vector(vectors[i])
  239|             if shape.x_markers:
  240|                 x_marker_bars += 1
  241|             family = shape.family if shape.family is not None else UNNAMED
  242|             name = shape.name if shape.name is not None else UNNAMED
  243| 
  244|             p = int(pos[i])
  245|             c0 = raw_close[p]
  246|             for h in horizons:
  247|                 if p + h >= n_raw:
  248|                     tail_no_horizon[h] += 1
  249|                     continue
  250|                 fwd = (raw_close[p + h] - c0) / a
  251|                 window_hi = raw_high[p + 1: p + h + 1].max()
  252|                 window_lo = raw_low[p + 1: p + h + 1].min()
  253|                 triple = (fwd, (window_hi - c0) / a, (c0 - window_lo) / a)
  254|                 fam_cells.setdefault(family, {}).setdefault(h, []).append(triple)
  255|                 name_cells.setdefault(name, {}).setdefault(h, []).append(triple)
  256| 
  257|         by_family = {fam: {h: _cell(vals, min_samples, ci=ci, seed_key=f"family|{fam}|{h}")
  258|                            for h, vals in per_h.items()}
  259|                      for fam, per_h in fam_cells.items()}
  260|         by_name = {nm: {h: _cell(vals, min_samples, ci=ci, seed_key=f"name|{nm}|{h}")
  261|                         for h, vals in per_h.items()}
  262|                    for nm, per_h in name_cells.items()}
  263| 
  264|         return ShapeProfile(
  265|             bars_raw=n_raw,
  266|             bars_usable=len(pos) - non_positive_atr,
  267|             excluded={
  268|                 "warmup_dropped": warmup_dropped,
  269|                 "non_positive_atr": non_positive_atr,
  270|                 "tail_no_horizon": tail_no_horizon,
  271|             },
  272|             x_marker_bars=x_marker_bars,
  273|             horizons=horizons,
  274|             min_samples=min_samples,
  275|             by_family=by_family,
  276|             by_name=by_name,
  277|         )

### research.shape_statistics:_cell  (src/research/shape_statistics.py:137-169)
  137| def _cell(values: list[tuple[float, float, float]], min_samples: int,
  138|           *, ci: "BootstrapSpec | None", seed_key: str) -> CellStats:
  139|     """Aggregate (fwd_ret, up_exc, down_exc) triples into one CellStats.
  140| 
  141|     When ``ci`` is given, a percentile bootstrap CI is computed on ``fwd_ret_mean`` using a
  142|     per-cell seed derived from ``ci.seed`` and ``seed_key`` (the cell identity), so every cell
  143|     is independently yet reproducibly seeded. Insufficient cells still get a CI — the CI
  144|     describes uncertainty; ``insufficient`` still governs whether any claim is licensed.
  145|     """
  146|     n = len(values)
  147|     arr = np.asarray(values, dtype=np.float64)
  148|     fwd, up, down = arr[:, 0], arr[:, 1], arr[:, 2]
  149| 
  150|     ci_lo = ci_hi = None
  151|     ci_method = ci_n_boot = ci_alpha = ci_seed = None
  152|     if ci is not None:
  153|         cell_seed = seed_from_key(f"{ci.seed}|{seed_key}")
  154|         ci_lo, ci_hi = bootstrap_ci(fwd, n_boot=ci.n_boot, alpha=ci.alpha, seed=cell_seed)
  155|         ci_method = f"percentile_bootstrap_v{BOOTSTRAP_METHOD_VERSION}"
  156|         ci_n_boot, ci_alpha, ci_seed = ci.n_boot, ci.alpha, cell_seed
  157| 
  158|     return CellStats(
  159|         n=n,
  160|         insufficient=n < min_samples,
  161|         fwd_ret_mean=float(fwd.mean()),
  162|         fwd_ret_median=float(np.median(fwd)),
  163|         fwd_ret_std=float(fwd.std(ddof=1)) if n > 1 else float("nan"),
  164|         pct_positive=float((fwd > 0).mean()),
  165|         up_exc_mean=float(up.mean()),
  166|         down_exc_mean=float(down.mean()),
  167|         fwd_ret_ci_lo=ci_lo, fwd_ret_ci_hi=ci_hi,
  168|         ci_method=ci_method, ci_n_boot=ci_n_boot, ci_alpha=ci_alpha, ci_seed=ci_seed,
  169|     )
STUBS (callees outside this flow - signature + first docstring line only)
- features.market_shape:MarketShapeClassifier.__init__  src/features/market_shape.py:75  `def __init__(self, builder: MarketContextBuilder | None = None,`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- research.measurement.bootstrap:seed_from_key  src/research/measurement/bootstrap.py:30  `def seed_from_key(key: str) -> int:`  - Stable 32-bit seed from a string key. Mirrors qualification._seed_for.
- research.measurement.bootstrap:bootstrap_ci  src/research/measurement/bootstrap.py:35  `def bootstrap_ci(values, *, n_boot: int, alpha: float, seed: int) -> tuple[float, float]:`  - Percentile bootstrap CI for the MEAN of ``values`` at central (1 - alpha) coverage.
TRIVIAL (omitted, <= 4 lines): ShapeStatisticsBuilder.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify_vector[2]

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


============================== PACKET B-0344 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0344 (tier B) - root research.state_entry.evaluate:evaluate
- Intended behaviour (spec):
  [research.state_entry.evaluate] (authority: src/research/state_entry/evaluate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Split, family correction, controls and verdicts (MC-STATEENTRY splits + metrics).
  - Verdict ladder for one PRIMARY-arm cell (entry_kind x direction x geometry x horizon), evaluated in order and short-circuiting at the first failure — the controls are only drawn for cells that already cleared (1)-(3), which is equivalent to the contract's "POSITIVE only if ALL hold" and keeps 100 random draws off cells that cannot pass:
  - INSUFFICIENT train n < 30 (outside the BH family) or holdout n < 30 NEGATIVE train mean_net <= 0 NOT_SIGNIFICANT does not survive BH-FDR (q=0.10) on train HOLDOUT_FAIL holdout mean_net <= 0 FAILS_CONTROL (short cells) holdout mean_net does not beat long_only, or beats random_entry in fewer than 95 of 100 seeded draws POSITIVE every clause holds. Information only (Authority Ladder rung 1).
  [research.state_entry.walk] (authority: src/research/state_entry/walk.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - EntryUnit -> R under the SEM-017 two-target object (MC-STATEENTRY labels + exits).
  - Two exit ARMS, one kernel (``research.oracle.multi_tp_walk``):
  - close_only (PRIMARY) every forward bar is fed with open=high=low=close plus AdverseFill(model_gaps=True). A stop fires only when a bar CLOSES at/through it and fills at that close (losses can exceed -1R); a target fires only on a close at/through it and fills at the level. No intrabar ordering is assumed. sl_first (REFERENCE) real high/low, tie_break="production" (SL-first, F-088).
  - Two GEOMETRY arms: ``structural`` (the engine's own stop arithmetic) and ``fixed_atr`` (the oracle labeler's fixed_atr arm). Both are mirrored, not imported, so this module stays a pure function of its inputs.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate -> split_rows -> close_only_bars -> _cell_key -> summarize -> overlap_count -> long_only_mean -> _walk_synthetic
- Called from: research.state_entry.evaluate:random_entry_beats, research.state_entry.walk:walk_all, scripts.research.state_entry_walk:main

CODE (only these functions are under review; STUBS are context only)
### research.state_entry.evaluate:evaluate  (src/research/state_entry/evaluate.py:155-224)
  155| def evaluate(rows: Sequence[dict], bars: Sequence[Bar], g: Geometry, cost_model) -> dict:
  156|     """All cells, both arms. Tests and verdicts on the PRIMARY arm only."""
  157|     train, hold, manifest = split_rows(rows, len(bars))
  158|     view = close_only_bars(bars)
  159| 
  160|     def group(rs):
  161|         out = defaultdict(lambda: defaultdict(list))
  162|         for r in rs:
  163|             out[r["arm"]][_cell_key(r)].append(r)
  164|         return out
  165| 
  166|     tr, ho = group(train), group(hold)
  167|     keys = sorted(set(tr[PRIMARY_ARM]) | set(ho[PRIMARY_ARM]))
  168| 
  169|     cells = {}
  170|     for k in keys:
  171|         t_rows, h_rows = tr[PRIMARY_ARM].get(k, []), ho[PRIMARY_ARM].get(k, [])
  172|         cells[k] = {
  173|             "train_net": summarize([r["y_net"] for r in t_rows]),
  174|             "train_gross": summarize([r["y_gross"] for r in t_rows]),
  175|             "hold_net": summarize([r["y_net"] for r in h_rows]),
  176|             "hold_gross": summarize([r["y_gross"] for r in h_rows]),
  177|             "train_overlap": overlap_count(t_rows),
  178|             "hold_overlap": overlap_count(h_rows),
  179|             "reference_sl_first": {
  180|                 "train_net_mean": summarize([r["y_net"] for r in tr["sl_first"].get(k, [])])["mean"],
  181|                 "hold_net_mean": summarize([r["y_net"] for r in ho["sl_first"].get(k, [])])["mean"],
  182|             },
  183|         }
  184| 
  185|     family = {k: c["train_net"]["p_one_sided"] for k, c in cells.items()
  186|               if c["train_net"]["n"] >= N_MIN}
  187|     survive = benjamini_hochberg(family, q=BH_Q)
  188| 
  189|     for k, c in cells.items():
  190|         tn, hn = c["train_net"], c["hold_net"]
  191|         c["in_family"] = k in family
  192|         c["bh_survives"] = bool(survive.get(k, False))
  193|         if tn["n"] < N_MIN:
  194|             c["verdict"] = INSUFFICIENT
  195|         elif tn["mean"] <= 0:
  196|             c["verdict"] = NEGATIVE
  197|         elif not c["bh_survives"]:
  198|             c["verdict"] = NOT_SIGNIFICANT
  199|         elif hn["n"] < N_MIN:
  200|             c["verdict"] = INSUFFICIENT
  201|         elif hn["mean"] <= 0:
  202|             c["verdict"] = HOLDOUT_FAIL
  203|         else:
  204|             h_rows = ho[PRIMARY_ARM][k]
  205|             # Forcing a LONG unit long reproduces it, so long_only judges SHORT cells only;
  206|             # a long cell's passive-drift control is the random LONG draw below (contract (4)).
  207|             lo = long_only_mean(h_rows, view, g, cost_model) if k[1] == "short" else None
  208|             beats, _ = random_entry_beats(h_rows, hn["mean"], bars, view,
  209|                                           manifest["holdout_start_row"], g, cost_model)
  210|             c["control_long_only_hold_mean"] = lo
  211|             c["control_random_beats_of_100"] = beats
  212|             ok = (lo is None or hn["mean"] > lo) and beats >= RANDOM_BEAT_MIN
  213|             c["verdict"] = POSITIVE if ok else FAILS_CONTROL
  214| 
  215|     tally = defaultdict(int)
  216|     for c in cells.values():
  217|         tally[c["verdict"]] += 1
  218|     return {
  219|         "split_manifest": manifest,
  220|         "family_size": len(family),
  221|         "bh_q": BH_Q,
  222|         "verdict_counts": dict(tally),
  223|         "cells": {"|".join(map(str, k)): v for k, v in cells.items()},
  224|     }

### research.state_entry.evaluate:split_rows  (src/research/state_entry/evaluate.py:51-59)
   51| def split_rows(rows: Sequence[dict], n_bars: int) -> tuple[list, list, dict]:
   52|     """Chronological cut at 70% of corpus rows with a 96-bar embargo and per-horizon purge."""
   53|     cut = int(math.floor(TRAIN_FRACTION * n_bars))
   54|     hold_start = cut + EMBARGO_BARS
   55|     train = [r for r in rows if r["entry_row"] + r["horizon"] < cut]
   56|     hold = [r for r in rows if r["entry_row"] >= hold_start]
   57|     manifest = {"n_bars": n_bars, "cut_row": cut, "holdout_start_row": hold_start,
   58|                 "embargo_bars": EMBARGO_BARS, "train_fraction": TRAIN_FRACTION}
   59|     return train, hold, manifest

### research.state_entry.evaluate:summarize  (src/research/state_entry/evaluate.py:62-79)
   62| def summarize(ys: Sequence[float]) -> dict:
   63|     n = len(ys)
   64|     if n == 0:
   65|         return {"n": 0, "mean": None, "sd": None, "ci95": None, "p_one_sided": None, "pf": None}
   66|     mean = sum(ys) / n
   67|     sd = math.sqrt(sum((y - mean) ** 2 for y in ys) / (n - 1)) if n > 1 else 0.0
   68|     se = sd / math.sqrt(n) if n > 1 else float("inf")
   69|     if se == 0.0:
   70|         p = 0.0 if mean > 0 else 1.0
   71|     elif math.isinf(se):
   72|         p = None
   73|     else:
   74|         p = 0.5 * math.erfc((mean / se) / math.sqrt(2.0))   # P(Z > t), one-sided mean > 0
   75|     pos = sum(y for y in ys if y > 0)
   76|     neg = -sum(y for y in ys if y < 0)
   77|     return {"n": n, "mean": mean, "sd": sd,
   78|             "ci95": None if math.isinf(se) else [mean - 1.96 * se, mean + 1.96 * se],
   79|             "p_one_sided": p, "pf": (pos / neg) if neg > 0 else None}

### research.state_entry.evaluate:overlap_count  (src/research/state_entry/evaluate.py:82-90)
   82| def overlap_count(rows: Sequence[dict]) -> int:
   83|     """Units entered while an earlier unit of the same cell was still open."""
   84|     busy_until = -1
   85|     n = 0
   86|     for r in sorted(rows, key=lambda r: r["entry_row"]):
   87|         if r["entry_row"] <= busy_until:
   88|             n += 1
   89|         busy_until = max(busy_until, r["entry_row"] + r["duration"])
   90|     return n

### research.state_entry.evaluate:long_only_mean  (src/research/state_entry/evaluate.py:113-120)
  113| def long_only_mean(hold_rows: Sequence[dict], bars_view, g: Geometry, cost_model) -> float | None:
  114|     ys = []
  115|     for r in hold_rows:
  116|         y = _walk_synthetic(bars_view, r["entry_row"], "long", abs(r["entry"] - r["sl"]),
  117|                             g, r["horizon"], cost_model)
  118|         if y is not None:
  119|             ys.append(y)
  120|     return sum(ys) / len(ys) if ys else None

### research.state_entry.evaluate:_walk_synthetic  (src/research/state_entry/evaluate.py:97-110)
   97| def _walk_synthetic(bars_view: Sequence[Bar], row: int, direction: str, risk: float,
   98|                     g: Geometry, horizon: int, cost_model):
   99|     """A control trade: same stop distance and R multiples, any bar, any direction."""
  100|     entry = bars_view[row].close
  101|     sign = 1.0 if direction == "long" else -1.0
  102|     lv = Levels(entry, entry - sign * risk, entry + sign * g.tp1_mult * risk,
  103|                 entry + sign * g.tp2_mult * risk, 0.0)
  104|     unit = EntryUnit(entry_kind="CONTROL", direction=direction, entry_row=row, entry_price=entry,
  105|                      setup_sweep_row=row, sweep_row=row, displacement_row=None, engine_atr=None)
  106|     o = walk_unit(unit, lv, bars_view, arm=ARM_CLOSE_ONLY, horizon=horizon,
  107|                   partial_fraction=g.partial_fraction)
  108|     if o is None:
  109|         return None
  110|     return o.rr_gross - cost_model.cost_r(entry, risk, exit_kind=o.exit_kind, direction=direction)
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.context_attribution:benjamini_hochberg  src/research/evidence/context_attribution.py:487  `def benjamini_hochberg(pvals: dict, q: float = BH_Q) -> dict:`  - BH-FDR survival flags over the pre-registered family of tests.
- research.state_entry.evaluate:random_entry_beats  src/research/state_entry/evaluate.py:123  `def random_entry_beats(hold_rows: Sequence[dict], cell_mean: float, bars, bars_view,`  - Seeds (of 100) whose matched random draw the cell beats. Matched on direction,
- research.state_entry.walk:walk_unit  src/research/state_entry/walk.py:117  `def walk_unit(unit: EntryUnit, levels: Levels, bars: Sequence[Bar], *, arm: str,`  - One multi_tp_walk over the ``horizon`` bars strictly after the entry bar.
TRIVIAL (omitted, <= 4 lines): close_only_bars, _cell_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3], research.state_entry.extract.Bar, research.state_entry.extract.EntryUnit, research.state_entry.walk.Levels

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


============================== PACKET B-0345 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0345 (tier B) - root research.state_entry.extract:bars_from_candles
- Intended behaviour (spec):
  [research.state_entry.extract] (authority: src/research/state_entry/extract.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Engine events -> hypothetical entry units (MC-STATEENTRY population).
  - A SETUP starts at an engine ``SWEEP`` event — its direction is the setup direction (``crt_engine_v2.try_range_to_sweep`` sets ``state.direction = sweep.direction``) — and ends at the next ``SWEEP`` event. Every later event of the setup inherits that direction, the sweep candle and (once seen) the displacement candle.
  - Events are joined to corpus bars by TIMESTAMP. The engine's ``candle_index`` is its own counter and does not equal the corpus row, so joining by index would silently shift every entry.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): bars_from_candles -> load_events [i] -> extract_units [i] -> ts_key -> _direction
- Called from: scripts.research.state_entry_walk:main

CODE (only these functions are under review; STUBS are context only)
### research.state_entry.extract:bars_from_candles  (src/research/state_entry/extract.py:98-104)
   98| def bars_from_candles(candles: Iterable) -> list[Bar]:
   99|     """Corpus candles -> Bars re-indexed by ROW (ignores any engine-stamped index)."""
  100|     return [
  101|         Bar(timestamp=c.timestamp, open=float(c.open), high=float(c.high),
  102|             low=float(c.low), close=float(c.close), index=i)
  103|         for i, c in enumerate(candles)
  104|     ]

### research.state_entry.extract:extract_units  (src/research/state_entry/extract.py:131-224)
  131| def extract_units(events: Sequence[dict], bars: Sequence[Bar]) -> tuple[list[EntryUnit], dict]:
  132|     """Walk the engine's event stream in order and emit one unit per (setup, kind).
  133| 
  134|     Returns (units, counts). ``counts`` records every drop by reason so the funnel is
  135|     auditable (an event that cannot be placed is counted, never silently skipped).
  136|     """
  137|     row_by_ts = {ts_key(b.timestamp): b.index for b in bars}
  138|     units: list[EntryUnit] = []
  139|     counts: dict[str, int] = {}
  140| 
  141|     def bump(k: str) -> None:
  142|         counts[k] = counts.get(k, 0) + 1
  143| 
  144|     setup: Optional[_Setup] = None
  145| 
  146|     def emit(kind: str, row: int, ev: dict, *, price: Optional[float] = None,
  147|              levels: Optional[tuple[float, float, float]] = None) -> None:
  148|         if kind in setup.seen:
  149|             bump(f"duplicate_{kind}")
  150|             return
  151|         setup.seen.add(kind)
  152|         meta = ev.get("metadata") or {}
  153|         atr = meta.get("atr")
  154|         units.append(EntryUnit(
  155|             entry_kind=kind,
  156|             direction=setup.direction,
  157|             entry_row=row,
  158|             entry_price=float(bars[row].close if price is None else price),
  159|             setup_sweep_row=setup.sweep_row,
  160|             sweep_row=setup.sweep_row,
  161|             displacement_row=setup.displacement_row,
  162|             engine_atr=float(atr) if isinstance(atr, (int, float)) and atr > 0 else None,
  163|             engine_levels=levels,
  164|             event_ts=str(ev.get("timestamp", "")),
  165|         ))
  166|         bump(f"unit_{kind}")
  167| 
  168|     for ev in events:
  169|         name = ev.get("event")
  170|         row = row_by_ts.get(ts_key(ev.get("timestamp", "")))
  171|         if name is None:
  172|             continue
  173|         if "SWEEP" in name and name != "SWEEP_EXPIRED" and ev.get("direction") is not None:
  174|             # SWEEP / SHADOW_SWEEP: a new setup begins, carrying the sweep direction.
  175|             d = _direction(ev.get("direction"))
  176|             if d is None or row is None:
  177|                 bump("setup_unplaceable")
  178|                 setup = None
  179|                 continue
  180|             setup = _Setup(direction=d, sweep_row=row)
  181|             continue
  182|         if name == "STATE_TRANSITION":
  183|             kind = _TRANSITION_KIND.get(ev.get("state_to") or "")
  184|             if kind is None:
  185|                 continue
  186|             if setup is None:
  187|                 bump("no_setup_direction")
  188|                 continue
  189|             if row is None:
  190|                 bump("event_bar_not_in_corpus")
  191|                 continue
  192|             if kind == ENTER_DISPLACEMENT:
  193|                 # Later stops anchor on the MOST RECENT displacement candle, as the engine's
  194|                 # state.displacement_candle does. A repeat inside one setup is counted.
  195|                 if setup.displacement_row is not None:
  196|                     bump("redisplacement_in_setup")
  197|                 setup.displacement_row = row
  198|             emit(kind, row, ev)
  199|             continue
  200|         if name == "TRADE_OPENED":
  201|             if setup is None or row is None:
  202|                 bump("trade_unplaceable")
  203|                 continue
  204|             d = _direction(ev.get("direction"))
  205|             if d is not None and d != setup.direction:
  206|                 # Never re-label: a trade whose direction disagrees with its setup is counted.
  207|                 bump("trade_direction_mismatch")
  208|                 continue
  209|             meta = ev.get("metadata") or {}
  210|             try:
  211|                 levels = (float(meta["sl"]), float(meta["tp1"]), float(meta["tp2"]))
  212|             except (KeyError, TypeError, ValueError):
  213|                 bump("trade_missing_levels")
  214|                 continue
  215|             emit(EXECUTION_LEGACY, row, ev, price=float(ev["price"]), levels=levels)
  216|             # Same engine SL level; walk.py re-anchors TP1/TP2 off the approval-bar close.
  217|             emit(EXECUTION_AT_APPROVAL, row, ev, levels=levels)
  218|             continue
  219|         if name in REJECTION_EVENTS:
  220|             if setup is None or row is None:
  221|                 bump("rejection_unplaceable")
  222|                 continue
  223|             emit(REJECTED_AT_CONFIRMATION, row, ev)
  224|     return units, counts

### research.state_entry.extract:ts_key  (src/research/state_entry/extract.py:89-95)
   89| def ts_key(ts) -> str:
   90|     """Timestamp -> join key. Accepts datetime or the events.jsonl ISO string."""
   91|     if isinstance(ts, str):
   92|         return ts[:19].replace(" ", "T")
   93|     if getattr(ts, "tzinfo", None) is not None:
   94|         ts = ts.replace(tzinfo=None)
   95|     return ts.strftime(_TS_FMT)

### research.state_entry.extract:_direction  (src/research/state_entry/extract.py:120-128)
  120| def _direction(raw) -> Optional[str]:
  121|     if raw is None:
  122|         return None
  123|     s = str(raw).upper()
  124|     if s.endswith("LONG"):
  125|         return "long"
  126|     if s.endswith("SHORT"):
  127|         return "short"
  128|     return None
TRIVIAL (omitted, <= 4 lines): load_events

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


============================== PACKET B-0346 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0346 (tier B) - root research.state_entry.walk:Levels.risk
- Intended behaviour (spec):
  [research.state_entry.walk] (authority: src/research/state_entry/walk.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - EntryUnit -> R under the SEM-017 two-target object (MC-STATEENTRY labels + exits).
  - Two exit ARMS, one kernel (``research.oracle.multi_tp_walk``):
  - close_only (PRIMARY) every forward bar is fed with open=high=low=close plus AdverseFill(model_gaps=True). A stop fires only when a bar CLOSES at/through it and fills at that close (losses can exceed -1R); a target fires only on a close at/through it and fills at the level. No intrabar ordering is assumed. sl_first (REFERENCE) real high/low, tie_break="production" (SL-first, F-088).
  - Two GEOMETRY arms: ``structural`` (the engine's own stop arithmetic) and ``fixed_atr`` (the oracle labeler's fixed_atr arm). Both are mirrored, not imported, so this module stays a pure function of its inputs.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Levels.risk -> walk_all [i] -> unit_levels
- Called from: scripts.research.state_entry_walk:main

CODE (only these functions are under review; STUBS are context only)
### research.state_entry.walk:walk_all  (src/research/state_entry/walk.py:139-185)
  139| def walk_all(units: Sequence[EntryUnit], bars: Sequence[Bar], g: Geometry, cost_model, *,
  140|              horizons: Sequence[int] = HORIZONS, arms: Sequence[str] = ARMS,
  141|              geometries: Sequence[str] = GEOMETRIES) -> tuple[list[dict], dict]:
  142|     """Every unit x geometry x horizon x arm -> one row. Returns (rows, drop counts)."""
  143|     views = {ARM_CLOSE_ONLY: close_only_bars(bars), ARM_SL_FIRST: list(bars)}
  144|     rows: list[dict] = []
  145|     drops: dict[str, int] = {}
  146|     for u in units:
  147|         for geom in geometries:
  148|             lv = unit_levels(u, bars, geom, g)
  149|             if lv is None:
  150|                 drops[f"inverted_or_no_atr_{geom}"] = drops.get(f"inverted_or_no_atr_{geom}", 0) + 1
  151|                 continue
  152|             for arm in arms:
  153|                 for h in horizons:
  154|                     o = walk_unit(u, lv, views[arm], arm=arm, horizon=h,
  155|                                   partial_fraction=g.partial_fraction)
  156|                     if o is None:
  157|                         k = f"insufficient_forward_h{h}"
  158|                         drops[k] = drops.get(k, 0) + 1
  159|                         continue
  160|                     cost_r = cost_model.cost_r(lv.entry, lv.risk, exit_kind=o.exit_kind,
  161|                                                direction=u.direction)
  162|                     rows.append({
  163|                         "entry_kind": u.entry_kind,
  164|                         "direction": u.direction,
  165|                         "geometry": geom,
  166|                         "arm": arm,
  167|                         "horizon": h,
  168|                         "entry_row": u.entry_row,
  169|                         "entry_ts": u.event_ts,
  170|                         "setup_sweep_row": u.setup_sweep_row,
  171|                         "hour": bars[u.entry_row].timestamp.hour,
  172|                         "entry": lv.entry,
  173|                         "sl": lv.sl,
  174|                         "tp1": lv.tp1,
  175|                         "tp2": lv.tp2,
  176|                         "atr_abs": lv.atr_abs,
  177|                         "sl_atr": lv.risk / lv.atr_abs,
  178|                         "outcome": o.outcome,
  179|                         "exit_kind": o.exit_kind,
  180|                         "duration": o.duration_candles,
  181|                         "y_gross": o.rr_gross,
  182|                         "cost_r": cost_r,
  183|                         "y_net": o.rr_gross - cost_r,
  184|                     })
  185|     return rows, drops

### research.state_entry.walk:unit_levels  (src/research/state_entry/walk.py:85-114)
   85| def unit_levels(unit: EntryUnit, bars: Sequence[Bar], geom: str, g: Geometry) -> Optional[Levels]:
   86|     """Entry/SL/TP1/TP2 for one unit under one geometry, or None when the engine's
   87|     inverted-SL guard would refuse it (or ATR cannot be computed)."""
   88|     is_long = unit.direction == "long"
   89|     sign = 1.0 if is_long else -1.0
   90|     entry = unit.entry_price
   91|     atr_abs = unit.engine_atr if unit.engine_atr else atr_at(bars, unit.entry_row)
   92|     if not atr_abs > 0:
   93|         return None
   94| 
   95|     if unit.entry_kind == EXECUTION_LEGACY and geom == GEOM_STRUCTURAL:
   96|         # The engine's own levels, untouched: the parity object (F-088 / F-110).
   97|         sl, tp1, tp2 = unit.engine_levels
   98|         return Levels(entry, sl, tp1, tp2, atr_abs)
   99| 
  100|     if geom == GEOM_FIXED_ATR:
  101|         sl = entry - sign * g.fixed_sl_atr_mult * atr_abs
  102|     elif unit.entry_kind == EXECUTION_AT_APPROVAL:
  103|         sl = unit.engine_levels[0]        # the engine's stop level; only the fill moves
  104|     elif unit.entry_kind == ENTER_SWEEP or unit.displacement_row is None:
  105|         sc = bars[unit.sweep_row]         # sl_anchor="sweep_extreme" arithmetic
  106|         sl = (sc.low - g.sl_atr_buffer * atr_abs) if is_long else (sc.high + g.sl_atr_buffer * atr_abs)
  107|     else:
  108|         dc = bars[unit.displacement_row]  # sl_anchor="displacement" arithmetic (active)
  109|         sl = (dc.low - g.sl_atr_buffer * atr_abs) if is_long else (dc.high + g.sl_atr_buffer * atr_abs)
  110| 
  111|     if (is_long and sl >= entry) or ((not is_long) and sl <= entry):
  112|         return None
  113|     risk = abs(entry - sl)
  114|     return Levels(entry, sl, entry + sign * g.tp1_mult * risk, entry + sign * g.tp2_mult * risk, atr_abs)
STUBS (callees outside this flow - signature + first docstring line only)
- research.state_entry.walk:close_only_bars  src/research/state_entry/walk.py:74  `def close_only_bars(bars: Sequence[Bar]) -> list[Bar]:`  - The PRIMARY arm's view of the corpus: every bar collapsed to its close.
- research.state_entry.walk:walk_unit  src/research/state_entry/walk.py:117  `def walk_unit(unit: EntryUnit, levels: Levels, bars: Sequence[Bar], *, arm: str,`  - One multi_tp_walk over the ``horizon`` bars strictly after the entry bar.
- research.state_entry.walk:atr_at  src/research/state_entry/walk.py:80  `def atr_at(bars: Sequence[Bar], row: int) -> float:`  - Price-unit ATR at ``row`` from bars <= row only (causal).
TRIVIAL (omitted, <= 4 lines): Levels.risk

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3]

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


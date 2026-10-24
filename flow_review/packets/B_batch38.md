
============================== PACKET B-0334 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0334 (tier B) - root research.registry:register_hypothesis
- Intended behaviour (spec):
  [research.registry] (authority: src/research/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - registry.py — hypothesis plugin registry (mirrors src/agent/tool_registry.py).
  - A new market-behavior hypothesis (or control) becomes available by registering one instance — no core edits, no control-flow branch on what *kind* of behavior it is. The registry stores instances (not classes) so parametrized variants — e.g. random_baseline uniform 50/50 vs biased 70/30 — coexist under distinct names.
  - The registry is intentionally behavior-blind: it never inspects `.family`. Anything that implements the Hypothesis protocol (name, family, economic_rationale, detect()) is treated identically.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): register_hypothesis -> all_hypotheses [i]
- Called from: scripts.research.qualify_interpreter:main, scripts.research.run_h_g001_001_sweep_veto:_register

CODE (only these functions are under review; STUBS are context only)
### research.registry:register_hypothesis  (src/research/registry.py:22-47)
   22| def register_hypothesis(obj: Hypothesis | type | None = None) -> Callable | Hypothesis:
   23|     """Register a hypothesis instance, or act as a zero-arg class decorator.
   24| 
   25|     Usage:
   26|         register_hypothesis(RandomBaseline(name="random_uniform", long_prob=0.5))
   27| 
   28|         @register_hypothesis            # class with a no-arg constructor
   29|         class ExpansionBreakout: ...
   30|     """
   31|     if obj is None:
   32|         return register_hypothesis
   33| 
   34|     instance = obj() if isinstance(obj, type) else obj
   35| 
   36|     if not isinstance(instance, Hypothesis):
   37|         raise TypeError(
   38|             f"register_hypothesis: {instance!r} does not implement the Hypothesis "
   39|             "protocol (needs name, family, economic_rationale, detect())"
   40|         )
   41| 
   42|     name = instance.name
   43|     existing = HYPOTHESIS_REGISTRY.get(name)
   44|     if existing is not None and existing is not instance:
   45|         raise ValueError(f"register_hypothesis: duplicate hypothesis name '{name}'")
   46|     HYPOTHESIS_REGISTRY[name] = instance
   47|     return obj if isinstance(obj, type) else instance
TRIVIAL (omitted, <= 4 lines): all_hypotheses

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


============================== PACKET B-0335 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0335 (tier B) - root research.resample:write_csv
- Intended behaviour (spec):
  [research.resample] (authority: src/research/resample.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - resample.py — deterministic calendar OHLCV resampler (Program 3 harness; Program 9 adds the minute-grid "M15" rule so an M5 base can build the M5->{M15,H1,H4} ladder).
  - Behaviour-agnostic, measure-only. Takes a chronologically-ordered list of M15 `Candle`s and aggregates them into higher-timeframe candles by CALENDAR boundary (floor-to-hour for H1, floor-to-4h-aligned-to-00:00 for H4). The output candles are re-read by the SAME `CandleLoader` the rest of the research harness uses, so the audited measurement spine (`forward_walk` intrabar_fixed + `CostModel` + the M4 gate) consumes resampled files with zero changes.
  - WHY A SEPARATE FILE (additive, isolated): Program 3 is a NEW horizon ontology, not a Program-1 parameter pass. It must not touch `runner.py` / `forward_walk.py` / `qualification.py` or any live-spine module. This resampler only produces input data.
  - THE LOAD-BEARING INVARIANT — CAUSALITY (no exceptions) ------------------------------------------------------ A bucket is emitted ONLY when the first child of the NEXT bucket arrives. The current (in-progress) bucket is never finalized from inside itself, and the TRAILING partial bucket is dropped UNCONDITIONALLY (it is never flushed because no later candle triggers it). This is conservative on purpose — it is impossible to leak a not-yet-closed bar's information into a higher-timeframe candle, and it makes the resampler associative (see below). At most one trailing bucket per file is dropped,
  - NEVER FABRICATE CANDLES. Only the M15 children that actually exist in a bucket are aggregated (intra-hour gaps -> fewer children, still a valid bucket). A weekend/holiday gap simply yields no bucket for the empty spans: Friday's bucket flushes when the next (Monday) candle arrives, and no synthetic bars are emitted between them.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_csv -> _fmt
- Called from: scripts.research.build_resampled_data:main, scripts.research.timeframe_ladder:main
KNOWN (already recorded - do NOT re-report these):
- F-027: Coarser timeframes (H1/H4) do NOT rescue the directional edge — the M15 null replicates
- F-040: The volatility-EXPANSION / compression→expansion TRANSITION channel (F-030's untested successor) is INFORMATIVE but NOT economically consuma

CODE (only these functions are under review; STUBS are context only)
### research.resample:write_csv  (src/research/resample.py:178-192)
  178| def write_csv(candles: list[Candle], path: str | Path) -> None:
  179|     """Write resampled candles to `path` in the canonical OHLCV schema (no wall-clock).
  180| 
  181|     Uses `\\n` line terminator and the canonical timestamp format so the bytes are a
  182|     pure function of the input candles (byte-comparable across runs)."""
  183|     path = Path(path)
  184|     path.parent.mkdir(parents=True, exist_ok=True)
  185|     with open(path, "w", newline="", encoding="utf-8") as f:
  186|         w = csv.writer(f, lineterminator="\n")
  187|         w.writerow(CSV_HEADER.split(","))
  188|         for c in candles:
  189|             w.writerow([
  190|                 c.timestamp.strftime(_TS_FORMAT),
  191|                 _fmt(c.open), _fmt(c.high), _fmt(c.low), _fmt(c.close), _fmt(c.volume),
  192|             ])

### research.resample:_fmt  (src/research/resample.py:169-175)
  169| def _fmt(x: float) -> str:
  170|     """Shortest round-trip float string (deterministic; never loses precision).
  171| 
  172|     `repr(float)` is the shortest string that round-trips to the same double — unlike
  173|     `%g` (6 sig-figs) it never silently truncates a large/precise value.
  174|     """
  175|     return repr(float(x))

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


============================== PACKET B-0336 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0336 (tier B) - root research.runner:HypothesisRunner.run
- Intended behaviour (spec):
  [research.runner] (authority: src/research/runner.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - runner.py — HypothesisRunner: stream CSVs → detect → forward_walk → EdgeReport.
  - The M3 deliverable. Its single most important property is **determinism**: the same candles + the same config + the same hypothesis source ⇒ byte-identical `edge_report`. That matters more than profit factor — reproducible evidence is the foundation the qualification gate (M4) and the ledger (M5) stand on.
  - Determinism is achieved by: * loading candles deterministically via the existing `CandleLoader`, * iterating instruments in sorted order, * controls/hypotheses being pure + seeded, * the serialized `edge_report` carrying NO wall-clock (run_id / timestamp / git live only in the separate `run_manifest`), * numeric fields pre-rounded in `EdgeAggregator`.
  - Provenance: `config_sha256` and `hypothesis_sha256` ARE deterministic, so they live in `edge_report` itself — making M5 ledger integrity trivial.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HypothesisRunner.run -> _hypothesis_sha256
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.runner:HypothesisRunner.run  (src/research/runner.py:245-264)
  245|     def run(self, hypothesis: str, csv_map: dict[str, str]) -> RunResult:
  246|         hyp = get_hypothesis(hypothesis)
  247|         per: dict[str, EdgeReport] = {}
  248|         pooled_outcomes: list[Outcome] = []
  249| 
  250|         for instrument in sorted(csv_map):               # sorted ⇒ deterministic
  251|             rep, outs = self.run_instrument(hyp, csv_map[instrument], instrument)
  252|             per[instrument] = rep
  253|             pooled_outcomes.extend(outs)
  254| 
  255|         pooled = self.agg.aggregate(hyp.name, sorted(csv_map), pooled_outcomes, cost_model=self.cost_model)
  256|         # `pooled.round_trip_bps` (not `self.config.round_trip_bps`): for the flat model these
  257|         # are numerically identical (EdgeAggregator sets it directly from `cost_model
  258|         # .round_trip_bps`, which IS `config.round_trip_bps`) — byte-identical, verified. For a
  259|         # component model there IS no single declared bps value; `pooled.round_trip_bps` is the
  260|         # REALIZED mean effective bps EdgeAggregator already computes over this book, which is
  261|         # the honest number to report, not a copy of an unrelated flat-model config default.
  262|         return RunResult(hyp.name, per, pooled, self.config.sha256(), _hypothesis_sha256(hyp),
  263|                          self.config.exit_model, pooled.round_trip_bps,
  264|                          self.cost_model_provenance)

### research.runner:_hypothesis_sha256  (src/research/runner.py:122-128)
  122| def _hypothesis_sha256(hyp) -> str:
  123|     """Hash the hypothesis's class source so a code change invalidates old reports."""
  124|     try:
  125|         src = inspect.getsource(type(hyp))
  126|     except (OSError, TypeError):
  127|         src = repr(type(hyp))
  128|     return hashlib.sha256(src.encode("utf-8")).hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- research.registry:get_hypothesis  src/research/registry.py:50  `def get_hypothesis(name: str) -> Hypothesis:`
- research.runner:HypothesisRunner.run_instrument  src/research/runner.py:180  `def run_instrument(self, hyp, csv_path: str, instrument: str) -> tuple[EdgeReport, list[Outcome]]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.sha256[2]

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


============================== PACKET B-0338 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0338 (tier B) - root research.secondlow_v1.depth_metrics:depth_metrics_at_purge
- Intended behaviour (spec):
  [research.secondlow_v1.depth_metrics] (authority: src/research/secondlow_v1/depth_metrics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Alternative purge-depth metrics (descriptive / pre-reg only — not production defaults).
  [research.secondlow_v1.detector] (authority: src/research/secondlow_v1/detector.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SECONDLOW-v1 purge detector (trading-day second_low_20d ladder).
  - Canonical ladder uses trading days with at least one M15 bar. Calendar-day resample returns zero events on the MT5 corpus; see tests/research/test_secondlow_v1_detector_regression.py.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): depth_metrics_at_purge -> compute_true_range_atr -> compute_trading_day_second_low -> daily_low -> compute_lowest_low_20d -> compute_rolling_min_zscore
- Called from: research.secondlow_v1.detector:detect_independent_events, research.secondlow_v1.regime_metrics:compute_regime_series

CODE (only these functions are under review; STUBS are context only)
### research.secondlow_v1.depth_metrics:depth_metrics_at_purge  (src/research/secondlow_v1/depth_metrics.py:46-82)
   46| def depth_metrics_at_purge(df: pd.DataFrame, purge_pos: int) -> DepthMetricRow | None:
   47|     work = df.copy()
   48|     work["atr_14"] = compute_true_range_atr(work, period=14)
   49|     work["atr_100"] = compute_true_range_atr(work, period=100)
   50|     work["second_low_20d"] = compute_trading_day_second_low(work)
   51|     work["lowest_low_20d"] = compute_lowest_low_20d(work)
   52|     work["rolling_min_z"] = compute_rolling_min_zscore(work)
   53| 
   54|     t = work.index[purge_pos]
   55|     atr = float(work["atr_14"].iloc[purge_pos])
   56|     atr100 = float(work["atr_100"].iloc[purge_pos])
   57|     low = float(work["low"].iloc[purge_pos])
   58|     sl = work["second_low_20d"].iloc[purge_pos]
   59|     ll = work["lowest_low_20d"].iloc[purge_pos]
   60|     z = work["rolling_min_z"].iloc[purge_pos]
   61| 
   62|     if not np.isfinite(atr) or atr <= 0 or pd.isna(sl) or pd.isna(ll):
   63|         return None
   64| 
   65|     baseline = float((sl - low) / atr)
   66|     lowest_low = float((ll - low) / atr)
   67|     regime_factor = atr / atr100 if np.isfinite(atr100) and atr100 > 0 else np.nan
   68|     regime_norm = baseline / regime_factor if np.isfinite(regime_factor) and regime_factor > 0 else np.nan
   69|     zscore = float(z) if np.isfinite(z) else None
   70| 
   71|     return DepthMetricRow(
   72|         purge_time=t,
   73|         purge_low=low,
   74|         atr_14=atr,
   75|         atr_100=atr100,
   76|         second_low_20d=float(sl),
   77|         lowest_low_20d=float(ll),
   78|         baseline_depth_atr=baseline,
   79|         lowest_low_depth_atr=lowest_low,
   80|         regime_normalized_depth_atr=regime_norm,
   81|         rolling_min_zscore=zscore,
   82|     )

### research.secondlow_v1.detector:compute_true_range_atr  (src/research/secondlow_v1/detector.py:79-86)
   79| def compute_true_range_atr(df: pd.DataFrame, period: int = ATR_PERIOD) -> pd.Series:
   80|     high, low, close = df["high"], df["low"], df["close"]
   81|     prev_close = close.shift(1)
   82|     tr = pd.concat(
   83|         [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
   84|         axis=1,
   85|     ).max(axis=1)
   86|     return tr.rolling(period, min_periods=max(1, period // 2)).mean()

### research.secondlow_v1.detector:compute_trading_day_second_low  (src/research/secondlow_v1/detector.py:104-111)
  104| def compute_trading_day_second_low(df: pd.DataFrame, lookback: int = LOOKBACK_TRADING_DAYS,
  105|                                    calendar=None) -> pd.Series:
  106|     daily = daily_low(df, calendar)
  107|     second_low = daily["Low"].rolling(lookback, min_periods=lookback).apply(
  108|         lambda x: sorted(x.dropna())[1] if len(x.dropna()) >= 2 else np.nan,
  109|         raw=False,
  110|     ).shift(1)
  111|     return second_low.reindex(df.index, method="ffill")

### research.secondlow_v1.detector:daily_low  (src/research/secondlow_v1/detector.py:89-101)
   89| def daily_low(df: pd.DataFrame, calendar=None) -> pd.DataFrame:
   90|     """Per-MARKET-day low, indexed by the day's UTC start. Bars are canonical UTC; the trading
   91|     day is a calendar concept (`calendar` argument, else `df.attrs["calendar"]`, else UTC days)."""
   92|     cal = calendar if calendar is not None else df.attrs.get("calendar")
   93|     if cal is not None and not cal.is_identity:
   94|         # market-day buckets: group on the calendar wall date, then map the day starts back to UTC
   95|         wall = cal.wall_series(pd.Series(df.index, index=df.index))
   96|         daily = df.groupby(wall.dt.normalize().to_numpy()).agg(Low=("low", "min"))
   97|         daily.index = pd.DatetimeIndex(cal.to_utc_series(pd.Series(pd.DatetimeIndex(daily.index))))
   98|     else:
   99|         daily = df.groupby(df.index.normalize()).agg(Low=("low", "min"))
  100|         daily.index = pd.DatetimeIndex(daily.index)
  101|     return daily

### research.secondlow_v1.depth_metrics:compute_rolling_min_zscore  (src/research/secondlow_v1/depth_metrics.py:38-43)
   38| def compute_rolling_min_zscore(df: pd.DataFrame, window: int = 50) -> pd.Series:
   39|     daily = daily_low(df)
   40|     rolling_min = daily["Low"].rolling(window, min_periods=window).min()
   41|     rolling_std = daily["Low"].rolling(window, min_periods=window).std()
   42|     z = (daily["Low"] - rolling_min) / rolling_std
   43|     return z.reindex(df.index, method="ffill")
STUBS (callees outside this flow - signature + first docstring line only)
- features.market_calendar:CalendarSpec.wall_series  src/features/market_calendar.py:56  `def wall_series(self, utc):`
- features.market_calendar:CalendarSpec.to_utc_series  src/features/market_calendar.py:63  `def to_utc_series(self, wall):`
TRIVIAL (omitted, <= 4 lines): compute_lowest_low_20d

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


============================== PACKET B-0339 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0339 (tier B) - root research.secondlow_v1.detector:sha256_prefix
- Intended behaviour (spec):
  [research.secondlow_v1.detector] (authority: src/research/secondlow_v1/detector.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SECONDLOW-v1 purge detector (trading-day second_low_20d ladder).
  - Canonical ladder uses trading days with at least one M15 bar. Calendar-day resample returns zero events on the MT5 corpus; see tests/research/test_secondlow_v1_detector_regression.py.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): sha256_prefix -> load_ohlcv [i] -> _ssot -> detect_independent_events [i] -> _detect_raw_purge_mask -> _independent_indices -> _strict_post_window -> partition_event_times [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.secondlow_v1.detector:sha256_prefix  (src/research/secondlow_v1/detector.py:46-52)
   46| def sha256_prefix(path: Path) -> str:
   47|     # CH-corpus-ssot (2026-10-08): a CSV corpus's identity comes from the SSOT; the xlsx
   48|     # regression fixture is not an MT5 corpus and keeps its own byte hash.
   49|     path = Path(path)
   50|     if path.suffix.lower() == ".csv":
   51|         return _ssot(path).sha256[:16]
   52|     return hashlib.sha256(path.read_bytes()).hexdigest()[:16]

### research.secondlow_v1.detector:load_ohlcv  (src/research/secondlow_v1/detector.py:55-76)
   55| def load_ohlcv(path: Path | str) -> pd.DataFrame:
   56|     path = Path(path)
   57|     calendar = None
   58|     if path.suffix.lower() in {".xlsx", ".xls"}:
   59|         df = pd.read_excel(path)
   60|     else:
   61|         corpus = _ssot(path)
   62|         df = corpus.frame()   # CH-corpus-ssot: the SSOT's bytes (canonical UTC), no separate read
   63|         calendar = corpus.calendar
   64|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   65|     df = df.set_index("timestamp").sort_index()
   66|     df = df.rename(columns={c: c.lower() for c in df.columns})
   67|     required = {"open", "high", "low", "close"}
   68|     missing = required - set(df.columns)
   69|     if missing:
   70|         raise ValueError(f"OHLCV missing columns: {sorted(missing)}")
   71|     cols = list(required | ({"volume"} & set(df.columns)))
   72|     out = df[cols]
   73|     # CH-corpus-clock-contract-v1: timestamps are canonical UTC; a "trading day" is a CALENDAR
   74|     # concept (the market day), carried with the frame for compute_trading_day_second_low.
   75|     out.attrs["calendar"] = calendar
   76|     return out

### research.secondlow_v1.detector:detect_independent_events  (src/research/secondlow_v1/detector.py:162-204)
  162| def detect_independent_events(
  163|     df: pd.DataFrame,
  164|     *,
  165|     require_post_window: bool = False,
  166| ) -> tuple[np.ndarray, list[SecondLowEvent]]:
  167|     """Return (raw_purge_mask, independent_events)."""
  168|     work = df.copy()
  169|     work["atr"] = compute_true_range_atr(work)
  170|     work["second_low_20d"] = compute_trading_day_second_low(work)
  171|     raw_mask = _detect_raw_purge_mask(work)
  172|     events: list[SecondLowEvent] = []
  173|     for pos in _independent_indices(work.index, raw_mask):
  174|         post = _strict_post_window(work, pos) if require_post_window else None
  175|         if require_post_window and post is None:
  176|             continue
  177|         t = work.index[pos]
  178|         entry = float(work["close"].iloc[pos])
  179|         low = float(work["low"].iloc[pos])
  180|         sl = float(work["second_low_20d"].iloc[pos])
  181|         atr = float(work["atr"].iloc[pos])
  182|         if not np.isfinite(atr) or atr <= 0:
  183|             continue
  184|         pre_start = max(0, pos - 8)
  185|         pre_close = float(work["close"].iloc[pre_start])
  186|         pre_2h = (entry - pre_close) / atr
  187|         depth_price = sl - low
  188|         depth_atr = depth_price / atr
  189|         close_disp_atr = None
  190|         if post is not None:
  191|             close_disp_atr = float((post["close"].iloc[-1] - entry) / atr)
  192|         events.append(
  193|             SecondLowEvent(
  194|                 purge_time=t,
  195|                 purge_low=low,
  196|                 second_low_20d=sl,
  197|                 purge_depth_price=depth_price,
  198|                 atr_at_purge=atr,
  199|                 pre_2h_return_atr=pre_2h,
  200|                 purge_depth_atr=depth_atr,
  201|                 close_disp_atr=close_disp_atr,
  202|             )
  203|         )
  204|     return raw_mask, events

### research.secondlow_v1.detector:_detect_raw_purge_mask  (src/research/secondlow_v1/detector.py:114-131)
  114| def _detect_raw_purge_mask(df: pd.DataFrame, second_low_col: str = "second_low_20d") -> np.ndarray:
  115|     n = len(df)
  116|     event = np.zeros(n, dtype=bool)
  117|     armed = False
  118|     sl = df[second_low_col].to_numpy()
  119|     lows = df["low"].to_numpy()
  120|     closes = df["close"].to_numpy()
  121|     for i in range(n):
  122|         if np.isnan(sl[i]):
  123|             continue
  124|         if not armed:
  125|             if lows[i] < sl[i]:
  126|                 event[i] = True
  127|                 armed = True
  128|         else:
  129|             if closes[i] >= sl[i]:
  130|                 armed = False
  131|     return event

### research.secondlow_v1.detector:_independent_indices  (src/research/secondlow_v1/detector.py:134-149)
  134| def _independent_indices(
  135|     index: pd.DatetimeIndex,
  136|     raw_mask: np.ndarray,
  137|     min_spacing_min: int = MIN_EVENT_SPACING_MIN,
  138| ) -> list[int]:
  139|     positions = list(np.where(raw_mask)[0])
  140|     if not positions:
  141|         return []
  142|     selected = [positions[0]]
  143|     last_time = index[positions[0]]
  144|     for pos in positions[1:]:
  145|         t = index[pos]
  146|         if (t - last_time).total_seconds() / 60 >= min_spacing_min:
  147|             selected.append(pos)
  148|             last_time = t
  149|     return selected

### research.secondlow_v1.detector:_strict_post_window  (src/research/secondlow_v1/detector.py:152-159)
  152| def _strict_post_window(df: pd.DataFrame, purge_pos: int) -> pd.DataFrame | None:
  153|     post = df.iloc[purge_pos + 1 : purge_pos + 1 + POST_WINDOW_BARS]
  154|     if len(post) != POST_WINDOW_BARS:
  155|         return None
  156|     expected_first = df.index[purge_pos] + timedelta(minutes=15)
  157|     if post.index[0] != expected_first:
  158|         return None
  159|     return post

### research.secondlow_v1.detector:partition_event_times  (src/research/secondlow_v1/detector.py:207-217)
  207| def partition_event_times(
  208|     times: pd.Series | list[pd.Timestamp],
  209|     *,
  210|     discovery_start: pd.Timestamp = DISCOVERY_START,
  211|     discovery_end: pd.Timestamp = DISCOVERY_END,
  212| ) -> dict[str, list[pd.Timestamp]]:
  213|     series = pd.Series(times).sort_values()
  214|     pre = series[series < discovery_start].tolist()
  215|     disc = series[(series >= discovery_start) & (series <= discovery_end)].tolist()
  216|     post = series[series > discovery_end].tolist()
  217|     return {"pre_discovery": pre, "discovery": disc, "post_discovery": post}
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.secondlow_v1.detector:compute_true_range_atr  src/research/secondlow_v1/detector.py:79  `def compute_true_range_atr(df: pd.DataFrame, period: int = ATR_PERIOD) -> pd.Series:`
- research.secondlow_v1.detector:compute_trading_day_second_low  src/research/secondlow_v1/detector.py:104  `def compute_trading_day_second_low(df: pd.DataFrame, lookback: int = LOOKBACK_TRADING_DAYS,`
TRIVIAL (omitted, <= 4 lines): _ssot

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.sha256[2]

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


============================== PACKET B-0340 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0340 (tier B) - root research.secondlow_v1.detector:classify_exposure
- Intended behaviour (spec):
  [research.secondlow_v1.detector] (authority: src/research/secondlow_v1/detector.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SECONDLOW-v1 purge detector (trading-day second_low_20d ladder).
  - Canonical ladder uses trading days with at least one M15 bar. Calendar-day resample returns zero events on the MT5 corpus; see tests/research/test_secondlow_v1_detector_regression.py.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_exposure
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.secondlow_v1.detector:classify_exposure  (src/research/secondlow_v1/detector.py:220-233)
  220| def classify_exposure(
  221|     pre_2h_return_atr: float,
  222|     purge_depth_atr: float,
  223|     *,
  224|     pre_2h_threshold: float = -2.0,
  225|     depth_threshold: float = 1.5,
  226| ) -> ExposureGroup:
  227|     a = pre_2h_return_atr <= pre_2h_threshold
  228|     b = purge_depth_atr >= depth_threshold
  229|     if a and b:
  230|         return "EXPOSED"
  231|     if a ^ b:
  232|         return "PARTIAL"
  233|     return "BASELINE"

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


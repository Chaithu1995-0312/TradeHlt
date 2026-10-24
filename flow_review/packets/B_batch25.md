
============================== PACKET B-0227 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0227 (tier B) - root research.hypotheses.mean_reversion:MeanReversion.__init__
- Intended behaviour (spec):
  [research.hypotheses.mean_reversion] (authority: src/research/hypotheses/mean_reversion.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - mean_reversion.py — the OPPOSITE behavior, shipped at M2 to prove no continuation bias.
  - Price stretched far from its moving average is taken as a reversion signal AGAINST the stretch. This exists to demonstrate that the architecture privileges no behavior: it implements the identical Hypothesis interface and runs through the identical pipeline as expansion_breakout. If continuation is real, this should fail to qualify — and vice versa. The platform earns no edge from *believing* in either.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MeanReversion.__init__ -> MeanReversion.detect [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.mean_reversion:MeanReversion.__init__  (src/research/hypotheses/mean_reversion.py:29-35)
   29|     def __init__(self, ma_period: int = 20, stretch_z: float = 1.5,
   30|                  sl_atr_mult: float = 1.0, tp_atr_mult: float = 2.0, atr_period: int = 14):
   31|         self.ma_period = ma_period
   32|         self.stretch_z = stretch_z
   33|         self.sl_atr_mult = sl_atr_mult
   34|         self.tp_atr_mult = tp_atr_mult
   35|         self.atr_period = atr_period

### research.hypotheses.mean_reversion:MeanReversion.detect  (src/research/hypotheses/mean_reversion.py:37-60)
   37|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   38|         if len(window) < self.ma_period + 1:
   39|             return []
   40|         bar = window[-1]
   41|         a = atr(window, self.atr_period)
   42|         if a <= 0:
   43|             return []
   44|         mean = sma(window, self.ma_period)
   45|         dist = bar.close - mean
   46| 
   47|         if dist > self.stretch_z * a:
   48|             direction = "short"        # stretched up -> revert down
   49|         elif dist < -self.stretch_z * a:
   50|             direction = "long"         # stretched down -> revert up
   51|         else:
   52|             return []
   53| 
   54|         return [Signal(
   55|             instrument=require(ctx, "instrument", section_name="bar_context",
   56|                                consumer="MeanReversion"), timestamp=bar.timestamp,
   57|             entry_index=bar.index, direction=direction, entry=float(bar.close),
   58|             sl_atr_mult=self.sl_atr_mult, tp_atr_mult=self.tp_atr_mult, atr=a,
   59|             meta={"stretch_atr": round(dist / a, 4) if a else 0.0, "ma_period": self.ma_period},
   60|         )]
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- research.indicators:sma  src/research/indicators.py:31  `def sma(window: Sequence, period: int, field: str = "close") -> float:`  - Simple moving average of `field` over the last `period` bars. 0.0 if empty.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0229 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0229 (tier B) - root research.hypotheses.spine_hypothesis:SpineHypothesis.detect
- Intended behaviour (spec):
  [research.adapters.spine_signal_source] (authority: src/research/adapters/spine_signal_source.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - spine_signal_source.py — run the production CRT spine, harvest its entries.
  - SCOPE — CRT-only by design (F-037), when the gate is OFF. The backtest's 4-engine fusion veto (`EngineRunner` → CRT/Gaussian/ZoneGate/RR → Fusion → RegimeGovernor → Decision) is controlled by `backtest.engine_gate_enabled` in the production config (STRICT key, F-058, shipped 2026-07-23) — **the active config sets this `true`**, so the fusion gate runs by default; `BACKTEST_ENGINE_GATE` is now an explicit env-var OVERRIDE only, and only if set (it WARNs when it disagrees with config, `backtest_v2.py:2054-2063`). Pre-2026-07-23 this adapter's corpus was produced with an untracked `.env` forcing 
  - The production backtest, at its core, is a signal generator: at the `EXECUTE`/`TRADE_OPENED` bar it commits an entry with a planned SL/TP. This adapter runs that spine once per instrument, deterministically (invariant #1: replay is deterministic), and exposes each committed entry as a `SpineEntry` keyed by the candle's *research index* (0-based `CandleLoader` stream position).
  - WHY run the real BacktestRunner instead of re-implementing the loop: * faithfulness — every layer + all 35-dim features are forced through the actual spine; * zero drift — the entries ARE the backtest's trades, so the equivalence check is exact; * isolation — we import the spine as a proven primitive (like `CandleLoader`), in local scope, behind the `SpineSignalSource` Protocol; the spine never imports research.
  - INDEX CONTRACT (load-bearing — see backtest_v2.py:1627): the backtest increments `candle_idx` BEFORE the warmup skip, so its `candle_open` is 1-based over the CandleLoader stream, while the research runner assigns `c.index = i` (0-based). Therefore:
  [research.hypotheses.spine_hypothesis] (authority: src/research/hypotheses/spine_hypothesis.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - spine_hypothesis.py — the production spine, wrapped as a research Hypothesis.
  - This is the "backconstruction": instead of a toy detector, the hypothesis IS the full 8-layer production decision spine. Its `detect()` is a PURE lookup against entries the `SpineSignalSource` committed in a single deterministic backtest pass — so the stateful spine runs exactly once (not re-run per 64-bar window), and detect() satisfies the research purity/no-lookahead contract.
  - It plugs into the UNCHANGED research machinery (HypothesisRunner forward-walk, EdgeAggregator, the 7-gate QualificationGate, and forensics.py): every one of those already speaks `Signal`, so the spine is now measured under the identical brutal truth standard the toy hypotheses faced — intrabar_fixed exits, 12 bps cost, beats-control, OOS retention, permutation + BH.
  - GEOMETRY: the spine plans absolute prices, not ATR multiples. We compute the research ATR over the window (the same `indicators.atr` the toy hypotheses use) and express the spine's SL/TP as multiples of it — `risk_distance = sl_atr_mult * atr` round-trips byte-exact while the multiple is comparable across hypotheses (and keeps forensics' ATR-normalized trend proxy meaningful). Requires `apply_signal_defaults=false` in the spine config so the runner does not overwrite these multiples.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SpineHypothesis.detect -> SpineHypothesis._ensure_source -> ProductionSpineSource.__init__
- Called from: scripts.research.bitnet_shadow_diagnostic:diagnose, scripts.research.bitnet_shadow_diagnostic:main, scripts.research.gate_measurement_m_gate_01:_run_arm, scripts.research.model_shadow_protocol:diagnose, scripts.research.model_shadow_protocol:main
KNOWN (already recorded - do NOT re-report these):
- F-027: Coarser timeframes (H1/H4) do NOT rescue the directional edge — the M15 null replicates
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.spine_hypothesis:SpineHypothesis.detect  (src/research/hypotheses/spine_hypothesis.py:56-99)
   56|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   57|         if not window:
   58|             return []
   59|         bar = window[-1]
   60|         idx = getattr(bar, "index", None)
   61|         if idx is None:
   62|             return []
   63| 
   64|         instrument = require(ctx, "instrument", section_name="bar_context", consumer="SpineHypothesis")
   65|         entries = self._ensure_source().entries(instrument)
   66|         e = entries.get(idx)
   67|         if e is None:
   68|             return []
   69| 
   70|         # Alignment cross-check: catch any INDEX-CONTRACT (off-by-one) regression early.
   71|         if e.timestamp and str(bar.timestamp) != e.timestamp:
   72|             ts = getattr(bar, "timestamp", None)
   73|             if ts is not None and ts.isoformat() != e.timestamp:
   74|                 raise ValueError(
   75|                     f"spine entry index/timestamp mismatch at idx={idx}: "
   76|                     f"window={getattr(bar, 'timestamp', None)} entry={e.timestamp}")
   77| 
   78|         a = atr(window, self.atr_period)
   79|         if a > 0:
   80|             sl_mult = e.risk_distance / a
   81|             tp_mult = e.reward_distance / a
   82|         else:
   83|             # Degenerate window (no range): fall back to absolute distances (atr unit = 1.0).
   84|             a = 1.0
   85|             sl_mult = e.risk_distance
   86|             tp_mult = e.reward_distance
   87| 
   88|         return [Signal(
   89|             instrument=instrument, timestamp=bar.timestamp, entry_index=idx,
   90|             direction=e.direction, entry=e.entry,
   91|             sl_atr_mult=sl_mult, tp_atr_mult=tp_mult, atr=a,
   92|             meta={
   93|                 "spine_sl": e.meta.get("sl"), "spine_tp1": e.meta.get("tp1"),
   94|                 "spine_risk_distance": round(e.risk_distance, 8),
   95|                 "spine_reward_distance": round(e.reward_distance, 8),
   96|                 "backtest_exit_reason": e.meta.get("backtest_exit_reason"),
   97|                 "risk_score": e.meta.get("risk_score"),
   98|             },
   99|         )]

### research.adapters.spine_signal_source:ProductionSpineSource.__init__  (src/research/adapters/spine_signal_source.py:109-123)
  109|     def __init__(self, config_path: str | None = None, *,
  110|                  out_root: str = "results/research/_spine_entries") -> None:
  111|         import os
  112|         if config_path:
  113|             self._config_path = config_path
  114|         elif "RESEARCH_SPINE_CONFIG" in os.environ:
  115|             self._config_path = os.environ["RESEARCH_SPINE_CONFIG"]
  116|         else:
  117|             raise ConfigKeyMissingError(
  118|                 ["RESEARCH_SPINE_CONFIG"], section="env", consumer=_CONSUMER,
  119|             )
  120|         self._out_root = Path(out_root)
  121|         # cache keyed by (instrument, prod_version) so v2 and v4 entries coexist in one process.
  122|         self._cache: dict[tuple[str, str], dict[int, SpineEntry]] = {}
  123|         self._spine_cfg: dict | None = None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
TRIVIAL (omitted, <= 4 lines): SpineHypothesis._ensure_source

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.entries[4], research.contracts.Signal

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


============================== PACKET B-0230 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0230 (tier B) - root research.hypotheses.weekly_sweep_reversal:WeeklySweepReversal.__init__
- Intended behaviour (spec):
  [research.hypotheses.weekly_sweep_reversal] (authority: src/research/hypotheses/weekly_sweep_reversal.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - weekly_sweep_reversal.py — Program 8 economic consumer of the weekly liquidity-sweep ontology.
  - The ICT/CRT weekly liquidity theory: Monday+Tuesday form an accumulation range; Wed-Fri is a sweep of that range (a stop-hunt) followed by the real directional move in the OPPOSITE direction of the sweep (the classic "judas swing" / stop-hunt-then-reverse reading — matching `config_layer.crt_engine_v2.RangeDetector.detect_sweep`'s own `short-on-high-sweep / long-on-low-sweep` convention). This is the ONLY consumer built in Program 8's first pass; a continuation variant is explicitly out of scope (see the pre-registration doc).
  - Flows through the IDENTICAL frozen machinery (forward_walk intrabar_fixed + CostModel + the M4 QualificationGate) as every other Edge Discovery hypothesis. Per the Authority Ladder (CLAUDE.md §6.5) it earns NO authority unless the gate PROMOTEs it. Pure, no-lookahead: detect() reads only `window`.
  - Exit geometry is RANGE-WIDTH-DERIVED (target the opposite boundary of the swept weekly range), not a flat ATR multiple — this is the one place Program 8's research config diverges from the FX toy-family pattern (`apply_signal_defaults: false`, see the config's `_doc`).
  - The Direction x Volatility 3x3 diagnostic (see the driver script) uses a SPLIT-AXIS encoding deliberately different from `CandleStateEncoder`'s own bundled `.vol` field: `.vol` classifies from a single bar's true range against a short (14-bar) trailing ATR — local/noisy, not a macro-liquidity baseline. The volatility axis here instead uses `RegimeLabeler` (`interpreters.regime_observer`) constructed with a WIDENED `tercile_window` (config-driven, not RegimeLabeler's own 480-bar default) to capture genuine macro regime state. Direction still comes from `CandleStateEncoder` (its 5-state directio
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): WeeklySweepReversal.__init__
- Called from: scripts.research.qualify_weekly_sweep:_weekly_sweep_per_instrument

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.weekly_sweep_reversal:WeeklySweepReversal.__init__  (src/research/hypotheses/weekly_sweep_reversal.py:60-91)
   60|     def __init__(
   61|         self,
   62|         min_accumulation_bars: int = 40,
   63|         sl_range_frac: float = 0.25,
   64|         atr_period: int = 14,
   65|         max_intraweek_gap_minutes: float = 30.0,
   66|         regime_tercile_window: int = 2000,
   67|         check_week_validity: bool = False,
   68|         weekly_mask=None,
   69|         holidays=None,
   70|         encoder: CandleStateEncoder | None = None,
   71|         regime_labeler: RegimeLabeler | None = None,
   72|         calendar=None,
   73|     ):
   74|         # Defaults mirror configs/research/research_config_weekly_sweep.json's `weekly_sweep`
   75|         # block, purely so @register_hypothesis's zero-arg registry instantiation succeeds
   76|         # (matching every other hypothesis's pattern, e.g. CompressionBreakout). The driver
   77|         # script constructs its OWN config-sourced (and per-instrument weekly_mask) instances
   78|         # directly for the actual measurement run — this registered instance is never used
   79|         # for scoring, only for Protocol registration/introspection.
   80|         self.min_accumulation_bars = min_accumulation_bars
   81|         self.sl_range_frac = sl_range_frac
   82|         self.atr_period = atr_period
   83|         self.max_intraweek_gap_minutes = max_intraweek_gap_minutes
   84|         self.check_week_validity = check_week_validity
   85|         self.weekly_mask = weekly_mask
   86|         self.calendar = calendar   # market calendar (bars are canonical UTC); None = UTC grid
   87|         self.holidays = holidays or set()
   88|         self.encoder = encoder or CandleStateEncoder(atr_period=atr_period)
   89|         self.regime_labeler = regime_labeler or RegimeLabeler(
   90|             atr_period=atr_period, tercile_window=regime_tercile_window
   91|         )
STUBS (callees outside this flow - signature + first docstring line only)
- research.candle_state.encoder:CandleStateEncoder.__init__  src/research/candle_state/encoder.py:72  `def __init__(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
interpreters.regime_observer.RegimeLabeler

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


============================== PACKET B-0231 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0231 (tier B) - root research.hypotheses.weekly_sweep_reversal:WeeklySweepReversal.detect
- Intended behaviour (spec):
  [research.hypotheses.weekly_sweep_reversal] (authority: src/research/hypotheses/weekly_sweep_reversal.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - weekly_sweep_reversal.py — Program 8 economic consumer of the weekly liquidity-sweep ontology.
  - The ICT/CRT weekly liquidity theory: Monday+Tuesday form an accumulation range; Wed-Fri is a sweep of that range (a stop-hunt) followed by the real directional move in the OPPOSITE direction of the sweep (the classic "judas swing" / stop-hunt-then-reverse reading — matching `config_layer.crt_engine_v2.RangeDetector.detect_sweep`'s own `short-on-high-sweep / long-on-low-sweep` convention). This is the ONLY consumer built in Program 8's first pass; a continuation variant is explicitly out of scope (see the pre-registration doc).
  - Flows through the IDENTICAL frozen machinery (forward_walk intrabar_fixed + CostModel + the M4 QualificationGate) as every other Edge Discovery hypothesis. Per the Authority Ladder (CLAUDE.md §6.5) it earns NO authority unless the gate PROMOTEs it. Pure, no-lookahead: detect() reads only `window`.
  - Exit geometry is RANGE-WIDTH-DERIVED (target the opposite boundary of the swept weekly range), not a flat ATR multiple — this is the one place Program 8's research config diverges from the FX toy-family pattern (`apply_signal_defaults: false`, see the config's `_doc`).
  - The Direction x Volatility 3x3 diagnostic (see the driver script) uses a SPLIT-AXIS encoding deliberately different from `CandleStateEncoder`'s own bundled `.vol` field: `.vol` classifies from a single bar's true range against a short (14-bar) trailing ATR — local/noisy, not a macro-liquidity baseline. The volatility axis here instead uses `RegimeLabeler` (`interpreters.regime_observer`) constructed with a WIDENED `tercile_window` (config-driven, not RegimeLabeler's own 480-bar default) to capture genuine macro regime state. Direction still comes from `CandleStateEncoder` (its 5-state directio
  [research.weekly_sweep.weekly_range] (authority: src/research/weekly_sweep/weekly_range.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - weekly_range.py — Program 8: weekly accumulation range + sweep geometry.
  - Tests the ICT/CRT weekly liquidity theory: Monday+Tuesday form an accumulation range; Wednesday-Friday is when a sweep of that range (a stop-hunt) resolves into the real directional move. `crt_engine_v2.RangeDetector` has ZERO weekly memory (its SWEEP state is purely intraday/local-range, see `crt_engine_v2.py:1017-1066`), so this module reimplements the identical boundary-cross-then-close-back-inside geometry test against a WEEKLY range instead — locally, not by importing the live spine (Hypothesis-Protocol isolation).
  - Every function here is pure and no-lookahead: it inspects only the `window` (or the accumulation-bar subset of it) it is given, never anything outside. No config reads, no I/O. Unit-testable with synthetic candle lists (see tests/research/test_weekly_sweep.py).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): WeeklySweepReversal.detect -> current_week_range -> _iso_week -> _wall -> _has_unexpected_gap -> is_week_structurally_valid -> detect_weekly_sweep -> _first_sweep_this_week
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-042: The weekly liquidity-sweep ontology (ICT/CRT Mon+Tue accumulation -> Wed-Fri sweep -> reversal) does NOT clear the M4 gate on FX majors — Pr

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.weekly_sweep_reversal:WeeklySweepReversal.detect  (src/research/hypotheses/weekly_sweep_reversal.py:93-157)
   93|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   94|         bars = list(window)
   95|         if not bars:
   96|             return []
   97|         bar = bars[-1]
   98|         _wallts = self.calendar.wall(bar.timestamp) if self.calendar is not None else bar.timestamp
   99|         if _wallts.weekday() not in SWEEP_WEEKDAYS:
  100|             return []
  101| 
  102|         wr = current_week_range(
  103|             bars,
  104|             min_accumulation_bars=self.min_accumulation_bars,
  105|             max_intraweek_gap_minutes=self.max_intraweek_gap_minutes,
  106|             calendar=self.calendar,
  107|         )
  108|         if wr is None:
  109|             return []
  110| 
  111|         if self.check_week_validity and self.weekly_mask is not None:
  112|             if not is_week_structurally_valid(bars, self.weekly_mask, self.holidays, self.calendar):
  113|                 return []
  114| 
  115|         ev = detect_weekly_sweep(bars, wr)
  116|         if ev is None:
  117|             return []
  118| 
  119|         if not _first_sweep_this_week(bars, wr, ev.boundary, self.calendar):
  120|             return []
  121| 
  122|         a = atr(bars, self.atr_period)
  123|         if a <= 0:
  124|             return []
  125| 
  126|         range_width = wr.h_ref - wr.l_ref
  127|         if range_width <= 0:
  128|             return []
  129| 
  130|         tp_atr_mult = range_width / a
  131|         sl_atr_mult = self.sl_range_frac * range_width / a
  132|         if sl_atr_mult <= 0:
  133|             return []
  134| 
  135|         state = self.encoder.encode(bars)
  136|         vol_label = self.regime_labeler.label_at(bars, len(bars) - 1)
  137|         direction_vol_cell = f"{state.direction}/{vol_label}"
  138| 
  139|         return [Signal(
  140|             instrument=require(ctx, "instrument", section_name="bar_context",
  141|                                consumer="WeeklySweepReversal"),
  142|             timestamp=bar.timestamp,
  143|             entry_index=bar.index,
  144|             direction=ev.direction,
  145|             entry=float(bar.close),
  146|             sl_atr_mult=sl_atr_mult,
  147|             tp_atr_mult=tp_atr_mult,
  148|             atr=a,
  149|             meta={
  150|                 "boundary": ev.boundary,
  151|                 "h_ref": round(wr.h_ref, 6),
  152|                 "l_ref": round(wr.l_ref, 6),
  153|                 "iso_year": wr.iso_year,
  154|                 "iso_week": wr.iso_week,
  155|                 "direction_vol_cell": direction_vol_cell,
  156|             },
  157|         )]

### research.weekly_sweep.weekly_range:current_week_range  (src/research/weekly_sweep/weekly_range.py:88-133)
   88| def current_week_range(
   89|     window: Sequence["Candle"],
   90|     *,
   91|     min_accumulation_bars: int,
   92|     max_intraweek_gap_minutes: float | None = None,
   93|     calendar=None,
   94| ) -> WeeklyRange | None:
   95|     """Build the current ISO week's Mon+Tue accumulation range, or None if not (yet) valid.
   96| 
   97|     Pure; only inspects `window` (past+current bars, ending at the bar being evaluated).
   98|     Returns None — never a partial/contaminated range — when:
   99|       * the current bar's ISO week has no Tuesday bar yet. This is the RANGE-LOCK rule: the
  100|         range is only considered formed once Tuesday's session has begun closing bars, so a
  101|         sweep can only ever fire from Wednesday onward (matching the theory's own wording;
  102|         no separate "is it Wednesday" gate is needed at the call site).
  103|       * fewer than `min_accumulation_bars` Mon/Tue bars are present (a holiday-shortened or
  104|         otherwise degenerate week — a conservative guard, not a silent partial range).
  105|       * `max_intraweek_gap_minutes` is given and an unexpected intraday gap is found inside
  106|         the Mon/Tue bars (see `_has_unexpected_gap`).
  107|     """
  108|     bars = list(window)
  109|     if not bars:
  110|         return None
  111|     year, week = _iso_week(bars[-1], calendar)
  112| 
  113|     acc_bars = [
  114|         b for b in bars
  115|         if _iso_week(b, calendar) == (year, week) and _wall(b, calendar).weekday() in ACCUMULATION_WEEKDAYS
  116|     ]
  117|     if not acc_bars:
  118|         return None
  119|     if not any(_wall(b, calendar).weekday() == 1 for b in acc_bars):
  120|         return None   # Tuesday hasn't closed yet this week — range not locked
  121|     if len(acc_bars) < min_accumulation_bars:
  122|         return None   # holiday-shortened / degenerate week
  123|     if max_intraweek_gap_minutes is not None and _has_unexpected_gap(acc_bars, max_intraweek_gap_minutes):
  124|         return None
  125| 
  126|     return WeeklyRange(
  127|         iso_year=year,
  128|         iso_week=week,
  129|         h_ref=max(float(b.high) for b in acc_bars),
  130|         l_ref=min(float(b.low) for b in acc_bars),
  131|         formed_at_index=acc_bars[-1].index,
  132|         n_accumulation_bars=len(acc_bars),
  133|     )

### research.weekly_sweep.weekly_range:_has_unexpected_gap  (src/research/weekly_sweep/weekly_range.py:69-85)
   69| def _has_unexpected_gap(bars: Sequence["Candle"], max_intraweek_gap_minutes: float) -> bool:
   70|     """True iff any consecutive-bar gap WITHIN `bars` exceeds the threshold.
   71| 
   72|     Purely local: only compares timestamps already present in `bars` (the accumulation
   73|     bars), never anything outside. This catches an intraday data outage (e.g. a 3-hour
   74|     dropout on an otherwise-normal Monday) that would still clear a raw bar-COUNT threshold
   75|     while silently understating the true weekly high/low — distinct from, and a complement
   76|     to, the whole-week holiday veto in `is_week_structurally_valid`.
   77|     """
   78|     ordered = list(bars)
   79|     if len(ordered) < 2:
   80|         return False
   81|     for prev, cur in zip(ordered[:-1], ordered[1:]):
   82|         delta_minutes = (cur.timestamp - prev.timestamp).total_seconds() / 60.0
   83|         if delta_minutes > max_intraweek_gap_minutes:
   84|             return True
   85|     return False

### research.weekly_sweep.weekly_range:is_week_structurally_valid  (src/research/weekly_sweep/weekly_range.py:136-157)
  136| def is_week_structurally_valid(window: Sequence["Candle"], weekly_mask, holidays, calendar=None) -> bool:
  137|     """Veto a degenerate week (e.g. the whole Mon+Tue span is a broker holiday closure)
  138|     using the already-derived per-instrument tradability mask
  139|     (`data_ingestion.session_autoderive.derive_weekly_mask` / `is_tradable_by_mask`, computed
  140|     ONCE in the driver script from the full corpus and passed down here — never recomputed
  141|     inside this function). Does NOT redefine weekday semantics; it only vetoes weeks whose
  142|     accumulation bars fall entirely on structurally non-tradable slots — a broker-calibrated
  143|     complement to the raw `min_accumulation_bars` count guard in `current_week_range`.
  144|     """
  145|     from data_ingestion.session_autoderive import is_tradable_by_mask
  146| 
  147|     bars = list(window)
  148|     if not bars:
  149|         return False
  150|     year, week = _iso_week(bars[-1], calendar)
  151|     acc_bars = [
  152|         b for b in bars
  153|         if _iso_week(b, calendar) == (year, week) and _wall(b, calendar).weekday() in ACCUMULATION_WEEKDAYS
  154|     ]
  155|     if not acc_bars:
  156|         return False
  157|     return any(is_tradable_by_mask(b.timestamp, weekly_mask, holidays) for b in acc_bars)

### research.weekly_sweep.weekly_range:detect_weekly_sweep  (src/research/weekly_sweep/weekly_range.py:183-216)
  183| def detect_weekly_sweep(window: Sequence["Candle"], weekly_range: WeeklyRange) -> WeeklySweepEvent | None:
  184|     """Boundary-cross-then-close-back-inside test, evaluated on `window[-1]` only.
  185| 
  186|     Mirrors `config_layer.crt_engine_v2.RangeDetector.detect_sweep`'s geometry
  187|     (`swept_high = bar.high > h_ref and bar.close < h_ref`, symmetric for low) and its
  188|     short-on-high-sweep / long-on-low-sweep convention, reimplemented here against a
  189|     `WeeklyRange` rather than imported — this module stays isolated from the live spine
  190|     per the Hypothesis Protocol.
  191| 
  192|     Weekday gating (only Wed/Thu/Fri may fire) and the one-shot-per-boundary-per-week guard
  193|     (`_first_sweep_this_week`) are the CALLER's responsibility, keeping this a reusable,
  194|     calendar-agnostic geometry primitive.
  195|     """
  196|     bars = list(window)
  197|     if not bars:
  198|         return None
  199|     bar = bars[-1]
  200|     swept_high = _swept_high(float(bar.high), float(bar.close), weekly_range.h_ref)
  201|     swept_low = _swept_low(float(bar.low), float(bar.close), weekly_range.l_ref)
  202| 
  203|     if not swept_high and not swept_low:
  204|         return None
  205| 
  206|     boundary = "HIGH" if swept_high else "LOW"
  207|     direction = "short" if swept_high else "long"
  208|     sweep_price = float(bar.high) if swept_high else float(bar.low)
  209| 
  210|     return WeeklySweepEvent(
  211|         boundary=boundary,
  212|         direction=direction,
  213|         sweep_price=sweep_price,
  214|         range=weekly_range,
  215|         bar_index=bar.index,
  216|     )

### research.weekly_sweep.weekly_range:_first_sweep_this_week  (src/research/weekly_sweep/weekly_range.py:160-180)
  160| def _first_sweep_this_week(window: Sequence["Candle"], weekly_range: WeeklyRange, boundary: str,
  161|                            calendar=None) -> bool:
  162|     """True iff no EARLIER Wed-Fri bar in `window` (excluding the current bar) already swept
  163|     `boundary` against `weekly_range`. Re-derived from `window` alone on every call (no
  164|     instance state) so the one-shot-per-boundary-per-week guard keeps the caller fully pure.
  165|     """
  166|     bars = list(window)
  167|     if len(bars) < 2:
  168|         return True
  169|     for b in bars[:-1]:
  170|         if _iso_week(b, calendar) != (weekly_range.iso_year, weekly_range.iso_week):
  171|             continue
  172|         if _wall(b, calendar).weekday() not in SWEEP_WEEKDAYS:
  173|             continue
  174|         if boundary == "HIGH":
  175|             if _swept_high(float(b.high), float(b.close), weekly_range.h_ref):
  176|                 return False
  177|         else:
  178|             if _swept_low(float(b.low), float(b.close), weekly_range.l_ref):
  179|                 return False
  180|     return True
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).
- interpreters.regime_observer:RegimeLabeler.label_at  src/interpreters/regime_observer.py:95  `def label_at(self, candles: Sequence, index: int) -> str | None:`  - Convenience single-bar lookup (recomputes the series; use label_series in loops).
- data_ingestion.session_autoderive:is_tradable_by_mask  src/data_ingestion/session_autoderive.py:60  `def is_tradable_by_mask(dt: datetime, mask: frozenset[WeeklySlot], holidays) -> bool:`  - A timestamp is tradable iff its weekly slot is in the learned mask AND its date is not a
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
TRIVIAL (omitted, <= 4 lines): _iso_week, _wall

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0232 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0232 (tier B) - root research.ic002_entry_evolution.build_trajectories:build_all
- Intended behaviour (spec):
  [research.ic002_entry_evolution.build_trajectories] (authority: src/research/ic002_entry_evolution/build_trajectories.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Build IC-002 path-relative trajectories — one FeaturePipeline pass, then slice.
  [research.ic002_entry_evolution.io_util] (authority: src/research/ic002_entry_evolution/io_util.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load prereg JSON, entries, OHLCV path resolution, save trajectory batches.
  [research.ic002_entry_evolution.schema] (authority: src/research/ic002_entry_evolution/schema.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - IC-002 / RC-005 frozen schema — must match h-ic002 experiment definition JSON.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _row_features -> path_relative_row [i] -> save_batch [i]
- Called from: research.ic002_entry_evolution.build_trajectories:build_all, research.ic002_entry_evolution.build_trajectories:build_for_N

CODE (only these functions are under review; STUBS are context only)
### research.ic002_entry_evolution.build_trajectories:_row_features  (src/research/ic002_entry_evolution/build_trajectories.py:69-77)
   69| def _row_features(row: pd.Series, fids: tuple[str, ...]) -> list[float]:
   70|     out: list[float] = []
   71|     for f in fids:
   72|         v = row.get(f, np.nan)
   73|         if v is None or (isinstance(v, float) and np.isnan(v)):
   74|             out.append(0.0)
   75|         else:
   76|             out.append(float(v))
   77|     return out

### research.ic002_entry_evolution.schema:path_relative_row  (src/research/ic002_entry_evolution/schema.py:62-70)
   62| def path_relative_row(x_k: Sequence[float], x_0: Sequence[float]) -> list[float]:
   63|     """z_d = (x_k_d - x_0_d) / max(|x_0_d|, eps)."""
   64|     out: list[float] = []
   65|     for a, b in zip(x_k, x_0):
   66|         scale = abs(float(b))
   67|         if scale < EPS:
   68|             scale = EPS
   69|         out.append((float(a) - float(b)) / scale)
   70|     return out

### research.ic002_entry_evolution.io_util:save_batch  (src/research/ic002_entry_evolution/io_util.py:81-112)
   81| def save_batch(out_dir: Path, batch: TrajectoryBatch) -> dict[str, str]:
   82|     out_dir.mkdir(parents=True, exist_ok=True)
   83|     n = batch.N
   84|     npz_path = out_dir / f"trajectories_N{n}.npz"
   85|     meta_path = out_dir / f"trajectories_N{n}_meta.jsonl"
   86|     np.savez_compressed(
   87|         npz_path,
   88|         Z=np.asarray(batch.Z, dtype=np.float64),
   89|         X0=np.asarray(batch.X0, dtype=np.float64),
   90|         y=np.asarray(batch.y, dtype=np.int8),
   91|         entry_indices=np.asarray(batch.entry_indices, dtype=np.int64),
   92|         feature_ids=np.array(batch.feature_ids),
   93|         N=np.array([n]),
   94|     )
   95|     with open(meta_path, "w", encoding="utf-8") as f:
   96|         for i, tid in enumerate(batch.trade_ids):
   97|             f.write(
   98|                 json.dumps(
   99|                     {
  100|                         "trade_id": tid,
  101|                         "entry_index": batch.entry_indices[i],
  102|                         "timestamp": batch.timestamps[i],
  103|                         "family": batch.families[i],
  104|                         "direction": batch.directions[i],
  105|                         "outcome": batch.outcomes[i],
  106|                         "y": batch.y[i],
  107|                     },
  108|                     sort_keys=True,
  109|                 )
  110|                 + "\n"
  111|             )
  112|     return {"npz": str(npz_path), "meta": str(meta_path)}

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


============================== PACKET B-0233 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0233 (tier B) - root research.ic002_entry_evolution.build_trajectories:build_all
- Intended behaviour (spec):
  [research.ic002_entry_evolution.build_trajectories] (authority: src/research/ic002_entry_evolution/build_trajectories.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Build IC-002 path-relative trajectories — one FeaturePipeline pass, then slice.
  [research.ic002_entry_evolution.io_util] (authority: src/research/ic002_entry_evolution/io_util.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load prereg JSON, entries, OHLCV path resolution, save trajectory batches.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_all -> load_prereg -> resolve_ohlcv -> load_entries -> run_feature_matrix -> _load_ohlcv_df -> sha256_text -> build_for_N
- Called from: research.ic002_entry_evolution.evaluate_separation:evaluate_all, scripts.research.ic002_build_trajectories:main

CODE (only these functions are under review; STUBS are context only)
### research.ic002_entry_evolution.build_trajectories:build_all  (src/research/ic002_entry_evolution/build_trajectories.py:164-219)
  164| def build_all(
  165|     *,
  166|     entries_path: Path | None = None,
  167|     ohlcv_path: Path | None = None,
  168|     out_dir: Path | None = None,
  169|     n_grid: tuple[int, ...] = N_GRID,
  170| ) -> dict[str, Any]:
  171|     prereg = load_prereg()
  172|     from research.mc_kit.bars import as_corpus
  173| 
  174|     corpus = as_corpus(ohlcv_path, "XAUUSD") if ohlcv_path else resolve_ohlcv(
  175|         prereg["population"].get("ohlcv_candidates"))
  176|     ohlcv = Path(corpus.path)
  177|     out_dir = out_dir or DEFAULT_OUT
  178|     entries = load_entries(entries_path)
  179| 
  180|     logger.info("OHLCV=%s (%s) entries=%s", ohlcv, corpus.dataset_id, len(entries))
  181|     enriched = run_feature_matrix(corpus)
  182|     src_to_row = {
  183|         int(s): i for i, s in enumerate(enriched["_src_idx"].astype(int).tolist())
  184|     }
  185| 
  186|     # missing feature check
  187|     missing = [f for f in TRAJECTORY_FEATURE_IDS if f not in enriched.columns]
  188|     if missing:
  189|         raise RuntimeError(f"Enriched frame missing trajectory features: {missing}")
  190| 
  191|     entry_ids = sorted(str(o.get("trade_id", "")) for o in entries)
  192|     manifest: dict[str, Any] = {
  193|         "program": "H-IC002-001",
  194|         "ohlcv_path": str(ohlcv),
  195|         "ohlcv_sha256": corpus.sha256,
  196|         "dataset_id": corpus.dataset_id,
  197|         "n_entries_source": len(entries),
  198|         "entry_id_list_sha256": sha256_text("\n".join(entry_ids)),
  199|         "feature_ids": list(TRAJECTORY_FEATURE_IDS),
  200|         "N_grid": list(n_grid),
  201|         "batches": {},
  202|     }
  203| 
  204|     for N in n_grid:
  205|         batch = build_for_N(enriched, src_to_row, entries, N)
  206|         paths = save_batch(out_dir, batch)
  207|         manifest["batches"][str(N)] = {
  208|             "n_trajectories": len(batch.trade_ids),
  209|             "n_pos": int(sum(batch.y)),
  210|             **paths,
  211|         }
  212| 
  213|     out_dir.mkdir(parents=True, exist_ok=True)
  214|     import json
  215| 
  216|     (out_dir / "build_manifest.json").write_text(
  217|         json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
  218|     )
  219|     return manifest

### research.ic002_entry_evolution.io_util:resolve_ohlcv  (src/research/ic002_entry_evolution/io_util.py:27-47)
   27| def resolve_ohlcv(candidates: list[str] | None = None):
   28|     """The ONE authoritative corpus for this program (CH-corpus-ssot, 2026-10-08).
   29| 
   30|     Every candidate is resolved through `corpus_store.load`; they must all resolve to the SAME
   31|     corpus (same sha256). The former first-existing-file fallback could silently switch to a
   32|     different physical CSV (data/XAUUSD_M15.csv, 2,116 rows) when the canonical one was absent.
   33|     Returns an `AdmittedCorpus`."""
   34|     from data_ingestion.corpus_store import load as corpus_load
   35| 
   36|     cands = candidates or ["data/mt5/XAUUSD_M15.csv"]
   37|     resolved = []
   38|     for rel in cands:
   39|         p = _ROOT / rel
   40|         if p.exists():
   41|             resolved.append(corpus_load(p, "XAUUSD", sequence_check=False))   # identity first
   42|     if not resolved:
   43|         raise FileNotFoundError(f"No OHLCV found among {cands}")
   44|     shas = {c.sha256 for c in resolved}
   45|     if len(shas) != 1:
   46|         raise ValueError(f"ohlcv candidates resolve to {len(shas)} different corpora: {sorted(shas)}")
   47|     return corpus_load(resolved[0].requested_path, "XAUUSD")   # the selected corpus, sequence-checked

### research.ic002_entry_evolution.io_util:load_entries  (src/research/ic002_entry_evolution/io_util.py:62-78)
   62| def load_entries(path: Path | None = None) -> list[dict]:
   63|     path = path or DEFAULT_ENTRIES
   64|     if not path.exists():
   65|         raise FileNotFoundError(path)
   66|     rows: list[dict] = []
   67|     with open(path, encoding="utf-8") as f:
   68|         for line in f:
   69|             o = json.loads(line)
   70|             if o.get("entry_index") is None:
   71|                 continue
   72|             # warmup-null: missing engine or feature
   73|             if o.get("feature_rsi_14") is None and o.get("engine_crt_score") is None:
   74|                 # still allow if we only need entry_index — but prereg says exclude warmup null features
   75|                 if o.get("feature_body_ratio") is None:
   76|                     continue
   77|             rows.append(o)
   78|     return rows

### research.ic002_entry_evolution.build_trajectories:run_feature_matrix  (src/research/ic002_entry_evolution/build_trajectories.py:50-66)
   50| def run_feature_matrix(ohlcv_path: Path) -> pd.DataFrame:
   51|     """Single FeaturePipeline.run(); preserve _src_idx through finalize."""
   52|     from features.feature_pipeline import FeaturePipeline
   53| 
   54|     df = _load_ohlcv_df(ohlcv_path)
   55|     # FeaturePipeline copies df; ensure _src_idx is on the copy
   56|     fp = FeaturePipeline(df)
   57|     if "_src_idx" not in fp.df.columns:
   58|         fp.df["_src_idx"] = np.arange(len(fp.df), dtype=np.int64)
   59|     enriched, _ = fp.run()
   60|     if "_src_idx" not in enriched.columns:
   61|         raise RuntimeError(
   62|             "FeaturePipeline.finalize dropped _src_idx; cannot align entry_index"
   63|         )
   64|     # map original bar index -> row in enriched
   65|     enriched = enriched.reset_index(drop=True)
   66|     return enriched

### research.ic002_entry_evolution.build_trajectories:_load_ohlcv_df  (src/research/ic002_entry_evolution/build_trajectories.py:31-47)
   31| def _load_ohlcv_df(source) -> pd.DataFrame:
   32|     # CH-corpus-ssot (2026-10-08): frame parsed from the corpus SSOT's bytes, no separate read.
   33|     from research.mc_kit.bars import as_corpus
   34| 
   35|     df = as_corpus(source, "XAUUSD").frame()
   36|     # normalize column names
   37|     cols = {c.lower(): c for c in df.columns}
   38|     rename = {}
   39|     for need in ("open", "high", "low", "close", "volume"):
   40|         if need in df.columns:
   41|             continue
   42|         if need in cols:
   43|             rename[cols[need]] = need
   44|     if rename:
   45|         df = df.rename(columns=rename)
   46|     df["_src_idx"] = np.arange(len(df), dtype=np.int64)
   47|     return df

### research.ic002_entry_evolution.build_trajectories:build_for_N  (src/research/ic002_entry_evolution/build_trajectories.py:80-161)
   80| def build_for_N(
   81|     enriched: pd.DataFrame,
   82|     src_to_row: dict[int, int],
   83|     entries: list[dict],
   84|     N: int,
   85|     fids: tuple[str, ...] = TRAJECTORY_FEATURE_IDS,
   86| ) -> TrajectoryBatch:
   87|     trade_ids: list[str] = []
   88|     entry_indices: list[int] = []
   89|     timestamps: list[str] = []
   90|     families: list[str] = []
   91|     directions: list[str] = []
   92|     y_list: list[int] = []
   93|     outcomes: list[str] = []
   94|     Z_list: list[list[list[float]]] = []
   95|     X0_list: list[list[float]] = []
   96| 
   97|     n_bars = len(enriched)
   98|     skipped = 0
   99| 
  100|     for o in entries:
  101|         ei = int(o["entry_index"])
  102|         if ei not in src_to_row:
  103|             skipped += 1
  104|             continue
  105|         r0 = src_to_row[ei]
  106|         # need entry bar + N forward bars present in enriched
  107|         last_src = ei + N
  108|         if last_src not in src_to_row:
  109|             skipped += 1
  110|             continue
  111|         # also require contiguous forward bars exist as src indices
  112|         ok = True
  113|         row_idx_path: list[int] = []
  114|         for k in range(1, N + 1):
  115|             sk = ei + k
  116|             if sk not in src_to_row:
  117|                 ok = False
  118|                 break
  119|             row_idx_path.append(src_to_row[sk])
  120|         if not ok:
  121|             skipped += 1
  122|             continue
  123| 
  124|         x0 = _row_features(enriched.iloc[r0], fids)
  125|         Z_steps: list[list[float]] = []
  126|         for ri in row_idx_path:
  127|             xk = _row_features(enriched.iloc[ri], fids)
  128|             Z_steps.append(path_relative_row(xk, x0))
  129| 
  130|         outcome = str(o.get("outcome", ""))
  131|         y = 1 if outcome == "TP_HIT" else 0
  132| 
  133|         trade_ids.append(str(o.get("trade_id", f"idx_{ei}")))
  134|         entry_indices.append(ei)
  135|         timestamps.append(str(o.get("entry_timestamp", "")))
  136|         families.append(str(o.get("family", "")))
  137|         directions.append(str(o.get("direction", "")))
  138|         y_list.append(y)
  139|         outcomes.append(outcome)
  140|         Z_list.append(Z_steps)
  141|         X0_list.append(x0)
  142| 
  143|     logger.info("N=%s built=%s skipped=%s", N, len(trade_ids), skipped)
  144|     Z = np.asarray(Z_list, dtype=np.float64)
  145|     X0 = np.asarray(X0_list, dtype=np.float64)
  146|     if len(trade_ids) == 0:
  147|         Z = np.zeros((0, N, D), dtype=np.float64)
  148|         X0 = np.zeros((0, D), dtype=np.float64)
  149|     return TrajectoryBatch(
  150|         N=N,
  151|         feature_ids=fids,
  152|         trade_ids=trade_ids,
  153|         entry_indices=entry_indices,
  154|         timestamps=timestamps,
  155|         families=families,
  156|         directions=directions,
  157|         y=y_list,
  158|         outcomes=outcomes,
  159|         Z=Z,
  160|         X0=X0,
  161|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.mc_kit.bars:as_corpus  src/research/mc_kit/bars.py:21  `def as_corpus(source: "AdmittedCorpus | Path | str", instrument: str = "") -> AdmittedCorpus:`  - The SSOT corpus for `source`: an AdmittedCorpus passes through; a path resolves via
- research.ic002_entry_evolution.io_util:save_batch  src/research/ic002_entry_evolution/io_util.py:81  `def save_batch(out_dir: Path, batch: TrajectoryBatch) -> dict[str, str]:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- research.ic002_entry_evolution.build_trajectories:_row_features  src/research/ic002_entry_evolution/build_trajectories.py:69  `def _row_features(row: pd.Series, fids: tuple[str, ...]) -> list[float]:`
- research.ic002_entry_evolution.schema:path_relative_row  src/research/ic002_entry_evolution/schema.py:62  `def path_relative_row(x_k: Sequence[float], x_0: Sequence[float]) -> list[float]:`  - z_d = (x_k_d - x_0_d) / max(|x_0_d|, eps).
TRIVIAL (omitted, <= 4 lines): load_prereg, sha256_text

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.sha256[2], research.ic002_entry_evolution.schema.TrajectoryBatch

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


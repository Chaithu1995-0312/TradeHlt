
============================== PACKET B-0133 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0133 (tier B) - root research.adapters.shape_signal_source:ShapeSignalSourceProto.signals
- Intended behaviour (spec):
  [research.adapters.shape_signal_source] (authority: src/research/adapters/shape_signal_source.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - shape_signal_source.py — precompute MarketShape directional signals per bar (Program 11 / B1).
  - Like ProductionSpineSource: run the heavy FeaturePipeline + MarketShape classification ONCE per instrument and cache it, so the research `Hypothesis.detect()` is a pure O(1) index lookup that satisfies the no-lookahead / purity contract.
  - INDEX CONTRACT (load-bearing). The research runner assigns `c.index = i` = the 0-based CandleLoader stream position, and `detect()` looks up by that index. This source builds the FeaturePipeline input frame DIRECTLY FROM the same CandleLoader stream and carries `_pos` = stream position, so the join from a pipeline row (FeaturePipeline drops ~78 warmup rows + resets the index) back to the stream index is position-identical BY CONSTRUCTION — no timestamp parsing, no off-by-one.
  - Direction is the shape's DECLARED, non-fitted bias (frozen: Program 11 pre-registration §11a). Non-directional shapes (Compression, DoubleSweepTrap, UNNAMED) emit nothing.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ShapeSignalSourceProto.signals -> ShapeSignalSource.signals [i] -> ShapeSignalSource._compute -> ShapeSignalSource._resolve_csv -> ShapeSignalSource._classifier
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.adapters.shape_signal_source:ShapeSignalSource._compute  (src/research/adapters/shape_signal_source.py:65-93)
   65|     def _compute(self, instrument: str) -> dict[int, str]:
   66|         import pandas as pd
   67|         from runtime.backtest_v2 import CandleLoader
   68|         from features.feature_pipeline import FeaturePipeline
   69| 
   70|         csv_path = self._resolve_csv(instrument)
   71|         candles = list(CandleLoader(csv_path, instrument).stream())
   72|         n = len(candles)
   73|         df_in = pd.DataFrame({
   74|             "timestamp": [c.timestamp for c in candles],
   75|             "open": [c.open for c in candles], "high": [c.high for c in candles],
   76|             "low": [c.low for c in candles], "close": [c.close for c in candles],
   77|             "volume": [c.volume for c in candles],
   78|         })
   79|         df_in["_pos"] = range(n)                    # == CandleLoader stream index == runner c.index
   80|         feat_df, vectors = FeaturePipeline(df_in, timeframe=self._timeframe).run()
   81|         if "_pos" not in feat_df.columns:
   82|             raise RuntimeError("ShapeSignalSource: _pos did not survive FeaturePipeline.run()")
   83|         pos = feat_df["_pos"].to_numpy()
   84|         clf = self._classifier()
   85| 
   86|         out: dict[int, str] = {}
   87|         for row_i in range(len(pos)):
   88|             d = DIRECTION_MAP.get(clf.classify_vector(vectors[row_i]).name)
   89|             if d is not None:
   90|                 out[int(pos[row_i])] = d
   91|         log.info("ShapeSignalSource: %s -> %d directional shape signals (of %d bars)",
   92|                  instrument, len(out), n)
   93|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- features.market_shape:MarketShapeClassifier.__init__  src/features/market_shape.py:75  `def __init__(self, builder: MarketContextBuilder | None = None,`
TRIVIAL (omitted, <= 4 lines): ShapeSignalSourceProto.signals, ShapeSignalSource.signals, ShapeSignalSource._resolve_csv, ShapeSignalSource._classifier

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify_vector[2], ?.stream[2]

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


============================== PACKET B-0134 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0134 (tier B) - root research.adapters.spine_signal_source:SpineSignalSource.entries
- Intended behaviour (spec):
  [research.adapters.spine_signal_source] (authority: src/research/adapters/spine_signal_source.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - spine_signal_source.py — run the production CRT spine, harvest its entries.
  - SCOPE — CRT-only by design (F-037), when the gate is OFF. The backtest's 4-engine fusion veto (`EngineRunner` → CRT/Gaussian/ZoneGate/RR → Fusion → RegimeGovernor → Decision) is controlled by `backtest.engine_gate_enabled` in the production config (STRICT key, F-058, shipped 2026-07-23) — **the active config sets this `true`**, so the fusion gate runs by default; `BACKTEST_ENGINE_GATE` is now an explicit env-var OVERRIDE only, and only if set (it WARNs when it disagrees with config, `backtest_v2.py:2054-2063`). Pre-2026-07-23 this adapter's corpus was produced with an untracked `.env` forcing 
  - The production backtest, at its core, is a signal generator: at the `EXECUTE`/`TRADE_OPENED` bar it commits an entry with a planned SL/TP. This adapter runs that spine once per instrument, deterministically (invariant #1: replay is deterministic), and exposes each committed entry as a `SpineEntry` keyed by the candle's *research index* (0-based `CandleLoader` stream position).
  - WHY run the real BacktestRunner instead of re-implementing the loop: * faithfulness — every layer + all 35-dim features are forced through the actual spine; * zero drift — the entries ARE the backtest's trades, so the equivalence check is exact; * isolation — we import the spine as a proven primitive (like `CandleLoader`), in local scope, behind the `SpineSignalSource` Protocol; the spine never imports research.
  - INDEX CONTRACT (load-bearing — see backtest_v2.py:1627): the backtest increments `candle_idx` BEFORE the warmup skip, so its `candle_open` is 1-based over the CandleLoader stream, while the research runner assigns `c.index = i` (0-based). Therefore:
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SpineSignalSource.entries -> _normalize_direction [i] -> _safe_float [i]
- Called from: research.adapters.spine_signal_source:ProductionSpineSource._parse_trades
KNOWN (already recorded - do NOT re-report these):
- F-027: Coarser timeframes (H1/H4) do NOT rescue the directional edge — the M15 null replicates
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares

CODE (only these functions are under review; STUBS are context only)
### research.adapters.spine_signal_source:_normalize_direction  (src/research/adapters/spine_signal_source.py:91-98)
   91| def _normalize_direction(raw: str) -> str | None:
   92|     """Map a TradeRecord.direction string (incl. enum repr like 'Direction.LONG') to long/short."""
   93|     s = str(raw).strip().lower()
   94|     if "long" in s or "buy" in s or "bull" in s or s in ("1", "+1", "l", "b"):
   95|         return "long"
   96|     if "short" in s or "sell" in s or "bear" in s or s in ("-1", "s"):
   97|         return "short"
   98|     return None
TRIVIAL (omitted, <= 4 lines): SpineSignalSource.entries, _safe_float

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


============================== PACKET B-0135 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0135 (tier B) - root research.adapters.spine_signal_source:ProductionSpineSource.entries
- Intended behaviour (spec):
  [research.adapters.spine_signal_source] (authority: src/research/adapters/spine_signal_source.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - spine_signal_source.py — run the production CRT spine, harvest its entries.
  - SCOPE — CRT-only by design (F-037), when the gate is OFF. The backtest's 4-engine fusion veto (`EngineRunner` → CRT/Gaussian/ZoneGate/RR → Fusion → RegimeGovernor → Decision) is controlled by `backtest.engine_gate_enabled` in the production config (STRICT key, F-058, shipped 2026-07-23) — **the active config sets this `true`**, so the fusion gate runs by default; `BACKTEST_ENGINE_GATE` is now an explicit env-var OVERRIDE only, and only if set (it WARNs when it disagrees with config, `backtest_v2.py:2054-2063`). Pre-2026-07-23 this adapter's corpus was produced with an untracked `.env` forcing 
  - The production backtest, at its core, is a signal generator: at the `EXECUTE`/`TRADE_OPENED` bar it commits an entry with a planned SL/TP. This adapter runs that spine once per instrument, deterministically (invariant #1: replay is deterministic), and exposes each committed entry as a `SpineEntry` keyed by the candle's *research index* (0-based `CandleLoader` stream position).
  - WHY run the real BacktestRunner instead of re-implementing the loop: * faithfulness — every layer + all 35-dim features are forced through the actual spine; * zero drift — the entries ARE the backtest's trades, so the equivalence check is exact; * isolation — we import the spine as a proven primitive (like `CandleLoader`), in local scope, behind the `SpineSignalSource` Protocol; the spine never imports research.
  - INDEX CONTRACT (load-bearing — see backtest_v2.py:1627): the backtest increments `candle_idx` BEFORE the warmup skip, so its `candle_open` is 1-based over the CandleLoader stream, while the research runner assigns `c.index = i` (0-based). Therefore:
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ProductionSpineSource.entries -> ProductionSpineSource._resolve_version -> ProductionSpineSource._spine_block -> ProductionSpineSource._cfg -> ProductionSpineSource._compute_entries -> ProductionSpineSource._resolve_csv -> _safe_name -> ProductionSpineSource._parse_trades
- Called from: scripts.research.qualify_zone_topk:_run_spine_once
KNOWN (already recorded - do NOT re-report these):
- F-027: Coarser timeframes (H1/H4) do NOT rescue the directional edge — the M15 null replicates
- F-037: The research "spine" is CRT-only by design — the 4-engine fusion gate is OFF in backtests
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-058: `BACKTEST_ENGINE_GATE` code default is ON ("1"), contradicting F-037/`active_models.yaml` which document OFF — RESOLVED: config now declares

CODE (only these functions are under review; STUBS are context only)
### research.adapters.spine_signal_source:ProductionSpineSource._resolve_version  (src/research/adapters/spine_signal_source.py:134-139)
  134|     def _resolve_version(self) -> str:
  135|         """The production registry version to measure (spine.prod_version)."""
  136|         return str(require(
  137|             self._spine_block(), "prod_version",
  138|             section_name="spine", consumer=_CONSUMER,
  139|         ))

### research.adapters.spine_signal_source:ProductionSpineSource._compute_entries  (src/research/adapters/spine_signal_source.py:167-226)
  167|     def _compute_entries(self, instrument: str, version: str) -> dict[int, SpineEntry]:
  168|         # Imported here (not module-top) to keep import-time isolation and mirror the
  169|         # established `from runtime.backtest_v2 import CandleLoader` primitive pattern.
  170|         import config_layer.production_config as _pc
  171|         import runtime.backtest_v2 as _bt
  172| 
  173|         spine_block = self._spine_block()
  174|         csv_path = self._resolve_csv(instrument)
  175|         out_dir = self._out_root / f"{instrument}__{_safe_name(version)}"
  176|         out_dir.mkdir(parents=True, exist_ok=True)
  177| 
  178|         # Measure the REQUESTED registry version without touching the governance pointer
  179|         # (ACTIVE_VERSION). get_prod_section / get_full_config_dict / from_prod_config read the
  180|         # module-global PROD_VERSION at call time, so set it (in both modules — backtest_v2
  181|         # binds its own copy for trade-record stamping) for the run, then restore in finally.
  182|         _pc_prev, _bt_prev = _pc.PROD_VERSION, _bt.PROD_VERSION
  183|         _crt = logging.getLogger("CRT")
  184|         _crt_prev = _crt.level
  185|         _crt.setLevel(logging.ERROR)   # spine is deterministic (invariant #1); silence its noise
  186|         try:
  187|             _pc.PROD_VERSION = version
  188|             _bt.PROD_VERSION = version
  189|             crt_cfg = _pc.load_prod_config_from_registry(version, instrument)
  190|             cfg = _bt.BacktestConfig.from_prod_config(
  191|                 instrument=instrument,
  192|                 pip_size=_bt.MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
  193|                 crt_config=crt_cfg,
  194|                 scorer_mode="calibrated",
  195|                 allow_router_crt_config=False,
  196|                 strategy_id="",
  197|             )
  198|             cfg.scorer_mode = require(
  199|                 spine_block, "scorer_mode", section_name="spine", consumer=_CONSUMER,
  200|             )
  201|             # CH-timeframe-ssot-v2: a spine run on non-M15 data must DECLARE its timeframe and a gap-reset limit
  202|             # longer than one bar (FeaturePipeline and the backtest refuse the production file's M15 declaration on
  203|             # an H1/H4 stream). Optional pair: absent = the production file's own timeframe and gap (M15 runs unchanged).
  204|             _tf = spine_block.get("timeframe")
  205|             if _tf is not None:
  206|                 from features.calendar_periods import BAR_MINUTES
  207|                 if _tf not in BAR_MINUTES:
  208|                     raise ValueError(f"ProductionSpineSource: spine.timeframe={_tf!r} is not one of {sorted(BAR_MINUTES)}")
  209|                 _gap_bars = int(require(spine_block, "gap_reset_bars", section_name="spine", consumer=_CONSUMER))
  210|                 cfg.timeframe = _tf
  211|                 cfg.gap_reset_minutes = _gap_bars * BAR_MINUTES[_tf]   # bars held constant (Program 3A BAR_COUNT_CONSTANT)
  212|             loader = _bt.CandleLoader(csv_path, instrument)
  213|             runner = _bt.BacktestRunner(cfg, csv_path=csv_path, overrides={"_spine_adapter": "1"})
  214|             runner.run(loader.stream(), loader.count(), str(out_dir))
  215|         finally:
  216|             _pc.PROD_VERSION = _pc_prev
  217|             _bt.PROD_VERSION = _bt_prev
  218|             _crt.setLevel(_crt_prev)
  219| 
  220|         # ReportWriter nests output under a run-scoped subdir (run_<RUN_ID>_<instrument>/),
  221|         # so locate the trades artifact recursively and take the most recent.
  222|         trades = sorted(out_dir.rglob(f"{instrument}_trades.csv"), key=lambda p: p.stat().st_mtime)
  223|         if not trades:
  224|             log.warning("ProductionSpineSource: no trades CSV found under %s for %s", out_dir, instrument)
  225|             return {}
  226|         return self._parse_trades(trades[-1], instrument)

### research.adapters.spine_signal_source:ProductionSpineSource._resolve_csv  (src/research/adapters/spine_signal_source.py:141-157)
  141|     def _resolve_csv(self, instrument: str) -> str:
  142|         uni = require_all(
  143|             require_section(self._cfg(), "universe", consumer=_CONSUMER),
  144|             ["data_dir", "pattern"],
  145|             section_name="universe", consumer=_CONSUMER,
  146|         )
  147|         data_dir = Path(uni["data_dir"])
  148|         pattern = uni["pattern"]
  149|         for p in sorted(data_dir.glob(pattern)):
  150|             if p.stem.split("_")[0] == instrument:
  151|                 return str(p)
  152|         # Convention fallback: data/<INSTRUMENT>_M15.csv
  153|         fallback = data_dir / f"{instrument}_M15.csv"
  154|         if fallback.exists():
  155|             return str(fallback)
  156|         raise FileNotFoundError(
  157|             f"ProductionSpineSource: no CSV for {instrument} under {data_dir}/{pattern}")

### research.adapters.spine_signal_source:ProductionSpineSource._parse_trades  (src/research/adapters/spine_signal_source.py:228-278)
  228|     def _parse_trades(self, path: Path, instrument: str) -> dict[int, SpineEntry]:
  229|         out: dict[int, SpineEntry] = {}
  230|         if not path.exists():
  231|             log.warning("ProductionSpineSource: no trades written for %s (%s)", instrument, path)
  232|             return out
  233|         # Which planned target defines the reward distance. The spine scales out (tp1=1R first
  234|         # target, tp2=2R full target); single-TP research can't replicate scale-out, so we pick
  235|         # one lens. Default tp2 keeps the spine in the same 2R regime as the toy hypotheses.
  236|         tp_col = require(
  237|             self._spine_block(), "tp_target", section_name="spine", consumer=_CONSUMER,
  238|         )
  239|         if tp_col not in ("tp1", "tp2"):
  240|             raise ValueError(
  241|                 f"ProductionSpineSource: spine.tp_target={tp_col!r} is not tp1 or tp2"
  242|             )
  243|         with open(path, newline="", encoding="utf-8") as f:
  244|             for row in csv.DictReader(f):
  245|                 try:
  246|                     direction = _normalize_direction(row["direction"])
  247|                 except KeyError:
  248|                     continue
  249|                 if direction is None:
  250|                     continue
  251|                 try:
  252|                     candle_idx = int(float(row["candle_idx"]))        # 1-based stream position
  253|                     entry = float(row["entry_raw"])
  254|                     sl = float(row["sl"])
  255|                     tp = float(row[tp_col])
  256|                 except (KeyError, ValueError):
  257|                     continue
  258|                 risk = abs(entry - sl)
  259|                 reward = abs(tp - entry)
  260|                 if risk <= 0.0 or reward <= 0.0:
  261|                     continue
  262|                 research_index = candle_idx - 1                        # see INDEX CONTRACT
  263|                 out[research_index] = SpineEntry(
  264|                     entry_index=research_index, entry=entry, direction=direction,
  265|                     risk_distance=risk, reward_distance=reward,
  266|                     timestamp=row.get("opened_at", ""),
  267|                     meta={
  268|                         "sl": sl, "tp_target": tp_col, "tp": tp,
  269|                         "tp1": _safe_float(row.get("tp1")),
  270|                         "tp2": _safe_float(row.get("tp2")),
  271|                         "backtest_exit_reason": row.get("exit_reason", ""),
  272|                         "backtest_pnl_rr_net": _safe_float(row.get("pnl_rr_net")),
  273|                         "risk_score": _safe_float(row.get("risk_score")),
  274|                         "session": row.get("session", ""),
  275|                     },
  276|                 )
  277|         log.info("ProductionSpineSource: %s -> %d spine entries", instrument, len(out))
  278|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- research.adapters.spine_signal_source:_normalize_direction  src/research/adapters/spine_signal_source.py:91  `def _normalize_direction(raw: str) -> str | None:`  - Map a TradeRecord.direction string (incl. enum repr like 'Direction.LONG') to long/short.
- research.adapters.spine_signal_source:_safe_float  src/research/adapters/spine_signal_source.py:281  `def _safe_float(v) -> float:`
TRIVIAL (omitted, <= 4 lines): ProductionSpineSource.entries, ProductionSpineSource._spine_block, ProductionSpineSource._cfg, _safe_name

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET B-0136 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0136 (tier B) - root research.adapters.structural_event_source:harvest
- Intended behaviour (spec):
  [research.adapters.structural_event_source] (authority: src/research/adapters/structural_event_source.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - structural_event_source.py — Phase E1 harvester: the full CRT structural-event population.
  - Runs ONE deterministic backtest (reusing the execution_planner_replay backtest runner) and parses the `{INSTR}_events.jsonl` STATE_TRANSITION stream into a `StructuralEvent` list, tracking episodes so each event carries its CONTINUATION direction (derived causally from the displacement candle body) and a `completed` flag (did the sweep's episode reach RETEST). Yields BOTH the completed sweep→displacement→retest population (the test) AND the sweep-only population (control D), plus the funnel counts. Measure-only, deterministic, no spine state run inline — pure artifact parse.
  - Direction & entry are NULL in the transition records, so: entry = the event candle's close (matched by TIMESTAMP to the CandleLoader stream, avoiding index-base ambiguity), continuation direction = the displacement candle's body sign (sweep-only uses the sweep candle's body sign = implied reversal).
  [research.indicators] (authority: src/research/indicators.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - indicators.py — small, dependency-light technical helpers for hypotheses/controls.
  - Pure stdlib, no lookahead: every helper consumes only the bars it is given (the past window up to and including the current bar). Hypotheses call these inside detect().
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): harvest -> atr -> _body_dir
- Called from: interpreters.point_and_figure:PointAndFigureInterpreter._observe, interpreters.reference:ConstantDirectionInterpreter._observe, interpreters.reference:MovingAverageCrossInterpreter._observe, interpreters.regime_observer:RegimeLabeler._trailing_atr, research.candle_state.encoder:CandleStateEncoder.encode
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.adapters.structural_event_source:harvest  (src/research/adapters/structural_event_source.py:44-120)
   44| def harvest(instrument: str, csv: str, out_root: Path, *, atr_period: int = 14):
   45|     """Return (events, funnel, candles). Runs one backtest, parses events.jsonl into StructuralEvents."""
   46|     from scripts.research.execution_planner_replay import _run_backtest, _norm_ts
   47|     from runtime.backtest_v2 import CandleLoader
   48| 
   49|     tel, _trd, _metrics = _run_backtest(instrument, csv, out_root / "_run" / instrument)
   50|     run_dir = Path(tel).parent
   51|     ev_files = sorted(run_dir.rglob(f"{instrument}_events.jsonl"), key=lambda p: p.stat().st_mtime)
   52|     if not ev_files:
   53|         ev_files = sorted(Path(tel).parents[1].rglob(f"{instrument}_events.jsonl"),
   54|                           key=lambda p: p.stat().st_mtime)
   55|     if not ev_files:
   56|         raise SystemExit(f"no {instrument}_events.jsonl under {run_dir}")
   57|     ev_path = ev_files[-1]
   58| 
   59|     candles = list(CandleLoader(csv, instrument).stream())
   60|     for i, c in enumerate(candles):
   61|         c.index = i
   62|     ts_map = {_norm_ts(str(c.timestamp)): i for i, c in enumerate(candles)}
   63| 
   64|     def _atr(i: int) -> float:
   65|         return _research_atr(candles[max(0, i - atr_period):i + 1], atr_period)
   66| 
   67|     events: list[StructuralEvent] = []
   68|     funnel: Counter = Counter()
   69|     pending_sweep = None     # (idx, entry, direction, atr) — current episode's sweep
   70|     disp_dir = None
   71|     reached_retest = False
   72| 
   73|     def _flush():
   74|         nonlocal pending_sweep
   75|         if pending_sweep is not None and not reached_retest:   # incomplete → sweep-only (control D)
   76|             events.append(StructuralEvent("SWEEP", *pending_sweep, completed=False))
   77|         pending_sweep = None
   78| 
   79|     # Only three of the nine columns are read, so a Parquet projection (when one exists)
   80|     # skips the polymorphic `metadata` blob entirely. Falls back to the JSONL source
   81|     # whenever no fresh projection is present -- same records either way.
   82|     for d in iter_records(ev_path, columns=["event", "state_to", "timestamp"]):
   83|         if d.get("event") != "STATE_TRANSITION":
   84|             continue
   85|         st = d.get("state_to")
   86|         if st == "EXECUTION":
   87|             funnel["execution"] += 1
   88|             continue
   89|         if st not in ("SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "RANGE"):
   90|             continue
   91|         if st == "RANGE":                         # episode end (reset)
   92|             _flush(); disp_dir = None; reached_retest = False
   93|             continue
   94|         idx = ts_map.get(_norm_ts(d.get("timestamp", "")))
   95|         if idx is None:
   96|             continue
   97|         if st == "SWEEP":
   98|             _flush()                              # close previous episode first
   99|             disp_dir = None; reached_retest = False
  100|             sdir = _body_dir(candles[idx])
  101|             pending_sweep = (idx, float(candles[idx].close), sdir, _atr(idx))
  102|             funnel["sweep"] += 1
  103|         elif st == "DISPLACEMENT":
  104|             disp_dir = _body_dir(candles[idx])
  105|             funnel["displacement"] += 1
  106|             events.append(StructuralEvent("DISPLACEMENT", idx, float(candles[idx].close),
  107|                                           disp_dir, _atr(idx), completed=False))
  108|         elif st == "EXPANSION":
  109|             funnel["expansion"] += 1
  110|             dd = disp_dir or _body_dir(candles[idx])
  111|             events.append(StructuralEvent("EXPANSION", idx, float(candles[idx].close),
  112|                                           dd, _atr(idx), completed=False))
  113|         elif st == "RETEST":
  114|             reached_retest = True
  115|             funnel["retest"] += 1
  116|             dd = disp_dir or _body_dir(candles[idx])
  117|             events.append(StructuralEvent("RETEST", idx, float(candles[idx].close),
  118|                                           dd, _atr(idx), completed=True))
  119|     _flush()
  120|     return events, dict(funnel), candles

### research.indicators:atr  (src/research/indicators.py:12-28)
   12| def atr(window: Sequence, period: int = 14) -> float:
   13|     """Average True Range over the last `period` bars of `window`.
   14| 
   15|     `window` is an ordered sequence of Candle-like bars (.high/.low/.close). Uses a
   16|     simple mean of true ranges (not Wilder smoothing) for determinism. Falls back to
   17|     whatever history is available if fewer than `period+1` bars exist; returns 0.0 if
   18|     it cannot be computed.
   19|     """
   20|     bars = list(window)
   21|     if len(bars) < 2:
   22|         return 0.0
   23|     trs: list[float] = []
   24|     lookback = bars[-(period + 1):] if len(bars) > period else bars
   25|     for prev, cur in zip(lookback[:-1], lookback[1:]):
   26|         hi, lo, pc = float(cur.high), float(cur.low), float(prev.close)
   27|         trs.append(max(hi - lo, abs(hi - pc), abs(lo - pc)))
   28|     return sum(trs) / len(trs) if trs else 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.execution_planner_replay:_run_backtest  scripts/research/execution_planner_replay.py:99  `def _run_backtest(`  - Run one deterministic backtest on the ACTIVE prod config; return (telemetry, trades_csv, metrics).
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- scripts.research.execution_planner_replay:_norm_ts  scripts/research/execution_planner_replay.py:95  `def _norm_ts(s: str) -> str:`
- utils.parquet_store:iter_records  src/utils/parquet_store.py:594  `def iter_records(`  - Stream records from *path*, preferring a FRESH Parquet projection.
TRIVIAL (omitted, <= 4 lines): _body_dir

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.stream[2]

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


============================== PACKET B-0137 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0137 (tier B) - root research.band_validation:BandSpec.__post_init__
- Intended behaviour (spec):
  [research.band_validation] (authority: src/research/band_validation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - band_validation.py — do candidate band thresholds correspond to STABLE BEHAVIORAL REGIMES?
  - WHY THIS EXISTS (user directive 2026-07-24) Quantile edges partition a continuous feature by FREQUENCY. Frequency is not meaning: a cut at the 20th percentile is arbitrary unless the market actually BEHAVES differently on either side. This module decides whether a candidate partition's semantic labels ("StrongBull" ...) are earned by behavior — before any ontology freeze. The existing volatility_regime terciles (0.33/0.66) were only ever certified for computational parity, never behaviorally; this does not repeat that.
  - THREE BEHAVIORAL BATTERIES (per candidate partition) 1. PERSISTENCE — do band labels persist (k-bar stickiness) far above an i.i.d.-shuffle null? A regime is temporally coherent; bar-to-bar flicker is not a regime. 2. TRANSITION — is the between-band transition matrix ADJACENCY-DOMINANT (ordered), i.e. the mean band-distance of transitions is smaller than a shuffle null? An ordered partition of a continuous process rarely jumps StrongBull->StrongBear. 3. FORWARD-RET — are per-band forward returns MONOTONE in band index, with adjacent-band CIs SEPARATED at each claimed boundary, and the orderin
  - AUTHORITY (§6.5 — read before citing) DESCRIPTIVE ONLY, Authority-Ladder Level <= 1. A PASS licenses the semantic LABEL (naming honesty) — it is NOT an economic-edge claim and grants NO trading/production authority. Whether a band carries tradeable edge is a separate question owned by the M4 qualification gate.
  - FORWARD RETURN IS DIRECTION-AGNOSTIC ATR-UNIT DRIFT (not forward_walk SL/TP) Bands are bar-level descriptions with no declared trade direction; simulating a directional trade would invent policy. We measure signed forward drift (close[t+h]-close[t])/ATR_abs[t] — the same rationale shape_statistics.py documents — from the RAW price path, never opportunities.jsonl (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BandSpec.__post_init__ -> prepare_fm030_series [i] -> PartitionVerdict.to_dict [i] -> BandValidationReport.to_dict [i]
- Called from: scripts.research.validate_fm030_bands:main

CODE (only these functions are under review; STUBS are context only)
### research.band_validation:BandSpec.__post_init__  (src/research/band_validation.py:59-66)
   59|     def __post_init__(self):
   60|         if list(self.edges) != sorted(self.edges) or len(set(self.edges)) != len(self.edges):
   61|             raise ValueError(f"{self.name}: edges must be strictly increasing/unique: {self.edges}")
   62|         if len(self.labels) != len(self.edges) + 1:
   63|             raise ValueError(
   64|                 f"{self.name}: need {len(self.edges) + 1} labels for {len(self.edges)} edges, "
   65|                 f"got {len(self.labels)}"
   66|             )

### research.band_validation:prepare_fm030_series  (src/research/band_validation.py:89-123)
   89| def prepare_fm030_series(raw, *, horizon: int):
   90|     """From an OHLCV frame, return (fm030_values, fwd_ret, years) aligned to pipeline rows.
   91| 
   92|     - fm030 = ema_spread/close (dimensionless, PIT — the bar's own value; parity-proven == FM-030).
   93|     - fwd_ret = (close[p+horizon]-close[p]) / ATR_abs[p] in ATR units (the forward OUTCOME; nan at
   94|       the tail or where ATR<=0). Direction-agnostic drift — never opportunities.jsonl (F-022).
   95|     - years = calendar year at each bar (for the cross-year stability battery).
   96|     The `_bv_pos` carried column joins pipeline rows back to raw positions (FeaturePipeline drops
   97|     ~78 warmup rows and resets the index — the same gotcha shape_statistics.py guards).
   98|     """
   99|     import numpy as _np
  100|     import pandas as _pd
  101|     from features.feature_pipeline import FeaturePipeline  # deferred: heavy import
  102| 
  103|     work = raw.reset_index(drop=True).copy()
  104|     n_raw = len(work)
  105|     work["_bv_pos"] = _np.arange(n_raw, dtype=_np.int64)
  106|     df, _vectors = FeaturePipeline(work).run()
  107|     if "_bv_pos" not in df.columns:
  108|         raise RuntimeError("_bv_pos did not survive FeaturePipeline.run() — refusing to guess join")
  109|     pos = df["_bv_pos"].to_numpy(dtype=_np.int64)
  110| 
  111|     close = df["close"].to_numpy(dtype=_np.float64)
  112|     fm030 = df["ema_spread"].to_numpy(dtype=_np.float64) / close
  113|     atr_abs = df["atr"].to_numpy(dtype=_np.float64) * close
  114|     raw_close = work["close"].to_numpy(dtype=_np.float64)
  115|     years = _pd.to_datetime(work["timestamp"]).dt.year.to_numpy()[pos]
  116| 
  117|     fwd = _np.full(len(pos), _np.nan, dtype=_np.float64)
  118|     for i in range(len(pos)):
  119|         p = int(pos[i])
  120|         a = atr_abs[i]
  121|         if a > 0.0 and p + horizon < n_raw:
  122|             fwd[i] = (raw_close[p + horizon] - raw_close[p]) / a
  123|     return fm030, fwd, years
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
TRIVIAL (omitted, <= 4 lines): PartitionVerdict.to_dict, BandValidationReport.to_dict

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


============================== PACKET B-0138 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0138 (tier B) - root research.band_validation:validate_partitions
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
  [research.band_validation] (authority: src/research/band_validation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - band_validation.py — do candidate band thresholds correspond to STABLE BEHAVIORAL REGIMES?
  - WHY THIS EXISTS (user directive 2026-07-24) Quantile edges partition a continuous feature by FREQUENCY. Frequency is not meaning: a cut at the 20th percentile is arbitrary unless the market actually BEHAVES differently on either side. This module decides whether a candidate partition's semantic labels ("StrongBull" ...) are earned by behavior — before any ontology freeze. The existing volatility_regime terciles (0.33/0.66) were only ever certified for computational parity, never behaviorally; this does not repeat that.
  - THREE BEHAVIORAL BATTERIES (per candidate partition) 1. PERSISTENCE — do band labels persist (k-bar stickiness) far above an i.i.d.-shuffle null? A regime is temporally coherent; bar-to-bar flicker is not a regime. 2. TRANSITION — is the between-band transition matrix ADJACENCY-DOMINANT (ordered), i.e. the mean band-distance of transitions is smaller than a shuffle null? An ordered partition of a continuous process rarely jumps StrongBull->StrongBear. 3. FORWARD-RET — are per-band forward returns MONOTONE in band index, with adjacent-band CIs SEPARATED at each claimed boundary, and the orderin
  - AUTHORITY (§6.5 — read before citing) DESCRIPTIVE ONLY, Authority-Ladder Level <= 1. A PASS licenses the semantic LABEL (naming honesty) — it is NOT an economic-edge claim and grants NO trading/production authority. Whether a band carries tradeable edge is a separate question owned by the M4 qualification gate.
  - FORWARD RETURN IS DIRECTION-AGNOSTIC ATR-UNIT DRIFT (not forward_walk SL/TP) Bands are bar-level descriptions with no declared trade direction; simulating a directional trade would invent policy. We measure signed forward drift (close[t+h]-close[t])/ATR_abs[t] — the same rationale shape_statistics.py documents — from the RAW price path, never opportunities.jsonl (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): transition_battery -> _trans_dist -> forward_return_battery [i] -> bootstrap_ci -> _spearman -> _rankdata
- Called from: research.band_validation:evaluate_partition, research.shape_statistics:_cell, scripts.research.crt_resolver_economic_comparison:compare

CODE (only these functions are under review; STUBS are context only)
### research.band_validation:transition_battery  (src/research/band_validation.py:216-232)
  216| def transition_battery(labels: Sequence[str | None], order: Sequence[str], *, n_perm: int,
  217|                        seed: int) -> dict:
  218|     """Real mean band-distance of transitions vs a shuffle null. Ordered/adjacency-dominant bands
  219|     have SMALLER mean distance than chance ⇒ p = P(null_dist <= real_dist) is low."""
  220|     codes = _codes(list(labels), order)
  221|     real_dist, adj_frac = _trans_dist(codes)
  222|     rng = np.random.default_rng(seed)
  223|     le = 0
  224|     null_dists = []
  225|     for _ in range(n_perm):
  226|         d, _a = _trans_dist(rng.permutation(codes))
  227|         null_dists.append(d)
  228|         if d <= real_dist:
  229|             le += 1
  230|     p = (le + 1) / (n_perm + 1)
  231|     return {"real_mean_distance": real_dist, "null_mean_distance": float(np.mean(null_dists)),
  232|             "adjacency_fraction": adj_frac, "p": p}

### research.band_validation:_trans_dist  (src/research/band_validation.py:164-171)
  164| def _trans_dist(codes: np.ndarray) -> tuple[float, float]:
  165|     """(mean |i-j| over consecutive labelled transitions, adjacency fraction |i-j|<=1)."""
  166|     a, b = codes[:-1], codes[1:]
  167|     valid = (a != -1) & (b != -1)
  168|     if not valid.any():
  169|         return float("nan"), float("nan")
  170|     dist = np.abs(a[valid] - b[valid])
  171|     return float(dist.mean()), float((dist <= 1).mean())

### research.band_validation:forward_return_battery  (src/research/band_validation.py:261-329)
  261| def forward_return_battery(labels: Sequence[str | None], fwd_ret: Sequence[float],
  262|                            years: Sequence[int], order: Sequence[str], *, ci, min_cell: int,
  263|                            rho_min: float, stab_min: float, seed: int) -> dict:
  264|     """Per-band forward-return mean + bootstrap CI; monotonicity in band index; adjacent-boundary
  265|     CI separation; and cross-year rank stability. All descriptive."""
  266|     lab = np.asarray(labels, dtype=object)
  267|     fr = np.asarray(fwd_ret, dtype=np.float64)
  268|     yr = np.asarray(years)
  269|     order = list(order)
  270| 
  271|     per_band: dict[str, dict] = {}
  272|     means_by_index: list[float] = []
  273|     usable_index: list[int] = []
  274|     for i, b in enumerate(order):
  275|         mask = np.array([lab[t] == b and np.isfinite(fr[t]) for t in range(len(lab))])
  276|         vals = fr[mask]
  277|         n = int(vals.size)
  278|         if n >= 1:
  279|             lo, hi = bootstrap_ci(vals, n_boot=ci.n_boot, alpha=ci.alpha,
  280|                                   seed=_seed_from_key(f"{seed}|{ci.seed}|{b}"))
  281|             mean = float(vals.mean())
  282|         else:
  283|             lo = hi = mean = float("nan")
  284|         per_band[b] = {"n": n, "insufficient": n < min_cell, "mean": mean, "ci_lo": lo, "ci_hi": hi}
  285|         if n >= min_cell:
  286|             means_by_index.append(mean)
  287|             usable_index.append(i)
  288| 
  289|     # monotonicity across usable bands (band index vs forward-return mean)
  290|     rho = _spearman(usable_index, means_by_index) if len(usable_index) >= 2 else float("nan")
  291|     monotonic_pass = bool(np.isfinite(rho) and rho >= rho_min)
  292| 
  293|     # adjacent-boundary CI separation (ascending: lower band CI-hi < higher band CI-lo)
  294|     boundaries = []
  295|     for i in range(len(order) - 1):
  296|         lo_b, hi_b = order[i], order[i + 1]
  297|         a, b = per_band[lo_b], per_band[hi_b]
  298|         if a["insufficient"] or b["insufficient"]:
  299|             sep = False
  300|             reason = "insufficient"
  301|         else:
  302|             sep = bool(a["ci_hi"] < b["ci_lo"])
  303|             reason = "separated" if sep else "ci_overlap"
  304|         boundaries.append({"between": (lo_b, hi_b), "edge_index": i, "separated": sep,
  305|                            "reason": reason})
  306|     supported_edges = [bd["edge_index"] for bd in boundaries if bd["separated"]]
  307| 
  308|     # cross-year stability: per-band mean per year, Spearman across bands
  309|     uniq_years = sorted(set(int(y) for y in yr.tolist()))
  310|     stability_rho = float("nan")
  311|     if len(uniq_years) >= 2:
  312|         ya, yb = uniq_years[0], uniq_years[-1]
  313|         def _year_means(y0):
  314|             out = []
  315|             for b in order:
  316|                 mask = np.array([lab[t] == b and np.isfinite(fr[t]) and int(yr[t]) == y0
  317|                                  for t in range(len(lab))])
  318|                 out.append(float(fr[mask].mean()) if mask.sum() >= min_cell else np.nan)
  319|             return out
  320|         ma, mb = _year_means(ya), _year_means(yb)
  321|         pairs = [(x, y) for x, y in zip(ma, mb) if np.isfinite(x) and np.isfinite(y)]
  322|         if len(pairs) >= 2:
  323|             stability_rho = _spearman([p[0] for p in pairs], [p[1] for p in pairs])
  324|     stability_pass = bool(np.isfinite(stability_rho) and stability_rho >= stab_min)
  325| 
  326|     return {"per_band": per_band, "spearman_rho": rho, "monotonic_pass": monotonic_pass,
  327|             "boundaries": boundaries, "supported_edges": supported_edges,
  328|             "stability_rho": stability_rho, "stability_pass": stability_pass,
  329|             "years": uniq_years}

### research.measurement.bootstrap:bootstrap_ci  (src/research/measurement/bootstrap.py:35-64)
   35| def bootstrap_ci(values, *, n_boot: int, alpha: float, seed: int) -> tuple[float, float]:
   36|     """Percentile bootstrap CI for the MEAN of ``values`` at central (1 - alpha) coverage.
   37| 
   38|     Returns ``(lo, hi)`` — the ``100*alpha/2`` and ``100*(1 - alpha/2)`` percentiles of the
   39|     bootstrap distribution of the resample mean (resampling with replacement, n draws per
   40|     resample). ``lo <= hi`` always.
   41| 
   42|     Memory-bounded: resamples are drawn one at a time (O(n) transient), so a 20k-sample cell at
   43|     n_boot=2000 stays cheap instead of materialising a 40M-element index matrix.
   44|     """
   45|     arr = np.asarray(values, dtype=np.float64).ravel()
   46|     n = arr.size
   47|     if n == 0:
   48|         raise ValueError("bootstrap_ci: values is empty")
   49|     if int(n_boot) <= 0:
   50|         raise ValueError(f"bootstrap_ci: n_boot must be positive, got {n_boot}")
   51|     if not (0.0 < float(alpha) < 1.0):
   52|         raise ValueError(f"bootstrap_ci: alpha must be in (0, 1), got {alpha}")
   53|     n_boot = int(n_boot)
   54|     if n == 1:
   55|         v = float(arr[0])
   56|         return (v, v)
   57| 
   58|     rng = np.random.default_rng(seed)
   59|     means = np.empty(n_boot, dtype=np.float64)
   60|     for b in range(n_boot):
   61|         means[b] = arr[rng.integers(0, n, size=n)].mean()
   62|     lo = float(np.percentile(means, 100.0 * (alpha / 2.0)))
   63|     hi = float(np.percentile(means, 100.0 * (1.0 - alpha / 2.0)))
   64|     return (lo, hi)

### research.band_validation:_spearman  (src/research/band_validation.py:250-258)
  250| def _spearman(x: Sequence[float], y: Sequence[float]) -> float:
  251|     x = np.asarray(x, dtype=np.float64)
  252|     y = np.asarray(y, dtype=np.float64)
  253|     if x.size < 2 or np.all(x == x[0]) or np.all(y == y[0]):
  254|         return float("nan")
  255|     rx, ry = _rankdata(x), _rankdata(y)
  256|     rx -= rx.mean(); ry -= ry.mean()
  257|     denom = float(np.sqrt(np.dot(rx, rx) * np.dot(ry, ry)))
  258|     return float(np.dot(rx, ry) / denom) if denom > 0 else float("nan")

### research.band_validation:_rankdata  (src/research/band_validation.py:237-247)
  237| def _rankdata(a: np.ndarray) -> np.ndarray:
  238|     """Average ranks (1-based), ties averaged."""
  239|     a = np.asarray(a, dtype=np.float64)
  240|     order = np.argsort(a, kind="mergesort")
  241|     ranks = np.empty(len(a), dtype=np.float64)
  242|     ranks[order] = np.arange(1, len(a) + 1, dtype=np.float64)
  243|     # average ties
  244|     _, inv, counts = np.unique(a, return_inverse=True, return_counts=True)
  245|     sums = np.zeros(len(counts))
  246|     np.add.at(sums, inv, ranks)
  247|     return (sums / counts)[inv]
STUBS (callees outside this flow - signature + first docstring line only)
- research.band_validation:_codes  src/research/band_validation.py:144  `def _codes(labels: Sequence[str | None], order: Sequence[str]) -> np.ndarray:`
- research.band_validation:_seed_from_key  src/research/band_validation.py:83  `def _seed_from_key(key: str) -> int:`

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


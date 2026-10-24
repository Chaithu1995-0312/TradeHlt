
============================== PACKET B-0157 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0157 (tier B) - root research.conditional_entropy_grid:horizon_pairs
- Intended behaviour (spec):
  [research.conditional_entropy_grid] (authority: src/research/conditional_entropy_grid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - conditional_entropy_grid.py — Phase B (B1): where, if anywhere, does next-direction become conditionally predictable?
  - MEASURE-ONLY, fully spine-free (candle-only proxies — no CRT/sweep/telemetry labels; that is B2). Generalises `process_diagnostics.direction_conditional_entropy` (vol-band only) to a configurable partition `session x vol-tercile x momentum-regime`, measured at multiple horizons, across instruments.
  - The inferential object is the PARTITION, not the cell (the key statistical discipline): * per cell we report H(sign r_{t+h} | cell), n, p_up -> EXPLANATORY (interpretation) * per (instrument, horizon) PARTITION we test the information gain IG = H(sign r_{t+h}) - H(sign r_{t+h} | partition) against a label-permutation null (shuffle the direction labels, preserving cell cardinalities), so adding cells cannot trivially "win" -> INFERENTIAL (p-value) The caller (driver) BH-corrects the partition p-values within each family (per-instrument vs pooled) and only then interprets cells inside significan
  - Pure & deterministic: numpy + stdlib, seeded permutations, no wall-clock, no spine import. Reuses the audited entropy primitive `process_diagnostics._conditional_entropy_bits`, the research ATR, and the same tercile cuts as `process_characterization`.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): horizon_pairs -> candidate_cells [i]
- Called from: scripts.research.phase_b_conditional_entropy:_economic_confirm, scripts.research.phase_b_conditional_entropy:main

CODE (only these functions are under review; STUBS are context only)
### research.conditional_entropy_grid:horizon_pairs  (src/research/conditional_entropy_grid.py:114-128)
  114| def horizon_pairs(feats: BarFeatures, horizon: int) -> tuple[list[str], np.ndarray, np.ndarray]:
  115|     """For a horizon h, return (cell_labels, up[int8], bar_index) over valid bars where the
  116|     next-h direction is defined: up = 1 iff close_{t+h} >= close_t."""
  117|     n = feats.closes.size
  118|     labels: list[str] = []
  119|     ups: list[int] = []
  120|     idx: list[int] = []
  121|     for t in range(feats.valid_from, n - horizon):
  122|         cell = feats.cells[t]
  123|         if not cell:
  124|             continue
  125|         labels.append(cell)
  126|         ups.append(1 if feats.closes[t + horizon] >= feats.closes[t] else 0)
  127|         idx.append(t)
  128|     return labels, np.asarray(ups, dtype=np.int64), np.asarray(idx, dtype=np.int64)

### research.conditional_entropy_grid:candidate_cells  (src/research/conditional_entropy_grid.py:232-237)
  232| def candidate_cells(stat: PartitionStat, *, min_n: int, dir_floor: float) -> list[CellStat]:
  233|     """Cells inside a (significant) partition worth interpreting: powered + directional."""
  234|     return sorted(
  235|         (c for c in stat.cells if c.n >= min_n and abs(c.p_up - 0.5) >= dir_floor),
  236|         key=lambda c: abs(c.p_up - 0.5), reverse=True,
  237|     )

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


============================== PACKET B-0158 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0158 (tier B) - root research.config:ResearchConfig.from_file
- Intended behaviour (spec):
  [research.config] (authority: src/research/config.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - config.py — ResearchConfig: the single source of truth for the research harness.
  - Loaded from configs/research/research_config.json. No tunable lives in Python. The config's SHA-256 (over its canonical JSON) is stamped into every EdgeReport so any result is reproducible and the M5 ledger can verify provenance trivially.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ResearchConfig.from_file -> ResearchConfig.from_dict -> ResearchConfig.sha256 [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.config:ResearchConfig.from_dict  (src/research/config.py:88-231)
   88|     def from_dict(cls, d: dict) -> "ResearchConfig":
   89|         harness = require_section(d, "harness", consumer=_CONSUMER)
   90|         fw = require_section(d, "forward_walk", consumer=_CONSUMER)
   91|         sig = require_section(d, "signal", consumer=_CONSUMER)
   92|         costs = require_section(d, "costs", consumer=_CONSUMER)
   93|         q = require_section(d, "qualification", consumer=_CONSUMER)
   94|         uni = require_section(d, "universe", consumer=_CONSUMER)
   95|         h = require_all(
   96|             harness, ["warmup", "window_size", "min_samples"],
   97|             section_name="harness", consumer=_CONSUMER,
   98|         )
   99|         fwk = require_all(
  100|             fw, ["max_forward", "trail_mult", "exit_model"],
  101|             section_name="forward_walk", consumer=_CONSUMER,
  102|         )
  103|         sg = require_all(
  104|             sig, ["apply_signal_defaults", "sl_atr_mult", "tp_atr_mult"],
  105|             section_name="signal", consumer=_CONSUMER,
  106|         )
  107|         ck = require_all(
  108|             costs, ["round_trip_bps", "cost_model"],
  109|             section_name="costs", consumer=_CONSUMER,
  110|         )
  111|         qk = require_all(q, _QUAL_KEYS, section_name="qualification", consumer=_CONSUMER)
  112|         uk = require_all(
  113|             uni, ["data_dir", "pattern", "instruments"],
  114|             section_name="universe", consumer=_CONSUMER,
  115|         )
  116|         job_kind = str(require(d, "job_kind", section_name="research", consumer=_CONSUMER))
  117| 
  118|         cost_model = str(ck["cost_model"])
  119|         meaningful = {
  120|             "harness": {
  121|                 "warmup": int(h["warmup"]),
  122|                 "window_size": int(h["window_size"]),
  123|                 "min_samples": int(h["min_samples"]),
  124|             },
  125|             "forward_walk": {
  126|                 "max_forward": int(fwk["max_forward"]),
  127|                 "trail_mult": float(fwk["trail_mult"]),
  128|                 "exit_model": str(fwk["exit_model"]),
  129|             },
  130|             "signal": {
  131|                 "apply_signal_defaults": bool(sg["apply_signal_defaults"]),
  132|                 "sl_atr_mult": float(sg["sl_atr_mult"]),
  133|                 "tp_atr_mult": float(sg["tp_atr_mult"]),
  134|             },
  135|             "costs": {
  136|                 "round_trip_bps": float(ck["round_trip_bps"]),
  137|                 "cost_model": cost_model,
  138|             },
  139|             "qualification": {
  140|                 "min_samples": int(qk["min_samples"]),
  141|                 "expectancy_min": float(qk["expectancy_min"]),
  142|                 "pf_min": float(qk["pf_min"]),
  143|                 "oos_split": float(qk["oos_split"]),
  144|                 "oos_retention_min": float(qk["oos_retention_min"]),
  145|                 "n_permutations": int(qk["n_permutations"]),
  146|                 "significance_alpha": float(qk["significance_alpha"]),
  147|             },
  148|             "universe": {
  149|                 "data_dir": str(uk["data_dir"]),
  150|                 "pattern": str(uk["pattern"]),
  151|                 "instruments": uk["instruments"],
  152|             },
  153|         }
  154|         # `entry_ttl` enters the canonical dict only when the JSON carries it.
  155|         # Absence is not a substituted integer (one-arg presence check).
  156|         if "entry_ttl" in fw:
  157|             meaningful["forward_walk"]["entry_ttl"] = int(fw["entry_ttl"])
  158| 
  159|         _valid_cost_models = {"flat_bps", "component_measured"}
  160|         if cost_model not in _valid_cost_models:
  161|             raise ValueError(
  162|                 f"ResearchConfig.cost_model={cost_model!r} is not one of "
  163|                 f"{sorted(_valid_cost_models)} (SEM-015: declare the cost model explicitly; "
  164|                 "an unrecognised value must never silently fall back to the flat haircut)."
  165|             )
  166| 
  167|         if "cost_model_manifest_path" in costs:
  168|             cost_model_manifest_path = costs["cost_model_manifest_path"]
  169|         else:
  170|             cost_model_manifest_path = None
  171|         if cost_model == "component_measured" and not cost_model_manifest_path:
  172|             raise ValueError(
  173|                 "ResearchConfig: cost_model='component_measured' requires "
  174|                 "costs.cost_model_manifest_path (the mt5_cost_calibration manifest to bind) "
  175|                 "— refusing to silently fall back to an unmeasured default."
  176|             )
  177|         if cost_model_manifest_path is not None:
  178|             meaningful["costs"]["cost_model_manifest_path"] = str(cost_model_manifest_path)
  179| 
  180|         window: dict | None = None
  181|         if "window" in d and d["window"] is not None:
  182|             window_raw = require_section(d, "window", consumer=_CONSUMER)
  183|             wk = require_all(
  184|                 window_raw, ["start", "end", "lead_in_bars", "tail_bars"],
  185|                 section_name="window", consumer=_CONSUMER,
  186|             )
  187|             window = {
  188|                 "start": str(wk["start"]),
  189|                 "end": str(wk["end"]),
  190|                 "lead_in_bars": int(wk["lead_in_bars"]),
  191|                 "tail_bars": int(wk["tail_bars"]),
  192|             }
  193|             meaningful["window"] = dict(window)
  194| 
  195|         _valid_job_kinds = {"threshold_search", "model_retrain", "unspecified"}
  196|         if job_kind not in _valid_job_kinds:
  197|             raise ValueError(
  198|                 f"ResearchConfig.job_kind={job_kind!r} is not one of {sorted(_valid_job_kinds)} "
  199|                 "(§5 rule 4: threshold search and model retrain are two separate research "
  200|                 "activities — declare exactly one)."
  201|             )
  202|         return cls(
  203|             warmup=meaningful["harness"]["warmup"],
  204|             window_size=meaningful["harness"]["window_size"],
  205|             min_samples=meaningful["harness"]["min_samples"],
  206|             max_forward=meaningful["forward_walk"]["max_forward"],
  207|             trail_mult=meaningful["forward_walk"]["trail_mult"],
  208|             exit_model=meaningful["forward_walk"]["exit_model"],
  209|             entry_ttl=meaningful["forward_walk"].get("entry_ttl"),
  210|             apply_signal_defaults=meaningful["signal"]["apply_signal_defaults"],
  211|             sl_atr_mult=meaningful["signal"]["sl_atr_mult"],
  212|             tp_atr_mult=meaningful["signal"]["tp_atr_mult"],
  213|             round_trip_bps=meaningful["costs"]["round_trip_bps"],
  214|             q_min_samples=meaningful["qualification"]["min_samples"],
  215|             q_expectancy_min=meaningful["qualification"]["expectancy_min"],
  216|             q_pf_min=meaningful["qualification"]["pf_min"],
  217|             q_oos_split=meaningful["qualification"]["oos_split"],
  218|             q_oos_retention_min=meaningful["qualification"]["oos_retention_min"],
  219|             q_n_permutations=meaningful["qualification"]["n_permutations"],
  220|             q_significance_alpha=meaningful["qualification"]["significance_alpha"],
  221|             data_dir=meaningful["universe"]["data_dir"],
  222|             pattern=meaningful["universe"]["pattern"],
  223|             instruments=meaningful["universe"]["instruments"],
  224|             _canonical=json.dumps(meaningful, sort_keys=True, separators=(",", ":")),
  225|             job_kind=job_kind,
  226|             cost_model=cost_model,
  227|             cost_model_manifest_path=(
  228|                 str(cost_model_manifest_path) if cost_model_manifest_path is not None else None
  229|             ),
  230|             window=window,
  231|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): ResearchConfig.from_file, ResearchConfig.sha256

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], cls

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


============================== PACKET B-0160 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0160 (tier B) - root research.controls.always_long:AlwaysLong.__init__
- Intended behaviour (spec):
  [research.controls.always_long] (authority: src/research/controls/always_long.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - always_long.py — the anti-drift control.
  - Answers the most dangerous question in crypto research: *does the apparent edge merely capture the market's structural upward drift?* In a bull market everything long looks smart. A candidate hypothesis must beat always-long in the qualification gate (M4) — so `PF 1.15` vs always-long `PF 1.14` correctly resolves to REJECT.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AlwaysLong.__init__ -> AlwaysLong.detect [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.controls.always_long:AlwaysLong.__init__  (src/research/controls/always_long.py:23-28)
   23|     def __init__(self, *, stride: int = 1, sl_atr_mult: float = 1.0,
   24|                  tp_atr_mult: float = 2.0, atr_period: int = 14):
   25|         self.stride = stride
   26|         self.sl_atr_mult = sl_atr_mult
   27|         self.tp_atr_mult = tp_atr_mult
   28|         self.atr_period = atr_period

### research.controls.always_long:AlwaysLong.detect  (src/research/controls/always_long.py:30-43)
   30|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   31|         bar = window[-1]
   32|         if self.stride > 1 and (bar.index % self.stride) != 0:
   33|             return []
   34|         a = atr(window, self.atr_period)
   35|         if a <= 0:
   36|             return []
   37|         return [Signal(
   38|             instrument=require(ctx, "instrument", section_name="bar_context",
   39|                                consumer="AlwaysLong"), timestamp=bar.timestamp,
   40|             entry_index=bar.index, direction="long", entry=float(bar.close),
   41|             sl_atr_mult=self.sl_atr_mult, tp_atr_mult=self.tp_atr_mult, atr=a,
   42|             meta={"control": "always_long"},
   43|         )]
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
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


============================== PACKET B-0161 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0161 (tier B) - root research.controls.random_baseline:RandomBaseline.__init__
- Intended behaviour (spec):
  [research.controls.random_baseline] (authority: src/research/controls/random_baseline.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - random_baseline.py — null controls: random entries.
  - Answers "does anything beat noise?" Two parametrized variants are registered: * uniform 50/50 long-short * biased 70/30 long (does a directional tilt alone explain an apparent edge?)
  - Direction is deterministic given (seed, instrument, entry_index) so runs are reproducible regardless of call order. A real hypothesis must beat these in the qualification gate (M4).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RandomBaseline.__init__ -> RandomBaseline.detect [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.controls.random_baseline:RandomBaseline.__init__  (src/research/controls/random_baseline.py:26-35)
   26|     def __init__(self, name: str = "random_uniform", long_prob: float = 0.5, *,
   27|                  seed: int = 42, stride: int = 1,
   28|                  sl_atr_mult: float = 1.0, tp_atr_mult: float = 2.0, atr_period: int = 14):
   29|         self.name = name
   30|         self.long_prob = long_prob
   31|         self.seed = seed
   32|         self.stride = stride
   33|         self.sl_atr_mult = sl_atr_mult
   34|         self.tp_atr_mult = tp_atr_mult
   35|         self.atr_period = atr_period

### research.controls.random_baseline:RandomBaseline.detect  (src/research/controls/random_baseline.py:37-53)
   37|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   38|         bar = window[-1]
   39|         if self.stride > 1 and (bar.index % self.stride) != 0:
   40|             return []
   41|         a = atr(window, self.atr_period)
   42|         if a <= 0:
   43|             return []
   44|         instrument = require(ctx, "instrument", section_name="bar_context",
   45|                              consumer="RandomBaseline")
   46|         rng = random.Random(f"{self.seed}:{instrument}:{bar.index}")
   47|         direction = "long" if rng.random() < self.long_prob else "short"
   48|         return [Signal(
   49|             instrument=instrument, timestamp=bar.timestamp, entry_index=bar.index,
   50|             direction=direction, entry=float(bar.close),
   51|             sl_atr_mult=self.sl_atr_mult, tp_atr_mult=self.tp_atr_mult, atr=a,
   52|             meta={"control": "random", "long_prob": self.long_prob},
   53|         )]
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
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


============================== PACKET B-0163 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0163 (tier B) - root research.timeframe_ladder.run:execute_timeframe
- Intended behaviour (spec):
  [research.costs] (authority: src/research/costs.py module docstring; F-025, F-035, F-082)
  - Flat conservative round-trip haircut for the falsification phase: entry 0.05% + exit 0.05% + slippage reserve 0.02% = 0.12% = 12 bps, applied symmetrically to every trade.
  - A model that slightly OVER-penalizes is preferred to one that under-estimates (it must not manufacture false edges).
  - forward_walk stays pure GROSS geometry; cost is converted to R units (cost_price / risk_distance) and subtracted so every gate qualifies on NET RR.
  - Measured per-instrument component costs (SEM-015 ComponentCostModel) are an additive, default-off alternative; the flat model must stay byte-identical when that is not selected (F-082).
  [research.timeframe_ladder.controls] (authority: src/research/timeframe_ladder/controls.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Pre-registered verdict, cluster bootstrap, and matched controls.
  - CONTINUE needs n_clusters >= 30. Below that the verdict is INSUFFICIENT and these functions must not be asked to publish a gate. They exist so the rule is tested on synthetic numbers before any corpus result is read.
  [research.timeframe_ladder.run] (authority: src/research/timeframe_ladder/run.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Program 12 Slice 2 runner. Research only.
  - The CLI writes ``ladder_bars.csv`` and declares its clock. This module does not call declare_in_process, admit_csv_path, or CandleLoader. It does not edit configs/production. Journal pnl_rr is not ladder y.
  - Below n_clusters 30 the returned report has no mean, no CI, and no expectancy.
  [research.timeframe_ladder.stop_floor] (authority: src/research/timeframe_ladder/stop_floor.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - 1.5×ATR stop floor for the research walker. Not an engine key.
  - Widens the stop only when the structural distance is strictly inside the floor, then rebuilds TP1/TP2 from the multipliers already on that trade.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): xau_measured_cost_model -> _f -> _event_prices [i] -> _index_for_timestamp [i] -> _side [i] -> apply_stop_floor [i] -> _side -> passive_drift_r [i]
- Called from: research.timeframe_ladder.controls:random_entry_means, research.timeframe_ladder.run:walk_journal, scripts.research.state_entry_walk:main, scripts.research.ultron_sem_r_shadow:main
KNOWN (already recorded - do NOT re-report these):
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-121: One-month XAUUSD H1/H4 ladder walked end to end and is INSUFFICIENT (0 clusters on both clocks)

CODE (only these functions are under review; STUBS are context only)
### research.costs:xau_measured_cost_model  (src/research/costs.py:347-362)
  347| def xau_measured_cost_model() -> ComponentCostModel:
  348|     """The F-082 measured XAUUSD broker calibration — the `_XAU_COST` literal that was
  349|     byte-identically duplicated in `research.mother_range.driver` and `research.sujan_crt.driver`.
  350|     A single shared instance so the two never silently diverge."""
  351|     return ComponentCostModel(
  352|         half_spread=0.045,
  353|         commission=0.040,
  354|         entry_slippage=0.090,
  355|         stop_slippage=0.090,
  356|         swap_long_per_night=None,
  357|         swap_short_per_night=None,
  358|         instrument="XAUUSD",
  359|         source="F-082 measured broker calibration; SEM-015 diagnostic net only",
  360|         status="MEASURED",
  361|         entry_slippage_basis=ENTRY_SLIP_PROXY_FROM_STOP,
  362|     )

### research.timeframe_ladder.run:_f  (src/research/timeframe_ladder/run.py:98-104)
   98| def _f(value: object) -> float | None:
   99|     if value is None or value == "":
  100|         return None
  101|     try:
  102|         return float(value)
  103|     except (TypeError, ValueError):
  104|         return None

### research.timeframe_ladder.run:_event_prices  (src/research/timeframe_ladder/run.py:150-167)
  150| def _event_prices(ev: dict) -> dict | None:
  151|     meta = ev.get("metadata")
  152|     if not isinstance(meta, dict):
  153|         return None
  154|     entry = _f(meta.get("price"))
  155|     sl = _f(meta.get("sl"))
  156|     tp1 = _f(meta.get("tp1"))
  157|     tp2 = _f(meta.get("tp2"))
  158|     if None in (entry, sl, tp1, tp2) or ev.get("candle_index") is None:
  159|         return None
  160|     return {
  161|         "entry": entry,
  162|         "sl": sl,
  163|         "tp1": tp1,
  164|         "tp2": tp2,
  165|         "entry_index": int(ev["candle_index"]),
  166|         "direction": meta.get("direction"),
  167|     }

### research.timeframe_ladder.run:_index_for_timestamp  (src/research/timeframe_ladder/run.py:142-147)
  142| def _index_for_timestamp(candles, opened_at: str) -> int | None:
  143|     text = str(opened_at).replace("T", " ")[:19]
  144|     for candle in candles:
  145|         if candle.timestamp.strftime("%Y-%m-%d %H:%M:%S") == text:
  146|             return int(candle.index)
  147|     return None

### research.timeframe_ladder.run:_side  (src/research/timeframe_ladder/run.py:89-95)
   89| def _side(direction: object) -> str:
   90|     name = str(direction or "").strip().lower()
   91|     if name in ("long", "buy"):
   92|         return "long"
   93|     if name in ("short", "sell"):
   94|         return "short"
   95|     raise ValueError(f"direction must be long or short, got {direction!r}")

### research.timeframe_ladder.stop_floor:apply_stop_floor  (src/research/timeframe_ladder/stop_floor.py:21-77)
   21| def apply_stop_floor(
   22|     entry: float,
   23|     sl: float,
   24|     tp1: float,
   25|     tp2: float,
   26|     atr: float,
   27|     direction: str,
   28| ) -> dict:
   29|     """Return the primary-arm prices. `floored` is false when the stop already clears."""
   30|     side = _side(direction)
   31|     entry = float(entry)
   32|     sl = float(sl)
   33|     tp1 = float(tp1)
   34|     tp2 = float(tp2)
   35|     atr = float(atr)
   36|     risk = abs(entry - sl)
   37|     if atr <= 0:
   38|         raise ValueError(f"apply_stop_floor: atr must be positive, got {atr}")
   39|     if risk <= 0:
   40|         raise ValueError(f"apply_stop_floor: risk distance must be positive, got {risk}")
   41|     floor = FLOOR_ATR_MULT * atr
   42|     tp1_mult = abs(tp1 - entry) / risk
   43|     tp2_mult = abs(tp2 - entry) / risk
   44|     if risk >= floor:
   45|         return {
   46|             "entry": entry,
   47|             "sl": sl,
   48|             "tp1": tp1,
   49|             "tp2": tp2,
   50|             "risk": risk,
   51|             "atr": atr,
   52|             "floored": False,
   53|             "tp1_mult": tp1_mult,
   54|             "tp2_mult": tp2_mult,
   55|             "direction": side,
   56|         }
   57|     new_risk = floor
   58|     if side == "long":
   59|         new_sl = entry - new_risk
   60|         new_tp1 = entry + tp1_mult * new_risk
   61|         new_tp2 = entry + tp2_mult * new_risk
   62|     else:
   63|         new_sl = entry + new_risk
   64|         new_tp1 = entry - tp1_mult * new_risk
   65|         new_tp2 = entry - tp2_mult * new_risk
   66|     return {
   67|         "entry": entry,
   68|         "sl": new_sl,
   69|         "tp1": new_tp1,
   70|         "tp2": new_tp2,
   71|         "risk": new_risk,
   72|         "atr": atr,
   73|         "floored": True,
   74|         "tp1_mult": tp1_mult,
   75|         "tp2_mult": tp2_mult,
   76|         "direction": side,
   77|     }

### research.timeframe_ladder.stop_floor:_side  (src/research/timeframe_ladder/stop_floor.py:12-18)
   12| def _side(direction: str) -> str:
   13|     name = str(direction).strip().lower()
   14|     if name in ("long", "buy"):
   15|         return "long"
   16|     if name in ("short", "sell"):
   17|         return "short"
   18|     raise ValueError(f"direction must be long or short, got {direction!r}")

### research.timeframe_ladder.controls:passive_drift_r  (src/research/timeframe_ladder/controls.py:58-73)
   58| def passive_drift_r(entry: float, mark: float, risk: float, direction: str) -> float:
   59|     """Close-to-close drift over the holding window, in the trade's R units.
   60| 
   61|     This is the beta control: same entry, same exit bar, same risk distance,
   62|     no stop and no target. Direction is the passive book's direction.
   63|     """
   64|     if risk <= 0:
   65|         raise ValueError(f"passive_drift_r: risk must be positive, got {risk}")
   66|     side = str(direction).strip().lower()
   67|     if side in ("long", "buy"):
   68|         signed = float(mark) - float(entry)
   69|     elif side in ("short", "sell"):
   70|         signed = float(entry) - float(mark)
   71|     else:
   72|         raise ValueError(f"direction must be long or short, got {direction!r}")
   73|     return signed / float(risk)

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


============================== PACKET B-0164 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0164 (tier B) - root research.cross_family_join:build_alias_map_from_preexisting
- Intended behaviour (spec):
  [research.cross_family_join] (authority: src/research/cross_family_join.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Pure cross-family join helpers (layer-trace / interpreter / opportunity).
  - DRAFT support for docs/implementation_plan/cross-family-run-join.md.
  - - Primary key: recorded run_id (exact string match, or via alias_map). - Secondary key: (instrument, bar_ts) with per-family field aliases. - F-101: never invent equality by clock arithmetic; alias_map must be recorded evidence (e.g. layer_trace.preexisting_run_ids values), not recomputed timestamps.
  - No I/O. No economic claims. Does not mutate family trace_id meanings.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_alias_map_from_preexisting -> layer_trace_bar_key [i] -> interpreter_bar_key [i] -> _as_dt -> opportunity_bar_key [i] -> join_on_instrument_bar [i] -> index_by_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.cross_family_join:build_alias_map_from_preexisting  (src/research/cross_family_join.py:51-64)
   51| def build_alias_map_from_preexisting(preexisting_run_ids: Mapping[str, Any]) -> dict[str, str]:
   52|     """Invert layer_trace.preexisting_run_ids into alias -> preferred.
   53| 
   54|     Preferred = the layer_trace emitter run_id must be supplied by the caller separately;
   55|     this helper only returns {alias_value: alias_value} identity pairs so tests can
   56|     extend with preferred. For join tests we treat every recorded value as joinable
   57|     to every other when grouped under one preferred key by the caller.
   58|     """
   59|     out: dict[str, str] = {}
   60|     for _src, val in (preexisting_run_ids or {}).items():
   61|         s = str(val).strip()
   62|         if s:
   63|             out[s] = s
   64|     return out

### research.cross_family_join:_as_dt  (src/research/cross_family_join.py:18-27)
   18| def _as_dt(value: Any) -> datetime:
   19|     if isinstance(value, datetime):
   20|         return value
   21|     if value is None:
   22|         raise ValueError("bar timestamp is None")
   23|     s = str(value)
   24|     # Accept ISO-8601; strip trailing Z
   25|     if s.endswith("Z"):
   26|         s = s[:-1] + "+00:00"
   27|     return datetime.fromisoformat(s)

### research.cross_family_join:join_on_instrument_bar  (src/research/cross_family_join.py:128-144)
  128| def join_on_instrument_bar(
  129|     left: Sequence[Mapping[str, Any]],
  130|     right: Sequence[Mapping[str, Any]],
  131|     *,
  132|     left_key_fn,
  133|     right_key_fn,
  134| ) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
  135|     """Secondary join: (instrument, bar timestamp) with family-specific key functions."""
  136|     right_idx = index_by_bar(right, key_fn=right_key_fn)
  137|     pairs: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
  138|     for lrow in left:
  139|         key = left_key_fn(lrow)
  140|         if not key[0]:
  141|             continue
  142|         for rrow in right_idx.get(key, []):
  143|             pairs.append((lrow, rrow))
  144|     return pairs

### research.cross_family_join:index_by_bar  (src/research/cross_family_join.py:94-105)
   94| def index_by_bar(
   95|     rows: Iterable[Mapping[str, Any]],
   96|     *,
   97|     key_fn,
   98| ) -> dict[tuple[str, datetime], list[Mapping[str, Any]]]:
   99|     out: dict[tuple[str, datetime], list[Mapping[str, Any]]] = {}
  100|     for row in rows:
  101|         inst, ts = key_fn(row)
  102|         if not inst:
  103|             continue
  104|         out.setdefault((inst, ts), []).append(row)
  105|     return out
TRIVIAL (omitted, <= 4 lines): layer_trace_bar_key, interpreter_bar_key, opportunity_bar_key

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


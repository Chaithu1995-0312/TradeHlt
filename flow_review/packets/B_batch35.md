
============================== PACKET B-0316 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0316 (tier B) - root research.probes.costs_path:load_cost_model
- Intended behaviour (spec):
  [research.probes.costs_path] (authority: src/research/probes/costs_path.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-015 cost + TIMEOUT net-R path shared by economic probes.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_cost_model
- Called from: scripts.analysis.all_states_economic_probe:main, scripts.analysis.all_states_persistence_probe:main, scripts.analysis.sweep_conditional_magnitude_probe:main, scripts.analysis.sweep_structure_economic_probe:load_cost_model

CODE (only these functions are under review; STUBS are context only)
### research.probes.costs_path:load_cost_model  (src/research/probes/costs_path.py:18-26)
   18| def load_cost_model(
   19|     manifest_path: Path | None = None,
   20|     instrument: str = "XAUUSD",
   21| ) -> ComponentCostModel:
   22|     path = Path(manifest_path) if manifest_path is not None else DEFAULT_MANIFEST_PATH
   23|     manifest = json.loads(path.read_text(encoding="utf-8"))
   24|     return ComponentCostModel.from_manifest(
   25|         manifest, instrument=instrument, source=f"{path.name}",
   26|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.costs:ComponentCostModel.from_manifest  src/research/costs.py:152  `def from_manifest(cls, manifest: dict, *, instrument: str, source: str) -> "ComponentCostModel":`  - Build from an `mt5_cost_calibration` manifest dict.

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


============================== PACKET B-0317 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0317 (tier B) - root research.probes.excursion:excursion
- Intended behaviour (spec):
  [research.probes.excursion] (authority: src/research/probes/excursion.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Uncapped ATR excursion via governed forward_walk (from p001 probe).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): excursion -> Bar.__init__
- Called from: scripts.analysis.build_decision_atlas:build, scripts.analysis.p001_excursion_probe:episode_inventory, scripts.analysis.p001_excursion_probe:main, scripts.analysis.phase1_shadow_create_economic_census:_mfe_mae

CODE (only these functions are under review; STUBS are context only)
### research.probes.excursion:excursion  (src/research/probes/excursion.py:21-61)
   21| def excursion(corpus: list[dict], i: int, atr: float, horizon: int) -> Optional[dict]:
   22|     """Uncapped (up, down) excursion in ATR units over bars i+1 .. i+horizon.
   23| 
   24|     Returns None when the window is truncated by corpus end (reported, never silently short).
   25|     """
   26|     future = corpus[i + 1: i + 1 + horizon]
   27|     if len(future) < horizon:
   28|         return None
   29|     entry = corpus[i + 1]["open"]
   30| 
   31|     sig = Signal(
   32|         instrument="XAUUSD", timestamp=corpus[i]["ts"], entry_index=i, direction="long",
   33|         entry=entry, sl_atr_mult=UNREACHABLE_ATR_MULT, tp_atr_mult=UNREACHABLE_ATR_MULT, atr=atr,
   34|     )
   35|     bars = [Bar(b["high"], b["low"], b["close"], b["index"]) for b in future]
   36|     oc = forward_walk(sig, bars, max_forward=horizon, exit_model="intrabar_fixed")
   37|     if oc.outcome != "TIMEOUT":
   38|         raise AssertionError(
   39|             f"forward_walk exited ({oc.outcome}) despite unreachable barriers at bar {i} -- the "
   40|             "excursion object is not what this probe declares. Refusing to report."
   41|         )
   42| 
   43|     # Independent naive twin (F-088 certification pattern): a private max/min, computed without
   44|     # the kernel, must agree to 1e-10 or the reuse is not the object it claims to be.
   45|     twin_up = max(b["high"] for b in future) - entry
   46|     twin_down = entry - min(b["low"] for b in future)
   47|     if abs(oc.mfe - twin_up) > 1e-10 or abs(-oc.mae - twin_down) > 1e-10:
   48|         raise AssertionError(
   49|             f"twin certification FAILED at bar {i}: kernel up={oc.mfe} down={-oc.mae} vs "
   50|             f"naive up={twin_up} down={twin_down}"
   51|         )
   52| 
   53|     spans_gap = any(
   54|         future[k + 1]["ts"] - future[k]["ts"] > GAP_THRESHOLD for k in range(len(future) - 1)
   55|     ) or (future[0]["ts"] - corpus[i]["ts"] > GAP_THRESHOLD)
   56| 
   57|     return {
   58|         "up": oc.mfe / atr,
   59|         "down": twin_down / atr,
   60|         "spans_gap": spans_gap,
   61|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): Bar.__init__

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


============================== PACKET B-0318 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0318 (tier B) - root research.probes.governance:assert_no_claim_keys
- Intended behaviour (spec):
  [research.probes.governance] (authority: src/research/probes/governance.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Probe artifact governance helpers.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_no_claim_keys
- Called from: scripts.analysis.all_states_economic_probe:main, scripts.analysis.build_decision_atlas:main, scripts.analysis.p001_excursion_probe:main, scripts.analysis.phase1_resolver_replay_evidence:main, scripts.analysis.phase1_resolver_replay_sample_acquisition:main

CODE (only these functions are under review; STUBS are context only)
### research.probes.governance:assert_no_claim_keys  (src/research/probes/governance.py:9-18)
    9| def assert_no_claim_keys(obj: Any, path: str = "") -> None:
   10|     """A number that does not exist cannot be quoted. Enforce that mechanically."""
   11|     if isinstance(obj, dict):
   12|         for k, v in obj.items():
   13|             if k.lower() in FORBIDDEN_KEYS:
   14|                 raise AssertionError(f"forbidden claim key '{k}' at {path}")
   15|             assert_no_claim_keys(v, f"{path}/{k}")
   16|     elif isinstance(obj, list):
   17|         for j, v in enumerate(obj):
   18|             assert_no_claim_keys(v, f"{path}[{j}]")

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


============================== PACKET B-0319 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0319 (tier B) - root research.probes.persistence:walk_episode_chain
- Intended behaviour (spec):
  [research.probes.persistence] (authority: src/research/probes/persistence.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Episode-chain persistence helpers shared by sweep/state probes.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): walk_episode_chain
- Called from: scripts.analysis.all_states_persistence_probe:verify_matches_sweep_specific, scripts.analysis.sweep_conditional_magnitude_probe:main, scripts.analysis.sweep_state_persistence_probe:main

CODE (only these functions are under review; STUBS are context only)
### research.probes.persistence:walk_episode_chain  (src/research/probes/persistence.py:5-35)
    5| def walk_episode_chain(episodes: list[dict], start_k: int, horizon: int) -> dict:
    6|     """episodes[start_k] is the SWEEP episode itself. Walk forward summing `bars`."""
    7|     cum = 0
    8|     lag_disp = lag_exp = lag_range = None
    9|     k = start_k + 1
   10|     n = len(episodes)
   11|     while k < n and cum < horizon:
   12|         ep = episodes[k]
   13|         cum += ep["bars"]
   14|         if lag_disp is None and ep["state"] == "DISPLACEMENT":
   15|             lag_disp = cum
   16|         elif lag_disp is not None and lag_exp is None and ep["state"] == "EXPANSION":
   17|             lag_exp = cum
   18|         if ep["state"] == "RANGE":
   19|             lag_range = cum
   20|             break  # BOUNDARY: stop here, never walk past a RANGE episode.
   21|         if ep.get("right_censored"):
   22|             break
   23|         k += 1
   24|     reached_progress = lag_disp is not None
   25|     return {
   26|         "reached_displacement": lag_disp is not None and lag_disp <= horizon,
   27|         "lag_to_displacement": lag_disp if (lag_disp is not None and lag_disp <= horizon) else None,
   28|         "reached_expansion": lag_exp is not None and lag_exp <= horizon,
   29|         "lag_to_expansion": lag_exp if (lag_exp is not None and lag_exp <= horizon) else None,
   30|         "reverted_never_progressed": (lag_range is not None and lag_range <= horizon
   31|                                        and not reached_progress),
   32|         "lag_to_reversion": (lag_range if (lag_range is not None and lag_range <= horizon
   33|                                             and not reached_progress) else None),
   34|         "right_censored_in_window": k < n and bool(episodes[k].get("right_censored")) and cum <= horizon,
   35|     }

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


============================== PACKET B-0320 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0320 (tier B) - root research.probes.phase1_replay:_dir_to_long_short
- Intended behaviour (spec):
  [research.probes.phase1_replay] (authority: src/research/probes/phase1_replay.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Phase-1 resolver replay helpers shared by evidence + sample_acquisition CLIs.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _dir_to_long_short -> _tb_to_long_short [i] -> _load_trend_bias_by_ts [i] -> _normalize_ts [i] -> _call_case [i] -> run_shadow_collapse_replay [i] -> _install_collapse_capture
- Called from: scripts.analysis.phase1_resolver_replay_sample_acquisition:_pool_and_score, scripts.analysis.phase1_resolver_replay_sample_acquisition:_score_instrument

CODE (only these functions are under review; STUBS are context only)
### research.probes.phase1_replay:_dir_to_long_short  (src/research/probes/phase1_replay.py:55-64)
   55| def _dir_to_long_short(d: Any) -> Optional[str]:
   56|     if d is None:
   57|         return None
   58|     name = d.name if hasattr(d, "name") else str(d)
   59|     name = name.upper()
   60|     if name in ("LONG", "1", "+1"):
   61|         return "LONG"
   62|     if name in ("SHORT", "-1"):
   63|         return "SHORT"
   64|     return None

### research.probes.phase1_replay:_tb_to_long_short  (src/research/probes/phase1_replay.py:67-78)
   67| def _tb_to_long_short(tb: Any) -> Optional[str]:
   68|     try:
   69|         v = float(tb)
   70|     except (TypeError, ValueError):
   71|         return None
   72|     if math.isnan(v):
   73|         return None
   74|     if v > 0:
   75|         return "LONG"
   76|     if v < 0:
   77|         return "SHORT"
   78|     return None

### research.probes.phase1_replay:_load_trend_bias_by_ts  (src/research/probes/phase1_replay.py:118-138)
  118| def _load_trend_bias_by_ts(bar_matrix_path: Path):
  119|     import pyarrow.parquet as pq
  120| 
  121|     if not bar_matrix_path.is_file():
  122|         raise FileNotFoundError(
  123|             f"Phase-1 trend_bias source missing: {bar_matrix_path} "
  124|             "(required for Resolver-TrendBias; do not invent substitutes)"
  125|         )
  126|     table = pq.read_table(bar_matrix_path, columns=["timestamp", "trend_bias", "atr_abs"])
  127|     out: dict[str, float] = {}
  128|     atr_by_ts: dict[str, float] = {}
  129|     for row in table.to_pylist():
  130|         ts = row["timestamp"]
  131|         if hasattr(ts, "strftime"):
  132|             key = ts.strftime("%Y-%m-%d %H:%M:%S")
  133|         else:
  134|             key = str(ts).replace("T", " ").split(".")[0]
  135|         out[key] = float(row["trend_bias"]) if row["trend_bias"] is not None else 0.0
  136|         if row.get("atr_abs"):
  137|             atr_by_ts[key] = float(row["atr_abs"])
  138|     return out, atr_by_ts

### research.probes.phase1_replay:_normalize_ts  (src/research/probes/phase1_replay.py:141-149)
  141| def _normalize_ts(ts: str) -> str:
  142|     s = str(ts).replace("T", " ").strip()
  143|     if "." in s:
  144|         s = s.split(".")[0]
  145|     if "+" in s:
  146|         s = s.split("+")[0].strip()
  147|     if s.endswith("Z"):
  148|         s = s[:-1].strip()
  149|     return s

### research.probes.phase1_replay:_call_case  (src/research/probes/phase1_replay.py:152-186)
  152| def _call_case(mem: dict, tb: dict, al: dict) -> dict:
  153|     """Cases A–D on expectancy only (standing contract). None expectancy → treat as not > control."""
  154|     e_m = mem.get("expectancy")
  155|     e_t = tb.get("expectancy")
  156|     e_c = al.get("expectancy")
  157|     if e_c is None:
  158|         return {
  159|             "case": "D",
  160|             "reason": "Always-Long expectancy unavailable; cannot adjudicate A–C → Case D by null-control rule.",
  161|             "rubric": CASES_RUBRIC["D"],
  162|         }
  163|     mem_beats = e_m is not None and e_m > e_c
  164|     tb_beats = e_t is not None and e_t > e_c
  165|     if mem_beats and not tb_beats:
  166|         case = "A"
  167|     elif tb_beats and not mem_beats:
  168|         case = "B"
  169|     elif mem_beats and tb_beats:
  170|         case = "C"
  171|     else:
  172|         case = "D"
  173|     return {
  174|         "case": case,
  175|         "memory_expectancy": e_m,
  176|         "trendbias_expectancy": e_t,
  177|         "always_long_expectancy": e_c,
  178|         "memory_beats_control": mem_beats,
  179|         "trendbias_beats_control": tb_beats,
  180|         "rubric": CASES_RUBRIC[case],
  181|         "note": (
  182|             "Case call is interpretive only on this frozen object. "
  183|             "economic_claims_allowed=false. No promotion. "
  184|             "Engine-Atlas is a fourth directional source on the scoreboard, not a Case letter."
  185|         ),
  186|     }

### research.probes.phase1_replay:run_shadow_collapse_replay  (src/research/probes/phase1_replay.py:189-207)
  189| def run_shadow_collapse_replay(csv_path: Path, instrument: str, output_dir: Path) -> list[dict]:
  190|     """ENGINE StateMachine SHADOW→EXP capture. Different object from resolver SHADOW→EXP."""
  191|     _Capture.collapses = []
  192|     restore = _install_collapse_capture()
  193|     try:
  194|         crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
  195|         cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  196|         cfg.instrument = instrument
  197|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
  198|         loader = CandleLoader(str(csv_path), instrument)
  199|         runner = BacktestRunner(
  200|             cfg,
  201|             csv_path=str(csv_path),
  202|             overrides={"diagnostic": "phase1_resolver_replay_evidence"},
  203|         )
  204|         runner.run(loader.stream(), loader.count(), str(output_dir / "bt_run"))
  205|     finally:
  206|         restore()
  207|     return list(_Capture.collapses)

### research.probes.phase1_replay:_install_collapse_capture  (src/research/probes/phase1_replay.py:81-115)
   81| def _install_collapse_capture():
   82|     """Capture pending_displacement_dir at ENGINE SHADOW→EXP collapse.
   83| 
   84|     Kept for sample_acquisition.py. This is NOT the frozen four-arm resolver object.
   85|     """
   86|     orig = StateMachine.try_shadow_pending_to_expansion
   87| 
   88|     def patched(self, state, candle, ev_logger=None):
   89|         pending_dir = state.pending_displacement_dir
   90|         pending_formed = state.pending_displacement_formed_idx
   91|         pending_src = state.pending_displacement_source_htf
   92|         atr_abs = getattr(state, "atr_abs", None)
   93|         ok = orig(self, state, candle, ev_logger)
   94|         if ok:
   95|             _Capture.collapses.append(
   96|                 {
   97|                     "candle_index": int(candle.index),
   98|                     "timestamp": str(getattr(candle, "timestamp", "")),
   99|                     "pending_displacement_dir": (
  100|                         pending_dir.name if pending_dir is not None else "NONE"
  101|                     ),
  102|                     "pending_displacement_formed_idx": pending_formed,
  103|                     "pending_displacement_source_htf": pending_src or None,
  104|                     "atr_abs": float(atr_abs) if atr_abs else None,
  105|                     "action": "SHADOW_EXPANSION_CONFIRMED",
  106|                 }
  107|             )
  108|         return ok
  109| 
  110|     StateMachine.try_shadow_pending_to_expansion = patched
  111| 
  112|     def restore():
  113|         StateMachine.try_shadow_pending_to_expansion = orig
  114| 
  115|     return restore
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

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


============================== PACKET B-0321 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0321 (tier B) - root research.probes.phase1_replay:net_r
- Intended behaviour (spec):
  [research.probes.costs_path] (authority: src/research/probes/costs_path.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-015 cost + TIMEOUT net-R path shared by economic probes.
  [research.probes.horizon] (authority: src/research/probes/horizon.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Hold-to-horizon gross R scoring shared by economic probes.
  [research.probes.phase1_replay] (authority: src/research/probes/phase1_replay.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Phase-1 resolver replay helpers shared by evidence + sample_acquisition CLIs.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): net_r -> net_r -> close_at_horizon
- Called from: scripts.analysis.all_states_economic_probe:main, scripts.analysis.all_states_persistence_probe:main, scripts.analysis.phase1_resolver_replay_evidence:_net_r, scripts.analysis.phase1_shadow_create_economic_census:_net, scripts.analysis.sweep_conditional_magnitude_probe:main

CODE (only these functions are under review; STUBS are context only)
### research.probes.costs_path:net_r  (src/research/probes/costs_path.py:29-42)
   29| def net_r(
   30|     corpus: list[dict],
   31|     bar_index: int,
   32|     direction: str,
   33|     atr: float,
   34|     cost_model: ComponentCostModel,
   35|     horizon: int,
   36| ) -> Optional[float]:
   37|     gross = close_at_horizon(corpus, bar_index, direction, atr, horizon)
   38|     if gross is None:
   39|         return None
   40|     side = "long" if direction == "LONG" else "short"
   41|     cost_r = cost_model.cost_price(exit_kind="TIMEOUT", direction=side, nights_held=0) / atr
   42|     return gross - cost_r

### research.probes.horizon:close_at_horizon  (src/research/probes/horizon.py:7-21)
    7| def close_at_horizon(
    8|     corpus: list[dict],
    9|     bar_index: int,
   10|     direction: str,
   11|     atr: float,
   12|     horizon: int,
   13| ) -> Optional[float]:
   14|     """gross_R for a hold-to-horizon, no-TP/SL object. None if the window is truncated."""
   15|     future = corpus[bar_index + 1: bar_index + 1 + horizon]
   16|     if len(future) < horizon:
   17|         return None
   18|     entry = corpus[bar_index + 1]["open"]
   19|     exit_price = future[-1]["close"]
   20|     sign = 1.0 if direction == "LONG" else -1.0
   21|     return sign * (exit_price - entry) / atr
STUBS (callees outside this flow - signature + first docstring line only)
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.
TRIVIAL (omitted, <= 4 lines): net_r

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


EPIC-86 TIER D batch 72 (wave D2): 8 flows, ~1296 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0226 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0226 (tier D) - root scripts.analysis.xauusd_excel_feature_state_trace:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): replay_crt -> _plain -> _bar_record -> planned_entry_sl_tp -> walk_plan_outcome -> run_gate_overlay [i] -> _merge_engine_config -> run_xy_research [i]
- Called from: scripts.analysis.xauusd_excel_feature_state_trace:main, scripts.analysis.xauusd_excel_feature_state_trace:write_outputs

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_excel_feature_state_trace:replay_crt  (scripts/analysis/xauusd_excel_feature_state_trace.py:257-313)
  257| def replay_crt(
  258|     candles: list[Candle],
  259|     instrument: str,
  260|     *,
  261|     htf_bars: int = 4,
  262|     crt_cfg: Any = None,
  263| ) -> tuple[list[dict[str, Any]], Any]:
  264|     """Replay CRTEngine bar by bar; return one record per bar (index-aligned)."""
  265|     if crt_cfg is None:
  266|         crt_cfg = load_prod_config_from_registry(get_active_version(), instrument)
  267|     engine = CRTEngine.from_production(crt_cfg)
  268|     htf = HTFBuilder(htf_bars, instrument)
  269|     initialized = False
  270| 
  271|     # Capture ev_log events and attach them to the bar they fired on.
  272|     per_bar_events: dict[int, list[dict[str, Any]]] = {}
  273|     current_index = {"i": -1}
  274|     orig_record = engine.ev_log.record
  275| 
  276|     def record(event, candle, **kwargs):  # type: ignore[no-untyped-def]
  277|         per_bar_events.setdefault(current_index["i"], []).append(
  278|             {
  279|                 "event": str(getattr(event, "name", event)),
  280|                 "reason": kwargs.get("reason"),
  281|                 "direction": _plain(kwargs.get("direction")),
  282|                 "price": kwargs.get("price"),
  283|                 "metadata": _plain(kwargs.get("metadata")),
  284|             }
  285|         )
  286|         return orig_record(event, candle, **kwargs)
  287| 
  288|     engine.ev_log.record = record  # type: ignore[method-assign]
  289| 
  290|     records: list[dict[str, Any]] = []
  291|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  292|     _bar_frame = BarFeatureFrame.from_candles(candles)
  293|     for candle in candles:
  294|         current_index["i"] = candle.index
  295|         completed = htf.push(candle)
  296| 
  297|         if not initialized:
  298|             if completed:
  299|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, "UNKNOWN")
  300|                 initialized = True
  301|             records.append(_bar_record(candle, None, None, None, engine, per_bar_events, seeded=False))
  302|             continue
  303| 
  304|         before = engine.state.current_state.name
  305|         result = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  306|         after = engine.state.current_state.name
  307|         action = result.get("action") if isinstance(result, dict) else str(result)
  308|         records.append(
  309|             _bar_record(candle, before, after, action, engine, per_bar_events, seeded=True)
  310|         )
  311| 
  312|     engine.ev_log.record = orig_record  # type: ignore[method-assign]
  313|     return records, engine

### scripts.analysis.xauusd_excel_feature_state_trace:_plain  (scripts/analysis/xauusd_excel_feature_state_trace.py:393-408)
  393| def _plain(obj: Any) -> Any:
  394|     """Enum/dataclass -> JSON-safe scalar."""
  395|     if obj is None or isinstance(obj, (str, int, float, bool)):
  396|         return obj
  397|     if isinstance(obj, dict):
  398|         return {str(k): _plain(v) for k, v in obj.items()}
  399|     if isinstance(obj, (list, tuple)):
  400|         return [_plain(v) for v in obj]
  401|     if hasattr(obj, "value") and not callable(obj.value):
  402|         return obj.value
  403|     if hasattr(obj, "name"):
  404|         return obj.name
  405|     try:
  406|         return float(obj)
  407|     except Exception:
  408|         return str(obj)

### scripts.analysis.xauusd_excel_feature_state_trace:_bar_record  (scripts/analysis/xauusd_excel_feature_state_trace.py:316-390)
  316| def _bar_record(
  317|     candle: Candle,
  318|     before: str | None,
  319|     after: str | None,
  320|     action: str | None,
  321|     engine: CRTEngine,
  322|     per_bar_events: dict[int, list[dict[str, Any]]],
  323|     *,
  324|     seeded: bool,
  325| ) -> dict[str, Any]:
  326|     st = engine.state
  327|     rng = st.active_range
  328|     sw = st.sweep_event
  329|     disp = st.displacement_candle
  330|     rt = st.retest_candle
  331|     rs = st.risk_score
  332|     trade = st.active_trade
  333|     events = per_bar_events.get(candle.index, [])
  334| 
  335|     rec: dict[str, Any] = {
  336|         "bar_index": candle.index,
  337|         "timestamp": candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  338|         "htf_seeded": seeded,
  339|         "state_before": before,
  340|         "state_after": after,
  341|         "action": action,
  342|         "direction": st.direction.name if st.direction is not None else None,
  343|         "risk_score": float(rs.final) if rs is not None else None,
  344|         "crt_atr_abs": float(st.atr_abs),
  345|         "ema_fast_val": float(st.ema_fast_val),
  346|         "ema_slow_val": float(st.ema_slow_val),
  347|         "range_session": rng.session if rng else None,
  348|         "event": ";".join(e["event"] for e in events) or None,
  349|         "reject_reason": ";".join(
  350|             str(e["reason"]) for e in events if e.get("reason")
  351|         ) or None,
  352|         # nested block for the JSONL side (shape follows crt_xauusd_runtime_trace.py:195-260)
  353|         "_crt_inputs": {
  354|             "active_range": (
  355|                 {
  356|                     "h_ref": rng.h_ref, "l_ref": rng.l_ref,
  357|                     "equilibrium": rng.equilibrium, "size": rng.size,
  358|                     "htf_candle_id": rng.htf_candle_id, "session": rng.session,
  359|                 }
  360|                 if rng else None
  361|             ),
  362|             "sweep": (
  363|                 {
  364|                     "direction": _plain(sw.direction), "price": sw.price,
  365|                     "double_confirmed": sw.double_confirmed,
  366|                     "candle_index": sw.candle_index, "sweep_type": sw.sweep_type,
  367|                 }
  368|                 if sw else None
  369|             ),
  370|             "displacement_ohlc": (
  371|                 {"open": disp.open, "high": disp.high, "low": disp.low,
  372|                  "close": disp.close, "index": disp.index} if disp else None
  373|             ),
  374|             "retest_ohlc": (
  375|                 {"open": rt.open, "high": rt.high, "low": rt.low,
  376|                  "close": rt.close, "index": rt.index} if rt else None
  377|             ),
  378|             "cached_features": dict(st.cached_features) if st.cached_features else None,
  379|             "events": events,
  380|         },
  381|     }
  382| 
  383|     if trade is not None and action == "TRADE_OPENED":
  384|         rec["trade_entry"] = float(trade.entry_price)
  385|         rec["trade_sl"] = float(trade.sl_price)
  386|         rec["trade_tp1"] = float(trade.tp1_price)
  387|         rec["trade_tp2"] = float(trade.tp2_price)
  388|         rec["trade_risk_pct"] = float(trade.risk_pct)
  389|         rec["trade_id"] = trade.id
  390|     return rec

### scripts.analysis.xauusd_excel_feature_state_trace:planned_entry_sl_tp  (scripts/analysis/xauusd_excel_feature_state_trace.py:419-467)
  419| def planned_entry_sl_tp(
  420|     rec: dict[str, Any],
  421|     *,
  422|     tp1_r: float,
  423|     tp2_r: float,
  424|     sl_atr_buffer: float,
  425| ) -> dict[str, Any] | None:
  426|     """Same geometry as ExecutionEngine.build_trade, using this run's R knobs.
  427| 
  428|     Computed on RETEST_CONFIRMED even if session later rejects — so the trace
  429|     still shows Entry/SL/TP when the engine never opens.
  430|     """
  431|     crt = rec.get("_crt_inputs") or {}
  432|     disp = crt.get("displacement_ohlc")
  433|     rt = crt.get("retest_ohlc")
  434|     direction = rec.get("direction")
  435|     atr = rec.get("crt_atr_abs")
  436|     if not disp or not rt or direction not in ("LONG", "SHORT") or atr is None:
  437|         return None
  438|     entry = float(rt["close"])
  439|     atr_f = float(atr)
  440|     if direction == "LONG":
  441|         sl = float(disp["low"]) - sl_atr_buffer * atr_f
  442|         sl_valid = sl < entry
  443|     else:
  444|         sl = float(disp["high"]) + sl_atr_buffer * atr_f
  445|         sl_valid = sl > entry
  446|     risk = abs(entry - sl)
  447|     if direction == "LONG":
  448|         tp1 = entry + tp1_r * risk
  449|         tp2 = entry + tp2_r * risk
  450|     else:
  451|         tp1 = entry - tp1_r * risk
  452|         tp2 = entry - tp2_r * risk
  453|     return {
  454|         "plan_direction": direction,
  455|         "plan_entry": entry,
  456|         "plan_sl": sl,
  457|         "plan_tp1": tp1,
  458|         "plan_tp2": tp2,
  459|         "plan_risk": risk,
  460|         "plan_tp1_r": tp1_r,
  461|         "plan_tp2_r": tp2_r,
  462|         "plan_sl_atr_buffer": sl_atr_buffer,
  463|         "plan_sl_valid": sl_valid,
  464|         "plan_disp_index": disp.get("index"),
  465|         "plan_retest_index": rt.get("index"),
  466|         "plan_atr_abs": atr_f,
  467|     }

### scripts.analysis.xauusd_excel_feature_state_trace:walk_plan_outcome  (scripts/analysis/xauusd_excel_feature_state_trace.py:470-515)
  470| def walk_plan_outcome(
  471|     candles: list[Candle],
  472|     start_index: int,
  473|     direction: str,
  474|     sl: float,
  475|     tp1: float,
  476|     tp2: float,
  477| ) -> dict[str, Any]:
  478|     """Forward-walk OHLC after the RETEST bar. SL before TP on the same bar."""
  479|     for c in candles[start_index + 1 :]:
  480|         if direction == "LONG":
  481|             hit_sl = c.low <= sl
  482|             hit_tp1 = c.high >= tp1
  483|             hit_tp2 = c.high >= tp2
  484|         else:
  485|             hit_sl = c.high >= sl
  486|             hit_tp1 = c.low <= tp1
  487|             hit_tp2 = c.low <= tp2
  488|         if hit_sl:
  489|             return {
  490|                 "plan_outcome": "SL_HIT",
  491|                 "plan_exit_bar": c.index,
  492|                 "plan_exit_ts": c.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  493|                 "plan_exit_price": sl,
  494|             }
  495|         if hit_tp2:
  496|             return {
  497|                 "plan_outcome": "TP2_HIT",
  498|                 "plan_exit_bar": c.index,
  499|                 "plan_exit_ts": c.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  500|                 "plan_exit_price": tp2,
  501|             }
  502|         if hit_tp1:
  503|             return {
  504|                 "plan_outcome": "TP1_HIT",
  505|                 "plan_exit_bar": c.index,
  506|                 "plan_exit_ts": c.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  507|                 "plan_exit_price": tp1,
  508|             }
  509|     last = candles[-1]
  510|     return {
  511|         "plan_outcome": "OPEN_AT_END",
  512|         "plan_exit_bar": last.index,
  513|         "plan_exit_ts": last.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  514|         "plan_exit_price": last.close,
  515|     }

### scripts.analysis.xauusd_excel_feature_state_trace:run_gate_overlay  (scripts/analysis/xauusd_excel_feature_state_trace.py:745-810)
  745| def run_gate_overlay(
  746|     feat_df: pd.DataFrame,
  747|     crt_records: list[dict[str, Any]],
  748|     mode: str,
  749|     instrument: str,
  750| ) -> list[dict[str, Any]]:
  751|     """Read-only fusion overlay. Returns one dict per bar (empty dict = not evaluated)."""
  752|     blanks: list[dict[str, Any]] = [{} for _ in crt_records]
  753|     if mode == "none":
  754|         return blanks
  755| 
  756|     prod = get_prod_metadata()
  757|     runner = EngineRunner(_merge_engine_config(prod))
  758|     feat_cols = [c for c in CANONICAL_FEATURES if c in feat_df.columns]
  759| 
  760|     evaluated = 0
  761|     for i, rec in enumerate(crt_records):
  762|         if not rec["warmup_complete_hint"]:
  763|             continue
  764|         d_int = {"LONG": 1, "SHORT": -1}.get(rec.get("direction") or "", 0)
  765|         if mode == "events" and d_int == 0 and rec.get("action") in (None, "NONE"):
  766|             continue
  767| 
  768|         row = feat_df.iloc[i]
  769|         input_data: dict[str, Any] = {c: float(row[c]) for c in feat_cols}
  770|         for k in ("open", "high", "low", "close", "volume"):
  771|             input_data[k] = float(row[k])
  772|         input_data["_data_integrity"] = "real"
  773|         input_data["instrument"] = instrument
  774|         input_data["timestamp"] = rec["timestamp"]
  775|         input_data["bar_id"] = str(rec["bar_index"])
  776|         input_data["direction"] = d_int
  777|         input_data["signal_dir"] = d_int
  778|         input_data["trade_direction"] = d_int
  779|         # FeaturePipeline's `atr` slot is close-relative; engines want price units (FM-074).
  780|         atr_rel = float(input_data.get("atr") or 0.0)
  781|         close = float(input_data["close"])
  782|         if 0 < atr_rel < 1.0 and close > 0:
  783|             input_data["atr_relative"] = atr_rel
  784|             input_data["atr"] = atr_rel * close
  785| 
  786|         context = {
  787|             "instrument": instrument,
  788|             "timeframe": TIMEFRAME,
  789|             "symbol": instrument,
  790|             "strategy_consensus_direction": d_int,
  791|         }
  792|         try:
  793|             er = runner.run(input_data, context=context)
  794|         except Exception as exc:  # observe-only: an overlay error must not kill the trace
  795|             blanks[i] = {"gate_error": str(exc)[:200]}
  796|             continue
  797| 
  798|         decision = str(er.get("decision") or er.get("status") or "")
  799|         blanks[i] = {
  800|             "fusion_score": er.get("final_score", er.get("score")),
  801|             "decision": decision,
  802|             "confidence": er.get("confidence"),
  803|             "veto_reason": er.get("reason"),
  804|             "reject_stage": er.get("reject_stage"),
  805|             "would_veto": decision.lower() not in _EXECUTE_TOKENS,
  806|         }
  807|         evaluated += 1
  808| 
  809|     logger.info("gate overlay evaluated %d/%d bars (mode=%s)", evaluated, len(crt_records), mode)
  810|     return blanks

### scripts.analysis.xauusd_excel_feature_state_trace:_merge_engine_config  (scripts/analysis/xauusd_excel_feature_state_trace.py:723-739)
  723| def _merge_engine_config(prod: dict) -> dict:
  724|     """Mirror live_engine_hook._load_engine_config flatten (read-only process copy).
  725| 
  726|     Adapted from reports/xauusd_retest_pathb_counterfactual_probe.py:179-199, WITHOUT its
  727|     force_session_pass override — production session policy applies here.
  728|     """
  729|     engine_cfg = dict(prod["engine_runner"])
  730|     merged: dict[str, Any] = {}
  731|     merged.update(engine_cfg)
  732|     merged.update(dict(prod["decision_engine"]))
  733|     merged["fusion_engine"] = dict(prod["fusion_engine"])
  734|     merged["ultron_risk_gate"] = dict(prod["ultron_risk_gate"])
  735|     merged["execution_planner"] = dict(prod["execution_planner"])
  736|     merged["crt_engine"] = dict(prod["crt_engine"])
  737|     if "rr_fusion" not in merged and "rr_fusion" in engine_cfg:
  738|         merged["rr_fusion"] = engine_cfg["rr_fusion"]
  739|     return merged

### scripts.analysis.xauusd_excel_feature_state_trace:run_xy_research  (scripts/analysis/xauusd_excel_feature_state_trace.py:562-717)
  562| def run_xy_research(
  563|     candles: list[Candle],
  564|     crt_records: list[dict[str, Any]],
  565|     feat_df: pd.DataFrame,
  566|     fp_cfg: dict[str, Any],
  567|     *,
  568|     x_grid: tuple[float, ...],
  569|     y_grid: tuple[float, ...],
  570|     z_grid: tuple[float, ...],
  571| ) -> dict[str, Any]:
  572|     """Sweep x=TP1, y=TP2, z=sl_atr_buffer over RETEST_CONFIRMED bars.
  573| 
  574|     One CRT trajectory. Feature-pipeline config is the run's live snapshot (does not
  575|     vary by bar). Per-setup feature *values* are taken from that bar's timestamp.
  576|     """
  577|     setups = [r for r in crt_records if r.get("action") == "RETEST_CONFIRMED"]
  578|     setup_meta: list[dict[str, Any]] = []
  579|     for rec in setups:
  580|         feats = _features_at_bar(feat_df, rec["bar_index"])
  581|         watch = {k: feats.get(k) for k in SETUP_FEATURE_WATCH}
  582|         setup_meta.append(
  583|             {
  584|                 "bar_index": rec["bar_index"],
  585|                 "timestamp": rec["timestamp"],
  586|                 "direction": rec.get("direction"),
  587|                 "crt_action": rec.get("action"),
  588|                 "crt_reject_reason": rec.get("reject_reason"),
  589|                 "state_after": rec.get("state_after"),
  590|                 "crt_atr_abs": rec.get("crt_atr_abs"),
  591|                 "feature_values_at_bar": watch,
  592|                 "canonical_features_at_bar": feats,
  593|                 "feature_config_at_bar": {
  594|                     "note": (
  595|                         "Feature-pipeline config is production-current for the whole book; "
  596|                         "there is no per-bar historical config version. Values below are "
  597|                         "the live FeaturePipeline._fp_cfg that emitted this bar."
  598|                     ),
  599|                     "identity_selectors": {
  600|                         "normalization_basis": fp_cfg["normalization_basis"],
  601|                         "swing_window": fp_cfg["swing_window"],
  602|                     },
  603|                     "config": fp_cfg,
  604|                 },
  605|             }
  606|         )
  607| 
  608|     rows: list[dict[str, Any]] = []
  609|     for rec, meta in zip(setups, setup_meta):
  610|         for x in x_grid:
  611|             for y in y_grid:
  612|                 for z in z_grid:
  613|                     plan = planned_entry_sl_tp(
  614|                         rec, tp1_r=float(x), tp2_r=float(y), sl_atr_buffer=float(z)
  615|                     )
  616|                     cell: dict[str, Any] = {
  617|                         "timestamp": rec["timestamp"],
  618|                         "bar_index": rec["bar_index"],
  619|                         "direction": rec.get("direction"),
  620|                         "x_tp1": float(x),
  621|                         "y_tp2": float(y),
  622|                         "z_sl_atr_buffer": float(z),
  623|                         "xy_order_ok": float(x) < float(y),
  624|                     }
  625|                     if plan is None:
  626|                         cell["plan_outcome"] = "NO_PLAN"
  627|                         cell["r_if_all_in"] = None
  628|                         rows.append(cell)
  629|                         continue
  630|                     cell.update(
  631|                         {
  632|                             "plan_entry": plan["plan_entry"],
  633|                             "plan_sl": plan["plan_sl"],
  634|                             "plan_tp1": plan["plan_tp1"],
  635|                             "plan_tp2": plan["plan_tp2"],
  636|                             "plan_risk": plan["plan_risk"],
  637|                             "plan_sl_valid": plan["plan_sl_valid"],
  638|                             "plan_atr_abs": plan["plan_atr_abs"],
  639|                         }
  640|                     )
  641|                     if not plan["plan_sl_valid"]:
  642|                         cell["plan_outcome"] = "INVERTED_SL"
  643|                         cell["r_if_all_in"] = 0.0
  644|                         rows.append(cell)
  645|                         continue
  646|                     walked = walk_plan_outcome(
  647|                         candles,
  648|                         rec["bar_index"],
  649|                         plan["plan_direction"],
  650|                         plan["plan_sl"],
  651|                         plan["plan_tp1"],
  652|                         plan["plan_tp2"],
  653|                     )
  654|                     cell.update(walked)
  655|                     outcome = walked["plan_outcome"]
  656|                     if outcome == "SL_HIT":
  657|                         cell["r_if_all_in"] = -1.0
  658|                     elif outcome == "TP1_HIT":
  659|                         cell["r_if_all_in"] = float(x)
  660|                     elif outcome == "TP2_HIT":
  661|                         cell["r_if_all_in"] = float(y)
  662|                     else:
  663|                         cell["r_if_all_in"] = None
  664|                     rows.append(cell)
  665| 
  666|     summary_cells: list[dict[str, Any]] = []
  667|     for x in x_grid:
  668|         for y in y_grid:
  669|             for z in z_grid:
  670|                 subset = [
  671|                     r for r in rows
  672|                     if r["x_tp1"] == float(x)
  673|                     and r["y_tp2"] == float(y)
  674|                     and r["z_sl_atr_buffer"] == float(z)
  675|                 ]
  676|                 outcomes: dict[str, int] = {}
  677|                 rs = [r["r_if_all_in"] for r in subset if r.get("r_if_all_in") is not None]
  678|                 for r in subset:
  679|                     outcomes[r["plan_outcome"]] = outcomes.get(r["plan_outcome"], 0) + 1
  680|                 summary_cells.append(
  681|                     {
  682|                         "x_tp1": float(x),
  683|                         "y_tp2": float(y),
  684|                         "z_sl_atr_buffer": float(z),
  685|                         "xy_order_ok": float(x) < float(y),
  686|                         "n_setups": len(subset),
  687|                         "outcomes": outcomes,
  688|                         "sum_r_if_all_in": (sum(rs) if rs else None),
  689|                         "mean_r_if_all_in": (sum(rs) / len(rs) if rs else None),
  690|                     }
  691|                 )
  692|     summary_cells.sort(
  693|         key=lambda c: (
  694|             c["mean_r_if_all_in"] is None,
  695|             -(c["mean_r_if_all_in"] or 0.0),
  696|             c["x_tp1"],
  697|             c["y_tp2"],
  698|             c["z_sl_atr_buffer"],
  699|         )
  700|     )
  701|     return {
  702|         "variables": {
  703|             "x": "tp1_atr_multiplier (R-multiple of |entry-SL|)",
  704|             "y": "tp2_atr_multiplier (R-multiple of |entry-SL|)",
  705|             "z": "sl_atr_buffer (ATR units beyond displacement extreme)",
  706|         },
  707|         "grids": {"x_tp1": list(x_grid), "y_tp2": list(y_grid), "z_sl_atr_buffer": list(z_grid)},
  708|         "caveat": (
  709|             "r_if_all_in is all-in at first touch (SL=-1, TP1=+x, TP2=+y). "
  710|             "It is NOT the live 0.5/0.5 partial blend and NOT expectancy. "
  711|             "N is the RETEST_CONFIRMED count on this book — not a promotion sample. "
  712|             "F-025: exit/cost is not an expectancy lever."
  713|         ),
  714|         "setups": setup_meta,
  715|         "cells": summary_cells,
  716|         "rows": rows,
  717|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- features.bar_feature_frame:BarFeatureFrame.from_candles  src/features/bar_feature_frame.py:80  `def from_candles(cls, candles) -> "BarFeatureFrame":`  - Build the frame from the SAME candle sequence a caller feeds the engine (scripts that
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`
- scripts.analysis.xauusd_excel_feature_state_trace:_features_at_bar  scripts/analysis/xauusd_excel_feature_state_trace.py:542  `def _features_at_bar(feat_df: pd.DataFrame, bar_index: int) -> dict[str, Any]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_production[2], ?.push[6]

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


============================== PACKET D-0228 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0228 (tier D) - root scripts.analysis.xauusd_excel_feature_state_trace:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _assert_stage_list_matches_run_source -> corpus_for -> load_from_xlsx -> _to_candles -> load_from_csv -> build_feature_frame -> _snapshot_feature_cfg
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_excel_feature_state_trace:main  (scripts/analysis/xauusd_excel_feature_state_trace.py:974-1295)
  974| def main(argv: list[str] | None = None) -> int:
  975|     ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  976|     src = ap.add_mutually_exclusive_group()
  977|     src.add_argument("--xlsx", type=Path, default=None, help=f"MT5 workbook (default: {DEFAULT_XLSX.relative_to(ROOT)})")
  978|     src.add_argument("--csv", type=Path, default=None, help="CSV alternative with the same OHLCV columns")
  979|     ap.add_argument("--instrument", default=DEFAULT_INSTRUMENT,
  980|                     help="instrument symbol; also picks the default corpus data/mt5/<INST>_M15.csv")
  981|     ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
  982|     ap.add_argument(
  983|         "--overlay", choices=("all", "events", "none"), default="all",
  984|         help="Bars to run the fusion overlay on: all bars, only CRT-active bars, or skip.",
  985|     )
  986|     ap.add_argument(
  987|         "--htf-bars", type=int, default=None,
  988|         help="M15 bars per HTF window. Default: production backtest.htf_candles_per_range. "
  989|              "This is the only knob this flag touches — it does not change shadow TTL.",
  990|     )
  991|     ap.add_argument(
  992|         "--tp1-r", type=float, default=None,
  993|         help="Override TP1 as R-multiple of |entry-SL|. Production default 1.0 (intent-specific).",
  994|     )
  995|     ap.add_argument(
  996|         "--tp2-r", type=float, default=None,
  997|         help="Override TP2 as R-multiple of |entry-SL|. Production default 2.0.",
  998|     )
  999|     ap.add_argument(
 1000|         "--sl-atr-buffer", type=float, default=None,
 1001|         help="Override SL ATR buffer. Production default 0.2.",
 1002|     )
 1003|     ap.add_argument(
 1004|         "--shadow-ttl", type=int, default=None,
 1005|         help="Override pending_displacement_ttl_candles. Default: production value (independent of --htf-bars).",
 1006|     )
 1007|     ap.add_argument(
 1008|         "--ignore-off-session",
 1009|         action="store_true",
 1010|         help=(
 1011|             "This-run only: add OFF_SESSION to CRTConfig.allowed_sessions so the "
 1012|             "session gate does not FILTER_REJECT. Does not rewrite production JSON "
 1013|             "or change session_windows."
 1014|         ),
 1015|     )
 1016|     ap.add_argument(
 1017|         "--research-xy",
 1018|         action="store_true",
 1019|         help=(
 1020|             "After the CRT replay, sweep x=tp1_atr_multiplier, y=tp2_atr_multiplier, "
 1021|             "z=sl_atr_buffer on RETEST_CONFIRMED bars. Does not change CRT states or "
 1022|             "write production JSON."
 1023|         ),
 1024|     )
 1025|     ap.add_argument("--tp1-grid", default=None, help="Comma list for x. Default: 0.5,1.0,1.5,2.0,3.0")
 1026|     ap.add_argument("--tp2-grid", default=None, help="Comma list for y. Default: 1.0,2.0,3.0,4.0")
 1027|     ap.add_argument(
 1028|         "--sl-buf-grid", default=None, help="Comma list for z sl_atr_buffer. Default: 0.1,0.2,0.3,0.5"
 1029|     )
 1030|     args = ap.parse_args(argv or sys.argv[1:])
 1031| 
 1032|     _assert_stage_list_matches_run_source()
 1033|     instrument = args.instrument.upper()
 1034| 
 1035|     # Explicit --csv/--xlsx wins; otherwise the instrument picks its canonical MT5 corpus.
 1036|     # DEFAULT_XLSX is only the fallback for the instrument it belongs to.
 1037|     if args.csv or args.xlsx:
 1038|         source = (args.csv or args.xlsx).resolve()
 1039|     elif instrument == DEFAULT_INSTRUMENT and DEFAULT_XLSX.exists():
 1040|         source = DEFAULT_XLSX
 1041|     else:
 1042|         source = corpus_for(instrument)
 1043|     source = Path(source).resolve()
 1044|     if not source.exists():
 1045|         logger.error("source not found for %s: %s", instrument, source)
 1046|         return 1
 1047| 
 1048|     if source.suffix.lower() in (".xlsx", ".xlsm"):
 1049|         candles, source_info = load_from_xlsx(source)
 1050|     else:
 1051|         candles, source_info = load_from_csv(source)
 1052|     logger.info("loaded %d candles from %s", len(candles), source)
 1053| 
 1054|     feat_df, fp_cfg_used = build_feature_frame(candles)
 1055|     logger.info(
 1056|         "features: %d/%d bars warmup-complete", int(feat_df["warmup_complete"].sum()), len(feat_df)
 1057|     )
 1058| 
 1059|     prod_cfg = load_prod_config_from_registry(get_active_version(), instrument)
 1060|     prod_htf = int(get_prod_section("backtest")["htf_candles_per_range"])
 1061|     htf_bars = prod_htf if args.htf_bars is None else int(args.htf_bars)
 1062|     overrides: dict[str, Any] = {}
 1063|     tp1_r = float(prod_cfg.tp1_atr_multiplier) if args.tp1_r is None else float(args.tp1_r)
 1064|     tp2_r = float(prod_cfg.tp2_atr_multiplier) if args.tp2_r is None else float(args.tp2_r)
 1065|     sl_buf = float(prod_cfg.sl_atr_buffer) if args.sl_atr_buffer is None else float(args.sl_atr_buffer)
 1066|     if args.tp1_r is not None:
 1067|         overrides.update(
 1068|             {
 1069|                 "tp1_atr_multiplier": tp1_r,
 1070|                 "tp1_atr_multiplier_breakout": tp1_r,
 1071|                 "tp1_atr_multiplier_pullback": tp1_r,
 1072|                 "tp1_atr_multiplier_liq_sweep": tp1_r,
 1073|                 "tp1_atr_multiplier_reversal": tp1_r,
 1074|             }
 1075|         )
 1076|     if args.tp2_r is not None:
 1077|         overrides["tp2_atr_multiplier"] = tp2_r
 1078|     if args.sl_atr_buffer is not None:
 1079|         overrides["sl_atr_buffer"] = sl_buf
 1080|     if args.shadow_ttl is not None:
 1081|         shadow_ttl = int(args.shadow_ttl)
 1082|         overrides["pending_displacement_ttl_candles"] = shadow_ttl
 1083|     else:
 1084|         shadow_ttl = int(prod_cfg.pending_displacement_ttl_candles)
 1085|     if args.ignore_off_session:
 1086|         overrides["allowed_sessions"] = tuple(
 1087|             dict.fromkeys((*prod_cfg.allowed_sessions, "OFF_SESSION"))
 1088|         )
 1089|     crt_cfg = replace(prod_cfg, **overrides) if overrides else prod_cfg
 1090| 
 1091|     crt_records, engine = replay_crt(
 1092|         candles, instrument, htf_bars=htf_bars, crt_cfg=crt_cfg
 1093|     )
 1094|     for i, rec in enumerate(crt_records):
 1095|         rec["warmup_complete"] = bool(feat_df.iloc[i]["warmup_complete"])
 1096|         rec["warmup_complete_hint"] = rec["warmup_complete"]
 1097|         if rec.get("action") in ("RETEST_CONFIRMED", "TRADE_OPENED"):
 1098|             plan = planned_entry_sl_tp(
 1099|                 rec, tp1_r=tp1_r, tp2_r=tp2_r, sl_atr_buffer=sl_buf
 1100|             )
 1101|             if plan:
 1102|                 rec.update(plan)
 1103|                 rec.update(
 1104|                     walk_plan_outcome(
 1105|                         candles,
 1106|                         rec["bar_index"],
 1107|                         plan["plan_direction"],
 1108|                         plan["plan_sl"],
 1109|                         plan["plan_tp1"],
 1110|                         plan["plan_tp2"],
 1111|                     )
 1112|                 )
 1113| 
 1114|     gate_rows = run_gate_overlay(feat_df, crt_records, args.overlay, instrument)
 1115|     for rec in crt_records:
 1116|         rec.pop("warmup_complete_hint", None)
 1117| 
 1118|     stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
 1119|     out_dir = args.output_dir / stamp
 1120| 
 1121|     state_counts: dict[str, int] = {}
 1122|     action_counts: dict[str, int] = {}
 1123|     for rec in crt_records:
 1124|         if rec.get("state_after"):
 1125|             state_counts[rec["state_after"]] = state_counts.get(rec["state_after"], 0) + 1
 1126|         if rec.get("action"):
 1127|             action_counts[rec["action"]] = action_counts.get(rec["action"], 0) + 1
 1128| 
 1129|     xy_block: dict[str, Any] | None = None
 1130|     if args.research_xy:
 1131|         xy_block = run_xy_research(
 1132|             candles,
 1133|             crt_records,
 1134|             feat_df,
 1135|             fp_cfg_used,
 1136|             x_grid=_parse_float_grid(args.tp1_grid, DEFAULT_X_TP1),
 1137|             y_grid=_parse_float_grid(args.tp2_grid, DEFAULT_Y_TP2),
 1138|             z_grid=_parse_float_grid(args.sl_buf_grid, DEFAULT_Z_SL_BUF),
 1139|         )
 1140| 
 1141|     manifest = {
 1142|         "generated_utc": datetime.now(timezone.utc).isoformat(),
 1143|         "script": "scripts/analysis/xauusd_excel_feature_state_trace.py",
 1144|         "read_only": True,
 1145|         "source": {
 1146|             "path": str(source.relative_to(ROOT)) if source.is_relative_to(ROOT) else str(source),
 1147|             "sha256": _sha256(source),
 1148|             "provenance": _plain(source_info) or None,
 1149|         },
 1150|         "corpus": {
 1151|             "instrument": instrument,
 1152|             "timeframe": TIMEFRAME,
 1153|             "bars": len(candles),
 1154|             "first_timestamp": crt_records[0]["timestamp"] if crt_records else None,
 1155|             "last_timestamp": crt_records[-1]["timestamp"] if crt_records else None,
 1156|             "timestamp_basis": "broker-server time as exported by MT5 (see F-066)",
 1157|         },
 1158|         "config": {
 1159|             "active_version": get_active_version(),
 1160|             "schema_version": SCHEMA_VERSION,
 1161|             "canonical_features": len(CANONICAL_FEATURES),
 1162|             "backtest_engine_gate_env": os.environ.get("BACKTEST_ENGINE_GATE"),
 1163|         },
 1164|         "configurable": [
 1165|             {
 1166|                 "knob": "htf_bars",
 1167|                 "used": htf_bars,
 1168|                 "production_default": prod_htf,
 1169|                 "source": "cli" if args.htf_bars is not None else "production",
 1170|                 "where": "backtest.htf_candles_per_range → HTFBuilder(n). CRTConfig does not own this.",
 1171|                 "meaning": (
 1172|                     "M15 bars per completed HTF window. Flip of current_htf_id is the only "
 1173|                     "direct effect. Does not change retrace, TTL, sessions, or TP."
 1174|                 ),
 1175|             },
 1176|             {
 1177|                 "knob": "tp1_r",
 1178|                 "used": tp1_r,
 1179|                 "production_default": float(prod_cfg.tp1_atr_multiplier),
 1180|                 "source": "cli" if args.tp1_r is not None else "production",
 1181|                 "where": "CRTConfig.tp1_atr_multiplier (+ intent-specific keys when --tp1-r set)",
 1182|                 "meaning": "TP1 distance as R-multiple of |entry-SL|.",
 1183|             },
 1184|             {
 1185|                 "knob": "tp2_r",
 1186|                 "used": tp2_r,
 1187|                 "production_default": float(prod_cfg.tp2_atr_multiplier),
 1188|                 "source": "cli" if args.tp2_r is not None else "production",
 1189|                 "where": "CRTConfig.tp2_atr_multiplier",
 1190|                 "meaning": "TP2 / runner distance as R-multiple of |entry-SL|.",
 1191|             },
 1192|             {
 1193|                 "knob": "sl_atr_buffer",
 1194|                 "used": sl_buf,
 1195|                 "production_default": float(prod_cfg.sl_atr_buffer),
 1196|                 "source": "cli" if args.sl_atr_buffer is not None else "production",
 1197|                 "where": "CRTConfig.sl_atr_buffer",
 1198|                 "meaning": "SL offset beyond displacement extreme, in engine ATR units.",
 1199|             },
 1200|             {
 1201|                 "knob": "shadow_ttl",
 1202|                 "used": shadow_ttl,
 1203|                 "production_default": int(prod_cfg.pending_displacement_ttl_candles),
 1204|                 "source": "cli" if args.shadow_ttl is not None else "production",
 1205|                 "where": "CRTConfig.pending_displacement_ttl_candles",
 1206|                 "meaning": "Bars a DISPLACEMENT memory survives after an HTF reset. Independent of htf_candles_per_range.",
 1207|             },
 1208|             {
 1209|                 "knob": "allowed_sessions",
 1210|                 "used": list(crt_cfg.allowed_sessions),
 1211|                 "production_default": list(prod_cfg.allowed_sessions),
 1212|                 "source": "cli" if args.ignore_off_session else "production",
 1213|                 "where": "CRTConfig.allowed_sessions",
 1214|                 "meaning": (
 1215|                     "Sessions that may open a trade. --ignore-off-session adds OFF_SESSION "
 1216|                     "only; session_windows stays production."
 1217|                 ),
 1218|             },
 1219|             {
 1220|                 "knob": "session_windows",
 1221|                 "used": {k: [str(a), str(b)] for k, (a, b) in prod_cfg.session_windows.items()},
 1222|                 "source": "production",
 1223|                 "where": "CRTConfig.session_windows",
 1224|                 "meaning": "Clock windows for session names. Broker-server time on this corpus.",
 1225|             },
 1226|         ],
 1227|         "features": {
 1228|             "stages_run": PIPELINE_STAGES,
 1229|             "finalize_called": False,
 1230|             "warmup_policy": "NaN left empty; never ffill/bfill/zero-filled",
 1231|             "warmup_complete_bars": int(feat_df["warmup_complete"].sum()),
 1232|             "derived_warmup_rows": required_warmup_rows(fp_cfg_used),
 1233|             "config_source": "FeaturePipeline._fp_cfg via get_prod_section('feature_pipeline')",
 1234|             "config_untouched_by_htf": True,
 1235|             "identity_selectors": {
 1236|                 "normalization_basis": fp_cfg_used["normalization_basis"],
 1237|                 "swing_window": fp_cfg_used["swing_window"],
 1238|             },
 1239|             "config": fp_cfg_used,
 1240|         },
 1241|         "states": {"state_after_counts": state_counts, "action_counts": action_counts},
 1242|         "xy_research": xy_block,
 1243|         "gate_overlay": {
 1244|             "mode": args.overlay,
 1245|             "evaluated_bars": sum(1 for g in gate_rows if g),
 1246|             "would_veto_bars": sum(1 for g in gate_rows if g.get("would_veto")),
 1247|             "caveat": (
 1248|                 "Read-only overlay: the veto is NOT fed back into the CRT state machine, so both "
 1249|                 "passes share one trajectory. A real gate-ON replay diverges (F-055: a reject "
 1250|                 "resets the state machine, removed != added). Answers 'which committed entries "
 1251|                 "would fusion veto', not 'what would the ledger look like'. F-070 measured 0/30 "
 1252|                 "vetoes on the active config."
 1253|             ),
 1254|         },
 1255|     }
 1256| 
 1257|     write_outputs(instrument, out_dir, feat_df, crt_records, gate_rows, manifest)
 1258|     logger.info("wrote -> %s", _rel(out_dir))
 1259|     print(f"\ntrace.csv    : {_rel(out_dir / 'trace.csv')}")
 1260|     print(f"trace.jsonl  : {_rel(out_dir / 'trace.jsonl')}")
 1261|     print(f"setups.csv   : {_rel(out_dir / 'setups.csv')}")
 1262|     print(f"knobs.json   : {_rel(out_dir / 'knobs.json')}")
 1263|     print(f"feature_config.json: {_rel(out_dir / 'feature_config.json')}")
 1264|     if xy_block is not None:
 1265|         print(f"research_xy.csv: {_rel(out_dir / 'research_xy.csv')}")
 1266|         print(f"research_xy_setup_features.csv: {_rel(out_dir / 'research_xy_setup_features.csv')}")
 1267|         print(f"research_xy_summary.json: {_rel(out_dir / 'research_xy_summary.json')}")
 1268|     print(f"manifest.json: {_rel(out_dir / 'manifest.json')}")
 1269|     print(
 1270|         f"\nbars={len(candles)}  htf_bars={htf_bars}  tp1_r={tp1_r}  tp2_r={tp2_r}  "
 1271|         f"ignore_off_session={args.ignore_off_session}  "
 1272|         f"allowed_sessions={list(crt_cfg.allowed_sessions)}"
 1273|     )
 1274|     print(
 1275|         "feature_identity "
 1276|         f"normalization_basis={fp_cfg_used['normalization_basis']} "
 1277|         f"swing_window={fp_cfg_used['swing_window']} "
 1278|         f"warmup_rows={required_warmup_rows(fp_cfg_used)}"
 1279|     )
 1280|     print(f"states={state_counts}\nactions={action_counts}")
 1281|     if xy_block is not None:
 1282|         print(
 1283|             f"xy_research setups={len(xy_block['setups'])} "
 1284|             f"cells={len(xy_block['cells'])} "
 1285|             f"x={xy_block['grids']['x_tp1']} y={xy_block['grids']['y_tp2']} "
 1286|             f"z={xy_block['grids']['z_sl_atr_buffer']}"
 1287|         )
 1288|         top = [c for c in xy_block["cells"] if c.get("xy_order_ok")][:5]
 1289|         print("top xy_order_ok cells by mean_r_if_all_in:")
 1290|         for c in top:
 1291|             print(
 1292|                 f"  x={c['x_tp1']} y={c['y_tp2']} z={c['z_sl_atr_buffer']} "
 1293|                 f"mean_r={c['mean_r_if_all_in']} outcomes={c['outcomes']}"
 1294|             )
 1295|     return 0

### scripts.analysis.xauusd_excel_feature_state_trace:_assert_stage_list_matches_run_source  (scripts/analysis/xauusd_excel_feature_state_trace.py:138-151)
  138| def _assert_stage_list_matches_run_source() -> None:
  139|     """Fail loudly if FeaturePipeline.run()'s stage order drifts from PIPELINE_STAGES."""
  140|     src = inspect.getsource(FeaturePipeline.run)
  141|     called = [
  142|         m for m in re.findall(r"self\.(\w+)\(\)", src)
  143|         if m not in _STAGES_EXCLUDED_FROM_TRACE
  144|     ]
  145|     if called != PIPELINE_STAGES:
  146|         raise RuntimeError(
  147|             "FeaturePipeline.run() stage sequence drifted from this script's PIPELINE_STAGES.\n"
  148|             f"  run()  : {called}\n"
  149|             f"  script : {PIPELINE_STAGES}\n"
  150|             "Update PIPELINE_STAGES to match run() before trusting this trace."
  151|         )

### scripts.analysis.xauusd_excel_feature_state_trace:load_from_xlsx  (scripts/analysis/xauusd_excel_feature_state_trace.py:176-199)
  176| def load_from_xlsx(path: Path) -> tuple[list[Candle], dict[str, Any]]:
  177|     """Read the `candles` sheet -> list[Candle]; carry `source_info` provenance if present.
  178| 
  179|     Loader shape lifted from reports/xauusd_retest_pathb_counterfactual_probe.py:74-94.
  180|     """
  181|     from openpyxl import load_workbook
  182| 
  183|     wb = load_workbook(path, read_only=True, data_only=True)
  184|     try:
  185|         rows = list(wb["candles"].iter_rows(min_row=2, values_only=True))
  186|         source_info: dict[str, Any] = {}
  187|         if "source_info" in wb.sheetnames:
  188|             sheet = wb["source_info"]
  189|             data = list(sheet.iter_rows(values_only=True))
  190|             if len(data) >= 2:
  191|                 headers = [str(h) for h in data[0]]
  192|                 values = data[1]
  193|                 # `login` is an account identifier — deliberately never carried into output.
  194|                 source_info = {
  195|                     k: v for k, v in zip(headers, values) if k.lower() != "login"
  196|                 }
  197|     finally:
  198|         wb.close()
  199|     return _to_candles(rows), source_info

### scripts.analysis.xauusd_excel_feature_state_trace:_to_candles  (scripts/analysis/xauusd_excel_feature_state_trace.py:160-173)
  160| def _to_candles(rows: list[tuple]) -> list[Candle]:
  161|     candles: list[Candle] = []
  162|     for i, (ts, o, h, l, c, v) in enumerate(rows):
  163|         if isinstance(ts, str):
  164|             ts = datetime.fromisoformat(ts)
  165|         candles.append(
  166|             Candle(
  167|                 timestamp=ts,
  168|                 open=float(o), high=float(h), low=float(l), close=float(c),
  169|                 volume=float(v or 0),
  170|                 index=i,
  171|             )
  172|         )
  173|     return candles

### scripts.analysis.xauusd_excel_feature_state_trace:load_from_csv  (scripts/analysis/xauusd_excel_feature_state_trace.py:202-209)
  202| def load_from_csv(path: Path) -> tuple[list[Candle], dict[str, Any]]:
  203|     df = pd.read_csv(path)
  204|     rows = list(
  205|         df[["timestamp", "open", "high", "low", "close", "volume"]].itertuples(
  206|             index=False, name=None
  207|         )
  208|     )
  209|     return _to_candles(rows), {}

### scripts.analysis.xauusd_excel_feature_state_trace:build_feature_frame  (scripts/analysis/xauusd_excel_feature_state_trace.py:224-251)
  224| def build_feature_frame(candles: list[Candle]) -> tuple[pd.DataFrame, dict[str, Any]]:
  225|     df = pd.DataFrame(
  226|         {
  227|             "timestamp": [c.timestamp for c in candles],
  228|             "open":   [c.open for c in candles],
  229|             "high":   [c.high for c in candles],
  230|             "low":    [c.low for c in candles],
  231|             "close":  [c.close for c in candles],
  232|             "volume": [c.volume for c in candles],
  233|         }
  234|     )
  235|     pipe = FeaturePipeline(df)
  236|     for stage in PIPELINE_STAGES:
  237|         getattr(pipe, stage)()
  238| 
  239|     out = pipe.df.replace([np.inf, -np.inf], np.nan).copy()
  240|     for col in CANONICAL_FEATURES:
  241|         if col not in out.columns:
  242|             # Absent slot is a real defect, not a warmup gap — surface it, don't fill it.
  243|             logger.warning("canonical feature absent from pipeline output: %s", col)
  244|             out[col] = np.nan
  245|     if len(out) != len(candles):
  246|         raise RuntimeError(
  247|             f"feature frame length {len(out)} != candle count {len(candles)}; "
  248|             "a stage dropped rows (finalize must not run here)."
  249|         )
  250|     out["warmup_complete"] = out[list(CANONICAL_FEATURES)].notna().all(axis=1)
  251|     return out, _snapshot_feature_cfg(pipe)

### scripts.analysis.xauusd_excel_feature_state_trace:_snapshot_feature_cfg  (scripts/analysis/xauusd_excel_feature_state_trace.py:215-221)
  215| def _snapshot_feature_cfg(pipe: FeaturePipeline) -> dict[str, Any]:
  216|     """Keys the live FeaturePipeline instance actually resolved — not a comment dump."""
  217|     cfg = pipe._fp_cfg
  218|     snap: dict[str, Any] = {}
  219|     for key in _FP_CFG_KEYS:
  220|         snap[key] = cfg[key]
  221|     return snap
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- scripts.analysis.xauusd_excel_feature_state_trace:replay_crt  scripts/analysis/xauusd_excel_feature_state_trace.py:257  `def replay_crt(`  - Replay CRTEngine bar by bar; return one record per bar (index-aligned).
- scripts.analysis.xauusd_excel_feature_state_trace:planned_entry_sl_tp  scripts/analysis/xauusd_excel_feature_state_trace.py:419  `def planned_entry_sl_tp(`  - Same geometry as ExecutionEngine.build_trade, using this run's R knobs.
- scripts.analysis.xauusd_excel_feature_state_trace:walk_plan_outcome  scripts/analysis/xauusd_excel_feature_state_trace.py:470  `def walk_plan_outcome(`  - Forward-walk OHLC after the RETEST bar. SL before TP on the same bar.
- scripts.analysis.xauusd_excel_feature_state_trace:run_gate_overlay  scripts/analysis/xauusd_excel_feature_state_trace.py:745  `def run_gate_overlay(`  - Read-only fusion overlay. Returns one dict per bar (empty dict = not evaluated).
- scripts.analysis.xauusd_excel_feature_state_trace:run_xy_research  scripts/analysis/xauusd_excel_feature_state_trace.py:562  `def run_xy_research(`  - Sweep x=TP1, y=TP2, z=sl_atr_buffer over RETEST_CONFIRMED bars.
- scripts.analysis.xauusd_excel_feature_state_trace:_parse_float_grid  scripts/analysis/xauusd_excel_feature_state_trace.py:533  `def _parse_float_grid(raw: str, default: tuple[float, ...]) -> tuple[float, ...]:`
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- scripts.analysis.xauusd_excel_feature_state_trace:_plain  scripts/analysis/xauusd_excel_feature_state_trace.py:393  `def _plain(obj: Any) -> Any:`  - Enum/dataclass -> JSON-safe scalar.
- features.feature_pipeline:required_warmup_rows  src/features/feature_pipeline.py:284  `def required_warmup_rows(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the canonical feature warmup (rows `finalize()` drops).
TRIVIAL (omitted, <= 4 lines): corpus_for

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.crt_engine_v2.Candle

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


============================== PACKET D-0230 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0230 (tier D) - root scripts.analysis.xauusd_strict_reject_forensic:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_strict_reject_forensic:main  (scripts/analysis/xauusd_strict_reject_forensic.py:35-141)
   35| def main() -> int:
   36|     if not PATH.is_file():
   37|         print(f"missing {PATH}")
   38|         return 1
   39|     cfg = get_prod_section("dataset_integrity")
   40|     strict = {k: v for k, v in cfg["strict_fetch"].items() if k != "_doc"}
   41| 
   42|     results = {}
   43|     for label, override in [
   44|         ("strict_current", strict),
   45|         ("default", {}),
   46|         (
   47|             "strict_without_jul4_known_gap",
   48|             {
   49|                 **strict,
   50|                 "session_calendar": {
   51|                     **copy.deepcopy(cfg["session_calendar"]),
   52|                     "known_gaps": [
   53|                         g
   54|                         for g in cfg["session_calendar"].get("known_gaps", [])
   55|                         if not (
   56|                             g.get("symbol") == "XAUUSD"
   57|                             and str(g.get("from", "")).startswith("2026-07-03")
   58|                         )
   59|                     ],
   60|                 },
   61|             },
   62|         ),
   63|         (
   64|             "strict_without_any_xau_known_gaps",
   65|             {
   66|                 **strict,
   67|                 "session_calendar": {
   68|                     **copy.deepcopy(cfg["session_calendar"]),
   69|                     "known_gaps": [
   70|                         g
   71|                         for g in cfg["session_calendar"].get("known_gaps", [])
   72|                         if g.get("symbol") != "XAUUSD"
   73|                     ],
   74|                 },
   75|             },
   76|         ),
   77|     ]:
   78|         rep = validate_dataset(
   79|             str(PATH),
   80|             instrument="XAUUSD",
   81|             raise_on_fail=False,
   82|             write_report=False,
   83|             cfg_override=override or None,
   84|         )
   85|         results[label] = {
   86|             "decision": rep.get("decision"),
   87|             "hard_failures": rep.get("hard_failures"),
   88|             "missing_pct": rep.get("missing_pct"),
   89|             "largest_gap_candles": rep.get("largest_gap_candles"),
   90|             "largest_gap_span_minutes": rep.get("largest_gap_span_minutes"),
   91|             "rows": rep.get("rows"),
   92|             "file_hash": rep.get("file_hash"),
   93|         }
   94|         print(label, rep.get("decision"), rep.get("hard_failures"))
   95| 
   96|     # exact missing tradable under no Jul-4
   97|     ts_all = [t for _l, t, *_ in _stream_candles(PATH)]
   98|     mask = derive_weekly_mask(ts_all, presence_min=0.5)
   99|     holidays = set(cfg["session_calendar"].get("holidays", []))
  100|     kg = [
  101|         g
  102|         for g in cfg["session_calendar"].get("known_gaps", [])
  103|         if not (
  104|             g.get("symbol") == "XAUUSD"
  105|             and str(g.get("from", "")).startswith("2026-07-03")
  106|         )
  107|     ]
  108|     known = _parse_known_gaps(kg, "XAUUSD")
  109|     step = timedelta(minutes=15)
  110| 
  111|     def tradable(t):
  112|         if any(lo <= t < hi for lo, hi in known):
  113|             return False
  114|         return is_tradable_by_mask(t, mask, holidays)
  115| 
  116|     missing = []
  117|     prev = None
  118|     for ts in ts_all:
  119|         if prev is not None and (ts - prev) > step:
  120|             t = prev + step
  121|             while t < ts:
  122|                 if tradable(t):
  123|                     missing.append(t.isoformat())
  124|                 t += step
  125|         prev = ts
  126| 
  127|     payload = {
  128|         "_doc": "Strict-REJECT forensic replay for XAUUSD 50169-row artifact. Read-only.",
  129|         "path": str(PATH.relative_to(ROOT)).replace("\\", "/"),
  130|         "gate_replays": results,
  131|         "missing_tradable_without_jul4_known_gap": missing,
  132|         "n_missing_tradable_without_jul4": len(missing),
  133|         "reject_class": "CALENDAR_CONTRACT",
  134|         "authority_status": "UNRESOLVED",
  135|     }
  136|     OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
  137|     print(f"wrote {OUT}")
  138|     print(f"missing tradable without Jul-4: {len(missing)}")
  139|     for m in missing:
  140|         print(" ", m)
  141|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- data_ingestion.dataset_integrity:_stream_candles  src/data_ingestion/dataset_integrity.py:564  `def _stream_candles(`  - Yield (line, ts, open, high, low, close, volume) for each data row. Resolves
- data_ingestion.session_autoderive:derive_weekly_mask  src/data_ingestion/session_autoderive.py:35  `def derive_weekly_mask(`  - Set of (weekday, minute_of_day) slots the provider NORMALLY trades.
- data_ingestion.dataset_integrity:_parse_known_gaps  src/data_ingestion/dataset_integrity.py:153  `def _parse_known_gaps(entries, symbol: Optional[str]) -> list:`  - Parse `session_calendar.known_gaps` entries applicable to `symbol` into (lo, hi) naive-UTC
- data_ingestion.session_autoderive:is_tradable_by_mask  src/data_ingestion/session_autoderive.py:60  `def is_tradable_by_mask(dt: datetime, mask: frozenset[WeeklySlot], holidays) -> bool:`  - A timestamp is tradable iff its weekly slot is in the learned mask AND its date is not a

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


============================== PACKET D-0233 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0233 (tier D) - root scripts.analysis.zone_registry_builder:run
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run -> load_trades -> validate_columns -> filter_profitable -> build_feature_matrix -> _build_canonical_features_df -> cluster_zones -> build_zones
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.zone_registry_builder:run  (scripts/analysis/zone_registry_builder.py:86-99)
   86| def run(trade_csv):
   87|     df = load_trades(trade_csv)
   88|     validate_columns(df)
   89|     df = filter_profitable(df)
   90| 
   91|     X = build_feature_matrix(df)
   92| 
   93|     kmeans = cluster_zones(X)
   94|     zones = build_zones(kmeans, X)
   95| 
   96|     save_zones(zones)
   97| 
   98|     print(f"[BitNet] Generated {len(zones)} zones")
   99|     print("[BitNet] NOTE: KMeans zones saved to models/zone_registry_kmeans.json")

### scripts.analysis.zone_registry_builder:validate_columns  (scripts/analysis/zone_registry_builder.py:76-83)
   76| def validate_columns(df):
   77|     required = ["timestamp", "open", "high", "low", "close", PNL_COL]
   78|     missing = [c for c in required if c not in df.columns]
   79|     if missing:
   80|         raise ValueError(
   81|             f"[BitNet] Missing required columns for canonical pipeline: {missing}. "
   82|             f"Available columns: {list(df.columns)}"
   83|         )

### scripts.analysis.zone_registry_builder:build_feature_matrix  (scripts/analysis/zone_registry_builder.py:26-34)
   26| def build_feature_matrix(df):
   27|     features_df = _build_canonical_features_df(df)
   28|     matrix = []
   29|     for i in range(len(features_df)):
   30|         features = features_df.iloc[i][FEATURES].to_dict()
   31|         validate_features(features, tuple(FEATURES))
   32|         validate_feature_values(features)
   33|         matrix.append([float(features[k]) for k in FEATURES])
   34|     return np.asarray(matrix, dtype=np.float64)

### scripts.analysis.zone_registry_builder:build_zones  (scripts/analysis/zone_registry_builder.py:47-68)
   47| def build_zones(kmeans, X):
   48|     zones = []
   49|     labels = kmeans.labels_
   50| 
   51|     for i in range(kmeans.n_clusters):
   52|         cluster_points = X[labels == i]
   53|         if len(cluster_points) < 10:
   54|             continue
   55| 
   56|         center = kmeans.cluster_centers_[i]
   57|         radius = np.std(cluster_points, axis=0)
   58| 
   59|         zones.append(
   60|             {
   61|                 "center": center.tolist(),
   62|                 "radius": radius.tolist(),
   63|                 "min_score": 0.5,
   64|                 "weight": float(len(cluster_points)),
   65|             }
   66|         )
   67| 
   68|     return zones
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.zone_registry_builder:save_zones  scripts/analysis/zone_registry_builder.py:71  `def save_zones(zones, path="models/zone_registry_kmeans.json"):`
- features.schema_validator:validate_features  src/features/schema_validator.py:21  `def validate_features(features: dict, schema: tuple) -> None:`  - Strict key-set validator — fail fast on ANY mismatch.
- features.schema_validator:validate_feature_values  src/features/schema_validator.py:46  `def validate_feature_values(features: dict) -> None:`  - Validate all feature values are finite floats (no NaN, no None, no inf).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
TRIVIAL (omitted, <= 4 lines): load_trades, filter_profitable, _build_canonical_features_df, cluster_zones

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


============================== PACKET D-0235 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0235 (tier D) - root scripts.auto_train_from_opportunities:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _emit_integrity -> _refresh_zones [i]
- Called from: scripts.auto_train_from_opportunities:_maybe_promote, scripts.auto_train_from_opportunities:main
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.auto_train_from_opportunities:_emit_integrity  (scripts/auto_train_from_opportunities.py:143-152)
  143| def _emit_integrity(event: str, severity: str, payload: dict) -> None:
  144|     """Emit one integrity event; never raises (matches bitnet/* fallback pattern)."""
  145|     try:
  146|         from utils.integrity_events import emit_integrity_event  # type: ignore
  147|     except Exception:  # pragma: no cover — keeps orchestrator running on import failure
  148|         return
  149|     try:
  150|         emit_integrity_event(event, severity, "auto_train", payload)
  151|     except Exception:  # pragma: no cover
  152|         return

### scripts.auto_train_from_opportunities:_refresh_zones  (scripts/auto_train_from_opportunities.py:127-140)
  127| def _refresh_zones(opp_path: Path, instrument: str, version: str, run_id: str,
  128|                    extra_args: list[str] | None = None) -> int:
  129|     """Re-cluster opportunities into a fresh zone registry and promote via
  130|     core.model_registry. Wraps scripts/research/discover_zones.py — mirrors
  131|     the shape of _train_instrument()."""
  132|     discover = _REPO_ROOT / "scripts" / "research" / "discover_zones.py"
  133|     cmd = [
  134|         sys.executable, str(discover),
  135|         "--instrument", instrument,
  136|         "--run-id", run_id,
  137|         "--opportunities", str(opp_path),
  138|         "--version", version,
  139|     ] + list(extra_args or [])
  140|     return _run(cmd)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- scripts.auto_train_from_opportunities:_run  scripts/auto_train_from_opportunities.py:37  `def _run(cmd: list[str]) -> int:`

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


============================== PACKET D-0241 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0241 (tier D) - root scripts.context.build_context:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _recent_session_entries -> _queue_pending [i] -> _render_findings [i] -> _render_dependency_intent [i] -> _first_heading -> _render_handoff [i] -> _render_discussion [i]
- Called from: scripts.context.build_context:_render_current_state, scripts.context.build_context:build

CODE (only these functions are under review; STUBS are context only)
### scripts.context.build_context:_recent_session_entries  (scripts/context/build_context.py:113-126)
  113| def _recent_session_entries(n: int) -> list[dict]:
  114|     text = _read(_SESSION_LOG)
  115|     if not text:
  116|         return []
  117|     blocks = [b for b in re.split(r"^---\s*$", text, flags=re.MULTILINE)
  118|               if "SESSION LOG ENTRY" in b]
  119|     out: list[dict] = []
  120|     for b in blocks[-n:]:
  121|         def _field(label: str) -> str:
  122|             m = re.search(rf"^{label}:\s*(.+)$", b, flags=re.MULTILINE)
  123|             return m.group(1).strip() if m else ""
  124|         out.append({"date": _field("Date"), "topic": _field("Topic"),
  125|                     "next": _field("Next Step")})
  126|     return out

### scripts.context.build_context:_queue_pending  (scripts/context/build_context.py:129-135)
  129| def _queue_pending(n: int) -> list[dict]:
  130|     text = _read(_QUEUE)
  131|     if not text:
  132|         return []
  133|     rows = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
  134|     pending = [r for r in rows if r.get("status") == "pending"]
  135|     return pending[:n]

### scripts.context.build_context:_render_findings  (scripts/context/build_context.py:200-210)
  200| def _render_findings() -> str:
  201|     findings = _between(_read(_FINDINGS), "## Findings (non-terminal)",
  202|                         ("## Terminal", "## Funding", "## Schema")) \
  203|         or "[current-findings.md non-terminal section not found]"
  204|     truths = _between(_read(_CLAUDE_MD), "Repository Truths Index",
  205|                       ("## 6.3", "---\n\n## 6.3", "## 6.3")) \
  206|         or "[CLAUDE.md Repository Truths Index not found]"
  207|     parts = [_header("03 · Findings & Evidence", [_FINDINGS, _CLAUDE_MD])]
  208|     parts.append("## Repository Truths Index (thin)\n\n" + truths)
  209|     parts.append("## Findings — full record (non-terminal)\n\n" + findings)
  210|     return "\n\n".join(parts).rstrip() + "\n"

### scripts.context.build_context:_render_dependency_intent  (scripts/context/build_context.py:213-230)
  213| def _render_dependency_intent() -> str:
  214|     parts = [_header("04 · Dependency & Intent", [_INTENT_DIR])]
  215|     intents = sorted(_INTENT_DIR.glob("*.md")) if _INTENT_DIR.exists() else []
  216|     if intents:
  217|         lines = ["## Intent contracts (docs/intent/)", ""]
  218|         for p in intents:
  219|             lines.append(f"- `{p.name}` — {_first_heading(_read(p)) or '(no heading)'}")
  220|         parts.append("\n".join(lines))
  221|     else:
  222|         parts.append("## Intent contracts\n\n[docs/intent/ not found]")
  223|     parts.append(
  224|         "## Dependency & flow maps (authoritative — load on demand, not inlined)\n\n"
  225|         "- `docs/architecture/code-map.generated.md` — module dependency map\n"
  226|         "- `docs/architecture/signal-flow.md` — candle→order end-to-end flow\n"
  227|         "- `docs/architecture/service-boundary-map.md` — service contracts\n"
  228|         "- `docs/architecture/citation-map.generated.md` — symbol → citing docs\n"
  229|     )
  230|     return "\n\n".join(parts).rstrip() + "\n"

### scripts.context.build_context:_first_heading  (scripts/context/build_context.py:138-143)
  138| def _first_heading(text: str) -> str:
  139|     for ln in text.splitlines():
  140|         s = ln.strip()
  141|         if s.startswith("#"):
  142|             return s.lstrip("# ").strip()
  143|     return ""

### scripts.context.build_context:_render_handoff  (scripts/context/build_context.py:233-251)
  233| def _render_handoff() -> str:
  234|     parts = [_header("05 · Handoff & Protocol", [_ROLES_DIR, _HANDOFF])]
  235|     roles = sorted(_ROLES_DIR.glob("ROLE_*.md")) if _ROLES_DIR.exists() else []
  236|     if roles:
  237|         lines = ["## Roles (frozen — multi_llm/roles/)", ""]
  238|         for p in roles:
  239|             lines.append(f"- `{p.name}` — {_first_heading(_read(p)) or '(no heading)'}")
  240|         parts.append("\n".join(lines))
  241|     parts.append(
  242|         "## Mandatory response block (every model, every turn)\n\n"
  243|         "```\nCURRENT_TASK:\nNEXT_10_STEPS:\nCONTEXT_DELTA:\nFOR_NEXT_MODEL:\n"
  244|         "PROMPT_FOR_NEXT_MODEL:\nCONFIRMATION:\n```\n\n"
  245|         "Flow: DeepSeek→Gemini→ChatGPT→Claude→Tests/Findings→Gemini. "
  246|         "Full mandate: `multi_llm/MULTI_LLM_PROTOCOL.md`."
  247|     )
  248|     handoff = _read(_HANDOFF).strip()
  249|     parts.append("## Live handoff state (HANDOFF.md)\n\n"
  250|                  + (handoff if handoff else "[HANDOFF.md not found]"))
  251|     return "\n\n".join(parts).rstrip() + "\n"

### scripts.context.build_context:_render_discussion  (scripts/context/build_context.py:254-261)
  254| def _render_discussion() -> str:
  255|     parts = [_header("06 · Multi-LLM Discussion (so far)", [_LEDGER])]
  256|     if _discussion_digest is None:
  257|         parts.append("_[discussion module unavailable]_")
  258|     else:
  259|         parts.append("## Discussion so far (rewind with "
  260|                      "`python scripts/context/discussion.py --full`)\n\n" + _discussion_digest())
  261|     return "\n\n".join(parts).rstrip() + "\n"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.context.build_context:_read  scripts/context/build_context.py:62  `def _read(path: Path) -> str:`
- scripts.context.build_context:_between  scripts/context/build_context.py:69  `def _between(text: str, start_contains: str, stop_prefixes: tuple[str, ...]) -> str:`  - Lines from the one containing `start_contains` up to (excluding) the next line that
- scripts.context.build_context:_header  scripts/context/build_context.py:100  `def _header(title: str, sources: list[Path]) -> str:`
- multi_llm.discussion:render_digest_from_ledger  src/multi_llm/discussion.py:110  `def render_digest_from_ledger(root: "Path | str | None" = None) -> str:`  - Stable digest for embedding in context/06_DISCUSSION.md. Empty ledger -> placeholder.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], _field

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


============================== PACKET D-0246 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0246 (tier D) - root scripts.context.seed_build_queue:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> parse -> _render
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.context.seed_build_queue:main  (scripts/context/seed_build_queue.py:114-127)
  114| def main() -> None:
  115|     ap = argparse.ArgumentParser(description=__doc__)
  116|     ap.add_argument("--check", action="store_true", help="print to stdout, write nothing")
  117|     args = ap.parse_args()
  118| 
  119|     records = parse()
  120|     content = _render(records)
  121|     if args.check:
  122|         print(content)
  123|         print(f"# {len(records)} stories parsed from {_SPEC.relative_to(_REPO_ROOT).as_posix()}")
  124|         return
  125|     _OUT.parent.mkdir(parents=True, exist_ok=True)
  126|     _OUT.write_text(content, encoding="utf-8")
  127|     print(f"wrote {len(records)} stories -> {_OUT.relative_to(_REPO_ROOT).as_posix()}")

### scripts.context.seed_build_queue:parse  (scripts/context/seed_build_queue.py:45-105)
   45| def parse() -> list[dict]:
   46|     """Parse the spec into ordered story records. Returns [] gracefully if the spec is absent."""
   47|     if not _SPEC.exists():
   48|         return []
   49|     lines = _SPEC.read_text(encoding="utf-8").splitlines()
   50| 
   51|     # First pass: locate epic + story header line numbers in document order.
   52|     epic_at: dict[int, tuple[str, str]] = {}      # lineno -> (epic_num, epic_title)
   53|     story_at: list[tuple[int, str, str]] = []      # (lineno, story_id, title)
   54|     for i, text in enumerate(lines):
   55|         em = _EPIC_RE.match(text)
   56|         if em:
   57|             epic_at[i] = (em.group(1), em.group(2))
   58|             continue
   59|         sm = _STORY_RE.match(text)
   60|         if sm:
   61|             story_at.append((i, sm.group(1), sm.group(2)))
   62| 
   63|     def _epic_for(lineno: int) -> tuple[str, str]:
   64|         best = ("", "")
   65|         for e_ln in sorted(epic_at):
   66|             if e_ln < lineno:
   67|                 best = epic_at[e_ln]
   68|             else:
   69|                 break
   70|         return best
   71| 
   72|     records: list[dict] = []
   73|     prev_id: str | None = None
   74|     for idx, (ln, story_id, title) in enumerate(story_at):
   75|         body_end = story_at[idx + 1][0] if idx + 1 < len(story_at) else len(lines)
   76|         body = "\n".join(lines[ln:body_end])
   77| 
   78|         conf_m = _CONF_RE.search(body)
   79|         confidence = int(conf_m.group(1)) if conf_m else None
   80| 
   81|         cre_m = _CREATOR_RE.search(body)
   82|         kind_m = _KIND_RE.search(body)
   83| 
   84|         files = sorted({m.group(1) for m in _FILE_RE.finditer(body)
   85|                         if not m.group(1).endswith(".md") or "/" in m.group(1)})
   86| 
   87|         epic_num, epic_title = _epic_for(ln)
   88|         rec = {
   89|             "id": f"STORY-{story_id}",
   90|             "epic": int(epic_num) if epic_num else None,
   91|             "epic_title": epic_title,
   92|             "title": title,
   93|             "status": "pending",
   94|             "confidence": confidence,
   95|             "files": files,
   96|             "depends_on": [prev_id] if prev_id else [],
   97|             # Jira-convention author; defaults to Claude when the spec omits it.
   98|             "creator": cre_m.group(1) if cre_m else "Claude",
   99|         }
  100|         # Population class (implementation / governance / artifact) — omitted when unclassified.
  101|         if kind_m:
  102|             rec["kind"] = kind_m.group(1)
  103|         records.append(rec)
  104|         prev_id = f"STORY-{story_id}"
  105|     return records
TRIVIAL (omitted, <= 4 lines): _render

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0266 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0266 (tier D) - root scripts.evaluation.gold_remap:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): looks_historical_path -> pick_living_twin [i] -> remap_domains [i] -> _utc [i]
- Called from: scripts.evaluation.gold_remap:main, scripts.evaluation.gold_remap:remap_question

CODE (only these functions are under review; STUBS are context only)
### scripts.evaluation.gold_remap:looks_historical_path  (scripts/evaluation/gold_remap.py:219-230)
  219| def looks_historical_path(p: str) -> bool:
  220|     low = p.lower()
  221|     return any(
  222|         x in low
  223|         for x in (
  224|             "implementation_plan",
  225|             "/historical/",
  226|             "/archive/",
  227|             "_archived",
  228|             "/plans/",
  229|         )
  230|     )

### scripts.evaluation.gold_remap:pick_living_twin  (scripts/evaluation/gold_remap.py:152-176)
  152| def pick_living_twin(path: str, by_base: dict[str, list[str]], indexed: set[str]) -> str | None:
  153|     """If HISTORICAL/plan path has a CURRENT-looking twin with same basename, return it."""
  154|     n = _norm(path)
  155|     if n in indexed:
  156|         return None
  157|     base = _basename(n).lower()
  158|     stem = _stem(n).lower()
  159|     cands = list(dict.fromkeys(by_base.get(base, []) + by_base.get(stem, [])))
  160|     # Prefer non-historical / non-plan paths
  161|     def score(fp: str) -> tuple[int, int, str]:
  162|         low = fp.lower()
  163|         pen = 0
  164|         if "implementation_plan" in low or "/historical/" in low or "/archive/" in low:
  165|             pen += 10
  166|         if "/docs/governance/" in low and low.endswith(".jsonl"):
  167|             pen += 5
  168|         if low.startswith("src/") or low.startswith("docs/architecture/"):
  169|             pen -= 3
  170|         return (pen, len(fp), fp)
  171| 
  172|     cands = sorted(cands, key=score)
  173|     for c in cands:
  174|         if c != n:
  175|             return c
  176|     return None

### scripts.evaluation.gold_remap:remap_domains  (scripts/evaluation/gold_remap.py:199-216)
  199| def remap_domains(domains: list[str]) -> tuple[list[str], list[str]]:
  200|     legacy = list(domains)
  201|     mapped: list[str] = []
  202|     seen: set[str] = set()
  203|     for d in domains:
  204|         key = (d or "").strip()
  205|         tc = DOMAIN_TO_TRUTH.get(key.lower(), key.upper() if key.isupper() else None)
  206|         if tc is None:
  207|             # already a truth class?
  208|             up = key.upper()
  209|             if up in {"CURRENT", "INTENDED", "RECORDED", "REFERENCE", "HISTORICAL"}:
  210|                 tc = up
  211|             else:
  212|                 continue
  213|         if tc not in seen:
  214|             seen.add(tc)
  215|             mapped.append(tc)
  216|     return mapped, legacy
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.evaluation.gold_remap:_norm  scripts/evaluation/gold_remap.py:62  `def _norm(p: str) -> str:`
- scripts.evaluation.gold_remap:_basename  scripts/evaluation/gold_remap.py:66  `def _basename(p: str) -> str:`
- scripts.evaluation.gold_remap:_stem  scripts/evaluation/gold_remap.py:70  `def _stem(p: str) -> str:`
TRIVIAL (omitted, <= 4 lines): _utc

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


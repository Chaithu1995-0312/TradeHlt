EPIC-86 TIER D batch 28 (wave D1): 2 flows, ~1344 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0159 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0159 (tier D) - root scripts.analysis.phase1_shadow_memory_subsystem_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _install_patches -> _close_open -> _build_artifact -> _git_provenance -> _rates -> _render_md -> _render_note
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_memory_subsystem_probe:main  (scripts/analysis/phase1_shadow_memory_subsystem_probe.py:673-731)
  673| def main() -> int:
  674|     p = argparse.ArgumentParser(description=__doc__)
  675|     p.add_argument("--csv", default=_DEFAULT_CSV)
  676|     p.add_argument("--instrument", default=_DEFAULT_INSTRUMENT)
  677|     p.add_argument(
  678|         "--output",
  679|         default=str(
  680|             _ROOT / "results" / "analysis" / "phase1_resolver_replay" / "memory_subsystem_probe_run"
  681|         ),
  682|     )
  683|     args = p.parse_args()
  684| 
  685|     _OUT_DIR.mkdir(parents=True, exist_ok=True)
  686|     Path(args.output).mkdir(parents=True, exist_ok=True)
  687|     _NOTE_MD.parent.mkdir(parents=True, exist_ok=True)
  688| 
  689|     # reset class-level counters
  690|     for attr, val in list(_Probe.__dict__.items()):
  691|         if attr.startswith("_") and not attr.startswith("__"):
  692|             continue
  693|         if callable(val):
  694|             continue
  695|         if isinstance(val, list):
  696|             setattr(_Probe, attr, [])
  697|         elif isinstance(val, int):
  698|             setattr(_Probe, attr, 0)
  699|         elif val is None or attr == "open_memory":
  700|             setattr(_Probe, attr, None)
  701| 
  702|     restore = _install_patches()
  703|     try:
  704|         crt_cfg = load_prod_config_from_registry(PROD_VERSION, args.instrument)
  705|         cfg = BacktestConfig.from_prod_config(
  706|             instrument=args.instrument,
  707|             pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(args.instrument, 0.0001),
  708|             crt_config=crt_cfg, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  709|         cfg.instrument = args.instrument
  710|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(args.instrument, 0.0001)
  711|         loader = CandleLoader(args.csv, args.instrument)
  712|         runner = BacktestRunner(
  713|             cfg, csv_path=args.csv,
  714|             overrides={"diagnostic": "phase1_shadow_memory_subsystem_probe"},
  715|         )
  716|         runner.run(loader.stream(), loader.count(), args.output)
  717|     finally:
  718|         restore()
  719| 
  720|     artifact = _build_artifact(args.csv, args.instrument, args.output)
  721|     _ARTIFACT_JSON.write_text(json.dumps(artifact, indent=2, default=str), encoding="utf-8")
  722|     md = _render_md(artifact)
  723|     _ARTIFACT_MD.write_text(md, encoding="utf-8")
  724|     note = _render_note(artifact)
  725|     _NOTE_MD.write_text(note, encoding="utf-8")
  726| 
  727|     safe_print(md)
  728|     safe_print(f"\nWrote: {_ARTIFACT_JSON}")
  729|     safe_print(f"Wrote: {_ARTIFACT_MD}")
  730|     safe_print(f"Wrote: {_NOTE_MD}")
  731|     return 0

### scripts.analysis.phase1_shadow_memory_subsystem_probe:_install_patches  (scripts/analysis/phase1_shadow_memory_subsystem_probe.py:122-352)
  122| def _install_patches():
  123|     orig_reset = StateMachine.reset_to_range
  124|     orig_to_shadow = StateMachine.try_range_to_shadow_pending
  125|     orig_to_exp = StateMachine.try_shadow_pending_to_expansion
  126|     orig_process = CRTEngine.process_candle
  127| 
  128|     def patched_reset(self, state, reason, candle=None, ev_logger=None):
  129|         create_shadow = (
  130|             state.current_state == CRTState.DISPLACEMENT
  131|             and state.displacement_candle is not None
  132|             and "HTF" in reason
  133|         )
  134|         ttl_before = state.pending_displacement_ttl
  135|         if create_shadow:
  136|             # Capture pre-mutation fields that reset will stash
  137|             formed = state._displacement_entry_idx
  138|             direction = state.direction
  139|             src = state.active_range.htf_candle_id if state.active_range else ""
  140|             age = (candle.index - formed) if candle else 0
  141|             created_idx = candle.index if candle else state.current_candle_index
  142|             cfg_ttl = self.config.pending_displacement_ttl_candles
  143|         elif ttl_before > 0:
  144|             # Will clear existing memory (non-HTF reset path)
  145|             pass
  146| 
  147|         orig_reset(self, state, reason, candle, ev_logger)
  148| 
  149|         if create_shadow:
  150|             _Probe.n_created += 1
  151|             if _Probe.open_memory is not None:
  152|                 # Overwrite prior unresolved memory (rare; record)
  153|                 prev = _Probe.open_memory
  154|                 prev["outcome"] = "OVERWRITTEN_BY_NEW_MEMORY"
  155|                 prev["closed_idx"] = created_idx
  156|                 _Probe.open_memory = None
  157|             mem = {
  158|                 "memory_id": _Probe.n_created,
  159|                 "created_idx": created_idx,
  160|                 "timestamp": str(getattr(candle, "timestamp", "")) if candle else "",
  161|                 "formed_idx": formed,
  162|                 "direction": direction.name if direction is not None else "NONE",
  163|                 "source_htf": src,
  164|                 "reason_created": reason,
  165|                 "age_at_reset": age,
  166|                 "ttl_initial": cfg_ttl,
  167|                 "outcome": "OPEN",
  168|                 "closed_idx": None,
  169|                 "bars_alive": None,
  170|                 "shadow_pending_idx": None,
  171|                 "restore_idx": None,
  172|                 "ttl_at_shadow_pending": None,
  173|                 "ttl_at_restore": None,
  174|             }
  175|             _Probe.open_memory = mem
  176|             _Probe.memories.append(mem)
  177|             _Probe.create_records.append({
  178|                 "memory_id": mem["memory_id"],
  179|                 "created_idx": created_idx,
  180|                 "formed_idx": formed,
  181|                 "direction": mem["direction"],
  182|                 "source_htf": src,
  183|                 "ttl_initial": cfg_ttl,
  184|                 "reason": reason,
  185|             })
  186|         elif ttl_before > 0 and not create_shadow:
  187|             # Non-HTF reset expired/cleared existing shadow memory
  188|             _Probe.n_cleared_non_htf += 1
  189|             _close_open(
  190|                 "CLEARED_NON_HTF_RESET",
  191|                 candle.index if candle else -1,
  192|                 {"clear_reason": reason},
  193|             )
  194| 
  195|     def patched_to_shadow(self, state, sweep, ev_logger=None):
  196|         ttl_now = state.pending_displacement_ttl
  197|         ok = orig_to_shadow(self, state, sweep, ev_logger)
  198|         if ok:
  199|             _Probe.n_shadow_pending += 1
  200|             idx = sweep.candle.index if sweep.candle is not None else getattr(sweep, "candle_index", None)
  201|             rec = {
  202|                 "shadow_pending_idx": idx,
  203|                 "timestamp": str(getattr(sweep.candle, "timestamp", "")) if sweep.candle else "",
  204|                 "sweep_dir": sweep.direction.name if sweep.direction else "NONE",
  205|                 "pending_dir": state.pending_displacement_dir.name
  206|                 if state.pending_displacement_dir else "NONE",
  207|                 "ttl_at_entry": ttl_now,
  208|                 "formed_idx": state.pending_displacement_formed_idx,
  209|                 "memory_id": _Probe.open_memory["memory_id"] if _Probe.open_memory else None,
  210|             }
  211|             _Probe.shadow_pending_records.append(rec)
  212|             if _Probe.open_memory is not None:
  213|                 _Probe.open_memory["shadow_pending_idx"] = idx
  214|                 _Probe.open_memory["ttl_at_shadow_pending"] = ttl_now
  215|         return ok
  216| 
  217|     def patched_to_exp(self, state, candle, ev_logger=None):
  218|         ttl_remaining = state.pending_displacement_ttl
  219|         formed = state.pending_displacement_formed_idx
  220|         created_idx = (
  221|             _Probe.open_memory["created_idx"] if _Probe.open_memory else state.pending_displacement_created_idx
  222|         )
  223|         direction = state.pending_displacement_dir
  224|         src = state.pending_displacement_source_htf
  225|         ok = orig_to_exp(self, state, candle, ev_logger)
  226|         if ok:
  227|             _Probe.n_restore_ok += 1
  228|             bars_since_formed = candle.index - formed if formed else None
  229|             bars_since_created = candle.index - created_idx if created_idx else None
  230|             formed_to_collapse = candle.index - formed if formed else None
  231|             rec = {
  232|                 "collapse_idx": candle.index,
  233|                 "timestamp": str(getattr(candle, "timestamp", "")),
  234|                 "formed_idx": formed,
  235|                 "created_idx": created_idx,
  236|                 "direction": direction.name if direction else "NONE",
  237|                 "source_htf": src,
  238|                 "ttl_remaining_at_restore": ttl_remaining,
  239|                 "bars_since_formed": bars_since_formed,
  240|                 "bars_since_memory_created": bars_since_created,
  241|                 "formed_idx_to_collapse_idx_distance": formed_to_collapse,
  242|                 "near_ttl_1": ttl_remaining == 1,
  243|                 "near_ttl_4": ttl_remaining == 4,
  244|                 "known_collapse": candle.index in _KNOWN_COLLAPSE_IDX,
  245|                 "memory_id": _Probe.open_memory["memory_id"] if _Probe.open_memory else None,
  246|             }
  247|             _Probe.restore_records.append(rec)
  248|             _close_open(
  249|                 "RESTORED_TO_EXPANSION",
  250|                 candle.index,
  251|                 {
  252|                     "restore_idx": candle.index,
  253|                     "ttl_at_restore": ttl_remaining,
  254|                 },
  255|             )
  256|         else:
  257|             _Probe.n_restore_fail += 1
  258|             fail = {
  259|                 "candle_index": candle.index,
  260|                 "timestamp": str(getattr(candle, "timestamp", "")),
  261|                 "ttl_remaining": ttl_remaining,
  262|                 "formed_idx": formed,
  263|                 "reason": "try_shadow_pending_to_expansion_returned_false",
  264|                 "memory_id": _Probe.open_memory["memory_id"] if _Probe.open_memory else None,
  265|             }
  266|             _Probe.fail_records.append(fail)
  267|             _close_open("RESTORE_FAILED", candle.index, {"fail": fail})
  268|         return ok
  269| 
  270|     def patched_process(self, candle, htf_candle_id, parent_state=None, parent_objective=None, *args, **kwargs):
  271|         st = self.state
  272|         _Probe._pre_ttl = st.pending_displacement_ttl
  273|         _Probe._pre_candle = st.pending_displacement_candle
  274|         _Probe._pre_dir = st.pending_displacement_dir
  275|         _Probe._pre_formed = st.pending_displacement_formed_idx
  276|         _Probe._pre_created_idx = st.pending_displacement_created_idx
  277|         _Probe._pre_src = st.pending_displacement_source_htf
  278|         _Probe._pre_reason = st.pending_displacement_reason_created
  279|         _Probe._pre_state = st.current_state
  280| 
  281|         action = orig_process(
  282|             self, candle, htf_candle_id,
  283|             parent_state=parent_state,
  284|             parent_objective=parent_objective,
  285|             *args, **kwargs,
  286|         )
  287| 
  288|         # TTL exhaustion on RANGE branch: pending was live, now cleared, and we
  289|         # did not enter SHADOW_PENDING / restore on this bar.
  290|         act = (action or {}).get("action") if isinstance(action, dict) else None
  291|         ttl_after = st.pending_displacement_ttl
  292|         candle_after = st.pending_displacement_candle
  293| 
  294|         if (
  295|             _Probe._pre_ttl > 0
  296|             and _Probe._pre_candle is not None
  297|             and ttl_after == 0
  298|             and candle_after is None
  299|             and act not in (
  300|                 "SHADOW_SWEEP_DETECTED",
  301|                 "SHADOW_EXPANSION_CONFIRMED",
  302|                 "SHADOW_LEAK",
  303|             )
  304|             and _Probe.open_memory is not None
  305|             and _Probe.open_memory.get("outcome") == "OPEN"
  306|         ):
  307|             # Distinguish non-HTF clear (already closed in reset patch) vs TTL tick-out
  308|             # If still OPEN here, this was the RANGE countdown hitting 0.
  309|             _Probe.n_expire_ttl += 1
  310|             exp = {
  311|                 "expire_idx": candle.index,
  312|                 "timestamp": str(getattr(candle, "timestamp", "")),
  313|                 "ttl_was": _Probe._pre_ttl,
  314|                 "formed_idx": _Probe._pre_formed,
  315|                 "created_idx": _Probe._pre_created_idx,
  316|                 "direction": _Probe._pre_dir.name if _Probe._pre_dir else "NONE",
  317|                 "source_htf": _Probe._pre_src,
  318|                 "bars_since_created": candle.index - _Probe._pre_created_idx
  319|                 if _Probe._pre_created_idx else None,
  320|                 "memory_id": _Probe.open_memory["memory_id"],
  321|                 "pre_state": _Probe._pre_state.name if _Probe._pre_state else None,
  322|             }
  323|             _Probe.expire_records.append(exp)
  324|             _close_open("EXPIRED_TTL", candle.index, {"expire": exp})
  325| 
  326|         if act == "SHADOW_LEAK":
  327|             _Probe.n_shadow_leak += 1
  328|             leak = {
  329|                 "candle_index": candle.index,
  330|                 "timestamp": str(getattr(candle, "timestamp", "")),
  331|                 "ttl_pre": _Probe._pre_ttl,
  332|                 "formed_idx": _Probe._pre_formed,
  333|                 "memory_id": _Probe.open_memory["memory_id"] if _Probe.open_memory else None,
  334|             }
  335|             _Probe.leak_records.append(leak)
  336|             if _Probe.open_memory is not None and _Probe.open_memory.get("outcome") == "OPEN":
  337|                 _close_open("SHADOW_LEAK", candle.index, {"leak": leak})
  338| 
  339|         return action
  340| 
  341|     StateMachine.reset_to_range = patched_reset
  342|     StateMachine.try_range_to_shadow_pending = patched_to_shadow
  343|     StateMachine.try_shadow_pending_to_expansion = patched_to_exp
  344|     CRTEngine.process_candle = patched_process
  345| 
  346|     def restore():
  347|         StateMachine.reset_to_range = orig_reset
  348|         StateMachine.try_range_to_shadow_pending = orig_to_shadow
  349|         StateMachine.try_shadow_pending_to_expansion = orig_to_exp
  350|         CRTEngine.process_candle = orig_process
  351| 
  352|     return restore

### scripts.analysis.phase1_shadow_memory_subsystem_probe:_close_open  (scripts/analysis/phase1_shadow_memory_subsystem_probe.py:108-119)
  108| def _close_open(outcome: str, candle_index: int, extra: dict | None = None) -> None:
  109|     mem = _Probe.open_memory
  110|     if mem is None:
  111|         return
  112|     mem["outcome"] = outcome
  113|     mem["closed_idx"] = candle_index
  114|     mem["bars_alive"] = (
  115|         candle_index - mem["created_idx"] if mem.get("created_idx") is not None else None
  116|     )
  117|     if extra:
  118|         mem.update(extra)
  119|     _Probe.open_memory = None

### scripts.analysis.phase1_shadow_memory_subsystem_probe:_build_artifact  (scripts/analysis/phase1_shadow_memory_subsystem_probe.py:361-507)
  361| def _build_artifact(csv_path: str, instrument: str, run_output: str) -> dict:
  362|     if _Probe.open_memory is not None:
  363|         _Probe.n_eof_open += 1
  364|         _close_open("UNRESOLVED_AT_EOF", -1)
  365| 
  366|     n_created = _Probe.n_created
  367|     n_expire = _Probe.n_expire_ttl
  368|     n_shadow = _Probe.n_shadow_pending
  369|     n_restore = _Probe.n_restore_ok
  370| 
  371|     # Load collapses for cross-check
  372|     collapses = []
  373|     if _COLLAPSES.exists():
  374|         collapses = json.loads(_COLLAPSES.read_text(encoding="utf-8"))
  375| 
  376|     known6 = [r for r in _Probe.restore_records if r["collapse_idx"] in _KNOWN_COLLAPSE_IDX]
  377|     ttl_dist = {}
  378|     for r in _Probe.restore_records:
  379|         k = r["ttl_remaining_at_restore"]
  380|         ttl_dist[str(k)] = ttl_dist.get(str(k), 0) + 1
  381| 
  382|     outcome_counts = {}
  383|     for m in _Probe.memories:
  384|         outcome_counts[m["outcome"]] = outcome_counts.get(m["outcome"], 0) + 1
  385| 
  386|     artifact = {
  387|         "artifact": "phase1_shadow_memory_subsystem_census",
  388|         "generated_at": datetime.now(timezone.utc).isoformat(),
  389|         "instrument": instrument,
  390|         "csv_path": csv_path,
  391|         "csv_sha256": _sha256_file(Path(csv_path)),
  392|         "config_version": PROD_VERSION,
  393|         "provenance": _git_provenance(),
  394|         "locked_object": (
  395|             "Unresolved HTF displacement memory preserved through RANGE, "
  396|             "reactivated by matching sweep (sweep.dir == pending_dir) before "
  397|             "TTL expiry → shadow-resume EXPANSION (strength skipped)."
  398|         ),
  399|         "economic_claims_allowed": False,
  400|         "ttl_code_cites": {
  401|             "CRTConfig_default": {
  402|                 "file": "src/config_layer/state_identity.py",
  403|                 "line": 250,
  404|                 "text": "pending_displacement_ttl_candles: int = 4",
  405|             },
  406|             "YAML_lifecycle": {
  407|                 "file": "configs/formulas/market_crt_states.yaml",
  408|                 "line": 351,
  409|                 "text": "pending_displacement_ttl_candles: 4",
  410|             },
  411|             "prod_config": {
  412|                 "file": "configs/production/v2_htfcrt_2026_08.json",
  413|                 "path": "crt_engine.pending_displacement_ttl_candles",
  414|                 "value": 4,
  415|             },
  416|             "assignment_on_create": {
  417|                 "file": "src/config_layer/crt_engine_v2.py",
  418|                 "line": 1901,
  419|                 "text": (
  420|                     "state.pending_displacement_ttl = "
  421|                     "self.config.pending_displacement_ttl_candles"
  422|                 ),
  423|             },
  424|             "create_gate": {
  425|                 "file": "src/config_layer/crt_engine_v2.py",
  426|                 "lines": "1892-1915",
  427|                 "condition": (
  428|                     "current_state==DISPLACEMENT AND displacement_candle "
  429|                     "is not None AND 'HTF' in reason"
  430|                 ),
  431|             },
  432|             "countdown": {
  433|                 "file": "src/config_layer/crt_engine_v2.py",
  434|                 "lines": "2961-2977",
  435|                 "note": (
  436|                     "RANGE branch decrements pending_displacement_ttl when "
  437|                     "candle.index != pending_displacement_created_idx; clears on 0."
  438|                 ),
  439|             },
  440|             "why_4": (
  441|                 "CRTConfig / market_crt_states lifecycle / v2_htfcrt_2026_08 pin "
  442|                 "pending_displacement_ttl_candles=4: candles a pending_displacement "
  443|                 "memory survives after an HTF reset (independent of "
  444|                 "backtest.htf_candles_per_range). Set to 0 to disable. Not derived "
  445|                 "in-engine; config default."
  446|             ),
  447|         },
  448|         "funnel": {
  449|             "n_memories_created": n_created,
  450|             "n_expire_ttl_before_confirming_sweep": n_expire,
  451|             "n_cleared_non_htf_reset": _Probe.n_cleared_non_htf,
  452|             "n_enter_SHADOW_PENDING": n_shadow,
  453|             "n_restore_try_shadow_pending_to_expansion_ok": n_restore,
  454|             "n_restore_fail": _Probe.n_restore_fail,
  455|             "n_shadow_leak": _Probe.n_shadow_leak,
  456|             "n_unresolved_at_eof": _Probe.n_eof_open,
  457|             "outcome_counts": outcome_counts,
  458|             "rates": {
  459|                 "P_SHADOW_PENDING_given_memory_created": _rates(n_shadow, n_created),
  460|                 "P_restore_given_SHADOW_PENDING": _rates(n_restore, n_shadow),
  461|                 "P_expire_ttl_given_memory_created": _rates(n_expire, n_created),
  462|                 "P_cleared_non_htf_given_memory_created": _rates(
  463|                     _Probe.n_cleared_non_htf, n_created
  464|                 ),
  465|                 "P_restore_given_memory_created": _rates(n_restore, n_created),
  466|             },
  467|         },
  468|         "ttl_at_restore_distribution": ttl_dist,
  469|         "known_6_restores": known6,
  470|         "all_restores": _Probe.restore_records,
  471|         "failed_resume_attempts": {
  472|             "try_shadow_false": _Probe.fail_records,
  473|             "shadow_leak": _Probe.leak_records,
  474|             "note": (
  475|                 "Failed resumes are logged here if try_shadow_pending_to_expansion "
  476|                 "returns False or SHADOW_LEAK fires. TTL-exhaustion clears memory "
  477|                 "before a confirming sweep can arm SHADOW_PENDING (same-bar order: "
  478|                 "decrement then detect)."
  479|             ),
  480|         },
  481|         "expire_sample": _Probe.expire_records[:50],
  482|         "n_expire_records": len(_Probe.expire_records),
  483|         "create_sample": _Probe.create_records[:50],
  484|         "shadow_pending_records": _Probe.shadow_pending_records,
  485|         "collapses_json_crosscheck": {
  486|             "path": str(_COLLAPSES),
  487|             "n": len(collapses),
  488|             "candle_indices": [c.get("candle_index") for c in collapses],
  489|             "probe_restore_indices": [r["collapse_idx"] for r in _Probe.restore_records],
  490|             "indices_match": sorted(c.get("candle_index") for c in collapses)
  491|             == sorted(r["collapse_idx"] for r in _Probe.restore_records),
  492|         },
  493|         "bt_summary_crosscheck": {
  494|             "funnel_counts_SHADOW_PENDING_expected": 6,
  495|             "probe_n_SHADOW_PENDING": n_shadow,
  496|             "probe_n_restore": n_restore,
  497|         },
  498|         "run_output": run_output,
  499|         "authority_disclaimer": {
  500|             "economic_claims_allowed": False,
  501|             "note": (
  502|                 "Descriptive census only. No economic claim, no Case reopen, "
  503|                 "no object widening, no freeze mutation."
  504|             ),
  505|         },
  506|     }
  507|     return artifact

### scripts.analysis.phase1_shadow_memory_subsystem_probe:_git_provenance  (scripts/analysis/phase1_shadow_memory_subsystem_probe.py:67-77)
   67| def _git_provenance() -> dict:
   68|     try:
   69|         sha = subprocess.check_output(
   70|             ["git", "rev-parse", "HEAD"], cwd=_ROOT, text=True
   71|         ).strip()
   72|         dirty = bool(subprocess.check_output(
   73|             ["git", "status", "--porcelain"], cwd=_ROOT, text=True
   74|         ).strip())
   75|         return {"git_sha": sha, "tree_dirty": dirty}
   76|     except Exception as e:
   77|         return {"git_sha": None, "tree_dirty": None, "error": str(e)}

### scripts.analysis.phase1_shadow_memory_subsystem_probe:_render_md  (scripts/analysis/phase1_shadow_memory_subsystem_probe.py:510-608)
  510| def _render_md(a: dict) -> str:
  511|     f = a["funnel"]
  512|     r = f["rates"]
  513|     lines = [
  514|         "# Phase-1 shadow memory subsystem census",
  515|         "",
  516|         f"**Instrument:** {a['instrument']}  **Config:** {a['config_version']}  "
  517|         f"**CSV SHA256:** {a['csv_sha256'][:16]}…",
  518|         f"**generated_at (UTC):** {a['generated_at']}",
  519|         f"**economic_claims_allowed:** {a['economic_claims_allowed']}",
  520|         "",
  521|         "## Locked object",
  522|         "",
  523|         a["locked_object"],
  524|         "",
  525|         "## Q1 — Why / where is pending_ttl = 4 set?",
  526|         "",
  527|         a["ttl_code_cites"]["why_4"],
  528|         "",
  529|         "| Cite | Location | Text |",
  530|         "|---|---|---|",
  531|     ]
  532|     for key in (
  533|         "CRTConfig_default",
  534|         "YAML_lifecycle",
  535|         "prod_config",
  536|         "assignment_on_create",
  537|         "create_gate",
  538|         "countdown",
  539|     ):
  540|         c = a["ttl_code_cites"][key]
  541|         loc = c.get("file", "")
  542|         if "line" in c:
  543|             loc += f":{c['line']}"
  544|         elif "lines" in c:
  545|             loc += f":{c['lines']}"
  546|         elif "path" in c:
  547|             loc += f" `{c['path']}`={c.get('value')}"
  548|         text = c.get("text") or c.get("condition") or c.get("note") or ""
  549|         lines.append(f"| {key} | `{loc}` | {text} |")
  550| 
  551|     lines += [
  552|         "",
  553|         "## Funnel (measured)",
  554|         "",
  555|         "| Stage | Count | Rate vs created |",
  556|         "|---|---:|---:|",
  557|         f"| Memories created (DISPLACEMENT HTF-reset → pending_*) | {f['n_memories_created']} | 1.000 |",
  558|         f"| Expire TTL before confirming sweep | {f['n_expire_ttl_before_confirming_sweep']} | {r['P_expire_ttl_given_memory_created']} |",
  559|         f"| Cleared by non-HTF reset | {f['n_cleared_non_htf_reset']} | {r['P_cleared_non_htf_given_memory_created']} |",
  560|         f"| Enter SHADOW_PENDING | {f['n_enter_SHADOW_PENDING']} | {r['P_SHADOW_PENDING_given_memory_created']} |",
  561|         f"| Restore OK (try_shadow_pending_to_expansion) | {f['n_restore_try_shadow_pending_to_expansion_ok']} | {r['P_restore_given_memory_created']} |",
  562|         f"| Restore fail (try_shadow false) | {f['n_restore_fail']} | — |",
  563|         f"| SHADOW_LEAK | {f['n_shadow_leak']} | — |",
  564|         f"| Unresolved at EOF | {f['n_unresolved_at_eof']} | — |",
  565|         "",
  566|         "### Conditional rates",
  567|         "",
  568|         f"- P(SHADOW_PENDING | memory created) = **{r['P_SHADOW_PENDING_given_memory_created']}**",
  569|         f"- P(restore | SHADOW_PENDING) = **{r['P_restore_given_SHADOW_PENDING']}**",
  570|         f"- P(expire TTL | memory created) = **{r['P_expire_ttl_given_memory_created']}**",
  571|         "",
  572|         f"Outcome breakdown: `{f['outcome_counts']}`",
  573|         "",
  574|         "## Known-6 restores — TTL remaining / distances",
  575|         "",
  576|         "| collapse_idx | formed_idx | created_idx | ttl_remaining | bars_since_formed | bars_since_created | formed→collapse | near TTL=1? | near TTL=4? |",
  577|         "|---:|---:|---:|---:|---:|---:|---:|---|---|",
  578|     ]
  579|     for rec in a["known_6_restores"]:
  580|         lines.append(
  581|             f"| {rec['collapse_idx']} | {rec['formed_idx']} | {rec['created_idx']} | "
  582|             f"{rec['ttl_remaining_at_restore']} | {rec['bars_since_formed']} | "
  583|             f"{rec['bars_since_memory_created']} | {rec['formed_idx_to_collapse_idx_distance']} | "
  584|             f"{rec['near_ttl_1']} | {rec['near_ttl_4']} |"
  585|         )
  586|     lines += [
  587|         "",
  588|         f"**TTL-at-restore distribution (all restores):** `{a['ttl_at_restore_distribution']}`",
  589|         "",
  590|         "## Failed / false resume attempts",
  591|         "",
  592|         f"- try_shadow_pending_to_expansion returned False: **{len(a['failed_resume_attempts']['try_shadow_false'])}**",
  593|         f"- SHADOW_LEAK: **{len(a['failed_resume_attempts']['shadow_leak'])}**",
  594|         "",
  595|         a["failed_resume_attempts"]["note"],
  596|         "",
  597|         "## Cross-checks",
  598|         "",
  599|         f"- collapses.json indices match probe restores: "
  600|         f"**{a['collapses_json_crosscheck']['indices_match']}**",
  601|         f"- bt funnel SHADOW_PENDING expected 6; probe={a['bt_summary_crosscheck']['probe_n_SHADOW_PENDING']}; "
  602|         f"restores={a['bt_summary_crosscheck']['probe_n_restore']}",
  603|         "",
  604|         "## Authority",
  605|         "",
  606|         a["authority_disclaimer"]["note"],
  607|     ]
  608|     return "\n".join(lines) + "\n"

### scripts.analysis.phase1_shadow_memory_subsystem_probe:_render_note  (scripts/analysis/phase1_shadow_memory_subsystem_probe.py:611-670)
  611| def _render_note(a: dict) -> str:
  612|     f = a["funnel"]
  613|     r = f["rates"]
  614|     ttl_vals = [x["ttl_remaining_at_restore"] for x in a["known_6_restores"]]
  615|     near1 = sum(1 for t in ttl_vals if t == 1)
  616|     near4 = sum(1 for t in ttl_vals if t == 4)
  617|     return "\n".join([
  618|         "# Phase-1 SHADOW memory subsystem note",
  619|         "",
  620|         "**Status:** DESCRIPTIVE ONLY · `economic_claims_allowed=false` · no Case reopen · no object widening · no freeze work · no OB/PDH/liquidity expansion",
  621|         "",
  622|         f"**Corpus:** Phase-1 XAUUSD · csv sha256 `{a['csv_sha256'][:16]}…` · config `{a['config_version']}`",
  623|         f"**Artifact:** `results/analysis/phase1_resolver_replay/event_census/memory_subsystem.json`",
  624|         "",
  625|         "## Locked object",
  626|         "",
  627|         a["locked_object"],
  628|         "",
  629|         "## Q1 — pending_ttl = 4",
  630|         "",
  631|         a["ttl_code_cites"]["why_4"],
  632|         "",
  633|         "Primary cites:",
  634|         f"- `{a['ttl_code_cites']['CRTConfig_default']['file']}:{a['ttl_code_cites']['CRTConfig_default']['line']}`",
  635|         f"- `{a['ttl_code_cites']['YAML_lifecycle']['file']}:{a['ttl_code_cites']['YAML_lifecycle']['line']}`",
  636|         f"- `{a['ttl_code_cites']['prod_config']['file']}` → `{a['ttl_code_cites']['prod_config']['path']}=4`",
  637|         f"- assignment `{a['ttl_code_cites']['assignment_on_create']['file']}:{a['ttl_code_cites']['assignment_on_create']['line']}` on HTF-DISPLACEMENT reset create gate (`crt_engine_v2.py:1892-1915`)",
  638|         "",
  639|         "## Funnel table",
  640|         "",
  641|         "| Stage | N |",
  642|         "|---|---:|",
  643|         f"| Created | {f['n_memories_created']} |",
  644|         f"| Expire TTL before confirming sweep | {f['n_expire_ttl_before_confirming_sweep']} |",
  645|         f"| Cleared non-HTF reset | {f['n_cleared_non_htf_reset']} |",
  646|         f"| SHADOW_PENDING | {f['n_enter_SHADOW_PENDING']} |",
  647|         f"| Restore → EXPANSION | {f['n_restore_try_shadow_pending_to_expansion_ok']} |",
  648|         "",
  649|         f"- P(SHADOW_PENDING \\| created) = **{r['P_SHADOW_PENDING_given_memory_created']}**",
  650|         f"- P(restore \\| SHADOW_PENDING) = **{r['P_restore_given_SHADOW_PENDING']}**",
  651|         f"- P(expire \\| created) = **{r['P_expire_ttl_given_memory_created']}**",
  652|         "",
  653|         "## Known-6 TTL-at-restore",
  654|         "",
  655|         f"TTL remaining values: `{ttl_vals}` · near TTL=1: **{near1}/6** · near TTL=4: **{near4}/6** · distribution `{a['ttl_at_restore_distribution']}`",
  656|         "",
  657|         "See `memory_subsystem.md` for per-row formed_idx → collapse_idx distances.",
  658|         "",
  659|         "## Failed resumes near expiry",
  660|         "",
  661|         f"try_shadow false={len(a['failed_resume_attempts']['try_shadow_false'])}; "
  662|         f"SHADOW_LEAK={len(a['failed_resume_attempts']['shadow_leak'])}.",
  663|         "",
  664|         "## Blockers",
  665|         "",
  666|         "- Object scarcity unchanged: restores n=6 ≪ 30 (power floor from prior notes).",
  667|         "- Non-HTF clears and TTL expires both terminate memory without SHADOW_PENDING; they are separate exit channels in the funnel.",
  668|         "- Measure-only monkeypatch; production semantics unchanged.",
  669|         "",
  670|     ]) + "\n"
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
TRIVIAL (omitted, <= 4 lines): _rates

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


============================== PACKET D-0161#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0161#1/2 (tier D) - root scripts.analysis.phase1_shadow_memory_timing_race_mine:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_events -> _sweeps_in_range -> _classify_near_miss -> _ctr
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_memory_timing_race_mine:main  (scripts/analysis/phase1_shadow_memory_timing_race_mine.py:133-790)  [WINDOW 133-482 of a 658-line function: names defined above line 133 are out of view - list them under Need to see, do not guess]
  133| def main():
  134|     ce = json.loads(_CREATE_EXPIRE.read_text(encoding="utf-8"))
  135|     ms = json.loads(_MEMORY_SUB.read_text(encoding="utf-8"))
  136|     try:
  137|         st = json.loads(_STRUCTURE.read_text(encoding="utf-8"))
  138|     except Exception:
  139|         st = None
  140|     try:
  141|         collapses = json.loads(_COLLAPSES.read_text(encoding="utf-8"))
  142|     except Exception:
  143|         collapses = None
  144| 
  145|     expire_rows = ce["q2_expire_45_distribution"]["expire_rows"]
  146|     restore_rows = ce["restore_rows_enriched"]
  147|     shadow_recs = {r["memory_id"]: r for r in ms["shadow_pending_records"]}
  148| 
  149|     sweeps, sweeps_by_idx, transitions = _load_events(_EVENTS)
  150| 
  151|     # Map restore collapse/shadow indices
  152|     shadow_by_mem = {r["memory_id"]: r for r in ms["shadow_pending_records"]}
  153| 
  154|     now_utc = datetime.now(timezone.utc)
  155|     now_ist = now_utc.astimezone(IST)
  156| 
  157|     # Engine order citation (descriptive)
  158|     engine_order = {
  159|         "file": "src/config_layer/crt_engine_v2.py",
  160|         "RANGE_branch_order": [
  161|             "1_decrement_pending_displacement_ttl (skip created_idx bar)",
  162|             "2_if_ttl_hits_0_clear_pending_displacement_candle/dir",
  163|             "3_detect_sweep",
  164|             "4_if_pending_candle_and_sweep.dir==pending_dir → SHADOW_PENDING (no SWEEP event)",
  165|             "5_else_if_sweep → record SWEEP event + try_range_to_sweep",
  166|         ],
  167|         "implication": (
  168|             "On the expire bar (ttl 1→0) memory is cleared BEFORE sweep detect; "
  169|             "a same-dir sweep on expire_idx cannot restore. Confirming same-dir "
  170|             "sweeps on live bars take SHADOW path and do not emit SWEEP events."
  171|         ),
  172|         "live_window_definition": (
  173|             "For TTL=4 expire with expire_idx=created_idx+4: live usable bars are "
  174|             "[created_idx, expire_idx) i.e. created_idx .. created_idx+3 inclusive. "
  175|             "expire_idx is post-clear for shadow purposes."
  176|         ),
  177|     }
  178| 
  179|     expire_analyzed = []
  180|     for er in expire_rows:
  181|         mid = er["memory_id"]
  182|         pending_dir = er["direction"]
  183|         created = er["created_idx"]
  184|         expire_idx = er["expire_idx"]
  185|         # live window [created, expire)
  186|         live_lo, live_hi = created, expire_idx
  187|         live_same, live_opp, live_other = _sweeps_in_range(
  188|             sweeps_by_idx, live_lo, live_hi, pending_dir
  189|         )
  190|         # expire bar itself
  191|         exp_same, exp_opp, exp_other = _sweeps_in_range(
  192|             sweeps_by_idx, expire_idx, expire_idx + 1, pending_dir
  193|         )
  194|         # post horizon: expire_idx+1 .. expire_idx+POST_EXPIRY_HORIZON inclusive
  195|         post_lo = expire_idx + 1
  196|         post_hi = expire_idx + 1 + POST_EXPIRY_HORIZON
  197|         post_same, post_opp, post_other = _sweeps_in_range(
  198|             sweeps_by_idx, post_lo, post_hi, pending_dir
  199|         )
  200|         # also include expire bar same-dir in "after expiry" aggregate
  201|         after_same = exp_same + post_same
  202|         after_opp = exp_opp + post_opp
  203| 
  204|         tags = _classify_near_miss(
  205|             live_same, live_opp, exp_same, exp_opp, post_same, post_opp
  206|         )
  207| 
  208|         # STATE_TRANSITION during live window (did anything leave RANGE?)
  209|         live_trans = [
  210|             t
  211|             for t in transitions
  212|             if t["candle_index"] is not None
  213|             and live_lo <= t["candle_index"] < live_hi
  214|         ]
  215|         leave_range = [
  216|             t
  217|             for t in live_trans
  218|             if t.get("state_from") == "RANGE" and t.get("state_to") not in (None, "RANGE")
  219|         ]
  220| 
  221|         expire_analyzed.append(
  222|             {
  223|                 "cohort": "EXPIRE_TTL",
  224|                 "memory_id": mid,
  225|                 "pending_dir": pending_dir,
  226|                 "age_at_reset": er["age_at_reset"],
  227|                 "source_htf": er["source_htf"],
  228|                 "session_hour_bucket_broker_local": er["session_hour_bucket_broker_local"],
  229|                 "hour_broker_local": er["hour_broker_local"],
  230|                 "created_idx": created,
  231|                 "expire_idx": expire_idx,
  232|                 "formed_idx": er["formed_idx"],
  233|                 "bars_since_created": er["bars_since_created"],
  234|                 "ttl_was": er["ttl_was"],
  235|                 "pre_state": er["pre_state"],
  236|                 "live_window": [live_lo, live_hi],
  237|                 "live_window_bars": list(range(live_lo, live_hi)),
  238|                 "n_live_same_dir_SWEEP_events": len(live_same),
  239|                 "n_live_opposite_dir_SWEEP_events": len(live_opp),
  240|                 "n_expire_bar_same_dir_SWEEP": len(exp_same),
  241|                 "n_expire_bar_opposite_dir_SWEEP": len(exp_opp),
  242|                 "n_post_horizon_same_dir_SWEEP": len(post_same),
  243|                 "n_post_horizon_opposite_dir_SWEEP": len(post_opp),
  244|                 "n_after_expiry_incl_expire_bar_same_dir": len(after_same),
  245|                 "n_after_expiry_incl_expire_bar_opposite_dir": len(after_opp),
  246|                 "live_same_dir_events": live_same,
  247|                 "live_opposite_dir_events": live_opp,
  248|                 "expire_bar_sweeps": exp_same + exp_opp + exp_other,
  249|                 "post_horizon_sweeps": post_same + post_opp + post_other,
  250|                 "near_miss_tags": tags,
  251|                 "n_state_transitions_in_live_window": len(live_trans),
  252|                 "n_leave_RANGE_in_live_window": len(leave_range),
  253|                 "leave_RANGE_in_live_window": leave_range[:10],
  254|                 "htf_class": "UNAVAILABLE_BEYOND_SOURCE_HTF_ID",
  255|                 "parent_crt": "UNAVAILABLE_IN_EXPIRE_PROBE_RECORDS",
  256|             }
  257|         )
  258| 
  259|     restore_analyzed = []
  260|     for rr in restore_rows:
  261|         mid = rr["memory_id"]
  262|         pending_dir = rr["direction"]
  263|         created = rr["created_idx"]
  264|         shadow = shadow_by_mem.get(mid, {})
  265|         shadow_idx = shadow.get("shadow_pending_idx")
  266|         collapse_idx = rr["collapse_idx"]
  267|         # live window until confirming shadow bar inclusive for restore path
  268|         # usable bars [created, shadow_idx] inclusive; confirming bar takes SHADOW path
  269|         if shadow_idx is None:
  270|             live_lo, live_hi_excl = created, collapse_idx + 1
  271|             confirm_idx = collapse_idx
  272|         else:
  273|             live_lo, live_hi_excl = created, shadow_idx  # sweeps before confirm
  274|             confirm_idx = shadow_idx
  275| 
  276|         live_same, live_opp, live_other = _sweeps_in_range(
  277|             sweeps_by_idx, live_lo, live_hi_excl, pending_dir
  278|         )
  279|         # confirming bar: expect NO SWEEP event (SHADOW path)
  280|         conf_same, conf_opp, conf_other = _sweeps_in_range(
  281|             sweeps_by_idx, confirm_idx, confirm_idx + 1, pending_dir
  282|         )
  283| 
  284|         restore_analyzed.append(
  285|             {
  286|                 "cohort": "RESTORE",
  287|                 "memory_id": mid,
  288|                 "pending_dir": pending_dir,
  289|                 "age_at_reset": rr["age_at_reset"],
  290|                 "source_htf": rr["source_htf"],
  291|                 "session_hour_bucket_broker_local": rr["session_hour_bucket_broker_local"],
  292|                 "hour_broker_local": rr["hour_broker_local"],
  293|                 "created_idx": created,
  294|                 "shadow_pending_idx": shadow_idx,
  295|                 "collapse_idx": collapse_idx,
  296|                 "formed_idx": rr["formed_idx"],
  297|                 "bars_since_memory_created": rr["bars_since_memory_created"],
  298|                 "ttl_remaining_at_restore": rr["ttl_remaining_at_restore"],
  299|                 "live_window_before_confirm": [live_lo, live_hi_excl],
  300|                 "n_live_same_dir_SWEEP_events_before_confirm": len(live_same),
  301|                 "n_live_opposite_dir_SWEEP_events_before_confirm": len(live_opp),
  302|                 "confirm_bar_has_SWEEP_event": bool(conf_same or conf_opp or conf_other),
  303|                 "confirm_bar_SWEEP_events": conf_same + conf_opp + conf_other,
  304|                 "matching_confirm_via": "STATE_TRANSITION_RANGE_TO_SHADOW_PENDING",
  305|                 "sweep_dir_at_shadow": shadow.get("sweep_dir"),
  306|                 "pending_dir_at_shadow": shadow.get("pending_dir"),
  307|                 "dirs_match_at_shadow": shadow.get("sweep_dir") == shadow.get("pending_dir"),
  308|                 "parent_crt": rr.get("parent_crt"),
  309|                 "htf_class": (
  310|                     rr.get("parent_crt", {}).get("htf_state")
  311|                     if isinstance(rr.get("parent_crt"), dict)
  312|                     else "UNAVAILABLE"
  313|                 ),
  314|             }
  315|         )
  316| 
  317|     # Contingency tables
  318|     def cohort_table(rows, key):
  319|         return {
  320|             "RESTORE": _ctr([r[key] for r in restore_analyzed]),
  321|             "EXPIRE_TTL": _ctr([r[key] for r in expire_analyzed]),
  322|         }
  323| 
  324|     # Near-miss summary for expires
  325|     tag_ctr = Counter()
  326|     for r in expire_analyzed:
  327|         for t in r["near_miss_tags"]:
  328|             tag_ctr[t] += 1
  329| 
  330|     # Primary mutual-exclusive near-miss class (priority order)
  331|     primary_classes = []
  332|     for r in expire_analyzed:
  333|         tags = r["near_miss_tags"]
  334|         if "SAME_DIR_SWEEP_EVENT_DURING_LIVE_TTL_UNEXPECTED" in tags:
  335|             primary = "UNEXPECTED_LIVE_SAME_DIR_SWEEP_EVENT"
  336|         elif "OPPOSITE_DIR_SWEEP_DURING_LIVE_TTL" in tags:
  337|             primary = "WRONG_DIR_SWEEP_DURING_LIVE_TTL"
  338|         elif "SAME_DIR_SWEEP_ON_EXPIRE_BAR_AFTER_TTL_CLEAR" in tags:
  339|             primary = "SAME_DIR_ON_EXPIRE_BAR_TOO_LATE"
  340|         elif "SAME_DIR_SWEEP_AFTER_EXPIRY_WITHIN_HORIZON" in tags:
  341|             primary = "SAME_DIR_AFTER_EXPIRY_WITHIN_HORIZON"
  342|         elif "OPPOSITE_DIR_SWEEP_ON_EXPIRE_BAR" in tags or "OPPOSITE_DIR_SWEEP_AFTER_EXPIRY_WITHIN_HORIZON" in tags:
  343|             primary = "ONLY_OPPOSITE_DIR_AROUND_EXPIRY"
  344|         else:
  345|             primary = "NO_SWEEP_IN_LIVE_OR_POST_HORIZON"
  346|         r["primary_near_miss_class"] = primary
  347|         primary_classes.append(primary)
  348| 
  349|     primary_ctr = _ctr(primary_classes)
  350| 
  351|     # Cross: pending_dir x outcome
  352|     dir_outcome = {
  353|         "RESTORE": _ctr([r["pending_dir"] for r in restore_analyzed]),
  354|         "EXPIRE_TTL": _ctr([r["pending_dir"] for r in expire_analyzed]),
  355|     }
  356|     age_outcome = {
  357|         "RESTORE": _ctr([r["age_at_reset"] for r in restore_analyzed]),
  358|         "EXPIRE_TTL": _ctr([r["age_at_reset"] for r in expire_analyzed]),
  359|     }
  360|     sess_outcome = {
  361|         "RESTORE": _ctr([r["session_hour_bucket_broker_local"] for r in restore_analyzed]),
  362|         "EXPIRE_TTL": _ctr([r["session_hour_bucket_broker_local"] for r in expire_analyzed]),
  363|     }
  364| 
  365|     # age_at_reset x near-miss primary among expires
  366|     age_x_near = defaultdict(Counter)
  367|     for r in expire_analyzed:
  368|         age_x_near[r["age_at_reset"]][r["primary_near_miss_class"]] += 1
  369|     age_x_near = {str(k): dict(v) for k, v in sorted(age_x_near.items())}
  370| 
  371|     dir_x_near = defaultdict(Counter)
  372|     for r in expire_analyzed:
  373|         dir_x_near[r["pending_dir"]][r["primary_near_miss_class"]] += 1
  374|     dir_x_near = {k: dict(v) for k, v in dir_x_near.items()}
  375| 
  376|     sess_x_near = defaultdict(Counter)
  377|     for r in expire_analyzed:
  378|         sess_x_near[r["session_hour_bucket_broker_local"]][r["primary_near_miss_class"]] += 1
  379|     sess_x_near = {k: dict(v) for k, v in sess_x_near.items()}
  380| 
  381|     # Aggregate sweep counts
  382|     def sum_field(rows, field):
  383|         return sum(r[field] for r in rows)
  384| 
  385|     expire_sweep_aggs = {
  386|         "n_expire": len(expire_analyzed),
  387|         "sum_live_same_dir_SWEEP_events": sum_field(expire_analyzed, "n_live_same_dir_SWEEP_events"),
  388|         "sum_live_opposite_dir_SWEEP_events": sum_field(
  389|             expire_analyzed, "n_live_opposite_dir_SWEEP_events"
  390|         ),
  391|         "n_expire_with_any_live_SWEEP": sum(
  392|             1
  393|             for r in expire_analyzed
  394|             if r["n_live_same_dir_SWEEP_events"] + r["n_live_opposite_dir_SWEEP_events"] > 0
  395|         ),
  396|         "n_expire_with_same_dir_on_expire_bar": sum(
  397|             1 for r in expire_analyzed if r["n_expire_bar_same_dir_SWEEP"] > 0
  398|         ),
  399|         "n_expire_with_same_dir_in_post_horizon": sum(
  400|             1 for r in expire_analyzed if r["n_post_horizon_same_dir_SWEEP"] > 0
  401|         ),
  402|         "n_expire_with_same_dir_after_incl_expire_bar": sum(
  403|             1
  404|             for r in expire_analyzed
  405|             if r["n_after_expiry_incl_expire_bar_same_dir"] > 0
  406|         ),
  407|         "n_expire_with_leave_RANGE_in_live_window": sum(
  408|             1 for r in expire_analyzed if r["n_leave_RANGE_in_live_window"] > 0
  409|         ),
  410|         "primary_near_miss_class_counts": primary_ctr,
  411|         "all_near_miss_tag_counts": dict(tag_ctr),
  412|         "post_expiry_horizon_bars": POST_EXPIRY_HORIZON,
  413|     }
  414| 
  415|     restore_sweep_aggs = {
  416|         "n_restore": len(restore_analyzed),
  417|         "sum_live_opposite_dir_SWEEP_before_confirm": sum_field(
  418|             restore_analyzed, "n_live_opposite_dir_SWEEP_events_before_confirm"
  419|         ),
  420|         "n_restore_with_opposite_dir_before_confirm": sum(
  421|             1
  422|             for r in restore_analyzed
  423|             if r["n_live_opposite_dir_SWEEP_events_before_confirm"] > 0
  424|         ),
  425|         "n_confirm_bar_emitted_SWEEP_event": sum(
  426|             1 for r in restore_analyzed if r["confirm_bar_has_SWEEP_event"]
  427|         ),
  428|         "n_dirs_match_at_shadow": sum(
  429|             1 for r in restore_analyzed if r["dirs_match_at_shadow"]
  430|         ),
  431|         "note": (
  432|             "Confirming same-dir sweep is observed as RANGE→SHADOW_PENDING, not as SWEEP event."
  433|         ),
  434|     }
  435| 
  436|     # HTF class availability
  437|     htf_availability = {
  438|         "restore_parent_htf_state": _ctr(
  439|             [
  440|                 r["htf_class"]
  441|                 for r in restore_analyzed
  442|                 if r["htf_class"] not in (None, "UNAVAILABLE")
  443|             ]
  444|         ),
  445|         "expire_htf_class": "UNAVAILABLE_BEYOND_PER_WINDOW_SOURCE_HTF_ID",
  446|         "expire_n_unique_source_htf": len({r["source_htf"] for r in expire_analyzed}),
  447|         "restore_n_unique_source_htf": len({r["source_htf"] for r in restore_analyzed}),
  448|         "structure_context_coverage": "restores_only_n6",
  449|     }
  450| 
  451|     unavailable = [
  452|         {
  453|             "field": "expire_parent_crt / parent_track_state / parent_bias / htf_state",
  454|             "status": "UNAVAILABLE",
  455|             "reason": "Prior probe expire records and create_expire census do not attach parent CRT; structure_context.json covers restores only (n=6).",
  456|         },
  457|         {
  458|             "field": "HTF class taxonomy beyond source_htf window id",
  459|             "status": "UNAVAILABLE",
  460|             "reason": "No HTF class collapse in artifacts; each expire has unique source_htf id.",
  461|         },
  462|         {
  463|             "field": "detect_sweep true-negatives / failed detect attempts without SWEEP event",
  464|             "status": "UNAVAILABLE",
  465|             "reason": "events.jsonl only records positive SWEEP emissions and state transitions; G_RANGE_SWEEP_DETECT trace hooks not persisted in this probe run output.",
  466|         },
  467|         {
  468|             "field": "bar-by-bar OHLC reconstruction of sweep proxies independent of engine",
  469|             "status": "NOT_USED",
  470|             "reason": "Task forbids inventing proxies; analysis uses engine SWEEP events + SHADOW_PENDING transitions only.",
  471|         },
  472|         {
  473|             "field": "create_sample reason strings for memory_id>50",
  474|             "status": "PARTIAL",
  475|             "reason": "Prior create_sample capped at 50; sole create gate still HTF_CHANGED_WHILE_DISPLACEMENT for all 69.",
  476|         },
  477|     ]
  478| 
  479|     # Sanity: binary event statement
  480|     binary = {
  481|         "definition": "matching_sweep_arrives_in_live_TTL_window_vs_never",
  482|         "restore_n": 6,
TRIVIAL (omitted, <= 4 lines): _ctr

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


============================== PACKET D-0161#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0161#2/2 (tier D) - root scripts.analysis.phase1_shadow_memory_timing_race_mine:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_events -> _sweeps_in_range -> _classify_near_miss -> _ctr
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_memory_timing_race_mine:main  (scripts/analysis/phase1_shadow_memory_timing_race_mine.py:133-790)  [WINDOW 453-790 of a 658-line function: names defined above line 453 are out of view - list them under Need to see, do not guess]
  133| def main():
  134|     ce = json.loads(_CREATE_EXPIRE.read_text(encoding="utf-8"))
  135|     ms = json.loads(_MEMORY_SUB.read_text(encoding="utf-8"))
  136|     try:
  137|         st = json.loads(_STRUCTURE.read_text(encoding="utf-8"))
  138|     except Exception:
  139|         st = None
  ...
  453|             "field": "expire_parent_crt / parent_track_state / parent_bias / htf_state",
  454|             "status": "UNAVAILABLE",
  455|             "reason": "Prior probe expire records and create_expire census do not attach parent CRT; structure_context.json covers restores only (n=6).",
  456|         },
  457|         {
  458|             "field": "HTF class taxonomy beyond source_htf window id",
  459|             "status": "UNAVAILABLE",
  460|             "reason": "No HTF class collapse in artifacts; each expire has unique source_htf id.",
  461|         },
  462|         {
  463|             "field": "detect_sweep true-negatives / failed detect attempts without SWEEP event",
  464|             "status": "UNAVAILABLE",
  465|             "reason": "events.jsonl only records positive SWEEP emissions and state transitions; G_RANGE_SWEEP_DETECT trace hooks not persisted in this probe run output.",
  466|         },
  467|         {
  468|             "field": "bar-by-bar OHLC reconstruction of sweep proxies independent of engine",
  469|             "status": "NOT_USED",
  470|             "reason": "Task forbids inventing proxies; analysis uses engine SWEEP events + SHADOW_PENDING transitions only.",
  471|         },
  472|         {
  473|             "field": "create_sample reason strings for memory_id>50",
  474|             "status": "PARTIAL",
  475|             "reason": "Prior create_sample capped at 50; sole create gate still HTF_CHANGED_WHILE_DISPLACEMENT for all 69.",
  476|         },
  477|     ]
  478| 
  479|     # Sanity: binary event statement
  480|     binary = {
  481|         "definition": "matching_sweep_arrives_in_live_TTL_window_vs_never",
  482|         "restore_n": 6,
  483|         "expire_n": 45,
  484|         "restore_all_had_matching_confirm": all(
  485|             r["dirs_match_at_shadow"] for r in restore_analyzed
  486|         ),
  487|         "expire_all_had_zero_live_same_dir_SWEEP_events": all(
  488|             r["n_live_same_dir_SWEEP_events"] == 0 for r in expire_analyzed
  489|         ),
  490|         "expire_all_had_zero_live_opposite_dir_SWEEP_events": all(
  491|             r["n_live_opposite_dir_SWEEP_events"] == 0 for r in expire_analyzed
  492|         ),
  493|         "note": (
  494|             "For expire cohort, absence of SWEEP events in live window means no engine-emitted "
  495|             "sweep (either direction) while memory was still pending. Opposite-dir sweeps would "
  496|             "have emitted SWEEP and left RANGE; confirming same-dir would have entered SHADOW_PENDING."
  497|         ),
  498|     }
  499| 
  500|     artifact = {
  501|         "artifact": "phase1_shadow_memory_timing_race",
  502|         "generated_at_utc": now_utc.isoformat(),
  503|         "generated_at_ist": now_ist.isoformat(),
  504|         "instrument": ce.get("instrument", "XAUUSD"),
  505|         "csv_sha256": ce.get("csv_sha256"),
  506|         "config_version": ce.get("config_version"),
  507|         "economic_claims_allowed": False,
  508|         "locked_object": ce.get("locked_object"),
  509|         "binary_event_of_interest": binary,
  510|         "engine_order_and_live_window": engine_order,
  511|         "provenance": {
  512|             "mined_from": [
  513|                 str(_CREATE_EXPIRE.relative_to(_ROOT)),
  514|                 str(_MEMORY_SUB.relative_to(_ROOT)),
  515|                 str(_EVENTS.relative_to(_ROOT)),
  516|                 str(_STRUCTURE.relative_to(_ROOT)) if _STRUCTURE.exists() else None,
  517|                 str(_COLLAPSES.relative_to(_ROOT)) if _COLLAPSES.exists() else None,
  518|             ],
  519|             "full_bt_rerun": False,
  520|             "events_source_run": "memory_subsystem_probe_run/run_20260910_010142_XAUUSD",
  521|             "sweep_detection_basis": "engine_emitted_SWEEP_events_plus_SHADOW_PENDING_transitions",
  522|         },
  523|         "contingency_tables": {
  524|             "pending_dir_x_outcome": dir_outcome,
  525|             "age_at_reset_x_outcome": age_outcome,
  526|             "session_bucket_x_outcome": sess_outcome,
  527|             "expire_age_at_reset_x_primary_near_miss": age_x_near,
  528|             "expire_pending_dir_x_primary_near_miss": dir_x_near,
  529|             "expire_session_x_primary_near_miss": sess_x_near,
  530|             "htf_class": htf_availability,
  531|         },
  532|         "near_miss_findings": {
  533|             "expire_sweep_aggregates": expire_sweep_aggs,
  534|             "restore_sweep_aggregates": restore_sweep_aggs,
  535|             "interpretation_descriptive": [
  536|                 "Dominant binary split is restore(6) vs expire(45): matching same-dir confirming sweep in live TTL window vs never.",
  537|                 "All 45 expires show zero engine SWEEP events in live window [created_idx, expire_idx) and zero leave-RANGE transitions — consistent with no sweep-like engine event before TTL clear.",
  538|                 "Near-miss 'too late' = same-dir SWEEP on expire_idx (after TTL clear) or within post-expiry horizon; see primary_near_miss_class_counts.",
  539|                 "Wrong-dir during live TTL would appear as SWEEP events + leave RANGE; count in primary class WRONG_DIR_SWEEP_DURING_LIVE_TTL.",
  540|                 "Restores: confirming sweep is SHADOW_PENDING transition; SWEEP event absent on confirm bar by design.",
  541|             ],
  542|         },
  543|         "still_unavailable": unavailable,
  544|         "expire_rows_timing": expire_analyzed,
  545|         "restore_rows_timing": restore_analyzed,
  546|         "authority_disclaimer": {
  547|             "economic_claims_allowed": False,
  548|             "note": (
  549|                 "Descriptive timing-race census only. No economic claim, no Case reopen, "
  550|                 "no object widening, no freeze mutation, no TTL flip, no economic promotion."
  551|             ),
  552|         },
  553|     }
  554| 
  555|     _OUT_JSON.write_text(json.dumps(artifact, indent=2, default=str), encoding="utf-8")
  556| 
  557|     # Markdown census
  558|     md = []
  559|     md.append("# Phase-1 shadow memory TIMING-RACE census")
  560|     md.append("")
  561|     md.append(
  562|         f"**Instrument:** XAUUSD  **Config:** {ce.get('config_version')}  "
  563|         f"**CSV SHA256:** {str(ce.get('csv_sha256'))[:16]}…"
  564|     )
  565|     md.append(
  566|         f"**generated_at (UTC):** {now_utc.isoformat()}  (= {now_ist.isoformat()} IST)"
  567|     )
  568|     md.append("**economic_claims_allowed:** False")
  569|     md.append(
  570|         "**full_bt_rerun:** False — mined prior create/expire + memory_subsystem + probe events.jsonl"
  571|     )
  572|     md.append("")
  573|     md.append("## Locked object / binary event")
  574|     md.append("")
  575|     md.append(ce.get("locked_object", ""))
  576|     md.append("")
  577|     md.append(
  578|         "Binary event: **matching same-dir sweep arrives in live TTL window** (→ SHADOW_PENDING → restore) "
  579|         "**vs never** (→ TTL expire on RANGE)."
  580|     )
  581|     md.append("")
  582|     md.append("## Engine order (why expire bar cannot save)")
  583|     md.append("")
  584|     for step in engine_order["RANGE_branch_order"]:
  585|         md.append(f"- {step}")
  586|     md.append("")
  587|     md.append(f"Implication: {engine_order['implication']}")
  588|     md.append("")
  589|     md.append(f"Live window: {engine_order['live_window_definition']}")
  590|     md.append("")
  591|     md.append("## Contingency: pending_dir × outcome")
  592|     md.append("")
  593|     md.append("| pending_dir | RESTORE (6) | EXPIRE_TTL (45) |")
  594|     md.append("|---|---:|---:|")
  595|     for d in sorted(set(dir_outcome["RESTORE"]) | set(dir_outcome["EXPIRE_TTL"])):
  596|         md.append(
  597|             f"| {d} | {dir_outcome['RESTORE'].get(d, 0)} | {dir_outcome['EXPIRE_TTL'].get(d, 0)} |"
  598|         )
  599|     md.append("")
  600|     md.append("## Contingency: age_at_reset × outcome")
  601|     md.append("")
  602|     md.append("| age_at_reset | RESTORE | EXPIRE_TTL |")
  603|     md.append("|---:|---:|---:|")
  604|     ages = sorted(set(age_outcome["RESTORE"]) | set(age_outcome["EXPIRE_TTL"]))
  605|     for a in ages:
  606|         md.append(
  607|             f"| {a} | {age_outcome['RESTORE'].get(a, 0)} | {age_outcome['EXPIRE_TTL'].get(a, 0)} |"
  608|         )
  609|     md.append("")
  610|     md.append("## Contingency: session bucket × outcome")
  611|     md.append("")
  612|     md.append("| session_bucket (broker-local) | RESTORE | EXPIRE_TTL |")
  613|     md.append("|---|---:|---:|")
  614|     for s in sorted(set(sess_outcome["RESTORE"]) | set(sess_outcome["EXPIRE_TTL"])):
  615|         md.append(
  616|             f"| {s} | {sess_outcome['RESTORE'].get(s, 0)} | {sess_outcome['EXPIRE_TTL'].get(s, 0)} |"
  617|         )
  618|     md.append("")
  619|     md.append("## HTF class")
  620|     md.append("")
  621|     md.append(
  622|         f"- Restores parent `htf_state`: `{htf_availability['restore_parent_htf_state']}`"
  623|     )
  624|     md.append(
  625|         f"- Expires HTF class: **{htf_availability['expire_htf_class']}** "
  626|         f"(unique source_htf ids = {htf_availability['expire_n_unique_source_htf']}/45)"
  627|     )
  628|     md.append("")
  629|     md.append("## Near-miss findings (expire n=45)")
  630|     md.append("")
  631|     md.append(
  632|         f"| Aggregate | Value |"
  633|     )
  634|     md.append("|---|---|")
  635|     for k, v in expire_sweep_aggs.items():
  636|         if k in ("primary_near_miss_class_counts", "all_near_miss_tag_counts"):
  637|             continue
  638|         md.append(f"| {k} | `{v}` |")
  639|     md.append("")
  640|     md.append("### Primary near-miss class counts")
  641|     md.append("")
  642|     md.append("| primary_near_miss_class | N |")
  643|     md.append("|---|---:|")
  644|     for k, v in sorted(primary_ctr.items(), key=lambda x: -x[1]):
  645|         md.append(f"| {k} | {v} |")
  646|     md.append("")
  647|     md.append("### Expire: age_at_reset × primary near-miss")
  648|     md.append("")
  649|     md.append("```")
  650|     md.append(json.dumps(age_x_near, indent=2))
  651|     md.append("```")
  652|     md.append("")
  653|     md.append("### Expire: pending_dir × primary near-miss")
  654|     md.append("")
  655|     md.append("```")
  656|     md.append(json.dumps(dir_x_near, indent=2))
  657|     md.append("```")
  658|     md.append("")
  659|     md.append("## Restore-side sweep checks (n=6)")
  660|     md.append("")
  661|     md.append(f"- dirs_match_at_shadow: **{restore_sweep_aggs['n_dirs_match_at_shadow']}/6**")
  662|     md.append(
  663|         f"- confirm bar emitted SWEEP event: **{restore_sweep_aggs['n_confirm_bar_emitted_SWEEP_event']}/6** (expect 0)"
  664|     )
  665|     md.append(
  666|         f"- opposite-dir SWEEP before confirm: **{restore_sweep_aggs['n_restore_with_opposite_dir_before_confirm']}/6**"
  667|     )
  668|     md.append(f"- note: {restore_sweep_aggs['note']}")
  669|     md.append("")
  670|     md.append("## Still UNAVAILABLE")
  671|     md.append("")
  672|     for u in unavailable:
  673|         md.append(f"- **{u['field']}** — `{u['status']}`: {u['reason']}")
  674|     md.append("")
  675|     md.append("## Authority")
  676|     md.append("")
  677|     md.append(artifact["authority_disclaimer"]["note"])
  678|     md.append("")
  679|     _OUT_MD.write_text("\n".join(md), encoding="utf-8")
  680| 
  681|     # Research note
  682|     note = []
  683|     note.append("# Phase-1 SHADOW memory TIMING-RACE note")
  684|     note.append("")
  685|     note.append(
  686|         "**Status:** DESCRIPTIVE ONLY · `economic_claims_allowed=false` · no Case reopen · "
  687|         "no object widening · no freeze work · no TTL flip · no economic promotion"
  688|     )
  689|     note.append("")
  690|     note.append(
  691|         f"**Corpus:** Phase-1 XAUUSD · csv sha256 `{str(ce.get('csv_sha256'))[:16]}…` · "
  692|         f"config `{ce.get('config_version')}`"
  693|     )
  694|     note.append(
  695|         f"**Artifact:** `results/analysis/phase1_resolver_replay/event_census/memory_timing_race.json`"
  696|     )
  697|     note.append(
  698|         "**Mined from:** prior `memory_create_expire.json` + `memory_subsystem.json` + "
  699|         "probe `XAUUSD_events.jsonl` (no full BT re-run)"
  700|     )
  701|     note.append("")
  702|     note.append("## Locked binary")
  703|     note.append("")
  704|     note.append(
  705|         "HTF_CHANGED_WHILE_DISPLACEMENT → pending memory → RANGE → same-dir sweep before TTL=4 → "
  706|         "restore → EXPANSION. Dominant gate = memory survival. Compare restore(6) vs expire(45)."
  707|     )
  708|     note.append("")
  709|     note.append("## Why 45 expire without matching sweep")
  710|     note.append("")
  711|     note.append(
  712|         f"- Live-window engine SWEEP events (either dir) among expires: "
  713|         f"**{expire_sweep_aggs['sum_live_same_dir_SWEEP_events']} same + "
  714|         f"{expire_sweep_aggs['sum_live_opposite_dir_SWEEP_events']} opposite** "
  715|         f"(rows with any live SWEEP: {expire_sweep_aggs['n_expire_with_any_live_SWEEP']}/45)."
  716|     )
  717|     note.append(
  718|         f"- Leave-RANGE transitions in live window: "
  719|         f"**{expire_sweep_aggs['n_expire_with_leave_RANGE_in_live_window']}/45**."
  720|     )
  721|     note.append(
  722|         "- Interpretation (descriptive): for these 45, no confirming same-dir sweep arrived while "
  723|         "pending memory was still live; TTL countdown on RANGE exhausted to clear."
  724|     )
  725|     note.append("")
  726|     note.append("## Near-miss classes")
  727|     note.append("")
  728|     for k, v in sorted(primary_ctr.items(), key=lambda x: -x[1]):
  729|         note.append(f"- `{k}`: **{v}/45**")
  730|     note.append("")
  731|     note.append(
  732|         f"Same-dir SWEEP on expire bar (after TTL clear, too late by engine order): "
  733|         f"**{expire_sweep_aggs['n_expire_with_same_dir_on_expire_bar']}/45**."
  734|     )
  735|     note.append(
  736|         f"Same-dir SWEEP within +{POST_EXPIRY_HORIZON} bars after expire_idx: "
  737|         f"**{expire_sweep_aggs['n_expire_with_same_dir_in_post_horizon']}/45**."
  738|     )
  739|     note.append(
  740|         f"Same-dir after expiry including expire bar: "
  741|         f"**{expire_sweep_aggs['n_expire_with_same_dir_after_incl_expire_bar']}/45**."
  742|     )
  743|     note.append("")
  744|     note.append("## Restore vs expire concentrations (descriptive)")
  745|     note.append("")
  746|     note.append(
  747|         f"- pending_dir: restores `{dir_outcome['RESTORE']}` vs expires `{dir_outcome['EXPIRE_TTL']}`"
  748|     )
  749|     note.append(
  750|         f"- age_at_reset: restores `{age_outcome['RESTORE']}` vs expires `{age_outcome['EXPIRE_TTL']}`"
  751|     )
  752|     note.append(
  753|         f"- session: restores `{sess_outcome['RESTORE']}` vs expires `{sess_outcome['EXPIRE_TTL']}`"
  754|     )
  755|     note.append(
  756|         "- source_htf / HTF class: expires 45 unique window ids; class taxonomy UNAVAILABLE; "
  757|         f"restores parent htf_state `{htf_availability['restore_parent_htf_state']}`"
  758|     )
  759|     note.append("")
  760|     note.append("## Engine timing note")
  761|     note.append("")
  762|     note.append(
  763|         "RANGE branch decrements TTL then clears pending fields when ttl hits 0 **before** "
  764|         "`detect_sweep`. A same-dir sweep on the expire bar cannot arm SHADOW_PENDING."
  765|     )
  766|     note.append("")
  767|     note.append("## UNAVAILABLE")
  768|     note.append("")
  769|     for u in unavailable:
  770|         note.append(f"- {u['field']}: {u['status']}")
  771|     note.append("")
  772|     note.append("## Non-claims")
  773|     note.append("")
  774|     note.append("- No economic performance claim.")
  775|     note.append("- No recommendation to change TTL.")
  776|     note.append("- No freeze / economic promotion work.")
  777|     note.append(
  778|         "- Session buckets are descriptive broker-local hour bins, not corrected UTC session labels."
  779|     )
  780|     note.append("")
  781|     _NOTE.write_text("\n".join(note), encoding="utf-8")
  782| 
  783|     print("WROTE", _OUT_JSON)
  784|     print("WROTE", _OUT_MD)
  785|     print("WROTE", _NOTE)
  786|     print("PRIMARY_NEAR_MISS", json.dumps(primary_ctr, indent=2))
  787|     print("BINARY", json.dumps(binary, indent=2))
  788|     print("EXPIRE_AGGS", json.dumps({k: v for k, v in expire_sweep_aggs.items() if not isinstance(v, dict)}, indent=2))
  789|     print("DIR", dir_outcome)
  790|     print("AGE", age_outcome)
TRIVIAL (omitted, <= 4 lines): _ctr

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


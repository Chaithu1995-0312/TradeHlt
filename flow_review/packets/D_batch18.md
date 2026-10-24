EPIC-86 TIER D batch 18 (wave D1): 5 flows, ~1487 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0054 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0054 (tier D) - root scripts.analysis.crt_state_transition_audit_4m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _chain_for_retest -> _code_predicates -> _episode_tables -> _bar -> _row -> _parse_retest_reason
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_state_transition_audit_4m:main  (scripts/analysis/crt_state_transition_audit_4m.py:463-717)
  463| def main() -> int:
  464|     cfg = load_prod_config_from_registry("v2_multi_2026_04", "XAUUSD")
  465|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  466|     df = _corpus_load(CSV, sequence_check=False).frame(parse_dates=["timestamp"])
  467|     events = [
  468|         json.loads(l)
  469|         for l in (RUN / "XAUUSD_events.jsonl").read_text(encoding="utf-8").splitlines()
  470|         if l.strip()
  471|     ]
  472|     tel = [
  473|         json.loads(l)
  474|         for l in (RUN / "XAUUSD_crt_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
  475|         if l.strip()
  476|     ]
  477| 
  478|     # funnel stage counts from events
  479|     from_to = Counter()
  480|     for e in events:
  481|         if e.get("event") == "STATE_TRANSITION":
  482|             from_to[f"{e.get('state_from')} -> {e.get('state_to')}"] += 1
  483| 
  484|     # Episodes
  485|     pass_ts = "2026-02-04T09:30:00"
  486|     fail_ts = "2026-02-23T17:45:00"
  487|     pass_chain = _chain_for_retest(events, pass_ts)
  488|     fail_chain = _chain_for_retest(events, fail_ts)
  489| 
  490|     # DECISION_DISTANCE for both
  491|     dds = [e for e in tel if e.get("kind") == "DECISION_DISTANCE"]
  492| 
  493|     # EXPANSION_RETRACE for context
  494|     erc = [e for e in tel if e.get("kind") == "EXPANSION_RETRACE_CHECK"]
  495| 
  496|     report = {
  497|         "scope": "READ_ONLY implementation audit — conceptual vs code vs two real episodes",
  498|         "active_version": get_active_version(),
  499|         "window_csv": str(CSV.relative_to(ROOT)).replace("\\", "/"),
  500|         "run_dir": str(RUN.relative_to(ROOT)).replace("\\", "/"),
  501|         "gate": "BACKTEST_ENGINE_GATE=0",
  502|         "funnel_observed_4m": dict(from_to.most_common()),
  503|         "live_crt_config_thresholds": {
  504|             "body_ratio_min": cfg.body_ratio_min,
  505|             "atr_multiplier_min": cfg.atr_multiplier_min,
  506|             "atr_min_displacement": cfg.atr_min_displacement,
  507|             "max_sweep_age_candles": cfg.max_sweep_age_candles,
  508|             "expansion_atr_min_distance": cfg.expansion_atr_min_distance,
  509|             "retest_depth_max": cfg.retest_depth_max,
  510|             "retest_atr_depth_fraction": cfg.retest_atr_depth_fraction,
  511|             "retest_min_depth_atr_fraction": cfg.retest_min_depth_atr_fraction,
  512|             "max_displacement_strength": cfg.max_displacement_strength,
  513|             "score_threshold": cfg.score_threshold,
  514|             "atr_period": cfg.atr_period,
  515|         },
  516|         "code_predicates": _code_predicates(cfg),
  517|         "episodes": {
  518|             "PASS_to_EXECUTION": {
  519|                 "retest_ts": pass_ts,
  520|                 "fate": "RETEST -> EXECUTION -> TRADE_OPENED SHORT -> TRADE_STOPPED",
  521|                 "chain_transitions": [
  522|                     {
  523|                         "ts": e.get("timestamp"),
  524|                         "from": e.get("state_from"),
  525|                         "to": e.get("state_to"),
  526|                         "reason": e.get("reason"),
  527|                         "metadata": e.get("metadata"),
  528|                     }
  529|                     for e in pass_chain
  530|                 ],
  531|                 "predicate_table": _episode_tables(pass_chain, df, cfg, "TRADE_THEN_STOPPED"),
  532|             },
  533|             "FAIL_session_filter": {
  534|                 "retest_ts": fail_ts,
  535|                 "fate": "RETEST -> FILTER_REJECTED off_session:OFF_SESSION",
  536|                 "chain_transitions": [
  537|                     {
  538|                         "ts": e.get("timestamp"),
  539|                         "from": e.get("state_from"),
  540|                         "to": e.get("state_to"),
  541|                         "reason": e.get("reason"),
  542|                         "metadata": e.get("metadata"),
  543|                     }
  544|                     for e in fail_chain
  545|                 ],
  546|                 "predicate_table": _episode_tables(
  547|                     fail_chain, df, cfg, "FILTER_REJECTED_OFF_SESSION"
  548|                 ),
  549|             },
  550|         },
  551|         "decision_distance_all": dds,
  552|         "selectivity_interpretation": {
  553|             "SWEEP_527": (
  554|                 "Cheap geometric test vs HTF range refs — no body/ATR gate. High count expected."
  555|             ),
  556|             "DISPLACEMENT_48": (
  557|                 "SWEEP→DISPLACEMENT requires move>=1.2*ATR AND body_ratio>=0.65 AND "
  558|                 "range>=1.0*ATR AND sweep age<=20. Most sweeps fail body/move/wick size."
  559|             ),
  560|             "EXPANSION_13": (
  561|                 "DISPLACEMENT→EXPANSION requires directional bar, close beyond disp_close, "
  562|                 "and distance>=0.3*ATR. Also 10 SWEEP→EXPANSION via shadow path in this run "
  563|                 f"(count SWEEP->EXPANSION={from_to.get('SWEEP -> EXPANSION', 0)})."
  564|             ),
  565|             "RETEST_3": (
  566|                 "EXPANSION→RETEST requires depth between min(0.1*ATR) and adaptive ceiling "
  567|                 "max(0.15*range_size, 0.3*ATR), and FM-028 <= 2.0. Thin completion of "
  568|                 "expansion→retest is the mid-funnel choke; not the scorer."
  569|             ),
  570|             "POST_RETEST": (
  571|                 "All 3 DECISION_DISTANCE rows APPROVED. 2/3 die on session filter — "
  572|                 "admission, not structure, kills most retests on this window."
  573|             ),
  574|         },
  575|         "conceptual_vs_implementation": {
  576|             "conceptual_chain_user": (
  577|                 "RANGE→SWEEP→DISPLACEMENT→SHADOW_PENDING→EXPANSION→RETEST→EXECUTION"
  578|             ),
  579|             "implementation_correction": (
  580|                 "SHADOW_PENDING is a BRANCH from RANGE (parallel to SWEEP), not a step "
  581|                 "between DISPLACEMENT and EXPANSION. Golden path is "
  582|                 "RANGE→SWEEP→DISPLACEMENT→EXPANSION→RETEST→EXECUTION→RESOLUTION→RANGE. "
  583|                 "SHADOW_PENDING→SWEEP→EXPANSION is the shadow resume branch."
  584|             ),
  585|         },
  586|     }
  587| 
  588|     OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=True, default=str) + "\n", encoding="utf-8")
  589| 
  590|     # Markdown
  591|     lines = []
  592|     lines.append("# CRT State-Transition Audit — XAUUSD 4-month window")
  593|     lines.append("")
  594|     lines.append("**Read-only.** No behavioral changes.")
  595|     lines.append("")
  596|     lines.append(f"- Active config: `{get_active_version()}`")
  597|     lines.append(f"- CSV: `{CSV.name}` (7804 rows)")
  598|     lines.append(f"- Run: `{RUN.name}` / gate OFF")
  599|     lines.append("")
  600|     lines.append("## 1. Conceptual vs implementation topology")
  601|     lines.append("")
  602|     lines.append("| Claim | Verdict |")
  603|     lines.append("|---|---|")
  604|     lines.append(
  605|         "| SHADOW_PENDING sits between DISPLACEMENT and EXPANSION | "
  606|         "**Incorrect** — it is a RANGE branch, not mid-golden-path |"
  607|     )
  608|     lines.append(
  609|         "| Golden path RANGE→SWEEP→DISPLACEMENT→EXPANSION→RETEST→EXECUTION | "
  610|         "**Correct** (VALID_TRANSITIONS + process_candle) |"
  611|     )
  612|     lines.append(
  613|         "| Feature-pipeline `liquidity_sweep` / `retest_depth` drive transitions | "
  614|         "**Incorrect** — CRT uses OHLCV + `atr_abs` + range memory |"
  615|     )
  616|     lines.append("")
  617|     lines.append("## 2. Live thresholds (CRTConfig from production)")
  618|     lines.append("")
  619|     lines.append("| Key | Value | Role |")
  620|     lines.append("|---|---:|---|")
  621|     thr = report["live_crt_config_thresholds"]
  622|     roles = {
  623|         "atr_min_displacement": "DISPLACEMENT body move floor (× atr_abs)",
  624|         "body_ratio_min": "DISPLACEMENT body quality",
  625|         "atr_multiplier_min": "DISPLACEMENT min range/ATR",
  626|         "max_sweep_age_candles": "DISPLACEMENT sweep TTL",
  627|         "expansion_atr_min_distance": "EXPANSION min extend beyond disp_close",
  628|         "retest_min_depth_atr_fraction": "RETEST min depth floor",
  629|         "retest_depth_max": "RETEST static ceiling fraction of range size",
  630|         "retest_atr_depth_fraction": "RETEST ATR ceiling fraction",
  631|         "max_displacement_strength": "RETEST max FM-028",
  632|         "score_threshold": "score gate (post-RETEST, not structure)",
  633|         "atr_period": "local atr_abs window",
  634|     }
  635|     for k, v in thr.items():
  636|         lines.append(f"| `{k}` | {v} | {roles.get(k, '')} |")
  637|     lines.append("")
  638|     lines.append("## 3. Why the funnel thins (implementation answer)")
  639|     lines.append("")
  640|     lines.append("```text")
  641|     lines.append("RANGE  (geometry vs HTF h_ref/l_ref)")
  642|     lines.append("  └─ SWEEP          cheap: wick beyond ref + close back inside")
  643|     lines.append("       └─ DISPLACEMENT  expensive: move≥1.2·ATR ∧ body≥0.65 ∧ range≥1.0·ATR ∧ age≤20")
  644|     lines.append("            └─ EXPANSION   directional bar + extend beyond disp_close ≥0.3·ATR")
  645|     lines.append("                 └─ RETEST  depth in [0.1·ATR, adaptive_ceiling] ∧ FM-028≤2.0")
  646|     lines.append("                      └─ EXECUTION  session + score + risk  (not pure geometry)")
  647|     lines.append("```")
  648|     lines.append("")
  649|     for k, v in report["selectivity_interpretation"].items():
  650|         lines.append(f"- **{k}:** {v}")
  651|     lines.append("")
  652|     lines.append("## 4. Episode A — PASS (to trade)")
  653|     lines.append("")
  654|     lines.append(f"Retest `{pass_ts}` → EXECUTION → SHORT → STOPPED.")
  655|     lines.append("")
  656|     lines.append("| State | Predicate | Values (observed) | Threshold | Result |")
  657|     lines.append("|---|---|---|---|---|")
  658|     for row in report["episodes"]["PASS_to_EXECUTION"]["predicate_table"]:
  659|         vals = json.dumps(row.get("values"), default=str)[:120]
  660|         thr_s = json.dumps(row.get("threshold"), default=str)[:80]
  661|         lines.append(
  662|             f"| {row.get('state')} | {str(row.get('predicate'))[:60]} | "
  663|             f"`{vals}` | `{thr_s}` | {row.get('result')} |"
  664|         )
  665|     lines.append("")
  666|     lines.append("## 5. Episode B — FAIL (session)")
  667|     lines.append("")
  668|     lines.append(f"Retest `{fail_ts}` → FILTER_REJECTED `off_session:OFF_SESSION`.")
  669|     lines.append("")
  670|     lines.append(
  671|         "Structure completed the same geometric ladder to RETEST; "
  672|         "**session admission** rejected after soft-conf start — not a DISPLACEMENT/EXPANSION fail."
  673|     )
  674|     lines.append("")
  675|     lines.append("| State | Predicate | Values (observed) | Threshold | Result |")
  676|     lines.append("|---|---|---|---|---|")
  677|     for row in report["episodes"]["FAIL_session_filter"]["predicate_table"]:
  678|         vals = json.dumps(row.get("values"), default=str)[:120]
  679|         thr_s = json.dumps(row.get("threshold"), default=str)[:80]
  680|         lines.append(
  681|             f"| {row.get('state')} | {str(row.get('predicate'))[:60]} | "
  682|             f"`{vals}` | `{thr_s}` | {row.get('result')} |"
  683|         )
  684|     lines.append("")
  685|     lines.append("## 6. DECISION_DISTANCE (all 3 retests on this window)")
  686|     lines.append("")
  687|     lines.append("| candidate | score | thr (telemetry) | accepted | reason |")
  688|     lines.append("|---|---:|---:|---|---|")
  689|     for e in dds:
  690|         lines.append(
  691|             f"| {e.get('candidate_id')} | {e.get('score_actual'):.4f} | "
  692|             f"{e.get('score_threshold')} | {e.get('accepted')} | {e.get('rejection_reason')} |"
  693|         )
  694|     lines.append("")
  695|     lines.append(
  696|         f"Note: CRTConfig.score_threshold={cfg.score_threshold} but telemetry thr=0.3 "
  697|         "on these rows — soft-conf / tier path. Structural transitions do not use this number."
  698|     )
  699|     lines.append("")
  700|     lines.append("## 7. Sources")
  701|     lines.append("")
  702|     lines.append("- `src/config_layer/state_identity.py` VALID_TRANSITIONS")
  703|     lines.append("- `src/config_layer/crt_engine_v2.py` detect_sweep + try_* guards")
  704|     lines.append("- Production CRTConfig via `load_prod_config_from_registry(v2_multi_2026_04, XAUUSD)`")
  705|     lines.append(f"- Events: `{RUN / 'XAUUSD_events.jsonl'}`")
  706|     lines.append("")
  707| 
  708|     OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
  709|     print("Wrote", OUT_JSON)
  710|     print("Wrote", OUT_MD)
  711|     print("--- PASS chain ---")
  712|     for e in pass_chain:
  713|         print(f"  {e.get('timestamp')} {e.get('state_from')}->{e.get('state_to')} | {e.get('reason')}")
  714|     print("--- FAIL chain ---")
  715|     for e in fail_chain:
  716|         print(f"  {e.get('timestamp')} {e.get('state_from')}->{e.get('state_to')} | {e.get('reason')}")
  717|     return 0

### scripts.analysis.crt_state_transition_audit_4m:_chain_for_retest  (scripts/analysis/crt_state_transition_audit_4m.py:92-125)
   92| def _chain_for_retest(events: list[dict], retest_ts: str) -> list[dict]:
   93|     """Walk backward from retest to find SWEEP→… path for this episode."""
   94|     # Collect transitions with timestamps before or equal retest, take last complete chain
   95|     transitions = [
   96|         e
   97|         for e in events
   98|         if e.get("event") == "STATE_TRANSITION" and e.get("timestamp") is not None
   99|     ]
  100|     # find retest event index
  101|     ridx = None
  102|     for i, e in enumerate(transitions):
  103|         if e.get("state_to") == "RETEST" and e.get("timestamp") == retest_ts:
  104|             ridx = i
  105|             break
  106|     if ridx is None:
  107|         return []
  108|     # walk back until RANGE or start of a new RANGE->SWEEP after a RESOLUTION
  109|     chain = [transitions[ridx]]
  110|     j = ridx - 1
  111|     while j >= 0:
  112|         e = transitions[j]
  113|         chain.append(e)
  114|         if e.get("state_from") == "RANGE" and e.get("state_to") in (
  115|             "SWEEP",
  116|             "SHADOW_PENDING",
  117|         ):
  118|             break
  119|         if e.get("state_to") == "RANGE":
  120|             # don't include terminal reset before this episode
  121|             chain.pop()
  122|             break
  123|         j -= 1
  124|     chain.reverse()
  125|     return chain

### scripts.analysis.crt_state_transition_audit_4m:_code_predicates  (scripts/analysis/crt_state_transition_audit_4m.py:128-276)
  128| def _code_predicates(cfg) -> dict:
  129|     return {
  130|         "topology": {
  131|             "source": "src/config_layer/state_identity.py:69-79 VALID_TRANSITIONS",
  132|             "edges": {
  133|                 "RANGE": ["SWEEP", "SHADOW_PENDING"],
  134|                 "SHADOW_PENDING": ["SWEEP", "RANGE"],
  135|                 "SWEEP": ["DISPLACEMENT", "EXPANSION", "RANGE"],
  136|                 "DISPLACEMENT": ["EXPANSION", "RANGE"],
  137|                 "EXPANSION": ["RETEST", "EXPIRED", "RANGE"],
  138|                 "RETEST": ["EXECUTION", "RANGE"],
  139|                 "EXECUTION": ["RESOLUTION"],
  140|                 "RESOLUTION": ["RANGE"],
  141|             },
  142|             "note": (
  143|                 "SWEEP→EXPANSION is legal in the graph but the golden path in "
  144|                 "process_candle is SWEEP→DISPLACEMENT→EXPANSION. Direct SWEEP→EXPANSION "
  145|                 "appears via shadow resume (try_shadow_pending_to_expansion) which skips "
  146|                 "the displacement strength checks."
  147|             ),
  148|         },
  149|         "RANGE_to_SWEEP": {
  150|             "function": "RangeDetector.detect_sweep",
  151|             "file": "src/config_layer/crt_engine_v2.py:879-933",
  152|             "predicates": [
  153|                 {
  154|                     "id": "P_SWEEP_HIGH",
  155|                     "operator": "high > h_ref AND close < h_ref",
  156|                     "meaning": "wick above range high, close back inside → SHORT sweep",
  157|                 },
  158|                 {
  159|                     "id": "P_SWEEP_LOW",
  160|                     "operator": "low < l_ref AND close > l_ref",
  161|                     "meaning": "wick below range low, close back inside → LONG sweep",
  162|                 },
  163|             ],
  164|             "NOT_required": [
  165|                 "feature_pipeline.liquidity_sweep flag (engine uses OHLCV vs h_ref/l_ref)",
  166|                 "body_ratio / ATR (those gate DISPLACEMENT, not SWEEP)",
  167|             ],
  168|             "config_keys": [],
  169|         },
  170|         "SWEEP_to_DISPLACEMENT": {
  171|             "function": "StateMachine.try_sweep_to_displacement",
  172|             "file": "src/config_layer/crt_engine_v2.py:1087-1261",
  173|             "predicates": [
  174|                 {
  175|                     "id": "P_DISP_MOVE",
  176|                     "operator": "abs(close-open) >= atr_min_displacement * atr_abs",
  177|                     "config_key": "atr_min_displacement",
  178|                     "config_value": cfg.atr_min_displacement,
  179|                 },
  180|                 {
  181|                     "id": "P_DISP_AGE",
  182|                     "operator": "(idx - sweep_idx) <= max_sweep_age_candles",
  183|                     "config_key": "max_sweep_age_candles",
  184|                     "config_value": cfg.max_sweep_age_candles,
  185|                 },
  186|                 {
  187|                     "id": "P_DISP_BODY",
  188|                     "operator": "body_ratio >= body_ratio_min",
  189|                     "config_key": "body_ratio_min",
  190|                     "config_value": cfg.body_ratio_min,
  191|                     "formula": "body_size/candle_range (FM-010 via Candle.body_ratio)",
  192|                 },
  193|                 {
  194|                     "id": "P_DISP_WICK",
  195|                     "operator": "wick_size >= atr_multiplier_min * atr_abs",
  196|                     "config_key": "atr_multiplier_min",
  197|                     "config_value": cfg.atr_multiplier_min,
  198|                     "note": "wick_size property == candle_range (FM-002), not total_wick",
  199|                 },
  200|             ],
  201|         },
  202|         "DISPLACEMENT_to_EXPANSION": {
  203|             "function": "StateMachine.try_displacement_to_expansion",
  204|             "file": "src/config_layer/crt_engine_v2.py:1263-1431",
  205|             "predicates": [
  206|                 {
  207|                     "id": "P_EXP_DIR",
  208|                     "operator": "LONG: close>open; SHORT: close<open",
  209|                 },
  210|                 {
  211|                     "id": "P_EXP_EXTEND",
  212|                     "operator": "LONG: close>disp_close; SHORT: close<disp_close",
  213|                 },
  214|                 {
  215|                     "id": "P_EXP_ATR_DIST",
  216|                     "operator": "abs(close-disp_close) >= expansion_atr_min_distance * atr_abs",
  217|                     "config_key": "expansion_atr_min_distance",
  218|                     "config_value": cfg.expansion_atr_min_distance,
  219|                 },
  220|             ],
  221|         },
  222|         "EXPANSION_to_RETEST": {
  223|             "function": "StateMachine.try_expansion_to_retest",
  224|             "file": "src/config_layer/crt_engine_v2.py:1433-1653",
  225|             "predicates": [
  226|                 {
  227|                     "id": "P_RET_MIN_DEPTH",
  228|                     "operator": "depth_abs >= retest_min_depth_atr_fraction * atr",
  229|                     "config_key": "retest_min_depth_atr_fraction",
  230|                     "config_value": cfg.retest_min_depth_atr_fraction,
  231|                     "depth_def": "LONG: close-l_ref; SHORT: h_ref-close",
  232|                 },
  233|                 {
  234|                     "id": "P_RET_CEILING",
  235|                     "operator": "depth_abs <= adaptive_ceiling",
  236|                     "adaptive_ceiling": "max(retest_depth_max*range_size, retest_atr_depth_fraction*atr)",
  237|                     "config_keys": {
  238|                         "retest_depth_max": cfg.retest_depth_max,
  239|                         "retest_atr_depth_fraction": cfg.retest_atr_depth_fraction,
  240|                     },
  241|                 },
  242|                 {
  243|                     "id": "P_RET_DISP_STRENGTH",
  244|                     "operator": "FM-028(disp.wick_size, atr) <= max_displacement_strength",
  245|                     "config_key": "max_displacement_strength",
  246|                     "config_value": cfg.max_displacement_strength,
  247|                 },
  248|             ],
  249|             "note": "NOT the pipeline feature retest_depth (FM-021). Depth is local vs active_range boundary.",
  250|         },
  251|         "RETEST_to_EXECUTION": {
  252|             "function": "process_candle RETEST branch + try_retest_to_execution",
  253|             "file": "src/config_layer/crt_engine_v2.py:2935-3079 / 1655+",
  254|             "predicates_after_retest": [
  255|                 "soft confirmation window (evaluating_soft_conf)",
  256|                 "session filter (outside session → FILTER_REJECTED)",
  257|                 "score gate (DECISION_DISTANCE / score_threshold / soft conf)",
  258|                 "zone / shadow advisory checks",
  259|                 "then try_retest_to_execution (legal graph edge only)",
  260|             ],
  261|             "score_threshold_config": cfg.score_threshold,
  262|             "note": (
  263|                 "On the 4m run DECISION_DISTANCE used score_threshold=0.3 in telemetry "
  264|                 f"while CRTConfig.score_threshold={cfg.score_threshold} — soft-conf path "
  265|                 "may use tier threshold; do not conflate with structural state predicates."
  266|             ),
  267|         },
  268|         "feature_pipeline_role": {
  269|             "note": (
  270|                 "Feature pipeline metrics (liquidity_sweep, disp_strength, retest_depth, "
  271|                 "canonical atr) are NOT the state-machine predicates for SWEEP/DISPLACEMENT/"
  272|                 "EXPANSION/RETEST. CRT uses OHLCV + local atr_abs + active_range memory. "
  273|                 "Pipeline features feed scoring/BitNet/vector, not transition guards."
  274|             )
  275|         },
  276|     }

### scripts.analysis.crt_state_transition_audit_4m:_episode_tables  (scripts/analysis/crt_state_transition_audit_4m.py:279-460)
  279| def _episode_tables(chain: list[dict], df: pd.DataFrame, cfg, fate: str) -> list[dict]:
  280|     rows = []
  281|     atr_from_meta = None
  282|     for e in chain:
  283|         meta = e.get("metadata") or {}
  284|         if meta.get("atr") is not None:
  285|             atr_from_meta = meta.get("atr")
  286|         ts = e.get("timestamp")
  287|         fr, to = e.get("state_from"), e.get("state_to")
  288|         reason = e.get("reason") or ""
  289|         bar = None
  290|         try:
  291|             bar = _bar(ts, df)
  292|         except Exception:
  293|             bar = None
  294| 
  295|         if fr == "RANGE" and to == "SWEEP":
  296|             # reconstruct sweep geometry needs h_ref — not always in event; use reason price
  297|             rows.append(
  298|                 {
  299|                     "state": "SWEEP",
  300|                     "predicate": "P_SWEEP_HIGH or P_SWEEP_LOW (close back inside after wick beyond h_ref/l_ref)",
  301|                     "values": {
  302|                         "timestamp": ts,
  303|                         "ohlc": bar,
  304|                         "reason": reason,
  305|                         "atr_abs_in_metadata": atr_from_meta,
  306|                     },
  307|                     "threshold": "h_ref / l_ref from active HTF range (state memory)",
  308|                     "result": "PASS",
  309|                     "code": "crt_engine_v2.py:887-893",
  310|                 }
  311|             )
  312|         elif fr == "SWEEP" and to == "DISPLACEMENT" and bar:
  313|             move = bar["move"]
  314|             thr_move = cfg.atr_min_displacement * (atr_from_meta or 0)
  315|             thr_wick = cfg.atr_multiplier_min * (atr_from_meta or 0)
  316|             rows.append(
  317|                 {
  318|                     "state": "DISPLACEMENT",
  319|                     "predicate": "P_DISP_MOVE / P_DISP_BODY / P_DISP_WICK (all must pass)",
  320|                     "values": {
  321|                         "timestamp": ts,
  322|                         "move_abs_close_open": move,
  323|                         "body_ratio": bar["body_ratio"],
  324|                         "wick_size_as_range": bar["wick_size"],
  325|                         "atr_abs": atr_from_meta,
  326|                         "reason": reason,
  327|                     },
  328|                     "threshold": {
  329|                         "move_min": thr_move,
  330|                         "body_ratio_min": cfg.body_ratio_min,
  331|                         "wick_min": thr_wick,
  332|                         "atr_min_displacement": cfg.atr_min_displacement,
  333|                         "atr_multiplier_min": cfg.atr_multiplier_min,
  334|                     },
  335|                     "checks": {
  336|                         "move_pass": None if atr_from_meta is None else move >= thr_move,
  337|                         "body_pass": bar["body_ratio"] >= cfg.body_ratio_min,
  338|                         "wick_pass": None
  339|                         if atr_from_meta is None
  340|                         else bar["wick_size"] >= thr_wick,
  341|                     },
  342|                     "result": "PASS (transition fired)",
  343|                     "code": "crt_engine_v2.py:1087-1261",
  344|                 }
  345|             )
  346|         elif fr == "DISPLACEMENT" and to == "EXPANSION" and bar:
  347|             rows.append(
  348|                 {
  349|                     "state": "EXPANSION",
  350|                     "predicate": "P_EXP_DIR + P_EXP_EXTEND + P_EXP_ATR_DIST",
  351|                     "values": {
  352|                         "timestamp": ts,
  353|                         "close": bar["close"],
  354|                         "open": bar["open"],
  355|                         "bullish": bar["bullish"],
  356|                         "bearish": bar["bearish"],
  357|                         "reason": reason,
  358|                         "atr_abs": atr_from_meta,
  359|                     },
  360|                     "threshold": {
  361|                         "expansion_atr_min_distance": cfg.expansion_atr_min_distance,
  362|                         "min_distance_abs": (
  363|                             cfg.expansion_atr_min_distance * atr_from_meta
  364|                             if atr_from_meta
  365|                             else None
  366|                         ),
  367|                     },
  368|                     "result": "PASS (transition fired)",
  369|                     "code": "crt_engine_v2.py:1263-1431",
  370|                     "note": "disp_close is state memory; distance checked vs that, not range mid",
  371|                 }
  372|             )
  373|         elif fr == "SWEEP" and to == "EXPANSION":
  374|             rows.append(
  375|                 {
  376|                     "state": "EXPANSION (direct / shadow)",
  377|                     "predicate": "shadow path skips displacement strength (try_shadow_pending_to_expansion)",
  378|                     "values": {"timestamp": ts, "reason": reason},
  379|                     "threshold": "N/A — strength check skipped on shadow resume",
  380|                     "result": "PASS",
  381|                     "code": "crt_engine_v2.py:1061-1085",
  382|                 }
  383|             )
  384|         elif fr == "EXPANSION" and to == "RETEST":
  385|             parsed = _parse_retest_reason(reason)
  386|             rows.append(
  387|                 {
  388|                     "state": "RETEST",
  389|                     "predicate": "P_RET_MIN_DEPTH + P_RET_CEILING + P_RET_DISP_STRENGTH",
  390|                     "values": {
  391|                         "timestamp": ts,
  392|                         "depth_abs_from_reason": parsed.get("depth_abs"),
  393|                         "ceiling_from_reason": parsed.get("ceiling"),
  394|                         "ohlc": bar,
  395|                         "reason": reason,
  396|                         "atr_abs": atr_from_meta,
  397|                     },
  398|                     "threshold": {
  399|                         "retest_min_depth_atr_fraction": cfg.retest_min_depth_atr_fraction,
  400|                         "retest_depth_max": cfg.retest_depth_max,
  401|                         "retest_atr_depth_fraction": cfg.retest_atr_depth_fraction,
  402|                         "max_displacement_strength": cfg.max_displacement_strength,
  403|                         "min_depth_abs": (
  404|                             cfg.retest_min_depth_atr_fraction * atr_from_meta
  405|                             if atr_from_meta
  406|                             else None
  407|                         ),
  408|                     },
  409|                     "checks": {
  410|                         "depth_le_ceiling": (
  411|                             parsed.get("depth_abs") is not None
  412|                             and parsed.get("ceiling") is not None
  413|                             and parsed["depth_abs"] <= parsed["ceiling"]
  414|                         ),
  415|                         "depth_ge_min": (
  416|                             parsed.get("depth_abs") is not None
  417|                             and atr_from_meta is not None
  418|                             and parsed["depth_abs"]
  419|                             >= cfg.retest_min_depth_atr_fraction * atr_from_meta
  420|                         ),
  421|                     },
  422|                     "result": "PASS (transition fired)",
  423|                     "code": "crt_engine_v2.py:1433-1653",
  424|                 }
  425|             )
  426|         elif fr == "RETEST" and to == "EXECUTION":
  427|             rows.append(
  428|                 {
  429|                     "state": "EXECUTION",
  430|                     "predicate": "post-retest gates (session + score + zone) then try_retest_to_execution",
  431|                     "values": {"timestamp": ts, "reason": reason},
  432|                     "threshold": {
  433|                         "score_threshold_CRTConfig": cfg.score_threshold,
  434|                         "session": "must be inside allowed session set",
  435|                     },
  436|                     "result": "PASS",
  437|                     "code": "crt_engine_v2.py RETEST branch",
  438|                 }
  439|             )
  440|         else:
  441|             rows.append(
  442|                 {
  443|                     "state": f"{fr}->{to}",
  444|                     "predicate": "(see chain)",
  445|                     "values": {"timestamp": ts, "reason": reason, "ohlc": bar},
  446|                     "threshold": None,
  447|                     "result": "observed",
  448|                 }
  449|             )
  450|     # fate row
  451|     rows.append(
  452|         {
  453|             "state": "POST_RETEST_FATE",
  454|             "predicate": "session / score / risk after RETEST",
  455|             "values": {"episode_fate": fate},
  456|             "threshold": None,
  457|             "result": fate,
  458|         }
  459|     )
  460|     return rows

### scripts.analysis.crt_state_transition_audit_4m:_bar  (scripts/analysis/crt_state_transition_audit_4m.py:58-74)
   58| def _bar(ts: str, df: pd.DataFrame) -> dict:
   59|     r = _row(ts, df)
   60|     o, h, l, c = float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])
   61|     return {
   62|         "timestamp": str(r["timestamp"]),
   63|         "open": o,
   64|         "high": h,
   65|         "low": l,
   66|         "close": c,
   67|         "body_ratio": candle_math.body_ratio(o, h, l, c),
   68|         "body_size": candle_math.body_size(o, c),
   69|         "candle_range": candle_math.candle_range(h, l),
   70|         "wick_size": candle_math.candle_range(h, l),  # CRT Candle.wick_size == candle_range (F-046)
   71|         "move": abs(c - o),
   72|         "bearish": c < o,
   73|         "bullish": c > o,
   74|     }

### scripts.analysis.crt_state_transition_audit_4m:_row  (scripts/analysis/crt_state_transition_audit_4m.py:47-55)
   47| def _row(ts: str, df: pd.DataFrame) -> pd.Series:
   48|     t = pd.Timestamp(ts)
   49|     m = df[df["timestamp"] == t]
   50|     if m.empty:
   51|         # try without seconds / iso
   52|         m = df[df["timestamp"].astype(str).str.startswith(ts[:16])]
   53|     if m.empty:
   54|         raise KeyError(ts)
   55|     return m.iloc[0]

### scripts.analysis.crt_state_transition_audit_4m:_parse_retest_reason  (scripts/analysis/crt_state_transition_audit_4m.py:77-89)
   77| def _parse_retest_reason(reason: str) -> dict:
   78|     # "Retest | depth_abs=5.92000 ceiling=7.66800"
   79|     out = {}
   80|     if not reason:
   81|         return out
   82|     for part in reason.replace("Retest |", "").split():
   83|         if "=" in part:
   84|             k, v = part.split("=", 1)
   85|             try:
   86|                 out[k.strip()] = float(v)
   87|             except ValueError:
   88|                 out[k.strip()] = v
   89|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2]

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


============================== PACKET D-0055 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0055 (tier D) - root scripts.analysis.crt_threshold_authority_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_census -> _load_yaml_utf8 -> _as_float -> _jsonable
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_threshold_authority_census:main  (scripts/analysis/crt_threshold_authority_census.py:270-336)
  270| def main(argv=None) -> int:
  271|     ap = argparse.ArgumentParser(description=__doc__)
  272|     ap.add_argument(
  273|         "--check", action="store_true",
  274|         help="exit 1 if the pinned undeclared-set or yaml-divergence-set changed",
  275|     )
  276|     args = ap.parse_args(argv)
  277| 
  278|     report = build_census()
  279| 
  280|     print(f"ACTIVE_VERSION      : {report['active_version']}")
  281|     print(f"CRTConfig fields    : {report['field_count']}")
  282|     print(f"ROUTER fields       : {report['router_field_count']}  (FOREX/CRYPTO base)")
  283|     print(f"crt_engine fields   : {report['crt_engine_field_count']}")
  284|     print(f"params fields       : {report['params_field_count']}")
  285|     print(f"YAML thresholds     : {report['yaml_threshold_count']}")
  286|     print()
  287|     print(f"UNDECLARED anywhere ({len(report['undeclared_fields'])}): "
  288|           f"{report['undeclared_fields']}")
  289|     print(f"ROUTER differentiation INERT ({len(report['router_class_differentiation_inert_fields'])}): "
  290|           f"{report['router_class_differentiation_inert_fields']}")
  291|     print(f"YAML vs RESOLVED diverged ({len(report['yaml_diverged_fields'])}): "
  292|           f"{report['yaml_diverged_fields']}")
  293|     print()
  294|     header = (f"{'field':36s} {'code':>8s} {'router(F/C)':>14s} {'engine':>8s} "
  295|               f"{'params':>8s} {'resolved':>10s} {'yaml':>8s}   class / yaml-verdict")
  296|     print(header)
  297|     print("-" * len(header))
  298|     for r in report["rows"]:
  299|         rf = r["router_forex"]
  300|         rc = r["router_crypto"]
  301|         rfc = f"{rf}/{rc}" if rf is not None else "--"
  302|         print(
  303|             f"{r['field']:36s} {str(r['code_default']):>8s} {rfc:>14s} "
  304|             f"{str(r['crt_engine']):>8s} {str(r['params']):>8s} "
  305|             f"{str(r['resolved_xauusd']):>10s} {str(r['yaml_threshold']):>8s}   "
  306|             f"{r['classification']} / {r['yaml_vs_resolved_verdict']}"
  307|         )
  308| 
  309|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  310|     OUT_JSON.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
  311|     print(f"\nwrote {OUT_JSON.relative_to(ROOT)}")
  312| 
  313|     if args.check:
  314|         ok = True
  315|         actual_undeclared = frozenset(report["undeclared_fields"])
  316|         if actual_undeclared != _PINNED_UNDECLARED_KEYS:
  317|             print(
  318|                 f"\nINSTRUMENT DRIFT (undeclared set): "
  319|                 f"added={sorted(actual_undeclared - _PINNED_UNDECLARED_KEYS)} "
  320|                 f"removed={sorted(_PINNED_UNDECLARED_KEYS - actual_undeclared)}",
  321|                 file=sys.stderr,
  322|             )
  323|             ok = False
  324|         actual_diverged = frozenset(report["yaml_diverged_fields"])
  325|         if actual_diverged != _PINNED_YAML_DIVERGED_KEYS:
  326|             print(
  327|                 f"\nINSTRUMENT DRIFT (yaml-divergence set): "
  328|                 f"added={sorted(actual_diverged - _PINNED_YAML_DIVERGED_KEYS)} "
  329|                 f"removed={sorted(_PINNED_YAML_DIVERGED_KEYS - actual_diverged)}",
  330|                 file=sys.stderr,
  331|             )
  332|             ok = False
  333|         if not ok:
  334|             return 1
  335|         print("\n--check OK: both pinned sets match the frozen instrument.")
  336|     return 0

### scripts.analysis.crt_threshold_authority_census:build_census  (scripts/analysis/crt_threshold_authority_census.py:160-267)
  160| def build_census() -> dict:
  161|     from config_layer.state_identity import CRTConfig
  162|     from config_layer.production_config import load_prod_config_from_registry
  163| 
  164|     active_version = ACTIVE_VERSION_FILE.read_text(encoding="utf-8").strip()
  165|     prod_json = json.loads(
  166|         (ROOT / "configs" / "production" / f"{active_version}.json").read_text(encoding="utf-8")
  167|     )
  168|     router_classes = (prod_json.get("market_router") or {}).get("classes", {})
  169|     crt_engine_section = prod_json.get("crt_engine", {})
  170|     params_section = prod_json.get("params", {})
  171|     # EXTERNAL: fields whose real declaration site is a section outside crt_engine/params,
  172|     # applied by the loader AFTER that merge (config_layer.production_config's post-merge
  173|     # mutations, e.g. resolve_allowed_sessions). Set imported from crt_config_completeness so
  174|     # this script and that module cannot independently drift on which fields these are.
  175|     external_sections = {
  176|         field: prod_json.get(owner.split(".", 1)[0], {})
  177|         for field, owner in EXTERNALLY_OWNED_FIELDS.items()
  178|     }
  179| 
  180|     yaml_doc = _load_yaml_utf8(CRT_STATES_YAML)
  181|     yaml_thresholds = {
  182|         k: v for k, v in (yaml_doc.get("thresholds") or {}).items()
  183|         if not isinstance(v, dict)  # skip the nested `lifecycle` block
  184|     }
  185| 
  186|     bare = crt_config_for_test()
  187|     resolved_ref = load_prod_config_from_registry(active_version, REFERENCE_INSTRUMENT)
  188|     resolved_cross = load_prod_config_from_registry(active_version, CROSS_CLASS_INSTRUMENT)
  189| 
  190|     fields = [f.name for f in dataclasses.fields(CRTConfig)]
  191|     rows = []
  192|     undeclared = []
  193|     yaml_diverged = []
  194|     router_inert_keys = []
  195| 
  196|     for f in fields:
  197|         code_default = getattr(bare, f)
  198|         resolved_value = getattr(resolved_ref, f)
  199|         resolved_cross_value = getattr(resolved_cross, f)
  200| 
  201|         declared_where = []
  202|         if f in router_classes.get("FOREX", {}) or f in router_classes.get("CRYPTO", {}):
  203|             declared_where.append("router")
  204|         if f in crt_engine_section:
  205|             declared_where.append("crt_engine")
  206|         if f in params_section:
  207|             declared_where.append("params")
  208|         if f in EXTERNALLY_OWNED_FIELDS:
  209|             owner_section, _, owner_key = EXTERNALLY_OWNED_FIELDS[f].partition(".")
  210|             if owner_key in external_sections.get(f, {}):
  211|                 declared_where.append(owner_section)
  212| 
  213|         if not declared_where:
  214|             classification = "UNDECLARED"
  215|             undeclared.append(f)
  216|         elif resolved_value == code_default:
  217|             classification = "DECLARED_DEFAULT"
  218|         else:
  219|             classification = "DECLARED_TUNED"
  220| 
  221|         router_inert = False
  222|         if "router" in declared_where:
  223|             router_inert = (resolved_value == resolved_cross_value)
  224|             if router_inert:
  225|                 router_inert_keys.append(f)
  226| 
  227|         yaml_value = yaml_thresholds.get(f)
  228|         yaml_verdict = None
  229|         if yaml_value is not None:
  230|             ry, rv = _as_float(yaml_value), _as_float(resolved_value)
  231|             if ry is not None and rv is not None:
  232|                 yaml_verdict = "agree" if ry == rv else "diverged"
  233|                 if yaml_verdict == "diverged":
  234|                     yaml_diverged.append(f)
  235|             else:
  236|                 yaml_verdict = "unparseable"
  237| 
  238|         rows.append({
  239|             "field": f,
  240|             "code_default": _jsonable(code_default),
  241|             "router_forex": _jsonable(router_classes.get("FOREX", {}).get(f)),
  242|             "router_crypto": _jsonable(router_classes.get("CRYPTO", {}).get(f)),
  243|             "crt_engine": _jsonable(crt_engine_section.get(f)),
  244|             "params": _jsonable(params_section.get(f)),
  245|             "resolved_xauusd": _jsonable(resolved_value),
  246|             "resolved_btcusdt": _jsonable(resolved_cross_value),
  247|             "yaml_threshold": _jsonable(yaml_value),
  248|             "declared_where": declared_where,
  249|             "classification": classification,
  250|             "router_class_differentiation_inert": router_inert,
  251|             "yaml_vs_resolved_verdict": yaml_verdict,
  252|         })
  253| 
  254|     return {
  255|         "active_version": active_version,
  256|         "reference_instrument": REFERENCE_INSTRUMENT,
  257|         "cross_class_instrument": CROSS_CLASS_INSTRUMENT,
  258|         "field_count": len(fields),
  259|         "router_field_count": len({k for v in router_classes.values() for k in v}),
  260|         "crt_engine_field_count": len(crt_engine_section),
  261|         "params_field_count": len(params_section),
  262|         "yaml_threshold_count": len(yaml_thresholds),
  263|         "undeclared_fields": sorted(undeclared),
  264|         "router_class_differentiation_inert_fields": sorted(router_inert_keys),
  265|         "yaml_diverged_fields": sorted(yaml_diverged),
  266|         "rows": rows,
  267|     }

### scripts.analysis.crt_threshold_authority_census:_jsonable  (scripts/analysis/crt_threshold_authority_census.py:148-157)
  148| def _jsonable(v):
  149|     """Render a resolved CRTConfig field value (which may be a tuple, dict-of-time, etc.) into
  150|     something json.dumps can serialize, without lying about the value."""
  151|     if isinstance(v, dict):
  152|         return {str(k): _jsonable(x) for k, x in v.items()}
  153|     if isinstance(v, (tuple, list)):
  154|         return [_jsonable(x) for x in v]
  155|     if hasattr(v, "isoformat"):  # datetime.time
  156|         return v.isoformat()
  157|     return v
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
TRIVIAL (omitted, <= 4 lines): _load_yaml_utf8, _as_float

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


============================== PACKET D-0056 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0056 (tier D) - root scripts.analysis.crt_xauusd_runtime_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_backtest -> _compare
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_xauusd_runtime_trace:main  (scripts/analysis/crt_xauusd_runtime_trace.py:401-436)
  401| def main() -> int:
  402|     ap = argparse.ArgumentParser()
  403|     ap.add_argument("--mode", choices=["baseline", "trace", "both"], default="both")
  404|     ap.add_argument("--output-dir", default="results/crt_xauusd_trace_run")
  405|     args = ap.parse_args()
  406|     root = Path(args.output_dir)
  407|     root.mkdir(parents=True, exist_ok=True)
  408| 
  409|     baseline_pin = None
  410|     trace_pin = None
  411|     if args.mode in ("baseline", "both"):
  412|         print("=== BASELINE RUN ===", flush=True)
  413|         baseline_pin = _run_backtest(
  414|             str(root / "baseline"),
  415|             enable_trace=False,
  416|             trace_path=None,
  417|         )
  418|         print(json.dumps(baseline_pin.get("metrics"), indent=2), flush=True)
  419| 
  420|     if args.mode in ("trace", "both"):
  421|         print("=== TRACE RUN ===", flush=True)
  422|         trace_pin = _run_backtest(
  423|             str(root / "trace"),
  424|             enable_trace=True,
  425|             trace_path=root / "runtime_trace.jsonl",
  426|         )
  427|         print(json.dumps(trace_pin.get("metrics"), indent=2), flush=True)
  428| 
  429|     if baseline_pin and trace_pin:
  430|         cmp = _compare(baseline_pin, trace_pin)
  431|         cmp_path = root / "parity_compare.json"
  432|         cmp_path.write_text(json.dumps(cmp, indent=2), encoding="utf-8")
  433|         print("=== PARITY ===", flush=True)
  434|         print(json.dumps(cmp, indent=2), flush=True)
  435|         return 0 if cmp["TRACE_BEHAVIOR_PARITY"] == "PASS" else 2
  436|     return 0

### scripts.analysis.crt_xauusd_runtime_trace:_run_backtest  (scripts/analysis/crt_xauusd_runtime_trace.py:33-362)
   33| def _run_backtest(output_dir: str, enable_trace: bool, trace_path: Path | None) -> dict:
   34|     from config_layer.config_builder import ConfigBuilder
   35|     from config_layer.crt_engine_v2 import CRTEngine, Direction
   36|     from config_layer.production_config import PROD_VERSION, get_active_version
   37|     from runtime.backtest_v2 import (
   38|         BacktestConfig,
   39|         BacktestRunner,
   40|         CandleLoader,
   41|         load_prod_config_from_registry,
   42|     )
   43| 
   44|     instrument = "XAUUSD"
   45|     csv_path = "data/mt5/XAUUSD_M15.csv"
   46|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
   47|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=0.01, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   48|     cfg.instrument = instrument
   49|     cfg.pip_size = 0.01
   50|     cfg.scorer_mode = "calibrated"
   51| 
   52|     # ── Observational wrap (post-call append only) ──────────────────────────
   53|     orig_process = CRTEngine.process_candle
   54|     sample_budget = {"n": 0, "max_samples": 80, "all_events": 0}
   55| 
   56|     def process_candle_traced(self, candle, htf_candle_id):  # type: ignore[no-untyped-def]
   57|         state_before = self.state.current_state.name
   58|         atr_before = float(self.state.atr_abs)
   59|         result = orig_process(self, candle, htf_candle_id)
   60|         if not enable_trace or trace_path is None:
   61|             return result
   62| 
   63|         action = result.get("action", "NONE")
   64|         state_after = self.state.current_state.name
   65|         interesting = (
   66|             action not in ("NONE",)
   67|             or state_before != state_after
   68|             or (self.state.active_trade is not None and action.startswith("TRADE_"))
   69|         )
   70|         # Always keep terminal / gate events; keep a small raw sample for IN proof.
   71|         keep_sample = sample_budget["n"] < sample_budget["max_samples"] and (
   72|             sample_budget["n"] < 5
   73|             or candle.index % 5000 == 0
   74|             or interesting
   75|         )
   76|         if not keep_sample and not interesting:
   77|             return result
   78| 
   79|         sample_budget["n"] += 1 if keep_sample else 0
   80|         if interesting:
   81|             sample_budget["all_events"] += 1
   82| 
   83|         rng = self.state.active_range
   84|         sw = self.state.sweep_event
   85|         disp = self.state.displacement_candle
   86|         rt = self.state.retest_candle
   87|         rs = self.state.risk_score
   88|         trade = self.state.active_trade
   89| 
   90|         # Recompute CRT-consumed geometry for trace (read-only; not fed back).
   91|         body_size = abs(candle.close - candle.open)
   92|         candle_range = candle.high - candle.low
   93|         body_ratio = (body_size / candle_range) if candle_range > 0 else 0.0
   94|         mid = ((rng.h_ref + rng.l_ref) / 2.0) if rng else None
   95| 
   96|         formula_rows = []
   97|         formula_rows.append({
   98|             "formula_id": "FM-ATR-SMA",
   99|             "inputs": {"period": self.config.atr_period, "buffer_len": len(self.candle_buffer)},
  100|             "output": float(self.state.atr_abs),
  101|         })
  102|         formula_rows.append({
  103|             "formula_id": "FM-BODY_RATIO",
  104|             "inputs": {"open": candle.open, "high": candle.high, "low": candle.low, "close": candle.close},
  105|             "output": body_ratio,
  106|         })
  107|         formula_rows.append({
  108|             "formula_id": "FM-CANDLE_RANGE",
  109|             "inputs": {"high": candle.high, "low": candle.low},
  110|             "output": candle_range,
  111|         })
  112|         formula_rows.append({
  113|             "formula_id": "FM-BODY_SIZE",
  114|             "inputs": {"open": candle.open, "close": candle.close},
  115|             "output": body_size,
  116|         })
  117|         formula_rows.append({
  118|             "formula_id": "FM-EMA",
  119|             "inputs": {
  120|                 "close": candle.close,
  121|                 "ema_fast": self.config.ema_fast,
  122|                 "ema_slow": self.config.ema_slow,
  123|             },
  124|             "output": {
  125|                 "ema_fast_val": float(self.state.ema_fast_val),
  126|                 "ema_slow_val": float(self.state.ema_slow_val),
  127|             },
  128|         })
  129|         if rs is not None:
  130|             formula_rows.append({
  131|                 "formula_id": "FM-RISK_SCORE_FINAL",
  132|                 "inputs": {
  133|                     "sweep": rs.sweep_score,
  134|                     "breakout": rs.breakout_score,
  135|                     "retest": rs.retest_score,
  136|                     "time": rs.time_score,
  137|                     "decay": rs.decay_factor,
  138|                     "override": rs.score_override,
  139|                 },
  140|                 "output": float(rs.final),
  141|             })
  142|         if self.state.cached_features:
  143|             formula_rows.append({
  144|                 "formula_id": "FM-027/FM-028_CACHE",
  145|                 "inputs": dict(self.state.cached_features),
  146|                 "output": dict(self.state.cached_features),
  147|             })
  148| 
  149|         gates = []
  150|         if action in (
  151|             "DISPLACEMENT_CONFIRMED",
  152|             "EXPANSION_CONFIRMED",
  153|             "RETEST_CONFIRMED",
  154|             "TRADE_OPENED",
  155|             "FILTER_REJECTED",
  156|             "SWEEP_EXPIRED",
  157|             "EXPANSION_EXPIRED",
  158|             "SHADOW_ADVISORY_BLOCK",
  159|         ):
  160|             gates.append({
  161|                 "gate_name": action,
  162|                 "threshold_or_config": {
  163|                     "body_ratio_min": self.config.body_ratio_min,
  164|                     "atr_min_displacement": self.config.atr_min_displacement,
  165|                     "atr_multiplier_min": self.config.atr_multiplier_min,
  166|                     "expansion_atr_min_distance": self.config.expansion_atr_min_distance,
  167|                     "retest_depth_max": self.config.retest_depth_max,
  168|                     "retest_atr_depth_fraction": self.config.retest_atr_depth_fraction,
  169|                     "max_displacement_strength": self.config.max_displacement_strength,
  170|                     "tier_1_threshold": self.config.tier_1_threshold,
  171|                     "tier_2_threshold": self.config.tier_2_threshold,
  172|                     "score_threshold": self.config.score_threshold,
  173|                     "allowed_sessions": list(self.config.allowed_sessions),
  174|                 },
  175|                 "observed": {
  176|                     "body_ratio": body_ratio,
  177|                     "body_size": body_size,
  178|                     "candle_range": candle_range,
  179|                     "atr": float(self.state.atr_abs),
  180|                     "atr_before": atr_before,
  181|                 },
  182|                 "pass_fail": "pass" if action in (
  183|                     "DISPLACEMENT_CONFIRMED",
  184|                     "EXPANSION_CONFIRMED",
  185|                     "RETEST_CONFIRMED",
  186|                     "TRADE_OPENED",
  187|                 ) else "terminal_non_trade",
  188|             })
  189| 
  190|         rec = {
  191|             "symbol": instrument,
  192|             "timestamp": candle.timestamp.isoformat(sep=" "),
  193|             "candle_index": candle.index,
  194|             "raw_ohlcv": {
  195|                 "open": candle.open,
  196|                 "high": candle.high,
  197|                 "low": candle.low,
  198|                 "close": candle.close,
  199|                 "volume": candle.volume,
  200|             },
  201|             "crt_inputs": {
  202|                 "htf_candle_id": htf_candle_id,
  203|                 "atr": float(self.state.atr_abs),
  204|                 "active_range": (
  205|                     {
  206|                         "h_ref": rng.h_ref,
  207|                         "l_ref": rng.l_ref,
  208|                         "equilibrium": rng.equilibrium,
  209|                         "size": rng.size,
  210|                         "htf_candle_id": rng.htf_candle_id,
  211|                         "session": rng.session,
  212|                     }
  213|                     if rng
  214|                     else None
  215|                 ),
  216|                 "sweep": (
  217|                     {
  218|                         "direction": sw.direction.value if sw else None,
  219|                         "price": sw.price if sw else None,
  220|                         "double_confirmed": sw.double_confirmed if sw else None,
  221|                         "candle_index": sw.candle_index if sw else None,
  222|                         "sweep_type": sw.sweep_type if sw else None,
  223|                     }
  224|                     if sw
  225|                     else None
  226|                 ),
  227|                 "displacement_ohlc": (
  228|                     {
  229|                         "open": disp.open,
  230|                         "high": disp.high,
  231|                         "low": disp.low,
  232|                         "close": disp.close,
  233|                         "index": disp.index,
  234|                     }
  235|                     if disp
  236|                     else None
  237|                 ),
  238|                 "retest_ohlc": (
  239|                     {
  240|                         "open": rt.open,
  241|                         "high": rt.high,
  242|                         "low": rt.low,
  243|                         "close": rt.close,
  244|                         "index": rt.index,
  245|                     }
  246|                     if rt
  247|                     else None
  248|                 ),
  249|                 "ema_fast_val": float(self.state.ema_fast_val),
  250|                 "ema_slow_val": float(self.state.ema_slow_val),
  251|                 "direction": (
  252|                     self.state.direction.value
  253|                     if self.state.direction is not None
  254|                     else None
  255|                 ),
  256|                 "cached_features": dict(self.state.cached_features)
  257|                 if self.state.cached_features
  258|                 else None,
  259|                 "evaluating_soft_conf": self.state.evaluating_soft_conf,
  260|                 "soft_conf_candles": self.state.soft_conf_candles,
  261|             },
  262|             "crt_formulas": formula_rows,
  263|             "crt_state": {
  264|                 "state_before": state_before,
  265|                 "state_after": state_after,
  266|                 "transition_reason": result.get("reason")
  267|                 or (action if state_before != state_after else None),
  268|             },
  269|             "crt_gates": gates,
  270|             "crt_output": {
  271|                 "terminal_result": action,
  272|                 "emitted_values": {
  273|                     k: result[k]
  274|                     for k in result
  275|                     if k not in ("candle",)
  276|                 },
  277|                 "trade": (
  278|                     {
  279|                         "id": trade.id,
  280|                         "direction": trade.direction.value,
  281|                         "entry": trade.entry_price,
  282|                         "sl": trade.sl_price,
  283|                         "tp1": trade.tp1_price,
  284|                         "tp2": trade.tp2_price,
  285|                         "risk_pct": trade.risk_pct,
  286|                         "status": trade.status,
  287|                     }
  288|                     if trade is not None and action == "TRADE_OPENED"
  289|                     else None
  290|                 ),
  291|                 "range_mid": mid,
  292|             },
  293|         }
  294|         with open(trace_path, "a", encoding="utf-8") as tf:
  295|             tf.write(json.dumps(rec, default=str) + "\n")
  296|         return result
  297| 
  298|     if enable_trace:
  299|         CRTEngine.process_candle = process_candle_traced  # type: ignore[method-assign]
  300|         if trace_path is not None:
  301|             trace_path.parent.mkdir(parents=True, exist_ok=True)
  302|             if trace_path.exists():
  303|                 trace_path.unlink()
  304|             trace_path.write_text("", encoding="utf-8")
  305| 
  306|     try:
  307|         loader = CandleLoader(csv_path, instrument)
  308|         runner = BacktestRunner(cfg, csv_path=csv_path, skip_features=False)
  309|         metrics = runner.run(loader.stream(), loader.count(), output_dir)
  310|     finally:
  311|         CRTEngine.process_candle = orig_process  # type: ignore[method-assign]
  312| 
  313|     out = Path(output_dir)
  314|     # find latest instrument dir
  315|     trade_csvs = sorted(out.rglob(f"{instrument}_trades.csv"))
  316|     summary_jsons = sorted(out.rglob(f"{instrument}_summary.json"))
  317|     report_txts = sorted(out.rglob(f"{instrument}_report.txt"))
  318| 
  319|     summary = {}
  320|     if summary_jsons:
  321|         summary = json.loads(summary_jsons[-1].read_text(encoding="utf-8"))
  322| 
  323|     trade_path = trade_csvs[-1] if trade_csvs else None
  324|     trade_hash = _sha256(trade_path) if trade_path and trade_path.exists() else None
  325|     summary_path = summary_jsons[-1] if summary_jsons else None
  326|     summary_hash = _sha256(summary_path) if summary_path and summary_path.exists() else None
  327| 
  328|     pin = {
  329|         "active_version": get_active_version(),
  330|         "prod_version": PROD_VERSION,
  331|         "instrument": instrument,
  332|         "csv_path": str(Path(csv_path).resolve()),
  333|         "corpus_sha256": _sha256(Path(csv_path)),
  334|         "BACKTEST_ENGINE_GATE": os.environ.get("BACKTEST_ENGINE_GATE"),
  335|         "scorer_mode": cfg.scorer_mode,
  336|         "output_dir": str(out.resolve()),
  337|         "trade_csv": str(trade_path) if trade_path else None,
  338|         "trade_csv_sha256": trade_hash,
  339|         "summary_json": str(summary_path) if summary_path else None,
  340|         "summary_json_sha256": summary_hash,
  341|         "report_txt": str(report_txts[-1]) if report_txts else None,
  342|         "metrics": {
  343|             "approved_trades": getattr(metrics, "approved_trades", None),
  344|             "win_rate": getattr(metrics, "win_rate", None),
  345|             "avg_rr_net": getattr(metrics, "avg_rr_net", None),
  346|             "profit_factor": getattr(metrics, "profit_factor", None),
  347|             "max_drawdown_pct": getattr(metrics, "max_drawdown_pct", None),
  348|             "total_pnl_rr_net": getattr(metrics, "total_pnl_rr_net", None),
  349|             "funnel_counts": getattr(metrics, "funnel_counts", None),
  350|         },
  351|         "trace_enabled": enable_trace,
  352|         "trace_path": str(trace_path) if trace_path else None,
  353|         "trace_event_count": sample_budget["all_events"] if enable_trace else 0,
  354|         "trace_sample_rows": sample_budget["n"] if enable_trace else 0,
  355|         "crt_config": asdict(crt_cfg) if hasattr(crt_cfg, "__dataclass_fields__") else {},
  356|     }
  357|     # serialize time objects
  358|     pin_path = out / ("baseline_pin.json" if not enable_trace else "trace_pin.json")
  359|     pin_path.parent.mkdir(parents=True, exist_ok=True)
  360|     with open(pin_path, "w", encoding="utf-8") as f:
  361|         json.dump(pin, f, indent=2, default=str)
  362|     return pin

### scripts.analysis.crt_xauusd_runtime_trace:_compare  (scripts/analysis/crt_xauusd_runtime_trace.py:365-398)
  365| def _compare(baseline: dict, traced: dict) -> dict:
  366|     b_tr = baseline.get("trade_csv_sha256")
  367|     t_tr = traced.get("trade_csv_sha256")
  368|     b_sum = baseline.get("summary_json_sha256")
  369|     t_sum = traced.get("summary_json_sha256")
  370|     bm = baseline.get("metrics") or {}
  371|     tm = traced.get("metrics") or {}
  372|     keys = [
  373|         "approved_trades",
  374|         "win_rate",
  375|         "avg_rr_net",
  376|         "profit_factor",
  377|         "max_drawdown_pct",
  378|         "total_pnl_rr_net",
  379|     ]
  380|     metric_eq = {k: (bm.get(k) == tm.get(k)) for k in keys}
  381|     # funnel may be dict — compare as json
  382|     funnel_eq = json.dumps(bm.get("funnel_counts"), sort_keys=True, default=str) == json.dumps(
  383|         tm.get("funnel_counts"), sort_keys=True, default=str
  384|     )
  385|     trade_id = b_tr is not None and b_tr == t_tr
  386|     summary_id = b_sum is not None and b_sum == t_sum
  387|     parity = trade_id and all(metric_eq.values()) and funnel_eq
  388|     return {
  389|         "TRACE_BEHAVIOR_PARITY": "PASS" if parity else "FAIL",
  390|         "trade_csv_byte_identical": trade_id,
  391|         "summary_json_byte_identical": summary_id,
  392|         "metric_equality": metric_eq,
  393|         "funnel_equality": funnel_eq,
  394|         "baseline_trades": bm.get("approved_trades"),
  395|         "trace_trades": tm.get("approved_trades"),
  396|         "baseline_trade_sha256": b_tr,
  397|         "trace_trade_sha256": t_tr,
  398|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.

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


============================== PACKET D-0058 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0058 (tier D) - root scripts.analysis.detection_sweep:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_one -> _verdict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.detection_sweep:main  (scripts/analysis/detection_sweep.py:120-182)
  120| def main(argv=None) -> int:
  121|     ap = argparse.ArgumentParser(description=__doc__)
  122|     ap.add_argument("--instrument", default="BNBUSDT")
  123|     ap.add_argument("--csv", default=None)
  124|     ap.add_argument("--family", default="expansion",
  125|                     help="expansion | displacement | body | all")
  126|     ap.add_argument("--output-dir", default=str(_ROOT / "results" / "detection_sweep" / "_runs"))
  127|     ap.add_argument("--results-json", default=None)
  128|     args = ap.parse_args()
  129| 
  130|     instrument = args.instrument
  131|     csv_path = args.csv or str(_ROOT / "data" / f"{instrument}_M15.csv")
  132|     if not Path(csv_path).exists():
  133|         sys.exit(f"[ERROR] data file not found: {csv_path}")
  134|     Path(args.output_dir).mkdir(parents=True, exist_ok=True)
  135|     fams = list(FAMILIES) if args.family == "all" else [args.family]
  136|     for f in fams:
  137|         if f not in FAMILIES:
  138|             sys.exit(f"[ERROR] unknown family '{f}'. Valid: {list(FAMILIES)} or 'all'")
  139| 
  140|     base_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
  141|     print(f"[detection_sweep] instrument={instrument} prod={PROD_VERSION}")
  142|     print(f"[detection_sweep] V0 base: exp_atr_min={base_cfg.expansion_atr_min_distance} "
  143|           f"atr_min_disp={base_cfg.atr_min_displacement} conf_body_min={base_cfg.confirmation_body_min}\n")
  144| 
  145|     v0 = _run_one(base_cfg, instrument, csv_path, args.output_dir, "V0_baseline")
  146|     v0["variant"] = "V0_baseline"
  147|     print(f"  V0: trades={v0['approved_trades']} PF={v0['profit_factor']:.3f} "
  148|           f"exp={v0['expectancy_rr']:+.3f} maxDD={v0['max_drawdown_pct']*100:.2f}% "
  149|           f"funnel={v0['funnel']} disp->exp={v0['disp_to_exp_pct']}%\n")
  150| 
  151|     rows = [v0]
  152|     for fam in fams:
  153|         knob, factors = FAMILIES[fam]
  154|         base_val = getattr(base_cfg, knob)
  155|         for factor in factors:
  156|             val = round(base_val * factor, 4)
  157|             label = f"{fam}:{knob}={val}(x{factor})"
  158|             crt_cfg = dataclasses.replace(base_cfg, **{knob: val})
  159|             r = _run_one(crt_cfg, instrument, csv_path, args.output_dir, label)
  160|             r["variant"] = label; r["knob"] = knob; r["value"] = val
  161|             r["verdict"] = _verdict(v0, r)
  162|             rows.append(r)
  163|             v = r["verdict"]
  164|             print(f"  {label}: trades={r['approved_trades']} (dN{v['trade_gain']*100:+.0f}%) "
  165|                   f"PF={r['profit_factor']:.3f} exp={r['expectancy_rr']:+.3f} "
  166|                   f"maxDD={r['max_drawdown_pct']*100:.2f}% disp->exp={r['disp_to_exp_pct']}% "
  167|                   f"EXEC={r['funnel']['EXECUTION']}  [{'PASS' if v['PASS'] else 'fail'}]")
  168| 
  169|     out = Path(args.results_json) if args.results_json else (
  170|         _ROOT / "results" / "detection_sweep" / f"{instrument.lower()}_{args.family}.json")
  171|     out.parent.mkdir(parents=True, exist_ok=True)
  172|     out.write_text(json.dumps({
  173|         "schema": "detection_sweep_v1",
  174|         "status": "MEASURE-ONLY (no config change / no promotion)",
  175|         "generated_at": datetime.now(timezone.utc).isoformat(),
  176|         "instrument": instrument, "prod_version": PROD_VERSION,
  177|         "guardrails": {"min_trade_gain": _MIN_TRADE_GAIN, "pf_retention": _PF_RETENTION,
  178|                        "exp_retention": _EXP_RETENTION, "maxdd_ceil": _MAXDD_CEIL},
  179|         "v0": v0, "rows": rows,
  180|     }, indent=2), encoding="utf-8")
  181|     print(f"\nOUTPUT:detection_sweep:{out.resolve()}")
  182|     return 0

### scripts.analysis.detection_sweep:_run_one  (scripts/analysis/detection_sweep.py:71-95)
   71| def _run_one(crt_cfg, instrument: str, csv_path: str, output_dir: str, label: str) -> dict:
   72|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   73|     cfg.instrument = instrument
   74|     cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
   75|     loader = CandleLoader(csv_path, instrument)
   76|     runner = BacktestRunner(cfg, csv_path=csv_path,
   77|                             overrides={"diagnostic": label, "instrument": instrument})
   78|     t0 = time.time()
   79|     m = runner.run(loader.stream(), loader.count(), output_dir)
   80|     fc = m.funnel_counts or {}
   81|     return {
   82|         "label": label,
   83|         "approved_trades": int(m.approved_trades),
   84|         "win_rate": round(float(m.win_rate), 4),
   85|         "expectancy_rr": round(float(m.avg_rr_net), 4),
   86|         "profit_factor": round(float(m.profit_factor), 4),
   87|         "total_return_pct": round(float(m.total_return_pct), 6),
   88|         "max_drawdown_pct": round(float(m.max_drawdown_pct), 6),
   89|         "return_to_max_dd": round(float(m.return_to_max_dd), 4),
   90|         "funnel": {k: int(fc.get(k, 0)) for k in
   91|                    ("DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION")},
   92|         "disp_to_exp_pct": round(fc.get("EXPANSION", 0) / fc.get("DISPLACEMENT", 1) * 100, 2)
   93|         if fc.get("DISPLACEMENT") else None,
   94|         "elapsed_s": round(time.time() - t0, 1),
   95|     }

### scripts.analysis.detection_sweep:_verdict  (scripts/analysis/detection_sweep.py:98-117)
   98| def _verdict(v0: dict, r: dict) -> dict:
   99|     tr_gain = (r["approved_trades"] - v0["approved_trades"]) / max(v0["approved_trades"], 1)
  100|     pf_ret = r["profit_factor"] / v0["profit_factor"] if v0["profit_factor"] else 0.0
  101|     exp_ret = (r["expectancy_rr"] / v0["expectancy_rr"]
  102|                if v0["expectancy_rr"] > 0 else (1.0 if r["expectancy_rr"] >= v0["expectancy_rr"] else 0.0))
  103|     dd_ratio = r["max_drawdown_pct"] / v0["max_drawdown_pct"] if v0["max_drawdown_pct"] else 1.0
  104|     checks = {
  105|         "trade_gain_ge_50pct": tr_gain >= _MIN_TRADE_GAIN,
  106|         "pf_ge_90pct": pf_ret >= _PF_RETENTION,
  107|         "expectancy_ge_90pct": exp_ret >= _EXP_RETENTION,
  108|         "maxdd_le_125pct": dd_ratio <= _MAXDD_CEIL,
  109|         # ABSOLUTE profitability floor — retention vs an unprofitable baseline is
  110|         # degenerate (more trades = more loss). A pass must be profitable in
  111|         # absolute terms, not merely "not much worse than a losing baseline".
  112|         "pf_abs_ge_1": r["profit_factor"] >= 1.0,
  113|         "expectancy_positive": r["expectancy_rr"] > 0.0,
  114|     }
  115|     return {"trade_gain": round(tr_gain, 3), "pf_retention": round(pf_ret, 3),
  116|             "exp_retention": round(exp_ret, 3), "maxdd_ratio": round(dd_ratio, 3),
  117|             "checks": checks, "PASS": all(checks.values())}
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


============================== PACKET D-0059 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0059 (tier D) - root scripts.analysis.early_invalidation_ab:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _agg -> _print_report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.early_invalidation_ab:main  (scripts/analysis/early_invalidation_ab.py:162-192)
  162| def main(argv=None) -> int:
  163|     ap = argparse.ArgumentParser(description=__doc__)
  164|     ap.add_argument("--instrument", required=True)
  165|     ap.add_argument("--opportunities", type=Path, default=None)
  166|     ap.add_argument("--csv", type=Path, default=None)
  167|     ap.add_argument("--output", type=Path, default=None)
  168|     ap.add_argument("--k", type=int, default=3, help="candles-to-first-move checkpoint")
  169|     ap.add_argument("--trail-mult", type=float, default=0.5)
  170|     ap.add_argument("--max-forward-candles", type=int, default=40)
  171|     args = ap.parse_args(argv)
  172|     logging.basicConfig(level=logging.INFO,
  173|                         format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
  174| 
  175|     opp = args.opportunities
  176|     if opp is None:
  177|         base = Path("logs") / args.instrument
  178|         found = sorted(base.rglob("opportunities.jsonl")) if base.exists() else []
  179|         if not found:
  180|             ap.error(f"No opportunities.jsonl under {base}; pass --opportunities")
  181|         opp = found[0]
  182|     csv_path = args.csv or (Path("data") / f"{args.instrument}_M15.csv")
  183|     out = args.output or (Path("results/analysis") /
  184|                           f"early_invalidation_ab_{args.instrument}.json")
  185|     out.parent.mkdir(parents=True, exist_ok=True)
  186| 
  187|     r = run(opp, csv_path, k=args.k, trail_mult=args.trail_mult,
  188|             max_forward_candles=args.max_forward_candles)
  189|     out.write_text(json.dumps(r, indent=2), encoding="utf-8")
  190|     _print_report(args.instrument, r)
  191|     print(f"\nOUTPUT:early_invalidation_ab:{out.resolve()}")
  192|     return 0

### scripts.analysis.early_invalidation_ab:run  (scripts/analysis/early_invalidation_ab.py:71-143)
   71| def run(opp_path: Path, csv_path: Path, *, k: int, trail_mult: float,
   72|         max_forward_candles: int) -> dict:
   73|     ts, highs, lows, closes = load_candles(csv_path)
   74|     idx = {t: i for i, t in enumerate(ts)}
   75| 
   76|     control_rr, treat_rr = [], []
   77|     n_cut = 0
   78|     saved = 0.0          # Σ(treat - natural) over cut eventual-losers (>=0 expected)
   79|     forgone = 0.0        # Σ(natural - treat) over cut eventual-winners (>=0 magnitude)
   80|     cut_losers = cut_winners = 0
   81|     n = skipped = 0
   82| 
   83|     for rec in iter_jsonl(opp_path):
   84|         t = str(rec.get("timestamp", ""))
   85|         i = idx.get(t)
   86|         if i is None:
   87|             skipped += 1
   88|             continue
   89|         entry = float(rec["entry"]); sl = float(rec["sl"]); tp = float(rec["tp"])
   90|         direction = rec["direction"]; rd = abs(entry - sl)
   91|         if rd <= 0:
   92|             skipped += 1
   93|             continue
   94|         end = min(i + 1 + int(max_forward_candles), len(highs))
   95|         bars = [(highs[j], lows[j], closes[j]) for j in range(i + 1, end)]
   96|         nat = simulate_with_timing(direction, entry, sl, tp, bars, rd, trail_mult=trail_mult)
   97|         natural_rr = nat["rr_achieved"]
   98|         dur = nat["duration_candles"]
   99|         reached_by_k = nat["time_to_025R"] is not None and nat["time_to_025R"] <= k
  100| 
  101|         # Treatment: exit at candle K close iff the trade survived past K AND
  102|         # never reached +0.25R by K. Otherwise the natural outcome stands.
  103|         if dur > k and not reached_by_k:
  104|             exit_idx = i + k
  105|             if exit_idx < len(closes):
  106|                 ec = closes[exit_idx]
  107|                 treat = ((ec - entry) / rd if direction == "long" else (entry - ec) / rd)
  108|                 treat = round(treat, 4)
  109|             else:
  110|                 treat = natural_rr
  111|             n_cut += 1
  112|             delta = treat - natural_rr
  113|             if natural_rr > 0:
  114|                 cut_winners += 1
  115|                 forgone += -delta            # delta negative -> forgone positive
  116|             else:
  117|                 cut_losers += 1
  118|                 saved += delta               # delta positive -> saved
  119|         else:
  120|             treat = natural_rr
  121| 
  122|         control_rr.append(natural_rr)
  123|         treat_rr.append(treat)
  124|         n += 1
  125| 
  126|     net = saved - forgone
  127|     return {
  128|         "schema": "early_invalidation_ab_v1",
  129|         "generated_at": datetime.now(timezone.utc).isoformat(),
  130|         "source": str(opp_path),
  131|         "params": {"k": k, "trail_mult": trail_mult,
  132|                    "max_forward_candles": max_forward_candles,
  133|                    "rule": "exit at candle K close if not +0.25R by K and survived to K"},
  134|         "counts": {"n": n, "skipped": skipped, "n_cut": n_cut,
  135|                    "cut_losers": cut_losers, "cut_winners": cut_winners},
  136|         "headline_net_rr": {
  137|             "rr_saved_on_cut_losers": round(saved, 2),
  138|             "rr_forgone_on_cut_winners": round(forgone, 2),
  139|             "net_rr_impact": round(net, 2),
  140|         },
  141|         "control": _agg(control_rr),    # natural (rule OFF)
  142|         "treatment": _agg(treat_rr),    # rule ON
  143|     }

### scripts.analysis.early_invalidation_ab:_agg  (scripts/analysis/early_invalidation_ab.py:52-68)
   52| def _agg(rrs: list) -> dict:
   53|     n = len(rrs)
   54|     if n == 0:
   55|         return {"n": 0, "expectancy_R": 0.0, "win_rate": 0.0,
   56|                 "winner_avg_R": 0.0, "loser_avg_R": 0.0, "profit_factor": 0.0}
   57|     wins = [r for r in rrs if r > 0]
   58|     losses = [r for r in rrs if r <= 0]
   59|     gw = sum(wins)
   60|     gl = abs(sum(losses))
   61|     return {
   62|         "n": n,
   63|         "expectancy_R": round(sum(rrs) / n, 4),
   64|         "win_rate": round(len(wins) / n, 4),
   65|         "winner_avg_R": round(gw / len(wins), 4) if wins else 0.0,
   66|         "loser_avg_R": round(sum(losses) / len(losses), 4) if losses else 0.0,
   67|         "profit_factor": round(gw / gl, 4) if gl > 0 else (999.0 if gw > 0 else 0.0),
   68|     }

### scripts.analysis.early_invalidation_ab:_print_report  (scripts/analysis/early_invalidation_ab.py:146-159)
  146| def _print_report(inst: str, r: dict):
  147|     c, t, h = r["control"], r["treatment"], r["headline_net_rr"]
  148|     cc = r["counts"]
  149|     print(f"\n================ {inst}  (k={r['params']['k']}, n={cc['n']}) ================")
  150|     print("HEADLINE — Net RR impact:")
  151|     print(f"  Cut eventual LOSERS : {cc['cut_losers']:>6}   RR saved   = {h['rr_saved_on_cut_losers']:>+10.2f}R")
  152|     print(f"  Cut eventual WINNERS: {cc['cut_winners']:>6}   RR forgone = {-h['rr_forgone_on_cut_winners']:>+10.2f}R")
  153|     print(f"  NET RR IMPACT                       = {h['net_rr_impact']:>+10.2f}R   (cut {cc['n_cut']}/{cc['n']})")
  154|     print("Tier-1 / Tier-2 (control -> treatment):")
  155|     print(f"  Expectancy_R   : {c['expectancy_R']:>+7.4f} -> {t['expectancy_R']:>+7.4f}")
  156|     print(f"  Win rate       : {c['win_rate']:>7.3f} -> {t['win_rate']:>7.3f}")
  157|     print(f"  Winner avg RR  : {c['winner_avg_R']:>+7.4f} -> {t['winner_avg_R']:>+7.4f}   (Tier-2 guard)")
  158|     print(f"  Loser avg RR   : {c['loser_avg_R']:>+7.4f} -> {t['loser_avg_R']:>+7.4f}")
  159|     print(f"  Profit factor  : {c['profit_factor']:>7.3f} -> {t['profit_factor']:>7.3f}")
STUBS (callees outside this flow - signature + first docstring line only)
- replay.timing_reconstructor:load_candles  src/replay/timing_reconstructor.py:175  `def load_candles(csv_path: "str | Path") -> Tuple[List[str], List[float],`  - Load an M15 OHLCV CSV the same way the scanner does (lowercased headers,
- replay.timing_reconstructor:iter_jsonl  src/replay/timing_reconstructor.py:243  `def iter_jsonl(path: "str | Path"):`  - Yield parsed records from an opportunities.jsonl, skipping the
- replay.timing_reconstructor:simulate_with_timing  src/replay/timing_reconstructor.py:71  `def simulate_with_timing(direction: str, entry: float, sl: float, tp: float,`  - Forward-walk a single trade with a trailing stop, returning the legacy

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


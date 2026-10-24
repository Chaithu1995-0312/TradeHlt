EPIC-86 TIER D batch 70 (wave D2): 6 flows, ~1439 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0158#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0158#1/2 (tier D) - root scripts.analysis.phase1_shadow_memory_create_expire_mine:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> ctr -> hour_bucket -> parse_ts
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_memory_create_expire_mine:main  (scripts/analysis/phase1_shadow_memory_create_expire_mine.py:44-562)  [WINDOW 44-393 of a 519-line function: names defined above line 44 are out of view - list them under Need to see, do not guess]
   44| def main() -> int:
   45|     d = json.loads(SRC.read_text(encoding="utf-8"))
   46|     sc = json.loads(STRUCT.read_text(encoding="utf-8")) if STRUCT.exists() else {}
   47| 
   48|     creates = d["create_sample"]
   49|     expires = d["expire_sample"]
   50|     restores = d["all_restores"]
   51|     funnel = d["funnel"]
   52| 
   53|     IST = timezone(timedelta(hours=5, minutes=30))
   54|     now_utc = datetime.now(timezone.utc)
   55|     now_ist = now_utc.astimezone(IST)
   56| 
   57|     reason_class = Counter()
   58|     reason_prefix = Counter()
   59|     for c in creates:
   60|         r = c.get("reason") or ""
   61|         if "HTF" in r and r.startswith("HTF changed"):
   62|             reason_class["HTF_CHANGED_WHILE_DISPLACEMENT"] += 1
   63|             reason_prefix["HTF changed: <old> -> <new>"] += 1
   64|         elif "HTF" in r:
   65|             reason_class["OTHER_HTF_IN_REASON"] += 1
   66|             reason_prefix[r[:60]] += 1
   67|         else:
   68|             reason_class["NON_HTF"] += 1
   69|             reason_prefix[r[:60]] += 1
   70| 
   71|     create_dirs = ctr(c["direction"] for c in creates)
   72|     create_ttl = ctr(c["ttl_initial"] for c in creates)
   73|     create_age = ctr(c["created_idx"] - c["formed_idx"] for c in creates)
   74| 
   75|     create_by_id = {c["memory_id"]: c for c in creates}
   76|     expire_derived_creates = []
   77|     for e in expires:
   78|         mid = e["memory_id"]
   79|         if mid not in create_by_id:
   80|             expire_derived_creates.append(
   81|                 {
   82|                     "memory_id": mid,
   83|                     "created_idx": e["created_idx"],
   84|                     "formed_idx": e["formed_idx"],
   85|                     "direction": e["direction"],
   86|                     "source_htf": e["source_htf"],
   87|                     "ttl_initial": 4,
   88|                     "reason": None,
   89|                     "reason_status": "NOT_IN_CREATE_SAMPLE_RECONSTRUCTED_FROM_EXPIRE",
   90|                     "age_at_reset": e["created_idx"] - e["formed_idx"],
   91|                     "outcome": "EXPIRED_TTL",
   92|                 }
   93|             )
   94| 
   95|     restore_ids = {r["memory_id"] for r in restores}
   96|     expire_ids = {e["memory_id"] for e in expires}
   97|     for c in creates:
   98|         mid = c["memory_id"]
   99|         if mid in restore_ids:
  100|             c["outcome_joined"] = "RESTORED_TO_EXPANSION"
  101|         elif mid in expire_ids:
  102|             c["outcome_joined"] = "EXPIRED_TTL"
  103|         else:
  104|             c["outcome_joined"] = "OTHER_OR_UNKNOWN"
  105| 
  106|     expire_rows = []
  107|     for e in expires:
  108|         row = dict(e)
  109|         row["session_hour_bucket_broker_local"] = hour_bucket(e["timestamp"])
  110|         row["hour_broker_local"] = parse_ts(e["timestamp"]).hour
  111|         row["age_at_reset"] = e["created_idx"] - e["formed_idx"]
  112|         row["bars_formed_to_expire"] = e["expire_idx"] - e["formed_idx"]
  113|         row["parent_crt_status"] = "UNAVAILABLE_IN_EXPIRE_PROBE_RECORDS"
  114|         expire_rows.append(row)
  115| 
  116|     expire_dir = ctr(e["direction"] for e in expire_rows)
  117|     expire_sess = ctr(e["session_hour_bucket_broker_local"] for e in expire_rows)
  118|     expire_hour = ctr(e["hour_broker_local"] for e in expire_rows)
  119|     expire_bars = ctr(e["bars_since_created"] for e in expire_rows)
  120|     expire_ttl_was = ctr(e["ttl_was"] for e in expire_rows)
  121|     expire_pre = ctr(e["pre_state"] for e in expire_rows)
  122|     expire_age = ctr(e["age_at_reset"] for e in expire_rows)
  123|     expire_fte = ctr(e["bars_formed_to_expire"] for e in expire_rows)
  124|     expire_htf_unique = len({e["source_htf"] for e in expire_rows})
  125| 
  126|     parent_by_idx = {}
  127|     for pe in sc.get("per_event") or []:
  128|         parent_by_idx[pe.get("candle_index")] = pe.get("Parent_CRT")
  129| 
  130|     restore_rows = []
  131|     for r in restores:
  132|         row = dict(r)
  133|         row["session_hour_bucket_broker_local"] = hour_bucket(r["timestamp"])
  134|         row["hour_broker_local"] = parse_ts(r["timestamp"]).hour
  135|         row["age_at_reset"] = r["created_idx"] - r["formed_idx"]
  136|         row["parent_crt"] = parent_by_idx.get(r["collapse_idx"])
  137|         restore_rows.append(row)
  138| 
  139|     restore_dir = ctr(r["direction"] for r in restore_rows)
  140|     restore_sess = ctr(r["session_hour_bucket_broker_local"] for r in restore_rows)
  141|     restore_age = ctr(r["age_at_reset"] for r in restore_rows)
  142|     restore_bars = ctr(r["bars_since_memory_created"] for r in restore_rows)
  143|     restore_parent_track = ctr(
  144|         (r["parent_crt"] or {}).get("parent_track_state", "MISSING") for r in restore_rows
  145|     )
  146|     restore_parent_htf_state = ctr(
  147|         (r["parent_crt"] or {}).get("htf_state", "MISSING") for r in restore_rows
  148|     )
  149|     restore_parent_bias = ctr(
  150|         (r["parent_crt"] or {}).get("parent_bias", "MISSING") for r in restore_rows
  151|     )
  152| 
  153|     concentrations = [
  154|         "Expires: 45/45 bars_since_created==4 and ttl_was==1 and pre_state==RANGE (exact TTL exhaustion on countdown).",
  155|         "Expires direction SHORT-heavy (30/45=0.667) vs restores LONG-heavy (4/6 approx 0.667).",
  156|         "age_at_reset: restores concentrate at 3 (4/6); expires concentrate at 1 (20/45).",
  157|         "Restores bars_since_created in {2,4} only (3 early / 3 near-TTL); expires all at 4.",
  158|         "source_htf: 45 unique among expires; 6 unique among restores — no repeated HTF id concentration.",
  159|         "Expire session buckets (broker-local): NY_17_22 leading (16/45); not a single-bucket monopoly.",
  160|     ]
  161| 
  162|     contrast = {
  163|         "note": (
  164|             "Restores n=6 complete; expires n=45 complete. "
  165|             "create_sample persists only first 50 memory_ids; "
  166|             "15 expire memory_ids >50 lack create_sample reason strings but share sole create gate."
  167|         ),
  168|         "direction": {
  169|             "restored": restore_dir,
  170|             "expired": expire_dir,
  171|             "create_sample_all": create_dirs,
  172|         },
  173|         "age_at_reset_formed_to_created": {
  174|             "restored": {str(k): v for k, v in sorted(restore_age.items())},
  175|             "expired": {str(k): v for k, v in sorted(expire_age.items())},
  176|             "create_sample_all": {str(k): v for k, v in sorted(create_age.items())},
  177|         },
  178|         "bars_since_created_at_resolution": {
  179|             "restored_bars_since_memory_created": {
  180|                 str(k): v for k, v in sorted(restore_bars.items())
  181|             },
  182|             "expired_bars_since_created": {
  183|                 str(k): v for k, v in sorted(expire_bars.items())
  184|             },
  185|         },
  186|         "session_hour_bucket_broker_local": {
  187|             "restored_at_collapse": restore_sess,
  188|             "expired_at_expire": expire_sess,
  189|         },
  190|         "parent_crt_restores_only": {
  191|             "parent_track_state": restore_parent_track,
  192|             "htf_state": restore_parent_htf_state,
  193|             "parent_bias": restore_parent_bias,
  194|             "expires_parent_crt": "UNAVAILABLE_IN_EXPIRE_PROBE_RECORDS",
  195|         },
  196|         "obvious_concentrations_descriptive": concentrations,
  197|     }
  198| 
  199|     oc = funnel["outcome_counts"]
  200|     arith = (
  201|         oc["EXPIRED_TTL"]
  202|         + oc["CLEARED_NON_HTF_RESET"]
  203|         + oc["RESTORED_TO_EXPANSION"]
  204|         + oc["OVERWRITTEN_BY_NEW_MEMORY"]
  205|     )
  206| 
  207|     artifact = {
  208|         "artifact": "phase1_shadow_memory_create_expire_census",
  209|         "generated_at_utc": now_utc.isoformat(),
  210|         "generated_at_ist": now_ist.isoformat(),
  211|         "instrument": d["instrument"],
  212|         "csv_path": d["csv_path"],
  213|         "csv_sha256": d["csv_sha256"],
  214|         "config_version": d["config_version"],
  215|         "provenance": {
  216|             **d.get("provenance", {}),
  217|             "mined_from": [
  218|                 "results/analysis/phase1_resolver_replay/event_census/memory_subsystem.json",
  219|                 "results/analysis/phase1_resolver_replay/event_census/structure_context.json",
  220|                 "scripts/analysis/phase1_shadow_memory_subsystem_probe.py",
  221|                 "src/config_layer/crt_engine_v2.py:1892-1915 (create gate)",
  222|                 "src/config_layer/crt_engine_v2.py:2961-2977 (TTL countdown)",
  223|             ],
  224|             "full_bt_rerun": False,
  225|             "create_sample_cap_note": (
  226|                 "Prior probe persisted create_sample[:50] of 69; expire_sample and restores complete. "
  227|                 "Create-reason class for all 69 follows sole create gate (DISPLACEMENT intersect HTF-in-reason)."
  228|             ),
  229|         },
  230|         "locked_object": d["locked_object"],
  231|         "economic_claims_allowed": False,
  232|         "funnel_crosscheck": {
  233|             "n_memories_created": funnel["n_memories_created"],
  234|             "n_expire_ttl": funnel["n_expire_ttl_before_confirming_sweep"],
  235|             "n_cleared_non_htf_reset": funnel["n_cleared_non_htf_reset"],
  236|             "n_restored": funnel["n_restore_try_shadow_pending_to_expansion_ok"],
  237|             "outcome_counts": oc,
  238|             "arithmetic_check_69": arith,
  239|         },
  240|         "q1_what_creates_each_of_69": {
  241|             "code_path": {
  242|                 "file": "src/config_layer/crt_engine_v2.py",
  243|                 "lines": "1892-1915",
  244|                 "function": "StateMachine.reset_to_range (pending-memory create block)",
  245|                 "gate_all_required": [
  246|                     "state.current_state == CRTState.DISPLACEMENT",
  247|                     "state.displacement_candle is not None",
  248|                     '"HTF" in reason',
  249|                 ],
  250|                 "assignment": (
  251|                     "state.pending_displacement_ttl = "
  252|                     "self.config.pending_displacement_ttl_candles  # line 1901"
  253|                 ),
  254|                 "probe_mirror": (
  255|                     "scripts/analysis/phase1_shadow_memory_subsystem_probe.py patched_reset "
  256|                     "uses identical create_shadow predicate before counting n_created"
  257|                 ),
  258|                 "interpretation": (
  259|                     "BOTH: DISPLACEMENT state precondition AND HTF reset reason. "
  260|                     "Neither alone creates memory. There is no separate DISPLACEMENT-only create path."
  261|                 ),
  262|             },
  263|             "measured_create_reason_breakdown": {
  264|                 "create_sample_n": len(creates),
  265|                 "create_sample_cap": 50,
  266|                 "funnel_n_created": 69,
  267|                 "reason_class_counts_in_sample": dict(reason_class),
  268|                 "reason_prefix_counts_in_sample": dict(reason_prefix),
  269|                 "ttl_initial_in_sample": create_ttl,
  270|                 "direction_in_sample": create_dirs,
  271|                 "age_at_reset_in_sample": {
  272|                     str(k): v for k, v in sorted(create_age.items())
  273|                 },
  274|                 "inferred_for_all_69": {
  275|                     "HTF_CHANGED_WHILE_DISPLACEMENT": 69,
  276|                     "OTHER": 0,
  277|                     "basis": (
  278|                         "Sole create gate requires DISPLACEMENT intersect displacement_candle "
  279|                         "intersect HTF-in-reason; sample 50/50 reasons are literally "
  280|                         "'HTF changed: ... -> ...'; probe n_created increments only inside that gate."
  281|                     ),
  282|                 },
  283|             },
  284|             "create_sample_rows": creates,
  285|             "expire_derived_create_stubs_for_ids_gt_50": expire_derived_creates,
  286|         },
  287|         "q2_expire_45_distribution": {
  288|             "n": 45,
  289|             "by_direction": expire_dir,
  290|             "by_session_hour_bucket_broker_local": expire_sess,
  291|             "by_hour_broker_local": {
  292|                 str(k): v for k, v in sorted(expire_hour.items())
  293|             },
  294|             "session_label_caveat": (
  295|                 "Buckets use raw corpus timestamps (broker-server / broker_local basis). "
  296|                 "Not UTC-corrected session labels (see F-066 / broker_clock notes). Descriptive only."
  297|             ),
  298|             "parent_crt": {
  299|                 "status": "UNAVAILABLE_IN_EXPIRE_PROBE_RECORDS",
  300|                 "note": (
  301|                     "Parent_CRT recovered only for the 6 restores via structure_context.per_event; "
  302|                     "expire probe rows do not carry parent track/bias."
  303|                 ),
  304|             },
  305|             "source_htf_class": {
  306|                 "n_unique_source_htf": expire_htf_unique,
  307|                 "n_expire": 45,
  308|                 "repeated_source_htf": False,
  309|                 "note": (
  310|                     "Each expire has a distinct source_htf id; "
  311|                     "no class collapse beyond per-window id."
  312|                 ),
  313|             },
  314|             "bars_to_expire": {
  315|                 "bars_since_created": {
  316|                     str(k): v for k, v in sorted(expire_bars.items())
  317|                 },
  318|                 "ttl_was_at_clear": {
  319|                     str(k): v for k, v in sorted(expire_ttl_was.items())
  320|                 },
  321|                 "pre_state": expire_pre,
  322|                 "interpretation": (
  323|                     "All 45 expire after exactly 4 RANGE bars past created_idx "
  324|                     "(pending_displacement_ttl_candles=4; creating bar skipped in countdown)."
  325|                 ),
  326|             },
  327|             "formed_near_ttl": {
  328|                 "age_at_reset_formed_to_created": {
  329|                     str(k): v for k, v in sorted(expire_age.items())
  330|                 },
  331|                 "bars_formed_to_expire": {
  332|                     str(k): v for k, v in sorted(expire_fte.items())
  333|                 },
  334|                 "note": (
  335|                     "Formed near TTL here = displacement age at HTF-reset create. "
  336|                     "Modal age_at_reset=1 (20/45); formed->expire = age_at_reset + 4."
  337|                 ),
  338|             },
  339|             "expire_rows": expire_rows,
  340|         },
  341|         "q3_contrast_restores_vs_expires": contrast,
  342|         "restore_rows_enriched": restore_rows,
  343|         "authority_disclaimer": {
  344|             "economic_claims_allowed": False,
  345|             "note": (
  346|                 "Descriptive census only. No economic claim, no Case reopen, "
  347|                 "no object widening, no freeze mutation, no TTL flip."
  348|             ),
  349|         },
  350|     }
  351| 
  352|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  353|     OUT_NOTE.parent.mkdir(parents=True, exist_ok=True)
  354|     OUT_JSON.write_text(json.dumps(artifact, indent=2, default=str), encoding="utf-8")
  355| 
  356|     md = []
  357|     md.append("# Phase-1 shadow memory create / expire census")
  358|     md.append("")
  359|     md.append(
  360|         f"**Instrument:** {artifact['instrument']}  **Config:** {artifact['config_version']}  "
  361|         f"**CSV SHA256:** {artifact['csv_sha256'][:16]}…"
  362|     )
  363|     md.append(
  364|         f"**generated_at (UTC):** {artifact['generated_at_utc']}  "
  365|         f"(= {artifact['generated_at_ist']} IST)"
  366|     )
  367|     md.append("**economic_claims_allowed:** False")
  368|     md.append("**full_bt_rerun:** False — mined prior probe artifacts")
  369|     md.append("")
  370|     md.append("## Locked object")
  371|     md.append("")
  372|     md.append(artifact["locked_object"])
  373|     md.append("")
  374|     md.append("## Q1 — What creates each of the 69?")
  375|     md.append("")
  376|     md.append(
  377|         "**Code path:** `src/config_layer/crt_engine_v2.py:1892-1915` "
  378|         "(`reset_to_range` pending-memory create)."
  379|     )
  380|     md.append("")
  381|     md.append(
  382|         "Gate (ALL required — both DISPLACEMENT state **and** HTF reset reason):"
  383|     )
  384|     md.append("")
  385|     md.append("1. `state.current_state == CRTState.DISPLACEMENT`")
  386|     md.append("2. `state.displacement_candle is not None`")
  387|     md.append('3. `"HTF" in reason`')
  388|     md.append("")
  389|     md.append(
  390|         "Probe mirror: `phase1_shadow_memory_subsystem_probe.py` "
  391|         "`patched_reset` uses the identical predicate."
  392|     )
  393|     md.append("")
TRIVIAL (omitted, <= 4 lines): ctr, parse_ts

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


============================== PACKET D-0158#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0158#2/2 (tier D) - root scripts.analysis.phase1_shadow_memory_create_expire_mine:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> ctr -> hour_bucket -> parse_ts
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_memory_create_expire_mine:main  (scripts/analysis/phase1_shadow_memory_create_expire_mine.py:44-562)  [WINDOW 364-562 of a 519-line function: names defined above line 364 are out of view - list them under Need to see, do not guess]
   44| def main() -> int:
   45|     d = json.loads(SRC.read_text(encoding="utf-8"))
   46|     sc = json.loads(STRUCT.read_text(encoding="utf-8")) if STRUCT.exists() else {}
   47| 
   48|     creates = d["create_sample"]
   49|     expires = d["expire_sample"]
   50|     restores = d["all_restores"]
  ...
  364|         f"**generated_at (UTC):** {artifact['generated_at_utc']}  "
  365|         f"(= {artifact['generated_at_ist']} IST)"
  366|     )
  367|     md.append("**economic_claims_allowed:** False")
  368|     md.append("**full_bt_rerun:** False — mined prior probe artifacts")
  369|     md.append("")
  370|     md.append("## Locked object")
  371|     md.append("")
  372|     md.append(artifact["locked_object"])
  373|     md.append("")
  374|     md.append("## Q1 — What creates each of the 69?")
  375|     md.append("")
  376|     md.append(
  377|         "**Code path:** `src/config_layer/crt_engine_v2.py:1892-1915` "
  378|         "(`reset_to_range` pending-memory create)."
  379|     )
  380|     md.append("")
  381|     md.append(
  382|         "Gate (ALL required — both DISPLACEMENT state **and** HTF reset reason):"
  383|     )
  384|     md.append("")
  385|     md.append("1. `state.current_state == CRTState.DISPLACEMENT`")
  386|     md.append("2. `state.displacement_candle is not None`")
  387|     md.append('3. `"HTF" in reason`')
  388|     md.append("")
  389|     md.append(
  390|         "Probe mirror: `phase1_shadow_memory_subsystem_probe.py` "
  391|         "`patched_reset` uses the identical predicate."
  392|     )
  393|     md.append("")
  394|     md.append("### Create-reason table (measured)")
  395|     md.append("")
  396|     md.append("| Reason class | N (sample) | N (inferred all 69) | Basis |")
  397|     md.append("|---|---:|---:|---|")
  398|     md.append(
  399|         "| HTF_CHANGED_WHILE_DISPLACEMENT (`HTF changed: … → …` + DISPLACEMENT gate) "
  400|         "| 50 | 69 | sample 50/50 + sole create gate |"
  401|     )
  402|     md.append("| OTHER / NON_HTF / DISPLACEMENT-only | 0 | 0 | no alternate create path |")
  403|     md.append("")
  404|     md.append(f"- create_sample persisted: **{len(creates)}/69** (prior probe `[:50]` cap)")
  405|     md.append(f"- sample direction: `{create_dirs}`")
  406|     md.append(f"- sample ttl_initial: `{create_ttl}`")
  407|     md.append(
  408|         f"- sample age_at_reset (formed→created): `{dict(sorted(create_age.items()))}`"
  409|     )
  410|     md.append("")
  411|     md.append("## Q2 — Of the 45 TTL expirations")
  412|     md.append("")
  413|     md.append("| Axis | Distribution |")
  414|     md.append("|---|---|")
  415|     md.append(f"| direction | `{expire_dir}` |")
  416|     md.append(f"| session hour-bucket (broker-local) | `{expire_sess}` |")
  417|     md.append(
  418|         "| parent CRT | UNAVAILABLE in expire probe rows "
  419|         "(restores only via structure_context) |"
  420|     )
  421|     md.append(f"| source_htf | {expire_htf_unique} unique / 45 (no repeats) |")
  422|     md.append(f"| bars_since_created | `{dict(sorted(expire_bars.items()))}` |")
  423|     md.append(f"| ttl_was at clear | `{dict(sorted(expire_ttl_was.items()))}` |")
  424|     md.append(f"| pre_state | `{expire_pre}` |")
  425|     md.append(
  426|         f"| age_at_reset (formed→created) | `{dict(sorted(expire_age.items()))}` |"
  427|     )
  428|     md.append(f"| bars formed→expire | `{dict(sorted(expire_fte.items()))}` |")
  429|     md.append("")
  430|     md.append(
  431|         "**Formed near TTL:** modal age_at_reset=1 (20/45). "
  432|         "All expires are exact TTL-end clears (bars_since_created=4)."
  433|     )
  434|     md.append("")
  435|     md.append(artifact["q2_expire_45_distribution"]["session_label_caveat"])
  436|     md.append("")
  437|     md.append("## Q3 — Contrast restores (6) vs expires (45)")
  438|     md.append("")
  439|     md.append("| Feature | Restores (6) | Expires (45) |")
  440|     md.append("|---|---|---|")
  441|     md.append(f"| direction | `{restore_dir}` | `{expire_dir}` |")
  442|     md.append(
  443|         f"| age_at_reset | `{dict(sorted(restore_age.items()))}` | "
  444|         f"`{dict(sorted(expire_age.items()))}` |"
  445|     )
  446|     md.append(
  447|         f"| bars_since_created at resolution | `{dict(sorted(restore_bars.items()))}` | "
  448|         f"`{dict(sorted(expire_bars.items()))}` |"
  449|     )
  450|     md.append(f"| session bucket @ event | `{restore_sess}` | `{expire_sess}` |")
  451|     md.append(f"| parent_track_state | `{restore_parent_track}` | UNAVAILABLE |")
  452|     md.append(f"| parent htf_state | `{restore_parent_htf_state}` | UNAVAILABLE |")
  453|     md.append(f"| parent_bias | `{restore_parent_bias}` | UNAVAILABLE |")
  454|     md.append("")
  455|     md.append("### Obvious concentrations (descriptive only)")
  456|     md.append("")
  457|     for line in concentrations:
  458|         md.append(f"- {line}")
  459|     md.append("")
  460|     md.append("## Funnel cross-check")
  461|     md.append("")
  462|     md.append(
  463|         f"outcome_counts = `{oc}`  sum={arith} (expect 69)"
  464|     )
  465|     md.append("")
  466|     md.append("## Authority")
  467|     md.append("")
  468|     md.append(artifact["authority_disclaimer"]["note"])
  469|     md.append("")
  470|     OUT_MD.write_text("\n".join(md), encoding="utf-8")
  471| 
  472|     note = []
  473|     note.append("# Phase-1 SHADOW memory create / expire note")
  474|     note.append("")
  475|     note.append(
  476|         "**Status:** DESCRIPTIVE ONLY · `economic_claims_allowed=false` · "
  477|         "no Case reopen · no object widening · no freeze work · no TTL flip"
  478|     )
  479|     note.append("")
  480|     note.append(
  481|         f"**Corpus:** Phase-1 XAUUSD · csv sha256 `{artifact['csv_sha256'][:16]}…` · "
  482|         f"config `{artifact['config_version']}`"
  483|     )
  484|     note.append(
  485|         "**Artifact:** `results/analysis/phase1_resolver_replay/event_census/memory_create_expire.json`"
  486|     )
  487|     note.append(
  488|         "**Mined from:** prior `memory_subsystem.json` + `structure_context.json` "
  489|         "(no full BT re-run)"
  490|     )
  491|     note.append("")
  492|     note.append("## Locked object")
  493|     note.append("")
  494|     note.append(artifact["locked_object"])
  495|     note.append("")
  496|     note.append("## Q1 — Create reasons (69)")
  497|     note.append("")
  498|     note.append(
  499|         "Sole path: `crt_engine_v2.py:1892-1915` — **both** DISPLACEMENT "
  500|         "(with displacement_candle) **and** `\"HTF\" in reason`."
  501|     )
  502|     note.append("")
  503|     note.append("| Reason class | Sample N | All-69 inferred |")
  504|     note.append("|---|---:|---:|")
  505|     note.append("| HTF_CHANGED_WHILE_DISPLACEMENT | 50 | 69 |")
  506|     note.append("| Other | 0 | 0 |")
  507|     note.append("")
  508|     note.append(
  509|         "Prior probe capped `create_sample` at 50; funnel still reports 69 creates. "
  510|         "Reason class does not bifurcate — there is no DISPLACEMENT-only create channel."
  511|     )
  512|     note.append("")
  513|     note.append("## Q2 — Expire concentration (45)")
  514|     note.append("")
  515|     note.append("- **Direction:** SHORT 30 / LONG 15")
  516|     note.append(
  517|         "- **Session (broker-local hour buckets):** NY_17_22=16, ASIA_0_8=11, "
  518|         "LONDON_8_13=10, OVERLAP_13_17=5, OFFHOURS_22_24=3"
  519|     )
  520|     note.append(
  521|         "- **Parent CRT:** not on expire rows; **source_htf:** 45 unique"
  522|     )
  523|     note.append(
  524|         "- **Bars-to-expire:** 45/45 at bars_since_created=4 (ttl_was=1, pre_state=RANGE)"
  525|     )
  526|     note.append("- **Formed near TTL:** age_at_reset modal=1 (20/45)")
  527|     note.append("")
  528|     note.append("## Q3 — Restores vs expires")
  529|     note.append("")
  530|     note.append(
  531|         "- Restores LONG-heavy (4/6) vs expires SHORT-heavy (30/45)"
  532|     )
  533|     note.append(
  534|         "- Restores age_at_reset modal=3 (4/6) vs expires modal=1 (20/45)"
  535|     )
  536|     note.append(
  537|         "- Restores resolve at bars_since_created ∈ {2,4}; expires always 4"
  538|     )
  539|     note.append(
  540|         "- Parent CRT (restores only): track/htf_state from structure_context — "
  541|         "see JSON for per-row"
  542|     )
  543|     note.append("")
  544|     note.append("## Non-claims")
  545|     note.append("")
  546|     note.append("- No economic performance claim.")
  547|     note.append("- No recommendation to change TTL.")
  548|     note.append(
  549|         "- Session buckets are descriptive broker-local hour bins, "
  550|         "not corrected UTC session labels."
  551|     )
  552|     note.append("")
  553|     OUT_NOTE.write_text("\n".join(note), encoding="utf-8")
  554| 
  555|     print("Wrote", OUT_JSON)
  556|     print("Wrote", OUT_MD)
  557|     print("Wrote", OUT_NOTE)
  558|     print("funnel_sum", arith)
  559|     print("expire_dir", expire_dir)
  560|     print("reason_class", dict(reason_class))
  561|     print("restore_parent_track", restore_parent_track)
  562|     return 0
TRIVIAL (omitted, <= 4 lines): ctr, parse_ts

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


============================== PACKET D-0166 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0166 (tier D) - root scripts.analysis.pit_swing_gateon_ab:_BaseWrappedPipeline.run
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _BaseWrappedPipeline.run -> _BaseWrappedPipeline._intervene -> CausalStructurePipeline._intervene [i] -> StrongInterventionPipeline._intervene [i] -> _ledger_diff [i] -> _trade_keys -> _to_md [i]
- Called from: scripts.analysis.pit_swing_gateon_ab:main, scripts.analysis.pit_swing_gateon_ab:run_instrument

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.pit_swing_gateon_ab:_BaseWrappedPipeline.run  (scripts/analysis/pit_swing_gateon_ab.py:76-81)
   76|     def run(self):  # type: ignore[override]
   77|         df, vectors = super().run()
   78|         df = self._intervene(df)
   79|         self.df = df
   80|         vectors = self.build_feature_vector()
   81|         return df, vectors

### scripts.analysis.pit_swing_gateon_ab:CausalStructurePipeline._intervene  (scripts/analysis/pit_swing_gateon_ab.py:92-97)
   92|     def _intervene(self, df: pd.DataFrame) -> pd.DataFrame:
   93|         causal = rederive_causal_structure_chain(df)
   94|         out = df.copy()
   95|         for col, series in causal.items():
   96|             out[col] = series
   97|         return out

### scripts.analysis.pit_swing_gateon_ab:StrongInterventionPipeline._intervene  (scripts/analysis/pit_swing_gateon_ab.py:105-110)
  105|     def _intervene(self, df: pd.DataFrame) -> pd.DataFrame:
  106|         out = df.copy()
  107|         for col in CONTAMINATED_10:
  108|             if col in out.columns:
  109|                 out[col] = 0
  110|         return out

### scripts.analysis.pit_swing_gateon_ab:_ledger_diff  (scripts/analysis/pit_swing_gateon_ab.py:348-362)
  348| def _ledger_diff(a: list[dict], b: list[dict]) -> dict:
  349|     ka, kb = set(_trade_keys(a)), set(_trade_keys(b))
  350|     added, removed = kb - ka, ka - kb
  351|     overlap, union = ka & kb, ka | kb
  352|     return {
  353|         "n_a": len(ka),
  354|         "n_b": len(kb),
  355|         "added": len(added),
  356|         "removed": len(removed),
  357|         "overlap": len(overlap),
  358|         "overlap_pct": round(100.0 * len(overlap) / len(union), 2) if union else 100.0,
  359|         "identical": len(added) == 0 and len(removed) == 0 and len(ka) == len(kb),
  360|         "added_keys_sample": sorted(added)[:10],
  361|         "removed_keys_sample": sorted(removed)[:10],
  362|     }

### scripts.analysis.pit_swing_gateon_ab:_trade_keys  (scripts/analysis/pit_swing_gateon_ab.py:339-345)
  339| def _trade_keys(ledger: list[dict]) -> list[str]:
  340|     keys = []
  341|     for r in ledger:
  342|         opened = r.get("opened_at") or r.get("entry_time") or r.get("timestamp") or ""
  343|         direction = r.get("direction") or r.get("side") or ""
  344|         keys.append(f"{opened}|{direction}")
  345|     return keys

### scripts.analysis.pit_swing_gateon_ab:_to_md  (scripts/analysis/pit_swing_gateon_ab.py:643-691)
  643| def _to_md(rep: dict) -> str:
  644|     lines = [
  645|         "# PIT Phase A — Gate-ON Ledger A/B",
  646|         "",
  647|         f"_Generated {rep['generated_at']} · ACTIVE_VERSION={rep['active_version']} · read-only._",
  648|         "",
  649|         f"## Staged expansion: `{rep.get('staged_expansion', {}).get('decision')}`",
  650|         f"- expanded: {rep.get('staged_expansion', {}).get('expanded')}",
  651|         "",
  652|     ]
  653|     for sym, r in rep.get("instruments", {}).items():
  654|         lines.append(f"## {sym} — status={r.get('status')}")
  655|         if r.get("stop"):
  656|             lines.append(f"- **STOP:** {r.get('stop_reason')}")
  657|         iso = r.get("intervention_isolation") or {}
  658|         lines.append(f"- isolation: **{'PASS' if iso.get('pass') else 'FAIL'}** (bars={iso.get('bars')})")
  659|         pc1 = r.get("pc1") or {}
  660|         lines.append(f"- PC-1: **{'PASS' if pc1.get('pass') else 'FAIL/n/a'}**")
  661|         pc2 = r.get("pc2")
  662|         if pc2:
  663|             lines.append(
  664|                 f"- PC-2 sensitivity: **{pc2.get('pass_as_sensitivity')}** — {pc2.get('note', '')}"
  665|             )
  666|         gab = r.get("gateon_ab") or {}
  667|         if gab:
  668|             d = gab.get("ledger_diff") or {}
  669|             mc, ma = gab.get("centered") or {}, gab.get("causal") or {}
  670|             lines.append(
  671|                 f"- gate-ON A/B: trades {mc.get('approved_trades')}→{ma.get('approved_trades')} "
  672|                 f"identical={gab.get('identical')} overlap={d.get('overlap_pct')}% "
  673|                 f"+{d.get('added')}/-{d.get('removed')}"
  674|             )
  675|         goff = r.get("gateoff_f029_replay")
  676|         if goff:
  677|             lines.append(
  678|                 f"- gate-OFF F-029 replay: identical={goff.get('f029_byte_identical')} "
  679|                 f"truth_conflict={goff.get('truth_conflict')}"
  680|             )
  681|         lines.append("")
  682|     lines += [
  683|         "## Scope",
  684|         "",
  685|         "- Intervention = TOTAL causal structure-graph swap (10-feature dependency closure).",
  686|         "- No feature-level attribution claimed.",
  687|         "- FINAL_LEDGER_EXPOSURE lives here only (not inferred from ZoneGate score deltas).",
  688|         "- F-029 gate-OFF claim refined-not-reversed unless truth_conflict flagged.",
  689|         "",
  690|     ]
  691|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:FeaturePipeline.build_feature_vector  src/features/feature_pipeline.py:1519  `def build_feature_vector(self) -> np.ndarray:`  - Build the (N, len(CANONICAL_FEATURES)) feature matrix from the enriched DataFrame
- scripts.analysis.pit_swing_blast_radius:rederive_causal_structure_chain  scripts/analysis/pit_swing_blast_radius.py:77  `def rederive_causal_structure_chain(df: pd.DataFrame) -> dict[str, pd.Series]:`  - Re-derive the production structure graph from causal swing identities.
TRIVIAL (omitted, <= 4 lines): _BaseWrappedPipeline._intervene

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


============================== PACKET D-0168 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0168 (tier D) - root scripts.analysis.process_characterizer:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _git_commit -> _print_summary
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.process_characterizer:main  (scripts/analysis/process_characterizer.py:68-115)
   68| def main(argv=None) -> int:
   69|     ap = argparse.ArgumentParser(description=__doc__)
   70|     ap.add_argument("--instrument", required=True)
   71|     ap.add_argument("--csv", type=Path, default=None,
   72|                     help="defaults to data/<INSTRUMENT>_M15.csv")
   73|     ap.add_argument("--atr-period", type=int, default=14)
   74|     ap.add_argument("--max-lag", type=int, default=50)
   75|     ap.add_argument("--vr-q", default="2,4,8,16",
   76|                     help="comma-separated variance-ratio horizons")
   77|     ap.add_argument("--output", type=Path, default=None)
   78|     args = ap.parse_args(argv)
   79| 
   80|     csv_path = args.csv or (_ROOT / "data" / f"{args.instrument}_M15.csv")
   81|     if not csv_path.exists():
   82|         safe_print(f"ERROR: csv not found: {csv_path}", file=sys.stderr)
   83|         return 2
   84|     vr_qs = [int(x) for x in str(args.vr_q).split(",") if x.strip()]
   85| 
   86|     candles = list(CandleLoader(str(csv_path), instrument=args.instrument).stream())
   87|     manifest = characterize(
   88|         candles,
   89|         instrument=args.instrument,
   90|         atr_period=args.atr_period,
   91|         max_lag=args.max_lag,
   92|         vr_qs=vr_qs,
   93|     )
   94| 
   95|     out = args.output or (_ROOT / "results" / "analysis"
   96|                           / f"process_manifest_{args.instrument}.json")
   97|     out.parent.mkdir(parents=True, exist_ok=True)
   98|     # Deterministic body — sort_keys so two runs are byte-identical.
   99|     out.write_text(json.dumps(manifest.to_dict(), indent=2, sort_keys=True),
  100|                    encoding="utf-8")
  101|     # Wall-clock provenance kept OUT of the deterministic manifest (research pattern).
  102|     run_out = out.with_name(out.stem + "_run_manifest.json")
  103|     run_out.write_text(json.dumps({
  104|         "instrument": args.instrument,
  105|         "csv": str(csv_path),
  106|         "generated_at": datetime.now(timezone.utc).isoformat(),
  107|         "git_commit": _git_commit(),
  108|         "atr_period": args.atr_period,
  109|         "max_lag": args.max_lag,
  110|         "vr_q": vr_qs,
  111|     }, indent=2, sort_keys=True), encoding="utf-8")
  112| 
  113|     _print_summary(manifest)
  114|     safe_print(f"OUTPUT:process_manifest:{out.resolve()}")
  115|     return 0

### scripts.analysis.process_characterizer:_git_commit  (scripts/analysis/process_characterizer.py:38-46)
   38| def _git_commit() -> str:
   39|     try:
   40|         out = subprocess.run(
   41|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT),
   42|             capture_output=True, text=True, timeout=5,
   43|         )
   44|         return out.stdout.strip() or "unknown"
   45|     except Exception:
   46|         return "unknown"

### scripts.analysis.process_characterizer:_print_summary  (scripts/analysis/process_characterizer.py:49-65)
   49| def _print_summary(m) -> None:
   50|     safe_print(f"==== PROCESS CHARACTERIZATION — {m.instrument} "
   51|                f"(N_candles={m.n_candles}, N_returns={m.n_returns}) ====")
   52|     safe_print("  -- Hurst (R/S): 0.5=random walk, >0.5=persistent, <0.5=mean-reverting")
   53|     safe_print(f"     returns      H = {m.hurst_returns}")
   54|     safe_print(f"     |returns|    H = {m.hurst_abs_returns}")
   55|     safe_print(f"     ATR          H = {m.hurst_atr}")
   56|     safe_print("  -- ACF decay (lag1..5): returns vs |returns| vs ATR")
   57|     safe_print(f"     returns   : {m.acf_returns[:5]}")
   58|     safe_print(f"     |returns| : {m.acf_abs_returns[:5]}")
   59|     safe_print(f"     ATR       : {m.acf_atr[:5]}")
   60|     safe_print(f"  -- Variance ratio (returns), q->VR (1.0=random walk): {m.variance_ratio_returns}")
   61|     safe_print(f"  -- Vol terciles (ATR): low<={m.vol_cut_low}  high<={m.vol_cut_high}")
   62|     safe_print(f"  -- Markov states {m.state_labels}  mean_exit_entropy={m.mean_exit_entropy} (1.0=coin-flip)")
   63|     for lab, row in zip(m.state_labels, m.transition_matrix):
   64|         safe_print(f"     {lab} -> {[f'{p:.3f}' for p in row]}  (H={m.row_entropy[lab]})")
   65|     safe_print(f"  -- THESIS FLAGS: {m.thesis_flags}")
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.process_characterization:characterize  src/research/process_characterization.py:238  `def characterize(`  - Run measurements A/B/C over an ordered candle sequence and assemble a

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


============================== PACKET D-0169 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0169 (tier D) - root scripts.analysis.process_diagnostics:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _git_commit -> _print_summary -> _sig
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.process_diagnostics:main  (scripts/analysis/process_diagnostics.py:76-126)
   76| def main(argv=None) -> int:
   77|     ap = argparse.ArgumentParser(description=__doc__)
   78|     ap.add_argument("--instrument", required=True)
   79|     ap.add_argument("--csv", type=Path, default=None,
   80|                     help="defaults to data/<INSTRUMENT>_M15.csv")
   81|     ap.add_argument("--atr-period", type=int, default=14)
   82|     ap.add_argument("--ljung-lags", default="10,20",
   83|                     help="comma-separated Ljung-Box lag counts")
   84|     ap.add_argument("--arch-q", type=int, default=12)
   85|     ap.add_argument("--mi-bins", type=int, default=20)
   86|     ap.add_argument("--mi-surrogates", type=int, default=200)
   87|     ap.add_argument("--output", type=Path, default=None)
   88|     args = ap.parse_args(argv)
   89| 
   90|     csv_path = args.csv or (_ROOT / "data" / f"{args.instrument}_M15.csv")
   91|     if not csv_path.exists():
   92|         safe_print(f"ERROR: csv not found: {csv_path}", file=sys.stderr)
   93|         return 2
   94|     lags = [int(x) for x in str(args.ljung_lags).split(",") if x.strip()]
   95| 
   96|     candles = list(CandleLoader(str(csv_path), instrument=args.instrument).stream())
   97|     diag = run_diagnostics(
   98|         candles,
   99|         instrument=args.instrument,
  100|         atr_period=args.atr_period,
  101|         ljung_box_lags=lags,
  102|         arch_q=args.arch_q,
  103|         mi_bins=args.mi_bins,
  104|         mi_surrogates=args.mi_surrogates,
  105|     )
  106| 
  107|     out = args.output or (_ROOT / "results" / "analysis"
  108|                           / f"process_diagnostics_{args.instrument}.json")
  109|     out.parent.mkdir(parents=True, exist_ok=True)
  110|     out.write_text(json.dumps(diag.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
  111|     run_out = out.with_name(out.stem + "_run_manifest.json")
  112|     run_out.write_text(json.dumps({
  113|         "instrument": args.instrument,
  114|         "csv": str(csv_path),
  115|         "generated_at": datetime.now(timezone.utc).isoformat(),
  116|         "git_commit": _git_commit(),
  117|         "atr_period": args.atr_period,
  118|         "ljung_lags": lags,
  119|         "arch_q": args.arch_q,
  120|         "mi_bins": args.mi_bins,
  121|         "mi_surrogates": args.mi_surrogates,
  122|     }, indent=2, sort_keys=True), encoding="utf-8")
  123| 
  124|     _print_summary(diag)
  125|     safe_print(f"OUTPUT:process_diagnostics:{out.resolve()}")
  126|     return 0

### scripts.analysis.process_diagnostics:_git_commit  (scripts/analysis/process_diagnostics.py:38-46)
   38| def _git_commit() -> str:
   39|     try:
   40|         out = subprocess.run(
   41|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT),
   42|             capture_output=True, text=True, timeout=5,
   43|         )
   44|         return out.stdout.strip() or "unknown"
   45|     except Exception:
   46|         return "unknown"

### scripts.analysis.process_diagnostics:_print_summary  (scripts/analysis/process_diagnostics.py:53-73)
   53| def _print_summary(d) -> None:
   54|     safe_print(f"==== PROCESS DIAGNOSTICS — {d.instrument} "
   55|                f"(N_candles={d.n_candles}, N_returns={d.n_returns}) ====")
   56|     safe_print("  -- Ljung-Box Q (REJECT = autocorrelation present):")
   57|     for series, byh in d.ljung_box.items():
   58|         for h, row in byh.items():
   59|             safe_print(f"     {series:<16} h={h:<3} Q={row['Q']}  "
   60|                        f"5%={_sig(row['reject_at_5pct'])} 1%={_sig(row['reject_at_1pct'])}")
   61|     a = d.arch_lm
   62|     safe_print(f"  -- ARCH-LM (REJECT = vol clustering): LM={a['LM']} df={a['df']} "
   63|                f"R2={a['r2']}  5%={_sig(a['reject_at_5pct'])} 1%={_sig(a['reject_at_1pct'])}")
   64|     safe_print("  -- Mutual information (nats; significant = above shuffled surrogate):")
   65|     for pair, m in d.mutual_information.items():
   66|         safe_print(f"     {pair:<24} MI={m['mi_nats']}  surr_mean={m['surrogate_mean']}  "
   67|                    f"p={m['p_value']}  {'SIGNIF' if m['significant'] else 'ns'}")
   68|     safe_print("  -- Direction-only conditional entropy H(sign r_t+1 | sign r_t), "
   69|                "within vol band (1.0=coin-flip):")
   70|     for b, h in d.direction_entropy_per_band.items():
   71|         safe_print(f"     band {b}: H={h}  (n={d.direction_entropy_counts[b]})")
   72|     safe_print(f"     GLOBAL: H={d.direction_entropy_global}")
   73|     safe_print(f"  -- THESIS FLAGS: {d.thesis_flags}")
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.process_diagnostics:run_diagnostics  src/research/process_diagnostics.py:254  `def run_diagnostics(`  - Run the four diagnostics over an ordered candle sequence.
TRIVIAL (omitted, <= 4 lines): _sig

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


============================== PACKET D-0171 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0171 (tier D) - root scripts.analysis.purge_delay_scan:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_ohlcv -> _infer_bar_minutes -> scan -> _true_range -> _main_second_low -> _build_setups -> _session
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.purge_delay_scan:main  (scripts/analysis/purge_delay_scan.py:548-647)
  548| def main(argv: list[str] | None = None) -> int:
  549|     ap = argparse.ArgumentParser(description="20-day purge + delayed-entry detector (read-only).")
  550|     ap.add_argument("--file", required=True, help="Path to an OHLCV CSV or XLSX file.")
  551|     ap.add_argument("--lookback-days", type=int, default=20, help="Range lookback in days (default 20).")
  552|     ap.add_argument("--delay-hours", type=float, default=2.0, help="Entry delay after purge, in hours (default 2).")
  553|     ap.add_argument("--delay-bars", type=int, default=None, help="Override the delay in bars (else derived from --delay-hours).")
  554|     ap.add_argument("--min-penetration-atr", type=float, default=0.0, help="Suppress micro-breaks < k*ATR (default 0 = off).")
  555|     ap.add_argument("--atr-window", type=int, default=14, help="ATR window (default 14).")
  556|     ap.add_argument("--atr-pctile-window", type=int, default=2000, help="Trailing window for the volatility-regime rank (default 2000).")
  557|     ap.add_argument("--mode", choices=("reversion", "continuation"), default="reversion",
  558|                     help="reversion (default): HIGHER->SELL, LOWER->BUY. continuation: HIGHER->BUY, LOWER->SELL.")
  559|     ap.add_argument("--horizons", default="1,2,4,24", help="Forward-return horizons in hours, comma-separated (default 1,2,4,24).")
  560|     ap.add_argument("--out", default=None, help="Annotated CSV output path (default: <input>_purge_scan.csv).")
  561|     ap.add_argument("--second-low", action="store_true",
  562|                     help="Second-low purge analysis: uses LL20_2nd level for LOWER events only, "
  563|                          "extracts exactly 8 post-purge bars, computes MFE/MAE/displacement. "
  564|                          "Produces separate output files without overwriting absolute-level artifacts.")
  565|     args = ap.parse_args(argv)
  566| 
  567|     path = Path(args.file)
  568|     if not path.exists():
  569|         raise SystemExit(f"File not found: {path}")
  570| 
  571|     df = _load_ohlcv(path)
  572|     bar_minutes = _infer_bar_minutes(df.index)
  573|     if args.delay_bars is not None:
  574|         delay_bars = args.delay_bars
  575|     else:
  576|         delay_bars = int(round(args.delay_hours * 60.0 / bar_minutes))
  577| 
  578|     df = scan(
  579|         df,
  580|         lookback_days=args.lookback_days,
  581|         delay_bars=delay_bars,
  582|         min_penetration_atr=args.min_penetration_atr,
  583|         atr_window=args.atr_window,
  584|         mode=args.mode,
  585|         atr_pctile_window=args.atr_pctile_window,
  586|     )
  587| 
  588|     if args.second_low:
  589|         return _main_second_low(df, path, delay_bars, bar_minutes, args)
  590| 
  591|     setups = _build_setups(df, delay_bars, mode=args.mode)
  592|     horizons = _parse_horizons(args.horizons, bar_minutes)
  593|     if not setups.empty:
  594|         setups = add_forward_returns(df, setups, horizons)
  595| 
  596|     out_path = Path(args.out) if args.out else path.with_name(f"{path.stem}_purge_scan.csv")
  597|     df.to_csv(out_path)
  598| 
  599|     # ---- Report (ASCII only, Windows-console safe) ----
  600|     n_higher = int(df["higher_event"].sum())
  601|     n_lower = int(df["lower_event"].sum())
  602|     print(f"File            : {path}")
  603|     print(f"Rows            : {len(df):,}  ({df.index[0]} -> {df.index[-1]})")
  604|     print(f"Bar interval    : {bar_minutes:.0f} min")
  605|     print(f"Mode            : {args.mode}"
  606|           + ("  (HIGHER->SELL, LOWER->BUY)" if args.mode == "reversion" else "  (HIGHER->BUY, LOWER->SELL)"))
  607|     print(f"Lookback        : {args.lookback_days} days")
  608|     print(f"Entry delay     : {args.delay_hours}h -> {delay_bars} bars"
  609|           + (f"  (min penetration {args.min_penetration_atr} ATR)" if args.min_penetration_atr > 0 else ""))
  610|     print(f"Purge events    : {n_higher} higher (SELL), {n_lower} lower (BUY), {n_higher + n_lower} total")
  611|     print(f"Annotated CSV   : {out_path}")
  612|     print()
  613| 
  614|     if setups.empty:
  615|         print("No purge events detected (need at least lookback_days+1 days of history).")
  616|         return 0
  617| 
  618|     # Per-signal output (drop the internal positional index).
  619|     setups_out = setups.drop(columns=["entry_pos"])
  620|     setups_path = path.with_name(f"{path.stem}_setups_{args.mode}.csv")
  621|     setups_out.to_csv(setups_path, index=False)
  622| 
  623|     # ---- Forward-return summary (direction-adjusted % vs all-bars baseline) ----
  624|     summary = forward_return_summary(df, setups, horizons)
  625|     print("Forward returns (direction-adjusted %, mark-to-market from entry; NO SL/TP, NO cost):")
  626|     print(f"  horizons: " + ", ".join(f"{lbl}={bars}b" for lbl, _h, bars in horizons))
  627|     with pd.option_context("display.width", 200, "display.max_rows", 60):
  628|         print(summary.to_string(index=False))
  629|     print("  edge% = signal mean - direction-matched baseline (what price did anyway). "
  630|           "Descriptive only, not a significance test.")
  631|     print(f"  Per-signal CSV : {setups_path}")
  632|     print()
  633| 
  634|     # ---- Setup sample (most recent) — focused columns; full detail lives in the CSV ----
  635|     ret_cols = [f"ret_{lbl}" for lbl, _h, _b in horizons]
  636|     show = setups_out[["purge_time", "session", "signal", "pen_atr", "atr_pctile",
  637|                        "entry_price"] + ret_cols].copy()
  638|     show["pen_atr"] = show["pen_atr"].map(lambda v: "" if pd.isna(v) else f"{v:.2f}")
  639|     show["atr_pctile"] = show["atr_pctile"].map(lambda v: "" if pd.isna(v) else f"{v:.2f}")
  640|     show["entry_price"] = show["entry_price"].map(lambda v: "" if pd.isna(v) else f"{v:.5f}")
  641|     for c in ret_cols:
  642|         show[c] = show[c].map(lambda v: "" if pd.isna(v) else f"{v:+.2f}")
  643|     with pd.option_context("display.max_rows", 20, "display.width", 220):
  644|         print(show.tail(20).to_string(index=False))
  645|     if len(setups) > 20:
  646|         print(f"\n... {len(setups)} setups total (full detail in {setups_path}).")
  647|     return 0

### scripts.analysis.purge_delay_scan:_load_ohlcv  (scripts/analysis/purge_delay_scan.py:38-70)
   38| def _load_ohlcv(path: Path) -> pd.DataFrame:
   39|     """Load a CSV/XLSX OHLCV file into a time-indexed, sorted DataFrame."""
   40|     if path.suffix.lower() in (".xlsx", ".xlsm", ".xls"):
   41|         df = pd.read_excel(path)
   42|     else:
   43|         df = pd.read_csv(path)
   44| 
   45|     df.columns = [str(c).strip().lower() for c in df.columns]
   46| 
   47|     ts_col = next((c for c in _TS_ALIASES if c in df.columns), None)
   48|     if ts_col is None:
   49|         raise SystemExit(
   50|             f"No timestamp column found in {path.name}. "
   51|             f"Looked for {_TS_ALIASES}; got {list(df.columns)}"
   52|         )
   53| 
   54|     # Column aliases -> canonical names.
   55|     rename = {"o": "open", "h": "high", "l": "low", "c": "close",
   56|               "vol": "volume", "tickvol": "volume", "tick volume": "volume"}
   57|     df = df.rename(columns=rename)
   58| 
   59|     missing = [c for c in ("open", "high", "low", "close") if c not in df.columns]
   60|     if missing:
   61|         raise SystemExit(f"Missing OHLC columns {missing} in {path.name}; got {list(df.columns)}")
   62|     if "volume" not in df.columns:
   63|         df["volume"] = 0.0
   64| 
   65|     df[ts_col] = pd.to_datetime(df[ts_col])
   66|     df = df.set_index(ts_col).sort_index()
   67|     df = df[CANONICAL].astype(float)
   68|     if df.index.has_duplicates:
   69|         df = df[~df.index.duplicated(keep="first")]
   70|     return df

### scripts.analysis.purge_delay_scan:_infer_bar_minutes  (scripts/analysis/purge_delay_scan.py:73-78)
   73| def _infer_bar_minutes(index: pd.DatetimeIndex) -> float:
   74|     """Median spacing between consecutive bars, in minutes."""
   75|     deltas = index.to_series().diff().dropna()
   76|     if deltas.empty:
   77|         raise SystemExit("Need at least 2 rows to infer the bar interval.")
   78|     return float(deltas.median().total_seconds() / 60.0)

### scripts.analysis.purge_delay_scan:scan  (scripts/analysis/purge_delay_scan.py:92-180)
   92| def scan(
   93|     df: pd.DataFrame,
   94|     *,
   95|     lookback_days: int,
   96|     delay_bars: int,
   97|     min_penetration_atr: float,
   98|     atr_window: int,
   99|     mode: str = "reversion",
  100|     atr_pctile_window: int = 2000,
  101| ) -> pd.DataFrame:
  102|     """Annotate the intraday frame with 20-day levels, purge flags, and delayed entries."""
  103|     # --- Prior N-day high/low from COMPLETED daily bars (no lookahead via shift(1)) ---
  104|     daily = df.resample("1D").agg(High=("high", "max"), Low=("low", "min")).dropna(how="all")
  105|     daily["HH20"] = daily["High"].rolling(lookback_days).max().shift(1)
  106|     daily["LL20"] = daily["Low"].rolling(lookback_days).min().shift(1)
  107| 
  108|     # Second-lowest low over the same prior-20d window (for second-low purge detection).
  109|     # Using np.partition(..., 1)[1] = second smallest = O(n) instead of O(n log n) sort.
  110|     daily["LL20_2nd"] = daily["Low"].rolling(lookback_days).apply(
  111|         lambda x: np.partition(x.dropna().to_numpy(), 1)[1] if len(x.dropna()) >= 2 else np.nan
  112|     ).shift(1)
  113| 
  114|     # Broadcast each day's prior-20d level onto that day's intraday bars.
  115|     day_key = df.index.normalize()
  116|     df["HH20"] = daily["HH20"].reindex(day_key).to_numpy()
  117|     df["LL20"] = daily["LL20"].reindex(day_key).to_numpy()
  118|     df["LL20_2nd"] = daily["LL20_2nd"].reindex(day_key).to_numpy()
  119| 
  120|     # --- ATR (computed unconditionally: powers the guard AND the R-normalization/slicing) ---
  121|     atr = _true_range(df).rolling(atr_window).mean()
  122|     df["atr"] = atr
  123|     # Trailing volatility-regime rank (causal: right-most value's rank in its trailing window).
  124|     df["atr_pctile"] = atr.rolling(atr_pctile_window, min_periods=min(200, atr_pctile_window)).rank(pct=True)
  125|     pad = (min_penetration_atr * atr).to_numpy() if min_penetration_atr > 0.0 else np.zeros(len(df))
  126| 
  127|     high = df["high"].to_numpy()
  128|     low = df["low"].to_numpy()
  129|     hh20 = df["HH20"].to_numpy()
  130|     ll20 = df["LL20"].to_numpy()
  131|     ll20_2nd = df["LL20_2nd"].to_numpy()
  132| 
  133|     # Raw per-bar breach (wick pierces the prior 20-day extreme). NaN levels -> False.
  134|     df["higher_purge"] = high > (hh20 + pad)
  135|     df["lower_purge"] = low < (ll20 - pad)
  136| 
  137|     # --- Debounce = stateful latch: once purged, stay armed until a FULL BAR trades back
  138|     #     inside the 20-day range; only then can that side fire again (per user #4).
  139|     #     Measured: resetting on a full bar inside (high<=HH20) is the least trend-spammy
  140|     #     rule -- a close-based reset re-arms every wick-out/close-in purge bar (~2x events). ---
  141|     n = len(df)
  142|     higher_event = np.zeros(n, dtype=bool)
  143|     lower_event = np.zeros(n, dtype=bool)
  144|     armed_h = False
  145|     armed_l = False
  146|     for i in range(n):
  147|         hi_level = hh20[i] + pad[i]
  148|         lo_level = ll20[i] - pad[i]
  149|         # higher side
  150|         if high[i] > hi_level and not armed_h:
  151|             higher_event[i] = True
  152|             armed_h = True
  153|         if armed_h and high[i] <= hh20[i]:   # whole bar back inside -> re-arm
  154|             armed_h = False
  155|         # lower side
  156|         if low[i] < lo_level and not armed_l:
  157|             lower_event[i] = True
  158|             armed_l = True
  159|         if armed_l and low[i] >= ll20[i]:
  160|             armed_l = False
  161|     df["higher_event"] = higher_event
  162|     df["lower_event"] = lower_event
  163| 
  164|     # Second-low lower purge detection (parallel latch using LL20_2nd).
  165|     lower_event_2nd = np.zeros(n, dtype=bool)
  166|     armed_l_2nd = False
  167|     for i in range(n):
  168|         if low[i] < ll20_2nd[i] and not armed_l_2nd:
  169|             lower_event_2nd[i] = True
  170|             armed_l_2nd = True
  171|         if armed_l_2nd and low[i] >= ll20_2nd[i]:
  172|             armed_l_2nd = False
  173|     df["lower_event_2nd"] = lower_event_2nd
  174| 
  175|     # --- Delayed entry. reversion: LOWER->BUY, HIGHER->SELL. continuation: the reverse. ---
  176|     buy_event, sell_event = ("lower_event", "higher_event") if mode == "reversion" \
  177|         else ("higher_event", "lower_event")
  178|     df["entry_buy"] = df[buy_event].shift(delay_bars, fill_value=False)
  179|     df["entry_sell"] = df[sell_event].shift(delay_bars, fill_value=False)
  180|     return df

### scripts.analysis.purge_delay_scan:_true_range  (scripts/analysis/purge_delay_scan.py:81-89)
   81| def _true_range(df: pd.DataFrame) -> pd.Series:
   82|     prev_close = df["close"].shift(1)
   83|     tr = pd.concat(
   84|         [df["high"] - df["low"],
   85|          (df["high"] - prev_close).abs(),
   86|          (df["low"] - prev_close).abs()],
   87|         axis=1,
   88|     ).max(axis=1)
   89|     return tr

### scripts.analysis.purge_delay_scan:_main_second_low  (scripts/analysis/purge_delay_scan.py:459-545)
  459| def _main_second_low(df: pd.DataFrame, path: Path, delay_bars: int,
  460|                      bar_minutes: float, args) -> int:
  461|     """Second-low purge analysis: builds setups, extracts 8-bar post-window, prints report.
  462| 
  463|     Produces separate output files to avoid overwriting absolute-level artifacts.
  464|     """
  465|     setups = _build_setups(df, delay_bars, mode=args.mode, second_low=True)
  466| 
  467|     # Write annotated df and setups.
  468|     out_path = path.with_name(f"{path.stem}_second_low_scan.csv")
  469|     df.to_csv(out_path)
  470|     print(f"File            : {path}")
  471|     print(f"Rows            : {len(df):,}  ({df.index[0]} -> {df.index[-1]})")
  472|     print(f"Bar interval    : {bar_minutes:.0f} min")
  473|     print(f"Mode            : second-low (LL20_2nd, LOWER only)")
  474|     print(f"Lookback        : {args.lookback_days} days")
  475|     n_2nd = int(df["lower_event_2nd"].sum())
  476|     print(f"Second-low events : {n_2nd}  (detected using 2nd-lowest low of prior {args.lookback_days}d)")
  477|     print(f"Annotated CSV   : {out_path}")
  478|     print()
  479| 
  480|     if setups.empty:
  481|         print("No second-low purge events detected.")
  482|         return 0
  483| 
  484|     # Post-purge metrics.
  485|     metrics = post_purge_analysis(df, setups, bar_minutes)
  486| 
  487|     # Write outputs.
  488|     setups_path = path.with_name(f"{path.stem}_second_low_events.csv")
  489|     setups.drop(columns=["entry_pos"]).to_csv(setups_path, index=False)
  490|     metrics_path = path.with_name(f"{path.stem}_second_low_metrics.csv")
  491|     metrics.to_csv(metrics_path, index=False)
  492| 
  493|     valid = metrics[metrics["window_valid"]]
  494|     n_valid = len(valid)
  495|     n_invalid = len(metrics) - n_valid
  496| 
  497|     # ---- Console report ----
  498|     print("Second-Low Purge Events — Post-Purge 2h Window Metrics")
  499|     print("=" * 72)
  500|     print(f"Total events           : {len(metrics)}")
  501|     print(f"Valid windows (8 bars) : {n_valid}")
  502|     print(f"Incomplete windows     : {n_invalid}")
  503|     if n_invalid > 0:
  504|         print(f"  Incomplete details   :")
  505|         for _, r in metrics[~metrics["window_valid"]].iterrows():
  506|             print(f"    {r['purge_time']}: {r['window_msg']}")
  507|     print()
  508| 
  509|     if n_valid == 0:
  510|         print("No valid post-windows to report.")
  511|         return 0
  512| 
  513|     # Summary stats on valid windows.
  514|     pd.set_option("display.float_format", lambda x: f"{x:.4f}")
  515|     print("Metric summary (valid windows only):")
  516|     print(f"  purge_depth_price  — mean={valid['purge_depth_price'].mean():.4f}  "
  517|           f"median={valid['purge_depth_price'].median():.4f}")
  518|     print(f"  purge_depth_atr    — mean={valid['purge_depth_atr'].mean():.4f}  "
  519|           f"median={valid['purge_depth_atr'].median():.4f}")
  520|     print(f"  MFE                — mean={valid['mfe'].mean():.4f}  "
  521|           f"median={valid['mfe'].median():.4f}")
  522|     print(f"  MAE                — mean={valid['mae'].mean():.4f}  "
  523|           f"median={valid['mae'].median():.4f}")
  524|     print(f"  close_displacement — mean={valid['close_displacement'].mean():.4f}  "
  525|           f"median={valid['close_displacement'].median():.4f}")
  526|     win_rate = (valid["close_displacement"] > 0).mean() * 100.0
  527|     print(f"  Win rate (close>purge_low) : {win_rate:.1f}%")
  528|     print(f"  Avg time-to-high   : {valid['time_to_high_min'].mean():.1f} min")
  529|     print(f"  Avg time-to-low    : {valid['time_to_low_min'].mean():.1f} min")
  530|     print()
  531|     print(f"Per-event metrics CSV  : {metrics_path}")
  532|     print(f"Setups CSV             : {setups_path}")
  533|     print()
  534| 
  535|     # Show recent events table.
  536|     show_cols = ["purge_time", "purge_depth_price", "purge_depth_atr",
  537|                  "mfe", "mae", "close_displacement", "time_to_high_min", "time_to_low_min"]
  538|     show = valid[show_cols].tail(20).copy()
  539|     for c in ["purge_depth_price", "purge_depth_atr", "mfe", "mae", "close_displacement"]:
  540|         show[c] = show[c].map(lambda v: f"{v:.4f}" if pd.notna(v) else "")
  541|     with pd.option_context("display.max_rows", 20, "display.width", 260):
  542|         print(show.to_string(index=False))
  543|     if len(valid) > 20:
  544|         print(f"\n... {len(valid)} valid events total.")
  545|     return 0

### scripts.analysis.purge_delay_scan:_build_setups  (scripts/analysis/purge_delay_scan.py:196-261)
  196| def _build_setups(df: pd.DataFrame, delay_bars: int, mode: str = "reversion",
  197|                   second_low: bool = False) -> pd.DataFrame:
  198|     """One row per purge event with its (positional) delayed entry + conditioning features.
  199| 
  200|     When *second_low=True*, uses the LL20_2nd level and lower_event_2nd detection
  201|     (only LOWER events), and adds purge_depth_price / purge_depth_atr columns.
  202|     """
  203|     ts = df.index
  204|     n = len(df)
  205|     open_ = df["open"].to_numpy()
  206|     high = df["high"].to_numpy()
  207|     low = df["low"].to_numpy()
  208|     hh20 = df["HH20"].to_numpy()
  209|     ll20 = df["LL20"].to_numpy()
  210|     ll20_2nd = df["LL20_2nd"].to_numpy() if "LL20_2nd" in df.columns else ll20
  211|     atr = df["atr"].to_numpy()
  212|     atr_pctile = df["atr_pctile"].to_numpy()
  213| 
  214|     rows = []
  215|     if second_low:
  216|         event_positions = [(p, "LOWER") for p in np.flatnonzero(df["lower_event_2nd"].to_numpy())]
  217|     else:
  218|         event_positions = (
  219|             [(p, "HIGHER") for p in np.flatnonzero(df["higher_event"].to_numpy())]
  220|             + [(p, "LOWER") for p in np.flatnonzero(df["lower_event"].to_numpy())]
  221|         )
  222| 
  223|     for pos, kind in event_positions:
  224|         e = pos + delay_bars
  225|         level = (hh20[pos] if kind == "HIGHER"
  226|                  else (ll20_2nd[pos] if second_low else ll20[pos]))
  227|         purge_px = high[pos] if kind == "HIGHER" else low[pos]
  228|         atr_p = atr[pos]
  229|         pen_atr = (abs(purge_px - level) / atr_p) if atr_p and atr_p == atr_p else np.nan
  230|         entry_px = open_[e] if e < n else np.nan
  231|         atr_e = atr[e] if e < n else np.nan
  232|         atr_frac_entry = (atr_e / entry_px) if (e < n and entry_px and entry_px == entry_px
  233|                                                 and atr_e == atr_e) else np.nan
  234| 
  235|         row = {
  236|             "purge_time": ts[pos],
  237|             "purge_type": kind,
  238|             "purge_price": purge_px,
  239|             "level": level,
  240|             "signal": (("SELL" if kind == "HIGHER" else "BUY") if mode == "reversion"
  241|                        else ("BUY" if kind == "HIGHER" else "SELL")),
  242|             "session": _session(ts[pos].hour),
  243|             "pen_atr": pen_atr,                               # purge magnitude beyond level, ATR units
  244|             "atr_pctile": atr_pctile[pos],                    # trailing volatility-regime rank
  245|             "atr_frac_entry": atr_frac_entry,                 # R denominator = ATR_at_entry / entry_px
  246|             "entry_pos": e,                                   # positional index (internal)
  247|             "entry_time": ts[e] if e < n else pd.NaT,
  248|             "entry_price": entry_px,
  249|         }
  250|         if second_low and kind == "LOWER":
  251|             purge_depth_price = level - purge_px              # second_low_20d - purge_low (positive)
  252|             purge_depth_atr = (purge_depth_price / atr_p
  253|                                if atr_p and atr_p == atr_p else np.nan)
  254|             row["purge_depth_price"] = purge_depth_price
  255|             row["purge_depth_atr"] = purge_depth_atr
  256|         rows.append(row)
  257| 
  258|     setups = pd.DataFrame(rows)
  259|     if not setups.empty:
  260|         setups = setups.sort_values("purge_time").reset_index(drop=True)
  261|     return setups

### scripts.analysis.purge_delay_scan:_session  (scripts/analysis/purge_delay_scan.py:183-193)
  183| def _session(hour: int) -> str:
  184|     """Approximate UTC session block (documented; crypto is 24/7 but the clock still conditions)."""
  185|     if 0 <= hour < 7:
  186|         return "Asia"
  187|     if 7 <= hour < 12:
  188|         return "London"
  189|     if 12 <= hour < 16:
  190|         return "Overlap"
  191|     if 16 <= hour < 21:
  192|         return "NY"
  193|     return "Late"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.purge_delay_scan:_parse_horizons  scripts/analysis/purge_delay_scan.py:372  `def _parse_horizons(spec: str, bar_minutes: float) -> list[tuple[str, float, int]]:`  - '1,2,4,24' (hours) -> [(label, hours, bars), ...] with bars inferred from timeframe.
- scripts.analysis.purge_delay_scan:add_forward_returns  scripts/analysis/purge_delay_scan.py:386  `def add_forward_returns(df: pd.DataFrame, setups: pd.DataFrame,`  - Direction-adjusted % return from the ENTRY bar to each horizon (mark-to-market).
- scripts.analysis.purge_delay_scan:forward_return_summary  scripts/analysis/purge_delay_scan.py:424  `def forward_return_summary(df: pd.DataFrame, setups: pd.DataFrame,`  - Per (direction, horizon): signal stats + direction-matched all-bars baseline + edge.
- scripts.analysis.purge_delay_scan:post_purge_analysis  scripts/analysis/purge_delay_scan.py:264  `def post_purge_analysis(df: pd.DataFrame, setups: pd.DataFrame,`  - Extract exact 8-bar post-window for each second-low purge event and compute metrics.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.rank[2]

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


============================== PACKET D-0174 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0174 (tier D) - root scripts.analysis.python_source_static_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> canonical_python_files -> test_python_files -> build_test_reference_index -> module_name -> imported_module_names -> rel -> analyze_file
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.python_source_static_census:main  (scripts/analysis/python_source_static_census.py:385-477)
  385| def main() -> None:
  386|     source_files = canonical_python_files()
  387|     tests = test_python_files()
  388| 
  389|     test_reference_index = build_test_reference_index(source_files, tests)
  390| 
  391|     records = [
  392|         analyze_file(path, test_reference_index)
  393|         for path in source_files
  394|     ]
  395| 
  396|     with OUTPUT_JSONL.open("w", encoding="utf-8") as handle:
  397|         for record in records:
  398|             handle.write(json.dumps(record, sort_keys=True) + "\n")
  399| 
  400|     csv_fields = [
  401|         "path",
  402|         "loc_approx",
  403|         "class_count",
  404|         "function_count",
  405|         "async_function_count",
  406|         "import_count",
  407|         "internal_import_count",
  408|         "entry_point_markers",
  409|         "config_reads",
  410|         "file_io_hits",
  411|         "subprocess_usage",
  412|         "network_usage",
  413|         "top_level_execution",
  414|         "test_reference_count",
  415|         "parse_status",
  416|         "syntax_error",
  417|     ]
  418| 
  419|     with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
  420|         writer = csv.DictWriter(handle, fieldnames=csv_fields)
  421|         writer.writeheader()
  422| 
  423|         for record in records:
  424|             row = {
  425|                 field: record.get(field)
  426|                 for field in csv_fields
  427|             }
  428| 
  429|             row["entry_point_markers"] = json.dumps(
  430|                 row["entry_point_markers"]
  431|             )
  432| 
  433|             writer.writerow(row)
  434| 
  435|     summary = {
  436|         "schema": "python_source_static_census.v1",
  437|         "source_roots": [rel(root) for root in SOURCE_ROOTS],
  438|         "source_file_count": len(source_files),
  439|         "test_file_count": len(tests),
  440|         "parse_ok": sum(r["parse_status"] == "OK" for r in records),
  441|         "parse_errors": sum(r["parse_status"] != "OK" for r in records),
  442|         "files_with_test_references": sum(
  443|             r["test_reference_count"] > 0
  444|             for r in records
  445|         ),
  446|         "files_with_entry_point_markers": sum(
  447|             bool(r["entry_point_markers"])
  448|             for r in records
  449|         ),
  450|         "files_with_top_level_execution": sum(
  451|             r["top_level_execution"] is True
  452|             for r in records
  453|         ),
  454|         "files_with_config_reads": sum(
  455|             r["config_reads"] > 0
  456|             for r in records
  457|         ),
  458|         "files_with_file_io": sum(
  459|             r["file_io_hits"] > 0
  460|             for r in records
  461|         ),
  462|         "files_with_subprocess_usage": sum(
  463|             r["subprocess_usage"] > 0
  464|             for r in records
  465|         ),
  466|         "files_with_network_usage": sum(
  467|             r["network_usage"] > 0
  468|             for r in records
  469|         ),
  470|     }
  471| 
  472|     SUMMARY_JSON.write_text(
  473|         json.dumps(summary, indent=2, sort_keys=True),
  474|         encoding="utf-8",
  475|     )
  476| 
  477|     print(json.dumps(summary, indent=2, sort_keys=True))

### scripts.analysis.python_source_static_census:canonical_python_files  (scripts/analysis/python_source_static_census.py:73-85)
   73| def canonical_python_files() -> list[Path]:
   74|     files = []
   75| 
   76|     for source_root in SOURCE_ROOTS:
   77|         if not source_root.exists():
   78|             continue
   79| 
   80|         for path in source_root.rglob("*.py"):
   81|             if any(part in EXCLUDED_PARTS for part in path.parts):
   82|                 continue
   83|             files.append(path.resolve())
   84| 
   85|     return sorted(set(files))

### scripts.analysis.python_source_static_census:test_python_files  (scripts/analysis/python_source_static_census.py:88-100)
   88| def test_python_files() -> list[Path]:
   89|     files = []
   90| 
   91|     for test_root in TEST_ROOTS:
   92|         if not test_root.exists():
   93|             continue
   94| 
   95|         for path in test_root.rglob("*.py"):
   96|             if any(part in EXCLUDED_PARTS for part in path.parts):
   97|                 continue
   98|             files.append(path.resolve())
   99| 
  100|     return sorted(set(files))

### scripts.analysis.python_source_static_census:build_test_reference_index  (scripts/analysis/python_source_static_census.py:251-294)
  251| def build_test_reference_index(
  252|     source_files: list[Path],
  253|     tests: list[Path],
  254| ) -> dict[str, list[str]]:
  255| 
  256|     references: dict[str, set[str]] = defaultdict(set)
  257| 
  258|     source_by_stem: dict[str, list[Path]] = defaultdict(list)
  259|     source_by_module: dict[str, Path] = {}
  260| 
  261|     for source in source_files:
  262|         source_by_stem[source.stem].append(source)
  263|         source_by_module[module_name(source)] = source
  264| 
  265|     for test in tests:
  266|         try:
  267|             text = test.read_text(encoding="utf-8", errors="replace")
  268|             tree = ast.parse(text, filename=str(test))
  269|         except SyntaxError:
  270|             continue
  271| 
  272|         imports = imported_module_names(tree)
  273| 
  274|         for imported in imports:
  275|             normalized = imported.lstrip(".")
  276| 
  277|             for source_module, source_path in source_by_module.items():
  278|                 if (
  279|                     normalized == source_module
  280|                     or normalized.endswith("." + source_module)
  281|                     or source_module.endswith("." + normalized)
  282|                 ):
  283|                     references[rel(source_path)].add(rel(test))
  284| 
  285|         tokens = set(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", text))
  286| 
  287|         for token in tokens:
  288|             for source_path in source_by_stem.get(token, []):
  289|                 references[rel(source_path)].add(rel(test))
  290| 
  291|     return {
  292|         source: sorted(test_paths)
  293|         for source, test_paths in references.items()
  294|     }

### scripts.analysis.python_source_static_census:imported_module_names  (scripts/analysis/python_source_static_census.py:137-150)
  137| def imported_module_names(tree: ast.AST) -> list[str]:
  138|     imports = set()
  139| 
  140|     for node in ast.walk(tree):
  141|         if isinstance(node, ast.Import):
  142|             for alias in node.names:
  143|                 imports.add(alias.name)
  144| 
  145|         elif isinstance(node, ast.ImportFrom):
  146|             prefix = "." * node.level
  147|             module = node.module or ""
  148|             imports.add(prefix + module)
  149| 
  150|     return sorted(imports)

### scripts.analysis.python_source_static_census:analyze_file  (scripts/analysis/python_source_static_census.py:297-382)
  297| def analyze_file(
  298|     path: Path,
  299|     test_reference_index: dict[str, list[str]],
  300| ) -> dict:
  301| 
  302|     relative_path = rel(path)
  303| 
  304|     try:
  305|         text = path.read_text(encoding="utf-8", errors="replace")
  306|         tree = ast.parse(text, filename=str(path))
  307|         parse_status = "OK"
  308|         syntax_error = None
  309| 
  310|     except SyntaxError as exc:
  311|         text = path.read_text(encoding="utf-8", errors="replace")
  312|         tree = None
  313|         parse_status = "SYNTAX_ERROR"
  314|         syntax_error = f"{exc.msg} line={exc.lineno}"
  315| 
  316|     if tree is None:
  317|         return {
  318|             "path": relative_path,
  319|             "loc_approx": code_loc(text),
  320|             "classes": None,
  321|             "functions": None,
  322|             "async_functions": None,
  323|             "imports": [],
  324|             "internal_imports": [],
  325|             "entry_point_markers": [],
  326|             "config_reads": count_pattern_hits(text, CONFIG_PATTERNS),
  327|             "file_io_hits": count_pattern_hits(text, FILE_IO_PATTERNS),
  328|             "subprocess_usage": count_pattern_hits(text, SUBPROCESS_PATTERNS),
  329|             "network_usage": count_pattern_hits(text, NETWORK_PATTERNS),
  330|             "top_level_execution": None,
  331|             "test_references": test_reference_index.get(relative_path, []),
  332|             "test_reference_count": len(test_reference_index.get(relative_path, [])),
  333|             "parse_status": parse_status,
  334|             "syntax_error": syntax_error,
  335|         }
  336| 
  337|     classes = [
  338|         node.name
  339|         for node in ast.walk(tree)
  340|         if isinstance(node, ast.ClassDef)
  341|     ]
  342| 
  343|     functions = [
  344|         node.name
  345|         for node in ast.walk(tree)
  346|         if isinstance(node, ast.FunctionDef)
  347|     ]
  348| 
  349|     async_functions = [
  350|         node.name
  351|         for node in ast.walk(tree)
  352|         if isinstance(node, ast.AsyncFunctionDef)
  353|     ]
  354| 
  355|     imports = imported_module_names(tree)
  356| 
  357|     test_references = test_reference_index.get(relative_path, [])
  358| 
  359|     return {
  360|         "path": relative_path,
  361|         "loc_approx": code_loc(text),
  362|         "classes": sorted(classes),
  363|         "class_count": len(classes),
  364|         "functions": sorted(functions),
  365|         "function_count": len(functions),
  366|         "async_functions": sorted(async_functions),
  367|         "async_function_count": len(async_functions),
  368|         "imports": imports,
  369|         "import_count": len(imports),
  370|         "internal_imports": internal_import_names(imports),
  371|         "internal_import_count": len(internal_import_names(imports)),
  372|         "entry_point_markers": entry_point_markers(tree),
  373|         "config_reads": count_pattern_hits(text, CONFIG_PATTERNS),
  374|         "file_io_hits": count_pattern_hits(text, FILE_IO_PATTERNS),
  375|         "subprocess_usage": count_pattern_hits(text, SUBPROCESS_PATTERNS),
  376|         "network_usage": count_pattern_hits(text, NETWORK_PATTERNS),
  377|         "top_level_execution": top_level_execution(tree),
  378|         "test_references": test_references,
  379|         "test_reference_count": len(test_references),
  380|         "parse_status": parse_status,
  381|         "syntax_error": syntax_error,
  382|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.python_source_static_census:code_loc  scripts/analysis/python_source_static_census.py:107  `def code_loc(text: str) -> int:`  - Approximate source LOC:
- scripts.analysis.python_source_static_census:count_pattern_hits  scripts/analysis/python_source_static_census.py:247  `def count_pattern_hits(text: str, patterns: tuple[re.Pattern, ...]) -> int:`
- scripts.analysis.python_source_static_census:internal_import_names  scripts/analysis/python_source_static_census.py:153  `def internal_import_names(imports: list[str]) -> list[str]:`
- scripts.analysis.python_source_static_census:entry_point_markers  scripts/analysis/python_source_static_census.py:232  `def entry_point_markers(tree: ast.Module) -> list[str]:`
- scripts.analysis.python_source_static_census:top_level_execution  scripts/analysis/python_source_static_census.py:180  `def top_level_execution(tree: ast.Module) -> bool:`  - Detect executable module-level statements.
TRIVIAL (omitted, <= 4 lines): module_name, rel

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


EPIC-86 TIER D batch 48 (wave D1): 2 flows, ~1263 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0477#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0477#1/2 (tier D) - root scripts.research.jse002_engine_state_path_geometry:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> find_largest_events -> y_joint_state -> load_engine_state_series -> asof_join -> effect_sizes_continuous -> bucket_lifts -> multiclass_predictability
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.jse002_engine_state_path_geometry:main  (scripts/research/jse002_engine_state_path_geometry.py:291-704)  [WINDOW 291-640 of a 414-line function: names defined above line 291 are out of view - list them under Need to see, do not guess]
  291| def main() -> int:
  292|     ap = argparse.ArgumentParser()
  293|     ap.add_argument("--repo", type=Path, default=Path(r"D:\Tradelatest"))
  294|     ap.add_argument("--anatomy", type=Path, default=None)
  295|     ap.add_argument("--events", type=Path, default=None)
  296|     ap.add_argument("--l003h-bnb", type=Path, default=None)
  297|     ap.add_argument("--min-n-state", type=int, default=500)
  298|     ap.add_argument("--holdout-frac", type=float, default=0.30)
  299|     ap.add_argument("--run-id", type=str, default=None)
  300|     args = ap.parse_args()
  301| 
  302|     repo = args.repo
  303|     anatomy_path = args.anatomy or (
  304|         repo / "results/research/bnbusdt_trade_anatomy/trade_dataset_BNBUSDT.csv"
  305|     )
  306|     events_path = args.events or find_largest_events(repo / "results")
  307|     l003h_path = args.l003h_bnb or (
  308|         repo
  309|         / "results/research/l003h_trail_exit_transitions"
  310|         / "l003h_trail_exit_transitions_20260907_192115_BNBUSDT_events.csv"
  311|     )
  312| 
  313|     now = datetime.now(timezone.utc)
  314|     run_id = args.run_id or f"jse002_engine_state_path_geometry_{now.strftime('%Y%m%d_%H%M%S')}"
  315|     version = "JSE-002.v1"
  316| 
  317|     usecols = [
  318|         "timestamp",
  319|         "direction",
  320|         "entry",
  321|         "art_outcome",
  322|         "outcome",
  323|         "bars_to_peak_within_trade",
  324|         "mfe_r",
  325|         "time_to_bottom_path",
  326|         "mae_r",
  327|     ]
  328|     anatomy = pd.read_csv(anatomy_path, usecols=usecols)
  329|     anatomy["timestamp"] = pd.to_datetime(anatomy["timestamp"])
  330|     anatomy["Y_joint"] = [
  331|         y_joint_state(a, o) for a, o in zip(anatomy["art_outcome"], anatomy["outcome"])
  332|     ]
  333|     anatomy["peak_bucket"] = anatomy["bars_to_peak_within_trade"].map(peak_bucket)
  334|     anatomy["mfe_bucket"] = anatomy["mfe_r"].map(mfe_bucket)
  335|     anatomy["t_mae_dist_bucket"] = anatomy["time_to_bottom_path"].map(t_mae_dist_bucket)
  336|     anatomy["t_mae_short_bucket"] = anatomy["time_to_bottom_path"].map(t_mae_short_bucket)
  337| 
  338|     # Optional L-003H exit-ordering join (BNB events; same n as anatomy)
  339|     exit_join_note = None
  340|     if l003h_path.exists():
  341|         h = pd.read_csv(
  342|             l003h_path,
  343|             usecols=[
  344|                 "timestamp",
  345|                 "direction",
  346|                 "entry",
  347|                 "scanner_exit_before_oracle_tp",
  348|             ],
  349|         )
  350|         h["timestamp"] = pd.to_datetime(h["timestamp"])
  351|         # Alias L-003M noun
  352|         h["scanner_exit_precedes_oracle_tp"] = h["scanner_exit_before_oracle_tp"].astype(bool)
  353|         before = len(anatomy)
  354|         anatomy = anatomy.merge(
  355|             h[["timestamp", "direction", "entry", "scanner_exit_precedes_oracle_tp"]],
  356|             on=["timestamp", "direction", "entry"],
  357|             how="left",
  358|             validate="one_to_one",
  359|         )
  360|         n_ok = int(anatomy["scanner_exit_precedes_oracle_tp"].notna().sum())
  361|         exit_join_note = {
  362|             "source": str(l003h_path),
  363|             "column_source": "scanner_exit_before_oracle_tp",
  364|             "noun_alias": "scanner_exit_precedes_oracle_tp",
  365|             "n_matched": n_ok,
  366|             "n_anatomy": before,
  367|             "matched_fraction": float(n_ok / before) if before else 0.0,
  368|         }
  369|     else:
  370|         exit_join_note = {"skipped": True, "reason": f"missing {l003h_path}"}
  371| 
  372|     series, event_counts = load_engine_state_series(events_path)
  373|     joined = asof_join(anatomy, series)
  374| 
  375|     n_total = len(joined)
  376|     n_joined = int(joined["engine_state"].notna().sum())
  377|     coverage = float(n_joined / n_total) if n_total else 0.0
  378| 
  379|     sub = joined[joined["engine_state"].notna()].copy()
  380|     sub = sub.sort_values("timestamp").reset_index(drop=True)
  381|     n_sub = len(sub)
  382|     cut = int(math.floor(n_sub * (1.0 - args.holdout_frac)))
  383|     train_idx = np.arange(0, cut)
  384|     test_idx = np.arange(cut, n_sub)
  385| 
  386|     # Continuous effect sizes
  387|     cont = {
  388|         "bars_to_peak_within_trade": effect_sizes_continuous(
  389|             sub, "bars_to_peak_within_trade", args.min_n_state
  390|         ),
  391|         "mfe_r": effect_sizes_continuous(sub, "mfe_r", args.min_n_state),
  392|         "time_to_bottom_path": effect_sizes_continuous(
  393|             sub, "time_to_bottom_path", args.min_n_state
  394|         ),
  395|     }
  396| 
  397|     # Bucket lifts
  398|     peak_order = ["<=2", "3-5", "6-10", ">10"]
  399|     mfe_order = ["<2", "2-4", "4-6", "6+"]
  400|     tmae_dist_order = ["<=5", "6-20", "21-40", "41-70", ">70"]
  401|     tmae_short_order = ["<=2", "3-5", "6-10", ">10"]
  402| 
  403|     lifts = {
  404|         "peak_bucket_L003D": bucket_lifts(sub, "peak_bucket", args.min_n_state),
  405|         "mfe_bucket_L003D": bucket_lifts(sub, "mfe_bucket", args.min_n_state),
  406|         "t_mae_dist_bucket_L003E": bucket_lifts(sub, "t_mae_dist_bucket", args.min_n_state),
  407|         "t_mae_short_bucket_L003E": bucket_lifts(sub, "t_mae_short_bucket", args.min_n_state),
  408|     }
  409| 
  410|     # Predictability
  411|     pred_peak = multiclass_predictability(
  412|         sub["engine_state"], sub["peak_bucket"], train_idx, test_idx, peak_order
  413|     )
  414|     pred_mfe = multiclass_predictability(
  415|         sub["engine_state"], sub["mfe_bucket"], train_idx, test_idx, mfe_order
  416|     )
  417|     pred_tmae = multiclass_predictability(
  418|         sub["engine_state"], sub["t_mae_dist_bucket"], train_idx, test_idx, tmae_dist_order
  419|     )
  420| 
  421|     # Binary extremes (often more sensitive than full multiclass)
  422|     y_peak_long = (sub["peak_bucket"] == ">10").astype(int).to_numpy()
  423|     # null peaks -> 0; but also mask missing peak as nan handling: treat missing as 0 for binary? better drop
  424|     peak_ok = sub["peak_bucket"].notna().to_numpy()
  425|     tr_p = train_idx[peak_ok[train_idx]]
  426|     te_p = test_idx[peak_ok[test_idx]]
  427|     pred_peak_gt10 = binary_auc_from_state(sub["engine_state"], y_peak_long, tr_p, te_p)
  428| 
  429|     y_mfe_ge6 = (sub["mfe_bucket"] == "6+").astype(int).to_numpy()
  430|     mfe_ok = sub["mfe_bucket"].notna().to_numpy()
  431|     tr_m = train_idx[mfe_ok[train_idx]]
  432|     te_m = test_idx[mfe_ok[test_idx]]
  433|     pred_mfe_6p = binary_auc_from_state(sub["engine_state"], y_mfe_ge6, tr_m, te_m)
  434| 
  435|     y_early_mae = (sub["t_mae_dist_bucket"] == "<=5").astype(int).to_numpy()
  436|     t_ok = sub["t_mae_dist_bucket"].notna().to_numpy()
  437|     tr_t = train_idx[t_ok[train_idx]]
  438|     te_t = test_idx[t_ok[test_idx]]
  439|     pred_early_mae = binary_auc_from_state(sub["engine_state"], y_early_mae, tr_t, te_t)
  440| 
  441|     # Optional exit-ordering predictability
  442|     pred_exit = None
  443|     if "scanner_exit_precedes_oracle_tp" in sub.columns and sub[
  444|         "scanner_exit_precedes_oracle_tp"
  445|     ].notna().any():
  446|         y_ex = sub["scanner_exit_precedes_oracle_tp"].fillna(False).astype(int).to_numpy()
  447|         pred_exit = binary_auc_from_state(sub["engine_state"], y_ex, train_idx, test_idx)
  448|         # lifts
  449|         exit_lifts = []
  450|         base_ex = float(sub["scanner_exit_precedes_oracle_tp"].mean())
  451|         for eng, g in sub.groupby("engine_state"):
  452|             n = int(len(g))
  453|             if n < args.min_n_state:
  454|                 continue
  455|             rate = float(g["scanner_exit_precedes_oracle_tp"].mean())
  456|             exit_lifts.append(
  457|                 {
  458|                     "engine_state": str(eng),
  459|                     "n": n,
  460|                     "rate": rate,
  461|                     "base": base_ex,
  462|                     "lift": (rate / base_ex) if base_ex else None,
  463|                     "delta": rate - base_ex,
  464|                 }
  465|             )
  466|         exit_lifts.sort(key=lambda r: -r["n"])
  467|     else:
  468|         exit_lifts = None
  469| 
  470|     # Replay JSE-001 baseline on same join: STATE_SL_TP AUC
  471|     y_sl_tp = (sub["Y_joint"] == "STATE_SL_TP").astype(int).to_numpy()
  472|     jse001_replay = binary_auc_from_state(sub["engine_state"], y_sl_tp, train_idx, test_idx)
  473| 
  474|     jse001_auc_ref = 0.500400830066991
  475|     path_macro_aucs = [
  476|         pred_peak.get("macro_auc_test_ovr"),
  477|         pred_mfe.get("macro_auc_test_ovr"),
  478|         pred_tmae.get("macro_auc_test_ovr"),
  479|     ]
  480|     path_macro_aucs_f = [a for a in path_macro_aucs if a is not None]
  481|     best_path_macro = max(path_macro_aucs_f) if path_macro_aucs_f else None
  482|     binary_aucs = [
  483|         pred_peak_gt10.get("auc_test"),
  484|         pred_mfe_6p.get("auc_test"),
  485|         pred_early_mae.get("auc_test"),
  486|     ]
  487|     if pred_exit and pred_exit.get("auc_test") is not None:
  488|         binary_aucs.append(pred_exit.get("auc_test"))
  489|     binary_aucs_f = [a for a in binary_aucs if a is not None]
  490|     best_binary = max(binary_aucs_f) if binary_aucs_f else None
  491| 
  492|     # Falsification logic for path geometry
  493|     # If path-geometry AUCs also ≈0.5, engine_state_asof weak for both
  494|     def near_chance(a, lo=0.48, hi=0.55):
  495|         return a is not None and lo <= a <= hi
  496| 
  497|     all_path_near_chance = all(near_chance(a) for a in path_macro_aucs_f) and all(
  498|         near_chance(a) for a in binary_aucs_f
  499|     )
  500|     better_than_yjoint = (
  501|         best_path_macro is not None
  502|         and best_path_macro > (jse001_replay.get("auc_test") or jse001_auc_ref) + 0.02
  503|     ) or (
  504|         best_binary is not None
  505|         and best_binary > (jse001_replay.get("auc_test") or jse001_auc_ref) + 0.02
  506|     )
  507| 
  508|     if all_path_near_chance:
  509|         lean = "FALSIFY_PATH_AND_YJOINT"
  510|         lean_reason = (
  511|             "Path-geometry AUCs also ≈0.5 on this join => engine_state_asof is weak for both "
  512|             "direct Y_joint membership and path geometry descriptors (BNB-only; this join surface)."
  513|         )
  514|     elif better_than_yjoint and (
  515|         (best_path_macro and best_path_macro > 0.55)
  516|         or (best_binary and best_binary > 0.55)
  517|     ):
  518|         lean = "SUPPORT_LEAN_PATH_OVER_YJOINT"
  519|         lean_reason = (
  520|             "engine_state_asof separates some path-geometry targets better than chance and better "
  521|             "than STATE_SL_TP membership on the same join (not a CRT claim; not causal)."
  522|         )
  523|     elif better_than_yjoint:
  524|         lean = "WEAK_PATH_BETTER_THAN_YJOINT"
  525|         lean_reason = (
  526|             "Path-geometry predictability slightly exceeds Y_joint null but remains weak overall "
  527|             "(AUC not clearly >0.55)."
  528|         )
  529|     else:
  530|         lean = "WEAK_MIXED"
  531|         lean_reason = (
  532|             f"best_path_macro={best_path_macro}, best_binary={best_binary}, "
  533|             f"jse001_replay_auc={jse001_replay.get('auc_test')}"
  534|         )
  535| 
  536|     out_dir = repo / "results/research/jse002_engine_state_path_geometry_bnbusdt"
  537|     out_dir.mkdir(parents=True, exist_ok=True)
  538| 
  539|     artifact = {
  540|         "finding_id": "JSE-002",
  541|         "version": version,
  542|         "run_id": run_id,
  543|         "generated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
  544|         "git_commit_sha": "d7c25f6e55616261b8b229b000875abd3bd315eb",
  545|         "branch": "feature/trace-parquet-duckdb-query",
  546|         "episode": "JOINT_STATE_EXPLAINABILITY",
  547|         "scope": "BNB-only (honest scope)",
  548|         "title": "Does engine_state_asof predict path geometry? (context = engine_state_asof, NOT CRT)",
  549|         "question": "Does engine_state_asof (same join as JSE-001) predict / associate with path geometry descriptors?",
  550|         "hypothesis_framing_not_claim": (
  551|             "engine_state_asof / richer CRT later → ? → path geometry descriptors → Y_joint"
  552|         ),
  553|         "ontology": {
  554|             "context_measurement_object": "engine_state_asof",
  555|             "CRT_Context_equivalent_to_engine_state_asof": False,
  556|             "note": "CRT Context ≠ engine_state_asof unless declared equivalent (it is not).",
  557|             "never_say": ["CRT falsified", "CRT does not explain Y_joint", "CRT/engine context falsified"],
  558|         },
  559|         "measurement_process": {
  560|             "name": "engine_state_asof",
  561|             "definition": (
  562|                 "As-of last known engine state_to at or before anatomy entry timestamp, "
  563|                 "from piecewise-constant series built from STATE_TRANSITION (+ RESET->RANGE) "
  564|                 "in ONE runtime BNBUSDT_events.jsonl population (GT-3). Same construction as JSE-001."
  565|             ),
  566|             "not_claimed": [
  567|                 "full CRT ontology",
  568|                 "HTF parent context",
  569|                 "parent_crt without evidence",
  570|                 "manipulation/liquidity/range/transition history",
  571|             ],
  572|         },
  573|         "targets": {
  574|             "bars_to_peak_within_trade": "continuous + L-003D peak buckets (<=2, 3-5, 6-10, >10)",
  575|             "mfe_r": "continuous + L-003D mfe buckets (<2, 2-4, 4-6, 6+)",
  576|             "time_to_bottom_path": "T_MAE continuous + L-003E dist/short buckets",
  577|             "scanner_exit_precedes_oracle_tp": "optional via L-003H BNB events join",
  578|         },
  579|         "data": {
  580|             "anatomy_path": str(anatomy_path),
  581|             "anatomy_n": int(n_total),
  582|             "events_path": str(events_path),
  583|             "events_run_dir": events_path.parent.name,
  584|             "events_bytes": int(events_path.stat().st_size),
  585|             "events_series_n_updates": int(len(series)),
  586|             "event_type_counts_in_file": event_counts,
  587|             "l003h_exit_join": exit_join_note,
  588|             "gt3": "ONE runtime events population only",
  589|         },
  590|         "coverage": {
  591|             "n_anatomy": n_total,
  592|             "n_joined_non_null": n_joined,
  593|             "fraction": coverage,
  594|         },
  595|         "joined_subset": {
  596|             "n": int(n_sub),
  597|             "engine_state_marginals": {
  598|                 k: int(v) for k, v in sub["engine_state"].value_counts().items()
  599|             },
  600|             "Y_joint_counts": {k: int(v) for k, v in sub["Y_joint"].value_counts().items()},
  601|         },
  602|         "effect_sizes_continuous_by_engine_state_n_ge_500": cont,
  603|         "bucket_lifts": lifts,
  604|         "predictability": {
  605|             "holdout": {
  606|                 "scheme": "chronological within BNB joined subset",
  607|                 "train_frac": 1.0 - args.holdout_frac,
  608|                 "test_frac": args.holdout_frac,
  609|                 "cut_index": cut,
  610|             },
  611|             "features": "engine_state only (one-hot categorical state_to)",
  612|             "peak_bucket_multiclass": pred_peak,
  613|             "mfe_bucket_multiclass": pred_mfe,
  614|             "t_mae_dist_bucket_multiclass": pred_tmae,
  615|             "binary_peak_gt10": pred_peak_gt10,
  616|             "binary_mfe_6plus": pred_mfe_6p,
  617|             "binary_t_mae_early_le5": pred_early_mae,
  618|             "binary_scanner_exit_precedes_oracle_tp": pred_exit,
  619|         },
  620|         "exit_ordering_lifts_by_engine_state": exit_lifts,
  621|         "comparison_vs_jse001": {
  622|             "jse001_auc_test_STATE_SL_TP_recorded": jse001_auc_ref,
  623|             "jse001_STATE_SL_TP_replay_this_run": jse001_replay,
  624|             "best_path_macro_auc_ovr": best_path_macro,
  625|             "best_path_binary_auc": best_binary,
  626|             "path_better_than_yjoint_by_0p02": bool(better_than_yjoint),
  627|             "interpretation": (
  628|                 "Compare whether engine_state_asof separates path geometry better than it separates "
  629|                 "STATE_SL_TP membership on the same join."
  630|             ),
  631|         },
  632|         "falsification": {
  633|             "stance": (
  634|                 "If path-geometry AUCs also ≈0.5, engine_state_asof is weak for both direct Y_joint "
  635|                 "and path geometry on this join (BNB-only)."
  636|             ),
  637|             "all_path_aucs_near_chance": bool(all_path_near_chance),
  638|             "lean": lean,
  639|             "lean_reason": lean_reason,
  640|         },
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.jse002_engine_state_path_geometry:binary_auc_from_state  scripts/research/jse002_engine_state_path_geometry.py:273  `def binary_auc_from_state(engine_state: pd.Series, y_binary: np.ndarray, train_idx, test_idx) -> dict:`
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): y_joint_state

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


============================== PACKET D-0477#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0477#2/2 (tier D) - root scripts.research.jse002_engine_state_path_geometry:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> find_largest_events -> y_joint_state -> load_engine_state_series -> asof_join -> effect_sizes_continuous -> bucket_lifts -> multiclass_predictability
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.jse002_engine_state_path_geometry:main  (scripts/research/jse002_engine_state_path_geometry.py:291-704)  [WINDOW 611-704 of a 414-line function: names defined above line 611 are out of view - list them under Need to see, do not guess]
  291| def main() -> int:
  292|     ap = argparse.ArgumentParser()
  293|     ap.add_argument("--repo", type=Path, default=Path(r"D:\Tradelatest"))
  294|     ap.add_argument("--anatomy", type=Path, default=None)
  295|     ap.add_argument("--events", type=Path, default=None)
  296|     ap.add_argument("--l003h-bnb", type=Path, default=None)
  297|     ap.add_argument("--min-n-state", type=int, default=500)
  ...
  611|             "features": "engine_state only (one-hot categorical state_to)",
  612|             "peak_bucket_multiclass": pred_peak,
  613|             "mfe_bucket_multiclass": pred_mfe,
  614|             "t_mae_dist_bucket_multiclass": pred_tmae,
  615|             "binary_peak_gt10": pred_peak_gt10,
  616|             "binary_mfe_6plus": pred_mfe_6p,
  617|             "binary_t_mae_early_le5": pred_early_mae,
  618|             "binary_scanner_exit_precedes_oracle_tp": pred_exit,
  619|         },
  620|         "exit_ordering_lifts_by_engine_state": exit_lifts,
  621|         "comparison_vs_jse001": {
  622|             "jse001_auc_test_STATE_SL_TP_recorded": jse001_auc_ref,
  623|             "jse001_STATE_SL_TP_replay_this_run": jse001_replay,
  624|             "best_path_macro_auc_ovr": best_path_macro,
  625|             "best_path_binary_auc": best_binary,
  626|             "path_better_than_yjoint_by_0p02": bool(better_than_yjoint),
  627|             "interpretation": (
  628|                 "Compare whether engine_state_asof separates path geometry better than it separates "
  629|                 "STATE_SL_TP membership on the same join."
  630|             ),
  631|         },
  632|         "falsification": {
  633|             "stance": (
  634|                 "If path-geometry AUCs also ≈0.5, engine_state_asof is weak for both direct Y_joint "
  635|                 "and path geometry on this join (BNB-only)."
  636|             ),
  637|             "all_path_aucs_near_chance": bool(all_path_near_chance),
  638|             "lean": lean,
  639|             "lean_reason": lean_reason,
  640|         },
  641|         "limitations": [
  642|             "one instrument (BNBUSDT)",
  643|             "one runtime events run (GT-3)",
  644|             "predictor = categorical state_to (engine_state_asof) only",
  645|             "not Parent/HTF/manipulation/liquidity/range/transition history",
  646|             "CRT Context ≠ engine_state_asof",
  647|         ],
  648|         "observation_hierarchy_banner": (
  649|             "Entry weak (L-003G) · Current engine_state_asof weak (JSE-001) · Path geometry strong (L-003C–E)"
  650|         ),
  651|         "non_promotions": {
  652|             "edge": False,
  653|             "attribution": False,
  654|             "which_outcome_correct": False,
  655|             "l003_doctrine_edit": False,
  656|             "full_crt_ontology_claim": False,
  657|             "crt_falsified_claim": False,
  658|         },
  659|         "artifacts": [
  660|             "docs/research/JOINT_STATE_EXPLAINABILITY.md",
  661|             "docs/research/jse002_engine_state_path_geometry_bnbusdt-2026-09-07.json",
  662|             "scripts/research/jse002_engine_state_path_geometry.py",
  663|             "results/research/jse002_engine_state_path_geometry_bnbusdt/",
  664|             "docs/research/joint_state_explainability_pin.json",
  665|         ],
  666|     }
  667| 
  668|     json_path = repo / "docs/research/jse002_engine_state_path_geometry_bnbusdt-2026-09-07.json"
  669|     json_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  670|     summary_path = out_dir / f"{run_id}_summary.json"
  671|     summary_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  672| 
  673|     # Compact CSVs
  674|     for name, rows in cont.items():
  675|         if rows:
  676|             pd.DataFrame(rows).to_csv(out_dir / f"{run_id}_effect_{name}.csv", index=False)
  677|     for name, blob in lifts.items():
  678|         rows = blob.get("by_engine_state_n_ge_min") or []
  679|         if rows:
  680|             pd.DataFrame(rows).to_csv(out_dir / f"{run_id}_lifts_{name}.csv", index=False)
  681| 
  682|     print(
  683|         json.dumps(
  684|             {
  685|                 "run_id": run_id,
  686|                 "coverage": coverage,
  687|                 "lean": lean,
  688|                 "best_path_macro_auc_ovr": best_path_macro,
  689|                 "best_path_binary_auc": best_binary,
  690|                 "jse001_replay_auc": jse001_replay.get("auc_test"),
  691|                 "pred_peak_macro": pred_peak.get("macro_auc_test_ovr"),
  692|                 "pred_mfe_macro": pred_mfe.get("macro_auc_test_ovr"),
  693|                 "pred_tmae_macro": pred_tmae.get("macro_auc_test_ovr"),
  694|                 "pred_peak_gt10": pred_peak_gt10.get("auc_test"),
  695|                 "pred_mfe_6p": pred_mfe_6p.get("auc_test"),
  696|                 "pred_early_mae": pred_early_mae.get("auc_test"),
  697|                 "pred_exit": None if not pred_exit else pred_exit.get("auc_test"),
  698|                 "json_path": str(json_path),
  699|             },
  700|             indent=2,
  701|             default=str,
  702|         )
  703|     )
  704|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.jse002_engine_state_path_geometry:binary_auc_from_state  scripts/research/jse002_engine_state_path_geometry.py:273  `def binary_auc_from_state(engine_state: pd.Series, y_binary: np.ndarray, train_idx, test_idx) -> dict:`
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): y_joint_state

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


============================== PACKET D-0479#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0479#1/2 (tier D) - root scripts.research.jse003_engine_context_history_path_geometry:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> preferred_events -> y_joint_state -> load_transition_series -> build_bar_history -> asof_join_history -> build_asof_matrix -> build_history_matrix
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.jse003_engine_context_history_path_geometry:main  (scripts/research/jse003_engine_context_history_path_geometry.py:481-924)  [WINDOW 481-830 of a 444-line function: names defined above line 481 are out of view - list them under Need to see, do not guess]
  481| def main() -> int:
  482|     ap = argparse.ArgumentParser()
  483|     ap.add_argument("--repo", type=Path, default=Path(r"D:\Tradelatest"))
  484|     ap.add_argument("--anatomy", type=Path, default=None)
  485|     ap.add_argument("--events", type=Path, default=None)
  486|     ap.add_argument("--holdout-frac", type=float, default=0.30)
  487|     ap.add_argument("--run-id", type=str, default=None)
  488|     args = ap.parse_args()
  489| 
  490|     repo = args.repo
  491|     anatomy_path = args.anatomy or (
  492|         repo / "results/research/bnbusdt_trade_anatomy/trade_dataset_BNBUSDT.csv"
  493|     )
  494|     events_path = args.events or preferred_events(repo)
  495|     events_changed = str(events_path) != str(
  496|         repo / "results/run_20260603_122112_BNBUSDT/BNBUSDT_events.jsonl"
  497|     )
  498| 
  499|     now = datetime.now(timezone.utc)
  500|     run_id = args.run_id or f"jse003_engine_context_history_path_geometry_{now.strftime('%Y%m%d_%H%M%S')}"
  501|     version = "JSE-003.v1"
  502| 
  503|     usecols = [
  504|         "timestamp",
  505|         "direction",
  506|         "entry",
  507|         "art_outcome",
  508|         "outcome",
  509|         "bars_to_peak_within_trade",
  510|         "mfe_r",
  511|         "time_to_bottom_path",
  512|     ]
  513|     anatomy = pd.read_csv(anatomy_path, usecols=usecols)
  514|     anatomy["timestamp"] = pd.to_datetime(anatomy["timestamp"])
  515|     anatomy["Y_joint"] = [
  516|         y_joint_state(a, o) for a, o in zip(anatomy["art_outcome"], anatomy["outcome"])
  517|     ]
  518|     anatomy["peak_bucket"] = anatomy["bars_to_peak_within_trade"].map(peak_bucket)
  519|     anatomy["mfe_bucket"] = anatomy["mfe_r"].map(mfe_bucket)
  520|     anatomy["t_mae_dist_bucket"] = anatomy["time_to_bottom_path"].map(t_mae_dist_bucket)
  521| 
  522|     series, event_counts, sweep_ts = load_transition_series(events_path)
  523|     bar_df = build_bar_history(series, sweep_ts)
  524|     joined = asof_join_history(anatomy, bar_df)
  525| 
  526|     n_total = len(joined)
  527|     n_joined = int(joined["engine_state"].notna().sum())
  528|     coverage = float(n_joined / n_total) if n_total else 0.0
  529| 
  530|     sub = joined[joined["engine_state"].notna()].copy()
  531|     sub = sub.sort_values("timestamp").reset_index(drop=True)
  532|     n_sub = len(sub)
  533|     cut = int(math.floor(n_sub * (1.0 - args.holdout_frac)))
  534|     train_idx = np.arange(0, cut)
  535|     test_idx = np.arange(cut, n_sub)
  536| 
  537|     peak_order = ["<=2", "3-5", "6-10", ">10"]
  538|     mfe_order = ["<2", "2-4", "4-6", "6+"]
  539|     tmae_order = ["<=5", "6-20", "21-40", "41-70", ">70"]
  540| 
  541|     # --- matrices ---
  542|     X_asof, enc_asof, asof_names = build_asof_matrix(sub["engine_state"], train_idx, test_idx)
  543|     X_hist, hist_names, hist_meta = build_history_matrix(sub, train_idx)
  544| 
  545|     def run_target(y_col, labels_order, tag):
  546|         y = sub[y_col]
  547|         mask = y.notna()
  548|         tr = np.array([i for i in train_idx if bool(mask.iloc[i])])
  549|         te = np.array([i for i in test_idx if bool(mask.iloc[i])])
  550|         y_tr = y.iloc[tr].astype(str).to_numpy()
  551|         y_te = y.iloc[te].astype(str).to_numpy()
  552|         asof_res = _fit_multiclass(X_asof[tr], y_tr, X_asof[te], y_te, labels_order)
  553|         hist_res = _fit_multiclass(X_hist[tr], y_tr, X_hist[te], y_te, labels_order)
  554|         uni_top, uni_all = univariate_ranking(sub, y, train_idx, test_idx, labels_order)
  555|         return {
  556|             "target": tag,
  557|             "asof_only": asof_res,
  558|             "history_set": hist_res,
  559|             "delta_macro_auc_history_minus_asof": (
  560|                 None
  561|                 if asof_res.get("macro_auc_test_ovr") is None
  562|                 or hist_res.get("macro_auc_test_ovr") is None
  563|                 else float(hist_res["macro_auc_test_ovr"] - asof_res["macro_auc_test_ovr"])
  564|             ),
  565|             "univariate_top": uni_top,
  566|             "univariate_all": uni_all,
  567|         }
  568| 
  569|     pred_peak = run_target("peak_bucket", peak_order, "peak_bucket")
  570|     pred_mfe = run_target("mfe_bucket", mfe_order, "mfe_bucket")
  571|     pred_tmae = run_target("t_mae_dist_bucket", tmae_order, "t_mae_dist_bucket")
  572| 
  573|     # Binary extremes
  574|     def run_binary(mask_series, y_bin):
  575|         ok = mask_series.to_numpy()
  576|         tr = train_idx[ok[train_idx]]
  577|         te = test_idx[ok[test_idx]]
  578|         return {
  579|             "asof_only": _fit_binary(X_asof[tr], y_bin[tr], X_asof[te], y_bin[te]),
  580|             "history_set": _fit_binary(X_hist[tr], y_bin[tr], X_hist[te], y_bin[te]),
  581|         }
  582| 
  583|     peak_ok = sub["peak_bucket"].notna()
  584|     mfe_ok = sub["mfe_bucket"].notna()
  585|     t_ok = sub["t_mae_dist_bucket"].notna()
  586|     bin_peak = run_binary(peak_ok, (sub["peak_bucket"] == ">10").astype(int).to_numpy())
  587|     bin_mfe = run_binary(mfe_ok, (sub["mfe_bucket"] == "6+").astype(int).to_numpy())
  588|     bin_tmae = run_binary(t_ok, (sub["t_mae_dist_bucket"] == "<=5").astype(int).to_numpy())
  589| 
  590|     # Continuous rank associations for top numeric features vs bars_to_peak
  591|     cont_rank = {}
  592|     for col in [
  593|         "dwell_bars_in_current_state",
  594|         "n_transitions_lookback_4",
  595|         "n_transitions_lookback_16",
  596|         "n_transitions_lookback_64",
  597|         "frac_time_in_RANGE_W64",
  598|         "frac_time_in_SWEEP_W64",
  599|         "frac_time_in_EXPANSION_W64",
  600|         "frac_time_in_DISPLACEMENT_W64",
  601|         "frac_time_in_EXECUTION_W64",
  602|         "bars_since_last_sweep",
  603|     ]:
  604|         try:
  605|             cont_rank[col] = spearman_like_rank_auc(
  606|                 sub, col, sub["bars_to_peak_within_trade"], train_idx, test_idx
  607|             )
  608|         except Exception as e:
  609|             cont_rank[col] = {"error": str(e)}
  610| 
  611|     # Chrono stability: also evaluate on first 50% train / last 50% of test? 
  612|     # Simpler: second cut at 50/50 for sensitivity
  613|     cut2 = int(math.floor(n_sub * 0.5))
  614|     tr2 = np.arange(0, cut2)
  615|     te2 = np.arange(cut2, n_sub)
  616|     X_asof2, _, _ = build_asof_matrix(sub["engine_state"], tr2, te2)
  617|     X_hist2, _, _ = build_history_matrix(sub, tr2)
  618| 
  619|     def stability_target(y_col, labels_order):
  620|         y = sub[y_col]
  621|         mask = y.notna()
  622|         tr = np.array([i for i in tr2 if bool(mask.iloc[i])])
  623|         te = np.array([i for i in te2 if bool(mask.iloc[i])])
  624|         y_tr = y.iloc[tr].astype(str).to_numpy()
  625|         y_te = y.iloc[te].astype(str).to_numpy()
  626|         a = _fit_multiclass(X_asof2[tr], y_tr, X_asof2[te], y_te, labels_order)
  627|         h = _fit_multiclass(X_hist2[tr], y_tr, X_hist2[te], y_te, labels_order)
  628|         return {
  629|             "asof_macro_auc": a.get("macro_auc_test_ovr"),
  630|             "history_macro_auc": h.get("macro_auc_test_ovr"),
  631|         }
  632| 
  633|     stability = {
  634|         "scheme": "chrono 50/50 sensitivity",
  635|         "peak_bucket": stability_target("peak_bucket", peak_order),
  636|         "mfe_bucket": stability_target("mfe_bucket", mfe_order),
  637|     }
  638| 
  639|     # Headline metrics
  640|     asof_peak = pred_peak["asof_only"].get("macro_auc_test_ovr")
  641|     hist_peak = pred_peak["history_set"].get("macro_auc_test_ovr")
  642|     asof_mfe = pred_mfe["asof_only"].get("macro_auc_test_ovr")
  643|     hist_mfe = pred_mfe["history_set"].get("macro_auc_test_ovr")
  644|     asof_best = max([x for x in [asof_peak, asof_mfe] if x is not None], default=None)
  645|     hist_best = max([x for x in [hist_peak, hist_mfe] if x is not None], default=None)
  646|     bin_hist_best = max(
  647|         [
  648|             x
  649|             for x in [
  650|                 bin_peak["history_set"].get("auc_test"),
  651|                 bin_mfe["history_set"].get("auc_test"),
  652|                 bin_tmae["history_set"].get("auc_test"),
  653|             ]
  654|             if x is not None
  655|         ],
  656|         default=None,
  657|     )
  658| 
  659|     def near_chance(a, lo=0.50, hi=0.55):
  660|         return a is not None and lo <= a <= hi
  661| 
  662|     hist_macros = [x for x in [hist_peak, hist_mfe, pred_tmae["history_set"].get("macro_auc_test_ovr")] if x is not None]
  663|     material_beat = (
  664|         hist_best is not None
  665|         and asof_best is not None
  666|         and (hist_best - asof_best) >= 0.03
  667|         and hist_best >= 0.58
  668|     )
  669|     # also check stability
  670|     stab_hist = [
  671|         stability["peak_bucket"].get("history_macro_auc"),
  672|         stability["mfe_bucket"].get("history_macro_auc"),
  673|     ]
  674|     stab_ok = all(a is not None and a >= 0.56 for a in stab_hist) if material_beat else False
  675| 
  676|     if material_beat and stab_ok:
  677|         lean = "SUPPORT_ASSOCIATION"
  678|         lean_reason = (
  679|             f"History feature set macro AUC (best={hist_best:.4f}) materially beats asof-only "
  680|             f"(best={asof_best:.4f}) with chrono stability; association not causation; BNB-only; "
  681|             "NOT CRT."
  682|         )
  683|     elif all(near_chance(a) or (a is not None and a < 0.55) for a in hist_macros) and (
  684|         hist_best is None or hist_best < 0.58
  685|     ):
  686|         lean = "FALSIFY"
  687|         lean_reason = (
  688|             f"History AUC still ~chance (peak_macro={hist_peak}, mfe_macro={hist_mfe}); "
  689|             "lean FALSIFY for engine_context_history->path_geometry on this join "
  690|             "(BNB-only; one events run; not CRT)."
  691|         )
  692|     elif hist_best is not None and asof_best is not None and hist_best > asof_best + 0.02:
  693|         lean = "WEAK_HISTORY_EDGE"
  694|         lean_reason = (
  695|             f"History beats asof modestly (hist_best={hist_best:.4f}, asof_best={asof_best:.4f}) "
  696|             "but below SUPPORT threshold (AUC>=0.58 + stability)."
  697|         )
  698|     else:
  699|         lean = "WEAK_MIXED"
  700|         lean_reason = (
  701|             f"asof_peak={asof_peak}, hist_peak={hist_peak}, asof_mfe={asof_mfe}, hist_mfe={hist_mfe}"
  702|         )
  703| 
  704|     # Top history features across peak+mfe univariate
  705|     top_merge = {}
  706|     for blob in (pred_peak["univariate_all"], pred_mfe["univariate_all"]):
  707|         for r in blob:
  708|             if r.get("macro_auc_test_ovr") is None:
  709|                 continue
  710|             f = r["feature"]
  711|             top_merge.setdefault(f, []).append(r["macro_auc_test_ovr"])
  712|     top_features = [
  713|         {"feature": f, "mean_macro_auc_peak_mfe": float(np.mean(v)), "n_targets": len(v)}
  714|         for f, v in top_merge.items()
  715|     ]
  716|     top_features.sort(key=lambda r: -r["mean_macro_auc_peak_mfe"])
  717| 
  718|     out_dir = repo / "results/research/jse003_engine_context_history_path_geometry"
  719|     out_dir.mkdir(parents=True, exist_ok=True)
  720| 
  721|     feature_defs = {
  722|         "engine_state_asof": "Piecewise-constant state_to as-of entry (baseline; JSE-001/002)",
  723|         "dwell_bars_in_current_state": "M15 bars since last STATE_TRANSITION/RESET update",
  724|         "n_transitions_lookback_W": "Count of STATE_TRANSITION/RESET bars in last W M15 bars; W in {4,16,64}",
  725|         "frac_time_in_state_W64": "Fraction of last 64 M15 bars equal to RANGE/SWEEP/EXPANSION/DISPLACEMENT/EXECUTION",
  726|         "last_k_states": "Previous 1-3 distinct states before current (categorical + md5-hash%97 of triple)",
  727|         "bars_since_last_sweep": "Optional: M15 bars since last SWEEP event timestamp in same events file",
  728|         "bar_definition": "1 bar = 15 minutes (M15 time-equivalent)",
  729|         "not_invented": ["Parent", "HTF", "manipulation"],
  730|     }
  731| 
  732|     artifact = {
  733|         "finding_id": "JSE-003",
  734|         "version": version,
  735|         "run_id": run_id,
  736|         "generated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
  737|         "git_commit_sha": "d7c25f6e55616261b8b229b000875abd3bd315eb",
  738|         "branch": "feature/trace-parquet-duckdb-query",
  739|         "episode": "JOINT_STATE_EXPLAINABILITY",
  740|         "scope": "BNB-only (honest scope)",
  741|         "title": "Does engine_context_history predict path geometry? (NOT CRT)",
  742|         "question": (
  743|             "Do history features from the same BNB runtime events timeline predict path geometry "
  744|             "descriptors better than chance / better than single as-of state_to?"
  745|         ),
  746|         "ontology": {
  747|             "predictor_family": "engine_context_history",
  748|             "not_CRT_Context": True,
  749|             "CRT_Context_equivalent_to_engine_context_history": False,
  750|             "never_say": ["CRT falsified", "CRT Context", "upgrade to CRT"],
  751|             "note": "Never call this CRT unless measuring declared CRT objects.",
  752|         },
  753|         "measurement_process": {
  754|             "name": "engine_context_history",
  755|             "built_from": str(events_path),
  756|             "events_run_dir": events_path.parent.name,
  757|             "same_as_jse001_preferred": not events_changed,
  758|             "events_path_changed_from_preferred": events_changed,
  759|             "population": "BNBUSDT anatomy rows with path geometry columns",
  760|             "feature_definitions": feature_defs,
  761|             "history_meta": hist_meta,
  762|             "n_history_features_expanded": len(hist_names),
  763|             "n_asof_features_expanded": len(asof_names),
  764|         },
  765|         "targets": {
  766|             "peak_bucket": "L-003D buckets from bars_to_peak_within_trade",
  767|             "mfe_bucket": "L-003D buckets from mfe_r",
  768|             "t_mae_dist_bucket": "optional L-003E from time_to_bottom_path",
  769|             "bars_to_peak_continuous_rank": "Spearman vs numeric history features on test",
  770|         },
  771|         "data": {
  772|             "anatomy_path": str(anatomy_path),
  773|             "anatomy_n": int(n_total),
  774|             "events_path": str(events_path),
  775|             "events_bytes": int(events_path.stat().st_size),
  776|             "events_series_n_updates": int(len(series)),
  777|             "event_type_counts_in_file": event_counts,
  778|             "bar_grid_n": int(len(bar_df)),
  779|             "n_sweep_events": int(len(sweep_ts)),
  780|             "gt3": "ONE runtime events population only",
  781|         },
  782|         "coverage": {
  783|             "n_anatomy": n_total,
  784|             "n_joined_non_null": n_joined,
  785|             "fraction": coverage,
  786|         },
  787|         "joined_subset": {
  788|             "n": int(n_sub),
  789|             "engine_state_marginals": {
  790|                 k: int(v) for k, v in sub["engine_state"].value_counts().items()
  791|             },
  792|             "feature_null_rates": {
  793|                 "bars_since_last_sweep": float(sub["bars_since_last_sweep"].isna().mean()),
  794|                 "dwell_bars_in_current_state": float(sub["dwell_bars_in_current_state"].isna().mean()),
  795|             },
  796|         },
  797|         "design": {
  798|             "holdout": {
  799|                 "scheme": "chronological within BNB joined subset",
  800|                 "train_frac": 1.0 - args.holdout_frac,
  801|                 "test_frac": args.holdout_frac,
  802|                 "cut_index": cut,
  803|                 "n_train": int(len(train_idx)),
  804|                 "n_test": int(len(test_idx)),
  805|             },
  806|             "model": "sklearn LogisticRegression (multivariate); univariate ranking of history features",
  807|             "stability_check": stability,
  808|         },
  809|         "headline": {
  810|             "asof_only_macro_auc_peak_bucket": asof_peak,
  811|             "history_macro_auc_peak_bucket": hist_peak,
  812|             "asof_only_macro_auc_mfe_bucket": asof_mfe,
  813|             "history_macro_auc_mfe_bucket": hist_mfe,
  814|             "delta_peak": pred_peak["delta_macro_auc_history_minus_asof"],
  815|             "delta_mfe": pred_mfe["delta_macro_auc_history_minus_asof"],
  816|             "best_asof_macro": asof_best,
  817|             "best_history_macro": hist_best,
  818|             "best_history_binary_auc": bin_hist_best,
  819|             "top_history_features_mean_macro_auc": top_features[:12],
  820|         },
  821|         "predictability": {
  822|             "peak_bucket": {
  823|                 "asof_only": pred_peak["asof_only"],
  824|                 "history_set": pred_peak["history_set"],
  825|                 "delta_macro_auc": pred_peak["delta_macro_auc_history_minus_asof"],
  826|                 "univariate_top": pred_peak["univariate_top"],
  827|             },
  828|             "mfe_bucket": {
  829|                 "asof_only": pred_mfe["asof_only"],
  830|                 "history_set": pred_mfe["history_set"],
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.jse003_engine_context_history_path_geometry:_fit_multiclass  scripts/research/jse003_engine_context_history_path_geometry.py:286  `def _fit_multiclass(X_tr, y_tr, X_te, y_te, labels_order):`
- scripts.research.jse003_engine_context_history_path_geometry:univariate_ranking  scripts/research/jse003_engine_context_history_path_geometry.py:390  `def univariate_ranking(df: pd.DataFrame, y: pd.Series, train_idx, test_idx, labels_order, top_n=20):`  - Strong univariate ranking: each history feature -> OVR macro AUC on test.
- scripts.research.jse003_engine_context_history_path_geometry:_fit_binary  scripts/research/jse003_engine_context_history_path_geometry.py:326  `def _fit_binary(X_tr, y_tr, X_te, y_te):`
- scripts.research.jse003_engine_context_history_path_geometry:spearman_like_rank_auc  scripts/research/jse003_engine_context_history_path_geometry.py:462  `def spearman_like_rank_auc(df, col, y_cont, train_idx, test_idx):`  - Binary? Use continuous target via rank: actually report Spearman corr on test + optional.
TRIVIAL (omitted, <= 4 lines): y_joint_state, build_asof_matrix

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


============================== PACKET D-0479#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0479#2/2 (tier D) - root scripts.research.jse003_engine_context_history_path_geometry:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> preferred_events -> y_joint_state -> load_transition_series -> build_bar_history -> asof_join_history -> build_asof_matrix -> build_history_matrix
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.jse003_engine_context_history_path_geometry:main  (scripts/research/jse003_engine_context_history_path_geometry.py:481-924)  [WINDOW 801-924 of a 444-line function: names defined above line 801 are out of view - list them under Need to see, do not guess]
  481| def main() -> int:
  482|     ap = argparse.ArgumentParser()
  483|     ap.add_argument("--repo", type=Path, default=Path(r"D:\Tradelatest"))
  484|     ap.add_argument("--anatomy", type=Path, default=None)
  485|     ap.add_argument("--events", type=Path, default=None)
  486|     ap.add_argument("--holdout-frac", type=float, default=0.30)
  487|     ap.add_argument("--run-id", type=str, default=None)
  ...
  801|                 "test_frac": args.holdout_frac,
  802|                 "cut_index": cut,
  803|                 "n_train": int(len(train_idx)),
  804|                 "n_test": int(len(test_idx)),
  805|             },
  806|             "model": "sklearn LogisticRegression (multivariate); univariate ranking of history features",
  807|             "stability_check": stability,
  808|         },
  809|         "headline": {
  810|             "asof_only_macro_auc_peak_bucket": asof_peak,
  811|             "history_macro_auc_peak_bucket": hist_peak,
  812|             "asof_only_macro_auc_mfe_bucket": asof_mfe,
  813|             "history_macro_auc_mfe_bucket": hist_mfe,
  814|             "delta_peak": pred_peak["delta_macro_auc_history_minus_asof"],
  815|             "delta_mfe": pred_mfe["delta_macro_auc_history_minus_asof"],
  816|             "best_asof_macro": asof_best,
  817|             "best_history_macro": hist_best,
  818|             "best_history_binary_auc": bin_hist_best,
  819|             "top_history_features_mean_macro_auc": top_features[:12],
  820|         },
  821|         "predictability": {
  822|             "peak_bucket": {
  823|                 "asof_only": pred_peak["asof_only"],
  824|                 "history_set": pred_peak["history_set"],
  825|                 "delta_macro_auc": pred_peak["delta_macro_auc_history_minus_asof"],
  826|                 "univariate_top": pred_peak["univariate_top"],
  827|             },
  828|             "mfe_bucket": {
  829|                 "asof_only": pred_mfe["asof_only"],
  830|                 "history_set": pred_mfe["history_set"],
  831|                 "delta_macro_auc": pred_mfe["delta_macro_auc_history_minus_asof"],
  832|                 "univariate_top": pred_mfe["univariate_top"],
  833|             },
  834|             "t_mae_dist_bucket": {
  835|                 "asof_only": pred_tmae["asof_only"],
  836|                 "history_set": pred_tmae["history_set"],
  837|                 "delta_macro_auc": pred_tmae["delta_macro_auc_history_minus_asof"],
  838|                 "univariate_top": pred_tmae["univariate_top"],
  839|             },
  840|             "binary_peak_gt10": bin_peak,
  841|             "binary_mfe_6plus": bin_mfe,
  842|             "binary_t_mae_early_le5": bin_tmae,
  843|             "bars_to_peak_spearman_vs_numeric_history": cont_rank,
  844|         },
  845|         "falsification": {
  846|             "stance": (
  847|                 "If history AUC still ~0.50-0.55, lean FALSIFY for engine_context_history->path_geometry "
  848|                 "on this join. If history beats asof materially (AUC>=0.58+ with chrono stability), "
  849|                 "lean SUPPORT_ASSOCIATION (not cause)."
  850|             ),
  851|             "lean": lean,
  852|             "lean_reason": lean_reason,
  853|             "material_beat_threshold": {
  854|                 "delta_ge": 0.03,
  855|                 "history_auc_ge": 0.58,
  856|                 "stability_macro_ge": 0.56,
  857|             },
  858|         },
  859|         "limitations": [
  860|             "one instrument (BNBUSDT)",
  861|             "one runtime events run (GT-3)",
  862|             "history derived only from STATE_TRANSITION/RESET (+ SWEEP timestamps optional)",
  863|             "not Parent/HTF/manipulation",
  864|             "NOT CRT Context / never upgrade to CRT",
  865|             "M15 bar grid approximation for lookbacks",
  866|         ],
  867|         "observation_hierarchy_banner": (
  868|             "Entry weak (L-003G) · Current engine_state_asof weak (JSE-001/002) · "
  869|             "Path geometry strong (L-003C–E) · engine_context_history = JSE-003"
  870|         ),
  871|         "non_promotions": {
  872|             "edge": False,
  873|             "attribution": False,
  874|             "which_outcome_correct": False,
  875|             "l003_doctrine_edit": False,
  876|             "full_crt_ontology_claim": False,
  877|             "crt_falsified_claim": False,
  878|             "causal_claim": False,
  879|         },
  880|         "artifacts": [
  881|             "docs/research/jse003_engine_context_history_path_geometry-2026-09-07.json",
  882|             "docs/research/JOINT_STATE_EXPLAINABILITY.md",
  883|             "scripts/research/jse003_engine_context_history_path_geometry.py",
  884|             "results/research/jse003_engine_context_history_path_geometry/",
  885|             "docs/research/joint_state_explainability_pin.json",
  886|         ],
  887|     }
  888| 
  889|     json_path = repo / "docs/research/jse003_engine_context_history_path_geometry-2026-09-07.json"
  890|     json_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  891|     summary_path = out_dir / f"{run_id}_summary.json"
  892|     summary_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  893| 
  894|     # Compact CSVs
  895|     pd.DataFrame(top_features).to_csv(out_dir / f"{run_id}_top_history_features.csv", index=False)
  896|     pd.DataFrame(pred_peak["univariate_all"]).to_csv(
  897|         out_dir / f"{run_id}_univariate_peak_bucket.csv", index=False
  898|     )
  899|     pd.DataFrame(pred_mfe["univariate_all"]).to_csv(
  900|         out_dir / f"{run_id}_univariate_mfe_bucket.csv", index=False
  901|     )
  902| 
  903|     print(
  904|         json.dumps(
  905|             {
  906|                 "run_id": run_id,
  907|                 "coverage": coverage,
  908|                 "lean": lean,
  909|                 "asof_peak_macro": asof_peak,
  910|                 "hist_peak_macro": hist_peak,
  911|                 "asof_mfe_macro": asof_mfe,
  912|                 "hist_mfe_macro": hist_mfe,
  913|                 "bin_peak_hist": bin_peak["history_set"].get("auc_test"),
  914|                 "bin_mfe_hist": bin_mfe["history_set"].get("auc_test"),
  915|                 "top3_features": top_features[:3],
  916|                 "events_path": str(events_path),
  917|                 "json_path": str(json_path),
  918|                 "stability": stability,
  919|             },
  920|             indent=2,
  921|             default=str,
  922|         )
  923|     )
  924|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.jse003_engine_context_history_path_geometry:_fit_multiclass  scripts/research/jse003_engine_context_history_path_geometry.py:286  `def _fit_multiclass(X_tr, y_tr, X_te, y_te, labels_order):`
- scripts.research.jse003_engine_context_history_path_geometry:univariate_ranking  scripts/research/jse003_engine_context_history_path_geometry.py:390  `def univariate_ranking(df: pd.DataFrame, y: pd.Series, train_idx, test_idx, labels_order, top_n=20):`  - Strong univariate ranking: each history feature -> OVR macro AUC on test.
- scripts.research.jse003_engine_context_history_path_geometry:_fit_binary  scripts/research/jse003_engine_context_history_path_geometry.py:326  `def _fit_binary(X_tr, y_tr, X_te, y_te):`
- scripts.research.jse003_engine_context_history_path_geometry:spearman_like_rank_auc  scripts/research/jse003_engine_context_history_path_geometry.py:462  `def spearman_like_rank_auc(df, col, y_cont, train_idx, test_idx):`  - Binary? Use continuous target via rank: actually report Spearman corr on test + optional.
TRIVIAL (omitted, <= 4 lines): y_joint_state, build_asof_matrix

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


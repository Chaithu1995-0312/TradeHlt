EPIC-86 TIER D batch 30 (wave D1): 6 flows, ~1467 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0167 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0167 (tier D) - root scripts.analysis.pit_swing_gateon_ab:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_instrument -> prove_corpus_parity -> prove_intervention_isolation -> prove_pc1_local_channel -> _run_backtest -> _load_crt_cfg -> _load_ledger
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.pit_swing_gateon_ab:main  (scripts/analysis/pit_swing_gateon_ab.py:522-640)
  522| def main() -> int:
  523|     ap = argparse.ArgumentParser(description="PIT Phase A gate-ON ledger A/B (read-only).")
  524|     ap.add_argument("--symbol", default="BNBUSDT")
  525|     ap.add_argument("--skip-pc2", action="store_true")
  526|     ap.add_argument("--skip-gateoff", action="store_true")
  527|     ap.add_argument("--isolation-limit", type=int, default=8000)
  528|     ap.add_argument("--no-expand", action="store_true", help="do not expand beyond --symbol")
  529|     args = ap.parse_args()
  530| 
  531|     active_version = (_ROOT / "configs" / "production" / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
  532|     print(f"ORIENT_RUNTIME ACTIVE_VERSION={active_version}")
  533|     print(f"PIT Phase A gate-ON A/B · symbol={args.symbol} · BACKTEST_ENGINE_GATE=1")
  534| 
  535|     report: dict[str, Any] = {
  536|         "generated_at": datetime.now(timezone.utc).isoformat(),
  537|         "active_version": active_version,
  538|         "probe": "pit_swing_gateon_ab",
  539|         "behavior_changed": False,
  540|         "contaminated_10": list(CONTAMINATED_10),
  541|         "instruments": {},
  542|         "staged_expansion": {},
  543|     }
  544| 
  545|     # Primary instrument
  546|     primary = run_instrument(
  547|         args.symbol,
  548|         do_pc2=not args.skip_pc2,
  549|         do_gateoff=not args.skip_gateoff,
  550|         isolation_limit=args.isolation_limit,
  551|     )
  552|     report["instruments"][args.symbol] = primary
  553| 
  554|     if primary.get("stop"):
  555|         report["staged_expansion"] = {
  556|             "decision": "STOP",
  557|             "reason": primary.get("stop_reason"),
  558|             "expanded": [],
  559|         }
  560|         print(f"\nSTOP: {primary.get('stop_reason')}")
  561|     elif args.no_expand:
  562|         report["staged_expansion"] = {"decision": "NO_EXPAND_FLAG", "expanded": []}
  563|     else:
  564|         identical = bool(primary.get("gateon_ab", {}).get("identical", False))
  565|         if identical:
  566|             # Run ONE more instrument with highest value-level divergence
  567|             print("\nCausal A/B EXACTLY IDENTICAL on primary → select one expansion instrument…")
  568|             candidates = ["SOLUSDT", "BTCUSDT", "ETHUSDT", "EURUSD"]
  569|             candidates = [c for c in candidates if c != args.symbol]
  570|             best_sym, best_rate = None, -1.0
  571|             for sym in candidates:
  572|                 csv_p = _ROOT / "data" / f"{sym}_M15.csv"
  573|                 if not csv_p.exists():
  574|                     continue
  575|                 try:
  576|                     a = probe_A_value_level(sym, 15000)
  577|                     rate = float(a["any_of_10_differ_rate"])
  578|                     print(f"  value-level {sym}: any-of-10 differ {rate:.2%}")
  579|                     if rate > best_rate:
  580|                         best_rate, best_sym = rate, sym
  581|                 except Exception as exc:
  582|                     print(f"  value-level {sym}: skip ({exc})")
  583|             if best_sym:
  584|                 print(f"\nExpanding once to {best_sym} (highest value diverge {best_rate:.2%})…")
  585|                 second = run_instrument(
  586|                     best_sym,
  587|                     do_pc2=False,  # PC-1/isolation only + A/B; PC-2 already done on primary
  588|                     do_gateoff=False,
  589|                     isolation_limit=args.isolation_limit,
  590|                 )
  591|                 report["instruments"][best_sym] = second
  592|                 report["staged_expansion"] = {
  593|                     "decision": "IDENTICAL_THEN_ONE_MORE",
  594|                     "primary_identical": True,
  595|                     "expanded": [best_sym],
  596|                     "selection_metric": "any_of_10_differ_rate",
  597|                     "selected_rate": best_rate,
  598|                 }
  599|             else:
  600|                 report["staged_expansion"] = {
  601|                     "decision": "IDENTICAL_NO_CANDIDATE",
  602|                     "primary_identical": True,
  603|                     "expanded": [],
  604|                 }
  605|         else:
  606|             # Expand BTC/ETH/SOL
  607|             expand = [s for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT") if s != args.symbol]
  608|             print(f"\nCausal A/B ≠ identical → expand {expand}")
  609|             expanded = []
  610|             for sym in expand:
  611|                 print(f"\n--- {sym} ---")
  612|                 r = run_instrument(
  613|                     sym,
  614|                     do_pc2=False,
  615|                     do_gateoff=False,
  616|                     isolation_limit=args.isolation_limit,
  617|                 )
  618|                 report["instruments"][sym] = r
  619|                 expanded.append(sym)
  620|                 if r.get("stop"):
  621|                     print(f"Expansion STOP on {sym}: {r.get('stop_reason')}")
  622|                     break
  623|             report["staged_expansion"] = {
  624|                 "decision": "DIVERGENT_EXPAND_MAJORS",
  625|                 "primary_identical": False,
  626|                 "expanded": expanded,
  627|             }
  628| 
  629|     # Write artifacts
  630|     _OUT.mkdir(parents=True, exist_ok=True)
  631|     stem = f"pit_phaseA_gateon_ab-{_DATE}"
  632|     json_path = _OUT / f"{stem}.json"
  633|     md_path = _OUT / f"{stem}.md"
  634|     json_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
  635|     md_path.write_text(_to_md(report), encoding="utf-8")
  636|     print(f"\nArtifacts → {json_path.relative_to(_ROOT)} , {md_path.relative_to(_ROOT)}")
  637| 
  638|     if primary.get("stop"):
  639|         return 2
  640|     return 0

### scripts.analysis.pit_swing_gateon_ab:run_instrument  (scripts/analysis/pit_swing_gateon_ab.py:369-519)
  369| def run_instrument(
  370|     instrument: str,
  371|     *,
  372|     do_pc2: bool = True,
  373|     do_gateoff: bool = True,
  374|     isolation_limit: int = 8000,
  375| ) -> dict:
  376|     csv_path = _ROOT / "data" / f"{instrument}_M15.csv"
  377|     if not csv_path.exists():
  378|         return {"instrument": instrument, "status": "NOT_MEASURABLE", "reason": "no csv"}
  379| 
  380|     result: dict[str, Any] = {
  381|         "instrument": instrument,
  382|         "status": "RUNNING",
  383|         "stop": False,
  384|         "stop_reason": None,
  385|     }
  386| 
  387|     # 1. Corpus parity
  388|     parity = prove_corpus_parity(csv_path)
  389|     result["corpus_parity"] = parity
  390|     print(f"  [{instrument}] corpus n={parity['n_rows']} sha256={parity['sha256'][:12]}…")
  391| 
  392|     # 2. Intervention isolation
  393|     print(f"  [{instrument}] INTERVENTION_ISOLATION…")
  394|     isolation = prove_intervention_isolation(csv_path, limit=isolation_limit)
  395|     result["intervention_isolation"] = isolation
  396|     if not isolation["pass"]:
  397|         result["status"] = "STOP"
  398|         result["stop"] = True
  399|         result["stop_reason"] = "INTERVENTION_ISOLATION_FAIL"
  400|         print(f"  [{instrument}] STOP: isolation FAIL — {isolation.get('reason') or isolation.get('other_28_column_failures')}")
  401|         return result
  402|     print(f"  [{instrument}] isolation PASS (bars={isolation['bars']})")
  403| 
  404|     # 3. PC-1
  405|     print(f"  [{instrument}] PC-1 local CRT channel…")
  406|     pc1 = prove_pc1_local_channel(csv_path)
  407|     result["pc1"] = pc1
  408|     if not pc1["pass"]:
  409|         result["status"] = "STOP"
  410|         result["stop"] = True
  411|         result["stop_reason"] = "PC1_FAIL"
  412|         print(f"  [{instrument}] STOP: PC-1 FAIL")
  413|         return result
  414|     print(f"  [{instrument}] PC-1 PASS (moved {pc1['bars_score_moved']}/{pc1['bars_checked']})")
  415| 
  416|     # 4. PC-2 end-to-end sensitivity (gate-ON)
  417|     pc2_sensitivity_ok = None
  418|     if do_pc2:
  419|         print(f"  [{instrument}] PC-2 strong intervention (gate-ON)…")
  420|         base_dir = _RESULTS / instrument / "pc2_baseline"
  421|         strong_dir = _RESULTS / instrument / "pc2_strong"
  422|         try:
  423|             m_base = _run_backtest(instrument, str(csv_path), base_dir, "pc2_baseline", FeaturePipeline, "1")
  424|             m_strong = _run_backtest(instrument, str(csv_path), strong_dir, "pc2_strong", StrongInterventionPipeline, "1")
  425|             led_b = _load_ledger(base_dir, instrument)
  426|             led_s = _load_ledger(strong_dir, instrument)
  427|             diff_pc2 = _ledger_diff(led_b, led_s)
  428|             # Also accept metric divergence as sensitivity
  429|             metrics_differ = any(
  430|                 m_base.get(k) != m_strong.get(k)
  431|                 for k in ("approved_trades", "funnel_execution", "funnel_retest", "profit_factor")
  432|             )
  433|             pc2_sensitivity_ok = (not diff_pc2["identical"]) or metrics_differ
  434|             result["pc2"] = {
  435|                 "pass_as_sensitivity": pc2_sensitivity_ok,
  436|                 "baseline": m_base,
  437|                 "strong": m_strong,
  438|                 "ledger_diff": diff_pc2,
  439|                 "note": (
  440|                     "PC-2 failure is a REPORTED SENSITIVITY LIMITATION, not harness failure"
  441|                     if not pc2_sensitivity_ok else
  442|                     "PC-2: strong intervention moved at least one ledger/decision observable"
  443|                 ),
  444|             }
  445|             print(f"  [{instrument}] PC-2 sensitivity={'OK' if pc2_sensitivity_ok else 'LIMITATION'} "
  446|                   f"trades {m_base['approved_trades']}→{m_strong['approved_trades']} "
  447|                   f"overlap={diff_pc2['overlap_pct']}%")
  448|         except Exception as exc:
  449|             result["pc2"] = {
  450|                 "pass_as_sensitivity": False,
  451|                 "error": str(exc),
  452|                 "traceback": traceback.format_exc()[-1500:],
  453|                 "note": "PC-2 errored — treated as sensitivity limitation, not STOP",
  454|             }
  455|             pc2_sensitivity_ok = False
  456|             print(f"  [{instrument}] PC-2 ERROR (sensitivity limitation): {exc}")
  457| 
  458|     # 5. Causal A/B gate-ON
  459|     print(f"  [{instrument}] causal A/B gate-ON…")
  460|     centered_dir = _RESULTS / instrument / "gateon_centered"
  461|     causal_dir = _RESULTS / instrument / "gateon_causal"
  462|     m_c = _run_backtest(instrument, str(csv_path), centered_dir, "gateon_centered", FeaturePipeline, "1")
  463|     m_a = _run_backtest(instrument, str(csv_path), causal_dir, "gateon_causal", CausalStructurePipeline, "1")
  464| 
  465|     # Corpus parity of candle counts across arms
  466|     if m_c["candles"] != m_a["candles"]:
  467|         result["status"] = "STOP"
  468|         result["stop"] = True
  469|         result["stop_reason"] = "CORPUS_PARITY_FAIL"
  470|         result["gateon_ab"] = {"centered": m_c, "causal": m_a}
  471|         print(f"  [{instrument}] STOP: candle count mismatch {m_c['candles']} vs {m_a['candles']}")
  472|         return result
  473| 
  474|     led_c = _load_ledger(centered_dir, instrument)
  475|     led_a = _load_ledger(causal_dir, instrument)
  476|     diff = _ledger_diff(led_c, led_a)
  477|     result["gateon_ab"] = {
  478|         "centered": m_c,
  479|         "causal": m_a,
  480|         "ledger_diff": diff,
  481|         "identical": diff["identical"],
  482|     }
  483|     print(f"  [{instrument}] gate-ON A/B trades {m_c['approved_trades']}→{m_a['approved_trades']} "
  484|           f"identical={diff['identical']} overlap={diff['overlap_pct']}% "
  485|           f"+{diff['added']}/-{diff['removed']}")
  486| 
  487|     # 6. Gate-OFF F-029 reconciliation (cheap replay on one instrument)
  488|     if do_gateoff:
  489|         print(f"  [{instrument}] gate-OFF F-029 reconciliation…")
  490|         goff_c_dir = _RESULTS / instrument / "gateoff_centered"
  491|         goff_a_dir = _RESULTS / instrument / "gateoff_causal"
  492|         m_gc = _run_backtest(instrument, str(csv_path), goff_c_dir, "gateoff_centered", FeaturePipeline, "0")
  493|         m_ga = _run_backtest(instrument, str(csv_path), goff_a_dir, "gateoff_causal", CausalStructurePipeline, "0")
  494|         led_gc = _load_ledger(goff_c_dir, instrument)
  495|         led_ga = _load_ledger(goff_a_dir, instrument)
  496|         diff_goff = _ledger_diff(led_gc, led_ga)
  497|         f029_holds = diff_goff["identical"]
  498|         result["gateoff_f029_replay"] = {
  499|             "centered": m_gc,
  500|             "causal": m_ga,
  501|             "ledger_diff": diff_goff,
  502|             "f029_byte_identical": f029_holds,
  503|             "truth_conflict": (not f029_holds),
  504|             "note": (
  505|                 "F-029 refined (scope=gate-OFF trade generation) STANDS"
  506|                 if f029_holds else
  507|                 "TRUTH CONFLICT: gate-OFF ledger diverged — do NOT reverse F-029 in findings; surface conflict"
  508|             ),
  509|         }
  510|         print(f"  [{instrument}] gate-OFF identical={f029_holds} "
  511|               f"trades {m_gc['approved_trades']}→{m_ga['approved_trades']}")
  512|         if not f029_holds:
  513|             result["status"] = "TRUTH_CONFLICT"
  514|             # Do not STOP for expansion, but flag — user instruction: report as TruthConflict
  515|             print(f"  [{instrument}] TRUTH CONFLICT vs F-029 — reported, findings NOT edited")
  516| 
  517|     result["status"] = result.get("status") if result.get("status") in ("TRUTH_CONFLICT",) else "OK"
  518|     result["pc2_sensitivity_ok"] = pc2_sensitivity_ok
  519|     return result

### scripts.analysis.pit_swing_gateon_ab:prove_corpus_parity  (scripts/analysis/pit_swing_gateon_ab.py:117-128)
  117| def prove_corpus_parity(csv_path: Path) -> dict:
  118|     """Hash raw OHLCV corpus — both arms must see the same file."""
  119|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  120|     _c = _corpus_load(csv_path, sequence_check=False)
  121|     h = _c.sha256
  122|     df = _c.frame()
  123|     return {
  124|         "path": str(csv_path).replace("\\", "/"),
  125|         "sha256": h,
  126|         "n_rows": len(df),
  127|         "n_cols": len(df.columns),
  128|     }

### scripts.analysis.pit_swing_gateon_ab:prove_intervention_isolation  (scripts/analysis/pit_swing_gateon_ab.py:131-194)
  131| def prove_intervention_isolation(csv_path: Path, limit: int = 8000) -> dict:
  132|     """Assert only the 10 contaminated columns change under causal intervention."""
  133|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  134|     df = _corpus_load(csv_path, sequence_check=False).frame()
  135|     df.columns = [c.strip().lower() for c in df.columns]
  136|     if limit and limit > 0:
  137|         df = df.head(limit).copy()
  138| 
  139|     base = FeaturePipeline(df.copy())
  140|     df_b, vec_b = base.run()
  141| 
  142|     causal_pipe = CausalStructurePipeline(df.copy())
  143|     df_c, vec_c = causal_pipe.run()
  144| 
  145|     if len(df_b) != len(df_c):
  146|         return {
  147|             "pass": False,
  148|             "reason": f"row count mismatch base={len(df_b)} causal={len(df_c)}",
  149|         }
  150|     if vec_b.shape != vec_c.shape:
  151|         return {
  152|             "pass": False,
  153|             "reason": f"vector shape mismatch {vec_b.shape} vs {vec_c.shape}",
  154|         }
  155| 
  156|     other_cols = [c for c in CANONICAL_FEATURES if c not in CONTAMINATED_10]
  157|     invariant_fail = []
  158|     for col in other_cols:
  159|         a = df_b[col].to_numpy(dtype=float)
  160|         b = df_c[col].to_numpy(dtype=float)
  161|         both_nan = np.isnan(a) & np.isnan(b)
  162|         differ = (~both_nan) & (np.isnan(a) | np.isnan(b) | (np.abs(a - b) > _TOL))
  163|         if differ.any():
  164|             invariant_fail.append({"col": col, "n_differ": int(differ.sum())})
  165| 
  166|     changed_ok = []
  167|     changed_unexpected = []
  168|     for col in CONTAMINATED_10:
  169|         a = df_b[col].to_numpy(dtype=float)
  170|         b = df_c[col].to_numpy(dtype=float)
  171|         both_nan = np.isnan(a) & np.isnan(b)
  172|         differ = (~both_nan) & (np.isnan(a) | np.isnan(b) | (np.abs(a - b) > _TOL))
  173|         n_diff = int(differ.sum())
  174|         changed_ok.append({"col": col, "n_differ": n_diff, "differ_rate": n_diff / len(a)})
  175|         # no "unexpected" — all 10 are allowed to change
  176| 
  177|     # Vector-level: columns outside contaminated indices must match
  178|     contam_idx = [list(CANONICAL_FEATURES).index(c) for c in CONTAMINATED_10]
  179|     other_idx = [i for i in range(len(CANONICAL_FEATURES)) if i not in contam_idx]
  180|     vec_other_diff = int(np.sum(np.abs(vec_b[:, other_idx] - vec_c[:, other_idx]) > _TOL))
  181| 
  182|     passed = (not invariant_fail) and vec_other_diff == 0
  183|     return {
  184|         "pass": passed,
  185|         "bars": len(df_b),
  186|         "other_28_column_failures": invariant_fail,
  187|         "contaminated_10_diffs": changed_ok,
  188|         "vector_other_cell_diffs": vec_other_diff,
  189|         "note": (
  190|             "The 10 columns are a DEPENDENCY GRAPH, not independent variables. "
  191|             "Measured effect = TOTAL effect of switching production structure graph "
  192|             "from centered to causal. No feature-level attribution claimed."
  193|         ),
  194|     }

### scripts.analysis.pit_swing_gateon_ab:prove_pc1_local_channel  (scripts/analysis/pit_swing_gateon_ab.py:197-248)
  197| def prove_pc1_local_channel(csv_path: Path, limit: int = 5000) -> dict:
  198|     """Force sweep_detected/double_sweep perturbation → assert CRT scores change."""
  199|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  200|     df = _corpus_load(csv_path, sequence_check=False).frame()
  201|     df.columns = [c.strip().lower() for c in df.columns]
  202|     if limit:
  203|         df = df.head(limit).copy()
  204|     feat, _ = FeaturePipeline(df).run()
  205| 
  206|     moved = 0
  207|     checked = 0
  208|     # Take bars where sweep_detected is currently False — force True
  209|     for i in range(min(len(feat), 2000)):
  210|         row = feat.iloc[i]
  211|         base = compute_scores(
  212|             body_ratio=float(row["body_ratio"]),
  213|             move=float(row["disp_strength"]),
  214|             atr=float(row["atr"]),
  215|             retest_depth=float(row["retest_depth"]),
  216|             candles_since_sweep=int(row.get("candles_since_sweep", 0)),
  217|             sweep_detected=False,
  218|             double_sweep=False,
  219|         )
  220|         pert = compute_scores(
  221|             body_ratio=float(row["body_ratio"]),
  222|             move=float(row["disp_strength"]),
  223|             atr=float(row["atr"]),
  224|             retest_depth=float(row["retest_depth"]),
  225|             candles_since_sweep=int(row.get("candles_since_sweep", 0)),
  226|             sweep_detected=True,
  227|             double_sweep=True,
  228|         )
  229|         checked += 1
  230|         if abs(pert["sweep"] - base["sweep"]) > _TOL or abs(pert["final"] - base["final"]) > _TOL:
  231|             moved += 1
  232| 
  233|     # Also verify the formula constants: False→0, True+double→1.0
  234|     formula_ok = (
  235|         compute_scores(0.5, 1.0, 0.01, 0.4, 2, False, False)["sweep"] == 0.0
  236|         and compute_scores(0.5, 1.0, 0.01, 0.4, 2, True, True)["sweep"] == 1.0
  237|         and compute_scores(0.5, 1.0, 0.01, 0.4, 2, True, False)["sweep"] == 0.7
  238|     )
  239|     passed = formula_ok and moved == checked and checked > 0
  240|     return {
  241|         "pass": passed,
  242|         "bars_checked": checked,
  243|         "bars_score_moved": moved,
  244|         "move_rate": moved / checked if checked else 0.0,
  245|         "formula_constants_ok": formula_ok,
  246|         "channel": "scoring_engine.compute_scores s_sweep / final",
  247|         "note": "PC-1 failure = channel harness INVALID → STOP",
  248|     }

### scripts.analysis.pit_swing_gateon_ab:_run_backtest  (scripts/analysis/pit_swing_gateon_ab.py:260-326)
  260| def _run_backtest(
  261|     instrument: str,
  262|     csv_path: str,
  263|     output_dir: Path,
  264|     label: str,
  265|     pipeline_cls,
  266|     engine_gate: str,
  267| ) -> dict:
  268|     """Run one BacktestRunner with FeaturePipeline monkeypatched to pipeline_cls."""
  269|     import features.feature_pipeline as fp_mod
  270|     import runtime.backtest_v2 as bt
  271| 
  272|     # Patch BOTH module-level names: BacktestRunner re-imports locally from
  273|     # features.feature_pipeline (backtest_v2.py:1644), while run_backtest uses
  274|     # the module-level backtest_v2.FeaturePipeline (line 60 / 2846).
  275|     prev_fp = fp_mod.FeaturePipeline
  276|     prev_bt = getattr(bt, "FeaturePipeline", None)
  277|     fp_mod.FeaturePipeline = pipeline_cls
  278|     bt.FeaturePipeline = pipeline_cls
  279| 
  280|     prev_gate = os.environ.get("BACKTEST_ENGINE_GATE")
  281|     os.environ["BACKTEST_ENGINE_GATE"] = engine_gate
  282| 
  283|     try:
  284|         from runtime.backtest_v2 import BacktestRunner, BacktestConfig, CandleLoader, MultiInstrumentRunner
  285| 
  286|         crt_cfg, prod_version = _load_crt_cfg(instrument)
  287|         cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  288|         cfg.instrument = instrument
  289|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
  290| 
  291|         output_dir.mkdir(parents=True, exist_ok=True)
  292|         loader = CandleLoader(csv_path, instrument)
  293|         runner = BacktestRunner(
  294|             cfg, csv_path=csv_path,
  295|             overrides={"diagnostic": label, "instrument": instrument, "pit_arm": label},
  296|         )
  297|         t0 = time.time()
  298|         m = runner.run(loader.stream(), loader.count(), str(output_dir))
  299|         elapsed = time.time() - t0
  300|         fc = m.funnel_counts or {}
  301|         return {
  302|             "label": label,
  303|             "instrument": instrument,
  304|             "engine_gate": engine_gate,
  305|             "pipeline_mode": getattr(pipeline_cls, "_mode", pipeline_cls.__name__),
  306|             "prod_version": prod_version,
  307|             "approved_trades": int(m.approved_trades),
  308|             "win_rate": round(float(m.win_rate), 4),
  309|             "expectancy_rr": round(float(m.avg_rr_net), 4),
  310|             "profit_factor": round(float(m.profit_factor), 4),
  311|             "total_return_pct": round(float(m.total_return_pct), 6),
  312|             "max_drawdown_pct": round(float(m.max_drawdown_pct), 6),
  313|             "funnel_execution": int(fc.get("EXECUTION", 0)),
  314|             "funnel_retest": int(fc.get("RETEST", 0)),
  315|             "candles": int(loader.count()),
  316|             "elapsed_s": round(elapsed, 1),
  317|             "output_dir": str(output_dir).replace("\\", "/"),
  318|         }
  319|     finally:
  320|         fp_mod.FeaturePipeline = prev_fp
  321|         if prev_bt is not None:
  322|             bt.FeaturePipeline = prev_bt
  323|         if prev_gate is None:
  324|             os.environ.pop("BACKTEST_ENGINE_GATE", None)
  325|         else:
  326|             os.environ["BACKTEST_ENGINE_GATE"] = prev_gate

### scripts.analysis.pit_swing_gateon_ab:_load_ledger  (scripts/analysis/pit_swing_gateon_ab.py:329-336)
  329| def _load_ledger(out_dir: Path, instrument: str) -> list[dict]:
  330|     hits = list(out_dir.rglob(f"{instrument}_trades.csv"))
  331|     if not hits:
  332|         hits = list(out_dir.rglob("*_trades.csv"))
  333|     if not hits:
  334|         return []
  335|     with open(hits[0], newline="", encoding="utf-8") as fh:
  336|         return list(csv.DictReader(fh))
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.pit_swing_blast_radius:probe_A_value_level  scripts/analysis/pit_swing_blast_radius.py:225  `def probe_A_value_level(symbol: str, limit: int) -> dict:`
- scripts.analysis.pit_swing_gateon_ab:_to_md  scripts/analysis/pit_swing_gateon_ab.py:643  `def _to_md(rep: dict) -> str:`
- scripts.analysis.pit_swing_gateon_ab:_ledger_diff  scripts/analysis/pit_swing_gateon_ab.py:348  `def _ledger_diff(a: list[dict], b: list[dict]) -> dict:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- engines.scoring_engine:compute_scores  src/engines/scoring_engine.py:19  `def compute_scores(`  - Canonical CRT scoring function.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
TRIVIAL (omitted, <= 4 lines): _load_crt_cfg

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0177 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0177 (tier D) - root scripts.analysis.query_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> discover_projections -> select_projections -> admissible -> _bar_matrix_parquet_ok -> _projection_verified -> _read_parquet_glob -> assert_view_lineage
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.query_trace:main  (scripts/analysis/query_trace.py:379-441)
  379| def main(argv: list[str] | None = None) -> int:
  380|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  381|     ap.add_argument(
  382|         "--family",
  383|         action="append",
  384|         dest="families",
  385|         choices=sorted(FAMILY_GLOBS),
  386|         help="Family to open (repeatable). Default: all with an existing projection.",
  387|     )
  388|     ap.add_argument("--list", action="store_true", help="List families and projection paths.")
  389|     ap.add_argument("--sql", help="Run one ad-hoc SQL query against the open views and exit.")
  390|     ap.add_argument(
  391|         "--run-dir",
  392|         help="Scope every family to projections under this directory (ONE emit). "
  393|              "Required whenever a family matches projections from more than one run.",
  394|     )
  395|     args = ap.parse_args(argv)
  396| 
  397|     discovered = discover_projections(args.families, run_dir=args.run_dir)
  398|     if args.list:
  399|         if not discovered:
  400|             print("no projections found for the requested families")
  401|             print("build with: python scripts/maintenance/jsonl_to_parquet.py --glob ...")
  402|             return 1
  403|         for fam, paths in discovered.items():
  404|             print(f"{fam}:")
  405|             for p in paths:
  406|                 kind = "dir" if p.is_dir() else "file"
  407|                 print(f"  [{kind}] {p.relative_to(ROOT).as_posix()}")
  408|         return 0
  409| 
  410|     if not discovered:
  411|         print("no projections found — run jsonl_to_parquet.py first, or pass --list")
  412|         return 1
  413| 
  414|     if not duckdb_available():
  415|         print("duckdb is not installed — install it with `pip install tradelatest[parquet]`.")
  416|         return 2
  417| 
  418|     # One view per family, chosen fail-closed: ambiguity across emits and unverified
  419|     # projections are refusals, not notes. Multi-file UNION stays out of scope here.
  420|     selected = select_projections(discovered, run_dir_scoped=args.run_dir is not None)
  421|     if not selected:
  422|         print("no admissible projections — see REFUSED lines above")
  423|         return 1
  424|     for fam, path in selected.items():
  425|         print(f"view {fam}: {path.relative_to(ROOT).as_posix()}")
  426|     table_globs = {fam: _read_parquet_glob(p) for fam, p in selected.items()}
  427| 
  428|     # check_lineage=False: this CLI runs its OWN richer, family-aware check right below
  429|     # (bar_matrix's sidecar-manifest lineage, which the generic library check cannot see).
  430|     # Leaving the default True here would raise `open_views`'s RuntimeError-based
  431|     # LineageConflictError before this CLI's SystemExit-based one ever got a chance to run.
  432|     con = open_views(table_globs, read_only=True, check_lineage=False)
  433|     assert_view_lineage(con, selected)
  434| 
  435|     if args.sql:
  436|         con.execute(args.sql).df().to_string(sys.stdout)
  437|         print()
  438|         return 0
  439| 
  440|     _default_report(con, list(table_globs))
  441|     return 0

### scripts.analysis.query_trace:discover_projections  (scripts/analysis/query_trace.py:178-221)
  178| def discover_projections(
  179|     families: list[str] | None = None,
  180|     *,
  181|     run_dir: "str | Path | None" = None,
  182| ) -> dict[str, list[Path]]:
  183|     """Return family -> existing projection paths (files or partitioned dirs).
  184| 
  185|     *run_dir* restricts every family to projections under that directory, so all views come
  186|     from ONE emit. Without it a family may resolve to several runs; resolving that ambiguity
  187|     is the caller's job (see `select_projections`), never this function's.
  188|     """
  189|     wanted = list(FAMILY_GLOBS) if families is None else list(families)
  190|     scope = None
  191|     if run_dir is not None:
  192|         scope = Path(run_dir)
  193|         if not scope.is_absolute():
  194|             scope = ROOT / scope
  195|         scope = scope.resolve()
  196|         if not scope.is_dir():
  197|             raise SystemExit(f"--run-dir is not a directory: {run_dir}")
  198|     found: dict[str, list[Path]] = {}
  199|     for fam in wanted:
  200|         if fam not in FAMILY_GLOBS:
  201|             raise SystemExit(
  202|                 f"unknown family {fam!r}; choose from: {', '.join(FAMILY_GLOBS)}"
  203|             )
  204|         paths: list[Path] = []
  205|         for pattern in FAMILY_GLOBS[fam]:
  206|             for hit in _glob.glob(str(ROOT / pattern), recursive=True):
  207|                 p = Path(hit)
  208|                 if scope is not None and not p.resolve().is_relative_to(scope):
  209|                     continue
  210|                 # Exclude non-events-population files from the `events` view (GT-3).
  211|                 if p.name.startswith(NON_EVENTS_FAMILY_PREFIXES):
  212|                     continue
  213|                 # glob may hit part-0.parquet inside a partitioned dir; keep the
  214|                 # projection root (the *.parquet file OR the *.parquet directory).
  215|                 if p.is_file() and p.parent.name.endswith(".parquet"):
  216|                     p = p.parent
  217|                 if p.name.endswith(".parquet") and p not in paths:
  218|                     paths.append(p)
  219|         if paths:
  220|             found[fam] = sorted(paths)
  221|     return found

### scripts.analysis.query_trace:select_projections  (scripts/analysis/query_trace.py:228-261)
  228| def select_projections(
  229|     discovered: dict[str, list[Path]], *, run_dir_scoped: bool
  230| ) -> dict[str, Path]:
  231|     """Resolve each family to exactly ONE admissible projection, or fail closed.
  232| 
  233|     Two refusals, both deliberate:
  234|       * ambiguity  -- >1 projection and no --run-dir: refuse rather than bind paths[0],
  235|         which would silently pair two different runs across views.
  236|       * unproven   -- a projection whose manifest does not attest a passing round-trip
  237|         (or, for bar_matrix, whose run manifest says the writer was skipped).
  238|     """
  239|     chosen: dict[str, Path] = {}
  240|     for fam, paths in sorted(discovered.items()):
  241|         ok_paths, rejected = [], []
  242|         for p in paths:
  243|             good, why = admissible(fam, p)
  244|             (ok_paths if good else rejected).append((p, why))
  245|         for p, why in rejected:
  246|             print(f"REFUSED {fam}: {p.relative_to(ROOT).as_posix()} -- {why}")
  247|         if not ok_paths:
  248|             continue
  249|         if len(ok_paths) > 1 and not run_dir_scoped:
  250|             listing = "\n".join(
  251|                 f"    {p.relative_to(ROOT).as_posix()}" for p, _ in ok_paths
  252|             )
  253|             raise AmbiguousRunError(
  254|                 f"family {fam!r} resolves to {len(ok_paths)} projections from different "
  255|                 f"emits:\n{listing}\n"
  256|                 "  Views from different runs do not join on (run_id, bar_index) -- the join "
  257|                 "would return 0 rows without saying so.\n"
  258|                 "  Re-run with --run-dir <one emit directory>."
  259|             )
  260|         chosen[fam] = ok_paths[0][0]
  261|     return chosen

### scripts.analysis.query_trace:_bar_matrix_parquet_ok  (scripts/analysis/query_trace.py:111-131)
  111| def _bar_matrix_parquet_ok(projection: Path) -> "tuple[bool, str]":
  112|     """(admissible, reason) for a `bar_matrix.parquet`.
  113| 
  114|     `build_bar_matrix.py` treats CSV as canonical and `to_parquet` as optional: a missing
  115|     engine records `parquet_written: false` and keeps going. Reporting such a directory as a
  116|     DuckDB-ready family would present a skipped write as a completed one.
  117|     """
  118|     manifest = projection.parent / "manifest.json"
  119|     if not manifest.exists():
  120|         return False, f"no manifest.json beside {projection.name}"
  121|     try:
  122|         data = json.loads(manifest.read_text(encoding="utf-8"))
  123|     except (OSError, json.JSONDecodeError) as exc:
  124|         return False, f"unreadable manifest.json: {exc}"
  125|     flag, reason_key = _WRITTEN_FLAG.get(
  126|         projection.name, ("parquet_written", "parquet_skipped_reason")
  127|     )
  128|     if data.get(flag) is not True:
  129|         reason = data.get(reason_key, f"{flag} is not true")
  130|         return False, f"CSV is canonical here; {projection.name} not written ({reason})"
  131|     return True, ""

### scripts.analysis.query_trace:_projection_verified  (scripts/analysis/query_trace.py:134-160)
  134| def _projection_verified(projection: Path) -> "tuple[bool, str]":
  135|     """(admissible, reason) for a JSONL-derived projection, read from its manifest.
  136| 
  137|     A projection whose round-trip FAILED is still fully readable on disk, so refusing it here
  138|     is what keeps a failed check from being indistinguishable from a passed one. Manifests
  139|     written before MANIFEST_VERSION 1.1 carry no `verified` block at all; those are reported
  140|     as unverified rather than assumed good.
  141|     """
  142|     manifest = Path(str(projection) + ".manifest.json")
  143|     if not manifest.exists():
  144|         return False, f"no projection manifest beside {projection.name}"
  145|     try:
  146|         data = json.loads(manifest.read_text(encoding="utf-8"))
  147|     except (OSError, json.JSONDecodeError) as exc:
  148|         return False, f"unreadable projection manifest: {exc}"
  149|     verified = data.get("verified")
  150|     if verified is None:
  151|         return False, (
  152|             "manifest carries no `verified` block -- rebuild with "
  153|             "`jsonl_to_parquet.py --verify`"
  154|         )
  155|     if not verified.get("ok"):
  156|         return False, (
  157|             f"round-trip FAILED ({verified.get('mismatches')} mismatches) -- "
  158|             "JSONL is the system of record; discard this projection"
  159|         )
  160|     return True, ""

### scripts.analysis.query_trace:_read_parquet_glob  (scripts/analysis/query_trace.py:170-175)
  170| def _read_parquet_glob(projection: Path) -> str:
  171|     """DuckDB read_parquet argument for a single-file or partitioned projection."""
  172|     if projection.is_dir():
  173|         # Hive-style partitions: <name>.parquet/<key>=<value>/part-0.parquet
  174|         return (projection / "**" / "*.parquet").as_posix()
  175|     return projection.as_posix()

### scripts.analysis.query_trace:assert_view_lineage  (scripts/analysis/query_trace.py:289-330)
  289| def assert_view_lineage(con, selected: dict[str, Path]) -> dict:
  290|     """Read run_id / corpus_sha256 straight OUT OF the opened views and refuse to proceed
  291|     if they disagree. This is what makes lineage a CHECKED invariant rather than a
  292|     convention `--run-dir` merely encourages: it does not trust the directory name or the
  293|     caller's scoping -- it reads the columns every view actually carries.
  294| 
  295|     Two views can each be internally consistent (one run_id, one corpus_sha256) and still
  296|     have been opened from DIFFERENT emits if `--run-dir` was not scoped tightly enough, or
  297|     if a family's glob ever matches a directory holding more than one run (something
  298|     `select_projections`'s path-level ambiguity check cannot see, because it operates on
  299|     paths, not on the data inside them). This function is the check that operates on the
  300|     data.
  301| 
  302|     STORY-43.2: the generic per-view read + the conflict-detection algorithm now live in
  303|     `utils.duckdb_query` (`read_view_lineage` / `check_lineage_conflicts`) so every
  304|     `open_views` caller shares ONE definition of "is this a lineage conflict" -- not just
  305|     this CLI. This function is now a thin wrapper: it adds the one thing the generic library
  306|     version cannot know -- `bar_matrix`'s lineage lives in a sidecar `manifest.json`, not in
  307|     Parquet columns -- then delegates the actual conflict check, and re-raises the library's
  308|     `RuntimeError`-based `LineageConflictError` as THIS module's `SystemExit`-based one (same
  309|     message) so every existing caller/test of this CLI is unaffected.
  310| 
  311|     Returns a lineage report `{fam: {"run_ids": [...], "corpus_shas": [...],
  312|     "attributable": bool}}`. Raises `LineageConflictError` (refuses to proceed) when:
  313|       * any single view spans MORE THAN ONE run_id or corpus_sha256 (a directory that
  314|         turned out to hold two runs);
  315|       * two ATTRIBUTABLE views disagree on run_id or corpus_sha256.
  316|     A view carrying neither column (`events`, `crt_telemetry` today) is UNATTRIBUTABLE --
  317|     reported by name, never silently treated as compatible with the attributable views.
  318|     """
  319|     report: dict[str, dict] = {}
  320|     for fam, path in selected.items():
  321|         if fam in _NON_PROJECTION_FAMILIES:
  322|             report[fam] = _bar_matrix_lineage(path)
  323|         else:
  324|             report[fam] = _lib_read_view_lineage(con, fam)
  325| 
  326|     try:
  327|         _lib_check_lineage_conflicts(report, verbose=True)
  328|     except _LibLineageConflictError as exc:
  329|         raise LineageConflictError(str(exc)) from exc
  330|     return report
STUBS (callees outside this flow - signature + first docstring line only)
- utils.duckdb_query:duckdb_available  src/utils/duckdb_query.py:91  `def duckdb_available() -> bool:`  - True when duckdb imported. Callers degrade or skip when False.
- utils.duckdb_query:open_views  src/utils/duckdb_query.py:370  `def open_views(`  - Open an in-memory DuckDB connection with one VIEW per name→glob entry.
- scripts.analysis.query_trace:_default_report  scripts/analysis/query_trace.py:333  `def _default_report(con, families: list[str]) -> None:`
- scripts.analysis.query_trace:_bar_matrix_lineage  scripts/analysis/query_trace.py:268  `def _bar_matrix_lineage(projection: Path) -> dict:`  - corpus_sha256 for a bar_matrix view, read from its sibling run manifest.
- utils.duckdb_query:read_view_lineage  src/utils/duckdb_query.py:260  `def read_view_lineage(con: Any, view_name: str) -> dict:`  - Read `run_id`/`corpus_sha256` straight out of one already-open view's DATA (never
- utils.duckdb_query:check_lineage_conflicts  src/utils/duckdb_query.py:292  `def check_lineage_conflicts(report: dict[str, dict], *, verbose: bool = False) -> dict:`  - Refuse-or-pass over an ALREADY-BUILT `{name: lineage_record}` report (each record
TRIVIAL (omitted, <= 4 lines): admissible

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


============================== PACKET D-0178 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0178 (tier D) - root scripts.analysis.reachability_validation_report:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_evidence -> _load -> _active_config -> _render_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.reachability_validation_report:main  (scripts/analysis/reachability_validation_report.py:86-94)
   86| def main() -> int:
   87|     ev = build_evidence()
   88|     _OUT.mkdir(parents=True, exist_ok=True)
   89|     (_OUT / "reachability_validation.json").write_text(json.dumps(ev, indent=2) + "\n", encoding="utf-8")
   90|     (_OUT / "reachability_validation.md").write_text(_render_md(ev), encoding="utf-8")
   91|     print(f"L2 evidence → reports/reachability_validation.{{json,md}}")
   92|     print(f"  active_version={ev['active_version']} dead={ev['dead_count']} "
   93|           f"verdicts={ev['verdict_counts']}")
   94|     return 0

### scripts.analysis.reachability_validation_report:build_evidence  (scripts/analysis/reachability_validation_report.py:48-67)
   48| def build_evidence() -> dict:
   49|     cr = _load(Path(__file__).with_name("config_reachability.py"), "config_reachability")
   50|     report = cr.build_report()
   51|     summary = cr.build_summary(report)
   52|     cfg = _active_config()
   53|     er = cfg["engine_runner"]
   54|     return {
   55|         "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
   56|         "active_version": report["active_version"],
   57|         "verdict_counts": summary["verdict_counts"],
   58|         "dead_count": len(summary["dead_keys"]),
   59|         "tooling_only_keys": summary["tooling_only_keys"],
   60|         "runtime_flags_verified": {
   61|             "bitnet_enabled": cfg["crt_engine"]["use_bitnet"],
   62|             "feature_cluster_similarity_mode": er["feature_cluster_similarity_mode"],
   63|             "registry_file": er["feature_cluster_similarity_registry_path"],
   64|             "rr_fusion_active": er["rr_fusion"]["enabled"],
   65|         },
   66|         "guard_suite": _GUARD_SUITE,   # observation: the guards that certify this state
   67|     }

### scripts.analysis.reachability_validation_report:_render_md  (scripts/analysis/reachability_validation_report.py:70-83)
   70| def _render_md(ev: dict) -> str:
   71|     flags = "".join(f"| `{k}` | `{v}` |\n" for k, v in ev["runtime_flags_verified"].items())
   72|     counts = "".join(f"| {k} | {v} |\n" for k, v in ev["verdict_counts"].items())
   73|     guards = "".join(f"- `{g}`\n" for g in ev["guard_suite"])
   74|     return (
   75|         f"# Reachability Validation — Evidence (L2, observational)\n\n"
   76|         f"> Generated `{ev['generated_at']}` · ACTIVE_VERSION = `{ev['active_version']}` · "
   77|         f"branch-scoped (§4.0). Regenerate: `python scripts/analysis/reachability_validation_report.py`.\n"
   78|         f"> **Authority: OBSERVATIONAL.** Pass/fail is NOT stored here — run `guard_suite` in CI.\n\n"
   79|         f"## Verdict counts\n\n| Verdict | Count |\n|---|---|\n{counts}\n"
   80|         f"**DEAD count:** {ev['dead_count']} (must be 0 — gated by `tests/test_config_reachability.py`).\n\n"
   81|         f"## Runtime flags verified (vs ACTIVE_VERSION config)\n\n| Flag | Value |\n|---|---|\n{flags}\n"
   82|         f"## Certifying guard suite (observation)\n\n{guards}"
   83|     )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.llm_logger:LLMStructuredLogger.build_summary  src/utils/llm_logger.py:415  `def build_summary(self) -> None:`  - Compute summary stats from all logged data. Called inside export().
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
TRIVIAL (omitted, <= 4 lines): _load, _active_config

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


============================== PACKET D-0181 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0181 (tier D) - root scripts.analysis.research_dag_provenance:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_payload -> _git_tracked -> load_ground_truth -> _jsonl -> _read -> _findings_doc_fields -> build_decisions
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.research_dag_provenance:main  (scripts/analysis/research_dag_provenance.py:688-724)
  688| def main() -> int:
  689|     ap = argparse.ArgumentParser(description="Research provenance DAG extractor (read-only).")
  690|     ap.add_argument("--date", default=_date.today().isoformat(),
  691|                     help="Artifact date; dated files are immutable and this is the payload's "
  692|                          "only clock (so two runs on the same date are byte-identical)")
  693|     ap.add_argument("--json", metavar="PATH", help="Override the dated artifact path")
  694|     ap.add_argument("--no-pointer", action="store_true", help="Skip the LATEST pointer write")
  695|     ap.add_argument("--quiet", action="store_true")
  696|     a = ap.parse_args()
  697| 
  698|     payload, nodes, edges = build_payload(a.date)
  699|     body = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
  700|     out = Path(a.json) if a.json else OUT_DIR / ("research_dag_provenance-%s.json" % a.date)
  701|     out.write_text(body, encoding="utf-8")
  702|     sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
  703| 
  704|     roll = payload["rollup"]
  705|     if not a.no_pointer:
  706|         OUT_LATEST_PTR.write_text(json.dumps({
  707|             "path": str(out.relative_to(ROOT)).replace("\\", "/"),
  708|             "generated_for_date": a.date, "payload_sha256": sha,
  709|             "decisions": roll["totals"]["decisions"], "edges": roll["totals"]["edges"],
  710|             "pct": roll["totals"]["pct"],
  711|         }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  712| 
  713|     if not a.quiet:
  714|         t = roll["totals"]
  715|         print("decisions=%d edges=%d conservation=%s" % (
  716|             t["decisions"], t["edges"], t["conservation_ok"]))
  717|         print("OVERALL  EXPLICIT %.2f%%  INFERRED %.2f%%  UNKNOWN %.2f%%" % (
  718|             t["pct"]["EXPLICIT"], t["pct"]["INFERRED"], t["pct"]["UNKNOWN"]))
  719|         for s in SLOTS:
  720|             p = roll["per_slot"][s]["pct"]
  721|             print("  %-34s E %6.2f%%  I %6.2f%%  U %6.2f%%" % (
  722|                 s, p["EXPLICIT"], p["INFERRED"], p["UNKNOWN"]))
  723|         print("wrote %s  sha256=%s" % (out.relative_to(ROOT), sha[:16]))
  724|     return 0

### scripts.analysis.research_dag_provenance:build_payload  (scripts/analysis/research_dag_provenance.py:643-685)
  643| def build_payload(date_str: str) -> tuple[dict, list[dict], list[dict]]:
  644|     tracked = _git_tracked()
  645|     gt = load_ground_truth()
  646|     nodes = build_decisions(gt)
  647|     edges = [e for n in nodes for e in classify(n, gt, tracked)]
  648|     roll = rollup(nodes, edges, gt, tracked)
  649| 
  650|     hot = _read(SRC_HOT_LOG)
  651|     loose_re = re.compile(r"^.{0,4}SESSION LOG ENTRY.*$", re.M)
  652|     corpus_files = [SRC_HOT_LOG] + sorted(SRC_LOG_ARCHIVE.glob("session-log-*.md"))
  653|     loose_total = sum(len(loose_re.findall(_read(p))) for p in corpus_files)
  654|     parsed = sum(1 for n in nodes if n["type"] == "DECISION_SESSION")
  655|     marker_forms = {
  656|         "hot_canonical_emoji": len(re.findall("^\U0001F4DD SESSION LOG ENTRY[ \t]*$", hot, re.M)),
  657|         "hot_bare": len(re.findall("^SESSION LOG ENTRY[ \t]*$", hot, re.M)),
  658|         "corpus_markers_loose_scan": loose_total,
  659|         "corpus_entries_parsed": parsed,
  660|         "parse_coverage_pct": round(100.0 * parsed / loose_total, 2) if loose_total else 0.0,
  661|         "unparsed": loose_total - parsed,
  662|         "note": "rotate_session_log.py:_MARKER_RE recognises only the emoji / '??' forms; the "
  663|                 "bare form is invisible to it. Reported, not fixed (separate authorized turn). "
  664|                 "`unparsed` is the shortfall between a loose marker scan and strict entry "
  665|                 "parsing - reported so any dropped decision is visible, never silently absorbed.",
  666|     }
  667| 
  668|     payload = {
  669|         "schema": "research_dag_provenance/1",
  670|         "generated_for_date": date_str,
  671|         "generated_by": "scripts/analysis/research_dag_provenance.py",
  672|         "authority": "research/governance only - grants no production authority (CLAUDE.md 6.5)",
  673|         "doctrine": "GAPS ARE THE RESULT. No edge is backfilled, guessed, or filled from a "
  674|                     "sibling artifact. UNKNOWN means the record does not carry the link.",
  675|         "rule_classes": RULE_CLASS,
  676|         "slots": list(SLOTS),
  677|         "evidence_prefixes": list(EVIDENCE_PREFIXES),
  678|         "eras": [{"start": s, "label": l} for s, l in ERAS],
  679|         "session_log_marker_forms": marker_forms,
  680|         "family_registry_provenance_stance": gt["families_meta"],
  681|         "rollup": roll,
  682|         "nodes": [{k: v for k, v in n.items() if not k.startswith("_")} for n in nodes],
  683|         "edges": edges,
  684|     }
  685|     return payload, nodes, edges

### scripts.analysis.research_dag_provenance:load_ground_truth  (scripts/analysis/research_dag_provenance.py:197-285)
  197| def load_ground_truth() -> dict:
  198|     findings = {r["id"]: r for r in _jsonl(SRC_FINDINGS) if r.get("kind") == "finding"}
  199|     doc_fields = _findings_doc_fields()
  200|     # Which of the doc's Contract:/Family: fields never survive into the GENERATED export.
  201|     exported_keys = set().union(*[set(r) for r in findings.values()]) if findings else set()
  202|     export_gap = sorted(f for f in ("Contract", "Family") if f.lower() not in exported_keys)
  203|     for fid, rec in findings.items():
  204|         extra = doc_fields.get(fid, {})
  205|         rec["contract_present"] = "contract" in extra
  206|         rec["contract"] = extra.get("contract", "UNKNOWN")
  207|         rec["family"] = extra.get("family", "")
  208|     hypotheses = {r["id"]: r for r in _jsonl(SRC_HYPOTHESES) if r.get("id")}
  209| 
  210|     fam = json.loads(_read(SRC_FAMILIES))
  211|     finding_to_family: dict[str, list[str]] = defaultdict(list)
  212|     for f in fam.get("families", []):
  213|         for layer, cell in (f.get("cells") or {}).items():
  214|             for claim in cell.get("claims") or []:
  215|                 finding_to_family[claim].append(f"{f['family_id']}.{layer}")
  216| 
  217|     finding_to_hyp: dict[str, list[str]] = defaultdict(list)
  218|     for hid, h in hypotheses.items():
  219|         for fid in h.get("findings") or []:
  220|             finding_to_hyp[fid].append(hid)
  221| 
  222|     contracts = {p.stem: str(p.relative_to(ROOT)).replace("\\", "/")
  223|                  for p in SRC_MC_DIR.rglob("*.json") if p.stem.startswith(("MC-", "MP-"))}
  224|     # Profile files are named crypto_majors.v1.json etc.; their MP-* id lives inside.
  225|     for p in SRC_MC_DIR.glob("*.json"):
  226|         try:
  227|             body = json.loads(_read(p))
  228|         except Exception:
  229|             continue
  230|         pid = body.get("profile_id") or body.get("id") or body.get("contract_id")
  231|         if isinstance(pid, str) and pid.startswith(("MP-", "MC-")):
  232|             contracts[pid] = str(p.relative_to(ROOT)).replace("\\", "/")
  233| 
  234|     # A Contract may be CONTENT-addressed: the sha256 of the sealed instance file itself, the
  235|     # workaround used before id-citation existed (RC-1, 2026-08-19). Resolving by id ALONE made
  236|     # every such field look like a record gap when the byte-exact link was there all along - the
  237|     # 2026-08-26 audit reported 6 of them as unresolvable on that basis. Resolution, not backfill:
  238|     # a hash that matches nothing stays UNKNOWN.
  239|     contract_content_hashes: dict[str, str] = {}
  240|     for p in sorted(SRC_MC_DIR.rglob("*.json")):
  241|         try:
  242|             body = json.loads(_read(p))
  243|         except Exception:
  244|             continue
  245|         cid = body.get("contract_id") or body.get("profile_id")
  246|         if isinstance(cid, str) and cid.startswith(("MC-", "MP-")):
  247|             contract_content_hashes[hashlib.sha256(p.read_bytes()).hexdigest()] = cid
  248| 
  249|     # Rewrite a resolvable content hash to the id it names, recording the original so the
  250|     # substitution is auditable (never silent).
  251|     for rec in findings.values():
  252|         c = rec.get("contract")
  253|         if isinstance(c, str) and len(c) == 64 and c in contract_content_hashes:
  254|             rec["contract_sha256_cited"] = c
  255|             rec["contract"] = contract_content_hashes[c]
  256| 
  257|     mres = _jsonl(SRC_MRESULTS)
  258|     executed = {r.get("contract_id") for r in mres
  259|                 if r.get("kind") != "meta" and r.get("contract_id")}
  260|     sealed_bound = next((r.get("sealed_pass_bound") for r in mres if r.get("kind") == "meta"), None)
  261| 
  262|     manifests: dict[str, dict] = {}
  263|     for p in sorted(SRC_MANIFESTS.glob("*.impact.json")):
  264|         try:
  265|             body = json.loads(_read(p))
  266|         except Exception:
  267|             continue
  268|         cid = body.get("change_id") or p.stem.replace(".impact", "")
  269|         manifests[cid] = {"path": str(p.relative_to(ROOT)).replace("\\", "/"), **body}
  270|     completions = set()
  271|     for p in sorted(SRC_MANIFESTS.glob("*.completion.json")):
  272|         try:
  273|             completions.add(json.loads(_read(p)).get("change_id", p.stem.replace(".completion", "")))
  274|         except Exception:
  275|             completions.add(p.stem.replace(".completion", ""))
  276| 
  277|     return {
  278|         "findings": findings, "hypotheses": hypotheses,
  279|         "finding_to_family": dict(finding_to_family), "finding_to_hyp": dict(finding_to_hyp),
  280|         "contracts": contracts, "executed_contracts": executed, "sealed_pass_bound": sealed_bound,
  281|         "manifests": manifests, "completions": completions,
  282|         "families_meta": fam.get("provenance", {}),
  283|         "findings_doc_fields_read": len(doc_fields),
  284|         "export_missing_fields": export_gap,
  285|     }

### scripts.analysis.research_dag_provenance:_findings_doc_fields  (scripts/analysis/research_dag_provenance.py:176-194)
  176| def _findings_doc_fields() -> dict[str, dict]:
  177|     """Read Contract:/Family: from the AUTHORITATIVE findings doc.
  178| 
  179|     data/findings.jsonl is the GENERATED view. Until 2026-08-26 governance.findings_export._FIELDS
  180|     omitted BOTH `Family` and `Contract` - the two fields the 2026-08-06 measurement-contract work
  181|     added - so the machine-readable export could not answer "what measurement basis?" at all.
  182|     That gap is now closed (CH-measurement-provenance-boundary), but the doc stays the read here:
  183|     it is the authoritative store, and `export_missing_fields` in the payload keeps MEASURING the
  184|     divergence rather than assuming it stays closed.
  185|     """
  186|     if not SRC_FINDINGS_DOC.exists():
  187|         return {}
  188|     text = _read(SRC_FINDINGS_DOC)
  189|     marks = [(m.group(1), m.start()) for m in _DOC_FINDING_RE.finditer(text)]
  190|     out: dict[str, dict] = {}
  191|     for i, (fid, start) in enumerate(marks):
  192|         end = marks[i + 1][1] if i + 1 < len(marks) else len(text)
  193|         out[fid] = {k.lower(): v for k, v in _DOC_FIELD_RE.findall(text[start:end])}
  194|     return out

### scripts.analysis.research_dag_provenance:build_decisions  (scripts/analysis/research_dag_provenance.py:289-347)
  289| def build_decisions(gt: dict) -> list[dict]:
  290|     nodes: list[dict] = []
  291| 
  292|     files = [(SRC_HOT_LOG, "assistant_project.md")] + [
  293|         (p, "docs/analysis/session-log-archive/" + p.name)
  294|         for p in sorted(SRC_LOG_ARCHIVE.glob("session-log-*.md"))]
  295|     seq = 0
  296|     for path, rel in files:
  297|         for e in parse_session_entries(_read(path), rel):
  298|             seq += 1
  299|             nodes.append({
  300|                 "node_id": "D-SESSION-%04d" % seq, "type": "DECISION_SESSION",
  301|                 "date": e["date"], "era": era_of(e["date"]),
  302|                 "source_path": rel, "source_locator": "%s:%d" % (rel, e["line"]),
  303|                 "title": e["topic"] or "(no Topic line)", "_text": e["body"],
  304|                 "_structured": {},
  305|             })
  306| 
  307|     for cid, m in sorted(gt["manifests"].items()):
  308|         nodes.append({
  309|             "node_id": "D-CH-" + cid, "type": "DECISION_CH",
  310|             "date": m.get("date_utc"), "era": era_of(m.get("date_utc")),
  311|             "source_path": m["path"], "source_locator": m["path"],
  312|             "title": (m.get("objective") or "")[:240],
  313|             "_text": json.dumps({k: v for k, v in m.items() if k != "path"}, ensure_ascii=False),
  314|             "_structured": {
  315|                 "affected_files": m.get("affected_files") or [],
  316|                 "authority_granted": m.get("authority_granted") or "",
  317|                 "objective": m.get("objective") or "",
  318|                 "has_completion": cid in gt["completions"],
  319|             },
  320|         })
  321| 
  322|     for i, r in enumerate(_jsonl(SRC_PROMOTION), 1):
  323|         d = (r.get("timestamp") or "")[:10] or None
  324|         nodes.append({
  325|             "node_id": "D-PROMO-%03d" % i, "type": "DECISION_PROMOTION",
  326|             "date": d, "era": era_of(d),
  327|             "source_path": "configs/promotion_log.jsonl",
  328|             "source_locator": "configs/promotion_log.jsonl:%d" % i,
  329|             "title": "%s: %s" % (r.get("event"), (r.get("reason") or "")[:180]),
  330|             "_text": json.dumps(r, ensure_ascii=False), "_structured": {},
  331|         })
  332| 
  333|     closure = json.loads(_read(SRC_CLOSURE))
  334|     for s in closure.get("surfaces", []):
  335|         blob = json.dumps(s, ensure_ascii=False)
  336|         m = re.search(r"(\d{4}-\d{2}-\d{2})", blob)
  337|         d = m.group(1) if m else None
  338|         nodes.append({
  339|             "node_id": "D-CLOSURE-" + s["surface_id"], "type": "DECISION_CLOSURE",
  340|             "date": d, "era": era_of(d),
  341|             "source_path": "docs/governance/closure_authority_index.json",
  342|             "source_locator": "docs/governance/closure_authority_index.json#" + s["surface_id"],
  343|             "title": "%s = %s" % (s.get("surface_name"), s.get("status")),
  344|             "_text": blob,
  345|             "_structured": {"authoritative_artifact": s.get("authoritative_artifact") or ""},
  346|         })
  347|     return nodes
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.research_dag_provenance:classify  scripts/analysis/research_dag_provenance.py:355  `def classify(node: dict, gt: dict, tracked: set[str]) -> list[dict]:`  - Return one edge record per slot.
- scripts.analysis.research_dag_provenance:rollup  scripts/analysis/research_dag_provenance.py:518  `def rollup(nodes: list[dict], edges: list[dict], gt: dict, tracked: set[str]) -> dict:`
- scripts.analysis.research_dag_provenance:parse_session_entries  scripts/analysis/research_dag_provenance.py:127  `def parse_session_entries(text: str, source: str) -> list[dict]:`  - Split a SESSION LOG file into entries.
- scripts.analysis.research_dag_provenance:era_of  scripts/analysis/research_dag_provenance.py:159  `def era_of(d: str | None) -> str:`
TRIVIAL (omitted, <= 4 lines): _git_tracked, _jsonl, _read

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], ?.sha256[2]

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


============================== PACKET D-0183 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0183 (tier D) - root scripts.analysis.rr_confidence_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _static_dof_validation -> _d_sq_vectorized -> _percentiles -> _empirical_cdf -> _chi2_isf -> _threshold_bypass_table -> _chi2p_bypass_table
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-044: The RR-fusion confidence gate is MIS-SPECIFIED for its dimensionality — it bypasses to Gaussian on 100% of inputs including in-sample (refin

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.rr_confidence_probe:main  (scripts/analysis/rr_confidence_probe.py:166-315)
  166| def main() -> int:
  167|     os.makedirs(_OUT_DIR, exist_ok=True)
  168| 
  169|     # ---- load model + dataset ----
  170|     engine = NanoInferenceEngine.load(DEFAULT_MODEL_PATH)
  171|     with open(_DATASET, "r", encoding="utf-8") as f:
  172|         ds = json.load(f)
  173|     X = np.asarray(ds["X"], dtype=np.float64)
  174|     n_samples, n_feat = X.shape
  175| 
  176|     static = _static_dof_validation(DEFAULT_MODEL_PATH)
  177|     dof = static["effective_dof"]
  178| 
  179|     # ---- full-vector path: exact d_sq + gate decision ----
  180|     d_sq_unclipped = _d_sq_vectorized(engine, X)
  181|     d_sq_clipped = np.minimum(d_sq_unclipped, _MAHAL_CLIP)
  182|     confidence = np.clip(np.exp(-0.5 * d_sq_clipped), 0.0, 1.0)
  183|     bypass = confidence < _CONF_BYPASS
  184|     bypass_frac_full = float(np.mean(bypass))
  185| 
  186|     # ---- cross-check against engine.predict() on a sample (faithfulness guard) ----
  187|     xcheck = []
  188|     rng = np.random.default_rng(0)
  189|     idxs = rng.choice(n_samples, size=min(200, n_samples), replace=False)
  190|     for i in idxs:
  191|         out = engine.predict(features=list(X[i]), ema_momentum_kernel_score=0.5, gaussian_p_win=0.5, threshold=0.5)
  192|         xcheck.append({
  193|             "predict_confidence": float(out["confidence"]),
  194|             "my_confidence": float(confidence[i]),
  195|             "predict_status": out["status"],
  196|             "my_bypass": bool(bypass[i]),
  197|         })
  198|     max_conf_err = max(abs(c["predict_confidence"] - c["my_confidence"]) for c in xcheck)
  199|     status_agree = all(
  200|         (c["predict_status"] == "bypassed_low_confidence") == c["my_bypass"] for c in xcheck
  201|     )
  202| 
  203|     # ---- 3-feature score_dict stub path (F-038 legacy) for contrast ----
  204|     layer = RRFusionLayer(model_path=DEFAULT_MODEL_PATH, threshold=0.5, enabled=True)
  205|     stub_bypass = 0
  206|     stub_n = min(2000, n_samples)
  207|     # canonical indices for depth/body/disp — reuse the engine's expectation implicitly via names
  208|     from features.feature_schema import FEATURE_INDEX_MAP
  209|     i_depth = FEATURE_INDEX_MAP["retest_depth"]
  210|     i_body = FEATURE_INDEX_MAP["body_ratio"]
  211|     i_disp = FEATURE_INDEX_MAP["disp_strength"]
  212|     for i in range(stub_n):
  213|         out = layer.score_dict(
  214|             depth=float(X[i, i_depth]), body=float(X[i, i_body]), disp=float(X[i, i_disp]),
  215|             ema_momentum_kernel_score=0.5, gaussian_p_win=0.5,
  216|             is_asia=0.0, is_london=0.0, is_newyork=0.0, hour=0, threshold=0.5,
  217|         )
  218|         if out.get("status") in ("bypassed_low_confidence", "drift_detected"):
  219|             stub_bypass += 1
  220|     stub_bypass_frac = stub_bypass / stub_n
  221| 
  222|     passed = bypass_frac_full >= _BYPASS_GATE
  223| 
  224|     report = {
  225|         "artifact": "rr_confidence_probe",
  226|         "model_path": DEFAULT_MODEL_PATH,
  227|         "dataset": os.path.relpath(_DATASET, _ROOT),
  228|         "n_samples": int(n_samples),
  229|         "n_features": int(n_feat),
  230|         "gate_constants": {
  231|             "confidence_bypass_threshold": _CONF_BYPASS,
  232|             "mahal_clip": _MAHAL_CLIP,
  233|             "effective_dof": dof,
  234|             "d_sq_needed_to_pass": round(-2.0 * math.log(_CONF_BYPASS), 4),
  235|         },
  236|         "static_dof_validation_1B": static,
  237|         "full_vector_path_1A": {
  238|             "in_sample_bypass_fraction": round(bypass_frac_full, 6),
  239|             "d_sq_unclipped_percentiles": _percentiles(d_sq_unclipped),
  240|             "confidence_percentiles": _percentiles(confidence),
  241|             "expected_in_dist_E_d_sq (=dof)": dof,
  242|         },
  243|         "empirical_calibration": {
  244|             "note": ("The empirical d_sq is heavy-tailed vs χ²(dof) (P99 emp ≫ theory), so theory "
  245|                      "p-values mis-estimate real bypass. Operating point = target_bypass -> empirical cut."),
  246|             "empirical_d_sq_cdf": _empirical_cdf(d_sq_unclipped),
  247|             "theory_chi2_reference": {f"P{p}": round(_chi2_isf((100 - p) / 100.0, dof), 4)
  248|                                       for p in (50, 90, 95, 99)},
  249|             "threshold_to_bypass": _threshold_bypass_table(
  250|                 d_sq_unclipped, [2.408, 4.30, 10, 20, dof, 40.11, 46.96]),
  251|             "chi2_p_to_empirical_bypass": _chi2p_bypass_table(d_sq_unclipped, dof, [0.05, 0.01, 0.001]),
  252|             "CANONICAL_target_to_threshold": _target_calibration_table(
  253|                 d_sq_unclipped, dof, [0.01, 0.05, 0.10, 0.20]),
  254|         },
  255|         "legacy_3feature_stub_path": {
  256|             "n_evaluated": stub_n,
  257|             "bypass_fraction": round(stub_bypass_frac, 6),
  258|         },
  259|         "faithfulness_crosscheck": {
  260|             "n": len(xcheck),
  261|             "max_confidence_abs_err_vs_predict": max_conf_err,
  262|             "status_agreement": status_agree,
  263|         },
  264|         "GATE": {
  265|             "criterion": "in-sample full-vector bypass >= 0.95 (decisive)",
  266|             "median_d_sq_is_corroborator_not_gate": True,
  267|             "PASS": bool(passed),
  268|         },
  269|         "track_3a_gate_decision": {
  270|             "selection_rule": ("CANONICAL: target_bypass_fraction -> empirical d_sq cut (from "
  271|                                "CANONICAL_target_to_threshold above). NOT a theory chi2 p-value read "
  272|                                "as a bypass rate — the empirical d_sq is heavy-tailed, so chi2_tail "
  273|                                "p=0.01 gives ~7.3% bypass (NOT 1%), p=0.05 gives ~10.9% (NOT 5%)."),
  274|             "default_target_bypass": "≈5% (see CANONICAL_target_to_threshold[target=5%]).",
  275|             "mode_choice": ("percentile (or chi2_tail with an EMPIRICALLY-calibrated p) — both "
  276|                             "parameterize the same empirical cut; percentile is most robust to the "
  277|                             "heavy tail / precision-matrix conditioning."),
  278|             "shipped_default": ("legacy_scalar (byte-parity); dof-aware modes are validated but INERT "
  279|                                 "until an rr_fusion re-enable (Track 4, ΔG001-gated)."),
  280|         },
  281|     }
  282| 
  283|     with open(os.path.join(_OUT_DIR, "report.json"), "w", encoding="utf-8") as f:
  284|         json.dump(report, f, indent=2)
  285| 
  286|     # Part A metadata close-out: derive the training_distribution provenance for the CURRENT (already
  287|     # trained, generated) model as an ADJACENT file (never hand-edit the generated model.json). Future
  288|     # models carry this block natively via RRPatternTrainer.train(). This is the reproducible contract
  289|     # behind any confidence_gate.mode=percentile d_sq_cut.
  290|     meta = {
  291|         "model": os.path.basename(DEFAULT_MODEL_PATH),
  292|         "dataset": os.path.basename(_DATASET),
  293|         "training_distribution": {
  294|             "n": int(n_samples),
  295|             "effective_dof": int(dof),
  296|             "d_sq_p50": round(float(np.percentile(d_sq_unclipped, 50)), 6),
  297|             "d_sq_p90": round(float(np.percentile(d_sq_unclipped, 90)), 6),
  298|             "d_sq_p95": round(float(np.percentile(d_sq_unclipped, 95)), 6),
  299|             "d_sq_p99": round(float(np.percentile(d_sq_unclipped, 99)), 6),
  300|         },
  301|         "derived_by": "scripts/analysis/rr_confidence_probe.py",
  302|         "note": "Adjacent provenance for the generated model; percentile-gate d_sq_cut source.",
  303|     }
  304|     _meta_path = os.path.join(os.path.dirname(DEFAULT_MODEL_PATH) or ".", "rr_model.meta.json")
  305|     with open(_meta_path, "w", encoding="utf-8") as f:
  306|         json.dump(meta, f, indent=2)
  307| 
  308|     md = _render_md(report)
  309|     with open(os.path.join(_OUT_DIR, "report.md"), "w", encoding="utf-8") as f:
  310|         f.write(md)
  311| 
  312|     print(md)
  313|     print(f"\nArtifact: {os.path.relpath(_OUT_DIR, _ROOT)}/report.json")
  314|     print(f"GATE PASS (bypass>=95%): {passed}")
  315|     return 0 if passed else 2

### scripts.analysis.rr_confidence_probe:_static_dof_validation  (scripts/analysis/rr_confidence_probe.py:118-144)
  118| def _static_dof_validation(model_path: str) -> dict:
  119|     """Track 1B: assert the trained stats give the effective rank we claim (dof = 38 - 11)."""
  120|     with open(model_path, "r", encoding="utf-8") as f:
  121|         st = json.load(f)
  122|     conf_mu = st["conf_mu"]
  123|     conf_P = st["conf_P"]
  124|     scale_sigma = st["scale_sigma"]
  125|     zero_indices = sorted(int(i) for i in st.get("zero_indices", []))
  126|     n = int(st["n_features"])
  127| 
  128|     # Constant-zero training columns => std forced to 1.0 by the trainer (scale_std[std==0]=1).
  129|     const_cols = sorted(i for i, s in enumerate(scale_sigma) if abs(s - 1.0) < 1e-12)
  130| 
  131|     checks = {
  132|         "n_features": n,
  133|         "len_conf_mu": len(conf_mu),
  134|         "len_conf_P_rows": len(conf_P),
  135|         "conf_P_col_widths": sorted({len(r) for r in conf_P}),
  136|         "zero_indices": zero_indices,
  137|         "n_zero_indices": len(zero_indices),
  138|         "constant_zero_columns": const_cols,
  139|         "effective_dof": n - len(zero_indices),
  140|     }
  141|     checks["PASS_dims_38"] = (len(conf_mu) == n == 38 and len(conf_P) == 38
  142|                               and checks["conf_P_col_widths"] == [38])
  143|     checks["PASS_zeroed_cols_match"] = (const_cols == zero_indices)
  144|     return checks

### scripts.analysis.rr_confidence_probe:_d_sq_vectorized  (scripts/analysis/rr_confidence_probe.py:147-163)
  147| def _d_sq_vectorized(engine: NanoInferenceEngine, X: np.ndarray) -> np.ndarray:
  148|     """Replicate predict()'s d_sq EXACTLY (rr_trained.py:314-334), vectorized. UNCLIPPED."""
  149|     scale_mu = np.asarray(engine.scale_mu, dtype=np.float64)
  150|     scale_sigma = np.asarray(engine.scale_sigma, dtype=np.float64)
  151|     conf_mu = np.asarray(engine.conf_mu, dtype=np.float64)
  152|     conf_P = np.asarray(engine.conf_P, dtype=np.float64)
  153| 
  154|     Xz = X.copy()
  155|     for idx in engine.zero_indices:            # same masking predict() applies (line 316-320)
  156|         if idx < Xz.shape[1]:
  157|             Xz[:, idx] = 0.0
  158| 
  159|     Xs = (Xz - scale_mu) / scale_sigma          # standardize (line 322-325)
  160|     delta = Xs - conf_mu                         # (line 327)
  161|     # d_sq_i = delta_i @ conf_P @ delta_i        (lines 328-334)
  162|     d_sq = np.einsum("ij,jk,ik->i", delta, conf_P, delta)
  163|     return d_sq

### scripts.analysis.rr_confidence_probe:_percentiles  (scripts/analysis/rr_confidence_probe.py:58-66)
   58| def _percentiles(a: np.ndarray) -> dict:
   59|     return {
   60|         "min": float(np.min(a)),
   61|         "p05": float(np.percentile(a, 5)),
   62|         "median": float(np.median(a)),
   63|         "mean": float(np.mean(a)),
   64|         "p95": float(np.percentile(a, 95)),
   65|         "max": float(np.max(a)),
   66|     }

### scripts.analysis.rr_confidence_probe:_chi2_isf  (scripts/analysis/rr_confidence_probe.py:74-83)
   74| def _chi2_isf(p: float, dof: int) -> float:
   75|     """Inverse survival: the d_sq cut c with P(χ²_dof > c) = p (bisection on the shipped _chi2_sf)."""
   76|     lo, hi = 0.0, 5000.0
   77|     for _ in range(200):
   78|         mid = 0.5 * (lo + hi)
   79|         if _chi2_sf(mid, dof) > p:
   80|             lo = mid
   81|         else:
   82|             hi = mid
   83|     return 0.5 * (lo + hi)

### scripts.analysis.rr_confidence_probe:_chi2p_bypass_table  (scripts/analysis/rr_confidence_probe.py:92-98)
   92| def _chi2p_bypass_table(d: np.ndarray, dof: int, ps) -> list:
   93|     out = []
   94|     for p in ps:
   95|         cut = _chi2_isf(p, dof)
   96|         out.append({"chi2_p": p, "theory_cut_d_sq": round(cut, 4),
   97|                     "EMPIRICAL_bypass_pct": round(float(np.mean(d > cut)) * 100, 4)})
   98|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.rr.rr_fusion:RRFusionLayer.__init__  src/config_layer/rr/rr_fusion.py:54  `def __init__(`
- scripts.analysis.rr_confidence_probe:_target_calibration_table  scripts/analysis/rr_confidence_probe.py:101  `def _target_calibration_table(d: np.ndarray, dof: int, targets) -> list:`  - CANONICAL mechanism: target_bypass_fraction -> empirical cut -> express as (chi2_p, dof_scaled_max,
- scripts.analysis.rr_confidence_probe:_render_md  scripts/analysis/rr_confidence_probe.py:318  `def _render_md(r: dict) -> str:`
- config_layer.rr.rr_fusion:RRFusionLayer.score_dict  src/config_layer/rr/rr_fusion.py:207  `def score_dict(`
- config_layer.rr.rr_trained:_chi2_sf  src/config_layer/rr/rr_trained.py:112  `def _chi2_sf(x: float, dof: int) -> float:`  - Survival function P(χ²_dof > x) = Q(dof/2, x/2), regularized upper incomplete gamma.
TRIVIAL (omitted, <= 4 lines): _empirical_cdf, _threshold_bypass_table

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


============================== PACKET D-0184 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0184 (tier D) - root scripts.analysis.run_crt_local_math_parity_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_ohlcv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_crt_local_math_parity_audit:main  (scripts/analysis/run_crt_local_math_parity_audit.py:50-283)
   50| def main(argv: list[str] | None = None) -> int:
   51|     ap = argparse.ArgumentParser()
   52|     ap.add_argument("--csv", type=Path, default=_ROOT / "data" / "mt5" / "XAUUSD_M15.csv")
   53|     ap.add_argument("--limit", type=int, default=2000)
   54|     ap.add_argument(
   55|         "--out",
   56|         type=Path,
   57|         default=_ROOT
   58|         / "docs"
   59|         / "governance"
   60|         / "msip_shadow_design_v1"
   61|         / "CRT_LOCAL_MATH_PARITY_AUDIT_RESULT_V1.json",
   62|     )
   63|     args = ap.parse_args(argv)
   64| 
   65|     csv_path = args.csv.resolve()
   66|     corpus_sha = _sha256_file(csv_path)
   67|     df = _load_ohlcv(csv_path, args.limit)
   68| 
   69|     # --- body_ratio / wick_size: CRT Candle vs candle_math / pipeline ---
   70|     body_errs = []
   71|     wick_errs = []
   72|     for _, row in df.iterrows():
   73|         o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
   74|         candle = Candle(
   75|             timestamp=str(row["timestamp"]),
   76|             open=o,
   77|             high=h,
   78|             low=l,
   79|             close=c,
   80|             volume=float(row.get("volume", 0) or 0),
   81|         )
   82|         body_errs.append(abs(candle.body_ratio - cm.body_ratio(o, h, l, c)))
   83|         wick_errs.append(abs(candle.wick_size - cm.candle_range(h, l)))
   84| 
   85|     pipeline = FeaturePipeline(df)
   86|     enriched, _ = pipeline.run()
   87| 
   88|     # Align pipeline body_ratio / wick_size with candle_math on same rows
   89|     pipe_body_errs = []
   90|     pipe_wick_errs = []
   91|     if "body_ratio" in enriched.columns and "wick_size" in enriched.columns:
   92|         for _, row in enriched.iterrows():
   93|             o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
   94|             if pd.isna(row["body_ratio"]):
   95|                 continue
   96|             pipe_body_errs.append(abs(float(row["body_ratio"]) - cm.body_ratio(o, h, l, c)))
   97|             pipe_wick_errs.append(abs(float(row["wick_size"]) - cm.candle_range(h, l)))
   98| 
   99|     # --- ATR: CRT absolute SMA-TR vs pipeline atr (likely relative) ---
  100|     # Replicate CRT compute_atr on a rolling window of last 14 TRs
  101|     trs = []
  102|     closes = df["close"].astype(float).values
  103|     highs = df["high"].astype(float).values
  104|     lows = df["low"].astype(float).values
  105|     for i in range(1, len(df)):
  106|         tr = max(
  107|             highs[i] - lows[i],
  108|             abs(highs[i] - closes[i - 1]),
  109|             abs(lows[i] - closes[i - 1]),
  110|         )
  111|         trs.append(tr)
  112|     period = 14
  113|     crt_atr_abs = []
  114|     for i in range(len(trs)):
  115|         window = trs[max(0, i + 1 - period) : i + 1]
  116|         crt_atr_abs.append(float(np.mean(window)) if window else 0.0)
  117| 
  118|     # Compare on enriched rows that have atr
  119|     atr_ratios = []
  120|     atr_rel_vs_abs = []
  121|     if "atr" in enriched.columns:
  122|         # enriched may drop warmup — join by position after finalize
  123|         # Use raw df indices 1.. matched approximately via close
  124|         for i, (_, row) in enumerate(enriched.iterrows()):
  125|             # find matching bar in original by timestamp
  126|             pass
  127|         # Simpler: recompute on full df pipeline without finalize drop via columns before finalize
  128|         # Use compute_indicators path: atr column after run
  129|         # Map by integer position: enriched is subset; use close match
  130|         close_to_crt = {}
  131|         for i in range(1, len(df)):
  132|             close_to_crt[float(closes[i])] = crt_atr_abs[i - 1]
  133|         for _, row in enriched.iterrows():
  134|             if pd.isna(row.get("atr")):
  135|                 continue
  136|             pipe_atr = float(row["atr"])
  137|             cl = float(row["close"])
  138|             # approximate: crt atr abs / close ≈ relative if transform is close-relative
  139|             crt_abs = close_to_crt.get(cl)
  140|             if crt_abs is None:
  141|                 continue
  142|             if cl != 0:
  143|                 atr_rel_vs_abs.append(abs(pipe_atr - (crt_abs / cl)))
  144|             atr_ratios.append(
  145|                 {
  146|                     "pipe_atr": pipe_atr,
  147|                     "crt_atr_abs": crt_abs,
  148|                     "crt_abs_over_close": (crt_abs / cl) if cl else None,
  149|                 }
  150|             )
  151| 
  152|     # --- EMA: CRT (2,5) vs pipeline ema_fast/ema_slow ---
  153|     ema_fast_crt = 0.0
  154|     ema_slow_crt = 0.0
  155|     crt_ef, crt_es = [], []
  156|     for i, cl in enumerate(closes):
  157|         if i == 0 or ema_fast_crt == 0.0:
  158|             ema_fast_crt = ema_slow_crt = float(cl)
  159|         else:
  160|             af, as_ = 2.0 / (2 + 1), 2.0 / (5 + 1)
  161|             ema_fast_crt = float(cl) * af + ema_fast_crt * (1 - af)
  162|             ema_slow_crt = float(cl) * as_ + ema_slow_crt * (1 - as_)
  163|         crt_ef.append(ema_fast_crt)
  164|         crt_es.append(ema_slow_crt)
  165| 
  166|     ema_fast_diffs = []
  167|     ema_slow_diffs = []
  168|     if "ema_fast" in enriched.columns:
  169|         # zip by timestamp
  170|         ts_to_i = {str(t): i for i, t in enumerate(df["timestamp"].astype(str))}
  171|         for _, row in enriched.iterrows():
  172|             key = str(row["timestamp"])
  173|             if key not in ts_to_i or pd.isna(row["ema_fast"]):
  174|                 continue
  175|             i = ts_to_i[key]
  176|             ema_fast_diffs.append(abs(float(row["ema_fast"]) - crt_ef[i]))
  177|             ema_slow_diffs.append(abs(float(row["ema_slow"]) - crt_es[i]))
  178| 
  179|     def _max(xs):
  180|         return float(max(xs)) if xs else None
  181| 
  182|     def _pass_exact(max_err, tol=1e-9):
  183|         if max_err is None:
  184|             return "INSUFFICIENT"
  185|         return "PASS" if max_err <= tol else "FAIL"
  186| 
  187|     body_max = _max(body_errs)
  188|     wick_max = _max(wick_errs)
  189|     pipe_body_max = _max(pipe_body_errs)
  190|     pipe_wick_max = _max(pipe_wick_errs)
  191| 
  192|     # ATR relationship
  193|     atr_transform_max = _max(atr_rel_vs_abs)
  194|     if atr_transform_max is not None and atr_transform_max <= 1e-4:
  195|         atr_verdict = "TRANSFORM"
  196|         atr_note = "pipeline atr ≈ CRT absolute ATR / close on sample"
  197|     elif atr_ratios:
  198|         atr_verdict = "TRANSFORM_CANDIDATE_OR_FAIL"
  199|         atr_note = (
  200|             f"max|pipe_atr - crt_abs/close|={atr_transform_max}; "
  201|             "not assumed equal without registry"
  202|         )
  203|     else:
  204|         atr_verdict = "INSUFFICIENT"
  205|         atr_note = "no overlapping atr samples"
  206| 
  207|     ema_f_max = _max(ema_fast_diffs)
  208|     ema_s_max = _max(ema_slow_diffs)
  209|     if ema_f_max is not None and ema_f_max <= 1e-6 and ema_s_max is not None and ema_s_max <= 1e-6:
  210|         ema_verdict = "PASS"
  211|         ema_note = "pipeline ema matches CRT(2,5) on sample"
  212|     else:
  213|         ema_verdict = "TRANSFORM_OR_MISMATCH"
  214|         ema_note = (
  215|             f"CRT uses span (2,5) seed-from-first-close; "
  216|             f"max|Δema_fast|={ema_f_max}, max|Δema_slow|={ema_s_max}; "
  217|             "do not bind as identical without span proof"
  218|         )
  219| 
  220|     results = {
  221|         "schema_id": "CRT_LOCAL_MATH_PARITY_AUDIT_RESULT_V1",
  222|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  223|         "task_class": "OBSERVATION_ONLY",
  224|         "authorization": "measurement only; does NOT authorize CRT consumer migration",
  225|         "corpus_path": str(csv_path.relative_to(_ROOT)) if csv_path.is_relative_to(_ROOT) else str(csv_path),
  226|         "corpus_sha256": corpus_sha,
  227|         "sample_bars": int(args.limit),
  228|         "enriched_bars": int(len(enriched)),
  229|         "quantities": {
  230|             "body_ratio": {
  231|                 "crt_vs_candle_math_max_abs_err": body_max,
  232|                 "pipeline_vs_candle_math_max_abs_err": pipe_body_max,
  233|                 "verdict": _pass_exact(body_max),
  234|                 "blocks_migration": True,
  235|                 "pass_criterion": "max abs err <= 1e-9",
  236|             },
  237|             "wick_size": {
  238|                 "crt_vs_candle_math_max_abs_err": wick_max,
  239|                 "pipeline_vs_candle_math_max_abs_err": pipe_wick_max,
  240|                 "verdict": _pass_exact(wick_max, tol=0.0) if wick_max == 0.0 else _pass_exact(wick_max),
  241|                 "blocks_migration": True,
  242|                 "pass_criterion": "exact high-low identity",
  243|             },
  244|             "atr": {
  245|                 "verdict": atr_verdict,
  246|                 "max_abs_err_pipe_vs_crt_abs_over_close": atr_transform_max,
  247|                 "n_compare": len(atr_rel_vs_abs),
  248|                 "note": atr_note,
  249|                 "blocks_migration": True,
  250|                 "pass_criterion": "document scale relationship; FAIL if assumed equal without transform proof",
  251|             },
  252|             "ema_fast_ema_slow": {
  253|                 "verdict": ema_verdict,
  254|                 "max_abs_err_ema_fast": ema_f_max,
  255|                 "max_abs_err_ema_slow": ema_s_max,
  256|                 "note": ema_note,
  257|                 "blocks_migration": True,
  258|                 "crt_params": {"fast": 2, "slow": 5, "alpha": "2/(N+1)"},
  259|             },
  260|         },
  261|         "migration_authorized": False,
  262|         "G-PARITY-01_suggested": None,
  263|         "G-MIG-01": "CLOSED",
  264|     }
  265| 
  266|     # Gate suggestion: PASS only if all migration-blocking quantities are PASS or registered TRANSFORM
  267|     q = results["quantities"]
  268|     ok_body = q["body_ratio"]["verdict"] == "PASS"
  269|     ok_wick = q["wick_size"]["verdict"] == "PASS"
  270|     ok_atr = q["atr"]["verdict"] in ("TRANSFORM", "PASS")
  271|     ok_ema = q["ema_fast_ema_slow"]["verdict"] in ("PASS", "TRANSFORM")
  272|     # EMA TRANSFORM_OR_MISMATCH is not a registered transform — G-PARITY not full PASS
  273|     if ok_body and ok_wick and ok_atr and ok_ema:
  274|         results["G-PARITY-01_suggested"] = "PASS"
  275|     elif ok_body and ok_wick:
  276|         results["G-PARITY-01_suggested"] = "PARTIAL_TRANSFORM_REGISTRY_INCOMPLETE"
  277|     else:
  278|         results["G-PARITY-01_suggested"] = "NOT_PASSED"
  279| 
  280|     args.out.parent.mkdir(parents=True, exist_ok=True)
  281|     args.out.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  282|     print(json.dumps({"out": str(args.out), "G-PARITY-01_suggested": results["G-PARITY-01_suggested"]}, indent=2))
  283|     return 0

### scripts.analysis.run_crt_local_math_parity_audit:_load_ohlcv  (scripts/analysis/run_crt_local_math_parity_audit.py:35-47)
   35| def _load_ohlcv(path: Path, limit: int) -> pd.DataFrame:
   36|     df = pd.read_csv(path)
   37|     cols = {c.lower(): c for c in df.columns}
   38|     rename = {}
   39|     for want in ("timestamp", "open", "high", "low", "close", "volume"):
   40|         for k, orig in cols.items():
   41|             if k == want:
   42|                 rename[orig] = want
   43|                 break
   44|     df = df.rename(columns=rename)
   45|     if "timestamp" not in df.columns:
   46|         df = df.rename(columns={df.columns[0]: "timestamp"})
   47|     return df.iloc[:limit].copy()
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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


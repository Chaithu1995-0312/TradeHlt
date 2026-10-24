EPIC-86 TIER D batch 33 (wave D1): 5 flows, ~1264 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0200 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0200 (tier D) - root scripts.analysis.session_sweep:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_oos_mode -> _run_one -> _expected_monthly_roi -> _g1_pass -> _check_v0_gate
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.session_sweep:main  (scripts/analysis/session_sweep.py:331-454)
  331| def main() -> int:
  332|     ap = argparse.ArgumentParser(description="Phase 6c staged session sweep (+ OOS mode)")
  333|     ap.add_argument("--instrument", default="BNBUSDT")
  334|     ap.add_argument("--csv", default=None, help="Data CSV (default data/<INSTR>_M15.csv)")
  335|     ap.add_argument("--output-dir", default=str(_ROOT / "results" / "session_sweep" / "_runs"))
  336|     ap.add_argument("--variants", default="V1,V2,V3,V4",
  337|                     help="Comma-separated variant keys to run after V0 (V0 always runs first). "
  338|                          "Ignored in --train-split mode (full ladder always runs).")
  339|     ap.add_argument("--floor-trades", type=int, default=40)
  340|     ap.add_argument("--floor-pf", type=float, default=1.5)
  341|     ap.add_argument("--train-split", type=float, default=1.0,
  342|                     help="<1.0 activates OOS mode: IS=[0,split), OOS=[split,end] with "
  343|                          "retention + Governance Threshold G1. Default 1.0 = legacy full-window.")
  344|     ap.add_argument("--top-k", type=int, default=5,
  345|                     help="Rank-stability window: a variant must rank top-K by Expected Monthly ROI "
  346|                          "in BOTH IS and OOS (OOS mode only).")
  347|     ap.add_argument("--results-json", default=None,
  348|                     help="Output JSON (default results/session_sweep/<instr-lower>[_oos].json)")
  349|     args = ap.parse_args()
  350| 
  351|     instrument = args.instrument
  352|     csv_path = args.csv or str(_ROOT / "data" / f"{instrument}_M15.csv")
  353|     if not Path(csv_path).exists():
  354|         sys.exit(f"[ERROR] data file not found: {csv_path}")
  355|     Path(args.output_dir).mkdir(parents=True, exist_ok=True)
  356| 
  357|     # OOS-validated mode (additive; legacy full-window path untouched below).
  358|     if args.train_split < 1.0:
  359|         return _run_oos_mode(args, instrument, csv_path, args.output_dir)
  360| 
  361|     results_json = Path(args.results_json) if args.results_json else (
  362|         _ROOT / "results" / "session_sweep" / f"{instrument.lower()}.json"
  363|     )
  364|     results_json.parent.mkdir(parents=True, exist_ok=True)
  365| 
  366|     # Resolve requested variants; V0 always first (gate reference), dedup, keep order.
  367|     requested = [v.strip() for v in args.variants.split(",") if v.strip()]
  368|     short = {k.split("_")[0]: k for k in VARIANT_ADDS}     # "V1" -> "V1_asia"
  369|     run_keys = ["V0_baseline"]
  370|     for r in requested:
  371|         key = r if r in VARIANT_ADDS else short.get(r)
  372|         if key is None:
  373|             sys.exit(f"[ERROR] unknown variant '{r}'. Valid: {list(VARIANT_ADDS)} or V0..V4")
  374|         if key not in run_keys:
  375|             run_keys.append(key)
  376| 
  377|     base_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
  378|     base_sessions = tuple(base_cfg.allowed_sessions)
  379|     print(f"[session_sweep] instrument={instrument}  prod={PROD_VERSION}")
  380|     print(f"[session_sweep] baseline allowed_sessions = {base_sessions}")
  381|     print(f"[session_sweep] running: {run_keys}\n")
  382| 
  383|     rows: list[dict] = []
  384|     for key in run_keys:
  385|         adds = tuple(s for s in VARIANT_ADDS[key] if s not in base_sessions)
  386|         patched = base_sessions + adds
  387|         crt_cfg = dataclasses.replace(base_cfg, allowed_sessions=patched)
  388|         print(f"[session_sweep] {key}: allowed_sessions={patched} (added={adds or '—'}) ...")
  389|         row = _run_one(crt_cfg, instrument, csv_path, args.output_dir, key)
  390|         row["variant"] = key
  391|         row["added_sessions"] = list(adds)
  392|         rows.append(row)
  393|         print(f"             -> trades={row['approved_trades']}  WR={row['win_rate']:.0%}  "
  394|               f"PF={row['profit_factor']:.3f}  ROI={row['total_return_pct']*100:+.2f}%  "
  395|               f"MAR={row['return_to_max_dd']:.2f}  maxDD={row['max_drawdown_pct']*100:.2f}%\n")
  396| 
  397|     v0 = rows[0]
  398|     # The published-baseline hard gate is BNBUSDT-specific (that is where 15/1.79/4.91 was
  399|     # measured). For other instruments V0 is simply their own per-instrument reference.
  400|     if instrument == "BNBUSDT":
  401|         gate_pass = _check_v0_gate(v0)
  402|     else:
  403|         gate_pass = True
  404|         print(f"\n[session_sweep] (V0 published-baseline gate is BNBUSDT-only; "
  405|               f"{instrument} V0 used as its own reference)")
  406| 
  407|     # ── Comparison table (deltas vs V0) ───────────────────────────────────────
  408|     print("\n" + "=" * 100)
  409|     print(f"SESSION SWEEP — {instrument}  (deltas vs V0; floor = >={args.floor_trades} trades & PF>={args.floor_pf})")
  410|     print("=" * 100)
  411|     hdr = f"{'variant':<14}{'trades':>7}{'Δtr':>6}{'WR':>7}{'PF':>7}{'ROI%':>8}{'MAR':>6}{'maxDD%':>8}{'appr':>6}{'floor?':>8}"
  412|     print(hdr)
  413|     print("-" * len(hdr))
  414|     for r in rows:
  415|         dtr = r["approved_trades"] - v0["approved_trades"]
  416|         clears = (r["approved_trades"] >= args.floor_trades and r["profit_factor"] >= args.floor_pf)
  417|         flag = "" if r["variant"] == "V0_baseline" else ("CLEARS" if clears else "—")
  418|         print(f"{r['variant']:<14}{r['approved_trades']:>7}{dtr:>+6}{r['win_rate']:>7.0%}"
  419|               f"{r['profit_factor']:>7.2f}{r['total_return_pct']*100:>+8.2f}{r['return_to_max_dd']:>6.2f}"
  420|               f"{r['max_drawdown_pct']*100:>8.2f}{r['approval_rate']:>6.0%}{flag:>8}")
  421| 
  422|     # ── Post-V1 decision gate ──────────────────────────────────────────────────
  423|     v1 = next((r for r in rows if r["variant"] == "V1_asia"), None)
  424|     if v1 is not None:
  425|         v1_clears = (v1["approved_trades"] >= args.floor_trades and v1["profit_factor"] >= args.floor_pf)
  426|         print("\n-- Post-V1 decision gate --")
  427|         print(f"  V1 (+ASIA): trades {v0['approved_trades']}->{v1['approved_trades']} "
  428|               f"(Δ{v1['approved_trades']-v0['approved_trades']:+}), PF {v0['profit_factor']:.2f}->{v1['profit_factor']:.2f}, "
  429|               f"maxDD {v0['max_drawdown_pct']*100:.2f}%->{v1['max_drawdown_pct']*100:.2f}%")
  430|         if v1_clears:
  431|             print("  => V1 ALONE clears the floor — Trd-M6 throughput gate effectively solved by +ASIA.")
  432|             print("     V2/V3/V4 demote to optimization/attribution (off the critical path).")
  433|         else:
  434|             print("  => V1 alone does NOT clear the floor; widening (V2/V3) needed — continue staged runs.")
  435|             print("     Reminder: 'rejects != profitable trades' — the gate is trades AND PF, not trades alone.")
  436| 
  437|     payload = {
  438|         "instrument":       instrument,
  439|         "prod_version":     PROD_VERSION,
  440|         "csv_path":         csv_path,
  441|         "baseline_sessions": list(base_sessions),
  442|         "floor": {"min_trades": args.floor_trades, "min_profit_factor": args.floor_pf},
  443|         "v0_gate_pass":     gate_pass,
  444|         "published_baseline": _BASELINE,
  445|         "rows":             rows,
  446|     }
  447|     results_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  448|     print(f"\n[session_sweep] results -> {results_json}")
  449| 
  450|     if not gate_pass:
  451|         print("\n[session_sweep] *** V0 HARD GATE FAILED — harness untrustworthy; "
  452|               "do not trust any variant delta. STOP and reconcile against the baseline. ***")
  453|         return 2
  454|     return 0

### scripts.analysis.session_sweep:_run_oos_mode  (scripts/analysis/session_sweep.py:180-328)
  180| def _run_oos_mode(args, instrument: str, csv_path: str, output_dir: str) -> int:
  181|     """OOS-validated session sweep (--train-split < 1.0).
  182| 
  183|     Runs the V0..V4 ladder on an IS window and an OOS holdout, ranks by Expected
  184|     Monthly ROI, and applies the OOS decision rule + Governance Threshold G1.
  185| 
  186|     Construction note: the ladder is built from the GLOBAL allowed_sessions
  187|     (version-stable restrictive base) up to all-sessions — NOT the per-instrument
  188|     resolved set. Against an already-expanded prod (e.g. BNB all-sessions under v4)
  189|     the per-instrument base would collapse the ladder. The current prod-resolved set
  190|     is the G1 INCUMBENT the challengers must beat materially to justify churn.
  191|     """
  192|     from config_layer.production_config import get_prod_metadata, resolve_allowed_sessions
  193| 
  194|     total      = CandleLoader(csv_path, instrument).count()
  195|     train_end  = int(total * args.train_split)
  196|     if train_end <= 0 or train_end >= total:
  197|         sys.exit(f"[ERROR] --train-split {args.train_split} yields empty IS/OOS window "
  198|                  f"(total={total}, train_end={train_end}).")
  199| 
  200|     # Global (version-stable) base + current prod-resolved incumbent set.
  201|     meta = get_prod_metadata()
  202|     er   = meta.get("engine_runner") or {}
  203|     global_sessions = resolve_allowed_sessions(er, "__GLOBAL_NO_OVERRIDE__")
  204|     base_cfg        = load_prod_config_from_registry(PROD_VERSION, instrument)
  205|     prod_resolved   = tuple(base_cfg.allowed_sessions)
  206|     if not global_sessions:
  207|         # Defensive fallback: strip the expandable sessions off the resolved set.
  208|         global_sessions = tuple(s for s in prod_resolved if s not in ("ASIA", "OFF_SESSION"))
  209| 
  210|     print(f"[session_sweep:OOS] instrument={instrument}  prod={PROD_VERSION}")
  211|     print(f"[session_sweep:OOS] candles={total:,}  IS=0->{train_end:,}  OOS={train_end:,}->{total:,}  "
  212|           f"(train_split={args.train_split})")
  213|     print(f"[session_sweep:OOS] ladder base (global) = {global_sessions}")
  214|     print(f"[session_sweep:OOS] G1 incumbent (prod-resolved) = {prod_resolved}\n")
  215| 
  216|     rows: list[dict] = []
  217|     for key in VARIANT_ADDS:  # full ladder V0..V4 (attribution needs every rung)
  218|         adds    = tuple(s for s in VARIANT_ADDS[key] if s not in global_sessions)
  219|         patched = global_sessions + adds
  220|         crt_cfg = dataclasses.replace(base_cfg, allowed_sessions=patched)
  221|         is_row  = _run_one(crt_cfg, instrument, csv_path, output_dir, f"{key}_IS",
  222|                            start_idx=0, end_idx=train_end)
  223|         oos_row = _run_one(crt_cfg, instrument, csv_path, output_dir, f"{key}_OOS",
  224|                            start_idx=train_end, end_idx=total)
  225|         rows.append({
  226|             "variant":          key,
  227|             "allowed_sessions": list(patched),
  228|             "is_incumbent":     set(patched) == set(prod_resolved),
  229|             "IS":               is_row,
  230|             "OOS":              oos_row,
  231|         })
  232|         print(f"[session_sweep:OOS] {key}: sessions={patched}\n"
  233|               f"    IS : trades={is_row['approved_trades']:>3}  exp={is_row['expectancy_rr']:+.3f}R  "
  234|               f"PF={is_row['profit_factor']:.2f}  ROI/mo={is_row['expected_monthly_roi']*100:+.2f}%\n"
  235|               f"    OOS: trades={oos_row['approved_trades']:>3}  exp={oos_row['expectancy_rr']:+.3f}R  "
  236|               f"PF={oos_row['profit_factor']:.2f}  ROI/mo={oos_row['expected_monthly_roi']*100:+.2f}%\n")
  237| 
  238|     # Incumbent reference (current prod-resolved set); fall back to V4_all if unmatched.
  239|     incumbent = next((r for r in rows if r["is_incumbent"]), None)
  240|     if incumbent is None:
  241|         incumbent = next(r for r in rows if r["variant"] == "V4_all")
  242|         incumbent["is_incumbent"] = True
  243|     inc_oos_roi = incumbent["OOS"]["expected_monthly_roi"]
  244|     inc_is_roi  = incumbent["IS"]["expected_monthly_roi"]
  245| 
  246|     # Rank stability: rank by Expected Monthly ROI within each window (1 = best).
  247|     def _ranks(window: str) -> dict:
  248|         order = sorted(rows, key=lambda r: r[window]["expected_monthly_roi"], reverse=True)
  249|         return {r["variant"]: i + 1 for i, r in enumerate(order)}
  250|     is_rank, oos_rank = _ranks("IS"), _ranks("OOS")
  251| 
  252|     # Per-variant verdict: OOS sign gate + retention + rank stability + G1 (on OOS ROI).
  253|     for r in rows:
  254|         is_exp  = r["IS"]["expectancy_rr"]
  255|         oos_exp = r["OOS"]["expectancy_rr"]
  256|         oos_pf  = r["OOS"]["profit_factor"]
  257|         sign_ok      = oos_exp > 0 and oos_pf > 1.0
  258|         retention    = (oos_exp / is_exp) if is_exp > 0 else 0.0
  259|         retention_ok = is_exp > 0 and retention >= _OOS_RETENTION_MIN
  260|         rank_ok      = is_rank[r["variant"]] <= args.top_k and oos_rank[r["variant"]] <= args.top_k
  261|         g1_ok, g1_abs, g1_rel = _g1_pass(r["OOS"]["expected_monthly_roi"], inc_oos_roi)
  262|         r["decision"] = {
  263|             "is_rank": is_rank[r["variant"]], "oos_rank": oos_rank[r["variant"]],
  264|             "oos_sign_ok": sign_ok, "retention": round(retention, 3), "retention_ok": retention_ok,
  265|             "rank_stable": rank_ok,
  266|             "g1_abs_gain_pp": round(g1_abs * 100, 3), "g1_rel_gain": round(g1_rel, 3), "g1_pass": g1_ok,
  267|             # Incumbent itself is the no-change reference, never a "challenger PASS".
  268|             "verdict": "PASS" if (not r["is_incumbent"] and sign_ok and retention_ok and rank_ok and g1_ok)
  269|                        else ("INCUMBENT" if r["is_incumbent"] else "FAIL"),
  270|         }
  271| 
  272|     # Recommendation: best-IS-ROI PASS challenger; else keep incumbent (no churn).
  273|     passers = [r for r in rows if r["decision"]["verdict"] == "PASS"]
  274|     if passers:
  275|         winner = max(passers, key=lambda r: r["IS"]["expected_monthly_roi"])
  276|         recommendation = {"action": "PROMOTE", "variant": winner["variant"],
  277|                           "allowed_sessions": winner["allowed_sessions"]}
  278|     else:
  279|         recommendation = {"action": "KEEP_INCUMBENT", "variant": incumbent["variant"],
  280|                           "allowed_sessions": incumbent["allowed_sessions"]}
  281| 
  282|     # ── Economic table ─────────────────────────────────────────────────────────
  283|     print("\n" + "=" * 108)
  284|     print(f"SESSION SWEEP (OOS) — {instrument}   incumbent={incumbent['variant']}   "
  285|           f"G1: rel>=+{_G1_REL_MIN*100:.0f}% AND abs>=+{_G1_ABS_MIN*100:.0f}pp   retention>={_OOS_RETENTION_MIN:.2f}")
  286|     print("=" * 108)
  287|     hdr = (f"{'variant':<14}{'IS exp':>8}{'OOS exp':>9}{'IS ROI/mo':>11}{'OOS ROI/mo':>12}"
  288|            f"{'reten':>7}{'OOS PF':>8}{'G1':>6}{'verdict':>11}")
  289|     print(hdr)
  290|     print("-" * len(hdr))
  291|     for r in rows:
  292|         d = r["decision"]
  293|         print(f"{r['variant']:<14}{r['IS']['expectancy_rr']:>+8.3f}{r['OOS']['expectancy_rr']:>+9.3f}"
  294|               f"{r['IS']['expected_monthly_roi']*100:>+10.2f}%{r['OOS']['expected_monthly_roi']*100:>+11.2f}%"
  295|               f"{d['retention']:>7.2f}{r['OOS']['profit_factor']:>8.2f}"
  296|               f"{('Y' if d['g1_pass'] else 'n'):>6}{d['verdict']:>11}")
  297|     print(f"\n  Incumbent ({incumbent['variant']}) Expected Monthly ROI: "
  298|           f"IS {inc_is_roi*100:+.2f}%  OOS {inc_oos_roi*100:+.2f}%")
  299|     print(f"  RECOMMENDATION: {recommendation['action']} -> {recommendation['variant']} "
  300|           f"({recommendation['allowed_sessions']})")
  301|     if recommendation["action"] == "KEEP_INCUMBENT":
  302|         print("  No challenger cleared OOS retention + G1 — keeping current prod sessions is the "
  303|               "correct no-churn result (valid PASS-to-no-change).")
  304| 
  305|     payload = {
  306|         "mode":              "oos",
  307|         "instrument":        instrument,
  308|         "prod_version":      PROD_VERSION,
  309|         "csv_path":          csv_path,
  310|         "train_split":       args.train_split,
  311|         "windows":           {"total": total, "train_end": train_end},
  312|         "ladder_base_global": list(global_sessions),
  313|         "incumbent_sessions": list(prod_resolved),
  314|         "incumbent_variant":  incumbent["variant"],
  315|         "decision_rule":     {"oos_retention_min": _OOS_RETENTION_MIN,
  316|                               "g1_rel_min": _G1_REL_MIN, "g1_abs_min": _G1_ABS_MIN,
  317|                               "top_k": args.top_k, "selection_metric": "is_expected_monthly_roi",
  318|                               "gate_window": "oos"},
  319|         "rows":              rows,
  320|         "recommendation":    recommendation,
  321|     }
  322|     results_json = Path(args.results_json) if args.results_json else (
  323|         _ROOT / "results" / "session_sweep" / f"{instrument.lower()}_oos.json"
  324|     )
  325|     results_json.parent.mkdir(parents=True, exist_ok=True)
  326|     results_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  327|     print(f"\n[session_sweep:OOS] results -> {results_json}")
  328|     return 0

### scripts.analysis.session_sweep:_run_one  (scripts/analysis/session_sweep.py:105-160)
  105| def _run_one(crt_cfg, instrument: str, csv_path: str, output_dir: str, label: str,
  106|              start_idx: int = 0, end_idx: int = 0) -> dict:
  107|     """Run one backtest; return a flat metrics dict. Mirrors p3b construction.
  108| 
  109|     start_idx/end_idx (0,0 => full window) slice the candle stream for IS/OOS runs,
  110|     mirroring auto_tuner_multi._run_single_instrument so OOS semantics match the tuner.
  111|     annualized_return_pct (and thus Expected Monthly ROI) is span-aware: it is computed
  112|     from the candle count actually streamed, so IS and OOS rates are comparable."""
  113|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  114|     cfg.instrument = instrument
  115|     cfg.pip_size   = MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001)
  116| 
  117|     loader = CandleLoader(csv_path, instrument)
  118|     runner = BacktestRunner(
  119|         cfg, csv_path=csv_path,
  120|         overrides={"diagnostic": label, "instrument": instrument},
  121|     )
  122|     stream = loader.stream()
  123|     total  = loader.count()
  124|     if start_idx > 0 or end_idx > 0:
  125|         def _slice(stream_in):
  126|             for i, c in enumerate(stream_in):
  127|                 if i < start_idx:
  128|                     continue
  129|                 if end_idx > 0 and i >= end_idx:
  130|                     break
  131|                 yield c
  132|         stream     = _slice(stream)
  133|         candle_cnt = (end_idx if end_idx > 0 else total) - start_idx
  134|     else:
  135|         candle_cnt = total
  136| 
  137|     t0 = time.time()
  138|     m = runner.run(stream, candle_cnt, output_dir)
  139|     elapsed = time.time() - t0
  140| 
  141|     fc = m.funnel_counts or {}
  142|     return {
  143|         "label":                 label,
  144|         "allowed_sessions":      list(crt_cfg.allowed_sessions),
  145|         "approved_trades":       int(m.approved_trades),
  146|         "win_rate":              round(float(m.win_rate), 4),
  147|         "expectancy_rr":         round(float(m.avg_rr_net), 4),
  148|         "profit_factor":         round(float(m.profit_factor), 4),
  149|         "total_pnl_rr_net":      round(float(m.total_pnl_rr_net), 4),
  150|         "total_return_pct":      round(float(m.total_return_pct), 6),
  151|         "annualized_return_pct": round(float(m.annualized_return_pct), 6),
  152|         "expected_monthly_roi":  round(_expected_monthly_roi(float(m.annualized_return_pct)), 6),
  153|         "return_to_max_dd":      round(float(m.return_to_max_dd), 4),
  154|         "max_drawdown_pct":      round(float(m.max_drawdown_pct), 6),
  155|         "approval_rate":         round(float(m.approval_rate), 4),
  156|         "funnel_execution":      int(fc.get("EXECUTION", 0)),
  157|         "funnel_retest":         int(fc.get("RETEST", 0)),
  158|         "candles":               candle_cnt,
  159|         "elapsed_s":             round(elapsed, 1),
  160|     }

### scripts.analysis.session_sweep:_expected_monthly_roi  (scripts/analysis/session_sweep.py:88-93)
   88| def _expected_monthly_roi(annualized_return_pct: float) -> float:
   89|     """Compound the runner's span-aware CAGR down to a monthly rate.
   90|     (1+CAGR)**(1/12)-1. Window-span-aware because annualized_return_pct is computed
   91|     from the candle count actually streamed (so IS and OOS are comparable rates)."""
   92|     g = 1.0 + annualized_return_pct
   93|     return (g ** (1.0 / 12.0) - 1.0) if g > 0 else -1.0

### scripts.analysis.session_sweep:_g1_pass  (scripts/analysis/session_sweep.py:96-102)
   96| def _g1_pass(cand_roi: float, inc_roi: float) -> tuple[bool, float, float]:
   97|     """Governance Threshold G1 — material monthly-ROI gain vs incumbent.
   98|     Requires BOTH >= +10% relative AND >= +1pp absolute. Returns (pass, abs_gain, rel_gain)."""
   99|     abs_gain = cand_roi - inc_roi
  100|     rel_gain = abs_gain / abs(inc_roi) if inc_roi != 0 else float("inf")
  101|     ok = (abs_gain >= _G1_ABS_MIN) and (inc_roi <= 0 or rel_gain >= _G1_REL_MIN)
  102|     return ok, abs_gain, rel_gain

### scripts.analysis.session_sweep:_check_v0_gate  (scripts/analysis/session_sweep.py:163-177)
  163| def _check_v0_gate(v0: dict) -> bool:
  164|     """Hard gate: V0 must reproduce the published baseline (else harness untrustworthy)."""
  165|     trades_ok = v0["approved_trades"] == _BASELINE["approved_trades"]
  166|     pf_ok     = abs(v0["profit_factor"]  - _BASELINE["profit_factor"])  <= _GATE_PF_TOL
  167|     roi_ok    = abs(v0["total_return_pct"] - _BASELINE["total_return_pct"]) <= _GATE_ROI_TOL
  168|     print("\n" + "=" * 72)
  169|     print("V0 BASELINE HARD GATE")
  170|     print("=" * 72)
  171|     print(f"  trades : {v0['approved_trades']:>8}   expected {_BASELINE['approved_trades']}   "
  172|           f"[{'PASS' if trades_ok else 'FAIL'}]")
  173|     print(f"  PF     : {v0['profit_factor']:>8.4f}   expected ~{_BASELINE['profit_factor']}  "
  174|           f"(±{_GATE_PF_TOL})  [{'PASS' if pf_ok else 'FAIL'}]")
  175|     print(f"  ROI    : {v0['total_return_pct']*100:>7.2f}%   expected ~+{_BASELINE['total_return_pct']*100:.2f}% "
  176|           f"(±{_GATE_ROI_TOL*100:.1f}%)  [{'PASS' if roi_ok else 'FAIL'}]")
  177|     return trades_ok and pf_ok and roi_ok
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- config_layer.production_config:resolve_allowed_sessions  src/config_layer/production_config.py:163  `def resolve_allowed_sessions(`  - Resolve the canonical allowed-session tuple for an instrument.
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2], _ranks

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


============================== PACKET D-0201 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0201 (tier D) - root scripts.analysis.set2_consumer_scale_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> measure -> _frac
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-114: The active config now selects the unit-corrected arm on both switches (`normalization_basis=atr_absolute`, `gate_vol_atr_basis=absolute`) — 
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.set2_consumer_scale_probe:main  (scripts/analysis/set2_consumer_scale_probe.py:86-106)
   86| def main() -> int:
   87|     ap = argparse.ArgumentParser(description=__doc__)
   88|     ap.add_argument("--csv", default=str(DEFAULT_CSV))
   89|     ap.add_argument("--rows", type=int, default=0, help="first N rows only (0 = all)")
   90|     ap.add_argument("--label", default="probe")
   91|     a = ap.parse_args()
   92| 
   93|     df = pd.read_csv(a.csv)
   94|     if a.rows:
   95|         df = df.head(a.rows)
   96|     print(f"CSV={a.csv} rows={len(df)}")
   97|     cfg = {k: get_prod_section(k) for k in ("feature_pipeline", "engine_runner", "gate_intelligence")}
   98|     result = {"csv": a.csv, "rows_in": len(df),
   99|               "active_basis": cfg["feature_pipeline"]["normalization_basis"],
  100|               "arms": [measure(df, cfg, b) for b in ("atr_relative", "atr_absolute")]}
  101|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  102|     p = OUT_DIR / f"{a.label}.json"
  103|     p.write_text(json.dumps(result, indent=2), encoding="utf-8")
  104|     print(json.dumps(result, indent=2))
  105|     print(f"wrote {p}")
  106|     return 0

### scripts.analysis.set2_consumer_scale_probe:measure  (scripts/analysis/set2_consumer_scale_probe.py:39-83)
   39| def measure(df: pd.DataFrame, cfg: dict, basis: str) -> dict:
   40|     fp_cfg = {**cfg["feature_pipeline"], "normalization_basis": basis}
   41|     out, _ = FeaturePipeline(df, cfg=fp_cfg).run()
   42|     dual = dict(cfg["engine_runner"]["dual_engine"])
   43|     rows = out.to_dict("records")
   44|     n = len(rows)
   45| 
   46|     arms = {
   47|         "legacy_regime": dual,
   48|         "z_confirm_regime": {**dual, "regime_trend_confirmation": "trend_strength_z",
   49|                              "regime_trend_strength_z_threshold": 1.5},
   50|     }
   51|     regimes = {k: {"trend": 0, "range": 0, "neutral": 0} for k in arms}
   52|     for r in rows:
   53|         for k, a in arms.items():
   54|             regimes[k][er.detect_regime(r, a)] += 1
   55|     regime_share = {k: {s: c / n for s, c in v.items()} for k, v in regimes.items()}
   56| 
   57|     bscore = np.array([er.breakout_engine(r, dual)["score"] for r in rows])
   58| 
   59|     vol = {}
   60|     for gb in ("legacy_relative", "absolute"):
   61|         gi = GateIntelligence({**cfg.get("gate_intelligence", {}), "gate_vol_atr_basis": gb})
   62|         vs = np.array([gi._vol_score(r) for r in rows])
   63|         vol[gb] = {"nonzero_frac": _frac(vs > 0), "mean": float(vs.mean()),
   64|                    "pctl_5_25_50_75_95": [float(x) for x in np.percentile(vs, [5, 25, 50, 75, 95])],
   65|                    "frac_ge_0.55": _frac(vs >= 0.55)}
   66| 
   67|     kernel = EmaMomentumKernel({"instrument": "XAUUSD"})
   68|     ks = np.array([kernel.compute(r)["score"] for r in rows])
   69|     mom = out["momentum_score"].to_numpy(np.float64)
   70|     spr = out["ema_spread"].to_numpy(np.float64)
   71|     return {
   72|         "basis": basis,
   73|         "rows": n,
   74|         "median_abs_ema_spread": float(np.nanmedian(np.abs(spr))),
   75|         "median_abs_momentum_score": float(np.nanmedian(np.abs(mom))),
   76|         "tanh_saturated_gt_0.999": _frac(np.abs(np.tanh(mom)) > 0.999),
   77|         "regime_share": regime_share,
   78|         "breakout_score_pinned_1.0": _frac(bscore >= 1.0),
   79|         "vol_score": vol,
   80|         "kernel_score_std": float(ks.std()),
   81|         "kernel_score_mean": float(ks.mean()),
   82|         "kernel_pctl_5_25_50_75_95": [float(x) for x in np.percentile(ks, [5, 25, 50, 75, 95])],
   83|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- core.engine_runner:detect_regime  src/core/engine_runner.py:204  `def detect_regime(features: dict, cfg: dict) -> str:`
- core.engine_runner:breakout_engine  src/core/engine_runner.py:225  `def breakout_engine(features: dict, cfg: dict) -> dict:`
- core.gate_intelligence:GateIntelligence.__init__  src/core/gate_intelligence.py:139  `def __init__(self, config: dict[str, Any] | None = None) -> None:`
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- core.gate_intelligence:GateIntelligence._vol_score  src/core/gate_intelligence.py:262  `def _vol_score(self, features: dict[str, Any]) -> float:`  - Bar range vs ATR quality.
TRIVIAL (omitted, <= 4 lines): _frac

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET D-0203 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0203 (tier D) - root scripts.analysis.shadow_cross_range_restoration_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _install_patches -> bucket_shadow_cross_range -> _WarningCapture.__init__ -> _build_contingency -> _self_consistency_check -> _sanity_check_known_n2 -> _git_provenance
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.shadow_cross_range_restoration_probe:main  (scripts/analysis/shadow_cross_range_restoration_probe.py:356-444)
  356| def main() -> int:
  357|     p = argparse.ArgumentParser(description=__doc__)
  358|     p.add_argument("--csv", default=_DEFAULT_CSV)
  359|     p.add_argument("--instrument", default=_DEFAULT_INSTRUMENT)
  360|     p.add_argument(
  361|         "--output",
  362|         default=str(_ROOT / "results" / "analysis" / "shadow_cross_range_probe_run"),
  363|     )
  364|     args = p.parse_args()
  365| 
  366|     _OUT_DIR.mkdir(parents=True, exist_ok=True)
  367| 
  368|     (restore,) = _install_patches()
  369|     try:
  370|         crt_cfg = load_prod_config_from_registry(PROD_VERSION, args.instrument)
  371|         cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=args.instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(args.instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  372|         cfg.instrument = args.instrument
  373|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(args.instrument, 0.0001)
  374|         loader = CandleLoader(args.csv, args.instrument)
  375|         runner = BacktestRunner(
  376|             cfg, csv_path=args.csv,
  377|             overrides={"diagnostic": "shadow_cross_range_restoration_probe"},
  378|         )
  379|         runner.run(loader.stream(), loader.count(), args.output)
  380|     finally:
  381|         restore()
  382| 
  383|     episodes = list(_ProbeState.episodes)
  384|     if _ProbeState.open_episode is not None:
  385|         ep = _ProbeState.open_episode
  386|         ep["outcome"] = "UNRESOLVED_AT_EOF"
  387|         episodes.append(ep)
  388| 
  389|     contingency = _build_contingency(episodes)
  390|     self_check = _self_consistency_check(episodes)
  391|     sanity = _sanity_check_known_n2(episodes)
  392| 
  393|     artifact = {
  394|         "artifact": "shadow_cross_range_restoration_probe",
  395|         "generated_at": datetime.now(timezone.utc).isoformat(),
  396|         "instrument": args.instrument,
  397|         "csv_path": args.csv,
  398|         "csv_sha256": _sha256_file(Path(args.csv)),
  399|         "config_version": PROD_VERSION,
  400|         "provenance": _git_provenance(),
  401|         "contingency_table": contingency,
  402|         "n_restorations_total": _ProbeState.n_restorations_total,
  403|         "n_overwritten_unresolved_prior_episode": _ProbeState.n_overwritten,
  404|         "n_log_handler_disagreements": _ProbeState.n_log_handler_disagreements,
  405|         "episodes": episodes,
  406|         "self_consistency_check": self_check,
  407|         "known_n2_sanity_check": sanity,
  408|         "authority_disclaimer": {
  409|             "economic_claims_allowed": False,
  410|             "n_too_small_for_inference": True,
  411|             "note": (
  412|                 "Reports observed counts only. Makes no claim that cross-range "
  413|                 "restoration causes or correlates with inverted-stop outcomes. "
  414|                 "Not a finding -- no G001, no promotion."
  415|             ),
  416|         },
  417|         "caveats": {
  418|             "pending_displacement_source_htf_ordering": (
  419|                 "reset_to_range stamps pending_displacement_source_htf from "
  420|                 "state.active_range.htf_candle_id AFTER the caller (process_candle) "
  421|                 "has already reassigned active_range to the post-reset range -- this "
  422|                 "field may not faithfully record the range the displacement actually "
  423|                 "formed under. Known pre-existing imprecision, not fixed by this probe."
  424|             ),
  425|         },
  426|     }
  427| 
  428|     with open(_ARTIFACT_JSON, "w", encoding="utf-8") as f:
  429|         json.dump(artifact, f, indent=2, default=str)
  430| 
  431|     md = _render_md(artifact)
  432|     with open(_ARTIFACT_MD, "w", encoding="utf-8") as f:
  433|         f.write(md)
  434| 
  435|     safe_print(md)
  436|     safe_print(f"\nArtifact: {_ARTIFACT_JSON.relative_to(_ROOT)}")
  437| 
  438|     if self_check["n_mismatches"] > 0:
  439|         safe_print(f"\nERROR: self-consistency check found {self_check['n_mismatches']} mismatches.")
  440|         return 1
  441|     if not sanity["reproduced"]:
  442|         safe_print("\nERROR: known n=2 cross-range sanity check did not reproduce.")
  443|         return 1
  444|     return 0

### scripts.analysis.shadow_cross_range_restoration_probe:_install_patches  (scripts/analysis/shadow_cross_range_restoration_probe.py:143-267)
  143| def _install_patches() -> tuple:
  144|     """Returns (restore_fn,). Patches StateMachine.try_shadow_pending_to_expansion,
  145|     ExecutionEngine.build_trade, and StateMachine.reset_to_range on the class objects."""
  146|     orig_try_shadow = StateMachine.try_shadow_pending_to_expansion
  147|     orig_build_trade = ExecutionEngine.build_trade
  148|     orig_reset_to_range = StateMachine.reset_to_range
  149| 
  150|     exec_logger = logging.getLogger("CRT.Execution")
  151|     orig_exec_logger_level = exec_logger.level
  152|     # Ensure the inverted-SL warning is actually emitted to handlers regardless of
  153|     # ambient logging config -- restored in _restore() below.
  154|     exec_logger.setLevel(logging.WARNING)
  155| 
  156|     def patched_try_shadow(self, state, candle, ev_logger=None):
  157|         shadow_source_htf = state.pending_displacement_source_htf or None
  158|         active_range_htf = (
  159|             state.active_range.htf_candle_id if state.active_range is not None else None
  160|         )
  161|         pending_formed_idx = state.pending_displacement_formed_idx
  162|         pending_dir = state.pending_displacement_dir
  163| 
  164|         ok = orig_try_shadow(self, state, candle, ev_logger)  # real transition, unmodified
  165| 
  166|         if ok:
  167|             _ProbeState.n_restorations_total += 1
  168|             bucket = bucket_shadow_cross_range(shadow_source_htf, active_range_htf)
  169|             episode = {
  170|                 "candle_index": candle.index,
  171|                 "timestamp": str(getattr(candle, "timestamp", "")),
  172|                 "shadow_source_htf": shadow_source_htf,
  173|                 "active_range_htf": active_range_htf,
  174|                 "shadow_cross_range": bucket,
  175|                 "shadow_formed_idx": pending_formed_idx,
  176|                 "direction": pending_dir.name if pending_dir is not None else "NONE",
  177|                 "outcome": "PENDING",
  178|                 "reset_reason": None,
  179|                 "resolved_at_candle_index": None,
  180|                 "log_handler_cross_check": None,
  181|             }
  182|             if _ProbeState.open_episode is not None:
  183|                 # A prior episode never resolved before this new restore -- this
  184|                 # falsifies the single-episode-at-a-time assumption. Record loudly
  185|                 # instead of silently overwriting it.
  186|                 prev = _ProbeState.open_episode
  187|                 prev["outcome"] = "UNRESOLVED_PRIOR_EPISODE_OVERWRITTEN"
  188|                 _ProbeState.episodes.append(prev)
  189|                 _ProbeState.n_overwritten += 1
  190|             _ProbeState.open_episode = episode
  191|         return ok
  192| 
  193|     def patched_build_trade(self, state, risk_engine=None):
  194|         # Independently recompute the inverted-SL guard condition from `state`,
  195|         # mirroring crt_engine_v2.py:2361-2390 exactly, BEFORE calling the original --
  196|         # this lets us positively confirm *why* a None return happened rather than
  197|         # inferring it, distinguishing the guard from the three earlier None-return
  198|         # branches (missing range/sweep, missing displacement, direction NONE).
  199|         direction = state.direction
  200|         predicted_inverted = False
  201|         if (
  202|             state.active_range is not None
  203|             and state.sweep_event is not None
  204|             and state.displacement_candle is not None
  205|             and direction != Direction.NONE
  206|             and state.retest_candle is not None
  207|         ):
  208|             atr = state.atr_abs
  209|             entry = state.retest_candle.close
  210|             buf = self.config.sl_atr_buffer
  211|             if direction == Direction.LONG:
  212|                 predicted_sl = state.displacement_candle.low - buf * atr
  213|                 predicted_inverted = predicted_sl >= entry
  214|             elif direction == Direction.SHORT:
  215|                 predicted_sl = state.displacement_candle.high + buf * atr
  216|                 predicted_inverted = predicted_sl <= entry
  217| 
  218|         handler = _WarningCapture()
  219|         exec_logger.addHandler(handler)
  220|         try:
  221|             trade = orig_build_trade(self, state, risk_engine)  # unmodified real call
  222|         finally:
  223|             exec_logger.removeHandler(handler)
  224| 
  225|         episode = _ProbeState.open_episode
  226|         if episode is not None:
  227|             if trade is None:
  228|                 outcome = "INVERTED_STOP_REJECTED" if predicted_inverted else "BUILD_TRADE_NONE_OTHER"
  229|             else:
  230|                 outcome = "TRADE_OPENED"
  231| 
  232|             log_says_inverted = any("inverted SL" in m for m in handler.messages)
  233|             if trade is None:
  234|                 cross_check = "INVERTED_STOP_REJECTED" if log_says_inverted else "BUILD_TRADE_NONE_OTHER"
  235|             else:
  236|                 cross_check = "TRADE_OPENED"
  237|             if cross_check != outcome:
  238|                 _ProbeState.n_log_handler_disagreements += 1
  239| 
  240|             episode["outcome"] = outcome
  241|             episode["log_handler_cross_check"] = cross_check
  242|             episode["resolved_at_candle_index"] = state.current_candle_index
  243|             _ProbeState.episodes.append(episode)
  244|             _ProbeState.open_episode = None
  245|         return trade  # unchanged -- live behavior is not altered
  246| 
  247|     def patched_reset_to_range(self, state, reason, candle=None, ev_logger=None):
  248|         episode = _ProbeState.open_episode
  249|         if episode is not None:
  250|             episode["outcome"] = "RESET_BEFORE_EXECUTION"
  251|             episode["reset_reason"] = reason
  252|             episode["resolved_at_candle_index"] = candle.index if candle is not None else None
  253|             _ProbeState.episodes.append(episode)
  254|             _ProbeState.open_episode = None
  255|         return orig_reset_to_range(self, state, reason, candle, ev_logger)  # unmodified
  256| 
  257|     StateMachine.try_shadow_pending_to_expansion = patched_try_shadow
  258|     ExecutionEngine.build_trade = patched_build_trade
  259|     StateMachine.reset_to_range = patched_reset_to_range
  260| 
  261|     def _restore():
  262|         StateMachine.try_shadow_pending_to_expansion = orig_try_shadow
  263|         ExecutionEngine.build_trade = orig_build_trade
  264|         StateMachine.reset_to_range = orig_reset_to_range
  265|         exec_logger.setLevel(orig_exec_logger_level)
  266| 
  267|     return (_restore,)

### scripts.analysis.shadow_cross_range_restoration_probe:bucket_shadow_cross_range  (scripts/analysis/shadow_cross_range_restoration_probe.py:112-117)
  112| def bucket_shadow_cross_range(shadow_source_htf, active_range_htf) -> str:
  113|     if not shadow_source_htf or not active_range_htf:
  114|         return "UNKNOWN"
  115|     if shadow_source_htf == active_range_htf:
  116|         return "SAME_RANGE"
  117|     return "CROSS_RANGE"

### scripts.analysis.shadow_cross_range_restoration_probe:_self_consistency_check  (scripts/analysis/shadow_cross_range_restoration_probe.py:312-322)
  312| def _self_consistency_check(episodes: list) -> dict:
  313|     mismatches = []
  314|     for ep in episodes:
  315|         recomputed = bucket_shadow_cross_range(ep["shadow_source_htf"], ep["active_range_htf"])
  316|         if recomputed != ep["shadow_cross_range"]:
  317|             mismatches.append({
  318|                 "candle_index": ep["candle_index"],
  319|                 "live_bucket": ep["shadow_cross_range"],
  320|                 "recomputed_bucket": recomputed,
  321|             })
  322|     return {"n_mismatches": len(mismatches), "mismatches": mismatches}

### scripts.analysis.shadow_cross_range_restoration_probe:_sanity_check_known_n2  (scripts/analysis/shadow_cross_range_restoration_probe.py:325-349)
  325| def _sanity_check_known_n2(episodes: list) -> dict:
  326|     observed = [
  327|         {
  328|             "candle_index": ep["candle_index"],
  329|             "shadow_formed_idx": ep["shadow_formed_idx"],
  330|             "shadow_source_htf": ep["shadow_source_htf"],
  331|             "active_range_htf": ep["active_range_htf"],
  332|             "direction": ep["direction"],
  333|         }
  334|         for ep in episodes if ep["shadow_cross_range"] == "CROSS_RANGE"
  335|     ]
  336|     expected_set = {tuple(sorted(e.items())) for e in _KNOWN_CROSS_RANGE_EPISODES}
  337|     observed_set = {tuple(sorted(o.items())) for o in observed}
  338|     reproduced = expected_set.issubset(observed_set)
  339|     return {
  340|         "expected": _KNOWN_CROSS_RANGE_EPISODES,
  341|         "observed_cross_range_episodes": observed,
  342|         "reproduced": reproduced,
  343|         "detail": (
  344|             "Every known n=2 cross-range episode from the manual investigation must "
  345|             "appear in the probe's own CROSS_RANGE bucket. reproduced=false means the "
  346|             "probe is instrumenting the wrong moment relative to state mutation and "
  347|             "must be fixed before this artifact is trusted."
  348|         ),
  349|     }

### scripts.analysis.shadow_cross_range_restoration_probe:_git_provenance  (scripts/analysis/shadow_cross_range_restoration_probe.py:277-298)
  277| def _git_provenance() -> dict:
  278|     try:
  279|         sha = subprocess.check_output(
  280|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT), text=True
  281|         ).strip()
  282|     except Exception:
  283|         sha = None
  284|     try:
  285|         dirty = bool(subprocess.check_output(
  286|             ["git", "status", "--porcelain"], cwd=str(_ROOT), text=True
  287|         ).strip())
  288|     except Exception:
  289|         dirty = None
  290|     return {
  291|         "git_sha": sha,
  292|         "tree_dirty": dirty,
  293|         "note": (
  294|             "tree_dirty=true means untracked/uncommitted files exist alongside git_sha "
  295|             "-- git_sha does not fully characterise what ran; treat as best-effort "
  296|             "provenance, not a clean pin."
  297|         ),
  298|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- scripts.analysis.shadow_cross_range_restoration_probe:_render_md  scripts/analysis/shadow_cross_range_restoration_probe.py:447  `def _render_md(a: dict) -> str:`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
TRIVIAL (omitted, <= 4 lines): _WarningCapture.__init__, _build_contingency

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], ?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0204 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0204 (tier D) - root scripts.analysis.soft_conf_ema_double_update_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _install_patches -> _recompute_C -> _tier_bucket -> _summarize -> _git_provenance -> _render_md
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-067: Soft-confirmation `update_emas` fires twice per candle during the RETEST window — compresses the fast/slow spread in a trend (α_eff=2α−α²), 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.soft_conf_ema_double_update_probe:main  (scripts/analysis/soft_conf_ema_double_update_probe.py:325-382)
  325| def main() -> int:
  326|     p = argparse.ArgumentParser(description=__doc__)
  327|     p.add_argument("--csv", default=_DEFAULT_CSV)
  328|     p.add_argument("--instrument", default=_DEFAULT_INSTRUMENT)
  329|     p.add_argument("--output", default=str(_ROOT / "results" / "analysis" / "soft_conf_ema_probe_run"))
  330|     args = p.parse_args()
  331| 
  332|     _OUT_DIR.mkdir(parents=True, exist_ok=True)
  333| 
  334|     (restore,) = _install_patches()
  335|     try:
  336|         crt_cfg = load_prod_config_from_registry(PROD_VERSION, args.instrument)
  337|         cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=args.instrument, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(args.instrument, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  338|         cfg.instrument = args.instrument
  339|         cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(args.instrument, 0.0001)
  340|         loader = CandleLoader(args.csv, args.instrument)
  341|         runner = BacktestRunner(
  342|             cfg, csv_path=args.csv,
  343|             overrides={"diagnostic": "soft_conf_ema_double_update_probe"},
  344|         )
  345|         runner.run(loader.stream(), loader.count(), args.output)
  346|     finally:
  347|         restore()
  348| 
  349|     records = _ProbeState.records
  350|     summary = _summarize(records)
  351| 
  352|     artifact = {
  353|         "artifact": "soft_conf_ema_double_update_probe",
  354|         "generated_at": datetime.now(timezone.utc).isoformat(),
  355|         "instrument": args.instrument,
  356|         "csv_path": args.csv,
  357|         "csv_sha256": _sha256_file(Path(args.csv)),
  358|         "config_version": PROD_VERSION,
  359|         "config_ema_fast": crt_cfg.ema_fast,
  360|         "config_ema_slow": crt_cfg.ema_slow,
  361|         "config_conf_weights": list(crt_cfg.conf_weights),
  362|         "config_weak_link_weight": crt_cfg.weak_link_weight,
  363|         "provenance": _git_provenance(),
  364|         "summary": summary,
  365|         "records": records,
  366|         "exactness_boundary": (
  367|             "Records with post_divergence=true are computed from a state trajectory the real "
  368|             "(double-update) engine produced, NOT from a genuine single-update rerun — indicative "
  369|             "only, not a measurement. See first_divergence_idx in summary."
  370|         ),
  371|     }
  372| 
  373|     with open(_ARTIFACT_JSON, "w", encoding="utf-8") as f:
  374|         json.dump(artifact, f, indent=2, default=str)
  375| 
  376|     md = _render_md(artifact)
  377|     with open(_ARTIFACT_MD, "w", encoding="utf-8") as f:
  378|         f.write(md)
  379| 
  380|     safe_print(md)
  381|     safe_print(f"\nArtifact: {_ARTIFACT_JSON.relative_to(_ROOT)}")
  382|     return 0

### scripts.analysis.soft_conf_ema_double_update_probe:_install_patches  (scripts/analysis/soft_conf_ema_double_update_probe.py:149-254)
  149| def _install_patches() -> tuple:
  150|     """Returns (restore_fn,). Patches EngineState.update_emas and
  151|     UltronRiskEngine.compute_soft_confirmation on the class objects."""
  152|     orig_update_emas = EngineState.update_emas
  153|     orig_compute_soft_confirmation = UltronRiskEngine.compute_soft_confirmation
  154| 
  155|     def patched_update_emas(self: EngineState, close: float, fast: int = 2, slow: int = 5) -> None:
  156|         idx = self.current_candle_index
  157|         if not hasattr(self, "_probe_single_last_idx"):
  158|             self._probe_ema_fast_single = 0.0
  159|             self._probe_ema_slow_single = 0.0
  160|             self._probe_single_last_idx = -1
  161|             self._probe_spread_sign_hist: list = []
  162|         if self._probe_single_last_idx != idx:
  163|             if self._probe_single_last_idx == -1:
  164|                 # Seed identically to the real EMA's own seeding rule (crt_engine_v2.py:288-290).
  165|                 self._probe_ema_fast_single = close
  166|                 self._probe_ema_slow_single = close
  167|             else:
  168|                 a_f = 2.0 / (fast + 1)
  169|                 a_s = 2.0 / (slow + 1)
  170|                 self._probe_ema_fast_single = close * a_f + self._probe_ema_fast_single * (1.0 - a_f)
  171|                 self._probe_ema_slow_single = close * a_s + self._probe_ema_slow_single * (1.0 - a_s)
  172|             self._probe_single_last_idx = idx
  173| 
  174|         # Call the REAL update first so we can read its (possibly double-applied) result,
  175|         # then track the double-update spread sign for regime tagging.
  176|         orig_update_emas(self, close, fast=fast, slow=slow)
  177|         spread = self.ema_fast_val - self.ema_slow_val
  178|         sign = 0 if spread == 0 else (1 if spread > 0 else -1)
  179|         hist = self._probe_spread_sign_hist
  180|         if not hist or hist[-1][0] != idx:
  181|             hist.append((idx, sign))
  182|             if len(hist) > _REGIME_WINDOW:
  183|                 del hist[0]
  184| 
  185|     def patched_compute_soft_confirmation(self: UltronRiskEngine, candle, state: EngineState) -> float:
  186|         _ProbeState.n_calls += 1
  187|         C_double_real = orig_compute_soft_confirmation(self, candle, state)
  188| 
  189|         # Self-consistency check: our pure reimplementation, fed the REAL (double-update)
  190|         # EMA values, must reproduce the real function's output exactly.
  191|         check = _recompute_C(self, candle, state, state.ema_fast_val, state.ema_slow_val)
  192|         err = abs(check["C"] - C_double_real)
  193|         if err > _ProbeState.max_c_self_consistency_err:
  194|             _ProbeState.max_c_self_consistency_err = err
  195| 
  196|         single_fast = getattr(state, "_probe_ema_fast_single", state.ema_fast_val)
  197|         single_slow = getattr(state, "_probe_ema_slow_single", state.ema_slow_val)
  198|         single = _recompute_C(self, candle, state, single_fast, single_slow)
  199| 
  200|         G = state.risk_score.final if state.risk_score else 0.0
  201|         cfg = self.config
  202|         S_double = (G ** cfg.conf_alpha) * (C_double_real ** cfg.conf_beta)
  203|         S_single = (G ** cfg.conf_alpha) * (single["C"] ** cfg.conf_beta)
  204| 
  205|         bucket_double = _tier_bucket(S_double, cfg.tier_1_threshold, cfg.tier_2_threshold)
  206|         bucket_single = _tier_bucket(S_single, cfg.tier_1_threshold, cfg.tier_2_threshold)
  207|         flipped = bucket_double != bucket_single
  208| 
  209|         idx = state.current_candle_index
  210|         if flipped and _ProbeState.first_divergence_idx is None:
  211|             _ProbeState.first_divergence_idx = idx
  212|         post_divergence = (
  213|             _ProbeState.first_divergence_idx is not None and idx > _ProbeState.first_divergence_idx
  214|         )
  215| 
  216|         hist = getattr(state, "_probe_spread_sign_hist", [])
  217|         signs = [s for _, s in hist]
  218|         if len(signs) >= 2 and all(s == signs[0] and s != 0 for s in signs):
  219|             regime = "trend"
  220|         else:
  221|             regime = "chop"
  222| 
  223|         _ProbeState.records.append({
  224|             "candle_index": idx,
  225|             "timestamp": str(getattr(candle, "timestamp", "")),
  226|             "soft_conf_candle_num": state.soft_conf_candles,
  227|             "direction": state.direction.name if hasattr(state.direction, "name") else str(state.direction),
  228|             "atr_abs": state.atr_abs,
  229|             "regime": regime,
  230|             "double": {
  231|                 "ema_fast": check["ema_fast"], "ema_slow": check["ema_slow"],
  232|                 "f_mom": check["f_mom"], "C": C_double_real, "S": S_double, "tier": bucket_double,
  233|             },
  234|             "single": {
  235|                 "ema_fast": single["ema_fast"], "ema_slow": single["ema_slow"],
  236|                 "f_mom": single["f_mom"], "C": single["C"], "S": S_single, "tier": bucket_single,
  237|             },
  238|             "shared": {
  239|                 "G": G, "f_body": check["f_body"], "f_dist": check["f_dist"], "f_disp": check["f_disp"],
  240|             },
  241|             "flipped": flipped,
  242|             "post_divergence": post_divergence,
  243|             "self_consistency_err": err,
  244|         })
  245|         return C_double_real  # unchanged — live behavior is not altered
  246| 
  247|     EngineState.update_emas = patched_update_emas
  248|     UltronRiskEngine.compute_soft_confirmation = patched_compute_soft_confirmation
  249| 
  250|     def _restore():
  251|         EngineState.update_emas = orig_update_emas
  252|         UltronRiskEngine.compute_soft_confirmation = orig_compute_soft_confirmation
  253| 
  254|     return (_restore,)

### scripts.analysis.soft_conf_ema_double_update_probe:_recompute_C  (scripts/analysis/soft_conf_ema_double_update_probe.py:89-127)
   89| def _recompute_C(risk_engine: UltronRiskEngine, candle, state: EngineState,
   90|                   ema_fast: float, ema_slow: float) -> dict:
   91|     cfg = risk_engine.config
   92|     w_body, w_mom, w_dist, w_disp = cfg.conf_weights
   93| 
   94|     # 1. Body ratio
   95|     f_body = min(1.0, candle.body_ratio / cfg.confirmation_body_min)
   96| 
   97|     # 2. Smoothed momentum — EMA fast/slow spread normalised by ATR
   98|     dir_mult = 1.0 if state.direction == Direction.LONG else -1.0
   99|     mom_delta = (ema_fast - ema_slow) * dir_mult
  100|     f_mom = max(0.0, min(1.0, mom_delta / state.atr_abs)) if state.atr_abs > 0 else 0.0
  101| 
  102|     # 3. Non-linear distance decay
  103|     rng = state.active_range
  104|     static_ceiling = cfg.retest_depth_max * rng.size
  105|     atr_ceiling = cfg.retest_atr_depth_fraction * state.atr_abs if state.atr_abs > 0 else static_ceiling
  106|     adaptive_ceiling = max(static_ceiling, atr_ceiling)
  107|     if state.direction == Direction.LONG:
  108|         depth = abs(candle.close - rng.l_ref)
  109|     else:
  110|         depth = abs(rng.h_ref - candle.close)
  111|     f_dist = math.exp(-((depth / adaptive_ceiling) ** 2)) if adaptive_ceiling > 0 else 0.0
  112| 
  113|     # 4. Displacement strength
  114|     disp = state.displacement_candle
  115|     disp_move = abs(disp.close - disp.open) if disp else 0.0
  116|     f_disp = min(1.0, disp_move / (1.5 * state.atr_abs)) if state.atr_abs > 0 else 0.0
  117| 
  118|     C_linear = (w_body * f_body) + (w_mom * f_mom) + (w_dist * f_dist) + (w_disp * f_disp)
  119|     weak_link = min(f_body, f_mom)
  120|     C = (1.0 - cfg.weak_link_weight) * C_linear + cfg.weak_link_weight * weak_link
  121|     C = max(cfg.conf_floor, C)
  122| 
  123|     return {
  124|         "f_body": f_body, "f_mom": f_mom, "f_dist": f_dist, "f_disp": f_disp,
  125|         "ema_fast": ema_fast, "ema_slow": ema_slow, "spread": ema_fast - ema_slow,
  126|         "C_linear": C_linear, "weak_link": weak_link, "C": C,
  127|     }

### scripts.analysis.soft_conf_ema_double_update_probe:_tier_bucket  (scripts/analysis/soft_conf_ema_double_update_probe.py:130-135)
  130| def _tier_bucket(S: float, tier_1: float, tier_2: float) -> str:
  131|     if S >= tier_1:
  132|         return "TIER1"
  133|     if S >= tier_2:
  134|         return "TIER2"
  135|     return "REJECT"

### scripts.analysis.soft_conf_ema_double_update_probe:_summarize  (scripts/analysis/soft_conf_ema_double_update_probe.py:292-322)
  292| def _summarize(records: list) -> dict:
  293|     trend = [r for r in records if r["regime"] == "trend" and not r["post_divergence"]]
  294|     chop = [r for r in records if r["regime"] == "chop" and not r["post_divergence"]]
  295| 
  296|     def _mean_ratio(rows):
  297|         ratios = []
  298|         for r in rows:
  299|             s_single = r["single"]["ema_fast"] - r["single"]["ema_slow"]
  300|             s_double = r["double"]["ema_fast"] - r["double"]["ema_slow"]
  301|             if s_single != 0:
  302|                 ratios.append(s_double / s_single)
  303|         return round(sum(ratios) / len(ratios), 4) if ratios else None
  304| 
  305|     return {
  306|         "n_evaluations": len(records),
  307|         "n_trend": len(trend),
  308|         "n_chop": len(chop),
  309|         "n_flipped": sum(1 for r in records if r["flipped"]),
  310|         "n_post_divergence": sum(1 for r in records if r["post_divergence"]),
  311|         "first_divergence_idx": _ProbeState.first_divergence_idx,
  312|         "mean_spread_ratio_double_over_single_trend": _mean_ratio(trend),
  313|         "mean_spread_ratio_double_over_single_chop": _mean_ratio(chop),
  314|         "prediction": {
  315|             "claim": "trend spread compresses under double-update (~0.46x for ema_fast=2/ema_slow=5); "
  316|                      "chop spread inflates (~1.34x)",
  317|             "closed_form_alpha_eff_fast": round(2 * (2.0 / 3) - (2.0 / 3) ** 2, 6),
  318|             "closed_form_alpha_eff_slow": round(2 * (1.0 / 3) - (1.0 / 3) ** 2, 6),
  319|         },
  320|         "max_c_self_consistency_err": _ProbeState.max_c_self_consistency_err,
  321|         "n_compute_soft_confirmation_calls": _ProbeState.n_calls,
  322|     }

### scripts.analysis.soft_conf_ema_double_update_probe:_git_provenance  (scripts/analysis/soft_conf_ema_double_update_probe.py:264-285)
  264| def _git_provenance() -> dict:
  265|     try:
  266|         sha = subprocess.check_output(
  267|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT), text=True
  268|         ).strip()
  269|     except Exception:
  270|         sha = None
  271|     try:
  272|         dirty = bool(subprocess.check_output(
  273|             ["git", "status", "--porcelain"], cwd=str(_ROOT), text=True
  274|         ).strip())
  275|     except Exception:
  276|         dirty = None
  277|     return {
  278|         "git_sha": sha,
  279|         "tree_dirty": dirty,
  280|         "note": (
  281|             "tree_dirty=true means untracked/uncommitted files exist alongside git_sha "
  282|             "(see project_untracked_tree_divergence memory) — git_sha does not fully "
  283|             "characterise what ran; treat as best-effort provenance, not a clean pin."
  284|         ),
  285|     }

### scripts.analysis.soft_conf_ema_double_update_probe:_render_md  (scripts/analysis/soft_conf_ema_double_update_probe.py:385-416)
  385| def _render_md(a: dict) -> str:
  386|     s = a["summary"]
  387|     lines = [
  388|         "# Soft-Confirmation Double EMA Update Probe",
  389|         "",
  390|         f"**Instrument:** {a['instrument']}  **Config:** {a['config_version']}  "
  391|         f"**CSV SHA256:** {a['csv_sha256'][:16]}...",
  392|         f"**git_sha:** {a['provenance']['git_sha']}  **tree_dirty:** {a['provenance']['tree_dirty']}",
  393|         "",
  394|         "## Result",
  395|         f"- compute_soft_confirmation() calls: {s['n_compute_soft_confirmation_calls']}",
  396|         f"- Evaluations recorded: {s['n_evaluations']} (trend={s['n_trend']}, chop={s['n_chop']})",
  397|         f"- Tier-bucket flips (double vs single): {s['n_flipped']}",
  398|         f"- first_divergence_idx: {s['first_divergence_idx']}",
  399|         f"- post_divergence evaluations (indicative only): {s['n_post_divergence']}",
  400|         "",
  401|         "## Prediction check",
  402|         f"- claim: {s['prediction']['claim']}",
  403|         f"- mean spread ratio (double/single), trend-only, pre-divergence: "
  404|         f"{s['mean_spread_ratio_double_over_single_trend']}",
  405|         f"- mean spread ratio (double/single), chop-only, pre-divergence: "
  406|         f"{s['mean_spread_ratio_double_over_single_chop']}",
  407|         f"- closed-form alpha_eff (fast/slow): "
  408|         f"{s['prediction']['closed_form_alpha_eff_fast']} / {s['prediction']['closed_form_alpha_eff_slow']}",
  409|         "",
  410|         "## Self-consistency (probe reimplementation vs real compute_soft_confirmation)",
  411|         f"- max |C_reimplemented - C_real| over all calls: {s['max_c_self_consistency_err']:.2e}",
  412|         "",
  413|         "## Exactness boundary",
  414|         a["exactness_boundary"],
  415|     ]
  416|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.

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


============================== PACKET D-0215 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0215 (tier D) - root scripts.analysis.trade_intent_ownership_shadow:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> build_canonical_frame -> _ts_key -> canonical_row -> tp1_multiplier
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.trade_intent_ownership_shadow:main  (scripts/analysis/trade_intent_ownership_shadow.py:388-394)
  388| def main(argv: list[str] | None = None) -> int:
  389|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
  390|     ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
  391|     ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
  392|     args = ap.parse_args(argv)
  393|     run(args.csv, args.out)
  394|     return 0

### scripts.analysis.trade_intent_ownership_shadow:run  (scripts/analysis/trade_intent_ownership_shadow.py:141-385)
  141| def run(csv_path: Path, out_path: Path) -> dict[str, Any]:
  142|     version = get_active_version()
  143|     cfg = load_prod_config_from_registry(version, INSTRUMENT)
  144|     thr = float(cfg.breakout_disp_threshold)
  145| 
  146|     # L5: both arms share the engine's resolved threshold.
  147|     # EPIC-84: complete planner config from production; the threshold is the engine's.
  148|     from config_layer.execution_planner import planner_config_from_production
  149|     from config_layer.production_config import get_full_config_dict
  150|     planner = ExecutionPlannerV1_2(
  151|         {**planner_config_from_production(get_full_config_dict(), INSTRUMENT),
  152|          "breakout_disp_threshold": thr})
  153|     reject_unknown = bool(planner.config["reject_unknown_intent"])
  154| 
  155|     missing = [k for k in PLANNER_KEYS if k not in CANONICAL_FEATURES]
  156|     if missing:
  157|         raise SystemExit(f"planner keys absent from CANONICAL_FEATURES: {missing}")
  158| 
  159|     candles, _ = load_from_csv(csv_path)
  160|     ts_to_idx, feature_vectors, _ = build_canonical_frame(csv_path)
  161| 
  162|     engine = CRTEngine.from_production(cfg)
  163|     htf = HTFBuilder(4, INSTRUMENT)
  164|     initialized = False
  165| 
  166|     # Intercept build_trade so the trade-open subset is OBSERVED, not inferred from state.
  167|     trade_open_bars: set[str] = set()
  168|     orig_build = engine.executor.build_trade
  169| 
  170|     def build_trade_traced(state, risk_engine=None):  # type: ignore[no-untyped-def]
  171|         trade = orig_build(state, risk_engine)
  172|         if trade is not None:
  173|             rt = state.retest_candle
  174|             if rt is not None:
  175|                 trade_open_bars.add(_ts_key(rt.timestamp))
  176|         return trade
  177| 
  178|     engine.executor.build_trade = build_trade_traced  # type: ignore[method-assign]
  179| 
  180|     records: list[dict[str, Any]] = []
  181|     lookup_misses = 0
  182|     prev_cache_id: int | None = None
  183| 
  184|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  185|     _bar_frame = BarFeatureFrame.from_candles(candles)
  186|     for candle in candles:
  187|         completed = htf.push(candle)
  188|         if not initialized:
  189|             if completed:
  190|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, "UNKNOWN")
  191|                 initialized = True
  192|             continue
  193| 
  194|         engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  195| 
  196|         cache = engine.state.cached_features
  197|         if cache is None:
  198|             prev_cache_id = None
  199|             continue
  200|         # A NEWLY built cache means a retest confirmed on this bar (crt_engine_v2.py:1764/:1781).
  201|         if id(cache) == prev_cache_id:
  202|             continue
  203|         prev_cache_id = id(cache)
  204| 
  205|         key = _ts_key(candle.timestamp)
  206|         idx = ts_to_idx.get(key, -1)
  207|         if idx < 0:
  208|             # Same class as the T-16 miss: recorded, never zero-filled.
  209|             lookup_misses += 1
  210|             continue
  211| 
  212|         crow = canonical_row(feature_vectors, idx)
  213|         direction = engine.state.direction
  214|         dir_int = 1 if direction == Direction.LONG else (-1 if direction == Direction.SHORT else 0)
  215| 
  216|         intent_current = ExecutionEngine._derive_trade_intent(cache, thr, direction)  # EPIC-84 A3b
  217|         intent_c, reason_c = planner._derive_intent(crow, {"selected_direction": dir_int})
  218| 
  219|         records.append({
  220|             "timestamp": key,
  221|             "crt_state": engine.state.current_state.name,
  222|             "direction": direction.name,
  223|             # Filled in AFTER the loop: build_trade fires on a LATER bar than the retest
  224|             # confirmation (soft-confirmation window), so membership tested here would always
  225|             # be False. This is the bug that made the first run report 0 trade-opens.
  226|             "is_trade_open": None,
  227|             "arm_current": {
  228|                 "intent": intent_current,
  229|                 "tp1_atr_multiplier": tp1_multiplier(cfg, intent_current),
  230|                 "cache_keys": sorted(cache.keys()),
  231|                 # L2 made MEASURABLE rather than asserted: these are the quantities the CRT arm
  232|                 # actually gated on. `rd` here is FM-027 displacement_retrace; Arm C's `rd` is
  233|                 # FM-021 retest_depth. Recording both lets the write-up attribute disagreement
  234|                 # to definition vs coverage instead of guessing.
  235|                 "inputs": {
  236|                     "rd_fm027_displacement_retrace": float(cache.get("displacement_retrace", 0.0)),
  237|                     "disp_fm028_displacement_atr_ratio": float(
  238|                         cache.get("displacement_atr_ratio", 0.0)
  239|                     ),
  240|                     "body_ratio_displacement_candle": float(cache.get("body_ratio", 0.0)),
  241|                     "double_sweep": bool(cache.get("double_sweep", False)),
  242|                 },
  243|             },
  244|             "arm_c": {
  245|                 "intent": intent_c,
  246|                 "reason": reason_c,
  247|                 "tp1_atr_multiplier": (
  248|                     None if intent_c == "UNKNOWN" else tp1_multiplier(cfg, intent_c)
  249|                 ),
  250|                 "is_unknown": intent_c == "UNKNOWN",
  251|                 "would_reject": intent_c == "UNKNOWN" and reject_unknown,
  252|                 "inputs": {k: crow[k] for k in PLANNER_KEYS},
  253|             },
  254|             "labels_agree": intent_current.upper() == intent_c,
  255|             "tp1_changes": (
  256|                 intent_c == "UNKNOWN"
  257|                 or tp1_multiplier(cfg, intent_current) != tp1_multiplier(cfg, intent_c)
  258|             ),
  259|         })
  260| 
  261|     # Resolve the trade-open subset now that every build_trade call has been observed.
  262|     for r in records:
  263|         r["is_trade_open"] = r["timestamp"] in trade_open_bars
  264| 
  265|     # ── Non-vacuity: a shadow that measured nothing must fail LOUDLY (F-079/F-083 class) ──
  266|     if not records:
  267|         raise SystemExit(
  268|             "NON-VACUITY FAILURE: zero paired observations recorded. A shadow with no records "
  269|             "is indistinguishable from a shadow that agreed on everything. Refusing to emit an "
  270|             "artifact."
  271|         )
  272|     for r in records:
  273|         if not r["arm_current"]["intent"] or not r["arm_c"]["intent"]:
  274|             raise SystemExit(f"NON-VACUITY FAILURE: an arm did not run on record {r['timestamp']}")
  275| 
  276|     n = len(records)
  277|     cur = Counter(r["arm_current"]["intent"] for r in records)
  278|     arm_c = Counter(r["arm_c"]["intent"] for r in records)
  279|     confusion = Counter(
  280|         (r["arm_current"]["intent"], r["arm_c"]["intent"]) for r in records
  281|     )
  282|     n_unknown = sum(1 for r in records if r["arm_c"]["is_unknown"])
  283|     n_would_reject = sum(1 for r in records if r["arm_c"]["would_reject"])
  284|     n_disagree = sum(1 for r in records if not r["labels_agree"])
  285|     n_tp_changes = sum(1 for r in records if r["tp1_changes"])
  286|     opens = [r for r in records if r["is_trade_open"]]
  287| 
  288|     # Which QUANTITY gates the pullback band? Option A/B (bind the cache's missing keys, keep
  289|     # FM-027 as rd) and option C (switch wholesale to the pipeline's FM-021 retest_depth) are NOT
  290|     # equivalent -- they differ in the depth quantity, not only in reject semantics. Counting
  291|     # band occupancy under each makes that difference a measurement rather than an assertion.
  292|     band_fm027 = sum(
  293|         1 for r in records
  294|         if 0.3 <= r["arm_current"]["inputs"]["rd_fm027_displacement_retrace"] <= 0.7
  295|     )
  296|     band_fm021 = sum(1 for r in records if 0.3 <= r["arm_c"]["inputs"]["retest_depth"] <= 0.7)
  297| 
  298|     results = {
  299|         "P1_current_reversal_ge_90pct": cur.get("reversal", 0) / n >= 0.90,
  300|         "P2_current_zero_pullback": cur.get("pullback", 0) == 0,
  301|         "P3_argC_some_pullback": arm_c.get("PULLBACK", 0) >= 1,
  302|         "P4_argC_some_unknown": n_unknown >= 1,
  303|         "P5_n_insufficient": n < 30,
  304|     }
  305| 
  306|     artifact = {
  307|         "probe": "TRADE_INTENT_OWNERSHIP_SHADOW",
  308|         "version": "1.0.0",
  309|         "task_class": "OBSERVATION_ONLY",
  310|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  311|         "instrument": INSTRUMENT,
  312|         "csv_path": str(csv_path.relative_to(ROOT)),
  313|         "csv_sha256": _sha256(csv_path),
  314|         "active_version": version,
  315|         "schema_version": SCHEMA_VERSION,
  316|         "breakout_disp_threshold": thr,
  317|         "reject_unknown_intent": reject_unknown,
  318|         "n_candles": len(candles),
  319|         "n_records": n,
  320|         "n_trade_opens": len(opens),
  321|         "feature_lookup_misses": lookup_misses,
  322|         "arm_current_distribution": dict(cur),
  323|         "arm_c_distribution": dict(arm_c),
  324|         "confusion_matrix": {f"{a} -> {b}": c for (a, b), c in sorted(confusion.items())},
  325|         "n_labels_disagree": n_disagree,
  326|         "n_tp1_multiplier_changes": n_tp_changes,
  327|         "n_arm_c_unknown": n_unknown,
  328|         "n_arm_c_would_reject": n_would_reject,
  329|         "pullback_band_occupancy": {
  330|             "note": (
  331|                 "How many records sit in the 0.3-0.7 pullback depth band under EACH depth "
  332|                 "quantity. Option A/B keeps FM-027 (displacement_retrace, cross-candle retrace "
  333|                 "of the displacement body); option C switches to FM-021 (retest_depth, the "
  334|                 "pipeline quantity). A divergence here means the two options are not "
  335|                 "interchangeable."
  336|             ),
  337|             "fm027_displacement_retrace_in_band": band_fm027,
  338|             "fm021_retest_depth_in_band": band_fm021,
  339|             "n": n,
  340|         },
  341|         "trade_open_subset": [
  342|             {
  343|                 "timestamp": r["timestamp"],
  344|                 "arm_current": r["arm_current"]["intent"],
  345|                 "arm_c": r["arm_c"]["intent"],
  346|                 "tp1_current": r["arm_current"]["tp1_atr_multiplier"],
  347|                 "tp1_arm_c": r["arm_c"]["tp1_atr_multiplier"],
  348|                 "would_reject": r["arm_c"]["would_reject"],
  349|             }
  350|             for r in opens
  351|         ],
  352|         "predictions": PREDICTIONS,
  353|         "prediction_results": results,
  354|         "predictions_passed": sum(1 for v in results.values() if v),
  355|         "predictions_total": len(results),
  356|         "authority": "NONE. Mechanism observation only; no economic claim, no G001, no config change.",
  357|         "limitations": [
  358|             "L1 n is tiny -- measures MECHANISM, never economics.",
  359|             "L2 disagreement is PARTLY DEFINITIONAL: FM-027/FM-028 vs FM-021/FM-020, and "
  360|             "body_ratio differs in SUBJECT (displacement candle vs current bar).",
  361|             "L3 _derive_intent called directly, bypassing plan().",
  362|             "L4 XAUUSD only.",
  363|             "L5 both arms share the engine's resolved breakout_disp_threshold.",
  364|         ],
  365|         "records": records,
  366|     }
  367| 
  368|     out_path.parent.mkdir(parents=True, exist_ok=True)
  369|     out_path.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
  370| 
  371|     print(f"schema {SCHEMA_VERSION} | active {version} | thr {thr} | reject_unknown {reject_unknown}")
  372|     print(f"records (retest confirmations): {n}   trade-opens: {len(opens)}   lookup misses: {lookup_misses}")
  373|     print(f"arm CURRENT : {dict(cur)}")
  374|     print(f"arm C       : {dict(arm_c)}")
  375|     print("confusion   :")
  376|     for (a, b), c in sorted(confusion.items()):
  377|         print(f"   {a:10s} -> {b:10s}  {c}")
  378|     print(f"labels disagree: {n_disagree}/{n}   tp1 multiplier changes: {n_tp_changes}/{n}")
  379|     print(f"arm C UNKNOWN: {n_unknown}   would REJECT under option C: {n_would_reject}")
  380|     print(f"pullback band 0.3-0.7: FM-027 rd in-band {band_fm027}/{n}  vs  FM-021 retest_depth in-band {band_fm021}/{n}")
  381|     print("predictions:")
  382|     for k, v in results.items():
  383|         print(f"   {'PASS' if v else 'FAIL'}  {k}: {PREDICTIONS[k]}")
  384|     print(f"artifact -> {out_path.relative_to(ROOT)}")
  385|     return artifact

### scripts.analysis.trade_intent_ownership_shadow:build_canonical_frame  (scripts/analysis/trade_intent_ownership_shadow.py:112-128)
  112| def build_canonical_frame(csv_path: Path) -> tuple[dict[str, int], Any, dict]:
  113|     """Canonical rows + timestamp index, built the way backtest_v2 builds them.
  114| 
  115|     Reuses `FeaturePipeline.run()` (backtest_v2.py:2033-2034) and the same
  116|     `strftime("%Y-%m-%d %H:%M:%S")` key shape as `feature_ts_to_idx`
  117|     (backtest_v2.py:2053-2057), so a lookup here resolves the SAME row the runtime's
  118|     T-16 fail-closed lookup would resolve for that bar.
  119|     """
  120|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  121|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  122|     raw.columns = [c.lower() for c in raw.columns]
  123|     fp_cfg = get_prod_section("feature_pipeline")
  124|     enriched_df, feature_vectors = FeaturePipeline(raw, cfg=fp_cfg).run()
  125|     ts_to_idx = {
  126|         _ts_key(ts): i for i, ts in enumerate(pd.to_datetime(enriched_df["timestamp"]))
  127|     }
  128|     return ts_to_idx, feature_vectors, fp_cfg
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.execution_planner:ExecutionPlannerV1_2.__init__  src/config_layer/execution_planner.py:176  `def __init__(self, config: dict[str, Any]) -> None:`
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- features.bar_feature_frame:BarFeatureFrame.from_candles  src/features/bar_feature_frame.py:80  `def from_candles(cls, candles) -> "BarFeatureFrame":`  - Build the frame from the SAME candle sequence a caller feeds the engine (scripts that
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).
- config_layer.crt_engine_v2:ExecutionEngine._derive_trade_intent  src/config_layer/crt_engine_v2.py:2588  `def _derive_trade_intent(inputs: dict, breakout_disp_threshold: float,`  - Classify trade intent for TP1 multiplier selection (EPIC-84 A3b).
TRIVIAL (omitted, <= 4 lines): _ts_key, canonical_row, tp1_multiplier

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_production[2], ?.push[6], _sha256, load_from_csv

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


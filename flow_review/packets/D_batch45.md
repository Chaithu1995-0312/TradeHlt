EPIC-86 TIER D batch 45 (wave D1): 3 flows, ~1069 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0446#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0446#1/2 (tier D) - root scripts.research.gate0_tn_env_feasibility:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_units -> _geometry_ok -> _finite -> _has_tp2 -> _feature_complete -> _stream_y -> _bars_to_mfe
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.gate0_tn_env_feasibility:main  (scripts/research/gate0_tn_env_feasibility.py:141-641)  [WINDOW 141-490 of a 501-line function: names defined above line 141 are out of view - list them under Need to see, do not guess]
  141| def main(argv=None) -> int:
  142|     ap = argparse.ArgumentParser(description=__doc__)
  143|     ap.add_argument(
  144|         "--opportunities",
  145|         default="logs/BNBUSDT/bnbusdt_training_20260524/opportunities.jsonl",
  146|     )
  147|     ap.add_argument("--candles", default="data/BNBUSDT_M15.csv")
  148|     ap.add_argument("--instrument", default="BNBUSDT")
  149|     ap.add_argument("--pilot-n", type=int, default=150, help="geometry-complete pilot size [50,200]")
  150|     ap.add_argument("--max-scan", type=int, default=25000)
  151|     ap.add_argument("--max-forward", type=int, default=MAX_FORWARD)
  152|     ap.add_argument(
  153|         "--out-dir",
  154|         default=None,
  155|         help="default results/tradenet/gate0_feasibility/<run_id> + results/envelope/gate0_feasibility/<run_id>",
  156|     )
  157|     args = ap.parse_args(argv)
  158| 
  159|     pilot_n = max(50, min(200, int(args.pilot_n)))
  160|     opp_path = ROOT / args.opportunities
  161|     candle_path = ROOT / args.candles
  162|     if not opp_path.is_file():
  163|         print(f"ERROR: opportunities not found: {opp_path}")
  164|         return 2
  165|     if not candle_path.is_file():
  166|         print(f"ERROR: candles not found: {candle_path}")
  167|         return 2
  168| 
  169|     print(f"[gate0] loading opportunities scan_cap={args.max_scan} from {opp_path}")
  170|     raw = _load_units(opp_path, args.max_scan)
  171|     n_raw = len(raw)
  172| 
  173|     # ── census ────────────────────────────────────────────────────────────
  174|     n_geom = 0
  175|     n_tp2 = 0
  176|     n_feat = 0
  177|     n_closed_stream = 0
  178|     outcome_ctr: Counter = Counter()
  179|     for rec in raw:
  180|         if _geometry_ok(rec):
  181|             n_geom += 1
  182|             if _has_tp2(rec):
  183|                 n_tp2 += 1
  184|         if _feature_complete(rec):
  185|             n_feat += 1
  186|         oc = str(rec.get("outcome", "")).upper()
  187|         if oc and oc not in ("", "UNKNOWN", "NONE"):
  188|             n_closed_stream += 1
  189|             outcome_ctr[oc] += 1
  190| 
  191|     print(f"[gate0] n_raw={n_raw} n_geometry={n_geom} n_feat38={n_feat} n_stream_outcome={n_closed_stream}")
  192| 
  193|     print(f"[gate0] loading candles {candle_path}")
  194|     candles, ts_to_idx, _ = load_candles(candle_path)
  195|     n_candles = len(candles)
  196| 
  197|     # OHLCV coverage among geometry-complete
  198|     n_ts_hit = 0
  199|     n_future_ok = 0
  200|     geom_units = [r for r in raw if _geometry_ok(r)]
  201|     for rec in geom_units:
  202|         ts = str(rec["timestamp"]).replace("T", " ").strip()
  203|         idx = ts_to_idx.get(ts)
  204|         if idx is None:
  205|             continue
  206|         n_ts_hit += 1
  207|         if idx + 1 < n_candles and (n_candles - (idx + 1)) >= 1:
  208|             # at least 1 future bar; full horizon preferred
  209|             if (n_candles - (idx + 1)) >= args.max_forward:
  210|                 n_future_ok += 1
  211|             else:
  212|                 n_future_ok += 1  # partial future still walkable; count separately below
  213| 
  214|     # refine future: full max_forward
  215|     n_future_full = 0
  216|     for rec in geom_units:
  217|         ts = str(rec["timestamp"]).replace("T", " ").strip()
  218|         idx = ts_to_idx.get(ts)
  219|         if idx is None:
  220|             continue
  221|         if (n_candles - (idx + 1)) >= args.max_forward:
  222|             n_future_full += 1
  223| 
  224|     # ── pilot walk ────────────────────────────────────────────────────────
  225|     pilot: list[dict] = []
  226|     skips = Counter()
  227|     exceptions: list[str] = []
  228| 
  229|     for rec in geom_units:
  230|         if len(pilot) >= pilot_n:
  231|             break
  232|         if not _feature_complete(rec):
  233|             skips["no_features"] += 1
  234|             # still allow walk for geometry feasibility; features tracked separately
  235|         ts = str(rec["timestamp"]).replace("T", " ").strip()
  236|         idx = ts_to_idx.get(ts)
  237|         if idx is None:
  238|             skips["no_candle_ts"] += 1
  239|             continue
  240|         try:
  241|             oc = honest_outcome(rec, candles, ts_to_idx)
  242|         except Exception as e:  # noqa: BLE001 — catalogue, don't crash pilot
  243|             exceptions.append(f"honest_outcome: {type(e).__name__}: {e}")
  244|             skips["walk_exception"] += 1
  245|             continue
  246|         if oc is None:
  247|             skips["honest_none"] += 1
  248|             continue
  249| 
  250|         direction = str(rec["direction"]).lower()
  251|         entry = float(rec["entry"])
  252|         sl = float(rec["sl"])
  253|         risk = abs(entry - sl)
  254|         future = candles[idx + 1 : idx + 1 + args.max_forward]
  255|         try:
  256|             # exit-agnostic envelope substrate
  257|             sig_env = Signal(
  258|                 instrument=args.instrument,
  259|                 timestamp=candles[idx].timestamp,
  260|                 entry_index=idx,
  261|                 direction=direction,
  262|                 entry=entry,
  263|                 sl_atr_mult=1.0,
  264|                 tp_atr_mult=1.0,
  265|                 atr=risk,
  266|             )
  267|             hexc = horizon_excursion(sig_env, future, max_forward=args.max_forward)
  268|         except Exception as e:  # noqa: BLE001
  269|             exceptions.append(f"horizon_excursion: {type(e).__name__}: {e}")
  270|             skips["hexc_exception"] += 1
  271|             continue
  272| 
  273|         stream = _stream_y(rec)
  274|         # TradeNet clean heads
  275|         y_tp1 = 1.0 if oc.outcome == "TP_HIT" else 0.0
  276|         # TP2: geometric MFE>=2R before/at exit path — use horizon reached_2r as pilot surrogate
  277|         # when unit has no tp2 field (documented in report)
  278|         y_tp2 = 1.0 if hexc.get("reached_2r") else 0.0
  279|         y_survives = 1.0 if oc.reached_1r else 0.0
  280| 
  281|         mfe_r = (oc.mfe / risk) if risk > 0 else None
  282|         mae_r_heat = (abs(oc.mae) / risk) if risk > 0 else None
  283|         # exit-agnostic (envelope primary)
  284|         env_mfe_r = hexc["mfe_r"]
  285|         env_mae_r = abs(hexc["mae_r"]) if hexc["mae_r"] is not None else None
  286|         ttm = _bars_to_mfe(direction, entry, future, oc.mfe if oc.mfe > 0 else env_mfe_r * risk)
  287| 
  288|         pilot.append(
  289|             {
  290|                 "timestamp": ts,
  291|                 "direction": direction,
  292|                 "risk": risk,
  293|                 "feature_complete": _feature_complete(rec),
  294|                 "has_tp2_field": _has_tp2(rec),
  295|                 "stream": stream,
  296|                 "clean": {
  297|                     "outcome": oc.outcome,
  298|                     "y_tp1": y_tp1,
  299|                     "y_tp2_surrogate_reached_2r": y_tp2,
  300|                     "y_survives_be": y_survives,
  301|                     "rr_achieved": oc.rr_achieved,
  302|                     "mfe_r_path": mfe_r,
  303|                     "mae_r_heat_path": mae_r_heat,
  304|                     "holding_bars": oc.duration_candles,
  305|                     "time_to_tp": oc.time_to_tp,
  306|                     "time_to_failure": oc.time_to_failure,
  307|                 },
  308|                 "envelope": {
  309|                     "mfe_r": env_mfe_r,
  310|                     "mae_r_heat": env_mae_r,
  311|                     "reached_1r": hexc["reached_1r"],
  312|                     "reached_2r": hexc["reached_2r"],
  313|                     "bars_to_first_1r": hexc["bars_to_first_1r"],
  314|                     "time_to_mfe_est": ttm,
  315|                     "holding_under_walk": oc.duration_candles,
  316|                     "expired_timeout": 1.0 if oc.outcome == "TIMEOUT" else 0.0,
  317|                 },
  318|             }
  319|         )
  320| 
  321|     n_pilot = len(pilot)
  322|     print(f"[gate0] pilot_ok={n_pilot} skips={dict(skips)} exceptions={len(exceptions)}")
  323| 
  324|     # ── agreement (TN) ────────────────────────────────────────────────────
  325|     agree_tp1 = agree_surv = n_surv_both = 0
  326|     stream_mfe_vs_path = []
  327|     for p in pilot:
  328|         if p["stream"]["y_tp1"] == p["clean"]["y_tp1"]:
  329|             agree_tp1 += 1
  330|         if p["stream"]["y_survives_be"] is not None:
  331|             n_surv_both += 1
  332|             if p["stream"]["y_survives_be"] == p["clean"]["y_survives_be"]:
  333|                 agree_surv += 1
  334|         if p["stream"]["mfe"] is not None and p["clean"]["mfe_r_path"] is not None:
  335|             stream_mfe_r = p["stream"]["mfe"] / p["risk"] if p["risk"] else None
  336|             if stream_mfe_r is not None:
  337|                 stream_mfe_vs_path.append(abs(stream_mfe_r - p["clean"]["mfe_r_path"]))
  338| 
  339|     agree_tp1_rate = agree_tp1 / n_pilot if n_pilot else None
  340|     agree_surv_rate = agree_surv / n_surv_both if n_surv_both else None
  341| 
  342|     # ── base rates & envelope quantiles ───────────────────────────────────
  343|     y_tp1_rate = sum(p["clean"]["y_tp1"] for p in pilot) / n_pilot if n_pilot else None
  344|     y_surv_rate = sum(p["clean"]["y_survives_be"] for p in pilot) / n_pilot if n_pilot else None
  345|     y_tp2_rate = sum(p["clean"]["y_tp2_surrogate_reached_2r"] for p in pilot) / n_pilot if n_pilot else None
  346|     timeout_rate = sum(p["envelope"]["expired_timeout"] for p in pilot) / n_pilot if n_pilot else None
  347| 
  348|     env_mfe = [p["envelope"]["mfe_r"] for p in pilot if p["envelope"]["mfe_r"] is not None]
  349|     env_mae = [p["envelope"]["mae_r_heat"] for p in pilot if p["envelope"]["mae_r_heat"] is not None]
  350|     hold = [float(p["clean"]["holding_bars"]) for p in pilot]
  351|     ttm_vals = [float(p["envelope"]["time_to_mfe_est"]) for p in pilot if p["envelope"]["time_to_mfe_est"]]
  352| 
  353|     # correlation-ish: path survives_be vs env mfe_r (point-biserial via means)
  354|     mfe_surv = [p["envelope"]["mfe_r"] for p in pilot if p["clean"]["y_survives_be"] == 1.0]
  355|     mfe_die = [p["envelope"]["mfe_r"] for p in pilot if p["clean"]["y_survives_be"] == 0.0]
  356| 
  357|     feat_ok_pilot = sum(1 for p in pilot if p["feature_complete"])
  358|     tp2_field_pilot = sum(1 for p in pilot if p["has_tp2_field"])
  359| 
  360|     # ── power extrapolation ───────────────────────────────────────────────
  361|     # pass rate among scanned geometry units that also have candle + walk
  362|     geom_with_ts = n_ts_hit
  363|     walk_pass = n_pilot / max(1, min(len(geom_units), pilot_n + sum(skips.values())))
  364|     # better: among first K geometry units attempted until pilot filled
  365|     attempted = n_pilot + skips["no_candle_ts"] + skips["honest_none"] + skips["walk_exception"] + skips["hexc_exception"]
  366|     pass_rate = n_pilot / attempted if attempted else 0.0
  367|     # full file estimate: file is huge; use stream closed count from scan + pass_rate
  368|     # Prefer: fraction of scan that is geometry * future * features
  369|     frac_geom = n_geom / n_raw if n_raw else 0.0
  370|     frac_feat = n_feat / n_raw if n_raw else 0.0
  371|     frac_future = n_future_full / n_geom if n_geom else 0.0
  372|     # rough expected clean units on scanned window
  373|     expected_clean_scan = int(n_raw * frac_geom * frac_future * min(1.0, frac_feat / max(frac_geom, 1e-9)) * pass_rate)
  374|     # full file size estimate via line count sample
  375|     file_bytes = opp_path.stat().st_size
  376|     avg_line = file_bytes / max(1, n_raw) if n_raw < args.max_scan else file_bytes / args.max_scan
  377|     # if we hit max_scan, estimate total lines
  378|     if n_raw >= args.max_scan:
  379|         est_total_lines = int(file_bytes / max(avg_line, 1))
  380|         # header lines negligible
  381|         scale = est_total_lines / n_raw
  382|         expected_clean_full = int(expected_clean_scan * scale)
  383|     else:
  384|         est_total_lines = n_raw
  385|         expected_clean_full = expected_clean_scan
  386| 
  387|     # ── Q answers ─────────────────────────────────────────────────────────
  388|     q = {}
  389|     q["G0-Q1"] = {
  390|         "question": "trade_decision population keys exist?",
  391|         "practical": n_raw > 0 and n_geom > 0,
  392|         "evidence": {
  393|             "source": str(args.opportunities),
  394|             "n_raw_scanned": n_raw,
  395|             "unit_keys_present": ["timestamp", "direction", "entry", "sl", "tp", "features", "outcome", "mfe", "mae"],
  396|             "note": "Population is opportunity/detection stream (F-022 class) — units are entry+geometry rows, not verified trade ledger. Usable as trade_decision candidates for clean re-label.",
  397|         },
  398|     }
  399|     q["G0-Q2"] = {
  400|         "question": "entry/SL/TP1 reconstructable?",
  401|         "practical": (n_geom / n_raw if n_raw else 0) >= 0.80,
  402|         "evidence": {
  403|             "n_geometry_ok": n_geom,
  404|             "pct_geometry": round(100 * n_geom / n_raw, 2) if n_raw else None,
  405|             "n_with_tp2_field": n_tp2,
  406|             "pct_tp2_field": round(100 * n_tp2 / n_geom, 2) if n_geom else 0.0,
  407|             "tp2_note": "tp2 field almost/never present → three-head needs surrogate (MFE>=2R) or two-head protocol freeze at GATE-L",
  408|             "pilot_tp2_field": tp2_field_pilot,
  409|         },
  410|     }
  411|     q["G0-Q3"] = {
  412|         "question": "OHLCV for forward_walk after entry?",
  413|         "practical": (n_future_full / n_geom if n_geom else 0) >= 0.90 or (n_ts_hit / n_geom if n_geom else 0) >= 0.90,
  414|         "evidence": {
  415|             "candle_path": str(args.candles),
  416|             "n_candles": n_candles,
  417|             "n_geometry": n_geom,
  418|             "n_timestamp_matched": n_ts_hit,
  419|             "pct_ts_match": round(100 * n_ts_hit / n_geom, 2) if n_geom else None,
  420|             "n_future_full_horizon": n_future_full,
  421|             "pct_future_full": round(100 * n_future_full / n_geom, 2) if n_geom else None,
  422|             "max_forward": args.max_forward,
  423|         },
  424|     }
  425|     q["G0-Q4"] = {
  426|         "question": "38-dim features@decision attachable?",
  427|         "practical": (n_feat / n_raw if n_raw else 0) >= 0.80 or feat_ok_pilot / max(n_pilot, 1) >= 0.80,
  428|         "evidence": {
  429|             "n_feature_complete_scan": n_feat,
  430|             "pct_feature_complete_scan": round(100 * n_feat / n_raw, 2) if n_raw else None,
  431|             "pilot_feature_complete": feat_ok_pilot,
  432|             "pilot_feature_pct": round(100 * feat_ok_pilot / n_pilot, 2) if n_pilot else None,
  433|             "pit_note": "Stored opportunity features are pre-computed; F-051 centered-swing era may apply to historical JSONL — GATE-L must stamp pit_status.",
  434|         },
  435|     }
  436|     q["G0-Q5"] = {
  437|         "question": "pilot clean re-derive works end-to-end?",
  438|         "practical": n_pilot >= 50 and len(exceptions) == 0,
  439|         "evidence": {
  440|             "n_pilot": n_pilot,
  441|             "target_pilot_n": pilot_n,
  442|             "skips": dict(skips),
  443|             "exception_count": len(exceptions),
  444|             "exception_samples": exceptions[:5],
  445|             "clean_base_rates": {
  446|                 "y_tp1": y_tp1_rate,
  447|                 "y_tp2_surrogate": y_tp2_rate,
  448|                 "y_survives_be": y_surv_rate,
  449|                 "timeout_rate": timeout_rate,
  450|             },
  451|         },
  452|     }
  453|     q["G0-Q6"] = {
  454|         "question": "contamination/agreement vs stream (diagnostic)?",
  455|         "practical": True,  # always informative
  456|         "evidence": {
  457|             "agree_tp1_rate": agree_tp1_rate,
  458|             "agree_survives_be_rate": agree_surv_rate,
  459|             "n_survives_comparable": n_surv_both,
  460|             "mean_abs_stream_mfe_r_minus_path_mfe_r": (
  461|                 round(sum(stream_mfe_vs_path) / len(stream_mfe_vs_path), 4) if stream_mfe_vs_path else None
  462|             ),
  463|             "note": "Low agreement strengthens need for clean y (F-022); does not fail feasibility.",
  464|         },
  465|     }
  466|     q["G0-Q7"] = {
  467|         "question": "powered train n plausible after filters?",
  468|         "practical": expected_clean_full >= 500 or expected_clean_scan >= 500,
  469|         "evidence": {
  470|             "est_total_opportunity_lines": est_total_lines,
  471|             "expected_clean_on_scan": expected_clean_scan,
  472|             "expected_clean_full_file": expected_clean_full,
  473|             "gate_l_floor_default": 500,
  474|             "pass_rate_pilot_attempt": round(pass_rate, 4),
  475|             "frac_geometry": round(frac_geom, 4),
  476|             "frac_future_full": round(frac_future, 4),
  477|             "frac_features": round(frac_feat, 4),
  478|         },
  479|     }
  480|     q["G0-Q8"] = {
  481|         "question": "engineering cost of full GATE-L builder?",
  482|         "practical": True,
  483|         "evidence": {
  484|             "reuse": [
  485|                 "research.zone_label_audit.honest_outcome",
  486|                 "research.measurement.forward_walk",
  487|                 "research.measurement.horizon_excursion",
  488|                 "features.dataset_builder.extract_feature_vector",
  489|                 "scripts/analysis/bnbusdt_trade_anatomy.load_candles",
  490|             ],
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_label_audit:honest_outcome  src/research/zone_label_audit.py:66  `def honest_outcome(opp: dict, candles, ts_to_idx) -> object | None:`  - Re-derive one opportunity's HONEST outcome via forward_walk(intrabar_fixed).
- research.measurement.forward_walk:horizon_excursion  src/research/measurement/forward_walk.py:362  `def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:`  - [forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.
- scripts.research.gate0_tn_env_feasibility:_pct  scripts/research/gate0_tn_env_feasibility.py:41  `def _pct(xs: list[float], p: float) -> float | None:`
- scripts.research.gate0_tn_env_feasibility:_render_tn_report  scripts/research/gate0_tn_env_feasibility.py:644  `def _render_tn_report(s: dict) -> str:`
- scripts.research.gate0_tn_env_feasibility:_render_env_report  scripts/research/gate0_tn_env_feasibility.py:723  `def _render_env_report(s: dict) -> str:`
TRIVIAL (omitted, <= 4 lines): _has_tp2

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
load_candles, research.contracts.Signal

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


============================== PACKET D-0446#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0446#2/2 (tier D) - root scripts.research.gate0_tn_env_feasibility:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_units -> _geometry_ok -> _finite -> _has_tp2 -> _feature_complete -> _stream_y -> _bars_to_mfe
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.gate0_tn_env_feasibility:main  (scripts/research/gate0_tn_env_feasibility.py:141-641)  [WINDOW 461-641 of a 501-line function: names defined above line 461 are out of view - list them under Need to see, do not guess]
  141| def main(argv=None) -> int:
  142|     ap = argparse.ArgumentParser(description=__doc__)
  143|     ap.add_argument(
  144|         "--opportunities",
  145|         default="logs/BNBUSDT/bnbusdt_training_20260524/opportunities.jsonl",
  146|     )
  147|     ap.add_argument("--candles", default="data/BNBUSDT_M15.csv")
  ...
  461|                 round(sum(stream_mfe_vs_path) / len(stream_mfe_vs_path), 4) if stream_mfe_vs_path else None
  462|             ),
  463|             "note": "Low agreement strengthens need for clean y (F-022); does not fail feasibility.",
  464|         },
  465|     }
  466|     q["G0-Q7"] = {
  467|         "question": "powered train n plausible after filters?",
  468|         "practical": expected_clean_full >= 500 or expected_clean_scan >= 500,
  469|         "evidence": {
  470|             "est_total_opportunity_lines": est_total_lines,
  471|             "expected_clean_on_scan": expected_clean_scan,
  472|             "expected_clean_full_file": expected_clean_full,
  473|             "gate_l_floor_default": 500,
  474|             "pass_rate_pilot_attempt": round(pass_rate, 4),
  475|             "frac_geometry": round(frac_geom, 4),
  476|             "frac_future_full": round(frac_future, 4),
  477|             "frac_features": round(frac_feat, 4),
  478|         },
  479|     }
  480|     q["G0-Q8"] = {
  481|         "question": "engineering cost of full GATE-L builder?",
  482|         "practical": True,
  483|         "evidence": {
  484|             "reuse": [
  485|                 "research.zone_label_audit.honest_outcome",
  486|                 "research.measurement.forward_walk",
  487|                 "research.measurement.horizon_excursion",
  488|                 "features.dataset_builder.extract_feature_vector",
  489|                 "scripts/analysis/bnbusdt_trade_anatomy.load_candles",
  490|             ],
  491|             "new_work": [
  492|                 "versioned clean JSONL/parquet writer + protocol_hash sidecar",
  493|                 "multi-instrument driver",
  494|                 "tp2 policy freeze (surrogate vs two-head)",
  495|                 "pit_status stamping / optional re-emit",
  496|             ],
  497|             "est_effort": "1–3 engineering days for TN GATE-L builder; +0.5–1 day for ENV labels sharing same walk",
  498|             "risks": ["F-051 PIT on stored features", "tp2 geometry absent", "F-022 stream must stay diagnostic-only"],
  499|         },
  500|     }
  501|     q["G0-Q9"] = {
  502|         "question": "worth it now?",
  503|         "practical": True,
  504|         "evidence": {
  505|             "rationale": (
  506|                 "User explicitly chartered TN GATE-0 + ENV-0 together after accepting ENV_ARCH_V1. "
  507|                 "F-005 TradeNet unwired + F-045/F-059 label contamination block any KEEP/RETIRE without clean y. "
  508|                 "Envelope design accepted; without clean MFE/MAE/holding labels ENV cannot leave design freeze. "
  509|                 "F-001 still binds (governance/throughput > intelligence) but measuring honesty of existing "
  510|                 "predictive surfaces is high knowledge-ROI and unblocks both ladders without spine wire."
  511|             ),
  512|             "worth_now": True,
  513|             "authority_if_go": "GATE-L / ENV-L research builders only — no train promote, no neural_fn, no planner attach",
  514|         },
  515|     }
  516| 
  517|     # ENV-specific summary
  518|     env_summary = {
  519|         "n_pilot": n_pilot,
  520|         "quantiles": {
  521|             "mfe_r": {"q50": _pct(env_mfe, 50), "q80": _pct(env_mfe, 80), "q20": _pct(env_mfe, 20)},
  522|             "mae_r_heat": {"q50": _pct(env_mae, 50), "q80": _pct(env_mae, 80), "q20": _pct(env_mae, 20)},
  523|             "holding_bars_walk": {"q50": _pct(hold, 50), "q80": _pct(hold, 80)},
  524|             "time_to_mfe_est": {"q50": _pct(ttm_vals, 50), "q80": _pct(ttm_vals, 80), "n": len(ttm_vals)},
  525|         },
  526|         "timeout_rate": timeout_rate,
  527|         "mean_mfe_r_when_survives_be": round(sum(mfe_surv) / len(mfe_surv), 4) if mfe_surv else None,
  528|         "mean_mfe_r_when_not": round(sum(mfe_die) / len(mfe_die), 4) if mfe_die else None,
  529|         "label_defs": {
  530|             "y_mfe_r": "horizon_excursion mfe_r (exit-agnostic, primary envelope)",
  531|             "y_mae_r_heat": "abs(horizon_excursion mae_r)",
  532|             "y_holding_bars": "forward_walk duration_candles under intrabar_fixed + unit SL/TP",
  533|             "y_time_to_mfe": "bars until path MFE first attained",
  534|             "y_survives_be_link": "forward_walk.reached_1r (TradeNet head; correlated with envelope mfe)",
  535|         },
  536|         "non_constant": bool(env_mfe) and (max(env_mfe) - min(env_mfe) > 1e-6),
  537|         "feasible_labels": n_pilot >= 50 and bool(env_mfe) and (max(env_mfe) > min(env_mfe)),
  538|     }
  539| 
  540|     # Verdicts
  541|     q1_5_ok = all(q[k]["practical"] for k in ("G0-Q1", "G0-Q2", "G0-Q3", "G0-Q4", "G0-Q5"))
  542|     q7_ok = q["G0-Q7"]["practical"]
  543|     q8_ok = q["G0-Q8"]["practical"]
  544|     q9_worth = bool(q["G0-Q9"]["evidence"]["worth_now"])
  545| 
  546|     if not q1_5_ok:
  547|         tn_verdict = "INFEASIBLE_STOP"
  548|     elif not q7_ok:
  549|         tn_verdict = "INFEASIBLE_STOP"  # or plan multi-window — if scan expects <500 but full file large, check
  550|     elif q9_worth:
  551|         tn_verdict = "FEASIBLE_GO"
  552|     else:
  553|         tn_verdict = "FEASIBLE_DEFER"
  554| 
  555|     # Soften Q7: if full-file expected >= 500 even if scan window small
  556|     if tn_verdict == "INFEASIBLE_STOP" and expected_clean_full >= 500 and q1_5_ok:
  557|         tn_verdict = "FEASIBLE_GO" if q9_worth else "FEASIBLE_DEFER"
  558|         q["G0-Q7"]["practical"] = True
  559|         q["G0-Q7"]["evidence"]["note"] = "Re-evaluated practical via full-file extrapolation"
  560| 
  561|     if env_summary["feasible_labels"] and q1_5_ok and expected_clean_full >= 500:
  562|         env_verdict = "FEASIBLE_GO" if q9_worth else "FEASIBLE_DEFER"
  563|     elif env_summary["feasible_labels"] and q1_5_ok:
  564|         env_verdict = "FEASIBLE_GO" if (q9_worth and expected_clean_full >= 200) else "FEASIBLE_DEFER"
  565|     else:
  566|         env_verdict = "INFEASIBLE_STOP"
  567| 
  568|     summary = {
  569|         "run_id": RUN_ID,
  570|         "created_utc": datetime.now(timezone.utc).isoformat(),
  571|         "instrument": args.instrument,
  572|         "opportunities": str(args.opportunities),
  573|         "candles": str(args.candles),
  574|         "exit_model": "intrabar_fixed",
  575|         "max_forward": args.max_forward,
  576|         "cost_note": "12 bps not applied to pilot heads (label geometry only)",
  577|         "authority": "NONE — GATE-0 / ENV-0 feasibility only; no train/wire/promote",
  578|         "census": {
  579|             "n_raw_scanned": n_raw,
  580|             "n_geometry": n_geom,
  581|             "n_feature_complete": n_feat,
  582|             "n_stream_outcome": n_closed_stream,
  583|             "outcome_top": outcome_ctr.most_common(8),
  584|             "n_candles": n_candles,
  585|             "n_ts_match": n_ts_hit,
  586|             "n_future_full": n_future_full,
  587|             "est_total_lines": est_total_lines,
  588|             "expected_clean_full": expected_clean_full,
  589|         },
  590|         "pilot": {
  591|             "n": n_pilot,
  592|             "skips": dict(skips),
  593|             "exception_count": len(exceptions),
  594|         },
  595|         "tn_questions": q,
  596|         "tn_verdict": tn_verdict,
  597|         "env_summary": env_summary,
  598|         "env_verdict": env_verdict,
  599|         "shared_notes": {
  600|             "population_class": "opportunities detection stream (F-022) — clean y via forward_walk only",
  601|             "tp2_policy": "no tp2 field; pilot used horizon reached_2r surrogate",
  602|             "envelope_shares_walk": True,
  603|         },
  604|     }
  605| 
  606|     # ── write artifacts ───────────────────────────────────────────────────
  607|     tn_dir = ROOT / "results" / "tradenet" / "gate0_feasibility" / RUN_ID
  608|     env_dir = ROOT / "results" / "envelope" / "gate0_feasibility" / RUN_ID
  609|     if args.out_dir:
  610|         base = ROOT / args.out_dir
  611|         tn_dir = base / "tradenet"
  612|         env_dir = base / "envelope"
  613|     tn_dir.mkdir(parents=True, exist_ok=True)
  614|     env_dir.mkdir(parents=True, exist_ok=True)
  615| 
  616|     pilot_path = tn_dir / "pilot_summary.json"
  617|     pilot_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
  618|     (env_dir / "pilot_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
  619| 
  620|     tn_report = _render_tn_report(summary)
  621|     env_report = _render_env_report(summary)
  622|     (tn_dir / "report.md").write_text(tn_report, encoding="utf-8")
  623|     (env_dir / "report.md").write_text(env_report, encoding="utf-8")
  624|     # also copy to docs/governance for durable pointer
  625|     gov_tn = ROOT / "docs" / "governance" / f"tradenet_gate0_feasibility-{RUN_ID}.md"
  626|     gov_env = ROOT / "docs" / "governance" / f"envelope_gate0_feasibility-{RUN_ID}.md"
  627|     gov_tn.write_text(tn_report, encoding="utf-8")
  628|     gov_env.write_text(env_report, encoding="utf-8")
  629|     # latest pointers
  630|     (ROOT / "docs" / "governance" / "tradenet_gate0_feasibility.LATEST.md").write_text(
  631|         tn_report, encoding="utf-8"
  632|     )
  633|     (ROOT / "docs" / "governance" / "envelope_gate0_feasibility.LATEST.md").write_text(
  634|         env_report, encoding="utf-8"
  635|     )
  636| 
  637|     print(f"[gate0] TN_VERDICT={tn_verdict}  ENV_VERDICT={env_verdict}")
  638|     print(f"[gate0] wrote {tn_dir}")
  639|     print(f"[gate0] wrote {env_dir}")
  640|     print(f"[gate0] docs {gov_tn.name} / {gov_env.name}")
  641|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_label_audit:honest_outcome  src/research/zone_label_audit.py:66  `def honest_outcome(opp: dict, candles, ts_to_idx) -> object | None:`  - Re-derive one opportunity's HONEST outcome via forward_walk(intrabar_fixed).
- research.measurement.forward_walk:horizon_excursion  src/research/measurement/forward_walk.py:362  `def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:`  - [forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.
- scripts.research.gate0_tn_env_feasibility:_pct  scripts/research/gate0_tn_env_feasibility.py:41  `def _pct(xs: list[float], p: float) -> float | None:`
- scripts.research.gate0_tn_env_feasibility:_render_tn_report  scripts/research/gate0_tn_env_feasibility.py:644  `def _render_tn_report(s: dict) -> str:`
- scripts.research.gate0_tn_env_feasibility:_render_env_report  scripts/research/gate0_tn_env_feasibility.py:723  `def _render_env_report(s: dict) -> str:`
TRIVIAL (omitted, <= 4 lines): _has_tp2

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
load_candles, research.contracts.Signal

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


============================== PACKET D-0447 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0447 (tier D) - root scripts.research.gate_measurement_m_gate_01:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_arm
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-070: M-GATE-01: on the active config epoch, the 4-engine fusion gate vetoes 0/30 CRT-committed entries across crypto majors — F-037's recorded 14

CODE (only these functions are under review; STUBS are context only)
### scripts.research.gate_measurement_m_gate_01:main  (scripts/research/gate_measurement_m_gate_01.py:124-213)
  124| def main() -> int:
  125|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  126|     per_instrument: dict[str, dict] = {}
  127|     hard_stops: list[str] = []
  128| 
  129|     for instrument in INSTRUMENTS:
  130|         log.warning("=== %s ===", instrument)
  131|         off = _run_arm(instrument, env_override="0", arm_name="off")
  132|         on = _run_arm(instrument, env_override=None, arm_name="on")
  133| 
  134|         # --- non-vacuity guard: hard stop, do not silently trust a zero-call ON arm ---
  135|         if on["engine_runner_run_call_count"] == 0:
  136|             hard_stops.append(
  137|                 f"{instrument}: ON arm made 0 EngineRunner.run() calls — the fusion gate did "
  138|                 "NOT engage; every ON-arm number for this instrument is VACUOUS and must not "
  139|                 "be trusted (this is exactly the F-037 original-probe failure mode)."
  140|             )
  141| 
  142|         off_idx = set(off["entry_indices"])
  143|         on_idx = set(on["entry_indices"])
  144|         subset_holds = on_idx.issubset(off_idx)
  145| 
  146|         entry = {
  147|             "off": off,
  148|             "on": on,
  149|             "on_subset_of_off": subset_holds,
  150|             "removed_by_gate_indices": sorted(off_idx - on_idx),
  151|             "added_by_gate_indices": sorted(on_idx - off_idx),  # should be empty if veto-only
  152|         }
  153| 
  154|         if instrument in F037_RECORDED_GATE_ON:
  155|             expected_on = F037_RECORDED_GATE_ON[instrument]
  156|             expected_off = F037_RECORDED_GATE_OFF[instrument]
  157|             entry["f037_reconciliation"] = {
  158|                 "expected_gate_on_trades": expected_on,
  159|                 "measured_gate_on_trades": on["n_entries"],
  160|                 "on_matches_f037": on["n_entries"] == expected_on,
  161|                 "expected_gate_off_trades": expected_off,
  162|                 "measured_gate_off_trades": off["n_entries"],
  163|                 "off_matches_f037": off["n_entries"] == expected_off,
  164|             }
  165| 
  166|         per_instrument[instrument] = entry
  167| 
  168|     if hard_stops:
  169|         for msg in hard_stops:
  170|             log.error("NON-VACUITY GUARD FAILED: %s", msg)
  171| 
  172|     summary = {
  173|         "_doc": (
  174|             "M-GATE-01 SCOPE measurement (authority: NONE, CLAUDE.md 6.5). Quantifies the "
  175|             "identity gap between the gate-OFF (pre-2026-07-23 epoch, F-037) and gate-ON "
  176|             "(current active-config epoch, F-058) CRT-structure objects. Does not promote, "
  177|             "re-enable, or economically qualify anything."
  178|         ),
  179|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  180|         "spine_config": SPINE_CONFIG,
  181|         "prod_version_measured": "v2_multi_2026_04",
  182|         "instruments": INSTRUMENTS,
  183|         "non_vacuity_guard_passed": not hard_stops,
  184|         "non_vacuity_guard_failures": hard_stops,
  185|         "per_instrument": per_instrument,
  186|     }
  187| 
  188|     out_path = OUT_DIR / "summary.json"
  189|     out_path.write_text(json.dumps(summary, indent=2, sort_keys=False), encoding="utf-8")
  190|     log.warning("wrote %s", out_path)
  191| 
  192|     if hard_stops:
  193|         log.error("M-GATE-01 FAILED non-vacuity guard for %d instrument(s) — see summary.json", len(hard_stops))
  194|         return 1
  195| 
  196|     for instrument, entry in per_instrument.items():
  197|         recon = entry.get("f037_reconciliation")
  198|         recon_str = ""
  199|         if recon:
  200|             recon_str = (
  201|                 f" | F-037 recon: ON {recon['measured_gate_on_trades']}"
  202|                 f"(expected {recon['expected_gate_on_trades']}, "
  203|                 f"{'MATCH' if recon['on_matches_f037'] else 'MISMATCH'}) "
  204|                 f"OFF {recon['measured_gate_off_trades']}"
  205|                 f"(expected {recon['expected_gate_off_trades']}, "
  206|                 f"{'MATCH' if recon['off_matches_f037'] else 'MISMATCH'})"
  207|             )
  208|         log.warning(
  209|             "%-10s OFF=%3d ON=%3d subset=%s%s",
  210|             instrument, entry["off"]["n_entries"], entry["on"]["n_entries"],
  211|             entry["on_subset_of_off"], recon_str,
  212|         )
  213|     return 0

### scripts.research.gate_measurement_m_gate_01:_run_arm  (scripts/research/gate_measurement_m_gate_01.py:62-121)
   62| def _run_arm(instrument: str, *, env_override: str | None, arm_name: str) -> dict:
   63|     """Run one arm for one instrument via ProductionSpineSource; return a result dict.
   64| 
   65|     env_override: "0" to force gate OFF, None to leave BACKTEST_ENGINE_GATE unset (config governs).
   66|     Each arm gets its own out_root so the adapter's rglob-most-recent trades.csv lookup can never
   67|     pick up the other arm's artifact.
   68|     """
   69|     from research.adapters.spine_signal_source import ProductionSpineSource
   70| 
   71|     prev = os.environ.get("BACKTEST_ENGINE_GATE")
   72|     if env_override is None:
   73|         os.environ.pop("BACKTEST_ENGINE_GATE", None)
   74|     else:
   75|         os.environ["BACKTEST_ENGINE_GATE"] = env_override
   76| 
   77|     call_count = {"n": 0}
   78|     from core.engine_runner import EngineRunner
   79|     _orig_run = EngineRunner.run
   80| 
   81|     def _counting_run(self, *a, **kw):
   82|         call_count["n"] += 1
   83|         return _orig_run(self, *a, **kw)
   84| 
   85|     EngineRunner.run = _counting_run
   86|     try:
   87|         src = ProductionSpineSource(
   88|             config_path=SPINE_CONFIG,
   89|             out_root=str(OUT_DIR / arm_name),
   90|         )
   91|         entries = src.entries(instrument)
   92|     finally:
   93|         EngineRunner.run = _orig_run
   94|         if prev is None:
   95|             os.environ.pop("BACKTEST_ENGINE_GATE", None)
   96|         else:
   97|             os.environ["BACKTEST_ENGINE_GATE"] = prev
   98| 
   99|     pnl = [
  100|         e.meta.get("backtest_pnl_rr_net")
  101|         for e in entries.values()
  102|         if isinstance(e.meta.get("backtest_pnl_rr_net"), (int, float))
  103|     ]
  104|     return {
  105|         "instrument": instrument,
  106|         "arm": arm_name,
  107|         "env_BACKTEST_ENGINE_GATE": env_override,
  108|         "resolved_engine_gate_mode": (
  109|             "gate_off_crt_only" if env_override == "0" else "gate_on_fusion_config_default"
  110|         ),
  111|         "engine_runner_run_call_count": call_count["n"],
  112|         "n_entries": len(entries),
  113|         "entry_indices": sorted(entries.keys()),
  114|         "entry_timestamps": sorted(e.timestamp for e in entries.values() if e.timestamp),
  115|         "mean_pnl_rr_net_backtest_native": (sum(pnl) / len(pnl)) if pnl else None,
  116|         "pnl_rr_net_source_caveat": (
  117|             "backtest-native exit engine output (BacktestRunner's own intrabar exit model), "
  118|             "NOT an independent forward_walk re-derivation under a sealed MC-* label contract. "
  119|             "Diagnostic only per the contract's forbidden-substitution list."
  120|         ),
  121|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.adapters.spine_signal_source:ProductionSpineSource.__init__  src/research/adapters/spine_signal_source.py:109  `def __init__(self, config_path: str | None = None, *,`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.entries[4]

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


============================== PACKET D-0449 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0449 (tier D) - root scripts.research.gate_o_nonlinear_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load -> _time_folds -> eval_binary -> _auc -> _brier -> _ece -> _tag_binary
- Called from: scripts.research.gate_o_nonlinear_probe:regime_slice_binary

CODE (only these functions are under review; STUBS are context only)
### scripts.research.gate_o_nonlinear_probe:main  (scripts/research/gate_o_nonlinear_probe.py:383-542)
  383| def main(argv=None) -> int:
  384|     ap = argparse.ArgumentParser(description=__doc__)
  385|     ap.add_argument("--dataset", default=None)
  386|     ap.add_argument("--max-rows", type=int, default=60000)
  387|     ap.add_argument("--folds", type=int, default=4)
  388|     ap.add_argument("--out-dir", default=None)
  389|     args = ap.parse_args(argv)
  390| 
  391|     if args.dataset:
  392|         dataset = Path(args.dataset)
  393|         if not dataset.is_absolute():
  394|             dataset = ROOT / dataset
  395|     else:
  396|         pointer = ROOT / "results" / "clean_labels" / "BNBUSDT" / "LATEST" / "pointer.json"
  397|         dataset = Path(json.loads(pointer.read_text(encoding="utf-8"))["paths"]["dataset"])
  398| 
  399|     if not dataset.is_file():
  400|         print(f"ERROR: dataset not found: {dataset}")
  401|         return 2
  402| 
  403|     # require L2
  404|     meta_path = dataset.parent / "dataset_meta.json"
  405|     if meta_path.is_file():
  406|         dm = json.loads(meta_path.read_text(encoding="utf-8"))
  407|         if dm.get("protocol_id") != "TN_ENV_CLEAN_L2":
  408|             print(f"WARNING: dataset protocol_id={dm.get('protocol_id')} (expected TN_ENV_CLEAN_L2)")
  409| 
  410|     print(f"[gate-o] loading {dataset} max_rows={args.max_rows}")
  411|     X, Y, meta = _load(dataset, args.max_rows)
  412|     print(f"[gate-o] n={meta['n']} features={X.shape[1]}")
  413|     folds = _time_folds(meta["entry_index"], args.folds)
  414|     print(f"[gate-o] time folds used={len(folds)}")
  415| 
  416|     feat_names = list(CANONICAL_FEATURES)
  417|     results: dict[str, Any] = {
  418|         "created_utc": datetime.now(timezone.utc).isoformat(),
  419|         "dataset": str(dataset),
  420|         "n_rows_used": meta["n"],
  421|         "n_folds": len(folds),
  422|         "models": {
  423|             "linear_clf": "LogisticRegression+StandardScaler",
  424|             "linear_reg": "Ridge+StandardScaler",
  425|             "nonlinear": "HistGradientBoosting (sklearn)",
  426|         },
  427|         "authority": "GATE-O research only — no promote/wire",
  428|         "binary": {},
  429|         "regression": {},
  430|     }
  431| 
  432|     for t in TARGETS_BINARY:
  433|         print(f"[gate-o] binary {t}…")
  434|         results["binary"][t] = eval_binary(X, Y[t], folds, feat_names)
  435|         results["binary"][t]["regime_auc_insample"] = regime_slice_binary(
  436|             X, Y[t], meta["vol"], meta["side_long"], None
  437|         )
  438| 
  439|     for t in TARGETS_REG:
  440|         print(f"[gate-o] reg {t}…")
  441|         results["regression"][t] = eval_reg(X, Y[t], folds, feat_names)
  442| 
  443|     # architectural answers
  444|     tn_tags = {t: results["binary"][t]["learnability"] for t in TARGETS_BINARY}
  445|     env_tags = {t: results["regression"][t]["learnability"] for t in TARGETS_REG}
  446| 
  447|     def _go(tags: dict, kind: str) -> str:
  448|         good = sum(1 for v in tags.values() if v == "CANDIDATE_LEARNABLE")
  449|         weak = sum(1 for v in tags.values() if v == "WEAK_SIGNAL")
  450|         if kind == "tradenet":
  451|             # need at least one distinct outcome head learnable; tp1/tp2 both matter
  452|             if tags.get("y_tp1") == "CANDIDATE_LEARNABLE" or tags.get("y_survives_be") == "CANDIDATE_LEARNABLE":
  453|                 if tags.get("y_tp2") == "NOISY" and tags.get("y_tp1") != "NOISY":
  454|                     return "CONDITIONAL_GO — train without dead heads; drop noisy y_tp2 if still dead"
  455|                 return "GO_RESEARCH — offline KEEP_CANDIDATE path eligible (not production)"
  456|             if good + weak == 0:
  457|                 return "NO_GO — all outcome heads noisy under nonlinear probe"
  458|             return "CONDITIONAL_GO — weak only; more features/regimes before train charter"
  459|         # envelope
  460|         if good >= 2:
  461|             return "GO_RESEARCH — multi-head EnvelopeNet offline training eligible"
  462|         if good == 1:
  463|             return "CONDITIONAL_GO — single strong head; others diagnostic"
  464|         if weak >= 1:
  465|             return "CONDITIONAL_GO — weak signals only"
  466|         return "NO_GO — envelope continuous targets noisy under nonlinear probe"
  467| 
  468|     # compare linear vs nonlinear lifts
  469|     lifts = {}
  470|     for t in TARGETS_BINARY:
  471|         la = results["binary"][t]["linear"]["auc"]["mean"]
  472|         na = results["binary"][t]["nonlinear"]["auc"]["mean"]
  473|         lifts[t] = {
  474|             "linear_auc": la,
  475|             "nonlinear_auc": na,
  476|             "lift": None if la is None or na is None else round(na - la, 4),
  477|         }
  478|     for t in TARGETS_REG:
  479|         lr = results["regression"][t]["linear"]["r2"]["mean"]
  480|         nr = results["regression"][t]["nonlinear"]["r2"]["mean"]
  481|         lifts[t] = {
  482|             "linear_r2": lr,
  483|             "nonlinear_r2": nr,
  484|             "lift": None if lr is None or nr is None else round(nr - lr, 4),
  485|         }
  486| 
  487|     env_better = 0
  488|     for t in TARGETS_REG:
  489|         if env_tags[t] == "CANDIDATE_LEARNABLE":
  490|             env_better += 1
  491|     tn_good = sum(1 for t in TARGETS_BINARY if tn_tags[t] == "CANDIDATE_LEARNABLE")
  492| 
  493|     results["architecture"] = {
  494|         "tradenet_tags": tn_tags,
  495|         "envelope_tags": env_tags,
  496|         "linear_vs_nonlinear_lift": lifts,
  497|         "q1_envelope_more_learnable_than_outcome": env_better >= tn_good,
  498|         "q2_nonlinear_changes_prior": any(
  499|             (lifts[t].get("lift") or 0) >= 0.03 for t in lifts
  500|         ),
  501|         "fundamentally_noisy": [t for t, tag in {**tn_tags, **env_tags}.items() if tag == "NOISY"],
  502|         "deserve_production_models": "NONE yet — GATE-O is learnability only; production needs GATE-S/P + ΔG001",
  503|         "diagnostic_only": [t for t, tag in {**tn_tags, **env_tags}.items() if tag in ("NOISY", "WEAK_SIGNAL")],
  504|         "tradenet_go_nogo": _go(tn_tags, "tradenet"),
  505|         "envelope_go_nogo": _go(env_tags, "envelope"),
  506|         "multi_head_envelope_still_justified": env_better >= 2 or (
  507|             env_better >= 1 and sum(1 for t in env_tags.values() if t == "WEAK_SIGNAL") >= 1
  508|         ),
  509|     }
  510| 
  511|     # dataset hash of first/last unit ids sample
  512|     h = hashlib.sha256()
  513|     with dataset.open("rb") as fh:
  514|         for i, chunk in enumerate(iter(lambda: fh.read(1 << 20), b"")):
  515|             h.update(chunk)
  516|             if i > 200:  # partial for huge files — full hash on whole file better
  517|                 break
  518|     # full file hash
  519|     h2 = hashlib.sha256()
  520|     with dataset.open("rb") as fh:
  521|         for chunk in iter(lambda: fh.read(1 << 20), b""):
  522|             h2.update(chunk)
  523|     results["dataset_sha256"] = h2.hexdigest()
  524| 
  525|     out_dir = Path(args.out_dir) if args.out_dir else dataset.parent / f"gate_o_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
  526|     if not out_dir.is_absolute():
  527|         out_dir = ROOT / out_dir
  528|     out_dir.mkdir(parents=True, exist_ok=True)
  529|     (out_dir / "gate_o_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
  530| 
  531|     report = _render(results)
  532|     (out_dir / "report.md").write_text(report, encoding="utf-8")
  533|     docs = ROOT / "docs" / "analysis" / "gate-o-nonlinear-BNBUSDT.LATEST.md"
  534|     docs.write_text(report, encoding="utf-8")
  535|     (ROOT / "docs" / "analysis" / "gate-o-nonlinear-BNBUSDT.LATEST.json").write_text(
  536|         json.dumps(results, indent=2), encoding="utf-8"
  537|     )
  538| 
  539|     print(f"[gate-o] TN {results['architecture']['tradenet_go_nogo']}")
  540|     print(f"[gate-o] ENV {results['architecture']['envelope_go_nogo']}")
  541|     print(f"[gate-o] wrote {out_dir}")
  542|     return 0

### scripts.research.gate_o_nonlinear_probe:_load  (scripts/research/gate_o_nonlinear_probe.py:33-89)
   33| def _load(path: Path, max_rows: int | None) -> tuple[np.ndarray, dict[str, np.ndarray], dict]:
   34|     X_list = []
   35|     ys: dict[str, list] = {t: [] for t in TARGETS_BINARY + TARGETS_REG}
   36|     meta_side = []
   37|     meta_ei = []
   38|     meta_vol = []
   39|     n = 0
   40|     feat_i = {n: i for i, n in enumerate(CANONICAL_FEATURES)}
   41|     vol_i = feat_i.get("volatility_ratio", 14)
   42| 
   43|     with path.open(encoding="utf-8") as fh:
   44|         for line in fh:
   45|             if max_rows is not None and n >= max_rows:
   46|                 break
   47|             line = line.strip()
   48|             if not line:
   49|                 continue
   50|             r = json.loads(line)
   51|             vec = r.get("feature_vector")
   52|             if not isinstance(vec, list) or len(vec) != 38:
   53|                 continue
   54|             # skip rows with missing regression targets needed
   55|             row_ok = True
   56|             vals = {}
   57|             for t in TARGETS_BINARY:
   58|                 v = r.get(t)
   59|                 if v is None:
   60|                     row_ok = False
   61|                     break
   62|                 vals[t] = float(v)
   63|             if not row_ok:
   64|                 continue
   65|             for t in TARGETS_REG:
   66|                 v = r.get(t)
   67|                 if v is None or (isinstance(v, float) and math.isnan(v)):
   68|                     # time_to_mfe may be null — use nan and mask later
   69|                     vals[t] = float("nan") if v is None else float(v)
   70|                 else:
   71|                     vals[t] = float(v)
   72|             X_list.append([float(x) for x in vec])
   73|             for t, v in vals.items():
   74|                 ys[t].append(v)
   75|             meta_side.append(1.0 if str(r.get("side")).lower() == "long" else 0.0)
   76|             meta_ei.append(float(r.get("entry_index", n)))
   77|             meta_vol.append(float(vec[vol_i]))
   78|             n += 1
   79| 
   80|     X = np.asarray(X_list, dtype=np.float64)
   81|     Y = {k: np.asarray(v, dtype=np.float64) for k, v in ys.items()}
   82|     meta = {
   83|         "side_long": np.asarray(meta_side),
   84|         "entry_index": np.asarray(meta_ei),
   85|         "vol": np.asarray(meta_vol),
   86|         "n": n,
   87|         "protocol": None,
   88|     }
   89|     return X, Y, meta

### scripts.research.gate_o_nonlinear_probe:_time_folds  (scripts/research/gate_o_nonlinear_probe.py:92-112)
   92| def _time_folds(entry_index: np.ndarray, n_folds: int) -> list[tuple[np.ndarray, np.ndarray]]:
   93|     """Contiguous time-ordered folds (train = past, test = next block)."""
   94|     order = np.argsort(entry_index, kind="mergesort")
   95|     n = len(order)
   96|     fold_sizes = [n // n_folds] * n_folds
   97|     for i in range(n % n_folds):
   98|         fold_sizes[i] += 1
   99|     folds = []
  100|     start = 0
  101|     blocks = []
  102|     for fs in fold_sizes:
  103|         blocks.append(order[start : start + fs])
  104|         start += fs
  105|     # expanding window: train = all before test block
  106|     for i in range(1, n_folds):
  107|         te = blocks[i]
  108|         tr = np.concatenate(blocks[:i])
  109|         if len(tr) < 200 or len(te) < 100:
  110|             continue
  111|         folds.append((tr, te))
  112|     return folds

### scripts.research.gate_o_nonlinear_probe:eval_binary  (scripts/research/gate_o_nonlinear_probe.py:175-251)
  175| def eval_binary(X, y, folds, feature_names) -> dict[str, Any]:
  176|     from sklearn.ensemble import HistGradientBoostingClassifier
  177|     from sklearn.linear_model import LogisticRegression
  178|     from sklearn.pipeline import make_pipeline
  179|     from sklearn.preprocessing import StandardScaler
  180| 
  181|     lin_auc, nlin_auc = [], []
  182|     lin_brier, nlin_brier = [], []
  183|     nlin_ece = []
  184|     # feature importance aggregate
  185|     imp = np.zeros(X.shape[1])
  186| 
  187|     for tr, te in folds:
  188|         Xtr, Xte = X[tr], X[te]
  189|         ytr, yte = y[tr], y[te]
  190|         if ytr.min() == ytr.max() or yte.min() == yte.max():
  191|             continue
  192|         # linear
  193|         lin = make_pipeline(
  194|             StandardScaler(),
  195|             LogisticRegression(max_iter=500, class_weight="balanced"),
  196|         )
  197|         lin.fit(Xtr, ytr)
  198|         pl = lin.predict_proba(Xte)[:, 1]
  199|         lin_auc.append(_auc(yte, pl))
  200|         lin_brier.append(_brier(yte, pl))
  201|         # nonlinear
  202|         clf = HistGradientBoostingClassifier(
  203|             max_depth=6,
  204|             max_iter=80,
  205|             learning_rate=0.08,
  206|             min_samples_leaf=40,
  207|             random_state=42,
  208|         )
  209|         clf.fit(Xtr, ytr)
  210|         pn = clf.predict_proba(Xte)[:, 1]
  211|         nlin_auc.append(_auc(yte, pn))
  212|         nlin_brier.append(_brier(yte, pn))
  213|         nlin_ece.append(_ece(yte, pn))
  214|         # permutation-free: use sklearn feature_importances_ if available
  215|         if hasattr(clf, "feature_importances_"):
  216|             imp += clf.feature_importances_
  217|         else:
  218|             # HGB may not expose importances on all versions — skip
  219|             pass
  220| 
  221|     def _summ(xs):
  222|         xs = [x for x in xs if x == x]
  223|         if not xs:
  224|             return {"mean": None, "std": None, "per_fold": []}
  225|         return {
  226|             "mean": round(float(np.mean(xs)), 4),
  227|             "std": round(float(np.std(xs)), 4),
  228|             "per_fold": [round(float(x), 4) for x in xs],
  229|         }
  230| 
  231|     top_feat = []
  232|     if imp.sum() > 0:
  233|         order = np.argsort(-imp)[:8]
  234|         top_feat = [
  235|             {"feature": feature_names[i], "importance": round(float(imp[i] / max(imp.sum(), 1e-12)), 4)}
  236|             for i in order
  237|         ]
  238| 
  239|     return {
  240|         "n_pos": int(y.sum()),
  241|         "base_rate": round(float(y.mean()), 6),
  242|         "linear": {"auc": _summ(lin_auc), "brier": _summ(lin_brier)},
  243|         "nonlinear": {
  244|             "model": "HistGradientBoostingClassifier",
  245|             "auc": _summ(nlin_auc),
  246|             "brier": _summ(nlin_brier),
  247|             "ece": _summ(nlin_ece),
  248|         },
  249|         "top_features_nonlinear": top_feat,
  250|         "learnability": _tag_binary(_summ(nlin_auc)["mean"], _summ(lin_auc)["mean"]),
  251|     }

### scripts.research.gate_o_nonlinear_probe:_auc  (scripts/research/gate_o_nonlinear_probe.py:115-130)
  115| def _auc(y_true: np.ndarray, scores: np.ndarray) -> float:
  116|     # Mann-Whitney AUC
  117|     y_true = y_true.astype(int)
  118|     pos = scores[y_true == 1]
  119|     neg = scores[y_true == 0]
  120|     if len(pos) == 0 or len(neg) == 0:
  121|         return float("nan")
  122|     # rank-based
  123|     order = np.argsort(scores)
  124|     ranks = np.empty_like(order, dtype=float)
  125|     ranks[order] = np.arange(1, len(scores) + 1)
  126|     # average ranks for ties
  127|     # simple: use mean rank of positives
  128|     sum_ranks_pos = ranks[y_true == 1].sum()
  129|     n_pos, n_neg = len(pos), len(neg)
  130|     return float((sum_ranks_pos - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))

### scripts.research.gate_o_nonlinear_probe:_ece  (scripts/research/gate_o_nonlinear_probe.py:137-145)
  137| def _ece(y_true: np.ndarray, prob: np.ndarray, n_bins: int = 10) -> float:
  138|     bins = np.linspace(0, 1, n_bins + 1)
  139|     ece = 0.0
  140|     for i in range(n_bins):
  141|         m = (prob >= bins[i]) & (prob < bins[i + 1] if i < n_bins - 1 else prob <= bins[i + 1])
  142|         if m.sum() == 0:
  143|             continue
  144|         ece += (m.sum() / len(prob)) * abs(y_true[m].mean() - prob[m].mean())
  145|     return float(ece)

### scripts.research.gate_o_nonlinear_probe:_tag_binary  (scripts/research/gate_o_nonlinear_probe.py:254-261)
  254| def _tag_binary(nlin_auc, lin_auc) -> str:
  255|     if nlin_auc is None:
  256|         return "INDETERMINATE"
  257|     if nlin_auc >= 0.60:
  258|         return "CANDIDATE_LEARNABLE"
  259|     if nlin_auc >= 0.55:
  260|         return "WEAK_SIGNAL"
  261|     return "NOISY"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.gate_o_nonlinear_probe:regime_slice_binary  scripts/research/gate_o_nonlinear_probe.py:352  `def regime_slice_binary(X, y, vol, side, model_factory) -> dict:`  - In-sample fit on all; report AUC on vol terciles and sides (descriptive).
- scripts.research.gate_o_nonlinear_probe:eval_reg  scripts/research/gate_o_nonlinear_probe.py:264  `def eval_reg(X, y, folds, feature_names) -> dict[str, Any]:`
- scripts.research.gate_o_nonlinear_probe:_render  scripts/research/gate_o_nonlinear_probe.py:545  `def _render(r: dict) -> str:`
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): _brier

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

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


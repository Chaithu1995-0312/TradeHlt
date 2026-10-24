EPIC-86 TIER D batch 46 (wave D1): 7 flows, ~1451 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0452#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0452#1/2 (tier D) - root scripts.research.h_rr_threshold_001:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_prereg -> _load_candles -> _harvest_family -> _metrics -> _perm_p_mean -> _verdict_arm_cell -> _retention
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.h_rr_threshold_001:main  (scripts/research/h_rr_threshold_001.py:215-623)  [WINDOW 215-564 of a 409-line function: names defined above line 215 are out of view - list them under Need to see, do not guess]
  215| def main() -> int:
  216|     prereg = _load_prereg()
  217|     assert prereg["schema_id"] == "H_RR_THRESHOLD_001_EXPERIMENT_DEFINITION_V1"
  218|     assert prereg["status"] == "PRE_REGISTERED_OPEN_NOT_RUN" or True  # allow re-run after status flip
  219| 
  220|     instruments = list(prereg["population"]["primary_universe"])
  221|     oos_split = float(prereg["population"]["oos_split"])
  222|     min_n = int(prereg["population"]["min_n"])
  223|     n_perm = int(prereg["population"]["n_perm"])
  224|     bps = float(prereg["population"]["costs_bps_round_trip"])
  225|     arm_a_grid = list(prereg["grids_frozen"]["arm_A_min_rr"])
  226|     arm_b_grid = list(prereg["grids_frozen"]["arm_B_tp_atr_mult"])
  227|     incumbent_min_rr = float(prereg["incumbent"]["min_rr_ratio"])
  228|     fdr = float(prereg["gates"]["bh_fdr"])
  229| 
  230|     cost = CostModel(bps)
  231|     data_dir = _ROOT / "data"
  232| 
  233|     # ── harvest + pin entries ─────────────────────────────────────────────
  234|     families = list(prereg["population"]["entry_families"])
  235|     hyps = {f: get_hypothesis(f) for f in families}
  236| 
  237|     tagged: list[TaggedEntry] = []
  238|     per_inst_family_n: dict[str, dict[str, int]] = {}
  239| 
  240|     for inst in instruments:
  241|         csv = data_dir / f"{inst}_M15.csv"
  242|         if not csv.exists():
  243|             safe_print(f"SKIP missing {csv}")
  244|             continue
  245|         candles = _load_candles(str(csv), inst)
  246|         per_inst_family_n[inst] = {}
  247|         for fam, hyp in hyps.items():
  248|             ents = _harvest_family(hyp, candles, WARMUP, WINDOW)
  249|             per_inst_family_n[inst][fam] = len(ents)
  250|             planned = float(FAMILY_PLANNED_TP1[fam])
  251|             for e in ents:
  252|                 ts = str(getattr(candles[e.entry_index], "timestamp", ""))
  253|                 tagged.append(
  254|                     TaggedEntry(
  255|                         instrument=inst,
  256|                         family=fam,
  257|                         entry_index=e.entry_index,
  258|                         entry=e.entry,
  259|                         direction=e.direction,
  260|                         atr=e.atr,
  261|                         planned_tp1=planned,
  262|                         timestamp=ts,
  263|                     )
  264|                 )
  265|             safe_print(f"  harvest {inst}/{fam}: n={len(ents)}")
  266| 
  267|     # chronological order within instrument for OOS; global list sorted by (inst, index)
  268|     tagged.sort(key=lambda t: (t.instrument, t.entry_index, t.family))
  269| 
  270|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  271|     entries_path = OUT_DIR / "entries.jsonl"
  272|     with open(entries_path, "w", encoding="utf-8") as f:
  273|         for t in tagged:
  274|             f.write(json.dumps(asdict(t), sort_keys=True) + "\n")
  275|     entries_sha = _sha256_file(entries_path)
  276| 
  277|     # cache candles per instrument
  278|     candle_cache: dict[str, list] = {}
  279|     for inst in instruments:
  280|         csv = data_dir / f"{inst}_M15.csv"
  281|         if csv.exists():
  282|             candle_cache[inst] = _load_candles(str(csv), inst)
  283| 
  284|     def path_rr(te: TaggedEntry, tp_m: float) -> float | None:
  285|         candles = candle_cache[te.instrument]
  286|         e = Entry(
  287|             entry_index=te.entry_index,
  288|             entry=te.entry,
  289|             direction=te.direction,
  290|             atr=te.atr,
  291|         )
  292|         return net_rr(
  293|             e,
  294|             candles,
  295|             FIXED_SL_ATR_MULT,
  296|             tp_m,
  297|             max_forward=MAX_FORWARD,
  298|             cost=cost,
  299|             exit_model="intrabar_fixed",
  300|         )
  301| 
  302|     def split_is_oos(items: list) -> tuple[list, list]:
  303|         """Time-ordered 70/30 within each instrument, then concat."""
  304|         by_inst: dict[str, list] = defaultdict(list)
  305|         for x in items:
  306|             inst = x[0].instrument if isinstance(x, tuple) else x.instrument
  307|             by_inst[inst].append(x)
  308|         is_l, oos_l = [], []
  309|         for inst in sorted(by_inst):
  310|             arr = sorted(
  311|                 by_inst[inst],
  312|                 key=lambda x: (x[0].entry_index if isinstance(x, tuple) else x.entry_index),
  313|             )
  314|             cut = int(round(len(arr) * (1.0 - oos_split)))
  315|             is_l.extend(arr[:cut])
  316|             oos_l.extend(arr[cut:])
  317|         return is_l, oos_l
  318| 
  319|     # ══════════════════════════════════════════════════════════════════════
  320|     # ARM B — exit TP R-multiples (all entries)
  321|     # ══════════════════════════════════════════════════════════════════════
  322|     safe_print("Arm B: exit TP grid…")
  323|     arm_b_results = {}
  324|     # Incumbent for Arm B: production default tp1=1.0 (pooled); also report family-native
  325|     b_incumbent_tp = 1.0
  326| 
  327|     for tp_m in arm_b_grid:
  328|         pairs: list[tuple[TaggedEntry, float]] = []
  329|         for te in tagged:
  330|             v = path_rr(te, float(tp_m))
  331|             if v is not None:
  332|                 pairs.append((te, v))
  333|         is_p, oos_p = split_is_oos(pairs)
  334|         rrs_is = [v for _, v in is_p]
  335|         rrs_oos = [v for _, v in oos_p]
  336|         rrs_all = [v for _, v in pairs]
  337|         m_is, m_oos, m_all = _metrics(rrs_is), _metrics(rrs_oos), _metrics(rrs_all)
  338|         seed = 42 + int(tp_m * 10)
  339|         p_perm = _perm_p_mean(rrs_oos, n_perm, seed) if rrs_oos else None
  340|         is_inc = abs(float(tp_m) - b_incumbent_tp) < 1e-12
  341|         arm_b_results[str(tp_m)] = {
  342|             "tp_atr_mult": float(tp_m),
  343|             "is_incumbent": is_inc,
  344|             "n": len(rrs_all),
  345|             "n_is": len(rrs_is),
  346|             "n_oos": len(rrs_oos),
  347|             "is": m_is,
  348|             "oos": m_oos,
  349|             "all": m_all,
  350|             "perm_p_oos_mean": p_perm,
  351|         }
  352| 
  353|     e_inc_b = arm_b_results[str(b_incumbent_tp)]["oos"]["mean_net_R"]
  354|     for tp_m, cell in arm_b_results.items():
  355|         cell["verdict_pre_bh"] = _verdict_arm_cell(
  356|             n=cell["n_oos"],
  357|             e_is=cell["is"]["mean_net_R"],
  358|             e_oos=cell["oos"]["mean_net_R"],
  359|             pf_oos=cell["oos"]["profit_factor"],
  360|             e_inc_oos=e_inc_b,
  361|             p_perm=cell["perm_p_oos_mean"],
  362|             is_incumbent=cell["is_incumbent"],
  363|             min_n=min_n,
  364|         )
  365| 
  366|     b_candidates = [
  367|         (k, arm_b_results[k]["perm_p_oos_mean"])
  368|         for k, v in arm_b_results.items()
  369|         if v["verdict_pre_bh"] == "CANDIDATE" and v["perm_p_oos_mean"] is not None
  370|     ]
  371|     b_pass_bh = _bh([(k, p) for k, p in b_candidates if p is not None], fdr)
  372|     for k, v in arm_b_results.items():
  373|         if v["verdict_pre_bh"] == "CANDIDATE":
  374|             v["verdict"] = "PROMOTE_RESEARCH" if k in b_pass_bh else "REJECT"
  375|         else:
  376|             v["verdict"] = v["verdict_pre_bh"]
  377| 
  378|     # ══════════════════════════════════════════════════════════════════════
  379|     # ARM A — admission by planned TP1 R ≥ min_rr; path at family planned TP
  380|     # ══════════════════════════════════════════════════════════════════════
  381|     safe_print("Arm A: admission min_rr grid…")
  382|     arm_a_results = {}
  383| 
  384|     for min_rr in arm_a_grid:
  385|         pairs = []
  386|         n_cand = 0
  387|         n_admit = 0
  388|         for te in tagged:
  389|             n_cand += 1
  390|             if te.planned_tp1 + 1e-12 >= float(min_rr):
  391|                 n_admit += 1
  392|                 v = path_rr(te, te.planned_tp1)
  393|                 if v is not None:
  394|                     pairs.append((te, v))
  395|         is_p, oos_p = split_is_oos(pairs)
  396|         rrs_is = [v for _, v in is_p]
  397|         rrs_oos = [v for _, v in oos_p]
  398|         rrs_all = [v for _, v in pairs]
  399|         m_is, m_oos, m_all = _metrics(rrs_is), _metrics(rrs_oos), _metrics(rrs_all)
  400|         seed = 100 + int(min_rr * 10)
  401|         p_perm = _perm_p_mean(rrs_oos, n_perm, seed) if rrs_oos else None
  402|         is_inc = abs(float(min_rr) - incumbent_min_rr) < 1e-12
  403|         arm_a_results[str(min_rr)] = {
  404|             "min_rr": float(min_rr),
  405|             "is_incumbent": is_inc,
  406|             "n_candidates": n_cand,
  407|             "n_admitted": n_admit,
  408|             "admit_rate": n_admit / n_cand if n_cand else None,
  409|             "n": len(rrs_all),
  410|             "n_is": len(rrs_is),
  411|             "n_oos": len(rrs_oos),
  412|             "is": m_is,
  413|             "oos": m_oos,
  414|             "all": m_all,
  415|             "perm_p_oos_mean": p_perm,
  416|         }
  417| 
  418|     e_inc_a = arm_a_results[str(incumbent_min_rr)]["oos"]["mean_net_R"]
  419|     for k, cell in arm_a_results.items():
  420|         cell["verdict_pre_bh"] = _verdict_arm_cell(
  421|             n=cell["n_oos"],
  422|             e_is=cell["is"]["mean_net_R"],
  423|             e_oos=cell["oos"]["mean_net_R"],
  424|             pf_oos=cell["oos"]["profit_factor"],
  425|             e_inc_oos=e_inc_a,
  426|             p_perm=cell["perm_p_oos_mean"],
  427|             is_incumbent=cell["is_incumbent"],
  428|             min_n=min_n,
  429|         )
  430| 
  431|     a_candidates = [
  432|         (k, arm_a_results[k]["perm_p_oos_mean"])
  433|         for k, v in arm_a_results.items()
  434|         if v["verdict_pre_bh"] == "CANDIDATE" and v["perm_p_oos_mean"] is not None
  435|     ]
  436|     a_pass_bh = _bh([(k, p) for k, p in a_candidates if p is not None], fdr)
  437|     for k, v in arm_a_results.items():
  438|         if v["verdict_pre_bh"] == "CANDIDATE":
  439|             v["verdict"] = "PROMOTE_RESEARCH" if k in a_pass_bh else "REJECT"
  440|         else:
  441|             v["verdict"] = v["verdict_pre_bh"]
  442| 
  443|     # ── secondary Cartesian (descriptive only) ────────────────────────────
  444|     safe_print("Secondary A×B descriptive table…")
  445|     cartesian = {}
  446|     for min_rr in arm_a_grid:
  447|         for tp_m in arm_b_grid:
  448|             pairs = []
  449|             for te in tagged:
  450|                 if te.planned_tp1 + 1e-12 >= float(min_rr):
  451|                     v = path_rr(te, float(tp_m))
  452|                     if v is not None:
  453|                         pairs.append((te, v))
  454|             is_p, oos_p = split_is_oos(pairs)
  455|             rrs_oos = [v for _, v in oos_p]
  456|             rrs_is = [v for _, v in is_p]
  457|             key = f"min_rr={min_rr}|tp={tp_m}"
  458|             cartesian[key] = {
  459|                 "min_rr": float(min_rr),
  460|                 "tp_atr_mult": float(tp_m),
  461|                 "n": len(pairs),
  462|                 "n_oos": len(rrs_oos),
  463|                 "oos": _metrics(rrs_oos),
  464|                 "is": _metrics(rrs_is),
  465|                 "authority": "SECONDARY_DESCRIPTIVE_ONLY_NOT_IN_BH",
  466|             }
  467| 
  468|     # ── summary verdicts ──────────────────────────────────────────────────
  469|     def arm_summary(results: dict) -> dict:
  470|         counts = defaultdict(int)
  471|         for v in results.values():
  472|             counts[v["verdict"]] += 1
  473|         return dict(counts)
  474| 
  475|     report = {
  476|         "program": "H-RR-THRESHOLD-001",
  477|         "schema_id": prereg["schema_id"],
  478|         "status": "RUN_COMPLETE",
  479|         "authority": "research_only",
  480|         "pre_registration": {
  481|             "md": str(PREREG_MD.relative_to(_ROOT)).replace("\\", "/"),
  482|             "json": str(PREREG_JSON.relative_to(_ROOT)).replace("\\", "/"),
  483|         },
  484|         "truth_standard": {
  485|             "exit_model": "intrabar_fixed",
  486|             "round_trip_bps": bps,
  487|             "max_forward": MAX_FORWARD,
  488|             "oos_split": oos_split,
  489|             "oos_mode": "time_ordered_per_instrument_70_30",
  490|             "fixed_sl_atr_mult": FIXED_SL_ATR_MULT,
  491|             "family_planned_tp1": FAMILY_PLANNED_TP1,
  492|         },
  493|         "population": {
  494|             "instruments": instruments,
  495|             "families": families,
  496|             "n_entries_total": len(tagged),
  497|             "per_instrument_family_n": per_inst_family_n,
  498|             "entries_artifact": str(entries_path.relative_to(_ROOT)).replace("\\", "/"),
  499|             "entries_sha256": entries_sha,
  500|         },
  501|         "arm_A_admission": {
  502|             "grid": arm_a_grid,
  503|             "incumbent_min_rr": incumbent_min_rr,
  504|             "cells": arm_a_results,
  505|             "verdict_counts": arm_summary(arm_a_results),
  506|             "bh_passed": sorted(a_pass_bh),
  507|         },
  508|         "arm_B_exit_tp": {
  509|             "grid": arm_b_grid,
  510|             "incumbent_tp_atr_mult": b_incumbent_tp,
  511|             "cells": arm_b_results,
  512|             "verdict_counts": arm_summary(arm_b_results),
  513|             "bh_passed": sorted(b_pass_bh),
  514|         },
  515|         "cartesian_secondary": cartesian,
  516|         "priors_check": {
  517|             "F-025_exit_not_expectancy": "Arm B expected REJECT/REDUNDANT if E_oos<0 all cells",
  518|             "D_wiring_honesty": "Arm A: planned_tp1 mean_reversion=1.0 fails min_rr=1.5; expansion=1.5 passes",
  519|         },
  520|         "hard_flags": prereg["hard_flags"],
  521|         "production_config_changed": False,
  522|         "rr_fusion_reenabled": False,
  523|     }
  524| 
  525|     # overall program verdict
  526|     any_promote = any(
  527|         v["verdict"] == "PROMOTE_RESEARCH"
  528|         for v in list(arm_a_results.values()) + list(arm_b_results.values())
  529|         if not v.get("is_incumbent")
  530|     )
  531|     all_neg_b = all(
  532|         (v["oos"]["mean_net_R"] is None) or (v["oos"]["mean_net_R"] < 0)
  533|         for v in arm_b_results.values()
  534|     )
  535|     report["program_verdict"] = {
  536|         "any_non_incumbent_PROMOTE_RESEARCH": any_promote,
  537|         "arm_B_all_cells_oos_E_negative": all_neg_b,
  538|         "recommendation": (
  539|             "No production config change. "
  540|             + (
  541|                 "PROMOTE_RESEARCH present — human governance review only."
  542|                 if any_promote
  543|                 else "REJECT/REDUNDANT/INSUFFICIENT — leave knobs; config hygiene only if live ops require alignment."
  544|             )
  545|         ),
  546|     }
  547| 
  548|     report_path = OUT_DIR / "report.json"
  549|     report_path.write_text(json.dumps(report, sort_keys=True, indent=2, default=str), encoding="utf-8")
  550| 
  551|     # human REPORT.md
  552|     lines = []
  553|     a = lines.append
  554|     a("# H-RR-THRESHOLD-001 — Run Report")
  555|     a("")
  556|     a("> RESEARCH_ONLY · pre-registered before measurement · **no production config change**")
  557|     a("")
  558|     a(f"Entries: **{len(tagged):,}** · sha256 `{entries_sha[:16]}…`")
  559|     a(f"Instruments: {', '.join(instruments)}")
  560|     a(f"Families: {families} · planned TP1 map: `{FAMILY_PLANNED_TP1}`")
  561|     a("")
  562|     a("## Program verdict")
  563|     a("")
  564|     a(f"- any non-incumbent PROMOTE_RESEARCH: **{any_promote}**")
STUBS (callees outside this flow - signature + first docstring line only)
- research.registry:get_hypothesis  src/research/registry.py:50  `def get_hypothesis(name: str) -> Hypothesis:`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- research.exit_grid:net_rr  src/research/exit_grid.py:41  `def net_rr(entry: Entry, candles: Sequence, sl_m: float, tp_m: float, *,`  - Forward-walk one fixed entry under (sl_m, tp_m); return net-RR or None if unmeasurable.
- scripts.research.h_rr_threshold_001:_bh  scripts/research/h_rr_threshold_001.py:165  `def _bh(pvals: list[tuple[str, float]], fdr: float) -> set[str]:`  - Benjamini-Hochberg: return set of ids that pass FDR control.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.exit_grid:cell_metrics  src/research/exit_grid.py:69  `def cell_metrics(rrs: Sequence[float]) -> dict:`
TRIVIAL (omitted, <= 4 lines): _load_prereg

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.stream[2], research.costs.CostModel, research.exit_grid.Entry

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


============================== PACKET D-0452#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0452#2/2 (tier D) - root scripts.research.h_rr_threshold_001:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_prereg -> _load_candles -> _harvest_family -> _metrics -> _perm_p_mean -> _verdict_arm_cell -> _retention
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.h_rr_threshold_001:main  (scripts/research/h_rr_threshold_001.py:215-623)  [WINDOW 535-623 of a 409-line function: names defined above line 535 are out of view - list them under Need to see, do not guess]
  215| def main() -> int:
  216|     prereg = _load_prereg()
  217|     assert prereg["schema_id"] == "H_RR_THRESHOLD_001_EXPERIMENT_DEFINITION_V1"
  218|     assert prereg["status"] == "PRE_REGISTERED_OPEN_NOT_RUN" or True  # allow re-run after status flip
  219| 
  220|     instruments = list(prereg["population"]["primary_universe"])
  221|     oos_split = float(prereg["population"]["oos_split"])
  ...
  535|     report["program_verdict"] = {
  536|         "any_non_incumbent_PROMOTE_RESEARCH": any_promote,
  537|         "arm_B_all_cells_oos_E_negative": all_neg_b,
  538|         "recommendation": (
  539|             "No production config change. "
  540|             + (
  541|                 "PROMOTE_RESEARCH present — human governance review only."
  542|                 if any_promote
  543|                 else "REJECT/REDUNDANT/INSUFFICIENT — leave knobs; config hygiene only if live ops require alignment."
  544|             )
  545|         ),
  546|     }
  547| 
  548|     report_path = OUT_DIR / "report.json"
  549|     report_path.write_text(json.dumps(report, sort_keys=True, indent=2, default=str), encoding="utf-8")
  550| 
  551|     # human REPORT.md
  552|     lines = []
  553|     a = lines.append
  554|     a("# H-RR-THRESHOLD-001 — Run Report")
  555|     a("")
  556|     a("> RESEARCH_ONLY · pre-registered before measurement · **no production config change**")
  557|     a("")
  558|     a(f"Entries: **{len(tagged):,}** · sha256 `{entries_sha[:16]}…`")
  559|     a(f"Instruments: {', '.join(instruments)}")
  560|     a(f"Families: {families} · planned TP1 map: `{FAMILY_PLANNED_TP1}`")
  561|     a("")
  562|     a("## Program verdict")
  563|     a("")
  564|     a(f"- any non-incumbent PROMOTE_RESEARCH: **{any_promote}**")
  565|     a(f"- Arm B all OOS E negative: **{all_neg_b}**")
  566|     a(f"- Recommendation: {report['program_verdict']['recommendation']}")
  567|     a("")
  568|     a("## Arm A — admission min_rr")
  569|     a("")
  570|     a("| min_rr | admit_rate | n_oos | E_oos | PF_oos | perm_p | verdict |")
  571|     a("|---:|---:|---:|---:|---:|---:|---|")
  572|     for k in sorted(arm_a_results, key=lambda x: float(x)):
  573|         c = arm_a_results[k]
  574|         inc = " **inc**" if c["is_incumbent"] else ""
  575|         a(
  576|             f"| {c['min_rr']}{inc} | {c['admit_rate']:.3f} | {c['n_oos']} | "
  577|             f"{c['oos']['mean_net_R']} | {c['oos']['profit_factor']} | "
  578|             f"{c['perm_p_oos_mean']} | **{c['verdict']}** |"
  579|         )
  580|     a("")
  581|     a("## Arm B — exit TP R-multiple")
  582|     a("")
  583|     a("| tp | n_oos | E_is | E_oos | PF_oos | perm_p | verdict |")
  584|     a("|---:|---:|---:|---:|---:|---:|---|")
  585|     for k in sorted(arm_b_results, key=lambda x: float(x)):
  586|         c = arm_b_results[k]
  587|         inc = " **inc**" if c["is_incumbent"] else ""
  588|         a(
  589|             f"| {c['tp_atr_mult']}{inc} | {c['n_oos']} | "
  590|             f"{c['is']['mean_net_R']} | {c['oos']['mean_net_R']} | "
  591|             f"{c['oos']['profit_factor']} | {c['perm_p_oos_mean']} | **{c['verdict']}** |"
  592|         )
  593|     a("")
  594|     a("## Explicit non-actions")
  595|     a("")
  596|     a("- Production config **not** modified")
  597|     a("- `rr_fusion` **not** re-enabled")
  598|     a("- Cartesian A×B is secondary descriptive only (see report.json)")
  599|     a("")
  600|     a(f"Artifacts: `{OUT_DIR.relative_to(_ROOT)}/`")
  601|     (OUT_DIR / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
  602| 
  603|     # flip prereg status note in JSON twin? Don't rewrite prereg source status mid-flight permanently
  604|     # write run status file instead
  605|     status = {
  606|         "program": "H-RR-THRESHOLD-001",
  607|         "status": "RUN_COMPLETE",
  608|         "completed_at_utc": datetime.now(timezone.utc).isoformat(),
  609|         "report": str(report_path.relative_to(_ROOT)).replace("\\", "/"),
  610|         "entries_sha256": entries_sha,
  611|         "program_verdict": report["program_verdict"],
  612|     }
  613|     (OUT_DIR / "manifest.json").write_text(json.dumps(status, indent=2, sort_keys=True), encoding="utf-8")
  614| 
  615|     # update experiment definition status field
  616|     prereg["status"] = "RUN_COMPLETE"
  617|     prereg["run_artifacts"] = str(OUT_DIR.relative_to(_ROOT)).replace("\\", "/")
  618|     prereg["run_verdict"] = report["program_verdict"]
  619|     PREREG_JSON.write_text(json.dumps(prereg, indent=2) + "\n", encoding="utf-8")
  620| 
  621|     safe_print(f"\n-> {report_path}")
  622|     safe_print(f"program_verdict: {report['program_verdict']}")
  623|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.registry:get_hypothesis  src/research/registry.py:50  `def get_hypothesis(name: str) -> Hypothesis:`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- research.exit_grid:net_rr  src/research/exit_grid.py:41  `def net_rr(entry: Entry, candles: Sequence, sl_m: float, tp_m: float, *,`  - Forward-walk one fixed entry under (sl_m, tp_m); return net-RR or None if unmeasurable.
- scripts.research.h_rr_threshold_001:_bh  scripts/research/h_rr_threshold_001.py:165  `def _bh(pvals: list[tuple[str, float]], fdr: float) -> set[str]:`  - Benjamini-Hochberg: return set of ids that pass FDR control.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.exit_grid:cell_metrics  src/research/exit_grid.py:69  `def cell_metrics(rrs: Sequence[float]) -> dict:`
TRIVIAL (omitted, <= 4 lines): _load_prereg

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.stream[2], research.costs.CostModel, research.exit_grid.Entry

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


============================== PACKET D-0454 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0454 (tier D) - root scripts.research.high_acceptance_activity_conditioning:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_activity_index -> pc1_crosscheck -> study_a -> _rho -> benjamini_hochberg -> within_block_rho -> study_b
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_activity_conditioning:main  (scripts/research/high_acceptance_activity_conditioning.py:302-364)
  302| def main() -> None:
  303|     df = pd.read_parquet(FEATURES_PARQUET).sort_values("candidate_index").reset_index(drop=True)
  304|     for col in BOOLEAN_COLS:
  305|         df[col] = df[col].astype(float)
  306|     df = build_activity_index(df)
  307| 
  308|     summary = {
  309|         "horizon": HORIZON,
  310|         "target": TARGET,
  311|         "activity_index": {
  312|             "sensors": SENSOR_COLS,
  313|             "z_window": Z_WINDOW,
  314|             "percentile_window": PCTL_WINDOW,
  315|             "n_quantiles": N_QUANTILES,
  316|             "construction": "trailing z-mean of sensors, trailing percentile rank -> quintile; backward-only",
  317|             "pc1_crosscheck": pc1_crosscheck(df),
  318|             "labelled_rows": int(df["activity_q"].notna().sum()),
  319|         },
  320|         "study_a_within_state_features": study_a(df),
  321|         "study_b_reclaim_speed": study_b(df),
  322|         "study_c_event_birth_state": study_c(df, persistent_scores()),
  323|         "note": (
  324|             "Conditioning study. No new candle features, no new model families, no clustering. "
  325|             "Descriptive only: no classification, no trading meaning, no promotion authority."
  326|         ),
  327|     }
  328|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  329|     OUT_JSON.write_text(json.dumps(summary, indent=2, default=str))
  330| 
  331|     ai = summary["activity_index"]
  332|     print(f"activity index: labelled {ai['labelled_rows']} rows | "
  333|           f"PC1 var={ai['pc1_crosscheck']['explained_variance_ratio_pc1']:.3f} "
  334|           f"agreement={ai['pc1_crosscheck']['spearman_index_vs_pc1']:.3f}")
  335| 
  336|     a = summary["study_a_within_state_features"]
  337|     print(f"\nSTUDY A: {a['n_tests']} tests, {a['n_surviving_bh_fdr']} survive BH-FDR @ {FDR_ALPHA}")
  338|     print("  within-quantile Ridge holdout rho:")
  339|     for q, m in a["within_quantile_ridge"].items():
  340|         if m.get("skipped"):
  341|             print(f"    {q} skipped (n_train={m['n_train']})")
  342|         else:
  343|             wb = m["within_block_spearman"]
  344|             print(f"    {q} n_ho={m['n_holdout']:5d} rho={m['holdout_spearman_r']:+.4f} "
  345|                   f"within_block={'n/a' if wb is None else f'{wb:+.4f}'}")
  346|     print("  top 5 |rho| within-state feature tests:")
  347|     for t in a["top_20_by_abs_rho"][:5]:
  348|         print(f"    {t['quantile']} {t['feature']:28s} rho={t['spearman_r']:+.4f} "
  349|               f"p={t['p']:.2e} bh={t['survives_bh_fdr']}")
  350| 
  351|     b = summary["study_b_reclaim_speed"]
  352|     print(f"\nSTUDY B: bars until first reclaim by activity quintile "
  353|           f"(Kruskal H={b['kruskal_wallis']['H']:.1f} p={b['kruskal_wallis']['p']:.2e})")
  354|     for q, v in b["by_activity_quantile"].items():
  355|         print(f"    {q} n={v['n']:6d} median={v['median']:6.1f} mean={v['mean_bars_until_first_reclaim']:7.2f} "
  356|               f"p90={v['p90']:6.1f} censored={v['n_censored_at_horizon']}")
  357| 
  358|     c = summary["study_c_event_birth_state"]
  359|     print(f"\nSTUDY C: {c['n_events_with_activity_label']} of {c['n_events_total']} events labelled")
  360|     print(f"    observed {c['quantile_counts']}")
  361|     print(f"    expected {c['expected_if_uniform_over_population']}")
  362|     if c["chi_square"]:
  363|         print(f"    chi2={c['chi_square']['stat']:.2f} p={c['chi_square']['p']:.4f}")
  364|     print(f"\nwrote: {OUT_JSON}")

### scripts.research.high_acceptance_activity_conditioning:build_activity_index  (scripts/research/high_acceptance_activity_conditioning.py:96-115)
   96| def build_activity_index(df: pd.DataFrame) -> pd.DataFrame:
   97|     """Trailing-z mean of the three sensors, then trailing-percentile quintiles. No lookahead."""
   98|     z_parts = []
   99|     for col in SENSOR_COLS:
  100|         s = df[col]
  101|         roll = s.rolling(Z_WINDOW, min_periods=Z_WINDOW)
  102|         z_parts.append((s - roll.mean()) / roll.std())
  103|     df["activity_index"] = pd.concat(z_parts, axis=1).mean(axis=1)
  104| 
  105|     # Trailing percentile rank of the index within its own prior PCTL_WINDOW bars.
  106|     df["activity_pctl"] = (
  107|         df["activity_index"]
  108|         .rolling(PCTL_WINDOW, min_periods=PCTL_WINDOW // 4)
  109|         .apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
  110|     )
  111|     df["activity_q"] = pd.cut(
  112|         df["activity_pctl"], bins=np.linspace(0, 1, N_QUANTILES + 1),
  113|         labels=[f"Q{i}" for i in range(1, N_QUANTILES + 1)], include_lowest=True,
  114|     ).astype("object")
  115|     return df

### scripts.research.high_acceptance_activity_conditioning:pc1_crosscheck  (scripts/research/high_acceptance_activity_conditioning.py:118-135)
  118| def pc1_crosscheck(df: pd.DataFrame) -> dict:
  119|     """PC1 over the full sensor set, as an independent estimate of the same latent."""
  120|     sub = df[SENSOR_GROUP_COLS].dropna()
  121|     x = StandardScaler().fit_transform(sub)
  122|     pca = PCA(n_components=3).fit(x)
  123|     pc1 = pca.transform(x)[:, 0]
  124|     joined = df.loc[sub.index, ["activity_index"]].assign(pc1=pc1).dropna()
  125|     r, _ = spearmanr(joined["activity_index"], joined["pc1"])
  126|     return {
  127|         "explained_variance_ratio_pc1": float(pca.explained_variance_ratio_[0]),
  128|         "explained_variance_ratio_first3": [float(v) for v in pca.explained_variance_ratio_],
  129|         "spearman_index_vs_pc1": float(abs(r)),
  130|         "n": int(len(joined)),
  131|         "note": (
  132|             "High PC1 variance share + high |rank agreement| => the sensors do describe one "
  133|             "coherent latent and the quintiles are measuring it."
  134|         ),
  135|     }

### scripts.research.high_acceptance_activity_conditioning:study_a  (scripts/research/high_acceptance_activity_conditioning.py:172-221)
  172| def study_a(df: pd.DataFrame) -> dict:
  173|     d = df.dropna(subset=FEATURE_COLS + [TARGET, "activity_q"]).reset_index(drop=True)
  174| 
  175|     tests = []
  176|     for q in [f"Q{i}" for i in range(1, N_QUANTILES + 1)]:
  177|         sub = d[d["activity_q"] == q]
  178|         for col in FEATURE_COLS:
  179|             r, p = _rho(sub[col], sub[TARGET])
  180|             if r is None:
  181|                 continue
  182|             tests.append({"quantile": q, "feature": col, "n": int(len(sub)),
  183|                           "spearman_r": r, "p": p})
  184|     passed = benjamini_hochberg([t["p"] for t in tests])
  185|     for t, ok in zip(tests, passed):
  186|         t["survives_bh_fdr"] = bool(ok)
  187|     tests.sort(key=lambda t: abs(t["spearman_r"]), reverse=True)
  188|     survivors = [t for t in tests if t["survives_bh_fdr"]]
  189| 
  190|     # Ridge refit WITHIN each quintile: chronological split + embargo inside the quintile.
  191|     per_q_model = {}
  192|     for q in [f"Q{i}" for i in range(1, N_QUANTILES + 1)]:
  193|         sub = d[d["activity_q"] == q].sort_values("candidate_index").reset_index(drop=True)
  194|         at = int(len(sub) * TRAIN_FRAC)
  195|         tr, ho = sub.iloc[: max(0, at - EMBARGO_ROWS)], sub.iloc[at:]
  196|         if len(tr) < 500 or len(ho) < 200:
  197|             per_q_model[q] = {"n_train": len(tr), "n_holdout": len(ho), "skipped": True}
  198|             continue
  199|         scaler = StandardScaler().fit(tr[FEATURE_COLS])
  200|         model = RidgeCV(alphas=RIDGE_ALPHAS, cv=5).fit(scaler.transform(tr[FEATURE_COLS]), tr[TARGET])
  201|         pred = model.predict(scaler.transform(ho[FEATURE_COLS]))
  202|         actual = ho[TARGET].to_numpy()
  203|         r, p = _rho(pred, actual)
  204|         per_q_model[q] = {
  205|             "n_train": int(len(tr)), "n_holdout": int(len(ho)),
  206|             "holdout_spearman_r": r, "holdout_spearman_p": p,
  207|             "within_block_spearman": within_block_rho(pred, actual),
  208|         }
  209| 
  210|     return {
  211|         "n_tests": len(tests),
  212|         "bh_alpha": FDR_ALPHA,
  213|         "n_surviving_bh_fdr": len(survivors),
  214|         "surviving_tests": survivors[:40],
  215|         "top_20_by_abs_rho": tests[:20],
  216|         "within_quantile_ridge": per_q_model,
  217|         "reading": (
  218|             "If n_surviving_bh_fdr is ~0 and the within-quantile Ridge holdout rho collapses "
  219|             "toward 0, then holding the activity state fixed leaves no candle-level signal."
  220|         ),
  221|     }

### scripts.research.high_acceptance_activity_conditioning:benjamini_hochberg  (scripts/research/high_acceptance_activity_conditioning.py:140-150)
  140| def benjamini_hochberg(pvals: list[float], alpha: float = FDR_ALPHA) -> list[bool]:
  141|     n = len(pvals)
  142|     order = np.argsort(pvals)
  143|     passed = np.zeros(n, dtype=bool)
  144|     thresholds = (np.arange(1, n + 1) / n) * alpha
  145|     sorted_p = np.array(pvals)[order]
  146|     below = sorted_p <= thresholds
  147|     if below.any():
  148|         cutoff = np.max(np.where(below)[0])
  149|         passed[order[: cutoff + 1]] = True
  150|     return passed.tolist()

### scripts.research.high_acceptance_activity_conditioning:within_block_rho  (scripts/research/high_acceptance_activity_conditioning.py:160-167)
  160| def within_block_rho(pred: np.ndarray, actual: np.ndarray, block: int = HORIZON):
  161|     rhos, ns = [], []
  162|     for s in range(0, len(pred), block):
  163|         r, _ = _rho(pred[s:s + block], actual[s:s + block])
  164|         if r is not None:
  165|             rhos.append(r)
  166|             ns.append(len(pred[s:s + block]))
  167|     return float(np.average(rhos, weights=ns)) if rhos else None

### scripts.research.high_acceptance_activity_conditioning:study_b  (scripts/research/high_acceptance_activity_conditioning.py:226-258)
  226| def study_b(df: pd.DataFrame) -> dict:
  227|     d = df.dropna(subset=["activity_q", "survival_bars"]).reset_index(drop=True)
  228|     groups, table = [], {}
  229|     for q in [f"Q{i}" for i in range(1, N_QUANTILES + 1)]:
  230|         v = d.loc[d["activity_q"] == q, "survival_bars"].to_numpy(dtype=float)
  231|         if len(v) == 0:
  232|             continue
  233|         groups.append(v)
  234|         table[q] = {
  235|             "n": int(len(v)),
  236|             "mean_bars_until_first_reclaim": float(np.mean(v)),
  237|             "median": float(np.median(v)),
  238|             "p10": float(np.percentile(v, 10)),
  239|             "p25": float(np.percentile(v, 25)),
  240|             "p75": float(np.percentile(v, 75)),
  241|             "p90": float(np.percentile(v, 90)),
  242|             "n_censored_at_horizon": int((v >= HORIZON).sum()),
  243|         }
  244|     stat, p = kruskal(*groups) if len(groups) > 1 else (float("nan"), float("nan"))
  245|     q_keys = list(table.keys())
  246|     return {
  247|         "target": "survival_bars at N=500 (bars until first reclaim; right-censored at 500)",
  248|         "by_activity_quantile": table,
  249|         "kruskal_wallis": {"H": float(stat), "p": float(p)},
  250|         "monotone_in_activity": (
  251|             [table[q]["median"] for q in q_keys] == sorted([table[q]["median"] for q in q_keys])
  252|             or [table[q]["median"] for q in q_keys] == sorted([table[q]["median"] for q in q_keys], reverse=True)
  253|         ),
  254|         "caveat": (
  255|             "Higher activity mechanically implies larger moves in BOTH directions, so a faster "
  256|             "reclaim in high-activity states is expected, not a discovery. Reported as observed."
  257|         ),
  258|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.high_acceptance_activity_conditioning:study_c  scripts/research/high_acceptance_activity_conditioning.py:263  `def study_c(df: pd.DataFrame, persistent: pd.Series) -> dict:`
- scripts.research.high_acceptance_activity_conditioning:persistent_scores  scripts/research/high_acceptance_activity_conditioning.py:295  `def persistent_scores() -> pd.Series:`
TRIVIAL (omitted, <= 4 lines): _rho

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


============================== PACKET D-0456 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0456 (tier D) - root scripts.research.high_acceptance_gap_policy:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_raw -> gap_census -> summarize -> persistence
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_gap_policy:main  (scripts/research/high_acceptance_gap_policy.py:220-271)
  220| def main() -> None:
  221|     df = load_raw()
  222|     census = gap_census(df)
  223| 
  224|     results = {}
  225|     for pname, fn in POLICIES.items():
  226|         per_h = {n: fn(df, n) for n in HORIZONS}
  227|         results[pname] = {
  228|             "per_horizon": {str(n): summarize(df, per_h[n], n, pname) for n in HORIZONS},
  229|             "persistence": persistence(df, per_h),
  230|         }
  231| 
  232|     summary = {
  233|         "gap_census": census,
  234|         "last_slot": LAST_SLOT,
  235|         "policies": {
  236|             "POLICY_A_IGNORE_GAPS": "phase-1 status quo — bar i+1 follows bar i across any break",
  237|             "POLICY_B_EXCLUDE_CROSSING": "candidate not evaluated if its window crosses a break",
  238|             "POLICY_C_TERMINATE_AT_BREAK": "window ends at the first break; effective horizon = min(N, bars left in session)",
  239|         },
  240|         "results": results,
  241|         "note": (
  242|             "Definition repair, not a new measurement instrument. Descriptive only: no "
  243|             "classification, no trading meaning, no promotion authority. Policy B's eligible "
  244|             "population necessarily collapses at horizons approaching the ~92-bar session length; "
  245|             "that collapse is a property of the corpus, reported rather than hidden."
  246|         ),
  247|     }
  248|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  249|     OUT_JSON.write_text(json.dumps(summary, indent=2, default=str))
  250| 
  251|     print(f"gap census: {census['n_sessions']} sessions, {census['n_breaks']} breaks, "
  252|           f"median session {census['session_length_bars']['median']:.0f} bars")
  253|     print(f"  buckets: {census['gap_buckets']}")
  254|     for pname in POLICIES:
  255|         r = results[pname]
  256|         print(f"\n=== {pname}")
  257|         print(f"  {'N':>5} {'evaluated':>10} {'elig%':>7} {'accepted':>9} {'rate%':>9} {'@23:45':>7} {'share':>7}")
  258|         for n in HORIZONS:
  259|             s = r["per_horizon"][str(n)]
  260|             if not s["n_evaluated"]:
  261|                 print(f"  {n:>5} {0:>10} {'--':>7} {'--':>9} {'--':>9} {'--':>7} {'--':>7}")
  262|                 continue
  263|             print(f"  {n:>5} {s['n_evaluated']:>10} {s['eligible_fraction_of_corpus']*100:>6.1f}% "
  264|                   f"{s['n_accepted']:>9} {s['acceptance_rate_pct']:>9.5f} "
  265|                   f"{s['n_accepted_on_last_slot']:>7} "
  266|                   f"{('--' if s['last_slot_share_of_accepted'] is None else f'{s['last_slot_share_of_accepted']:.2f}'):>7}")
  267|         p = r["persistence"]
  268|         print(f"  persistence: n_all_horizons={p['n_candidates_all_horizons']} "
  269|               f"score>=1: {p['n_score_ge_1']}  score==7: {p['n_score_7']}"
  270|               + (f"  (on {LAST_SLOT}: {p.get('n_score_ge_1_on_last_slot')})" if p.get("n_score_ge_1") else ""))
  271|     print(f"\nwrote: {OUT_JSON}")

### scripts.research.high_acceptance_gap_policy:load_raw  (scripts/research/high_acceptance_gap_policy.py:61-68)
   61| def load_raw() -> pd.DataFrame:
   62|     df = pd.read_parquet(RAW_PARQUET).sort_values("timestamp").reset_index(drop=True)
   63|     gap = df["timestamp"].diff().dt.total_seconds().div(60)
   64|     df["gap_before_min"] = gap
   65|     df["is_break_before"] = (gap > MODAL_GAP_MIN).fillna(True)   # first bar opens a session
   66|     df["session_id"] = df["is_break_before"].cumsum()
   67|     df["slot"] = df["timestamp"].dt.strftime("%H:%M")
   68|     return df

### scripts.research.high_acceptance_gap_policy:gap_census  (scripts/research/high_acceptance_gap_policy.py:71-90)
   71| def gap_census(df: pd.DataFrame) -> dict:
   72|     g = df["gap_before_min"].dropna()
   73|     buckets = {
   74|         "15_min_normal": int((g == 15).sum()),
   75|         "30_to_60_min": int(((g > 15) & (g <= 60)).sum()),
   76|         "75_min_overnight": int((g == 75).sum()),
   77|         "over_60_under_1000_min": int(((g > 60) & (g < 1000) & (g != 75)).sum()),
   78|         "over_1000_min_weekend_or_holiday": int((g >= 1000).sum()),
   79|     }
   80|     sizes = df.groupby("session_id").size()
   81|     return {
   82|         "modal_gap_min": MODAL_GAP_MIN,
   83|         "gap_buckets": buckets,
   84|         "n_breaks": int(df["is_break_before"].sum()),
   85|         "n_sessions": int(df["session_id"].nunique()),
   86|         "session_length_bars": {
   87|             "median": float(sizes.median()), "mean": float(sizes.mean()),
   88|             "min": int(sizes.min()), "max": int(sizes.max()),
   89|         },
   90|     }

### scripts.research.high_acceptance_gap_policy:summarize  (scripts/research/high_acceptance_gap_policy.py:151-185)
  151| def summarize(df: pd.DataFrame, res: pd.DataFrame, n: int, policy: str) -> dict:
  152|     if res.empty:
  153|         return {"n_evaluated": 0, "n_accepted": 0, "acceptance_rate": None,
  154|                 "note": "no candidate has a usable window at this horizon under this policy"}
  155|     slots = df["slot"].to_numpy()[res["candidate_index"].to_numpy()]
  156|     acc = res["acceptance_score"] > 0
  157|     n_acc = int(acc.sum())
  158|     out = {
  159|         "n_evaluated": int(len(res)),
  160|         "eligible_fraction_of_corpus": round(len(res) / (len(df) - n if len(df) > n else 1), 4),
  161|         "n_accepted": n_acc,
  162|         "acceptance_rate_pct": round(float(acc.mean()) * 100, 5),
  163|         "n_accepted_on_last_slot": int((slots[acc.to_numpy()] == LAST_SLOT).sum()),
  164|         "last_slot_share_of_accepted": (
  165|             round(float((slots[acc.to_numpy()] == LAST_SLOT).mean()), 4) if n_acc else None
  166|         ),
  167|         "effective_bars": {
  168|             "median": float(res["effective_bars"].median()),
  169|             "mean": float(res["effective_bars"].mean()),
  170|             "min": int(res["effective_bars"].min()),
  171|         },
  172|     }
  173|     if policy == "POLICY_C_TERMINATE_AT_BREAK":
  174|         keep = res[res["effective_bars"] >= MATCHED_MIN_EFF[n]]
  175|         if len(keep):
  176|             a2 = keep["acceptance_score"] > 0
  177|             s2 = df["slot"].to_numpy()[keep["candidate_index"].to_numpy()]
  178|             out["matched_min_effective_bars"] = {
  179|                 "min_effective_bars": MATCHED_MIN_EFF[n],
  180|                 "n_evaluated": int(len(keep)),
  181|                 "n_accepted": int(a2.sum()),
  182|                 "acceptance_rate_pct": round(float(a2.mean()) * 100, 5),
  183|                 "n_accepted_on_last_slot": int((s2[a2.to_numpy()] == LAST_SLOT).sum()),
  184|             }
  185|     return out

### scripts.research.high_acceptance_gap_policy:persistence  (scripts/research/high_acceptance_gap_policy.py:188-217)
  188| def persistence(df: pd.DataFrame, per_h: dict[int, pd.DataFrame]) -> dict:
  189|     """0-7 persistent score over candidates evaluable at EVERY horizon under this policy."""
  190|     common = None
  191|     for n in HORIZONS:
  192|         r = per_h[n]
  193|         s = set(r["candidate_index"].tolist()) if not r.empty else set()
  194|         common = s if common is None else (common & s)
  195|     common = sorted(common or [])
  196|     if not common:
  197|         return {"n_candidates_all_horizons": 0, "score_histogram": {}, "n_score_ge_1": 0,
  198|                 "n_score_7": 0, "note": "no candidate is evaluable at every horizon under this policy"}
  199|     score = np.zeros(len(common), dtype=int)
  200|     pos = {c: k for k, c in enumerate(common)}
  201|     for n in HORIZONS:
  202|         r = per_h[n]
  203|         sub = r[r["candidate_index"].isin(common)]
  204|         idx = np.array([pos[c] for c in sub["candidate_index"]])
  205|         score[idx] += (sub["acceptance_score"].to_numpy() > 0).astype(int)
  206|     slots = df["slot"].to_numpy()[np.array(common)]
  207|     ge1 = score >= 1
  208|     return {
  209|         "n_candidates_all_horizons": len(common),
  210|         "score_histogram": {int(k): int(v) for k, v in zip(*np.unique(score, return_counts=True))},
  211|         "n_score_ge_1": int(ge1.sum()),
  212|         "n_score_7": int((score == 7).sum()),
  213|         "n_score_ge_1_on_last_slot": int((slots[ge1] == LAST_SLOT).sum()),
  214|         "last_slot_share_of_events": (
  215|             round(float((slots[ge1] == LAST_SLOT).mean()), 4) if ge1.any() else None
  216|         ),
  217|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.m15_structural_range:M15StructuralLiquidityRange.size  src/config_layer/m15_structural_range.py:58  `def size(self) -> float:`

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


============================== PACKET D-0457 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0457 (tier D) - root scripts.research.high_acceptance_group_ablation:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_frame -> local_atr -> split -> ablate -> fit_ridge -> verdict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_group_ablation:main  (scripts/research/high_acceptance_group_ablation.py:182-220)
  182| def main() -> None:
  183|     df = load_frame()
  184|     train, holdout = split(df)
  185| 
  186|     per_target = {}
  187|     for t in TARGETS:
  188|         res = ablate(train, holdout, t)
  189|         res["verdict"] = verdict(res)
  190|         per_target[t] = res
  191| 
  192|     summary = {
  193|         "horizon": HORIZON,
  194|         "primary_target": PRIMARY_TARGET,
  195|         "feature_groups": FEATURE_GROUPS,
  196|         "n_train": int(len(train)),
  197|         "n_holdout": int(len(holdout)),
  198|         "per_target": per_target,
  199|         "note": (
  200|             "Ablation of the EXISTING Ridge over the EXISTING phase-2 features. No new features, "
  201|             "no new model families, no clustering. Descriptive only: no classification, no "
  202|             "trading meaning, no promotion authority."
  203|         ),
  204|     }
  205|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  206|     OUT_JSON.write_text(json.dumps(summary, indent=2, default=str))
  207| 
  208|     for t in TARGETS:
  209|         r = per_target[t]
  210|         star = "  <-- PRIMARY" if t == PRIMARY_TARGET else ""
  211|         print(f"\n=== {t}{star}")
  212|         print(f"  full model holdout spearman = {r['full_model']['holdout_spearman_r']:+.4f}")
  213|         print(f"  {'group':18s} {'SOLO rho':>10s} {'frac_full':>10s} {'LOGO rho':>10s} {'delta':>9s}")
  214|         for g in FEATURE_GROUPS:
  215|             s, l = r["solo_group"][g], r["leave_one_group_out"][g]
  216|             print(f"  {g:18s} {s['holdout_spearman_r']:+10.4f} "
  217|                   f"{(s['frac_of_full_spearman'] or 0):10.2f} "
  218|                   f"{l['holdout_spearman_r']:+10.4f} {l['delta_vs_full_spearman']:+9.4f}")
  219|         print(f"  VERDICT: {r['verdict']['label']}")
  220|     print(f"\nwrote: {OUT_JSON}")

### scripts.research.high_acceptance_group_ablation:load_frame  (scripts/research/high_acceptance_group_ablation.py:88-101)
   88| def load_frame() -> pd.DataFrame:
   89|     df = pd.read_parquet(FEATURES_PARQUET).sort_values("candidate_index").reset_index(drop=True)
   90|     raw = pd.read_parquet(RAW_PARQUET)
   91|     stable = local_atr(raw).rolling(
   92|         STABLE_ATR_WINDOW, min_periods=STABLE_ATR_MIN_PERIODS
   93|     ).median()
   94|     denom = stable.reindex(df["candidate_index"].to_numpy()).to_numpy()
   95|     with np.errstate(divide="ignore", invalid="ignore"):
   96|         df["acceptance_score_stable_norm"] = np.where(
   97|             denom > 0, df["acceptance_score"] / denom, np.nan
   98|         )
   99|     for col in BOOLEAN_COLS:
  100|         df[col] = df[col].astype(float)
  101|     return df

### scripts.research.high_acceptance_group_ablation:local_atr  (scripts/research/high_acceptance_group_ablation.py:79-85)
   79| def local_atr(raw: pd.DataFrame) -> pd.Series:
   80|     high, low, close = raw["high"], raw["low"], raw["close"]
   81|     prev_close = close.shift(1)
   82|     tr = pd.concat(
   83|         [(high - low).abs(), (high - prev_close).abs(), (low - prev_close).abs()], axis=1
   84|     ).max(axis=1)
   85|     return tr.rolling(14, min_periods=14).mean()

### scripts.research.high_acceptance_group_ablation:split  (scripts/research/high_acceptance_group_ablation.py:104-112)
  104| def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
  105|     n = len(df)
  106|     at = int(n * TRAIN_FRAC)
  107|     holdout = df.iloc[at:].reset_index(drop=True)
  108|     train_raw = df.iloc[:at]
  109|     train = train_raw.iloc[: len(train_raw) - EMBARGO_ROWS].reset_index(drop=True)
  110|     if not int(train["candidate_index"].iloc[-1]) + HORIZON < int(holdout["candidate_index"].iloc[0]):
  111|         raise AssertionError("embargo insufficient — forward windows overlap the split")
  112|     return train, holdout

### scripts.research.high_acceptance_group_ablation:ablate  (scripts/research/high_acceptance_group_ablation.py:130-156)
  130| def ablate(train: pd.DataFrame, holdout: pd.DataFrame, target: str) -> dict:
  131|     full = fit_ridge(train, holdout, ALL_FEATURES, target)
  132|     logo, solo = {}, {}
  133|     for name, feats in FEATURE_GROUPS.items():
  134|         rest = [f for f in ALL_FEATURES if f not in feats]
  135|         r_logo = fit_ridge(train, holdout, rest, target)
  136|         r_solo = fit_ridge(train, holdout, feats, target)
  137|         r_logo["delta_vs_full_spearman"] = r_logo["holdout_spearman_r"] - full["holdout_spearman_r"]
  138|         r_solo["frac_of_full_spearman"] = (
  139|             r_solo["holdout_spearman_r"] / full["holdout_spearman_r"]
  140|             if full["holdout_spearman_r"] else None
  141|         )
  142|         logo[name], solo[name] = r_logo, r_solo
  143| 
  144|     worst_logo = min(logo.items(), key=lambda kv: kv[1]["delta_vs_full_spearman"])
  145|     best_solo = max(solo.items(), key=lambda kv: kv[1]["holdout_spearman_r"])
  146|     return {
  147|         "full_model": full,
  148|         "leave_one_group_out": logo,
  149|         "solo_group": solo,
  150|         "largest_logo_drop": {"group": worst_logo[0], "delta": worst_logo[1]["delta_vs_full_spearman"]},
  151|         "best_solo_group": {
  152|             "group": best_solo[0],
  153|             "spearman": best_solo[1]["holdout_spearman_r"],
  154|             "frac_of_full": best_solo[1]["frac_of_full_spearman"],
  155|         },
  156|     }

### scripts.research.high_acceptance_group_ablation:fit_ridge  (scripts/research/high_acceptance_group_ablation.py:115-127)
  115| def fit_ridge(train: pd.DataFrame, holdout: pd.DataFrame, feats: list[str], target: str) -> dict:
  116|     cols = feats + [target]
  117|     tr, ho = train.dropna(subset=cols), holdout.dropna(subset=cols)
  118|     scaler = StandardScaler().fit(tr[feats])
  119|     model = RidgeCV(alphas=RIDGE_ALPHAS, cv=5).fit(scaler.transform(tr[feats]), tr[target])
  120|     pred = model.predict(scaler.transform(ho[feats]))
  121|     rho, p = spearmanr(pred, ho[target])
  122|     return {
  123|         "n_features": len(feats),
  124|         "holdout_spearman_r": float(rho),
  125|         "holdout_spearman_p": float(p),
  126|         "holdout_r2": float(r2_score(ho[target], pred)),
  127|     }

### scripts.research.high_acceptance_group_ablation:verdict  (scripts/research/high_acceptance_group_ablation.py:159-179)
  159| def verdict(res: dict) -> dict:
  160|     """Concentrated vs distributed, on pre-stated numeric criteria."""
  161|     full = res["full_model"]["holdout_spearman_r"]
  162|     max_drop = -res["largest_logo_drop"]["delta"]          # positive magnitude of worst loss
  163|     best_solo_frac = res["best_solo_group"]["frac_of_full"] or 0.0
  164|     if best_solo_frac >= 0.80 and max_drop >= 0.5 * abs(full):
  165|         label = "CONCENTRATED"
  166|     elif best_solo_frac < 0.80 and max_drop < 0.25 * abs(full):
  167|         label = "DISTRIBUTED_REDUNDANT"
  168|     else:
  169|         label = "MIXED"
  170|     return {
  171|         "label": label,
  172|         "full_spearman": full,
  173|         "largest_logo_drop_magnitude": max_drop,
  174|         "best_solo_fraction_of_full": best_solo_frac,
  175|         "criteria": (
  176|             "CONCENTRATED if best SOLO >= 80% of full AND worst LOGO loses >= 50% of full; "
  177|             "DISTRIBUTED_REDUNDANT if best SOLO < 80% AND worst LOGO loses < 25%; else MIXED"
  178|         ),
  179|     }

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


============================== PACKET D-0458 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0458 (tier D) - root scripts.research.high_acceptance_multivariate_model:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_matrix -> chronological_split -> drop_nan_rows -> multicollinearity_flags -> fit_ridge -> fit_gbm
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_multivariate_model:main  (scripts/research/high_acceptance_multivariate_model.py:196-227)
  196| def main() -> None:
  197|     df = load_matrix()
  198|     train, holdout, split_info = chronological_split(df)
  199|     train, holdout, nan_info = drop_nan_rows(train, holdout)
  200| 
  201|     corr_flags = multicollinearity_flags(train)
  202|     ridge = fit_ridge(train, holdout)
  203|     gbm = fit_gbm(train, holdout)
  204| 
  205|     summary = {
  206|         "horizon": HORIZON,
  207|         "split": split_info,
  208|         "nan_handling": nan_info,
  209|         "multicollinearity_flags_abs_r_gt_0.7": corr_flags,
  210|         "ridge": ridge,
  211|         "gradient_boosting": gbm,
  212|         "gbm_minus_ridge_holdout_r2": gbm["holdout_r2"] - ridge["holdout_r2"],
  213|         "note": (
  214|             "Fit quality and feature importance only. No classification, no trading meaning, "
  215|             "no ontology vocabulary, no promotion authority. Chronological split with a "
  216|             f"{EMBARGO_ROWS}-row embargo prevents forward-window leakage across train/holdout."
  217|         ),
  218|     }
  219|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  220|     OUT_SUMMARY_JSON.write_text(json.dumps(summary, indent=2, default=str))
  221| 
  222|     print(f"train={split_info['n_train']} (embargo dropped {split_info['n_embargo_dropped']}) "
  223|           f"holdout={split_info['n_holdout']} no_overlap={split_info['no_forward_window_overlap']}")
  224|     print(f"ridge  holdout R2={ridge['holdout_r2']:.4f} spearman={ridge['holdout_spearman_r']:.4f}")
  225|     print(f"gbm    holdout R2={gbm['holdout_r2']:.4f} spearman={gbm['holdout_spearman_r']:.4f}")
  226|     print(f"gbm - ridge R2 = {summary['gbm_minus_ridge_holdout_r2']:.4f}")
  227|     print(f"wrote: {OUT_SUMMARY_JSON}")

### scripts.research.high_acceptance_multivariate_model:chronological_split  (scripts/research/high_acceptance_multivariate_model.py:79-103)
   79| def chronological_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
   80|     n = len(df)
   81|     split_at = int(n * TRAIN_FRAC)
   82|     holdout = df.iloc[split_at:].reset_index(drop=True)
   83|     train_raw = df.iloc[:split_at]
   84|     train = train_raw.iloc[: max(0, len(train_raw) - EMBARGO_ROWS)].reset_index(drop=True)
   85| 
   86|     last_train_idx = int(train["candidate_index"].iloc[-1])
   87|     first_holdout_idx = int(holdout["candidate_index"].iloc[0])
   88|     no_overlap = (last_train_idx + HORIZON) < first_holdout_idx
   89| 
   90|     info = {
   91|         "n_total": n,
   92|         "n_train_before_embargo": len(train_raw),
   93|         "n_embargo_dropped": len(train_raw) - len(train),
   94|         "n_train": len(train),
   95|         "n_holdout": len(holdout),
   96|         "last_train_candidate_index": last_train_idx,
   97|         "first_holdout_candidate_index": first_holdout_idx,
   98|         "embargo_gap_bars": first_holdout_idx - last_train_idx,
   99|         "no_forward_window_overlap": bool(no_overlap),
  100|     }
  101|     if not no_overlap:
  102|         raise AssertionError(f"embargo insufficient: {info}")
  103|     return train, holdout, info

### scripts.research.high_acceptance_multivariate_model:drop_nan_rows  (scripts/research/high_acceptance_multivariate_model.py:106-117)
  106| def drop_nan_rows(train: pd.DataFrame, holdout: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
  107|     cols = FEATURE_COLS + [TARGET_COL]
  108|     n_train_before, n_holdout_before = len(train), len(holdout)
  109|     train_clean = train.dropna(subset=cols).reset_index(drop=True)
  110|     holdout_clean = holdout.dropna(subset=cols).reset_index(drop=True)
  111|     info = {
  112|         "train_rows_dropped_for_nan": n_train_before - len(train_clean),
  113|         "holdout_rows_dropped_for_nan": n_holdout_before - len(holdout_clean),
  114|         "n_train_final": len(train_clean),
  115|         "n_holdout_final": len(holdout_clean),
  116|     }
  117|     return train_clean, holdout_clean, info

### scripts.research.high_acceptance_multivariate_model:multicollinearity_flags  (scripts/research/high_acceptance_multivariate_model.py:120-130)
  120| def multicollinearity_flags(train: pd.DataFrame) -> list[dict]:
  121|     corr = train[FEATURE_COLS].corr(method="pearson")
  122|     flags = []
  123|     cols = FEATURE_COLS
  124|     for i in range(len(cols)):
  125|         for j in range(i + 1, len(cols)):
  126|             r = corr.iloc[i, j]
  127|             if pd.notna(r) and abs(r) > CORR_FLAG_THRESHOLD:
  128|                 flags.append({"a": cols[i], "b": cols[j], "pearson_r": float(r)})
  129|     flags.sort(key=lambda f: abs(f["pearson_r"]), reverse=True)
  130|     return flags

### scripts.research.high_acceptance_multivariate_model:fit_ridge  (scripts/research/high_acceptance_multivariate_model.py:133-159)
  133| def fit_ridge(train: pd.DataFrame, holdout: pd.DataFrame) -> dict:
  134|     scaler = StandardScaler().fit(train[FEATURE_COLS])
  135|     x_train = scaler.transform(train[FEATURE_COLS])
  136|     x_holdout = scaler.transform(holdout[FEATURE_COLS])
  137|     y_train = train[TARGET_COL].to_numpy()
  138|     y_holdout = holdout[TARGET_COL].to_numpy()
  139| 
  140|     model = RidgeCV(alphas=RIDGE_ALPHAS, cv=5).fit(x_train, y_train)
  141|     pred = model.predict(x_holdout)
  142|     r2 = float(r2_score(y_holdout, pred))
  143|     rho, p = spearmanr(pred, y_holdout)
  144| 
  145|     coefs = sorted(
  146|         (
  147|             {"feature": f, "standardized_coef": float(c)}
  148|             for f, c in zip(FEATURE_COLS, model.coef_)
  149|         ),
  150|         key=lambda r: abs(r["standardized_coef"]),
  151|         reverse=True,
  152|     )
  153|     return {
  154|         "alpha_selected": float(model.alpha_),
  155|         "holdout_r2": r2,
  156|         "holdout_spearman_r": float(rho),
  157|         "holdout_spearman_p": float(p),
  158|         "coefficients_ranked": coefs,
  159|     }

### scripts.research.high_acceptance_multivariate_model:fit_gbm  (scripts/research/high_acceptance_multivariate_model.py:162-193)
  162| def fit_gbm(train: pd.DataFrame, holdout: pd.DataFrame) -> dict:
  163|     x_train = train[FEATURE_COLS].to_numpy()
  164|     x_holdout = holdout[FEATURE_COLS].to_numpy()
  165|     y_train = train[TARGET_COL].to_numpy()
  166|     y_holdout = holdout[TARGET_COL].to_numpy()
  167| 
  168|     model = HistGradientBoostingRegressor(random_state=SEED).fit(x_train, y_train)
  169|     pred = model.predict(x_holdout)
  170|     r2 = float(r2_score(y_holdout, pred))
  171|     rho, p = spearmanr(pred, y_holdout)
  172| 
  173|     perm = permutation_importance(
  174|         model, x_holdout, y_holdout, n_repeats=20, random_state=SEED, scoring="r2"
  175|     )
  176|     importances = sorted(
  177|         (
  178|             {
  179|                 "feature": f,
  180|                 "perm_importance_mean": float(m),
  181|                 "perm_importance_std": float(s),
  182|             }
  183|             for f, m, s in zip(FEATURE_COLS, perm.importances_mean, perm.importances_std)
  184|         ),
  185|         key=lambda r: r["perm_importance_mean"],
  186|         reverse=True,
  187|     )
  188|     return {
  189|         "holdout_r2": r2,
  190|         "holdout_spearman_r": float(rho),
  191|         "holdout_spearman_p": float(p),
  192|         "permutation_importance_ranked": importances,
  193|     }
TRIVIAL (omitted, <= 4 lines): load_matrix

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


============================== PACKET D-0459 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0459 (tier D) - root scripts.research.high_acceptance_normalization_control:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_with_stable_target -> local_atr -> chronological_split -> pooled_spearman -> fit_models -> stability_table
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_normalization_control:main  (scripts/research/high_acceptance_normalization_control.py:232-284)
  232| def main() -> None:
  233|     df = load_with_stable_target()
  234|     train, holdout, split_info = chronological_split(df)
  235| 
  236|     per_target = {}
  237|     for t in TARGETS:
  238|         per_target[t] = {
  239|             "label": TARGET_LABELS[t],
  240|             "pooled_spearman": pooled_spearman(df, t),
  241|             "models": fit_models(train, holdout, t),
  242|         }
  243| 
  244|     stability = stability_table(per_target)
  245|     unstable = [r["feature"] for r in stability if not r["sign_stable_across_denominators"]]
  246| 
  247|     summary = {
  248|         "horizon": HORIZON,
  249|         "split": split_info,
  250|         "stable_denominator": {
  251|             "window_bars": STABLE_ATR_WINDOW,
  252|             "min_periods": STABLE_ATR_MIN_PERIODS,
  253|             "construction": "rolling median of ATR(14) over the PRIOR window — backward-only, forward-blind",
  254|         },
  255|         "targets": {t: TARGET_LABELS[t] for t in TARGETS},
  256|         "per_target": per_target,
  257|         "sign_stability_ranked": stability,
  258|         "denominator_dependent_features": unstable,
  259|         "note": (
  260|             "Fit quality, correlation and feature ranking only. A feature listed in "
  261|             "denominator_dependent_features changes sign when the metric's denominator changes, "
  262|             "and any claim resting on it is a claim about the measurement, not the market. "
  263|             "No classification, no trading meaning, no promotion authority."
  264|         ),
  265|     }
  266|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  267|     OUT_JSON.write_text(json.dumps(summary, indent=2, default=str))
  268| 
  269|     print(f"split: train={split_info['n_train']} holdout={split_info['n_holdout']} "
  270|           f"(embargo {split_info['n_embargo_dropped']})")
  271|     for t in TARGETS:
  272|         m = per_target[t]["models"]
  273|         sp = per_target[t]["pooled_spearman"]["atr_zscore"]["spearman_r"]
  274|         print(f"\n{t}  [{TARGET_LABELS[t]}]")
  275|         print(f"  pooled spearman(atr_zscore) = {sp:+.4f}")
  276|         print(f"  ridge  holdout R2={m['ridge']['holdout_r2']:+.4f} "
  277|               f"spearman={m['ridge']['holdout_spearman_r']:+.4f} "
  278|               f"| top coef: {m['ridge']['coefficients_ranked'][0]['feature']} "
  279|               f"({m['ridge']['coefficients_ranked'][0]['standardized_coef']:+.3f})")
  280|         print(f"  gbm    holdout R2={m['gradient_boosting']['holdout_r2']:+.4f} "
  281|               f"spearman={m['gradient_boosting']['holdout_spearman_r']:+.4f} "
  282|               f"| top perm: {m['gradient_boosting']['permutation_importance_ranked'][0]['feature']}")
  283|     print(f"\ndenominator-dependent features ({len(unstable)}): {unstable}")
  284|     print(f"wrote: {OUT_JSON}")

### scripts.research.high_acceptance_normalization_control:load_with_stable_target  (scripts/research/high_acceptance_normalization_control.py:104-120)
  104| def load_with_stable_target() -> pd.DataFrame:
  105|     df = pd.read_parquet(FEATURES_PARQUET).sort_values("candidate_index").reset_index(drop=True)
  106|     raw = pd.read_parquet(RAW_PARQUET)
  107| 
  108|     atr = local_atr(raw)
  109|     # Forward-blind by construction: rolling() only ever looks backward.
  110|     stable = atr.rolling(STABLE_ATR_WINDOW, min_periods=STABLE_ATR_MIN_PERIODS).median()
  111|     stable_at_candidate = stable.reindex(df["candidate_index"].to_numpy()).to_numpy()
  112| 
  113|     with np.errstate(divide="ignore", invalid="ignore"):
  114|         df["acceptance_score_stable_norm"] = np.where(
  115|             stable_at_candidate > 0, df["acceptance_score"] / stable_at_candidate, np.nan
  116|         )
  117|     df["_stable_denominator"] = stable_at_candidate
  118|     for col in BOOLEAN_COLS:
  119|         df[col] = df[col].astype(float)
  120|     return df

### scripts.research.high_acceptance_normalization_control:local_atr  (scripts/research/high_acceptance_normalization_control.py:95-101)
   95| def local_atr(raw: pd.DataFrame) -> pd.Series:
   96|     high, low, close = raw["high"], raw["low"], raw["close"]
   97|     prev_close = close.shift(1)
   98|     tr = pd.concat(
   99|         [(high - low).abs(), (high - prev_close).abs(), (low - prev_close).abs()], axis=1
  100|     ).max(axis=1)
  101|     return tr.rolling(14, min_periods=14).mean()

### scripts.research.high_acceptance_normalization_control:chronological_split  (scripts/research/high_acceptance_normalization_control.py:123-141)
  123| def chronological_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
  124|     n = len(df)
  125|     split_at = int(n * TRAIN_FRAC)
  126|     holdout = df.iloc[split_at:].reset_index(drop=True)
  127|     train_raw = df.iloc[:split_at]
  128|     train = train_raw.iloc[: max(0, len(train_raw) - EMBARGO_ROWS)].reset_index(drop=True)
  129| 
  130|     last_train_idx = int(train["candidate_index"].iloc[-1])
  131|     first_holdout_idx = int(holdout["candidate_index"].iloc[0])
  132|     if not (last_train_idx + HORIZON) < first_holdout_idx:
  133|         raise AssertionError("embargo insufficient — forward windows overlap across the split")
  134|     return train, holdout, {
  135|         "n_total": n,
  136|         "n_train": len(train),
  137|         "n_holdout": len(holdout),
  138|         "n_embargo_dropped": len(train_raw) - len(train),
  139|         "embargo_gap_bars": first_holdout_idx - last_train_idx,
  140|         "no_forward_window_overlap": True,
  141|     }

### scripts.research.high_acceptance_normalization_control:pooled_spearman  (scripts/research/high_acceptance_normalization_control.py:144-153)
  144| def pooled_spearman(df: pd.DataFrame, target: str) -> dict:
  145|     out = {}
  146|     for col in FEATURE_COLS:
  147|         sub = df[[col, target]].dropna()
  148|         if len(sub) < 3:
  149|             out[col] = {"n": len(sub), "spearman_r": None, "p": None}
  150|             continue
  151|         r, p = spearmanr(sub[col], sub[target])
  152|         out[col] = {"n": int(len(sub)), "spearman_r": float(r), "p": float(p)}
  153|     return out

### scripts.research.high_acceptance_normalization_control:fit_models  (scripts/research/high_acceptance_normalization_control.py:156-203)
  156| def fit_models(train: pd.DataFrame, holdout: pd.DataFrame, target: str) -> dict:
  157|     cols = FEATURE_COLS + [target]
  158|     tr = train.dropna(subset=cols)
  159|     ho = holdout.dropna(subset=cols)
  160| 
  161|     scaler = StandardScaler().fit(tr[FEATURE_COLS])
  162|     x_tr, x_ho = scaler.transform(tr[FEATURE_COLS]), scaler.transform(ho[FEATURE_COLS])
  163|     y_tr, y_ho = tr[target].to_numpy(), ho[target].to_numpy()
  164| 
  165|     ridge = RidgeCV(alphas=RIDGE_ALPHAS, cv=5).fit(x_tr, y_tr)
  166|     r_pred = ridge.predict(x_ho)
  167|     r_rho, _ = spearmanr(r_pred, y_ho)
  168|     ridge_coefs = sorted(
  169|         ({"feature": f, "standardized_coef": float(c)} for f, c in zip(FEATURE_COLS, ridge.coef_)),
  170|         key=lambda r: abs(r["standardized_coef"]),
  171|         reverse=True,
  172|     )
  173| 
  174|     gbm = HistGradientBoostingRegressor(random_state=SEED).fit(tr[FEATURE_COLS].to_numpy(), y_tr)
  175|     g_pred = gbm.predict(ho[FEATURE_COLS].to_numpy())
  176|     g_rho, _ = spearmanr(g_pred, y_ho)
  177|     perm = permutation_importance(
  178|         gbm, ho[FEATURE_COLS].to_numpy(), y_ho, n_repeats=20, random_state=SEED, scoring="r2"
  179|     )
  180|     gbm_imp = sorted(
  181|         (
  182|             {"feature": f, "perm_importance_mean": float(m)}
  183|             for f, m in zip(FEATURE_COLS, perm.importances_mean)
  184|         ),
  185|         key=lambda r: r["perm_importance_mean"],
  186|         reverse=True,
  187|     )
  188| 
  189|     return {
  190|         "n_train": int(len(tr)),
  191|         "n_holdout": int(len(ho)),
  192|         "ridge": {
  193|             "alpha_selected": float(ridge.alpha_),
  194|             "holdout_r2": float(r2_score(y_ho, r_pred)),
  195|             "holdout_spearman_r": float(r_rho),
  196|             "coefficients_ranked": ridge_coefs,
  197|         },
  198|         "gradient_boosting": {
  199|             "holdout_r2": float(r2_score(y_ho, g_pred)),
  200|             "holdout_spearman_r": float(g_rho),
  201|             "permutation_importance_ranked": gbm_imp,
  202|         },
  203|     }

### scripts.research.high_acceptance_normalization_control:stability_table  (scripts/research/high_acceptance_normalization_control.py:206-229)
  206| def stability_table(per_target: dict) -> list[dict]:
  207|     """Per feature: does the pooled-Spearman sign and the Ridge-coef sign hold across denominators?"""
  208|     rows = []
  209|     for col in FEATURE_COLS:
  210|         sp = {t: per_target[t]["pooled_spearman"][col]["spearman_r"] for t in TARGETS}
  211|         ridge_map = {
  212|             t: {c["feature"]: c["standardized_coef"] for c in per_target[t]["models"]["ridge"]["coefficients_ranked"]}
  213|             for t in TARGETS
  214|         }
  215|         rc = {t: ridge_map[t][col] for t in TARGETS}
  216| 
  217|         sp_signs = {np.sign(v) for v in sp.values() if v is not None and not np.isnan(v)}
  218|         rc_signs = {np.sign(v) for v in rc.values() if v is not None and not np.isnan(v)}
  219|         rows.append({
  220|             "feature": col,
  221|             "spearman_by_target": {t: (None if sp[t] is None else round(sp[t], 4)) for t in TARGETS},
  222|             "ridge_coef_by_target": {t: round(rc[t], 4) for t in TARGETS},
  223|             "spearman_sign_stable": len(sp_signs) <= 1,
  224|             "ridge_sign_stable": len(rc_signs) <= 1,
  225|             "sign_stable_across_denominators": len(sp_signs) <= 1 and len(rc_signs) <= 1,
  226|             "max_abs_spearman": max((abs(v) for v in sp.values() if v is not None), default=None),
  227|         })
  228|     rows.sort(key=lambda r: (r["max_abs_spearman"] or 0), reverse=True)
  229|     return rows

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


============================== PACKET D-0461 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0461 (tier D) - root scripts.research.high_acceptance_regime_stability:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_frame -> local_atr -> trailing_tercile_regime -> walk_forward -> _fit_predict -> _rho -> decorrelation_probe
- Called from: scripts.research.high_acceptance_regime_stability:regime_stratified

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_regime_stability:main  (scripts/research/high_acceptance_regime_stability.py:249-294)
  249| def main() -> None:
  250|     df = load_frame()
  251|     per_target = {}
  252|     for t in TARGETS:
  253|         per_target[t] = {
  254|             "walk_forward": walk_forward(df, t),
  255|             "regime_stratified": regime_stratified(df, t),
  256|         }
  257| 
  258|     summary = {
  259|         "horizon": HORIZON,
  260|         "primary_target": PRIMARY_TARGET,
  261|         "regime_construction": {
  262|             "atr_period": ATR_PERIOD,
  263|             "tercile_window": TERCILE_WINDOW,
  264|             "cuts_pct": [LOWER_PCT, UPPER_PCT],
  265|             "source": "mirrors src/interpreters/regime_observer.py:43-48, backward-only",
  266|         },
  267|         "walk_forward_config": {"n_folds": N_FOLDS, "min_train_rows": MIN_TRAIN_ROWS,
  268|                                 "embargo_rows": EMBARGO_ROWS},
  269|         "per_target": per_target,
  270|         "note": (
  271|             "Same Ridge, same phase-2 features throughout. No new features, no new model "
  272|             "families, no clustering. Descriptive only: no classification, no trading meaning, "
  273|             "no promotion authority."
  274|         ),
  275|     }
  276|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  277|     OUT_JSON.write_text(json.dumps(summary, indent=2, default=str))
  278| 
  279|     for t in TARGETS:
  280|         star = "  <-- PRIMARY" if t == PRIMARY_TARGET else ""
  281|         wf, rs = per_target[t]["walk_forward"], per_target[t]["regime_stratified"]
  282|         a = wf["across_folds"]
  283|         print(f"\n=== {t}{star}")
  284|         print(f"  walk-forward ({wf['n_folds_run']} folds): mean rho={a['mean_spearman']:+.4f} "
  285|               f"sd={a['std_spearman']:.4f} range=[{a['min_spearman']:+.4f}, {a['max_spearman']:+.4f}] "
  286|               f"positive={a['positive_fold_fraction']:.2f}")
  287|         print(f"  mean WITHIN-BLOCK rho across folds = {a['mean_within_block_spearman']:+.4f}"
  288|               f"   (vs global {a['mean_spearman']:+.4f})")
  289|         print(f"  regime-stratified (single split, overall {rs['overall_spearman']:+.4f}):")
  290|         for lab, v in rs["by_regime"].items():
  291|             wb = v["within_block_spearman"]
  292|             print(f"    {lab:11s} n={v['n']:6d} rho={v['spearman_r']:+.4f} "
  293|                   f"within_block={'n/a' if wb is None else f'{wb:+.4f}'}")
  294|     print(f"\nwrote: {OUT_JSON}")

### scripts.research.high_acceptance_regime_stability:load_frame  (scripts/research/high_acceptance_regime_stability.py:111-125)
  111| def load_frame() -> pd.DataFrame:
  112|     df = pd.read_parquet(FEATURES_PARQUET).sort_values("candidate_index").reset_index(drop=True)
  113|     raw = pd.read_parquet(RAW_PARQUET)
  114|     atr = local_atr(raw)
  115| 
  116|     stable = atr.rolling(STABLE_ATR_WINDOW, min_periods=STABLE_ATR_MIN_PERIODS).median()
  117|     denom = stable.reindex(df["candidate_index"].to_numpy()).to_numpy()
  118|     with np.errstate(divide="ignore", invalid="ignore"):
  119|         df["acceptance_score_stable_norm"] = np.where(denom > 0, df["acceptance_score"] / denom, np.nan)
  120| 
  121|     regime = trailing_tercile_regime(atr)
  122|     df["regime"] = regime.reindex(df["candidate_index"].to_numpy()).to_numpy()
  123|     for col in BOOLEAN_COLS:
  124|         df[col] = df[col].astype(float)
  125|     return df

### scripts.research.high_acceptance_regime_stability:trailing_tercile_regime  (scripts/research/high_acceptance_regime_stability.py:99-108)
   99| def trailing_tercile_regime(atr: pd.Series) -> pd.Series:
  100|     """Compressed/Normal/Expanded by trailing ATR terciles. Backward-only: bar i uses [i-479, i]."""
  101|     lower = atr.rolling(TERCILE_WINDOW, min_periods=TERCILE_WINDOW).quantile(LOWER_PCT / 100.0)
  102|     upper = atr.rolling(TERCILE_WINDOW, min_periods=TERCILE_WINDOW).quantile(UPPER_PCT / 100.0)
  103|     out = pd.Series(pd.NA, index=atr.index, dtype="object")
  104|     out[atr <= lower] = "COMPRESSED"
  105|     out[(atr > lower) & (atr < upper)] = "NORMAL"
  106|     out[atr >= upper] = "EXPANDED"
  107|     out[lower.isna() | upper.isna()] = pd.NA
  108|     return out

### scripts.research.high_acceptance_regime_stability:walk_forward  (scripts/research/high_acceptance_regime_stability.py:175-220)
  175| def walk_forward(df: pd.DataFrame, target: str) -> dict:
  176|     cols = FEATURE_COLS + [target]
  177|     d = df.dropna(subset=cols).reset_index(drop=True)
  178|     n = len(d)
  179|     fold_size = (n - MIN_TRAIN_ROWS) // N_FOLDS
  180|     folds, all_pred, all_actual = [], [], []
  181| 
  182|     for k in range(N_FOLDS):
  183|         test_start = MIN_TRAIN_ROWS + k * fold_size
  184|         test_end = test_start + fold_size if k < N_FOLDS - 1 else n
  185|         train_end = test_start - EMBARGO_ROWS
  186|         if train_end < MIN_TRAIN_ROWS // 2 or test_end - test_start < 50:
  187|             continue
  188|         tr, ho = d.iloc[:train_end], d.iloc[test_start:test_end]
  189|         pred = _fit_predict(tr, ho, target)
  190|         actual = ho[target].to_numpy()
  191|         all_pred.append(pred)
  192|         all_actual.append(actual)
  193|         folds.append({
  194|             "fold": k,
  195|             "n_train": int(len(tr)),
  196|             "n_test": int(len(ho)),
  197|             "test_start_ts": str(ho["candidate_ts"].iloc[0]),
  198|             "test_end_ts": str(ho["candidate_ts"].iloc[-1]),
  199|             "holdout_spearman_r": _rho(pred, actual),
  200|             "decorrelation": decorrelation_probe(pred, actual),
  201|         })
  202| 
  203|     rhos = [f["holdout_spearman_r"] for f in folds if f["holdout_spearman_r"] is not None]
  204|     wb = [
  205|         f["decorrelation"]["within_block_spearman_weighted_mean"]
  206|         for f in folds
  207|         if f["decorrelation"]["within_block_spearman_weighted_mean"] is not None
  208|     ]
  209|     return {
  210|         "n_folds_run": len(folds),
  211|         "folds": folds,
  212|         "across_folds": {
  213|             "mean_spearman": float(np.mean(rhos)) if rhos else None,
  214|             "std_spearman": float(np.std(rhos)) if rhos else None,
  215|             "min_spearman": float(np.min(rhos)) if rhos else None,
  216|             "max_spearman": float(np.max(rhos)) if rhos else None,
  217|             "positive_fold_fraction": float(np.mean([r > 0 for r in rhos])) if rhos else None,
  218|             "mean_within_block_spearman": float(np.mean(wb)) if wb else None,
  219|         },
  220|     }

### scripts.research.high_acceptance_regime_stability:decorrelation_probe  (scripts/research/high_acceptance_regime_stability.py:141-172)
  141| def decorrelation_probe(pred: np.ndarray, actual: np.ndarray, block: int = HORIZON) -> dict:
  142|     """Global vs within-block vs subsampled rank correlation. See module docstring (C)."""
  143|     global_rho = _rho(pred, actual)
  144| 
  145|     block_rhos, block_ns = [], []
  146|     for start in range(0, len(pred), block):
  147|         p, a = pred[start:start + block], actual[start:start + block]
  148|         r = _rho(p, a)
  149|         if r is not None:
  150|             block_rhos.append(r)
  151|             block_ns.append(len(p))
  152|     within = float(np.average(block_rhos, weights=block_ns)) if block_rhos else None
  153| 
  154|     sub_rho = _rho(pred[::block], actual[::block])
  155| 
  156|     ratio = (within / global_rho) if (within is not None and global_rho) else None
  157|     return {
  158|         "global_spearman": global_rho,
  159|         "within_block_spearman_weighted_mean": within,
  160|         "within_block_n_blocks": len(block_rhos),
  161|         "within_block_spearman_median": float(np.median(block_rhos)) if block_rhos else None,
  162|         "within_block_positive_fraction": (
  163|             float(np.mean([r > 0 for r in block_rhos])) if block_rhos else None
  164|         ),
  165|         "subsampled_spearman": sub_rho,
  166|         "subsampled_n": int(len(pred[::block])),
  167|         "within_over_global_ratio": ratio,
  168|         "interpretation": (
  169|             "global >> within_block => co-drift with a slow latent variable, not per-bar "
  170|             "discrimination; within_block ~= global => genuine local ranking skill"
  171|         ),
  172|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.high_acceptance_regime_stability:regime_stratified  scripts/research/high_acceptance_regime_stability.py:223  `def regime_stratified(df: pd.DataFrame, target: str) -> dict:`  - Single chronological split (phase-3 geometry), holdout Spearman within each ATR tercile.
TRIVIAL (omitted, <= 4 lines): local_atr, _fit_predict, _rho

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


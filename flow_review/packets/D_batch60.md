EPIC-86 TIER D batch 60 (wave D1): 4 flows, ~1286 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0602 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0602 (tier D) - root scripts.research.xauusd_gaussian_econ_ledger:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _seed_u32 -> load_units -> train_quantiles -> assign_arms -> load_bars -> compute_net_rr_for_unit -> resolve_entry_geometry
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_gaussian_econ_ledger:main  (scripts/research/xauusd_gaussian_econ_ledger.py:414-618)
  414| def main(argv: Optional[list[str]] = None) -> int:
  415|     ap = argparse.ArgumentParser(description="E1: XAUUSD Gaussian economic ledger")
  416|     ap.add_argument("--units", default=DEFAULT_UNITS)
  417|     ap.add_argument("--corpus", default=DEFAULT_CORPUS)
  418|     ap.add_argument("--out-dir", default="results/gaussian_xauusd_econ")
  419|     ap.add_argument(
  420|         "--recompute-all-walks",
  421|         action="store_true",
  422|         help="Ignore train_y_rr; forward_walk every unit (slower, strict)",
  423|     )
  424|     args = ap.parse_args(argv)
  425| 
  426|     units_path = ROOT / args.units
  427|     if not units_path.exists():
  428|         print(f"ERROR: units not found: {units_path}", file=sys.stderr)
  429|         return 2
  430| 
  431|     from research.costs import CostModel
  432| 
  433|     cost = CostModel(round_trip_bps=COST_BPS)
  434|     seed = _seed_u32(PROTOCOL_ID)
  435| 
  436|     print(f"[E1] protocol={PROTOCOL_ID}")
  437|     print(f"[E1] units={units_path}")
  438|     print(f"[E1] authority={AUTHORITY}")
  439| 
  440|     units = load_units(units_path)
  441|     print(f"[E1] n_units={len(units)}")
  442|     q = train_quantiles(units)
  443|     print(f"[E1] train quantiles p10={q['p10']:.6f} p90={q['p90']:.6f} (train n={q['n_train_scores']})")
  444| 
  445|     arms = assign_arms(units, q, seed)
  446|     print(
  447|         f"[E1] arm sizes: "
  448|         + ", ".join(f"{k}={len(v)}" for k, v in arms.items() if not k.startswith("random_match_n_"))
  449|     )
  450| 
  451|     print("[E1] loading OHLCV bars for forward_walk (oos + optional recompute)...")
  452|     bars = load_bars(ROOT / args.corpus)
  453|     print(f"[E1] bars={len(bars)}")
  454| 
  455|     net_by_idx: list[Optional[dict]] = [None] * len(units)
  456|     fails = Counter()
  457|     for i, u in enumerate(units):
  458|         try:
  459|             if args.recompute_all_walks:
  460|                 # force walk path by clearing train payload flags
  461|                 u2 = dict(u)
  462|                 u2["train_y_rr"] = None
  463|                 net_by_idx[i] = compute_net_rr_for_unit(u2, bars, cost)
  464|             else:
  465|                 net_by_idx[i] = compute_net_rr_for_unit(u, bars, cost)
  466|         except Exception as e:
  467|             fails[type(e).__name__] += 1
  468|             net_by_idx[i] = None
  469| 
  470|     n_ok = sum(1 for x in net_by_idx if x is not None)
  471|     print(f"[E1] net_rr computed={n_ok}/{len(units)} fails={dict(fails)}")
  472| 
  473|     arm_report = evaluate_arms(units, net_by_idx, arms)
  474|     kill = apply_kill_criteria(arm_report)
  475| 
  476|     # Per-unit ledger rows (compact)
  477|     ledger_rows = []
  478|     for i, u in enumerate(units):
  479|         nr = net_by_idx[i]
  480|         if nr is None:
  481|             continue
  482|         membership = [arm for arm, idxs in arms.items() if i in idxs and not arm.startswith("random_match_n_")]
  483|         # include split-specific random membership
  484|         if i in arms.get("random_match_n_train", []):
  485|             membership.append("random_match_n_train")
  486|         if i in arms.get("random_match_n_oos", []):
  487|             membership.append("random_match_n_oos")
  488|         ledger_rows.append(
  489|             {
  490|                 "timestamp": u["timestamp"],
  491|                 "split": u["split"],
  492|                 "direction": u["direction"],
  493|                 "score": u["score"],
  494|                 "bar_index": u.get("bar_index"),
  495|                 "net_rr": nr["net_rr"],
  496|                 "gross_rr": nr["gross_rr"],
  497|                 "exit_reason": nr["exit_reason"],
  498|                 "net_source": nr["source"],
  499|                 "arms": membership,
  500|                 "reason_code_origin": u.get("reason_code_origin"),
  501|                 "journal_kind": u.get("journal_kind"),
  502|             }
  503|         )
  504| 
  505|     ts = _utc()
  506|     out_dir = ROOT / args.out_dir
  507|     out_dir.mkdir(parents=True, exist_ok=True)
  508|     ledger_path = out_dir / f"ledger_{ts}.jsonl"
  509|     with ledger_path.open("w", encoding="utf-8") as f:
  510|         for row in ledger_rows:
  511|             f.write(json.dumps(row, default=str) + "\n")
  512|     latest_ledger = out_dir / "ledger_LATEST.jsonl"
  513|     latest_ledger.write_text(ledger_path.read_text(encoding="utf-8"), encoding="utf-8")
  514| 
  515|     # serialize arm report with finite-safe PF
  516|     def _clean_metrics(m: dict) -> dict:
  517|         out = dict(m)
  518|         if out.get("pf_raw") == float("inf"):
  519|             out["pf"] = None
  520|             out["pf_infinite"] = True
  521|         out.pop("pf_raw", None)
  522|         return out
  523| 
  524|     arms_clean = {}
  525|     for arm, block in arm_report.items():
  526|         arms_clean[arm] = {
  527|             "n_members": block["n_members"],
  528|             "overall": _clean_metrics(block["overall"]),
  529|             "is": _clean_metrics(block["is"]),
  530|             "oos": _clean_metrics(block["oos"]),
  531|         }
  532| 
  533|     manifest = {
  534|         "phase": PHASE,
  535|         "protocol_id": PROTOCOL_ID,
  536|         "run_id": f"xauusd_gaussian_econ_ledger_{ts}",
  537|         "timestamp_utc": ts,
  538|         "authority": AUTHORITY,
  539|         "design_doc": (
  540|             "docs/implementation_plan/xauusd-gaussian-toward-economics-2026-07-23.md"
  541|         ),
  542|         "pre_registered": {
  543|             "exit_model": EXIT_MODEL,
  544|             "max_forward": MAX_FORWARD,
  545|             "cost_bps": COST_BPS,
  546|             "sl_atr_mult": SL_ATR_MULT,
  547|             "tp_atr_mult": TP_ATR_MULT,
  548|             "quantile_low_pct": QUANTILE_LOW,
  549|             "quantile_high_pct": QUANTILE_HIGH,
  550|             "quantiles_from": "train_split_only",
  551|             "random_seed_material": PROTOCOL_ID,
  552|             "random_seed_u32": seed,
  553|             "kill_rule": (
  554|                 "OOS nb_top_decile mean_net_rr <= OOS all_units AND "
  555|                 "<= OOS random_match_n → NO_SKILL_KILL"
  556|             ),
  557|         },
  558|         "inputs": {
  559|             "units_path": str(units_path).replace("\\", "/"),
  560|             "units_sha256": _sha256_file(units_path),
  561|             "n_units": len(units),
  562|             "corpus": str((ROOT / args.corpus)).replace("\\", "/"),
  563|             "recompute_all_walks": bool(args.recompute_all_walks),
  564|         },
  565|         "train_score_quantiles": q,
  566|         "arm_sizes": {k: len(v) for k, v in arms.items()},
  567|         "runtime": {
  568|             "n_net_ok": n_ok,
  569|             "fail_counts": dict(fails),
  570|             "net_source_counts": dict(
  571|                 Counter(
  572|                     (net_by_idx[i] or {}).get("source")
  573|                     for i in range(len(units))
  574|                     if net_by_idx[i] is not None
  575|                 )
  576|             ),
  577|         },
  578|         "arms": arms_clean,
  579|         "kill_criteria": kill,
  580|         "outputs": {
  581|             "ledger_jsonl": str(ledger_path).replace("\\", "/"),
  582|             "ledger_latest": str(latest_ledger).replace("\\", "/"),
  583|             "ledger_sha256": _sha256_file(ledger_path),
  584|             "n_ledger_rows": len(ledger_rows),
  585|         },
  586|         "not_in_scope": [
  587|             "M4 QualificationGate (E2)",
  588|             "removed_selector config change (E3)",
  589|             "economic authority / production sizing",
  590|             "post-hoc threshold retuning",
  591|         ],
  592|         "next_phase": (
  593|             "E2 M4 only if kill verdict is SKILL_SIGNAL_RESEARCH_ONLY "
  594|             "and n_oos is adequate; else CLOSE as NO_SKILL / research-only"
  595|         ),
  596|     }
  597| 
  598|     man_path = out_dir / f"e1_manifest_{ts}.json"
  599|     latest_man = out_dir / "e1_manifest_LATEST.json"
  600|     for p in (man_path, latest_man):
  601|         p.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  602| 
  603|     print("--- E1 DONE ---")
  604|     print(f"verdict:  {kill['verdict']}")
  605|     print(f"reason:   {kill['reason']}")
  606|     print(
  607|         f"OOS E[R]: top={kill.get('e_top_oos')} all={kill.get('e_all_oos')} "
  608|         f"rand={kill.get('e_random_oos')} n_top={kill.get('n_top_oos')}"
  609|     )
  610|     for arm in ("all_units", "nb_top_decile", "nb_bottom_decile", "random_match_n"):
  611|         oos = arms_clean[arm]["oos"]
  612|         print(
  613|             f"  {arm:18s} oos n={oos.get('n')} mean={oos.get('mean_net_rr')} "
  614|             f"pf={oos.get('pf')} wr={oos.get('win_rate')}"
  615|         )
  616|     print(f"ledger:   {ledger_path}")
  617|     print(f"manifest: {man_path}")
  618|     return 0

### scripts.research.xauusd_gaussian_econ_ledger:load_units  (scripts/research/xauusd_gaussian_econ_ledger.py:90-99)
   90| def load_units(path: Path) -> list[dict]:
   91|     units = []
   92|     with path.open(encoding="utf-8") as f:
   93|         for line in f:
   94|             line = line.strip()
   95|             if not line:
   96|                 continue
   97|             units.append(json.loads(line))
   98|     units.sort(key=lambda u: (u["timestamp"], u["direction"], u.get("journal_line", 0)))
   99|     return units

### scripts.research.xauusd_gaussian_econ_ledger:train_quantiles  (scripts/research/xauusd_gaussian_econ_ledger.py:102-118)
  102| def train_quantiles(units: list[dict]) -> dict:
  103|     """p10/p90 from TRAIN scores only — never peek at OOS."""
  104|     scores = [float(u["score"]) for u in units if u.get("split") == "train"]
  105|     if len(scores) < 10:
  106|         raise ValueError(f"need >=10 train scores for quantiles, got {len(scores)}")
  107|     a = np.asarray(scores, dtype=float)
  108|     return {
  109|         "n_train_scores": int(a.size),
  110|         "p10": float(np.percentile(a, QUANTILE_LOW)),
  111|         "p50": float(np.percentile(a, 50)),
  112|         "p90": float(np.percentile(a, QUANTILE_HIGH)),
  113|         "mean": float(a.mean()),
  114|         "std": float(a.std()),
  115|         "quantile_low_pct": QUANTILE_LOW,
  116|         "quantile_high_pct": QUANTILE_HIGH,
  117|         "source_split": "train_only",
  118|     }

### scripts.research.xauusd_gaussian_econ_ledger:assign_arms  (scripts/research/xauusd_gaussian_econ_ledger.py:121-162)
  121| def assign_arms(units: list[dict], q: dict, seed: int) -> dict[str, list[int]]:
  122|     """Map arm_id → list of unit indices. Quantiles from train; applied to all."""
  123|     p10, p90 = q["p10"], q["p90"]
  124|     n = len(units)
  125|     all_idx = list(range(n))
  126|     top = [i for i, u in enumerate(units) if float(u["score"]) >= p90]
  127|     bot = [i for i, u in enumerate(units) if float(u["score"]) <= p10]
  128|     long_only = [i for i, u in enumerate(units) if u.get("direction") == "long"]
  129|     short_only = [i for i, u in enumerate(units) if u.get("direction") == "short"]
  130| 
  131|     # random_match_n: size-match top-decile *overall* count, deterministic
  132|     rng = random.Random(seed)
  133|     k = len(top)
  134|     if k >= n:
  135|         rand_idx = all_idx[:]
  136|     else:
  137|         rand_idx = rng.sample(all_idx, k)
  138|     rand_idx.sort()
  139| 
  140|     # Also size-match within each split for fair IS/OOS tables
  141|     def _rand_match_split(split: str) -> list[int]:
  142|         pool = [i for i, u in enumerate(units) if u.get("split") == split]
  143|         top_s = [i for i in top if units[i].get("split") == split]
  144|         k_s = len(top_s)
  145|         if k_s == 0:
  146|             return []
  147|         if k_s >= len(pool):
  148|             return sorted(pool)
  149|         # independent stream per split
  150|         r = random.Random(seed + (1 if split == "train" else 2))
  151|         return sorted(r.sample(pool, k_s))
  152| 
  153|     return {
  154|         "all_units": all_idx,
  155|         "nb_top_decile": top,
  156|         "nb_bottom_decile": bot,
  157|         "random_match_n": rand_idx,
  158|         "random_match_n_train": _rand_match_split("train"),
  159|         "random_match_n_oos": _rand_match_split("oos"),
  160|         "long_only": long_only,
  161|         "short_only": short_only,
  162|     }

### scripts.research.xauusd_gaussian_econ_ledger:load_bars  (scripts/research/xauusd_gaussian_econ_ledger.py:165-186)
  165| def load_bars(corpus_path: Path) -> list[Bar]:
  166|     from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
  167| 
  168|     guarded = Path(guard_xauusd_csv_path(str(corpus_path), INSTRUMENT))
  169|     df = pd.read_csv(guarded)
  170|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  171|     bars: list[Bar] = []
  172|     for i in range(len(df)):
  173|         bars.append(
  174|             Bar(
  175|                 index=i,
  176|                 timestamp=df.iloc[i]["timestamp"].to_pydatetime()
  177|                 if hasattr(df.iloc[i]["timestamp"], "to_pydatetime")
  178|                 else df.iloc[i]["timestamp"],
  179|                 open=float(df.iloc[i]["open"]),
  180|                 high=float(df.iloc[i]["high"]),
  181|                 low=float(df.iloc[i]["low"]),
  182|                 close=float(df.iloc[i]["close"]),
  183|                 volume=float(df.iloc[i].get("volume", 0.0) or 0.0),
  184|             )
  185|         )
  186|     return bars

### scripts.research.xauusd_gaussian_econ_ledger:compute_net_rr_for_unit  (scripts/research/xauusd_gaussian_econ_ledger.py:220-274)
  220| def compute_net_rr_for_unit(unit: dict, bars: list[Bar], cost) -> dict:
  221|     """Governing exit geometry + cost → net R for one unit."""
  222|     from research.contracts import Signal
  223|     from research.measurement.forward_walk import forward_walk
  224| 
  225|     # Fast path: train units already carry train_y_rr (same protocol as train labels)
  226|     if (
  227|         unit.get("split") == "train"
  228|         and unit.get("train_y_rr") is not None
  229|         and unit.get("train_sl_atr_mult") == SL_ATR_MULT
  230|         and unit.get("train_tp_atr_mult") == TP_ATR_MULT
  231|     ):
  232|         return {
  233|             "net_rr": float(unit["train_y_rr"]),
  234|             "gross_rr": float(unit.get("train_rr_gross") or 0.0),
  235|             "exit_reason": str(unit.get("train_exit_reason") or ""),
  236|             "source": "train_label_payload",
  237|             "entry": float(unit.get("train_entry") or 0.0),
  238|             "atr_abs": float(unit.get("train_atr_abs") or 0.0),
  239|             "entry_index": int(unit.get("bar_index") or -1),
  240|         }
  241| 
  242|     idx, entry, atr = resolve_entry_geometry(unit, bars)
  243|     direction = unit["direction"]
  244|     ts = bars[idx].timestamp
  245|     if not isinstance(ts, datetime):
  246|         ts = pd.Timestamp(ts).to_pydatetime()
  247| 
  248|     sig = Signal(
  249|         instrument=INSTRUMENT,
  250|         timestamp=ts,
  251|         entry_index=idx,
  252|         direction=direction,
  253|         entry=entry,
  254|         sl_atr_mult=SL_ATR_MULT,
  255|         tp_atr_mult=TP_ATR_MULT,
  256|         atr=atr,
  257|         meta={"phase": PHASE, "unit_ts": unit.get("timestamp")},
  258|     )
  259|     future = bars[idx + 1 :]
  260|     outcome = forward_walk(
  261|         sig, future, max_forward=MAX_FORWARD, exit_model=EXIT_MODEL
  262|     )
  263|     gross = float(outcome.rr_achieved)
  264|     risk = SL_ATR_MULT * atr
  265|     net = float(cost.net_rr(gross, entry, risk))
  266|     return {
  267|         "net_rr": net,
  268|         "gross_rr": gross,
  269|         "exit_reason": str(outcome.outcome),
  270|         "source": "forward_walk",
  271|         "entry": entry,
  272|         "atr_abs": atr,
  273|         "entry_index": idx,
  274|     }

### scripts.research.xauusd_gaussian_econ_ledger:resolve_entry_geometry  (scripts/research/xauusd_gaussian_econ_ledger.py:189-217)
  189| def resolve_entry_geometry(unit: dict, bars: list[Bar]) -> tuple[int, float, float]:
  190|     """Return (entry_index, entry_price, atr_abs)."""
  191|     # Prefer train payload when present (LABEL_ACCEPTED)
  192|     if unit.get("train_entry") is not None and unit.get("train_atr_abs") is not None:
  193|         idx = int(unit.get("bar_index") or 0)
  194|         if 0 <= idx < len(bars):
  195|             return idx, float(unit["train_entry"]), float(unit["train_atr_abs"])
  196|         # fall through if index bad
  197| 
  198|     # Resolve by timestamp
  199|     ts = pd.Timestamp(unit["timestamp"])
  200|     idx = int(unit.get("bar_index") or -1)
  201|     if idx < 0 or idx >= len(bars):
  202|         # linear search by timestamp (units are sparse; OK)
  203|         for i, b in enumerate(bars):
  204|             if pd.Timestamp(b.timestamp) == ts:
  205|                 idx = i
  206|                 break
  207|     if idx < 0 or idx >= len(bars) - 1:
  208|         raise ValueError(f"cannot resolve bar for unit ts={unit.get('timestamp')}")
  209| 
  210|     entry = float(bars[idx].close)
  211|     # ATR: prefer train_atr_abs; else bar range proxy
  212|     atr = unit.get("train_atr_abs")
  213|     if atr is None or float(atr) <= 0:
  214|         atr = max(bars[idx].high - bars[idx].low, 1e-8)
  215|     else:
  216|         atr = float(atr)
  217|     return idx, entry, atr
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.xauusd_gaussian_econ_ledger:evaluate_arms  scripts/research/xauusd_gaussian_econ_ledger.py:311  `def evaluate_arms(`  - Per-arm metrics overall + train + oos.
- scripts.research.xauusd_gaussian_econ_ledger:apply_kill_criteria  scripts/research/xauusd_gaussian_econ_ledger.py:360  `def apply_kill_criteria(arm_report: dict) -> dict:`  - Pre-registered kill: OOS top_decile E ≤ all_units AND ≤ random → NO_SKILL.
- research.provenance:utc_stamp_compact  src/research/provenance.py:180  `def utc_stamp_compact() -> str:`  - UTC wall clock as ``YYYYMMDDTHHMMSSZ`` (run-directory / run-id stamp).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): _seed_u32

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], ?.sha256[2], research.contracts.Signal, research.costs.CostModel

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


============================== PACKET D-0603 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0603 (tier D) - root scripts.research.xauusd_gaussian_econ_units:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_model_rel -> parse_journal_units -> build_feature_lookup -> score_units -> _split_score_stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_gaussian_econ_units:main  (scripts/research/xauusd_gaussian_econ_units.py:332-512)
  332| def main(argv: Optional[list[str]] = None) -> int:
  333|     ap = argparse.ArgumentParser(description="E0: XAUUSD Gaussian scored econ units")
  334|     ap.add_argument("--journal", default=DEFAULT_JOURNAL)
  335|     ap.add_argument("--model-version", default=DEFAULT_MODEL_VERSION)
  336|     ap.add_argument(
  337|         "--corpus",
  338|         default="data/mt5/XAUUSD_M15.csv",
  339|         help="OHLCV path (guarded to Phase-1 frozen candidate for XAUUSD)",
  340|     )
  341|     ap.add_argument(
  342|         "--registry",
  343|         default="models/gaussian_registry.json",
  344|     )
  345|     ap.add_argument(
  346|         "--out-dir",
  347|         default="results/gaussian_xauusd_econ",
  348|     )
  349|     ap.add_argument(
  350|         "--expected-holdout-count",
  351|         type=int,
  352|         default=267,
  353|         help="Journal HOLDOUT count pin (design E0 parity). 0 disables check.",
  354|     )
  355|     ap.add_argument(
  356|         "--expected-label-accepted-count",
  357|         type=int,
  358|         default=2980,
  359|         help="Journal LABEL_ACCEPTED count pin. 0 disables check.",
  360|     )
  361|     args = ap.parse_args(argv)
  362| 
  363|     journal_path = ROOT / args.journal
  364|     if not journal_path.exists():
  365|         print(f"ERROR: journal not found: {journal_path}", file=sys.stderr)
  366|         return 2
  367| 
  368|     reg_path = ROOT / args.registry
  369|     model_rel, reg_entry = resolve_model_rel(args.model_version, reg_path)
  370|     model_abs = ROOT / "models" / model_rel
  371|     if not model_abs.exists():
  372|         print(f"ERROR: model not found: {model_abs}", file=sys.stderr)
  373|         return 2
  374| 
  375|     print(f"[E0] journal={journal_path}")
  376|     print(f"[E0] model_version={args.model_version} rel={model_rel}")
  377|     print(f"[E0] authority={AUTHORITY}")
  378| 
  379|     units, parse_stats = parse_journal_units(journal_path)
  380|     print(
  381|         f"[E0] parsed units={parse_stats['n_units_parsed']} "
  382|         f"train={parse_stats['n_train_parsed']} oos={parse_stats['n_oos_parsed']}"
  383|     )
  384| 
  385|     # Parity pins vs known journal
  386|     if args.expected_holdout_count > 0:
  387|         n_h = parse_stats["kind_counts_extracted"].get("HOLDOUT", 0)
  388|         if n_h != args.expected_holdout_count:
  389|             print(
  390|                 f"ERROR: HOLDOUT count {n_h} != expected {args.expected_holdout_count}",
  391|                 file=sys.stderr,
  392|             )
  393|             return 3
  394|     if args.expected_label_accepted_count > 0:
  395|         n_a = parse_stats["kind_counts_extracted"].get("LABEL_ACCEPTED", 0)
  396|         if n_a != args.expected_label_accepted_count:
  397|             print(
  398|                 f"ERROR: LABEL_ACCEPTED count {n_a} != expected "
  399|                 f"{args.expected_label_accepted_count}",
  400|                 file=sys.stderr,
  401|             )
  402|             return 3
  403| 
  404|     print("[E0] building features on corpus (warmup)...")
  405|     enr, ts_to_i, feat_meta = build_feature_lookup(ROOT / args.corpus)
  406|     feature_order = list(feat_meta["canonical_feature_order"])
  407|     if feat_meta["canonical_dim"] != 39:
  408|         print(
  409|             f"ERROR: expected canonical dim 39, got {feat_meta['canonical_dim']}",
  410|             file=sys.stderr,
  411|         )
  412|         return 4
  413| 
  414|     print("[E0] scoring units with name-anchored Gaussian...")
  415|     scored, runtime = score_units(units, enr, ts_to_i, model_rel, feature_order)
  416|     print(
  417|         f"[E0] scored={runtime['n_scored']} "
  418|         f"train={runtime['n_train_scored']} oos={runtime['n_oos_scored']} "
  419|         f"fails={runtime['fail_counts']}"
  420|     )
  421|     if runtime["model_n_features"] != 39:
  422|         print(
  423|             f"ERROR: model n_features {runtime['model_n_features']} != 39",
  424|             file=sys.stderr,
  425|         )
  426|         return 4
  427| 
  428|     if runtime["n_scored"] == 0:
  429|         print("ERROR: zero units scored", file=sys.stderr)
  430|         return 5
  431| 
  432|     # Sort for determinism
  433|     scored.sort(key=lambda u: (u["timestamp"], u["direction"], u["journal_line"]))
  434| 
  435|     ts = _utc()
  436|     out_dir = ROOT / args.out_dir
  437|     out_dir.mkdir(parents=True, exist_ok=True)
  438|     units_path = out_dir / f"units_{ts}.jsonl"
  439|     latest_units = out_dir / "units_LATEST.jsonl"
  440|     with units_path.open("w", encoding="utf-8") as f:
  441|         for u in scored:
  442|             f.write(json.dumps(u, default=str) + "\n")
  443|     latest_units.write_text(units_path.read_text(encoding="utf-8"), encoding="utf-8")
  444| 
  445|     # registry active check (informational)
  446|     reg = json.loads(reg_path.read_text(encoding="utf-8"))
  447|     active_xau = (reg.get("__active__") or {}).get("XAUUSD")
  448|     entry_active = bool(reg_entry.get("active")) if isinstance(reg_entry, dict) else False
  449| 
  450|     manifest = {
  451|         "phase": PHASE,
  452|         "run_id": f"xauusd_gaussian_econ_units_{ts}",
  453|         "timestamp_utc": ts,
  454|         "authority": AUTHORITY,
  455|         "instrument": INSTRUMENT,
  456|         "design_doc": (
  457|             "docs/implementation_plan/xauusd-gaussian-toward-economics-2026-07-23.md"
  458|         ),
  459|         "inputs": {
  460|             "journal": parse_stats,
  461|             "model_version": args.model_version,
  462|             "model_rel": model_rel,
  463|             "model_sha256": _sha256_file(model_abs),
  464|             "model_registry_active_XAUUSD": active_xau,
  465|             "model_entry_active": entry_active,
  466|             "registry_promoted_matches_version": active_xau == args.model_version,
  467|             "corpus": feat_meta,
  468|         },
  469|         "runtime": runtime,
  470|         "outputs": {
  471|             "units_jsonl": str(units_path).replace("\\", "/"),
  472|             "units_latest": str(latest_units).replace("\\", "/"),
  473|             "units_sha256": _sha256_file(units_path),
  474|             "n_units": len(scored),
  475|         },
  476|         "parity_pins": {
  477|             "expected_holdout_count": args.expected_holdout_count,
  478|             "expected_label_accepted_count": args.expected_label_accepted_count,
  479|             "holdout_count_ok": (
  480|                 args.expected_holdout_count == 0
  481|                 or parse_stats["kind_counts_extracted"].get("HOLDOUT")
  482|                 == args.expected_holdout_count
  483|             ),
  484|             "label_accepted_count_ok": (
  485|                 args.expected_label_accepted_count == 0
  486|                 or parse_stats["kind_counts_extracted"].get("LABEL_ACCEPTED")
  487|                 == args.expected_label_accepted_count
  488|             ),
  489|             "feature_dim_is_39": feat_meta["canonical_dim"] == 39,
  490|             "model_n_features_is_39": runtime["model_n_features"] == 39,
  491|         },
  492|         "not_in_scope": [
  493|             "forward_walk economics / NET R arms (E1)",
  494|             "M4 QualificationGate (E2)",
  495|             "removed_selector config change (E3)",
  496|             "ΔG001 / economic authority",
  497|         ],
  498|         "next_phase": "E1 — economic ledger on these units (pre-registered arms)",
  499|     }
  500| 
  501|     man_path = out_dir / f"e0_manifest_{ts}.json"
  502|     latest_man = out_dir / "e0_manifest_LATEST.json"
  503|     for p in (man_path, latest_man):
  504|         p.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  505| 
  506|     print("--- E0 DONE ---")
  507|     print(f"units:    {units_path}")
  508|     print(f"manifest: {man_path}")
  509|     print(f"n_train={runtime['n_train_scored']} n_oos={runtime['n_oos_scored']}")
  510|     print(f"score_stats_all={runtime['score_stats_all']}")
  511|     print(f"promoted_pointer_match={manifest['inputs']['registry_promoted_matches_version']}")
  512|     return 0

### scripts.research.xauusd_gaussian_econ_units:resolve_model_rel  (scripts/research/xauusd_gaussian_econ_units.py:67-83)
   67| def resolve_model_rel(version: str, registry_path: Path) -> tuple[str, dict]:
   68|     """Return (path relative to models/, registry entry)."""
   69|     reg = json.loads(registry_path.read_text(encoding="utf-8"))
   70|     entry = reg.get(version)
   71|     if not isinstance(entry, dict):
   72|         # allow path-like version
   73|         candidate = Path(version)
   74|         if candidate.suffix == ".json":
   75|             rel = str(candidate).replace("\\", "/")
   76|             if rel.startswith("models/"):
   77|                 rel = rel[len("models/") :]
   78|             return rel, {"version": version, "model_file": f"models/{rel}"}
   79|         raise KeyError(f"Gaussian version not in registry: {version}")
   80|     mf = str(entry.get("model_file") or "").replace("\\", "/")
   81|     if mf.startswith("models/"):
   82|         mf = mf[len("models/") :]
   83|     return mf, entry

### scripts.research.xauusd_gaussian_econ_units:parse_journal_units  (scripts/research/xauusd_gaussian_econ_units.py:86-165)
   86| def parse_journal_units(
   87|     journal_path: Path,
   88| ) -> tuple[list[dict], dict]:
   89|     """Extract train (LABEL_ACCEPTED) + oos (HOLDOUT) units from bar_semantic.v1.
   90| 
   91|     Returns (units, stats). Does not score.
   92|     """
   93|     units: list[dict] = []
   94|     kind_counts: Counter = Counter()
   95|     holdout_start: Optional[str] = None
   96|     schema_versions: Counter = Counter()
   97| 
   98|     with journal_path.open(encoding="utf-8") as f:
   99|         for line_no, line in enumerate(f, 1):
  100|             line = line.strip()
  101|             if not line:
  102|                 continue
  103|             try:
  104|                 o = json.loads(line)
  105|             except json.JSONDecodeError:
  106|                 continue
  107|             schema_versions[str(o.get("schema_version") or "?")] += 1
  108|             kind = o.get("kind")
  109|             if kind not in ("LABEL_ACCEPTED", "HOLDOUT"):
  110|                 continue
  111|             kind_counts[kind] += 1
  112| 
  113|             ts = o.get("timestamp")
  114|             direction = o.get("direction")
  115|             if direction not in ("long", "short"):
  116|                 # HOLDOUT/SWEEP should carry direction; skip if not
  117|                 continue
  118|             if not ts:
  119|                 continue
  120| 
  121|             payload = o.get("payload") or {}
  122|             if kind == "HOLDOUT" and payload.get("holdout_start") and holdout_start is None:
  123|                 holdout_start = str(payload["holdout_start"])
  124| 
  125|             split = "train" if kind == "LABEL_ACCEPTED" else "oos"
  126|             units.append(
  127|                 {
  128|                     "journal_line": line_no,
  129|                     "journal_kind": kind,
  130|                     "reason_code_origin": o.get("reason_code"),
  131|                     "narrative_seed": o.get("narrative"),
  132|                     "bar_index_journal": o.get("bar_index"),
  133|                     "timestamp": str(ts),
  134|                     "direction": direction,
  135|                     "crt_state": o.get("crt_state"),
  136|                     "split": split,
  137|                     # train-label payload (research only; not E1 economics yet)
  138|                     "train_y_rr": payload.get("y_rr") if kind == "LABEL_ACCEPTED" else None,
  139|                     "train_rr_gross": payload.get("rr_gross") if kind == "LABEL_ACCEPTED" else None,
  140|                     "train_exit_reason": payload.get("exit_reason")
  141|                     if kind == "LABEL_ACCEPTED"
  142|                     else None,
  143|                     "train_entry": payload.get("entry") if kind == "LABEL_ACCEPTED" else None,
  144|                     "train_atr_abs": payload.get("atr_abs") if kind == "LABEL_ACCEPTED" else None,
  145|                     "train_sl_atr_mult": payload.get("sl_atr_mult")
  146|                     if kind == "LABEL_ACCEPTED"
  147|                     else None,
  148|                     "train_tp_atr_mult": payload.get("tp_atr_mult")
  149|                     if kind == "LABEL_ACCEPTED"
  150|                     else None,
  151|                     "holdout_start": payload.get("holdout_start"),
  152|                 }
  153|             )
  154| 
  155|     stats = {
  156|         "journal_path": str(journal_path).replace("\\", "/"),
  157|         "journal_sha256": _sha256_file(journal_path),
  158|         "kind_counts_extracted": dict(kind_counts),
  159|         "n_units_parsed": len(units),
  160|         "n_train_parsed": sum(1 for u in units if u["split"] == "train"),
  161|         "n_oos_parsed": sum(1 for u in units if u["split"] == "oos"),
  162|         "holdout_start": holdout_start,
  163|         "schema_versions": dict(schema_versions),
  164|     }
  165|     return units, stats

### scripts.research.xauusd_gaussian_econ_units:build_feature_lookup  (scripts/research/xauusd_gaussian_econ_units.py:168-208)
  168| def build_feature_lookup(
  169|     corpus_path: Path,
  170| ) -> tuple[pd.DataFrame, dict, dict]:
  171|     """FeaturePipeline on corpus → timestamp→row index + meta."""
  172|     from data_ingestion.xauusd_phase1_candidate import (
  173|         PHASE1_SHA256,
  174|         PHASE1_STATUS,
  175|         guard_xauusd_csv_path,
  176|     )
  177|     from features.feature_pipeline import FeaturePipeline
  178|     from features.feature_schema import (
  179|         CANONICAL_FEATURE_DIM,
  180|         CANONICAL_FEATURE_ORDER,
  181|         FEATURE_ORDER_HASH,
  182|         SCHEMA_HASH,
  183|     )
  184| 
  185|     guarded = Path(guard_xauusd_csv_path(str(corpus_path), INSTRUMENT))
  186|     df = pd.read_csv(guarded)
  187|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  188|     pipe = FeaturePipeline(df)
  189|     enriched, vectors = pipe.run()
  190|     enr = enriched.copy()
  191|     enr["timestamp"] = pd.to_datetime(enr["timestamp"])
  192|     # exact timestamp map
  193|     ts_to_i = {pd.Timestamp(t): int(i) for i, t in enumerate(enr["timestamp"])}
  194|     # also raw bar index map for LABEL_ACCEPTED bar_index when reliable (>0)
  195|     meta = {
  196|         "corpus_path": str(guarded).replace("\\", "/"),
  197|         "corpus_sha256": _sha256_file(guarded),
  198|         "phase1_pin": PHASE1_SHA256,
  199|         "phase1_status": PHASE1_STATUS,
  200|         "n_raw": int(len(df)),
  201|         "n_enriched": int(len(enr)),
  202|         "vector_shape": list(vectors.shape),
  203|         "canonical_dim": CANONICAL_FEATURE_DIM,
  204|         "feature_order_hash": FEATURE_ORDER_HASH,
  205|         "schema_hash": SCHEMA_HASH,
  206|         "canonical_feature_order": list(CANONICAL_FEATURE_ORDER),
  207|     }
  208|     return enr, ts_to_i, meta

### scripts.research.xauusd_gaussian_econ_units:score_units  (scripts/research/xauusd_gaussian_econ_units.py:211-312)
  211| def score_units(
  212|     units: list[dict],
  213|     enr: pd.DataFrame,
  214|     ts_to_i: dict,
  215|     model_rel: str,
  216|     feature_order: list[str],
  217| ) -> tuple[list[dict], dict]:
  218|     """Attach NB score / expected_rr / confidence; resolve bar_index from ts."""
  219|     from features.gaussian_schema_contract import extract_model_feature_vector
  220|     from training.trainer import load_gaussian_model
  221| 
  222|     model, scaler, meta = load_gaussian_model(model_rel)
  223|     resolved = list(meta.get("feature_schema_resolved") or feature_order)
  224|     n_features = int(model.n_features)
  225| 
  226|     scored: list[dict] = []
  227|     fails: Counter = Counter()
  228|     scores: list[float] = []
  229| 
  230|     for u in units:
  231|         ts = pd.Timestamp(u["timestamp"])
  232|         enr_i = ts_to_i.get(ts)
  233|         if enr_i is None:
  234|             # nearest string match
  235|             enr_i = ts_to_i.get(pd.Timestamp(str(ts)))
  236|         if enr_i is None:
  237|             fails["ts_not_in_features"] += 1
  238|             continue
  239| 
  240|         row = enr.iloc[enr_i]
  241|         try:
  242|             feat = {k: float(row[k]) for k in feature_order if k in row.index}
  243|             vec = extract_model_feature_vector(feat, resolved)
  244|         except Exception as e:
  245|             fails[f"extract:{type(e).__name__}"] += 1
  246|             continue
  247| 
  248|         if len(vec) != n_features:
  249|             fails["dim_mismatch"] += 1
  250|             continue
  251| 
  252|         try:
  253|             scaled = scaler.transform_one(vec)
  254|             expected_rr, confidence, _probs = model.predict_expected_rr(scaled)
  255|             sc = 1.0 / (1.0 + math.exp(-float(expected_rr)))
  256|             sc = max(0.0, min(1.0, sc))
  257|         except Exception as e:
  258|             fails[f"predict:{type(e).__name__}"] += 1
  259|             continue
  260| 
  261|         # Prefer journal bar_index when it looks real; else use enriched alignment
  262|         bidx = u.get("bar_index_journal")
  263|         try:
  264|             bidx_i = int(bidx) if bidx is not None else -1
  265|         except (TypeError, ValueError):
  266|             bidx_i = -1
  267|         if bidx_i <= 0:
  268|             # resolve from raw-ish index via timestamp order in enriched
  269|             bidx_i = int(enr_i)
  270| 
  271|         out = {
  272|             **u,
  273|             "bar_index": bidx_i,
  274|             "feature_row_index": int(enr_i),
  275|             "score": round(float(sc), 6),
  276|             "expected_rr": round(float(expected_rr), 6),
  277|             "confidence": round(float(confidence), 6),
  278|             "model_n_features": n_features,
  279|             "schema_alignment": meta.get("schema_alignment"),
  280|             "phase": PHASE,
  281|             "authority": AUTHORITY,
  282|         }
  283|         scored.append(out)
  284|         scores.append(float(sc))
  285| 
  286|     score_stats = {}
  287|     if scores:
  288|         a = np.asarray(scores, dtype=float)
  289|         score_stats = {
  290|             "n": int(a.size),
  291|             "mean": float(a.mean()),
  292|             "std": float(a.std()),
  293|             "min": float(a.min()),
  294|             "max": float(a.max()),
  295|             "p10": float(np.percentile(a, 10)),
  296|             "p50": float(np.percentile(a, 50)),
  297|             "p90": float(np.percentile(a, 90)),
  298|         }
  299| 
  300|     runtime = {
  301|         "n_scored": len(scored),
  302|         "n_train_scored": sum(1 for u in scored if u["split"] == "train"),
  303|         "n_oos_scored": sum(1 for u in scored if u["split"] == "oos"),
  304|         "fail_counts": dict(fails),
  305|         "model_n_features": n_features,
  306|         "schema_alignment": meta.get("schema_alignment"),
  307|         "feature_schema_resolved_dim": len(resolved),
  308|         "score_stats_all": score_stats,
  309|         "score_stats_train": _split_score_stats(scored, "train"),
  310|         "score_stats_oos": _split_score_stats(scored, "oos"),
  311|     }
  312|     return scored, runtime

### scripts.research.xauusd_gaussian_econ_units:_split_score_stats  (scripts/research/xauusd_gaussian_econ_units.py:315-329)
  315| def _split_score_stats(scored: list[dict], split: str) -> dict:
  316|     xs = [float(u["score"]) for u in scored if u.get("split") == split]
  317|     if not xs:
  318|         return {"n": 0}
  319|     a = np.asarray(xs, dtype=float)
  320|     return {
  321|         "n": int(a.size),
  322|         "mean": float(a.mean()),
  323|         "std": float(a.std()),
  324|         "min": float(a.min()),
  325|         "max": float(a.max()),
  326|         "p10": float(np.percentile(a, 10)),
  327|         "p50": float(np.percentile(a, 50)),
  328|         "p90": float(np.percentile(a, 90)),
  329|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:utc_stamp_compact  src/research/provenance.py:180  `def utc_stamp_compact() -> str:`  - UTC wall clock as ``YYYYMMDDTHHMMSSZ`` (run-directory / run-id stamp).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- features.gaussian_schema_contract:extract_model_feature_vector  src/features/gaussian_schema_contract.py:122  `def extract_model_feature_vector(`  - Build the model input vector in **trained name order** from a feature dict.
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).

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


============================== PACKET D-0604 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0604 (tier D) - root scripts.research.xauusd_gaussian_m4_qualify:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _qual_config -> _load_jsonl -> _unit_key -> build_outcomes_for_arm -> _edge_report_to_dict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_gaussian_m4_qualify:main  (scripts/research/xauusd_gaussian_m4_qualify.py:195-420)
  195| def main(argv: Optional[list[str]] = None) -> int:
  196|     ap = argparse.ArgumentParser(description="E2: M4 qualify XAUUSD Gaussian arms")
  197|     ap.add_argument("--ledger", default=DEFAULT_LEDGER)
  198|     ap.add_argument("--units", default=DEFAULT_UNITS)
  199|     ap.add_argument("--qual-config", default=DEFAULT_QUAL)
  200|     ap.add_argument("--out-dir", default="results/gaussian_xauusd_econ")
  201|     ap.add_argument(
  202|         "--n-permutations",
  203|         type=int,
  204|         default=0,
  205|         help="Override qual n_permutations (0 = use config; use 200 for smoke)",
  206|     )
  207|     args = ap.parse_args(argv)
  208| 
  209|     ledger_path = ROOT / args.ledger
  210|     units_path = ROOT / args.units
  211|     if not ledger_path.exists():
  212|         print(f"ERROR: ledger missing: {ledger_path}", file=sys.stderr)
  213|         return 2
  214|     if not units_path.exists():
  215|         print(f"ERROR: units missing: {units_path}", file=sys.stderr)
  216|         return 2
  217| 
  218|     from research.costs import CostModel
  219|     from research.measurement.metrics import EdgeAggregator
  220|     from research.qualification import (
  221|         BH_METHOD_VERSION,
  222|         PERMUTATION_METHOD_VERSION,
  223|         QUALIFICATION_VERSION,
  224|         benjamini_hochberg,
  225|         evaluate_pre_bh,
  226|         finalize,
  227|     )
  228| 
  229|     base_qcfg, cost_bps = _qual_config(ROOT / args.qual_config)
  230|     if args.n_permutations > 0:
  231|         base_qcfg = dataclasses.replace(
  232|             base_qcfg, n_permutations=int(args.n_permutations)
  233|         )
  234|     cost = CostModel(round_trip_bps=cost_bps)
  235|     agg = EdgeAggregator()
  236| 
  237|     ledger = _load_jsonl(ledger_path)
  238|     units = _load_jsonl(units_path)
  239|     units_by_key = {_unit_key(u): u for u in units}
  240| 
  241|     print(f"[E2] protocol={PROTOCOL_ID}")
  242|     print(f"[E2] ledger={ledger_path} n={len(ledger)}")
  243|     print(
  244|         f"[E2] qual min_samples={base_qcfg.min_samples} E_min={base_qcfg.expectancy_min} "
  245|         f"PF_min={base_qcfg.pf_min} n_perm={base_qcfg.n_permutations}"
  246|     )
  247|     print(f"[E2] authority={AUTHORITY}")
  248| 
  249|     # Build control first
  250|     ctrl_outs = build_outcomes_for_arm(ledger, units_by_key, CONTROL_ARM)
  251|     ctrl_outs = sorted(ctrl_outs, key=lambda o: (o.signal.timestamp, o.signal.direction))
  252|     n_ctrl_oos = sum(
  253|         1
  254|         for r in ledger
  255|         if r.get("split") == "oos"
  256|         and (
  257|             CONTROL_ARM in (r.get("arms") or [])
  258|             or "random_match_n_oos" in (r.get("arms") or [])
  259|         )
  260|     )
  261|     # unique oos count for control
  262|     ctrl_oos_keys = {
  263|         (r["timestamp"], r["direction"])
  264|         for r in ledger
  265|         if r.get("split") == "oos"
  266|         and (
  267|             CONTROL_ARM in (r.get("arms") or [])
  268|             or "random_match_n_oos" in (r.get("arms") or [])
  269|         )
  270|     }
  271|     n_ctrl = len(ctrl_outs)
  272|     oos_frac_ctrl = (len(ctrl_oos_keys) / n_ctrl) if n_ctrl else base_qcfg.oos_split
  273|     qcfg_ctrl = dataclasses.replace(base_qcfg, oos_split=oos_frac_ctrl)
  274|     ctrl_report = agg.aggregate(CONTROL_ARM, [INSTRUMENT], ctrl_outs, cost_model=cost)
  275|     from research.qualification import _net_rrs
  276| 
  277|     ctrl_rrs = _net_rrs(ctrl_outs, cost)
  278|     ctrl_exp = ctrl_report.expectancy_rr
  279|     print(
  280|         f"[E2] control={CONTROL_ARM} n={ctrl_report.n} E[R]={ctrl_exp} "
  281|         f"PF={ctrl_report.profit_factor} oos_frac={oos_frac_ctrl:.4f}"
  282|     )
  283| 
  284|     pre_states = {}
  285|     for hyp in HYPOTHESES:
  286|         outs = build_outcomes_for_arm(ledger, units_by_key, hyp)
  287|         outs = sorted(outs, key=lambda o: (o.signal.timestamp, o.signal.direction))
  288|         if not outs:
  289|             print(f"[E2] {hyp}: n=0 — skip")
  290|             continue
  291|         n_oos = sum(
  292|             1
  293|             for r in ledger
  294|             if hyp in (r.get("arms") or []) and r.get("split") == "oos"
  295|         )
  296|         oos_frac = n_oos / len(outs) if outs else base_qcfg.oos_split
  297|         # clamp to (0,1)
  298|         oos_frac = min(max(oos_frac, 1e-6), 1.0 - 1e-6)
  299|         qcfg = dataclasses.replace(base_qcfg, oos_split=oos_frac)
  300|         report = agg.aggregate(hyp, [INSTRUMENT], outs, cost_model=cost)
  301|         per_inst = {INSTRUMENT: outs}
  302|         state = evaluate_pre_bh(
  303|             report,
  304|             per_inst,
  305|             CONTROL_ARM,
  306|             ctrl_rrs,
  307|             ctrl_exp,
  308|             qcfg,
  309|             cost,
  310|         )
  311|         pre_states[hyp] = (state, qcfg, oos_frac, n_oos)
  312|         print(
  313|             f"[E2] {hyp}: n={report.n} E={report.expectancy_rr} PF={report.profit_factor} "
  314|             f"oos_frac={oos_frac:.3f} n_oos≈{n_oos} passed_1_6={state.passed_1_to_6} "
  315|             f"reasons={state.reject_reasons[:1]}"
  316|         )
  317| 
  318|     # Gate 7 BH across hypotheses that produced a p-value and passed 1-6 or all with p
  319|     pvalues = {
  320|         name: st.p_value
  321|         for name, (st, _q, _f, _n) in pre_states.items()
  322|         if not st.insufficient
  323|     }
  324|     survivors = benjamini_hochberg(pvalues, base_qcfg.significance_alpha)
  325| 
  326|     results = {}
  327|     for name, (st, qcfg, oos_frac, n_oos) in pre_states.items():
  328|         final = finalize(st, survivors, qcfg)
  329|         results[name] = {
  330|             "verdict": final.verdict,
  331|             "reject_reasons": list(final.reject_reasons),
  332|             "report": _edge_report_to_dict(final),
  333|             "oos_split_used": oos_frac,
  334|             "n_oos_members": n_oos,
  335|             "passed_gates_1_to_6": st.passed_1_to_6,
  336|             "p_value": st.p_value,
  337|             "bh_survivor": name in survivors,
  338|         }
  339| 
  340|     # Cohort summary
  341|     from collections import Counter
  342| 
  343|     verdicts = Counter(r["verdict"] for r in results.values())
  344|     any_promote = any(r["verdict"] == "PROMOTE" for r in results.values())
  345| 
  346|     ts = _utc()
  347|     out_dir = ROOT / args.out_dir
  348|     out_dir.mkdir(parents=True, exist_ok=True)
  349| 
  350|     manifest = {
  351|         "phase": PHASE,
  352|         "protocol_id": PROTOCOL_ID,
  353|         "run_id": f"xauusd_gaussian_m4_{ts}",
  354|         "timestamp_utc": ts,
  355|         "authority": AUTHORITY,
  356|         "design_doc": (
  357|             "docs/implementation_plan/xauusd-gaussian-toward-economics-2026-07-23.md"
  358|         ),
  359|         "qualification_versions": {
  360|             "QUALIFICATION_VERSION": QUALIFICATION_VERSION,
  361|             "PERMUTATION_METHOD_VERSION": PERMUTATION_METHOD_VERSION,
  362|             "BH_METHOD_VERSION": BH_METHOD_VERSION,
  363|         },
  364|         "qual_config": {
  365|             "min_samples": base_qcfg.min_samples,
  366|             "expectancy_min": base_qcfg.expectancy_min,
  367|             "pf_min": base_qcfg.pf_min,
  368|             "oos_retention_min": base_qcfg.oos_retention_min,
  369|             "n_permutations": base_qcfg.n_permutations,
  370|             "significance_alpha": base_qcfg.significance_alpha,
  371|             "oos_split_policy": "per_arm_n_oos/n_arm chronological suffix (E0 holdout)",
  372|             "source_file": args.qual_config,
  373|             "cost_bps": cost_bps,
  374|         },
  375|         "control": {
  376|             "arm": CONTROL_ARM,
  377|             "n": ctrl_report.n,
  378|             "expectancy_rr": ctrl_report.expectancy_rr,
  379|             "profit_factor": (
  380|                 None
  381|                 if ctrl_report.profit_factor == float("inf")
  382|                 else ctrl_report.profit_factor
  383|             ),
  384|             "win_rate": ctrl_report.win_rate,
  385|         },
  386|         "hypotheses": list(HYPOTHESES),
  387|         "results": results,
  388|         "cohort": {
  389|             "verdict_counts": dict(verdicts),
  390|             "any_promote": any_promote,
  391|             "bh_survivors": sorted(survivors),
  392|             "economic_authority_granted": False,
  393|             "note": (
  394|                 "Even PROMOTE here is research M4 only — production authority "
  395|                 "requires separate E3 + human gate + measured ΔG001 on live path."
  396|             ),
  397|         },
  398|         "inputs": {
  399|             "ledger_path": str(ledger_path).replace("\\", "/"),
  400|             "ledger_sha256": _sha256_file(ledger_path),
  401|             "units_path": str(units_path).replace("\\", "/"),
  402|             "units_sha256": _sha256_file(units_path),
  403|         },
  404|         "e1_kill_context": {
  405|             "note": "E1 found relative OOS rank skill with absolute E[R]<0 for all arms",
  406|             "expected_m4": "REJECT on gate2_expectancy for primary arms",
  407|         },
  408|     }
  409| 
  410|     man_path = out_dir / f"e2_m4_manifest_{ts}.json"
  411|     latest = out_dir / "e2_m4_manifest_LATEST.json"
  412|     for p in (man_path, latest):
  413|         p.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  414| 
  415|     print("--- E2 DONE ---")
  416|     print(f"any_PROMOTE={any_promote}  economic_authority=False")
  417|     for name, r in results.items():
  418|         print(f"  {name:18s} {r['verdict']:14s} {r['reject_reasons'][:1]}")
  419|     print(f"manifest: {man_path}")
  420|     return 0

### scripts.research.xauusd_gaussian_m4_qualify:_qual_config  (scripts/research/xauusd_gaussian_m4_qualify.py:82-96)
   82| def _qual_config(path: Path):
   83|     from research.qualification import QualConfig
   84| 
   85|     cfg = json.loads(path.read_text(encoding="utf-8"))
   86|     q = cfg.get("qualification") or {}
   87|     costs = cfg.get("costs") or {}
   88|     return QualConfig(
   89|         min_samples=int(q.get("min_samples", 30)),
   90|         expectancy_min=float(q.get("expectancy_min", 0.0)),
   91|         pf_min=float(q.get("pf_min", 1.0)),
   92|         oos_split=float(q.get("oos_split", 0.3)),  # overridden per arm
   93|         oos_retention_min=float(q.get("oos_retention_min", 0.5)),
   94|         n_permutations=int(q.get("n_permutations", 2000)),
   95|         significance_alpha=float(q.get("significance_alpha", 0.05)),
   96|     ), float(costs.get("round_trip_bps", 12.0))

### scripts.research.xauusd_gaussian_m4_qualify:_load_jsonl  (scripts/research/xauusd_gaussian_m4_qualify.py:71-79)
   71| def _load_jsonl(path: Path) -> list[dict]:
   72|     rows = []
   73|     with path.open(encoding="utf-8") as f:
   74|         for line in f:
   75|             line = line.strip()
   76|             if not line:
   77|                 continue
   78|             rows.append(json.loads(line))
   79|     return rows

### scripts.research.xauusd_gaussian_m4_qualify:build_outcomes_for_arm  (scripts/research/xauusd_gaussian_m4_qualify.py:103-182)
  103| def build_outcomes_for_arm(
  104|     ledger: list[dict],
  105|     units_by_key: dict,
  106|     arm: str,
  107| ) -> list:
  108|     """Chronological Outcomes for one arm. gross_rr in Outcome; cost applied by aggregator."""
  109|     from research.contracts import Outcome, Signal
  110| 
  111|     rows = [r for r in ledger if arm in (r.get("arms") or [])]
  112|     # random arm may only appear as random_match_n in membership
  113|     if arm == CONTROL_ARM:
  114|         rows = [
  115|             r
  116|             for r in ledger
  117|             if CONTROL_ARM in (r.get("arms") or [])
  118|             or "random_match_n_train" in (r.get("arms") or [])
  119|             or "random_match_n_oos" in (r.get("arms") or [])
  120|         ]
  121|         # de-dupe by ts+dir
  122|         seen = set()
  123|         deduped = []
  124|         for r in rows:
  125|             k = (r["timestamp"], r["direction"])
  126|             if k in seen:
  127|                 continue
  128|             seen.add(k)
  129|             deduped.append(r)
  130|         rows = deduped
  131| 
  132|     rows = sorted(rows, key=lambda r: (r["timestamp"], r["direction"]))
  133|     outs = []
  134|     for r in rows:
  135|         u = units_by_key.get(_unit_key(r), {})
  136|         entry = u.get("train_entry")
  137|         atr = u.get("train_atr_abs")
  138|         if entry is None or atr is None or float(atr) <= 0:
  139|             # reconstruct risk distance from gross/net if needed
  140|             entry = float(entry) if entry is not None else 1.0
  141|             atr = float(atr) if atr is not None and float(atr) > 0 else 1.0
  142|         else:
  143|             entry = float(entry)
  144|             atr = float(atr)
  145| 
  146|         ts = r["timestamp"]
  147|         try:
  148|             ts_dt = datetime.fromisoformat(str(ts).replace(" ", "T"))
  149|         except Exception:
  150|             ts_dt = datetime(1970, 1, 1)
  151| 
  152|         idx = int(r.get("bar_index") or u.get("bar_index") or 0)
  153|         sig = Signal(
  154|             instrument=INSTRUMENT,
  155|             timestamp=ts_dt,
  156|             entry_index=idx,
  157|             direction=str(r["direction"]),
  158|             entry=entry,
  159|             sl_atr_mult=float(u.get("train_sl_atr_mult") or 1.0),
  160|             tp_atr_mult=float(u.get("train_tp_atr_mult") or 1.0),
  161|             atr=atr,
  162|             meta={
  163|                 "score": r.get("score"),
  164|                 "split": r.get("split"),
  165|                 "arm": arm,
  166|             },
  167|         )
  168|         gross = float(r.get("gross_rr") or 0.0)
  169|         outs.append(
  170|             Outcome(
  171|                 signal=sig,
  172|                 outcome=str(r.get("exit_reason") or "UNKNOWN"),
  173|                 rr_achieved=gross,
  174|                 mfe=max(gross, 0.0) * atr,  # rough; research only
  175|                 mae=min(gross, 0.0) * atr,
  176|                 duration_candles=0,
  177|                 time_to_tp=None,
  178|                 time_to_failure=None,
  179|                 reached_1r=bool(gross >= 1.0),
  180|             )
  181|         )
  182|     return outs

### scripts.research.xauusd_gaussian_m4_qualify:_edge_report_to_dict  (scripts/research/xauusd_gaussian_m4_qualify.py:185-192)
  185| def _edge_report_to_dict(er) -> dict:
  186|     d = dataclasses.asdict(er)
  187|     # sanitize inf
  188|     pf = d.get("profit_factor")
  189|     if pf == float("inf"):
  190|         d["profit_factor"] = None
  191|         d["profit_factor_infinite"] = True
  192|     return d
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.provenance:utc_stamp_compact  src/research/provenance.py:180  `def utc_stamp_compact() -> str:`  - UTC wall clock as ``YYYYMMDDTHHMMSSZ`` (run-directory / run-id stamp).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
TRIVIAL (omitted, <= 4 lines): _unit_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], research.contracts.Outcome, research.contracts.Signal, research.costs.CostModel, research.measurement.metrics.EdgeAggregator, research.qualification.QualConfig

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


============================== PACKET D-0605 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0605 (tier D) - root scripts.research.xauusd_mt5_cost_calibration:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> parse_args
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_mt5_cost_calibration:main  (scripts/research/xauusd_mt5_cost_calibration.py:68-186)
   68| def main() -> int:
   69|     args = parse_args()
   70|     cfg = CostCalibrationConfig(
   71|         symbol=args.symbol,
   72|         tick_lookback_days=args.tick_days,
   73|         history_lookback_days=args.history_days,
   74|         tick_chunk_days=args.tick_chunk_days,
   75|         min_stop_fills_for_confidence=args.min_stop_fills,
   76|         out_dir=Path(args.out_dir),
   77|         server_utc_offset_hours=args.server_utc_offset_hours,
   78|     )
   79|     cfg.out_dir.mkdir(parents=True, exist_ok=True)
   80| 
   81|     now = dt.datetime.now(tz=dt.timezone.utc).replace(microsecond=0)
   82|     tick_from = now - dt.timedelta(days=cfg.tick_lookback_days)
   83|     history_from = now - dt.timedelta(days=cfg.history_lookback_days)
   84|     ts = now.strftime("%Y%m%dT%H%M%SZ")
   85| 
   86|     print(f"--- XAUUSD MT5 COST CALIBRATION (ZONE-X O-1) --- symbol={cfg.symbol}")
   87| 
   88|     with MT5Adapter(server_utc_offset_hours=cfg.server_utc_offset_hours) as mt5a:
   89|         reader = MT5CostReader(mt5a)
   90| 
   91|         if args.skip_ticks:
   92|             print("--skip-ticks: spread result will be INSUFFICIENT_DATA (stale, not re-measured)")
   93|             from research.mt5_cost_calibration import SpreadResult
   94|             spread = SpreadResult(
   95|                 status=Status.INSUFFICIENT_DATA, hourly=None, overall_median_usd=None,
   96|                 overall_p90_usd=None, n_ticks_total=0, window=(tick_from.isoformat(), now.isoformat()),
   97|                 note="--skip-ticks passed; spread not re-measured this run.",
   98|             )
   99|         else:
  100|             print(f"Pulling ticks: {tick_from.isoformat()} -> {now.isoformat()} "
  101|                   f"(chunk={cfg.tick_chunk_days}d) ...")
  102|             spread = extract_spread_by_hour(
  103|                 reader, cfg.symbol, tick_from, now, chunk_days=cfg.tick_chunk_days
  104|             )
  105|             print(f"  spread: status={spread.status.value} n_ticks={spread.n_ticks_total} "
  106|                   f"median={spread.overall_median_usd}")
  107| 
  108|         if args.skip_history:
  109|             print("--skip-history: commission/slippage results will be INSUFFICIENT_DATA")
  110|             from research.mt5_cost_calibration import CommissionResult, SlippageResult
  111|             commission = CommissionResult(
  112|                 status=Status.INSUFFICIENT_DATA, per_lot_per_side_usd={"n": 0}, per_oz_usd={"n": 0},
  113|                 n_positions=0, n_positions_with_commission=0, commission_form_observed=None,
  114|                 window=(history_from.isoformat(), now.isoformat()),
  115|                 note="--skip-history passed; commission not re-measured this run.",
  116|             )
  117|             slippage = SlippageResult(
  118|                 status=Status.INSUFFICIENT_DATA, by_order_type={}, stop_slippage_median_usd=None,
  119|                 stop_status=Status.INSUFFICIENT_DATA, window=(history_from.isoformat(), now.isoformat()),
  120|                 note="--skip-history passed; slippage not re-measured this run.",
  121|             )
  122|         else:
  123|             print(f"Scanning deals/orders: {history_from.isoformat()} -> {now.isoformat()} ...")
  124|             commission = extract_commission(mt5a, cfg.symbol, history_from, now)
  125|             print(f"  commission: status={commission.status.value} "
  126|                   f"n_positions={commission.n_positions} "
  127|                   f"with_commission={commission.n_positions_with_commission}")
  128|             slippage = extract_slippage(mt5a, cfg.symbol, history_from, now)
  129|             n_stop = slippage.by_order_type.get("STOP", {}).get("n", 0)
  130|             print(f"  slippage: status={slippage.status.value} stop_status={slippage.stop_status.value} "
  131|                   f"n_stop_fills={n_stop}")
  132|             if n_stop < cfg.min_stop_fills_for_confidence:
  133|                 print(f"  NOTE: n_stop_fills={n_stop} < --min-stop-fills={cfg.min_stop_fills_for_confidence} "
  134|                       "(reporting hint only -- value still used if MEASURED)")
  135| 
  136|         print("Reading swap / contract spec ...")
  137|         swap = extract_swap(reader, cfg.symbol, mt5a)
  138|         print(f"  swap: status={swap.status.value} mode={swap.swap_mode_name}")
  139| 
  140|     c_per_side = compute_c_per_side(spread, commission, slippage)
  141|     print(f"c_per_side: {c_per_side}")
  142| 
  143|     outputs = {}
  144|     p = write_spread_csv(spread, cfg.out_dir, ts)
  145|     if p:
  146|         outputs["spread_by_hour_csv"] = str(p).replace("\\", "/")
  147|     outputs["commission_json"] = str(write_commission_json(commission, cfg.out_dir, ts)).replace("\\", "/")
  148|     outputs["slippage_by_order_type_csv"] = str(write_slippage_csv(slippage, cfg.out_dir, ts)).replace("\\", "/")
  149|     outputs["swap_json"] = str(write_swap_json(swap, cfg.out_dir, ts)).replace("\\", "/")
  150| 
  151|     manifest = {
  152|         "title": "XAUUSD MT5 cost calibration -- ZONE-X O-1",
  153|         "generated_utc": now.isoformat(),
  154|         "authority": "RESEARCH_ONLY -- standalone diagnostic, no economic authority, no production touch",
  155|         "symbol": cfg.symbol,
  156|         "tick_window": [tick_from.isoformat(), now.isoformat()],
  157|         "history_window": [history_from.isoformat(), now.isoformat()],
  158|         "statuses": {
  159|             "spread": spread.status.value,
  160|             "commission": commission.status.value,
  161|             "slippage_overall": slippage.status.value,
  162|             "slippage_stop": slippage.stop_status.value,
  163|             "swap": swap.status.value,
  164|         },
  165|         "c_per_side": c_per_side,
  166|         "zone_x_citation": "ZONE-X-SPEC-v0.8.md §3.2/§8.1, frozen",
  167|         "outputs": outputs,
  168|     }
  169|     manifest["outputs"] = {
  170|         **outputs,
  171|         **{f"{k}_sha256": _sha256(Path(v)) for k, v in outputs.items()},
  172|     }
  173| 
  174|     man_path = cfg.out_dir / f"xauusd_mt5_cost_calibration_manifest_{ts}.json"
  175|     man_path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  176|     (cfg.out_dir / "xauusd_mt5_cost_calibration_manifest_LATEST.json").write_text(
  177|         json.dumps(manifest, indent=2, default=str), encoding="utf-8"
  178|     )
  179| 
  180|     md = render_summary_md(spread, commission, slippage, swap, c_per_side, cfg, now.isoformat())
  181|     (cfg.out_dir / "XAUUSD_MT5_COST_CALIBRATION.md").write_text(md, encoding="utf-8")
  182| 
  183|     print("--- DONE ---")
  184|     print(f"manifest: {man_path}")
  185|     print(f"report:   {cfg.out_dir / 'XAUUSD_MT5_COST_CALIBRATION.md'}")
  186|     return 0

### scripts.research.xauusd_mt5_cost_calibration:parse_args  (scripts/research/xauusd_mt5_cost_calibration.py:53-65)
   53| def parse_args() -> argparse.Namespace:
   54|     p = argparse.ArgumentParser(description=__doc__)
   55|     p.add_argument("--symbol", default="XAUUSD", help="broker symbol name (gold naming varies)")
   56|     p.add_argument("--tick-days", type=int, default=14, help="trailing days of ticks for spread-by-hour")
   57|     p.add_argument("--history-days", type=int, default=90, help="trailing days of deals/orders scanned")
   58|     p.add_argument("--tick-chunk-days", type=int, default=1, help="copy_ticks_range chunk size in days")
   59|     p.add_argument("--server-utc-offset-hours", type=float, default=None,
   60|                     help="manual override for the MT5Adapter server<->UTC offset")
   61|     p.add_argument("--out-dir", default=str(ROOT / "results" / "research" / "xauusd_mt5_cost_calibration"))
   62|     p.add_argument("--skip-ticks", action="store_true", help="skip the slow tick pull (spread stays stale)")
   63|     p.add_argument("--skip-history", action="store_true", help="skip deals/orders scan (commission/slippage stale)")
   64|     p.add_argument("--min-stop-fills", type=int, default=5, help="reporting hint only, never a silent gate")
   65|     return p.parse_args()
STUBS (callees outside this flow - signature + first docstring line only)
- research.mt5_cost_calibration:MT5CostReader.__init__  src/research/mt5_cost_calibration.py:171  `def __init__(self, mt5a: MT5Adapter) -> None:`
- research.mt5_cost_calibration:extract_spread_by_hour  src/research/mt5_cost_calibration.py:302  `def extract_spread_by_hour(`  - Ask-bid spread grouped by hour-of-day (UTC), median AND p90 per hour --
- research.mt5_cost_calibration:extract_commission  src/research/mt5_cost_calibration.py:347  `def extract_commission(`  - Commission per lot per side, from real historical deal records.
- research.mt5_cost_calibration:extract_slippage  src/research/mt5_cost_calibration.py:489  `def extract_slippage(`  - Requested (order.price_open) vs filled (deal.price) price, split by
- research.mt5_cost_calibration:extract_swap  src/research/mt5_cost_calibration.py:591  `def extract_swap(reader: MT5CostReader, symbol: str, mt5a: MT5Adapter) -> SwapResult:`  - Swap/rollover per oz per night, long and short separately, from the
- research.mt5_cost_calibration:compute_c_per_side  src/research/mt5_cost_calibration.py:681  `def compute_c_per_side(`  - c_per_side = spread_median/2 + commission_per_oz(median) + stop_slippage_median.
- research.mt5_cost_calibration:write_spread_csv  src/research/mt5_cost_calibration.py:742  `def write_spread_csv(result: SpreadResult, out_dir: Path, ts: str) -> Optional[Path]:`
- research.mt5_cost_calibration:write_commission_json  src/research/mt5_cost_calibration.py:754  `def write_commission_json(result: CommissionResult, out_dir: Path, ts: str) -> Path:`
- research.mt5_cost_calibration:write_slippage_csv  src/research/mt5_cost_calibration.py:775  `def write_slippage_csv(result: SlippageResult, out_dir: Path, ts: str) -> Path:`
- research.mt5_cost_calibration:write_swap_json  src/research/mt5_cost_calibration.py:795  `def write_swap_json(result: SwapResult, out_dir: Path, ts: str) -> Path:`
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- research.mt5_cost_calibration:render_summary_md  src/research/mt5_cost_calibration.py:815  `def render_summary_md(`  - Human summary mirroring scripts/research/xauusd_price_cost_trace.py's

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.mt5_cost_calibration.CommissionResult, research.mt5_cost_calibration.CostCalibrationConfig, research.mt5_cost_calibration.SlippageResult, research.mt5_cost_calibration.SpreadResult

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


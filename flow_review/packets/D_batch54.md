EPIC-86 TIER D batch 54 (wave D1): 6 flows, ~1483 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0537 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0537 (tier D) - root scripts.research.rr_l3_label_generation:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _norm_ts -> _load_candles -> _iter_opportunities -> _honest_net_r
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.rr_l3_label_generation:main  (scripts/research/rr_l3_label_generation.py:139-478)
  139| def main(argv: Optional[List[str]] = None) -> int:
  140|     ap = argparse.ArgumentParser(description=__doc__)
  141|     ap.add_argument("--cert", type=Path, default=DEFAULT_CERT)
  142|     ap.add_argument(
  143|         "--l2-dir",
  144|         type=Path,
  145|         default=None,
  146|         help="default: results/rr_research/l2/<certificate_id>/",
  147|     )
  148|     ap.add_argument(
  149|         "--opportunities",
  150|         type=Path,
  151|         default=REPO_ROOT
  152|         / "logs"
  153|         / "BNBUSDT"
  154|         / "bnbusdt_balanced_20260524"
  155|         / "opportunities.jsonl",
  156|     )
  157|     ap.add_argument(
  158|         "--candles",
  159|         type=Path,
  160|         default=REPO_ROOT / "data" / "BNBUSDT_M15.csv",
  161|     )
  162|     ap.add_argument("--out-dir", type=Path, default=None)
  163|     args = ap.parse_args(argv)
  164| 
  165|     cert_path = args.cert if args.cert.is_absolute() else (REPO_ROOT / args.cert)
  166|     if cmd_assert_signed(cert_path) != 0:
  167|         return 2
  168|     cert = json.loads(cert_path.read_text(encoding="utf-8"))
  169|     if compute_protocol_hash(cert["contract"]) != cert["protocol_hash"]:
  170|         print("FAIL: protocol_hash drift", file=sys.stderr)
  171|         return 1
  172| 
  173|     contract = cert["contract"]
  174|     ge = contract["governing_exit"]
  175|     if ge.get("method") != "forward_walk":
  176|         print(f"FAIL: governing_exit.method={ge.get('method')!r}", file=sys.stderr)
  177|         return 1
  178|     if (ge.get("params") or {}).get("mode") != "intrabar_fixed":
  179|         print(f"FAIL: exit mode must be intrabar_fixed", file=sys.stderr)
  180|         return 1
  181|     td = contract["target_definition"]
  182|     if td.get("primary_target_name") != "y_rr" or td.get("target_kind") != "continuous_realized_r":
  183|         print("FAIL: target_definition mismatch", file=sys.stderr)
  184|         return 1
  185|     if td.get("win_forces_y_rr_plus_one_forbidden") is not True:
  186|         print("FAIL: win_forces_y_rr_plus_one_forbidden must be true", file=sys.stderr)
  187|         return 1
  188| 
  189|     cert_id = cert["certificate_id"]
  190|     protocol_hash = cert["protocol_hash"]
  191|     l2_dir = args.l2_dir
  192|     if l2_dir is None:
  193|         l2_dir = REPO_ROOT / "results" / "rr_research" / "l2" / cert_id
  194|     else:
  195|         l2_dir = l2_dir if l2_dir.is_absolute() else (REPO_ROOT / l2_dir)
  196| 
  197|     prov2_path = l2_dir / "L2_PROVENANCE.json"
  198|     npz_path = l2_dir / "feature_matrix.npz"
  199|     if not prov2_path.is_file() or not npz_path.is_file():
  200|         print(f"FAIL: L2 artifacts missing in {l2_dir}", file=sys.stderr)
  201|         return 1
  202|     prov2 = json.loads(prov2_path.read_text(encoding="utf-8"))
  203|     if prov2.get("protocol_hash") != protocol_hash:
  204|         print("FAIL: L2 protocol_hash != L1", file=sys.stderr)
  205|         return 1
  206|     if prov2.get("certificate_id") != cert_id:
  207|         print("FAIL: L2 certificate_id mismatch", file=sys.stderr)
  208|         return 1
  209|     schema_hash = prov2["schema_hash"]
  210| 
  211|     pack = np.load(npz_path, allow_pickle=True)
  212|     X_all = np.asarray(pack["X"], dtype=np.float64)
  213|     ts_l2 = [_norm_ts(t) for t in pack["timestamps"].tolist()]
  214|     l2_ts_to_row = {t: i for i, t in enumerate(ts_l2)}
  215|     feature_names = [str(x) for x in pack["feature_names"].tolist()]
  216| 
  217|     candles_path = args.candles if args.candles.is_absolute() else (REPO_ROOT / args.candles)
  218|     opp_path = (
  219|         args.opportunities
  220|         if args.opportunities.is_absolute()
  221|         else (REPO_ROOT / args.opportunities)
  222|     )
  223|     print(f"Loading candles: {candles_path}")
  224|     candles, ts_to_idx = _load_candles(candles_path)
  225|     print(f"  n_candles={len(candles)}")
  226|     print(f"Loading opportunities (entry stream only): {opp_path}")
  227| 
  228|     X_rows: List[List[float]] = []
  229|     y_rr: List[float] = []
  230|     y_win: List[int] = []
  231|     meta_rows: List[dict] = []
  232|     skip = {
  233|         "no_l2_row": 0,
  234|         "no_candle": 0,
  235|         "unlabelable": 0,
  236|         "bad_direction": 0,
  237|     }
  238|     n_seen = 0
  239|     # F-022 x-ref only
  240|     n_outcome_agree = 0
  241|     n_outcome_compare = 0
  242| 
  243|     for opp in _iter_opportunities(opp_path):
  244|         n_seen += 1
  245|         ts = _norm_ts(opp["timestamp"])
  246|         row_i = l2_ts_to_row.get(ts)
  247|         if row_i is None:
  248|             skip["no_l2_row"] += 1
  249|             continue
  250|         labeled = _honest_net_r(opp, candles, ts_to_idx)
  251|         if labeled is None:
  252|             if ts not in ts_to_idx:
  253|                 skip["no_candle"] += 1
  254|             else:
  255|                 skip["unlabelable"] += 1
  256|             continue
  257|         y_net, outcome_str, y_gross = labeled
  258|         yw = 1 if y_net > 0.0 else 0
  259|         # Degeneracy guard: do not force +1.0 on wins
  260|         X_rows.append(X_all[row_i].tolist())
  261|         y_rr.append(y_net)
  262|         y_win.append(yw)
  263|         meta_rows.append(
  264|             {
  265|                 "timestamp": ts,
  266|                 "direction": str(opp["direction"]).lower(),
  267|                 "entry": float(opp["entry"]),
  268|                 "sl": float(opp["sl"]),
  269|                 "tp": float(opp.get("tp", opp["entry"])),
  270|                 "honest_outcome": outcome_str,
  271|                 "y_rr_gross": y_gross,
  272|                 "y_rr": y_net,
  273|                 "y_win": yw,
  274|                 "stream_outcome_xref": opp.get("outcome"),
  275|                 "stream_rr_achieved_xref": opp.get("rr_achieved"),
  276|             }
  277|         )
  278|         if opp.get("outcome") is not None:
  279|             n_outcome_compare += 1
  280|             # rough agree on TP vs positive net is not required; count raw outcome string match to honest
  281|             if str(opp.get("outcome")) == outcome_str:
  282|                 n_outcome_agree += 1
  283| 
  284|         if n_seen % 20000 == 0:
  285|             print(f"  processed opportunities={n_seen} labeled={len(y_rr)} ...")
  286| 
  287|     n = len(y_rr)
  288|     min_floor = int(contract["sampling"].get("min_samples_floor") or 500)
  289|     if n < min_floor:
  290|         print(f"FAIL: n={n} < min_samples_floor={min_floor}", file=sys.stderr)
  291|         return 1
  292| 
  293|     y_rr_a = np.asarray(y_rr, dtype=np.float64)
  294|     y_win_a = np.asarray(y_win, dtype=np.int32)
  295|     X = np.asarray(X_rows, dtype=np.float32)
  296| 
  297|     # LAB-002 integrity: among wins, y_rr must not be identically +1.0
  298|     wins = y_win_a > 0
  299|     n_win = int(wins.sum())
  300|     frac_win_exact_1 = float(np.mean(np.isclose(y_rr_a[wins], 1.0))) if n_win else 0.0
  301|     if n_win > 100 and frac_win_exact_1 > 0.99:
  302|         print(
  303|             f"FAIL: degenerate y_rr on wins (frac y_rr==1.0 = {frac_win_exact_1:.4f})",
  304|             file=sys.stderr,
  305|         )
  306|         return 1
  307| 
  308|     out_dir = args.out_dir
  309|     if out_dir is None:
  310|         out_dir = REPO_ROOT / "results" / "rr_research" / "l3" / cert_id
  311|     else:
  312|         out_dir = out_dir if out_dir.is_absolute() else (REPO_ROOT / out_dir)
  313|     out_dir.mkdir(parents=True, exist_ok=True)
  314| 
  315|     def _rel(p: Path) -> str:
  316|         try:
  317|             return str(p.relative_to(REPO_ROOT)).replace("\\", "/")
  318|         except ValueError:
  319|             return str(p)
  320| 
  321|     dataset = {
  322|         "n_samples": n,
  323|         "n_features": int(X.shape[1]),
  324|         "feature_names": feature_names,
  325|         "schema_hash": schema_hash,
  326|         "protocol_hash": protocol_hash,
  327|         "certificate_id": cert_id,
  328|         "l1_certificate_path": _rel(cert_path),
  329|         "l2_schema_hash": schema_hash,
  330|         "X": X.tolist(),
  331|         "y_rr": y_rr,
  332|         "y_win": list(y_win),
  333|         "label_def": {
  334|             "y_rr": "forward_walk(intrabar_fixed) net of 12bps cost in R (zone_label_audit.net_r)",
  335|             "y_win": "1 if y_rr > 0 else 0",
  336|             "win_forces_y_rr_plus_one": False,
  337|         },
  338|         "governing_exit": ge,
  339|         "cost_rt": COST_RT,
  340|         "max_forward": MAX_FORWARD,
  341|         "sampling_design": contract["sampling"]["design"],
  342|         "entry_stream": {
  343|             "path": _rel(opp_path),
  344|             "role": "entry_geometry_only",
  345|             "outcomes_role": "xref_only_F022",
  346|         },
  347|     }
  348|     # Large JSON — also save npz for consumers
  349|     npz_out = out_dir / "clean_dataset.npz"
  350|     np.savez_compressed(
  351|         npz_out,
  352|         X=X,
  353|         y_rr=y_rr_a,
  354|         y_win=y_win_a,
  355|         feature_names=np.array(feature_names, dtype=object),
  356|         timestamps=np.array([m["timestamp"] for m in meta_rows], dtype=object),
  357|     )
  358| 
  359|     # Compact JSON without full X for provenance-friendly inspect (optional full dump)
  360|     summary_path = out_dir / "clean_dataset.summary.json"
  361|     summary = {
  362|         "n_samples": n,
  363|         "n_features": int(X.shape[1]),
  364|         "feature_names": feature_names,
  365|         "schema_hash": schema_hash,
  366|         "protocol_hash": protocol_hash,
  367|         "certificate_id": cert_id,
  368|         "label_def": dataset["label_def"],
  369|         "y_rr_mean": float(y_rr_a.mean()),
  370|         "y_rr_std": float(y_rr_a.std()),
  371|         "y_rr_min": float(y_rr_a.min()),
  372|         "y_rr_max": float(y_rr_a.max()),
  373|         "win_rate": float(y_win_a.mean()),
  374|         "n_win": n_win,
  375|         "frac_win_y_rr_exact_1": frac_win_exact_1,
  376|         "artifacts": {
  377|             "clean_dataset_npz": _rel(npz_out),
  378|             "row_meta_jsonl": _rel(out_dir / "row_meta.jsonl"),
  379|         },
  380|     }
  381|     summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
  382| 
  383|     meta_path = out_dir / "row_meta.jsonl"
  384|     with meta_path.open("w", encoding="utf-8") as fh:
  385|         for m in meta_rows:
  386|             fh.write(json.dumps(m, separators=(",", ":")) + "\n")
  387| 
  388|     provenance = {
  389|         "layer": "L3_LABEL_GENERATION",
  390|         "certificate_id": cert_id,
  391|         "protocol_hash": protocol_hash,
  392|         "l1_certificate_path": _rel(cert_path),
  393|         "l2_dir": _rel(l2_dir),
  394|         "l2_schema_hash": schema_hash,
  395|         "l2_pit_status": prov2.get("pit_status"),
  396|         "schema_hash": schema_hash,
  397|         "pit_status": prov2.get("pit_status"),
  398|         "rc_ids_resolved": ["RR-LAB-004", "RR-LAB-001", "RR-LAB-002"],
  399|         "n_opportunities_seen": n_seen,
  400|         "n_labeled": n,
  401|         "skip_counts": skip,
  402|         "entry_stream_path": _rel(opp_path),
  403|         "candles_path": _rel(candles_path),
  404|         "governing_exit": ge,
  405|         "cost_rt": COST_RT,
  406|         "max_forward": MAX_FORWARD,
  407|         "label_def": dataset["label_def"],
  408|         "f022_xref": {
  409|             "n_compared": n_outcome_compare,
  410|             "n_outcome_string_agree": n_outcome_agree,
  411|             "agree_rate": (n_outcome_agree / n_outcome_compare) if n_outcome_compare else None,
  412|             "note": "stream outcome/rr_achieved are non-authoritative x-ref only",
  413|         },
  414|         "degeneracy_check": {
  415|             "n_win": n_win,
  416|             "frac_win_y_rr_exact_1": frac_win_exact_1,
  417|             "pass": not (n_win > 100 and frac_win_exact_1 > 0.99),
  418|         },
  419|         "sampling_design": contract["sampling"]["design"],
  420|         "min_samples_floor": min_floor,
  421|         "created_at_utc": _utc_now(),
  422|         "artifacts": {
  423|             "clean_dataset_npz": _rel(npz_out),
  424|             "clean_dataset_summary": _rel(summary_path),
  425|             "row_meta_jsonl": _rel(meta_path),
  426|         },
  427|     }
  428|     (out_dir / "L3_PROVENANCE.json").write_text(
  429|         json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
  430|     )
  431| 
  432|     completion = {
  433|         "L3_COMPLETE": True,
  434|         "certificate_id": cert_id,
  435|         "protocol_hash": protocol_hash,
  436|         "schema_hash": schema_hash,
  437|         "n_samples": n,
  438|         "win_rate": float(y_win_a.mean()),
  439|         "y_rr_mean": float(y_rr_a.mean()),
  440|         "frac_win_y_rr_exact_1": frac_win_exact_1,
  441|         "out_dir": _rel(out_dir),
  442|         "rc_ids_resolved": provenance["rc_ids_resolved"],
  443|         "completed_at_utc": _utc_now(),
  444|         "next_layer": "L4_RESEARCH_EXECUTION",
  445|     }
  446|     (out_dir / "L3_COMPLETION.json").write_text(
  447|         json.dumps(completion, indent=2) + "\n", encoding="utf-8"
  448|     )
  449|     (out_dir / "L3_COMPLETION.md").write_text(
  450|         f"""# L3 Label Generation — COMPLETE
  451| 
  452| | Field | Value |
  453| |-------|--------|
  454| | certificate_id | `{cert_id}` |
  455| | protocol_hash | `{protocol_hash}` |
  456| | schema_hash | `{schema_hash}` |
  457| | n_samples | {n} |
  458| | win_rate | {float(y_win_a.mean()):.4f} |
  459| | y_rr mean/std | {float(y_rr_a.mean()):.4f} / {float(y_rr_a.std()):.4f} |
  460| | frac win with y_rr≈1.0 | {frac_win_exact_1:.4f} (must be ≪1) |
  461| | entry stream | `{_rel(opp_path)}` (geometry only) |
  462| | labels | forward_walk(intrabar_fixed) net 12 bps |
  463| 
  464| ## RC resolved
  465| RR-LAB-004 · RR-LAB-001 · RR-LAB-002
  466| 
  467| ## Next
  468| L4 Research execution (harness co-consistency + smoke + RS accepts + epoch charter).
  469| """,
  470|         encoding="utf-8",
  471|     )
  472| 
  473|     print("L3_COMPLETE=YES")
  474|     print(f"  n={n} win_rate={float(y_win_a.mean()):.4f} y_rr_mean={float(y_rr_a.mean()):.4f}")
  475|     print(f"  frac_win_y_rr_exact_1={frac_win_exact_1:.4f}")
  476|     print(f"  skip={skip}")
  477|     print(f"  out_dir={out_dir}")
  478|     return 0

### scripts.research.rr_l3_label_generation:_load_candles  (scripts/research/rr_l3_label_generation.py:59-90)
   59| def _load_candles(csv_path: Path):
   60|     # Neither this function nor its caller passes an instrument. Take the symbol
   61|     # from the requested filename stem before the first "_" (XAUUSD_M15.csv -> XAUUSD).
   62|     instrument = Path(csv_path).stem.split("_", 1)[0]
   63|     from data_ingestion.corpus_gate import admit_corpus
   64|     adm = admit_corpus(csv_path, instrument, write_report=False)
   65|     csv_path = Path(adm.filepath)
   66|     candles, ts_to_idx = [], {}
   67|     # DictReader's argument has to be the admission object's path on this same
   68|     # line. corpus_read_census taints `adm.filepath` and a same-line open(); it
   69|     # does not follow Path() or a `with ... as fh` name, so the old DictReader(fh)
   70|     # site would stay an ungated UNKNOWN.
   71|     _fh = None
   72|     try:
   73|         from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot
   74|         for i, row in enumerate(_corpus_load(adm.filepath, sequence_check=False).records()):
   75|             ts = _norm_ts(row["timestamp"])
   76|             c = Candle(
   77|                 timestamp=datetime.fromisoformat(ts.replace(" ", "T")),
   78|                 open=float(row["open"]),
   79|                 high=float(row["high"]),
   80|                 low=float(row["low"]),
   81|                 close=float(row["close"]),
   82|                 volume=float(row.get("volume", 0) or 0),
   83|                 index=i,
   84|             )
   85|             candles.append(c)
   86|             ts_to_idx[ts] = i
   87|     finally:
   88|         if _fh is not None:
   89|             _fh.close()
   90|     return candles, ts_to_idx

### scripts.research.rr_l3_label_generation:_iter_opportunities  (scripts/research/rr_l3_label_generation.py:93-102)
   93| def _iter_opportunities(path: Path):
   94|     with path.open(encoding="utf-8") as fh:
   95|         for line in fh:
   96|             line = line.strip()
   97|             if not line:
   98|                 continue
   99|             rec = json.loads(line)
  100|             if rec.get("type") == "run_header":
  101|                 continue
  102|             yield rec

### scripts.research.rr_l3_label_generation:_honest_net_r  (scripts/research/rr_l3_label_generation.py:105-136)
  105| def _honest_net_r(opp: dict, candles, ts_to_idx) -> Optional[Tuple[float, str, float]]:
  106|     """Return (y_rr_net, outcome_str, y_rr_gross) or None if unlabelable."""
  107|     ts = _norm_ts(opp["timestamp"])
  108|     idx = ts_to_idx.get(ts)
  109|     if idx is None:
  110|         return None
  111|     direction = str(opp["direction"]).lower()
  112|     if direction not in ("long", "short"):
  113|         return None
  114|     entry = float(opp["entry"])
  115|     sl = float(opp["sl"])
  116|     tp = float(opp.get("tp", entry))
  117|     risk = abs(entry - sl)
  118|     if risk <= 0:
  119|         return None
  120|     future = candles[idx + 1 : idx + 1 + MAX_FORWARD]
  121|     if not future:
  122|         return None
  123|     sig = Signal(
  124|         instrument=str(opp.get("instrument", "")),
  125|         timestamp=candles[idx].timestamp,
  126|         entry_index=idx,
  127|         direction=direction,
  128|         entry=entry,
  129|         sl_atr_mult=1.0,
  130|         tp_atr_mult=abs(tp - entry) / risk,
  131|         atr=risk,
  132|     )
  133|     out = forward_walk(sig, future, max_forward=MAX_FORWARD, exit_model="intrabar_fixed")
  134|     gross = float(out.rr_achieved)
  135|     y_net = float(net_r(out))
  136|     return y_net, str(out.outcome), gross
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.rr_l1_freeze_certificate:cmd_assert_signed  scripts/governance/rr_l1_freeze_certificate.py:238  `def cmd_assert_signed(path: Path) -> int:`  - Exit 0 only if consumers may proceed (SIGNED + valid hash + no unset).
- scripts.governance.rr_l1_freeze_certificate:compute_protocol_hash  scripts/governance/rr_l1_freeze_certificate.py:57  `def compute_protocol_hash(contract: dict) -> str:`
- research.provenance:utc_now_iso  src/research/provenance.py:185  `def utc_now_iso() -> str:`  - UTC wall clock as ``YYYY-MM-DDTHH:MM:SSZ`` (manifest ``generated_at`` stamp).
- data_ingestion.corpus_gate:admit_corpus  src/data_ingestion/corpus_gate.py:234  `def admit_corpus(`  - Admit one historical OHLCV corpus, or fail closed.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.zone_label_audit:net_r  src/research/zone_label_audit.py:58  `def net_r(outcome) -> float:`  - Net-of-cost realized R for one honest Outcome (12 bps expressed in R via entry/risk).
TRIVIAL (omitted, <= 4 lines): _norm_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.records[7], _rel, config_layer.crt_engine_v2.Candle, research.contracts.Signal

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


============================== PACKET D-0538 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0538 (tier D) - root scripts.research.rr_l4_research_execution:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> co_consistency -> harness_path_guard -> _rel -> smoke_metrics -> _raw_model_outputs -> _auc
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.rr_l4_research_execution:main  (scripts/research/rr_l4_research_execution.py:230-413)
  230| def main(argv: Optional[List[str]] = None) -> int:
  231|     ap = argparse.ArgumentParser(description=__doc__)
  232|     ap.add_argument("--cert", type=Path, default=DEFAULT_CERT)
  233|     ap.add_argument("--cert-id", type=str, default=None)
  234|     ap.add_argument("--n-cap", type=int, default=10000)
  235|     ap.add_argument("--seed", type=int, default=0)
  236|     ap.add_argument(
  237|         "--model",
  238|         type=Path,
  239|         default=REPO_ROOT / "models" / "rr_model.json",
  240|     )
  241|     args = ap.parse_args(argv)
  242| 
  243|     cert_path = args.cert if args.cert.is_absolute() else (REPO_ROOT / args.cert)
  244|     if cmd_assert_signed(cert_path) != 0:
  245|         return 2
  246|     cert = json.loads(cert_path.read_text(encoding="utf-8"))
  247|     cert_id = args.cert_id or cert["certificate_id"]
  248|     protocol_hash = cert["protocol_hash"]
  249| 
  250|     l2_dir = REPO_ROOT / "results" / "rr_research" / "l2" / cert_id
  251|     l3_dir = REPO_ROOT / "results" / "rr_research" / "l3" / cert_id
  252|     l4_dir = REPO_ROOT / "results" / "rr_research" / "l4" / cert_id
  253|     l4_dir.mkdir(parents=True, exist_ok=True)
  254| 
  255|     l2 = json.loads((l2_dir / "L2_PROVENANCE.json").read_text(encoding="utf-8"))
  256|     l3 = json.loads((l3_dir / "L3_PROVENANCE.json").read_text(encoding="utf-8"))
  257|     clean_npz = l3_dir / "clean_dataset.npz"
  258| 
  259|     print("4a co-consistency...")
  260|     ok, errs = co_consistency(cert, l2, l3)
  261|     if not ok:
  262|         print("CO_CONSISTENCY FAIL", errs, file=sys.stderr)
  263|         return 1
  264|     print("  PASS")
  265| 
  266|     print("4b harness path guard...")
  267|     ok, errs = harness_path_guard(l3_dir, clean_npz)
  268|     if not ok:
  269|         print("HARNESS_PATH FAIL", errs, file=sys.stderr)
  270|         return 1
  271|     # Explicit refuse list for any caller wiring
  272|     refuse = {
  273|         "primary_y_forbidden_paths": list(LEGACY_FORBIDDEN_SUBSTRINGS),
  274|         "primary_y_allowed": _rel(clean_npz),
  275|         "note": "Harness must load y_rr/y_win only from clean L3 npz; F-022 stream fields xref only",
  276|     }
  277|     print("  PASS")
  278| 
  279|     print("4c smoke metrics (SMOKE_ONLY)...")
  280|     model_path = args.model if args.model.is_absolute() else (REPO_ROOT / args.model)
  281|     smoke = smoke_metrics(clean_npz, model_path, n_cap=args.n_cap, seed=args.seed)
  282|     print(
  283|         f"  n_smoke={smoke['n_smoke']} rr_corr={smoke['rr_corr']:.4f} "
  284|         f"auc={smoke['auc_p_win']:.4f} (shuffle {smoke['auc_shuffle']:.4f})"
  285|     )
  286|     print("  tagged SMOKE_ONLY — not findings")
  287| 
  288|     print("4d RS acceptance log...")
  289|     accept_log = []
  290|     for rid, rationale in RS_IDS:
  291|         accept_log.append(
  292|             {
  293|                 "date": _utc_now()[:10],
  294|                 "id": rid,
  295|                 "scope": "GATE-R",
  296|                 "accepted_by": "owner_session_L4",
  297|                 "rationale": rationale,
  298|                 "does_not_unblock": "GATE-P / rr_fusion re-enable / production promote",
  299|             }
  300|         )
  301|     rs_path = l4_dir / "RS_ACCEPTANCE_LOG.json"
  302|     rs_path.write_text(json.dumps(accept_log, indent=2) + "\n", encoding="utf-8")
  303|     print(f"  ACCEPTED {len(accept_log)} RS items for GATE-R")
  304| 
  305|     print("4e epoch charter...")
  306|     epoch_id = f"RR_B_CLEAN_EPOCH_{cert_id}"
  307|     charter = {
  308|         "epoch_id": epoch_id,
  309|         "RR_RESEARCH_EPOCH_STATUS": "AUTHORIZED",
  310|         "RUNNING": False,
  311|         "note": "Outcomes under this protocol_hash become authoritative only after owner sets RUNNING. L4 smoke is not epoch outcome authority.",
  312|         "certificate_id": cert_id,
  313|         "protocol_hash": protocol_hash,
  314|         "schema_hash": l2["schema_hash"],
  315|         "pit_status": l2["pit_status"],
  316|         "l1_certificate_path": _rel(cert_path),
  317|         "l2_dir": _rel(l2_dir),
  318|         "l3_dir": _rel(l3_dir),
  319|         "l3_clean_dataset": _rel(clean_npz),
  320|         "l3_n_samples": l3.get("n_labeled"),
  321|         "authorized_at_utc": _utc_now(),
  322|         "hard_flags_from_l1": cert["contract"]["hard_flags"],
  323|         "success_failure_rules_from_l1": cert["contract"]["success_failure_rules"],
  324|         "forbidden_until_running": [
  325|             "full kill-test findings registration",
  326|             "F-045 overturn claim",
  327|             "rr_fusion enable",
  328|             "promote",
  329|         ],
  330|         "first_allowed_run": "scripts/research/rr_shadow_value.py equivalent on clean L3 path only, with prereg rules from certificate",
  331|     }
  332|     charter_path = l4_dir / "RR_EPOCH_CHARTER.json"
  333|     charter_path.write_text(json.dumps(charter, indent=2) + "\n", encoding="utf-8")
  334|     (l4_dir / "RR_EPOCH_CHARTER.md").write_text(
  335|         f"""# RR Research Epoch Charter — AUTHORIZED (not RUNNING)
  336| 
  337| | Field | Value |
  338| |-------|--------|
  339| | epoch_id | `{epoch_id}` |
  340| | status | **AUTHORIZED** |
  341| | RUNNING | **false** (owner start required) |
  342| | certificate_id | `{cert_id}` |
  343| | protocol_hash | `{protocol_hash}` |
  344| | clean dataset | `{_rel(clean_npz)}` |
  345| | n_samples | {l3.get("n_labeled")} |
  346| 
  347| ## Layers
  348| 
  349| L1 SIGNED · L2 COMPLETE · L3 COMPLETE · L4 COMPLETE
  350| 
  351| ## Smoke (not findings)
  352| 
  353| See `SMOKE_ONLY.json`. Do not treat as KEEP/RETIRE.
  354| 
  355| ## Start epoch
  356| 
  357| Owner sets `RUNNING=true` (or re-runs research scripts that honor this charter) to begin
  358| full preregistered kill-tests under this `protocol_hash`.
  359| """,
  360|         encoding="utf-8",
  361|     )
  362| 
  363|     smoke_path = l4_dir / "SMOKE_ONLY.json"
  364|     smoke_path.write_text(json.dumps(smoke, indent=2) + "\n", encoding="utf-8")
  365| 
  366|     completion = {
  367|         "L4_COMPLETE": True,
  368|         "GATE_R_STATUS": "READY",
  369|         "RR_RESEARCH_EPOCH_STATUS": "AUTHORIZED",
  370|         "RUNNING": False,
  371|         "certificate_id": cert_id,
  372|         "protocol_hash": protocol_hash,
  373|         "schema_hash": l2["schema_hash"],
  374|         "co_consistency": "PASS",
  375|         "harness_path_guard": "PASS",
  376|         "smoke": "PASS",
  377|         "smoke_tag": "SMOKE_ONLY",
  378|         "rs_accepted_count": len(accept_log),
  379|         "refuse_primary_y": refuse,
  380|         "artifacts": {
  381|             "smoke": _rel(smoke_path),
  382|             "rs_acceptance": _rel(rs_path),
  383|             "epoch_charter": _rel(charter_path),
  384|         },
  385|         "completed_at_utc": _utc_now(),
  386|         "next": "Owner may set epoch RUNNING and execute full kill-test on clean L3 only",
  387|     }
  388|     (l4_dir / "L4_COMPLETION.json").write_text(
  389|         json.dumps(completion, indent=2) + "\n", encoding="utf-8"
  390|     )
  391|     (l4_dir / "L4_COMPLETION.md").write_text(
  392|         f"""# L4 Research Execution — COMPLETE
  393| 
  394| | Gate | Status |
  395| |------|--------|
  396| | 4a co-consistency | PASS |
  397| | 4b harness path | PASS |
  398| | 4c smoke | PASS (`SMOKE_ONLY`) |
  399| | 4d RS accepts | {len(accept_log)} / GATE-R **READY** |
  400| | 4e epoch charter | **AUTHORIZED** (not RUNNING) |
  401| 
  402| protocol_hash=`{protocol_hash}`
  403| 
  404| Smoke metrics are **not** findings. Full kill-test only after owner starts epoch RUNNING.
  405| """,
  406|         encoding="utf-8",
  407|     )
  408| 
  409|     print("L4_COMPLETE=YES")
  410|     print("  GATE_R_STATUS=READY")
  411|     print("  RR_RESEARCH_EPOCH_STATUS=AUTHORIZED (not RUNNING)")
  412|     print(f"  out_dir={l4_dir}")
  413|     return 0

### scripts.research.rr_l4_research_execution:co_consistency  (scripts/research/rr_l4_research_execution.py:130-156)
  130| def co_consistency(cert: dict, l2: dict, l3: dict) -> Tuple[bool, List[str]]:
  131|     errs: List[str] = []
  132|     ph = cert.get("protocol_hash")
  133|     if compute_protocol_hash(cert["contract"]) != ph:
  134|         errs.append("L1 protocol_hash != recomputed contract hash")
  135|     if l2.get("protocol_hash") != ph:
  136|         errs.append("L2 protocol_hash mismatch")
  137|     if l3.get("protocol_hash") != ph:
  138|         errs.append("L3 protocol_hash mismatch")
  139|     if l2.get("certificate_id") != cert.get("certificate_id"):
  140|         errs.append("L2 certificate_id mismatch")
  141|     if l3.get("certificate_id") != cert.get("certificate_id"):
  142|         errs.append("L3 certificate_id mismatch")
  143|     if l2.get("schema_hash") != l3.get("schema_hash") and l2.get("schema_hash") != l3.get(
  144|         "l2_schema_hash"
  145|     ):
  146|         # L3 stores schema_hash and l2_schema_hash
  147|         if l2.get("schema_hash") != l3.get("l2_schema_hash"):
  148|             errs.append("L2/L3 schema_hash mismatch")
  149|     pit = str(l2.get("pit_status") or "")
  150|     if not pit.startswith("PIT_CLEAN"):
  151|         errs.append(f"L2 pit_status not PIT_CLEAN*: {pit!r}")
  152|     if l3.get("l2_pit_status") and l3.get("l2_pit_status") != l2.get("pit_status"):
  153|         errs.append("L3 l2_pit_status != L2 pit_status")
  154|     if not l3.get("degeneracy_check", {}).get("pass", False):
  155|         errs.append("L3 degeneracy_check failed")
  156|     return len(errs) == 0, errs

### scripts.research.rr_l4_research_execution:harness_path_guard  (scripts/research/rr_l4_research_execution.py:159-170)
  159| def harness_path_guard(l3_dir: Path, clean_npz: Path) -> Tuple[bool, List[str]]:
  160|     errs: List[str] = []
  161|     for p in (l3_dir, clean_npz):
  162|         s = str(p).replace("\\", "/")
  163|         for bad in LEGACY_FORBIDDEN_SUBSTRINGS:
  164|             if bad in s:
  165|                 errs.append(f"legacy path fragment {bad!r} in {s}")
  166|     if "rr_research/l3" not in str(l3_dir).replace("\\", "/"):
  167|         errs.append("L3 dir must live under results/rr_research/l3/")
  168|     if not clean_npz.is_file():
  169|         errs.append(f"clean_dataset.npz missing: {clean_npz}")
  170|     return len(errs) == 0, errs

### scripts.research.rr_l4_research_execution:smoke_metrics  (scripts/research/rr_l4_research_execution.py:173-227)
  173| def smoke_metrics(
  174|     clean_npz: Path,
  175|     model_path: Path,
  176|     *,
  177|     n_cap: int,
  178|     seed: int,
  179| ) -> Dict[str, Any]:
  180|     """N-capped holdout metrics on clean labels with gate-bypassed incumbent heads. SMOKE_ONLY."""
  181|     pack = np.load(clean_npz, allow_pickle=True)
  182|     X = np.asarray(pack["X"], dtype=np.float64)
  183|     y_rr = np.asarray(pack["y_rr"], dtype=np.float64)
  184|     y_win = np.asarray(pack["y_win"], dtype=np.int32)
  185|     n = len(y_rr)
  186|     rng = np.random.default_rng(seed)
  187|     if n > n_cap:
  188|         idx = rng.choice(n, size=n_cap, replace=False)
  189|         X, y_rr, y_win = X[idx], y_rr[idx], y_win[idx]
  190|         n = n_cap
  191|     # holdout 20%
  192|     perm = rng.permutation(n)
  193|     cut = int(0.8 * n)
  194|     tr, te = perm[:cut], perm[cut:]
  195|     state = json.loads(model_path.read_text(encoding="utf-8"))
  196|     # smoke uses incumbent model raw heads on clean y (not retrain) — exercises metric path
  197|     exp_rr, p_win, d_sq = _raw_model_outputs(state, X[te])
  198|     rr_corr = float(np.corrcoef(exp_rr, y_rr[te])[0, 1]) if len(te) > 2 else float("nan")
  199|     auc = _auc(p_win, y_win[te])
  200|     # shuffle null
  201|     y_shuf = y_win[te].copy()
  202|     rng.shuffle(y_shuf)
  203|     auc_shuf = _auc(p_win, y_shuf)
  204|     # top decile
  205|     k = max(1, len(te) // 10)
  206|     order = np.argsort(-exp_rr)
  207|     top = order[:k]
  208|     rand = rng.choice(len(te), size=k, replace=False)
  209|     top_mean = float(y_rr[te][top].mean())
  210|     rand_mean = float(y_rr[te][rand].mean())
  211|     return {
  212|         "tag": "SMOKE_ONLY",
  213|         "authority": "NONE — not findings, not KEEP/RETIRE, not F-045 overturn",
  214|         "n_full": int(len(pack["y_rr"])),
  215|         "n_smoke": int(n),
  216|         "n_test": int(len(te)),
  217|         "model_path": _rel(model_path),
  218|         "confidence_gate": "bypassed",
  219|         "rr_corr": rr_corr,
  220|         "auc_p_win": auc,
  221|         "auc_shuffle": auc_shuf,
  222|         "top_decile_mean_y_rr": top_mean,
  223|         "random_decile_mean_y_rr": rand_mean,
  224|         "d_sq_median": float(np.median(d_sq)),
  225|         "seed": seed,
  226|         "n_cap": n_cap,
  227|     }

### scripts.research.rr_l4_research_execution:_raw_model_outputs  (scripts/research/rr_l4_research_execution.py:95-127)
   95| def _raw_model_outputs(state: dict, Xtest: np.ndarray):
   96|     """Gate-bypassed ridge + GNB heads (same intent as rr_shadow_value)."""
   97|     W = np.asarray(state["ridge_w"], dtype=np.float64)
   98|     b = float(state["ridge_b"])
   99|     smu = np.asarray(state["scale_mu"], dtype=np.float64)
  100|     ssig = np.asarray(state["scale_sigma"], dtype=np.float64)
  101|     ssig = np.where(ssig == 0, 1.0, ssig)
  102|     cmu = np.asarray(state["conf_mu"], dtype=np.float64)
  103|     P = np.asarray(state["conf_P"], dtype=np.float64)
  104|     gC0 = np.asarray(state["gnb_C"][0], dtype=np.float64)
  105|     gV0 = np.asarray(state["gnb_V"][0], dtype=np.float64)
  106|     gm0 = np.asarray(state["gnb_mu"][0], dtype=np.float64)
  107|     gC1 = np.asarray(state["gnb_C"][1], dtype=np.float64)
  108|     gV1 = np.asarray(state["gnb_V"][1], dtype=np.float64)
  109|     gm1 = np.asarray(state["gnb_mu"][1], dtype=np.float64)
  110|     zi = list(state.get("zero_indices") or [])
  111| 
  112|     X = np.array(Xtest, dtype=np.float64, copy=True)
  113|     if zi:
  114|         X[:, zi] = 0.0
  115|     Xs = (X - smu) / ssig
  116|     if zi:
  117|         Xs[:, zi] = 0.0
  118|     exp_rr = Xs @ W + b
  119|     ll0 = (gC0 - 0.5 * gV0 * (Xs - gm0) ** 2).sum(axis=1)
  120|     ll1 = (gC1 - 0.5 * gV1 * (Xs - gm1) ** 2).sum(axis=1)
  121|     mx = np.maximum(ll0, ll1)
  122|     e0 = np.exp(ll0 - mx)
  123|     e1 = np.exp(ll1 - mx)
  124|     p_win = e1 / (e0 + e1)
  125|     delta = Xs - cmu
  126|     d_sq = np.einsum("ij,jk,ik->i", delta, P, delta)
  127|     return exp_rr, p_win, d_sq

### scripts.research.rr_l4_research_execution:_auc  (scripts/research/rr_l4_research_execution.py:82-92)
   82| def _auc(scores: np.ndarray, labels: np.ndarray) -> float:
   83|     labels = labels.astype(int)
   84|     pos = scores[labels == 1]
   85|     neg = scores[labels == 0]
   86|     if len(pos) == 0 or len(neg) == 0:
   87|         return float("nan")
   88|     # Mann-Whitney
   89|     correct = 0.0
   90|     for p in pos:
   91|         correct += np.sum(p > neg) + 0.5 * np.sum(p == neg)
   92|     return float(correct / (len(pos) * len(neg)))
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.rr_l1_freeze_certificate:cmd_assert_signed  scripts/governance/rr_l1_freeze_certificate.py:238  `def cmd_assert_signed(path: Path) -> int:`  - Exit 0 only if consumers may proceed (SIGNED + valid hash + no unset).
- research.provenance:utc_now_iso  src/research/provenance.py:185  `def utc_now_iso() -> str:`  - UTC wall clock as ``YYYY-MM-DDTHH:MM:SSZ`` (manifest ``generated_at`` stamp).
- scripts.governance.rr_l1_freeze_certificate:compute_protocol_hash  scripts/governance/rr_l1_freeze_certificate.py:57  `def compute_protocol_hash(contract: dict) -> str:`
TRIVIAL (omitted, <= 4 lines): _rel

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


============================== PACKET D-0539 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0539 (tier D) - root scripts.research.rr_shadow_value:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _raw_model_outputs -> _corr -> _auc -> _render_md
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-045: The RR-model economic kill-test is INDETERMINATE — apparent OOS discrimination is measured against F-022-contaminated labels

CODE (only these functions are under review; STUBS are context only)
### scripts.research.rr_shadow_value:main  (scripts/research/rr_shadow_value.py:107-207)
  107| def main() -> int:
  108|     os.makedirs(_OUT_DIR, exist_ok=True)
  109|     with open(_DATASET, "r", encoding="utf-8") as f:
  110|         ds = json.load(f)
  111|     X = np.asarray(ds["X"], float)
  112|     y_rr = np.asarray(ds["y_rr"], float)
  113|     y_win = np.asarray(ds["y_win"], int)
  114|     n = len(X)
  115| 
  116|     # Mirror the deployed model's feature treatment: zero the price-anchored columns.
  117|     with open(DEFAULT_MODEL_PATH, "r", encoding="utf-8") as f:
  118|         zero_idx = sorted(int(i) for i in json.load(f).get("zero_indices", []))
  119|     for i in zero_idx:
  120|         X[:, i] = 0.0
  121|     dof = N_FEATURES - len(zero_idx)
  122| 
  123|     # 5-fold CV → OOS predictions aligned to row order.
  124|     rng = np.random.default_rng(_SEED)
  125|     perm = rng.permutation(n)
  126|     folds = np.array_split(perm, _K)
  127|     oos_rr = np.full(n, np.nan); oos_pw = np.full(n, np.nan); oos_dsq = np.full(n, np.nan)
  128|     for k in range(_K):
  129|         test_idx = folds[k]
  130|         train_idx = np.concatenate([folds[j] for j in range(_K) if j != k])
  131|         state = RRPatternTrainer().train(
  132|             X[train_idx].tolist(), y_rr[train_idx].tolist(), y_win[train_idx].tolist()
  133|         )
  134|         rr, pw, dsq = _raw_model_outputs(state, X[test_idx])
  135|         oos_rr[test_idx] = rr; oos_pw[test_idx] = pw; oos_dsq[test_idx] = dsq
  136| 
  137|     # ── Tier 1: statistical discrimination (the kill gate) ──
  138|     rr_corr = _corr(oos_rr, y_rr)
  139|     auc = _auc(oos_pw, y_win)
  140|     brier = float(np.mean((oos_pw - y_win) ** 2))
  141|     shuf = y_win.copy(); rng.shuffle(shuf)
  142|     auc_shuffle = _auc(oos_pw, shuf)
  143|     tier1_survives = not (auc <= _AUC_KILL and abs(rr_corr) < _RRCORR_KILL)
  144| 
  145|     report = {
  146|         "experiment": "rr_shadow_value KILL-TEST",
  147|         "dataset": os.path.relpath(_DATASET, _ROOT),
  148|         "n": int(n), "k_folds": _K, "effective_dof": dof,
  149|         "authority": "RESEARCH_ONLY (§6.5) — KEEP-CANDIDATE at most, never a re-enable",
  150|         "tier1_discrimination": {
  151|             "rr_corr_pred_rr_vs_y_rr": round(rr_corr, 5),
  152|             "auc_p_win_vs_y_win": round(auc, 5),
  153|             "auc_shuffle_control": round(auc_shuffle, 5),
  154|             "brier": round(brier, 5),
  155|             "base_win_rate": round(float(y_win.mean()), 5),
  156|             "kill_rule": f"AUC<={_AUC_KILL} AND |rr_corr|<{_RRCORR_KILL}",
  157|             "survives": bool(tier1_survives),
  158|         },
  159|     }
  160| 
  161|     # ── Tier 0 — LABEL-VALIDITY gate (binding; added after the run surfaced apparent signal) ──
  162|     # y_win/y_rr derive from the trade `outcome`/`rr_achieved` field (rr_dataset_builder.py:125-206),
  163|     # the SAME stream F-022 found only 36.8% self-consistent (SL_HIT on paths that never touch the
  164|     # stop). F-041B is precedent: this exact contamination produced false labels that FLIPPED when
  165|     # re-derived through forward_walk(intrabar_fixed). So ANY Tier 1-3 survival here is discrimination
  166|     # against a CONTAMINATED label, not credible economic evidence. Tiers below are INFORMATIONAL only.
  167|     report["tier0_label_validity"] = {
  168|         "label_source": "trade outcome / rr_achieved (rr_dataset_builder.py:125-206)",
  169|         "contamination_finding": "F-022 (36.8% self-consistent); F-041B precedent (labels flipped on re-derive)",
  170|         "y_rr_degenerate": "every win has y_rr==1.0 → y_rr ≈ y_win, not a continuous RR target",
  171|         "credible": False,
  172|     }
  173| 
  174|     # Tier 1-3 computed for INFORMATION (against contaminated labels — not a verdict).
  175|     dec = max(1, n // 10)
  176|     top = np.argsort(-oos_rr)[:dec]
  177|     rr_top = float(np.mean(y_rr[top])); rr_rand = float(np.mean(y_rr))
  178|     p95 = float(np.nanpercentile(oos_dsq, 95)); keep = oos_dsq <= p95
  179|     report["tier2_selection_INFORMATIONAL"] = {
  180|         "top_decile_mean_y_rr_by_RR": round(rr_top, 5),
  181|         "random_baseline_mean_y_rr": round(rr_rand, 5),
  182|     }
  183|     report["tier3_heavy_tail_INFORMATIONAL"] = {
  184|         "p95_cut": round(p95, 4),
  185|         "auc_within_cut": round(_auc(oos_pw[keep], y_win[keep]), 5),
  186|         "note": "diagnostic only — 'no improvement' does NOT mean 'no signal' (Tier-3 rule bug corrected)",
  187|     }
  188| 
  189|     report["classification"] = "INSUFFICIENT_LABEL_CONTAMINATED"
  190|     report["verdict_reason"] = (
  191|         f"Apparent OOS discrimination (AUC={auc:.4f} vs shuffle {auc_shuffle:.4f}; rr_corr={rr_corr:.4f}; "
  192|         f"top-decile y_rr={rr_top:.4f} vs random {rr_rand:.4f}) SURVIVED Tiers 1-2 — surprising vs the "
  193|         f"F-001/F-002 prior. BUT the labels are F-022-contaminated (see tier0), so this is NOT credible "
  194|         f"economic evidence: the model may be predicting the mislabeling structure, not real outcomes. "
  195|         f"Cannot classify KEEP/RETIRE. REQUIRED next step: re-derive y via forward_walk(intrabar_fixed) "
  196|         f"on the source opportunities+candles (the F-041B remedy) and re-run this kill-test."
  197|     )
  198| 
  199|     with open(os.path.join(_OUT_DIR, "report.json"), "w", encoding="utf-8") as f:
  200|         json.dump(report, f, indent=2)
  201|     md = _render_md(report)
  202|     with open(os.path.join(_OUT_DIR, "report.md"), "w", encoding="utf-8") as f:
  203|         f.write(md)
  204|     print(md)
  205|     print(f"\nArtifact: {os.path.relpath(_OUT_DIR, _ROOT)}/report.json")
  206|     print(f"CLASSIFICATION: {report['classification']}")
  207|     return 0

### scripts.research.rr_shadow_value:_raw_model_outputs  (scripts/research/rr_shadow_value.py:57-75)
   57| def _raw_model_outputs(state: dict, Xtest: np.ndarray):
   58|     """Replicate predict()'s expected_rr / p_win / d_sq math but WITHOUT the confidence-gate short
   59|     circuit (rr_trained.py:351-363,327-334). Measures the model's raw signal."""
   60|     W = np.asarray(state["ridge_w"]); b = float(state["ridge_b"])
   61|     smu = np.asarray(state["scale_mu"]); ssig = np.asarray(state["scale_sigma"])
   62|     cmu = np.asarray(state["conf_mu"]); P = np.asarray(state["conf_P"])
   63|     gC0, gV0, gm0 = (np.asarray(state["gnb_C"][0]), np.asarray(state["gnb_V"][0]), np.asarray(state["gnb_mu"][0]))
   64|     gC1, gV1, gm1 = (np.asarray(state["gnb_C"][1]), np.asarray(state["gnb_V"][1]), np.asarray(state["gnb_mu"][1]))
   65| 
   66|     Xs = (Xtest - smu) / ssig
   67|     exp_rr = np.clip(Xs @ W + b, RR_SCORE_MIN, RR_SCORE_MAX)
   68|     ll0 = (gC0 - 0.5 * gV0 * (Xs - gm0) ** 2).sum(axis=1)
   69|     ll1 = (gC1 - 0.5 * gV1 * (Xs - gm1) ** 2).sum(axis=1)
   70|     mx = np.maximum(ll0, ll1)
   71|     e0 = np.exp(ll0 - mx); e1 = np.exp(ll1 - mx)
   72|     p_win = e1 / (e0 + e1)
   73|     delta = Xs - cmu
   74|     d_sq = np.einsum("ij,jk,ik->i", delta, P, delta)
   75|     return exp_rr, p_win, d_sq

### scripts.research.rr_shadow_value:_auc  (scripts/research/rr_shadow_value.py:78-97)
   78| def _auc(scores: np.ndarray, labels: np.ndarray) -> float:
   79|     """Mann-Whitney AUC (no sklearn dependency). 0.5 = no discrimination."""
   80|     labels = labels.astype(int)
   81|     n_pos = int(labels.sum()); n_neg = int(len(labels) - n_pos)
   82|     if n_pos == 0 or n_neg == 0:
   83|         return float("nan")
   84|     order = np.argsort(scores, kind="mergesort")
   85|     ranks = np.empty(len(scores), float)
   86|     ranks[order] = np.arange(1, len(scores) + 1)
   87|     # average ties
   88|     s = scores[order]
   89|     i = 0
   90|     while i < len(s):
   91|         j = i
   92|         while j + 1 < len(s) and s[j + 1] == s[i]:
   93|             j += 1
   94|         if j > i:
   95|             ranks[order[i:j + 1]] = (i + 1 + j + 1) / 2.0
   96|         i = j + 1
   97|     return (ranks[labels == 1].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)

### scripts.research.rr_shadow_value:_render_md  (scripts/research/rr_shadow_value.py:232-261)
  232| def _render_md(r: dict) -> str:
  233|     t1 = r["tier1_discrimination"]
  234|     L = [
  235|         "# RR Shadow-Value KILL-TEST (Track 4)", "",
  236|         f"**{r['dataset']}**  n={r['n']}  {r['k_folds']}-fold CV  dof={r['effective_dof']}",
  237|         f"Authority: {r['authority']}", "",
  238|         "## Tier 1 — statistical discrimination (kill gate)",
  239|         f"- rr_corr(pred_rr, y_rr) = **{t1['rr_corr_pred_rr_vs_y_rr']}**",
  240|         f"- AUC(p_win, y_win) = **{t1['auc_p_win_vs_y_win']}**  (shuffle control {t1['auc_shuffle_control']})",
  241|         f"- Brier = {t1['brier']}  base win-rate = {t1['base_win_rate']}",
  242|         f"- kill rule: {t1['kill_rule']}  → survives = **{t1['survives']}**", "",
  243|     ]
  244|     if "tier0_label_validity" in r:
  245|         t0 = r["tier0_label_validity"]
  246|         L += ["## Tier 0 — LABEL VALIDITY (binding gate)",
  247|               f"- label source: {t0['label_source']}",
  248|               f"- contamination: {t0['contamination_finding']}",
  249|               f"- {t0['y_rr_degenerate']}",
  250|               f"- credible = **{t0['credible']}**", ""]
  251|     if "tier2_selection_INFORMATIONAL" in r:
  252|         t2 = r["tier2_selection_INFORMATIONAL"]
  253|         L += ["## Tier 2 (INFORMATIONAL — contaminated labels)",
  254|               f"- top-decile mean y_rr by RR = {t2['top_decile_mean_y_rr_by_RR']}  "
  255|               f"random = {t2['random_baseline_mean_y_rr']}", ""]
  256|     if "tier3_heavy_tail_INFORMATIONAL" in r:
  257|         t3 = r["tier3_heavy_tail_INFORMATIONAL"]
  258|         L += ["## Tier 3 (INFORMATIONAL)",
  259|               f"- within P95 cut {t3['p95_cut']}: AUC={t3['auc_within_cut']} — {t3['note']}", ""]
  260|     L += [f"## CLASSIFICATION: **{r['classification']}**", "", r.get("verdict_reason", "")]
  261|     return "\n".join(L)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.rr.rr_trained:RRPatternTrainer.__init__  src/config_layer/rr/rr_trained.py:191  `def __init__(`
- config_layer.rr.rr_trained:RRPatternTrainer.train  src/config_layer/rr/rr_trained.py:203  `def train(`
TRIVIAL (omitted, <= 4 lines): _corr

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


============================== PACKET D-0541 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0541 (tier D) - root scripts.research.run_crt_state_on_mt5_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_ohlcv -> run_feature_pipeline
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_crt_state_on_mt5_xauusd:main  (scripts/research/run_crt_state_on_mt5_xauusd.py:72-317)
   72| def main():
   73|     # Step 1: Load raw MT5 XAUUSD data
   74|     log.info("=" * 60)
   75|     log.info("STEP 1: Loading MT5 XAUUSD M15 OHLCV data")
   76|     log.info("=" * 60)
   77|     df = load_ohlcv(OHLCV_PATH)
   78|     total_raw = len(df)
   79| 
   80|     # Step 2: Run FeaturePipeline
   81|     log.info("")
   82|     log.info("=" * 60)
   83|     log.info("STEP 2: Running FeaturePipeline")
   84|     log.info("=" * 60)
   85|     enriched, vectors = run_feature_pipeline(df)
   86|     total_enriched = len(enriched)
   87| 
   88|     log.info("Raw OHLCV rows: %d", total_raw)
   89|     log.info("Enriched rows (after warmup drop): %d", total_enriched)
   90|     log.info("Dropped (warmup): %d", total_raw - total_enriched)
   91| 
   92|     # HTF phase-lock: build the id timeline over the RAW stream length (matching the engine's
   93|     # own HTFBuilder, which counts from candle 0 of the raw corpus), then slice off the same
   94|     # leading prefix FeaturePipeline.finalize() dropped, so htf_ids[i] lines up 1:1 with
   95|     # enriched.iloc[i]. Without this, the resolver's internal HTF counter restarts at 0 on the
   96|     # post-warmup slice instead of continuing from the engine's actual cycle position.
   97|     _candles_per_htf = int(get_prod_section("backtest")["htf_candles_per_range"])
   98|     _dropped = total_raw - total_enriched
   99|     _full_htf_ids = build_htf_id_timeline(
  100|         total_raw, candles_per_htf=_candles_per_htf, instrument="XAUUSD",
  101|     )
  102|     htf_ids = _full_htf_ids[_dropped:]
  103|     assert len(htf_ids) == total_enriched, (
  104|         f"htf_id timeline length {len(htf_ids)} != enriched row count {total_enriched} — "
  105|         "the warmup drop is not a clean leading prefix."
  106|     )
  107|     log.info("HTF phase-lock: candles_per_htf=%d, first htf_id=%s", _candles_per_htf, htf_ids[0])
  108| 
  109|     # Step 3: Build the resolver supply through the ONE contract-driven adapter.
  110|     # Previously this hand-rolled a dict of `canonical-intersection + retest_flag +
  111|     # displacement_flag` with a silent `if pd.isna(val): val = 0.0` coercion, and
  112|     # omitted rsi_state entirely. Since `resolve()` classifies EVERY supplied key
  113|     # and .update()s over classify()'s output, that made feature_states a function
  114|     # of the caller. resolver_supply sources canonical names from the vector,
  115|     # non-vector `when:` features from the enriched frame, and passes nothing else.
  116|     resolver = CRTStateResolver(instrument="XAUUSD")
  117|     global SUPPLY_STATS
  118|     supply_rows, supply_stats = build_resolver_supply(resolver, enriched, vectors)
  119|     SUPPLY_STATS = supply_stats
  120|     log.info("Supply set: %s (%s)", supply_stats["supply_set_id"],
  121|              supply_stats["supply_fingerprint"][:16])
  122|     log.info("  %d canonical from vector + %s from enriched; nan_policy=%s",
  123|              supply_stats["keys_from_vector"], supply_stats["keys_from_enriched"],
  124|              supply_stats["nan_policy"])
  125| 
  126|     log.info("")
  127|     log.info("=" * 60)
  128|     log.info("STEP 3: Running CRT State Resolver")
  129|     log.info("=" * 60)
  130|     log.info("Total bars to resolve: %d", total_enriched)
  131| 
  132|     state_sequence = []
  133|     resolver.reset_counts()
  134|     resolver.reset_memory()
  135| 
  136|     timestamps = enriched["timestamp"].tolist()
  137|     for i, feat_dict in enumerate(supply_rows):
  138|         state = resolver.resolve(feat_dict, timestamp=timestamps[i], htf_id=htf_ids[i])
  139|         state_sequence.append(state)
  140| 
  141|     counts = resolver.counts
  142|     total_resolved = sum(counts.values())
  143| 
  144|     log.info("Resolved %d bars", total_resolved)
  145|     log.info("State counts:")
  146|     for state, count in sorted(counts.items()):
  147|         pct = count / total_resolved * 100 if total_resolved > 0 else 0
  148|         log.info("  %-20s %8d  (%5.2f%%)", state, count, pct)
  149| 
  150|     # Step 5: Compute transition counts
  151|     transitions = Counter()
  152|     for i in range(1, len(state_sequence)):
  153|         prev = state_sequence[i - 1]
  154|         curr = state_sequence[i]
  155|         if prev != curr:
  156|             transitions[(prev, curr)] += 1
  157| 
  158|     # Step 6: Compute funnel
  159|     log.info("")
  160|     log.info("=" * 60)
  161|     log.info("STEP 4: State Funnel Analysis")
  162|     log.info("=" * 60)
  163| 
  164|     funnel_states = ["RANGE", "SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION", "RESOLUTION"]
  165|     funnel = {}
  166|     for s in funnel_states:
  167|         funnel[s] = counts.get(s, 0)
  168| 
  169|     log.info("Funnel (progression from RANGE to EXECUTION):")
  170|     for i, s in enumerate(funnel_states):
  171|         c = funnel[s]
  172|         pct = c / total_resolved * 100 if total_resolved > 0 else 0
  173|         if i > 0:
  174|             prev_count = funnel[funnel_states[i - 1]]
  175|             retention = c / prev_count * 100 if prev_count > 0 else 0
  176|             log.info("  %-20s %8d  (%5.2f%%)  retention from prev: %5.2f%%",
  177|                      s, c, pct, retention)
  178|         else:
  179|             log.info("  %-20s %8d  (%5.2f%%)", s, c, pct)
  180| 
  181|     # Step 7: Write report
  182|     log.info("")
  183|     log.info("=" * 60)
  184|     log.info("STEP 5: Writing report to %s", REPORT_PATH)
  185|     log.info("=" * 60)
  186| 
  187|     lines = []
  188|     lines.append("# CRT State Resolver — Fresh Run on MT5 XAUUSD M15")
  189|     lines.append("")
  190|     lines.append("> **Generated:** %s" % pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"))
  191|     lines.append("> **Data source:** `%s`" % (ADMISSION.filepath if ADMISSION else OHLCV_PATH))
  192|     if ADMISSION is not None:
  193|         lines.append("> **dataset_id:** `%s` (bound=%s, decision=%s)"
  194|                      % (ADMISSION.dataset_id, ADMISSION.bound, ADMISSION.decision))
  195|         lines.append("> **file_hash:** `%s`" % ADMISSION.file_hash)
  196|         lines.append("> **plausibility:** `%s`" % ADMISSION.plausibility)
  197|     if SUPPLY_STATS:
  198|         lines.append("> **supply_set:** `%s` / `%s` (nan_policy=%s)"
  199|                      % (SUPPLY_STATS["supply_set_id"],
  200|                         SUPPLY_STATS["supply_fingerprint"][:16],
  201|                         SUPPLY_STATS["nan_policy"]))
  202|     lines.append("> **CRT states config:** `configs/formulas/market_crt_states.yaml`")
  203|     lines.append("> **Resolver:** `src/features/crt_state_resolver.py`")
  204|     lines.append("")
  205| 
  206|     # Summary
  207|     lines.append("## Summary")
  208|     lines.append("")
  209|     lines.append("| Metric | Value |")
  210|     lines.append("|--------|-------|")
  211|     lines.append("| Raw OHLCV rows | %d |" % total_raw)
  212|     lines.append("| Enriched rows (after warmup) | %d |" % total_enriched)
  213|     lines.append("| Resolved bars | %d |" % total_resolved)
  214|     lines.append("| State transitions | %d |" % resolver.transition_count)
  215|     lines.append("| Warmup bars dropped | %d |" % (total_raw - total_enriched))
  216|     lines.append("")
  217| 
  218|     # Per-state counts
  219|     lines.append("## Per-State Bar Counts")
  220|     lines.append("")
  221|     lines.append("| State | Count | %% of Total |")
  222|     lines.append("|-------|-------|------------|")
  223|     for state in sorted(counts.keys()):
  224|         c = counts[state]
  225|         pct = c / total_resolved * 100 if total_resolved > 0 else 0
  226|         lines.append("| %s | %d | %.2f%% |" % (state, c, pct))
  227|     lines.append("")
  228| 
  229|     # Funnel
  230|     lines.append("## State Funnel (Progression)")
  231|     lines.append("")
  232|     lines.append("| Step | State | Count | %% of Total | Retention from Prev |")
  233|     lines.append("|------|-------|-------|------------|---------------------|")
  234|     for i, s in enumerate(funnel_states):
  235|         c = funnel[s]
  236|         pct = c / total_resolved * 100 if total_resolved > 0 else 0
  237|         if i > 0:
  238|             prev_count = funnel[funnel_states[i - 1]]
  239|             retention = c / prev_count * 100 if prev_count > 0 else 0
  240|             lines.append("| %d | %s | %d | %.2f%% | %.2f%% |" % (i + 1, s, c, pct, retention))
  241|         else:
  242|             lines.append("| %d | %s | %d | %.2f%% | — |" % (i + 1, s, c, pct))
  243|     lines.append("")
  244| 
  245|     # Key ratios
  246|     lines.append("## Key Ratios")
  247|     lines.append("")
  248|     if funnel["RANGE"] > 0:
  249|         sweep_rate = funnel["SWEEP"] / funnel["RANGE"] * 100
  250|         lines.append("- **SWEEP/RANGE rate**: %.2f%% (%d sweeps per %d range bars)" % (
  251|             sweep_rate, funnel["SWEEP"], funnel["RANGE"]))
  252|     if funnel["SWEEP"] > 0:
  253|         disp_rate = funnel["DISPLACEMENT"] / funnel["SWEEP"] * 100
  254|         lines.append("- **DISPLACEMENT/SWEEP rate**: %.2f%% (%d displacements per %d sweeps)" % (
  255|             disp_rate, funnel["DISPLACEMENT"], funnel["SWEEP"]))
  256|     if funnel["DISPLACEMENT"] > 0:
  257|         exp_rate = funnel["EXPANSION"] / funnel["DISPLACEMENT"] * 100
  258|         lines.append("- **EXPANSION/DISPLACEMENT rate**: %.2f%% (%d expansions per %d displacements)" % (
  259|             exp_rate, funnel["EXPANSION"], funnel["DISPLACEMENT"]))
  260|     if funnel["EXPANSION"] > 0:
  261|         retest_rate = funnel["RETEST"] / funnel["EXPANSION"] * 100
  262|         lines.append("- **RETEST/EXPANSION rate**: %.2f%% (%d retests per %d expansions)" % (
  263|             retest_rate, funnel["RETEST"], funnel["EXPANSION"]))
  264|     if funnel["RETEST"] > 0:
  265|         exec_rate = funnel["EXECUTION"] / funnel["RETEST"] * 100
  266|         lines.append("- **EXECUTION/RETEST rate**: %.2f%% (%d executions per %d retests)" % (
  267|             exec_rate, funnel["EXECUTION"], funnel["RETEST"]))
  268|     lines.append("")
  269| 
  270|     # Top transitions
  271|     lines.append("## Top State Transitions")
  272|     lines.append("")
  273|     lines.append("| From | To | Count |")
  274|     lines.append("|------|----|-------|")
  275|     for (frm, to), cnt in transitions.most_common(20):
  276|         lines.append("| %s | %s | %d |" % (frm, to, cnt))
  277|     lines.append("")
  278| 
  279|     # State sequence sample
  280|     lines.append("## State Sequence (first 50 bars)")
  281|     lines.append("")
  282|     lines.append("```")
  283|     lines.append(" → ".join(state_sequence[:50]))
  284|     lines.append("```")
  285|     lines.append("")
  286| 
  287|     # Feature state distribution
  288|     lines.append("## Feature State Distribution (sample)")
  289|     lines.append("")
  290|     lines.append("The CRT resolver uses these feature states from `market_ontology.yaml`:")
  291|     lines.append("")
  292|     encoder = FeatureStateEncoder(load_ontology())
  293|     for fname in sorted(encoder.stateful_features):
  294|         if fname in enriched.columns:
  295|             vals = enriched[fname].dropna().values[:1000]
  296|             state_counts = Counter()
  297|             for v in vals:
  298|                 try:
  299|                     state = encoder.classify_value(fname, float(v))
  300|                     state_counts[state] += 1
  301|                 except KeyError:
  302|                     pass
  303|             if state_counts:
  304|                 most_common = state_counts.most_common(5)
  305|                 lines.append("- **%s**: %s" % (fname, ", ".join(
  306|                     "%s=%d" % (s, c) for s, c in most_common
  307|                 )))
  308|     lines.append("")
  309| 
  310|     with open(REPORT_PATH, "w", encoding="utf-8") as fh:
  311|         fh.write("\n".join(lines))
  312| 
  313|     log.info("Report written to %s", REPORT_PATH)
  314|     log.info("")
  315|     log.info("=" * 60)
  316|     log.info("DONE")
  317|     log.info("=" * 60)

### scripts.research.run_crt_state_on_mt5_xauusd:load_ohlcv  (scripts/research/run_crt_state_on_mt5_xauusd.py:46-58)
   46| def load_ohlcv(path: str) -> pd.DataFrame:
   47|     # Corpus gate: IDENTITY (bound dataset + verified sha256) then SEQUENCE
   48|     # then PLAUSIBILITY (D-1..D-4), before a single row is parsed. write_report
   49|     # is False because the fingerprint slot is {symbol}_{tf}.json and collides
   50|     # with the forensic data/XAUUSD_M15.csv -- the report is carried in the run
   51|     # artifact instead. A REJECT raises; a WARN proceeds and is recorded.
   52|     global ADMISSION
   53|     ADMISSION = admit_corpus(path, "XAUUSD", write_report=False, log=log)
   54|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   55|     df = _corpus_load(ADMISSION.filepath, sequence_check=False).frame()
   56|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   57|     log.info("Loaded %d OHLCV rows from %s", len(df), path)
   58|     return df

### scripts.research.run_crt_state_on_mt5_xauusd:run_feature_pipeline  (scripts/research/run_crt_state_on_mt5_xauusd.py:61-69)
   61| def run_feature_pipeline(df: pd.DataFrame) -> tuple:
   62|     """Return BOTH halves. `vectors` is the canonical, order-defined surface the
   63|     resolver supply must be sourced from -- returning only `enriched_df` is what
   64|     forced callers to reconstruct the supply by hand, each differently."""
   65|     pipeline = FeaturePipeline(df)
   66|     enriched_df, vectors = pipeline.run()
   67|     log.info("FeaturePipeline produced %d enriched rows (%d-dim vectors)",
   68|              len(enriched_df), vectors.shape[1] if vectors is not None else 0)
   69|     return enriched_df, vectors
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- features.resolver_supply:build_resolver_supply  src/features/resolver_supply.py:248  `def build_resolver_supply(`  - Convenience: plan then build. The single entry point callers should use.
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- features.crt_state_resolver:CRTStateResolver.reset_counts  src/features/crt_state_resolver.py:602  `def reset_counts(self) -> None:`  - Reset per-state counts without clearing memory.
- features.crt_state_resolver:CRTStateResolver.reset_memory  src/features/crt_state_resolver.py:606  `def reset_memory(self) -> None:`  - Reset state memory to initial (RANGE, no pending).
- data_ingestion.corpus_gate:admit_corpus  src/data_ingestion/corpus_gate.py:234  `def admit_corpus(`  - Admit one historical OHLCV corpus, or fail closed.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify_value[2], ?.frame[2]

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


============================== PACKET D-0542 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0542 (tier D) - root scripts.research.run_envelope_shadow_weight0:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _resolve_bundle -> _resolve_dataset
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_envelope_shadow_weight0:main  (scripts/research/run_envelope_shadow_weight0.py:49-118)
   49| def main(argv=None) -> int:
   50|     ap = argparse.ArgumentParser(description=__doc__)
   51|     ap.add_argument("--instrument", default="BNBUSDT")
   52|     ap.add_argument("--bundle-dir", default=None, help="ENV_OFFLINE_TRAIN_V1 run dir")
   53|     ap.add_argument("--dataset", default=None, help="TN_ENV_CLEAN_L2 clean_labels.jsonl")
   54|     ap.add_argument("--max-rows", type=int, default=None)
   55|     ap.add_argument("--out-dir", default=None)
   56|     args = ap.parse_args(argv)
   57| 
   58|     try:
   59|         bundle_dir = _resolve_bundle(args.instrument, args.bundle_dir)
   60|         dataset = _resolve_dataset(args.instrument, args.dataset)
   61|     except FileNotFoundError as exc:
   62|         print(f"[{SHADOW_CHARTER_ID}] ERROR: {exc}")
   63|         return 2
   64| 
   65|     run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   66|     out_dir = (
   67|         Path(args.out_dir)
   68|         if args.out_dir
   69|         else ROOT / "results" / "envelope_shadow" / args.instrument / run_id
   70|     )
   71|     if not out_dir.is_absolute():
   72|         out_dir = ROOT / out_dir
   73| 
   74|     print(f"[{SHADOW_CHARTER_ID}] bundle={bundle_dir}")
   75|     print(f"[{SHADOW_CHARTER_ID}] dataset={dataset}")
   76|     print(f"[{SHADOW_CHARTER_ID}] out={out_dir}")
   77| 
   78|     cfg = ShadowConfig(
   79|         bundle_dir=str(bundle_dir),
   80|         dataset_path=str(dataset),
   81|         out_dir=str(out_dir),
   82|         instrument=args.instrument,
   83|         max_rows=args.max_rows,
   84|     )
   85|     try:
   86|         summary = run_shadow(cfg)
   87|     except Exception as exc:  # noqa: BLE001
   88|         print(f"[{SHADOW_CHARTER_ID}] FAILED: {type(exc).__name__}: {exc}")
   89|         return 1
   90| 
   91|     latest = ROOT / "results" / "envelope_shadow" / args.instrument / "LATEST"
   92|     latest.mkdir(parents=True, exist_ok=True)
   93|     (latest / "pointer.json").write_text(
   94|         json.dumps(
   95|             {
   96|                 "run_id": run_id,
   97|                 "out_dir": str(out_dir),
   98|                 "charter_id": SHADOW_CHARTER_ID,
   99|                 "status": summary["status"],
  100|                 "shadow_path": summary["shadow_path"],
  101|                 "summary_path": str(out_dir / "summary.json"),
  102|             },
  103|             indent=2,
  104|         ),
  105|         encoding="utf-8",
  106|     )
  107| 
  108|     docs = ROOT / "docs" / "analysis" / "envelope-shadow-w0-BNBUSDT.LATEST.md"
  109|     docs.write_text((out_dir / "report.md").read_text(encoding="utf-8"), encoding="utf-8")
  110|     (ROOT / "docs" / "analysis" / "envelope-shadow-w0-BNBUSDT.LATEST.json").write_text(
  111|         json.dumps(summary, indent=2), encoding="utf-8"
  112|     )
  113| 
  114|     print(f"[{SHADOW_CHARTER_ID}] status={summary['status']} n_ok={summary['n_ok']}")
  115|     for k, c in summary["calibration"].items():
  116|         print(f"  {k}: ic={c['spearman_ic_vs_actual']}")
  117|     print(f"[{SHADOW_CHARTER_ID}] wrote {out_dir}")
  118|     return 0 if summary["status"] == "SHADOW_COMPLETE" else 1

### scripts.research.run_envelope_shadow_weight0:_resolve_bundle  (scripts/research/run_envelope_shadow_weight0.py:27-35)
   27| def _resolve_bundle(instrument: str, explicit: str | None) -> Path:
   28|     if explicit:
   29|         p = Path(explicit)
   30|         return p if p.is_absolute() else ROOT / p
   31|     pointer = ROOT / "results" / "envelope_offline" / instrument / "LATEST" / "pointer.json"
   32|     if not pointer.is_file():
   33|         raise FileNotFoundError(f"no offline train LATEST at {pointer}")
   34|     data = json.loads(pointer.read_text(encoding="utf-8"))
   35|     return Path(data["out_dir"])

### scripts.research.run_envelope_shadow_weight0:_resolve_dataset  (scripts/research/run_envelope_shadow_weight0.py:38-46)
   38| def _resolve_dataset(instrument: str, explicit: str | None) -> Path:
   39|     if explicit:
   40|         p = Path(explicit)
   41|         return p if p.is_absolute() else ROOT / p
   42|     pointer = ROOT / "results" / "clean_labels" / instrument / "LATEST" / "pointer.json"
   43|     if not pointer.is_file():
   44|         raise FileNotFoundError(f"no clean-label LATEST at {pointer}")
   45|     data = json.loads(pointer.read_text(encoding="utf-8"))
   46|     return Path(data["paths"]["dataset"])
STUBS (callees outside this flow - signature + first docstring line only)
- research.envelope_offline.shadow:run_shadow  src/research/envelope_offline/shadow.py:192  `def run_shadow(cfg: ShadowConfig) -> dict[str, Any]:`  - Write shadow.jsonl + summary.json. Returns summary dict.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.envelope_offline.shadow.ShadowConfig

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


============================== PACKET D-0544 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0544 (tier D) - root scripts.research.run_h_g001_001_sweep_veto:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _qualify_one -> _goal_metrics_for_validator [i] -> _decide [i] -> _write_goal_report_md [i] -> _write_promotion_decision [i]
- Called from: scripts.research.run_h_g001_001_sweep_veto:run

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_h_g001_001_sweep_veto:_qualify_one  (scripts/research/run_h_g001_001_sweep_veto.py:205-242)
  205| def _qualify_one(
  206|     runner: HypothesisRunner,
  207|     hyp_name: str,
  208|     csv_map: dict,
  209|     qcfg: QualConfig,
  210|     cost: CostModel,
  211|     control_names: list[str],
  212| ) -> dict:
  213|     agg = EdgeAggregator()
  214|     candidates = [hyp_name]
  215|     per_by_hyp = {
  216|         name: runner.collect(name, csv_map) for name in candidates + control_names
  217|     }
  218|     win_name, win_rrs, win_exp = "none", [], float("-inf")
  219|     for name in sorted(control_names):
  220|         outs = per_by_hyp[name].get(INSTRUMENT, [])
  221|         rrs = _net_rrs(outs, cost)
  222|         rep = agg.aggregate(name, [INSTRUMENT], outs, cost_model=cost)
  223|         if rep.expectancy_rr > win_exp:
  224|             win_name, win_rrs, win_exp = name, rrs, rep.expectancy_rr
  225|     if win_exp == float("-inf"):
  226|         win_name, win_rrs, win_exp = "none", [], 0.0
  227| 
  228|     outs = per_by_hyp[hyp_name].get(INSTRUMENT, [])
  229|     report = agg.aggregate(hyp_name, [INSTRUMENT], outs, cost_model=cost)
  230|     st = evaluate_pre_bh(
  231|         report, {INSTRUMENT: outs}, win_name, win_rrs, win_exp, qcfg, cost
  232|     )
  233|     bh_inputs = {hyp_name: st.p_value} if st.passed_1_to_6 else {}
  234|     bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  235|     final = dataclasses.asdict(finalize(st, bh_survivors, qcfg))
  236|     return {
  237|         "edge_report": dataclasses.asdict(report),
  238|         "qualification": final,
  239|         "winning_control": win_name,
  240|         "winning_control_exp": round(win_exp, 6),
  241|         "n_outcomes": len(outs),
  242|     }

### scripts.research.run_h_g001_001_sweep_veto:_goal_metrics_for_validator  (scripts/research/run_h_g001_001_sweep_veto.py:186-194)
  186| def _goal_metrics_for_validator(m: dict) -> dict:
  187|     # GoalValidator expects max_drawdown_pct; we have max_drawdown_rr — SKIP if not comparable.
  188|     return {
  189|         "trades_per_month": m["trades_per_month"],
  190|         "win_rate": m["win_rate"],
  191|         "expectancy_r": m["expectancy_rr"],
  192|         "avg_rr": m["expectancy_rr"],  # net mean R as proxy for avg_rr when available
  193|         # max_drawdown_pct intentionally omitted → SKIP (units differ from R-drawdown)
  194|     }

### scripts.research.run_h_g001_001_sweep_veto:_decide  (scripts/research/run_h_g001_001_sweep_veto.py:493-549)
  493| def _decide(base_m, treat_m, delta, base_q, treat_q) -> tuple[str, str]:
  494|     """Apply pre-registered decision rule (economic, not semantic)."""
  495|     bq = base_q["qualification"].get("verdict", "")
  496|     tq = treat_q["qualification"].get("verdict", "")
  497|     de = delta["expectancy_rr"]
  498|     dn = delta["n"]
  499| 
  500|     # Insufficient sample either arm
  501|     if treat_m["n"] < 30 and base_m["n"] < 30:
  502|         return (
  503|             "REJECT_INSUFFICIENT",
  504|             f"Both arms underpowered (baseline n={base_m['n']}, treatment n={treat_m['n']}; "
  505|             f"min_samples=30). No ΔG001 claim.",
  506|         )
  507|     if treat_m["n"] < 30:
  508|         return (
  509|             "REJECT_INSUFFICIENT",
  510|             f"Treatment n={treat_m['n']} < 30 after veto (baseline n={base_m['n']}). "
  511|             f"Cannot claim positive ΔG001.",
  512|         )
  513| 
  514|     # Strict: positive expectancy delta and non-negative PF direction
  515|     if de is not None and de > 0:
  516|         # still require treatment not clearly worse on PF if both finite
  517|         pf_b, pf_t = base_m["profit_factor"], treat_m["profit_factor"]
  518|         pf_ok = True
  519|         if isinstance(pf_b, (int, float)) and isinstance(pf_t, (int, float)):
  520|             if pf_b == pf_b and pf_t == pf_t:  # not NaN
  521|                 if pf_t < pf_b and pf_t < 1.0:
  522|                     pf_ok = False
  523|         if pf_ok and treat_m["expectancy_rr"] > 0:
  524|             return (
  525|                 "QUALIFY_CANDIDATE",
  526|                 f"Treatment expectancy_rr={treat_m['expectancy_rr']:+.4f} "
  527|                 f"(Δ={de:+.4f} vs baseline {base_m['expectancy_rr']:+.4f}); "
  528|                 f"n={treat_m['n']} (Δn={dn}). M4 verdicts baseline={bq} treatment={tq}. "
  529|                 f"Remain in qualification only — corpus still non-promotable; "
  530|                 f"no production authority granted.",
  531|             )
  532|         return (
  533|             "REJECT",
  534|             f"Positive ΔE={de:+.4f} but treatment still non-useful "
  535|             f"(E={treat_m['expectancy_rr']:+.4f}, PF={treat_m['profit_factor']}).",
  536|         )
  537| 
  538|     if de is not None and de == 0 and dn == 0:
  539|         return (
  540|             "REJECT_NEUTRAL",
  541|             "Veto removed zero entries or outcomes identical — no consumer effect measured.",
  542|         )
  543| 
  544|     return (
  545|         "REJECT",
  546|         f"Δexpectancy_rr={de} (not > 0). Treatment E={treat_m['expectancy_rr']:+.4f}, "
  547|         f"baseline E={base_m['expectancy_rr']:+.4f}, Δn={dn}. "
  548|         f"Hypothesis rejected; consumer stays information-only.",
  549|     )

### scripts.research.run_h_g001_001_sweep_veto:_write_goal_report_md  (scripts/research/run_h_g001_001_sweep_veto.py:552-619)
  552| def _write_goal_report_md(path: Path, base: dict, treat: dict, delta: dict) -> None:
  553|     bm, tm = base["metrics"], treat["metrics"]
  554|     research_id = base.get("research_id", RESEARCH_ID)
  555|     lines = [
  556|         f"# {research_id} Goal Report",
  557|         "",
  558|         f"Generated: `{base.get('generated_at_utc')}`",
  559|         "",
  560|         "## Corpus / standard",
  561|         "",
  562|         f"- Instrument: **{base['instrument']}** M15",
  563|         f"- Corpus: `{base['corpus_path']}` ({base['corpus_status']})",
  564|         f"- Span: **{base['corpus_span_months']}** months",
  565|         f"- Exit: `{base.get('exit_model')}` · cost **{base.get('round_trip_bps')}** bps",
  566|         f"- Lens: `{base.get('validation_lens')}` (BACKTEST_ENGINE_GATE={base.get('backtest_engine_gate')!r})",
  567|         f"- Prod version: `{base['prod_version']}`",
  568|         "",
  569|         "## Metrics (net of costs)",
  570|         "",
  571|         "| Metric | Baseline | Treatment | Δ (T−B) |",
  572|         "|---|---:|---:|---:|",
  573|         f"| Trade count (n) | {bm['n']} | {tm['n']} | {delta['n']} |",
  574|         f"| Trades / month | {bm['trades_per_month']} | {tm['trades_per_month']} | {delta['trades_per_month']} |",
  575|         f"| Win rate | {bm['win_rate']} | {tm['win_rate']} | {delta['win_rate']} |",
  576|         f"| Profit factor | {bm['profit_factor']} | {tm['profit_factor']} | {delta['profit_factor']} |",
  577|         f"| Expectancy (R net) | {bm['expectancy_rr']} | {tm['expectancy_rr']} | {delta['expectancy_rr']} |",
  578|         f"| Max DD (R) | {bm['max_drawdown_rr']} | {tm['max_drawdown_rr']} | {delta['max_drawdown_rr']} |",
  579|         "",
  580|         f"Veto removed **{treat.get('n_vetoed', 0)}** / {treat.get('n_entries_harvested', 0)} "
  581|         f"entries (rate={treat.get('veto_rate')}).",
  582|         "",
  583|         "## G001 GoalValidator (measure-only)",
  584|         "",
  585|         f"### Baseline decision: **{base['goal_report'].get('decision')}** "
  586|         f"(enabled={base['goal_report'].get('enabled')}, "
  587|         f"enforced={base['goal_report'].get('enforced')})",
  588|         "",
  589|     ]
  590|     for c in base["goal_report"].get("criteria") or []:
  591|         lines.append(
  592|             f"- `{c.get('name')}`: {c.get('status')} "
  593|             f"(actual={c.get('actual')}, target={c.get('target')}, gap={c.get('gap')})"
  594|         )
  595|     lines += [
  596|         "",
  597|         f"### Treatment decision: **{treat['goal_report'].get('decision')}**",
  598|         "",
  599|     ]
  600|     for c in treat["goal_report"].get("criteria") or []:
  601|         lines.append(
  602|             f"- `{c.get('name')}`: {c.get('status')} "
  603|             f"(actual={c.get('actual')}, target={c.get('target')}, gap={c.get('gap')})"
  604|         )
  605|     lines += [
  606|         "",
  607|         "## M4 qualification verdicts",
  608|         "",
  609|         f"- Baseline: `{base['qualification'].get('verdict')}`",
  610|         f"- Treatment: `{treat['qualification'].get('verdict')}`",
  611|         "",
  612|         "## Interpretation guard",
  613|         "",
  614|         "Semantic correctness of FM-058 is **not** re-tested here.",
  615|         "This report answers economic usefulness vs G001 only.",
  616|         "Corpus remains non-promotable for live authority.",
  617|         "",
  618|     ]
  619|     path.write_text("\n".join(lines), encoding="utf-8")

### scripts.research.run_h_g001_001_sweep_veto:_write_promotion_decision  (scripts/research/run_h_g001_001_sweep_veto.py:622-670)
  622| def _write_promotion_decision(
  623|     path: Path, decision: str, reason: str, base: dict, treat: dict, delta: dict
  624| ) -> None:
  625|     advance = decision == "QUALIFY_CANDIDATE"
  626|     research_id = base.get("research_id", RESEARCH_ID)
  627|     lines = [
  628|         f"# {research_id} Promotion Decision",
  629|         "",
  630|         f"**Decision:** `{decision}`",
  631|         "",
  632|         f"**Authority ladder:** "
  633|         + ("remain in qualification (still level 0 until revalidation + corpus authority)"
  634|            if advance
  635|            else "INFORMATION_ONLY (level 0) — no advancement"),
  636|         "",
  637|         "## Reason",
  638|         "",
  639|         reason,
  640|         "",
  641|         "## Pre-registered rule applied",
  642|         "",
  643|         "- Positive useful Δexpectancy and treatment E>0 → QUALIFY_CANDIDATE (research only)",
  644|         "- Neutral / negative / underpowered → REJECT*",
  645|         "- **Never** edit ontology, FM math, or promote production config from this run",
  646|         "",
  647|         "## Numbers (summary)",
  648|         "",
  649|         f"| | Baseline | Treatment |",
  650|         f"|---|---:|---:|",
  651|         f"| n | {base['metrics']['n']} | {treat['metrics']['n']} |",
  652|         f"| E (R) | {base['metrics']['expectancy_rr']} | {treat['metrics']['expectancy_rr']} |",
  653|         f"| PF | {base['metrics']['profit_factor']} | {treat['metrics']['profit_factor']} |",
  654|         f"| WR | {base['metrics']['win_rate']} | {treat['metrics']['win_rate']} |",
  655|         f"| ΔE | | {delta['expectancy_rr']} |",
  656|         "",
  657|         "## Production influence",
  658|         "",
  659|         "- **Liquidity sweep veto on CRT spine:** "
  660|         + ("may remain a *research qualification candidate* only"
  661|            if advance
  662|            else "**not** authorized for production wiring"),
  663|         "- **ACTIVE_VERSION / v2_multi_2026_04:** unchanged",
  664|         "- **G001 consumer ledger:** update economic_status from this evidence; "
  665|         "do not set ladder≥1 without MEASURED_POSITIVE package + human sign-off",
  666|         "",
  667|         f"Corpus note: {base.get('authority_note', '')}",
  668|         "",
  669|     ]
  670|     path.write_text("\n".join(lines), encoding="utf-8")
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], research.measurement.metrics.EdgeAggregator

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


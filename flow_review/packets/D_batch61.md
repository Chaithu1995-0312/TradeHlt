EPIC-86 TIER D batch 61 (wave D1): 5 flows, ~1023 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0608 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0608 (tier D) - root scripts.research.xauusd_price_cost_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_units_ledger -> _stats -> _sha -> case_walk -> _render_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_price_cost_trace:main  (scripts/research/xauusd_price_cost_trace.py:211-355)
  211| def main() -> int:
  212|     units_path = ROOT / "results/gaussian_xauusd_econ/units_LATEST.jsonl"
  213|     ledger_path = ROOT / "results/gaussian_xauusd_econ/ledger_LATEST.jsonl"
  214|     out_dir = ROOT / "results/gaussian_xauusd_econ/price_cost_trace"
  215|     out_dir.mkdir(parents=True, exist_ok=True)
  216| 
  217|     if not units_path.exists() or not ledger_path.exists():
  218|         print("ERROR: need E0 units + E1 ledger", file=sys.stderr)
  219|         return 2
  220| 
  221|     _, rows = load_units_ledger(units_path, ledger_path)
  222|     print(f"n_rows_with_geometry={len(rows)} (train LABEL_ACCEPTED)")
  223| 
  224|     tp = [r for r in rows if r["exit_reason"] == "TP_HIT"]
  225|     sl = [r for r in rows if r["exit_reason"] == "SL_HIT"]
  226| 
  227|     summary = {
  228|         "title": "XAUUSD price movement vs cost ledger trace",
  229|         "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  230|         "authority": "RESEARCH_ONLY — geometry/cost decomposition; not economic promote",
  231|         "n_units": len(rows),
  232|         "exit_counts": dict(Counter(r["exit_reason"] for r in rows)),
  233|         "price": {
  234|             "risk_distance_usd": _stats([r["risk_distance_usd"] for r in rows]),
  235|             "price_move_usd": _stats([r["price_move_usd"] for r in rows]),
  236|             "gross_rr": _stats([r["gross_rr"] for r in rows]),
  237|         },
  238|         "cost_r": {
  239|             "flat_12bps": {
  240|                 **_stats([r["cost_r_12bps"] for r in rows]),
  241|                 "frac_gt_1": float(np.mean([r["cost_r_12bps"] > 1 for r in rows])),
  242|             },
  243|             "usd_0p20": {
  244|                 **_stats([r["cost_r_usd0p20"] for r in rows]),
  245|                 "frac_gt_1": float(np.mean([r["cost_r_usd0p20"] > 1 for r in rows])),
  246|             },
  247|             "usd_0p40_v1_primary": {
  248|                 **_stats([r["cost_r_usd0p40"] for r in rows]),
  249|                 "frac_gt_1": float(np.mean([r["cost_r_usd0p40"] > 1 for r in rows])),
  250|             },
  251|             "usd_0p80": {
  252|                 **_stats([r["cost_r_usd0p80"] for r in rows]),
  253|                 "frac_gt_1": float(np.mean([r["cost_r_usd0p80"] > 1 for r in rows])),
  254|             },
  255|         },
  256|         "net_r": {
  257|             "v0_12bps": _stats([r["net_r_12bps"] for r in rows]),
  258|             "v1_usd0p40": _stats([r["net_r_usd0p40"] for r in rows]),
  259|         },
  260|         "tp_hit": {
  261|             "n": len(tp),
  262|             "mean_price_move_usd": float(np.mean([r["price_move_usd"] for r in tp]))
  263|             if tp
  264|             else None,
  265|             "frac_net_neg_12bps": float(np.mean([r["net_r_12bps"] < 0 for r in tp]))
  266|             if tp
  267|             else None,
  268|             "frac_net_neg_usd0p40": float(np.mean([r["net_r_usd0p40"] < 0 for r in tp]))
  269|             if tp
  270|             else None,
  271|         },
  272|         "sl_hit": {
  273|             "n": len(sl),
  274|             "mean_price_move_usd": float(np.mean([r["price_move_usd"] for r in sl]))
  275|             if sl
  276|             else None,
  277|         },
  278|         "identity": {
  279|             "ledger_net_matches_12bps_recompute": bool(
  280|                 np.allclose(
  281|                     [r["ledger_net_rr_v0"] for r in rows],
  282|                     [r["net_r_12bps"] for r in rows],
  283|                     rtol=0,
  284|                     atol=1e-9,
  285|                 )
  286|             )
  287|         },
  288|         "protocol_v1_sha256": protocol_sha256(),
  289|         "inputs": {
  290|             "units": str(units_path).replace("\\", "/"),
  291|             "units_sha256": _sha(units_path),
  292|             "ledger": str(ledger_path).replace("\\", "/"),
  293|             "ledger_sha256": _sha(ledger_path),
  294|         },
  295|     }
  296| 
  297|     # Case studies: worst 12bps TP, median TP, one SL
  298|     worst_tp = min(tp, key=lambda r: r["net_r_12bps"]) if tp else None
  299|     mid_tp = sorted(tp, key=lambda r: r["atr_abs"])[len(tp) // 2] if tp else None
  300|     one_sl = sl[0] if sl else None
  301|     cases = []
  302|     for label, r in (
  303|         ("worst_tp_under_12bps", worst_tp),
  304|         ("median_atr_tp", mid_tp),
  305|         ("example_sl", one_sl),
  306|     ):
  307|         if r is None:
  308|             continue
  309|         walk = case_walk(r["timestamp"], r["direction"], r["entry"], r["atr_abs"])
  310|         walk["case_id"] = label
  311|         cases.append(walk)
  312| 
  313|     summary = {**summary, "case_studies": cases}
  314| 
  315|     # Write cost ledger CSV/JSONL
  316|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  317|     cost_jsonl = out_dir / f"cost_ledger_{ts}.jsonl"
  318|     with cost_jsonl.open("w", encoding="utf-8") as f:
  319|         for r in rows:
  320|             f.write(json.dumps(r) + "\n")
  321|     latest = out_dir / "cost_ledger_LATEST.jsonl"
  322|     latest.write_text(cost_jsonl.read_text(encoding="utf-8"), encoding="utf-8")
  323| 
  324|     # CSV for spreadsheet
  325|     cost_csv = out_dir / f"cost_ledger_{ts}.csv"
  326|     pd.DataFrame(rows).to_csv(cost_csv, index=False)
  327| 
  328|     man_path = out_dir / f"price_cost_trace_manifest_{ts}.json"
  329|     latest_man = out_dir / "price_cost_trace_LATEST.json"
  330|     summary["outputs"] = {
  331|         "cost_ledger_jsonl": str(cost_jsonl).replace("\\", "/"),
  332|         "cost_ledger_csv": str(cost_csv).replace("\\", "/"),
  333|         "cost_ledger_sha256": _sha(cost_jsonl),
  334|     }
  335|     for p in (man_path, latest_man):
  336|         p.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
  337| 
  338|     # Human markdown report
  339|     md = out_dir / "PRICE_COST_TRACE.md"
  340|     md.write_text(_render_md(summary, cases), encoding="utf-8")
  341| 
  342|     print("--- PRICE / COST TRACE DONE ---")
  343|     print(f"n={len(rows)} TP={len(tp)} SL={len(sl)}")
  344|     print(
  345|         f"mean gross_R={summary['price']['gross_rr']['mean']:.4f} "
  346|         f"mean net_12bps={summary['net_r']['v0_12bps']['mean']:.4f} "
  347|         f"mean net_usd0.40={summary['net_r']['v1_usd0p40']['mean']:.4f}"
  348|     )
  349|     print(
  350|         f"TP frac net<0: 12bps={summary['tp_hit']['frac_net_neg_12bps']:.3f} "
  351|         f"usd0.40={summary['tp_hit']['frac_net_neg_usd0p40']:.3f}"
  352|     )
  353|     print(f"ledger: {cost_jsonl}")
  354|     print(f"report: {md}")
  355|     return 0

### scripts.research.xauusd_price_cost_trace:load_units_ledger  (scripts/research/xauusd_price_cost_trace.py:65-125)
   65| def load_units_ledger(
   66|     units_path: Path, ledger_path: Path
   67| ) -> tuple[list[dict], list[dict]]:
   68|     units = {}
   69|     for line in units_path.open(encoding="utf-8"):
   70|         u = json.loads(line)
   71|         units[(u["timestamp"], u["direction"])] = u
   72|     rows = []
   73|     for line in ledger_path.open(encoding="utf-8"):
   74|         r = json.loads(line)
   75|         u = units.get((r["timestamp"], r["direction"]), {})
   76|         entry = u.get("train_entry")
   77|         atr = u.get("train_atr_abs")
   78|         if entry is None or atr is None or float(atr) <= 0:
   79|             continue  # OOS without train geometry skipped for decomp
   80|         entry = float(entry)
   81|         atr = float(atr)
   82|         sl = float(u.get("train_sl_atr_mult") or 1.0)
   83|         tp = float(u.get("train_tp_atr_mult") or 1.0)
   84|         risk = sl * atr
   85|         gross = float(r["gross_rr"])
   86|         direction = r["direction"]
   87|         if direction == "long":
   88|             sl_px, tp_px = entry - risk, entry + risk
   89|         else:
   90|             sl_px, tp_px = entry + risk, entry - risk
   91|         c12 = cost_r_flat_bps(entry, atr, sl_atr_mult=sl, round_trip_bps=12.0)
   92|         c20 = cost_r_fixed_usd(entry, atr, sl_atr_mult=sl, usd_round_trip=0.20)
   93|         c40 = cost_r_fixed_usd(entry, atr, sl_atr_mult=sl, usd_round_trip=0.40)
   94|         c80 = cost_r_fixed_usd(entry, atr, sl_atr_mult=sl, usd_round_trip=0.80)
   95|         rows.append(
   96|             {
   97|                 "timestamp": r["timestamp"],
   98|                 "split": r["split"],
   99|                 "direction": direction,
  100|                 "exit_reason": r.get("exit_reason"),
  101|                 "score": r.get("score"),
  102|                 "bar_index": r.get("bar_index"),
  103|                 "entry": entry,
  104|                 "atr_abs": atr,
  105|                 "sl_atr_mult": sl,
  106|                 "tp_atr_mult": tp,
  107|                 "risk_distance_usd": risk,
  108|                 "sl_price": sl_px,
  109|                 "tp_price": tp_px,
  110|                 "gross_rr": gross,
  111|                 "price_move_usd": gross * risk,
  112|                 "cost_usd_12bps": (12.0 / 10_000.0) * entry,
  113|                 "cost_usd_fixed_0p40": 0.40,
  114|                 "cost_r_12bps": c12,
  115|                 "cost_r_usd0p20": c20,
  116|                 "cost_r_usd0p40": c40,
  117|                 "cost_r_usd0p80": c80,
  118|                 "net_r_12bps": gross - c12,
  119|                 "net_r_usd0p20": gross - c20,
  120|                 "net_r_usd0p40": gross - c40,
  121|                 "net_r_usd0p80": gross - c80,
  122|                 "ledger_net_rr_v0": float(r["net_rr"]),
  123|             }
  124|         )
  125|     return list(units.values()), rows

### scripts.research.xauusd_price_cost_trace:_stats  (scripts/research/xauusd_price_cost_trace.py:50-62)
   50| def _stats(xs: list[float]) -> dict:
   51|     a = np.asarray(xs, dtype=float)
   52|     if a.size == 0:
   53|         return {"n": 0}
   54|     return {
   55|         "n": int(a.size),
   56|         "mean": float(a.mean()),
   57|         "p50": float(np.median(a)),
   58|         "p10": float(np.percentile(a, 10)),
   59|         "p90": float(np.percentile(a, 90)),
   60|         "min": float(a.min()),
   61|         "max": float(a.max()),
   62|     }

### scripts.research.xauusd_price_cost_trace:_sha  (scripts/research/xauusd_price_cost_trace.py:42-47)
   42| def _sha(p: Path) -> str:
   43|     import hashlib
   44| 
   45|     h = hashlib.sha256()
   46|     h.update(p.read_bytes())
   47|     return h.hexdigest()

### scripts.research.xauusd_price_cost_trace:case_walk  (scripts/research/xauusd_price_cost_trace.py:128-208)
  128| def case_walk(ts: str, direction: str, entry: float, atr: float) -> dict:
  129|     from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
  130|     from research.contracts import Signal
  131|     from research.measurement.forward_walk import forward_walk
  132| 
  133|     path = guard_xauusd_csv_path("data/mt5/XAUUSD_M15.csv", "XAUUSD")
  134|     df = pd.read_csv(path)
  135|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  136|     ts_p = pd.Timestamp(ts)
  137|     matches = df.index[df["timestamp"] == ts_p].tolist()
  138|     if not matches:
  139|         return {"error": f"ts not found {ts}"}
  140|     idx = int(matches[0])
  141| 
  142|     class Bar:
  143|         def __init__(self, i: int, row: Any):
  144|             self.index = i
  145|             self.timestamp = row["timestamp"].to_pydatetime()
  146|             self.open = float(row["open"])
  147|             self.high = float(row["high"])
  148|             self.low = float(row["low"])
  149|             self.close = float(row["close"])
  150| 
  151|     bars = [Bar(i, df.iloc[i]) for i in range(len(df))]
  152|     risk = atr
  153|     if direction == "long":
  154|         sl_px, tp_px = entry - risk, entry + risk
  155|     else:
  156|         sl_px, tp_px = entry + risk, entry - risk
  157|     sig = Signal(
  158|         instrument="XAUUSD",
  159|         timestamp=bars[idx].timestamp,
  160|         entry_index=idx,
  161|         direction=direction,
  162|         entry=entry,
  163|         sl_atr_mult=1.0,
  164|         tp_atr_mult=1.0,
  165|         atr=atr,
  166|         meta={},
  167|     )
  168|     out = forward_walk(
  169|         sig, bars[idx + 1 :], max_forward=40, exit_model="intrabar_fixed"
  170|     )
  171|     path_bars = []
  172|     for j, b in enumerate(bars[idx + 1 : idx + 1 + max(out.duration_candles, 1)]):
  173|         path_bars.append(
  174|             {
  175|                 "offset": j + 1,
  176|                 "timestamp": str(b.timestamp),
  177|                 "open": b.open,
  178|                 "high": b.high,
  179|                 "low": b.low,
  180|                 "close": b.close,
  181|             }
  182|         )
  183|         if j + 1 >= out.duration_candles:
  184|             break
  185|     c12 = cost_r_flat_bps(entry, atr, sl_atr_mult=1.0, round_trip_bps=12.0)
  186|     c40 = cost_r_fixed_usd(entry, atr, sl_atr_mult=1.0, usd_round_trip=0.40)
  187|     return {
  188|         "timestamp": ts,
  189|         "direction": direction,
  190|         "entry": entry,
  191|         "atr_abs": atr,
  192|         "risk_distance_usd": risk,
  193|         "sl_price": sl_px,
  194|         "tp_price": tp_px,
  195|         "outcome": out.outcome,
  196|         "gross_rr": out.rr_achieved,
  197|         "duration_candles": out.duration_candles,
  198|         "mfe_usd": out.mfe,
  199|         "mae_usd": out.mae,
  200|         "price_move_usd": out.rr_achieved * risk,
  201|         "cost_usd_12bps": (12.0 / 10_000.0) * entry,
  202|         "cost_usd_fixed_0p40": 0.40,
  203|         "cost_r_12bps": c12,
  204|         "cost_r_usd0p40": c40,
  205|         "net_r_12bps": out.rr_achieved - c12,
  206|         "net_r_usd0p40": out.rr_achieved - c40,
  207|         "path": path_bars,
  208|     }

### scripts.research.xauusd_price_cost_trace:_render_md  (scripts/research/xauusd_price_cost_trace.py:358-457)
  358| def _render_md(summary: dict, cases: list[dict]) -> str:
  359|     lines = [
  360|         "# XAUUSD — Price movement & cost ledger trace",
  361|         "",
  362|         f"**Generated:** {summary['timestamp_utc']}",
  363|         f"**Authority:** {summary['authority']}",
  364|         "",
  365|         "## Identity chain",
  366|         "",
  367|         "```text",
  368|         "entry @ close",
  369|         "  → SL/TP = entry ± 1·ATR  (risk_distance = ATR)",
  370|         "  → forward_walk(intrabar_fixed): first touch SL or TP",
  371|         "  → gross_R ∈ {+1, −1} typically (fixed 1R geometry)",
  372|         "  → price_move_usd = gross_R × risk_distance",
  373|         "  → cost_R = cost_usd / risk_distance",
  374|         "  → net_R = gross_R − cost_R",
  375|         "```",
  376|         "",
  377|         "## Population (train LABEL_ACCEPTED with geometry)",
  378|         "",
  379|         f"- n = **{summary['n_units']}**",
  380|         f"- exits = `{summary['exit_counts']}`",
  381|         "",
  382|         "### Price",
  383|         "",
  384|         f"- risk_distance (USD): mean **{summary['price']['risk_distance_usd']['mean']:.3f}**, "
  385|         f"p50 **{summary['price']['risk_distance_usd']['p50']:.3f}**",
  386|         f"- price_move_usd: mean **{summary['price']['price_move_usd']['mean']:.3f}**",
  387|         f"- gross_R: mean **{summary['price']['gross_rr']['mean']:.4f}** "
  388|         f"(p50 {summary['price']['gross_rr']['p50']})",
  389|         "",
  390|         "### Cost in R units",
  391|         "",
  392|         "| Model | mean cost_R | p50 | frac cost_R>1 |",
  393|         "|---|---:|---:|---:|",
  394|     ]
  395|     for key, label in (
  396|         ("flat_12bps", "v0 flat 12 bps"),
  397|         ("usd_0p40_v1_primary", "v1 fixed $0.40 RT"),
  398|         ("usd_0p20", "sens $0.20 RT"),
  399|         ("usd_0p80", "sens $0.80 RT"),
  400|     ):
  401|         c = summary["cost_r"][key]
  402|         lines.append(
  403|             f"| {label} | {c['mean']:.4f} | {c['p50']:.4f} | {c['frac_gt_1']:.1%} |"
  404|         )
  405|     lines += [
  406|         "",
  407|         "### Net R",
  408|         "",
  409|         f"- **v0 (12 bps):** mean **{summary['net_r']['v0_12bps']['mean']:.4f}**",
  410|         f"- **v1 ($0.40):** mean **{summary['net_r']['v1_usd0p40']['mean']:.4f}**",
  411|         "",
  412|         "### TP_HIT paths",
  413|         "",
  414|         f"- n = {summary['tp_hit']['n']}",
  415|         f"- mean favorable price move ≈ **{summary['tp_hit']['mean_price_move_usd']:.3f} USD**",
  416|         f"- fraction still net-negative under 12 bps: "
  417|         f"**{summary['tp_hit']['frac_net_neg_12bps']:.1%}**",
  418|         f"- fraction net-negative under $0.40: "
  419|         f"**{summary['tp_hit']['frac_net_neg_usd0p40']:.1%}**",
  420|         "",
  421|         "## Case studies (price path)",
  422|         "",
  423|     ]
  424|     for c in cases:
  425|         lines += [
  426|             f"### {c.get('case_id', 'case')}: {c['timestamp']} {c['direction']}",
  427|             "",
  428|             f"- entry **{c['entry']:.2f}** · ATR **{c['atr_abs']:.4f}** · "
  429|             f"SL **{c['sl_price']:.2f}** · TP **{c['tp_price']:.2f}**",
  430|             f"- outcome **{c['outcome']}** in **{c['duration_candles']}** bars · "
  431|             f"gross_R **{c['gross_rr']}** · price_move **{c['price_move_usd']:.4f} USD**",
  432|             f"- cost USD: 12bps=**{c['cost_usd_12bps']:.4f}** vs fixed=**0.40**",
  433|             f"- cost_R: 12bps=**{c['cost_r_12bps']:.4f}** · $0.40=**{c['cost_r_usd0p40']:.4f}**",
  434|             f"- net_R: 12bps=**{c['net_r_12bps']:.4f}** · $0.40=**{c['net_r_usd0p40']:.4f}**",
  435|             "",
  436|             "| +bar | timestamp | O | H | L | C |",
  437|             "|---:|---|---:|---:|---:|---:|",
  438|         ]
  439|         for b in c.get("path") or []:
  440|             lines.append(
  441|                 f"| {b['offset']} | {b['timestamp']} | {b['open']:.2f} | "
  442|                 f"{b['high']:.2f} | {b['low']:.2f} | {b['close']:.2f} |"
  443|             )
  444|         lines.append("")
  445|     lines += [
  446|         "## Read this correctly",
  447|         "",
  448|         "1. **Price movement** under fixed 1R geometry is mostly ±risk_distance USD.",
  449|         "2. **Cost ledger** converts a dollar (or bps) cost into R by dividing by risk.",
  450|         "3. Under **12 bps on gold**, small ATR ⇒ huge cost_R ⇒ many TP paths lose net.",
  451|         "4. Under **v1 $0.40 RT**, cost_R is almost always << 1 on this sample "
  452|         f"(frac>1 = {summary['cost_r']['usd_0p40_v1_primary']['frac_gt_1']:.2%}).",
  453|         "5. This does **not** by itself prove edge under v1 — only that v0 cost "
  454|         "was structurally hostile. Full v1 needs RETEST entry re-stream + M4.",
  455|         "",
  456|     ]
  457|     return "\n".join(lines) + "\n"
STUBS (callees outside this flow - signature + first docstring line only)
- research.xau_metals_protocol:protocol_sha256  src/research/xau_metals_protocol.py:45  `def protocol_sha256(path: str | None = None) -> str:`
- research.xau_metals_protocol:cost_r_flat_bps  src/research/xau_metals_protocol.py:73  `def cost_r_flat_bps(`  - Legacy diagnostic only under v1.
- research.xau_metals_protocol:cost_r_fixed_usd  src/research/xau_metals_protocol.py:57  `def cost_r_fixed_usd(`  - Primary XAU_COST_V1: cost_R = usd_rt / risk_distance.
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], research.contracts.Signal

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


============================== PACKET D-0609 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0609 (tier D) - root scripts.research.zone_gate_threshold_sweep:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.zone_gate_threshold_sweep:main  (scripts/research/zone_gate_threshold_sweep.py:20-128)
   20| def main(argv=None) -> int:
   21|     ap = argparse.ArgumentParser(description=__doc__)
   22|     ap.add_argument(
   23|         "--scores",
   24|         type=Path,
   25|         default=_ROOT / "results" / "analysis" / "zone_gate_xauusd_trace" / "scores.jsonl",
   26|     )
   27|     ap.add_argument(
   28|         "--out",
   29|         type=Path,
   30|         default=_ROOT / "results" / "analysis" / "zone_gate_xauusd_trace" / "threshold_sweep.json",
   31|     )
   32|     args = ap.parse_args(argv)
   33| 
   34|     scores_path = args.scores if args.scores.is_absolute() else _ROOT / args.scores
   35|     out_path = args.out if args.out.is_absolute() else _ROOT / args.out
   36| 
   37|     rows = []
   38|     with scores_path.open(encoding="utf-8") as fh:
   39|         for line in fh:
   40|             line = line.strip()
   41|             if not line:
   42|                 continue
   43|             rows.append(json.loads(line))
   44| 
   45|     scores = np.array([float(r["cluster_score"]) for r in rows], dtype=float)
   46|     n = len(scores)
   47|     print(f"source: {scores_path}")
   48|     print(f"n_rows_jsonl: {n} (stride subsample of full corpus)")
   49|     print(
   50|         f"score min/med/mean/max: "
   51|         f"{scores.min():.4f} / {float(np.median(scores)):.4f} / "
   52|         f"{scores.mean():.4f} / {scores.max():.4f}"
   53|     )
   54| 
   55|     thresholds = [
   56|         0.0, 0.25, 0.30, 0.40, 0.50, 0.60, 0.65, 0.70,
   57|         0.75, 0.80, 0.85, 0.90, 0.95, 1.0,
   58|     ]
   59| 
   60|     print()
   61|     header = f"{'thr':>6} {'pass':>7} {'block':>7} {'pass%':>8} {'block%':>8}"
   62|     print(header)
   63|     print("-" * len(header))
   64| 
   65|     results = []
   66|     for thr in thresholds:
   67|         passed = int((scores >= thr).sum())
   68|         blocked = n - passed
   69|         pr = 100.0 * passed / n
   70|         br = 100.0 * blocked / n
   71|         results.append(
   72|             {
   73|                 "threshold": thr,
   74|                 "n": n,
   75|                 "pass_n": passed,
   76|                 "block_n": blocked,
   77|                 "pass_rate": passed / n,
   78|                 "block_rate": blocked / n,
   79|             }
   80|         )
   81|         mark = "  <-- active default" if thr == 0.25 else ""
   82|         print(f"{thr:6.2f} {passed:7d} {blocked:7d} {pr:7.2f}% {br:7.2f}%{mark}")
   83| 
   84|     print()
   85|     print("percentiles (jsonl subsample):")
   86|     percentiles = {}
   87|     for pct in (0, 1, 5, 10, 25, 50, 75, 90, 95, 99, 100):
   88|         val = float(np.percentile(scores, pct))
   89|         percentiles[f"p{pct}"] = val
   90|         print(f"  p{pct:3d}: {val:.4f}")
   91| 
   92|     print()
   93|     print("threshold for target pass rates (empirical quantile):")
   94|     thr_for_pass = {}
   95|     for target in (0.99, 0.95, 0.90, 0.75, 0.50, 0.25, 0.10, 0.05, 0.01):
   96|         thr_t = float(np.quantile(scores, 1.0 - target))
   97|         thr_for_pass[f"pass_{int(target * 100)}pct"] = thr_t
   98|         print(f"  pass_rate ~ {target * 100:5.1f}%  =>  thr ~ {thr_t:.4f}")
   99| 
  100|     print()
  101|     print(f"first block appears above thr: {float(scores.min()):.4f}")
  102|     print(f"thr for >=1% block rate:  {float(np.quantile(scores, 0.01)):.4f}")
  103|     print(f"thr for >=5% block rate:  {float(np.quantile(scores, 0.05)):.4f}")
  104|     print(f"thr for >=50% block rate: {float(np.quantile(scores, 0.50)):.4f}")
  105| 
  106|     out = {
  107|         "source": str(scores_path).replace("\\", "/"),
  108|         "n_jsonl": n,
  109|         "note": (
  110|             "scores.jsonl is every 10th bar (jsonl_stride=10) of the full 50,091 scored bars; "
  111|             "rates approximate the full corpus (full-run min was 0.3987, med 0.7537 — same regime)."
  112|         ),
  113|         "score_stats": {
  114|             "min": float(scores.min()),
  115|             "median": float(np.median(scores)),
  116|             "mean": float(scores.mean()),
  117|             "max": float(scores.max()),
  118|         },
  119|         "sweep": results,
  120|         "percentiles": percentiles,
  121|         "thr_for_pass_rate": thr_for_pass,
  122|         "authority": "none — research observation only; no config/promotion change",
  123|     }
  124|     out_path.parent.mkdir(parents=True, exist_ok=True)
  125|     out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
  126|     print()
  127|     print(f"wrote {out_path}")
  128|     return 0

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


============================== PACKET D-0610 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0610 (tier D) - root scripts.research.zone_label_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF

CODE (only these functions are under review; STUBS are context only)
### scripts.research.zone_label_audit:main  (scripts/research/zone_label_audit.py:43-131)
   43| def main(argv=None) -> int:
   44|     ap = argparse.ArgumentParser(description=__doc__)
   45|     ap.add_argument("--registry", default="models/zone_registry.json")
   46|     ap.add_argument("--opportunities",
   47|                     default="logs/BNBUSDT/bnbusdt_training_20260524/opportunities.jsonl")
   48|     ap.add_argument("--candles", default="data/BNBUSDT_M15.csv")
   49|     ap.add_argument("--instrument", default="BNBUSDT")
   50|     ap.add_argument("--n-clusters", type=int, default=8)
   51|     ap.add_argument("--out", default=None,
   52|                     help="report path (default docs/analysis/f041b-zone-label-audit-{inst}.json)")
   53|     args = ap.parse_args(argv)
   54| 
   55|     reg = json.loads((ROOT / args.registry).read_text(encoding="utf-8"))
   56|     zones = reg["zones"]
   57|     n_feat = len(CANONICAL_FEATURE_ORDER)
   58|     weights = [1.0] * n_feat                      # discover_zones default (reproduces the build)
   59| 
   60|     # ── reconstruct ORIGINAL membership: mirror discover.discover() lines 115-139 verbatim ──
   61|     vecs_weighted: list[list[float]] = []         # KMeans space (× feature_weights)
   62|     vecs_raw: list[list[float]] = []              # runtime Gaussian space (raw 38-vec)
   63|     outcomes: list[str] = []
   64|     rrs: list[float] = []
   65|     opps: list[dict] = []
   66|     for rec in dz._load_records(ROOT / args.opportunities):
   67|         v = dz._vector_from_record(rec, weights)
   68|         if v is None:
   69|             continue
   70|         feats = rec["features"]
   71|         vecs_weighted.append(v)
   72|         vecs_raw.append([float(feats[name]) for name in CANONICAL_FEATURE_ORDER])
   73|         rrs.append(float(rec.get("rr_achieved", 0.0) or 0.0))
   74|         outcomes.append(str(rec.get("outcome", "UNKNOWN")))
   75|         opps.append(rec)
   76|     n = len(vecs_weighted)
   77|     print(f"[audit] loaded {n} valid records ({n_feat}-dim); reconstructing {args.n_clusters}-zone KMeans (seed=1337)")
   78| 
   79|     assignments, _centers = dz._kmeans(vecs_weighted, args.n_clusters)
   80|     reconstructed = [[i for i, a in enumerate(assignments) if a == c] for c in range(args.n_clusters)]
   81| 
   82|     # ── gate 0: membership verification (runs FIRST; halt on FAILED) ──
   83|     membership = verify_membership(zones, reconstructed, outcomes, rrs)
   84|     print(f"[audit] membership_verification.status = {membership['status']}")
   85|     for d in membership["detail"]:
   86|         print(f"        {d['stored_zone']}: stored_n={d['stored_n']} recon_n={d['recon_n']} "
   87|               f"mean_ok={d['mean_ok']} sl_ok={d['sl_ok']}")
   88|     out_path = ROOT / (args.out or f"docs/analysis/f041b-zone-label-audit-{args.instrument}.json")
   89|     out_path.parent.mkdir(parents=True, exist_ok=True)
   90| 
   91|     if membership["status"] == "FAILED":
   92|         report = build_report(
   93|             instrument=args.instrument, source_opportunities=args.opportunities,
   94|             registry_path=args.registry, membership=membership,
   95|             parity={"overall": None, "per_zone": {}, "n": n}, audits=[],
   96|             verdict={"verdict": "MEMBERSHIP_RECONSTRUCTION_FAILED",
   97|                      "membership_status": "FAILED"},
   98|             skips={"reason": "count multiset mismatch -- cannot isolate contamination"}, n_records=n)
   99|         out_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
  100|         print(f"[audit] HALT: MEMBERSHIP_RECONSTRUCTION_FAILED -- no verdict emitted. Report: {out_path}")
  101|         return 2
  102| 
  103|     # ── honest relabel over the RECONSTRUCTED membership (isolates contamination) ──
  104|     candles, ts_to_idx, _closes = load_candles(ROOT / args.candles)
  105|     honest = []
  106|     skips = {"no_candle_or_future": 0}
  107|     for opp in opps:
  108|         o = honest_outcome(opp, candles, ts_to_idx)
  109|         honest.append(o)
  110|         if o is None:
  111|             skips["no_candle_or_future"] += 1
  112|     print(f"[audit] honest relabel done; skips={skips}")
  113| 
  114|     parity = assignment_parity(vecs_raw, assignments, zones, membership["mapping"])
  115|     print(f"[audit] assignment_parity overall = {parity['overall']}")
  116|     audits = audit_zones(reconstructed, membership["mapping"], zones, honest)
  117|     verdict = classify_verdict(audits, membership["status"])
  118|     print(f"[audit] VERDICT = {verdict['verdict']}  (powered zones={verdict['n_powered_zones']}, "
  119|           f"insufficient={verdict['n_insufficient_zones']})")
  120| 
  121|     report = build_report(
  122|         instrument=args.instrument, source_opportunities=args.opportunities,
  123|         registry_path=args.registry, membership=membership, parity=parity,
  124|         audits=audits, verdict=verdict, skips=skips, n_records=n)
  125|     out_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
  126|     print(f"[audit] report -> {out_path}")
  127|     for a in report["zones"]:
  128|         print(f"        {a['zone_id']}: n={a['n']} stored_sl={a['stored_sl_rate']} "
  129|               f"honest_sl={a['honest_sl_rate']} d_sl={a['sl_delta']} "
  130|               f"E_net={a['honest_expectancy']} CI=[{a['ci_low']},{a['ci_high']}] {a['sufficiency']}")
  131|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_label_audit:verify_membership  src/research/zone_label_audit.py:129  `def verify_membership(stored_zones: list[dict],`  - Tiered proof that the reconstructed KMeans partition IS the one that made the stored labels.
- research.zone_label_audit:build_report  src/research/zone_label_audit.py:306  `def build_report(*, instrument: str, source_opportunities: str, registry_path: str,`  - Assemble the deterministic report dict written by the driver.
- research.zone_label_audit:honest_outcome  src/research/zone_label_audit.py:66  `def honest_outcome(opp: dict, candles, ts_to_idx) -> object | None:`  - Re-derive one opportunity's HONEST outcome via forward_walk(intrabar_fixed).
- research.zone_label_audit:assignment_parity  src/research/zone_label_audit.py:206  `def assignment_parity(vectors: list[list[float]], recon_assign: list[int],`  - Fraction of members whose reconstructed-KMeans zone == runtime-Gaussian zone.
- research.zone_label_audit:audit_zones  src/research/zone_label_audit.py:240  `def audit_zones(reconstructed: list[list[int]], mapping: dict[int, int],`  - Per stored-zone: stored vs HONEST sl_hit_rate + net-of-cost expectancy (bootstrap CI).
- research.zone_label_audit:classify_verdict  src/research/zone_label_audit.py:271  `def classify_verdict(audits: list[ZoneAudit], membership_status: str) -> dict:`  - Pre-registered verdict from the per-zone audits (E-001; thresholds frozen above).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
load_candles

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


============================== PACKET D-0644 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0644 (tier D) - root tools._fresh_stamp_backtest:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools._fresh_stamp_backtest:main  (tools/_fresh_stamp_backtest.py:18-85)
   18| def main() -> None:
   19|     out = Path(os.environ["FRESH_OUT"])
   20|     out.mkdir(parents=True, exist_ok=True)
   21|     instrument = "XAUUSD"
   22|     csv_path = "data/mt5/XAUUSD_M15.csv"
   23|     meta = {
   24|         "started_utc": datetime.now(timezone.utc).isoformat(),
   25|         "purpose": "REM-COST-01 fresh stamp trust emit",
   26|         "authority": "RESEARCH_ONLY",
   27|         "active_version": get_active_version(),
   28|         "prod_version": PROD_VERSION,
   29|         "expected_cost_model_id": BACKTEST_COST_MODEL_ID,
   30|         "expected_risk_denominator_id": BACKTEST_RISK_DENOM_ID,
   31|         "csv": csv_path,
   32|         "BACKTEST_ENGINE_GATE": os.environ.get("BACKTEST_ENGINE_GATE"),
   33|     }
   34|     (out / "FRESH_START_META.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
   35|     print("META", json.dumps(meta), flush=True)
   36| 
   37|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument)
   38|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg)
   39|     cfg.instrument = instrument
   40|     cfg.pip_size = 0.01
   41|     cfg.scorer_mode = "calibrated"
   42|     print("cfg.cost_model_id", cfg.cost_model_id, "hash", cfg.cost_model_params_hash, "denom", getattr(cfg, "risk_denominator_id", None), flush=True)
   43| 
   44|     loader = CandleLoader(csv_path, instrument)
   45|     n = loader.count()
   46|     print(f"candles={n}", flush=True)
   47|     runner = BacktestRunner(cfg, csv_path=csv_path, skip_features=False)
   48|     metrics = runner.run(loader.stream(), n, str(out))
   49|     print("done metrics keys", list(metrics)[:12] if isinstance(metrics, dict) else type(metrics), flush=True)
   50| 
   51|     # Verify stamp on written CSV
   52|     trades = sorted(out.rglob(f"{instrument}_trades.csv"))
   53|     summaries = sorted(out.rglob(f"{instrument}_summary.json"))
   54|     report = {
   55|         "finished_utc": datetime.now(timezone.utc).isoformat(),
   56|         "trades_csv": str(trades[-1]) if trades else None,
   57|         "summary_json": str(summaries[-1]) if summaries else None,
   58|     }
   59|     if trades:
   60|         import pandas as pd
   61|         df = pd.read_csv(trades[-1])
   62|         cols = list(df.columns)
   63|         report["has_cost_model_id"] = "cost_model_id" in cols
   64|         report["has_cost_model_params_hash"] = "cost_model_params_hash" in cols
   65|         report["has_risk_denominator_id"] = "risk_denominator_id" in cols
   66|         report["n_trades"] = int(len(df))
   67|         if len(df):
   68|             report["cost_model_id_values"] = sorted(set(map(str, df.get("cost_model_id", []))))
   69|             report["risk_denominator_id_values"] = sorted(set(map(str, df.get("risk_denominator_id", []))))
   70|             if "cost_model_params_hash" in cols:
   71|                 report["cost_model_params_hash_values"] = sorted(set(map(str, df["cost_model_params_hash"])))
   72|             if "run_id" in cols:
   73|                 report["content_run_id"] = str(df["run_id"].iloc[0])
   74|             report["pnl_rr_net_sum"] = float(df["pnl_rr_net"].sum()) if "pnl_rr_net" in cols else None
   75|     if summaries:
   76|         s = json.loads(summaries[-1].read_text(encoding="utf-8"))
   77|         report["summary_cost_model_id"] = s.get("cost_model_id")
   78|         report["summary_cost_model_params_hash"] = s.get("cost_model_params_hash")
   79|         report["summary_risk_denominator_id"] = s.get("risk_denominator_id")
   80|         report["summary_run_id"] = s.get("run_id")
   81|         report["summary_total_pnl_rr_net"] = s.get("total_pnl_rr_net")
   82|     (out / "FRESH_STAMP_VERIFY.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
   83|     print("VERIFY", json.dumps(report, indent=2), flush=True)
   84|     ok = report.get("has_cost_model_id") and report.get("has_risk_denominator_id")
   85|     sys.exit(0 if ok else 2)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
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


============================== PACKET D-0680 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0680 (tier D) - root tools.tv_forensic.capture_tv:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> parse_args -> dump_engine_bars -> backfill_reconciliation -> build_engine_vs_tv -> Shot.parsed [i] -> shots_from_preset -> open_chart
- Called from: tools.tv_forensic.capture_tv:frame_shot, tools.tv_forensic.capture_tv:run_shot
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.capture_tv:main  (tools/tv_forensic/capture_tv.py:663-770)
  663| def main(argv: list[str] | None = None) -> int:
  664|     args = parse_args(argv)
  665|     plan_path = args.plan if args.plan else PLAN_PATH
  666|     plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
  667|     csv_path = args.engine_csv or plan.get("engine_csv", str(ed.DEFAULT_CSV))
  668| 
  669|     if args.dump_engine_bars:
  670|         return dump_engine_bars(*args.dump_engine_bars, csv_path)
  671| 
  672|     if args.validate_events:
  673|         engine_bars = ed.load_engine_bars(csv_path)
  674|         problems = ed.validate_engine_events(plan["engine_events"], engine_bars)
  675|         n = len(plan["engine_events"])
  676|         if not problems:
  677|             print(f"OK: all {n} engine_events entries validated "
  678|                   f"(time exists as a bar; level, where checkable, is inside "
  679|                   f"that bar's O/H/L/C envelope).")
  680|             return 0
  681|         print(f"{len(problems)}/{n} engine_events problem(s):")
  682|         for p in problems:
  683|             print(f"  [{p['problem']}] {p['event']} @ {p['time']}: {p['detail']}")
  684|         return 1
  685| 
  686|     if args.backfill_reconciliation:
  687|         engine_bars = ed.load_engine_bars(csv_path)
  688|         print(f"engine bars: {len(engine_bars)} from {csv_path}")
  689|         print(f"backfilling engine_vs_tv under {args.out}")
  690|         return backfill_reconciliation(args.out, engine_bars)
  691| 
  692|     if args.preset:
  693|         shots = shots_from_preset(args.preset, plan)
  694|     elif args.start and args.end:
  695|         shots = [
  696|             Shot(
  697|                 name=args.name,
  698|                 symbol=args.symbol,
  699|                 interval=str(args.interval),
  700|                 start=args.start,
  701|                 end=args.end,
  702|                 clock=args.clock,
  703|                 note="one-off capture",
  704|             )
  705|         ]
  706|     else:
  707|         shots = shots_from_preset("jul28-m15", plan)
  708| 
  709|     engine_bars = ed.load_engine_bars(csv_path)
  710|     print(f"engine bars: {len(engine_bars)} from {csv_path}")
  711| 
  712|     args.out.mkdir(parents=True, exist_ok=True)
  713|     saved: list[str] = []
  714| 
  715|     with sync_playwright() as pw:
  716|         browser = pw.chromium.launch(
  717|             headless=not args.headed,
  718|             slow_mo=args.slowmo,
  719|             args=["--disable-blink-features=AutomationControlled"],
  720|         )
  721|         context = browser.new_context(
  722|             viewport={"width": 1920, "height": 1080},
  723|             locale="en-US",
  724|             timezone_id="UTC",
  725|             device_scale_factor=1,  # page pixels == PNG pixels; annotate.py relies on this
  726|             user_agent=(
  727|                 "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
  728|                 "AppleWebKit/537.36 (KHTML, like Gecko) "
  729|                 "Chrome/120.0.0.0 Safari/537.36"
  730|             ),
  731|         )
  732|         page = context.new_page()
  733|         page.set_default_timeout(30000)
  734|         open_chart(page, args.url, shots[0].symbol, shots[0].interval)
  735| 
  736|         bridge = TVBridge(page)
  737|         if not bridge.available():
  738|             raise SystemExit(
  739|                 "window.TradingViewApi is not exposed on this page. "
  740|                 "Re-run with --via-ui to use the Go-to-date dialog instead."
  741|             )
  742| 
  743|         clock = calibrate_clock(bridge, plan, engine_bars, shots[0].symbol)
  744| 
  745|         refusals: list[dict] = []
  746|         for shot in shots:
  747|             try:
  748|                 saved.append(
  749|                     str(run_shot(bridge, shot, clock, plan, engine_bars, args.out, args.via_ui))
  750|                 )
  751|             except RuntimeError as exc:
  752|                 msg = str(exc)
  753|                 if "chart framed" not in msg and "framed" not in msg:
  754|                     raise
  755|                 if not args.continue_on_frame_error:
  756|                     raise
  757|                 print(f"    REFUSED (coverage): {msg}")
  758|                 refusals.append({"shot": shot.name, "error": msg})
  759|         if refusals:
  760|             ref_path = args.out / "frame_refusals.jsonl"
  761|             with ref_path.open("a", encoding="utf-8") as fh:
  762|                 for row in refusals:
  763|                     fh.write(json.dumps(row) + "\n")
  764|             print(f"\n{len(refusals)} window(s) refused; recorded {ref_path}")
  765|         browser.close()
  766| 
  767|     print("\nDone.")
  768|     for path in saved:
  769|         print(f"  {path}")
  770|     return 0

### tools.tv_forensic.capture_tv:parse_args  (tools/tv_forensic/capture_tv.py:546-607)
  546| def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
  547|     p = argparse.ArgumentParser(
  548|         description="Capture TradingView screenshots against the engine trace."
  549|     )
  550|     p.add_argument(
  551|         "--plan",
  552|         type=Path,
  553|         default=None,
  554|         help="Shot-plan JSON (defaults to tools/tv_forensic/shot_plan.json).",
  555|     )
  556|     p.add_argument("--preset", default=None, help="Preset name in the loaded plan.")
  557|     p.add_argument(
  558|         "--continue-on-frame-error",
  559|         action="store_true",
  560|         help=(
  561|             "Record a frame_shot refusal and continue the pack. "
  562|             "Does not loosen the two-sided assertion; the refused window "
  563|             "is coverage, not a captured shot."
  564|         ),
  565|     )
  566|     p.add_argument("--symbol", default="OANDA:XAUUSD")
  567|     p.add_argument("--interval", default="15", help="15, 240 (4H), 60, D, ...")
  568|     p.add_argument("--from", dest="start", help='e.g. "2026-07-28 03:45" (broker clock)')
  569|     p.add_argument("--to", dest="end", help='e.g. "2026-07-30 08:00" (broker clock)')
  570|     p.add_argument("--clock", choices=["broker", "utc"], default="broker")
  571|     p.add_argument("--name", default="custom_shot")
  572|     p.add_argument("--out", type=Path, default=DEFAULT_OUT)
  573|     p.add_argument("--url", default=DEFAULT_CHART)
  574|     p.add_argument("--engine-csv", default=None, help="defaults to shot_plan engine_csv")
  575|     p.add_argument("--headed", action="store_true")
  576|     p.add_argument("--slowmo", type=int, default=0)
  577|     p.add_argument(
  578|         "--via-ui",
  579|         action="store_true",
  580|         help="Frame with the Go-to-date dialog instead of the widget API (fallback)",
  581|     )
  582|     p.add_argument(
  583|         "--dump-engine-bars",
  584|         nargs=2,
  585|         metavar=("START", "END"),
  586|         help="Print engine CSV bars for a broker-time range and exit",
  587|     )
  588|     p.add_argument(
  589|         "--validate-events",
  590|         action="store_true",
  591|         help=(
  592|             "D-4: cross-check every shot_plan.json engine_events entry's "
  593|             "time/level against the engine CSV and exit. No Playwright, no "
  594|             "network, no browser -- CSV+JSON only."
  595|         ),
  596|     )
  597|     p.add_argument(
  598|         "--backfill-reconciliation",
  599|         action="store_true",
  600|         help=(
  601|             "Recompute engine_vs_tv for every already-captured sidecar from its "
  602|             "OWN stored bars and exit. No Playwright, no network, no re-capture. "
  603|             "Used to give the H4 shots the reconciliation they never could have "
  604|             "had; prior payloads are preserved as *_PRE_H4RECON.json."
  605|         ),
  606|     )
  607|     return p.parse_args(argv)

### tools.tv_forensic.capture_tv:dump_engine_bars  (tools/tv_forensic/capture_tv.py:531-543)
  531| def dump_engine_bars(start: str, end: str, csv_path: str) -> int:
  532|     """Replaces the throwaway _dump_jul28_bars.py / _dump_jul30_bars.py."""
  533|     bars = ed.load_engine_bars(csv_path)
  534|     lo = datetime.strptime(start, "%Y-%m-%d %H:%M")
  535|     hi = datetime.strptime(end, "%Y-%m-%d %H:%M")
  536|     cursor = lo
  537|     print(f"{'broker':<17} {'O':>9} {'H':>9} {'L':>9} {'C':>9}")
  538|     while cursor <= hi:
  539|         b = bars.get(cursor)
  540|         if b:
  541|             print(f"{cursor:%Y-%m-%d %H:%M} {b.o:9.2f} {b.h:9.2f} {b.l:9.2f} {b.c:9.2f}")
  542|         cursor += timedelta(minutes=15)
  543|     return 0

### tools.tv_forensic.capture_tv:backfill_reconciliation  (tools/tv_forensic/capture_tv.py:610-660)
  610| def backfill_reconciliation(out_dir: Path, engine_bars: dict) -> int:
  611|     """Recompute `engine_vs_tv` on captured sidecars from their own stored bars.
  612| 
  613|     Deterministic and offline: every input (the shot definition, the TradingView
  614|     bars, the resolved clock) is already inside each sidecar. Same precedent as
  615|     the D-1 backfill — a sidecar's recorded reconciliation should reflect what
  616|     the tool can compute today, without spending a fresh capture to find out.
  617|     """
  618|     base = sorted(
  619|         p for p in out_dir.glob("*.json")
  620|         if not p.stem.endswith(("_ANNOTATED", "_PRE_D1", "_PRE_H4RECON"))
  621|         and not p.stem.endswith("_ANNOTATED_PRE_D6")
  622|     )
  623|     if not base:
  624|         print(f"no captured sidecars under {out_dir}")
  625|         return 1
  626| 
  627|     changed = 0
  628|     for path in base:
  629|         payload = json.loads(path.read_text(encoding="utf-8"))
  630|         shot = Shot(**payload["shot"])
  631|         tv_by_epoch = {int(b["t"]): b for b in payload.get("bars", [])}
  632|         offset = int(payload["clock"]["offset_hours"])
  633| 
  634|         before = payload.get("engine_vs_tv")
  635|         after = build_engine_vs_tv(shot, engine_bars, tv_by_epoch, offset)
  636|         if before == after:
  637|             print(f"  {path.stem}: unchanged ({after['status']})")
  638|             continue
  639| 
  640|         # Preserve the prior payload rather than overwrite it (CLAUDE.md 6.2
  641|         # rule 4 — history is kept for replay; truth evolves on top of it).
  642|         backup = path.with_name(f"{path.stem}_PRE_H4RECON.json")
  643|         if not backup.exists():
  644|             backup.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  645|         payload["engine_vs_tv"] = after
  646|         path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  647|         changed += 1
  648| 
  649|         was = (before or {}).get("status", "ABSENT")
  650|         if after["status"] in ("OK", "DIVERGENT"):
  651|             s = after["summary"]
  652|             print(f"  {path.stem}: {was} -> {after['status']} "
  653|                   f"(compared {s['compared']}, divergent {s['divergent']}, "
  654|                   f"mean |err| {s['mean_abs_error']}, max {s['max_abs_error']})")
  655|         else:
  656|             print(f"  {path.stem}: {was} -> {after['status']} "
  657|                   f"({after.get('reason', '')[:90]})")
  658| 
  659|     print(f"\n{changed}/{len(base)} sidecar(s) updated.")
  660|     return 0

### tools.tv_forensic.capture_tv:build_engine_vs_tv  (tools/tv_forensic/capture_tv.py:344-444)
  344| def build_engine_vs_tv(
  345|     shot: Shot,
  346|     engine_bars: dict,
  347|     tv_by_epoch: dict,
  348|     offset_hours: int,
  349| ) -> dict:
  350|     """The engine-vs-TradingView reconciliation block for one shot's sidecar.
  351| 
  352|     Three outcomes, all of them RECORDED — never an absent key.
  353| 
  354|     D-1 (semantic + screenshot layer review, 2026-08-16): this used to omit
  355|     `engine_vs_tv` entirely on a non-M15 shot, which made a SKIPPED
  356|     reconciliation indistinguishable from one that was never examined. Three
  357|     downstream consumers each had to guess what the missing key meant, and one
  358|     guessed wrong and wrote a false "already used the correct per-shot interval"
  359|     claim into a generated report. An explicit status makes that guess
  360|     unnecessary.
  361| 
  362|     That fix recorded the absence honestly but left it PERMANENT: every H4 shot
  363|     was unreconcilable by construction. `htf_bars` now supplies canonically
  364|     aggregated parents and a MEASURED grid phase, so a supported HTF interval
  365|     gets a real verdict. NOT_APPLICABLE survives for the cases that genuinely
  366|     cannot be computed, each with its own distinguishable reason.
  367| 
  368|     Factored out of `run_shot` so the backfill path computes the identical block
  369|     from a sidecar's own stored bars — one implementation, not two.
  370|     """
  371|     start = shot.parsed("start")
  372|     end = shot.parsed("end")
  373|     if shot.clock != "broker":
  374|         start += timedelta(hours=offset_hours)
  375|         end += timedelta(hours=offset_hours)
  376| 
  377|     interval = str(shot.interval)
  378| 
  379|     if interval == "15":
  380|         rows = ed.diff_table(engine_bars, tv_by_epoch, offset_hours, start, end)
  381|         summary = ed.summarize_diff(rows)
  382|         # D-8: a divergent bar used to only get printed, never marked in the
  383|         # payload itself — a sidecar with every bar DIVERGENT was structurally
  384|         # identical to a clean one. `status` now carries that fact for any
  385|         # consumer that reads the payload without re-deriving it from `rows`.
  386|         return {
  387|             "status": "DIVERGENT" if summary["divergent"] > 0 else "OK",
  388|             "summary": summary,
  389|             "rows": rows,
  390|         }
  391| 
  392|     if interval not in hb.SUPPORTED_INTERVALS:
  393|         return {
  394|             "status": "NOT_APPLICABLE",
  395|             "reason": (
  396|                 f"shot interval {interval} has no ParentCandleBuilder rule "
  397|                 f"(supported: {sorted(hb.SUPPORTED_INTERVALS)}). No OHLC/clock "
  398|                 f"reconciliation was computed — a recorded absence, not an omission."
  399|             ),
  400|         }
  401| 
  402|     rule, step_minutes = hb.SUPPORTED_INTERVALS[interval]
  403|     try:
  404|         anchor, parents = hb.resolve_htf_anchor(
  405|             engine_bars, tv_by_epoch, rule, step_minutes, offset_hours
  406|         )
  407|     except hb.SrcUnavailable as exc:
  408|         return {
  409|             "status": "NOT_APPLICABLE",
  410|             "reason": (
  411|                 f"SRC_UNAVAILABLE: canonical {rule} aggregation needs "
  412|                 f"features.parent_candle, which could not be imported ({exc}). "
  413|                 f"This tool never re-implements HTF aggregation locally."
  414|             ),
  415|         }
  416| 
  417|     if not anchor.decisive:
  418|         return {
  419|             "status": "NOT_APPLICABLE",
  420|             "reason": (
  421|                 f"H4_GRID_UNRESOLVED: no {rule} grid phase matched TradingView's "
  422|                 f"bars decisively (best phase {anchor.phase_hours}, mean |err| "
  423|                 f"{anchor.error:.4f}). Fails closed — an unresolved grid is a "
  424|                 f"recorded absence, never a silent pass."
  425|             ),
  426|             "htf_anchor": anchor.as_dict(),
  427|         }
  428| 
  429|     rows = ed.diff_table(
  430|         parents, tv_by_epoch, offset_hours, start, end,
  431|         step_minutes=step_minutes,
  432|         # An HTF window can legitimately start before the corpus does
  433|         # (01_h4_july_macro asks for Jul 1; data/XAUUSD_M15.csv starts Jul 7),
  434|         # so uncovered slots are counted, not quietly dropped.
  435|         record_missing_engine=True,
  436|     )
  437|     summary = ed.summarize_diff(rows)
  438|     return {
  439|         "status": "DIVERGENT" if summary["divergent"] > 0 else "OK",
  440|         "timeframe": {"rule": rule, "step_minutes": step_minutes},
  441|         "htf_anchor": anchor.as_dict(),
  442|         "summary": summary,
  443|         "rows": rows,
  444|     }

### tools.tv_forensic.capture_tv:shots_from_preset  (tools/tv_forensic/capture_tv.py:88-93)
   88| def shots_from_preset(preset: str, plan: dict) -> list[Shot]:
   89|     if preset not in plan["presets"]:
   90|         raise SystemExit(
   91|             f"Unknown preset {preset!r}. Known: {', '.join(plan['presets'])}"
   92|         )
   93|     return [Shot(**plan["shots"][n]) for n in plan["presets"][preset]["shots"]]

### tools.tv_forensic.capture_tv:open_chart  (tools/tv_forensic/capture_tv.py:516-525)
  516| def open_chart(page, url: str, symbol: str, interval: str) -> None:
  517|     target = url.format(symbol=symbol, interval=interval)
  518|     print(f"Opening {target}")
  519|     page.goto(target, wait_until="domcontentloaded", timeout=90000)
  520|     page.wait_for_timeout(8000)
  521|     ui.dismiss_overlays(page)
  522|     ui.wait_for_chart(page, timeout_ms=90000)
  523|     ui.dismiss_overlays(page)
  524|     ui.hide_watchlist(page)
  525|     ui.wait_for_chart(page)
STUBS (callees outside this flow - signature + first docstring line only)
- tools.tv_forensic.capture_tv:calibrate_clock  tools/tv_forensic/capture_tv.py:99  `def calibrate_clock(`  - Resolve broker->UTC once per run, on M15, against known engine bars.
- tools.tv_forensic.capture_tv:run_shot  tools/tv_forensic/capture_tv.py:447  `def run_shot(`
- tools.tv_forensic.tv_bridge:TVBridge.available  tools/tv_forensic/tv_bridge.py:185  `def available(self) -> bool:`
- tools.tv_forensic.tv_bridge:TVBridge.wait_for_chart  tools/tv_forensic/tv_bridge.py:181  `def wait_for_chart(self, timeout_ms: int = 60000) -> None:`
TRIVIAL (omitted, <= 4 lines): Shot.parsed

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10]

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


EPIC-86 TIER D batch 58 (wave D1): 5 flows, ~1438 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0568 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0568 (tier D) - root scripts.research.trace_sweep_geometry:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> analyze -> build_htf_ids -> engine_range_and_sweep -> pipeline_liquidity_sweep -> load_engine_sweep_events -> _prf -> write_report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.trace_sweep_geometry:main  (scripts/research/trace_sweep_geometry.py:512-547)
  512| def main() -> None:
  513|     p = argparse.ArgumentParser(description="Trace SWEEP geometry engine vs pipeline")
  514|     p.add_argument("--ohlcv", default="data/mt5/XAUUSD_M15.csv")
  515|     p.add_argument(
  516|         "--events",
  517|         default="results/run_20260724_104845_XAUUSD/XAUUSD_events.jsonl",
  518|     )
  519|     p.add_argument("--instrument", default="XAUUSD")
  520|     p.add_argument("--htf-candles-per-range", type=int, default=4)
  521|     p.add_argument("--atr-period", type=int, default=14)
  522|     p.add_argument("--output", default="reports/sweep_geometry_trace.md")
  523|     p.add_argument("--json-out", default="reports/sweep_geometry_trace.json")
  524|     args = p.parse_args()
  525| 
  526|     result = analyze(
  527|         Path(args.ohlcv),
  528|         Path(args.events),
  529|         instrument=args.instrument,
  530|         candles_per_htf=args.htf_candles_per_range,
  531|         atr_period=args.atr_period,
  532|     )
  533|     write_report(result, Path(args.output))
  534|     Path(args.json_out).write_text(json.dumps(result, indent=2), encoding="utf-8")
  535|     print(f"JSON written to {args.json_out}")
  536| 
  537|     s = result["stats"]
  538|     print("\n=== SUMMARY ===")
  539|     print(f"Jaccard engine_geom ∩ pipeline: {s['jaccard_geom']:.3f}")
  540|     print(f"Pipeline vs events  P/R/F1: "
  541|           f"{s['precision_pipe_vs_event']:.3f}/"
  542|           f"{s['recall_pipe_vs_event']:.3f}/{result['f1_pipe_vs_event']:.3f}")
  543|     print(f"Engine geom vs events P/R/F1: "
  544|           f"{s['precision_eng_geom_vs_event']:.3f}/"
  545|           f"{s['recall_eng_geom_vs_event']:.3f}/{result['f1_eng_geom_vs_event']:.3f}")
  546|     print(f"counts eng_geom={s['engine_geom_n']} pipe={s['pipeline_n']} "
  547|           f"events={s['engine_event_n']}")

### scripts.research.trace_sweep_geometry:analyze  (scripts/research/trace_sweep_geometry.py:215-336)
  215| def analyze(
  216|     ohlcv_path: Path,
  217|     events_path: Path,
  218|     *,
  219|     instrument: str = "XAUUSD",
  220|     candles_per_htf: int = 4,
  221|     atr_period: int = 14,
  222| ) -> dict[str, Any]:
  223|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  224|     df = _corpus_load(ohlcv_path, sequence_check=False).frame()
  225|     rename = {c: c.lower() for c in df.columns}
  226|     df = df.rename(columns=rename)
  227|     n = len(df)
  228|     high = df["high"].to_numpy(dtype=np.float64)
  229|     low = df["low"].to_numpy(dtype=np.float64)
  230|     close = df["close"].to_numpy(dtype=np.float64)
  231| 
  232|     htf_ids = build_htf_ids(n, candles_per_htf, instrument)
  233|     eng, h_refs, l_refs, range_src = engine_range_and_sweep(
  234|         high, low, close, htf_ids,
  235|         atr_period=atr_period,
  236|         candles_per_htf=candles_per_htf,
  237|     )
  238|     print("Computing pipeline liquidity_sweep (FeaturePipeline)...")
  239|     pipe = pipeline_liquidity_sweep(df)
  240|     print("Loading engine STATE_TRANSITION → SWEEP events...")
  241|     events = load_engine_sweep_events(events_path, n)
  242| 
  243|     eng_b = eng != 0
  244|     pipe_b = pipe != 0
  245|     ev_b = events != 0
  246| 
  247|     both = int(np.sum(eng_b & pipe_b))
  248|     eng_only = int(np.sum(eng_b & ~pipe_b))
  249|     pipe_only = int(np.sum(pipe_b & ~eng_b))
  250|     union = both + eng_only + pipe_only
  251|     jaccard = both / union if union else 0.0
  252| 
  253|     prec_p, rec_p, f1_p = _prf(pipe, events)
  254|     prec_e, rec_e, f1_e = _prf(eng, events)
  255| 
  256|     # Direction agreement on co-firing bars
  257|     both_idx = np.where(eng_b & pipe_b)[0]
  258|     dir_agree = int(np.sum(eng[both_idx] == pipe[both_idx])) if len(both_idx) else 0
  259| 
  260|     # Close-rule sensitivity: pipeline uses <=, engine uses <
  261|     # Count bars where only inequality differs vs same ref (hard without same ref)
  262| 
  263|     # Sample disagreements
  264|     def _samples(mask: np.ndarray, k: int = 8) -> list[dict]:
  265|         idxs = np.where(mask)[0][:k]
  266|         rows = []
  267|         for i in idxs:
  268|             rows.append({
  269|                 "idx": int(i),
  270|                 "htf": htf_ids[i],
  271|                 "high": float(high[i]),
  272|                 "low": float(low[i]),
  273|                 "close": float(close[i]),
  274|                 "h_ref": None if np.isnan(h_refs[i]) else float(h_refs[i]),
  275|                 "l_ref": None if np.isnan(l_refs[i]) else float(l_refs[i]),
  276|                 "eng_geom": int(eng[i]),
  277|                 "pipeline": int(pipe[i]),
  278|                 "engine_event": int(events[i]),
  279|                 "range_src": int(range_src[i]),
  280|             })
  281|         return rows
  282| 
  283|     stats = GeometryStats(
  284|         n_bars=n,
  285|         engine_geom_n=int(eng_b.sum()),
  286|         pipeline_n=int(pipe_b.sum()),
  287|         engine_event_n=int(ev_b.sum()),
  288|         both_geom=both,
  289|         engine_only_geom=eng_only,
  290|         pipeline_only_geom=pipe_only,
  291|         event_and_pipeline=int(np.sum(ev_b & pipe_b)),
  292|         event_and_engine_geom=int(np.sum(ev_b & eng_b)),
  293|         event_not_pipeline=int(np.sum(ev_b & ~pipe_b)),
  294|         event_not_engine_geom=int(np.sum(ev_b & ~eng_b)),
  295|         jaccard_geom=jaccard,
  296|         precision_pipe_vs_event=prec_p,
  297|         recall_pipe_vs_event=rec_p,
  298|         precision_eng_geom_vs_event=prec_e,
  299|         recall_eng_geom_vs_event=rec_e,
  300|     )
  301| 
  302|     # Ref span stats when range active
  303|     valid = ~np.isnan(h_refs)
  304|     span = h_refs[valid] - l_refs[valid]
  305|     span_stats = {
  306|         "n_with_range": int(valid.sum()),
  307|         "mean_span": float(np.mean(span)) if len(span) else 0.0,
  308|         "median_span": float(np.median(span)) if len(span) else 0.0,
  309|         "p90_span": float(np.percentile(span, 90)) if len(span) else 0.0,
  310|         "range_src_counts": {
  311|             "htf_seed_4": int(np.sum(range_src == 1)),
  312|             "atr_reseed_14": int(np.sum(range_src == 2)),
  313|         },
  314|     }
  315| 
  316|     return {
  317|         "stats": stats.__dict__,
  318|         "direction_agree_on_both": dir_agree,
  319|         "direction_agree_denom": int(len(both_idx)),
  320|         "span_stats": span_stats,
  321|         "f1_pipe_vs_event": f1_p,
  322|         "f1_eng_geom_vs_event": f1_e,
  323|         "samples": {
  324|             "engine_only_geom": _samples(eng_b & ~pipe_b),
  325|             "pipeline_only_geom": _samples(pipe_b & ~eng_b),
  326|             "event_not_pipeline": _samples(ev_b & ~pipe_b),
  327|             "event_and_pipeline": _samples(ev_b & pipe_b),
  328|         },
  329|         "meta": {
  330|             "ohlcv": str(ohlcv_path),
  331|             "events": str(events_path),
  332|             "instrument": instrument,
  333|             "candles_per_htf": candles_per_htf,
  334|             "atr_period": atr_period,
  335|         },
  336|     }

### scripts.research.trace_sweep_geometry:build_htf_ids  (scripts/research/trace_sweep_geometry.py:71-84)
   71| def build_htf_ids(n: int, candles_per_htf: int, instrument: str) -> list[str]:
   72|     """Same semantics as backtest_v2.HTFBuilder / build_htf_id_timeline."""
   73|     ids: list[str] = []
   74|     buf = 0
   75|     idx = 0
   76|     cur = "HTF-INIT"
   77|     for _ in range(n):
   78|         buf += 1
   79|         if buf >= candles_per_htf:
   80|             idx += 1
   81|             cur = f"{instrument}-HTF-{idx:06d}"
   82|             buf = 0
   83|         ids.append(cur)
   84|     return ids

### scripts.research.trace_sweep_geometry:engine_range_and_sweep  (scripts/research/trace_sweep_geometry.py:87-165)
   87| def engine_range_and_sweep(
   88|     high: np.ndarray,
   89|     low: np.ndarray,
   90|     close: np.ndarray,
   91|     htf_ids: list[str],
   92|     *,
   93|     atr_period: int = 14,
   94|     candles_per_htf: int = 4,
   95| ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
   96|     """Replay engine range seeding + per-bar detect_sweep geometry.
   97| 
   98|     Returns:
   99|       eng_sweep: int8 {-1,0,+1}  (+1 high/SHORT, -1 low/LONG — match pipeline sign)
  100|       h_ref, l_ref: float arrays
  101|       range_source: 0=none, 1=htf_seed_4, 2=atr_reseed_14
  102|     """
  103|     n = len(high)
  104|     eng = np.zeros(n, dtype=np.int8)
  105|     h_refs = np.full(n, np.nan)
  106|     l_refs = np.full(n, np.nan)
  107|     src = np.zeros(n, dtype=np.int8)
  108| 
  109|     active_h = active_l = None
  110|     active_htf = None
  111|     range_src = 0
  112|     seeded = False
  113| 
  114|     # First complete HTF window ends at bar candles_per_htf-1 (0-based)
  115|     for i in range(n):
  116|         hid = htf_ids[i]
  117| 
  118|         # HTF window just completed → seed/re-seed from that 4-bar window
  119|         # HTFBuilder completes when buffer fills; id advances on that bar.
  120|         just_completed = (
  121|             i >= candles_per_htf - 1
  122|             and (i + 1) % candles_per_htf == 0
  123|         )
  124| 
  125|         # Range lifecycle (crt_engine_v2):
  126|         #   * first seed (initialise_range): completed HTF window (4 bars)
  127|         #   * HTF change reset (process_candle ~2620): last atr_period candles
  128|         #     from candle_buffer — NOT the 4-bar HTF window again
  129|         if just_completed:
  130|             if not seeded:
  131|                 start = i - candles_per_htf + 1
  132|                 active_h = float(np.max(high[start : i + 1]))
  133|                 active_l = float(np.min(low[start : i + 1]))
  134|                 range_src = 1
  135|                 seeded = True
  136|             else:
  137|                 start = max(0, i - atr_period + 1)
  138|                 active_h = float(np.max(high[start : i + 1]))
  139|                 active_l = float(np.min(low[start : i + 1]))
  140|                 range_src = 2
  141|             active_htf = hid
  142|         elif seeded and i > 0 and htf_ids[i] != htf_ids[i - 1]:
  143|             # Defensive: id change not on complete boundary
  144|             start = max(0, i - atr_period + 1)
  145|             active_h = float(np.max(high[start : i + 1]))
  146|             active_l = float(np.min(low[start : i + 1]))
  147|             active_htf = hid
  148|             range_src = 2
  149| 
  150|         if active_h is None:
  151|             continue
  152| 
  153|         h_refs[i] = active_h
  154|         l_refs[i] = active_l
  155|         src[i] = range_src
  156| 
  157|         # Engine detect_sweep (strict inequalities on close)
  158|         swept_high = high[i] > active_h and close[i] < active_h
  159|         swept_low = low[i] < active_l and close[i] > active_l
  160|         if swept_high:
  161|             eng[i] = 1   # SHORT sweep (took highs)
  162|         elif swept_low:
  163|             eng[i] = -1  # LONG sweep (took lows)
  164| 
  165|     return eng, h_refs, l_refs, src

### scripts.research.trace_sweep_geometry:pipeline_liquidity_sweep  (scripts/research/trace_sweep_geometry.py:168-180)
  168| def pipeline_liquidity_sweep(df: pd.DataFrame) -> np.ndarray:
  169|     """Run FeaturePipeline and return liquidity_sweep aligned to raw index via _src_idx."""
  170|     from features.feature_pipeline import FeaturePipeline
  171| 
  172|     work = df.copy()
  173|     work["_src_idx"] = np.arange(len(work), dtype=np.int64)
  174|     pipe = FeaturePipeline(work)
  175|     enr, _ = pipe.run()
  176|     out = np.zeros(len(df), dtype=np.int8)
  177|     for _, row in enr.iterrows():
  178|         si = int(row["_src_idx"])
  179|         out[si] = int(row["liquidity_sweep"])
  180|     return out

### scripts.research.trace_sweep_geometry:load_engine_sweep_events  (scripts/research/trace_sweep_geometry.py:183-200)
  183| def load_engine_sweep_events(events_path: Path, n_bars: int) -> np.ndarray:
  184|     """Bars where engine admitted SWEEP (RANGE→SWEEP or SHADOW→SWEEP).
  185| 
  186|     Note: events use 1-based candle_index matching engine process_candle.
  187|     """
  188|     flags = np.zeros(n_bars, dtype=np.int8)
  189|     with events_path.open("r", encoding="utf-8") as fh:
  190|         for line in fh:
  191|             r = json.loads(line)
  192|             if r.get("event") != "STATE_TRANSITION":
  193|                 continue
  194|             if r.get("state_to") != "SWEEP":
  195|                 continue
  196|             # engine candle_index is 1-based
  197|             ci = int(r["candle_index"]) - 1
  198|             if 0 <= ci < n_bars:
  199|                 flags[ci] = 1
  200|     return flags

### scripts.research.trace_sweep_geometry:_prf  (scripts/research/trace_sweep_geometry.py:203-212)
  203| def _prf(pred: np.ndarray, truth: np.ndarray) -> tuple[float, float, float]:
  204|     pred_b = pred != 0
  205|     truth_b = truth != 0
  206|     tp = int(np.sum(pred_b & truth_b))
  207|     fp = int(np.sum(pred_b & ~truth_b))
  208|     fn = int(np.sum(~pred_b & truth_b))
  209|     prec = tp / (tp + fp) if (tp + fp) else 0.0
  210|     rec = tp / (tp + fn) if (tp + fn) else 0.0
  211|     f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
  212|     return prec, rec, f1

### scripts.research.trace_sweep_geometry:write_report  (scripts/research/trace_sweep_geometry.py:339-509)
  339| def write_report(result: dict[str, Any], path: Path) -> None:
  340|     s = result["stats"]
  341|     lines: list[str] = []
  342|     a = lines.append
  343| 
  344|     a("# SWEEP Geometry Trace — Engine vs Pipeline")
  345|     a("")
  346|     a(f"> Generated: {__import__('datetime').datetime.now().isoformat()}")
  347|     a(">")
  348|     a("> Research-only. Explains SWEEP↔RANGE residual on the CRT state resolver.")
  349|     a("")
  350|     a("## Executive summary")
  351|     a("")
  352|     a("Two **different reference frames** define a 'sweep':")
  353|     a("")
  354|     a("| Layer | Reference | Close rule | When evaluated |")
  355|     a("|-------|-----------|------------|----------------|")
  356|     a("| **Engine** `RangeDetector.detect_sweep` | HTF range `h_ref/l_ref` "
  357|       "(init: completed HTF window max/min; on HTF reset: last `atr_period` bars) | "
  358|       "`close < h_ref` / `close > l_ref` (strict) | Only in state **RANGE** "
  359|       "(state machine admits) |")
  360|     a("| **Pipeline** FM-058 `liquidity_sweep` | `prev(last_swing_*_price)` "
  361|       "causal swing k=`swing_window` | `close <= ref` / `close >= ref` | **Every bar** |")
  362|     a("")
  363|     a("Resolver SWEEP entry uses the **pipeline** flag. Confusion-matrix SWEEP↔RANGE "
  364|       "residual is therefore expected even with perfect funnel/lifecycle.")
  365|     a("")
  366| 
  367|     a("## Formula trace")
  368|     a("")
  369|     a("### Engine (`crt_engine_v2.RangeDetector`)")
  370|     a("")
  371|     a("```")
  372|     a("detect_htf_range(candles):")
  373|     a("    h_ref = max(c.high for c in candles)")
  374|     a("    l_ref = min(c.low  for c in candles)")
  375|     a("")
  376|     a("detect_sweep(candle, active_range):")
  377|     a("    swept_high = high > h_ref and close < h_ref   # → SHORT")
  378|     a("    swept_low  = low  < l_ref and close > l_ref   # → LONG")
  379|     a("```")
  380|     a("")
  381|     a("- **Init range** (`backtest` + `initialise_range`): candles = completed HTF "
  382|       f"window (`htf_candles_per_range`={result['meta']['candles_per_htf']}).")
  383|     a("- **On HTF reset** (`process_candle` ~2620): reseed from "
  384|       f"`candle_buffer[-atr_period:]` (atr_period={result['meta']['atr_period']}) "
  385|       "— **not** the 4-bar HTF window.")
  386|     a("- **State gate:** sweep only attempted when `current_state == RANGE`.")
  387|     a("- **Same-bar after reset:** fall-through allows sweep on freshly seeded range "
  388|       "(deadlock fix comment at 2626–2629).")
  389|     a("")
  390|     a("### Pipeline (`feature_pipeline.compute_structure_liquidity`)")
  391|     a("")
  392|     a("```")
  393|     a("k = swing_window  # default 2; pivot width 2k+1, causal delay k")
  394|     a("last_swing_*_price = causal delayed ffill of centered pivots")
  395|     a("ref_high = last_swing_high_price.shift(1)")
  396|     a("ref_low  = last_swing_low_price.shift(1)")
  397|     a("sweep_high = (high > ref_high) & (close <= ref_high)  # +1")
  398|     a("sweep_low  = (low  < ref_low)  & (close >= ref_low)   # -1")
  399|     a("liquidity_sweep = where(sweep_high, 1, where(sweep_low, -1, 0))")
  400|     a("sweep_detected  = liquidity_sweep != 0")
  401|     a("```")
  402|     a("")
  403|     a("- Reference = **last confirmed local pivot**, not HTF session range.")
  404|     a("- Publication delay k means ref is older than the live engine HTF box.")
  405|     a("- Evaluated on **all** bars; no RANGE state gate.")
  406|     a("")
  407| 
  408|     a("## Quantitative comparison")
  409|     a("")
  410|     a(f"| Measure | Count / value |")
  411|     a(f"|---------|---------------|")
  412|     a(f"| Bars | {s['n_bars']:,} |")
  413|     a(f"| Engine geometry fires | {s['engine_geom_n']:,} |")
  414|     a(f"| Pipeline `liquidity_sweep` fires | {s['pipeline_n']:,} |")
  415|     a(f"| Engine STATE_TRANSITION → SWEEP | {s['engine_event_n']:,} |")
  416|     a(f"| Both geometries (intersection) | {s['both_geom']:,} |")
  417|     a(f"| Engine-only geometry | {s['engine_only_geom']:,} |")
  418|     a(f"| Pipeline-only geometry | {s['pipeline_only_geom']:,} |")
  419|     a(f"| **Jaccard (engine geom ∩ pipeline)** | **{s['jaccard_geom']:.3f}** |")
  420|     a(f"| Direction agree on both | {result['direction_agree_on_both']:,} / "
  421|       f"{result['direction_agree_denom']:,} |")
  422|     a("")
  423|     a("### Against engine admitted SWEEP events")
  424|     a("")
  425|     a("| Detector | Precision | Recall | F1 |")
  426|     a("|----------|-----------|--------|-----|")
  427|     a(f"| Pipeline liquidity_sweep | {s['precision_pipe_vs_event']:.3f} | "
  428|       f"{s['recall_pipe_vs_event']:.3f} | {result['f1_pipe_vs_event']:.3f} |")
  429|     a(f"| Engine geometry (no state gate) | {s['precision_eng_geom_vs_event']:.3f} | "
  430|       f"{s['recall_eng_geom_vs_event']:.3f} | {result['f1_eng_geom_vs_event']:.3f} |")
  431|     a("")
  432|     a(f"| Event ∩ pipeline | {s['event_and_pipeline']:,} |")
  433|     a(f"| Event ∩ engine geom | {s['event_and_engine_geom']:,} |")
  434|     a(f"| Event missing from pipeline | {s['event_not_pipeline']:,} |")
  435|     a(f"| Event missing from engine geom replay | {s['event_not_engine_geom']:,} |")
  436|     a("")
  437|     a("### Range span (engine active_range when present)")
  438|     a("")
  439|     sp = result["span_stats"]
  440|     a(f"| Stat | Value |")
  441|     a(f"|------|-------|")
  442|     a(f"| Bars with range | {sp['n_with_range']:,} |")
  443|     a(f"| Mean H−L span | {sp['mean_span']:.4f} |")
  444|     a(f"| Median span | {sp['median_span']:.4f} |")
  445|     a(f"| P90 span | {sp['p90_span']:.4f} |")
  446|     a(f"| Seeded from HTF-4 | {sp['range_src_counts']['htf_seed_4']:,} |")
  447|     a(f"| Reseeded atr_period | {sp['range_src_counts']['atr_reseed_14']:,} |")
  448|     a("")
  449| 
  450|     a("## Interpretation (why resolver SWEEP↔RANGE persists)")
  451|     a("")
  452|     a("1. **Different anchors:** swing pivot ≠ HTF box. Pipeline can fire on a "
  453|       "local wick through a 5-bar pivot while price is deep inside the engine HTF range.")
  454|     a("2. **Different cadence:** pipeline fires every bar; engine only admits from RANGE "
  455|       "(and after HTF reset fall-through). Geometry fire count ≫ admitted events.")
  456|     a("3. **Close rule:** `<=` vs `<` is minor; anchor mismatch dominates.")
  457|     a("4. **Range reseed dualism (engine-internal):** init uses 4-bar HTF window; "
  458|       "HTF-change reseed uses last 14 ATR bars — refs jump in size/level.")
  459|     a("5. **Resolver implication:** funnel/lifecycle can only enforce *state legality*; "
  460|       "they cannot make last-swing sweeps equal HTF-range sweeps. SWEEP bar parity "
  461|       "requires either sharing `active_range` with the engine or a new FM that uses "
  462|       "the same HTF box.")
  463|     a("")
  464| 
  465|     a("## Sample disagreements")
  466|     a("")
  467|     for key, title in [
  468|         ("engine_only_geom", "Engine geometry only (pipeline silent)"),
  469|         ("pipeline_only_geom", "Pipeline only (engine geometry silent)"),
  470|         ("event_not_pipeline", "Engine admitted SWEEP, pipeline silent"),
  471|     ]:
  472|         a(f"### {title}")
  473|         a("")
  474|         rows = result["samples"][key]
  475|         if not rows:
  476|             a("_none_")
  477|             a("")
  478|             continue
  479|         a("| idx | HTF | high | low | close | h_ref | l_ref | eng | pipe | event |")
  480|         a("|-----|-----|------|-----|-------|-------|-------|-----|------|-------|")
  481|         for r in rows:
  482|             a(
  483|                 f"| {r['idx']} | {r['htf']} | {r['high']:.2f} | {r['low']:.2f} | "
  484|                 f"{r['close']:.2f} | {r['h_ref'] or '-'} | {r['l_ref'] or '-'} | "
  485|                 f"{r['eng_geom']} | {r['pipeline']} | {r['engine_event']} |"
  486|             )
  487|         a("")
  488| 
  489|     a("## Recommendations")
  490|     a("")
  491|     a("| Option | Effect | Cost |")
  492|     a("|--------|--------|------|")
  493|     a("| **A. Freeze** SWEEP as soft-aligned | Honest about geometry gap; keep funnel | Zero |")
  494|     a("| **B. HTF-range FM** (new feature) | Pipeline can match engine geom | Ontology + pipeline work |")
  495|     a("| **C. Feed engine `active_range` into resolver** | Exact geom if engine runs | Couples research layer to engine |")
  496|     a("| **D. Threshold-tune liquidity_sweep** | Will not close Jaccard gap | Wasted |")
  497|     a("")
  498|     a("**Recommended default:** A unless a program explicitly needs SWEEP bar-parity. "
  499|       "Do not threshold-tune (D).")
  500|     a("")
  501|     a("## Authority")
  502|     a("")
  503|     a("Research / documentation only. Does not enable `crt_state`. "
  504|       "Does not change production CRT engine.")
  505|     a("")
  506| 
  507|     path.parent.mkdir(parents=True, exist_ok=True)
  508|     path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  509|     print(f"Report written to {path}")
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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


============================== PACKET D-0569 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0569 (tier D) - root scripts.research.trace_zone_gate_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha16
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.trace_zone_gate_xauusd:main  (scripts/research/trace_zone_gate_xauusd.py:48-337)
   48| def main(argv=None) -> int:
   49|     ap = argparse.ArgumentParser(description=__doc__)
   50|     ap.add_argument("--csv", type=Path, default=_ROOT / "data" / "XAUUSD_M15.csv")
   51|     ap.add_argument("--registry", type=Path, default=_ROOT / "models" / "zone_registry.json")
   52|     ap.add_argument(
   53|         "--out-dir",
   54|         type=Path,
   55|         default=_ROOT / "results" / "analysis" / "zone_gate_xauusd_trace",
   56|     )
   57|     ap.add_argument("--threshold", type=float, default=0.25)
   58|     ap.add_argument("--top-k", type=int, default=3)
   59|     ap.add_argument("--cluster-min-n", type=int, default=2)
   60|     ap.add_argument("--spread-max", type=float, default=0.15)
   61|     ap.add_argument("--jsonl-stride", type=int, default=10, help="Write every Nth bar to scores.jsonl")
   62|     args = ap.parse_args(argv)
   63| 
   64|     csv_path: Path = args.csv if args.csv.is_absolute() else _ROOT / args.csv
   65|     reg_path: Path = args.registry if args.registry.is_absolute() else _ROOT / args.registry
   66|     out_dir: Path = args.out_dir if args.out_dir.is_absolute() else _ROOT / args.out_dir
   67|     out_dir.mkdir(parents=True, exist_ok=True)
   68| 
   69|     thresh = float(args.threshold)
   70|     top_k = int(args.top_k)
   71|     cluster_min_n = int(args.cluster_min_n)
   72|     spread_max = float(args.spread_max)
   73| 
   74|     safe_print("=== IN: data file ===")
   75|     safe_print(f"path: {csv_path}")
   76|     safe_print(f"bytes: {csv_path.stat().st_size}")
   77|     safe_print(f"sha256: {_sha16(csv_path)}")
   78| 
   79|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   80|     raw = _corpus_load(csv_path, sequence_check=False).frame()
   81|     raw.columns = [c.strip().lower() for c in raw.columns]
   82|     safe_print(f"raw_rows: {len(raw)}")
   83|     safe_print(f"raw_cols: {list(raw.columns)}")
   84|     safe_print(f"ts_range: {raw['timestamp'].iloc[0]} -> {raw['timestamp'].iloc[-1]}")
   85|     safe_print(
   86|         f"price_range close: {float(raw['close'].min()):.2f} -> {float(raw['close'].max()):.2f}"
   87|     )
   88| 
   89|     safe_print("\n=== IN: trained model ===")
   90|     reg = json.loads(reg_path.read_text(encoding="utf-8"))
   91|     safe_print(f"path: {reg_path}")
   92|     safe_print(f"sha256: {_sha16(reg_path)}")
   93|     safe_print(f"schema: {reg.get('schema_version')}")
   94|     safe_print(f"source: {reg.get('source')}")
   95|     safe_print(f"n_zones: {len(reg['zones'])}")
   96|     safe_print(f"feature_order_len: {len(reg.get('feature_order', []))}")
   97|     safe_print(f"total_weight: {sum(z.get('weight', 0) for z in reg['zones'])}")
   98|     zero_idx = list(reg["zones"][0]["meta"].get("zero_indices", []))
   99|     zero_names = [CANONICAL_FEATURE_ORDER[i] for i in zero_idx]
  100|     active_names = [CANONICAL_FEATURE_ORDER[i] for i in range(CANONICAL_FEATURE_DIM) if i not in set(zero_idx)]
  101|     safe_print(f"zeroed dims ({len(zero_names)}): {zero_names}")
  102|     safe_print(f"active dims ({len(active_names)}): {active_names}")
  103| 
  104|     safe_print("\n=== PIPELINE: FeaturePipeline.run() ===")
  105|     pipe = FeaturePipeline(raw)
  106|     df, vectors = pipe.run()
  107|     safe_print(f"enriched_rows: {len(df)}")
  108|     safe_print(f"vectors_shape: {getattr(vectors, 'shape', None)}")
  109|     safe_print(f"canonical_dim: {CANONICAL_FEATURE_DIM}")
  110| 
  111|     gate = get_zone_gate(str(reg_path), min_samples=50, top_n=top_k)
  112|     safe_print("\n=== IN: BitNetZoneGate load ===")
  113|     safe_print(f"zones_loaded: {len(gate._zones)}")
  114|     safe_print(f"enabled: {gate.enabled}")
  115|     safe_print(f"underpowered: {gate._underpowered}")
  116|     safe_print(f"top_n: {gate._top_n}")
  117| 
  118|     records: list[dict] = []
  119|     pass_n = 0
  120|     block_n = 0
  121|     scores: list[float] = []
  122|     best_zone_counts: Counter = Counter()
  123|     errors = 0
  124|     per_zone_score_accum: dict[str, list[float]] = {
  125|         z.get("id", f"z{i}"): [] for i, z in enumerate(gate._zones)
  126|     }
  127| 
  128|     for i in range(len(df)):
  129|         row = df.iloc[i]
  130|         feats: dict[str, float] = {}
  131|         ok = True
  132|         for k in CANONICAL_FEATURE_ORDER:
  133|             if k not in row.index:
  134|                 ok = False
  135|                 break
  136|             try:
  137|                 v = float(row[k])
  138|                 if not math.isfinite(v):
  139|                     ok = False
  140|                     break
  141|                 feats[k] = v
  142|             except (TypeError, ValueError):
  143|                 ok = False
  144|                 break
  145|         if not ok:
  146|             errors += 1
  147|             continue
  148| 
  149|         try:
  150|             vector = _extract_vector(filter_canonical_inputs(feats))
  151|         except Exception:
  152|             errors += 1
  153|             continue
  154| 
  155|         try:
  156|             check = gate.check(vector)
  157|             top_scores = check.get("top_scores") or []
  158|             if top_scores and len(top_scores) >= cluster_min_n:
  159|                 cluster = compute_weighted_cluster_score(top_scores, spread_max=spread_max)
  160|             else:
  161|                 cluster = float(check.get("score", 0.5))
  162| 
  163|             zone_scores = []
  164|             for z in gate._zones:
  165|                 zs = float(compute_gaussian_score(vector, z))
  166|                 zid = z.get("id", "?")
  167|                 zone_scores.append(
  168|                     {
  169|                         "id": zid,
  170|                         "score": round(zs, 6),
  171|                         "threshold": float(z.get("threshold", 0.3)),
  172|                     }
  173|                 )
  174|                 per_zone_score_accum[zid].append(zs)
  175| 
  176|             passed = cluster >= thresh
  177|             if passed:
  178|                 pass_n += 1
  179|             else:
  180|                 block_n += 1
  181|             scores.append(cluster)
  182|             best_zone_counts[str(check.get("zone_id", "?"))] += 1
  183| 
  184|             ts = str(row["timestamp"]) if "timestamp" in row.index else str(i)
  185|             close = float(row["close"]) if "close" in row.index else None
  186|             records.append(
  187|                 {
  188|                     "i": i,
  189|                     "ts": ts,
  190|                     "close": close,
  191|                     "cluster_score": round(cluster, 6),
  192|                     "passed": passed,
  193|                     "threshold": thresh,
  194|                     "best_zone_id": check.get("zone_id"),
  195|                     "best_raw_score": check.get("score"),
  196|                     "top_scores": [round(float(s), 6) for s in top_scores],
  197|                     "zone_scores": zone_scores,
  198|                     "input_active": {k: round(feats[k], 6) for k in active_names},
  199|                     "input_zeroed_sample": {k: round(feats[k], 6) for k in zero_names[:5]},
  200|                 }
  201|             )
  202|         except Exception as e:
  203|             errors += 1
  204|             if errors <= 3:
  205|                 safe_print(f"score error i={i}: {e}")
  206| 
  207|     safe_print("\n=== OUT: aggregate ===")
  208|     safe_print(f"scored_bars: {len(scores)}")
  209|     safe_print(f"errors_skipped: {errors}")
  210|     if scores:
  211|         safe_print(f"pass: {pass_n} ({100 * pass_n / len(scores):.2f}%)")
  212|         safe_print(f"block: {block_n} ({100 * block_n / len(scores):.2f}%)")
  213|         safe_print(
  214|             "score min/median/mean/max: "
  215|             f"{min(scores):.4f} / {statistics.median(scores):.4f} / "
  216|             f"{statistics.mean(scores):.4f} / {max(scores):.4f}"
  217|         )
  218|         arr = np.array(scores)
  219|         for p in (5, 25, 50, 75, 95):
  220|             safe_print(f"  p{p}: {float(np.percentile(arr, p)):.4f}")
  221|     safe_print(f"best_zone_id histogram: {dict(best_zone_counts.most_common())}")
  222| 
  223|     safe_print("\n=== OUT: per-zone mean similarity ===")
  224|     for zid, lst in per_zone_score_accum.items():
  225|         if lst:
  226|             safe_print(
  227|                 f"  {zid}: mean={statistics.mean(lst):.4f} "
  228|                 f"med={statistics.median(lst):.4f} max={max(lst):.4f} n={len(lst)}"
  229|             )
  230| 
  231|     def pick_detail():
  232|         if not records:
  233|             return []
  234|         by_score = sorted(records, key=lambda r: r["cluster_score"])
  235|         picks = [
  236|             ("first", records[0]),
  237|             ("last", records[-1]),
  238|             ("min_score", by_score[0]),
  239|             ("max_score", by_score[-1]),
  240|             ("medianish", records[len(records) // 2]),
  241|         ]
  242|         for r in reversed(records):
  243|             if r["passed"]:
  244|                 picks.append(("recent_pass", r))
  245|                 break
  246|         for r in reversed(records):
  247|             if not r["passed"]:
  248|                 picks.append(("recent_block", r))
  249|                 break
  250|         return picks
  251| 
  252|     details = pick_detail()
  253|     safe_print("\n=== OUT: detail traces (IN -> OUT) ===")
  254|     for label, r in details:
  255|         safe_print(f"\n--- {label} bar i={r['i']} ts={r['ts']} close={r['close']} ---")
  256|         safe_print(f"IN  active (25): {json.dumps(r['input_active'], separators=(',', ':'))}")
  257|         safe_print(f"IN  zeroed sample: {json.dumps(r['input_zeroed_sample'], separators=(',', ':'))}")
  258|         safe_print(f"MID zone_scores: {r['zone_scores']}")
  259|         safe_print(f"MID top_scores: {r['top_scores']}")
  260|         safe_print(
  261|             f"OUT cluster_score={r['cluster_score']} passed={r['passed']} "
  262|             f"(thr={r['threshold']}) best_zone={r['best_zone_id']} best_raw={r['best_raw_score']}"
  263|         )
  264| 
  265|     summary = {
  266|         "generated_at": datetime.now(timezone.utc).isoformat(),
  267|         "instrument": "XAUUSD",
  268|         "csv": str(csv_path).replace("\\", "/"),
  269|         "csv_sha16": _sha16(csv_path),
  270|         "registry": str(reg_path).replace("\\", "/"),
  271|         "registry_sha16": _sha16(reg_path),
  272|         "schema_version": reg.get("schema_version"),
  273|         "source": reg.get("source"),
  274|         "n_zones": len(reg["zones"]),
  275|         "config": {
  276|             "feature_cluster_similarity_cluster_threshold": thresh,
  277|             "top_k": top_k,
  278|             "cluster_min_n": cluster_min_n,
  279|             "cluster_spread_max": spread_max,
  280|             "feature_cluster_similarity_mode": "hard",
  281|         },
  282|         "raw_rows": int(len(raw)),
  283|         "enriched_rows": int(len(df)),
  284|         "scored_bars": len(scores),
  285|         "errors_skipped": errors,
  286|         "pass_n": pass_n,
  287|         "block_n": block_n,
  288|         "pass_rate": pass_n / max(1, len(scores)),
  289|         "score_stats": {
  290|             "min": float(min(scores)) if scores else None,
  291|             "median": float(statistics.median(scores)) if scores else None,
  292|             "mean": float(statistics.mean(scores)) if scores else None,
  293|             "max": float(max(scores)) if scores else None,
  294|             "p5": float(np.percentile(scores, 5)) if scores else None,
  295|             "p25": float(np.percentile(scores, 25)) if scores else None,
  296|             "p75": float(np.percentile(scores, 75)) if scores else None,
  297|             "p95": float(np.percentile(scores, 95)) if scores else None,
  298|         },
  299|         "best_zone_histogram": dict(best_zone_counts),
  300|         "per_zone_mean_score": {
  301|             zid: (statistics.mean(lst) if lst else None)
  302|             for zid, lst in per_zone_score_accum.items()
  303|         },
  304|         "zeroed_dims": zero_names,
  305|         "active_dims": active_names,
  306|         "note": (
  307|             "Zone registry trained on crypto opportunity stream (BNB-scale prices in mu). "
  308|             "XAUUSD gold prices are OOD for zeroed price dims (weight=0) but active dims still score. "
  309|             "Stored zone meta labels unread. Observation only — no promotion authority."
  310|         ),
  311|     }
  312| 
  313|     (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
  314|     detail_out = [{"label": lab, **rec} for lab, rec in details]
  315|     (out_dir / "detail_traces.json").write_text(json.dumps(detail_out, indent=2), encoding="utf-8")
  316| 
  317|     jsonl_path = out_dir / "scores.jsonl"
  318|     with jsonl_path.open("w", encoding="utf-8") as fh:
  319|         for j, r in enumerate(records):
  320|             if j % max(1, args.jsonl_stride) == 0:
  321|                 slim = {
  322|                     "i": r["i"],
  323|                     "ts": r["ts"],
  324|                     "close": r["close"],
  325|                     "cluster_score": r["cluster_score"],
  326|                     "passed": r["passed"],
  327|                     "best_zone_id": r["best_zone_id"],
  328|                     "top_scores": r["top_scores"],
  329|                 }
  330|                 fh.write(json.dumps(slim) + "\n")
  331| 
  332|     safe_print("\n=== ARTIFACTS ===")
  333|     safe_print(str(out_dir / "summary.json"))
  334|     safe_print(str(out_dir / "detail_traces.json"))
  335|     safe_print(str(jsonl_path))
  336|     safe_print("DONE")
  337|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- engines.live_engine:get_zone_gate  src/engines/live_engine.py:415  `def get_zone_gate(`  - Get (or create) the singleton BitNetZoneGate.
- engines.feature_cluster_similarity:_extract_vector  src/engines/feature_cluster_similarity.py:181  `def _extract_vector(features: dict, feature_order: list | None = None) -> list:`  - Build the scoring vector in the order the ZONE MODEL was trained on.
- engines.feature_cluster_similarity:filter_canonical_inputs  src/engines/feature_cluster_similarity.py:174  `def filter_canonical_inputs(raw: dict) -> dict:`
- engines.feature_cluster_similarity:compute_weighted_cluster_score  src/engines/feature_cluster_similarity.py:117  `def compute_weighted_cluster_score(`  - Nearest-neighbour interpolation for zone gate: weighted cluster score using the
- bitnet.zone_cosine_searcher:compute_gaussian_score  src/bitnet/zone_cosine_searcher.py:222  `def compute_gaussian_score(`  - Score a feature vector against a zone dict loaded from zone_registry.json.
TRIVIAL (omitted, <= 4 lines): _sha16

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.check[4], ?.frame[2], ?.sha256[2]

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


============================== PACKET D-0570 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0570 (tier D) - root scripts.research.train_envelope_offline:main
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
### scripts.research.train_envelope_offline:main  (scripts/research/train_envelope_offline.py:28-101)
   28| def main(argv=None) -> int:
   29|     ap = argparse.ArgumentParser(description=__doc__)
   30|     ap.add_argument("--dataset", default=None, help="clean_labels.jsonl (default BNB LATEST)")
   31|     ap.add_argument("--instrument", default="BNBUSDT")
   32|     ap.add_argument("--max-rows", type=int, default=None)
   33|     ap.add_argument("--out-dir", default=None)
   34|     args = ap.parse_args(argv)
   35| 
   36|     if args.dataset:
   37|         dataset = Path(args.dataset)
   38|         if not dataset.is_absolute():
   39|             dataset = ROOT / dataset
   40|     else:
   41|         pointer = ROOT / "results" / "clean_labels" / args.instrument / "LATEST" / "pointer.json"
   42|         if not pointer.is_file():
   43|             print(f"ERROR: no LATEST pointer at {pointer}")
   44|             return 2
   45|         dataset = Path(json.loads(pointer.read_text(encoding="utf-8"))["paths"]["dataset"])
   46| 
   47|     run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   48|     out_dir = (
   49|         Path(args.out_dir)
   50|         if args.out_dir
   51|         else ROOT / "results" / "envelope_offline" / args.instrument / run_id
   52|     )
   53|     if not out_dir.is_absolute():
   54|         out_dir = ROOT / out_dir
   55| 
   56|     print(f"[{CHARTER_ID}] protocol={REQUIRED_PROTOCOL}")
   57|     print(f"[{CHARTER_ID}] dataset={dataset}")
   58|     print(f"[{CHARTER_ID}] out={out_dir}")
   59| 
   60|     cfg = TrainConfig(
   61|         dataset_path=str(dataset),
   62|         out_dir=str(out_dir),
   63|         instrument=args.instrument,
   64|         max_rows=args.max_rows,
   65|     )
   66|     try:
   67|         bundle = run_offline_train(cfg)
   68|     except Exception as exc:  # noqa: BLE001
   69|         print(f"[{CHARTER_ID}] FAILED: {type(exc).__name__}: {exc}")
   70|         return 1
   71| 
   72|     # LATEST pointer
   73|     latest = ROOT / "results" / "envelope_offline" / args.instrument / "LATEST"
   74|     latest.mkdir(parents=True, exist_ok=True)
   75|     (latest / "pointer.json").write_text(
   76|         json.dumps(
   77|             {
   78|                 "run_id": run_id,
   79|                 "out_dir": str(out_dir),
   80|                 "charter_id": CHARTER_ID,
   81|                 "signal_rollup": bundle["signal_rollup"],
   82|                 "dataset_protocol_hash": bundle.get("dataset_protocol_hash"),
   83|                 "bundle": str(out_dir / "envelope_bundle.json"),
   84|             },
   85|             indent=2,
   86|         ),
   87|         encoding="utf-8",
   88|     )
   89| 
   90|     # durable docs summary
   91|     docs = ROOT / "docs" / "analysis" / f"envelope-offline-train-{args.instrument}.LATEST.md"
   92|     docs.write_text((out_dir / "report.md").read_text(encoding="utf-8"), encoding="utf-8")
   93|     (ROOT / "docs" / "analysis" / f"envelope-offline-train-{args.instrument}.LATEST.json").write_text(
   94|         json.dumps(bundle, indent=2), encoding="utf-8"
   95|     )
   96| 
   97|     print(f"[{CHARTER_ID}] status={bundle['status']} rollup={bundle['signal_rollup']}")
   98|     for key, h in bundle["heads"].items():
   99|         print(f"  {key}: test_ic={h['test_ic']} tag={h['tag']}")
  100|     print(f"[{CHARTER_ID}] wrote {out_dir}")
  101|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.envelope_offline.train:run_offline_train  src/research/envelope_offline/train.py:260  `def run_offline_train(cfg: TrainConfig) -> dict[str, Any]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.envelope_offline.train.TrainConfig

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


============================== PACKET D-0573 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0573 (tier D) - root scripts.research.tv_engine_odds:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _load_sidecars -> collect_unique_bars -> _ohlc_key -> odds_for -> _wilson -> _percentile
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-080: Engine-vs-TradingView OHLC agreement is exact everywhere except the daily-open bar — 30/30 divergences localize to one slot per trading day,

CODE (only these functions are under review; STUBS are context only)
### scripts.research.tv_engine_odds:main  (scripts/research/tv_engine_odds.py:444-481)
  444| def main(argv=None) -> int:
  445|     ap = argparse.ArgumentParser(
  446|         description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
  447|     )
  448|     ap.add_argument("--csv", default=DEFAULT_CSV)
  449|     ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
  450|     args = ap.parse_args(argv)
  451| 
  452|     report = build_report(args.csv)
  453| 
  454|     out_dir = Path(args.out_dir)
  455|     out_dir.mkdir(parents=True, exist_ok=True)
  456|     out_path = out_dir / "xauusd_tv_engine_odds.json"
  457|     out_path.write_text(
  458|         json.dumps(report, indent=2, sort_keys=False) + "\n", encoding="utf-8"
  459|     )
  460| 
  461|     cov = report["corpus_coverage"]
  462|     print(f"wrote {out_path}")
  463|     print(
  464|         f"  coverage: {cov['m15_bars_compared_vs_tv']}/{cov['corpus_m15_bars']} "
  465|         f"M15 corpus bars ({cov['coverage_fraction']:.1%})"
  466|     )
  467|     for tf, s in report["per_timeframe"].items():
  468|         odds = (
  469|             f"1 in {s['odds_one_divergent_in']}" if s["odds_one_divergent_in"]
  470|             else "no divergence"
  471|         )
  472|         print(
  473|             f"  {tf:>4}: {s['agreeing']}/{s['compared']} agree "
  474|             f"({s['agreement_rate']:.4%}) — {odds}"
  475|         )
  476|     if report["cross_shot_inconsistencies"]:
  477|         print(
  478|             f"  !! {len(report['cross_shot_inconsistencies'])} cross-shot "
  479|             "inconsistencies — report BLOCKED until explained"
  480|         )
  481|     return 0

### scripts.research.tv_engine_odds:build_report  (scripts/research/tv_engine_odds.py:375-441)
  375| def build_report(csv_path: str) -> dict:
  376|     sidecars = _load_sidecars()
  377|     if not sidecars:
  378|         raise SystemExit(f"no sidecars found under {SHOTS_DIR} — nothing to compare")
  379| 
  380|     unique, inconsistencies, unreconciled = collect_unique_bars(sidecars)
  381|     if not unique:
  382|         # Non-vacuity: an empty fold must fail loudly. Returning a 100%
  383|         # agreement rate over zero bars is the most flattering possible lie.
  384|         raise SystemExit(
  385|             "every sidecar was unreconciled — no per-bar rows to compare. "
  386|             f"unreconciled: {[u['shot'] for u in unreconciled]}"
  387|         )
  388| 
  389|     by_tf: dict[str, list[dict]] = defaultdict(list)
  390|     for b in unique.values():
  391|         by_tf[b["interval_min"]].append(b)
  392| 
  393|     tf_label = {"15": "M15", "240": "H4", "60": "H1", "D": "D1"}
  394|     per_timeframe = {
  395|         tf_label.get(tf, tf): odds_for(bars) for tf, bars in sorted(by_tf.items())
  396|     }
  397| 
  398|     divergent_bars = sorted(
  399|         (
  400|             {
  401|                 "interval_min": b["interval_min"],
  402|                 "broker": b["broker"],
  403|                 "utc": b["utc"],
  404|                 "abs_error": b["abs_error"],
  405|                 "delta": b["delta"],
  406|                 "shots": sorted(set(b["shots"])),
  407|             }
  408|             for b in unique.values() if b["status"] == "DIVERGENT"
  409|         ),
  410|         key=lambda r: (r["interval_min"], r["broker"]),
  411|     )
  412| 
  413|     return {
  414|         "generated_by": "scripts/research/tv_engine_odds.py",
  415|         "change_id": "CH-xauusd-tv-odds",
  416|         "what_this_measures": (
  417|             "Feed fidelity: how often the engine's MT5 XAUUSD bars and "
  418|             "TradingView's OANDA:XAUUSD bars agree, per unique "
  419|             "(timeframe, broker-timestamp). Says NOTHING about whether either "
  420|             "feed predicts price. Grants no authority (CLAUDE.md 6.5)."
  421|         ),
  422|         "method": (
  423|             "Folds the per-bar rows ALREADY computed and stored by "
  424|             "engine_data.diff_table at capture time into unique "
  425|             "(interval, broker_ts) keys. Does not re-diff, does not re-capture, "
  426|             f"and inherits MATCH_TOLERANCE={MATCH_TOLERANCE} rather than "
  427|             "restating it. Rows where only one feed has a bar are counted as "
  428|             "COVERAGE, never as agreement or disagreement."
  429|         ),
  430|         "shots_read": [d.get("shot", {}).get("name") for d in sidecars],
  431|         "unreconciled_shots": unreconciled,
  432|         "cross_shot_inconsistencies": inconsistencies,
  433|         "cross_shot_consistency": (
  434|             "CLEAN" if not inconsistencies else "INCONSISTENT_BLOCKS_REPORT"
  435|         ),
  436|         "corpus_coverage": corpus_coverage(unique, csv_path),
  437|         "per_timeframe": per_timeframe,
  438|         "pooled": odds_for(list(unique.values())),
  439|         "f080_reconciliation": naive_sum_comparison(sidecars, unique),
  440|         "divergent_bars": divergent_bars,
  441|     }

### scripts.research.tv_engine_odds:_load_sidecars  (scripts/research/tv_engine_odds.py:115-130)
  115| def _load_sidecars() -> list[dict]:
  116|     """Base sidecars only.
  117| 
  118|     Excludes `_ANNOTATED` (a different schema written by annotate.py) and any
  119|     `_PRE_*` backup snapshot -- those are pre-mutation preservation copies kept
  120|     per CLAUDE.md 6.2 rule 4, and counting one as an extra shot would inflate
  121|     every total. Same filter as htf_parent_telemetry_extract.py:130-133.
  122|     """
  123|     out = []
  124|     for p in sorted(SHOTS_DIR.glob("*.json")):
  125|         if p.stem.endswith("_ANNOTATED") or "_PRE_" in p.stem:
  126|             continue
  127|         d = json.loads(p.read_text(encoding="utf-8"))
  128|         d["_path"] = str(p.relative_to(_ROOT)).replace("\\", "/")
  129|         out.append(d)
  130|     return out

### scripts.research.tv_engine_odds:collect_unique_bars  (scripts/research/tv_engine_odds.py:139-216)
  139| def collect_unique_bars(sidecars: list[dict]) -> tuple[dict, list[dict], list[dict]]:
  140|     """Fold every shot's stored per-bar rows into one unique-bar map.
  141| 
  142|     Returns (unique, inconsistencies, unreconciled).
  143| 
  144|     `unique` is keyed by (interval_min, broker_ts) -- the pre-registered unit of
  145|     account. Where two shots cover the same key their stored OHLC must agree on
  146|     BOTH sides; a disagreement is recorded as an inconsistency rather than
  147|     resolved by last-writer-wins, because silently picking a winner would assert
  148|     an agreement that was never measured.
  149|     """
  150|     unique: dict[tuple[str, str], dict] = {}
  151|     inconsistencies: list[dict] = []
  152|     unreconciled: list[dict] = []
  153| 
  154|     for d in sidecars:
  155|         shot = d.get("shot", {})
  156|         name = shot.get("name", Path(d["_path"]).stem)
  157|         interval = str(shot.get("interval"))
  158|         evt = d.get("engine_vs_tv") or {}
  159|         rows = evt.get("rows")
  160|         if not rows:
  161|             # Recorded, never inferred: a shot with no rows is reported by name
  162|             # with whatever status it does carry (NOT_APPLICABLE, or absent on a
  163|             # sidecar predating the D-1 fix). It is NOT summed as zero.
  164|             unreconciled.append({
  165|                 "shot": name,
  166|                 "interval_min": interval,
  167|                 "status": evt.get("status", "UNKNOWN_NOT_RECORDED"),
  168|                 "reason": evt.get("reason"),
  169|             })
  170|             continue
  171| 
  172|         for row in rows:
  173|             key = (interval, row["broker"])
  174|             prev = unique.get(key)
  175|             if prev is None:
  176|                 unique[key] = {
  177|                     "interval_min": interval,
  178|                     "broker": row["broker"],
  179|                     "utc": row.get("utc"),
  180|                     "engine": row.get("engine"),
  181|                     "tv": row.get("tv"),
  182|                     "delta": row.get("delta"),
  183|                     "abs_error": row.get("abs_error"),
  184|                     "status": row["status"],
  185|                     "shots": [name],
  186|                 }
  187|                 continue
  188| 
  189|             prev["shots"].append(name)
  190|             # Both sides must match, and a present-vs-absent bar is itself a
  191|             # disagreement worth surfacing.
  192|             for side in ("engine", "tv"):
  193|                 if _ohlc_key(prev.get(side)) != _ohlc_key(row.get(side)):
  194|                     inconsistencies.append({
  195|                         "interval_min": interval,
  196|                         "broker": row["broker"],
  197|                         "side": side,
  198|                         "shots": sorted(set(prev["shots"])),
  199|                         "values": {
  200|                             "first_seen": prev.get(side),
  201|                             "conflicting": row.get(side),
  202|                         },
  203|                     })
  204|             if prev["status"] != row["status"]:
  205|                 inconsistencies.append({
  206|                     "interval_min": interval,
  207|                     "broker": row["broker"],
  208|                     "side": "status",
  209|                     "shots": sorted(set(prev["shots"])),
  210|                     "values": {
  211|                         "first_seen": prev["status"],
  212|                         "conflicting": row["status"],
  213|                     },
  214|                 })
  215| 
  216|     return unique, inconsistencies, unreconciled

### scripts.research.tv_engine_odds:odds_for  (scripts/research/tv_engine_odds.py:219-300)
  219| def odds_for(bars: list[dict]) -> dict:
  220|     """The agreement statistics for one timeframe (or the pooled set)."""
  221|     status_counts = Counter(b["status"] for b in bars)
  222|     comparable = [b for b in bars if b["status"] in _COMPARABLE]
  223|     n = len(comparable)
  224|     divergent = sum(1 for b in comparable if b["status"] == "DIVERGENT")
  225|     agreeing = n - divergent
  226| 
  227|     errors = [b["abs_error"] for b in comparable if b.get("abs_error") is not None]
  228|     lo, hi = _wilson(divergent, n)
  229| 
  230|     # Per-field: the composite L1 sums four deltas, so it cannot say WHICH field
  231|     # disagrees. F-080 already saw Close max |delta| = 0.99 against 25
  232|     # composite-DIVERGENT bars -- without this breakout that asymmetry is
  233|     # invisible and the composite reads as though all four fields diverged.
  234|     per_field = {}
  235|     for f in _FIELDS:
  236|         deltas = [
  237|             abs(b["delta"][f]) for b in comparable
  238|             if b.get("delta") and b["delta"].get(f) is not None
  239|         ]
  240|         per_field[f] = {
  241|             "n": len(deltas),
  242|             "max_abs_delta": round(max(deltas), 4) if deltas else None,
  243|             "p99_abs_delta": (
  244|                 round(_percentile(deltas, 0.99), 4) if deltas else None
  245|             ),
  246|             "median_abs_delta": (
  247|                 round(_percentile(deltas, 0.5), 4) if deltas else None
  248|             ),
  249|             "mean_abs_delta": (
  250|                 round(sum(deltas) / len(deltas), 4) if deltas else None
  251|             ),
  252|         }
  253| 
  254|     # Which single field carries the most L1 mass on the divergent bars. Reported
  255|     # as a count, not a cause -- attribution is a majority statement (F-080 found
  256|     # the open dominant in 14 of 25), never a universal one.
  257|     dominant = Counter()
  258|     for b in comparable:
  259|         if b["status"] != "DIVERGENT" or not b.get("delta"):
  260|             continue
  261|         dominant[max(_FIELDS, key=lambda f: abs(b["delta"].get(f, 0.0)))] += 1
  262| 
  263|     by_hour: dict[str, dict] = {}
  264|     for b in comparable:
  265|         hour = datetime.strptime(b["broker"], "%Y-%m-%d %H:%M").strftime("%H:%M")
  266|         slot = by_hour.setdefault(hour, {"compared": 0, "divergent": 0})
  267|         slot["compared"] += 1
  268|         if b["status"] == "DIVERGENT":
  269|             slot["divergent"] += 1
  270| 
  271|     return {
  272|         "unique_bars_seen": len(bars),
  273|         "compared": n,
  274|         "agreeing": agreeing,
  275|         "divergent": divergent,
  276|         "agreement_rate": round(agreeing / n, 6) if n else None,
  277|         "divergence_rate": round(divergent / n, 6) if n else None,
  278|         "odds_one_divergent_in": round(n / divergent, 1) if divergent else None,
  279|         "divergence_rate_wilson95": (
  280|             [round(lo, 6), round(hi, 6)] if n else None
  281|         ),
  282|         "match_tolerance_l1": MATCH_TOLERANCE,
  283|         "abs_error": {
  284|             "mean": round(sum(errors) / len(errors), 4) if errors else None,
  285|             "median": round(_percentile(errors, 0.5), 4) if errors else None,
  286|             "p99": round(_percentile(errors, 0.99), 4) if errors else None,
  287|             "max": round(max(errors), 4) if errors else None,
  288|         },
  289|         "per_field_abs_delta": per_field,
  290|         "divergent_dominant_field": dict(sorted(dominant.items())),
  291|         "status_counts": dict(sorted(status_counts.items())),
  292|         "by_broker_time_of_day": {
  293|             h: {
  294|                 **v,
  295|                 "divergence_rate": round(v["divergent"] / v["compared"], 6),
  296|             }
  297|             for h, v in sorted(by_hour.items())
  298|             if v["divergent"]
  299|         },
  300|     }

### scripts.research.tv_engine_odds:_wilson  (scripts/research/tv_engine_odds.py:85-95)
   85| def _wilson(successes: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
   86|     """Wilson score interval. Chosen over the normal approximation because the
   87|     divergence rate here is a few percent on n~1400 -- exactly where the naive
   88|     interval runs below zero and stops being reportable."""
   89|     if n == 0:
   90|         return (0.0, 0.0)
   91|     p = successes / n
   92|     denom = 1.0 + z * z / n
   93|     centre = (p + z * z / (2 * n)) / denom
   94|     half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
   95|     return (max(0.0, centre - half), min(1.0, centre + half))

### scripts.research.tv_engine_odds:_percentile  (scripts/research/tv_engine_odds.py:98-112)
   98| def _percentile(values: list[float], q: float) -> float | None:
   99|     """Linear-interpolated percentile. Deliberately not numpy: this script is a
  100|     sibling of the standalone tv_forensic tool and must run without the science
  101|     stack, same as engine_data.py does."""
  102|     if not values:
  103|         return None
  104|     s = sorted(values)
  105|     if len(s) == 1:
  106|         return s[0]
  107|     pos = q * (len(s) - 1)
  108|     lo = int(math.floor(pos))
  109|     hi = int(math.ceil(pos))
  110|     if lo == hi:
  111|         return s[lo]
  112|     return s[lo] + (s[hi] - s[lo]) * (pos - lo)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.tv_engine_odds:corpus_coverage  scripts/research/tv_engine_odds.py:303  `def corpus_coverage(unique: dict, csv_path: str) -> dict:`  - How much of the pinned month actually got compared.
- scripts.research.tv_engine_odds:naive_sum_comparison  scripts/research/tv_engine_odds.py:330  `def naive_sum_comparison(sidecars: list[dict], unique: dict) -> dict:`  - Reproduce the overlapping per-shot sum, and show what it double-counted.
TRIVIAL (omitted, <= 4 lines): _ohlc_key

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


============================== PACKET D-0578 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0578 (tier D) - root scripts.research.validate_crt_state_resolver:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_feature_vectors -> _load_dataframe -> _is_ohlcv_only -> _enrich_ohlcv -> _row_to_feature_dict -> _derive_rsi_state -> validate_resolver
- Called from: scripts.research.validate_crt_state_resolver:run_data_test, scripts.research.validate_crt_state_resolver:run_synthetic_test

CODE (only these functions are under review; STUBS are context only)
### scripts.research.validate_crt_state_resolver:main  (scripts/research/validate_crt_state_resolver.py:647-756)
  647| def main():
  648|     parser = argparse.ArgumentParser(
  649|         description="Validate CRT state resolver against market data"
  650|     )
  651|     parser.add_argument(
  652|         "--data", type=str, default=None,
  653|         help="Path to OHLCV CSV, enriched Parquet, or feature JSONL"
  654|     )
  655|     parser.add_argument(
  656|         "--config", type=str, default=None,
  657|         help="Path to CRT states config (default: configs/formulas/market_crt_states.yaml)"
  658|     )
  659|     parser.add_argument(
  660|         "--output", type=str, default=None,
  661|         help="Path to write validation report (Markdown)"
  662|     )
  663|     parser.add_argument(
  664|         "--synthetic", action="store_true", default=False,
  665|         help="Run synthetic test (also default when --data omitted)"
  666|     )
  667|     parser.add_argument(
  668|         "--threshold-tune", action="store_true", default=False,
  669|         help="Interactive threshold tuning mode"
  670|     )
  671|     parser.add_argument(
  672|         "--bars", type=int, default=5000,
  673|         help="Number of synthetic bars to generate (default: 5000)"
  674|     )
  675|     parser.add_argument(
  676|         "--reference-summary", type=str, default=None,
  677|         help="Optional CRT engine summary.json to override REFERENCE_COUNTS "
  678|              "(reads state_distribution)"
  679|     )
  680|     args = parser.parse_args()
  681| 
  682|     # Setup logging
  683|     logging.basicConfig(
  684|         level=logging.INFO,
  685|         format="%(asctime)s [%(levelname)s] %(name)s | %(message)s",
  686|     )
  687| 
  688|     # Optional reference override from engine summary
  689|     reference = dict(REFERENCE_COUNTS)
  690|     if args.reference_summary:
  691|         with open(args.reference_summary, "r", encoding="utf-8") as fh:
  692|             summary = json.load(fh)
  693|         dist = summary.get("state_distribution") or {}
  694|         if not dist:
  695|             print(f"ERROR: no state_distribution in {args.reference_summary}")
  696|             sys.exit(1)
  697|         reference = {s: int(dist.get(s, 0)) for s in ALL_STATES}
  698|         # Fill RESOLUTION/EXPIRED if engine omits them
  699|         if "RESOLUTION" not in dist:
  700|             reference["RESOLUTION"] = reference.get("EXECUTION", 0)
  701|         if "EXPIRED" not in dist:
  702|             reference["EXPIRED"] = 0
  703|         print(f"Reference counts loaded from {args.reference_summary}")
  704|         print(f"  {reference}")
  705| 
  706|     # Create resolver
  707|     print("Initializing CRT State Resolver...")
  708|     try:
  709|         resolver = CRTStateResolver(instrument="XAUUSD", config_path=args.config)
  710|         print(f"  Config: {resolver._config_path}")
  711|         print(f"  States defined: {[s['name'] for s in resolver._config['states']]}")
  712|         print(f"  Stateful features: {len(resolver._encoder.stateful_features)}")
  713|         # Confirm session is on EXECUTION
  714|         exec_when = next(
  715|             (s.get("when", {}) for s in resolver._config["states"] if s["name"] == "EXECUTION"),
  716|             {},
  717|         )
  718|         print(f"  EXECUTION predicates: {exec_when}")
  719|         range_when = next(
  720|             (s.get("when", {}) for s in resolver._config["states"] if s["name"] == "RANGE"),
  721|             {},
  722|         )
  723|         print(f"  RANGE predicates include swings: "
  724|               f"swing_high={range_when.get('swing_high')}, swing_low={range_when.get('swing_low')}")
  725|     except CRTStateResolverError as e:
  726|         print(f"ERROR initializing resolver: {e}")
  727|         sys.exit(1)
  728| 
  729|     # Run tests
  730|     reports: list[dict[str, Any]] = []
  731|     feature_vectors_for_tune: list[dict[str, float]] | None = None
  732| 
  733|     if args.data:
  734|         thr = resolver._config.get("thresholds", {})
  735|         feature_vectors_for_tune, label = load_feature_vectors(
  736|             args.data,
  737|             rsi_overbought=float(thr.get("rsi_overbought", 70)),
  738|             rsi_oversold=float(thr.get("rsi_oversold", 30)),
  739|         )
  740|         report = validate_resolver(resolver, feature_vectors_for_tune, label)
  741|         print_report(report, reference)
  742|         reports.append(report)
  743|     elif args.synthetic or not args.data:
  744|         report = run_synthetic_test(resolver, bars=args.bars)
  745|         reports.append(report)
  746| 
  747|     # Interactive tuning
  748|     if args.threshold_tune:
  749|         if feature_vectors_for_tune is None:
  750|             print("ERROR: --threshold-tune requires --data")
  751|             sys.exit(1)
  752|         interactive_tune(resolver, feature_vectors_for_tune)
  753| 
  754|     # Write report
  755|     if args.output and reports:
  756|         _write_markdown_report(reports, args.output, reference)

### scripts.research.validate_crt_state_resolver:load_feature_vectors  (scripts/research/validate_crt_state_resolver.py:468-521)
  468| def load_feature_vectors(
  469|     data_path: str,
  470|     *,
  471|     rsi_overbought: float = 70.0,
  472|     rsi_oversold: float = 30.0,
  473| ) -> tuple[list[dict[str, float]], str]:
  474|     """Load feature vectors from CSV/Parquet/JSONL.
  475| 
  476|     Returns (feature_vectors, label).
  477|     """
  478|     path = Path(data_path)
  479|     if not path.exists():
  480|         raise FileNotFoundError(f"Data file not found: {path}")
  481| 
  482|     print(f"Loading data from {path}...")
  483|     df = _load_dataframe(path)
  484|     print(f"  Raw rows: {len(df):,}  columns: {len(df.columns)}")
  485| 
  486|     if _is_ohlcv_only(df):
  487|         print("  Detected raw OHLCV — building features via FeaturePipeline")
  488|         df = _enrich_ohlcv(df)
  489|     else:
  490|         print("  Detected pre-enriched / feature_* frame")
  491| 
  492|     # Column inventory
  493|     from features.feature_schema import CANONICAL_FEATURES
  494|     present = []
  495|     for name in CANONICAL_FEATURES:
  496|         if name in df.columns or f"{_FEATURE_PREFIX}{name}" in df.columns:
  497|             present.append(name)
  498|     missing = [c for c in CANONICAL_FEATURES if c not in present]
  499|     if missing:
  500|         print(f"  WARNING: {len(missing)} canonical features missing: {missing[:12]}...")
  501|     for col in _EXTRA_STATEFUL:
  502|         has = col in df.columns or f"{_FEATURE_PREFIX}{col}" in df.columns
  503|         if not has and col != "rsi_state":
  504|             print(f"  WARNING: '{col}' absent — defaulting to 0 (predicates may under-fire)")
  505|         elif not has and col == "rsi_state":
  506|             print("  INFO: rsi_state absent — deriving from rsi_14 (FM-068)")
  507| 
  508|     feature_vectors: list[dict[str, float]] = []
  509|     cols = list(df.columns)
  510|     for _, row in df.iterrows():
  511|         feature_vectors.append(
  512|             _row_to_feature_dict(
  513|                 row, cols,
  514|                 rsi_overbought=rsi_overbought,
  515|                 rsi_oversold=rsi_oversold,
  516|             )
  517|         )
  518| 
  519|     print(f"  Built {len(feature_vectors):,} feature vectors "
  520|           f"({len(present)}/{len(CANONICAL_FEATURES)} canonical present)")
  521|     return feature_vectors, path.stem

### scripts.research.validate_crt_state_resolver:_load_dataframe  (scripts/research/validate_crt_state_resolver.py:406-429)
  406| def _load_dataframe(path: Path):
  407|     """Load OHLCV/enriched data from CSV, Parquet, or JSONL."""
  408|     import pandas as pd
  409| 
  410|     suffix = path.suffix.lower()
  411|     if suffix == ".parquet":
  412|         return pd.read_parquet(path)
  413|     if suffix == ".csv":
  414|         df = pd.read_csv(path)
  415|         # Normalize timestamp column if present
  416|         for ts_col in ("timestamp", "time", "datetime", "date"):
  417|             if ts_col in df.columns:
  418|                 df[ts_col] = pd.to_datetime(df[ts_col])
  419|                 break
  420|         return df
  421|     if suffix == ".jsonl":
  422|         rows = []
  423|         with path.open("r", encoding="utf-8") as fh:
  424|             for line in fh:
  425|                 line = line.strip()
  426|                 if line:
  427|                     rows.append(json.loads(line))
  428|         return pd.DataFrame(rows)
  429|     raise ValueError(f"Unsupported data format: {suffix} (use .csv/.parquet/.jsonl)")

### scripts.research.validate_crt_state_resolver:_is_ohlcv_only  (scripts/research/validate_crt_state_resolver.py:432-444)
  432| def _is_ohlcv_only(df) -> bool:
  433|     """True when the frame is raw candles (needs FeaturePipeline enrichment)."""
  434|     cols = {c.lower() for c in df.columns}
  435|     ohlcv = {"open", "high", "low", "close", "volume"}
  436|     has_ohlcv = ohlcv.issubset(cols)
  437|     # Already enriched if any structural feature is present (raw or feature_ prefixed)
  438|     structural = {
  439|         "liquidity_sweep", "sweep_detected", "break_of_structure",
  440|         "feature_liquidity_sweep", "feature_sweep_detected",
  441|     }
  442|     col_names = set(df.columns) | cols
  443|     already = bool(structural & col_names)
  444|     return has_ohlcv and not already

### scripts.research.validate_crt_state_resolver:_enrich_ohlcv  (scripts/research/validate_crt_state_resolver.py:447-465)
  447| def _enrich_ohlcv(df):
  448|     """Run FeaturePipeline on raw OHLCV → enriched frame + non-vector flags."""
  449|     from features.feature_pipeline import FeaturePipeline
  450| 
  451|     # Ensure lowercase OHLCV column names
  452|     rename = {c: c.lower() for c in df.columns if c.lower() in
  453|               {"open", "high", "low", "close", "volume", "timestamp", "time"}}
  454|     work = df.rename(columns=rename)
  455|     print(f"  Running FeaturePipeline on {len(work):,} OHLCV bars...")
  456|     pipeline = FeaturePipeline(work)
  457|     enriched, _vectors = pipeline.run()
  458|     print(f"  Enriched → {len(enriched):,} bars (warmup rows dropped by finalize)")
  459|     # Non-vector columns are retained on the pipeline df before finalize; re-merge if lost
  460|     for col in _EXTRA_STATEFUL:
  461|         if col not in enriched.columns and col in pipeline.df.columns:
  462|             # Align by index intersection
  463|             enriched[col] = pipeline.df.loc[enriched.index, col]
  464|     # rsi_state may not be a pipeline column — derived later from rsi_14
  465|     return enriched

### scripts.research.validate_crt_state_resolver:_row_to_feature_dict  (scripts/research/validate_crt_state_resolver.py:354-403)
  354| def _row_to_feature_dict(
  355|     row: Any,
  356|     columns: list[str],
  357|     *,
  358|     rsi_overbought: float = 70.0,
  359|     rsi_oversold: float = 30.0,
  360| ) -> dict[str, float]:
  361|     """Extract a feature dict from a DataFrame row (handles feature_ prefix)."""
  362|     from features.feature_schema import CANONICAL_FEATURES
  363| 
  364|     fv: dict[str, float] = {}
  365|     colset = set(columns)
  366| 
  367|     def _get(name: str) -> Optional[float]:
  368|         for key in (name, f"{_FEATURE_PREFIX}{name}"):
  369|             if key in colset:
  370|                 val = row[key]
  371|                 try:
  372|                     import pandas as pd
  373|                     if pd.isna(val):
  374|                         return None
  375|                 except Exception:
  376|                     pass
  377|                 return float(val)
  378|         return None
  379| 
  380|     for name in CANONICAL_FEATURES:
  381|         val = _get(name)
  382|         if val is not None:
  383|             fv[name] = val
  384| 
  385|     for name in _EXTRA_STATEFUL:
  386|         val = _get(name)
  387|         if val is not None:
  388|             fv[name] = val
  389| 
  390|     # Derive rsi_state from rsi_14 when absent (non-vector FM-068)
  391|     if "rsi_state" not in fv:
  392|         rsi = fv.get("rsi_14")
  393|         if rsi is not None:
  394|             fv["rsi_state"] = _derive_rsi_state(rsi, rsi_overbought, rsi_oversold)
  395|         else:
  396|             fv["rsi_state"] = 0.0
  397| 
  398|     # Defaults for missing non-vector flags (predicate fails closed without them)
  399|     for name in ("retest_flag", "displacement_flag"):
  400|         if name not in fv:
  401|             fv[name] = 0.0
  402| 
  403|     return fv

### scripts.research.validate_crt_state_resolver:_derive_rsi_state  (scripts/research/validate_crt_state_resolver.py:345-351)
  345| def _derive_rsi_state(rsi_14: float, overbought: float = 70.0, oversold: float = 30.0) -> float:
  346|     """Map continuous rsi_14 → rsi_state ternary (FM-068)."""
  347|     if rsi_14 > overbought:
  348|         return 1.0
  349|     if rsi_14 < oversold:
  350|         return -1.0
  351|     return 0.0

### scripts.research.validate_crt_state_resolver:validate_resolver  (scripts/research/validate_crt_state_resolver.py:272-298)
  272| def validate_resolver(
  273|     resolver: CRTStateResolver,
  274|     feature_vectors: list[dict[str, float]],
  275|     label: str = "validation",
  276| ) -> dict[str, Any]:
  277|     """Run the resolver on a sequence of feature vectors and report results."""
  278|     resolver.reset_counts()
  279|     resolver.reset_memory()
  280| 
  281|     state_sequence: list[str] = []
  282|     for fv in feature_vectors:
  283|         state = resolver.resolve(fv)
  284|         state_sequence.append(state)
  285| 
  286|     counts = resolver.counts
  287|     total = sum(counts.values())
  288| 
  289|     # Build report
  290|     report = {
  291|         "label": label,
  292|         "total_bars": total,
  293|         "counts": counts,
  294|         "transitions": resolver.transition_count,
  295|         "state_sequence_sample": state_sequence[:20],  # first 20 for inspection
  296|     }
  297| 
  298|     return report
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- scripts.research.validate_crt_state_resolver:print_report  scripts/research/validate_crt_state_resolver.py:301  `def print_report(report: dict[str, Any], reference: dict[str, int] | None = None) -> None:`  - Print a formatted validation report.
- scripts.research.validate_crt_state_resolver:run_synthetic_test  scripts/research/validate_crt_state_resolver.py:331  `def run_synthetic_test(resolver: CRTStateResolver, bars: int = 5000) -> dict[str, Any]:`  - Run the resolver on synthetic data that exercises all states.
- scripts.research.validate_crt_state_resolver:interactive_tune  scripts/research/validate_crt_state_resolver.py:551  `def interactive_tune(resolver: CRTStateResolver, feature_vectors: list[dict[str, float]]) -> None:`  - Interactive threshold tuning mode.
- scripts.research.validate_crt_state_resolver:_write_markdown_report  scripts/research/validate_crt_state_resolver.py:766  `def _write_markdown_report(`  - Write a Markdown validation report.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.crt_state_resolver:CRTStateResolver.reset_counts  src/features/crt_state_resolver.py:602  `def reset_counts(self) -> None:`  - Reset per-state counts without clearing memory.
- features.crt_state_resolver:CRTStateResolver.reset_memory  src/features/crt_state_resolver.py:606  `def reset_memory(self) -> None:`  - Reset state memory to initial (RANGE, no pending).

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


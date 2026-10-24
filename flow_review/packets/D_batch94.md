EPIC-86 TIER D batch 94 (wave D3): 12 flows, ~802 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0646 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0646 (tier D) - root tools.btcusdt_crt_v3_replay:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_internals -> score_heads [i] -> _clamp -> build_record [i] -> api_reasoning [i] -> deterministic_reasoning -> llm_should_fire
- Called from: tools.btcusdt_crt_v3_replay:run

CODE (only these functions are under review; STUBS are context only)
### tools.btcusdt_crt_v3_replay:compute_internals  (tools/btcusdt_crt_v3_replay.py:243-268)
  243| def compute_internals(bars: list[Bar], idx: int) -> dict:
  244|     """Compute the 6 scorer internals (§7.1 + Table 8)."""
  245|     c = bars[idx]
  246|     geo = candle_geometry(c.open, c.high, c.low, c.close)
  247|     prev5 = bars[idx - 5: idx] if idx >= 5 else bars[:idx]
  248|     if prev5:
  249|         avg_vol = _avg_vol(prev5)
  250|         atr = _atr_proxy(prev5)
  251|         prev_close = prev5[0].close
  252|     else:
  253|         avg_vol = c.volume
  254|         atr = geo["full_range"]
  255|         prev_close = c.close
  256| 
  257|     vol_norm  = min(c.volume / (avg_vol * 2.0), 1.0) if avg_vol > 0 else 0.0
  258|     rel_range = geo["full_range"] / atr if atr > 0 else 0.0
  259|     mom_norm  = min(abs(c.close - prev_close) / prev_close * 100.0, 1.0) if prev_close else 0.0
  260| 
  261|     return {
  262|         "body_ratio": round(geo["body_ratio"], 4),
  263|         "upper_wick": round(geo["upper_wick"], 4),
  264|         "lower_wick": round(geo["lower_wick"], 4),
  265|         "vol_norm":   round(vol_norm, 4),
  266|         "rel_range":  round(rel_range, 4),
  267|         "mom_norm":   round(mom_norm, 4),
  268|     }

### tools.btcusdt_crt_v3_replay:score_heads  (tools/btcusdt_crt_v3_replay.py:271-345)
  271| def score_heads(
  272|     phase: str,
  273|     sweep_type: Optional[str],
  274|     internals: dict,
  275|     rng: random.Random,
  276| ) -> dict:
  277|     """
  278|     Compute the four head scores per §7.3–7.6, then fuse per §7.7.
  279|     """
  280|     pw = PHASE_WEIGHTS.get(phase, 0.0)
  281|     body_ratio = internals["body_ratio"]
  282|     upper_wick = internals["upper_wick"]
  283|     lower_wick = internals["lower_wick"]
  284|     vol_norm   = internals["vol_norm"]
  285|     rel_range  = internals["rel_range"]
  286|     mom_norm   = internals["mom_norm"]
  287| 
  288|     wb = _wick_bonus(sweep_type, upper_wick, lower_wick)
  289| 
  290|     # §7.3 CRT
  291|     crt = _clamp(
  292|         pw * 0.48
  293|         + wb
  294|         + (body_ratio * 0.20 if body_ratio > 0.45 else 0.05)
  295|         + (vol_norm   * 0.09 if vol_norm   > 0.45 else 0.02)
  296|         + (0.07 if rel_range > 1.2 else 0.0)
  297|         + rng.random() * 0.05
  298|     )
  299| 
  300|     # §7.4 ZONE
  301|     zone = _clamp(
  302|         (upper_wick * 0.30 if upper_wick > 0.25 else 0.04)
  303|         + (lower_wick * 0.25 if lower_wick > 0.25 else 0.04)
  304|         + wb * 0.70
  305|         + pw * 0.38
  306|         + (0.09 if vol_norm > 0.45 else 0.02)
  307|         + rng.random() * 0.06
  308|     )
  309| 
  310|     # §7.5 RR
  311|     rr = _clamp(
  312|         (body_ratio * 0.26 if body_ratio > 0.55 else 0.06)
  313|         + pw * 0.36
  314|         + wb * 0.65
  315|         + (0.13 if vol_norm > 0.55 else 0.03)
  316|         + mom_norm * 0.10
  317|         + (0.10 if phase in ("CONFIRMATION", "EXECUTION") else 0.0)
  318|         + rng.random() * 0.05
  319|     )
  320| 
  321|     # §7.6 GAUSSIAN
  322|     gaussian = _clamp(
  323|         body_ratio * 0.24
  324|         + vol_norm * 0.15
  325|         + pw * 0.32
  326|         + wb * 0.45
  327|         + mom_norm * 0.09
  328|         + rng.random() * 0.08
  329|     )
  330| 
  331|     # §7.7 FUSION
  332|     fusion = (
  333|         crt      * FUSION_W_CRT
  334|         + gaussian * FUSION_W_GAUSSIAN
  335|         + zone     * FUSION_W_ZONE
  336|         + rr       * FUSION_W_RR
  337|     )
  338| 
  339|     return {
  340|         "crt":      round(crt, 4),
  341|         "zone":     round(zone, 4),
  342|         "rr":       round(rr, 4),
  343|         "gaussian": round(gaussian, 4),
  344|         "fusion":   round(fusion, 4),
  345|     }

### tools.btcusdt_crt_v3_replay:build_record  (tools/btcusdt_crt_v3_replay.py:408-446)
  408| def build_record(
  409|     idx: int,
  410|     bar: Bar,
  411|     phase: str,
  412|     sweep_type: Optional[str],
  413|     sweep_label: Optional[str],
  414|     internals: dict,
  415|     scores: dict,
  416|     reasoning: str,
  417|     llm_source: str,
  418|     patch_applied: Optional[str] = None,
  419|     instrument: str = _DEFAULT_INSTRUMENT,
  420| ) -> dict:
  421|     return {
  422|         "id":          idx,
  423|         "timestamp":   bar.timestamp,
  424|         "instrument":  instrument,
  425|         "candle": {
  426|             "open":   bar.open,
  427|             "high":   bar.high,
  428|             "low":    bar.low,
  429|             "close":  bar.close,
  430|             "volume": bar.volume,
  431|         },
  432|         "crt_phase":   phase,
  433|         "bitnet_scores": {
  434|             "crt":           scores["crt"],
  435|             "zone":          scores["zone"],
  436|             "rr":            scores["rr"],
  437|             "gaussian":      scores["gaussian"],
  438|             "fusion":        scores["fusion"],
  439|             "internals":     internals,
  440|             "sweep_type":    sweep_type,
  441|             "sweep_label":   sweep_label,
  442|             "patch_applied": patch_applied,
  443|         },
  444|         "llm_reasoning": reasoning,
  445|         "llm_source":    llm_source,
  446|     }

### tools.btcusdt_crt_v3_replay:api_reasoning  (tools/btcusdt_crt_v3_replay.py:389-401)
  389| def api_reasoning(*args, **kwargs) -> str:
  390|     """
  391|     Optional Ollama/Claude path. Reuses production llama_gate.llm_score()
  392|     only when --llm api is explicitly passed. Falls back to deterministic
  393|     text on any failure (matches §9.4 'none' behavior).
  394|     """
  395|     try:
  396|         from config_layer.llm_inference_client import llm_score  # noqa: F401
  397|         # Note: production llm_score returns a float — for narrative
  398|         # reasoning we keep deterministic text and just confirm reachability.
  399|         return deterministic_reasoning(*args, **kwargs)
  400|     except Exception as exc:  # pragma: no cover — depends on local server
  401|         return deterministic_reasoning(*args, **kwargs) + f" [api_unreachable: {exc}]"

### tools.btcusdt_crt_v3_replay:deterministic_reasoning  (tools/btcusdt_crt_v3_replay.py:361-386)
  361| def deterministic_reasoning(
  362|     phase: str,
  363|     sweep_type: Optional[str],
  364|     sweep_label: Optional[str],
  365|     internals: dict,
  366|     scores: dict,
  367| ) -> str:
  368|     """Rule-based 2-sentence narrative — same JSON shape as API mode (§9.1)."""
  369|     if not llm_should_fire(phase, scores["fusion"], sweep_type, internals["rel_range"]):
  370|         return "Low-activity scanning candle - no CRT signal detected."
  371| 
  372|     if sweep_type:
  373|         return (
  374|             f"{sweep_label} ({sweep_type}) detected: "
  375|             f"upper_wick={internals['upper_wick']:.3f}, "
  376|             f"lower_wick={internals['lower_wick']:.3f}, "
  377|             f"body_ratio={internals['body_ratio']:.3f}. "
  378|             f"Fusion={scores['fusion']:.3f} (crt={scores['crt']:.3f}, "
  379|             f"zone={scores['zone']:.3f}, rr={scores['rr']:.3f}, "
  380|             f"gaussian={scores['gaussian']:.3f})."
  381|         )
  382|     return (
  383|         f"Phase={phase} with body_ratio={internals['body_ratio']:.3f} and "
  384|         f"rel_range={internals['rel_range']:.3f}. "
  385|         f"Fusion={scores['fusion']:.3f} reflects directional momentum without sweep geometry."
  386|     )

### tools.btcusdt_crt_v3_replay:llm_should_fire  (tools/btcusdt_crt_v3_replay.py:352-358)
  352| def llm_should_fire(phase: str, fusion: float, sweep_type: Optional[str], rel_range: float) -> bool:
  353|     return (
  354|         phase != "SCANNING"
  355|         or fusion >= LLM_TRIGGER_FUSION
  356|         or sweep_type is not None
  357|         or rel_range > LLM_TRIGGER_REL_RANGE
  358|     )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_sweep_taxonomy:candle_geometry  src/config_layer/crt_sweep_taxonomy.py:110  `def candle_geometry(`  - Compute the per-candle geometry used by the taxonomy and the doc's scoring.
- tools.btcusdt_crt_v3_replay:_avg_vol  tools/btcusdt_crt_v3_replay.py:156  `def _avg_vol(prev5: list[Bar]) -> float:`
- tools.btcusdt_crt_v3_replay:_atr_proxy  tools/btcusdt_crt_v3_replay.py:151  `def _atr_proxy(prev5: list[Bar]) -> float:`  - ATR proxy per Table 8: mean(high - low) over prev 5.
- config_layer.crt_sweep_taxonomy:wick_bonus  src/config_layer/crt_sweep_taxonomy.py:88  `def wick_bonus(`  - Compute the wick_bonus scalar used by the doc's 4-head scoring (§7.2).
TRIVIAL (omitted, <= 4 lines): _clamp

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


============================== PACKET D-0647 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0647 (tier D) - root tools.btcusdt_crt_v3_replay:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> load_csv -> detect_phase -> _avg -> _avg_vol -> _atr_proxy -> _recent_sweep
- Called from: tools.btcusdt_crt_v3_replay:compute_internals

CODE (only these functions are under review; STUBS are context only)
### tools.btcusdt_crt_v3_replay:main  (tools/btcusdt_crt_v3_replay.py:500-573)
  500| def main(argv: Optional[list[str]] = None) -> int:
  501|     parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  502|     parser.add_argument(
  503|         "--instrument", default=_DEFAULT_INSTRUMENT,
  504|         help=f"Instrument name (default: {_DEFAULT_INSTRUMENT}). "
  505|              "Resolves to <data-dir>/{INSTRUMENT}_M15.csv unless --csv is set."
  506|     )
  507|     parser.add_argument(
  508|         "--data-dir", default=_DEFAULT_DATA_DIR,
  509|         help=f"Directory containing {{INSTRUMENT}}_M15.csv files (default: {_DEFAULT_DATA_DIR})"
  510|     )
  511|     parser.add_argument(
  512|         "--csv", default=None, type=Path,
  513|         help="Explicit CSV path — overrides --instrument + --data-dir convention"
  514|     )
  515|     parser.add_argument("--out", required=True, type=Path,
  516|                         help="Output JSON path (per-candle records)")
  517|     parser.add_argument("--llm", choices=("deterministic", "api"),
  518|                         default="deterministic",
  519|                         help="Reasoning source (default: deterministic)")
  520|     parser.add_argument(
  521|         "--start-date", default=None,
  522|         help="Filter CSV to rows whose timestamp starts with this prefix "
  523|              "(e.g. '2024-01-01'). Useful when the CSV spans multiple years."
  524|     )
  525|     parser.add_argument(
  526|         "--max-bars", default=None, type=int,
  527|         help="Truncate to at most N bars after filtering and dedup."
  528|     )
  529|     args = parser.parse_args(argv)
  530| 
  531|     instrument = args.instrument.upper()
  532| 
  533|     # Resolve CSV path: explicit --csv overrides convention
  534|     if args.csv:
  535|         csv_path = args.csv
  536|     else:
  537|         csv_path = Path(args.data_dir) / f"{instrument}_M15.csv"
  538| 
  539|     if not csv_path.exists():
  540|         candidates = sorted(Path(args.data_dir).glob("*_M15.csv")) if Path(args.data_dir).exists() else []
  541|         if candidates:
  542|             print(
  543|                 f"INFO: {csv_path} not found. Available instruments in {args.data_dir}/:",
  544|                 file=sys.stderr,
  545|             )
  546|             for c in candidates:
  547|                 print(f"  {c.stem.split('_')[0]} → {c}", file=sys.stderr)
  548|             print("Use --instrument COIN or --csv PATH to select a file.", file=sys.stderr)
  549|         else:
  550|             print(
  551|                 f"ERROR: {csv_path} not found and no *_M15.csv files in {args.data_dir}/",
  552|                 file=sys.stderr,
  553|             )
  554|         return 2
  555| 
  556|     records = run(
  557|         csv_path, args.out, args.llm,
  558|         instrument=instrument,
  559|         start_date=args.start_date,
  560|         max_bars=args.max_bars,
  561|     )
  562| 
  563|     # Summary
  564|     from collections import Counter
  565|     phase_counts = Counter(r["crt_phase"] for r in records)
  566|     sweep_counts = Counter(
  567|         r["bitnet_scores"]["sweep_type"] for r in records
  568|         if r["bitnet_scores"]["sweep_type"]
  569|     )
  570|     print(f"Records: {len(records)} → {args.out}")
  571|     print(f"Phase distribution: {dict(phase_counts)}")
  572|     print(f"Sweep types:        {dict(sweep_counts)}")
  573|     return 0

### tools.btcusdt_crt_v3_replay:run  (tools/btcusdt_crt_v3_replay.py:453-497)
  453| def run(
  454|     csv_path: Path,
  455|     out_path: Path,
  456|     llm_mode: str,
  457|     instrument: str = _DEFAULT_INSTRUMENT,
  458|     start_date: Optional[str] = None,
  459|     max_bars: Optional[int] = None,
  460| ) -> list[dict]:
  461|     bars = load_csv(csv_path, start_date=start_date, max_bars=max_bars)
  462|     rng = random.Random(42)  # §14 determinism
  463| 
  464|     records: list[dict] = []
  465|     phases: list[str] = []
  466| 
  467|     reasoner = api_reasoning if llm_mode == "api" else deterministic_reasoning
  468|     llm_source = "api" if llm_mode == "api" else "deterministic"
  469| 
  470|     for idx, bar in enumerate(bars):
  471|         phase, sweep_type, sweep_label = detect_phase(bars, idx, phases)
  472|         phases.append(phase)
  473| 
  474|         internals = compute_internals(bars, idx)
  475|         scores = score_heads(phase, sweep_type, internals, rng)
  476|         fusion = scores["fusion"]
  477| 
  478|         if llm_should_fire(phase, fusion, sweep_type, internals["rel_range"]):
  479|             reasoning = reasoner(phase, sweep_type, sweep_label, internals, scores)
  480|             source = llm_source
  481|         else:
  482|             reasoning = "Low-activity scanning candle - no CRT signal detected."
  483|             source = "skip"
  484| 
  485|         records.append(build_record(
  486|             idx=idx, bar=bar, phase=phase,
  487|             sweep_type=sweep_type, sweep_label=sweep_label,
  488|             internals=internals, scores=scores,
  489|             reasoning=reasoning, llm_source=source,
  490|             patch_applied=("FIX-v3: " + sweep_label) if sweep_type else None,
  491|             instrument=instrument,
  492|         ))
  493| 
  494|     out_path.parent.mkdir(parents=True, exist_ok=True)
  495|     with out_path.open("w") as fh:
  496|         json.dump(records, fh, indent=2)
  497|     return records

### tools.btcusdt_crt_v3_replay:load_csv  (tools/btcusdt_crt_v3_replay.py:100-140)
  100| def load_csv(
  101|     csv_path: Path,
  102|     start_date: Optional[str] = None,
  103|     max_bars: Optional[int] = None,
  104| ) -> list[Bar]:
  105|     """
  106|     Load M15 OHLCV CSV, deduplicate by timestamp (keep first), sort ascending.
  107|     Per §3.2: 'Deduplicate by timestamp - one duplicate existed at 10:00, removed'.
  108| 
  109|     Parameters
  110|     ----------
  111|     start_date : Optional[str]
  112|         If set, only rows whose timestamp starts with this prefix are kept
  113|         (e.g. "2024-01-01" → only that day's bars). Useful when the CSV spans
  114|         multiple years and you need a specific slice.
  115|     max_bars   : Optional[int]
  116|         If set, truncate to at most this many bars after dedup + sort.
  117|     """
  118|     seen: set[str] = set()
  119|     bars: list[Bar] = []
  120|     with csv_path.open("r", newline="") as fh:
  121|         reader = csv.DictReader(fh)
  122|         for row in reader:
  123|             ts = (row.get("timestamp") or row.get("datetime") or row.get("time", "")).strip()
  124|             if not ts or ts in seen:
  125|                 continue
  126|             if start_date and not ts.startswith(start_date):
  127|                 continue
  128|             seen.add(ts)
  129|             bars.append(Bar(
  130|                 timestamp=ts,
  131|                 open=float(row["open"]),
  132|                 high=float(row["high"]),
  133|                 low=float(row["low"]),
  134|                 close=float(row["close"]),
  135|                 volume=float(row.get("volume", 0.0)),
  136|             ))
  137|     bars.sort(key=lambda b: b.timestamp)
  138|     if max_bars is not None:
  139|         bars = bars[:max_bars]
  140|     return bars

### tools.btcusdt_crt_v3_replay:detect_phase  (tools/btcusdt_crt_v3_replay.py:165-232)
  165| def detect_phase(
  166|     bars: list[Bar],
  167|     idx: int,
  168|     phases: list[str],   # phases assigned for indices [0..idx-1]
  169| ) -> tuple[str, Optional[str], Optional[str]]:
  170|     """
  171|     §5.4 phase priority — with §6.2 fix: sweep taxonomy check runs BEFORE
  172|     the idx<4 lookback guard, so geometric sweeps on early candles
  173|     (e.g. Candle 1) are not silently dropped.
  174| 
  175|     Returns (phase, sweep_type, sweep_label).
  176|     """
  177|     c = bars[idx]
  178|     geo = candle_geometry(c.open, c.high, c.low, c.close)
  179| 
  180|     # PRIORITY 1 — Sweep taxonomy (BEFORE idx guard, per §13.2)
  181|     sweep_type, sweep_label = classify_sweep(
  182|         upper_wick=geo["upper_wick"],
  183|         lower_wick=geo["lower_wick"],
  184|         body_ratio=geo["body_ratio"],
  185|         bearish=geo["bearish"],
  186|     )
  187|     if sweep_type is not None:
  188|         return "SWEEP", sweep_type, sweep_label
  189| 
  190|     # Lookback-dependent rules now safe to apply
  191|     if idx < 4:
  192|         return "SCANNING", None, None
  193| 
  194|     prev4 = bars[idx - 4: idx]
  195|     prev5 = bars[idx - 5: idx] if idx >= 5 else bars[:idx]
  196| 
  197|     range_high = max(b.high for b in prev4)
  198|     range_low  = min(b.low  for b in prev4)
  199|     avg_body   = _avg([abs(b.close - b.open) for b in prev4])
  200|     avg_vol    = _avg_vol(prev5) if prev5 else 0.0
  201|     atr        = _atr_proxy(prev5) if prev5 else (geo["full_range"] or 0.001)
  202|     rel_range  = geo["full_range"] / atr if atr > 0 else 0.0
  203|     body       = abs(c.close - c.open)
  204|     vol_spike  = c.volume > avg_vol * 1.5
  205| 
  206|     # PRIORITY 2 — RETEST after recent sweep
  207|     if _recent_sweep(phases) and rel_range > 1.3 and geo["body_ratio"] > 0.38:
  208|         return "RETEST", None, None
  209| 
  210|     # PRIORITY 3 / 4 — Range boundary violations
  211|     if c.high > range_high * 1.001 and c.close < range_high:
  212|         return ("SWEEP" if vol_spike else "RETEST"), None, None
  213|     if c.low < range_low * 0.999 and c.close > range_low:
  214|         return ("SWEEP" if vol_spike else "RETEST"), None, None
  215| 
  216|     # PRIORITY 5 — CONFIRMATION
  217|     prev_phase = phases[-1] if phases else "SCANNING"
  218|     if prev_phase == "SWEEP" and geo["body_ratio"] > 0.56 and body > avg_body * 0.75:
  219|         return "CONFIRMATION", None, None
  220| 
  221|     # PRIORITY 6 — EXECUTION
  222|     # Note: Table 5 of the doc states "> 1.2" but the §15 worked example shows
  223|     # EXECUTION at rel_range=1.1506 — the actual production threshold was > 1.1.
  224|     if geo["body_ratio"] > 0.63 and rel_range > 1.1 and body > avg_body and idx >= 2:
  225|         return "EXECUTION", None, None
  226| 
  227|     # PRIORITY 7 — RANGE
  228|     if geo["body_ratio"] < 0.55 and rel_range < 1.1:
  229|         return "RANGE", None, None
  230| 
  231|     # PRIORITY 8 — default
  232|     return "SCANNING", None, None
STUBS (callees outside this flow - signature + first docstring line only)
- tools.btcusdt_crt_v3_replay:compute_internals  tools/btcusdt_crt_v3_replay.py:243  `def compute_internals(bars: list[Bar], idx: int) -> dict:`  - Compute the 6 scorer internals (§7.1 + Table 8).
- tools.btcusdt_crt_v3_replay:score_heads  tools/btcusdt_crt_v3_replay.py:271  `def score_heads(`  - Compute the four head scores per §7.3–7.6, then fuse per §7.7.
- tools.btcusdt_crt_v3_replay:llm_should_fire  tools/btcusdt_crt_v3_replay.py:352  `def llm_should_fire(phase: str, fusion: float, sweep_type: Optional[str], rel_range: float) -> bool:`
- tools.btcusdt_crt_v3_replay:build_record  tools/btcusdt_crt_v3_replay.py:408  `def build_record(`
- config_layer.crt_sweep_taxonomy:candle_geometry  src/config_layer/crt_sweep_taxonomy.py:110  `def candle_geometry(`  - Compute the per-candle geometry used by the taxonomy and the doc's scoring.
- config_layer.crt_sweep_taxonomy:classify_sweep  src/config_layer/crt_sweep_taxonomy.py:53  `def classify_sweep(`  - Classify a candle's geometry per Section 5.3 of the handover doc.
TRIVIAL (omitted, <= 4 lines): _avg, _avg_vol, _atr_proxy, _recent_sweep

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


============================== PACKET D-0648 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0648 (tier D) - root tools.feature_audit.audit_primitives:ema_first
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ema_first -> sma [i] -> true_range [i] -> pivots [i] -> publish [i] -> lifecycle [i] -> active_levels_before_bar [i] -> roll_any [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.audit_primitives:ema_first  (tools/feature_audit/audit_primitives.py:11-17)
   11| def ema_first(x, span):
   12|     """EMA seeded with the first value (pandas ewm(adjust=False))."""
   13|     x = np.asarray(x, float); n = len(x); a = 2 / (span + 1)
   14|     out = np.full(n, np.nan); idx = np.where(~np.isnan(x))[0]; s = idx[0]; out[s] = x[s]
   15|     for i in range(s + 1, n):
   16|         out[i] = a * x[i] + (1 - a) * out[i - 1]
   17|     return out

### tools.feature_audit.audit_primitives:sma  (tools/feature_audit/audit_primitives.py:20-26)
   20| def sma(x, w):
   21|     x = np.asarray(x, float); n = len(x); out = np.full(n, np.nan)
   22|     for i in range(w - 1, n):
   23|         seg = x[i - w + 1:i + 1]
   24|         if not np.isnan(seg).any():
   25|             out[i] = seg.sum() / w
   26|     return out

### tools.feature_audit.audit_primitives:pivots  (tools/feature_audit/audit_primitives.py:36-46)
   36| def pivots(x, kind, k, strict=False):
   37|     """Centered pivot at t over t-k..t+k (full window). Registered rule: equal to the extreme (ties count).
   38|     strict=True: the textbook fractal, strictly beyond every neighbour."""
   39|     x = np.asarray(x, float); n = len(x); out = np.zeros(n, dtype=int)
   40|     for t in range(k, n - k):
   41|         seg = x[t - k:t + k + 1]; others = np.delete(seg, k)
   42|         if kind == "high":
   43|             out[t] = int(x[t] > others.max()) if strict else int(x[t] == seg.max())
   44|         else:
   45|             out[t] = int(x[t] < others.min()) if strict else int(x[t] == seg.min())
   46|     return out

### tools.feature_audit.audit_primitives:publish  (tools/feature_audit/audit_primitives.py:49-58)
   49| def publish(piv, x, k):
   50|     """FC1-A causal publication: flag at i = pivot at i-k; last swing price at i = latest pivot price at or before i-k."""
   51|     n = len(x); flag = np.zeros(n, dtype=int); last = np.full(n, np.nan); lastc = np.full(n, np.nan); cur = np.nan
   52|     for t in range(n):
   53|         if piv[t] == 1:
   54|             cur = x[t]
   55|         lastc[t] = cur
   56|     for i in range(k, n):
   57|         flag[i] = piv[i - k]; last[i] = lastc[i - k]
   58|     return flag, last

### tools.feature_audit.audit_primitives:lifecycle  (tools/feature_audit/audit_primitives.py:61-90)
   61| def lifecycle(h, l, c, sh, sl, k):
   62|     """MKT-E01 level book. A level is added at publication (bar i, price at i-k) and tested from bar i on.
   63|     UPPER: swept if high > L and close < L, else broken if close > L. LOWER mirrored. A level ends either way.
   64|     Returns (up, down, up_levels, down_levels): per-bar event flags and the swept prices on that bar."""
   65|     n = len(c); active = []
   66|     up = np.zeros(n, dtype=int); down = np.zeros(n, dtype=int)
   67|     up_lv = [[] for _ in range(n)]; dn_lv = [[] for _ in range(n)]
   68|     for i in range(n):
   69|         if i - k >= 0 and sh[i] == 1:
   70|             active.append((h[i - k], "U"))
   71|         if i - k >= 0 and sl[i] == 1:
   72|             active.append((l[i - k], "L"))
   73|         keep = []
   74|         for price, side in active:
   75|             if side == "U":
   76|                 if h[i] > price and c[i] < price:
   77|                     up[i] = 1; up_lv[i].append(price)
   78|                 elif c[i] > price:
   79|                     pass
   80|                 else:
   81|                     keep.append((price, side))
   82|             else:
   83|                 if l[i] < price and c[i] > price:
   84|                     down[i] = 1; dn_lv[i].append(price)
   85|                 elif c[i] < price:
   86|                     pass
   87|                 else:
   88|                     keep.append((price, side))
   89|         active = keep
   90|     return up, down, up_lv, dn_lv

### tools.feature_audit.audit_primitives:active_levels_before_bar  (tools/feature_audit/audit_primitives.py:93-113)
   93| def active_levels_before_bar(h, l, c, sh, sl, k):
   94|     """Same MKT-E01 book as `lifecycle`, but returns, for each bar i, the prices of the levels still
   95|     ACTIVE at the open of bar i (after bar i-1 was processed; levels published on bar i are not yet known)."""
   96|     n = len(c); active = []; snap = [[] for _ in range(n)]
   97|     for i in range(n):
   98|         snap[i] = [p for p, _ in active]
   99|         if i - k >= 0 and sh[i] == 1:
  100|             active.append((h[i - k], "U"))
  101|         if i - k >= 0 and sl[i] == 1:
  102|             active.append((l[i - k], "L"))
  103|         keep = []
  104|         for price, side in active:
  105|             if side == "U":
  106|                 if (h[i] > price and c[i] < price) or c[i] > price:
  107|                     continue
  108|             else:
  109|                 if (l[i] < price and c[i] > price) or c[i] < price:
  110|                     continue
  111|             keep.append((price, side))
  112|         active = keep
  113|     return snap
TRIVIAL (omitted, <= 4 lines): true_range, roll_any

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


============================== PACKET D-0649 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0649 (tier D) - root tools.feature_audit.candle_images_data:walk
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): walk
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.candle_images_data:walk  (tools/feature_audit/candle_images_data.py:91-96)
   91| def walk(x, key=None):
   92|     if isinstance(x, dict):
   93|         if isinstance(x.get("id"), str) and x["id"].startswith("FM-") and key: FM.setdefault(key, (x["id"], x.get("formula")))
   94|         for k, v in x.items(): walk(v, k)
   95|     elif isinstance(x, list):
   96|         for v in x: walk(v)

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


============================== PACKET D-0650 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0650 (tier D) - root tools.feature_audit.disp_data:walk
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): walk -> refs [i] -> add [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.disp_data:walk  (tools/feature_audit/disp_data.py:52-57)
   52| def walk(x):
   53|     if isinstance(x, dict):
   54|         if isinstance(x.get("id"), str) and x["id"].startswith("FM-"): REG.setdefault(x["id"], x.get("formula"))
   55|         for v in x.values(): walk(v)
   56|     elif isinstance(x, list):
   57|         for v in x: walk(v)
TRIVIAL (omitted, <= 4 lines): refs, add

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0651 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0651 (tier D) - root tools.feature_audit.divergence_data:ema
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ema -> sma [i] -> rma [i] -> zroll [i] -> rank_regime [i] -> roll_quantile [i] -> rsi_from [i] -> agrees [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.divergence_data:ema  (tools/feature_audit/divergence_data.py:28-36)
   28| def ema(x, span, seed="first"):
   29|     a = 2 / (span + 1); out = np.full(n, np.nan)
   30|     idx = np.where(~np.isnan(x))[0]; s = idx[0]
   31|     if seed == "first":
   32|         out[s] = x[s]; start = s + 1
   33|     else:                                        # SMA of the first `span` valid values (TradingView ta.ema)
   34|         out[s + span - 1] = x[s:s + span].mean(); start = s + span
   35|     for i in range(start, n): out[i] = a * x[i] + (1 - a) * out[i - 1]
   36|     return out

### tools.feature_audit.divergence_data:sma  (tools/feature_audit/divergence_data.py:37-42)
   37| def sma(x, w):
   38|     out = np.full(n, np.nan)
   39|     for i in range(w - 1, n):
   40|         seg = x[i - w + 1:i + 1]
   41|         if not np.isnan(seg).any(): out[i] = seg.sum() / w
   42|     return out

### tools.feature_audit.divergence_data:zroll  (tools/feature_audit/divergence_data.py:47-53)
   47| def zroll(x, w):
   48|     out = np.full(n, np.nan)
   49|     for i in range(w - 1, n):
   50|         seg = x[i - w + 1:i + 1]
   51|         if np.isnan(seg).any(): continue
   52|         m = seg.mean(); sd = np.sqrt(((seg - m) ** 2).sum() / (w - 1)); out[i] = (x[i] - m) / (sd + 1e-9)
   53|     return out

### tools.feature_audit.divergence_data:rank_regime  (tools/feature_audit/divergence_data.py:54-61)
   54| def rank_regime(a, N, lo, hi):
   55|     out = np.full(n, np.nan)
   56|     for i in range(n):
   57|         if np.isnan(a[i]): continue
   58|         seg = a[max(0, i - N + 1):i + 1]; seg = seg[~np.isnan(seg)]
   59|         pct = ((seg < a[i]).sum() + ((seg == a[i]).sum() + 1) / 2) / len(seg)
   60|         out[i] = 0 if pct < lo else (1 if pct < hi else 2)
   61|     return out

### tools.feature_audit.divergence_data:roll_quantile  (tools/feature_audit/divergence_data.py:62-69)
   62| def roll_quantile(x, w, minp, q):
   63|     out = np.full(n, np.nan)
   64|     for i in range(n):
   65|         seg = x[max(0, i - w + 1):i + 1]; seg = seg[~np.isnan(seg)]
   66|         if len(seg) >= minp:
   67|             s = np.sort(seg); pos = q * (len(s) - 1); lo_ = int(np.floor(pos)); hi_ = int(np.ceil(pos))
   68|             out[i] = s[lo_] + (s[hi_] - s[lo_]) * (pos - lo_)
   69|     return out
TRIVIAL (omitted, <= 4 lines): rma, rsi_from, agrees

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


============================== PACKET D-0652 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0652 (tier D) - root tools.feature_audit.divergence_data:walk
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): walk -> refs [i] -> add_branch [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.divergence_data:walk  (tools/feature_audit/divergence_data.py:121-127)
  121| def walk(x, key=None):
  122|     if isinstance(x, dict):
  123|         if isinstance(x.get("id"), str) and x["id"].startswith("FM-"):
  124|             REG.setdefault(x["id"], {"name": key, "formula": x.get("formula")})
  125|         for k, vv in x.items(): walk(vv, k)
  126|     elif isinstance(x, list):
  127|         for vv in x: walk(vv, key)

### tools.feature_audit.divergence_data:add_branch  (tools/feature_audit/divergence_data.py:158-171)
  158| def add_branch(col, bid, kind, title, formula, stats, decision_label, decision_count, alt_full=None, alt_is_rows=False, note=None,
  159|                mask=None, follows=None):
  160|     """decision_count > 0 opens the branch. alt_full: branch series (raw-row indexed unless alt_is_rows).
  161|     mask: per-emitted-row booleans marking bars where the decision-relevant reading changes (shaded on the chart).
  162|     follows: id of the branch whose decision this one shares."""
  163|     b = {"id": bid, "kind": kind, "title": title, "formula": formula, "stats": stats,
  164|          "decision_label": decision_label, "decision_count": int(decision_count), "open": bool(decision_count > 0), "note": note,
  165|          "follows": follows}
  166|     if alt_full is not None:
  167|         series = alt_full if alt_is_rows else alt_full[ROWS]
  168|         b["window"] = [float(x) for x in series[WIN]]
  169|     if mask is not None:
  170|         b["window_mask"] = [bool(x) for x in np.asarray(mask)[WIN]]
  171|     out["features"][col]["branches"].append(b)
TRIVIAL (omitted, <= 4 lines): refs

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0653 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0653 (tier D) - root tools.feature_audit.h4_loader:load_h4_utc
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_h4_utc -> load_h4_file_time [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.h4_loader:load_h4_utc  (tools/feature_audit/h4_loader.py:15-22)
   15| def load_h4_utc():
   16|     resolved = require_reviewed_clock("data/mt5/XAUUSD_H4.csv")
   17|     raw = pd.read_csv(H4_PATH)
   18|     raw["timestamp"] = to_utc_series(pd.to_datetime(raw["timestamp"]), resolved.clock)
   19|     # Same tag corpus_store.frame() sets (corpus_store.py:625). Without it FeaturePipeline falls back
   20|     # to the UTC calendar (feature_pipeline.py:475-478) instead of fx_metals (17:00 New York day).
   21|     raw.attrs["instrument"] = "XAUUSD"
   22|     return raw, resolved.clock.clock_id
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.clock_registry:require_reviewed_clock  src/data_ingestion/clock_registry.py:426  `def require_reviewed_clock(`  - Raise `ClockProvenanceError` unless this corpus has a reviewed, SHA-matching record naming
- data_ingestion.clock_contract:to_utc_series  src/data_ingestion/clock_contract.py:205  `def to_utc_series(ts, clock: ClockDef):`  - Vectorized `to_utc_scalar` for a naive datetime64 pandas Series (index preserved).
TRIVIAL (omitted, <= 4 lines): load_h4_file_time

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


============================== PACKET D-0654 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0654 (tier D) - root tools.feature_audit.liquidity_data:nearest
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): nearest -> walk [i] -> refs [i] -> add [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.liquidity_data:walk  (tools/feature_audit/liquidity_data.py:47-52)
   47| def walk(x):
   48|     if isinstance(x, dict):
   49|         if isinstance(x.get("id"), str) and x["id"].startswith("FM-"): REG.setdefault(x["id"], x.get("formula"))
   50|         for v in x.values(): walk(v)
   51|     elif isinstance(x, list):
   52|         for v in x: walk(v)
TRIVIAL (omitted, <= 4 lines): nearest, refs, add

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0656 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0656 (tier D) - root tools.feature_audit.rejection_data:blocks
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): blocks -> features [i] -> tanh_dist -> walk [i] -> refs [i] -> add [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.rejection_data:blocks  (tools/feature_audit/rejection_data.py:38-64)
   38| def blocks(window, textbook=False):
   39|     """Per bar: latest live (bull_lo, bull_hi) and (bear_lo, bear_hi), or None.
   40|     Registered kill: bear dies on a later close > high OR a later high >= body top (any trade into the wick);
   41|     bull mirrored. textbook=True: dies only on a close beyond the wick extreme."""
   42|     bull_z = [None] * n; bear_z = [None] * n
   43|     for i in range(n):
   44|         s = max(0, i - window + 1)
   45|         bull = bear = None
   46|         for j in range(i - K, s + K - 1, -1):
   47|             a, b = j + K + 1, i                       # bars after the confirming window
   48|             if bear is None and ph[j] and upper[j] > 0:
   49|                 top = h[j] - upper[j]
   50|                 if textbook:
   51|                     dead = a <= b and np.any(c[a:b + 1] > h[j])
   52|                 else:
   53|                     dead = a <= b and (np.any(c[a:b + 1] > h[j]) or np.any(h[a:b + 1] >= top))
   54|                 if not dead: bear = (top, h[j])
   55|             if bull is None and pl[j] and lower[j] > 0:
   56|                 bot = l[j] + lower[j]
   57|                 if textbook:
   58|                     dead = a <= b and np.any(c[a:b + 1] < l[j])
   59|                 else:
   60|                     dead = a <= b and (np.any(c[a:b + 1] < l[j]) or np.any(l[a:b + 1] <= bot))
   61|                 if not dead: bull = (l[j], bot)
   62|             if bull is not None and bear is not None: break
   63|         bull_z[i], bear_z[i] = bull, bear
   64|     return bull_z, bear_z

### tools.feature_audit.rejection_data:features  (tools/feature_audit/rejection_data.py:66-72)
   66| def features(bull_z, bear_z):
   67|     bp = np.array([z is not None for z in bull_z], float); rp = np.array([z is not None for z in bear_z], float)
   68|     bd = np.array([0.0 if z is None else tanh_dist(c[i], z[1], atr_i[i], 1) for i, z in enumerate(bull_z)])
   69|     rd = np.array([0.0 if z is None else tanh_dist(c[i], z[0], atr_i[i], -1) for i, z in enumerate(bear_z)])
   70|     inside_bull = np.array([z is not None and z[0] <= c[i] <= z[1] for i, z in enumerate(bull_z)])
   71|     inside_bear = np.array([z is not None and z[0] <= c[i] <= z[1] for i, z in enumerate(bear_z)])
   72|     return bp, rp, bd, rd, inside_bull, inside_bear

### tools.feature_audit.rejection_data:walk  (tools/feature_audit/rejection_data.py:79-84)
   79| def walk(x):
   80|     if isinstance(x, dict):
   81|         if isinstance(x.get("id"), str) and x["id"].startswith("FM-"): REG.setdefault(x["id"], x.get("formula"))
   82|         for v in x.values(): walk(v)
   83|     elif isinstance(x, list):
   84|         for v in x: walk(v)
TRIVIAL (omitted, <= 4 lines): tanh_dist, refs, add

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0657 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0657 (tier D) - root tools.feature_audit.render_divergence:feature_block
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): feature_block -> chart -> fmtv -> trunk_status -> checklist -> agrees -> refs_html -> branch_panel
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.render_divergence:feature_block  (tools/feature_audit/render_divergence.py:147-168)
  147| def feature_block(col):
  148|     f = F[col]
  149|     trunk = (f'<div class="col trunk-col"><span class="coltag">Trunk · registered</span>'
  150|              f'<code class="formula">{esc(f["registered"] or "")}</code><p class="plain">{esc(f["plain"])}</p>'
  151|              f'{chart(col, [(f["window_pipe"], "trunk")], dots=f["window_mine"], label=col + " pipeline line and recompute dots")}'
  152|              f'<div class="keyrow"><span><i class="kl trl2"></i>pipeline</span><span><i class="dk"></i>recompute from OHLC</span></div>'
  153|              f'<dl class="facts"><dt>Pipeline vs recompute</dt><dd>{trunk_status(col, f)}</dd></dl>{checklist(col, f)}{refs_html(f)}</div>')
  154|     opened = [b for b in f["branches"] if b["open"]]
  155|     closed = [b for b in f["branches"] if not b["open"]]
  156|     def closed_head(b):
  157|         if b.get("resolved"):
  158|             return f'<span class="chip c-decided">resolved</span> {KIND_LABEL[b["kind"]]} · {esc(b["title"])} ({esc(b["decision_label"])})'
  159|         return f'<span class="chip c-closed">closed</span> {KIND_LABEL[b["kind"]]} · {esc(b["title"])}: 0 bars change ({esc(b["decision_label"])})'
  160|     closed_html = "".join(
  161|         f'<details class="closed"><summary>{closed_head(b)}</summary>'
  162|         f'<code class="formula">{esc(b["formula"])}</code><dl class="facts">{"".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in b["stats"].items())}</dl>'
  163|         f'{f"<p class=note>{esc(b["note"])}</p>" if b.get("note") else ""}</details>' for b in closed)
  164|     branches = "".join(branch_panel(col, f, b) for b in opened)
  165|     wide = "cols" if opened else "cols single"
  166|     return (f'<section class="feature" id="{esc(f["fm"])}"><div class="fhead"><span class="fmid">{esc(f["fm"])}</span><h3>{esc(col)}</h3>'
  167|             f'{"".join(f"<span class=\"chip c-{b["kind"]}\">{KIND_LABEL[b["kind"]]} branch open</span>" for b in opened)}</div>'
  168|             f'<div class="{wide}">{trunk}{"<div class=bstack>" + branches + "</div>" if opened else ""}</div>{closed_html}</section>')

### tools.feature_audit.render_divergence:chart  (tools/feature_audit/render_divergence.py:36-87)
   36| def chart(col, lines, dots=None, mask=None, candles=True, label=""):
   37|     Wd = 340; top_h = 86 if candles else 0; gap = 8 if candles else 4; bot_h = 104; lab = 15
   38|     H = top_h + gap + bot_h + lab
   39|     x0, x1 = 6, Wd - (58 if col == "session" else 76 if col == "crt_state_resolved" else 40); step = (x1 - x0) / NB
   40|     xs = [x0 + step * (i + 0.5) for i in range(NB)]
   41|     out = []
   42|     if candles:
   43|         hi, lo = max(W["h"]), min(W["l"]); yp = lambda p: 4 + (hi - p) / (hi - lo) * (top_h - 8)
   44|         for i in range(NB):
   45|             o, h, l, c = W["o"][i], W["h"][i], W["l"][i], W["c"][i]; k = "up" if c >= o else "dn"
   46|             t, b = yp(max(o, c)), yp(min(o, c))
   47|             out.append(f'<line x1="{xs[i]:.1f}" y1="{yp(h):.1f}" x2="{xs[i]:.1f}" y2="{yp(l):.1f}" class="wk {k}"/>'
   48|                        f'<rect x="{xs[i]-step*0.32:.1f}" y="{t:.1f}" width="{step*0.64:.1f}" height="{max(b-t,0.8):.1f}" class="bd {k}"/>')
   49|     vals = [v for s, _ in lines for v in s if v == v] + ([v for v in dots if v == v] if dots else [])
   50|     vmin, vmax = (min(vals), max(vals)) if vals else (0, 1)
   51|     guides = []
   52|     if col == "rsi_14": vmin, vmax, guides = 0.0, 100.0, [30.0, 70.0]
   53|     elif col in ("volatility_regime",): vmin, vmax, guides = -0.3, 2.3, [0.0, 1.0, 2.0]
   54|     elif col in ("trend_bias",): vmin, vmax, guides = -1.3, 1.3, [-1.0, 0.0, 1.0]
   55|     elif col == "volume_spike" or col in FLAGS01: vmin, vmax, guides = -0.2, 1.2, [0.0, 1.0]
   56|     elif col in SIGNED: vmin, vmax, guides = -1.3, 1.3, [-1.0, 0.0, 1.0]
   57|     elif col == "session": vmin, vmax, guides = -0.4, 4.4, [0.0, 1.0, 2.0, 3.0, 4.0]
   58|     elif col == "hour_of_day": vmin, vmax, guides = -1.0, 24.0, [0.0, 6.0, 12.0, 18.0]
   59|     elif col == "crt_state_resolved":
   60|         used = sorted({int(v) for s, _ in lines for v in s if v == v})
   61|         vmin, vmax, guides = min(used) - 0.4, max(used) + 0.4, [float(u) for u in used]
   62|     else:
   63|         pad = (vmax - vmin) * 0.08 or 1.0; vmin, vmax = vmin - pad, vmax + pad
   64|         if vmin < 0 < vmax: guides = [0.0]
   65|         if col == "volatility_ratio" and vmin < 1 < vmax: guides.append(1.0)
   66|     by = top_h + gap; yv = lambda v: by + (vmax - v) / (vmax - vmin) * bot_h
   67|     out.append(f'<rect x="{x0}" y="{by}" width="{x1-x0}" height="{bot_h}" class="panel"/>')
   68|     if mask:
   69|         for i, m in enumerate(mask):
   70|             if m: out.append(f'<rect x="{xs[i]-step/2:.1f}" y="{by}" width="{step:.1f}" height="{bot_h}" class="zdiff"><title>{esc(W["ts"][i][:16])}: decision reading differs</title></rect>')
   71|     for g in guides:
   72|         lab = (SESSION_NAMES.get(int(g), "") if col == "session" else f"{int(g):02d}h" if col == "hour_of_day"
   73|                else CRT_NAMES[int(g)] if col == "crt_state_resolved" and int(g) < len(CRT_NAMES) else fmtv(g))
   74|         out.append(f'<line x1="{x0}" y1="{yv(g):.1f}" x2="{x1}" y2="{yv(g):.1f}" class="guide"/><text x="{x1+4}" y="{yv(g)+3:.1f}" class="ax">{esc(lab)}</text>')
   75|     if not guides or col not in ({"rsi_14", "volatility_regime", "trend_bias", "volume_spike", "session", "hour_of_day", "crt_state_resolved"} | FLAGS01 | SIGNED):
   76|         out.append(f'<text x="{x1+4}" y="{by+9}" class="ax">{fmtv(vmax)}</text><text x="{x1+4}" y="{by+bot_h}" class="ax">{fmtv(vmin)}</text>')
   77|     step_kind = col in DISCRETE
   78|     for series, cls in lines:
   79|         if step_kind:
   80|             pts = " ".join(f"{xs[i]-step/2:.1f},{yv(v):.1f} {xs[i]+step/2:.1f},{yv(v):.1f}" for i, v in enumerate(series) if v == v)
   81|         else:
   82|             pts = " ".join(f"{xs[i]:.1f},{yv(v):.1f}" for i, v in enumerate(series) if v == v)
   83|         out.append(f'<polyline points="{pts}" class="{cls}"/>')
   84|     if dots:
   85|         out += [f'<circle cx="{xs[i]:.1f}" cy="{yv(v):.1f}" r="1.5" class="dot"/>' for i, v in enumerate(dots) if v == v]
   86|     out.append(f'<text x="{x0}" y="{H-3}" class="ax">{esc(W["ts"][0][:10])}</text><text x="{x1}" y="{H-3}" class="ax" text-anchor="end">{esc(W["ts"][-1][:16])}</text>')
   87|     return f'<svg viewBox="0 0 {Wd} {H}" class="chart" role="img" aria-label="{esc(label)}">{"".join(out)}</svg>'

### tools.feature_audit.render_divergence:fmtv  (tools/feature_audit/render_divergence.py:21-29)
   21| def fmtv(v):
   22|     if v is None or v != v: return "–"
   23|     a = abs(v)
   24|     if a >= 1000: return f"{v:,.0f}"
   25|     if a >= 100: return f"{v:,.1f}"
   26|     if a >= 1: return f"{v:.2f}"
   27|     if a >= 0.01: return f"{v:.3f}"
   28|     if a == 0: return "0"
   29|     return f"{v:.2e}"

### tools.feature_audit.render_divergence:trunk_status  (tools/feature_audit/render_divergence.py:140-145)
  140| def trunk_status(col, f):
  141|     t = f["trunk"]
  142|     if t["mismatch_count"] == 0:
  143|         return f'<span class="ok">✓</span> {NE:,} of {NE:,} bars, largest difference {fmtv(t["max_abs_diff"])}'
  144|     return (f'<span class="bad">✗</span> {t["mismatch_count"]:,} of {NE:,} bars outside 1-in-a-million, largest difference '
  145|             f'{fmtv(t["max_abs_diff"])}. See the implementation branch below.')

### tools.feature_audit.render_divergence:checklist  (tools/feature_audit/render_divergence.py:89-103)
   89| def checklist(col, f):
   90|     rows = []
   91|     for i in range(NB - 1, -1, -1):
   92|         m, p = f["window_mine"][i], f["window_pipe"][i]; ok = agrees(m, p, col)
   93|         d = "" if (m != m or p != p) else (str(int(m != p)) if col in DISCRETE else f"{abs(m-p):.1e}")
   94|         rows.append(f'<tr class="{"" if ok else "badrow"}"><th scope="row">{esc(W["ts"][i][:16])}</th><td>{fmtv(m)}</td><td>{fmtv(p)}</td><td>{d}</td><td class="{"ok" if ok else "bad"}">{"✓" if ok else "✗"}</td></tr>')
   95|     t = f["trunk"]; nbad = t["mismatch_count"]
   96|     first = ""
   97|     if nbad:
   98|         first = ("<p class='warn'>First mismatching bars across all " + f"{NE:,}:</p><div class='tw'><table><tbody>" +
   99|                  "".join(f'<tr class="badrow"><th scope="row">{esc(x["ts"][:16])}</th><td>{fmtv(x["mine"])}</td><td>{fmtv(x["pipe"])}</td><td class="bad">✗</td></tr>' for x in t["mismatch_first"][:10]) +
  100|                  "</tbody></table></div>")
  101|     win_ok = sum(agrees(f["window_mine"][i], f["window_pipe"][i], col) for i in range(NB))
  102|     return (f'<details><summary>Per-bar checklist: {win_ok} of {NB} drawn bars ✓ · {nbad:,} of {NE:,} differ</summary>{first}'
  103|             f'<div class="tw"><table><thead><tr><th>bar</th><th>recompute</th><th>pipeline</th><th>diff</th><th></th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>')

### tools.feature_audit.render_divergence:branch_panel  (tools/feature_audit/render_divergence.py:129-138)
  129| def branch_panel(col, f, b):
  130|     lines = [(f["window_pipe"], "trunk faint")]
  131|     if b.get("window"): lines.append((b["window"], "branch"))
  132|     ch = chart(col, lines, mask=b.get("window_mask"), candles=False, label=f"{col}: trunk and branch {b['id']}") if b.get("window") else ""
  133|     stats = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in b["stats"].items())
  134|     key = ('<div class="keyrow"><span><i class="kl brl"></i>branch</span><span><i class="kl trl"></i>registered</span>'
  135|            '<span><i class="kl zl"></i>decision reading differs</span></div>') if b.get("window") else ""
  136|     return (f'<div class="col branch-col k-{b["kind"]}"><span class="coltag">Branch · {KIND_LABEL[b["kind"]]} · {esc(b["title"])}</span>'
  137|             f'<code class="formula">{esc(b["formula"])}</code>{ch}{key}<dl class="facts">{stats}</dl>'
  138|             f'{f"<p class=note>{esc(b["note"])}</p>" if b.get("note") else ""}{decision_panel(b)}</div>')
STUBS (callees outside this flow - signature + first docstring line only)
- tools.feature_audit.render_divergence:decision_panel  tools/feature_audit/render_divergence.py:111  `def decision_panel(b):`
TRIVIAL (omitted, <= 4 lines): agrees, refs_html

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


============================== PACKET D-0658 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0658 (tier D) - root tools.feature_audit.render_divergence:candle_images_section
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): candle_images_section -> decision_panel -> pattern_chart
- Called from: tools.feature_audit.render_divergence:branch_panel

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.render_divergence:candle_images_section  (tools/feature_audit/render_divergence.py:210-237)
  210| def candle_images_section():
  211|     CI = D.get("candle_images")
  212|     if not CI: return ""
  213|     CW = CI["window"]; blocks = []; srow = []
  214|     for p in CI["patterns"]:
  215|         tr = (f'<span class="ok">✓</span> recompute = pipeline on {CI["bars"]} of {CI["bars"]} month bars and {p["trunk_all_bars"]:,} of {p["trunk_all_bars"]:,} in the file'
  216|               if p["trunk_month_mismatch"] == 0 and p["trunk_all_mismatch"] == 0 else f'<span class="bad">✗</span> {p["trunk_month_mismatch"]} month bars differ')
  217|         facts = (f"<dt>Registered fires</dt><dd>{p['repo_hits']} bars</dd><dt>Card rule fires</dt><dd>{p['card_hits']} bars</dd>"
  218|                  f"<dt>Both</dt><dd>{p['both']}</dd><dt>Registered only</dt><dd>{p['repo_only']}</dd><dt>Card only</dt><dd>{p['card_only']}</dd>"
  219|                  f"<dt>Whole file ({p['trunk_all_bars']:,} bars)</dt><dd>registered {p['all_repo_hits']}, card {p['all_card_hits']}, differ on {p['all_diff']}</dd>")
  220|         diffs = "".join(f'<tr><th scope="row">{esc(x["ts"])}</th><td>{x["repo"]}</td><td>{x["card"]}</td></tr>' for x in p["diff_bars"])
  221|         dtab = (f'<details><summary>{len(p["diff_bars"])} bars where they differ this month</summary><div class="tw"><table><thead><tr><th>bar (UTC)</th><th>registered</th><th>card</th></tr></thead><tbody>{diffs}</tbody></table></div></details>'
  222|                 if p["diff_bars"] else "")
  223|         bid = f'card-{p["col"]}'
  224|         dec = decision_panel({"id": bid, "kind": "definition"}) if p["open"] else '<p class="note">Same bars fire under both rules this month: nothing to decide.</p>'
  225|         blocks.append(
  226|             f'<section class="feature" id="ci-{esc(p["col"])}"><div class="fhead"><span class="fmid">{esc(p["fm"])}</span><h3>{esc(p["title"])}</h3>'
  227|             f'<span class="chip c-data">card {esc(p["card"])}</span>{"<span class=\"chip c-definition\">Definition branch open</span>" if p["open"] else "<span class=\"chip c-closed\">same bars</span>"}</div>'
  228|             f'{pattern_chart(CW, p)}<div class="keyrow"><span><i class="dk"></i>registered rule fires (above)</span><span><i class="kl brl"></i>card rule fires (ring below)</span><span><i class="kl zl"></i>they differ</span></div>'
  229|             f'<div class="cols"><div class="col trunk-col"><span class="coltag">Trunk · registered {esc(p["fm"])}</span><code class="formula">{esc(p["registered"] or "")}</code>'
  230|             f'<dl class="facts"><dt>Pipeline vs recompute</dt><dd>{tr}</dd></dl></div>'
  231|             f'<div class="bstack"><div class="col branch-col k-definition"><span class="coltag">Branch · Candle Images workflow · card {esc(p["card"])}</span>'
  232|             f'<code class="formula">{esc(p["card_rule"])}</code><p class="note">{esc(p["card_change"])}</p><dl class="facts">{facts}</dl>{dtab}{dec}</div></div></div></section>')
  233|         srow.append(f'<tr><td><a href="#ci-{esc(p["col"])}">{esc(p["fm"])}</a></td><td>{esc(p["title"])}</td><td>{esc(p["card"])}</td><td>{p["repo_hits"]}</td><td>{p["card_hits"]}</td><td>{p["repo_only"]}</td><td>{p["card_only"]}</td></tr>')
  234|     return (f'<h2 id="g-candle-images">Candle Images workflow</h2>'
  235|             f'<p class="lede">A parallel branch built from the study cards in <code>docs/reference/candle_theory/</code>. Each card rule is put beside the registered pattern on the last month of H4 bars, {esc(CI["from"])} to {esc(CI["to"])} UTC ({CI["bars"]} bars). The cards give no numbers, so a card rule keeps the registered thresholds and changes only what the card draws or says. "Downtrend" / "uptrend" = the previous close is below / above the close {CI["lookback"]} bars earlier (the registered swing lookback). The cards are teaching material: a pick here chooses a definition, not a trade.</p>'
  236|             f'<div class="summary"><table><thead><tr><th>FM</th><th>Pattern</th><th>Card</th><th>Registered</th><th>Card rule</th><th>Registered only</th><th>Card only</th></tr></thead><tbody>{"".join(srow)}</tbody></table></div>'
  237|             + "".join(blocks))

### tools.feature_audit.render_divergence:decision_panel  (tools/feature_audit/render_divergence.py:111-127)
  111| def decision_panel(b):
  112|     if b.get("follows"):
  113|         return (f'<div class="decision follow" data-follows="{esc(b["follows"])}"><strong>Decision</strong>'
  114|                 f'<p class="current" data-current-for="{esc(b["follows"])}">Decided with <code>{esc(b["follows"])}</code>: loading…</p></div>')
  115|     bid = esc(b["id"]); kind = b["kind"]
  116|     names = {"definition": ("Keep registered", "Adopt branch", "Needs research"),
  117|              "implementation": ("Accept as is", "Fix implementation", "Needs research"),
  118|              "data": ("Accept caveat", "Fix the data", "Needs research")}[kind]
  119|     opts = "".join(f'<label><input type="radio" name="c-{bid}" value="{v}"><span>{esc(t)}</span></label>'
  120|                    for v, t in zip(("keep_trunk", "adopt_branch", "research"), names))
  121|     return (f'<div class="decision" data-branch="{bid}" data-kind="{kind}" aria-live="polite"><strong>Decision for {bid}</strong>'
  122|             f'<p class="current" data-current-for="{bid}">Loading the saved decision…</p>'
  123|             f'<div class="choices" role="radiogroup" aria-label="Decision for {bid}">{opts}</div>'
  124|             f'<label class="status" for="n-{bid}">Reason (saved with your pick)</label>'
  125|             f'<textarea id="n-{bid}" maxlength="1000" placeholder="Why this choice?"></textarea>'
  126|             f'<div class="row"><button type="button" class="save" disabled>Save decision</button><span class="status msg"></span></div>'
  127|             f'<details><summary>Decision history</summary><ul class="hist"><li class="meta">No decisions recorded yet.</li></ul></details></div>')

### tools.feature_audit.render_divergence:pattern_chart  (tools/feature_audit/render_divergence.py:191-208)
  191| def pattern_chart(CW, p):
  192|     """Month of candles; filled dot above = registered rule fires, ring below = card rule fires, band = they differ."""
  193|     nb = len(CW["c"]); Wd, H = 680, 170; x0, x1 = 6, Wd - 6; step = (x1 - x0) / nb
  194|     xs = [x0 + step * (i + 0.5) for i in range(nb)]
  195|     hi, lo = max(CW["h"]), min(CW["l"]); yp = lambda v: 14 + (hi - v) / (hi - lo) * (H - 44)
  196|     out = []
  197|     for i in range(nb):
  198|         r, k_ = p["repo_mask"][i], p["card_mask"][i]
  199|         if r != k_: out.append(f'<rect x="{xs[i]-step/2:.1f}" y="4" width="{step:.1f}" height="{H-26}" class="zdiff"><title>{esc(CW["ts"][i])}: registered {int(r)}, card {int(k_)}</title></rect>')
  200|     for i in range(nb):
  201|         o, h, l, c = CW["o"][i], CW["h"][i], CW["l"][i], CW["c"][i]; k = "up" if c >= o else "dn"
  202|         t, b = yp(max(o, c)), yp(min(o, c))
  203|         out.append(f'<line x1="{xs[i]:.1f}" y1="{yp(h):.1f}" x2="{xs[i]:.1f}" y2="{yp(l):.1f}" class="wk {k}"/>'
  204|                    f'<rect x="{xs[i]-step*0.32:.1f}" y="{t:.1f}" width="{step*0.64:.1f}" height="{max(b-t,0.8):.1f}" class="bd {k}"/>')
  205|         if p["repo_mask"][i]: out.append(f'<circle cx="{xs[i]:.1f}" cy="{yp(h)-5:.1f}" r="2.6" class="mk-repo"><title>{esc(CW["ts"][i])}: registered rule</title></circle>')
  206|         if p["card_mask"][i]: out.append(f'<circle cx="{xs[i]:.1f}" cy="{yp(l)+5:.1f}" r="2.6" class="mk-card"><title>{esc(CW["ts"][i])}: card rule</title></circle>')
  207|     out.append(f'<text x="{x0}" y="{H-4}" class="ax">{esc(CW["ts"][0])}</text><text x="{x1}" y="{H-4}" class="ax" text-anchor="end">{esc(CW["ts"][-1])} UTC</text>')
  208|     return f'<svg viewBox="0 0 {Wd} {H}" class="chart" role="img" aria-label="{esc(p["title"])}: registered vs card hits">{"".join(out)}</svg>'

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


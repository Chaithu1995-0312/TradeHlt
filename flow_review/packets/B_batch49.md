
============================== PACKET B-0403 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0403 (tier B) - root research.zone_mapping.rare_zone_context_filter_eval:context_eval_to_markdown
- Intended behaviour (spec):
  [research.zone_mapping.rare_zone_context_filter_eval] (authority: src/research/zone_mapping/rare_zone_context_filter_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Context-filter experiment: rare-zone entry × CRT state at signal time.
  - Compares RANGE vs SWEEP (and residual contexts) without changing zone thresholds.
  - Precision (by context S) P(DISPLACEMENT start in [t, t+K] | rare-zone entry at t AND crt_state(t)=S)
  - Recall (by context S) P(∃ rare entry in [t0−K, t0] with crt_state(entry)=S | DISPLACEMENT start at t0)
  - Also reports: - overall rare-zone detector metrics (same as detection eval) - interaction: precision_SWEEP − precision_RANGE, odds ratios - calibration: precision by cluster_score tercile within each context
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): context_eval_to_markdown -> _row -> _fmt
- Called from: scripts.research.build_rare_zone_context_filter_eval:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.rare_zone_context_filter_eval:context_eval_to_markdown  (src/research/zone_mapping/rare_zone_context_filter_eval.py:348-444)
  348| def context_eval_to_markdown(ev: Mapping[str, Any], *, title: str = "") -> str:
  349|     lines = [
  350|         title or "# Rare-zone entry × CRT context (RANGE vs SWEEP)",
  351|         "",
  352|         f"**Bars:** {ev.get('n_bars')} · **Rare signals:** {ev.get('n_rare_signals')} · "
  353|         f"**DISPLACEMENT starts:** {ev.get('n_displacement_starts')}",
  354|         "",
  355|         "### Signal counts by CRT context at entry",
  356|         "",
  357|         "| CRT context | n_signals | share |",
  358|         "|---|---:|---:|",
  359|     ]
  360|     total = int(ev.get("n_rare_signals") or 0) or 1
  361|     for c, n in (ev.get("signal_counts_by_crt_context") or {}).items():
  362|         lines.append(f"| {c} | {n} | {100.0 * n / total:.1f}% |")
  363| 
  364|     lines.extend(
  365|         [
  366|             "",
  367|             "## Precision / recall by context and K",
  368|             "",
  369|             "| K | context | n_sig | precision | recall | F1 | FA rate | mean lead | score_gap (TP−FP) |",
  370|             "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
  371|         ]
  372|     )
  373|     for K in ev.get("K_values") or []:
  374|         pack = (ev.get("by_K") or {}).get(str(K)) or {}
  375|         # overall first
  376|         o = pack.get("overall_rare") or {}
  377|         if o:
  378|             lines.append(_row(K, o))
  379|         for c, m in (pack.get("by_context") or {}).items():
  380|             lines.append(_row(K, m))
  381| 
  382|     lines.extend(
  383|         [
  384|             "",
  385|             "## Interaction: SWEEP vs RANGE",
  386|             "",
  387|             "| K | P_SWEEP | P_RANGE | ΔP | P ratio | R_SWEEP | R_RANGE | ΔR | odds ratio | "
  388|             "keep_SWEEP P | keep_SWEEP R | keep_SWEEP retain |",
  389|             "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
  390|         ]
  391|     )
  392|     for K in ev.get("K_values") or []:
  393|         inter = ((ev.get("by_K") or {}).get(str(K)) or {}).get(
  394|             "interaction_RANGE_vs_SWEEP"
  395|         ) or {}
  396|         filt = inter.get("filter_keep_SWEEP_only") or {}
  397|         byc = ((ev.get("by_K") or {}).get(str(K)) or {}).get("by_context") or {}
  398|         pr = byc.get("RANGE", {}).get("precision")
  399|         ps = byc.get("SWEEP", {}).get("precision")
  400|         rr = byc.get("RANGE", {}).get("recall")
  401|         rs = byc.get("SWEEP", {}).get("recall")
  402|         lines.append(
  403|             "| {K} | {ps} | {pr} | {dp} | {ratio} | {rss} | {rr} | {dr} | {odds} | {fsp} | {fsr} | {ret} |".format(
  404|                 K=K,
  405|                 ps=_fmt(ps),
  406|                 pr=_fmt(pr),
  407|                 dp=_fmt(inter.get("precision_SWEEP_minus_RANGE")),
  408|                 ratio=_fmt(inter.get("precision_ratio_SWEEP_over_RANGE")),
  409|                 rss=_fmt(rs),
  410|                 rr=_fmt(rr),
  411|                 dr=_fmt(inter.get("recall_SWEEP_minus_RANGE")),
  412|                 odds=_fmt(inter.get("odds_ratio_TP_SWEEP_vs_RANGE")),
  413|                 fsp=_fmt(filt.get("precision")),
  414|                 fsr=_fmt(filt.get("recall")),
  415|                 ret=_fmt(filt.get("signal_retention")),
  416|             )
  417|         )
  418| 
  419|     # Calibration detail for K=5
  420|     lines.extend(["", "## Calibration (cluster_score terciles) — K=5", ""])
  421|     pack5 = (ev.get("by_K") or {}).get("5") or {}
  422|     for name, m in [
  423|         ("ALL", pack5.get("overall_rare")),
  424|         *[(c, m) for c, m in (pack5.get("by_context") or {}).items() if c in ("RANGE", "SWEEP")],
  425|     ]:
  426|         if not m:
  427|             continue
  428|         lines.append(f"### {name}")
  429|         lines.append("")
  430|         lines.append("| tercile | n | score range | precision |")
  431|         lines.append("|---|---:|---|---:|")
  432|         for row in m.get("calibration_by_score_tercile") or []:
  433|             if row.get("n", 0) == 0:
  434|                 lines.append(f"| {row.get('tercile')} | 0 | — | — |")
  435|                 continue
  436|             lines.append(
  437|                 f"| {row['tercile']} | {row['n']} | "
  438|                 f"[{row.get('score_lo', 0):.3f}, {row.get('score_hi', 0):.3f}] | "
  439|                 f"{float(row.get('precision') or 0):.3f} |"
  440|             )
  441|         lines.append("")
  442| 
  443|     lines.append("")
  444|     return "\n".join(lines)

### research.zone_mapping.rare_zone_context_filter_eval:_row  (src/research/zone_mapping/rare_zone_context_filter_eval.py:456-470)
  456| def _row(K: int, m: Mapping[str, Any]) -> str:
  457|     gap = m.get("score_gap_tp_minus_fp")
  458|     return (
  459|         "| {K} | {c} | {ns} | {p:.3f} | {r:.3f} | {f:.3f} | {fa:.3f} | {ml} | {gap} |".format(
  460|             K=K,
  461|             c=m.get("context", "?"),
  462|             ns=m.get("n_signals", 0),
  463|             p=float(m.get("precision") or 0),
  464|             r=float(m.get("recall") or 0),
  465|             f=float(m.get("f1") or 0),
  466|             fa=float(m.get("false_alarm_rate") or 0),
  467|             ml=_fmt(m.get("mean_lead")),
  468|             gap=_fmt(gap),
  469|         )
  470|     )

### research.zone_mapping.rare_zone_context_filter_eval:_fmt  (src/research/zone_mapping/rare_zone_context_filter_eval.py:447-453)
  447| def _fmt(x: Any) -> str:
  448|     if x is None:
  449|         return "—"
  450|     try:
  451|         return f"{float(x):.3f}"
  452|     except (TypeError, ValueError):
  453|         return str(x)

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


============================== PACKET B-0404 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0404 (tier B) - root research.zone_mapping.rare_zone_context_filter_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.rare_zone_context_filter_eval] (authority: src/research/zone_mapping/rare_zone_context_filter_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Context-filter experiment: rare-zone entry × CRT state at signal time.
  - Compares RANGE vs SWEEP (and residual contexts) without changing zone thresholds.
  - Precision (by context S) P(DISPLACEMENT start in [t, t+K] | rare-zone entry at t AND crt_state(t)=S)
  - Recall (by context S) P(∃ rare entry in [t0−K, t0] with crt_state(entry)=S | DISPLACEMENT start at t0)
  - Also reports: - overall rare-zone detector metrics (same as detection eval) - interaction: precision_SWEEP − precision_RANGE, odds ratios - calibration: precision by cluster_score tercile within each context
  [research.zone_mapping.rare_zone_detection_eval] (authority: src/research/zone_mapping/rare_zone_detection_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Event-detection evaluation: rare-zone entry → CRT DISPLACEMENT within K bars.
  - Signal definition ----------------- Rare-zone *entry* at bar t: best_zone_id ∈ RARE and best_zone_id ≠ previous bar. (Same transition notion as the lead/lag study.)
  - Target definition ----------------- DISPLACEMENT *start* at bar t0: CRT state first enters DISPLACEMENT.
  - Detection window ---------------- Forward (precision / false alarms): signal at t is a TRUE POSITIVE if some DISPLACEMENT start ∈ [t, t+K]. Backward (recall): DISPLACEMENT start at t0 is RECALLED if some rare-zone entry ∈ [t0−K, t0].
  - Lead time (true positives only) ------------------------------- lead = t0 − t_signal (≥ 0 when signal is at or before the CRT start; if multiple DISPLACEMENT starts in window, use the *first*).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_from_csv -> evaluate_context_filter -> build_contextual_rare_signals -> find_zone_entries -> _evaluate_signal_subset -> _first_disp_in_window -> _score_tercile_precision
- Called from: research.zone_mapping.rare_zone_detection_eval:evaluate_all_detectors, research.zone_mapping.rare_zone_detection_eval:evaluate_detector, research.zone_mapping.rare_zone_fa_characterization:characterize_false_alarms, scripts.research.build_rare_zone_context_filter_eval:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.rare_zone_context_filter_eval:run_from_csv  (src/research/zone_mapping/rare_zone_context_filter_eval.py:473-486)
  473| def run_from_csv(
  474|     csv_path: str,
  475|     *,
  476|     instrument: str = "XAUUSD",
  477|     K_values: Sequence[int] = DEFAULT_K_VALUES,
  478| ) -> dict[str, Any]:
  479|     labels = collect_crt_zone_joint_labels(csv_path, instrument=instrument)
  480|     ev = evaluate_context_filter(labels, K_values=K_values)
  481|     ev["meta"] = {
  482|         "csv_path": csv_path,
  483|         "instrument": instrument,
  484|         "n_labels": len(labels),
  485|     }
  486|     return ev

### research.zone_mapping.rare_zone_context_filter_eval:evaluate_context_filter  (src/research/zone_mapping/rare_zone_context_filter_eval.py:211-345)
  211| def evaluate_context_filter(
  212|     labels: Sequence[BarJointLabel],
  213|     *,
  214|     K_values: Sequence[int] = DEFAULT_K_VALUES,
  215|     rare_zones: Sequence[str] = RARE_ZONES,
  216|     primary_contexts: Sequence[str] = PRIMARY_CONTEXTS,
  217| ) -> dict[str, Any]:
  218|     """Full RANGE vs SWEEP (and other) context comparison across K horizons."""
  219|     all_sig = build_contextual_rare_signals(labels, rare_zones=rare_zones)
  220|     by_ctx: dict[str, list[ContextualSignal]] = defaultdict(list)
  221|     for s in all_sig:
  222|         by_ctx[s.crt_context].append(s)
  223| 
  224|     contexts_present = sorted(by_ctx.keys(), key=lambda c: -len(by_ctx[c]))
  225|     # Ensure primary first
  226|     ordered_ctx = []
  227|     for c in primary_contexts:
  228|         if c in by_ctx:
  229|             ordered_ctx.append(c)
  230|     for c in contexts_present:
  231|         if c not in ordered_ctx:
  232|             ordered_ctx.append(c)
  233| 
  234|     by_K: dict[str, Any] = {}
  235|     for K in K_values:
  236|         K = int(K)
  237|         overall = _evaluate_signal_subset(
  238|             labels, all_sig, K=K, context_name="ALL_RARE"
  239|         )
  240|         per_ctx = {
  241|             c: _evaluate_signal_subset(labels, by_ctx[c], K=K, context_name=c)
  242|             for c in ordered_ctx
  243|         }
  244| 
  245|         # Interaction effects (RANGE vs SWEEP)
  246|         p_range = per_ctx.get("RANGE", {}).get("precision")
  247|         p_sweep = per_ctx.get("SWEEP", {}).get("precision")
  248|         r_range = per_ctx.get("RANGE", {}).get("recall")
  249|         r_sweep = per_ctx.get("SWEEP", {}).get("recall")
  250|         n_r = per_ctx.get("RANGE", {}).get("n_signals") or 0
  251|         n_s = per_ctx.get("SWEEP", {}).get("n_signals") or 0
  252|         tp_r = per_ctx.get("RANGE", {}).get("tp") or 0
  253|         tp_s = per_ctx.get("SWEEP", {}).get("tp") or 0
  254|         fp_r = per_ctx.get("RANGE", {}).get("fp") or 0
  255|         fp_s = per_ctx.get("SWEEP", {}).get("fp") or 0
  256| 
  257|         # Odds ratio: (tp_s/fp_s) / (tp_r/fp_r)
  258|         odds_ratio = None
  259|         if fp_r > 0 and fp_s > 0 and tp_r >= 0 and tp_s >= 0:
  260|             # Haldane-Anscombe correction if zeros
  261|             a, b, c, d = tp_s + 0.5, fp_s + 0.5, tp_r + 0.5, fp_r + 0.5
  262|             odds_ratio = (a / b) / (c / d)
  263| 
  264|         interaction = {
  265|             "precision_SWEEP_minus_RANGE": (
  266|                 float(p_sweep - p_range)
  267|                 if p_sweep is not None and p_range is not None
  268|                 else None
  269|             ),
  270|             "recall_SWEEP_minus_RANGE": (
  271|                 float(r_sweep - r_range)
  272|                 if r_sweep is not None and r_range is not None
  273|                 else None
  274|             ),
  275|             "precision_ratio_SWEEP_over_RANGE": (
  276|                 float(p_sweep / p_range)
  277|                 if p_sweep is not None and p_range and p_range > 0
  278|                 else None
  279|             ),
  280|             "odds_ratio_TP_SWEEP_vs_RANGE": odds_ratio,
  281|             "n_RANGE": n_r,
  282|             "n_SWEEP": n_s,
  283|             "share_signals_RANGE": n_r / len(all_sig) if all_sig else 0.0,
  284|             "share_signals_SWEEP": n_s / len(all_sig) if all_sig else 0.0,
  285|             # If we *only* keep SWEEP-context signals (filter experiment)
  286|             "filter_keep_SWEEP_only": {
  287|                 "n_signals": n_s,
  288|                 "precision": p_sweep,
  289|                 "recall": r_sweep,
  290|                 "f1": per_ctx.get("SWEEP", {}).get("f1"),
  291|                 "signal_retention": n_s / len(all_sig) if all_sig else 0.0,
  292|                 "precision_lift_vs_all": (
  293|                     float(p_sweep - overall["precision"])
  294|                     if p_sweep is not None
  295|                     else None
  296|                 ),
  297|                 "recall_delta_vs_all": (
  298|                     float(r_sweep - overall["recall"])
  299|                     if r_sweep is not None
  300|                     else None
  301|                 ),
  302|             },
  303|             "filter_keep_RANGE_only": {
  304|                 "n_signals": n_r,
  305|                 "precision": p_range,
  306|                 "recall": r_range,
  307|                 "f1": per_ctx.get("RANGE", {}).get("f1"),
  308|                 "signal_retention": n_r / len(all_sig) if all_sig else 0.0,
  309|                 "precision_lift_vs_all": (
  310|                     float(p_range - overall["precision"])
  311|                     if p_range is not None
  312|                     else None
  313|                 ),
  314|                 "recall_delta_vs_all": (
  315|                     float(r_range - overall["recall"])
  316|                     if r_range is not None
  317|                     else None
  318|                 ),
  319|             },
  320|         }
  321| 
  322|         by_K[str(K)] = {
  323|             "overall_rare": overall,
  324|             "by_context": per_ctx,
  325|             "interaction_RANGE_vs_SWEEP": interaction,
  326|         }
  327| 
  328|     ctx_counts = {c: len(by_ctx[c]) for c in ordered_ctx}
  329|     return {
  330|         "schema_version": "rare_zone_context_filter_eval_v1",
  331|         "rare_zones": list(rare_zones),
  332|         "n_bars": len(labels),
  333|         "n_rare_signals": len(all_sig),
  334|         "n_displacement_starts": len(find_displacement_starts(labels)),
  335|         "signal_counts_by_crt_context": ctx_counts,
  336|         "K_values": list(K_values),
  337|         "by_K": by_K,
  338|         "definitions": {
  339|             "context": "CRT state on the rare-zone entry bar (not lagged)",
  340|             "precision": "P(DISPLACEMENT in [t,t+K] | rare entry at t, context=S)",
  341|             "recall": "P(rare entry with context=S in [t0-K,t0] | DISPLACEMENT at t0)",
  342|             "interaction": "precision/recall SWEEP − RANGE; odds ratio of TP among signals",
  343|             "filter_keep_SWEEP_only": "hypothetical detector that drops RANGE-context rare entries",
  344|         },
  345|     }

### research.zone_mapping.rare_zone_context_filter_eval:build_contextual_rare_signals  (src/research/zone_mapping/rare_zone_context_filter_eval.py:53-74)
   53| def build_contextual_rare_signals(
   54|     labels: Sequence[BarJointLabel],
   55|     *,
   56|     rare_zones: Sequence[str] = RARE_ZONES,
   57| ) -> list[ContextualSignal]:
   58|     """Rare-zone entries annotated with CRT state at the entry bar."""
   59|     base = find_zone_entries(labels, target_zones=rare_zones)
   60|     out: list[ContextualSignal] = []
   61|     for s in base:
   62|         lab = labels[s.index]
   63|         # Prefer cluster_score from labels if we stored it — BarJointLabel has it
   64|         out.append(
   65|             ContextualSignal(
   66|                 index=s.index,
   67|                 timestamp=s.timestamp,
   68|                 zone_entered=s.zone_entered,
   69|                 zone_from=s.zone_from,
   70|                 crt_context=str(lab.crt_state),
   71|                 cluster_score=float(lab.cluster_score),
   72|             )
   73|         )
   74|     return out

### research.zone_mapping.rare_zone_detection_eval:find_zone_entries  (src/research/zone_mapping/rare_zone_detection_eval.py:63-83)
   63| def find_zone_entries(
   64|     labels: Sequence[BarJointLabel],
   65|     *,
   66|     target_zones: Sequence[str],
   67| ) -> list[SignalEvent]:
   68|     """Bars where best_zone_id transitions into one of target_zones."""
   69|     targets = set(target_zones)
   70|     out: list[SignalEvent] = []
   71|     for i in range(1, len(labels)):
   72|         z_now = labels[i].zone_id
   73|         z_prev = labels[i - 1].zone_id
   74|         if z_now in targets and z_now != z_prev:
   75|             out.append(
   76|                 SignalEvent(
   77|                     index=i,
   78|                     timestamp=labels[i].timestamp,
   79|                     zone_entered=z_now,
   80|                     zone_from=z_prev,
   81|                 )
   82|             )
   83|     return out

### research.zone_mapping.rare_zone_context_filter_eval:_evaluate_signal_subset  (src/research/zone_mapping/rare_zone_context_filter_eval.py:77-163)
   77| def _evaluate_signal_subset(
   78|     labels: Sequence[BarJointLabel],
   79|     signals: Sequence[ContextualSignal],
   80|     *,
   81|     K: int,
   82|     context_name: str,
   83| ) -> dict[str, Any]:
   84|     disp_starts = [e.t0_index for e in find_displacement_starts(labels)]
   85|     n_disp = len(disp_starts)
   86|     n_sig = len(signals)
   87|     tp = 0
   88|     fp = 0
   89|     leads: list[int] = []
   90|     scores_tp: list[float] = []
   91|     scores_fp: list[float] = []
   92|     zone_tp: Counter = Counter()
   93|     zone_fp: Counter = Counter()
   94| 
   95|     sig_idx_by_context = sorted(s.index for s in signals)
   96| 
   97|     for s in signals:
   98|         d = _first_disp_in_window(disp_starts, s.index, K)
   99|         if d is not None:
  100|             tp += 1
  101|             leads.append(int(d - s.index))
  102|             scores_tp.append(s.cluster_score)
  103|             zone_tp[s.zone_entered] += 1
  104|         else:
  105|             fp += 1
  106|             scores_fp.append(s.cluster_score)
  107|             zone_fp[s.zone_entered] += 1
  108| 
  109|     # Recall: DISPLACEMENT starts with a signal from this context subset in [t0-K, t0]
  110|     recalled = 0
  111|     for t0 in disp_starts:
  112|         lo = t0 - K
  113|         hit = False
  114|         for idx in sig_idx_by_context:
  115|             if idx < lo:
  116|                 continue
  117|             if idx > t0:
  118|                 break
  119|             hit = True
  120|             break
  121|         if hit:
  122|             recalled += 1
  123| 
  124|     precision = float(tp) / n_sig if n_sig else 0.0
  125|     recall = float(recalled) / n_disp if n_disp else 0.0
  126|     f1 = (
  127|         2 * precision * recall / (precision + recall)
  128|         if (precision + recall) > 0
  129|         else 0.0
  130|     )
  131| 
  132|     def _mean(xs: list[float]) -> Optional[float]:
  133|         return float(sum(xs) / len(xs)) if xs else None
  134| 
  135|     # Calibration: score terciles within this context
  136|     all_scores = [s.cluster_score for s in signals]
  137|     calibration = _score_tercile_precision(signals, disp_starts, K)
  138| 
  139|     return {
  140|         "context": context_name,
  141|         "K": int(K),
  142|         "n_signals": n_sig,
  143|         "n_displacement_starts": n_disp,
  144|         "tp": tp,
  145|         "fp": fp,
  146|         "recalled_displacements": recalled,
  147|         "precision": precision,
  148|         "recall": recall,
  149|         "f1": f1,
  150|         "false_alarm_rate": float(fp) / n_sig if n_sig else 0.0,
  151|         "mean_lead": _mean([float(x) for x in leads]),
  152|         "mean_cluster_score_tp": _mean(scores_tp),
  153|         "mean_cluster_score_fp": _mean(scores_fp),
  154|         "mean_cluster_score_all": _mean(all_scores),
  155|         "score_gap_tp_minus_fp": (
  156|             (_mean(scores_tp) - _mean(scores_fp))
  157|             if scores_tp and scores_fp
  158|             else None
  159|         ),
  160|         "tp_by_zone": dict(zone_tp),
  161|         "fp_by_zone": dict(zone_fp),
  162|         "calibration_by_score_tercile": calibration,
  163|     }

### research.zone_mapping.rare_zone_detection_eval:_first_disp_in_window  (src/research/zone_mapping/rare_zone_detection_eval.py:90-101)
   90| def _first_disp_in_window(
   91|     disp_starts: Sequence[int], t: int, K: int
   92| ) -> Optional[int]:
   93|     """First DISPLACEMENT start index in [t, t+K], or None."""
   94|     hi = t + K
   95|     for d in disp_starts:
   96|         if d < t:
   97|             continue
   98|         if d > hi:
   99|             break
  100|         return d
  101|     return None

### research.zone_mapping.rare_zone_context_filter_eval:_score_tercile_precision  (src/research/zone_mapping/rare_zone_context_filter_eval.py:166-208)
  166| def _score_tercile_precision(
  167|     signals: Sequence[ContextualSignal],
  168|     disp_starts: Sequence[int],
  169|     K: int,
  170| ) -> list[dict[str, Any]]:
  171|     if len(signals) < 3:
  172|         return []
  173|     scores = sorted(s.cluster_score for s in signals)
  174|     n = len(scores)
  175|     t1 = scores[n // 3]
  176|     t2 = scores[(2 * n) // 3]
  177| 
  178|     def bucket(sc: float) -> str:
  179|         if sc <= t1:
  180|             return "low"
  181|         if sc <= t2:
  182|             return "mid"
  183|         return "high"
  184| 
  185|     buckets: dict[str, list[ContextualSignal]] = {"low": [], "mid": [], "high": []}
  186|     for s in signals:
  187|         buckets[bucket(s.cluster_score)].append(s)
  188| 
  189|     out: list[dict[str, Any]] = []
  190|     for name in ("low", "mid", "high"):
  191|         sub = buckets[name]
  192|         if not sub:
  193|             out.append({"tercile": name, "n": 0, "precision": None})
  194|             continue
  195|         tp = 0
  196|         for s in sub:
  197|             if _first_disp_in_window(list(disp_starts), s.index, K) is not None:
  198|                 tp += 1
  199|         out.append(
  200|             {
  201|                 "tercile": name,
  202|                 "n": len(sub),
  203|                 "score_lo": min(s.cluster_score for s in sub),
  204|                 "score_hi": max(s.cluster_score for s in sub),
  205|                 "precision": float(tp) / len(sub),
  206|             }
  207|         )
  208|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels  src/research/zone_mapping/crt_zone_crosstab.py:68  `def collect_crt_zone_joint_labels(`  - Align CRT post-candle state with mapper best_zone_id on every post-init bar.
- research.zone_mapping.displacement_zone_event_study:find_displacement_starts  src/research/zone_mapping/displacement_zone_event_study.py:35  `def find_displacement_starts(labels: Sequence[BarJointLabel]) -> list[DisplacementEvent]:`  - Indices of first bar of each DISPLACEMENT run.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_mean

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


============================== PACKET B-0405 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0405 (tier B) - root research.zone_mapping.rare_zone_detection_eval:detection_eval_to_markdown
- Intended behaviour (spec):
  [research.zone_mapping.rare_zone_detection_eval] (authority: src/research/zone_mapping/rare_zone_detection_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Event-detection evaluation: rare-zone entry → CRT DISPLACEMENT within K bars.
  - Signal definition ----------------- Rare-zone *entry* at bar t: best_zone_id ∈ RARE and best_zone_id ≠ previous bar. (Same transition notion as the lead/lag study.)
  - Target definition ----------------- DISPLACEMENT *start* at bar t0: CRT state first enters DISPLACEMENT.
  - Detection window ---------------- Forward (precision / false alarms): signal at t is a TRUE POSITIVE if some DISPLACEMENT start ∈ [t, t+K]. Backward (recall): DISPLACEMENT start at t0 is RECALLED if some rare-zone entry ∈ [t0−K, t0].
  - Lead time (true positives only) ------------------------------- lead = t0 − t_signal (≥ 0 when signal is at or before the CRT start; if multiple DISPLACEMENT starts in window, use the *first*).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): detection_eval_to_markdown
- Called from: scripts.research.build_rare_zone_detection_eval:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.rare_zone_detection_eval:detection_eval_to_markdown  (src/research/zone_mapping/rare_zone_detection_eval.py:366-490)
  366| def detection_eval_to_markdown(ev: Mapping[str, Any], *, title: str = "") -> str:
  367|     lines = [
  368|         title or "# Rare-zone entry → DISPLACEMENT detection evaluation",
  369|         "",
  370|         f"**Bars:** {ev.get('n_bars')}  ·  "
  371|         f"**DISPLACEMENT starts:** {ev.get('n_displacement_starts')}  ·  "
  372|         f"**Rare signals:** {ev.get('n_rare_signals')}  ·  "
  373|         f"**Persistent signals:** {ev.get('n_persistent_signals')}",
  374|         "",
  375|         f"Rare zones: `{', '.join(ev.get('rare_zones') or [])}`  ·  "
  376|         f"Persistent: `{', '.join(ev.get('persistent_zones') or [])}`",
  377|         "",
  378|         "## Definitions",
  379|         "",
  380|         f"- Signal: {ev.get('definitions', {}).get('signal')}",
  381|         f"- Precision: {ev.get('definitions', {}).get('precision')}",
  382|         f"- Recall: {ev.get('definitions', {}).get('recall')}",
  383|         f"- False-alarm rate: {ev.get('definitions', {}).get('false_alarm_rate')}",
  384|         f"- Lead time: {ev.get('definitions', {}).get('lead_time')}",
  385|         "",
  386|         "## Main results by horizon K",
  387|         "",
  388|         "| K | detector | n_sig | precision | recall | F1 | FA rate | FA/1000 bars | mean lead |",
  389|         "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
  390|     ]
  391|     by_K = ev.get("by_K") or {}
  392|     for K in ev.get("K_values") or []:
  393|         pack = by_K.get(str(K)) or {}
  394|         for name in (
  395|             "rare_zone_entry",
  396|             "persistent_zone_entry",
  397|             "any_zone_entry",
  398|         ):
  399|             m = pack.get(name) or {}
  400|             if not m:
  401|                 continue
  402|             lead = (m.get("lead_time_bars") or {}).get("mean")
  403|             lead_s = f"{lead:.2f}" if lead is not None else "—"
  404|             lines.append(
  405|                 "| {K} | {d} | {ns} | {p:.3f} | {r:.3f} | {f:.3f} | {fa:.3f} | {fa1k:.2f} | {ld} |".format(
  406|                     K=K,
  407|                     d=m.get("detector", name),
  408|                     ns=m.get("n_signals", 0),
  409|                     p=float(m.get("precision") or 0),
  410|                     r=float(m.get("recall") or 0),
  411|                     f=float(m.get("f1") or 0),
  412|                     fa=float(m.get("false_alarm_rate") or 0),
  413|                     fa1k=float(m.get("false_alarms_per_1000_bars") or 0),
  414|                     ld=lead_s,
  415|                 )
  416|             )
  417|         rnd = pack.get("random_timing") or {}
  418|         if rnd:
  419|             lines.append(
  420|                 "| {K} | random_timing (mean±std, {nt} trials) | {ns} | "
  421|                 "{p:.3f}±{ps:.3f} | {r:.3f}±{rs:.3f} | — | {fa:.3f}±{fas:.3f} | — | {ld} |".format(
  422|                     K=K,
  423|                     nt=rnd.get("n_trials", 0),
  424|                     ns=rnd.get("n_signals_matched_to_rare", 0),
  425|                     p=float(rnd.get("precision_mean") or 0),
  426|                     ps=float(rnd.get("precision_std") or 0),
  427|                     r=float(rnd.get("recall_mean") or 0),
  428|                     rs=float(rnd.get("recall_std") or 0),
  429|                     fa=float(rnd.get("false_alarm_rate_mean") or 0),
  430|                     fas=float(rnd.get("false_alarm_rate_std") or 0),
  431|                     ld=(
  432|                         f"{rnd['lead_time_mean_of_means']:.2f}"
  433|                         if rnd.get("lead_time_mean_of_means") is not None
  434|                         else "—"
  435|                     ),
  436|                 )
  437|             )
  438| 
  439|     lines.extend(
  440|         [
  441|             "",
  442|             "## Lift vs baselines (rare − baseline)",
  443|             "",
  444|             "| K | Δprecision vs random | Δprecision vs persistent | Δrecall vs random | Δrecall vs persistent | precision_lift vs random |",
  445|             "|---:|---:|---:|---:|---:|---:|",
  446|         ]
  447|     )
  448|     for K in ev.get("K_values") or []:
  449|         pack = by_K.get(str(K)) or {}
  450|         rnd = pack.get("random_timing") or {}
  451|         lines.append(
  452|             "| {K} | {dpr:.3f} | {dpp:.3f} | {drr:.3f} | {drp:.3f} | {lift} |".format(
  453|                 K=K,
  454|                 dpr=float(pack.get("precision_delta_vs_random") or 0),
  455|                 dpp=float(pack.get("precision_delta_vs_persistent") or 0),
  456|                 drr=float(pack.get("recall_delta_vs_random") or 0),
  457|                 drp=float(pack.get("recall_delta_vs_persistent") or 0),
  458|                 lift=(
  459|                     f"{float(rnd['precision_lift_vs_random']):.2f}"
  460|                     if rnd.get("precision_lift_vs_random") is not None
  461|                     else "—"
  462|                 ),
  463|             )
  464|         )
  465| 
  466|     # Detail for primary K=5 and K=10
  467|     lines.extend(["", "## Detail — rare_zone_entry lead-time distribution", ""])
  468|     for K in ev.get("K_values") or []:
  469|         m = (by_K.get(str(K)) or {}).get("rare_zone_entry") or {}
  470|         lt = m.get("lead_time_bars") or {}
  471|         if not lt.get("n"):
  472|             continue
  473|         lines.append(f"### K = {K} (TP n={lt['n']})")
  474|         lines.append("")
  475|         lines.append(
  476|             f"mean={lt.get('mean'):.2f}  median={lt.get('median'):.1f}  "
  477|             f"p25={lt.get('p25')}  p75={lt.get('p75')}  "
  478|             f"P(lead=0)={lt.get('frac_lead_0'):.3f}  P(lead≥1)={lt.get('frac_lead_ge_1'):.3f}"
  479|         )
  480|         lines.append("")
  481|         hist = lt.get("histogram") or {}
  482|         if hist:
  483|             lines.append("| lead (bars) | count |")
  484|             lines.append("|---:|---:|")
  485|             for k, v in hist.items():
  486|                 lines.append(f"| {k} | {v} |")
  487|             lines.append("")
  488| 
  489|     lines.append("")
  490|     return "\n".join(lines)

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


============================== PACKET B-0406 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0406 (tier B) - root research.zone_mapping.rare_zone_detection_eval:run_eval_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.rare_zone_detection_eval] (authority: src/research/zone_mapping/rare_zone_detection_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Event-detection evaluation: rare-zone entry → CRT DISPLACEMENT within K bars.
  - Signal definition ----------------- Rare-zone *entry* at bar t: best_zone_id ∈ RARE and best_zone_id ≠ previous bar. (Same transition notion as the lead/lag study.)
  - Target definition ----------------- DISPLACEMENT *start* at bar t0: CRT state first enters DISPLACEMENT.
  - Detection window ---------------- Forward (precision / false alarms): signal at t is a TRUE POSITIVE if some DISPLACEMENT start ∈ [t, t+K]. Backward (recall): DISPLACEMENT start at t0 is RECALLED if some rare-zone entry ∈ [t0−K, t0].
  - Lead time (true positives only) ------------------------------- lead = t0 − t_signal (≥ 0 when signal is at or before the CRT start; if multiple DISPLACEMENT starts in window, use the *first*).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_eval_from_csv -> evaluate_all_detectors -> evaluate_detector -> _displacement_start_indices -> _has_signal_in_backward_window -> _random_signals
- Called from: scripts.research.build_rare_zone_detection_eval:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.rare_zone_detection_eval:run_eval_from_csv  (src/research/zone_mapping/rare_zone_detection_eval.py:493-509)
  493| def run_eval_from_csv(
  494|     csv_path: str,
  495|     *,
  496|     instrument: str = "XAUUSD",
  497|     K_values: Sequence[int] = DEFAULT_K_VALUES,
  498|     n_random_trials: int = 50,
  499| ) -> dict[str, Any]:
  500|     labels = collect_crt_zone_joint_labels(csv_path, instrument=instrument)
  501|     ev = evaluate_all_detectors(
  502|         labels, K_values=K_values, n_random_trials=n_random_trials
  503|     )
  504|     ev["meta"] = {
  505|         "csv_path": csv_path,
  506|         "instrument": instrument,
  507|         "n_labels": len(labels),
  508|     }
  509|     return ev

### research.zone_mapping.rare_zone_detection_eval:evaluate_all_detectors  (src/research/zone_mapping/rare_zone_detection_eval.py:248-363)
  248| def evaluate_all_detectors(
  249|     labels: Sequence[BarJointLabel],
  250|     *,
  251|     K_values: Sequence[int] = DEFAULT_K_VALUES,
  252|     rare_zones: Sequence[str] = RARE_ZONES,
  253|     persistent_zones: Sequence[str] = PERSISTENT_ZONES,
  254|     n_random_trials: int = 50,
  255|     random_seed: int = 42,
  256| ) -> dict[str, Any]:
  257|     """Full multi-K, multi-detector evaluation pack."""
  258|     rare_sig = find_zone_entries(labels, target_zones=rare_zones)
  259|     pers_sig = find_zone_entries(labels, target_zones=persistent_zones)
  260|     any_sig = find_zone_entries(
  261|         labels,
  262|         target_zones=tuple(
  263|             sorted({lab.zone_id for lab in labels if lab.zone_id and lab.zone_id != "__outside__"})
  264|         ),
  265|     )
  266|     # any zone change: target all zones that appear
  267|     any_change = find_zone_entries(
  268|         labels,
  269|         target_zones=tuple({lab.zone_id for lab in labels}),
  270|     )
  271| 
  272|     results_by_K: dict[str, Any] = {}
  273|     rng = random.Random(random_seed)
  274| 
  275|     for K in K_values:
  276|         K = int(K)
  277|         rare_m = evaluate_detector(labels, rare_sig, K=K, detector_name="rare_zone_entry")
  278|         pers_m = evaluate_detector(
  279|             labels, pers_sig, K=K, detector_name="persistent_zone_entry"
  280|         )
  281|         any_m = evaluate_detector(labels, any_change, K=K, detector_name="any_zone_entry")
  282| 
  283|         # Random baseline: mean ± empirical over trials
  284|         rand_precs: list[float] = []
  285|         rand_recalls: list[float] = []
  286|         rand_fa: list[float] = []
  287|         rand_leads: list[float] = []
  288|         for _ in range(n_random_trials):
  289|             rsig = _random_signals(
  290|                 len(labels), len(rare_sig), rng=rng, labels=labels
  291|             )
  292|             rm = evaluate_detector(labels, rsig, K=K, detector_name="random_timing")
  293|             rand_precs.append(rm["precision"])
  294|             rand_recalls.append(rm["recall"])
  295|             rand_fa.append(rm["false_alarm_rate"])
  296|             if rm["lead_time_bars"]["mean"] is not None:
  297|                 rand_leads.append(float(rm["lead_time_bars"]["mean"]))
  298| 
  299|         def _mean(xs: list[float]) -> Optional[float]:
  300|             return float(sum(xs) / len(xs)) if xs else None
  301| 
  302|         def _std(xs: list[float]) -> Optional[float]:
  303|             if len(xs) < 2:
  304|                 return 0.0 if xs else None
  305|             m = sum(xs) / len(xs)
  306|             return float((sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5)
  307| 
  308|         random_summary = {
  309|             "detector": "random_timing",
  310|             "K": K,
  311|             "n_trials": n_random_trials,
  312|             "n_signals_matched_to_rare": len(rare_sig),
  313|             "precision_mean": _mean(rand_precs),
  314|             "precision_std": _std(rand_precs),
  315|             "recall_mean": _mean(rand_recalls),
  316|             "recall_std": _std(rand_recalls),
  317|             "false_alarm_rate_mean": _mean(rand_fa),
  318|             "false_alarm_rate_std": _std(rand_fa),
  319|             "lead_time_mean_of_means": _mean(rand_leads),
  320|             # lift of rare vs random precision
  321|             "precision_lift_vs_random": (
  322|                 (rare_m["precision"] / _mean(rand_precs))
  323|                 if _mean(rand_precs) and _mean(rand_precs) > 0
  324|                 else None
  325|             ),
  326|         }
  327| 
  328|         results_by_K[str(K)] = {
  329|             "rare_zone_entry": rare_m,
  330|             "persistent_zone_entry": pers_m,
  331|             "any_zone_entry": any_m,
  332|             "random_timing": random_summary,
  333|             "precision_delta_vs_persistent": rare_m["precision"] - pers_m["precision"],
  334|             "precision_delta_vs_random": (
  335|                 rare_m["precision"] - float(random_summary["precision_mean"] or 0.0)
  336|             ),
  337|             "recall_delta_vs_persistent": rare_m["recall"] - pers_m["recall"],
  338|             "recall_delta_vs_random": (
  339|                 rare_m["recall"] - float(random_summary["recall_mean"] or 0.0)
  340|             ),
  341|         }
  342| 
  343|     return {
  344|         "schema_version": "rare_zone_detection_eval_v1",
  345|         "rare_zones": list(rare_zones),
  346|         "persistent_zones": list(persistent_zones),
  347|         "n_bars": len(labels),
  348|         "n_rare_signals": len(rare_sig),
  349|         "n_persistent_signals": len(pers_sig),
  350|         "n_any_zone_change_signals": len(any_change),
  351|         "n_displacement_starts": len(_displacement_start_indices(labels)),
  352|         "K_values": list(K_values),
  353|         "n_random_trials": n_random_trials,
  354|         "random_seed": random_seed,
  355|         "by_K": results_by_K,
  356|         "definitions": {
  357|             "signal": "transition into target zone set",
  358|             "precision": "P(DISPLACEMENT start in [t, t+K] | signal at t)",
  359|             "recall": "P(rare signal in [t0-K, t0] | DISPLACEMENT start at t0)",
  360|             "false_alarm_rate": "1 - precision (among signals)",
  361|             "lead_time": "bars from signal to first DISPLACEMENT start in window (TP only)",
  362|         },
  363|     }

### research.zone_mapping.rare_zone_detection_eval:evaluate_detector  (src/research/zone_mapping/rare_zone_detection_eval.py:119-216)
  119| def evaluate_detector(
  120|     labels: Sequence[BarJointLabel],
  121|     signals: Sequence[SignalEvent],
  122|     *,
  123|     K: int,
  124|     detector_name: str,
  125| ) -> dict[str, Any]:
  126|     """
  127|     Precision / recall / lead-time / false-alarm for one signal set and horizon K.
  128|     """
  129|     n_bars = len(labels)
  130|     disp_starts = _displacement_start_indices(labels)
  131|     disp_set = set(disp_starts)
  132|     sig_idx = sorted(s.index for s in signals)
  133|     n_sig = len(signals)
  134|     n_disp = len(disp_starts)
  135| 
  136|     tp = 0
  137|     fp = 0
  138|     lead_times: list[int] = []
  139|     tp_by_zone: Counter = Counter()
  140|     fp_by_zone: Counter = Counter()
  141| 
  142|     for sig in signals:
  143|         t = sig.index
  144|         d = _first_disp_in_window(disp_starts, t, K)
  145|         if d is not None:
  146|             tp += 1
  147|             lead_times.append(int(d - t))
  148|             tp_by_zone[sig.zone_entered] += 1
  149|         else:
  150|             fp += 1
  151|             fp_by_zone[sig.zone_entered] += 1
  152| 
  153|     # Recall: fraction of DISPLACEMENT starts with a signal in [t0-K, t0]
  154|     recalled = 0
  155|     for t0 in disp_starts:
  156|         if _has_signal_in_backward_window(sig_idx, t0, K):
  157|             recalled += 1
  158| 
  159|     precision = float(tp) / n_sig if n_sig else 0.0
  160|     recall = float(recalled) / n_disp if n_disp else 0.0
  161|     f1 = (
  162|         (2 * precision * recall / (precision + recall))
  163|         if (precision + recall) > 0
  164|         else 0.0
  165|     )
  166|     false_alarm_rate = float(fp) / n_sig if n_sig else 0.0  # among signals
  167|     # Rate of false alarms per bar (and per 1000 bars)
  168|     fa_per_bar = float(fp) / n_bars if n_bars else 0.0
  169|     signal_rate = float(n_sig) / n_bars if n_bars else 0.0
  170| 
  171|     lead_summary: dict[str, Any]
  172|     if lead_times:
  173|         srt = sorted(lead_times)
  174|         lead_summary = {
  175|             "n": len(lead_times),
  176|             "mean": float(sum(lead_times) / len(lead_times)),
  177|             "median": float(srt[len(srt) // 2]),
  178|             "p25": float(srt[len(srt) // 4]),
  179|             "p75": float(srt[(3 * len(srt)) // 4]),
  180|             "frac_lead_0": sum(1 for x in lead_times if x == 0) / len(lead_times),
  181|             "frac_lead_ge_1": sum(1 for x in lead_times if x >= 1) / len(lead_times),
  182|             "histogram": {str(k): v for k, v in sorted(Counter(lead_times).items())},
  183|         }
  184|     else:
  185|         lead_summary = {
  186|             "n": 0,
  187|             "mean": None,
  188|             "median": None,
  189|             "p25": None,
  190|             "p75": None,
  191|             "frac_lead_0": None,
  192|             "frac_lead_ge_1": None,
  193|             "histogram": {},
  194|         }
  195| 
  196|     return {
  197|         "detector": detector_name,
  198|         "K": int(K),
  199|         "n_bars": n_bars,
  200|         "n_signals": n_sig,
  201|         "n_displacement_starts": n_disp,
  202|         "tp": tp,
  203|         "fp": fp,
  204|         "fn": n_disp - recalled,  # missed displacements
  205|         "recalled_displacements": recalled,
  206|         "precision": precision,
  207|         "recall": recall,
  208|         "f1": f1,
  209|         "false_alarm_rate": false_alarm_rate,
  210|         "false_alarms_per_bar": fa_per_bar,
  211|         "false_alarms_per_1000_bars": 1000.0 * fa_per_bar,
  212|         "signal_rate_per_bar": signal_rate,
  213|         "lead_time_bars": lead_summary,
  214|         "tp_by_zone_entered": dict(tp_by_zone),
  215|         "fp_by_zone_entered": dict(fp_by_zone),
  216|     }

### research.zone_mapping.rare_zone_detection_eval:_has_signal_in_backward_window  (src/research/zone_mapping/rare_zone_detection_eval.py:104-116)
  104| def _has_signal_in_backward_window(
  105|     signal_indices_sorted: Sequence[int], t0: int, K: int
  106| ) -> bool:
  107|     """True if some signal index ∈ [t0−K, t0]."""
  108|     lo = t0 - K
  109|     # binary-search style linear scan ok for moderate N
  110|     for s in signal_indices_sorted:
  111|         if s < lo:
  112|             continue
  113|         if s > t0:
  114|             break
  115|         return True
  116|     return False

### research.zone_mapping.rare_zone_detection_eval:_random_signals  (src/research/zone_mapping/rare_zone_detection_eval.py:219-245)
  219| def _random_signals(
  220|     n_bars: int,
  221|     n_signals: int,
  222|     *,
  223|     rng: random.Random,
  224|     labels: Sequence[BarJointLabel],
  225| ) -> list[SignalEvent]:
  226|     """Uniform random bar indices as fake 'entries' (index ≥ 1)."""
  227|     if n_bars < 2 or n_signals <= 0:
  228|         return []
  229|     # sample without replacement when possible
  230|     pool = list(range(1, n_bars))
  231|     if n_signals >= len(pool):
  232|         chosen = pool
  233|     else:
  234|         chosen = rng.sample(pool, n_signals)
  235|     out: list[SignalEvent] = []
  236|     for i in sorted(chosen):
  237|         out.append(
  238|             SignalEvent(
  239|                 index=i,
  240|                 timestamp=labels[i].timestamp,
  241|                 zone_entered="__random__",
  242|                 zone_from=labels[i - 1].zone_id if i > 0 else "",
  243|             )
  244|         )
  245|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels  src/research/zone_mapping/crt_zone_crosstab.py:68  `def collect_crt_zone_joint_labels(`  - Align CRT post-candle state with mapper best_zone_id on every post-init bar.
- research.zone_mapping.rare_zone_detection_eval:find_zone_entries  src/research/zone_mapping/rare_zone_detection_eval.py:63  `def find_zone_entries(`  - Bars where best_zone_id transitions into one of target_zones.
- research.zone_mapping.rare_zone_detection_eval:_first_disp_in_window  src/research/zone_mapping/rare_zone_detection_eval.py:90  `def _first_disp_in_window(`  - First DISPLACEMENT start index in [t, t+K], or None.
- research.zone_mapping.displacement_zone_event_study:find_displacement_starts  src/research/zone_mapping/displacement_zone_event_study.py:35  `def find_displacement_starts(labels: Sequence[BarJointLabel]) -> list[DisplacementEvent]:`  - Indices of first bar of each DISPLACEMENT run.
TRIVIAL (omitted, <= 4 lines): _displacement_start_indices

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_mean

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


============================== PACKET B-0407 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0407 (tier B) - root research.zone_mapping.rare_zone_fa_characterization:fa_char_to_markdown
- Intended behaviour (spec):
  [research.zone_mapping.rare_zone_fa_characterization] (authority: src/research/zone_mapping/rare_zone_fa_characterization.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - False-alarm characterization for rare-zone → DISPLACEMENT detection.
  - For a fixed horizon K: - Partition signals by entered rare zone (1/4/5/6) - Label TP vs FA (DISPLACEMENT start in [t, t+K]?) - Follow CRT state path for the next H bars (default 20) - Taxonomy of post-signal CRT evolution - Compare FA vs TP evolution distributions (overall and per zone)
  - Research-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): fa_char_to_markdown
- Called from: scripts.research.build_rare_zone_fa_characterization:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.rare_zone_fa_characterization:fa_char_to_markdown  (src/research/zone_mapping/rare_zone_fa_characterization.py:377-488)
  377| def fa_char_to_markdown(rep: Mapping[str, Any], *, title: str = "") -> str:
  378|     K = rep.get("K")
  379|     follow = rep.get("follow_bars")
  380|     lines = [
  381|         title or "# Rare-zone false-alarm characterization",
  382|         "",
  383|         f"**K={K}** (TP if DISPLACEMENT in [t,t+K]) · **Follow={follow} bars** CRT path",
  384|         "",
  385|         f"Signals: **{rep.get('n_signals')}** · TP: **{rep.get('n_tp')}** · FA: **{rep.get('n_fa')}** · "
  386|         f"Precision: **{100*float(rep.get('precision') or 0):.1f}%**",
  387|         "",
  388|         "## Definitions",
  389|         "",
  390|     ]
  391|     for k, v in (rep.get("definitions") or {}).items():
  392|         lines.append(f"- **{k}:** {v}")
  393| 
  394|     overall = rep.get("overall") or {}
  395|     fa_o = overall.get("FA") or {}
  396|     tp_o = overall.get("TP") or {}
  397| 
  398|     lines.extend(
  399|         [
  400|             "",
  401|             "## FA vs TP — primary CRT evolution",
  402|             "",
  403|             "| primary evolution | FA n | FA % | TP n | TP % | Δpp (FA−TP) |",
  404|             "|---|---:|---:|---:|---:|---:|",
  405|         ]
  406|     )
  407|     primaries = sorted(
  408|         set(fa_o.get("by_primary") or {}) | set(tp_o.get("by_primary") or {}),
  409|         key=lambda p: -((fa_o.get("by_primary") or {}).get(p, 0)),
  410|     )
  411|     for p in primaries:
  412|         fa_n = int((fa_o.get("by_primary") or {}).get(p, 0))
  413|         tp_n = int((tp_o.get("by_primary") or {}).get(p, 0))
  414|         fa_p = float((fa_o.get("by_primary_pct") or {}).get(p, 0.0))
  415|         tp_p = float((tp_o.get("by_primary_pct") or {}).get(p, 0.0))
  416|         lines.append(
  417|             f"| {p} | {fa_n} | {fa_p:.1f} | {tp_n} | {tp_p:.1f} | {fa_p - tp_p:+.1f} |"
  418|         )
  419| 
  420|     lines.extend(
  421|         [
  422|             "",
  423|             f"Mean max structural depth — FA: {fa_o.get('mean_max_structural_depth')} · "
  424|             f"TP: {tp_o.get('mean_max_structural_depth')}",
  425|             "",
  426|             "## FA partition by rare zone entered",
  427|             "",
  428|             "| zone | n_FA | n_TP | precision | top FA evolution |",
  429|             "|---|---:|---:|---:|---|",
  430|         ]
  431|     )
  432|     by_zone = rep.get("by_zone") or {}
  433|     for z in rep.get("rare_zones") or []:
  434|         zpack = by_zone.get(z) or {}
  435|         fa_z = zpack.get("FA") or {}
  436|         top = ""
  437|         if fa_z.get("by_primary"):
  438|             top_k = list((fa_z["by_primary"] or {}).items())[:2]
  439|             top = ", ".join(f"{a} ({b})" for a, b in top_k)
  440|         lines.append(
  441|             f"| {z} | {zpack.get('n_fa', 0)} | {zpack.get('n_tp', 0)} | "
  442|             f"{100*float(zpack.get('precision') or 0):.1f}% | {top} |"
  443|         )
  444| 
  445|     lines.extend(["", "## Per-zone FA primary evolution (%)", ""])
  446|     # table zones × primaries
  447|     all_p = set()
  448|     for z in rep.get("rare_zones") or []:
  449|         all_p |= set(((by_zone.get(z) or {}).get("FA") or {}).get("by_primary") or {})
  450|     all_p_l = sorted(all_p)
  451|     if all_p_l:
  452|         lines.append("| zone | " + " | ".join(all_p_l) + " |")
  453|         lines.append("|---|" + "|".join(["---:" for _ in all_p_l]) + "|")
  454|         for z in rep.get("rare_zones") or []:
  455|             fa_z = (by_zone.get(z) or {}).get("FA") or {}
  456|             pct = fa_z.get("by_primary_pct") or {}
  457|             n = fa_z.get("n") or 1
  458|             cells = " | ".join(f"{float(pct.get(p, 0)):.1f}" for p in all_p_l)
  459|             lines.append(f"| {z} (n={fa_z.get('n', 0)}) | {cells} |")
  460| 
  461|     lines.extend(["", "## Per-zone TP primary evolution (%)", ""])
  462|     all_p_tp = set()
  463|     for z in rep.get("rare_zones") or []:
  464|         all_p_tp |= set(((by_zone.get(z) or {}).get("TP") or {}).get("by_primary") or {})
  465|     all_p_tp_l = sorted(all_p_tp)
  466|     if all_p_tp_l:
  467|         lines.append("| zone | " + " | ".join(all_p_tp_l) + " |")
  468|         lines.append("|---|" + "|".join(["---:" for _ in all_p_tp_l]) + "|")
  469|         for z in rep.get("rare_zones") or []:
  470|             tp_z = (by_zone.get(z) or {}).get("TP") or {}
  471|             pct = tp_z.get("by_primary_pct") or {}
  472|             cells = " | ".join(f"{float(pct.get(p, 0)):.1f}" for p in all_p_tp_l)
  473|             lines.append(f"| {z} (n={tp_z.get('n', 0)}) | {cells} |")
  474| 
  475|     lines.extend(["", "## Sample FA paths (compressed runs)", ""])
  476|     for s in (rep.get("samples") or {}).get("FA") or []:
  477|         lines.append(
  478|             f"- `{s.get('timestamp')}` enter **{s.get('zone_entered')}** → "
  479|             f"**{s.get('primary')}**: {s.get('path_runs')}"
  480|         )
  481|     lines.extend(["", "## Sample TP paths (compressed runs)", ""])
  482|     for s in (rep.get("samples") or {}).get("TP") or []:
  483|         lines.append(
  484|             f"- `{s.get('timestamp')}` enter **{s.get('zone_entered')}** → "
  485|             f"**{s.get('primary')}**: {s.get('path_runs')}"
  486|         )
  487|     lines.append("")
  488|     return "\n".join(lines)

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


============================== PACKET B-0408 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0408 (tier B) - root research.zone_mapping.rare_zone_fa_characterization:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.rare_zone_fa_characterization] (authority: src/research/zone_mapping/rare_zone_fa_characterization.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - False-alarm characterization for rare-zone → DISPLACEMENT detection.
  - For a fixed horizon K: - Partition signals by entered rare zone (1/4/5/6) - Label TP vs FA (DISPLACEMENT start in [t, t+K]?) - Follow CRT state path for the next H bars (default 20) - Taxonomy of post-signal CRT evolution - Compare FA vs TP evolution distributions (overall and per zone)
  - Research-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_from_csv -> characterize_false_alarms -> extract_crt_path -> classify_crt_evolution -> _sample_paths -> _compress_runs
- Called from: scripts.research.build_rare_zone_fa_characterization:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.rare_zone_fa_characterization:run_from_csv  (src/research/zone_mapping/rare_zone_fa_characterization.py:491-505)
  491| def run_from_csv(
  492|     csv_path: str,
  493|     *,
  494|     instrument: str = "XAUUSD",
  495|     K: int = DEFAULT_K,
  496|     follow: int = DEFAULT_FOLLOW,
  497| ) -> dict[str, Any]:
  498|     labels = collect_crt_zone_joint_labels(csv_path, instrument=instrument)
  499|     rep = characterize_false_alarms(labels, K=K, follow=follow)
  500|     rep["meta"] = {
  501|         "csv_path": csv_path,
  502|         "instrument": instrument,
  503|         "n_labels": len(labels),
  504|     }
  505|     return rep

### research.zone_mapping.rare_zone_fa_characterization:characterize_false_alarms  (src/research/zone_mapping/rare_zone_fa_characterization.py:195-333)
  195| def characterize_false_alarms(
  196|     labels: Sequence[BarJointLabel],
  197|     *,
  198|     K: int = DEFAULT_K,
  199|     follow: int = DEFAULT_FOLLOW,
  200|     rare_zones: Sequence[str] = RARE_ZONES,
  201| ) -> dict[str, Any]:
  202|     """
  203|     Partition rare-zone signals into TP/FA; label 20-bar CRT evolution; compare.
  204|     """
  205|     K = int(K)
  206|     follow = int(follow)
  207|     rare = tuple(rare_zones)
  208|     signals = find_zone_entries(labels, target_zones=rare)
  209|     disp_starts = [e.t0_index for e in find_displacement_starts(labels)]
  210|     disp_set = set(disp_starts)
  211| 
  212|     records: list[dict[str, Any]] = []
  213|     for sig in signals:
  214|         t = sig.index
  215|         d = _first_disp_in_window(disp_starts, t, K)
  216|         is_tp = d is not None
  217|         path = extract_crt_path(labels, t, follow)
  218|         tax = classify_crt_evolution(
  219|             path,
  220|             is_tp=is_tp,
  221|             K=K,
  222|             disp_starts_set=disp_set,
  223|             signal_index=t,
  224|         )
  225|         lead = int(d - t) if d is not None else None
  226|         records.append(
  227|             {
  228|                 "signal_index": t,
  229|                 "timestamp": sig.timestamp,
  230|                 "zone_entered": sig.zone_entered,
  231|                 "zone_from": sig.zone_from,
  232|                 "is_tp": is_tp,
  233|                 "label": "TP" if is_tp else "FA",
  234|                 "lead_to_disp": lead,
  235|                 "primary_evolution": tax.primary,
  236|                 "tags": list(tax.tags),
  237|                 "unique_states": list(tax.unique_states),
  238|                 "max_structural_depth": tax.max_structural_depth,
  239|                 "state_path_compact": "→".join(tax.unique_states),
  240|                 # full path can be long; store only for samples
  241|             }
  242|         )
  243| 
  244|     # Aggregations
  245|     def _agg(subset: list[dict[str, Any]]) -> dict[str, Any]:
  246|         n = len(subset)
  247|         by_primary = Counter(r["primary_evolution"] for r in subset)
  248|         by_zone = Counter(r["zone_entered"] for r in subset)
  249|         tag_c = Counter()
  250|         for r in subset:
  251|             for tag in r["tags"]:
  252|                 if tag.startswith("TRANS_"):
  253|                     continue  # keep path tags separate volume
  254|                 tag_c[tag] += 1
  255|         # zone × primary
  256|         zone_primary: dict[str, Counter] = defaultdict(Counter)
  257|         for r in subset:
  258|             zone_primary[r["zone_entered"]][r["primary_evolution"]] += 1
  259|         return {
  260|             "n": n,
  261|             "by_primary": {k: int(v) for k, v in by_primary.most_common()},
  262|             "by_primary_pct": {
  263|                 k: (100.0 * v / n if n else 0.0) for k, v in by_primary.most_common()
  264|             },
  265|             "by_zone": {k: int(v) for k, v in by_zone.most_common()},
  266|             "tag_counts": {k: int(v) for k, v in tag_c.most_common(40)},
  267|             "zone_x_primary": {
  268|                 z: {p: int(c) for p, c in cnt.most_common()}
  269|                 for z, cnt in zone_primary.items()
  270|             },
  271|             "mean_max_structural_depth": (
  272|                 float(sum(r["max_structural_depth"] for r in subset) / n) if n else None
  273|             ),
  274|         }
  275| 
  276|     fa = [r for r in records if not r["is_tp"]]
  277|     tp = [r for r in records if r["is_tp"]]
  278| 
  279|     fa_by_zone = {z: [r for r in fa if r["zone_entered"] == z] for z in rare}
  280|     tp_by_zone = {z: [r for r in tp if r["zone_entered"] == z] for z in rare}
  281| 
  282|     # Delta primary % (FA − TP) for shared primaries
  283|     fa_pct = _agg(fa)["by_primary_pct"]
  284|     tp_pct = _agg(tp)["by_primary_pct"]
  285|     all_prim = sorted(set(fa_pct) | set(tp_pct))
  286|     primary_delta = {
  287|         p: float(fa_pct.get(p, 0.0) - tp_pct.get(p, 0.0)) for p in all_prim
  288|     }
  289| 
  290|     return {
  291|         "schema_version": "rare_zone_fa_characterization_v1",
  292|         "K": K,
  293|         "follow_bars": follow,
  294|         "rare_zones": list(rare),
  295|         "n_signals": len(records),
  296|         "n_tp": len(tp),
  297|         "n_fa": len(fa),
  298|         "precision": len(tp) / len(records) if records else 0.0,
  299|         "overall": {
  300|             "FA": _agg(fa),
  301|             "TP": _agg(tp),
  302|             "primary_pct_delta_FA_minus_TP": primary_delta,
  303|         },
  304|         "by_zone": {
  305|             z: {
  306|                 "FA": _agg(fa_by_zone[z]),
  307|                 "TP": _agg(tp_by_zone[z]),
  308|                 "n_fa": len(fa_by_zone[z]),
  309|                 "n_tp": len(tp_by_zone[z]),
  310|                 "precision": (
  311|                     len(tp_by_zone[z]) / (len(tp_by_zone[z]) + len(fa_by_zone[z]))
  312|                     if (tp_by_zone[z] or fa_by_zone[z])
  313|                     else 0.0
  314|                 ),
  315|             }
  316|             for z in rare
  317|         },
  318|         # compact sample paths for inspection
  319|         "samples": {
  320|             "FA": _sample_paths(labels, fa, follow, n=12),
  321|             "TP": _sample_paths(labels, tp, follow, n=12),
  322|         },
  323|         "definitions": {
  324|             "TP": f"DISPLACEMENT start in [t, t+{K}]",
  325|             "FA": f"no DISPLACEMENT start in [t, t+{K}]",
  326|             "follow": f"CRT path on bars [t, t+{follow}]",
  327|             "LATE_DISPLACEMENT": f"DISPLACEMENT start in (t+{K}, t+{follow}]",
  328|             "REACHED_EXPANSION_NO_DISP": "saw EXPANSION without DISPLACEMENT in follow window",
  329|             "RANGE_TO_SWEEP_ONLY": "only RANGE/SWEEP (no DISPLACEMENT+)",
  330|             "FAILED_BREAKOUT_LIKE": "SWEEP/EXPANSION/RETEST without DISPLACEMENT (FA)",
  331|             "QUIET_RANGE": "only RANGE/SHADOW (FA)",
  332|         },
  333|     }

### research.zone_mapping.rare_zone_fa_characterization:extract_crt_path  (src/research/zone_mapping/rare_zone_fa_characterization.py:73-81)
   73| def extract_crt_path(
   74|     labels: Sequence[BarJointLabel], t: int, follow: int
   75| ) -> list[str]:
   76|     """CRT states on bars [t, t+follow] inclusive (capped at stream end)."""
   77|     path: list[str] = []
   78|     hi = min(len(labels) - 1, t + follow)
   79|     for i in range(t, hi + 1):
   80|         path.append(labels[i].crt_state)
   81|     return path

### research.zone_mapping.rare_zone_fa_characterization:classify_crt_evolution  (src/research/zone_mapping/rare_zone_fa_characterization.py:84-192)
   84| def classify_crt_evolution(
   85|     path: Sequence[str],
   86|     *,
   87|     is_tp: bool,
   88|     K: int,
   89|     disp_starts_set: set[int],
   90|     signal_index: int,
   91| ) -> PathTaxonomy:
   92|     """
   93|     Label subsequent CRT evolution after a rare-zone signal.
   94| 
   95|     Tags are multi-hot; primary is the highest-priority tag that applies.
   96|     """
   97|     if not path:
   98|         return PathTaxonomy("OTHER_MIXED", ("EMPTY_PATH",), tuple(), tuple(), 0)
   99| 
  100|     states = list(path)
  101|     uniq = []
  102|     for s in states:
  103|         if s not in uniq:
  104|             uniq.append(s)
  105|     uniq_t = tuple(uniq)
  106|     tags: list[str] = []
  107| 
  108|     has = set(states)
  109|     depth = max(_STATE_DEPTH.get(s, 0) for s in states)
  110| 
  111|     # Path shape tags
  112|     if has <= {"RANGE"}:
  113|         tags.append("STAYED_RANGE")
  114|     if has <= {"SWEEP"} or (has <= {"RANGE", "SWEEP"} and "SWEEP" in has and "DISPLACEMENT" not in has):
  115|         if "SWEEP" in has and "RANGE" in has:
  116|             tags.append("RANGE_TO_SWEEP_ONLY")
  117|         elif has <= {"SWEEP"}:
  118|             tags.append("STAYED_SWEEP")
  119| 
  120|     if "DISPLACEMENT" in has:
  121|         tags.append("SAW_DISPLACEMENT")
  122|     if "EXPANSION" in has and "DISPLACEMENT" not in has:
  123|         tags.append("REACHED_EXPANSION_NO_DISP")
  124|     if "EXPANSION" in has and "DISPLACEMENT" in has:
  125|         tags.append("EXPANSION_AFTER_DISP")
  126|     if "RETEST" in has:
  127|         tags.append("REACHED_RETEST")
  128|     if "EXECUTION" in has:
  129|         tags.append("REACHED_EXECUTION")
  130|     if "SHADOW_PENDING" in has or "EXPIRED" in has:
  131|         tags.append("SHADOW_OR_EXPIRED")
  132| 
  133|     # Transitions present
  134|     for a, b in zip(states, states[1:]):
  135|         if a != b:
  136|             tags.append(f"TRANS_{a}_TO_{b}")
  137| 
  138|     # Late DISPLACEMENT: start in (t+K, t+follow]
  139|     late = False
  140|     for d in sorted(disp_starts_set):
  141|         if d <= signal_index + K:
  142|             continue
  143|         if d > signal_index + len(states) - 1:
  144|             break
  145|         if signal_index < d <= signal_index + (len(states) - 1):
  146|             late = True
  147|             break
  148|     if late and not is_tp:
  149|         tags.append("LATE_DISPLACEMENT")
  150|     if is_tp:
  151|         tags.append("TP_DISPLACEMENT_IN_K")
  152|         tags.append("REACHED_DISPLACEMENT")
  153| 
  154|     # Failed breakout heuristic: saw SWEEP and/or EXPANSION-ish structure without DISPLACEMENT
  155|     if not is_tp and "DISPLACEMENT" not in has and (
  156|         "SWEEP" in has or "EXPANSION" in has or "RETEST" in has
  157|     ):
  158|         tags.append("FAILED_BREAKOUT_LIKE")
  159|     if not is_tp and has <= {"RANGE", "SHADOW_PENDING"}:
  160|         tags.append("QUIET_RANGE")
  161| 
  162|     # Primary label
  163|     primary = "OTHER_MIXED"
  164|     for cand in _PRIMARY_PRIORITY:
  165|         if cand in tags:
  166|             primary = cand
  167|             break
  168|     if primary == "OTHER_MIXED":
  169|         if "RANGE_TO_SWEEP_ONLY" in tags:
  170|             primary = "RANGE_TO_SWEEP_ONLY"
  171|         elif "STAYED_RANGE" in tags:
  172|             primary = "STAYED_RANGE"
  173|         elif "FAILED_BREAKOUT_LIKE" in tags:
  174|             primary = "FAILED_BREAKOUT_LIKE"
  175|         elif "QUIET_RANGE" in tags:
  176|             primary = "STAYED_RANGE"
  177| 
  178|     # Deduplicate tags preserving order
  179|     seen: set[str] = set()
  180|     tags_u: list[str] = []
  181|     for t in tags:
  182|         if t not in seen:
  183|             seen.add(t)
  184|             tags_u.append(t)
  185| 
  186|     return PathTaxonomy(
  187|         primary=primary,
  188|         tags=tuple(tags_u),
  189|         state_path=tuple(states),
  190|         unique_states=uniq_t,
  191|         max_structural_depth=depth,
  192|     )

### research.zone_mapping.rare_zone_fa_characterization:_sample_paths  (src/research/zone_mapping/rare_zone_fa_characterization.py:336-357)
  336| def _sample_paths(
  337|     labels: Sequence[BarJointLabel],
  338|     recs: Sequence[Mapping[str, Any]],
  339|     follow: int,
  340|     n: int = 10,
  341| ) -> list[dict[str, Any]]:
  342|     out: list[dict[str, Any]] = []
  343|     for r in recs[:n]:
  344|         t = int(r["signal_index"])
  345|         path = extract_crt_path(labels, t, follow)
  346|         # compress runs: RANGE×5 → SWEEP×2
  347|         compact = _compress_runs(path)
  348|         out.append(
  349|             {
  350|                 "timestamp": r["timestamp"],
  351|                 "zone_entered": r["zone_entered"],
  352|                 "primary": r["primary_evolution"],
  353|                 "path_runs": compact,
  354|                 "unique_states": r["unique_states"],
  355|             }
  356|         )
  357|     return out

### research.zone_mapping.rare_zone_fa_characterization:_compress_runs  (src/research/zone_mapping/rare_zone_fa_characterization.py:360-374)
  360| def _compress_runs(path: Sequence[str]) -> str:
  361|     if not path:
  362|         return ""
  363|     parts: list[str] = []
  364|     cur = path[0]
  365|     n = 1
  366|     for s in path[1:]:
  367|         if s == cur:
  368|             n += 1
  369|         else:
  370|             parts.append(f"{cur}×{n}")
  371|             cur = s
  372|             n = 1
  373|     parts.append(f"{cur}×{n}")
  374|     return " → ".join(parts)
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels  src/research/zone_mapping/crt_zone_crosstab.py:68  `def collect_crt_zone_joint_labels(`  - Align CRT post-candle state with mapper best_zone_id on every post-init bar.
- research.zone_mapping.rare_zone_detection_eval:find_zone_entries  src/research/zone_mapping/rare_zone_detection_eval.py:63  `def find_zone_entries(`  - Bars where best_zone_id transitions into one of target_zones.
- research.zone_mapping.displacement_zone_event_study:find_displacement_starts  src/research/zone_mapping/displacement_zone_event_study.py:35  `def find_displacement_starts(labels: Sequence[BarJointLabel]) -> list[DisplacementEvent]:`  - Indices of first bar of each DISPLACEMENT run.
- research.zone_mapping.rare_zone_detection_eval:_first_disp_in_window  src/research/zone_mapping/rare_zone_detection_eval.py:90  `def _first_disp_in_window(`  - First DISPLACEMENT start index in [t, t+K], or None.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_agg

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


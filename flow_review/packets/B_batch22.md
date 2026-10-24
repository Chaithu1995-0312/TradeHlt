
============================== PACKET B-0208 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0208 (tier B) - root research.evidence.__main__:main
- Intended behaviour (spec):
  [research.evidence.queries] (authority: src/research/evidence/queries.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Named evidence queries over column maps.
  - Input is a dict[str, list] of equal length (already flattened `features.*` keys). Output is EvidenceRecord list. No model. No re-detection. No new market formula.
  [research.evidence.records] (authority: src/research/evidence/records.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Evidence records — measurements, not predictions.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _finite_at -> _pct -> _mean -> contrast_confidence -> descriptive_confidence -> regime_discovery [i] -> opportunity_quality [i] -> exit_research [i]
- Called from: research.evidence.asymmetry_contract:_cell_mean, research.evidence.asymmetry_contract:measure, research.evidence.atlases:_value_bundle, research.evidence.atlases:asymmetry_atlas, research.evidence.atlases:leakage_atlas

CODE (only these functions are under review; STUBS are context only)
### research.evidence.queries:_finite_at  (src/research/evidence/queries.py:32-43)
   32| def _finite_at(vals: Sequence[Any]) -> list[tuple[int, float]]:
   33|     out: list[tuple[int, float]] = []
   34|     for i, v in enumerate(vals):
   35|         if v is None:
   36|             continue
   37|         try:
   38|             x = float(v)
   39|         except (TypeError, ValueError):
   40|             continue
   41|         if x == x:
   42|             out.append((i, x))
   43|     return out

### research.evidence.queries:_pct  (src/research/evidence/queries.py:51-61)
   51| def _pct(xs: Sequence[float], p: float) -> float | None:
   52|     if not xs:
   53|         return None
   54|     s = sorted(xs)
   55|     if len(s) == 1:
   56|         return s[0]
   57|     k = (len(s) - 1) * (p / 100.0)
   58|     lo = int(k)
   59|     hi = min(lo + 1, len(s) - 1)
   60|     frac = k - lo
   61|     return s[lo] + (s[hi] - s[lo]) * frac

### research.evidence.records:contrast_confidence  (src/research/evidence/records.py:54-62)
   54| def contrast_confidence(n: int, abs_delta: float, floor: float = 0.02) -> str:
   55|     """Rate/mean contrast. Never CERTAIN — that band is reserved for file counts."""
   56|     if n < 30:
   57|         return "INSUFFICIENT"
   58|     if abs_delta < floor:
   59|         return "POSSIBLE"
   60|     if n >= 1000 and abs_delta >= 0.05:
   61|         return "LIKELY"
   62|     return "POSSIBLE"

### research.evidence.queries:regime_discovery  (src/research/evidence/queries.py:293-329)
  293| def regime_discovery(cols: dict[str, list]) -> list[EvidenceRecord]:
  294|     y = _as_float_y(_y_tp1(cols))
  295|     n = len(y)
  296|     recs: list[EvidenceRecord] = []
  297|     seen_side = False
  298|     for col, label in _REGIME_COLS:
  299|         if col not in cols:
  300|             continue
  301|         if label == "side" and seen_side:
  302|             continue
  303|         if label == "side":
  304|             seen_side = True
  305|         buckets: dict[str, list[float]] = defaultdict(list)
  306|         for i, raw in enumerate(cols[col]):
  307|             if y[i] is None:
  308|                 continue
  309|             buckets[str(raw)].append(float(y[i]))
  310|         cells = {
  311|             k: {"n": len(vs), "y_tp1": round(_mean(vs) or 0.0, 4)}
  312|             for k, vs in sorted(buckets.items(), key=lambda kv: -len(kv[1]))
  313|         }
  314|         rates = [c["y_tp1"] for c in cells.values() if c["n"] >= 30]
  315|         spread = (max(rates) - min(rates)) if len(rates) >= 2 else 0.0
  316|         recs.append(EvidenceRecord(
  317|             question=f"regime: {label}",
  318|             surface="clean_labels",
  319|             n=n,
  320|             effect_name="y_tp1_spread_across_cells",
  321|             effect_size=spread,
  322|             confidence=contrast_confidence(n, spread),
  323|             candidate_finding=(
  324|                 f"{label} cells={len(cells)}, y_tp1 spread={spread:.4f}. "
  325|                 "Existing columns only — no new clustering."
  326|             ),
  327|             extra={"cells": cells},
  328|         ))
  329|     return recs

### research.evidence.queries:opportunity_quality  (src/research/evidence/queries.py:333-395)
  333| def opportunity_quality(cols: dict[str, list]) -> list[EvidenceRecord]:
  334|     y = _as_float_y(_y_tp1(cols))
  335|     mfe = _col(cols, "y_mfe_r", "path_mfe_r")
  336|     reached_1 = _col(cols, "y_reached_1r_horizon", "y_survives_be")
  337|     mae = _col(cols, "y_mae_r_heat", "path_mae_r_heat")
  338|     net = _col(cols, "y_R_net")
  339|     n = len(y)
  340|     if mfe is None or reached_1 is None:
  341|         return [EvidenceRecord(
  342|             question="opportunity quality",
  343|             surface="clean_labels",
  344|             n=n,
  345|             effect_name="missing_path_labels",
  346|             effect_size=None,
  347|             confidence="INSUFFICIENT",
  348|             candidate_finding="MFE / reached-1R columns absent — cannot separate quality from outcome.",
  349|         )]
  350|     mfe_f = _as_float_y(mfe)
  351|     r1 = _as_float_y(reached_1)
  352|     mae_f = _as_float_y(mae) if mae is not None else [None] * n
  353|     net_f = _as_float_y(net) if net is not None else [None] * n
  354| 
  355|     loss_large_mfe = sum(
  356|         1 for i in range(n)
  357|         if y[i] == 0.0 and mfe_f[i] is not None and mfe_f[i] >= 1.0
  358|     )
  359|     high_mfe_low_tp = sum(
  360|         1 for i in range(n)
  361|         if (r1[i] == 1.0 or (mfe_f[i] is not None and mfe_f[i] >= 1.0)) and y[i] == 0.0
  362|     )
  363|     wins = sum(1 for i in range(n) if y[i] == 1.0)
  364|     wins_deep_mae = sum(
  365|         1 for i in range(n)
  366|         if y[i] == 1.0 and mae_f[i] is not None and mae_f[i] >= 0.8
  367|     )
  368|     high_tp_low_r = sum(
  369|         1 for i in range(n)
  370|         if y[i] == 1.0 and net_f[i] is not None and net_f[i] <= 0.0
  371|     )
  372|     slices = {
  373|         "losses_with_mfe_ge_1R": loss_large_mfe,
  374|         "high_mfe_low_tp": high_mfe_low_tp,
  375|         "wins": wins,
  376|         "wins_with_mae_ge_0_8R": wins_deep_mae,
  377|         "tp1_wins_with_nonpositive_net": high_tp_low_r,
  378|     }
  379|     return [
  380|         EvidenceRecord(
  381|             question="opportunity quality vs trade outcome",
  382|             surface="clean_labels",
  383|             n=n,
  384|             effect_name="high_mfe_low_tp_rate",
  385|             effect_size=(high_mfe_low_tp / n) if n else None,
  386|             confidence=descriptive_confidence(n),
  387|             candidate_finding=(
  388|                 f"Quality ≠ outcome: {high_mfe_low_tp}/{n} reached ≥1R yet missed unit TP; "
  389|                 f"{loss_large_mfe}/{n} labelled losses still printed MFE≥1R; "
  390|                 f"{wins_deep_mae}/{wins or 1} wins drew MAE≥0.8R; "
  391|                 f"{high_tp_low_r} TP1 wins have y_R_net≤0 (12bps diagnostic)."
  392|             ),
  393|             extra=slices,
  394|         )
  395|     ]

### research.evidence.queries:exit_research  (src/research/evidence/queries.py:399-476)
  399| def exit_research(cols: dict[str, list]) -> list[EvidenceRecord]:
  400|     y = _as_float_y(_y_tp1(cols))
  401|     r05 = _col(cols, "y_reached_0_5r")
  402|     r1 = _col(cols, "y_reached_1r_horizon", "y_survives_be")
  403|     r2 = _col(cols, "y_reached_2r_horizon", "y_tp2")
  404|     t_mfe = _col(cols, "y_time_to_mfe")
  405|     hold = _col(cols, "y_holding_bars")
  406|     n = len(y)
  407|     recs: list[EvidenceRecord] = []
  408| 
  409|     def _rate(col: list | None) -> tuple[float | None, int]:
  410|         if col is None:
  411|             return None, 0
  412|         vals = [float(v) for v in _as_float_y(col) if v is not None]
  413|         return (_mean(vals), len(vals))
  414| 
  415|     for label, col in (("0.5R", r05), ("1R", r1), ("2R_or_tp2", r2), ("unit_tp1", y)):
  416|         rate, k = _rate(col if label != "unit_tp1" else y)
  417|         recs.append(EvidenceRecord(
  418|             question=f"path hit rate at {label}",
  419|             surface="clean_labels",
  420|             n=k,
  421|             effect_name="hit_rate",
  422|             effect_size=rate,
  423|             confidence=descriptive_confidence(k),
  424|             candidate_finding=(
  425|                 f"Observed path hit {label}={rate:.4f} n={k}. "
  426|                 "COUNTERFACTUAL on stored paths — not a t=0 policy, not an edge."
  427|             ),
  428|             extra={"lookahead": True, "rerun_detection": False},
  429|         ))
  430|     if r1 is not None:
  431|         r1f = _as_float_y(r1)
  432|         conv = [
  433|             float(y[i]) for i in range(n)
  434|             if r1f[i] == 1.0 and y[i] is not None
  435|         ]
  436|         recs.append(EvidenceRecord(
  437|             question="conversion of 1R excursion into unit TP (2R geometry)",
  438|             surface="clean_labels",
  439|             n=len(conv),
  440|             effect_name="tp1_given_reached_1r",
  441|             effect_size=_mean(conv),
  442|             confidence=descriptive_confidence(len(conv)),
  443|             candidate_finding=(
  444|                 f"Among paths that reached 1R, unit-TP conversion={_mean(conv)}. "
  445|                 "Measures stored 2R target vs 1R excursion; does not retune a stop."
  446|             ),
  447|             extra={"lookahead": True},
  448|         ))
  449|     if t_mfe is not None and hold is not None:
  450|         tm = [p[1] for p in _finite_at(t_mfe)]
  451|         hd = [p[1] for p in _finite_at(hold)]
  452|         recs.append(EvidenceRecord(
  453|             question="timing: bars to MFE vs holding",
  454|             surface="clean_labels",
  455|             n=min(len(tm), len(hd)),
  456|             effect_name="median_time_to_mfe_bars",
  457|             effect_size=_pct(tm, 50),
  458|             confidence=descriptive_confidence(len(tm)),
  459|             candidate_finding=(
  460|                 f"median time-to-MFE={_pct(tm, 50)} bars; median hold={_pct(hd, 50)} bars."
  461|             ),
  462|             extra={"median_hold": _pct(hd, 50), "p90_mfe": _pct(tm, 90)},
  463|         ))
  464|     recs.append(EvidenceRecord(
  465|         question="exit research scope",
  466|         surface="clean_labels",
  467|         n=n,
  468|         effect_name="no_redetection",
  469|         effect_size=0.0,
  470|         confidence="CERTAIN",
  471|         candidate_finding=(
  472|             "Exit numbers are read off stored MFE/MAE/hit labels. Detection was not rerun. "
  473|             "A path-conditioned hit rate is not a tradeable stop/TP rule (EpisodeQuery warning)."
  474|         ),
  475|     ))
  476|     return recs
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
- research.evidence.queries:_y_tp1  src/research/evidence/queries.py:71  `def _y_tp1(cols: dict[str, list]) -> list:`
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
TRIVIAL (omitted, <= 4 lines): _mean, descriptive_confidence

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_rate, mean, research.evidence.records.EvidenceRecord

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


============================== PACKET B-0209 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0209 (tier B) - root research.evidence.queries:join_ledger
- Intended behaviour (spec):
  [research.evidence.catalog] (authority: src/research/evidence/catalog.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Grain catalog for the XAUUSD parquet evidence layer.
  - JSONL remains the system of record (`utils.parquet_store`). Parquet is a derived projection. This module names what each projection *is*, what grain it sits on, and which joins are legal. It does not load data and does not train anything.
  - SCOPE — one program's 4 fixed exemplars, not a general join registry. ----------------------------------------------------------------------- `SURFACES` pins each id to ONE canonical jsonl path (this evidence program's specific 94k-bar opportunities/clean_labels ledger + one specific `run_20260822_162108_XAUUSD` spine run). That model does not fit `crt_construction` / `bar_structure` (`src/runtime/crt_construction_trace.py` / `bar_structure_snapshot.py`): they are per-RUN trace sidecars with many instances on disk and no canonical exemplar — pinning one path here would misrepresent it as "the"
  [research.evidence.queries] (authority: src/research/evidence/queries.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Named evidence queries over column maps.
  - Input is a dict[str, list] of equal length (already flattened `features.*` keys). Output is EvidenceRecord list. No model. No re-detection. No new market formula.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): join_ledger -> identity_tuple
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.evidence.queries:join_ledger  (src/research/evidence/queries.py:117-134)
  117| def join_ledger(opp_rows: Sequence[dict], lab_rows: Sequence[dict]) -> list[dict]:
  118|     """Legal 1:1 join of opportunities geometry onto clean_labels identity."""
  119|     assert_join("opportunities", "clean_labels")
  120|     from research.evidence.catalog import identity_tuple
  121| 
  122|     labs = {identity_tuple(flatten_row(r), "clean_labels"): flatten_row(r) for r in lab_rows}
  123|     joined: list[dict] = []
  124|     for raw in opp_rows:
  125|         o = flatten_row(raw)
  126|         lab = labs.get(identity_tuple(o, "opportunities"))
  127|         if lab is None:
  128|             continue
  129|         merged = dict(o)
  130|         merged.update(lab)
  131|         # geometry aliases
  132|         merged.setdefault("direction", merged.get("side"))
  133|         joined.append(merged)
  134|     return joined

### research.evidence.catalog:identity_tuple  (src/research/evidence/catalog.py:150-162)
  150| def identity_tuple(row: dict, surface_id: str) -> tuple:
  151|     surf = SURFACES[surface_id]
  152|     if surface_id == "opportunities":
  153|         side = str(row.get("direction") or row.get("side") or "").lower()
  154|         ts = str(row.get("timestamp") or row.get("decision_ts") or "")
  155|         inst = str(row.get("instrument") or "")
  156|         return (ts, inst, side)
  157|     if surface_id == "clean_labels":
  158|         side = str(row.get("side") or row.get("direction") or "").lower()
  159|         ts = str(row.get("decision_ts") or row.get("timestamp") or "")
  160|         inst = str(row.get("instrument") or "")
  161|         return (ts, inst, side)
  162|     return tuple(str(row.get(k) or "") for k in surf.identity_keys)
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.catalog:assert_join  src/research/evidence/catalog.py:134  `def assert_join(*surface_ids: str) -> None:`  - Refuse a 1:1 join that would invent a shared lifecycle the files do not have.
- research.evidence.queries:flatten_row  src/research/evidence/queries.py:91  `def flatten_row(row: dict) -> dict:`  - Lift nested `features` / `diagnostics` so queries see `features.atr` keys.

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


============================== PACKET B-0210 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0210 (tier B) - root research.evidence.__main__:main
- Intended behaviour (spec):
  [research.evidence.atlases] (authority: src/research/evidence/atlases.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Three atlases over the bar×direction outcome surface.
  - 1. Opportunity leakage — path excursion that did not become unit TP. 2. State value — E[MFE], E[MAE], E[time], E[TP1], E[TP2] per already-emitted state. 3. Asymmetry — Long MFE − Short MFE at the same timestamp.
  - Not a training set. Path-conditioned counts are not t=0 policies. CRT engine states are a different grain and are not attached here.
  [research.evidence.queries] (authority: src/research/evidence/queries.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Named evidence queries over column maps.
  - Input is a dict[str, list] of equal length (already flattened `features.*` keys). Output is EvidenceRecord list. No model. No re-detection. No new market formula.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): candidate_lifecycle -> ontology_validation [i] -> evidence_graph [i] -> leakage_atlas [i] -> state_value_surface [i] -> _n -> _side_series -> _flag_level
- Called from: research.evidence.atlases:_pair_sides, research.evidence.atlases:asymmetry_atlas, research.evidence.queries:run_named

CODE (only these functions are under review; STUBS are context only)
### research.evidence.queries:candidate_lifecycle  (src/research/evidence/queries.py:480-563)
  480| def candidate_lifecycle(tel_cols: dict[str, list], ev_cols: dict[str, list] | None = None) -> list[EvidenceRecord]:
  481|     recs: list[EvidenceRecord] = []
  482|     n = len(next(iter(tel_cols.values()), []))
  483|     kind = tel_cols.get("kind") or []
  484|     death = tel_cols.get("death_reason") or []
  485|     rej = tel_cols.get("rejection_reason") or []
  486|     ended = tel_cols.get("ended_by") or []
  487|     reject = tel_cols.get("reject_reason") or []
  488|     accepted = tel_cols.get("accepted") or []
  489| 
  490|     def _count_record(question: str, values: list, name: str) -> EvidenceRecord:
  491|         c = Counter(v for v in values if v not in (None, "", False))
  492|         top = c.most_common(12)
  493|         return EvidenceRecord(
  494|             question=question,
  495|             surface="telemetry",
  496|             n=sum(c.values()),
  497|             effect_name=name,
  498|             effect_size=float(top[0][1]) if top else 0.0,
  499|             confidence=descriptive_confidence(n),
  500|             candidate_finding=f"{name}: " + ", ".join(f"{k}={v}" for k, v in top[:8]),
  501|             extra={"counts": dict(top)},
  502|         )
  503| 
  504|     recs.append(_count_record("telemetry kind", kind, "kind_mode_count"))
  505|     recs.append(_count_record("candidate death", death, "death_mode_count"))
  506|     recs.append(_count_record("rejection_reason", rej, "rejection_mode_count"))
  507|     recs.append(_count_record("ended_by", ended, "ended_mode_count"))
  508|     recs.append(_count_record("reject_reason", reject, "reject_reason_mode_count"))
  509|     acc_true = sum(1 for v in accepted if v is True)
  510|     recs.append(EvidenceRecord(
  511|         question="approval pathway",
  512|         surface="telemetry",
  513|         n=n,
  514|         effect_name="accepted_true",
  515|         effect_size=float(acc_true),
  516|         confidence=descriptive_confidence(n),
  517|         candidate_finding=f"telemetry accepted=True on {acc_true}/{n} rows (sparse kinds).",
  518|         extra={"accepted_true": acc_true},
  519|     ))
  520|     if ev_cols:
  521|         events = ev_cols.get("event") or []
  522|         frm = ev_cols.get("state_from") or []
  523|         to = ev_cols.get("state_to") or []
  524|         recs.append(EvidenceRecord(
  525|             question="crt event kinds",
  526|             surface="events",
  527|             n=len(events),
  528|             effect_name="event_mode_count",
  529|             effect_size=float(Counter(events).most_common(1)[0][1]) if events else 0.0,
  530|             confidence=descriptive_confidence(len(events)),
  531|             candidate_finding="events: " + ", ".join(
  532|                 f"{k}={v}" for k, v in Counter(events).most_common(10)
  533|             ),
  534|             extra={"counts": dict(Counter(events).most_common(12))},
  535|         ))
  536|         trans = Counter(
  537|             (str(a), str(b)) for a, b in zip(frm, to) if a or b
  538|         )
  539|         recs.append(EvidenceRecord(
  540|             question="state transition bottlenecks",
  541|             surface="events",
  542|             n=sum(trans.values()),
  543|             effect_name="top_transition",
  544|             effect_size=float(trans.most_common(1)[0][1]) if trans else 0.0,
  545|             confidence=descriptive_confidence(sum(trans.values())),
  546|             candidate_finding="transitions: " + ", ".join(
  547|                 f"{a}->{b}={c}" for (a, b), c in trans.most_common(10)
  548|             ),
  549|             extra={"counts": {f"{a}->{b}": c for (a, b), c in trans.most_common(15)}},
  550|         ))
  551|     recs.append(EvidenceRecord(
  552|         question="lifecycle grain",
  553|         surface="telemetry",
  554|         n=n,
  555|         effect_name="not_joined_to_94k",
  556|         effect_size=0.0,
  557|         confidence="CERTAIN",
  558|         candidate_finding=(
  559|             "Candidate lifecycle is the later CRT spine run. It is not the 94k "
  560|             "bar×direction ledger. TRADE_OPENED on this journal is a process count."
  561|         ),
  562|     ))
  563|     return recs

### research.evidence.queries:ontology_validation  (src/research/evidence/queries.py:578-633)
  578| def ontology_validation(cols: dict[str, list]) -> list[EvidenceRecord]:
  579|     y = _as_float_y(_y_tp1(cols))
  580|     n = len(y)
  581|     recs: list[EvidenceRecord] = []
  582|     # split first/second half by row order (proxy for calendar) for stability
  583|     mid = n // 2
  584|     for col in _ONTOLOGY_FLAGS:
  585|         if col not in cols:
  586|             continue
  587|         name = col.split(".", 1)[-1]
  588|         pairs = [(i, x) for i, x in _finite_at(cols[col]) if y[i] is not None]
  589|         if len(pairs) < 30:
  590|             continue
  591|         # present = value > 0 for spike-like flags
  592|         present = [float(y[i]) for i, x in pairs if x > 0]
  593|         absent = [float(y[i]) for i, x in pairs if x <= 0]
  594|         delta = (_mean(present) or 0.0) - (_mean(absent) or 0.0)
  595|         occ = len(present) / len(pairs) if pairs else 0.0
  596|         first = [float(y[i]) for i, x in pairs if i < mid and x > 0]
  597|         second = [float(y[i]) for i, x in pairs if i >= mid and x > 0]
  598|         recs.append(EvidenceRecord(
  599|             question=f"ontology coincidence: {name}",
  600|             surface="clean_labels",
  601|             n=len(pairs),
  602|             effect_name="y_tp1_present_minus_absent",
  603|             effect_size=delta,
  604|             confidence=contrast_confidence(len(pairs), abs(delta)),
  605|             candidate_finding=(
  606|                 f"{name} occurs {occ:.3f}; Δy_tp1 present-absent={delta:+.4f} "
  607|                 f"(present n={len(present)} { _mean(present)}; "
  608|                 f"absent n={len(absent)} {_mean(absent)}). "
  609|                 f"half-split present y_tp1 { _mean(first)} vs {_mean(second)}."
  610|             ),
  611|             extra={
  612|                 "occurrence": occ,
  613|                 "n_present": len(present),
  614|                 "n_absent": len(absent),
  615|                 "y_present": _mean(present),
  616|                 "y_absent": _mean(absent),
  617|                 "y_present_first_half": _mean(first),
  618|                 "y_present_second_half": _mean(second),
  619|             },
  620|         ))
  621|     recs.append(EvidenceRecord(
  622|         question="ontology validation scope",
  623|         surface="clean_labels",
  624|         n=n,
  625|         effect_name="coincidence_not_certification",
  626|         effect_size=0.0,
  627|         confidence="CERTAIN",
  628|         candidate_finding=(
  629|             "These are occurrence + y_tp1 shifts for already-emitted flags. "
  630|             "They do not graduate a SEM node and do not reverse F-086."
  631|         ),
  632|     ))
  633|     return recs

### research.evidence.queries:evidence_graph  (src/research/evidence/queries.py:637-694)
  637| def evidence_graph(
  638|     lab_cols: dict[str, list],
  639|     ev_cols: dict[str, list] | None = None,
  640|     tel_cols: dict[str, list] | None = None,
  641| ) -> list[EvidenceRecord]:
  642|     edges: list[dict] = []
  643|     y = _as_float_y(_y_tp1(lab_cols))
  644|     n = len(y)
  645|     if "features.session" in lab_cols:
  646|         buckets: dict[str, list[float]] = defaultdict(list)
  647|         for i, s in enumerate(lab_cols["features.session"]):
  648|             if y[i] is None:
  649|                 continue
  650|             buckets[str(s)].append(float(y[i]))
  651|         for s, vs in buckets.items():
  652|             edges.append({
  653|                 "src_type": "state", "src": f"session={s}",
  654|                 "dst_type": "outcome", "dst": "y_tp1",
  655|                 "n": len(vs), "rate": _mean(vs),
  656|             })
  657|     # top feature associations already computed by caller; keep a structural edge
  658|     edges.append({
  659|         "src_type": "surface", "src": "clean_labels",
  660|         "dst_type": "surface", "dst": "opportunities",
  661|         "n": n, "rate": None, "join": "legal_bar_x_direction",
  662|     })
  663|     if ev_cols:
  664|         trans = Counter(
  665|             (str(a), str(b))
  666|             for a, b in zip(ev_cols.get("state_from") or [], ev_cols.get("state_to") or [])
  667|             if a or b
  668|         )
  669|         for (a, b), c in trans.most_common(8):
  670|             edges.append({
  671|                 "src_type": "state", "src": a, "dst_type": "state", "dst": b,
  672|                 "n": c, "rate": None, "grain": "crt_spine_run",
  673|             })
  674|     if tel_cols:
  675|         death = Counter(v for v in (tel_cols.get("death_reason") or []) if v)
  676|         for k, c in death.most_common(6):
  677|             edges.append({
  678|                 "src_type": "decision", "src": "candidate",
  679|                 "dst_type": "decision", "dst": f"death={k}",
  680|                 "n": c, "rate": None, "grain": "crt_spine_run",
  681|             })
  682|     return [EvidenceRecord(
  683|         question="evidence graph",
  684|         surface="catalog",
  685|         n=len(edges),
  686|         effect_name="edge_count",
  687|         effect_size=float(len(edges)),
  688|         confidence=descriptive_confidence(n),
  689|         candidate_finding=(
  690|             f"{len(edges)} evidence-backed edges. Feature→outcome on the 94k grain; "
  691|             "state→state and candidate→death on the spine-run grain. Not one graph."
  692|         ),
  693|         extra={"edges": edges},
  694|     )]

### research.evidence.atlases:leakage_atlas  (src/research/evidence/atlases.py:122-215)
  122| def leakage_atlas(cols: dict[str, list]) -> list[EvidenceRecord]:
  123|     y = _as_float_y(_y_tp1(cols))
  124|     r05 = _as_float_y(_col(cols, "y_reached_0_5r") or [])
  125|     r1 = _as_float_y(_col(cols, "y_reached_1r_horizon", "y_survives_be") or [])
  126|     r2 = _as_float_y(_col(cols, "y_reached_2r_horizon", "y_tp2") or [])
  127|     mfe = _as_float_y(_col(cols, "y_mfe_r", "path_mfe_r") or [])
  128|     mae = _as_float_y(_col(cols, "y_mae_r_heat", "path_mae_r_heat") or [])
  129|     n = len(y)
  130|     if n == 0 or not r05 or not r1:
  131|         return [EvidenceRecord(
  132|             question="opportunity leakage atlas",
  133|             surface="clean_labels",
  134|             n=n,
  135|             effect_name="missing_path_labels",
  136|             effect_size=None,
  137|             confidence="INSUFFICIENT",
  138|             candidate_finding="Need y_tp1 plus reached-0.5/1R labels.",
  139|         )]
  140| 
  141|     def hit(series: list, i: int) -> bool:
  142|         return i < len(series) and series[i] == 1.0
  143| 
  144|     def num(series: list, i: int) -> float | None:
  145|         if i >= len(series):
  146|             return None
  147|         return series[i]
  148| 
  149|     modes = {
  150|         "reached_0_5_missed_tp": 0,
  151|         "reached_1_missed_tp": 0,
  152|         "reached_2_missed_tp": 0,
  153|         "high_mfe_high_mae": 0,
  154|         "low_mae_failed_tp": 0,
  155|     }
  156|     ladder = {
  157|         "tp_captured": 0,
  158|         "leak_reached_2_missed_tp": 0,
  159|         "leak_reached_1_not_2": 0,
  160|         "leak_reached_0_5_not_1": 0,
  161|         "missed_tp_no_half_r": 0,
  162|     }
  163|     for i in range(n):
  164|         missed = y[i] == 0.0
  165|         captured = y[i] == 1.0
  166|         if hit(r05, i) and missed:
  167|             modes["reached_0_5_missed_tp"] += 1
  168|         if hit(r1, i) and missed:
  169|             modes["reached_1_missed_tp"] += 1
  170|         if hit(r2, i) and missed:
  171|             modes["reached_2_missed_tp"] += 1
  172|         mv, av = num(mfe, i), num(mae, i)
  173|         if mv is not None and av is not None and mv >= _MFE_HIGH and av >= _MAE_HIGH:
  174|             modes["high_mfe_high_mae"] += 1
  175|         if missed and av is not None and av < _MAE_LOW:
  176|             modes["low_mae_failed_tp"] += 1
  177|         if captured:
  178|             ladder["tp_captured"] += 1
  179|         elif hit(r2, i):
  180|             ladder["leak_reached_2_missed_tp"] += 1
  181|         elif hit(r1, i):
  182|             ladder["leak_reached_1_not_2"] += 1
  183|         elif hit(r05, i):
  184|             ladder["leak_reached_0_5_not_1"] += 1
  185|         else:
  186|             ladder["missed_tp_no_half_r"] += 1
  187| 
  188|     recs = [
  189|         EvidenceRecord(
  190|             question=f"leakage mode: {name}",
  191|             surface="clean_labels",
  192|             n=n,
  193|             effect_name="mode_rate",
  194|             effect_size=(count / n) if n else None,
  195|             confidence=descriptive_confidence(n),
  196|             candidate_finding=f"{name}: {count}/{n} ({count / n:.4f}). Path-conditioned, not a t=0 policy.",
  197|             extra={"count": count, "lookahead": True},
  198|         )
  199|         for name, count in modes.items()
  200|     ]
  201|     recs.append(EvidenceRecord(
  202|         question="opportunity leakage atlas (exclusive missed-TP ladder)",
  203|         surface="clean_labels",
  204|         n=n,
  205|         effect_name="leak_reached_1_not_2_rate",
  206|         effect_size=(ladder["leak_reached_1_not_2"] / n) if n else None,
  207|         confidence=descriptive_confidence(n),
  208|         candidate_finding=(
  209|             "Exclusive partition of the ledger: "
  210|             + ", ".join(f"{k}={v}" for k, v in ladder.items())
  211|             + ". Nested modes overlap; the ladder does not."
  212|         ),
  213|         extra={"modes": modes, "ladder": ladder, "lookahead": True},
  214|     ))
  215|     return recs

### research.evidence.atlases:state_value_surface  (src/research/evidence/atlases.py:219-304)
  219| def state_value_surface(cols: dict[str, list]) -> list[EvidenceRecord]:
  220|     n = _n(cols)
  221|     recs: list[EvidenceRecord] = []
  222|     all_cells: list[dict[str, Any]] = []
  223|     for col, label in _STATE_COLS:
  224|         if col not in cols and not (label == "side" and _side_series(cols)):
  225|             continue
  226|         series = cols[col] if col in cols else _side_series(cols)
  227|         buckets: dict[str, list[int]] = defaultdict(list)
  228|         for i, raw in enumerate(series):
  229|             buckets[_flag_level(label, raw)].append(i)
  230|         cells = []
  231|         nets = []
  232|         for level, idx in sorted(buckets.items(), key=lambda kv: -len(kv[1])):
  233|             if len(idx) < 30:
  234|                 continue
  235|             bundle = _value_bundle(cols, idx)
  236|             bundle["state"] = f"{label}={level}"
  237|             cells.append(bundle)
  238|             all_cells.append(bundle)
  239|             if bundle["path_net"] is not None:
  240|                 nets.append(bundle["path_net"])
  241|         mfes = [c["e_mfe"] for c in cells if c["e_mfe"] is not None]
  242|         times = [c["e_time_to_mfe"] for c in cells if c["e_time_to_mfe"] is not None]
  243|         mfe_spread = (max(mfes) - min(mfes)) if len(mfes) >= 2 else 0.0
  244|         time_spread = (max(times) - min(times)) if len(times) >= 2 else 0.0
  245|         net_spread = (max(nets) - min(nets)) if len(nets) >= 2 else 0.0
  246|         recs.append(EvidenceRecord(
  247|             question=f"state value: {label}",
  248|             surface="clean_labels",
  249|             n=n,
  250|             effect_name="e_mfe_spread",
  251|             effect_size=mfe_spread,
  252|             confidence=contrast_confidence(n, abs(mfe_spread), floor=0.2),
  253|             candidate_finding=(
  254|                 f"{label}: {len(cells)} cells, E[MFE] spread={mfe_spread:.4f}, "
  255|                 f"E[time] spread={time_spread:.4f}, path_net spread={net_spread:.4f}. "
  256|                 "E[MFE]/E[MAE]/E[time]/E[TP1]/E[TP2] — not win rate."
  257|             ),
  258|             extra={
  259|                 "cells": cells,
  260|                 "e_mfe_spread": mfe_spread,
  261|                 "e_time_spread": time_spread,
  262|                 "path_net_spread": net_spread,
  263|             },
  264|         ))
  265|     by_mfe = sorted(
  266|         [c for c in all_cells if c.get("state", "").split("=")[0] != "side"],
  267|         key=lambda c: (c.get("e_mfe") is None, -(c.get("e_mfe") or 0.0)),
  268|     )
  269|     recs.insert(0, EvidenceRecord(
  270|         question="state value surface",
  271|         surface="clean_labels",
  272|         n=n,
  273|         effect_name="cells_ranked_by_e_mfe",
  274|         effect_size=by_mfe[0]["e_mfe"] if by_mfe else None,
  275|         confidence=descriptive_confidence(n),
  276|         candidate_finding=(
  277|             "State value is E[MFE], E[MAE], E[time], E[TP1], E[TP2]. "
  278|             "path_net=E[MFE]−E[MAE] is ~0 for any state shared by both sides "
  279|             "(long MFE ≈ short MAE on this grain). CRT engine states are not on this grain. "
  280|             + (
  281|                 f"Largest E[MFE] cell {by_mfe[0]['state']} e_mfe={by_mfe[0]['e_mfe']:.4f} "
  282|                 f"e_time={by_mfe[0]['e_time_to_mfe']:.3f} e_tp1={by_mfe[0]['e_tp1']:.4f}."
  283|                 if by_mfe else "No powered cells."
  284|             )
  285|         ),
  286|         extra={
  287|             "top_by_e_mfe": by_mfe[:12],
  288|             "side_path_net": [c for c in all_cells if c.get("state", "").startswith("side=")],
  289|             "grain_identity": "pooled both-sides => E[MFE]≈E[MAE] for direction-blind states",
  290|         },
  291|     ))
  292|     recs.append(EvidenceRecord(
  293|         question="state value scope",
  294|         surface="clean_labels",
  295|         n=n,
  296|         effect_name="not_win_rate",
  297|         effect_size=0.0,
  298|         confidence="CERTAIN",
  299|         candidate_finding=(
  300|             "e_tp1/e_tp2 are expected hit indicators on stored labels, reported as "
  301|             "value components, not as a strategy win rate. No G001."
  302|         ),
  303|     ))
  304|     return recs

### research.evidence.atlases:_flag_level  (src/research/evidence/atlases.py:67-77)
   67| def _flag_level(label: str, raw: Any) -> str:
   68|     """Collapse 0/1 ontology flags; leave session/hour/vol/trend_bias as emitted."""
   69|     if label not in _BINARY_FLAGS:
   70|         return str(raw)
   71|     try:
   72|         x = float(raw)
   73|     except (TypeError, ValueError):
   74|         return str(raw)
   75|     if x > 0:
   76|         return "present"
   77|     return "absent"
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.records:descriptive_confidence  src/research/evidence/records.py:47  `def descriptive_confidence(n: int) -> str:`  - Counts of what the file contains. Not an economic claim.
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
- research.evidence.queries:_y_tp1  src/research/evidence/queries.py:71  `def _y_tp1(cols: dict[str, list]) -> list:`
- research.evidence.queries:_finite_at  src/research/evidence/queries.py:32  `def _finite_at(vals: Sequence[Any]) -> list[tuple[int, float]]:`
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`
- research.evidence.records:contrast_confidence  src/research/evidence/records.py:54  `def contrast_confidence(n: int, abs_delta: float, floor: float = 0.02) -> str:`  - Rate/mean contrast. Never CERTAIN — that band is reserved for file counts.
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
- research.evidence.atlases:_value_bundle  src/research/evidence/atlases.py:80  `def _value_bundle(cols: dict[str, list], idx: list[int]) -> dict[str, Any]:`
TRIVIAL (omitted, <= 4 lines): _n, _side_series

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.evidence.records.EvidenceRecord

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


============================== PACKET B-0211 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0211 (tier B) - root research.evidence.records:EvidenceRecord.__post_init__
- Intended behaviour (spec):
  [research.evidence.records] (authority: src/research/evidence/records.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Evidence records — measurements, not predictions.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EvidenceRecord.__post_init__ -> EvidenceRecord.to_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.evidence.records:EvidenceRecord.__post_init__  (src/research/evidence/records.py:32-41)
   32|     def __post_init__(self) -> None:
   33|         if self.confidence not in CONFIDENCE_LEVELS:
   34|             raise ValueError(f"confidence must be one of {CONFIDENCE_LEVELS}")
   35|         if self.authority != AUTHORITY:
   36|             raise ValueError("evidence records cannot grant production authority")
   37|         merged = list(DEFAULT_CAVEATS)
   38|         for c in self.caveats:
   39|             if c not in merged:
   40|                 merged.append(c)
   41|         self.caveats = merged
TRIVIAL (omitted, <= 4 lines): EvidenceRecord.to_dict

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


============================== PACKET B-0212 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0212 (tier B) - root research.evidence.rnet_overlay:main
- Intended behaviour (spec):
  [research.evidence.rnet_overlay] (authority: src/research/evidence/rnet_overlay.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-RNET-OVERLAY-XAUUSD-M15-V1 — y_R_net size overlay on independent entry.
  - Object frozen in docs/research/rnet_size_overlay_object.md. Do not retune PRIMARY after seeing y. Not SEM-028. Not a side picker. k is PRIMARY and frozen.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> measure -> unit_rows -> overlay -> verdict -> fingerprint
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-093: Sealed y_R_net size overlay (SEM-029) keeps a tiny lift on holdout and does not rescue the losing independent-entry book

CODE (only these functions are under review; STUBS are context only)
### research.evidence.rnet_overlay:main  (src/research/evidence/rnet_overlay.py:194-206)
  194| def main() -> int:
  195|     import argparse
  196|     p = argparse.ArgumentParser(description="MC-RNET-OVERLAY-XAUUSD-M15-V1 single-pass holdout")
  197|     p.add_argument("--out", default=str(OUT_DEFAULT))
  198|     args = p.parse_args()
  199|     report = run(Path(args.out))
  200|     print(
  201|         f"verdict={report['verdict']} "
  202|         f"train_delta={report['train']['delta']} "
  203|         f"holdout_delta={report['holdout']['delta']} "
  204|         f"holdout_e_y={report['holdout']['e_y']}"
  205|     )
  206|     return 0

### research.evidence.rnet_overlay:run  (src/research/evidence/rnet_overlay.py:170-191)
  170| def run(out_dir: Path | None = None) -> dict[str, Any]:
  171|     out_dir = out_dir or OUT_DEFAULT
  172|     corpus = contract_corpus()   # CH-corpus-ssot: the SSOT corpus
  173|     cols = _load_cols(SURFACES["clean_labels"], None)
  174|     report = measure(cols)
  175|     rows = unit_rows(cols)
  176|     out_dir.mkdir(parents=True, exist_ok=True)
  177|     fp = fingerprint(rows, corpus)
  178|     (out_dir / "population_fingerprint.json").write_text(
  179|         json.dumps(fp, indent=2), encoding="utf-8"
  180|     )
  181|     (out_dir / "split_manifest.json").write_text(
  182|         json.dumps(report["split"], indent=2), encoding="utf-8"
  183|     )
  184|     (out_dir / "metrics.json").write_text(
  185|         json.dumps(report, indent=2, default=str), encoding="utf-8"
  186|     )
  187|     # mt00/mt01/run_manifest: measured, not asserted. See research/evidence/provenance.py for why
  188|     # the previous hardcoded {"status": "UNRUN"} write was a silent gap rather than an honest one.
  189|     report["provenance"] = finalize_run(CONTRACT_ID, out_dir)
  190|     report["fingerprint_sha256"] = fp["sha256"]
  191|     return report

### research.evidence.rnet_overlay:measure  (src/research/evidence/rnet_overlay.py:130-167)
  130| def measure(cols: dict[str, list]) -> dict[str, Any]:
  131|     rows = unit_rows(cols)
  132|     train, hold, split = split_rows(rows)
  133|     split = dict(split)
  134|     split["k_is_primary"] = True
  135|     split["sem028_primary_not_retuned"] = True
  136|     split.pop("overlay_k_not_primary", None)
  137|     tr = overlay(train)
  138|     ho = overlay(hold)
  139|     return {
  140|         "contract_id": CONTRACT_ID,
  141|         "sem_id": SEM_ID,
  142|         "authority": "RESEARCH_ONLY",
  143|         "economic_claims_allowed": False,
  144|         "p_goal_04_opened": False,
  145|         "side_picker": False,
  146|         "k_primary": K,
  147|         "cost_bps_baked": 12.0,
  148|         "sem015_retuned": False,
  149|         "train": tr,
  150|         "holdout": ho,
  151|         "sign_match": _sign(tr.get("delta")) == _sign(ho.get("delta")),
  152|         "verdict": verdict(tr, ho),
  153|         "n_units": len(rows),
  154|         "split": split,
  155|         "not": [
  156|             "side picker",
  157|             "SEM-028 y_mfe_r PRIMARY",
  158|             "SEM-027 ΔMFE PRIMARY",
  159|             "E>0 gate",
  160|             "G001",
  161|             "P-GOAL-04",
  162|             "SEM-015 cost swap",
  163|             "F-086 stride holdout",
  164|             "k sweep",
  165|             "live size overlay",
  166|         ],
  167|     }

### research.evidence.rnet_overlay:unit_rows  (src/research/evidence/rnet_overlay.py:33-58)
   33| def unit_rows(cols: dict[str, list]) -> list[dict[str, Any]]:
   34|     """One record per (timestamp, side) with finite y_R_net. PRIMARY drops tb=0."""
   35|     ts = _col(cols, "decision_ts", "timestamp") or []
   36|     side = [str(s or "").lower() for s in (_col(cols, "side", "direction") or [])]
   37|     y = _as_float_y(_col(cols, "y_R_net") or [])
   38|     tb_raw = _col(cols, "features.trend_bias") or []
   39|     inst = _col(cols, "instrument") or []
   40|     rows: list[dict[str, Any]] = []
   41|     for i, t in enumerate(ts):
   42|         if i >= len(y) or y[i] is None:
   43|             continue
   44|         s = side[i] if i < len(side) else ""
   45|         tb = _tb_sign(tb_raw[i] if i < len(tb_raw) else None)
   46|         if tb is None:
   47|             continue
   48|         rows.append({
   49|             "decision_ts": str(t),
   50|             "ts": _parse_ts(t),
   51|             "instrument": str(inst[i] if i < len(inst) else "XAUUSD"),
   52|             "side": s,
   53|             "trend_bias": tb,
   54|             "agree": _agree(s, tb),
   55|             "y_R_net": float(y[i]),
   56|         })
   57|     rows.sort(key=lambda r: (r["ts"], r["side"]))
   58|     return rows

### research.evidence.rnet_overlay:overlay  (src/research/evidence/rnet_overlay.py:61-98)
   61| def overlay(rows: list[dict], k: float = K) -> dict[str, Any]:
   62|     """Mean-preserving size overlay. PRIMARY. k frozen."""
   63|     agree_xs: list[float] = []
   64|     disag_xs: list[float] = []
   65|     n_zero = 0
   66|     for r in rows:
   67|         if r.get("agree") is None:
   68|             n_zero += 1
   69|             continue
   70|         (agree_xs if r["agree"] else disag_xs).append(float(r["y_R_net"]))
   71|     ys = agree_xs + disag_xs
   72|     if not ys:
   73|         return {"k": k, "n": 0, "e_y": None, "e_w_y": None, "delta": None}
   74|     e_y = _mean(ys)
   75|     e_wy = (
   76|         sum((1.0 + k) * x for x in agree_xs)
   77|         + sum((1.0 - k) * x for x in disag_xs)
   78|     ) / len(ys)
   79|     ea, ed = _mean(agree_xs), _mean(disag_xs)
   80|     return {
   81|         "k": k,
   82|         "n": len(ys),
   83|         "e_y": e_y,
   84|         "e_w_y": e_wy,
   85|         "delta": None if e_y is None else e_wy - e_y,
   86|         "n_trend_zero_or_unknown": n_zero,
   87|         "agree": {
   88|             "n": len(agree_xs),
   89|             "mean": ea,
   90|             "p_gt_0": (sum(1 for x in agree_xs if x > 0) / len(agree_xs)) if agree_xs else None,
   91|         },
   92|         "disagree": {
   93|             "n": len(disag_xs),
   94|             "mean": ed,
   95|             "p_gt_0": (sum(1 for x in disag_xs if x > 0) / len(disag_xs)) if disag_xs else None,
   96|         },
   97|         "contrast": None if ea is None or ed is None else ea - ed,
   98|     }

### research.evidence.rnet_overlay:verdict  (src/research/evidence/rnet_overlay.py:101-108)
  101| def verdict(train_o: dict, hold_o: dict) -> str:
  102|     if hold_o.get("agree", {}).get("n", 0) < 30 or hold_o.get("disagree", {}).get("n", 0) < 30:
  103|         return "INSUFFICIENT"
  104|     if _sign(train_o.get("delta")) is None or _sign(hold_o.get("delta")) is None:
  105|         return "INSUFFICIENT"
  106|     if _sign(train_o["delta"]) == _sign(hold_o["delta"]):
  107|         return "DIAGNOSTIC_PASS"
  108|     return "DIAGNOSTIC_FAIL"

### research.evidence.rnet_overlay:fingerprint  (src/research/evidence/rnet_overlay.py:111-127)
  111| def fingerprint(rows: list[dict], corpus) -> dict[str, Any]:
  112|     h = hashlib.sha256(corpus_fingerprint_prefix(corpus) + f"{CONTRACT_ID}|".encode())
  113|     for r in rows:
  114|         h.update(
  115|             f"{r['instrument']}|{r['decision_ts']}|{r['side']}|{r['y_R_net']:.10f}".encode()
  116|         )
  117|     return {
  118|         "contract_id": CONTRACT_ID,
  119|         "n": len(rows),
  120|         "sha256": h.hexdigest(),
  121|         "dataset_id": corpus.dataset_id,
  122|         "corpus_sha256": corpus.sha256,
  123|         "population_hash_inputs": [
  124|             "dataset_id", "corpus_sha256", "contract_id",
  125|             "instrument", "decision_ts", "side", "y_R_net",
  126|         ],
  127|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.asymmetry_contract:contract_corpus  src/research/evidence/asymmetry_contract.py:28  `def contract_corpus() -> AdmittedCorpus:`  - The contract's corpus, from the SSOT (CH-corpus-ssot 2026-10-08). Replaces the former
- research.evidence.driver:_load_cols  src/research/evidence/driver.py:78  `def _load_cols(surf: Surface, max_rows: int | None) -> dict[str, list]:`
- research.evidence.run_close_out:finalize_run  src/research/evidence/run_close_out.py:77  `def finalize_run(contract_id: str, out_dir: Path, *,`  - Write mt00 (measured), mt01 (honestly unrun), and a run manifest. Returns a summary.
- research.evidence.magnitude_prior:split_rows  src/research/evidence/magnitude_prior.py:89  `def split_rows(rows: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:`
- research.evidence.magnitude_prior:_sign  src/research/evidence/magnitude_prior.py:168  `def _sign(x: float | None) -> int | None:`
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
- research.evidence.magnitude_prior:_tb_sign  src/research/evidence/magnitude_prior.py:34  `def _tb_sign(raw: Any) -> int | None:`
- research.evidence.asymmetry_contract:_parse_ts  src/research/evidence/asymmetry_contract.py:44  `def _parse_ts(raw: Any) -> datetime:`
- research.evidence.magnitude_prior:_agree  src/research/evidence/magnitude_prior.py:46  `def _agree(side: str, tb: int) -> bool | None:`
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`
- research.evidence.asymmetry_contract:corpus_fingerprint_prefix  src/research/evidence/asymmetry_contract.py:35  `def corpus_fingerprint_prefix(corpus: AdmittedCorpus) -> bytes:`  - The corpus identity every population fingerprint hashes FIRST, so the declared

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


============================== PACKET B-0213 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0213 (tier B) - root research.evidence.visual_crt_prior:main
- Intended behaviour (spec):
  [research.evidence.visual_crt_prior] (authority: src/research/evidence/visual_crt_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-VCRTPRIOR-XAUUSD-M15-V1 — sparse Visual CRT entries x FM-054 trend prior.
  - Object frozen in docs/research/visual_crt_prior_object.md. Do not retune PRIMARY after seeing y. Sparse independent SIGNAL = SEM-012 Arm A and Arm B entries (visual_crt.driver.run_arm). Prior = SEM-028 agree rule. Not F-081 walk R. Not SEM-030 mother-range.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _gate -> _arm_cells -> verdict -> fingerprint [i]
- Called from: research.evidence.visual_crt_prior:measure, research.evidence.visual_crt_prior:run
KNOWN (already recorded - do NOT re-report these):
- F-096: Sparse Visual CRT entries plus trend prior (SEM-032) does not transfer F-092’s magnitude prior; Arm A time-to-MFE keeps sign; Arm B is under

CODE (only these functions are under review; STUBS are context only)
### research.evidence.visual_crt_prior:_gate  (src/research/evidence/visual_crt_prior.py:171-180)
  171| def _gate(train: list[dict], hold: list[dict], y_key: str) -> dict[str, Any]:
  172|     tr = _arm_cells(train, y_key)
  173|     ho = _arm_cells(hold, y_key)
  174|     return {
  175|         "y": y_key,
  176|         "train": tr,
  177|         "holdout": ho,
  178|         "sign_match": _sign(tr["contrast"]) == _sign(ho["contrast"]),
  179|         "verdict": verdict(tr, ho),
  180|     }

### research.evidence.visual_crt_prior:_arm_cells  (src/research/evidence/visual_crt_prior.py:127-158)
  127| def _arm_cells(rows: list[dict], y_key: str) -> dict[str, Any]:
  128|     agree_xs: list[float] = []
  129|     disag_xs: list[float] = []
  130|     n_zero = 0
  131|     n_null_y = 0
  132|     for r in rows:
  133|         y = r.get(y_key)
  134|         if y is None:
  135|             n_null_y += 1
  136|             continue
  137|         if r.get("agree") is None:
  138|             n_zero += 1
  139|             continue
  140|         (agree_xs if r["agree"] else disag_xs).append(float(y))
  141|     ea, ed = _mean(agree_xs), _mean(disag_xs)
  142|     return {
  143|         "agree": {
  144|             "n": len(agree_xs),
  145|             "mean": ea,
  146|             "p_gt_0": (sum(1 for x in agree_xs if x > 0) / len(agree_xs)) if agree_xs else None,
  147|             "e_given_gt_0": _mean([x for x in agree_xs if x > 0]),
  148|         },
  149|         "disagree": {
  150|             "n": len(disag_xs),
  151|             "mean": ed,
  152|             "p_gt_0": (sum(1 for x in disag_xs if x > 0) / len(disag_xs)) if disag_xs else None,
  153|             "e_given_gt_0": _mean([x for x in disag_xs if x > 0]),
  154|         },
  155|         "contrast": None if ea is None or ed is None else ea - ed,
  156|         "n_trend_zero_or_unknown": n_zero,
  157|         "n_null_y": n_null_y,
  158|     }

### research.evidence.visual_crt_prior:verdict  (src/research/evidence/visual_crt_prior.py:161-168)
  161| def verdict(train_c: dict, hold_c: dict) -> str:
  162|     if hold_c["agree"]["n"] < 30 or hold_c["disagree"]["n"] < 30:
  163|         return "INSUFFICIENT"
  164|     if _sign(train_c["contrast"]) is None or _sign(hold_c["contrast"]) is None:
  165|         return "INSUFFICIENT"
  166|     if _sign(train_c["contrast"]) == _sign(hold_c["contrast"]):
  167|         return "DIAGNOSTIC_PASS"
  168|     return "DIAGNOSTIC_FAIL"

### research.evidence.visual_crt_prior:fingerprint  (src/research/evidence/visual_crt_prior.py:183-202)
  183| def fingerprint(rows: list[dict], corpus) -> dict[str, Any]:
  184|     h = hashlib.sha256(corpus_fingerprint_prefix(corpus) + f"{CONTRACT_ID}|".encode())
  185|     for r in rows:
  186|         c = r["y_mfe_r"]
  187|         v = (
  188|             f"{r['instrument']}|{r['decision_ts']}|{r['side']}|{r['visual_arm']}|"
  189|             + (f"{float(c):.10f}" if c is not None else "None")
  190|         )
  191|         h.update(v.encode())
  192|     return {
  193|         "contract_id": CONTRACT_ID,
  194|         "n": len(rows),
  195|         "sha256": h.hexdigest(),
  196|         "dataset_id": corpus.dataset_id,
  197|         "corpus_sha256": corpus.sha256,
  198|         "population_hash_inputs": [
  199|             "dataset_id", "corpus_sha256", "contract_id",
  200|             "instrument", "entry_ts", "side", "visual_arm", "y_mfe_r",
  201|         ],
  202|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.magnitude_prior:_sign  src/research/evidence/magnitude_prior.py:168  `def _sign(x: float | None) -> int | None:`
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`
- research.evidence.asymmetry_contract:corpus_fingerprint_prefix  src/research/evidence/asymmetry_contract.py:35  `def corpus_fingerprint_prefix(corpus: AdmittedCorpus) -> bytes:`  - The corpus identity every population fingerprint hashes FIRST, so the declared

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


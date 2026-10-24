EPIC-86 TIER D batch 49 (wave D1): 3 flows, ~1420 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0480 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0480 (tier D) - root scripts.research.l003h_trail_exit_transition_replay:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _rate -> _median [i] -> _pct [i] -> falsification_lean [i] -> loio_trail_activated_in_joint_sl_tp [i] -> write_bnb_events_csv [i] -> render_md [i]
- Called from: scripts.research.l003h_trail_exit_transition_replay:main, scripts.research.l003h_trail_exit_transition_replay:summarize_by_joint

CODE (only these functions are under review; STUBS are context only)
### scripts.research.l003h_trail_exit_transition_replay:_pct  (scripts/research/l003h_trail_exit_transition_replay.py:299-307)
  299| def _pct(xs, p):
  300|     xs = sorted(x for x in xs if x is not None)
  301|     if not xs:
  302|         return None
  303|     if len(xs) == 1:
  304|         return float(xs[0])
  305|     # nearest-rank
  306|     k = max(0, min(len(xs) - 1, int(round((p / 100.0) * (len(xs) - 1)))))
  307|     return float(xs[k])

### scripts.research.l003h_trail_exit_transition_replay:falsification_lean  (scripts/research/l003h_trail_exit_transition_replay.py:517-632)
  517| def falsification_lean(agg_by_joint: dict) -> dict:
  518|     j = agg_by_joint.get("JOINT_STATE_SL_TP", {})
  519|     both_sl = agg_by_joint.get("BOTH_SL", {})
  520|     both_tp = agg_by_joint.get("BOTH_TP", {})
  521|     ta_j = j.get("trail_activated_rate")
  522|     ta_sl = both_sl.get("trail_activated_rate")
  523|     ta_tp = both_tp.get("trail_activated_rate")
  524|     te_j = j.get("trail_exit_rate")
  525|     te_sl = both_sl.get("trail_exit_rate")
  526|     te_tp = both_tp.get("trail_exit_rate")
  527|     seb_j = j.get("scanner_exit_before_oracle_tp_rate")
  528|     seb_otp = (j.get("scanner_exit_before_oracle_tp_among_oracle_tp") or {}).get("rate")
  529|     seb_tp_otp = (both_tp.get("scanner_exit_before_oracle_tp_among_oracle_tp") or {}).get("rate")
  530| 
  531|     enrichment_vs_both_sl = (ta_j - ta_sl) if (ta_j is not None and ta_sl is not None) else None
  532|     enrichment_vs_both_tp = (ta_j - ta_tp) if (ta_j is not None and ta_tp is not None) else None
  533| 
  534|     weakens_trail_involvement = (
  535|         enrichment_vs_both_sl is not None and abs(enrichment_vs_both_sl) < 0.05
  536|     )
  537|     weakens_stopped_earlier = seb_otp is not None and seb_otp < 0.90
  538|     supports_trail_activated_vs_both_tp = (
  539|         enrichment_vs_both_tp is not None and enrichment_vs_both_tp > 0.10
  540|     )
  541|     differentiates_vs_both_tp_via_seb = (
  542|         seb_otp is not None
  543|         and seb_tp_otp is not None
  544|         and (seb_otp - (seb_tp_otp or 0.0)) > 0.50
  545|     )
  546|     differentiates_vs_both_tp_via_trail_exit = (
  547|         te_j is not None and te_tp is not None and (te_j - te_tp) > 0.50
  548|     )
  549| 
  550|     leans = []
  551|     if weakens_trail_involvement:
  552|         leans.append(
  553|             "WEAKENS_TRAIL_INVOLVEMENT: JOINT_STATE_SL_TP trail_activated_rate approx BOTH_SL (no enrichment)"
  554|         )
  555|     else:
  556|         leans.append(
  557|             "SUPPORTS_TRAIL_INVOLVEMENT_VS_BOTH_SL: material trail_activated enrichment vs BOTH_SL"
  558|         )
  559|     if weakens_stopped_earlier:
  560|         leans.append(
  561|             "WEAKENS_STOPPED_EARLIER: scanner_exit_before_oracle_tp not near-certain in JOINT_STATE_SL_TP"
  562|         )
  563|     else:
  564|         leans.append(
  565|             "SUPPORTS_STOPPED_EARLIER_OPERATIONALIZATION: scanner_exit_before_oracle_tp near-certain in JOINT_STATE_SL_TP (still not trail-causality proof)"
  566|         )
  567|     if supports_trail_activated_vs_both_tp:
  568|         leans.append(
  569|             "SUPPORTS_TRAIL_INVOLVEMENT_CANDIDATE_VS_BOTH_TP: large trail_activated enrichment vs BOTH_TP"
  570|         )
  571|     else:
  572|         leans.append(
  573|             "NO_TRAIL_ACTIVATED_ENRICHMENT_VS_BOTH_TP: trail_activated alone does not separate JOINT from BOTH_TP"
  574|         )
  575|     if differentiates_vs_both_tp_via_seb:
  576|         leans.append(
  577|             "DIFFERENTIATES_VS_BOTH_TP_VIA_EXIT_TIMING: scanner_exit_before_oracle_tp gap vs BOTH_TP"
  578|         )
  579|     if differentiates_vs_both_tp_via_trail_exit:
  580|         leans.append(
  581|             "DIFFERENTIATES_VS_BOTH_TP_VIA_TRAIL_EXIT: trail_exit_rate gap vs BOTH_TP"
  582|         )
  583| 
  584|     if (
  585|         (not weakens_trail_involvement)
  586|         and (not weakens_stopped_earlier)
  587|         and (differentiates_vs_both_tp_via_seb or differentiates_vs_both_tp_via_trail_exit)
  588|     ):
  589|         overall = "LEAN_SUPPORTS_TRAIL_EARLY_EXIT_PATTERN_IN_JOINT_STATE_SL_TP"
  590|     elif weakens_trail_involvement and weakens_stopped_earlier:
  591|         overall = "LEAN_FALSIFIES_SIMPLE_TRAIL_EARLY_STOP_STORY"
  592|     elif weakens_trail_involvement and (not weakens_stopped_earlier):
  593|         overall = "LEAN_EARLY_EXIT_WITHOUT_TRAIL_ENRICHMENT_VS_BOTH_SL"
  594|     elif (not weakens_trail_involvement) and weakens_stopped_earlier:
  595|         overall = "LEAN_TRAIL_ENRICHED_BUT_EXIT_TIMING_NOT_NEAR_CERTAIN"
  596|     else:
  597|         overall = "MIXED"
  598| 
  599|     return {
  600|         "trail_activated_rate_JOINT_STATE_SL_TP": ta_j,
  601|         "trail_activated_rate_BOTH_SL": ta_sl,
  602|         "trail_activated_rate_BOTH_TP": ta_tp,
  603|         "trail_exit_rate_JOINT_STATE_SL_TP": te_j,
  604|         "trail_exit_rate_BOTH_SL": te_sl,
  605|         "trail_exit_rate_BOTH_TP": te_tp,
  606|         "enrichment_vs_BOTH_SL": enrichment_vs_both_sl,
  607|         "enrichment_vs_BOTH_TP": enrichment_vs_both_tp,
  608|         "scanner_exit_before_oracle_tp_rate_JOINT_STATE_SL_TP": seb_j,
  609|         "scanner_exit_before_oracle_tp_among_oracle_tp_JOINT_STATE_SL_TP": seb_otp,
  610|         "scanner_exit_before_oracle_tp_among_oracle_tp_BOTH_TP": seb_tp_otp,
  611|         "thresholds": {
  612|             "trail_enrichment_vs_BOTH_SL_abs_lt": 0.05,
  613|             "seb_near_certain_lt": 0.90,
  614|             "trail_enrichment_vs_BOTH_TP_gt": 0.10,
  615|             "seb_or_trail_exit_gap_vs_BOTH_TP_gt": 0.50,
  616|         },
  617|         "criterion_flags": {
  618|             "weakens_trail_involvement_vs_BOTH_SL": weakens_trail_involvement,
  619|             "weakens_stopped_earlier": weakens_stopped_earlier,
  620|             "supports_trail_activated_enrichment_vs_BOTH_TP": supports_trail_activated_vs_both_tp,
  621|             "differentiates_vs_BOTH_TP_via_scanner_exit_before_oracle_tp": differentiates_vs_both_tp_via_seb,
  622|             "differentiates_vs_BOTH_TP_via_trail_exit": differentiates_vs_both_tp_via_trail_exit,
  623|         },
  624|         "leans": leans,
  625|         "overall_lean": overall,
  626|         "caveats": [
  627|             "scanner_exit_before_oracle_tp is a measured path-timing operationalization; not proof of trail causality alone",
  628|             "detector stopped early remains INFERENCE unless exit timestamps prove scanner_exit_bar earlier than oracle_tp_bar",
  629|             "trail_activated enrichment vs BOTH_SL supports trail-involvement candidate; JOINT and BOTH_TP may both be fully activated so activation alone may not separate them - exit timing / trail_exit can",
  630|             "trail_activated enrichment is not causation of label mismatch alone",
  631|         ],
  632|     }

### scripts.research.l003h_trail_exit_transition_replay:loio_trail_activated_in_joint_sl_tp  (scripts/research/l003h_trail_exit_transition_replay.py:486-514)
  486| def loio_trail_activated_in_joint_sl_tp(per_inst_summaries):
  487|     """Leave-one-instrument-out stability of trail_activated rate within JOINT_STATE_SL_TP."""
  488|     insts = list(per_inst_summaries.keys())
  489|     # gather per-instrument (n_act, n) for JOINT_STATE_SL_TP
  490|     parts = {}
  491|     for inst, summ in per_inst_summaries.items():
  492|         js = summ.get("by_joint_state_replay", {}).get("JOINT_STATE_SL_TP", {})
  493|         parts[inst] = {
  494|             "n": js.get("n", 0) or 0,
  495|             "act": js.get("trail_activated_n", 0) or 0,
  496|             "rate": js.get("trail_activated_rate"),
  497|         }
  498|     loio = {}
  499|     for hold in insts:
  500|         n = sum(parts[i]["n"] for i in insts if i != hold)
  501|         act = sum(parts[i]["act"] for i in insts if i != hold)
  502|         loio[f"holdout_{hold}"] = {
  503|             "n_joint_sl_tp": n,
  504|             "trail_activated_n": act,
  505|             "trail_activated_rate": _rate(act, n),
  506|         }
  507|     rates = [v["trail_activated_rate"] for v in loio.values() if v["trail_activated_rate"] is not None]
  508|     return {
  509|         "per_instrument": parts,
  510|         "loio": loio,
  511|         "loio_rate_mean": (sum(rates) / len(rates)) if rates else None,
  512|         "loio_rate_std": (stats.pstdev(rates) if len(rates) > 1 else 0.0) if rates else None,
  513|         "loio_rate_range": [min(rates), max(rates)] if rates else None,
  514|     }

### scripts.research.l003h_trail_exit_transition_replay:write_bnb_events_csv  (scripts/research/l003h_trail_exit_transition_replay.py:635-644)
  635| def write_bnb_events_csv(rows, path: Path):
  636|     if not rows:
  637|         return
  638|     path.parent.mkdir(parents=True, exist_ok=True)
  639|     keys = list(rows[0].keys())
  640|     with path.open("w", encoding="utf-8", newline="") as fh:
  641|         w = csv.DictWriter(fh, fieldnames=keys)
  642|         w.writeheader()
  643|         for r in rows:
  644|             w.writerow(r)

### scripts.research.l003h_trail_exit_transition_replay:render_md  (scripts/research/l003h_trail_exit_transition_replay.py:647-792)
  647| def render_md(payload: dict) -> str:
  648|     run_id = payload["run_id"]
  649|     agg = payload["aggregate"]
  650|     lean = payload["falsification_lean"]
  651|     recon = payload["reconcile_vs_l003f"]
  652|     by = agg["by_joint_state_replay"]
  653|     j = by.get("JOINT_STATE_SL_TP", {})
  654|     both_sl = by.get("BOTH_SL", {})
  655|     both_tp = by.get("BOTH_TP", {})
  656| 
  657|     def pct(x):
  658|         return "n/a" if x is None else f"{100.0 * x:.2f}%"
  659| 
  660|     lines = []
  661|     lines.append("# L-003H — Trail / exit transition events (candle replay)")
  662|     lines.append("")
  663|     lines.append("**Status:** MEASURED (falsification-oriented observation)")
  664|     lines.append("**L-003 remains NOT frozen** — attribution remains blocked (IDENTITY + OUTCOME_SEMANTICS)")
  665|     lines.append(f"**Date (UTC):** {payload['generated_at_utc']}")
  666|     lines.append(f"**Branch pin:** `{payload['branch']}` @ `{payload['git_commit_sha']}`")
  667|     lines.append(f"**run_id:** `{run_id}`")
  668|     lines.append(f"**version / doctrine:** `{VERSION}`")
  669|     lines.append("")
  670|     lines.append(f"Machine-readable: `docs/governance/analytics_trail_exit_transitions_l003h-2026-09-07.json`.")
  671|     lines.append("")
  672|     lines.append("## Banner / discipline")
  673|     lines.append("")
  674|     lines.append("**Observation → Measurement → Evidence → Promotion.**")
  675|     lines.append("")
  676|     lines.append("- **Question:** Does `JOINT_STATE_SL_TP` show measured trail/exit transition patterns that `BOTH_SL` / `BOTH_TP` do not?")
  677|     lines.append("- **Method:** candle replay of trailing walk (scanner process, `trail_mult=0.5`) and fixed walk (`intrabar_fixed` oracle) with event hooks — **not** inferred from T_MAE alone.")
  678|     lines.append("- **NOT answered:** trail *causes* label mismatch; which Y should replace the other; promotion.")
  679|     lines.append("")
  680|     lines.append("## Terminology (L-003-TERM.v1 compliant)")
  681|     lines.append("")
  682|     lines.append("| Term | Meaning | Claim class |")
  683|     lines.append("|---|---|---|")
  684|     lines.append("| `scanner_outcome_replay` | re-simulated `opportunity_scanner._simulate` trailing walk | measured |")
  685|     lines.append("| `art_outcome` | opportunities.jsonl scanner label (artifact) | measured (identity xref) |")
  686|     lines.append("| `oracle_outcome_replay` | re-simulated `forward_walk(exit_model=intrabar_fixed)` | measured |")
  687|     lines.append("| `JOINT_STATE_SL_TP` | scanner=SL_HIT × oracle=TP_HIT | joint state_id (canonical) |")
  688|     lines.append("| `EARLY_STOP_CANDIDATE` | SAFE_ALIAS for `JOINT_STATE_SL_TP` only | research alias — NOT observation that detector stopped early |")
  689|     lines.append("| `trail_activated` | stop first ratchets from initial SL on trailing walk | measured event |")
  690|     lines.append("| `scanner_exit_before_oracle_tp` | oracle TP and `scanner_exit_bar < oracle_tp_bar` | measured path-timing operationalization of \"stopped earlier\"; **not** trail-causality proof |")
  691|     lines.append("| \"detector stopped early\" | interpretive claim | **INFERENCE** unless exit timestamps prove inequality (rate measured here) |")
  692|     lines.append("")
  693|     lines.append("## Horizon / defaults")
  694|     lines.append("")
  695|     lines.append(f"- `MAX_FORWARD={MAX_FORWARD}` for **both** trailing and fixed exit outcomes (matches anatomy governing layer / scanner `max_forward_candles=40`).")
  696|     lines.append(f"- `trail_mult={TRAIL_MULT}` (scanner default).")
  697|     lines.append("- PEAK_HORIZON=96 is **not** used here (peak timing is out of scope for exit-transition events).")
  698|     lines.append("- Standalone script: `scripts/research/l003h_trail_exit_transition_replay.py` (no `src/` edits).")
  699|     lines.append("")
  700|     lines.append("## Falsification criteria (stated upfront)")
  701|     lines.append("")
  702|     lines.append("1. If `JOINT_STATE_SL_TP` has `trail_activated` rate ≈ `BOTH_SL` (no enrichment) → weakens trail-involvement hypothesis.")
  703|     lines.append("2. If `scanner_exit_before_oracle_tp` is not near-certain in `JOINT_STATE_SL_TP` → weakens \"stopped earlier\" inference.")
  704|     lines.append("3. If `trail_activated` enrichment is large in `JOINT_STATE_SL_TP` vs `BOTH_TP` → supports trail-involvement candidate (still not causation of label mismatch alone).")
  705|     lines.append("")
  706|     lines.append("## A. Population census (replay joint states)")
  707|     lines.append("")
  708|     lines.append(f"n = **{agg['n']:,}** (BNB+BTC+ETH+SOL).")
  709|     lines.append("")
  710|     lines.append("| state_id | n | rate |")
  711|     lines.append("|---|---:|---:|")
  712|     for state, s in sorted(by.items(), key=lambda kv: -kv[1]["n"]):
  713|         lines.append(f"| `{state}` | {s['n']:,} | {pct(s['rate'])} |")
  714|     lines.append("")
  715|     lines.append("### Reconcile vs L-003F (~31.53% JOINT_STATE_SL_TP / EARLY_STOP_CANDIDATE)")
  716|     lines.append("")
  717|     lines.append(f"- Replay `JOINT_STATE_SL_TP` n/rate: **{recon['replay_joint_sl_tp_n']:,}** / {pct(recon['replay_joint_sl_tp_rate'])}")
  718|     lines.append(f"- Artifact×oracle-replay `JOINT_STATE_SL_TP` n/rate: **{recon['artifact_joint_sl_tp_n']:,}** / {pct(recon['artifact_joint_sl_tp_rate'])}")
  719|     lines.append(f"- L-003F expected ESC n/rate: **{L003F_ESC_N:,}** / {pct(L003F_ESC_RATE)}")
  720|     lines.append(f"- Artifact joint vs L-003F rate delta: {recon['artifact_vs_l003f_rate_delta']}")
  721|     lines.append(f"- Scanner label match (art_outcome == scanner_outcome_replay): {pct(recon['scanner_label_match_rate'])}")
  722|     lines.append(f"- Notes: {recon['notes']}")
  723|     lines.append("")
  724|     lines.append("## B. Trail / exit transitions by joint state")
  725|     lines.append("")
  726|     lines.append("| Metric | JOINT_STATE_SL_TP | BOTH_SL | BOTH_TP |")
  727|     lines.append("|---|---:|---:|---:|")
  728|     lines.append(f"| n | {j.get('n', 0):,} | {both_sl.get('n', 0):,} | {both_tp.get('n', 0):,} |")
  729|     lines.append(f"| trail_activated_rate | {pct(j.get('trail_activated_rate'))} | {pct(both_sl.get('trail_activated_rate'))} | {pct(both_tp.get('trail_activated_rate'))} |")
  730|     lines.append(f"| median bars_to_trail_activation | {j.get('median_bars_to_trail_activation')} | {both_sl.get('median_bars_to_trail_activation')} | {both_tp.get('median_bars_to_trail_activation')} |")
  731|     lines.append(f"| trail_exit_rate | {pct(j.get('trail_exit_rate'))} | {pct(both_sl.get('trail_exit_rate'))} | {pct(both_tp.get('trail_exit_rate'))} |")
  732|     lines.append(f"| scanner_exit_before_oracle_tp_rate | {pct(j.get('scanner_exit_before_oracle_tp_rate'))} | {pct(both_sl.get('scanner_exit_before_oracle_tp_rate'))} | {pct(both_tp.get('scanner_exit_before_oracle_tp_rate'))} |")
  733|     seb_otp = (j.get("scanner_exit_before_oracle_tp_among_oracle_tp") or {})
  734|     lines.append(f"| scanner_exit_before_oracle_tp among oracle TP | {pct(seb_otp.get('rate'))} (n_otp={seb_otp.get('n_oracle_tp')}) | — | — |")
  735|     lines.append(f"| median scanner_exit_bar | { (j.get('scanner_exit_bar') or {}).get('median') } | { (both_sl.get('scanner_exit_bar') or {}).get('median') } | { (both_tp.get('scanner_exit_bar') or {}).get('median') } |")
  736|     lines.append(f"| median oracle_exit_bar | { (j.get('oracle_exit_bar') or {}).get('median') } | { (both_sl.get('oracle_exit_bar') or {}).get('median') } | { (both_tp.get('oracle_exit_bar') or {}).get('median') } |")
  737|     lines.append("")
  738|     lines.append("### Exit-bar delta (oracle_exit_bar − scanner_exit_bar) in JOINT_STATE_SL_TP")
  739|     lines.append("")
  740|     d = j.get("exit_bar_delta_oracle_minus_scanner") or {}
  741|     lines.append(f"- median={d.get('median')}, p25={d.get('p25')}, p75={d.get('p75')}, mean={d.get('mean')}")
  742|     lines.append(f"- frac(delta>0)={pct(d.get('frac_positive'))} (positive ⇒ scanner exited earlier than oracle)")
  743|     lines.append("")
  744|     lines.append("## C. Falsification lean")
  745|     lines.append("")
  746|     lines.append(f"**Overall lean:** `{lean['overall_lean']}`")
  747|     lines.append("")
  748|     for item in lean["leans"]:
  749|         lines.append(f"- {item}")
  750|     lines.append("")
  751|     lines.append("Caveats:")
  752|     for c in lean["caveats"]:
  753|         lines.append(f"- {c}")
  754|     lines.append("")
  755|     lines.append("## D. LOIO stability (trail_activated within JOINT_STATE_SL_TP)")
  756|     lines.append("")
  757|     loio = payload["loio_stability"]
  758|     lines.append("| holdout | n_JOINT_STATE_SL_TP | trail_activated_rate |")
  759|     lines.append("|---|---:|---:|")
  760|     for k, v in loio["loio"].items():
  761|         lines.append(f"| {k} | {v['n_joint_sl_tp']:,} | {pct(v['trail_activated_rate'])} |")
  762|     lines.append("")
  763|     lines.append(f"LOIO rate mean={pct(loio.get('loio_rate_mean'))}, std={loio.get('loio_rate_std')}, range={loio.get('loio_rate_range')}.")
  764|     lines.append("")
  765|     lines.append("## E. Per-instrument snapshot")
  766|     lines.append("")
  767|     for inst, pi in payload["per_instrument"].items():
  768|         js = pi["by_joint_state_replay"].get("JOINT_STATE_SL_TP", {})
  769|         lines.append(
  770|             f"- **{inst}** n={pi['n']:,}; JOINT_STATE_SL_TP n={js.get('n', 0):,} ({pct(js.get('rate'))}); "
  771|             f"trail_activated={pct(js.get('trail_activated_rate'))}; "
  772|             f"seb_otp={pct((js.get('scanner_exit_before_oracle_tp_among_oracle_tp') or {}).get('rate'))}"
  773|         )
  774|     lines.append("")
  775|     lines.append("## Flags")
  776|     lines.append("")
  777|     for k, v in payload["flags"].items():
  778|         lines.append(f"- `{k}`: {v}")
  779|     lines.append("")
  780|     lines.append("## Reproducibility")
  781|     lines.append("")
  782|     lines.append(f"- Script: `{payload['reproducibility']['script']}`")
  783|     lines.append(f"- Commit: `{payload['git_commit_sha']}`")
  784|     lines.append(f"- Events (BNB CSV): `{payload['reproducibility'].get('bnb_events_csv')}`")
  785|     lines.append(f"- Runtime_s aggregate: {payload.get('runtime_s')}")
  786|     lines.append("")
  787|     lines.append("## Parent links")
  788|     lines.append("")
  789|     lines.append("- L-003F: `docs/governance/ANALYTICS_JOINT_OUTCOME_STATES_L003F.md`")
  790|     lines.append("- L-003G: `docs/governance/ANALYTICS_JOINT_STATE_ENTRY_PREDICTABILITY_L003G.md`")
  791|     lines.append("")
  792|     return "\n".join(lines) + "\n"
TRIVIAL (omitted, <= 4 lines): _rate, _median

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
pct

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


============================== PACKET D-0481 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0481 (tier D) - root scripts.research.l003h_trail_exit_transition_replay:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> process_instrument -> load_candles -> _norm_ts -> trailing_walk_events -> fixed_walk_events -> joint_state_id -> summarize_by_joint
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.l003h_trail_exit_transition_replay:main  (scripts/research/l003h_trail_exit_transition_replay.py:795-1018)
  795| def main():
  796|     ap = argparse.ArgumentParser(description="L-003H trail/exit transition candle replay")
  797|     ap.add_argument("--instruments", default=",".join(INSTRUMENTS))
  798|     ap.add_argument("--max-forward", type=int, default=MAX_FORWARD)
  799|     ap.add_argument("--progress-every", type=int, default=25000)
  800|     ap.add_argument("--write-bnb-events", action="store_true", default=True)
  801|     ap.add_argument("--no-write-bnb-events", action="store_true")
  802|     ap.add_argument("--run-id", default=None)
  803|     args = ap.parse_args()
  804| 
  805|     generated_at = datetime.now(timezone.utc)
  806|     run_id = args.run_id or f"l003h_trail_exit_transitions_{generated_at.strftime('%Y%m%d_%H%M%S')}"
  807|     # pin commit
  808|     import subprocess
  809| 
  810|     sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(ROOT_DIR), text=True).strip()
  811|     try:
  812|         branch = subprocess.check_output(
  813|             ["git", "branch", "--show-current"], cwd=str(ROOT_DIR), text=True
  814|         ).strip()
  815|     except Exception:
  816|         branch = "unknown"
  817| 
  818|     instruments = [x.strip() for x in args.instruments.split(",") if x.strip()]
  819|     all_rows = []
  820|     per_inst = {}
  821|     skips_all = {}
  822|     runtime = {}
  823|     t_all = time.time()
  824| 
  825|     for inst in instruments:
  826|         rows, skips, elapsed = process_instrument(
  827|             inst, max_forward=args.max_forward, progress_every=args.progress_every
  828|         )
  829|         all_rows.extend(rows)
  830|         runtime[inst] = elapsed
  831|         skips_all[inst] = skips
  832|         by = summarize_by_joint(rows)
  833|         # artifact joint census
  834|         art_c = Counter(r["joint_state_artifact"] for r in rows)
  835|         label_match = sum(1 for r in rows if r["scanner_label_match_artifact"])
  836|         per_inst[inst] = {
  837|             "n": len(rows),
  838|             "skips": skips,
  839|             "runtime_s": elapsed,
  840|             "by_joint_state_replay": by,
  841|             "joint_state_artifact_counts": dict(art_c),
  842|             "scanner_label_match_rate": _rate(label_match, len(rows)),
  843|             "JOINT_STATE_SL_TP_replay_rate": (by.get("JOINT_STATE_SL_TP") or {}).get("rate"),
  844|         }
  845| 
  846|     agg_by = summarize_by_joint(all_rows)
  847|     art_c_all = Counter(r["joint_state_artifact"] for r in all_rows)
  848|     label_match_all = sum(1 for r in all_rows if r["scanner_label_match_artifact"])
  849|     j_n = (agg_by.get("JOINT_STATE_SL_TP") or {}).get("n", 0) or 0
  850|     art_j_n = art_c_all.get("JOINT_STATE_SL_TP", 0)
  851|     n_all = len(all_rows)
  852| 
  853|     reconcile = {
  854|         "l003f_expected_n": L003F_N,
  855|         "l003f_expected_esc_n": L003F_ESC_N,
  856|         "l003f_expected_esc_rate": L003F_ESC_RATE,
  857|         "replay_n": n_all,
  858|         "replay_joint_sl_tp_n": j_n,
  859|         "replay_joint_sl_tp_rate": _rate(j_n, n_all),
  860|         "artifact_joint_sl_tp_n": art_j_n,
  861|         "artifact_joint_sl_tp_rate": _rate(art_j_n, n_all),
  862|         "artifact_vs_l003f_n_delta": art_j_n - L003F_ESC_N,
  863|         "artifact_vs_l003f_rate_delta": (_rate(art_j_n, n_all) or 0) - L003F_ESC_RATE,
  864|         "replay_vs_l003f_rate_delta": (_rate(j_n, n_all) or 0) - L003F_ESC_RATE,
  865|         "scanner_label_match_rate": _rate(label_match_all, n_all),
  866|         "notes": (
  867|             "L-003F used anatomy art_outcome × anatomy oracle outcome; "
  868|             "this pass reconciles artifact scanner labels × re-simulated oracle, "
  869|             "and separately reports fully re-simulated joint states."
  870|         ),
  871|     }
  872| 
  873|     lean = falsification_lean(agg_by)
  874|     loio = loio_trail_activated_in_joint_sl_tp(
  875|         {inst: {"by_joint_state_replay": per_inst[inst]["by_joint_state_replay"]} for inst in per_inst}
  876|     )
  877| 
  878|     out_events_dir = ROOT_DIR / "results/research/l003h_trail_exit_transitions"
  879|     out_events_dir.mkdir(parents=True, exist_ok=True)
  880|     bnb_csv = None
  881|     if not args.no_write_bnb_events:
  882|         bnb_rows = [r for r in all_rows if r["instrument"] == "BNBUSDT"]
  883|         bnb_csv = str(out_events_dir / f"{run_id}_BNBUSDT_events.csv")
  884|         write_bnb_events_csv(bnb_rows, Path(bnb_csv))
  885|         print(f"wrote BNB events {bnb_csv} n={len(bnb_rows)}")
  886| 
  887|     # compact summary JSON (not full 560k)
  888|     summary_path = out_events_dir / f"{run_id}_summary.json"
  889| 
  890|     payload = {
  891|         "finding_id": "L-003H",
  892|         "version": VERSION,
  893|         "run_id": run_id,
  894|         "generated_at_utc": generated_at.isoformat().replace("+00:00", "Z"),
  895|         "git_commit_sha": sha,
  896|         "branch": branch,
  897|         "status": "MEASURED",
  898|         "doctrine": "Observation → Measurement → Evidence → Promotion",
  899|         "questions_answered": [
  900|             "Does JOINT_STATE_SL_TP show measured trail/exit transition patterns that BOTH_SL / BOTH_TP do not?",
  901|             "What is scanner_exit_before_oracle_tp rate within JOINT_STATE_SL_TP?",
  902|         ],
  903|         "questions_NOT_answered": [
  904|             "Does trail cause label mismatch?",
  905|             "Should scanner be replaced by oracle?",
  906|             "Is EARLY_STOP_CANDIDATE a true early-stop (remains INFERENCE)",
  907|         ],
  908|         "horizon": {
  909|             "max_forward_exit_outcomes": args.max_forward,
  910|             "trail_mult": TRAIL_MULT,
  911|             "peak_horizon_not_used": 96,
  912|             "note": "Exit outcomes use MAX_FORWARD=40 to match governing anatomy/scanner layer; trail uses the same horizon.",
  913|         },
  914|         "flags": {
  915|             "promotion": False,
  916|             "l003_frozen": False,
  917|             "attribution_unblocked": False,
  918|             "economic_claims": False,
  919|             "registry_edits": False,
  920|         },
  921|         "terminology": {
  922|             "JOINT_STATE_SL_TP": "scanner_outcome==SL_HIT & oracle_outcome==TP_HIT",
  923|             "EARLY_STOP_CANDIDATE": "SAFE_ALIAS only for JOINT_STATE_SL_TP",
  924|             "scanner_exit_before_oracle_tp": "measured path-timing operationalization; not trail-causality proof",
  925|             "detector_stopped_early": "INFERENCE unless exit timestamps prove scanner_exit_bar < oracle_tp_bar",
  926|         },
  927|         "aggregate": {
  928|             "n": n_all,
  929|             "by_joint_state_replay": agg_by,
  930|             "joint_state_artifact_counts": dict(art_c_all),
  931|             "scanner_label_match_rate": _rate(label_match_all, n_all),
  932|         },
  933|         "per_instrument": per_inst,
  934|         "reconcile_vs_l003f": reconcile,
  935|         "falsification_lean": lean,
  936|         "loio_stability": loio,
  937|         "skips": skips_all,
  938|         "runtime_s": {"per_instrument": runtime, "total": time.time() - t_all},
  939|         "reproducibility": {
  940|             "script": "scripts/research/l003h_trail_exit_transition_replay.py",
  941|             "bnb_events_csv": bnb_csv,
  942|             "summary_json": str(summary_path.relative_to(ROOT_DIR)).replace("\\", "/"),
  943|             "subsample": None,
  944|         },
  945|         "parent_links": {
  946|             "L-003F": "docs/governance/ANALYTICS_JOINT_OUTCOME_STATES_L003F.md",
  947|             "L-003G": "docs/governance/ANALYTICS_JOINT_STATE_ENTRY_PREDICTABILITY_L003G.md",
  948|         },
  949|     }
  950| 
  951|     summary_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
  952| 
  953|     gov_json = ROOT_DIR / "docs/governance/analytics_trail_exit_transitions_l003h-2026-09-07.json"
  954|     gov_md = ROOT_DIR / "docs/governance/ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H.md"
  955|     gov_json.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
  956|     gov_md.write_text(render_md(payload), encoding="utf-8")
  957| 
  958|     # optional impact pointer
  959|     impact = {
  960|         "finding_id": "L-003H",
  961|         "run_id": run_id,
  962|         "version": VERSION,
  963|         "git_commit_sha": sha,
  964|         "pointers": {
  965|             "md": "docs/governance/ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H.md",
  966|             "json": "docs/governance/analytics_trail_exit_transitions_l003h-2026-09-07.json",
  967|             "script": "scripts/research/l003h_trail_exit_transition_replay.py",
  968|             "parent_L003F": "docs/governance/ANALYTICS_JOINT_OUTCOME_STATES_L003F.md",
  969|             "parent_L003G": "docs/governance/ANALYTICS_JOINT_STATE_ENTRY_PREDICTABILITY_L003G.md",
  970|         },
  971|         "headline": {
  972|             "trail_activated_rate_by_joint": {
  973|                 "JOINT_STATE_SL_TP": (agg_by.get("JOINT_STATE_SL_TP") or {}).get("trail_activated_rate"),
  974|                 "BOTH_SL": (agg_by.get("BOTH_SL") or {}).get("trail_activated_rate"),
  975|                 "BOTH_TP": (agg_by.get("BOTH_TP") or {}).get("trail_activated_rate"),
  976|             },
  977|             "scanner_exit_before_oracle_tp_among_oracle_tp_JOINT_STATE_SL_TP": (
  978|                 (agg_by.get("JOINT_STATE_SL_TP") or {}).get("scanner_exit_before_oracle_tp_among_oracle_tp") or {}
  979|             ).get("rate"),
  980|             "overall_lean": lean["overall_lean"],
  981|             "reconcile_artifact_joint_sl_tp_rate": reconcile["artifact_joint_sl_tp_rate"],
  982|         },
  983|         "flags": payload["flags"],
  984|     }
  985|     impact_path = ROOT_DIR / "docs/governance/analytics_trail_exit_transitions_l003h_impact-2026-09-07.json"
  986|     impact_path.write_text(json.dumps(impact, indent=2, default=str), encoding="utf-8")
  987| 
  988|     # append pointer notes into L-003F/G md if not already present
  989|     pointer_line = (
  990|         f"\n## Child measurement (L-003H)\n\n"
  991|         f"- Trail/exit transition candle replay: `docs/governance/ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H.md` "
  992|         f"(run_id `{run_id}`).\n"
  993|     )
  994|     for parent in [
  995|         ROOT_DIR / "docs/governance/ANALYTICS_JOINT_OUTCOME_STATES_L003F.md",
  996|         ROOT_DIR / "docs/governance/ANALYTICS_JOINT_STATE_ENTRY_PREDICTABILITY_L003G.md",
  997|     ]:
  998|         if parent.exists():
  999|             txt = parent.read_text(encoding="utf-8")
 1000|             if "ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H" not in txt:
 1001|                 parent.write_text(txt.rstrip() + "\n" + pointer_line, encoding="utf-8")
 1002|                 print(f"appended L-003H pointer to {parent.name}")
 1003| 
 1004|     print("=" * 60)
 1005|     print("run_id", run_id)
 1006|     print("n", n_all)
 1007|     print("JOINT_STATE_SL_TP trail_activated", (agg_by.get("JOINT_STATE_SL_TP") or {}).get("trail_activated_rate"))
 1008|     print("BOTH_SL trail_activated", (agg_by.get("BOTH_SL") or {}).get("trail_activated_rate"))
 1009|     print("BOTH_TP trail_activated", (agg_by.get("BOTH_TP") or {}).get("trail_activated_rate"))
 1010|     print(
 1011|         "seb_otp JOINT_STATE_SL_TP",
 1012|         ((agg_by.get("JOINT_STATE_SL_TP") or {}).get("scanner_exit_before_oracle_tp_among_oracle_tp") or {}).get("rate"),
 1013|     )
 1014|     print("lean", lean["overall_lean"])
 1015|     print("wrote", gov_md)
 1016|     print("wrote", gov_json)
 1017|     print("wrote", impact_path)
 1018|     print("total_s", time.time() - t_all)

### scripts.research.l003h_trail_exit_transition_replay:process_instrument  (scripts/research/l003h_trail_exit_transition_replay.py:314-427)
  314| def process_instrument(inst: str, max_forward: int = MAX_FORWARD, progress_every: int = 25000):
  315|     opp_rel = _OPP_DEFAULTS[inst]
  316|     candles_path = ROOT_DIR / f"data/{inst}_M15.csv"
  317|     opp_path = ROOT_DIR / opp_rel
  318|     print(f"[{inst}] loading candles {candles_path}")
  319|     c = load_candles(candles_path)
  320|     highs, lows, closes = c["high"], c["low"], c["close"]
  321|     ts_to_idx = c["ts_to_idx"]
  322|     print(f"[{inst}] candles={c['n']}  opps={opp_path}")
  323| 
  324|     rows = []
  325|     skips = Counter()
  326|     t0 = time.time()
  327|     with opp_path.open(encoding="utf-8") as fh:
  328|         for line in fh:
  329|             line = line.strip()
  330|             if not line:
  331|                 continue
  332|             opp = json.loads(line)
  333|             if opp.get("type") == "run_header":
  334|                 continue
  335|             ts = _norm_ts(opp["timestamp"])
  336|             idx = ts_to_idx.get(ts)
  337|             if idx is None:
  338|                 skips["no_candle"] += 1
  339|                 continue
  340|             direction = str(opp["direction"]).lower()
  341|             entry = float(opp["entry"])
  342|             sl = float(opp["sl"])
  343|             tp = float(opp.get("tp", entry))
  344|             risk = abs(entry - sl)
  345|             if risk <= 0:
  346|                 skips["zero_risk"] += 1
  347|                 continue
  348|             start = idx + 1
  349|             if start >= c["n"]:
  350|                 skips["no_future"] += 1
  351|                 continue
  352| 
  353|             tr = trailing_walk_events(
  354|                 direction, entry, sl, tp, highs, lows, closes, start, max_forward
  355|             )
  356|             fx = fixed_walk_events(
  357|                 direction, entry, sl, tp, highs, lows, closes, start, max_forward
  358|             )
  359|             if not tr["ok"] or not fx["ok"]:
  360|                 skips["sim_fail"] += 1
  361|                 continue
  362| 
  363|             art_outcome = opp.get("outcome", "")
  364|             s_out = tr["scanner_outcome_replay"]
  365|             o_out = fx["oracle_outcome_replay"]
  366|             js_replay = joint_state_id(s_out, o_out)
  367|             js_artifact = joint_state_id(art_outcome, o_out) if art_outcome else "OTHER_MISSING_ARTIFACT"
  368| 
  369|             oracle_tp = fx["oracle_tp_bar"]
  370|             scanner_exit = tr["scanner_exit_bar"]
  371|             oracle_exit = fx["oracle_exit_bar"]
  372|             # Measured operationalization of "stopped earlier on the path"
  373|             scanner_exit_before_oracle_tp = bool(
  374|                 o_out == "TP_HIT"
  375|                 and oracle_tp is not None
  376|                 and scanner_exit is not None
  377|                 and scanner_exit < oracle_tp
  378|             )
  379|             # also vs oracle_exit_bar (identical when TP)
  380|             scanner_exit_before_oracle_exit = bool(
  381|                 o_out == "TP_HIT"
  382|                 and oracle_exit is not None
  383|                 and scanner_exit is not None
  384|                 and scanner_exit < oracle_exit
  385|             )
  386| 
  387|             row = {
  388|                 "instrument": inst,
  389|                 "timestamp": ts,
  390|                 "direction": direction,
  391|                 "entry": entry,
  392|                 "sl": sl,
  393|                 "tp": tp,
  394|                 "art_outcome": art_outcome,
  395|                 "trail_activated": tr["trail_activated"],
  396|                 "bars_to_trail_activation": tr["bars_to_trail_activation"],
  397|                 "trail_exit": tr["trail_exit"],
  398|                 "scanner_outcome_replay": s_out,
  399|                 "scanner_exit_bar": scanner_exit,
  400|                 "scanner_fill_r": tr["scanner_fill_r"],
  401|                 "oracle_outcome_replay": o_out,
  402|                 "oracle_exit_bar": oracle_exit,
  403|                 "oracle_tp_bar": oracle_tp,
  404|                 "oracle_sl_bar": fx["oracle_sl_bar"],
  405|                 "oracle_fill_r": fx["oracle_fill_r"],
  406|                 "joint_state_replay": js_replay,
  407|                 "joint_state_artifact": js_artifact,
  408|                 "scanner_label_match_artifact": art_outcome == s_out,
  409|                 "scanner_exit_before_oracle_tp": scanner_exit_before_oracle_tp,
  410|                 "scanner_exit_before_oracle_exit": scanner_exit_before_oracle_exit,
  411|                 "trail_activated_and_joint_sl_tp": bool(
  412|                     tr["trail_activated"] and js_replay == "JOINT_STATE_SL_TP"
  413|                 ),
  414|                 "exit_bar_delta": (
  415|                     (oracle_exit - scanner_exit)
  416|                     if (oracle_exit is not None and scanner_exit is not None)
  417|                     else None
  418|                 ),
  419|             }
  420|             rows.append(row)
  421|             if progress_every and len(rows) % progress_every == 0:
  422|                 elapsed = time.time() - t0
  423|                 print(f"  [{inst}] {len(rows)} rows  ({elapsed:.1f}s)")
  424| 
  425|     elapsed = time.time() - t0
  426|     print(f"[{inst}] done n={len(rows)} skips={dict(skips)} elapsed={elapsed:.1f}s")
  427|     return rows, dict(skips), elapsed

### scripts.research.l003h_trail_exit_transition_replay:load_candles  (scripts/research/l003h_trail_exit_transition_replay.py:52-79)
   52| def load_candles(csv_path: Path):
   53|     """Plain OHLC arrays + ts->index; SimpleNamespace bars for optional debug."""
   54|     highs, lows, closes, opens, ts_list = [], [], [], [], []
   55|     ts_to_idx = {}
   56|     # CH-corpus-ssot (2026-10-08): rows from the corpus SSOT, not a separate CSV open.
   57|     from pathlib import Path as _P
   58|     sys.path.insert(0, str(_P(__file__).resolve().parents[2] / "src"))
   59|     from data_ingestion.corpus_store import load as _corpus_load
   60| 
   61|     if True:
   62|         rd = _corpus_load(csv_path, sequence_check=False).records()
   63|         for i, row in enumerate(rd):
   64|             ts = _norm_ts(row["timestamp"])
   65|             highs.append(float(row["high"]))
   66|             lows.append(float(row["low"]))
   67|             closes.append(float(row["close"]))
   68|             opens.append(float(row["open"]))
   69|             ts_list.append(ts)
   70|             ts_to_idx[ts] = i
   71|     return {
   72|         "high": highs,
   73|         "low": lows,
   74|         "close": closes,
   75|         "open": opens,
   76|         "ts": ts_list,
   77|         "ts_to_idx": ts_to_idx,
   78|         "n": len(highs),
   79|     }

### scripts.research.l003h_trail_exit_transition_replay:trailing_walk_events  (scripts/research/l003h_trail_exit_transition_replay.py:104-223)
  104| def trailing_walk_events(
  105|     direction: str,
  106|     entry: float,
  107|     sl: float,
  108|     tp: float,
  109|     highs,
  110|     lows,
  111|     closes,
  112|     start: int,
  113|     n_bars: int,
  114|     trail_mult: float = TRAIL_MULT,
  115| ) -> dict:
  116|     """Duplicate opportunity_scanner._simulate with trail-activation hooks.
  117| 
  118|     Uses list slices indexed from candle start (exclusive entry bar).
  119|     """
  120|     risk = abs(entry - sl)
  121|     if risk <= 0:
  122|         return {"ok": False, "reason": "zero_risk"}
  123|     trail_dist = trail_mult * risk
  124|     trail_stop = sl
  125|     peak = entry
  126|     trail_activated = False
  127|     bars_to_trail_activation = None
  128|     initial_sl = sl
  129|     end = min(start + n_bars, len(highs))
  130|     duration = 0
  131|     scanner_fill_r = None
  132| 
  133|     for i in range(start, end):
  134|         high = highs[i]
  135|         low = lows[i]
  136|         duration = i - start + 1
  137| 
  138|         if direction == "long":
  139|             if high > peak:
  140|                 peak = high
  141|             if peak >= entry + trail_dist:
  142|                 new_stop = peak - trail_dist
  143|                 if new_stop > trail_stop:
  144|                     trail_stop = new_stop
  145|                 if not trail_activated:
  146|                     # first ratchet / activation when peak clears trail_dist
  147|                     if trail_stop != initial_sl or peak >= entry + trail_dist:
  148|                         trail_activated = True
  149|                         bars_to_trail_activation = duration
  150|             sl_hit = low <= trail_stop
  151|             tp_hit = high >= tp
  152|         else:
  153|             if low < peak:
  154|                 peak = low
  155|             if peak <= entry - trail_dist:
  156|                 new_stop = peak + trail_dist
  157|                 if new_stop < trail_stop:
  158|                     trail_stop = new_stop
  159|                 if not trail_activated:
  160|                     if trail_stop != initial_sl or peak <= entry - trail_dist:
  161|                         trail_activated = True
  162|                         bars_to_trail_activation = duration
  163|             sl_hit = high >= trail_stop
  164|             tp_hit = low <= tp
  165| 
  166|         if sl_hit:
  167|             trail_past_tp = (
  168|                 (direction == "long" and trail_stop >= tp)
  169|                 or (direction == "short" and trail_stop <= tp)
  170|             )
  171|             if trail_past_tp:
  172|                 rr = (tp - entry) / risk if direction == "long" else (entry - tp) / risk
  173|                 return {
  174|                     "ok": True,
  175|                     "trail_activated": trail_activated,
  176|                     "bars_to_trail_activation": bars_to_trail_activation,
  177|                     "trail_exit": False,  # TP honoured despite SL touch after trail past TP
  178|                     "scanner_outcome_replay": "TP_HIT",
  179|                     "scanner_exit_bar": duration,
  180|                     "scanner_fill_r": float(round(rr, 4)),
  181|                 }
  182|             rr = (
  183|                 (trail_stop - entry) / risk
  184|                 if direction == "long"
  185|                 else (entry - trail_stop) / risk
  186|             )
  187|             return {
  188|                 "ok": True,
  189|                 "trail_activated": trail_activated,
  190|                 "bars_to_trail_activation": bars_to_trail_activation,
  191|                 "trail_exit": bool(trail_activated),
  192|                 "scanner_outcome_replay": "SL_HIT",
  193|                 "scanner_exit_bar": duration,
  194|                 "scanner_fill_r": float(round(rr, 4)),
  195|             }
  196|         if tp_hit:
  197|             rr = (tp - entry) / risk if direction == "long" else (entry - tp) / risk
  198|             return {
  199|                 "ok": True,
  200|                 "trail_activated": trail_activated,
  201|                 "bars_to_trail_activation": bars_to_trail_activation,
  202|                 "trail_exit": False,
  203|                 "scanner_outcome_replay": "TP_HIT",
  204|                 "scanner_exit_bar": duration,
  205|                 "scanner_fill_r": float(round(rr, 4)),
  206|             }
  207| 
  208|     # TIMEOUT
  209|     if duration == 0:
  210|         unrealized = 0.0
  211|     else:
  212|         last_close = closes[end - 1]
  213|         unrealized = (last_close - entry) if direction == "long" else (entry - last_close)
  214|     rr = unrealized / risk if risk > 0 else 0.0
  215|     return {
  216|         "ok": True,
  217|         "trail_activated": trail_activated,
  218|         "bars_to_trail_activation": bars_to_trail_activation,
  219|         "trail_exit": False,
  220|         "scanner_outcome_replay": "TIMEOUT",
  221|         "scanner_exit_bar": duration if duration > 0 else n_bars,
  222|         "scanner_fill_r": float(round(rr, 4)),
  223|     }

### scripts.research.l003h_trail_exit_transition_replay:fixed_walk_events  (scripts/research/l003h_trail_exit_transition_replay.py:226-289)
  226| def fixed_walk_events(
  227|     direction: str,
  228|     entry: float,
  229|     sl: float,
  230|     tp: float,
  231|     highs,
  232|     lows,
  233|     closes,
  234|     start: int,
  235|     n_bars: int,
  236| ) -> dict:
  237|     """Duplicate forward_walk exit_model=intrabar_fixed (no ratchet)."""
  238|     risk = abs(entry - sl)
  239|     if risk <= 0:
  240|         return {"ok": False, "reason": "zero_risk"}
  241|     end = min(start + n_bars, len(highs))
  242|     duration = 0
  243|     for i in range(start, end):
  244|         high = highs[i]
  245|         low = lows[i]
  246|         duration = i - start + 1
  247|         if direction == "long":
  248|             sl_hit = low <= sl
  249|             tp_hit = high >= tp
  250|         else:
  251|             sl_hit = high >= sl
  252|             tp_hit = low <= tp
  253| 
  254|         # Conservative SL-before-TP tie-break (matches forward_walk / CRTEngine)
  255|         if sl_hit:
  256|             rr = -1.0
  257|             return {
  258|                 "ok": True,
  259|                 "oracle_outcome_replay": "SL_HIT",
  260|                 "oracle_exit_bar": duration,
  261|                 "oracle_tp_bar": None,
  262|                 "oracle_sl_bar": duration,
  263|                 "oracle_fill_r": rr,
  264|             }
  265|         if tp_hit:
  266|             rr = abs(tp - entry) / risk
  267|             return {
  268|                 "ok": True,
  269|                 "oracle_outcome_replay": "TP_HIT",
  270|                 "oracle_exit_bar": duration,
  271|                 "oracle_tp_bar": duration,
  272|                 "oracle_sl_bar": None,
  273|                 "oracle_fill_r": float(round(rr, 4)),
  274|             }
  275| 
  276|     if duration == 0:
  277|         unrealized = 0.0
  278|     else:
  279|         last_close = closes[end - 1]
  280|         unrealized = (last_close - entry) if direction == "long" else (entry - last_close)
  281|     rr = unrealized / risk if risk > 0 else 0.0
  282|     return {
  283|         "ok": True,
  284|         "oracle_outcome_replay": "TIMEOUT",
  285|         "oracle_exit_bar": duration if duration > 0 else n_bars,
  286|         "oracle_tp_bar": None,
  287|         "oracle_sl_bar": None,
  288|         "oracle_fill_r": float(round(rr, 4)),
  289|     }

### scripts.research.l003h_trail_exit_transition_replay:joint_state_id  (scripts/research/l003h_trail_exit_transition_replay.py:82-101)
   82| def joint_state_id(scanner: str, oracle: str) -> str:
   83|     if scanner == "TP_HIT" and oracle == "TP_HIT":
   84|         return "BOTH_TP"
   85|     if scanner == "SL_HIT" and oracle == "SL_HIT":
   86|         return "BOTH_SL"
   87|     if scanner == "TIMEOUT" and oracle == "TIMEOUT":
   88|         return "BOTH_TIMEOUT"
   89|     if scanner == "SL_HIT" and oracle == "TP_HIT":
   90|         return "JOINT_STATE_SL_TP"
   91|     if scanner == "TP_HIT" and oracle == "SL_HIT":
   92|         return "FALSE_TP_CANDIDATE"
   93|     if scanner == "TIMEOUT" and oracle == "TP_HIT":
   94|         return "LATE_REALIZATION"
   95|     if scanner == "TIMEOUT" and oracle == "SL_HIT":
   96|         return "LATE_FAILURE"
   97|     if scanner == "TP_HIT" and oracle == "TIMEOUT":
   98|         return "SCANNER_TP_ORACLE_TIMEOUT"
   99|     if scanner == "SL_HIT" and oracle == "TIMEOUT":
  100|         return "SCANNER_SL_ORACLE_TIMEOUT"
  101|     return f"OTHER_{scanner}_{oracle}"

### scripts.research.l003h_trail_exit_transition_replay:summarize_by_joint  (scripts/research/l003h_trail_exit_transition_replay.py:430-483)
  430| def summarize_by_joint(rows):
  431|     by = defaultdict(list)
  432|     for r in rows:
  433|         by[r["joint_state_replay"]].append(r)
  434| 
  435|     out = {}
  436|     for state, grp in sorted(by.items(), key=lambda kv: -len(kv[1])):
  437|         n = len(grp)
  438|         act = sum(1 for r in grp if r["trail_activated"])
  439|         trail_exit_n = sum(1 for r in grp if r["trail_exit"])
  440|         seb = [r["scanner_exit_before_oracle_tp"] for r in grp]
  441|         # rate among rows where oracle is TP (denominator for early-stop op)
  442|         oracle_tp_rows = [r for r in grp if r["oracle_outcome_replay"] == "TP_HIT"]
  443|         seb_among_otp = sum(1 for r in oracle_tp_rows if r["scanner_exit_before_oracle_tp"])
  444|         act_bars = [r["bars_to_trail_activation"] for r in grp if r["bars_to_trail_activation"] is not None]
  445|         s_ex = [r["scanner_exit_bar"] for r in grp if r["scanner_exit_bar"] is not None]
  446|         o_ex = [r["oracle_exit_bar"] for r in grp if r["oracle_exit_bar"] is not None]
  447|         deltas = [r["exit_bar_delta"] for r in grp if r["exit_bar_delta"] is not None]
  448|         out[state] = {
  449|             "n": n,
  450|             "rate": n / len(rows) if rows else None,
  451|             "trail_activated_n": act,
  452|             "trail_activated_rate": _rate(act, n),
  453|             "trail_exit_n": trail_exit_n,
  454|             "trail_exit_rate": _rate(trail_exit_n, n),
  455|             "median_bars_to_trail_activation": _median(act_bars),
  456|             "scanner_exit_before_oracle_tp_n": sum(1 for x in seb if x),
  457|             "scanner_exit_before_oracle_tp_rate": _rate(sum(1 for x in seb if x), n),
  458|             "scanner_exit_before_oracle_tp_among_oracle_tp": {
  459|                 "n_oracle_tp": len(oracle_tp_rows),
  460|                 "n_true": seb_among_otp,
  461|                 "rate": _rate(seb_among_otp, len(oracle_tp_rows)),
  462|             },
  463|             "scanner_exit_bar": {
  464|                 "median": _median(s_ex),
  465|                 "p25": _pct(s_ex, 25),
  466|                 "p75": _pct(s_ex, 75),
  467|                 "mean": (sum(s_ex) / len(s_ex)) if s_ex else None,
  468|             },
  469|             "oracle_exit_bar": {
  470|                 "median": _median(o_ex),
  471|                 "p25": _pct(o_ex, 25),
  472|                 "p75": _pct(o_ex, 75),
  473|                 "mean": (sum(o_ex) / len(o_ex)) if o_ex else None,
  474|             },
  475|             "exit_bar_delta_oracle_minus_scanner": {
  476|                 "median": _median(deltas),
  477|                 "p25": _pct(deltas, 25),
  478|                 "p75": _pct(deltas, 75),
  479|                 "mean": (sum(deltas) / len(deltas)) if deltas else None,
  480|                 "frac_positive": _rate(sum(1 for d in deltas if d > 0), len(deltas)),
  481|             },
  482|         }
  483|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.l003h_trail_exit_transition_replay:_rate  scripts/research/l003h_trail_exit_transition_replay.py:310  `def _rate(num, den):`
- scripts.research.l003h_trail_exit_transition_replay:falsification_lean  scripts/research/l003h_trail_exit_transition_replay.py:517  `def falsification_lean(agg_by_joint: dict) -> dict:`
- scripts.research.l003h_trail_exit_transition_replay:loio_trail_activated_in_joint_sl_tp  scripts/research/l003h_trail_exit_transition_replay.py:486  `def loio_trail_activated_in_joint_sl_tp(per_inst_summaries):`  - Leave-one-instrument-out stability of trail_activated rate within JOINT_STATE_SL_TP.
- scripts.research.l003h_trail_exit_transition_replay:write_bnb_events_csv  scripts/research/l003h_trail_exit_transition_replay.py:635  `def write_bnb_events_csv(rows, path: Path):`
- scripts.research.l003h_trail_exit_transition_replay:render_md  scripts/research/l003h_trail_exit_transition_replay.py:647  `def render_md(payload: dict) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- scripts.research.l003h_trail_exit_transition_replay:_median  scripts/research/l003h_trail_exit_transition_replay.py:292  `def _median(xs):`
- scripts.research.l003h_trail_exit_transition_replay:_pct  scripts/research/l003h_trail_exit_transition_replay.py:299  `def _pct(xs, p):`
TRIVIAL (omitted, <= 4 lines): _norm_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.records[7]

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


============================== PACKET D-0482#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0482#1/2 (tier D) - root scripts.research.l003i_trail_baseline_inversion:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> compute_from_bjr -> other_bucket -> safe_div -> pct -> f4
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.l003i_trail_baseline_inversion:main  (scripts/research/l003i_trail_baseline_inversion.py:146-517)  [WINDOW 146-495 of a 372-line function: names defined above line 146 are out of view - list them under Need to see, do not guess]
  146| def main() -> None:
  147|     src = json.loads(SRC_JSON.read_text(encoding="utf-8"))
  148|     assert src["git_commit_sha"] == COMMIT
  149|     assert src["aggregate"]["n"] == 559768
  150| 
  151|     now = datetime.now(timezone.utc)
  152|     run_id = f"l003i_trail_baseline_inversion_{now.strftime('%Y%m%d_%H%M%S')}"
  153|     generated_at = now.isoformat().replace("+00:00", "Z")
  154| 
  155|     agg = compute_from_bjr(src["aggregate"]["by_joint_state_replay"], src["aggregate"]["n"])
  156|     instruments = list(src["per_instrument"].keys())
  157|     per = {
  158|         inst: compute_from_bjr(payload["by_joint_state_replay"], payload["n"])
  159|         for inst, payload in src["per_instrument"].items()
  160|     }
  161| 
  162|     loio = []
  163|     for holdout in instruments:
  164|         pooled: dict = {}
  165|         n_pool = 0
  166|         for inst in instruments:
  167|             if inst == holdout:
  168|                 continue
  169|             bjr = src["per_instrument"][inst]["by_joint_state_replay"]
  170|             n_pool += src["per_instrument"][inst]["n"]
  171|             for st, m in bjr.items():
  172|                 if st not in pooled:
  173|                     pooled[st] = {
  174|                         "n": 0,
  175|                         "trail_activated_n": 0,
  176|                         "trail_exit_n": 0,
  177|                         "scanner_exit_before_oracle_tp_n": 0,
  178|                     }
  179|                 for k in (
  180|                     "n",
  181|                     "trail_activated_n",
  182|                     "trail_exit_n",
  183|                     "scanner_exit_before_oracle_tp_n",
  184|                 ):
  185|                     pooled[st][k] += m[k]
  186|         c = compute_from_bjr(pooled, n_pool)
  187|         loio.append(
  188|             {
  189|                 "holdout": f"holdout_{holdout}",
  190|                 "n_train": n_pool,
  191|                 "P_joint_given_trail_activated_1": c["primary_inversion"][
  192|                     "P_joint_given_trail_activated_1"
  193|                 ],
  194|                 "P_joint_given_trail_exit_1": c["primary_inversion"][
  195|                     "P_joint_given_trail_exit_1"
  196|                 ],
  197|                 "P_joint_given_seb_1": c["primary_inversion"]["P_joint_given_seb_1"],
  198|                 "p_joint_base_rate": c["p_joint_base_rate"],
  199|             }
  200|         )
  201| 
  202|     def col(key):
  203|         return [x[key] for x in loio if x[key] is not None]
  204| 
  205|     loio_summary = {
  206|         "per_holdout": loio,
  207|         "P_joint_given_trail_activated_1": {
  208|             "mean": stats.mean(col("P_joint_given_trail_activated_1")),
  209|             "std": stats.pstdev(col("P_joint_given_trail_activated_1")),
  210|             "range": [
  211|                 min(col("P_joint_given_trail_activated_1")),
  212|                 max(col("P_joint_given_trail_activated_1")),
  213|             ],
  214|         },
  215|         "P_joint_given_trail_exit_1": {
  216|             "mean": stats.mean(col("P_joint_given_trail_exit_1")),
  217|             "std": stats.pstdev(col("P_joint_given_trail_exit_1")),
  218|             "range": [
  219|                 min(col("P_joint_given_trail_exit_1")),
  220|                 max(col("P_joint_given_trail_exit_1")),
  221|             ],
  222|         },
  223|     }
  224| 
  225|     pi = agg["primary_inversion"]
  226|     mixf = agg["among_trail_activated_1_joint_state_mix"]["fractions"]
  227|     baseline_story = (
  228|         "BASELINE_WEAKENS_TRAIL_AS_JOINT_MARKER: among trail_activated=1, JOINT is only "
  229|         f"{mixf['JOINT_STATE_SL_TP']:.4f} (~{100 * mixf['JOINT_STATE_SL_TP']:.1f}%) while BOTH_SL is "
  230|         f"{mixf['BOTH_SL']:.4f}; P(JOINT|trail_activated)={pi['P_joint_given_trail_activated_1']:.4f} "
  231|         f"vs base {agg['p_joint_base_rate']:.4f} (lift {pi['lift_vs_base_trail_activated_1']:.3f}). "
  232|         "Trail activation is necessary-looking for JOINT (recall-side from H) but not precise for JOINT; "
  233|         "BOTH_TP also 100% activated. trail_exit lifts slightly more than activation alone; "
  234|         "seb is near-certain for JOINT when true but is path-timing not causation."
  235|     )
  236| 
  237|     out = {
  238|         "finding_id": "L-003I",
  239|         "version": "L-003I.v1",
  240|         "run_id": run_id,
  241|         "generated_at_utc": generated_at,
  242|         "git_commit_sha": COMMIT,
  243|         "branch": "feature/trace-parquet-duckdb-query",
  244|         "status": "MEASURED",
  245|         "title": "BASELINE_DIRECTION_MEASURED",
  246|         "doctrine": "Observation → Measurement → Evidence → Promotion",
  247|         "questions_answered": [
  248|             "P(JOINT_STATE_SL_TP | trail_activated) and related Bayes-facing conditionals on the L-003H replay universe",
  249|             "Base-rate / precision side of trail markers vs P(trail|JOINT) from L-003H",
  250|             "Among trail_activated=1, joint-state mix (JOINT vs BOTH_SL vs BOTH_TP)",
  251|         ],
  252|         "questions_NOT_answered": [
  253|             "Whether trail causes JOINT / label mismatch",
  254|             "Counterfactual without-trail world",
  255|             "Promotion / economic edge claims",
  256|         ],
  257|         "path_semantics": {
  258|             "Path_plus_TrailLogic_to_scanner": "trailing walk (trail_mult=0.5) → scanner_outcome_replay",
  259|             "Path_plus_FixedLogic_to_oracle": "intrabar_fixed walk → oracle_outcome_replay",
  260|             "explicit": "No counterfactual without-trail world constructed; conditionals are associations within dual-path replay labels",
  261|         },
  262|         "flags": {
  263|             "promotion": False,
  264|             "l003_frozen": False,
  265|             "attribution_unblocked": False,
  266|             "economic_claims": False,
  267|             "registry_edits": False,
  268|             "causal_language_upgrade": False,
  269|         },
  270|         "data_reuse": {
  271|             "source_finding": "L-003H",
  272|             "source_run_id": src["run_id"],
  273|             "source_json": str(SRC_JSON).replace("\\", "/"),
  274|             "method": "Derived contingency / Bayes inversion from L-003H aggregate + per-instrument by_joint_state_replay counters; no new candle replay",
  275|             "n_universe": 559768,
  276|             "instruments": instruments,
  277|         },
  278|         "wording": {
  279|             "finding_title": "BASELINE_DIRECTION_MEASURED",
  280|             "lean_retained": "LEAN_SUPPORTS_TRAIL_EARLY_EXIT_PATTERN_IN_JOINT_STATE_SL_TP",
  281|             "lean_note": "Do NOT upgrade to causality; baseline direction shows trail markers are not precise for JOINT despite near-certain activation inside JOINT",
  282|             "baseline_direction_story": baseline_story,
  283|         },
  284|         "aggregate": agg,
  285|         "per_instrument": per,
  286|         "loio_stability": loio_summary,
  287|         "parent_links": {
  288|             "L-003H": "docs/governance/ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H.md",
  289|             "L-003F": "docs/governance/ANALYTICS_JOINT_OUTCOME_STATES_L003F.md",
  290|         },
  291|         "reproducibility": {
  292|             "script_note": "scripts/research/l003i_trail_baseline_inversion.py derives from L-003H JSON counters; l003h replay not re-executed",
  293|             "commit": COMMIT,
  294|         },
  295|     }
  296| 
  297|     jpath = Path("docs/governance/analytics_trail_baseline_inversion_l003i-2026-09-07.json")
  298|     jpath.write_text(json.dumps(out, indent=2), encoding="utf-8")
  299| 
  300|     cc = agg["confusion_style_counts"]
  301|     mix = agg["among_trail_activated_1_joint_state_mix"]
  302|     pr = agg["descriptive_precision_recall_trail_exit_as_joint_detector"]
  303| 
  304|     lines = []
  305|     a = lines.append
  306|     a("# L-003I — Trail baseline direction / base-rate inversion")
  307|     a("")
  308|     a("**Status:** MEASURED (falsification-oriented observation)")
  309|     a("**Title:** `BASELINE_DIRECTION_MEASURED`")
  310|     a("**L-003 remains NOT frozen** — attribution remains blocked (IDENTITY + OUTCOME_SEMANTICS)")
  311|     a(f"**Date (UTC):** {generated_at}")
  312|     a(f"**Branch pin:** `feature/trace-parquet-duckdb-query` @ `{COMMIT}`")
  313|     a(f"**run_id:** `{run_id}`")
  314|     a("**version / doctrine:** `L-003I.v1`")
  315|     a("")
  316|     a("Machine-readable: `docs/governance/analytics_trail_baseline_inversion_l003i-2026-09-07.json`.")
  317|     a("")
  318|     a("## Banner / discipline")
  319|     a("")
  320|     a("**Observation → Measurement → Evidence → Promotion.**")
  321|     a("")
  322|     a("- **Question:** Given L-003H measured P(trail_activated | JOINT)=1.0, what is the **inverse** base-rate direction P(JOINT | trail_activated) (and siblings)?")
  323|     a("- **Method:** Bayes-facing contingency tables derived from the same L-003H replay universe counters (n=559,768); no new candle replay; no `src/` edits.")
  324|     a("- **NOT answered:** trail *causes* JOINT / label mismatch; counterfactual without-trail world; promotion.")
  325|     a("- **Lean retained (not upgraded):** `LEAN_SUPPORTS_TRAIL_EARLY_EXIT_PATTERN_IN_JOINT_STATE_SL_TP`")
  326|     a("")
  327|     a("## Path semantics (explicit)")
  328|     a("")
  329|     a("- **Path + TrailLogic → scanner:** trailing walk (`trail_mult=0.5`) → `scanner_outcome_replay`")
  330|     a("- **Path + FixedLogic → oracle:** `intrabar_fixed` walk → `oracle_outcome_replay`")
  331|     a("- No counterfactual without-trail world is constructed. Conditionals are associations within dual-path replay labels.")
  332|     a("")
  333|     a("## Universe")
  334|     a("")
  335|     a(f"n = **559,768** (BNB+BTC+ETH+SOL), reused from L-003H run `{src['run_id']}`.")
  336|     a(f"Base rate P(JOINT_STATE_SL_TP) = **{pct(agg['p_joint_base_rate'])}** (n_joint={agg['joint_n']:,}).")
  337|     a("")
  338|     a("## A. Primary inversion (aggregate)")
  339|     a("")
  340|     a("| Conditional | Estimate | Lift vs base (~31.53%) |")
  341|     a("|---|---:|---:|")
  342|     a(f"| P(JOINT \\| trail_activated=1) | {pct(pi['P_joint_given_trail_activated_1'])} | {f4(pi['lift_vs_base_trail_activated_1'])}× |")
  343|     a(f"| P(JOINT \\| trail_activated=0) | {pct(pi['P_joint_given_trail_activated_0'])} | {f4(pi['lift_vs_base_trail_activated_0'])}× |")
  344|     a(f"| P(JOINT \\| trail_exit=1) | {pct(pi['P_joint_given_trail_exit_1'])} | {f4(pi['lift_vs_base_trail_exit_1'])}× |")
  345|     a(f"| P(JOINT \\| trail_exit=0) | {pct(pi['P_joint_given_trail_exit_0'])} | {f4(pi['lift_vs_base_trail_exit_0'])}× |")
  346|     a(f"| P(JOINT \\| seb=1) | {pct(pi['P_joint_given_seb_1'])} | {f4(pi['lift_vs_base_seb_1'])}× |")
  347|     a(f"| P(JOINT \\| seb=0) | {pct(pi['P_joint_given_seb_0'])} | {f4(pi['lift_vs_base_seb_0'])}× |")
  348|     a("")
  349|     a(f"Factor margins: n(trail_activated=1)={pi['n_trail_activated_1']:,}; n(trail_exit=1)={pi['n_trail_exit_1']:,}; n(seb=1)={pi['n_seb_1']:,}.")
  350|     a("")
  351|     a("## B. Confusion-style 2×2 counts (contingency language only)")
  352|     a("")
  353|     a("**Do NOT call trail a predictor of edge.** Cells are co-occurrence counts.")
  354|     a("")
  355|     a("### trail_activated × JOINT")
  356|     a("")
  357|     a("|  | JOINT=1 | JOINT=0 |")
  358|     a("|---|---:|---:|")
  359|     a(f"| trail_activated=1 | {cc['trail_activated_x_joint']['ta1_joint1']:,} | {cc['trail_activated_x_joint']['ta1_joint0']:,} |")
  360|     a(f"| trail_activated=0 | {cc['trail_activated_x_joint']['ta0_joint1']:,} | {cc['trail_activated_x_joint']['ta0_joint0']:,} |")
  361|     a("")
  362|     a("### trail_exit × JOINT")
  363|     a("")
  364|     a("|  | JOINT=1 | JOINT=0 |")
  365|     a("|---|---:|---:|")
  366|     a(f"| trail_exit=1 | {cc['trail_exit_x_joint']['te1_joint1']:,} | {cc['trail_exit_x_joint']['te1_joint0']:,} |")
  367|     a(f"| trail_exit=0 | {cc['trail_exit_x_joint']['te0_joint1']:,} | {cc['trail_exit_x_joint']['te0_joint0']:,} |")
  368|     a("")
  369|     a("### seb × JOINT")
  370|     a("")
  371|     a("|  | JOINT=1 | JOINT=0 |")
  372|     a("|---|---:|---:|")
  373|     a(f"| seb=1 | {cc['seb_x_joint']['seb1_joint1']:,} | {cc['seb_x_joint']['seb1_joint0']:,} |")
  374|     a(f"| seb=0 | {cc['seb_x_joint']['seb0_joint1']:,} | {cc['seb_x_joint']['seb0_joint0']:,} |")
  375|     a("")
  376|     a("## C. Among trail_activated=1 — joint-state mix (critical base-rate story)")
  377|     a("")
  378|     a(f"n(trail_activated=1) = {pi['n_trail_activated_1']:,}.")
  379|     a("")
  380|     a("| joint_state bucket | n among ta=1 | fraction |")
  381|     a("|---|---:|---:|")
  382|     a(f"| BOTH_SL | {mix['counts']['BOTH_SL']:,} | {pct(mix['fractions']['BOTH_SL'])} |")
  383|     a(f"| JOINT_STATE_SL_TP | {mix['counts']['JOINT_STATE_SL_TP']:,} | {pct(mix['fractions']['JOINT_STATE_SL_TP'])} |")
  384|     a(f"| BOTH_TP | {mix['counts']['BOTH_TP']:,} | {pct(mix['fractions']['BOTH_TP'])} |")
  385|     a(f"| OTHER | {mix['counts']['OTHER']:,} | {pct(mix['fractions']['OTHER'])} |")
  386|     a("")
  387|     a(
  388|         f"**Critical:** L-003H already showed BOTH_TP also has 100% trail_activated. "
  389|         f"Among activations, BOTH_SL is the plurality (~{pct(mix['fractions']['BOTH_SL'])}); "
  390|         f"JOINT is only ~{pct(mix['fractions']['JOINT_STATE_SL_TP'])}. Activation alone does **not** select JOINT."
  391|     )
  392|     a("")
  393|     a("## D. Precision / recall style (descriptive label-association only)")
  394|     a("")
  395|     a('Treating `trail_exit` as a descriptive "detector" of JOINT (NOT trading performance):')
  396|     a("")
  397|     a(f"- **precision** = P(JOINT | trail_exit=1) = {pct(pr['precision_P_joint_given_trail_exit'])}")
  398|     a(f"- **recall** = P(trail_exit | JOINT) = {pct(pr['recall_P_trail_exit_given_joint'])} (matches L-003H ~1.0)")
  399|     a("")
  400|     a("These are **label-association stats**, not trading performance / edge claims.")
  401|     a("")
  402|     a("## E. LOIO stability of inversion conditionals")
  403|     a("")
  404|     a("| holdout | n_train | P(JOINT|ta=1) | P(JOINT|te=1) |")
  405|     a("|---|---:|---:|---:|")
  406|     for row in loio_summary["per_holdout"]:
  407|         a(
  408|             f"| {row['holdout']} | {row['n_train']:,} | "
  409|             f"{pct(row['P_joint_given_trail_activated_1'])} | "
  410|             f"{pct(row['P_joint_given_trail_exit_1'])} |"
  411|         )
  412|     a("")
  413|     a(
  414|         f"LOIO P(JOINT|ta=1): mean={pct(loio_summary['P_joint_given_trail_activated_1']['mean'])}, "
  415|         f"std={loio_summary['P_joint_given_trail_activated_1']['std']:.6f}, "
  416|         f"range=[{pct(loio_summary['P_joint_given_trail_activated_1']['range'][0])}, "
  417|         f"{pct(loio_summary['P_joint_given_trail_activated_1']['range'][1])}]."
  418|     )
  419|     a(
  420|         f"LOIO P(JOINT|te=1): mean={pct(loio_summary['P_joint_given_trail_exit_1']['mean'])}, "
  421|         f"std={loio_summary['P_joint_given_trail_exit_1']['std']:.6f}, "
  422|         f"range=[{pct(loio_summary['P_joint_given_trail_exit_1']['range'][0])}, "
  423|         f"{pct(loio_summary['P_joint_given_trail_exit_1']['range'][1])}]."
  424|     )
  425|     a("")
  426|     a("## F. Baseline-direction reading (wording discipline)")
  427|     a("")
  428|     a(baseline_story)
  429|     a("")
  430|     a("- Keep lean: **LEAN_SUPPORTS_TRAIL_EARLY_EXIT_PATTERN_IN_JOINT_STATE_SL_TP** (from L-003H exit-timing / trail_exit differentiation vs BOTH_TP).")
  431|     a("- Do **not** upgrade to causality.")
  432|     a("- Baseline direction **weakens** any reading that treats trail_activated as approximately identifying JOINT; it **leaves intact** the H finding that within JOINT, trail/exit timing patterns differ from BOTH_TP (seb / trail_exit), and that JOINT is trail-activated at 100% while BOTH_SL is ~50%.")
  433|     a("")
  434|     a("## Per-instrument snapshot (P(JOINT|ta=1) / P(JOINT|te=1) / P(JOINT|seb=1))")
  435|     a("")
  436|     for inst, c in per.items():
  437|         pii = c["primary_inversion"]
  438|         a(
  439|             f"- **{inst}** n={c['n']:,}; "
  440|             f"P(J|ta)={pct(pii['P_joint_given_trail_activated_1'])}; "
  441|             f"P(J|te)={pct(pii['P_joint_given_trail_exit_1'])}; "
  442|             f"P(J|seb)={pct(pii['P_joint_given_seb_1'])}; "
  443|             f"base={pct(c['p_joint_base_rate'])}"
  444|         )
  445|     a("")
  446|     a("## Flags")
  447|     a("")
  448|     a("- `promotion`: False")
  449|     a("- `l003_frozen`: False")
  450|     a("- `attribution_unblocked`: False")
  451|     a("- `economic_claims`: False")
  452|     a("- `registry_edits`: False")
  453|     a("- `causal_language_upgrade`: False")
  454|     a("")
  455|     a("## Reproducibility")
  456|     a("")
  457|     a("- Derived from: `docs/governance/analytics_trail_exit_transitions_l003h-2026-09-07.json` (L-003H counters)")
  458|     a("- Derivation script: `scripts/research/l003i_trail_baseline_inversion.py`")
  459|     a("- Parent measurement script (not re-run): `scripts/research/l003h_trail_exit_transition_replay.py`")
  460|     a(f"- Commit: `{COMMIT}`")
  461|     a("")
  462|     a("## Parent links")
  463|     a("")
  464|     a("- L-003H: `docs/governance/ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H.md`")
  465|     a("- L-003F: `docs/governance/ANALYTICS_JOINT_OUTCOME_STATES_L003F.md`")
  466|     a("")
  467| 
  468|     mdpath = Path("docs/governance/ANALYTICS_TRAIL_BASELINE_INVERSION_L003I.md")
  469|     mdpath.write_text("\n".join(lines), encoding="utf-8")
  470| 
  471|     hpath = Path("docs/governance/ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H.md")
  472|     hmd = hpath.read_text(encoding="utf-8")
  473|     if "L-003I baseline direction" not in hmd:
  474|         pointer = (
  475|             "\n\n## Follow-on: L-003I baseline direction\n\n"
  476|             "User review of L-003H noted missing baseline direction (P(JOINT|trail_*) vs P(trail|JOINT)). "
  477|             "See `docs/governance/ANALYTICS_TRAIL_BASELINE_INVERSION_L003I.md` / "
  478|             "`docs/governance/analytics_trail_baseline_inversion_l003i-2026-09-07.json` "
  479|             f"(run_id `{run_id}`, title BASELINE_DIRECTION_MEASURED). "
  480|             "Lean not upgraded to causality.\n"
  481|         )
  482|         hpath.write_text(hmd.rstrip() + pointer, encoding="utf-8")
  483| 
  484|     impact = {
  485|         "finding_id": "L-003I",
  486|         "version": "L-003I.v1",
  487|         "run_id": run_id,
  488|         "generated_at_utc": generated_at,
  489|         "git_commit_sha": COMMIT,
  490|         "title": "BASELINE_DIRECTION_MEASURED",
  491|         "summary": {
  492|             "P_JOINT_given_trail_activated": pi["P_joint_given_trail_activated_1"],
  493|             "P_JOINT_given_trail_exit": pi["P_joint_given_trail_exit_1"],
  494|             "P_JOINT_given_seb": pi["P_joint_given_seb_1"],
  495|             "base_rate_JOINT": agg["p_joint_base_rate"],
TRIVIAL (omitted, <= 4 lines): other_bucket, safe_div, pct, f4

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
col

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


============================== PACKET D-0482#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0482#2/2 (tier D) - root scripts.research.l003i_trail_baseline_inversion:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> compute_from_bjr -> other_bucket -> safe_div -> pct -> f4
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.l003i_trail_baseline_inversion:main  (scripts/research/l003i_trail_baseline_inversion.py:146-517)  [WINDOW 466-517 of a 372-line function: names defined above line 466 are out of view - list them under Need to see, do not guess]
  146| def main() -> None:
  147|     src = json.loads(SRC_JSON.read_text(encoding="utf-8"))
  148|     assert src["git_commit_sha"] == COMMIT
  149|     assert src["aggregate"]["n"] == 559768
  150| 
  151|     now = datetime.now(timezone.utc)
  152|     run_id = f"l003i_trail_baseline_inversion_{now.strftime('%Y%m%d_%H%M%S')}"
  ...
  466|     a("")
  467| 
  468|     mdpath = Path("docs/governance/ANALYTICS_TRAIL_BASELINE_INVERSION_L003I.md")
  469|     mdpath.write_text("\n".join(lines), encoding="utf-8")
  470| 
  471|     hpath = Path("docs/governance/ANALYTICS_TRAIL_EXIT_TRANSITIONS_L003H.md")
  472|     hmd = hpath.read_text(encoding="utf-8")
  473|     if "L-003I baseline direction" not in hmd:
  474|         pointer = (
  475|             "\n\n## Follow-on: L-003I baseline direction\n\n"
  476|             "User review of L-003H noted missing baseline direction (P(JOINT|trail_*) vs P(trail|JOINT)). "
  477|             "See `docs/governance/ANALYTICS_TRAIL_BASELINE_INVERSION_L003I.md` / "
  478|             "`docs/governance/analytics_trail_baseline_inversion_l003i-2026-09-07.json` "
  479|             f"(run_id `{run_id}`, title BASELINE_DIRECTION_MEASURED). "
  480|             "Lean not upgraded to causality.\n"
  481|         )
  482|         hpath.write_text(hmd.rstrip() + pointer, encoding="utf-8")
  483| 
  484|     impact = {
  485|         "finding_id": "L-003I",
  486|         "version": "L-003I.v1",
  487|         "run_id": run_id,
  488|         "generated_at_utc": generated_at,
  489|         "git_commit_sha": COMMIT,
  490|         "title": "BASELINE_DIRECTION_MEASURED",
  491|         "summary": {
  492|             "P_JOINT_given_trail_activated": pi["P_joint_given_trail_activated_1"],
  493|             "P_JOINT_given_trail_exit": pi["P_joint_given_trail_exit_1"],
  494|             "P_JOINT_given_seb": pi["P_joint_given_seb_1"],
  495|             "base_rate_JOINT": agg["p_joint_base_rate"],
  496|             "among_ta1_JOINT_frac": mix["fractions"]["JOINT_STATE_SL_TP"],
  497|             "among_ta1_BOTH_SL_frac": mix["fractions"]["BOTH_SL"],
  498|             "among_ta1_BOTH_TP_frac": mix["fractions"]["BOTH_TP"],
  499|             "baseline_effect_on_trail_story": "WEAKENS_precision_of_trail_activated_as_JOINT_marker; RETAINS_L003H_lean_on_exit_timing_pattern",
  500|         },
  501|         "flags": out["flags"],
  502|         "artifacts": [
  503|             "docs/governance/ANALYTICS_TRAIL_BASELINE_INVERSION_L003I.md",
  504|             "docs/governance/analytics_trail_baseline_inversion_l003i-2026-09-07.json",
  505|         ],
  506|     }
  507|     ipath = Path("docs/governance/analytics_trail_baseline_inversion_l003i_impact-2026-09-07.json")
  508|     ipath.write_text(json.dumps(impact, indent=2), encoding="utf-8")
  509| 
  510|     # also persist script itself for reproducibility (already this file)
  511|     print("run_id", run_id)
  512|     print("P(J|ta)=", pi["P_joint_given_trail_activated_1"])
  513|     print("P(J|te)=", pi["P_joint_given_trail_exit_1"])
  514|     print("P(J|seb)=", pi["P_joint_given_seb_1"])
  515|     print("base=", agg["p_joint_base_rate"])
  516|     print("mix_ta1", mix["fractions"])
  517|     print("wrote", jpath, mdpath, ipath)
TRIVIAL (omitted, <= 4 lines): other_bucket, safe_div, pct, f4

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
col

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


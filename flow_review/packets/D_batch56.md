EPIC-86 TIER D batch 56 (wave D1): 2 flows, ~1443 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0550 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0550 (tier D) - root scripts.research.run_h_msip_002:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_composition -> _episode_stats -> _covars -> _bos -> _smd_binary_or_cat -> _sha256_bytes -> estimand_e0
- Called from: scripts.research.run_h_msip_002:_is_target, scripts.research.run_h_msip_002:estimand_e1, scripts.research.run_h_msip_002:estimand_e2

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_h_msip_002:main  (scripts/research/run_h_msip_002.py:739-1035)
  739| def main() -> int:
  740|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  741|     print("H-018: building panel (FeaturePipeline + CRT + MSV)...", flush=True)
  742|     bars, meta, _ = h017.build_panel()
  743|     print(f"Eligible={len(bars)} occupancy={meta['active_occupancy_bars']}", flush=True)
  744|     match_info = h017.match_controls(bars)
  745|     print(
  746|         f"Match {match_info['n_matched']}/{match_info['n_treatment']} "
  747|         f"unmatched={match_info['n_unmatched']}",
  748|         flush=True,
  749|     )
  750| 
  751|     # ── STEP 1: composition BEFORE outcomes ─────────────────────────────
  752|     print("STEP1: composition diagnostics (matched vs unmatched)...", flush=True)
  753|     composition = build_composition(bars, match_info)
  754|     comp_path = OUT_DIR / "H_018_COMPOSITION_DIAGNOSTICS_V1.json"
  755|     comp_bytes = json.dumps(composition, indent=2, sort_keys=True, default=str).encode("utf-8")
  756|     comp_path.write_bytes(comp_bytes + b"\n")
  757|     comp_hash = _sha256_bytes(comp_bytes)
  758|     (OUT_DIR / "H_018_COMPOSITION_SHA256.txt").write_text(comp_hash + "\n", encoding="utf-8")
  759|     print(f"Composition frozen sha256={comp_hash[:16]}...", flush=True)
  760|     print(f"Selective={composition['compositionally_selective']}", flush=True)
  761| 
  762|     # ── STEP 2: estimands only after composition hash exists ────────────
  763|     print("STEP2: E0 / E1 / E2...", flush=True)
  764|     e0 = estimand_e0(bars, match_info)
  765|     print(f"E0 delta={e0.get('delta')} reproduces={e0.get('reproduces_h017')}", flush=True)
  766|     e1 = estimand_e1(bars)
  767|     print(
  768|         f"E1 delta={e1.get('delta')} support={e1.get('support')} "
  769|         f"overlap_viol={e1.get('severe_overlap_violation')}",
  770|         flush=True,
  771|     )
  772|     e2 = estimand_e2(bars)
  773|     print(f"E2 delta={e2.get('delta')} support={e2.get('support')}", flush=True)
  774| 
  775|     verdict = classify(e0, e1, e2, composition)
  776|     print(f"VERDICT={verdict}", flush=True)
  777| 
  778|     git = _git_meta()
  779|     evidence = {
  780|         "schema_id": "H_018_EXPERIMENT_EVIDENCE_V1",
  781|         "program_alias": PROGRAM_ALIAS,
  782|         "registry_id": REGISTRY_ID,
  783|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  784|         "task_class": "EXPLORATORY_RESEARCH",
  785|         "authority": "RESEARCH_ONLY",
  786|         "order_of_operations": [
  787|             "composition_frozen",
  788|             "composition_hashed",
  789|             "E0",
  790|             "E1",
  791|             "E2",
  792|             "classify",
  793|         ],
  794|         "composition_sha256": comp_hash,
  795|         "composition_path": str(comp_path.relative_to(_ROOT)).replace("\\", "/"),
  796|         "frozen_protocol": {
  797|             "prereg_json_sha256": _sha256_file(PREREG_JSON),
  798|             "prereg_md_sha256": _sha256_file(PREREG_MD),
  799|             "fixed_target": "P-BOS=+1",
  800|             "primary_outcome": "R_h@h=8",
  801|             "alpha": ALPHA,
  802|             "e0_reproduction_tolerance": {
  803|                 "abs_tol": E0_ABS_TOL,
  804|                 "n_rel_tol": E0_N_TOL,
  805|                 "h017_delta": H017_DELTA,
  806|                 "h017_n": H017_N,
  807|             },
  808|         },
  809|         "hard_flags": {
  810|             "CRT_BEHAVIOR_CHANGE": False,
  811|             "MSIP_SHADOW_AUTHORITY_CHANGE": False,
  812|             "THRESHOLD_RESEARCH": False,
  813|             "MIGRATION_AUTHORIZED": False,
  814|             "PRODUCTION_AUTHORITY": False,
  815|             "FOLLOW_UP_EXECUTION_AUTHORIZED": False,
  816|         },
  817|         "repository": git,
  818|         "population_meta": meta,
  819|         "matching_summary": {k: v for k, v in match_info.items() if k != "matches"},
  820|         "composition_summary": {
  821|             "counts": composition["counts"],
  822|             "compositionally_selective": composition["compositionally_selective"],
  823|             "explicit_statement": composition["explicit_statement"],
  824|             "imbalance_flags": composition["imbalance_flags"],
  825|         },
  826|         "E0": e0,
  827|         "E1": e1,
  828|         "E2": {k: v for k, v in e2.items() if k != "strata_table"},
  829|         "E2_strata_path": "H_018_E2_STRATA.json",
  830|         "verdict": verdict,
  831|         "h017_scope_note": (
  832|             "A null/MATCHING_DEPENDENT result does not retroactively invalidate H-017; "
  833|             "it reclassifies H-017 estimand scope (matched subpopulation)."
  834|         ),
  835|     }
  836|     # write E2 strata separately (large)
  837|     (OUT_DIR / "H_018_E2_STRATA.json").write_text(
  838|         json.dumps(e2.get("strata_table", []), indent=2, sort_keys=True) + "\n",
  839|         encoding="utf-8",
  840|     )
  841|     ev_path = OUT_DIR / "H_018_EXPERIMENT_EVIDENCE_V1.json"
  842|     ev_path.write_text(
  843|         json.dumps(evidence, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8"
  844|     )
  845| 
  846|     # critique
  847|     critique = f"""# H-018 / H-MSIP-002 Critique
  848| 
  849| **Verdict:** `{verdict}`  
  850| **Authority:** RESEARCH_ONLY  
  851| **Stop:** OWNER_REVIEW
  852| 
  853| ## Order of operations
  854| 
  855| 1. Composition diagnostics frozen and hashed **before** E1/E2 outcomes.  
  856| 2. Composition sha256: `{comp_hash}`  
  857| 3. E0 → E1 → E2 under frozen definitions.
  858| 
  859| ## Composition (matched vs unmatched treatment)
  860| 
  861| | | Count |
  862| |--|------:|
  863| | Treatment total | {composition['counts']['treatment_total']} |
  864| | Matched | {composition['counts']['matched_treatment']} |
  865| | Unmatched | {composition['counts']['unmatched_treatment']} |
  866| | Attrition | {composition['counts']['attrition_rate']:.1%} |
  867| 
  868| **Selective?** {composition['compositionally_selective']}
  869| 
  870| {composition['explicit_statement']}
  871| 
  872| Imbalance flags: {json.dumps(composition['imbalance_flags'], indent=2)}
  873| 
  874| ## E0 — H-017 reference replication
  875| 
  876| | Field | Value |
  877| |-------|------:|
  878| | n | {e0.get('n_treatment')} |
  879| | Δ | {e0.get('delta')} |
  880| | H-017 Δ | {H017_DELTA} |
  881| | reproduces_h017 | **{e0.get('reproduces_h017')}** |
  882| | held-out Δ | {e0.get('held_out_delta')} |
  883| | held-out matches | {e0.get('held_out_direction_matches')} |
  884| | p_perm | {e0.get('p_perm')} |
  885| 
  886| ## E1 — Overlap-weighted broader treatment
  887| 
  888| | Field | Value |
  889| |-------|------:|
  890| | support | {e1.get('support')} |
  891| | retained frac | {e1.get('treatment_retained_fraction')} |
  892| | severe_overlap_violation | **{e1.get('severe_overlap_violation')}** |
  893| | ESS T/C | {e1.get('weights',{}).get('ess_treatment')} / {e1.get('weights',{}).get('ess_control')} |
  894| | max weight T | {e1.get('weights',{}).get('max_t')} |
  895| | Δ | {e1.get('delta')} |
  896| | held-out Δ | {e1.get('held_out_delta')} |
  897| | held-out matches | {e1.get('held_out_direction_matches')} |
  898| | p_perm | {e1.get('p_perm')} |
  899| 
  900| ## E2 — Time-blocked stratified
  901| 
  902| | Field | Value |
  903| |-------|------:|
  904| | support | {e2.get('support')} |
  905| | supported strata | {e2.get('n_supported_strata')} |
  906| | unsupported strata | {e2.get('unsupported_strata_count')} |
  907| | Δ (SSW) | {e2.get('delta')} |
  908| | Δ (IVW) | {e2.get('aggregation',{}).get('inverse_variance_weighted_delta')} |
  909| | fold estimates | {e2.get('fold_estimates')} |
  910| | held-out Δ | {e2.get('held_out_delta')} |
  911| | held-out matches | {e2.get('held_out_direction_matches')} |
  912| | p_perm | {e2.get('p_perm')} |
  913| 
  914| ## Classification
  915| 
  916| - **ROBUST**: direction survives E0+E1+E2, held-out each, no severe overlap  
  917| - **MATCHING_DEPENDENT**: E0 holds direction; broader estimands lose/reverse  
  918| - **INCONCLUSIVE**: support/overlap insufficient  
  919| - **PROTOCOL_FAILURE**: E0 fails reproduction or ordering/provenance break  
  920| 
  921| **This run: `{verdict}`**
  922| 
  923| ## Non-claims
  924| 
  925| Does not invalidate H-017's matched-subpopulation finding if MATCHING_DEPENDENT.  
  926| No trading, MSIP authority, CRT change, thresholds, migration, or production authority.
  927| 
  928| Generated: {evidence['generated_at_utc']}
  929| """
  930|     (OUT_DIR / "H_018_CRITIQUE.md").write_text(critique, encoding="utf-8")
  931| 
  932|     findings = f"""# H-MSIP-002 / H-018 Run Findings (maintained)
  933| 
  934| **Date:** {evidence['generated_at_utc'][:10]}  
  935| **Verdict:** `{verdict}`  
  936| **Authority:** RESEARCH_ONLY  
  937| **Execution:** COMPLETE — **OWNER REVIEW**
  938| 
  939| ## Parent (H-017)
  940| 
  941| - Owner-accepted: RESEARCH_SUPPORTIVE_MICRO_EFFECT on **matched subpopulation**
  942| - Thread: SUPPORTED_BUT_NOT_CLOSED until attrition robustness resolved
  943| 
  944| ## Composition (frozen before outcomes)
  945| 
  946| - sha256: `{comp_hash}`
  947| - Matched / unmatched: {composition['counts']['matched_treatment']} / {composition['counts']['unmatched_treatment']}
  948| - Selective: **{composition['compositionally_selective']}**
  949| - Statement: {composition['explicit_statement']}
  950| 
  951| ## Estimands (P-BOS=+1, R_8)
  952| 
  953| | Estimand | Support | Δ | Direction | Held-out match | Notes |
  954| |----------|---------|--:|-----------|:--------------:|-------|
  955| | E0 match rep | {e0.get('support')} | {e0.get('delta')} | {e0.get('direction')} | {e0.get('held_out_direction_matches')} | reproduces_h017={e0.get('reproduces_h017')} |
  956| | E1 overlap IPTW | {e1.get('support')} | {e1.get('delta')} | {e1.get('direction')} | {e1.get('held_out_direction_matches')} | overlap_viol={e1.get('severe_overlap_violation')} retained={e1.get('treatment_retained_fraction')} |
  957| | E2 time-block | {e2.get('support')} | {e2.get('delta')} | {e2.get('direction')} | {e2.get('held_out_direction_matches')} | strata={e2.get('n_supported_strata')} |
  958| 
  959| ## Verdict meaning
  960| 
  961| `{verdict}`
  962| 
  963| H-017 is **not** retroactively void if MATCHING_DEPENDENT — scope stays matched-subpopulation.
  964| 
  965| ## Non-authority
  966| 
  967| CRT · MSIP trading · thresholds · migration · production: **NO**
  968| 
  969| ## Artifacts
  970| 
  971| - `results/research/h_msip_002/H_018_COMPOSITION_DIAGNOSTICS_V1.json`
  972| - `results/research/h_msip_002/H_018_EXPERIMENT_EVIDENCE_V1.json`
  973| - `results/research/h_msip_002/H_018_CRITIQUE.md`
  974| - `results/research/h_msip_002/H_018_DECISION_LEDGER_ENTRY.json`
  975| """
  976|     findings_path = _ROOT / "docs/research-readiness/h-msip-002-run-findings.md"
  977|     findings_path.write_text(findings, encoding="utf-8")
  978| 
  979|     ledger = {
  980|         "schema_id": "RESEARCH_DECISION_LEDGER_ENTRY_V1",
  981|         "id": "DLE-H018-001",
  982|         "registry_id": REGISTRY_ID,
  983|         "program_alias": PROGRAM_ALIAS,
  984|         "timestamp_utc": evidence["generated_at_utc"],
  985|         "task_class": "EXPLORATORY_RESEARCH",
  986|         "authority": "RESEARCH_ONLY",
  987|         "verdict": verdict,
  988|         "parent_h017_scope": "MATCHED_SUBPOPULATION_UNDER_FROZEN_H017_PROTOCOL",
  989|         "composition_sha256": comp_hash,
  990|         "grants": {
  991|             "crt_behavior_change": False,
  992|             "msip_shadow_authority_change": False,
  993|             "threshold_research": False,
  994|             "migration": False,
  995|             "production": False,
  996|             "follow_up_execution": False,
  997|         },
  998|         "evidence_ref": str(ev_path.relative_to(_ROOT)).replace("\\", "/"),
  999|         "critique_ref": "results/research/h_msip_002/H_018_CRITIQUE.md",
 1000|         "findings_ref": "docs/research-readiness/h-msip-002-run-findings.md",
 1001|         "stop_boundary": "OWNER_REVIEW",
 1002|     }
 1003|     (OUT_DIR / "H_018_DECISION_LEDGER_ENTRY.json").write_text(
 1004|         json.dumps(ledger, indent=2, sort_keys=True) + "\n", encoding="utf-8"
 1005|     )
 1006|     ledger_path = _ROOT / "results/research/decision_ledger.jsonl"
 1007|     with ledger_path.open("a", encoding="utf-8") as fh:
 1008|         fh.write(json.dumps(ledger, sort_keys=True) + "\n")
 1009| 
 1010|     (OUT_DIR / "RUN_STATUS.json").write_text(
 1011|         json.dumps(
 1012|             {
 1013|                 "H-018_STATUS": "COMPLETE_AWAITING_OWNER_REVIEW",
 1014|                 "verdict": verdict,
 1015|                 "STOP_BOUNDARY": "OWNER_REVIEW",
 1016|             },
 1017|             indent=2,
 1018|         )
 1019|         + "\n",
 1020|         encoding="utf-8",
 1021|     )
 1022| 
 1023|     # update experiment definition status
 1024|     try:
 1025|         ed = json.loads(PREREG_JSON.read_text(encoding="utf-8"))
 1026|         ed["status"] = "RUN_COMPLETE_AWAITING_OWNER_REVIEW"
 1027|         ed["execution_authorized"] = True
 1028|         ed["run_verdict"] = verdict
 1029|         ed["run_artifacts"] = "results/research/h_msip_002/"
 1030|         PREREG_JSON.write_text(json.dumps(ed, indent=2) + "\n", encoding="utf-8")
 1031|     except Exception as exc:
 1032|         print(f"WARN update prereg json: {exc}", flush=True)
 1033| 
 1034|     print(json.dumps({"out_dir": str(OUT_DIR), "verdict": verdict, "composition_sha256": comp_hash}, indent=2))
 1035|     return 0

### scripts.research.run_h_msip_002:build_composition  (scripts/research/run_h_msip_002.py:120-236)
  120| def build_composition(
  121|     bars: list[h017.BarRec],
  122|     match_info: dict,
  123| ) -> dict[str, Any]:
  124|     matches = match_info["matches"]
  125|     treatment = [b for b in bars if b.occupancy_active]
  126|     matched_t = [b for b in treatment if b.bar_index in matches]
  127|     unmatched_t = [b for b in treatment if b.bar_index not in matches]
  128|     ep_stats = _episode_stats(bars)
  129| 
  130|     def profile(group: list[h017.BarRec], label: str) -> dict[str, Any]:
  131|         n = len(group)
  132|         months = Counter(b.ts.strftime("%Y-%m") for b in group)
  133|         folds = Counter(int(b.fold) for b in group)
  134|         states = Counter(b.crt_state for b in group)
  135|         sessions = Counter(_covars(b)[0] if _covars(b) else "NA" for b in group)
  136|         vols = Counter(_covars(b)[1] if _covars(b) else "NA" for b in group)
  137|         trends = Counter(_covars(b)[2] if _covars(b) else "NA" for b in group)
  138|         bos_c = Counter(_bos(b) for b in group)
  139|         ages = []
  140|         durs = []
  141|         for b in group:
  142|             ep = b.candidate_episode_id
  143|             if ep is None or ep not in ep_stats:
  144|                 continue
  145|             st = ep_stats[ep]
  146|             ages.append(b.bar_index - st["start"])
  147|             durs.append(st["duration"])
  148|         ages_a = np.asarray(ages, dtype=float) if ages else np.array([])
  149|         durs_a = np.asarray(durs, dtype=float) if durs else np.array([])
  150|         p_bos_plus1 = float(bos_c.get(BOS_LEVEL, 0) / n) if n else 0.0
  151|         return {
  152|             "label": label,
  153|             "n": n,
  154|             "calendar_month": dict(months),
  155|             "calendar_fold": {str(k): v for k, v in folds.items()},
  156|             "crt_lifecycle_state": dict(states),
  157|             "session": {str(k): v for k, v in sessions.items()},
  158|             "volatility_regime": {str(k): v for k, v in vols.items()},
  159|             "trend_bias": {str(k): v for k, v in trends.items()},
  160|             "P_BOS_counts": {str(k): v for k, v in bos_c.items()},
  161|             "P_BOS_plus1_share": p_bos_plus1,
  162|             "episode_age_at_bar": {
  163|                 "mean": float(ages_a.mean()) if len(ages_a) else None,
  164|                 "median": float(np.median(ages_a)) if len(ages_a) else None,
  165|                 "p90": float(np.percentile(ages_a, 90)) if len(ages_a) else None,
  166|             },
  167|             "episode_duration": {
  168|                 "mean": float(durs_a.mean()) if len(durs_a) else None,
  169|                 "median": float(np.median(durs_a)) if len(durs_a) else None,
  170|                 "p90": float(np.percentile(durs_a, 90)) if len(durs_a) else None,
  171|             },
  172|         }
  173| 
  174|     pm = profile(matched_t, "matched_treatment")
  175|     pu = profile(unmatched_t, "unmatched_treatment")
  176| 
  177|     # SMDs on matching covariates (categorical as one-vs-rest for each level)
  178|     smds = {}
  179|     flags = []
  180|     for name, extractor in (
  181|         ("session", lambda b: _covars(b)[0] if _covars(b) else None),
  182|         ("volatility_regime", lambda b: _covars(b)[1] if _covars(b) else None),
  183|         ("trend_bias", lambda b: _covars(b)[2] if _covars(b) else None),
  184|     ):
  185|         levels = set()
  186|         for b in matched_t + unmatched_t:
  187|             v = extractor(b)
  188|             if v is not None:
  189|                 levels.add(v)
  190|         for lev in sorted(levels, key=str):
  191|             p1 = sum(1 for b in matched_t if extractor(b) == lev) / max(len(matched_t), 1)
  192|             p0 = sum(1 for b in unmatched_t if extractor(b) == lev) / max(len(unmatched_t), 1)
  193|             smd = _smd_binary_or_cat(p1, p0)
  194|             key = f"{name}={lev}"
  195|             smds[key] = {"p_matched": p1, "p_unmatched": p0, "smd": smd}
  196|             if abs(smd) > SMD_FLAG:
  197|                 flags.append({"field": key, "smd": smd, "flag": "SMD_GT_0.25"})
  198| 
  199|     gap_pp = abs(pm["P_BOS_plus1_share"] - pu["P_BOS_plus1_share"]) * 100.0
  200|     if gap_pp > PBOS_GAP_PP:
  201|         flags.append(
  202|             {
  203|                 "field": "P_BOS_plus1_share",
  204|                 "gap_pp": gap_pp,
  205|                 "flag": "PBOS_PLUS1_PREVALENCE_GAP_GT_10PP",
  206|             }
  207|         )
  208| 
  209|     selective = len(flags) > 0
  210|     statement = (
  211|         "H-017 matched population appears compositionally SELECTIVE relative to unmatched "
  212|         "treatment on one or more pre-registered imbalance flags."
  213|         if selective
  214|         else "H-017 matched population does not exceed pre-registered imbalance flags vs unmatched "
  215|         "treatment on matching covariates / P-BOS=+1 prevalence (other differences may still exist)."
  216|     )
  217| 
  218|     return {
  219|         "schema_id": "H_018_COMPOSITION_DIAGNOSTICS_V1",
  220|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  221|         "protocol": "frozen_before_E1_E2_outcomes",
  222|         "counts": {
  223|             "treatment_total": len(treatment),
  224|             "matched_treatment": len(matched_t),
  225|             "unmatched_treatment": len(unmatched_t),
  226|             "attrition_rate": len(unmatched_t) / max(len(treatment), 1),
  227|         },
  228|         "matched_treatment": pm,
  229|         "unmatched_treatment": pu,
  230|         "standardized_differences": smds,
  231|         "imbalance_flags": flags,
  232|         "compositionally_selective": selective,
  233|         "explicit_statement": statement,
  234|         "smd_flag_threshold": SMD_FLAG,
  235|         "p_bos_gap_pp_threshold": PBOS_GAP_PP,
  236|     }

### scripts.research.run_h_msip_002:_episode_stats  (scripts/research/run_h_msip_002.py:89-104)
   89| def _episode_stats(bars: list[h017.BarRec]) -> dict[int, dict[str, int]]:
   90|     """episode_id -> {duration, start_idx, end_idx}."""
   91|     by_ep: dict[int, list[int]] = defaultdict(list)
   92|     for b in bars:
   93|         if b.candidate_episode_id is not None:
   94|             by_ep[int(b.candidate_episode_id)].append(b.bar_index)
   95|     out = {}
   96|     for ep, idxs in by_ep.items():
   97|         idxs = sorted(idxs)
   98|         out[ep] = {
   99|             "duration": idxs[-1] - idxs[0] + 1 if idxs else 0,
  100|             "start": idxs[0] if idxs else -1,
  101|             "end": idxs[-1] if idxs else -1,
  102|             "n_bars": len(idxs),
  103|         }
  104|     return out

### scripts.research.run_h_msip_002:_bos  (scripts/research/run_h_msip_002.py:72-79)
   72| def _bos(b: h017.BarRec) -> int | None:
   73|     try:
   74|         v = b.dims.get("structure_state", {}).get("break_of_structure")
   75|         if v is None:
   76|             return None
   77|         return int(v)
   78|     except Exception:
   79|         return None

### scripts.research.run_h_msip_002:estimand_e0  (scripts/research/run_h_msip_002.py:243-337)
  243| def estimand_e0(
  244|     bars: list[h017.BarRec], match_info: dict
  245| ) -> dict[str, Any]:
  246|     matches = match_info["matches"]
  247|     by_idx = {b.bar_index: b for b in bars}
  248|     t_y, c_y, folds = [], [], []
  249|     for b in bars:
  250|         if not _is_target(b):
  251|             continue
  252|         if b.bar_index not in matches:
  253|             continue
  254|         ctrl = by_idx.get(matches[b.bar_index])
  255|         if ctrl is None or ctrl.r8 is None:
  256|             continue
  257|         t_y.append(b.r8)
  258|         c_y.append(ctrl.r8)
  259|         folds.append(b.fold)
  260|     t_y_a = np.asarray(t_y, dtype=float)
  261|     c_y_a = np.asarray(c_y, dtype=float)
  262|     n = len(t_y_a)
  263|     if n < MIN_N:
  264|         return {
  265|             "id": "E0",
  266|             "support": "INSUFFICIENT",
  267|             "n_treatment": n,
  268|             "delta": None,
  269|         }
  270|     delta = float(t_y_a.mean() - c_y_a.mean())
  271|     se = float(math.sqrt(t_y_a.var(ddof=1) / n + c_y_a.var(ddof=1) / n))
  272|     # held-out fold
  273|     mask_h = np.array([f == HELD_OUT_FOLD for f in folds], dtype=bool)
  274|     if mask_h.sum() >= 5 and (~mask_h).sum() >= 5:
  275|         d_hold = float(t_y_a[mask_h].mean() - c_y_a[mask_h].mean())
  276|     else:
  277|         d_hold = None
  278|     # fold estimates
  279|     fold_d = []
  280|     for f in range(4):
  281|         m = np.array([ff == f for ff in folds], dtype=bool)
  282|         if m.sum() >= 5:
  283|             fold_d.append(float(t_y_a[m].mean() - c_y_a[m].mean()))
  284|         else:
  285|             fold_d.append(None)
  286| 
  287|     # permutation within blocks among matched targets vs other matched occupancy
  288|     # simpler: shuffle labels of matched occupancy for BOS==1 association vs matched control residual
  289|     # Protocol: same seed; for E0 use permutation of treatment R8 vs control pairing integrity
  290|     # Use sign of delta stability: permute which treatment rows get their control outcome
  291|     rng = np.random.default_rng(PERM_SEED)
  292|     diffs = t_y_a - c_y_a
  293|     real = float(diffs.mean())
  294|     nulls = np.empty(N_PERM)
  295|     for i in range(N_PERM):
  296|         # flip random half signs as null of no systematic difference? Better: shuffle t_y vs c_y pairing
  297|         nulls[i] = float((t_y_a - rng.permutation(c_y_a)).mean())
  298|     p_perm = float((np.abs(nulls) >= abs(real)).mean())
  299| 
  300|     same_sign = (delta < 0 and H017_DELTA < 0) or (delta > 0 and H017_DELTA > 0)
  301|     abs_ok = abs(delta - H017_DELTA) <= E0_ABS_TOL
  302|     n_ok = abs(n - H017_N) / H017_N <= E0_N_TOL
  303|     reproduces = bool(same_sign and abs_ok and n_ok)
  304| 
  305|     return {
  306|         "id": "E0",
  307|         "name": "h017_matched_subpopulation_replication",
  308|         "support": "OK",
  309|         "n_treatment": n,
  310|         "n_control": n,
  311|         "delta": delta,
  312|         "se": se,
  313|         "mean_r8_treatment": float(t_y_a.mean()),
  314|         "mean_r8_control": float(c_y_a.mean()),
  315|         "direction": "negative" if delta < 0 else ("positive" if delta > 0 else "zero"),
  316|         "held_out_delta": d_hold,
  317|         "held_out_direction": (
  318|             "negative" if d_hold is not None and d_hold < 0 else (
  319|                 "positive" if d_hold is not None and d_hold > 0 else None
  320|             )
  321|         ),
  322|         "held_out_direction_matches": (
  323|             d_hold is not None and ((d_hold < 0 and delta < 0) or (d_hold > 0 and delta > 0))
  324|         ),
  325|         "fold_deltas": fold_d,
  326|         "p_perm": p_perm,
  327|         "h017_reference_delta": H017_DELTA,
  328|         "h017_reference_n": H017_N,
  329|         "reproduction_tolerance": {
  330|             "abs_tol": E0_ABS_TOL,
  331|             "n_rel_tol": E0_N_TOL,
  332|             "same_sign": same_sign,
  333|             "abs_ok": abs_ok,
  334|             "n_ok": n_ok,
  335|         },
  336|         "reproduces_h017": reproduces,
  337|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.run_h_msip_002:estimand_e1  scripts/research/run_h_msip_002.py:383  `def estimand_e1(bars: list[h017.BarRec]) -> dict[str, Any]:`  - Overlap-weighted: all occupancy P-BOS=+1 vs RANGE, covariates session/vol/trend only.
- scripts.research.run_h_msip_002:estimand_e2  scripts/research/run_h_msip_002.py:537  `def estimand_e2(bars: list[h017.BarRec]) -> dict[str, Any]:`  - Time-blocked stratified: within session×vol×trend×calendar_fold.
- scripts.research.run_h_msip_002:classify  scripts/research/run_h_msip_002.py:691  `def classify(e0: dict, e1: dict, e2: dict, composition: dict) -> str:`
- scripts.research.run_h_msip_002:_git_meta  scripts/research/run_h_msip_002.py:68  `def _git_meta() -> dict[str, Any]:`
- scripts.research.run_h_msip_002:_sha256_file  scripts/research/run_h_msip_002.py:64  `def _sha256_file(path: Path) -> str:`
- scripts.research.run_h_msip_002:_is_target  scripts/research/run_h_msip_002.py:239  `def _is_target(b: h017.BarRec) -> bool:`
TRIVIAL (omitted, <= 4 lines): _covars, _smd_binary_or_cat, _sha256_bytes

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


============================== PACKET D-0554#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0554#1/2 (tier D) - root scripts.research.run_xau_metals_protocol_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> stream_retest_candidates -> _resolve_direction -> _normalize_direction -> _atr_abs -> score_candidates -> apply_costs -> assign_arms
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_xau_metals_protocol_v1:main  (scripts/research/run_xau_metals_protocol_v1.py:970-1357)  [WINDOW 970-1319 of a 388-line function: names defined above line 970 are out of view - list them under Need to see, do not guess]
  970| def main(argv: Optional[list[str]] = None) -> int:
  971|     ap = argparse.ArgumentParser(description="Execute xau_metals_protocol_v1")
  972|     ap.add_argument(
  973|         "--protocol",
  974|         default=str(ROOT / "configs/research/xau_metals_protocol_v1.json"),
  975|         help="Path to protocol JSON (must be protocol_id=xau_metals_protocol_v1)",
  976|     )
  977|     ap.add_argument(
  978|         "--n-permutations",
  979|         type=int,
  980|         default=0,
  981|         help="Override M4 n_permutations (0 = use protocol value, default 2000)",
  982|     )
  983|     ap.add_argument(
  984|         "--smoke",
  985|         action="store_true",
  986|         help="Smoke: 50 permutations only (not a formal result)",
  987|     )
  988|     args = ap.parse_args(argv)
  989| 
  990|     from research.xau_metals_protocol import load_protocol, protocol_sha256
  991|     from data_ingestion.xauusd_phase1_candidate import (
  992|         PHASE1_SHA256,
  993|         PHASE1_STATUS,
  994|         guard_xauusd_csv_path,
  995|     )
  996|     from features.feature_pipeline import FeaturePipeline
  997|     from features.feature_schema import (
  998|         CANONICAL_FEATURE_DIM,
  999|         CANONICAL_FEATURE_ORDER,
 1000|     )
 1001| 
 1002|     proto_path = Path(args.protocol)
 1003|     if not proto_path.is_absolute():
 1004|         proto_path = ROOT / proto_path
 1005|     protocol = load_protocol(str(proto_path))
 1006|     if protocol["protocol_id"] != "xau_metals_protocol_v1":
 1007|         print(
 1008|             f"ERROR: refusing non-v1 protocol_id={protocol['protocol_id']!r}",
 1009|             file=sys.stderr,
 1010|         )
 1011|         return 2
 1012|     psha = protocol_sha256(str(proto_path))
 1013|     run_ts = _utc()
 1014| 
 1015|     out_dir = ROOT / protocol["outputs"]["dir"]
 1016|     out_dir.mkdir(parents=True, exist_ok=True)
 1017|     (out_dir / "protocol_sha256.txt").write_text(psha + "\n", encoding="utf-8")
 1018| 
 1019|     print(f"[P0] protocol_id={protocol['protocol_id']}")
 1020|     print(f"[P0] protocol_sha256={psha}")
 1021|     print(f"[P0] authority={AUTHORITY}")
 1022|     print(f"[P0] out_dir={out_dir}")
 1023| 
 1024|     # ── corpus ──────────────────────────────────────────────────────────
 1025|     corpus_rel = protocol["corpus"]["path"]
 1026|     corpus = Path(guard_xauusd_csv_path(str(ROOT / corpus_rel), INSTRUMENT))
 1027|     corpus_sha = _sha256_file(corpus)
 1028|     pin = protocol["corpus"]["phase1_pin_sha256"]
 1029|     if corpus_sha != pin:
 1030|         print(
 1031|             f"ERROR: corpus sha {corpus_sha} != phase1 pin {pin}",
 1032|             file=sys.stderr,
 1033|         )
 1034|         return 3
 1035|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
 1036|     df = _corpus_load(corpus, sequence_check=False).frame()
 1037|     df["timestamp"] = pd.to_datetime(df["timestamp"])
 1038|     end = df["timestamp"].max()
 1039|     months = int(protocol["corpus"]["holdout"]["months"])
 1040|     holdout_start = end - pd.DateOffset(months=months)
 1041|     print(
 1042|         f"[P0] corpus n={len(df)} sha={corpus_sha[:16]}... "
 1043|         f"status={PHASE1_STATUS} holdout_start={holdout_start}"
 1044|     )
 1045| 
 1046|     # ── features ────────────────────────────────────────────────────────
 1047|     print("[P1] FeaturePipeline...")
 1048|     pipe = FeaturePipeline(df)
 1049|     enriched, vectors = pipe.run()
 1050|     feature_order = list(CANONICAL_FEATURE_ORDER)
 1051|     if CANONICAL_FEATURE_DIM != int(protocol["model"]["feature_dim_required"]):
 1052|         print(
 1053|             f"ERROR: dim {CANONICAL_FEATURE_DIM} != required "
 1054|             f"{protocol['model']['feature_dim_required']}",
 1055|             file=sys.stderr,
 1056|         )
 1057|         return 4
 1058|     print(f"[P1] enriched={len(enriched)} vectors={vectors.shape}")
 1059| 
 1060|     exit_g = protocol["exit_geometry"]
 1061|     journal_path = out_dir / f"journal_{run_ts}.jsonl"
 1062|     print("[P1] streaming CRT RETEST enter edges + forward_walk...")
 1063|     candidates, cand_meta = stream_retest_candidates(
 1064|         df,
 1065|         enriched,
 1066|         feature_order,
 1067|         holdout_start=holdout_start,
 1068|         sl_atr_mult=float(exit_g["sl_atr_mult"]),
 1069|         tp_atr_mult=float(exit_g["tp_atr_mult"]),
 1070|         max_forward=int(exit_g["max_forward"]),
 1071|         exit_model=str(exit_g["exit_model"]),
 1072|         journal_path=journal_path,
 1073|     )
 1074|     print(
 1075|         f"[P1] candidates={cand_meta['n_candidates']} "
 1076|         f"train={cand_meta['n_train']} oos={cand_meta['n_oos']} "
 1077|         f"skips={cand_meta['skips']} diag={cand_meta['diagnostics']}"
 1078|     )
 1079|     if cand_meta["n_candidates"] == 0:
 1080|         print("ERROR: zero RETEST candidates", file=sys.stderr)
 1081|         return 5
 1082| 
 1083|     # candidates.jsonl (without feature_vec for size — full unit later)
 1084|     cand_out = out_dir / "candidates.jsonl"
 1085|     with cand_out.open("w", encoding="utf-8") as f:
 1086|         for c in candidates:
 1087|             slim = {k: v for k, v in c.items() if k != "feature_vec"}
 1088|             f.write(json.dumps(slim, default=str) + "\n")
 1089| 
 1090|     # ── P2 score ────────────────────────────────────────────────────────
 1091|     model_path = protocol["model"]["path"]
 1092|     model_rel = model_path
 1093|     if model_rel.startswith("models/"):
 1094|         model_rel = model_rel[len("models/") :]
 1095|     model_abs = ROOT / "models" / model_rel
 1096|     if not model_abs.exists():
 1097|         print(f"ERROR: model missing: {model_abs}", file=sys.stderr)
 1098|         return 6
 1099|     if protocol["model"].get("retrain_under_this_protocol"):
 1100|         print("ERROR: protocol forbids retrain; refusing", file=sys.stderr)
 1101|         return 6
 1102| 
 1103|     print(f"[P2] scoring frozen model {protocol['model']['version']}...")
 1104|     scored, score_meta = score_candidates(
 1105|         candidates,
 1106|         model_rel,
 1107|         feature_order,
 1108|         int(protocol["model"]["feature_dim_required"]),
 1109|     )
 1110|     print(
 1111|         f"[P2] scored={score_meta['n_scored']} "
 1112|         f"train={score_meta['n_train']} oos={score_meta['n_oos']} "
 1113|         f"fails={score_meta['fail_counts']}"
 1114|     )
 1115|     if score_meta["n_scored"] == 0:
 1116|         print("ERROR: zero scored units", file=sys.stderr)
 1117|         return 7
 1118|     scored.sort(key=lambda u: (u["timestamp"], u["direction"]))
 1119| 
 1120|     # ── P3 costs ────────────────────────────────────────────────────────
 1121|     print("[P3] applying primary fixed USD cost + sensitivity...")
 1122|     units = apply_costs(scored, protocol)
 1123| 
 1124|     # ── P4 arms ─────────────────────────────────────────────────────────
 1125|     print("[P4] arms + control acceptance...")
 1126|     arms, arm_meta = assign_arms(units, protocol)
 1127|     print(f"[P4] control_acceptance={arm_meta['control_acceptance']}")
 1128|     units = tag_units_with_arms(units, arms)
 1129| 
 1130|     units_path = out_dir / "units_scored.jsonl"
 1131|     with units_path.open("w", encoding="utf-8") as f:
 1132|         for u in units:
 1133|             f.write(json.dumps(u, default=str) + "\n")
 1134| 
 1135|     ledger_path = out_dir / "ledger.jsonl"
 1136|     with ledger_path.open("w", encoding="utf-8") as f:
 1137|         for u in units:
 1138|             f.write(
 1139|                 json.dumps(
 1140|                     {
 1141|                         "timestamp": u["timestamp"],
 1142|                         "direction": u["direction"],
 1143|                         "split": u["split"],
 1144|                         "score": u["score"],
 1145|                         "bar_index": u["bar_index"],
 1146|                         "entry": u["entry"],
 1147|                         "atr_abs": u["atr_abs"],
 1148|                         "gross_rr": u["gross_rr"],
 1149|                         "exit_reason": u["exit_reason"],
 1150|                         "cost_r_primary": u["cost_r_primary"],
 1151|                         "net_rr_primary": u["net_rr_primary"],
 1152|                         "net_rr_legacy_12bps": u["net_rr_legacy_12bps"],
 1153|                         "arms": u["arms"],
 1154|                     },
 1155|                     default=str,
 1156|                 )
 1157|                 + "\n"
 1158|             )
 1159| 
 1160|     # ── P5 E1 ───────────────────────────────────────────────────────────
 1161|     print("[P5] E1 tables + kill criteria...")
 1162|     e1 = evaluate_e1(units, arms, protocol)
 1163|     for arm, rep in e1["arms"].items():
 1164|         o = rep["oos"]
 1165|         print(
 1166|             f"  {arm:18s} n={rep['n_members']:5d} "
 1167|             f"OOS n={o.get('n')} E={o.get('mean_net_rr')} "
 1168|             f"PF={o.get('pf')} WR={o.get('win_rate')}"
 1169|         )
 1170|     print(f"[P5] kill={e1['kill']}")
 1171| 
 1172|     e1_manifest = {
 1173|         "phase": "E1",
 1174|         "protocol_id": protocol["protocol_id"],
 1175|         "protocol_sha256": psha,
 1176|         "run_id": f"xau_metals_v1_e1_{run_ts}",
 1177|         "timestamp_utc": run_ts,
 1178|         "authority": AUTHORITY,
 1179|         "entry_ontology": protocol["entry_ontology"]["id"],
 1180|         "cost_primary": protocol["cost_model"]["primary"],
 1181|         "candidate_meta": cand_meta,
 1182|         "score_meta": score_meta,
 1183|         "arm_meta": arm_meta,
 1184|         "arms": e1["arms"],
 1185|         "kill": e1["kill"],
 1186|         "sensitivity_oos_top_decile": e1["sensitivity_oos_top_decile"],
 1187|         "economic_authority_granted": False,
 1188|     }
 1189|     e1_path = out_dir / "e1_manifest.json"
 1190|     e1_path.write_text(json.dumps(e1_manifest, indent=2, default=str), encoding="utf-8")
 1191|     (out_dir / f"e1_manifest_{run_ts}.json").write_text(
 1192|         e1_path.read_text(encoding="utf-8"), encoding="utf-8"
 1193|     )
 1194| 
 1195|     # ── P6 M4 ───────────────────────────────────────────────────────────
 1196|     n_perm = None
 1197|     if args.smoke:
 1198|         n_perm = 50
 1199|         print("[P6] SMOKE mode n_permutations=50")
 1200|     elif args.n_permutations > 0:
 1201|         n_perm = int(args.n_permutations)
 1202|     print(f"[P6] M4 qualification n_perm={n_perm or protocol['m4']['n_permutations']}...")
 1203|     m4 = run_m4(units, arms, protocol, n_permutations=n_perm)
 1204|     for name, r in m4["results"].items():
 1205|         print(
 1206|             f"  {name:18s} {r['verdict']:14s} E={r.get('expectancy_rr')} "
 1207|             f"PF={r.get('profit_factor')} reasons={r.get('reject_reasons')[:1]}"
 1208|         )
 1209|     print(
 1210|         f"[P6] primary={m4['primary_hypothesis']} "
 1211|         f"verdict={m4['primary_verdict']} any_PROMOTE={m4['cohort']['any_promote']}"
 1212|     )
 1213| 
 1214|     # ── P7 manifests ────────────────────────────────────────────────────
 1215|     e2_manifest = {
 1216|         "phase": "E2_M4",
 1217|         "protocol_id": protocol["protocol_id"],
 1218|         "protocol_sha256": psha,
 1219|         "run_id": f"xau_metals_v1_m4_{run_ts}",
 1220|         "timestamp_utc": run_ts,
 1221|         "authority": AUTHORITY,
 1222|         "smoke": bool(args.smoke),
 1223|         **m4,
 1224|         "inputs": {
 1225|             "units_scored": str(units_path).replace("\\", "/"),
 1226|             "units_sha256": _sha256_file(units_path),
 1227|             "ledger": str(ledger_path).replace("\\", "/"),
 1228|             "ledger_sha256": _sha256_file(ledger_path),
 1229|             "candidates": str(cand_out).replace("\\", "/"),
 1230|             "journal": str(journal_path).replace("\\", "/"),
 1231|             "model": protocol["model"]["path"],
 1232|             "model_version": protocol["model"]["version"],
 1233|             "corpus_sha256": corpus_sha,
 1234|             "phase1_pin": PHASE1_SHA256,
 1235|         },
 1236|         "e1_kill_context": e1["kill"],
 1237|         "economic_authority_granted": False,
 1238|     }
 1239|     e2_path = out_dir / "e2_m4_manifest.json"
 1240|     e2_path.write_text(json.dumps(e2_manifest, indent=2, default=str), encoding="utf-8")
 1241|     (out_dir / f"e2_m4_manifest_{run_ts}.json").write_text(
 1242|         e2_path.read_text(encoding="utf-8"), encoding="utf-8"
 1243|     )
 1244| 
 1245|     # Master execution record
 1246|     exec_record = {
 1247|         "status": "EXECUTED",
 1248|         "protocol_id": protocol["protocol_id"],
 1249|         "protocol_sha256": psha,
 1250|         "run_ts": run_ts,
 1251|         "authority": AUTHORITY,
 1252|         "economic_authority_granted": False,
 1253|         "e3_allowed": m4["cohort"].get("e3_allowed", False),
 1254|         "primary_verdict": m4["primary_verdict"],
 1255|         "any_promote": m4["cohort"]["any_promote"],
 1256|         "n_candidates": cand_meta["n_candidates"],
 1257|         "n_scored": score_meta["n_scored"],
 1258|         "n_train": score_meta["n_train"],
 1259|         "n_oos": score_meta["n_oos"],
 1260|         "control_acceptance": arm_meta["control_acceptance"],
 1261|         "e1_kills": e1["kill"]["kills_fired"],
 1262|         "m4_verdict_counts": m4["cohort"]["verdict_counts"],
 1263|         "outputs": {
 1264|             "candidates": str(cand_out).replace("\\", "/"),
 1265|             "units_scored": str(units_path).replace("\\", "/"),
 1266|             "ledger": str(ledger_path).replace("\\", "/"),
 1267|             "e1_manifest": str(e1_path).replace("\\", "/"),
 1268|             "e2_m4_manifest": str(e2_path).replace("\\", "/"),
 1269|             "protocol_sha256": str(out_dir / "protocol_sha256.txt").replace("\\", "/"),
 1270|             "journal": str(journal_path).replace("\\", "/"),
 1271|         },
 1272|         "smoke": bool(args.smoke),
 1273|     }
 1274|     exec_path = out_dir / "EXECUTION_RECORD.json"
 1275|     exec_path.write_text(json.dumps(exec_record, indent=2, default=str), encoding="utf-8")
 1276| 
 1277|     # Replace PRE_REGISTERED marker
 1278|     marker = out_dir / "PRE_REGISTERED_NOT_EXECUTED.txt"
 1279|     if marker.exists():
 1280|         marker.unlink()
 1281|     (out_dir / "EXECUTED.txt").write_text(
 1282|         f"EXECUTED {run_ts}\nprotocol_sha256={psha}\n"
 1283|         f"primary_verdict={m4['primary_verdict']}\n"
 1284|         f"economic_authority_granted=false\n",
 1285|         encoding="utf-8",
 1286|     )
 1287| 
 1288|     # Human summary
 1289|     md = out_dir / "PROTOCOL_V1_RESULT.md"
 1290|     kill = e1["kill"]
 1291|     lines = [
 1292|         f"# xau_metals_protocol_v1 — execution result",
 1293|         f"",
 1294|         f"**Run:** {run_ts}",
 1295|         f"**protocol_sha256:** `{psha}`",
 1296|         f"**Authority:** RESEARCH_ONLY · `economic_authority_granted=false`",
 1297|         f"",
 1298|         f"## Population",
 1299|         f"",
 1300|         f"- RETEST candidates scored: **{score_meta['n_scored']}** "
 1301|         f"(train {score_meta['n_train']} / oos {score_meta['n_oos']})",
 1302|         f"- Control acceptance: **PASS** "
 1303|         f"(top={arm_meta['control_acceptance']['n_top']} "
 1304|         f"random={arm_meta['control_acceptance']['n_random']})",
 1305|         f"- Diagnostic SWEEP enter edges (not primary): "
 1306|         f"{cand_meta.get('diagnostics', {}).get('SWEEP_enter_edge', 0)}",
 1307|         f"",
 1308|         f"## E1 (primary cost = fixed USD RT 0.40)",
 1309|         f"",
 1310|         f"| Arm | n | OOS n | OOS E[R] | OOS PF | OOS WR |",
 1311|         f"|---|---:|---:|---:|---:|---:|",
 1312|     ]
 1313|     for arm, rep in e1["arms"].items():
 1314|         o = rep["oos"]
 1315|         lines.append(
 1316|             f"| {arm} | {rep['n_members']} | {o.get('n')} | "
 1317|             f"{o.get('mean_net_rr')} | {o.get('pf')} | {o.get('win_rate')} |"
 1318|         )
 1319|     lines += [
STUBS (callees outside this flow - signature + first docstring line only)
- research.xau_metals_protocol:load_protocol  src/research/xau_metals_protocol.py:33  `def load_protocol(path: str | None = None) -> dict[str, Any]:`
- research.xau_metals_protocol:protocol_sha256  src/research/xau_metals_protocol.py:45  `def protocol_sha256(path: str | None = None) -> str:`
- research.provenance:utc_stamp_compact  src/research/provenance.py:180  `def utc_stamp_compact() -> str:`  - UTC wall clock as ``YYYYMMDDTHHMMSSZ`` (run-directory / run-id stamp).
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- scripts.research.run_xau_metals_protocol_v1:tag_units_with_arms  scripts/research/run_xau_metals_protocol_v1.py:958  `def tag_units_with_arms(units: list[dict], arms: dict[str, list[int]]) -> list[dict]:`
- scripts.research.run_xau_metals_protocol_v1:evaluate_e1  scripts/research/run_xau_metals_protocol_v1.py:658  `def evaluate_e1(units: list[dict], arms: dict[str, list[int]], protocol: dict) -> dict:`  - P5: E1 tables + kill criteria (primary net only).
- scripts.research.run_xau_metals_protocol_v1:run_m4  scripts/research/run_xau_metals_protocol_v1.py:805  `def run_m4(`  - P6: M4 with primary fixed USD cost adapter.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.frame[2], ?.from_production[2], ?.push[6], ?.stream[2], config_layer.config_builder.ConfigBuilder, research.contracts.Signal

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


============================== PACKET D-0554#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0554#2/2 (tier D) - root scripts.research.run_xau_metals_protocol_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> stream_retest_candidates -> _resolve_direction -> _normalize_direction -> _atr_abs -> score_candidates -> apply_costs -> assign_arms
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_xau_metals_protocol_v1:main  (scripts/research/run_xau_metals_protocol_v1.py:970-1357)  [WINDOW 1290-1357 of a 388-line function: names defined above line 1290 are out of view - list them under Need to see, do not guess]
  970| def main(argv: Optional[list[str]] = None) -> int:
  971|     ap = argparse.ArgumentParser(description="Execute xau_metals_protocol_v1")
  972|     ap.add_argument(
  973|         "--protocol",
  974|         default=str(ROOT / "configs/research/xau_metals_protocol_v1.json"),
  975|         help="Path to protocol JSON (must be protocol_id=xau_metals_protocol_v1)",
  976|     )
  ...
 1290|     kill = e1["kill"]
 1291|     lines = [
 1292|         f"# xau_metals_protocol_v1 — execution result",
 1293|         f"",
 1294|         f"**Run:** {run_ts}",
 1295|         f"**protocol_sha256:** `{psha}`",
 1296|         f"**Authority:** RESEARCH_ONLY · `economic_authority_granted=false`",
 1297|         f"",
 1298|         f"## Population",
 1299|         f"",
 1300|         f"- RETEST candidates scored: **{score_meta['n_scored']}** "
 1301|         f"(train {score_meta['n_train']} / oos {score_meta['n_oos']})",
 1302|         f"- Control acceptance: **PASS** "
 1303|         f"(top={arm_meta['control_acceptance']['n_top']} "
 1304|         f"random={arm_meta['control_acceptance']['n_random']})",
 1305|         f"- Diagnostic SWEEP enter edges (not primary): "
 1306|         f"{cand_meta.get('diagnostics', {}).get('SWEEP_enter_edge', 0)}",
 1307|         f"",
 1308|         f"## E1 (primary cost = fixed USD RT 0.40)",
 1309|         f"",
 1310|         f"| Arm | n | OOS n | OOS E[R] | OOS PF | OOS WR |",
 1311|         f"|---|---:|---:|---:|---:|---:|",
 1312|     ]
 1313|     for arm, rep in e1["arms"].items():
 1314|         o = rep["oos"]
 1315|         lines.append(
 1316|             f"| {arm} | {rep['n_members']} | {o.get('n')} | "
 1317|             f"{o.get('mean_net_rr')} | {o.get('pf')} | {o.get('win_rate')} |"
 1318|         )
 1319|     lines += [
 1320|         f"",
 1321|         f"**Kills fired:** {kill.get('kills_fired')}",
 1322|         f"- relative: {kill['E1_relative'].get('verdict')}",
 1323|         f"- absolute: {kill['E1_absolute'].get('verdict')}",
 1324|         f"",
 1325|         f"## M4",
 1326|         f"",
 1327|         f"| Hypothesis | Verdict | E[R] | PF | reject |",
 1328|         f"|---|---|---:|---:|---|",
 1329|     ]
 1330|     for name, r in m4["results"].items():
 1331|         reasons = r.get("reject_reasons") or []
 1332|         lines.append(
 1333|             f"| {name} | {r['verdict']} | {r.get('expectancy_rr')} | "
 1334|             f"{r.get('profit_factor')} | {reasons[:1]} |"
 1335|         )
 1336|     lines += [
 1337|         f"",
 1338|         f"**Primary (`nb_top_decile`):** `{m4['primary_verdict']}`",
 1339|         f"**any_PROMOTE:** {m4['cohort']['any_promote']}",
 1340|         f"**E3 allowed:** {m4['cohort'].get('e3_allowed')}",
 1341|         f"",
 1342|         f"## Read correctly",
 1343|         f"",
 1344|         f"1. Entry = CRT RETEST enter edge (not SWEEP).",
 1345|         f"2. Cost = fixed $0.40 RT (not 12 bps).",
 1346|         f"3. Control = per-split size-match; acceptance passed.",
 1347|         f"4. No economic authority; no live wire.",
 1348|         f"",
 1349|     ]
 1350|     md.write_text("\n".join(lines), encoding="utf-8")
 1351| 
 1352|     print("--- PROTOCOL V1 DONE ---")
 1353|     print(f"primary_verdict={m4['primary_verdict']}")
 1354|     print(f"economic_authority_granted=false")
 1355|     print(f"record: {exec_path}")
 1356|     print(f"summary: {md}")
 1357|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.xau_metals_protocol:load_protocol  src/research/xau_metals_protocol.py:33  `def load_protocol(path: str | None = None) -> dict[str, Any]:`
- research.xau_metals_protocol:protocol_sha256  src/research/xau_metals_protocol.py:45  `def protocol_sha256(path: str | None = None) -> str:`
- research.provenance:utc_stamp_compact  src/research/provenance.py:180  `def utc_stamp_compact() -> str:`  - UTC wall clock as ``YYYYMMDDTHHMMSSZ`` (run-directory / run-id stamp).
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- scripts.research.run_xau_metals_protocol_v1:tag_units_with_arms  scripts/research/run_xau_metals_protocol_v1.py:958  `def tag_units_with_arms(units: list[dict], arms: dict[str, list[int]]) -> list[dict]:`
- scripts.research.run_xau_metals_protocol_v1:evaluate_e1  scripts/research/run_xau_metals_protocol_v1.py:658  `def evaluate_e1(units: list[dict], arms: dict[str, list[int]], protocol: dict) -> dict:`  - P5: E1 tables + kill criteria (primary net only).
- scripts.research.run_xau_metals_protocol_v1:run_m4  scripts/research/run_xau_metals_protocol_v1.py:805  `def run_m4(`  - P6: M4 with primary fixed USD cost adapter.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.frame[2], ?.from_production[2], ?.push[6], ?.stream[2], config_layer.config_builder.ConfigBuilder, research.contracts.Signal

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


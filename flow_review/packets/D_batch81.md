EPIC-86 TIER D batch 81 (wave D2): 4 flows, ~1396 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0598 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0598 (tier D) - root scripts.research.xauusd_episode_coverage_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> classify_episode -> _dir_sign -> _trend_from_ctx -> _shape_dir -> _render_md -> _phase2_chain_coherence
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_episode_coverage_census:main  (scripts/research/xauusd_episode_coverage_census.py:407-580)
  407| def main() -> int:
  408|     data = json.loads(EP_PATH.read_text(encoding="utf-8"))
  409|     episodes = data["episodes"]
  410| 
  411|     # Phase 2B/2C: attach propositions + Agreement fold if missing (no full CRT rebuild)
  412|     rewritten = False
  413|     for i, ep in enumerate(episodes):
  414|         props = ep.get("propositions")
  415|         need_props = not props
  416|         if props:
  417|             kinds = {p.get("claim_kind") for p in props if isinstance(p, dict)}
  418|             need_props = (
  419|                 "DIRECTION_ALIGNMENT" not in kinds
  420|                 or "CHAPTER_VS_STRUCTURE_SCORE" not in kinds
  421|             )
  422|         ao = ep.get("agreement_object")
  423|         need_agr = not (
  424|             isinstance(ao, dict) and ao.get("verdict") and ao.get("policy_version") == "AGR-v0"
  425|         )
  426|         if need_props or need_agr:
  427|             if need_props and not need_agr:
  428|                 episodes[i] = attach_propositions(ep)
  429|                 episodes[i] = attach_agreement(episodes[i], ensure_propositions=False)
  430|             else:
  431|                 episodes[i] = attach_agreement(ep, ensure_propositions=True)
  432|             rewritten = True
  433|     if rewritten:
  434|         data["episodes"] = episodes
  435|         data["phase_2b_propositions"] = True
  436|         data["phase_2c_agreement"] = True
  437|         EP_PATH.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
  438|         print(f"Attached Phase 2B/2C propositions+agreement → rewrote {EP_PATH}")
  439| 
  440|     rows = [classify_episode(ep) for ep in episodes]
  441| 
  442|     # Proposition relation aggregate (O11/O12 empirical product)
  443|     prop_rel_counts: dict[str, Counter] = defaultdict(Counter)
  444|     for ep in episodes:
  445|         for p in ep.get("propositions") or []:
  446|             if not isinstance(p, dict):
  447|                 continue
  448|             prop_rel_counts[p.get("claim_kind", "?")][p.get("relation", "?")] += 1
  449| 
  450|     obs_ids = sorted(rows[0]["observations"])
  451|     agg = {}
  452|     for oid in obs_ids:
  453|         counts = Counter(r["observations"][oid]["class"] for r in rows)
  454|         by_class: dict[str, list[str]] = defaultdict(list)
  455|         notes: dict[str, list[str]] = defaultdict(list)
  456|         for r in rows:
  457|             cl = r["observations"][oid]["class"]
  458|             by_class[cl].append(r["episode_id"])
  459|             notes[cl].append(r["observations"][oid]["note"])
  460|         covered = counts.get("COVERED", 0)
  461|         gap_n = counts.get("UNREPRESENTED", 0) + counts.get("CONTRADICTORY", 0)
  462|         partial_n = counts.get("PARTIAL", 0)
  463|         # Recurring gap: gap in >=3 episodes, or gap+partial in >=5, and not mostly covered
  464|         recurring = (gap_n >= 3 or (gap_n + partial_n) >= 5) and covered < 7
  465|         agg[oid] = {
  466|             "counts": dict(counts),
  467|             "n_episodes": len(rows),
  468|             "recurring_gap": recurring,
  469|             "episodes_by_class": dict(by_class),
  470|             "example_notes": {k: v[:3] for k, v in notes.items()},
  471|         }
  472| 
  473|     candidates = []
  474|     for oid, a in agg.items():
  475|         if not a["recurring_gap"]:
  476|             continue
  477|         c = a["counts"]
  478|         priority = (
  479|             c.get("CONTRADICTORY", 0) * 3
  480|             + c.get("UNREPRESENTED", 0) * 2
  481|             + c.get("PARTIAL", 0)
  482|         )
  483|         candidates.append(
  484|             {
  485|                 "observation": oid,
  486|                 "counts": c,
  487|                 "priority": priority,
  488|                 "ontology_action": "REGISTER_AS_UNKNOWN_OR_STATE_BAND_CANDIDATE",
  489|                 "rationale": "recurring across episodes; not majority COVERED",
  490|                 "example_episodes": (
  491|                     a["episodes_by_class"].get("CONTRADICTORY", [])
  492|                     + a["episodes_by_class"].get("UNREPRESENTED", [])
  493|                     + a["episodes_by_class"].get("PARTIAL", [])
  494|                 )[:5],
  495|             }
  496|         )
  497|     candidates.sort(key=lambda x: -x["priority"])
  498| 
  499|     # Summary matrix episode x observation
  500|     matrix = []
  501|     for r in rows:
  502|         matrix.append(
  503|             {
  504|                 "episode_id": r["episode_id"],
  505|                 "classes": {oid: r["observations"][oid]["class"] for oid in obs_ids},
  506|             }
  507|         )
  508| 
  509|     out = {
  510|         "source": str(EP_PATH.as_posix()),
  511|         "n_episodes": len(rows),
  512|         "classification_vocab": [
  513|             "COVERED",
  514|             "PARTIAL",
  515|             "UNREPRESENTED",
  516|             "CONTRADICTORY",
  517|             "UNKNOWN",
  518|         ],
  519|         "recurrence_rule": {
  520|             "recurring_gap_if": "(UNREPRESENTED+CONTRADICTORY)>=3 OR (those+PARTIAL)>=5",
  521|             "and": "COVERED < 7 of 10",
  522|             "principle": "Only repeated gaps become ontology candidates; single-episode quirks do not.",
  523|         },
  524|         "episode_census": rows,
  525|         "aggregate": agg,
  526|         "matrix": matrix,
  527|         "ontology_candidates_recurring_only": candidates,
  528|         "not_candidates_this_pass": [
  529|             oid for oid, a in agg.items() if not a["recurring_gap"]
  530|         ],
  531|         "bottom_line": (
  532|             "Phase 2A closed continuous VALUE→STATE (O6/O7/O18). Phase 2B adds typed "
  533|             "same-event propositions (O11/O12). AGREEMENT object (O14) remains UNREPRESENTED — "
  534|             "correct until Phase 2C. This is not a missing-numerical-feature problem."
  535|         ),
  536|         "proposition_relation_counts": {
  537|             k: dict(v) for k, v in sorted(prop_rel_counts.items())
  538|         },
  539|         "phase_2b": {
  540|             "implemented": True,
  541|             "policy_o12": "POL-O12-SCORE-NOT-CHAPTER",
  542|         },
  543|         "phase_2c": {
  544|             "implemented": True,
  545|             "o14_agreement_object": "IMPLEMENTED_SHADOW (AGR-v0)",
  546|             "policy": "AGR-v0",
  547|             "verdict_counts": dict(
  548|                 Counter(
  549|                     (ep.get("agreement_object") or {}).get("verdict") or "MISSING"
  550|                     for ep in episodes
  551|                 )
  552|             ),
  553|         },
  554|         "production_behavior_changed": False,
  555|         "cpr_reopened": False,
  556|         "ontology_mutated": False,
  557|     }
  558| 
  559|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  560|     json_path = OUT_DIR / "coverage_census.json"
  561|     md_path = OUT_DIR / "coverage_census.md"
  562|     json_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
  563|     md_path.write_text(_render_md(out), encoding="utf-8")
  564|     print(f"Wrote {json_path}")
  565|     print(f"Wrote {md_path}")
  566|     print("candidates:", [c["observation"] for c in candidates])
  567| 
  568|     # Phase-2 chain coherence snapshot (same 10 episodes; AGREEMENT still Phase 2C)
  569|     coherence = _phase2_chain_coherence(episodes, rows)
  570|     coh_path = OUT_DIR / "phase2_chain_coherence.json"
  571|     coh_path.write_text(json.dumps(coherence, indent=2), encoding="utf-8")
  572|     print(f"Wrote {coh_path}")
  573|     print(
  574|         "phase2:",
  575|         f"full={coherence['counts']['full_coherent']}",
  576|         f"layerwise={coherence['counts']['layerwise_describable']}",
  577|         f"AGREEMENT_BREAK={coherence['counts']['episodes_with_AGREEMENT_BREAK']}",
  578|         f"STATE={coherence['layer_status_counts'].get('STATE')}",
  579|     )
  580|     return 0

### scripts.research.xauusd_episode_coverage_census:classify_episode  (scripts/research/xauusd_episode_coverage_census.py:68-404)
   68| def classify_episode(ep: dict) -> dict:
   69|     cf = (ep.get("canonical_features") or {}).get("continuous_snapshot") or {}
   70|     fs = ep.get("feature_states") or {}
   71|     ctx = ep.get("market_context") or {}
   72|     shape = ep.get("market_shape") or {}
   73|     crt = ep.get("crt") or {}
   74|     me = (ep.get("model_evidence") or {}).get("values") or {}
   75|     mpath = (ep.get("market") or {}).get("local_path") or {}
   76|     ohlc = (ep.get("market") or {}).get("ohlc") or {}
   77| 
   78|     body_ratio = cf.get("body_ratio")
   79|     atr = cf.get("atr")
   80|     vol_spike = fs.get("volume_spike")
   81|     trend_bias = fs.get("trend_bias")
   82|     sess = fs.get("session")
   83|     crt_state = crt.get("state")
   84|     crt_dir = (crt.get("event") or {}).get("direction")
   85|     shape_name = shape.get("name")
   86|     shape_matched = shape.get("matched")
   87|     crt_structure_rule_score = (me.get("crt") or {}).get("value")
   88|     net = mpath.get("net_move")
   89|     body = abs((ohlc.get("c") or 0) - (ohlc.get("o") or 0))
   90|     rng = abs((ohlc.get("h") or 0) - (ohlc.get("l") or 0)) + 1e-12
   91|     body_commit = body / rng
   92|     expansion_morph = (
   93|         body_commit >= 0.55
   94|         or abs(net or 0) > 20
   95|         or ep.get("kind") == "large_body_expansion"
   96|     )
   97| 
   98|     obs: dict[str, tuple[str, str]] = {}
   99| 
  100|     # O1 trend
  101|     if trend_bias in ("Bullish", "Bearish"):
  102|         obs["O1_trend_direction"] = ("COVERED", f"trend_bias={trend_bias}")
  103|     elif trend_bias:
  104|         obs["O1_trend_direction"] = ("PARTIAL", f"trend_bias={trend_bias}")
  105|     else:
  106|         obs["O1_trend_direction"] = ("UNREPRESENTED", "no trend_bias state")
  107| 
  108|     # O2 volatility regime
  109|     vr = fs.get("volatility_regime")
  110|     if vr and not str(vr).startswith("X_"):
  111|         obs["O2_volatility_regime"] = ("COVERED", f"volatility_regime={vr}")
  112|     else:
  113|         obs["O2_volatility_regime"] = ("PARTIAL" if vr else "UNREPRESENTED", str(vr))
  114| 
  115|     # O3 structure
  116|     bos = fs.get("break_of_structure")
  117|     if bos:
  118|         obs["O3_structure_break"] = ("COVERED", f"BOS={bos}")
  119|     else:
  120|         obs["O3_structure_break"] = ("UNREPRESENTED", "no BOS state")
  121| 
  122|     # O4 liquidity flags
  123|     if fs.get("sweep_detected") is not None or fs.get("liquidity_sweep") is not None:
  124|         obs["O4_liquidity_sweep_flags"] = (
  125|             "COVERED",
  126|             f"sweep={fs.get('sweep_detected')} liq={fs.get('liquidity_sweep')}",
  127|         )
  128|     else:
  129|         obs["O4_liquidity_sweep_flags"] = ("UNREPRESENTED", "missing")
  130| 
  131|     # O5 participation
  132|     if vol_spike == "VolumeSpike":
  133|         obs["O5_participation_intensity"] = ("COVERED", "volume_spike=VolumeSpike")
  134|     elif vol_spike == "NoSpike":
  135|         if expansion_morph:
  136|             obs["O5_participation_intensity"] = (
  137|                 "PARTIAL",
  138|                 "NoSpike during expansion-scale morphology",
  139|             )
  140|         else:
  141|             obs["O5_participation_intensity"] = ("COVERED", "NoSpike on non-expansion bar")
  142|     else:
  143|         obs["O5_participation_intensity"] = ("UNREPRESENTED", str(vol_spike))
  144| 
  145|     mag = ep.get("magnitude_states") or {}
  146| 
  147|     # O6 body commitment (Phase 2A FM-071)
  148|     bc = mag.get("body_commitment")
  149|     if bc and not str(bc).startswith("X_"):
  150|         obs["O6_body_commitment"] = (
  151|             "COVERED",
  152|             f"body_commitment={bc} from body_ratio={body_ratio}",
  153|         )
  154|     elif body_ratio is not None:
  155|         obs["O6_body_commitment"] = (
  156|             "UNREPRESENTED",
  157|             f"body_ratio={body_ratio:.3f} continuous only — no state band",
  158|         )
  159|     else:
  160|         obs["O6_body_commitment"] = ("UNKNOWN", "body_ratio missing")
  161| 
  162|     # O7 ATR magnitude (Phase 2A FM-072)
  163|     am = mag.get("atr_magnitude")
  164|     if am and not str(am).startswith("X_"):
  165|         obs["O7_atr_magnitude"] = (
  166|             "COVERED",
  167|             f"atr_magnitude={am} from atr={atr}",
  168|         )
  169|     elif atr is not None:
  170|         obs["O7_atr_magnitude"] = (
  171|             "UNREPRESENTED",
  172|             f"atr={atr:.6g} continuous only — no intensity band",
  173|         )
  174|     else:
  175|         obs["O7_atr_magnitude"] = ("UNKNOWN", "atr missing")
  176| 
  177|     # O8 CRT chapter
  178|     if crt_state and crt_state not in ("WARMUP", "UNKNOWN"):
  179|         obs["O8_crt_chapter"] = ("COVERED", f"CRT={crt_state} dir={crt_dir}")
  180|     else:
  181|         obs["O8_crt_chapter"] = ("PARTIAL", f"CRT={crt_state}")
  182| 
  183|     # O9 named shape
  184|     if shape_matched and shape_name:
  185|         obs["O9_named_shape"] = ("COVERED", shape_name)
  186|     elif shape.get("shape_id"):
  187|         obs["O9_named_shape"] = ("PARTIAL", f"UNNAMED {shape.get('shape_id')}")
  188|     else:
  189|         obs["O9_named_shape"] = ("UNREPRESENTED", "no shape")
  190| 
  191|     # O10 CRT vs expansion morphology
  192|     if expansion_morph:
  193|         if crt_state in ("EXPANSION", "DISPLACEMENT", "RETEST", "EXECUTION"):
  194|             obs["O10_crt_vs_expansion_morphology"] = (
  195|                 "COVERED",
  196|                 f"expansion-like path with CRT={crt_state}",
  197|             )
  198|         elif crt_state in ("SWEEP", "RANGE"):
  199|             obs["O10_crt_vs_expansion_morphology"] = (
  200|                 "CONTRADICTORY",
  201|                 f"expansion-scale morphology with CRT={crt_state}",
  202|             )
  203|         else:
  204|             obs["O10_crt_vs_expansion_morphology"] = (
  205|                 "PARTIAL",
  206|                 f"expansion morph CRT={crt_state}",
  207|             )
  208|     else:
  209|         obs["O10_crt_vs_expansion_morphology"] = (
  210|             "COVERED",
  211|             f"non-expansion morph CRT={crt_state}",
  212|         )
  213| 
  214|     # O11 / O12 — prefer Phase 2B typed propositions when present
  215|     props = ep.get("propositions") or []
  216|     p_o11 = proposition_by_claim(props, "DIRECTION_ALIGNMENT") if props else None
  217|     p_o12 = proposition_by_claim(props, "CHAPTER_VS_STRUCTURE_SCORE") if props else None
  218| 
  219|     if isinstance(p_o11, dict) and p_o11.get("relation"):
  220|         rel = p_o11["relation"]
  221|         note = (p_o11.get("surfaces") or {}).get("adjudication_note") or rel
  222|         obs["O11_crt_dir_vs_context_shape"] = (
  223|             relation_to_census_class(rel, observation="O11_crt_dir_vs_context_shape"),
  224|             f"proposition:{rel} — {note}",
  225|         )
  226|     else:
  227|         # Fallback (pre-2B episodes)
  228|         cdir = _dir_sign(crt_dir)
  229|         tdir = _trend_from_ctx(ctx)
  230|         sdir = _shape_dir(shape_name)
  231|         if cdir != 0 and (tdir != 0 or sdir not in (None, 0)):
  232|             conflicts = []
  233|             if tdir != 0 and cdir != tdir:
  234|                 conflicts.append(f"CRT_dir={crt_dir} vs trend_bias={trend_bias}")
  235|             if sdir not in (None, 0) and cdir != sdir:
  236|                 conflicts.append(f"CRT_dir={crt_dir} vs shape={shape_name}")
  237|             if conflicts:
  238|                 obs["O11_crt_dir_vs_context_shape"] = ("CONTRADICTORY", "; ".join(conflicts))
  239|             else:
  240|                 obs["O11_crt_dir_vs_context_shape"] = (
  241|                     "COVERED",
  242|                     f"CRT_dir={crt_dir} aligns with trend/shape",
  243|                 )
  244|         elif cdir == 0:
  245|             obs["O11_crt_dir_vs_context_shape"] = ("PARTIAL", "no CRT direction on anchor")
  246|         else:
  247|             obs["O11_crt_dir_vs_context_shape"] = ("PARTIAL", "shape/trend direction neutral")
  248| 
  249|     if isinstance(p_o12, dict) and p_o12.get("relation"):
  250|         rel = p_o12["relation"]
  251|         note = (p_o12.get("surfaces") or {}).get("adjudication_note") or rel
  252|         pol = (p_o12.get("resolution") or {}).get("policy_id")
  253|         obs["O12_crt_story_vs_structure_score"] = (
  254|             relation_to_census_class(rel, observation="O12_crt_story_vs_structure_score"),
  255|             f"proposition:{rel} policy={pol} — {note}",
  256|         )
  257|     else:
  258|         # Fallback: pre-2B heuristic (score-threshold) — superseded by POL-O12 when props present
  259|         if crt_state in ("EXPANSION", "RETEST", "DISPLACEMENT", "EXECUTION") and crt_structure_rule_score is not None:
  260|             if crt_structure_rule_score < 0.05:
  261|                 obs["O12_crt_story_vs_structure_score"] = (
  262|                     "CONTRADICTORY",
  263|                     f"CRT={crt_state} but structure_rule_score={crt_structure_rule_score}",
  264|                 )
  265|             else:
  266|                 obs["O12_crt_story_vs_structure_score"] = (
  267|                     "COVERED",
  268|                     f"CRT={crt_state} score={crt_structure_rule_score}",
  269|                 )
  270|         else:
  271|             obs["O12_crt_story_vs_structure_score"] = (
  272|                 "PARTIAL",
  273|                 f"CRT={crt_state} score={crt_structure_rule_score}",
  274|             )
  275| 
  276|     # O13 model testimony
  277|     active = [k for k, v in me.items() if v.get("value") is not None]
  278|     absent = (ep.get("model_evidence") or {}).get("absent") or []
  279|     if len(active) >= 3:
  280|         obs["O13_model_testimony_present"] = (
  281|             "COVERED",
  282|             f"active={active}; absent={list(absent)}",
  283|         )
  284|     elif active:
  285|         obs["O13_model_testimony_present"] = ("PARTIAL", f"active={active}")
  286|     else:
  287|         obs["O13_model_testimony_present"] = ("UNREPRESENTED", "no model values")
  288| 
  289|     # O14 typed Agreement object (Phase 2C) — COVERED when object present (verdict independent)
  290|     ao = ep.get("agreement_object")
  291|     if isinstance(ao, dict) and ao.get("verdict") and ao.get("policy_version"):
  292|         obs["O14_cross_layer_agreement_object"] = (
  293|             "COVERED",
  294|             f"AGR-v0 verdict={ao.get('verdict')} "
  295|             f"unresolved_conflicts={len(ao.get('unresolved_conflicts') or [])} "
  296|             f"exit_claims={ao.get('exit_claims_present')}",
  297|         )
  298|     else:
  299|         obs["O14_cross_layer_agreement_object"] = (
  300|             "UNREPRESENTED",
  301|             "agreement_object missing — run Phase 2C attach",
  302|         )
  303| 
  304|     # O15 wick
  305|     obs["O15_wick_absorption"] = (
  306|         "UNREPRESENTED",
  307|         "wick/price_position not first-class semantic states",
  308|     )
  309| 
  310|     # O16 temporal causality — L4 temporal contract distinguishes observed vs causality
  311|     temporal = (ctx or {}).get("temporal") or {}
  312|     if temporal.get("causality") == "UNKNOWN" and (
  313|         temporal.get("session_state") or sess or temporal.get("observed_time_context")
  314|     ):
  315|         obs["O16_temporal_episode_causality"] = (
  316|             "COVERED",
  317|             f"observed_time_context={temporal.get('observed_time_context') or sess}; "
  318|             f"inferred_episode_causality=UNKNOWN "
  319|             f"(session_owner={temporal.get('session_owner', 'session_classifier')}; "
  320|             "not auto-cause)",
  321|         )
  322|     elif sess:
  323|         obs["O16_temporal_episode_causality"] = (
  324|             "PARTIAL",
  325|             f"session={sess} labeled but temporal contract missing causality field",
  326|         )
  327|     else:
  328|         obs["O16_temporal_episode_causality"] = ("UNREPRESENTED", "no session")
  329| 
  330|     # O17 filter reason
  331|     ev = crt.get("event") or {}
  332|     if ev.get("action") == "FILTER_REJECTED":
  333|         if ev.get("reason"):
  334|             obs["O17_filter_reject_reason"] = ("COVERED", f"reason={ev.get('reason')}")
  335|         else:
  336|             obs["O17_filter_reject_reason"] = (
  337|                 "PARTIAL",
  338|                 "FILTER_REJECTED without reason in reconstruction event",
  339|             )
  340|     else:
  341|         obs["O17_filter_reject_reason"] = ("COVERED", "n/a (not filter-reject episode)")
  342| 
  343|     # O18 momentum magnitude bands (Phase 2A FM-073; F-061-safe percentile)
  344|     mm = mag.get("momentum_magnitude")
  345|     es, ms = cf.get("ema_spread"), cf.get("momentum_score")
  346|     if mm and not str(mm).startswith("X_"):
  347|         obs["O18_momentum_magnitude_bands"] = (
  348|             "COVERED",
  349|             f"momentum_magnitude={mm} from |momentum_score| series percentile "
  350|             f"(ema_spread remains continuous; F-061)",
  351|         )
  352|     elif es is not None or ms is not None:
  353|         obs["O18_momentum_magnitude_bands"] = (
  354|             "UNREPRESENTED",
  355|             f"ema_spread={es} momentum_score={ms} unbanded",
  356|         )
  357|     else:
  358|         obs["O18_momentum_magnitude_bands"] = ("UNKNOWN", "missing momentum fields")
  359| 
  360|     # O19 model questions vs CRT validity — L7 separates CRT story from CRT testimony
  361|     me_block = ep.get("model_evidence") or {}
  362|     crt_story = me_block.get("crt_story")
  363|     crt_testimony = me_block.get("crt_testimony")
  364|     g_rel = (me.get("gaussian") or {}).get("relationship_to_story")
  365|     crt_rel = (me.get("crt") or {}).get("relationship_to_story")
  366|     if crt_testimony and (crt_story or crt_state):
  367|         obs["O19_model_question_vs_crt_validity"] = (
  368|             "COVERED",
  369|             f"CRT_STORY state={ (crt_story or {}).get('state') or crt_state } "
  370|             f"dir={(crt_story or {}).get('direction') or crt_dir}; "
  371|             f"CRT_TESTIMONY score={(crt_testimony or {}).get('value')} "
  372|             f"semantic={(crt_testimony or {}).get('semantic')} "
  373|             f"rel={crt_rel}; gaussian_rel={g_rel} "
  374|             f"(quality scores not market truth; relationship explicit)",
  375|         )
  376|     elif me:
  377|         # Testimony present but pre-L7-closure shape (no crt_story/testimony split)
  378|         if crt_state in ("EXPANSION", "RETEST", "EXECUTION") and crt_structure_rule_score is not None and crt_structure_rule_score < 0.05:
  379|             g = (me.get("gaussian") or {}).get("value")
  380|             obs["O19_model_question_vs_crt_validity"] = (
  381|                 "PARTIAL",
  382|                 f"models answer quality questions (gaussian={g}) while CRT chapter advanced with "
  383|                 f"crt_structure_rule_score={crt_structure_rule_score}; no joint validity object / no story-testimony split",
  384|             )
  385|         else:
  386|             obs["O19_model_question_vs_crt_validity"] = (
  387|                 "PARTIAL",
  388|                 "model_evidence records testimony only — story/testimony split not emitted",
  389|             )
  390|     else:
  391|         obs["O19_model_question_vs_crt_validity"] = (
  392|             "UNREPRESENTED",
  393|             "no model_evidence",
  394|         )
  395| 
  396|     return {
  397|         "episode_id": ep["episode_id"],
  398|         "kind": ep["kind"],
  399|         "crt_state": crt_state,
  400|         "crt_dir": crt_dir,
  401|         "shape": shape_name or shape.get("label"),
  402|         "expansion_morphology": expansion_morph,
  403|         "observations": {k: {"class": v[0], "note": v[1]} for k, v in obs.items()},
  404|     }

### scripts.research.xauusd_episode_coverage_census:_dir_sign  (scripts/research/xauusd_episode_coverage_census.py:38-43)
   38| def _dir_sign(d):
   39|     if d == "LONG":
   40|         return 1
   41|     if d == "SHORT":
   42|         return -1
   43|     return 0

### scripts.research.xauusd_episode_coverage_census:_trend_from_ctx  (scripts/research/xauusd_episode_coverage_census.py:57-65)
   57| def _trend_from_ctx(ctx):
   58|     dims = (ctx or {}).get("dimensions") or {}
   59|     tr = dims.get("Trend") or {}
   60|     for _, v in tr.items():
   61|         if "Bear" in str(v):
   62|             return -1
   63|         if "Bull" in str(v):
   64|             return 1
   65|     return 0

### scripts.research.xauusd_episode_coverage_census:_shape_dir  (scripts/research/xauusd_episode_coverage_census.py:46-54)
   46| def _shape_dir(name):
   47|     if not name:
   48|         return None
   49|     n = name.lower()
   50|     if "bear" in n or "sell" in n:
   51|         return -1
   52|     if "bull" in n or "buy" in n:
   53|         return 1
   54|     return 0

### scripts.research.xauusd_episode_coverage_census:_render_md  (scripts/research/xauusd_episode_coverage_census.py:760-867)
  760| def _render_md(out: dict) -> str:
  761|     lines = [
  762|         "# XAUUSD episode semantic coverage census",
  763|         "",
  764|         f"**Source episodes:** `{out['source']}`",
  765|         f"**n episodes:** {out['n_episodes']}",
  766|         f"**Ontology mutated:** `{out['ontology_mutated']}`",
  767|         f"**CPR reopened:** `{out['cpr_reopened']}`",
  768|         "",
  769|         "## Bottom line",
  770|         "",
  771|         out["bottom_line"],
  772|         "",
  773|         "## Recurrence rule",
  774|         "",
  775|         f"- {out['recurrence_rule']['recurring_gap_if']}",
  776|         f"- and {out['recurrence_rule']['and']}",
  777|         f"- {out['recurrence_rule']['principle']}",
  778|         "",
  779|         "## Aggregate by observation",
  780|         "",
  781|         "| Observation | COVERED | PARTIAL | UNREPRESENTED | CONTRADICTORY | UNKNOWN | Recurring gap? |",
  782|         "|---|---:|---:|---:|---:|---:|---|",
  783|     ]
  784|     for oid, a in sorted(out["aggregate"].items()):
  785|         c = a["counts"]
  786|         lines.append(
  787|             f"| `{oid}` | {c.get('COVERED',0)} | {c.get('PARTIAL',0)} | "
  788|             f"{c.get('UNREPRESENTED',0)} | {c.get('CONTRADICTORY',0)} | {c.get('UNKNOWN',0)} | "
  789|             f"{'**YES**' if a['recurring_gap'] else 'no'} |"
  790|         )
  791| 
  792|     lines += ["", "## Ontology candidates (recurring only)", ""]
  793|     if not out["ontology_candidates_recurring_only"]:
  794|         lines.append("_None._")
  795|     for cand in out["ontology_candidates_recurring_only"]:
  796|         lines += [
  797|             f"### {cand['observation']} (priority {cand['priority']})",
  798|             "",
  799|             f"- Counts: `{cand['counts']}`",
  800|             f"- Action: `{cand['ontology_action']}`",
  801|             f"- Examples: {', '.join(cand['example_episodes'])}",
  802|             f"- Rationale: {cand['rationale']}",
  803|             "",
  804|         ]
  805| 
  806|     lines += [
  807|         "## Not candidates this pass",
  808|         "",
  809|         ", ".join(f"`{x}`" for x in out["not_candidates_this_pass"]),
  810|         "",
  811|         "## Per-episode matrix (class only)",
  812|         "",
  813|     ]
  814|     obs_ids = sorted(out["matrix"][0]["classes"]) if out["matrix"] else []
  815|     # compact table: episode vs high-signal observations
  816|     focus = [
  817|         "O5_participation_intensity",
  818|         "O6_body_commitment",
  819|         "O9_named_shape",
  820|         "O10_crt_vs_expansion_morphology",
  821|         "O11_crt_dir_vs_context_shape",
  822|         "O12_crt_story_vs_structure_score",
  823|         "O14_cross_layer_agreement_object",
  824|         "O15_wick_absorption",
  825|         "O16_temporal_episode_causality",
  826|         "O18_momentum_magnitude_bands",
  827|     ]
  828|     focus = [f for f in focus if f in obs_ids]
  829|     header = "| Episode | " + " | ".join(f.replace("O", "").split("_", 1)[0] + "…" + f.split("_")[-1][:6] for f in focus) + " |"
  830|     # simpler header
  831|     header = "| Episode | " + " | ".join(f"`{f}`" for f in focus) + " |"
  832|     lines.append(header)
  833|     lines.append("|---|" + "|".join(["---"] * len(focus)) + "|")
  834|     for row in out["matrix"]:
  835|         cells = [row["classes"].get(f, "") for f in focus]
  836|         # short codes
  837|         code = {
  838|             "COVERED": "C",
  839|             "PARTIAL": "P",
  840|             "UNREPRESENTED": "U",
  841|             "CONTRADICTORY": "X",
  842|             "UNKNOWN": "?",
  843|         }
  844|         lines.append(
  845|             "| "
  846|             + row["episode_id"][:40]
  847|             + " | "
  848|             + " | ".join(code.get(c, c) for c in cells)
  849|             + " |"
  850|         )
  851|     lines += [
  852|         "",
  853|         "Legend: C=COVERED P=PARTIAL U=UNREPRESENTED X=CONTRADICTORY ?=UNKNOWN",
  854|         "",
  855|         "## Priority for next ontology work (not measurement)",
  856|         "",
  857|         "1. Continuous → state bands where episodes need meaning (body commitment, ATR intensity, momentum magnitude).",
  858|         "2. Cross-layer AGREEMENT/CONFLICT object (CRT × Shape × Context × Model testimony).",
  859|         "3. CRT chapter vs price morphology co-description (not force-merge).",
  860|         "4. Named shape coverage for recurring UNNAMED contexts.",
  861|         "5. Wick/absorption only if still recurring after (1)–(4).",
  862|         "6. Only then consider a new measurement surface.",
  863|         "",
  864|         "`PRODUCTION_BEHAVIOR_CHANGED=NO`",
  865|         "",
  866|     ]
  867|     return "\n".join(lines)

### scripts.research.xauusd_episode_coverage_census:_phase2_chain_coherence  (scripts/research/xauusd_episode_coverage_census.py:583-757)
  583| def _phase2_chain_coherence(episodes: list[dict], rows: list[dict]) -> dict:
  584|     """VALUE→…→AGREEMENT layer status after Phase 2A magnitude states.
  585| 
  586|     AGREEMENT remains BREAK until O14 (Phase 2C). STATE upgrades toward OK when
  587|     O6+O7+O18 are COVERED on the episode.
  588|     """
  589|     by_id = {r["episode_id"]: r for r in rows}
  590|     layer_counts: dict[str, Counter] = {
  591|         k: Counter()
  592|         for k in ("VALUE", "STATE", "CONTEXT", "SHAPE", "CRT", "TESTIMONY", "AGREEMENT")
  593|     }
  594|     episode_chains = []
  595|     for ep in episodes:
  596|         eid = ep["episode_id"]
  597|         r = by_id[eid]
  598|         obs = r["observations"]
  599| 
  600|         def _cls(oid: str) -> str:
  601|             return (obs.get(oid) or {}).get("class", "UNKNOWN")
  602| 
  603|         o6, o7, o18 = _cls("O6_body_commitment"), _cls("O7_atr_magnitude"), _cls("O18_momentum_magnitude_bands")
  604|         mag_covered = sum(1 for c in (o6, o7, o18) if c == "COVERED")
  605|         if mag_covered == 3:
  606|             state_st = "OK"
  607|         elif mag_covered > 0:
  608|             state_st = "PARTIAL"
  609|         else:
  610|             state_st = "PARTIAL"
  611| 
  612|         # CONTEXT: structured L4 contract + temporal (observed vs causality=UNKNOWN)
  613|         # Requires O16 COVERED (session owner + explicit UNKNOWN causality).
  614|         # Completeness/magnitude enrichment is represented in episode market_context fields.
  615|         mc = ep.get("market_context") or {}
  616|         has_ctx_contract = bool(mc.get("temporal") and mc.get("completeness") and mc.get("dimension_records"))
  617|         if _cls("O16_temporal_episode_causality") == "COVERED" and has_ctx_contract:
  618|             context_st = "OK"
  619|         elif mc.get("dimensions") or _cls("O1_trend_direction") == "COVERED":
  620|             context_st = "PARTIAL"
  621|         else:
  622|             context_st = "PARTIAL"
  623|         shape_st = "OK" if _cls("O9_named_shape") == "COVERED" else "PARTIAL"
  624|         crt_st = "OK" if _cls("O8_crt_chapter") == "COVERED" else "PARTIAL"
  625|         # TESTIMONY L7: present producers + CRT story/testimony split (O19) + O12 policy
  626|         me = ep.get("model_evidence") or {}
  627|         has_testimony_contract = bool(
  628|             me.get("crt_testimony") is not None
  629|             and me.get("values")
  630|             and all(
  631|                 isinstance(v, dict) and v.get("relationship_to_story") and v.get("question")
  632|                 for v in (me.get("values") or {}).values()
  633|             )
  634|         )
  635|         if (
  636|             _cls("O13_model_testimony_present") == "COVERED"
  637|             and _cls("O19_model_question_vs_crt_validity") == "COVERED"
  638|             and _cls("O12_crt_story_vs_structure_score") == "COVERED"
  639|             and has_testimony_contract
  640|         ):
  641|             testimony_st = "OK"
  642|         elif _cls("O13_model_testimony_present") == "COVERED":
  643|             testimony_st = "PARTIAL"
  644|         else:
  645|             testimony_st = "PARTIAL"
  646| 
  647|         # Phase 2C: AGREEMENT layer from typed verdict (preserve BREAK on conflict)
  648|         ao = ep.get("agreement_object") or {}
  649|         verdict = ao.get("verdict")
  650|         if verdict:
  651|             agreement_st = verdict_to_layer_status(str(verdict))
  652|         else:
  653|             agreement_st = "BREAK"
  654|         has_exit_props = False
  655|         props = ep.get("propositions") or []
  656|         if props:
  657|             kinds = {p.get("claim_kind") for p in props if isinstance(p, dict)}
  658|             has_exit_props = (
  659|                 "DIRECTION_ALIGNMENT" in kinds and "CHAPTER_VS_STRUCTURE_SCORE" in kinds
  660|             )
  661|         chain = {
  662|             "VALUE": "OK",
  663|             "STATE": state_st,
  664|             "CONTEXT": context_st,
  665|             "SHAPE": shape_st,
  666|             "CRT": crt_st,
  667|             "TESTIMONY": testimony_st,
  668|             "AGREEMENT": agreement_st,
  669|         }
  670|         _ = has_exit_props
  671|         for k, v in chain.items():
  672|             layer_counts[k][v] += 1
  673| 
  674|         layerwise = all(v in ("OK", "PARTIAL") for k, v in chain.items() if k != "AGREEMENT") and agreement_st != "BREAK"
  675|         # historical def: every layer OK or PARTIAL and no BREAK — AGREEMENT=BREAK fails layerwise
  676|         # BREAK on AGREEMENT fails layerwise; PARTIAL/OK pass layerwise definition
  677|         layerwise_describable = all(v in ("OK", "PARTIAL") for v in chain.values())
  678|         integrated = layerwise_describable and agreement_st == "OK"
  679|         full = all(v == "OK" for v in chain.values())
  680|         episode_chains.append(
  681|             {
  682|                 "episode_id": eid,
  683|                 "kind": ep.get("kind"),
  684|                 "chain": chain,
  685|                 "full_coherent": full,
  686|                 "layerwise_describable": layerwise_describable,
  687|                 "integrated_coherent": integrated,
  688|                 "blocking_layers": [k for k, v in chain.items() if v == "BREAK"],
  689|                 "partial_layers": [k for k, v in chain.items() if v == "PARTIAL"],
  690|                 "magnitude_states": ep.get("magnitude_states"),
  691|                 "propositions_present": has_exit_props,
  692|                 "proposition_relations": {
  693|                     p.get("claim_kind"): p.get("relation")
  694|                     for p in (ep.get("propositions") or [])
  695|                     if isinstance(p, dict)
  696|                 },
  697|             }
  698|         )
  699| 
  700|     n = len(episode_chains)
  701|     return {
  702|         "question": (
  703|             "After Phase 2A magnitude states, can the same 10 episodes be described coherently "
  704|             "across VALUE→…→AGREEMENT without a new measurement?"
  705|         ),
  706|         "phase2_definition": {
  707|             "intended": (
  708|                 "state bands for continuous features + cross-layer AGREEMENT object + "
  709|                 "resolution of CRT/score and CRT/shape alignment"
  710|             ),
  711|             "phase_2a_implemented": True,
  712|             "phase_2b_implemented": True,
  713|             "phase_2c_implemented": True,
  714|             "phase_2a_work_items": {
  715|                 "O6_body_commitment": "IMPLEMENTED_SHADOW (FM-071)",
  716|                 "O7_atr_magnitude": "IMPLEMENTED_SHADOW (FM-072)",
  717|                 "O18_momentum_magnitude_bands": "IMPLEMENTED_SHADOW (FM-073 abs series percentile)",
  718|             },
  719|             "phase_2b_work_items": {
  720|                 "O11_direction_alignment": "IMPLEMENTED_SHADOW (DIRECTION_ALIGNMENT propositions)",
  721|                 "O12_chapter_vs_structure_score": (
  722|                     "IMPLEMENTED_SHADOW (CHAPTER_VS_STRUCTURE_SCORE + POL-O12-SCORE-NOT-CHAPTER)"
  723|                 ),
  724|             },
  725|             "phase_2c_work_items": {
  726|                 "O14_cross_layer_agreement_object": "IMPLEMENTED_SHADOW (AGR-v0 fold)",
  727|             },
  728|             "implemented_in_repo": "Phase 2A+2B+2C complete (research shadow)",
  729|         },
  730|         "coherence_definitions": {
  731|             "layerwise_describable": (
  732|                 "each of VALUE/STATE/CONTEXT/SHAPE/CRT/TESTIMONY is OK or PARTIAL; no BREAK "
  733|                 "(AGREEMENT BREAK still fails this under the frozen Phase-2 definition)"
  734|             ),
  735|             "integrated_coherent": "layerwise_describable AND AGREEMENT==OK",
  736|             "full_coherent": "every layer OK including AGREEMENT",
  737|         },
  738|         "counts": {
  739|             "n_episodes": n,
  740|             "full_coherent": sum(1 for e in episode_chains if e["full_coherent"]),
  741|             "layerwise_describable": sum(1 for e in episode_chains if e["layerwise_describable"]),
  742|             "integrated_coherent": sum(1 for e in episode_chains if e["integrated_coherent"]),
  743|             "episodes_with_AGREEMENT_BREAK": sum(
  744|                 1 for e in episode_chains if e["chain"]["AGREEMENT"] == "BREAK"
  745|             ),
  746|             "episodes_with_AGREEMENT_OK": sum(
  747|                 1 for e in episode_chains if e["chain"]["AGREEMENT"] == "OK"
  748|             ),
  749|             "episodes_with_AGREEMENT_PARTIAL": sum(
  750|                 1 for e in episode_chains if e["chain"]["AGREEMENT"] == "PARTIAL"
  751|             ),
  752|             "episodes_with_STATE_OK": sum(1 for e in episode_chains if e["chain"]["STATE"] == "OK"),
  753|         },
  754|         "layer_status_counts": {k: dict(v) for k, v in layer_counts.items()},
  755|         "episodes": episode_chains,
  756|         "production_behavior_changed": False,
  757|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.episode_propositions:attach_propositions  src/research/episode_propositions.py:464  `def attach_propositions(ep: dict[str, Any]) -> dict[str, Any]:`  - Return a shallow-copied episode dict with ``propositions`` list attached.
- research.episode_agreement:attach_agreement  src/research/episode_agreement.py:278  `def attach_agreement(ep: dict[str, Any], *, ensure_propositions: bool = True) -> dict[str, Any]:`  - Shallow-copy episode with propositions (optional) and agreement_object attached.
- research.episode_propositions:proposition_by_claim  src/research/episode_propositions.py:454  `def proposition_by_claim(`
- research.episode_propositions:relation_to_census_class  src/research/episode_propositions.py:147  `def relation_to_census_class(relation: str, *, observation: str) -> str:`  - Map proposition relation → legacy census class for O11/O12 continuity.
- research.episode_agreement:verdict_to_layer_status  src/research/episode_agreement.py:303  `def verdict_to_layer_status(verdict: str) -> str:`  - Map Agreement verdict → phase2_chain_coherence AGREEMENT layer token.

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


============================== PACKET D-0599 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0599 (tier D) - root scripts.research.xauusd_episode_semantic_reconstruction:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _continuous_snapshot -> _engine_results [i] -> body_atr_like [i] -> _compose_narrative [i] -> _synthesize_missing_dimensions [i] -> _render_md [i]
- Called from: scripts.research.xauusd_episode_semantic_reconstruction:_reconstruct_one, scripts.research.xauusd_episode_semantic_reconstruction:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_episode_semantic_reconstruction:_continuous_snapshot  (scripts/research/xauusd_episode_semantic_reconstruction.py:307-317)
  307| def _continuous_snapshot(feat: dict[str, float]) -> dict[str, float]:
  308|     keys = [
  309|         "body_ratio", "candle_range", "atr", "rsi_14", "ema_spread", "momentum_score",
  310|         "trend_strength_z", "disp_strength", "retest_depth", "volume_ratio",
  311|         "macd_hist_raw", "liquidity_distance",
  312|     ]
  313|     out = {}
  314|     for k in keys:
  315|         if k in feat:
  316|             out[k] = float(feat[k])
  317|     return out

### scripts.research.xauusd_episode_semantic_reconstruction:_engine_results  (scripts/research/xauusd_episode_semantic_reconstruction.py:149-208)
  149| def _engine_results(feat: dict[str, float], direction: int, feature_cluster_similarity, eng_cfg: dict) -> dict:
  150|     """Build declared engine_results slots for ModelEvidenceBuilder (no fusion)."""
  151|     # CRT score — PLAN-002 requires explicit tuple weights
  152|     weights = eng_cfg.get("score_component_weights")
  153|     if isinstance(weights, dict):
  154|         weights = [
  155|             float(weights.get("structure", 0.35)),
  156|             float(weights.get("momentum", 0.25)),
  157|             float(weights.get("zone", 0.20)),
  158|             float(weights.get("volatility", 0.20)),
  159|         ]
  160|     if not weights:
  161|         weights = [0.35, 0.25, 0.20, 0.20]
  162|     # Map pipeline keys CRT score expects
  163|     feat_crt = dict(feat)
  164|     if "disp_strength" not in feat_crt and "displacement_atr_ratio" in feat_crt:
  165|         feat_crt["disp_strength"] = feat_crt["displacement_atr_ratio"]
  166|     crt = crt_compute("ep", feat_crt, {"score_component_weights": weights})
  167|     # Gaussian
  168|     g_eng = EmaMomentumKernel(eng_cfg if isinstance(eng_cfg, dict) else {})
  169|     try:
  170|         gauss = g_eng.compute(feat, direction="short" if direction < 0 else "long")
  171|     except Exception as exc:
  172|         gauss = {"score": 0.0, "reason": f"gaussian_error:{exc}"}
  173|     # RR
  174|     try:
  175|         rr = CandleCommitment(eng_cfg).compute(feat)
  176|     except Exception as exc:
  177|         rr = {"score": 0.0, "candle_polarity": 0.5, "reason": f"rr_error:{exc}", "semantic": "candle_structure_quality"}
  178|     if "candle_polarity" not in rr and "score" in rr:
  179|         rr = {**rr, "candle_polarity": rr["score"], "semantic": "candle_structure_quality"}
  180|     if "semantic" not in rr:
  181|         rr = {**rr, "semantic": "candle_structure_quality"}
  182|     # Zone
  183|     try:
  184|         zg = score_zone_cluster(
  185|             feat,
  186|             feature_cluster_similarity,
  187|             feature_cluster_similarity_cluster_threshold=float(eng_cfg.get("feature_cluster_similarity_cluster_threshold", 0.25)),
  188|             cluster_min_n=int((eng_cfg.get("feature_cluster_similarity") or {}).get("cluster_min_n", 1)),
  189|             cluster_spread_max=float((eng_cfg.get("feature_cluster_similarity") or {}).get("cluster_spread_max", 1.0)),
  190|             execution_mode=str(eng_cfg.get("feature_cluster_similarity_execution_mode", "normal")),
  191|         )
  192|         zone = {
  193|             "score": float(zg.get("score", 0.0)),
  194|             "passed": bool(zg.get("passed", False)),
  195|             "reason": "zone_scored",
  196|         }
  197|     except Exception as exc:
  198|         zone = {"score": 0.0, "passed": False, "reason": f"zone_error:{exc}"}
  199| 
  200|     # Normalize crt score field
  201|     if "score" not in crt and isinstance(crt, dict):
  202|         crt = {**crt, "score": float(crt.get("score", 0.0) or 0.0)}
  203|     return {
  204|         "crt": crt if isinstance(crt, dict) else {"score": 0.0, "reason": "crt_bad"},
  205|         "gaussian": gauss if isinstance(gauss, dict) else {"score": 0.0},
  206|         "feature_cluster_similarity": zone,
  207|         "rr": rr if isinstance(rr, dict) else {"score": 0.0, "candle_polarity": 0.5, "semantic": "candle_structure_quality"},
  208|     }

### scripts.research.xauusd_episode_semantic_reconstruction:_compose_narrative  (scripts/research/xauusd_episode_semantic_reconstruction.py:648-667)
  648| def _compose_narrative(out: dict) -> dict[str, str]:
  649|     m = out["market"]["narrative_seed"]
  650|     crt = out["crt"]["state"]
  651|     shape = (out.get("market_shape") or {}).get("label")
  652|     ctx = (out.get("market_context") or {}).get("describe") or ""
  653|     me = (out.get("model_evidence") or {}).get("describe") or ""
  654|     return {
  655|         "market_what_happened": m,
  656|         "canonical_representation": (
  657|             f"States: {out.get('feature_states')}; magnitude_states: {out.get('magnitude_states')}; "
  658|             f"continuous snapshot: "
  659|             f"{(out.get('canonical_features') or {}).get('continuous_snapshot')}"
  660|         ),
  661|         "crt_recognition": f"state={crt}; event={out['crt'].get('event')}; nearby={len(out['crt'].get('nearby_events') or [])}",
  662|         "market_shape": f"{shape}",
  663|         "market_context": ctx,
  664|         "model_testimony": me,
  665|         "agreement_summary": json.dumps(out.get("agreement"), default=str),
  666|         "unexplained_summary": " | ".join(out.get("unexplained") or []),
  667|     }

### scripts.research.xauusd_episode_semantic_reconstruction:_synthesize_missing_dimensions  (scripts/research/xauusd_episode_semantic_reconstruction.py:769-847)
  769| def _synthesize_missing_dimensions(recs: list[dict], encoder: FeatureStateEncoder) -> list[dict]:
  770|     """Genuine gaps from episode evidence — not new indicators."""
  771|     gaps: list[dict] = []
  772|     n_unnamed = sum(1 for r in recs if (r.get("market_shape") or {}).get("matched") is False)
  773|     n_range_vs_exp = sum(
  774|         1 for r in recs
  775|         if r.get("kind") == "large_body_expansion" and (r.get("crt") or {}).get("state") == "RANGE"
  776|     )
  777|     n_err = sum(1 for r in recs if r.get("errors"))
  778|     n_x = sum(1 for r in recs if (r.get("market_context") or {}).get("x_markers"))
  779| 
  780|     n_mag = sum(1 for r in recs if r.get("magnitude_states"))
  781|     gaps.append({
  782|         "dimension": "CONTINUOUS_FEATURE_SEMANTICS",
  783|         "evidence": (
  784|             f"{len(encoder.continuous_features)}/39 canonical features still continuous on the vector; "
  785|             f"Phase 2A magnitude twins present on {n_mag}/{len(recs)} episodes "
  786|             f"(body_commitment/atr_magnitude/momentum_magnitude — shadow FM-071/072/073)"
  787|         ),
  788|         "examples": list(encoder.continuous_features)[:15],
  789|         "why_missing": "Most continuous features remain unbanded; O6/O7/O18 now have non-vector "
  790|                        "magnitude states, but residual continuous dimensions still lack twins.",
  791|         "not_a_new_indicator": True,
  792|     })
  793|     if n_unnamed:
  794|         gaps.append({
  795|             "dimension": "NAMED_SHAPE_COVERAGE",
  796|             "evidence": f"{n_unnamed}/{len(recs)} episodes had UNNAMED fine shape ids",
  797|             "why_missing": "Fine context hashes recur but coarse predicates in market_shapes.yaml "
  798|                            "do not name these episodes — structure without vocabulary.",
  799|             "not_a_new_indicator": True,
  800|         })
  801|     if n_range_vs_exp:
  802|         gaps.append({
  803|             "dimension": "CRT_STATE_VS_PRICE_EXPANSION",
  804|             "evidence": f"{n_range_vs_exp} large-body episodes with CRT state still RANGE",
  805|             "why_missing": "Price printed expansion morphology; CRT story stayed in RANGE. "
  806|                            "Missing semantic link: 'expansion event' as market fact independent of state machine.",
  807|             "not_a_new_indicator": True,
  808|         })
  809|     gaps.append({
  810|         "dimension": "WICK_AND_PRICE_POSITION_SEMANTICS",
  811|         "evidence": "Pipeline may compute upper/lower wick; 39-dim + states do not treat them as first-class states",
  812|         "why_missing": "Rejection/absorption (wick) vs commitment (body) is visible on OHLC but not a Layer-2 dimension.",
  813|         "not_a_new_indicator": True,
  814|     })
  815|     gaps.append({
  816|         "dimension": "PARTICIPATION_VS_EXPANSION",
  817|         "evidence": "volume_spike often 0 on large-body bars; volume is continuous/uninterpreted",
  818|         "why_missing": "Who participated (intensity) is not bound to expansion episodes in the semantic stack.",
  819|         "not_a_new_indicator": True,
  820|     })
  821|     gaps.append({
  822|         "dimension": "MODEL_TESTIMONY_VS_STORY_ALIGNMENT",
  823|         "evidence": "Scores are quality semantics (structure/neighbourhood/polarity) not 'this CRT chapter is valid'",
  824|         "why_missing": "No declared cross-layer link between CRT state chapter and model evidence questions.",
  825|         "not_a_new_indicator": True,
  826|     })
  827|     gaps.append({
  828|         "dimension": "TEMPORAL_CAUSALITY_OF_EPISODES",
  829|         "evidence": "session/hour labeled but episode selection does not get a 'why now' semantic object",
  830|         "why_missing": "Time is a feature state, not an episode-level causal context (schedule/regime chapter).",
  831|         "not_a_new_indicator": True,
  832|     })
  833|     if n_x:
  834|         gaps.append({
  835|             "dimension": "STATE_DOMAIN_DRIFT",
  836|             "evidence": f"{n_x} episodes carried X_ markers",
  837|             "why_missing": "Declared state domains disagree with realized feature values — semantics incomplete or mis-scaled.",
  838|             "not_a_new_indicator": True,
  839|         })
  840|     if n_err:
  841|         gaps.append({
  842|             "dimension": "LAYER_COVERAGE_FAILURES",
  843|             "evidence": f"{n_err} episodes had layer errors (features/evidence)",
  844|             "why_missing": "Some meaningful bars never receive full semantic stack (warmup, registry gaps).",
  845|             "not_a_new_indicator": True,
  846|         })
  847|     return gaps

### scripts.research.xauusd_episode_semantic_reconstruction:_render_md  (scripts/research/xauusd_episode_semantic_reconstruction.py:850-948)
  850| def _render_md(payload: dict) -> str:
  851|     lines = [
  852|         "# XAUUSD episode semantic reconstruction",
  853|         "",
  854|         f"**Generated:** {payload['generated_utc']}",
  855|         f"**Corpus:** `{payload['corpus']['path']}` ({payload['corpus']['n_bars']} bars)",
  856|         f"**Window:** {payload['corpus']['start']} → {payload['corpus']['end']}",
  857|         f"**ACTIVE_VERSION:** `{payload['active_version']}`",
  858|         "",
  859|         "Surfaces: " + ", ".join(f"`{s}`" for s in payload["surfaces_used"]),
  860|         "",
  861|         "Explicitly excluded: " + ", ".join(f"`{s}`" for s in payload["explicitly_not_used"]),
  862|         "",
  863|         "---",
  864|         "",
  865|         "## Missing semantic dimensions (cross-episode)",
  866|         "",
  867|     ]
  868|     for g in payload["missing_semantic_dimensions"]:
  869|         lines += [
  870|             f"### {g['dimension']}",
  871|             "",
  872|             f"- **Evidence:** {g['evidence']}",
  873|             f"- **Why missing:** {g['why_missing']}",
  874|             f"- **New indicator?** {not g.get('not_a_new_indicator', True)} (must stay dimension/ontology, not a formula hunt)",
  875|             "",
  876|         ]
  877|     lines += ["---", "", "## Episodes", ""]
  878|     for ep in payload["episodes"]:
  879|         lines += [
  880|             f"### {ep['episode_id']} ({ep['kind']})",
  881|             "",
  882|             f"**Why selected:** {ep['why_selected']}",
  883|             "",
  884|             f"**Market:** {ep['market']['narrative_seed']}",
  885|             "",
  886|             f"**CRT:** state=`{(ep.get('crt') or {}).get('state')}` event=`{(ep.get('crt') or {}).get('event')}`",
  887|             "",
  888|         ]
  889|         if ep.get("magnitude_states"):
  890|             lines.append(f"**Magnitude states (Phase 2A):** `{ep['magnitude_states']}`")
  891|             lines.append("")
  892|         if ep.get("propositions"):
  893|             lines.append("**Propositions (Phase 2B):**")
  894|             for p in ep["propositions"]:
  895|                 lines.append(
  896|                     f"- `{p.get('proposition_id')}` {p.get('claim_kind')} → "
  897|                     f"**{p.get('relation')}** — {(p.get('surfaces') or {}).get('adjudication_note')}"
  898|                 )
  899|             lines.append("")
  900|         if ep.get("agreement_object"):
  901|             ao = ep["agreement_object"]
  902|             lines.append(
  903|                 f"**Agreement (Phase 2C O14):** verdict=**{ao.get('verdict')}** "
  904|                 f"policy=`{ao.get('policy_version')}`"
  905|             )
  906|             lines.append("")
  907|             lines.append(ao.get("episode_interpretation") or "")
  908|             lines.append("")
  909|         if ep.get("market_shape"):
  910|             lines.append(f"**Shape:** `{ep['market_shape'].get('label')}` family=`{ep['market_shape'].get('family')}`")
  911|             lines.append("")
  912|         if ep.get("market_context"):
  913|             lines.append("**Context:**")
  914|             lines.append("```")
  915|             lines.append(ep["market_context"].get("describe") or "")
  916|             lines.append("```")
  917|             lines.append("")
  918|         if ep.get("model_evidence"):
  919|             lines.append("**Model testimony:**")
  920|             lines.append("```")
  921|             lines.append(ep["model_evidence"].get("describe") or "")
  922|             lines.append("```")
  923|             lines.append("")
  924|         if ep.get("agreement"):
  925|             lines.append(f"**Agreement:** {json.dumps(ep['agreement'], default=str)}")
  926|             lines.append("")
  927|         if ep.get("unexplained"):
  928|             lines.append("**Unexplained (episode-local):**")
  929|             for u in ep["unexplained"]:
  930|                 lines.append(f"- {u}")
  931|             lines.append("")
  932|         if ep.get("errors"):
  933|             lines.append(f"**Errors:** {ep['errors']}")
  934|             lines.append("")
  935|         lines.append("---")
  936|         lines.append("")
  937|     lines += [
  938|         "## Method notes",
  939|         "",
  940|         "- Episode selection uses CRT events + large body/range days + long EXPANSION dwells — all from existing runtime.",
  941|         "- Continuous features are reported as measured values; only ontology-declared states enter Layer-2/4/5.",
  942|         "- Model evidence is testimony with declared semantics; no fusion arithmetic.",
  943|         "- CPR intentionally not used.",
  944|         "",
  945|         "`PRODUCTION_BEHAVIOR_CHANGED=NO`",
  946|         "",
  947|     ]
  948|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`
- engines.zone_cluster_score:score_zone_cluster  src/engines/zone_cluster_score.py:26  `def score_zone_cluster(`  - Score one feature dict against a loaded BitNetZoneGate.
TRIVIAL (omitted, <= 4 lines): body_atr_like

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET D-0612 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0612 (tier D) - root scripts.research.zone_x_o4_gap_study:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> parse_args -> load_ohlcv -> wilder_atr -> contiguity_mask -> bar_gap_census -> _stats -> window_admissible
- Called from: scripts.research.zone_x_o4_gap_study:first_passage_stop_events, scripts.research.zone_x_o4_gap_study:summarize_events

CODE (only these functions are under review; STUBS are context only)
### scripts.research.zone_x_o4_gap_study:main  (scripts/research/zone_x_o4_gap_study.py:510-677)
  510| def main() -> int:
  511|     args = parse_args()
  512|     csv_path = Path(args.csv)
  513|     out_dir = Path(args.out_dir)
  514|     out_dir.mkdir(parents=True, exist_ok=True)
  515| 
  516|     df = load_ohlcv(csv_path)
  517|     ts = df["timestamp"].to_numpy()
  518|     o = df["open"].to_numpy(dtype=float)
  519|     h = df["high"].to_numpy(dtype=float)
  520|     l = df["low"].to_numpy(dtype=float)
  521|     c = df["close"].to_numpy(dtype=float)
  522|     atr = wilder_atr(h, l, c, ATR_PERIOD)
  523|     contig = contiguity_mask(ts)
  524| 
  525|     # split masks on anchor bar timestamp
  526|     gen_lo = pd.Timestamp(GEN_START, tz="UTC")
  527|     test_lo = pd.Timestamp(TEST_START, tz="UTC")
  528|     test_hi = pd.Timestamp(TEST_END, tz="UTC") + pd.Timedelta(days=1)  # inclusive calendar end
  529| 
  530|     def split_of_anchor(a_idx: int) -> Optional[str]:
  531|         tsa = pd.Timestamp(ts[a_idx])
  532|         if tsa < gen_lo:
  533|             return None
  534|         if tsa < test_lo:
  535|             return "generation"
  536|         if tsa <= pd.Timestamp(TEST_END, tz="UTC") + pd.Timedelta(hours=23, minutes=45):
  537|             return "test"
  538|         return None
  539| 
  540|     # bar gap census per split (by bar timestamp)
  541|     def mask_split(name: str) -> np.ndarray:
  542|         tss = pd.to_datetime(df["timestamp"], utc=True)
  543|         if name == "generation":
  544|             return ((tss >= gen_lo) & (tss < test_lo)).to_numpy()
  545|         if name == "test":
  546|             return ((tss >= test_lo) & (tss <= pd.Timestamp(TEST_END, tz="UTC") + pd.Timedelta(hours=23, minutes=45))).to_numpy()
  547|         return np.ones(len(df), dtype=bool)
  548| 
  549|     gap_census = {}
  550|     for name in ("generation", "test", "full"):
  551|         gap_census[name] = bar_gap_census(o, c, atr, contig, mask_split(name))
  552| 
  553|     # also overall open==prev_close rate as in v0.8
  554|     eq = 0
  555|     n_pair = 0
  556|     for i in range(1, len(c)):
  557|         if not contig[i]:
  558|             continue
  559|         n_pair += 1
  560|         if abs(o[i] - c[i - 1]) <= EPS_GAP_USD:
  561|             eq += 1
  562|     open_eq_rate = eq / n_pair if n_pair else None
  563| 
  564|     events: list[StopEvent] = []
  565|     n_windows = {"generation": 0, "test": 0}
  566|     n_admissible = {"generation": 0, "test": 0}
  567| 
  568|     max_t = len(c) - (L + H)
  569|     for t in range(0, max_t + 1):
  570|         a_idx = t + L - 1
  571|         split = split_of_anchor(a_idx)
  572|         if split is None:
  573|             continue
  574|         n_windows[split] += 1
  575|         if not window_admissible(contig, t):
  576|             continue
  577|         if not np.isfinite(atr[a_idx]) or atr[a_idx] <= 0:
  578|             continue
  579|         n_admissible[split] += 1
  580|         events.extend(first_passage_stop_events(o, h, l, c, atr, contig, ts, t, split))
  581| 
  582|     stop_summaries = {
  583|         "generation": summarize_events([e for e in events if e.split == "generation"], "generation"),
  584|         "test": summarize_events([e for e in events if e.split == "test"], "test"),
  585|         "pooled": summarize_events(events, "pooled"),
  586|     }
  587|     economic_aside = {k: pstar_sensitivity(v) for k, v in stop_summaries.items()}
  588| 
  589|     # interpretation (deterministic from numbers)
  590|     gen = stop_summaries["generation"]
  591|     test = stop_summaries["test"]
  592|     g_rate = gap_census["full"].get("gap_rate")
  593|     g_atr_p99 = gap_census["full"].get("gap_atr", {}).get("p99")
  594|     if gen.get("n_stop_events", 0):
  595|         interp = (
  596|             f"**Structural point:** v0.8 admissibility requires 15-minute contiguity across the "
  597|             f"L+h window, so weekend / session-break gaps never appear inside a valid forward path. "
  598|             f"Only *intraday micro-gaps* (open≠prev_close on contiguous bars) can produce gap-through. "
  599|             f"Full-corpus contig gap rate={g_rate:.3f} (open==prev_close={open_eq_rate:.3f}); "
  600|             f"v0.8 cited ~71% open==prev_close / ~29% gap — this corpus measures a higher micro-gap "
  601|             f"rate but tiny size (full |gap|/ATR p99={g_atr_p99}). "
  602|             f"Generation: n_stop={gen['n_stop_events']}, P(gap_through)={gen['P_gap_affects_stop']:.4f} "
  603|             f"(n={gen['gap_through'].get('n', 0)}), E[realized_m/m]={gen['E_realized_m_over_m']:.4f}. "
  604|             f"Test: P(gap_through)={test.get('P_gap_affects_stop', float('nan')):.4f} "
  605|             f"(n={test.get('gap_through', {}).get('n', 0)}), "
  606|             f"conditional mean realized_m on gap-through="
  607|             f"{test.get('gap_through', {}).get('realized_m', {}).get('mean', float('nan')):.3f}. "
  608|             f"**Conclusion:** average stop gap-penalty is ~0 at m=1.0; gap-through is rare "
  609|             f"(≪0.1% of stops) but fat-tailed when it occurs. O-4 does not justify changing "
  610|             f"nominal m or design c=0.055; residual stop risk remains in broker/live slip (O-1), "
  611|             f"not in OHLC gap-through under the admissibility filter."
  612|         )
  613|     else:
  614|         interp = "No generation stop events; check data/admissibility."
  615| 
  616|     payload = {
  617|         "title": "ZONE-X O-4 descriptive gap penalty",
  618|         "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
  619|         "authority": "RESEARCH_ONLY_DESCRIPTIVE",
  620|         "path": "a_stop",
  621|         "decision_ref": "ZONE-X-DECISION-2026-08-06.md",
  622|         "spec_ref": "ZONE-X-SPEC-v0.8.md O-4 / §5.3",
  623|         "csv": str(csv_path).replace("\\", "/"),
  624|         "csv_sha256": _sha256(csv_path),
  625|         "constants": {
  626|             "L": L, "H": H, "K": K, "M_NOM": M_NOM, "ATR_PERIOD": ATR_PERIOD,
  627|             "GEN": [GEN_START, TEST_START], "TEST": [TEST_START, TEST_END],
  628|         },
  629|         "n_bars": int(len(df)),
  630|         "open_eq_prev_close_rate_contig": open_eq_rate,
  631|         "gap_rate_contig": (1.0 - open_eq_rate) if open_eq_rate is not None else None,
  632|         "n_windows": n_windows,
  633|         "n_admissible": n_admissible,
  634|         "gap_census": gap_census,
  635|         "stop_summaries": stop_summaries,
  636|         "economic_aside": economic_aside,
  637|         "interpretation": interp,
  638|         "fill_model": "gap_through_at_open_else_barrier_stop_first",
  639|     }
  640| 
  641|     # write JSON
  642|     json_path = out_dir / "zone_x_o4_gap_study_LATEST.json"
  643|     json_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
  644|     ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  645|     (out_dir / f"zone_x_o4_gap_study_{ts_tag}.json").write_text(
  646|         json.dumps(payload, indent=2, default=str), encoding="utf-8"
  647|     )
  648| 
  649|     # sample CSV
  650|     sample = events[: max(0, args.sample_rows)]
  651|     # prefer including all gap_through
  652|     gt_events = [e for e in events if e.gap_through]
  653|     rest = [e for e in events if not e.gap_through]
  654|     sample = (gt_events + rest)[: args.sample_rows]
  655|     if sample:
  656|         pd.DataFrame([asdict(e) for e in sample]).to_csv(
  657|             out_dir / "stop_events_sample_LATEST.csv", index=False
  658|         )
  659| 
  660|     md = render_md(payload)
  661|     (out_dir / "ZONE_X_O4_GAP_STUDY.md").write_text(md, encoding="utf-8")
  662| 
  663|     print("--- ZONE-X O-4 GAP STUDY ---")
  664|     print(f"bars={len(df)} open==prev_close(contig)={open_eq_rate}")
  665|     print(f"admissible windows gen={n_admissible['generation']} test={n_admissible['test']}")
  666|     for name in ("generation", "test", "pooled"):
  667|         s = stop_summaries[name]
  668|         if s.get("n_stop_events", 0) == 0:
  669|             print(f"{name}: no stops")
  670|             continue
  671|         print(
  672|             f"{name}: n_stop={s['n_stop_events']} P_gap_thru={s['P_gap_affects_stop']:.4f} "
  673|             f"E[rm]={s['mean_realized_m']:.4f} E[rm/m]={s['E_realized_m_over_m']:.4f} "
  674|             f"p90={s['p90_realized_m']:.4f}"
  675|         )
  676|     print(f"report: {out_dir / 'ZONE_X_O4_GAP_STUDY.md'}")
  677|     return 0

### scripts.research.zone_x_o4_gap_study:parse_args  (scripts/research/zone_x_o4_gap_study.py:499-507)
  499| def parse_args() -> argparse.Namespace:
  500|     p = argparse.ArgumentParser(description=__doc__)
  501|     p.add_argument("--csv", default=str(ROOT / "data" / "mt5" / "XAUUSD_M15.csv"))
  502|     p.add_argument(
  503|         "--out-dir",
  504|         default=str(ROOT / "results" / "research" / "zone_x_o4_gap_study"),
  505|     )
  506|     p.add_argument("--sample-rows", type=int, default=5000, help="cap CSV sample of stop events")
  507|     return p.parse_args()

### scripts.research.zone_x_o4_gap_study:load_ohlcv  (scripts/research/zone_x_o4_gap_study.py:106-123)
  106| def load_ohlcv(path: Path) -> pd.DataFrame:
  107|     df = pd.read_csv(path)
  108|     need = {"timestamp", "open", "high", "low", "close"}
  109|     missing = need - {c.lower() for c in df.columns}
  110|     if missing:
  111|         # case-sensitive check
  112|         cols = {c.lower(): c for c in df.columns}
  113|         for m in list(need):
  114|             if m not in cols:
  115|                 raise ValueError(f"missing column {m} in {path}")
  116|         df = df.rename(columns={cols[k]: k for k in need})
  117|     else:
  118|         df = df.rename(columns={c: c.lower() for c in df.columns})
  119|     df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
  120|     df = df.sort_values("timestamp").reset_index(drop=True)
  121|     for c in ("open", "high", "low", "close"):
  122|         df[c] = df[c].astype(float)
  123|     return df

### scripts.research.zone_x_o4_gap_study:wilder_atr  (scripts/research/zone_x_o4_gap_study.py:89-103)
   89| def wilder_atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
   90|     """Wilder ATR; first TR uses high-low only (no prev close)."""
   91|     n = len(close)
   92|     tr = np.empty(n, dtype=float)
   93|     tr[0] = high[0] - low[0]
   94|     for i in range(1, n):
   95|         tr[i] = max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
   96|     atr = np.full(n, np.nan, dtype=float)
   97|     if n < period:
   98|         return atr
   99|     atr[period - 1] = tr[:period].mean()
  100|     alpha = 1.0 / period
  101|     for i in range(period, n):
  102|         atr[i] = atr[i - 1] + alpha * (tr[i] - atr[i - 1])
  103|     return atr

### scripts.research.zone_x_o4_gap_study:contiguity_mask  (scripts/research/zone_x_o4_gap_study.py:126-133)
  126| def contiguity_mask(ts: np.ndarray) -> np.ndarray:
  127|     """bar i is contiguous with i-1 if delta == 15min (or first bar)."""
  128|     n = len(ts)
  129|     ok = np.ones(n, dtype=bool)
  130|     for i in range(1, n):
  131|         dt = (ts[i] - ts[i - 1]) / np.timedelta64(1, "s")
  132|         ok[i] = abs(dt - STEP_SECONDS) < 1.0
  133|     return ok

### scripts.research.zone_x_o4_gap_study:bar_gap_census  (scripts/research/zone_x_o4_gap_study.py:310-348)
  310| def bar_gap_census(
  311|     o: np.ndarray,
  312|     c: np.ndarray,
  313|     atr: np.ndarray,
  314|     contig: np.ndarray,
  315|     bar_mask: Optional[np.ndarray] = None,
  316| ) -> dict[str, Any]:
  317|     """Population gap structure (contiguous bar pairs with valid ATR).
  318| 
  319|     `bar_mask[i]` selects whether bar *i* (the open side of the step) is in-split.
  320|     Contiguity is always evaluated on the full series (session breaks stay session breaks).
  321|     """
  322|     n = len(c)
  323|     if bar_mask is None:
  324|         bar_mask = np.ones(n, dtype=bool)
  325|     gaps = []
  326|     gaps_atr = []
  327|     n_contig = 0
  328|     for i in range(1, n):
  329|         if not bar_mask[i]:
  330|             continue
  331|         if not contig[i]:
  332|             continue
  333|         n_contig += 1
  334|         if not np.isfinite(atr[i]) or atr[i] <= 0:
  335|             continue
  336|         g = float(o[i] - c[i - 1])
  337|         if abs(g) > EPS_GAP_USD:
  338|             gaps.append(g)
  339|             gaps_atr.append(g / float(atr[i]))
  340|     n_gap = len(gaps)
  341|     return {
  342|         "n_contig_steps": n_contig,
  343|         "n_gap_bars": n_gap,
  344|         "gap_rate": float(n_gap / n_contig) if n_contig else None,
  345|         "gap_usd": _stats(np.array(gaps)) if gaps else {"n": 0},
  346|         "gap_atr": _stats(np.abs(np.array(gaps_atr))) if gaps_atr else {"n": 0},
  347|         "gap_atr_signed": _stats(np.array(gaps_atr)) if gaps_atr else {"n": 0},
  348|     }

### scripts.research.zone_x_o4_gap_study:_stats  (scripts/research/zone_x_o4_gap_study.py:72-86)
   72| def _stats(xs: np.ndarray) -> dict[str, Any]:
   73|     a = np.asarray(xs, dtype=float)
   74|     a = a[np.isfinite(a)]
   75|     if a.size == 0:
   76|         return {"n": 0}
   77|     return {
   78|         "n": int(a.size),
   79|         "mean": float(a.mean()),
   80|         "p50": float(np.median(a)),
   81|         "p10": float(np.percentile(a, 10)),
   82|         "p90": float(np.percentile(a, 90)),
   83|         "p99": float(np.percentile(a, 99)),
   84|         "min": float(a.min()),
   85|         "max": float(a.max()),
   86|     }

### scripts.research.zone_x_o4_gap_study:window_admissible  (scripts/research/zone_x_o4_gap_study.py:136-143)
  136| def window_admissible(contig: np.ndarray, t: int) -> bool:
  137|     """All L obs + H forward bars mutually contiguous, incl. boundary t+L-1 → t+L."""
  138|     # bars involved: [t, t+L+H-1] need consecutive steps between each pair
  139|     end = t + L + H - 1
  140|     if end >= len(contig):
  141|         return False
  142|     # contig[i] means i is contiguous with i-1; for span [t..end] need contig[t+1..end]
  143|     return bool(np.all(contig[t + 1 : end + 1]))
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.zone_x_o4_gap_study:first_passage_stop_events  scripts/research/zone_x_o4_gap_study.py:164  `def first_passage_stop_events(`  - For one admissible anchor index t (window starts at t, anchor at t+L-1).
- scripts.research.zone_x_o4_gap_study:summarize_events  scripts/research/zone_x_o4_gap_study.py:266  `def summarize_events(events: list[StopEvent], label: str) -> dict[str, Any]:`
- scripts.research.zone_x_o4_gap_study:pstar_sensitivity  scripts/research/zone_x_o4_gap_study.py:351  `def pstar_sensitivity(summary: dict[str, Any]) -> dict[str, Any]:`  - How much does mean excess stop worsen the directional p* under design c?
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- scripts.research.zone_x_o4_gap_study:render_md  scripts/research/zone_x_o4_gap_study.py:375  `def render_md(payload: dict[str, Any]) -> str:`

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


============================== PACKET D-0642 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0642 (tier D) - root scripts.update_config_hash:update_hash
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): update_hash -> check_hash [i] -> compute_hash
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.update_config_hash:update_hash  (scripts/update_config_hash.py:24-37)
   24| def update_hash(config_path: Path, dry_run: bool = False) -> bool:
   25|     new_hash, data = compute_hash(config_path)
   26|     old_hash = data.get("config_hash")
   27|     if old_hash == new_hash:
   28|         print(f"✅ Hash already correct: {new_hash}")
   29|         return True
   30|     if dry_run:
   31|         print(f"Would update from {old_hash} to {new_hash}")
   32|         return False
   33|     data["config_hash"] = new_hash
   34|     with open(config_path, "w", encoding="utf-8") as f:
   35|         json.dump(data, f, indent=2)
   36|     print(f"✅ Hash updated from {old_hash} to {new_hash}")
   37|     return True

### scripts.update_config_hash:check_hash  (scripts/update_config_hash.py:39-46)
   39| def check_hash(config_path: Path) -> bool:
   40|     new_hash, data = compute_hash(config_path)
   41|     old_hash = data.get("config_hash")
   42|     if old_hash == new_hash:
   43|         print(f"✅ Hash matches: {old_hash}")
   44|         return True
   45|     print(f"❌ Hash mismatch: stored={old_hash}, computed={new_hash}")
   46|     return False

### scripts.update_config_hash:compute_hash  (scripts/update_config_hash.py:16-22)
   16| def compute_hash(config_path: Path) -> tuple[str, dict]:
   17|     with open(config_path, encoding="utf-8") as f:
   18|         data = json.load(f)
   19|     params = data.get("params", {})
   20|     canonical = json.dumps(params, sort_keys=True)
   21|     new_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
   22|     return new_hash, data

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


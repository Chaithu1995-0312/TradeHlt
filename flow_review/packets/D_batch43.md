EPIC-86 TIER D batch 43 (wave D1): 7 flows, ~1338 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0427 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0427 (tier D) - root scripts.research.diagnose_zone_inertness:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _selfcheck -> _InjectZoneChannels.__init__ -> _cells -> _phase2_distribution
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.diagnose_zone_inertness:main  (scripts/research/diagnose_zone_inertness.py:228-367)
  228| def main(argv: list[str] | None = None) -> int:
  229|     p = argparse.ArgumentParser(prog="diagnose_zone_inertness",
  230|                                 description="Diagnose WHY the zone cluster is inert (mechanism behind F-036).")
  231|     p.add_argument("--instruments", nargs="*", default=MAJORS)
  232|     p.add_argument("--out", default="results/research/zone_inertness")
  233|     p.add_argument("--no-phase2", action="store_true")
  234|     p.add_argument("--no-selfcheck", action="store_true")
  235|     args = p.parse_args(argv)
  236| 
  237|     os.environ["RESEARCH_SPINE_CONFIG"] = SPINE_CONFIG
  238|     logging.getLogger("CRT").setLevel(logging.ERROR)
  239|     logging.getLogger("ENGINE_RUNNER").setLevel(logging.ERROR)
  240|     logging.getLogger("ZONE_GATE").setLevel(logging.ERROR)
  241| 
  242|     spine_block = json.loads(Path(SPINE_CONFIG).read_text(encoding="utf-8")).get("spine", {})
  243|     version = spine_block.get("prod_version") or qz._bt.PROD_VERSION
  244|     instruments = [i for i in args.instruments if (Path("data") / f"{i}_M15.csv").exists()]
  245|     if not instruments:
  246|         raise SystemExit(f"no data CSVs for {args.instruments}")
  247| 
  248|     out_dir = Path(args.out)
  249|     out_dir.mkdir(parents=True, exist_ok=True)
  250|     spine_root = out_dir / "_spine"
  251| 
  252|     # ── self-check ────────────────────────────────────────────────────────────
  253|     selfcheck = None
  254|     if not args.no_selfcheck:
  255|         safe_print("self-check (injection neutral at defaults)…")
  256|         selfcheck = _selfcheck(version, spine_root, instruments[0])
  257|         safe_print(f"  {selfcheck['instrument']}: byte_identical={selfcheck['byte_identical']}")
  258|         if not selfcheck["byte_identical"]:
  259|             raise SystemExit("self-check FAILED — get_prod_section wrap not neutral at defaults. STOP.")
  260| 
  261|     # ── ablation sweep ─────────────────────────────────────────────────────────
  262|     cells = _cells()
  263|     safe_print(f"\nAblation: {len(cells)} cells × {len(instruments)} instruments "
  264|                f"(baseline weight={DEF_WEIGHT} threshold={DEF_THRESH})\n")
  265|     cell_results: dict[str, dict] = {}
  266|     baseline_sha: dict[str, str] = {}
  267|     baseline_l1: dict[str, dict] = {}
  268|     any_change = False
  269| 
  270|     for cell in cells:
  271|         cid = cell["id"]
  272|         safe_print(f"[cell {cid}] channel={cell['channel']} "
  273|                    f"weight_feature_cluster_similarity={cell['weight']} feature_cluster_similarity_cluster_threshold={cell['threshold']}")
  274|         l1_by, entries_by, sha_by, changed_by = {}, {}, {}, {}
  275|         with _InjectZoneChannels(cell["weight"], cell["threshold"]):
  276|             for inst in instruments:
  277|                 try:
  278|                     l1, entries, sha = qz._run_spine_once(inst, version, spine_root / cid / inst)
  279|                     l1_by[inst], entries_by[inst], sha_by[inst] = l1, entries, sha
  280|                     changed = bool(cell["channel"] != "baseline" and baseline_sha.get(inst)
  281|                                    and sha != baseline_sha[inst])
  282|                     changed_by[inst] = changed
  283|                     any_change = any_change or changed
  284|                     flag = "  CHANGED" if changed else ""
  285|                     safe_print(f"    {inst}: trades={l1['approved_trades']} "
  286|                                f"E_r={l1['expectancy_r']:+.4f} entries={len(entries)} "
  287|                                f"sha={sha[:10]}{flag}")
  288|                 except Exception as e:                                       # noqa: BLE001
  289|                     safe_print(f"    {inst}: ERROR {e}")
  290|                     l1_by[inst] = {"error": str(e)}
  291| 
  292|         if cell["channel"] == "baseline":
  293|             baseline_sha = dict(sha_by)
  294|             baseline_l1 = dict(l1_by)
  295| 
  296|         # M4 only on cells that changed at least one instrument's entry set.
  297|         changed_insts = [i for i in instruments if changed_by.get(i)]
  298|         m4 = qz._m4_for_cell({i: entries_by[i] for i in changed_insts}, changed_insts) if changed_insts else {}
  299| 
  300|         cell_results[cid] = {
  301|             "cell": cell,
  302|             "layer1_g001": l1_by,
  303|             "entry_counts": {i: len(entries_by.get(i, {})) for i in instruments},
  304|             "trades_sha": sha_by,
  305|             "entries_changed_vs_baseline": changed_by,
  306|             "delta_expectancy_r_vs_baseline": {
  307|                 i: round(l1_by[i]["expectancy_r"] - baseline_l1[i]["expectancy_r"], 6)
  308|                 for i in instruments
  309|                 if i in baseline_l1 and "error" not in l1_by.get(i, {})
  310|                 and "error" not in baseline_l1.get(i, {})
  311|             },
  312|             "layer2_m4_on_change": m4,
  313|         }
  314| 
  315|     # ── Phase 2 distribution ────────────────────────────────────────────────────
  316|     phase2 = None
  317|     if not args.no_phase2:
  318|         safe_print("\nPhase 2 — baseline debug_mode audit distribution (BNB)…")
  319|         try:
  320|             phase2 = _phase2_distribution(version, spine_root, instruments[0])
  321|             z = phase2["zone_score_all"]
  322|             safe_print(f"  audit_bars={phase2['audit_bars']} zone_score mean={z.get('mean')} "
  323|                        f"median={z.get('median')} ; %≥0.25={phase2['pct_bars_zone_ge_0p25']} ; "
  324|                        f"zone strongest-engine {phase2['zone_strongest_engine_pct']:.0%}")
  325|         except Exception as e:                                               # noqa: BLE001
  326|             safe_print(f"  Phase 2 ERROR: {e}")
  327|             phase2 = {"error": str(e)}
  328| 
  329|     # ── verdict ─────────────────────────────────────────────────────────────────
  330|     verdict = ("ZONE_NON_PIVOTAL (entries byte-identical across both channels → zone never flips a "
  331|                "live decision; default stays)" if not any_change
  332|                else "ENTRY_SET_CHANGED — at least one cell moved entries; see layer2_m4_on_change")
  333| 
  334|     rc = ResearchConfig.from_file(SPINE_CONFIG)
  335|     body = {
  336|         "experiment": "zone_inertness_mechanism",
  337|         "explains_finding": "F-036",
  338|         "baseline": {"weight_feature_cluster_similarity": DEF_WEIGHT, "feature_cluster_similarity_cluster_threshold": DEF_THRESH},
  339|         "score_channel_weights": SCORE_WEIGHTS,
  340|         "direction_channel_thresholds": DIR_THRESHOLDS,
  341|         "instruments": instruments,
  342|         "prod_version": version,
  343|         "qualification_version": QUALIFICATION_VERSION,
  344|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  345|         "bh_method_version": BH_METHOD_VERSION,
  346|         "spine_config_sha256": rc.sha256(),
  347|         **provenance_block(rc.exit_model, rc.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  348|         "selfcheck": selfcheck,
  349|         "any_entry_change": any_change,
  350|         "verdict": verdict,
  351|         "cells": cell_results,
  352|         "phase2_distribution": phase2,
  353|     }
  354|     body_json = json.dumps(body, sort_keys=True, indent=2)
  355|     body_sha = hashlib.sha256(body_json.encode("utf-8")).hexdigest()
  356|     (out_dir / "zone_inertness.json").write_text(body_json, encoding="utf-8")
  357|     (out_dir / "zone_inertness_manifest.json").write_text(json.dumps({
  358|         "generated_at": datetime.now(timezone.utc).isoformat(),
  359|         "git_commit": qz._git_commit(),
  360|         "body_sha256": body_sha,
  361|         "spine_config_sha256": rc.sha256(),
  362|     }, sort_keys=True, indent=2), encoding="utf-8")
  363| 
  364|     safe_print(f"\nVERDICT: {verdict}")
  365|     safe_print(f"body_sha256={body_sha}")
  366|     safe_print(f"-> {out_dir / 'zone_inertness.json'}")
  367|     return 0

### scripts.research.diagnose_zone_inertness:_selfcheck  (scripts/research/diagnose_zone_inertness.py:146-151)
  146| def _selfcheck(version: str, root: Path, instrument: str) -> dict:
  147|     _, _, sha_un = qz._run_spine_once(instrument, version, root / "_selfcheck_unpatched")
  148|     with _InjectZoneChannels(DEF_WEIGHT, DEF_THRESH):
  149|         _, _, sha_pa = qz._run_spine_once(instrument, version, root / "_selfcheck_patched")
  150|     return {"instrument": instrument, "unpatched_sha": sha_un, "patched_default_sha": sha_pa,
  151|             "byte_identical": bool(sha_un) and sha_un == sha_pa}

### scripts.research.diagnose_zone_inertness:_cells  (scripts/research/diagnose_zone_inertness.py:126-140)
  126| def _cells() -> list[dict]:
  127|     """Baseline first (ΔG001 + sha reference), then the score & direction channel cells."""
  128|     cells = [{"id": "baseline_w0p2_t0p25", "channel": "baseline",
  129|               "weight": DEF_WEIGHT, "threshold": DEF_THRESH}]
  130|     for w in SCORE_WEIGHTS:
  131|         if w == DEF_WEIGHT:
  132|             continue
  133|         cells.append({"id": f"score_w{str(w).replace('.', 'p')}", "channel": "score",
  134|                       "weight": w, "threshold": DEF_THRESH})
  135|     for t in DIR_THRESHOLDS:
  136|         if t == DEF_THRESH:
  137|             continue
  138|         cells.append({"id": f"dir_t{str(t).replace('.', 'p')}", "channel": "direction",
  139|                       "weight": DEF_WEIGHT, "threshold": t})
  140|     return cells

### scripts.research.diagnose_zone_inertness:_phase2_distribution  (scripts/research/diagnose_zone_inertness.py:157-224)
  157| def _phase2_distribution(version: str, root: Path, instrument: str) -> dict:
  158|     AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
  159|     AUDIT_LOG.write_text("", encoding="utf-8")  # truncate — recorder appends
  160|     with _InjectZoneChannels(DEF_WEIGHT, DEF_THRESH, debug=True):
  161|         l1, _, sha = qz._run_spine_once(instrument, version, root / "_phase2_debug")
  162|     rows = []
  163|     if AUDIT_LOG.exists():
  164|         for line in AUDIT_LOG.read_text(encoding="utf-8").splitlines():
  165|             line = line.strip()
  166|             if line:
  167|                 try:
  168|                     rows.append(json.loads(line))
  169|                 except json.JSONDecodeError:
  170|                     pass
  171| 
  172|     def _zone_score(r):
  173|         return float(((r.get("zone") or {}).get("score")) or
  174|                      ((r.get("engines") or {}).get("feature_cluster_similarity", {}) or {}).get("score", 0.0))
  175| 
  176|     def _eng(r, k):
  177|         return float(((r.get("engines") or {}).get(k, {}) or {}).get("score", 0.0))
  178| 
  179|     def _accepted(r):
  180|         return str(r.get("decision", "")).lower() in ("execute", "approve")
  181| 
  182|     def _stats(vals):
  183|         vals = [v for v in vals if v is not None]
  184|         if not vals:
  185|             return {"n": 0}
  186|         s = sorted(vals)
  187|         return {
  188|             "n": len(vals),
  189|             "mean": round(statistics.fmean(vals), 4),
  190|             "median": round(statistics.median(vals), 4),
  191|             "min": round(s[0], 4), "max": round(s[-1], 4),
  192|             "p10": round(s[max(0, int(0.10 * (len(s) - 1)))], 4),
  193|             "p90": round(s[min(len(s) - 1, int(0.90 * (len(s) - 1)))], 4),
  194|         }
  195| 
  196|     zone_all = [_zone_score(r) for r in rows]
  197|     acc = [r for r in rows if _accepted(r)]
  198|     rej = [r for r in rows if not _accepted(r)]
  199|     # How often zone is the strongest / weakest of the four engines on a bar.
  200|     eng_names = ("crt", "gaussian", "feature_cluster_similarity", "rr")
  201|     zone_rank = []  # 0 = strongest .. 3 = weakest
  202|     for r in rows:
  203|         scores = {k: _eng(r, k) for k in eng_names}
  204|         if not any(scores.values()):
  205|             continue
  206|         order = sorted(eng_names, key=lambda k: scores[k], reverse=True)
  207|         zone_rank.append(order.index("feature_cluster_similarity"))
  208|     n = max(len(zone_all), 1)
  209|     return {
  210|         "instrument": instrument,
  211|         "debug_run_sha": sha,
  212|         "debug_run_trades": l1.get("approved_trades", 0),
  213|         "audit_bars": len(rows),
  214|         "zone_score_all": _stats(zone_all),
  215|         "zone_score_accept": _stats([_zone_score(r) for r in acc]),
  216|         "zone_score_reject": _stats([_zone_score(r) for r in rej]),
  217|         "pct_bars_zone_ge_0p20": round(sum(1 for v in zone_all if v >= 0.20) / n, 4),
  218|         "pct_bars_zone_ge_0p25": round(sum(1 for v in zone_all if v >= 0.25) / n, 4),
  219|         "mean_distance_to_threshold": round(statistics.fmean(zone_all) - DEF_THRESH, 4) if zone_all else None,
  220|         "zone_strongest_engine_pct": round(sum(1 for r in zone_rank if r == 0) / max(len(zone_rank), 1), 4),
  221|         "zone_weakest_engine_pct": round(sum(1 for r in zone_rank if r == 3) / max(len(zone_rank), 1), 4),
  222|         "engine_mean_scores": {k: round(statistics.fmean([_eng(r, k) for r in rows]), 4) if rows else 0.0
  223|                                for k in eng_names},
  224|     }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
TRIVIAL (omitted, <= 4 lines): _InjectZoneChannels.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3], ?.sha256[2], _stats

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


============================== PACKET D-0429 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0429 (tier D) - root scripts.research.dimensional_mix_shadow_diagnostic:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> diagnose -> _utcnow -> _stats -> _rr -> _verdict -> _power -> _geometry_identical
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a

CODE (only these functions are under review; STUBS are context only)
### scripts.research.dimensional_mix_shadow_diagnostic:main  (scripts/research/dimensional_mix_shadow_diagnostic.py:256-332)
  256| def main(argv=None) -> int:
  257|     ap = argparse.ArgumentParser(
  258|         description="FM-030/031 dimensional-mix shadow diagnostic (corrected vs legacy basis, gate-ON)."
  259|     )
  260|     ap.add_argument("--instruments", nargs="*", default=DEFAULT_INSTRUMENTS)
  261|     ap.add_argument("--out", default="reports/analysis/dimensional_mix_shadow_diagnostic.json")
  262|     args = ap.parse_args(argv)
  263| 
  264|     results = []
  265|     pooled_legacy: list[SpineEntry] = []
  266|     pooled_corrected: list[SpineEntry] = []
  267| 
  268|     for inst in args.instruments:
  269|         print(f"[RUN] {inst}: legacy (atr_relative) vs corrected (atr_absolute), gate-ON ...", flush=True)
  270|         r, legacy_entries, corrected_entries = diagnose(inst)
  271|         results.append(r)
  272|         print(
  273|             f"  {inst}: n_legacy={r['n_legacy']} n_corrected={r['n_corrected']} "
  274|             f"kept={r['kept']} removed={r['n_removed']} added={r['n_added']} "
  275|             f"| E_legacy={r['legacy_book']['expectancy_rr']} E_corrected={r['corrected_book']['expectancy_rr']} "
  276|             f"delta={r['book_delta_expectancy']} | {r['verdict']} ({r['power']})",
  277|             flush=True,
  278|         )
  279|         # reuse the SAME dicts diagnose() already computed — never re-enter entries() on a fresh
  280|         # source, which would silently re-run the whole backtest
  281|         pooled_legacy.extend(legacy_entries.values())
  282|         pooled_corrected.extend(corrected_entries.values())
  283| 
  284|     s_pl, s_pc = _stats(pooled_legacy), _stats(pooled_corrected)
  285|     pool_delta = None
  286|     if s_pl["expectancy_rr"] is not None and s_pc["expectancy_rr"] is not None:
  287|         pool_delta = round(s_pc["expectancy_rr"] - s_pl["expectancy_rr"], 4)
  288| 
  289|     report = {
  290|         "kind": "fm030_031_dimensional_mix_shadow_diagnostic",
  291|         "program": "FM-030-031-DIMENSIONAL-MIX-MIGRATION",
  292|         "legacy_config": LEGACY_CONFIG,
  293|         "corrected_config": CORRECTED_CONFIG,
  294|         "engine_gate": "BACKTEST_ENGINE_GATE=1 (forced) — detect_regime/breakout_engine only run "
  295|                        "inside EngineRunner.run(); gate-OFF would make this A/B vacuous (F-037/F-058)",
  296|         "thresholds_recalibrated": False,
  297|         "scope": "research-authority-only; no promotion; ACTIVE_VERSION unchanged; "
  298|                  "FM-030/031 stay active:false in the ontology",
  299|         "note": "Entry sets ARE nested for this change (corrected is a strict SUBSET of legacy) — "
  300|                 "CRT never consumes FM-022/023, so its trajectory is invariant and the regime layer "
  301|                 "acts as a pure downstream veto. This SUPERSEDES the inherited BitNet-shaped caveat "
  302|                 "('NOT nested, removed != added'), which is true for a veto INSIDE the CRT state "
  303|                 "machine but false here; see the module docstring for the kept original. Check the "
  304|                 "per-instrument `nested` flag — False would mean that structural assumption broke. "
  305|                 f"Per-instrument n < {MIN_SAMPLES} => INSUFFICIENT, no economic claim (§6.5 / E-001).",
  306|         "per_instrument": results,
  307|         "pooled": {
  308|             "legacy_book": s_pl, "corrected_book": s_pc,
  309|             "book_delta_expectancy": pool_delta,
  310|             "power": _power(min(s_pl["n"], s_pc["n"])),
  311|         },
  312|         "totals": {
  313|             "n_legacy": sum(r["n_legacy"] for r in results),
  314|             "n_corrected": sum(r["n_corrected"] for r in results),
  315|             "n_removed": sum(r["n_removed"] for r in results),
  316|             "n_added": sum(r["n_added"] for r in results),
  317|         },
  318|     }
  319| 
  320|     out = Path(args.out)
  321|     out.parent.mkdir(parents=True, exist_ok=True)
  322|     out.write_text(json.dumps(report, indent=2), encoding="utf-8")
  323| 
  324|     print("\n===== POOLED (book-level A/B) =====")
  325|     t = report["totals"]
  326|     print(f"  spine entries: legacy={t['n_legacy']}  corrected={t['n_corrected']}  "
  327|           f"(removed={t['n_removed']}, added={t['n_added']})")
  328|     print(f"  E_legacy   : {s_pl['expectancy_rr']}  (PF {s_pl['profit_factor']}, WR {s_pl['win_rate']}, n {s_pl['n']})")
  329|     print(f"  E_corrected: {s_pc['expectancy_rr']}  (PF {s_pc['profit_factor']}, WR {s_pc['win_rate']}, n {s_pc['n']})")
  330|     print(f"  book delta expectancy (corrected - legacy): {pool_delta}   [{report['pooled']['power']}]")
  331|     print(f"\n[OK] wrote {out}")
  332|     return 0

### scripts.research.dimensional_mix_shadow_diagnostic:diagnose  (scripts/research/dimensional_mix_shadow_diagnostic.py:206-253)
  206| def diagnose(instrument: str) -> tuple[dict, dict, dict]:
  207|     """Return (report, legacy_entries, corrected_entries) — entries reused for the pooled book."""
  208|     # Wall-clock brackets around each arm let _regime_change_events attribute the shared
  209|     # append-only REGIME_CLASSIFICATION stream to the right run (it carries no run id).
  210|     _t0 = _utcnow()
  211|     legacy = _LEGACY_SRC.entries(instrument)        # {research_index: SpineEntry}
  212|     _t1 = _utcnow()
  213|     corrected = _CORRECTED_SRC.entries(instrument)
  214|     _t2 = _utcnow()
  215| 
  216|     l_keys, c_keys = set(legacy), set(corrected)
  217|     removed_keys = l_keys - c_keys                 # present under legacy, gone under the correction
  218|     added_keys = c_keys - l_keys                   # newly formed once the trajectory diverged
  219| 
  220|     s_legacy = _stats([legacy[k] for k in sorted(l_keys)])
  221|     s_corrected = _stats([corrected[k] for k in sorted(c_keys)])
  222|     s_removed = _stats([legacy[k] for k in sorted(removed_keys)])
  223|     s_added = _stats([corrected[k] for k in sorted(added_keys)])
  224| 
  225|     verdict, delta = _verdict(s_legacy, s_corrected, len(removed_keys), len(added_keys))
  226| 
  227|     report = {
  228|         "instrument": instrument,
  229|         "n_legacy": len(legacy), "n_corrected": len(corrected),
  230|         "n_removed": len(removed_keys), "n_added": len(added_keys),
  231|         "kept": len(l_keys & c_keys),
  232|         "removed_research_indices": sorted(removed_keys),
  233|         "added_research_indices": sorted(added_keys),
  234|         "legacy_book": s_legacy, "corrected_book": s_corrected,
  235|         "removed": s_removed, "added": s_added,
  236|         "book_delta_expectancy": delta,
  237|         "power": _power(min(s_legacy["n"], s_corrected["n"])),
  238|         "verdict": verdict,
  239|         # ── the four implementation-validation fields (2026-07-22) ─────────────────────────
  240|         # Structural, not economic: each is valid at any n, unlike expectancy.
  241|         "nested": bool(c_keys <= l_keys),                       # corrected ⊆ legacy?
  242|         "dropped_research_indices": sorted(removed_keys),
  243|         "surviving_trades_geometry_identical": _geometry_identical(
  244|             legacy, corrected, sorted(l_keys & c_keys)
  245|         ),
  246|         "regime_change_events": {
  247|             "legacy": _regime_change_events(_t0, _t1),
  248|             "corrected": _regime_change_events(_t1, _t2),
  249|             "_doc": "REGIME_CLASSIFICATION is emitted ON CHANGE ONLY, so total==1 means the regime "
  250|                     "label never changed for the whole backtest (a literal constant).",
  251|         },
  252|     }
  253|     return report, legacy, corrected

### scripts.research.dimensional_mix_shadow_diagnostic:_stats  (scripts/research/dimensional_mix_shadow_diagnostic.py:113-129)
  113| def _stats(entries: list[SpineEntry]) -> dict:
  114|     n = len(entries)
  115|     if n == 0:
  116|         return {"n": 0, "expectancy_rr": None, "win_rate": None, "profit_factor": None, "sum_rr": 0.0}
  117|     rrs = [_rr(e) for e in entries]
  118|     wins = [r for r in rrs if r > 0]
  119|     losses = [r for r in rrs if r < 0]
  120|     gross_win = sum(wins)
  121|     gross_loss = abs(sum(losses))
  122|     pf = (gross_win / gross_loss) if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
  123|     return {
  124|         "n": n,
  125|         "expectancy_rr": round(sum(rrs) / n, 4),
  126|         "win_rate": round(len(wins) / n, 4),
  127|         "profit_factor": (round(pf, 4) if pf != float("inf") else "inf"),
  128|         "sum_rr": round(sum(rrs), 4),
  129|     }

### scripts.research.dimensional_mix_shadow_diagnostic:_verdict  (scripts/research/dimensional_mix_shadow_diagnostic.py:178-196)
  178| def _verdict(legacy: dict, corrected: dict, n_removed: int, n_added: int) -> tuple[str, float | None]:
  179|     """Book-level verdict. Power gates the ECONOMIC reading, never the structural one."""
  180|     delta = None
  181|     if legacy["expectancy_rr"] is not None and corrected["expectancy_rr"] is not None:
  182|         delta = round(corrected["expectancy_rr"] - legacy["expectancy_rr"], 4)
  183| 
  184|     if not n_removed and not n_added:
  185|         # Structural claim, valid at any n: the correction changed no entry at all.
  186|         return "DECISION_INERT", delta
  187|     if min(legacy["n"], corrected["n"]) < MIN_SAMPLES:
  188|         # Entries moved, but the book is too small to read economically (§6.5 / E-001).
  189|         return "INSUFFICIENT", delta
  190|     if delta is None:
  191|         return "UNDETERMINED", delta
  192|     if delta > 1e-9:
  193|         return "IMPROVES", delta
  194|     if delta < -1e-9:
  195|         return "DEGRADES", delta
  196|     return "NEUTRAL", delta

### scripts.research.dimensional_mix_shadow_diagnostic:_geometry_identical  (scripts/research/dimensional_mix_shadow_diagnostic.py:164-175)
  164| def _geometry_identical(legacy: dict, corrected: dict, shared_keys) -> bool:
  165|     """Do the SURVIVING entries keep identical trade geometry across the two arms?
  166| 
  167|     If True, the basis change only ADMITTED/REJECTED trades — it did not move entry/SL/TP on the
  168|     ones that survived, which is what isolates the effect to the regime gate.
  169|     """
  170|     for k in shared_keys:
  171|         a, b = legacy[k], corrected[k]
  172|         if (a.entry, a.direction, a.risk_distance, a.reward_distance, a.timestamp) != \
  173|            (b.entry, b.direction, b.risk_distance, b.reward_distance, b.timestamp):
  174|             return False
  175|     return True
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.dimensional_mix_shadow_diagnostic:_regime_change_events  scripts/research/dimensional_mix_shadow_diagnostic.py:136  `def _regime_change_events(start_iso: str, end_iso: str) -> dict:`  - Count REGIME_CLASSIFICATION events in a wall-clock window (the Q3 instrument).
TRIVIAL (omitted, <= 4 lines): _utcnow, _rr, _power

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.entries[4]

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


============================== PACKET D-0430 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0430 (tier D) - root scripts.research.discover_zones:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _read_run_id_from_jsonl -> active_feature_order -> discover -> _load_records -> _vector_from_record -> _kmeans
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.discover_zones:main  (scripts/research/discover_zones.py:217-367)
  217| def main(argv=None) -> int:
  218|     ap = argparse.ArgumentParser(description=__doc__)
  219|     ap.add_argument("--opportunities", nargs="+", required=False, default=None,
  220|                     help="One or more opportunity JSONL paths. "
  221|                          "When omitted, auto-resolves to "
  222|                          "logs/{instrument}/{run_id}/opportunities.jsonl "
  223|                          "if --instrument and --run-id/--run are given.")
  224|     ap.add_argument("--output", required=False, type=Path, default=None,
  225|                     help="Canonical output path (e.g. models/zone_registry.json). "
  226|                          "When omitted and --instrument is provided, auto-derives "
  227|                          "from JSONL run_header: "
  228|                          "models/{instrument}/{run_id}/zone_registry.json")
  229|     ap.add_argument("--n-clusters", type=int, default=8)
  230|     ap.add_argument("--min-samples", type=int, default=15)
  231|     ap.add_argument("--feature-weights", default="",
  232|                     help="Comma-separated weights aligned with "
  233|                          "CANONICAL_FEATURE_ORDER (length 35)")
  234|     ap.add_argument("--version", default=None,
  235|                     help="Version key for zone_gate_registry.json "
  236|                          "(auto-generates YYYYMM_v1 if omitted)")
  237|     ap.add_argument("--exclude-feature", action="append", default=None,
  238|                     metavar="NAME",
  239|                     help="Canonical feature name to EXCLUDE from the trained vector "
  240|                          "(repeatable). Default: none — the full CANONICAL_FEATURE_ORDER "
  241|                          "is used, byte-identical to prior runs. Use to train a documented "
  242|                          "subset of the live schema, e.g. --exclude-feature macd_hist_raw.")
  243|     ap.add_argument("--subsample", type=int, default=1, metavar="N",
  244|                     help="Keep every Nth record (default 1 = all). "
  245|                          "Use 5-10 on large JSONL files to speed up the pure-Python KMeans.")
  246|     ap.add_argument("--no-promote", dest="promote", action="store_false", default=True,
  247|                     help="Skip promoting this version as active (useful for experiments)")
  248|     ap.add_argument("--instrument", default="",
  249|                     help="Instrument label (e.g. EURUSD, BTCUSDT). When provided, "
  250|                          "embeds in versioned output filename: "
  251|                          "zone_registry_{instrument}_{version}.json")
  252|     ap.add_argument("--run-id", "--run", dest="run_id", default=None,
  253|                     help="Run ID for path scoping (e.g. 20260519_113806). "
  254|                          "Default: read from JSONL run_header. "
  255|                          "When given with --instrument and no --opportunities, "
  256|                          "auto-resolves logs/{instrument}/{run_id}/opportunities.jsonl.")
  257|     args = ap.parse_args(argv)
  258| 
  259|     logging.basicConfig(
  260|         level=logging.INFO,
  261|         format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
  262|     )
  263| 
  264|     # ── Resolve run_id — from arg, then JSONL header ─────────────────────────
  265|     _run_id = args.run_id or ""
  266|     if not _run_id and args.opportunities:
  267|         _run_id = _read_run_id_from_jsonl(Path(args.opportunities[0]))
  268| 
  269|     # ── Auto-resolve --opportunities from --instrument + --run-id ────────────
  270|     if not args.opportunities:
  271|         if args.instrument and _run_id:
  272|             auto_path = Path("logs") / args.instrument / _run_id / "opportunities.jsonl"
  273|             if not auto_path.exists():
  274|                 print(f"ERROR: auto-resolved opportunities not found: {auto_path}",
  275|                       file=sys.stderr)
  276|                 return 1
  277|             args.opportunities = [str(auto_path)]
  278|             logger.info("Auto-resolved opportunities: %s", auto_path)
  279|         else:
  280|             print("ERROR: --opportunities is required unless both --instrument and "
  281|                   "--run-id/--run are given.", file=sys.stderr)
  282|             return 1
  283| 
  284|     # ── Resolve --output when omitted ───────────────────────────────────────
  285|     if args.output is None:
  286|         if args.instrument and _run_id:
  287|             args.output = Path("models") / args.instrument / _run_id / "zone_registry.json"
  288|         elif args.instrument:
  289|             args.output = Path("models") / f"zone_registry_{args.instrument}.json"
  290|         else:
  291|             print("ERROR: --output is required when --instrument is not given.",
  292|                   file=sys.stderr)
  293|             return 1
  294| 
  295|     exclude = tuple(args.exclude_feature or ())
  296|     try:
  297|         _order = active_feature_order(exclude)
  298|     except ValueError as exc:
  299|         print(f"ERROR: {exc}", file=sys.stderr)
  300|         return 1
  301| 
  302|     if args.feature_weights:
  303|         weights = [float(x) for x in args.feature_weights.split(",") if x.strip()]
  304|     else:
  305|         weights = [1.0] * len(_order)
  306| 
  307|     paths = [Path(p) for p in args.opportunities]
  308|     result = discover(paths, n_clusters=args.n_clusters,
  309|                       min_samples=args.min_samples, feature_weights=weights,
  310|                       subsample=args.subsample, exclude_features=exclude)
  311| 
  312|     # ── versioned save ──────────────────────────────────────────────────────
  313|     import time as _time
  314|     version = args.version or _time.strftime("%Y%m_v1")
  315|     # Instrument-scoped registry key prevents collision when multiple instruments
  316|     # use the same version string (e.g. ETHUSDT and EURUSD both at "202605_v1").
  317|     reg_version = f"{version}_{args.instrument.lower()}" if args.instrument else version
  318| 
  319|     # Derive versioned filename — run-scoped when instrument + run_id available
  320|     if args.instrument and _run_id:
  321|         base_name = f"zone_registry_{args.instrument}_{version}.json"
  322|         versioned_path = Path("models") / args.instrument / _run_id / base_name
  323|     elif args.instrument:
  324|         base_name = f"zone_registry_{args.instrument}_{version}.json"
  325|         versioned_path = args.output.parent / base_name
  326|     else:
  327|         base_name = f"zone_registry_{version}.json"
  328|         versioned_path = args.output.parent / base_name
  329|     versioned_path.parent.mkdir(parents=True, exist_ok=True)
  330|     versioned_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
  331|     logger.info("Saved versioned zone registry -> %s (%d zones)",
  332|                 versioned_path, len(result["zones"]))
  333|     print(f"Versioned file: {versioned_path}")
  334|     print(f"OUTPUT:zone_registry:{versioned_path.resolve()}")
  335| 
  336|     # ── register in zone_gate_registry.json ────────────────────────────────
  337|     try:
  338|         from core.model_registry import register_zone_gate, promote_zone_gate
  339|         register_zone_gate(
  340|             version=reg_version,           # instrument-scoped key
  341|             model_file=str(versioned_path),
  342|             n_zones=len(result["zones"]),
  343|             n_clusters_requested=args.n_clusters,
  344|             feature_order=result.get("feature_order", []),
  345|         )
  346|         logger.info("Registered in zone_gate_registry: %s", reg_version)
  347|     except Exception as e:
  348|         logger.warning("Zone gate registry update failed (non-fatal): %s", e)
  349| 
  350|     # ── promote: also write to canonical --output for runtime compatibility ─
  351|     if args.promote:
  352|         try:
  353|             from core.model_registry import promote_zone_gate
  354|             ok, reason = promote_zone_gate(reg_version)
  355|             logger.info("Promote: %s", reason)
  356|         except Exception as e:
  357|             logger.warning("promote_zone_gate failed (non-fatal): %s", e)
  358|         # Write canonical file so engine_runner / config-driven paths still work
  359|         args.output.parent.mkdir(parents=True, exist_ok=True)
  360|         args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
  361|         logger.info("Canonical zone registry updated -> %s", args.output)
  362|         print(f"Canonical file: {args.output}")
  363|     else:
  364|         logger.info("--no-promote set; canonical %s NOT updated", args.output)
  365| 
  366|     print(f"Version: {reg_version}  Zones: {len(result['zones'])}")
  367|     return 0

### scripts.research.discover_zones:_read_run_id_from_jsonl  (scripts/research/discover_zones.py:205-214)
  205| def _read_run_id_from_jsonl(path: Path) -> str:
  206|     """Return run_id from the first-line run_header of a JSONL, or empty string."""
  207|     try:
  208|         with path.open("r", encoding="utf-8") as fh:
  209|             rec = json.loads(fh.readline().strip())
  210|         if rec.get("type") == "run_header":
  211|             return rec.get("run_id", "")
  212|     except Exception:
  213|         pass
  214|     return ""

### scripts.research.discover_zones:active_feature_order  (scripts/research/discover_zones.py:50-64)
   50| def active_feature_order(exclude_features: Iterable[str] = ()) -> list[str]:
   51|     """CANONICAL_FEATURE_ORDER minus `exclude_features`, order preserved.
   52| 
   53|     Fail-closed on an unknown name: a typo must not silently exclude nothing and
   54|     produce a model whose feature_order differs from what the operator intended.
   55|     Empty exclusion returns the canonical order unchanged, so every pre-existing
   56|     invocation is byte-identical.
   57|     """
   58|     excl = {str(n) for n in exclude_features}
   59|     unknown = excl - set(CANONICAL_FEATURE_ORDER)
   60|     if unknown:
   61|         raise ValueError(
   62|             f"--exclude-feature names not in CANONICAL_FEATURE_ORDER: {sorted(unknown)}"
   63|         )
   64|     return [n for n in CANONICAL_FEATURE_ORDER if n not in excl]

### scripts.research.discover_zones:discover  (scripts/research/discover_zones.py:124-202)
  124| def discover(opportunities: list[Path], *, n_clusters: int, min_samples: int,
  125|              feature_weights: list[float], subsample: int = 1,
  126|              exclude_features: Iterable[str] = ()) -> dict:
  127|     """
  128|     subsample: keep every Nth record (1 = all records; 5 = 20% of data).
  129|     Subsampling is deterministic (index % subsample == 0) so results are
  130|     reproducible across runs on the same JSONL.
  131| 
  132|     exclude_features: canonical names to drop from the trained vector. Default ()
  133|     keeps the full canonical order, so existing callers are unaffected. Used to
  134|     train a documented SUBSET of the live schema (e.g. excluding `macd_hist_raw`,
  135|     a price-unit dim that `scale_free_v1` zero-weights anyway) so centroids and
  136|     sigma are estimated on exactly the names the model will score.
  137|     """
  138|     feature_order = active_feature_order(exclude_features)
  139|     if len(feature_weights) != len(feature_order):
  140|         raise ValueError(
  141|             f"feature_weights length {len(feature_weights)} != "
  142|             f"feature_order length {len(feature_order)}"
  143|         )
  144|     vectors: list[list[float]] = []
  145|     rr_values: list[float] = []
  146|     outcomes: list[str] = []
  147|     _rec_idx = 0
  148|     for path in opportunities:
  149|         for rec in _load_records(path):
  150|             if subsample > 1 and _rec_idx % subsample != 0:
  151|                 _rec_idx += 1
  152|                 continue
  153|             _rec_idx += 1
  154|             v = _vector_from_record(rec, feature_weights, feature_order)
  155|             if v is None:
  156|                 continue
  157|             vectors.append(v)
  158|             rr_values.append(float(rec.get("rr_achieved", 0.0) or 0.0))
  159|             outcomes.append(str(rec.get("outcome", "UNKNOWN")))
  160| 
  161|     if not vectors:
  162|         raise ValueError("No usable feature vectors found in inputs.")
  163|     logger.info(
  164|         "loaded %d vectors from %d files (subsample=%d); clustering into %d zones",
  165|         len(vectors), len(opportunities), subsample, n_clusters,
  166|     )
  167| 
  168|     assignments, centers = _kmeans(vectors, n_clusters)
  169| 
  170|     zones = []
  171|     for c_idx, center in enumerate(centers):
  172|         member_idx = [i for i, a in enumerate(assignments) if a == c_idx]
  173|         if len(member_idx) < min_samples:
  174|             continue
  175|         zone_rr = [rr_values[i] for i in member_idx]
  176|         zone_tp = sum(1 for i in member_idx if outcomes[i] == "TP_HIT")
  177|         zone_sl = sum(1 for i in member_idx if outcomes[i] == "SL_HIT")
  178|         mean_rr = sum(zone_rr) / len(zone_rr)
  179|         zones.append({
  180|             "zone_id":     c_idx,
  181|             "center":      [round(c, 6) for c in center],
  182|             "n_samples":   len(member_idx),
  183|             "mean_rr":     round(mean_rr, 4),
  184|             "tp_hit_rate": round(zone_tp / len(member_idx), 4),
  185|             "sl_hit_rate": round(zone_sl / len(member_idx), 4),
  186|         })
  187| 
  188|     out = {
  189|         "schema_version":  "zone_v1",
  190|         "feature_order":   feature_order,
  191|         "feature_weights": feature_weights,
  192|         "n_clusters_requested": n_clusters,
  193|         "min_samples":     min_samples,
  194|         "zones":           zones,
  195|     }
  196|     # Provenance only when a subset was trained — keeps the default artifact
  197|     # byte-identical to every previously published zone_v1 file.
  198|     excluded = [n for n in CANONICAL_FEATURE_ORDER if n not in feature_order]
  199|     if excluded:
  200|         out["excluded_features"] = excluded
  201|         out["live_schema_dim"] = len(CANONICAL_FEATURE_ORDER)
  202|     return out

### scripts.research.discover_zones:_load_records  (scripts/research/discover_zones.py:38-47)
   38| def _load_records(path: Path):
   39|     with path.open("r", encoding="utf-8") as fh:
   40|         for line in fh:
   41|             line = line.strip()
   42|             if not line:
   43|                 continue
   44|             try:
   45|                 yield json.loads(line)
   46|             except json.JSONDecodeError:
   47|                 continue

### scripts.research.discover_zones:_vector_from_record  (scripts/research/discover_zones.py:67-83)
   67| def _vector_from_record(
   68|     rec: dict, weights: list[float], feature_order: list[str] | None = None
   69| ) -> list[float] | None:
   70|     feats = rec.get("features")
   71|     if not isinstance(feats, dict):
   72|         return None
   73|     names = feature_order if feature_order is not None else list(CANONICAL_FEATURE_ORDER)
   74|     out: list[float] = []
   75|     for i, name in enumerate(names):
   76|         if name not in feats:
   77|             return None
   78|         try:
   79|             v = float(feats[name])
   80|         except (TypeError, ValueError):
   81|             return None
   82|         out.append(v * weights[i])
   83|     return out

### scripts.research.discover_zones:_kmeans  (scripts/research/discover_zones.py:86-121)
   86| def _kmeans(points: list[list[float]], k: int, max_iter: int = 30,
   87|             seed: int = 1337) -> tuple[list[int], list[list[float]]]:
   88|     rng = random.Random(seed)
   89|     n = len(points)
   90|     if n == 0 or k <= 0:
   91|         return [], []
   92|     dim = len(points[0])
   93|     centers = [points[rng.randrange(n)][:] for _ in range(k)]
   94|     assignments = [0] * n
   95|     for _ in range(max_iter):
   96|         changed = False
   97|         for i, p in enumerate(points):
   98|             best = 0
   99|             best_d = float("inf")
  100|             for c_idx, c in enumerate(centers):
  101|                 d = sum((p[j] - c[j]) ** 2 for j in range(dim))
  102|                 if d < best_d:
  103|                     best_d = d
  104|                     best = c_idx
  105|             if assignments[i] != best:
  106|                 assignments[i] = best
  107|                 changed = True
  108|         # Recompute centers
  109|         sums = [[0.0] * dim for _ in range(k)]
  110|         counts = [0] * k
  111|         for i, p in enumerate(points):
  112|             a = assignments[i]
  113|             counts[a] += 1
  114|             for j in range(dim):
  115|                 sums[a][j] += p[j]
  116|         for c_idx in range(k):
  117|             if counts[c_idx] > 0:
  118|                 centers[c_idx] = [s / counts[c_idx] for s in sums[c_idx]]
  119|         if not changed:
  120|             break
  121|     return assignments, centers
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:register_zone_gate  src/core/model_registry.py:1398  `def register_zone_gate(`
- core.model_registry:promote_zone_gate  src/core/model_registry.py:1410  `def promote_zone_gate(version: str) -> tuple[bool, str]:`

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


============================== PACKET D-0431 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0431 (tier D) - root scripts.research.discriminator_analysis_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _latest_aligned -> _auroc -> _spearman -> _moments -> _pearson
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.discriminator_analysis_xauusd:main  (scripts/research/discriminator_analysis_xauusd.py:75-205)
   75| def main() -> int:
   76|     ap = argparse.ArgumentParser(description=__doc__)
   77|     ap.add_argument("--out", default=str(ROOT / "results" / "research"))
   78|     ap.add_argument("--aligned", default=None, help="explicit aligned jsonl path")
   79|     args = ap.parse_args()
   80| 
   81|     out_dir = Path(args.out)
   82|     if not out_dir.is_absolute():
   83|         out_dir = ROOT / out_dir
   84|     aligned = Path(args.aligned) if args.aligned else _latest_aligned(out_dir)
   85| 
   86|     rows = []
   87|     with aligned.open("r", encoding="utf-8") as fh:
   88|         for line in fh:
   89|             line = line.strip()
   90|             if line:
   91|                 rows.append(json.loads(line))
   92|     df = pd.DataFrame(rows)
   93|     print(f"aligned source: {aligned.name}")
   94|     print(f"rows: {len(df)}")
   95| 
   96|     # ── per-engine discrimination + Gaussian flatness ───────────────────────
   97|     per_engine, gaussian = {}, {}
   98|     for h in HORIZONS:
   99|         col = f"fwd_ret_h{h}"
  100|         sub = df.dropna(subset=[col])
  101|         y = sub[col].to_numpy()
  102|         per_engine[f"h{h}"] = {}
  103|         for c in COMPONENTS:
  104|             s = sub[c].to_numpy()
  105|             per_engine[f"h{h}"][c] = {
  106|                 "auroc": _auroc(s, y),
  107|                 "spearman": _spearman(s, y),
  108|             }
  109| 
  110|     g = df["gaussian"].to_numpy()
  111|     gaussian["moments"] = _moments(g)
  112|     gaussian["corr_vs_fused"] = _pearson(g, df["fused_base_live_rr"].to_numpy())
  113|     gaussian["corr_vs_zone"] = _pearson(g, df["feature_cluster_similarity"].to_numpy())
  114|     gaussian["discrimination"] = {}
  115|     for h in HORIZONS:
  116|         col = f"fwd_ret_h{h}"
  117|         m = df[col].notna().to_numpy()
  118|         gv = g[m]
  119|         yv = df[col].to_numpy()[m]
  120|         gaussian["discrimination"][f"h{h}"] = {
  121|             "auroc": _auroc(gv, yv),
  122|             "spearman": _spearman(gv, yv),
  123|         }
  124| 
  125|     # ── component correlation matrix (Pearson) ─────────────────────────────
  126|     corr = {}
  127|     for a in COMPONENTS:
  128|         corr[a] = {}
  129|         for b in COMPONENTS:
  130|             corr[a][b] = _pearson(df[a].to_numpy(), df[b].to_numpy())
  131| 
  132|     result = {
  133|         "aligned_source": aligned.name,
  134|         "components": COMPONENTS,
  135|         "per_engine": per_engine,
  136|         "gaussian": gaussian,
  137|         "correlation_matrix": corr,
  138|     }
  139| 
  140|     # ── weight-sensitivity on the fused score (live rr slot) ───────────────
  141|     crt = df["crt"].to_numpy()
  142|     g = df["gaussian"].to_numpy()
  143|     zone = df["feature_cluster_similarity"].to_numpy()
  144|     rr = df["rr_live_polarity"].to_numpy()
  145|     base = df["fused_base_live_rr"].to_numpy()
  146| 
  147|     no_gauss = (0.4 * crt + 0.2 * zone + 0.2 * rr) / 0.8
  148|     uniform = 0.25 * (crt + g + zone + rr)
  149|     crt_only = crt
  150|     variants = {
  151|         "base_live_rr": base,
  152|         "no_gaussian_renorm": no_gauss,
  153|         "uniform_025": uniform,
  154|         "crt_only": crt_only,
  155|     }
  156|     ws = {}
  157|     for name, s in variants.items():
  158|         entry = {"moments": _moments(s)}
  159|         entry["discrimination"] = {}
  160|         for h in HORIZONS:
  161|             col = f"fwd_ret_h{h}"
  162|             m = df[col].notna().to_numpy()
  163|             sv = s[m]
  164|             yv = df[col].to_numpy()[m]
  165|             entry["discrimination"][f"h{h}"] = {
  166|                 "auroc": _auroc(sv, yv),
  167|                 "spearman": _spearman(sv, yv),
  168|             }
  169|         ws[name] = entry
  170|     result["weight_sensitivity"] = ws
  171| 
  172|     ts_s = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  173|     json_out = out_dir / f"discriminator_XAUUSD_{ts_s}.json"
  174|     json_out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
  175| 
  176|     # ── console summary ────────────────────────────────────────────────────
  177|     print("\n== per-engine discrimination (AUROC / Spearman) ==")
  178|     for h in HORIZONS:
  179|         print(f"  h{h}:")
  180|         for c in COMPONENTS:
  181|             e = per_engine[f"h{h}"][c]
  182|             a = e["auroc"]
  183|             sp = e["spearman"]
  184|             print(f"    {c:16s} auroc={a if a is None else round(a,4)} "
  185|                   f"spearman={sp if sp is None else round(sp,4)}")
  186|     print(f"\ngaussian: {json.dumps(gaussian['moments'])}")
  187|     print(f"  corr gaussian->fused={gaussian['corr_vs_fused']:.4f}")
  188|     print("\n== correlation matrix ==")
  189|     for a in COMPONENTS:
  190|         row = "  ".join(
  191|             f"{b[0]}{corr[a][b]:.2f}" if corr[a][b] is not None else f"{b[0]} ."
  192|             for b in COMPONENTS
  193|         )
  194|         print(f"  {a:16s} {row}")
  195|     print("\n== weight sensitivity ==")
  196|     for name, e in ws.items():
  197|         m = e["moments"]
  198|         h1 = e["discrimination"]["h1"]["auroc"]
  199|         h4 = e["discrimination"]["h4"]["auroc"]
  200|         print(f"  {name:18s} mean={m['mean']:.4f} std={m['std']:.4f} "
  201|               f"auroc_h1={h1 if h1 is None else round(h1,4)} "
  202|               f"auroc_h4={h4 if h4 is None else round(h4,4)}")
  203| 
  204|     print(f"\nwrote {json_out}")
  205|     return 0

### scripts.research.discriminator_analysis_xauusd:_auroc  (scripts/research/discriminator_analysis_xauusd.py:37-42)
   37| def _auroc(score: np.ndarray, y: np.ndarray) -> float | None:
   38|     mask = y != 0
   39|     s, t = score[mask], (y[mask] > 0).astype(int)
   40|     if len(np.unique(t)) < 2:
   41|         return None
   42|     return float(roc_auc_score(t, s))

### scripts.research.discriminator_analysis_xauusd:_moments  (scripts/research/discriminator_analysis_xauusd.py:45-53)
   45| def _moments(x: np.ndarray) -> dict:
   46|     return {
   47|         "n": int(len(x)),
   48|         "mean": float(np.mean(x)),
   49|         "p50": float(np.median(x)),
   50|         "std": float(np.std(x)),
   51|         "min": float(np.min(x)),
   52|         "max": float(np.max(x)),
   53|     }
TRIVIAL (omitted, <= 4 lines): _latest_aligned, _spearman, _pearson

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


============================== PACKET D-0433 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0433 (tier D) - root scripts.research.edge_attribution_study:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load -> spearman_vec -> _subsample -> fit_score -> decile_contrib -> activation_rate -> _family
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.edge_attribution_study:main  (scripts/research/edge_attribution_study.py:188-367)
  188| def main():
  189|     print("[load] depth set (ETH master)…")
  190|     X, rr, win, ts = load(DEPTH)
  191|     print(f"[load] depth N={X.shape[0]:,}  features={X.shape[1]}")
  192| 
  193|     # ── importance: spearman (full), MI (subsample), permutation (train/test) ──
  194|     sp_rr = spearman_vec(X, rr)
  195|     mi_idx = _subsample(X.shape[0], MI_CAP)
  196|     print(f"[importance] mutual_info on {mi_idx.size:,} rows…")
  197|     mi_rr = mutual_info_regression(np.nan_to_num(X[mi_idx]), rr[mi_idx], random_state=SEED)
  198|     mi_win = mutual_info_classif(np.nan_to_num(X[mi_idx]), win[mi_idx], random_state=SEED)
  199| 
  200|     # temporal split (by timestamp order; data is appended chronologically)
  201|     order = np.argsort(ts, kind="stable")
  202|     split = int(0.7 * order.size)
  203|     tr_idx, te_idx = order[:split], order[split:]
  204|     tr_s = tr_idx[_subsample(tr_idx.size, FIT_CAP)]
  205|     te_s = te_idx[_subsample(te_idx.size, TEST_CAP)]
  206|     print(f"[model] fit reg+clf  train={tr_s.size:,} test={te_s.size:,}…")
  207|     full_r2, mreg = fit_score(X[tr_s], rr[tr_s], X[te_s], rr[te_s], "reg")
  208|     full_auc, mclf = fit_score(X[tr_s], win[tr_s], X[te_s], win[te_s], "clf")
  209|     print(f"[model] full R2(rr)={full_r2:.4f}  AUC(win)={full_auc:.4f}")
  210|     perm = permutation_importance(mreg, X[te_s], rr[te_s], n_repeats=5,
  211|                                   random_state=SEED, scoring="r2")
  212|     perm_imp = np.clip(perm.importances_mean, 0, None)
  213| 
  214|     # ── marginal (drop-column) on rr-regressor: ΔR2 when feature j removed ──
  215|     print("[marginal] drop-column refits (38)…")
  216|     keep_all = np.arange(NF)
  217|     marginal = np.zeros(NF)
  218|     for j in range(NF):
  219|         cols = keep_all[keep_all != j]
  220|         r2_j, _ = fit_score(X[np.ix_(tr_s, cols)], rr[tr_s], X[np.ix_(te_s, cols)], rr[te_s], "reg")
  221|         marginal[j] = max(0.0, full_r2 - r2_j)
  222| 
  223|     # ── PF/expectancy contribution + coverage (full data) ──
  224|     contrib = [decile_contrib(X[:, j], rr) for j in range(NF)]
  225|     activation = np.array([activation_rate(X[:, j]) for j in range(NF)])
  226| 
  227|     # ── temporal stability: spearman on train vs test halves ──
  228|     sp_tr = spearman_vec(X[tr_idx], rr[tr_idx])
  229|     sp_te = spearman_vec(X[te_idx], rr[te_idx])
  230|     # raw signed for sign-agreement
  231|     def signed(Xa, ya):
  232|         v = np.zeros(NF)
  233|         for j in range(NF):
  234|             if np.nanstd(Xa[:, j]) == 0:
  235|                 continue
  236|             rho, _ = spearmanr(Xa[:, j], ya, nan_policy="omit")
  237|             v[j] = 0.0 if not np.isfinite(rho) else rho
  238|         return v
  239|     sg_tr, sg_te = signed(X[tr_idx], rr[tr_idx]), signed(X[te_idx], rr[te_idx])
  240|     sign_agree = ((np.sign(sg_tr) == np.sign(sg_te)) & (np.abs(sg_tr) > 0.01)).astype(float)
  241|     denom = (sp_tr + sp_te)
  242|     temporal_stab = np.where(denom > 1e-9, 1.0 - np.abs(sp_tr - sp_te) / np.where(denom > 1e-9, denom, 1), 0.0)
  243|     temporal_stab = np.clip(temporal_stab, 0, 1) * np.where(sign_agree > 0, 1.0, 0.6)
  244| 
  245|     # ── cross-instrument stability: rank consistency of |spearman| across 4 instruments ──
  246|     print("[cross-instrument] per-instrument importance…")
  247|     inst_imp = {}
  248|     for inst, p in XINST.items():
  249|         if not p.exists():
  250|             print(f"  [warn] missing {inst}: {p}"); continue
  251|         Xi, rri, wi, _ = load(p)
  252|         if Xi.shape[0] < 200:
  253|             print(f"  [warn] {inst} too few rows ({Xi.shape[0]})"); continue
  254|         inst_imp[inst] = spearman_vec(Xi, rri)
  255|         print(f"  {inst}: N={Xi.shape[0]:,}")
  256|     if len(inst_imp) >= 2:
  257|         ranks = []
  258|         for v in inst_imp.values():
  259|             order_v = np.argsort(np.argsort(-v))   # rank 0 = most important
  260|             ranks.append(order_v)
  261|         ranks = np.vstack(ranks)                   # [n_inst, NF]
  262|         rank_range = ranks.max(0) - ranks.min(0)
  263|         xinst_stab = 1.0 - rank_range / (NF - 1)
  264|         # overall agreement (Kendall) between first two instruments, for the report header
  265|         ks = list(inst_imp.keys())
  266|         ktau, _ = kendalltau(inst_imp[ks[0]], inst_imp[ks[1]])
  267|     else:
  268|         xinst_stab = np.full(NF, 0.5)
  269|         ktau = float("nan")
  270| 
  271|     # ── normalize + Edge Score + coverage gate ──
  272|     def norm(v):
  273|         v = np.clip(v, 0, None)
  274|         m = v.max()
  275|         return v / m if m > 0 else v
  276|     imp_n = norm(0.5 * norm(perm_imp) + 0.3 * norm(mi_rr) + 0.2 * norm(sp_rr))
  277|     marg_n = norm(marginal)
  278|     surv = np.clip(temporal_stab, 0, 1) * np.clip(xinst_stab, 0, 1)
  279|     edge_score = imp_n * surv * marg_n
  280|     edge_n = np.array([c["edge_support_n"] for c in contrib])
  281|     robust = (activation >= ACT_FLOOR) & (edge_n >= N_FLOOR)
  282| 
  283|     rows = []
  284|     for j, f in enumerate(FEATURES):
  285|         rows.append(dict(
  286|             feature=f, family=_family(f),
  287|             spearman_rr=round(float(sg_tr[j] if False else 0) or float(np.sign(0)), 6),
  288|             importance=round(float(imp_n[j]), 4),
  289|             perm_importance=round(float(perm_imp[j]), 6),
  290|             mi_rr=round(float(mi_rr[j]), 6), mi_win=round(float(mi_win[j]), 6),
  291|             spearman_abs=round(float(sp_rr[j]), 4),
  292|             marginal_dr2=round(float(marginal[j]), 6), marginal_norm=round(float(marg_n[j]), 4),
  293|             pf_spread=round(contrib[j]["pf_spread"], 4),
  294|             exp_spread=round(contrib[j]["exp_spread"], 4),
  295|             exp_monotonic=round(contrib[j]["exp_monotonic"], 4),
  296|             temporal_stability=round(float(temporal_stab[j]), 4),
  297|             xinst_stability=round(float(xinst_stab[j]), 4),
  298|             survivability=round(float(surv[j]), 4),
  299|             activation_rate=round(float(activation[j]), 4),
  300|             edge_support_n=int(edge_n[j]), edge_breadth=round(contrib[j]["edge_breadth"], 4),
  301|             edge_score=round(float(edge_score[j]), 5),
  302|             robust=bool(robust[j]),
  303|         ))
  304|     rows.sort(key=lambda r: r["edge_score"], reverse=True)
  305| 
  306|     # ── Phase 2: Top-10 interaction survivability (≤45 pairs) ──
  307|     print("[phase2] interaction survivability (top-10)…")
  308|     top10 = [r["feature"] for r in rows if r["robust"]][:10]
  309|     if len(top10) < 2:
  310|         top10 = [r["feature"] for r in rows][:10]
  311|     fidx = {f: i for i, f in enumerate(FEATURES)}
  312|     def terciles(col):
  313|         finite = np.isfinite(col)
  314|         if finite.sum() < 30 or np.nanstd(col[finite]) == 0:
  315|             return None
  316|         q = np.quantile(col[finite], [1/3, 2/3])
  317|         return np.clip(np.digitize(col, q), 0, 2)
  318|     interactions = []
  319|     for a_i in range(len(top10)):
  320|         for b_i in range(a_i + 1, len(top10)):
  321|             fa, fb = top10[a_i], top10[b_i]
  322|             ta, tb = terciles(X[:, fidx[fa]]), terciles(X[:, fidx[fb]])
  323|             if ta is None or tb is None:
  324|                 continue
  325|             best = None
  326|             cell_exps_by_a = {0: [], 1: [], 2: []}
  327|             for av in range(3):
  328|                 for bv in range(3):
  329|                     m = (ta == av) & (tb == bv)
  330|                     n = int(m.sum())
  331|                     if n < CELL_FLOOR:
  332|                         continue
  333|                     e = float(rr[m].mean())
  334|                     seg = rr[m]; wins = seg[seg > 0].sum(); losses = -seg[seg < 0].sum()
  335|                     pf = (wins / losses) if losses > 0 else (5.0 if wins > 0 else 0.0)
  336|                     cell_exps_by_a[av].append(e)
  337|                     if best is None or abs(e) > abs(best["exp"]):
  338|                         best = dict(a_bucket=av, b_bucket=bv, n=n, exp=round(e, 4), pf=round(min(pf, 5.0), 3))
  339|             if best is None:
  340|                 continue
  341|             # interaction lift: does B's mean-exp vary across A terciles?
  342|             a_means = [np.mean(v) for v in cell_exps_by_a.values() if v]
  343|             lift = float(max(a_means) - min(a_means)) if len(a_means) >= 2 else 0.0
  344|             # temporal check on best cell
  345|             ma = (ta == best["a_bucket"]) & (tb == best["b_bucket"])
  346|             te_mask = np.zeros(X.shape[0], bool); te_mask[te_idx] = True
  347|             seg_te = rr[ma & te_mask]
  348|             t_ok = bool(seg_te.size >= 100 and np.sign(seg_te.mean()) == np.sign(best["exp"]))
  349|             verdict = ("synergistic" if lift >= 0.10 else
  350|                        "regime-conditional" if lift >= 0.04 else "none")
  351|             interactions.append(dict(pair=f"{fa} x {fb}", best_cell=best, interaction_lift=round(lift, 4),
  352|                                      temporal_stable=t_ok, verdict=verdict))
  353|     interactions.sort(key=lambda d: d["interaction_lift"], reverse=True)
  354| 
  355|     meta = dict(generated=datetime.now(timezone.utc).isoformat(), seed=SEED,
  356|                 depth_set=str(DEPTH.relative_to(ROOT)), depth_n=int(X.shape[0]),
  357|                 cross_instruments=list(inst_imp.keys()),
  358|                 full_model_r2_rr=round(full_r2, 4), full_model_auc_win=round(full_auc, 4),
  359|                 kendall_xinst_first_pair=None if not np.isfinite(ktau) else round(float(ktau), 4),
  360|                 floors=dict(activation=ACT_FLOOR, edge_support_n=N_FLOOR, cell_n=CELL_FLOOR))
  361|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  362|     json.dump(dict(meta=meta, features=rows, interactions=interactions),
  363|               open(OUT_JSON, "w", encoding="utf-8"), indent=2)
  364|     print(f"[write] {OUT_JSON.relative_to(ROOT)}")
  365|     write_md(meta, rows, interactions)
  366|     print(f"[write] {OUT_MD.relative_to(ROOT)}")
  367|     return 0

### scripts.research.edge_attribution_study:load  (scripts/research/edge_attribution_study.py:70-101)
   70| def load(path: Path, limit: int | None = None):
   71|     """Return (X[N,38], rr[N], win[N], ts[N]) from a jsonl of {features, rr_achieved, ...}."""
   72|     Xs, rr, win, ts = [], [], [], []
   73|     with open(path, encoding="utf-8") as fh:
   74|         for line in fh:
   75|             line = line.strip()
   76|             if not line:
   77|                 continue
   78|             try:
   79|                 d = json.loads(line)
   80|             except json.JSONDecodeError:
   81|                 continue
   82|             feats = d.get("features")
   83|             if not isinstance(feats, dict) or "rr_achieved" not in d:
   84|                 continue
   85|             try:
   86|                 vec = [float(feats[name]) for name in FEATURES]
   87|             except (KeyError, TypeError, ValueError):
   88|                 continue
   89|             r = d.get("rr_achieved")
   90|             if r is None:
   91|                 continue
   92|             r = float(r)
   93|             Xs.append(vec)
   94|             rr.append(r)
   95|             wf = d.get("win_flag")
   96|             win.append(int(wf) if wf is not None else (1 if r > 0 else 0))
   97|             ts.append(str(d.get("timestamp", "")))
   98|             if limit and len(Xs) >= limit:
   99|                 break
  100|     X = np.asarray(Xs, dtype=float)
  101|     return X, np.asarray(rr, float), np.asarray(win, int), np.asarray(ts, object)

### scripts.research.edge_attribution_study:spearman_vec  (scripts/research/edge_attribution_study.py:163-171)
  163| def spearman_vec(X, y):
  164|     out = np.zeros(NF)
  165|     for j in range(NF):
  166|         col = X[:, j]
  167|         if np.nanstd(col) == 0:
  168|             continue
  169|         rho, _ = spearmanr(col, y, nan_policy="omit")
  170|         out[j] = 0.0 if not np.isfinite(rho) else abs(rho)
  171|     return out

### scripts.research.edge_attribution_study:fit_score  (scripts/research/edge_attribution_study.py:174-185)
  174| def fit_score(Xtr, ytr, Xte, yte, kind):
  175|     if kind == "reg":
  176|         m = HistGradientBoostingRegressor(random_state=SEED, max_iter=120)
  177|         m.fit(Xtr, ytr)
  178|         return float(r2_score(yte, m.predict(Xte))), m
  179|     m = HistGradientBoostingClassifier(random_state=SEED, max_iter=120)
  180|     m.fit(Xtr, ytr)
  181|     proba = m.predict_proba(Xte)[:, 1]
  182|     try:
  183|         return float(roc_auc_score(yte, proba)), m
  184|     except ValueError:
  185|         return 0.5, m

### scripts.research.edge_attribution_study:decile_contrib  (scripts/research/edge_attribution_study.py:110-147)
  110| def decile_contrib(col, rr):
  111|     """PF spread + expectancy spread + edge-support N across deciles of `col`."""
  112|     finite = np.isfinite(col)
  113|     col, rr = col[finite], rr[finite]
  114|     if col.size < 50 or np.nanstd(col) == 0:
  115|         return dict(pf_spread=0.0, exp_spread=0.0, exp_monotonic=0.0, edge_support_n=0, edge_breadth=0.0)
  116|     try:
  117|         qs = np.quantile(col, np.linspace(0, 1, 11))
  118|         edges = np.unique(qs)
  119|         if edges.size < 3:
  120|             raise ValueError
  121|         bins = np.clip(np.digitize(col, edges[1:-1]), 0, edges.size - 2)
  122|     except Exception:
  123|         return dict(pf_spread=0.0, exp_spread=0.0, exp_monotonic=0.0, edge_support_n=0, edge_breadth=0.0)
  124|     overall = float(np.mean(rr))
  125|     pfs, exps, idxs, ns = [], [], [], []
  126|     edge_n = 0
  127|     for b in np.unique(bins):
  128|         m = bins == b
  129|         seg = rr[m]
  130|         if seg.size == 0:
  131|             continue
  132|         wins = seg[seg > 0].sum()
  133|         losses = -seg[seg < 0].sum()
  134|         pf = (wins / losses) if losses > 0 else (float("inf") if wins > 0 else 0.0)
  135|         e = float(seg.mean())
  136|         pfs.append(pf if math.isfinite(pf) else 5.0)   # cap inf for spread
  137|         exps.append(e); idxs.append(int(b)); ns.append(seg.size)
  138|         if abs(e - overall) >= EDGE_DECILE_THRESH:
  139|             edge_n += seg.size
  140|     if not exps:
  141|         return dict(pf_spread=0.0, exp_spread=0.0, exp_monotonic=0.0, edge_support_n=0, edge_breadth=0.0)
  142|     mono = 0.0
  143|     if len(exps) > 2:
  144|         rho, _ = spearmanr(idxs, exps)
  145|         mono = float(abs(rho)) if np.isfinite(rho) else 0.0
  146|     return dict(pf_spread=float(max(pfs) - min(pfs)), exp_spread=float(max(exps) - min(exps)),
  147|                 exp_monotonic=mono, edge_support_n=int(edge_n), edge_breadth=float(edge_n / rr.size))

### scripts.research.edge_attribution_study:activation_rate  (scripts/research/edge_attribution_study.py:150-160)
  150| def activation_rate(col):
  151|     finite = np.isfinite(col)
  152|     col = col[finite]
  153|     if col.size == 0:
  154|         return 0.0
  155|     vals, counts = np.unique(col, return_counts=True)
  156|     if vals.size <= 1:
  157|         return 0.0
  158|     # treat the modal value as the "default"; activation = fraction not at the mode
  159|     mode_frac = counts.max() / col.size
  160|     return float(1.0 - mode_frac)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.edge_attribution_study:write_md  scripts/research/edge_attribution_study.py:370  `def write_md(meta, rows, interactions):`
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): _subsample, _family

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


============================== PACKET D-0435 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0435 (tier D) - root scripts.research.emit_bar_structure_snapshots:main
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
### scripts.research.emit_bar_structure_snapshots:main  (scripts/research/emit_bar_structure_snapshots.py:47-128)
   47| def main() -> int:
   48|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   49|     ap.add_argument("--instrument", default="XAUUSD")
   50|     ap.add_argument("--config", default=V3, help=f"production config version (default {V3})")
   51|     ap.add_argument("--csv", default=None,
   52|                     help="corpus path RELATIVE to the repo root; default data/mt5/<INSTRUMENT>_M15.csv")
   53|     ap.add_argument("--out", default="logs/bar_structure",
   54|                     help="destination directory for the JSONL stream (relative to repo root)")
   55|     ap.add_argument("--no-parquet", action="store_true",
   56|                     help="skip the parquet projection even when pyarrow is available")
   57|     args = ap.parse_args()
   58| 
   59|     corpus_rel = args.csv or f"data/mt5/{args.instrument}_M15.csv"
   60|     if not (REPO / corpus_rel).exists():
   61|         raise SystemExit(f"corpus not found: {REPO / corpus_rel}")
   62| 
   63|     dest_dir = (REPO / args.out).resolve()
   64|     dest_dir.mkdir(parents=True, exist_ok=True)
   65|     dest = dest_dir / f"{args.instrument}_bar_structure.jsonl"
   66|     if dest.exists():
   67|         # Append-mode emission means a stale file would silently double the corpus. Refuse
   68|         # rather than clobber: the previous stream may already be cited by a measurement run.
   69|         raise SystemExit(
   70|             f"{dest} already exists. Move or delete it first -- this script will not overwrite "
   71|             "a stream that an existing measurement result may already cite."
   72|         )
   73| 
   74|     tmp = Path(tempfile.mkdtemp(prefix="bar_structure_"))
   75|     try:
   76|         stream_dir = tmp / "emit" / "logs" / "bar_structure"
   77| 
   78|         def _enable(cfg: dict) -> None:
   79|             if "bar_structure_snapshot" not in cfg:
   80|                 raise SystemExit(f"{args.config} has no bar_structure_snapshot section")
   81|             cfg["bar_structure_snapshot"]["enabled"] = True
   82|             cfg["bar_structure_snapshot"]["output_dir"] = str(stream_dir)
   83| 
   84|         print(f"config    : {args.config} (isolated root; ACTIVE_VERSION untouched)")
   85|         print(f"corpus    : {corpus_rel}")
   86|         root = build_config_root(REPO, tmp / "emit", args.config, mutate_config=_enable)
   87|         print("running backtest ...", flush=True)
   88|         result_dir = run_backtest(REPO, root, corpus_rel, args.instrument)
   89|         print(f"  ledger  : {result_dir}")
   90| 
   91|         produced = stream_dir / f"{args.instrument}_bar_structure.jsonl"
   92|         if not produced.exists():
   93|             raise SystemExit("no snapshot stream was produced (emission did not run)")
   94|         shutil.copy2(produced, dest)
   95|         rows = sum(1 for _ in dest.open(encoding="utf-8"))
   96|         size_mb = dest.stat().st_size / 1048576
   97|         print(f"  stream  : {dest}  ({rows:,} rows, {size_mb:,.1f} MB)")
   98|     finally:
   99|         shutil.rmtree(tmp, ignore_errors=True)
  100| 
  101|     if args.no_parquet:
  102|         print("  parquet : skipped (--no-parquet)")
  103|         return 0
  104| 
  105|     from utils.parquet_store import compact_jsonl, parquet_available, verify_projection
  106| 
  107|     if not parquet_available():
  108|         # Not an error: pyarrow is an optional extra (`pyproject.toml` [parquet]) and every
  109|         # read path degrades to JSONL. The record of truth is already written.
  110|         print("  parquet : SKIPPED -- pyarrow not installed (pip install 'pyarrow'); "
  111|               "JSONL is the system of record and is complete")
  112|         return 0
  113| 
  114|     print("  parquet : projecting ...", flush=True)
  115|     manifest = compact_jsonl(dest, partition_by="crt_state_after", compression="zstd")
  116|     report = verify_projection(dest)
  117|     if not report["ok"]:
  118|         # A projection that does not round-trip is deleted, not shipped. `parquet_store`'s own
  119|         # tests exist because a reordered flatten group scrambles vectors with no error
  120|         # anywhere -- a silently-wrong projection is strictly worse than none.
  121|         proj = Path(manifest["dest"]) if "dest" in manifest else None
  122|         if proj is not None and proj.exists():
  123|             shutil.rmtree(proj, ignore_errors=True) if proj.is_dir() else proj.unlink()
  124|         print(f"  parquet : FAILED verification ({report['mismatches']} mismatches) -- removed")
  125|         print(f"            first: {report.get('first_mismatch')}")
  126|         return 1
  127|     print(f"  parquet : OK, verified {report['rows']:,} rows round-trip clean")
  128|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.isolated_config_root:build_config_root  src/utils/isolated_config_root.py:75  `def build_config_root(`  - Create `root` as an isolated run root pinned to `version`.
- utils.isolated_config_root:run_backtest  src/utils/isolated_config_root.py:111  `def run_backtest(`  - Run `runtime.backtest_v2` inside `root`; return its result directory.
- utils.parquet_store:parquet_available  src/utils/parquet_store.py:84  `def parquet_available() -> bool:`  - True when pyarrow imported. Callers degrade to JSONL when False.
- utils.parquet_store:compact_jsonl  src/utils/parquet_store.py:442  `def compact_jsonl(`  - Build a Parquet projection of *src*. Returns the manifest.
- utils.parquet_store:verify_projection  src/utils/parquet_store.py:694  `def verify_projection(`  - Compare the projection record-for-record against the source. The correctness gate.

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


============================== PACKET D-0436 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0436 (tier D) - root scripts.research.emit_dual_construction_trace:main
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
### scripts.research.emit_dual_construction_trace:main  (scripts/research/emit_dual_construction_trace.py:59-166)
   59| def main() -> int:
   60|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   61|     ap.add_argument("--instrument", default="XAUUSD")
   62|     ap.add_argument("--csv", required=True,
   63|                     help="corpus path RELATIVE to the repo root (must be dataset-admitted)")
   64|     ap.add_argument("--out", default="logs/dual_construction",
   65|                     help="destination directory for both JSONL streams (relative to repo root)")
   66|     ap.add_argument("--keep", action="store_true", help="keep scratch roots for inspection")
   67|     args = ap.parse_args()
   68| 
   69|     corpus_rel = args.csv
   70|     if not (REPO / corpus_rel).exists():
   71|         raise SystemExit(f"corpus not found: {REPO / corpus_rel}")
   72| 
   73|     dest_dir = (REPO / args.out).resolve()
   74|     dest_dir.mkdir(parents=True, exist_ok=True)
   75|     dest_snapshot = dest_dir / f"{args.instrument}_bar_structure.jsonl"
   76|     dest_trace = dest_dir / f"{args.instrument}_crt_construction.jsonl"
   77|     for d in (dest_snapshot, dest_trace):
   78|         if d.exists():
   79|             raise SystemExit(
   80|                 f"{d} already exists -- move or delete it first. This script refuses to "
   81|                 "overwrite a stream an existing measurement may already cite."
   82|             )
   83| 
   84|     tmp = Path(tempfile.mkdtemp(prefix="dual_construction_"))
   85|     try:
   86|         print(f"corpus    : {corpus_rel}")
   87| 
   88|         print(f"\n[A] {V2} (active config, baseline) ...", flush=True)
   89|         root_a = build_config_root(REPO, tmp / "arm_a_v2_baseline", V2)
   90|         result_a = run_backtest(REPO, root_a, corpus_rel, args.instrument)
   91|         print(f"    ledger  : {result_a}")
   92| 
   93|         print(f"\n[B] {V4} (both emitters OFF) ...", flush=True)
   94|         root_b = build_config_root(REPO, tmp / "arm_b_v4_off", V4)
   95|         result_b = run_backtest(REPO, root_b, corpus_rel, args.instrument)
   96|         print(f"    ledger  : {result_b}")
   97| 
   98|         stream_dir = tmp / "arm_c_streams"
   99| 
  100|         def _enable(cfg: dict) -> None:
  101|             for section in ("bar_structure_snapshot", "crt_construction_trace"):
  102|                 if section not in cfg:
  103|                     raise SystemExit(f"{V4} has no {section} section")
  104|                 cfg[section]["enabled"] = True
  105|                 cfg[section]["output_dir"] = str(stream_dir)
  106| 
  107|         print(f"\n[C] {V4} (both emitters ON) ...", flush=True)
  108|         root_c = build_config_root(REPO, tmp / "arm_c_v4_on", V4, mutate_config=_enable)
  109|         result_c = run_backtest(REPO, root_c, corpus_rel, args.instrument)
  110|         print(f"    ledger  : {result_c}")
  111| 
  112|         print("\n=== decision-neutrality proof ===")
  113|         ok_ab = compare(result_a, result_b, args.instrument,
  114|                          "A (v2 baseline) vs B (v4 dual-construction, emitters OFF)",
  115|                          expect_version_stamp_differs=True)
  116|         ok_bc = compare(result_b, result_c, args.instrument,
  117|                          "B (v4 emitters OFF) vs C (v4 emitters ON)",
  118|                          expect_version_stamp_differs=False)
  119| 
  120|         produced_snapshot = stream_dir / f"{args.instrument}_bar_structure.jsonl"
  121|         produced_trace = stream_dir / f"{args.instrument}_crt_construction.jsonl"
  122|         for produced, dest in ((produced_snapshot, dest_snapshot), (produced_trace, dest_trace)):
  123|             if not produced.exists():
  124|                 raise SystemExit(f"non-vacuity FAILED: {produced.name} was not produced")
  125|             shutil.copy2(produced, dest)
  126| 
  127|         rows_snapshot = sum(1 for _ in dest_snapshot.open(encoding="utf-8"))
  128|         rows_trace = sum(1 for _ in dest_trace.open(encoding="utf-8"))
  129|         with (REPO / corpus_rel).open(encoding="utf-8") as f:
  130|             corpus_bars = sum(1 for _ in f) - 1  # minus header row
  131| 
  132|         print("\n=== non-vacuity ===")
  133|         print(f"  corpus bars           : {corpus_bars:,}")
  134|         snap_ok = rows_snapshot == corpus_bars
  135|         trace_ok = rows_trace == corpus_bars
  136|         print(f"  bar_structure rows    : {rows_snapshot:,}  {'OK' if snap_ok else 'MISMATCH'}")
  137|         print(f"  crt_construction rows : {rows_trace:,}  {'OK' if trace_ok else 'MISMATCH'}")
  138| 
  139|         summary = {
  140|             "instrument": args.instrument,
  141|             "corpus": corpus_rel,
  142|             "corpus_bars": corpus_bars,
  143|             "decision_neutral_a_vs_b": ok_ab,
  144|             "decision_neutral_b_vs_c": ok_bc,
  145|             "bar_structure_stream": str(dest_snapshot),
  146|             "bar_structure_rows": rows_snapshot,
  147|             "crt_construction_stream": str(dest_trace),
  148|             "crt_construction_rows": rows_trace,
  149|         }
  150|         print("\n" + json.dumps(summary, indent=2))
  151|         (dest_dir / f"{args.instrument}_dual_construction_run_summary.json").write_text(
  152|             json.dumps(summary, indent=2) + "\n", encoding="utf-8"
  153|         )
  154| 
  155|         if args.keep:
  156|             kept = dest_dir / "scratch_roots"
  157|             shutil.copytree(tmp, kept, dirs_exist_ok=True)
  158|             print(f"\nscratch roots kept at: {kept}")
  159| 
  160|         ok = ok_ab and ok_bc and snap_ok and trace_ok
  161|         if not ok:
  162|             print("\nFAILED -- see above")
  163|         return 0 if ok else 1
  164|     finally:
  165|         if not args.keep:
  166|             shutil.rmtree(tmp, ignore_errors=True)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.isolated_config_root:build_config_root  src/utils/isolated_config_root.py:75  `def build_config_root(`  - Create `root` as an isolated run root pinned to `version`.
- utils.isolated_config_root:run_backtest  src/utils/isolated_config_root.py:111  `def run_backtest(`  - Run `runtime.backtest_v2` inside `root`; return its result directory.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
compare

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


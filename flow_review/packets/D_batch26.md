EPIC-86 TIER D batch 26 (wave D1): 1 flows, ~692 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0151 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0151 (tier D) - root scripts.analysis.phase1_resolver_replay_sample_acquisition:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _inventory -> _load_phase1_bound_instruments -> _git_provenance -> _render_note -> _score_instrument -> _pool_and_score
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_resolver_replay_sample_acquisition:main  (scripts/analysis/phase1_resolver_replay_sample_acquisition.py:594-797)
  594| def main() -> int:
  595|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  596|     ap.add_argument("--out-dir", default=str(_OUT_DIR))
  597|     ap.add_argument(
  598|         "--skip-replay",
  599|         action="store_true",
  600|         help="Reuse prior Phase-1 collapses.json for XAUUSD when present (inventory still live).",
  601|     )
  602|     args = ap.parse_args()
  603|     out_dir = Path(args.out_dir)
  604|     out_dir.mkdir(parents=True, exist_ok=True)
  605| 
  606|     inventory = _inventory()
  607|     inv_path = out_dir / "inventory.json"
  608|     inv_path.write_text(json.dumps(inventory, indent=2), encoding="utf-8")
  609|     print("=== INVENTORY ===")
  610|     print(f"Phase-1 runnable: {inventory['phase1_runnable']}")
  611|     print(f"Present unbound:  {inventory['present_unbound_siblings']}")
  612|     print(f"Wrote {inv_path}")
  613| 
  614|     if not _COST_MANIFEST.is_file():
  615|         print(f"BLOCKER: SEM-015 cost manifest missing at {_COST_MANIFEST}")
  616|         return 2
  617| 
  618|     try:
  619|         cost_model = ComponentCostModel.from_manifest(
  620|             json.loads(_COST_MANIFEST.read_text(encoding="utf-8")),
  621|             instrument="XAUUSD",
  622|             source=_COST_MANIFEST.name,
  623|         )
  624|     except UnmeasuredCostError as exc:
  625|         print(f"BLOCKER: SEM-015 cost model unusable — {exc}")
  626|         return 2
  627| 
  628|     runnable = [
  629|         s for s in inventory["instruments"] if s["phase1_runnable_for_resolver_object"]
  630|     ]
  631|     if not runnable:
  632|         print("BLOCKER: no Phase-1-runnable instruments for this resolver object.")
  633|         # Still write a blocker artifact + note.
  634|         artifact = {
  635|             "artifact": "phase1_resolver_replay_sample_acquisition",
  636|             "generated_at": datetime.now(timezone.utc).isoformat(),
  637|             "claim_class": "DESCRIPTIVE_ONLY",
  638|             "economic_claims_allowed": False,
  639|             "object_definition_unchanged": True,
  640|             "inventory": inventory,
  641|             "per_instrument": [],
  642|             "pooled": {
  643|                 "n_shadow_exp_collapses_pooled": 0,
  644|                 "n_ge_30": False,
  645|                 "collapses_pooled": [],
  646|                 "scoreboard_pooled": {},
  647|                 "always_long_per_instrument": {},
  648|                 "case_call": {"case": "D", "reason": "no runnable Phase-1 instruments"},
  649|             },
  650|             "blocker": "only_xauusd_phase1_but_incomplete_or_none_runnable",
  651|             "paths": {"scoreboard": str(out_dir / "scoreboard.json"), "collapses_pooled": str(out_dir / "collapses_pooled.json")},
  652|             "forbidden_work_confirmation": {
  653|                 "continuous_disp_to_expansion_flipped": False,
  654|                 "choch_wired": False,
  655|                 "occupancy_reopened": False,
  656|                 "parity_optimized": False,
  657|                 "april_offsession_reclassified": False,
  658|                 "tv_forensic_as_occupancy_adjudicator": False,
  659|                 "economic_promotion": False,
  660|                 "expanded_to_148_expansion_entries": False,
  661|                 "unbound_csvs_treated_as_phase1": False,
  662|             },
  663|             "provenance": {**_git_provenance()},
  664|         }
  665|         (out_dir / "scoreboard.json").write_text(
  666|             json.dumps(artifact, indent=2, default=str), encoding="utf-8"
  667|         )
  668|         (out_dir / "collapses_pooled.json").write_text("[]", encoding="utf-8")
  669|         _NOTE_PATH.write_text(_render_note(artifact), encoding="utf-8")
  670|         return 2
  671| 
  672|     per_instrument: list[dict] = []
  673|     always_long_by_inst: dict = {}
  674|     for s in runnable:
  675|         sym = s["instrument"]
  676|         # Cost model is XAUUSD-only today; runnable gate already requires SEM-015 for sym.
  677|         if sym != "XAUUSD":
  678|             print(
  679|                 f"BLOCKER: {sym} marked runnable but no instrument-specific SEM-015 "
  680|                 "loader wired — refusing to apply XAUUSD costs to non-XAU."
  681|             )
  682|             continue
  683|         result = _score_instrument(
  684|             instrument=sym,
  685|             csv_path=Path(s["csv_path"]),
  686|             bar_matrix=Path(s["bar_matrix_path"]),
  687|             out_dir=out_dir,
  688|             cost_model=cost_model,
  689|             skip_replay=args.skip_replay,
  690|             prior_collapses_path=_PRIOR_COLLAPSES,
  691|         )
  692|         always_long_by_inst[sym] = result["scoreboard"]["Always-Long"]
  693|         # Drop bulky nets from persisted per-instrument view (nets remain on collapses).
  694|         slim = {k: v for k, v in result.items() if k not in ("memory_nets", "trendbias_nets")}
  695|         per_instrument.append(slim)
  696| 
  697|     pooled = _pool_and_score(per_instrument, always_long_by_inst)
  698|     collapses_pooled_path = out_dir / "collapses_pooled.json"
  699|     collapses_pooled_path.write_text(
  700|         json.dumps(pooled["collapses_pooled"], indent=2, default=str), encoding="utf-8"
  701|     )
  702| 
  703|     artifact = {
  704|         "artifact": "phase1_resolver_replay_sample_acquisition",
  705|         "generated_at": datetime.now(timezone.utc).isoformat(),
  706|         "claim_class": "DESCRIPTIVE_ONLY",
  707|         "economic_claims_allowed": False,
  708|         "authority": "none",
  709|         "object_definition_unchanged": True,
  710|         "standing_contract": {
  711|             "unit": "ENTRY",
  712|             "corpus": "Phase-1",
  713|             "horizon": "H20",
  714|             "cost": "SEM-015 TIMEOUT",
  715|             "control": "Always-Long stride H20 (per-instrument)",
  716|             "resolver_memory": "SHADOW→EXP + pending_displacement_dir (strict_memory)",
  717|             "resolver_trendbias": "SHADOW→EXP + trend_bias sign",
  718|             "outputs": ["n", "coverage_pct", "expectancy", "PF", "win_rate"],
  719|         },
  720|         "forbidden_work_confirmation": {
  721|             "continuous_disp_to_expansion_flipped": False,
  722|             "choch_wired": False,
  723|             "occupancy_reopened": False,
  724|             "parity_optimized": False,
  725|             "april_offsession_reclassified": False,
  726|             "tv_forensic_as_occupancy_adjudicator": False,
  727|             "economic_promotion": False,
  728|             "expanded_to_148_expansion_entries": False,
  729|             "unbound_csvs_treated_as_phase1": False,
  730|         },
  731|         "provenance": {
  732|             **_git_provenance(),
  733|             "cost_model_provenance": cost_model.provenance(),
  734|             "config_version": ev.PROD_VERSION,
  735|             "horizon": ev.HORIZON,
  736|             "always_long_stride": ev.STRIDE,
  737|             "prior_collapses_reused": bool(args.skip_replay),
  738|         },
  739|         "inventory": inventory,
  740|         "per_instrument": [
  741|             {
  742|                 **{k: v for k, v in inst.items() if k != "collapses"},
  743|                 "n_shadow_exp_collapses": inst["n_shadow_exp_collapses"],
  744|             }
  745|             for inst in per_instrument
  746|         ],
  747|         "pooled": {
  748|             **{k: v for k, v in pooled.items() if k != "collapses_pooled"},
  749|             "collapses_pooled_path": str(collapses_pooled_path),
  750|         },
  751|         "paths": {
  752|             "scoreboard": str(out_dir / "scoreboard.json"),
  753|             "scoreboard_md": str(out_dir / "scoreboard.md"),
  754|             "collapses_pooled": str(collapses_pooled_path),
  755|             "inventory": str(inv_path),
  756|             "note": str(_NOTE_PATH),
  757|         },
  758|         "cases_rubric": ev.CASES_RUBRIC,
  759|     }
  760|     # Attach collapses into per_instrument persistence separately already via collapses_*.json
  761|     assert_no_claim_keys(artifact)
  762| 
  763|     scoreboard_path = out_dir / "scoreboard.json"
  764|     scoreboard_path.write_text(json.dumps(artifact, indent=2, default=str), encoding="utf-8")
  765| 
  766|     note = _render_note(
  767|         {
  768|             **artifact,
  769|             "per_instrument": per_instrument,
  770|             "pooled": pooled,
  771|         }
  772|     )
  773|     md_path = out_dir / "scoreboard.md"
  774|     md_path.write_text(note, encoding="utf-8")
  775|     _NOTE_PATH.parent.mkdir(parents=True, exist_ok=True)
  776|     _NOTE_PATH.write_text(note, encoding="utf-8")
  777| 
  778|     print("\n=== SAMPLE ACQUISITION SCOREBOARD ===")
  779|     print(f"Pooled SHADOW→EXP n: {pooled['n_shadow_exp_collapses_pooled']}  n>=30={pooled['n_ge_30']}")
  780|     mem = pooled["scoreboard_pooled"]["Resolver-Memory"]
  781|     tb = pooled["scoreboard_pooled"]["Resolver-TrendBias"]
  782|     print(
  783|         f"Memory    n={mem['n']} E={mem['expectancy']} PF={mem['PF']} WR={mem['win_rate']} power={mem['power']}"
  784|     )
  785|     print(
  786|         f"TrendBias n={tb['n']} E={tb['expectancy']} PF={tb['PF']} WR={tb['win_rate']} power={tb['power']}"
  787|     )
  788|     for sym, al in pooled["always_long_per_instrument"].items():
  789|         print(
  790|             f"Always-Long[{sym}] n={al['n']} E={al['expectancy']} PF={al['PF']} WR={al['win_rate']} power={al['power']}"
  791|         )
  792|     print(f"Case call: {pooled['case_call']['case']}")
  793|     print(f"JSON: {scoreboard_path}")
  794|     print(f"MD:   {md_path}")
  795|     print(f"NOTE: {_NOTE_PATH}")
  796|     print("DESCRIPTIVE ONLY — economic_claims_allowed=false — object unchanged.")
  797|     return 0

### scripts.analysis.phase1_resolver_replay_sample_acquisition:_inventory  (scripts/analysis/phase1_resolver_replay_sample_acquisition.py:141-234)
  141| def _inventory() -> dict:
  142|     """Full inventory: Phase-1 bound vs sibling unbound CSVs + readiness gates."""
  143|     phase1 = _load_phase1_bound_instruments()
  144|     phase1_syms = {p["symbol"] for p in phase1}
  145| 
  146|     siblings: list[dict] = []
  147|     for sym in _SIBLING_PROBE:
  148|         csv_path = _MT5_DIR / f"{sym}_M15.csv"
  149|         bm_path = _BAR_MATRIX_ROOT / f"{sym}_M15" / "bar_matrix.parquet"
  150|         cost_ok = sym == "XAUUSD" and _COST_MANIFEST.is_file()
  151|         # Only XAUUSD has a measured SEM-015 manifest in-repo today.
  152|         entry = {
  153|             "instrument": sym,
  154|             "csv_present": csv_path.is_file(),
  155|             "csv_path": str(csv_path) if csv_path.is_file() else None,
  156|             "csv_sha256": _sha256_file(csv_path) if csv_path.is_file() else None,
  157|             "bar_matrix_present": bm_path.is_file(),
  158|             "bar_matrix_path": str(bm_path) if bm_path.is_file() else None,
  159|             "sem015_cost_manifest_present": cost_ok,
  160|             "phase1_bound": sym in phase1_syms,
  161|             "phase1_dataset_id": next(
  162|                 (p["dataset_id"] for p in phase1 if p["symbol"] == sym), None
  163|             ),
  164|         }
  165|         if entry["csv_present"]:
  166|             # date span (first/last data line) — descriptive inventory only
  167|             try:
  168|                 from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot
  169|                 _c = _corpus_load(csv_path, sequence_check=False)
  170|                 if _c.n_rows >= 1:
  171|                     entry["csv_rows"] = _c.n_rows
  172|                     entry["csv_start"] = _c.start
  173|                     entry["csv_end"] = _c.end
  174|             except Exception as exc:
  175|                 entry["csv_span_error"] = str(exc)
  176| 
  177|         runnable = (
  178|             entry["phase1_bound"]
  179|             and entry["csv_present"]
  180|             and entry["bar_matrix_present"]
  181|             and entry["sem015_cost_manifest_present"]
  182|         )
  183|         entry["phase1_runnable_for_resolver_object"] = runnable
  184|         if not runnable:
  185|             blockers = []
  186|             if not entry["phase1_bound"]:
  187|                 blockers.append("not_in_phase1_dataset_identity_registry")
  188|             if not entry["csv_present"]:
  189|                 blockers.append("missing_m15_csv")
  190|             if not entry["bar_matrix_present"]:
  191|                 blockers.append("missing_bar_matrix_parquet_trend_bias")
  192|             if not entry["sem015_cost_manifest_present"]:
  193|                 blockers.append("missing_sem015_cost_manifest_for_instrument")
  194|             entry["blockers"] = blockers
  195|             entry["status"] = (
  196|                 "PHASE1_RUNNABLE"
  197|                 if runnable
  198|                 else ("PHASE1_BOUND_BUT_INCOMPLETE" if entry["phase1_bound"] else "PRESENT_UNBOUND")
  199|             )
  200|         else:
  201|             entry["blockers"] = []
  202|             entry["status"] = "PHASE1_RUNNABLE"
  203|         siblings.append(entry)
  204| 
  205|     how_xau = (
  206|         "XAUUSD was chosen because it is the sole Phase-1 bound Dataset Identity "
  207|         "(dataset_id=XAUUSD_MT5_PHASE1_20260521) in docs/governance/dataset_identity_registry.json; "
  208|         "the existing replay defaults (_DEFAULT_CSV / bar_matrix / SEM-015 XAUUSD cost manifest) "
  209|         "all pin that same admitted artifact (sha256 4d73f5ce…). "
  210|         "Sibling MT5 M15 CSVs share a similar calendar window but are unbound "
  211|         "(path_passthrough only) and lack Phase-1 dataset records, bar_matrix, and SEM-015 costs."
  212|     )
  213| 
  214|     return {
  215|         "how_xauusd_was_chosen": how_xau,
  216|         "phase1_bound_datasets": phase1,
  217|         "instruments": siblings,
  218|         "phase1_runnable": [s["instrument"] for s in siblings if s["phase1_runnable_for_resolver_object"]],
  219|         "present_unbound_siblings": [
  220|             s["instrument"] for s in siblings if s["status"] == "PRESENT_UNBOUND"
  221|         ],
  222|         "acquisition_required_to_extend_n": [
  223|             "Admit a new Dataset Identity record under docs/governance/datasets/ "
  224|             "with dataset_id matching *_PHASE1_* and register it in dataset_identity_registry.json "
  225|             "(do not silently treat unbound CSVs as Phase-1).",
  226|             "Canonical admitted M15 CSV at the bound path (native_fetch; hash-bound).",
  227|             "Build results/research/bar_matrix/<SYM>_M15/bar_matrix.parquet for trend_bias + atr_abs "
  228|             "(same SEM-018 surface used by Resolver-TrendBias / Always-Long).",
  229|             "Measure SEM-015 ComponentCostModel for that instrument (do not reuse XAUUSD oz costs on FX).",
  230|             "Re-run this sample_acquisition wrapper to pool SHADOW→EXP collapses with instrument tags.",
  231|             "Object definition stays SHADOW→EXP + pending_displacement_dir / trend_bias sign — "
  232|             "do not harvest the 148 EXPANSION entries.",
  233|         ],
  234|     }

### scripts.analysis.phase1_resolver_replay_sample_acquisition:_load_phase1_bound_instruments  (scripts/analysis/phase1_resolver_replay_sample_acquisition.py:112-138)
  112| def _load_phase1_bound_instruments() -> list[dict]:
  113|     """Return Phase-1 bound dataset records from the identity registry."""
  114|     reg = json.loads(_REGISTRY.read_text(encoding="utf-8"))
  115|     out: list[dict] = []
  116|     for row in reg.get("datasets", []):
  117|         did = str(row.get("dataset_id", ""))
  118|         if "PHASE1" not in did.upper():
  119|             continue
  120|         record_rel = row.get("record")
  121|         record_path = _ROOT / record_rel if record_rel else _DATASETS_DIR / f"{did}.json"
  122|         rec = json.loads(record_path.read_text(encoding="utf-8")) if record_path.is_file() else {}
  123|         canon = rec.get("canonical_artifact") or {}
  124|         csv_rel = canon.get("path") or f"data/mt5/{row.get('symbol')}_M15.csv"
  125|         out.append(
  126|             {
  127|                 "dataset_id": did,
  128|                 "symbol": row.get("symbol") or rec.get("symbol"),
  129|                 "record": str(record_path),
  130|                 "csv_path": str(_ROOT / csv_rel),
  131|                 "csv_sha256_bound": canon.get("sha256"),
  132|                 "decision_status": rec.get("decision_status"),
  133|                 "rows_bound": canon.get("rows"),
  134|                 "start": canon.get("start"),
  135|                 "end": canon.get("end"),
  136|             }
  137|         )
  138|     return out

### scripts.analysis.phase1_resolver_replay_sample_acquisition:_git_provenance  (scripts/analysis/phase1_resolver_replay_sample_acquisition.py:94-109)
   94| def _git_provenance() -> dict:
   95|     try:
   96|         sha = subprocess.check_output(
   97|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT), text=True
   98|         ).strip()
   99|     except Exception:
  100|         sha = None
  101|     try:
  102|         dirty = bool(
  103|             subprocess.check_output(
  104|                 ["git", "status", "--porcelain"], cwd=str(_ROOT), text=True
  105|             ).strip()
  106|         )
  107|     except Exception:
  108|         dirty = None
  109|     return {"git_sha": sha, "tree_dirty": dirty}

### scripts.analysis.phase1_resolver_replay_sample_acquisition:_render_note  (scripts/analysis/phase1_resolver_replay_sample_acquisition.py:444-591)
  444| def _render_note(artifact: dict) -> str:
  445|     inv = artifact["inventory"]
  446|     pooled = artifact["pooled"]
  447|     lines = [
  448|         "# Phase-1 resolver replay — sample acquisition note",
  449|         "",
  450|         "**Claim class:** DESCRIPTIVE_ONLY · `economic_claims_allowed: false` · authority: none",
  451|         "",
  452|         "**Object definition unchanged:** Unit=ENTRY · Corpus=Phase-1 · Horizon=H20 · "
  453|         "Cost=SEM-015 TIMEOUT · Control=Always-Long stride H20 · "
  454|         "Resolver-Memory = SHADOW→EXP + `pending_displacement_dir` (strict_memory) · "
  455|         "Resolver-TrendBias = SHADOW→EXP + `trend_bias` sign. "
  456|         "No widening to the 148 EXPANSION entries; no forbidden work.",
  457|         "",
  458|         "## How XAUUSD was chosen",
  459|         "",
  460|         inv["how_xauusd_was_chosen"],
  461|         "",
  462|         "## Inventory (Phase-1 vs siblings)",
  463|         "",
  464|         "| Instrument | Phase-1 bound | CSV | bar_matrix | SEM-015 cost | Status | Blockers |",
  465|         "|---|---|---|---|---|---|---|",
  466|     ]
  467|     for s in inv["instruments"]:
  468|         lines.append(
  469|             f"| {s['instrument']} | {s['phase1_bound']} | {s['csv_present']} | "
  470|             f"{s['bar_matrix_present']} | {s['sem015_cost_manifest_present']} | "
  471|             f"{s['status']} | {', '.join(s.get('blockers') or []) or '—'} |"
  472|         )
  473|     lines += [
  474|         "",
  475|         f"**Phase-1 runnable for this object:** {inv['phase1_runnable'] or '(none)'}",
  476|         f"**Present unbound siblings (NOT scored as Phase-1):** {inv['present_unbound_siblings']}",
  477|         "",
  478|         "## Per-instrument SHADOW→EXP n",
  479|         "",
  480|         "| Instrument | n_collapses | Memory n | TrendBias n | Always-Long n | Always-Long E | Case vs own AL | power (Memory) |",
  481|         "|---|---:|---:|---:|---:|---:|---|---|",
  482|     ]
  483|     for inst in artifact["per_instrument"]:
  484|         sb = inst["scoreboard"]
  485|         cc = inst["case_call_vs_own_always_long"]
  486|         al = sb["Always-Long"]
  487|         e = f"{al['expectancy']:+.6f}" if al["expectancy"] is not None else "n/a"
  488|         lines.append(
  489|             f"| {inst['instrument']} | {inst['n_shadow_exp_collapses']} | "
  490|             f"{sb['Resolver-Memory']['n']} | {sb['Resolver-TrendBias']['n']} | "
  491|             f"{al['n']} | {e} | {cc['case']} | {sb['Resolver-Memory']['power']} |"
  492|         )
  493| 
  494|     mem = pooled["scoreboard_pooled"]["Resolver-Memory"]
  495|     tb = pooled["scoreboard_pooled"]["Resolver-TrendBias"]
  496|     cc = pooled["case_call"]
  497|     lines += [
  498|         "",
  499|         "## Pooled resolver scoreboard (Memory / TrendBias)",
  500|         "",
  501|         f"**Pooled n (SHADOW→EXP collapses):** {pooled['n_shadow_exp_collapses_pooled']}",
  502|         f"**n ≥ 30 reached:** {pooled['n_ge_30']}",
  503|         "",
  504|         "| Arm | n | coverage % | expectancy | PF | win rate | power |",
  505|         "|---|---:|---:|---:|---:|---:|---|",
  506|     ]
  507|     for key, r in (
  508|         ("Resolver-Memory", mem),
  509|         ("Resolver-TrendBias", tb),
  510|     ):
  511|         e = f"{r['expectancy']:+.6f}" if r["expectancy"] is not None else "n/a"
  512|         pf = f"{r['PF']:.4f}" if r["PF"] is not None else "n/a"
  513|         wr = f"{r['win_rate']:.4f}" if r["win_rate"] is not None else "n/a"
  514|         lines.append(
  515|             f"| {key} | {r['n']} | {r['coverage_pct']:.2f} | {e} | {pf} | {wr} | {r['power']} |"
  516|         )
  517| 
  518|     lines += [
  519|         "",
  520|         "### Always-Long controls (per-instrument; not pooled into resolver n)",
  521|         "",
  522|         "| Instrument | n | coverage % | expectancy | PF | win rate | power |",
  523|         "|---|---:|---:|---:|---:|---:|---|",
  524|     ]
  525|     for sym, r in pooled["always_long_per_instrument"].items():
  526|         e = f"{r['expectancy']:+.6f}" if r["expectancy"] is not None else "n/a"
  527|         pf = f"{r['PF']:.4f}" if r["PF"] is not None else "n/a"
  528|         wr = f"{r['win_rate']:.4f}" if r["win_rate"] is not None else "n/a"
  529|         lines.append(
  530|             f"| Always-Long ({sym}) | {r['n']} | {r['coverage_pct']:.2f} | {e} | {pf} | {wr} | {r['power']} |"
  531|         )
  532| 
  533|     lines += [
  534|         "",
  535|         "## Cases A–D (interpretive only)",
  536|         "",
  537|         f"**Case call (pooled resolver vs Always-Long reference `{cc.get('always_long_reference')}`): {cc['case']}**",
  538|         "",
  539|         f"- Memory expectancy: `{cc.get('memory_expectancy')}`",
  540|         f"- TrendBias expectancy: `{cc.get('trendbias_expectancy')}`",
  541|         f"- Always-Long expectancy (reference): `{cc.get('always_long_expectancy')}`",
  542|         f"- Memory beats control: `{cc.get('memory_beats_control')}`",
  543|         f"- TrendBias beats control: `{cc.get('trendbias_beats_control')}`",
  544|         "",
  545|         cc.get("rubric", ""),
  546|         "",
  547|         cc.get("note", ""),
  548|         "",
  549|         f"**Power labels:** Memory=`{mem['power']}`, TrendBias=`{tb['power']}` "
  550|         f"(MIN_N_LABEL={ev.MIN_N_LABEL}). economic_claims_allowed=false.",
  551|         "",
  552|         "## Blocker (if n < 30)",
  553|         "",
  554|     ]
  555|     if not pooled["n_ge_30"]:
  556|         lines += [
  557|             f"Only Phase-1-runnable instrument(s): **{inv['phase1_runnable']}**. "
  558|             f"Pooled SHADOW→EXP n={pooled['n_shadow_exp_collapses_pooled']} < 30.",
  559|             "",
  560|             "Sibling M15 CSVs exist on disk (EURUSD, GBPUSD, AUDUSD, USDJPY, EURCAD) with a "
  561|             "similar 2024-05→2026-05 window, but they are **not** Phase-1 Dataset Identities. "
  562|             "Treating them as Phase-1 would invent corpora. Missing for each unbound sibling: "
  563|             "dataset identity admission, bar_matrix (trend_bias), and instrument-specific SEM-015 cost.",
  564|             "",
  565|             "### What acquisition would require (new data / admission — not invented here)",
  566|             "",
  567|         ]
  568|         for item in inv["acquisition_required_to_extend_n"]:
  569|             lines.append(f"- {item}")
  570|     else:
  571|         lines.append("n ≥ 30 reached under the same object; still DESCRIPTIVE_ONLY unless gates explicitly allow.")
  572| 
  573|     lines += [
  574|         "",
  575|         "## Forbidden-work confirmation",
  576|         "",
  577|         "All forbidden flags in the JSON artifact are `false`.",
  578|         "",
  579|         "## Artifacts",
  580|         "",
  581|         f"- Inventory + scoreboard JSON: `{artifact['paths']['scoreboard']}`",
  582|         f"- Pooled collapses: `{artifact['paths']['collapses_pooled']}`",
  583|         f"- This note: `{_NOTE_PATH}`",
  584|         "",
  585|         f"generated_at (UTC): `{artifact['generated_at']}`",
  586|         "",
  587|         "---",
  588|         "No economic promotion. Object unchanged. Measure-before-promote. Cases A–D only.",
  589|         "",
  590|     ]
  591|     return "\n".join(lines)

### scripts.analysis.phase1_resolver_replay_sample_acquisition:_score_instrument  (scripts/analysis/phase1_resolver_replay_sample_acquisition.py:237-367)
  237| def _score_instrument(
  238|     *,
  239|     instrument: str,
  240|     csv_path: Path,
  241|     bar_matrix: Path,
  242|     out_dir: Path,
  243|     cost_model: ComponentCostModel,
  244|     skip_replay: bool,
  245|     prior_collapses_path: Optional[Path],
  246| ) -> dict:
  247|     """Run (or reuse) SHADOW→EXP capture and score Memory / TrendBias / Always-Long."""
  248|     collapses_path = out_dir / f"collapses_{instrument}.json"
  249|     if skip_replay and prior_collapses_path and prior_collapses_path.is_file() and instrument == "XAUUSD":
  250|         collapses = json.loads(prior_collapses_path.read_text(encoding="utf-8"))
  251|         print(f"[{instrument}] reused prior collapses: n={len(collapses)} from {prior_collapses_path}")
  252|     elif skip_replay and collapses_path.is_file():
  253|         collapses = json.loads(collapses_path.read_text(encoding="utf-8"))
  254|         print(f"[{instrument}] reused collapses: n={len(collapses)} from {collapses_path}")
  255|     else:
  256|         print(f"[{instrument}] running SHADOW→EXP collapse replay...")
  257|         collapses = ev.run_shadow_collapse_replay(csv_path, instrument, out_dir)
  258|         print(f"[{instrument}] captured collapses: n={len(collapses)}")
  259| 
  260|     for ep in collapses:
  261|         ep["instrument"] = instrument
  262| 
  263|     collapses_path.write_text(json.dumps(collapses, indent=2), encoding="utf-8")
  264| 
  265|     trend_by_ts, atr_by_ts = ev._load_trend_bias_by_ts(bar_matrix)
  266|     corpus = load_corpus(csv_path)
  267| 
  268|     for ep in collapses:
  269|         key = ev._normalize_ts(ep["timestamp"])
  270|         ep["trend_bias"] = trend_by_ts.get(key)
  271|         ep["trend_bias_ts_key"] = key
  272|         if ep.get("atr_abs") is None:
  273|             ep["atr_abs"] = atr_by_ts.get(key)
  274|         ep["memory_direction"] = ev._dir_to_long_short(ep.get("pending_displacement_dir"))
  275|         ep["trendbias_direction"] = ev._tb_to_long_short(ep.get("trend_bias"))
  276| 
  277|     n_universe = len(collapses)
  278| 
  279|     mem_nets: list[float] = []
  280|     mem_eligible = 0
  281|     for ep in collapses:
  282|         d = ep["memory_direction"]
  283|         if d is None:
  284|             ep["memory_skip"] = "no_pending_displacement_dir"
  285|             continue
  286|         mem_eligible += 1
  287|         atr = ep.get("atr_abs")
  288|         if not atr or atr <= 0:
  289|             ep["memory_skip"] = "no_atr"
  290|             continue
  291|         net = ev._net_r(corpus, ep["candle_index"], d, float(atr), cost_model)
  292|         if net is None:
  293|             ep["memory_skip"] = "horizon_truncated"
  294|             continue
  295|         ep["memory_net_R"] = net
  296|         ep["memory_skip"] = None
  297|         mem_nets.append(net)
  298| 
  299|     tb_nets: list[float] = []
  300|     tb_eligible = 0
  301|     for ep in collapses:
  302|         d = ep["trendbias_direction"]
  303|         if d is None:
  304|             ep["trendbias_skip"] = "trend_bias_zero_or_missing"
  305|             continue
  306|         tb_eligible += 1
  307|         atr = ep.get("atr_abs")
  308|         if not atr or atr <= 0:
  309|             ep["trendbias_skip"] = "no_atr"
  310|             continue
  311|         net = ev._net_r(corpus, ep["candle_index"], d, float(atr), cost_model)
  312|         if net is None:
  313|             ep["trendbias_skip"] = "horizon_truncated"
  314|             continue
  315|         ep["trendbias_net_R"] = net
  316|         ep["trendbias_skip"] = None
  317|         tb_nets.append(net)
  318| 
  319|     atr_by_index: dict[int, float] = {}
  320|     for i, row in enumerate(corpus):
  321|         key = row["ts"].strftime("%Y-%m-%d %H:%M:%S")
  322|         if key in atr_by_ts:
  323|             atr_by_index[i] = atr_by_ts[key]
  324| 
  325|     al_nets: list[float] = []
  326|     al_universe = 0
  327|     for i in range(len(corpus)):
  328|         if (i % ev.STRIDE) != 0:
  329|             continue
  330|         al_universe += 1
  331|         atr = atr_by_index.get(i)
  332|         if not atr or atr <= 0:
  333|             continue
  334|         net = ev._net_r(corpus, i, "LONG", float(atr), cost_model)
  335|         if net is None:
  336|             continue
  337|         al_nets.append(net)
  338| 
  339|     mem_row = ev._scoreboard_row(
  340|         "Resolver-Memory", mem_nets, n_universe=n_universe, n_eligible=mem_eligible
  341|     )
  342|     tb_row = ev._scoreboard_row(
  343|         "Resolver-TrendBias", tb_nets, n_universe=n_universe, n_eligible=tb_eligible
  344|     )
  345|     al_row = ev._scoreboard_row(
  346|         "Always-Long", al_nets, n_universe=al_universe, n_eligible=al_universe
  347|     )
  348|     # Per-instrument case vs its own Always-Long (label clearly; pooled case separate).
  349|     case_call = ev._call_case(mem_row, tb_row, al_row)
  350| 
  351|     return {
  352|         "instrument": instrument,
  353|         "csv_path": str(csv_path),
  354|         "csv_sha256": _sha256_file(csv_path),
  355|         "bar_matrix": str(bar_matrix),
  356|         "n_shadow_exp_collapses": n_universe,
  357|         "collapses": collapses,
  358|         "scoreboard": {
  359|             "Resolver-Memory": mem_row,
  360|             "Resolver-TrendBias": tb_row,
  361|             "Always-Long": al_row,
  362|         },
  363|         "case_call_vs_own_always_long": case_call,
  364|         "memory_nets": mem_nets,
  365|         "trendbias_nets": tb_nets,
  366|         "always_long": al_row,
  367|     }

### scripts.analysis.phase1_resolver_replay_sample_acquisition:_pool_and_score  (scripts/analysis/phase1_resolver_replay_sample_acquisition.py:370-441)
  370| def _pool_and_score(per_inst: list[dict], always_long_by_inst: dict) -> dict:
  371|     """Pool Memory/TrendBias collapses; keep Always-Long per-instrument."""
  372|     pooled_collapses: list[dict] = []
  373|     mem_nets: list[float] = []
  374|     tb_nets: list[float] = []
  375|     for inst in per_inst:
  376|         for ep in inst["collapses"]:
  377|             pooled_collapses.append(ep)
  378|             if ep.get("memory_net_R") is not None and ep.get("memory_skip") is None:
  379|                 mem_nets.append(float(ep["memory_net_R"]))
  380|             if ep.get("trendbias_net_R") is not None and ep.get("trendbias_skip") is None:
  381|                 tb_nets.append(float(ep["trendbias_net_R"]))
  382| 
  383|     n_universe = len(pooled_collapses)
  384|     mem_eligible = sum(
  385|         1 for ep in pooled_collapses if ep.get("memory_direction") is not None
  386|     )
  387|     tb_eligible = sum(
  388|         1 for ep in pooled_collapses if ep.get("trendbias_direction") is not None
  389|     )
  390| 
  391|     mem_row = ev._scoreboard_row(
  392|         "Resolver-Memory", mem_nets, n_universe=n_universe, n_eligible=mem_eligible
  393|     )
  394|     tb_row = ev._scoreboard_row(
  395|         "Resolver-TrendBias", tb_nets, n_universe=n_universe, n_eligible=tb_eligible
  396|     )
  397| 
  398|     # Prefer per-instrument Always-Long; report pooled resolver n vs each control.
  399|     # For case call when only one instrument: use that instrument's Always-Long.
  400|     # When multiple: case call vs each control is reported; primary case uses
  401|     # equal-weight mean of per-instrument Always-Long expectancies as a
  402|     # DESCRIPTIVE label only (not a promotion gate).
  403|     al_rows = always_long_by_inst
  404|     if len(al_rows) == 1:
  405|         al_primary_key = next(iter(al_rows))
  406|         al_primary = al_rows[al_primary_key]
  407|         case_call = ev._call_case(mem_row, tb_row, al_primary)
  408|         case_call["always_long_reference"] = al_primary_key
  409|     else:
  410|         expectancies = [
  411|             r["expectancy"] for r in al_rows.values() if r.get("expectancy") is not None
  412|         ]
  413|         if expectancies:
  414|             synthetic = {
  415|                 "arm": "Always-Long-equal-weight-mean-of-per-instrument",
  416|                 "n": None,
  417|                 "expectancy": round(st.mean(expectancies), 6),
  418|                 "PF": None,
  419|                 "win_rate": None,
  420|                 "power": "SYNTHETIC_LABEL_ONLY",
  421|             }
  422|             case_call = ev._call_case(mem_row, tb_row, synthetic)
  423|             case_call["always_long_reference"] = "equal_weight_mean_of_per_instrument"
  424|             case_call["per_instrument_case_vs_own_control"] = {
  425|                 k: ev._call_case(mem_row, tb_row, v)["case"] for k, v in al_rows.items()
  426|             }
  427|         else:
  428|             case_call = ev._call_case(mem_row, tb_row, {"expectancy": None})
  429|             case_call["always_long_reference"] = "unavailable"
  430| 
  431|     return {
  432|         "n_shadow_exp_collapses_pooled": n_universe,
  433|         "n_ge_30": n_universe >= 30,
  434|         "collapses_pooled": pooled_collapses,
  435|         "scoreboard_pooled": {
  436|             "Resolver-Memory": mem_row,
  437|             "Resolver-TrendBias": tb_row,
  438|         },
  439|         "always_long_per_instrument": al_rows,
  440|         "case_call": case_call,
  441|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.governance:assert_no_claim_keys  src/research/probes/governance.py:9  `def assert_no_claim_keys(obj: Any, path: str = "") -> None:`  - A number that does not exist cannot be quoted. Enforce that mechanically.
- research.costs:ComponentCostModel.from_manifest  src/research/costs.py:152  `def from_manifest(cls, manifest: dict, *, instrument: str, source: str) -> "ComponentCostModel":`  - Build from an `mt5_cost_calibration` manifest dict.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.probes.phase1_replay:run_shadow_collapse_replay  src/research/probes/phase1_replay.py:189  `def run_shadow_collapse_replay(csv_path: Path, instrument: str, output_dir: Path) -> list[dict]:`  - ENGINE StateMachine SHADOW→EXP capture. Different object from resolver SHADOW→EXP.
- research.probes.phase1_replay:_load_trend_bias_by_ts  src/research/probes/phase1_replay.py:118  `def _load_trend_bias_by_ts(bar_matrix_path: Path):`
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- research.probes.phase1_replay:_normalize_ts  src/research/probes/phase1_replay.py:141  `def _normalize_ts(ts: str) -> str:`
- research.probes.phase1_replay:_dir_to_long_short  src/research/probes/phase1_replay.py:55  `def _dir_to_long_short(d: Any) -> Optional[str]:`
- research.probes.phase1_replay:_tb_to_long_short  src/research/probes/phase1_replay.py:67  `def _tb_to_long_short(tb: Any) -> Optional[str]:`
- research.probes.phase1_replay:_call_case  src/research/probes/phase1_replay.py:152  `def _call_case(mem: dict, tb: dict, al: dict) -> dict:`  - Cases A–D on expectancy only (standing contract). None expectancy → treat as not > control.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.provenance[2], research.probes.phase1_replay._net_r, research.probes.phase1_replay._scoreboard_row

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


EPIC-86 TIER D batch 66 (wave D2): 7 flows, ~1466 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0096 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0096 (tier D) - root scripts.analysis.gd004_disp_rescale_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_probe -> _stats -> _to_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gd004_disp_rescale_probe:main  (scripts/analysis/gd004_disp_rescale_probe.py:188-203)
  188| def main() -> int:
  189|     ap = argparse.ArgumentParser(description="GD-004 disp_strength rescale probe (read-only).")
  190|     ap.add_argument("--symbol", default="BNBUSDT")
  191|     ap.add_argument("--limit", type=int, default=30000, help="max bars (0 = all)")
  192|     args = ap.parse_args()
  193| 
  194|     rep = run_probe(args.symbol, args.limit)
  195|     out_dir = _ROOT / "docs" / "governance"
  196|     stem = "gd004_disp_rescale_probe-2026-07-11"
  197|     (out_dir / f"{stem}.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
  198|     (out_dir / f"{stem}.md").write_text(_to_md(rep), encoding="utf-8")
  199|     a, w, i = rep["atr_unit_verification"], rep["as_wired_quantity"], rep["identity_adjudication"]
  200|     print(f"probe → docs/governance/{stem}.{{json,md}}  ({rep['symbol']}, {rep['bars']} bars)")
  201|     print(f"  atr-unit match {a['match_rate']:.1%} · saturation {w['s_breakout_saturation']['saturation_rate']:.1%}")
  202|     print(f"  equals FM-020 {i['equals_fm020_rate']:.2%} · equals FM-028 {i['equals_fm028_rate']:.2%}")
  203|     return 0

### scripts.analysis.gd004_disp_rescale_probe:run_probe  (scripts/analysis/gd004_disp_rescale_probe.py:63-159)
   63| def run_probe(symbol: str, limit: int) -> dict:
   64|     csv = _ROOT / "data" / f"{symbol}_M15.csv"
   65|     if not csv.exists():
   66|         raise FileNotFoundError(csv)
   67|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   68|     df = _corpus_load(csv, sequence_check=False).frame()
   69|     if limit:
   70|         df = df.head(limit).copy()
   71|     feat_df, _ = FeaturePipeline(df).run()
   72| 
   73|     n = 0
   74|     atr_unit_matches = 0            # atr column == recomputed atr_14_raw/close (unit check)
   75|     atr_unit_checked = 0
   76|     as_wired_vals: list[float] = []
   77|     fm020_vals: list[float] = []
   78|     fm028_vals: list[float] = []
   79|     atr_rel_vals: list[float] = []
   80|     saturated = 0                   # as-wired >= 2.0 → min(x/2, 1) pins at 1.0
   81|     zero_gate = 0                   # atr <= 0 → local formula returns 0.0
   82|     eq_fm020 = 0                    # |as_wired - FM-020| within tol (identity check)
   83|     eq_fm028 = 0                    # |as_wired - FM-028| within tol (identity check)
   84| 
   85|     # Recompute atr_14_raw exactly as feature_pipeline.py:271-275 (TR rolling-14 mean) to verify
   86|     # the unit of the shipped `atr` column without relying on intermediate columns surviving.
   87|     tr1 = feat_df["high"] - feat_df["low"]
   88|     tr2 = (feat_df["high"] - feat_df["close"].shift(1)).abs()
   89|     tr3 = (feat_df["low"] - feat_df["close"].shift(1)).abs()
   90|     atr_raw_recomputed = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1).rolling(14).mean()
   91| 
   92|     for i, (_, r) in enumerate(feat_df.iterrows()):
   93|         close = float(r["close"])
   94|         atr_rel = float(r["atr"])
   95|         fm020 = float(r["disp_strength"])
   96|         n += 1
   97| 
   98|         raw = atr_raw_recomputed.iloc[i]
   99|         if pd.notna(raw) and close > 0:
  100|             atr_unit_checked += 1
  101|             expected_rel = float(raw) / close
  102|             if abs(atr_rel - expected_rel) <= _REL_TOL * max(1.0, abs(expected_rel)):
  103|                 atr_unit_matches += 1
  104| 
  105|         if atr_rel > 0:
  106|             as_wired = fm020 / atr_rel                      # scoring_engine.py:31 as wired
  107|             atr_abs = atr_rel * close
  108|             fm028 = (float(r["high"]) - float(r["low"])) / atr_abs if atr_abs > 0 else 0.0
  109|         else:
  110|             as_wired = 0.0
  111|             fm028 = 0.0
  112|             zero_gate += 1
  113| 
  114|         as_wired_vals.append(as_wired)
  115|         fm020_vals.append(fm020)
  116|         fm028_vals.append(fm028)
  117|         atr_rel_vals.append(atr_rel)
  118|         if as_wired >= _SAT_CAP - _TOL:
  119|             saturated += 1
  120|         if abs(as_wired - fm020) <= _TOL * max(1.0, abs(fm020)):
  121|             eq_fm020 += 1
  122|         if abs(as_wired - fm028) <= _REL_TOL * max(1.0, abs(fm028)):
  123|             eq_fm028 += 1
  124| 
  125|     return {
  126|         "generated_at": datetime.now(timezone.utc).isoformat(),
  127|         "symbol": symbol, "bars": n,
  128|         "gd_id": "GD-004",
  129|         "site": "scoring_engine.py:31 disp_strength = move/atr; caller crt_engine.py:23 move=features['disp_strength']",
  130|         "atr_unit_verification": {
  131|             "assumption": "pipeline atr column is close-relative (atr_14_raw / close), feature_pipeline.py:511-515",
  132|             "bars_checked": atr_unit_checked,
  133|             "bars_matching": atr_unit_matches,
  134|             "match_rate": atr_unit_matches / atr_unit_checked if atr_unit_checked else 0.0,
  135|             "atr_column_distribution": _stats(atr_rel_vals),
  136|         },
  137|         "as_wired_quantity": {
  138|             "formula": "FM-020 / atr_rel  ==  body_size * close / atr_14_raw^2",
  139|             "distribution": _stats(as_wired_vals),
  140|             "s_breakout_saturation": {
  141|                 "cap": _SAT_CAP,
  142|                 "bars_saturated": saturated,
  143|                 "saturation_rate": saturated / n if n else 0.0,
  144|                 "note": "fraction of bars where min(x/2,1)=1.0 — above this the term carries zero information",
  145|             },
  146|             "atr_zero_gate_bars": zero_gate,
  147|         },
  148|         "identity_adjudication": {
  149|             "fm020_distribution": _stats(fm020_vals),
  150|             "fm028_distribution": _stats(fm028_vals),
  151|             "equals_fm020_rate": eq_fm020 / n if n else 0.0,
  152|             "equals_fm028_rate": eq_fm028 / n if n else 0.0,
  153|             "verdict_criterion": "both rates ~0 ⇒ genuinely new quantity (register FM-029); "
  154|                                  "either ~1 ⇒ STOP, adjudication wrong",
  155|         },
  156|         "scope_caveat": ("Characterization only — feeds the FM-029 ontology note and the GD-004 "
  157|                          "retirement fields. Backtests run gate-OFF (F-037) and run() never "
  158|                          "executes (F-048), so no production-loss claim."),
  159|     }

### scripts.analysis.gd004_disp_rescale_probe:_stats  (scripts/analysis/gd004_disp_rescale_probe.py:54-60)
   54| def _stats(xs: list[float]) -> dict:
   55|     if not xs:
   56|         return {"n": 0}
   57|     xs_sorted = sorted(xs)
   58|     p = lambda q: xs_sorted[min(len(xs_sorted) - 1, int(q * len(xs_sorted)))]
   59|     return {"n": len(xs), "min": xs_sorted[0], "p05": p(0.05), "median": statistics.median(xs),
   60|             "mean": statistics.fmean(xs), "p95": p(0.95), "max": xs_sorted[-1]}

### scripts.analysis.gd004_disp_rescale_probe:_to_md  (scripts/analysis/gd004_disp_rescale_probe.py:162-185)
  162| def _to_md(rep: dict) -> str:
  163|     a, w, i = rep["atr_unit_verification"], rep["as_wired_quantity"], rep["identity_adjudication"]
  164|     sat = w["s_breakout_saturation"]
  165|     return "\n".join([
  166|         "# GD-004 disp_strength rescale probe (identity-closure characterization)",
  167|         "",
  168|         f"_Generated {rep['generated_at']} · symbol {rep['symbol']} · {rep['bars']} bars · read-only._",
  169|         "",
  170|         f"Site: `{rep['site']}`",
  171|         "",
  172|         "## ATR-unit verification",
  173|         f"- pipeline `atr` == atr_14_raw/close on **{a['match_rate']:.1%}** of {a['bars_checked']} checkable bars",
  174|         f"- atr column: median {a['atr_column_distribution'].get('median', 0):.6f} · p95 {a['atr_column_distribution'].get('p95', 0):.6f}",
  175|         "",
  176|         "## As-wired quantity (FM-020 / atr_rel)",
  177|         f"- distribution: median {w['distribution'].get('median', 0):.2f} · mean {w['distribution'].get('mean', 0):.2f} · p95 {w['distribution'].get('p95', 0):.2f}",
  178|         f"- s_breakout saturation (x ≥ {sat['cap']}): **{sat['saturation_rate']:.1%}** of bars",
  179|         "",
  180|         "## Identity adjudication",
  181|         f"- equals FM-020: {i['equals_fm020_rate']:.2%} · equals FM-028: {i['equals_fm028_rate']:.2%}",
  182|         f"- criterion: {i['verdict_criterion']}",
  183|         "",
  184|         f"> {rep['scope_caveat']}",
  185|     ])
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


============================== PACKET D-0097 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0097 (tier D) - root scripts.analysis.gen_bridge_layer:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate -> coverage_report [i] -> measure_dtypes [i] -> render_readme [i] -> render_html [i] -> render_concepts_yaml [i] -> render_feature_schema_bridge [i] -> render_state_ontology [i]
- Called from: scripts.analysis.gen_bridge_layer:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_bridge_layer:validate  (scripts/analysis/gen_bridge_layer.py:702-774)
  702| def validate(schema: dict, ont: dict, concepts: list, resolver_states: list) -> list:
  703|     """Return a list of problem strings. Empty list == bridge is internally consistent.
  704| 
  705|     Distinguishes VECTOR-BOUND FM ids (`fm_ids`, must be in `_FM_ID_TO_NAME`) from DECLARED
  706|     NON-VECTOR FM ids (`non_vector_fm_ids`, must exist in the ontology but must NOT be
  707|     vector-bound). Conflating the two was the first real defect this gate caught.
  708|     """
  709|     problems: list[str] = []
  710| 
  711|     feats = schema["features"]
  712|     if len(feats) != schema["dim"]:
  713|         problems.append(f"CANONICAL_FEATURES has {len(feats)} entries, dim says {schema['dim']}")
  714|     if len(set(feats)) != len(feats):
  715|         problems.append(f"duplicate canonical feature names: {sorted(set(feats))}")
  716| 
  717|     fm_vals = list(schema["fm_to_name"].values())
  718|     if set(fm_vals) != set(feats):
  719|         problems.append(
  720|             "FM-ID map is not bijective with CANONICAL_FEATURES: "
  721|             f"{sorted(set(feats) ^ set(fm_vals))}"
  722|         )
  723|     if len(fm_vals) != len(set(fm_vals)):
  724|         problems.append("two FM ids bound to the same canonical feature name")
  725| 
  726|     seen_ids: set = set()
  727|     for c in concepts:
  728|         cid = c.get("id", "<no id>")
  729|         if cid in seen_ids:
  730|             problems.append(f"{cid}: duplicate concept id")
  731|         seen_ids.add(cid)
  732|         for f in REQUIRED_CONCEPT_FIELDS:
  733|             if not c.get(f):
  734|                 problems.append(f"{cid} ({c.get('concept')}): missing/empty field {f!r}")
  735|         if c.get("status") not in VALID_STATUS:
  736|             problems.append(f"{cid}: unknown status {c.get('status')!r}")
  737|         if c.get("observability") not in VALID_OBSERVABILITY:
  738|             problems.append(f"{cid}: unknown observability {c.get('observability')!r}")
  739|         if c.get("status") == "absent" and c.get("authority_module"):
  740|             problems.append(f"{cid}: status absent but authority_module is set")
  741|         if str(c.get("status", "")).startswith("present") and not c.get("authority_module"):
  742|             problems.append(f"{cid}: status present but authority_module is empty")
  743| 
  744|     known_fm = set(schema["fm_to_name"])
  745|     for c in concepts:
  746|         for fm in c.get("fm_ids", []):
  747|             if fm not in known_fm:
  748|                 problems.append(
  749|                     f"{c.get('id')}: cites vector-bound FM id {fm!r} which is NOT in "
  750|                     f"_FM_ID_TO_NAME (declared non-vector identities belong in "
  751|                     f"non_vector_fm_ids)"
  752|                 )
  753| 
  754|     # declared-but-non-vector identities: must exist in the ontology, must NOT be vector-bound
  755|     ont_fm_all = {e["fm_id"] for e in ont["entries"].values() if e.get("fm_id")}
  756|     for c in concepts:
  757|         for fm in c.get("non_vector_fm_ids", []):
  758|             if fm in known_fm:
  759|                 problems.append(
  760|                     f"{c.get('id')}: lists {fm!r} as non-vector but it IS vector-bound"
  761|                 )
  762|             elif fm not in ont_fm_all:
  763|                 problems.append(
  764|                     f"{c.get('id')}: non_vector_fm_ids cites {fm!r} which no ontology "
  765|                     f"entry declares"
  766|                 )
  767| 
  768|     for c in concepts:
  769|         if c.get("status") == "present_no_resolver_predicate" and c.get("concept") in resolver_states:
  770|             problems.append(
  771|                 f"{c.get('id')}: declared present_no_resolver_predicate but "
  772|                 f"{c.get('concept')!r} IS a resolver state"
  773|             )
  774|     return problems

### scripts.analysis.gen_bridge_layer:coverage_report  (scripts/analysis/gen_bridge_layer.py:777-790)
  777| def coverage_report(schema: dict) -> dict:
  778|     """Which canonical features the bridge names, and which it does not."""
  779|     named = set()
  780|     for c in CONCEPTS:
  781|         for fm in c.get("fm_ids", []):
  782|             nm = schema["fm_to_name"].get(fm)
  783|             if nm:
  784|                 named.add(nm)
  785|     return {
  786|         "canonical_total": len(schema["features"]),
  787|         "named_count": len(named),
  788|         "named_by_a_concept": sorted(named),
  789|         "not_named": sorted(set(schema["features"]) - named),
  790|     }

### scripts.analysis.gen_bridge_layer:measure_dtypes  (scripts/analysis/gen_bridge_layer.py:795-823)
  795| def measure_dtypes() -> dict:
  796|     """Measure the REAL dtypes by running FeaturePipeline.run() on a data slice.
  797| 
  798|     Returns {} when the corpus is unavailable (the HTML then says 'not measured' rather than
  799|     inventing a dtype). This is a measurement, not a declaration.
  800|     """
  801|     src = REPO_ROOT / "data" / "mt5" / "XAUUSD_M15.csv"
  802|     if not src.exists():
  803|         return {}
  804|     try:
  805|         import logging
  806|         import warnings
  807|         import pandas as pd
  808|         logging.disable(logging.CRITICAL)
  809|         warnings.filterwarnings("ignore")
  810|         from features.feature_pipeline import FeaturePipeline
  811|         from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  812|         df = _corpus_load(src, sequence_check=False).frame(nrows=400)
  813|         pipe = FeaturePipeline(df)
  814|         enriched, vectors = pipe.run()
  815|         logging.disable(logging.NOTSET)
  816|         return {
  817|             "source": "data/mt5/XAUUSD_M15.csv (first 400 rows)",
  818|             "enriched": {k: str(t) for k, t in enriched.dtypes.items()},
  819|             "vector_dtype": str(vectors.dtype),
  820|             "shape": [int(vectors.shape[0]), int(vectors.shape[1])],
  821|         }
  822|     except Exception as exc:  # noqa: BLE001 — a measurement failure must not break generation
  823|         return {"error": f"{type(exc).__name__}: {exc}"}

### scripts.analysis.gen_bridge_layer:render_readme  (scripts/analysis/gen_bridge_layer.py:1322-1435)
 1322| def render_readme(schema: dict, crt: dict, states: dict, cov: dict, git: dict, dt: dict) -> str:
 1323|     """The bridge's index + provenance + validation contract."""
 1324|     return f"""# bridge_layer — trading vocabulary → repository measurement authorities
 1325| 
 1326| > **GENERATED — do not edit by hand.** Regenerate with
 1327| > `python scripts/analysis/gen_bridge_layer.py`.
 1328| 
 1329| This directory is a **BRIDGE**, not a trading course. It maps trading VOCABULARY onto the
 1330| authorities the repository already owns, so that a question phrased in market terms can be
 1331| answered by naming a module, a vector slot, a state, and an artifact — not an opinion.
 1332| 
 1333|     OHLCV  →  Feature Ontology  →  State Ontology  →  Decision Ontology  →  Measurement Ontology
 1334| 
 1335| It teaches no entries and makes no directional claim. It is a **measurement system index**.
 1336| 
 1337| ## Provenance
 1338| 
 1339| | Fact | Value |
 1340| |---|---|
 1341| | Generated from commit | `{git['commit']}` |
 1342| | Branch | `{git['branch']}` |
 1343| | Feature schema dimension | `{schema['dim']}` |
 1344| | `SCHEMA_HASH` | `{schema['schema_hash']}` |
 1345| | `FEATURE_ORDER_HASH` | `{schema['order_hash']}` |
 1346| | CRT identity states | `{len(crt['states'])}` |
 1347| | CRT constructors | `{len(crt['constructors'])}` |
 1348| | Vector-bound stateful identities | `{len(states['vector_bound'])}` |
 1349| | Declared non-vector stateful identities | `{len(states['all_stateful']) - len(states['vector_bound'])}` |
 1350| | Continous (uninterpreted) features | `{len(states['continuous'])}` |
 1351| | Concepts recorded | `{len(CONCEPTS)}` |
 1352| | Dtype measurement | `{dt.get('source') or dt.get('error') or 'not measured'}` |
 1353| 
 1354| ## Source authorities (read, never modified by the generator)
 1355| 
 1356| | Layer | Authority | File |
 1357| |---|---|---|
 1358| | Measurement | `CANONICAL_FEATURES`, `_FM_ID_TO_NAME` | `src/features/feature_schema.py` |
 1359| | Measurement | pipeline stages | `src/features/feature_pipeline.py` |
 1360| | Feature (WHAT) | ontology sections + `impl` bindings | `configs/formulas/market_ontology.yaml` |
 1361| | State | value → declared state | `src/features/feature_states.py` |
 1362| | Decision | state identity (Tier 1) | `configs/formulas/crt_state_identity.yaml` |
 1363| | Decision | resolver predicates | `configs/formulas/market_crt_states.yaml` |
 1364| | Execution | engine traversal | `src/config_layer/crt_engine_v2.py` |
 1365| | SMC primitives | `impl` for FM-075…FM-083 | `src/features/smc/*.py` |
 1366| | Ingestion | raw OHLCV contract | `src/data_ingestion/ohlcv_schema.py` |
 1367| 
 1368| ## Files
 1369| 
 1370| | File | Answers |
 1371| |---|---|
 1372| | [`CANONICAL_FEATURES.html`](CANONICAL_FEATURES.html) | What are the {schema['dim']} vector slots, their FM-IDs, sections, categories, and measured dtypes? |
 1373| | [`concepts.yaml`](concepts.yaml) | For each trading concept: observable definition, feature, state, authority, storage, evidence, observable-vs-derived, status. |
 1374| | [`feature_schema.bridge.md`](feature_schema.bridge.md) | Which concept does each vector index / FM-ID belong to? Coverage gaps. |
 1375| | [`state_ontology.md`](state_ontology.md) | Every declared feature state, vector-bound and not. |
 1376| | [`crt_engine_v2_concept_map.md`](crt_engine_v2_concept_map.md) | Which CRT state does a concept land on, via which predicate kernel? |
 1377| | [`crt_state_resolver_bridge.md`](crt_state_resolver_bridge.md) | Which states can each constructor actually reach, and what blocks the rest? |
 1378| 
 1379| ## Generation order
 1380| 
 1381| 1. `read_schema()` — live `CANONICAL_FEATURES`, `_FM_ID_TO_NAME`, hashes
 1382| 2. `read_ontology()` — section / category / `impl` / states per feature
 1383| 3. `read_states()` — `FeatureStateEncoder` inventory
 1384| 4. `read_crt_identity()` + `read_resolver_states()` — 12 identities, 2 constructors, resolver scope
 1385| 5. `measure_dtypes()` — real dtypes via `FeaturePipeline.run()` (degrades to "not measured")
 1386| 6. `validate()` — fail-closed consistency gate
 1387| 7. render → write
 1388| 
 1389| ## Validation
 1390| 
 1391| ```bash
 1392| # regenerate / revalidate (no writes)
 1393| python scripts/analysis/gen_bridge_layer.py --check
 1394| 
 1395| # regenerate artifacts
 1396| python scripts/analysis/gen_bridge_layer.py
 1397| ```
 1398| 
 1399| The generator **fails closed**: a non-empty validation problem list aborts before any file is
 1400| written. Checks enforced:
 1401| 
 1402| - canonical feature count equals `CANONICAL_FEATURE_DIM`, names unique
 1403| - the FM-ID map is **bijective** onto `CANONICAL_FEATURES`
 1404| - every concept record carries all required fields and a status from the closed vocabulary
 1405| - every FM-ID cited by a concept exists in the live identity map
 1406| - a `present*` record must name an authority; an `absent` record must not
 1407| - any concept declared `present_no_resolver_predicate` must genuinely be absent from the
 1408|   resolver's declared predicate list
 1409| 
 1410| ## Status vocabulary
 1411| 
 1412| | Status | Meaning |
 1413| |---|---|
 1414| | `present` | declared + authority + reachable |
 1415| | `present_unwired` | declared + authority implemented, not wired to runtime |
 1416| | `present_no_resolver_predicate` | declared + engine constructor; resolver config has no predicate |
 1417| | `present_constructor_unreachable` | declared; named blocking gap in the capability contract |
 1418| | `present_undefined` | identity slot exists; no definition |
 1419| | `absent` | no declaration, no authority — stated explicitly, never silently omitted |
 1420| 
 1421| ## Coverage
 1422| 
 1423| **{cov['named_count']} / {cov['canonical_total']}** canonical features are named by at least one
 1424| concept record. The remainder are measured but not yet bridged to vocabulary — see
 1425| `feature_schema.bridge.md` §Coverage for the list. That gap is a **finding**, not a defect:
 1426| it is exactly the set of quantities the repository computes that no trading word in this
 1427| bridge's scope refers to.
 1428| 
 1429| ## Scope limits
 1430| 
 1431| - Concepts in scope: {', '.join(c['concept'].split(' (')[0] for c in CONCEPTS)}.
 1432| - Not in scope: entry/exit rules, directional prediction, position sizing.
 1433| - This bridge grants **no** runtime authority, **no** promotion, and changes **no** engine
 1434|   behaviour. Promotion is a governance act (M4 QualificationGate → PromotionManager).
 1435| """

### scripts.analysis.gen_bridge_layer:render_html  (scripts/analysis/gen_bridge_layer.py:826-864)
  826| def render_html(schema: dict, ont: dict, dt: dict) -> str:
  827|     entries = ont["entries"]
  828|     enriched = (dt or {}).get("enriched") or {}
  829|     vdt = (dt or {}).get("vector_dtype") or "not measured"
  830|     shape = (dt or {}).get("shape")
  831|     rows = []
  832|     for i, name in enumerate(schema["features"]):
  833|         meta = entries.get(name, {})
  834|         fm = schema["name_to_fm"].get(name, "")
  835|         kind = meta.get("knowledge_class") or ""
  836|         rows.append(
  837|             "<tr>"
  838|             f'<td class="n">{i}</td>'
  839|             f"<td><code>{name}</code></td>"
  840|             f"<td><code>{enriched.get(name, '&mdash;')}</code></td>"
  841|             f"<td><code>{vdt if vdt != 'not measured' else '&mdash;'}</code></td>"
  842|             f"<td><code>{fm}</code></td>"
  843|             f"<td>{meta.get('section', '&mdash;')}</td>"
  844|             f"<td>{meta.get('category', '&mdash;')}</td>"
  845|             f"<td>{kind}</td>"
  846|             f"<td><code>{meta.get('impl') or '&mdash;'}</code></td>"
  847|             "</tr>"
  848|         )
  849|     tbl = "\n".join(rows)
  850|     meas = (f"Measured by <code>FeaturePipeline.run()</code> on {dt.get('source')} "
  851|             f"&rarr; <code>feature_vectors</code> shape <code>{shape}</code>. "
  852|             "Warmup NaN rows are dropped by <code>finalize()</code>, so row count &lt; input rows."
  853|             if shape else
  854|             "Dtypes were NOT measured at generation time (corpus unavailable). "
  855|             "Re-run <code>python scripts/analysis/gen_bridge_layer.py</code> with "
  856|             "<code>data/mt5/XAUUSD_M15.csv</code> present.")
  857|     return HTML_TEMPLATE.format(
  858|         dim=schema["dim"],
  859|         schema_hash=schema["schema_hash"],
  860|         order_hash=schema["order_hash"],
  861|         nrows=len(rows),
  862|         measurement=meas,
  863|         rows=tbl,
  864|     )

### scripts.analysis.gen_bridge_layer:render_concepts_yaml  (scripts/analysis/gen_bridge_layer.py:928-961)
  928| def render_concepts_yaml(schema: dict, cov: dict, git: dict) -> str:
  929|     """Machine-readable concept records — the bridge's primary artifact."""
  930|     import yaml
  931|     doc = {
  932|         "schema_version": "bridge_layer/1.0",
  933|         "generated_by": "scripts/analysis/gen_bridge_layer.py",
  934|         "generated_from": {
  935|             "commit": git["commit"],
  936|             "branch": git["branch"],
  937|             "feature_schema_dim": schema["dim"],
  938|             "schema_hash": schema["schema_hash"],
  939|             "feature_order_hash": schema["order_hash"],
  940|         },
  941|         "ontologies": [
  942|             {"layer": "Measurement", "authority": "src/features/feature_schema.py"},
  943|             {"layer": "Feature", "authority": "configs/formulas/market_ontology.yaml"},
  944|             {"layer": "State", "authority": "src/features/feature_states.py"},
  945|             {"layer": "Decision", "authority": "configs/formulas/crt_state_identity.yaml"},
  946|             {"layer": "MarketReality", "authority":
  947|                 "configs/market_reality/market_reality_v1.yaml (enabled: false)"},
  948|         ],
  949|         "status_vocabulary": {
  950|             "present": "declared + authority + reachable",
  951|             "present_unwired": "declared + authority implemented, not wired to runtime",
  952|             "present_no_resolver_predicate":
  953|                 "declared + engine constructor; the resolver config carries no predicate",
  954|             "present_constructor_unreachable": "declared; named blocking gap in capability contract",
  955|             "present_undefined": "identity slot exists; no definition",
  956|             "absent": "no declaration, no authority",
  957|         },
  958|         "coverage": cov,
  959|         "concepts": CONCEPTS,
  960|     }
  961|     return yaml.safe_dump(doc, sort_keys=False, width=100, allow_unicode=True)

### scripts.analysis.gen_bridge_layer:render_feature_schema_bridge  (scripts/analysis/gen_bridge_layer.py:964-1038)
  964| def render_feature_schema_bridge(schema: dict, ont: dict, cov: dict) -> str:
  965|     """FM-ID <-> concept <-> vector index <-> authority mapping."""
  966|     entries = ont["entries"]
  967|     by_fm = {}
  968|     for c in CONCEPTS:
  969|         for fm in c.get("fm_ids", []):
  970|             by_fm.setdefault(fm, []).append(c["concept"])
  971|     lines = [
  972|         "# feature_schema.bridge.md",
  973|         "",
  974|         "> **GENERATED — do not edit by hand.** Regenerate with "
  975|         "`python scripts/analysis/gen_bridge_layer.py`.",
  976|         "",
  977|         "The FM-ID ↔ concept ↔ vector-index ↔ authority bridge. Every row is read from "
  978|         "`src/features/feature_schema.py` and `configs/formulas/market_ontology.yaml` at "
  979|         "generation time.",
  980|         "",
  981|         f"Schema dimension **{schema['dim']}** · `SCHEMA_HASH` `{schema['schema_hash']}` · "
  982|         f"`FEATURE_ORDER_HASH` `{schema['order_hash']}`",
  983|         "",
  984|         "## Vector index ↔ identity ↔ concept",
  985|         "",
  986|         "| Idx | Canonical name | FM-ID | Ontology section | Category | Concept(s) |",
  987|         "|---:|---|---|---|---|---|",
  988|     ]
  989|     for i, name in enumerate(schema["features"]):
  990|         meta = entries.get(name, {})
  991|         fm = schema["name_to_fm"].get(name, "")
  992|         concepts = ", ".join(by_fm.get(fm, [])) or "—"
  993|         lines.append(
  994|             f"| {i} | `{name}` | `{fm}` | {meta.get('section', '—')} | "
  995|             f"{meta.get('category', '—')} | {concepts} |"
  996|         )
  997|     # Declared-but-NON-vector identities that a concept still needs to name. These occupy no
  998|     # canonical slot, so they cannot appear in the vector table above; omitting them would hide
  999|     # real measured quantities from the bridge.
 1000|     fm_by_name = {e["fm_id"]: n for n, e in entries.items() if e.get("fm_id")}
 1001|     nv_rows = []
 1002|     for c in CONCEPTS:
 1003|         for fm in c.get("non_vector_fm_ids", []):
 1004|             nv_rows.append(
 1005|                 f"| `{fm}` | `{fm_by_name.get(fm, '—')}` | "
 1006|                 f"{entries.get(fm_by_name.get(fm), {}).get('section', '—')} | "
 1007|                 f"{entries.get(fm_by_name.get(fm), {}).get('category', '—')} | {c['concept']} |"
 1008|             )
 1009|     if nv_rows:
 1010|         lines += [
 1011|             "",
 1012|             "## Declared but NOT vector-bound (no canonical slot)",
 1013|             "",
 1014|             "These identities are real, measured, and governed — but `lineage.vector_key` is "
 1015|             "empty, so they are NOT part of the 48-dim vector. A bridge that listed only vector "
 1016|             "rows would silently drop them.",
 1017|             "",
 1018|             "| FM-ID | Ontology name | Section | Category | Concept |",
 1019|             "|---|---|---|---|---|",
 1020|         ]
 1021|         lines += nv_rows
 1022|     lines += [
 1023|         "",
 1024|         "## Coverage",
 1025|         "",
 1026|         f"- Canonical features: **{cov['canonical_total']}**",
 1027|         f"- Named by at least one concept: **{cov['named_count']}**",
 1028|         f"- Not named by any concept: {len(cov['not_named'])}",
 1029|         "",
 1030|     ]
 1031|     if cov["not_named"]:
 1032|         lines.append("Features with no concept mapping (measured, not yet bridged to vocabulary):")
 1033|         lines.append("")
 1034|         for n in cov["not_named"]:
 1035|             fm = schema["name_to_fm"].get(n, "")
 1036|             lines.append(f"- `{n}` ({fm}) — {entries.get(n, {}).get('section', '—')}")
 1037|         lines.append("")
 1038|     return "\n".join(lines) + "\n"

### scripts.analysis.gen_bridge_layer:render_state_ontology  (scripts/analysis/gen_bridge_layer.py:1041-1108)
 1041| def render_state_ontology(states: dict) -> str:
 1042|     """Layer 2: feature value -> declared semantic state."""
 1043|     specs = states["specs"]
 1044|     vb = states["vector_bound"]
 1045|     nv = [n for n in states["all_stateful"] if n not in set(vb)]
 1046|     lines = [
 1047|         "# state_ontology.md",
 1048|         "",
 1049|         "> **GENERATED — do not edit by hand.** Regenerate with "
 1050|         "`python scripts/analysis/gen_bridge_layer.py`.",
 1051|         "",
 1052|         "\"Features measure. States interpret.\" The single source of state truth is "
 1053|         "`configs/formulas/market_ontology.yaml`; the interpreter is "
 1054|         "`src/features/feature_states.py::FeatureStateEncoder`. That file owns **no numeric "
 1055|         "cuts** — it maps values it is GIVEN and raises on a missing input (no defaults).",
 1056|         "",
 1057|         "An out-of-domain value is never coerced and never dropped: it becomes an explicit, "
 1058|         "greppable marker — `X_UNMAPPED(<value>)` for a finite value outside the declared "
 1059|         "domain, `X_NON_FINITE(<value>)` for NaN/inf.",
 1060|         "",
 1061|         "## Vector-bound stateful identities",
 1062|         "",
 1063|         "| Vector idx | Feature | FM-ID | Category | Declared states |",
 1064|         "|---:|---|---|---|---|",
 1065|     ]
 1066|     for name in sorted(vb, key=lambda n: specs[n]["vector_index"] or 0):
 1067|         s = specs[name]
 1068|         sm = "; ".join(f"`{v}`={k}" for k, v in
 1069|                        sorted(s["state_map"].items(), key=lambda kv: float(kv[0])))
 1070|         lines.append(
 1071|             f"| {s['vector_index']} | `{name}` | `{s['fm_id']}` | {s['category']} | {sm} |"
 1072|         )
 1073|     lines += [
 1074|         "",
 1075|         "## Declared but NOT vector-bound",
 1076|         "",
 1077|         "These identities carry declared states but occupy **no canonical vector slot** "
 1078|         "(`lineage.vector_key: []`). A caller must supply them explicitly; the encoder will never "
 1079|         "invent them from their inputs, because that would be re-derivation.",
 1080|         "",
 1081|         "| Feature | FM-ID | Category | Declared states |",
 1082|         "|---|---|---|---|",
 1083|     ]
 1084|     for name in sorted(nv):
 1085|         s = specs[name]
 1086|         sm = "; ".join(f"`{v}`={k}" for k, v in
 1087|                        sorted(s["state_map"].items(), key=lambda kv: float(kv[0])))
 1088|         lines.append(f"| `{name}` | `{s['fm_id']}` | {s['category']} | {sm} |")
 1089|     lines += [
 1090|         "",
 1091|         "## Continuous — measured, not interpreted",
 1092|         "",
 1093|         f"**{len(states['continuous'])}** canonical features carry no `states:` block. They are "
 1094|         "values, not labels. Banding any of them requires a declared state map in the ontology "
 1095|         "FIRST; the encoder refuses to cut a band on its own.",
 1096|         "",
 1097|         ", ".join(f"`{n}`" for n in states["continuous"]),
 1098|         "",
 1099|         "## Orthogonality note",
 1100|         "",
 1101|         "State ontology (this file) is **not** the Decision ontology. A feature state is a "
 1102|         "description of one measurement; a CRT state is a position in a governed transition "
 1103|         "graph. `examples`: `trend_bias = Bullish` is a feature state; `CRTState.RETEST` is a "
 1104|         "decision state. See `crt_state_resolver_bridge.md` for the constructor that maps "
 1105|         "between them.",
 1106|         "",
 1107|     ]
 1108|     return "\n".join(lines) + "\n"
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


============================== PACKET D-0098 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0098 (tier D) - root scripts.analysis.gen_bridge_layer:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): render_crt_concept_map -> render_resolver_bridge [i]
- Called from: scripts.analysis.gen_bridge_layer:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_bridge_layer:render_crt_concept_map  (scripts/analysis/gen_bridge_layer.py:1111-1207)
 1111| def render_crt_concept_map(crt: dict, resolver_states: list) -> str:
 1112|     """Decision ontology: which CRT state a concept resolves to, and by which traversal."""
 1113|     st = crt["states"]
 1114|     ex = [n for n in st if st[n]["timeframe_role"] != "parent_timeframe"]
 1115|     par = [n for n in st if st[n]["timeframe_role"] == "parent_timeframe"]
 1116|     lines = [
 1117|         "# crt_engine_v2_concept_map.md",
 1118|         "",
 1119|         "> **GENERATED — do not edit by hand.** Regenerate with "
 1120|         "`python scripts/analysis/gen_bridge_layer.py`.",
 1121|         "",
 1122|         "**This file does NOT touch the engine.** `src/config_layer/crt_engine_v2.py` remains the "
 1123|         "execution authority for live trading. This is a read-only bridge describing how trading "
 1124|         "vocabulary lands on the engine's declared states and predicate kernels.",
 1125|         "",
 1126|         "## The traversal (SP-010 structural_walk)",
 1127|         "",
 1128|         "```",
 1129|         "RANGE -> SWEEP -> DISPLACEMENT -> EXPANSION -> RETEST -> EXECUTION -> RESOLUTION",
 1130|         "  ^                    + SHADOW_PENDING branch (cross-window displacement memory)",
 1131|         "  |                    + EXPIRED TTL branch",
 1132|         "  +---------------------- reset (HTF window change / session gap)",
 1133|         "```",
 1134|         "",
 1135|         "Ordered application of `SP-001 swept_boundary` -> `SP-002 directional_impulse` -> "
 1136|         "(ATR extension) -> `SP-003 retest_band` -> soft-confirmation, driven by "
 1137|         "`StateMachine.process_candle`, one transition per bar.",
 1138|         "",
 1139|         "## M15 execution states (subgraph: execution)",
 1140|         "",
 1141|         "| State | ID | Ground | Memory | Emits bias | Emits signal | Resolver predicate |",
 1142|         "|---|---|:--:|:--:|:--:|:--:|---|",
 1143|     ]
 1144|     for name in ex:
 1145|         s = st[name]
 1146|         lines.append(
 1147|             f"| `{name}` | `{s['id']}` | {'yes' if s['is_ground'] else '—'} "
 1148|             f"| {'yes' if s['requires_memory'] else '—'} "
 1149|             f"| {'**yes**' if s['can_emit_bias'] else '—'} "
 1150|             f"| {'yes' if s['can_emit_signal'] else '—'} "
 1151|             f"| {'yes' if name in resolver_states else '**no**'} |"
 1152|         )
 1153|     lines += [
 1154|         "",
 1155|         "## Parent-timeframe states (subgraph: parent_three_candle, disjoint)",
 1156|         "",
 1157|         "| State | ID | Ground | Memory | Emits bias | Emits signal | Resolver predicate |",
 1158|         "|---|---|:--:|:--:|:--:|:--:|---|",
 1159|     ]
 1160|     for name in par:
 1161|         s = st[name]
 1162|         lines.append(
 1163|             f"| `{name}` | `{s['id']}` | {'yes' if s['is_ground'] else '—'} "
 1164|             f"| {'yes' if s['requires_memory'] else '—'} "
 1165|             f"| {'**yes**' if s['can_emit_bias'] else '—'} "
 1166|             f"| {'yes' if s['can_emit_signal'] else '—'} "
 1167|             f"| {'yes' if name in resolver_states else '**no**'} |"
 1168|         )
 1169|     lines += [
 1170|         "",
 1171|         "`DISTRIBUTION_C3` is the **only** state in the whole identity with "
 1172|         "`can_emit_bias: true`.",
 1173|         "",
 1174|         "## Concept -> state landing table",
 1175|         "",
 1176|         "| Concept | Land on | Predicate kernel | Traversal step |",
 1177|         "|---|---|---|---|",
 1178|         "| Sweep | `CRTState.SWEEP` | `SP-001 swept_boundary` | RANGE -> SWEEP |",
 1179|         "| Displacement | `CRTState.DISPLACEMENT` | `SP-002 directional_impulse` | SWEEP -> DISPLACEMENT |",
 1180|         "| Retest | `CRTState.RETEST` | `SP-003 retest_band` | EXPANSION -> RETEST |",
 1181|         "| Range | `CRTState.RANGE` | — (ground) | reset / initialise_range |",
 1182|         "| Manipulation | `MANIPULATION_C2` | parent OHLC sweep of C1 boundary | parent subgraph |",
 1183|         "| Distribution | `DISTRIBUTION_C3` | parent impulse away from swept side | parent subgraph |",
 1184|         "| HTF Context | `HTFState` (NOT CRTState) | `classify_htf_state` | orthogonal |",
 1185|         "| FVG / OB / Breaker / Mitigation / PDH / PDL / EQH / EQL / CHoCH | *no CRTState* | "
 1186|         "`features/smc/*` | distance features, not states |",
 1187|         "",
 1188|         "## Declared valid transitions",
 1189|         "",
 1190|         "```yaml",
 1191|     ]
 1192|     vt = crt.get("valid_transitions") or {}
 1193|     for k, v in vt.items():
 1194|         lines.append(f"{k}: {list(v) if isinstance(v, (list, tuple)) else v}")
 1195|     lines += [
 1196|         "```",
 1197|         "",
 1198|         "## State metadata notes (verbatim from the identity authority)",
 1199|         "",
 1200|     ]
 1201|     for name in list(ex) + list(par):
 1202|         s = st[name]
 1203|         note = s.get("notes") or s.get("description") or ""
 1204|         if note:
 1205|             lines.append(f"- **`{name}`** — {note}")
 1206|     lines.append("")
 1207|     return "\n".join(lines) + "\n"

### scripts.analysis.gen_bridge_layer:render_resolver_bridge  (scripts/analysis/gen_bridge_layer.py:1210-1319)
 1210| def render_resolver_bridge(crt: dict, resolver_states: list) -> str:
 1211|     """Constructor matrix: which states each constructor can actually reach, and why not."""
 1212|     st = crt["states"]
 1213|     cons = crt["constructors"]
 1214|     lines = [
 1215|         "# crt_state_resolver_bridge.md",
 1216|         "",
 1217|         "> **GENERATED — do not edit by hand.** Regenerate with "
 1218|         "`python scripts/analysis/gen_bridge_layer.py`.",
 1219|         "",
 1220|         "CRT state identity is constructor-NEUTRAL: `crt_state_identity.yaml` declares what a "
 1221|         "state IS; the engine (`crt_engine_v2.py`) and the resolver (`crt_state_resolver.py`) are "
 1222|         "two CONSTRUCTORS of that one identity. A future constructor registers under "
 1223|         "`constructors:`, never re-declares `states:`. This file is the reachability bridge "
 1224|         "between vocabulary and each constructor.",
 1225|         "",
 1226|         f"Identity schema `{crt.get('schema')}` v`{crt.get('version')}`. "
 1227|         f"{len(st)} states, {len(cons)} declared constructors.",
 1228|         "",
 1229|         "## Constructor capability contract",
 1230|         "",
 1231|         "| Constructor | runtime_eligible | reaches_signal_state | produces_trade_geometry "
 1232|         "| produces_occupancy | produces_memory | covers_states |",
 1233|         "|---|:--:|:--:|:--:|:--:|:--:|---|",
 1234|     ]
 1235|     for cname, c in cons.items():
 1236|         cap = c["capabilities"]
 1237|         lines.append(
 1238|             f"| `{cname}` | {cap.get('runtime_eligible')} "
 1239|             f"| {cap.get('reaches_signal_state')} | {cap.get('produces_trade_geometry')} "
 1240|             f"| {cap.get('produces_occupancy')} | {cap.get('produces_memory')} "
 1241|             f"| {len(cap.get('covers_states') or [])} of {len(st)} |"
 1242|         )
 1243|     lines += ["", "### Blocking gaps", ""]
 1244|     any_gap = False
 1245|     for cname, c in cons.items():
 1246|         for g in (c["capabilities"].get("blocking_gaps") or []):
 1247|             any_gap = True
 1248|             lines.append(
 1249|                 f"- **`{cname}` ({g.get('id') or 'UNNAMED'})** — capability "
 1250|                 f"`{g.get('capability')}`: {g.get('summary')}"
 1251|             )
 1252|     if not any_gap:
 1253|         lines.append("- none declared")
 1254|     lines += [
 1255|         "",
 1256|         "## Per-state coverage by constructor",
 1257|         "",
 1258|         "`not covered` means the constructor's capability contract does not list the state in "
 1259|         "`covers_states` — it makes no claim about it at all.",
 1260|         "",
 1261|     ]
 1262|     hdr = "| State | ID | " + " | ".join(f"`{c}`" for c in cons) + " |"
 1263|     lines += [hdr, "|---|---|" + "|".join(["---"] * len(cons)) + "|"]
 1264|     for name, s in st.items():
 1265|         cells = []
 1266|         for c in cons:
 1267|             covered = name in (cons[c]["capabilities"].get("covers_states") or [])
 1268|             cs = cons[c]["state_status"].get(name) or {}
 1269|             if not covered:
 1270|                 cells.append("not covered")
 1271|             elif cs.get("defined") is False:
 1272|                 cells.append("**undefined**")
 1273|             elif cs.get("reachable") is False:
 1274|                 cells.append("**unreachable**")
 1275|             elif cs.get("reachable") is True:
 1276|                 cells.append("reachable")
 1277|             else:
 1278|                 cells.append("covered")
 1279|         lines.append(f"| `{name}` | `{s['id']}` | " + " | ".join(cells) + " |")
 1280|     lines += [
 1281|         "",
 1282|         "## Named gaps (the honest part of the bridge)",
 1283|         "",
 1284|     ]
 1285|     for name, s in st.items():
 1286|         for c in cons:
 1287|             cs = cons[c]["state_status"].get(name)
 1288|             if cs and cs.get("unreachable_reason"):
 1289|                 lines.append(f"- **`{name}` / `{c}`** — {cs['unreachable_reason']}")
 1290|             if cs and cs.get("construction_diverges_from_engine"):
 1291|                 lines.append(
 1292|                     f"- **`{name}` / `{c}`** — `construction_diverges_from_engine: true` "
 1293|                     "(declared divergence, not disputed)"
 1294|                 )
 1295|     missing = [n for n in st if n not in resolver_states]
 1296|     if missing:
 1297|         lines += [
 1298|             "",
 1299|             "## States with no resolver predicate",
 1300|             "",
 1301|             "Declared in the identity authority, but `configs/formulas/market_crt_states.yaml` "
 1302|             "carries **no `when:` block** for them, so the resolver constructor cannot resolve "
 1303|             "them. The engine constructor is unaffected.",
 1304|             "",
 1305|         ]
 1306|         for n in missing:
 1307|             lines.append(f"- `{n}` ({st[n]['id']}) — subgraph `{st[n]['subgraph']}`")
 1308|         lines.append("")
 1309|     lines += [
 1310|         "",
 1311|         "## Reading rule",
 1312|         "",
 1313|         "`reachable` here means *this constructor's config declares and can reach the state*, "
 1314|         "NOT that a live trade path exists. Runtime eligibility is the separate "
 1315|         "`capabilities.runtime_eligible` flag, and promotion is a governance act (M4 "
 1316|         "QualificationGate -> PromotionManager) — never implied by a reachability cell.",
 1317|         "",
 1318|     ]
 1319|     return "\n".join(lines) + "\n"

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


============================== PACKET D-0102 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0102 (tier D) - root scripts.analysis.gen_code_map:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_graph -> _collect -> _iter_module_files -> _edges_for -> _resolve -> _package_mermaid -> _pkg
- Called from: scripts.analysis.gen_code_map:_l0_mermaid, scripts.analysis.gen_code_map:emit_dot, scripts.analysis.gen_code_map:emit_mermaid_doc, scripts.analysis.gen_code_map:emit_module_roles

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_code_map:main  (scripts/analysis/gen_code_map.py:298-319)
  298| def main() -> None:
  299|     ap = argparse.ArgumentParser(description="Module-level import-graph generator for src/.")
  300|     ap.add_argument("--package", help="Print one package's Mermaid slice to stdout and exit.")
  301|     args = ap.parse_args()
  302| 
  303|     modules, module_set, top_packages, edges = build_graph()
  304|     n_edges = sum(len(v) for v in edges.values())
  305| 
  306|     if args.package:
  307|         print(_package_mermaid(args.package, modules, edges))
  308|         return
  309| 
  310|     _DOT_OUT.write_text(emit_dot(modules, edges), encoding="utf-8")
  311|     _MERMAID_OUT.parent.mkdir(parents=True, exist_ok=True)
  312|     _MERMAID_OUT.write_text(emit_mermaid_doc(modules, edges), encoding="utf-8")
  313|     roles_doc, documented, total = emit_module_roles(modules)
  314|     _ROLES_OUT.write_text(roles_doc, encoding="utf-8")
  315|     print(f"{len(modules)} modules, {n_edges} internal edges, "
  316|           f"{len({_pkg(m) for m in modules})} packages")
  317|     print(f"module roles: {documented}/{total} documented")
  318|     print(f"wrote {_DOT_OUT.relative_to(_REPO_ROOT)}, "
  319|           f"{_MERMAID_OUT.relative_to(_REPO_ROOT)}, {_ROLES_OUT.relative_to(_REPO_ROOT)}")

### scripts.analysis.gen_code_map:build_graph  (scripts/analysis/gen_code_map.py:127-137)
  127| def build_graph():
  128|     modules, module_set, top_packages = _collect()
  129|     # module -> sorted list of imported module nodes (internal, no self-edges)
  130|     edges: dict[str, list[str]] = {}
  131|     for dotted, context in modules.items():
  132|         path = _SRC.joinpath(*dotted.split(".")).with_suffix(".py")
  133|         if not path.exists():            # __init__-backed package node
  134|             path = _SRC.joinpath(*dotted.split(".")) / "__init__.py"
  135|         tgts = _edges_for(path, context, module_set, top_packages) if path.exists() else set()
  136|         edges[dotted] = sorted(t for t in tgts if t != dotted)
  137|     return modules, module_set, top_packages, edges

### scripts.analysis.gen_code_map:_collect  (scripts/analysis/gen_code_map.py:63-69)
   63| def _collect():
   64|     modules: dict[str, list[str]] = {}   # dotted module -> package-context parts
   65|     for dotted, context, _path in _iter_module_files():
   66|         modules[dotted] = context
   67|     module_set = set(modules)
   68|     top_packages = {m.split(".")[0] for m in module_set}
   69|     return modules, module_set, top_packages

### scripts.analysis.gen_code_map:_iter_module_files  (scripts/analysis/gen_code_map.py:41-60)
   41| def _iter_module_files():
   42|     """Yield (dotted_module, package_context_parts, path) for every importable src/*.py.
   43| 
   44|     `__init__.py` maps to its package dotted name; relative imports resolve against
   45|     `package_context_parts`.
   46|     """
   47|     for path in sorted(_SRC.rglob("*.py")):
   48|         rel = path.relative_to(_SRC)
   49|         parts = rel.with_suffix("").parts
   50|         if any(p in _SKIP_PARTS for p in parts) or any(p.endswith(".egg-info") for p in parts):
   51|             continue
   52|         if parts[-1] == "__init__":
   53|             mod_parts = parts[:-1]
   54|             if not mod_parts:           # src/__init__.py — skip
   55|                 continue
   56|             context = mod_parts          # relative imports in a package resolve against itself
   57|         else:
   58|             mod_parts = parts
   59|             context = parts[:-1]         # ...against the containing package
   60|         yield ".".join(mod_parts), list(context), path

### scripts.analysis.gen_code_map:_edges_for  (scripts/analysis/gen_code_map.py:93-124)
   93| def _edges_for(path: Path, context: list[str], module_set: set[str],
   94|                top_packages: set[str]) -> set[str]:
   95|     """Return the set of internal module nodes that `path` imports."""
   96|     try:
   97|         tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
   98|     except Exception:
   99|         return set()
  100|     targets: set[str] = set()
  101|     for node in ast.walk(tree):
  102|         if isinstance(node, ast.Import):
  103|             for alias in node.names:
  104|                 t = _resolve(alias.name, module_set, top_packages)
  105|                 if t:
  106|                     targets.add(t)
  107|         elif isinstance(node, ast.ImportFrom):
  108|             if node.level:               # relative import
  109|                 base = context[: len(context) - (node.level - 1)]
  110|                 base_dotted = ".".join(base + (node.module.split(".") if node.module else []))
  111|             else:
  112|                 base_dotted = node.module or ""
  113|             # A `from pkg import name` where pkg.name is itself a module → edge to the submodule.
  114|             hit_submodule = False
  115|             for alias in node.names:
  116|                 cand = f"{base_dotted}.{alias.name}" if base_dotted else alias.name
  117|                 if cand in module_set:
  118|                     targets.add(cand)
  119|                     hit_submodule = True
  120|             if not hit_submodule:
  121|                 t = _resolve(base_dotted, module_set, top_packages)
  122|                 if t:
  123|                     targets.add(t)
  124|     return targets

### scripts.analysis.gen_code_map:_resolve  (scripts/analysis/gen_code_map.py:72-90)
   72| def _resolve(dotted: str, module_set: set[str], top_packages: set[str]) -> str | None:
   73|     """Map an imported dotted name to a real module node, else None (external)."""
   74|     if not dotted:
   75|         return None
   76|     if dotted == "src":
   77|         return None
   78|     if dotted.startswith("src."):
   79|         dotted = dotted[4:]              # `src` is the source root, not a package — normalise
   80|                                          # `src.control_plane.x` to the src-relative node `control_plane.x`
   81|     if dotted.split(".")[0] not in top_packages:
   82|         return None                      # stdlib / third-party
   83|     if dotted in module_set:
   84|         return dotted
   85|     parts = dotted.split(".")
   86|     for i in range(len(parts) - 1, 0, -1):   # longest known prefix
   87|         pref = ".".join(parts[:i])
   88|         if pref in module_set:
   89|             return pref
   90|     return parts[0]                      # package node (no __init__ file)

### scripts.analysis.gen_code_map:_package_mermaid  (scripts/analysis/gen_code_map.py:187-206)
  187| def _package_mermaid(pkg: str, modules, edges) -> str:
  188|     own = sorted(m for m in modules if _pkg(m) == pkg)
  189|     out = ["```mermaid", "flowchart LR"]
  190|     seen: set[str] = set()
  191|     for m in own:
  192|         out.append(f'    {_mid(m)}["{m}"]')
  193|         seen.add(m)
  194|     # outgoing edges (what this package depends on); render external targets as plain nodes
  195|     ext: set[str] = set()
  196|     edge_lines: list[str] = []
  197|     for m in own:
  198|         for dst in edges.get(m, []):
  199|             edge_lines.append(f"    {_mid(m)} --> {_mid(dst)}")
  200|             if dst not in seen:
  201|                 ext.add(dst)
  202|     for e in sorted(ext):
  203|         out.append(f'    {_mid(e)}["{e}"]')
  204|     out.extend(sorted(edge_lines))
  205|     out.append("```")
  206|     return "\n".join(out)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.gen_code_map:emit_dot  scripts/analysis/gen_code_map.py:151  `def emit_dot(modules, edges) -> str:`
- scripts.analysis.gen_code_map:emit_mermaid_doc  scripts/analysis/gen_code_map.py:209  `def emit_mermaid_doc(modules, edges) -> str:`
- scripts.analysis.gen_code_map:emit_module_roles  scripts/analysis/gen_code_map.py:259  `def emit_module_roles(modules) -> tuple[str, int, int]:`  - Per-module role table (docstring line 1). Returns (markdown, documented, total).
- scripts.analysis.gen_code_map:_mid  scripts/analysis/gen_code_map.py:144  `def _mid(mod: str) -> str:`  - Sanitize a dotted module name into a Mermaid-safe node id.
TRIVIAL (omitted, <= 4 lines): _pkg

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


============================== PACKET D-0103 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0103 (tier D) - root scripts.analysis.gen_dummy_trades:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_dummy_trades:main  (scripts/analysis/gen_dummy_trades.py:11-31)
   11| def main(ohlcv_path, output_dir="results/dummy"):
   12|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   13|     df = _corpus_load(ohlcv_path, sequence_check=False).frame()
   14|     pipeline = FeaturePipeline(df)
   15|     enriched, _ = pipeline.run()
   16|     
   17|     # Simple rule: long at close, exit at next close
   18|     enriched['rr'] = enriched['close'].pct_change().shift(-1) * 100
   19|     enriched['win'] = (enriched['rr'] > 0).astype(int)
   20|     enriched['pnl_rr_net'] = enriched['rr']
   21|     enriched['entry_time'] = enriched['timestamp']
   22|     
   23|     # Select all canonical features + label columns
   24|     columns_to_write = list(CANONICAL_FEATURES) + ['entry_time', 'pnl_rr_net', 'win']
   25|     trades = enriched[columns_to_write].dropna()
   26|     
   27|     import os
   28|     os.makedirs(output_dir, exist_ok=True)
   29|     out_path = f"{output_dir}/dummy_trades.csv"
   30|     trades.to_csv(out_path, index=False)
   31|     print(f"Wrote {len(trades)} dummy trades (with 32 features) to {out_path}")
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


============================== PACKET D-0104 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0104 (tier D) - root scripts.analysis.gen_flow_graphs:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> emit_dot -> slice_flow -> load_manifest -> iter_manifests
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_flow_graphs:main  (scripts/analysis/gen_flow_graphs.py:136-161)
  136| def main() -> None:
  137|     ap = argparse.ArgumentParser(description="Flow-scoped dependency-graph slice generator.")
  138|     ap.add_argument("--flow", help="Print one flow's slice to stdout and exit (writes nothing).")
  139|     args = ap.parse_args()
  140| 
  141|     _modules, module_set, _top, edges = build_graph()
  142| 
  143|     if args.flow:
  144|         path = _FLOW_CONTEXT / f"{args.flow}.json"
  145|         if not path.exists():
  146|             ap.error(f"no manifest: flow_context/{args.flow}.json")
  147|         sys.stdout.write(emit_dot(slice_flow(load_manifest(path), module_set, edges)))
  148|         return
  149| 
  150|     _FLOW_GRAPHS.mkdir(parents=True, exist_ok=True)
  151|     total = 0
  152|     for mpath in iter_manifests():
  153|         sl = slice_flow(load_manifest(mpath), module_set, edges)
  154|         out = _FLOW_GRAPHS / f"{sl['flow']}.dot"
  155|         out.write_text(emit_dot(sl), encoding="utf-8")
  156|         n_edges = len(sl["member_edges"]) + len(sl["boundary_edges"])
  157|         total += 1
  158|         print(f"{sl['flow']:<14} {len(sl['members'])} members, "
  159|               f"{len(sl['boundary'])} boundary, {n_edges} edges -> "
  160|               f"{out.relative_to(_REPO_ROOT)}")
  161|     print(f"wrote {total} flow graph(s) to {_FLOW_GRAPHS.relative_to(_REPO_ROOT)}")

### scripts.analysis.gen_flow_graphs:emit_dot  (scripts/analysis/gen_flow_graphs.py:104-133)
  104| def emit_dot(sl: dict) -> str:
  105|     """Render a flow slice to Graphviz. Members clustered; boundary nodes dashed/greyed."""
  106|     flow = sl["flow"]
  107|     lines = [
  108|         f"digraph flow_{flow} {{",
  109|         "    rankdir=LR;",
  110|         "    node [shape=box, fontsize=10];",
  111|         "",
  112|         f'    subgraph "cluster_{flow}" {{',
  113|         f'        label="{flow} — {sl["title"]}"; style="rounded";',
  114|     ]
  115|     for m in sl["members"]:
  116|         lines.append(f'        "{m}";')
  117|     lines.append("    }")
  118|     lines.append("")
  119|     if sl["boundary"]:
  120|         lines.append("    // 1-hop dependency boundary (not flow members)")
  121|         for b in sl["boundary"]:
  122|             lines.append(f'    "{b}" [style="dashed", fontcolor="#888888"];')
  123|         lines.append("")
  124|     lines.append("    // member -> member (intra-flow dependencies)")
  125|     for src, dst in sl["member_edges"]:
  126|         lines.append(f'    "{src}" -> "{dst}";')
  127|     if sl["boundary_edges"]:
  128|         lines.append("")
  129|         lines.append("    // boundary dependencies (one endpoint outside the flow)")
  130|         for src, dst in sl["boundary_edges"]:
  131|             lines.append(f'    "{src}" -> "{dst}";')
  132|     lines.append("}")
  133|     return "\n".join(lines) + "\n"

### scripts.analysis.gen_flow_graphs:slice_flow  (scripts/analysis/gen_flow_graphs.py:61-101)
   61| def slice_flow(manifest: dict, module_set: set[str], edges: dict[str, list[str]]) -> dict:
   62|     """
   63|     Return the flow's induced subgraph + 1-hop dependency boundary.
   64| 
   65|     members          : the manifest's modules (validated to exist as graph nodes).
   66|     boundary         : nodes outside `members` directly connected by an import edge.
   67|     member_edges     : (src, dst) both in members.
   68|     boundary_edges   : (src, dst) with exactly one endpoint in members.
   69|     Edges are *architectural* import relationships (src depends_on dst), not runtime order.
   70|     """
   71|     members = set(manifest["modules"])
   72|     unknown = sorted(m for m in members if m not in module_set)
   73|     if unknown:
   74|         raise ValueError(
   75|             f"flow '{manifest['flow']}': module(s) not in graph.dot node set (drift): {unknown}. "
   76|             f"Fix flow_context/{manifest['flow']}.json or regenerate graph.dot via gen_code_map.py."
   77|         )
   78| 
   79|     member_edges: set[tuple[str, str]] = set()
   80|     boundary_edges: set[tuple[str, str]] = set()
   81|     boundary: set[str] = set()
   82|     for src in sorted(edges):
   83|         for dst in edges[src]:
   84|             s_in, d_in = src in members, dst in members
   85|             if s_in and d_in:
   86|                 member_edges.add((src, dst))
   87|             elif s_in and not d_in:          # member depends_on an outside module (downstream boundary)
   88|                 boundary_edges.add((src, dst))
   89|                 boundary.add(dst)
   90|             elif d_in and not s_in:          # outside module depends_on a member (upstream boundary)
   91|                 boundary_edges.add((src, dst))
   92|                 boundary.add(src)
   93| 
   94|     return {
   95|         "flow": manifest["flow"],
   96|         "title": manifest["title"],
   97|         "members": sorted(members),
   98|         "boundary": sorted(boundary),
   99|         "member_edges": sorted(member_edges),
  100|         "boundary_edges": sorted(boundary_edges),
  101|     }

### scripts.analysis.gen_flow_graphs:load_manifest  (scripts/analysis/gen_flow_graphs.py:46-54)
   46| def load_manifest(path: Path) -> dict:
   47|     """Load + shallow-validate a flow manifest (shape only; module-existence is checked at slice time)."""
   48|     data = json.loads(path.read_text(encoding="utf-8"))
   49|     missing = [k for k in _REQUIRED_KEYS if k not in data]
   50|     if missing:
   51|         raise ValueError(f"{path.name}: manifest missing required key(s): {missing}")
   52|     if not isinstance(data["modules"], list) or not data["modules"]:
   53|         raise ValueError(f"{path.name}: 'modules' must be a non-empty list")
   54|     return data
TRIVIAL (omitted, <= 4 lines): iter_manifests

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
build_graph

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


============================== PACKET D-0105#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0105#1/2 (tier D) - root scripts.analysis.gen_html_explorer:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_graph_data -> load_analysis -> generate_html
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_html_explorer:generate_html  (scripts/analysis/gen_html_explorer.py:56-418)  [WINDOW 56-405 of a 363-line function: names defined above line 56 are out of view - list them under Need to see, do not guess]
   56| def generate_html(graph_data, analysis):
   57|     """Generate interactive HTML."""
   58|     html = """<!DOCTYPE html>
   59| <html lang="en">
   60| <head>
   61|     <meta charset="UTF-8">
   62|     <meta name="viewport" content="width=device-width, initial-scale=1.0">
   63|     <title>Tradelatest Codebase Wiring Explorer</title>
   64|     <style>
   65|         * { margin: 0; padding: 0; box-sizing: border-box; }
   66|         body {
   67|             font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
   68|             background: #f5f5f5;
   69|             color: #333;
   70|         }
   71|         .container {
   72|             display: grid;
   73|             grid-template-columns: 1fr 1fr;
   74|             height: 100vh;
   75|             gap: 1px;
   76|             background: #ddd;
   77|         }
   78|         .panel {
   79|             background: white;
   80|             overflow-y: auto;
   81|             padding: 20px;
   82|         }
   83|         .panel h2 {
   84|             margin-bottom: 15px;
   85|             color: #222;
   86|             font-size: 18px;
   87|         }
   88|         .panel h3 {
   89|             margin-top: 15px;
   90|             margin-bottom: 10px;
   91|             color: #555;
   92|             font-size: 14px;
   93|             font-weight: 600;
   94|         }
   95|         .search-box {
   96|             width: 100%;
   97|             padding: 10px;
   98|             margin-bottom: 15px;
   99|             border: 1px solid #ddd;
  100|             border-radius: 4px;
  101|             font-size: 14px;
  102|         }
  103|         .tabs {
  104|             display: flex;
  105|             gap: 5px;
  106|             margin-bottom: 15px;
  107|             border-bottom: 2px solid #eee;
  108|         }
  109|         .tab {
  110|             padding: 10px 15px;
  111|             cursor: pointer;
  112|             border: none;
  113|             background: none;
  114|             color: #666;
  115|             font-size: 14px;
  116|             border-bottom: 3px solid transparent;
  117|             transition: all 0.2s;
  118|         }
  119|         .tab.active {
  120|             color: #0066cc;
  121|             border-bottom-color: #0066cc;
  122|         }
  123|         .tab-content {
  124|             display: none;
  125|         }
  126|         .tab-content.active {
  127|             display: block;
  128|         }
  129|         .module-list {
  130|             display: flex;
  131|             flex-direction: column;
  132|             gap: 5px;
  133|         }
  134|         .module-item {
  135|             padding: 8px;
  136|             background: #f9f9f9;
  137|             border: 1px solid #eee;
  138|             border-radius: 3px;
  139|             cursor: pointer;
  140|             font-size: 13px;
  141|             font-family: 'Monaco', 'Courier', monospace;
  142|             transition: all 0.15s;
  143|         }
  144|         .module-item:hover {
  145|             background: #e3f2fd;
  146|             border-color: #0066cc;
  147|         }
  148|         .module-item.selected {
  149|             background: #0066cc;
  150|             color: white;
  151|             border-color: #0066cc;
  152|         }
  153|         .detail-section {
  154|             margin-bottom: 20px;
  155|         }
  156|         .detail-section h4 {
  157|             margin-bottom: 10px;
  158|             color: #333;
  159|             font-size: 13px;
  160|             font-weight: 600;
  161|             text-transform: uppercase;
  162|         }
  163|         .edge-list {
  164|             display: flex;
  165|             flex-direction: column;
  166|             gap: 3px;
  167|         }
  168|         .edge-item {
  169|             padding: 5px;
  170|             font-size: 12px;
  171|             font-family: 'Monaco', 'Courier', monospace;
  172|             background: #f0f0f0;
  173|             border-radius: 2px;
  174|         }
  175|         .stats-grid {
  176|             display: grid;
  177|             grid-template-columns: 1fr 1fr;
  178|             gap: 10px;
  179|             margin-bottom: 15px;
  180|         }
  181|         .stat-card {
  182|             background: #f9f9f9;
  183|             padding: 12px;
  184|             border-radius: 4px;
  185|             border: 1px solid #eee;
  186|         }
  187|         .stat-card .value {
  188|             font-size: 20px;
  189|             font-weight: bold;
  190|             color: #0066cc;
  191|         }
  192|         .stat-card .label {
  193|             font-size: 12px;
  194|             color: #666;
  195|             margin-top: 5px;
  196|         }
  197|         .package-badge {
  198|             display: inline-block;
  199|             padding: 2px 6px;
  200|             background: #e3f2fd;
  201|             color: #0066cc;
  202|             border-radius: 3px;
  203|             font-size: 11px;
  204|             font-weight: 500;
  205|             margin-right: 5px;
  206|             margin-bottom: 5px;
  207|         }
  208|         .warning-badge {
  209|             display: inline-block;
  210|             padding: 4px 8px;
  211|             background: #fff3e0;
  212|             color: #e65100;
  213|             border-radius: 3px;
  214|             font-size: 12px;
  215|             font-weight: 500;
  216|         }
  217|         .table {
  218|             width: 100%;
  219|             font-size: 12px;
  220|             border-collapse: collapse;
  221|         }
  222|         .table th {
  223|             text-align: left;
  224|             padding: 8px;
  225|             border-bottom: 2px solid #ddd;
  226|             font-weight: 600;
  227|         }
  228|         .table td {
  229|             padding: 8px;
  230|             border-bottom: 1px solid #eee;
  231|         }
  232|         .table tr:hover {
  233|             background: #f9f9f9;
  234|         }
  235|         .header {
  236|             background: #0066cc;
  237|             color: white;
  238|             padding: 20px;
  239|             text-align: center;
  240|         }
  241|         .header h1 {
  242|             font-size: 20px;
  243|             margin-bottom: 5px;
  244|         }
  245|         .header p {
  246|             font-size: 13px;
  247|             opacity: 0.9;
  248|         }
  249|     </style>
  250| </head>
  251| <body>
  252|     <div class="header">
  253|         <h1>Tradelatest Codebase Wiring Explorer</h1>
  254|         <p>351 modules | 696 dependencies | 36 packages</p>
  255|     </div>
  256| 
  257|     <div class="container">
  258|         <!-- LEFT PANEL: Module Explorer -->
  259|         <div class="panel">
  260|             <h2>Module Explorer</h2>
  261| 
  262|             <div class="tabs">
  263|                 <button class="tab active" data-tab="search">Search</button>
  264|                 <button class="tab" data-tab="packages">Packages</button>
  265|                 <button class="tab" data-tab="bottlenecks">Bottlenecks</button>
  266|             </div>
  267| 
  268|             <!-- Search Tab -->
  269|             <div id="search" class="tab-content active">
  270|                 <input type="text" class="search-box" id="searchInput" placeholder="Search modules...">
  271|                 <div class="module-list" id="searchResults"></div>
  272|             </div>
  273| 
  274|             <!-- Packages Tab -->
  275|             <div id="packages" class="tab-content">
  276|                 <div id="packagesList"></div>
  277|             </div>
  278| 
  279|             <!-- Bottlenecks Tab -->
  280|             <div id="bottlenecks" class="tab-content">
  281|                 <h3>Most Depended-On Modules</h3>
  282|                 <div class="module-list" id="bottlenecksList"></div>
  283|             </div>
  284|         </div>
  285| 
  286|         <!-- RIGHT PANEL: Module Details -->
  287|         <div class="panel">
  288|             <h2>Module Details</h2>
  289|             <div id="detailsContent">
  290|                 <p style="color: #999;">Select a module to view details...</p>
  291|             </div>
  292|         </div>
  293|     </div>
  294| 
  295|     <script>
  296|         // Embedded data
  297|         const graphData = """ + json.dumps(graph_data) + """;
  298|         const analysisData = """ + json.dumps(analysis) + """;
  299| 
  300|         // Build lookup structures
  301|         const modules = new Set(graphData.nodes);
  302|         const edgesMap = {};
  303|         const reverseEdgesMap = {};
  304| 
  305|         graphData.edges.forEach(([src, dst]) => {
  306|             if (!edgesMap[src]) edgesMap[src] = [];
  307|             if (!reverseEdgesMap[dst]) reverseEdgesMap[dst] = [];
  308|             edgesMap[src].push(dst);
  309|             reverseEdgesMap[dst].push(src);
  310|         });
  311| 
  312|         // Initialize UI
  313|         function init() {
  314|             populateSearchResults();
  315|             populatePackages();
  316|             populateBottlenecks();
  317|             setupEventListeners();
  318|         }
  319| 
  320|         function setupEventListeners() {
  321|             // Tab switching
  322|             document.querySelectorAll('.tab').forEach(btn => {
  323|                 btn.addEventListener('click', (e) => {
  324|                     const tabName = e.target.dataset.tab;
  325|                     document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  326|                     document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  327|                     e.target.classList.add('active');
  328|                     document.getElementById(tabName).classList.add('active');
  329|                 });
  330|             });
  331| 
  332|             // Search input
  333|             document.getElementById('searchInput').addEventListener('input', (e) => {
  334|                 const query = e.target.value.toLowerCase();
  335|                 populateSearchResults(query);
  336|             });
  337|         }
  338| 
  339|         function populateSearchResults(query = '') {
  340|             const results = graphData.nodes.filter(m => m.toLowerCase().includes(query));
  341|             const html = results.map(m => `
  342|                 <div class="module-item" onclick="showModuleDetails('${m}')">${m}</div>
  343|             `).join('');
  344|             document.getElementById('searchResults').innerHTML = html || '<p style="color: #999; padding: 10px;">No results</p>';
  345|         }
  346| 
  347|         function populatePackages() {
  348|             const html = Object.entries(graphData.packages).map(([pkg, mods]) => `
  349|                 <div style="margin-bottom: 15px;">
  350|                     <h4 style="color: #333; font-size: 12px; margin-bottom: 8px;">${pkg} (${mods.length})</h4>
  351|                     <div class="module-list">
  352|                         ${mods.slice(0, 5).map(m => `
  353|                             <div class="module-item" onclick="showModuleDetails('${m}')">${m}</div>
  354|                         `).join('')}
  355|                         ${mods.length > 5 ? `<div style="padding: 5px; color: #999; font-size: 12px;">... and ${mods.length - 5} more</div>` : ''}
  356|                     </div>
  357|                 </div>
  358|             `).join('');
  359|             document.getElementById('packagesList').innerHTML = html;
  360|         }
  361| 
  362|         function populateBottlenecks() {
  363|             const top = analysisData.critical_modules.most_depended_on.slice(0, 10);
  364|             const html = top.map(([mod, count]) => `
  365|                 <div class="module-item" onclick="showModuleDetails('${mod}')">
  366|                     <strong>${mod}</strong> <span style="float: right; color: #999;">${count}</span>
  367|                 </div>
  368|             `).join('');
  369|             document.getElementById('bottlenecksList').innerHTML = html;
  370|         }
  371| 
  372|         function showModuleDetails(moduleName) {
  373|             const deps = edgesMap[moduleName] || [];
  374|             const dependents = reverseEdgesMap[moduleName] || [];
  375|             const pkg = moduleName.split('.')[0];
  376| 
  377|             const html = `
  378|                 <div class="detail-section">
  379|                     <h3 style="font-size: 16px; margin-bottom: 10px;">
  380|                         ${moduleName}
  381|                         <span class="package-badge">${pkg}</span>
  382|                     </h3>
  383|                 </div>
  384| 
  385|                 <div class="detail-section">
  386|                     <h4>Dependencies (${deps.length})</h4>
  387|                     ${deps.length === 0 ? '<p style="color: #999; font-size: 12px;">No dependencies</p>' : `
  388|                         <div class="edge-list">
  389|                             ${deps.slice(0, 15).map(d => `
  390|                                 <div class="edge-item">-> ${d}</div>
  391|                             `).join('')}
  392|                             ${deps.length > 15 ? `<div style="padding: 5px; color: #999; font-size: 12px;">... and ${deps.length - 15} more</div>` : ''}
  393|                         </div>
  394|                     `}
  395|                 </div>
  396| 
  397|                 <div class="detail-section">
  398|                     <h4>Depended On By (${dependents.length})</h4>
  399|                     ${dependents.length === 0 ? '<p style="color: #999; font-size: 12px;">No dependents</p>' : `
  400|                         <div class="edge-list">
  401|                             ${dependents.slice(0, 15).map(d => `
  402|                                 <div class="edge-item"><- ${d}</div>
  403|                             `).join('')}
  404|                             ${dependents.length > 15 ? `<div style="padding: 5px; color: #999; font-size: 12px;">... and ${dependents.length - 15} more</div>` : ''}
  405|                         </div>
TRIVIAL (omitted, <= 4 lines): load_analysis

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


============================== PACKET D-0105#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0105#2/2 (tier D) - root scripts.analysis.gen_html_explorer:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_graph_data -> load_analysis -> generate_html
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_html_explorer:generate_html  (scripts/analysis/gen_html_explorer.py:56-418)  [WINDOW 376-418 of a 363-line function: names defined above line 376 are out of view - list them under Need to see, do not guess]
   56| def generate_html(graph_data, analysis):
   57|     """Generate interactive HTML."""
   58|     html = """<!DOCTYPE html>
   59| <html lang="en">
   60| <head>
   61|     <meta charset="UTF-8">
   62|     <meta name="viewport" content="width=device-width, initial-scale=1.0">
  ...
  376| 
  377|             const html = `
  378|                 <div class="detail-section">
  379|                     <h3 style="font-size: 16px; margin-bottom: 10px;">
  380|                         ${moduleName}
  381|                         <span class="package-badge">${pkg}</span>
  382|                     </h3>
  383|                 </div>
  384| 
  385|                 <div class="detail-section">
  386|                     <h4>Dependencies (${deps.length})</h4>
  387|                     ${deps.length === 0 ? '<p style="color: #999; font-size: 12px;">No dependencies</p>' : `
  388|                         <div class="edge-list">
  389|                             ${deps.slice(0, 15).map(d => `
  390|                                 <div class="edge-item">-> ${d}</div>
  391|                             `).join('')}
  392|                             ${deps.length > 15 ? `<div style="padding: 5px; color: #999; font-size: 12px;">... and ${deps.length - 15} more</div>` : ''}
  393|                         </div>
  394|                     `}
  395|                 </div>
  396| 
  397|                 <div class="detail-section">
  398|                     <h4>Depended On By (${dependents.length})</h4>
  399|                     ${dependents.length === 0 ? '<p style="color: #999; font-size: 12px;">No dependents</p>' : `
  400|                         <div class="edge-list">
  401|                             ${dependents.slice(0, 15).map(d => `
  402|                                 <div class="edge-item"><- ${d}</div>
  403|                             `).join('')}
  404|                             ${dependents.length > 15 ? `<div style="padding: 5px; color: #999; font-size: 12px;">... and ${dependents.length - 15} more</div>` : ''}
  405|                         </div>
  406|                     `}
  407|                 </div>
  408|             `;
  409|             document.getElementById('detailsContent').innerHTML = html;
  410|         }
  411| 
  412|         // Initialize on load
  413|         init();
  414|     </script>
  415| </body>
  416| </html>
  417| """
  418|     return html
TRIVIAL (omitted, <= 4 lines): load_analysis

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


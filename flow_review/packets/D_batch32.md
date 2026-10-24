EPIC-86 TIER D batch 32 (wave D1): 5 flows, ~1484 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0189#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0189#1/2 (tier D) - root scripts.analysis.run_zonegate_xauusd_2m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_zonegate_xauusd_2m:main  (scripts/analysis/run_zonegate_xauusd_2m.py:87-444)  [WINDOW 87-436 of a 358-line function: names defined above line 87 are out of view - list them under Need to see, do not guess]
   87| def main() -> int:
   88|     from config_layer.production_config import get_prod_section
   89|     from engines.live_engine import BitNetZoneGate, ZoneFeatureOrderError, get_zone_gate
   90|     from engines.zone_cluster_score import score_zone_cluster
   91|     from features.feature_pipeline import FeaturePipeline
   92|     from features.feature_schema import (
   93|         CANONICAL_FEATURE_ORDER,
   94|         FEATURE_ORDER_HASH,
   95|         SCHEMA_HASH,
   96|         SCHEMA_V3_ALIASES,
   97|     )
   98|     from data_ingestion.xauusd_phase1_candidate import (
   99|         PHASE1_SHA256,
  100|         PHASE1_STATUS,
  101|         guard_xauusd_csv_path,
  102|     )
  103| 
  104|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  105|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  106| 
  107|     corpus = Path(guard_xauusd_csv_path("data/mt5/XAUUSD_M15.csv", "XAUUSD"))
  108|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  109|     df = _corpus_load(corpus, sequence_check=False).frame()
  110|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  111|     corpus_sha = _sha256_file(corpus)
  112| 
  113|     print(f"corpus rows={len(df)} range={df.timestamp.iloc[0]} .. {df.timestamp.iloc[-1]}")
  114|     print(f"corpus sha256={corpus_sha[:16]}... phase1_status={PHASE1_STATUS}")
  115| 
  116|     end = df["timestamp"].max()
  117|     start = end - pd.DateOffset(months=2)
  118|     mask = (df["timestamp"] >= start) & (df["timestamp"] <= end)
  119|     print(f"2m window: {start} .. {end}  n={int(mask.sum())}")
  120| 
  121|     print("building features on full corpus (warmup)...")
  122|     pipe = FeaturePipeline(df)
  123|     enriched, vectors = pipe.run()
  124|     print(f"enriched={len(enriched)} vectors={vectors.shape}")
  125| 
  126|     if "timestamp" not in enriched.columns:
  127|         raise RuntimeError("FeaturePipeline output missing timestamp column")
  128|     enr_ts = pd.to_datetime(enriched["timestamp"])
  129|     enr_mask = (enr_ts >= start) & (enr_ts <= end)
  130|     window_df = enriched.loc[enr_mask].reset_index(drop=True)
  131|     print(
  132|         f"window enriched rows={len(window_df)} "
  133|         f"ts={window_df.timestamp.iloc[0]} .. {window_df.timestamp.iloc[-1]}"
  134|     )
  135| 
  136|     cols = [c for c in CANONICAL_FEATURE_ORDER if c in window_df.columns]
  137|     records = window_df[cols].to_dict(orient="records")
  138|     timestamps = [str(t) for t in window_df["timestamp"].tolist()]
  139| 
  140|     # ── resolve production artifact + knobs ─────────────────────────────
  141|     er = get_prod_section("engine_runner")
  142|     how_path = str(er.get("feature_cluster_similarity_registry_path") or ACTIVE_ARTIFACT_DEFAULT)
  143|     zcfg = er.get("feature_cluster_similarity") or {}
  144|     if not isinstance(zcfg, dict):
  145|         zcfg = {}
  146| 
  147|     thr = float(er.get("feature_cluster_similarity_cluster_threshold", zcfg.get("threshold", 0.25)) or 0.25)
  148|     top_k = int(zcfg.get("top_k", 3))
  149|     cluster_min_n = int(zcfg.get("cluster_min_n", 2))
  150|     cluster_spread_max = float(zcfg.get("cluster_spread_max", 0.15))
  151|     feature_cluster_similarity_mode = str(er.get("feature_cluster_similarity_mode", "hard"))
  152| 
  153|     artifact_path = how_path.replace("\\", "/")
  154|     # Prefer repo-relative
  155|     try:
  156|         artifact_path = str(Path(artifact_path).resolve().relative_to(ROOT)).replace(
  157|             "\\", "/"
  158|         )
  159|     except Exception:
  160|         pass
  161| 
  162|     resolver_detail: dict = {"how_path": how_path, "artifact_path": artifact_path}
  163|     try:
  164|         from config_layer.model_resolver import resolve_zone_gate_runtime
  165| 
  166|         resolved = resolve_zone_gate_runtime(how_path=how_path)
  167|         art = resolved.require_artifact()
  168|         artifact_path = str(art).replace("\\", "/")
  169|         try:
  170|             artifact_path = str(Path(artifact_path).resolve().relative_to(ROOT)).replace(
  171|                 "\\", "/"
  172|             )
  173|         except Exception:
  174|             pass
  175|         resolver_detail.update(
  176|             {
  177|                 "version": getattr(resolved, "version", None),
  178|                 "identity_parity": getattr(resolved, "identity_parity", None),
  179|                 "resolved_artifact": artifact_path,
  180|             }
  181|         )
  182|     except Exception as e:
  183|         resolver_detail["resolver_error"] = f"{type(e).__name__}: {e}"
  184|         print(f"resolver soft-fail: {e}; using how_path={how_path}")
  185| 
  186|     p_art = Path(artifact_path)
  187|     if not p_art.exists():
  188|         p_art = ROOT / artifact_path
  189|     if not p_art.exists():
  190|         raise FileNotFoundError(f"ZoneGate artifact missing: {artifact_path}")
  191| 
  192|     bundle = json.loads(p_art.read_text(encoding="utf-8"))
  193|     feature_order = list(bundle.get("feature_order") or [])
  194|     n_zones = len(bundle.get("zones") or [])
  195| 
  196|     # Registry active pointer
  197|     reg_path = ROOT / "models" / "zone_gate_registry.json"
  198|     registry_active = {}
  199|     if reg_path.exists():
  200|         zreg = json.loads(reg_path.read_text(encoding="utf-8"))
  201|         registry_active = {
  202|             k: {"model_file": v.get("model_file"), "version": v.get("version")}
  203|             for k, v in zreg.items()
  204|             if isinstance(v, dict) and v.get("active")
  205|         }
  206| 
  207|     live = list(CANONICAL_FEATURE_ORDER)
  208|     missing = [n for n in feature_order if n not in live]
  209|     feature_alignment = {
  210|         "trained_feature_order_dim": len(feature_order),
  211|         "live_canonical_dim": len(live),
  212|         "missing_from_live": missing,
  213|         "live_names_not_scored": [n for n in live if n not in set(feature_order)],
  214|         "renames_applied": dict(SCHEMA_V3_ALIASES),
  215|         "name_set_subset_ok": missing == [],
  216|         "has_macd_hist_z": "macd_hist_z" in feature_order,
  217|         "has_candle_range": "candle_range" in feature_order,
  218|         "no_v3_names": not ({"macd_hist", "wick_size"} & set(feature_order)),
  219|     }
  220| 
  221|     # Retired v3 must FAIL_CLOSED
  222|     v3_status = None
  223|     try:
  224|         BitNetZoneGate(zone_path=RETIRED_V3)
  225|         v3_status = "UNEXPECTED_OK — safety net broken"
  226|     except ZoneFeatureOrderError as e:
  227|         v3_status = f"FAIL_CLOSED_OK: {type(e).__name__}"
  228|     except Exception as e:
  229|         v3_status = f"{type(e).__name__}: {e}"
  230| 
  231|     print(f"loading ZoneGate artifact={artifact_path} n_zones={n_zones}")
  232|     zg = get_zone_gate(str(p_art))
  233|     print(
  234|         f"loaded feature_order_dim={len(getattr(zg, 'feature_order', []) or [])} "
  235|         f"zones={len(getattr(zg, '_zones', []) or [])}"
  236|     )
  237|     print(
  238|         f"knobs thr={thr} top_k={top_k} cluster_min_n={cluster_min_n} "
  239|         f"cluster_spread_max={cluster_spread_max} feature_cluster_similarity_mode={feature_cluster_similarity_mode}"
  240|     )
  241| 
  242|     scores = np.full(len(records), np.nan)
  243|     best_zone_scores = np.full(len(records), np.nan)
  244|     passed_arr = np.zeros(len(records), dtype=np.int8)
  245|     best_zone_ids: list = []
  246|     top_score_lens = np.zeros(len(records), dtype=np.int16)
  247|     exceptions = 0
  248|     blocked = 0
  249|     first_err = None
  250|     reason_counts: Counter = Counter()
  251|     zone_id_counts: Counter = Counter()
  252| 
  253|     for i, feat in enumerate(records):
  254|         try:
  255|             out = score_zone_cluster(
  256|                 feat,
  257|                 zg,
  258|                 feature_cluster_similarity_cluster_threshold=thr,
  259|                 cluster_min_n=cluster_min_n,
  260|                 cluster_spread_max=cluster_spread_max,
  261|             )
  262|             sc = float(out.get("score", float("nan")))
  263|             scores[i] = sc
  264|             bzs = out.get("best_zone_score")
  265|             best_zone_scores[i] = (
  266|                 float(bzs) if bzs is not None else float("nan")
  267|             )
  268|             bz = out.get("best_zone_id")
  269|             best_zone_ids.append(str(bz) if bz is not None else "")
  270|             if bz is not None:
  271|                 zone_id_counts[str(bz)] += 1
  272|             tops = out.get("top_scores") or []
  273|             top_score_lens[i] = int(len(tops))
  274|             ok = bool(out.get("passed", False))
  275|             passed_arr[i] = 1 if ok else 0
  276|             if not ok:
  277|                 blocked += 1
  278|                 reason_counts["blocked"] += 1
  279|             else:
  280|                 reason_counts["passed"] += 1
  281|         except Exception as e:
  282|             exceptions += 1
  283|             best_zone_ids.append("")
  284|             reason_counts[type(e).__name__] += 1
  285|             if first_err is None:
  286|                 first_err = f"{type(e).__name__}: {e}"
  287| 
  288|     score_stats = _stats(scores)
  289|     best_stats = _stats(best_zone_scores)
  290|     pass_rate = float(passed_arr.mean()) if len(passed_arr) else 0.0
  291| 
  292|     print(
  293|         f"EXECUTED n={len(records)} mean={score_stats.get('mean')} "
  294|         f"std={score_stats.get('std')} pass_rate={pass_rate:.4f} "
  295|         f"blocked={blocked} exceptions={exceptions}"
  296|     )
  297|     print(f"best_zone_id top: {zone_id_counts.most_common(8)}")
  298| 
  299|     score_table = {
  300|         "timestamp": timestamps,
  301|         "zone_score": [
  302|             None if not np.isfinite(x) else round(float(x), 6) for x in scores
  303|         ],
  304|         "best_zone_score": [
  305|             None if not np.isfinite(x) else round(float(x), 6)
  306|             for x in best_zone_scores
  307|         ],
  308|         "passed": [int(x) for x in passed_arr],
  309|         "best_zone_id": best_zone_ids,
  310|         "n_top_scores": [int(x) for x in top_score_lens],
  311|     }
  312|     scores_csv = OUT_DIR / f"zonegate_scores_xauusd_2m_{ts}.csv"
  313|     pd.DataFrame(score_table).to_csv(scores_csv, index=False)
  314| 
  315|     active_version = None
  316|     av = ROOT / "configs" / "production" / "ACTIVE_VERSION"
  317|     if av.exists():
  318|         active_version = av.read_text(encoding="utf-8").strip()
  319| 
  320|     manifest = {
  321|         "run_id": f"zonegate_xauusd_2m_{ts}",
  322|         "timestamp_utc": ts,
  323|         "task": (
  324|             "Run ZoneGate trained registry on XAUUSD ~2 months M15 "
  325|             "(same window as Gaussian run); record output"
  326|         ),
  327|         "authority": (
  328|             "OBSERVATION_ONLY — no promote / no config edit / no economic claim"
  329|         ),
  330|         "instrument": "XAUUSD",
  331|         "timeframe": "M15",
  332|         "active_config": active_version,
  333|         "paired_with": "results/gaussian_xauusd_2m/gaussian_xauusd_2m_LATEST.json",
  334|         "corpus": {
  335|             "path": str(corpus).replace("\\", "/"),
  336|             "sha256": corpus_sha,
  337|             "phase1_pin": PHASE1_SHA256,
  338|             "phase1_status": PHASE1_STATUS,
  339|             "full_rows": int(len(df)),
  340|             "full_range": [str(df.timestamp.iloc[0]), str(df.timestamp.iloc[-1])],
  341|         },
  342|         "window": {
  343|             "definition": (
  344|                 "trailing 2 calendar months from corpus end "
  345|                 "(export_xauusd_window DEFAULT_MONTHS=2)"
  346|             ),
  347|             "named_export_file": WINDOW_NOTE,
  348|             "start": str(start),
  349|             "end": str(end),
  350|             "n_bars_raw_mask": int(mask.sum()),
  351|             "n_bars_scored": len(records),
  352|             "ts_first_scored": timestamps[0] if timestamps else None,
  353|             "ts_last_scored": timestamps[-1] if timestamps else None,
  354|         },
  355|         "feature_pipeline": {
  356|             "schema_hash": SCHEMA_HASH,
  357|             "feature_order_hash": FEATURE_ORDER_HASH,
  358|             "canonical_dim": len(CANONICAL_FEATURE_ORDER),
  359|             "warmup": "features built on FULL frozen corpus, then 2m slice applied",
  360|             "vector_shape_full": list(vectors.shape),
  361|         },
  362|         "zonegate_model": {
  363|             "kind": "trained_zone_registry",
  364|             "active_registry_entries": registry_active,
  365|             "artifact_path": artifact_path,
  366|             "artifact_sha256": _sha256_file(p_art),
  367|             "n_zones": n_zones,
  368|             "schema_version": bundle.get("schema_version"),
  369|             "feature_order": feature_order,
  370|             "feature_order_dim": len(feature_order),
  371|             "feature_alignment": feature_alignment,
  372|             "resolver": resolver_detail,
  373|             "retired_v3_load": v3_status,
  374|             "pit_provenance": (
  375|                 "PIT_UNCLEAN (centered_swings + global_batch_volatility_regime "
  376|                 "training era; F-051) — v4 is alignment remap, not retrain"
  377|             ),
  378|             "score_path": "score_zone_cluster (production EngineRunner path)",
  379|             "knobs": {
  380|                 "feature_cluster_similarity_mode": feature_cluster_similarity_mode,
  381|                 "feature_cluster_similarity_cluster_threshold": thr,
  382|                 "top_k": top_k,
  383|                 "cluster_min_n": cluster_min_n,
  384|                 "cluster_spread_max": cluster_spread_max,
  385|                 "feature_cluster_similarity_registry_path_config": how_path,
  386|             },
  387|         },
  388|         "runtime": {
  389|             "n_rows": len(records),
  390|             "exceptions": exceptions,
  391|             "first_error": first_err,
  392|             "blocked": blocked,
  393|             "passed": int(passed_arr.sum()),
  394|             "pass_rate": pass_rate,
  395|             "block_rate": blocked / max(len(records), 1),
  396|             "reason_counts": dict(reason_counts),
  397|             "best_zone_id_counts": dict(zone_id_counts.most_common(20)),
  398|             "status": (
  399|                 "EXECUTED"
  400|                 if exceptions == 0
  401|                 else "EXECUTED_WITH_ERRORS"
  402|             ),
  403|         },
  404|         "score_stats": score_stats,
  405|         "best_zone_score_stats": best_stats,
  406|         "artifacts": {
  407|             "scores_csv": str(scores_csv).replace("\\", "/"),
  408|         },
  409|         "interpretation_guardrails": [
  410|             "Descriptive stats only — NOT economic validation, NOT promote "
  411|             "authority (§6.5).",
  412|             "F-036: zone channel NON_PIVOTAL on crypto majors (byte-identical "
  413|             "ledgers across weight/threshold cells).",
  414|             "F-041B: zone labels HONEST_NO_EDGE under forward_walk; geometric "
  415|             "gate only (labels unread at runtime).",
  416|             "PIT_UNCLEAN provenance carried on v4 artifact — no causal "
  417|             "revalidation performed by this run.",
  418|             "Same 2m XAUUSD window as Gaussian run for paired observation.",
  419|         ],
  420|     }
  421| 
  422|     manifest_path = OUT_DIR / f"zonegate_xauusd_2m_manifest_{ts}.json"
  423|     latest_path = OUT_DIR / "zonegate_xauusd_2m_LATEST.json"
  424|     for path in (manifest_path, latest_path):
  425|         manifest["artifacts"]["manifest_json"] = str(manifest_path).replace("\\", "/")
  426|         manifest["artifacts"]["latest_json"] = str(latest_path).replace("\\", "/")
  427|         path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  428| 
  429|     print("--- DONE ---")
  430|     print(f"manifest: {manifest_path}")
  431|     print(f"scores:   {scores_csv}")
  432|     print(f"latest:   {latest_path}")
  433|     print(json.dumps({
  434|         "status": manifest["runtime"]["status"],
  435|         "score_stats": score_stats,
  436|         "pass_rate": pass_rate,
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.model_resolver:resolve_zone_gate_runtime  src/config_layer/model_resolver.py:370  `def resolve_zone_gate_runtime(`  - Spine helper: resolve ZoneGate with fail-closed artifact + HOW parity.
- engines.live_engine:BitNetZoneGate.__init__  src/engines/live_engine.py:100  `def __init__(`  - Parameters
- engines.live_engine:get_zone_gate  src/engines/live_engine.py:415  `def get_zone_gate(`  - Get (or create) the singleton BitNetZoneGate.
- engines.zone_cluster_score:score_zone_cluster  src/engines/zone_cluster_score.py:26  `def score_zone_cluster(`  - Score one feature dict against a loaded BitNetZoneGate.
- config_layer.model_resolver:ResolvedModel.require_artifact  src/config_layer/model_resolver.py:68  `def require_artifact(self) -> Path:`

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


============================== PACKET D-0189#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0189#2/2 (tier D) - root scripts.analysis.run_zonegate_xauusd_2m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _stats
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.run_zonegate_xauusd_2m:main  (scripts/analysis/run_zonegate_xauusd_2m.py:87-444)  [WINDOW 407-444 of a 358-line function: names defined above line 407 are out of view - list them under Need to see, do not guess]
   87| def main() -> int:
   88|     from config_layer.production_config import get_prod_section
   89|     from engines.live_engine import BitNetZoneGate, ZoneFeatureOrderError, get_zone_gate
   90|     from engines.zone_cluster_score import score_zone_cluster
   91|     from features.feature_pipeline import FeaturePipeline
   92|     from features.feature_schema import (
   93|         CANONICAL_FEATURE_ORDER,
  ...
  407|             "scores_csv": str(scores_csv).replace("\\", "/"),
  408|         },
  409|         "interpretation_guardrails": [
  410|             "Descriptive stats only — NOT economic validation, NOT promote "
  411|             "authority (§6.5).",
  412|             "F-036: zone channel NON_PIVOTAL on crypto majors (byte-identical "
  413|             "ledgers across weight/threshold cells).",
  414|             "F-041B: zone labels HONEST_NO_EDGE under forward_walk; geometric "
  415|             "gate only (labels unread at runtime).",
  416|             "PIT_UNCLEAN provenance carried on v4 artifact — no causal "
  417|             "revalidation performed by this run.",
  418|             "Same 2m XAUUSD window as Gaussian run for paired observation.",
  419|         ],
  420|     }
  421| 
  422|     manifest_path = OUT_DIR / f"zonegate_xauusd_2m_manifest_{ts}.json"
  423|     latest_path = OUT_DIR / "zonegate_xauusd_2m_LATEST.json"
  424|     for path in (manifest_path, latest_path):
  425|         manifest["artifacts"]["manifest_json"] = str(manifest_path).replace("\\", "/")
  426|         manifest["artifacts"]["latest_json"] = str(latest_path).replace("\\", "/")
  427|         path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
  428| 
  429|     print("--- DONE ---")
  430|     print(f"manifest: {manifest_path}")
  431|     print(f"scores:   {scores_csv}")
  432|     print(f"latest:   {latest_path}")
  433|     print(json.dumps({
  434|         "status": manifest["runtime"]["status"],
  435|         "score_stats": score_stats,
  436|         "pass_rate": pass_rate,
  437|         "blocked": blocked,
  438|         "exceptions": exceptions,
  439|         "best_zone_id_counts": dict(zone_id_counts.most_common(8)),
  440|         "feature_alignment_ok": feature_alignment["name_set_subset_ok"]
  441|         and feature_alignment["no_v3_names"],
  442|         "v3_retired": v3_status,
  443|     }, indent=2, default=str))
  444|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.model_resolver:resolve_zone_gate_runtime  src/config_layer/model_resolver.py:370  `def resolve_zone_gate_runtime(`  - Spine helper: resolve ZoneGate with fail-closed artifact + HOW parity.
- engines.live_engine:BitNetZoneGate.__init__  src/engines/live_engine.py:100  `def __init__(`  - Parameters
- engines.live_engine:get_zone_gate  src/engines/live_engine.py:415  `def get_zone_gate(`  - Get (or create) the singleton BitNetZoneGate.
- engines.zone_cluster_score:score_zone_cluster  src/engines/zone_cluster_score.py:26  `def score_zone_cluster(`  - Score one feature dict against a loaded BitNetZoneGate.
- config_layer.model_resolver:ResolvedModel.require_artifact  src/config_layer/model_resolver.py:68  `def require_artifact(self) -> Path:`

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


============================== PACKET D-0192 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0192 (tier D) - root scripts.analysis.search_xauusd_candidate_window:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_window -> export_trailing_months -> count_candidates -> densest_span
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.search_xauusd_candidate_window:main  (scripts/analysis/search_xauusd_candidate_window.py:170-269)
  170| def main() -> int:
  171|     OUT_ROOT.mkdir(parents=True, exist_ok=True)
  172|     src = guard_xauusd_csv_path("data/XAUUSD_M15.csv", INSTRUMENT)
  173|     df = pd.read_csv(src, parse_dates=["timestamp"])
  174|     last_ts = df["timestamp"].max()
  175|     print(
  176|         f"corpus rows={len(df)} end={last_ts} parent_sha={PHASE1_SHA256[:16]}…",
  177|         flush=True,
  178|     )
  179| 
  180|     results: list[dict] = []
  181|     # Expand trailing months until >=10 candidates or wall-clock too long
  182|     for m in (2, 3, 4, 5, 6, 8, 10, 12, 15, 18):
  183|         rec = run_window(df, last_ts, m, gate="0")
  184|         results.append(rec)
  185|         if rec.get("ok") and int(rec.get("n_candidates") or 0) >= 10:
  186|             print(f"STOP: months={m} n_candidates={rec['n_candidates']}", flush=True)
  187|             break
  188|         if float(rec.get("elapsed_s") or 0) > 180:
  189|             print(
  190|                 f"STOP: months={m} wall {rec['elapsed_s']}s > 180s expansion cap",
  191|                 flush=True,
  192|             )
  193|             break
  194| 
  195|     eligible = [r for r in results if r.get("ok") and int(r.get("n_candidates") or 0) >= 5]
  196|     report: dict = {
  197|         "candidate_definition": (
  198|             "STATE_TRANSITION with state_to==RETEST "
  199|             "(CRT retest opportunity; may still be FILTER_REJECTED by session)"
  200|         ),
  201|         "gate": "BACKTEST_ENGINE_GATE=0",
  202|         "time_budget": "prefer under_120s wall clock per arm",
  203|         "target_candidates": "5-10",
  204|         "corpus": "data/mt5/XAUUSD_M15.csv via guard (PHASE1 frozen)",
  205|         "trailing_search": [
  206|             {k: v for k, v in r.items() if k != "retest_timestamps"} for r in results
  207|         ],
  208|         "retest_lists": {
  209|             str(r["months"]): r.get("retest_timestamps") for r in results if r.get("ok")
  210|         },
  211|     }
  212| 
  213|     if eligible:
  214|         # Prefer enough candidates, then fewer rows, then faster
  215|         def score(r: dict) -> tuple:
  216|             n = int(r["n_candidates"])
  217|             # band: 5-10 preferred over >>10 if still meeting minimum
  218|             band = 0 if 5 <= n <= 10 else (1 if n > 10 else 2)
  219|             return (band, r["csv_rows"], r["elapsed_s"])
  220| 
  221|         best = min(eligible, key=score)
  222|         report["recommended_trailing_window"] = {
  223|             k: v for k, v in best.items() if k != "retest_timestamps"
  224|         }
  225|         for n in (5, 8, 10):
  226|             span = densest_span(best.get("retest_timestamps") or [], n)
  227|             if span:
  228|                 report[f"densest_span_for_{n}_retests"] = span
  229| 
  230|         # Also recommend smallest trailing that hits each threshold
  231|         for thr in (5, 8, 10):
  232|             hits = [
  233|                 r
  234|                 for r in results
  235|                 if r.get("ok") and int(r.get("n_candidates") or 0) >= thr
  236|             ]
  237|             if hits:
  238|                 h = min(hits, key=lambda r: (r["csv_rows"], r["elapsed_s"]))
  239|                 report[f"smallest_trailing_ge_{thr}"] = {
  240|                     k: v for k, v in h.items() if k != "retest_timestamps"
  241|                 }
  242|     else:
  243|         report["recommended_trailing_window"] = None
  244|         report["note"] = "No trailing window in search hit >=5 RETEST candidates"
  245| 
  246|     outp = OUT_ROOT / "window_search_report.json"
  247|     outp.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
  248|     print("REPORT", outp, flush=True)
  249|     # human summary
  250|     print("--- SUMMARY ---", flush=True)
  251|     for r in results:
  252|         if not r.get("ok"):
  253|             print(f"  {r['months']}m FAIL {r}", flush=True)
  254|             continue
  255|         print(
  256|             f"  {r['months']:>2}m  rows={r['csv_rows']:<6}  "
  257|             f"candidates(RETEST)={r['n_candidates']:<3}  "
  258|             f"filter={r['n_filter_rejected']:<3}  trades={r['approved_trades']:<3}  "
  259|             f"time={r['elapsed_s']:.1f}s  under_2m={r['under_120s']}",
  260|             flush=True,
  261|         )
  262|     rec = report.get("recommended_trailing_window")
  263|     if rec:
  264|         print(
  265|             f"RECOMMENDED: trailing {rec['months']}m | rows={rec['csv_rows']} | "
  266|             f"candidates={rec['n_candidates']} | {rec['elapsed_s']}s | {rec['csv_path']}",
  267|             flush=True,
  268|         )
  269|     return 0

### scripts.analysis.search_xauusd_candidate_window:run_window  (scripts/analysis/search_xauusd_candidate_window.py:83-144)
   83| def run_window(df: pd.DataFrame, last_ts, months: int, gate: str = "0") -> dict:
   84|     path, nrows, first, last = export_trailing_months(df, last_ts, months)
   85|     out_dir = OUT_ROOT / f"trail_{months}m_gate{gate}"
   86|     out_dir.mkdir(parents=True, exist_ok=True)
   87|     env = os.environ.copy()
   88|     env["PYTHONPATH"] = str(ROOT / "src")
   89|     env["BACKTEST_ENGINE_GATE"] = gate
   90|     cmd = [
   91|         sys.executable,
   92|         str(ROOT / "src" / "runtime" / "backtest_v2.py"),
   93|         "--csv",
   94|         str(path),
   95|         "--instrument",
   96|         INSTRUMENT,
   97|         "--output",
   98|         str(out_dir),
   99|         "--scorer",
  100|         "calibrated",
  101|     ]
  102|     console = out_dir / "console.txt"
  103|     t0 = time.perf_counter()
  104|     with console.open("w", encoding="utf-8") as cf:
  105|         proc = subprocess.run(cmd, env=env, stdout=cf, stderr=subprocess.STDOUT, cwd=str(ROOT))
  106|     elapsed = time.perf_counter() - t0
  107|     runs = sorted(out_dir.glob("run_*"), key=lambda p: p.stat().st_mtime)
  108|     if not runs:
  109|         return {
  110|             "months": months,
  111|             "ok": False,
  112|             "elapsed_s": round(elapsed, 2),
  113|             "exit": proc.returncode,
  114|             "error": "no run dir",
  115|         }
  116|     run_dir = runs[-1]
  117|     events = run_dir / f"{INSTRUMENT}_events.jsonl"
  118|     summary = json.loads((run_dir / f"{INSTRUMENT}_summary.json").read_text(encoding="utf-8"))
  119|     c = count_candidates(events)
  120|     rec = {
  121|         "months": months,
  122|         "ok": True,
  123|         "exit": proc.returncode,
  124|         "elapsed_s": round(elapsed, 2),
  125|         "csv_path": path.relative_to(ROOT).as_posix(),
  126|         "csv_rows": nrows,
  127|         "first_ts": str(first),
  128|         "last_ts": str(last),
  129|         "run_dir": run_dir.relative_to(ROOT).as_posix(),
  130|         "approved_trades": summary.get("approved_trades"),
  131|         "total_setups": summary.get("total_setups"),
  132|         "n_retest": c["n_retest"],
  133|         "n_filter_rejected": c["n_filter_rejected"],
  134|         "n_execution": c["n_execution"],
  135|         "n_trade_opened": c["n_trade_opened"],
  136|         "n_candidates": c["n_candidates"],
  137|         "filter_reasons": c["filter_reasons"],
  138|         "retest_timestamps": c["retest_timestamps"],
  139|         "under_120s": elapsed < 120.0,
  140|     }
  141|     slim = {k: v for k, v in rec.items() if k != "retest_timestamps"}
  142|     print(json.dumps(slim, indent=2), flush=True)
  143|     print("  retests:", c["retest_timestamps"], flush=True)
  144|     return rec

### scripts.analysis.search_xauusd_candidate_window:export_trailing_months  (scripts/analysis/search_xauusd_candidate_window.py:38-45)
   38| def export_trailing_months(df: pd.DataFrame, last_ts, months: int) -> tuple[Path, int, pd.Timestamp, pd.Timestamp]:
   39|     cutoff = last_ts - pd.DateOffset(months=months)
   40|     w = df[df["timestamp"] >= cutoff].reset_index(drop=True)
   41|     first, last = w["timestamp"].min(), w["timestamp"].max()
   42|     name = f"XAUUSD_W{first.date()}-to-{last.date()}.csv"
   43|     path = DATA / name
   44|     w.to_csv(path, index=False)
   45|     return path, len(w), first, last

### scripts.analysis.search_xauusd_candidate_window:count_candidates  (scripts/analysis/search_xauusd_candidate_window.py:48-80)
   48| def count_candidates(events_path: Path) -> dict:
   49|     n_retest = 0
   50|     n_filter = 0
   51|     n_exec = 0
   52|     n_trade = 0
   53|     retest_ts: list[str] = []
   54|     filter_reasons: Counter = Counter()
   55|     for line in events_path.read_text(encoding="utf-8").splitlines():
   56|         if not line.strip():
   57|             continue
   58|         e = json.loads(line)
   59|         ev = e.get("event") or e.get("kind")
   60|         if ev == "STATE_TRANSITION":
   61|             to = e.get("state_to")
   62|             if to == "RETEST":
   63|                 n_retest += 1
   64|                 retest_ts.append(str(e.get("timestamp")))
   65|             if to == "EXECUTION":
   66|                 n_exec += 1
   67|         if ev == "FILTER_REJECTED":
   68|             n_filter += 1
   69|             filter_reasons[str(e.get("reason"))] += 1
   70|         if ev in ("TRADE_OPENED", "TRADE_OPEN"):
   71|             n_trade += 1
   72|     return {
   73|         "n_retest": n_retest,
   74|         "n_filter_rejected": n_filter,
   75|         "n_execution": n_exec,
   76|         "n_trade_opened": n_trade,
   77|         "retest_timestamps": retest_ts,
   78|         "filter_reasons": dict(filter_reasons),
   79|         "n_candidates": n_retest,
   80|     }

### scripts.analysis.search_xauusd_candidate_window:densest_span  (scripts/analysis/search_xauusd_candidate_window.py:147-167)
  147| def densest_span(retest_ts: list[str], n: int) -> dict | None:
  148|     if len(retest_ts) < n:
  149|         return None
  150|     ts = pd.to_datetime(retest_ts)
  151|     best = None
  152|     for i in range(len(ts) - n + 1):
  153|         span_days = (ts[i + n - 1] - ts[i]).total_seconds() / 86400.0
  154|         if best is None or span_days < best[0]:
  155|             best = (span_days, ts[i], ts[i + n - 1])
  156|     assert best is not None
  157|     return {
  158|         "n": n,
  159|         "span_days": round(best[0], 2),
  160|         "first_retest": str(best[1]),
  161|         "last_retest": str(best[2]),
  162|         "note": (
  163|             "Calendar span between first and last of N densest retests only. "
  164|             "A runnable backtest window still needs pre-history (warmup + CRT state build-up) "
  165|             "before the first retest."
  166|         ),
  167|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.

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


============================== PACKET D-0196 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0196 (tier D) - root scripts.analysis.session_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_frontier -> run_battery -> oracle_session -> oracle_session_code_from_hour -> _pass -> pipeline_session_from_timestamps -> assert_oracle_independence
- Called from: scripts.analysis.session_certification:build_artifact

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.session_certification:main  (scripts/analysis/session_certification.py:524-569)
  524| def main() -> int:
  525|     if hasattr(sys.stdout, "reconfigure"):
  526|         sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  527|     print("=" * 72)
  528|     print("M12B — session CERTIFICATION PROBE")
  529|     print("=" * 72)
  530| 
  531|     cp = resolve_frontier()
  532|     print("FRONTIER", cp["counts"])
  533|     print("session", cp["session"]["effective_state"], "deps", cp["dag_deps"])
  534|     print("hour_of_day", cp["hour_of_day"])
  535|     # session is typically already PROMOTED_PRODUCTION (re-certified 2026-07-31 against the
  536|     # corrected FM-052 v4.0 witness) -- this probe is idempotent re-verification, not a one-shot
  537|     # pre-certification gate, so both READY_TO_CERTIFY and an already-settled state are accepted.
  538|     if cp["session"]["effective_state"] not in ("READY_TO_CERTIFY", "CERTIFIED", "PROMOTED_PRODUCTION"):
  539|         print("REFUSED: session not READY/CERTIFIED/PROMOTED", cp["session"]["effective_state"])
  540|         return 2
  541|     if cp["dag_deps"] != ["hour_of_day"]:
  542|         print("REFUSED: deps", cp["dag_deps"])
  543|         return 2
  544|     if cp["hour_of_day"] != "PROMOTED_PRODUCTION":
  545|         print("REFUSED: hour_of_day (session's direct dependency) not promoted")
  546|         return 2
  547| 
  548|     battery = run_battery()
  549|     for sec, val in battery.items():
  550|         if not isinstance(val, dict):
  551|             continue
  552|         print(f"[{sec}]")
  553|         for k, v in val.items():
  554|             if isinstance(v, str) and v in ("PASS", "FAIL"):
  555|                 print(f"  {k:40s} {v}")
  556|     print("OVERALL", battery["overall_verdict"])
  557|     if battery["overall_verdict"] != "CERTIFIED":
  558|         return 3
  559| 
  560|     art = build_artifact(cp, battery)
  561|     EVIDENCE.write_text(json.dumps(art, indent=2) + "\n", encoding="utf-8")
  562|     sha = hashlib.sha256(EVIDENCE.read_bytes()).hexdigest()
  563|     if not sha:
  564|         print("REFUSED empty sha")
  565|         return 4
  566|     print("ARTIFACT", EVIDENCE.relative_to(_ROOT))
  567|     print("SHA256", sha)
  568|     print("ALL PROBES PASS — session CERTIFIABLE")
  569|     return 0

### scripts.analysis.session_certification:resolve_frontier  (scripts/analysis/session_certification.py:118-176)
  118| def resolve_frontier() -> dict:
  119|     from collections import Counter
  120|     
  121|     events = []
  122|     for ln in LEDGER.read_text(encoding="utf-8").splitlines():
  123|         if not ln.strip():
  124|             continue
  125|         e = json.loads(ln)
  126|         if e.get("feature_name") or e.get("target_feature"):
  127|             events.append(e)
  128|     mod = load_py(_ROOT / "scripts" / "analysis" / "feature_dag_layers.py", "feature_dag_layers")
  129|     dag = mod.build_dag()
  130|     deps_of = {nd["name"]: nd["deps"] for nd in dag["nodes"]}
  131|     RAW = {"open", "high", "low", "close", "volume", "timestamp"}
  132|     explicit: dict[str, dict] = {}
  133|     for ev in events:
  134|         f = ev.get("feature_name") or ev.get("target_feature")
  135|         if not f:
  136|             continue
  137|         cur = explicit.setdefault(
  138|             f, {"feature_name": f, "deps": deps_of.get(f, []), "history": 0}
  139|         )
  140|         if "frontier_state" in ev:
  141|             cur["frontier_state"] = ev["frontier_state"]
  142|     promoted = {
  143|         f
  144|         for f, s in explicit.items()
  145|         if s.get("frontier_state") == "PROMOTED_PRODUCTION"
  146|     }
  147|     for f, s in explicit.items():
  148|         deps = deps_of.get(f, s.get("deps", []))
  149|         s["deps"] = deps
  150|         non_raw = [d for d in deps if d not in RAW]
  151|         blocking = sorted(d for d in non_raw if d not in promoted)
  152|         st = s.get("frontier_state", "UNKNOWN")
  153|         if st in ("PROMOTED_PRODUCTION", "SUPERSEDED", "STALE", "CERTIFIED"):
  154|             s["effective_state"] = st
  155|         elif blocking:
  156|             s["effective_state"] = "BLOCKED"
  157|         elif st == "UNKNOWN":
  158|             s["effective_state"] = "READY_TO_CERTIFY"
  159|         else:
  160|             s["effective_state"] = st
  161|         s["blocking_dependencies"] = blocking
  162|     counts = Counter(s["effective_state"] for s in explicit.values())
  163|     return {
  164|         "counts": dict(sorted(counts.items())),
  165|         "session": explicit["session"],
  166|         "timestamp": explicit["timestamp"]["effective_state"],
  167|         # CORRECTED 2026-07-31: session's DIRECT dependency is hour_of_day (see module docstring),
  168|         # not timestamp -- the ordering-gate check in main() must verify the actual direct dep.
  169|         "hour_of_day": explicit.get("hour_of_day", {}).get("effective_state", "UNKNOWN"),
  170|         "ready": sorted(
  171|             n for n, s in explicit.items() if s["effective_state"] == "READY_TO_CERTIFY"
  172|         ),
  173|         "ledger_bytes": len(LEDGER.read_bytes()),
  174|         "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
  175|         "dag_deps": deps_of["session"],
  176|     }

### scripts.analysis.session_certification:run_battery  (scripts/analysis/session_certification.py:227-446)
  227| def run_battery() -> dict:
  228|     from features.feature_schema import SESSION_MAP
  229| 
  230|     results: dict = {}
  231|     all_ok = True
  232| 
  233|     # ── Exhaustive 24-hour ──────────────────────────────────────────────────
  234|     # v4.0 buckets: ASIA h0-6 (7h), LONDON h7-11 (5h), OVERLAP h12-15 (4h), NEWYORK h16-20 (5h),
  235|     # CLOSED h21-23 (3h) -- ground-truth re-derived from features.session_classifier and
  236|     # cross-checked against classify_session_feature(h) for h in range(24) directly.
  237|     hours = list(range(24))
  238|     stamps_24 = [datetime(2024, 6, 1, h, 30, 0) for h in hours]
  239|     o24 = oracle_session(stamps_24)
  240|     expected = np.array(
  241|         [0] * 7 + [1] * 5 + [3] * 4 + [2] * 5 + [4] * 3, dtype=np.int8
  242|     )
  243|     exh = {
  244|         "24h_exact_vector": _pass(bool(np.array_equal(o24, expected))),
  245|         "dtype_int8": _pass(o24.dtype == np.int8),
  246|         "domain_subset": _pass(bool(set(int(x) for x in o24).issubset({0, 1, 2, 3, 4}))),
  247|         "all_codes_reachable": _pass(set(int(x) for x in o24) == {0, 1, 2, 3, 4}),
  248|         "no_gap_overlap_count": _pass(
  249|             int((o24 == 0).sum()) == 7
  250|             and int((o24 == 1).sum()) == 5
  251|             and int((o24 == 3).sum()) == 4
  252|             and int((o24 == 2).sum()) == 5
  253|             and int((o24 == 4).sum()) == 3
  254|         ),
  255|     }
  256|     transitions = {
  257|         "07": int(oracle_session_code_from_hour(7)) == 1,
  258|         "08": int(oracle_session_code_from_hour(8)) == 1,
  259|         "09": int(oracle_session_code_from_hour(9)) == 1,
  260|         "15": int(oracle_session_code_from_hour(15)) == 3,
  261|         "16": int(oracle_session_code_from_hour(16)) == 2,
  262|         "17": int(oracle_session_code_from_hour(17)) == 2,
  263|         "23": int(oracle_session_code_from_hour(23)) == 4,
  264|         "00": int(oracle_session_code_from_hour(0)) == 0,
  265|     }
  266|     exh["transitions"] = _pass(all(transitions.values()))
  267|     exh["transition_detail"] = {k: int(oracle_session_code_from_hour(int(k))) for k in ["7", "8", "9", "15", "16", "17", "23", "0"]}
  268|     # fix keys - use proper
  269|     exh["transition_detail"] = {
  270|         "07": int(oracle_session_code_from_hour(7)),
  271|         "08": int(oracle_session_code_from_hour(8)),
  272|         "09": int(oracle_session_code_from_hour(9)),
  273|         "15": int(oracle_session_code_from_hour(15)),
  274|         "16": int(oracle_session_code_from_hour(16)),
  275|         "17": int(oracle_session_code_from_hour(17)),
  276|         "23": int(oracle_session_code_from_hour(23)),
  277|         "00": int(oracle_session_code_from_hour(0)),
  278|     }
  279|     results["boundary"] = exh
  280|     all_ok &= all(v == "PASS" for k, v in exh.items() if isinstance(v, str))
  281| 
  282|     # ── Timestamp forms ─────────────────────────────────────────────────────
  283|     forms = [
  284|         datetime(2024, 1, 1, 3, 0),
  285|         pd.Timestamp("2024-01-01 10:00:00"),
  286|         "2024-01-01 20:15:00",
  287|         pd.Timestamp(datetime(2024, 1, 1, 7, 59)),
  288|         pd.Timestamp(datetime(2024, 1, 1, 8, 0)),
  289|     ]
  290|     o_f = oracle_session(forms)
  291|     p_f = pipeline_session_from_timestamps(forms)
  292|     form_parity = bool(np.array_equal(o_f, p_f)) and o_f.dtype == np.int8 and p_f.dtype == np.int8
  293| 
  294|     nat_oracle = False
  295|     try:
  296|         oracle_session([pd.NaT])
  297|     except ValueError:
  298|         nat_oracle = True
  299|     nat_pipe = False
  300|     try:
  301|         pipeline_session_from_timestamps([pd.NaT])
  302|     except Exception:
  303|         nat_pipe = True
  304| 
  305|     results["timestamp_forms"] = {
  306|         "parity": _pass(form_parity),
  307|         "nat_oracle_raises": _pass(nat_oracle),
  308|         "nat_pipeline_raises": _pass(nat_pipe),
  309|         "oracle_values": [int(x) for x in o_f],
  310|         "pipeline_values": [int(x) for x in p_f],
  311|     }
  312|     all_ok &= form_parity and nat_oracle and nat_pipe
  313| 
  314|     # ── Timezone ────────────────────────────────────────────────────────────
  315|     naive = datetime(2024, 1, 1, 15, 0)
  316|     utc_ts = pd.Timestamp("2024-01-01 15:00:00", tz="UTC")
  317|     # wall hour 15 in both → session 3 (OVERLAP: 15 is inside both LONDON [7,16) and NEWYORK [12,21))
  318|     o_naive = int(oracle_session([naive])[0])
  319|     o_utc = int(oracle_session([utc_ts])[0])
  320|     # pipeline: DatetimeIndex UTC works. Inline reference re-derives the v4.0 window model
  321|     # directly (not imported from session_classifier, to stay an independent check).
  322|     def _v4_from_hour(h: int) -> int:
  323|         in_a, in_l, in_n = 0 <= h < 9, 7 <= h < 16, 12 <= h < 21
  324|         if in_l and in_n:
  325|             return 3
  326|         if in_n:
  327|             return 2
  328|         if in_l:
  329|             return 1
  330|         if in_a:
  331|             return 0
  332|         return 4
  333| 
  334|     p_utc = int(
  335|         pd.Series(pd.DatetimeIndex([utc_ts])).dt.hour.map(_v4_from_hour)
  336|         .astype(np.int8).iloc[0]
  337|     )
  338|     # production compute_context on tz-aware column may fail; test oracle wall-hour claim
  339|     tz_results = {
  340|         "naive_15_session3_overlap": _pass(o_naive == 3),
  341|         "utc_aware_15_session3_overlap": _pass(o_utc == 3),
  342|         "no_force_utc_shift_claim": _pass(o_naive == o_utc == 3),
  343|         "observed": {
  344|             "naive_hour_wall": 15,
  345|             "utc_aware_hour_wall": 15,
  346|             "session_code": o_utc,
  347|             "policy": "NO timezone conversion; wall-clock hour of stored datetime",
  348|         },
  349|     }
  350|     # offset string: if parseable as single tz
  351|     try:
  352|         o_off = int(oracle_session([pd.Timestamp("2024-01-01 15:00:00+00:00")])[0])
  353|         tz_results["offset_plus0_15"] = _pass(o_off == 3)
  354|         all_ok &= o_off == 3
  355|     except Exception as e:
  356|         tz_results["offset_plus0_15"] = f"FAIL:{e}"
  357|         all_ok = False
  358|     results["timezone"] = tz_results
  359|     all_ok &= o_naive == 3 and o_utc == 3
  360| 
  361|     # ── Pipeline parity exhaustive + boundary ───────────────────────────────
  362|     p24 = pipeline_session_from_timestamps(stamps_24)
  363|     pipe_exh = bool(np.array_equal(o24, p24)) and p24.dtype == np.int8
  364|     boundary_stamps = [
  365|         datetime(2024, 3, 1, h, 0) for h in [7, 8, 9, 15, 16, 17, 23, 0]
  366|     ]
  367|     o_b = oracle_session(boundary_stamps)
  368|     p_b = pipeline_session_from_timestamps(boundary_stamps)
  369|     pipe_b = bool(np.array_equal(o_b, p_b))
  370| 
  371|     # representative longer series
  372|     series = [datetime(2024, 2, 1) + timedelta(hours=i) for i in range(72)]
  373|     o_s = oracle_session(series)
  374|     p_s = pipeline_session_from_timestamps(series)
  375|     pipe_s = bool(np.array_equal(o_s, p_s))
  376| 
  377|     results["pipeline_parity"] = {
  378|         "exhaustive_24h": _pass(pipe_exh),
  379|         "boundary_heavy": _pass(pipe_b),
  380|         "representative_72h": _pass(pipe_s),
  381|         "max_abs_err_72h": int(np.max(np.abs(o_s.astype(int) - p_s.astype(int)))) if len(o_s) else 0,
  382|     }
  383|     all_ok &= pipe_exh and pipe_b and pipe_s
  384| 
  385|     # ── PIT ─────────────────────────────────────────────────────────────────
  386|     full = oracle_session(series)
  387|     prefix_ok = True
  388|     for cut in (12, 24, 48):
  389|         if not np.array_equal(oracle_session(series[:cut]), full[:cut]):
  390|             prefix_ok = False
  391|     fut_base = oracle_session(series[:40])
  392|     mut = list(series)
  393|     for j in range(40, 72):
  394|         mut[j] = datetime(2099, 1, 1, 3, 0)  # Asia
  395|     fut_ok = np.array_equal(oracle_session(mut[:40]), fut_base)
  396| 
  397|     # same-bar sensitivity: change one hour across a boundary; a same-bucket second element
  398|     # must not move (proves the classification is per-bar, not smeared across the batch).
  399|     base_row = [datetime(2024, 5, 1, 6, 0), datetime(2024, 5, 1, 3, 0)]
  400|     a = oracle_session(base_row)
  401|     sens = list(base_row)
  402|     sens[0] = datetime(2024, 5, 1, 7, 0)  # 6 ASIA → 7 LONDON (crosses the ASIA/LONDON boundary)
  403|     b = oracle_session(sens)
  404|     sens_ok = int(a[0]) == 0 and int(b[0]) == 1 and int(a[1]) == int(b[1]) == 0
  405| 
  406|     det_ok = np.array_equal(oracle_session(series), oracle_session(series))
  407| 
  408|     results["pit"] = {
  409|         "prefix_invariance": _pass(prefix_ok),
  410|         "future_mutation": _pass(fut_ok),
  411|         "same_bar_sensitivity": _pass(sens_ok),
  412|         "determinism": _pass(det_ok),
  413|     }
  414|     all_ok &= prefix_ok and fut_ok and sens_ok and det_ok
  415| 
  416|     # ── Encoding isolation / parity ─────────────────────────────────────────
  417|     # PURPOSE CHANGED 2026-07-31: this block used to PROVE a known permutation bug
  418|     # (SESSION_MAP["asian"]==2.0 while the pipeline emitted Asia=0 -- the M16-WU-SESSION-ENCODING
  419|     # debt). That debt is RESOLVED as of the v4.0 migration: SESSION_MAP is now derived from the
  420|     # single-owner session_classifier.SESSION_NAME_TO_ORDINAL (feature_schema.py:155-163), so it
  421|     # necessarily agrees with the pipeline. The assertion direction is deliberately flipped from
  422|     # "prove divergence" to "prove parity" -- reverting this flip would silently resurrect the old
  423|     # (already-fixed) bug as an expected outcome.
  424|     indep = assert_oracle_independence()
  425|     asia_hour = 3
  426|     canon = int(oracle_session_code_from_hour(asia_hour))
  427|     map_asian = float(SESSION_MAP["asian"])
  428|     isolation = {
  429|         "oracle_source_forbidden_clean": _pass(indep["ok"]),
  430|         "forbidden_hits": indep["forbidden_hits"],
  431|         "asia_hour3_canonical_0": _pass(canon == 0),
  432|         "SESSION_MAP_asian_is_0": _pass(map_asian == 0.0),
  433|         "canonical_eq_SESSION_MAP_asian": _pass(canon == int(map_asian)),
  434|         "parity": {
  435|             "hour": asia_hour,
  436|             "canonical_pipeline_code": canon,
  437|             "SESSION_MAP_asian": map_asian,
  438|         },
  439|     }
  440|     results["encoding_isolation"] = isolation
  441|     all_ok &= indep["ok"] and canon == 0 and map_asian == 0.0 and canon == int(map_asian)
  442| 
  443|     results["overall_verdict"] = "CERTIFIED" if all_ok else "REJECT"
  444|     results["all_probes_pass"] = all_ok
  445|     results["oracle_source_sha256"] = oracle_source_hash()
  446|     return results

### scripts.analysis.session_certification:oracle_session  (scripts/analysis/session_certification.py:79-95)
   79| def oracle_session(timestamps) -> np.ndarray:
   80|     """
   81|     Independent certification oracle from raw timestamps only.
   82| 
   83|     Parse each timestamp → wall-clock hour → classify via explicit branches.
   84|     """
   85|     out = np.empty(len(timestamps), dtype=np.int8)
   86|     for i, t in enumerate(timestamps):
   87|         ts = pd.Timestamp(t)
   88|         if pd.isna(ts):
   89|             raise ValueError(
   90|                 "NaT/invalid timestamp: production fails at hour int8 cast; "
   91|                 "no soft invalid path for this quantity"
   92|             )
   93|         h = int(ts.to_pydatetime().hour)
   94|         out[i] = oracle_session_code_from_hour(h)
   95|     return out

### scripts.analysis.session_certification:oracle_session_code_from_hour  (scripts/analysis/session_certification.py:57-76)
   57| def oracle_session_code_from_hour(hour: int) -> np.int8:
   58|     """Explicit branch classification against the FM-052 v4.0 window model. Fails on
   59|     out-of-domain hour. Precedence: OVERLAP (London&NY) > NEWYORK > LONDON > ASIA > CLOSED."""
   60|     if not isinstance(hour, (int, np.integer)):
   61|         raise TypeError(f"hour must be int, got {type(hour)}")
   62|     h = int(hour)
   63|     if not (0 <= h <= 23):
   64|         raise ValueError(f"hour out of domain 0..23: {h}")
   65|     in_asia = _ORACLE_ASIA[0] <= h < _ORACLE_ASIA[1]
   66|     in_london = _ORACLE_LONDON[0] <= h < _ORACLE_LONDON[1]
   67|     in_ny = _ORACLE_NEWYORK[0] <= h < _ORACLE_NEWYORK[1]
   68|     if in_london and in_ny:
   69|         return np.int8(3)  # OVERLAP
   70|     if in_ny:
   71|         return np.int8(2)  # NEWYORK
   72|     if in_london:
   73|         return np.int8(1)  # LONDON
   74|     if in_asia:
   75|         return np.int8(0)  # ASIA
   76|     return np.int8(4)  # CLOSED

### scripts.analysis.session_certification:pipeline_session_from_timestamps  (scripts/analysis/session_certification.py:98-115)
   98| def pipeline_session_from_timestamps(timestamps, timeframe: str = "H1") -> np.ndarray:
   99|     """Production path via FeaturePipeline.compute_context only. The certification series are one bar per hour,
  100|     so the bar size is declared H1 (CH-timeframe-ssot-v1: the pipeline refuses a mislabelled frame)."""
  101|     from features.feature_pipeline import FeaturePipeline
  102| 
  103|     df = pd.DataFrame(
  104|         {
  105|             "timestamp": list(timestamps),
  106|             "open": 1.0,
  107|             "high": 1.1,
  108|             "low": 0.9,
  109|             "close": 1.0,
  110|             "volume": 100.0,
  111|         }
  112|     )
  113|     fp = FeaturePipeline(df, timeframe=timeframe)
  114|     fp.compute_context()
  115|     return fp.df["session"].to_numpy()

### scripts.analysis.session_certification:assert_oracle_independence  (scripts/analysis/session_certification.py:188-224)
  188| def assert_oracle_independence() -> dict:
  189|     """Fence: oracle source must not reference forbidden symbols."""
  190|     src = (
  191|         inspect.getsource(oracle_session)
  192|         + inspect.getsource(oracle_session_code_from_hour)
  193|     )
  194|     # Token fence on *executable* AST-free source body: strip docstrings/comments first
  195|     import ast
  196| 
  197|     try:
  198|         tree = ast.parse(src)
  199|         for node in ast.walk(tree):
  200|             if isinstance(node, (ast.Expr,) ) and isinstance(getattr(node, "value", None), ast.Constant):
  201|                 pass
  202|         # remove docstring constants from function defs
  203|         cleaned_lines = []
  204|         for line in src.splitlines():
  205|             s = line.strip()
  206|             if s.startswith('"""') or s.startswith("'''") or s.startswith("#"):
  207|                 continue
  208|             cleaned_lines.append(line)
  209|         body = "\n".join(cleaned_lines)
  210|     except SyntaxError:
  211|         body = src
  212|     forbidden_tokens = [
  213|         "SESSION_MAP",
  214|         "SESSION_ORDINAL",
  215|         "encode_session_ordinal",
  216|         "FeaturePipeline",
  217|         "np.where",
  218|         '["hour_of_day"]',
  219|         'df["session"]',
  220|         "_derive_session",
  221|         "session_windows",
  222|     ]
  223|     hits = [t for t in forbidden_tokens if t in body]
  224|     return {"forbidden_hits": hits, "ok": len(hits) == 0}
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.session_certification:build_artifact  scripts/analysis/session_certification.py:449  `def build_artifact(checkpoint: dict, battery: dict) -> dict:`
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
- scripts.analysis.session_certification:oracle_source_hash  scripts/analysis/session_certification.py:183  `def oracle_source_hash() -> str:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:FeaturePipeline.compute_context  src/features/feature_pipeline.py:740  `def compute_context(self) -> None:`
TRIVIAL (omitted, <= 4 lines): _pass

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


============================== PACKET D-0198 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0198 (tier D) - root scripts.analysis.session_filter_funnel_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_arms -> _windows_from_utc_hours -> replay_arm -> _event_row -> compute_rates -> write_outputs
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.session_filter_funnel_probe:main  (scripts/analysis/session_filter_funnel_probe.py:483-564)
  483| def main(argv: list[str] | None = None) -> int:
  484|     ap = argparse.ArgumentParser(
  485|         description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
  486|     )
  487|     ap.add_argument("--instrument", default=DEFAULT_INSTRUMENT,
  488|                     help="instrument symbol; picks the default corpus data/mt5/<INST>_M15.csv")
  489|     ap.add_argument("--csv", type=Path, default=None, help="corpus CSV (overrides --instrument default)")
  490|     ap.add_argument("--xlsx", type=Path, default=None, help="Excel corpus alternative")
  491|     ap.add_argument("--arms", default="A0,A1,A2,A3", help="comma-separated arm ids")
  492|     ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
  493|     args = ap.parse_args(argv or sys.argv[1:])
  494| 
  495|     instrument = args.instrument.upper()
  496|     source = (args.xlsx or args.csv or (ROOT / "data" / "mt5" / f"{instrument}_M15.csv")).resolve()
  497|     if not source.exists():
  498|         logger.error("source not found: %s", source)
  499|         return 1
  500| 
  501|     if source.suffix.lower() in (".xlsx", ".xlsm"):
  502|         candles, _ = load_from_xlsx(source)
  503|     else:
  504|         candles, _ = load_from_csv(source)
  505|     logger.info("loaded %d candles from %s", len(candles), source)
  506| 
  507|     arms = build_arms([a.strip() for a in args.arms.split(",") if a.strip()])
  508|     results, rates = [], []
  509|     for arm in arms:
  510|         logger.info("replaying arm %s (%s) ...", arm.name, arm.label)
  511|         res = replay_arm(candles, arm, instrument)
  512|         c = res["counts"]
  513|         # Real closure invariants. (An earlier version asserted
  514|         # reached_session == passed + rejected, which was VACUOUS -- reached_session is DEFINED
  515|         # as that sum, so the assert could never fail. These two can.)
  516|         assert c.get("build_trade_calls", 0) == (
  517|             c.get("trade_opened", 0) + c.get("trade_build_failed", 0)
  518|         ), f"arm {arm.name}: build_trade outcomes do not close: {c}"
  519|         assert c.get("retest_confirmed", 0) == (
  520|             c.get("reached_session", 0) + c.get("zone_rejected", 0)
  521|             + c.get("other_rejected", 0) + c.get("retest_unresolved", 0)
  522|         ), f"arm {arm.name}: RETEST funnel does not close: {c}"
  523|         results.append(res)
  524|         rates.append(compute_rates(res, len(candles)))
  525|         logger.info(
  526|             "  %s: retests=%d reached_session=%d passed=%d trades=%d",
  527|             arm.name, c.get("retest_confirmed", 0), c.get("reached_session", 0),
  528|             c.get("session_passed", 0), c.get("trade_opened", 0),
  529|         )
  530| 
  531|     stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  532|     out_dir = args.output_dir / stamp
  533|     manifest = {
  534|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  535|         "script": "scripts/analysis/session_filter_funnel_probe.py",
  536|         "read_only": True,
  537|         "source": {
  538|             "path": str(source.relative_to(ROOT)) if source.is_relative_to(ROOT) else str(source),
  539|             "sha256": _sha256(source),
  540|         },
  541|         "corpus": {
  542|             "instrument": instrument,
  543|             "bars": len(candles),
  544|             "first_timestamp": candles[0].timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  545|             "last_timestamp": candles[-1].timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  546|             "timestamp_basis": "broker-server time as exported by MT5 (F-066)",
  547|         },
  548|         "config": {"active_version": get_active_version(), "modified": False},
  549|         "arms": [a.name for a in arms],
  550|     }
  551|     write_outputs(out_dir, results, rates, manifest)
  552| 
  553|     logger.info("wrote -> %s", out_dir.relative_to(ROOT))
  554|     print()
  555|     print(f"{'arm':4} {'setup':34} {'RETEST':>7} {'reachSess':>10} {'passed':>7} {'TRADES':>7} {'days/trade':>11}")
  556|     for r in rates:
  557|         print(
  558|             f"{r['arm']:4} {r['label'][:34]:34} {r['retest_confirmed']['count']:>7} "
  559|             f"{r['reached_session']:>10} {r['session_passed']:>7} "
  560|             f"{r['trade_opened']['count']:>7} "
  561|             f"{str(r['trade_opened']['calendar_days_between'] or '-'):>11}"
  562|         )
  563|     print(f"\n-> {out_dir.relative_to(ROOT)}")
  564|     return 0

### scripts.analysis.session_filter_funnel_probe:build_arms  (scripts/analysis/session_filter_funnel_probe.py:176-193)
  176| def build_arms(names: list[str]) -> list[Arm]:
  177|     utc_windows = _windows_from_utc_hours(
  178|         get_prod_section("feature_pipeline")["session_windows_utc"]
  179|     )
  180|     catalogue = {
  181|         "A0": Arm("A0", "baseline (as configured)", None, None),
  182|         "A2": Arm("A2", "allowed_sessions + ASIA",
  183|                   ("LONDON", "NEWYORK", "OVERLAP", "ASIA"), None),
  184|         "A3": Arm("A3", "session_windows_utc windows",
  185|                   ("LONDON", "NEWYORK", "OVERLAP", "ASIA"), utc_windows),
  186|     }
  187|     if "A1" in names:
  188|         raise SystemExit("arm A1 (clock) is retired: timestamps are canonical UTC "
  189|                          "(CH-corpus-clock-contract-v1); the clock is not a switch any more")
  190|     missing = [n for n in names if n not in catalogue]
  191|     if missing:
  192|         raise SystemExit(f"unknown arm(s): {missing}; known: {sorted(catalogue)}")
  193|     return [catalogue[n] for n in names]

### scripts.analysis.session_filter_funnel_probe:_windows_from_utc_hours  (scripts/analysis/session_filter_funnel_probe.py:164-173)
  164| def _windows_from_utc_hours(spec: dict[str, list[int]]) -> dict[str, tuple[dtime, dtime]]:
  165|     """feature_pipeline.session_windows_utc ({'ASIA':[0,9],...}) -> CRTConfig window shape.
  166| 
  167|     Config dict order is preserved: the engine's window loop breaks on FIRST match, and these
  168|     windows overlap (ASIA 0-9 vs LONDON 7-16), so order decides the label on shared hours.
  169|     """
  170|     out: dict[str, tuple[dtime, dtime]] = {}
  171|     for name, (start_h, end_h) in spec.items():
  172|         out[name.upper()] = (dtime(int(start_h), 0), dtime(int(end_h), 0))
  173|     return out

### scripts.analysis.session_filter_funnel_probe:replay_arm  (scripts/analysis/session_filter_funnel_probe.py:199-347)
  199| def replay_arm(candles: list[Candle], arm: Arm, instrument: str) -> dict[str, Any]:
  200|     base = load_prod_config_from_registry(get_active_version(), instrument)
  201|     overrides: dict[str, Any] = {}
  202|     if arm.allowed_sessions is not None:
  203|         overrides["allowed_sessions"] = arm.allowed_sessions
  204|     if arm.session_windows is not None:
  205|         overrides["session_windows"] = arm.session_windows
  206|     cfg = dataclasses.replace(base, **overrides) if overrides else base
  207| 
  208|     engine = CRTEngine.from_production(cfg)
  209| 
  210|     htf = HTFBuilder(4, instrument)
  211|     initialized = False
  212| 
  213|     reasons: Counter[str] = Counter()
  214|     session_names: Counter[str] = Counter()
  215|     retest_hours: Counter[int] = Counter()
  216|     pass_hours: Counter[int] = Counter()
  217|     trade_hours: Counter[int] = Counter()
  218| 
  219|     # Per-bar reason capture, so a rejection is attributable to the bar it fired on.
  220|     # (reason, session_name) — session_name comes from the ENGINE's own metadata at
  221|     # crt_engine_v2.py:3117-3121, never recomputed here: a second implementation of the
  222|     # window-matching logic would be free to drift from the one under test.
  223|     bar_reasons: list[tuple[str, str | None]] = []
  224|     events: list[dict[str, Any]] = []
  225|     orig_record = engine.ev_log.record
  226| 
  227|     def record(event, candle, **kwargs):  # type: ignore[no-untyped-def]
  228|         if str(getattr(event, "name", event)) == "FILTER_REJECTED":
  229|             r = str(kwargs.get("reason") or "")
  230|             if r:
  231|                 meta = kwargs.get("metadata") or {}
  232|                 sess = meta.get("session_name") if isinstance(meta, dict) else None
  233|                 bar_reasons.append((r, sess))
  234|         return orig_record(event, candle, **kwargs)
  235| 
  236|     engine.ev_log.record = record  # type: ignore[method-assign]
  237| 
  238|     # ── build_trade wrap ──────────────────────────────────────────────────
  239|     # executor.build_trade is called at crt_engine_v2.py:3152, STRICTLY AFTER the session gate
  240|     # and the shadow-advisory block. So a call here is proof the setup PASSED session — even
  241|     # when the build then fails (inverted SL), which emits no FILTER_REJECTED and no
  242|     # TRADE_OPENED. Counting session passes off TRADE_OPENED alone silently loses those.
  243|     # (Wrap precedent: reports/xauusd_retest_pathb_counterfactual_probe.py:265.)
  244|     build_stats = {"calls": 0, "failed": 0, "this_bar": 0}
  245|     orig_build = engine.executor.build_trade
  246| 
  247|     def build_trade_traced(state, risk_engine=None):  # type: ignore[no-untyped-def]
  248|         build_stats["calls"] += 1
  249|         build_stats["this_bar"] += 1
  250|         trade = orig_build(state, risk_engine)
  251|         if trade is None:
  252|             build_stats["failed"] += 1
  253|         return trade
  254| 
  255|     engine.executor.build_trade = build_trade_traced  # type: ignore[method-assign]
  256| 
  257|     counts: Counter[str] = Counter()
  258|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  259|     _bar_frame = BarFeatureFrame.from_candles(candles)
  260|     for candle in candles:
  261|         completed = htf.push(candle)
  262|         if not initialized:
  263|             if completed:
  264|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, "UNKNOWN")
  265|                 initialized = True
  266|             continue
  267| 
  268|         bar_reasons.clear()
  269|         build_stats["this_bar"] = 0
  270|         state_before = engine.state.current_state.name
  271|         result = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  272|         action = result.get("action") if isinstance(result, dict) else str(result)
  273|         hour = candle.timestamp.hour
  274| 
  275|         if action == "RETEST_CONFIRMED":
  276|             counts["retest_confirmed"] += 1
  277|             retest_hours[hour] += 1
  278| 
  279|         for r, sess in bar_reasons:
  280|             reasons[r] += 1
  281|             if r.startswith("off_session:"):
  282|                 counts["session_rejected"] += 1
  283|                 session_names[r.split(":", 1)[1]] += 1
  284|             elif r in ZONE_REASONS:
  285|                 counts["zone_rejected"] += 1
  286|             else:
  287|                 counts["other_rejected"] += 1
  288| 
  289|         # A build_trade call on this bar == the setup cleared the session gate, whether or not
  290|         # the build succeeded. This is the only reliable pass signal (see the wrap comment).
  291|         if build_stats["this_bar"]:
  292|             counts["session_passed"] += 1
  293|             pass_hours[hour] += 1
  294|             if action == "TRADE_OPENED":
  295|                 counts["trade_opened"] += 1
  296|                 trade_hours[hour] += 1
  297|             else:
  298|                 counts["trade_build_failed"] += 1
  299|         elif action == "SHADOW_ADVISORY_BLOCK":
  300|             # Passed session, then died to the shadow-advisory block (before build_trade).
  301|             counts["shadow_blocked"] += 1
  302|             counts["session_passed"] += 1
  303|             pass_hours[hour] += 1
  304| 
  305|         # ── Per-event detail (additive; affects no counter above) ──────────
  306|         if action in EVENT_ACTIONS or bar_reasons or build_stats["this_bar"]:
  307|             events.append(
  308|                 _event_row(
  309|                     arm, candle, state_before, engine, action, bar_reasons,
  310|                     build_called=bool(build_stats["this_bar"]),
  311|                     build_failed=bool(build_stats["this_bar"]) and action != "TRADE_OPENED",
  312|                 )
  313|             )
  314| 
  315|     engine.ev_log.record = orig_record  # type: ignore[method-assign]
  316|     engine.executor.build_trade = orig_build  # type: ignore[method-assign]
  317| 
  318|     counts["reached_session"] = counts["session_rejected"] + counts["session_passed"]
  319|     counts["build_trade_calls"] = build_stats["calls"]
  320|     # Unresolved = RETESTs that never reached the session gate and never died at zone/score
  321|     # (e.g. still evaluating soft-confirmation at corpus end, or a confirmation timeout).
  322|     counts["retest_unresolved"] = max(
  323|         0,
  324|         counts["retest_confirmed"]
  325|         - counts["reached_session"]
  326|         - counts["zone_rejected"]
  327|         - counts["other_rejected"],
  328|     )
  329| 
  330|     return {
  331|         "arm": arm.name,
  332|         "label": arm.label,
  333|         "config": {
  334|             "allowed_sessions": list(cfg.allowed_sessions),
  335|             "session_windows": {
  336|                 k: [v[0].strftime("%H:%M"), v[1].strftime("%H:%M")]
  337|                 for k, v in cfg.session_windows.items()
  338|             },
  339|         },
  340|         "counts": dict(counts),
  341|         "reasons": dict(reasons),
  342|         "session_names": dict(session_names),
  343|         "retest_hours": dict(retest_hours),
  344|         "pass_hours": dict(pass_hours),
  345|         "trade_hours": dict(trade_hours),
  346|         "events": events,
  347|     }

### scripts.analysis.session_filter_funnel_probe:_event_row  (scripts/analysis/session_filter_funnel_probe.py:99-150)
   99| def _event_row(
  100|     arm: "Arm",
  101|     candle: Candle,
  102|     state_before: str,
  103|     engine: CRTEngine,
  104|     action: str | None,
  105|     bar_reasons: list[tuple[str, str | None]],
  106|     *,
  107|     build_called: bool = False,
  108|     build_failed: bool = False,
  109| ) -> dict[str, Any]:
  110|     """One inspectable row per notable bar. Display-only; feeds no counter."""
  111|     utc = candle.timestamp   # canonical UTC (corpus SSOT)
  112|     reason = ";".join(r for r, _ in bar_reasons) or None
  113|     sess = next((s for _, s in bar_reasons if s), None)
  114| 
  115|     if action == "TRADE_OPENED":
  116|         verdict = "TRADE_OPENED"
  117|     elif build_failed:
  118|         # Passed session, then executor.build_trade returned None (e.g. inverted SL).
  119|         verdict = "TRADE_BUILD_FAILED"
  120|     elif any(r.startswith("off_session:") for r, _ in bar_reasons):
  121|         verdict = "SESSION_REJECTED"
  122|     elif any(r in ZONE_REASONS for r, _ in bar_reasons):
  123|         verdict = "ZONE_REJECTED"
  124|     elif bar_reasons:
  125|         verdict = "OTHER_REJECTED"
  126|     else:
  127|         verdict = action or "—"
  128| 
  129|     st = engine.state
  130|     return {
  131|         "arm": arm.name,
  132|         "bar_index": candle.index,
  133|         "timestamp_broker": candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  134|         "timestamp_utc": utc.strftime("%Y-%m-%d %H:%M:%S"),
  135|         "hour_broker": candle.timestamp.hour,
  136|         "hour_utc": utc.hour,
  137|         "action": action,
  138|         "state_before": state_before,
  139|         "state_after": st.current_state.name,
  140|         "direction": st.direction.name if st.direction is not None else None,
  141|         "reason": reason,
  142|         # session_name is the ENGINE's own label (crt_engine_v2.py:3120), not a recomputation.
  143|         "session_name": sess,
  144|         "session_passed": build_called or action == "SHADOW_ADVISORY_BLOCK",
  145|         "retest_close": float(st.retest_candle.close) if st.retest_candle else None,
  146|         "disp_high": float(st.displacement_candle.high) if st.displacement_candle else None,
  147|         "disp_low": float(st.displacement_candle.low) if st.displacement_candle else None,
  148|         "atr_abs": float(st.atr_abs),
  149|         "verdict": verdict,
  150|     }

### scripts.analysis.session_filter_funnel_probe:compute_rates  (scripts/analysis/session_filter_funnel_probe.py:353-381)
  353| def compute_rates(res: dict[str, Any], n_bars: int) -> dict[str, Any]:
  354|     c = res["counts"]
  355|     trades = c.get("trade_opened", 0)
  356|     span_hours = n_bars * BAR_MINUTES / 60.0
  357|     span_trading_days = span_hours / TRADING_HOURS_PER_DAY
  358|     span_calendar_days = span_trading_days * (7.0 / TRADING_DAYS_PER_WEEK)
  359| 
  360|     def per(n: int) -> dict[str, Any]:
  361|         if n <= 0:
  362|             return {"count": 0, "bars_per": None, "calendar_days_between": None}
  363|         return {
  364|             "count": n,
  365|             "bars_per": round(n_bars / n, 1),
  366|             "calendar_days_between": round(span_calendar_days / n, 1),
  367|         }
  368| 
  369|     reached = c.get("reached_session", 0)
  370|     passed = c.get("session_passed", 0)
  371|     return {
  372|         "arm": res["arm"],
  373|         "label": res["label"],
  374|         "bars": n_bars,
  375|         "span_calendar_days": round(span_calendar_days, 1),
  376|         "retest_confirmed": per(c.get("retest_confirmed", 0)),
  377|         "reached_session": reached,
  378|         "session_passed": passed,
  379|         "session_pass_rate": round(passed / reached, 4) if reached else None,
  380|         "trade_opened": per(trades),
  381|     }

### scripts.analysis.session_filter_funnel_probe:write_outputs  (scripts/analysis/session_filter_funnel_probe.py:401-477)
  401| def write_outputs(out_dir: Path, results: list[dict], rates: list[dict], manifest: dict) -> None:
  402|     out_dir.mkdir(parents=True, exist_ok=True)
  403| 
  404|     funnel_rows = []
  405|     for res in results:
  406|         n_ret = res["counts"].get("retest_confirmed", 0)
  407|         for key, label in FUNNEL_STAGES:
  408|             n = res["counts"].get(key, 0)
  409|             funnel_rows.append(
  410|                 {
  411|                     "arm": res["arm"], "arm_label": res["label"],
  412|                     "stage": label, "stage_key": key, "count": n,
  413|                     "pct_of_retests": round(100.0 * n / n_ret, 1) if n_ret else None,
  414|                 }
  415|             )
  416|     pd.DataFrame(funnel_rows).to_csv(out_dir / "funnel.csv", index=False)
  417| 
  418|     rej_rows = []
  419|     for res in results:
  420|         for reason, n in sorted(res["reasons"].items(), key=lambda kv: -kv[1]):
  421|             rej_rows.append(
  422|                 {
  423|                     "arm": res["arm"], "reason": reason, "count": n,
  424|                     "is_session": reason.startswith("off_session:"),
  425|                 }
  426|             )
  427|     pd.DataFrame(rej_rows).to_csv(out_dir / "rejections.csv", index=False)
  428| 
  429|     event_rows = [row for res in results for row in res.get("events", [])]
  430|     if event_rows:
  431|         pd.DataFrame(event_rows).to_csv(out_dir / "events.csv", index=False)
  432| 
  433|     hour_rows = []
  434|     for res in results:
  435|         for h in range(24):
  436|             hour_rows.append(
  437|                 {
  438|                     "arm": res["arm"], "broker_hour": h,
  439|                     "retests": res["retest_hours"].get(h, 0),
  440|                     "session_passes": res["pass_hours"].get(h, 0),
  441|                     "trades": res["trade_hours"].get(h, 0),
  442|                 }
  443|             )
  444|     pd.DataFrame(hour_rows).to_csv(out_dir / "hour_profile.csv", index=False)
  445| 
  446|     with open(out_dir / "rates.json", "w", encoding="utf-8") as fh:
  447|         json.dump({"manifest": manifest, "rates": rates, "arms": results}, fh, indent=2, default=str)
  448| 
  449|     lines = [
  450|         f"# Session-filter funnel — {manifest['corpus']['instrument']}",
  451|         "",
  452|         f"Corpus: `{manifest['source']['path']}` — {manifest['corpus']['bars']:,} bars, "
  453|         f"{manifest['corpus']['first_timestamp']} → {manifest['corpus']['last_timestamp']} "
  454|         f"(broker-server time).",
  455|         f"Active config: `{manifest['config']['active_version']}`.",
  456|         "",
  457|         "| Arm | Setup | RETESTs | reached session | passed | TRADE_OPENED | days between trades |",
  458|         "|---|---|---|---|---|---|---|",
  459|     ]
  460|     for r, res in zip(rates, results):
  461|         lines.append(
  462|             f"| {r['arm']} | {r['label']} | {r['retest_confirmed']['count']} | "
  463|             f"{r['reached_session']} | {r['session_passed']} | {r['trade_opened']['count']} | "
  464|             f"{r['trade_opened']['calendar_days_between'] or '—'} |"
  465|         )
  466|     lines += [
  467|         "",
  468|         "## Scope",
  469|         "",
  470|         "- Counts trade OPPORTUNITIES, not profitability. More trades is not better trades "
  471|         "(F-015). An arm that unlocks trades earns a follow-up backtest, not a config change.",
  472|         "- Does not settle whether `session_windows` is UTC- or broker-authored. F-066 records "
  473|         "the filter was empirically tuned on broker time and left alone deliberately. A1/A3 "
  474|         "measure what the correction would do; choosing it is an economic decision.",
  475|         "- No config was modified. Every arm is a process-local `dataclasses.replace`.",
  476|     ]
  477|     (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- features.bar_feature_frame:BarFeatureFrame.from_candles  src/features/bar_feature_frame.py:80  `def from_candles(cls, candles) -> "BarFeatureFrame":`  - Build the frame from the SAME candle sequence a caller feeds the engine (scripts that
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_production[2], ?.push[6], _sha256, load_from_csv, load_from_xlsx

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


============================== PACKET D-0199 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0199 (tier D) - root scripts.analysis.session_override_scoping_proof:main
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
### scripts.analysis.session_override_scoping_proof:main  (scripts/analysis/session_override_scoping_proof.py:48-88)
   48| def main() -> int:
   49|     OUT_DIR.mkdir(parents=True, exist_ok=True)
   50| 
   51|     # 1. Derive the candidate from the active prod config (no mutation of prod).
   52|     meta = get_prod_metadata()
   53|     candidate = copy.deepcopy(meta)
   54|     er = candidate.setdefault("engine_runner", {})
   55|     er["allowed_sessions_overrides"] = {"BNBUSDT": BNB_V3_SESSIONS}
   56|     candidate_path = OUT_DIR / f"{CANDIDATE_NAME}.json"
   57|     candidate_path.write_text(json.dumps(candidate, indent=2), encoding="utf-8")
   58|     print(f"[proof] active prod   : {PROD_VERSION}")
   59|     print(f"[proof] candidate     : {candidate_path}")
   60|     print(f"[proof] BNBUSDT override -> {BNB_V3_SESSIONS}\n")
   61| 
   62|     instruments = ["BNBUSDT", "ETHUSDT", "BTCUSDT", "SOLUSDT"]
   63|     failures = []
   64|     print(f"{'instrument':<10}{'baseline allowed_sessions':<42}{'candidate allowed_sessions':<42}{'verdict'}")
   65|     print("-" * 110)
   66|     for inst in instruments:
   67|         base = load_prod_config_from_registry(PROD_VERSION, inst).allowed_sessions
   68|         cand = load_prod_config_from_registry(
   69|             CANDIDATE_NAME, inst, registry_dir=str(OUT_DIR), verify_hash=False
   70|         ).allowed_sessions
   71| 
   72|         if inst == "BNBUSDT":
   73|             ok = (cand == EXPECT_BNB) and (cand != base)
   74|             verdict = "SCOPED (expanded)" if ok else "FAIL"
   75|         else:
   76|             ok = (cand == base)
   77|             verdict = "UNCHANGED" if ok else "FAIL (regression!)"
   78|         if not ok:
   79|             failures.append(inst)
   80|         print(f"{inst:<10}{str(base):<42}{str(cand):<42}{verdict}")
   81| 
   82|     print()
   83|     if failures:
   84|         print(f"[proof] *** FAIL for {failures} — scoping/non-regression broken. ***")
   85|         return 1
   86|     print("[proof] PASS — BNBUSDT scoped to V3; ETH/BTC/SOL resolution byte-identical "
   87|           "to active prod (deterministic non-regression).")
   88|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.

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


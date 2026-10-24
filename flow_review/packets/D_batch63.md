EPIC-86 TIER D batch 63 (wave D2): 8 flows, ~1313 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0015 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0015 (tier D) - root scripts.analysis.blind_label_sample:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_frame -> _build_items -> _strata_masks -> _greedy_spaced_sample -> _make_item_id -> _native -> _ref_onscreen_flags
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.blind_label_sample:main  (scripts/analysis/blind_label_sample.py:382-423)
  382| def main() -> int:
  383|     ap = argparse.ArgumentParser(description=__doc__,
  384|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  385|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
  386|     ap.add_argument("--seed", type=int, required=True)
  387|     ap.add_argument("--output-dir", default="results/blind_label")
  388|     args = ap.parse_args()
  389| 
  390|     csv_path = Path(args.csv) if Path(args.csv).is_absolute() else ROOT / args.csv
  391|     out_dir = Path(args.output_dir) if Path(args.output_dir).is_absolute() else ROOT / args.output_dir
  392|     out_dir.mkdir(parents=True, exist_ok=True)
  393| 
  394|     df, csv_sha, prod_version = _load_frame(csv_path)
  395|     warmup = required_warmup_rows()
  396| 
  397|     rng = np.random.default_rng(args.seed)
  398|     items = _build_items(df, rng)
  399| 
  400|     manifest = {
  401|         "generator": "scripts/analysis/blind_label_sample.py",
  402|         "preregistration": "docs/research/preregistration-blind-label-descriptive-fidelity.md",
  403|         "seed": args.seed,
  404|         "source_csv": str(csv_path), "source_csv_sha256": csv_sha,
  405|         "prod_config_version": prod_version,
  406|         "required_warmup_rows": int(warmup),
  407|         "context_bars": CONTEXT_BARS,
  408|         "min_spacing_bars": MIN_SPACING_BARS,
  409|         "n_items": len(items),
  410|         "arm_counts": {a: sum(1 for it in items if it["arm"] == a) for a in ("A", "B", "C")},
  411|         "items": [{k: v for k, v in it.items() if k != "ohlcv"} | {"ohlcv_included": True}
  412|                   for it in items],
  413|     }
  414|     manifest_path = out_dir / "sample_manifest.json"
  415|     manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
  416| 
  417|     html_out = _render_html(items, args.seed)
  418|     html_path = out_dir / "session_01.html"
  419|     html_path.write_text(html_out, encoding="utf-8")
  420| 
  421|     print(f"Wrote {len(items)} items ({manifest['arm_counts']}) to {html_path}")
  422|     print(f"Answer key (do not open before labeling): {manifest_path}")
  423|     return 0

### scripts.analysis.blind_label_sample:_load_frame  (scripts/analysis/blind_label_sample.py:52-67)
   52| def _load_frame(csv_path: Path) -> tuple[pd.DataFrame, str, str]:
   53|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   54|     raw = _corpus_load(csv_path, sequence_check=False).frame()
   55|     csv_sha = _sha256(csv_path)
   56| 
   57|     from config_layer.production_config import get_active_version, get_prod_section
   58|     prod_version = get_active_version()
   59|     fp_cfg = get_prod_section("feature_pipeline")
   60| 
   61|     pipe = FeaturePipeline(raw.copy(), cfg=fp_cfg)
   62|     df, _vectors = pipe.run()
   63|     df = df.copy().reset_index(drop=True)
   64|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   65|     df["ref_high"] = df["last_swing_high_price"].shift(1)
   66|     df["ref_low"] = df["last_swing_low_price"].shift(1)
   67|     return df, csv_sha, prod_version

### scripts.analysis.blind_label_sample:_build_items  (scripts/analysis/blind_label_sample.py:135-202)
  135| def _build_items(df: pd.DataFrame, rng: np.random.Generator) -> list[dict]:
  136|     n = len(df)
  137|     eligible = np.arange(CONTEXT_BARS - 1, n)  # need a full window ending at each index
  138| 
  139|     strata = _strata_masks(df)
  140| 
  141|     taken: list[int] = []
  142|     items: list[dict] = []
  143| 
  144|     # --- Arm A: uniform random ---------------------------------------------------------
  145|     arm_a_idx = _greedy_spaced_sample(rng, eligible, N_ARM_A, taken, MIN_SPACING_BARS)
  146|     taken.extend(arm_a_idx)
  147|     arm_a_item_ids: list[str] = []
  148|     for idx in arm_a_idx:
  149|         item_id = _make_item_id(rng)
  150|         arm_a_item_ids.append(item_id)
  151|         items.append({"item_id": item_id, "arm": "A", "repeat_of": None, "strata": [],
  152|                       "target_row_index": idx})
  153| 
  154|     # --- Arm B: stratified, ~10 per stratum, excluding indices already taken -----------
  155|     for stratum_name, mask in strata.items():
  156|         pool = eligible[mask[eligible]]
  157|         pool = np.array([i for i in pool if i not in taken])
  158|         picked = _greedy_spaced_sample(rng, pool, N_ARM_B_PER_STRATUM, taken, MIN_SPACING_BARS)
  159|         taken.extend(picked)
  160|         for idx in picked:
  161|             item_id = _make_item_id(rng)
  162|             items.append({"item_id": item_id, "arm": "B", "repeat_of": None,
  163|                           "strata": [stratum_name], "target_row_index": idx})
  164| 
  165|     # --- Arm C: repeats of Arm-A items (same underlying bar, new item_id) --------------
  166|     n_c = min(N_ARM_C, len(arm_a_item_ids))
  167|     repeat_of_ids = rng.choice(arm_a_item_ids, size=n_c, replace=False)
  168|     by_id = {it["item_id"]: it for it in items}
  169|     for orig_id in repeat_of_ids:
  170|         orig = by_id[orig_id]
  171|         item_id = _make_item_id(rng)
  172|         items.append({"item_id": item_id, "arm": "C", "repeat_of": orig_id, "strata": [],
  173|                       "target_row_index": orig["target_row_index"]})
  174| 
  175|     # --- attach OHLCV window + answers + diagnostics ------------------------------------
  176|     for it in items:
  177|         idx = it["target_row_index"]
  178|         window = df.iloc[idx - CONTEXT_BARS + 1: idx + 1]
  179|         row = df.iloc[idx]
  180|         it["target_timestamp"] = row["timestamp"].isoformat()
  181|         it["context_start_index"] = int(idx - CONTEXT_BARS + 1)
  182|         it["context_end_index"] = int(idx)
  183|         it["ohlcv"] = [
  184|             {"o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]),
  185|              "c": float(r["close"]), "v": float(r["volume"])}
  186|             for _, r in window.iterrows()
  187|         ]
  188|         it["answers"] = {
  189|             "trend_bias": _native(row["trend_bias"]),
  190|             "volatility_regime": _native(row["volatility_regime"]),
  191|             "liquidity_sweep": _native(row["liquidity_sweep"]),
  192|             "break_of_structure": _native(row["break_of_structure"]),
  193|         }
  194|         it.update(_ref_onscreen_flags(row, window))
  195| 
  196|     # --- shuffle display order -----------------------------------------------------------
  197|     perm = rng.permutation(len(items))
  198|     for display_pos, i in enumerate(perm, start=1):
  199|         items[i]["display_position"] = int(display_pos)
  200|     items.sort(key=lambda x: x["display_position"])
  201| 
  202|     return items

### scripts.analysis.blind_label_sample:_strata_masks  (scripts/analysis/blind_label_sample.py:70-94)
   70| def _strata_masks(df: pd.DataFrame) -> dict[str, np.ndarray]:
   71|     candle_range = df["candle_range"]
   72|     median_range = float(candle_range.median())
   73|     top_decile = float(candle_range.quantile(0.9))
   74| 
   75|     nonzero_sweep = (df["liquidity_sweep"] != 0).to_numpy()
   76| 
   77|     bos = df["break_of_structure"]
   78|     fresh_bos = ((bos != 0) & (bos != bos.shift(1))).to_numpy()
   79| 
   80|     # expansion-onset: this bar's range is top-decile AND each of the 3 prior bars was
   81|     # below the population median range (a quiet run immediately preceding a big bar).
   82|     below_median_prior = (candle_range < median_range)
   83|     prior3_all_quiet = (
   84|         below_median_prior.shift(1).fillna(False)
   85|         & below_median_prior.shift(2).fillna(False)
   86|         & below_median_prior.shift(3).fillna(False)
   87|     )
   88|     expansion_onset = ((candle_range > top_decile) & prior3_all_quiet).to_numpy()
   89| 
   90|     return {
   91|         "nonzero_sweep": nonzero_sweep,
   92|         "fresh_bos": fresh_bos,
   93|         "expansion_onset": expansion_onset,
   94|     }

### scripts.analysis.blind_label_sample:_greedy_spaced_sample  (scripts/analysis/blind_label_sample.py:97-111)
   97| def _greedy_spaced_sample(rng: np.random.Generator, pool: np.ndarray,
   98|                            n: int, taken: list[int], min_spacing: int) -> list[int]:
   99|     """Randomly order `pool`, accept indices at least `min_spacing` from every prior accept
  100|     (both already-`taken` and accepted-this-call), stop at `n` or pool exhaustion."""
  101|     order = rng.permutation(pool)
  102|     accepted: list[int] = []
  103|     all_taken = list(taken)
  104|     for idx in order:
  105|         idx = int(idx)
  106|         if all(abs(idx - t) >= min_spacing for t in all_taken):
  107|             accepted.append(idx)
  108|             all_taken.append(idx)
  109|             if len(accepted) >= n:
  110|                 break
  111|     return accepted

### scripts.analysis.blind_label_sample:_native  (scripts/analysis/blind_label_sample.py:205-210)
  205| def _native(v):
  206|     if isinstance(v, (np.floating,)):
  207|         return float(v)
  208|     if isinstance(v, (np.integer,)):
  209|         return int(v)
  210|     return v

### scripts.analysis.blind_label_sample:_ref_onscreen_flags  (scripts/analysis/blind_label_sample.py:118-132)
  118| def _ref_onscreen_flags(row: pd.Series, window: pd.DataFrame) -> dict:
  119|     win_low = float(window["low"].min())
  120|     win_high = float(window["high"].max())
  121|     rh, rl = row.get("ref_high"), row.get("ref_low")
  122|     rh_on = bool(pd.notna(rh) and win_low <= float(rh) <= win_high)
  123|     rl_on = bool(pd.notna(rl) and win_low <= float(rl) <= win_high)
  124|     bos = row["break_of_structure"]
  125|     if bos == 1:
  126|         primary_onscreen = rh_on
  127|     elif bos == -1:
  128|         primary_onscreen = rl_on
  129|     else:
  130|         primary_onscreen = None  # NoBreak -- no single relevant reference
  131|     return {"ref_high_onscreen": rh_on, "ref_low_onscreen": rl_on,
  132|             "primary_ref_onscreen": primary_onscreen}
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:required_warmup_rows  src/features/feature_pipeline.py:284  `def required_warmup_rows(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the canonical feature warmup (rows `finalize()` drops).
- scripts.analysis.blind_label_sample:_render_html  scripts/analysis/blind_label_sample.py:289  `def _render_html(items: list[dict], seed: int) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _make_item_id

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


============================== PACKET D-0016 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0016 (tier D) - root scripts.analysis.blind_label_score:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_labels -> score -> _kappa -> _class_counts -> _to_markdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.blind_label_score:main  (scripts/analysis/blind_label_score.py:208-230)
  208| def main() -> int:
  209|     ap = argparse.ArgumentParser(description=__doc__,
  210|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  211|     ap.add_argument("--labels", required=True)
  212|     ap.add_argument("--manifest", required=True)
  213|     ap.add_argument("--output-dir", default=None,
  214|                     help="Defaults to the manifest's own directory.")
  215|     args = ap.parse_args()
  216| 
  217|     labels_path = Path(args.labels)
  218|     manifest_path = Path(args.manifest)
  219|     manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
  220|     labels = _load_labels(labels_path)
  221| 
  222|     report = score(manifest, labels)
  223| 
  224|     out_dir = Path(args.output_dir) if args.output_dir else manifest_path.parent
  225|     out_dir.mkdir(parents=True, exist_ok=True)
  226|     (out_dir / "score_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
  227|     (out_dir / "score_report.md").write_text(_to_markdown(report), encoding="utf-8")
  228| 
  229|     print(_to_markdown(report))
  230|     return 0

### scripts.analysis.blind_label_score:_load_labels  (scripts/analysis/blind_label_score.py:58-63)
   58| def _load_labels(path: Path) -> dict[str, dict]:
   59|     out = {}
   60|     with open(path, newline="", encoding="utf-8") as f:
   61|         for row in csv.DictReader(f):
   62|             out[row["item_id"]] = row
   63|     return out

### scripts.analysis.blind_label_score:score  (scripts/analysis/blind_label_score.py:93-171)
   93| def score(manifest: dict, labels: dict[str, dict]) -> dict:
   94|     items_by_id = {it["item_id"]: it for it in manifest["items"]}
   95|     report: dict = {
   96|         "n_labeled": len(labels),
   97|         "n_manifest_items": len(items_by_id),
   98|         "per_question": {},
   99|         "arm_c_intra_rater": {},
  100|         "q4_reference_split": {},
  101|     }
  102| 
  103|     for qkey, feature, vmap, weight_mode in QUESTIONS:
  104|         arm_a_true, arm_a_pred = [], []
  105|         by_stratum: dict[str, tuple[list, list]] = {}
  106| 
  107|         for item_id, item in items_by_id.items():
  108|             lbl = labels.get(item_id)
  109|             if lbl is None or not lbl.get(qkey):
  110|                 continue
  111|             raw_label = lbl[qkey]
  112|             if raw_label not in vmap:
  113|                 continue
  114|             pred = vmap[raw_label]
  115|             true = item["answers"][feature]
  116|             # normalize true (may be float e.g. 1.0/-1.0/0.0 from trend_bias)
  117|             true = float(true) if isinstance(true, (int, float)) else true
  118|             arm = item["arm"]
  119|             if arm == "A":
  120|                 arm_a_true.append(true)
  121|                 arm_a_pred.append(pred)
  122|             elif arm == "B":
  123|                 for stratum in item.get("strata", []):
  124|                     by_stratum.setdefault(stratum, ([], []))
  125|                     by_stratum[stratum][0].append(true)
  126|                     by_stratum[stratum][1].append(pred)
  127| 
  128|         report["per_question"][qkey] = {
  129|             "arm_a_population_estimate": _kappa(arm_a_true, arm_a_pred, weight_mode),
  130|             "arm_b_by_stratum": {
  131|                 s: _kappa(t, p, weight_mode) for s, (t, p) in by_stratum.items()
  132|             },
  133|         }
  134| 
  135|     # --- Arm C intra-rater reliability: pair each repeat with its original --------------
  136|     for qkey, feature, vmap, weight_mode in QUESTIONS:
  137|         first, second = [], []
  138|         for item_id, item in items_by_id.items():
  139|             if item["arm"] != "C":
  140|                 continue
  141|             orig_id = item["repeat_of"]
  142|             lbl_repeat = labels.get(item_id)
  143|             lbl_orig = labels.get(orig_id)
  144|             if not lbl_repeat or not lbl_orig:
  145|                 continue
  146|             r1, r2 = lbl_orig.get(qkey), lbl_repeat.get(qkey)
  147|             if r1 not in vmap or r2 not in vmap:
  148|                 continue
  149|             first.append(vmap[r1])
  150|             second.append(vmap[r2])
  151|         report["arm_c_intra_rater"][qkey] = _kappa(first, second, weight_mode)
  152| 
  153|     # --- Q4 on/off-screen reference split (Arm A + Arm B pooled, conditional only) ------
  154|     for onscreen_flag in (True, False):
  155|         true_list, pred_list = [], []
  156|         for item_id, item in items_by_id.items():
  157|             if item["arm"] not in ("A", "B"):
  158|                 continue
  159|             if item.get("primary_ref_onscreen") is None:
  160|                 continue  # NoBreak bars have no single relevant reference
  161|             if bool(item["primary_ref_onscreen"]) != onscreen_flag:
  162|                 continue
  163|             lbl = labels.get(item_id)
  164|             if not lbl or not lbl.get("q4_bos") or lbl["q4_bos"] not in Q4_MAP:
  165|                 continue
  166|             true_list.append(float(item["answers"]["break_of_structure"]))
  167|             pred_list.append(Q4_MAP[lbl["q4_bos"]])
  168|         key = "reference_onscreen" if onscreen_flag else "reference_offscreen"
  169|         report["q4_reference_split"][key] = _kappa(true_list, pred_list, "nominal")
  170| 
  171|     return report

### scripts.analysis.blind_label_score:_kappa  (scripts/analysis/blind_label_score.py:73-90)
   73| def _kappa(y_true: list, y_pred: list, weights: str | None) -> dict:
   74|     n = len(y_true)
   75|     if n < MIN_CELL_N:
   76|         return {"n": n, "status": "INSUFFICIENT", "kappa": None}
   77|     # Registered rule (preregistration-blind-label-descriptive-fidelity.md): a cell needs
   78|     # >= MIN_CELL_N instances of its RAREST true-label class, not just >= MIN_CELL_N total.
   79|     # A cell can clear the total-n floor above while one class has almost no support, which
   80|     # makes cohen_kappa_score's agreement-by-chance correction unreliable. Distinct status so
   81|     # the two INSUFFICIENT reasons (too few items vs. too imbalanced) don't collapse into one.
   82|     counts = _class_counts(y_true)
   83|     minority_n = min(counts.values()) if counts else 0
   84|     if minority_n < MIN_CELL_N:
   85|         return {"n": n, "status": "INSUFFICIENT_MINORITY", "kappa": None,
   86|                 "minority_class_n": minority_n}
   87|     kw = None if weights == "nominal" else weights
   88|     k = cohen_kappa_score(y_true, y_pred, weights=kw)
   89|     agreement = sum(1 for a, b in zip(y_true, y_pred) if a == b) / n
   90|     return {"n": n, "status": "SCORED", "kappa": float(k), "raw_agreement_pct": 100.0 * agreement}

### scripts.analysis.blind_label_score:_to_markdown  (scripts/analysis/blind_label_score.py:174-205)
  174| def _to_markdown(report: dict) -> str:
  175|     lines = ["# Blind Label Score Report", "",
  176|              f"Labeled items: {report['n_labeled']} / {report['n_manifest_items']}", ""]
  177|     lines.append("## Per-question (Arm A = population estimate; Arm B = conditional only)")
  178|     lines.append("| Question | Arm A n | Arm A kappa | Arm A raw agreement |")
  179|     lines.append("|---|---|---|---|")
  180|     for qkey, pq in report["per_question"].items():
  181|         a = pq["arm_a_population_estimate"]
  182|         kappa_s = f"{a['kappa']:.3f}" if a["kappa"] is not None else "—"
  183|         agree_s = f"{a['raw_agreement_pct']:.1f}%" if a.get("raw_agreement_pct") is not None else "—"
  184|         lines.append(f"| {qkey} | {a['n']} | {kappa_s} ({a['status']}) | {agree_s} |")
  185|     lines.append("")
  186|     lines.append("### Arm B conditional (within-stratum only, never a population estimate)")
  187|     for qkey, pq in report["per_question"].items():
  188|         for stratum, s in pq["arm_b_by_stratum"].items():
  189|             kappa_s = f"{s['kappa']:.3f}" if s["kappa"] is not None else "—"
  190|             lines.append(f"- {qkey} / {stratum}: n={s['n']}, kappa={kappa_s} ({s['status']})")
  191|     lines.append("")
  192|     lines.append("## Intra-rater reliability ceiling (Arm C)")
  193|     for qkey, s in report["arm_c_intra_rater"].items():
  194|         kappa_s = f"{s['kappa']:.3f}" if s["kappa"] is not None else "—"
  195|         lines.append(f"- {qkey}: n={s['n']}, kappa={kappa_s} ({s['status']})")
  196|     lines.append("")
  197|     lines.append("## Q4 break_of_structure -- reference-level on/off screen split")
  198|     for key, s in report["q4_reference_split"].items():
  199|         kappa_s = f"{s['kappa']:.3f}" if s["kappa"] is not None else "—"
  200|         lines.append(f"- {key}: n={s['n']}, kappa={kappa_s} ({s['status']})")
  201|     lines.append("")
  202|     lines.append("_Interpretation is governed by the pre-registered rule in "
  203|                   "docs/research/preregistration-blind-label-descriptive-fidelity.md -- "
  204|                   "this report states numbers only._")
  205|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): _class_counts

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


============================== PACKET D-0020#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0020#1/2 (tier D) - root scripts.analysis.build_crt_input_authority_matrix:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_json
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.build_crt_input_authority_matrix:main  (scripts/analysis/build_crt_input_authority_matrix.py:28-429)  [WINDOW 28-377 of a 402-line function: names defined above line 28 are out of view - list them under Need to see, do not guess]
   28| def main() -> int:
   29|     # Evidence sources
   30|     base_freeze = load_json(
   31|         OUT / "xauusd_crt_baseline_trace/XAUUSD_CRT_BASELINE_TRACE_V1_FREEZE.json"
   32|     )
   33|     trans_man = load_json(
   34|         OUT / "xauusd_crt_transition_trace/xauusd_crt_transition_trace_v1.manifest.json"
   35|     )
   36|     coverage = load_json(
   37|         OUT / "xauusd_crt_transition_trace/crt_executable_transition_coverage_corpus_v1.json"
   38|     )
   39|     trans_sum = load_json(
   40|         OUT / "xauusd_crt_transition_trace/xauusd_crt_transition_trace_v1.summary.json"
   41|     )
   42| 
   43|     # Aggregate observed inputs from transition window + baseline (baseline summary if any)
   44|     observed_inputs: dict[str, dict] = {}
   45|     for u in trans_sum.get("input_usage") or []:
   46|         observed_inputs[u["input"]] = u
   47| 
   48|     # Code-declared CRT-local inputs (from path verification + source knowledge)
   49|     # These are the authority candidates independent of whether this window hit them.
   50|     code_inputs = [
   51|         {
   52|             "name": "open",
   53|             "runtime_source_class": "RAW_OHLC",
   54|             "source_location": "Candle.open / process_candle",
   55|             "formula_id": None,
   56|             "canonical_equivalent": "open",
   57|             "in_canonical_38": True,
   58|             "stateful": False,
   59|             "config_dependency": None,
   60|             "authority_owner_today": "RAW_OHLC_STREAM",
   61|             "duplication_status": "NAME_SHARED_WITH_CANONICAL_BUT_NOT_VIA_FEATUREPIPELINE",
   62|             "migration_recommendation": "KEEP_RAW_OR_BIND_MSIP_RAW_LAYER — not FeaturePipeline-mediated today",
   63|             "observed_in_transition_window": "open" in observed_inputs,
   64|             "observed_in_baseline_v1": True,
   65|         },
   66|         {
   67|             "name": "high",
   68|             "runtime_source_class": "RAW_OHLC",
   69|             "source_location": "Candle.high; detect_sweep",
   70|             "formula_id": None,
   71|             "canonical_equivalent": "high",
   72|             "in_canonical_38": True,
   73|             "stateful": False,
   74|             "config_dependency": None,
   75|             "authority_owner_today": "RAW_OHLC_STREAM",
   76|             "duplication_status": "NAME_SHARED_WITH_CANONICAL_BUT_NOT_VIA_FEATUREPIPELINE",
   77|             "migration_recommendation": "KEEP_RAW; MSIP may re-export as market fact",
   78|             "observed_in_transition_window": "high" in observed_inputs,
   79|             "observed_in_baseline_v1": True,
   80|         },
   81|         {
   82|             "name": "low",
   83|             "runtime_source_class": "RAW_OHLC",
   84|             "source_location": "Candle.low; detect_sweep",
   85|             "formula_id": None,
   86|             "canonical_equivalent": "low",
   87|             "in_canonical_38": True,
   88|             "stateful": False,
   89|             "config_dependency": None,
   90|             "authority_owner_today": "RAW_OHLC_STREAM",
   91|             "duplication_status": "NAME_SHARED_WITH_CANONICAL_BUT_NOT_VIA_FEATUREPIPELINE",
   92|             "migration_recommendation": "KEEP_RAW; MSIP may re-export as market fact",
   93|             "observed_in_transition_window": "low" in observed_inputs,
   94|             "observed_in_baseline_v1": True,
   95|         },
   96|         {
   97|             "name": "close",
   98|             "runtime_source_class": "RAW_OHLC",
   99|             "source_location": "Candle.close; body_ratio/move/EMA update",
  100|             "formula_id": None,
  101|             "canonical_equivalent": "close",
  102|             "in_canonical_38": True,
  103|             "stateful": False,
  104|             "config_dependency": None,
  105|             "authority_owner_today": "RAW_OHLC_STREAM",
  106|             "duplication_status": "NAME_SHARED_WITH_CANONICAL_BUT_NOT_VIA_FEATUREPIPELINE",
  107|             "migration_recommendation": "KEEP_RAW; MSIP may re-export as market fact",
  108|             "observed_in_transition_window": "close" in observed_inputs,
  109|             "observed_in_baseline_v1": True,
  110|         },
  111|         {
  112|             "name": "body_ratio",
  113|             "runtime_source_class": "CRT_LOCAL_DERIVED",
  114|             "source_location": "Candle.body_ratio property → FM-010 path / candle_math",
  115|             "formula_id": "FM-010",
  116|             "canonical_equivalent": "body_ratio",
  117|             "in_canonical_38": True,
  118|             "stateful": False,
  119|             "config_dependency": "body_ratio_min (threshold only)",
  120|             "authority_owner_today": "CRT_CANDLE_PROPERTY + FORMULA_REGISTRY",
  121|             "duplication_status": "PARALLEL_TO_PIPELINE_SAME_FM — CRT does not read pipeline column",
  122|             "migration_recommendation": "CANDIDATE_FOR_MSIP_CERTIFIED_FEATURE_BINDING (shadow first); prove byte-parity with pipeline body_ratio before cutover",
  123|             "observed_in_transition_window": "body_ratio" in observed_inputs,
  124|             "observed_in_baseline_v1": False,
  125|         },
  126|         {
  127|             "name": "wick_size",
  128|             "runtime_source_class": "CRT_LOCAL_DERIVED",
  129|             "source_location": "Candle.wick_size (candle_range / FM-002)",
  130|             "formula_id": "FM-002",
  131|             "canonical_equivalent": "wick_size",
  132|             "in_canonical_38": True,
  133|             "stateful": False,
  134|             "config_dependency": "atr_multiplier_min",
  135|             "authority_owner_today": "CRT_CANDLE_PROPERTY",
  136|             "duplication_status": "PARALLEL_TO_PIPELINE_SAME_FM",
  137|             "migration_recommendation": "CANDIDATE_FOR_MSIP_CERTIFIED_FEATURE_BINDING (shadow parity first)",
  138|             "observed_in_transition_window": "wick_size" in observed_inputs,
  139|             "observed_in_baseline_v1": False,
  140|         },
  141|         {
  142|             "name": "atr",
  143|             "runtime_source_class": "CRT_LOCAL_DERIVED",
  144|             "source_location": "RangeDetector.compute_atr(candle_buffer, atr_period)",
  145|             "formula_id": "FM-041",
  146|             "canonical_equivalent": "atr",
  147|             "in_canonical_38": True,
  148|             "stateful": True,
  149|             "config_dependency": "atr_period, atr_buffer_multiplier",
  150|             "authority_owner_today": "CRT_LOCAL_ROLLING",
  151|             "duplication_status": "PARALLEL_TO_PIPELINE_ATR — may not be byte-identical (relative vs absolute; windowing)",
  152|             "migration_recommendation": "AUTHORITY_AUDIT_REQUIRED before binding; do not assume pipeline atr == CRT atr",
  153|             "observed_in_transition_window": "atr" in observed_inputs,
  154|             "observed_in_baseline_v1": False,
  155|         },
  156|         {
  157|             "name": "move",
  158|             "runtime_source_class": "CRT_LOCAL_DERIVED",
  159|             "source_location": "abs(close-open) in try_sweep_to_displacement",
  160|             "formula_id": None,
  161|             "canonical_equivalent": None,
  162|             "in_canonical_38": False,
  163|             "stateful": False,
  164|             "config_dependency": "atr_min_displacement",
  165|             "authority_owner_today": "CRT_LOCAL_DERIVED",
  166|             "duplication_status": "CRT_PRIVATE_QUANTITY",
  167|             "migration_recommendation": "REGISTER_AS_MSIP_OR_CRT_PRIVATE — not currently a canonical feature",
  168|             "observed_in_transition_window": "move" in observed_inputs,
  169|             "observed_in_baseline_v1": False,
  170|         },
  171|         {
  172|             "name": "h_ref / l_ref / active_range",
  173|             "runtime_source_class": "STATE_MEMORY",
  174|             "source_location": "state.active_range (HTF range detector)",
  175|             "formula_id": None,
  176|             "canonical_equivalent": None,
  177|             "in_canonical_38": False,
  178|             "stateful": True,
  179|             "config_dependency": "htf_candles_per_range (backtest HTF builder)",
  180|             "authority_owner_today": "CRT_STATE_MACHINE_MEMORY",
  181|             "duplication_status": "LEGITIMATE_CRT_PRIVATE_STATE",
  182|             "migration_recommendation": "KEEP_IN_CRT — not a feature; MSIP may observe as state dimension only",
  183|             "observed_in_transition_window": "h_ref" in observed_inputs or "l_ref" in observed_inputs,
  184|             "observed_in_baseline_v1": True,
  185|         },
  186|         {
  187|             "name": "sweep_event",
  188|             "runtime_source_class": "STATE_MEMORY",
  189|             "source_location": "state.sweep_event after detect_sweep",
  190|             "formula_id": None,
  191|             "canonical_equivalent": "liquidity_sweep / sweep_detected (pipeline) — DIFFERENT geometry",
  192|             "in_canonical_38": False,
  193|             "stateful": True,
  194|             "config_dependency": "max_sweep_age_candles",
  195|             "authority_owner_today": "CRT_STATE_MACHINE_MEMORY",
  196|             "duplication_status": "SEMANTIC_NEAR_MISS_VS_PIPELINE_SWEEP — do not alias by name",
  197|             "migration_recommendation": "KEEP_CRT_PRIVATE until ontology maps CRT sweep vs pipeline liquidity_sweep",
  198|             "observed_in_transition_window": False,
  199|             "observed_in_baseline_v1": False,
  200|         },
  201|         {
  202|             "name": "displacement_candle",
  203|             "runtime_source_class": "STATE_MEMORY",
  204|             "source_location": "state.displacement_candle",
  205|             "formula_id": None,
  206|             "canonical_equivalent": None,
  207|             "in_canonical_38": False,
  208|             "stateful": True,
  209|             "config_dependency": None,
  210|             "authority_owner_today": "CRT_STATE_MACHINE_MEMORY",
  211|             "duplication_status": "LEGITIMATE_CRT_PRIVATE_STATE",
  212|             "migration_recommendation": "KEEP_IN_CRT",
  213|             "observed_in_transition_window": False,
  214|             "observed_in_baseline_v1": False,
  215|         },
  216|         {
  217|             "name": "displacement_retrace",
  218|             "runtime_source_class": "CACHED_FEATURE",
  219|             "source_location": "cached_features at RETEST (FM-027 via FORMULA_REGISTRY)",
  220|             "formula_id": "FM-027",
  221|             "canonical_equivalent": None,
  222|             "in_canonical_38": False,
  223|             "stateful": True,
  224|             "config_dependency": None,
  225|             "authority_owner_today": "CRT_CACHE + FORMULA_REGISTRY",
  226|             "duplication_status": "CRT_EMISSION_NOT_IN_38",
  227|             "migration_recommendation": "MSIP may surface as non-vector dimension; do not confuse with FM-021 retest_depth",
  228|             "observed_in_transition_window": False,
  229|             "observed_in_baseline_v1": False,
  230|         },
  231|         {
  232|             "name": "displacement_atr_ratio",
  233|             "runtime_source_class": "CACHED_FEATURE",
  234|             "source_location": "cached_features / try_expansion_to_retest PATCH7 (FM-028)",
  235|             "formula_id": "FM-028",
  236|             "canonical_equivalent": None,
  237|             "in_canonical_38": False,
  238|             "stateful": False,
  239|             "config_dependency": "max_displacement_strength",
  240|             "authority_owner_today": "CRT_LOCAL + FORMULA_REGISTRY",
  241|             "duplication_status": "CRT_EMISSION_NOT_IN_38; parallel naming risk vs disp_strength",
  242|             "migration_recommendation": "MSIP shadow surface; CH-002 identity preserved",
  243|             "observed_in_transition_window": False,
  244|             "observed_in_baseline_v1": False,
  245|         },
  246|         {
  247|             "name": "ema_fast / ema_slow",
  248|             "runtime_source_class": "CRT_LOCAL_DERIVED",
  249|             "source_location": "state.update_emas each process_candle; soft-conf",
  250|             "formula_id": "FM-043 / FM-044",
  251|             "canonical_equivalent": "ema_fast / ema_slow",
  252|             "in_canonical_38": True,
  253|             "stateful": True,
  254|             "config_dependency": "ema_fast, ema_slow spans",
  255|             "authority_owner_today": "CRT_LOCAL_EWM",
  256|             "duplication_status": "PARALLEL_TO_PIPELINE — parity unproven in this program",
  257|             "migration_recommendation": "PARITY_AUDIT before any binding",
  258|             "observed_in_transition_window": False,
  259|             "observed_in_baseline_v1": False,
  260|         },
  261|         {
  262|             "name": "depth_abs / adaptive_ceiling",
  263|             "runtime_source_class": "CRT_LOCAL_DERIVED",
  264|             "source_location": "try_expansion_to_retest",
  265|             "formula_id": None,
  266|             "canonical_equivalent": None,
  267|             "in_canonical_38": False,
  268|             "stateful": True,
  269|             "config_dependency": "retest_depth_max, retest_atr_depth_fraction, retest_min_depth_atr_fraction",
  270|             "authority_owner_today": "CRT_LOCAL_DERIVED + CONFIG",
  271|             "duplication_status": "CRT_PRIVATE_COMPOSITION (not FM-021 gated retest_depth)",
  272|             "migration_recommendation": "REGISTER if MSIP owns retest geometry; else KEEP_CRT_PRIVATE",
  273|             "observed_in_transition_window": False,
  274|             "observed_in_baseline_v1": False,
  275|         },
  276|         {
  277|             "name": "38-dim FeaturePipeline vector",
  278|             "runtime_source_class": "CANONICAL_FEATURE_VECTOR",
  279|             "source_location": "BacktestRunner TRADE_OPENED journal attach only",
  280|             "formula_id": "schema bulk",
  281|             "canonical_equivalent": "CANONICAL_FEATURES",
  282|             "in_canonical_38": True,
  283|             "stateful": True,
  284|             "config_dependency": None,
  285|             "authority_owner_today": "FEATUREPIPELINE + BACKTEST_JOURNAL",
  286|             "duplication_status": "NOT_CONSUMED_BY_CRT_GUARDS",
  287|             "migration_recommendation": "DO_NOT_CLAIM_CRT_CONSUMER; MSIP shadow may join CRT decisions bar-by-bar without CRT reading the vector",
  288|             "observed_in_transition_window": True,
  289|             "observed_in_baseline_v1": True,
  290|             "note": "Captured in traces as market representation; process_candle does not index it",
  291|         },
  292|     ]
  293| 
  294|     # Config keys from CRTConfig used by guards (code census)
  295|     config_keys = [
  296|         {"config_key": "body_ratio_min", "role": "threshold", "guards": ["G_SWEEP_DISP_BODY"], "owner": "CRTConfig/prod"},
  297|         {"config_key": "atr_min_displacement", "role": "threshold", "guards": ["G_SWEEP_DISP_MOVE"], "owner": "CRTConfig/prod"},
  298|         {"config_key": "atr_multiplier_min", "role": "threshold", "guards": ["G_SWEEP_DISP_WICK"], "owner": "CRTConfig/prod"},
  299|         {"config_key": "max_sweep_age_candles", "role": "threshold", "guards": ["G_SWEEP_DISP_AGE", "SWEEP_EXPIRED"], "owner": "CRTConfig/prod"},
  300|         {"config_key": "expansion_atr_min_distance", "role": "threshold", "guards": ["G_DISP_EXP_ATR_DIST"], "owner": "CRTConfig/prod"},
  301|         {"config_key": "retest_depth_max", "role": "threshold", "guards": ["G_EXP_RET_CEILING"], "owner": "CRTConfig/prod"},
  302|         {"config_key": "retest_atr_depth_fraction", "role": "threshold", "guards": ["G_EXP_RET_CEILING"], "owner": "CRTConfig/prod"},
  303|         {"config_key": "retest_min_depth_atr_fraction", "role": "threshold", "guards": ["G_EXP_RET_MIN_DEPTH"], "owner": "CRTConfig/prod"},
  304|         {"config_key": "max_displacement_strength", "role": "threshold", "guards": ["G_EXP_RET_DISP_STRENGTH"], "owner": "CRTConfig/prod"},
  305|         {"config_key": "atr_period", "role": "structural_window", "guards": ["ATR compute"], "owner": "CRTConfig/prod"},
  306|         {"config_key": "ema_fast / ema_slow", "role": "structural_window", "guards": ["soft-conf / EMA"], "owner": "CRTConfig/prod"},
  307|         {"config_key": "max_expansion_age_candles/hours", "role": "TTL policy", "guards": ["EXPANSION_EXPIRED"], "owner": "CRTConfig/prod"},
  308|         {"config_key": "allowed_sessions / session_windows", "role": "policy filter", "guards": ["FILTER_REJECTED off_session"], "owner": "CRTConfig/prod"},
  309|         {"config_key": "tier_2_threshold / conf_*", "role": "soft-conf policy", "guards": ["soft-conf approve"], "owner": "CRTConfig/prod"},
  310|     ]
  311| 
  312|     authority_matrix = {
  313|         "_doc": "CRT_INPUT_AUTHORITY_MATRIX_V1 — every CRT-relevant input class with authority owner and MSIP migration recommendation",
  314|         "generated_at_utc": STAMP,
  315|         "evidence": {
  316|             "baseline_v1_freeze": base_freeze,
  317|             "transition_trace_v1_manifest": {
  318|                 "run_id": trans_man.get("run_id"),
  319|                 "trace_sha256": trans_man.get("trace_sha256"),
  320|                 "anchor_timestamp": trans_man.get("anchor_timestamp"),
  321|                 "target_bar_count": trans_man.get("target_bar_count"),
  322|             },
  323|             "coverage_corpus": "docs/governance/xauusd_crt_transition_trace/crt_executable_transition_coverage_corpus_v1.json",
  324|             "canonical_feature_count": len(CANONICAL_FEATURES),
  325|         },
  326|         "architectural_finding": (
  327|             "CRT process_candle transition logic is NOT downstream of the 38-dim FeaturePipeline vector. "
  328|             "The vector is produced in parallel and attached at TRADE_OPENED journaling."
  329|         ),
  330|         "inputs": code_inputs,
  331|         "config_keys": config_keys,
  332|         "summary_counts": {
  333|             "inputs_total": len(code_inputs),
  334|             "inputs_in_canonical_38_by_name": sum(1 for i in code_inputs if i.get("in_canonical_38")),
  335|             "inputs_legitimate_crt_private": sum(
  336|                 1 for i in code_inputs if "PRIVATE" in (i.get("duplication_status") or "")
  337|             ),
  338|             "inputs_parallel_to_pipeline": sum(
  339|                 1 for i in code_inputs if "PARALLEL" in (i.get("duplication_status") or "")
  340|             ),
  341|             "config_keys": len(config_keys),
  342|         },
  343|         "msip_implications": [
  344|             "Do not implement MarketStateVector and immediately bind CRT to it.",
  345|             "Shadow-compute MSIP alongside current CRT; compare bar-by-bar.",
  346|             "Migrate only CRT-local market math that has proven parity with certified features.",
  347|             "Keep state-machine memory and policy/config outside the feature layer.",
  348|         ],
  349|         "authority": "research/governance only — descriptive matrix; grants no production cutover authority (§6.5)",
  350|     }
  351| 
  352|     # Transition coverage matrix
  353|     families = coverage.get("families") or []
  354|     # Normalize classifications
  355|     cov_rows = []
  356|     for fam in families:
  357|         fid = fam.get("family_id")
  358|         cls = fam.get("classification") or fam.get("status")
  359|         if fam.get("status") == "OBSERVED_TRUE" or cls == "OBSERVED_TRUE":
  360|             classification = "OBSERVED_TRUE"
  361|         elif cls == "REACHABLE_NOT_OBSERVED" or fam.get("status") == "NOT_OBSERVED_IN_CORPUS_SCAN":
  362|             classification = "REACHABLE_NOT_OBSERVED"
  363|         else:
  364|             classification = "UNKNOWN"
  365|         cov_rows.append(
  366|             {
  367|                 "family_id": fid,
  368|                 "classification": classification,
  369|                 "first_timestamp": fam.get("timestamp"),
  370|                 "first_candle_idx": fam.get("first_candle_idx"),
  371|                 "state_before": fam.get("state_before"),
  372|                 "state_after": fam.get("state_after"),
  373|                 "action": fam.get("action"),
  374|                 "note": fam.get("note"),
  375|             }
  376|         )
  377| 
TRIVIAL (omitted, <= 4 lines): load_json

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


============================== PACKET D-0020#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0020#2/2 (tier D) - root scripts.analysis.build_crt_input_authority_matrix:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_json
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.build_crt_input_authority_matrix:main  (scripts/analysis/build_crt_input_authority_matrix.py:28-429)  [WINDOW 348-429 of a 402-line function: names defined above line 348 are out of view - list them under Need to see, do not guess]
   28| def main() -> int:
   29|     # Evidence sources
   30|     base_freeze = load_json(
   31|         OUT / "xauusd_crt_baseline_trace/XAUUSD_CRT_BASELINE_TRACE_V1_FREEZE.json"
   32|     )
   33|     trans_man = load_json(
   34|         OUT / "xauusd_crt_transition_trace/xauusd_crt_transition_trace_v1.manifest.json"
  ...
  348|         ],
  349|         "authority": "research/governance only — descriptive matrix; grants no production cutover authority (§6.5)",
  350|     }
  351| 
  352|     # Transition coverage matrix
  353|     families = coverage.get("families") or []
  354|     # Normalize classifications
  355|     cov_rows = []
  356|     for fam in families:
  357|         fid = fam.get("family_id")
  358|         cls = fam.get("classification") or fam.get("status")
  359|         if fam.get("status") == "OBSERVED_TRUE" or cls == "OBSERVED_TRUE":
  360|             classification = "OBSERVED_TRUE"
  361|         elif cls == "REACHABLE_NOT_OBSERVED" or fam.get("status") == "NOT_OBSERVED_IN_CORPUS_SCAN":
  362|             classification = "REACHABLE_NOT_OBSERVED"
  363|         else:
  364|             classification = "UNKNOWN"
  365|         cov_rows.append(
  366|             {
  367|                 "family_id": fid,
  368|                 "classification": classification,
  369|                 "first_timestamp": fam.get("timestamp"),
  370|                 "first_candle_idx": fam.get("first_candle_idx"),
  371|                 "state_before": fam.get("state_before"),
  372|                 "state_after": fam.get("state_after"),
  373|                 "action": fam.get("action"),
  374|                 "note": fam.get("note"),
  375|             }
  376|         )
  377| 
  378|     # Guard-level observations from transition window
  379|     guard_obs = {
  380|         "OBSERVED_TRUE": coverage.get("window_guard_true") or [],
  381|         "OBSERVED_FALSE": coverage.get("window_guard_false") or [],
  382|     }
  383| 
  384|     # Known code transition families not necessarily in FAMILY_SPECS list completely
  385|     transition_matrix = {
  386|         "_doc": "CRT_TRANSITION_COVERAGE_MATRIX_V1",
  387|         "generated_at_utc": STAMP,
  388|         "corpus_scan": {
  389|             "corpus_path": coverage.get("corpus_path") or trans_man.get("corpus_path"),
  390|             "primary_window": coverage.get("primary_window"),
  391|         },
  392|         "classification_legend": coverage.get("classification_legend"),
  393|         "families": cov_rows,
  394|         "family_counts": {
  395|             "OBSERVED_TRUE": sum(1 for r in cov_rows if r["classification"] == "OBSERVED_TRUE"),
  396|             "REACHABLE_NOT_OBSERVED": sum(
  397|                 1 for r in cov_rows if r["classification"] == "REACHABLE_NOT_OBSERVED"
  398|             ),
  399|             "UNKNOWN": sum(1 for r in cov_rows if r["classification"] == "UNKNOWN"),
  400|             "UNREACHABLE": 0,
  401|         },
  402|         "window_guard_observations": {
  403|             "true_count": len(guard_obs["OBSERVED_TRUE"]),
  404|             "false_count": len(guard_obs["OBSERVED_FALSE"]),
  405|             "true_guard_ids": sorted({g["guard_id"] for g in guard_obs["OBSERVED_TRUE"]}),
  406|             "false_guard_ids": sorted({g["guard_id"] for g in guard_obs["OBSERVED_FALSE"]}),
  407|         },
  408|         "baseline_v1": {
  409|             "status": "FROZEN_SUCCESS",
  410|             "selection_rule": "FIRST_16_FINALIZED_BARS",
  411|             "trace_sha256": base_freeze.get("trace_sha256"),
  412|             "all_range_note": "Baseline window remained RANGE — mechanism proof, not transition coverage",
  413|         },
  414|         "gaps_for_msip": [
  415|             "Per-family dedicated windows (8+1+15) not yet captured for every OBSERVED_TRUE family — only full-scan first-hit index + one RANGE→SWEEP window",
  416|             "Soft-confirmation internal guard operand traces need deeper instrumentation when RETEST→EXECUTION fires",
  417|             "CRT ATR vs pipeline atr parity not measured",
  418|         ],
  419|         "authority": "research/governance only",
  420|     }
  421| 
  422|     p1 = OUT / "CRT_INPUT_AUTHORITY_MATRIX_V1.json"
  423|     p2 = OUT / "CRT_TRANSITION_COVERAGE_MATRIX_V1.json"
  424|     p1.write_text(json.dumps(authority_matrix, indent=2) + "\n", encoding="utf-8")
  425|     p2.write_text(json.dumps(transition_matrix, indent=2) + "\n", encoding="utf-8")
  426|     print("wrote", p1)
  427|     print("wrote", p2)
  428|     print("family_counts", transition_matrix["family_counts"])
  429|     return 0
TRIVIAL (omitted, <= 4 lines): load_json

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


============================== PACKET D-0022 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0022 (tier D) - root scripts.analysis.build_feature_contract_v1_seed:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> make_entry
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.build_feature_contract_v1_seed:main  (scripts/analysis/build_feature_contract_v1_seed.py:114-242)
  114| def main() -> int:
  115|     features: list[dict] = []
  116|     for i, name in enumerate(CANONICAL_FEATURES):
  117|         if name in SPECIAL:
  118|             st, note, la = SPECIAL[name]
  119|             fid = None
  120|             intent = "retain with FC-1/FC-2 remediation"
  121|             src = "see census / OHLCV"
  122|             if name == "volume":
  123|                 fid = "FORMULA-SOURCE-TICK-VOLUME"
  124|                 src = "TICK_VOLUME on frozen XAUUSD (MT5 tick_volume)"
  125|                 intent = "bind TICK_VOLUME; proxy becomes FEAT-VOLUME_RANGE_PROXY"
  126|             if name == "disp_strength":
  127|                 fid = "FM-020"
  128|                 intent = "canonical FM-020; CRT uses FEAT-DISPLACEMENT_ATR_RATIO"
  129|             if name == "retest_depth":
  130|                 fid = "FM-021"
  131|                 intent = "canonical FM-021; CRT uses FEAT-DISPLACEMENT_RETRACE"
  132|             if name == "volatility_regime":
  133|                 intent = "causal regime in FC-1; global rank is LEGACY only"
  134|             if name in ("swing_high", "swing_low"):
  135|                 intent = "causal delayed publish available_at=t+k in FC-1"
  136|             features.append(
  137|                 make_entry(
  138|                     name,
  139|                     i,
  140|                     status=st,
  141|                     note=note,
  142|                     formula_id=fid,
  143|                     lookahead=la,
  144|                     intent=intent,
  145|                     src_sem=src,
  146|                 )
  147|             )
  148|         else:
  149|             features.append(make_entry(name, i))
  150| 
  151|     # Explicit separation identities (not all vector members yet)
  152|     features.append(
  153|         make_entry(
  154|             "volume_range_proxy",
  155|             None,
  156|             status="UNADJUDICATED",
  157|             note="T-003 high-low proxy under NEW identity only (FC-1)",
  158|             formula_id="FORMULA-T003-RANGE-PROXY",
  159|             is_vector=False,
  160|             is_synthetic=True,
  161|             intent="optional derived; never alias as volume",
  162|             src_sem="SYNTHETIC_PRICE_RANGE_PROXY",
  163|         )
  164|     )
  165|     features[-1]["feature_id"] = "FEAT-VOLUME_RANGE_PROXY"
  166| 
  167|     features.append(
  168|         make_entry(
  169|             "displacement_retrace",
  170|             None,
  171|             status="FORMULA_AUTHORITY_AMBIGUOUS",
  172|             note="FM-027 CRT cross-candle retrace; distinct from retest_depth FM-021",
  173|             formula_id="FM-027",
  174|             is_vector=False,
  175|             impl="src/features/derived_math.py + src/config_layer/crt_engine_v2.py",
  176|             intent="CRT/BitNet must bind this ID not retest_depth alias",
  177|         )
  178|     )
  179|     features[-1]["feature_id"] = "FEAT-DISPLACEMENT_RETRACE"
  180| 
  181|     features.append(
  182|         make_entry(
  183|             "displacement_atr_ratio",
  184|             None,
  185|             status="FORMULA_AUTHORITY_AMBIGUOUS",
  186|             note="FM-028 CRT range/ATR; distinct from disp_strength FM-020",
  187|             formula_id="FM-028",
  188|             is_vector=False,
  189|             impl="src/features/derived_math.py + src/config_layer/crt_engine_v2.py",
  190|             intent="CRT/BitNet must bind this ID not disp_strength alias",
  191|         )
  192|     )
  193|     features[-1]["feature_id"] = "FEAT-DISPLACEMENT_ATR_RATIO"
  194| 
  195|     contract = {
  196|         "contract_id": "FEATURE-CONTRACT-V1",
  197|         "schema_version": "1.0.0",
  198|         "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  199|         "production_remediation_started": False,
  200|         "economic_claims_allowed": False,
  201|         "legacy_freeze_ref": "docs/governance/legacy_feature_semantics_v1-2026-07-10.json",
  202|         "fingerprint_ref": "docs/governance/legacy_feature_output_fingerprint_xauusd-2026-07-10.json",
  203|         "corpus_binding": {
  204|             "physical_path": "data/mt5/XAUUSD_M15.csv",
  205|             "sha256": "4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56",
  206|             "rows": 47275,
  207|             "status": "FROZEN_CANDIDATE_PENDING_PHASE1_VALIDATION",
  208|             "allowed_time_range": {
  209|                 "start": "2024-05-22T01:00:00",
  210|                 "end": "2026-05-21T23:45:00",
  211|             },
  212|         },
  213|         "vector_members": [f"FEAT-{n.upper()}" for n in CANONICAL_FEATURES],
  214|         "explicit_separations": [
  215|             {
  216|                 "id": "SEP-A-SWING-CAUSAL",
  217|                 "legacy": "center=True publish at t",
  218|                 "canonical_intent": "delayed available_at=t+k; no env flag authority",
  219|             },
  220|             {
  221|                 "id": "SEP-B-VOLUME",
  222|                 "legacy": "T-003 same column name volume",
  223|                 "canonical_intent": "volume=TICK_VOLUME; proxy=FEAT-VOLUME_RANGE_PROXY",
  224|             },
  225|             {
  226|                 "id": "SEP-C-FM",
  227|                 "legacy": "name collisions FM-020/028 and FM-021/027",
  228|                 "canonical_intent": "distinct feature_ids FEAT-DISP_STRENGTH/RETEST_DEPTH vs FEAT-DISPLACEMENT_*",
  229|             },
  230|             {
  231|                 "id": "SEP-D-VOLREGIME",
  232|                 "legacy": "global atr rank",
  233|                 "canonical_intent": "causal regime; expanding vs rolling adjudicated in FC-1",
  234|             },
  235|         ],
  236|         "features": features,
  237|     }
  238|     OUT.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
  239|     ids = [f["feature_id"] for f in features]
  240|     assert len(ids) == len(set(ids)), "duplicate feature_id"
  241|     print(f"wrote {OUT} n_features={len(features)} vector={len(CANONICAL_FEATURES)}")
  242|     return 0

### scripts.analysis.build_feature_contract_v1_seed:make_entry  (scripts/analysis/build_feature_contract_v1_seed.py:50-111)
   50| def make_entry(
   51|     name: str,
   52|     order: int | None,
   53|     *,
   54|     status: str = "UNADJUDICATED",
   55|     note: str = "",
   56|     formula_id: str | None = None,
   57|     is_vector: bool = True,
   58|     is_synthetic: bool = False,
   59|     impl: str = "src/features/feature_pipeline.py",
   60|     lookahead: int | str = 0,
   61|     intent: str = "retain; FC-2 full adjudication",
   62|     src_sem: str = "see census / OHLCV",
   63| ) -> dict:
   64|     return {
   65|         "feature_name": name,
   66|         "feature_id": f"FEAT-{name.upper()}",
   67|         "formula_id": formula_id or f"FORMULA-LEGACY-{name.upper()}",
   68|         "formula_version": "legacy-v1",
   69|         "formula_definition": note or f"Legacy pipeline semantics for {name}",
   70|         "formula_authority": "LEGACY_FEATURE_SEMANTICS_V1 / FeaturePipeline default",
   71|         "implementation_authority": impl,
   72|         "source_fields": ["ohlcv"],
   73|         "source_field_semantics": src_sem,
   74|         "intermediate_dependencies": [],
   75|         "direct_feature_dependencies": [],
   76|         "transitive_feature_dependencies": [],
   77|         "lookback": "see docs/governance/feature_38_lineage_census-2026-07-10.json",
   78|         "lookahead": lookahead,
   79|         "warmup": "FeaturePipeline finalize / ATR 14 / MA 200 as applicable",
   80|         "statefulness": "batch DataFrame",
   81|         "value_timestamp": "bar t",
   82|         "available_at_timestamp": "bar t (legacy default; may be incorrect for swings)",
   83|         "publication_delay": 0 if lookahead == 0 else "see notes",
   84|         "PIT_semantic": status if status in ("LEAKING",) else "UNADJUDICATED",
   85|         "batch_semantic": "FeaturePipeline.run full frame",
   86|         "runtime_semantic": "backtest dual-load FeaturePipeline; live path TBD FC-3",
   87|         "missing_value_policy": "NaN drop in finalize for ATR-gated; retest_depth 0.0 if no retest",
   88|         "fallback_policy": "implementation-defined",
   89|         "synthetic_input_policy": "none" if not is_synthetic else "explicit synthetic feature",
   90|         "normalization_policy": "NORMALIZE_COLS rolling z-score 50 where applicable",
   91|         "dtype": "float32 in vector",
   92|         "bounds": None,
   93|         "units": None,
   94|         "output_order": order,
   95|         "active_consumers": ["FeaturePipeline vector"],
   96|         "training_consumers": ["BitNet / gaussian / stage1 paths — FC-5 audit"],
   97|         "backtest_consumers": ["BacktestRunner feature index"],
   98|         "live_consumers": ["live_engine_hook — FC-3"],
   99|         "model_artifact_requirements": ["feature_id + formula_id at FC-7"],
  100|         "tests": [],
  101|         "adversarial_probes": [],
  102|         "status": status,
  103|         "evidence": [
  104|             "docs/governance/feature_semantic_adjudication_pass_a-2026-07-10.json",
  105|             "docs/governance/feature_38_lineage_census-2026-07-10.json",
  106|         ],
  107|         "notes": note,
  108|         "is_vector_member": is_vector,
  109|         "is_synthetic": is_synthetic,
  110|         "planned_canonical_intent": intent,
  111|     }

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


============================== PACKET D-0025 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0025 (tier D) - root scripts.analysis.build_sweep_liquidity_fact:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> gated_row
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.build_sweep_liquidity_fact:main  (scripts/analysis/build_sweep_liquidity_fact.py:98-142)
   98| def main() -> int:
   99|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  100|     ap.add_argument("--atlas", default="results/decision_atlas_full")
  101|     ap.add_argument("--bar-structure",
  102|                     default="logs/dual_construction_full_gapfix/XAUUSD_bar_structure.jsonl")
  103|     ap.add_argument("--to-state", default="SWEEP")
  104|     args = ap.parse_args()
  105| 
  106|     import pyarrow.parquet as pq
  107| 
  108|     atlas = Path(ROOT / args.atlas)
  109|     dec = pq.read_table(atlas / "transition_decision.parquet").to_pylist()
  110|     sweeps = [d for d in dec if d["to_state"] == args.to_state and d["direction"]]
  111|     bar_idx = {d["bar_index"] for d in sweeps}
  112| 
  113|     bstruct = load_bar_structure(ROOT / args.bar_structure)
  114|     missing = bar_idx - set(bstruct)
  115|     if missing:
  116|         print(f"FATAL: {len(missing)} decision bar_index(es) absent from bar_structure -- "
  117|               f"join integrity broken. Nothing written.")
  118|         return 1
  119| 
  120|     rows = []
  121|     for d in sweeps:
  122|         b = bstruct[d["bar_index"]]
  123|         row = {"decision_id": d["decision_id"], "bar_index": d["bar_index"],
  124|                "direction": d["direction"], "episode_id": d["episode_id"]}
  125|         row.update(gated_row(b))
  126|         rows.append(row)
  127| 
  128|     import pyarrow as pa
  129|     tbl = pa.Table.from_pylist(rows)
  130|     out_path = atlas / f"{args.to_state.lower()}_liquidity_fact.parquet"
  131|     pq.write_table(tbl, out_path, compression="zstd")
  132| 
  133|     print(f"{args.to_state}_liquidity_fact: {len(rows)} rows -> {out_path}")
  134|     n_present = {name: sum(1 for r in rows if r[f"{name}_present"])
  135|                  for _, _, name in _GATED_FIELDS}
  136|     print("presence rate (of", len(rows), "decisions):")
  137|     for name, n in n_present.items():
  138|         print(f"  {name:10s} {n:5d}  ({100.0 * n / len(rows):.1f}%)")
  139|     n_pct = sum(1 for r in rows if r["htf_range_percentile"] is not None)
  140|     print(f"  htf_range_percentile populated: {n_pct} ({100.0*n_pct/len(rows):.1f}%)")
  141|     print("\nDESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  142|     return 0

### scripts.analysis.build_sweep_liquidity_fact:gated_row  (scripts/analysis/build_sweep_liquidity_fact.py:70-95)
   70| def gated_row(b: dict) -> dict:
   71|     """One bar's liquidity/SMC context, every distance gated on its own `_present` flag.
   72| 
   73|     `signed_{name}` keeps the raw signed tanh value (favorable/unfavorable side); `abs_{name}`
   74|     is the proximity magnitude actually asked for. Both NULL when the level does not exist --
   75|     never defaulted to 0.0, which is the function's own "absent" sentinel, not a real distance.
   76|     """
   77|     out: dict = {}
   78|     for present_f, dist_f, name in _GATED_FIELDS:
   79|         present = bool(b.get(present_f))
   80|         val = b.get(dist_f) if present else None
   81|         out[f"{name}_present"] = present
   82|         out[f"signed_{name}"] = float(val) if val is not None else None
   83|         out[f"abs_{name}"] = abs(float(val)) if val is not None else None
   84|     for f in _BULLISH_FIELDS:
   85|         out[f] = b.get(f)
   86| 
   87|     h, l = b.get("parent_range_h_ref"), b.get("parent_range_l_ref")
   88|     close = b.get("close")
   89|     if h is not None and l is not None and close is not None and h > l:
   90|         out["htf_range_percentile"] = (close - l) / (h - l)
   91|     else:
   92|         out["htf_range_percentile"] = None
   93|     out["htf_state"] = b.get("htf_state")
   94|     out["parent_crt_state"] = b.get("parent_crt_state")
   95|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.atlas_io:load_bar_structure  src/research/probes/atlas_io.py:7  `def load_bar_structure(path: Path) -> dict[int, dict]:`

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


============================== PACKET D-0026 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0026 (tier D) - root scripts.analysis.codebase_wiring_analysis:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> parse_dot -> analyze_dependencies -> find_cycles -> analyze_per_package -> find_critical_modules -> analyze_flow_graph
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.codebase_wiring_analysis:main  (scripts/analysis/codebase_wiring_analysis.py:152-252)
  152| def main():
  153|     repo_root = Path(__file__).resolve().parents[2]
  154|     graph_path = repo_root / 'graph.dot'
  155|     flow_graphs_dir = repo_root / 'flow_graphs'
  156| 
  157|     # Parse main graph
  158|     print("Parsing graph.dot...", end=' ', flush=True)
  159|     graph_data = parse_dot(graph_path)
  160|     print(f"OK ({len(graph_data['nodes'])} nodes, {len(graph_data['edges'])} edges)")
  161| 
  162|     # Analyze
  163|     print("Analyzing dependencies...", end=' ', flush=True)
  164|     deps = analyze_dependencies(graph_data['nodes'], graph_data['edges'])
  165|     print("OK")
  166| 
  167|     print("Finding cycles...", end=' ', flush=True)
  168|     cycles = find_cycles(graph_data['edges'])
  169|     print(f"OK ({len(cycles)} cycles found)")
  170| 
  171|     print("Per-package analysis...", end=' ', flush=True)
  172|     packages = analyze_per_package(graph_data['nodes'])
  173|     print(f"OK ({len(packages)} packages)")
  174| 
  175|     print("Critical modules...", end=' ', flush=True)
  176|     critical = find_critical_modules(deps['in_degree'], deps['out_degree'])
  177|     print("OK")
  178| 
  179|     # Per-flow analysis
  180|     print("Per-flow analysis...", end=' ', flush=True)
  181|     flows = {}
  182|     for flow_path in sorted(flow_graphs_dir.glob('*.dot')):
  183|         flow_name = flow_path.stem
  184|         flows[flow_name] = analyze_flow_graph(flow_path)
  185|     print(f"OK ({len(flows)} flows)")
  186| 
  187|     # Compile results
  188|     results = {
  189|         'summary': {
  190|             'total_modules': deps['total_modules'],
  191|             'total_edges': deps['total_edges'],
  192|             'circular_dependencies': len(cycles),
  193|             'packages': len(packages),
  194|         },
  195|         'packages': packages,
  196|         'critical_modules': {
  197|             'most_depended_on': critical['most_depended_on'],
  198|             'most_dependent': critical['most_dependent'],
  199|         },
  200|         'cycles': cycles[:10],  # Limit output
  201|         'flows': flows,
  202|     }
  203| 
  204|     # Write JSON
  205|     output_json = repo_root / 'analysis_results.json'
  206|     with open(output_json, 'w', encoding='utf-8') as f:
  207|         json.dump(results, f, indent=2)
  208|     print(f"\nWrote {output_json}")
  209| 
  210|     # Write summary
  211|     output_txt = repo_root / 'analysis_summary.txt'
  212|     with open(output_txt, 'w', encoding='utf-8') as f:
  213|         f.write("CODEBASE WIRING ANALYSIS\n")
  214|         f.write("=" * 60 + "\n\n")
  215| 
  216|         f.write(f"Total Modules: {deps['total_modules']}\n")
  217|         f.write(f"Total Dependencies: {deps['total_edges']}\n")
  218|         f.write(f"Packages: {len(packages)}\n")
  219|         f.write(f"Circular Dependencies: {len(cycles)}\n\n")
  220| 
  221|         f.write("TOP PACKAGES (by module count):\n")
  222|         f.write("-" * 60 + "\n")
  223|         for pkg, data in sorted(packages.items(), key=lambda x: x[1]['count'], reverse=True)[:10]:
  224|             f.write(f"  {pkg:20s} {data['count']:3d} modules\n")
  225| 
  226|         f.write("\nTOP DEPENDED-ON MODULES (bottlenecks):\n")
  227|         f.write("-" * 60 + "\n")
  228|         for mod, count in critical['most_depended_on'][:10]:
  229|             f.write(f"  {mod:50s} {count:3d} in-edges\n")
  230| 
  231|         f.write("\nTOP DEPENDENT MODULES (exporters):\n")
  232|         f.write("-" * 60 + "\n")
  233|         for mod, count in critical['most_dependent'][:10]:
  234|             f.write(f"  {mod:50s} {count:3d} out-edges\n")
  235| 
  236|         f.write("\nPER-FLOW ISOLATION:\n")
  237|         f.write("-" * 60 + "\n")
  238|         for flow_name in sorted(flows.keys()):
  239|             flow_data = flows[flow_name]
  240|             if flow_data:
  241|                 f.write(f"  {flow_name:15s} {flow_data['modules']:2d} mods, "
  242|                         f"{flow_data['internal_edges']:2d} internal, "
  243|                         f"{flow_data['boundary_edges']:2d} boundary, "
  244|                         f"isolation={flow_data['isolation_score']:.2f}\n")
  245| 
  246|         if cycles:
  247|             f.write("\nCIRCULAR DEPENDENCIES (first 5):\n")
  248|             f.write("-" * 60 + "\n")
  249|             for i, cycle in enumerate(cycles[:5], 1):
  250|                 f.write(f"  Cycle {i}: {' -> '.join(cycle[:3])}...\n")
  251| 
  252|     print(f"Wrote {output_txt}")

### scripts.analysis.codebase_wiring_analysis:parse_dot  (scripts/analysis/codebase_wiring_analysis.py:22-38)
   22| def parse_dot(dot_path: Path) -> dict:
   23|     """Parse graph.dot and extract nodes/edges."""
   24|     content = dot_path.read_text(encoding='utf-8')
   25| 
   26|     nodes = set()
   27|     edges = []
   28| 
   29|     # Parse nodes: "module.name"; or "module.name" [attributes];
   30|     for match in re.finditer(r'"([^"]+)"\s*(?:\[[^\]]*\])?\s*;', content):
   31|         nodes.add(match.group(1))
   32| 
   33|     # Parse edges: "src" -> "dst";
   34|     for match in re.finditer(r'"([^"]+)"\s*->\s*"([^"]+)"\s*;', content):
   35|         src, dst = match.group(1), match.group(2)
   36|         edges.append((src, dst))
   37| 
   38|     return {'nodes': nodes, 'edges': edges}

### scripts.analysis.codebase_wiring_analysis:analyze_dependencies  (scripts/analysis/codebase_wiring_analysis.py:41-55)
   41| def analyze_dependencies(nodes: set, edges: list) -> dict:
   42|     """Compute dependency statistics."""
   43|     in_degree = defaultdict(int)
   44|     out_degree = defaultdict(int)
   45| 
   46|     for src, dst in edges:
   47|         out_degree[src] += 1
   48|         in_degree[dst] += 1
   49| 
   50|     return {
   51|         'in_degree': dict(in_degree),
   52|         'out_degree': dict(out_degree),
   53|         'total_modules': len(nodes),
   54|         'total_edges': len(edges),
   55|     }

### scripts.analysis.codebase_wiring_analysis:find_cycles  (scripts/analysis/codebase_wiring_analysis.py:58-94)
   58| def find_cycles(edges: list) -> list:
   59|     """Detect circular dependencies (simplified via DFS)."""
   60|     from collections import defaultdict
   61| 
   62|     graph = defaultdict(list)
   63|     for src, dst in edges:
   64|         graph[src].append(dst)
   65| 
   66|     cycles = []
   67| 
   68|     def dfs(node, path, visited):
   69|         if node in path:
   70|             # Found cycle
   71|             cycle_start = path.index(node)
   72|             cycle = path[cycle_start:] + [node]
   73|             cycles.append(cycle)
   74|             return
   75| 
   76|         if node in visited:
   77|             return
   78| 
   79|         visited.add(node)
   80|         for neighbor in graph[node]:
   81|             dfs(neighbor, path + [node], visited.copy())
   82| 
   83|     # Make a copy of nodes before iterating
   84|     for node in list(graph.keys()):
   85|         dfs(node, [], set())
   86| 
   87|     # Deduplicate cycles
   88|     unique_cycles = []
   89|     for cycle in cycles:
   90|         normalized = tuple(sorted(set(cycle)))
   91|         if normalized not in [tuple(sorted(set(c))) for c in unique_cycles]:
   92|             unique_cycles.append(cycle)
   93| 
   94|     return unique_cycles[:20]  # Limit to first 20

### scripts.analysis.codebase_wiring_analysis:analyze_per_package  (scripts/analysis/codebase_wiring_analysis.py:97-105)
   97| def analyze_per_package(nodes: set) -> dict:
   98|     """Count modules per package."""
   99|     packages = defaultdict(list)
  100|     for node in nodes:
  101|         pkg = node.split('.')[0]
  102|         packages[pkg].append(node)
  103| 
  104|     return {pkg: {'count': len(mods), 'modules': sorted(mods)}
  105|             for pkg, mods in sorted(packages.items())}

### scripts.analysis.codebase_wiring_analysis:find_critical_modules  (scripts/analysis/codebase_wiring_analysis.py:108-116)
  108| def find_critical_modules(in_degree: dict, out_degree: dict) -> dict:
  109|     """Identify bottleneck modules (high in/out degree)."""
  110|     most_depended_on = sorted(in_degree.items(), key=lambda x: x[1], reverse=True)[:15]
  111|     most_dependent = sorted(out_degree.items(), key=lambda x: x[1], reverse=True)[:15]
  112| 
  113|     return {
  114|         'most_depended_on': most_depended_on,
  115|         'most_dependent': most_dependent,
  116|     }

### scripts.analysis.codebase_wiring_analysis:analyze_flow_graph  (scripts/analysis/codebase_wiring_analysis.py:119-149)
  119| def analyze_flow_graph(flow_path: Path) -> dict:
  120|     """Analyze a single flow's induced subgraph."""
  121|     if not flow_path.exists():
  122|         return None
  123| 
  124|     data = parse_dot(flow_path)
  125|     nodes = data['nodes']
  126|     edges = data['edges']
  127| 
  128|     in_degree = defaultdict(int)
  129|     out_degree = defaultdict(int)
  130|     boundary_edges = 0
  131| 
  132|     for src, dst in edges:
  133|         if src in nodes:
  134|             out_degree[src] += 1
  135|         if dst in nodes:
  136|             in_degree[dst] += 1
  137|         # Count boundary edges (one endpoint outside flow)
  138|         if (src in nodes) != (dst in nodes):
  139|             boundary_edges += 1
  140| 
  141|     internal_edges = len(edges) - boundary_edges
  142| 
  143|     return {
  144|         'modules': len(nodes),
  145|         'internal_edges': internal_edges,
  146|         'boundary_edges': boundary_edges,
  147|         'total_edges': len(edges),
  148|         'isolation_score': internal_edges / max(len(edges), 1),  # 1.0 = fully isolated
  149|     }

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


============================== PACKET D-0032 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0032 (tier D) - root scripts.analysis.config_fallback_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> _Visitor.__init__ -> summarize -> to_markdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.config_fallback_census:main  (scripts/analysis/config_fallback_census.py:271-289)
  271| def main() -> int:
  272|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  273|     ap.add_argument("--package", default=None, help="limit to src/<package>")
  274|     ap.add_argument("--print", action="store_true", help="print rows instead of writing files")
  275|     args = ap.parse_args()
  276|     hits = scan(args.package)
  277|     summary = summarize(hits)
  278|     if args.print:
  279|         for h in hits:
  280|             print(f"{h['file']}:{h['line']}  {h['pattern']:<15} {h['class']:<13} "
  281|                   f"{h['key']!s:<28} default={h['default']}  recv={h['receiver']}")
  282|         print(json.dumps(summary, indent=1))
  283|         return 0
  284|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  285|     (OUT_DIR / "config-fallback-census.json").write_text(
  286|         json.dumps({"summary": summary, "sites": hits}, indent=1) + "\n", encoding="utf-8")
  287|     (OUT_DIR / "config-fallback-census.md").write_text(to_markdown(summary) + "\n", encoding="utf-8")
  288|     print(json.dumps(summary["by_class"]), f"total={summary['total']}")
  289|     return 0

### scripts.analysis.config_fallback_census:scan  (scripts/analysis/config_fallback_census.py:218-235)
  218| def scan(package: str | None = None) -> list[dict]:
  219|     root = SRC / package if package else SRC
  220|     hits: list[dict] = []
  221|     for path in sorted(root.rglob("*.py")):
  222|         rel = path.relative_to(REPO).as_posix()
  223|         try:
  224|             tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
  225|         except (SyntaxError, UnicodeDecodeError) as exc:
  226|             hits.append({"file": rel, "line": 0, "pattern": "PARSE_ERROR", "class": "UNCLASSIFIED",
  227|                          "key": "", "default": str(exc)[:60], "receiver": "", "scope": ""})
  228|             continue
  229|         v = _Visitor(rel)
  230|         v.visit(tree)
  231|         hits.extend(v.hits)
  232|     for h in hits:
  233|         parts = h["file"].split("/")
  234|         h["package"] = parts[1] if len(parts) > 2 else "<root>"
  235|     return hits

### scripts.analysis.config_fallback_census:summarize  (scripts/analysis/config_fallback_census.py:238-247)
  238| def summarize(hits: list[dict]) -> dict:
  239|     by_pkg: dict[str, Counter] = defaultdict(Counter)
  240|     for h in hits:
  241|         by_pkg[h["package"]][h["class"]] += 1
  242|     return {
  243|         "total": len(hits),
  244|         "by_class": dict(Counter(h["class"] for h in hits)),
  245|         "by_pattern": dict(Counter(h["pattern"] for h in hits)),
  246|         "by_package": {k: dict(v) for k, v in sorted(by_pkg.items())},
  247|     }

### scripts.analysis.config_fallback_census:to_markdown  (scripts/analysis/config_fallback_census.py:250-268)
  250| def to_markdown(summary: dict) -> str:
  251|     classes = ["CONFIG", "PARAM_DEFAULT", "ENV", "DATA", "UNCLASSIFIED"]
  252|     lines = [
  253|         "# Config fallback census (EPIC-84 F2, generated)",
  254|         "",
  255|         "Generated by `scripts/analysis/config_fallback_census.py`. Every site where a value can",
  256|         "come from a code literal instead of a loaded config. Rule (user 2026-09-28): no defaults,",
  257|         "no fallbacks; a missing key fails closed. Full rows: `config-fallback-census.json`.",
  258|         "",
  259|         f"Total sites: **{summary['total']}**",
  260|         "",
  261|         "| Package | " + " | ".join(classes) + " | Total |",
  262|         "|---|" + "---:|" * (len(classes) + 1),
  263|     ]
  264|     for pkg, c in summary["by_package"].items():
  265|         lines.append(f"| {pkg} | " + " | ".join(str(c.get(k, 0)) for k in classes)
  266|                      + f" | {sum(c.values())} |")
  267|     lines += ["", "Patterns: " + ", ".join(f"{k} {v}" for k, v in sorted(summary["by_pattern"].items())), ""]
  268|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): _Visitor.__init__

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


============================== PACKET D-0034 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0034 (tier D) - root scripts.analysis.config_reachability:build_summary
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_summary
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.config_reachability:build_summary  (scripts/analysis/config_reachability.py:365-383)
  365| def build_summary(report: dict) -> dict:
  366|     """The STABLE semantic subset of a report — the L3 golden surface (drift detection).
  367| 
  368|     Excludes everything volatile: generated_at, evidence paths, key ordering, prose. Two
  369|     reports with the same build_summary() are semantically equivalent even if their bytes
  370|     (timestamp / notes) differ. Used by tests/test_reachability_golden.py — a golden that
  371|     DETECTS truth changes; it never DEFINES truth (see docs/research-readiness/README.md
  372|     Test-Authority Ladder). Accepts either a fresh build_report() dict or a committed
  373|     config-reachability-report.json loaded from disk.
  374|     """
  375|     keys = report.get("keys", [])
  376|     def _named(verdict: str) -> list[str]:
  377|         return sorted(f"{k['section']}.{k['key']}" for k in keys if k["verdict"] == verdict)
  378|     return {
  379|         "active_version": report.get("active_version"),
  380|         "verdict_counts": dict(report.get("summary", {})),
  381|         "dead_keys": _named("DEAD"),
  382|         "tooling_only_keys": _named("TOOLING_ONLY"),
  383|     }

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


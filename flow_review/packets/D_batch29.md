EPIC-86 TIER D batch 29 (wave D1): 4 flows, ~1229 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0162 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0162 (tier D) - root scripts.analysis.pit_phaseC_feature_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_corpus -> _synthetic -> prefix_invariance -> _run_pipeline -> warmup_census -> global_fit_scan -> _to_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.pit_phaseC_feature_certification:main  (scripts/analysis/pit_phaseC_feature_certification.py:258-295)
  258| def main() -> int:
  259|     ap = argparse.ArgumentParser(description="PIT Phase C empirical feature certification (read-only).")
  260|     ap.add_argument("--symbol", default="BNBUSDT")
  261|     ap.add_argument("--limit", type=int, default=30000)
  262|     ap.add_argument("--cuts", default="0.5,0.75")
  263|     args = ap.parse_args()
  264|     cuts = [float(x) for x in args.cuts.split(",")]
  265| 
  266|     active = (_ROOT / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
  267| 
  268|     real = _load_corpus(args.symbol, args.limit)
  269|     synth = _synthetic()
  270| 
  271|     rep = {
  272|         "generated_at": datetime.now(timezone.utc).isoformat(),
  273|         "active_version": active,
  274|         "probe": "pit_phaseC_feature_certification",
  275|         "behavior_changed": False,
  276|         "prefix_invariance": [
  277|             prefix_invariance(real, cuts, f"{args.symbol}_M15"),
  278|             prefix_invariance(synth, [0.6], "synthetic_1200"),
  279|         ],
  280|         "warmup_census": warmup_census(real),
  281|         "global_fit_scan": global_fit_scan(),
  282|         "permanent_floor": "tests/test_pit_prefix_invariance.py",
  283|     }
  284| 
  285|     stem = f"pit_phaseC_feature_certification-{_STAMP}"
  286|     (_GOV / f"{stem}.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
  287|     (_GOV / f"{stem}.md").write_text(_to_md(rep), encoding="utf-8")
  288| 
  289|     ok = all(arm["all_prefix_invariant"] for arm in rep["prefix_invariance"])
  290|     print(f"probe → docs/governance/{stem}.{{json,md}}")
  291|     for arm in rep["prefix_invariance"]:
  292|         print(f"  {arm['corpus']}: all_prefix_invariant={arm['all_prefix_invariant']} "
  293|               f"variant={arm['variant_features'] or '[]'}")
  294|     print(f"  unwindowed rank/quantile sites: {len(rep['global_fit_scan']['unwindowed_sites'])}")
  295|     return 0 if ok else 1

### scripts.analysis.pit_phaseC_feature_certification:_load_corpus  (scripts/analysis/pit_phaseC_feature_certification.py:58-67)
   58| def _load_corpus(symbol: str, limit: int) -> pd.DataFrame:
   59|     csv = _ROOT / "data" / f"{symbol}_M15.csv"
   60|     if not csv.exists():
   61|         raise FileNotFoundError(csv)
   62|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   63|     df = _corpus_load(csv, sequence_check=False).frame()
   64|     df.columns = [c.strip().lower() for c in df.columns]
   65|     if limit:
   66|         df = df.head(limit).copy()
   67|     return df

### scripts.analysis.pit_phaseC_feature_certification:_synthetic  (scripts/analysis/pit_phaseC_feature_certification.py:70-81)
   70| def _synthetic(n: int = 1200, seed: int = 11) -> pd.DataFrame:
   71|     rng = np.random.default_rng(seed)
   72|     close = 100 + np.cumsum(rng.normal(0, 0.5, n))
   73|     open_ = close + rng.normal(0, 0.1, n)
   74|     body_top = np.maximum(open_, close)
   75|     body_bot = np.minimum(open_, close)
   76|     high = body_top + rng.uniform(0.05, 0.8, n)
   77|     low = body_bot - rng.uniform(0.05, 0.8, n)
   78|     volume = rng.uniform(100, 1000, n)
   79|     ts = pd.date_range("2024-01-01", periods=n, freq="15min")
   80|     return pd.DataFrame({"timestamp": ts, "open": open_, "high": high, "low": low,
   81|                          "close": close, "volume": volume})

### scripts.analysis.pit_phaseC_feature_certification:prefix_invariance  (scripts/analysis/pit_phaseC_feature_certification.py:94-129)
   94| def prefix_invariance(raw: pd.DataFrame, cuts: list[float], corpus_label: str) -> dict:
   95|     full = _run_pipeline(raw)
   96|     per_feature: dict[str, dict] = {
   97|         n: {"verdict": "PREFIX_INVARIANT", "mismatch_bars": 0, "cuts_checked": 0,
   98|             "worst_example": None}
   99|         for n in CANONICAL_FEATURES
  100|     }
  101|     cut_rows = []
  102|     for frac in cuts:
  103|         n_cut = int(len(raw) * frac)
  104|         pref = _run_pipeline(raw.head(n_cut))
  105|         shared = pref.index.intersection(full.index)
  106|         cut_rows.append({"cut_fraction": frac, "cut_bars": n_cut, "shared_rows": len(shared)})
  107|         for name in CANONICAL_FEATURES:
  108|             a = pref.loc[shared, name].to_numpy()
  109|             b = full.loc[shared, name].to_numpy()
  110|             # exact equality with NaN==NaN (production columns are typed/deterministic)
  111|             eq = (a == b) | (pd.isna(a) & pd.isna(b))
  112|             n_bad = int((~eq).sum())
  113|             rec = per_feature[name]
  114|             rec["cuts_checked"] += 1
  115|             if n_bad:
  116|                 rec["verdict"] = "VARIANT"
  117|                 rec["mismatch_bars"] += n_bad
  118|                 if rec["worst_example"] is None:
  119|                     i = int(np.argmax(~eq))
  120|                     rec["worst_example"] = {
  121|                         "cut_fraction": frac,
  122|                         "timestamp": str(shared[i]),
  123|                         "prefix_value": None if pd.isna(a[i]) else float(a[i]),
  124|                         "full_value": None if pd.isna(b[i]) else float(b[i]),
  125|                     }
  126|     variant = sorted(n for n, r in per_feature.items() if r["verdict"] == "VARIANT")
  127|     return {"corpus": corpus_label, "bars": len(raw), "cuts": cut_rows,
  128|             "per_feature": per_feature, "variant_features": variant,
  129|             "all_prefix_invariant": not variant}

### scripts.analysis.pit_phaseC_feature_certification:_run_pipeline  (scripts/analysis/pit_phaseC_feature_certification.py:84-89)
   84| def _run_pipeline(raw: pd.DataFrame) -> pd.DataFrame:
   85|     feat_df, _vectors = FeaturePipeline(raw.copy()).run()
   86|     ts_col = "timestamp" if "timestamp" in feat_df.columns else None
   87|     if ts_col is None:
   88|         raise RuntimeError("finalized frame lacks timestamp column")
   89|     return feat_df.set_index(ts_col)

### scripts.analysis.pit_phaseC_feature_certification:warmup_census  (scripts/analysis/pit_phaseC_feature_certification.py:134-159)
  134| def warmup_census(raw: pd.DataFrame) -> dict:
  135|     p = FeaturePipeline(raw.copy())
  136|     feat_df, _ = p.run()
  137|     pre = p.df  # pre-finalize frame retained by the pipeline instance
  138|     out: dict[str, dict] = {}
  139|     for name in CANONICAL_FEATURES:
  140|         col = pre[name] if name in pre.columns else None
  141|         if col is None:
  142|             out[name] = {"present_pre_finalize": False}
  143|             continue
  144|         valid = col.notna()
  145|         first_valid = int(valid.idxmax()) if valid.any() else None
  146|         out[name] = {
  147|             "present_pre_finalize": True,
  148|             "first_valid_row": first_valid,
  149|             "nan_rows_pre_finalize": int((~valid).sum()),
  150|             "dtype": str(col.dtype),
  151|         }
  152|     return {
  153|         "rows_pre_finalize": len(pre),
  154|         "rows_post_finalize": len(feat_df),
  155|         "rows_dropped_by_finalize": len(pre) - len(feat_df),
  156|         "per_feature": out,
  157|         "note": "finalize() dropna(subset=CANONICAL_FEATURES) removes warmup rows; a NaN "
  158|                 "policy is therefore a ROW-DROP policy for the production vector",
  159|     }

### scripts.analysis.pit_phaseC_feature_certification:global_fit_scan  (scripts/analysis/pit_phaseC_feature_certification.py:164-196)
  164| def global_fit_scan() -> dict:
  165|     src = (_ROOT / "src" / "features" / "feature_pipeline.py").read_text(encoding="utf-8")
  166|     tree = ast.parse(src)
  167|     hits: list[dict] = []
  168|     for node in ast.walk(tree):
  169|         if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
  170|             continue
  171|         leaf = node.func.attr
  172|         if leaf not in ("rank", "quantile"):
  173|             continue
  174|         # walk the attribute/call chain looking for a windowing stage
  175|         chain: list[str] = []
  176|         cur = node.func.value
  177|         while True:
  178|             if isinstance(cur, ast.Call) and isinstance(cur.func, ast.Attribute):
  179|                 chain.append(cur.func.attr)
  180|                 cur = cur.func.value
  181|             elif isinstance(cur, ast.Attribute):
  182|                 chain.append(cur.attr)
  183|                 cur = cur.value
  184|             else:
  185|                 break
  186|         windowed = any(c in ("rolling", "expanding", "groupby") for c in chain)
  187|         hits.append({"line": node.lineno, "op": leaf,
  188|                      "windowed": windowed, "chain": list(reversed(chain))})
  189|     unwindowed = [h for h in hits if not h["windowed"]]
  190|     return {
  191|         "rank_quantile_sites": hits,
  192|         "unwindowed_sites": unwindowed,
  193|         "note": "unwindowed rank/quantile = full-frame fit. Post-FC1-D the only such site "
  194|                 "must feed research-only columns (volatility_regime_global_batch), never a "
  195|                 "production canonical column — section 1 is the empirical proof.",
  196|     }

### scripts.analysis.pit_phaseC_feature_certification:_to_md  (scripts/analysis/pit_phaseC_feature_certification.py:201-255)
  201| def _to_md(rep: dict) -> str:
  202|     lines = [
  203|         "# PIT Phase C — Empirical 38-Feature Certification",
  204|         "",
  205|         f"_Generated {rep['generated_at']} · ACTIVE_VERSION={rep['active_version']} · read-only._",
  206|         "",
  207|         "## Verdict",
  208|         "",
  209|     ]
  210|     ok = all(arm["all_prefix_invariant"] for arm in rep["prefix_invariance"])
  211|     if ok:
  212|         lines += [
  213|             "**ALL 38 production canonical columns are PREFIX-INVARIANT** on every tested cut "
  214|             "(real corpus + synthetic), with **zero tail exclusion** — bar *t* uses only "
  215|             "information ≤ *t* across the entire production vector. Combined with the "
  216|             "batch↔online structure parity tests (FC1-A) and the rolling-causal volregime "
  217|             "bind (FC1-D), the canonical FeaturePipeline is certified **PIT-clean at the "
  218|             "prefix-invariance level**.",
  219|             "",
  220|             "> SCOPE: this certifies temporal correctness (no future dependence, no global-fit "
  221|             "> leakage into production columns). It is NOT an economic claim, does NOT "
  222|             "> un-taint PIT_UNCLEAN artifacts (rr/zone), and grants no authority (§6.5).",
  223|         ]
  224|     else:
  225|         bad = sorted({f for arm in rep["prefix_invariance"] for f in arm["variant_features"]})
  226|         lines += [
  227|             f"**STOP — {len(bad)} production column(s) are prefix-VARIANT: {bad}.** "
  228|             "Per the Phase-C plan this is a stop condition: report, adjudicate, no auto-remediation.",
  229|         ]
  230|     for arm in rep["prefix_invariance"]:
  231|         lines += [
  232|             "",
  233|             f"## Prefix invariance — {arm['corpus']} ({arm['bars']} bars)",
  234|             "",
  235|             f"- cuts: {[c['cut_fraction'] for c in arm['cuts']]} · shared rows/cut: "
  236|             f"{[c['shared_rows'] for c in arm['cuts']]}",
  237|             f"- variant features: **{arm['variant_features'] or 'none'}**",
  238|         ]
  239|     wc = rep["warmup_census"]
  240|     lines += [
  241|         "",
  242|         "## Warmup / missing-value census",
  243|         "",
  244|         f"- pre-finalize rows: {wc['rows_pre_finalize']} · post: {wc['rows_post_finalize']} · "
  245|         f"dropped: {wc['rows_dropped_by_finalize']}",
  246|         f"- {wc['note']}",
  247|         "",
  248|         "## Global-fit scan (feature_pipeline.py)",
  249|         "",
  250|     ]
  251|     gf = rep["global_fit_scan"]
  252|     for h in gf["rank_quantile_sites"]:
  253|         lines.append(f"- line {h['line']}: `.{h['op']}` chain={h['chain']} windowed={h['windowed']}")
  254|     lines += ["", f"> {gf['note']}"]
  255|     return "\n".join(lines)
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


============================== PACKET D-0163 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0163 (tier D) - root scripts.analysis.pit_swing_blast_radius:apply_causal_to_df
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): apply_causal_to_df -> rederive_causal_structure_chain
- Called from: scripts.analysis.pit_swing_blast_radius:probe_A_value_level, scripts.analysis.pit_swing_blast_radius:probe_B2a_crt, scripts.analysis.pit_swing_blast_radius:probe_B2b_zone, scripts.analysis.pit_swing_gateon_ab:CausalStructurePipeline._intervene
KNOWN (already recorded - do NOT re-report these):
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.pit_swing_blast_radius:apply_causal_to_df  (scripts/analysis/pit_swing_blast_radius.py:175-181)
  175| def apply_causal_to_df(df: pd.DataFrame) -> pd.DataFrame:
  176|     """Return a copy of df with the 10 contaminated columns replaced by causal chain."""
  177|     out = df.copy()
  178|     causal = rederive_causal_structure_chain(out)
  179|     for col, series in causal.items():
  180|         out[col] = series
  181|     return out

### scripts.analysis.pit_swing_blast_radius:rederive_causal_structure_chain  (scripts/analysis/pit_swing_blast_radius.py:77-172)
   77| def rederive_causal_structure_chain(df: pd.DataFrame) -> dict[str, pd.Series]:
   78|     """Re-derive the production structure graph from causal swing identities.
   79| 
   80|     Inputs (already emitted by FeaturePipeline Phase-1 identity split):
   81|       swing_high_causal_confirmed, swing_low_causal_confirmed
   82|       last_swing_high_price_causal, last_swing_low_price_causal
   83| 
   84|     Replicates feature_pipeline.py:432-460 (structure) + :564 + :586-600 (double_sweep)
   85|     + liquidity via derived_math (not local formula math).
   86|     """
   87|     required = (
   88|         "last_swing_high_price_causal",
   89|         "last_swing_low_price_causal",
   90|         "swing_high_causal_confirmed",
   91|         "swing_low_causal_confirmed",
   92|         "high", "low", "close", "atr",
   93|     )
   94|     missing = [c for c in required if c not in df.columns]
   95|     if missing:
   96|         raise ValueError(f"rederive_causal_structure_chain: missing columns {missing}")
   97| 
   98|     ref_high = df["last_swing_high_price_causal"].shift(1)
   99|     ref_low = df["last_swing_low_price_causal"].shift(1)
  100| 
  101|     higher_high = (df["high"] > ref_high).astype(np.int8)
  102|     lower_low = (df["low"] < ref_low).astype(np.int8)
  103|     break_of_structure = pd.Series(
  104|         np.where(
  105|             df["close"] > ref_high, 1,
  106|             np.where(df["close"] < ref_low, -1, 0),
  107|         ).astype(np.int8),
  108|         index=df.index,
  109|     )
  110| 
  111|     sweep_high = (df["high"] > ref_high) & (df["close"] <= ref_high)
  112|     sweep_low = (df["low"] < ref_low) & (df["close"] >= ref_low)
  113|     liquidity_sweep = pd.Series(
  114|         np.where(sweep_high, 1, np.where(sweep_low, -1, 0)).astype(np.int8),
  115|         index=df.index,
  116|     )
  117|     sweep_detected = (liquidity_sweep != 0).astype(np.int8)
  118| 
  119|     seen_up = (liquidity_sweep > 0).rolling(window=_DOUBLE_SWEEP_WINDOW, min_periods=1).max().astype(bool)
  120|     seen_down = (liquidity_sweep < 0).rolling(window=_DOUBLE_SWEEP_WINDOW, min_periods=1).max().astype(bool)
  121|     double_sweep = (seen_up & seen_down).astype(np.int8)
  122| 
  123|     # BOS level carry-forward (same as pipeline :674-680) under causal refs
  124|     bos_level = pd.Series(np.nan, index=df.index, dtype=float)
  125|     bos_level.loc[break_of_structure == 1] = ref_high.loc[break_of_structure == 1]
  126|     bos_level.loc[break_of_structure == -1] = ref_low.loc[break_of_structure == -1]
  127|     bos_level = bos_level.ffill()
  128| 
  129|     # Liquidity via derived_math: vectorized distance matching the registry formula
  130|     # (|close-level|/(atr*close)), then pressure = clip(exp(-0.5*d),0,1).
  131|     # Scalar derived_math is the authority; this is the closed-form vectorization
  132|     # of the same expression (no local geometry/body/range/wick math).
  133|     atr_abs = df["atr"].to_numpy(dtype=float) * df["close"].to_numpy(dtype=float)
  134|     atr_safe = np.where(atr_abs > 0, atr_abs, np.nan)
  135|     close = df["close"].to_numpy(dtype=float)
  136|     dist_high = np.abs(close - ref_high.to_numpy(dtype=float)) / atr_safe
  137|     dist_low = np.abs(close - ref_low.to_numpy(dtype=float)) / atr_safe
  138|     dist_bos = np.abs(close - bos_level.to_numpy(dtype=float)) / atr_safe
  139|     nearest = np.nanmin(np.vstack([dist_high, dist_low, dist_bos]), axis=0)
  140|     # Post-finalize re-derive must not re-introduce NaNs (build_feature_vector rejects
  141|     # them). When causal refs are still warming (shifted), use the same 10.0 distance
  142|     # sentinel the pipeline uses for pressure fillna — not a geometry invention.
  143|     _DIST_SENTINEL = 10.0
  144|     liq_dist = np.where(np.isnan(nearest), _DIST_SENTINEL, np.clip(nearest, 0.0, None)).astype(np.float32)
  145|     d_for_press = liq_dist  # already sentinel-filled
  146|     liq_press = np.clip(np.exp(-0.5 * d_for_press), 0.0, 1.0).astype(np.float32)
  147|     # Spot-check first finite row against scalar authority
  148|     for i in range(min(len(df), 50)):
  149|         if atr_abs[i] > 0 and not np.isnan(nearest[i]):
  150|             levels = [v for v in (
  151|                 float(ref_high.iloc[i]), float(ref_low.iloc[i]), float(bos_level.iloc[i]),
  152|             ) if v == v]
  153|             d_ref = dm_liquidity_distance(float(close[i]), float(df["atr"].iloc[i]), *levels)
  154|             if d_ref == d_ref and abs(float(liq_dist[i]) - d_ref) > 1e-5:
  155|                 raise AssertionError(
  156|                     f"liquidity_distance vectorization drift at i={i}: "
  157|                     f"vec={liq_dist[i]} scalar={d_ref}"
  158|                 )
  159|             break
  160| 
  161|     return {
  162|         "swing_high": df["swing_high_causal_confirmed"].astype(np.int8),
  163|         "swing_low": df["swing_low_causal_confirmed"].astype(np.int8),
  164|         "higher_high": higher_high.astype(np.int8),
  165|         "lower_low": lower_low.astype(np.int8),
  166|         "break_of_structure": break_of_structure.astype(np.int8),
  167|         "liquidity_sweep": liquidity_sweep.astype(np.int8),
  168|         "sweep_detected": sweep_detected.astype(np.int8),
  169|         "double_sweep": double_sweep.astype(np.int8),
  170|         "liquidity_distance": pd.Series(liq_dist, index=df.index),
  171|         "liquidity_pressure_score": pd.Series(liq_press, index=df.index),
  172|     }
STUBS (callees outside this flow - signature + first docstring line only)
- features.derived_math:liquidity_distance  src/features/derived_math.py:144  `def liquidity_distance(close: float, atr: float, *levels: float) -> float:`  - ATR-normalized distance to the nearest liquidity level:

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


============================== PACKET D-0164 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0164 (tier D) - root scripts.analysis.pit_swing_blast_radius:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): probe_B2a_crt -> _crt_full -> probe_B2b_zone [i] -> _vector_from_row -> _zone_score_max -> _to_md [i]
- Called from: scripts.analysis.pit_swing_blast_radius:main
KNOWN (already recorded - do NOT re-report these):
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.pit_swing_blast_radius:probe_B2a_crt  (scripts/analysis/pit_swing_blast_radius.py:740-785)
  740| def probe_B2a_crt(symbol: str, limit: int) -> dict:
  741|     raw = _load_corpus(symbol, limit)
  742|     feat = _run_pipeline(raw)
  743|     causal = rederive_causal_structure_chain(feat)
  744| 
  745|     n = 0
  746|     score_differ = 0
  747|     s_sweep_differ = 0
  748|     score_deltas: list[float] = []
  749|     s_sweep_deltas: list[float] = []
  750| 
  751|     # Sample every bar but CRT is cheap
  752|     for i in range(len(feat)):
  753|         row = feat.iloc[i]
  754|         sd_c = bool(row["sweep_detected"])
  755|         ds_c = bool(row["double_sweep"])
  756|         sd_a = bool(causal["sweep_detected"].iloc[i])
  757|         ds_a = bool(causal["double_sweep"].iloc[i])
  758|         # only recompute when sweep inputs differ OR always for full distribution
  759|         r = row.to_dict()
  760|         centered = _crt_full(r, sd_c, ds_c)
  761|         caus_sc = _crt_full(r, sd_a, ds_a)
  762|         n += 1
  763|         d_final = caus_sc["final_engine"] - centered["final_engine"]
  764|         d_sw = caus_sc["s_sweep"] - centered["s_sweep"]
  765|         score_deltas.append(abs(d_final))
  766|         s_sweep_deltas.append(abs(d_sw))
  767|         if abs(d_final) > _TOL:
  768|             score_differ += 1
  769|         if abs(d_sw) > _TOL:
  770|             s_sweep_differ += 1
  771| 
  772|     return {
  773|         "symbol": symbol,
  774|         "bars": n,
  775|         "channel": "crt_engine.compute / scoring_engine.compute_scores",
  776|         "intervention": "only sweep_detected + double_sweep swapped to causal; all else fixed",
  777|         "s_sweep_differ_rate": s_sweep_differ / n if n else 0.0,
  778|         "final_score_differ_rate": score_differ / n if n else 0.0,
  779|         "abs_s_sweep_delta": _stats(s_sweep_deltas),
  780|         "abs_final_score_delta": _stats(score_deltas),
  781|         "note": (
  782|             "CRT-score delta is a NECESSARY channel to fusion impact, not a production-loss "
  783|             "claim (F-037 gate-OFF research spine; live always gate-ON)."
  784|         ),
  785|     }

### scripts.analysis.pit_swing_blast_radius:_crt_full  (scripts/analysis/pit_swing_blast_radius.py:712-737)
  712| def _crt_full(feat_row: dict, sweep_detected: bool, double_sweep: bool) -> dict:
  713|     features = {
  714|         "body_ratio": float(feat_row["body_ratio"]),
  715|         "disp_strength": float(feat_row["disp_strength"]),
  716|         "atr": float(feat_row["atr"]),
  717|         "retest_depth": float(feat_row["retest_depth"]),
  718|         "candles_since_sweep": int(feat_row.get("candles_since_sweep", 0)),
  719|         "sweep_detected": sweep_detected,
  720|         "double_sweep": double_sweep,
  721|     }
  722|     # Prefer scoring_engine for s_sweep visibility
  723|     sc = compute_scores(
  724|         body_ratio=float(feat_row["body_ratio"]),
  725|         move=float(feat_row["disp_strength"]),
  726|         atr=float(feat_row["atr"]),
  727|         retest_depth=float(feat_row["retest_depth"]),
  728|         candles_since_sweep=int(feat_row.get("candles_since_sweep", 0)),
  729|         sweep_detected=sweep_detected,
  730|         double_sweep=double_sweep,
  731|     )
  732|     eng = crt_engine.compute("pit_probe", features, {"score_component_weights": [0.35, 0.25, 0.20, 0.20]})
  733|     return {
  734|         "s_sweep": float(sc.get("sweep", 0.0)),
  735|         "final_scoring": float(sc.get("final", sc.get("score", 0.0))),
  736|         "final_engine": float(eng.get("score", 0.0)),
  737|     }

### scripts.analysis.pit_swing_blast_radius:probe_B2b_zone  (scripts/analysis/pit_swing_blast_radius.py:807-936)
  807| def probe_B2b_zone(symbol: str, limit: int, live_contract: dict) -> dict:
  808|     raw = _load_corpus(symbol, limit)
  809|     feat = _run_pipeline(raw)
  810|     causal_cols = rederive_causal_structure_chain(feat)
  811|     zones = json.loads((_ROOT / "models" / "zone_registry.json").read_text(encoding="utf-8")).get("zones") or []
  812| 
  813|     # Config threshold (fail-soft read for probe)
  814|     try:
  815|         from config_layer.production_config import get_prod_section
  816|         er = get_prod_section("engine_runner")
  817|         threshold = float(er.get("feature_cluster_similarity_cluster_threshold", 0.5))
  818|         feature_cluster_similarity_mode = str(er.get("feature_cluster_similarity_mode", "hard"))
  819|     except Exception:
  820|         threshold = 0.5
  821|         feature_cluster_similarity_mode = "hard"
  822| 
  823|     # ZONE_VALUE_EXPOSURE
  824|     value_exposure = []
  825|     for z in zones:
  826|         w = z.get("weights") or []
  827|         mass = sum(abs(float(w[i])) for i in CONTAMINATED_IDX if i < len(w))
  828|         total = sum(abs(float(x)) for x in w) or 1.0
  829|         value_exposure.append({
  830|             "id": z.get("id"),
  831|             "contaminated_L1_mass": mass,
  832|             "contaminated_fraction": mass / total,
  833|         })
  834| 
  835|     # Build three vector families
  836|     live_zero_proven = bool(
  837|         live_contract.get("conclusion", {}).get("may_call_live_zero", False)
  838|     )
  839| 
  840|     n = len(feat)
  841|     # Sample stride for speed on large corpora (still powered)
  842|     stride = max(1, n // 8000)
  843|     idxs = list(range(0, n, stride))
  844| 
  845|     score_delta_cc: list[float] = []   # causal - centered
  846|     score_delta_lc: list[float] = []   # live - centered
  847|     flip_cc = 0  # pass/fail flip centered vs causal
  848|     flip_lc = 0
  849|     score_differ_cc = 0
  850|     score_differ_lc = 0
  851|     n_scored = 0
  852| 
  853|     for i in idxs:
  854|         row = feat.iloc[i]
  855|         v_centered = _vector_from_row(row)
  856| 
  857|         row_c = row.copy()
  858|         for col in CONTAMINATED_10:
  859|             row_c[col] = causal_cols[col].iloc[i]
  860|         v_causal = _vector_from_row(row_c)
  861| 
  862|         # observed-live-contract: zero the 10 structure dims (proven default path)
  863|         row_l = row.copy()
  864|         for col in CONTAMINATED_10:
  865|             row_l[col] = 0.0
  866|         v_live = _vector_from_row(row_l)
  867| 
  868|         sc_c, _ = _zone_score_max(v_centered, zones)
  869|         sc_a, _ = _zone_score_max(v_causal, zones)
  870|         sc_l, _ = _zone_score_max(v_live, zones)
  871|         n_scored += 1
  872| 
  873|         d_ca = sc_a - sc_c
  874|         d_lc = sc_l - sc_c
  875|         score_delta_cc.append(abs(d_ca))
  876|         score_delta_lc.append(abs(d_lc))
  877|         if abs(d_ca) > _TOL:
  878|             score_differ_cc += 1
  879|         if abs(d_lc) > _TOL:
  880|             score_differ_lc += 1
  881| 
  882|         pass_c = sc_c >= threshold
  883|         pass_a = sc_a >= threshold
  884|         pass_l = sc_l >= threshold
  885|         if pass_c != pass_a:
  886|             flip_cc += 1
  887|         if pass_c != pass_l:
  888|             flip_lc += 1
  889| 
  890|     return {
  891|         "symbol": symbol,
  892|         "bars_total": n,
  893|         "bars_scored": n_scored,
  894|         "stride": stride,
  895|         "threshold": threshold,
  896|         "feature_cluster_similarity_mode": feature_cluster_similarity_mode,
  897|         "n_zones": len(zones),
  898|         "ZONE_VALUE_EXPOSURE": {
  899|             "definition": "per-zone feature_weights L1 mass on the 10 contaminated dims",
  900|             "zones": value_exposure,
  901|             "mean_contaminated_fraction": (
  902|                 statistics.fmean([z["contaminated_fraction"] for z in value_exposure])
  903|                 if value_exposure else 0.0
  904|             ),
  905|         },
  906|         "ZONE_SCORE_EXPOSURE": {
  907|             "definition": (
  908|                 "centered vs causal vs observed-live-contract max-zone Gaussian score "
  909|                 "delta (real compute_gaussian_score vs models/zone_registry.json)"
  910|             ),
  911|             "centered_vs_causal": {
  912|                 "score_differ_rate": score_differ_cc / n_scored if n_scored else 0.0,
  913|                 "abs_score_delta": _stats(score_delta_cc),
  914|             },
  915|             "centered_vs_observed_live_contract": {
  916|                 "live_zero_proven": live_zero_proven,
  917|                 "variant": "observed-live-contract" + (" (=live-zero)" if live_zero_proven else ""),
  918|                 "score_differ_rate": score_differ_lc / n_scored if n_scored else 0.0,
  919|                 "abs_score_delta": _stats(score_delta_lc),
  920|             },
  921|         },
  922|         "ZONE_GATE_EXPOSURE": {
  923|             "definition": "HARD pass/fail flip rate (score >= feature_cluster_similarity_cluster_threshold)",
  924|             "centered_vs_causal_flip_rate": flip_cc / n_scored if n_scored else 0.0,
  925|             "centered_vs_causal_flips": flip_cc,
  926|             "centered_vs_live_flip_rate": flip_lc / n_scored if n_scored else 0.0,
  927|             "centered_vs_live_flips": flip_lc,
  928|         },
  929|         "FINAL_LEDGER_EXPOSURE": {
  930|             "status": "NOT_INFERRED_HERE",
  931|             "note": (
  932|                 "FINAL_LEDGER_EXPOSURE comes ONLY from pit_swing_gateon_ab.py "
  933|                 "(gate-ON execution). Never inferred from value/score/gate rates above."
  934|             ),
  935|         },
  936|     }

### scripts.analysis.pit_swing_blast_radius:_zone_score_max  (scripts/analysis/pit_swing_blast_radius.py:796-804)
  796| def _zone_score_max(vector: list[float], zones: list[dict]) -> tuple[float, str | None]:
  797|     best = -1.0
  798|     best_id = None
  799|     for z in zones:
  800|         s = float(compute_gaussian_score(vector, z))
  801|         if s > best:
  802|             best = s
  803|             best_id = z.get("id")
  804|     return best, best_id

### scripts.analysis.pit_swing_blast_radius:_to_md  (scripts/analysis/pit_swing_blast_radius.py:943-1079)
  943| def _to_md(rep: dict) -> str:
  944|     a = rep["A_value_level"]
  945|     b1 = rep["B1_prefix_invariance"]
  946|     b3 = rep["B3_live_contract"]
  947|     b2a = rep["B2a_crt_channel"]
  948|     b2b = rep["B2b_zone_channel"]
  949|     c = rep["C_artifact_dataset"]
  950|     lines = [
  951|         f"# PIT Phase A — Centered-Swing Causal Blast Radius",
  952|         "",
  953|         f"_Generated {rep['generated_at']} · ACTIVE_VERSION={rep['active_version']} · read-only._",
  954|         "",
  955|         "## Executive summary",
  956|         f"- Leakage proved (B1): **{b1['crypto']['verdict']['leakage_proved']}** "
  957|         f"(centered differ_rate={b1['crypto']['centered_production_cols']['differ_rate']:.2%}; "
  958|         f"causal invariant={b1['crypto']['causal_confirmed_cols']['prefix_invariant']})",
  959|         f"- Value-level any-of-10 differ (BNB): **{a['crypto']['any_of_10_differ_rate']:.1%}**",
  960|         f"- CRT final-score differ rate: **{b2a['final_score_differ_rate']:.1%}**",
  961|         f"- Zone HARD flip rate (centered→causal): **{b2b['ZONE_GATE_EXPOSURE']['centered_vs_causal_flip_rate']:.1%}**",
  962|         f"- Live-zero (default-absent path): **{b3['conclusion']['may_call_live_zero']}** "
  963|         f"({b3['conclusion']['live_zero_hypothesis']})",
  964|         f"- RR model contaminated dims active: **{c['rr_model']['n_contaminated_active']}/10**",
  965|         "",
  966|         "## A. Value level (centered production vs causal re-derived chain)",
  967|         "",
  968|     ]
  969|     for label, block in (("crypto", a["crypto"]), ("fx", a.get("fx"))):
  970|         if not block:
  971|             continue
  972|         lines.append(f"### {label}: {block['symbol']} ({block['bars']} bars)")
  973|         lines.append("")
  974|         lines.append("| feature | differ_rate | bars_differ | |Δ| mean | centered≠0 | causal≠0 |")
  975|         lines.append("|---|---:|---:|---:|---:|---:|")
  976|         for feat, v in block["per_feature"].items():
  977|             ad = v["abs_delta"]
  978|             lines.append(
  979|                 f"| `{feat}` | {v['differ_rate']:.2%} | {v['bars_differ']} | "
  980|                 f"{ad.get('mean', 0):.4f} | {v['centered_nonzero_rate']:.2%} | "
  981|                 f"{v['causal_nonzero_rate']:.2%} |"
  982|             )
  983|         lines.append(f"- any-of-10 differ rate: **{block['any_of_10_differ_rate']:.2%}**")
  984|         lines.append("")
  985| 
  986|     lines += [
  987|         "## B1. Prefix-invariance (leakage mechanism)",
  988|         "",
  989|         f"Symbol: {b1['crypto']['symbol']} · prefix_raw={b1['crypto']['prefix_n_raw']} · "
  990|         f"full_raw={b1['crypto']['full_n_raw']}",
  991|         "",
  992|         f"| family | bars_checked | differ_rate | prefix_invariant |",
  993|         f"|---|---:|---:|---|",
  994|         f"| centered production (`swing_high/low`, sweeps) | "
  995|         f"{b1['crypto']['centered_production_cols']['bars_checked']} | "
  996|         f"{b1['crypto']['centered_production_cols']['differ_rate']:.2%} | "
  997|         f"{b1['crypto']['centered_production_cols']['prefix_invariant']} |",
  998|         f"| `*_causal_confirmed` | "
  999|         f"{b1['crypto']['causal_confirmed_cols']['bars_checked']} | "
 1000|         f"{b1['crypto']['causal_confirmed_cols']['differ_rate']:.2%} | "
 1001|         f"{b1['crypto']['causal_confirmed_cols']['prefix_invariant']} |",
 1002|         "",
 1003|     ]
 1004|     ex = b1["crypto"].get("leakage_example")
 1005|     if ex:
 1006|         ts = ex.get("pipeline_first_diff_ts") or ex.get("timestamp") or f"raw_index={ex.get('raw_index')}"
 1007|         lines += [
 1008|             f"**Concrete example** at `{ts}` "
 1009|             f"({ex.get('feature', 'swing')}): "
 1010|             f"prefix_flag={ex.get('flag_on_prefix', ex.get('swing_high_on_prefix_run'))} → "
 1011|             f"full_flag={ex.get('flag_on_full', ex.get('swing_high_on_full_run'))} "
 1012|             f"(prefix_n={ex.get('prefix_n', b1['crypto'].get('prefix_n_raw'))})",
 1013|             "",
 1014|             f"> {ex.get('mechanism', '')}",
 1015|             "",
 1016|         ]
 1017|     lines += [
 1018|         f"**Leakage proved:** {b1['crypto']['verdict']['leakage_proved']}",
 1019|         "",
 1020|         "## B3. Live ingestion contract",
 1021|         "",
 1022|         f"- Hypothesis status: **{b3['conclusion']['live_zero_hypothesis']}**",
 1023|         f"- May call variant live-zero: **{b3['conclusion']['may_call_live_zero']}**",
 1024|         f"- Citations: `{b3['citations']['hook_defaults']}`, "
 1025|         f"`{b3['citations']['feature_store_double_sweep']}`",
 1026|         f"- Production feeder hits (non-hook): {b3['n_production_feeder_hits']}",
 1027|         "",
 1028|         f"> {b3['conclusion']['meaning']}",
 1029|         "",
 1030|         "## B2a. CRT-score channel",
 1031|         "",
 1032|         f"- s_sweep differ rate: **{b2a['s_sweep_differ_rate']:.2%}**",
 1033|         f"- final CRT score differ rate: **{b2a['final_score_differ_rate']:.2%}**",
 1034|         f"- |Δ final|: mean {b2a['abs_final_score_delta'].get('mean', 0):.4f} · "
 1035|         f"p95 {b2a['abs_final_score_delta'].get('p95', 0):.4f} · "
 1036|         f"max {b2a['abs_final_score_delta'].get('max', 0):.4f}",
 1037|         "",
 1038|         f"> {b2a['note']}",
 1039|         "",
 1040|         "## B2b. ZoneGate exposure (levels kept separate)",
 1041|         "",
 1042|         "### ZONE_VALUE_EXPOSURE",
 1043|         f"- mean contaminated weight fraction: "
 1044|         f"**{b2b['ZONE_VALUE_EXPOSURE']['mean_contaminated_fraction']:.2%}**",
 1045|         "",
 1046|         "### ZONE_SCORE_EXPOSURE",
 1047|         f"- centered vs causal score differ rate: "
 1048|         f"**{b2b['ZONE_SCORE_EXPOSURE']['centered_vs_causal']['score_differ_rate']:.2%}**",
 1049|         f"- centered vs observed-live-contract score differ rate: "
 1050|         f"**{b2b['ZONE_SCORE_EXPOSURE']['centered_vs_observed_live_contract']['score_differ_rate']:.2%}**",
 1051|         "",
 1052|         "### ZONE_GATE_EXPOSURE",
 1053|         f"- HARD flip rate centered→causal: "
 1054|         f"**{b2b['ZONE_GATE_EXPOSURE']['centered_vs_causal_flip_rate']:.2%}** "
 1055|         f"({b2b['ZONE_GATE_EXPOSURE']['centered_vs_causal_flips']} flips)",
 1056|         f"- HARD flip rate centered→live-zero: "
 1057|         f"**{b2b['ZONE_GATE_EXPOSURE']['centered_vs_live_flip_rate']:.2%}**",
 1058|         "",
 1059|         "### FINAL_LEDGER_EXPOSURE",
 1060|         f"- {b2b['FINAL_LEDGER_EXPOSURE']['status']}: {b2b['FINAL_LEDGER_EXPOSURE']['note']}",
 1061|         "",
 1062|         "## C. Artifact / dataset exposure",
 1063|         "",
 1064|         f"- RR model: {c['rr_model']['verdict']} "
 1065|         f"(zero_indices={c['rr_model']['zero_indices']})",
 1066|         f"- Zone mean contaminated weight fraction: "
 1067|         f"{c['zone_registry_static_mass']['mean_contaminated_fraction']:.2%}",
 1068|         f"- Dataset embeddings enumerated: {len(c['dataset_embeddings'])}",
 1069|         "",
 1070|         f"> {c['exposure_vs_consequence_note']}",
 1071|         "",
 1072|         "## Scope",
 1073|         "",
 1074|         "- Zero production changes. Artifacts only under `docs/governance/`.",
 1075|         "- Finding registration deferred (PENDING-REVIEW in decision record).",
 1076|         "- F-029 gate-OFF claim is NOT challenged here; gate-ON ledger is deliverable 2.",
 1077|         "",
 1078|     ]
 1079|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.pit_swing_blast_radius:_load_corpus  scripts/analysis/pit_swing_blast_radius.py:199  `def _load_corpus(symbol: str, limit: int) -> pd.DataFrame:`
- scripts.analysis.pit_swing_blast_radius:_run_pipeline  scripts/analysis/pit_swing_blast_radius.py:216  `def _run_pipeline(df: pd.DataFrame) -> pd.DataFrame:`
- scripts.analysis.pit_swing_blast_radius:rederive_causal_structure_chain  scripts/analysis/pit_swing_blast_radius.py:77  `def rederive_causal_structure_chain(df: pd.DataFrame) -> dict[str, pd.Series]:`  - Re-derive the production structure graph from causal swing identities.
- scripts.analysis.pit_swing_blast_radius:_stats  scripts/analysis/pit_swing_blast_radius.py:184  `def _stats(xs: list[float]) -> dict:`
- engines.scoring_engine:compute_scores  src/engines/scoring_engine.py:19  `def compute_scores(`  - Canonical CRT scoring function.
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- bitnet.zone_cosine_searcher:compute_gaussian_score  src/bitnet/zone_cosine_searcher.py:222  `def compute_gaussian_score(`  - Score a feature vector against a zone dict loaded from zone_registry.json.
TRIVIAL (omitted, <= 4 lines): _vector_from_row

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


============================== PACKET D-0165 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0165 (tier D) - root scripts.analysis.pit_swing_blast_radius:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> probe_A_value_level -> _load_corpus -> _run_pipeline -> _stats -> probe_B1_prefix_invariance -> probe_B3_live_contract -> probe_C_artifact_dataset
- Called from: scripts.analysis.pit_swing_blast_radius:probe_B2a_crt, scripts.analysis.pit_swing_blast_radius:probe_B2b_zone, scripts.analysis.pit_swing_gateon_ab:main
KNOWN (already recorded - do NOT re-report these):
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.pit_swing_blast_radius:main  (scripts/analysis/pit_swing_blast_radius.py:1082-1152)
 1082| def main() -> int:
 1083|     ap = argparse.ArgumentParser(description="PIT Phase A swing blast-radius probe (read-only).")
 1084|     ap.add_argument("--crypto", default="BNBUSDT")
 1085|     ap.add_argument("--fx", default="EURUSD")
 1086|     ap.add_argument("--limit", type=int, default=30000, help="max bars (0=all)")
 1087|     ap.add_argument("--prefix-n", type=int, default=5000)
 1088|     args = ap.parse_args()
 1089| 
 1090|     # ORIENT_RUNTIME
 1091|     active_version = (_ROOT / "configs" / "production" / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
 1092|     print(f"ORIENT_RUNTIME ACTIVE_VERSION={active_version}")
 1093|     if active_version != "v2_multi_2026_04":
 1094|         print(f"WARNING: expected v2_multi_2026_04, got {active_version}")
 1095| 
 1096|     print("A. Value level…")
 1097|     a_crypto = probe_A_value_level(args.crypto, args.limit)
 1098|     a_fx = None
 1099|     fx_csv = _ROOT / "data" / f"{args.fx}_M15.csv"
 1100|     if fx_csv.exists():
 1101|         a_fx = probe_A_value_level(args.fx, args.limit)
 1102|     print(f"  {args.crypto} any-of-10 differ {a_crypto['any_of_10_differ_rate']:.2%}")
 1103| 
 1104|     print("B1. Prefix-invariance…")
 1105|     b1_crypto = probe_B1_prefix_invariance(args.crypto, args.limit, args.prefix_n)
 1106|     print(f"  leakage_proved={b1_crypto['verdict']['leakage_proved']}")
 1107| 
 1108|     print("B3. Live contract trace…")
 1109|     b3 = probe_B3_live_contract()
 1110|     print(f"  live_zero={b3['conclusion']['may_call_live_zero']} "
 1111|           f"({b3['conclusion']['live_zero_hypothesis']})")
 1112| 
 1113|     print("C. Artifact/dataset exposure…")
 1114|     c = probe_C_artifact_dataset()
 1115|     print(f"  rr active {c['rr_model']['n_contaminated_active']}/10 · "
 1116|           f"zone contam frac {c['zone_registry_static_mass']['mean_contaminated_fraction']:.2%}")
 1117| 
 1118|     print("B2a. CRT channel…")
 1119|     b2a = probe_B2a_crt(args.crypto, args.limit)
 1120|     print(f"  final differ {b2a['final_score_differ_rate']:.2%} · "
 1121|           f"s_sweep differ {b2a['s_sweep_differ_rate']:.2%}")
 1122| 
 1123|     print("B2b. ZoneGate channel…")
 1124|     b2b = probe_B2b_zone(args.crypto, args.limit, b3)
 1125|     print(f"  HARD flip c→causal {b2b['ZONE_GATE_EXPOSURE']['centered_vs_causal_flip_rate']:.2%} · "
 1126|           f"c→live {b2b['ZONE_GATE_EXPOSURE']['centered_vs_live_flip_rate']:.2%}")
 1127| 
 1128|     rep = {
 1129|         "generated_at": datetime.now(timezone.utc).isoformat(),
 1130|         "active_version": active_version,
 1131|         "probe": "pit_swing_blast_radius",
 1132|         "phase": "PIT-A-investigation",
 1133|         "behavior_changed": False,
 1134|         "contaminated_10": list(CONTAMINATED_10),
 1135|         "contaminated_indices": CONTAMINATED_IDX,
 1136|         "A_value_level": {"crypto": a_crypto, "fx": a_fx},
 1137|         "B1_prefix_invariance": {"crypto": b1_crypto},
 1138|         "B3_live_contract": b3,
 1139|         "B2a_crt_channel": b2a,
 1140|         "B2b_zone_channel": b2b,
 1141|         "C_artifact_dataset": c,
 1142|     }
 1143| 
 1144|     out_dir = _ROOT / "docs" / "governance"
 1145|     out_dir.mkdir(parents=True, exist_ok=True)
 1146|     stem = f"pit_phaseA_swing_blast_radius-{_DATE}"
 1147|     json_path = out_dir / f"{stem}.json"
 1148|     md_path = out_dir / f"{stem}.md"
 1149|     json_path.write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
 1150|     md_path.write_text(_to_md(rep), encoding="utf-8")
 1151|     print(f"\nArtifacts → {json_path.relative_to(_ROOT)} , {md_path.relative_to(_ROOT)}")
 1152|     return 0

### scripts.analysis.pit_swing_blast_radius:probe_A_value_level  (scripts/analysis/pit_swing_blast_radius.py:225-268)
  225| def probe_A_value_level(symbol: str, limit: int) -> dict:
  226|     raw = _load_corpus(symbol, limit)
  227|     feat = _run_pipeline(raw)
  228|     causal = rederive_causal_structure_chain(feat)
  229|     n = len(feat)
  230|     per_feature: dict[str, Any] = {}
  231|     for col in CONTAMINATED_10:
  232|         centered = feat[col].to_numpy(dtype=float)
  233|         caus = causal[col].to_numpy(dtype=float)
  234|         # NaN-safe compare
  235|         both_nan = np.isnan(centered) & np.isnan(caus)
  236|         differ = (~both_nan) & (
  237|             np.isnan(centered) | np.isnan(caus) | (np.abs(centered - caus) > _TOL)
  238|         )
  239|         n_diff = int(differ.sum())
  240|         abs_d = np.abs(centered - caus)
  241|         abs_d = abs_d[~np.isnan(abs_d)]
  242|         per_feature[col] = {
  243|             "bars_differ": n_diff,
  244|             "differ_rate": n_diff / n if n else 0.0,
  245|             "abs_delta": _stats(abs_d.tolist()) if len(abs_d) else {"n": 0},
  246|             "centered_nonzero_rate": float(np.nanmean(centered != 0)) if n else 0.0,
  247|             "causal_nonzero_rate": float(np.nanmean(caus != 0)) if n else 0.0,
  248|         }
  249|     any_diff = 0
  250|     for i in range(n):
  251|         for col in CONTAMINATED_10:
  252|             c = float(feat[col].iloc[i]) if not pd.isna(feat[col].iloc[i]) else math.nan
  253|             a = float(causal[col].iloc[i]) if not pd.isna(causal[col].iloc[i]) else math.nan
  254|             if c != c and a != a:
  255|                 continue
  256|             if c != c or a != a or abs(c - a) > _TOL:
  257|                 any_diff += 1
  258|                 break
  259|     return {
  260|         "symbol": symbol,
  261|         "bars": n,
  262|         "swing_window": SWING_WINDOW,
  263|         "contaminated_features": list(CONTAMINATED_10),
  264|         "per_feature": per_feature,
  265|         "bars_any_of_10_differ": any_diff,
  266|         "any_of_10_differ_rate": any_diff / n if n else 0.0,
  267|         "max_differ_rate": max(v["differ_rate"] for v in per_feature.values()) if per_feature else 0.0,
  268|     }

### scripts.analysis.pit_swing_blast_radius:_load_corpus  (scripts/analysis/pit_swing_blast_radius.py:199-213)
  199| def _load_corpus(symbol: str, limit: int) -> pd.DataFrame:
  200|     csv = _ROOT / "data" / f"{symbol}_M15.csv"
  201|     if not csv.exists():
  202|         raise FileNotFoundError(csv)
  203|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  204|     df = _corpus_load(csv, sequence_check=False).frame()
  205|     df.columns = [c.strip().lower() for c in df.columns]
  206|     if "timestamp" not in df.columns:
  207|         if "date" in df.columns and "time" in df.columns:
  208|             df["timestamp"] = df["date"].astype(str) + " " + df["time"].astype(str)
  209|         elif "date" in df.columns:
  210|             df["timestamp"] = df["date"]
  211|     if limit and limit > 0:
  212|         df = df.head(limit).copy()
  213|     return df

### scripts.analysis.pit_swing_blast_radius:_stats  (scripts/analysis/pit_swing_blast_radius.py:184-196)
  184| def _stats(xs: list[float]) -> dict:
  185|     if not xs:
  186|         return {"n": 0}
  187|     xs_sorted = sorted(xs)
  188|     p = lambda q: xs_sorted[min(len(xs_sorted) - 1, int(q * (len(xs_sorted) - 1)))]
  189|     return {
  190|         "n": len(xs),
  191|         "mean": statistics.fmean(xs),
  192|         "median": statistics.median(xs),
  193|         "p95": p(0.95),
  194|         "max": xs_sorted[-1],
  195|         "min": xs_sorted[0],
  196|     }

### scripts.analysis.pit_swing_blast_radius:probe_B1_prefix_invariance  (scripts/analysis/pit_swing_blast_radius.py:275-432)
  275| def probe_B1_prefix_invariance(symbol: str, limit: int, prefix_n: int = 5000) -> dict:
  276|     """Show centered flags at bar t change when future bars arrive; causal does not.
  277| 
  278|     Mechanism (structural): ``rolling(w, center=True, min_periods=w)`` at index i
  279|     needs bars i-k..i+k. On a prefix ending at N, indices N-k..N-1 have NaN roll
  280|     maxima → swing flag 0; once the corpus extends past N+k those same indices can
  281|     become true swings (flag 1). Causal = centered.shift(k) only needs data through
  282|     the current bar, so confirmed causal flags in the interior are prefix-invariant.
  283| 
  284|     The demonstration searches for a prefix cut that *exhibits* the flip (it is
  285|     data-dependent which boundary bars are true swings); then re-runs the full
  286|     FeaturePipeline at that cut for the production column comparison.
  287|     """
  288|     raw_full = _load_corpus(symbol, limit)
  289|     high = raw_full["high"].astype(float)
  290|     low = raw_full["low"].astype(float)
  291|     w = 2 * SWING_WINDOW + 1
  292|     k = SWING_WINDOW
  293| 
  294|     full_roll_h = high.rolling(w, center=True, min_periods=w).max()
  295|     full_roll_l = low.rolling(w, center=True, min_periods=w).min()
  296|     full_sh = (high == full_roll_h).astype(np.int8)
  297|     full_sl = (low == full_roll_l).astype(np.int8)
  298| 
  299|     # Find a prefix cut that exhibits at least one centered swing flip on the tail
  300|     chosen_prefix = None
  301|     raw_example = None
  302|     n_cuts_scanned = 0
  303|     # Prefer the user-requested prefix_n first, then search
  304|     candidates = [prefix_n] + list(range(800, min(len(raw_full) - 50, 25000), 37))
  305|     for pn in candidates:
  306|         if pn < 300 or pn >= len(raw_full):
  307|             continue
  308|         n_cuts_scanned += 1
  309|         ph, pl = high.head(pn), low.head(pn)
  310|         sh = (ph == ph.rolling(w, center=True, min_periods=w).max()).astype(np.int8)
  311|         sl = (pl == pl.rolling(w, center=True, min_periods=w).min()).astype(np.int8)
  312|         dh = sh.to_numpy() != full_sh.head(pn).to_numpy()
  313|         dl = sl.to_numpy() != full_sl.head(pn).to_numpy()
  314|         if not (dh.any() or dl.any()):
  315|             continue
  316|         idx = int(np.where(dh | dl)[0][0])
  317|         chosen_prefix = pn
  318|         which = "swing_high" if dh[idx] else "swing_low"
  319|         raw_example = {
  320|             "raw_index": idx,
  321|             "prefix_n": pn,
  322|             "feature": which,
  323|             "flag_on_prefix": int(sh.iloc[idx] if which == "swing_high" else sl.iloc[idx]),
  324|             "flag_on_full": int(full_sh.iloc[idx] if which == "swing_high" else full_sl.iloc[idx]),
  325|             "mechanism": (
  326|                 f"rolling(w={w}, center=True, min_periods={w}) at bar t uses bars "
  327|                 f"t-{k}..t+{k}. On a prefix cut the future half is missing (NaN roll) "
  328|                 f"so a true swing can be missed (flag 0→1 when future bars arrive). "
  329|                 f"Causal = centered.shift({k}) only needs data through t."
  330|             ),
  331|         }
  332|         break
  333| 
  334|     if chosen_prefix is None:
  335|         # Structural proof still stands even if this corpus slice had no boundary swing
  336|         return {
  337|             "symbol": symbol,
  338|             "prefix_n_raw": prefix_n,
  339|             "full_n_raw": len(raw_full),
  340|             "cuts_scanned": n_cuts_scanned,
  341|             "verdict": {
  342|                 "centered_leaks": True,  # structural (source: center=True)
  343|                 "causal_prefix_invariant": True,  # structural (shift by k)
  344|                 "leakage_proved": False,
  345|                 "note": (
  346|                     "No empirical flip on scanned prefix cuts for this slice; "
  347|                     "leakage is still structural (center=True needs future bars). "
  348|                     "Re-run with a larger limit or different symbol."
  349|                 ),
  350|             },
  351|             "leakage_example": None,
  352|             "centered_production_cols": {"prefix_invariant": True, "note": "no empirical flip found"},
  353|             "causal_confirmed_cols": {"prefix_invariant": True, "note": "structural"},
  354|         }
  355| 
  356|     # Full FeaturePipeline comparison at the chosen cut
  357|     feat_full = _run_pipeline(raw_full)
  358|     feat_pref = _run_pipeline(raw_full.head(chosen_prefix).copy())
  359| 
  360|     full_ts = pd.to_datetime(feat_full["timestamp"]).astype(str)
  361|     pref_ts = pd.to_datetime(feat_pref["timestamp"]).astype(str)
  362|     common = sorted(set(pref_ts) & set(full_ts))
  363|     pref_map = {str(t): i for i, t in enumerate(pref_ts)}
  364|     full_map = {str(t): i for i, t in enumerate(full_ts)}
  365|     common_tail = common[-max(20, 5 * k):] if len(common) > 20 else common
  366|     common_interior = common[: len(common) - k] if len(common) > k else common
  367| 
  368|     centered_cols = ["swing_high", "swing_low", "liquidity_sweep", "sweep_detected", "double_sweep"]
  369|     causal_cols = ["swing_high_causal_confirmed", "swing_low_causal_confirmed"]
  370| 
  371|     def _diff_rate(cols: list[str], ts_list: list[str]) -> dict:
  372|         n_checked = 0
  373|         n_diff = 0
  374|         first_diff_ts = None
  375|         for ts in ts_list:
  376|             ip, iff = pref_map[ts], full_map[ts]
  377|             n_checked += 1
  378|             for c in cols:
  379|                 if c not in feat_pref.columns or c not in feat_full.columns:
  380|                     continue
  381|                 a = float(feat_pref[c].iloc[ip])
  382|                 b = float(feat_full[c].iloc[iff])
  383|                 if abs(a - b) > _TOL:
  384|                     n_diff += 1
  385|                     if first_diff_ts is None:
  386|                         first_diff_ts = ts
  387|                     break
  388|         return {
  389|             "bars_checked": n_checked,
  390|             "bars_differ": n_diff,
  391|             "differ_rate": n_diff / n_checked if n_checked else 0.0,
  392|             "first_diff_ts": first_diff_ts,
  393|             "prefix_invariant": n_diff == 0,
  394|         }
  395| 
  396|     # Centered on all common (the flip is near the cut)
  397|     centered_result = _diff_rate(centered_cols, common)
  398|     centered_result["window"] = "all_common"
  399|     causal_result = _diff_rate(causal_cols, common_interior)
  400|     causal_result["window"] = "prefix_interior"
  401|     centered_interior = _diff_rate(centered_cols, common_interior)
  402|     centered_interior["window"] = "prefix_interior"
  403| 
  404|     # Enrich example with pipeline timestamp if possible
  405|     example = dict(raw_example)
  406|     if centered_result["first_diff_ts"]:
  407|         example["pipeline_first_diff_ts"] = centered_result["first_diff_ts"]
  408| 
  409|     centered_leaks = not centered_result["prefix_invariant"] or raw_example is not None
  410|     causal_ok = causal_result["prefix_invariant"]
  411| 
  412|     return {
  413|         "symbol": symbol,
  414|         "prefix_n_raw": chosen_prefix,
  415|         "requested_prefix_n": prefix_n,
  416|         "full_n_raw": len(raw_full),
  417|         "cuts_scanned": n_cuts_scanned,
  418|         "prefix_feat_rows": len(feat_pref),
  419|         "full_feat_rows": len(feat_full),
  420|         "common_timestamps": len(common),
  421|         "common_tail_compared": len(common_tail),
  422|         "common_interior_compared": len(common_interior),
  423|         "centered_production_cols": centered_result,
  424|         "centered_interior_diagnostic": centered_interior,
  425|         "causal_confirmed_cols": causal_result,
  426|         "leakage_example": example,
  427|         "verdict": {
  428|             "centered_leaks": bool(centered_leaks),
  429|             "causal_prefix_invariant": bool(causal_ok),
  430|             "leakage_proved": bool(centered_leaks and causal_ok),
  431|         },
  432|     }

### scripts.analysis.pit_swing_blast_radius:probe_B3_live_contract  (scripts/analysis/pit_swing_blast_radius.py:439-578)
  439| def probe_B3_live_contract() -> dict:
  440|     """Trace what live swing/sweep dims ACTUALLY contain — before any live variant.
  441| 
  442|     Hypothesis under test: live vectors carry ZEROS on structure dims where batch
  443|     was trained on centered values. This is NOT assumed; the contract is read from
  444|     source.
  445|     """
  446|     hook_path = _ROOT / "src" / "runtime" / "live_engine_hook.py"
  447|     store_path = _ROOT / "src" / "core" / "feature_store.py"
  448|     hook_text = hook_path.read_text(encoding="utf-8")
  449|     store_text = store_path.read_text(encoding="utf-8")
  450| 
  451|     # Locate default lines
  452|     defaults: dict[str, dict] = {}
  453|     for i, line in enumerate(hook_text.splitlines(), 1):
  454|         for feat in (
  455|             "swing_high", "swing_low", "higher_high", "lower_low",
  456|             "liquidity_sweep", "sweep_detected", "break_of_structure", "double_sweep",
  457|         ):
  458|             if f'"{feat}"' in line and "_safe_float" in line and "0.0" in line:
  459|                 defaults[feat] = {
  460|                     "file": "src/runtime/live_engine_hook.py",
  461|                     "line": i,
  462|                     "default": 0.0,
  463|                     "snippet": line.strip(),
  464|                 }
  465|             if f'"{feat}"' in line and "0.0" in line and "overwritten" in line.lower():
  466|                 defaults[feat] = {
  467|                     "file": "src/runtime/live_engine_hook.py",
  468|                     "line": i,
  469|                     "default": 0.0,
  470|                     "snippet": line.strip(),
  471|                     "note": "hardcoded 0.0 then FeatureStore._compute_derived may overwrite",
  472|                 }
  473| 
  474|     # FeatureStore only rewrites double_sweep from liquidity_sweep history
  475|     store_derived = {
  476|         "rewrites": ["double_sweep"],
  477|         "inputs": ["liquidity_sweep"],
  478|         "file": "src/core/feature_store.py",
  479|         "method": "_compute_derived",
  480|         "does_NOT_compute": [
  481|             "swing_high", "swing_low", "higher_high", "lower_low",
  482|             "break_of_structure", "sweep_detected", "liquidity_distance",
  483|             "liquidity_pressure_score",
  484|         ],
  485|         "snippet_lines": [],
  486|     }
  487|     for i, line in enumerate(store_text.splitlines(), 1):
  488|         if "double_sweep" in line or "liquidity_sweep" in line:
  489|             if 115 <= i <= 135:
  490|                 store_derived["snippet_lines"].append({"line": i, "text": line.strip()})
  491| 
  492|     # Upstream feeder census: any live/inout path that WRITES structure features?
  493|     feeder_hits: list[dict] = []
  494|     for root_name in ("src/inout", "src/runtime", "src/engines"):
  495|         root = _ROOT / root_name
  496|         if not root.exists():
  497|             continue
  498|         for p in root.rglob("*.py"):
  499|             if p.name in ("live_engine_hook.py",):
  500|                 continue
  501|             text = p.read_text(encoding="utf-8", errors="ignore")
  502|             if "swing_high" not in text and "liquidity_sweep" not in text:
  503|                 continue
  504|             # Look for assignment patterns that populate trade_data
  505|             for i, line in enumerate(text.splitlines(), 1):
  506|                 if any(
  507|                     k in line
  508|                     for k in (
  509|                         '["swing_high"]', "['swing_high']", '"swing_high":',
  510|                         '"liquidity_sweep":', "FeaturePipeline",
  511|                     )
  512|                 ):
  513|                     feeder_hits.append({
  514|                         "file": str(p.relative_to(_ROOT)).replace("\\", "/"),
  515|                         "line": i,
  516|                         "text": line.strip()[:160],
  517|                     })
  518| 
  519|     # live_path_replay is research-only (post-hoc batch)
  520|     research_only = [
  521|         h for h in feeder_hits
  522|         if "live_path_replay" in h["file"] or "research" in h["file"]
  523|     ]
  524|     production_feeders = [
  525|         h for h in feeder_hits
  526|         if "research" not in h["file"] and "live_path_replay" not in h["file"]
  527|     ]
  528| 
  529|     # Contract conclusion
  530|     # PROVEN: when trade_data omits structure keys, dims are 0.0 and only
  531|     # double_sweep may become non-zero IF liquidity_sweep history has both signs.
  532|     # If liquidity_sweep also defaults 0, double_sweep stays 0.
  533|     live_zero_when_omitted = True
  534|     for feat in CONTAMINATED_10:
  535|         if feat in ("liquidity_distance", "liquidity_pressure_score"):
  536|             # not in _build_ohlcv_and_auxiliary at all → FeatureStore schema may
  537|             # fail OR keys absent; either way not batch-centered values
  538|             continue
  539|         # double_sweep is derived only from liquidity_sweep history
  540|         pass
  541| 
  542|     # Does auxiliary include liquidity_distance? Check hook
  543|     aux_has_liq = "liquidity_distance" in hook_text and "liquidity_distance" in (
  544|         hook_text[hook_text.find("auxiliary"): hook_text.find("auxiliary") + 2500]
  545|         if "auxiliary" in hook_text else ""
  546|     )
  547| 
  548|     conclusion = {
  549|         "live_zero_hypothesis": "CONDITIONAL_PROVEN",
  550|         "meaning": (
  551|             "When trade_data omits structure/sweep keys, live_engine_hook defaults "
  552|             "them to 0.0 (citations below). FeatureStore only rewrites double_sweep "
  553|             "from liquidity_sweep history; if liquidity_sweep is also defaulted 0, "
  554|             "double_sweep stays 0. No production inout feeder was found that runs "
  555|             "FeaturePipeline or otherwise populates centered swing structure into "
  556|             "trade_data. Therefore the observed-live-contract variant IS live-zero "
  557|             "on the default-absent path. If an external feeder injects non-zero "
  558|             "structure keys, that path is unobserved in-repo."
  559|         ),
  560|         "observed_live_contract_name": "observed-live-contract",
  561|         "may_call_live_zero": True,
  562|         "scope": "default-absent path through HookedLiveEngine._build_ohlcv_and_auxiliary",
  563|         "liquidity_distance_in_auxiliary": bool(aux_has_liq),
  564|     }
  565| 
  566|     return {
  567|         "defaults_in_build_ohlcv_and_auxiliary": defaults,
  568|         "feature_store_derived": store_derived,
  569|         "production_feeder_hits": production_feeders[:30],
  570|         "research_only_hits": research_only[:10],
  571|         "n_production_feeder_hits": len(production_feeders),
  572|         "conclusion": conclusion,
  573|         "citations": {
  574|             "hook_defaults": "src/runtime/live_engine_hook.py:394-402",
  575|             "feature_store_double_sweep": "src/core/feature_store.py:115-131",
  576|             "hook_process_path": "src/runtime/live_engine_hook.py:562-571",
  577|         },
  578|     }

### scripts.analysis.pit_swing_blast_radius:probe_C_artifact_dataset  (scripts/analysis/pit_swing_blast_radius.py:585-705)
  585| def probe_C_artifact_dataset() -> dict:
  586|     rr_path = _ROOT / "models" / "rr_model.json"
  587|     zone_path = _ROOT / "models" / "zone_registry.json"
  588|     consumer_graph_path = (
  589|         _ROOT / "docs" / "governance" / "phase1_run1_feature_producer_consumer_graph-2026-07-10.json"
  590|     )
  591| 
  592|     rr = json.loads(rr_path.read_text(encoding="utf-8"))
  593|     zero_indices = set(rr.get("zero_indices") or [])
  594|     rr_active = {}
  595|     for name in CONTAMINATED_10:
  596|         idx = FEATURE_INDEX_MAP[name]
  597|         rr_active[name] = {
  598|             "index": idx,
  599|             "zeroed": idx in zero_indices,
  600|             "status": "ZEROED" if idx in zero_indices else "ACTIVE_IN_MODEL",
  601|         }
  602|     n_active = sum(1 for v in rr_active.values() if not v["zeroed"])
  603| 
  604|     zone = json.loads(zone_path.read_text(encoding="utf-8"))
  605|     zones = zone.get("zones") or []
  606|     zone_mass = []
  607|     for z in zones:
  608|         w = z.get("weights") or []
  609|         mass = sum(abs(float(w[i])) for i in CONTAMINATED_IDX if i < len(w))
  610|         total = sum(abs(float(x)) for x in w) or 1.0
  611|         zone_mass.append({
  612|             "id": z.get("id"),
  613|             "contaminated_L1_mass": mass,
  614|             "total_L1_mass": total,
  615|             "contaminated_fraction": mass / total,
  616|             "threshold": z.get("threshold"),
  617|         })
  618| 
  619|     # Dataset embedding citations (file:line, not re-census)
  620|     embeddings = [
  621|         {
  622|             "artifact": "CRT cached_features.double_sweep",
  623|             "path": "src/config_layer/crt_engine_v2.py",
  624|             "note": "cached_features embeds double_sweep at RETEST (state.sweep_event.double_confirmed)",
  625|             "grep_anchor": "double_sweep",
  626|         },
  627|         {
  628|             "artifact": "opportunities.jsonl features{}",
  629|             "path": "src/runtime/backtest_v2.py",
  630|             "note": "trade ledger rows carry cached_double_sweep + 38-dim features from pipeline",
  631|             "grep_anchor": "cached_double_sweep",
  632|         },
  633|         {
  634|             "artifact": "stage1 training JSONL",
  635|             "path": "src/training/stage1_dataset_builder.py",
  636|             "line_hints": [6, 183, 360, 433],
  637|             "note": "reads opportunities.jsonl; requires all 38 CANONICAL_FEATURES",
  638|         },
  639|         {
  640|             "artifact": "rr_dataset (49k×38)",
  641|             "path": "src/config_layer/rr/rr_dataset_builder.py",
  642|             "line_hints": [28, 35, 103, 291],
  643|             "note": "FeaturePipeline → CANONICAL_FEATURES vectors; models/*/rr_dataset.json",
  644|             "on_disk_examples": [
  645|                 str(p.relative_to(_ROOT)).replace("\\", "/")
  646|                 for p in (_ROOT / "models").rglob("rr_dataset.json")
  647|             ][:6],
  648|         },
  649|         {
  650|             "artifact": "rr_model.json",
  651|             "path": "models/rr_model.json",
  652|             "zero_indices": sorted(zero_indices),
  653|             "contaminated_active_count": n_active,
  654|             "note": "zero_indices zeroes NONE of the 10 contaminated dims",
  655|         },
  656|         {
  657|             "artifact": "zone_registry.json",
  658|             "path": "models/zone_registry.json",
  659|             "n_zones": len(zones),
  660|             "note": "live HARD gate (F-041); per-zone weights mass on contaminated dims measured in B2b",
  661|         },
  662|     ]
  663| 
  664|     # Consumer enumeration from Phase-1 graph (reuse, don't re-census)
  665|     consumers = []
  666|     if consumer_graph_path.exists():
  667|         g = json.loads(consumer_graph_path.read_text(encoding="utf-8"))
  668|         for c in g.get("known_consumers") or []:
  669|             consumers.append(c)
  670|         write_sites = {}
  671|         cws = g.get("column_write_sites") or {}
  672|         for name in CONTAMINATED_10:
  673|             if name in cws:
  674|                 write_sites[name] = cws[name]
  675|     else:
  676|         write_sites = {}
  677| 
  678|     return {
  679|         "rr_model": {
  680|             "path": "models/rr_model.json",
  681|             "zero_indices": sorted(zero_indices),
  682|             "contaminated_dim_status": rr_active,
  683|             "n_contaminated_active": n_active,
  684|             "n_contaminated_zeroed": len(CONTAMINATED_10) - n_active,
  685|             "verdict": "ALL_10_ACTIVE" if n_active == 10 else f"{n_active}/10_ACTIVE",
  686|         },
  687|         "zone_registry_static_mass": {
  688|             "path": "models/zone_registry.json",
  689|             "zones": zone_mass,
  690|             "mean_contaminated_fraction": (
  691|                 statistics.fmean([z["contaminated_fraction"] for z in zone_mass])
  692|                 if zone_mass else 0.0
  693|             ),
  694|         },
  695|         "dataset_embeddings": embeddings,
  696|         "phase1_known_consumers": consumers,
  697|         "phase1_write_sites_for_contaminated": write_sites,
  698|         "exposure_vs_consequence_note": (
  699|             "Exposure ≠ consequence. Active dims / weight mass prove the model SEES "
  700|             "the contaminated channels; they do NOT prove a decision flip. Decision "
  701|             "consequence requires gate-ON ledger A/B (deliverable 2). Where only "
  702|             "exposure is shown, the decision record may recommend provenance "
  703|             "annotation rather than retrain."
  704|         ),
  705|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.pit_swing_blast_radius:probe_B2a_crt  scripts/analysis/pit_swing_blast_radius.py:740  `def probe_B2a_crt(symbol: str, limit: int) -> dict:`
- scripts.analysis.pit_swing_blast_radius:probe_B2b_zone  scripts/analysis/pit_swing_blast_radius.py:807  `def probe_B2b_zone(symbol: str, limit: int, live_contract: dict) -> dict:`
- scripts.analysis.pit_swing_blast_radius:_to_md  scripts/analysis/pit_swing_blast_radius.py:943  `def _to_md(rep: dict) -> str:`
- scripts.analysis.pit_swing_blast_radius:rederive_causal_structure_chain  scripts/analysis/pit_swing_blast_radius.py:77  `def rederive_causal_structure_chain(df: pd.DataFrame) -> dict[str, pd.Series]:`  - Re-derive the production structure graph from causal swing identities.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _run_pipeline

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


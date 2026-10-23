
============================== PACKET C-0067 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0067 (tier C) - root bitnet.model_contract:build_envelope
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.model_contract] (authority: src/bitnet/model_contract.py module docstring)
  - Canonical serialization contract schema v3 (bitnet_v3), verified by schema_version + feature_dim + feature_order_hash; bitnet_export_v1 accepted via legacy bridge with a BITNET_LEGACY_LOAD event; legacy_6input also accepted.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_envelope
- Called from: scripts.export.export_bitnet_model:main

CODE (only these functions are under review; STUBS are context only)
### bitnet.model_contract:build_envelope  (src/bitnet/model_contract.py:87-113)
   87| def build_envelope(
   88|     layers: list,
   89|     *,
   90|     feature_names: Optional[List[str]] = None,
   91|     metadata: Optional[dict] = None,
   92| ) -> Dict[str, Any]:
   93|     """Wrap layers + metadata in the canonical bitnet_v3 envelope.
   94| 
   95|     Parameters
   96|     ----------
   97|     layers : list
   98|         Layer definitions; opaque to this contract. Exporters pass whatever
   99|         shape their forward pass expects (e.g. [{"name":"fc1","weights":...}]).
  100|     feature_names : list[str], optional
  101|         Ordered feature names. Defaults to the canonical 38-feature ordering.
  102|     metadata : dict, optional
  103|         Free-form metadata (e.g. {"source": "export_bitnet_model", "epochs": 50}).
  104|     """
  105|     names = list(feature_names) if feature_names else list(CANONICAL_FEATURES)
  106|     return {
  107|         "schema_version":     CANONICAL_MODEL_SCHEMA_VERSION,
  108|         "feature_dim":        len(names),
  109|         "feature_order_hash": feature_order_hash(names),
  110|         "feature_names":      names,
  111|         "layers":             layers,
  112|         "metadata":           metadata or {},
  113|     }
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.model_contract:feature_order_hash  src/bitnet/model_contract.py:75  `def feature_order_hash(feature_names: List[str]) -> str:`  - Stable SHA-256[:16] of an ordered feature-name list.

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


============================== PACKET C-0068 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0068 (tier C) - root bitnet.population_label_audit:audit_many
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.population_label_audit] (authority: src/bitnet/population_label_audit.py module docstring)
  - Read-only governed population + label balance audit across stages of the CONTRACT-C path; does NOT modify CONTRACT-C.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): audit_many -> running_audit_config -> audit_csv -> _sha256_file -> _balance_block -> _label_one
- Called from: scripts.research.bitnet_population_label_audit:main

CODE (only these functions are under review; STUBS are context only)
### bitnet.population_label_audit:audit_many  (src/bitnet/population_label_audit.py:394-469)
  394| def audit_many(
  395|     csv_paths: Sequence[str | Path],
  396|     cfg: Optional[AuditConfig] = None,
  397| ) -> Dict[str, Any]:
  398|     """Audit multiple datasets; return combined report."""
  399|     if cfg is None:
  400|         cfg = running_audit_config()
  401|     per_file: List[Dict[str, Any]] = []
  402|     for p in csv_paths:
  403|         log.info("Auditing %s", p)
  404|         per_file.append(audit_csv(p, cfg))
  405| 
  406|     # Cross-dataset summary on S5
  407|     rows = []
  408|     for r in per_file:
  409|         if r.get("error"):
  410|             rows.append({
  411|                 "path": r["path"],
  412|                 "error": r["error"],
  413|             })
  414|             continue
  415|         s5 = r["stages"].get("S5_labeled_resolved", {})
  416|         rows.append({
  417|             "path": r["path"],
  418|             "timestamp_min": r.get("timestamp_min"),
  419|             "timestamp_max": r.get("timestamp_max"),
  420|             "n_raw": r["stages"]["S0_raw_bars"]["n"],
  421|             "n_S4": r["stages"]["S4_bar_filter_retest"]["n"],
  422|             "n_S5": s5.get("n_labeled"),
  423|             "n_pos": s5.get("n_pos"),
  424|             "n_neg": s5.get("n_neg"),
  425|             "pos_rate": s5.get("pos_rate"),
  426|             "majority_rate": s5.get("majority_rate"),
  427|             "timeouts": s5.get("n_timeout_dropped"),
  428|             "flags": r.get("flags"),
  429|             "frac_S5_of_S0": r["funnel"].get("frac_S5_of_S0"),
  430|         })
  431| 
  432|     # Aggregate if any success
  433|     ok = [r for r in per_file if not r.get("error")]
  434|     agg = None
  435|     if ok:
  436|         tot_pos = sum(r["stages"]["S5_labeled_resolved"]["n_pos"] for r in ok)
  437|         tot_neg = sum(r["stages"]["S5_labeled_resolved"]["n_neg"] for r in ok)
  438|         tot = tot_pos + tot_neg
  439|         agg = _balance_block(
  440|             tot,
  441|             n_pos=tot_pos,
  442|             n_neg=tot_neg,
  443|             note="Pooled S5 across successfully audited files",
  444|             n_files=len(ok),
  445|         )
  446| 
  447|     return {
  448|         "protocol_id": AUDIT_PROTOCOL_ID,
  449|         "created_at": datetime.now(timezone.utc).isoformat(),
  450|         "label_contract_id": cfg.label_contract_id,
  451|         "authority": (
  452|             "READ-ONLY audit. Does not modify CONTRACT-C, does not train, "
  453|             "does not enable use_bitnet. Evidence for population/label redesign only."
  454|         ),
  455|         "config": {
  456|             "warmup": cfg.warmup,
  457|             "bar_filter_min_retest_depth": cfg.bar_filter_min_retest_depth,
  458|             "holdout_fraction": cfg.holdout_fraction,
  459|             "include_bearish_mirror_diagnostic": cfg.include_bearish_mirror_diagnostic,
  460|         },
  461|         "files": per_file,
  462|         "cross_dataset_S5_summary": rows,
  463|         "pooled_S5": agg,
  464|         "recommendation_hint": (
  465|             "If flags contain EXTREME_IMBALANCE or SEVERE_IMBALANCE on multiple "
  466|             "files, do not run R3; redesign population/label under a NEW "
  467|             "label_contract_id (do not silently edit ATR_RACE_BULL_V1 without versioning)."
  468|         ),
  469|     }

### bitnet.population_label_audit:running_audit_config  (src/bitnet/population_label_audit.py:113-121)
  113| def running_audit_config() -> AuditConfig:
  114|     """The AuditConfig that ``audit_csv(cfg=None)`` used to build."""
  115|     return AuditConfig(
  116|         label_contract_id=DEFAULT_LABEL_CONTRACT_ID,
  117|         warmup=DEFAULT_WARMUP,
  118|         bar_filter_min_retest_depth=DEFAULT_BAR_FILTER,
  119|         holdout_fraction=DEFAULT_HOLDOUT,
  120|         include_bearish_mirror_diagnostic=True,
  121|     )

### bitnet.population_label_audit:audit_csv  (src/bitnet/population_label_audit.py:124-391)
  124| def audit_csv(csv_path: str | Path, cfg: Optional[AuditConfig] = None) -> Dict[str, Any]:
  125|     """
  126|     Full stage funnel + balance for one CSV under the declared label contract.
  127|     Does not write files; pure analysis.
  128|     """
  129|     import pandas as pd
  130|     from features.feature_pipeline import FeaturePipeline
  131| 
  132|     if cfg is None:
  133|         cfg = running_audit_config()
  134|     label = get_label_contract(cfg.label_contract_id)
  135|     tp_m = float(label["tp_atr_mult"])
  136|     sl_m = float(label["sl_atr_mult"])
  137|     max_fwd = int(label["max_fwd"])
  138| 
  139|     path = Path(csv_path)
  140|     if not path.exists():
  141|         return {
  142|             "path": str(path),
  143|             "error": "file_not_found",
  144|             "stages": {},
  145|         }
  146| 
  147|     file_hash = _sha256_file(path)
  148|     df = pd.read_csv(path, parse_dates=["timestamp"])
  149|     df = df.sort_values("timestamp")
  150|     n_raw = len(df)
  151|     t0 = str(df["timestamp"].iloc[0]) if n_raw else None
  152|     t1 = str(df["timestamp"].iloc[-1]) if n_raw else None
  153| 
  154|     stages: Dict[str, Any] = {}
  155|     stages["S0_raw_bars"] = _balance_block(
  156|         n_raw,
  157|         note="OHLCV rows; no labels yet",
  158|         timestamp_min=t0,
  159|         timestamp_max=t1,
  160|     )
  161| 
  162|     if n_raw < cfg.warmup + max_fwd + 20:
  163|         return {
  164|             "path": str(path),
  165|             "csv_sha256": file_hash,
  166|             "error": "too_short",
  167|             "label_contract_id": cfg.label_contract_id,
  168|             "stages": stages,
  169|         }
  170| 
  171|     try:
  172|         pipe = FeaturePipeline(df)
  173|         feat_df, _ = pipe.run()
  174|     except Exception as exc:
  175|         return {
  176|             "path": str(path),
  177|             "csv_sha256": file_hash,
  178|             "error": f"feature_pipeline_failed: {exc}",
  179|             "label_contract_id": cfg.label_contract_id,
  180|             "stages": stages,
  181|         }
  182| 
  183|     n_pipe = len(feat_df)
  184|     stages["S1_after_feature_pipeline"] = _balance_block(
  185|         n_pipe,
  186|         note="After FeaturePipeline.finalize; still unlabeled",
  187|         drop_from_raw=int(n_raw - n_pipe),
  188|         drop_pct_from_raw=float((n_raw - n_pipe) / max(n_raw, 1)),
  189|     )
  190| 
  191|     highs = feat_df["high"].to_numpy(dtype=np.float64)
  192|     lows = feat_df["low"].to_numpy(dtype=np.float64)
  193|     closes = feat_df["close"].to_numpy(dtype=np.float64)
  194|     n = n_pipe
  195| 
  196|     # Index window
  197|     i0, i1 = cfg.warmup, n - max_fwd
  198|     n_window = max(0, i1 - i0)
  199|     stages["S2_eligible_index_window"] = _balance_block(
  200|         n_window,
  201|         note=f"indices [{cfg.warmup}, {n - max_fwd}); unlabeled",
  202|         warmup=cfg.warmup,
  203|         max_fwd=max_fwd,
  204|     )
  205| 
  206|     # Walk funnel with counters
  207|     n_atr = 0
  208|     n_retest = 0
  209|     n_win = 0
  210|     n_loss = 0
  211|     n_timeout = 0
  212|     n_atr_fail = 0
  213|     n_retest_fail = 0
  214| 
  215|     # Diagnostic bearish mirror (not CONTRACT-C)
  216|     n_win_bear = 0
  217|     n_loss_bear = 0
  218|     n_timeout_bear = 0
  219| 
  220|     retest_vals: List[float] = []
  221| 
  222|     for i in range(i0, i1):
  223|         row = feat_df.iloc[i]
  224|         atr = float(row.get("atr", 0.0) or 0.0)
  225|         if atr <= 0:
  226|             n_atr_fail += 1
  227|             continue
  228|         n_atr += 1
  229|         retest = float(row.get("retest_depth", 0.0) or 0.0)
  230|         retest_vals.append(retest)
  231|         if retest <= cfg.bar_filter_min_retest_depth:
  232|             n_retest_fail += 1
  233|             continue
  234|         n_retest += 1
  235| 
  236|         lab = _label_one(i, highs, lows, closes, atr, tp_m, sl_m, max_fwd)
  237|         if lab is None:
  238|             n_timeout += 1
  239|         elif lab >= 0.5:
  240|             n_win += 1
  241|         else:
  242|             n_loss += 1
  243| 
  244|         if cfg.include_bearish_mirror_diagnostic:
  245|             # Mirror: SL above, TP below (bearish race)
  246|             close = float(closes[i])
  247|             tp_b = close - atr * tp_m
  248|             sl_b = close + atr * sl_m
  249|             lab_b = None
  250|             for j in range(i + 1, min(i + max_fwd + 1, n)):
  251|                 if lows[j] <= tp_b:
  252|                     lab_b = 1.0
  253|                     break
  254|                 if highs[j] >= sl_b:
  255|                     lab_b = 0.0
  256|                     break
  257|             if lab_b is None:
  258|                 n_timeout_bear += 1
  259|             elif lab_b >= 0.5:
  260|                 n_win_bear += 1
  261|             else:
  262|                 n_loss_bear += 1
  263| 
  264|     stages["S3_atr_positive"] = _balance_block(
  265|         n_atr,
  266|         note="Among S2: atr > 0",
  267|         rejected_atr_le_0=n_atr_fail,
  268|         retention_of_S2=float(n_atr / max(n_window, 1)),
  269|     )
  270| 
  271|     stages["S4_bar_filter_retest"] = _balance_block(
  272|         n_retest,
  273|         note=(
  274|             f"Among S3: retest_depth > {cfg.bar_filter_min_retest_depth} "
  275|             f"(bar_filter_id retest_depth_gt threshold)"
  276|         ),
  277|         rejected_retest=n_retest_fail,
  278|         retention_of_S3=float(n_retest / max(n_atr, 1)),
  279|         retest_depth_mean=float(np.mean(retest_vals)) if retest_vals else None,
  280|         retest_depth_p50=float(np.median(retest_vals)) if retest_vals else None,
  281|         retest_depth_gt_filter_rate=float(n_retest / max(n_atr, 1)),
  282|     )
  283| 
  284|     n_labeled = n_win + n_loss
  285|     stages["S5_labeled_resolved"] = _balance_block(
  286|         n_labeled,
  287|         n_pos=n_win,
  288|         n_neg=n_loss,
  289|         note=(
  290|             f"CONTRACT-C {cfg.label_contract_id}: timeouts dropped "
  291|             f"(timeout_policy={label.get('timeout_policy')})"
  292|         ),
  293|         n_timeout_dropped=n_timeout,
  294|         timeout_rate_of_S4=float(n_timeout / max(n_retest, 1)),
  295|         retention_of_S4_after_timeout_drop=float(n_labeled / max(n_retest, 1)),
  296|         label_contract=label,
  297|     )
  298| 
  299|     # S6 split of labeled sequence in time order of discovery (index order)
  300|     # Rebuild labels in order for split
  301|     labels_in_order: List[float] = []
  302|     for i in range(i0, i1):
  303|         row = feat_df.iloc[i]
  304|         atr = float(row.get("atr", 0.0) or 0.0)
  305|         if atr <= 0:
  306|             continue
  307|         retest = float(row.get("retest_depth", 0.0) or 0.0)
  308|         if retest <= cfg.bar_filter_min_retest_depth:
  309|             continue
  310|         lab = _label_one(i, highs, lows, closes, atr, tp_m, sl_m, max_fwd)
  311|         if lab is None:
  312|             continue
  313|         labels_in_order.append(lab)
  314| 
  315|     y = np.asarray(labels_in_order, dtype=np.float64)
  316|     n_lab = len(y)
  317|     n_hold = max(1, int(n_lab * cfg.holdout_fraction)) if n_lab > 5 else 0
  318|     n_train = n_lab - n_hold
  319|     y_tr = y[:n_train] if n_train else y[:0]
  320|     y_ho = y[n_train:] if n_hold else y[:0]
  321| 
  322|     def _split_bal(yy: np.ndarray, name: str) -> Dict[str, Any]:
  323|         if len(yy) == 0:
  324|             return _balance_block(0, note=name)
  325|         n_p = int((yy >= 0.5).sum())
  326|         n_n = int(len(yy) - n_p)
  327|         return _balance_block(len(yy), n_pos=n_p, n_neg=n_n, note=name)
  328| 
  329|     stages["S6_time_ordered_split"] = {
  330|         "holdout_fraction": cfg.holdout_fraction,
  331|         "train": _split_bal(y_tr, "train prefix"),
  332|         "holdout": _split_bal(y_ho, "holdout suffix"),
  333|         "note": "Same split policy as CONTRACT-C trainer (time-ordered prefix train)",
  334|     }
  335| 
  336|     funnel = {
  337|         "S0_raw": n_raw,
  338|         "S1_pipeline": n_pipe,
  339|         "S2_window": n_window,
  340|         "S3_atr": n_atr,
  341|         "S4_retest": n_retest,
  342|         "S5_labeled": n_labeled,
  343|         "S5_timeouts": n_timeout,
  344|         "frac_S5_of_S0": float(n_labeled / max(n_raw, 1)),
  345|         "frac_S5_of_S4": float(n_labeled / max(n_retest, 1)),
  346|     }
  347| 
  348|     diagnostic: Dict[str, Any] = {}
  349|     if cfg.include_bearish_mirror_diagnostic:
  350|         diagnostic["bearish_mirror_ATR_race"] = _balance_block(
  351|             n_win_bear + n_loss_bear,
  352|             n_pos=n_win_bear,
  353|             n_neg=n_loss_bear,
  354|             n_timeout=n_timeout_bear,
  355|             note=(
  356|                 "NOT CONTRACT-C. Mirror short geometry for balance comparison only."
  357|             ),
  358|         )
  359| 
  360|     # Severity flags (descriptive, not CONTRACT-C changes)
  361|     flags: List[str] = []
  362|     if n_labeled > 0:
  363|         pos_rate = n_win / n_labeled
  364|         if pos_rate >= 0.95 or pos_rate <= 0.05:
  365|             flags.append("EXTREME_IMBALANCE_ge_95pct_majority")
  366|         elif pos_rate >= 0.85 or pos_rate <= 0.15:
  367|             flags.append("SEVERE_IMBALANCE_ge_85pct_majority")
  368|         elif pos_rate >= 0.70 or pos_rate <= 0.30:
  369|             flags.append("MODERATE_IMBALANCE_ge_70pct_majority")
  370|         else:
  371|             flags.append("BALANCED_WITHIN_70_30")
  372|     if n_labeled < 100:
  373|         flags.append("LOW_LABELED_N_lt_100")
  374|     if n_timeout / max(n_retest, 1) > 0.5:
  375|         flags.append("HIGH_TIMEOUT_RATE_gt_50pct_of_S4")
  376| 
  377|     return {
  378|         "path": str(path),
  379|         "csv_sha256": file_hash,
  380|         "label_contract_id": cfg.label_contract_id,
  381|         "economic_authority": label.get("economic_authority"),
  382|         "bar_filter_min_retest_depth": cfg.bar_filter_min_retest_depth,
  383|         "warmup": cfg.warmup,
  384|         "timestamp_min": t0,
  385|         "timestamp_max": t1,
  386|         "stages": stages,
  387|         "funnel": funnel,
  388|         "diagnostic_non_contract": diagnostic,
  389|         "flags": flags,
  390|         "error": None,
  391|     }

### bitnet.population_label_audit:_sha256_file  (src/bitnet/population_label_audit.py:44-49)
   44| def _sha256_file(path: Path) -> str:
   45|     h = hashlib.sha256()
   46|     with path.open("rb") as f:
   47|         for chunk in iter(lambda: f.read(65536), b""):
   48|             h.update(chunk)
   49|     return h.hexdigest()

### bitnet.population_label_audit:_balance_block  (src/bitnet/population_label_audit.py:52-77)
   52| def _balance_block(n: int, n_pos: int = 0, n_neg: int = 0, **extra: Any) -> Dict[str, Any]:
   53|     """Class-balance summary. Labels only meaningful once n_pos+n_neg known."""
   54|     labeled = n_pos + n_neg
   55|     out: Dict[str, Any] = {
   56|         "n": int(n),
   57|         "n_pos": int(n_pos),
   58|         "n_neg": int(n_neg),
   59|         "n_labeled": int(labeled),
   60|     }
   61|     if labeled > 0:
   62|         out["pos_rate"] = float(n_pos / labeled)
   63|         out["neg_rate"] = float(n_neg / labeled)
   64|         out["imbalance_ratio_pos_neg"] = (
   65|             float(n_pos / n_neg) if n_neg > 0 else float("inf")
   66|         )
   67|         # majority baseline accuracy if always predict mode
   68|         out["majority_class"] = "pos" if n_pos >= n_neg else "neg"
   69|         out["majority_rate"] = float(max(n_pos, n_neg) / labeled)
   70|     else:
   71|         out["pos_rate"] = None
   72|         out["neg_rate"] = None
   73|         out["imbalance_ratio_pos_neg"] = None
   74|         out["majority_class"] = None
   75|         out["majority_rate"] = None
   76|     out.update(extra)
   77|     return out

### bitnet.population_label_audit:_label_one  (src/bitnet/population_label_audit.py:80-100)
   80| def _label_one(
   81|     i: int,
   82|     highs: np.ndarray,
   83|     lows: np.ndarray,
   84|     closes: np.ndarray,
   85|     atr: float,
   86|     tp_m: float,
   87|     sl_m: float,
   88|     max_fwd: int,
   89| ) -> Optional[float]:
   90|     """Return 1.0 win, 0.0 loss, or None timeout — same geometry as trainer."""
   91|     close = float(closes[i])
   92|     tp = close + atr * tp_m
   93|     sl = close - atr * sl_m
   94|     n = len(closes)
   95|     for j in range(i + 1, min(i + max_fwd + 1, n)):
   96|         if highs[j] >= tp:
   97|             return 1.0
   98|         if lows[j] <= sl:
   99|             return 0.0
  100|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.label_contracts:get_label_contract  src/bitnet/label_contracts.py:34  `def get_label_contract(label_contract_id: str) -> Dict[str, Any]:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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


============================== PACKET C-0069 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0069 (tier C) - root bitnet.population_label_audit:write_audit_report
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.population_label_audit] (authority: src/bitnet/population_label_audit.py module docstring)
  - Read-only governed population + label balance audit across stages of the CONTRACT-C path; does NOT modify CONTRACT-C.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_audit_report
- Called from: scripts.research.bitnet_population_label_audit:main

CODE (only these functions are under review; STUBS are context only)
### bitnet.population_label_audit:write_audit_report  (src/bitnet/population_label_audit.py:472-519)
  472| def write_audit_report(report: Mapping[str, Any], out_path: str | Path) -> Path:
  473|     path = Path(out_path)
  474|     path.parent.mkdir(parents=True, exist_ok=True)
  475|     path.write_text(json.dumps(dict(report), indent=2, sort_keys=True) + "\n", encoding="utf-8")
  476|     # Human-readable companion
  477|     md_path = path.with_suffix(".md")
  478|     lines = [
  479|         f"# Population / Label Audit",
  480|         f"",
  481|         f"- protocol: `{report.get('protocol_id')}`",
  482|         f"- label_contract: `{report.get('label_contract_id')}`",
  483|         f"- created: {report.get('created_at')}",
  484|         f"",
  485|         f"## Cross-dataset S5 (final labeled set)",
  486|         f"",
  487|         f"| path | n_S5 | pos | neg | pos_rate | majority_rate | flags |",
  488|         f"|---|---:|---:|---:|---:|---:|---|",
  489|     ]
  490|     for row in report.get("cross_dataset_S5_summary") or []:
  491|         if row.get("error"):
  492|             lines.append(
  493|                 f"| `{row['path']}` | ERR | | | | | {row.get('error')} |"
  494|             )
  495|             continue
  496|         flags = ",".join(row.get("flags") or [])
  497|         lines.append(
  498|             f"| `{Path(row['path']).name}` | {row.get('n_S5')} | {row.get('n_pos')} | "
  499|             f"{row.get('n_neg')} | {row.get('pos_rate')} | {row.get('majority_rate')} | {flags} |"
  500|         )
  501|     pooled = report.get("pooled_S5") or {}
  502|     lines.extend([
  503|         f"",
  504|         f"## Pooled S5",
  505|         f"",
  506|         f"- n_labeled: {pooled.get('n_labeled')}",
  507|         f"- pos_rate: {pooled.get('pos_rate')}",
  508|         f"- majority_rate: {pooled.get('majority_rate')}",
  509|         f"",
  510|         f"## Recommendation hint",
  511|         f"",
  512|         f"{report.get('recommendation_hint')}",
  513|         f"",
  514|         f"**CONTRACT-C not modified.**",
  515|         f"",
  516|     ])
  517|     md_path.write_text("\n".join(lines), encoding="utf-8")
  518|     log.info("Wrote %s and %s", path, md_path)
  519|     return path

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


============================== PACKET C-0070 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0070 (tier C) - root bitnet.r25_kill_test:run_r25_kill_test
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.contract_c_trainer] (authority: src/bitnet/contract_c_trainer.py, label_contracts.py, model_bundle.py docstrings; project memory: ATR_RACE_BULL_V1 is DIAGNOSTIC_ONLY)
  - CONTRACT-C trainer for the BitLinear residual family: governed dataset (default ATR-race bullish, DIAGNOSTIC_ONLY), float trunk matching bb_bitlinear_res_v1, PTQ export of a ternary+scale envelope into a self-contained model.bundle. Does NOT enable production use_bitnet.
  [bitnet.r25_kill_test] (authority: src/bitnet/r25_kill_test.py module docstring; bitnet-gate.md)
  - R2.5 kill-test tries to FALSIFY that the model learns something; thresholds are pre-registered (R25_THRESHOLDS) and must not be tuned after seeing a run. PASS earns R3 only; failure means investigate the pipeline.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_r25_kill_test -> running_r25_config -> load_dataset -> _build_strong_synthetic -> _split_xy -> _normalize_train -> _train_eval -> predict_batch
- Called from: scripts.research.bitnet_r25_kill_test:main

CODE (only these functions are under review; STUBS are context only)
### bitnet.r25_kill_test:run_r25_kill_test  (src/bitnet/r25_kill_test.py:225-442)
  225| def run_r25_kill_test(cfg: Optional[R25Config] = None) -> Dict[str, Any]:
  226|     """
  227|     Execute full R2.5 suite. Returns report dict with overall_pass and per-test rows.
  228|     Thresholds are read only from R25_THRESHOLDS (pre-registered).
  229|     """
  230|     if cfg is None:
  231|         cfg = running_r25_config()
  232|     thr = dict(R25_THRESHOLDS)
  233|     X, y, ds_meta, feature_names = load_dataset(cfg)
  234| 
  235|     X_tr, y_tr, X_ho, y_ho = _split_xy(X, y, cfg.trainer.holdout_fraction)
  236|     if len(y_ho) < 2:
  237|         raise ValueError("R2.5 requires holdout size >= 2")
  238| 
  239|     X_tr_n, X_ho_n, mean, std = _normalize_train(X_tr, X_ho)
  240| 
  241|     tests: List[Dict[str, Any]] = []
  242| 
  243|     # ── Main train (seed 0 path uses cfg.trainer.seed) ───────────────────────
  244|     main = _train_eval(X_tr_n, y_tr, X_ho_n, y_ho, cfg.trainer)
  245|     hist = main["history"]
  246|     first_loss = float(hist[0]["train_mse"])
  247|     last_loss = float(hist[-1]["train_mse"])
  248|     rel_drop = (first_loss - last_loss) / max(first_loss, 1e-12)
  249|     conv_pass = (
  250|         np.isfinite(first_loss)
  251|         and np.isfinite(last_loss)
  252|         and rel_drop >= thr["min_rel_loss_drop"]
  253|     )
  254|     tests.append({
  255|         "id": "training_convergence",
  256|         "purpose": "Can optimization reduce loss?",
  257|         "pass": bool(conv_pass),
  258|         "observed": {"first_mse": first_loss, "last_mse": last_loss, "rel_drop": rel_drop},
  259|         "threshold": {"min_rel_loss_drop": thr["min_rel_loss_drop"]},
  260|         "criterion": "Loss decreases by min_rel_loss_drop and stays finite",
  261|     })
  262| 
  263|     # Holdout > random
  264|     auc = main["holdout_metrics"].get("auc_rank", float("nan"))
  265|     if auc != auc:  # nan
  266|         holdout_pass = False
  267|         auc_margin = float("nan")
  268|     else:
  269|         auc_margin = float(auc - 0.5)
  270|         holdout_pass = auc_margin >= thr["min_auc_above_chance"]
  271|     tests.append({
  272|         "id": "holdout_gt_random",
  273|         "purpose": "Is there predictive signal?",
  274|         "pass": bool(holdout_pass),
  275|         "observed": {"holdout_auc": auc, "auc_above_chance": auc_margin},
  276|         "threshold": {"min_auc_above_chance": thr["min_auc_above_chance"]},
  277|         "criterion": "Holdout AUC >= 0.5 + min_auc_above_chance",
  278|     })
  279| 
  280|     # Calibration
  281|     ece = main["ece"]
  282|     cal_pass = np.isfinite(ece) and ece <= thr["max_ece"]
  283|     tests.append({
  284|         "id": "calibration",
  285|         "purpose": "Are probabilities meaningful?",
  286|         "pass": bool(cal_pass),
  287|         "observed": {"ece": ece},
  288|         "threshold": {"max_ece": thr["max_ece"]},
  289|         "criterion": "ECE <= max_ece",
  290|     })
  291| 
  292|     # Prediction collapse
  293|     pred_std = main["pred_std"]
  294|     collapse_pass = pred_std >= thr["min_pred_std"]
  295|     tests.append({
  296|         "id": "prediction_collapse",
  297|         "purpose": "Is it predicting one class?",
  298|         "pass": bool(collapse_pass),
  299|         "observed": {"pred_std": pred_std, "pred_mean": main["holdout_metrics"].get("pred_mean")},
  300|         "threshold": {"min_pred_std": thr["min_pred_std"]},
  301|         "criterion": "Holdout prediction std >= min_pred_std",
  302|     })
  303| 
  304|     # Seed stability
  305|     seed_accs: List[float] = []
  306|     for s in range(cfg.n_seeds):
  307|         tcfg = deepcopy(cfg.trainer)
  308|         tcfg.seed = cfg.trainer.seed + s
  309|         r = _train_eval(X_tr_n, y_tr, X_ho_n, y_ho, tcfg)
  310|         seed_accs.append(float(r["holdout_metrics"].get("accuracy_0.5", 0.0)))
  311|     acc_range = float(max(seed_accs) - min(seed_accs)) if seed_accs else float("inf")
  312|     seed_pass = acc_range <= thr["max_seed_acc_range"]
  313|     tests.append({
  314|         "id": "seed_stability",
  315|         "purpose": "Is training reproducible?",
  316|         "pass": bool(seed_pass),
  317|         "observed": {"seed_accuracies": seed_accs, "acc_range": acc_range},
  318|         "threshold": {"max_seed_acc_range": thr["max_seed_acc_range"], "n_seeds": cfg.n_seeds},
  319|         "criterion": "max(acc)-min(acc) across seeds <= max_seed_acc_range",
  320|     })
  321| 
  322|     # Feature ablation — zero first half of features on holdout only
  323|     X_ho_ab = X_ho_n.copy()
  324|     half = max(1, X_ho_ab.shape[1] // 2)
  325|     X_ho_ab[:, :half] = 0.0
  326|     pred_ab = predict_batch(main["net"], X_ho_ab)
  327|     mse_base = float(main["holdout_metrics"].get("mse", 0.0))
  328|     mse_ab = float(compute_metrics(y_ho, pred_ab)["mse"])
  329|     ab_delta = mse_ab - mse_base
  330|     ab_pass = ab_delta >= thr["min_ablation_mse_increase"]
  331|     tests.append({
  332|         "id": "feature_ablation",
  333|         "purpose": "Does removing key features matter?",
  334|         "pass": bool(ab_pass),
  335|         "observed": {
  336|             "mse_base": mse_base,
  337|             "mse_ablated": mse_ab,
  338|             "mse_increase": ab_delta,
  339|             "zeroed_dims": half,
  340|         },
  341|         "threshold": {"min_ablation_mse_increase": thr["min_ablation_mse_increase"]},
  342|         "criterion": "Holdout MSE increases after zeroing first half of features",
  343|     })
  344| 
  345|     # ── Kill: label shuffle ───────────────────────────────────────────────────
  346|     rng = np.random.RandomState(cfg.trainer.seed + 1000)
  347|     y_tr_shuf = y_tr.copy()
  348|     rng.shuffle(y_tr_shuf)
  349|     kill_shuf = _train_eval(X_tr_n, y_tr_shuf, X_ho_n, y_ho, cfg.trainer)
  350|     auc_shuf = kill_shuf["holdout_metrics"].get("auc_rank", float("nan"))
  351|     # PASS of kill-test means the *kill succeeded* (model does NOT look good)
  352|     # Suite "pass" for this row: model fails to beat chance on true holdout after shuffled train
  353|     band = thr["max_abs_auc_from_chance_kill"]
  354| 
  355|     def _near_chance(auc_v: float) -> bool:
  356|         if auc_v != auc_v:  # NaN — no ranking signal
  357|             return True
  358|         return abs(float(auc_v) - 0.5) <= band
  359| 
  360|     shuffle_kill_ok = _near_chance(float(auc_shuf) if auc_shuf == auc_shuf else float("nan"))
  361|     tests.append({
  362|         "id": "label_shuffle_kill",
  363|         "purpose": "Can it 'learn' random labels? (should fail to transfer)",
  364|         "pass": bool(shuffle_kill_ok),
  365|         "kill_test": True,
  366|         "observed": {
  367|             "holdout_auc_true_y_after_train_on_shuffled_y": auc_shuf,
  368|             "abs_auc_from_chance": (
  369|                 None if auc_shuf != auc_shuf else abs(float(auc_shuf) - 0.5)
  370|             ),
  371|             "holdout_acc": kill_shuf["holdout_metrics"].get("accuracy_0.5"),
  372|         },
  373|         "threshold": {"max_abs_auc_from_chance_kill": band},
  374|         "criterion": (
  375|             "Train on shuffled y_train; evaluate on true y_holdout. "
  376|             "|AUC-0.5| must be <= band (near chance). If far from chance → leakage/eval bug."
  377|         ),
  378|     })
  379| 
  380|     # ── Kill: constant features ───────────────────────────────────────────────
  381|     X_tr_const = np.zeros_like(X_tr_n)
  382|     X_ho_const = np.zeros_like(X_ho_n)
  383|     kill_const = _train_eval(X_tr_const, y_tr, X_ho_const, y_ho, cfg.trainer)
  384|     auc_const = kill_const["holdout_metrics"].get("auc_rank", float("nan"))
  385|     const_kill_ok = _near_chance(float(auc_const) if auc_const == auc_const else float("nan"))
  386|     tests.append({
  387|         "id": "constant_feature_kill",
  388|         "purpose": "Can it invent signal from constant features?",
  389|         "pass": bool(const_kill_ok),
  390|         "kill_test": True,
  391|         "observed": {
  392|             "holdout_auc_on_true_y": auc_const,
  393|             "abs_auc_from_chance": (
  394|                 None if auc_const != auc_const else abs(float(auc_const) - 0.5)
  395|             ),
  396|             "holdout_acc": kill_const["holdout_metrics"].get("accuracy_0.5"),
  397|         },
  398|         "threshold": {"max_abs_auc_from_chance_kill": band},
  399|         "criterion": (
  400|             "Train/eval with all-zero features. |AUC-0.5| must be <= band. "
  401|             "If far from chance → leakage/eval bug."
  402|         ),
  403|     })
  404| 
  405|     overall = all(bool(t["pass"]) for t in tests)
  406|     decision = "PASS_EARN_R3" if overall else "FAIL_INVESTIGATE_NO_R3"
  407| 
  408|     report: Dict[str, Any] = {
  409|         "stage": "R2.5",
  410|         "protocol_id": "BITNET_R25_KILL_TEST_V1",
  411|         "threshold_version": R25_THRESHOLD_VERSION,
  412|         "thresholds": thr,
  413|         "status": decision,
  414|         "pass": overall,
  415|         "criteria": (
  416|             "All R2.5 rows pass, including kill tests (shuffle/constant must NOT "
  417|             "show real holdout skill). Surviving earns R3 only — not R4/enable."
  418|         ),
  419|         "tests": tests,
  420|         "dataset": ds_meta,
  421|         "feature_dim": len(feature_names),
  422|         "n_train": int(len(y_tr)),
  423|         "n_holdout": int(len(y_ho)),
  424|         "trainer": {
  425|             "epochs": cfg.trainer.epochs,
  426|             "lr": cfg.trainer.lr,
  427|             "hidden_dim": cfg.trainer.hidden_dim,
  428|             "latent_dim": cfg.trainer.latent_dim,
  429|             "n_residual_blocks": cfg.trainer.n_residual_blocks,
  430|             "seed": cfg.trainer.seed,
  431|             "label_contract_id": cfg.trainer.label_contract_id,
  432|         },
  433|         "main_holdout_metrics": main["holdout_metrics"],
  434|         "created_at": datetime.now(timezone.utc).isoformat(),
  435|         "authority": (
  436|             "Research only. PASS grants R3 offline comparison permission only. "
  437|             "No use_bitnet, no economic claim, no production promote."
  438|         ),
  439|         "next_if_pass": "R3 strict offline legacy vs BitLinearRes",
  440|         "next_if_fail": "Investigate pipeline / labels / eval; do not run R3",
  441|     }
  442|     return report

### bitnet.r25_kill_test:running_r25_config  (src/bitnet/r25_kill_test.py:76-87)
   76| def running_r25_config() -> R25Config:
   77|     """The R25Config that ``run_r25_kill_test(cfg=None)`` used to build."""
   78|     return R25Config(
   79|         trainer=running_trainer_config(),
   80|         n_seeds=3,
   81|         synthetic=True,
   82|         synthetic_n=400,
   83|         synthetic_signal="strong",
   84|         csv_paths=None,
   85|         out_dir="results/bitnet/r25",
   86|         run_name=None,
   87|     )

### bitnet.r25_kill_test:load_dataset  (src/bitnet/r25_kill_test.py:157-198)
  157| def load_dataset(cfg: R25Config) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any], List[str]]:
  158|     try:
  159|         from features.feature_schema import CANONICAL_FEATURES
  160| 
  161|         feature_names = list(CANONICAL_FEATURES)
  162|     except Exception:
  163|         feature_names = [f"f{i}" for i in range(cfg.trainer.input_dim)]
  164| 
  165|     if cfg.trainer.input_dim != len(feature_names):
  166|         feature_names = [f"f{i}" for i in range(cfg.trainer.input_dim)]
  167| 
  168|     if cfg.synthetic:
  169|         if cfg.synthetic_signal == "strong":
  170|             X, y, meta = _build_strong_synthetic(
  171|                 cfg.synthetic_n, feature_names, cfg.trainer.seed
  172|             )
  173|         elif cfg.synthetic_signal == "none":
  174|             X, y, meta = build_synthetic_dataset(
  175|                 cfg.synthetic_n, feature_names=feature_names, seed=cfg.trainer.seed
  176|             )
  177|             # destroy residual structure from default synthetic
  178|             rng = np.random.RandomState(cfg.trainer.seed + 99)
  179|             y = rng.randint(0, 2, size=len(y)).astype(np.float64)
  180|             meta["synthetic_signal"] = "none"
  181|         else:
  182|             X, y, meta = build_synthetic_dataset(
  183|                 cfg.synthetic_n, feature_names=feature_names, seed=cfg.trainer.seed
  184|             )
  185|             meta["synthetic_signal"] = "weak"
  186|     else:
  187|         if not cfg.csv_paths:
  188|             raise ValueError("csv_paths required when synthetic=False")
  189|         label = get_label_contract(cfg.trainer.label_contract_id)
  190|         X, y, meta = build_dataset_from_csv(
  191|             cfg.csv_paths,
  192|             feature_names=feature_names,
  193|             label_contract=label,
  194|             warmup=cfg.trainer.warmup,
  195|             bar_filter_min_retest_depth=cfg.trainer.bar_filter_min_retest_depth,
  196|             max_samples=cfg.trainer.max_samples,
  197|         )
  198|     return X, y, meta, feature_names

### bitnet.r25_kill_test:_build_strong_synthetic  (src/bitnet/r25_kill_test.py:133-154)
  133| def _build_strong_synthetic(
  134|     n: int, feature_names: Sequence[str], seed: int
  135| ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
  136|     """Clear linear signal so R2.5 can pass on healthy data (not economic)."""
  137|     rng = np.random.RandomState(seed)
  138|     d = len(feature_names)
  139|     X = rng.randn(n, d).astype(np.float64) * 0.3
  140|     # Strong signal on dims 0..2
  141|     score = 3.0 * X[:, 0] + 2.0 * X[:, 1] - 1.5 * X[:, 2]
  142|     # logistic labels with noise
  143|     p = 1.0 / (1.0 + np.exp(-score))
  144|     y = (rng.rand(n) < p).astype(np.float64)
  145|     meta = {
  146|         "n_samples": n,
  147|         "pos_rate": float(y.mean()),
  148|         "synthetic": True,
  149|         "synthetic_signal": "strong",
  150|         "sources": ["synthetic_strong"],
  151|         "feature_dim": d,
  152|         "csv_sha256": {},
  153|     }
  154|     return X, y, meta

### bitnet.r25_kill_test:_split_xy  (src/bitnet/r25_kill_test.py:115-121)
  115| def _split_xy(
  116|     X: np.ndarray, y: np.ndarray, holdout_fraction: float
  117| ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
  118|     n = len(y)
  119|     n_hold = max(1, int(n * holdout_fraction)) if n > 5 else 0
  120|     n_train = n - n_hold
  121|     return X[:n_train], y[:n_train], X[n_train:], y[n_train:]

### bitnet.r25_kill_test:_normalize_train  (src/bitnet/r25_kill_test.py:124-130)
  124| def _normalize_train(
  125|     X_tr: np.ndarray, X_ho: np.ndarray
  126| ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
  127|     mean = X_tr.mean(axis=0)
  128|     std = X_tr.std(axis=0)
  129|     std = np.where(std < 1e-8, 1.0, std)
  130|     return (X_tr - mean) / std, (X_ho - mean) / std, mean, std

### bitnet.r25_kill_test:_train_eval  (src/bitnet/r25_kill_test.py:201-222)
  201| def _train_eval(
  202|     X_tr: np.ndarray,
  203|     y_tr: np.ndarray,
  204|     X_ho: np.ndarray,
  205|     y_ho: np.ndarray,
  206|     trainer: TrainerConfig,
  207| ) -> Dict[str, Any]:
  208|     net, info = train_float_net(X_tr, y_tr, trainer)
  209|     pred_tr = predict_batch(net, X_tr)
  210|     pred_ho = predict_batch(net, X_ho) if len(y_ho) else pred_tr[:0]
  211|     m_tr = compute_metrics(y_tr, pred_tr)
  212|     m_ho = compute_metrics(y_ho, pred_ho) if len(y_ho) else {}
  213|     ece = expected_calibration_error(y_ho, pred_ho) if len(y_ho) else float("nan")
  214|     return {
  215|         "net": net,
  216|         "history": info["history"],
  217|         "train_metrics": m_tr,
  218|         "holdout_metrics": m_ho,
  219|         "holdout_pred": pred_ho,
  220|         "ece": ece,
  221|         "pred_std": float(pred_ho.std()) if len(pred_ho) else 0.0,
  222|     }
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.contract_c_trainer:compute_metrics  src/bitnet/contract_c_trainer.py:511  `def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:`  - Public alias for research harnesses (R2.5).
- bitnet.contract_c_trainer:running_trainer_config  src/bitnet/contract_c_trainer.py:84  `def running_trainer_config() -> TrainerConfig:`  - The TrainerConfig that ``train_and_export(cfg=None)`` used to build.
- bitnet.contract_c_trainer:build_synthetic_dataset  src/bitnet/contract_c_trainer.py:261  `def build_synthetic_dataset(`  - Deterministic synthetic data for unit tests (not economic).
- bitnet.label_contracts:get_label_contract  src/bitnet/label_contracts.py:34  `def get_label_contract(label_contract_id: str) -> Dict[str, Any]:`
- bitnet.contract_c_trainer:build_dataset_from_csv  src/bitnet/contract_c_trainer.py:167  `def build_dataset_from_csv(`  - FeaturePipeline → 38-vector + ATR-race labels.
- bitnet.contract_c_trainer:train_float_net  src/bitnet/contract_c_trainer.py:445  `def train_float_net(`
- bitnet.r25_kill_test:expected_calibration_error  src/bitnet/r25_kill_test.py:90  `def expected_calibration_error(`  - ECE with equal-width bins on [0,1].
- bitnet.contract_c_trainer:_predict_batch  src/bitnet/contract_c_trainer.py:470  `def _predict_batch(net: _FloatNet, X: np.ndarray) -> np.ndarray:`
TRIVIAL (omitted, <= 4 lines): predict_batch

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


============================== PACKET C-0071 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0071 (tier C) - root bitnet.r25_kill_test:write_r25_report
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.r25_kill_test] (authority: src/bitnet/r25_kill_test.py module docstring; bitnet-gate.md)
  - R2.5 kill-test tries to FALSIFY that the model learns something; thresholds are pre-registered (R25_THRESHOLDS) and must not be tuned after seeing a run. PASS earns R3 only; failure means investigate the pipeline.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_r25_report
- Called from: scripts.research.bitnet_r25_kill_test:main

CODE (only these functions are under review; STUBS are context only)
### bitnet.r25_kill_test:write_r25_report  (src/bitnet/r25_kill_test.py:445-466)
  445| def write_r25_report(report: Mapping[str, Any], out_dir: str | Path, run_name: Optional[str] = None) -> Path:
  446|     root = Path(out_dir)
  447|     root.mkdir(parents=True, exist_ok=True)
  448|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  449|     name = run_name or f"r25_kill_{ts}"
  450|     path = root / f"{name}.json"
  451|     path.write_text(json.dumps(dict(report), indent=2, sort_keys=True) + "\n", encoding="utf-8")
  452|     # also drop evaluation_report-shaped stub for bundle compatibility
  453|     eval_path = root / f"{name}_evaluation_report.json"
  454|     eval_doc = {
  455|         "stage": "R2.5",
  456|         "status": report.get("status"),
  457|         "pass": report.get("pass"),
  458|         "protocol_id": report.get("protocol_id"),
  459|         "threshold_version": report.get("threshold_version"),
  460|         "tests": report.get("tests"),
  461|         "created_at": report.get("created_at"),
  462|         "full_report": str(path),
  463|     }
  464|     eval_path.write_text(json.dumps(eval_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  465|     log.info("R2.5 report → %s (%s)", path, report.get("status"))
  466|     return path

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


============================== PACKET C-0073 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0073 (tier C) - root bitnet.stability_checker:StabilityChecker.stability_score_only
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StabilityChecker.stability_score_only -> StabilityChecker.check
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.stability_checker:StabilityChecker.stability_score_only  (src/bitnet/stability_checker.py:144-153)
  144|     def stability_score_only(
  145|         cls,
  146|         X: List[List[float]],
  147|         y_rr: List[float],
  148|         y_win: List[int],
  149|         candidate,
  150|     ) -> float:
  151|         """Convenience: returns only the stability score (0–1)."""
  152|         _, score, _ = cls.check(X, y_rr, y_win, candidate)
  153|         return score

### bitnet.stability_checker:StabilityChecker.check  (src/bitnet/stability_checker.py:52-141)
   52|     def check(
   53|         cls,
   54|         X:         List[List[float]],
   55|         y_rr:      List[float],
   56|         y_win:     List[int],
   57|         candidate,
   58|         n_splits:  int = None,
   59|     ) -> Tuple[bool, float, List[dict]]:
   60|         """
   61|         Evaluate candidate zone stability across temporal splits.
   62| 
   63|         Parameters
   64|         ----------
   65|         X         : feature matrix (time-ordered)
   66|         y_rr      : RR targets
   67|         y_win     : win labels
   68|         candidate : ZoneCandidate with mu, sigma, weights, threshold
   69|         n_splits  : override number of splits (default: cls.N_SPLITS)
   70| 
   71|         Returns
   72|         -------
   73|         (stable: bool, stability_score: float, split_metrics: List[dict])
   74| 
   75|         stable           : True if zone passes all consistency checks
   76|         stability_score  : 0–1, higher = more temporally consistent
   77|         split_metrics    : per-split metric dicts for inspection/logging
   78|         """
   79|         # Lazy import to avoid circular dependency
   80|         from bitnet.zone_cosine_searcher import _evaluate_subset
   81| 
   82|         n_splits = n_splits or cls.N_SPLITS
   83|         n = len(X)
   84| 
   85|         # Dataset too small to split meaningfully — pass with neutral score
   86|         if n < n_splits * cls.MIN_TRADES_PER_SPLIT:
   87|             return True, 0.50, []
   88| 
   89|         chunk_size = n // n_splits
   90|         split_metrics: List[dict] = []
   91| 
   92|         for i in range(n_splits):
   93|             start = i * chunk_size
   94|             end   = (i + 1) * chunk_size if i < n_splits - 1 else n
   95| 
   96|             m = _evaluate_subset(
   97|                 X[start:end],
   98|                 y_rr[start:end],
   99|                 y_win[start:end],
  100|                 candidate,
  101|             )
  102|             split_metrics.append(m)
  103| 
  104|         # Collect avg_rr values only from splits with enough trades
  105|         rr_values = [
  106|             m["avg_rr"]
  107|             for m in split_metrics
  108|             if m["trade_count"] >= cls.MIN_TRADES_PER_SPLIT
  109|         ]
  110| 
  111|         if len(rr_values) < 2:
  112|             # Insufficient data to assess stability — neutral pass
  113|             return True, 0.40, split_metrics
  114| 
  115|         # ── Statistics ────────────────────────────────────────────────────
  116|         mean_rr  = sum(rr_values) / len(rr_values)
  117|         variance = sum((r - mean_rr) ** 2 for r in rr_values) / len(rr_values)
  118|         std_rr   = math.sqrt(variance)
  119| 
  120|         n_positive = sum(1 for r in rr_values if r > 0)
  121| 
  122|         # ── Rejection checks ──────────────────────────────────────────────
  123|         if std_rr > cls.MAX_RR_STD:
  124|             # Too volatile across time periods
  125|             stability_score = max(0.0, 1.0 - std_rr / (cls.MAX_RR_STD * 2))
  126|             return False, round(stability_score, 4), split_metrics
  127| 
  128|         if n_positive < cls.MIN_POSITIVE_SPLITS:
  129|             # Not consistently profitable across time periods
  130|             stability_score = n_positive / cls.N_SPLITS
  131|             return False, round(stability_score, 4), split_metrics
  132| 
  133|         # ── Stability score (0–1) ─────────────────────────────────────────
  134|         # Reward: low variance + high positive split ratio
  135|         # Penalise: high std, few positive splits
  136|         consistency    = n_positive / len(rr_values)  # fraction of positive splits
  137|         variance_score = max(0.0, 1.0 - std_rr / cls.MAX_RR_STD)
  138|         stability_score = consistency * variance_score
  139|         stability_score = round(min(1.0, max(0.0, stability_score)), 4)
  140| 
  141|         return True, stability_score, split_metrics
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.zone_cosine_searcher:_evaluate_subset  src/bitnet/zone_cosine_searcher.py:289  `def _evaluate_subset(`  - Evaluate a ZoneCandidate over a labelled feature subset.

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


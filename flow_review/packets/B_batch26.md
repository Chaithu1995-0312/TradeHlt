
============================== PACKET B-0234 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0234 (tier B) - root research.ic002_entry_evolution.evaluate_separation:evaluate_all
- Intended behaviour (spec):
  [research.ic002_entry_evolution.evaluate_separation] (authority: src/research/ic002_entry_evolution/evaluate_separation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - IC-002 primary evaluation: path vs static baseline under time-ordered OOS.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _fit_predict_logistic -> _auc -> _perm_p_auc [i]
- Called from: research.ic002_entry_evolution.evaluate_separation:_choose_C_is, research.ic002_entry_evolution.evaluate_separation:evaluate_N

CODE (only these functions are under review; STUBS are context only)
### research.ic002_entry_evolution.evaluate_separation:_fit_predict_logistic  (src/research/ic002_entry_evolution/evaluate_separation.py:96-117)
   96| def _fit_predict_logistic(
   97|     X_tr: np.ndarray,
   98|     y_tr: np.ndarray,
   99|     X_te: np.ndarray,
  100|     C: float,
  101| ) -> np.ndarray:
  102|     from sklearn.linear_model import LogisticRegression
  103|     from sklearn.preprocessing import StandardScaler
  104| 
  105|     scaler = StandardScaler()
  106|     Xtr = scaler.fit_transform(X_tr)
  107|     Xte = scaler.transform(X_te)
  108|     clf = LogisticRegression(
  109|         C=C,
  110|         max_iter=500,
  111|         solver="lbfgs",
  112|         random_state=SEED,
  113|     )
  114|     clf.fit(Xtr, y_tr)
  115|     if hasattr(clf, "predict_proba"):
  116|         return clf.predict_proba(Xte)[:, 1]
  117|     return clf.decision_function(Xte)

### research.ic002_entry_evolution.evaluate_separation:_auc  (src/research/ic002_entry_evolution/evaluate_separation.py:31-61)
   31| def _auc(y_true: np.ndarray, scores: np.ndarray) -> float | None:
   32|     y_true = np.asarray(y_true, dtype=int)
   33|     scores = np.asarray(scores, dtype=float)
   34|     mask = np.isfinite(scores)
   35|     y_true, scores = y_true[mask], scores[mask]
   36|     n_pos = int(y_true.sum())
   37|     n_neg = int(len(y_true) - n_pos)
   38|     if n_pos == 0 or n_neg == 0 or len(y_true) < 2:
   39|         return None
   40|     try:
   41|         from sklearn.metrics import roc_auc_score
   42| 
   43|         return float(roc_auc_score(y_true, scores))
   44|     except Exception:
   45|         # Mann-Whitney fallback
   46|         order = np.argsort(scores)
   47|         ranks = np.empty(len(scores), dtype=float)
   48|         ranks[order] = np.arange(1, len(scores) + 1, dtype=float)
   49|         s_sorted = scores[order]
   50|         i = 0
   51|         while i < len(s_sorted):
   52|             j = i
   53|             while j + 1 < len(s_sorted) and s_sorted[j + 1] == s_sorted[i]:
   54|                 j += 1
   55|             if j > i:
   56|                 avg = (i + 1 + j + 1) / 2.0
   57|                 ranks[order[i : j + 1]] = avg
   58|             i = j + 1
   59|         sum_pos = ranks[y_true == 1].sum()
   60|         u = sum_pos - n_pos * (n_pos + 1) / 2.0
   61|         return float(u / (n_pos * n_neg))

### research.ic002_entry_evolution.evaluate_separation:_perm_p_auc  (src/research/ic002_entry_evolution/evaluate_separation.py:149-163)
  149| def _perm_p_auc(y: np.ndarray, scores: np.ndarray, n_perm: int, seed: int) -> float | None:
  150|     obs = _auc(y, scores)
  151|     if obs is None:
  152|         return None
  153|     rng = np.random.RandomState(seed)
  154|     more = 0
  155|     y_work = y.copy()
  156|     for _ in range(n_perm):
  157|         rng.shuffle(y_work)
  158|         a = _auc(y_work, scores)
  159|         if a is None:
  160|             continue
  161|         if abs(a - 0.5) >= abs(obs - 0.5) - 1e-12:
  162|             more += 1
  163|     return (more + 1) / (n_perm + 1)
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.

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


============================== PACKET B-0235 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0235 (tier B) - root research.ic002_entry_evolution.evaluate_separation:evaluate_all
- Intended behaviour (spec):
  [research.ic002_entry_evolution.evaluate_separation] (authority: src/research/ic002_entry_evolution/evaluate_separation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - IC-002 primary evaluation: path vs static baseline under time-ordered OOS.
  [research.ic002_entry_evolution.io_util] (authority: src/research/ic002_entry_evolution/io_util.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load prereg JSON, entries, OHLCV path resolution, save trajectory batches.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_all -> evaluate_N -> load_batch -> _time_split_indices -> _design_matrix_path -> _design_matrix_static -> _design_matrix_shuffle_path -> _choose_C_is
- Called from: research.ic003_shapes.build_library:build_for_N, research.ic003b_sequence_geometry.build_all:build_all, scripts.research.ic002_evaluate:main, scripts.research.ic003b_derive_information:d1_information_content, scripts.research.ic003b_derive_information:d3_path_morphology

CODE (only these functions are under review; STUBS are context only)
### research.ic002_entry_evolution.evaluate_separation:evaluate_all  (src/research/ic002_entry_evolution/evaluate_separation.py:259-345)
  259| def evaluate_all(out_dir: Path | None = None, n_grid: tuple[int, ...] = N_GRID) -> dict[str, Any]:
  260|     out_dir = out_dir or DEFAULT_OUT
  261|     prereg = load_prereg()
  262|     cells = {}
  263|     for N in n_grid:
  264|         npz = out_dir / f"trajectories_N{N}.npz"
  265|         if not npz.exists():
  266|             cells[str(N)] = {"N": N, "verdict": "INSUFFICIENT", "reason": "missing_batch"}
  267|             continue
  268|         logger.info("evaluate N=%s", N)
  269|         cells[str(N)] = evaluate_N(out_dir, N)
  270| 
  271|     any_supportive = any(c.get("verdict") == "RESEARCH_SUPPORTIVE" for c in cells.values())
  272|     all_reject = all(c.get("verdict") in ("REJECT", "INSUFFICIENT") for c in cells.values())
  273| 
  274|     report = {
  275|         "program": "H-IC002-001",
  276|         "schema_id": prereg.get("schema_id"),
  277|         "status": "RUN_COMPLETE",
  278|         "authority": "research_only",
  279|         "hard_flags": prereg.get("hard_flags"),
  280|         "cells": cells,
  281|         "program_verdict": {
  282|             "any_RESEARCH_SUPPORTIVE": any_supportive,
  283|             "all_reject_or_insufficient": all_reject,
  284|             "recommendation": (
  285|                 "IC-002 shows path information beyond static snapshot (research only; no prod)."
  286|                 if any_supportive
  287|                 else "IC-002 H0 not rejected on primary gates — no new IC value over static baseline; do not reopen IC-001."
  288|             ),
  289|         },
  290|         "production_config_changed": False,
  291|     }
  292| 
  293|     out_dir.mkdir(parents=True, exist_ok=True)
  294|     (out_dir / "report.json").write_text(
  295|         json.dumps(report, indent=2, sort_keys=True, default=str), encoding="utf-8"
  296|     )
  297| 
  298|     lines = [
  299|         "# H-IC002-001 — Entry Evolution Report",
  300|         "",
  301|         "> RESEARCH_ONLY · IC-002 / RC-005 · pre-registered before measurement",
  302|         "",
  303|         f"**Program verdict:** {report['program_verdict']['recommendation']}",
  304|         "",
  305|         "| N | n_oos | AUC_path_OOS | AUC_static_OOS | ΔAUC | perm_p | shuffle_gap_ok | verdict |",
  306|         "|---:|---:|---:|---:|---:|---:|---|---|",
  307|     ]
  308|     for k in sorted(cells, key=lambda x: int(x)):
  309|         c = cells[k]
  310|         lines.append(
  311|             f"| {c.get('N')} | {c.get('n_oos')} | {c.get('AUC_path_OOS')} | "
  312|             f"{c.get('AUC_static_OOS')} | {c.get('delta_AUC_OOS')} | "
  313|             f"{c.get('perm_p_auc_path')} | {c.get('shuffle_gap_ok')} | "
  314|             f"**{c.get('verdict')}** |"
  315|         )
  316|     lines += [
  317|         "",
  318|         "## Gates (frozen)",
  319|         f"- AUC_path_OOS ≥ {AUC_PATH_MIN}",
  320|         f"- ΔAUC ≥ {DELTA_AUC_MIN}",
  321|         f"- n_oos ≥ {MIN_N_OOS}",
  322|         f"- perm p ≤ 0.05, shuffle-path gap ≥ {SHUFFLE_PATH_GAP_MIN}",
  323|         "",
  324|         "## Explicit non-actions",
  325|         "- No production config change",
  326|         "- No new engines",
  327|         "- Static-only ML is not IC-002",
  328|         "",
  329|     ]
  330|     (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
  331| 
  332|     # update prereg status
  333|     prereg_path = (
  334|         Path(__file__).resolve().parents[3]
  335|         / "docs"
  336|         / "research-readiness"
  337|         / "h-ic002-entry-evolution-experiment-definition.json"
  338|     )
  339|     if prereg_path.exists():
  340|         prereg["status"] = "RUN_COMPLETE"
  341|         prereg["run_artifacts"] = str(out_dir)
  342|         prereg["run_verdict"] = report["program_verdict"]
  343|         prereg_path.write_text(json.dumps(prereg, indent=2) + "\n", encoding="utf-8")
  344| 
  345|     return report

### research.ic002_entry_evolution.evaluate_separation:evaluate_N  (src/research/ic002_entry_evolution/evaluate_separation.py:166-256)
  166| def evaluate_N(out_dir: Path, N: int) -> dict[str, Any]:
  167|     batch = load_batch(out_dir, N)
  168|     Z = np.asarray(batch.Z, dtype=np.float64)
  169|     X0 = np.asarray(batch.X0, dtype=np.float64)
  170|     y = np.asarray(batch.y, dtype=int)
  171|     n = len(y)
  172|     if n == 0:
  173|         return {"N": N, "verdict": "INSUFFICIENT", "reason": "no_trajectories"}
  174| 
  175|     is_idx, oos_idx = _time_split_indices(batch.timestamps, batch.entry_indices, OOS_SPLIT)
  176|     n_oos = len(oos_idx)
  177| 
  178|     X_path = _design_matrix_path(Z)
  179|     X_static = _design_matrix_static(X0, N)
  180|     rng = random.Random(SEED + N)
  181|     X_shuf = _design_matrix_shuffle_path(Z, rng)
  182| 
  183|     # sanitize non-finite
  184|     for X in (X_path, X_static, X_shuf):
  185|         X[~np.isfinite(X)] = 0.0
  186| 
  187|     C_path = _choose_C_is(X_path, y, is_idx, LOGISTIC_C_IS_GRID)
  188|     C_static = _choose_C_is(X_static, y, is_idx, LOGISTIC_C_IS_GRID)
  189| 
  190|     def eval_pair(X, C):
  191|         scores_is = _fit_predict_logistic(X[is_idx], y[is_idx], X[is_idx], C)
  192|         scores_oos = _fit_predict_logistic(X[is_idx], y[is_idx], X[oos_idx], C)
  193|         return _auc(y[is_idx], scores_is), _auc(y[oos_idx], scores_oos), scores_oos
  194| 
  195|     auc_path_is, auc_path_oos, scores_path_oos = eval_pair(X_path, C_path)
  196|     auc_static_is, auc_static_oos, _ = eval_pair(X_static, C_static)
  197|     _, auc_shuf_oos, _ = eval_pair(X_shuf, C_path)
  198| 
  199|     delta = None
  200|     if auc_path_oos is not None and auc_static_oos is not None:
  201|         delta = auc_path_oos - auc_static_oos
  202| 
  203|     perm_p = None
  204|     if scores_path_oos is not None and n_oos >= 20:
  205|         perm_p = _perm_p_auc(y[oos_idx], scores_path_oos, N_PERM, SEED + 17 * N)
  206| 
  207|     retention_ok = False
  208|     if auc_path_is is not None and auc_path_oos is not None and auc_path_is > 0.52:
  209|         retention_ok = (auc_path_oos / auc_path_is) >= 0.85 if auc_path_is > 0 else False
  210| 
  211|     shuffle_gap_ok = False
  212|     if auc_path_oos is not None and auc_shuf_oos is not None:
  213|         shuffle_gap_ok = (auc_path_oos - auc_shuf_oos) >= SHUFFLE_PATH_GAP_MIN
  214| 
  215|     # verdict
  216|     if n_oos < MIN_N_OOS:
  217|         verdict = "INSUFFICIENT"
  218|     elif (
  219|         auc_path_oos is not None
  220|         and delta is not None
  221|         and auc_path_oos >= AUC_PATH_MIN
  222|         and delta >= DELTA_AUC_MIN
  223|         and retention_ok
  224|         and perm_p is not None
  225|         and perm_p <= 0.05
  226|         and shuffle_gap_ok
  227|     ):
  228|         verdict = "RESEARCH_SUPPORTIVE"
  229|     else:
  230|         verdict = "REJECT"
  231| 
  232|     return {
  233|         "N": N,
  234|         "n": n,
  235|         "n_is": len(is_idx),
  236|         "n_oos": n_oos,
  237|         "base_rate": float(y.mean()),
  238|         "C_path": C_path,
  239|         "C_static": C_static,
  240|         "AUC_path_IS": auc_path_is,
  241|         "AUC_path_OOS": auc_path_oos,
  242|         "AUC_static_IS": auc_static_is,
  243|         "AUC_static_OOS": auc_static_oos,
  244|         "AUC_shuffle_path_OOS": auc_shuf_oos,
  245|         "delta_AUC_OOS": delta,
  246|         "perm_p_auc_path": perm_p,
  247|         "retention_ok": retention_ok,
  248|         "shuffle_gap_ok": shuffle_gap_ok,
  249|         "verdict": verdict,
  250|         "gates": {
  251|             "min_n_oos": MIN_N_OOS,
  252|             "auc_path_min": AUC_PATH_MIN,
  253|             "delta_auc_min": DELTA_AUC_MIN,
  254|             "shuffle_path_gap_min": SHUFFLE_PATH_GAP_MIN,
  255|         },
  256|     }

### research.ic002_entry_evolution.io_util:load_batch  (src/research/ic002_entry_evolution/io_util.py:115-152)
  115| def load_batch(out_dir: Path, N: int) -> TrajectoryBatch:
  116|     npz_path = out_dir / f"trajectories_N{N}.npz"
  117|     meta_path = out_dir / f"trajectories_N{N}_meta.jsonl"
  118|     data = np.load(npz_path, allow_pickle=True)
  119|     trade_ids: list[str] = []
  120|     timestamps: list[str] = []
  121|     families: list[str] = []
  122|     directions: list[str] = []
  123|     outcomes: list[str] = []
  124|     y: list[int] = []
  125|     entry_indices: list[int] = []
  126|     with open(meta_path, encoding="utf-8") as f:
  127|         for line in f:
  128|             o = json.loads(line)
  129|             trade_ids.append(o["trade_id"])
  130|             timestamps.append(o.get("timestamp", ""))
  131|             families.append(o.get("family", ""))
  132|             directions.append(o.get("direction", ""))
  133|             outcomes.append(o.get("outcome", ""))
  134|             y.append(int(o["y"]))
  135|             entry_indices.append(int(o["entry_index"]))
  136|     fids = tuple(str(x) for x in data["feature_ids"].tolist())
  137|     if fids != TRAJECTORY_FEATURE_IDS:
  138|         # allow load but warn via assert soft
  139|         pass
  140|     return TrajectoryBatch(
  141|         N=N,
  142|         feature_ids=fids if fids else TRAJECTORY_FEATURE_IDS,
  143|         trade_ids=trade_ids,
  144|         entry_indices=entry_indices,
  145|         timestamps=timestamps,
  146|         families=families,
  147|         directions=directions,
  148|         y=y,
  149|         outcomes=outcomes,
  150|         Z=data["Z"],
  151|         X0=data["X0"],
  152|     )

### research.ic002_entry_evolution.evaluate_separation:_time_split_indices  (src/research/ic002_entry_evolution/evaluate_separation.py:64-73)
   64| def _time_split_indices(timestamps: list[str], entry_indices: list[int], oos_split: float):
   65|     # sort by timestamp then entry_index
   66|     order = sorted(
   67|         range(len(entry_indices)),
   68|         key=lambda i: (timestamps[i] or "", entry_indices[i]),
   69|     )
   70|     cut = int(round(len(order) * (1.0 - oos_split)))
   71|     is_idx = order[:cut]
   72|     oos_idx = order[cut:]
   73|     return is_idx, oos_idx

### research.ic002_entry_evolution.evaluate_separation:_design_matrix_shuffle_path  (src/research/ic002_entry_evolution/evaluate_separation.py:86-93)
   86| def _design_matrix_shuffle_path(Z: np.ndarray, rng: random.Random) -> np.ndarray:
   87|     Zs = Z.copy()
   88|     n, N, D = Zs.shape
   89|     for i in range(n):
   90|         perm = list(range(N))
   91|         rng.shuffle(perm)
   92|         Zs[i] = Zs[i, perm, :]
   93|     return Zs.reshape(n, N * D)

### research.ic002_entry_evolution.evaluate_separation:_choose_C_is  (src/research/ic002_entry_evolution/evaluate_separation.py:120-146)
  120| def _choose_C_is(
  121|     X: np.ndarray, y: np.ndarray, is_idx: list[int], C_grid: tuple[float, ...]
  122| ) -> float:
  123|     """Pick C on IS via internal 3-fold time order on IS only (no OOS leak)."""
  124|     from sklearn.model_selection import KFold
  125| 
  126|     if len(is_idx) < 60:
  127|         return 1.0
  128|     Xis = X[is_idx]
  129|     yis = y[is_idx]
  130|     best_C, best_auc = 1.0, -1.0
  131|     kf = KFold(n_splits=3, shuffle=False)
  132|     for C in C_grid:
  133|         fold_aucs = []
  134|         for tr, te in kf.split(Xis):
  135|             if yis[tr].sum() == 0 or yis[tr].sum() == len(tr):
  136|                 continue
  137|             if yis[te].sum() == 0 or yis[te].sum() == len(te):
  138|                 continue
  139|             scores = _fit_predict_logistic(Xis[tr], yis[tr], Xis[te], C)
  140|             a = _auc(yis[te], scores)
  141|             if a is not None:
  142|                 fold_aucs.append(a)
  143|         m = float(np.mean(fold_aucs)) if fold_aucs else -1.0
  144|         if m > best_auc:
  145|             best_auc, best_C = m, C
  146|     return best_C
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic002_entry_evolution.io_util:load_prereg  src/research/ic002_entry_evolution/io_util.py:23  `def load_prereg() -> dict[str, Any]:`
- research.ic002_entry_evolution.evaluate_separation:_fit_predict_logistic  src/research/ic002_entry_evolution/evaluate_separation.py:96  `def _fit_predict_logistic(`
- research.ic002_entry_evolution.evaluate_separation:_auc  src/research/ic002_entry_evolution/evaluate_separation.py:31  `def _auc(y_true: np.ndarray, scores: np.ndarray) -> float | None:`
- research.ic002_entry_evolution.evaluate_separation:_perm_p_auc  src/research/ic002_entry_evolution/evaluate_separation.py:149  `def _perm_p_auc(y: np.ndarray, scores: np.ndarray, n_perm: int, seed: int) -> float | None:`
TRIVIAL (omitted, <= 4 lines): _design_matrix_path, _design_matrix_static

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.ic002_entry_evolution.schema.TrajectoryBatch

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


============================== PACKET B-0237 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0237 (tier B) - root research.ic003_shapes.build_library:build_all
- Intended behaviour (spec):
  [research.ic002_entry_evolution.io_util] (authority: src/research/ic002_entry_evolution/io_util.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load prereg JSON, entries, OHLCV path resolution, save trajectory batches.
  [research.ic003_shapes.build_library] (authority: src/research/ic003_shapes/build_library.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Build IC-003 shape library from IC-002 trajectory batches.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _write_library_md -> sha256_file [i] -> repo_root [i]
- Called from: research.ic003_shapes.build_library:build_all, research.ic003b_sequence_geometry.build_all:build_all

CODE (only these functions are under review; STUBS are context only)
### research.ic003_shapes.build_library:_write_library_md  (src/research/ic003_shapes/build_library.py:331-383)
  331| def _write_library_md(results: dict[str, Any], out_dir: Path) -> None:
  332|     lines = [
  333|         "# IC-003 Shape Library",
  334|         "",
  335|         "> DESCRIPTIVE / RESEARCH_ONLY — information not authority (§6.5).",
  336|         "> Shapes are post-entry path prototypes (IC-002). **Not** entry-time filters.",
  337|         "> Stories document shapes; they never create membership.",
  338|         "",
  339|         f"**Program:** H-IC003-001 · overall: **{results.get('program_verdict', {}).get('summary', '')}**",
  340|         "",
  341|     ]
  342|     for key in sorted(results.get("by_N", {}), key=lambda x: (results["by_N"][x].get("role", ""), int(x))):
  343|         r = results["by_N"][key]
  344|         lines.append(f"## N={r['N']} ({r.get('role')}) — **{r.get('verdict')}** · k*={r.get('k_star')}")
  345|         lines.append("")
  346|         g = r.get("gates") or {}
  347|         lines.append(
  348|             f"G1 sse_ratio={g.get('G1_compactness', {}).get('sse_ratio')} "
  349|             f"G2 sil={g.get('G2_silhouette', {}).get('silhouette')} "
  350|             f"G3 ok={g.get('G3_oos_distance', {}).get('ok')} "
  351|             f"G4 ok={g.get('G4_min_n', {}).get('ok')}"
  352|         )
  353|         lines.append("")
  354|         lines.append("| shape_id | n_is | n_oos | tp_oos | medoid |")
  355|         lines.append("|----------|-----:|------:|-------:|--------|")
  356|         for s in r.get("shapes") or []:
  357|             lines.append(
  358|                 f"| `{s['shape_id']}` | {s['n_is']} | {s['n_oos']} | "
  359|                 f"{s.get('tp_rate_oos')} | `{s.get('medoid_trade_id')}` |"
  360|             )
  361|         lines.append("")
  362|         if r.get("purity_notes"):
  363|             lines.append("### Purity notes (diagnostic only)")
  364|             for p in r["purity_notes"]:
  365|                 lines.append(f"- {p}")
  366|             lines.append("")
  367|         for s in r.get("shapes") or []:
  368|             lines.append(f"### `{s['shape_id']}`")
  369|             lines.append("")
  370|             lines.append(f"- mix_oos: `{s.get('outcome_mix_oos')}`")
  371|             lines.append(f"- reps_is: {s.get('representative_trade_ids_is')}")
  372|             mp = s.get("mean_path_key_dims") or {}
  373|             if mp:
  374|                 lines.append(f"- mean_path (key dims): `{json.dumps(mp)}`")
  375|             lines.append("")
  376|     lines += [
  377|         "## Explicit non-actions",
  378|         "- Do not use shape_id as live entry filter",
  379|         "- Do not promote purity to expectancy authority",
  380|         "- No new engines / fusion / config",
  381|         "",
  382|     ]
  383|     (out_dir / "SHAPE_LIBRARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

### research.ic002_entry_evolution.io_util:sha256_file  (src/research/ic002_entry_evolution/io_util.py:50-55)
   50| def sha256_file(path: Path) -> str:
   51|     h = hashlib.sha256()
   52|     with open(path, "rb") as f:
   53|         for chunk in iter(lambda: f.read(1 << 20), b""):
   54|             h.update(chunk)
   55|     return h.hexdigest()
TRIVIAL (omitted, <= 4 lines): repo_root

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


============================== PACKET B-0238 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0238 (tier B) - root research.ic003_shapes.build_library:build_all
- Intended behaviour (spec):
  [research.ic003_shapes.build_library] (authority: src/research/ic003_shapes/build_library.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Build IC-003 shape library from IC-002 trajectory batches.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_all -> build_for_N -> _flat -> _time_split -> _select_k -> _sse -> _tp_rate -> _outcome_mix
- Called from: scripts.research.ic003_build_shape_library:main

CODE (only these functions are under review; STUBS are context only)
### research.ic003_shapes.build_library:build_all  (src/research/ic003_shapes/build_library.py:386-603)
  386| def build_all(
  387|     *,
  388|     ic002_dir: Path | None = None,
  389|     out_dir: Path | None = None,
  390|     primary_N: tuple[int, ...] = PRIMARY_N,
  391|     diagnostic_N: tuple[int, ...] = DIAGNOSTIC_N,
  392| ) -> dict[str, Any]:
  393|     ic002_dir = ic002_dir or DEFAULT_IC002
  394|     out_dir = out_dir or DEFAULT_OUT
  395|     out_dir.mkdir(parents=True, exist_ok=True)
  396| 
  397|     by_N: dict[str, Any] = {}
  398|     for N in primary_N:
  399|         logger.info("primary N=%s", N)
  400|         by_N[str(N)] = build_for_N(ic002_dir, N, role="primary")
  401|     for N in diagnostic_N:
  402|         logger.info("diagnostic N=%s", N)
  403|         by_N[str(N)] = build_for_N(ic002_dir, N, role="diagnostic")
  404| 
  405|     # G5: write docs
  406|     for N, r in by_N.items():
  407|         if r.get("verdict") == "INSUFFICIENT":
  408|             continue
  409|         r["gates"]["G5_inspectability"] = {"ok": True}
  410|         # re-evaluate geometry_ok with G5
  411|         g = r["gates"]
  412|         r["geometry_ok"] = (
  413|             g["G1_compactness"]["ok"]
  414|             and g["G2_silhouette"]["ok"]
  415|             and g["G3_oos_distance"]["ok"]
  416|             and g["G4_min_n"]["ok"]
  417|             and g["G5_inspectability"]["ok"]
  418|         )
  419|         if r.get("role") == "primary":
  420|             r["verdict"] = "LIBRARY_OK" if r["geometry_ok"] else "LIBRARY_FAIL"
  421|         else:
  422|             r["verdict"] = (
  423|                 "LIBRARY_OK_DIAGNOSTIC" if r["geometry_ok"] else "LIBRARY_FAIL_DIAGNOSTIC"
  424|             )
  425| 
  426|         # write per-N shapes + assignments
  427|         (out_dir / f"shapes_N{N}_k{r.get('k_star')}.json").write_text(
  428|             json.dumps(
  429|                 {k: r[k] for k in r if k != "assignments"},
  430|                 indent=2,
  431|                 sort_keys=True,
  432|                 default=str,
  433|             ),
  434|             encoding="utf-8",
  435|         )
  436|         with open(out_dir / f"assignment_N{N}.jsonl", "w", encoding="utf-8") as f:
  437|             for a in r.get("assignments") or []:
  438|                 f.write(json.dumps(a, sort_keys=True) + "\n")
  439| 
  440|     primary_verdicts = {
  441|         str(N): by_N[str(N)].get("verdict") for N in primary_N if str(N) in by_N
  442|     }
  443|     primary_ok = all(v == "LIBRARY_OK" for v in primary_verdicts.values()) and bool(
  444|         primary_verdicts
  445|     )
  446|     primary_partial = any(v == "LIBRARY_OK" for v in primary_verdicts.values()) and not primary_ok
  447|     any_purity = any(by_N[str(N)].get("purity_notes") for N in primary_N if str(N) in by_N)
  448| 
  449|     if primary_ok:
  450|         summary = "LIBRARY_OK on all primary N"
  451|         rec = (
  452|             "Descriptive shape library usable for IC-003; no production/entry filters. "
  453|             "Optional narratives after review."
  454|         )
  455|     elif primary_partial:
  456|         summary = (
  457|             "PARTIAL: LIBRARY_OK on some primary N only "
  458|             + str(primary_verdicts)
  459|         )
  460|         rec = (
  461|             "Use LIBRARY_OK horizons only as descriptive prototypes; "
  462|             "do not claim full multi-N ontology. No production/entry filters."
  463|         )
  464|     else:
  465|         summary = "LIBRARY_FAIL on all primary N"
  466|         rec = "Shape library failed geometry gates; do not treat prototypes as stable ontology."
  467|     if any_purity:
  468|         summary += "; PURITY_NOTE present (diagnostic only)"
  469| 
  470|     program_verdict = {
  471|         "primary_LIBRARY_OK": primary_ok,
  472|         "primary_PARTIAL": primary_partial,
  473|         "primary_verdicts": primary_verdicts,
  474|         "g1_max": G1_SSE_RATIO_MAX,
  475|         "amendment": "A1_G1_0.90" if abs(G1_SSE_RATIO_MAX - 0.90) < 1e-9 else None,
  476|         "any_PURITY_NOTE": any_purity,
  477|         "summary": summary,
  478|         "recommendation": rec,
  479|     }
  480| 
  481|     # representatives jsonl
  482|     with open(out_dir / "representative_shapes.jsonl", "w", encoding="utf-8") as f:
  483|         for N in list(primary_N) + list(diagnostic_N):
  484|             r = by_N.get(str(N)) or {}
  485|             for s in r.get("shapes") or []:
  486|                 f.write(
  487|                     json.dumps(
  488|                         {
  489|                             "shape_id": s["shape_id"],
  490|                             "role": r.get("role"),
  491|                             "N": N,
  492|                             "medoid_trade_id": s.get("medoid_trade_id"),
  493|                             "representatives_is": s.get("representative_trade_ids_is"),
  494|                             "representatives_oos": s.get("representative_trade_ids_oos"),
  495|                             "tp_rate_oos": s.get("tp_rate_oos"),
  496|                             "outcome_mix_oos": s.get("outcome_mix_oos"),
  497|                             "mean_path_key_dims": s.get("mean_path_key_dims"),
  498|                             "authority": "descriptive_only",
  499|                         },
  500|                         sort_keys=True,
  501|                     )
  502|                     + "\n"
  503|                 )
  504| 
  505|     results = {
  506|         "program": "H-IC003-001",
  507|         "status": "RUN_COMPLETE",
  508|         "authority": "research_only",
  509|         "by_N": {k: {kk: vv for kk, vv in v.items() if kk != "assignments"} for k, v in by_N.items()},
  510|         "program_verdict": program_verdict,
  511|         "production_config_changed": False,
  512|         "hard_flags": {
  513|             "ENTRY_TIME_SHAPE_FILTERS": False,
  514|             "EXPECTANCY_PROMOTE_FROM_PURITY": False,
  515|             "NEW_ENGINES": False,
  516|         },
  517|     }
  518| 
  519|     # strip centers from report file size? keep in shapes json already
  520|     for v in results["by_N"].values():
  521|         v.pop("centers_scaled", None)
  522| 
  523|     (out_dir / "report.json").write_text(
  524|         json.dumps(results, indent=2, sort_keys=True, default=str), encoding="utf-8"
  525|     )
  526|     _write_library_md(results, out_dir)
  527| 
  528|     report_lines = [
  529|         "# H-IC003-001 — Shape Library Report",
  530|         "",
  531|         "> RESEARCH_ONLY · IC-003 · pre-registered before measurement",
  532|         "",
  533|         f"**Verdict:** {program_verdict['summary']}",
  534|         "",
  535|         program_verdict["recommendation"],
  536|         "",
  537|         "| N | role | k* | verdict | G1 sse | G2 sil | G3 | G4 | purity notes |",
  538|         "|---:|------|---:|---------|-------:|-------:|----|----|--------------|",
  539|     ]
  540|     for k in sorted(results["by_N"], key=lambda x: int(x)):
  541|         r = results["by_N"][k]
  542|         g = r.get("gates") or {}
  543|         report_lines.append(
  544|             f"| {r.get('N')} | {r.get('role')} | {r.get('k_star')} | **{r.get('verdict')}** | "
  545|             f"{g.get('G1_compactness', {}).get('sse_ratio')} | "
  546|             f"{g.get('G2_silhouette', {}).get('silhouette')} | "
  547|             f"{g.get('G3_oos_distance', {}).get('ok')} | "
  548|             f"{g.get('G4_min_n', {}).get('ok')} | {len(r.get('purity_notes') or [])} |"
  549|         )
  550|     report_lines += [
  551|         "",
  552|         "## Epistemic note",
  553|         "",
  554|         "Shapes describe **post-entry path geometry** (IC-002). They are not entry-time signals.",
  555|         "PURITY_NOTE flags concurrent path–outcome association, not promotable expectancy.",
  556|         "",
  557|         f"Library: `{out_dir / 'SHAPE_LIBRARY.md'}`",
  558|         "",
  559|     ]
  560|     (out_dir / "REPORT.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
  561| 
  562|     # pins
  563|     pins = {}
  564|     for N in list(primary_N) + list(diagnostic_N):
  565|         npz = ic002_dir / f"trajectories_N{N}.npz"
  566|         if npz.exists():
  567|             pins[f"N{N}"] = sha256_file(npz)
  568|     manifest = {
  569|         "program": "H-IC003-001",
  570|         "ic002_dir": str(ic002_dir),
  571|         "trajectory_sha256": pins,
  572|         "program_verdict": program_verdict,
  573|         "primary_N": list(primary_N),
  574|         "diagnostic_N": list(diagnostic_N),
  575|     }
  576|     (out_dir / "manifest.json").write_text(
  577|         json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
  578|     )
  579| 
  580|     # stub narratives doc under docs (allowed after library)
  581|     narr = repo_root() / "docs" / "research-readiness" / "ic-003-shape-narratives.md"
  582|     if not narr.exists() or "AUTO-STUB" in narr.read_text(encoding="utf-8"):
  583|         nlines = [
  584|             "# IC-003 Shape Narratives (stubs)",
  585|             "",
  586|             "> AUTO-STUB · DESCRIPTIVE only · fill after human review of SHAPE_LIBRARY.md",
  587|             "> Narratives document shapes; they never change membership.",
  588|             "",
  589|         ]
  590|         for k in sorted(results["by_N"], key=lambda x: int(x)):
  591|             r = results["by_N"][k]
  592|             if r.get("role") != "primary":
  593|                 continue
  594|             for s in r.get("shapes") or []:
  595|                 nlines.append(f"## `{s['shape_id']}`")
  596|                 nlines.append("")
  597|                 nlines.append(f"- medoid: `{s.get('medoid_trade_id')}`")
  598|                 nlines.append(f"- tp_oos: {s.get('tp_rate_oos')}")
  599|                 nlines.append("- narrative: **TBD** (path geometry description)")
  600|                 nlines.append("")
  601|         narr.write_text("\n".join(nlines) + "\n", encoding="utf-8")
  602| 
  603|     return results

### research.ic003_shapes.build_library:build_for_N  (src/research/ic003_shapes/build_library.py:105-328)
  105| def build_for_N(
  106|     ic002_dir: Path,
  107|     N: int,
  108|     *,
  109|     role: str = "primary",
  110| ) -> dict[str, Any]:
  111|     from sklearn.cluster import MiniBatchKMeans
  112|     from sklearn.metrics import silhouette_score
  113|     from sklearn.preprocessing import StandardScaler
  114| 
  115|     batch = load_batch(ic002_dir, N)
  116|     Z = np.asarray(batch.Z, dtype=np.float64)
  117|     Z[~np.isfinite(Z)] = 0.0
  118|     X = _flat(Z)
  119|     y_outcomes = batch.outcomes
  120|     is_idx, oos_idx = _time_split(batch.timestamps, batch.entry_indices, OOS_SPLIT)
  121| 
  122|     if len(is_idx) < max(K_GRID) + 10:
  123|         return {
  124|             "N": N,
  125|             "role": role,
  126|             "verdict": "INSUFFICIENT",
  127|             "reason": "IS too small",
  128|         }
  129| 
  130|     scaler = StandardScaler()
  131|     X_is = scaler.fit_transform(X[is_idx])
  132|     X_all = scaler.transform(X)
  133| 
  134|     k_star, sil_by_k = _select_k(X_is)
  135|     km = MiniBatchKMeans(
  136|         n_clusters=k_star,
  137|         random_state=SEED,
  138|         n_init=N_INIT,
  139|         batch_size=min(2048, len(X_is)),
  140|     )
  141|     labels_is = km.fit_predict(X_is)
  142|     centers = km.cluster_centers_
  143|     labels_all = km.predict(X_all)
  144| 
  145|     # map labels_all: need labels for all points in original order
  146|     # X_all is already all points scaled; labels_all[i] corresponds to trade i
  147|     # But we fit only on IS reindexed — predict on full X_all is correct
  148| 
  149|     # G1 compactness
  150|     global_center = X_is.mean(axis=0, keepdims=True)
  151|     sse_global = float(np.sum((X_is - global_center) ** 2))
  152|     sse_within = _sse(X_is, labels_is, centers)
  153|     sse_ratio = sse_within / sse_global if sse_global > 0 else 1.0
  154|     g1_ok = sse_ratio <= G1_SSE_RATIO_MAX
  155| 
  156|     # G2 silhouette on IS (subsample)
  157|     rng = np.random.RandomState(SEED)
  158|     if len(X_is) > SILHOUETTE_SUBSAMPLE:
  159|         sub = rng.choice(len(X_is), size=SILHOUETTE_SUBSAMPLE, replace=False)
  160|         sil = float(
  161|             silhouette_score(
  162|                 X_is[sub],
  163|                 labels_is[sub],
  164|                 sample_size=min(5000, len(sub)),
  165|                 random_state=SEED,
  166|             )
  167|         )
  168|     else:
  169|         sil = float(
  170|             silhouette_score(
  171|                 X_is,
  172|                 labels_is,
  173|                 sample_size=min(5000, len(X_is)),
  174|                 random_state=SEED,
  175|             )
  176|         )
  177|     g2_ok = sil >= G2_SILHOUETTE_MIN
  178| 
  179|     # per-shape membership
  180|     is_set = set(is_idx)
  181|     oos_set = set(oos_idx)
  182|     shapes: list[dict[str, Any]] = []
  183|     g4_ok = True
  184|     purity_flags: list[str] = []
  185| 
  186|     # distances IS for G3
  187|     is_dists = np.linalg.norm(X_is - centers[labels_is], axis=1)
  188|     # for each cluster, IS distance distribution
  189|     cluster_is_dist: dict[int, np.ndarray] = {}
  190|     for c in range(k_star):
  191|         cluster_is_dist[c] = is_dists[labels_is == c]
  192| 
  193|     global_tp = _tp_rate(y_outcomes, list(range(len(y_outcomes))))
  194|     g3_scores: list[float] = []
  195| 
  196|     fids = list(batch.feature_ids) if batch.feature_ids else list(TRAJECTORY_FEATURE_IDS)
  197|     key_idx = [fids.index(n) for n in KEY_FEATURE_NAMES if n in fids]
  198| 
  199|     for c in range(k_star):
  200|         members = [i for i in range(len(labels_all)) if int(labels_all[i]) == c]
  201|         mem_is = [i for i in members if i in is_set]
  202|         mem_oos = [i for i in members if i in oos_set]
  203|         if len(mem_is) < G4_MIN_N_IS or len(mem_oos) < G4_MIN_N_OOS:
  204|             g4_ok = False
  205| 
  206|         # medoid among IS
  207|         if mem_is:
  208|             # distances in scaled space for IS members
  209|             Xi = X_all[mem_is]
  210|             d = np.linalg.norm(Xi - centers[c], axis=1)
  211|             medoid_local = int(np.argmin(d))
  212|             medoid_i = mem_is[medoid_local]
  213|         else:
  214|             medoid_i = members[0] if members else -1
  215| 
  216|         # G3: OOS vs IS centroid-distance (robust scale; avoid 1/ε explosions)
  217|         if mem_oos and len(cluster_is_dist.get(c, [])) >= 5:
  218|             is_d = cluster_is_dist[c]
  219|             mu = float(np.median(is_d))
  220|             mad = float(np.median(np.abs(is_d - mu)))
  221|             sd = float(np.std(is_d))
  222|             scale = max(sd, 1.4826 * mad, 1e-3)
  223|             oos_d = np.linalg.norm(X_all[mem_oos] - centers[c], axis=1)
  224|             med_oos = float(np.median(oos_d))
  225|             z_mean = (med_oos - mu) / scale
  226|             g3_scores.append(z_mean)
  227|         else:
  228|             g3_scores.append(0.0)
  229| 
  230|         # mean path for key dims: average Z over members_is
  231|         mean_path: dict[str, list[float]] = {}
  232|         if mem_is and key_idx:
  233|             Zm = Z[mem_is]  # (m, N, D)
  234|             for di, name in zip(key_idx, [fids[j] for j in key_idx]):
  235|                 mean_path[name] = np.mean(Zm[:, :, di], axis=0).round(4).tolist()
  236| 
  237|         # representatives: top-5 nearest IS, top-3 nearest OOS
  238|         def nearest(ids: list[int], k: int) -> list[str]:
  239|             if not ids:
  240|                 return []
  241|             d = np.linalg.norm(X_all[ids] - centers[c], axis=1)
  242|             order = np.argsort(d)[:k]
  243|             return [batch.trade_ids[ids[j]] for j in order]
  244| 
  245|         tp_oos = _tp_rate(y_outcomes, mem_oos)
  246|         if (
  247|             tp_oos is not None
  248|             and global_tp is not None
  249|             and len(mem_oos) >= PURITY_MIN_N_OOS
  250|             and abs(tp_oos - global_tp) * 100 >= PURITY_DELTA_PP
  251|         ):
  252|             purity_flags.append(
  253|                 f"N{N}_k{k_star}_s{c:02d}: tp_oos={tp_oos:.3f} vs global={global_tp:.3f}"
  254|             )
  255| 
  256|         shape_id = f"N{N}_k{k_star}_s{c:02d}"
  257|         shapes.append(
  258|             {
  259|                 "shape_id": shape_id,
  260|                 "N": N,
  261|                 "k": k_star,
  262|                 "cluster": c,
  263|                 "n_is": len(mem_is),
  264|                 "n_oos": len(mem_oos),
  265|                 "n_total": len(members),
  266|                 "medoid_trade_id": batch.trade_ids[medoid_i] if medoid_i >= 0 else None,
  267|                 "outcome_mix_is": _outcome_mix(y_outcomes, mem_is),
  268|                 "outcome_mix_oos": _outcome_mix(y_outcomes, mem_oos),
  269|                 "tp_rate_is": _tp_rate(y_outcomes, mem_is),
  270|                 "tp_rate_oos": tp_oos,
  271|                 "mean_path_key_dims": mean_path,
  272|                 "representative_trade_ids_is": nearest(mem_is, 5),
  273|                 "representative_trade_ids_oos": nearest(mem_oos, 3),
  274|                 "centroid_scaled_norm": float(np.linalg.norm(centers[c])),
  275|             }
  276|         )
  277| 
  278|     # Pass if no shape's OOS distance mean is >2σ (or relative mean >3× when degenerate)
  279|     g3_ok = all(z <= 2.0 for z in g3_scores) if g3_scores else False
  280| 
  281|     gates = {
  282|         "G1_compactness": {"sse_ratio": round(sse_ratio, 4), "ok": g1_ok, "max": G1_SSE_RATIO_MAX},
  283|         "G2_silhouette": {"silhouette": round(sil, 4), "ok": g2_ok, "min": G2_SILHOUETTE_MIN},
  284|         "G3_oos_distance": {"mean_z_per_shape": [round(z, 4) for z in g3_scores], "ok": g3_ok},
  285|         "G4_min_n": {"ok": g4_ok, "min_is": G4_MIN_N_IS, "min_oos": G4_MIN_N_OOS},
  286|         "G5_inspectability": {"ok": True},  # set True when docs written by caller
  287|     }
  288|     geometry_ok = g1_ok and g2_ok and g3_ok and g4_ok
  289| 
  290|     verdict = "LIBRARY_OK" if geometry_ok else "LIBRARY_FAIL"
  291|     if geometry_ok and purity_flags:
  292|         # primary verdict stays LIBRARY_OK; purity is a note
  293|         pass
  294| 
  295|     # assignments
  296|     assignments = []
  297|     for i, tid in enumerate(batch.trade_ids):
  298|         c = int(labels_all[i])
  299|         assignments.append(
  300|             {
  301|                 "trade_id": tid,
  302|                 "shape_id": f"N{N}_k{k_star}_s{c:02d}",
  303|                 "cluster": c,
  304|                 "split": "IS" if i in is_set else "OOS",
  305|                 "outcome": y_outcomes[i],
  306|                 "entry_index": batch.entry_indices[i],
  307|                 "family": batch.families[i],
  308|                 "direction": batch.directions[i],
  309|             }
  310|         )
  311| 
  312|     return {
  313|         "N": N,
  314|         "role": role,
  315|         "k_star": k_star,
  316|         "silhouette_by_k": {str(k): round(v, 4) for k, v in sil_by_k.items()},
  317|         "n": len(batch.trade_ids),
  318|         "n_is": len(is_idx),
  319|         "n_oos": len(oos_idx),
  320|         "global_tp_rate": global_tp,
  321|         "gates": gates,
  322|         "geometry_ok": geometry_ok,
  323|         "verdict": verdict,
  324|         "purity_notes": purity_flags,
  325|         "shapes": shapes,
  326|         "assignments": assignments,
  327|         "centers_scaled": centers.tolist(),
  328|     }

### research.ic003_shapes.build_library:_time_split  (src/research/ic003_shapes/build_library.py:37-43)
   37| def _time_split(timestamps: list[str], entry_indices: list[int], oos_split: float):
   38|     order = sorted(
   39|         range(len(entry_indices)),
   40|         key=lambda i: (timestamps[i] or "", entry_indices[i]),
   41|     )
   42|     cut = int(round(len(order) * (1.0 - oos_split)))
   43|     return order[:cut], order[cut:]

### research.ic003_shapes.build_library:_select_k  (src/research/ic003_shapes/build_library.py:71-102)
   71| def _select_k(X_is: np.ndarray) -> tuple[int, dict[int, float]]:
   72|     from sklearn.cluster import MiniBatchKMeans
   73|     from sklearn.metrics import silhouette_score
   74| 
   75|     rng = np.random.RandomState(SEED)
   76|     n = len(X_is)
   77|     if n > SILHOUETTE_SUBSAMPLE:
   78|         sub = rng.choice(n, size=SILHOUETTE_SUBSAMPLE, replace=False)
   79|         Xs = X_is[sub]
   80|     else:
   81|         Xs = X_is
   82| 
   83|     scores: dict[int, float] = {}
   84|     best_k, best_s = K_GRID[0], -1.0
   85|     for k in K_GRID:
   86|         if len(Xs) <= k:
   87|             continue
   88|         km = MiniBatchKMeans(
   89|             n_clusters=k,
   90|             random_state=SEED,
   91|             n_init=N_INIT,
   92|             batch_size=min(1024, len(Xs)),
   93|         )
   94|         lab = km.fit_predict(Xs)
   95|         if len(set(lab)) < 2:
   96|             scores[k] = -1.0
   97|             continue
   98|         s = float(silhouette_score(Xs, lab, metric="euclidean", sample_size=min(5000, len(Xs)), random_state=SEED))
   99|         scores[k] = s
  100|         if s > best_s:
  101|             best_s, best_k = s, k
  102|     return best_k, scores

### research.ic003_shapes.build_library:_sse  (src/research/ic003_shapes/build_library.py:63-68)
   63| def _sse(X: np.ndarray, labels: np.ndarray, centers: np.ndarray) -> float:
   64|     s = 0.0
   65|     for i in range(len(X)):
   66|         d = X[i] - centers[labels[i]]
   67|         s += float(np.dot(d, d))
   68|     return s
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003_shapes.build_library:_write_library_md  src/research/ic003_shapes/build_library.py:331  `def _write_library_md(results: dict[str, Any], out_dir: Path) -> None:`
- research.ic002_entry_evolution.io_util:sha256_file  src/research/ic002_entry_evolution/io_util.py:50  `def sha256_file(path: Path) -> str:`
- research.ic002_entry_evolution.io_util:repo_root  src/research/ic002_entry_evolution/io_util.py:19  `def repo_root() -> Path:`
- research.ic002_entry_evolution.io_util:load_batch  src/research/ic002_entry_evolution/io_util.py:115  `def load_batch(out_dir: Path, N: int) -> TrajectoryBatch:`
TRIVIAL (omitted, <= 4 lines): _flat, _tp_rate, _outcome_mix

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
nearest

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


============================== PACKET B-0239 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0239 (tier B) - root research.ic003b_sequence_geometry.build_all:build_all
- Intended behaviour (spec):
  [research.ic003b_sequence_geometry.build_all] (authority: src/research/ic003b_sequence_geometry/build_all.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Orchestrate IC-003B arms S / T / C and write artifacts.
  - Supports safe pause/resume via on-disk per-arm checkpoints under out_dir: arm_{S|T}_N{N}/shapes.json (+ assignment.jsonl) arm_C_N{N}.json checkpoint.json - machine-readable resume state RUN_STATUS.md - human pause/complete note
  - Incomplete in-memory work is discarded on kill; only written artifacts survive.
  [research.ic003b_sequence_geometry.cluster_euclid] (authority: src/research/ic003b_sequence_geometry/cluster_euclid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Arm S: Euclidean library on path-summary vectors (IC-003 v1 gates).
  [research.ic003b_sequence_geometry.summarize] (authority: src/research/ic003b_sequence_geometry/summarize.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Arm S: path-summary vectorization (7 stats × D).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _arm_dir -> _load_arm [i] -> _load_c [i] -> path_summary_matrix [i] -> mflat [i] -> run_arm_s [i] -> _time_split -> _select_k
- Called from: research.ic003b_sequence_geometry.build_all:_arm_complete, research.ic003b_sequence_geometry.build_all:_write_arm_artifacts, research.ic003b_sequence_geometry.build_all:build_all, scripts.research.ic003b_derive_information:d1_information_content

CODE (only these functions are under review; STUBS are context only)
### research.ic003b_sequence_geometry.build_all:_load_arm  (src/research/ic003b_sequence_geometry/build_all.py:76-83)
   76| def _load_arm(out_dir: Path, arm: str, N: int) -> dict[str, Any] | None:
   77|     if not _arm_complete(out_dir, arm, N):
   78|         return None
   79|     p = _arm_dir(out_dir, arm, N) / "shapes.json"
   80|     d = json.loads(p.read_text(encoding="utf-8"))
   81|     # labels not required for final report; keep None on resume
   82|     d.setdefault("labels", None)
   83|     return d

### research.ic003b_sequence_geometry.summarize:path_summary_matrix  (src/research/ic003b_sequence_geometry/summarize.py:9-30)
    9| def path_summary_matrix(Z: np.ndarray) -> np.ndarray:
   10|     """
   11|     Z: (n, N, D) path-relative trajectories.
   12|     Returns X: (n, 7*D) with stats in STATS_PER_DIM order per dim.
   13|     """
   14|     Z = np.asarray(Z, dtype=np.float64)
   15|     Z = np.nan_to_num(Z, nan=0.0, posinf=0.0, neginf=0.0)
   16|     n, N, D = Z.shape
   17|     out = np.zeros((n, 7 * D), dtype=np.float64)
   18|     # vectorized per-dim
   19|     mean = Z.mean(axis=1)
   20|     std = Z.std(axis=1)
   21|     first = Z[:, 0, :]
   22|     last = Z[:, -1, :]
   23|     mn = Z.min(axis=1)
   24|     mx = Z.max(axis=1)
   25|     slope = (last - first) / max(N - 1, 1)
   26|     blocks = [mean, std, first, last, mn, mx, slope]
   27|     assert len(blocks) == len(STATS_PER_DIM)
   28|     for i, block in enumerate(blocks):
   29|         out[:, i * D : (i + 1) * D] = block
   30|     return out

### research.ic003b_sequence_geometry.cluster_euclid:run_arm_s  (src/research/ic003b_sequence_geometry/cluster_euclid.py:86-240)
   86| def run_arm_s(
   87|     X: np.ndarray,
   88|     timestamps: list[str],
   89|     entry_indices: list[int],
   90|     trade_ids: list[str],
   91|     outcomes: list[str],
   92|     N: int,
   93|     *,
   94|     oos_split: float = 0.3,
   95|     role: str = "primary",
   96| ) -> dict[str, Any]:
   97|     from sklearn.cluster import MiniBatchKMeans
   98|     from sklearn.metrics import silhouette_score
   99|     from sklearn.preprocessing import StandardScaler
  100| 
  101|     X = np.nan_to_num(np.asarray(X, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
  102|     is_idx, oos_idx = _time_split(timestamps, entry_indices, oos_split)
  103|     if len(is_idx) < max(K_GRID) + 10:
  104|         return {"N": N, "arm": "S", "role": role, "verdict": "INSUFFICIENT"}
  105| 
  106|     scaler = StandardScaler()
  107|     X_is = scaler.fit_transform(X[is_idx])
  108|     X_all = scaler.transform(X)
  109| 
  110|     k_star, sil_by_k = _select_k(X_is)
  111|     km = MiniBatchKMeans(
  112|         n_clusters=k_star,
  113|         random_state=SEED,
  114|         n_init=N_INIT,
  115|         batch_size=min(2048, len(X_is)),
  116|     )
  117|     labels_is = km.fit_predict(X_is)
  118|     centers = km.cluster_centers_
  119|     labels_all = km.predict(X_all)
  120| 
  121|     global_center = X_is.mean(axis=0, keepdims=True)
  122|     sse_global = float(np.sum((X_is - global_center) ** 2))
  123|     sse_within = _sse(X_is, labels_is, centers)
  124|     sse_ratio = sse_within / sse_global if sse_global > 0 else 1.0
  125|     g1_ok = sse_ratio <= G1_SSE_RATIO_MAX
  126| 
  127|     rng = np.random.RandomState(SEED)
  128|     if len(X_is) > SILHOUETTE_SUBSAMPLE:
  129|         sub = rng.choice(len(X_is), size=SILHOUETTE_SUBSAMPLE, replace=False)
  130|         sil = float(
  131|             silhouette_score(
  132|                 X_is[sub],
  133|                 labels_is[sub],
  134|                 sample_size=min(5000, len(sub)),
  135|                 random_state=SEED,
  136|             )
  137|         )
  138|     else:
  139|         sil = float(
  140|             silhouette_score(
  141|                 X_is, labels_is, sample_size=min(5000, len(X_is)), random_state=SEED
  142|             )
  143|         )
  144|     g2_ok = sil >= G2_SILHOUETTE_MIN
  145| 
  146|     is_set, oos_set = set(is_idx), set(oos_idx)
  147|     is_dists = np.linalg.norm(X_is - centers[labels_is], axis=1)
  148|     cluster_is_dist = {c: is_dists[labels_is == c] for c in range(k_star)}
  149| 
  150|     shapes = []
  151|     g3_scores = []
  152|     g4_ok = True
  153|     purity = []
  154|     global_tp = _tp_rate(outcomes, list(range(len(outcomes))))
  155| 
  156|     for c in range(k_star):
  157|         members = [i for i in range(len(labels_all)) if int(labels_all[i]) == c]
  158|         mem_is = [i for i in members if i in is_set]
  159|         mem_oos = [i for i in members if i in oos_set]
  160|         if len(mem_is) < G4_MIN_N_IS or len(mem_oos) < G4_MIN_N_OOS:
  161|             g4_ok = False
  162| 
  163|         if mem_is:
  164|             d = np.linalg.norm(X_all[mem_is] - centers[c], axis=1)
  165|             medoid_i = mem_is[int(np.argmin(d))]
  166|         else:
  167|             medoid_i = members[0] if members else -1
  168| 
  169|         if mem_oos and len(cluster_is_dist.get(c, [])) >= 5:
  170|             is_d = cluster_is_dist[c]
  171|             mu = float(np.median(is_d))
  172|             mad = float(np.median(np.abs(is_d - mu)))
  173|             sd = float(np.std(is_d))
  174|             scale = max(sd, 1.4826 * mad, 1e-3)
  175|             oos_d = np.linalg.norm(X_all[mem_oos] - centers[c], axis=1)
  176|             z_mean = (float(np.median(oos_d)) - mu) / scale
  177|             g3_scores.append(z_mean)
  178|         else:
  179|             g3_scores.append(0.0)
  180| 
  181|         tp_oos = _tp_rate(outcomes, mem_oos)
  182|         if (
  183|             tp_oos is not None
  184|             and global_tp is not None
  185|             and len(mem_oos) >= 50
  186|             and abs(tp_oos - global_tp) * 100 >= 10
  187|         ):
  188|             purity.append(f"S_N{N}_k{k_star}_s{c:02d}: tp_oos={tp_oos:.3f} vs {global_tp:.3f}")
  189| 
  190|         def nearest(ids: list[int], kk: int) -> list[str]:
  191|             if not ids:
  192|                 return []
  193|             d = np.linalg.norm(X_all[ids] - centers[c], axis=1)
  194|             return [trade_ids[ids[j]] for j in np.argsort(d)[:kk]]
  195| 
  196|         shapes.append(
  197|             {
  198|                 "shape_id": f"S_N{N}_k{k_star}_s{c:02d}",
  199|                 "arm": "S",
  200|                 "N": N,
  201|                 "k": k_star,
  202|                 "cluster": c,
  203|                 "n_is": len(mem_is),
  204|                 "n_oos": len(mem_oos),
  205|                 "medoid_trade_id": trade_ids[medoid_i] if medoid_i >= 0 else None,
  206|                 "outcome_mix_is": _outcome_mix(outcomes, mem_is),
  207|                 "outcome_mix_oos": _outcome_mix(outcomes, mem_oos),
  208|                 "tp_rate_oos": tp_oos,
  209|                 "representative_trade_ids_is": nearest(mem_is, 5),
  210|                 "representative_trade_ids_oos": nearest(mem_oos, 3),
  211|             }
  212|         )
  213| 
  214|     g3_ok = all(z <= G3_OOS_Z_MAX for z in g3_scores) if g3_scores else False
  215|     geometry_ok = g1_ok and g2_ok and g3_ok and g4_ok
  216|     verdict = "LIBRARY_OK" if geometry_ok else "LIBRARY_FAIL"
  217|     if role == "diagnostic":
  218|         verdict = verdict + "_DIAGNOSTIC" if verdict != "INSUFFICIENT" else verdict
  219| 
  220|     return {
  221|         "N": N,
  222|         "arm": "S",
  223|         "role": role,
  224|         "k_star": k_star,
  225|         "silhouette_by_k": {str(k): round(v, 4) for k, v in sil_by_k.items()},
  226|         "n": len(trade_ids),
  227|         "n_is": len(is_idx),
  228|         "n_oos": len(oos_idx),
  229|         "gates": {
  230|             "G1": {"sse_ratio": round(sse_ratio, 4), "ok": g1_ok, "max": G1_SSE_RATIO_MAX},
  231|             "G2": {"silhouette": round(sil, 4), "ok": g2_ok, "min": G2_SILHOUETTE_MIN},
  232|             "G3": {"z": [round(z, 4) for z in g3_scores], "ok": g3_ok},
  233|             "G4": {"ok": g4_ok},
  234|             "G5": {"ok": True},
  235|         },
  236|         "verdict": verdict,
  237|         "purity_notes": purity,
  238|         "shapes": shapes,
  239|         "labels": labels_all.tolist(),
  240|     }

### research.ic003b_sequence_geometry.cluster_euclid:_time_split  (src/research/ic003b_sequence_geometry/cluster_euclid.py:22-28)
   22| def _time_split(timestamps: list[str], entry_indices: list[int], oos_split: float):
   23|     order = sorted(
   24|         range(len(entry_indices)),
   25|         key=lambda i: (timestamps[i] or "", entry_indices[i]),
   26|     )
   27|     cut = int(round(len(order) * (1.0 - oos_split)))
   28|     return order[:cut], order[cut:]

### research.ic003b_sequence_geometry.cluster_euclid:_select_k  (src/research/ic003b_sequence_geometry/cluster_euclid.py:51-83)
   51| def _select_k(X_is: np.ndarray) -> tuple[int, dict[int, float]]:
   52|     from sklearn.cluster import MiniBatchKMeans
   53|     from sklearn.metrics import silhouette_score
   54| 
   55|     rng = np.random.RandomState(SEED)
   56|     n = len(X_is)
   57|     Xs = X_is
   58|     if n > SILHOUETTE_SUBSAMPLE:
   59|         Xs = X_is[rng.choice(n, size=SILHOUETTE_SUBSAMPLE, replace=False)]
   60|     scores: dict[int, float] = {}
   61|     best_k, best_s = K_GRID[0], -1.0
   62|     for k in K_GRID:
   63|         if len(Xs) <= k:
   64|             continue
   65|         km = MiniBatchKMeans(
   66|             n_clusters=k,
   67|             random_state=SEED,
   68|             n_init=N_INIT,
   69|             batch_size=min(1024, len(Xs)),
   70|         )
   71|         lab = km.fit_predict(Xs)
   72|         if len(set(lab.tolist())) < 2:
   73|             scores[k] = -1.0
   74|             continue
   75|         s = float(
   76|             silhouette_score(
   77|                 Xs, lab, sample_size=min(5000, len(Xs)), random_state=SEED
   78|             )
   79|         )
   80|         scores[k] = s
   81|         if s > best_s:
   82|             best_s, best_k = s, k
   83|     return best_k, scores
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003b_sequence_geometry.build_all:_arm_complete  src/research/ic003b_sequence_geometry/build_all.py:60  `def _arm_complete(out_dir: Path, arm: str, N: int) -> bool:`  - True when shapes.json exists and has arm+N+verdict (assignment optional if INSUFFICIENT).
- research.ic003b_sequence_geometry.build_all:_c_complete  src/research/ic003b_sequence_geometry/build_all.py:90  `def _c_complete(out_dir: Path, N: int) -> bool:`
- research.ic003b_sequence_geometry.build_all:_c_path  src/research/ic003b_sequence_geometry/build_all.py:86  `def _c_path(out_dir: Path, N: int) -> Path:`
- research.ic003b_sequence_geometry.cluster_euclid:_sse  src/research/ic003b_sequence_geometry/cluster_euclid.py:43  `def _sse(X: np.ndarray, labels: np.ndarray, centers: np.ndarray) -> float:`
- research.ic003b_sequence_geometry.cluster_euclid:_tp_rate  src/research/ic003b_sequence_geometry/cluster_euclid.py:31  `def _tp_rate(outcomes: list[str], idx: list[int]) -> float | None:`
- research.ic003b_sequence_geometry.cluster_euclid:_outcome_mix  src/research/ic003b_sequence_geometry/cluster_euclid.py:37  `def _outcome_mix(outcomes: list[str], idx: list[int]) -> dict[str, float]:`
TRIVIAL (omitted, <= 4 lines): _arm_dir, _load_c, mflat

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
nearest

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


============================== PACKET B-0240 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0240 (tier B) - root research.ic003b_sequence_geometry.build_all:write_paused_checkpoint
- Intended behaviour (spec):
  [research.ic003b_sequence_geometry.build_all] (authority: src/research/ic003b_sequence_geometry/build_all.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Orchestrate IC-003B arms S / T / C and write artifacts.
  - Supports safe pause/resume via on-disk per-arm checkpoints under out_dir: arm_{S|T}_N{N}/shapes.json (+ assignment.jsonl) arm_C_N{N}.json checkpoint.json - machine-readable resume state RUN_STATUS.md - human pause/complete note
  - Incomplete in-memory work is discarded on kill; only written artifacts survive.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_paused_checkpoint -> inventory_units
- Called from: scripts.research.ic003b_build:main

CODE (only these functions are under review; STUBS are context only)
### research.ic003b_sequence_geometry.build_all:write_paused_checkpoint  (src/research/ic003b_sequence_geometry/build_all.py:263-306)
  263| def write_paused_checkpoint(
  264|     out_dir: Path | None = None,
  265|     *,
  266|     note: str = "",
  267|     primary_N: tuple[int, ...] = PRIMARY_N,
  268|     diagnostic_N: tuple[int, ...] = DIAGNOSTIC_N,
  269| ) -> dict[str, Any]:
  270|     """Snapshot disk inventory after a manual pause (no process required)."""
  271|     out_dir = out_dir or DEFAULT_OUT
  272|     completed, pending = inventory_units(out_dir, primary_N, diagnostic_N)
  273|     _write_checkpoint(
  274|         out_dir,
  275|         status="PAUSED",
  276|         completed=completed,
  277|         pending=pending,
  278|         note=note
  279|         or (
  280|             "User-requested safe pause. N=16 DTW (~2.5-3.5h) not finished - "
  281|             "no partial DTW matrix on disk. Resume skips completed units only."
  282|         ),
  283|         extra={
  284|             "next_session_priority": True,
  285|             "eta_remaining_hours": "3-4 (dominated by Arm T N=16 DTW)",
  286|             "survives_reboot": True,
  287|             "pids_do_not_matter": True,
  288|         },
  289|     )
  290|     _write_run_status_md(
  291|         out_dir,
  292|         status="PAUSED",
  293|         completed=completed,
  294|         pending=pending,
  295|         note=note
  296|         or (
  297|             "Paused safely before system restart. Re-run with `--resume`. "
  298|             "Priority for next session."
  299|         ),
  300|     )
  301|     return {
  302|         "status": "PAUSED",
  303|         "completed": completed,
  304|         "pending": pending,
  305|         "checkpoint": str(out_dir / CHECKPOINT_NAME),
  306|     }

### research.ic003b_sequence_geometry.build_all:inventory_units  (src/research/ic003b_sequence_geometry/build_all.py:240-260)
  240| def inventory_units(
  241|     out_dir: Path,
  242|     primary_N: tuple[int, ...] = PRIMARY_N,
  243|     diagnostic_N: tuple[int, ...] = DIAGNOSTIC_N,
  244| ) -> tuple[list[str], list[str]]:
  245|     """Return (completed, pending) unit ids."""
  246|     completed: list[str] = []
  247|     pending: list[str] = []
  248|     for N in list(primary_N) + list(diagnostic_N):
  249|         for arm in ("S", "T"):
  250|             u = f"{arm}_N{N}"
  251|             if _arm_complete(out_dir, arm, N):
  252|                 completed.append(u)
  253|             else:
  254|                 pending.append(u)
  255|         u = f"C_N{N}"
  256|         if _c_complete(out_dir, N):
  257|             completed.append(u)
  258|         else:
  259|             pending.append(u)
  260|     return completed, pending
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003b_sequence_geometry.build_all:_write_checkpoint  src/research/ic003b_sequence_geometry/build_all.py:137  `def _write_checkpoint(`
- research.ic003b_sequence_geometry.build_all:_write_run_status_md  src/research/ic003b_sequence_geometry/build_all.py:173  `def _write_run_status_md(`
- research.ic003b_sequence_geometry.build_all:_arm_complete  src/research/ic003b_sequence_geometry/build_all.py:60  `def _arm_complete(out_dir: Path, arm: str, N: int) -> bool:`  - True when shapes.json exists and has arm+N+verdict (assignment optional if INSUFFICIENT).
- research.ic003b_sequence_geometry.build_all:_c_complete  src/research/ic003b_sequence_geometry/build_all.py:90  `def _c_complete(out_dir: Path, N: int) -> bool:`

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


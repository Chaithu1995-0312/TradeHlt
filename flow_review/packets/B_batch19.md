
============================== PACKET B-0171 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0171 (tier B) - root research.envelope_offline.shadow:run_shadow
- Intended behaviour (spec):
  [research.envelope_offline.shadow] (authority: src/research/envelope_offline/shadow.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Envelope shadow weight-0 logging — ENV_SHADOW_W0_V1.
  - Batch observe-only. Never imported by EngineRunner / Fusion / Planner. Every emitted line hard-codes decision_weight=0.0.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_shadow -> load_shadow_bundle -> iter_shadow_lines -> predict_heads -> _actuals_from_row -> _spearman -> _render
- Called from: research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.__init__, research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.score_bar, scripts.research.run_envelope_shadow_weight0:main

CODE (only these functions are under review; STUBS are context only)
### research.envelope_offline.shadow:run_shadow  (src/research/envelope_offline/shadow.py:192-280)
  192| def run_shadow(cfg: ShadowConfig) -> dict[str, Any]:
  193|     """Write shadow.jsonl + summary.json. Returns summary dict."""
  194|     bundle_dir = Path(cfg.bundle_dir)
  195|     dataset_path = Path(cfg.dataset_path)
  196|     out_dir = Path(cfg.out_dir)
  197|     out_dir.mkdir(parents=True, exist_ok=True)
  198| 
  199|     bundle, models = load_shadow_bundle(bundle_dir)
  200|     shadow_path = out_dir / "shadow.jsonl"
  201| 
  202|     preds: dict[str, list[float]] = {k: [] for k in HEAD_PRED_KEYS}
  203|     actuals: dict[str, list[float]] = {k: [] for k in HEAD_PRED_KEYS}
  204|     n_ok = 0
  205|     n_err = 0
  206|     weight_violations = 0
  207| 
  208|     with shadow_path.open("w", encoding="utf-8") as out:
  209|         for rec in iter_shadow_lines(
  210|             dataset_path,
  211|             models,
  212|             bundle,
  213|             instrument=cfg.instrument,
  214|             max_rows=cfg.max_rows,
  215|         ):
  216|             # stamp bundle path once written
  217|             rec["bundle_dir"] = str(bundle_dir)
  218|             if rec.get("decision_weight") != 0.0 or rec.get("fusion_weight") != 0.0:
  219|                 weight_violations += 1
  220|             if rec.get("kind") == "envelope_shadow_w0_error":
  221|                 n_err += 1
  222|             else:
  223|                 n_ok += 1
  224|                 for k in HEAD_PRED_KEYS:
  225|                     preds[k].append(float(rec["pred"][k]))
  226|                     av = rec["actual"].get(k)
  227|                     if av is not None:
  228|                         actuals[k].append(float(av))
  229|                     else:
  230|                         actuals[k].append(float("nan"))
  231|             out.write(json.dumps(rec, default=str) + "\n")
  232| 
  233|     cal: dict[str, Any] = {}
  234|     all_ic_pos = True
  235|     for k in HEAD_PRED_KEYS:
  236|         p = np.asarray(preds[k], dtype=float)
  237|         a = np.asarray(actuals[k], dtype=float)
  238|         ic = _spearman(p, a)
  239|         cal[k] = {
  240|             "n_pred": int(len(p)),
  241|             "spearman_ic_vs_actual": None if ic is None else round(ic, 4),
  242|             "pred_mean": round(float(np.mean(p)), 6) if len(p) else None,
  243|             "actual_mean": round(float(np.nanmean(a)), 6) if len(a) else None,
  244|         }
  245|         if ic is None or ic <= 0:
  246|             all_ic_pos = False
  247| 
  248|     if weight_violations > 0:
  249|         status = "SHADOW_FAIL"
  250|     elif n_ok == 0:
  251|         status = "SHADOW_FAIL"
  252|     else:
  253|         status = "SHADOW_COMPLETE"
  254| 
  255|     summary = {
  256|         "charter_id": SHADOW_CHARTER_ID,
  257|         "created_utc": datetime.now(timezone.utc).isoformat(),
  258|         "status": status,
  259|         "calibration_ok": bool(all_ic_pos and n_ok > 0),
  260|         "instrument": cfg.instrument,
  261|         "bundle_dir": str(bundle_dir),
  262|         "dataset_path": str(dataset_path),
  263|         "shadow_path": str(shadow_path),
  264|         "n_ok": n_ok,
  265|         "n_err": n_err,
  266|         "weight_violations": weight_violations,
  267|         "train_signal_rollup": bundle.get("signal_rollup"),
  268|         "dataset_protocol_hash": bundle.get("dataset_protocol_hash"),
  269|         "calibration": cal,
  270|         "authority": {
  271|             "decision_weight": 0.0,
  272|             "fusion_weight": 0.0,
  273|             "planner_influence": False,
  274|             "spine_consumed": False,
  275|             "production": False,
  276|         },
  277|     }
  278|     (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
  279|     (out_dir / "report.md").write_text(_render(summary), encoding="utf-8")
  280|     return summary

### research.envelope_offline.shadow:load_shadow_bundle  (src/research/envelope_offline/shadow.py:67-103)
   67| def load_shadow_bundle(bundle_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
   68|     """Load envelope_bundle.json + head models. Validates charter gates."""
   69|     bundle_dir = Path(bundle_dir)
   70|     bundle_path = bundle_dir / "envelope_bundle.json"
   71|     if not bundle_path.is_file():
   72|         raise FileNotFoundError(f"missing envelope_bundle.json under {bundle_dir}")
   73|     bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
   74|     if bundle.get("charter_id") != TRAIN_CHARTER_ID:
   75|         raise ValueError(
   76|             f"bundle charter_id={bundle.get('charter_id')!r} != {TRAIN_CHARTER_ID}"
   77|         )
   78|     rollup = bundle.get("signal_rollup")
   79|     if rollup not in ALLOWED_ROLLUPS:
   80|         raise ValueError(
   81|             f"bundle signal_rollup={rollup!r} not in {sorted(ALLOWED_ROLLUPS)}"
   82|         )
   83|     if bundle.get("required_protocol") not in (None, REQUIRED_PROTOCOL):
   84|         # train bundle stamps required_protocol
   85|         if bundle.get("dataset_protocol_id") not in (None, REQUIRED_PROTOCOL):
   86|             raise ValueError(
   87|                 f"bundle protocol mismatch: {bundle.get('dataset_protocol_id')}"
   88|             )
   89| 
   90|     models: dict[str, Any] = {}
   91|     for key in HEAD_PRED_KEYS:
   92|         rel = bundle["head_artifacts"].get(key)
   93|         if not rel:
   94|             raise ValueError(f"bundle missing head artifact for {key}")
   95|         path = Path(rel)
   96|         if not path.is_file():
   97|             # try relative to bundle_dir
   98|             path = bundle_dir / f"head_{key}.joblib"
   99|         if not path.is_file():
  100|             raise FileNotFoundError(f"head artifact not found: {rel}")
  101|         payload = joblib.load(path)
  102|         models[key] = payload["model"]
  103|     return bundle, models

### research.envelope_offline.shadow:iter_shadow_lines  (src/research/envelope_offline/shadow.py:128-189)
  128| def iter_shadow_lines(
  129|     dataset_path: Path,
  130|     models: dict[str, Any],
  131|     bundle: dict[str, Any],
  132|     *,
  133|     instrument: str,
  134|     max_rows: int | None = None,
  135| ) -> Iterator[dict[str, Any]]:
  136|     """Yield weight-0 shadow records. Never mutates decision state."""
  137|     n = 0
  138|     with dataset_path.open(encoding="utf-8") as fh:
  139|         for line in fh:
  140|             if max_rows is not None and n >= max_rows:
  141|                 break
  142|             line = line.strip()
  143|             if not line:
  144|                 continue
  145|             row = json.loads(line)
  146|             vec = row.get("feature_vector")
  147|             if not isinstance(vec, list) or len(vec) != 38:
  148|                 continue
  149|             try:
  150|                 pred = predict_heads(models, vec)
  151|             except Exception as exc:  # noqa: BLE001
  152|                 yield {
  153|                     "kind": "envelope_shadow_w0_error",
  154|                     "charter_id": SHADOW_CHARTER_ID,
  155|                     "error": f"{type(exc).__name__}: {exc}",
  156|                     "decision_weight": 0.0,
  157|                     "fusion_weight": 0.0,
  158|                     "planner_influence": False,
  159|                     "spine_consumed": False,
  160|                 }
  161|                 n += 1
  162|                 continue
  163| 
  164|             rec = {
  165|                 "kind": "envelope_shadow_w0",
  166|                 "charter_id": SHADOW_CHARTER_ID,
  167|                 "train_charter_id": TRAIN_CHARTER_ID,
  168|                 "protocol_id": REQUIRED_PROTOCOL,
  169|                 "instrument": instrument,
  170|                 "unit_id": row.get("unit_id"),
  171|                 "decision_ts": row.get("decision_ts"),
  172|                 "entry_index": row.get("entry_index"),
  173|                 "side": row.get("side"),
  174|                 "pred": pred,
  175|                 "actual": _actuals_from_row(row),
  176|                 "decision_weight": 0.0,
  177|                 "fusion_weight": 0.0,
  178|                 "planner_influence": False,
  179|                 "spine_consumed": False,
  180|                 "bundle_dataset_protocol_hash": bundle.get("dataset_protocol_hash"),
  181|                 "train_signal_rollup": bundle.get("signal_rollup"),
  182|             }
  183|             # hard invariants
  184|             assert rec["decision_weight"] == 0.0
  185|             assert rec["fusion_weight"] == 0.0
  186|             assert rec["planner_influence"] is False
  187|             assert rec["spine_consumed"] is False
  188|             yield rec
  189|             n += 1

### research.envelope_offline.shadow:_actuals_from_row  (src/research/envelope_offline/shadow.py:113-125)
  113| def _actuals_from_row(row: dict) -> dict[str, float | None]:
  114|     out: dict[str, float | None] = {}
  115|     for h, key in HEAD_KEYS.items():
  116|         v = row.get(h)
  117|         if v is None:
  118|             out[key] = None
  119|         else:
  120|             try:
  121|                 fv = float(v)
  122|                 out[key] = fv if math.isfinite(fv) else None
  123|             except (TypeError, ValueError):
  124|                 out[key] = None
  125|     return out

### research.envelope_offline.shadow:_spearman  (src/research/envelope_offline/shadow.py:52-64)
   52| def _spearman(a: np.ndarray, b: np.ndarray) -> float | None:
   53|     m = np.isfinite(a) & np.isfinite(b)
   54|     if int(m.sum()) < 30:
   55|         return None
   56|     aa, bb = a[m], b[m]
   57|     ra = aa.argsort().argsort().astype(float)
   58|     rb = bb.argsort().argsort().astype(float)
   59|     ra -= ra.mean()
   60|     rb -= rb.mean()
   61|     den = float(np.sqrt((ra ** 2).sum() * (rb ** 2).sum()))
   62|     if den <= 0:
   63|         return None
   64|     return float((ra * rb).sum() / den)

### research.envelope_offline.shadow:_render  (src/research/envelope_offline/shadow.py:283-316)
  283| def _render(s: dict) -> str:
  284|     lines = [
  285|         f"# Envelope Shadow Weight-0 — {s['charter_id']}",
  286|         "",
  287|         f"| Field | Value |",
  288|         f"|-------|--------|",
  289|         f"| created | {s['created_utc']} |",
  290|         f"| status | **{s['status']}** |",
  291|         f"| calibration_ok | {s['calibration_ok']} |",
  292|         f"| n_ok | {s['n_ok']} |",
  293|         f"| n_err | {s['n_err']} |",
  294|         f"| weight_violations | {s['weight_violations']} |",
  295|         f"| decision_weight | **0.0** (hard) |",
  296|         f"| spine_consumed | **false** |",
  297|         "",
  298|         "## Calibration vs clean actuals (diagnostic)",
  299|         "",
  300|         "| Head | Spearman IC | pred_mean | actual_mean |",
  301|         "|------|-------------|-----------|-------------|",
  302|     ]
  303|     for k, c in s["calibration"].items():
  304|         lines.append(
  305|             f"| `{k}` | {c['spearman_ic_vs_actual']} | {c['pred_mean']} | {c['actual_mean']} |"
  306|         )
  307|     lines += [
  308|         "",
  309|         "## Non-claims",
  310|         "",
  311|         "- Zero decision / fusion / planner influence",
  312|         "- Not ENV-P, not production KEEP",
  313|         "- Not a TradeNet reopen",
  314|         "",
  315|     ]
  316|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): predict_heads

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


============================== PACKET B-0172 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0172 (tier B) - root research.envelope_offline.train:TrainConfig.from_dict
- Intended behaviour (spec):
  [research.envelope_offline.train] (authority: src/research/envelope_offline/train.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Narrow multi-head Envelope offline trainer — ENV_OFFLINE_TRAIN_V1.
  - Trains independent HistGradientBoostingRegressor heads on TN_ENV_CLEAN_L2 labels. Research artifacts only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TrainConfig.from_dict -> _file_sha256 [i] -> _render_report [i] -> predict_envelope_from_bundle [i]
- Called from: research.envelope_offline.train:run_offline_train

CODE (only these functions are under review; STUBS are context only)
### research.envelope_offline.train:TrainConfig.from_dict  (src/research/envelope_offline/train.py:58-79)
   58|     def from_dict(cls, d: dict) -> "TrainConfig":
   59|         from config_layer.strict_config import require_all
   60|         k = require_all(
   61|             d,
   62|             ["dataset_path", "out_dir", "instrument", "max_rows", "train_frac",
   63|              "val_frac", "seed", "max_depth", "max_iter", "learning_rate",
   64|              "min_samples_leaf"],
   65|             section_name="envelope_offline.train", consumer="TrainConfig",
   66|         )
   67|         return cls(
   68|             dataset_path=str(k["dataset_path"]),
   69|             out_dir=str(k["out_dir"]),
   70|             instrument=str(k["instrument"]),
   71|             max_rows=None if k["max_rows"] is None else int(k["max_rows"]),
   72|             train_frac=float(k["train_frac"]),
   73|             val_frac=float(k["val_frac"]),
   74|             seed=int(k["seed"]),
   75|             max_depth=int(k["max_depth"]),
   76|             max_iter=int(k["max_iter"]),
   77|             learning_rate=float(k["learning_rate"]),
   78|             min_samples_leaf=int(k["min_samples_leaf"]),
   79|         )

### research.envelope_offline.train:_file_sha256  (src/research/envelope_offline/train.py:127-132)
  127| def _file_sha256(path: Path) -> str:
  128|     h = hashlib.sha256()
  129|     with path.open("rb") as fh:
  130|         for chunk in iter(lambda: fh.read(1 << 20), b""):
  131|             h.update(chunk)
  132|     return h.hexdigest()

### research.envelope_offline.train:_render_report  (src/research/envelope_offline/train.py:418-458)
  418| def _render_report(b: dict) -> str:
  419|     lines = [
  420|         f"# Envelope Offline Train — {b['charter_id']}",
  421|         "",
  422|         f"| Field | Value |",
  423|         f"|-------|--------|",
  424|         f"| created | {b['created_utc']} |",
  425|         f"| instrument | {b['instrument']} |",
  426|         f"| protocol | {b['dataset_protocol_id']} |",
  427|         f"| protocol_hash | `{b.get('dataset_protocol_hash', '')}` |",
  428|         f"| n_rows | {b['n_rows']} |",
  429|         f"| status | **{b['status']}** |",
  430|         f"| signal_rollup | **{b['signal_rollup']}** |",
  431|         f"| authority | research offline only |",
  432|         "",
  433|         "## Test metrics (primary = Spearman IC)",
  434|         "",
  435|         "| Head | test IC | val IC | gap | RMSE | R² | long IC | short IC | Tag |",
  436|         "|------|---------|--------|-----|------|----|---------|----------|-----|",
  437|     ]
  438|     for key, h in b["heads"].items():
  439|         lines.append(
  440|             f"| `{key}` | {h['test_ic']} | {h['val_ic']} | {h['val_test_ic_gap']} | "
  441|             f"{h['test_rmse']} | {h['test_r2']} | {h['long_test_ic']} | {h['short_test_ic']} | "
  442|             f"**{h['tag']}** |"
  443|         )
  444|     lines += [
  445|         "",
  446|         f"IC retain floor: {b['ic_retain_floor']}",
  447|         "",
  448|         "## Explicit non-claims",
  449|         "",
  450|         "- No production KEEP",
  451|         "- No Fusion / planner / neural_fn",
  452|         "- No TradeNet outcome training",
  453|         "- PIT unclean features inherited — GATE-P forbidden",
  454|         "",
  455|         f"Artifacts under run directory; dataset_sha256=`{b['dataset_sha256'][:16]}…`",
  456|         "",
  457|     ]
  458|     return "\n".join(lines)

### research.envelope_offline.train:predict_envelope_from_bundle  (src/research/envelope_offline/train.py:402-415)
  402| def predict_envelope_from_bundle(
  403|     bundle_dir: Path,
  404|     feature_vector: list[float] | np.ndarray,
  405| ) -> dict[str, float]:
  406|     """Research-only multi-head predict. Not for EngineRunner."""
  407|     bundle = json.loads((bundle_dir / "envelope_bundle.json").read_text(encoding="utf-8"))
  408|     x = np.asarray(feature_vector, dtype=np.float64).reshape(1, -1)
  409|     if x.shape[1] != 38:
  410|         raise ValueError(f"expected 38 features, got {x.shape[1]}")
  411|     out: dict[str, float] = {}
  412|     for key, path in bundle["head_artifacts"].items():
  413|         payload = joblib.load(path)
  414|         out[key] = float(payload["model"].predict(x)[0])
  415|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], cls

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


============================== PACKET B-0173 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0173 (tier B) - root research.envelope_offline.train:run_offline_train
- Intended behaviour (spec):
  [research.envelope_offline.train] (authority: src/research/envelope_offline/train.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Narrow multi-head Envelope offline trainer — ENV_OFFLINE_TRAIN_V1.
  - Trains independent HistGradientBoostingRegressor heads on TN_ENV_CLEAN_L2 labels. Research artifacts only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_offline_train -> load_l2_matrix -> time_split -> _fit_head -> _spearman -> _rmse -> _r2 -> _tag_head
- Called from: scripts.research.train_envelope_offline:main

CODE (only these functions are under review; STUBS are context only)
### research.envelope_offline.train:run_offline_train  (src/research/envelope_offline/train.py:260-399)
  260| def run_offline_train(cfg: TrainConfig) -> dict[str, Any]:
  261|     dataset_path = Path(cfg.dataset_path)
  262|     out_dir = Path(cfg.out_dir)
  263|     out_dir.mkdir(parents=True, exist_ok=True)
  264| 
  265|     X, Y, entry_index, side_long, ds_meta = load_l2_matrix(dataset_path, cfg.max_rows)
  266|     tr, va, te = time_split(entry_index, cfg.train_frac, cfg.val_frac)
  267| 
  268|     head_metrics: dict[str, Any] = {}
  269|     head_paths: dict[str, str] = {}
  270|     tags: list[str] = []
  271| 
  272|     for h in HEADS:
  273|         key = HEAD_KEYS[h]
  274|         y = Y[h]
  275|         model = _fit_head(X[tr], y[tr], cfg)
  276| 
  277|         def _pred(idx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
  278|             m = np.isfinite(y[idx])
  279|             ii = idx[m]
  280|             return y[ii], model.predict(X[ii])
  281| 
  282|         y_tr, p_tr = _pred(tr)
  283|         y_va, p_va = _pred(va)
  284|         y_te, p_te = _pred(te)
  285| 
  286|         train_ic = _spearman(y_tr, p_tr)
  287|         val_ic = _spearman(y_va, p_va)
  288|         test_ic = _spearman(y_te, p_te)
  289|         test_rmse = _rmse(y_te, p_te) if len(y_te) else None
  290|         test_r2 = _r2(y_te, p_te) if len(y_te) else None
  291|         gap = None if val_ic is None or test_ic is None else float(val_ic - test_ic)
  292| 
  293|         # side slices on test
  294|         te_m = te[np.isfinite(y[te])]
  295|         long_m = te_m[side_long[te_m] == 1]
  296|         short_m = te_m[side_long[te_m] == 0]
  297|         long_ic = (
  298|             _spearman(y[long_m], model.predict(X[long_m])) if len(long_m) >= 30 else None
  299|         )
  300|         short_ic = (
  301|             _spearman(y[short_m], model.predict(X[short_m])) if len(short_m) >= 30 else None
  302|         )
  303| 
  304|         tag = _tag_head(test_ic, val_ic)
  305|         tags.append(tag)
  306|         hm = HeadMetrics(
  307|             n_train=int(np.isfinite(y[tr]).sum()),
  308|             n_val=int(np.isfinite(y[va]).sum()),
  309|             n_test=int(np.isfinite(y[te]).sum()),
  310|             y_mean_test=float(np.nanmean(y[te])),
  311|             y_std_test=float(np.nanstd(y[te])),
  312|             train_ic=None if train_ic is None else round(train_ic, 4),
  313|             val_ic=None if val_ic is None else round(val_ic, 4),
  314|             test_ic=None if test_ic is None else round(test_ic, 4),
  315|             test_rmse=None if test_rmse is None else round(test_rmse, 4),
  316|             test_r2=None if test_r2 is None else round(test_r2, 4),
  317|             val_test_ic_gap=None if gap is None else round(gap, 4),
  318|             long_test_ic=None if long_ic is None else round(long_ic, 4),
  319|             short_test_ic=None if short_ic is None else round(short_ic, 4),
  320|             tag=tag,
  321|         )
  322|         head_metrics[key] = asdict(hm)
  323| 
  324|         art = out_dir / f"head_{key}.joblib"
  325|         joblib.dump(
  326|             {
  327|                 "model": model,
  328|                 "head": h,
  329|                 "key": key,
  330|                 "feature_names": list(LEGACY_FEATURE_NAMES),
  331|                 "charter_id": CHARTER_ID,
  332|                 "protocol_id": REQUIRED_PROTOCOL,
  333|             },
  334|             art,
  335|         )
  336|         head_paths[key] = str(art)
  337| 
  338|     # rollup from head tags
  339|     head_tags = [head_metrics[HEAD_KEYS[h]]["tag"] for h in HEADS]
  340|     if any(t == "SIGNAL_FAIL" for t in head_tags):
  341|         rollup = "SIGNAL_FAIL"
  342|     elif all(t == "SIGNAL_RETAINED" for t in head_tags):
  343|         rollup = "SIGNAL_RETAINED"
  344|     else:
  345|         rollup = "SIGNAL_WEAK"
  346| 
  347|     dataset_sha = _file_sha256(dataset_path)
  348|     bundle = {
  349|         "charter_id": CHARTER_ID,
  350|         "created_utc": datetime.now(timezone.utc).isoformat(),
  351|         "status": "TRAIN_COMPLETE",
  352|         "signal_rollup": rollup,
  353|         "instrument": cfg.instrument,
  354|         "required_protocol": REQUIRED_PROTOCOL,
  355|         "dataset_path": str(dataset_path),
  356|         "dataset_sha256": dataset_sha,
  357|         "dataset_protocol_id": ds_meta.get("protocol_id"),
  358|         "dataset_protocol_hash": ds_meta.get("protocol_hash"),
  359|         "schema_hash": SCHEMA_HASH,
  360|         "pit_status": require(ds_meta, "pit_status", section_name="dataset_meta", consumer="TrainConfig"),
  361|         "n_rows": int(X.shape[0]),
  362|         "n_features": int(X.shape[1]),
  363|         "split": {
  364|             "train_frac": cfg.train_frac,
  365|             "val_frac": cfg.val_frac,
  366|             "n_train": int(len(tr)),
  367|             "n_val": int(len(va)),
  368|             "n_test": int(len(te)),
  369|             "order": "entry_index_ascending",
  370|         },
  371|         "hyperparams": {
  372|             "model": "HistGradientBoostingRegressor",
  373|             "max_depth": cfg.max_depth,
  374|             "max_iter": cfg.max_iter,
  375|             "learning_rate": cfg.learning_rate,
  376|             "min_samples_leaf": cfg.min_samples_leaf,
  377|             "random_state": cfg.seed,
  378|         },
  379|         "heads": head_metrics,
  380|         "head_artifacts": head_paths,
  381|         "ic_retain_floor": IC_RETAIN_FLOOR,
  382|         "authority": {
  383|             "production": False,
  384|             "registry_promote": False,
  385|             "spine_wire": False,
  386|             "fusion": False,
  387|             "planner": False,
  388|             "tradenet_outcome_train": False,
  389|         },
  390|         "feature_names": list(LEGACY_FEATURE_NAMES),
  391|     }
  392| 
  393|     bundle_path = out_dir / "envelope_bundle.json"
  394|     bundle_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
  395| 
  396|     report = _render_report(bundle)
  397|     (out_dir / "report.md").write_text(report, encoding="utf-8")
  398| 
  399|     return bundle

### research.envelope_offline.train:load_l2_matrix  (src/research/envelope_offline/train.py:135-205)
  135| def load_l2_matrix(
  136|     dataset_path: Path,
  137|     max_rows: int | None = None,
  138| ) -> tuple[np.ndarray, dict[str, np.ndarray], np.ndarray, np.ndarray, dict]:
  139|     """Load features + envelope heads; enforce protocol via sidecar meta if present."""
  140|     meta_path = dataset_path.parent / "dataset_meta.json"
  141|     meta: dict[str, Any] = {}
  142|     if meta_path.is_file():
  143|         meta = json.loads(meta_path.read_text(encoding="utf-8"))
  144|         pid = meta.get("protocol_id")
  145|         if pid != REQUIRED_PROTOCOL:
  146|             raise ValueError(
  147|                 f"ENV_OFFLINE_TRAIN_V1 requires {REQUIRED_PROTOCOL}, got protocol_id={pid!r}"
  148|             )
  149| 
  150|     X_rows: list[list[float]] = []
  151|     ys: dict[str, list[float]] = {h: [] for h in HEADS}
  152|     entry_index: list[float] = []
  153|     side_long: list[float] = []
  154|     n = 0
  155|     with dataset_path.open(encoding="utf-8") as fh:
  156|         for line in fh:
  157|             if max_rows is not None and n >= max_rows:
  158|                 break
  159|             line = line.strip()
  160|             if not line:
  161|                 continue
  162|             r = json.loads(line)
  163|             vec = r.get("feature_vector")
  164|             if not isinstance(vec, list) or len(vec) != 38:
  165|                 continue
  166|             # require finite primary heads except time_to_mfe may be nan
  167|             ok = True
  168|             vals: dict[str, float] = {}
  169|             for h in HEADS:
  170|                 v = r.get(h)
  171|                 if h == "y_time_to_mfe" and v is None:
  172|                     vals[h] = float("nan")
  173|                     continue
  174|                 try:
  175|                     fv = float(v)
  176|                 except (TypeError, ValueError):
  177|                     ok = False
  178|                     break
  179|                 if h != "y_time_to_mfe" and not math.isfinite(fv):
  180|                     ok = False
  181|                     break
  182|                 vals[h] = fv
  183|             if not ok:
  184|                 continue
  185|             X_rows.append([float(x) for x in vec])
  186|             for h in HEADS:
  187|                 ys[h].append(vals[h])
  188|             if "entry_index" not in r or "side" not in r:
  189|                 continue
  190|             entry_index.append(float(r["entry_index"]))
  191|             side_long.append(1.0 if str(r["side"]).lower() == "long" else 0.0)
  192|             n += 1
  193| 
  194|     if n < 500:
  195|         raise ValueError(f"too few rows for offline train: n={n}")
  196| 
  197|     X = np.asarray(X_rows, dtype=np.float64)
  198|     Y = {h: np.asarray(ys[h], dtype=np.float64) for h in HEADS}
  199|     return (
  200|         X,
  201|         Y,
  202|         np.asarray(entry_index, dtype=np.float64),
  203|         np.asarray(side_long, dtype=np.float64),
  204|         meta,
  205|     )

### research.envelope_offline.train:time_split  (src/research/envelope_offline/train.py:208-222)
  208| def time_split(
  209|     entry_index: np.ndarray,
  210|     train_frac: float,
  211|     val_frac: float,
  212| ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
  213|     order = np.argsort(entry_index, kind="mergesort")
  214|     n = len(order)
  215|     n_tr = int(n * train_frac)
  216|     n_va = int(n * val_frac)
  217|     if n_tr < 200 or n_va < 100 or (n - n_tr - n_va) < 100:
  218|         raise ValueError(f"split too small: n={n} tr={n_tr} va={n_va}")
  219|     tr = order[:n_tr]
  220|     va = order[n_tr : n_tr + n_va]
  221|     te = order[n_tr + n_va :]
  222|     return tr, va, te

### research.envelope_offline.train:_fit_head  (src/research/envelope_offline/train.py:240-257)
  240| def _fit_head(
  241|     Xtr: np.ndarray,
  242|     ytr: np.ndarray,
  243|     cfg: TrainConfig,
  244| ):
  245|     from sklearn.ensemble import HistGradientBoostingRegressor
  246| 
  247|     # drop non-finite train rows (time_to_mfe)
  248|     m = np.isfinite(ytr)
  249|     model = HistGradientBoostingRegressor(
  250|         max_depth=cfg.max_depth,
  251|         max_iter=cfg.max_iter,
  252|         learning_rate=cfg.learning_rate,
  253|         min_samples_leaf=cfg.min_samples_leaf,
  254|         random_state=cfg.seed,
  255|     )
  256|     model.fit(Xtr[m], ytr[m])
  257|     return model

### research.envelope_offline.train:_spearman  (src/research/envelope_offline/train.py:100-112)
  100| def _spearman(a: np.ndarray, b: np.ndarray) -> float | None:
  101|     m = np.isfinite(a) & np.isfinite(b)
  102|     if int(m.sum()) < 30:
  103|         return None
  104|     aa, bb = a[m], b[m]
  105|     ra = aa.argsort().argsort().astype(float)
  106|     rb = bb.argsort().argsort().astype(float)
  107|     ra -= ra.mean()
  108|     rb -= rb.mean()
  109|     den = float(np.sqrt((ra ** 2).sum() * (rb ** 2).sum()))
  110|     if den <= 0:
  111|         return None
  112|     return float((ra * rb).sum() / den)

### research.envelope_offline.train:_r2  (src/research/envelope_offline/train.py:119-124)
  119| def _r2(y: np.ndarray, p: np.ndarray) -> float | None:
  120|     ss_res = float(np.sum((y - p) ** 2))
  121|     ss_tot = float(np.sum((y - y.mean()) ** 2))
  122|     if ss_tot <= 0:
  123|         return None
  124|     return float(1.0 - ss_res / ss_tot)

### research.envelope_offline.train:_tag_head  (src/research/envelope_offline/train.py:225-237)
  225| def _tag_head(test_ic: float | None, val_ic: float | None) -> str:
  226|     if test_ic is None:
  227|         return "INDETERMINATE"
  228|     if test_ic <= 0:
  229|         return "SIGNAL_FAIL"
  230|     gap = None
  231|     if val_ic is not None:
  232|         gap = val_ic - test_ic
  233|         if gap > OVERFIT_GAP and test_ic < 0.05:
  234|             return "SIGNAL_FAIL"
  235|     if test_ic > IC_RETAIN_FLOOR:
  236|         return "SIGNAL_RETAINED"
  237|     return "SIGNAL_WEAK"
STUBS (callees outside this flow - signature + first docstring line only)
- research.envelope_offline.train:_file_sha256  src/research/envelope_offline/train.py:127  `def _file_sha256(path: Path) -> str:`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- research.envelope_offline.train:_render_report  src/research/envelope_offline/train.py:418  `def _render_report(b: dict) -> str:`
TRIVIAL (omitted, <= 4 lines): _rmse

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


============================== PACKET B-0176 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0176 (tier B) - root research.episode_propositions:Proposition.__post_init__
- Intended behaviour (spec):
  [research.episode_propositions] (authority: src/research/episode_propositions.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Phase 2B — typed same-event propositions (research shadow).
  - Converts co-present episode surfaces into closed-vocabulary relations:
  - SAME_EVENT | ORTHOGONAL | CONFLICT | SILENT | INSUFFICIENT
  - Exit claims for 2B: O11 DIRECTION_ALIGNMENT CRT.dir × trend_bias × shape dir O12 CHAPTER_VS_STRUCTURE_SCORE CRT.state × crt structure_rule_score testimony
  - Diagnostic (not exit-blocking): QUALITY_VS_DIRECTION gaussian/rr quality × CRT.dir MAGNITUDE_SUBSTRATE Phase 2A magnitude states (substrate ≠ integration)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Proposition.__post_init__ -> Proposition.to_dict [i] -> relation_to_census_class [i] -> proposition_by_claim [i]
- Called from: scripts.research.xauusd_episode_coverage_census:classify_episode

CODE (only these functions are under review; STUBS are context only)
### research.episode_propositions:relation_to_census_class  (src/research/episode_propositions.py:147-166)
  147| def relation_to_census_class(relation: str, *, observation: str) -> str:
  148|     """Map proposition relation → legacy census class for O11/O12 continuity."""
  149|     if observation == "O11_crt_dir_vs_context_shape":
  150|         return {
  151|             "SAME_EVENT": "COVERED",
  152|             "CONFLICT": "CONTRADICTORY",
  153|             "INSUFFICIENT": "PARTIAL",
  154|             "SILENT": "PARTIAL",
  155|             "ORTHOGONAL": "PARTIAL",  # unexpected for O11; treat soft
  156|         }.get(relation, "UNKNOWN")
  157|     if observation == "O12_crt_story_vs_structure_score":
  158|         # ORTHOGONAL is the *resolved* non-join — census COVERED means "represented with policy"
  159|         return {
  160|             "ORTHOGONAL": "COVERED",
  161|             "SAME_EVENT": "COVERED",
  162|             "CONFLICT": "CONTRADICTORY",
  163|             "INSUFFICIENT": "PARTIAL",
  164|             "SILENT": "PARTIAL",
  165|         }.get(relation, "UNKNOWN")
  166|     return "UNKNOWN"

### research.episode_propositions:proposition_by_claim  (src/research/episode_propositions.py:454-461)
  454| def proposition_by_claim(
  455|     props: Sequence[Proposition] | Sequence[Mapping[str, Any]], claim_kind: str
  456| ) -> Proposition | dict[str, Any] | None:
  457|     for p in props:
  458|         kind = p.claim_kind if isinstance(p, Proposition) else p.get("claim_kind")
  459|         if kind == claim_kind:
  460|             return p
  461|     return None
TRIVIAL (omitted, <= 4 lines): Proposition.__post_init__, Proposition.to_dict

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


============================== PACKET B-0177 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0177 (tier B) - root research.episode_agreement:attach_agreement
- Intended behaviour (spec):
  [research.episode_agreement] (authority: src/research/episode_agreement.py module docstring (Phase 2C, AGR-v0))
  - Agreement only FOLDS propositions (it discovers no new relationship). Prime law: it must preserve conflict and never turn conflict into false agreement.
  - Verdict AGR-v0: BREAK = any unresolved exit-claim CONFLICT or missing O11/O12 propositions; PARTIAL = no CONFLICT but exit INSUFFICIENT/SILENT or zero SAME_EVENT on exit claims; COHERENT = O11 SAME_EVENT, O12 ORTHOGONAL|SAME_EVENT, zero CONFLICT, exit claims present.
  - Authority research_shadow; PRODUCTION_BEHAVIOR_CHANGED=NO.
  [research.episode_propositions] (authority: src/research/episode_propositions.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Phase 2B — typed same-event propositions (research shadow).
  - Converts co-present episode surfaces into closed-vocabulary relations:
  - SAME_EVENT | ORTHOGONAL | CONFLICT | SILENT | INSUFFICIENT
  - Exit claims for 2B: O11 DIRECTION_ALIGNMENT CRT.dir × trend_bias × shape dir O12 CHAPTER_VS_STRUCTURE_SCORE CRT.state × crt structure_rule_score testimony
  - Diagnostic (not exit-blocking): QUALITY_VS_DIRECTION gaussian/rr quality × CRT.dir MAGNITUDE_SUBSTRATE Phase 2A magnitude states (substrate ≠ integration)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): dir_sign_shape -> _crt_state -> build_chapter_vs_structure_score [i] -> _crt_testimony -> build_quality_vs_direction [i] -> build_magnitude_substrate [i] -> build_agreement [i] -> _as_prop_dicts
- Called from: research.episode_agreement:attach_agreement, research.episode_propositions:build_direction_alignment, research.episode_propositions:build_propositions

CODE (only these functions are under review; STUBS are context only)
### research.episode_propositions:dir_sign_shape  (src/research/episode_propositions.py:136-144)
  136| def dir_sign_shape(name: Any) -> int:
  137|     if not name:
  138|         return 0
  139|     n = str(name).lower()
  140|     if "bear" in n or "sell" in n:
  141|         return -1
  142|     if "bull" in n or "buy" in n:
  143|         return 1
  144|     return 0

### research.episode_propositions:build_chapter_vs_structure_score  (src/research/episode_propositions.py:251-352)
  251| def build_chapter_vs_structure_score(ep: Mapping[str, Any]) -> Proposition:
  252|     """O12 under POL-O12-SCORE-NOT-CHAPTER (pinned semantic: structure_rule_score)."""
  253|     eid = str(ep.get("episode_id") or "")
  254|     chapter = _crt_state(ep)
  255|     testimony = _crt_testimony(ep)
  256|     me = ep.get("model_evidence") or {}
  257|     absent = list(me.get("absent") or [])
  258| 
  259|     surfaces: dict[str, Any] = {
  260|         "crt": {"state": chapter, "direction": _crt_direction(ep)},
  261|         "testimony": None,
  262|         "policy": POLICY_O12,
  263|     }
  264|     refs = ["crt.state", "model_evidence.values.crt"]
  265| 
  266|     if testimony is None:
  267|         if "crt" in absent or "crt" in {str(a).split(":")[0] for a in absent}:
  268|             rel = "SILENT"
  269|             note = "crt testimony declared absent"
  270|         else:
  271|             rel = "INSUFFICIENT"
  272|             note = "crt testimony missing from model_evidence.values"
  273|         surfaces["adjudication_note"] = note
  274|         return Proposition(
  275|             proposition_id="P-O12-chapter-score",
  276|             episode_id=eid,
  277|             claim_kind="CHAPTER_VS_STRUCTURE_SCORE",
  278|             relation=rel,
  279|             surfaces=surfaces,
  280|             evidence_refs=tuple(refs),
  281|             resolution=dict(POLICY_O12),
  282|             observation_id="O12",
  283|         )
  284| 
  285|     semantic = str(testimony.get("semantic") or "")
  286|     value = testimony.get("value")
  287|     surfaces["testimony"] = {
  288|         "model_id": "crt",
  289|         "semantic": semantic,
  290|         "value": value,
  291|         "question": testimony.get("question"),
  292|         "status": testimony.get("status"),
  293|         "pinned_semantic": _CRT_STRUCTURE_SEMANTIC,
  294|     }
  295|     refs = (
  296|         "crt.state",
  297|         "model_evidence.values.crt.value",
  298|         "model_evidence.values.crt.semantic",
  299|     )
  300| 
  301|     # Pin: only structure_rule_score is the O12 testimony channel.
  302|     if semantic and semantic != _CRT_STRUCTURE_SEMANTIC:
  303|         surfaces["adjudication_note"] = (
  304|             f"crt testimony semantic={semantic!r} ≠ pinned {_CRT_STRUCTURE_SEMANTIC!r}"
  305|         )
  306|         return Proposition(
  307|             proposition_id="P-O12-chapter-score",
  308|             episode_id=eid,
  309|             claim_kind="CHAPTER_VS_STRUCTURE_SCORE",
  310|             relation="INSUFFICIENT",
  311|             surfaces=surfaces,
  312|             evidence_refs=refs,
  313|             resolution=dict(POLICY_O12),
  314|             observation_id="O12",
  315|         )
  316| 
  317|     if value is None:
  318|         surfaces["adjudication_note"] = "structure_rule_score value is null"
  319|         return Proposition(
  320|             proposition_id="P-O12-chapter-score",
  321|             episode_id=eid,
  322|             claim_kind="CHAPTER_VS_STRUCTURE_SCORE",
  323|             relation="INSUFFICIENT",
  324|             surfaces=surfaces,
  325|             evidence_refs=refs,
  326|             resolution=dict(POLICY_O12),
  327|             observation_id="O12",
  328|         )
  329| 
  330|     if not chapter or chapter in ("WARMUP", "UNKNOWN"):
  331|         surfaces["adjudication_note"] = f"CRT chapter not adjudicable: {chapter}"
  332|         rel = "INSUFFICIENT"
  333|     else:
  334|         # Policy: chapter and structure_rule_score are ORTHOGONAL channels.
  335|         # Document score level for research; never auto-CONFLICT on low score.
  336|         surfaces["adjudication_note"] = (
  337|             f"CRT={chapter} with structure_rule_score={value} — ORTHOGONAL per "
  338|             f"{POLICY_O12['policy_id']} (score ≠ chapter membership)"
  339|         )
  340|         surfaces["chapter_advanced"] = chapter in _ADVANCED_CHAPTERS
  341|         rel = "ORTHOGONAL"
  342| 
  343|     return Proposition(
  344|         proposition_id="P-O12-chapter-score",
  345|         episode_id=eid,
  346|         claim_kind="CHAPTER_VS_STRUCTURE_SCORE",
  347|         relation=rel,
  348|         surfaces=surfaces,
  349|         evidence_refs=refs,
  350|         resolution=dict(POLICY_O12),
  351|         observation_id="O12",
  352|     )

### research.episode_propositions:build_quality_vs_direction  (src/research/episode_propositions.py:355-400)
  355| def build_quality_vs_direction(ep: Mapping[str, Any]) -> Proposition:
  356|     eid = str(ep.get("episode_id") or "")
  357|     cdir_raw = _crt_direction(ep)
  358|     me = ep.get("model_evidence") or {}
  359|     vals = me.get("values") or {}
  360|     g = vals.get("ema_momentum_kernel") or {}
  361|     rr = vals.get("rr_model") or {}
  362|     surfaces = {
  363|         "crt": {"direction": cdir_raw, "state": _crt_state(ep)},
  364|         "testimony": {
  365|             "ema_momentum_kernel": {
  366|                 "value": g.get("value"),
  367|                 "semantic": g.get("semantic"),
  368|                 "question": g.get("question"),
  369|             },
  370|             "rr_model": {
  371|                 "value": rr.get("value"),
  372|                 "semantic": rr.get("semantic"),
  373|                 "question": rr.get("question"),
  374|             },
  375|         },
  376|     }
  377|     if g.get("value") is None and rr.get("value") is None:
  378|         rel = "SILENT"
  379|         note = "no quality testimony values"
  380|     elif dir_sign_crt(cdir_raw) == 0:
  381|         rel = "INSUFFICIENT"
  382|         note = "quality present but CRT direction absent — no directional join demanded"
  383|     else:
  384|         rel = "ORTHOGONAL"
  385|         note = "quality scores are non-directional under POL-QUALITY-NOT-DIRECTION"
  386|     surfaces["adjudication_note"] = note
  387|     return Proposition(
  388|         proposition_id="P-DIAG-quality-dir",
  389|         episode_id=eid,
  390|         claim_kind="QUALITY_VS_DIRECTION",
  391|         relation=rel,
  392|         surfaces=surfaces,
  393|         evidence_refs=(
  394|             "crt.event.direction",
  395|             "model_evidence.values.gaussian",
  396|             "model_evidence.values.rr_model",
  397|         ),
  398|         resolution=dict(POLICY_QUALITY_DIR),
  399|         observation_id=None,
  400|     )

### research.episode_propositions:build_magnitude_substrate  (src/research/episode_propositions.py:403-430)
  403| def build_magnitude_substrate(ep: Mapping[str, Any]) -> Proposition:
  404|     eid = str(ep.get("episode_id") or "")
  405|     mag = ep.get("magnitude_states") or {}
  406|     surfaces = {"state": dict(mag) if isinstance(mag, dict) else {}}
  407|     required = ("body_commitment", "atr_magnitude", "momentum_magnitude")
  408|     if not mag:
  409|         rel = "SILENT"
  410|         note = "magnitude_states absent (Phase 2A not attached)"
  411|     elif any(str(mag.get(k, "")).startswith("X_") for k in required):
  412|         rel = "INSUFFICIENT"
  413|         note = "one or more magnitude states are X_ markers"
  414|     elif all(k in mag for k in required):
  415|         rel = "ORTHOGONAL"
  416|         note = "2A magnitude substrate present — not a same-event integration claim"
  417|     else:
  418|         rel = "INSUFFICIENT"
  419|         note = f"incomplete magnitude_states keys={list(mag)}"
  420|     surfaces["adjudication_note"] = note
  421|     return Proposition(
  422|         proposition_id="P-DIAG-magnitude-substrate",
  423|         episode_id=eid,
  424|         claim_kind="MAGNITUDE_SUBSTRATE",
  425|         relation=rel,
  426|         surfaces=surfaces,
  427|         evidence_refs=("magnitude_states",),
  428|         resolution=dict(POLICY_MAG_SUBSTRATE),
  429|         observation_id=None,
  430|     )

### research.episode_agreement:build_agreement  (src/research/episode_agreement.py:187-275)
  187| def build_agreement(
  188|     ep: Mapping[str, Any],
  189|     *,
  190|     propositions: Sequence[Any] | None = None,
  191| ) -> Agreement:
  192|     """Fold episode propositions into an Agreement object (AGR-v0)."""
  193|     eid = str(ep.get("episode_id") or "")
  194|     if not eid:
  195|         raise ValueError("episode requires episode_id")
  196| 
  197|     if propositions is None:
  198|         raw = ep.get("propositions")
  199|         if raw:
  200|             prop_dicts = _as_prop_dicts(raw)
  201|         else:
  202|             prop_dicts = _as_prop_dicts(build_propositions(ep))
  203|     else:
  204|         prop_dicts = _as_prop_dicts(propositions)
  205| 
  206|     buckets = _bucket_by_relation(prop_dicts)
  207|     verdict, unresolved, exit_present, notes = _verdict_agr_v0(prop_dicts)
  208| 
  209|     aligned = [_prop_note(p) for p in buckets["SAME_EVENT"]]
  210|     # ORTHOGONAL is declared non-join — list under aligned notes as policy-resolved, not tension
  211|     for p in buckets["ORTHOGONAL"]:
  212|         aligned.append(f"ORTHOGONAL(non-join) {_prop_note(p)}")
  213| 
  214|     tension = [_prop_note(p) for p in buckets["CONFLICT"]]
  215|     silent = [_prop_note(p) for p in buckets["SILENT"]]
  216|     me = ep.get("model_evidence") or {}
  217|     for mid in me.get("absent") or []:
  218|         silent.append(f"model_absent:{mid}")
  219|     insufficient = [_prop_note(p) for p in buckets["INSUFFICIENT"]]
  220| 
  221|     counts = {r: len(buckets[r]) for r in sorted(RELATION_VOCAB)}
  222| 
  223|     # Build interpretation without broken o12 helper
  224|     crt = (ep.get("crt") or {}).get("state")
  225|     direction = ((ep.get("crt") or {}).get("event") or {}).get("direction")
  226|     shape = (ep.get("market_shape") or {}).get("name")
  227|     mag = ep.get("magnitude_states") or {}
  228|     parts = [
  229|         f"Episode {eid}: CRT={crt} dir={direction} shape={shape} magnitude={mag}.",
  230|         (
  231|             f"Proposition fold ({POLICY_VERSION}): "
  232|             f"SAME_EVENT={counts['SAME_EVENT']} ORTHOGONAL={counts['ORTHOGONAL']} "
  233|             f"CONFLICT={counts['CONFLICT']} INSUFFICIENT={counts['INSUFFICIENT']} "
  234|             f"SILENT={counts['SILENT']}."
  235|         ),
  236|         f"Verdict={verdict}.",
  237|     ]
  238|     if unresolved:
  239|         unotes = [
  240|             (u.get("surfaces") or {}).get("adjudication_note") or u.get("proposition_id")
  241|             for u in unresolved
  242|         ]
  243|         parts.append(
  244|             "Unresolved conflicts (preserved, not false-agreed): "
  245|             + "; ".join(str(n) for n in unotes)
  246|             + "."
  247|         )
  248|     else:
  249|         parts.append("No unresolved exit CONFLICT propositions.")
  250|     for p in buckets["ORTHOGONAL"]:
  251|         if p.get("claim_kind") == "CHAPTER_VS_STRUCTURE_SCORE":
  252|             parts.append(
  253|                 "O12 is ORTHOGONAL under POL-O12-SCORE-NOT-CHAPTER "
  254|                 "(structure_rule_score ≠ CRT chapter membership)."
  255|             )
  256|             break
  257|     interpretation = " ".join(parts)
  258| 
  259|     return Agreement(
  260|         episode_id=eid,
  261|         policy_version=POLICY_VERSION,
  262|         authority=AGREEMENT_AUTHORITY,
  263|         verdict=verdict,
  264|         surfaces_participating=_surfaces_participating(ep),
  265|         by_relation=buckets,
  266|         aligned=aligned,
  267|         tension=tension,
  268|         silent=silent,
  269|         insufficient=insufficient,
  270|         unresolved_conflicts=list(unresolved),
  271|         episode_interpretation=interpretation,
  272|         exit_claims_present=exit_present,
  273|         relation_counts=counts,
  274|         notes=notes,
  275|     )

### research.episode_agreement:_as_prop_dicts  (src/research/episode_agreement.py:74-83)
   74| def _as_prop_dicts(props: Sequence[Any]) -> list[dict[str, Any]]:
   75|     out: list[dict[str, Any]] = []
   76|     for p in props:
   77|         if isinstance(p, Proposition):
   78|             out.append(p.to_dict())
   79|         elif isinstance(p, Mapping):
   80|             out.append(dict(p))
   81|         else:
   82|             raise TypeError(f"proposition must be Proposition or mapping, got {type(p)}")
   83|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.episode_propositions:_crt_direction  src/research/episode_propositions.py:169  `def _crt_direction(ep: Mapping[str, Any]) -> Any:`
- research.episode_propositions:dir_sign_crt  src/research/episode_propositions.py:112  `def dir_sign_crt(direction: Any) -> int:`
- research.episode_propositions:build_propositions  src/research/episode_propositions.py:433  `def build_propositions(ep: Mapping[str, Any]) -> list[Proposition]:`  - Build the full Phase-2B proposition set for one episode reconstruction dict.
- research.episode_agreement:_bucket_by_relation  src/research/episode_agreement.py:114  `def _bucket_by_relation(props: Sequence[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:`
- research.episode_agreement:_verdict_agr_v0  src/research/episode_agreement.py:137  `def _verdict_agr_v0(`  - Return (verdict, unresolved_conflicts, exit_claims_present, notes).
- research.episode_agreement:_prop_note  src/research/episode_agreement.py:126  `def _prop_note(p: Mapping[str, Any]) -> str:`
- research.episode_agreement:_surfaces_participating  src/research/episode_agreement.py:86  `def _surfaces_participating(ep: Mapping[str, Any]) -> dict[str, Any]:`
TRIVIAL (omitted, <= 4 lines): _crt_state, _crt_testimony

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


============================== PACKET B-0195 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0195 (tier B) - root research.evidence.__main__:main
- Intended behaviour (spec):
  [research.evidence.__main__] (authority: src/research/evidence/__main__.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - python -m research.evidence --out results/research/parquet_evidence_layer
  [research.evidence.catalog] (authority: src/research/evidence/catalog.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Grain catalog for the XAUUSD parquet evidence layer.
  - JSONL remains the system of record (`utils.parquet_store`). Parquet is a derived projection. This module names what each projection *is*, what grain it sits on, and which joins are legal. It does not load data and does not train anything.
  - SCOPE — one program's 4 fixed exemplars, not a general join registry. ----------------------------------------------------------------------- `SURFACES` pins each id to ONE canonical jsonl path (this evidence program's specific 94k-bar opportunities/clean_labels ledger + one specific `run_20260822_162108_XAUUSD` spine run). That model does not fit `crt_construction` / `bar_structure` (`src/runtime/crt_construction_trace.py` / `bar_structure_snapshot.py`): they are per-RUN trace sidecars with many instances on disk and no canonical exemplar — pinning one path here would misrepresent it as "the"
  [research.evidence.driver] (authority: src/research/evidence/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load the four projections and emit an evidence report.
  - JSONL is the system of record. When the parquet sidecar is FRESH we read it for column pruning; otherwise `iter_records` falls back to JSONL.
  [research.evidence.queries] (authority: src/research/evidence/queries.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Named evidence queries over column maps.
  - Input is a dict[str, list] of equal length (already flattened `features.*` keys). Output is EvidenceRecord list. No model. No re-detection. No new market formula.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> assert_join -> _load_cols -> _read_parquet_cols -> _load_surface -> rows_to_cols -> flatten_row
- Called from: research.evidence.asymmetry_contract:run, research.evidence.magnitude_prior:run, research.evidence.mother_range_prior:run, research.evidence.queries:join_cols, research.evidence.queries:join_ledger
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.evidence.__main__:main  (src/research/evidence/__main__.py:10-36)
   10| def main() -> int:
   11|     p = argparse.ArgumentParser(
   12|         description="Query the XAUUSD parquet projections as an evidence layer (not a dataset)."
   13|     )
   14|     p.add_argument("--out", default=str(DEFAULT_OUT))
   15|     p.add_argument("--question", default=None, help="Optional research question to route.")
   16|     p.add_argument(
   17|         "--atlas",
   18|         choices=("leakage", "state_value", "asymmetry"),
   19|         default=None,
   20|         help="Run one atlas only.",
   21|     )
   22|     p.add_argument("--max-rows", type=int, default=None, help="Debug cap; omit for the full corpus.")
   23|     args = p.parse_args()
   24|     cfg = DriverConfig(
   25|         out_dir=Path(args.out),
   26|         question=args.question,
   27|         atlas=args.atlas,
   28|         max_rows=args.max_rows,
   29|     )
   30|     report = run(cfg)
   31|     path = write_report(report, cfg.out_dir)
   32|     print(
   33|         f"records={report['n_records']} loaded={report['loaded_n']} "
   34|         f"route={report['route']} wrote={path}"
   35|     )
   36|     return 0

### research.evidence.driver:run  (src/research/evidence/driver.py:110-170)
  110| def run(cfg: DriverConfig | None = None) -> dict[str, Any]:
  111|     if cfg is None:
  112|         raise ConfigKeyMissingError(
  113|             ["out_dir", "question", "atlas", "max_rows"],
  114|             section="evidence.driver", consumer="DriverConfig",
  115|         )
  116|     assert_join("opportunities", "clean_labels")
  117|     assert_join("events", "telemetry")
  118| 
  119|     status = {sid: projection_status(s.jsonl) for sid, s in SURFACES.items()}
  120|     loaded_cols = {sid: _load_cols(surf, cfg.max_rows) for sid, surf in SURFACES.items()}
  121|     loaded_n = {k: _n(v) for k, v in loaded_cols.items()}
  122| 
  123|     lab_cols = loaded_cols["clean_labels"]
  124|     opp_cols = loaded_cols["opportunities"]
  125|     grain = _grain_check(opp_cols, lab_cols)
  126|     if lab_cols and opp_cols:
  127|         lab_cols = join_cols(opp_cols, lab_cols)
  128|         grain["joined_n"] = _n(lab_cols)
  129|     tel_cols = loaded_cols["telemetry"] or None
  130|     ev_cols = loaded_cols["events"] or None
  131| 
  132|     if cfg.atlas:
  133|         recs = run_named(cfg.atlas, lab=lab_cols or None, tel=tel_cols, ev=ev_cols)
  134|         route = cfg.atlas
  135|     elif cfg.question:
  136|         recs = answer_question(cfg.question, lab=lab_cols or None, tel=tel_cols, ev=ev_cols)
  137|         route = recs[0].extra.get("route") if recs else None
  138|     else:
  139|         recs = []
  140|         if lab_cols:
  141|             for name in (
  142|                 "census", "regimes", "quality", "exits", "ontology", "graph",
  143|                 "leakage", "state_value", "asymmetry",
  144|             ):
  145|                 recs.extend(run_named(name, lab=lab_cols, tel=tel_cols, ev=ev_cols))
  146|         if tel_cols:
  147|             recs.extend(run_named("lifecycle", lab=lab_cols, tel=tel_cols, ev=ev_cols))
  148|         route = "all"
  149| 
  150|     report = {
  151|         "generated_at": datetime.now(timezone.utc).isoformat(),
  152|         "change_id": "CH-evidence-atlases",
  153|         "authority": "RESEARCH_ONLY",
  154|         "parquet_available": parquet_available(),
  155|         "projection_status": status,
  156|         "fresh": {k: v == FRESH for k, v in status.items()},
  157|         "loaded_n": loaded_n,
  158|         "grain": grain,
  159|         "question": cfg.question,
  160|         "route": route,
  161|         "n_records": len(recs),
  162|         "records": [r.to_dict() if isinstance(r, EvidenceRecord) else r for r in recs],
  163|         "not": [
  164|             "training dataset",
  165|             "XGBoost feature store",
  166|             "production authority",
  167|             "one shared lifecycle across all four files",
  168|         ],
  169|     }
  170|     return report

### research.evidence.catalog:assert_join  (src/research/evidence/catalog.py:134-147)
  134| def assert_join(*surface_ids: str) -> None:
  135|     """Refuse a 1:1 join that would invent a shared lifecycle the files do not have."""
  136|     key = frozenset(surface_ids)
  137|     if len(key) < 2:
  138|         return
  139|     if key not in LEGAL_JOINS:
  140|         roles = ", ".join(
  141|             f"{i}={SURFACES[i].grain}" if i in SURFACES else i for i in sorted(key)
  142|         )
  143|         raise IllegalJoinError(
  144|             f"illegal evidence join {{{', '.join(sorted(key))}}} ({roles}). "
  145|             "The 94k bar×direction ledger does not share identity with the later "
  146|             "CRT spine journal. Query each grain separately."
  147|         )

### research.evidence.driver:_load_cols  (src/research/evidence/driver.py:78-84)
   78| def _load_cols(surf: Surface, max_rows: int | None) -> dict[str, list]:
   79|     src = surf.jsonl
   80|     pq_path = src.with_suffix(".parquet")
   81|     if projection_status(src) == FRESH and parquet_available() and pq_path.exists():
   82|         return _read_parquet_cols(pq_path, max_rows)
   83|     rows = _load_surface(surf, max_rows)
   84|     return rows_to_cols(rows) if rows else {}

### research.evidence.driver:_read_parquet_cols  (src/research/evidence/driver.py:51-61)
   51| def _read_parquet_cols(parquet_path: Path, max_rows: int | None) -> dict[str, list]:
   52|     import pyarrow.dataset as ds
   53|     import pyarrow.parquet as pq
   54| 
   55|     if parquet_path.is_dir():
   56|         table = ds.dataset(str(parquet_path), format="parquet").to_table()
   57|     else:
   58|         table = pq.read_table(parquet_path)
   59|     if max_rows is not None:
   60|         table = table.slice(0, max_rows)
   61|     return {name: table.column(name).to_pylist() for name in table.column_names}

### research.evidence.driver:_load_surface  (src/research/evidence/driver.py:64-75)
   64| def _load_surface(surf: Surface, max_rows: int | None) -> list[dict]:
   65|     src = surf.jsonl
   66|     if not src.exists():
   67|         return []
   68|     rows: list[dict] = []
   69|     for rec in iter_records(src):
   70|         if rec.get("type") == "run_header" or rec.get("kind") == "run_header":
   71|             continue
   72|         rows.append(rec)
   73|         if max_rows is not None and len(rows) >= max_rows:
   74|             break
   75|     return rows

### research.evidence.queries:rows_to_cols  (src/research/evidence/queries.py:105-114)
  105| def rows_to_cols(rows: Sequence[dict]) -> dict[str, list]:
  106|     flat = [flatten_row(r) for r in rows]
  107|     keys: set[str] = set()
  108|     for r in flat:
  109|         keys.update(r)
  110|     cols: dict[str, list] = {k: [] for k in keys}
  111|     for r in flat:
  112|         for k in keys:
  113|             cols[k].append(r.get(k))
  114|     return cols

### research.evidence.queries:flatten_row  (src/research/evidence/queries.py:91-102)
   91| def flatten_row(row: dict) -> dict:
   92|     """Lift nested `features` / `diagnostics` so queries see `features.atr` keys."""
   93|     out = dict(row)
   94|     feat = row.get("features")
   95|     if isinstance(feat, dict):
   96|         for k, v in feat.items():
   97|             out.setdefault(f"features.{k}", v)
   98|     diag = row.get("diagnostics")
   99|     if isinstance(diag, dict):
  100|         for k, v in diag.items():
  101|             out.setdefault(f"diagnostics.{k}", v)
  102|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.driver:write_report  src/research/evidence/driver.py:173  `def write_report(report: dict[str, Any], out_dir: Path) -> Path:`
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- utils.parquet_store:projection_status  src/utils/parquet_store.py:121  `def projection_status(src: "Path | str", *, strict: bool = False) -> str:`  - FRESH / STALE / ABSENT / UNAVAILABLE for the projection of *src*.
- research.evidence.driver:_n  src/research/evidence/driver.py:87  `def _n(cols: dict[str, list]) -> int:`
- research.evidence.driver:_grain_check  src/research/evidence/driver.py:93  `def _grain_check(opp: dict[str, list], lab: dict[str, list]) -> dict[str, Any]:`
- research.evidence.queries:join_cols  src/research/evidence/queries.py:137  `def join_cols(opp_cols: dict[str, list], lab_cols: dict[str, list]) -> dict[str, list]:`  - Same legal join as join_ledger, over already-flattened column maps.
- research.evidence.queries:run_named  src/research/evidence/queries.py:720  `def run_named(`
- research.evidence.queries:answer_question  src/research/evidence/queries.py:781  `def answer_question(`
- utils.parquet_store:parquet_available  src/utils/parquet_store.py:84  `def parquet_available() -> bool:`  - True when pyarrow imported. Callers degrade to JSONL when False.
- utils.parquet_store:iter_records  src/utils/parquet_store.py:594  `def iter_records(`  - Stream records from *path*, preferring a FRESH Parquet projection.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.evidence.driver.DriverConfig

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


EPIC-86 TIER D batch 67 (wave D2): 6 flows, ~1476 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0108 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0108 (tier D) - root scripts.analysis.geometry_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _build_env -> _price_tok -> _unwrap -> _resolve_form -> _Form.__init__ -> _small_const -> _qty_of -> _div_form
- Called from: scripts.analysis.geometry_census:_funcmap, scripts.analysis.geometry_census:_role_for, scripts.analysis.geometry_census:_subforms, scripts.analysis.geometry_census:_transportish, scripts.analysis.geometry_census:scan_source

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.geometry_census:_build_env  (scripts/analysis/geometry_census.py:335-348)
  335| def _build_env(fn_body, funcmap):
  336|     """Single-level alias map: name -> ('price', tok, base) | ('form', F). Two passes for chains."""
  337|     env: dict = {}
  338|     for _ in (0, 1):
  339|         for st in fn_body:
  340|             if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
  341|                 nm = st.targets[0].id
  342|                 tok, _w, base = _price_tok(st.value, env)
  343|                 if tok:
  344|                     env[nm] = ("price", tok, base); continue
  345|                 f = _resolve_form(st.value, env, funcmap)
  346|                 if f:
  347|                     env[nm] = ("form", f.form)
  348|     return env

### scripts.analysis.geometry_census:_price_tok  (scripts/analysis/geometry_census.py:149-166)
  149| def _price_tok(node, env):
  150|     """(canonical_token, weak, base) — `base` identifies the OWNING candle/object (same-candle
  151|     guard: `retest.close - disp.open` must NOT match F1). Bare names share base ''."""
  152|     node = _unwrap(node)
  153|     if isinstance(node, ast.Name):
  154|         e = env.get(node.id)
  155|         if e and e[0] == "price":
  156|             return e[1], False, (e[2] if len(e) > 2 else "")
  157|         canon = _PRICE_LOOKUP.get(node.id.lower())
  158|         if canon:
  159|             return canon, node.id.lower() in _WEAK_TOKENS, ""
  160|     if isinstance(node, ast.Attribute) and node.attr in _PRICE:
  161|         return node.attr, False, ast.dump(node.value, annotate_fields=False)[:80]
  162|     if isinstance(node, ast.Subscript):
  163|         k = node.slice
  164|         if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value in _PRICE:
  165|             return k.value, False, ast.dump(node.value, annotate_fields=False)[:80]
  166|     return None, False, None

### scripts.analysis.geometry_census:_unwrap  (scripts/analysis/geometry_census.py:136-146)
  136| def _unwrap(node):
  137|     """float(x) / x.clip(lower=eps) / np.where guard unwrap for denominator analysis."""
  138|     while True:
  139|         if isinstance(node, ast.Call):
  140|             f = node.func
  141|             leaf = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
  142|             if leaf in ("float", "int") and node.args:
  143|                 node = node.args[0]; continue
  144|             if leaf == "clip" and isinstance(f, ast.Attribute):
  145|                 node = f.value; continue
  146|         return node

### scripts.analysis.geometry_census:_resolve_form  (scripts/analysis/geometry_census.py:205-297)
  205| def _resolve_form(node, env, funcmap):  # noqa: C901  (pattern matcher — deliberately explicit)
  206|     """Return _Form for a geometry expression, else None. Single-level alias + helper resolution."""
  207|     node = _unwrap(node)
  208| 
  209|     if isinstance(node, ast.Name):
  210|         e = env.get(node.id)
  211|         if e and e[0] == "form":
  212|             return _Form(e[1], {"alias_resolved"})
  213|         return None
  214| 
  215|     if isinstance(node, ast.Call):
  216|         f = node.func
  217|         leaf = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
  218|         # abs(close - open) — same-candle only
  219|         if leaf == "abs" and node.args:
  220|             a = _unwrap(node.args[0])
  221|             if isinstance(a, ast.BinOp) and isinstance(a.op, ast.Sub):
  222|                 t1, w1, b1 = _price_tok(a.left, env); t2, w2, b2 = _price_tok(a.right, env)
  223|                 if {t1, t2} == {"open", "close"} and b1 == b2:
  224|                     return _Form("F1_BODY", weak=w1 or w2)
  225|         # max(...) — eps floor / clip-at-zero / max(upper,lower) is NOT geometry
  226|         if leaf in ("max", "maximum") and len(node.args) == 2:
  227|             a, b = node.args
  228|             if _small_const(b):
  229|                 inner = _resolve_form(a, env, funcmap) or _qty_of(a, env, funcmap)
  230|                 if inner:
  231|                     inner.flags.add("eps_floor" if (_unwrap(b).value or 0) > 0 else "clip0")
  232|                     return inner
  233|             if _small_const(a):
  234|                 inner = _resolve_form(b, env, funcmap) or _qty_of(b, env, funcmap)
  235|                 if inner:
  236|                     inner.flags.add("eps_floor" if (_unwrap(a).value or 0) > 0 else "clip0")
  237|                     return inner
  238|         # np.where(cond, A, B) → guarded form
  239|         if leaf == "where" and len(node.args) == 3:
  240|             for br in node.args[1:]:
  241|                 inner = _resolve_form(br, env, funcmap)
  242|                 if inner:
  243|                     inner.flags.add("guarded")
  244|                     return inner
  245|         # np.divide / Series.div / safe_divide → division semantics
  246|         if leaf in _DIV_CALLS:
  247|             args = list(node.args)
  248|             if isinstance(f, ast.Attribute) and len(args) == 1:   # series.divide(den)
  249|                 args = [f.value, args[0]]
  250|             if len(args) >= 2:
  251|                 return _div_form(args[0], args[1], env, funcmap)
  252|         # helper-return resolution (single-level, same module)
  253|         if isinstance(f, ast.Name) and f.id in funcmap:
  254|             return _Form(funcmap[f.id], {"helper_resolved"})
  255| 
  256|     # ternary guard: X if cond else fallback → guarded form (e.g. body/tw if tw > 1e-8 else 0.0)
  257|     if isinstance(node, ast.IfExp):
  258|         for br in (node.body, node.orelse):
  259|             inner = _resolve_form(br, env, funcmap)
  260|             if inner:
  261|                 inner.flags.add("guarded")
  262|                 return inner
  263| 
  264|     if isinstance(node, ast.BinOp):
  265|         if isinstance(node.op, ast.Sub):
  266|             lt, lw, lb = _price_tok(node.left, env); rt, rw, rb = _price_tok(node.right, env)
  267|             if lt == "high" and rt == "low" and lb == rb:
  268|                 return _Form("F2_RANGE", weak=lw or rw)
  269|             # high - max(open, close) — same candle across all three tokens
  270|             r = _unwrap(node.right)
  271|             if lt == "high" and isinstance(r, ast.Call):
  272|                 rf = r.func
  273|                 rleaf = rf.attr if isinstance(rf, ast.Attribute) else (rf.id if isinstance(rf, ast.Name) else "")
  274|                 if rleaf in ("max", "maximum") and len(r.args) == 2:
  275|                     (t1, _w1, b1), (t2, _w2, b2) = _price_tok(r.args[0], env), _price_tok(r.args[1], env)
  276|                     if {t1, t2} == {"open", "close"} and b1 == b2 == lb:
  277|                         return _Form("F3_UPPER")
  278|             # min(open, close) - low — same candle across all three tokens
  279|             lnode = _unwrap(node.left)
  280|             if rt == "low" and isinstance(lnode, ast.Call):
  281|                 lf = lnode.func
  282|                 lleaf = lf.attr if isinstance(lf, ast.Attribute) else (lf.id if isinstance(lf, ast.Name) else "")
  283|                 if lleaf in ("min", "minimum") and len(lnode.args) == 2:
  284|                     (t1, _w1, b1), (t2, _w2, b2) = _price_tok(lnode.args[0], env), _price_tok(lnode.args[1], env)
  285|                     if {t1, t2} == {"open", "close"} and b1 == b2 == rb:
  286|                         return _Form("F4_LOWER")
  287|             # RANGE - BODY  → total_wick
  288|             lq = _qty_of(node.left, env, funcmap); rq = _qty_of(node.right, env, funcmap)
  289|             if lq and rq and lq.form in ("F2_RANGE", "RANGE", "WICKSZ") and rq.form in ("F1_BODY", "BODY"):
  290|                 return _Form("F5_TOTALW", lq.flags | rq.flags)
  291|         if isinstance(node.op, ast.Add):
  292|             lq = _qty_of(node.left, env, funcmap); rq = _qty_of(node.right, env, funcmap)
  293|             if lq and rq and {lq.form, rq.form} in ({"F3_UPPER", "F4_LOWER"}, {"UPPER", "LOWER"}):
  294|                 return _Form("F5_TOTALW", lq.flags | rq.flags)
  295|         if isinstance(node.op, ast.Div):
  296|             return _div_form(node.left, node.right, env, funcmap)
  297|     return None

### scripts.analysis.geometry_census:_qty_of  (scripts/analysis/geometry_census.py:180-202)
  180| def _qty_of(node, env, funcmap):
  181|     """Resolve a node to a quantity: a canonical form, or a name-mediated ('NAME', symbol)."""
  182|     f = _resolve_form(node, env, funcmap)
  183|     if f:
  184|         return f
  185|     node = _unwrap(node)
  186|     if isinstance(node, ast.Name):
  187|         e = env.get(node.id)
  188|         if e and e[0] == "form":
  189|             return _Form(e[1])
  190|         q = _QTY_LOOKUP.get(node.id.lstrip("_").lower())
  191|         if q:
  192|             return _Form(q, {"name_mediated"})
  193|     if isinstance(node, ast.Attribute) and node.attr in GOVERNED | set(_QTY_LOOKUP):
  194|         q = _QTY_LOOKUP.get(node.attr)
  195|         return _Form(q or f"NAME:{node.attr}", {"name_mediated"})
  196|     if isinstance(node, ast.Subscript):
  197|         k = node.slice
  198|         if isinstance(k, ast.Constant) and isinstance(k.value, str):
  199|             q = _QTY_LOOKUP.get(k.value)
  200|             if q:
  201|                 return _Form(q, {"name_mediated"})
  202|     return None

### scripts.analysis.geometry_census:_div_form  (scripts/analysis/geometry_census.py:300-315)
  300| def _div_form(num, den, env, funcmap):
  301|     nq = _qty_of(num, env, funcmap)
  302|     dq = _qty_of(den, env, funcmap)
  303|     if not (nq or dq):
  304|         return None
  305|     def base(q):
  306|         return {"F1_BODY": "BODY", "F2_RANGE": "RANGE", "F3_UPPER": "UPPER", "F4_LOWER": "LOWER",
  307|                 "F5_TOTALW": "TOTALW"}.get(q, q)
  308|     nb = base(nq.form) if nq else "?"
  309|     db = base(dq.form) if dq else "?"
  310|     flags = (nq.flags if nq else set()) | (dq.flags if dq else set())
  311|     if nq and dq:
  312|         return _Form(_FORM_CANON.get((nb, db), f"DIV({nb},{db})"), flags)
  313|     # one-sided resolution: a division that CONSUMES a geometry quantity is still a derivation
  314|     flags.add("partial_div")
  315|     return _Form(f"DIV({nb},{db})", flags)
TRIVIAL (omitted, <= 4 lines): _Form.__init__, _small_const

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


============================== PACKET D-0116 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0116 (tier D) - root scripts.analysis.implementation_model_validation_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): align_report -> validate_gaussian_trained [i] -> validate_zone_gate [i] -> validate_rr_polarity [i] -> validate_rr_fusion [i] -> validate_tradenet [i] -> validate_bitnet [i] -> build_execution_matrix [i]
- Called from: scripts.analysis.implementation_model_validation_xauusd:main, scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_heuristic

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.implementation_model_validation_xauusd:align_report  (scripts/analysis/implementation_model_validation_xauusd.py:294-321)
  294| def align_report(
  295|     expected: List[str],
  296|     received: List[str],
  297|     *,
  298|     aliases: Optional[dict] = None,
  299| ) -> dict:
  300|     exp, rec = list(expected), list(received)
  301|     exp_set, rec_set = set(exp), set(rec)
  302|     missing = [n for n in exp if n not in rec_set]
  303|     extra = [n for n in rec if n not in exp_set]
  304|     order_match = exp == rec
  305|     # alias-aware remapped expected
  306|     aliases = aliases or {}
  307|     remapped = [aliases.get(n, n) for n in exp]
  308|     remapped_missing = [n for n in remapped if n not in rec_set]
  309|     return {
  310|         "expected_dim": len(exp),
  311|         "received_dim": len(rec),
  312|         "expected": exp,
  313|         "received": rec,
  314|         "missing": missing,
  315|         "extra": extra,
  316|         "order_match_exact": order_match,
  317|         "name_set_match": missing == [] and extra == [],
  318|         "alias_remapped_expected": remapped,
  319|         "alias_remapped_missing": remapped_missing,
  320|         "alias_alignment_ok": remapped_missing == [] and len(remapped) == len(exp),
  321|     }

### scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_trained  (scripts/analysis/implementation_model_validation_xauusd.py:577-751)
  577| def validate_gaussian_trained(
  578|     records: List[dict], reports: List[ModelReport]
  579| ) -> np.ndarray:
  580|     """Force-load selected trained Gaussian NB checkpoints (not the live path)."""
  581|     from pathlib import Path as P
  582|     from training.trainer import load_gaussian_model
  583|     from features.dataset_builder import extract_feature_vector
  584|     from features.feature_schema import (
  585|         CANONICAL_FEATURE_ORDER,
  586|         FEATURE_ORDER_HASH,
  587|         SCHEMA_V3_ALIASES,
  588|     )
  589| 
  590|     scores = np.full(len(records), np.nan)
  591|     r = ModelReport(model="Gaussian_trained_NB", kind="trained")
  592|     r.consumer = "NOT on live spine when removed_selector=heuristic (orphan vs selection)"
  593|     r.wiring = {
  594|         "documented_intent": "trained GaussianNB on registry-selected version",
  595|         "runtime_truth": "MLGaussianEngine only when removed_selector=ml|shadow_ml",
  596|         "runtime_enabled": False,
  597|         "selection": "active_models.yaml gaussian.identity.selection.by_instrument (BNB/ETH only)",
  598|         "active_config_removed_selector": "heuristic",
  599|     }
  600| 
  601|     # Prefer BNB 38-dim active entry; also try ETH 35-dim for schema contrast
  602|     candidates = [
  603|         ("p5_20260524T120449", "models/BNBUSDT/bnbusdt_balanced_20260524/gaussian_p5_20260524T120449.json", 38),
  604|         ("v5_auto_2026_06_eth", "models/ETHUSDT/20260519_113806/gaussian_v5_auto_2026_06_eth.json", 35),
  605|     ]
  606| 
  607|     loaded_any = False
  608|     for version, path, expected_dim in candidates:
  609|         p = P(path)
  610|         entry = {
  611|             "version": version,
  612|             "path": path,
  613|             "exists": p.exists(),
  614|             "expected_dim": expected_dim,
  615|         }
  616|         if not p.exists():
  617|             r.add_bug("High", "GAUSSIAN_CKPT_MISSING", f"checkpoint missing: {path}", entry)
  618|             r.load_detail.setdefault("candidates", []).append(entry)
  619|             continue
  620|         entry["sha256"] = _sha256_file(p)
  621|         try:
  622|             # load_gaussian_model prepends models/ — strip if present
  623|             mf = path
  624|             if mf.replace("\\", "/").startswith("models/"):
  625|                 mf = mf.replace("\\", "/")[len("models/"):]
  626|             model, scaler, meta = load_gaussian_model(mf)
  627|             entry["loaded"] = True
  628|             entry["model_n_features"] = getattr(model, "n_features", None)
  629|             entry["meta_keys"] = list(meta.keys()) if isinstance(meta, dict) else type(meta).__name__
  630|             entry["feature_order_hash_model"] = (meta or {}).get("feature_order_hash") if isinstance(meta, dict) else None
  631|             entry["feature_schema"] = (meta or {}).get("feature_schema") if isinstance(meta, dict) else None
  632|             entry["feature_schema_resolved"] = (meta or {}).get("feature_schema_resolved") if isinstance(meta, dict) else None
  633|             entry["schema_alignment"] = (meta or {}).get("schema_alignment") if isinstance(meta, dict) else None
  634|             entry["name_anchored"] = bool((meta or {}).get("name_anchored")) if isinstance(meta, dict) else False
  635|             # schema may be on disk bundle
  636|             bundle = json.loads(p.read_text(encoding="utf-8"))
  637|             entry["bundle_feature_schema"] = bundle.get("feature_schema")
  638|             entry["bundle_feature_order_hash"] = bundle.get("feature_order_hash")
  639|             entry["runtime_feature_order_hash"] = FEATURE_ORDER_HASH
  640|             entry["hash_match"] = (
  641|                 bundle.get("feature_order_hash") == FEATURE_ORDER_HASH
  642|                 if bundle.get("feature_order_hash") else False
  643|             )
  644|             r.load_detail.setdefault("candidates", []).append(entry)
  645| 
  646|             schema_saved = list(bundle.get("feature_schema") or [])
  647|             schema_resolved = list(
  648|                 (meta or {}).get("feature_schema_resolved") or []
  649|             )
  650|             align = align_report(schema_saved, list(CANONICAL_FEATURE_ORDER), aliases=SCHEMA_V3_ALIASES)
  651|             align["resolved_order"] = schema_resolved
  652|             align["name_anchored"] = bool(schema_resolved)
  653|             align["schema_alignment"] = (meta or {}).get("schema_alignment")
  654|             r.feature_alignment[version] = align
  655| 
  656|             # Name-anchored contract (P0): raw name mismatch is expected for v3
  657|             # checkpoints; resolved subset is the implementation truth.
  658|             if schema_resolved and (meta or {}).get("name_anchored"):
  659|                 r.notes.append("name_anchored")
  660|                 r.add_bug(
  661|                     "Low",
  662|                     "GAUSSIAN_NAME_ANCHORED_OK",
  663|                     f"Trained Gaussian {version} loads via name-anchored subset "
  664|                     f"(alignment={(meta or {}).get('schema_alignment')}, "
  665|                     f"n={len(schema_resolved)}); not ambient-vector truncate.",
  666|                     {"resolved_dim": len(schema_resolved), "live_dim": len(CANONICAL_FEATURE_ORDER)},
  667|                 )
  668|             elif not align["name_set_match"]:
  669|                 r.add_bug(
  670|                     "Critical",
  671|                     "GAUSSIAN_SCHEMA_DRIFT_V4",
  672|                     f"Trained Gaussian {version} cannot name-align to live v4 schema",
  673|                     {"missing": align["missing"], "extra": align["extra"], "dim_model": model.n_features},
  674|                 )
  675| 
  676|             # Execute primary (BNB 38) via name-anchored extract — never ambient slice
  677|             if version.startswith("p5_") or not loaded_any:
  678|                 from features.gaussian_schema_contract import extract_model_feature_vector
  679| 
  680|                 exceptions = 0
  681|                 fallback = 0
  682|                 confs = []
  683|                 order = schema_resolved or schema_saved
  684|                 for i, feat in enumerate(records):
  685|                     try:
  686|                         if order:
  687|                             try:
  688|                                 vec = extract_model_feature_vector(feat, order)
  689|                             except Exception:
  690|                                 # fallback: alias map saved names
  691|                                 vec_named = []
  692|                                 for name in order:
  693|                                     if name in feat:
  694|                                         vec_named.append(float(feat[name]))
  695|                                     elif name in SCHEMA_V3_ALIASES and SCHEMA_V3_ALIASES[name] in feat:
  696|                                         vec_named.append(float(feat[SCHEMA_V3_ALIASES[name]]))
  697|                                     else:
  698|                                         raise KeyError(name)
  699|                                 vec = vec_named
  700|                         else:
  701|                             fallback += 1
  702|                             scores[i] = 0.5
  703|                             continue
  704|                         if len(vec) != model.n_features:
  705|                             fallback += 1
  706|                             scores[i] = 0.5
  707|                             continue
  708|                         scaled = scaler.transform_one(vec)
  709|                         expected_rr, confidence, _probs = model.predict_expected_rr(scaled)
  710|                         sc = 1.0 / (1.0 + math.exp(-float(expected_rr)))
  711|                         scores[i] = max(0.0, min(1.0, sc))
  712|                         confs.append(float(confidence))
  713|                     except Exception as e:
  714|                         exceptions += 1
  715|                         scores[i] = float("nan")
  716|                         if exceptions <= 3:
  717|                             r.notes.append(f"gauss_ml[{i}]: {type(e).__name__}: {e}")
  718|                 r.executed = True
  719|                 loaded_any = True
  720|                 r.loaded = True
  721|                 r.runtime = {
  722|                     "executed_version": version,
  723|                     "exceptions": exceptions,
  724|                     "fallback_dim_mismatch": fallback,
  725|                     "n": len(records),
  726|                     "path": "name_anchored_extract",
  727|                     "confidence_stats": _stats(np.array(confs, dtype=float)) if confs else {},
  728|                 }
  729|                 r.output_stats = _stats(scores)
  730|                 # Contract-OK when name-anchored and scores produced without exception
  731|                 r.features_ok = bool(schema_resolved) and exceptions == 0 and fallback == 0
  732|                 r.outputs_healthy = exceptions == 0 and not r.output_stats.get("is_constant")
  733|                 # Not on live spine (removed_selector=heuristic) → ORPHAN even if contract-OK
  734|                 r.status = "EXECUTED_ORPHAN" if r.features_ok else (
  735|                     "EXECUTED_WITH_SCHEMA_DRIFT" if not r.features_ok else "DEGRADED"
  736|                 )
  737|                 if r.features_ok and r.output_stats.get("is_saturated_near_bound"):
  738|                     r.notes.append(
  739|                         "scores saturated near 1.0 on XAUUSD — descriptive only; "
  740|                         "no economic authority (research-only path)"
  741|                     )
  742|         except Exception as e:
  743|             entry["loaded"] = False
  744|             entry["error"] = f"{type(e).__name__}: {e}"
  745|             r.load_detail.setdefault("candidates", []).append(entry)
  746|             r.add_bug("Critical", "GAUSSIAN_CKPT_LOAD_FAIL", f"{version}: {e}", entry)
  747| 
  748|     if not r.loaded:
  749|         r.status = "LOAD_FAIL"
  750|     reports.append(r)
  751|     return scores

### scripts.analysis.implementation_model_validation_xauusd:validate_zone_gate  (scripts/analysis/implementation_model_validation_xauusd.py:754-985)
  754| def validate_zone_gate(records: List[dict], reports: List[ModelReport]) -> np.ndarray:
  755|     """Validate the LIVE ZoneGate path (v4 remapped artifact), not the retired v3 file.
  756| 
  757|     Production truth (SCHEMA-V4-VECTOR-MIGRATION B6):
  758|       engine_runner.feature_cluster_similarity_registry_path = models/zone_registry_v4_2026_07.json
  759|       zone_gate_registry active = v4_gaussian_runtime_2026_07
  760|       v3 models/zone_registry.json is retained and must still FAIL_CLOSED on load.
  761|     """
  762|     from engines.live_engine import get_zone_gate, ZoneFeatureOrderError, BitNetZoneGate
  763|     from engines.zone_cluster_score import score_zone_cluster
  764|     from features.feature_schema import CANONICAL_FEATURE_ORDER, SCHEMA_V3_ALIASES
  765|     from config_layer.production_config import get_prod_section
  766|     from config_layer.model_resolver import resolve_zone_gate_runtime
  767|     from pathlib import Path as P
  768| 
  769|     r = ModelReport(model="ZoneGate", kind="trained")
  770|     r.consumer = "fusion slot 'feature_cluster_similarity' + hard gate (feature_cluster_similarity_mode=hard)"
  771|     r.wiring = {
  772|         "documented_intent": "feature-space neighbourhood historically good",
  773|         "runtime_enabled": True,
  774|         "active_models_status": "selected_and_enabled",
  775|         "registry": "models/zone_gate_registry.json",
  776|         "config_key": "engine_runner.feature_cluster_similarity_registry_path",
  777|         "remap": "ALIGNMENT_REMAP v4 (macd_hist→macd_hist_z, wick_size→candle_range; session weight=0)",
  778|     }
  779| 
  780|     scores = np.full(len(records), np.nan)
  781|     reg_path = "models/zone_gate_registry.json"
  782|     retired_v3 = "models/zone_registry.json"
  783| 
  784|     # Resolve production path (HOW + WHO parity)
  785|     er = get_prod_section("engine_runner")
  786|     how_path = str(er.get("feature_cluster_similarity_registry_path", ""))
  787|     try:
  788|         resolved = resolve_zone_gate_runtime(how_path=how_path)
  789|         path = str(resolved.require_artifact()).replace("\\", "/")
  790|         # prefer repo-relative if under cwd
  791|         try:
  792|             path = str(P(path).resolve().relative_to(ROOT)).replace("\\", "/")
  793|         except Exception:
  794|             pass
  795|         r.load_detail["resolver"] = {
  796|             "version": getattr(resolved, "version", None),
  797|             "artifact_path": path,
  798|             "identity_parity": getattr(resolved, "identity_parity", None),
  799|             "how_path": how_path,
  800|         }
  801|     except Exception as e:
  802|         path = how_path or "models/zone_registry_v4_2026_07.json"
  803|         r.load_detail["resolver_error"] = f"{type(e).__name__}: {e}"
  804|         r.add_bug("High", "ZONEGATE_RESOLVER_ERROR", str(e), how_path)
  805| 
  806|     r.wiring["artifact"] = path
  807|     bundle = json.loads(P(path).read_text(encoding="utf-8")) if P(path).exists() else {}
  808|     feature_order = list(bundle.get("feature_order") or [])
  809|     r.load_detail.update({
  810|         "artifact_path": path,
  811|         "artifact_exists": P(path).exists(),
  812|         "artifact_sha256": _sha256_file(P(path)) if P(path).exists() else None,
  813|         "registry_path": reg_path,
  814|         "registry_exists": P(reg_path).exists(),
  815|         "n_zones": len(bundle.get("zones") or []),
  816|         "schema_version": bundle.get("schema_version"),
  817|         "feature_order_dim": len(feature_order),
  818|         "feature_order": feature_order,
  819|         "scored_dims_note": "38-name subset of 39-dim v4 (macd_hist_raw absent by design)",
  820|     })
  821| 
  822|     if P(reg_path).exists():
  823|         zreg = json.loads(P(reg_path).read_text(encoding="utf-8"))
  824|         active = {k: v for k, v in zreg.items() if isinstance(v, dict) and v.get("active")}
  825|         r.load_detail["registry_active"] = {
  826|             k: {"model_file": v.get("model_file"), "version": v.get("version")}
  827|             for k, v in active.items()
  828|         }
  829| 
  830|     # Alignment: remapped names must be a subset of live schema (not necessarily equal)
  831|     live = list(CANONICAL_FEATURE_ORDER)
  832|     missing = [n for n in feature_order if n not in live]
  833|     extra_live = [n for n in live if n not in set(feature_order)]
  834|     r.feature_alignment = {
  835|         "expected_trained_order": feature_order,
  836|         "received_live_order": live,
  837|         "trained_dim": len(feature_order),
  838|         "live_dim": len(live),
  839|         "missing_from_live": missing,
  840|         "live_names_not_scored": extra_live,
  841|         "renames_applied": dict(SCHEMA_V3_ALIASES),
  842|         "name_set_subset_ok": missing == [],
  843|         "has_macd_hist_z": "macd_hist_z" in feature_order,
  844|         "has_candle_range": "candle_range" in feature_order,
  845|         "no_v3_names": not ({"macd_hist", "wick_size"} & set(feature_order)),
  846|     }
  847|     r.features_ok = missing == [] and r.feature_alignment["no_v3_names"]
  848| 
  849|     # Retired v3 must still fail-closed (regression pin)
  850|     try:
  851|         BitNetZoneGate(zone_path=retired_v3)
  852|         r.add_bug(
  853|             "Critical",
  854|             "ZONEGATE_V3_STILL_LOADS",
  855|             "Retired v3 zone_registry.json loaded under v4 — safety net broken",
  856|             retired_v3,
  857|         )
  858|         r.load_detail["v3_retired_load"] = "UNEXPECTED_OK"
  859|     except ZoneFeatureOrderError as e:
  860|         r.load_detail["v3_retired_load"] = f"FAIL_CLOSED_OK: {e}"
  861|         r.notes.append("Retired v3 artifact correctly refuses load (fail-closed regression pin).")
  862|     except Exception as e:
  863|         r.load_detail["v3_retired_load"] = f"{type(e).__name__}: {e}"
  864| 
  865|     # Production v4 load
  866|     try:
  867|         zg = get_zone_gate(path)
  868|         r.loaded = True
  869|         r.load_detail["get_zone_gate"] = "OK"
  870|         r.load_detail["gate_feature_order"] = getattr(zg, "feature_order", None)
  871|         r.load_detail["n_zones_loaded"] = len(getattr(zg, "_zones", []) or [])
  872|     except ZoneFeatureOrderError as e:
  873|         r.loaded = False
  874|         r.status = "LOAD_FAIL_SCHEMA"
  875|         r.load_detail["get_zone_gate"] = f"ZoneFeatureOrderError: {e}"
  876|         r.add_bug(
  877|             "Critical",
  878|             "ZONEGATE_V4_FEATURE_ORDER_BLOCK",
  879|             f"Promoted v4 ZoneGate refused load: {e}",
  880|             str(e),
  881|         )
  882|     except Exception as e:
  883|         r.loaded = False
  884|         r.status = "LOAD_FAIL"
  885|         r.load_detail["get_zone_gate"] = f"{type(e).__name__}: {e}"
  886|         r.add_bug("Critical", "ZONEGATE_LOAD_FAIL", str(e), traceback.format_exc(limit=4))
  887| 
  888|     # Execute production scoring path (score_zone_cluster — same as EngineRunner)
  889|     if r.loaded and records:
  890|         zcfg = er.get("feature_cluster_similarity") or {}
  891|         thr = float(er.get("feature_cluster_similarity_cluster_threshold", zcfg.get("threshold", 0.25)) or 0.25)
  892|         # knobs from engine_runner
  893|         try:
  894|             thr = float(_cfg_thr) if (_cfg_thr := er.get("feature_cluster_similarity_cluster_threshold")) is not None else thr
  895|         except Exception:
  896|             pass
  897|         cluster_min_n = int((zcfg.get("cluster_min_n") if isinstance(zcfg, dict) else None) or 2)
  898|         cluster_spread_max = float((zcfg.get("cluster_spread_max") if isinstance(zcfg, dict) else None) or 0.15)
  899|         # prefer strict keys if present under engine_runner
  900|         for key, dest in (
  901|             ("feature_cluster_similarity_cluster_threshold", "thr"),
  902|         ):
  903|             if key in er:
  904|                 try:
  905|                     thr = float(er[key])
  906|                 except Exception:
  907|                     pass
  908| 
  909|         exceptions = 0
  910|         blocked = 0
  911|         try:
  912|             # Resolve knobs the way EngineRunner does when possible
  913|             from config_layer.production_config import get_prod_section as _gps
  914|             _er = _gps("engine_runner")
  915|             _zg = _er.get("feature_cluster_similarity") or {}
  916|             top_k = int(_zg.get("top_k", 3))
  917|             cluster_min_n = int(_zg.get("cluster_min_n", cluster_min_n))
  918|             cluster_spread_max = float(_zg.get("cluster_spread_max", cluster_spread_max))
  919|             # threshold: used by run_feature_cluster_similarity; hard mode historically 0.25-ish
  920|             if "feature_cluster_similarity_min_samples" in _er:
  921|                 r.load_detail["feature_cluster_similarity_min_samples"] = _er["feature_cluster_similarity_min_samples"]
  922|             r.load_detail["score_knobs"] = {
  923|                 "feature_cluster_similarity_cluster_threshold": thr,
  924|                 "cluster_min_n": cluster_min_n,
  925|                 "cluster_spread_max": cluster_spread_max,
  926|                 "top_k": top_k,
  927|             }
  928|         except Exception as e:
  929|             r.notes.append(f"knob resolve soft: {e}")
  930| 
  931|         for i, feat in enumerate(records):
  932|             try:
  933|                 out = score_zone_cluster(
  934|                     feat,
  935|                     zg,
  936|                     feature_cluster_similarity_cluster_threshold=thr,
  937|                     cluster_min_n=cluster_min_n,
  938|                     cluster_spread_max=cluster_spread_max,
  939|                 )
  940|                 scores[i] = float(out.get("score", float("nan")))
  941|                 if not out.get("passed", False):
  942|                     blocked += 1
  943|             except Exception as e:
  944|                 exceptions += 1
  945|                 scores[i] = float("nan")
  946|                 if exceptions <= 3:
  947|                     r.notes.append(f"zone[{i}]: {type(e).__name__}: {e}")
  948| 
  949|         r.executed = True
  950|         r.runtime = {
  951|             "mode": "production_score_zone_cluster",
  952|             "production_path_executable": True,
  953|             "exceptions": exceptions,
  954|             "blocked": blocked,
  955|             "block_rate": blocked / max(len(records), 1),
  956|             "n": len(records),
  957|             "artifact": path,
  958|         }
  959|         r.output_stats = _stats(scores)
  960|         r.outputs_healthy = (
  961|             exceptions == 0
  962|             and not r.output_stats.get("is_constant")
  963|             and r.features_ok
  964|         )
  965|         if r.features_ok and r.outputs_healthy:
  966|             r.status = "OK"
  967|         elif r.features_ok and exceptions == 0:
  968|             # constant / saturated still DEGRADED not FAIL
  969|             r.status = "EXECUTED_DEGRADED"
  970|             if r.output_stats.get("is_constant"):
  971|                 r.add_bug(
  972|                     "Medium",
  973|                     "ZONEGATE_CONSTANT_OUTPUT",
  974|                     "ZoneGate scores constant on this corpus (may be threshold/geometry inert — F-036 class)",
  975|                     r.output_stats,
  976|                 )
  977|         elif not r.features_ok:
  978|             r.status = "FEATURE_MISALIGN"
  979|         else:
  980|             r.status = "DEGRADED"
  981| 
  982|     if r.status == "NOT_RUN":
  983|         r.status = "LOAD_FAIL" if not r.loaded else "UNKNOWN"
  984|     reports.append(r)
  985|     return scores

### scripts.analysis.implementation_model_validation_xauusd:validate_rr_polarity  (scripts/analysis/implementation_model_validation_xauusd.py:988-1035)
  988| def validate_rr_polarity(records: List[dict], reports: List[ModelReport]) -> np.ndarray:
  989|     from engines.candle_commitment import CandleCommitment
  990| 
  991|     r = ModelReport(model="RR_polarity_engine", kind="rule_based")
  992|     r.consumer = "fusion slot 'rr' ALWAYS (base CandleCommitment); DecisionEngine low_rr gate (F-048)"
  993|     r.wiring = {
  994|         "documented_intent": "true reward-risk (historical name)",
  995|         "runtime_truth": "Candle Polarity Index; NOT forward RR (semantic:candle_structure_quality)",
  996|         "runtime_enabled": True,
  997|         "rr_fusion_enabled": False,
  998|         "file": "src/engines/candle_commitment.py",
  999|     }
 1000|     scores = np.full(len(records), np.nan)
 1001|     try:
 1002|         eng = CandleCommitment({"min_rr": 1.5})
 1003|         r.loaded = True
 1004|         r.load_detail = {"engine": "CandleCommitment", "checkpoint": None, "trained": False}
 1005|         needed = ["open", "high", "low", "close"]
 1006|         r.feature_alignment = align_report(needed, list(records[0].keys()) if records else needed)
 1007|         r.features_ok = True
 1008|         exceptions = 0
 1009|         reasons: Counter = Counter()
 1010|         for i, feat in enumerate(records):
 1011|             try:
 1012|                 out = eng.compute(feat)
 1013|                 scores[i] = float(out.get("score", float("nan")))
 1014|                 reasons[str(out.get("reason", ""))[:40]] += 1
 1015|             except Exception as e:
 1016|                 exceptions += 1
 1017|                 if exceptions <= 3:
 1018|                     r.notes.append(str(e))
 1019|         r.executed = True
 1020|         r.runtime = {"exceptions": exceptions, "reason_sample": dict(reasons.most_common(5)), "n": len(records)}
 1021|         r.output_stats = _stats(scores)
 1022|         # polarity is in [0.5, 1.0] by design for non-doji
 1023|         r.outputs_healthy = exceptions == 0 and not r.output_stats.get("is_constant")
 1024|         r.status = "OK" if r.outputs_healthy else "DEGRADED"
 1025|         r.add_bug(
 1026|             "High",
 1027|             "RR_NAME_SEMANTIC_MISMATCH",
 1028|             "CandleCommitment emits candle polarity ∈[0.5,1], not forward RR; DecisionEngine threshold 1.5 → structural low_rr (F-048)",
 1029|             {"score_range": [r.output_stats.get("min"), r.output_stats.get("max")], "decision_threshold": 1.5},
 1030|         )
 1031|     except Exception as e:
 1032|         r.status = "LOAD_FAIL"
 1033|         r.add_bug("Critical", "RR_POLARITY_FAIL", str(e), traceback.format_exc(limit=3))
 1034|     reports.append(r)
 1035|     return scores

### scripts.analysis.implementation_model_validation_xauusd:validate_rr_fusion  (scripts/analysis/implementation_model_validation_xauusd.py:1038-1222)
 1038| def validate_rr_fusion(records: List[dict], reports: List[ModelReport]) -> np.ndarray:
 1039|     from config_layer.rr.rr_fusion import RRFusionLayer
 1040|     from config_layer.rr.rr_trained import NanoInferenceEngine
 1041|     from features.feature_schema import (
 1042|         CANONICAL_FEATURE_ORDER,
 1043|         SCHEMA_V3_ALIASES,
 1044|         FEATURE_ORDER_HASH,
 1045|     )
 1046|     from features.dataset_builder import extract_feature_vector
 1047|     from pathlib import Path as P
 1048| 
 1049|     r = ModelReport(model="RR_Fusion", kind="trained")
 1050|     r.consumer = "DISABLED on active config (engine_runner.rr_fusion.enabled=false); would mutate fusion rr slot when enabled"
 1051|     r.wiring = {
 1052|         "documented_intent": "trained NanoInference RR fusion over canonical features",
 1053|         "runtime_enabled": False,
 1054|         "active_models_status": "selected_not_enabled",
 1055|         "model_path": "models/rr_model.json",
 1056|         "registry": "models/rr_registry.json",
 1057|         "selection_version": "202605_bnb_v2_bnbusdt",
 1058|     }
 1059|     scores = np.full(len(records), np.nan)
 1060|     confidences = np.full(len(records), np.nan)
 1061|     statuses: Counter = Counter()
 1062| 
 1063|     path = "models/rr_model.json"
 1064|     p = P(path)
 1065|     r.load_detail = {
 1066|         "path": path,
 1067|         "exists": p.exists(),
 1068|         "sha256": _sha256_file(p) if p.exists() else None,
 1069|     }
 1070|     if p.exists():
 1071|         bundle = json.loads(p.read_text(encoding="utf-8"))
 1072|         r.load_detail.update({
 1073|             "n_features": bundle.get("n_features"),
 1074|             "feature_schema": bundle.get("feature_schema"),
 1075|             "n_train": bundle.get("n_train"),
 1076|             "zero_indices": bundle.get("zero_indices"),
 1077|             "ridge_alpha": bundle.get("ridge_alpha"),
 1078|             "has_conf_mu": "conf_mu" in bundle,
 1079|             "has_scale": "scale_mu" in bundle and "scale_sigma" in bundle,
 1080|         })
 1081| 
 1082|     # Registry selection vs file
 1083|     reg_path = P("models/rr_registry.json")
 1084|     if reg_path.exists():
 1085|         reg = json.loads(reg_path.read_text(encoding="utf-8"))
 1086|         active = {k: v for k, v in reg.items() if isinstance(v, dict) and v.get("active")}
 1087|         r.load_detail["registry_active"] = {
 1088|             k: {"model_file": v.get("model_file"), "n_features": v.get("n_features")}
 1089|             for k, v in active.items()
 1090|         }
 1091|         # active points to rr_model_202605_bnb_v2.json but engine_runner uses models/rr_model.json
 1092|         for k, v in active.items():
 1093|             mf = str(v.get("model_file") or "").replace("\\", "/")
 1094|             if mf and mf != path and not path.endswith(Path(mf).name):
 1095|                 r.add_bug(
 1096|                     "Medium",
 1097|                     "RR_REGISTRY_PATH_DRIFT",
 1098|                     f"Registry active '{k}' model_file={mf} but engine_runner.rr_fusion.model_path={path}",
 1099|                     {"registry_file": mf, "config_file": path},
 1100|                 )
 1101| 
 1102|     # Feature alignment: model is 38-dim canonical_38 token, not name list
 1103|     expected_names_v3 = [
 1104|         # reconstruct v3 order from v4 + aliases inverse
 1105|     ]
 1106|     # Build synthetic v3 order from docs: v4 with macd_hist_raw+z collapsed to macd_hist, candle_range→wick_size
 1107|     v4 = list(CANONICAL_FEATURE_ORDER)
 1108|     # approximate reverse of v4 migration for alignment narrative
 1109|     v3_approx = []
 1110|     for n in v4:
 1111|         if n == "macd_hist_raw":
 1112|             continue  # drop raw; v3 had single hist
 1113|         if n == "macd_hist_z":
 1114|             v3_approx.append("macd_hist")
 1115|         elif n == "candle_range":
 1116|             v3_approx.append("wick_size")
 1117|         else:
 1118|             v3_approx.append(n)
 1119|     r.feature_alignment = {
 1120|         "model_declared_schema": r.load_detail.get("feature_schema"),
 1121|         "model_n_features": r.load_detail.get("n_features"),
 1122|         "runtime_dim": len(CANONICAL_FEATURE_ORDER),
 1123|         "runtime_feature_order_hash": FEATURE_ORDER_HASH,
 1124|         "v3_approx_order": v3_approx,
 1125|         "v3_approx_dim": len(v3_approx),
 1126|         "dim_match_v3": r.load_detail.get("n_features") == 38 and len(v3_approx) == 38,
 1127|         "note": (
 1128|             "P0 fail-closed: RRFusionLayer refuses load when model n_features != "
 1129|             "CANONICAL_FEATURE_DIM; NanoInferenceEngine.predict raises FeatureDimensionError "
 1130|             "on width mismatch (no silent truncate)."
 1131|         ),
 1132|     }
 1133|     r.features_ok = False  # cannot score ambient 39 against 38-dim checkpoint
 1134| 
 1135|     try:
 1136|         layer = RRFusionLayer(model_path=path, threshold=0.5, enabled=True)
 1137|         r.loaded = bool(layer.is_loaded)
 1138|         r.load_detail["rr_fusion_layer_loaded"] = layer.is_loaded
 1139|         r.load_detail["load_error"] = layer.load_error
 1140|         if not layer.is_loaded:
 1141|             err = layer.load_error or "not loaded"
 1142|             is_dim = "FeatureDimensionError" in err or "n_features" in err
 1143|             r.add_bug(
 1144|                 "Critical" if is_dim else "High",
 1145|                 "RR_FUSION_DIM_LOAD_REFUSED" if is_dim else "RR_FUSION_NOT_LOADED",
 1146|                 err,
 1147|                 {"fail_closed": True, "enabled_on_spine": False},
 1148|             )
 1149|             r.status = "LOAD_FAIL"
 1150|             r.notes.append("FAIL_CLOSED: load refused under schema v4 width mismatch (protective)")
 1151|             # Prove predict also refuses ambient 39 (no silent truncate)
 1152|             try:
 1153|                 from config_layer.rr.rr_trained import (
 1154|                     NanoInferenceEngine,
 1155|                     FeatureDimensionError,
 1156|                 )
 1157|                 eng = NanoInferenceEngine.load(path)
 1158|                 try:
 1159|                     eng.predict(
 1160|                         list(map(float, extract_feature_vector(records[0]))),
 1161|                         ema_momentum_kernel_score=0.5,
 1162|                         gaussian_p_win=0.5,
 1163|                     )
 1164|                     r.add_bug(
 1165|                         "Critical",
 1166|                         "RR_FUSION_INDEX_TRUNCATE_UNDER_V4",
 1167|                         "predict accepted overlong vector — FAIL_OPEN regression",
 1168|                         None,
 1169|                     )
 1170|                 except FeatureDimensionError:
 1171|                     r.notes.append("predict correctly raises FeatureDimensionError on 39-dim input")
 1172|             except Exception as pe:
 1173|                 r.notes.append(f"predict probe skipped: {pe}")
 1174|             reports.append(r)
 1175|             return scores
 1176| 
 1177|         engine = layer._engine  # NanoInferenceEngine
 1178|         exceptions = 0
 1179|         bypass = 0
 1180|         for i, feat in enumerate(records):
 1181|             try:
 1182|                 vec = extract_feature_vector(feat)  # 39 floats in v4 order
 1183|                 out = engine.predict(list(map(float, vec)), ema_momentum_kernel_score=0.5, gaussian_p_win=0.5)
 1184|                 scores[i] = float(out.get("final_score", out.get("ml_score", float("nan"))))
 1185|                 confidences[i] = float(out.get("confidence", float("nan")))
 1186|                 st = str(out.get("status", ""))
 1187|                 statuses[st] += 1
 1188|                 if "bypass" in st.lower():
 1189|                     bypass += 1
 1190|             except Exception as e:
 1191|                 exceptions += 1
 1192|                 if exceptions <= 3:
 1193|                     r.notes.append(f"rrf[{i}]: {type(e).__name__}: {e}")
 1194|         r.executed = True
 1195|         r.runtime = {
 1196|             "exceptions": exceptions,
 1197|             "status_counts": dict(statuses),
 1198|             "n_bypass": bypass,
 1199|             "bypass_rate": bypass / max(len(records), 1),
 1200|             "n": len(records),
 1201|         }
 1202|         r.output_stats = {
 1203|             "final_score": _stats(scores),
 1204|             "confidence": _stats(confidences),
 1205|         }
 1206|         # F-044: confidence gate mis-scaled → near-100% bypass
 1207|         if bypass / max(len(records), 1) > 0.95:
 1208|             r.add_bug(
 1209|                 "High",
 1210|                 "RR_FUSION_CONFIDENCE_BYPASS_SATURATION",
 1211|                 "≥95% predictions status=bypassed_low_confidence (F-044 dof mis-scale of exp(-0.5·d_sq))",
 1212|                 r.runtime,
 1213|             )
 1214|         r.outputs_healthy = exceptions == 0 and bypass / max(len(records), 1) < 0.95
 1215|         r.status = "EXECUTED_DISABLED_ON_SPINE"
 1216|         r.notes.append("rr_fusion.enabled=false on active config — outputs not consumed by spine")
 1217|     except Exception as e:
 1218|         r.status = "LOAD_FAIL"
 1219|         r.add_bug("Critical", "RR_FUSION_FAIL", str(e), traceback.format_exc(limit=4))
 1220| 
 1221|     reports.append(r)
 1222|     return scores

### scripts.analysis.implementation_model_validation_xauusd:validate_tradenet  (scripts/analysis/implementation_model_validation_xauusd.py:1225-1398)
 1225| def validate_tradenet(records: List[dict], reports: List[ModelReport]) -> np.ndarray:
 1226|     from pathlib import Path as P
 1227|     from features.feature_schema import CANONICAL_FEATURE_ORDER, SCHEMA_V3_ALIASES, FEATURE_ORDER_HASH
 1228|     from features.dataset_builder import extract_feature_vector
 1229| 
 1230|     r = ModelReport(model="TradeNet", kind="trained")
 1231|     r.consumer = "ORPHAN — fusion neural slot unwired (F-005); TradeNetMetaEngine not on live spine"
 1232|     r.wiring = {
 1233|         "documented_intent": "capital quality / p_win meta score",
 1234|         "runtime_enabled": False,
 1235|         "active_models_status": "selected_not_enabled / orphaned",
 1236|         "registry": "models/tradenet_registry.json",
 1237|         "selection_version": "v5_auto_2026_06_eth",
 1238|     }
 1239|     scores = np.full(len(records), np.nan)
 1240| 
 1241|     reg = json.loads(P("models/tradenet_registry.json").read_text(encoding="utf-8"))
 1242|     active = {k: v for k, v in reg.items() if isinstance(v, dict) and v.get("active")}
 1243|     r.load_detail = {"registry_active": active}
 1244| 
 1245|     # Prefer active ETH checkpoint
 1246|     target = None
 1247|     for k, v in active.items():
 1248|         target = (k, str(v.get("model_file", "")).replace("\\", "/"))
 1249|         break
 1250|     if target is None:
 1251|         r.status = "NO_ACTIVE"
 1252|         r.add_bug("High", "TRADENET_NO_ACTIVE", "No active TradeNet registry entry", None)
 1253|         reports.append(r)
 1254|         return scores
 1255| 
 1256|     version, mf = target
 1257|     p = P(mf)
 1258|     r.load_detail.update({
 1259|         "version": version,
 1260|         "model_file": mf,
 1261|         "exists": p.exists(),
 1262|         "sha256": _sha256_file(p) if p.exists() else None,
 1263|     })
 1264|     scaler_path = P(str(p).replace(".pth", "_scaler.json"))
 1265|     r.load_detail["scaler_path"] = str(scaler_path).replace("\\", "/")
 1266|     r.load_detail["scaler_exists"] = scaler_path.exists()
 1267| 
 1268|     # feature schema: ETH tradenet is 35-dim historically
 1269|     r.feature_alignment = {
 1270|         "selection_feature_schema_dim": 35,
 1271|         "runtime_dim": len(CANONICAL_FEATURE_ORDER),
 1272|         "runtime_hash": FEATURE_ORDER_HASH,
 1273|         "note": "TradeNetV2 slices/truncates by index; v4 39-dim → silent index misalignment risk",
 1274|     }
 1275|     r.features_ok = False
 1276|     r.add_bug(
 1277|         "High",
 1278|         "TRADENET_SCHEMA_DIM_MISMATCH",
 1279|         "Selected TradeNet trained at dim=35; runtime schema is v4 dim=39 with renames — index slice is unsafe",
 1280|         r.feature_alignment,
 1281|     )
 1282| 
 1283|     if not p.exists():
 1284|         r.status = "LOAD_FAIL"
 1285|         r.add_bug("Critical", "TRADENET_CKPT_MISSING", f"missing {mf}", None)
 1286|         reports.append(r)
 1287|         return scores
 1288| 
 1289|     try:
 1290|         # Try TradeNetV2 first, then trainer.load_model
 1291|         model = None
 1292|         n_features = None
 1293|         try:
 1294|             from training.trade_net_v2 import TradeNetV2
 1295|             tn = TradeNetV2(model_path=str(p))
 1296|             model = tn
 1297|             n_features = getattr(tn, "_v1_n_features", None) or 35
 1298|             r.load_detail["loader"] = "TradeNetV2"
 1299|             r.load_detail["n_features"] = n_features
 1300|             r.loaded = True
 1301|         except Exception as e1:
 1302|             r.load_detail["TradeNetV2_error"] = f"{type(e1).__name__}: {e1}"
 1303|             try:
 1304|                 from training.trainer import load_model, load_tradenet_scaler
 1305|                 # load_model expects name under models/
 1306|                 name = mf
 1307|                 if name.replace("\\", "/").startswith("models/"):
 1308|                     name = name.replace("\\", "/")[len("models/"):]
 1309|                 # strip .pth
 1310|                 if name.endswith(".pth"):
 1311|                     name = name[:-4]
 1312|                 model = load_model(name)
 1313|                 scaler = load_tradenet_scaler(name)
 1314|                 r.load_detail["loader"] = "trainer.load_model"
 1315|                 r.load_detail["scaler_loaded"] = scaler is not None
 1316|                 r.loaded = model is not None
 1317|             except Exception as e2:
 1318|                 r.load_detail["trainer_load_error"] = f"{type(e2).__name__}: {e2}"
 1319|                 r.status = "LOAD_FAIL"
 1320|                 r.add_bug("Critical", "TRADENET_LOAD_FAIL", f"{e1} | {e2}", None)
 1321|                 reports.append(r)
 1322|                 return scores
 1323| 
 1324|         exceptions = 0
 1325|         # Prefer TradeNetMetaEngine path for end-to-end
 1326|         try:
 1327|             from engines.tradenet_meta_engine import TradeNetMetaEngine
 1328|             meta_eng = TradeNetMetaEngine({}, preload=True)
 1329|             r.load_detail["meta_engine_loaded"] = not meta_eng._load_failed
 1330|             r.load_detail["meta_version"] = meta_eng._version
 1331|             r.load_detail["meta_n_features"] = meta_eng._n_features
 1332|             if meta_eng._load_failed:
 1333|                 r.add_bug(
 1334|                     "High",
 1335|                     "TRADENET_META_LOAD_FAILED",
 1336|                     "TradeNetMetaEngine preload failed — compute will return neutral fallback",
 1337|                     r.load_detail,
 1338|                 )
 1339|             for i, feat in enumerate(records):
 1340|                 try:
 1341|                     out = meta_eng.compute(
 1342|                         feat,
 1343|                         gaussian_result={"score": 0.5},
 1344|                         rr_result={"score": 0.5},
 1345|                         zone_result={"score": 0.5},
 1346|                     )
 1347|                     scores[i] = float(out.get("capital_quality_score", out.get("score", float("nan"))))
 1348|                 except Exception as e:
 1349|                     exceptions += 1
 1350|                     if exceptions <= 3:
 1351|                         r.notes.append(f"tn[{i}]: {type(e).__name__}: {e}")
 1352|             r.executed = True
 1353|             r.runtime = {
 1354|                 "path": "TradeNetMetaEngine.compute",
 1355|                 "exceptions": exceptions,
 1356|                 "n": len(records),
 1357|                 "load_failed_flag": meta_eng._load_failed,
 1358|             }
 1359|             r.output_stats = _stats(scores)
 1360|             # detect neutral fallback constant
 1361|             if r.output_stats.get("is_constant"):
 1362|                 r.add_bug(
 1363|                     "High",
 1364|                     "TRADENET_CONSTANT_FALLBACK",
 1365|                     "TradeNet outputs constant — likely fallback path, not model inference",
 1366|                     r.output_stats,
 1367|                 )
 1368|             r.outputs_healthy = exceptions == 0 and not r.output_stats.get("is_constant")
 1369|             r.status = "EXECUTED_ORPHAN"
 1370|         except Exception as e:
 1371|             # raw predict
 1372|             r.notes.append(f"meta path failed: {e}; trying raw")
 1373|             if hasattr(model, "predict"):
 1374|                 for i, feat in enumerate(records):
 1375|                     try:
 1376|                         out = model.predict(feat)
 1377|                         if isinstance(out, dict):
 1378|                             scores[i] = float(out.get("p_win", out.get("score", float("nan"))))
 1379|                         elif out is not None:
 1380|                             scores[i] = float(out)
 1381|                     except Exception as e3:
 1382|                         exceptions += 1
 1383|                         if exceptions <= 3:
 1384|                             r.notes.append(str(e3))
 1385|                 r.executed = True
 1386|                 r.runtime = {"path": "raw_predict", "exceptions": exceptions, "n": len(records)}
 1387|                 r.output_stats = _stats(scores)
 1388|                 r.outputs_healthy = exceptions == 0 and not r.output_stats.get("is_constant")
 1389|                 r.status = "EXECUTED_ORPHAN"
 1390|             else:
 1391|                 r.status = "EXEC_FAIL"
 1392|                 r.add_bug("Critical", "TRADENET_NO_PREDICT", str(e), None)
 1393|     except Exception as e:
 1394|         r.status = "LOAD_FAIL"
 1395|         r.add_bug("Critical", "TRADENET_FAIL", str(e), traceback.format_exc(limit=4))
 1396| 
 1397|     reports.append(r)
 1398|     return scores

### scripts.analysis.implementation_model_validation_xauusd:validate_bitnet  (scripts/analysis/implementation_model_validation_xauusd.py:1401-1540)
 1401| def validate_bitnet(records: List[dict], reports: List[ModelReport]) -> np.ndarray:
 1402|     from pathlib import Path as P
 1403|     from features.feature_schema import CANONICAL_FEATURE_ORDER
 1404| 
 1405|     r = ModelReport(model="BitNet", kind="trained")
 1406|     r.consumer = "CRT hard-reject gate WHEN use_bitnet=true (score<0.55); INERT on active (use_bitnet=false, F-004)"
 1407|     r.wiring = {
 1408|         "documented_intent": "acceptability gate on market state",
 1409|         "runtime_enabled": False,
 1410|         "active_models_status": "catalogued_not_selected",
 1411|         "registry": "models/bitnet/bitnet_registry.json",
 1412|         "config_use_bitnet": False,
 1413|         "engine_runner.model_path": "results/model_export_format.json",
 1414|         "governance": "Exists≠Selected≠Enabled; require_selection_when_enabled",
 1415|     }
 1416|     scores = np.full(len(records), np.nan)
 1417| 
 1418|     reg_path = P("models/bitnet/bitnet_registry.json")
 1419|     reg_raw = reg_path.read_text(encoding="utf-8") if reg_path.exists() else ""
 1420|     reg = json.loads(reg_raw) if reg_raw.strip() else {}
 1421|     gov = reg.get("_governance") if isinstance(reg, dict) else {}
 1422|     entries = {
 1423|         k: v for k, v in (reg or {}).items()
 1424|         if isinstance(v, dict) and not str(k).startswith("_") and "model_file" in v
 1425|     }
 1426|     r.load_detail = {
 1427|         "registry_path": str(reg_path).replace("\\", "/"),
 1428|         "registry_exists": reg_path.exists(),
 1429|         "registry_empty": not entries,
 1430|         "registry_bytes": len(reg_raw),
 1431|         "catalog_versions": list(entries.keys()),
 1432|         "active_versions": [k for k, v in entries.items() if v.get("active")],
 1433|         "composition_default": (gov or {}).get("composition_default_version"),
 1434|         "model_json_exists": P("model.json").exists(),
 1435|         "export_exists": P("results/model_export_format.json").exists(),
 1436|     }
 1437|     if r.load_detail["registry_empty"]:
 1438|         r.add_bug(
 1439|             "Critical",
 1440|             "BITNET_REGISTRY_EMPTY",
 1441|             "models/bitnet/bitnet_registry.json has no catalog entries",
 1442|             r.load_detail,
 1443|         )
 1444|     else:
 1445|         r.notes.append(
 1446|             f"BitNet registry catalogued: {r.load_detail['catalog_versions']}; "
 1447|             f"selection={r.load_detail['active_versions'] or None}; "
 1448|             f"composition_default={r.load_detail['composition_default']}"
 1449|         )
 1450| 
 1451|     # Try bitnet_score composition path (production CRT path)
 1452|     try:
 1453|         from bitnet.bitnet_inference import bitnet_score, BitNetModel
 1454| 
 1455|         # Probe composition
 1456|         try:
 1457|             s0 = bitnet_score(records[0]) if records else None
 1458|             r.load_detail["bitnet_score_probe"] = s0
 1459|             r.loaded = True
 1460|             exceptions = 0
 1461|             for i, feat in enumerate(records):
 1462|                 try:
 1463|                     scores[i] = float(bitnet_score(feat))
 1464|                 except Exception as e:
 1465|                     exceptions += 1
 1466|                     scores[i] = float("nan")
 1467|                     if exceptions <= 3:
 1468|                         r.notes.append(f"bitnet_score[{i}]: {type(e).__name__}: {e}")
 1469|             r.executed = True
 1470|             r.runtime = {
 1471|                 "path": "bitnet_score (composition)",
 1472|                 "exceptions": exceptions,
 1473|                 "n": len(records),
 1474|             }
 1475|             r.output_stats = _stats(scores)
 1476|             r.features_ok = exceptions == 0
 1477|             r.outputs_healthy = exceptions == 0 and not r.output_stats.get("is_constant")
 1478|             r.status = "EXECUTED_DISABLED_ON_SPINE"
 1479|             # feature contract for legacy 6-input
 1480|             r.feature_alignment = {
 1481|                 "legacy_6_input": ["body_ratio", "retest_depth", "disp_strength", "atr", "candles_since_sweep", "double_sweep"],
 1482|                 "model_json_feature_order": json.loads(P("model.json").read_text(encoding="utf-8")).get("feature_order")
 1483|                 if P("model.json").exists() else None,
 1484|                 "export_input_dim": json.loads(P("results/model_export_format.json").read_text(encoding="utf-8")).get("input_dim")
 1485|                 if P("results/model_export_format.json").exists() else None,
 1486|                 "note": "CRT serve path uses 6-key legacy; export format is 35-dim — two incompatible schemas",
 1487|             }
 1488|             if P("model.json").exists() and P("results/model_export_format.json").exists():
 1489|                 m6 = json.loads(P("model.json").read_text(encoding="utf-8")).get("feature_order")
 1490|                 m35 = json.loads(P("results/model_export_format.json").read_text(encoding="utf-8")).get("feature_order")
 1491|                 if m6 and m35 and m6 != m35:
 1492|                     r.add_bug(
 1493|                         "Low",
 1494|                         "BITNET_DUAL_SCHEMA",
 1495|                         "INTENTIONAL dual-schema fork: composition_default=legacy_6input; "
 1496|                         "HOW pin=export 35-dim. Documented in bitnet_registry governance — "
 1497|                         "not unified until a single serve contract is chosen.",
 1498|                         {"legacy_dim": len(m6), "export_dim": len(m35 or [])},
 1499|                     )
 1500|         except Exception as e:
 1501|             r.load_detail["bitnet_score_error"] = f"{type(e).__name__}: {e}"
 1502|             # Try raw BitNetModel on model.json
 1503|             try:
 1504|                 bm = BitNetModel("model.json")
 1505|                 r.loaded = True
 1506|                 r.load_detail["BitNetModel_model_json"] = "OK"
 1507|                 r.load_detail["input_dim"] = getattr(bm, "input_dim", None) or getattr(bm, "n_features", None)
 1508|                 # legacy 6
 1509|                 keys = ["body_ratio", "retest_depth", "disp_strength", "atr", "candles_since_sweep", "double_sweep"]
 1510|                 exceptions = 0
 1511|                 for i, feat in enumerate(records):
 1512|                     try:
 1513|                         vec = np.array([float(feat.get(k, 0.0)) for k in keys], dtype=np.float32)
 1514|                         # may need different dim
 1515|                         scores[i] = float(bm.predict(vec))
 1516|                     except Exception as e2:
 1517|                         exceptions += 1
 1518|                         if exceptions <= 3:
 1519|                             r.notes.append(f"BitNetModel[{i}]: {type(e2).__name__}: {e2}")
 1520|                 r.executed = exceptions < len(records)
 1521|                 r.runtime = {"path": "BitNetModel(model.json)", "exceptions": exceptions, "n": len(records)}
 1522|                 r.output_stats = _stats(scores)
 1523|                 r.status = "EXECUTED_PARTIAL" if r.executed else "EXEC_FAIL"
 1524|                 r.features_ok = False
 1525|             except Exception as e3:
 1526|                 r.status = "CANNOT_EXECUTE"
 1527|                 r.add_bug(
 1528|                     "Critical",
 1529|                     "BITNET_CANNOT_EXECUTE",
 1530|                     f"No executable BitNet path: registry empty; bitnet_score failed; BitNetModel failed: {e3}",
 1531|                     {"bitnet_score": str(e), "BitNetModel": str(e3)},
 1532|                 )
 1533|     except Exception as e:
 1534|         r.status = "LOAD_FAIL"
 1535|         r.add_bug("Critical", "BITNET_IMPORT_FAIL", str(e), traceback.format_exc(limit=3))
 1536| 
 1537|     # Always record that spine does not enable it
 1538|     r.notes.append("crt_engine.use_bitnet=false on ACTIVE_VERSION v2_multi_2026_04 — dead path even if inference works")
 1539|     reports.append(r)
 1540|     return scores

### scripts.analysis.implementation_model_validation_xauusd:build_execution_matrix  (scripts/analysis/implementation_model_validation_xauusd.py:1593-1608)
 1593| def build_execution_matrix(reports: List[ModelReport]) -> List[dict]:
 1594|     rows = []
 1595|     for r in reports:
 1596|         r.finalize_failure_mode()
 1597|         rows.append({
 1598|             "Model": r.model,
 1599|             "Loaded": r.loaded,
 1600|             "Executed": r.executed,
 1601|             "Features OK": r.features_ok,
 1602|             "Outputs Healthy": r.outputs_healthy,
 1603|             "Consumer": r.consumer,
 1604|             "Status": r.status,
 1605|             "Failure Mode": r.failure_mode,
 1606|             "Failure Mode Meaning": FAILURE_MODE_MEANING.get(r.failure_mode, ""),
 1607|         })
 1608|     return rows
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
- features.gaussian_schema_contract:extract_model_feature_vector  src/features/gaussian_schema_contract.py:122  `def extract_model_feature_vector(`  - Build the model input vector in **trained name order** from a feature dict.
- scripts.analysis.implementation_model_validation_xauusd:_stats  scripts/analysis/implementation_model_validation_xauusd.py:54  `def _stats(arr: np.ndarray) -> dict:`
- scripts.analysis.implementation_model_validation_xauusd:ModelReport.add_bug  scripts/analysis/implementation_model_validation_xauusd.py:205  `def add_bug(self, severity: str, code: str, msg: str, evidence: Any = None) -> None:`
- training.trainer:StandardScaler.transform_one  src/training/trainer.py:92  `def transform_one(self, x: list[float]) -> list[float]:`
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.model_resolver:resolve_zone_gate_runtime  src/config_layer/model_resolver.py:370  `def resolve_zone_gate_runtime(`  - Spine helper: resolve ZoneGate with fail-closed artifact + HOW parity.
- engines.live_engine:BitNetZoneGate.__init__  src/engines/live_engine.py:100  `def __init__(`  - Parameters
- engines.live_engine:get_zone_gate  src/engines/live_engine.py:415  `def get_zone_gate(`  - Get (or create) the singleton BitNetZoneGate.
- engines.zone_cluster_score:score_zone_cluster  src/engines/zone_cluster_score.py:26  `def score_zone_cluster(`  - Score one feature dict against a loaded BitNetZoneGate.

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


============================== PACKET D-0118 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0118 (tier D) - root scripts.analysis.layer_trace.h1_run_identity:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _snapshot
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.layer_trace.h1_run_identity:main  (scripts/analysis/layer_trace/h1_run_identity.py:71-154)
   71| def main() -> int:
   72|     ap = argparse.ArgumentParser(description=__doc__)
   73|     ap.add_argument("--csv", default=str(REPO_ROOT / "data" / "mt5" / "XAUUSD_M15.csv"))
   74|     ap.add_argument("--instrument", default="XAUUSD")
   75|     ap.add_argument("--output", default="results")
   76|     args = ap.parse_args()
   77| 
   78|     if not Path(args.csv).exists():
   79|         print(f"H1: ABORT — corpus not found at {args.csv}", file=sys.stderr)
   80|         return 2
   81| 
   82|     before = _snapshot()
   83| 
   84|     # Run a real backtest in-process, exactly the CLAUDE.md §1.5 documented invocation, so the
   85|     # three ids this script measures are minted by a real production code path, not a mock.
   86|     import runtime.backtest_v2 as bt2
   87| 
   88|     argv_backup = sys.argv[:]
   89|     sys.argv = ["backtest_v2.py", "--csv", args.csv, "--instrument", args.instrument, "--output", args.output]
   90|     try:
   91|         bt2.main()
   92|     finally:
   93|         sys.argv = argv_backup
   94| 
   95|     after = _snapshot()
   96| 
   97|     new_log_dirs = after["log_run_dirs"] - before["log_run_dirs"]
   98|     new_result_dirs = after["result_dirs"] - before["result_dirs"]
   99|     new_config_dumps = after["config_dumps"] - before["config_dumps"]
  100| 
  101|     id_a = None
  102|     if new_log_dirs:
  103|         m = _RUN_DIR_RE.match(sorted(new_log_dirs)[-1])
  104|         id_a = m.group(1) if m else None
  105| 
  106|     id_c = None
  107|     result_dir_name = None
  108|     for name in new_result_dirs:
  109|         m = _RESULT_DIR_RE.match(name)
  110|         if m and m.group(2) == args.instrument:
  111|             id_c = m.group(1)
  112|             result_dir_name = name
  113|             break
  114| 
  115|     id_b = None
  116|     config_dump_name = None
  117|     for name in new_config_dumps:
  118|         m = _CONFIG_DUMP_RE.match(name)
  119|         if m and m.group(1) == args.instrument:
  120|             id_b = m.group(2)
  121|             config_dump_name = name
  122|             break
  123| 
  124|     ids = {"A_logging_config_RUN_ID": id_a, "B_config_dump_run_id": id_b, "C_report_writer_run_id": id_c}
  125|     observed = {k: v for k, v in ids.items() if v is not None}
  126|     distinct = set(observed.values())
  127| 
  128|     verdict = {
  129|         "hypothesis": "H1",
  130|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
  131|         "instrument": args.instrument,
  132|         "csv": args.csv,
  133|         "ids": ids,
  134|         "distinct_id_count": len(distinct),
  135|         "ids_observed_count": len(observed),
  136|         "result": "CONFIRMED_SINGLE_RUN_ID" if len(distinct) <= 1 and len(observed) >= 2 else
  137|                    ("SPLIT_RUN_IDENTITY" if len(distinct) > 1 else "INCONCLUSIVE_INSUFFICIENT_ARTIFACTS"),
  138|         "new_log_dirs": sorted(new_log_dirs),
  139|         "new_result_dirs": sorted(new_result_dirs),
  140|         "new_config_dumps": sorted(new_config_dumps),
  141|         "log_run_dir_name": (f"run_{id_a}" if id_a else None),
  142|         "result_dir_name": result_dir_name,
  143|         "config_dump_name": config_dump_name,
  144|     }
  145| 
  146|     out_path = RESULTS_DIR / f"h1_run_identity_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
  147|     out_path.parent.mkdir(parents=True, exist_ok=True)
  148|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
  149| 
  150|     print(f"H1 result: {verdict['result']}")
  151|     print(f"  ids: {ids}")
  152|     print(f"  distinct non-null ids: {len(distinct)} (of {len(observed)} observed)")
  153|     print(f"  -> {out_path}")
  154|     return 0

### scripts.analysis.layer_trace.h1_run_identity:_snapshot  (scripts/analysis/layer_trace/h1_run_identity.py:63-68)
   63| def _snapshot() -> dict:
   64|     return {
   65|         "log_run_dirs": {p.name for p in LOGS_DIR.glob("run_*") if p.is_dir()} if LOGS_DIR.exists() else set(),
   66|         "result_dirs": {p.name for p in RESULTS_DIR.glob("run_*") if p.is_dir()} if RESULTS_DIR.exists() else set(),
   67|         "config_dumps": {p.name for p in CONFIG_DUMPS_DIR.glob("*_config.json")} if CONFIG_DUMPS_DIR.exists() else set(),
   68|     }
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:main  src/runtime/backtest_v2.py:4802  `def main():`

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


============================== PACKET D-0122 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0122 (tier D) - root scripts.analysis.layer_trace.h4_rail_reachability:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _check -> _imported_dotted_names
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.layer_trace.h4_rail_reachability:main  (scripts/analysis/layer_trace/h4_rail_reachability.py:77-117)
   77| def main() -> int:
   78|     checks = [
   79|         _check(
   80|             "runtime/backtest_v2.py",
   81|             must_contain=["config_layer.crt_engine_v2"],
   82|             must_not_contain=["config_layer.execution_planner", "core.ultron_risk_gate"],
   83|         ),
   84|         _check(
   85|             "runtime/live_engine_hook.py",
   86|             must_contain=["config_layer.execution_planner", "core.ultron_risk_gate", "core.engine_runner"],
   87|             must_not_contain=["config_layer.crt_engine_v2.CRTEngine"],  # the class, not the module (parent_crt imports the module)
   88|         ),
   89|         _check(
   90|             "runtime/live_rail_orchestrator.py",
   91|             must_contain=["core.ultron_risk_gate"],
   92|             must_not_contain=[],
   93|         ),
   94|     ]
   95| 
   96|     all_pass = all(c["pass"] for c in checks)
   97|     verdict = {
   98|         "hypothesis": "H4",
   99|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
  100|         "method": "import_graph_ast_assertion",
  101|         "checks": checks,
  102|         "result": "CONFIRMED_PLANE_SEPARATION" if all_pass else "SPLIT_INVALIDATED_REVIEW_NEEDED",
  103|         "note": (
  104|             "This is a STATIC assertion, not a live dual-rail measurement — see module docstring. "
  105|             "A live-rail run (paper TickDB, one bar through both rails) is a separate follow-up."
  106|         ),
  107|     }
  108| 
  109|     out_path = REPO_ROOT / "results" / f"h4_rail_reachability_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
  110|     out_path.parent.mkdir(parents=True, exist_ok=True)
  111|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
  112| 
  113|     print(f"H4 result: {verdict['result']}")
  114|     for c in checks:
  115|         print(f"  {c['file']}: pass={c['pass']} must_contain={c['must_contain']} must_not_contain={c['must_not_contain']}")
  116|     print(f"  -> {out_path}")
  117|     return 0 if all_pass else 1

### scripts.analysis.layer_trace.h4_rail_reachability:_check  (scripts/analysis/layer_trace/h4_rail_reachability.py:66-74)
   66| def _check(file_rel: str, must_contain: list, must_not_contain: list) -> dict:
   67|     path = SRC / file_rel
   68|     imports = _imported_dotted_names(path)
   69|     hits = {name: any(name == n or n.startswith(name + ".") for n in imports) for name in must_contain}
   70|     misses = {name: any(name == n or n.startswith(name + ".") for n in imports) for name in must_not_contain}
   71|     ok = all(hits.values()) and not any(misses.values())
   72|     return {
   73|         "file": file_rel, "must_contain": hits, "must_not_contain": misses, "pass": ok,
   74|     }

### scripts.analysis.layer_trace.h4_rail_reachability:_imported_dotted_names  (scripts/analysis/layer_trace/h4_rail_reachability.py:49-63)
   49| def _imported_dotted_names(py_file: Path) -> set:
   50|     """All `import x.y.z` and `from x.y import z` module paths referenced anywhere in the file,
   51|     INCLUDING inside function bodies (backtest_v2/live_engine_hook both do most imports lazily
   52|     inside methods, not at module top) — walks the whole AST, not just top-level Import nodes."""
   53|     tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
   54|     names: set = set()
   55|     for node in ast.walk(tree):
   56|         if isinstance(node, ast.Import):
   57|             for alias in node.names:
   58|                 names.add(alias.name)
   59|         elif isinstance(node, ast.ImportFrom) and node.module:
   60|             names.add(node.module)
   61|             for alias in node.names:
   62|                 names.add(f"{node.module}.{alias.name}")
   63|     return names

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


============================== PACKET D-0123 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0123 (tier D) - root scripts.analysis.layer_trace.h5_feature_alignment:main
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
### scripts.analysis.layer_trace.h5_feature_alignment:main  (scripts/analysis/layer_trace/h5_feature_alignment.py:52-119)
   52| def main() -> int:
   53|     import argparse
   54| 
   55|     ap = argparse.ArgumentParser(description=__doc__)
   56|     ap.add_argument("--csv", default=str(REPO_ROOT / "data" / "mt5" / "XAUUSD_M15.csv"))
   57|     args = ap.parse_args()
   58| 
   59|     if not Path(args.csv).exists():
   60|         print(f"H5: ABORT — corpus not found at {args.csv}", file=sys.stderr)
   61|         return 2
   62| 
   63|     import pandas as pd
   64|     from features.feature_pipeline import FeaturePipeline, required_warmup_rows
   65| 
   66|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   67|     raw_df = _corpus_load(args.csv, sequence_check=False).frame()
   68|     raw_df.columns = [c.strip().lower() for c in raw_df.columns]
   69|     if "timestamp" not in raw_df.columns and "date" in raw_df.columns and "time" in raw_df.columns:
   70|         raw_df["timestamp"] = raw_df["date"].astype(str) + " " + raw_df["time"].astype(str)
   71| 
   72|     pipeline = FeaturePipeline(raw_df)
   73|     enriched_df, feature_vectors = pipeline.run()
   74| 
   75|     expected_warmup = required_warmup_rows()
   76|     raw_ts = pd.to_datetime(raw_df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
   77|     enriched_ts = set(pd.to_datetime(enriched_df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S"))
   78| 
   79|     dropped_positions = [i for i, ts in enumerate(raw_ts) if ts not in enriched_ts]
   80|     leading_dropped = [i for i in dropped_positions if i < expected_warmup]
   81|     mid_file_dropped = [i for i in dropped_positions if i >= expected_warmup]
   82| 
   83|     verdict = {
   84|         "hypothesis": "H5",
   85|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
   86|         "csv": args.csv,
   87|         "raw_rows": len(raw_df),
   88|         "enriched_rows": len(enriched_df),
   89|         "feature_vectors_rows": len(feature_vectors) if feature_vectors is not None else None,
   90|         "declared_warmup_rows": expected_warmup,
   91|         "total_dropped_rows": len(dropped_positions),
   92|         "leading_dropped_count": len(leading_dropped),
   93|         "mid_file_dropped_count": len(mid_file_dropped),
   94|         "mid_file_dropped_positions_sample": mid_file_dropped[:20],
   95|         "dict_array_construction_note": (
   96|             "feature_ts_to_idx and feature_vectors are built from the SAME enriched_df in the "
   97|             "SAME loop (backtest_v2.py:2022,2042-2045) -- they cannot disagree with each other "
   98|             "by construction. This script tests enriched_df vs the raw candle stream instead."
   99|         ),
  100|         "fail_closed_coverage_note": (
  101|             "The FeatureAlignmentError lookup-miss guard (T-16) only fires where feature_vector "
  102|             "is actually looked up, which H2's source read established is ONLY inside the "
  103|             "TRADE_OPENED block. A mid-file drop on a non-trade-open bar would be UNCHECKED."
  104|         ),
  105|         "result": (
  106|             "FALSIFIED_ONLY_LEADING_WARMUP_DROPPED" if not mid_file_dropped else
  107|             "CONFIRMED_MID_FILE_DROP_EXISTS_AND_IS_UNCHECKED_ON_NON_TRADE_BARS"
  108|         ),
  109|     }
  110| 
  111|     out_path = REPO_ROOT / "results" / f"h5_feature_alignment_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
  112|     out_path.parent.mkdir(parents=True, exist_ok=True)
  113|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
  114| 
  115|     print(f"H5 result: {verdict['result']}")
  116|     print(f"  raw_rows={len(raw_df)} enriched_rows={len(enriched_df)} declared_warmup={expected_warmup}")
  117|     print(f"  total_dropped={len(dropped_positions)} leading={len(leading_dropped)} mid_file={len(mid_file_dropped)}")
  118|     print(f"  -> {out_path}")
  119|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:required_warmup_rows  src/features/feature_pipeline.py:284  `def required_warmup_rows(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the canonical feature warmup (rows `finalize()` drops).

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


============================== PACKET D-0124 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0124 (tier D) - root scripts.analysis.layer_trace.h6_silent_except_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _body_reraises -> _body_is_loud -> _is_loud_call -> _first_stmt_text
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-105: 9 of 13 broad except-blocks in the backtest per-bar loop are silent swallows — F-102's mechanism generalizes

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.layer_trace.h6_silent_except_census:main  (scripts/analysis/layer_trace/h6_silent_except_census.py:80-143)
   80| def main() -> int:
   81|     target = SRC / "runtime" / "backtest_v2.py"
   82|     src_text = target.read_text(encoding="utf-8")
   83|     src_lines = src_text.splitlines()
   84|     tree = ast.parse(src_text, filename=str(target))
   85| 
   86|     # Find BacktestRunner.run — the per-bar loop lives entirely inside this one method.
   87|     run_method = None
   88|     for node in ast.walk(tree):
   89|         if isinstance(node, ast.ClassDef) and node.name == "BacktestRunner":
   90|             for item in node.body:
   91|                 if isinstance(item, ast.FunctionDef) and item.name == "run":
   92|                     run_method = item
   93|                     break
   94|     if run_method is None:
   95|         print("H6: ABORT — could not locate BacktestRunner.run via AST", file=sys.stderr)
   96|         return 2
   97| 
   98|     findings = []
   99|     for node in ast.walk(run_method):
  100|         if not isinstance(node, ast.ExceptHandler):
  101|             continue
  102|         is_broad = (
  103|             node.type is None
  104|             or (isinstance(node.type, ast.Name) and node.type.id == "Exception")
  105|         )
  106|         if not is_broad:
  107|             continue
  108|         reraises = _body_reraises(node.body)
  109|         loud = _body_is_loud(node.body)
  110|         silent = not reraises and not loud
  111|         findings.append({
  112|             "line": node.lineno,
  113|             "exception_var": node.name,
  114|             "reraises": reraises,
  115|             "logs_or_records": loud,
  116|             "classification": "SILENT_SWALLOW" if silent else ("RERAISES" if reraises else "LOGGED"),
  117|             "first_statement": _first_stmt_text(node.body, src_lines),
  118|         })
  119| 
  120|     findings.sort(key=lambda f: f["line"])
  121|     silent_count = sum(1 for f in findings if f["classification"] == "SILENT_SWALLOW")
  122| 
  123|     verdict = {
  124|         "hypothesis": "H6",
  125|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
  126|         "file": "src/runtime/backtest_v2.py",
  127|         "scope": "BacktestRunner.run (per-bar loop method only)",
  128|         "total_broad_except_blocks": len(findings),
  129|         "silent_swallow_count": silent_count,
  130|         "findings": findings,
  131|         "result": "CONFIRMED_SILENT_EXCEPT_BLOCKS_EXIST" if silent_count else "FALSIFIED_ALL_EXCEPT_BLOCKS_ARE_LOUD_OR_RERAISE",
  132|     }
  133| 
  134|     out_path = REPO_ROOT / "results" / f"h6_silent_except_census_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
  135|     out_path.parent.mkdir(parents=True, exist_ok=True)
  136|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
  137| 
  138|     print(f"H6 result: {verdict['result']}")
  139|     print(f"  broad except blocks in BacktestRunner.run: {len(findings)} (silent: {silent_count})")
  140|     for f in findings:
  141|         print(f"    L{f['line']:>5} [{f['classification']:>14}] as {f['exception_var']!r}: {f['first_statement']}")
  142|     print(f"  -> {out_path}")
  143|     return 0

### scripts.analysis.layer_trace.h6_silent_except_census:_is_loud_call  (scripts/analysis/layer_trace/h6_silent_except_census.py:46-55)
   46| def _is_loud_call(node: ast.AST) -> bool:
   47|     if not isinstance(node, ast.Call):
   48|         return False
   49|     func = node.func
   50|     name = ""
   51|     if isinstance(func, ast.Attribute):
   52|         name = func.attr.lower()
   53|     elif isinstance(func, ast.Name):
   54|         name = func.id.lower()
   55|     return any(hint in name for hint in _LOUD_CALL_HINTS)

### scripts.analysis.layer_trace.h6_silent_except_census:_first_stmt_text  (scripts/analysis/layer_trace/h6_silent_except_census.py:72-77)
   72| def _first_stmt_text(body: list, src_lines: list) -> str:
   73|     if not body:
   74|         return ""
   75|     first = body[0]
   76|     line = src_lines[first.lineno - 1].strip() if 0 < first.lineno <= len(src_lines) else ""
   77|     return line[:120]
TRIVIAL (omitted, <= 4 lines): _body_reraises, _body_is_loud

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


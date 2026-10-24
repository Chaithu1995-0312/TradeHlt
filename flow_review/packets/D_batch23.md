EPIC-86 TIER D batch 23 (wave D1): 5 flows, ~1413 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0110 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0110 (tier D) - root scripts.analysis.geometry_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_census -> build_universe -> _git_lines -> _sha -> scan_source -> _qualname_map -> _funcmap
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.geometry_census:main  (scripts/analysis/geometry_census.py:708-725)
  708| def main() -> int:
  709|     occ, summary, untracked_other = build_census()
  710|     out_dir = _ROOT / "docs" / "governance"
  711|     out_dir.mkdir(parents=True, exist_ok=True)
  712|     art = out_dir / "geometry_census.jsonl"
  713|     with art.open("w", encoding="utf-8") as fh:
  714|         for r in sorted(occ, key=lambda r: (r["file"], r["line_start"], r["occurrence_id"])):
  715|             r2 = dict(r); r2.pop("line_start", None); r2.pop("is_test", None)
  716|             fh.write(json.dumps(r2, ensure_ascii=False) + "\n")
  717|     (out_dir / "geometry_census_summary.json").write_text(
  718|         json.dumps(summary, indent=2), encoding="utf-8")
  719|     print("artifact:", art.relative_to(_ROOT))
  720|     print(json.dumps(summary["counts"], indent=2))
  721|     print("reconciliation:", json.dumps(summary["reconciliation"]))
  722|     print("universe: tracked", summary["universe_manifest"]["tracked_py_files"],
  723|           "| untracked-exec", summary["universe_manifest"]["untracked_exec_py_files"],
  724|           "| untracked-other (disclosed, unscanned)", len(untracked_other))
  725|     return 0

### scripts.analysis.geometry_census:build_census  (scripts/analysis/geometry_census.py:624-705)
  624| def build_census():
  625|     tracked, untracked_exec, untracked_other = build_universe()
  626|     occ_all: list[dict] = []
  627|     for universe, files in (("tracked", tracked), ("untracked_local", untracked_exec)):
  628|         for rel in files:
  629|             p = _ROOT / rel
  630|             try:
  631|                 src = p.read_text(encoding="utf-8", errors="ignore")
  632|             except OSError:
  633|                 continue
  634|             blob = _sha(src, 12)
  635|             for r in scan_source(src, rel.replace("\\", "/")):
  636|                 r["universe"] = universe
  637|                 r["git_blob_hash"] = blob
  638|                 r["source_inputs"] = "OHLC" if r.get("feature_candidate") else ""
  639|                 r["downstream_sink"] = r["target_kind"] if r["role"] != "consumer_read" else ""
  640|                 r["evidence"] = f'{r["file"]}:{r["line_start"]}'
  641|                 r["uncertainty"] = "weak_token_match" if "weak" in r.get("flags", []) else ""
  642|                 occ_all.append(r)
  643| 
  644|     # MD-3: explicit admission of the config-driven registry executors (invisible to static matching)
  645|     for ex in ADMITTED_EXECUTORS:
  646|         base_key = f'{ex["file"]}|{ex["qualname"]}|manual|{ex["symbol"]}|executor_dispatch'
  647|         occ_all.append({
  648|             "occurrence_id": "GEO-O-" + _sha(base_key),
  649|             "derivation_id_or_null": "GEO-D-" + _sha(base_key, 10),
  650|             "discovery_methods": ["manual_admission"],
  651|             "file": ex["file"], "enclosing_qualname": ex["qualname"],
  652|             "line_span": [0, 0], "line_start": 0, "statement_kind": "ManualAdmission",
  653|             "target_kind": "executor", "target_symbol": ex["symbol"],
  654|             "normalized_rhs_ast": "", "rhs_fingerprint": "",
  655|             "feature_candidate": "CONFIG_DRIVEN", "role": "executor_dispatch",
  656|             "flags": ["config_driven"], "classification_status": "UNKNOWN",
  657|             "is_test": False, "universe": "tracked", "git_blob_hash": "",
  658|             "source_inputs": "ontology-config", "downstream_sink": "return",
  659|             "evidence": ex["note"], "uncertainty": "",
  660|         })
  661| 
  662|     # reconciliation (static methods only; manual admissions reported separately)
  663|     methods = lambda r: set(r["discovery_methods"])
  664|     recon = {
  665|         "NAME_ONLY": 0, "EXPRESSION_ONLY": 0, "SINK_ONLY": 0,
  666|         "NAME_AND_EXPRESSION": 0, "NAME_AND_SINK": 0, "EXPRESSION_AND_SINK": 0, "ALL_THREE": 0,
  667|     }
  668|     for r in occ_all:
  669|         m = methods(r)
  670|         if m == {"manual_admission"}:
  671|             continue
  672|         key = ("ALL_THREE" if m == {"name", "expression", "sink"} else
  673|                "NAME_AND_EXPRESSION" if m == {"name", "expression"} else
  674|                "NAME_AND_SINK" if m == {"name", "sink"} else
  675|                "EXPRESSION_AND_SINK" if m == {"expression", "sink"} else
  676|                "NAME_ONLY" if m == {"name"} else
  677|                "EXPRESSION_ONLY" if m == {"expression"} else "SINK_ONLY")
  678|         recon[key] += 1
  679| 
  680|     roles = {}
  681|     for r in occ_all:
  682|         roles[r["role"]] = roles.get(r["role"], 0) + 1
  683|     deriv = [r for r in occ_all if r["derivation_id_or_null"]]
  684|     summary = {
  685|         "census_version": CENSUS_VERSION,
  686|         "universe_manifest": {
  687|             **UNIVERSE_POLICIES,
  688|             "tracked_py_files": len(tracked),
  689|             "untracked_exec_py_files": len(untracked_exec),
  690|             "untracked_other_py_files_disclosed_not_scanned": len(untracked_other),
  691|         },
  692|         "counts": {
  693|             "TOTAL_OCCURRENCES": len(occ_all),
  694|             "TOTAL_DERIVATIONS": len({r["derivation_id_or_null"] for r in deriv}),
  695|             "TOTAL_PRODUCERS": len({r["derivation_id_or_null"] for r in deriv if not r["is_test"]}),
  696|             "TOTAL_TRANSPORT_SITES": roles.get("transport", 0),
  697|             "TOTAL_CONSUMERS": roles.get("consumer_read", 0),
  698|             "TOTAL_TEST_ORACLES": roles.get("test_oracle", 0),
  699|             "TOTAL_UNKNOWN": roles.get("unknown_write", 0),
  700|             "MANUALLY_ADMITTED_EXECUTORS": roles.get("executor_dispatch", 0),
  701|         },
  702|         "role_histogram": roles,
  703|         "reconciliation": recon,
  704|     }
  705|     return occ_all, summary, untracked_other

### scripts.analysis.geometry_census:build_universe  (scripts/analysis/geometry_census.py:609-621)
  609| def build_universe():
  610|     tracked = [f for f in _git_lines(["ls-files", "*.py"])]
  611|     untracked = [f for f in _git_lines(["ls-files", "--others", "--exclude-standard", "*.py"])]
  612|     def ok(f):
  613|         p = f.replace("\\", "/")
  614|         return not any(p.startswith(x + "/") or p == x for x in EXCLUDED_ROOTS)
  615|     tracked = sorted(f for f in tracked if ok(f))
  616|     def _exec_capable(f):
  617|         p = f.replace("\\", "/")
  618|         return p.split("/")[0] in EXEC_ROOTS or "/" not in p  # census-v2: root-level *.py admitted
  619|     untracked_exec = sorted(f for f in untracked if ok(f) and _exec_capable(f))
  620|     untracked_other = sorted(f for f in untracked if ok(f) and f not in untracked_exec)
  621|     return tracked, untracked_exec, untracked_other

### scripts.analysis.geometry_census:_git_lines  (scripts/analysis/geometry_census.py:601-606)
  601| def _git_lines(args):
  602|     try:
  603|         out = subprocess.run(["git"] + args, cwd=_ROOT, capture_output=True, text=True, timeout=60)
  604|         return [l.strip() for l in out.stdout.splitlines() if l.strip()]
  605|     except Exception:
  606|         return []

### scripts.analysis.geometry_census:scan_source  (scripts/analysis/geometry_census.py:439-597)
  439| def scan_source(src: str, rel: str) -> list[dict]:
  440|     """Scan one file's source. Returns occurrence dicts (GATE 1B/1C/1D combined, methods tagged)."""
  441|     try:
  442|         tree = ast.parse(src)
  443|     except SyntaxError:
  444|         return []
  445|     qual = _qualname_map(tree)
  446|     funcmap = _funcmap(tree)
  447|     is_test = rel.startswith("tests/") or "/tests/" in rel
  448|     occ: list[dict] = []
  449|     seen: set = set()
  450|     _ordinals: dict = {}
  451| 
  452|     def add(node, method, role, kind, symbol, form=None, flags=(), value=None):
  453|         key = (getattr(node, "lineno", 0), kind, symbol, role, form)
  454|         rec_key = (method, *key)
  455|         if rec_key in seen:
  456|             return
  457|         # merge methods into an existing occurrence at the same site
  458|         for r in occ:
  459|             if (r["line_start"], r["target_kind"], r["target_symbol"], r["role"]) == key[:1] + key[1:4] and r.get("feature_candidate") == form:
  460|                 if method not in r["discovery_methods"]:
  461|                     r["discovery_methods"].append(method)
  462|                 seen.add(rec_key)
  463|                 return
  464|         norm = ast.dump(value, annotate_fields=False)[:400] if value is not None else ""
  465|         q = qual(node)
  466|         # ordinal disambiguates repeated identical sites within one qualname (e.g. multiple reads
  467|         # of the same name) — order-of-appearance is stable under unrelated line movement.
  468|         base_key = f"{rel}|{q}|{kind}|{symbol}|{role}|{form}|{norm}"
  469|         _ordinals[base_key] = _ordinals.get(base_key, 0) + 1
  470|         rec = {
  471|             "occurrence_id": "GEO-O-" + _sha(f"{base_key}#{_ordinals[base_key]}"),
  472|             "derivation_id_or_null": None,
  473|             "discovery_methods": [method],
  474|             "file": rel,
  475|             "enclosing_qualname": q,
  476|             "line_span": [getattr(node, "lineno", 0), getattr(node, "end_lineno", getattr(node, "lineno", 0))],
  477|             "line_start": getattr(node, "lineno", 0),
  478|             "statement_kind": type(node).__name__,
  479|             "target_kind": kind,
  480|             "target_symbol": symbol,
  481|             "normalized_rhs_ast": norm,
  482|             "rhs_fingerprint": _sha(norm) if norm else "",
  483|             "feature_candidate": form,
  484|             "role": role,
  485|             "flags": sorted(flags),
  486|             "classification_status": "UNKNOWN" if role in ("derivation", "unknown_write") else "MECHANICAL",
  487|             "is_test": is_test,
  488|         }
  489|         if role == "derivation":
  490|             rec["derivation_id_or_null"] = "GEO-D-" + _sha(f"{base_key}#{_ordinals[base_key]}", 10)
  491|         occ.append(rec)
  492|         seen.add(rec_key)
  493| 
  494|     # SINGLE-PASS scope resolution (census-v2 fix): each node is visited exactly once and analyzed
  495|     # under its ENCLOSING function's env. (v1 walked module+function scopes separately → statements
  496|     # inside functions were visited twice, and differing env resolution produced duplicate
  497|     # DERIVATION_IDs for one implementation, e.g. crt_gaussian_scorer:190.)
  498|     parents = {}
  499|     for n in ast.walk(tree):
  500|         for ch in ast.iter_child_nodes(n):
  501|             parents[ch] = n
  502|     env_by_fn = {id(tree): _build_env(tree.body, funcmap)}
  503|     for n in ast.walk(tree):
  504|         if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
  505|             env_by_fn[id(n)] = _build_env(n.body, funcmap)
  506| 
  507|     def _env_for(node):
  508|         cur = parents.get(node)
  509|         while cur is not None:
  510|             if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
  511|                 return env_by_fn[id(cur)]
  512|             cur = parents.get(cur)
  513|         return env_by_fn[id(tree)]
  514| 
  515|     if True:  # keep original loop indentation
  516|         for st in ast.walk(tree):
  517|             env = _env_for(st)
  518|             # -- writes (SINK + EXPRESSION on RHS) --
  519|             if isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
  520|                 for kind, symbol, val in _sink_targets(st):
  521|                     canon = symbol.lstrip("_").lower()
  522|                     governed_sink = canon in GOVERNED
  523|                     if val is None:
  524|                         if governed_sink:
  525|                             add(st, "sink", "unknown_write", kind, symbol)
  526|                             add(st, "name", "unknown_write", kind, symbol)
  527|                         continue
  528|                     role, ff = _role_for(val, env, funcmap)
  529|                     form = ff.form if ff else None
  530|                     flags = set(ff.flags) if ff else set()
  531|                     # UNKNOWN_FORM (bare arithmetic/helper) is a derivation ONLY at a governed sink;
  532|                     # at a non-governed sink it is ordinary program arithmetic, not geometry.
  533|                     if form == "UNKNOWN_FORM" and not governed_sink:
  534|                         role, form = "irrelevant", None
  535|                     # sub-expression discovery: hidden geometry inside an unresolved larger RHS
  536|                     # (strong-token matches only — weak single-letter operands are too noisy here)
  537|                     if role != "transport" and (form is None or form == "UNKNOWN_FORM"):
  538|                         subs = {k: v for k, v in _subforms(val, env, funcmap).items() if not v.weak}
  539|                         if subs:
  540|                             fm = next(iter(subs.values()))
  541|                             role, form = "derivation", fm.form
  542|                             flags = fm.flags | {"subexpression"}
  543|                     if role == "derivation" and form and form != "UNKNOWN_FORM":
  544|                         add(st, "expression", role, kind, symbol, form, flags, val)
  545|                     if governed_sink:
  546|                         add(st, "sink", role if role != "irrelevant" else "unknown_write",
  547|                             kind, symbol, form, flags, val)
  548|                         add(st, "name", role if role != "irrelevant" else "unknown_write",
  549|                             kind, symbol, form, flags, val)
  550|             # -- calls: assign()/update()/dict-literal keys/kwargs (SINK) + reads of governed strings (NAME) --
  551|             if isinstance(st, ast.Call):
  552|                 f = st.func
  553|                 leaf = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
  554|                 if leaf in ("assign",):
  555|                     for kw in st.keywords or []:
  556|                         if kw.arg and kw.arg.lstrip("_").lower() in GOVERNED:
  557|                             role, ff = _role_for(kw.value, env, funcmap)
  558|                             add(st, "sink", role, "assign_kwarg", kw.arg, ff.form if ff else None,
  559|                                 ff.flags if ff else set(), kw.value)
  560|                 if leaf == "update" and st.args and isinstance(st.args[0], ast.Dict):
  561|                     for k, v in zip(st.args[0].keys, st.args[0].values):
  562|                         if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.lstrip("_").lower() in GOVERNED:
  563|                             role, ff = _role_for(v, env, funcmap)
  564|                             add(st, "sink", role, "dict_update_key", k.value, ff.form if ff else None,
  565|                                 ff.flags if ff else set(), v)
  566|                 for a in st.args:
  567|                     if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value in GOVERNED:
  568|                         add(st, "name", "consumer_read", "string_arg", a.value)
  569|             if isinstance(st, ast.Dict):
  570|                 for k, v in zip(st.keys, st.values):
  571|                     if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.lstrip("_").lower() in GOVERNED:
  572|                         role, ff = _role_for(v, env, funcmap)
  573|                         add(st, "sink", role, "dict_literal_key", k.value, ff.form if ff else None,
  574|                             ff.flags if ff else set(), v)
  575|             # -- pure reads (NAME) --
  576|             if isinstance(st, ast.Name) and isinstance(st.ctx, ast.Load) and st.id.lstrip("_").lower() in GOVERNED:
  577|                 add(st, "name", "consumer_read", "name", st.id)
  578|             if isinstance(st, ast.Attribute) and isinstance(st.ctx, ast.Load) and st.attr in GOVERNED:
  579|                 add(st, "name", "consumer_read", "attribute", st.attr)
  580|             if isinstance(st, ast.Subscript) and isinstance(st.ctx, ast.Load):
  581|                 k = st.slice
  582|                 if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value in GOVERNED:
  583|                     add(st, "name", "consumer_read", "subscript", k.value)
  584|             # -- bare expression derivations not assigned to governed sink (EXPRESSION) --
  585|             if isinstance(st, ast.Return) and st.value is not None:
  586|                 # MD-1 guard: `return alias_name` transports, it does not derive.
  587|                 if not isinstance(_unwrap(st.value), (ast.Name, ast.Attribute, ast.Subscript)):
  588|                     ff = _resolve_form(st.value, env, funcmap)
  589|                     if ff:
  590|                         add(st, "expression", "derivation", "return", "<return>", ff.form, ff.flags, st.value)
  591| 
  592|     # test-context roles
  593|     for r in occ:
  594|         if r["is_test"] and r["role"] == "derivation":
  595|             r["role"] = "test_oracle"
  596|             r["classification_status"] = "MECHANICAL"
  597|     return occ

### scripts.analysis.geometry_census:_qualname_map  (scripts/analysis/geometry_census.py:319-332)
  319| def _qualname_map(tree):
  320|     parents = {}
  321|     for n in ast.walk(tree):
  322|         for ch in ast.iter_child_nodes(n):
  323|             parents[ch] = n
  324|     def qual(node):
  325|         names = []
  326|         cur = parents.get(node)
  327|         while cur is not None:
  328|             if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
  329|                 names.append(cur.name)
  330|             cur = parents.get(cur)
  331|         return ".".join(reversed(names)) or "<module>"
  332|     return qual

### scripts.analysis.geometry_census:_funcmap  (scripts/analysis/geometry_census.py:351-362)
  351| def _funcmap(tree):
  352|     """module funcs whose single return is a geometry form → name -> form."""
  353|     out = {}
  354|     for n in ast.walk(tree):
  355|         if isinstance(n, ast.FunctionDef):
  356|             rets = [s for s in ast.walk(n) if isinstance(s, ast.Return) and s.value is not None]
  357|             if len(rets) == 1:
  358|                 env = _build_env(n.body, {})
  359|                 f = _resolve_form(rets[0].value, env, {})
  360|                 if f:
  361|                     out[n.name] = f.form
  362|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.geometry_census:_build_env  scripts/analysis/geometry_census.py:335  `def _build_env(fn_body, funcmap):`  - Single-level alias map: name -> ('price', tok, base) | ('form', F). Two passes for chains.
- scripts.analysis.geometry_census:_sink_targets  scripts/analysis/geometry_census.py:365  `def _sink_targets(stmt):`  - Yield (kind, symbol, value_node) for every write in an Assign/AnnAssign/AugAssign + calls.
- scripts.analysis.geometry_census:_role_for  scripts/analysis/geometry_census.py:414  `def _role_for(vnode, env, funcmap):`  - (role, _Form|None) for a governed-sink RHS — one rule for ALL sink kinds.
- scripts.analysis.geometry_census:_subforms  scripts/analysis/geometry_census.py:400  `def _subforms(val, env, funcmap):`  - Geometry forms appearing as SUB-expressions of an unresolved RHS (e.g. (high-low) inside
- scripts.analysis.geometry_census:_unwrap  scripts/analysis/geometry_census.py:136  `def _unwrap(node):`  - float(x) / x.clip(lower=eps) / np.where guard unwrap for denominator analysis.
- scripts.analysis.geometry_census:_resolve_form  scripts/analysis/geometry_census.py:205  `def _resolve_form(node, env, funcmap):  # noqa: C901  (pattern matcher — deliberately explicit)`  - Return _Form for a geometry expression, else None. Single-level alias + helper resolution.
TRIVIAL (omitted, <= 4 lines): _sha

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], add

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


============================== PACKET D-0113 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0113 (tier D) - root scripts.analysis.hour_of_day_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_frontier -> run_battery -> oracle_hour_of_day -> pipeline_hour_of_day -> _pass -> build_artifact
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.hour_of_day_certification:main  (scripts/analysis/hour_of_day_certification.py:327-367)
  327| def main() -> int:
  328|     if hasattr(sys.stdout, "reconfigure"):
  329|         sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  330|     print("=" * 72)
  331|     print("M11 — hour_of_day CERTIFICATION PROBE")
  332|     print("=" * 72)
  333| 
  334|     cp = resolve_frontier()
  335|     print("FRONTIER", cp["counts"])
  336|     print("hour_of_day", cp["hour_of_day"]["effective_state"], "deps", cp["dag_deps"])
  337|     print("DAG consumers", cp["dag_consumers"])
  338|     print("session DAG deps", cp["session_deps"], "(not certifying)")
  339|     if cp["hour_of_day"]["effective_state"] != "READY_TO_CERTIFY":
  340|         print("REFUSED: not READY")
  341|         return 2
  342|     if sorted(cp["dag_deps"]) != ["timestamp"]:
  343|         print("REFUSED: unexpected deps", cp["dag_deps"])
  344|         return 2
  345| 
  346|     battery = run_battery()
  347|     for sec, val in battery.items():
  348|         if not isinstance(val, dict):
  349|             continue
  350|         print(f"[{sec}]")
  351|         for k, v in val.items():
  352|             if isinstance(v, str) and v in ("PASS", "FAIL"):
  353|                 print(f"  {k:40s} {v}")
  354|     print("OVERALL", battery["overall_verdict"])
  355|     if battery["overall_verdict"] != "CERTIFIED":
  356|         return 3
  357| 
  358|     art = build_artifact(cp, battery)
  359|     EVIDENCE.write_text(json.dumps(art, indent=2) + "\n", encoding="utf-8")
  360|     sha = hashlib.sha256(EVIDENCE.read_bytes()).hexdigest()
  361|     if not sha:
  362|         print("REFUSED empty sha")
  363|         return 4
  364|     print("ARTIFACT", EVIDENCE.relative_to(_ROOT))
  365|     print("SHA256", sha)
  366|     print("ALL PROBES PASS — hour_of_day CERTIFIABLE")
  367|     return 0

### scripts.analysis.hour_of_day_certification:resolve_frontier  (scripts/analysis/hour_of_day_certification.py:55-114)
   55| def resolve_frontier() -> dict:
   56|     from collections import Counter
   57|     
   58|     events = []
   59|     for ln in LEDGER.read_text(encoding="utf-8").splitlines():
   60|         if not ln.strip():
   61|             continue
   62|         e = json.loads(ln)
   63|         if e.get("feature_name") or e.get("target_feature"):
   64|             events.append(e)
   65|     mod = load_py(_ROOT / "scripts" / "analysis" / "feature_dag_layers.py", "feature_dag_layers")
   66|     dag = mod.build_dag()
   67|     deps_of = {nd["name"]: nd["deps"] for nd in dag["nodes"]}
   68|     RAW = {"open", "high", "low", "close", "volume", "timestamp"}
   69|     explicit: dict[str, dict] = {}
   70|     for ev in events:
   71|         f = ev.get("feature_name") or ev.get("target_feature")
   72|         if not f:
   73|             continue
   74|         cur = explicit.setdefault(
   75|             f, {"feature_name": f, "deps": deps_of.get(f, []), "history": 0}
   76|         )
   77|         if "frontier_state" in ev:
   78|             cur["frontier_state"] = ev["frontier_state"]
   79|     promoted = {
   80|         f
   81|         for f, s in explicit.items()
   82|         if s.get("frontier_state") == "PROMOTED_PRODUCTION"
   83|     }
   84|     for f, s in explicit.items():
   85|         deps = deps_of.get(f, s.get("deps", []))
   86|         s["deps"] = deps
   87|         non_raw = [d for d in deps if d not in RAW]
   88|         blocking = sorted(d for d in non_raw if d not in promoted)
   89|         st = s.get("frontier_state", "UNKNOWN")
   90|         if st in ("PROMOTED_PRODUCTION", "SUPERSEDED", "STALE", "CERTIFIED"):
   91|             s["effective_state"] = st
   92|         elif blocking:
   93|             s["effective_state"] = "BLOCKED"
   94|         elif st == "UNKNOWN":
   95|             s["effective_state"] = "READY_TO_CERTIFY"
   96|         else:
   97|             s["effective_state"] = st
   98|         s["blocking_dependencies"] = blocking
   99|     counts = Counter(s["effective_state"] for s in explicit.values())
  100|     return {
  101|         "counts": dict(sorted(counts.items())),
  102|         "hour_of_day": explicit["hour_of_day"],
  103|         "ready": sorted(
  104|             n for n, s in explicit.items() if s["effective_state"] == "READY_TO_CERTIFY"
  105|         ),
  106|         "ledger_bytes": len(LEDGER.read_bytes()),
  107|         "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
  108|         "dag_deps": deps_of["hour_of_day"],
  109|         "dag_node": next(nd for nd in dag["nodes"] if nd["name"] == "hour_of_day"),
  110|         "session_deps": deps_of.get("session"),
  111|         "dag_consumers": [
  112|             nd["name"] for nd in dag["nodes"] if "hour_of_day" in nd.get("deps", [])
  113|         ],
  114|     }

### scripts.analysis.hour_of_day_certification:run_battery  (scripts/analysis/hour_of_day_certification.py:121-268)
  121| def run_battery() -> dict:
  122|     from features.feature_pipeline import FeaturePipeline
  123| 
  124|     results: dict = {}
  125|     all_ok = True
  126| 
  127|     # boundary corpus
  128|     stamps = [
  129|         datetime(2024, 1, 1, 0, 0, 0),
  130|         datetime(2024, 1, 1, 1, 0, 0),
  131|         datetime(2024, 6, 15, 12, 30, 0),
  132|         datetime(2024, 12, 31, 23, 59, 59),
  133|         datetime(2024, 3, 1, 7, 59, 0),
  134|         datetime(2024, 3, 1, 8, 0, 0),
  135|         datetime(2024, 3, 1, 15, 59, 0),
  136|         datetime(2024, 3, 1, 16, 0, 0),
  137|         "2024-01-01 00:00:00",
  138|         "2024-07-04 23:00:00",
  139|         pd.Timestamp("2024-05-01 11:11:11"),
  140|     ]
  141|     o = oracle_hour_of_day(stamps)
  142|     p = pipeline_hour_of_day(stamps)
  143|     parity = bool(np.array_equal(o, p))
  144|     domain = bool(np.all((o >= 0) & (o <= 23)))
  145|     dtype_ok = o.dtype == np.int8 and p.dtype == np.int8
  146| 
  147|     # expected hand values
  148|     hand = {
  149|         0: 0,
  150|         1: 1,
  151|         2: 12,
  152|         3: 23,
  153|         4: 7,
  154|         5: 8,
  155|         6: 15,
  156|         7: 16,
  157|     }
  158|     hand_ok = all(int(o[i]) == v for i, v in hand.items())
  159| 
  160|     # NaT policy: must raise (production cast fails)
  161|     nat_raises = False
  162|     try:
  163|         oracle_hour_of_day([pd.NaT])
  164|     except ValueError:
  165|         nat_raises = True
  166|     pipe_nat_raises = False
  167|     try:
  168|         pipeline_hour_of_day([pd.NaT])
  169|     except (ValueError, TypeError, pd.errors.IntCastingNaNError):
  170|         pipe_nat_raises = True
  171|     except Exception:
  172|         # pandas may raise different error types across versions
  173|         pipe_nat_raises = True
  174| 
  175|     # tz-aware: oracle reads wall hour; production pd.to_datetime on mixed/object
  176|     # tz-aware arrays requires utc=True (fails otherwise) — document as out-of-contract.
  177|     # Single already-normalized DatetimeIndex path: construct Series as datetime64[ns, UTC]
  178|     utc_series = pd.Series(pd.DatetimeIndex([
  179|         pd.Timestamp("2024-01-01 15:30:00", tz="UTC"),
  180|         pd.Timestamp("2024-01-01 00:30:00", tz="UTC"),
  181|     ]))
  182|     p_utc = utc_series.dt.hour.astype(np.int8).to_numpy()
  183|     o_utc = oracle_hour_of_day(list(utc_series))
  184|     tz_ok = bool(np.array_equal(o_utc, p_utc)) and int(o_utc[0]) == 15 and int(o_utc[1]) == 0
  185| 
  186|     # no-TZ-conversion claim: naive 15:00 stays 15
  187|     naive_ok = int(oracle_hour_of_day([datetime(2024, 1, 1, 15, 0)])[0]) == 15
  188| 
  189|     basic = {
  190|         "oracle_pipeline_parity": _pass(parity),
  191|         "domain_0_23": _pass(domain),
  192|         "dtype_int8": _pass(dtype_ok),
  193|         "hand_boundaries": _pass(hand_ok),
  194|         "nat_oracle_raises": _pass(nat_raises),
  195|         "nat_pipeline_raises": _pass(pipe_nat_raises),
  196|         "tz_aware_utc_index_wall_hour": _pass(tz_ok),
  197|         "naive_no_tz_conversion": _pass(naive_ok),
  198|     }
  199|     results["basic"] = basic
  200|     all_ok &= all(v == "PASS" for v in basic.values())
  201| 
  202|     # temporal: long series prefix / future mutation / determinism
  203|     t0 = datetime(2024, 1, 1)
  204|     series = [t0 + timedelta(hours=i) for i in range(100)]
  205|     full = oracle_hour_of_day(series)
  206|     pipe_full = pipeline_hour_of_day(series)
  207|     series_parity = bool(np.array_equal(full, pipe_full))
  208|     # hours cycle
  209|     cycle_ok = bool(np.array_equal(full[:24], np.arange(24, dtype=np.int8)))
  210| 
  211|     prefix_ok = True
  212|     for cut in (10, 40, 80):
  213|         if not np.array_equal(oracle_hour_of_day(series[:cut]), full[:cut]):
  214|             prefix_ok = False
  215|     fut_base = oracle_hour_of_day(series[:50])
  216|     mut = list(series)
  217|     for j in range(50, 100):
  218|         mut[j] = datetime(2099, 1, 1, 3, 0)
  219|     fut_ok = np.array_equal(oracle_hour_of_day(mut[:50]), fut_base)
  220|     det_ok = np.array_equal(oracle_hour_of_day(series), oracle_hour_of_day(series))
  221| 
  222|     temporal = {
  223|         "series_parity": _pass(series_parity),
  224|         "24h_cycle": _pass(cycle_ok),
  225|         "prefix_invariance": _pass(prefix_ok),
  226|         "future_mutation": _pass(fut_ok),
  227|         "determinism": _pass(det_ok),
  228|     }
  229|     results["temporal"] = temporal
  230|     all_ok &= all(v == "PASS" for v in temporal.values())
  231| 
  232|     # FeaturePipeline.compute_context parity
  233|     rows = []
  234|     for i in range(48):
  235|         rows.append(
  236|             dict(
  237|                 timestamp=t0 + timedelta(hours=i),
  238|                 open=100.0,
  239|                 high=101.0,
  240|                 low=99.0,
  241|                 close=100.5,
  242|                 volume=1000.0,
  243|             )
  244|         )
  245|     df = pd.DataFrame(rows)
  246|     fp = FeaturePipeline(df, timeframe="H1")   # rows are one bar per hour (CH-timeframe-ssot-v1)
  247|     fp.compute_context()
  248|     pipe_col = fp.df["hour_of_day"].to_numpy()
  249|     ora_col = oracle_hour_of_day(fp.df["timestamp"].tolist())
  250|     ctx_parity = bool(np.array_equal(pipe_col, ora_col))
  251|     ctx_dtype = pipe_col.dtype == np.int8
  252| 
  253|     # session note (not certifying session): session uses hour intermediate
  254|     session_uses_hour = "hour" in open(
  255|         _ROOT / "src" / "features" / "feature_pipeline.py", encoding="utf-8"
  256|     ).read().split("def compute_context")[1].split("def compute_structure")[0]
  257| 
  258|     pipeline = {
  259|         "compute_context_parity": _pass(ctx_parity),
  260|         "pipeline_dtype_int8": _pass(ctx_dtype),
  261|         "session_uses_hour_intermediate_in_code": _pass(session_uses_hour),
  262|     }
  263|     results["pipeline"] = pipeline
  264|     all_ok &= ctx_parity and ctx_dtype
  265| 
  266|     results["overall_verdict"] = "CERTIFIED" if all_ok else "REJECT"
  267|     results["all_probes_pass"] = all_ok
  268|     return results

### scripts.analysis.hour_of_day_certification:oracle_hour_of_day  (scripts/analysis/hour_of_day_certification.py:28-46)
   28| def oracle_hour_of_day(timestamps) -> np.ndarray:
   29|     """
   30|     Independent wall-clock hour extraction.
   31| 
   32|     For each timestamp: parse via Timestamp, read hour from Python datetime.
   33|     Does not use the production vectorized Series accessor path.
   34|     """
   35|     out = np.empty(len(timestamps), dtype=np.int8)
   36|     for i, t in enumerate(timestamps):
   37|         ts = pd.Timestamp(t)
   38|         if pd.isna(ts):
   39|             raise ValueError(
   40|                 "NaT/invalid timestamp: production hour cast fails; no soft sentinel"
   41|             )
   42|         # wall-clock hour of the stored datetime object (no utc conversion)
   43|         py = ts.to_pydatetime()
   44|         # if tz-aware, hour is still the wall hour in that tz
   45|         out[i] = np.int8(py.hour)
   46|     return out

### scripts.analysis.hour_of_day_certification:build_artifact  (scripts/analysis/hour_of_day_certification.py:271-324)
  271| def build_artifact(checkpoint: dict, battery: dict) -> dict:
  272|     return {
  273|         "_doc": "M11 hour_of_day certification — pure timestamp wall-clock hour.",
  274|         "schema_version": "1.0",
  275|         "generated_at": datetime.now(timezone.utc).isoformat(),
  276|         "session": "M11",
  277|         "TARGET_FEATURE": "hour_of_day",
  278|         "TARGET_IDENTITY": "TIMESTAMP_WALL_CLOCK_HOUR",
  279|         "formula_id": None,
  280|         "canonical_index": 31,
  281|         "FULL_DEPENDENCIES": ["timestamp"],
  282|         "TIMEZONE_POLICY": (
  283|             "NO conversion: pd.to_datetime(timestamp) then .dt.hour of the resulting "
  284|             "datetime as stored (naive wall hour if naive)"
  285|         ),
  286|         "DOMAIN": [0, 23],
  287|         "CANONICAL_DTYPE": "int8",
  288|         "NAT_POLICY": (
  289|             "NaT → .dt.hour NaN → astype(int8) FAILS; no soft sentinel; production "
  290|             "assumes valid timestamps"
  291|         ),
  292|         "source_of_truth": "src/features/feature_pipeline.py:378-379",
  293|         "semantic_class": "pure_same_bar_transform",
  294|         "dag_consumers": checkpoint["dag_consumers"],
  295|         "session_note": {
  296|             "dag_session_deps": checkpoint["session_deps"],
  297|             "code": "compute_context derives session from hour_of_day intermediate",
  298|             "m12_guidance": (
  299|                 "session DAG deps=[timestamp] only — not hour_of_day; inspect before M12 "
  300|                 "whether to treat hour as intermediate like retest_flag"
  301|             ),
  302|         },
  303|         "checkpoint_start": {
  304|             "frontier": checkpoint["counts"],
  305|             "hour_of_day": {
  306|                 "effective_state": checkpoint["hour_of_day"]["effective_state"],
  307|                 "deps": checkpoint["dag_deps"],
  308|             },
  309|             "ledger_bytes": checkpoint["ledger_bytes"],
  310|             "ledger_sha256": checkpoint["ledger_sha256"],
  311|         },
  312|         "oracle_design": {
  313|             "algorithm": "pd.Timestamp(t).to_pydatetime().hour → int8 (per element)",
  314|             "independence": "does not call Series.dt.hour (production vector path)",
  315|         },
  316|         "probes": battery,
  317|         "PER_NODE_VERDICT": battery["overall_verdict"],
  318|         "PRODUCTION_BEHAVIOR_CHANGED": "NO",
  319|         "authority": (
  320|             "research/governance only — descriptive certification; grants no runtime "
  321|             "authority (§6.5)"
  322|         ),
  323|         "scope_boundary": "hour_of_day only. session/trend_strength_z/volatility_regime untouched.",
  324|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:FeaturePipeline.compute_context  src/features/feature_pipeline.py:740  `def compute_context(self) -> None:`
TRIVIAL (omitted, <= 4 lines): pipeline_hour_of_day, _pass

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


============================== PACKET D-0115 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0115 (tier D) - root scripts.analysis.implementation_model_validation_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModelReport.finalize_failure_mode -> classify_failure_mode -> severity_rank [i] -> classify_wiring [i] -> cross_model_comparison [i] -> write_markdown [i]
- Called from: scripts.analysis.implementation_model_validation_xauusd:build_execution_matrix, scripts.analysis.implementation_model_validation_xauusd:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.implementation_model_validation_xauusd:classify_failure_mode  (scripts/analysis/implementation_model_validation_xauusd.py:110-183)
  110| def classify_failure_mode(r: "ModelReport") -> str:
  111|     """Map raw harness status + bugs + wiring into the failure-mode taxonomy.
  112| 
  113|     Precedence (highest first):
  114|       FAIL_OPEN > FAIL_CLOSED > GOVERNANCE_INCOMPLETE > ORPHAN > DEGRADED > DISABLED > PASS
  115| 
  116|     Post-P0 (2026-07-22): RR Fusion dim refuse and Gaussian name-anchored subset
  117|     are FAIL_CLOSED / ORPHAN-contract-ok — not FAIL_OPEN.
  118|     """
  119|     codes = {b.get("code") for b in r.bugs}
  120|     status = r.status or ""
  121|     consumer = (r.consumer or "").upper()
  122|     enabled = r.wiring.get("runtime_enabled")
  123|     notes = " ".join(r.notes or [])
  124| 
  125|     # 1) FAIL_OPEN — only residual silent-mis-score paths (should be empty post-P0)
  126|     if "RR_FUSION_INDEX_TRUNCATE_UNDER_V4" in codes:
  127|         return "FAIL_OPEN"
  128|     if (
  129|         status == "EXECUTED_WITH_SCHEMA_DRIFT"
  130|         and r.executed
  131|         and not r.features_ok
  132|         and "name_anchored" not in notes
  133|         and "GAUSSIAN_NAME_ANCHORED_OK" not in codes
  134|     ):
  135|         return "FAIL_OPEN"
  136| 
  137|     # 2) FAIL_CLOSED — correctly refused invalid contract
  138|     if any(
  139|         c in codes
  140|         for c in (
  141|             "ZONEGATE_V4_FEATURE_ORDER_BLOCK",
  142|             "GAUSSIAN_CKPT_LOAD_FAIL",
  143|             "RR_FUSION_DIM_LOAD_REFUSED",
  144|             "RR_FUSION_NOT_LOADED",
  145|         )
  146|     ):
  147|         return "FAIL_CLOSED"
  148|     if status in {"LOAD_FAIL_SCHEMA", "CANNOT_EXECUTE"}:
  149|         return "FAIL_CLOSED"
  150|     if status == "LOAD_FAIL":
  151|         # Prefer FAIL_CLOSED for protective refuses (dim mismatch, etc.)
  152|         return "FAIL_CLOSED"
  153| 
  154|     # 3) GOVERNANCE_INCOMPLETE — catalog/selection authority missing
  155|     if "BITNET_REGISTRY_EMPTY" in codes or status == "NO_ACTIVE":
  156|         return "GOVERNANCE_INCOMPLETE"
  157| 
  158|     # 4) ORPHAN — no consumer on the spine (includes contract-OK trained Gaussian ML)
  159|     if status == "EXECUTED_ORPHAN" or "ORPHAN" in consumer:
  160|         return "ORPHAN"
  161| 
  162|     # 5) DEGRADED — executes with reduced / near-null information
  163|     if any(
  164|         c in codes
  165|         for c in (
  166|             "GAUSSIAN_NEAR_CONSTANT",
  167|             "GAUSSIAN_DEFAULT_MU_SIGMA",
  168|             "GAUSSIAN_NO_XAUUSD_REGISTRY",
  169|         )
  170|     ):
  171|         return "DEGRADED"
  172|     if status in {"EXECUTED_DEGRADED", "DEGRADED"}:
  173|         return "DEGRADED"
  174| 
  175|     # 6) DISABLED — config intentionally off, no contract hazard
  176|     if enabled is False or status in {"EXECUTED_DISABLED_ON_SPINE", "DISABLED"}:
  177|         return "DISABLED"
  178| 
  179|     # 7) PASS
  180|     if status == "OK" and r.loaded and r.executed:
  181|         return "PASS" if (r.features_ok and r.outputs_healthy) else "DEGRADED"
  182| 
  183|     return status or "NOT_RUN"

### scripts.analysis.implementation_model_validation_xauusd:classify_wiring  (scripts/analysis/implementation_model_validation_xauusd.py:1574-1590)
 1574| def classify_wiring(reports: List[ModelReport]) -> dict:
 1575|     return {
 1576|         "reachable": [r.model for r in reports if r.wiring.get("runtime_enabled")],
 1577|         "disabled": [r.model for r in reports if r.wiring.get("runtime_enabled") is False],
 1578|         "unused_or_orphaned": [
 1579|             r.model for r in reports
 1580|             if "ORPHAN" in (r.consumer or "").upper()
 1581|             or "orphan" in str(r.wiring.get("active_models_status", "")).lower()
 1582|             or r.status in {"EXECUTED_ORPHAN", "EXECUTED_DISABLED_ON_SPINE"}
 1583|         ],
 1584|         "dead_execution_paths": [
 1585|             r.model for r in reports
 1586|             if r.status in {"LOAD_FAIL", "LOAD_FAIL_SCHEMA", "CANNOT_EXECUTE", "NO_ACTIVE"}
 1587|             or any(b["severity"] == "Critical" for b in r.bugs)
 1588|         ],
 1589|         "rule_based_baseline": [r.model for r in reports if r.kind == "rule_based"],
 1590|     }

### scripts.analysis.implementation_model_validation_xauusd:cross_model_comparison  (scripts/analysis/implementation_model_validation_xauusd.py:1543-1571)
 1543| def cross_model_comparison(series: Dict[str, np.ndarray]) -> dict:
 1544|     keys = [k for k, v in series.items() if v is not None and np.isfinite(v).sum() > 100]
 1545|     corr = {}
 1546|     for i, a in enumerate(keys):
 1547|         for b in keys[i + 1 :]:
 1548|             x, y = series[a], series[b]
 1549|             mask = np.isfinite(x) & np.isfinite(y)
 1550|             if mask.sum() < 100:
 1551|                 continue
 1552|             xa, yb = x[mask], y[mask]
 1553|             if xa.std() < 1e-12 or yb.std() < 1e-12:
 1554|                 c = None
 1555|             else:
 1556|                 c = float(np.corrcoef(xa, yb)[0, 1])
 1557|             corr[f"{a}__{b}"] = c
 1558|     # unique info: low max |corr| with others
 1559|     uniqueness = {}
 1560|     for a in keys:
 1561|         vals = []
 1562|         for k, c in corr.items():
 1563|             if c is None:
 1564|                 continue
 1565|             if k.startswith(a + "__") or k.endswith("__" + a):
 1566|                 vals.append(abs(c))
 1567|         uniqueness[a] = {
 1568|             "max_abs_corr_with_peer": max(vals) if vals else None,
 1569|             "mean_abs_corr_with_peer": float(np.mean(vals)) if vals else None,
 1570|         }
 1571|     return {"pearson": corr, "uniqueness": uniqueness, "models_compared": keys}

### scripts.analysis.implementation_model_validation_xauusd:write_markdown  (scripts/analysis/implementation_model_validation_xauusd.py:1616-1718)
 1616| def write_markdown(payload: dict) -> None:
 1617|     lines = []
 1618|     lines.append("# Implementation Model Validation — XAUUSD (Frozen Corpus)")
 1619|     lines.append("")
 1620|     lines.append(f"**Date:** {payload['meta']['timestamp']}")
 1621|     lines.append(f"**ACTIVE_VERSION:** `{payload['meta']['active_version']}`")
 1622|     lines.append(f"**Corpus:** `{payload['corpus']['path']}` sha256=`{payload['corpus']['sha256'][:16]}…` pin_match={payload['corpus']['pin_match']}")
 1623|     lines.append(f"**Rows scored:** {payload['features']['n_rows_after_finalize']} (schema **{payload['features']['schema_version_runtime']}** dim={payload['features']['canonical_feature_dim']})")
 1624|     lines.append("")
 1625|     lines.append("> Scope: implementation correctness only. No profitability, no threshold optimisation, no promotion.")
 1626|     lines.append("")
 1627|     lines.append("## 1. Execution Matrix")
 1628|     lines.append("")
 1629|     lines.append("### Failure-mode taxonomy")
 1630|     lines.append("")
 1631|     lines.append("| Status | Meaning | Action |")
 1632|     lines.append("|---|---|---|")
 1633|     lines.append("| PASS | Executed correctly | No action |")
 1634|     lines.append("| FAIL_CLOSED | Correctly refused invalid contract | Fix schema/registry |")
 1635|     lines.append("| FAIL_OPEN | Executed with invalid assumptions | **Critical** |")
 1636|     lines.append("| DEGRADED | Executes with reduced information | Investigate |")
 1637|     lines.append("| DISABLED | Configuration choice | None |")
 1638|     lines.append("| ORPHAN | Outputs with no consumer | Architecture review |")
 1639|     lines.append("| GOVERNANCE_INCOMPLETE | Runtime works; selection/registry incomplete | Complete registry |")
 1640|     lines.append("")
 1641|     lines.append("| Model | Loaded | Executed | Features OK | Outputs Healthy | Failure Mode | Consumer | Raw Status |")
 1642|     lines.append("|---|---|---|---|---|---|---|---|")
 1643|     for row in payload["execution_matrix"]:
 1644|         fm = row.get("Failure Mode", row.get("Status", ""))
 1645|         lines.append(
 1646|             f"| {row['Model']} | {row['Loaded']} | {row['Executed']} | {row['Features OK']} | "
 1647|             f"{row['Outputs Healthy']} | **`{fm}`** | {str(row['Consumer'])[:50]} | `{row['Status']}` |"
 1648|         )
 1649|     lines.append("")
 1650|     # Highlight the sole FAIL_OPEN if present
 1651|     fail_open = [row for row in payload["execution_matrix"] if row.get("Failure Mode") == "FAIL_OPEN"]
 1652|     if fail_open:
 1653|         lines.append(
 1654|             f"> **Danger path:** {', '.join(r['Model'] for r in fail_open)} — "
 1655|             "FAIL_OPEN (executed under invalid contract assumptions)."
 1656|         )
 1657|         lines.append("")
 1658|     lines.append("## 2. Bug Report (severity-ranked)")
 1659|     lines.append("")
 1660|     for i, b in enumerate(payload["bug_report"], 1):
 1661|         lines.append(f"### {i}. [{b['severity']}] `{b['code']}` — {b.get('model', '?')}")
 1662|         lines.append("")
 1663|         lines.append(b["message"])
 1664|         lines.append("")
 1665|         if b.get("evidence") is not None:
 1666|             ev = b["evidence"]
 1667|             if isinstance(ev, (dict, list)):
 1668|                 lines.append("```json")
 1669|                 lines.append(json.dumps(ev, indent=2, default=str)[:2000])
 1670|                 lines.append("```")
 1671|             else:
 1672|                 lines.append(f"Evidence: `{ev}`")
 1673|             lines.append("")
 1674|     lines.append("## 3. Misalignment Report")
 1675|     lines.append("")
 1676|     for m in payload["misalignment_report"]:
 1677|         lines.append(f"### {m['model']}")
 1678|         lines.append("")
 1679|         lines.append(m["summary"])
 1680|         lines.append("")
 1681|         if m.get("detail"):
 1682|             lines.append("```json")
 1683|             lines.append(json.dumps(m["detail"], indent=2, default=str)[:2500])
 1684|             lines.append("```")
 1685|             lines.append("")
 1686|     lines.append("## 4. Architecture Observations")
 1687|     lines.append("")
 1688|     for obs in payload["architecture_observations"]:
 1689|         lines.append(f"- {obs}")
 1690|     lines.append("")
 1691|     lines.append("## 5. Wiring Classification")
 1692|     lines.append("")
 1693|     lines.append("```json")
 1694|     lines.append(json.dumps(payload["wiring_classification"], indent=2))
 1695|     lines.append("```")
 1696|     lines.append("")
 1697|     lines.append("## 6. Cross-Model Comparison (Pearson on finite scores)")
 1698|     lines.append("")
 1699|     lines.append("```json")
 1700|     lines.append(json.dumps(payload["cross_model"], indent=2, default=str)[:4000])
 1701|     lines.append("```")
 1702|     lines.append("")
 1703|     lines.append("## 7. Per-Model Output Statistics")
 1704|     lines.append("")
 1705|     for r in payload["models"]:
 1706|         lines.append(f"### {r['model']} (`{r['status']}`)")
 1707|         lines.append("")
 1708|         lines.append(f"- kind: {r['kind']}")
 1709|         lines.append(f"- loaded/executed/features_ok/healthy: {r['loaded']}/{r['executed']}/{r['features_ok']}/{r['outputs_healthy']}")
 1710|         lines.append(f"- consumer: {r['consumer']}")
 1711|         lines.append("")
 1712|         lines.append("```json")
 1713|         lines.append(json.dumps(r.get("output_stats") or {}, indent=2, default=str)[:1500])
 1714|         lines.append("```")
 1715|         lines.append("")
 1716|     REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
 1717|     REPORT_MD.write_text("\n".join(lines), encoding="utf-8")
 1718|     print(f"Wrote {REPORT_MD}")
TRIVIAL (omitted, <= 4 lines): ModelReport.finalize_failure_mode, severity_rank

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


============================== PACKET D-0117 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0117 (tier D) - root scripts.analysis.implementation_model_validation_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_corpus -> build_features -> row_feature_dicts -> validate_crt -> _stats -> ModelReport.add_bug [i] -> validate_gaussian_heuristic
- Called from: scripts.analysis.implementation_model_validation_xauusd:validate_bitnet, scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_trained, scripts.analysis.implementation_model_validation_xauusd:validate_rr_fusion, scripts.analysis.implementation_model_validation_xauusd:validate_rr_polarity, scripts.analysis.implementation_model_validation_xauusd:validate_tradenet

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.implementation_model_validation_xauusd:main  (scripts/analysis/implementation_model_validation_xauusd.py:1721-1845)
 1721| def main() -> int:
 1722|     from config_layer.production_config import get_active_version
 1723| 
 1724|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
 1725|     print(f"=== Implementation Model Validation XAUUSD @ {ts} ===")
 1726|     print(f"ACTIVE_VERSION={get_active_version()}")
 1727| 
 1728|     df, corpus_meta = load_corpus()
 1729|     print(f"Corpus OK: {corpus_meta['rows']} rows pin_match={corpus_meta['pin_match']}")
 1730| 
 1731|     enriched, vectors, feat_info = build_features(df)
 1732|     print(f"Features: shape={vectors.shape} schema={feat_info['schema_version_runtime']} dim={feat_info['canonical_feature_dim']}")
 1733|     records = row_feature_dicts(enriched)
 1734|     print(f"Feature dicts: {len(records)}")
 1735| 
 1736|     reports: List[ModelReport] = []
 1737|     series: Dict[str, np.ndarray] = {}
 1738| 
 1739|     print("--- CRT (rule-based baseline) ---")
 1740|     series["CRT_state"] = validate_crt(enriched, reports)
 1741| 
 1742|     print("--- Gaussian heuristic (live) ---")
 1743|     series["Gaussian_heuristic"] = validate_gaussian_heuristic(records, reports)
 1744| 
 1745|     print("--- Gaussian trained NB ---")
 1746|     series["Gaussian_trained"] = validate_gaussian_trained(records, reports)
 1747| 
 1748|     print("--- ZoneGate ---")
 1749|     series["ZoneGate"] = validate_zone_gate(records, reports)
 1750| 
 1751|     print("--- RR polarity ---")
 1752|     series["RR_polarity"] = validate_rr_polarity(records, reports)
 1753| 
 1754|     print("--- RR Fusion ---")
 1755|     series["RR_Fusion"] = validate_rr_fusion(records, reports)
 1756| 
 1757|     print("--- TradeNet ---")
 1758|     series["TradeNet"] = validate_tradenet(records, reports)
 1759| 
 1760|     print("--- BitNet ---")
 1761|     series["BitNet"] = validate_bitnet(records, reports)
 1762| 
 1763|     for r in reports:
 1764|         r.finalize_failure_mode()
 1765|     matrix = build_execution_matrix(reports)
 1766|     all_bugs = []
 1767|     for r in reports:
 1768|         for b in r.bugs:
 1769|             all_bugs.append({**b, "model": r.model})
 1770|     all_bugs = severity_rank(all_bugs)
 1771| 
 1772|     misalign = []
 1773|     for r in reports:
 1774|         if not r.features_ok or r.feature_alignment:
 1775|             misalign.append({
 1776|                 "model": r.model,
 1777|                 "summary": (
 1778|                     "Feature alignment FAILED" if not r.features_ok
 1779|                     else "Feature alignment noted (see detail)"
 1780|                 ),
 1781|                 "detail": r.feature_alignment,
 1782|             })
 1783| 
 1784|     arch = [
 1785|         "Runtime feature schema is v4.0 (39-dim): macd_hist split + wick_size→candle_range. "
 1786|         "All 38-dim trained artifacts (ZoneGate, RR fusion, Gaussian NB) predate this migration.",
 1787|         "Live Gaussian path is heuristic 3-feature kernel with mu/σ defaults — trained registry "
 1788|         "checkpoints are selected for BNB/ETH only and are not consumed when removed_selector=heuristic (F-060).",
 1789|         "ZoneGate is documented selected_and_enabled, but load-time ZoneFeatureOrderError now blocks "
 1790|         "EngineRunner construction under v4 — production hard-gate is currently unstartable without remap.",
 1791|         "RR fusion checkpoint loads and scores, but engine_runner.rr_fusion.enabled=false (F-038); "
 1792|         "confidence gate saturates bypass (F-044); index truncation under v4 is a new misalignment class.",
 1793|         "TradeNet is orphaned (F-005) — registry has an active ETH checkpoint but no spine consumer.",
 1794|         "BitNet registry is empty {}; use_bitnet=false — dual schema (legacy 6 vs export 35) remains.",
 1795|         "CandleCommitment polarity vs DecisionEngine rr_threshold=1.5 is a structural consumer mismatch (F-048).",
 1796|         "CRT remains the only fully reachable, schema-independent decision generator on the spine.",
 1797|     ]
 1798| 
 1799|     payload = {
 1800|         "meta": {
 1801|             "timestamp": ts,
 1802|             "active_version": get_active_version(),
 1803|             "purpose": "implementation_validation",
 1804|             "not": ["profitability", "optimisation", "promotion", "retrain"],
 1805|         },
 1806|         "corpus": corpus_meta,
 1807|         "features": {**feat_info, "n_rows_after_finalize": len(enriched)},
 1808|         "failure_mode_taxonomy": FAILURE_MODE_MEANING,
 1809|         "execution_matrix": matrix,
 1810|         "bug_report": all_bugs,
 1811|         "misalignment_report": misalign,
 1812|         "architecture_observations": arch,
 1813|         "wiring_classification": classify_wiring(reports),
 1814|         "cross_model": cross_model_comparison(series),
 1815|         "models": [asdict(r) for r in reports],
 1816|         "failure_mode_summary": {
 1817|             r.model: r.failure_mode for r in reports
 1818|         },
 1819|     }
 1820| 
 1821|     OUT_DIR.mkdir(parents=True, exist_ok=True)
 1822|     out_ts = OUT_DIR / f"xauusd_model_validation_{ts}.json"
 1823|     out_latest = OUT_DIR / "xauusd_model_validation_LATEST.json"
 1824|     text = json.dumps(payload, indent=2, default=str)
 1825|     out_ts.write_text(text, encoding="utf-8")
 1826|     out_latest.write_text(text, encoding="utf-8")
 1827|     print(f"Wrote {out_ts}")
 1828|     print(f"Wrote {out_latest}")
 1829| 
 1830|     write_markdown(payload)
 1831| 
 1832|     # Console matrix
 1833|     print("\n=== EXECUTION MATRIX ===")
 1834|     print(f"{'Model':28} {'Load':5} {'Exec':5} {'Feat':5} {'Hlth':5} {'FailureMode':22} {'RawStatus'}")
 1835|     for row in matrix:
 1836|         print(
 1837|             f"{row['Model']:28} {str(row['Loaded']):5} {str(row['Executed']):5} "
 1838|             f"{str(row['Features OK']):5} {str(row['Outputs Healthy']):5} "
 1839|             f"{str(row.get('Failure Mode','')):22} {row['Status']}"
 1840|         )
 1841|     print(f"\nBugs: {len(all_bugs)} "
 1842|           f"(Critical={sum(1 for b in all_bugs if b['severity']=='Critical')}, "
 1843|           f"High={sum(1 for b in all_bugs if b['severity']=='High')}, "
 1844|           f"Medium={sum(1 for b in all_bugs if b['severity']=='Medium')})")
 1845|     return 0

### scripts.analysis.implementation_model_validation_xauusd:load_corpus  (scripts/analysis/implementation_model_validation_xauusd.py:217-241)
  217| def load_corpus() -> Tuple[pd.DataFrame, dict]:
  218|     from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path, PHASE1_STATUS
  219| 
  220|     path = guard_xauusd_csv_path(CORPUS_REL, INSTRUMENT)
  221|     path = Path(path)
  222|     digest = _sha256_file(path)
  223|     meta = {
  224|         "path": str(path).replace("\\", "/"),
  225|         "sha256": digest,
  226|         "pin_match": digest == CORPUS_PIN,
  227|         "phase1_status": PHASE1_STATUS,
  228|         "expected_rows": CORPUS_ROWS,
  229|     }
  230|     if digest != CORPUS_PIN:
  231|         raise RuntimeError(
  232|             f"Frozen corpus pin mismatch: got {digest}, expected {CORPUS_PIN}"
  233|         )
  234|     df = pd.read_csv(path)
  235|     meta["rows"] = len(df)
  236|     meta["cols"] = list(df.columns)
  237|     meta["ts_start"] = str(df.iloc[0]["timestamp"]) if len(df) else None
  238|     meta["ts_end"] = str(df.iloc[-1]["timestamp"]) if len(df) else None
  239|     if len(df) != CORPUS_ROWS:
  240|         meta["row_warning"] = f"expected {CORPUS_ROWS}, got {len(df)}"
  241|     return df, meta

### scripts.analysis.implementation_model_validation_xauusd:build_features  (scripts/analysis/implementation_model_validation_xauusd.py:244-282)
  244| def build_features(df: pd.DataFrame) -> Tuple[pd.DataFrame, np.ndarray, dict]:
  245|     from features.feature_pipeline import FeaturePipeline
  246|     from features.feature_schema import (
  247|         CANONICAL_FEATURES,
  248|         CANONICAL_FEATURE_DIM,
  249|         CANONICAL_FEATURE_ORDER,
  250|         FEATURE_ORDER_HASH,
  251|         SCHEMA_HASH,
  252|         SCHEMA_V3_ALIASES,
  253|         SCHEMA_V3_FEATURE_DIM,
  254|     )
  255| 
  256|     pipe = FeaturePipeline(df)
  257|     enriched, vectors = pipe.run()
  258|     info = {
  259|         "schema_version_runtime": "v4.0",
  260|         "canonical_feature_dim": CANONICAL_FEATURE_DIM,
  261|         "canonical_feature_order": list(CANONICAL_FEATURE_ORDER),
  262|         "feature_order_hash": FEATURE_ORDER_HASH,
  263|         "schema_hash": SCHEMA_HASH,
  264|         "schema_v3_aliases": dict(SCHEMA_V3_ALIASES),
  265|         "schema_v3_feature_dim": SCHEMA_V3_FEATURE_DIM,
  266|         "vector_shape": list(vectors.shape),
  267|         "vector_dtype": str(vectors.dtype),
  268|         "n_rows_after_finalize": len(enriched),
  269|         "nan_counts": {
  270|             k: int(enriched[k].isna().sum())
  271|             for k in CANONICAL_FEATURE_ORDER
  272|             if k in enriched.columns
  273|         },
  274|         "missing_canonical_cols": [
  275|             k for k in CANONICAL_FEATURE_ORDER if k not in enriched.columns
  276|         ],
  277|         "extra_note": (
  278|             "SCHEMA v4.0: macd_hist→(macd_hist_raw,macd_hist_z); "
  279|             "wick_size→candle_range; session domain 0..4"
  280|         ),
  281|     }
  282|     return enriched, vectors, info

### scripts.analysis.implementation_model_validation_xauusd:row_feature_dicts  (scripts/analysis/implementation_model_validation_xauusd.py:285-291)
  285| def row_feature_dicts(enriched: pd.DataFrame) -> List[dict]:
  286|     from features.feature_schema import CANONICAL_FEATURE_ORDER
  287| 
  288|     cols = [c for c in CANONICAL_FEATURE_ORDER if c in enriched.columns]
  289|     # vectorized → list of dicts (memory heavy but OK at 47k×39)
  290|     records = enriched[cols].to_dict(orient="records")
  291|     return records

### scripts.analysis.implementation_model_validation_xauusd:validate_crt  (scripts/analysis/implementation_model_validation_xauusd.py:328-473)
  328| def validate_crt(enriched: pd.DataFrame, reports: List[ModelReport]) -> np.ndarray:
  329|     """Rule-based CRT baseline. Returns numeric state-id series for correlation."""
  330|     from config_layer.crt_engine_v2 import CRTEngine
  331|     from config_layer.state_identity import CRTState
  332|     from runtime.backtest_v2 import (
  333|         BacktestConfig,
  334|         CandleLoader,
  335|         HTFBuilder,
  336|         load_prod_config_from_registry,
  337|     )
  338|     from config_layer.production_config import PROD_VERSION
  339|     from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
  340| 
  341|     r = ModelReport(model="CRT", kind="rule_based")
  342|     r.consumer = "spine_primary (deterministic state machine → TRADE_OPENED)"
  343|     r.wiring = {
  344|         "documented_intent": "rule-based market structure SM; NOT a trained model",
  345|         "runtime_enabled": True,
  346|         "active_models_status": "active",
  347|         "file": "src/config_layer/crt_engine_v2.py",
  348|     }
  349|     r.feature_alignment = {
  350|         "note": "CRT consumes OHLCV + ATR/EMA via internal SM; not the 39-dim vector",
  351|         "features_ok": True,
  352|     }
  353|     r.features_ok = True
  354| 
  355|     # Align length to enriched feature rows (finalize may drop warmup edges)
  356|     n_feat = len(enriched)
  357|     state_ids = np.full(n_feat, -1, dtype=np.int16)
  358|     scores = np.full(n_feat, np.nan, dtype=np.float64)
  359|     exceptions = 0
  360|     event_counts: Counter = Counter()
  361|     trade_opened = 0
  362|     state_name_counts: Counter = Counter()
  363| 
  364|     try:
  365|         crt_cfg = load_prod_config_from_registry(PROD_VERSION, INSTRUMENT)
  366|         bt_cfg = BacktestConfig.from_prod_config(instrument=INSTRUMENT, crt_config=crt_cfg, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  367|         engine = CRTEngine.from_production(crt_cfg)
  368|         r.loaded = True
  369|         r.load_detail = {
  370|             "engine": "CRTEngine",
  371|             "config_version": PROD_VERSION,
  372|             "instrument": INSTRUMENT,
  373|             "n_states": len(CRTState),
  374|             "warmup_candles": getattr(bt_cfg, "warmup_candles", None),
  375|             "htf_candles_per_range": getattr(bt_cfg, "htf_candles_per_range", None),
  376|         }
  377| 
  378|         csv_path = str(guard_xauusd_csv_path(CORPUS_REL, INSTRUMENT))
  379|         loader = CandleLoader(csv_path, INSTRUMENT)
  380|         htf = HTFBuilder(int(getattr(bt_cfg, "htf_candles_per_range", 16) or 16), INSTRUMENT)
  381| 
  382|         n_streamed = 0
  383|         n_exec = 0
  384|         warmup_done = False
  385|         initialised = False
  386|         warmup_n = int(getattr(bt_cfg, "warmup_candles", 64) or 64)
  387| 
  388|         from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  389|         _bar_frame = BarFeatureFrame.from_csv(str(loader.filepath))
  390|         for candle in loader.stream():
  391|             n_streamed += 1
  392|             htf.push(candle)
  393| 
  394|             if not warmup_done:
  395|                 if n_streamed < warmup_n:
  396|                     continue
  397|                 warmup_done = True
  398| 
  399|             if not initialised:
  400|                 seeds = htf.seed_candles()
  401|                 if seeds:
  402|                     try:
  403|                         engine.initialise_range(seeds, htf.current_htf_id, "UNKNOWN")
  404|                         initialised = True
  405|                     except Exception as e:
  406|                         r.notes.append(f"initialise_range: {type(e).__name__}: {e}")
  407|                         # still try process_candle path
  408|                         initialised = True
  409|                 else:
  410|                     continue
  411| 
  412|             try:
  413|                 out = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  414|                 n_exec += 1
  415|                 st = getattr(engine.state, "current_state", None)
  416|                 idx = min(n_exec - 1, n_feat - 1)
  417|                 if st is not None:
  418|                     if hasattr(st, "value"):
  419|                         state_ids[idx] = int(st.value)
  420|                     state_name_counts[str(getattr(st, "name", st))] += 1
  421|                 if isinstance(out, dict):
  422|                     event = (
  423|                         out.get("event")
  424|                         or out.get("event_type")
  425|                         or out.get("status")
  426|                         or out.get("action")
  427|                     )
  428|                     if event:
  429|                         event_counts[str(event)] += 1
  430|                     if "TRADE_OPENED" in str(event).upper() or out.get("trade_opened"):
  431|                         trade_opened += 1
  432|                     sc = out.get("score") or out.get("confidence") or out.get("final_score")
  433|                     if sc is not None:
  434|                         try:
  435|                             scores[idx] = float(sc)
  436|                         except (TypeError, ValueError):
  437|                             pass
  438|             except Exception:
  439|                 exceptions += 1
  440|                 if exceptions <= 5:
  441|                     r.notes.append(f"crt_exception[{n_streamed}]: {traceback.format_exc(limit=2)}")
  442| 
  443|         r.executed = n_exec > 0
  444|         r.runtime = {
  445|             "n_candles_streamed": n_streamed,
  446|             "n_processed": n_exec,
  447|             "warmup_candles": warmup_n,
  448|             "initialised": initialised,
  449|             "exceptions": exceptions,
  450|             "event_counts": dict(event_counts.most_common(40)),
  451|             "state_name_counts": dict(state_name_counts.most_common(20)),
  452|             "trade_opened_proxy_count": trade_opened,
  453|             "final_state": str(getattr(getattr(engine, "state", None), "current_state", None)),
  454|         }
  455|         valid_states = state_ids[state_ids >= 0]
  456|         r.output_stats = {
  457|             "state_id": _stats(state_ids.astype(np.float64)),
  458|             "state_distribution": dict(state_name_counts),
  459|             "score_if_any": _stats(scores),
  460|             "n_valid_state_samples": int(valid_states.size),
  461|         }
  462|         r.outputs_healthy = exceptions == 0 and n_exec > 0
  463|         r.status = "OK" if r.outputs_healthy else "DEGRADED"
  464|         if exceptions:
  465|             r.add_bug("High", "CRT_EXCEPTIONS", f"{exceptions} process_candle exceptions", exceptions)
  466|     except Exception as e:
  467|         r.loaded = False
  468|         r.status = "LOAD_FAIL"
  469|         r.load_detail = {"error": f"{type(e).__name__}: {e}"}
  470|         r.add_bug("Critical", "CRT_LOAD_FAIL", str(e), traceback.format_exc(limit=5))
  471| 
  472|     reports.append(r)
  473|     return state_ids.astype(np.float64)

### scripts.analysis.implementation_model_validation_xauusd:_stats  (scripts/analysis/implementation_model_validation_xauusd.py:54-86)
   54| def _stats(arr: np.ndarray) -> dict:
   55|     a = np.asarray(arr, dtype=np.float64)
   56|     a = a[np.isfinite(a)]
   57|     if a.size == 0:
   58|         return {
   59|             "n": 0, "mean": None, "std": None, "min": None, "max": None,
   60|             "p01": None, "p50": None, "p99": None,
   61|             "n_nan_or_inf": int(np.size(arr) - a.size) if hasattr(arr, "__len__") else 0,
   62|             "n_unique": 0, "is_constant": True, "is_saturated_near_bound": False,
   63|         }
   64|     mn, mx = float(a.min()), float(a.max())
   65|     # saturation near [0,1] bounds
   66|     sat = False
   67|     if mx <= 1.0 + 1e-9 and mn >= -1e-9:
   68|         frac_hi = float((a >= 0.99).mean())
   69|         frac_lo = float((a <= 0.01).mean())
   70|         sat = frac_hi > 0.90 or frac_lo > 0.90
   71|     return {
   72|         "n": int(a.size),
   73|         "mean": float(a.mean()),
   74|         "std": float(a.std()),
   75|         "min": mn,
   76|         "max": mx,
   77|         "p01": float(np.percentile(a, 1)),
   78|         "p50": float(np.percentile(a, 50)),
   79|         "p99": float(np.percentile(a, 99)),
   80|         "n_nan_or_inf": int(np.size(arr) - a.size) if np.size(arr) != a.size else 0,
   81|         "n_unique": int(np.unique(np.round(a, 6)).size),
   82|         "is_constant": bool(a.std() < 1e-12),
   83|         "is_saturated_near_bound": sat,
   84|         "frac_ge_0_99": float((a >= 0.99).mean()) if mx <= 1.0 + 1e-6 else None,
   85|         "frac_le_0_01": float((a <= 0.01).mean()) if mn >= -1e-6 else None,
   86|     }

### scripts.analysis.implementation_model_validation_xauusd:ModelReport.add_bug  (scripts/analysis/implementation_model_validation_xauusd.py:205-211)
  205|     def add_bug(self, severity: str, code: str, msg: str, evidence: Any = None) -> None:
  206|         self.bugs.append({
  207|             "severity": severity,
  208|             "code": code,
  209|             "message": msg,
  210|             "evidence": evidence,
  211|         })

### scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_heuristic  (scripts/analysis/implementation_model_validation_xauusd.py:476-574)
  476| def validate_gaussian_heuristic(
  477|     records: List[dict], reports: List[ModelReport]
  478| ) -> np.ndarray:
  479|     from engines.ema_momentum_kernel import EmaMomentumKernel, GaussianRegistry
  480|     from features.feature_schema import CANONICAL_FEATURE_ORDER
  481| 
  482|     r = ModelReport(model="Gaussian_heuristic_live", kind="heuristic")
  483|     r.consumer = "fusion slot 'gaussian' (EngineRunner; removed_selector=heuristic)"
  484|     r.wiring = {
  485|         "documented_intent": "probability-of-success match via trained NB",
  486|         "runtime_truth": "3-feature heuristic kernel; trained checkpoint NOT used (F-060)",
  487|         "runtime_enabled": True,
  488|         "active_models_status": "active / enabled_without_checkpoint",
  489|         "config": "engine_runner.removed_selector=heuristic",
  490|     }
  491| 
  492|     scores = np.full(len(records), np.nan)
  493|     try:
  494|         eng = EmaMomentumKernel({"instrument": INSTRUMENT}, instrument=INSTRUMENT, preload_registry=True)
  495|         r.loaded = True
  496|         reg_detail = {
  497|             "registry_path": "models/gaussian_registry.json",
  498|             "instrument": INSTRUMENT,
  499|             "loaded_version": eng._loaded_version,
  500|             "mu": eng.mu,
  501|             "sigma": eng.sigma,
  502|             "uses_trained_mu_sigma": False,
  503|         }
  504|         # XAUUSD has no active registry entry — expect defaults
  505|         try:
  506|             gr = GaussianRegistry(instrument=INSTRUMENT).load()
  507|             reg_detail["registry_active_version"] = gr.active_version
  508|             reg_detail["registry_mu"] = gr.mu
  509|             reg_detail["registry_sigma"] = gr.sigma
  510|             reg_detail["registry_feature_schema"] = getattr(gr, "feature_schema", None) or []
  511|         except Exception as e:
  512|             reg_detail["registry_load_error"] = f"{type(e).__name__}: {e}"
  513|             r.add_bug(
  514|                 "High",
  515|                 "GAUSSIAN_NO_XAUUSD_REGISTRY",
  516|                 "No active Gaussian registry entry for XAUUSD; heuristic falls back to mu=0,sigma=1 defaults",
  517|                 str(e),
  518|             )
  519|         r.load_detail = reg_detail
  520| 
  521|         # Feature contract: only 3 features used; trained schema ignored
  522|         used = ["ema_fast", "ema_slow", "momentum_score"]
  523|         r.feature_alignment = align_report(used, list(CANONICAL_FEATURE_ORDER))
  524|         r.feature_alignment["actual_consumed"] = used
  525|         r.feature_alignment["trained_checkpoint_features_used"] = False
  526|         r.features_ok = all(u in CANONICAL_FEATURE_ORDER for u in used)
  527| 
  528|         exceptions = 0
  529|         reasons: Counter = Counter()
  530|         for i, feat in enumerate(records):
  531|             try:
  532|                 out = eng.compute(feat, candle_idx=i)
  533|                 scores[i] = float(out.get("score", float("nan")))
  534|                 reasons[str(out.get("reason", ""))] += 1
  535|             except Exception as e:
  536|                 exceptions += 1
  537|                 if exceptions <= 3:
  538|                     r.notes.append(f"gauss_h[{i}]: {type(e).__name__}: {e}")
  539| 
  540|         r.executed = True
  541|         r.runtime = {
  542|             "exceptions": exceptions,
  543|             "reason_counts": dict(reasons.most_common(10)),
  544|             "n": len(records),
  545|         }
  546|         r.output_stats = _stats(scores)
  547|         const = r.output_stats.get("is_constant")
  548|         sat = r.output_stats.get("is_saturated_near_bound")
  549|         # F-060 class: near-constant ~0.88
  550|         if const or (r.output_stats.get("std") is not None and r.output_stats["std"] < 0.02):
  551|             r.add_bug(
  552|                 "High",
  553|                 "GAUSSIAN_NEAR_CONSTANT",
  554|                 "Heuristic gaussian outputs near-constant / low-variance (F-060 class)",
  555|                 r.output_stats,
  556|             )
  557|         if abs(eng.mu) < 1e-12 and abs(eng.sigma - 1.0) < 1e-12:
  558|             r.add_bug(
  559|                 "Critical",
  560|                 "GAUSSIAN_DEFAULT_MU_SIGMA",
  561|                 "Live gaussian uses unparameterized defaults mu=0,sigma=1; trained checkpoint parameters never reach score",
  562|                 {"mu": eng.mu, "sigma": eng.sigma, "version": eng._loaded_version},
  563|             )
  564|         r.outputs_healthy = exceptions == 0 and not const
  565|         r.status = "EXECUTED_DEGRADED" if (const or sat or exceptions) else "OK"
  566|         if not r.features_ok:
  567|             r.status = "FEATURE_MISALIGN"
  568|     except Exception as e:
  569|         r.status = "LOAD_FAIL"
  570|         r.load_detail = {"error": f"{type(e).__name__}: {e}"}
  571|         r.add_bug("Critical", "GAUSSIAN_H_LOAD_FAIL", str(e), traceback.format_exc(limit=4))
  572| 
  573|     reports.append(r)
  574|     return scores
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- scripts.analysis.implementation_model_validation_xauusd:validate_gaussian_trained  scripts/analysis/implementation_model_validation_xauusd.py:577  `def validate_gaussian_trained(`  - Force-load selected trained Gaussian NB checkpoints (not the live path).
- scripts.analysis.implementation_model_validation_xauusd:validate_zone_gate  scripts/analysis/implementation_model_validation_xauusd.py:754  `def validate_zone_gate(records: List[dict], reports: List[ModelReport]) -> np.ndarray:`  - Validate the LIVE ZoneGate path (v4 remapped artifact), not the retired v3 file.
- scripts.analysis.implementation_model_validation_xauusd:validate_rr_polarity  scripts/analysis/implementation_model_validation_xauusd.py:988  `def validate_rr_polarity(records: List[dict], reports: List[ModelReport]) -> np.ndarray:`
- scripts.analysis.implementation_model_validation_xauusd:validate_rr_fusion  scripts/analysis/implementation_model_validation_xauusd.py:1038  `def validate_rr_fusion(records: List[dict], reports: List[ModelReport]) -> np.ndarray:`
- scripts.analysis.implementation_model_validation_xauusd:validate_tradenet  scripts/analysis/implementation_model_validation_xauusd.py:1225  `def validate_tradenet(records: List[dict], reports: List[ModelReport]) -> np.ndarray:`
- scripts.analysis.implementation_model_validation_xauusd:validate_bitnet  scripts/analysis/implementation_model_validation_xauusd.py:1401  `def validate_bitnet(records: List[dict], reports: List[ModelReport]) -> np.ndarray:`
- scripts.analysis.implementation_model_validation_xauusd:build_execution_matrix  scripts/analysis/implementation_model_validation_xauusd.py:1593  `def build_execution_matrix(reports: List[ModelReport]) -> List[dict]:`
- scripts.analysis.implementation_model_validation_xauusd:severity_rank  scripts/analysis/implementation_model_validation_xauusd.py:1611  `def severity_rank(bugs: List[dict]) -> List[dict]:`
- scripts.analysis.implementation_model_validation_xauusd:classify_wiring  scripts/analysis/implementation_model_validation_xauusd.py:1574  `def classify_wiring(reports: List[ModelReport]) -> dict:`
- scripts.analysis.implementation_model_validation_xauusd:cross_model_comparison  scripts/analysis/implementation_model_validation_xauusd.py:1543  `def cross_model_comparison(series: Dict[str, np.ndarray]) -> dict:`
- scripts.analysis.implementation_model_validation_xauusd:write_markdown  scripts/analysis/implementation_model_validation_xauusd.py:1616  `def write_markdown(payload: dict) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.stream[2]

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


============================== PACKET D-0119 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0119 (tier D) - root scripts.analysis.layer_trace.h2_engine_runner_failsoft:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _shim_get_prod_section
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.layer_trace.h2_engine_runner_failsoft:main  (scripts/analysis/layer_trace/h2_engine_runner_failsoft.py:75-143)
   75| def main() -> int:
   76|     ap = argparse.ArgumentParser(description=__doc__)
   77|     ap.add_argument("--csv", default=str(REPO_ROOT / "data" / "mt5" / "XAUUSD_M15.csv"))
   78|     ap.add_argument("--instrument", default="XAUUSD")
   79|     ap.add_argument("--output", default="results")
   80|     args = ap.parse_args()
   81| 
   82|     if not Path(args.csv).exists():
   83|         print(f"H2: ABORT — corpus not found at {args.csv}", file=sys.stderr)
   84|         return 2
   85| 
   86|     import config_layer.production_config as prod_cfg
   87| 
   88|     real_get_prod_section = _shim_get_prod_section()
   89|     out_dir = REPO_ROOT / "results" / "layer_trace_h2"
   90|     out_dir.mkdir(parents=True, exist_ok=True)
   91|     trace_path = out_dir / f"{args.instrument}_layer_trace.jsonl"
   92|     if trace_path.exists():
   93|         trace_path.unlink()  # fresh run — this script's own scratch output only
   94| 
   95|     try:
   96|         import runtime.backtest_v2 as bt2
   97| 
   98|         argv_backup = sys.argv[:]
   99|         sys.argv = ["backtest_v2.py", "--csv", args.csv, "--instrument", args.instrument, "--output", args.output]
  100|         try:
  101|             bt2.main()
  102|         finally:
  103|             sys.argv = argv_backup
  104|     finally:
  105|         prod_cfg.get_prod_section = real_get_prod_section  # never leave the shim installed
  106| 
  107|     if not trace_path.exists():
  108|         print(f"H2: INCONCLUSIVE — no layer_trace output at {trace_path} (emitter did not construct)", file=sys.stderr)
  109|         return 3
  110| 
  111|     rows = [json.loads(l) for l in trace_path.read_text(encoding="utf-8").splitlines()]
  112|     l5_status_counts = Counter(r["status"] for r in rows if r["layer"] == "L5")
  113|     exception_rows = [r for r in rows if r["layer"] == "L5" and r["status"] == "EXCEPTION"]
  114|     trace_ids_with_trade = {r["trace_id"] for r in rows if r["layer"] == "L8"}
  115| 
  116|     exceptions_that_let_a_trade_through = [
  117|         r for r in exception_rows if r["trace_id"] in trace_ids_with_trade
  118|     ]
  119| 
  120|     verdict = {
  121|         "hypothesis": "H2",
  122|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
  123|         "instrument": args.instrument,
  124|         "trace_path": str(trace_path),
  125|         "total_l5_rows": sum(l5_status_counts.values()),
  126|         "l5_status_counts": dict(l5_status_counts),
  127|         "exception_count": len(exception_rows),
  128|         "exceptions_that_coincide_with_a_trade": len(exceptions_that_let_a_trade_through),
  129|         "sample_exception_notes": [r["note"] for r in exception_rows[:10]],
  130|         "result": (
  131|             "CONFIRMED_FAILSOFT_OBSERVED" if exception_rows else
  132|             "FALSIFIED_NO_EXCEPTIONS_ON_THIS_CORPUS"
  133|         ),
  134|     }
  135| 
  136|     out_path = REPO_ROOT / "results" / f"h2_engine_runner_failsoft_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
  137|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
  138| 
  139|     print(f"H2 result: {verdict['result']}")
  140|     print(f"  L5 status counts: {dict(l5_status_counts)}")
  141|     print(f"  EXCEPTION rows: {len(exception_rows)} (of which {len(exceptions_that_let_a_trade_through)} coincide with a trade opening on the same bar)")
  142|     print(f"  -> {out_path}")
  143|     return 0

### scripts.analysis.layer_trace.h2_engine_runner_failsoft:_shim_get_prod_section  (scripts/analysis/layer_trace/h2_engine_runner_failsoft.py:59-72)
   59| def _shim_get_prod_section():
   60|     """Monkeypatch ONLY the `layer_trace` key; every other section goes through the real,
   61|     unmodified loader — this script must not change any other config-driven behaviour."""
   62|     import config_layer.production_config as prod_cfg
   63| 
   64|     real = prod_cfg.get_prod_section
   65| 
   66|     def _patched(name, version=None):
   67|         if name == "layer_trace":
   68|             return dict(_LAYER_TRACE_SECTION)
   69|         return real(name, version=version)
   70| 
   71|     prod_cfg.get_prod_section = _patched
   72|     return real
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


EPIC-86 TIER D batch 82 (wave D3): 12 flows, ~1395 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0274 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0274 (tier D) - root scripts.governance.behavioral_constant_authority_trace:_jsonable
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _jsonable -> _ConstantCollector.visit_ClassDef [i] -> _ConstantCollector.visit_FunctionDef [i] -> _ConstantCollector.visit_Assign [i] -> _ConstantCollector.visit_AnnAssign [i] -> _ConstantCollector._add -> _rel -> _ConstantCollector._scope
- Called from: scripts.governance.behavioral_constant_authority_trace:_ConstantCollector.visit_Constant, scripts.governance.behavioral_constant_authority_trace:scan

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.behavioral_constant_authority_trace:_jsonable  (scripts/governance/behavioral_constant_authority_trace.py:155-162)
  155| def _jsonable(v: Any) -> Any:
  156|     if isinstance(v, (str, int, float, bool)) or v is None:
  157|         return v
  158|     if isinstance(v, (list, tuple)):
  159|         return [_jsonable(x) for x in v]
  160|     if isinstance(v, dict):
  161|         return {str(k): _jsonable(val) for k, val in v.items()}
  162|     return repr(v)

### scripts.governance.behavioral_constant_authority_trace:_ConstantCollector.visit_FunctionDef  (scripts/governance/behavioral_constant_authority_trace.py:230-249)
  230|     def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
  231|         self.func_stack.append(node.name)
  232|         defaults = list(node.args.defaults)
  233|         args = list(node.args.args)
  234|         for i, d in enumerate(defaults):
  235|             if isinstance(d, ast.Constant) and isinstance(d.value, (int, float)):
  236|                 arg_i = len(args) - len(defaults) + i
  237|                 aname = args[arg_i].arg if 0 <= arg_i < len(args) else f"default_{i}"
  238|                 self._add(value=d.value, node=d, name=f"arg_default:{aname}", context="function_default")
  239|             elif isinstance(d, (ast.Tuple, ast.List)):
  240|                 for j, elt in enumerate(d.elts):
  241|                     if isinstance(elt, ast.Constant) and isinstance(elt.value, (int, float)):
  242|                         self._add(
  243|                             value=elt.value,
  244|                             node=elt,
  245|                             name=f"arg_default_container[{j}]",
  246|                             context="function_default_container",
  247|                         )
  248|         self.generic_visit(node)
  249|         self.func_stack.pop()

### scripts.governance.behavioral_constant_authority_trace:_ConstantCollector.visit_Assign  (scripts/governance/behavioral_constant_authority_trace.py:253-264)
  253|     def visit_Assign(self, node: ast.Assign) -> None:
  254|         if isinstance(node.value, ast.Constant) and isinstance(node.value.value, (int, float)):
  255|             for t in node.targets:
  256|                 if isinstance(t, ast.Name):
  257|                     self._add(value=node.value.value, node=node.value, name=t.id, context="assign_name")
  258|                 elif isinstance(t, ast.Attribute):
  259|                     self._add(value=node.value.value, node=node.value, name=t.attr, context="assign_attr")
  260|         if isinstance(node.value, (ast.Tuple, ast.List)):
  261|             for i, elt in enumerate(node.value.elts):
  262|                 if isinstance(elt, ast.Constant) and isinstance(elt.value, (int, float)):
  263|                     self._add(value=elt.value, node=elt, name=f"container[{i}]", context="container_literal")
  264|         self.generic_visit(node)

### scripts.governance.behavioral_constant_authority_trace:_ConstantCollector.visit_AnnAssign  (scripts/governance/behavioral_constant_authority_trace.py:266-280)
  266|     def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
  267|         if node.value is not None and isinstance(node.value, ast.Constant):
  268|             if isinstance(node.value.value, (int, float)):
  269|                 name = ""
  270|                 if isinstance(node.target, ast.Name):
  271|                     name = node.target.id
  272|                 elif isinstance(node.target, ast.Attribute):
  273|                     name = node.target.attr
  274|                 self._add(
  275|                     value=node.value.value,
  276|                     node=node.value,
  277|                     name=name or "ann_assign",
  278|                     context="ann_assign_default",
  279|                 )
  280|         self.generic_visit(node)

### scripts.governance.behavioral_constant_authority_trace:_ConstantCollector._add  (scripts/governance/behavioral_constant_authority_trace.py:203-223)
  203|     def _add(self, *, value: Any, node: ast.AST, name: str, context: str) -> None:
  204|         if not isinstance(value, (int, float)) or isinstance(value, bool):
  205|             return
  206|         line = getattr(node, "lineno", None) or 0
  207|         key = (line, repr(value), name)
  208|         if key in self._seen:
  209|             return
  210|         self._seen.add(key)
  211|         src_line = self.lines[line - 1].strip() if line and line <= len(self.lines) else ""
  212|         self.candidates.append(
  213|             {
  214|                 "literal_or_constant_name": name,
  215|                 "value": value,
  216|                 "value_type": type(value).__name__,
  217|                 "file": _rel(self.file_path),
  218|                 "line": line,
  219|                 "function_or_scope": self._scope(),
  220|                 "AST_context": context,
  221|                 "source_line_text": src_line[:220],
  222|             }
  223|         )
TRIVIAL (omitted, <= 4 lines): _ConstantCollector.visit_ClassDef, _rel, _ConstantCollector._scope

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


============================== PACKET D-0276 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0276 (tier D) - root scripts.governance.behavioral_constant_authority_trace:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _deep_traces -> _attach_traces [i] -> _surfaces [i] -> _adjudicate_one [i] -> _how_has_key -> _recertify_plans [i] -> _global_matches [i] -> _semantic_relationships [i]
- Called from: scripts.governance.behavioral_constant_authority_trace:scan

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.behavioral_constant_authority_trace:_deep_traces  (scripts/governance/behavioral_constant_authority_trace.py:517-684)
  517| def _deep_traces() -> list[dict[str, Any]]:
  518|     return [
  519|         {
  520|             "trace_id": "RT-001",
  521|             "anchor": "SUR-008 min_depth 0.1*ATR",
  522|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 1355, "value": 0.1},
  523|             "runtime_entrypoint": "StateMachine.try_expansion_to_retest",
  524|             "call_chain": [
  525|                 "try_expansion_to_retest",
  526|                 "min_depth = 0.1 * atr",
  527|                 "depth_abs < min_depth → False",
  528|             ],
  529|             "behavior_effect": "DIRECT",
  530|             "computed_quantity": "min_depth",
  531|             "comparison_or_formula": "depth_abs < 0.1 * ATR",
  532|             "state_or_gate_affected": "EXPANSION→RETEST",
  533|             "evidence": "crt_engine_v2.py:1355-1363",
  534|         },
  535|         {
  536|             "trace_id": "RT-002",
  537|             "anchor": "RiskScore.final weight 0.35 sweep",
  538|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 222, "value": 0.35},
  539|             "runtime_entrypoint": "UltronRiskEngine.compute_score → RiskScore.final",
  540|             "call_chain": ["compute_score", "RiskScore.final", "0.35*sweep"],
  541|             "behavior_effect": "DIRECT",
  542|             "computed_quantity": "final score",
  543|             "comparison_or_formula": "0.35*sweep+0.25*breakout+0.20*retest+0.20*time",
  544|             "state_or_gate_affected": "score/sizing",
  545|             "evidence": "crt_engine_v2.py:221-227",
  546|         },
  547|         {
  548|             "trace_id": "RT-003",
  549|             "anchor": "RiskScore.final weight 0.25 breakout",
  550|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 223, "value": 0.25},
  551|             "runtime_entrypoint": "RiskScore.final",
  552|             "call_chain": ["RiskScore.final"],
  553|             "behavior_effect": "DIRECT",
  554|             "computed_quantity": "final score",
  555|             "comparison_or_formula": "0.25*breakout_score",
  556|             "state_or_gate_affected": "score/sizing",
  557|             "evidence": "crt_engine_v2.py:223",
  558|         },
  559|         {
  560|             "trace_id": "RT-004",
  561|             "anchor": "RiskScore.final weight 0.20 retest",
  562|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 224, "value": 0.2},
  563|             "runtime_entrypoint": "RiskScore.final",
  564|             "call_chain": ["RiskScore.final"],
  565|             "behavior_effect": "DIRECT",
  566|             "computed_quantity": "final score",
  567|             "comparison_or_formula": "0.20*retest_score",
  568|             "state_or_gate_affected": "score/sizing",
  569|             "evidence": "crt_engine_v2.py:224",
  570|         },
  571|         {
  572|             "trace_id": "RT-005",
  573|             "anchor": "RiskScore.final weight 0.20 time",
  574|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 225, "value": 0.2},
  575|             "runtime_entrypoint": "RiskScore.final",
  576|             "call_chain": ["RiskScore.final"],
  577|             "behavior_effect": "DIRECT",
  578|             "computed_quantity": "final score",
  579|             "comparison_or_formula": "0.20*time_score",
  580|             "state_or_gate_affected": "score/sizing",
  581|             "evidence": "crt_engine_v2.py:225",
  582|         },
  583|         {
  584|             "trace_id": "RT-011",
  585|             "anchor": "scoring_engine.score_weights default 0.35",
  586|             "match": {"file": "src/engines/scoring_engine.py", "line": 24, "value": 0.35},
  587|             "runtime_entrypoint": "EngineRunner → engines.crt_engine.compute → compute_scores",
  588|             "call_chain": [
  589|                 "crt_engine.compute",
  590|                 "score_weights default (0.35,0.25,0.20,0.20)",
  591|                 "s_final = sum w_i * s_i",
  592|             ],
  593|             "behavior_effect": "DIRECT",
  594|             "computed_quantity": "engines CRT fusion score",
  595|             "comparison_or_formula": "weighted sum of sweep/breakout/retest/time components",
  596|             "state_or_gate_affected": "engine_results['crt']['score'] → FusionEngine",
  597|             "evidence": "scoring_engine.py:24-48; crt_engine.py:19-20",
  598|             "dual_path_note": "Same numeric weight vector as RiskScore.final but DIFFERENT component functions",
  599|         },
  600|         {
  601|             "trace_id": "RT-012",
  602|             "anchor": "scoring_engine single-sweep 0.7",
  603|             "match": {"file": "src/engines/scoring_engine.py", "line": 41, "value": 0.7},
  604|             "runtime_entrypoint": "compute_scores",
  605|             "call_chain": ["s_sweep = 0.7 if sweep and not double"],
  606|             "behavior_effect": "CONDITIONAL",
  607|             "computed_quantity": "s_sweep",
  608|             "comparison_or_formula": "discrete sweep score ladder 0/0.7/1.0",
  609|             "state_or_gate_affected": "CRT engine score",
  610|             "evidence": "scoring_engine.py:37-41",
  611|         },
  612|         {
  613|             "trace_id": "RT-013",
  614|             "anchor": "scoring_engine retest gaussian width 0.04",
  615|             "match": {"file": "src/engines/scoring_engine.py", "line": 44, "value": 0.04},
  616|             "runtime_entrypoint": "compute_scores",
  617|             "call_chain": ["s_retest = exp(-((retest_depth-0.5)**2)/0.04)"],
  618|             "behavior_effect": "DIRECT",
  619|             "computed_quantity": "s_retest",
  620|             "comparison_or_formula": "Gaussian kernel around retest_depth=0.5",
  621|             "state_or_gate_affected": "CRT engine score",
  622|             "evidence": "scoring_engine.py:44",
  623|         },
  624|         {
  625|             "trace_id": "RT-006",
  626|             "anchor": "score_sweep base 0.6",
  627|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 1580, "value": 0.6},
  628|             "runtime_entrypoint": "UltronRiskEngine.score_sweep",
  629|             "call_chain": ["score_sweep", "base=0.6"],
  630|             "behavior_effect": "DIRECT",
  631|             "computed_quantity": "sweep_score",
  632|             "comparison_or_formula": "base + bonus - penalty",
  633|             "state_or_gate_affected": "Ultron RiskScore",
  634|             "evidence": "crt_engine_v2.py:1580",
  635|         },
  636|         {
  637|             "trace_id": "RT-007",
  638|             "anchor": "score_sweep double_bonus 0.4",
  639|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 1581, "value": 0.4},
  640|             "runtime_entrypoint": "UltronRiskEngine.score_sweep",
  641|             "call_chain": ["double_bonus=0.4 if double_confirmed"],
  642|             "behavior_effect": "CONDITIONAL",
  643|             "computed_quantity": "sweep_score",
  644|             "comparison_or_formula": "conditional bonus",
  645|             "state_or_gate_affected": "Ultron RiskScore",
  646|             "evidence": "crt_engine_v2.py:1581",
  647|         },
  648|         {
  649|             "trace_id": "RT-008",
  650|             "anchor": "score_breakout mix 0.5",
  651|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 1591, "value": 0.5},
  652|             "runtime_entrypoint": "UltronRiskEngine.score_breakout",
  653|             "call_chain": ["0.5*body + 0.5*atr_component"],
  654|             "behavior_effect": "DIRECT",
  655|             "computed_quantity": "breakout_score",
  656|             "comparison_or_formula": "equal mix",
  657|             "state_or_gate_affected": "Ultron RiskScore",
  658|             "evidence": "crt_engine_v2.py:1591",
  659|         },
  660|         {
  661|             "trace_id": "RT-009",
  662|             "anchor": "score_breakout ATR norm 3.0",
  663|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 1590, "value": 3.0},
  664|             "runtime_entrypoint": "UltronRiskEngine.score_breakout",
  665|             "call_chain": ["atr_multiple / 3.0"],
  666|             "behavior_effect": "DIRECT",
  667|             "computed_quantity": "atr_component",
  668|             "comparison_or_formula": "normalize by 3.0",
  669|             "state_or_gate_affected": "Ultron RiskScore",
  670|             "evidence": "crt_engine_v2.py:1590",
  671|         },
  672|         {
  673|             "trace_id": "RT-010",
  674|             "anchor": "score_time single-session 0.8",
  675|             "match": {"file": "src/config_layer/crt_engine_v2.py", "line": 1616, "value": 0.8},
  676|             "runtime_entrypoint": "UltronRiskEngine.score_time",
  677|             "call_chain": ["matches==1 → 0.8"],
  678|             "behavior_effect": "CONDITIONAL",
  679|             "computed_quantity": "time_score",
  680|             "comparison_or_formula": "session match discrete map",
  681|             "state_or_gate_affected": "Ultron RiskScore",
  682|             "evidence": "crt_engine_v2.py:1616",
  683|         },
  684|     ]

### scripts.governance.behavioral_constant_authority_trace:_attach_traces  (scripts/governance/behavioral_constant_authority_trace.py:687-712)
  687| def _attach_traces(scoped: list[dict], deep: list[dict]) -> list[dict]:
  688|     out = []
  689|     for c in scoped:
  690|         c = dict(c)
  691|         c["deep_trace_ids"] = []
  692|         c["behavior_effect"] = "UNPROVEN"
  693|         for t in deep:
  694|             m = t["match"]
  695|             if (
  696|                 c["file"] == m["file"]
  697|                 and c["line"] == m["line"]
  698|                 and abs(float(c["value"]) - float(m["value"])) < 1e-12
  699|             ):
  700|                 c["deep_trace_ids"].append(t["trace_id"])
  701|                 c["behavior_effect"] = t["behavior_effect"]
  702|                 c["runtime_trace"] = t
  703|         if c["scope_status"] == "IN_SCOPE" and not c["deep_trace_ids"]:
  704|             # synthetic effect from scope reason
  705|             if "CONDITIONAL" in c.get("scope_reason", ""):
  706|                 c["behavior_effect"] = "CONDITIONAL"
  707|             else:
  708|                 c["behavior_effect"] = "DIRECT"
  709|         if c["scope_status"] == "OUT_OF_SCOPE":
  710|             c["behavior_effect"] = "NO_EFFECT_PROVEN"
  711|         out.append(c)
  712|     return out

### scripts.governance.behavioral_constant_authority_trace:_surfaces  (scripts/governance/behavioral_constant_authority_trace.py:717-746)
  717| def _surfaces() -> dict[str, Any]:
  718|     import yaml
  719|     from config_layer.crt_engine_v2 import CRTConfig
  720|     from config_layer.production_config import get_active_version
  721| 
  722|     am = yaml.safe_load((_REPO / "active_models.yaml").read_text(encoding="utf-8"))
  723|     ont_path = _REPO / "configs" / "formulas" / "market_ontology.yaml"
  724|     ont = yaml.safe_load(ont_path.read_text(encoding="utf-8")) if ont_path.is_file() else {}
  725|     ver = get_active_version()
  726|     prod = json.loads((_REPO / "configs" / "production" / f"{ver}.json").read_text(encoding="utf-8"))
  727|     code_defaults = {}
  728|     for f in dataclasses.fields(CRTConfig):
  729|         if f.default is not dataclasses.MISSING:
  730|             code_defaults[f.name] = f.default
  731|         elif f.default_factory is not dataclasses.MISSING:  # type: ignore[misc]
  732|             try:
  733|                 code_defaults[f.name] = f.default_factory()  # type: ignore[misc]
  734|             except Exception:
  735|                 code_defaults[f.name] = "<factory>"
  736|     how_keys = set(prod.get("params") or {}) | set(prod.get("crt_engine") or {})
  737|     return {
  738|         "who": am,
  739|         "what": ont,
  740|         "how_params": prod.get("params") or {},
  741|         "how_crt_engine": prod.get("crt_engine") or {},
  742|         "how_keys": how_keys,
  743|         "crtconfig_defaults": code_defaults,
  744|         "crtconfig_fields": set(code_defaults),
  745|         "active_version": ver,
  746|     }

### scripts.governance.behavioral_constant_authority_trace:_adjudicate_one  (scripts/governance/behavioral_constant_authority_trace.py:753-880)
  753| def _adjudicate_one(c: dict[str, Any], surfaces: dict, idx: int) -> dict[str, Any]:
  754|     """Full authority adjudication for one IN_SCOPE candidate."""
  755|     val = c["value"]
  756|     fpath = c["file"]
  757|     line = c.get("source_line_text", "")
  758|     name = c["literal_or_constant_name"]
  759|     anchor = c.get("anchor_id")
  760|     traces = c.get("deep_trace_ids") or []
  761| 
  762|     # Defaults
  763|     verdict = "PROVEN_HOW_CANDIDATE"
  764|     disposition = "PLAN_ONLY_NO_IMPLEMENTATION"
  765|     priority = "P2"
  766|     plan_id = "PLAN-003"
  767|     rationale = (
  768|         "Parameter-like CODE hardcode on active CRT spine without proven structural "
  769|         "invariance; externalizable to existing HOW (CRTConfig/production) surface."
  770|     )
  771| 
  772|     # SUR-008 min_depth
  773|     if anchor == "SUR008_MIN_DEPTH" or ("min_depth" in line and val == 0.1):
  774|         verdict = "PROVEN_HOW_CANDIDATE"
  775|         priority = "P1"
  776|         plan_id = "PLAN-001"
  777|         rationale = (
  778|             "DIRECT retest floor; not FM identity; no HOW key; WHO restates prose; "
  779|             "representable as CRTConfig.retest_min_depth_atr_fraction"
  780|         )
  781|     # RiskScore weights
  782|     elif anchor == "SUR008_RISKSCORE_WEIGHT" or (
  783|         "RiskScore" in c["function_or_scope"] and val in (0.35, 0.25, 0.2, 0.20)
  784|     ):
  785|         verdict = "PROVEN_HOW_CANDIDATE"
  786|         priority = "P1"
  787|         plan_id = "PLAN-002"
  788|         rationale = (
  789|             "RiskScore.final weights DIRECT on score/sizing; no HOW key; "
  790|             "must not alias conf_weights (different semantic)"
  791|         )
  792|     # scoring_engine weights — dual path
  793|     elif anchor == "SUR008_SCORING_ENGINE_WEIGHT" or (
  794|         fpath.endswith("scoring_engine.py") and val in (0.35, 0.25, 0.2, 0.20)
  795|         and ("score_weights" in name or "arg_default" in name or "container" in name)
  796|     ):
  797|         verdict = "PROVEN_DUPLICATE_RUNTIME_AUTHORITY"
  798|         priority = "P1"
  799|         plan_id = "PLAN-002"
  800|         rationale = (
  801|             "Default score_weights (0.35,0.25,0.20,0.20) duplicate the numeric vector used in "
  802|             "RiskScore.final, on a SECOND runtime path (EngineRunner CRT score). Component "
  803|             "functions differ → dual CODE authority for the weight vector; HOW externalization "
  804|             "must cover both sites or prove path isolation."
  805|         )
  806|         disposition = "PLAN_ONLY_NO_IMPLEMENTATION"
  807|     # market_router profiles
  808|     elif fpath.endswith("market_router.py"):
  809|         verdict = "PROVEN_HOW_CANDIDATE"
  810|         priority = "P2"
  811|         plan_id = "PLAN-003"
  812|         rationale = (
  813|             "Instrument profile literals are CODE-held bases before production overrides; "
  814|             "HOW instrument_overrides already exists as governed destination for per-instrument divergence"
  815|         )
  816|     # WHAT math should not be IN_SCOPE under new rules; if any slip through:
  817|     elif fpath in _WHAT_MATH_FILES:
  818|         verdict = "PROVEN_WHAT_FORMULA_COMPONENT"
  819|         priority = "P3"
  820|         plan_id = None
  821|         disposition = "PRESERVE_NO_ACTION"
  822|         rationale = "Formula identity belongs to WHAT/FM; not a HOW threshold migration"
  823| 
  824|     # Ultron component hardcodes
  825|     elif any(t in traces for t in ("RT-006", "RT-007", "RT-008", "RT-009", "RT-010", "RT-012", "RT-013")):
  826|         verdict = "PROVEN_HOW_CANDIDATE"
  827|         priority = "P2"
  828|         plan_id = "PLAN-003"
  829|         rationale = "Ultron/scoring component parameter; CODE-only; HOW-representable"
  830| 
  831|     # fusion/decision/planner/risk gate residual floats
  832|     elif any(
  833|         fpath.endswith(x)
  834|         for x in (
  835|             "fusion_engine.py",
  836|             "decision_engine.py",
  837|             "execution_planner.py",
  838|             "ultron_risk_gate.py",
  839|             "ultron_risk_gate_wrapper.py",
  840|             "engine_runner.py",
  841|             "live_engine_hook.py",
  842|         )
  843|     ):
  844|         # Check if value already has CRTConfig/production key nearby by name
  845|         key_guess = None
  846|         for k in surfaces["crtconfig_fields"]:
  847|             if k in line or k in name:
  848|                 key_guess = k
  849|                 break
  850|         if key_guess and _how_has_key(surfaces, key_guess):
  851|             verdict = "PROVEN_DUPLICATE_RUNTIME_AUTHORITY"
  852|             priority = "P2"
  853|             plan_id = "PLAN-003"
  854|             rationale = (
  855|                 f"Literal co-located with HOW key {key_guess!r} — possible dual authority; "
  856|                 "requires site-specific proof before strip"
  857|             )
  858|         else:
  859|             verdict = "PROVEN_HOW_CANDIDATE"
  860|             priority = "P2"
  861|             plan_id = "PLAN-003"
  862|             rationale = "Spine residual behavioral float without proven HOW key binding"
  863| 
  864|     return {
  865|         "adjudication_id": f"ADJ-{idx:04d}",
  866|         "candidate_id": c["candidate_id"],
  867|         "behavioral_constant_id": c.get("behavioral_constant_id"),
  868|         "file": fpath,
  869|         "line": c["line"],
  870|         "value": val,
  871|         "function_or_scope": c["function_or_scope"],
  872|         "deep_trace_ids": traces,
  873|         "behavior_effect": c.get("behavior_effect"),
  874|         "verdict": verdict,
  875|         "disposition": disposition,
  876|         "priority": priority,
  877|         "plan_id": plan_id,
  878|         "rationale": rationale,
  879|         "source_line_text": line[:160],
  880|     }

### scripts.governance.behavioral_constant_authority_trace:_recertify_plans  (scripts/governance/behavioral_constant_authority_trace.py:1061-1196)
 1061| def _recertify_plans(adjudications: list[dict]) -> list[dict]:
 1062|     """Re-certify or revise PLAN-001..003 from closure evidence."""
 1063|     how_cands = [a for a in adjudications if a["verdict"] == "PROVEN_HOW_CANDIDATE"]
 1064|     dual = [a for a in adjudications if a["verdict"] == "PROVEN_DUPLICATE_RUNTIME_AUTHORITY"]
 1065|     plan1_hits = [a for a in adjudications if a.get("plan_id") == "PLAN-001"]
 1066|     plan2_hits = [a for a in adjudications if a.get("plan_id") == "PLAN-002"]
 1067|     plan3_hits = [a for a in adjudications if a.get("plan_id") == "PLAN-003"]
 1068| 
 1069|     plans = [
 1070|         {
 1071|             "plan_id": "PLAN-001",
 1072|             "recertification_status": "IMPLEMENTED",
 1073|             "revision_notes": (
 1074|                 "Closure confirmed min_depth as sole P1 floor hardcode; IMPLEMENTED 2026-07-11 "
 1075|                 "(CH-plan001-retest-min-depth-how): CRTConfig.retest_min_depth_atr_fraction=0.10 "
 1076|                 "fail-closed, call-site fraction*atr, crt_engine config key (hash-neutral), WHO "
 1077|                 "key names only. Default-parity + dynamism + fail-closed proven "
 1078|                 "(tests/test_plan001_retest_min_depth_how.py); golden ledger suite green."
 1079|             ),
 1080|             "candidate_id_or_surplus_id": "SUR008_MIN_DEPTH / RT-001",
 1081|             "plan_status": "IMPLEMENTED",
 1082|             "implementation_change_id": "CH-plan001-retest-min-depth-how",
 1083|             "current_behavior": "min_depth = 0.1 * atr hardcoded in try_expansion_to_retest",
 1084|             "target_authority": "HOW",
 1085|             "existing_destination_surface": (
 1086|                 "CRTConfig.retest_min_depth_atr_fraction + production params/crt_engine key; "
 1087|                 "ConfigBuilder already merges CRTConfig fields"
 1088|             ),
 1089|             "required_schema_change": "Add CRTConfig.retest_min_depth_atr_fraction: float = 0.1",
 1090|             "required_loader_change": "None beyond existing production merge",
 1091|             "required_runtime_change": "Replace literal 0.1 with self.config.retest_min_depth_atr_fraction",
 1092|             "required_tests": [
 1093|                 "default 0.1 parity unit",
 1094|                 "depth_abs < fraction*atr rejects",
 1095|                 "strict key presence if config-first strict migration",
 1096|             ],
 1097|             "required_parity_checks": ["BNBUSDT+SOLUSDT ledger byte-identical at default 0.1"],
 1098|             "required_backtests": ["determinism gate at default"],
 1099|             "expected_behavior_change": "NONE",
 1100|             "rollback_condition": "parity fail or unexpected trade-count delta at default",
 1101|             "stop_condition": "unknown override key; missing production key if strict",
 1102|             "dependencies": ["§6.5 config-first parity"],
 1103|             "recommended_order": 1,
 1104|             "adjudication_support_count": len(plan1_hits),
 1105|             "closure_support": "RECERTIFIED_BY_SPINE_CLOSURE",
 1106|         },
 1107|         {
 1108|             "plan_id": "PLAN-002",
 1109|             "recertification_status": "IMPLEMENTED",
 1110|             "revision_notes": (
 1111|                 "REVISED (dual-path design) then IMPLEMENTED 2026-07-12 as TWO DISTINCT HOW keys "
 1112|                 "(user-approved identity discipline, CH-plan002-dual-weights-how): "
 1113|                 "CRTConfig.risk_score_weights → RiskScore.final via sole constructor injection "
 1114|                 "(UltronRiskEngine.compute_score); CRTConfig.score_component_weights → engines path, "
 1115|                 "EngineRunner strict-reads crt_engine section and injects crt_compute context "
 1116|                 "(closing the context={} gap where the CODE default always won). Both default to "
 1117|                 "the legacy tuple (parity); fail-closed 4×finite≥0 validation; conf_weights NOT "
 1118|                 "aliased (PROVEN_DIFFERENT_SEMANTIC honored). Proofs: "
 1119|                 "tests/test_plan002_dual_weights_how.py (28: default-parity both paths, per-path "
 1120|                 "dynamism, no-aliasing, fail-closed, production load); golden ledger suite green."
 1121|             ),
 1122|             "candidate_id_or_surplus_id": "RT-002..005 + RT-011 / dual path",
 1123|             "plan_status": "IMPLEMENTED",
 1124|             "implementation_change_id": "CH-plan002-dual-weights-how",
 1125|             "current_behavior": (
 1126|                 "RiskScore.final hardcodes 0.35/0.25/0.20/0.20; scoring_engine defaults same tuple "
 1127|                 "for EngineRunner CRT score path"
 1128|             ),
 1129|             "target_authority": "HOW",
 1130|             "existing_destination_surface": (
 1131|                 "CRTConfig.risk_score_weights for Ultron path; "
 1132|                 "crt_engine.score_component_weights already mentioned in scoring_engine docstring — "
 1133|                 "verify/wire production key score_component_weights for engines path"
 1134|             ),
 1135|             "required_schema_change": (
 1136|                 "Add risk_score_weights on CRTConfig; ensure production exposes "
 1137|                 "score_component_weights for engines.crt_engine path"
 1138|             ),
 1139|             "required_loader_change": "coerce list→tuple; pass into both Ultron and engines paths",
 1140|             "required_runtime_change": (
 1141|                 "RiskScore.final reads config weights; compute_scores already accepts score_weights — "
 1142|                 "ensure production always injects (no silent CODE default divergence)"
 1143|             ),
 1144|             "required_tests": [
 1145|                 "default weights parity on BOTH paths",
 1146|                 "no conf_weights alias",
 1147|                 "dual-path same-default score series when components mocked equal",
 1148|             ],
 1149|             "required_parity_checks": [
 1150|                 "Ultron RiskScore.final series byte-identical at default",
 1151|                 "engines.compute_scores series byte-identical at default",
 1152|             ],
 1153|             "required_backtests": ["determinism on default for spine-relevant path"],
 1154|             "expected_behavior_change": "NONE",
 1155|             "rollback_condition": "score delta at default on either path",
 1156|             "stop_condition": "conf_weights collision unresolved; dual-path only half-migrated",
 1157|             "dependencies": ["PLAN-001 independent"],
 1158|             "recommended_order": 2,
 1159|             "adjudication_support_count": len(plan2_hits),
 1160|             "dual_authority_hits": len(dual),
 1161|             "closure_support": "REVISED_FOR_DUAL_PATH",
 1162|         },
 1163|         {
 1164|             "plan_id": "PLAN-003",
 1165|             "recertification_status": "REVISED",
 1166|             "revision_notes": (
 1167|                 f"REVISED scope: batch remaining PROVEN_HOW_CANDIDATE spine residuals "
 1168|                 f"(support_count={len(plan3_hits)}) including Ultron component hardcodes, "
 1169|                 f"scoring_engine non-weight parameters (0.7, 0.04, 2.0), market_router profile "
 1170|                 f"literals, and fusion/decision/planner residual floats. Prefer one "
 1171|                 f"crt_engine.scoring_params mapping to limit config entropy."
 1172|             ),
 1173|             "candidate_id_or_surplus_id": f"PLAN-003 cohort n={len(plan3_hits)}",
 1174|             "plan_status": "READY_FOR_FUTURE_IMPLEMENTATION",
 1175|             "current_behavior": "Multiple CODE-only scoring/profile/gate hardcodes on spine",
 1176|             "target_authority": "HOW",
 1177|             "existing_destination_surface": (
 1178|                 "CRTConfig + production crt_engine section; instrument_overrides for router profiles"
 1179|             ),
 1180|             "required_schema_change": "Grouped scoring_params / profile keys under crt_engine",
 1181|             "required_loader_change": "merge new keys via existing production_config path",
 1182|             "required_runtime_change": "replace literals with config reads site-by-site",
 1183|             "required_tests": ["per-site unit + default parity"],
 1184|             "required_parity_checks": ["component score vectors identical at defaults"],
 1185|             "required_backtests": ["optional after unit parity"],
 1186|             "expected_behavior_change": "NONE",
 1187|             "rollback_condition": "component score drift at default",
 1188|             "stop_condition": "config entropy explosion — require grouped section",
 1189|             "dependencies": ["PLAN-002 preferred first for central weights"],
 1190|             "recommended_order": 3,
 1191|             "adjudication_support_count": len(plan3_hits),
 1192|             "how_candidate_total": len(how_cands),
 1193|             "closure_support": "REVISED_SCOPE_EXPANDED",
 1194|         },
 1195|     ]
 1196|     return plans

### scripts.governance.behavioral_constant_authority_trace:_global_matches  (scripts/governance/behavioral_constant_authority_trace.py:883-948)
  883| def _global_matches(surfaces: dict) -> list[dict]:
  884|     """Cross-surface matches for SUR-008 anchors (proof ledger)."""
  885|     matches = []
  886|     mid = 0
  887|     who = surfaces["who"].get("crt", {}).get("runtime", {})
  888|     retest = (who.get("detection") or {}).get("retest") or {}
  889|     scoring = who.get("scoring") or {}
  890| 
  891|     mid += 1
  892|     matches.append(
  893|         {
  894|             "authority_match_id": f"AM-{mid:03d}",
  895|             "surface": "WHO",
  896|             "path": "crt.runtime.detection.retest.min_depth",
  897|             "declared_value": retest.get("min_depth"),
  898|             "runtime_consumed": False,
  899|             "evidence": "prose only",
  900|         }
  901|     )
  902|     mid += 1
  903|     matches.append(
  904|         {
  905|             "authority_match_id": f"AM-{mid:03d}",
  906|             "surface": "WHO",
  907|             "path": "crt.runtime.scoring.raw_formula",
  908|             "declared_value": scoring.get("raw_formula"),
  909|             "runtime_consumed": False,
  910|             "evidence": "prose composite weights",
  911|         }
  912|     )
  913|     mid += 1
  914|     matches.append(
  915|         {
  916|             "authority_match_id": f"AM-{mid:03d}",
  917|             "surface": "HOW",
  918|             "path": "production — missing retest_min_depth_atr_fraction / risk_score_weights",
  919|             "declared_value": None,
  920|             "runtime_consumed": False,
  921|             "absence": True,
  922|             "evidence": "keys not in active production params|crt_engine",
  923|         }
  924|     )
  925|     mid += 1
  926|     matches.append(
  927|         {
  928|             "authority_match_id": f"AM-{mid:03d}",
  929|             "surface": "CODE",
  930|             "path": "crt_engine_v2.RiskScore.final + scoring_engine.score_weights",
  931|             "declared_value": [0.35, 0.25, 0.20, 0.20],
  932|             "runtime_consumed": True,
  933|             "evidence": "dual CODE sites for weight vector numbers",
  934|         }
  935|     )
  936|     mid += 1
  937|     matches.append(
  938|         {
  939|             "authority_match_id": f"AM-{mid:03d}",
  940|             "surface": "WHAT",
  941|             "path": "market_ontology.yaml",
  942|             "declared_value": None,
  943|             "runtime_consumed": False,
  944|             "absence": True,
  945|             "evidence": "no FM for min_depth fraction or RiskScore weights",
  946|         }
  947|     )
  948|     return matches

### scripts.governance.behavioral_constant_authority_trace:_semantic_relationships  (scripts/governance/behavioral_constant_authority_trace.py:951-1006)
  951| def _semantic_relationships() -> list[dict]:
  952|     return [
  953|         {
  954|             "relationship_id": "REL-001",
  955|             "classification": "PROVEN_SAME_SEMANTIC",
  956|             "sides": ["WHO min_depth prose", "CODE min_depth=0.1*atr"],
  957|             "proof_basis": (
  958|                 "Executable `min_depth = 0.1 * atr` implements WHO prose '0.1 × ATR' "
  959|                 "for the retest depth floor (structural formula identity)."
  960|             ),
  961|             "confidence": "Certain",
  962|         },
  963|         {
  964|             "relationship_id": "REL-002",
  965|             "classification": "PROVEN_SAME_SEMANTIC",
  966|             "sides": ["WHO raw_formula weights", "CODE RiskScore.final weights"],
  967|             "proof_basis": (
  968|                 "RiskScore.final weighted sum structure matches WHO scoring.raw_formula "
  969|                 "coefficients and term order."
  970|             ),
  971|             "confidence": "Certain",
  972|         },
  973|         {
  974|             "relationship_id": "REL-003",
  975|             "classification": "PROVEN_PARTIAL_SEMANTIC_OVERLAP",
  976|             "sides": ["RiskScore.final weights", "scoring_engine.score_weights default"],
  977|             "proof_basis": (
  978|                 "Identical numeric vector (0.35,0.25,0.20,0.20) on two runtime paths, but "
  979|                 "component scores are computed by different functions (Ultron score_* vs "
  980|                 "compute_scores s_sweep/s_breakout/...). Weight vector overlaps; full score "
  981|                 "semantics differ."
  982|             ),
  983|             "confidence": "Certain",
  984|         },
  985|         {
  986|             "relationship_id": "REL-004",
  987|             "classification": "PROVEN_DIFFERENT_SEMANTIC",
  988|             "sides": ["RiskScore.final weights", "CRTConfig.conf_weights"],
  989|             "proof_basis": (
  990|                 "conf_weights parameterize soft-conf body/mom/dist/disp fusion, not "
  991|                 "sweep/breakout/retest/time RiskScore composition. Same-shape tuple is "
  992|                 "insufficient for identity."
  993|             ),
  994|             "confidence": "Certain",
  995|         },
  996|         {
  997|             "relationship_id": "REL-005",
  998|             "classification": "PROVEN_DIFFERENT_SEMANTIC",
  999|             "sides": ["min_depth 0.1*ATR", "retest_depth_max / retest_atr_depth_fraction"],
 1000|             "proof_basis": (
 1001|                 "HOW keys control adaptive ceiling; min_depth is a separate floor check "
 1002|                 "in the same function."
 1003|             ),
 1004|             "confidence": "Certain",
 1005|         },
 1006|     ]
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
TRIVIAL (omitted, <= 4 lines): _how_has_key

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


============================== PACKET D-0279 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0279 (tier D) - root scripts.governance.build_crt_architecture_adjudication_v1:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _evidence_md -> _problem_md [i] -> _next_md [i] -> sha256_file [i]
- Called from: scripts.governance.build_crt_architecture_adjudication_v1:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_crt_architecture_adjudication_v1:_evidence_md  (scripts/governance/build_crt_architecture_adjudication_v1.py:999-1041)
  999| def _evidence_md(e: dict) -> str:
 1000|     f = e["funnel_full_run"]
 1001|     return f"""# Frozen Evidence Summary V1
 1002| 
 1003| _Generated {e['generated_at_utc']}_
 1004| 
 1005| ## Policy
 1006| 
 1007| - Baseline hash parity general requirement: **SUPERSEDED**
 1008| - Historical artifacts: **PRESERVED**
 1009| 
 1010| ## Baseline Trace V1
 1011| 
 1012| - SHA: `{e['baseline_trace_v1'].get('trace_sha256')}`
 1013| - Discovery: CRT guards do not consume 38-vector as primary transition surface
 1014| 
 1015| ## Full-run funnel (transition truth)
 1016| 
 1017| ```text
 1018| candles                 {f['candles']}
 1019| RANGE → SWEEP           {f['RANGE_TO_SWEEP']}
 1020| SWEEP → DISPLACEMENT    {f['SWEEP_TO_DISPLACEMENT']}
 1021| DISPLACEMENT → EXP      {f['DISPLACEMENT_TO_EXPANSION']}
 1022| shadow SWEEP → EXP      {f['SWEEP_TO_EXPANSION_shadow']}
 1023| unique EXP episodes     {f['UNIQUE_EXPANSION_EPISODES']}
 1024| EXP → RETEST            {f['EXPANSION_TO_RETEST']}
 1025| RETEST → EXECUTION       {f['RETEST_TO_EXECUTION']}
 1026| EXEC → RESOLUTION       {f['EXECUTION_TO_RESOLUTION']}
 1027| TRADE_OPENED            {f['TRADE_OPENED']}
 1028| ```
 1029| 
 1030| Occupancy ≠ candidates: 4605 EXPANSION candles ≠ 60 episodes.
 1031| 
 1032| ## Fail-reason diagnostic
 1033| 
 1034| - Class: DIAGNOSTIC_SAMPLE_EVIDENCE (not population rates)
 1035| - ON/OFF parity: {e['fail_reason_diagnostic'].get('on_off_parity')}
 1036| - See raw counts in package index JSON
 1037| 
 1038| ## Non-use of economic performance
 1039| 
 1040| Architecture decision does **not** use PnL/win-rate as evidence.
 1041| """

### scripts.governance.build_crt_architecture_adjudication_v1:_problem_md  (scripts/governance/build_crt_architecture_adjudication_v1.py:1044-1057)
 1044| def _problem_md(d: dict) -> str:
 1045|     lines = ["# Current Architecture Problem Statement V1", "", "## Proven facts", ""]
 1046|     for x in d["proven_facts"]:
 1047|         lines.append(f"- {x}")
 1048|     lines += ["", "## Strong inferences", ""]
 1049|     for x in d["strong_inferences"]:
 1050|         lines.append(f"- **{x['claim']}**  \n  support: {x['support']}  \n  unproven: {x['unproven']}")
 1051|     lines += ["", "## Open questions", ""]
 1052|     for x in d["open_questions"]:
 1053|         lines.append(f"- {x}")
 1054|     lines += ["", "## Non-problems", ""]
 1055|     for x in d["non_problems"]:
 1056|         lines.append(f"- {x}")
 1057|     return "\n".join(lines) + "\n"

### scripts.governance.build_crt_architecture_adjudication_v1:_next_md  (scripts/governance/build_crt_architecture_adjudication_v1.py:1060-1082)
 1060| def _next_md(d: dict) -> str:
 1061|     np = d["next_phase"]
 1062|     lines = [
 1063|         "# Next Phase Boundary V1",
 1064|         "",
 1065|         f"## {np['name']}",
 1066|         "",
 1067|         f"Task class: `{np['task_class']}`  ",
 1068|         f"Behavior change authorized: **{np['behavior_change_authorized']}**",
 1069|         "",
 1070|         "## Entry criteria",
 1071|         "",
 1072|     ]
 1073|     for x in np["entry_criteria"]:
 1074|         lines.append(f"- {x}")
 1075|     lines += ["", "## Exit criteria", ""]
 1076|     for x in np["exit_criteria"]:
 1077|         lines.append(f"- {x}")
 1078|     lines += ["", "## Non-goals", ""]
 1079|     for x in np["non_goals"]:
 1080|         lines.append(f"- {x}")
 1081|     lines += ["", "## Rollback / comparison", "", np["rollback_comparison"], ""]
 1082|     return "\n".join(lines) + "\n"

### scripts.governance.build_crt_architecture_adjudication_v1:sha256_file  (scripts/governance/build_crt_architecture_adjudication_v1.py:22-27)
   22| def sha256_file(p: Path) -> str:
   23|     h = hashlib.sha256()
   24|     with p.open("rb") as f:
   25|         for chunk in iter(lambda: f.read(1 << 20), b""):
   26|             h.update(chunk)
   27|     return h.hexdigest()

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


============================== PACKET D-0289 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0289 (tier D) - root scripts.governance.enrich_workbooks_with_semantic_identity:enrich_scripts_workbook
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): enrich_scripts_workbook -> _ensure_columns -> _header_columns -> _scripts_join_key -> _write_row_style -> _set_widths -> _refresh_autofilter -> _append_count_row
- Called from: scripts.governance.enrich_workbooks_with_semantic_identity:_enrich_identity_sheet, scripts.governance.enrich_workbooks_with_semantic_identity:_enrich_tests_sheet, scripts.governance.enrich_workbooks_with_semantic_identity:enrich_tests_workbook

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.enrich_workbooks_with_semantic_identity:enrich_scripts_workbook  (scripts/governance/enrich_workbooks_with_semantic_identity.py:185-225)
  185| def enrich_scripts_workbook(path: Path, identity_by_path: dict[str, dict]) -> dict:
  186|     wb = openpyxl.load_workbook(path)
  187|     ws = wb["Scripts Analysis"]
  188|     cols = _ensure_columns(ws, _IDENTITY_HEADERS)
  189| 
  190|     joined = 0
  191|     total = 0
  192|     for r in range(2, ws.max_row + 1):
  193|         raw = ws.cell(r, 1).value
  194|         if raw is None or str(raw).strip() == "":
  195|             continue
  196|         total += 1
  197|         key = _scripts_join_key(str(raw))
  198|         record = identity_by_path.get(key)
  199|         if record:
  200|             joined += 1
  201|         _write_row_style(ws, r, cols["Semantic ID"], record["id"] if record else None)
  202|         _write_row_style(ws, r, cols["Semantic Name"], record["semantic_name"] if record else None)
  203|         _write_row_style(ws, r, cols["Filename Semantic Status"], record["filename_semantic_status"] if record else None)
  204|         _write_row_style(ws, r, cols["Identity Tier"], record["tier"] if record else None)
  205|         _write_row_style(ws, r, cols["Identity Provenance"], record["provenance"] if record else None)
  206| 
  207|     _set_widths(ws, {
  208|         get_column_letter(cols["Semantic ID"]): 34,
  209|         get_column_letter(cols["Semantic Name"]): 34,
  210|         get_column_letter(cols["Filename Semantic Status"]): 24,
  211|         get_column_letter(cols["Identity Tier"]): 12,
  212|         get_column_letter(cols["Identity Provenance"]): 16,
  213|     })
  214|     _refresh_autofilter(ws)
  215| 
  216|     ws2 = wb["Counts"]
  217|     _append_count_row(ws2, "Rows joined to a semantic identity", joined)
  218|     _append_count_row(ws2, "Rows unjoined", total - joined)
  219|     _append_count_row(
  220|         ws2, "Tier-1 curated rows in this sheet",
  221|         sum(1 for r in range(2, ws.max_row + 1) if ws.cell(r, cols["Identity Tier"]).value == 1),
  222|     )
  223| 
  224|     wb.save(path)
  225|     return {"total": total, "joined": joined, "join_rate": (joined / total) if total else 0.0}

### scripts.governance.enrich_workbooks_with_semantic_identity:_ensure_columns  (scripts/governance/enrich_workbooks_with_semantic_identity.py:146-163)
  146| def _ensure_columns(ws, headers: tuple[str, ...]) -> dict[str, int]:
  147|     """Return {header: column_index}, reusing an existing column by name or appending one."""
  148|     existing = _header_columns(ws)
  149|     out: dict[str, int] = {}
  150|     next_col = ws.max_column + 1
  151|     header_style_src = ws.cell(1, 1)
  152|     for header in headers:
  153|         if header in existing:
  154|             out[header] = existing[header]
  155|             continue
  156|         col = next_col
  157|         next_col += 1
  158|         cell = ws.cell(1, col, header)
  159|         cell.fill = copy.copy(header_style_src.fill)
  160|         cell.font = copy.copy(header_style_src.font)
  161|         cell.alignment = copy.copy(header_style_src.alignment)
  162|         out[header] = col
  163|     return out

### scripts.governance.enrich_workbooks_with_semantic_identity:_scripts_join_key  (scripts/governance/enrich_workbooks_with_semantic_identity.py:93-98)
   93| def _scripts_join_key(raw: str) -> str:
   94|     """Mirrors grok/book_file_coverage_report.py:149-153 exactly, so both consumers agree."""
   95|     name = (raw or "").replace("\\", "/")
   96|     if not name.startswith("scripts/"):
   97|         name = "scripts/" + name.lstrip("/")
   98|     return name

### scripts.governance.enrich_workbooks_with_semantic_identity:_write_row_style  (scripts/governance/enrich_workbooks_with_semantic_identity.py:175-180)
  175| def _write_row_style(ws, row_idx: int, col: int, value: Any) -> None:
  176|     cell = ws.cell(row_idx, col, value)
  177|     style_src = ws.cell(row_idx, 1)
  178|     cell.alignment = copy.copy(style_src.alignment)
  179|     cell.border = copy.copy(style_src.border)
  180|     cell.fill = copy.copy(style_src.fill)

### scripts.governance.enrich_workbooks_with_semantic_identity:_append_count_row  (scripts/governance/enrich_workbooks_with_semantic_identity.py:228-236)
  228| def _append_count_row(ws, label: str, value: Any) -> None:
  229|     existing_labels = {ws.cell(r, 1).value for r in range(2, ws.max_row + 1)}
  230|     if label in existing_labels:
  231|         for r in range(2, ws.max_row + 1):
  232|             if ws.cell(r, 1).value == label:
  233|                 ws.cell(r, 2, value)
  234|                 return
  235|         return
  236|     ws.append([label, value])
TRIVIAL (omitted, <= 4 lines): _header_columns, _set_widths, _refresh_autofilter

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7]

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


============================== PACKET D-0302 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0302 (tier D) - root scripts.governance.nav_reconcile:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _norm_posix -> _artifact -> _freshness_to_lifecycle [i] -> _read_intent_tracker [i] -> _read_csv -> _read_business [i] -> _row_get -> _intent_confidence
- Called from: scripts.governance.nav_reconcile:_attach_confidence, scripts.governance.nav_reconcile:_compare_intent_xlsx, scripts.governance.nav_reconcile:_preserve_sheet, scripts.governance.nav_reconcile:_preserve_sheet_row, scripts.governance.nav_reconcile:_read_crt_constructors

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.nav_reconcile:_norm_posix  (scripts/governance/nav_reconcile.py:70-79)
   70| def _norm_posix(p: Any) -> str | None:
   71|     """Normalize a path to POSIX form; return None for empty/non-path values."""
   72|     if p is None:
   73|         return None
   74|     s = str(p).strip().replace("\\", "/")
   75|     if not s:
   76|         return None
   77|     while s.startswith("./"):
   78|         s = s[2:]
   79|     return s

### scripts.governance.nav_reconcile:_artifact  (scripts/governance/nav_reconcile.py:211-224)
  211| def _artifact(*, artifact_id: str, artifact_type: str, original_path: str | None,
  212|               source_inventory: str, source_version: str | None, declared_intent: Any,
  213|               intent_confidence: str, classification_basis: str, authority_role: Any = None,
  214|               lifecycle_observed: Any = None, content_hash: Any = None,
  215|               provenance: dict | None = None) -> dict:
  216|     """Build one Artifact record (spec §9). All lifecycle_confirmed default to AWAITING_CONFIRMATION."""
  217|     return {
  218|         "artifact_id": artifact_id, "type": artifact_type, "original_path": original_path,
  219|         "source_inventory": source_inventory, "source_version": source_version,
  220|         "content_hash": content_hash, "declared_intent": declared_intent,
  221|         "authority_role": authority_role, "lifecycle_observed": lifecycle_observed,
  222|         "lifecycle_confirmed": "AWAITING_CONFIRMATION", "intent_confidence": intent_confidence,
  223|         "classification_basis": classification_basis, "provenance": provenance or {},
  224|     }

### scripts.governance.nav_reconcile:_freshness_to_lifecycle  (scripts/governance/nav_reconcile.py:199-208)
  199| def _freshness_to_lifecycle(fresh: Any) -> str:
  200|     """Map a document Freshness token to a lifecycle observation (still AWAITING confirmation)."""
  201|     s = (str(fresh) or "").strip().lower()
  202|     if s in ("current", "fresh", "active"):
  203|         return "active_observed"
  204|     if s in ("stale", "outdated"):
  205|         return "stale_observed"
  206|     if s in ("historical", "archived", "superseded"):
  207|         return s
  208|     return "unknown"

### scripts.governance.nav_reconcile:_read_intent_tracker  (scripts/governance/nav_reconcile.py:264-283)
  264| def _read_intent_tracker(path: Path) -> tuple[list[dict], dict]:
  265|     """Read RESEARCH_SCRIPTS_INTENT_TRACKER.csv. Key = script_path (POSIX). INTENT_UNSTATED honored."""
  266|     version = _sha256_file(path) or "unknown"
  267|     arts: list[dict] = []
  268|     meta = {"present": True, "file": path.name, "sha256": version, "rows": 0, "key": "script_path"}
  269|     for i, r in enumerate(_read_csv(path), start=1):
  270|         sp = _norm_posix(r.get("script_path")) or f"script_row_{i}"
  271|         unstated = (str(r.get("status_hints") or "").strip().upper() == "INTENT_UNSTATED")
  272|         arts.append(_artifact(
  273|             artifact_id="NAV-SCRIPT:" + sp, artifact_type="script", original_path=sp,
  274|             source_inventory=SRC_INTENT_CSV, source_version=version,
  275|             declared_intent=r.get("intent"), lifecycle_observed=r.get("status_hints"),
  276|             intent_confidence="intent_unstated" if unstated else "declared",
  277|             classification_basis=("INTENT_UNSTATED marker" if unstated else "author-declared intent"),
  278|             provenance={"primary_inputs": r.get("primary_inputs"),
  279|                         "primary_outputs": r.get("primary_outputs"),
  280|                         "related_id": r.get("related_episode_or_id"),
  281|                         "status_hints": r.get("status_hints")}))
  282|     meta["rows"] = len(arts)
  283|     return arts, meta

### scripts.governance.nav_reconcile:_read_business  (scripts/governance/nav_reconcile.py:286-337)
  286| def _read_business(path: Path) -> tuple[list[dict], dict, dict]:
  287|     """Read scripts_business_functionality.xlsx. File Name may be a bare basename -> flagged.
  288| 
  289|     Returns (artifacts, meta, by_full_path). We build a full POSIX path but FLAG rows whose
  290|     File Name lacks a slash so their downstream joins remain inferred (spec §10).
  291|     """
  292|     version = _sha256_file(path) or "unknown"
  293|     arts: list[dict] = []
  294|     by_path: dict[str, dict] = {}
  295|     meta = {"present": True, "file": path.name, "sha256": version, "rows": 0,
  296|             "key": "File Name", "basename_only": 0}
  297|     sheet = _first_present_sheet(path, ("Scripts Analysis", "Scripts", "Sheet1"))
  298|     if sheet is None:
  299|         meta["sheet_found"] = None
  300|         return arts, meta, by_path
  301|     meta["sheet"] = sheet
  302|     n = 0
  303|     for r in _iter_sheet(path, sheet):
  304|         raw = _norm_posix(r.get("File Name"))
  305|         if raw is None:
  306|             continue
  307|         n += 1
  308|         is_bare = "/" not in raw
  309|         full = raw if raw.startswith("scripts/") else "scripts/" + raw.lstrip("/")
  310|         if is_bare:
  311|             meta["basename_only"] += 1
  312|         declared = _row_get(r, "Summary of functionality", "Business Functionality", "Purpose")
  313|         disk = _row_get(r, "Disk present")
  314|         tracked = _row_get(r, "Git tracked")
  315|         observed = None
  316|         if disk or tracked:
  317|             observed = "disk_present=%s;git_tracked=%s" % (disk, tracked)
  318|         art = _artifact(
  319|             artifact_id="NAV-BIZ:" + full, artifact_type="script", original_path=full,
  320|             source_inventory=SRC_BUSINESS, source_version=version,
  321|             declared_intent=declared if _intent_confidence(declared) == "declared" else None,
  322|             lifecycle_observed=observed,
  323|             intent_confidence=_intent_confidence(declared),
  324|             classification_basis=("Summary of functionality" if _intent_confidence(declared) == "declared"
  325|                                   else "no Summary of functionality"),
  326|             provenance={"referred_files": _row_get(r, "Referred files", "Referred Files"),
  327|                         "raw_file_name": r.get("File Name"), "basename_only": is_bare,
  328|                         "semantic_id": _row_get(r, "Semantic ID"),
  329|                         "semantic_name": _row_get(r, "Semantic Name"),
  330|                         "filename_semantic_status": _row_get(r, "Filename Semantic Status"),
  331|                         "identity_tier": _jsonable(_row_get(r, "Identity Tier")),
  332|                         "identity_provenance": _row_get(r, "Identity Provenance"),
  333|                         "disk_present": disk, "git_tracked": tracked})
  334|         arts.append(art)
  335|         by_path.setdefault(full, art)
  336|     meta["rows"] = n
  337|     return arts, meta, by_path

### scripts.governance.nav_reconcile:_row_get  (scripts/governance/nav_reconcile.py:108-118)
  108| def _row_get(row: dict, *names: str) -> Any:
  109|     """Fetch a cell by exact header, then by case-insensitive header."""
  110|     for name in names:
  111|         if name in row and row[name] not in (None, ""):
  112|             return row[name]
  113|     folded = {str(k).casefold(): k for k in row}
  114|     for name in names:
  115|         key = folded.get(name.casefold())
  116|         if key is not None and row[key] not in (None, ""):
  117|             return row[key]
  118|     return None

### scripts.governance.nav_reconcile:_intent_confidence  (scripts/governance/nav_reconcile.py:99-105)
   99| def _intent_confidence(declared: Any) -> str:
  100|     """Declared only when the source cell has purpose text. Never default to declared."""
  101|     if declared is None:
  102|         return "intent_unstated"
  103|     if isinstance(declared, str) and not declared.strip():
  104|         return "intent_unstated"
  105|     return "declared"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.nav_reconcile:_sha256_file  scripts/governance/nav_reconcile.py:59  `def _sha256_file(path: Path) -> str | None:`
- scripts.governance.nav_reconcile:_clean  scripts/governance/nav_reconcile.py:82  `def _clean(v: Any) -> Any:`  - Trim strings; pass through None; stringify other scalars safely.
- scripts.governance.nav_reconcile:_first_present_sheet  scripts/governance/nav_reconcile.py:149  `def _first_present_sheet(path: Path, candidates: tuple[str, ...]) -> str | None:`  - Return the first sheet name among `candidates` present in the workbook.
- scripts.governance.nav_reconcile:_iter_sheet  scripts/governance/nav_reconcile.py:121  `def _iter_sheet(path: Path, sheet: str) -> Iterable[dict[str, Any]]:`  - Yield each data row of `sheet` as a header-keyed dict (header normalized).
- scripts.governance.nav_reconcile:_jsonable  scripts/governance/nav_reconcile.py:92  `def _jsonable(v: Any) -> Any:`  - Make a cell safe for the derived JSON index. Datetimes become text.
TRIVIAL (omitted, <= 4 lines): _read_csv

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


============================== PACKET D-0308 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0308 (tier D) - root scripts.governance.provenance_query:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _record_one -> _utc -> cmd_backfill [i] -> cmd_attest [i]
- Called from: scripts.governance.provenance_query:cmd_record, scripts.governance.provenance_query:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.provenance_query:_record_one  (scripts/governance/provenance_query.py:133-146)
  133| def _record_one(kind: str, sid: str, *, derive: bool, notes: str, dry_run: bool) -> str:
  134|     chain = R.resolve(kind, sid)
  135|     slots = chain.bindings_by_slot()
  136|     if derive:
  137|         slots = D.merged_slots(chain, D.derive(kind, sid, chain))
  138|     record = build_record(
  139|         timestamp=_utc(), subject_type=kind, subject_id=sid,
  140|         source_path=chain.source_path, source_sha256=chain.source_sha256,
  141|         slots=slots, notes=notes,
  142|     )
  143|     if not dry_run:
  144|         append_record(record)
  145|     return f"{record['record_id']}  chain_class={record['chain_class']} " \
  146|            f"complete={record['chain_complete']}"

### scripts.governance.provenance_query:cmd_backfill  (scripts/governance/provenance_query.py:157-191)
  157| def cmd_backfill(dry_run: bool, by: str | None) -> int:
  158|     """One record per subject that has at least one binding. Idempotent by construction.
  159| 
  160|     A subject already carrying an identical chain is SKIPPED rather than re-appended: append-only
  161|     means a second run must be a no-op, not a duplicate.
  162|     """
  163|     written = skipped = empty = 0
  164|     for kind, sid in R.all_subjects():
  165|         if by and kind != by.upper():
  166|             continue
  167|         chain = R.resolve(kind, sid)
  168|         slots = D.merged_slots(chain, D.derive(kind, sid, chain))
  169|         if not any(slots.get(s) for s in SLOTS):
  170|             empty += 1
  171|             continue
  172|         candidate = build_record(
  173|             timestamp=_utc(), subject_type=kind, subject_id=sid,
  174|             source_path=chain.source_path, source_sha256=chain.source_sha256,
  175|             slots=slots,
  176|             notes="MPA v1 backfill: EXPLICIT from the record itself, DERIVED by named rule. "
  177|                   "Never EXPLICIT-by-backfill.",
  178|         )
  179|         existing = current_record(kind, sid)
  180|         if existing and existing.get("slots") == candidate["slots"]:
  181|             skipped += 1
  182|             continue
  183|         if not dry_run:
  184|             append_record(candidate)
  185|         written += 1
  186|     verb = "would append" if dry_run else "appended"
  187|     print(f"backfill: {verb} {written}, skipped {skipped} unchanged, "
  188|           f"{empty} subject(s) with nothing to bind (recorded as UNKNOWN by omission)")
  189|     if dry_run:
  190|         print("  [DRY-RUN] ledger untouched")
  191|     return 0

### scripts.governance.provenance_query:cmd_attest  (scripts/governance/provenance_query.py:194-217)
  194| def cmd_attest(token: str, slot: str, target: str, basis: str, authority: str,
  195|                by_whom: str, dry_run: bool) -> int:
  196|     kind, sid = _split(token)
  197|     if slot not in SLOTS:
  198|         raise SystemExit(f"--slot must be one of {list(SLOTS)}")
  199|     chain = R.resolve(kind, sid)
  200|     binding = D.attestation_binding(
  201|         slot=slot, target_id=target, by=by_whom, utc=_utc(),
  202|         basis=basis, authority=authority,
  203|     )
  204|     slots = chain.bindings_by_slot()
  205|     slots[slot] = [binding] if slot == "evidence" else binding
  206|     record = build_record(
  207|         timestamp=_utc(), subject_type=kind, subject_id=sid,
  208|         source_path=chain.source_path, source_sha256=chain.source_sha256,
  209|         slots=slots,
  210|         notes=f"ATTESTED binding on {slot} — a claim someone stands behind, not a derivation.",
  211|     )
  212|     if not dry_run:
  213|         append_record(record)
  214|     print(f"{record['record_id']}  chain_class={record['chain_class']} (ATTESTED propagates)")
  215|     if dry_run:
  216|         print("  [DRY-RUN] nothing appended")
  217|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- governance.provenance_resolver:resolve  src/governance/provenance_resolver.py:488  `def resolve(subject_type: str, subject_id: str) -> ChainResult:`
- governance.provenance_derivation:merged_slots  src/governance/provenance_derivation.py:282  `def merged_slots(chain: R.ChainResult, derived: dict[str, Any]) -> dict[str, Any]:`  - EXPLICIT bindings from the chain, plus DERIVED ones only where the chain had none.
- governance.provenance_derivation:derive  src/governance/provenance_derivation.py:243  `def derive(subject_type: str, subject_id: str,`  - Return {slot: binding|[bindings]} for slots the EXPLICIT pass left empty. Never EXPLICIT.
- governance.provenance_record:build_record  src/governance/provenance_record.py:271  `def build_record(`  - Assemble a validated record. `chain_class`/`chain_complete` are DERIVED, never supplied.
- governance.provenance_record:append_record  src/governance/provenance_record.py:369  `def append_record(record: Mapping[str, Any], path: Optional[Path] = None) -> None:`  - Append one validated record. Append-only — a correction is a NEW record, never an edit.
- governance.provenance_resolver:ChainResult.bindings_by_slot  src/governance/provenance_resolver.py:111  `def bindings_by_slot(self) -> dict[str, Any]:`  - Shape accepted by provenance_record.build_record.
- governance.provenance_resolver:all_subjects  src/governance/provenance_resolver.py:500  `def all_subjects() -> list[tuple[str, str]]:`  - Every subject the four record systems currently contain.
- governance.provenance_record:current_record  src/governance/provenance_record.py:410  `def current_record(subject_type: str, subject_id: str,`  - The newest record for a subject, or None. Append-only means last wins.
- scripts.governance.provenance_query:_split  scripts/governance/provenance_query.py:48  `def _split(token: str) -> tuple[str, str]:`
- governance.provenance_derivation:attestation_binding  src/governance/provenance_derivation.py:295  `def attestation_binding(*, slot: str, target_id: str, by: str, utc: str,`  - Build one ATTESTED binding. All four attestation fields are required and validated.
TRIVIAL (omitted, <= 4 lines): _utc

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


============================== PACKET D-0309 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0309 (tier D) - root scripts.governance.provenance_query:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> cmd_subject -> _split -> _print_chain -> cmd_coverage -> cmd_unresolved -> cmd_ledger -> cmd_record
- Called from: scripts.governance.provenance_query:cmd_attest

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.provenance_query:main  (scripts/governance/provenance_query.py:231-272)
  231| def main(argv: list[str] | None = None) -> int:
  232|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  233|     ap.add_argument("--subject", help="SUBJECT_TYPE:ID, e.g. FINDING:F-092")
  234|     ap.add_argument("--coverage", action="store_true")
  235|     ap.add_argument("--unresolved", action="store_true")
  236|     ap.add_argument("--ledger", action="store_true")
  237|     ap.add_argument("--record", help="SUBJECT_TYPE:ID — append one record")
  238|     ap.add_argument("--backfill", action="store_true")
  239|     ap.add_argument("--attest", help="SUBJECT_TYPE:ID — append one ATTESTED binding")
  240|     ap.add_argument("--slot", choices=list(SLOTS))
  241|     ap.add_argument("--target")
  242|     ap.add_argument("--basis", default="")
  243|     ap.add_argument("--authority", default="")
  244|     ap.add_argument("--by", help="attestor for --attest, or subject-type filter for reads")
  245|     ap.add_argument("--derive", action="store_true", help="include DERIVED bindings")
  246|     ap.add_argument("--notes", default="")
  247|     ap.add_argument("--dry-run", action="store_true")
  248|     args = ap.parse_args(argv)
  249| 
  250|     if args.subject:
  251|         return cmd_subject(args.subject, args.derive)
  252|     if args.coverage:
  253|         return cmd_coverage(args.by)
  254|     if args.unresolved:
  255|         return cmd_unresolved(args.by)
  256|     if args.ledger:
  257|         return cmd_ledger()
  258|     if args.record:
  259|         return cmd_record(args.record, args.derive, args.notes, args.dry_run)
  260|     if args.backfill:
  261|         return cmd_backfill(args.dry_run, args.by)
  262|     if args.attest:
  263|         for required in ("slot", "target", "basis", "authority", "by"):
  264|             if not getattr(args, required):
  265|                 raise SystemExit(
  266|                     f"--attest requires --{required} — an attestation records who, when, on what "
  267|                     f"basis, and under whose authority"
  268|                 )
  269|         return cmd_attest(args.attest, args.slot, args.target, args.basis,
  270|                           args.authority, args.by, args.dry_run)
  271|     ap.print_help()
  272|     return 1

### scripts.governance.provenance_query:cmd_subject  (scripts/governance/provenance_query.py:77-84)
   77| def cmd_subject(token: str, derive: bool) -> int:
   78|     kind, sid = _split(token)
   79|     chain = R.resolve(kind, sid)
   80|     derived = D.derive(kind, sid, chain) if derive else None
   81|     _print_chain(chain, derived)
   82|     existing = current_record(kind, sid)
   83|     print(f"  ledger      {'recorded ' + existing['record_id'] if existing else 'no record yet'}")
   84|     return 0

### scripts.governance.provenance_query:_print_chain  (scripts/governance/provenance_query.py:59-74)
   59| def _print_chain(chain: R.ChainResult, derived: dict | None = None) -> None:
   60|     print(f"{chain.subject_type} {chain.subject_id}")
   61|     print(f"  source      {chain.source_path}")
   62|     for slot in SLOTS:
   63|         r = chain.slots[slot]
   64|         mark = _STATUS_MARK.get(r.status, "?  ")
   65|         extra = ""
   66|         if derived and slot in derived:
   67|             v = derived[slot]
   68|             b = v[0] if isinstance(v, list) else v
   69|             extra = f"  [+DERIVED {b['derivation']['rule_id']}]"
   70|         print(f"  {mark}{slot:<10} {r.summary}{extra}")
   71|         for blocker in r.blockers:
   72|             print(f"       ! {blocker}")
   73|     print(f"  chain_class {chain.chain_class}   complete={chain.chain_complete}")
   74|     print(f"  NOTE        {chain.authority_note}")

### scripts.governance.provenance_query:cmd_coverage  (scripts/governance/provenance_query.py:87-113)
   87| def cmd_coverage(by: str | None) -> int:
   88|     """Class histogram, never a single percentage — see MPA §H tension 3."""
   89|     from collections import Counter
   90| 
   91|     per_slot: dict[str, Counter] = {s: Counter() for s in SLOTS}
   92|     chains: Counter = Counter()
   93|     total = 0
   94|     for kind, sid in R.all_subjects():
   95|         if by and kind != by.upper():
   96|             continue
   97|         total += 1
   98|         chain = R.resolve(kind, sid)
   99|         for slot in SLOTS:
  100|             per_slot[slot][chain.slots[slot].status] += 1
  101|         chains[chain.chain_class] += 1
  102| 
  103|     scope = by.upper() if by else "ALL"
  104|     print(f"provenance coverage — {scope} ({total} subjects)")
  105|     print(f"  {'slot':<12}{'RESOLVED':>10}{'DANGLING':>10}{'UNRESOLVED':>12}")
  106|     for slot in SLOTS:
  107|         c = per_slot[slot]
  108|         print(f"  {slot:<12}{c['RESOLVED']:>10}{c['DANGLING']:>10}{c['UNRESOLVED']:>12}")
  109|     print("  chain_class histogram: " + ", ".join(
  110|         f"{k}={v}" for k, v in sorted(chains.items())) or "  (none)")
  111|     print("  NOTE: a class histogram, deliberately not one percentage — ATTESTED is the weakest "
  112|           "non-UNKNOWN class and propagates, so coverage cannot be inflated by attesting.")
  113|     return 0

### scripts.governance.provenance_query:cmd_unresolved  (scripts/governance/provenance_query.py:116-130)
  116| def cmd_unresolved(by: str | None) -> int:
  117|     rows = []
  118|     for kind, sid in R.all_subjects():
  119|         if by and kind != by.upper():
  120|             continue
  121|         chain = R.resolve(kind, sid)
  122|         missing = [s for s in SLOTS if chain.slots[s].status == "UNRESOLVED"]
  123|         if missing:
  124|             rows.append((kind, sid, missing))
  125|     print(f"{len(rows)} subject(s) with an unresolved slot — the gap list IS the result")
  126|     for kind, sid, missing in rows[:200]:
  127|         print(f"  {kind:<10} {sid:<52} missing: {','.join(missing)}")
  128|     if len(rows) > 200:
  129|         print(f"  ... {len(rows) - 200} more")
  130|     return 0

### scripts.governance.provenance_query:cmd_ledger  (scripts/governance/provenance_query.py:220-228)
  220| def cmd_ledger() -> int:
  221|     rows = list(iter_records())
  222|     print(f"{LEDGER.relative_to(_ROOT)}: {len(rows)} record(s)")
  223|     from collections import Counter
  224|     print("  chain_class: " + ", ".join(
  225|         f"{k}={v}" for k, v in sorted(Counter(r["chain_class"] for r in rows).items())))
  226|     print("  complete:    " + ", ".join(
  227|         f"{k}={v}" for k, v in sorted(Counter(str(r["chain_complete"]) for r in rows).items())))
  228|     return 0

### scripts.governance.provenance_query:cmd_record  (scripts/governance/provenance_query.py:149-154)
  149| def cmd_record(token: str, derive: bool, notes: str, dry_run: bool) -> int:
  150|     kind, sid = _split(token)
  151|     print(_record_one(kind, sid, derive=derive, notes=notes, dry_run=dry_run))
  152|     if dry_run:
  153|         print("  [DRY-RUN] nothing appended")
  154|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.provenance_query:cmd_backfill  scripts/governance/provenance_query.py:157  `def cmd_backfill(dry_run: bool, by: str | None) -> int:`  - One record per subject that has at least one binding. Idempotent by construction.
- scripts.governance.provenance_query:cmd_attest  scripts/governance/provenance_query.py:194  `def cmd_attest(token: str, slot: str, target: str, basis: str, authority: str,`
- governance.provenance_resolver:resolve  src/governance/provenance_resolver.py:488  `def resolve(subject_type: str, subject_id: str) -> ChainResult:`
- governance.provenance_derivation:derive  src/governance/provenance_derivation.py:243  `def derive(subject_type: str, subject_id: str,`  - Return {slot: binding|[bindings]} for slots the EXPLICIT pass left empty. Never EXPLICIT.
- governance.provenance_record:current_record  src/governance/provenance_record.py:410  `def current_record(subject_type: str, subject_id: str,`  - The newest record for a subject, or None. Append-only means last wins.
- governance.provenance_resolver:all_subjects  src/governance/provenance_resolver.py:500  `def all_subjects() -> list[tuple[str, str]]:`  - Every subject the four record systems currently contain.
- governance.provenance_record:iter_records  src/governance/provenance_record.py:381  `def iter_records(path: Optional[Path] = None) -> Iterator[dict]:`  - Yield non-meta records in append order. A missing ledger yields nothing.
- scripts.governance.provenance_query:_record_one  scripts/governance/provenance_query.py:133  `def _record_one(kind: str, sid: str, *, derive: bool, notes: str, dry_run: bool) -> str:`
TRIVIAL (omitted, <= 4 lines): _split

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


============================== PACKET D-0333 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0333 (tier D) - root scripts.governance.validation_access_cli:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.validation_access_cli:main  (scripts/governance/validation_access_cli.py:36-101)
   36| def main(argv: list[str] | None = None) -> int:
   37|     ap = argparse.ArgumentParser(
   38|         description="VA-XAUUSD-M15 validation access — dual surface S→I→F→E"
   39|     )
   40|     ap.add_argument(
   41|         "--live-story",
   42|         action="store_true",
   43|         help="Re-run live six-layer story binding (slower) instead of INDEX.json",
   44|     )
   45|     ap.add_argument(
   46|         "--live-impl",
   47|         action="store_true",
   48|         help="Re-run full XAUUSD implementation harness (slow); default uses freeze artifact",
   49|     )
   50|     ap.add_argument(
   51|         "--no-pack",
   52|         action="store_true",
   53|         help="Surface A only — do not write Surface B evidence pack",
   54|     )
   55|     ap.add_argument(
   56|         "--root",
   57|         type=Path,
   58|         default=_ROOT,
   59|         help="Repository root (default: auto)",
   60|     )
   61|     args = ap.parse_args(argv)
   62| 
   63|     result = run_ladder(
   64|         args.root,
   65|         live_story=bool(args.live_story),
   66|         live_impl=bool(args.live_impl),
   67|     )
   68| 
   69|     # Surface A
   70|     report = format_cli_report(result)
   71|     print(report)
   72| 
   73|     pack_dir = None
   74|     if not args.no_pack:
   75|         pack_dir = write_evidence_pack(result, args.root)
   76|         print(f"[Surface B] evidence pack → {pack_dir}")
   77|         print(f"[Surface A] CLI summary also at {pack_dir / 'ladder_cli.md'}")
   78| 
   79|     # Exit codes: 0 if ladder completed without FAIL/ERROR/BLOCKED hard stop
   80|     # E=OPEN is success for access layer
   81|     hard = result.overall_status.startswith("BLOCKED") or any(
   82|         result.overall_status.endswith(x) for x in ("_FAIL", "_ERROR")
   83|     ) or result.overall_status in ("FAIL", "ERROR")
   84|     # also check rung hard fails
   85|     for code in ("S", "I", "F", "E"):
   86|         st = result.rungs[code].status
   87|         if st in ("FAIL", "ERROR") or st.startswith("BLOCKED"):
   88|             # E OPEN is fine; F PARTIAL is fine for access exit 0 if overall ladder_complete*
   89|             if code == "E" and st == "OPEN":
   90|                 continue
   91|             if code == "F" and st == "PARTIAL":
   92|                 continue
   93|             if st.startswith("BLOCKED") or st in ("FAIL", "ERROR"):
   94|                 hard = True
   95|                 break
   96|     # Prefer overall_status semantics
   97|     if result.overall_status.startswith("LADDER_COMPLETE"):
   98|         hard = False
   99|     if result.overall_status == "PASS":
  100|         hard = False
  101|     return 1 if hard else 0
STUBS (callees outside this flow - signature + first docstring line only)
- validation_access.ladder:run_ladder  src/validation_access/ladder.py:488  `def run_ladder(`  - Run S→I→F→E with gating. Optional *_fn hooks for tests.
- validation_access.surfaces:format_cli_report  src/validation_access/surfaces.py:30  `def format_cli_report(result: LadderResult) -> str:`
- validation_access.surfaces:write_evidence_pack  src/validation_access/surfaces.py:100  `def write_evidence_pack(result: LadderResult, root: Path) -> Path:`  - Write separated evidence pack. Returns pack directory.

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


============================== PACKET D-0345 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0345 (tier D) - root scripts.maintenance.check_consolidation_due:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> evaluate -> _gather -> _default_memory_dir -> _report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.check_consolidation_due:main  (scripts/maintenance/check_consolidation_due.py:95-107)
   95| def main(argv: list[str] | None = None) -> int:
   96|     ap = argparse.ArgumentParser(description="Advisory: is the loaded substrate due for consolidation?")
   97|     for name, (thr, _) in _SIGNALS.items():
   98|         ap.add_argument(f"--{name.replace('_', '-')}-max", type=int, default=thr,
   99|                         dest=f"{name}_max", help=f"{name} threshold (default {thr})")
  100|     ap.add_argument("--memory-dir", type=Path, default=None, help="override memory dir location")
  101|     ap.add_argument("--strict", action="store_true", help="exit 1 if any signal is DUE (CI gate)")
  102|     args = ap.parse_args(argv)
  103| 
  104|     thresholds = {name: getattr(args, f"{name}_max") for name in _SIGNALS}
  105|     signals = evaluate(_gather(args.memory_dir), thresholds)
  106|     n_due = _report(signals)
  107|     return 1 if (args.strict and n_due) else 0

### scripts.maintenance.check_consolidation_due:evaluate  (scripts/maintenance/check_consolidation_due.py:53-61)
   53| def evaluate(counts: dict[str, int | None], thresholds: dict[str, int]) -> list[Signal]:
   54|     """Pure: a Signal per known metric. DUE iff a measured count strictly exceeds its threshold."""
   55|     out: list[Signal] = []
   56|     for name, (default_thr, remedy) in _SIGNALS.items():
   57|         thr = thresholds.get(name, default_thr)
   58|         count = counts.get(name)
   59|         due = count is not None and count > thr
   60|         out.append(Signal(name, count, thr, due, remedy))
   61|     return out

### scripts.maintenance.check_consolidation_due:_gather  (scripts/maintenance/check_consolidation_due.py:70-78)
   70| def _gather(memory_dir: Path | None) -> dict[str, int | None]:
   71|     log_n = len(_MARKER_RE.findall(_LOG.read_text(encoding="utf-8"))) if _LOG.exists() else 0
   72|     find_n = len(_INDEX_ROW_RE.findall(_CLAUDE_MD.read_text(encoding="utf-8"))) if _CLAUDE_MD.exists() else 0
   73|     arch_n = len(list(Path().glob(_ARCHIVE_GLOB)))
   74|     mem_n: int | None = None
   75|     md = memory_dir or _default_memory_dir()
   76|     if md.is_dir():
   77|         mem_n = sum(1 for p in md.glob("*.md") if p.name != "MEMORY.md")
   78|     return {"session_log": log_n, "findings": find_n, "memory": mem_n, "archive": arch_n}

### scripts.maintenance.check_consolidation_due:_report  (scripts/maintenance/check_consolidation_due.py:81-92)
   81| def _report(signals: list[Signal]) -> int:
   82|     due = [s for s in signals if s.due]
   83|     print("Consolidation check (advisory):")
   84|     for s in signals:
   85|         shown = "n/a" if s.count is None else f"{s.count}/{s.threshold}"
   86|         tag = "DUE " if s.due else ("--- " if s.count is None else "OK  ")
   87|         line = f"  {tag}{s.name:<12} {shown}"
   88|         if s.due:
   89|             line += f"  → {s.remedy}"
   90|         print(line)
   91|     print(f"\n{len(due)} signal(s) due." if due else "\nNothing due — substrate is lean.")
   92|     return len(due)
TRIVIAL (omitted, <= 4 lines): _default_memory_dir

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


============================== PACKET D-0347 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0347 (tier D) - root scripts.maintenance.check_session_log_commit:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _staged_paths -> _staged_log_text [i]
- Called from: scripts.maintenance.check_session_log_commit:main

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.check_session_log_commit:_staged_paths  (scripts/maintenance/check_session_log_commit.py:102-107)
  102| def _staged_paths() -> list[str]:
  103|     out = subprocess.run(
  104|         ["git", "diff", "--cached", "--name-only"],
  105|         capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
  106|     ).stdout
  107|     return [ln for ln in out.splitlines() if ln.strip()]

### scripts.maintenance.check_session_log_commit:_staged_log_text  (scripts/maintenance/check_session_log_commit.py:110-119)
  110| def _staged_log_text() -> str:
  111|     """The STAGED content of the session log (what is actually being committed), with fallbacks."""
  112|     blob = subprocess.run(
  113|         ["git", "show", f":{_LOG_PATH}"],
  114|         capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
  115|     )
  116|     if blob.returncode == 0 and blob.stdout:
  117|         return blob.stdout
  118|     p = Path(_LOG_PATH)
  119|     return p.read_text(encoding="utf-8") if p.exists() else ""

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


============================== PACKET D-0357 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0357 (tier D) - root scripts.maintenance.verify_archive_manifests:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _backfill -> _verify
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.verify_archive_manifests:main  (scripts/maintenance/verify_archive_manifests.py:54-61)
   54| def main(argv: list[str] | None = None) -> int:
   55|     ap = argparse.ArgumentParser(prog="verify_archive_manifests", description=__doc__.splitlines()[0])
   56|     ap.add_argument("--json", action="store_true", help="emit the verify report as JSON")
   57|     sub = ap.add_subparsers(dest="cmd")
   58|     bf = sub.add_parser("backfill", help="account for archived files that have no manifest row")
   59|     bf.add_argument("--apply", action="store_true", help="append the rows (default: dry run)")
   60|     args = ap.parse_args(argv)
   61|     return _backfill(args) if args.cmd == "backfill" else _verify(args)

### scripts.maintenance.verify_archive_manifests:_backfill  (scripts/maintenance/verify_archive_manifests.py:41-51)
   41| def _backfill(args: argparse.Namespace) -> int:
   42|     plan = am.backfill_rows(ROOT)
   43|     total = sum(len(v) for v in plan.values())
   44|     for target, rows in sorted(plan.items()):
   45|         print(f"{target.relative_to(ROOT).as_posix()}: {len(rows)} row(s)")
   46|         for r in rows:
   47|             print(f"  {r['action']:22s} {r['archive_path']}  <- {r['original_path'] or '?'}")
   48|         if args.apply:
   49|             am.append_rows(target, rows)
   50|     print(f"{'appended' if args.apply else 'would append'} {total} row(s)")
   51|     return 0

### scripts.maintenance.verify_archive_manifests:_verify  (scripts/maintenance/verify_archive_manifests.py:27-38)
   27| def _verify(args: argparse.Namespace) -> int:
   28|     rep = am.verify(ROOT)
   29|     if args.json:
   30|         print(json.dumps(rep.as_dict(), indent=2))
   31|     else:
   32|         print(f"manifests={rep.manifests} rows={rep.rows} archive_files={rep.archive_files} "
   33|               f"violations={len(rep.violations)} warnings={len(rep.warnings)}")
   34|         for v in rep.violations:
   35|             print(f"  VIOLATION {v}")
   36|         for w in rep.warnings:
   37|             print(f"  warning   {w}")
   38|     return 0 if rep.ok else 1
STUBS (callees outside this flow - signature + first docstring line only)
- governance.archive_manifest:backfill_rows  src/governance/archive_manifest.py:351  `def backfill_rows(root: Path = _ROOT) -> dict[Path, list[dict]]:`  - Rows that would account for every untracked archive file (dry computation, no writes).
- governance.archive_manifest:append_rows  src/governance/archive_manifest.py:296  `def append_rows(manifest: Path, rows: Iterable[dict]) -> int:`  - Append rows (canonical keys) to ``manifest``, keeping that file's own header schema.
- governance.archive_manifest:verify  src/governance/archive_manifest.py:225  `def verify(root: Path = _ROOT) -> Report:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10]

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


============================== PACKET D-0262 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0262 (tier D) - root scripts.data.prepare_data:parse_histdata
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): parse_histdata -> parse_binance [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.prepare_data:parse_histdata  (scripts/data/prepare_data.py:33-61)
   33| def parse_histdata(filepath: str) -> list[tuple]:
   34|     """
   35|     histdata.com ASCII M1 format:
   36|       YYYYMMDD HHMMSS,Open,High,Low,Close,Volume
   37|       20240101 070000,1.10427,1.10433,1.10423,1.10431,0
   38|     OR semicolon-separated with no volume:
   39|       20240101 070000;1.10427;1.10433;1.10423;1.10431;
   40|     """
   41|     rows = []
   42|     with open(filepath, newline="", encoding="utf-8-sig") as f:
   43|         for line in f:
   44|             line = line.strip()
   45|             if not line or line.startswith("Date") or line.startswith("date"):
   46|                 continue
   47|             # Handle both comma and semicolon delimiters
   48|             sep = ";" if ";" in line else ","
   49|             parts = line.split(sep)
   50|             if len(parts) < 5:
   51|                 continue
   52|             try:
   53|                 raw_dt = parts[0].strip()
   54|                 # Format: YYYYMMDD HHMMSS
   55|                 dt = datetime.strptime(raw_dt, "%Y%m%d %H%M%S")
   56|                 o, h, l, c = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
   57|                 v = float(parts[5]) if len(parts) > 5 and parts[5].strip() else 0.0
   58|                 rows.append((dt, o, h, l, c, v))
   59|             except (ValueError, IndexError):
   60|                 continue
   61|     return rows

### scripts.data.prepare_data:parse_binance  (scripts/data/prepare_data.py:64-101)
   64| def parse_binance(filepath: str) -> list[tuple]:
   65|     """
   66|     Binance klines CSV format:
   67|       open_time,open,high,low,close,volume,close_time,quote_volume,...
   68|       1704067200000,42000.0,42100.0,41900.0,42050.0,123.45,...
   69|     open_time is Unix ms timestamp UTC.
   70|     """
   71|     rows = []
   72|     with open(filepath, newline="", encoding="utf-8-sig") as f:
   73|         reader = csv.reader(f)
   74|         header = next(reader, None)
   75|         # Check if first row is header or data
   76|         if header and not header[0].strip().lstrip('-').isdigit():
   77|             pass  # actual header, already consumed
   78|         else:
   79|             if header:
   80|                 # First row was data
   81|                 try:
   82|                     ts_ms = int(header[0])
   83|                     dt = datetime.utcfromtimestamp(ts_ms / 1000)
   84|                     o, h, l, c = float(header[1]), float(header[2]), float(header[3]), float(header[4])
   85|                     v = float(header[5]) if len(header) > 5 else 0.0
   86|                     rows.append((dt, o, h, l, c, v))
   87|                 except (ValueError, IndexError):
   88|                     pass
   89| 
   90|         for parts in reader:
   91|             if not parts:
   92|                 continue
   93|             try:
   94|                 ts_ms = int(parts[0])
   95|                 dt    = datetime.utcfromtimestamp(ts_ms / 1000)
   96|                 o, h, l, c = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
   97|                 v = float(parts[5]) if len(parts) > 5 else 0.0
   98|                 rows.append((dt, o, h, l, c, v))
   99|             except (ValueError, IndexError):
  100|                 continue
  101|     return rows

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


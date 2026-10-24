
============================== PACKET B-0443 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0443 (tier B) - root semantics.market.zones:breaker_views
- Intended behaviour (spec):
  [semantics.market.zones] (authority: src/semantics/market/zones.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market ZONES MKT-Z01..Z05.
  - Lifecycle (FILLED is PROPOSED and is not emitted):
  - MKT-Z01 range ACTIVE -> REFOUNDED on MKT-E12 MKT-Z02 fvg ACTIVE -> TOUCHED; available_at = close of bar i+1 MKT-Z03 order_block ACTIVE -> TOUCHED -> BROKEN; one zone per break onset MKT-Z04 breaker FLIPPED -> TOUCHED; available_at = first bar the finder returns it MKT-Z05 ob_body_zone ACTIVE -> TOUCHED; available_at = first bar the finder returns it
  - Absence is `present=False` with low/high None. A zone that has been touched or broken stays present. The per-bar view is the most recently available zone of that type.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): breaker_views -> _finder_views -> _pid -> absent -> mitigation_views [i]
- Called from: semantics.market.zones:fvg_views, semantics.market.zones:order_block_views

CODE (only these functions are under review; STUBS are context only)
### semantics.market.zones:breaker_views  (src/semantics/market/zones.py:240-245)
  240| def breaker_views(bars: Sequence[Bar], *, k: int) -> tuple[MarketZone, ...]:
  241|     """MKT-Z04. Calls `find_active_breaker` on each prefix."""
  242|     return _finder_views(
  243|         bars, k=k, concept_id=BREAKER, finder=find_active_breaker,
  244|         initial=ZoneStatus.FLIPPED, touched=ZoneStatus.TOUCHED,
  245|     )

### semantics.market.zones:_finder_views  (src/semantics/market/zones.py:204-237)
  204| def _finder_views(bars: Sequence[Bar], *, k: int, concept_id: str, finder, initial: ZoneStatus,
  205|                   touched: ZoneStatus) -> tuple[MarketZone, ...]:
  206|     """Call `finder` on each prefix. Remember the zone after the finder stops returning it.
  207| 
  208|     `available_at` is the first bar the finder returns that zone, which for a breaker is the
  209|     close-through bar (the finder's own `formed_at_index` is the origin candle).
  210|     """
  211|     pid = _pid(concept_id, {"k": int(k)}, ("k",))
  212|     seq = list(bars)
  213|     remembered: Optional[tuple] = None
  214|     out: list[MarketZone] = []
  215|     for i, bar in enumerate(seq):
  216|         found = finder(seq[: i + 1], k)
  217|         if found is not None:
  218|             ident = (float(found.low), float(found.high), int(found.formed_at_index), bool(found.bullish))
  219|             if remembered is None or remembered[0] != ident:
  220|                 remembered = (ident, bar.index, initial)
  221|             else:
  222|                 remembered = (ident, remembered[1], initial)
  223|         elif remembered is not None:
  224|             ident, available_at, status = remembered
  225|             low, high, _formed, _bull = ident
  226|             if bar.index > available_at and gp.overlap(bar, low, high):
  227|                 status = touched
  228|             remembered = (ident, available_at, status)
  229|         if remembered is None or remembered[1] > bar.index:
  230|             out.append(absent(concept_id, pid))
  231|             continue
  232|         ident, available_at, status = remembered
  233|         low, high, formed, bull = ident
  234|         out.append(MarketZone(
  235|             concept_id, pid, True, status, low, high, formed, available_at, bullish=bull,
  236|         ))
  237|     return tuple(out)

### semantics.market.zones:mitigation_views  (src/semantics/market/zones.py:248-257)
  248| def mitigation_views(bars: Sequence[Bar], *, k: int) -> tuple[MarketZone, ...]:
  249|     """MKT-Z05. Calls `find_active_mitigation_block` on each prefix.
  250| 
  251|     A bar that touches the outer zone and the inner body on the same bar is not returned by
  252|     the finder, so this view stays absent for that case.
  253|     """
  254|     return _finder_views(
  255|         bars, k=k, concept_id=OB_BODY, finder=find_active_mitigation_block,
  256|         initial=ZoneStatus.ACTIVE, touched=ZoneStatus.TOUCHED,
  257|     )
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.geometry:overlap  src/semantics/geometry.py:50  `def overlap(bar: Bar, zone_low: float, zone_high: float) -> bool:`  - GP-05 (edges inclusive) = features.smc._geometry.is_mitigated.
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
TRIVIAL (omitted, <= 4 lines): _pid, absent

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


============================== PACKET B-0444 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0444 (tier B) - root semantics.registry:_unique_mapping
- Intended behaviour (spec):
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _unique_mapping -> validate_unmapped_shrink_only [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:_unique_mapping  (src/semantics/registry.py:74-81)
   74| def _unique_mapping(loader: _UniqueKeyLoader, node: yaml.MappingNode, deep: bool = False) -> dict:
   75|     seen: set = set()
   76|     for key_node, _value in node.value:
   77|         key = loader.construct_object(key_node, deep=deep)
   78|         if key in seen:
   79|             raise DuplicateKeyError(f"duplicate key {key!r} at line {key_node.start_mark.line + 1}")
   80|         seen.add(key)
   81|     return loader.construct_mapping(node, deep=deep)

### semantics.registry:validate_unmapped_shrink_only  (src/semantics/registry.py:457-470)
  457| def validate_unmapped_shrink_only(shards: Mapping[str, dict],
  458|                                   pinned: Mapping[str, Iterable[str]]) -> list[str]:
  459|     """V-11. A key that is not in the pinned list is growth and fails. Removals do not."""
  460|     problems = []
  461|     by_producer = {shard.get("producer_id"): shard for shard in shards.values()}
  462|     for producer, allowed in pinned.items():
  463|         shard = by_producer.get(producer)
  464|         if shard is None:
  465|             problems.append(f"unmapped pin: producer {producer!r} has no shard")
  466|             continue
  467|         extra = set(shard.get("unmapped") or {}) - set(allowed)
  468|         if extra:
  469|             problems.append(f"{producer}: unmapped grew by {sorted(extra)}")
  470|     return problems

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


============================== PACKET B-0445 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0445 (tier B) - root semantics.registry:validate_all
- Intended behaviour (spec):
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _resolve_domain -> _bound_value -> _in_domain [i] -> _v14_outcome [i] -> _identity_tuple [i] -> _v9 [i] -> _v10_crt [i] -> _covered
- Called from: semantics.registry:_param_problems, semantics.registry:_v10_parent, semantics.registry:validate_representations

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:_resolve_domain  (src/semantics/registry.py:147-154)
  147| def _resolve_domain(domain: Any, concepts: Mapping[str, dict]) -> Any:
  148|     if isinstance(domain, str) and domain not in ("int", "float") and "." in domain:
  149|         owner, field = domain.split(".", 1)
  150|         spec = ((concepts.get(owner) or {}).get("parameterization") or {}).get(field) or {}
  151|         inner = spec.get("domain")
  152|         if inner is not None:
  153|             return inner
  154|     return domain

### semantics.registry:_bound_value  (src/semantics/registry.py:194-201)
  194| def _bound_value(value: Any) -> Any:
  195|     """Concrete value a REP parameter binds to. A config reference is resolved first (I-2)."""
  196|     if _is_config_ref(value):
  197|         resolved = active_config_value(value)
  198|         if resolved is _MISSING or _is_config_ref(resolved):
  199|             return _MISSING
  200|         return resolved
  201|     return value

### semantics.registry:_in_domain  (src/semantics/registry.py:175-191)
  175| def _in_domain(value: Any, domain: Any) -> bool:
  176|     """A concrete value must be a domain member. A dotted config reference is a binding to
  177|     settings: it is accepted only if it resolves in the active config to a domain member."""
  178|     if _is_config_ref(value):
  179|         resolved = active_config_value(value)
  180|         return resolved is not _MISSING and not _is_config_ref(resolved) and _in_domain(resolved, domain)
  181|     if isinstance(domain, list):
  182|         return value in domain
  183|     if domain == "int":
  184|         return type(value) is int
  185|     if domain == "float":
  186|         return type(value) in (int, float)
  187|     if domain == "str":
  188|         return isinstance(value, str) and value != ""
  189|     if domain == "mapping":
  190|         return isinstance(value, dict)
  191|     return False

### semantics.registry:_v14_outcome  (src/semantics/registry.py:815-835)
  815| def _v14_outcome(where: str, rep: Mapping[str, Any]) -> list[str]:
  816|     """V-14. An OUTCOME representation names walk and basis (I-15). walk_params are not required."""
  817|     params = rep.get("parameterization") or {}
  818|     if not isinstance(params, dict):
  819|         return []
  820|     problems = []
  821|     if "walk" not in params:
  822|         problems.append(f"{where}: OUTCOME representation requires walk (I-15)")
  823|     if "basis" not in params:
  824|         problems.append(f"{where}: OUTCOME representation requires basis (I-15)")
  825|         return problems
  826|     basis = _bound_value(params.get("basis"))
  827|     if basis is _MISSING:
  828|         problems.append(f"{where}: OUTCOME basis does not resolve (I-15)")
  829|         return problems
  830|     cost = _bound_value(params["cost_model"]) if "cost_model" in params else _MISSING
  831|     if basis == "gross" and cost != "none":
  832|         problems.append(f"{where}: basis gross requires cost_model none (I-15)")
  833|     elif basis == "net" and cost in (_MISSING, "none", None):
  834|         problems.append(f"{where}: basis net requires a cost model other than none (I-15)")
  835|     return problems

### semantics.registry:_identity_tuple  (src/semantics/registry.py:343-349)
  343| def _identity_tuple(concept_id: str, rep: Mapping[str, Any], shard: Mapping[str, Any]) -> tuple:
  344|     params = rep.get("parameterization") or {}
  345|     encoding = rep.get("encoding")
  346|     if not isinstance(encoding, str):
  347|         encoding = json.dumps(encoding, sort_keys=True, default=str)
  348|     canonical = json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
  349|     return (concept_id, canonical, str(shard.get("producer_id")), encoding, str(shard.get("schema_version")))

### semantics.registry:_v9  (src/semantics/registry.py:396-420)
  396| def _v9(shard: Mapping[str, Any], canonical: Sequence[str]) -> list[str]:
  397|     problems = []
  398|     reps = shard.get("representations") or {}
  399|     raw = list(shard.get("raw_observations") or [])
  400|     unmapped = list(shard.get("unmapped") or [])
  401|     names = list(reps) + raw + unmapped
  402|     if len(names) != len(set(names)):
  403|         dup = sorted({n for n in names if names.count(n) > 1})
  404|         problems.append(f"feature_pipeline: name covered more than once: {dup}")
  405|     if set(names) != set(canonical):
  406|         missing = sorted(set(canonical) - set(names))
  407|         extra = sorted(set(names) - set(canonical))
  408|         if missing:
  409|             problems.append(f"feature_pipeline: canonical slots not covered: {missing}")
  410|         if extra:
  411|             problems.append(f"feature_pipeline: names that are not canonical slots: {extra}")
  412|     index = {name: i for i, name in enumerate(canonical)}
  413|     for name, rep in reps.items():
  414|         if name not in index or not isinstance(rep, dict):
  415|             continue
  416|         if rep.get("slot") != index[name]:
  417|             problems.append(
  418|                 f"feature_pipeline:{name}: slot {rep.get('slot')!r} != canonical index {index[name]}"
  419|             )
  420|     return problems

### semantics.registry:_v10_crt  (src/semantics/registry.py:429-444)
  429| def _v10_crt(shard: Mapping[str, Any]) -> list[str]:
  430|     """CRTState members, plus every field of Trade. A Trade.tp1_price[intent] key covers tp1_price."""
  431|     from dataclasses import fields
  432| 
  433|     from config_layer.crt_engine_v2 import Trade
  434| 
  435|     covered = _covered(shard)
  436|     trade_covered = set(covered)
  437|     for name in covered:
  438|         if isinstance(name, str) and name.startswith("Trade.tp1_price[") and name.endswith("]"):
  439|             trade_covered.add("Trade.tp1_price")
  440|     missing = [f"CRTState.{m.name}" for m in CRTState if f"CRTState.{m.name}" not in covered]
  441|     missing += [f"Trade.{field.name}" for field in fields(Trade) if f"Trade.{field.name}" not in trade_covered]
  442|     if missing:
  443|         return [f"crt_engine: members not covered: {missing}"]
  444|     return []
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:_is_config_ref  src/semantics/registry.py:143  `def _is_config_ref(value: Any) -> bool:`
- semantics.registry:active_config_value  src/semantics/registry.py:160  `def active_config_value(ref: str) -> Any:`  - Value of a dotted `section.key` reference in the ACTIVE_VERSION production config.
TRIVIAL (omitted, <= 4 lines): _covered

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


============================== PACKET B-0446 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0446 (tier B) - root semantics.registry:validate_all
- Intended behaviour (spec):
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _v10_parent -> validate_terminal_reasons [i] -> reset_reason_literals -> _is_reset_call -> _reason_node -> _enclosing_function -> _node_literals -> _assigned_literals
- Called from: semantics.registry:_returns_at, semantics.registry:validate_all, semantics.registry:validate_representations

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:_v10_parent  (src/semantics/registry.py:447-454)
  447| def _v10_parent(shard: Mapping[str, Any]) -> list[str]:
  448|     covered = _covered(shard)
  449|     missing = [f"HTFState.{m.name}" for m in HTFState if f"HTFState.{m.name}" not in covered]
  450|     missing += [f"ObjectiveStatus.{m.name}" for m in ObjectiveStatus
  451|                 if f"ObjectiveStatus.{m.name}" not in covered]
  452|     if missing:
  453|         return [f"parent_crt: members not covered: {missing}"]
  454|     return []

### semantics.registry:validate_terminal_reasons  (src/semantics/registry.py:720-757)
  720| def validate_terminal_reasons(doc: Mapping[str, Any], *, root: Optional[Path] = None) -> list[str]:
  721|     """Map shape plus V-12 (AST coverage of reset reasons)."""
  722|     problems: list[str] = []
  723|     entries = doc.get("entries")
  724|     if not isinstance(entries, list) or not entries:
  725|         return ["terminal_reason_map: entries must be a non-empty list"]
  726|     authorities = {a.value for a in TerminalAuthority}
  727|     classes = {c.value for c in TerminalClass}
  728|     for key, expected in (("authorities", authorities), ("classes", classes)):
  729|         declared = doc.get(key)
  730|         if not isinstance(declared, list) or set(declared) != expected or len(declared) != len(expected):
  731|             problems.append(f"terminal_reason_map: `{key}` must list exactly {sorted(expected)}")
  732|     for index, entry in enumerate(entries):
  733|         where = f"terminal entry[{index}]"
  734|         if not isinstance(entry, dict):
  735|             problems.append(f"{where}: must be a mapping")
  736|             continue
  737|         if entry.get("match") not in ("exact", "prefix"):
  738|             problems.append(f"{where}: match must be exact or prefix")
  739|         if not isinstance(entry.get("reason"), str) or not entry.get("reason"):
  740|             problems.append(f"{where}: reason must be a non-empty string")
  741|         if entry.get("authority") not in authorities:
  742|             problems.append(f"{where}: authority {entry.get('authority')!r} is not a terminal authority")
  743|         if entry.get("class") not in classes:
  744|             problems.append(f"{where}: class {entry.get('class')!r} is not a terminal class")
  745|         if not isinstance(entry.get("code"), str) or not entry.get("code"):
  746|             problems.append(f"{where}: code must be a non-empty string")
  747|     base = Path(root) if root else ROOT
  748|     for rel in _RESET_SOURCES:
  749|         path = base / rel
  750|         if root is not None and not path.exists() and rel in _OPTIONAL_RESET_SOURCES:
  751|             continue   # a synthetic `root` (tests) may carry only the two engine files
  752|         literals, unresolved = reset_reason_literals(path)
  753|         problems.extend(unresolved)
  754|         for text in literals:
  755|             if text and not _literal_covered(text, entries):
  756|                 problems.append(f"{path.name}: reset reason {text!r} matches no terminal entry")
  757|     return problems

### semantics.registry:reset_reason_literals  (src/semantics/registry.py:673-697)
  673| def reset_reason_literals(path: Path) -> tuple[list[str], list[str]]:
  674|     """(literals, unresolved descriptions) for one engine source file."""
  675|     module = ast.parse(path.read_text(encoding="utf-8"))
  676|     literals: list[str] = []
  677|     unresolved: list[str] = []
  678|     for node in ast.walk(module):
  679|         if isinstance(node, ast.Call) and _is_reset_call(node):
  680|             reason = _reason_node(node)
  681|             scope = _enclosing_function(module, node)
  682|             if reason is None:
  683|                 unresolved.append(f"{path.name}:{node.lineno}: reset_to_range has no reason argument")
  684|                 continue
  685|             bits, ok = _node_literals(reason, scope, module, 0)
  686|             literals.extend(bits)
  687|             if not ok:
  688|                 unresolved.append(f"{path.name}:{node.lineno}: unresolved reset_to_range reason")
  689|     for node in ast.walk(module):
  690|         if isinstance(node, ast.ClassDef) and node.name == "ResetLogic":
  691|             for item in node.body:
  692|                 if isinstance(item, ast.FunctionDef) and item.name == "should_reset":
  693|                     bits, ok = _returns_at(item, 1, module)
  694|                     literals.extend(bits)
  695|                     if not ok:
  696|                         unresolved.append(f"{path.name}: ResetLogic.should_reset reason did not resolve")
  697|     return literals, unresolved

### semantics.registry:_reason_node  (src/semantics/registry.py:657-663)
  657| def _reason_node(call: ast.Call) -> Optional[ast.AST]:
  658|     for keyword in call.keywords:
  659|         if keyword.arg == "reason":
  660|             return keyword.value
  661|     if len(call.args) >= 2:
  662|         return call.args[1]
  663|     return None

### semantics.registry:_enclosing_function  (src/semantics/registry.py:646-654)
  646| def _enclosing_function(module: ast.AST, call: ast.Call) -> ast.AST:
  647|     parents: dict[int, ast.AST] = {}
  648|     for node in ast.walk(module):
  649|         for child in ast.iter_child_nodes(node):
  650|             parents[id(child)] = node
  651|     current: Optional[ast.AST] = call
  652|     while current is not None and not isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
  653|         current = parents.get(id(current))
  654|     return current if current is not None else module

### semantics.registry:_node_literals  (src/semantics/registry.py:473-488)
  473| def _node_literals(node: ast.AST, func: ast.AST, module: ast.AST, depth: int) -> tuple[list[str], bool]:
  474|     if depth > 8:
  475|         return [], False
  476|     if isinstance(node, ast.Constant):
  477|         if isinstance(node.value, str):
  478|             return ([node.value] if node.value else []), True
  479|         return [], False
  480|     if isinstance(node, ast.JoinedStr):
  481|         if (node.values and isinstance(node.values[0], ast.Constant)
  482|                 and isinstance(node.values[0].value, str)):
  483|             text = node.values[0].value
  484|             return ([FStringFragment(text)] if text else []), True
  485|         return [], False
  486|     if isinstance(node, ast.Name):
  487|         return _assigned_literals(node.id, func, module, depth + 1)
  488|     return [], False

### semantics.registry:_assigned_literals  (src/semantics/registry.py:491-515)
  491| def _assigned_literals(name: str, func: ast.AST, module: ast.AST, depth: int) -> tuple[list[str], bool]:
  492|     found: list[str] = []
  493|     saw = False
  494|     unresolved = False
  495|     for node in ast.walk(func):
  496|         if not isinstance(node, ast.Assign) or len(node.targets) != 1:
  497|             continue
  498|         target = node.targets[0]
  499|         if isinstance(target, ast.Name) and target.id == name:
  500|             saw = True
  501|             bits, ok = _node_literals(node.value, func, module, depth)
  502|             found.extend(bits)
  503|             unresolved = unresolved or not ok
  504|         elif isinstance(target, ast.Tuple) and isinstance(node.value, ast.Call):
  505|             for index, elt in enumerate(target.elts):
  506|                 if isinstance(elt, ast.Name) and elt.id == name:
  507|                     saw = True
  508|                     bits, ok = _call_return_literals(node.value, index, func, module, depth)
  509|                     found.extend(bits)
  510|                     unresolved = unresolved or not ok
  511|     if not saw:
  512|         return [], False
  513|     if unresolved and not found:
  514|         return [], False
  515|     return found, True
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:_covered  src/semantics/registry.py:423  `def _covered(shard: Mapping[str, Any]) -> set[str]:`
- semantics.registry:_literal_covered  src/semantics/registry.py:700  `def _literal_covered(text: str, entries: Sequence[Mapping[str, Any]]) -> bool:`  - A plain literal is the whole runtime reason, so it must resolve through match_terminal.
- semantics.registry:_returns_at  src/semantics/registry.py:607  `def _returns_at(func: ast.FunctionDef, index: int, module: ast.AST,`
- semantics.registry:_call_return_literals  src/semantics/registry.py:574  `def _call_return_literals(call: ast.Call, index: int, scope: ast.AST, module: ast.AST,`
TRIVIAL (omitted, <= 4 lines): _is_reset_call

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


============================== PACKET B-0447 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0447 (tier B) - root semantics.registry:validate_all
- Intended behaviour (spec):
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _call_return_literals -> _resolve_call -> _class_of -> _constructed_class -> _attr_class -> _method -> _returns_at -> _imported_function
- Called from: semantics.registry:_assigned_literals, semantics.registry:reset_reason_literals

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:_call_return_literals  (src/semantics/registry.py:574-579)
  574| def _call_return_literals(call: ast.Call, index: int, scope: ast.AST, module: ast.AST,
  575|                           depth: int) -> tuple[list[str], bool]:
  576|     func = _resolve_call(call.func, scope, module)
  577|     if func is None:
  578|         return [], False
  579|     return _returns_at(func, index, module, depth)

### semantics.registry:_resolve_call  (src/semantics/registry.py:561-571)
  561| def _resolve_call(func: ast.AST, scope: ast.AST, module: ast.AST) -> Optional[ast.FunctionDef]:
  562|     if isinstance(func, ast.Attribute):
  563|         class_name = _class_of(func.value, scope, module)
  564|         if class_name is None:
  565|             return None
  566|         return _method(module, class_name, func.attr)
  567|     if isinstance(func, ast.Name):
  568|         for node in ast.walk(module):
  569|             if isinstance(node, ast.FunctionDef) and node.name == func.id:
  570|                 return node
  571|     return None

### semantics.registry:_class_of  (src/semantics/registry.py:544-549)
  544| def _class_of(expr: ast.AST, scope: ast.AST, module: ast.AST) -> Optional[str]:
  545|     if isinstance(expr, ast.Name):
  546|         return _constructed_class(expr.id, scope) or _constructed_class(expr.id, module)
  547|     if isinstance(expr, ast.Attribute):
  548|         return _attr_class(expr, module)
  549|     return None

### semantics.registry:_constructed_class  (src/semantics/registry.py:518-527)
  518| def _constructed_class(name: str, tree: ast.AST) -> Optional[str]:
  519|     for node in ast.walk(tree):
  520|         if not isinstance(node, ast.Assign) or len(node.targets) != 1:
  521|             continue
  522|         target = node.targets[0]
  523|         if isinstance(target, ast.Name) and target.id == name and isinstance(node.value, ast.Call):
  524|             func = node.value.func
  525|             if isinstance(func, ast.Name):
  526|                 return func.id
  527|     return None

### semantics.registry:_attr_class  (src/semantics/registry.py:530-541)
  530| def _attr_class(expr: ast.Attribute, module: ast.AST) -> Optional[str]:
  531|     if not (isinstance(expr.value, ast.Name) and expr.value.id == "self"):
  532|         return None
  533|     for node in ast.walk(module):
  534|         if not isinstance(node, ast.Assign) or len(node.targets) != 1:
  535|             continue
  536|         target = node.targets[0]
  537|         if (isinstance(target, ast.Attribute) and target.attr == expr.attr
  538|                 and isinstance(target.value, ast.Name) and target.value.id == "self"
  539|                 and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)):
  540|             return node.value.func.id
  541|     return None

### semantics.registry:_method  (src/semantics/registry.py:552-558)
  552| def _method(module: ast.AST, class_name: str, method: str) -> Optional[ast.FunctionDef]:
  553|     for node in ast.walk(module):
  554|         if isinstance(node, ast.ClassDef) and node.name == class_name:
  555|             for item in node.body:
  556|                 if isinstance(item, ast.FunctionDef) and item.name == method:
  557|                     return item
  558|     return None

### semantics.registry:_returns_at  (src/semantics/registry.py:607-643)
  607| def _returns_at(func: ast.FunctionDef, index: int, module: ast.AST,
  608|                 depth: int = 0) -> tuple[list[str], bool]:
  609|     found: list[str] = []
  610|     ok = True
  611|     saw = False
  612|     for node in ast.walk(func):
  613|         if not isinstance(node, ast.Return) or node.value is None:
  614|             continue
  615|         saw = True
  616|         value = node.value
  617|         if isinstance(value, ast.Call) and depth < 4:
  618|             # A returned call: follow it (same module first, then a `from ... import` binding).
  619|             target = _resolve_call(value.func, func, module)
  620|             if target is not None:
  621|                 bits, good = _returns_at(target, index, module, depth + 1)
  622|             else:
  623|                 imported = _imported_function(value.func, module)
  624|                 if imported is None:
  625|                     ok = False
  626|                     continue
  627|                 bits, good = _returns_at(imported[0], index, imported[1], depth + 1)
  628|             found.extend(bits)
  629|             ok = ok and good
  630|             continue
  631|         if isinstance(value, ast.Tuple):
  632|             if len(value.elts) <= index:
  633|                 ok = False
  634|                 continue
  635|             bits, good = _node_literals(value.elts[index], func, module, depth + 1)
  636|         elif index == 0:
  637|             bits, good = _node_literals(value, func, module, depth + 1)
  638|         else:
  639|             ok = False
  640|             continue
  641|         found.extend(bits)
  642|         ok = ok and good
  643|     return found, ok and saw

### semantics.registry:_imported_function  (src/semantics/registry.py:582-604)
  582| def _imported_function(func: ast.AST, module: ast.AST) -> Optional[tuple[ast.FunctionDef, ast.AST]]:
  583|     """`f` bound by `from pkg.mod import f` in `module` -> (f's FunctionDef, pkg.mod's tree).
  584| 
  585|     Only repo modules under src/ are followed. Lets the scanner see reasons that moved into a
  586|     shared rule module (e.g. ResetLogic.should_reset -> config_layer.reset_geometry, 2026-10-16).
  587|     """
  588|     if not isinstance(func, ast.Name):
  589|         return None
  590|     for node in ast.walk(module):
  591|         if not isinstance(node, ast.ImportFrom) or not node.module or node.level:
  592|             continue
  593|         for alias in node.names:
  594|             if (alias.asname or alias.name) != func.id:
  595|                 continue
  596|             path = ROOT / "src" / Path(*node.module.split(".")).with_suffix(".py")
  597|             if not path.is_file():
  598|                 return None
  599|             other = ast.parse(path.read_text(encoding="utf-8"))
  600|             for item in other.body:
  601|                 if isinstance(item, ast.FunctionDef) and item.name == alias.name:
  602|                     return item, other
  603|             return None
  604|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:_node_literals  src/semantics/registry.py:473  `def _node_literals(node: ast.AST, func: ast.AST, module: ast.AST, depth: int) -> tuple[list[str], bool]:`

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


============================== PACKET B-0448 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0448 (tier B) - root semantics.registry:validate_all
- Intended behaviour (spec):
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _literal_covered -> validate_role_status_untouched [i] -> validate_role_source -> _assigns_status -> validate_deferred_decisions [i] -> open_deferred_decisions -> validate_settled_decisions [i] -> validate_execution_never_moves_a_thesis [i]
- Called from: semantics.registry:validate_all, semantics.registry:validate_terminal_reasons, semantics.registry:warn_open_deferred_decisions

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:_literal_covered  (src/semantics/registry.py:700-717)
  700| def _literal_covered(text: str, entries: Sequence[Mapping[str, Any]]) -> bool:
  701|     """A plain literal is the whole runtime reason, so it must resolve through match_terminal.
  702| 
  703|     An f-string fragment is only the start of the runtime reason: it is covered by a `prefix`
  704|     entry that it starts with, or (best effort, the tail is a runtime value) by a `prefix`
  705|     entry that starts with it.
  706|     """
  707|     if not isinstance(text, FStringFragment):
  708|         try:
  709|             match_terminal(text, entries)
  710|             return True
  711|         except UnmatchedTerminalReason:
  712|             return False
  713|     for entry in entries:
  714|         token = str(entry.get("reason", ""))
  715|         if token and entry.get("match") == "prefix" and (text.startswith(token) or token.startswith(text)):
  716|             return True
  717|     return False

### semantics.registry:validate_role_status_untouched  (src/semantics/registry.py:866-877)
  866| def validate_role_status_untouched(root: Optional[Path] = None) -> list[str]:
  867|     """V-15. Scan src/semantics/trading and (slice 3) src/semantics/execution. A missing package is an error."""
  868|     problems = []
  869|     for package in _ROLE_SCANNED:
  870|         base = (Path(root) if root else ROOT) / "src" / "semantics" / package
  871|         if not base.is_dir():
  872|             problems.append(f"src/semantics/{package}: package missing (I-10)")
  873|             continue
  874|         for path in sorted(base.rglob("*.py")):
  875|             relative = path.relative_to(ROOT).as_posix()
  876|             problems.extend(validate_role_source(path.read_text(encoding="utf-8"), name=relative))
  877|     return problems

### semantics.registry:validate_role_source  (src/semantics/registry.py:838-850)
  838| def validate_role_source(source: str, *, name: str = "<source>") -> list[str]:
  839|     """V-15 on one source string. A dataclass keyword status= is not an assignment."""
  840|     tree = ast.parse(source)
  841|     problems = []
  842|     for node in ast.walk(tree):
  843|         if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "with_status":
  844|             problems.append(f"{name}:{node.lineno}: .with_status( call (I-10)")
  845|         if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
  846|             targets = node.targets if isinstance(node, ast.Assign) else [node.target]
  847|             for target in targets:
  848|                 if _assigns_status(target):
  849|                     problems.append(f"{name}:{node.lineno}: assignment to .status (I-10)")
  850|     return problems

### semantics.registry:_assigns_status  (src/semantics/registry.py:853-860)
  853| def _assigns_status(target: ast.AST) -> bool:
  854|     if isinstance(target, ast.Attribute):
  855|         return target.attr == "status"
  856|     if isinstance(target, (ast.Tuple, ast.List)):
  857|         return any(_assigns_status(elt) for elt in target.elts)
  858|     if isinstance(target, ast.Starred):
  859|         return _assigns_status(target.value)
  860|     return False

### semantics.registry:validate_deferred_decisions  (src/semantics/registry.py:961-978)
  961| def validate_deferred_decisions(concepts: Mapping[str, Any]) -> list[str]:
  962|     """V-16. slice_3 deferrals are an error once an ACCEPTED DECISION_EXECUTION concept exists."""
  963|     pending = open_deferred_decisions(concepts)
  964|     if not pending:
  965|         return []
  966|     accepted = any(
  967|         isinstance(rec, dict)
  968|         and rec.get("layer") == Layer.DECISION_EXECUTION.value
  969|         and rec.get("status") == ContractStatus.ACCEPTED.value
  970|         for rec in concepts.values()
  971|     )
  972|     if not accepted:
  973|         return []
  974|     return [
  975|         f"concept {item['concept_id']}: decide_in slice_3 is unsettled ({item.get('decision')}) "
  976|         "and layer DECISION_EXECUTION has an ACCEPTED concept (D2-2)"
  977|         for item in pending
  978|     ]

### semantics.registry:open_deferred_decisions  (src/semantics/registry.py:944-958)
  944| def open_deferred_decisions(concepts: Mapping[str, Any]) -> list[dict]:
  945|     """Divergences that still say decide_in slice_3 (D2-2). Loud until a later slice settles them."""
  946|     found = []
  947|     for cid, rec in concepts.items():
  948|         if not isinstance(rec, dict):
  949|             continue
  950|         for item in rec.get("divergences") or []:
  951|             if isinstance(item, dict) and item.get("decide_in") == "slice_3":
  952|                 found.append({
  953|                     "concept_id": cid,
  954|                     "decide_in": item.get("decide_in"),
  955|                     "decision": item.get("decision"),
  956|                     "surface": item.get("surface"),
  957|                 })
  958|     return found

### semantics.registry:validate_settled_decisions  (src/semantics/registry.py:1005-1016)
 1005| def validate_settled_decisions(concepts: Mapping[str, Any]) -> list[str]:
 1006|     """V-16 ext (A-10). A divergence that says decided_in must name its resolution."""
 1007|     problems = []
 1008|     for cid, rec in concepts.items():
 1009|         if not isinstance(rec, dict):
 1010|             continue
 1011|         for item in rec.get("divergences") or []:
 1012|             if isinstance(item, dict) and "decided_in" in item:
 1013|                 resolution = item.get("resolution")
 1014|                 if not isinstance(resolution, str) or not resolution.strip():
 1015|                     problems.append(f"concept {cid}: decided_in {item['decided_in']} has no resolution (A-10)")
 1016|     return problems

### semantics.registry:validate_execution_never_moves_a_thesis  (src/semantics/registry.py:906-915)
  906| def validate_execution_never_moves_a_thesis(root: Optional[Path] = None) -> list[str]:
  907|     """V-17. Scan src/semantics/execution. A missing package is an error."""
  908|     base = (Path(root) if root else ROOT) / "src" / "semantics" / "execution"
  909|     if not base.is_dir():
  910|         return ["src/semantics/execution: package missing (I-3)"]
  911|     problems = []
  912|     for path in sorted(base.rglob("*.py")):
  913|         relative = path.relative_to(ROOT).as_posix()
  914|         problems.extend(validate_execution_source(path.read_text(encoding="utf-8"), name=relative))
  915|     return problems
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:match_terminal  src/semantics/registry.py:118  `def match_terminal(reason: str, entries: Optional[Sequence[Mapping[str, Any]]] = None) -> dict:`  - Longest matching entry. Exact wins a tie of equal length. Unmatched raises.
- semantics.registry:validate_execution_source  src/semantics/registry.py:885  `def validate_execution_source(source: str, *, name: str = "<source>") -> list[str]:`  - V-17 on one source string: no thesis transition, no attribute assignment, no replace/setattr.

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


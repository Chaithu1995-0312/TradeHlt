
============================== PACKET A-0201 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0201 (tier A) - root features.registry.review_ledger:validate_review_ledger
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_review_ledger -> load_review_ledger -> _identity_names -> _declared_ids -> _node_aliases -> normalize
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.registry.review_ledger:validate_review_ledger  (src/features/registry/review_ledger.py:181-270)
  181| def validate_review_ledger(ledger: dict | None = None, ontology: dict | None = None) -> list[str]:
  182|     """Consistency of the ledger with itself and with the ontology's alias lists."""
  183|     from features.registry._loader import load_ontology
  184|     led = ledger if ledger is not None else load_review_ledger()
  185|     ont = ontology if ontology is not None else load_ontology()
  186|     problems: list[str] = []
  187|     names = _identity_names(ont)
  188|     declared = _declared_ids(ont)
  189|     overlaps = {frozenset(o["ids"]) for o in (led.get("known_name_overlaps") or [])}
  190| 
  191|     # 1. ontology-wide alias uniqueness: no name may resolve to two FM identities
  192|     owner: dict[str, set[str]] = {}
  193|     for fm, rec in names.items():
  194|         for n in rec["own"] | rec["aliases"]:
  195|             owner.setdefault(n, set()).add(fm)
  196|     for n, fms in sorted(owner.items()):
  197|         if len(fms) > 1 and frozenset(fms) not in overlaps:
  198|             problems.append(f"name {n!r} resolves to several identities {sorted(fms)} "
  199|                             "(not a declared known_name_overlap)")
  200| 
  201|     # 2. per-record schema + bindings
  202|     node_aliases = _node_aliases(ont)
  203|     accepted: dict[str, set[str]] = {}
  204|     seen: set[str] = set()
  205|     for rec in led.get("records") or []:
  206|         rid = rec.get("id")
  207|         where = f"record {rid}"
  208|         if rid in seen:
  209|             problems.append(f"{where}: duplicate id")
  210|         seen.add(rid)
  211|         if rec.get("collection") not in COLLECTION_STATUSES:
  212|             problems.append(f"{where}: collection {rec.get('collection')!r} not in {COLLECTION_STATUSES}")
  213|         sem = rec.get("semantic")
  214|         if sem not in SEMANTIC_STATUSES:
  215|             problems.append(f"{where}: semantic {sem!r} not in {SEMANTIC_STATUSES}")
  216|             continue
  217|         if rec.get("collection") == "ENTRY_NOT_SUPPLIED":
  218|             if sem != "NOT_APPLICABLE" or rec.get("exact_name") is not None:
  219|                 problems.append(f"{where}: an unsupplied cell carries no name and no semantic status")
  220|             continue
  221|         if sem == "NOT_APPLICABLE":
  222|             problems.append(f"{where}: NOT_APPLICABLE is only for unsupplied cells")
  223|         if not rec.get("exact_name"):
  224|             problems.append(f"{where}: submitted cell without exact_name")
  225|         if rec.get("normalized") != normalize(rec.get("exact_name") or ""):
  226|             problems.append(f"{where}: normalized {rec.get('normalized')!r} != normalize(exact_name)")
  227|         bound = rec.get("bound_id")
  228|         if sem == "UNRESOLVED":
  229|             if bound is not None:
  230|                 problems.append(f"{where}: UNRESOLVED must not bind (bound_id {bound!r})")
  231|             if not str(rec.get("blocker") or "").strip():
  232|                 problems.append(f"{where}: UNRESOLVED needs a blocker naming the missing information")
  233|             for r in rec.get("related_ids") or []:
  234|                 if r not in declared:
  235|                     problems.append(f"{where}: related id {r!r} is not declared in the ontology")
  236|             continue
  237|         if bound not in declared:
  238|             problems.append(f"{where}: bound_id {bound!r} is not declared in the ontology")
  239|             continue
  240|         if sem == "DISTINCT_IDENTITY" and bound == rec.get("fm_id"):
  241|             problems.append(f"{where}: DISTINCT_IDENTITY must bind to a different identity")
  242|         if sem in ("ALIAS_OF_EXISTING", "DISTINCT_IDENTITY"):
  243|             if rec["normalized"] not in node_aliases.get(bound, set()):
  244|                 problems.append(f"{where}: {rec['normalized']!r} missing from {bound} aliases")
  245|             accepted.setdefault(rec["normalized"], set()).add(bound)
  246|         if sem == "CONTEXT_BOUND":
  247|             if not str(rec.get("alias_withheld") or "").strip() or not str(rec.get("rationale") or "").strip():
  248|                 problems.append(f"{where}: CONTEXT_BOUND needs a rationale and an alias_withheld reason")
  249|         if sem == "CANONICAL_NAME" and rec["normalized"] not in names.get(bound, {}).get("own", set()):
  250|             problems.append(f"{where}: CANONICAL_NAME but {rec['normalized']!r} is not {bound}'s key")
  251| 
  252|     # 3. one accepted name -> one identity; an UNRESOLVED or withheld name is never an alias
  253|     for n, ids in accepted.items():
  254|         if len(ids) > 1:
  255|             problems.append(f"accepted name {n!r} bound to several identities {sorted(ids)}")
  256|     for rec in led.get("records") or []:
  257|         if rec.get("semantic") in ("UNRESOLVED", "CONTEXT_BOUND"):
  258|             n = rec.get("normalized")
  259|             hit = sorted(i for i, al in node_aliases.items() if n in al)
  260|             if hit:
  261|                 problems.append(f"record {rec.get('id')}: {rec['semantic'].lower()} name {n!r} "
  262|                                 f"is an alias of {hit}")
  263| 
  264|     # 4. unkeyed material is preserved, never bound
  265|     for u in led.get("unkeyed") or []:
  266|         if u.get("semantic") != "UNRESOLVED" or u.get("bound_id") is not None:
  267|             problems.append(f"unkeyed {u.get('id')}: must stay UNRESOLVED and unbound")
  268|         if not str(u.get("blocker") or "").strip() or not str(u.get("text") or "").strip():
  269|             problems.append(f"unkeyed {u.get('id')}: needs verbatim text and a blocker")
  270|     return problems

### features.registry.review_ledger:_identity_names  (src/features/registry/review_ledger.py:130-143)
  130| def _identity_names(ont: dict) -> dict[str, dict[str, set[str]]]:
  131|     """{fm_id: {"own": {key, vector_key}, "aliases": {...}}} over every FM-bearing section."""
  132|     out: dict[str, dict[str, set[str]]] = {}
  133|     for section in _FM_SECTIONS:
  134|         for key, spec in (ont.get(section) or {}).items():
  135|             if not isinstance(spec, dict) or not str(spec.get("id", "")).startswith("FM-"):
  136|                 continue
  137|             rec = out.setdefault(spec["id"], {"own": set(), "aliases": set()})
  138|             rec["own"].add(key)
  139|             vk = (spec.get("lineage") or {}).get("vector_key") or spec.get("vector_key")
  140|             if isinstance(vk, str) and vk:
  141|                 rec["own"].add(vk)
  142|             rec["aliases"].update(str(a) for a in (spec.get("aliases") or []))
  143|     return out

### features.registry.review_ledger:_declared_ids  (src/features/registry/review_ledger.py:164-178)
  164| def _declared_ids(ont: dict) -> set[str]:
  165|     ids: set[str] = set()
  166| 
  167|     def walk(node):
  168|         if isinstance(node, dict):
  169|             i = node.get("id")
  170|             if isinstance(i, str) and re.match(r"^(FM|SEM|UNK)-\d+$", i):
  171|                 ids.add(i)
  172|             for v in node.values():
  173|                 walk(v)
  174|         elif isinstance(node, list):
  175|             for v in node:
  176|                 walk(v)
  177|     walk(ont)
  178|     return ids

### features.registry.review_ledger:_node_aliases  (src/features/registry/review_ledger.py:146-161)
  146| def _node_aliases(ont: dict) -> dict[str, set[str]]:
  147|     """{id: aliases} for every FM / SEM / UNK node that declares an `aliases` list."""
  148|     out: dict[str, set[str]] = {}
  149| 
  150|     def walk(node):
  151|         if isinstance(node, dict):
  152|             i = node.get("id")
  153|             if isinstance(i, str) and re.match(r"^(FM|SEM|UNK)-\d+$", i):
  154|                 out.setdefault(i, set()).update(str(a) for a in (node.get("aliases") or []))
  155|             for v in node.values():
  156|                 walk(v)
  157|         elif isinstance(node, list):
  158|             for v in node:
  159|                 walk(v)
  160|     walk(ont)
  161|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
TRIVIAL (omitted, <= 4 lines): load_review_ledger, normalize

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
walk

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


============================== PACKET A-0202 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0202 (tier A) - root features.resolver_supply:SupplyPlan.keys
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SupplyPlan.keys -> build_resolver_supply [i] -> plan_supply -> _fingerprint -> build_supply_rows
- Called from: charts.resolver_overlay:build_and_cache, scripts.research.run_crt_state_on_mt5_xauusd:main

CODE (only these functions are under review; STUBS are context only)
### features.resolver_supply:build_resolver_supply  (src/features/resolver_supply.py:248-257)
  248| def build_resolver_supply(
  249|     resolver,
  250|     enriched,
  251|     vectors,
  252|     *,
  253|     nan_policy: str = "propagate",
  254| ) -> tuple[list[dict[str, float]], dict]:
  255|     """Convenience: plan then build. The single entry point callers should use."""
  256|     plan = plan_supply(resolver, enriched.columns, nan_policy=nan_policy)
  257|     return build_supply_rows(enriched, vectors, plan)

### features.resolver_supply:plan_supply  (src/features/resolver_supply.py:133-177)
  133| def plan_supply(
  134|     resolver,
  135|     enriched_columns: Iterable[str],
  136|     *,
  137|     nan_policy: str = "propagate",
  138| ) -> SupplyPlan:
  139|     """Resolve which keys come from the vector and which from the enriched frame.
  140| 
  141|     Fails closed when the consumer requires a ``when:``-named feature that is
  142|     neither canonical nor present in the enriched frame -- previously that
  143|     surfaced only as a state that silently never fired.
  144|     """
  145|     if nan_policy not in _NAN_POLICIES:
  146|         raise ResolverSupplyError(
  147|             f"nan_policy must be one of {_NAN_POLICIES}, got {nan_policy!r}"
  148|         )
  149| 
  150|     canon = tuple(CANONICAL_FEATURES)
  151|     cols = set(enriched_columns)
  152|     required = set(resolver.required_when_features)
  153|     waived = set(resolver.waived_when_features)
  154| 
  155|     from_vector = tuple(canon)
  156|     non_vector_required = sorted((required - set(canon)) - waived)
  157| 
  158|     missing = [n for n in non_vector_required if n not in cols]
  159|     if missing:
  160|         raise ResolverSupplyError(
  161|             "enriched frame cannot satisfy the resolver's supply contract; "
  162|             f"missing non-vector `when:`-named feature(s): {missing}. "
  163|             "These are produced by FeaturePipeline as intermediates -- a caller "
  164|             "that fabricates them (e.g. `enriched[col] = 0`) manufactures a "
  165|             "confident state where there was no evidence. Supply them, or name "
  166|             "them in the resolver's allow_missing_when_features."
  167|         )
  168| 
  169|     from_enriched = tuple(non_vector_required)
  170|     return SupplyPlan(
  171|         supply_set_id=SUPPLY_SET_ID,
  172|         from_vector=from_vector,
  173|         from_enriched=from_enriched,
  174|         fingerprint=_fingerprint(from_vector, from_enriched, nan_policy),
  175|         nan_policy=nan_policy,
  176|         stats={},
  177|     )

### features.resolver_supply:_fingerprint  (src/features/resolver_supply.py:119-130)
  119| def _fingerprint(from_vector: Sequence[str], from_enriched: Sequence[str], nan_policy: str) -> str:
  120|     payload = json.dumps(
  121|         {
  122|             "supply_set_id": SUPPLY_SET_ID,
  123|             "from_vector": sorted(from_vector),
  124|             "from_enriched": sorted(from_enriched),
  125|             "nan_policy": nan_policy,
  126|         },
  127|         sort_keys=True,
  128|         separators=(",", ":"),
  129|     )
  130|     return hashlib.sha256(payload.encode("utf-8")).hexdigest()

### features.resolver_supply:build_supply_rows  (src/features/resolver_supply.py:180-245)
  180| def build_supply_rows(
  181|     enriched,
  182|     vectors,
  183|     plan: SupplyPlan,
  184| ) -> tuple[list[dict[str, float]], dict]:
  185|     """Build one supply dict per bar, plus a stats block for the run manifest.
  186| 
  187|     ``vectors`` is authoritative for every canonical name. ``enriched`` supplies
  188|     only the non-vector ``when:``-named features. Row i of ``vectors`` and row i
  189|     of ``enriched`` correspond because ``finalize()`` reset the index before
  190|     ``build_feature_vector()`` read the same frame.
  191|     """
  192|     n = len(enriched)
  193|     if vectors is None or len(vectors) != n:
  194|         raise ResolverSupplyError(
  195|             f"vectors/enriched length mismatch: {None if vectors is None else len(vectors)} "
  196|             f"vs {n}. They must come from the same FeaturePipeline.run() call."
  197|         )
  198|     width = len(plan.from_vector)
  199|     if vectors.shape[1] != width:
  200|         raise ResolverSupplyError(
  201|             f"vector width {vectors.shape[1]} != {width} canonical features. "
  202|             "Schema drift between the pipeline and features.feature_schema."
  203|         )
  204| 
  205|     enriched_cols = {name: enriched[name].to_numpy() for name in plan.from_enriched}
  206|     nan_counts = {name: 0 for name in plan.from_enriched}
  207|     zero_policy = plan.nan_policy == "zero"
  208| 
  209|     rows: list[dict[str, float]] = []
  210|     for i in range(n):
  211|         row = {name: float(vectors[i][j]) for j, name in enumerate(plan.from_vector)}
  212|         for name, arr in enriched_cols.items():
  213|             val = arr[i]
  214|             try:
  215|                 fval = float(val)
  216|             except (TypeError, ValueError):
  217|                 fval = math.nan
  218|             if math.isnan(fval):
  219|                 nan_counts[name] += 1
  220|                 if zero_policy:
  221|                     fval = 0.0
  222|             row[name] = fval
  223|         rows.append(row)
  224| 
  225|     total_nan = sum(nan_counts.values())
  226|     if total_nan:
  227|         logger.warning(
  228|             "[resolver_supply] %d NaN value(s) in non-vector features %s under "
  229|             "nan_policy=%s. These are NOT canonical, so finalize() did not drop "
  230|             "their rows.",
  231|             total_nan,
  232|             {k: v for k, v in nan_counts.items() if v},
  233|             plan.nan_policy,
  234|         )
  235| 
  236|     stats = {
  237|         "supply_set_id": plan.supply_set_id,
  238|         "supply_fingerprint": plan.fingerprint,
  239|         "nan_policy": plan.nan_policy,
  240|         "rows": n,
  241|         "keys_from_vector": len(plan.from_vector),
  242|         "keys_from_enriched": list(plan.from_enriched),
  243|         "nan_counts": nan_counts,
  244|     }
  245|     return rows, stats
TRIVIAL (omitted, <= 4 lines): SupplyPlan.keys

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


============================== PACKET A-0203 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0203 (tier A) - root features.reward_bracket:reward_risk_clears
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): reward_risk_clears
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.reward_bracket:reward_risk_clears  (src/features/reward_bracket.py:12-17)
   12| def reward_risk_clears(entry, stop, target, multiple) -> bool:
   13|     """True when reward/risk is at least `multiple`. False when the risk distance is 0."""
   14|     risk = abs(entry - stop)
   15|     if risk == 0:
   16|         return False
   17|     return abs(target - entry) / risk >= multiple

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


============================== PACKET A-0204 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0204 (tier A) - root features.schema_validator:validate_vector
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_vector
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.schema_validator:validate_vector  (src/features/schema_validator.py:63-82)
   63| def validate_vector(vector: list, schema: tuple) -> None:
   64|     """
   65|     Validate a feature vector has the correct length.
   66| 
   67|     Args:
   68|         vector: ordered list of feature values (from build_feature_vector)
   69|         schema: CANONICAL_FEATURES tuple from features.feature_schema
   70| 
   71|     Raises:
   72|         AssertionError if length does not match.
   73|         TypeError if vector is not a list.
   74|     """
   75|     if not isinstance(vector, list):
   76|         raise TypeError(f"Feature vector must be list, got {type(vector).__name__}")
   77| 
   78|     expected_len = len(schema)
   79|     if len(vector) != expected_len:
   80|         raise AssertionError(
   81|             f"Feature vector length mismatch: expected {expected_len}, got {len(vector)}"
   82|         )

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


============================== PACKET A-0205 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0205 (tier A) - root features.semantic_equivalence:main
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _present -> feature_definition_hash -> _sha -> _canon -> _blank_behavior [i] -> contract_hash [i] -> audit [i] -> _load_json
- Called from: features.semantic_equivalence:_behavior, features.semantic_equivalence:_definition_from_spec, features.semantic_equivalence:_normalize_implementation, features.semantic_equivalence:build_contract, features.semantic_equivalence:check_consumer

CODE (only these functions are under review; STUBS are context only)
### features.semantic_equivalence:_present  (src/features/semantic_equivalence.py:106-112)
  106| def _present(spec: Mapping, key: str) -> Any:
  107|     value = spec.get(key)
  108|     if value is None or value == "" or value == [] or value == {}:
  109|         return UNMAPPED
  110|     if isinstance(value, str):
  111|         return _norm_text(value)
  112|     return value

### features.semantic_equivalence:feature_definition_hash  (src/features/semantic_equivalence.py:174-179)
  174| def feature_definition_hash(definition: Mapping) -> str:
  175|     """Hash behavior fields and concept_id. Names and sibling order are excluded."""
  176|     payload = {"concept_id": definition.get("concept_id", UNMAPPED)}
  177|     for field in BEHAVIOR_FIELDS:
  178|         payload[field] = definition.get(field, UNMAPPED)
  179|     return _sha(payload)

### features.semantic_equivalence:contract_hash  (src/features/semantic_equivalence.py:276-294)
  276| def contract_hash(contract: Mapping) -> str:
  277|     """Deterministic hash of order plus every behavior field. Not a name hash."""
  278|     rows = []
  279|     for feature in contract["features"]:
  280|         rows.append(
  281|             {
  282|                 "vector_index": feature.get("vector_index"),
  283|                 "slot_name": feature.get("slot_name"),
  284|                 "definition_hash": feature.get("definition_hash")
  285|                 or feature_definition_hash(feature),
  286|             }
  287|         )
  288|     payload = {
  289|         "contract_id": contract["contract_id"],
  290|         "contract_version": contract["contract_version"],
  291|         "schema_prefix_order": list(contract["schema_prefix_order"]),
  292|         "features": rows,
  293|     }
  294|     return _sha(payload)

### features.semantic_equivalence:audit  (src/features/semantic_equivalence.py:705-784)
  705| def audit(*, contract: Optional[Mapping] = None) -> dict:
  706|     """Per-edge status. Manifest consumers are preserved as their own edges."""
  707|     contract = contract or build_contract()
  708|     manifest = _load_json(_MANIFEST_PATH)
  709|     overlay = _load_json(_BRANCH_PATH)
  710|     edges = []
  711|     for consumer in manifest.get("consumers") or []:
  712|         edges.append(
  713|             {
  714|                 "branch_id": f"manifest:{consumer.get('consumer')}",
  715|                 "parent_consumer": consumer.get("consumer"),
  716|                 "role": consumer.get("type"),
  717|                 "entrypoint": consumer.get("entrypoint"),
  718|                 "preserved_verdict": consumer.get("compatibility_verdict"),
  719|                 "status": "UNVERIFIED",
  720|                 "reason": (
  721|                     "binding-manifest row preserved; its feature list and verdict "
  722|                     "are not semantic equivalence"
  723|                 ),
  724|                 "evidence": [
  725|                     {
  726|                         "path": str(_MANIFEST_PATH.relative_to(_REPO)).replace("\\", "/"),
  727|                         "kind": "manifest",
  728|                     }
  729|                 ],
  730|                 "surface_names": consumer.get("features") or [],
  731|             }
  732|         )
  733|     for edge in overlay.get("edges") or []:
  734|         if edge.get("vector_order") is not None:
  735|             checked = check_vector(
  736|                 edge["vector_order"],
  737|                 contract=contract,
  738|                 implementations=edge.get("implementations"),
  739|                 evidence=edge.get("evidence"),
  740|             )
  741|             result = {
  742|                 "status": checked["status"],
  743|                 "reason": checked.get("reason"),
  744|             }
  745|         else:
  746|             result = check_consumer(
  747|                 edge["surface_name"],
  748|                 contract=contract,
  749|                 implementation=edge.get("implementation"),
  750|                 evidence=edge.get("evidence"),
  751|                 concept_id=edge.get("concept_id"),
  752|                 transformation=edge.get("transformation"),
  753|             )
  754|         edges.append(
  755|             {
  756|                 "branch_id": edge["branch_id"],
  757|                 "parent_consumer": edge.get("parent_consumer"),
  758|                 "role": edge.get("role"),
  759|                 "entrypoint": edge.get("entrypoint"),
  760|                 "surface_name": edge.get("surface_name"),
  761|                 "concept_id": result.get("concept_id", edge.get("concept_id")),
  762|                 "status": result["status"],
  763|                 "reason": result.get("reason"),
  764|                 "evidence": edge.get("evidence") or [],
  765|                 "alias_used": result.get("alias_used", False),
  766|                 "resolved_by": result.get("resolved_by"),
  767|                 "note": edge.get("note"),
  768|             }
  769|         )
  770|     counts = {status: 0 for status in STATUSES}
  771|     for edge in edges:
  772|         counts[edge["status"]] = counts.get(edge["status"], 0) + 1
  773|     consistent = counts["MATCH"] == len(edges) and len(edges) > 0
  774|     return {
  775|         "contract_id": contract["contract_id"],
  776|         "contract_version": contract["contract_version"],
  777|         "contract_hash": contract["contract_hash"],
  778|         "schema_prefix_dim": contract["schema_prefix_dim"],
  779|         "schema_prefix_order": contract["schema_prefix_order"],
  780|         "architecture_semantically_consistent": consistent,
  781|         "economic_claims_allowed": False,
  782|         "counts": counts,
  783|         "edges": edges,
  784|     }
STUBS (callees outside this flow - signature + first docstring line only)
- features.semantic_equivalence:_norm_text  src/features/semantic_equivalence.py:92  `def _norm_text(value: Any) -> Any:`
- features.semantic_equivalence:build_contract  src/features/semantic_equivalence.py:182  `def build_contract() -> dict:`  - Build the versioned contract from the ontology. Does not invent formulas.
- features.semantic_equivalence:check_vector  src/features/semantic_equivalence.py:503  `def check_vector(`  - Width or order equality is not semantic compatibility.
- features.semantic_equivalence:check_consumer  src/features/semantic_equivalence.py:378  `def check_consumer(`  - Return exactly one conformance status for one consumer or producer claim.
TRIVIAL (omitted, <= 4 lines): _sha, _canon, _blank_behavior, _load_json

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


============================== PACKET A-0206 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0206 (tier A) - root features.semantic_equivalence:main
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _aggregate_status -> change_impact [i] -> _behavior_view -> require_artifact_compatible [i] -> evaluate_artifact_binding -> require_training_feature_contract [i]
- Called from: features.semantic_equivalence:check_vector, features.semantic_equivalence:write_reports, training.trade_net_v2:TradeNetV2._load_v2_envelope, training.trainer:load_gaussian_model, training.trainer:save_gaussian_model

CODE (only these functions are under review; STUBS are context only)
### features.semantic_equivalence:_aggregate_status  (src/features/semantic_equivalence.py:493-500)
  493| def _aggregate_status(statuses: Sequence[str]) -> str:
  494|     worst = "MATCH"
  495|     for status in statuses:
  496|         if status not in _AGGREGATE_RANK:
  497|             raise RuntimeError(f"checker produced {status!r}")
  498|         if _AGGREGATE_RANK[status] > _AGGREGATE_RANK[worst]:
  499|             worst = status
  500|     return worst

### features.semantic_equivalence:change_impact  (src/features/semantic_equivalence.py:787-835)
  787| def change_impact(audit_report: Mapping, contract: Optional[Mapping] = None) -> dict:
  788|     """Which branches a change to each concept would touch. Not a migration."""
  789|     contract = contract or build_contract()
  790|     index = _index_contract(contract)
  791|     impacts = []
  792|     for feature in contract["features"]:
  793|         concept_id = feature.get("concept_id")
  794|         name = feature.get("slot_name")
  795|         affected = []
  796|         for edge in audit_report["edges"]:
  797|             surface = edge.get("surface_name")
  798|             names = edge.get("surface_names") or []
  799|             hit = (
  800|                 edge.get("concept_id") == concept_id
  801|                 or surface == name
  802|                 or name in names
  803|                 or (surface in _READ_ALIASES and _READ_ALIASES[surface] == name)
  804|             )
  805|             if hit:
  806|                 affected.append(
  807|                     {
  808|                         "branch_id": edge["branch_id"],
  809|                         "status": edge["status"],
  810|                         "parent_consumer": edge.get("parent_consumer"),
  811|                     }
  812|                 )
  813|         impacts.append(
  814|             {
  815|                 "concept_id": concept_id,
  816|                 "slot_name": name,
  817|                 "vector_index": feature.get("vector_index"),
  818|                 "in_frozen_prefix": isinstance(feature.get("vector_index"), int)
  819|                 and feature["vector_index"] < SCHEMA_V2_FEATURE_DIM,
  820|                 "definition_hash": feature.get("definition_hash"),
  821|                 "definition_complete": _compare_fields(feature, _behavior_view(feature)) == "MATCH",
  822|                 "affected_branches": affected,
  823|             }
  824|         )
  825|     return {
  826|         "contract_hash": contract["contract_hash"],
  827|         "note": (
  828|             "A definition change moves definition_hash and contract_hash. "
  829|             "Branches listed here are the ones that would have to be re-checked. "
  830|             "This report does not migrate them."
  831|         ),
  832|         "unmapped_slot_count": sum(1 for row in impacts if row["concept_id"] == UNMAPPED),
  833|         "impacts": impacts,
  834|         "index_size": len(index["by_id"]),
  835|     }

### features.semantic_equivalence:require_artifact_compatible  (src/features/semantic_equivalence.py:633-648)
  633| def require_artifact_compatible(
  634|     feature_names: Sequence[str],
  635|     declared: Optional[Mapping],
  636|     *,
  637|     contract: Optional[Mapping] = None,
  638|     what: str = "model",
  639| ) -> dict:
  640|     """Fail closed unless the artifact binding status is MATCH."""
  641|     binding = evaluate_artifact_binding(feature_names, declared, contract=contract)
  642|     if binding["status"] != "MATCH":
  643|         raise FeatureSemanticIncompatible(
  644|             binding["status"],
  645|             f"{what} semantic binding is {binding['status']}: {binding['reason']}",
  646|             binding,
  647|         )
  648|     return binding

### features.semantic_equivalence:evaluate_artifact_binding  (src/features/semantic_equivalence.py:561-626)
  561| def evaluate_artifact_binding(
  562|     feature_names: Sequence[str],
  563|     declared: Optional[Mapping],
  564|     *,
  565|     contract: Optional[Mapping] = None,
  566| ) -> dict:
  567|     """Bind a serialized model to the contract.
  568| 
  569|     A declared hash equal to the current contract is still not MATCH while any
  570|     required definition field is UNMAPPED. Absent declaration is UNVERIFIED.
  571|     Dimension and alias resolution are ignored on purpose.
  572|     """
  573|     contract = contract or build_contract()
  574|     names = [str(name) for name in feature_names]
  575|     if not names:
  576|         return {
  577|             "status": "UNVERIFIED",
  578|             "reason": "artifact names no features; width is not semantic compatibility",
  579|             "feature_names": names,
  580|             "contract_hash": contract["contract_hash"],
  581|         }
  582|     if not declared:
  583|         return {
  584|             "status": "UNVERIFIED",
  585|             "reason": "artifact has no semantic contract; n_features and aliases are not compatibility",
  586|             "feature_names": names,
  587|             "contract_hash": contract["contract_hash"],
  588|         }
  589|     declared_hash = declared.get("contract_hash")
  590|     if declared_hash != contract["contract_hash"]:
  591|         return {
  592|             "status": "DRIFT",
  593|             "reason": "artifact semantic contract hash does not equal the current definition hash",
  594|             "declared_contract_hash": declared_hash,
  595|             "contract_hash": contract["contract_hash"],
  596|             "feature_names": names,
  597|         }
  598|     index = _index_contract(contract)
  599|     per_feature = []
  600|     for name in names:
  601|         if name in _READ_ALIASES:
  602|             # A read-side rename is not a reviewed transformation and is not proof.
  603|             per_feature.append(
  604|                 {
  605|                     "surface_name": name,
  606|                     "resolved_name": _READ_ALIASES[name],
  607|                     "status": "UNVERIFIED",
  608|                     "alias_is_not_proof": True,
  609|                 }
  610|             )
  611|             continue
  612|         slot = index["by_name"].get(name)
  613|         if slot is None or slot.get("concept_id") == UNMAPPED:
  614|             status = "UNMAPPED"
  615|         elif slot.get("concept_id") == AMBIGUOUS_TOKEN or slot.get("binding") == "AMBIGUOUS":
  616|             status = "AMBIGUOUS"
  617|         else:
  618|             # Same object on both sides. MATCH only when every behavior field is concrete.
  619|             status = _compare_fields(slot, _behavior_view(slot))
  620|         per_feature.append({"surface_name": name, "resolved_name": name, "status": status})
  621|     return {
  622|         "status": _aggregate_status(item["status"] for item in per_feature),
  623|         "reason": "artifact hash binds to this contract snapshot; unresolved definitions stay unresolved",
  624|         "contract_hash": contract["contract_hash"],
  625|         "features": per_feature,
  626|     }

### features.semantic_equivalence:require_training_feature_contract  (src/features/semantic_equivalence.py:651-698)
  651| def require_training_feature_contract(
  652|     feature_names: Sequence[str],
  653|     *,
  654|     contract: Optional[Mapping] = None,
  655| ) -> dict:
  656|     """Training entry point. Width-only matrices are not accepted here.
  657| 
  658|     Callers that still fit an unnamed matrix do not pass through this function.
  659|     A named training set loads only when every named feature is MATCH.
  660|     """
  661|     contract = contract or build_contract()
  662|     implementations = {}
  663|     index = _index_contract(contract)
  664|     for name in feature_names:
  665|         raw = str(name)
  666|         if raw in _READ_ALIASES:
  667|             raise FeatureSemanticIncompatible(
  668|                 "UNVERIFIED",
  669|                 f"training feature {raw!r} is a read-side alias of "
  670|                 f"{_READ_ALIASES[raw]!r}; an alias is not semantic equivalence",
  671|                 {"surface_name": raw, "alias_target": _READ_ALIASES[raw]},
  672|             )
  673|         slot = index["by_name"].get(raw)
  674|         if slot is None or slot.get("concept_id") in (UNMAPPED, AMBIGUOUS_TOKEN):
  675|             raise FeatureSemanticIncompatible(
  676|                 "UNMAPPED" if slot is None or slot.get("concept_id") == UNMAPPED else "AMBIGUOUS",
  677|                 f"training feature {raw!r} is not a unique contracted concept",
  678|             )
  679|         implementations[raw] = _behavior_view(slot)
  680|     for name in feature_names:
  681|         raw = str(name)
  682|         result = check_consumer(
  683|             raw,
  684|             contract=contract,
  685|             implementation=implementations[raw],
  686|             evidence=[{
  687|                 "path": "src/features/semantic_equivalence.py",
  688|                 "lines": "require_training_feature_contract",
  689|                 "kind": SOURCE_EVIDENCE,
  690|             }],
  691|         )
  692|         if result["status"] != "MATCH":
  693|             raise FeatureSemanticIncompatible(
  694|                 result["status"],
  695|                 f"training feature {raw} is {result['status']}: {result['reason']}",
  696|                 result,
  697|             )
  698|     return {"status": "MATCH", "n_features": len(list(feature_names))}
STUBS (callees outside this flow - signature + first docstring line only)
- features.semantic_equivalence:build_contract  src/features/semantic_equivalence.py:182  `def build_contract() -> dict:`  - Build the versioned contract from the ontology. Does not invent formulas.
- features.semantic_equivalence:_index_contract  src/features/semantic_equivalence.py:297  `def _index_contract(contract: Mapping) -> dict:`
- features.semantic_equivalence:_compare_fields  src/features/semantic_equivalence.py:334  `def _compare_fields(canonical: Mapping, implementation: Mapping) -> str:`  - One status for a field-by-field comparison. DRIFT outranks gaps.
- features.semantic_equivalence:FeatureSemanticIncompatible.__init__  src/features/semantic_equivalence.py:76  `def __init__(self, status: str, message: str, details: Optional[dict] = None):`
- features.semantic_equivalence:check_consumer  src/features/semantic_equivalence.py:378  `def check_consumer(`  - Return exactly one conformance status for one consumer or producer claim.
TRIVIAL (omitted, <= 4 lines): _behavior_view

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


EPIC-86 TIER D batch 07 (wave D1): 12 flows, ~1238 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0313 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0313 (tier D) - root scripts.governance.query_semantic_os:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _print
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.query_semantic_os:main  (scripts/governance/query_semantic_os.py:39-111)
   39| def main(argv: list[str] | None = None) -> int:
   40|     ap = argparse.ArgumentParser(description="Semantic OS query + closed claim grounding")
   41|     ap.add_argument("--validate", action="store_true", help="validate hand-authored YAML only")
   42|     ap.add_argument("--summary", action="store_true", help="registry + object counts")
   43|     ap.add_argument("--ask", metavar="QUESTION", help="closed question slug (authoritative/owner/...)")
   44|     ap.add_argument("--target", default="", help="question target (id, alias, or path)")
   45|     ap.add_argument("--ground", action="store_true", help="ground a typed claim")
   46|     ap.add_argument(
   47|         "--kind",
   48|         default="NOUN",
   49|         help="NOUN | RELATIONSHIP | IMPLEMENTATION | EVIDENCE | JSONL | CONCEPT | REPRESENTATION",
   50|     )
   51|     ap.add_argument(
   52|         "--token",
   53|         default="",
   54|         help="noun / path / evidence id / relation label; JSONL: stream path or "
   55|              "STR-* id (may be empty for a join-only call)",
   56|     )
   57|     ap.add_argument(
   58|         "--relation",
   59|         default="",
   60|         help="closed relation kind when --kind RELATIONSHIP; REQUIRED CC-* id when "
   61|              "--kind JSONL",
   62|     )
   63|     ap.add_argument("--source", default="", help="relationship source")
   64|     ap.add_argument("--dest", dest="target_rel", default="", help="relationship target")
   65|     ap.add_argument("--symbol", default="", help="optional implementation symbol")
   66|     ap.add_argument("--json", action="store_true", help="JSON output (default is also JSON)")
   67|     args = ap.parse_args(argv)
   68| 
   69|     if args.validate:
   70|         from governance.semantic_os import SemanticOSRegistry
   71| 
   72|         errors = SemanticOSRegistry.load().validate_all()
   73|         payload = {"ok": not errors, "error_count": len(errors), "errors": [str(e) for e in errors[:50]]}
   74|         _print(payload, True)
   75|         return 0 if not errors else 1
   76| 
   77|     if args.summary:
   78|         from governance.semantic_query import SemanticIndex
   79| 
   80|         idx = SemanticIndex.load()
   81|         _print(idx.summary(), True)
   82|         return 0
   83| 
   84|     if args.ask:
   85|         from governance.semantic_query import SemanticIndex
   86| 
   87|         idx = SemanticIndex.load()
   88|         answer = idx.answer(args.ask, args.target)
   89|         _print(answer.to_dict(), True)
   90|         return 0 if answer.verdict != "UNANSWERABLE" else 2
   91| 
   92|     if args.ground:
   93|         from governance.semantic_grounding import SemanticGrounder
   94| 
   95|         grounder = SemanticGrounder.load()
   96|         # kind=JSONL passes --token AS-IS: an omitted token is legal for a join-only call, and
   97|         # coalescing it to the CC id (as the other kinds do) would silently break that path.
   98|         jsonl = str(args.kind or "").strip().upper() == "JSONL"
   99|         hit = grounder.ground(
  100|             args.kind,
  101|             args.token if jsonl else (args.token or args.relation),
  102|             source=args.source,
  103|             target=args.target_rel or args.target,
  104|             symbol=args.symbol,
  105|             relation=args.relation,
  106|         )
  107|         _print(hit.to_dict(), True)
  108|         return 0 if hit.status == "GROUNDED" else 2
  109| 
  110|     ap.print_help()
  111|     return 2
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_query:SemanticIndex.answer  src/governance/semantic_query.py:293  `def answer(self, slug: str, target: str) -> Answer:`
- governance.semantic_grounding:SemanticGrounder.ground  src/governance/semantic_grounding.py:418  `def ground(`
TRIVIAL (omitted, <= 4 lines): _print

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.summary[12], ?.validate_all[5]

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


============================== PACKET D-0314 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0314 (tier D) - root scripts.governance.remap_registries_v6:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _sha256_bytes -> _remap -> _strip_feature_order
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-107: Two canonical feature names contradicted the values they carried; renamed at schema v6.0 with by-position value parity proved

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.remap_registries_v6:main  (scripts/governance/remap_registries_v6.py:110-205)
  110| def main(argv=None) -> int:
  111|     ap = argparse.ArgumentParser(description="Relabel stored feature_order names for schema v6.0.")
  112|     ap.add_argument("--check", action="store_true", help="verify only; write nothing")
  113|     args = ap.parse_args(argv)
  114| 
  115|     from features.feature_schema import CANONICAL_FEATURE_ORDER
  116| 
  117|     live = set(CANONICAL_FEATURE_ORDER)
  118|     exit_code = 0
  119| 
  120|     for path in TARGETS:
  121|         if not path.is_file():
  122|             print(f"[skip] {path.relative_to(_ROOT)} — not present")
  123|             continue
  124| 
  125|         original = path.read_text(encoding="utf-8")
  126|         before_sha = _sha256_bytes(original.encode("utf-8"))
  127|         data = json.loads(original)
  128| 
  129|         counter: dict = {}
  130|         remapped = _remap(data, counter)
  131| 
  132|         # The whole claim of this remap: nothing outside feature_order changed.
  133|         assert _strip_feature_order(data) == _strip_feature_order(remapped), (
  134|             f"{path.name}: a value outside feature_order moved — aborting"
  135|         )
  136| 
  137|         names: list[str] = []
  138| 
  139|         def _collect(node) -> None:
  140|             if isinstance(node, dict):
  141|                 for key, value in node.items():
  142|                     if key in NAME_LIST_KEYS and isinstance(value, list):
  143|                         names.extend(n for n in value if isinstance(n, str))
  144|                     else:
  145|                         _collect(value)
  146|             elif isinstance(node, list):
  147|                 for item in node:
  148|                     _collect(item)
  149| 
  150|         _collect(remapped)
  151|         still_missing = sorted({n for n in names if n not in live})
  152| 
  153|         rel = path.relative_to(_ROOT).as_posix()
  154|         print(f"{rel}")
  155|         print(f"  renamed        : {counter or '{} (already remapped)'}")
  156|         print(f"  names absent from live schema AFTER remap: {still_missing or 'none'}")
  157| 
  158|         if args.check:
  159|             continue
  160| 
  161|         if not counter:
  162|             print("  [skip write] nothing to rename")
  163|             continue
  164| 
  165|         payload = json.dumps(remapped, indent=2) + "\n"
  166|         path.write_text(payload, encoding="utf-8")
  167|         after_sha = _sha256_bytes(payload.encode("utf-8"))
  168|         print(f"  [OK] rewritten  sha {before_sha[:16]} -> {after_sha[:16]}")
  169| 
  170|         prov_path = path.with_name(path.stem + ".provenance.json")
  171|         prov = json.loads(prov_path.read_text(encoding="utf-8")) if prov_path.is_file() else {}
  172|         history = prov.get("remap_history") or []
  173|         history.append({
  174|             "program_id": PROGRAM_ID,
  175|             "change_id": CHANGE_ID,
  176|             "generated_by": "scripts/governance/remap_registries_v6.py",
  177|             "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  178|             "change_class": "ALIGNMENT_REMAP",
  179|             "_change_class_note": "Pure relabel inside feature_order. NOT a retrain: no weight, mu, "
  180|                                   "sigma, ordering or zone geometry changed — asserted by the script.",
  181|             "renames": {k: v for k, v in RENAMES.items() if k in counter},
  182|             "_renames_note": {
  183|                 "trend_strength->trend_strength_z": "The stored statistics always described the "
  184|                                                     "z-scored distribution: <=v5.0's "
  185|                                                     "compute_normalization overwrote trend_strength "
  186|                                                     "in place, so the trained numbers are the "
  187|                                                     "z-score's.",
  188|                 "candles_since_retest->candles_since_sweep": "The pipeline column always counted "
  189|                                                              "bars since the last liquidity sweep "
  190|                                                              "(FM-065).",
  191|             },
  192|             "sha256_before": before_sha,
  193|             "sha256_after": after_sha,
  194|             "names_absent_from_live_schema_after": still_missing,
  195|             "_absent_note": "Pre-existing SCHEMA-V4-VECTOR-MIGRATION residue (wick_size/macd_hist), "
  196|                             "untouched by this program by design.",
  197|             "authority": "NONE — alignment repair only (CLAUDE.md 6.5). Does not revalidate the "
  198|                          "model, does not clean PIT status, does not re-enable any gate.",
  199|         })
  200|         prov["remap_history"] = history
  201|         prov.setdefault("artifact", rel)
  202|         prov_path.write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")
  203|         print(f"  [OK] provenance {prov_path.relative_to(_ROOT).as_posix()}")
  204| 
  205|     return exit_code

### scripts.governance.remap_registries_v6:_remap  (scripts/governance/remap_registries_v6.py:75-98)
   75| def _remap(node, counter: dict) -> object:
   76|     """Recursively relabel strings inside any feature-name list. Everything else is copied.
   77| 
   78|     Two keys carry ordered feature-name lists: `feature_order` (zone/zone-gate registries) and
   79|     `feature_schema` (gaussian registry). Both are positional, so only the LABELS move.
   80|     """
   81|     if isinstance(node, dict):
   82|         out = {}
   83|         for key, value in node.items():
   84|             if key in NAME_LIST_KEYS and isinstance(value, list):
   85|                 relabelled = []
   86|                 for name in value:
   87|                     if isinstance(name, str) and name in RENAMES:
   88|                         counter[name] = counter.get(name, 0) + 1
   89|                         relabelled.append(RENAMES[name])
   90|                     else:
   91|                         relabelled.append(name)
   92|                 out[key] = relabelled
   93|             else:
   94|                 out[key] = _remap(value, counter)
   95|         return out
   96|     if isinstance(node, list):
   97|         return [_remap(item, counter) for item in node]
   98|     return node

### scripts.governance.remap_registries_v6:_strip_feature_order  (scripts/governance/remap_registries_v6.py:101-107)
  101| def _strip_feature_order(node) -> object:
  102|     """Copy of the tree with every feature-name list removed — used to prove nothing else moved."""
  103|     if isinstance(node, dict):
  104|         return {k: _strip_feature_order(v) for k, v in node.items() if k not in NAME_LIST_KEYS}
  105|     if isinstance(node, list):
  106|         return [_strip_feature_order(i) for i in node]
  107|     return node
TRIVIAL (omitted, <= 4 lines): _sha256_bytes

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], _collect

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


============================== PACKET D-0315 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0315 (tier D) - root scripts.governance.remap_zone_registry_v4:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build -> _sha256
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.remap_zone_registry_v4:main  (scripts/governance/remap_zone_registry_v4.py:190-218)
  190| def main(argv=None) -> int:
  191|     ap = argparse.ArgumentParser(description="Remap the ZoneGate registry from schema v3.0 to v4.0.")
  192|     ap.add_argument("--check", action="store_true", help="verify only; write nothing")
  193|     args = ap.parse_args(argv)
  194| 
  195|     out, prov = build()
  196| 
  197|     print(f"source        : {SRC.relative_to(_ROOT)}  sha={prov['derived_from_sha256'][:16]}")
  198|     print(f"renames       : {prov['renames']}")
  199|     print(f"zeroed        : {prov['zeroed_weights']}")
  200|     print(f"active dims   : {prov['active_dims']['before']} -> {prov['active_dims']['after']}")
  201|     print(f"total weight  : {prov['total_weight']['before']} -> {prov['total_weight']['after']}")
  202|     print(f"scored dims   : {prov['scored_dims']} (live schema {prov['live_schema_dim']})")
  203| 
  204|     # mu/sigma must be untouched — the whole claim of this remap
  205|     src_reg = json.loads(SRC.read_text(encoding="utf-8"))
  206|     for a, b in zip(src_reg["zones"], out["zones"]):
  207|         assert a["mu"] == b["mu"] and a["sigma"] == b["sigma"], f"{a['id']}: mu/sigma moved"
  208|     print("mu/sigma      : UNCHANGED in all zones (verified)")
  209| 
  210|     if args.check:
  211|         print("\n[--check] nothing written")
  212|         return 0
  213| 
  214|     DST.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
  215|     DST_PROV.write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")
  216|     print(f"\n[OK] wrote {DST.relative_to(_ROOT)}  sha={_sha256(DST)[:16]}")
  217|     print(f"[OK] wrote {DST_PROV.relative_to(_ROOT)}")
  218|     return 0

### scripts.governance.remap_zone_registry_v4:build  (scripts/governance/remap_zone_registry_v4.py:79-187)
   79| def build() -> tuple[dict, dict]:
   80|     reg = json.loads(SRC.read_text(encoding="utf-8"))
   81|     src_sha = _sha256(SRC)
   82| 
   83|     old_order = list(reg["feature_order"])
   84|     for old in RENAMES:
   85|         if old not in old_order:
   86|             raise SystemExit(f"source registry has no `{old}` in feature_order — already remapped?")
   87|     new_order = [RENAMES.get(n, n) for n in old_order]
   88| 
   89|     # Every renamed name must exist in the LIVE schema, and every retained name too — this is the
   90|     # same invariant BitNetZoneGate._validate_feature_order enforces at load. Fail here, loudly,
   91|     # rather than shipping an artifact that will fail closed in the spine.
   92|     from features.feature_schema import CANONICAL_FEATURE_ORDER
   93|     live = set(CANONICAL_FEATURE_ORDER)
   94|     missing = [n for n in new_order if n not in live]
   95|     if missing:
   96|         raise SystemExit(f"remapped feature_order still names features absent from v4: {missing}")
   97| 
   98|     s_idx = new_order.index(ZERO_WEIGHT)
   99| 
  100|     zones_out = []
  101|     for z in reg["zones"]:
  102|         w = list(z["weights"])
  103|         prev_w = w[s_idx]
  104|         w[s_idx] = 0.0
  105|         zones_out.append({
  106|             **z,
  107|             "mu": list(z["mu"]),          # UNCHANGED
  108|             "sigma": list(z["sigma"]),    # UNCHANGED
  109|             "weights": w,
  110|         })
  111| 
  112|     out = {
  113|         "schema_version": "v4_gaussian",
  114|         "feature_order": new_order,
  115|         "feature_weights": list(reg.get("feature_weights") or []),
  116|         "source": reg.get("source"),
  117|         "zones": zones_out,
  118|     }
  119| 
  120|     n_active_before = sum(1 for x in reg["zones"][0]["weights"] if x != 0)
  121|     n_active_after = sum(1 for x in zones_out[0]["weights"] if x != 0)
  122| 
  123|     prov_src = {}
  124|     if SRC_PROV.is_file():
  125|         prov_src = json.loads(SRC_PROV.read_text(encoding="utf-8"))
  126| 
  127|     prov = {
  128|         "artifact": str(DST.relative_to(_ROOT)).replace("\\", "/"),
  129|         "derived_from": str(SRC.relative_to(_ROOT)).replace("\\", "/"),
  130|         "derived_from_sha256": src_sha,
  131|         "generated_by": "scripts/governance/remap_zone_registry_v4.py",
  132|         "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  133|         "program_id": "SCHEMA-V4-VECTOR-MIGRATION",
  134|         "change_class": "ALIGNMENT_REMAP",
  135|         "_change_class_note": "Relabel + one weight zeroed. NOT a retrain: no mu/sigma value moved, "
  136|                               "no new statistics were estimated, no labels were consulted.",
  137|         "renames": dict(RENAMES),
  138|         "_renames_note": {
  139|             "wick_size->candle_range": "numerically inert — weight is 0.0 in all 8 zones (the dim "
  140|                                        "is inside the hand-specified 13-dim mask), so it was never "
  141|                                        "scored.",
  142|             "macd_hist->macd_hist_z": "pure relabel — stored mu~-0.041/sigma~1.18 is the z-scored "
  143|                                       "distribution, because v3 compute_normalization overwrote "
  144|                                       "macd_hist in place. The trained stats describe macd_hist_z.",
  145|         },
  146|         "zeroed_weights": [ZERO_WEIGHT],
  147|         "_zeroed_note": (
  148|             "FM-052 session moved from a 3-value hour partition to a 5-value window domain, so the "
  149|             "trained mu=0.968/sigma=0.8165 no longer describes the feature (measured v4: mu=1.624, "
  150|             "sigma=1.380 over 19,922 BNBUSDT bars). sigma was identical in all 8 zones "
  151|             "(== sqrt(2/3)), i.e. never estimated per cluster. mu/sigma are per-zone cluster-member "
  152|             "statistics and cannot be re-estimated without the training set + membership, so "
  153|             "zero-weighting is the only option that neither fabricates provenance nor keeps "
  154|             "asserting a known-wrong distribution."
  155|         ),
  156|         "measured_impact": {
  157|             "probe": "6000 BNBUSDT bars, top_k=3, cluster_min_n=2, spread_max=0.15, threshold=0.25",
  158|             "cluster_score_mean_before": 0.74254,
  159|             "cluster_score_mean_after": 0.75461,
  160|             "max_abs_delta": 0.03576,
  161|             "decision_flips": 0,
  162|             "pass_rate_before": 1.0,
  163|             "pass_rate_after": 1.0,
  164|             "interpretation": "Decision-inert on this corpus — scores sit ~0.74 against a 0.25 "
  165|                               "threshold either way (consistent with F-036 non-pivotal). The choice "
  166|                               "was made on honesty, not economics.",
  167|         },
  168|         "active_dims": {"before": n_active_before, "after": n_active_after},
  169|         "total_weight": {"before": 1.0, "after": round(sum(zones_out[0]["weights"]), 6)},
  170|         "_total_weight_note": "compute_gaussian_score normalizes by sum(weights), so zeroing a dim "
  171|                               "renormalizes over the remaining ones — a real score change.",
  172|         "scored_dims": len(new_order),
  173|         "live_schema_dim": None,   # filled below
  174|         "_subset_note": "feature_order is a 38-name SUBSET of the 39-dim v4 schema. macd_hist_raw is "
  175|                         "deliberately absent: it has no trained statistics. The name-anchored "
  176|                         "extractor supports any subset in any order.",
  177|         "pit_status": prov_src.get("pit_status", "PIT_UNCLEAN_CENTERED_SWINGS"),
  178|         "_pit_note": "Carried forward from the v3 provenance — an alignment remap does NOT clean "
  179|                      "PIT status (F-051). No promote / re-enable / economic use without causal "
  180|                      "revalidation.",
  181|         "inherited_provenance": prov_src,
  182|         "finding_ids": sorted(set((prov_src.get("finding_ids") or []) + ["F-041", "F-051", "F-062"])),
  183|         "authority": "NONE — alignment repair only (CLAUDE.md 6.5).",
  184|     }
  185|     from features.feature_schema import CANONICAL_FEATURE_DIM
  186|     prov["live_schema_dim"] = CANONICAL_FEATURE_DIM
  187|     return out, prov
TRIVIAL (omitted, <= 4 lines): _sha256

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


============================== PACKET D-0316 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0316 (tier D) - root scripts.governance.review_ohlcv_clocks:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> cmd_scan -> _load_reference -> _iter_corpora -> cmd_list -> cmd_review
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.review_ohlcv_clocks:main  (scripts/governance/review_ohlcv_clocks.py:220-247)
  220| def main(argv=None) -> int:
  221|     ap = argparse.ArgumentParser(
  222|         description="Review and declare the timezone of OHLCV corpora (Phase-3 clock provenance).",
  223|         formatter_class=argparse.RawDescriptionHelpFormatter,
  224|         epilog=__doc__.split("USAGE\n-----\n", 1)[-1],
  225|     )
  226|     g = ap.add_mutually_exclusive_group(required=True)
  227|     g.add_argument("--scan", action="store_true",
  228|                    help="walk --data-dir, hash + detect, write UNREVIEWED drafts")
  229|     g.add_argument("--list", action="store_true", help="list records")
  230|     g.add_argument("--review", metavar="PATH",
  231|                    help="inspect one corpus; add --timezone to declare it")
  232|     ap.add_argument("--data-dir", default="data", help="scan root (default: data)")
  233|     ap.add_argument("--unreviewed", action="store_true", help="--list: only pending records")
  234|     ap.add_argument("--clock-id", help="declare: the CONFIGURED clock this corpus is on (registry 'clocks')")
  235|     ap.add_argument("--timezone", help="legacy free label, history only (never read by conversion)")
  236|     ap.add_argument("--reviewed-by", help="declare: who reviewed it (required to declare)")
  237|     ap.add_argument("--notes", help="declare: why you concluded this")
  238|     ap.add_argument("--reference", help="path to a UTC corpus to measure against (bootstrap)")
  239|     ap.add_argument("--redetect", action="store_true", help="--review: re-run the detector")
  240|     ap.add_argument("--verbose", action="store_true", help="--review: dump raw test output")
  241|     args = ap.parse_args(argv)
  242| 
  243|     if args.scan:
  244|         return cmd_scan(args)
  245|     if args.list:
  246|         return cmd_list(args)
  247|     return cmd_review(args)

### scripts.governance.review_ohlcv_clocks:cmd_scan  (scripts/governance/review_ohlcv_clocks.py:80-125)
   80| def cmd_scan(args) -> int:
   81|     data_dir = (_REPO_ROOT / args.data_dir).resolve()
   82|     if not data_dir.is_dir():
   83|         safe_print(f"ERROR: no such directory: {data_dir}")
   84|         return 2
   85| 
   86|     records = load_registry()
   87|     reference, ref_key = _load_reference(records, args.reference)
   88|     if reference is None:
   89|         safe_print(
   90|             "NOTE: no corpus is declared UTC yet, so T1/T2/T4 cannot run and every verdict will\n"
   91|             "      be INCONCLUSIVE. Declare a UTC reference first (see --help), then re-scan.\n"
   92|         )
   93|     else:
   94|         safe_print(f"reference (declared UTC): {ref_key}\n")
   95| 
   96|     added = skipped = failed = 0
   97|     for path in _iter_corpora(data_dir):
   98|         key = normalize_key(path)
   99|         sha = sha256_file(path)
  100|         existing = records.get(key)
  101|         if existing and existing.sha256 == sha and existing.user_reviewed:
  102|             skipped += 1
  103|             continue
  104|         try:
  105|             detection = detect_clock(path, reference=reference)
  106|         except Exception as exc:                       # unreadable/!OHLCV — record nothing
  107|             safe_print(f"  SKIP {key}: {type(exc).__name__}: {str(exc)[:90]}")
  108|             failed += 1
  109|             continue
  110|         records[key] = ClockRecord(
  111|             path=key, sha256=sha, timezone=(existing.timezone if existing else ""),
  112|             user_reviewed=False, detector=detection,
  113|             notes=(existing.notes if existing else ""),
  114|         )
  115|         added += 1
  116|         safe_print(f"  DRAFT {key}: {detection['verdict']} ({detection['confidence']})")
  117| 
  118|     save_registry(records)
  119|     safe_print(f"\nscanned {data_dir}")
  120|     safe_print(f"  drafted/updated : {added}")
  121|     safe_print(f"  already reviewed: {skipped}")
  122|     safe_print(f"  unreadable      : {failed}")
  123|     safe_print(f"  registry        : {registry_path()}")
  124|     safe_print("\nNothing above is reviewed. Declare each with --review <path> --timezone <TZ>.")
  125|     return 0

### scripts.governance.review_ohlcv_clocks:_load_reference  (scripts/governance/review_ohlcv_clocks.py:66-77)
   66| def _load_reference(records: dict, explicit: str | None):
   67|     """The reference is a corpus already DECLARED `UTC` by a human — never one merely detected as
   68|     UTC. Bootstrapping off a measured guess would let one unreviewed corpus define the clock for
   69|     every other."""
   70|     if explicit:
   71|         return load_raw_ohlcv(explicit), explicit
   72|     for key, rec in sorted(records.items()):
   73|         if rec.user_reviewed and rec.timezone == TZ_UTC:
   74|             path = _REPO_ROOT / key
   75|             if path.exists():
   76|                 return load_raw_ohlcv(path), key
   77|     return None, None

### scripts.governance.review_ohlcv_clocks:cmd_list  (scripts/governance/review_ohlcv_clocks.py:128-144)
  128| def cmd_list(args) -> int:
  129|     records = load_registry()
  130|     if not records:
  131|         safe_print("registry is empty - run --scan first")
  132|         return 0
  133|     rows = [r for r in records.values() if not (args.unreviewed and r.user_reviewed)]
  134|     for rec in sorted(rows, key=lambda r: r.path):
  135|         mark = "OK " if rec.user_reviewed else "PENDING"
  136|         tz = rec.timezone or "<undeclared>"
  137|         guess = ""
  138|         if not rec.user_reviewed and rec.detector:
  139|             guess = f"  [detector: {rec.detector.get('verdict')} " \
  140|                     f"/{rec.detector.get('confidence')}]"
  141|         safe_print(f"  {mark}  {rec.path}  {tz}{guess}")
  142|     total, reviewed = len(records), sum(1 for r in records.values() if r.user_reviewed)
  143|     safe_print(f"\n{reviewed}/{total} reviewed; {total - reviewed} still block execution")
  144|     return 0

### scripts.governance.review_ohlcv_clocks:cmd_review  (scripts/governance/review_ohlcv_clocks.py:147-217)
  147| def cmd_review(args) -> int:
  148|     path = (_REPO_ROOT / args.review).resolve() if not Path(args.review).is_absolute() \
  149|         else Path(args.review)
  150|     if not path.exists():
  151|         safe_print(f"ERROR: no such file: {path}")
  152|         return 2
  153| 
  154|     records = load_registry()
  155|     key = normalize_key(path)
  156|     sha = sha256_file(path)
  157|     existing = records.get(key)
  158| 
  159|     detection = existing.detector if (existing and existing.detector) else None
  160|     if detection is None or args.redetect:
  161|         reference, ref_key = _load_reference(records, args.reference)
  162|         detection = detect_clock(path, reference=reference)
  163|         if reference is None:
  164|             safe_print("NOTE: no declared-UTC reference available - DST/offset tests cannot run.\n")
  165| 
  166|     # ── evidence ──
  167|     safe_print(f"corpus     : {key}")
  168|     safe_print(f"sha256     : {sha}")
  169|     safe_print(f"rows       : {detection['rows_inspected']}  "
  170|                f"({detection['first_timestamp']} .. {detection['last_timestamp']})")
  171|     safe_print(f"verdict    : {detection['verdict']}  (confidence {detection['confidence']})")
  172|     safe_print(f"authority  : {detection['authority']}")
  173|     safe_print("evidence   :")
  174|     for line in detection["reasoning"]:
  175|         safe_print(f"    - {line}")
  176|     if args.verbose:
  177|         safe_print(json.dumps(detection["tests"], indent=2, default=str))
  178| 
  179|     from data_ingestion.clock_registry import load_clocks
  180|     if not args.clock_id:
  181|         sugg = suggested_timezone(detection)
  182|         safe_print("")
  183|         safe_print("NOT RECORDED - this was an inspection. The detector has ZERO admission "
  184|                    "authority (CH-corpus-clock-contract-v1).")
  185|         safe_print(f"configured clocks: {sorted(load_clocks())}")
  186|         safe_print("To declare which configured clock this corpus is on, re-run with:")
  187|         safe_print("    --clock-id <configured id> --reviewed-by <you>")
  188|         if sugg:
  189|             safe_print(f"  (advisory only: the detector's legacy label for this file is {sugg})")
  190|         return 0
  191|     if args.timezone:
  192|         try:
  193|             validate_timezone_value(args.timezone)
  194|         except ValueError as exc:
  195|             safe_print(f"ERROR: {exc}")
  196|             return 2
  197|     clocks = load_clocks()
  198|     if args.clock_id not in clocks:
  199|         safe_print(f"ERROR: clock_id {args.clock_id!r} is not configured (configured: {sorted(clocks)}). "
  200|                    f"Add the clock definition to the registry 'clocks' table first.")
  201|         return 2
  202|     chosen = clocks[args.clock_id]
  203|     if not args.reviewed_by:
  204|         safe_print("ERROR: --reviewed-by is required to declare a clock. "
  205|                    "An unattributable review is not a review.")
  206|         return 2
  207| 
  208|     records[key] = ClockRecord(
  209|         path=key, sha256=sha, timezone=args.timezone or "", user_reviewed=True,
  210|         reviewed_by=args.reviewed_by, reviewed_at=utcnow_iso(),
  211|         detector=detection, notes=args.notes or "",
  212|         provider=chosen.provider, broker=chosen.broker, clock_id=chosen.clock_id,
  213|     )
  214|     save_registry(records)
  215|     safe_print(f"\nRECORDED: {key} declared on clock {chosen.clock_id} ({chosen.provider}/{chosen.broker}) by {args.reviewed_by}")
  216|     safe_print(f"  registry: {registry_path()}")
  217|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- data_ingestion.clock_registry:load_registry  src/data_ingestion/clock_registry.py:199  `def load_registry(registry: Optional[Path] = None) -> dict[str, ClockRecord]:`  - Load the registry into {normalized_key: ClockRecord}.
- data_ingestion.clock_registry:normalize_key  src/data_ingestion/clock_registry.py:83  `def normalize_key(path: str | os.PathLike) -> str:`  - Registry key: repo-relative POSIX path, case-preserved.
- data_ingestion.clock_registry:sha256_file  src/data_ingestion/clock_registry.py:100  `def sha256_file(path: str | os.PathLike) -> str:`  - Streaming SHA-256 — corpora reach hundreds of MB, so never read whole-file.
- data_ingestion.clock_detector:detect_clock  src/data_ingestion/clock_detector.py:402  `def detect_clock(path: str | Path, *, reference: Optional[pd.DataFrame] = None) -> dict[str, Any]:`  - Run T1-T4 and return an ADVISORY evidence bundle. Deterministic; read-only.
- data_ingestion.clock_registry:save_registry  src/data_ingestion/clock_registry.py:231  `def save_registry(records: dict[str, ClockRecord], registry: Optional[Path] = None) -> Path:`  - Atomic write, records sorted by path so diffs stay reviewable. The `clocks` table is
- data_ingestion.clock_registry:registry_path  src/data_ingestion/clock_registry.py:79  `def registry_path() -> Path:`
- data_ingestion.clock_detector:load_raw_ohlcv  src/data_ingestion/clock_detector.py:102  `def load_raw_ohlcv(path: str | Path, *, max_rows: int = _MAX_ROWS) -> pd.DataFrame:`  - Read a corpus RAW for inspection — no Phase-3 gate (see module docstring).
- data_ingestion.clock_detector:suggested_timezone  src/data_ingestion/clock_detector.py:432  `def suggested_timezone(detection: dict[str, Any]) -> Optional[str]:`  - Map an advisory verdict to the registry `timezone` a reviewer would most likely pick.
- data_ingestion.clock_registry:load_clocks  src/data_ingestion/clock_registry.py:222  `def load_clocks(registry: Optional[Path] = None) -> dict[str, ClockDef]:`  - The configured clock definitions (`clocks` table). Missing table -> no clocks (all corpora
- data_ingestion.clock_registry:validate_timezone_value  src/data_ingestion/clock_registry.py:109  `def validate_timezone_value(tz: str) -> None:`  - Raise ValueError unless `tz` is a named kind or a resolvable IANA zone.
- data_ingestion.clock_registry:utcnow_iso  src/data_ingestion/clock_registry.py:252  `def utcnow_iso() -> str:`
TRIVIAL (omitted, <= 4 lines): _iter_corpora

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
data_ingestion.clock_registry.ClockRecord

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


============================== PACKET D-0317 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0317 (tier D) - root scripts.governance.rr_l1_freeze_certificate:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _require_keys -> cmd_hash [i] -> cmd_assert_signed [i]
- Called from: scripts.governance.rr_l1_freeze_certificate:main, scripts.governance.rr_l1_freeze_certificate:validate, scripts.research.rr_kill_test_clean_l3:main, scripts.research.rr_l2_feature_truth:_assert_l1, scripts.research.rr_l3_label_generation:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.rr_l1_freeze_certificate:cmd_hash  (scripts/governance/rr_l1_freeze_certificate.py:213-235)
  213| def cmd_hash(path: Path, write: bool) -> int:
  214|     cert = _load(path)
  215|     contract = cert.get("contract")
  216|     if not isinstance(contract, dict):
  217|         print("FAIL: contract missing", file=sys.stderr)
  218|         return 1
  219|     h = compute_protocol_hash(contract)
  220|     print(h)
  221|     if write:
  222|         cert["protocol_hash"] = h
  223|         # Promote draft → ready only when clean
  224|         ok, errors = validate(cert, require_ready=False)
  225|         unset = _walk_unset(contract)
  226|         fl = contract.get("feature_list") or {}
  227|         if not unset and fl.get("names_frozen") is True and cert.get("status") == "UNSIGNED_DRAFT":
  228|             cert["status"] = "READY_FOR_SIGNATURE"
  229|         path.write_text(json.dumps(cert, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  230|         print(f"wrote protocol_hash -> {path}", file=sys.stderr)
  231|         if not ok:
  232|             print("note: hash written but validate still FAIL:", file=sys.stderr)
  233|             for e in errors:
  234|                 print(f"  - {e}", file=sys.stderr)
  235|     return 0

### scripts.governance.rr_l1_freeze_certificate:cmd_assert_signed  (scripts/governance/rr_l1_freeze_certificate.py:238-259)
  238| def cmd_assert_signed(path: Path) -> int:
  239|     """Exit 0 only if consumers may proceed (SIGNED + valid hash + no unset)."""
  240|     cert = _load(path)
  241|     status = cert.get("status")
  242|     if status not in SIGNED_STATUSES:
  243|         print(
  244|             f"ASSERT-SIGNED: FAIL status={status!r} (need SIGNED). "
  245|             f"L2/L3/L4/epoch blocked.",
  246|             file=sys.stderr,
  247|         )
  248|         return 2
  249|     ok, errors = validate(cert)
  250|     if not ok:
  251|         print("ASSERT-SIGNED: FAIL validation", file=sys.stderr)
  252|         for e in errors:
  253|             print(f"  - {e}", file=sys.stderr)
  254|         return 1
  255|     print(
  256|         f"ASSERT-SIGNED: PASS certificate_id={cert.get('certificate_id')} "
  257|         f"protocol_hash={cert.get('protocol_hash')}"
  258|     )
  259|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.rr_l1_freeze_certificate:_load  scripts/governance/rr_l1_freeze_certificate.py:41  `def _load(path: Path) -> dict:`
- scripts.governance.rr_l1_freeze_certificate:compute_protocol_hash  scripts/governance/rr_l1_freeze_certificate.py:57  `def compute_protocol_hash(contract: dict) -> str:`
- scripts.governance.rr_l1_freeze_certificate:validate  scripts/governance/rr_l1_freeze_certificate.py:79  `def validate(cert: dict, *, require_ready: bool = False) -> Tuple[bool, List[str]]:`
- scripts.governance.rr_l1_freeze_certificate:_walk_unset  scripts/governance/rr_l1_freeze_certificate.py:61  `def _walk_unset(obj: Any, path: str = "contract") -> List[str]:`
TRIVIAL (omitted, <= 4 lines): _require_keys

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


============================== PACKET D-0318 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0318 (tier D) - root scripts.governance.rr_l1_freeze_certificate:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> cmd_status -> _load -> _walk_unset -> compute_protocol_hash -> _canonical_contract_bytes -> cmd_validate -> validate
- Called from: scripts.governance.rr_l1_freeze_certificate:cmd_assert_signed, scripts.governance.rr_l1_freeze_certificate:cmd_hash, scripts.research.rr_kill_test_clean_l3:main, scripts.research.rr_l2_feature_truth:_assert_l1, scripts.research.rr_l3_label_generation:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.rr_l1_freeze_certificate:main  (scripts/governance/rr_l1_freeze_certificate.py:262-301)
  262| def main(argv: Optional[List[str]] = None) -> int:
  263|     p = argparse.ArgumentParser(description=__doc__)
  264|     p.add_argument(
  265|         "--cert",
  266|         type=Path,
  267|         default=DEFAULT_CERT,
  268|         help="path to RR_L1_FREEZE_CERTIFICATE.json",
  269|     )
  270|     sub = p.add_subparsers(dest="cmd", required=True)
  271| 
  272|     sub.add_parser("status", help="print freeze status summary")
  273|     sub.add_parser("validate", help="validate structure / unset / hash rules")
  274|     h = sub.add_parser("hash", help="compute protocol_hash from contract")
  275|     h.add_argument(
  276|         "--write",
  277|         action="store_true",
  278|         help="write protocol_hash into the JSON (and promote to READY if clean)",
  279|     )
  280|     sub.add_parser("print-contract-hash", help="alias of hash without write")
  281|     sub.add_parser(
  282|         "assert-signed",
  283|         help="exit 0 only if SIGNED and valid — for L2/L3/L4 consumers",
  284|     )
  285| 
  286|     args = p.parse_args(argv)
  287|     path = args.cert
  288|     if not path.is_absolute():
  289|         path = (REPO_ROOT / path).resolve()
  290| 
  291|     if args.cmd == "status":
  292|         return cmd_status(path)
  293|     if args.cmd == "validate":
  294|         return cmd_validate(path)
  295|     if args.cmd in ("hash", "print-contract-hash"):
  296|         write = bool(getattr(args, "write", False))
  297|         return cmd_hash(path, write=write)
  298|     if args.cmd == "assert-signed":
  299|         return cmd_assert_signed(path)
  300|     p.error(f"unknown cmd {args.cmd}")
  301|     return 2

### scripts.governance.rr_l1_freeze_certificate:cmd_status  (scripts/governance/rr_l1_freeze_certificate.py:180-198)
  180| def cmd_status(path: Path) -> int:
  181|     cert = _load(path)
  182|     contract = cert.get("contract") or {}
  183|     unset = _walk_unset(contract) if isinstance(contract, dict) else ["contract invalid"]
  184|     recomputed = (
  185|         compute_protocol_hash(contract) if isinstance(contract, dict) else None
  186|     )
  187|     ph = cert.get("protocol_hash")
  188|     print(f"path:              {path}")
  189|     print(f"certificate_id:    {cert.get('certificate_id')}")
  190|     print(f"status:            {cert.get('status')}")
  191|     print(f"unset_count:       {len(unset)}")
  192|     print(f"names_frozen:      {(contract.get('feature_list') or {}).get('names_frozen')}")
  193|     print(f"protocol_hash:     {ph}")
  194|     print(f"recomputed_hash:   {recomputed}")
  195|     print(f"hash_match:        {ph == recomputed if ph and recomputed else False}")
  196|     print(f"signature.signed:  {(cert.get('signature') or {}).get('signed')}")
  197|     print(f"L2+_allowed:       {cert.get('status') in SIGNED_STATUSES and not unset and ph == recomputed}")
  198|     return 0

### scripts.governance.rr_l1_freeze_certificate:_walk_unset  (scripts/governance/rr_l1_freeze_certificate.py:61-72)
   61| def _walk_unset(obj: Any, path: str = "contract") -> List[str]:
   62|     found: List[str] = []
   63|     if obj == UNSET:
   64|         found.append(path)
   65|         return found
   66|     if isinstance(obj, dict):
   67|         for k, v in obj.items():
   68|             found.extend(_walk_unset(v, f"{path}.{k}"))
   69|     elif isinstance(obj, list):
   70|         for i, v in enumerate(obj):
   71|             found.extend(_walk_unset(v, f"{path}[{i}]"))
   72|     return found

### scripts.governance.rr_l1_freeze_certificate:_canonical_contract_bytes  (scripts/governance/rr_l1_freeze_certificate.py:47-54)
   47| def _canonical_contract_bytes(contract: dict) -> bytes:
   48|     """Stable JSON for hashing: sorted keys, no whitespace variance, UTF-8."""
   49|     return json.dumps(
   50|         contract,
   51|         sort_keys=True,
   52|         separators=(",", ":"),
   53|         ensure_ascii=False,
   54|     ).encode("utf-8")

### scripts.governance.rr_l1_freeze_certificate:cmd_validate  (scripts/governance/rr_l1_freeze_certificate.py:201-210)
  201| def cmd_validate(path: Path) -> int:
  202|     cert = _load(path)
  203|     ok, errors = validate(cert)
  204|     if ok:
  205|         print("VALIDATE: PASS")
  206|         return 0
  207|     print("VALIDATE: FAIL")
  208|     for e in errors:
  209|         print(f"  - {e}")
  210|     return 1

### scripts.governance.rr_l1_freeze_certificate:validate  (scripts/governance/rr_l1_freeze_certificate.py:79-177)
   79| def validate(cert: dict, *, require_ready: bool = False) -> Tuple[bool, List[str]]:
   80|     errors: List[str] = []
   81|     if cert.get("schema_id") != SCHEMA_ID:
   82|         errors.append(f"schema_id must be {SCHEMA_ID}")
   83|     for k in (
   84|         "certificate_id",
   85|         "status",
   86|         "contract",
   87|         "protocol_hash",
   88|         "signature",
   89|         "consumption",
   90|         "rc_ids_closed_by_this_certificate",
   91|     ):
   92|         if k not in cert:
   93|             errors.append(f"root missing key: {k}")
   94| 
   95|     contract = cert.get("contract")
   96|     if not isinstance(contract, dict):
   97|         errors.append("contract must be object")
   98|         return False, errors
   99| 
  100|     errors.extend(
  101|         _require_keys(
  102|             contract,
  103|             [
  104|                 "meta",
  105|                 "instrument_universe",
  106|                 "sampling",
  107|                 "measure_regime",
  108|                 "target_definition",
  109|                 "structure_mask_policy",
  110|                 "feature_list",
  111|                 "governing_exit",
  112|                 "success_failure_rules",
  113|                 "hard_flags",
  114|             ],
  115|             "contract",
  116|         )
  117|     )
  118| 
  119|     unset_paths = _walk_unset(contract)
  120|     if unset_paths:
  121|         errors.append(f"unset fields ({len(unset_paths)}): " + ", ".join(unset_paths[:20]))
  122|         if len(unset_paths) > 20:
  123|             errors.append(f"... and {len(unset_paths) - 20} more __UNSET__ paths")
  124| 
  125|     fl = contract.get("feature_list") or {}
  126|     if isinstance(fl, dict):
  127|         names = fl.get("names")
  128|         if not isinstance(names, list) or len(names) < 1:
  129|             errors.append("contract.feature_list.names must be non-empty list")
  130|         if fl.get("names_frozen") is not True and (
  131|             require_ready or cert.get("status") in SIGNED_STATUSES | {"READY_FOR_SIGNATURE"}
  132|         ):
  133|             errors.append("contract.feature_list.names_frozen must be true before READY/SIGNED")
  134| 
  135|     hf = contract.get("hard_flags") or {}
  136|     if isinstance(hf, dict):
  137|         if hf.get("RR_FUSION_REENABLE") is True:
  138|             errors.append("hard_flags.RR_FUSION_REENABLE must be false for L1 clean-B freeze")
  139|         if hf.get("USE_LEGACY_F022_LABELS_AS_PRIMARY_Y") is True:
  140|             errors.append("hard_flags.USE_LEGACY_F022_LABELS_AS_PRIMARY_Y must be false")
  141|         if hf.get("AUTO_PROMOTE_CONFIG") is True:
  142|             errors.append("hard_flags.AUTO_PROMOTE_CONFIG must be false")
  143| 
  144|     expected = {"RR-FEAT-005", "RR-LAB-003", "RR-GOV-008", "RR-GOV-004"}
  145|     closed = set(cert.get("rc_ids_closed_by_this_certificate") or [])
  146|     if not expected.issubset(closed):
  147|         errors.append(f"rc_ids_closed_by_this_certificate must include {sorted(expected)}")
  148| 
  149|     status = cert.get("status")
  150|     ph = cert.get("protocol_hash")
  151|     recomputed = compute_protocol_hash(contract)
  152| 
  153|     if status in SIGNED_STATUSES | {"READY_FOR_SIGNATURE"}:
  154|         if not unset_paths and fl.get("names_frozen") is True:
  155|             if not ph:
  156|                 errors.append("protocol_hash required when READY_FOR_SIGNATURE or SIGNED")
  157|             elif ph != recomputed:
  158|                 errors.append(
  159|                     f"protocol_hash mismatch: stored={ph[:16]}… recomputed={recomputed[:16]}…"
  160|                 )
  161| 
  162|     sig = cert.get("signature") or {}
  163|     if status in SIGNED_STATUSES:
  164|         if not sig.get("signed"):
  165|             errors.append("status=SIGNED requires signature.signed=true")
  166|         if not sig.get("signed_by"):
  167|             errors.append("status=SIGNED requires signature.signed_by")
  168|         if not sig.get("signed_at_utc"):
  169|             errors.append("status=SIGNED requires signature.signed_at_utc")
  170|         if not ph or ph != recomputed:
  171|             errors.append("status=SIGNED requires valid protocol_hash matching contract")
  172| 
  173|     if require_ready and (unset_paths or fl.get("names_frozen") is not True):
  174|         errors.append("not ready: unset fields or names_frozen!=true")
  175| 
  176|     ok = len(errors) == 0
  177|     return ok, errors
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.rr_l1_freeze_certificate:cmd_hash  scripts/governance/rr_l1_freeze_certificate.py:213  `def cmd_hash(path: Path, write: bool) -> int:`
- scripts.governance.rr_l1_freeze_certificate:cmd_assert_signed  scripts/governance/rr_l1_freeze_certificate.py:238  `def cmd_assert_signed(path: Path) -> int:`  - Exit 0 only if consumers may proceed (SIGNED + valid hash + no unset).
- scripts.governance.rr_l1_freeze_certificate:_require_keys  scripts/governance/rr_l1_freeze_certificate.py:75  `def _require_keys(d: dict, keys: Iterable[str], where: str) -> List[str]:`
TRIVIAL (omitted, <= 4 lines): _load, compute_protocol_hash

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


============================== PACKET D-0319 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0319 (tier D) - root scripts.governance.scan_model_paths_literals:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_debt_doc -> debt_key -> load_debt [i] -> evaluate [i] -> debt_key_set -> actual_key_counter
- Called from: scripts.governance.scan_model_paths_literals:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.scan_model_paths_literals:build_debt_doc  (scripts/governance/scan_model_paths_literals.py:170-194)
  170| def build_debt_doc(hits: list[dict]) -> dict:
  171|     c = Counter(debt_key(h["file"], h["literal"]) for h in hits)
  172|     debt = [
  173|         {
  174|             "file": f,
  175|             "literal": lit,
  176|             "count": n,
  177|         }
  178|         for (f, lit), n in sorted(c.items())
  179|     ]
  180|     return {
  181|         "version": 1,
  182|         "description": (
  183|             "Grandfathered models/ path-literal debt outside ModelPaths. "
  184|             "Ratchet: unauthorized hits must match this set; shrink only (never grow) "
  185|             "without an explicit debt-file edit under review."
  186|         ),
  187|         "scan_roots": ["src"],
  188|         "approved_modules": sorted(_APPROVED_FILES)
  189|         + ["tests/**", "scripts/**/*migrat*", "scripts/**/convert_zones*", "**/zone_schema_migrator.py"],
  190|         "match_rule": "AST string Constant containing models/ (backslash normalized to /)",
  191|         "debt": debt,
  192|         "debt_pair_count": len(debt),
  193|         "debt_occurrence_count": sum(d["count"] for d in debt),
  194|     }

### scripts.governance.scan_model_paths_literals:evaluate  (scripts/governance/scan_model_paths_literals.py:147-167)
  147| def evaluate(hits: list[dict], debt_doc: dict) -> tuple[list[str], list[str]]:
  148|     """
  149|     Returns (new_violations, stale_debt_messages).
  150| 
  151|     - new_violations: actual keys not in debt (must FAIL)
  152|     - stale_debt: debt keys with zero actual (advisory — fail to force shrink)
  153|     """
  154|     allowed = debt_key_set(debt_doc)
  155|     actual = actual_key_counter(hits)
  156|     actual_keys = set(actual)
  157|     new = sorted(actual_keys - allowed)
  158|     stale = sorted(allowed - actual_keys)
  159|     new_msgs = [
  160|         f"NEW unauthorized models/ literal: {f} :: {lit!r} (×{actual[(f, lit)]})"
  161|         for f, lit in new
  162|     ]
  163|     stale_msgs = [
  164|         f"STALE debt entry (remove from debt file): {f} :: {lit!r}"
  165|         for f, lit in stale
  166|     ]
  167|     return new_msgs, stale_msgs
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.scan_model_paths_literals:_norm_path  scripts/governance/scan_model_paths_literals.py:42  `def _norm_path(p: str | Path) -> str:`
- scripts.governance.scan_model_paths_literals:debt_literal_token  scripts/governance/scan_model_paths_literals.py:50  `def debt_literal_token(s: str, *, max_len: int = 160) -> str:`  - Stable short token for debt keys; always retains a ``models/`` window when truncated.
TRIVIAL (omitted, <= 4 lines): debt_key, load_debt, debt_key_set, actual_key_counter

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


============================== PACKET D-0320 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0320 (tier D) - root scripts.governance.scan_model_paths_literals:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan_roots -> _norm_path -> is_approved_module -> iter_string_constants -> is_models_path_literal -> _norm_literal -> debt_literal_token
- Called from: scripts.governance.scan_model_paths_literals:debt_key

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.scan_model_paths_literals:main  (scripts/governance/scan_model_paths_literals.py:197-258)
  197| def main(argv: list[str] | None = None) -> int:
  198|     ap = argparse.ArgumentParser(description=__doc__)
  199|     ap.add_argument("--json", action="store_true", help="print machine-readable report")
  200|     ap.add_argument(
  201|         "--write-debt",
  202|         action="store_true",
  203|         help="regenerate docs/governance/model_paths_literal_debt.json from current scan",
  204|     )
  205|     ap.add_argument(
  206|         "--debt",
  207|         type=Path,
  208|         default=_DEFAULT_DEBT,
  209|         help="path to debt JSON",
  210|     )
  211|     ap.add_argument(
  212|         "--allow-stale-debt",
  213|         action="store_true",
  214|         help="do not fail when debt entries are already cleaned up (default: fail to force shrink)",
  215|     )
  216|     args = ap.parse_args(argv)
  217| 
  218|     hits = scan_roots([_REPO / "src"], repo=_REPO)
  219| 
  220|     if args.write_debt:
  221|         doc = build_debt_doc(hits)
  222|         args.debt.parent.mkdir(parents=True, exist_ok=True)
  223|         args.debt.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
  224|         print(f"wrote {args.debt} pairs={doc['debt_pair_count']} occ={doc['debt_occurrence_count']}")
  225|         return 0
  226| 
  227|     debt_doc = load_debt(args.debt)
  228|     new_msgs, stale_msgs = evaluate(hits, debt_doc)
  229| 
  230|     report = {
  231|         "unauthorized_hits": len(hits),
  232|         "unique_pairs": len(actual_key_counter(hits)),
  233|         "new_violations": new_msgs,
  234|         "stale_debt": stale_msgs,
  235|         "ok": not new_msgs and (args.allow_stale_debt or not stale_msgs),
  236|     }
  237| 
  238|     if args.json:
  239|         print(json.dumps(report, indent=2))
  240|     else:
  241|         print(
  242|             f"model_paths literal scan: unauthorized_hits={report['unauthorized_hits']} "
  243|             f"unique_pairs={report['unique_pairs']}"
  244|         )
  245|         for m in new_msgs:
  246|             print("  FAIL", m)
  247|         for m in stale_msgs:
  248|             print("  STALE", m)
  249|         if report["ok"]:
  250|             print("OK — no new unauthorized models/ path literals")
  251|         else:
  252|             print("FAIL — see messages above")
  253| 
  254|     if new_msgs:
  255|         return 1
  256|     if stale_msgs and not args.allow_stale_debt:
  257|         return 1
  258|     return 0

### scripts.governance.scan_model_paths_literals:scan_roots  (scripts/governance/scan_model_paths_literals.py:103-123)
  103| def scan_roots(roots: Iterable[Path], *, repo: Path = _REPO) -> list[dict]:
  104|     """Return list of {file, line, literal} for unauthorized models/ literals."""
  105|     hits: list[dict] = []
  106|     for root in roots:
  107|         root = (repo / root).resolve() if not root.is_absolute() else root
  108|         if not root.exists():
  109|             continue
  110|         for path in sorted(root.rglob("*.py")):
  111|             rel = _norm_path(path.relative_to(repo))
  112|             if is_approved_module(rel):
  113|                 continue
  114|             for lineno, value in iter_string_constants(path):
  115|                 if is_models_path_literal(value):
  116|                     hits.append(
  117|                         {
  118|                             "file": rel,
  119|                             "line": lineno,
  120|                             "literal": debt_literal_token(value),
  121|                         }
  122|                     )
  123|     return hits

### scripts.governance.scan_model_paths_literals:is_approved_module  (scripts/governance/scan_model_paths_literals.py:69-84)
   69| def is_approved_module(rel: str) -> bool:
   70|     """Return True if this file may freely embed models/ path literals."""
   71|     rel = _norm_path(rel)
   72|     if rel in _APPROVED_FILES:
   73|         return True
   74|     if rel.startswith("tests/"):
   75|         return True
   76|     # migration tooling (scripts + names)
   77|     name = Path(rel).name.lower()
   78|     if "migrat" in name or name.startswith("convert_zones"):
   79|         return True
   80|     if rel.startswith("scripts/") and (
   81|         "migrat" in rel.lower() or "convert_zones" in rel.lower()
   82|     ):
   83|         return True
   84|     return False

### scripts.governance.scan_model_paths_literals:iter_string_constants  (scripts/governance/scan_model_paths_literals.py:92-100)
   92| def iter_string_constants(path: Path) -> Iterable[tuple[int, str]]:
   93|     try:
   94|         src = path.read_text(encoding="utf-8")
   95|         tree = ast.parse(src, filename=str(path))
   96|     except (OSError, SyntaxError, UnicodeError):
   97|         return
   98|     for node in ast.walk(tree):
   99|         if isinstance(node, ast.Constant) and isinstance(node.value, str):
  100|             yield node.lineno, node.value

### scripts.governance.scan_model_paths_literals:debt_literal_token  (scripts/governance/scan_model_paths_literals.py:50-66)
   50| def debt_literal_token(s: str, *, max_len: int = 160) -> str:
   51|     """Stable short token for debt keys; always retains a ``models/`` window when truncated."""
   52|     n = _norm_literal(s)
   53|     if len(n) <= max_len:
   54|         return n
   55|     i = n.find("models/")
   56|     if i < 0:
   57|         return n[: max_len - 3] + "..."
   58|     # Center a window on the first models/ occurrence so truncated docstrings still match.
   59|     half = max_len // 2
   60|     start = max(0, i - half // 2)
   61|     end = min(len(n), start + max_len - 6)
   62|     start = max(0, end - (max_len - 6))
   63|     chunk = n[start:end]
   64|     prefix = "..." if start else ""
   65|     suffix = "..." if end < len(n) else ""
   66|     return prefix + chunk + suffix
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.scan_model_paths_literals:build_debt_doc  scripts/governance/scan_model_paths_literals.py:170  `def build_debt_doc(hits: list[dict]) -> dict:`
- scripts.governance.scan_model_paths_literals:load_debt  scripts/governance/scan_model_paths_literals.py:130  `def load_debt(path: Path = _DEFAULT_DEBT) -> dict:`
- scripts.governance.scan_model_paths_literals:evaluate  scripts/governance/scan_model_paths_literals.py:147  `def evaluate(hits: list[dict], debt_doc: dict) -> tuple[list[str], list[str]]:`  - Returns (new_violations, stale_debt_messages).
- scripts.governance.scan_model_paths_literals:actual_key_counter  scripts/governance/scan_model_paths_literals.py:143  `def actual_key_counter(hits: list[dict]) -> Counter:`
TRIVIAL (omitted, <= 4 lines): _norm_path, is_models_path_literal, _norm_literal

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


============================== PACKET D-0321 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0321 (tier D) - root scripts.governance.scan_runtime_boundary:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): scan_authority -> authority_imports_in_source -> is_forbidden_authority_module -> format_violations [i] -> format_authority_violations [i]
- Called from: scripts.governance.scan_runtime_boundary:main

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.scan_runtime_boundary:scan_authority  (scripts/governance/scan_runtime_boundary.py:183-201)
  183| def scan_authority(repo: Path = _REPO) -> list[dict]:
  184|     """Return [{file, line, imports}] for research-side modules importing the
  185|     promotion/validation authority (governance.promotion_manager /
  186|     config_layer.config_validator)."""
  187|     violations: list[dict] = []
  188|     src_root = repo / "src"
  189|     if not src_root.exists():
  190|         return violations
  191|     for path in sorted(src_root.rglob("*.py")):
  192|         rel = _norm_path(path.relative_to(repo))
  193|         if side_of_file(rel) != "research":
  194|             continue
  195|         try:
  196|             text = path.read_text(encoding="utf-8")
  197|         except (OSError, UnicodeError):
  198|             continue
  199|         for lineno, module in authority_imports_in_source(text, rel):
  200|             violations.append({"file": rel, "line": lineno, "imports": module})
  201|     return violations

### scripts.governance.scan_runtime_boundary:authority_imports_in_source  (scripts/governance/scan_runtime_boundary.py:140-161)
  140| def authority_imports_in_source(src: str, rel: str) -> list[tuple[int, str]]:
  141|     """Return (lineno, module) for every promotion/validation-authority import in `src`.
  142| 
  143|     The counterpart check to research_imports_in_source, run over the RESEARCH
  144|     side instead of the kernel side. Exposed separately for the same reason: a
  145|     gate that cannot be shown to fail on synthetic input is not enforcement.
  146|     """
  147|     try:
  148|         tree = ast.parse(src, filename=rel)
  149|     except SyntaxError:
  150|         return []
  151|     found: list[tuple[int, str]] = []
  152|     for node in ast.walk(tree):
  153|         if isinstance(node, ast.Import):
  154|             for alias in node.names:
  155|                 if is_forbidden_authority_module(alias.name):
  156|                     found.append((node.lineno, alias.name))
  157|         elif isinstance(node, ast.ImportFrom):
  158|             module = _resolved_module(node, rel)
  159|             if is_forbidden_authority_module(module):
  160|                 found.append((node.lineno, module))
  161|     return sorted(set(found))

### scripts.governance.scan_runtime_boundary:is_forbidden_authority_module  (scripts/governance/scan_runtime_boundary.py:130-137)
  130| def is_forbidden_authority_module(module: str) -> bool:
  131|     """True if `module` IS, or is a submodule of, a forbidden authority module."""
  132|     if not module:
  133|         return False
  134|     return any(
  135|         module == m or module.startswith(m + ".")
  136|         for m in FORBIDDEN_AUTHORITY_MODULES
  137|     )

### scripts.governance.scan_runtime_boundary:format_authority_violations  (scripts/governance/scan_runtime_boundary.py:211-216)
  211| def format_authority_violations(violations: Iterable[dict]) -> list[str]:
  212|     return [
  213|         f"research module imports promotion/validation authority: "
  214|         f"{v['file']}:{v['line']} -> {v['imports']}"
  215|         for v in violations
  216|     ]
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.scan_runtime_boundary:_norm_path  scripts/governance/scan_runtime_boundary.py:76  `def _norm_path(p: str | Path) -> str:`
- scripts.governance.scan_runtime_boundary:side_of_file  scripts/governance/scan_runtime_boundary.py:85  `def side_of_file(rel: str) -> str:`  - Classify a repo-relative src/ path as 'research' or 'kernel'.
- scripts.governance.scan_runtime_boundary:_resolved_module  scripts/governance/scan_runtime_boundary.py:97  `def _resolved_module(node: ast.ImportFrom, rel: str) -> str:`  - Resolve `from .x import y` against the file's package; absolute passes through.
TRIVIAL (omitted, <= 4 lines): format_violations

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


============================== PACKET D-0322 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0322 (tier D) - root scripts.governance.scan_runtime_boundary:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> _norm_path -> side_of_file -> research_imports_in_source -> is_research_module -> top_level_package -> _resolved_module
- Called from: scripts.governance.scan_runtime_boundary:authority_imports_in_source, scripts.governance.scan_runtime_boundary:scan_authority

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.scan_runtime_boundary:main  (scripts/governance/scan_runtime_boundary.py:219-256)
  219| def main(argv: list[str] | None = None) -> int:
  220|     ap = argparse.ArgumentParser(description=__doc__)
  221|     ap.add_argument("--json", action="store_true", help="print machine-readable report")
  222|     args = ap.parse_args(argv)
  223| 
  224|     violations = scan()
  225|     authority_violations = scan_authority()
  226|     msgs = format_violations(violations)
  227|     authority_msgs = format_authority_violations(authority_violations)
  228|     report = {
  229|         "research_packages": sorted(RESEARCH_PACKAGES),
  230|         "forbidden_authority_modules": sorted(FORBIDDEN_AUTHORITY_MODULES),
  231|         "scan_root": "src",
  232|         "violations": violations,
  233|         "violation_count": len(violations),
  234|         "authority_violations": authority_violations,
  235|         "authority_violation_count": len(authority_violations),
  236|         "ok": not violations and not authority_violations,
  237|     }
  238| 
  239|     if args.json:
  240|         print(json.dumps(report, indent=2))
  241|     else:
  242|         print(
  243|             f"runtime boundary scan: research_packages={sorted(RESEARCH_PACKAGES)} "
  244|             f"kernel<-research violations={len(violations)} "
  245|             f"research->authority violations={len(authority_violations)}"
  246|         )
  247|         for m in msgs:
  248|             print("  FAIL", m)
  249|         for m in authority_msgs:
  250|             print("  FAIL", m)
  251|         if report["ok"]:
  252|             print("OK - kernel does not import research; research does not import promotion/validation authority")
  253|         else:
  254|             print("FAIL - see messages above")
  255| 
  256|     return 1 if (violations or authority_violations) else 0

### scripts.governance.scan_runtime_boundary:scan  (scripts/governance/scan_runtime_boundary.py:164-180)
  164| def scan(repo: Path = _REPO) -> list[dict]:
  165|     """Return [{file, line, imports}] for kernel modules importing research."""
  166|     violations: list[dict] = []
  167|     src_root = repo / "src"
  168|     if not src_root.exists():
  169|         return violations
  170|     for path in sorted(src_root.rglob("*.py")):
  171|         rel = _norm_path(path.relative_to(repo))
  172|         if side_of_file(rel) != "kernel":
  173|             continue
  174|         try:
  175|             text = path.read_text(encoding="utf-8")
  176|         except (OSError, UnicodeError):
  177|             continue
  178|         for lineno, module in research_imports_in_source(text, rel):
  179|             violations.append({"file": rel, "line": lineno, "imports": module})
  180|     return violations

### scripts.governance.scan_runtime_boundary:side_of_file  (scripts/governance/scan_runtime_boundary.py:85-90)
   85| def side_of_file(rel: str) -> str:
   86|     """Classify a repo-relative src/ path as 'research' or 'kernel'."""
   87|     parts = _norm_path(rel).split("/")
   88|     if len(parts) >= 2 and parts[0] == "src":
   89|         return "research" if parts[1] in RESEARCH_PACKAGES else "kernel"
   90|     return "kernel"

### scripts.governance.scan_runtime_boundary:research_imports_in_source  (scripts/governance/scan_runtime_boundary.py:107-127)
  107| def research_imports_in_source(src: str, rel: str) -> list[tuple[int, str]]:
  108|     """Return (lineno, module) for every research-side import in `src`.
  109| 
  110|     Exposed separately so the boundary detector itself is testable on synthetic
  111|     source — a gate that cannot be shown to fail is not enforcement.
  112|     """
  113|     try:
  114|         tree = ast.parse(src, filename=rel)
  115|     except SyntaxError:
  116|         return []
  117|     found: list[tuple[int, str]] = []
  118|     for node in ast.walk(tree):
  119|         if isinstance(node, ast.Import):
  120|             for alias in node.names:
  121|                 if is_research_module(alias.name):
  122|                     found.append((node.lineno, alias.name))
  123|         elif isinstance(node, ast.ImportFrom):
  124|             module = _resolved_module(node, rel)
  125|             if is_research_module(module):
  126|                 found.append((node.lineno, module))
  127|     return sorted(set(found))

### scripts.governance.scan_runtime_boundary:_resolved_module  (scripts/governance/scan_runtime_boundary.py:97-104)
   97| def _resolved_module(node: ast.ImportFrom, rel: str) -> str:
   98|     """Resolve `from .x import y` against the file's package; absolute passes through."""
   99|     if not node.level:
  100|         return node.module or ""
  101|     parts = _norm_path(rel).split("/")
  102|     pkg = parts[1:-1] if parts[:1] == ["src"] else parts[:-1]
  103|     base = pkg[: len(pkg) - (node.level - 1)] if node.level > 1 else pkg
  104|     return ".".join([*base, *( [node.module] if node.module else [] )])
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.scan_runtime_boundary:scan_authority  scripts/governance/scan_runtime_boundary.py:183  `def scan_authority(repo: Path = _REPO) -> list[dict]:`  - Return [{file, line, imports}] for research-side modules importing the
- scripts.governance.scan_runtime_boundary:format_violations  scripts/governance/scan_runtime_boundary.py:204  `def format_violations(violations: Iterable[dict]) -> list[str]:`
- scripts.governance.scan_runtime_boundary:format_authority_violations  scripts/governance/scan_runtime_boundary.py:211  `def format_authority_violations(violations: Iterable[dict]) -> list[str]:`
TRIVIAL (omitted, <= 4 lines): _norm_path, is_research_module, top_level_package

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


============================== PACKET D-0323 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0323 (tier D) - root scripts.governance.seed_asset_coverage:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _fill_lines
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.seed_asset_coverage:main  (scripts/governance/seed_asset_coverage.py:199-205)
  199| def main() -> None:
  200|     rows = json.loads(json.dumps(ROWS))
  201|     _fill_lines(rows)
  202|     OUT.parent.mkdir(parents=True, exist_ok=True)
  203|     text = chr(10).join(json.dumps(r, ensure_ascii=False) for r in rows) + chr(10)
  204|     OUT.write_text(text, encoding="utf-8")
  205|     print(f"wrote {len(rows)} -> {OUT}")

### scripts.governance.seed_asset_coverage:_fill_lines  (scripts/governance/seed_asset_coverage.py:183-196)
  183| def _fill_lines(rows: list[dict]) -> None:
  184|     import ast
  185|     for row in rows:
  186|         ev = row["evidence"][0]
  187|         path = ROOT / ev["path"]
  188|         tree = ast.parse(path.read_text(encoding="utf-8"))
  189|         want = ev["symbol"]
  190|         line = 1
  191|         for node in ast.walk(tree):
  192|             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == want:
  193|                 line = node.lineno
  194|                 break
  195|         ev["line"] = line
  196|         row["last_validated"] = TODAY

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


============================== PACKET D-0324 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0324 (tier D) - root scripts.governance.seed_framework_registry:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_records -> _rec -> _ev
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.seed_framework_registry:build_records  (scripts/governance/seed_framework_registry.py:51-194)
   51| def build_records() -> list[dict]:
   52|     R: list[dict] = []
   53| 
   54|     # ---- L0 Kernel (domain-independent plumbing) -------------------------------
   55|     R.append(_rec("KERNEL-001", "kernel", 0, "EngineRunner",
   56|                   children=["IMPL-002", "IMPL-003", "IMPL-004", "IMPL-005"],
   57|                   evidence=[_ev("src/core/engine_runner.py", "code", "EXPECTED_ENGINES", 52)],
   58|                   status="extant", notes="Orchestrator; fuses the 4 mandatory engines."))
   59|     R.append(_rec("KERNEL-002", "kernel", 0, "FusionEngine",
   60|                   evidence=[_ev("src/core/fusion_engine.py", "code", "FusionEngine")],
   61|                   findings=["F-005"], status="extant",
   62|                   notes="Weighted-completeness fusion; TradeNet v2 slot is a permanent stub (F-005)."))
   63|     R.append(_rec("KERNEL-003", "kernel", 0, "DecisionEngine",
   64|                   evidence=[_ev("src/core/decision_engine.py", "code", "DecisionEngine")],
   65|                   status="extant"))
   66|     R.append(_rec("KERNEL-004", "kernel", 0, "FeaturePipeline",
   67|                   evidence=[_ev("src/features/feature_pipeline.py", "code", "FeaturePipeline")],
   68|                   findings=["F-029"], status="extant",
   69|                   notes="38-dim CANONICAL_FEATURES; center=True/global-rank benign (F-029)."))
   70|     R.append(_rec("KERNEL-005", "kernel", 0, "BacktestRunner",
   71|                   evidence=[_ev("src/runtime/backtest_v2.py", "code", "BacktestRunner")],
   72|                   findings=["F-010"], status="extant",
   73|                   notes="Candle-by-candle, no lookahead; headline ROI is backtest-only (F-010)."))
   74|     R.append(_rec("KERNEL-006", "kernel", 0, "Collector",
   75|                   evidence=[_ev("src/core/collector.py", "code", "Collector")],
   76|                   findings=["F-022"], status="extant",
   77|                   notes="opportunities.jsonl is a detection stream, not a trade ledger (F-022)."))
   78| 
   79|     # ---- L1 Domain (implicit — no Domain class) --------------------------------
   80|     R.append(_rec("DOMAIN-001", "domain", 1, "CryptoSpot",
   81|                   children=["STYLE-001", "STYLE-002", "STYLE-003", "STYLE-004",
   82|                             "STYLE-005", "STYLE-006", "STYLE-007", "STYLE-008"],
   83|                   evidence=[_ev("scripts/data/fetch_crypto_ccxt.py", "code", "fetch"),
   84|                             _ev("configs/production/v2_multi_2026_04.json", "config", "session_calendar")],
   85|                   findings=["F-016", "F-019"], status="implicit",
   86|                   notes="No Domain class; calendar/cost/leverage implicit in config + data scripts. "
   87|                         "Active config v2_multi_2026_04 (F-016)."))
   88|     R.append(_rec("DOMAIN-002", "domain", 1, "Forex",
   89|                   evidence=[_ev("scripts/data/fetch_forex_yfinance.py", "code", "fetch")],
   90|                   findings=["F-029"], status="implicit",
   91|                   notes="Dormant data pipeline only; 0 trades on active config (F-029 cross-asset OPEN)."))
   92| 
   93|     # ---- L2 Style (no style class yet) -----------------------------------------
   94|     styles = [
   95|         ("STYLE-001", "ReactionBased", ["STRAT-001", "STRAT-007", "STRAT-010"],
   96|          "src/strategies/s01_crt_wrapper.py", "Strategy", ["F-021"],
   97|          "3 strategies (CRT/News/Trap); CRT empirically null beyond session (F-021)."),
   98|         ("STYLE-002", "MeanReversion", ["STRAT-002"], "src/strategies/s02_mean_reversion.py", "Strategy", [], ""),
   99|         ("STYLE-003", "Breakout", ["STRAT-003"], "src/strategies/s03_breakout.py", "Strategy", [], ""),
  100|         ("STYLE-004", "StatArb", ["STRAT-004"], "src/strategies/s04_stat_arb.py", "Strategy", [], ""),
  101|         ("STYLE-005", "Grid", ["STRAT-005"], "src/strategies/s05_grid.py", "Strategy", [], ""),
  102|         ("STYLE-006", "Momentum", ["STRAT-006"], "src/strategies/s06_scalping.py", "Strategy", [], ""),
  103|         ("STYLE-007", "Pattern", ["STRAT-009"], "src/strategies/s09_pattern_recog.py", "Strategy", ["F-028"],
  104|          "P&F PNF-v1 double-top/bottom carries no standalone edge (F-028)."),
  105|         ("STYLE-008", "MLHybrid", ["STRAT-008"], "src/strategies/s08_ml_ensemble.py", "Strategy", [], ""),
  106|     ]
  107|     for sid, name, kids, path, sym, finds, note in styles:
  108|         R.append(_rec(sid, "style", 2, name, parent="DOMAIN-001", children=kids,
  109|                       evidence=[_ev(path, "code", sym)], findings=finds, status="extant",
  110|                       notes=note or "No style class; strategy is flat under the kernel."))
  111| 
  112|     # ---- L3 Strategy ------------------------------------------------------------
  113|     strats = [
  114|         ("STRAT-001", "CRT", "STYLE-001", "src/strategies/s01_crt_wrapper.py", ["IMPL-001"],
  115|          ["F-021"], "Wired as a MANDATORY engine (not a plugin); de-privileging is downstream (F-021)."),
  116|         ("STRAT-002", "RSI_BB", "STYLE-002", "src/strategies/s02_mean_reversion.py", [], [], ""),
  117|         ("STRAT-003", "BOS_Volume", "STYLE-003", "src/strategies/s03_breakout.py", [], [], ""),
  118|         ("STRAT-004", "ZScore", "STYLE-004", "src/strategies/s04_stat_arb.py", [], [], ""),
  119|         ("STRAT-005", "ATRGrid", "STYLE-005", "src/strategies/s05_grid.py", [], [], ""),
  120|         ("STRAT-006", "MACD", "STYLE-006", "src/strategies/s06_scalping.py", [], [], ""),
  121|         ("STRAT-007", "NewsSentiment", "STYLE-001", "src/strategies/s07_news_sentiment.py", [], [], ""),
  122|         ("STRAT-008", "MLEnsemble", "STYLE-008", "src/strategies/s08_ml_ensemble.py", [], [], ""),
  123|         ("STRAT-009", "Candlestick", "STYLE-007", "src/strategies/s09_pattern_recog.py", [], [], ""),
  124|         ("STRAT-010", "LiquiditySweep", "STYLE-001", "src/strategies/s10_trap_strategy.py", [], ["F-026"],
  125|          "Trap/sweep continuation adds no forward asymmetry (Program 2/E1, F-026)."),
  126|     ]
  127|     for tid, name, parent, path, kids, finds, note in strats:
  128|         R.append(_rec(tid, "strategy", 3, name, parent=parent, children=kids,
  129|                       evidence=[_ev(path, "code", "Strategy")], findings=finds, status="extant",
  130|                       notes=note))
  131| 
  132|     # ---- L4 Implementation / Intelligence --------------------------------------
  133|     R.append(_rec("IMPL-001", "implementation", 4, "CRTEngine", parent="STRAT-001",
  134|                   evidence=[_ev("src/engines/crt_engine.py", "code", "CRTEngine")],
  135|                   status="extant", notes="Concrete CRT scoring implementation."))
  136|     R.append(_rec("IMPL-002", "implementation", 4, "EmaMomentumKernel", parent="KERNEL-001",
  137|                   evidence=[_ev("src/engines/ema_momentum_kernel.py", "code", "Engine")],
  138|                   status="extant", notes="Fused at kernel (1 of 4 mandatory engines)."))
  139|     R.append(_rec("IMPL-003", "implementation", 4, "MLGaussianEngine", parent="KERNEL-001",
  140|                   evidence=[_ev("src/engines/ml_gaussian_engine.py", "code", "Engine")],
  141|                   status="extant", notes="Fused at kernel."))
  142|     R.append(_rec("IMPL-004", "implementation", 4, "ZoneGateEngine", parent="KERNEL-001",
  143|                   evidence=[_ev("src/engines/feature_cluster_similarity.py", "code", "Engine")],
  144|                   findings=["F-021"], status="extant", notes="Fused at kernel; 0 ZONE rejects on RETEST (F-021)."))
  145|     R.append(_rec("IMPL-005", "implementation", 4, "CandleCommitment", parent="KERNEL-001",
  146|                   evidence=[_ev("src/engines/candle_commitment.py", "code", "Engine")],
  147|                   status="extant", notes="Fused at kernel."))
  148|     R.append(_rec("IMPL-006", "implementation", 4, "AutomationAgent",
  149|                   evidence=[_ev("src/agent/agent_core.py", "code", "Agent")],
  150|                   status="extant", notes="REPL + deterministic PLAN_REGISTRY; advisory."))
  151|     R.append(_rec("IMPL-007", "implementation", 4, "BitNetInference",
  152|                   evidence=[_ev("src/bitnet/bitnet_inference.py", "code", "BitNet")],
  153|                   findings=["F-004"], status="extant",
  154|                   notes="LIVE hard-reject gate (score<0.55), persisted; only adaptive threshold dormant (F-004)."))
  155|     R.append(_rec("IMPL-008", "implementation", 4, "RegimeClassifier",
  156|                   evidence=[_ev("src/cognitive/cognitive_bus.py", "code", "Bus")],
  157|                   findings=["F-012"], status="dormant",
  158|                   notes="cognitive/ is sidecar-only, zero spine consumption (F-012)."))
  159|     R.append(_rec("IMPL-009", "implementation", 4, "DriftDetector",
  160|                   evidence=[_ev("src/features/feature_monitor.py", "code", "FeatureMonitor")],
  161|                   findings=["F-008"], status="extant",
  162|                   notes="Drift DETECTED but not acted on — no block/size-down (F-008)."))
  163| 
  164|     # ---- L5 Risk ----------------------------------------------------------------
  165|     R.append(_rec("RISK-001", "risk", 5, "UltronRiskGate",
  166|                   evidence=[_ev("src/core/ultron_risk_gate.py", "code", "disabled", 48),
  167|                             _ev("src/runtime/live_engine_hook.py", "code", "UltronRiskGate")],
  168|                   findings=["F-010"], status="extant",
  169|                   notes="CODE-VERIFIED: disabled=false in active config, wired in live_engine_hook. "
  170|                         "Framework doc's 'disabled' claim is DOC_DRIFT (corrected)."))
  171|     R.append(_rec("RISK-002", "risk", 5, "PortfolioAllocator",
  172|                   evidence=[_ev("src/portfolio/allocator.py", "code", "PortfolioAllocator")],
  173|                   findings=["F-013"], status="orphaned",
  174|                   notes="Built but zero runtime callers (F-013); CapitalPolicy/exposure/correlation siblings."))
  175| 
  176|     # ---- L6 Execution -----------------------------------------------------------
  177|     R.append(_rec("EXEC-001", "execution", 6, "ExecutionPlannerV1_2",
  178|                   evidence=[_ev("src/config_layer/execution_planner.py", "code", "ExecutionPlanner")],
  179|                   status="extant", notes="Derives entry/SL/TP/RR/TTL from accepted signals."))
  180|     R.append(_rec("EXEC-002", "execution", 6, "LiveEngine",
  181|                   evidence=[_ev("src/engines/live_engine.py", "code", "LiveEngine")],
  182|                   findings=["F-010"], status="stub",
  183|                   notes="Live path unverified (F-010); no slippage model (fixed 12bps). "
  184|                         "001's src/inout/executor.py does NOT exist — DOC_DRIFT."))
  185| 
  186|     # ---- Governance / meta (intent, not in the hierarchy) ----------------------
  187|     R.append(_rec("INTENT-001", "intent", 0, "PromotionManager",
  188|                   evidence=[_ev("src/governance/promotion_manager.py", "code", "PromotionManager")],
  189|                   status="extant", notes="The only path to production; requires APPROVE ValidationReport."))
  190|     R.append(_rec("INTENT-002", "intent", 0, "ConfigIntegrity",
  191|                   evidence=[_ev("src/governance/config_integrity.py", "code", "audit")],
  192|                   findings=["F-006"], status="orphaned",
  193|                   notes="Real check but ORPHANED — gates nothing at runtime, CLI-only (F-006)."))
  194|     return R

### scripts.governance.seed_framework_registry:_rec  (scripts/governance/seed_framework_registry.py:37-48)
   37| def _rec(
   38|     rid: str, rtype: str, level: int, name: str, *,
   39|     parent: str | None = None, children: list[str] | None = None,
   40|     evidence: list[dict] | None = None, findings: list[str] | None = None,
   41|     tests: list[str] | None = None, status: str, notes: str = "",
   42| ) -> dict:
   43|     return {
   44|         "id": rid, "type": rtype, "level": level, "name": name,
   45|         "parent": parent, "children": children or [],
   46|         "evidence": evidence or [], "findings": findings or [], "tests": tests or [],
   47|         "status": status, "created": _TS, "last_validated": _TS, "notes": notes,
   48|     }
TRIVIAL (omitted, <= 4 lines): main, _ev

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


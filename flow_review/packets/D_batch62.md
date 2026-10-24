EPIC-86 TIER D batch 62 (wave D2): 12 flows, ~1392 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0292 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0292 (tier D) - root scripts.governance.feature_certification_state:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _artifact_hashes -> _resolve_artifact_path -> load_events [i] -> _print_status [i]
- Called from: scripts.governance.feature_certification_state:_evidence_hash_match, scripts.governance.feature_certification_state:main
KNOWN (already recorded - do NOT re-report these):
- F-062: [FIX SHIPPED 2026-07-31] The feature-DAG spine was stale against schema v4.0, so `feature_surface_query --summary` reported `surface_status:
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_certification_state:_artifact_hashes  (scripts/governance/feature_certification_state.py:242-258)
  242| def _artifact_hashes(path_str: str) -> dict[str, str | bool]:
  243|     """Return both byte and canonical-text hashes for a provenance artifact when possible."""
  244|     path = _resolve_artifact_path(path_str)
  245|     if not path.exists() or not path.is_file():
  246|         return {"exists": False}
  247|     raw = path.read_bytes()
  248|     out: dict[str, str | bool] = {
  249|         "exists": True,
  250|         "path": str(path),
  251|         "bytes_sha256": hashlib.sha256(raw).hexdigest(),
  252|     }
  253|     try:
  254|         text = path.read_text(encoding="utf-8")
  255|     except Exception:  # noqa: BLE001
  256|         return out
  257|     out["canonical_text_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
  258|     return out

### scripts.governance.feature_certification_state:_print_status  (scripts/governance/feature_certification_state.py:394-412)
  394| def _print_status(state: dict[str, dict], dag: dict) -> None:
  395|     by_layer: dict[int | None, list[dict]] = {}
  396|     for s in state.values():
  397|         by_layer.setdefault(s["layer"], []).append(s)
  398|     print("=== Feature certification frontier ===")
  399|     # A SUPERSEDED feature_name that no longer exists as a DAG node (e.g. a v3.0 name renamed
  400|     # away by a schema migration -- candle_range/macd_hist_raw/macd_hist_z superseding
  401|     # wick_size/macd_hist, Semantic Layer Certification Audit 2026-07-31 Tier 1 item 2) has no
  402|     # `layer` in the CURRENT dag, so `layer_of.get(f)` in resolve_state() returns None. Sort with
  403|     # None last (an int key can't be compared to None directly) rather than crashing.
  404|     for lvl in sorted(by_layer, key=lambda x: (x is None, x)):
  405|         print(f"\n--- layer {lvl if lvl is not None else 'RETIRED (name not in current DAG)'} ---")
  406|         for s in sorted(by_layer[lvl], key=lambda x: x["feature_name"]):
  407|             blk = f"  pending:{s['blocking_dependencies']}" if s["blocking_dependencies"] else ""
  408|             print(f"  {s['feature_name']:26s} {s['effective_state']:18s}{blk}")
  409|     counts: dict[str, int] = {}
  410|     for s in state.values():
  411|         counts[s["effective_state"]] = counts.get(s["effective_state"], 0) + 1
  412|     print(f"\nfrontier: {counts}")
TRIVIAL (omitted, <= 4 lines): _resolve_artifact_path, load_events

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


============================== PACKET D-0296 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0296 (tier D) - root scripts.governance.feature_surface_query:AmbiguousAliasError.__str__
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AmbiguousAliasError.__str__ -> FeatureSurfaceIndex.get [i] -> FeatureSurfaceIndex.resolve_name -> AmbiguousAliasError.__init__ -> FeatureSurfaceIndex.filter [i] -> FeatureSurfaceIndex.list_vector -> FeatureSurfaceIndex.summary [i] -> _print_feature [i]
- Called from: scripts.governance.feature_surface_query:main
KNOWN (already recorded - do NOT re-report these):
- F-062: [FIX SHIPPED 2026-07-31] The feature-DAG spine was stale against schema v4.0, so `feature_surface_query --summary` reported `surface_status:

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_surface_query:FeatureSurfaceIndex.resolve_name  (scripts/governance/feature_surface_query.py:820-842)
  820|     def resolve_name(self, q: str) -> Optional[str]:
  821|         """Resolve a name/FEATURE_ID/alias to a row key.
  822| 
  823|         Row names (vector members AND identity-only shadow rows) resolve to
  824|         themselves. Ambiguous aliases raise AmbiguousAliasError (fail closed).
  825|         """
  826|         if q in self.rows:
  827|             return q
  828|         if q in self.by_feature_id:
  829|             return self.by_feature_id[q]
  830|         if q in self.by_alias_ambiguous:
  831|             raise AmbiguousAliasError(q, self.by_alias_ambiguous[q])
  832|         if q in self.by_alias:
  833|             return self.by_alias[q]
  834|         # case-insensitive
  835|         ql = q.lower()
  836|         for k in self.rows:
  837|             if k.lower() == ql:
  838|                 return k
  839|         for k, v in self.by_feature_id.items():
  840|             if k.lower() == ql:
  841|                 return v
  842|         return None

### scripts.governance.feature_surface_query:FeatureSurfaceIndex.filter  (scripts/governance/feature_surface_query.py:853-873)
  853|     def filter(
  854|         self,
  855|         *,
  856|         pit: str | None = None,
  857|         closure: str | None = None,
  858|         search: str | None = None,
  859|         vector_only: bool = True,
  860|     ) -> list[dict]:
  861|         rows = self.list_vector() if vector_only else list(self.rows.values())
  862|         out = []
  863|         for r in rows:
  864|             if pit and (r.get("PIT_STATUS") or {}).get("pit_class_effective") != pit and (r.get("PIT_STATUS") or {}).get("pit_class") != pit:
  865|                 continue
  866|             if closure and (r.get("CLOSURE_STATUS") or {}).get("code_status") != closure:
  867|                 continue
  868|             if search:
  869|                 blob = json.dumps(r, default=str).lower()
  870|                 if search.lower() not in blob:
  871|                     continue
  872|             out.append(r)
  873|         return sorted(out, key=lambda x: (x.get("INDEX") is None, x.get("INDEX") or 999, x.get("NAME") or ""))

### scripts.governance.feature_surface_query:FeatureSurfaceIndex.summary  (scripts/governance/feature_surface_query.py:875-887)
  875|     def summary(self) -> dict:
  876|         vec = self.list_vector()
  877|         from collections import Counter
  878|         return {
  879|             "meta": self.meta,
  880|             "n_vector": len(vec),
  881|             "n_rows_total": len(self.rows),
  882|             "pit_histogram": dict(Counter((r.get("PIT_STATUS") or {}).get("pit_class_effective") for r in vec)),
  883|             "closure_histogram": dict(Counter((r.get("CLOSURE_STATUS") or {}).get("code_status") for r in vec)),
  884|             "n_with_config_keys": sum(1 for r in vec if r.get("CONFIG_KEYS")),
  885|             "n_with_test_references": sum(1 for r in vec if r.get("TEST_REFERENCE_HITS")),
  886|             "sources": self.sources,
  887|         }

### scripts.governance.feature_surface_query:_print_feature  (scripts/governance/feature_surface_query.py:973-1030)
  973| def _print_feature(row: dict, *, fields: list[str] | None = None) -> None:
  974|     if fields:
  975|         slim = {k: row.get(k) for k in fields if k in row}
  976|         print(json.dumps(slim, indent=2, default=str))
  977|         return
  978|     # human-readable card
  979|     print(f"══ {row.get('NAME')}  [{row.get('FEATURE_ID')}]  index={row.get('INDEX')}")
  980|     f = row.get("FORMULA") or {}
  981|     print(f"  FORMULA:     {f.get('formula_id')} — {f.get('formula')}")
  982|     if f.get("ontology_id"):
  983|         print(f"               ontology {f.get('ontology_id')} ({f.get('ontology_section')})")
  984|     print(f"  OHLCV:       {row.get('OHLCV_INPUTS')}")
  985|     print(f"  ALIASES:     {row.get('ALIASES')}")
  986|     prod = row.get("PRODUCERS") or {}
  987|     print(f"  PRODUCERS:   {prod.get('impl') or prod.get('impl_refs')}")
  988|     if prod.get("write_sites"):
  989|         print(f"               write_sites={prod['write_sites'][:3]}")
  990|     cons = row.get("CONSUMERS") or []
  991|     print(f"  CONSUMERS:   {len(cons)} → " + ", ".join(
  992|         f"{c.get('consumer')}{'*' if c.get('active') else ''}" for c in cons[:8]
  993|     ))
  994|     ck = row.get("CONFIG_KEYS") or []
  995|     print(f"  CONFIG KEYS: {len(ck)}")
  996|     for c in ck[:6]:
  997|         print(f"               {c.get('section') or ''}.{c.get('key')} [{c.get('verdict') or c.get('status')}]")
  998|     av = row.get("ACTIVE_VALUES") or []
  999|     if av:
 1000|         print(f"  ACTIVE VALS: " + "; ".join(f"{a.get('path')}={a.get('value')}" for a in av[:6]))
 1001|     ov = row.get("OVERRIDE_PATHS") or []
 1002|     if ov:
 1003|         print(f"  OVERRIDES:   " + ", ".join(o.get("name", str(o)) for o in ov[:6]))
 1004|     pit = row.get("PIT_STATUS") or {}
 1005|     print(f"  PIT:         {pit.get('pit_class_effective') or pit.get('pit_class')} — {pit.get('pit_note') or ''}")
 1006|     sem = row.get("SEMANTIC_STATE") or {}
 1007|     if sem.get("stateful"):
 1008|         _states = ", ".join(f"{v}={n}" for v, n in (sem.get("states") or {}).items())
 1009|         print(f"  L2 STATES:   {sem.get('fm_id')} [{sem.get('ontology_section')}] {_states}")
 1010|     else:
 1011|         print(f"  L2 STATES:   none declared — continuous ({sem.get('note') or 'no states block in the ontology'})")
 1012|     res = row.get("RESOLVER_BINDING") or {}
 1013|     # `required_when` (a predicate reads it) and `in_supply_set` (it is handed to
 1014|     # resolve()) are DIFFERENT facts — printed together so they cannot be conflated.
 1015|     print(f"  RESOLVER:    named_in_when={res.get('required_when')} "
 1016|           f"supplied={res.get('in_supply_set')} waived={res.get('waived')}"
 1017|           + (f"  [{res['note']}]" if res.get("note") else ""))
 1018|     rch = row.get("REACHABILITY") or {}
 1019|     print(f"  REACH:       producer={rch.get('has_producer')} consumers={rch.get('n_consumers')} "
 1020|           f"cfg={rch.get('n_config_keys')} rr_active={rch.get('rr_model_dim_active')} "
 1021|           f"zone_mass={rch.get('zone_weight_mass')}")
 1022|     cl = row.get("CLOSURE_STATUS") or {}
 1023|     # A vector member absent from the closure audit reads NOT_IN_CLOSURE_AUDIT, not None:
 1024|     # "never certified" and "no data" must not look identical (F-079/F-083/F-085 class).
 1025|     _closure = cl.get("code_status") or (
 1026|         "NOT_IN_CLOSURE_AUDIT" if row.get("_vector_member") else None
 1027|     )
 1028|     print(f"  CLOSURE:     {_closure}  doc={cl.get('doc_alignment')}")
 1029|     tests = row.get("TEST_REFERENCE_HITS") or []
 1030|     print(f"  TEST REFS:   {len(tests)} (textual, not behavioral coverage) → {', '.join(tests[:5])}")
TRIVIAL (omitted, <= 4 lines): AmbiguousAliasError.__str__, FeatureSurfaceIndex.get, AmbiguousAliasError.__init__, FeatureSurfaceIndex.list_vector

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314]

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


============================== PACKET D-0346 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0346 (tier D) - root scripts.maintenance.check_governance_invariants:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> requires_run -> _norm -> _staged_paths -> _run_green_floor
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.check_governance_invariants:main  (scripts/maintenance/check_governance_invariants.py:175-188)
  175| def main(argv: list[str]) -> int:
  176|     run_all = "--all" in argv[1:]
  177| 
  178|     if not run_all and not requires_run(_staged_paths()):
  179|         return 0  # no governed paths staged — gate not applicable
  180| 
  181|     rc = _run_green_floor()
  182|     if rc != 0:
  183|         sys.stderr.write(
  184|             "\nGovernance-invariant gate FAILED (Program E-001).\n"
  185|             "  The curated green floor must stay green for governed changes.\n"
  186|             "  Fix the failing test, or bypass a trivial change with: git commit --no-verify\n"
  187|         )
  188|     return rc

### scripts.maintenance.check_governance_invariants:requires_run  (scripts/maintenance/check_governance_invariants.py:147-153)
  147| def requires_run(changed_paths: list[str]) -> bool:
  148|     """True if any staged path is governed (under a prefix, or an exact governed file)."""
  149|     for raw in changed_paths:
  150|         p = _norm(raw)
  151|         if p.startswith(GOVERNED_PREFIXES) or p in GOVERNED_FILES:
  152|             return True
  153|     return False

### scripts.maintenance.check_governance_invariants:_staged_paths  (scripts/maintenance/check_governance_invariants.py:159-164)
  159| def _staged_paths() -> list[str]:
  160|     out = subprocess.run(
  161|         ["git", "diff", "--cached", "--name-only"],
  162|         capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
  163|     ).stdout
  164|     return [ln for ln in out.splitlines() if ln.strip()]

### scripts.maintenance.check_governance_invariants:_run_green_floor  (scripts/maintenance/check_governance_invariants.py:167-172)
  167| def _run_green_floor() -> int:
  168|     """Run the curated floor; return pytest's exit code."""
  169|     return subprocess.run(
  170|         [sys.executable, "-m", "pytest", "-q", *GREEN_FLOOR],
  171|         check=False,
  172|     ).returncode
TRIVIAL (omitted, <= 4 lines): _norm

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


============================== PACKET D-0256 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0256 (tier D) - root scripts.data.fetch_candles_mt5:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-035: The entry-information null generalizes from crypto to FX majors — first non-crypto asset-class test

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_candles_mt5:main  (scripts/data/fetch_candles_mt5.py:73-94)
   73| def main(argv: list[str] | None = None) -> int:
   74|     args = _parse_args(argv or sys.argv[1:])
   75| 
   76|     pair = args.pair.upper().replace("/", "")
   77|     section = {
   78|         "symbol":     (args.symbol or pair).upper(),
   79|         "timeframe":  args.timeframe.upper(),
   80|         "start_date": args.start,
   81|         "end_date":   args.end,
   82|         "output_dir": args.out,
   83|         "out_name":   pair,   # canonical filename stem, independent of broker symbol
   84|     }
   85| 
   86|     try:
   87|         cfg = MT5FetcherConfig.from_section(section)
   88|         fetcher = MT5CandleFetcher(cfg)
   89|         path = fetcher.fetch()
   90|         print(f"  wrote -> {path}")
   91|         return 0
   92|     except (KeyError, ValueError, RuntimeError) as exc:
   93|         print(f"ERROR: {exc}", file=sys.stderr)
   94|         return 1

### scripts.data.fetch_candles_mt5:_parse_args  (scripts/data/fetch_candles_mt5.py:48-70)
   48| def _parse_args(argv: list[str]) -> argparse.Namespace:
   49|     parser = argparse.ArgumentParser(
   50|         description="Fetch historical OHLCV candles from MetaTrader 5 -> Tradelatest CSV",
   51|         formatter_class=argparse.RawDescriptionHelpFormatter,
   52|         epilog=__doc__,
   53|     )
   54|     parser.add_argument(
   55|         "--pair", required=True, metavar="PAIR",
   56|         help="Canonical pair / output stem, e.g. EURUSD, XAUUSD (file is {PAIR}_{TF}.csv).",
   57|     )
   58|     parser.add_argument(
   59|         "--symbol", default=None, metavar="SYM",
   60|         help="Broker symbol name if it differs from --pair (e.g. GOLD for XAUUSD). "
   61|              "Defaults to --pair.",
   62|     )
   63|     parser.add_argument(
   64|         "--timeframe", default="M15",
   65|         help="Candle timeframe: M1 M5 M15 M30 H1 H4 D1 (default: M15).",
   66|     )
   67|     parser.add_argument("--start", required=True, metavar="YYYY-MM-DD", help="Start date (UTC, inclusive)")
   68|     parser.add_argument("--end",   required=True, metavar="YYYY-MM-DD", help="End date (UTC, exclusive)")
   69|     parser.add_argument("--out", default="data", metavar="DIR", help="Output directory (default: data)")
   70|     return parser.parse_args(argv)
STUBS (callees outside this flow - signature + first docstring line only)
- inout.mt5_candle_fetcher:MT5CandleFetcher.__init__  src/inout/mt5_candle_fetcher.py:122  `def __init__(self, cfg: MT5FetcherConfig) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.fetch[4], ?.from_section[6]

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


============================== PACKET D-0259 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0259 (tier D) - root scripts.data.fetch_perp_funding:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_perp_funding:main  (scripts/data/fetch_perp_funding.py:72-123)
   72| def main(argv: list[str] | None = None) -> int:
   73|     args = _parse_args(argv or sys.argv[1:])
   74| 
   75|     config_path = Path(args.config)
   76|     if not config_path.exists():
   77|         print(f"ERROR: config not found: {config_path}", file=sys.stderr)
   78|         return 1
   79| 
   80|     with open(config_path, encoding="utf-8") as fh:
   81|         prod_cfg = json.load(fh)
   82| 
   83|     section: dict = dict(prod_cfg.get("perp_funding_data", {}))
   84|     if not section:
   85|         print(
   86|             "ERROR: 'perp_funding_data' section missing from config. "
   87|             "Add it to the active production config.",
   88|             file=sys.stderr,
   89|         )
   90|         return 1
   91| 
   92|     if args.out:
   93|         section["out_dir"] = args.out
   94| 
   95|     signals = tuple(s.strip().lower() for s in args.signals.split(",") if s.strip())
   96| 
   97|     try:
   98|         cfg = PerpFetcherConfig.from_section(section)
   99|         fetcher = PerpFundingFetcher(cfg)
  100|     except (KeyError, ValueError, RuntimeError) as exc:
  101|         print(f"ERROR: {exc}", file=sys.stderr)
  102|         return 1
  103| 
  104|     if args.all:
  105|         instruments = list(cfg.instruments)
  106|     elif args.instrument:
  107|         instruments = [args.instrument.upper()]
  108|     else:
  109|         print("ERROR: specify --instrument SYMBOL or --all", file=sys.stderr)
  110|         return 1
  111| 
  112|     success = 0
  113|     for instr in instruments:
  114|         try:
  115|             paths = fetcher.fetch(instr, args.start, args.end, signals)
  116|             for sig, path in paths.items():
  117|                 print(f"  {instr} {sig} -> {path}")
  118|             success += 1
  119|         except Exception as exc:  # noqa: BLE001 - report-and-continue per instrument
  120|             print(f"ERROR: {instr} fetch failed — {exc}", file=sys.stderr)
  121| 
  122|     print(f"Done: {success}/{len(instruments)} instrument(s) fetched.")
  123|     return 0 if success == len(instruments) else 1

### scripts.data.fetch_perp_funding:_parse_args  (scripts/data/fetch_perp_funding.py:53-69)
   53| def _parse_args(argv: list[str]) -> argparse.Namespace:
   54|     parser = argparse.ArgumentParser(
   55|         description="Fetch Binance perp funding + basis history -> CSV",
   56|         formatter_class=argparse.RawDescriptionHelpFormatter,
   57|         epilog=__doc__,
   58|     )
   59|     parser.add_argument("--instrument", default=None, help="Single symbol, e.g. BNBUSDT")
   60|     parser.add_argument("--all", action="store_true", help="Fetch every configured instrument")
   61|     parser.add_argument("--start", required=True, metavar="YYYY-MM-DD", help="Start date (UTC, inclusive)")
   62|     parser.add_argument("--end", required=True, metavar="YYYY-MM-DD", help="End date (UTC, exclusive)")
   63|     parser.add_argument(
   64|         "--signals", default="funding,basis",
   65|         help="Comma-separated subset of {funding,basis} (default: funding,basis)",
   66|     )
   67|     parser.add_argument("--out", default=None, metavar="DIR", help="Output directory (default: config out_dir)")
   68|     parser.add_argument("--config", default=_DEFAULT_CONFIG, metavar="PATH", help="Path to production config JSON")
   69|     return parser.parse_args(argv)
STUBS (callees outside this flow - signature + first docstring line only)
- inout.perp_funding_fetcher:PerpFundingFetcher.__init__  src/inout/perp_funding_fetcher.py:175  `def __init__(self, cfg: PerpFetcherConfig) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.fetch[4], ?.from_section[6]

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


============================== PACKET D-0628 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0628 (tier D) - root scripts.training.phase5_calibration:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.training] (authority: CLAUDE.md 4 (schema hash is load-bearing), 11 Phase 3; F-004, F-050, F-060, F-076, F-118)
  - Any change to CANONICAL_FEATURES/FEATURE_SCHEMA invalidates the baseline; a trainer must read the active feature schema (currently v8.0, 71 dims after F-118) and record its hash, not assume 38/39/48/54 dims (CLAUDE.md 4; F-076, F-118).
  - Label sources must not be the F-022 detection stream without a forward_walk re-derive (F-041B, F-045, F-060).
  - Model registration goes through model_registry.py (GOV-3 atomic promotion, PROMOTION_MARGIN=2%) after the Phase-5 calibration gate (CLAUDE.md 11 Phase 3); a script that writes models/* directly bypasses that gate.
  - A trained artifact earns no runtime authority from existing (F-004 use_bitnet false on active; F-005 TradeNet unwired).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _apply_feature_mask -> audit_report [i] -> rr_to_class -> checksum_vector -> run_calibration [i] -> _leave_one_out_cv -> verify_gaussian_model [i] -> _pass_fail
- Called from: scripts.training.phase5_calibration:main, scripts.training.phase5_calibration:verify_tradenet_model
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.training.phase5_calibration:audit_report  (scripts/training/phase5_calibration.py:748-806)
  748| def audit_report(dataset: TradeDataset) -> None:
  749|     X, y_rr, n = dataset.X, dataset.y_rr, len(dataset.X)
  750|     W = 66
  751|     print(f"\n{'=' * W}")
  752|     print(f"  PHASE-5 DATA AUDIT  (schema v{SCHEMA_VERSION})")
  753|     print(f"{'=' * W}")
  754|     print(f"  Source      : {dataset.source}")
  755|     print(f"  Samples     : {n}")
  756|     print(f"  Features    : {GAUSSIAN_SCHEMA.n_features} (GAUSSIAN_SCHEMA -- no zero-fill)")
  757|     print(f"  Instruments : {', '.join(dataset.instruments)}")
  758| 
  759|     if n < MIN_GAUSSIAN_SAMPLES:
  760|         print(f"\n  WARNING: {n} samples < minimum {MIN_GAUSSIAN_SAMPLES}. "
  761|               "High variance expected.")
  762| 
  763|     # RR distribution
  764|     y_cls   = [rr_to_class(r) for r in y_rr]
  765|     labels  = ["<0 (loss)", "0-1R (small)", "1-2R (mid)", ">2R (strong)"]
  766|     counts  = [y_cls.count(c) for c in range(4)]
  767|     print(f"\n-- RR DISTRIBUTION {'-' * 45}")
  768|     for lbl, cnt in zip(labels, counts):
  769|         pct = cnt / n if n else 0
  770|         print(f"  {lbl:<14}  {cnt:>4}  {pct:>5.1%}  {'#' * int(pct * 32)}")
  771|     if counts[0] / n > 0.55:
  772|         print(f"\n  WARNING: {counts[0]/n:.0%} losses. Use CV corr, not accuracy.")
  773| 
  774|     # Feature stats
  775|     print(f"\n-- FEATURE STATISTICS {'-' * 42}")
  776|     print(f"  {'Feature':<22}  {'Mean':>8}  {'Std':>8}  {'Min':>8}  {'Max':>8}")
  777|     for fi, fname in enumerate(GAUSSIAN_SCHEMA.feature_names):
  778|         vals = [x[fi] for x in X]
  779|         mean = sum(vals) / n
  780|         std  = (sum((v - mean) ** 2 for v in vals) / n) ** 0.5
  781|         flag = "  ZERO-VARIANCE WARNING" if std < 1e-6 else ""
  782|         print(f"  {fname:<22}  {mean:>8.4f}  {std:>8.4f}  {min(vals):>8.4f}  {max(vals):>8.4f}{flag}")
  783| 
  784|     # Per-instrument
  785|     if dataset.trades:
  786|         by_instr: dict[str, list[float]] = defaultdict(list)
  787|         for t in dataset.trades:
  788|             try:
  789|                 rr = float(t.get("pnl_rr_net", ""))
  790|                 by_instr[str(t.get("instrument", "?"))].append(rr)
  791|             except (TypeError, ValueError):
  792|                 pass
  793|         if by_instr:
  794|             print(f"\n-- PER-INSTRUMENT {'-' * 47}")
  795|             for instr, rrs in sorted(by_instr.items()):
  796|                 wr  = sum(1 for r in rrs if r > 0) / len(rrs)
  797|                 avg = sum(rrs) / len(rrs)
  798|                 print(f"  {instr:<12}  n={len(rrs):>4}  WR={wr:.0%}  AvgRR={avg:+.3f}R")
  799| 
  800|     # Data lineage
  801|     if X:
  802|         print(f"\n-- DATA LINEAGE {'-' * 49}")
  803|         print(f"  schema_checksum : {GAUSSIAN_SCHEMA.checksum}")
  804|         print(f"  X[0] checksum   : {checksum_vector(X[0])}")
  805|         print(f"  schema_version  : {SCHEMA_VERSION}")
  806|     print(f"{'=' * W}\n")

### scripts.training.phase5_calibration:rr_to_class  (scripts/training/phase5_calibration.py:62-71)
   62| def rr_to_class(rr: float) -> int:
   63|     """Map pnl_rr_net float to 4-class label used by GaussianNBModel."""
   64|     if rr < 0:
   65|         return 0   # loss
   66|     elif rr < 1.0:
   67|         return 1   # small win
   68|     elif rr < 2.0:
   69|         return 2   # mid win
   70|     else:
   71|         return 3   # big win

### scripts.training.phase5_calibration:run_calibration  (scripts/training/phase5_calibration.py:623-702)
  623| def run_calibration(
  624|     dataset:     TradeDataset,
  625|     train_ratio: float = 0.70,
  626|     run_loo:     bool  = False,
  627|     version:     str   = "",
  628| ) -> CalibrationResult:
  629|     """
  630|     Full calibration pipeline.
  631|     1. train_gaussian()        → GaussianNBModel + scaler + train_metrics
  632|     2. cross_val_gaussian()    → stability metrics
  633|     3. evaluate_gaussian()     → GaussianEvalResult on full dataset
  634|     4. LOO-CV                  → if run_loo or n < 500
  635|     5. Verdict                 → integration_approved decision
  636|     """
  637|     X, y_rr = dataset.X, dataset.y_rr
  638|     n = len(X)
  639|     log.info(f"run_calibration: n={n} instruments={dataset.instruments}")
  640| 
  641|     # 1. Train
  642|     model, scaler, train_metrics = train_gaussian(X, y_rr, train_ratio=train_ratio)
  643|     log.info(f"train_gaussian: corr={train_metrics['corr_expected_rr']:+.4f} "
  644|              f"cal_err={train_metrics['calibration_error']:.4f}")
  645| 
  646|     # 2. Cross-validation
  647|     try:
  648|         cv_metrics = cross_val_gaussian(X, y_rr, n_folds=3)
  649|         log.info(f"cross_val: mean={cv_metrics['corr_mean']:+.4f} "
  650|                  f"std={cv_metrics['corr_std']:.4f} stable={cv_metrics['stable']}")
  651|     except ValueError as e:
  652|         log.warning(f"cross_val_gaussian skipped: {e}")
  653|         cv_metrics = {"corr_mean": 0.0, "corr_std": 0.0, "stable": False, "n_folds": 0}
  654| 
  655|     # 3. Full-dataset evaluation
  656|     eval_result = evaluate_gaussian(model, scaler, X, y_rr)
  657|     log.info(f"evaluate_gaussian: corr={eval_result.corr_expected_rr:+.4f}")
  658| 
  659|     # 4. LOO-CV
  660|     loo_metrics = None
  661|     if run_loo or n < 500:
  662|         log.info(f"Running LOO-CV ({n} folds)...")
  663|         y_cls    = [rr_to_class(r) for r in y_rr]
  664|         X_scaled = scaler.transform(X)
  665|         loo_metrics = _leave_one_out_cv(model, X_scaled, y_cls, y_rr)
  666|         log.info(f"LOO: corr={loo_metrics.get('loo_corr', 0):+.4f} n={loo_metrics['n_loo']}")
  667| 
  668|     # 5. Verdict
  669|     corr     = eval_result.corr_expected_rr
  670|     stable   = cv_metrics.get("stable", False)
  671|     cv_mean  = cv_metrics.get("corr_mean", 0.0)
  672| 
  673|     if corr >= MIN_LOO_CORR_FOR_INTEGRATION and stable:
  674|         approved = True
  675|         verdict  = (f"APPROVED -- corr={corr:+.4f} >= {MIN_LOO_CORR_FOR_INTEGRATION} "
  676|                     f"and CV stable (std={cv_metrics.get('corr_std', 0):.4f})")
  677|     elif corr >= MIN_LOO_CORR_FOR_INTEGRATION and not stable:
  678|         approved = False
  679|         verdict  = (f"UNSTABLE -- corr={corr:+.4f} passes threshold but "
  680|                     f"CV std={cv_metrics.get('corr_std', 0):.4f} >= 0.05. Collect more data.")
  681|     elif corr > 0:
  682|         approved = False
  683|         verdict  = (f"MARGINAL -- corr={corr:+.4f} positive but below "
  684|                     f"integration threshold {MIN_LOO_CORR_FOR_INTEGRATION}.")
  685|     else:
  686|         approved = False
  687|         verdict  = (f"REJECTED -- corr={corr:+.4f} <= 0. "
  688|                     f"GaussianNB adds no signal. Accumulate more diverse trade history.")
  689| 
  690|     if loo_metrics and loo_metrics.get("loo_corr", 0) < 0 and approved:
  691|         approved = False
  692|         verdict += (f" [OVERRIDE: LOO corr={loo_metrics['loo_corr']:+.4f} < 0 "
  693|                     f"-- signal does not generalise out-of-sample]")
  694| 
  695|     return CalibrationResult(
  696|         n_samples=n, n_instruments=dataset.n_instruments,
  697|         instruments=dataset.instruments, schema_version=SCHEMA_VERSION,
  698|         model=model, scaler=scaler,
  699|         train_metrics=train_metrics, cv_metrics=cv_metrics,
  700|         eval_result=eval_result, loo_metrics=loo_metrics,
  701|         integration_approved=approved, verdict=verdict,
  702|     )

### scripts.training.phase5_calibration:_leave_one_out_cv  (scripts/training/phase5_calibration.py:705-741)
  705| def _leave_one_out_cv(
  706|     model:    GaussianNBModel,
  707|     X_scaled: list[list[float]],
  708|     y_cls:    list[int],
  709|     y_rr:     list[float],
  710| ) -> dict:
  711|     """LOO-CV: re-trains fresh model for each held-out sample."""
  712|     n = len(X_scaled)
  713|     predicted: list[float] = []
  714|     actual:    list[float] = []
  715|     for i in range(n):
  716|         X_tr = [X_scaled[j] for j in range(n) if j != i]
  717|         y_tr = [y_cls[j]    for j in range(n) if j != i]
  718|         if len(set(y_tr)) < 2:
  719|             continue
  720|         fold_model = GaussianNBModel()
  721|         fold_model.fit(X_tr, y_tr)
  722|         exp_rr, _, _ = fold_model.predict_expected_rr(X_scaled[i])
  723|         predicted.append(exp_rr)
  724|         actual.append(y_rr[i])
  725| 
  726|     n2 = len(predicted)
  727|     if n2 < 5:
  728|         return {"loo_corr": float("nan"), "n_loo": n2}
  729| 
  730|     mp  = sum(predicted) / n2
  731|     ma  = sum(actual)    / n2
  732|     cov = sum((p - mp) * (a - ma) for p, a in zip(predicted, actual)) / n2
  733|     sp  = (sum((p - mp) ** 2 for p in predicted) / n2) ** 0.5
  734|     sa  = (sum((a - ma) ** 2 for a in actual)    / n2) ** 0.5
  735|     corr = cov / (sp * sa) if sp > 0 and sa > 0 else 0.0
  736|     return {
  737|         "loo_corr":          round(corr, 4),
  738|         "n_loo":             n2,
  739|         "mean_predicted_rr": round(sum(predicted) / n2, 4),
  740|         "mean_actual_rr":    round(sum(actual)    / n2, 4),
  741|     }

### scripts.training.phase5_calibration:verify_gaussian_model  (scripts/training/phase5_calibration.py:813-898)
  813| def verify_gaussian_model(
  814|     model_path: Path,
  815|     test_X:     list[list[float]],
  816|     test_y_rr:  list[float],
  817| ) -> bool:
  818|     """
  819|     Load saved Gaussian model from disk and run inference on test set.
  820| 
  821|     Asserts:
  822|     - Model loads without error
  823|     - Predictions have correct shape (n_test,)
  824|     - All predicted RR values are finite
  825|     - Correlation with actual RR is computable
  826| 
  827|     Returns True if all checks pass.
  828|     """
  829|     W = 66
  830|     print(f"\n{'-' * W}")
  831|     print(f"  GAUSSIAN POST-TRAINING VERIFICATION")
  832|     print(f"{'-' * W}")
  833| 
  834|     passed_all = True
  835| 
  836|     # 1. Load model
  837|     try:
  838|         loaded_model, loaded_scaler, _ = load_gaussian_model(
  839|             str(model_path.relative_to(Path("models")))
  840|         )
  841|         _pass_fail("Load saved model", True, f"{model_path}")
  842|     except Exception as e:
  843|         _pass_fail("Load saved model", False, str(e))
  844|         return False
  845| 
  846|     # 2. Shape check
  847|     try:
  848|         n_test = len(test_X)
  849|         X_scaled = loaded_scaler.transform(test_X)
  850|         pred_rr = [loaded_model.predict_expected_rr(x)[0] for x in X_scaled]
  851|         shape_ok = len(pred_rr) == n_test
  852|         _pass_fail("Inference output shape", shape_ok,
  853|                    f"expected {n_test}, got {len(pred_rr)}")
  854|         if not shape_ok:
  855|             passed_all = False
  856|     except Exception as e:
  857|         _pass_fail("Inference output shape", False, str(e))
  858|         return False
  859| 
  860|     # 3. Value range check
  861|     all_finite = all(math.isfinite(v) for v in pred_rr)
  862|     _pass_fail("All predictions finite", all_finite,
  863|                f"n_predictions={len(pred_rr)}")
  864|     if not all_finite:
  865|         passed_all = False
  866| 
  867|     # 4. Correlation check
  868|     try:
  869|         n = len(pred_rr)
  870|         mp = sum(pred_rr) / n
  871|         ma = sum(test_y_rr) / n
  872|         cov = sum((p - mp) * (a - ma) for p, a in zip(pred_rr, test_y_rr)) / n
  873|         sp = (sum((p - mp) ** 2 for p in pred_rr) / n) ** 0.5
  874|         sa = (sum((a - ma) ** 2 for a in test_y_rr) / n) ** 0.5
  875|         corr = cov / (sp * sa) if sp > 0 and sa > 0 else 0.0
  876|         corr_ok = math.isfinite(corr)
  877|         _pass_fail("Correlation computable", corr_ok,
  878|                    f"corr={corr:+.4f} on {n} test samples")
  879|         if not corr_ok:
  880|             passed_all = False
  881|     except Exception as e:
  882|         _pass_fail("Correlation computable", False, str(e))
  883|         passed_all = False
  884| 
  885|     # 5. Feature dim check
  886|     dim_ok = loaded_model.n_features == GAUSSIAN_SCHEMA.n_features
  887|     _pass_fail(
  888|         "Feature dimensions match schema",
  889|         dim_ok,
  890|         f"model={loaded_model.n_features}, schema={GAUSSIAN_SCHEMA.n_features}",
  891|     )
  892|     if not dim_ok:
  893|         passed_all = False
  894| 
  895|     print(f"{'-' * W}")
  896|     print(f"  Gaussian verification: {'ALL PASSED' if passed_all else 'SOME FAILED'}")
  897|     print(f"{'-' * W}\n")
  898|     return passed_all
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:train_gaussian  src/training/trainer.py:295  `def train_gaussian(`  - Train a GaussianNBModel on the full dataset.
- training.trainer:cross_val_gaussian  src/training/trainer.py:581  `def cross_val_gaussian(`  - FIX 4: Time-series cross-validation for stable Gaussian evaluation.
- training.evaluator:evaluate_gaussian  src/training/evaluator.py:84  `def evaluate_gaussian(`  - Evaluate a GaussianNBModel on (X_raw, y_rr_actual).
- training.trainer:GaussianNBModel.__init__  src/training/trainer.py:132  `def __init__(self) -> None:`
- training.trainer:GaussianNBModel.predict_expected_rr  src/training/trainer.py:215  `def predict_expected_rr(self, x: list[float]) -> tuple[float, float, list[float]]:`  - Returns (expected_rr, confidence, probabilities).
- training.trainer:load_gaussian_model  src/training/trainer.py:434  `def load_gaussian_model(`  - Load a Gaussian model bundle from models/<name>.
TRIVIAL (omitted, <= 4 lines): _apply_feature_mask, checksum_vector, _pass_fail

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


============================== PACKET D-0639 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0639 (tier D) - root scripts.training.train_trade_net_v2:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.training] (authority: CLAUDE.md 4 (schema hash is load-bearing), 11 Phase 3; F-004, F-050, F-060, F-076, F-118)
  - Any change to CANONICAL_FEATURES/FEATURE_SCHEMA invalidates the baseline; a trainer must read the active feature schema (currently v8.0, 71 dims after F-118) and record its hash, not assume 38/39/48/54 dims (CLAUDE.md 4; F-076, F-118).
  - Label sources must not be the F-022 detection stream without a forward_walk re-derive (F-041B, F-045, F-060).
  - Model registration goes through model_registry.py (GOV-3 atomic promotion, PROMOTION_MARGIN=2%) after the Phase-5 calibration gate (CLAUDE.md 11 Phase 3); a script that writes models/* directly bypasses that gate.
  - A trained artifact earns no runtime authority from existing (F-004 use_bitnet false on active; F-005 TradeNet unwired).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_input_matrix -> extract_labels [i] -> _one_r -> _train_model [i] -> _pos_weight -> _build_torch_model -> _weighted_bce -> _eval_metrics
- Called from: scripts.training.train_trade_net_v2:main
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_trade_net_v2:build_input_matrix  (scripts/training/train_trade_net_v2.py:173-193)
  173| def build_input_matrix(records: list[dict]) -> np.ndarray:
  174|     """Build (N, CANONICAL_FEATURE_DIM) feature matrix from opportunity records.
  175| 
  176|     Records without a usable ``features`` dict are skipped — callers must keep
  177|     index alignment with ``extract_labels`` via ``filter_usable_records`` first.
  178|     """
  179|     rows: list[list[float]] = []
  180|     for rec in records:
  181|         feats = rec.get("features")
  182|         if not isinstance(feats, dict):
  183|             continue
  184|         try:
  185|             vec = extract_feature_vector(feats)
  186|         except (ValueError, KeyError, TypeError, AssertionError):
  187|             continue
  188|         if len(vec) != INPUT_DIM:
  189|             continue
  190|         rows.append(vec)
  191|     if not rows:
  192|         return np.zeros((0, INPUT_DIM), dtype=np.float32)
  193|     return np.asarray(rows, dtype=np.float32)

### scripts.training.train_trade_net_v2:extract_labels  (scripts/training/train_trade_net_v2.py:148-170)
  148| def extract_labels(records: list[dict]) -> np.ndarray:
  149|     """Build (N, 3) label matrix [reaches_tp1, reaches_tp2, survives_be]."""
  150|     labels = np.zeros((len(records), 3), dtype=np.float32)
  151|     survives_unresolved = 0
  152|     for i, rec in enumerate(records):
  153|         outcome = _resolve_outcome(rec).upper()
  154|         labels[i, 0] = 1.0 if outcome in _TP1_OUTCOMES else 0.0
  155|         labels[i, 1] = 1.0 if outcome in _TP2_OUTCOMES else 0.0
  156|         if "mfe" in rec:
  157|             one_r = _one_r(rec)
  158|             try:
  159|                 mfe = float(rec["mfe"])
  160|             except (TypeError, ValueError):
  161|                 mfe = 0.0
  162|             labels[i, 2] = 1.0 if (one_r > 0 and mfe >= one_r) else 0.0
  163|         else:
  164|             labels[i, 2] = 0.0
  165|             survives_unresolved += 1
  166|     if survives_unresolved:
  167|         _emit("TRADENET_SURVIVES_BE_UNRESOLVED", "INFO",
  168|               {"n_unresolved": survives_unresolved,
  169|                "note": "records lacking 'mfe' default to survives_be=0"})
  170|     return labels

### scripts.training.train_trade_net_v2:_one_r  (scripts/training/train_trade_net_v2.py:134-140)
  134| def _one_r(rec: dict) -> float:
  135|     try:
  136|         entry = float(rec["entry"])
  137|         sl = float(rec["sl"])
  138|         return abs(entry - sl)
  139|     except (KeyError, TypeError, ValueError):
  140|         return 0.0

### scripts.training.train_trade_net_v2:_train_model  (scripts/training/train_trade_net_v2.py:254-304)
  254| def _train_model(
  255|     X: np.ndarray,
  256|     Y: np.ndarray,
  257|     *,
  258|     epochs: int = 100,
  259|     lr: float = 1e-3,
  260|     batch_size: int = 64,
  261| ):
  262|     """Train the 3-head model. Returns (model, scaler_mean, scaler_std, metrics)."""
  263|     import torch
  264|     import torch.nn as nn
  265|     from torch.utils.data import DataLoader, TensorDataset
  266| 
  267|     mean = X.mean(axis=0)
  268|     std = X.std(axis=0)
  269|     std = np.where(std < 1e-8, 1.0, std)
  270|     Xs = (X - mean) / std
  271| 
  272|     pw = [_pos_weight(Y[:, i]) for i in range(3)]
  273|     log.info("class balance pos_weight | tp1=%.2f tp2=%.2f survives_be=%.2f", *pw)
  274| 
  275|     model = _build_torch_model()
  276|     opt = torch.optim.Adam(model.parameters(), lr=lr)
  277|     bce = nn.BCELoss(reduction="none")
  278| 
  279|     Xt = torch.tensor(Xs, dtype=torch.float32)
  280|     Yt = torch.tensor(Y, dtype=torch.float32)
  281|     ds = TensorDataset(Xt, Yt)
  282|     bs = batch_size if 0 < batch_size <= len(Xt) else len(Xt)
  283|     loader = DataLoader(ds, batch_size=bs, shuffle=True)
  284| 
  285|     model.train()
  286|     for epoch in range(1, epochs + 1):
  287|         total = 0.0
  288|         for xb, yb in loader:
  289|             p1, p2, pb = model(xb)
  290|             loss = (
  291|                 _weighted_bce(bce, p1, yb[:, 0:1], pw[0])
  292|                 + _weighted_bce(bce, p2, yb[:, 1:2], pw[1])
  293|                 + _weighted_bce(bce, pb, yb[:, 2:3], pw[2])
  294|             )
  295|             opt.zero_grad()
  296|             loss.backward()
  297|             opt.step()
  298|             total += float(loss.item()) * xb.shape[0]
  299|         if epoch % 10 == 0 or epoch == 1 or epoch == epochs:
  300|             log.info("epoch %3d/%d | loss=%.4f", epoch, epochs, total / len(Xt))
  301| 
  302|     model.eval()
  303|     metrics = _eval_metrics(model, Xt, Yt)
  304|     return model, mean, std, metrics

### scripts.training.train_trade_net_v2:_pos_weight  (scripts/training/train_trade_net_v2.py:246-251)
  246| def _pos_weight(labels_col: np.ndarray) -> float:
  247|     n_pos = float((labels_col > 0.5).sum())
  248|     n_neg = float((labels_col <= 0.5).sum())
  249|     if n_pos <= 0:
  250|         return 1.0
  251|     return max(1.0, n_neg / n_pos)

### scripts.training.train_trade_net_v2:_build_torch_model  (scripts/training/train_trade_net_v2.py:219-243)
  219| def _build_torch_model():
  220|     import torch
  221|     import torch.nn as nn
  222| 
  223|     class TradeNetV2Net(nn.Module):
  224|         def __init__(self) -> None:
  225|             super().__init__()
  226|             self.fc1 = nn.Linear(INPUT_DIM, HIDDEN_1)
  227|             self.drop1 = nn.Dropout(0.2)
  228|             self.fc2 = nn.Linear(HIDDEN_1, HIDDEN_2)
  229|             self.head_tp1 = nn.Linear(HIDDEN_2, 1)
  230|             self.head_tp2 = nn.Linear(HIDDEN_2, 1)
  231|             self.head_be = nn.Linear(HIDDEN_2, 1)
  232| 
  233|         def forward(self, x):
  234|             h = torch.relu(self.fc1(x))
  235|             h = self.drop1(h)
  236|             h = torch.relu(self.fc2(h))
  237|             return (
  238|                 torch.sigmoid(self.head_tp1(h)),
  239|                 torch.sigmoid(self.head_tp2(h)),
  240|                 torch.sigmoid(self.head_be(h)),
  241|             )
  242| 
  243|     return TradeNetV2Net()

### scripts.training.train_trade_net_v2:_eval_metrics  (scripts/training/train_trade_net_v2.py:314-326)
  314| def _eval_metrics(model, Xt, Yt) -> dict:
  315|     import torch
  316|     with torch.no_grad():
  317|         p1, p2, pb = model(Xt)
  318|         preds = {"p_tp1": p1.cpu().numpy().ravel(),
  319|                  "p_tp2": p2.cpu().numpy().ravel(),
  320|                  "p_survives_be": pb.cpu().numpy().ravel()}
  321|     y = Yt.cpu().numpy()
  322|     out: dict = {}
  323|     for i, head in enumerate(HEAD_NAMES):
  324|         out[f"auc_{head}"] = _auc(y[:, i], preds[head])
  325|         out[f"pos_rate_{head}"] = float(y[:, i].mean())
  326|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.
- scripts.training.train_trade_net_v2:_resolve_outcome  scripts/training/train_trade_net_v2.py:130  `def _resolve_outcome(rec: dict) -> str:`
- scripts.training.train_trade_net_v2:_emit  scripts/training/train_trade_net_v2.py:459  `def _emit(event: str, severity: str, payload: dict) -> None:`
- config_layer.rr.rr_trained:RRPatternTrainer.train  src/config_layer/rr/rr_trained.py:203  `def train(`
- scripts.training.train_trade_net_v2:_auc  scripts/training/train_trade_net_v2.py:329  `def _auc(y_true: np.ndarray, y_score: np.ndarray) -> float:`  - Stdlib AUC via Mann-Whitney U; returns 0.5 when one class is absent.
TRIVIAL (omitted, <= 4 lines): _weighted_bce

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], ?.step[5]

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


============================== PACKET D-0002 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0002 (tier D) - root scripts.analysis.all_states_economic_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> pct -> tail_episodes
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.all_states_economic_probe:main  (scripts/analysis/all_states_economic_probe.py:67-151)
   67| def main() -> int:
   68|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
   69|     ap.add_argument("--atlas", default="results/decision_atlas_full")
   70|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   71|     ap.add_argument("--out", default="results/decision_atlas_full/all_states_economic_probe.json")
   72|     args = ap.parse_args()
   73| 
   74|     cost_model = load_cost_model()
   75|     print(f"cost model provenance: {json.dumps(cost_model.provenance(), indent=2)}")
   76| 
   77|     import pyarrow.parquet as pq
   78|     atlas = Path(ROOT / args.atlas)
   79|     dec = pq.read_table(atlas / "transition_decision.parquet").to_pylist()
   80|     atr_by_bar = {b["bar_index"]: b["live_atr"] for b in pq.read_table(atlas / "envelope_bar.parquet").to_pylist()}
   81|     corpus = load_corpus(ROOT / args.csv)
   82| 
   83|     by_state = {s: [d for d in dec if d["to_state"] == s and d["direction"]
   84|                     and not d["is_self_transition"]] for s in STATES}
   85|     for s, rows in by_state.items():
   86|         print(f"{s}: {len(rows)} directional decisions (pre-truncation)")
   87| 
   88|     results: dict[str, dict] = {}
   89|     for H in HORIZONS:
   90|         state_summaries = {}
   91|         for s in STATES:
   92|             rows_h = []
   93|             for d in by_state[s]:
   94|                 atr = atr_by_bar.get(d["bar_index"])
   95|                 if not atr:
   96|                     continue
   97|                 gross = close_at_horizon(corpus, d["bar_index"], d["direction"], atr, H)
   98|                 if gross is None:
   99|                     continue
  100|                 direction = "long" if d["direction"] == "LONG" else "short"
  101|                 cost_r = cost_model.cost_price(exit_kind="TIMEOUT", direction=direction, nights_held=0) / atr
  102|                 rows_h.append({"net_R": gross - cost_r, "episode_id": d["episode_id"]})
  103|             n = len(rows_h)
  104|             if n == 0:
  105|                 continue
  106|             net = [r["net_R"] for r in rows_h]
  107|             summary = {
  108|                 "n": n,
  109|                 "power": "INSUFFICIENT" if n < MIN_N else "WEAK",
  110|                 "net_mean": round(st.mean(net), 4), "net_median": round(st.median(net), 4),
  111|                 "net_p25": round(pct(net, 25), 4), "net_p75": round(pct(net, 75), 4),
  112|                 "net_p90": round(pct(net, 90), 4),
  113|                 "win_rate": round(sum(1 for x in net if x > 0) / n, 4),
  114|                 "top10pct_distinct_episodes": tail_episodes(rows_h, "net_R", 0.10, top=True),
  115|                 "bottom10pct_distinct_episodes": tail_episodes(rows_h, "net_R", 0.10, top=False),
  116|             }
  117|             state_summaries[s] = summary
  118|         results[f"H{H}"] = state_summaries
  119| 
  120|     artifact = {
  121|         "probe_id": "ALL-STATES-ECON-01",
  122|         "claim_class": "DESCRIPTIVE_ONLY",
  123|         "economic_claims_allowed": False,
  124|         "authority": "none",
  125|         "scope_note": (
  126|             "Only SWEEP/DISPLACEMENT/EXPANSION measured -- RETEST (n=24) and SHADOW_PENDING "
  127|             "(n=6) excluded, below the n=30 floor used throughout this investigation."
  128|         ),
  129|         "cost_model_provenance": cost_model.provenance(),
  130|         "results": results,
  131|     }
  132|     assert_no_claim_keys(artifact)
  133|     out = ROOT / args.out
  134|     out.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  135| 
  136|     for H in HORIZONS:
  137|         print(f"\n=== H={H} ===")
  138|         print(f"{'state':13s} {'n':>5s} {'power':>12s} {'net_med':>8s} {'net_p25':>8s} "
  139|               f"{'net_p75':>8s} {'net_p90':>8s} {'win%':>6s} {'top10_eps':>10s} {'bot10_eps':>10s}")
  140|         for s in STATES:
  141|             c = results[f"H{H}"].get(s)
  142|             if not c:
  143|                 continue
  144|             print(f"{s:13s} {c['n']:5d} {c['power']:>12s} {c['net_median']:8.4f} "
  145|                   f"{c['net_p25']:8.4f} {c['net_p75']:8.4f} {c['net_p90']:8.4f} "
  146|                   f"{100*c['win_rate']:6.1f} {c['top10pct_distinct_episodes']:10d} "
  147|                   f"{c['bottom10pct_distinct_episodes']:10d}")
  148| 
  149|     print(f"\nartifact: {out}")
  150|     print("DESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  151|     return 0

### scripts.analysis.all_states_economic_probe:pct  (scripts/analysis/all_states_economic_probe.py:52-58)
   52| def pct(xs: list[float], p: float) -> Optional[float]:
   53|     if not xs:
   54|         return None
   55|     s = sorted(xs)
   56|     k = (len(s) - 1) * p / 100.0
   57|     lo, hi = int(k), min(int(k) + 1, len(s) - 1)
   58|     return s[lo] + (s[hi] - s[lo]) * (k - lo)
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.costs_path:load_cost_model  src/research/probes/costs_path.py:18  `def load_cost_model(`
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- research.probes.horizon:close_at_horizon  src/research/probes/horizon.py:7  `def close_at_horizon(`  - gross_R for a hold-to-horizon, no-TP/SL object. None if the window is truncated.
- research.probes.governance:assert_no_claim_keys  src/research/probes/governance.py:9  `def assert_no_claim_keys(obj: Any, path: str = "") -> None:`  - A number that does not exist cannot be quoted. Enforce that mechanically.
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.
TRIVIAL (omitted, <= 4 lines): tail_episodes

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.provenance[2]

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


============================== PACKET D-0003 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0003 (tier D) - root scripts.analysis.all_states_persistence_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> verify_matches_sweep_specific -> walk_generalized
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.all_states_persistence_probe:main  (scripts/analysis/all_states_persistence_probe.py:112-205)
  112| def main() -> int:
  113|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  114|     ap.add_argument("--atlas", default="results/decision_atlas_full")
  115|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
  116|     ap.add_argument("--out", default="results/decision_atlas_full/all_states_persistence_probe.json")
  117|     args = ap.parse_args()
  118| 
  119|     atlas = Path(ROOT / args.atlas)
  120|     verify_matches_sweep_specific(atlas)
  121| 
  122|     cost_model = load_cost_model()
  123|     import pyarrow.parquet as pq
  124|     dec = {d["decision_id"]: d for d in pq.read_table(atlas / "transition_decision.parquet").to_pylist()}
  125|     episodes = pq.read_table(atlas / "episode.parquet").to_pylist()
  126|     episodes.sort(key=lambda e: e["episode_id"])
  127|     ep_index = {e["episode_id"]: k for k, e in enumerate(episodes)}
  128|     atr_by_bar = {b["bar_index"]: b["live_atr"] for b in pq.read_table(atlas / "envelope_bar.parquet").to_pylist()}
  129|     corpus = load_corpus(ROOT / args.csv)
  130| 
  131|     STATE_TABLES = {"SWEEP": "sweep_liquidity_fact.parquet",
  132|                     "DISPLACEMENT": "displacement_liquidity_fact.parquet",
  133|                     "EXPANSION": "expansion_liquidity_fact.parquet"}
  134| 
  135|     results: dict[str, dict] = {}
  136|     for state, fname in STATE_TABLES.items():
  137|         lf = pq.read_table(atlas / fname).to_pylist()
  138|         for r in lf:
  139|             r["cell"] = ("T" if r["breaker_present"] else "F") + ("T" if r["ob_present"] else "F")
  140|         cell_n = {}
  141|         for r in lf:
  142|             cell_n[r["cell"]] = cell_n.get(r["cell"], 0) + 1
  143|         powered_cells = [c for c, n in cell_n.items() if n >= MIN_N]
  144|         state_result = {"cell_population": cell_n, "powered_cells": powered_cells, "H20": {}}
  145|         H = 20
  146|         for cname in powered_cells:
  147|             buckets: dict[str, list[float]] = {"progressed": [], "reverted": [], "still_dwelling": []}
  148|             for r in lf:
  149|                 if r["cell"] != cname:
  150|                     continue
  151|                 d = dec[r["decision_id"]]
  152|                 k = ep_index.get(d["episode_id"])
  153|                 if k is None or episodes[k]["state"] != state:
  154|                     continue
  155|                 w = walk_generalized(episodes, k, H)
  156|                 atr = atr_by_bar.get(r["bar_index"])
  157|                 if not atr:
  158|                     continue
  159|                 gross = close_at_horizon(corpus, r["bar_index"], d["direction"], atr, H)
  160|                 if gross is None:
  161|                     continue
  162|                 direction = "long" if d["direction"] == "LONG" else "short"
  163|                 cost_r = cost_model.cost_price(exit_kind="TIMEOUT", direction=direction, nights_held=0) / atr
  164|                 net = gross - cost_r
  165|                 bucket = ("progressed" if w["reached_progress"]
  166|                           else "reverted" if w["reverted_never_progressed"] else "still_dwelling")
  167|                 buckets[bucket].append(net)
  168|             cellsum = {}
  169|             for b, vals in buckets.items():
  170|                 cellsum[b] = {
  171|                     "n": len(vals),
  172|                     "median": round(st.median(vals), 4) if vals else None,
  173|                     "mean": round(st.mean(vals), 4) if vals else None,
  174|                 }
  175|             state_result["H20"][cname] = cellsum
  176|         results[state] = state_result
  177| 
  178|     artifact = {
  179|         "probe_id": "ALL-STATES-PERSISTENCE-01",
  180|         "claim_class": "DESCRIPTIVE_ONLY",
  181|         "economic_claims_allowed": False,
  182|         "authority": "none",
  183|         "generalization_note": (
  184|             "'progressed' = reached a state with HIGHER CRT ordinal rank than the entry state, "
  185|             "before reverting to RANGE -- verified to reproduce the SWEEP-specific probe exactly "
  186|             "before being trusted on DISPLACEMENT/EXPANSION."
  187|         ),
  188|         "results": results,
  189|     }
  190|     out = ROOT / args.out
  191|     out.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  192| 
  193|     for state, r in results.items():
  194|         print(f"\n=== {state}: cell population {r['cell_population']}, powered={r['powered_cells']} ===")
  195|         for cname in r["powered_cells"]:
  196|             print(f"  {cname}:")
  197|             for b, s in r["H20"][cname].items():
  198|                 if s["n"] == 0:
  199|                     print(f"    {b:14s} n=0")
  200|                 else:
  201|                     print(f"    {b:14s} n={s['n']:4d}  median={s['median']:8.4f}  mean={s['mean']:8.4f}")
  202| 
  203|     print(f"\nartifact: {out}")
  204|     print("DESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  205|     return 0

### scripts.analysis.all_states_persistence_probe:verify_matches_sweep_specific  (scripts/analysis/all_states_persistence_probe.py:80-109)
   80| def verify_matches_sweep_specific(atlas: Path) -> None:
   81|     """Sanity gate: for SWEEP entries, this generalized walk must reproduce the SWEEP-specific
   82|     probe's reached_displacement rate exactly (both mean 'reached a state further along the
   83|     construction'). If it does not, the generalization is wrong -- abort before trusting it on
   84|     DISPLACEMENT/EXPANSION."""
   85| 
   86|     import pyarrow.parquet as pq
   87|     lf = pq.read_table(atlas / "sweep_liquidity_fact.parquet").to_pylist()
   88|     dec = {d["decision_id"]: d for d in pq.read_table(atlas / "transition_decision.parquet").to_pylist()}
   89|     episodes = pq.read_table(atlas / "episode.parquet").to_pylist()
   90|     episodes.sort(key=lambda e: e["episode_id"])
   91|     ep_index = {e["episode_id"]: k for k, e in enumerate(episodes)}
   92| 
   93|     old_rate, new_rate, n = 0, 0, 0
   94|     for r in lf:
   95|         d = dec[r["decision_id"]]
   96|         k = ep_index.get(d["episode_id"])
   97|         if k is None or episodes[k]["state"] != "SWEEP":
   98|             continue
   99|         old = walk_episode_chain(episodes, k, 20)
  100|         new = walk_generalized(episodes, k, 20)
  101|         old_rate += old["reached_displacement"]
  102|         new_rate += new["reached_progress"]
  103|         n += 1
  104|     if old_rate != new_rate:
  105|         raise AssertionError(
  106|             f"Generalization MISMATCH on SWEEP: sweep-specific reached_displacement={old_rate}/{n} "
  107|             f"vs generalized reached_progress={new_rate}/{n}. Not trusting the generalized walk."
  108|         )
  109|     print(f"verified: generalized walk reproduces SWEEP-specific probe exactly ({old_rate}/{n} both)")

### scripts.analysis.all_states_persistence_probe:walk_generalized  (scripts/analysis/all_states_persistence_probe.py:51-77)
   51| def walk_generalized(episodes: list[dict], start_k: int, horizon: int) -> dict:
   52|     """Generalized version of sweep_state_persistence_probe.walk_episode_chain: 'progressed'
   53|     means reaching any state with a HIGHER _RANK than the starting episode's own state, not a
   54|     hardcoded target. Stops at the first RANGE episode encountered, exactly as before."""
   55|     start_rank = _RANK.get(episodes[start_k]["state"], 0)
   56|     cum = 0
   57|     lag_progress = lag_range = None
   58|     k = start_k + 1
   59|     n = len(episodes)
   60|     while k < n and cum < horizon:
   61|         ep = episodes[k]
   62|         cum += ep["bars"]
   63|         if lag_progress is None and _RANK.get(ep["state"], 0) > start_rank and ep["state"] != "RANGE":
   64|             lag_progress = cum
   65|         if ep["state"] == "RANGE":
   66|             lag_range = cum
   67|             break
   68|         if ep.get("right_censored"):
   69|             break
   70|         k += 1
   71|     reached_progress = lag_progress is not None and lag_progress <= horizon
   72|     reverted_never_progressed = (lag_range is not None and lag_range <= horizon
   73|                                   and not reached_progress)
   74|     return {
   75|         "reached_progress": reached_progress,
   76|         "reverted_never_progressed": reverted_never_progressed,
   77|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.costs_path:load_cost_model  src/research/probes/costs_path.py:18  `def load_cost_model(`
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- research.probes.horizon:close_at_horizon  src/research/probes/horizon.py:7  `def close_at_horizon(`  - gross_R for a hold-to-horizon, no-TP/SL object. None if the window is truncated.
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.
- research.probes.persistence:walk_episode_chain  src/research/probes/persistence.py:5  `def walk_episode_chain(episodes: list[dict], start_k: int, horizon: int) -> dict:`  - episodes[start_k] is the SWEEP episode itself. Walk forward summing `bars`.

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


============================== PACKET D-0005 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0005 (tier D) - root scripts.analysis.analytics_evidence_class_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_payload -> read_registry -> classify -> corpus_evidence -> _candidate_files -> code_evidence -> _git_sha
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.analytics_evidence_class_census:main  (scripts/analysis/analytics_evidence_class_census.py:212-224)
  212| def main() -> int:
  213|     parser = argparse.ArgumentParser(description=__doc__)
  214|     parser.add_argument("--output-dir", type=Path, default=ROOT / "docs/governance")
  215|     parser.add_argument("--dry-run", action="store_true", help="Print counts without writing an artifact.")
  216|     args = parser.parse_args()
  217|     payload = build_payload()
  218|     print(json.dumps(payload["counts"], sort_keys=True))
  219|     if args.dry_run:
  220|         return 0
  221|     json_path, md_path = write_payload(payload, args.output_dir)
  222|     print(f"wrote {json_path.relative_to(ROOT)}")
  223|     print(f"wrote {md_path.relative_to(ROOT)}")
  224|     return 0

### scripts.analysis.analytics_evidence_class_census:build_payload  (scripts/analysis/analytics_evidence_class_census.py:157-182)
  157| def build_payload(root: Path = ROOT, now: datetime | None = None) -> dict:
  158|     now = now or datetime.now(UTC)
  159|     run_id = f"ec001_evidence_class_census_{now.strftime('%Y%m%d_%H%M%S')}"
  160|     rows = read_registry(root / REGISTRY.relative_to(ROOT))
  161|     classified = classify(rows, root)
  162|     counts = Counter(item["evidence_class"] for item in classified)
  163|     registry_bytes = (root / REGISTRY.relative_to(ROOT)).read_bytes()
  164|     return {
  165|         "census_id": "EC-001",
  166|         "classifier_version": CLASSIFIER_VERSION,
  167|         "run_id": run_id,
  168|         "generated_at_utc": now.isoformat(),
  169|         "git_commit_sha": _git_sha(root),
  170|         "registry_path": REGISTRY.relative_to(ROOT).as_posix(),
  171|         "registry_sha256": hashlib.sha256(registry_bytes).hexdigest(),
  172|         "classification_precedence": list(CLASSIFICATIONS),
  173|         "corpus_evidence_files": CORPUS_EVIDENCE_FILES,
  174|         "rules": {
  175|             "CORPUS_VERIFIED": "Field observed in a JSON object from an admissible local JSONL family file.",
  176|             "CODE_VERIFIED": "No corpus observation; direct source-field token in the declared producer module.",
  177|             "DECLARED_ONLY": "No corpus or code proof; a physical source field is declared by the lineage registry.",
  178|             "UNKNOWN": "The lineage row does not declare a physical source JSONL field.",
  179|         },
  180|         "counts": {classification: counts[classification] for classification in CLASSIFICATIONS},
  181|         "rows": classified,
  182|     }

### scripts.analysis.analytics_evidence_class_census:read_registry  (scripts/analysis/analytics_evidence_class_census.py:49-69)
   49| def read_registry(path: Path = REGISTRY) -> list[RegistryRow]:
   50|     """Parse the fixed-width lineage table, rejecting malformed data rows."""
   51|     rows: list[RegistryRow] = []
   52|     for raw in path.read_text(encoding="utf-8").splitlines():
   53|         cells = [cell.strip() for cell in raw.strip().strip("|").split("|")]
   54|         if len(cells) < 11 or cells[3] not in ROW_CLASSIFICATIONS:
   55|             continue
   56|         rows.append(
   57|             RegistryRow(
   58|                 field_name=cells[0],
   59|                 owner=cells[1],
   60|                 family=cells[2],
   61|                 classification=cells[3],
   62|                 source_jsonl_field=cells[5],
   63|                 source_jsonl_family=cells[6],
   64|                 produced_by=cells[9],
   65|             )
   66|         )
   67|     if len(rows) != len({(row.family, row.field_name) for row in rows}):
   68|         raise ValueError("lineage registry has duplicate (family, field_name) keys")
   69|     return rows

### scripts.analysis.analytics_evidence_class_census:classify  (scripts/analysis/analytics_evidence_class_census.py:133-150)
  133| def classify(rows: Iterable[RegistryRow], root: Path = ROOT) -> list[dict[str, str | None]]:
  134|     rows = list(rows)
  135|     corpus = corpus_evidence(rows, root)
  136|     results: list[dict[str, str | None]] = []
  137|     for row in rows:
  138|         key = (row.family, row.source_jsonl_field)
  139|         if key in corpus:
  140|             status, evidence = "CORPUS_VERIFIED", corpus[key]
  141|         else:
  142|             evidence = code_evidence(row, root)
  143|             if evidence:
  144|                 status = "CODE_VERIFIED"
  145|             elif row.source_jsonl_field != "UNKNOWN":
  146|                 status, evidence = "DECLARED_ONLY", None
  147|             else:
  148|                 status, evidence = "UNKNOWN", None
  149|         results.append({**asdict(row), "evidence_class": status, "evidence": evidence})
  150|     return results

### scripts.analysis.analytics_evidence_class_census:corpus_evidence  (scripts/analysis/analytics_evidence_class_census.py:88-116)
   88| def corpus_evidence(rows: Iterable[RegistryRow], root: Path = ROOT) -> dict[tuple[str, str], str]:
   89|     """Return first observed JSONL location for every registry field found on disk."""
   90|     by_family: dict[str, list[RegistryRow]] = defaultdict(list)
   91|     for row in rows:
   92|         by_family[row.family].append(row)
   93| 
   94|     evidence: dict[tuple[str, str], str] = {}
   95|     for family, family_rows in by_family.items():
   96|         pattern = family_rows[0].source_jsonl_family
   97|         wanted = {row.source_jsonl_field for row in family_rows if row.source_jsonl_field != "UNKNOWN"}
   98|         for path in _candidate_files(root, pattern, family):
   99|             if wanted.issubset({field for (_, field) in evidence if _ == family}):
  100|                 break
  101|             try:
  102|                 with path.open(encoding="utf-8") as handle:
  103|                     for line_number, raw in enumerate(handle, start=1):
  104|                         try:
  105|                             record = json.loads(raw)
  106|                         except json.JSONDecodeError:
  107|                             continue
  108|                         if not isinstance(record, dict):
  109|                             continue
  110|                         for field in wanted.intersection(record):
  111|                             evidence.setdefault((family, field), f"{path.relative_to(root).as_posix()}:{line_number}")
  112|                         if wanted.issubset({field for (_, field) in evidence if _ == family}):
  113|                             break
  114|             except OSError:
  115|                 continue
  116|     return evidence

### scripts.analysis.analytics_evidence_class_census:_candidate_files  (scripts/analysis/analytics_evidence_class_census.py:72-85)
   72| def _candidate_files(root: Path, pattern: str, family: str) -> list[Path]:
   73|     if root.resolve() == ROOT.resolve():
   74|         configured = root / CORPUS_EVIDENCE_FILES[family]
   75|         return [configured] if configured.is_file() else []
   76| 
   77|     # Unit-test roots are intentionally tiny and use disposable fixtures rather than
   78|     # repository evidence paths.
   79|     candidates: list[Path] = []
   80|     for base in (root / "logs", root / "results"):
   81|         if base.exists():
   82|             candidates.extend(base.rglob(pattern))
   83|     if family == "events":
   84|         candidates = [path for path in candidates if path.name not in EVENTS_FAMILY_EXCLUDE]
   85|     return sorted({path.resolve() for path in candidates})

### scripts.analysis.analytics_evidence_class_census:code_evidence  (scripts/analysis/analytics_evidence_class_census.py:119-130)
  119| def code_evidence(row: RegistryRow, root: Path = ROOT) -> str | None:
  120|     """Conservative static fallback: direct field token in the declared producer file."""
  121|     if row.produced_by == "UNKNOWN" or not row.produced_by.startswith("src/"):
  122|         return None
  123|     producer = root / row.produced_by
  124|     if not producer.is_file() or row.source_jsonl_field == "UNKNOWN":
  125|         return None
  126|     token = row.source_jsonl_field
  127|     for line_number, line in enumerate(producer.read_text(encoding="utf-8").splitlines(), start=1):
  128|         if token in line:
  129|             return f"{row.produced_by}:{line_number}"
  130|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.analytics_evidence_class_census:write_payload  scripts/analysis/analytics_evidence_class_census.py:185  `def write_payload(payload: dict, output_dir: Path) -> tuple[Path, Path]:`
TRIVIAL (omitted, <= 4 lines): _git_sha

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


============================== PACKET D-0008 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0008 (tier D) - root scripts.analysis.b2a_feature_candidate_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cand_ms_scalar -> _agree [i] -> _finite_pair -> _max_resid -> scale_invariance [i] -> candidate_prefix_invariance [i] -> _rollup_feature [i] -> decide_verdict
- Called from: scripts.analysis.b2a_feature_candidate_certification:build_report, scripts.analysis.b2a_feature_candidate_certification:certify_arm
KNOWN (already recorded - do NOT re-report these):
- F-053: B2A — the FM-030/FM-031 candidate formulas (`ema_spread_atr`/`momentum_score_atr`) are CERTIFIED mathematically/temporally sound (PROMOTE = 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.b2a_feature_candidate_certification:scale_invariance  (scripts/analysis/b2a_feature_candidate_certification.py:305-319)
  305| def scale_invariance(base: pd.DataFrame) -> dict:
  306|     x1 = _independent_reconstruction(base)
  307|     scaled = base.copy()
  308|     for col in ("open", "high", "low", "close"):
  309|         scaled[col] = scaled[col] * 100.0
  310|     x100 = _independent_reconstruction(scaled)
  311|     shared = x1.index.intersection(x100.index)
  312|     out = {}
  313|     for feat in ("cand_es", "cand_ms"):
  314|         a = x1.loc[shared, feat].to_numpy(dtype="float64")
  315|         b = x100.loc[shared, feat].to_numpy(dtype="float64")
  316|         err = _max_resid(a, b)
  317|         out[feat] = {"scale_invariance_error": err,
  318|                      "scale_invariant": bool(np.isfinite(err) and err < SCALE_TOL)}
  319|     return out

### scripts.analysis.b2a_feature_candidate_certification:candidate_prefix_invariance  (scripts/analysis/b2a_feature_candidate_certification.py:389-409)
  389| def candidate_prefix_invariance(raw: pd.DataFrame, cuts: list[float], label: str) -> dict:
  390|     full = _independent_reconstruction(raw)
  391|     per = {f: {"verdict": "PREFIX_INVARIANT", "mismatch_bars": 0, "cuts_checked": 0}
  392|            for f in ("cand_es", "cand_ms")}
  393|     cut_rows = []
  394|     for frac in cuts:
  395|         n_cut = int(len(raw) * frac)
  396|         pref = _independent_reconstruction(raw.head(n_cut))
  397|         shared = pref.index.intersection(full.index)
  398|         cut_rows.append({"cut_fraction": frac, "cut_bars": n_cut, "shared_rows": len(shared)})
  399|         for f in ("cand_es", "cand_ms"):
  400|             a = pref.loc[shared, f].to_numpy()
  401|             b = full.loc[shared, f].to_numpy()
  402|             eq = (a == b) | (pd.isna(a) & pd.isna(b))
  403|             n_bad = int((~eq).sum())
  404|             per[f]["cuts_checked"] += 1
  405|             if n_bad:
  406|                 per[f]["verdict"] = "VARIANT"
  407|                 per[f]["mismatch_bars"] += n_bad
  408|     return {"corpus": label, "cuts": cut_rows, "per_feature": per,
  409|             "all_prefix_invariant": all(v["verdict"] == "PREFIX_INVARIANT" for v in per.values())}

### scripts.analysis.b2a_feature_candidate_certification:_rollup_feature  (scripts/analysis/b2a_feature_candidate_certification.py:461-481)
  461| def _rollup_feature(arms: list[dict], feat: str, scale: dict, pit_ok: bool) -> dict:
  462|     """Aggregate certification metrics for one feature across all corpus arms + scale + pit."""
  463|     evaluable = any(a["evaluable"] for a in arms)
  464|     ev_arms = [a for a in arms if a["evaluable"]]
  465|     three_path = all(a[feat]["three_path_agree"] for a in ev_arms) if ev_arms else False
  466|     parity = all(a[feat]["scalar_vector_parity"] for a in ev_arms) if ev_arms else False
  467|     nan_ok = all(a[feat]["nan_discipline_ok"] for a in ev_arms) if ev_arms else False
  468|     inf_n = sum(a[feat]["inf_count"] for a in ev_arms)
  469|     cert = {
  470|         "evaluable": evaluable,
  471|         "three_path_agree": three_path,
  472|         "scalar_vector_parity": parity,
  473|         "nan_discipline_ok": nan_ok,
  474|         "inf_count": inf_n,
  475|         "scale_invariant": scale["scale_invariant"],
  476|         "scale_invariance_error": scale["scale_invariance_error"],
  477|         "pit_invariant": pit_ok,
  478|         "per_arm": {a["corpus"]: a[feat] for a in arms},
  479|     }
  480|     cert["verdict"] = decide_verdict(cert)
  481|     return cert

### scripts.analysis.b2a_feature_candidate_certification:decide_verdict  (scripts/analysis/b2a_feature_candidate_certification.py:362-384)
  362| def decide_verdict(cert: dict) -> str:
  363|     """PROMOTE/REJECT/INCONCLUSIVE from certification metrics ALONE.
  364| 
  365|     `cert` MUST contain only certification fields (three_path_agree, scalar_vector_parity,
  366|     nan_discipline_ok, inf_count, scale_invariant, pit_invariant, evaluable). Downstream
  367|     diagnostics are structurally absent here and can never influence the outcome.
  368|     """
  369|     if not cert.get("evaluable", False):
  370|         return "INCONCLUSIVE"
  371|     required_true = [
  372|         cert.get("three_path_agree"),
  373|         cert.get("scalar_vector_parity"),
  374|         cert.get("nan_discipline_ok"),
  375|         cert.get("scale_invariant"),
  376|         cert.get("pit_invariant"),
  377|     ]
  378|     if cert.get("inf_count", 0) != 0:
  379|         return "REJECT"
  380|     if any(v is False for v in required_true):
  381|         return "REJECT"
  382|     if all(v is True for v in required_true):
  383|         return "PROMOTE"
  384|     return "INCONCLUSIVE"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.b2a_feature_candidate_certification:_independent_reconstruction  scripts/analysis/b2a_feature_candidate_certification.py:136  `def _independent_reconstruction(raw: pd.DataFrame) -> pd.DataFrame:`  - Path A: candidate reconstructed from OHLC ALONE, float64, causal/trailing only.
TRIVIAL (omitted, <= 4 lines): _cand_ms_scalar, _agree, _finite_pair, _max_resid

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


============================== PACKET D-0010 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0010 (tier D) - root scripts.analysis.b2a_feature_candidate_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _synthetic -> _load_corpus -> certify_arm -> _run_pipeline -> _independent_reconstruction -> _cand_es_scalar
- Called from: scripts.analysis.b2a_feature_candidate_certification:candidate_prefix_invariance, scripts.analysis.b2a_feature_candidate_certification:downstream_diagnostics, scripts.analysis.b2a_feature_candidate_certification:scale_invariance
KNOWN (already recorded - do NOT re-report these):
- F-053: B2A — the FM-030/FM-031 candidate formulas (`ema_spread_atr`/`momentum_score_atr`) are CERTIFIED mathematically/temporally sound (PROMOTE = 

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.b2a_feature_candidate_certification:main  (scripts/analysis/b2a_feature_candidate_certification.py:605-634)
  605| def main() -> int:
  606|     ap = argparse.ArgumentParser(description="B2A candidate-formula certification (read-only).")
  607|     ap.add_argument("--limit", type=int, default=30000)
  608|     args = ap.parse_args()
  609| 
  610|     rep = build_report(args.limit)
  611| 
  612|     # determinism: a second independent build must produce identical certification.
  613|     rep2 = build_report(args.limit)
  614|     det = (json.dumps(rep["certification"]["per_feature"], sort_keys=True, default=str)
  615|            == json.dumps(rep2["certification"]["per_feature"], sort_keys=True, default=str))
  616|     rep["certification"]["deterministic_recompute"] = det
  617|     if not det:  # a non-deterministic harness cannot certify anything
  618|         for f in rep["certification"]["per_feature"].values():
  619|             f["verdict"] = "INCONCLUSIVE"
  620|         if rep["certification"]["overall_verdict"] == "PROMOTE":
  621|             rep["certification"]["overall_verdict"] = "INCONCLUSIVE"
  622| 
  623|     out_json, sha = _write_artifact(rep)
  624| 
  625|     c = rep["certification"]
  626|     print(f"probe → {out_json.relative_to(_ROOT)}  (sha256 {sha[:12]}…)")
  627|     print(f"  overall verdict: {c['overall_verdict']}  deterministic={det}")
  628|     for name, f in c["per_feature"].items():
  629|         print(f"  {name}: {f['verdict']}  3-path={f['three_path_agree']} "
  630|               f"parity={f['scalar_vector_parity']} scale_inv={f['scale_invariant']} "
  631|               f"pit={f['pit_invariant']} inf={f['inf_count']}")
  632| 
  633|     harness_ok = all(f["evaluable"] for f in c["per_feature"].values()) and det
  634|     return 0 if harness_ok else 2

### scripts.analysis.b2a_feature_candidate_certification:build_report  (scripts/analysis/b2a_feature_candidate_certification.py:484-533)
  484| def build_report(limit: int, include_corpus: bool = True) -> dict:
  485|     synth = _synthetic()
  486|     arms_raw = [("synthetic_1200", synth)]
  487|     if include_corpus:
  488|         for sym in _MAJORS:
  489|             c = _load_corpus(sym, limit)
  490|             if c is not None:
  491|                 arms_raw.append((f"{sym}_M15", c))
  492| 
  493|     arms = [certify_arm(raw, label) for label, raw in arms_raw]
  494|     scale = scale_invariance(synth)
  495|     pit = candidate_prefix_invariance(synth, cuts=[0.5, 0.8], label="synthetic_1200")
  496| 
  497|     es = _rollup_feature(arms, "ema_spread",
  498|                          {"scale_invariant": scale["cand_es"]["scale_invariant"],
  499|                           "scale_invariance_error": scale["cand_es"]["scale_invariance_error"]},
  500|                          pit["per_feature"]["cand_es"]["verdict"] == "PREFIX_INVARIANT")
  501|     ms = _rollup_feature(arms, "momentum_score",
  502|                          {"scale_invariant": scale["cand_ms"]["scale_invariant"],
  503|                           "scale_invariance_error": scale["cand_ms"]["scale_invariance_error"]},
  504|                          pit["per_feature"]["cand_ms"]["verdict"] == "PREFIX_INVARIANT")
  505| 
  506|     feats = {"ema_spread_atr": es, "momentum_score_atr": ms}
  507|     verdicts = [es["verdict"], ms["verdict"]]
  508|     if "REJECT" in verdicts:
  509|         overall = "REJECT"
  510|     elif all(v == "PROMOTE" for v in verdicts):
  511|         overall = "PROMOTE"
  512|     else:
  513|         overall = "INCONCLUSIVE"
  514| 
  515|     return {
  516|         "probe": "b2a_feature_candidate_certification",
  517|         "phase": "B2A — candidate-formula certification only",
  518|         "generated_at": datetime.now(timezone.utc).isoformat(),
  519|         "b2a_cert_version": B2A_CERT_VERSION,
  520|         "recon_method_version": RECON_METHOD_VERSION,
  521|         "authority": ("research/governance only — PROMOTE = B2B-eligibility for candidate math "
  522|                       "ONLY; decision impact UNKNOWN; economic value UNKNOWN; activation authority "
  523|                       "NONE"),
  524|         "scope_boundary": ("observe-only; touches no registered impl, engine, config, or model; "
  525|                            "canonical vector stays 38-dim; PRODUCTION_BEHAVIOR_CHANGED = NO. "
  526|                            "After B2A, stop — B2B regenerates all downstream-impact evidence."),
  527|         "corpus_arms": [a["corpus"] for a in arms],
  528|         "provenance": _provenance(),
  529|         "certification": {"per_feature": feats, "overall_verdict": overall,
  530|                           "arms": arms, "scale_invariance": scale, "prefix_invariance": pit},
  531|         "NON_AUTHORITATIVE_DOWNSTREAM_DIAGNOSTICS": downstream_diagnostics(synth),
  532|         "permanent_floor": "tests/test_b2a_feature_candidate_certification.py",
  533|     }

### scripts.analysis.b2a_feature_candidate_certification:_synthetic  (scripts/analysis/b2a_feature_candidate_certification.py:112-123)
  112| def _synthetic(n: int = 1200, seed: int = 11) -> pd.DataFrame:
  113|     rng = np.random.default_rng(seed)
  114|     close = 100 + np.cumsum(rng.normal(0, 0.5, n))
  115|     open_ = close + rng.normal(0, 0.1, n)
  116|     body_top = np.maximum(open_, close)
  117|     body_bot = np.minimum(open_, close)
  118|     high = body_top + rng.uniform(0.05, 0.8, n)
  119|     low = body_bot - rng.uniform(0.05, 0.8, n)
  120|     volume = rng.uniform(100, 1000, n)
  121|     ts = pd.date_range("2024-01-01", periods=n, freq="15min")
  122|     return pd.DataFrame({"timestamp": ts, "open": open_, "high": high, "low": low,
  123|                          "close": close, "volume": volume})

### scripts.analysis.b2a_feature_candidate_certification:_load_corpus  (scripts/analysis/b2a_feature_candidate_certification.py:100-109)
  100| def _load_corpus(symbol: str, limit: int) -> pd.DataFrame | None:
  101|     csv = _ROOT / "data" / f"{symbol}_M15.csv"
  102|     if not csv.exists():
  103|         return None
  104|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  105|     df = _corpus_load(csv, sequence_check=False).frame()
  106|     df.columns = [c.strip().lower() for c in df.columns]
  107|     if limit:
  108|         df = df.head(limit).copy()
  109|     return df

### scripts.analysis.b2a_feature_candidate_certification:certify_arm  (scripts/analysis/b2a_feature_candidate_certification.py:219-300)
  219| def certify_arm(raw: pd.DataFrame, label: str) -> dict:
  220|     """Three-path agreement + NaN/Inf + scalar↔vector parity for one corpus arm."""
  221|     pipe = _run_pipeline(raw)
  222|     indep = _independent_reconstruction(raw)
  223|     shared = pipe.index.intersection(indep.index)
  224|     n_shared = len(shared)
  225| 
  226|     atr_rel = pipe.loc[shared, "atr"].to_numpy(dtype="float64")
  227|     close = pipe.loc[shared, "close"].to_numpy(dtype="float64")
  228|     ema_fast = pipe.loc[shared, "ema_fast"].to_numpy(dtype="float64")   # pipeline float32-stored
  229|     ema_slow = pipe.loc[shared, "ema_slow"].to_numpy(dtype="float64")
  230|     legacy_es = pipe.loc[shared, "ema_spread"].to_numpy(dtype="float64")
  231|     legacy_ms = pipe.loc[shared, "momentum_score"].to_numpy(dtype="float64")
  232|     atr_14_raw = pipe.loc[shared, "atr_14_raw"].to_numpy(dtype="float64")
  233|     ema9 = indep.loc[shared, "ema9"].to_numpy(dtype="float64")          # independent float64
  234|     ema21 = indep.loc[shared, "ema21"].to_numpy(dtype="float64")
  235|     close_delta = indep.loc[shared, "close_delta"].to_numpy(dtype="float64")
  236|     atr_abs_indep = indep.loc[shared, "atr_abs"].to_numpy(dtype="float64")
  237| 
  238|     atr_abs_linked = atr_rel * close  # linked ATR reconstruction (== atr_14_raw within float32)
  239| 
  240|     with np.errstate(divide="ignore", invalid="ignore"):
  241|         denomB = np.where(atr_abs_linked > 0, atr_abs_linked, np.nan)
  242|         # Path A: independent float64 (SMA14(TR) denom, float64 EMAs)
  243|         A_es = indep.loc[shared, "cand_es"].to_numpy(dtype="float64")
  244|         A_ms = indep.loc[shared, "cand_ms"].to_numpy(dtype="float64")
  245|         # Path B: linked reconstruction — float64 numerators / (atr_relative*close). Isolates
  246|         # the ATR source, so A≈B is TIGHT and certifies ATR reconstruction equivalence.
  247|         B_es = (ema9 - ema21) / denomB
  248|         B_ms = close_delta / denomB
  249|         # Path C: emitted legacy-column identity candidate == legacy/close. Inherits pipeline
  250|         # float32 storage (cancellation) → compared at float32 tolerance.
  251|         C_es = np.where(close > 0, legacy_es / close, np.nan)
  252|         C_ms = np.where(close > 0, legacy_ms / close, np.nan)
  253|         # float32-input vectorized form (for scalar↔vector parity against the runtime-style twin)
  254|         vec_es_f32 = (ema_fast - ema_slow) / denomB
  255|         vec_ms_f32 = close_delta / denomB
  256| 
  257|     # scalar ↔ vector parity: local float→float twin vs the identical-input vectorized form
  258|     cap = min(n_shared, 3000)
  259|     sc_es = np.array([_cand_es_scalar(ema_fast[i], ema_slow[i], atr_rel[i], close[i])
  260|                       for i in range(cap)])
  261|     sc_ms = np.array([_cand_ms_scalar(close_delta[i], atr_rel[i], close[i])
  262|                       for i in range(cap)])
  263|     parity_es = _agree(sc_es, vec_es_f32[:cap], RTOL_TIGHT, ATOL_TIGHT)
  264|     parity_ms = _agree(sc_ms[1:], vec_ms_f32[1:cap], RTOL_TIGHT, ATOL_TIGHT)  # row 0 close_delta NaN
  265| 
  266|     # NaN/Inf discipline on the independent candidate (finite ⇔ atr_abs>0 & close>0)
  267|     expect_finite = (atr_abs_indep > 0) & (close > 0)
  268|     inf_es = int(np.isinf(A_es).sum())
  269|     inf_ms = int(np.isinf(A_ms).sum())
  270|     nan_ok_es = bool(np.array_equal(np.isfinite(A_es), expect_finite))
  271|     # momentum row 0 is NaN via close_delta regardless of guard → exclude it
  272|     nan_ok_ms = bool(np.array_equal(np.isfinite(A_ms)[1:], expect_finite[1:]))
  273| 
  274|     def _feat(paths_a, paths_b, paths_c, parity, inf_n, nan_ok, extra):
  275|         agree_ab = _agree(paths_a, paths_b, RTOL_TIGHT, ATOL_TIGHT)       # tight (independent)
  276|         agree_ac = _agree(paths_a, paths_c, RTOL_F32, ATOL_F32)           # float32 (emitted legacy)
  277|         return {
  278|             "n_shared_rows": n_shared,
  279|             "three_path_agree": bool(agree_ab and agree_ac),
  280|             "agree_A_vs_B_linked_tight": agree_ab,
  281|             "agree_A_vs_C_legacy_identity_f32": agree_ac,
  282|             "max_resid_A_vs_B": _max_resid(paths_a, paths_b),
  283|             "max_resid_A_vs_C": _max_resid(paths_a, paths_c),
  284|             "scalar_vector_parity": bool(parity),
  285|             "inf_count": inf_n,
  286|             "nan_discipline_ok": bool(nan_ok),
  287|             **extra,
  288|         }
  289| 
  290|     atr_abs_agree = _agree(atr_abs_indep, atr_14_raw, RTOL_TIGHT, ATOL_TIGHT)
  291|     return {
  292|         "corpus": label,
  293|         "n_shared_rows": n_shared,
  294|         "evaluable": n_shared >= MIN_VALID_ROWS,
  295|         "atr_abs_independent_matches_pipeline_atr_14_raw": bool(atr_abs_agree),
  296|         "ema_spread": _feat(A_es, B_es, C_es, parity_es, inf_es, nan_ok_es,
  297|                             {"scalar_parity_rows": cap}),
  298|         "momentum_score": _feat(A_ms, B_ms, C_ms, parity_ms, inf_ms, nan_ok_ms,
  299|                                 {"scalar_parity_rows": cap}),
  300|     }

### scripts.analysis.b2a_feature_candidate_certification:_run_pipeline  (scripts/analysis/b2a_feature_candidate_certification.py:126-131)
  126| def _run_pipeline(raw: pd.DataFrame) -> pd.DataFrame:
  127|     """Finalized frame (all columns retained) indexed by timestamp."""
  128|     feat_df, _vectors = FeaturePipeline(raw.copy()).run()
  129|     if "timestamp" not in feat_df.columns:
  130|         raise RuntimeError("finalized frame lacks timestamp column")
  131|     return feat_df.set_index("timestamp")

### scripts.analysis.b2a_feature_candidate_certification:_independent_reconstruction  (scripts/analysis/b2a_feature_candidate_certification.py:136-165)
  136| def _independent_reconstruction(raw: pd.DataFrame) -> pd.DataFrame:
  137|     """Path A: candidate reconstructed from OHLC ALONE, float64, causal/trailing only.
  138| 
  139|     TR_abs = max(high-low, |high-prev_close|, |low-prev_close|)
  140|     ATR_abs = SMA14(TR_abs)                      (== pipeline atr_14_raw)
  141|     EMA9, EMA21 = ewm(span, adjust=False)
  142|     cand_es = (EMA9-EMA21)/ATR_abs , cand_ms = close.diff()/ATR_abs   (atr_abs>0 & close>0 else nan)
  143|     """
  144|     df = raw.copy()
  145|     df.columns = [c.strip().lower() for c in df.columns]
  146|     close = df["close"].astype("float64")
  147|     high = df["high"].astype("float64")
  148|     low = df["low"].astype("float64")
  149|     prev_close = close.shift(1)
  150|     tr_abs = np.maximum(high - low,
  151|                         np.maximum((high - prev_close).abs(), (low - prev_close).abs()))
  152|     atr_abs = tr_abs.rolling(ATR_LOOKBACK).mean()
  153|     ema9 = close.ewm(span=EMA_FAST_SPAN, adjust=False).mean()
  154|     ema21 = close.ewm(span=EMA_SLOW_SPAN, adjust=False).mean()
  155|     close_delta = close.diff()
  156|     denom = atr_abs.where((atr_abs > 0) & (close > 0))   # NaN elsewhere (guard)
  157|     out = pd.DataFrame({
  158|         "atr_abs": atr_abs, "ema9": ema9, "ema21": ema21, "close": close,
  159|         "close_delta": close_delta,
  160|         "cand_es": (ema9 - ema21) / denom,
  161|         "cand_ms": close_delta / denom,
  162|     })
  163|     if "timestamp" in df.columns:
  164|         out.index = pd.Index(pd.to_datetime(df["timestamp"]), name="timestamp")
  165|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.b2a_feature_candidate_certification:_write_artifact  scripts/analysis/b2a_feature_candidate_certification.py:582  `def _write_artifact(rep: dict) -> tuple[Path, str]:`
- scripts.analysis.b2a_feature_candidate_certification:scale_invariance  scripts/analysis/b2a_feature_candidate_certification.py:305  `def scale_invariance(base: pd.DataFrame) -> dict:`
- scripts.analysis.b2a_feature_candidate_certification:candidate_prefix_invariance  scripts/analysis/b2a_feature_candidate_certification.py:389  `def candidate_prefix_invariance(raw: pd.DataFrame, cuts: list[float], label: str) -> dict:`
- scripts.analysis.b2a_feature_candidate_certification:_rollup_feature  scripts/analysis/b2a_feature_candidate_certification.py:461  `def _rollup_feature(arms: list[dict], feat: str, scale: dict, pit_ok: bool) -> dict:`  - Aggregate certification metrics for one feature across all corpus arms + scale + pit.
- scripts.analysis.b2a_feature_candidate_certification:_provenance  scripts/analysis/b2a_feature_candidate_certification.py:414  `def _provenance() -> dict:`
- scripts.analysis.b2a_feature_candidate_certification:downstream_diagnostics  scripts/analysis/b2a_feature_candidate_certification.py:324  `def downstream_diagnostics(base: pd.DataFrame) -> dict:`  - authority: none. Legacy-vs-candidate behavior, incl. the legacy scale defect.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- scripts.analysis.b2a_feature_candidate_certification:_cand_ms_scalar  scripts/analysis/b2a_feature_candidate_certification.py:175  `def _cand_ms_scalar(close_delta: float, atr_rel: float, close: float) -> float:`  - FM-031 scalar twin: close_delta/(atr_rel*close); nan when atr_rel<=0 or close<=0.
- scripts.analysis.b2a_feature_candidate_certification:_agree  scripts/analysis/b2a_feature_candidate_certification.py:212  `def _agree(x: np.ndarray, y: np.ndarray, rtol: float, atol: float) -> bool:`
- scripts.analysis.b2a_feature_candidate_certification:_max_resid  scripts/analysis/b2a_feature_candidate_certification.py:205  `def _max_resid(x: np.ndarray, y: np.ndarray) -> float:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _cand_es_scalar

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


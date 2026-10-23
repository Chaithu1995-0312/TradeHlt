EPIC-86 TIER D batch 04 (wave D1): 6 flows, ~884 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0290 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0290 (tier D) - root scripts.governance.enrich_workbooks_with_semantic_identity:enrich_src_workbook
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): enrich_src_workbook -> _enrich_identity_sheet -> _src_join_key -> enrich_tests_workbook [i] -> _enrich_tests_sheet -> covers_from_referred -> main [i] -> load_identity_by_path
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.enrich_workbooks_with_semantic_identity:enrich_src_workbook  (scripts/governance/enrich_workbooks_with_semantic_identity.py:278-294)
  278| def enrich_src_workbook(path: Path, identity_by_path: dict[str, dict]) -> dict:
  279|     wb = openpyxl.load_workbook(path)
  280|     per_sheet = {
  281|         name: _enrich_identity_sheet(wb[name], identity_by_path)
  282|         for name in _SRC_WORKBOOK_SHEETS
  283|         if name in wb.sheetnames
  284|     }
  285|     wb.save(path)
  286| 
  287|     total = sum(v["total"] for v in per_sheet.values())
  288|     joined = sum(v["joined"] for v in per_sheet.values())
  289|     return {
  290|         "total": total,
  291|         "joined": joined,
  292|         "join_rate": (joined / total) if total else 0.0,
  293|         "sheets": per_sheet,
  294|     }

### scripts.governance.enrich_workbooks_with_semantic_identity:_enrich_identity_sheet  (scripts/governance/enrich_workbooks_with_semantic_identity.py:246-275)
  246| def _enrich_identity_sheet(ws, identity_by_path: dict[str, dict]) -> dict:
  247|     """Append the five identity columns to one path-keyed sheet. Idempotent."""
  248|     cols = _ensure_columns(ws, _IDENTITY_HEADERS)
  249| 
  250|     joined = 0
  251|     total = 0
  252|     for r in range(2, ws.max_row + 1):
  253|         raw = ws.cell(r, 1).value
  254|         if raw is None or str(raw).strip() == "":
  255|             continue
  256|         total += 1
  257|         key = _src_join_key(str(raw))
  258|         record = identity_by_path.get(key)
  259|         if record:
  260|             joined += 1
  261|         _write_row_style(ws, r, cols["Semantic ID"], record["id"] if record else None)
  262|         _write_row_style(ws, r, cols["Semantic Name"], record["semantic_name"] if record else None)
  263|         _write_row_style(ws, r, cols["Filename Semantic Status"], record["filename_semantic_status"] if record else None)
  264|         _write_row_style(ws, r, cols["Identity Tier"], record["tier"] if record else None)
  265|         _write_row_style(ws, r, cols["Identity Provenance"], record["provenance"] if record else None)
  266| 
  267|     _set_widths(ws, {
  268|         get_column_letter(cols["Semantic ID"]): 34,
  269|         get_column_letter(cols["Semantic Name"]): 34,
  270|         get_column_letter(cols["Filename Semantic Status"]): 24,
  271|         get_column_letter(cols["Identity Tier"]): 12,
  272|         get_column_letter(cols["Identity Provenance"]): 16,
  273|     })
  274|     _refresh_autofilter(ws)
  275|     return {"total": total, "joined": joined, "join_rate": (joined / total) if total else 0.0}

### scripts.governance.enrich_workbooks_with_semantic_identity:enrich_tests_workbook  (scripts/governance/enrich_workbooks_with_semantic_identity.py:330-350)
  330| def enrich_tests_workbook(path: Path, identity_by_path: dict[str, dict]) -> dict:
  331|     wb = openpyxl.load_workbook(path)
  332|     result = {}
  333|     for sheet_name in ("Test Functionality", "By File"):
  334|         ws = wb[sheet_name]
  335|         headers = _header_columns(ws)
  336|         assert "Semantic ID" not in headers, (
  337|             f"{sheet_name}: test files must never get their own Semantic ID column (decision 3) "
  338|             "— only a Covers Semantic ID pointer."
  339|         )
  340|         referred_col = headers["Referred files"]
  341|         result[sheet_name] = _enrich_tests_sheet(ws, referred_col, identity_by_path)
  342| 
  343|     ws3 = wb["README"]
  344|     existing = {ws3.cell(r, 1).value for r in range(1, ws3.max_row + 1)}
  345|     for line in _TESTS_README_LINES:
  346|         if line not in existing:
  347|             ws3.append([line])
  348| 
  349|     wb.save(path)
  350|     return result

### scripts.governance.enrich_workbooks_with_semantic_identity:_enrich_tests_sheet  (scripts/governance/enrich_workbooks_with_semantic_identity.py:303-327)
  303| def _enrich_tests_sheet(ws, referred_col: int, identity_by_path: dict[str, dict]) -> dict:
  304|     cols = _ensure_columns(ws, _COVERS_HEADERS)
  305|     rows_with_coverage = 0
  306|     total = 0
  307|     for r in range(2, ws.max_row + 1):
  308|         raw = ws.cell(r, referred_col).value
  309|         if ws.cell(r, 1).value is None:
  310|             continue
  311|         total += 1
  312|         matches, method = covers_from_referred(raw, identity_by_path)
  313|         if matches:
  314|             rows_with_coverage += 1
  315|         _write_row_style(ws, r, cols["Covers Semantic ID"], "; ".join(m["id"] for m in matches) or None)
  316|         _write_row_style(ws, r, cols["Covers Semantic Name"], "; ".join(m["semantic_name"] for m in matches) or None)
  317|         _write_row_style(ws, r, cols["Covers Filename Status"], "; ".join(m["filename_semantic_status"] for m in matches) or None)
  318|         _write_row_style(ws, r, cols["Coverage Join Method"], method)
  319| 
  320|     _set_widths(ws, {
  321|         get_column_letter(cols["Covers Semantic ID"]): 55,
  322|         get_column_letter(cols["Covers Semantic Name"]): 55,
  323|         get_column_letter(cols["Covers Filename Status"]): 30,
  324|         get_column_letter(cols["Coverage Join Method"]): 22,
  325|     })
  326|     _refresh_autofilter(ws)
  327|     return {"total": total, "rows_with_coverage": rows_with_coverage}

### scripts.governance.enrich_workbooks_with_semantic_identity:covers_from_referred  (scripts/governance/enrich_workbooks_with_semantic_identity.py:110-137)
  110| def covers_from_referred(referred: Optional[str], identity_by_path: dict[str, dict]) -> tuple[list[dict], str]:
  111|     """Derive (matched identity records, join-method label) from a 'Referred files' cell.
  112| 
  113|     A raw import token is NOT proof a file exists — test_functionality_excel.py emits a
  114|     best-effort path even for imports that resolve to nothing on disk (see its
  115|     ``_resolve_module_to_file`` docstring). Collapsing a miss into a blank cell would silently
  116|     overstate coverage, so misses are counted and surfaced in the method label, never hidden.
  117|     """
  118|     text = (referred or "").strip()
  119|     if text in _REFERRED_EMPTY_SENTINELS:
  120|         return [], "NONE"
  121|     tokens = [t.strip().replace("\\", "/") for t in text.split(";")]
  122|     candidates = [t for t in tokens if t.endswith(".py") and not t.startswith("tests/")]
  123|     if not candidates:
  124|         return [], "NONE"
  125|     hits: dict[str, dict] = {}
  126|     misses = 0
  127|     for token in candidates:
  128|         record = identity_by_path.get(token)
  129|         if record:
  130|             hits[record["id"]] = record
  131|         else:
  132|             misses += 1
  133|     if not hits:
  134|         return [], f"UNRESOLVED:{misses}"
  135|     ordered = sorted(hits.values(), key=lambda r: r["id"])
  136|     method = "IMPORT_PATH_EXACT" if misses == 0 else f"IMPORT_PATH_PARTIAL:{misses}"
  137|     return ordered, method

### scripts.governance.enrich_workbooks_with_semantic_identity:main  (scripts/governance/enrich_workbooks_with_semantic_identity.py:362-409)
  362| def main(argv: list[str] | None = None) -> int:
  363|     parser = argparse.ArgumentParser(description=__doc__)
  364|     parser.add_argument("--workbook", default="all", choices=("scripts", "src", "tests", "all"))
  365|     parser.add_argument("--projection", default=str(_PROJECTION_DEFAULT))
  366|     parser.add_argument("--check", action="store_true", help="dry run: report join rates, write nothing")
  367|     parser.add_argument("--min-join-rate", type=float, default=0.98)
  368|     parser.add_argument("--json", action="store_true", help="machine-readable summary to stdout")
  369|     args = parser.parse_args(argv)
  370| 
  371|     identity_by_path = load_identity_by_path(Path(args.projection))
  372| 
  373|     targets = list(_WORKBOOKS.items()) if args.workbook == "all" else [(args.workbook, _WORKBOOKS[args.workbook])]
  374| 
  375|     summary: dict[str, Any] = {}
  376|     floor_breached = False
  377|     for name, (path, fn) in targets:
  378|         if not path.is_file():
  379|             summary[name] = {"skipped": "workbook not found (untracked/disposable artifact)"}
  380|             continue
  381|         if args.check:
  382|             # --check must not mutate the real workbook: operate on an in-memory copy by loading
  383|             # normally (openpyxl load is read-into-memory) and simply never calling wb.save.
  384|             wb = openpyxl.load_workbook(path)
  385|             wb.close()
  386|             # Re-run the real enrich function against a throwaway temp copy so --check exercises
  387|             # the identical join logic without touching the tracked file.
  388|             import shutil
  389|             import tempfile
  390|             with tempfile.TemporaryDirectory() as tmp:
  391|                 tmp_path = Path(tmp) / path.name
  392|                 shutil.copy(path, tmp_path)
  393|                 result = fn(tmp_path, identity_by_path)
  394|         else:
  395|             result = fn(path, identity_by_path)
  396|         summary[name] = result
  397|         rate = result.get("join_rate")
  398|         if rate is not None and rate < args.min_join_rate:
  399|             floor_breached = True
  400| 
  401|     if args.json:
  402|         print(json.dumps(summary, indent=2, sort_keys=True))
  403|     else:
  404|         mode = "CHECK (no files written)" if args.check else "ENRICHED"
  405|         print(f"SEMANTIC IDENTITY WORKBOOK ENRICHMENT: {mode}")
  406|         for name, result in summary.items():
  407|             print(f"  {name}: {result}")
  408| 
  409|     return 1 if floor_breached else 0

### scripts.governance.enrich_workbooks_with_semantic_identity:load_identity_by_path  (scripts/governance/enrich_workbooks_with_semantic_identity.py:70-88)
   70| def load_identity_by_path(projection_dir: Path) -> dict[str, dict]:
   71|     """``physical_path -> canonical file_identity record``, read from the GENERATED projection."""
   72|     path = projection_dir / "file_identities.jsonl"
   73|     if not path.is_file():
   74|         raise SystemExit(
   75|             f"ERROR: {path.relative_to(_ROOT).as_posix()} not found. Run "
   76|             "`python scripts/governance/seed_semantic_os.py` first — this script never degrades "
   77|             "to an empty join (a blank Semantic ID column would misread as zero coverage rather "
   78|             "than 'not measured')."
   79|         )
   80|     out: dict[str, dict] = {}
   81|     for line in path.read_text(encoding="utf-8").splitlines():
   82|         line = line.strip()
   83|         if not line:
   84|             continue
   85|         record = json.loads(line)
   86|         if record.get("canonical") is True and record.get("physical_path"):
   87|             out[record["physical_path"]] = record
   88|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.enrich_workbooks_with_semantic_identity:_ensure_columns  scripts/governance/enrich_workbooks_with_semantic_identity.py:146  `def _ensure_columns(ws, headers: tuple[str, ...]) -> dict[str, int]:`  - Return {header: column_index}, reusing an existing column by name or appending one.
- scripts.governance.enrich_workbooks_with_semantic_identity:_write_row_style  scripts/governance/enrich_workbooks_with_semantic_identity.py:175  `def _write_row_style(ws, row_idx: int, col: int, value: Any) -> None:`
- scripts.governance.enrich_workbooks_with_semantic_identity:_set_widths  scripts/governance/enrich_workbooks_with_semantic_identity.py:166  `def _set_widths(ws, widths: dict[str, int]) -> None:`
- scripts.governance.enrich_workbooks_with_semantic_identity:_refresh_autofilter  scripts/governance/enrich_workbooks_with_semantic_identity.py:171  `def _refresh_autofilter(ws) -> None:`
- scripts.governance.enrich_workbooks_with_semantic_identity:_header_columns  scripts/governance/enrich_workbooks_with_semantic_identity.py:142  `def _header_columns(ws) -> dict[str, int]:`
TRIVIAL (omitted, <= 4 lines): _src_join_key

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


============================== PACKET D-0291 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0291 (tier D) - root scripts.governance.export_findings:main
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

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.export_findings:main  (scripts/governance/export_findings.py:23-35)
   23| def main() -> int:
   24|     parser = argparse.ArgumentParser(description=__doc__)
   25|     parser.add_argument("--doc", default=str(_ROOT / "docs" / "current-findings.md"))
   26|     parser.add_argument("--out", default=str(_ROOT / DEFAULT_OUT))
   27|     parser.add_argument("--check", action="store_true", help="print the export; write nothing")
   28|     args = parser.parse_args()
   29| 
   30|     if args.check:
   31|         sys.stdout.write(render(parse_findings(Path(args.doc))))
   32|         return 0
   33|     n = export(Path(args.doc), Path(args.out))
   34|     print(f"wrote {n} findings -> {args.out}")
   35|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- governance.findings_export:render  src/governance/findings_export.py:116  `def render(records: list[dict]) -> str:`  - Meta line + one line per finding. Deterministic (no timestamps, sorted keys).
- governance.findings_export:parse_findings  src/governance/findings_export.py:99  `def parse_findings(doc: Path = _FINDINGS_DOC) -> list[dict]:`  - All finding records in doc order: '## Findings' section, then '## Terminal'.
- governance.findings_export:export  src/governance/findings_export.py:123  `def export(doc: Path = _FINDINGS_DOC, out: Path = DEFAULT_OUT) -> int:`  - Parse + write the derived view. Returns the finding count.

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


============================== PACKET D-0293 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0293 (tier D) - root scripts.governance.feature_certification_state:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_dag -> _intended_quantities -> seed_events -> resolve_state -> _resolve_certification_provenance -> _event_identity_hash -> _evidence_hash_match
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-062: [FIX SHIPPED 2026-07-31] The feature-DAG spine was stale against schema v4.0, so `feature_surface_query --summary` reported `surface_status:
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_certification_state:main  (scripts/governance/feature_certification_state.py:415-433)
  415| def main() -> int:
  416|     ap = argparse.ArgumentParser(description="Feature certification ledger — seed + resolver.")
  417|     ap.add_argument("command", choices=["seed", "status", "reseed"])
  418|     args = ap.parse_args()
  419|     dag = _load_dag()
  420| 
  421|     if args.command in ("seed", "reseed"):
  422|         if LEDGER.exists() and args.command == "seed":
  423|             print(f"ledger already exists ({LEDGER.relative_to(_ROOT)}); use 'reseed' to overwrite")
  424|             return 1
  425|         intended = _intended_quantities(dag)
  426|         events = seed_events(dag, intended)
  427|         LEDGER.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
  428|         print(f"seeded {len(events)} features → {LEDGER.relative_to(_ROOT)}")
  429|         return 0
  430| 
  431|     state = resolve_state(load_events(), dag)
  432|     _print_status(state, dag)
  433|     return 0

### scripts.governance.feature_certification_state:_intended_quantities  (scripts/governance/feature_certification_state.py:63-195)
   63| def _intended_quantities(dag: dict) -> dict[str, str]:
   64|     """The intended MARKET quantity per feature, from authoritative sources (ontology formula
   65|     strings + IND identities + B0/B1). 'UNADJUDICATED' where not yet established (blocks a fix)."""
   66|     from features.formula_registry import load_ontology
   67|     ont = load_ontology()
   68|     formulas: dict[str, str] = {}
   69|     for section in ("primitives", "feature_compositions", "derived_metrics"):
   70|         for name, spec in (ont.get(section) or {}).items():
   71|             formulas[name] = spec.get("formula", "")
   72|     # curated intended quantities for the rolling indicators + structural nodes (ontology treats
   73|     # rolling indicators as descriptive IND-* / leaves; B0/B1 adjudicated ATR/RSI).
   74|     curated = {
   75|         "true_range": "max(high-low, |high-prev_close|, |low-prev_close|) — absolute-price true range",
   76|         "atr": "SMA(14) of true_range, close-relative (atr_14_raw/close) — NOT Wilder, NOT absolute (IND-001, B0/B1 F3)",
   77|         "rsi_14": "SMA(14) gain/loss, Wilder ratio form, clipped [0,100] (IND-002, B0/B1 F4)",
   78|         "ema_fast": "EWM(span=9, adjust=False) of close",
   79|         "ema_slow": "EWM(span=21, adjust=False) of close",
   80|         "macd_line": "EWM(12) - EWM(26) of close", "macd_signal": "EWM(9) of macd_line",
   81|         # v4.0 MACD split (feature_schema.py:82-84, Semantic Layer Certification Audit Tier 1
   82|         # item 1/2): the single v3.0 `macd_hist` node is now two first-class registered slots.
   83|         "macd_hist_raw": "macd_line - macd_signal (FM-049) -- the DECLARED formula; index 18",
   84|         "macd_hist_z": (
   85|             "rolling(50) z-score of macd_hist_raw (FM-053) -- what v3.0's single `macd_hist` "
   86|             "column actually EMITTED (compute_normalization overwrote it in place); index 19"
   87|         ),
   88|         "swing_high": "causal delayed swing-high publication (FC1-A, centered math published with delay)",
   89|         "swing_low": "causal delayed swing-low publication (FC1-A)",
   90|         "volume_ratio": "volume / rolling(20) mean volume", "volume_spike": "1 if volume_ratio above threshold",
   91|         "trend_bias": "sign(ema_fast - ema_slow) ∈ {-1,0,1}",
   92|         # `candle_range` (FM-002, "high - low") resolves automatically via the ontology
   93|         # `primitives` loop above -- no curated entry needed. The v3.0 DAG node name `wick_size`
   94|         # (misnomer; the quantity was always the FULL RANGE, not a wick magnitude -- see F-046 /
   95|         # candle_math.py) is retained only as a historical SUPERSEDED ledger entry, not a live node.
   96|         "ema_spread_atr": "(ema_fast-ema_slow)/(atr*close) — scale-invariant dimensionless (FM-030, INTENDED correction of FM-022)",
   97|         "momentum_score_atr": "close_delta/(atr*close) — scale-invariant dimensionless (FM-031, INTENDED correction of FM-023)",
   98|         # L3 swing-structural detection family (ledger-only; refs are CAUSAL FC1-A
   99|         # ref_high=last_swing_high_price.shift(1), ref_low=last_swing_low_price.shift(1);
  100|         # boundaries pinned from feature_pipeline.py:462-484):
  101|         "higher_high": "int8 {0,1}: high > prior causal swing-high ref (strict >) — bullish structure break-up",
  102|         "lower_low": "int8 {0,1}: low < prior causal swing-low ref (strict <) — bearish structure break-down",
  103|         "break_of_structure": "int8 {-1,0,1}: +1 close>ref_high, -1 close<ref_low, else 0 (strict >/<) — directional structural break",
  104|         "liquidity_sweep": "int8 {-1,0,1}: +1 (high>ref_high AND close<=ref_high) sweep_high, -1 (low<ref_low AND close>=ref_low) sweep_low, else 0 — close-return INCLUSIVE <=/>=",
  105|         "sweep_detected": "int8 {0,1}: 1 iff a liquidity sweep occurred this bar (liquidity_sweep != 0), else 0 — direction-agnostic sweep-presence flag over the directional liquidity_sweep; same-bar (feature_pipeline.py:590)",
  106|         "double_sweep": "int8 {0,1}: 1 iff BOTH a bullish-side sweep (liquidity_sweep>0) AND a bearish-side sweep (liquidity_sweep<0) occurred within the trailing 5-bar window (rolling(5,min_periods=1).max) — a DIRECTIONAL CONJUNCTION, NOT a count threshold (two same-direction sweeps => 0); causal trailing window (feature_pipeline.py:612-626)",
  107|         "candles_since_sweep": "int16 >=0: bars since the last liquidity_sweep!=0 event (grouped cumcount) — SWEEP bar publishes 0, each non-sweep bar +1, 0 before the first sweep. NAME MISNOMER: resets on the SWEEP, NOT on retest_flag (feature_pipeline.py:655-672). Certified contract = PRODUCTION liquidity_sweep branch ONLY; the retest_flag fallback (col-absent) is NON-AUTHORITATIVE / unreachable in production (class B). No cap; causal; int16",
  108|         "liquidity_distance": "FM-025 float32 >=0: ATR-normalized distance from close to the NEAREST of {prior swing-high ref, prior swing-low ref, last BOS level} = min_k |close-level_k|/(atr*close), clipped >=0; NaN when atr*close<=0 or no finite level. Dimensionless / scale-invariant; causal. Authoritative impl = derived_math.liquidity_distance (registry); level resolution pipeline-owned (feature_pipeline.py:692-718)",
  109|         # M10 / F-054-RD IDENTITY_SPLIT: canonical retest_depth is GATED production composition;
  110|         # FM-021 is the on-gate mathematical KERNEL only (derived_math.retest_depth), NOT the series.
  111|         "retest_depth": (
  112|             "GATED_PRODUCTION_COMPOSITION float32 [0,1] at canonical idx 33: "
  113|             "recent_sweep = (liquidity_sweep!=0).rolling(10,min_periods=1).max (trailing causal, "
  114|             "current bar included); near_fast_ema = |close-ema_fast| <= 1.0*atr*close (INCLUSIVE); "
  115|             "retest_flag = recent_sweep AND near_fast_ema (intermediate, not a DAG node); "
  116|             "kernel = FM-021 = clip-ready |close-ema_fast|/(atr*close) when atr>0 and close>0 else 0; "
  117|             "emit = where(retest_flag==1 AND atr>0 AND close>0, kernel, 0.0).astype(float32) "
  118|             "THEN clip[0,1].astype(float32) — OFF_GATE=0.0 constitutive (finalize survivorship). "
  119|             "COMPONENT FM-021 ≠ full series. Deps: atr, close, ema_fast, liquidity_sweep. "
  120|             "feature_pipeline.py:599-610,648-653"
  121|         ),
  122|         # M11: pure timestamp wall-clock hour (no TZ conversion; not session)
  123|         "hour_of_day": (
  124|             "int8 ∈ {0..23} at canonical idx 31: wall-clock hour component of timestamp after "
  125|             "pd.to_datetime(timestamp) with NO utc/tz conversion — uses the hour field of the "
  126|             "stored datetime as-is (naive local wall time if naive; .dt.hour of the object if "
  127|             "tz-aware single-tz). Emission: timestamp.dt.hour.astype(np.int8). "
  128|             "NaT/invalid: .dt.hour → NaN and astype(int8) FAILS (no silent sentinel; production "
  129|             "assumes valid timestamps; finalize dropna is not a soft NaT path for this cast). "
  130|             "Deps: [timestamp] only. Same-bar pure transform. feature_pipeline.py:378-379. "
  131|             "NOTE: session is computed in the same function FROM hour_of_day intermediate but "
  132|             "DAG session deps=[timestamp] only — do not auto-couple cert sessions."
  133|         ),
  134|         # M12B: canonical FeaturePipeline session ONLY (not SESSION_MAP / dashboard / CRT strings)
  135|         # CORRECTED 2026-07-31: the witness below described the v3.0 3-value hour PARTITION
  136|         # (0/1/2 for hours 00-07/08-15/16-23), which FM-052 replaced on 2026-07-22 with a
  137|         # config-driven 5-value WINDOW model (session_windows_utc; ASIA/LONDON/NEWYORK/OVERLAP/
  138|         # CLOSED). The 2026-07-14 CERTIFIED/PROMOTED ledger events for `session` carry a
  139|         # formula_hash computed against the OLD (now-corrected) witness text below and therefore
  140|         # no longer reflect the actually-running FM-052 v4.0 encoding -- see
  141|         # feature_dag_certify_recertify_session-2026-07-31.json for the STALE + re-CERTIFY +
  142|         # re-PROMOTE ledger events that close this gap.
  143|         "session": (
  144|             "int8 canonical session code at idx 31 (schema v4.0; was idx 30 under v3.0 before "
  145|             "the MACD histogram split shifted the tail). FM-052 v4.0 (2026-07-22): a window "
  146|             "model over configurable UTC hour ranges (feature_pipeline.session_windows_utc, "
  147|             "half-open [start, end) per window, matching the `hour < end` convention), NOT the "
  148|             "v3.0 3-value hour partition. Domain widened from {0,1,2} to {ASIA=0, LONDON=1, "
  149|             "NEWYORK=2, OVERLAP=3, CLOSED=4}; OVERLAP (=LONDON n NEWYORK) and CLOSED (=no "
  150|             "window) are DERIVED, not independently configurable. Owner: "
  151|             "features/session_classifier.py (classify_session_feature_series), which is also "
  152|             "the single source for the FILTER vocabulary (a distinct concept from this FEATURE). "
  153|             "Emitted from hour_of_day (int8, derived same-bar from timestamp.dt.hour); invalid/"
  154|             "NaT timestamps fail upstream during hour_of_day's int8 cast, no session-specific "
  155|             "fallback. Executable reuses hour_of_day column (IMPLEMENTATION_REUSE) but governed "
  156|             "root = timestamp (EXECUTABLE_REUSE_BUT_TIMESTAMP_IDENTITY; DAG deps=[timestamp]). "
  157|             "NOT SESSION_MAP / dashboard 1-based / CRT string encodings. "
  158|             "feature_pipeline.py:615-631 (compute_context) + features/session_classifier.py"
  159|         ),
  160|         # M13B: nested rolling of close — SMA10(diff(SMA20(close)))
  161|         "trend_strength_z": (
  162|             "signed float64 nested trailing rolling metric over close at canonical idx 11: "
  163|             "SMA20(close) window=20/min_periods=20, then one-bar first difference of that SMA, "
  164|             "then SMA10 of the slope window=10/min_periods=10; no normalization, clipping, fill, "
  165|             "or sentinel; leading warmup NaN with first finite value at zero-based index 29 for a "
  166|             "fully finite close series; intermediates ma_20/ma_slope_20 unpublished as DAG nodes; "
  167|             "canonical feature vector publishes float32 cast of the column. "
  168|             "Deps=[close] only. NOT ema_spread / trend_bias / dual_engine detect_regime. "
  169|             "feature_pipeline.py:249,307-308"
  170|         ),
  171|         # M14B: rolling-causal tercile of absolute ATR14 (NOT relative atr)
  172|         "volatility_regime": (
  173|             "int8 categorical regime at canonical idx 29 from absolute-price ATR14 only: "
  174|             "TR[t]=max(H-L,|H-C_prev|,|L-C_prev|) with TR[0]=NaN (np.maximum propagates NaN when "
  175|             "prev close absent); ATR14=SMA14(TR) window=14/min_periods=14 (first finite index 14 "
  176|             "when TR[0] is NaN and TR[1:] finite); PCT[t]=trailing rolling(200,min_periods=1)."
  177|             "rank(pct=True, method=average) of ATR14 with current bar included and NaNs excluded "
  178|             "from valid rank population; REGIME=0 if PCT<0.33, 1 if 0.33<=PCT<0.66, else 2 "
  179|             "(NaN PCT => 2). Column int8; vector float32 cast. "
  180|             "Deps=[high,low,close] (NOT published relative atr). Sidecars global_batch/"
  181|             "expanding_causal are non-production. feature_pipeline.py:274-280,328-350"
  182|         ),
  183|     }
  184|     out: dict[str, str] = {}
  185|     for nd in dag["nodes"]:
  186|         n = nd["name"]
  187|         if n in _RAW:
  188|             out[n] = f"raw OHLCV input: {n}"
  189|         elif n in curated:
  190|             out[n] = curated[n]
  191|         elif n in formulas and formulas[n]:
  192|             out[n] = formulas[n]
  193|         else:
  194|             out[n] = "UNADJUDICATED — intended quantity not yet established (fix BLOCKED per invariant 4)"
  195|     return out

### scripts.governance.feature_certification_state:seed_events  (scripts/governance/feature_certification_state.py:200-221)
  200| def seed_events(dag: dict, intended: dict[str, str]) -> list[dict]:
  201|     now = datetime.now(timezone.utc).isoformat()
  202|     events = []
  203|     for nd in sorted(dag["nodes"], key=lambda x: (x["layer"], x["topo_index"])):
  204|         n = nd["name"]
  205|         # raw inputs are axiomatic — seed PROMOTED (nothing upstream to certify)
  206|         state = "PROMOTED_PRODUCTION" if n in _RAW else "UNKNOWN"
  207|         events.append({
  208|             "event": "SEEDED",
  209|             "feature_name": n,
  210|             "formula_id": nd["formula_id"],
  211|             "layer": nd["layer"],
  212|             "layer_name": nd["layer_name"],
  213|             "deps": nd["deps"],
  214|             "in_canonical_vector": nd["in_canonical_vector"],
  215|             "intended_quantity": intended[n],
  216|             "frontier_state": state,
  217|             "timestamp": now,
  218|             "authority": AUTHORITY_DISCLAIMER,
  219|             "reason": "initial seed from feature_dag_layers + ontology intended-quantity",
  220|         })
  221|     return events

### scripts.governance.feature_certification_state:resolve_state  (scripts/governance/feature_certification_state.py:330-391)
  330| def resolve_state(events: list[dict], dag: dict) -> dict[str, dict]:
  331|     """Fold events (in order) → current explicit state per feature, then derive BLOCKED from the DAG:
  332|     a feature is BLOCKED if any non-raw direct dependency is not PROMOTED_PRODUCTION."""
  333|     deps_of = {nd["name"]: nd["deps"] for nd in dag["nodes"]}
  334|     layer_of = {nd["name"]: nd["layer"] for nd in dag["nodes"]}
  335|     explicit: dict[str, dict] = {}
  336|     latest_certified_event: dict[str, dict] = {}
  337|     provenance_remediations: dict[str, list[dict]] = {}
  338|     for ev in events:
  339|         # M6R used PROVENANCE_REMEDIATION + target_feature (no feature_name). Accept both
  340|         # shapes so the fold never KeyErrors on append-only remediation rows.
  341|         f = ev.get("feature_name") or ev.get("target_feature")
  342|         if not f:
  343|             continue
  344|         cur = explicit.setdefault(f, {"feature_name": f, "layer": layer_of.get(f),
  345|                                       "deps": deps_of.get(f, []), "history": 0})
  346|         if "frontier_state" in ev:
  347|             cur["frontier_state"] = ev["frontier_state"]
  348|         elif "frontier_state" not in cur:
  349|             cur["frontier_state"] = "UNKNOWN"
  350|         for k in ("formula_hash", "dependency_contract_hash", "certified_at", "intended_quantity",
  351|                   "certification_evidence", "superseded_by", "stale_reason", "upstream_trigger"):
  352|             if k in ev:
  353|                 cur[k] = ev[k]
  354|         cur["last_event"] = ev["event"]
  355|         cur["history"] += 1
  356|         if ev["event"] == "CERTIFIED":
  357|             latest_certified_event[f] = ev
  358|         elif ev["event"] in ("PROVENANCE_REMEDIATED", "PROVENANCE_REMEDIATION"):
  359|             provenance_remediations.setdefault(f, []).append(ev)
  360| 
  361|     promoted = {f for f, s in explicit.items() if s.get("frontier_state") == "PROMOTED_PRODUCTION"}
  362|     for f, s in explicit.items():
  363|         non_raw_deps = [d for d in s["deps"] if d not in _RAW]
  364|         blocking = sorted(d for d in non_raw_deps if d not in promoted)
  365|         s["blocking_dependencies"] = blocking
  366|         st = s.get("frontier_state", "UNKNOWN")
  367|         if st in ("PROMOTED_PRODUCTION", "SUPERSEDED", "STALE", "CERTIFIED"):
  368|             s["effective_state"] = st
  369|         elif blocking:
  370|             s["effective_state"] = "BLOCKED"
  371|         elif st == "UNKNOWN":
  372|             s["effective_state"] = "READY_TO_CERTIFY"
  373|         else:
  374|             s["effective_state"] = st
  375|         cert_ev = latest_certified_event.get(f)
  376|         if cert_ev:
  377|             s.update(_resolve_certification_provenance(cert_ev, provenance_remediations.get(f, [])))
  378|         else:
  379|             s["provenance_complete"] = None
  380|             s["provenance_status"] = "NOT_CERTIFIED"
  381|             s["resolved_certification_evidence"] = None
  382|     for f, s in explicit.items():
  383|         tainted = sorted(
  384|             d for d in s["deps"]
  385|             if d in explicit and explicit[d].get("provenance_complete") is False
  386|         )
  387|         s["unresolved_upstream_provenance"] = tainted
  388|         s["downstream_authority_status"] = (
  389|             "TAINTED_BY_UNRESOLVED_PROVENANCE" if tainted else "CLEAN_OR_NOT_APPLICABLE"
  390|         )
  391|     return explicit

### scripts.governance.feature_certification_state:_resolve_certification_provenance  (scripts/governance/feature_certification_state.py:272-327)
  272| def _resolve_certification_provenance(cert_ev: dict, remediation_events: list[dict]) -> dict[str, object]:
  273|     """Project provenance completeness for the latest authoritative CERTIFIED event."""
  274|     evd = cert_ev.get("certification_evidence") or {}
  275|     event_id = _event_identity_hash(cert_ev)
  276|     base: dict[str, object] = {
  277|         "certified_event_identity_hash": event_id,
  278|         "provenance_complete": False,
  279|         "provenance_status": "NO_CERTIFICATION_EVIDENCE",
  280|         "resolved_certification_evidence": evd,
  281|     }
  282|     artifact = evd.get("artifact")
  283|     if not artifact:
  284|         return base
  285|     if artifact == "recorded-inline":
  286|         base["provenance_complete"] = True
  287|         base["provenance_status"] = "RECORDED_INLINE"
  288|         return base
  289| 
  290|     expected_sha = (evd.get("sha256") or "").strip()
  291|     if expected_sha:
  292|         ok, basis, meta = _evidence_hash_match(artifact, expected_sha)
  293|         if ok:
  294|             base["provenance_complete"] = True
  295|             base["provenance_status"] = "HASHED_ARTIFACT_VERIFIED"
  296|             base["resolved_certification_evidence"] = dict(evd, verification_basis=basis)
  297|         else:
  298|             base["provenance_status"] = "HASHED_ARTIFACT_MISMATCH" if meta.get("exists") else "HASHED_ARTIFACT_MISSING"
  299|         return base
  300| 
  301|     for rem in remediation_events:
  302|         if rem.get("target_event_identity_hash") != event_id:
  303|             continue
  304|         binding = rem.get("evidence_binding") or {}
  305|         if binding.get("artifact") != artifact:
  306|             continue
  307|         rem_sha = (binding.get("sha256") or "").strip()
  308|         if not rem_sha:
  309|             continue
  310|         ok, basis, meta = _evidence_hash_match(artifact, rem_sha)
  311|         if not ok:
  312|             base["provenance_status"] = "REMEDIATION_HASH_MISMATCH" if meta.get("exists") else "REMEDIATION_ARTIFACT_MISSING"
  313|             continue
  314|         base["provenance_complete"] = True
  315|         base["provenance_status"] = "REMEDIATED_APPEND_ONLY"
  316|         resolved = dict(evd)
  317|         resolved["sha256"] = rem_sha
  318|         if binding.get("canonical_text_sha256"):
  319|             resolved["canonical_text_sha256"] = binding["canonical_text_sha256"]
  320|         resolved["verification_basis"] = basis
  321|         resolved["remediated_by_event"] = rem.get("timestamp")
  322|         base["resolved_certification_evidence"] = resolved
  323|         base["provenance_remediation_event"] = rem
  324|         return base
  325| 
  326|     base["provenance_status"] = "MISSING_EVIDENCE_HASH"
  327|     return base

### scripts.governance.feature_certification_state:_evidence_hash_match  (scripts/governance/feature_certification_state.py:261-269)
  261| def _evidence_hash_match(path_str: str, expected_sha256: str) -> tuple[bool, str | None, dict[str, str | bool]]:
  262|     meta = _artifact_hashes(path_str)
  263|     if not meta.get("exists"):
  264|         return False, None, meta
  265|     if expected_sha256 == meta.get("bytes_sha256"):
  266|         return True, "bytes_on_disk", meta
  267|     if expected_sha256 == meta.get("canonical_text_sha256"):
  268|         return True, "canonical_utf8_text", meta
  269|     return False, None, meta
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.feature_certification_state:load_events  scripts/governance/feature_certification_state.py:226  `def load_events() -> list[dict]:`
- scripts.governance.feature_certification_state:_print_status  scripts/governance/feature_certification_state.py:394  `def _print_status(state: dict[str, dict], dag: dict) -> None:`
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- scripts.governance.feature_certification_state:_artifact_hashes  scripts/governance/feature_certification_state.py:242  `def _artifact_hashes(path_str: str) -> dict[str, str | bool]:`  - Return both byte and canonical-text hashes for a provenance artifact when possible.
TRIVIAL (omitted, <= 4 lines): _load_dag, _event_identity_hash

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


============================== PACKET D-0294 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0294 (tier D) - root scripts.governance.feature_dag_certify:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _now -> _append [i] -> plan_promote -> cascade_stale -> transitive_downstream -> plan_invalidate [i] -> plan_certify_family [i] -> plan_promote_family [i]
- Called from: scripts.governance.feature_dag_certify:main, scripts.governance.feature_dag_certify:plan_certify
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_dag_certify:_append  (scripts/governance/feature_dag_certify.py:233-238)
  233| def _append(events: list[dict]) -> None:
  234|     """Single-block append — the whole event list is written in ONE write() call so a family
  235|     block lands atomically (a crash cannot expose a partially-written family)."""
  236|     block = "".join(json.dumps(ev) + "\n" for ev in events)
  237|     with open(LEDGER, "a", encoding="utf-8") as fh:
  238|         fh.write(block)

### scripts.governance.feature_dag_certify:plan_promote  (scripts/governance/feature_dag_certify.py:138-173)
  138| def plan_promote(feature: str, state: dict[str, dict], dag: dict, formula_witness: dict[str, str],
  139|                  authority: str, supersedes: str | None = None,
  140|                  invalidates_refs: list[str] | None = None) -> tuple[dict, list[dict]]:
  141|     s = state[feature]
  142|     if s.get("frontier_state") != "CERTIFIED":
  143|         raise OrderingViolation(
  144|             f"cannot PROMOTE {feature}: current state {s.get('frontier_state')} != CERTIFIED (invariant 1)")
  145|     if authority not in PROMOTION_AUTHORITY_SOURCES:
  146|         raise OrderingViolation(
  147|             f"promotion authority must be code ({PROMOTION_AUTHORITY_SOURCES}), got {authority} (§6.5)")
  148|     fh = s.get("formula_hash") or compute_formula_hash(feature, dag, formula_witness)
  149|     promote_ev = {
  150|         "event": "PROMOTED", "feature_name": feature, "formula_id": _node_map(dag)[feature]["formula_id"],
  151|         "layer": s["layer"], "frontier_state": "PROMOTED_PRODUCTION",
  152|         "formula_hash": fh, "dependency_contract_hash": s.get("dependency_contract_hash", ""),
  153|         "promotion_authority": authority, "timestamp": _now(), "authority": AUTHORITY_DISCLAIMER,
  154|         "reason": "certified against promoted dependency contract; identity promoted to production-intended",
  155|     }
  156|     # STALE cascade over transitive downstream of BOTH the promoted feature and (if superseding a
  157|     # defective identity) the superseded feature — that is where the real downstream consumers hang.
  158|     stale = cascade_stale(feature, state, dag, trigger="PROMOTED")
  159|     if supersedes:
  160|         stale += cascade_stale(supersedes, state, dag, trigger=f"SUPERSEDED_BY_{feature}")
  161|         promote_ev["supersedes"] = supersedes
  162|         promote_ev["invalidates"] = {"references": invalidates_refs or [],
  163|                                      "note": f"{supersedes} superseded; its downstream evidence is STALE"}
  164|         stale.append({
  165|             "event": "SUPERSEDED", "feature_name": supersedes, "frontier_state": "SUPERSEDED",
  166|             "superseded_by": feature, "timestamp": _now(), "authority": AUTHORITY_DISCLAIMER,
  167|             "invalidates": {"references": invalidates_refs or []},
  168|             "reason": f"{feature} promoted as the production-intended identity for this quantity; "
  169|                       f"downstream evidence/artifacts/thresholds STALE pending L6 activation",
  170|         })
  171|     elif invalidates_refs:
  172|         promote_ev["invalidates"] = {"references": invalidates_refs}
  173|     return promote_ev, stale

### scripts.governance.feature_dag_certify:cascade_stale  (scripts/governance/feature_dag_certify.py:176-188)
  176| def cascade_stale(feature: str, state: dict[str, dict], dag: dict, trigger: str) -> list[dict]:
  177|     """Mark every transitive downstream that was CERTIFIED/PROMOTED as STALE (invariant 3)."""
  178|     out = []
  179|     for d in transitive_downstream(feature, dag):
  180|         st = state.get(d, {}).get("frontier_state")
  181|         if st in ("CERTIFIED", "PROMOTED_PRODUCTION"):
  182|             out.append({
  183|                 "event": "INVALIDATED_STALE", "feature_name": d, "frontier_state": "STALE",
  184|                 "stale_reason": f"upstream dependency {feature} was {trigger}; dependency_contract_hash no longer resolves",
  185|                 "upstream_trigger": feature, "timestamp": _now(), "authority": AUTHORITY_DISCLAIMER,
  186|                 "reason": "transitive downstream invalidation (bottom-up invariant 3)",
  187|             })
  188|     return out

### scripts.governance.feature_dag_certify:transitive_downstream  (scripts/governance/feature_dag_certify.py:93-107)
   93| def transitive_downstream(feature: str, dag: dict) -> list[str]:
   94|     """Every feature transitively depending on `feature` (BFS over the used_by transpose)."""
   95|     users: dict[str, list[str]] = {nd["name"]: [] for nd in dag["nodes"]}
   96|     for nd in dag["nodes"]:
   97|         for d in nd["deps"]:
   98|             users.setdefault(d, []).append(nd["name"])
   99|     seen: set[str] = set()
  100|     stack = list(users.get(feature, []))
  101|     while stack:
  102|         n = stack.pop()
  103|         if n in seen:
  104|             continue
  105|         seen.add(n)
  106|         stack.extend(users.get(n, []))
  107|     return sorted(seen)

### scripts.governance.feature_dag_certify:plan_certify_family  (scripts/governance/feature_dag_certify.py:197-209)
  197| def plan_certify_family(members: list[str], state: dict[str, dict], dag: dict,
  198|                         formula_witness: dict[str, str], evidence: dict) -> list[dict]:
  199|     """Preflight ALL members, then return the full CERTIFIED event block. Raises (→ caller writes
  200|     NOTHING) if ANY member fails the ordering gate. The family CERTIFICATION is all-or-none."""
  201|     if not evidence or not evidence.get("artifact"):
  202|         raise OrderingViolation("family certify requires an evidence artifact + sha256 (manifest)")
  203|     events: list[dict] = []
  204|     for m in members:
  205|         if m not in state:
  206|             raise OrderingViolation(f"family certify: unknown member {m}")
  207|         events.append(plan_certify(m, state, dag, formula_witness, evidence))  # raises on unpromoted dep
  208|     # all four validated → emit the block (single atomic write by the caller)
  209|     return events

### scripts.governance.feature_dag_certify:plan_promote_family  (scripts/governance/feature_dag_certify.py:212-221)
  212| def plan_promote_family(members: list[str], state: dict[str, dict], dag: dict,
  213|                         formula_witness: dict[str, str], authority: str) -> list[dict]:
  214|     """Preflight ALL members are CERTIFIED, then return the full PROMOTED block. Raises (→ write
  215|     NOTHING) if any member is not CERTIFIED. The family PROMOTION is all-or-none."""
  216|     events: list[dict] = []
  217|     for m in members:
  218|         ev, stale = plan_promote(m, state, dag, formula_witness, authority)  # raises if != CERTIFIED
  219|         events.append(ev)
  220|         events.extend(stale)   # new correct identities → no supersession, stale is empty here
  221|     return events
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.feature_dag_certify:compute_formula_hash  scripts/governance/feature_dag_certify.py:75  `def compute_formula_hash(feature: str, dag: dict, formula_witness: dict[str, str]) -> str:`  - Witness of the frozen identity: {formula/intended, formula_id, sorted deps}.
- scripts.governance.feature_dag_certify:_node_map  scripts/governance/feature_dag_certify.py:71  `def _node_map(dag: dict) -> dict[str, dict]:`
- scripts.governance.feature_dag_certify:plan_certify  scripts/governance/feature_dag_certify.py:117  `def plan_certify(feature: str, state: dict[str, dict], dag: dict, formula_witness: dict[str, str],`
TRIVIAL (omitted, <= 4 lines): _now, plan_invalidate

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


============================== PACKET D-0295 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0295 (tier D) - root scripts.governance.feature_dag_certify:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _formula_witnesses -> _promoted_formula_hashes -> compute_formula_hash -> _node_map -> _sha -> compute_dep_contract_hash -> plan_certify
- Called from: scripts.governance.feature_dag_certify:plan_certify_family, scripts.governance.feature_dag_certify:plan_promote
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_dag_certify:main  (scripts/governance/feature_dag_certify.py:241-335)
  241| def main() -> int:
  242|     ap = argparse.ArgumentParser(description="Feature-DAG certification mutation engine.")
  243|     sub = ap.add_subparsers(dest="command", required=True)
  244|     sub.add_parser("status")
  245|     hp = sub.add_parser("hashes"); hp.add_argument("feature", nargs="?")
  246|     cp = sub.add_parser("certify"); cp.add_argument("feature")
  247|     cp.add_argument("--evidence"); cp.add_argument("--sha256"); cp.add_argument("--verdict", default="CERTIFIED")
  248|     pp = sub.add_parser("promote"); pp.add_argument("feature")
  249|     pp.add_argument("--authority", required=True); pp.add_argument("--supersedes")
  250|     pp.add_argument("--invalidates", help="comma-separated downstream artifact/threshold/finding refs")
  251|     ip = sub.add_parser("invalidate"); ip.add_argument("feature"); ip.add_argument("--dry-run", action="store_true")
  252|     cf = sub.add_parser("certify-family"); cf.add_argument("members", nargs="+")
  253|     cf.add_argument("--evidence", required=True); cf.add_argument("--verdict", default="CERTIFIED")
  254|     pf = sub.add_parser("promote-family"); pf.add_argument("members", nargs="+")
  255|     pf.add_argument("--authority", required=True)
  256|     args = ap.parse_args()
  257| 
  258|     dag = _fcs._load_dag()
  259|     witness = _formula_witnesses(dag)
  260|     state = _fcs.resolve_state(_fcs.load_events(), dag)
  261| 
  262|     if args.command == "status":
  263|         _fcs._print_status(state, dag)
  264|         return 0
  265| 
  266|     if args.command == "hashes":
  267|         promoted = _promoted_formula_hashes(state)
  268|         feats = [args.feature] if args.feature else [nd["name"] for nd in dag["nodes"]]
  269|         for f in feats:
  270|             fh = compute_formula_hash(f, dag, witness)
  271|             dch = compute_dep_contract_hash(f, dag, fh, promoted)
  272|             print(f"{f:26s} formula_hash={fh[:12]}  dep_contract_hash={dch[:12]}")
  273|         return 0
  274| 
  275|     if args.command == "certify":
  276|         ev_ptr = None
  277|         if args.evidence:
  278|             ev_ptr = {"artifact": args.evidence, "sha256": args.sha256 or "", "verdict": args.verdict}
  279|         try:
  280|             ev = plan_certify(args.feature, state, dag, witness, ev_ptr)
  281|         except OrderingViolation as e:
  282|             print(f"REFUSED: {e}"); return 2
  283|         _append([ev])
  284|         print(f"CERTIFIED {args.feature}  formula_hash={ev['formula_hash'][:12]}")
  285|         return 0
  286| 
  287|     if args.command == "promote":
  288|         refs = [r.strip() for r in args.invalidates.split(",")] if args.invalidates else None
  289|         try:
  290|             ev, stale = plan_promote(args.feature, state, dag, witness, args.authority,
  291|                                      args.supersedes, refs)
  292|         except OrderingViolation as e:
  293|             print(f"REFUSED: {e}"); return 2
  294|         _append([ev] + stale)
  295|         print(f"PROMOTED {args.feature} (authority {args.authority}); staled {len(stale)} downstream")
  296|         for s in stale:
  297|             print(f"    → {s['event']} {s['feature_name']}")
  298|         return 0
  299| 
  300|     if args.command == "invalidate":
  301|         stale = plan_invalidate(args.feature, state, dag)
  302|         print(f"invalidate {args.feature} → {len(stale)} transitive downstream marked STALE:")
  303|         for s in stale:
  304|             print(f"    {s['feature_name']}")
  305|         if args.dry_run:
  306|             print("(dry-run — nothing written)")
  307|         else:
  308|             _append(stale)
  309|         return 0
  310| 
  311|     if args.command == "certify-family":
  312|         ev_path = _ROOT / args.evidence
  313|         if not ev_path.exists():
  314|             print(f"REFUSED: evidence artifact not found: {args.evidence}"); return 2
  315|         sha = hashlib.sha256(ev_path.read_bytes()).hexdigest()
  316|         evidence = {"artifact": args.evidence, "sha256": sha, "verdict": args.verdict}
  317|         try:
  318|             events = plan_certify_family(list(args.members), state, dag, witness, evidence)
  319|         except OrderingViolation as e:
  320|             print(f"REFUSED (family all-or-none — nothing written): {e}"); return 2
  321|         _append(events)   # single atomic block
  322|         print(f"CERTIFIED family ({len(events)}): {', '.join(args.members)}  evidence_sha={sha[:12]}")
  323|         return 0
  324| 
  325|     if args.command == "promote-family":
  326|         try:
  327|             events = plan_promote_family(list(args.members), state, dag, witness, args.authority)
  328|         except OrderingViolation as e:
  329|             print(f"REFUSED (family all-or-none — nothing written): {e}"); return 2
  330|         _append(events)   # single atomic block
  331|         promoted = [e["feature_name"] for e in events if e["event"] == "PROMOTED"]
  332|         print(f"PROMOTED family ({len(promoted)}): {', '.join(promoted)} (authority {args.authority})")
  333|         return 0
  334| 
  335|     return 1

### scripts.governance.feature_dag_certify:compute_formula_hash  (scripts/governance/feature_dag_certify.py:75-82)
   75| def compute_formula_hash(feature: str, dag: dict, formula_witness: dict[str, str]) -> str:
   76|     """Witness of the frozen identity: {formula/intended, formula_id, sorted deps}."""
   77|     nd = _node_map(dag)[feature]
   78|     return _sha({
   79|         "formula_id": nd["formula_id"],
   80|         "witness": formula_witness.get(feature, ""),
   81|         "deps": sorted(nd["deps"]),
   82|     })

### scripts.governance.feature_dag_certify:compute_dep_contract_hash  (scripts/governance/feature_dag_certify.py:85-90)
   85| def compute_dep_contract_hash(feature: str, dag: dict, own_formula_hash: str,
   86|                               promoted_formula_hashes: dict[str, str]) -> str:
   87|     """Binds a certification to the currently-PROMOTED formula_hash of each direct dependency."""
   88|     nd = _node_map(dag)[feature]
   89|     dep_hashes = {d: promoted_formula_hashes.get(d) for d in sorted(nd["deps"])}
   90|     return _sha({"own": own_formula_hash, "deps": dep_hashes})

### scripts.governance.feature_dag_certify:plan_certify  (scripts/governance/feature_dag_certify.py:117-135)
  117| def plan_certify(feature: str, state: dict[str, dict], dag: dict, formula_witness: dict[str, str],
  118|                  evidence: dict | None = None) -> dict:
  119|     s = state[feature]
  120|     blocking = s.get("blocking_dependencies", [])
  121|     if blocking:
  122|         raise OrderingViolation(
  123|             f"cannot CERTIFY {feature}: direct dependencies not PROMOTED: {blocking} (invariant 1)")
  124|     promoted = _promoted_formula_hashes(state)
  125|     fh = compute_formula_hash(feature, dag, formula_witness)
  126|     dch = compute_dep_contract_hash(feature, dag, fh, promoted)
  127|     return {
  128|         "event": "CERTIFIED", "feature_name": feature, "formula_id": _node_map(dag)[feature]["formula_id"],
  129|         "layer": s["layer"], "frontier_state": "CERTIFIED",
  130|         "intended_quantity": formula_witness.get(feature, ""),   # established quantity (invariant 4)
  131|         "formula_hash": fh, "dependency_contract_hash": dch, "certified_at": _now(),
  132|         "certification_evidence": evidence or {"artifact": "recorded-inline", "verdict": "CERTIFIED"},
  133|         "timestamp": _now(), "authority": AUTHORITY_DISCLAIMER,
  134|         "reason": "deps promoted; formula + PIT + parity certified against promoted dependency contract",
  135|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.feature_dag_certify:_append  scripts/governance/feature_dag_certify.py:233  `def _append(events: list[dict]) -> None:`  - Single-block append — the whole event list is written in ONE write() call so a family
- scripts.governance.feature_dag_certify:plan_promote  scripts/governance/feature_dag_certify.py:138  `def plan_promote(feature: str, state: dict[str, dict], dag: dict, formula_witness: dict[str, str],`
- scripts.governance.feature_dag_certify:plan_invalidate  scripts/governance/feature_dag_certify.py:191  `def plan_invalidate(feature: str, state: dict[str, dict], dag: dict) -> list[dict]:`
- scripts.governance.feature_dag_certify:plan_certify_family  scripts/governance/feature_dag_certify.py:197  `def plan_certify_family(members: list[str], state: dict[str, dict], dag: dict,`  - Preflight ALL members, then return the full CERTIFIED event block. Raises (→ caller writes
- scripts.governance.feature_dag_certify:plan_promote_family  scripts/governance/feature_dag_certify.py:212  `def plan_promote_family(members: list[str], state: dict[str, dict], dag: dict,`  - Preflight ALL members are CERTIFIED, then return the full PROMOTED block. Raises (→ write
- scripts.governance.feature_dag_certify:_now  scripts/governance/feature_dag_certify.py:65  `def _now() -> str:`
TRIVIAL (omitted, <= 4 lines): _formula_witnesses, _promoted_formula_hashes, _node_map, _sha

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


============================== PACKET D-0297 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0297 (tier D) - root scripts.governance.feature_surface_query:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _semantic_states -> _resolver_binding [i] -> _cfg_key_matches [i] -> _scan_tests [i] -> _scan_tests_cached -> _load_active_config_values [i] -> _dig [i] -> _dep_has [i]
- Called from: scripts.governance.feature_surface_query:FeatureSurfaceIndex.load
KNOWN (already recorded - do NOT re-report these):
- F-062: [FIX SHIPPED 2026-07-31] The feature-DAG spine was stale against schema v4.0, so `feature_surface_query --summary` reported `surface_status:

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_surface_query:_semantic_states  (scripts/governance/feature_surface_query.py:156-199)
  156| def _semantic_states(root: Path) -> tuple[dict[str, dict], dict]:
  157|     """L2 state declarations per feature, read from `FeatureStateEncoder`.
  158| 
  159|     Returns ``(by_name, meta)``. ``by_name`` covers BOTH vector-bound names and the
  160|     non-vector stateful identities (retest_flag / rsi_state / displacement_flag /
  161|     body_commitment / atr_magnitude / momentum_magnitude), because the second group is
  162|     exactly the one that keeps being under-counted from source comments.
  163| 
  164|     On failure the meta carries ``status: UNAVAILABLE`` and a reason. It does NOT return
  165|     an all-False map: "the ontology declares no states for this slot" and "the encoder
  166|     could not be built" must stay distinguishable (F-079/F-083/F-085 silent-gap class).
  167|     """
  168|     try:
  169|         sys.path.insert(0, str(root / "src"))
  170|         from features.feature_states import FeatureStateEncoder  # noqa: PLC0415
  171| 
  172|         enc = FeatureStateEncoder()
  173|     except Exception as exc:  # noqa: BLE001
  174|         return {}, {"status": "UNAVAILABLE", "reason": f"{type(exc).__name__}: {exc}"}
  175| 
  176|     by_name: dict[str, dict] = {}
  177|     vector_bound = set(enc.vector_bound_features)
  178|     for fname in enc.stateful_features:
  179|         sf = enc.spec(fname)
  180|         by_name[fname] = {
  181|             "stateful": True,
  182|             "fm_id": sf.fm_id,
  183|             "ontology_section": sf.section,
  184|             "category": sf.category,
  185|             "vector_bound": fname in vector_bound,
  186|             "vector_index": sf.vector_index,
  187|             "states": {int(v): n for v, n in sorted(sf.value_to_state.items())},
  188|             "evidence_class": "PROVEN",
  189|         }
  190|     meta = {
  191|         "status": "OK",
  192|         "source": "features.feature_states.FeatureStateEncoder (ontology-derived)",
  193|         "n_stateful_total": len(enc.stateful_features),
  194|         "n_vector_bound": len(vector_bound),
  195|         "n_non_vector": len(enc.stateful_features) - len(vector_bound),
  196|         "non_vector_names": sorted(set(enc.stateful_features) - vector_bound),
  197|         "n_continuous_vector_slots": len(enc.continuous_features),
  198|     }
  199|     return by_name, meta

### scripts.governance.feature_surface_query:_resolver_binding  (scripts/governance/feature_surface_query.py:202-252)
  202| def _resolver_binding(root: Path) -> tuple[dict[str, dict], dict]:
  203|     """Which features the CRT resolver actually NAMES in a `when:` clause.
  204| 
  205|     Distinct from "supplied to the resolver": `features.resolver_supply.plan_supply`
  206|     passes every canonical vector name plus the non-vector `when:`-named ones, so
  207|     membership in the supply set says nothing about whether a predicate reads the value.
  208|     Both are reported, separately, per feature.
  209| 
  210|     Fails soft with an explicit ``status: UNAVAILABLE`` — the resolver needs
  211|     `configs/formulas/market_crt_states.yaml` AND `crt_resolver_links.yaml`, and the
  212|     latter is currently untracked, so a clean clone must degrade visibly rather than
  213|     silently reporting "nothing is consumed".
  214|     """
  215|     try:
  216|         sys.path.insert(0, str(root / "src"))
  217|         from features.crt_state_resolver import CRTStateResolver  # noqa: PLC0415
  218| 
  219|         res = CRTStateResolver(instrument="XAUUSD")
  220|         required = set(res.required_when_features)
  221|         waived = set(res.waived_when_features)
  222|     except Exception as exc:  # noqa: BLE001
  223|         return {}, {"status": "UNAVAILABLE", "reason": f"{type(exc).__name__}: {exc}"}
  224| 
  225|     try:
  226|         from features.feature_schema import CANONICAL_FEATURES as _CF  # noqa: PLC0415
  227| 
  228|         canon = set(_CF)
  229|     except Exception:  # noqa: BLE001
  230|         canon = set()
  231| 
  232|     by_name: dict[str, dict] = {}
  233|     for fname in sorted(required | waived | canon):
  234|         by_name[fname] = {
  235|             # named in at least one state's `when:` clause on the active variant
  236|             "required_when": fname in required,
  237|             "waived": fname in waived,
  238|             # handed to resolve() by resolver_supply regardless of predicate use
  239|             "in_supply_set": fname in canon or fname in (required - waived),
  240|             "evidence_class": "PROVEN",
  241|         }
  242|     meta = {
  243|         "status": "OK",
  244|         "source": "features.crt_state_resolver.CRTStateResolver.required_when_features",
  245|         "supply_source": "features.resolver_supply.plan_supply",
  246|         "n_required_when": len(required),
  247|         "n_required_when_canonical": len(required & canon),
  248|         "n_required_when_non_vector": len(required - canon),
  249|         "required_when": sorted(required),
  250|         "waived": sorted(waived),
  251|     }
  252|     return by_name, meta

### scripts.governance.feature_surface_query:_cfg_key_matches  (scripts/governance/feature_surface_query.py:890-900)
  890| def _cfg_key_matches(feature: str, key: str | None) -> bool:
  891|     """Token-segment match: the feature's full segment sequence must appear as a
  892|     contiguous run of the key's underscore segments. Purely name-based ⇒ callers
  893|     must tag results HEURISTIC."""
  894|     if not key:
  895|         return False
  896|     segs = str(key).lower().split("_")
  897|     f_segs = feature.lower().split("_")
  898|     if len(f_segs) > len(segs):
  899|         return False
  900|     return any(segs[i : i + len(f_segs)] == f_segs for i in range(len(segs) - len(f_segs) + 1))

### scripts.governance.feature_surface_query:_scan_tests_cached  (scripts/governance/feature_surface_query.py:943-964)
  943| def _scan_tests_cached(root_s: str, names_t: tuple[str, ...]) -> dict:
  944|     root = Path(root_s)
  945|     names = list(names_t)
  946|     out: dict[str, list[str]] = {n: [] for n in names}
  947|     tests_root = root / "tests"
  948|     if not tests_root.is_dir():
  949|         return out
  950|     # precompile
  951|     pats = {n: re.compile(rf"\b{re.escape(n)}\b") for n in names}
  952|     for p in tests_root.rglob("test_*.py"):
  953|         try:
  954|             text = p.read_text(encoding="utf-8", errors="replace")
  955|         except Exception:
  956|             continue
  957|         rel = str(p.relative_to(root)).replace("\\", "/")
  958|         for n, pat in pats.items():
  959|             if pat.search(text):
  960|                 out[n].append(rel)
  961|     # cap
  962|     for n in out:
  963|         out[n] = sorted(set(out[n]))[:25]
  964|     return out

### scripts.governance.feature_surface_query:_load_active_config_values  (scripts/governance/feature_surface_query.py:927-939)
  927| def _load_active_config_values(root: Path) -> dict:
  928|     try:
  929|         sys.path.insert(0, str(root / "src"))
  930|         from config_layer.production_config import get_full_config_dict  # type: ignore
  931|         return get_full_config_dict() or {}
  932|     except Exception:
  933|         # fallback: raw active json
  934|         try:
  935|             ver = (root / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
  936|             p = root / "configs" / "production" / f"{ver}.json"
  937|             return json.loads(p.read_text(encoding="utf-8"))
  938|         except Exception:
  939|             return {}

### scripts.governance.feature_surface_query:_dig  (scripts/governance/feature_surface_query.py:912-924)
  912| def _dig(cfg: dict, section: str, key: str) -> Any:
  913|     if not cfg:
  914|         return None
  915|     sec = cfg.get(section)
  916|     if isinstance(sec, dict) and key in sec:
  917|         return sec[key]
  918|     # params nested
  919|     params = cfg.get("params") or {}
  920|     if section == "params" and key in params:
  921|         return params[key]
  922|     if key in params:
  923|         return params[key]
  924|     return None

### scripts.governance.feature_surface_query:_dep_has  (scripts/governance/feature_surface_query.py:903-909)
  903| def _dep_has(dep: dict, name: str) -> bool:
  904|     nodes = dep.get("nodes")
  905|     if isinstance(nodes, dict):
  906|         return name in nodes
  907|     if isinstance(nodes, list):
  908|         return any((n.get("name") or n.get("feature")) == name for n in nodes if isinstance(n, dict))
  909|     return False
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
TRIVIAL (omitted, <= 4 lines): _scan_tests

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], ?.spec[3]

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


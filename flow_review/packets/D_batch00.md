EPIC-86 TIER D batch 00 (wave D1): 3 flows, ~1198 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0273#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0273#1/2 (tier D) - root scripts.governance._build_doc_tracking_index:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> collect_files -> infer_topic -> authority_hint -> freshness_bucket -> family_key
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance._build_doc_tracking_index:main  (scripts/governance/_build_doc_tracking_index.py:140-579)  [WINDOW 140-489 of a 440-line function: names defined above line 140 are out of view - list them under Need to see, do not guess]
  140| def main() -> None:
  141|     header_font = Font(bold=True, color="FFFFFF", size=11)
  142|     header_fill = PatternFill("solid", fgColor="1F4E79")
  143|     primary_fill = PatternFill("solid", fgColor="C6EFCE")
  144|     secondary_fill = PatternFill("solid", fgColor="FFEB9C")
  145|     archive_fill = PatternFill("solid", fgColor="F4B183")
  146|     today_fill = PatternFill("solid", fgColor="BDD7EE")
  147|     thin = Border(
  148|         left=Side(style="thin", color="B0B0B0"),
  149|         right=Side(style="thin", color="B0B0B0"),
  150|         top=Side(style="thin", color="B0B0B0"),
  151|         bottom=Side(style="thin", color="B0B0B0"),
  152|     )
  153| 
  154|     seen: set[Path] = set()
  155|     rows: list[dict] = []
  156|     for p in collect_files():
  157|         try:
  158|             rp = p.resolve()
  159|         except OSError:
  160|             rp = p
  161|         if rp in seen:
  162|             continue
  163|         seen.add(rp)
  164|         try:
  165|             st = p.stat()
  166|             mtime = datetime.fromtimestamp(st.st_mtime)
  167|             size = st.st_size
  168|         except OSError:
  169|             continue
  170|         try:
  171|             rel = p.relative_to(ROOT)
  172|         except ValueError:
  173|             rel = Path(p.name)
  174|         topic = infer_topic(rel)
  175|         sub = rel.parent.name if rel.parent != Path(".") else "root"
  176|         rows.append(
  177|             {
  178|                 "topic": topic,
  179|                 "subfolder": sub,
  180|                 "doc_name": p.name,
  181|                 "rel_path": str(rel).replace("\\", "/"),
  182|                 "mtime": mtime,
  183|                 "mtime_str": mtime.strftime("%Y-%m-%d %H:%M"),
  184|                 "date": mtime.strftime("%Y-%m-%d"),
  185|                 "size_kb": round(size / 1024, 1),
  186|                 "authority": authority_hint(rel, p.name),
  187|                 "freshness": freshness_bucket(mtime),
  188|                 "status": "NOT_READ",
  189|                 "notes": "",
  190|                 "latest_in_family": "",
  191|                 "ref_priority": "",
  192|             }
  193|         )
  194| 
  195|     by_family: dict[tuple[str, str], list[int]] = defaultdict(list)
  196|     for i, r in enumerate(rows):
  197|         by_family[(r["topic"], family_key(r["doc_name"]))].append(i)
  198| 
  199|     for _key, idxs in by_family.items():
  200|         if len(idxs) <= 1:
  201|             rows[idxs[0]]["latest_in_family"] = "ONLY"
  202|             rows[idxs[0]]["ref_priority"] = "PRIMARY"
  203|             continue
  204|         idxs_sorted = sorted(idxs, key=lambda i: rows[i]["mtime"], reverse=True)
  205|         latest = idxs_sorted[0]
  206|         for rank, i in enumerate(idxs_sorted):
  207|             if i == latest:
  208|                 rows[i]["latest_in_family"] = "LATEST"
  209|                 rows[i]["ref_priority"] = "PRIMARY"
  210|                 rows[i]["notes"] = f"Family has {len(idxs)} docs; use this on ambiguity"
  211|             else:
  212|                 rows[i]["latest_in_family"] = f"OLDER_rank{rank + 1}"
  213|                 rows[i]["ref_priority"] = "SECONDARY" if rank == 1 else "ARCHIVE_CANDIDATE"
  214|                 rows[i]["notes"] = (
  215|                     f"Older than {rows[latest]['doc_name']} ({rows[latest]['mtime_str']})"
  216|                 )
  217| 
  218|     rows.sort(key=lambda r: (r["topic"], -r["mtime"].timestamp(), r["doc_name"]))
  219| 
  220|     wb = Workbook()
  221| 
  222|     # Sheet 1: Master Index
  223|     ws = wb.active
  224|     ws.title = "Master_Index"
  225|     headers = [
  226|         "Topic",
  227|         "Subfolder",
  228|         "Doc_Name",
  229|         "Rel_Path",
  230|         "Last_Modified",
  231|         "Date",
  232|         "Size_KB",
  233|         "Authority_Tier",
  234|         "Freshness",
  235|         "Latest_In_Family",
  236|         "Ref_Priority",
  237|         "Read_Status",
  238|         "Discussion_Notes",
  239|         "User_Intent_Tag",
  240|         "Ambiguity_Flag",
  241|     ]
  242|     ws.append(headers)
  243|     for c in range(1, len(headers) + 1):
  244|         cell = ws.cell(1, c)
  245|         cell.font = header_font
  246|         cell.fill = header_fill
  247|         cell.alignment = Alignment(wrap_text=True, vertical="center")
  248| 
  249|     for r in rows:
  250|         if r["latest_in_family"] not in ("ONLY", "LATEST"):
  251|             amb = "YES"
  252|         elif r["latest_in_family"] == "LATEST":
  253|             amb = "FAMILY_LATEST"
  254|         else:
  255|             amb = ""
  256|         ws.append(
  257|             [
  258|                 r["topic"],
  259|                 r["subfolder"],
  260|                 r["doc_name"],
  261|                 r["rel_path"],
  262|                 r["mtime_str"],
  263|                 r["date"],
  264|                 r["size_kb"],
  265|                 r["authority"],
  266|                 r["freshness"],
  267|                 r["latest_in_family"],
  268|                 r["ref_priority"],
  269|                 r["status"],
  270|                 r["notes"],
  271|                 "",
  272|                 amb,
  273|             ]
  274|         )
  275|         row_idx = ws.max_row
  276|         pri = r["ref_priority"]
  277|         fill = None
  278|         if pri == "PRIMARY" and r["freshness"] in ("TODAY/YESTERDAY", "LAST_7D"):
  279|             fill = today_fill
  280|         elif pri == "PRIMARY":
  281|             fill = primary_fill
  282|         elif pri == "SECONDARY":
  283|             fill = secondary_fill
  284|         elif pri == "ARCHIVE_CANDIDATE":
  285|             fill = archive_fill
  286|         for c in range(1, len(headers) + 1):
  287|             cell = ws.cell(row_idx, c)
  288|             cell.border = thin
  289|             cell.alignment = Alignment(vertical="center", wrap_text=False)
  290|             if fill and c in (10, 11):
  291|                 cell.fill = fill
  292| 
  293|     ws.freeze_panes = "A2"
  294|     ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{ws.max_row}"
  295|     widths = [28, 18, 48, 72, 18, 12, 10, 18, 14, 14, 16, 12, 40, 18, 14]
  296|     for i, w in enumerate(widths, 1):
  297|         ws.column_dimensions[get_column_letter(i)].width = w
  298| 
  299|     # Sheet 2: Topic Summary
  300|     ws2 = wb.create_sheet("Topic_Summary")
  301|     ws2.append(
  302|         [
  303|             "Topic",
  304|             "Doc_Count",
  305|             "Latest_Doc",
  306|             "Latest_Date",
  307|             "Oldest_Date",
  308|             "Primary_Count",
  309|             "Archive_Candidates",
  310|             "Suggested_Entry_Docs",
  311|         ]
  312|     )
  313|     for c in range(1, 9):
  314|         cell = ws2.cell(1, c)
  315|         cell.font = header_font
  316|         cell.fill = header_fill
  317| 
  318|     by_topic: dict[str, list[dict]] = defaultdict(list)
  319|     for r in rows:
  320|         by_topic[r["topic"]].append(r)
  321| 
  322|     for topic in sorted(by_topic.keys()):
  323|         items = by_topic[topic]
  324|         items_s = sorted(items, key=lambda x: x["mtime"], reverse=True)
  325|         primaries = [x for x in items if x["ref_priority"] == "PRIMARY"]
  326|         archives = [x for x in items if x["ref_priority"] == "ARCHIVE_CANDIDATE"]
  327|         entry = sorted(primaries, key=lambda x: x["mtime"], reverse=True)[:3]
  328|         entry_str = " | ".join(e["doc_name"] for e in entry)
  329|         ws2.append(
  330|             [
  331|                 topic,
  332|                 len(items),
  333|                 items_s[0]["doc_name"],
  334|                 items_s[0]["date"],
  335|                 min(x["date"] for x in items),
  336|                 len(primaries),
  337|                 len(archives),
  338|                 entry_str,
  339|             ]
  340|         )
  341|     ws2.freeze_panes = "A2"
  342|     ws2.auto_filter.ref = f"A1:H{ws2.max_row}"
  343|     for i, w in enumerate([32, 12, 48, 12, 12, 14, 16, 80], 1):
  344|         ws2.column_dimensions[get_column_letter(i)].width = w
  345| 
  346|     # Sheet 3: Ambiguity families
  347|     ws3 = wb.create_sheet("Ambiguity_Families")
  348|     ws3.append(
  349|         [
  350|             "Topic",
  351|             "Family_Key",
  352|             "Count",
  353|             "LATEST_Doc",
  354|             "LATEST_Path",
  355|             "LATEST_Date",
  356|             "Older_Docs",
  357|             "Rule",
  358|         ]
  359|     )
  360|     red_fill = PatternFill("solid", fgColor="C00000")
  361|     for c in range(1, 9):
  362|         cell = ws3.cell(1, c)
  363|         cell.font = header_font
  364|         cell.fill = red_fill
  365| 
  366|     family_groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
  367|     for r in rows:
  368|         family_groups[(r["topic"], family_key(r["doc_name"]))].append(r)
  369| 
  370|     amb_count = 0
  371|     for (topic, fam), items in sorted(family_groups.items()):
  372|         if len(items) < 2:
  373|             continue
  374|         amb_count += 1
  375|         items_s = sorted(items, key=lambda x: x["mtime"], reverse=True)
  376|         latest = items_s[0]
  377|         older = "; ".join(f"{x['doc_name']}@{x['date']}" for x in items_s[1:])
  378|         ws3.append(
  379|             [
  380|                 topic,
  381|                 fam,
  382|                 len(items),
  383|                 latest["doc_name"],
  384|                 latest["rel_path"],
  385|                 latest["date"],
  386|                 older,
  387|                 "Prefer LATEST mtime on ambiguity; verify Authority_Tier before treating as truth",
  388|             ]
  389|         )
  390|     ws3.freeze_panes = "A2"
  391|     if ws3.max_row >= 1:
  392|         ws3.auto_filter.ref = f"A1:H{ws3.max_row}"
  393|     for i, w in enumerate([28, 36, 8, 40, 60, 12, 60, 50], 1):
  394|         ws3.column_dimensions[get_column_letter(i)].width = w
  395| 
  396|     # Sheet 4: Hot recent
  397|     ws4 = wb.create_sheet("Hot_Recent_30d")
  398|     ws4.append(
  399|         [
  400|             "Topic",
  401|             "Doc_Name",
  402|             "Rel_Path",
  403|             "Last_Modified",
  404|             "Authority_Tier",
  405|             "Ref_Priority",
  406|             "Why_Hot",
  407|         ]
  408|     )
  409|     blue_fill = PatternFill("solid", fgColor="2E75B6")
  410|     for c in range(1, 8):
  411|         cell = ws4.cell(1, c)
  412|         cell.font = header_font
  413|         cell.fill = blue_fill
  414|     hot = [r for r in rows if r["freshness"] in ("TODAY/YESTERDAY", "LAST_7D", "LAST_30D")]
  415|     hot.sort(key=lambda x: x["mtime"], reverse=True)
  416|     for r in hot:
  417|         why = "mtime-bucket " + r["freshness"]
  418|         if r["authority"].startswith("TIER0"):
  419|             why += "; operating authority"
  420|         ws4.append(
  421|             [
  422|                 r["topic"],
  423|                 r["doc_name"],
  424|                 r["rel_path"],
  425|                 r["mtime_str"],
  426|                 r["authority"],
  427|                 r["ref_priority"],
  428|                 why,
  429|             ]
  430|         )
  431|     ws4.freeze_panes = "A2"
  432|     if ws4.max_row >= 1:
  433|         ws4.auto_filter.ref = f"A1:G{ws4.max_row}"
  434|     for i, w in enumerate([28, 48, 72, 18, 18, 14, 40], 1):
  435|         ws4.column_dimensions[get_column_letter(i)].width = w
  436| 
  437|     # Sheet 5: Discussion tracker
  438|     ws5 = wb.create_sheet("Discussion_Tracker")
  439|     ws5.append(
  440|         [
  441|             "Turn",
  442|             "Date",
  443|             "User_Intent_Slice",
  444|             "Topics_Engaged",
  445|             "Docs_Referenced",
  446|             "Docs_Read_This_Turn",
  447|             "Decision",
  448|             "Open_Question",
  449|             "Next_Probe",
  450|             "Status",
  451|         ]
  452|     )
  453|     green_fill = PatternFill("solid", fgColor="548235")
  454|     for c in range(1, 11):
  455|         cell = ws5.cell(1, c)
  456|         cell.font = header_font
  457|         cell.fill = green_fill
  458|     ws5.append(
  459|         [
  460|             1,
  461|             "2026-08-06",
  462|             "Pre-intent: inventory + role selection",
  463|             "ALL (index only)",
  464|             "NONE (not read)",
  465|             "NONE",
  466|             "Tracking workbook created; role=Architect/Facilitator",
  467|             "Await full user intent",
  468|             "Receive intent → map to topics/docs → propose plan discussion agenda",
  469|             "WAITING_INTENT",
  470|         ]
  471|     )
  472|     ws5.freeze_panes = "A2"
  473|     for i, w in enumerate([8, 12, 36, 28, 40, 28, 40, 36, 40, 16], 1):
  474|         ws5.column_dimensions[get_column_letter(i)].width = w
  475| 
  476|     # Sheet 6: Role protocol
  477|     ws6 = wb.create_sheet("Role_Protocol")
  478|     ws6.append(["Field", "Value"])
  479|     for c in range(1, 3):
  480|         cell = ws6.cell(1, c)
  481|         cell.font = header_font
  482|         cell.fill = header_fill
  483|     protocol = [
  484|         (
  485|             "Selected_Role",
  486|             "Architect / Discussion Facilitator (ChatGPT-Interpreter analogue in multi_llm)",
  487|         ),
  488|         (
  489|             "Why_This_Role",

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7], ?.search[4]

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


============================== PACKET D-0273#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0273#2/2 (tier D) - root scripts.governance._build_doc_tracking_index:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> collect_files -> infer_topic -> authority_hint -> freshness_bucket -> family_key
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance._build_doc_tracking_index:main  (scripts/governance/_build_doc_tracking_index.py:140-579)  [WINDOW 460-579 of a 440-line function: names defined above line 460 are out of view - list them under Need to see, do not guess]
  140| def main() -> None:
  141|     header_font = Font(bold=True, color="FFFFFF", size=11)
  142|     header_fill = PatternFill("solid", fgColor="1F4E79")
  143|     primary_fill = PatternFill("solid", fgColor="C6EFCE")
  144|     secondary_fill = PatternFill("solid", fgColor="FFEB9C")
  145|     archive_fill = PatternFill("solid", fgColor="F4B183")
  146|     today_fill = PatternFill("solid", fgColor="BDD7EE")
  ...
  460|             1,
  461|             "2026-08-06",
  462|             "Pre-intent: inventory + role selection",
  463|             "ALL (index only)",
  464|             "NONE (not read)",
  465|             "NONE",
  466|             "Tracking workbook created; role=Architect/Facilitator",
  467|             "Await full user intent",
  468|             "Receive intent → map to topics/docs → propose plan discussion agenda",
  469|             "WAITING_INTENT",
  470|         ]
  471|     )
  472|     ws5.freeze_panes = "A2"
  473|     for i, w in enumerate([8, 12, 36, 28, 40, 28, 40, 36, 40, 16], 1):
  474|         ws5.column_dimensions[get_column_letter(i)].width = w
  475| 
  476|     # Sheet 6: Role protocol
  477|     ws6 = wb.create_sheet("Role_Protocol")
  478|     ws6.append(["Field", "Value"])
  479|     for c in range(1, 3):
  480|         cell = ws6.cell(1, c)
  481|         cell.font = header_font
  482|         cell.fill = header_fill
  483|     protocol = [
  484|         (
  485|             "Selected_Role",
  486|             "Architect / Discussion Facilitator (ChatGPT-Interpreter analogue in multi_llm)",
  487|         ),
  488|         (
  489|             "Why_This_Role",
  490|             "Plan discussion + full intent incoming; structure topics, map docs, surface conflicts — do NOT execute code or deep-read yet",
  491|         ),
  492|         (
  493|             "Not_Doing",
  494|             "DeepSeek Planner decomposition until intent lands; Claude Executor code; research claims",
  495|         ),
  496|         (
  497|             "Ambiguity_Rule",
  498|             "On conflicting docs: prefer highest Authority_Tier; within same tier prefer Latest_In_Family=LATEST by mtime; if still ambiguous → surface TruthConflict, do not invent",
  499|         ),
  500|         (
  501|             "Read_Policy",
  502|             "NOT_READ until user intent names a slice; then read only PRIMARY docs for engaged topics",
  503|         ),
  504|         (
  505|             "Authority_Precedence",
  506|             "TIER0 (CLAUDE/findings/ACTIVE_VERSION) > TIER1 living > TIER2 plans/session > TIER3 analysis point-in-time > GENERATED",
  507|         ),
  508|         ("User_Bridge", "User remains principal decider; this role recommends and tracks"),
  509|         (
  510|             "Workbook_Path",
  511|             "docs/governance/DOC_TRACKING_INDEX.xlsx (+ root copy DOC_TRACKING_INDEX.xlsx)",
  512|         ),
  513|         (
  514|             "Update_Rule",
  515|             "Each discussion turn: append Discussion_Tracker row; flip Read_Status when docs are opened",
  516|         ),
  517|         (
  518|             "Proactive_Stance",
  519|             "Before each intent slice: propose 3–5 entry docs from Topic_Summary + Hot_Recent; ask 1–2 sharp probes",
  520|         ),
  521|     ]
  522|     for k, v in protocol:
  523|         ws6.append([k, v])
  524|     ws6.column_dimensions["A"].width = 24
  525|     ws6.column_dimensions["B"].width = 110
  526|     for row in ws6.iter_rows(min_row=2, max_row=ws6.max_row, min_col=1, max_col=2):
  527|         for cell in row:
  528|             cell.alignment = Alignment(wrap_text=True, vertical="top")
  529|             cell.border = thin
  530| 
  531|     # Sheet 7: Legend
  532|     ws7 = wb.create_sheet("Legend")
  533|     ws7.append(["Token", "Meaning"])
  534|     ws7["A1"].font = header_font
  535|     ws7["A1"].fill = header_fill
  536|     ws7["B1"].font = header_font
  537|     ws7["B1"].fill = header_fill
  538|     legend = [
  539|         ("PRIMARY", "Preferred reference for its family/topic (latest or only)"),
  540|         ("SECONDARY", "Valid but older sibling — use only if PRIMARY insufficient"),
  541|         ("ARCHIVE_CANDIDATE", "Superseded by newer family member — history only"),
  542|         ("TIER0_*", "Operating truth / conclusions / model registry — do not silently override"),
  543|         ("TIER1_*", "Living docs (architecture, governance, topics, closures)"),
  544|         ("TIER2_*", "Plans, programs, session logs — useful, not runtime truth"),
  545|         (
  546|             "TIER3_POINT_IN_TIME",
  547|             "Historical analysis — never treat as current state without revalidation",
  548|         ),
  549|         ("GENERATED", "Derived artifact — edit source, not this file"),
  550|         ("NOT_READ", "Content not yet loaded this conversation"),
  551|         ("Freshness buckets", "Relative to 2026-08-06 session date"),
  552|         ("Green priority cells", "PRIMARY"),
  553|         ("Yellow", "SECONDARY"),
  554|         ("Orange", "ARCHIVE_CANDIDATE"),
  555|         ("Blue priority cells", "PRIMARY + recent (7d)"),
  556|     ]
  557|     for a, b in legend:
  558|         ws7.append([a, b])
  559|     ws7.column_dimensions["A"].width = 24
  560|     ws7.column_dimensions["B"].width = 90
  561| 
  562|     out = ROOT / "docs" / "governance" / "DOC_TRACKING_INDEX.xlsx"
  563|     out.parent.mkdir(parents=True, exist_ok=True)
  564|     wb.save(out)
  565|     out2 = ROOT / "DOC_TRACKING_INDEX.xlsx"
  566|     wb.save(out2)
  567| 
  568|     print(f"TOTAL_ROWS={len(rows)}")
  569|     print(f"TOPICS={len(by_topic)}")
  570|     print(f"AMBIGUITY_FAMILIES={amb_count}")
  571|     print(f"HOT_30D={len(hot)}")
  572|     print(f"SAVED={out}")
  573|     print(f"SAVED2={out2}")
  574|     print("---TOPIC_COUNTS---")
  575|     for t in sorted(by_topic.keys()):
  576|         print(f"  {t}: {len(by_topic[t])}")
  577|     print("---TOP20_HOT---")
  578|     for r in hot[:20]:
  579|         print(f"  {r['date']} | {r['topic'][:28]:28} | {r['doc_name']}")

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7], ?.search[4]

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


============================== PACKET D-0275 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0275 (tier D) - root scripts.governance.behavioral_constant_authority_trace:_ConstantCollector.visit_Constant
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ConstantCollector.visit_Constant -> _surplus_records [i] -> _repo_pin [i] -> render_md [i]
- Called from: scripts.governance.behavioral_constant_authority_trace:main, scripts.governance.behavioral_constant_authority_trace:scan

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.behavioral_constant_authority_trace:_surplus_records  (scripts/governance/behavioral_constant_authority_trace.py:1009-1058)
 1009| def _surplus_records() -> list[dict]:
 1010|     return [
 1011|         {
 1012|             "declaration_surplus_id": "DS-001",
 1013|             "authority": "WHO",
 1014|             "path": "detection.retest.min_depth",
 1015|             "surplus_status": "PROVEN_IMPLEMENTED",
 1016|             "preserve": True,
 1017|             "surplus_description": "WHO restates CODE min_depth; no extra parameters",
 1018|         },
 1019|         {
 1020|             "declaration_surplus_id": "DS-002",
 1021|             "authority": "WHO",
 1022|             "path": "scoring.raw_formula",
 1023|             "surplus_status": "PROVEN_IMPLEMENTED",
 1024|             "preserve": True,
 1025|             "surplus_description": "WHO restates RiskScore.final weights",
 1026|         },
 1027|         {
 1028|             "declaration_surplus_id": "DS-003",
 1029|             "authority": "WHO",
 1030|             "path": "detection.retest.adaptive_ceiling",
 1031|             "surplus_status": "PROVEN_PARTIALLY_IMPLEMENTED",
 1032|             "preserve": True,
 1033|             "surplus_description": (
 1034|                 "Ceiling structure implemented via HOW keys; WHO prose numbers 0.25/0.50 "
 1035|                 "may drift from active HOW (IC-008)"
 1036|             ),
 1037|         },
 1038|         {
 1039|             "declaration_surplus_id": "DS-004",
 1040|             "authority": "HOW",
 1041|             "path": "missing keys for min_depth + risk/scoring weight vectors",
 1042|             "surplus_status": "PROVEN_NOT_IMPLEMENTED",
 1043|             "preserve": True,
 1044|             "surplus_description": "HOW ownership not implemented for CODE behavioral constants (SUR-008 gap)",
 1045|             "interpretation": "HOW missing keys — CODE has the parameters",
 1046|         },
 1047|         {
 1048|             "declaration_surplus_id": "DS-005",
 1049|             "authority": "CODE",
 1050|             "path": "dual weight vector sites",
 1051|             "surplus_status": "PROVEN_PARTIALLY_IMPLEMENTED",
 1052|             "preserve": True,
 1053|             "surplus_description": (
 1054|                 "Weight vector appears in RiskScore.final and scoring_engine defaults — "
 1055|                 "documentation under-specifies dual path"
 1056|             ),
 1057|         },
 1058|     ]

### scripts.governance.behavioral_constant_authority_trace:_repo_pin  (scripts/governance/behavioral_constant_authority_trace.py:165-177)
  165| def _repo_pin() -> str:
  166|     try:
  167|         r = subprocess.run(
  168|             ["git", "rev-parse", "HEAD"],
  169|             cwd=_REPO,
  170|             capture_output=True,
  171|             text=True,
  172|             encoding="utf-8",
  173|             errors="replace",
  174|         )
  175|         return (r.stdout or "").strip() or "unknown"
  176|     except Exception:
  177|         return "unknown"

### scripts.governance.behavioral_constant_authority_trace:render_md  (scripts/governance/behavioral_constant_authority_trace.py:1483-1559)
 1483| def render_md(doc: dict[str, Any]) -> str:
 1484|     ps = doc["population_summary"]
 1485|     lines = [
 1486|         f"# Behavioral Constant Authority Trace — Closure Pass ({doc['date']})",
 1487|         "",
 1488|         "| Field | Value |",
 1489|         "|---|---|",
 1490|         f"| Schema | `{doc['schema']}` |",
 1491|         f"| Pass | `{doc['pass_id']}` |",
 1492|         f"| Status | **{doc['status']}** |",
 1493|         f"| ACTIVE_VERSION | `{doc['active_version']}` |",
 1494|         f"| Spine modules | {ps['SPINE_MODULE_COUNT']} |",
 1495|         f"| Machine ledger | [`{JSON_PATH.name}`]({JSON_PATH.name}) |",
 1496|         "",
 1497|         "## Closure gates",
 1498|         "",
 1499|         f"- CLOSURE_SCOPE_RESOLVED = **{ps['CLOSURE_SCOPE_RESOLVED']}**",
 1500|         f"- EVERY_IN_SCOPE_ADJUDICATED = **{ps['EVERY_IN_SCOPE_ADJUDICATED']}**",
 1501|         f"- PLANS_RECERTIFIED_OR_REVISED = **{ps['PLANS_RECERTIFIED_OR_REVISED']}**",
 1502|         f"- UNPROVEN_SCOPE_COUNT = **{ps['UNPROVEN_SCOPE_COUNT']}**",
 1503|         "",
 1504|         "## Population",
 1505|         "",
 1506|         f"- RAW = {ps['RAW_CONSTANT_CANDIDATE_COUNT']}",
 1507|         f"- IN_SCOPE = {ps['IN_SCOPE_BEHAVIORAL_CONSTANT_COUNT']}",
 1508|         f"- OUT_OF_SCOPE = {ps['OUT_OF_SCOPE_COUNT']}",
 1509|         f"- DEEP_TRACED anchors = {ps['DEEP_TRACED_COUNT']}",
 1510|         f"- FULLY_ADJUDICATED = {ps['FULLY_ADJUDICATED_IN_SCOPE_COUNT']}",
 1511|         f"- SUR008_ANCHORS_FOUND = {ps['SUR008_ANCHORS_FOUND']}",
 1512|         "",
 1513|         "## Spine modules",
 1514|         "",
 1515|     ]
 1516|     for m in doc["spine_modules"]:
 1517|         lines.append(f"- `{m}`")
 1518|     lines += [
 1519|         "",
 1520|         "## Plan re-certification",
 1521|         "",
 1522|         "| Plan | Status | Notes |",
 1523|         "|---|---|---|",
 1524|     ]
 1525|     for p in doc["implementation_plans"]:
 1526|         lines.append(
 1527|             f"| {p['plan_id']} | **{p['recertification_status']}** | {p['revision_notes'][:100]}... |"
 1528|         )
 1529|     lines += [
 1530|         "",
 1531|         "## Adjudication summary",
 1532|         "",
 1533|     ]
 1534|     for k, v in doc["adjudication_summary"].items():
 1535|         lines.append(f"- {k} = {v}")
 1536|     lines += [
 1537|         "",
 1538|         "## Top findings",
 1539|         "",
 1540|     ]
 1541|     for f in doc["top_findings"]:
 1542|         lines.append(f"- **{f['id']}**: {f['finding']}")
 1543|     lines += [
 1544|         "",
 1545|         "## Unresolved gaps",
 1546|         "",
 1547|     ]
 1548|     for g in doc["unresolved_gaps"]:
 1549|         lines.append(f"- {g}")
 1550|     lines += [
 1551|         "",
 1552|         "## Next step",
 1553|         "",
 1554|         "Stop — do not implement PLAN-001..003. Next implementation (if approved) starts "
 1555|         "with RECERTIFIED PLAN-001 under §6.5 parity, then REVISED PLAN-002 covering both "
 1556|         "weight-vector CODE sites.",
 1557|         "",
 1558|     ]
 1559|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.behavioral_constant_authority_trace:_ConstantCollector._add  scripts/governance/behavioral_constant_authority_trace.py:203  `def _add(self, *, value: Any, node: ast.AST, name: str, context: str) -> None:`
TRIVIAL (omitted, <= 4 lines): _ConstantCollector.visit_Constant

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


============================== PACKET D-0277 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0277 (tier D) - root scripts.governance.behavioral_constant_authority_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> _spine_paths -> _enumerate_raw -> _ConstantCollector.__init__ -> _classify_scope -> _func_name -> _is_behavioral_func
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.behavioral_constant_authority_trace:main  (scripts/governance/behavioral_constant_authority_trace.py:1562-1590)
 1562| def main(argv: list[str] | None = None) -> int:
 1563|     ap = argparse.ArgumentParser(description=__doc__)
 1564|     ap.add_argument("--write", action="store_true")
 1565|     args = ap.parse_args(argv)
 1566|     doc = scan()
 1567|     ps = doc["population_summary"]
 1568|     print(f"status={doc['status']} pass={doc['pass_id']}")
 1569|     print(
 1570|         f"spine={ps['SPINE_MODULE_COUNT']} raw={ps['RAW_CONSTANT_CANDIDATE_COUNT']} "
 1571|         f"in={ps['IN_SCOPE_BEHAVIORAL_CONSTANT_COUNT']} out={ps['OUT_OF_SCOPE_COUNT']} "
 1572|         f"unproven={ps['UNPROVEN_SCOPE_COUNT']}"
 1573|     )
 1574|     print(
 1575|         f"adjudicated={ps['FULLY_ADJUDICATED_IN_SCOPE_COUNT']} "
 1576|         f"scope_resolved={ps['CLOSURE_SCOPE_RESOLVED']} "
 1577|         f"plans_ok={ps['PLANS_RECERTIFIED_OR_REVISED']}"
 1578|     )
 1579|     print("plans:", ", ".join(
 1580|         f"{p['plan_id']}={p['recertification_status']}" for p in doc["implementation_plans"]
 1581|     ))
 1582|     if args.write:
 1583|         JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
 1584|         JSON_PATH.write_text(
 1585|             json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
 1586|         )
 1587|         MD_PATH.write_text(render_md(doc), encoding="utf-8")
 1588|         print(f"wrote {JSON_PATH}")
 1589|         print(f"wrote {MD_PATH}")
 1590|     return 0 if doc["population_summary"]["CLOSURE_SCOPE_RESOLVED"] else 1

### scripts.governance.behavioral_constant_authority_trace:scan  (scripts/governance/behavioral_constant_authority_trace.py:1199-1480)
 1199| def scan() -> dict[str, Any]:
 1200|     from config_layer.production_config import get_active_version
 1201| 
 1202|     assert BEHAVIORAL_CONSTANT_SCOPE_RULE["frozen_before_classification"] is True
 1203| 
 1204|     spine_files = [_rel(p) for p in _spine_paths()]
 1205|     raw = _enumerate_raw()
 1206|     scoped = [_classify_scope(c) for c in raw]
 1207|     for i, c in enumerate(scoped, 1):
 1208|         c["behavioral_constant_id"] = f"BC-{i:04d}"
 1209| 
 1210|     deep = _deep_traces()
 1211|     scoped = _attach_traces(scoped, deep)
 1212| 
 1213|     in_scope = [c for c in scoped if c["scope_status"] == "IN_SCOPE"]
 1214|     out_scope = [c for c in scoped if c["scope_status"] == "OUT_OF_SCOPE"]
 1215|     unprov = [c for c in scoped if c["scope_status"] == "UNPROVEN"]
 1216| 
 1217|     surfaces = _surfaces()
 1218|     adjudications = [
 1219|         _adjudicate_one(c, surfaces, i) for i, c in enumerate(in_scope, 1)
 1220|     ]
 1221|     # Every IN_SCOPE must have adjudication
 1222|     assert len(adjudications) == len(in_scope)
 1223| 
 1224|     plans = _recertify_plans(adjudications)
 1225|     matches = _global_matches(surfaces)
 1226|     rels = _semantic_relationships()
 1227|     surplus = _surplus_records()
 1228| 
 1229|     # SUR-008 anchors
 1230|     sur008_ok = [
 1231|         {
 1232|             "requirement": "min_depth 0.1",
 1233|             "found": any(
 1234|                 c.get("anchor_id") == "SUR008_MIN_DEPTH"
 1235|                 or ("min_depth" in c.get("source_line_text", "") and c["value"] == 0.1)
 1236|                 for c in scoped
 1237|             ),
 1238|         },
 1239|         {
 1240|             "requirement": "RiskScore 0.35",
 1241|             "found": any(
 1242|                 c.get("anchor_id") == "SUR008_RISKSCORE_WEIGHT" or (
 1243|                     "RiskScore" in c["function_or_scope"] and c["value"] == 0.35
 1244|                 )
 1245|                 for c in scoped
 1246|             ),
 1247|         },
 1248|         {
 1249|             "requirement": "scoring_engine weights",
 1250|             "found": any(
 1251|                 c["file"].endswith("scoring_engine.py") and c["value"] == 0.35 for c in scoped
 1252|             ),
 1253|         },
 1254|     ]
 1255| 
 1256|     # Behavior effect counts among IN_SCOPE
 1257|     be_counts = {
 1258|         "DIRECT": 0,
 1259|         "CONDITIONAL": 0,
 1260|         "INVARIANT_ONLY": 0,
 1261|         "NO_EFFECT_PROVEN": 0,
 1262|         "UNPROVEN": 0,
 1263|     }
 1264|     for c in in_scope:
 1265|         be = c.get("behavior_effect") or "UNPROVEN"
 1266|         be_counts[be] = be_counts.get(be, 0) + 1
 1267| 
 1268|     verd = {
 1269|         "PROVEN_HOW_CANDIDATE": 0,
 1270|         "PROVEN_WHAT_FORMULA_COMPONENT": 0,
 1271|         "PROVEN_CODE_INVARIANT": 0,
 1272|         "PROVEN_DUPLICATE_RUNTIME_AUTHORITY": 0,
 1273|         "PROVEN_MISSING_CODE_IMPLEMENTATION": 0,
 1274|         "UNPROVEN": 0,
 1275|     }
 1276|     for a in adjudications:
 1277|         verd[a["verdict"]] = verd.get(a["verdict"], 0) + 1
 1278| 
 1279|     pri = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
 1280|     for a in adjudications:
 1281|         pri[a["priority"]] = pri.get(a["priority"], 0) + 1
 1282| 
 1283|     sem = {
 1284|         "PROVEN_SAME_SEMANTIC": 0,
 1285|         "PROVEN_DIFFERENT_SEMANTIC": 0,
 1286|         "PROVEN_PARTIAL_SEMANTIC_OVERLAP": 0,
 1287|         "UNPROVEN": 0,
 1288|     }
 1289|     for r in rels:
 1290|         sem[r["classification"]] = sem.get(r["classification"], 0) + 1
 1291| 
 1292|     sur_st = {
 1293|         "PROVEN_IMPLEMENTED": 0,
 1294|         "PROVEN_PARTIALLY_IMPLEMENTED": 0,
 1295|         "PROVEN_NOT_IMPLEMENTED": 0,
 1296|         "PROVEN_DIFFERENT_SEMANTIC": 0,
 1297|         "UNPROVEN": 0,
 1298|     }
 1299|     for s in surplus:
 1300|         sur_st[s["surplus_status"]] = sur_st.get(s["surplus_status"], 0) + 1
 1301| 
 1302|     # Closure gates
 1303|     spine_unproven = len(unprov)
 1304|     every_in_scope_adjudicated = len(adjudications) == len(in_scope) and all(
 1305|         a.get("verdict") for a in adjudications
 1306|     )
 1307|     # Lifecycle: RECERTIFIED (validated, awaiting implementation) → IMPLEMENTED (shipped).
 1308|     # REVISED plans stay pending design. All three states satisfy the closure gate.
 1309|     plans_recertified = all(
 1310|         p["recertification_status"] in {"RECERTIFIED", "REVISED", "IMPLEMENTED"} for p in plans
 1311|     )
 1312| 
 1313|     if spine_unproven == 0 and every_in_scope_adjudicated and plans_recertified:
 1314|         status = "COMPLETE"
 1315|     else:
 1316|         status = "COMPLETE_WITH_UNRESOLVED"
 1317| 
 1318|     unresolved = []
 1319|     if spine_unproven:
 1320|         unresolved.append(f"{spine_unproven} UNPROVEN scope candidates remain on scan set")
 1321|     if not every_in_scope_adjudicated:
 1322|         unresolved.append("not every IN_SCOPE candidate adjudicated")
 1323|     unresolved.append(
 1324|         "Deep runtime call-chain proofs limited to anchor set; residual IN_SCOPE use "
 1325|         "scope-derived DIRECT/CONDITIONAL effect tags (closure policy), not per-site "
 1326|         "mutation experiments"
 1327|     )
 1328| 
 1329|     # Compact behavioral_constants list = all IN_SCOPE with adjudication
 1330|     adj_by_cand = {a["candidate_id"]: a for a in adjudications}
 1331|     behavioral_constants = []
 1332|     for c in in_scope:
 1333|         a = adj_by_cand[c["candidate_id"]]
 1334|         behavioral_constants.append(
 1335|             {
 1336|                 "constant_id": c["behavioral_constant_id"],
 1337|                 "candidate_id": c["candidate_id"],
 1338|                 "file": c["file"],
 1339|                 "line": c["line"],
 1340|                 "value": c["value"],
 1341|                 "function_or_scope": c["function_or_scope"],
 1342|                 "scope_status": "IN_SCOPE",
 1343|                 "behavior_effect": c.get("behavior_effect"),
 1344|                 "deep_trace_ids": c.get("deep_trace_ids"),
 1345|                 "verdict": a["verdict"],
 1346|                 "priority": a["priority"],
 1347|                 "plan_id": a.get("plan_id"),
 1348|                 "adjudication_id": a["adjudication_id"],
 1349|             }
 1350|         )
 1351| 
 1352|     return {
 1353|         "schema": SCHEMA,
 1354|         "status": status,
 1355|         "trace_id": TRACE_ID,
 1356|         "pass_id": PASS_ID,
 1357|         "date": TRACE_DATE,
 1358|         "active_version": get_active_version(),
 1359|         "repository_pin": _repo_pin(),
 1360|         "authority": (
 1361|             "observational Active CRT Behavioral-Constant Closure Pass — grants no "
 1362|             "remediation, config mutation, or fourth YAML"
 1363|         ),
 1364|         "non_effects": [
 1365|             "no runtime code mutation",
 1366|             "no YAML mutation",
 1367|             "no production config mutation",
 1368|             "no formula mutation",
 1369|             "no state_contracts mutation",
 1370|             "no Phase-Topology mutation",
 1371|             "no IC-007 remediation execution",
 1372|             "no PLAN-001..003 implementation",
 1373|             "no IC-001/IC-002 cleanup",
 1374|             "no detector/guard registries",
 1375|             "no model dispatch enablement",
 1376|             "no fourth YAML",
 1377|         ],
 1378|         "behavioral_constant_scope_rule": BEHAVIORAL_CONSTANT_SCOPE_RULE,
 1379|         "spine_modules": spine_files,
 1380|         "population_summary": {
 1381|             "RAW_CONSTANT_CANDIDATE_COUNT": len(raw),
 1382|             "IN_SCOPE_BEHAVIORAL_CONSTANT_COUNT": len(in_scope),
 1383|             "OUT_OF_SCOPE_COUNT": len(out_scope),
 1384|             "UNPROVEN_SCOPE_COUNT": len(unprov),
 1385|             "DEEP_TRACED_COUNT": len(deep),
 1386|             "FULLY_ADJUDICATED_IN_SCOPE_COUNT": len(adjudications),
 1387|             "SPINE_MODULE_COUNT": len(spine_files),
 1388|             "SUR008_ANCHORS_FOUND": all(x["found"] for x in sur008_ok),
 1389|             "sur008_anchor_checks": sur008_ok,
 1390|             "CLOSURE_SCOPE_RESOLVED": spine_unproven == 0,
 1391|             "EVERY_IN_SCOPE_ADJUDICATED": every_in_scope_adjudicated,
 1392|             "PLANS_RECERTIFIED_OR_REVISED": plans_recertified,
 1393|         },
 1394|         "raw_candidates": scoped,
 1395|         "behavioral_constants": behavioral_constants,
 1396|         "runtime_traces": deep,
 1397|         "authority_matches": matches,
 1398|         "semantic_relationships": rels,
 1399|         "declaration_surplus_records": surplus,
 1400|         "provenance_records": [
 1401|             {
 1402|                 "provenance_question": "Dual path for 0.35/0.25/0.20/0.20 weights?",
 1403|                 "evidence_source": "scoring_engine.py + crt_engine_v2 RiskScore.final",
 1404|                 "evidence": "Both hold same default weight vector; different component math",
 1405|                 "conclusion": "PROVEN_PARTIAL_SEMANTIC_OVERLAP + dual CODE authority for vector",
 1406|                 "proof_status": "PROVEN",
 1407|             },
 1408|             {
 1409|                 "provenance_question": "IC-007 min_depth HOW candidate still valid after closure?",
 1410|                 "evidence_source": "closure scan + try_expansion_to_retest",
 1411|                 "evidence": "Still CODE-only floor; no HOW key; WHO prose implemented",
 1412|                 "conclusion": "PLAN-001 RECERTIFIED",
 1413|                 "proof_status": "PROVEN",
 1414|             },
 1415|         ],
 1416|         "authority_adjudications": adjudications,
 1417|         "implementation_plans": plans,
 1418|         "priority_summary": pri,
 1419|         "behavior_effect_summary": be_counts,
 1420|         "match_surface_summary": {
 1421|             "WHAT_MATCH_COUNT": sum(1 for m in matches if m["surface"] == "WHAT"),
 1422|             "WHO_MATCH_COUNT": sum(1 for m in matches if m["surface"] == "WHO"),
 1423|             "HOW_MATCH_COUNT": sum(1 for m in matches if m["surface"] == "HOW"),
 1424|             "CODE_MATCH_COUNT": sum(1 for m in matches if m["surface"] == "CODE"),
 1425|         },
 1426|         "semantic_summary": sem,
 1427|         "surplus_summary": {"DECLARATION_SURPLUS_COUNT": len(surplus), **sur_st},
 1428|         "adjudication_summary": verd,
 1429|         "implementation_plan_count": len(plans),
 1430|         "unresolved_gaps": unresolved,
 1431|         "invariants": {
 1432|             "NO_FOURTH_YAML": True,
 1433|             "RUNTIME_CODE_UNCHANGED": True,
 1434|             "YAML_UNCHANGED": True,
 1435|             "PRODUCTION_CONFIG_UNCHANGED": True,
 1436|             "FORMULAS_UNCHANGED": True,
 1437|             "STATE_CONTRACTS_UNCHANGED": True,
 1438|             "PHASE_TOPOLOGY_UNCHANGED": True,
 1439|             "IC001_IC002_NOT_EXECUTED": True,
 1440|             "DETECTOR_GUARD_REGISTRIES_NOT_ADDED": True,
 1441|             "MODEL_DISPATCH_NOT_ENABLED": True,
 1442|             "IC007_REMEDIATION_NOT_EXECUTED": True,
 1443|             "PLANS_NOT_IMPLEMENTED": True,
 1444|         },
 1445|         "top_findings": [
 1446|             {
 1447|                 "id": "FND-CL-001",
 1448|                 "finding": (
 1449|                     "Closure resolves spine AST candidates to IN/OUT without residual UNPROVEN "
 1450|                     f"on the declared module set (UNPROVEN_SCOPE_COUNT={len(unprov)})."
 1451|                 ),
 1452|                 "priority": "P1",
 1453|             },
 1454|             {
 1455|                 "id": "FND-CL-002",
 1456|                 "finding": (
 1457|                     "PLAN-001 RECERTIFIED for min_depth→HOW; PLAN-002 REVISED for dual-path "
 1458|                     "weight vector (RiskScore.final + scoring_engine defaults); PLAN-003 REVISED "
 1459|                     "to batch remaining HOW candidates."
 1460|                 ),
 1461|                 "priority": "P1",
 1462|             },
 1463|             {
 1464|                 "id": "FND-CL-003",
 1465|                 "finding": (
 1466|                     "Weight vector (0.35,0.25,0.20,0.20) has PROVEN_PARTIAL_SEMANTIC_OVERLAP "
 1467|                     "across two CODE runtime paths; conf_weights remains PROVEN_DIFFERENT_SEMANTIC."
 1468|                 ),
 1469|                 "priority": "P1",
 1470|             },
 1471|             {
 1472|                 "id": "FND-CL-004",
 1473|                 "finding": (
 1474|                     f"Every IN_SCOPE candidate (n={len(in_scope)}) has authority adjudication; "
 1475|                     f"summary={verd}"
 1476|                 ),
 1477|                 "priority": "P1",
 1478|             },
 1479|         ],
 1480|     }

### scripts.governance.behavioral_constant_authority_trace:_spine_paths  (scripts/governance/behavioral_constant_authority_trace.py:180-186)
  180| def _spine_paths() -> list[Path]:
  181|     out = []
  182|     for rel in _SPINE_REL_PATHS:
  183|         p = _REPO / rel
  184|         if p.is_file():
  185|             out.append(p)
  186|     return out

### scripts.governance.behavioral_constant_authority_trace:_enumerate_raw  (scripts/governance/behavioral_constant_authority_trace.py:287-300)
  287| def _enumerate_raw() -> list[dict[str, Any]]:
  288|     raw: list[dict[str, Any]] = []
  289|     for path in _spine_paths():
  290|         src = path.read_text(encoding="utf-8")
  291|         try:
  292|             tree = ast.parse(src, filename=str(path))
  293|         except SyntaxError:
  294|             continue
  295|         col = _ConstantCollector(path, src)
  296|         col.visit(tree)
  297|         raw.extend(col.candidates)
  298|     for i, c in enumerate(raw, 1):
  299|         c["candidate_id"] = f"BC-RAW-{i:04d}"
  300|     return raw

### scripts.governance.behavioral_constant_authority_trace:_ConstantCollector.__init__  (scripts/governance/behavioral_constant_authority_trace.py:192-198)
  192|     def __init__(self, file_path: Path, source: str) -> None:
  193|         self.file_path = file_path
  194|         self.lines = source.splitlines()
  195|         self.func_stack: list[str] = []
  196|         self.class_stack: list[str] = []
  197|         self.candidates: list[dict[str, Any]] = []
  198|         self._seen: set[tuple[int, str, str]] = set()

### scripts.governance.behavioral_constant_authority_trace:_classify_scope  (scripts/governance/behavioral_constant_authority_trace.py:314-512)
  314| def _classify_scope(c: dict[str, Any]) -> dict[str, Any]:
  315|     """Resolve IN_SCOPE | OUT_OF_SCOPE for spine candidates (no UNPROVEN on spine)."""
  316|     scope = c["function_or_scope"]
  317|     fname = _func_name(scope)
  318|     line = c.get("source_line_text", "")
  319|     val = c["value"]
  320|     ctx = c["AST_context"]
  321|     fpath = c["file"]
  322|     out = dict(c)
  323| 
  324|     def done(status: str, reason: str, **extra: Any) -> dict[str, Any]:
  325|         out["scope_status"] = status
  326|         out["scope_reason"] = reason
  327|         out.update(extra)
  328|         return out
  329| 
  330|     # 1) Logging / display
  331|     if any(x in line for x in ("log.", "logger", "debug(", "info(", "warning(", "error(", "print(")):
  332|         if not any(x in line for x in ("if ", "return ", "min_depth", "score", "threshold", "*")):
  333|             return done(
  334|                 "OUT_OF_SCOPE",
  335|                 "logging/display context",
  336|                 reachable_from_active_runtime=False,
  337|                 possible_behavioral_effect=None,
  338|             )
  339| 
  340|     # 2) CRTConfig dataclass defaults → HOW seed surface (not CODE-only hardcode class)
  341|     if "CRTConfig" in scope and ctx in (
  342|         "ann_assign_default",
  343|         "assign_attr",
  344|         "function_default",
  345|         "function_default_container",
  346|         "container_literal",
  347|     ):
  348|         return done(
  349|             "OUT_OF_SCOPE",
  350|             "CRTConfig field default — HOW seed when production-loaded (not CODE-only hardcode)",
  351|             reachable_from_active_runtime=True,
  352|             reachability_evidence="ConfigBuilder/production_config merge into CRTConfig",
  353|             possible_behavioral_effect="HOW seed if not overridden",
  354|             authority_hint="HOW_SEED",
  355|         )
  356| 
  357|     # 3) HOW transport reads
  358|     if re.search(r"self\.config\.|config\.[A-Za-z_]", line) and "arg_default" not in c["literal_or_constant_name"]:
  359|         # literal beside config read often clamp — still may be CODE constant
  360|         if "self.config." in line and val in (0, 0.0, 1, 1.0) and any(
  361|             x in line for x in ("min(", "max(", "or ", "if ")
  362|         ):
  363|             return done(
  364|                 "OUT_OF_SCOPE",
  365|                 "identity clamp beside HOW config transport",
  366|                 reachable_from_active_runtime=True,
  367|                 possible_behavioral_effect=None,
  368|             )
  369| 
  370|     # 4) Index / loop counters
  371|     if isinstance(val, int) and val in range(0, 32):
  372|         if re.search(r"for |range\(|enumerate|\[-?\d+\]|split\(|\[0\]|\[1\]|\[2\]", line):
  373|             return done(
  374|                 "OUT_OF_SCOPE",
  375|                 "loop/index/structural integer",
  376|                 reachable_from_active_runtime=True,
  377|                 possible_behavioral_effect=None,
  378|             )
  379| 
  380|     # 5) WHAT math modules — formula identities (FM-owned), not HOW thresholds
  381|     if fpath in _WHAT_MATH_FILES:
  382|         return done(
  383|             "OUT_OF_SCOPE",
  384|             "WHAT formula/math module constant — geometric identity surface (not HOW threshold class)",
  385|             reachable_from_active_runtime=True,
  386|             reachability_evidence=f"{fpath} on CRT feature path",
  387|             possible_behavioral_effect="formula identity (WHAT)",
  388|             authority_hint="WHAT_MATH",
  389|         )
  390| 
  391|     # 6) SUR-008 anchors → IN_SCOPE
  392|     if "min_depth" in line and val == 0.1:
  393|         return done(
  394|             "IN_SCOPE",
  395|             "retest min_depth 0.1*ATR — state transition floor",
  396|             reachable_from_active_runtime=True,
  397|             reachability_evidence="try_expansion_to_retest",
  398|             possible_behavioral_effect="EXPANSION→RETEST eligibility",
  399|             sur008_anchor=True,
  400|             anchor_id="SUR008_MIN_DEPTH",
  401|         )
  402|     if "RiskScore" in scope and fname == "final" and val in (0.35, 0.25, 0.2, 0.20):
  403|         return done(
  404|             "IN_SCOPE",
  405|             "RiskScore.final composite weight",
  406|             reachable_from_active_runtime=True,
  407|             reachability_evidence="UltronRiskEngine.compute_score → RiskScore.final",
  408|             possible_behavioral_effect="score; sizing",
  409|             sur008_anchor=True,
  410|             anchor_id="SUR008_RISKSCORE_WEIGHT",
  411|         )
  412|     if fpath.endswith("scoring_engine.py") and (
  413|         "score_weights" in c["literal_or_constant_name"]
  414|         or (ctx in ("function_default", "function_default_container") and val in (0.35, 0.25, 0.2, 0.20, 0.05))
  415|         or (fname == "compute_scores" and val in (0.35, 0.25, 0.2, 0.20, 0.7, 0.5, 0.04, 2.0, 1.0, 0.0))
  416|     ):
  417|         if val in (0.0, 1.0) and any(x in line for x in ("return 0", "return 1", "min(", "max(")):
  418|             return done(
  419|                 "OUT_OF_SCOPE",
  420|                 "identity 0/1 bound in scoring_engine",
  421|                 reachable_from_active_runtime=True,
  422|                 possible_behavioral_effect=None,
  423|             )
  424|         return done(
  425|             "IN_SCOPE",
  426|             "engines.scoring_engine CRT score path constant",
  427|             reachable_from_active_runtime=True,
  428|             reachability_evidence="EngineRunner → engines.crt_engine.compute → compute_scores",
  429|             possible_behavioral_effect="fusion CRT score",
  430|             sur008_anchor=(val in (0.35, 0.25, 0.2, 0.20)),
  431|             anchor_id="SUR008_SCORING_ENGINE_WEIGHT" if val in (0.35, 0.25, 0.2, 0.20) else None,
  432|         )
  433| 
  434|     # 7) market_router profile numbers — behavioral per-instrument CODE profiles
  435|     if fpath.endswith("market_router.py") and isinstance(val, float):
  436|         return done(
  437|             "IN_SCOPE",
  438|             "market_router profile numeric — CODE-held instrument profile (feeds ConfigBuilder base)",
  439|             reachable_from_active_runtime=True,
  440|             reachability_evidence="ConfigBuilder.build → get_crt_config profiles",
  441|             possible_behavioral_effect="CRTConfig base before production overrides",
  442|         )
  443| 
  444|     # 8) Behavioral functions with non-identity floats
  445|     if _is_behavioral_func(scope):
  446|         if isinstance(val, float) and val not in (0.0, 1.0):
  447|             return done(
  448|                 "IN_SCOPE",
  449|                 f"non-identity float in behavioral function {fname}",
  450|                 reachable_from_active_runtime=True,
  451|                 reachability_evidence=f"spine module {fpath} :: {scope}",
  452|                 possible_behavioral_effect="score/guard/plan/risk parameter",
  453|             )
  454|         if isinstance(val, int) and val not in (0, 1) and any(
  455|             x in line.lower() for x in ("ttl", "age", "candle", "band", "tier", "minute", "hour", "day", "max_", "min_")
  456|         ):
  457|             return done(
  458|                 "IN_SCOPE",
  459|                 f"TTL/age/band integer in behavioral function {fname}",
  460|                 reachable_from_active_runtime=True,
  461|                 reachability_evidence=f"{fpath}::{scope}",
  462|                 possible_behavioral_effect="TTL/band threshold",
  463|             )
  464|         if val in (0, 0.0, 1, 1.0):
  465|             return done(
  466|                 "OUT_OF_SCOPE",
  467|                 "identity 0/1 in behavioral function (clamp/flag bound)",
  468|                 reachable_from_active_runtime=True,
  469|                 possible_behavioral_effect=None,
  470|             )
  471| 
  472|     # 9) Trade / EngineState structural defaults that size risk
  473|     if "risk_pct" in c["literal_or_constant_name"] or (
  474|         "Trade" in scope and "risk" in line.lower() and isinstance(val, float)
  475|     ):
  476|         return done(
  477|             "IN_SCOPE",
  478|             "trade risk_pct default",
  479|             reachable_from_active_runtime=True,
  480|             reachability_evidence=scope,
  481|             possible_behavioral_effect="position sizing",
  482|         )
  483| 
  484|     # 10) production_config / config_builder coercions — usually structural
  485|     if fpath.endswith(("production_config.py", "config_builder.py")):
  486|         return done(
  487|             "OUT_OF_SCOPE",
  488|             "config loader structural constant (not CRT detector/score hardcode)",
  489|             reachable_from_active_runtime=True,
  490|             possible_behavioral_effect=None,
  491|             authority_hint="LOADER_STRUCTURAL",
  492|         )
  493| 
  494|     # 11) Remaining floats on spine → IN_SCOPE (parameter-like residual)
  495|     if isinstance(val, float):
  496|         return done(
  497|             "IN_SCOPE",
  498|             "spine residual float — treated as behavior-bearing under closure resolution policy",
  499|             reachable_from_active_runtime=True,
  500|             reachability_evidence=f"{fpath}:{c['line']} {scope}",
  501|             possible_behavioral_effect="possible score/threshold/size effect",
  502|             closure_resolved=True,
  503|         )
  504| 
  505|     # 12) Remaining ints on spine → OUT (structural)
  506|     return done(
  507|         "OUT_OF_SCOPE",
  508|         "spine residual integer resolved as structural/non-behavioral under closure policy",
  509|         reachable_from_active_runtime=True,
  510|         possible_behavioral_effect=None,
  511|         closure_resolved=True,
  512|     )
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.behavioral_constant_authority_trace:render_md  scripts/governance/behavioral_constant_authority_trace.py:1483  `def render_md(doc: dict[str, Any]) -> str:`
- scripts.governance.behavioral_constant_authority_trace:_rel  scripts/governance/behavioral_constant_authority_trace.py:151  `def _rel(p: Path) -> str:`
- scripts.governance.behavioral_constant_authority_trace:_deep_traces  scripts/governance/behavioral_constant_authority_trace.py:517  `def _deep_traces() -> list[dict[str, Any]]:`
- scripts.governance.behavioral_constant_authority_trace:_attach_traces  scripts/governance/behavioral_constant_authority_trace.py:687  `def _attach_traces(scoped: list[dict], deep: list[dict]) -> list[dict]:`
- scripts.governance.behavioral_constant_authority_trace:_surfaces  scripts/governance/behavioral_constant_authority_trace.py:717  `def _surfaces() -> dict[str, Any]:`
- scripts.governance.behavioral_constant_authority_trace:_adjudicate_one  scripts/governance/behavioral_constant_authority_trace.py:753  `def _adjudicate_one(c: dict[str, Any], surfaces: dict, idx: int) -> dict[str, Any]:`  - Full authority adjudication for one IN_SCOPE candidate.
- scripts.governance.behavioral_constant_authority_trace:_recertify_plans  scripts/governance/behavioral_constant_authority_trace.py:1061  `def _recertify_plans(adjudications: list[dict]) -> list[dict]:`  - Re-certify or revise PLAN-001..003 from closure evidence.
- scripts.governance.behavioral_constant_authority_trace:_global_matches  scripts/governance/behavioral_constant_authority_trace.py:883  `def _global_matches(surfaces: dict) -> list[dict]:`  - Cross-surface matches for SUR-008 anchors (proof ledger).
- scripts.governance.behavioral_constant_authority_trace:_semantic_relationships  scripts/governance/behavioral_constant_authority_trace.py:951  `def _semantic_relationships() -> list[dict]:`
- scripts.governance.behavioral_constant_authority_trace:_surplus_records  scripts/governance/behavioral_constant_authority_trace.py:1009  `def _surplus_records() -> list[dict]:`
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- scripts.governance.behavioral_constant_authority_trace:_repo_pin  scripts/governance/behavioral_constant_authority_trace.py:165  `def _repo_pin() -> str:`
TRIVIAL (omitted, <= 4 lines): _func_name, _is_behavioral_func

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


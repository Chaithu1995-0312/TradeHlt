EPIC-86 TIER D batch 35 (wave D1): 2 flows, ~874 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0223 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0223 (tier D) - root scripts.analysis.xauusd_corpus_timestamp_gap_analysis:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_session_calendar -> _parse_known_gaps -> load_corpus -> analyze_gaps -> classify_missing_slot -> _in_known_gap -> _is_holiday_date
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:main  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:414-613)
  414| def main() -> int:
  415|     sc = _load_session_calendar()
  416|     holidays = set(sc.get("holidays") or [])
  417|     known_gaps = _parse_known_gaps(sc, SYMBOL)
  418| 
  419|     loaded = {}
  420|     for cid, path in CORPORA.items():
  421|         if not path.is_file():
  422|             loaded[cid] = {"error": f"missing: {path}"}
  423|             continue
  424|         loaded[cid] = load_corpus(path)
  425| 
  426|     root = loaded["C-ROOT-EXTENDED"]
  427|     legacy = loaded["C-PINNED-LEGACY"]
  428|     quarantine = loaded.get("C-QUARANTINE-TWIN")
  429| 
  430|     gap_root = analyze_gaps(root, sc, holidays, known_gaps)
  431|     gap_legacy = analyze_gaps(legacy, sc, holidays, known_gaps)
  432|     compare = compare_corpora(root, legacy)
  433| 
  434|     q_note = None
  435|     if isinstance(quarantine, dict) and "sha256" in quarantine:
  436|         q_note = {
  437|             "path": quarantine["path"],
  438|             "sha256": quarantine["sha256"],
  439|             "byte_identical_to_root": quarantine["sha256"] == root["sha256"],
  440|             "n_rows": quarantine["n_rows"],
  441|         }
  442| 
  443|     report = {
  444|         "_doc": "Deterministic XAUUSD M15 dual-corpus timestamp/gap/overlap analysis. Computed from raw CSV bytes; not inferred from closure report row counts.",
  445|         "generated_at_utc": datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
  446|         "symbol": SYMBOL,
  447|         "bar_minutes": 15,
  448|         "calendar_source": "configs/production/v2_multi_2026_04.json dataset_integrity.session_calendar",
  449|         "n_holidays_in_config": len(holidays),
  450|         "n_known_gap_ranges_applicable": len(known_gaps),
  451|         "classification_rules": {
  452|             "WEEKEND_SESSION_CLOSE": "Fri>=close_hour, Sat all, Sun<open_hour (config weekday_*)",
  453|             "HOLIDAY": "timestamp date in session_calendar.holidays",
  454|             "KNOWN_GAP": "timestamp in known_gaps half-open range (symbol-scoped or global)",
  455|             "DAILY_BREAK": "hour in weekday_daily_break_hours (config; often empty for this broker)",
  456|             "OBSERVED_MIDNIGHT_ROLLOVER": "Mon–Fri hour 00 (measured 23:45→01:00 = 75m on both corpora)",
  457|             "CONFIG_OPEN_NO_BAR": "Sun 22–23: config session open, corpus never has bars (open Mon 01:00)",
  458|             "UNEXPLAINED": "residual mid-session holes after config + observed broker patterns",
  459|         },
  460|         "corpora": {
  461|             "C-ROOT-EXTENDED": strip_heavy(root),
  462|             "C-PINNED-LEGACY": strip_heavy(legacy),
  463|             "C-QUARANTINE-TWIN": q_note,
  464|         },
  465|         "gaps": {
  466|             "C-ROOT-EXTENDED": gap_root,
  467|             "C-PINNED-LEGACY": gap_legacy,
  468|         },
  469|         "overlap": compare,
  470|         "verdicts": {
  471|             "C-ROOT-EXTENDED": verdict_for("C-ROOT-EXTENDED", gap_root, compare),
  472|             "C-PINNED-LEGACY": verdict_for("C-PINNED-LEGACY", gap_legacy, compare),
  473|             "PAIR": verdict_for("PAIR", gap_root, compare),
  474|         },
  475|     }
  476| 
  477|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  478|     OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
  479| 
  480|     # Markdown summary
  481|     def _md() -> str:
  482|         vr, vl, vp = report["verdicts"]["C-ROOT-EXTENDED"], report["verdicts"]["C-PINNED-LEGACY"], report["verdicts"]["PAIR"]
  483|         gr, gl = gap_root, gap_legacy
  484|         lines = [
  485|             "# XAUUSD M15 Corpus Timestamp / Gap / Overlap Report",
  486|             "",
  487|             f"Generated (UTC): `{report['generated_at_utc']}`",
  488|             "",
  489|             "Computed from **raw CSV bytes** (`data/XAUUSD_M15.csv` + `data/mt5/XAUUSD_M15.csv`).",
  490|             "Machine twin: `reports/xauusd_m15_corpus_timestamp_gap_report.json`.",
  491|             "",
  492|             "## Identity",
  493|             "",
  494|             "| Corpus | Path | SHA-256 prefix | Rows | Unique ts | First | Last |",
  495|             "|---|---|---|---:|---:|---|---|",
  496|         ]
  497|         for cid in ("C-ROOT-EXTENDED", "C-PINNED-LEGACY"):
  498|             c = report["corpora"][cid]
  499|             lines.append(
  500|                 f"| `{cid}` | `{c['path']}` | `{c['sha256'][:16]}…` | {c['n_rows']} | "
  501|                 f"{c['n_unique_timestamps']} | {c['first_timestamp']} | {c['last_timestamp']} |"
  502|             )
  503|         if q_note:
  504|             lines += [
  505|                 "",
  506|                 f"Quarantine twin: `{q_note['path']}` sha `{q_note['sha256'][:16]}…` "
  507|                 f"byte_identical_to_root={q_note['byte_identical_to_root']}.",
  508|             ]
  509|         lines += [
  510|             "",
  511|             "## Per-corpus integrity",
  512|             "",
  513|             "| Metric | Root extended | Legacy pinned |",
  514|             "|---|---:|---:|",
  515|             f"| duplicate timestamps | {root['duplicate_timestamp_count']} | {legacy['duplicate_timestamp_count']} |",
  516|             f"| out-of-order adjacent pairs | {root['out_of_order_adjacent_pairs']} | {legacy['out_of_order_adjacent_pairs']} |",
  517|             f"| wall-clock missing 15m slots | {gr['n_missing_15m_slots_wall_clock']} | {gl['n_missing_15m_slots_wall_clock']} |",
  518|             f"| residual UNEXPLAINED missing slots | {gr['n_unexplained_missing_slots']} | {gl['n_unexplained_missing_slots']} |",
  519|             f"| config+broker-pattern explained slots | {gr['n_expected_closure_missing_slots']} | {gl['n_expected_closure_missing_slots']} |",
  520|             f"| config-only explained slots | {gr['n_config_explained_only']} | {gl['n_config_explained_only']} |",
  521|             f"| broker-pattern explained slots | {gr['n_broker_pattern_explained']} | {gl['n_broker_pattern_explained']} |",
  522|             f"| residual unexplained gap events | {gr['n_unexplained_gap_events']} | {gl['n_unexplained_gap_events']} |",
  523|             f"| long residual unexplained (≥4 bars) | {gr['n_long_intraday_unexplained']} | {gl['n_long_intraday_unexplained']} |",
  524|             f"| weekend bars present | {gr['weekend_bars_present']} | {gl['weekend_bars_present']} |",
  525|             f"| partial weekday days | {len(gr['partial_weekday_days'])} | {len(gl['partial_weekday_days'])} |",
  526|             "",
  527|             "### Missing-slot class counts (root)",
  528|             "",
  529|             "```json",
  530|             json.dumps(gr["missing_slot_class_counts"], indent=2),
  531|             "```",
  532|             "",
  533|             "### Missing-slot class counts (legacy)",
  534|             "",
  535|             "```json",
  536|             json.dumps(gl["missing_slot_class_counts"], indent=2),
  537|             "```",
  538|             "",
  539|             "### Delta histogram (root, labeled top)",
  540|             "",
  541|             "```json",
  542|             json.dumps(root["delta_histogram_labeled"], indent=2),
  543|             "```",
  544|             "",
  545|             "### Delta histogram (legacy, labeled top)",
  546|             "",
  547|             "```json",
  548|             json.dumps(legacy["delta_histogram_labeled"], indent=2),
  549|             "```",
  550|             "",
  551|             "## Overlap / extension",
  552|             "",
  553|             f"- Shared timestamps: **{compare['n_overlap_timestamps']}**",
  554|             f"- Only in root: **{compare['n_only_in_root']}** "
  555|             f"(after legacy last: **{compare['n_rows_added_after_legacy_last']}**; "
  556|             f"inside legacy window: **{compare['n_only_root_inside_legacy_window']}**)",
  557|             f"- Only in legacy: **{compare['n_only_in_legacy']}** "
  558|             f"(inside root window: **{compare['n_only_legacy_inside_root_window']}**)",
  559|             f"- OHLCV mismatches on shared ts (sample size): "
  560|             f"**{compare['n_ohlcv_mismatches_on_shared_ts']}**",
  561|             f"- Extension range: `{compare['extension_first']}` → `{compare['extension_last']}`",
  562|             "",
  563|             "## Verdicts",
  564|             "",
  565|             f"- **C-ROOT-EXTENDED:** `{vr}`",
  566|             f"- **C-PINNED-LEGACY:** `{vl}`",
  567|             f"- **PAIR:** `{vp}`",
  568|             "",
  569|             "### Verdict grammar",
  570|             "",
  571|             "- `COMPLETE_15M_SEQUENCE` — zero wall-clock missing 15m slots",
  572|             "- `EXPECTED_MARKET_CLOSURES_ONLY` — every missing slot is weekend/holiday/daily-break/known_gap",
  573|             "- `UNEXPLAINED_MISSING_BARS` — ≥1 missing slot not explained by calendar rules",
  574|             "- `CORPUS_DIVERGENCE` — hashes differ and/or timestamp/OHLCV set differs",
  575|             "",
  576|             "## Top unexplained gap events (root)",
  577|             "",
  578|         ]
  579|         for g in gr["unexplained_gap_events"][:15]:
  580|             lines.append(
  581|                 f"- `{g['from']}` → `{g['to']}` "
  582|                 f"({g['span_minutes']}m, {g['missing_15m_slots']} slots) "
  583|                 f"classes={g['class_counts']}"
  584|             )
  585|         if not gr["unexplained_gap_events"]:
  586|             lines.append("- *(none)*")
  587|         lines += [
  588|             "",
  589|             "## Top unexplained gap events (legacy)",
  590|             "",
  591|         ]
  592|         for g in gl["unexplained_gap_events"][:15]:
  593|             lines.append(
  594|                 f"- `{g['from']}` → `{g['to']}` "
  595|                 f"({g['span_minutes']}m, {g['missing_15m_slots']} slots) "
  596|                 f"classes={g['class_counts']}"
  597|             )
  598|         if not gl["unexplained_gap_events"]:
  599|             lines.append("- *(none)*")
  600|         lines += ["", "---", "", "Authority: analysis/evidence only. Grants no corpus promotion.", ""]
  601|         return "\n".join(lines)
  602| 
  603|     OUT_MD.write_text(_md(), encoding="utf-8")
  604|     print(f"Wrote {OUT_JSON}")
  605|     print(f"Wrote {OUT_MD}")
  606|     print("ROOT verdict:", report["verdicts"]["C-ROOT-EXTENDED"])
  607|     print("LEGACY verdict:", report["verdicts"]["C-PINNED-LEGACY"])
  608|     print("PAIR verdict:", report["verdicts"]["PAIR"])
  609|     print("Root unexplained slots:", gap_root["n_unexplained_missing_slots"])
  610|     print("Legacy unexplained slots:", gap_legacy["n_unexplained_missing_slots"])
  611|     print("Only root / only legacy:", compare["n_only_in_root"], compare["n_only_in_legacy"])
  612|     print("Extension rows:", compare["n_rows_added_after_legacy_last"])
  613|     return 0

### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:_parse_known_gaps  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:46-55)
   46| def _parse_known_gaps(sc: dict, symbol: str) -> list[tuple[datetime, datetime, str]]:
   47|     out = []
   48|     for e in sc.get("known_gaps") or []:
   49|         sym = e.get("symbol")
   50|         if sym is not None and sym != symbol:
   51|             continue
   52|         lo = datetime.fromisoformat(e["from"])
   53|         hi = datetime.fromisoformat(e["to"])
   54|         out.append((lo, hi, e.get("reason", "")))
   55|     return out

### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:load_corpus  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:129-200)
  129| def load_corpus(path: Path) -> dict:
  130|     rows = []
  131|     with open(path, "r", encoding="utf-8", newline="") as f:
  132|         header = f.readline().strip().split(",")
  133|         header_l = [h.strip().lower() for h in header]
  134|         # tolerate Timestamp etc.
  135|         ts_idx = next(i for i, h in enumerate(header_l) if h in ("timestamp", "time", "datetime", "date"))
  136|         o_idx = header_l.index("open")
  137|         h_idx = header_l.index("high")
  138|         l_idx = header_l.index("low")
  139|         c_idx = header_l.index("close")
  140|         v_idx = header_l.index("volume")
  141|         for line_no, line in enumerate(f, start=2):
  142|             line = line.strip()
  143|             if not line:
  144|                 continue
  145|             parts = line.split(",")
  146|             ts = parse_ohlcv_timestamp(parts[ts_idx])
  147|             rows.append({
  148|                 "ts": ts,
  149|                 "open": parts[o_idx],
  150|                 "high": parts[h_idx],
  151|                 "low": parts[l_idx],
  152|                 "close": parts[c_idx],
  153|                 "volume": parts[v_idx],
  154|                 "line": line_no,
  155|             })
  156|     ts_list = [r["ts"] for r in rows]
  157|     ts_set = set(ts_list)
  158|     dup_counts = Counter(ts_list)
  159|     duplicates = sorted(t for t, n in dup_counts.items() if n > 1)
  160|     out_of_order = 0
  161|     for a, b in zip(ts_list, ts_list[1:]):
  162|         if b < a:
  163|             out_of_order += 1
  164|     deltas = []
  165|     for a, b in zip(ts_list, ts_list[1:]):
  166|         if b >= a:
  167|             deltas.append(int((b - a).total_seconds()))
  168|     delta_hist = Counter(deltas)
  169|     # human labels for common intervals
  170|     def _label(sec: int) -> str:
  171|         if sec % 60:
  172|             return f"{sec}s"
  173|         m = sec // 60
  174|         if m < 60:
  175|             return f"{m}m"
  176|         if m % 60 == 0:
  177|             return f"{m // 60}h"
  178|         return f"{m}m"
  179| 
  180|     delta_hist_labeled = {
  181|         _label(k): v for k, v in sorted(delta_hist.items(), key=lambda x: (-x[1], x[0]))
  182|     }
  183| 
  184|     return {
  185|         "path": str(path.relative_to(ROOT)).replace("\\", "/"),
  186|         "sha256": _sha256(path),
  187|         "n_rows": len(rows),
  188|         "n_unique_timestamps": len(ts_set),
  189|         "first_timestamp": ts_list[0].isoformat(sep=" ") if ts_list else None,
  190|         "last_timestamp": ts_list[-1].isoformat(sep=" ") if ts_list else None,
  191|         "duplicate_timestamp_count": len(duplicates),
  192|         "duplicate_timestamps_sample": [t.isoformat(sep=" ") for t in duplicates[:20]],
  193|         "out_of_order_adjacent_pairs": out_of_order,
  194|         "delta_seconds_histogram": {str(k): v for k, v in sorted(delta_hist.items())},
  195|         "delta_histogram_labeled": delta_hist_labeled,
  196|         "rows": rows,
  197|         "ts_list": ts_list,
  198|         "ts_set": ts_set,
  199|         "by_ts": {r["ts"]: r for r in rows},
  200|     }

### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:analyze_gaps  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:203-320)
  203| def analyze_gaps(corpus: dict, sc: dict, holidays: set[str], known_gaps) -> dict:
  204|     ts_list = corpus["ts_list"]
  205|     if len(ts_list) < 2:
  206|         return {"error": "too few rows"}
  207|     first, last = ts_list[0], ts_list[-1]
  208|     present = corpus["ts_set"]
  209| 
  210|     # Full 15m grid (wall-clock, not session-filtered) — every missing slot listed
  211|     missing_all: list[datetime] = []
  212|     t = first
  213|     while t <= last:
  214|         if t not in present:
  215|             missing_all.append(t)
  216|         t += BAR
  217| 
  218|     class_counts: Counter = Counter()
  219|     by_class: dict[str, list[str]] = defaultdict(list)
  220|     for m in missing_all:
  221|         cls = classify_missing_slot(m, sc, holidays, known_gaps)
  222|         class_counts[cls] += 1
  223|         if len(by_class[cls]) < 50:  # sample per class
  224|             by_class[cls].append(m.isoformat(sep=" "))
  225| 
  226|     # Gap events = consecutive missing runs between present bars
  227|     gap_events = []
  228|     for a, b in zip(ts_list, ts_list[1:]):
  229|         if b <= a:
  230|             continue
  231|         span = b - a
  232|         if span <= BAR:
  233|             continue
  234|         missing_slots = int(span / BAR) - 1
  235|         interior = []
  236|         u = a + BAR
  237|         while u < b:
  238|             interior.append(u)
  239|             u += BAR
  240|         classes = Counter(classify_missing_slot(x, sc, holidays, known_gaps) for x in interior)
  241|         dominant = classes.most_common(1)[0][0] if classes else "NONE"
  242|         gap_events.append({
  243|             "from": a.isoformat(sep=" "),
  244|             "to": b.isoformat(sep=" "),
  245|             "span_minutes": int(span.total_seconds() // 60),
  246|             "missing_15m_slots": missing_slots,
  247|             "class_counts": dict(classes),
  248|             "dominant_class": dominant,
  249|             "is_long_intraday": (
  250|                 missing_slots >= 4
  251|                 and dominant == "UNEXPLAINED"
  252|             ),
  253|         })
  254| 
  255|     long_intraday = [g for g in gap_events if g["is_long_intraday"]]
  256|     unexplained_events = [
  257|         g for g in gap_events
  258|         if g["class_counts"].get("UNEXPLAINED", 0) > 0
  259|     ]
  260| 
  261|     # Daily candle counts
  262|     by_day: dict[str, int] = Counter()
  263|     for ts in ts_list:
  264|         by_day[ts.strftime("%Y-%m-%d")] += 1
  265|     # Expected full weekday session is not fixed (broker-dependent); flag low-count weekdays
  266|     weekday_days = {
  267|         d: n for d, n in by_day.items()
  268|         if datetime.strptime(d, "%Y-%m-%d").weekday() < 5
  269|     }
  270|     # partial: weekdays with count far below median
  271|     counts = sorted(weekday_days.values())
  272|     median = counts[len(counts) // 2] if counts else 0
  273|     partial_days = sorted(
  274|         [{"date": d, "bars": n} for d, n in weekday_days.items() if n < max(10, median * 0.5)],
  275|         key=lambda x: x["date"],
  276|     )
  277| 
  278|     # Weekend bars present (unusual if any)
  279|     weekend_bars = sum(1 for ts in ts_list if ts.weekday() >= 5)
  280| 
  281|     return {
  282|         "grid_first": first.isoformat(sep=" "),
  283|         "grid_last": last.isoformat(sep=" "),
  284|         "n_missing_15m_slots_wall_clock": len(missing_all),
  285|         "missing_slot_class_counts": dict(class_counts),
  286|         "missing_slot_samples_by_class": {k: v for k, v in by_class.items()},
  287|         "n_gap_events": len(gap_events),
  288|         "gap_events_longest": sorted(
  289|             gap_events, key=lambda g: -g["span_minutes"]
  290|         )[:25],
  291|         "n_unexplained_gap_events": len(unexplained_events),
  292|         "unexplained_gap_events": sorted(
  293|             unexplained_events, key=lambda g: -g["missing_15m_slots"]
  294|         )[:50],
  295|         "n_long_intraday_unexplained": len(long_intraday),
  296|         "long_intraday_unexplained": long_intraday[:30],
  297|         "n_calendar_days_with_bars": len(by_day),
  298|         "weekday_bar_count_median": median,
  299|         "partial_weekday_days": partial_days[:40],
  300|         "weekend_bars_present": weekend_bars,
  301|         "n_unexplained_missing_slots": class_counts.get("UNEXPLAINED", 0),
  302|         "n_expected_closure_missing_slots": (
  303|             class_counts.get("WEEKEND_SESSION_CLOSE", 0)
  304|             + class_counts.get("HOLIDAY", 0)
  305|             + class_counts.get("DAILY_BREAK", 0)
  306|             + class_counts.get("KNOWN_GAP", 0)
  307|             + class_counts.get("OBSERVED_MIDNIGHT_ROLLOVER", 0)
  308|             + class_counts.get("CONFIG_OPEN_NO_BAR", 0)
  309|         ),
  310|         "n_config_explained_only": (
  311|             class_counts.get("WEEKEND_SESSION_CLOSE", 0)
  312|             + class_counts.get("HOLIDAY", 0)
  313|             + class_counts.get("DAILY_BREAK", 0)
  314|             + class_counts.get("KNOWN_GAP", 0)
  315|         ),
  316|         "n_broker_pattern_explained": (
  317|             class_counts.get("OBSERVED_MIDNIGHT_ROLLOVER", 0)
  318|             + class_counts.get("CONFIG_OPEN_NO_BAR", 0)
  319|         ),
  320|     }

### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:classify_missing_slot  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:94-126)
   94| def classify_missing_slot(
   95|     ts: datetime,
   96|     sc: dict,
   97|     holidays: set[str],
   98|     known_gaps: list[tuple[datetime, datetime, str]],
   99| ) -> str:
  100|     """Classify a wall-clock-missing 15m slot.
  101| 
  102|     Layers (first match wins):
  103|       KNOWN_GAP / HOLIDAY / WEEKEND_SESSION_CLOSE / DAILY_BREAK (config)
  104|       OBSERVED_MIDNIGHT_ROLLOVER — Mon–Fri hour 00 (broker 23:45→01:00 = 75m)
  105|       CONFIG_OPEN_NO_BAR — Sun 22–23 under config open but this corpus has no bars
  106|         (broker effectively opens Mon 01:00)
  107|       UNEXPLAINED — residual mid-session holes
  108|     """
  109|     reason = _in_known_gap(ts, known_gaps)
  110|     if reason:
  111|         return "KNOWN_GAP"
  112|     if _is_holiday_date(ts, holidays):
  113|         return "HOLIDAY"
  114|     if _is_weekend_slot(ts, sc):
  115|         return "WEEKEND_SESSION_CLOSE"
  116|     if _is_daily_break(ts, sc):
  117|         return "DAILY_BREAK"
  118|     # Observed broker pattern on these MT5 XAUUSD files (both corpora):
  119|     # last bar of day typically 23:45, next 01:00 → four missing 00:xx slots.
  120|     if ts.weekday() <= 4 and ts.hour == 0:
  121|         return "OBSERVED_MIDNIGHT_ROLLOVER"
  122|     # Config claims Sunday open at 22:00; this corpus never trades Sun 22–23
  123|     # (first post-weekend bar is consistently Monday 01:00).
  124|     if ts.weekday() == 6 and ts.hour in (22, 23):
  125|         return "CONFIG_OPEN_NO_BAR"
  126|     return "UNEXPLAINED"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.xauusd_corpus_timestamp_gap_analysis:compare_corpora  scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:323  `def compare_corpora(root: dict, legacy: dict) -> dict:`
- scripts.analysis.xauusd_corpus_timestamp_gap_analysis:strip_heavy  scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:410  `def strip_heavy(corpus: dict) -> dict:`
- scripts.analysis.xauusd_corpus_timestamp_gap_analysis:verdict_for  scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:387  `def verdict_for(corpus_id: str, gaps: dict, compare: dict | None = None) -> list[str]:`
- data_ingestion.ohlcv_schema:parse_ohlcv_timestamp  src/data_ingestion/ohlcv_schema.py:182  `def parse_ohlcv_timestamp(raw: str) -> datetime:`  - Parse a raw timestamp string against the canonical formats. Raises
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- scripts.analysis.xauusd_corpus_timestamp_gap_analysis:_is_weekend_slot  scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:58  `def _is_weekend_slot(ts: datetime, sc: dict) -> bool:`  - FX/metals session: closed Fri close_hour → Sun open_hour (config-driven).
- scripts.analysis.xauusd_corpus_timestamp_gap_analysis:_is_daily_break  scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:78  `def _is_daily_break(ts: datetime, sc: dict) -> bool:`
TRIVIAL (omitted, <= 4 lines): _load_session_calendar, _in_known_gap, _is_holiday_date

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


============================== PACKET D-0224#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0224#1/2 (tier D) - root scripts.analysis.xauusd_crt_baseline_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_crt_and_backtest_config -> effective_config_snapshot
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_crt_baseline_trace:main  (scripts/analysis/xauusd_crt_baseline_trace.py:92-504)  [WINDOW 92-441 of a 413-line function: names defined above line 92 are out of view - list them under Need to see, do not guess]
   92| def main() -> int:
   93|     OUT_DIR.mkdir(parents=True, exist_ok=True)
   94|     run_id = f"xauusd-crt-trace-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
   95|     git = git_meta(ROOT)
   96| 
   97|     # Fail-closed XAUUSD binding (same as BacktestRunner) — rewrites to Phase-1 candidate
   98|     csv_path = guard_xauusd_csv_path(str(ROOT / "data/XAUUSD_M15.csv"), "XAUUSD")
   99|     corpus = Path(csv_path)
  100|     corpus_sha = sha256_file(corpus)
  101|     if corpus_sha != CORPUS_PIN:
  102|         print(f"BLOCKED: corpus hash mismatch {corpus_sha} != {CORPUS_PIN}")
  103|         return 2
  104|     # relative path for manifest
  105|     try:
  106|         corpus_rel = str(corpus.resolve().relative_to(ROOT)).replace("\\", "/")
  107|     except Exception:
  108|         corpus_rel = CORPUS_REL
  109| 
  110|     prod_path = ROOT / "configs/production/v2_multi_2026_04.json"
  111|     prod_sha = sha256_file(prod_path)
  112| 
  113|     bt_cfg, crt_cfg = load_crt_and_backtest_config()
  114|     eff_cfg = effective_config_snapshot(crt_cfg)
  115|     eff_cfg["config_file_sha256"] = prod_sha
  116| 
  117|     # FeaturePipeline full corpus
  118|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  119|     raw_df = _corpus_load(csv_path, sequence_check=False).frame()
  120|     raw_df.columns = [c.strip().lower() for c in raw_df.columns]
  121|     pipeline = FeaturePipeline(raw_df)
  122|     enriched_df, feature_vectors = pipeline.run()
  123|     ts_series = pd.to_datetime(enriched_df["timestamp"])
  124|     feature_ts_to_idx = {
  125|         ts.strftime("%Y-%m-%d %H:%M:%S"): i for i, ts in enumerate(ts_series)
  126|     }
  127|     # First finalized eligible bar = first timestamp present in feature map
  128|     finalized_ts_ordered = list(feature_ts_to_idx.keys())
  129|     if len(finalized_ts_ordered) < TARGET_N:
  130|         print("BLOCKED: fewer than 16 finalized feature bars")
  131|         return 2
  132| 
  133|     # Selection: first finalized bar + next 15 consecutive finalized timestamps
  134|     target_ts = finalized_ts_ordered[:TARGET_N]
  135|     target_start = target_ts[0]
  136|     target_end = target_ts[-1]
  137|     target_set = set(target_ts)
  138| 
  139|     # CRT engine + HTF like backtest
  140|     engine = CRTEngine.from_production(crt_cfg)
  141|     hooks = CRTBaselineTraceHooks()
  142|     engine.baseline_trace = hooks
  143|     htf = HTFBuilder(bt_cfg.htf_candles_per_range, "XAUUSD")
  144|     loader = CandleLoader(str(csv_path), "XAUUSD")
  145| 
  146|     records = []
  147|     candle_idx = 0
  148|     warmup_done = False
  149|     initialised = False
  150|     prefix_processed = 0
  151|     target_count = 0
  152|     state_at_target_start = None
  153|     state_at_target_end = None
  154|     tracing = False
  155| 
  156|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  157|     _bar_frame = BarFeatureFrame.from_csv(str(loader.filepath))
  158|     for candle in loader.stream():
  159|         candle_idx += 1
  160|         htf.push(candle)
  161| 
  162|         if not warmup_done:
  163|             if candle_idx < bt_cfg.warmup_candles:
  164|                 continue
  165|             warmup_done = True
  166| 
  167|         if not initialised:
  168|             if htf.seed_candles():
  169|                 session = "UNKNOWN"
  170|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, session)
  171|                 initialised = True
  172|             continue
  173| 
  174|         ts_key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
  175|         is_target = ts_key in target_set
  176| 
  177|         if is_target and not tracing:
  178|             # enable immediately before first target
  179|             tracing = True
  180|             state_at_target_start = engine.state.current_state.name
  181| 
  182|         if tracing and is_target:
  183|             hooks.enabled = True
  184|         else:
  185|             hooks.enabled = False
  186|             engine.sm.trace_hooks = None
  187| 
  188|         events_before = len(engine.state.event_log)
  189|         result = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  190|         events_after = list(engine.state.event_log[events_before:])
  191| 
  192|         if not (tracing and is_target):
  193|             prefix_processed += 1
  194|             continue
  195| 
  196|         # Capture bar record
  197|         fv_idx = feature_ts_to_idx.get(ts_key, -1)
  198|         if fv_idx < 0:
  199|             values_list = [None] * len(CANONICAL_FEATURES)
  200|             values_by_name = {n: None for n in CANONICAL_FEATURES}
  201|             missing_feat = True
  202|         else:
  203|             row = feature_vectors[fv_idx]
  204|             values_list = [float(x) for x in row]
  205|             # de-literalized 2026-08-01 (was hardcoded range(38); schema v4.0 is 39-dim, so the
  206|             # old literal silently dropped the last canonical name from values_by_name).
  207|             values_by_name = {
  208|                 CANONICAL_FEATURES[i]: values_list[i] for i in range(len(CANONICAL_FEATURES))
  209|             }
  210|             missing_feat = False
  211| 
  212|         identity = {
  213|             "trace_schema_version": TRACE_SCHEMA_VERSION,
  214|             "run_id": run_id,
  215|             "trace_sequence": target_count,
  216|             "symbol": "XAUUSD",
  217|             "timeframe": "M15",
  218|             "bar_index": candle_idx,
  219|             "timestamp": ts_key,
  220|             "corpus_path": corpus_rel,
  221|             "corpus_sha256": corpus_sha,
  222|             "repository_commit": git["repository_commit"],
  223|             "dirty_worktree_status": git["dirty_worktree_status"],
  224|             "production_config_path": "configs/production/v2_multi_2026_04.json",
  225|             "production_config_sha256": prod_sha,
  226|             "config_id": "v2_multi_2026_04",
  227|             "prod_version": eff_cfg["prod_version"],
  228|             "canonical_schema_hash": SCHEMA_HASH,
  229|             "feature_order_hash": FEATURE_ORDER_HASH,
  230|         }
  231|         raw_bar = {
  232|             "timestamp": ts_key,
  233|             "open": float(candle.open),
  234|             "high": float(candle.high),
  235|             "low": float(candle.low),
  236|             "close": float(candle.close),
  237|             "volume": float(candle.volume) if candle.volume is not None else None,
  238|         }
  239|         canon = {
  240|             "feature_count": len(CANONICAL_FEATURES),
  241|             "feature_names_in_canonical_order": list(CANONICAL_FEATURES),
  242|             "values_by_name": values_by_name,
  243|             "values_in_canonical_order": values_list,
  244|             "schema_hash": SCHEMA_HASH,
  245|             "feature_order_hash": FEATURE_ORDER_HASH,
  246|             "feature_vector_index": fv_idx,
  247|             "lookup_miss": missing_feat,
  248|         }
  249|         # Invariants
  250|         assert canon["feature_count"] == len(CANONICAL_FEATURES)
  251|         assert set(canon["values_by_name"].keys()) == set(CANONICAL_FEATURES)
  252|         assert len(canon["values_in_canonical_order"]) == len(CANONICAL_FEATURES)
  253| 
  254|         events_ser = []
  255|         for ev in events_after:
  256|             events_ser.append(
  257|                 {
  258|                     "event": getattr(ev, "event", None),
  259|                     "timestamp": _jsonable(getattr(ev, "timestamp", None)),
  260|                     "candle_index": getattr(ev, "candle_index", None),
  261|                     "state_from": getattr(ev, "state_from", None),
  262|                     "state_to": getattr(ev, "state_to", None),
  263|                     "reason": getattr(ev, "reason", None),
  264|                     "direction": getattr(ev, "direction", None),
  265|                     "price": getattr(ev, "price", None),
  266|                 }
  267|             )
  268| 
  269|         rec = build_bar_record(
  270|             identity=identity,
  271|             raw_bar=raw_bar,
  272|             canonical_features=canon,
  273|             hooks=hooks,
  274|             effective_config=eff_cfg,
  275|             events_emitted=events_ser,
  276|             output_classification=classify_output(result),
  277|         )
  278|         if missing_feat:
  279|             rec["integrity"]["warnings"].append("feature_timestamp_lookup_miss")
  280|             rec["integrity"]["status"] = "PARTIAL"
  281|         records.append(rec)
  282|         target_count += 1
  283|         state_at_target_end = engine.state.current_state.name
  284| 
  285|         if target_count >= TARGET_N:
  286|             hooks.enabled = False
  287|             engine.sm.trace_hooks = None
  288|             break
  289| 
  290|     if target_count != TARGET_N:
  291|         print(f"BLOCKED: captured {target_count} != {TARGET_N}")
  292|         return 2
  293| 
  294|     # Write JSONL (fully jsonable — no datetime/Enum leakage)
  295|     def _deep_jsonable(obj):
  296|         if isinstance(obj, dict):
  297|             return {str(k): _deep_jsonable(v) for k, v in obj.items()}
  298|         if isinstance(obj, (list, tuple)):
  299|             return [_deep_jsonable(v) for v in obj]
  300|         return _jsonable(obj)
  301| 
  302|     trace_path = OUT_DIR / "xauusd_crt_baseline_trace_v1.jsonl"
  303|     with trace_path.open("w", encoding="utf-8") as f:
  304|         for r in records:
  305|             f.write(json.dumps(_deep_jsonable(r), ensure_ascii=False) + "\n")
  306|     trace_sha = sha256_file(trace_path)
  307| 
  308|     # Summaries
  309|     summary_rows = []
  310|     for r in records:
  311|         st = r["state_transition"]
  312|         raw = r["raw_bar"]
  313|         summary_rows.append(
  314|             {
  315|                 "timestamp": r["trace_identity"]["timestamp"],
  316|                 "OHLC": f"{raw['open']}/{raw['high']}/{raw['low']}/{raw['close']}",
  317|                 "state_before": st["state_before"],
  318|                 "evaluated_guard_count": r["integrity"]["evaluated_guard_count"],
  319|                 "true_guard_count": r["integrity"]["true_guard_count"],
  320|                 "selected_transition": st["selected_transition"],
  321|                 "state_after": st["state_after"],
  322|                 "event_count": len(r["outputs"]["events_emitted"]),
  323|                 "output_classification": r["outputs"]["output_classification"],
  324|                 "trade_emitted": r["outputs"]["trade_output"] is not None,
  325|                 "trace_status": r["integrity"]["status"],
  326|             }
  327|         )
  328| 
  329|     # Feature variation
  330|     feat_var = []
  331|     for i, name in enumerate(CANONICAL_FEATURES):
  332|         series = [r["canonical_features"]["values_in_canonical_order"][i] for r in records]
  333|         finite = [float(x) for x in series if isinstance(x, (int, float))]
  334|         feat_var.append(
  335|             {
  336|                 "feature": name,
  337|                 "min": min(finite) if finite else None,
  338|                 "max": max(finite) if finite else None,
  339|                 "first": series[0],
  340|                 "last": series[-1],
  341|                 "changed_across_window": len(set(repr(x) for x in series)) > 1,
  342|             }
  343|         )
  344| 
  345|     # CRT input usage
  346|     input_usage: dict[str, dict] = {}
  347|     for r in records:
  348|         for inp in r["crt_inputs"]["inputs"]:
  349|             n = inp.get("name") or "?"
  350|             u = input_usage.setdefault(
  351|                 n,
  352|                 {
  353|                     "input": n,
  354|                     "source_class": inp.get("source_class"),
  355|                     "canonical_feature": inp.get("feature_id") in CANONICAL_FEATURES
  356|                     if inp.get("feature_id")
  357|                     else False,
  358|                     "bars_read": 0,
  359|                     "guards_affected": 0,
  360|                     "provenance_status": inp.get("provenance_status"),
  361|                 },
  362|             )
  363|             u["bars_read"] += 1
  364|             u["guards_affected"] += 1
  365| 
  366|     config_usage: dict[str, dict] = {}
  367|     for r in records:
  368|         for g in r["state_transition"]["guards_evaluated"]:
  369|             for th in g.get("thresholds") or []:
  370|                 ck = th.get("config_key") or th.get("name")
  371|                 u = config_usage.setdefault(
  372|                     ck,
  373|                     {
  374|                         "config_key": ck,
  375|                         "effective_value": th.get("runtime_value"),
  376|                         "bars_read": 0,
  377|                         "guards_affected": 0,
  378|                         "provenance_status": "PROVEN",
  379|                     },
  380|                 )
  381|                 u["bars_read"] += 1
  382|                 u["guards_affected"] += 1
  383| 
  384|     manifest = {
  385|         "run_id": run_id,
  386|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  387|         "repository_commit": git["repository_commit"],
  388|         "dirty_worktree_status": git["dirty_worktree_status"],
  389|         "corpus_path": corpus_rel,
  390|         "corpus_hash": corpus_sha,
  391|         "corpus_rows": CORPUS_ROWS,
  392|         "config_path": "configs/production/v2_multi_2026_04.json",
  393|         "config_hash": prod_sha,
  394|         "config_id": "v2_multi_2026_04",
  395|         "prod_version": eff_cfg["prod_version"],
  396|         "feature_schema_hash": SCHEMA_HASH,
  397|         "feature_order_hash": FEATURE_ORDER_HASH,
  398|         "canonical_feature_count": len(CANONICAL_FEATURES),
  399|         "selection_rule": (
  400|             "After FeaturePipeline finalize, take first finalized timestamp and the next "
  401|             "15 consecutive finalized timestamps (16 total). Prefix: full CRT replay from "
  402|             "stream start with warmup+init; trace disabled until first target bar."
  403|         ),
  404|         "prefix_bars_processed": prefix_processed,
  405|         "target_start_timestamp": target_start,
  406|         "target_end_timestamp": target_end,
  407|         "target_bar_count": TARGET_N,
  408|         "CRT_initial_reset_boundary": "initialise_range after warmup_candles + HTF seed",
  409|         "CRT_state_at_target_start": state_at_target_start,
  410|         "CRT_state_at_target_end": state_at_target_end,
  411|         "trace_file_path": str(trace_path.relative_to(ROOT)).replace("\\", "/"),
  412|         "trace_sha256": trace_sha,
  413|         "behavior_parity_verdict": "SEE_TESTS",
  414|         "trace_completeness_verdict": (
  415|             "COMPLETE"
  416|             if all(r["integrity"]["status"] == "COMPLETE" for r in records)
  417|             else "PARTIAL"
  418|         ),
  419|         "notes": [
  420|             "CRT process_candle does not consume the 38-dim FeaturePipeline vector for transition guards.",
  421|             "Canonical features captured by timestamp lookup into batch FeaturePipeline output.",
  422|             "Guard instrumentation covers principal try_sweep_to_displacement / "
  423|             "try_displacement_to_expansion / try_expansion_to_retest decision points; "
  424|             "RANGE sweep detection and soft-confirmation manifold may show fewer guard rows "
  425|             "if those paths were not entered.",
  426|         ],
  427|     }
  428| 
  429|     man_path = OUT_DIR / "xauusd_crt_baseline_trace_v1.manifest.json"
  430|     man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
  431| 
  432|     # Markdown summary
  433|     lines = [
  434|         "# XAUUSD CRT Baseline Trace v1 — Summary",
  435|         "",
  436|         f"**run_id:** `{run_id}`  ",
  437|         f"**target:** {target_start} → {target_end} ({TARGET_N} bars)  ",
  438|         f"**prefix bars (non-target after init):** {prefix_processed}  ",
  439|         f"**state at target start/end:** {state_at_target_start} → {state_at_target_end}  ",
  440|         f"**trace sha256:** `{trace_sha}`  ",
  441|         f"**completeness:** {manifest['trace_completeness_verdict']}",
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.crt_baseline_trace:git_meta  src/runtime/crt_baseline_trace.py:415  `def git_meta(root: Path) -> dict:`
- runtime.crt_baseline_trace:sha256_file  src/runtime/crt_baseline_trace.py:407  `def sha256_file(path: Path) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- runtime.crt_baseline_trace:CRTBaselineTraceHooks.__init__  src/runtime/crt_baseline_trace.py:91  `def __init__(self) -> None:`
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.crt_baseline_trace:_jsonable  src/runtime/crt_baseline_trace.py:24  `def _jsonable(v: Any) -> Any:`
- runtime.crt_baseline_trace:build_bar_record  src/runtime/crt_baseline_trace.py:250  `def build_bar_record(`
- runtime.crt_baseline_trace:classify_output  src/runtime/crt_baseline_trace.py:382  `def classify_output(action: dict) -> str:`
- features.bar_feature_frame:BarFeatureFrame.from_csv  src/features/bar_feature_frame.py:45  `def from_csv(cls, csv_path: str) -> "BarFeatureFrame":`  - Build the frame from an OHLCV CSV exactly as BacktestRunner does (same header
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.stream[2], runtime.backtest_v2.guard_xauusd_csv_path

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


============================== PACKET D-0224#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0224#2/2 (tier D) - root scripts.analysis.xauusd_crt_baseline_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_crt_and_backtest_config -> effective_config_snapshot
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_crt_baseline_trace:main  (scripts/analysis/xauusd_crt_baseline_trace.py:92-504)  [WINDOW 412-504 of a 413-line function: names defined above line 412 are out of view - list them under Need to see, do not guess]
   92| def main() -> int:
   93|     OUT_DIR.mkdir(parents=True, exist_ok=True)
   94|     run_id = f"xauusd-crt-trace-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
   95|     git = git_meta(ROOT)
   96| 
   97|     # Fail-closed XAUUSD binding (same as BacktestRunner) — rewrites to Phase-1 candidate
   98|     csv_path = guard_xauusd_csv_path(str(ROOT / "data/XAUUSD_M15.csv"), "XAUUSD")
  ...
  412|         "trace_sha256": trace_sha,
  413|         "behavior_parity_verdict": "SEE_TESTS",
  414|         "trace_completeness_verdict": (
  415|             "COMPLETE"
  416|             if all(r["integrity"]["status"] == "COMPLETE" for r in records)
  417|             else "PARTIAL"
  418|         ),
  419|         "notes": [
  420|             "CRT process_candle does not consume the 38-dim FeaturePipeline vector for transition guards.",
  421|             "Canonical features captured by timestamp lookup into batch FeaturePipeline output.",
  422|             "Guard instrumentation covers principal try_sweep_to_displacement / "
  423|             "try_displacement_to_expansion / try_expansion_to_retest decision points; "
  424|             "RANGE sweep detection and soft-confirmation manifold may show fewer guard rows "
  425|             "if those paths were not entered.",
  426|         ],
  427|     }
  428| 
  429|     man_path = OUT_DIR / "xauusd_crt_baseline_trace_v1.manifest.json"
  430|     man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
  431| 
  432|     # Markdown summary
  433|     lines = [
  434|         "# XAUUSD CRT Baseline Trace v1 — Summary",
  435|         "",
  436|         f"**run_id:** `{run_id}`  ",
  437|         f"**target:** {target_start} → {target_end} ({TARGET_N} bars)  ",
  438|         f"**prefix bars (non-target after init):** {prefix_processed}  ",
  439|         f"**state at target start/end:** {state_at_target_start} → {state_at_target_end}  ",
  440|         f"**trace sha256:** `{trace_sha}`  ",
  441|         f"**completeness:** {manifest['trace_completeness_verdict']}",
  442|         "",
  443|         "## 16-bar matrix",
  444|         "",
  445|         "| ts | OHLC | before | guards | true | after | events | class | status |",
  446|         "|---|---|---|---|---|---|---|---|---|",
  447|     ]
  448|     for s in summary_rows:
  449|         lines.append(
  450|             f"| {s['timestamp']} | {s['OHLC']} | {s['state_before']} | "
  451|             f"{s['evaluated_guard_count']} | {s['true_guard_count']} | {s['state_after']} | "
  452|             f"{s['event_count']} | {s['output_classification']} | {s['trace_status']} |"
  453|         )
  454|     lines += ["", "## Canonical feature variation (changed only)", ""]
  455|     for fv in feat_var:
  456|         if fv["changed_across_window"]:
  457|             lines.append(
  458|                 f"- `{fv['feature']}`: min={fv['min']} max={fv['max']} first={fv['first']} last={fv['last']}"
  459|             )
  460|     lines += ["", "## CRT input usage", ""]
  461|     for u in input_usage.values():
  462|         lines.append(
  463|             f"- `{u['input']}` class={u['source_class']} bars={u['bars_read']} "
  464|             f"canonical={u['canonical_feature']} prov={u['provenance_status']}"
  465|         )
  466|     lines += ["", "## Config usage", ""]
  467|     for u in config_usage.values():
  468|         lines.append(
  469|             f"- `{u['config_key']}` value={u['effective_value']} guards={u['guards_affected']}"
  470|         )
  471|     lines += [
  472|         "",
  473|         "## Executable coupling note",
  474|         "",
  475|         "FeaturePipeline 38-vector is **decoupled** from CRT guard evaluation. "
  476|         "CRT uses RAW_OHLC + CRT_LOCAL_DERIVED (ATR, body_ratio, wick_size) + STATE_MEMORY + CRTConfig.",
  477|         "",
  478|     ]
  479|     sum_path = OUT_DIR / "xauusd_crt_baseline_trace_v1.summary.md"
  480|     sum_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  481| 
  482|     # machine summary json for tests
  483|     (OUT_DIR / "xauusd_crt_baseline_trace_v1.summary.json").write_text(
  484|         json.dumps(
  485|             {
  486|                 "summary_rows": summary_rows,
  487|                 "feature_variation": feat_var,
  488|                 "input_usage": list(input_usage.values()),
  489|                 "config_usage": list(config_usage.values()),
  490|             },
  491|             indent=2,
  492|         )
  493|         + "\n",
  494|         encoding="utf-8",
  495|     )
  496| 
  497|     print("SUCCESS")
  498|     print("run_id", run_id)
  499|     print("target", target_start, "->", target_end)
  500|     print("records", len(records))
  501|     print("trace", trace_path)
  502|     print("sha256", trace_sha)
  503|     print("completeness", manifest["trace_completeness_verdict"])
  504|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.crt_baseline_trace:git_meta  src/runtime/crt_baseline_trace.py:415  `def git_meta(root: Path) -> dict:`
- runtime.crt_baseline_trace:sha256_file  src/runtime/crt_baseline_trace.py:407  `def sha256_file(path: Path) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- runtime.crt_baseline_trace:CRTBaselineTraceHooks.__init__  src/runtime/crt_baseline_trace.py:91  `def __init__(self) -> None:`
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.crt_baseline_trace:_jsonable  src/runtime/crt_baseline_trace.py:24  `def _jsonable(v: Any) -> Any:`
- runtime.crt_baseline_trace:build_bar_record  src/runtime/crt_baseline_trace.py:250  `def build_bar_record(`
- runtime.crt_baseline_trace:classify_output  src/runtime/crt_baseline_trace.py:382  `def classify_output(action: dict) -> str:`
- features.bar_feature_frame:BarFeatureFrame.from_csv  src/features/bar_feature_frame.py:45  `def from_csv(cls, csv_path: str) -> "BarFeatureFrame":`  - Build the frame from an OHLCV CSV exactly as BacktestRunner does (same header
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.stream[2], runtime.backtest_v2.guard_xauusd_csv_path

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


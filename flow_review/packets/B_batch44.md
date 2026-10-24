
============================== PACKET B-0372 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0372 (tier B) - root research.timeframe_ladder.config_clone:write_clones
- Intended behaviour (spec):
  [research.timeframe_ladder.config_clone] (authority: src/research/timeframe_ladder/config_clone.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Research clones of v2_htfcrt_2026_08 for the Program 12 ladder.
  - The params block is copied unchanged, so the stored config_hash still verifies. This module does not write configs/production and does not change ACTIVE_VERSION.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_clones -> build_clone -> load_source -> source_path -> knob_specs -> _set_path -> format_diff_markdown -> knob_rows
- Called from: research.timeframe_ladder.run:execute_timeframe

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.config_clone:write_clones  (src/research/timeframe_ladder/config_clone.py:125-132)
  125| def write_clones() -> None:
  126|     for tf, rel in CLONE_REL.items():
  127|         dest = _ROOT / rel
  128|         dest.parent.mkdir(parents=True, exist_ok=True)
  129|         dest.write_text(json.dumps(build_clone(tf), indent=2) + "\n", encoding="utf-8")
  130|     (_ROOT / "docs" / "research" / "ladder_clone_diff.md").write_text(
  131|         format_diff_markdown(), encoding="utf-8"
  132|     )

### research.timeframe_ladder.config_clone:build_clone  (src/research/timeframe_ladder/config_clone.py:66-77)
   66| def build_clone(timeframe: str) -> dict:
   67|     source = load_source()
   68|     clone = json.loads(json.dumps(source))
   69|     for path, value in knob_specs(timeframe):
   70|         _set_path(clone, path, value)
   71|     if clone["params"] != source["params"]:
   72|         raise RuntimeError("ladder clone changed the params block")
   73|     if clone.get("config_hash") != source.get("config_hash"):
   74|         raise RuntimeError("ladder clone changed config_hash")
   75|     if clone.get("version") != source.get("version"):
   76|         raise RuntimeError("ladder clone changed version")
   77|     return clone

### research.timeframe_ladder.config_clone:knob_specs  (src/research/timeframe_ladder/config_clone.py:43-63)
   43| def knob_specs(timeframe: str) -> list[tuple[tuple[str, ...], object]]:
   44|     """§5 ladder knobs. H1 keeps the active session list. No D1 file."""
   45|     if timeframe not in TIMEFRAMES:
   46|         raise ValueError(f"timeframe must be one of {TIMEFRAMES}, got {timeframe!r}")
   47|     if timeframe == "H1":
   48|         ttl, gap, parent_tf = 240, 180, "H4"
   49|         sessions = ["london", "new_york", "overlap"]
   50|     else:
   51|         ttl, gap, parent_tf = 60, 600, "D1"
   52|         sessions = ["london", "new_york", "overlap", "asia", "off_session"]
   53|     return [
   54|         (("setup", "entry_semantics"), "resting_order"),
   55|         (("setup", "trade_ttl_candles"), ttl),
   56|         (("crt_engine", "max_expansion_age_hours"), 0),
   57|         (("backtest", "gap_reset_minutes"), gap),
   58|         (("backtest", "htf_clock_basis"), "calendar"),
   59|         (("backtest", "engine_gate_enabled"), False),
   60|         (("backtest", "timeframe"), timeframe),
   61|         (("parent_crt", "timeframe"), parent_tf),
   62|         (("engine_runner", "allowed_sessions"), sessions),
   63|     ]

### research.timeframe_ladder.config_clone:format_diff_markdown  (src/research/timeframe_ladder/config_clone.py:97-122)
   97| def format_diff_markdown() -> str:
   98|     lines = [
   99|         "# Ladder research clones vs v2_htfcrt_2026_08",
  100|         "",
  101|         "Files: `configs/research/ladder_h1.json`, `configs/research/ladder_h4.json`.",
  102|         "The `params` block and `config_hash` are unchanged. `configs/production` is not edited.",
  103|         "No D1 clone: one month cannot support a D1 ladder, and D1 is Step 4.",
  104|         "",
  105|     ]
  106|     for tf in TIMEFRAMES:
  107|         lines.append(f"## {tf}")
  108|         lines.append("")
  109|         lines.append("| Knob | Active | Ladder | Changed |")
  110|         lines.append("|---|---|---|---|")
  111|         for row in knob_rows(tf):
  112|             lines.append(
  113|                 f"| `{row['knob']}` | `{row['active']}` | `{row['ladder']}` | "
  114|                 f"{'yes' if row['changed'] else 'no'} |"
  115|             )
  116|         lines.append("")
  117|     lines.append(
  118|         "Stop floor 1.5×ATR is not an engine key. It is applied in "
  119|         "`research.timeframe_ladder.stop_floor`."
  120|     )
  121|     lines.append("")
  122|     return "\n".join(lines)

### research.timeframe_ladder.config_clone:knob_rows  (src/research/timeframe_ladder/config_clone.py:80-94)
   80| def knob_rows(timeframe: str) -> list[dict]:
   81|     source = load_source()
   82|     clone = build_clone(timeframe)
   83|     rows = []
   84|     for path, _value in knob_specs(timeframe):
   85|         dotted = ".".join(path)
   86|         before = _get_path(source, path)
   87|         after = _get_path(clone, path)
   88|         rows.append({
   89|             "knob": dotted,
   90|             "active": before,
   91|             "ladder": after,
   92|             "changed": before != after,
   93|         })
   94|     return rows
STUBS (callees outside this flow - signature + first docstring line only)
- research.timeframe_ladder.config_clone:_get_path  src/research/timeframe_ladder/config_clone.py:36  `def _get_path(doc: dict, path: tuple[str, ...]):`
TRIVIAL (omitted, <= 4 lines): load_source, source_path, _set_path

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


============================== PACKET B-0373 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0373 (tier B) - root research.timeframe_ladder.run:execute_timeframe
- Intended behaviour (spec):
  [research.timeframe_ladder.controls] (authority: src/research/timeframe_ladder/controls.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Pre-registered verdict, cluster bootstrap, and matched controls.
  - CONTINUE needs n_clusters >= 30. Below that the verdict is INSUFFICIENT and these functions must not be asked to publish a gate. They exist so the rule is tested on synthetic numbers before any corpus result is read.
  [research.timeframe_ladder.run] (authority: src/research/timeframe_ladder/run.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Program 12 Slice 2 runner. Research only.
  - The CLI writes ``ladder_bars.csv`` and declares its clock. This module does not call declare_in_process, admit_csv_path, or CandleLoader. It does not edit configs/production. Journal pnl_rr is not ladder y.
  - Below n_clusters 30 the returned report has no mean, no CI, and no expectancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): verdict -> _without_unpublished_r [i]
- Called from: research.timeframe_ladder.run:assemble_report
KNOWN (already recorded - do NOT re-report these):
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-121: One-month XAUUSD H1/H4 ladder walked end to end and is INSUFFICIENT (0 clusters on both clocks)

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.controls:verdict  (src/research/timeframe_ladder/controls.py:19-55)
   19| def verdict(
   20|     *,
   21|     n_clusters: int | None,
   22|     ci_low_vs_drift: float | None = None,
   23|     random_percentile: float | None = None,
   24|     long_ci_low: float | None = None,
   25|     short_ci_low: float | None = None,
   26| ) -> dict:
   27|     """Return the pre-registered label. n_clusters < 30 ignores every other input."""
   28|     if n_clusters is None or int(n_clusters) < N_CLUSTERS_MIN:
   29|         return {
   30|             "verdict": "INSUFFICIENT",
   31|             "failing_condition": "n_clusters < 30",
   32|             "expectancy_published": False,
   33|         }
   34|     fails: list[str] = []
   35|     if ci_low_vs_drift is None or not (ci_low_vs_drift > 0):
   36|         fails.append("ci_lower_vs_drift")
   37|     if random_percentile is None or not (random_percentile > 95):
   38|         fails.append("random_percentile")
   39|     long_ok = long_ci_low is not None and long_ci_low > 0
   40|     short_ok = short_ci_low is not None and short_ci_low > 0
   41|     if not long_ok:
   42|         fails.append("long_vs_drift")
   43|     if not short_ok:
   44|         fails.append("short_vs_drift")
   45|     # One side clears its own drift and the other does not: a named directional
   46|     # outcome. Both missing, or both failing, stay the plain side tokens.
   47|     if long_ci_low is not None and short_ci_low is not None and long_ok != short_ok:
   48|         fails.append("directional_gold_beta")
   49|     if fails:
   50|         return {
   51|             "verdict": "STOP",
   52|             "failing_condition": ",".join(fails),
   53|             "expectancy_published": True,
   54|         }
   55|     return {"verdict": "CONTINUE", "failing_condition": None, "expectancy_published": True}

### research.timeframe_ladder.run:_without_unpublished_r  (src/research/timeframe_ladder/run.py:422-430)
  422| def _without_unpublished_r(report: dict) -> dict:
  423|     if report.get("expectancy_published"):
  424|         return report
  425|     report.pop("control", None)
  426|     blob = json.dumps(report)
  427|     for token in ('"mean_r"', '"net_r"', '"gross_r"', '"ci_low', '"random_percentile"'):
  428|         if token in blob:
  429|             raise RuntimeError(f"unpublished report still carries {token}")
  430|     return report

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


============================== PACKET B-0374 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0374 (tier B) - root research.timeframe_ladder.parity:parent_window_report
- Intended behaviour (spec):
  [research.timeframe_ladder.parity] (authority: src/research/timeframe_ladder/parity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - One-month XAUUSD projector parity (Program 12 Slice 1).
  - Loads a parent M15 CSV by explicit path (no R3 admission), projects H1/H4 with ``research.resample.resample``, and compares to a native HTF series on the same dates. Method: F-080 (exact OHLC on overlap; daily-open slot classified; do not widen tolerance). Certifies the projector. Not the ladder population.
  - Do not import CandleLoader or admit_csv_path. A CandleLoader XAUUSD-M15 request rewrites ``data/XAUUSD_M15.csv`` to the 2-year Phase-1 artifact.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): parent_window_report -> project [i] -> compare_projected_vs_native [i] -> is_daily_open_slot -> _ohlc_equal
- Called from: scripts.research.program12_parity_one_month:_echo, scripts.research.program12_parity_one_month:main, scripts.research.timeframe_ladder:main

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.parity:parent_window_report  (src/research/timeframe_ladder/parity.py:74-91)
   74| def parent_window_report(candles: Iterable[Candle]) -> dict:
   75|     """Echo n / first / last against the declared one-month window."""
   76|     rows = list(candles)
   77|     first = rows[0].timestamp if rows else None
   78|     last = rows[-1].timestamp if rows else None
   79|     return {
   80|         "n": len(rows),
   81|         "first": first.isoformat(sep=" ") if first else None,
   82|         "last": last.isoformat(sep=" ") if last else None,
   83|         "declared_n": DECLARED_PARENT_N,
   84|         "declared_first": DECLARED_PARENT_START.isoformat(sep=" "),
   85|         "declared_last": DECLARED_PARENT_END.isoformat(sep=" "),
   86|         "matches_declared_window": (
   87|             len(rows) == DECLARED_PARENT_N
   88|             and first == DECLARED_PARENT_START
   89|             and last == DECLARED_PARENT_END
   90|         ),
   91|     }

### research.timeframe_ladder.parity:compare_projected_vs_native  (src/research/timeframe_ladder/parity.py:121-225)
  121| def compare_projected_vs_native(
  122|     projected: list[Candle],
  123|     native: list[Candle],
  124|     *,
  125|     rule: str,
  126|     drop_native_trailing: bool = True,
  127| ) -> dict:
  128|     """F-080-style overlap compare. Exact OHLC; daily-open mismatches classified.
  129| 
  130|     Native trailing bar is dropped by default (resampler never emits the
  131|     in-progress bucket — same rule as ``verify_m5_resample_parity``).
  132|     """
  133|     if rule not in SUPPORTED_RULES:
  134|         raise ValueError(f"compare_projected_vs_native: unsupported rule {rule!r}")
  135|     ref = list(native[:-1] if drop_native_trailing and native else native)
  136|     if not projected or not ref:
  137|         return {
  138|             "status": "FAIL",
  139|             "rule": rule,
  140|             "reason": "empty series",
  141|             "n_projected": len(projected),
  142|             "n_native": len(ref),
  143|         }
  144|     lo = max(projected[0].timestamp, ref[0].timestamp)
  145|     hi = min(projected[-1].timestamp, ref[-1].timestamp)
  146|     if lo > hi:
  147|         return {
  148|             "status": "FAIL",
  149|             "rule": rule,
  150|             "reason": f"no coverage overlap ({lo} > {hi})",
  151|             "n_projected": len(projected),
  152|             "n_native": len(ref),
  153|         }
  154|     proj = [c for c in projected if lo <= c.timestamp <= hi]
  155|     nat = [c for c in ref if lo <= c.timestamp <= hi]
  156|     by_ts = {c.timestamp: c for c in nat}
  157|     mismatches: list[dict] = []
  158|     n_daily_open = 0
  159|     n_other = 0
  160|     n_missing_native = 0
  161|     n_agree = 0
  162|     for a in proj:
  163|         b = by_ts.get(a.timestamp)
  164|         slot = is_daily_open_slot(a.timestamp, rule)
  165|         if b is None:
  166|             n_missing_native += 1
  167|             mismatches.append(
  168|                 {
  169|                     "timestamp": a.timestamp.isoformat(sep=" "),
  170|                     "class": "daily_open_slot" if slot else "missing_in_native",
  171|                     "field": None,
  172|                 }
  173|             )
  174|             if slot:
  175|                 n_daily_open += 1
  176|             else:
  177|                 n_other += 1
  178|             continue
  179|         if _ohlc_equal(a, b):
  180|             n_agree += 1
  181|             continue
  182|         field = None
  183|         for name in ("open", "high", "low", "close", "volume"):
  184|             va, vb = float(getattr(a, name)), float(getattr(b, name))
  185|             if name == "volume":
  186|                 denom = max(abs(va), abs(vb), 1e-12)
  187|                 if abs(va - vb) / denom > VOL_REL_TOL:
  188|                     field = name
  189|                     break
  190|             elif va != vb:
  191|                 field = name
  192|                 break
  193|         klass = "daily_open_slot" if slot else "other"
  194|         if slot:
  195|             n_daily_open += 1
  196|         else:
  197|             n_other += 1
  198|         mismatches.append(
  199|             {
  200|                 "timestamp": a.timestamp.isoformat(sep=" "),
  201|                 "class": klass,
  202|                 "field": field,
  203|             }
  204|         )
  205|     proj_ts = {c.timestamp for c in proj}
  206|     n_missing_projected = sum(1 for c in nat if c.timestamp not in proj_ts)
  207|     if n_other == 0 and n_missing_projected == 0:
  208|         status = "PASS" if n_daily_open == 0 else "PASS_DAILY_OPEN_ONLY"
  209|     else:
  210|         status = "FAIL"
  211|     return {
  212|         "status": status,
  213|         "rule": rule,
  214|         "overlap_start": lo.isoformat(sep=" "),
  215|         "overlap_end": hi.isoformat(sep=" "),
  216|         "n_projected": len(proj),
  217|         "n_native": len(nat),
  218|         "n_agree": n_agree,
  219|         "n_mismatch": len(mismatches),
  220|         "n_daily_open_slot": n_daily_open,
  221|         "n_other": n_other,
  222|         "n_missing_in_native": n_missing_native,
  223|         "n_missing_in_projected": n_missing_projected,
  224|         "mismatches": mismatches[:50],
  225|     }

### research.timeframe_ladder.parity:is_daily_open_slot  (src/research/timeframe_ladder/parity.py:101-109)
  101| def is_daily_open_slot(ts: datetime, rule: str) -> bool:
  102|     """F-080 daily-open slot: broker 00:00 on H4 (and the H1 00:00 hour)."""
  103|     if ts.minute != 0 or ts.second != 0:
  104|         return False
  105|     if rule == "H4":
  106|         return ts.hour == 0
  107|     if rule == "H1":
  108|         return ts.hour == 0
  109|     return False

### research.timeframe_ladder.parity:_ohlc_equal  (src/research/timeframe_ladder/parity.py:112-118)
  112| def _ohlc_equal(a: Candle, b: Candle) -> bool:
  113|     for field in ("open", "high", "low", "close"):
  114|         if float(getattr(a, field)) != float(getattr(b, field)):
  115|             return False
  116|     va, vb = float(a.volume), float(b.volume)
  117|     denom = max(abs(va), abs(vb), 1e-12)
  118|     return abs(va - vb) / denom <= VOL_REL_TOL
STUBS (callees outside this flow - signature + first docstring line only)
- research.resample:resample  src/research/resample.py:134  `def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:`  - Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
TRIVIAL (omitted, <= 4 lines): project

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


============================== PACKET B-0375 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0375 (tier B) - root research.timeframe_ladder.run:parent_file_identity
- Intended behaviour (spec):
  [research.timeframe_ladder.parity] (authority: src/research/timeframe_ladder/parity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - One-month XAUUSD projector parity (Program 12 Slice 1).
  - Loads a parent M15 CSV by explicit path (no R3 admission), projects H1/H4 with ``research.resample.resample``, and compares to a native HTF series on the same dates. Method: F-080 (exact OHLC on overlap; daily-open slot classified; do not widen tolerance). Certifies the projector. Not the ladder population.
  - Do not import CandleLoader or admit_csv_path. A CandleLoader XAUUSD-M15 request rewrites ``data/XAUUSD_M15.csv`` to the 2-year Phase-1 artifact.
  [research.timeframe_ladder.run] (authority: src/research/timeframe_ladder/run.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Program 12 Slice 2 runner. Research only.
  - The CLI writes ``ladder_bars.csv`` and declares its clock. This module does not call declare_in_process, admit_csv_path, or CandleLoader. It does not edit configs/production. Journal pnl_rr is not ladder y.
  - Below n_clusters 30 the returned report has no mean, no CI, and no expectancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): parent_file_identity -> load_ohlcv_csv
- Called from: scripts.research.program12_parity_one_month:main, scripts.research.timeframe_ladder:main
KNOWN (already recorded - do NOT re-report these):
- F-121: One-month XAUUSD H1/H4 ladder walked end to end and is INSUFFICIENT (0 clusters on both clocks)

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.run:parent_file_identity  (src/research/timeframe_ladder/run.py:51-65)
   51| def parent_file_identity(path: str | Path) -> dict:
   52|     """Hash the file bytes and read n / first / last. No corpus admission."""
   53|     path = Path(path)
   54|     raw = path.read_bytes()
   55|     candles = load_ohlcv_csv(path)
   56|     first = candles[0].timestamp if candles else None
   57|     last = candles[-1].timestamp if candles else None
   58|     return {
   59|         "path": DECLARED_PARENT_PATH,
   60|         "n": len(candles),
   61|         "first": first.strftime("%Y-%m-%d %H:%M:%S") if first else None,
   62|         "last": last.strftime("%Y-%m-%d %H:%M:%S") if last else None,
   63|         "sha256": hashlib.sha256(raw).hexdigest(),
   64|         "nbytes": len(raw),
   65|     }

### research.timeframe_ladder.parity:load_ohlcv_csv  (src/research/timeframe_ladder/parity.py:32-71)
   32| def load_ohlcv_csv(path: str | Path) -> list[Candle]:
   33|     """Read canonical OHLCV CSV into Candle objects. No corpus admission."""
   34|     path = Path(path)
   35|     if not path.is_file():
   36|         raise FileNotFoundError(f"load_ohlcv_csv: missing file {path}")
   37|     out: list[Candle] = []
   38|     with path.open(newline="", encoding="utf-8-sig") as fh:
   39|         reader = csv.DictReader(fh)
   40|         if reader.fieldnames is None:
   41|             raise ValueError(f"load_ohlcv_csv: empty header in {path}")
   42|         cols = {h.strip().lower(): h for h in reader.fieldnames}
   43|         for key in ("timestamp", "open", "high", "low", "close"):
   44|             if key not in cols:
   45|                 raise ValueError(
   46|                     f"load_ohlcv_csv: {path} missing column {key!r}; "
   47|                     f"have {list(reader.fieldnames)}"
   48|                 )
   49|         vol_key = cols.get("volume")
   50|         prev_ts: datetime | None = None
   51|         for i, row in enumerate(reader):
   52|             ts = parse_ohlcv_timestamp(row[cols["timestamp"]])
   53|             if prev_ts is not None and ts <= prev_ts:
   54|                 raise ValueError(
   55|                     f"load_ohlcv_csv: non-increasing timestamp at row {i}: "
   56|                     f"{prev_ts} -> {ts}"
   57|                 )
   58|             prev_ts = ts
   59|             vol = float(row[vol_key]) if vol_key and row.get(vol_key) not in (None, "") else 0.0
   60|             out.append(
   61|                 Candle(
   62|                     timestamp=ts,
   63|                     open=float(row[cols["open"]]),
   64|                     high=float(row[cols["high"]]),
   65|                     low=float(row[cols["low"]]),
   66|                     close=float(row[cols["close"]]),
   67|                     volume=vol,
   68|                     index=i,
   69|                 )
   70|             )
   71|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:parse_ohlcv_timestamp  src/data_ingestion/ohlcv_schema.py:182  `def parse_ohlcv_timestamp(raw: str) -> datetime:`  - Parse a raw timestamp string against the canonical formats. Raises

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], config_layer.crt_engine_v2.Candle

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


============================== PACKET B-0376 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0376 (tier B) - root research.timeframe_ladder.run:assert_declared_parent
- Intended behaviour (spec):
  [research.timeframe_ladder.run] (authority: src/research/timeframe_ladder/run.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Program 12 Slice 2 runner. Research only.
  - The CLI writes ``ladder_bars.csv`` and declares its clock. This module does not call declare_in_process, admit_csv_path, or CandleLoader. It does not edit configs/production. Journal pnl_rr is not ladder y.
  - Below n_clusters 30 the returned report has no mean, no CI, and no expectancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_declared_parent -> format_funnel_line [i] -> render_funnel_markdown [i]
- Called from: scripts.research.timeframe_ladder:main
KNOWN (already recorded - do NOT re-report these):
- F-121: One-month XAUUSD H1/H4 ladder walked end to end and is INSUFFICIENT (0 clusters on both clocks)

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.run:assert_declared_parent  (src/research/timeframe_ladder/run.py:68-86)
   68| def assert_declared_parent(identity: dict) -> None:
   69|     """Refuse a parent that is not the sealed Slice 2/3 window."""
   70|     want_first = DECLARED_PARENT_START.strftime("%Y-%m-%d %H:%M:%S")
   71|     want_last = DECLARED_PARENT_END.strftime("%Y-%m-%d %H:%M:%S")
   72|     problems = []
   73|     if identity.get("path") != DECLARED_PARENT_PATH:
   74|         problems.append(f"path {identity.get('path')!r}")
   75|     if identity.get("n") != DECLARED_PARENT_N:
   76|         problems.append(f"n {identity.get('n')!r}")
   77|     if identity.get("first") != want_first:
   78|         problems.append(f"first {identity.get('first')!r}")
   79|     if identity.get("last") != want_last:
   80|         problems.append(f"last {identity.get('last')!r}")
   81|     if identity.get("sha256") != EXPECTED_PARENT_SHA256:
   82|         problems.append(f"sha256 {identity.get('sha256')!r}")
   83|     if problems:
   84|         raise ParentWindowError(
   85|             "parent window does not match the sealed one-month slice: " + "; ".join(problems)
   86|         )

### research.timeframe_ladder.run:format_funnel_line  (src/research/timeframe_ladder/run.py:525-536)
  525| def format_funnel_line(report: dict) -> str:
  526|     if report.get("status") != "OK":
  527|         return f"{report.get('timeframe')} status=PLUMBING_FAILURE error={report.get('error')}"
  528|     funnel = report.get("funnel") or {}
  529|     return (
  530|         f"{report['timeframe']} projected_n={report['projected_n']} "
  531|         f"SWEEP={funnel.get('SWEEP')} DISPLACEMENT={funnel.get('DISPLACEMENT')} "
  532|         f"EXPANSION={funnel.get('EXPANSION')} RETEST={funnel.get('RETEST')} "
  533|         f"TRADE_OPENED={funnel.get('TRADE_OPENED')} journal={funnel.get('journal_trades')} "
  534|         f"n_walked={report['n_walked']} n_clusters={report['n_clusters']} "
  535|         f"verdict={report['verdict']} expectancy_published={str(report['expectancy_published']).lower()}"
  536|     )

### research.timeframe_ladder.run:render_funnel_markdown  (src/research/timeframe_ladder/run.py:539-600)
  539| def render_funnel_markdown(payload: dict) -> str:
  540|     """Counts and the pre-registered label. No R aggregate unless the floor is met."""
  541|     parent = payload["parent"]
  542|     lines = [
  543|         "# Program 12 Slice 2 funnel",
  544|         "",
  545|         "Lane: measurement / evidence. `economic_claims_allowed` is false. No G001.",
  546|         "Ladder corpus = the one-month slice (pre-registration §17, 2026-10-06).",
  547|         "Depth caveat stands. Path A long fetch stays deferred. D1 is not in this slice.",
  548|         "Native H4/D1 from 1998 stay on disk for F-080 parity.",
  549|         "",
  550|         f"- Parent: `{parent['path']}`",
  551|         f"- Bars: {parent['n']}",
  552|         f"- First: {parent['first']}",
  553|         f"- Last: {parent['last']}",
  554|         f"- sha256: `{parent['sha256']}`",
  555|         "- Contract: `MC-LADDER-XAUUSD-HTF-V1`",
  556|         "- Cost ruler on the research walk: `component_measured.v1` (SEM-015). Journal pnl is a different ruler.",
  557|         "",
  558|     ]
  559|     for report in payload["timeframes"]:
  560|         lines.append(f"## {report.get('timeframe')}")
  561|         lines.append("")
  562|         if report.get("status") != "OK":
  563|             lines.append("- Status: PLUMBING_FAILURE")
  564|             lines.append(f"- Error: {report.get('error')}")
  565|             lines.append("- expectancy_published: false")
  566|             lines.append("")
  567|             continue
  568|         funnel = report["funnel"]
  569|         lines.append(f"- Status: {report['status']}")
  570|         lines.append(f"- Projected bars: {report['projected_n']}")
  571|         lines.append(
  572|             "- Funnel: "
  573|             f"SWEEP {funnel['SWEEP']}, DISPLACEMENT {funnel['DISPLACEMENT']}, "
  574|             f"EXPANSION {funnel['EXPANSION']}, RETEST {funnel['RETEST']}, "
  575|             f"TRADE_OPENED {funnel['TRADE_OPENED']}, journal {funnel['journal_trades']}"
  576|         )
  577|         lines.append(f"- Walked (R computed, not printed): {report['n_walked']}")
  578|         lines.append(f"- Clusters: {report['n_clusters']} (floor {report['cluster_floor']})")
  579|         lines.append(f"- Stop floor widened: {report['n_floored']}")
  580|         lines.append(f"- ATR unpublished: {report['n_atr_unpublished']}")
  581|         lines.append(f"- Journal price fallback: {report['n_price_fallback']}")
  582|         lines.append(f"- Walk failures: {report['n_walk_failed']}")
  583|         lines.append(f"- Verdict: {report['verdict']}")
  584|         lines.append(f"- Failing condition: {report['failing_condition']}")
  585|         lines.append(f"- expectancy_published: {str(report['expectancy_published']).lower()}")
  586|         lines.append(f"- Controls used as a gate: {str(report['controls_applicable']).lower()}")
  587|         if report.get("notes"):
  588|             lines.append("- Notes:")
  589|             for note in report["notes"]:
  590|                 lines.append(f"  - {note}")
  591|         lines.append("")
  592|     lines.append(
  593|         "A cluster count under 30 is INSUFFICIENT. This page records the funnel and "
  594|         "whether the ladder ran. It is not an E[R] result."
  595|     )
  596|     lines.append("")
  597|     text = "\n".join(lines)
  598|     if '"mean_r"' in text or " mean_r" in text:
  599|         raise RuntimeError("funnel markdown carried a mean")
  600|     return text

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


============================== PACKET B-0377 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0377 (tier B) - root research.timeframe_ladder.run:execute_timeframe
- Intended behaviour (spec):
  [research.timeframe_ladder.controls] (authority: src/research/timeframe_ladder/controls.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Pre-registered verdict, cluster bootstrap, and matched controls.
  - CONTINUE needs n_clusters >= 30. Below that the verdict is INSUFFICIENT and these functions must not be asked to publish a gate. They exist so the rule is tested on synthetic numbers before any corpus result is read.
  [research.timeframe_ladder.run] (authority: src/research/timeframe_ladder/run.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Program 12 Slice 2 runner. Research only.
  - The CLI writes ``ladder_bars.csv`` and declares its clock. This module does not call declare_in_process, admit_csv_path, or CandleLoader. It does not edit configs/production. Journal pnl_rr is not ladder y.
  - Below n_clusters 30 the returned report has no mean, no CI, and no expectancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): latest_sweep_index -> funnel_counts [i] -> assemble_report [i] -> _control_kwargs -> cluster_bootstrap_mean_ci -> random_entry_means -> random_seeds -> percentile_rank
- Called from: research.timeframe_ladder.run:execute_timeframe, research.timeframe_ladder.run:walk_journal
KNOWN (already recorded - do NOT re-report these):
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-121: One-month XAUUSD H1/H4 ladder walked end to end and is INSUFFICIENT (0 clusters on both clocks)

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.run:latest_sweep_index  (src/research/timeframe_ladder/run.py:127-139)
  127| def latest_sweep_index(events: list[dict], entry_index: int) -> int | None:
  128|     """Most recent SWEEP transition at or before the entry bar."""
  129|     best: int | None = None
  130|     for ev in events:
  131|         if ev.get("event") != "STATE_TRANSITION" or ev.get("state_to") != "SWEEP":
  132|             continue
  133|         idx = ev.get("candle_index")
  134|         if idx is None:
  135|             continue
  136|         idx = int(idx)
  137|         if idx <= entry_index and (best is None or idx > best):
  138|             best = idx
  139|     return best

### research.timeframe_ladder.run:funnel_counts  (src/research/timeframe_ladder/run.py:107-124)
  107| def funnel_counts(events: list[dict], n_journal: int) -> dict:
  108|     """State entries plus the journal trade count. Counts only."""
  109| 
  110|     def _n(state: str) -> int:
  111|         return sum(
  112|             1
  113|             for ev in events
  114|             if ev.get("event") == "STATE_TRANSITION" and ev.get("state_to") == state
  115|         )
  116| 
  117|     return {
  118|         "SWEEP": _n("SWEEP"),
  119|         "DISPLACEMENT": _n("DISPLACEMENT"),
  120|         "EXPANSION": _n("EXPANSION"),
  121|         "RETEST": _n("RETEST"),
  122|         "TRADE_OPENED": sum(1 for ev in events if ev.get("event") == "TRADE_OPENED"),
  123|         "journal_trades": int(n_journal),
  124|     }

### research.timeframe_ladder.run:assemble_report  (src/research/timeframe_ladder/run.py:373-419)
  373| def assemble_report(
  374|     *,
  375|     timeframe: str,
  376|     parent: dict,
  377|     projected_n: int,
  378|     funnel: dict,
  379|     walk: dict,
  380|     candles,
  381| ) -> dict:
  382|     """Public report. Omits every R aggregate while expectancy_published is false."""
  383|     rows = list(walk["rows"])
  384|     n = 0 if not rows else len(set(assign_clusters(rows)))
  385|     controls = None
  386|     if n >= N_CLUSTERS_MIN and rows:
  387|         controls = _control_kwargs(rows, candles)
  388|         label = verdict(n_clusters=n, **controls)
  389|     else:
  390|         label = verdict(n_clusters=n)
  391|     report = {
  392|         "timeframe": timeframe,
  393|         "status": "OK",
  394|         "parent_path": parent["path"],
  395|         "parent_n": parent["n"],
  396|         "parent_first": parent["first"],
  397|         "parent_last": parent["last"],
  398|         "parent_sha256": parent["sha256"],
  399|         "projected_n": int(projected_n),
  400|         "funnel": funnel,
  401|         "n_journal": walk["n_journal"],
  402|         "n_walked": len(rows),
  403|         "n_clusters": n,
  404|         "n_floored": walk["n_floored"],
  405|         "n_atr_unpublished": walk["n_atr_unpublished"],
  406|         "n_price_fallback": walk["n_price_fallback"],
  407|         "n_walk_failed": walk["n_walk_failed"],
  408|         "n_diagnostic_failed": walk["n_diagnostic_failed"],
  409|         "controls_applicable": bool(label["expectancy_published"]),
  410|         "verdict": label["verdict"],
  411|         "failing_condition": label["failing_condition"],
  412|         "expectancy_published": bool(label["expectancy_published"]),
  413|         "cost_model_id": "component_measured.v1",
  414|         "cluster_floor": N_CLUSTERS_MIN,
  415|         "notes": list(walk["notes"]),
  416|     }
  417|     if label["expectancy_published"] and controls is not None:
  418|         report["control"] = controls
  419|     return _without_unpublished_r(report)

### research.timeframe_ladder.run:_control_kwargs  (src/research/timeframe_ladder/run.py:330-370)
  330| def _control_kwargs(rows: list[dict], candles) -> dict:
  331|     """CI inputs. Called only after the cluster floor is met."""
  332|     ids = assign_clusters(rows)
  333|     groups: dict[int, list[float]] = {}
  334|     long_groups: dict[int, list[float]] = {}
  335|     short_groups: dict[int, list[float]] = {}
  336|     for row, cid in zip(rows, ids):
  337|         if row.get("passive_r") is None:
  338|             return {
  339|                 "ci_low_vs_drift": None,
  340|                 "random_percentile": None,
  341|                 "long_ci_low": None,
  342|                 "short_ci_low": None,
  343|             }
  344|         delta = float(row["net_r"]) - float(row["passive_r"])
  345|         groups.setdefault(cid, []).append(delta)
  346|         side_map = long_groups if row["direction"] == "long" else short_groups
  347|         side_map.setdefault(cid, []).append(delta)
  348| 
  349|     def _low(grouped: dict[int, list[float]]) -> float | None:
  350|         if not grouped:
  351|             return None
  352|         return float(cluster_bootstrap_mean_ci(list(grouped.values()))["low"])
  353| 
  354|     closes = [float(c.close) for c in candles]
  355|     templates = [
  356|         {"direction": row["direction"], "holding": int(row["holding"]), "risk": float(row["risk"])}
  357|         for row in rows
  358|     ]
  359|     try:
  360|         samples = random_entry_means(closes, templates, random_seeds())
  361|         crt_mean = sum(float(r["net_r"]) for r in rows) / len(rows)
  362|         rank = percentile_rank(crt_mean, samples)
  363|     except ValueError:
  364|         rank = None
  365|     return {
  366|         "ci_low_vs_drift": _low(groups),
  367|         "random_percentile": rank,
  368|         "long_ci_low": _low(long_groups),
  369|         "short_ci_low": _low(short_groups),
  370|     }

### research.timeframe_ladder.controls:cluster_bootstrap_mean_ci  (src/research/timeframe_ladder/controls.py:84-107)
   84| def cluster_bootstrap_mean_ci(
   85|     groups: list[list[float]],
   86|     *,
   87|     seed: int = BOOTSTRAP_SEED,
   88|     draws: int = BOOTSTRAP_DRAWS,
   89| ) -> dict:
   90|     """Percentile 95% CI of the size-weighted mean. Resamples whole clusters."""
   91|     if not groups or any(len(g) == 0 for g in groups):
   92|         raise ValueError("cluster_bootstrap_mean_ci: every cluster needs at least one value")
   93|     if draws < 2:
   94|         raise ValueError("cluster_bootstrap_mean_ci: draws must be >= 2")
   95|     flat = [x for g in groups for x in g]
   96|     point = sum(flat) / len(flat)
   97|     rng = random.Random(seed)
   98|     k = len(groups)
   99|     samples = []
  100|     for _ in range(draws):
  101|         picked = [groups[rng.randrange(k)] for _ in range(k)]
  102|         pooled = [x for g in picked for x in g]
  103|         samples.append(sum(pooled) / len(pooled))
  104|     samples.sort()
  105|     low = samples[int(0.025 * (draws - 1))]
  106|     high = samples[int(0.975 * (draws - 1))]
  107|     return {"mean": point, "low": low, "high": high, "draws": draws, "seed": seed}

### research.timeframe_ladder.controls:random_entry_means  (src/research/timeframe_ladder/controls.py:114-152)
  114| def random_entry_means(
  115|     closes: list[float],
  116|     templates: list[dict],
  117|     seeds: list[int],
  118| ) -> list[float]:
  119|     """One mark-to-close mean per seed. Not a second BacktestRunner.
  120| 
  121|     Each template carries `direction`, `holding` (bars after the entry bar), and
  122|     `risk`. A seed draws one start bar per template among bars that still have
  123|     `holding` closes ahead, then averages `passive_drift_r` across the templates.
  124|     """
  125|     if not templates:
  126|         raise ValueError("random_entry_means: no templates")
  127|     if not seeds:
  128|         raise ValueError("random_entry_means: no seeds")
  129|     means: list[float] = []
  130|     for seed in seeds:
  131|         rng = random.Random(int(seed))
  132|         sample: list[float] = []
  133|         for spec in templates:
  134|             holding = int(spec["holding"])
  135|             if holding < 0:
  136|                 raise ValueError(f"random_entry_means: negative holding {holding}")
  137|             last = len(closes) - 1 - holding
  138|             if last < 0:
  139|                 raise ValueError(
  140|                     f"random_entry_means: series length {len(closes)} cannot hold {holding} bars"
  141|                 )
  142|             start = rng.randrange(0, last + 1)
  143|             sample.append(
  144|                 passive_drift_r(
  145|                     closes[start],
  146|                     closes[start + holding],
  147|                     float(spec["risk"]),
  148|                     str(spec["direction"]),
  149|                 )
  150|             )
  151|         means.append(sum(sample) / len(sample))
  152|     return means

### research.timeframe_ladder.controls:percentile_rank  (src/research/timeframe_ladder/controls.py:76-81)
   76| def percentile_rank(value: float, sample: list[float]) -> float:
   77|     """Percent of the sample strictly below `value`. Above the 95th means > 95."""
   78|     if not sample:
   79|         raise ValueError("percentile_rank: empty sample")
   80|     below = sum(1 for x in sample if x < value)
   81|     return 100.0 * below / len(sample)
STUBS (callees outside this flow - signature + first docstring line only)
- research.timeframe_ladder.clusters:assign_clusters  src/research/timeframe_ladder/clusters.py:29  `def assign_clusters(rows: list[dict]) -> list[int]:`  - Return a 0-based cluster id per row, in first-seen order.
- research.timeframe_ladder.controls:verdict  src/research/timeframe_ladder/controls.py:19  `def verdict(`  - Return the pre-registered label. n_clusters < 30 ignores every other input.
- research.timeframe_ladder.run:_without_unpublished_r  src/research/timeframe_ladder/run.py:422  `def _without_unpublished_r(report: dict) -> dict:`
- research.timeframe_ladder.controls:passive_drift_r  src/research/timeframe_ladder/controls.py:58  `def passive_drift_r(entry: float, mark: float, risk: float, direction: str) -> float:`  - Close-to-close drift over the holding window, in the trade's R units.
TRIVIAL (omitted, <= 4 lines): random_seeds

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_n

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


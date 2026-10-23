
============================== PACKET B-0002 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0002 (tier B) - root data_ingestion.clock_detector:detect_clock
- Intended behaviour (spec):
  [data_ingestion.clock_detector] (authority: src/data_ingestion/clock_detector.py module docstring; F-066)
  - ADVISORY evidence for a human clock review only; zero admission authority, never a verdict of record.
  - Tests: T2 reference cross-correlation vs a corpus declared UTC; T1 seasonal DST step over NY DST on/off dates (needs a reference); T4 NY-vs-EU DST disagreement windows; T3 daily boundary.
  - A zero within-file step is NOT proof of a fixed offset (the broker day boundary is defined in the broker clock, so the shift is absorbed).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _intraday_range_profile -> _t1_seasonal_step [i] -> _t4_ny_vs_eu [i] -> _eu_is_dst_on_date -> _t3_daily_boundary [i] -> _verdict [i]
- Called from: data_ingestion.clock_detector:_shift_vs_reference, data_ingestion.clock_detector:detect_clock

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.clock_detector:_intraday_range_profile  (src/data_ingestion/clock_detector.py:141-168)
  141| def _intraday_range_profile(
  142|     df: pd.DataFrame, bins: int
  143| ) -> tuple[Optional[np.ndarray], int]:
  144|     """Mean realized range (high-low)/close by minute-of-day bin, z-scored.
  145| 
  146|     Returns (profile, bins_filled). A broker feed whose trading day runs 01:00->23:45 legitimately
  147|     has NO bars in some minute-of-day bins — measured on `data/mt5/XAUUSD_M15.csv`, the 00:00 hour
  148|     is empty. Those bins are filled with the profile mean (neutral after z-scoring) rather than
  149|     treated as a fatal defect, up to `_MAX_EMPTY_BIN_FRAC`; beyond that the profile is too sparse
  150|     to align and the caller reports INSUFFICIENT. `bins_filled` is surfaced as evidence so a
  151|     reviewer can see how much of the profile was inferred rather than measured.
  152|     """
  153|     ts = df["timestamp"]
  154|     step = 1440 // bins
  155|     idx = ((ts.dt.hour * 60 + ts.dt.minute) // step).astype(int).clip(0, bins - 1)
  156|     close = pd.to_numeric(df["close"], errors="coerce")
  157|     rng = (pd.to_numeric(df["high"], errors="coerce")
  158|            - pd.to_numeric(df["low"], errors="coerce")) / close.replace(0, np.nan)
  159|     prof = pd.Series(rng.values, index=idx.values).groupby(level=0).mean().reindex(range(bins))
  160| 
  161|     empty = int(prof.isna().sum())
  162|     if empty > int(_MAX_EMPTY_BIN_FRAC * bins):
  163|         return None, empty
  164|     if empty:
  165|         prof = prof.fillna(prof.mean())
  166|     v = prof.to_numpy(dtype=float)
  167|     sd = float(v.std())
  168|     return (None if sd == 0 else (v - v.mean()) / sd), empty

### data_ingestion.clock_detector:_t1_seasonal_step  (src/data_ingestion/clock_detector.py:244-277)
  244| def _t1_seasonal_step(df: pd.DataFrame, ref: Optional[pd.DataFrame]) -> dict[str, Any]:
  245|     if ref is None:
  246|         return {"status": "NO_REFERENCE",
  247|                 "note": ("DST is invisible from a single series - the broker's day boundary is "
  248|                          "defined in the broker's own clock, so the seasonal shift is absorbed. "
  249|                          "Needs a declared-UTC reference.")}
  250| 
  251|     on = _shift_vs_reference(df, ref, predicate=_ny_is_dst_on_date)
  252|     off = _shift_vs_reference(df, ref, predicate=lambda d: not _ny_is_dst_on_date(d))
  253|     if on.get("status") != "OK" or off.get("status") != "OK":
  254|         return {"status": "INSUFFICIENT", "dst_on": on, "dst_off": off,
  255|                 "note": "one or both DST regimes lack enough overlapping data"}
  256| 
  257|     step = round(on["shift_hours"] - off["shift_hours"], 3)
  258|     # A real clock does one of exactly two things across a DST boundary: nothing (fixed offset) or
  259|     # a 1h step. Anything else — measured +6.50h on data/mt5/GBPUSD_M15.csv — is a failed
  260|     # alignment, NOT evidence of a fixed offset. Classifying it UNSTABLE stops the verdict layer
  261|     # from converting measurement noise into a confident claim.
  262|     if abs(step) <= _STEP_TOL:
  263|         step_class = "NO_DST"
  264|     elif abs(abs(step) - 1.0) <= _STEP_TOL:
  265|         step_class = "DST"
  266|     else:
  267|         step_class = "UNSTABLE"
  268|     return {
  269|         "status": "OK",
  270|         "shift_hours_ny_dst_on": on["shift_hours"],
  271|         "shift_hours_ny_dst_off": off["shift_hours"],
  272|         "step_hours": step,
  273|         "step_class": step_class,
  274|         "observes_dst": step_class == "DST",
  275|         "min_regime_correlation": round(min(on["correlation"], off["correlation"]), 4),
  276|         "dst_on": on, "dst_off": off,
  277|     }

### data_ingestion.clock_detector:_t4_ny_vs_eu  (src/data_ingestion/clock_detector.py:281-314)
  281| def _t4_ny_vs_eu(df: pd.DataFrame, ref: Optional[pd.DataFrame], t1: dict) -> dict[str, Any]:
  282|     """In every US/EU mismatch window NY is on DST and the EU is not.
  283| 
  284|     So a server on the NY calendar shows its SUMMER offset there; one on the EU calendar shows its
  285|     WINTER offset. Compare the mismatch-window shift against T1's two seasonal shifts.
  286|     """
  287|     if ref is None:
  288|         return {"status": "NO_REFERENCE"}
  289|     if t1.get("status") != "OK" or not t1.get("observes_dst"):
  290|         return {"status": "NOT_APPLICABLE",
  291|                 "note": "only meaningful once T1 shows the feed observes DST"}
  292| 
  293|     res = _shift_vs_reference(
  294|         df, ref, predicate=lambda d: _ny_is_dst_on_date(d) != _eu_is_dst_on_date(d)
  295|     )
  296|     if res.get("status") != "OK":
  297|         return {"status": "INSUFFICIENT", "detail": res,
  298|                 "note": ("the US/EU calendars disagree only ~5 weeks/year; this corpus does not "
  299|                          "cover enough of them to separate the two calendars")}
  300| 
  301|     d_ny = abs(res["shift_hours"] - t1["shift_hours_ny_dst_on"])
  302|     d_eu = abs(res["shift_hours"] - t1["shift_hours_ny_dst_off"])
  303|     if abs(d_ny - d_eu) < _STEP_TOL:
  304|         calendar = "AMBIGUOUS"
  305|     else:
  306|         calendar = "AMERICA_NEW_YORK" if d_ny < d_eu else "EUROPE"
  307|     return {
  308|         "status": "OK",
  309|         "mismatch_days": res["days"],
  310|         "shift_hours_mismatch_window": res["shift_hours"],
  311|         "distance_to_ny_summer": round(d_ny, 3),
  312|         "distance_to_eu_winter": round(d_eu, 3),
  313|         "calendar": calendar,
  314|     }

### data_ingestion.clock_detector:_t3_daily_boundary  (src/data_ingestion/clock_detector.py:318-330)
  318| def _t3_daily_boundary(ts: pd.Series) -> dict[str, Any]:
  319|     by_day = ts.groupby(ts.dt.date)
  320|     first = Counter(by_day.min().dt.strftime("%H:%M")).most_common(1)
  321|     last = Counter(by_day.max().dt.strftime("%H:%M")).most_common(1)
  322|     modal_open = first[0][0] if first else None
  323|     return {
  324|         "modal_day_open": modal_open,
  325|         "modal_day_close": last[0][0] if last else None,
  326|         "days_observed": int(by_day.ngroups),
  327|         "opens_at_utc_midnight": modal_open == "00:00",
  328|         "note": ("consistent-with only - the day boundary is expressed in the FILE's own clock, "
  329|                  "so it cannot distinguish a fixed offset from a DST-observing server"),
  330|     }

### data_ingestion.clock_detector:_verdict  (src/data_ingestion/clock_detector.py:334-399)
  334| def _verdict(t1: dict, t2: dict, t3: dict, t4: dict) -> tuple[str, str, list[str]]:
  335|     why: list[str] = []
  336|     utc_open = t3.get("opens_at_utc_midnight")
  337| 
  338|     # No absolute reference: T1/T4 are structurally unavailable. Say so; never guess a DST answer.
  339|     if t2.get("status") == "NO_REFERENCE":
  340|         why.append("T2/T1/T4: no declared-UTC reference corpus - DST and offset are not "
  341|                    "measurable from a single series (see module docstring)")
  342|         why.append(f"T3: day opens {t3.get('modal_day_open')} / closes {t3.get('modal_day_close')}")
  343|         if utc_open:
  344|             why.append("T3 is CONSISTENT WITH UTC but cannot confirm it alone")
  345|             return VERDICT_UTC, CONF_LOW, why
  346|         return VERDICT_INCONCLUSIVE, CONF_LOW, why
  347| 
  348|     if t2.get("status") != "OK":
  349|         why.append(f"T2 {t2.get('status')}: {t2.get('note', 'no usable overlap with the reference')}")
  350|         why.append(f"T3: day opens {t3.get('modal_day_open')}")
  351|         return VERDICT_INCONCLUSIVE, CONF_LOW, why
  352| 
  353|     shift = t2["shift_hours"]
  354|     why.append(f"T2: {shift:+.2f}h vs the declared-UTC reference "
  355|                f"(r={t2['correlation']}, {t2['days']}d)")
  356| 
  357|     # Weak profile alignment caps every downstream claim — a shift read off a flat correlation
  358|     # peak is a guess wearing a number.
  359|     r_min = t1.get("min_regime_correlation")
  360|     weak = r_min is not None and r_min < _MIN_CORR_HIGH
  361|     cap = (lambda c: CONF_MEDIUM if (weak and c == CONF_HIGH) else c)
  362|     if weak:
  363|         why.append(f"correlation floor: weakest regime r={r_min} < {_MIN_CORR_HIGH} -> "
  364|                    f"confidence capped")
  365| 
  366|     if t1.get("step_class") == "UNSTABLE":
  367|         why.append(f"T1: seasonal step {t1['step_hours']:+.2f}h is neither ~0 nor ~1h - a real "
  368|                    f"clock does one or the other, so this alignment is UNRELIABLE, not evidence "
  369|                    f"of a fixed offset")
  370|         return VERDICT_INCONCLUSIVE, CONF_LOW, why
  371| 
  372|     if t1.get("status") == "OK" and t1.get("observes_dst"):
  373|         why.append(f"T1: seasonal step {t1['step_hours']:+.2f}h "
  374|                    f"({t1['shift_hours_ny_dst_on']:+.2f}h NY-DST-on vs "
  375|                    f"{t1['shift_hours_ny_dst_off']:+.2f}h off) -> the feed OBSERVES DST")
  376|         cal = t4.get("calendar")
  377|         if cal == "AMERICA_NEW_YORK":
  378|             why.append(f"T4: over {t4['mismatch_days']}d of US/EU calendar mismatch the offset "
  379|                        f"matches the NY summer regime -> America/New_York calendar")
  380|             return VERDICT_MT5_NY, cap(CONF_HIGH), why
  381|         if cal == "EUROPE":
  382|             why.append(f"T4: mismatch-window offset matches the EU regime -> NOT New York")
  383|             return VERDICT_DST_NON_NY, cap(CONF_MEDIUM), why
  384|         why.append(f"T4 {t4.get('status')}: {t4.get('note', 'calendar not separable')} - "
  385|                    f"NY-vs-EU unresolved, so this is a DST-observing feed assumed to be the "
  386|                    f"documented MT5 server (broker_clock)")
  387|         return VERDICT_MT5_NY, cap(CONF_MEDIUM), why
  388| 
  389|     if t1.get("step_class") == "NO_DST":
  390|         why.append(f"T1: seasonal step {t1['step_hours']:+.2f}h -> fixed offset, no DST")
  391|         if abs(shift) < _ON_HOUR_TOL:
  392|             why.append("T2 shift is ~0 -> the candidate is on the reference's clock")
  393|             return VERDICT_UTC, cap(CONF_HIGH), why
  394|         return VERDICT_FIXED_OFFSET, cap(CONF_HIGH), why
  395| 
  396|     why.append(f"T1 {t1.get('status')}: {t1.get('note', 'seasonal step not determinable')}")
  397|     if abs(shift) < _ON_HOUR_TOL:
  398|         return VERDICT_UTC, CONF_MEDIUM, why
  399|     return VERDICT_FIXED_OFFSET, CONF_LOW, why
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.clock_detector:_shift_vs_reference  src/data_ingestion/clock_detector.py:171  `def _shift_vs_reference(`  - Best circular shift (hours) aligning `cand`'s intraday profile onto `ref`'s.
- features.broker_clock:_ny_is_dst_on_date  src/features/broker_clock.py:61  `def _ny_is_dst_on_date(d) -> bool:`  - Whether America/New_York observes DST at local noon on calendar date `d`.
TRIVIAL (omitted, <= 4 lines): _eu_is_dst_on_date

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


============================== PACKET B-0003 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0003 (tier B) - root data_ingestion.clock_detector:detect_clock
- Intended behaviour (spec):
  [data_ingestion.clock_detector] (authority: src/data_ingestion/clock_detector.py module docstring; F-066)
  - ADVISORY evidence for a human clock review only; zero admission authority, never a verdict of record.
  - Tests: T2 reference cross-correlation vs a corpus declared UTC; T1 seasonal DST step over NY DST on/off dates (needs a reference); T4 NY-vs-EU DST disagreement windows; T3 daily boundary.
  - A zero within-file step is NOT proof of a fixed offset (the broker day boundary is defined in the broker clock, so the shift is absorbed).
  [data_ingestion.ohlcv_schema] (authority: src/data_ingestion/ohlcv_schema.py module docstring)
  - Single source of truth for the historical-data column contract: six mandatory fields, no defaults, no auto-generation, no column substitution, no zero/one-fill.
  - Missing column, or NaN / non-numeric / negative volume / inconsistent high-low values, is a schema violation and must fail fast.
  - Three phases: PRESENCE (six columns exist), INTEGRITY (no NaN, volume >= 0, high/low consistent), PROVENANCE (require_reviewed_clock).
  - parse_ohlcv_timestamp accepts only OHLCV_DATE_FORMATS (the %d/%m/%Y %H:%M entry is day-first); an unparseable timestamp is a schema violation.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): detect_clock -> load_raw_ohlcv -> resolve_ohlcv_headers -> require_unique_ohlcv_headers -> require_ohlcv_columns -> _t2_reference_xcorr -> _shift_vs_reference -> _mask_by_date
- Called from: analytics.sl_tp_comparator:SLTPComparator.load_candles_from_csv, data_ingestion.clock_detector:_t1_seasonal_step, data_ingestion.clock_detector:_t4_ny_vs_eu, data_ingestion.dataset_integrity:_stream_candles, data_ingestion.historical_fetcher:HistoricalFetcher._load_from_csv

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.clock_detector:detect_clock  (src/data_ingestion/clock_detector.py:402-429)
  402| def detect_clock(path: str | Path, *, reference: Optional[pd.DataFrame] = None) -> dict[str, Any]:
  403|     """Run T1-T4 and return an ADVISORY evidence bundle. Deterministic; read-only.
  404| 
  405|     The returned dict is stored in a record's `detector` field and printed during review. It never
  406|     decides anything on its own — see the module docstring.
  407|     """
  408|     df = load_raw_ohlcv(path)
  409|     ts = df["timestamp"]
  410|     t2 = _t2_reference_xcorr(df, reference)
  411|     t1 = _t1_seasonal_step(df, reference)
  412|     t4 = _t4_ny_vs_eu(df, reference, t1)
  413|     t3 = _t3_daily_boundary(ts)
  414|     verdict, confidence, why = _verdict(t1, t2, t3, t4)
  415|     return {
  416|         "verdict": verdict,
  417|         "confidence": confidence,
  418|         "authority": "ADVISORY_ONLY - a human declares the clock; this never sets user_reviewed",
  419|         "reasoning": why,
  420|         "rows_inspected": int(len(df)),
  421|         "first_timestamp": str(ts.min()),
  422|         "last_timestamp": str(ts.max()),
  423|         "tests": {
  424|             "t1_seasonal_step": t1,
  425|             "t2_reference_xcorr": t2,
  426|             "t3_daily_boundary": t3,
  427|             "t4_ny_vs_eu": t4,
  428|         },
  429|     }

### data_ingestion.clock_detector:load_raw_ohlcv  (src/data_ingestion/clock_detector.py:102-137)
  102| def load_raw_ohlcv(path: str | Path, *, max_rows: int = _MAX_ROWS) -> pd.DataFrame:
  103|     """Read a corpus RAW for inspection — no Phase-3 gate (see module docstring).
  104| 
  105|     Returns a frame with a tz-naive `timestamp` column plus the OHLCV columns, canonically named.
  106|     """
  107|     p = Path(path)
  108|     if p.suffix.lower() in (".xlsx", ".xlsm", ".xls"):
  109|         try:
  110|             df = pd.read_excel(p, nrows=max_rows)
  111|         except ImportError as exc:                       # openpyxl absent
  112|             raise ImportError(
  113|                 f"Reading {p.name} needs an Excel engine (openpyxl). Install it, or export the "
  114|                 f"corpus to CSV first."
  115|             ) from exc
  116|     else:
  117|         df = pd.read_csv(p, nrows=max_rows)
  118| 
  119|     resolved = resolve_ohlcv_headers(df.columns)
  120|     # Split date+time corpora: synthesize the timestamp the way CandleLoader.stream does.
  121|     if "timestamp" not in resolved:
  122|         lower = {str(c).strip().lower(): c for c in df.columns}
  123|         if "date" in lower and "time" in lower:
  124|             df = df.copy()
  125|             df["timestamp"] = (
  126|                 df[lower["date"]].astype(str).str.strip() + " "
  127|                 + df[lower["time"]].astype(str).str.strip()
  128|             )
  129|             resolved["timestamp"] = "timestamp"
  130|     require_ohlcv_columns(set(resolved), source=f"Historical dataset {p}")
  131| 
  132|     out = df.rename(columns={v: k for k, v in resolved.items()})
  133|     out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
  134|     out = out.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)
  135|     if out.empty:
  136|         raise ValueError(f"{p}: no parseable timestamps.")
  137|     return out[["timestamp", "open", "high", "low", "close", "volume"]]

### data_ingestion.ohlcv_schema:resolve_ohlcv_headers  (src/data_ingestion/ohlcv_schema.py:223-239)
  223| def resolve_ohlcv_headers(fieldnames: Iterable[str]) -> dict:
  224|     """
  225|     Map each canonical OHLCV field to the actual header present in `fieldnames`
  226|     (case-insensitive, known synonyms allowed). Returns only the fields that
  227|     resolve; the caller enforces presence via
  228|     ``require_ohlcv_columns(resolved.keys())``.
  229|     """
  230|     fieldnames = list(fieldnames)
  231|     require_unique_ohlcv_headers(fieldnames)
  232|     lower_to_actual = {str(h).strip().lower(): h for h in fieldnames}
  233|     resolved: dict = {}
  234|     for canonical, aliases in OHLCV_HEADER_ALIASES.items():
  235|         for alias in aliases:
  236|             if alias in lower_to_actual:
  237|                 resolved[canonical] = lower_to_actual[alias]
  238|                 break
  239|     return resolved

### data_ingestion.ohlcv_schema:require_unique_ohlcv_headers  (src/data_ingestion/ohlcv_schema.py:208-220)
  208| def require_unique_ohlcv_headers(
  209|     fieldnames: Iterable[str], *, source: str = "Historical dataset"
  210| ) -> None:
  211|     """Raise ValueError if any header (case-insensitive, after strip) appears
  212|     more than once — e.g. ``timestamp open high low close volume volume``. A
  213|     duplicate column silently shadows the real one under set-based presence
  214|     checks, so it must fail fast."""
  215|     counts = Counter(str(h).strip().lower() for h in fieldnames)
  216|     dupes = sorted(h for h, n in counts.items() if h and n > 1)
  217|     if dupes:
  218|         raise ValueError(
  219|             f"{source} has duplicate column headers: " + ", ".join(dupes)
  220|         )

### data_ingestion.ohlcv_schema:require_ohlcv_columns  (src/data_ingestion/ohlcv_schema.py:243-251)
  243| def require_ohlcv_columns(
  244|     columns: Iterable[str], *, source: str = "Historical dataset"
  245| ) -> None:
  246|     """Raise ValueError if any of the six mandatory columns is absent."""
  247|     missing = REQUIRED_OHLCV_COLUMNS - set(columns)
  248|     if missing:
  249|         raise ValueError(
  250|             f"{source} missing required columns: " + ", ".join(sorted(missing))
  251|         )

### data_ingestion.clock_detector:_t2_reference_xcorr  (src/data_ingestion/clock_detector.py:235-240)
  235| def _t2_reference_xcorr(df: pd.DataFrame, ref: Optional[pd.DataFrame]) -> dict[str, Any]:
  236|     if ref is None:
  237|         return {"status": "NO_REFERENCE",
  238|                 "note": ("no corpus is declared UTC in the registry, so there is no absolute "
  239|                          "reference; review a Binance corpus first to bootstrap")}
  240|     return _shift_vs_reference(df, ref)

### data_ingestion.clock_detector:_shift_vs_reference  (src/data_ingestion/clock_detector.py:171-224)
  171| def _shift_vs_reference(
  172|     cand: pd.DataFrame, ref: pd.DataFrame, *, predicate=None, bins: int = _PROFILE_BINS
  173| ) -> dict[str, Any]:
  174|     """Best circular shift (hours) aligning `cand`'s intraday profile onto `ref`'s.
  175| 
  176|     Positive means the candidate's clock RUNS AHEAD of the reference by that many hours — i.e.
  177|     subtract it to reach the reference clock. Restricted to the overlapping date range so a
  178|     structural break in either corpus cannot masquerade as an offset.
  179| 
  180|     `predicate(date) -> bool` subsets BOTH sides by the SAME dates. Masking only the candidate
  181|     (and leaving the reference at its full range) smears the two DST regimes together: measured on
  182|     XAUUSD vs BTCUSDT, unmatched masking reported +2.0h for both regimes — a spurious zero step
  183|     that contradicted broker_clock's twice-confirmed 1h seasonal split. With matched masks the
  184|     same data yields +3.0h (NY-DST-on) and +2.0h (off), r=0.687/0.712, reproducing broker_clock's
  185|     -3h Apr-Sep / -2h Nov-Feb (r=0.675/0.709). Always mask both sides.
  186|     """
  187|     lo = max(cand["timestamp"].min(), ref["timestamp"].min())
  188|     hi = min(cand["timestamp"].max(), ref["timestamp"].max())
  189|     if lo >= hi:
  190|         return {"status": "NO_OVERLAP",
  191|                 "note": "candidate and reference corpora do not overlap in time"}
  192| 
  193|     a = cand[(cand["timestamp"] >= lo) & (cand["timestamp"] <= hi)]
  194|     b = ref[(ref["timestamp"] >= lo) & (ref["timestamp"] <= hi)]
  195|     if predicate is not None:
  196|         a, b = _mask_by_date(a, predicate), _mask_by_date(b, predicate)
  197|     days = int(a["timestamp"].dt.date.nunique())
  198|     if days < _MIN_DAYS_SUBSET:
  199|         return {"status": "INSUFFICIENT", "days": days,
  200|                 "note": f"needs >= {_MIN_DAYS_SUBSET} days in the overlap, have {days}"}
  201| 
  202|     pa, filled_a = _intraday_range_profile(a, bins)
  203|     pb, filled_b = _intraday_range_profile(b, bins)
  204|     if pa is None or pb is None:
  205|         return {"status": "INSUFFICIENT", "days": days,
  206|                 "empty_bins_candidate": filled_a, "empty_bins_reference": filled_b,
  207|                 "note": (f"intraday profile too sparse (> {_MAX_EMPTY_BIN_FRAC:.0%} of {bins} "
  208|                          f"bins empty) or zero variance")}
  209| 
  210|     n = len(pa)
  211|     # corr(pa, pb rolled by s): the roll that best aligns the reference onto the candidate.
  212|     corrs = [(float(np.dot(pa, np.roll(pb, s)) / n), s) for s in range(n)]
  213|     best_corr, best_shift = max(corrs, key=lambda t: t[0])
  214|     hours = ((best_shift * (24.0 / bins)) + 12.0) % 24.0 - 12.0        # wrap to (-12, +12]
  215|     return {
  216|         "status": "OK",
  217|         "days": days,
  218|         "overlap_start": str(lo), "overlap_end": str(hi),
  219|         "shift_hours": round(hours, 3),
  220|         "correlation": round(best_corr, 4),
  221|         "on_the_hour": bool(abs(hours - round(hours)) < _ON_HOUR_TOL),
  222|         "filled_bins_candidate": filled_a,
  223|         "filled_bins_reference": filled_b,
  224|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.clock_detector:_t1_seasonal_step  src/data_ingestion/clock_detector.py:244  `def _t1_seasonal_step(df: pd.DataFrame, ref: Optional[pd.DataFrame]) -> dict[str, Any]:`
- data_ingestion.clock_detector:_t4_ny_vs_eu  src/data_ingestion/clock_detector.py:281  `def _t4_ny_vs_eu(df: pd.DataFrame, ref: Optional[pd.DataFrame], t1: dict) -> dict[str, Any]:`  - In every US/EU mismatch window NY is on DST and the EU is not.
- data_ingestion.clock_detector:_t3_daily_boundary  src/data_ingestion/clock_detector.py:318  `def _t3_daily_boundary(ts: pd.Series) -> dict[str, Any]:`
- data_ingestion.clock_detector:_verdict  src/data_ingestion/clock_detector.py:334  `def _verdict(t1: dict, t2: dict, t3: dict, t4: dict) -> tuple[str, str, list[str]]:`
- data_ingestion.clock_detector:_intraday_range_profile  src/data_ingestion/clock_detector.py:141  `def _intraday_range_profile(`  - Mean realized range (high-low)/close by minute-of-day bin, z-scored.
TRIVIAL (omitted, <= 4 lines): _mask_by_date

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


============================== PACKET B-0023 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0023 (tier B) - root data_ingestion.historical_fetcher:HistoricalFetcher.detect_gaps
- Intended behaviour (spec):
  [data_ingestion.historical_fetcher] (authority: src/data_ingestion/historical_fetcher.py module docstring; config section data_ingestion)
  - Per pair and timeframe the priority chain is: (1) local TimescaleDB serves existing rows and only the missing range is fetched, (2) MT5 Python API if connected and mt5_enabled, (3) CSV fallback {pair}_{timeframe}.csv from csv_fallback_dir.
  - Settings come from the production config section "data_ingestion" (strict reads; no silent defaults, CLAUDE.md 6.5).
  - NOTE: this module predates the Corpus SSOT; its output is not an admitted corpus (CORPUS_AUTHORITY.md: only corpus_gate.admit_corpus admits).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HistoricalFetcher.detect_gaps -> HistoricalFetcher.load -> _parse_date -> HistoricalFetcher._load_from_db -> _DBConnection.__init__ -> OHLCVRow.__init__ -> HistoricalFetcher._load_from_csv -> _parse_csv_ts
- Called from: data_ingestion.historical_fetcher:HistoricalFetcher._fetch_from_mt5, data_ingestion.historical_fetcher:HistoricalFetcher._fetch_rows, data_ingestion.historical_fetcher:HistoricalFetcher._insert_rows, data_ingestion.historical_fetcher:HistoricalFetcher._stored_range, data_ingestion.historical_fetcher:HistoricalFetcher.fetch_and_store

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.historical_fetcher:HistoricalFetcher.detect_gaps  (src/data_ingestion/historical_fetcher.py:354-386)
  354|     def detect_gaps(
  355|         self,
  356|         pair:      str,
  357|         timeframe: str,
  358|         start:     str,
  359|         end:       str,
  360|     ) -> List[Tuple[datetime, datetime]]:
  361|         """
  362|         Detect timestamp gaps larger than expected candle interval.
  363|         Returns list of (gap_start, gap_end) tuples.
  364|         Logs a WARNING per gap — does not raise.
  365|         """
  366|         rows = self.load(pair, timeframe, start, end)
  367|         if len(rows) < 2:
  368|             return []
  369| 
  370|         interval_sec = _tf_to_seconds(timeframe)
  371|         gaps: List[Tuple[datetime, datetime]] = []
  372| 
  373|         for i in range(1, len(rows)):
  374|             delta = (rows[i].ts - rows[i - 1].ts).total_seconds()
  375|             if delta > interval_sec * 1.5:
  376|                 gap = (rows[i - 1].ts, rows[i].ts)
  377|                 gaps.append(gap)
  378|                 logger.warning(
  379|                     "Gap detected in %s %s: %s → %s (%.0f min missing)",
  380|                     pair, timeframe,
  381|                     rows[i - 1].ts.isoformat(),
  382|                     rows[i].ts.isoformat(),
  383|                     (delta - interval_sec) / 60,
  384|                 )
  385| 
  386|         return gaps

### data_ingestion.historical_fetcher:HistoricalFetcher.load  (src/data_ingestion/historical_fetcher.py:296-323)
  296|     def load(
  297|         self,
  298|         pair:      str,
  299|         timeframe: str,
  300|         start:     str,
  301|         end:       str,
  302|     ) -> List[OHLCVRow]:
  303|         """
  304|         Load rows from TimescaleDB for the given range.
  305|         Falls back to CSV if DB unavailable or empty.
  306| 
  307|         Returns list of OHLCVRow sorted by ts ascending.
  308|         """
  309|         pair      = pair.upper()
  310|         timeframe = timeframe.upper()
  311|         start_dt  = _parse_date(start)
  312|         end_dt    = _parse_date(end)
  313| 
  314|         if _PSYCOPG2_AVAILABLE:
  315|             try:
  316|                 return self._load_from_db(pair, timeframe, start_dt, end_dt)
  317|             except Exception as exc:
  318|                 logger.warning(
  319|                     "DB load failed for %s %s (%s) — falling back to CSV.",
  320|                     pair, timeframe, exc,
  321|                 )
  322| 
  323|         return self._load_from_csv(pair, timeframe, start_dt, end_dt)

### data_ingestion.historical_fetcher:_parse_date  (src/data_ingestion/historical_fetcher.py:555-563)
  555| def _parse_date(date_str: str) -> datetime:
  556|     """Parse YYYY-MM-DD or ISO-8601 string to UTC-aware datetime."""
  557|     for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
  558|         try:
  559|             dt = datetime.strptime(date_str, fmt)
  560|             return dt.replace(tzinfo=timezone.utc)
  561|         except ValueError:
  562|             continue
  563|     raise ValueError(f"Cannot parse date string: {date_str!r}")

### data_ingestion.historical_fetcher:HistoricalFetcher._load_from_db  (src/data_ingestion/historical_fetcher.py:431-451)
  431|     def _load_from_db(
  432|         self,
  433|         pair:      str,
  434|         timeframe: str,
  435|         start_dt:  datetime,
  436|         end_dt:    datetime,
  437|     ) -> List[OHLCVRow]:
  438|         sql = f"""
  439|             SELECT ts, pair, timeframe, open, high, low, close, volume
  440|             FROM {self._table}
  441|             WHERE pair = %s AND timeframe = %s
  442|               AND ts >= %s AND ts < %s
  443|             ORDER BY ts ASC
  444|         """
  445|         rows: List[OHLCVRow] = []
  446|         with _DBConnection(self._db_url, self._timeout) as conn:
  447|             with conn.cursor() as cur:
  448|                 cur.execute(sql, (pair, timeframe, start_dt, end_dt))
  449|                 for rec in cur.fetchall():
  450|                     rows.append(OHLCVRow(*rec))
  451|         return rows

### data_ingestion.historical_fetcher:_DBConnection.__init__  (src/data_ingestion/historical_fetcher.py:174-181)
  174|     def __init__(self, db_url: str, connect_timeout: int) -> None:
  175|         if not _PSYCOPG2_AVAILABLE:
  176|             raise RuntimeError(
  177|                 "psycopg2 not available. Install with: pip install psycopg2-binary"
  178|             )
  179|         self._url     = db_url
  180|         self._timeout = connect_timeout
  181|         self._conn    = None

### data_ingestion.historical_fetcher:OHLCVRow.__init__  (src/data_ingestion/historical_fetcher.py:133-151)
  133|     def __init__(
  134|         self,
  135|         ts:        datetime,
  136|         pair:      str,
  137|         timeframe: str,
  138|         open:      float,
  139|         high:      float,
  140|         low:       float,
  141|         close:     float,
  142|         volume:    float,
  143|     ) -> None:
  144|         self.ts        = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
  145|         self.pair      = pair.upper()
  146|         self.timeframe = timeframe.upper()
  147|         self.open      = float(open)
  148|         self.high      = float(high)
  149|         self.low       = float(low)
  150|         self.close     = float(close)
  151|         self.volume    = float(volume)

### data_ingestion.historical_fetcher:HistoricalFetcher._load_from_csv  (src/data_ingestion/historical_fetcher.py:503-548)
  503|     def _load_from_csv(
  504|         self,
  505|         pair:      str,
  506|         timeframe: str,
  507|         start_dt:  datetime,
  508|         end_dt:    datetime,
  509|     ) -> List[OHLCVRow]:
  510|         # Matches existing CSV naming convention: EURUSD_M15.csv
  511|         csv_path = self._csv_dir / f"{pair}_{timeframe}.csv"
  512|         if not csv_path.exists():
  513|             logger.warning("CSV not found: %s", csv_path)
  514|             return []
  515| 
  516|         rows: List[OHLCVRow] = []
  517|         require_reviewed_clock(csv_path)   # Phase 3: declared + reviewed clock (ohlcv_schema)
  518|         with open(csv_path, newline="", encoding="utf-8") as fh:
  519|             reader = csv.DictReader(fh)
  520|             # Phase 1 — resolve each mandatory column to an actual header (case +
  521|             # known synonyms permitted). volume must be present (no auto-create).
  522|             resolved = resolve_ohlcv_headers(reader.fieldnames or [])
  523|             require_ohlcv_columns(
  524|                 resolved.keys(), source=f"Historical dataset {csv_path}"
  525|             )
  526|             o_key, h_key, l_key, c_key, v_key = (
  527|                 resolved["open"], resolved["high"], resolved["low"],
  528|                 resolved["close"], resolved["volume"],
  529|             )
  530|             for line in reader:
  531|                 ts = _parse_csv_ts(line)
  532|                 if ts is None:
  533|                     continue
  534|                 if not (start_dt <= ts < end_dt):
  535|                     continue
  536|                 # Strict numeric access (no .get default) + value-integrity gate.
  537|                 o = float(line[o_key]); h = float(line[h_key])
  538|                 l = float(line[l_key]); c = float(line[c_key])
  539|                 vol = float(line[v_key])
  540|                 validate_ohlcv_row(
  541|                     o, h, l, c, vol, source=f"Historical dataset {csv_path}"
  542|                 )
  543|                 rows.append(OHLCVRow(
  544|                     ts=ts, pair=pair, timeframe=timeframe,
  545|                     open=o, high=h, low=l, close=c, volume=vol,
  546|                 ))
  547| 
  548|         return rows

### data_ingestion.historical_fetcher:_parse_csv_ts  (src/data_ingestion/historical_fetcher.py:566-575)
  566| def _parse_csv_ts(row: dict) -> Optional[datetime]:
  567|     """Try common CSV timestamp column names."""
  568|     for col in ("time", "timestamp", "datetime", "date", "Time", "Date"):
  569|         val = row.get(col)
  570|         if val:
  571|             try:
  572|                 return _parse_date(str(val))
  573|             except ValueError:
  574|                 pass
  575|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.historical_fetcher:_tf_to_seconds  src/data_ingestion/historical_fetcher.py:578  `def _tf_to_seconds(timeframe: str) -> float:`  - Candle interval in seconds for gap detection.
- data_ingestion.ohlcv_schema:require_reviewed_clock  src/data_ingestion/ohlcv_schema.py:195  `def require_reviewed_clock(path, *, dataset: Optional[dict] = None):`  - Phase-3 gate — raise `ClockProvenanceError` unless `path` has a reviewed clock record that
- data_ingestion.ohlcv_schema:resolve_ohlcv_headers  src/data_ingestion/ohlcv_schema.py:223  `def resolve_ohlcv_headers(fieldnames: Iterable[str]) -> dict:`  - Map each canonical OHLCV field to the actual header present in `fieldnames`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- data_ingestion.ohlcv_schema:validate_ohlcv_row  src/data_ingestion/ohlcv_schema.py:283  `def validate_ohlcv_row(`  - Value-integrity gate for one already-parsed candle (streaming/CSV loaders).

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


============================== PACKET B-0024 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0024 (tier B) - root data_ingestion.historical_fetcher:_main
- Intended behaviour (spec):
  [data_ingestion.historical_fetcher] (authority: src/data_ingestion/historical_fetcher.py module docstring; config section data_ingestion)
  - Per pair and timeframe the priority chain is: (1) local TimescaleDB serves existing rows and only the missing range is fetched, (2) MT5 Python API if connected and mt5_enabled, (3) CSV fallback {pair}_{timeframe}.csv from csv_fallback_dir.
  - Settings come from the production config section "data_ingestion" (strict reads; no silent defaults, CLAUDE.md 6.5).
  - NOTE: this module predates the Corpus SSOT; its output is not an admitted corpus (CORPUS_AUTHORITY.md: only corpus_gate.admit_corpus admits).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _main -> HistoricalFetcher.__init__ -> HistoricalFetcher.fetch_and_store [i] -> HistoricalFetcher._stored_range -> HistoricalFetcher._fetch_rows -> HistoricalFetcher._fetch_from_mt5 -> HistoricalFetcher._insert_rows -> _batched
- Called from: portfolio.correlation_engine:CorrelationEngine.__init__

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.historical_fetcher:_main  (src/data_ingestion/historical_fetcher.py:596-619)
  596| def _main(argv: List[str]) -> int:
  597|     import argparse
  598| 
  599|     parser = argparse.ArgumentParser(description="Fetch and store OHLCV data.")
  600|     parser.add_argument("--pair",      required=True)
  601|     parser.add_argument("--timeframe", required=True)
  602|     parser.add_argument("--start",     required=True, help="YYYY-MM-DD")
  603|     parser.add_argument("--end",       required=True, help="YYYY-MM-DD")
  604|     parser.add_argument("--all-pairs", action="store_true",
  605|                         help="Fetch all configured pairs (ignores --pair)")
  606|     args = parser.parse_args(argv)
  607| 
  608|     fetcher = HistoricalFetcher()
  609| 
  610|     if args.all_pairs:
  611|         for pair in _PAIRS:
  612|             for tf in _TIMEFRAMES:
  613|                 count = fetcher.fetch_and_store(pair, tf, args.start, args.end)
  614|                 print(f"{pair} {tf}: {count} rows inserted")
  615|     else:
  616|         count = fetcher.fetch_and_store(args.pair, args.timeframe, args.start, args.end)
  617|         print(f"{args.pair} {args.timeframe}: {count} rows inserted")
  618| 
  619|     return 0

### data_ingestion.historical_fetcher:HistoricalFetcher.__init__  (src/data_ingestion/historical_fetcher.py:223-233)
  223|     def __init__(self, config: Optional[dict] = None) -> None:
  224|         src = _CFG if config is None else config
  225|         self._cfg = require_all(
  226|             src, self._CFG_KEYS,
  227|             section_name="data_ingestion", consumer="HistoricalFetcher",
  228|         )
  229|         self._db_url  = self._cfg["db_url"]
  230|         self._table   = f'{self._cfg["schema"]}.{self._cfg["ohlcv_table"]}'
  231|         self._batch   = int(self._cfg["batch_size"])
  232|         self._timeout = int(self._cfg["connection_timeout_sec"])
  233|         self._csv_dir = Path(self._cfg["csv_fallback_dir"])

### data_ingestion.historical_fetcher:HistoricalFetcher.fetch_and_store  (src/data_ingestion/historical_fetcher.py:237-294)
  237|     def fetch_and_store(
  238|         self,
  239|         pair:      str,
  240|         timeframe: str,
  241|         start:     str,
  242|         end:       str,
  243|     ) -> int:
  244|         """
  245|         Fetch OHLCV data for the given range and store it in TimescaleDB.
  246| 
  247|         Data is only fetched for the gap between what is already stored and
  248|         the requested range (incremental / no-duplicate strategy).
  249| 
  250|         Returns the number of new rows inserted.
  251|         """
  252|         pair      = pair.upper()
  253|         timeframe = timeframe.upper()
  254| 
  255|         start_dt = _parse_date(start)
  256|         end_dt   = _parse_date(end)
  257| 
  258|         stored_start, stored_end = self._stored_range(pair, timeframe)
  259| 
  260|         # Determine missing ranges (before stored and after stored)
  261|         ranges_to_fetch: List[Tuple[datetime, datetime]] = []
  262|         if stored_start is None:
  263|             ranges_to_fetch.append((start_dt, end_dt))
  264|         else:
  265|             if start_dt < stored_start:
  266|                 ranges_to_fetch.append((start_dt, stored_start))
  267|             if end_dt > stored_end:
  268|                 ranges_to_fetch.append((stored_end, end_dt))
  269| 
  270|         if not ranges_to_fetch:
  271|             logger.info(
  272|                 "%s %s: already have %s→%s, nothing to fetch.",
  273|                 pair, timeframe, start, end,
  274|             )
  275|             return 0
  276| 
  277|         total_inserted = 0
  278|         for fetch_start, fetch_end in ranges_to_fetch:
  279|             rows = self._fetch_rows(pair, timeframe, fetch_start, fetch_end)
  280|             if rows:
  281|                 inserted = self._insert_rows(rows)
  282|                 total_inserted += inserted
  283|                 logger.info(
  284|                     "%s %s: inserted %d rows (%s → %s)",
  285|                     pair, timeframe, inserted,
  286|                     fetch_start.date(), fetch_end.date(),
  287|                 )
  288|             else:
  289|                 logger.warning(
  290|                     "%s %s: no data returned for %s → %s",
  291|                     pair, timeframe, fetch_start.date(), fetch_end.date(),
  292|                 )
  293| 
  294|         return total_inserted

### data_ingestion.historical_fetcher:HistoricalFetcher._stored_range  (src/data_ingestion/historical_fetcher.py:390-409)
  390|     def _stored_range(
  391|         self, pair: str, timeframe: str
  392|     ) -> Tuple[Optional[datetime], Optional[datetime]]:
  393|         """Returns (min_ts, max_ts) already in DB, or (None, None) if empty."""
  394|         if not _PSYCOPG2_AVAILABLE:
  395|             return None, None
  396|         sql = f"""
  397|             SELECT MIN(ts), MAX(ts) FROM {self._table}
  398|             WHERE pair = %s AND timeframe = %s
  399|         """
  400|         try:
  401|             with _DBConnection(self._db_url, self._timeout) as conn:
  402|                 with conn.cursor() as cur:
  403|                     cur.execute(sql, (pair, timeframe))
  404|                     row = cur.fetchone()
  405|                     if row and row[0] is not None:
  406|                         return row[0], row[1]
  407|         except Exception as exc:
  408|             logger.warning("Could not query stored range: %s", exc)
  409|         return None, None

### data_ingestion.historical_fetcher:HistoricalFetcher._fetch_rows  (src/data_ingestion/historical_fetcher.py:455-470)
  455|     def _fetch_rows(
  456|         self,
  457|         pair:      str,
  458|         timeframe: str,
  459|         start_dt:  datetime,
  460|         end_dt:    datetime,
  461|     ) -> List[OHLCVRow]:
  462|         """Try MT5, fall back to CSV."""
  463|         if _MT5_ENABLED and _MT5_AVAILABLE and mt5 is not None:
  464|             rows = self._fetch_from_mt5(pair, timeframe, start_dt, end_dt)
  465|             if rows:
  466|                 return rows
  467|             logger.warning(
  468|                 "MT5 returned 0 rows for %s %s — trying CSV fallback.", pair, timeframe
  469|             )
  470|         return self._load_from_csv(pair, timeframe, start_dt, end_dt)

### data_ingestion.historical_fetcher:HistoricalFetcher._fetch_from_mt5  (src/data_ingestion/historical_fetcher.py:472-499)
  472|     def _fetch_from_mt5(
  473|         self,
  474|         pair:      str,
  475|         timeframe: str,
  476|         start_dt:  datetime,
  477|         end_dt:    datetime,
  478|     ) -> List[OHLCVRow]:
  479|         tf_const = _MT5_TF_MAP.get(timeframe)
  480|         if tf_const is None:
  481|             logger.warning("MT5: unknown timeframe %s", timeframe)
  482|             return []
  483|         if not mt5.initialize():
  484|             logger.warning("MT5: initialize() failed — %s", mt5.last_error())
  485|             return []
  486|         rates = mt5.copy_rates_range(pair, tf_const, start_dt, end_dt)
  487|         mt5.shutdown()
  488|         if rates is None or len(rates) == 0:
  489|             return []
  490|         return [
  491|             OHLCVRow(
  492|                 ts=datetime.fromtimestamp(r["time"], tz=timezone.utc),
  493|                 pair=pair, timeframe=timeframe,
  494|                 open=r["open"], high=r["high"],
  495|                 low=r["low"], close=r["close"],
  496|                 volume=float(r["tick_volume"]),
  497|             )
  498|             for r in rates
  499|         ]

### data_ingestion.historical_fetcher:HistoricalFetcher._insert_rows  (src/data_ingestion/historical_fetcher.py:411-429)
  411|     def _insert_rows(self, rows: List[OHLCVRow]) -> int:
  412|         """Batch-insert rows using ON CONFLICT DO NOTHING (idempotent)."""
  413|         if not _PSYCOPG2_AVAILABLE or not rows:
  414|             return 0
  415| 
  416|         sql = f"""
  417|             INSERT INTO {self._table} (ts, pair, timeframe, open, high, low, close, volume)
  418|             VALUES %s
  419|             ON CONFLICT (ts, pair, timeframe) DO NOTHING
  420|         """
  421|         inserted = 0
  422|         with _DBConnection(self._db_url, self._timeout) as conn:
  423|             with conn.cursor() as cur:
  424|                 for batch in _batched(rows, self._batch):
  425|                     tuples = [r.to_tuple() for r in batch]
  426|                     psycopg2.extras.execute_values(cur, sql, tuples)
  427|                     inserted += cur.rowcount
  428|             conn.commit()
  429|         return inserted
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- data_ingestion.historical_fetcher:_parse_date  src/data_ingestion/historical_fetcher.py:555  `def _parse_date(date_str: str) -> datetime:`  - Parse YYYY-MM-DD or ISO-8601 string to UTC-aware datetime.
- data_ingestion.historical_fetcher:_DBConnection.__init__  src/data_ingestion/historical_fetcher.py:174  `def __init__(self, db_url: str, connect_timeout: int) -> None:`
- data_ingestion.historical_fetcher:HistoricalFetcher._load_from_csv  src/data_ingestion/historical_fetcher.py:503  `def _load_from_csv(`
- data_ingestion.historical_fetcher:OHLCVRow.__init__  src/data_ingestion/historical_fetcher.py:133  `def __init__(`
- data_ingestion.historical_fetcher:OHLCVRow.to_tuple  src/data_ingestion/historical_fetcher.py:153  `def to_tuple(self) -> tuple:`
TRIVIAL (omitted, <= 4 lines): _batched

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


============================== PACKET B-0026 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0026 (tier B) - root data_ingestion.historical_fetcher:HistoricalFetcher.detect_gaps
- Intended behaviour (spec):
  [data_ingestion.ohlcv_schema] (authority: src/data_ingestion/ohlcv_schema.py module docstring)
  - Single source of truth for the historical-data column contract: six mandatory fields, no defaults, no auto-generation, no column substitution, no zero/one-fill.
  - Missing column, or NaN / non-numeric / negative volume / inconsistent high-low values, is a schema violation and must fail fast.
  - Three phases: PRESENCE (six columns exist), INTEGRITY (no NaN, volume >= 0, high/low consistent), PROVENANCE (require_reviewed_clock).
  - parse_ohlcv_timestamp accepts only OHLCV_DATE_FORMATS (the %d/%m/%Y %H:%M entry is day-first); an unparseable timestamp is a schema violation.
  [data_ingestion.historical_fetcher] (authority: src/data_ingestion/historical_fetcher.py module docstring; config section data_ingestion)
  - Per pair and timeframe the priority chain is: (1) local TimescaleDB serves existing rows and only the missing range is fetched, (2) MT5 Python API if connected and mt5_enabled, (3) CSV fallback {pair}_{timeframe}.csv from csv_fallback_dir.
  - Settings come from the production config section "data_ingestion" (strict reads; no silent defaults, CLAUDE.md 6.5).
  - NOTE: this module predates the Corpus SSOT; its output is not an admitted corpus (CORPUS_AUTHORITY.md: only corpus_gate.admit_corpus admits).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_ohlcv_row -> _tf_to_seconds [i]
- Called from: data_ingestion.historical_fetcher:HistoricalFetcher._load_from_csv, data_ingestion.historical_fetcher:HistoricalFetcher.detect_gaps, inout.live_rail.types:ClosedBar.validate, runtime.backtest_v2:CandleLoader.stream, scripts.analysis.xauusd_phase1_finish_validation:_load_rows

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.ohlcv_schema:validate_ohlcv_row  (src/data_ingestion/ohlcv_schema.py:283-309)
  283| def validate_ohlcv_row(
  284|     open_: float,
  285|     high: float,
  286|     low: float,
  287|     close: float,
  288|     volume: float,
  289|     *,
  290|     source: str = "Historical dataset",
  291|     line: Optional[int] = None,
  292| ) -> None:
  293|     """
  294|     Value-integrity gate for one already-parsed candle (streaming/CSV loaders).
  295|     Mirrors `validate_ohlcv_frame` for the numeric fields. `timestamp` is
  296|     validated at parse time by the loader (it must exist and be parseable).
  297|     """
  298|     where = f" (line {line})" if line is not None else ""
  299|     for name, val in (("open", open_), ("high", high), ("low", low), ("close", close), ("volume", volume)):
  300|         if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
  301|             raise ValueError(
  302|                 f"{source} contains NaN/empty value in required column '{name}'{where}"
  303|             )
  304|     if volume < 0:
  305|         raise ValueError(f"{source} contains negative volume{where}")
  306|     if high < low or high < open_ or high < close or low > open_ or low > close:
  307|         raise ValueError(
  308|             f"{source} contains inconsistent candle (high/low vs open/close){where}"
  309|         )

### data_ingestion.historical_fetcher:_tf_to_seconds  (src/data_ingestion/historical_fetcher.py:578-584)
  578| def _tf_to_seconds(timeframe: str) -> float:
  579|     """Candle interval in seconds for gap detection."""
  580|     mapping = {
  581|         "M1": 60, "M5": 300, "M15": 900,
  582|         "H1": 3600, "H4": 14400, "D1": 86400,
  583|     }
  584|     return float(mapping.get(timeframe.upper(), 900))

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


============================== PACKET B-0022 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0022 (tier B) - root data_ingestion.historical_fetcher:_load_ingestion_cfg
- Intended behaviour (spec):
  [data_ingestion.historical_fetcher] (authority: src/data_ingestion/historical_fetcher.py module docstring; config section data_ingestion)
  - Per pair and timeframe the priority chain is: (1) local TimescaleDB serves existing rows and only the missing range is fetched, (2) MT5 Python API if connected and mt5_enabled, (3) CSV fallback {pair}_{timeframe}.csv from csv_fallback_dir.
  - Settings come from the production config section "data_ingestion" (strict reads; no silent defaults, CLAUDE.md 6.5).
  - NOTE: this module predates the Corpus SSOT; its output is not an admitted corpus (CORPUS_AUTHORITY.md: only corpus_gate.admit_corpus admits).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_ingestion_cfg -> _require [i] -> OHLCVRow.to_tuple [i] -> OHLCVRow.__repr__ [i] -> _DBConnection.__enter__ [i] -> _DBConnection.__exit__ [i] -> HistoricalFetcher.load_pairs [i]
- Called from: data_ingestion.historical_fetcher:HistoricalFetcher._insert_rows

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.historical_fetcher:_load_ingestion_cfg  (src/data_ingestion/historical_fetcher.py:83-90)
   83| def _load_ingestion_cfg() -> dict:
   84|     cfg = get_prod_section("data_ingestion")
   85|     if not cfg:
   86|         raise RuntimeError(
   87|             "data_ingestion section missing from production config. "
   88|             "Add it to configs/production/v1_multi_2026_03.json."
   89|         )
   90|     return cfg

### data_ingestion.historical_fetcher:OHLCVRow.__repr__  (src/data_ingestion/historical_fetcher.py:159-164)
  159|     def __repr__(self) -> str:
  160|         return (
  161|             f"OHLCVRow({self.pair} {self.timeframe} "
  162|             f"{self.ts.isoformat()} O={self.open} H={self.high} "
  163|             f"L={self.low} C={self.close} V={self.volume})"
  164|         )

### data_ingestion.historical_fetcher:_DBConnection.__enter__  (src/data_ingestion/historical_fetcher.py:183-188)
  183|     def __enter__(self):
  184|         self._conn = psycopg2.connect(
  185|             self._url,
  186|             connect_timeout=self._timeout,
  187|         )
  188|         return self._conn

### data_ingestion.historical_fetcher:HistoricalFetcher.load_pairs  (src/data_ingestion/historical_fetcher.py:325-352)
  325|     def load_pairs(
  326|         self,
  327|         pairs:      Optional[List[str]] = None,
  328|         timeframes: Optional[List[str]] = None,
  329|         start:      str = "2020-01-01",
  330|         end:        str = "2025-01-01",
  331|     ) -> Dict[str, Dict[str, List[OHLCVRow]]]:
  332|         """
  333|         Load multiple pairs and timeframes.
  334| 
  335|         Returns {pair: {timeframe: [OHLCVRow, ...]}}
  336|         """
  337|         pairs      = [p.upper() for p in (pairs or _PAIRS)]
  338|         timeframes = [t.upper() for t in (timeframes or _TIMEFRAMES)]
  339| 
  340|         result: Dict[str, Dict[str, List[OHLCVRow]]] = {}
  341|         for pair in pairs:
  342|             result[pair] = {}
  343|             for tf in timeframes:
  344|                 rows = self.load(pair, tf, start, end)
  345|                 if not rows:
  346|                     logger.warning("No data for %s %s — check source.", pair, tf)
  347|                 result[pair][tf] = rows
  348|                 logger.info(
  349|                     "Loaded %s %s: %d candles",
  350|                     pair, tf, len(rows),
  351|                 )
  352|         return result
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- data_ingestion.historical_fetcher:HistoricalFetcher.load  src/data_ingestion/historical_fetcher.py:296  `def load(`  - Load rows from TimescaleDB for the given range.
TRIVIAL (omitted, <= 4 lines): _require, OHLCVRow.to_tuple, _DBConnection.__exit__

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


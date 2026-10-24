
============================== PACKET B-0296 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0296 (tier B) - root research.ohlcv_volume_semantics:main
- Intended behaviour (spec):
  [research.ohlcv_volume_semantics] (authority: src/research/ohlcv_volume_semantics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-4 volume-semantics scorer: does MT5 `volume` count ticks?
  - Rules: docs/research/preregistration-bc4-volume-semantics.md Test 1 (semantic identity) needs a LIVE tick capture within the freshness window (section 3.1). Test 2 (artifact binding) needs only M15 rate bars and can run against any capture that includes timestamps sampled across the frozen corpus range.
  - Depends on BC-2/F-098: the tick window [T, T+15m) is only well-defined because T is proven to be the bar OPEN, not the close.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _score_test2
- Called from: research.ohlcv_volume_semantics:score_volume_semantics
KNOWN (already recorded - do NOT re-report these):
- F-099: MT5 `volume` counts something tick-adjacent (H_REAL rejected, artifact fully bound over 2 years) but does not exact-match COPY_TICKS_ALL — T

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_volume_semantics:_score_test2  (src/research/ohlcv_volume_semantics.py:126-164)
  126| def _score_test2(sampled: list[dict]) -> dict[str, Any]:
  127|     """sampled: [{"T": datetime, "frozen_volume": int, "refetched_tick_volume": int|None}]."""
  128|     usable = [s for s in sampled if s.get("refetched_tick_volume") is not None]
  129|     if not usable:
  130|         return {
  131|             "artifact_binding": BINDING_NOT_TESTED,
  132|             "test2_reason": "no_refetched_bars",
  133|             "test2_n_sampled": 0,
  134|         }
  135|     diffs = [s["refetched_tick_volume"] - s["frozen_volume"] for s in usable]
  136|     exact = sum(1 for d in diffs if d == 0)
  137|     rate = exact / len(usable)
  138|     result: dict[str, Any] = {
  139|         "test2_n_sampled": len(usable),
  140|         "test2_exact_match_rate": rate,
  141|         "test2_diffs": diffs,
  142|     }
  143|     if rate >= TEST2_BOUND_THRESHOLD:
  144|         result["artifact_binding"] = BINDING_BOUND
  145|         result["test2_reason"] = "exact_match_rate_pass"
  146|         return result
  147|     # systematic offset/scale check
  148|     nonzero = [d for d in diffs if d != 0]
  149|     if nonzero and len(set(nonzero)) == 1:
  150|         result["artifact_binding"] = BINDING_CONTRADICTED
  151|         result["test2_reason"] = f"constant_offset_{nonzero[0]}"
  152|         return result
  153|     ratios = [
  154|         s["refetched_tick_volume"] / s["frozen_volume"]
  155|         for s in usable
  156|         if s["frozen_volume"] not in (0, None)
  157|     ]
  158|     if ratios and len(set(round(r, 6) for r in ratios)) == 1 and round(ratios[0], 6) != 1.0:
  159|         result["artifact_binding"] = BINDING_CONTRADICTED
  160|         result["test2_reason"] = f"constant_scale_{ratios[0]:.6f}"
  161|         return result
  162|     result["artifact_binding"] = BINDING_UNCONFIRMED
  163|     result["test2_reason"] = "mismatches_no_systematic_pattern"
  164|     return result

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


============================== PACKET B-0297 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0297 (tier B) - root research.ohlcv_volume_semantics:main
- Intended behaviour (spec):
  [research.ohlcv_volume_semantics] (authority: src/research/ohlcv_volume_semantics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-4 volume-semantics scorer: does MT5 `volume` count ticks?
  - Rules: docs/research/preregistration-bc4-volume-semantics.md Test 1 (semantic identity) needs a LIVE tick capture within the freshness window (section 3.1). Test 2 (artifact binding) needs only M15 rate bars and can run against any capture that includes timestamps sampled across the frozen corpus range.
  - Depends on BC-2/F-098: the tick window [T, T+15m) is only well-defined because T is proven to be the bar OPEN, not the close.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> capture_bc4_snapshot -> _write_json -> snap_to_dict -> snap_from_dict -> _payload_bars_from_iso -> score_volume_semantics -> _score_test1
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-099: MT5 `volume` counts something tick-adjacent (H_REAL rejected, artifact fully bound over 2 years) but does not exact-match COPY_TICKS_ALL — T

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_volume_semantics:main  (src/research/ohlcv_volume_semantics.py:365-442)
  365| def main(argv: Optional[list[str]] = None) -> int:
  366|     p = argparse.ArgumentParser(description="BC-4 volume-semantics probe.")
  367|     sub = p.add_subparsers(dest="cmd", required=True)
  368|     cap = sub.add_parser("capture", help="Write one MT5 snapshot JSON (Test1 + Test2 payload).")
  369|     cap.add_argument("--symbol", default="XAUUSD")
  370|     cap.add_argument("--out", required=True)
  371|     sc = sub.add_parser("score", help="Score a captured snapshot against the admitted CSV.")
  372|     sc.add_argument("--snapshot", required=True)
  373|     sc.add_argument("--admitted-csv", default="data/mt5/XAUUSD_M15.csv")
  374|     sc.add_argument("--out", default=f"{DEFAULT_EVIDENCE_DIR}/score.json")
  375|     args = p.parse_args(argv)
  376| 
  377|     if args.cmd == "capture":
  378|         try:
  379|             snap = capture_bc4_snapshot(args.symbol)
  380|         except ProbeError as exc:
  381|             payload = {"ok": False, "error": str(exc)}
  382|             _write_json(Path(args.out), payload)
  383|             print(json.dumps(payload))
  384|             return 2
  385|         payload = {"ok": True, **snap_to_dict(snap)}
  386|         _write_json(Path(args.out), payload)
  387|         print(json.dumps({"ok": True, "out": args.out, "fetched_at": payload["fetched_at"]}))
  388|         return 0
  389| 
  390|     raw = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
  391|     if raw.get("ok") is False:
  392|         report = base_report(PROBE_ID, prereg=PREREG)
  393|         report.update(
  394|             {
  395|                 "volume_semantic_verdict": VERDICT_INSUFFICIENT,
  396|                 "test1_reason": "snapshot_capture_failed",
  397|                 "artifact_binding": BINDING_NOT_TESTED,
  398|                 "h_real_status": H_REAL_NOT_TESTED,
  399|                 "executable_volume_semantic_proof": False,
  400|             }
  401|         )
  402|         _write_json(Path(args.out), report)
  403|         print(json.dumps(report, indent=2))
  404|         return 1
  405| 
  406|     snap = snap_from_dict(raw)
  407|     parsed_payload = _payload_bars_from_iso(snap.payload)
  408|     snap = ProbeSnapshot(
  409|         fetched_at=snap.fetched_at,
  410|         symbol=snap.symbol,
  411|         source=snap.source,
  412|         clock_basis=snap.clock_basis,
  413|         terminal=snap.terminal,
  414|         wall_clock_skew_seconds=snap.wall_clock_skew_seconds,
  415|         payload=parsed_payload,
  416|     )
  417| 
  418|     # fill frozen_volume for Test 2 from the admitted CSV by exact timestamp match
  419|     import csv as _csv
  420| 
  421|     frozen_by_ts: dict[str, int] = {}
  422|     admitted_path = Path(args.admitted_csv)
  423|     if admitted_path.is_file():
  424|         # CH-corpus-ssot (2026-10-08): rows from the corpus SSOT, not a separate CSV open.
  425|         from data_ingestion.corpus_store import load as _corpus_load
  426| 
  427|         for row in _corpus_load(admitted_path, "XAUUSD").records():
  428|             frozen_by_ts[row["timestamp"]] = int(float(row["volume"]))
  429|     for s in snap.payload["test2_samples"]:
  430|         # snap.payload's test2_samples T is still the raw ISO string here
  431|         # (_payload_bars_from_iso deliberately leaves it, per its own docstring).
  432|         ts_key = datetime.fromisoformat(s["T"]).strftime("%Y-%m-%d %H:%M:%S")
  433|         if ts_key in frozen_by_ts:
  434|             s["frozen_volume"] = frozen_by_ts[ts_key]
  435|     snap.payload["test2_samples"] = [
  436|         s for s in snap.payload["test2_samples"] if "frozen_volume" in s
  437|     ]
  438| 
  439|     report = score_volume_semantics(snap)
  440|     _write_json(Path(args.out), report)
  441|     print(json.dumps(report, indent=2))
  442|     return 0

### research.ohlcv_volume_semantics:capture_bc4_snapshot  (src/research/ohlcv_volume_semantics.py:207-314)
  207| def capture_bc4_snapshot(
  208|     symbol: str = "XAUUSD",
  209|     n_recent_bars: int = 4,
  210|     test2_sample: int = DEFAULT_TEST2_SAMPLE,
  211|     sync_retries: int = 4,
  212| ) -> ProbeSnapshot:
  213|     """Live capture for both Test 1 (recent ticks) and Test 2 (sampled historical rebars).
  214| 
  215|     Test 1 is scoped to bars within FRESHNESS_SECONDS of capture time (prereg section 3.1) --
  216|     older copy_ticks_range calls were observed to hang indefinitely on this terminal rather
  217|     than error, so this function never requests ticks outside that window.
  218|     """
  219|     try:
  220|         import MetaTrader5 as mt5  # type: ignore
  221|     except Exception as exc:  # pragma: no cover
  222|         raise ProbeError(f"MT5_UNAVAILABLE: MetaTrader5 import failed: {exc}") from exc
  223|     if not mt5.initialize():
  224|         raise ProbeError(f"MT5_UNAVAILABLE: initialize failed: {mt5.last_error()}")
  225|     try:
  226|         if not mt5.symbol_select(symbol, True):
  227|             raise ProbeError(f"MT5_UNAVAILABLE: symbol_select {symbol}: {mt5.last_error()}")
  228|         terminal = terminal_provenance(mt5)
  229| 
  230|         tick = None
  231|         rates = None
  232|         for _ in range(max(1, sync_retries)):
  233|             tick = mt5.symbol_info_tick(symbol)
  234|             rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, max(n_recent_bars, 3) + 1)
  235|             if tick is None or not getattr(tick, "time", None):
  236|                 time.sleep(2)
  237|                 continue
  238|             if rates is None or len(rates) == 0:
  239|                 time.sleep(2)
  240|                 continue
  241|             gap = int(tick.time) - int(rates[-1]["time"])
  242|             if 0 <= gap < BAR_MINUTES * 60:
  243|                 break
  244|             time.sleep(2)
  245|         if tick is None or not getattr(tick, "time", None):
  246|             raise ProbeError("clock=unavailable: symbol_info_tick.time missing")
  247|         if rates is None or len(rates) == 0:
  248|             raise ProbeError("empty_rates")
  249| 
  250|         wall_now = datetime.now(timezone.utc)
  251|         fetched_at = datetime.fromtimestamp(int(tick.time), tz=timezone.utc)
  252| 
  253|         # Test 1: only CLOSED bars (drop the still-forming last row), within the freshness window.
  254|         test1_bars = []
  255|         closed = [r for r in rates if int(r["time"]) + BAR_MINUTES * 60 <= int(tick.time)]
  256|         for r in closed[-n_recent_bars:]:
  257|             T = datetime.fromtimestamp(int(r["time"]), tz=timezone.utc)
  258|             close_t = T + timedelta(minutes=BAR_MINUTES)
  259|             # Both sides must be on the SAME nominal clock basis (F-066): fetched_at
  260|             #             and bar timestamps are both broker-server seconds mislabeled UTC.
  261|             #             Comparing against TRUE wall clock here would show every bar as
  262|             #             hours in the future at a positive broker offset and exclude all of
  263|             #             them -- observed 2026-09-02, fixed before the first real capture.
  264|             age = (fetched_at - close_t).total_seconds()
  265|             entry = {
  266|                 "T": T.isoformat(),
  267|                 "tick_volume": int(r["tick_volume"]),
  268|                 "real_volume": int(r["real_volume"]),
  269|                 "ticks_all": None,
  270|             }
  271|             if 0 <= age <= FRESHNESS_SECONDS:
  272|                 ticks = mt5.copy_ticks_range(symbol, T, close_t, mt5.COPY_TICKS_ALL)
  273|                 entry["ticks_all"] = None if ticks is None else len(ticks)
  274|             test1_bars.append(entry)
  275| 
  276|         # Test 2: sample bars across the frozen corpus range using rate bars only (no ticks).
  277|         test2_samples = []
  278|         span = FROZEN_CORPUS_END - FROZEN_CORPUS_START
  279|         step = span / max(test2_sample - 1, 1)
  280|         def _snap_to_lattice(dt: datetime) -> datetime:
  281|             # M15 rate bars exist only at exact 15-minute lattice points; the raw
  282|             # step*i arithmetic below produces fractional-second targets that can
  283|             # never match a real bar (observed: 1/20 samples matched before this fix).
  284|             epoch = int(dt.timestamp())
  285|             epoch -= epoch % (BAR_MINUTES * 60)
  286|             return datetime.fromtimestamp(epoch, tz=timezone.utc)
  287| 
  288|         targets = [
  289|             _snap_to_lattice(FROZEN_CORPUS_START + step * i) for i in range(test2_sample)
  290|         ]
  291|         for target in targets:
  292|             window_start = target - timedelta(hours=1)
  293|             r2 = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M15, window_start, target + timedelta(minutes=BAR_MINUTES))
  294|             match = None
  295|             if r2 is not None:
  296|                 for row in r2:
  297|                     if int(row["time"]) == int(target.timestamp()):
  298|                         match = int(row["tick_volume"])
  299|                         break
  300|             test2_samples.append(
  301|                 {"T": target.isoformat(), "refetched_tick_volume": match}
  302|             )
  303| 
  304|         return ProbeSnapshot(
  305|             fetched_at=fetched_at,
  306|             symbol=symbol,
  307|             source=SOURCE_LIVE,
  308|             clock_basis=CLOCK_BASIS,
  309|             terminal=terminal,
  310|             wall_clock_skew_seconds=(wall_now - fetched_at).total_seconds(),
  311|             payload={"test1_bars": test1_bars, "test2_samples": test2_samples},
  312|         )
  313|     finally:
  314|         mt5.shutdown()

### research.ohlcv_volume_semantics:snap_to_dict  (src/research/ohlcv_volume_semantics.py:317-326)
  317| def snap_to_dict(snap: ProbeSnapshot) -> dict:
  318|     return {
  319|         "fetched_at": aware_utc(snap.fetched_at).isoformat(),
  320|         "symbol": snap.symbol,
  321|         "clock_basis": snap.clock_basis,
  322|         "source": snap.source,
  323|         "terminal": snap.terminal,
  324|         "wall_clock_skew_seconds": snap.wall_clock_skew_seconds,
  325|         "payload": snap.payload,
  326|     }

### research.ohlcv_volume_semantics:snap_from_dict  (src/research/ohlcv_volume_semantics.py:329-339)
  329| def snap_from_dict(raw: dict) -> ProbeSnapshot:
  330|     skew = raw.get("wall_clock_skew_seconds")
  331|     return ProbeSnapshot(
  332|         fetched_at=datetime.fromisoformat(raw["fetched_at"]),
  333|         symbol=str(require(raw, "symbol", section_name="probe_snap", consumer="snap_from_dict")),
  334|         source=str(require(raw, "source", section_name="probe_snap", consumer="snap_from_dict")),
  335|         clock_basis=str(require(raw, "clock_basis", section_name="probe_snap", consumer="snap_from_dict")),
  336|         terminal=raw.get("terminal"),
  337|         wall_clock_skew_seconds=None if skew is None else float(skew),
  338|         payload=raw.get("payload") or {},
  339|     )

### research.ohlcv_volume_semantics:_payload_bars_from_iso  (src/research/ohlcv_volume_semantics.py:342-357)
  342| def _payload_bars_from_iso(payload: dict) -> dict:
  343|     out = dict(payload)
  344|     bars = []
  345|     for b in payload.get("test1_bars", []):
  346|         bb = dict(b)
  347|         bb["T"] = datetime.fromisoformat(b["T"])
  348|         bars.append(bb)
  349|     out["test1_bars"] = bars
  350|     samples = []
  351|     for s in payload.get("test2_samples", []):
  352|         ss = dict(s)
  353|         # Test 2 scoring compares to the FROZEN csv volume, not the raw sample dict; the CLI
  354|         # path fills frozen_volume separately (see main()).
  355|         samples.append(ss)
  356|     out["test2_samples"] = samples
  357|     return out

### research.ohlcv_volume_semantics:score_volume_semantics  (src/research/ohlcv_volume_semantics.py:167-204)
  167| def score_volume_semantics(
  168|     snap_a: ProbeSnapshot,
  169|     *,
  170|     now_broker: Optional[datetime] = None,
  171|     repo_root: Optional[Path] = None,
  172|     verify_admitted: bool = True,
  173| ) -> dict[str, Any]:
  174|     """snap_a.payload carries {"test1_bars": [...], "test2_samples": [...]}."""
  175|     report = base_report(
  176|         PROBE_ID, snap_a=snap_a, prereg=PREREG, repo_root=repo_root, verify_admitted=verify_admitted
  177|     )
  178| 
  179|     stale = staleness_reason(snap_a, "a")
  180|     if stale:
  181|         report.update(
  182|             {
  183|                 "volume_semantic_verdict": VERDICT_INSUFFICIENT,
  184|                 "test1_reason": stale,
  185|                 "artifact_binding": BINDING_NOT_TESTED,
  186|                 "test2_reason": "skipped_stale_feed",
  187|                 "h_real_status": H_REAL_NOT_TESTED,
  188|                 "executable_volume_semantic_proof": False,
  189|             }
  190|         )
  191|         return report
  192| 
  193|     now = aware_utc(now_broker) if now_broker is not None else aware_utc(snap_a.fetched_at)
  194|     t1 = _score_test1(snap_a.payload.get("test1_bars", []), now_broker=now)
  195|     t2 = _score_test2(snap_a.payload.get("test2_samples", []))
  196|     report.update(t1)
  197|     report.update(t2)
  198| 
  199|     report["executable_volume_semantic_proof"] = bool(
  200|         report["volume_semantic_verdict"] in (VERDICT_CONFIRMED, VERDICT_APPROXIMATE)
  201|         and report["source_a"] == SOURCE_LIVE
  202|         and report["admitted_sha256_match"] is True
  203|     )
  204|     return report

### research.ohlcv_volume_semantics:_score_test1  (src/research/ohlcv_volume_semantics.py:65-123)
   65| def _score_test1(
   66|     bars: list[dict], *, now_broker: datetime, freshness_seconds: int = FRESHNESS_SECONDS
   67| ) -> dict[str, Any]:
   68|     """bars: [{"T": datetime, "tick_volume": int, "real_volume": int, "ticks_all": int|None}]."""
   69|     scored = []
   70|     for b in bars:
   71|         close_t = b["T"] + timedelta(minutes=BAR_MINUTES)
   72|         age = (now_broker - close_t).total_seconds()
   73|         if age < 0 or age > freshness_seconds:
   74|             continue
   75|         if b.get("ticks_all") is None:
   76|             continue
   77|         scored.append(b)
   78| 
   79|     if len(scored) < MIN_TEST1_BARS:
   80|         return {
   81|             "volume_semantic_verdict": VERDICT_INSUFFICIENT,
   82|             "test1_reason": "insufficient_fresh_bars",
   83|             "test1_n_scored": len(scored),
   84|             "test1_diffs": [],
   85|             "h_real_status": H_REAL_NOT_TESTED,
   86|         }
   87| 
   88|     diffs = [b["ticks_all"] - b["tick_volume"] for b in scored]
   89|     exact = sum(1 for d in diffs if d == 0)
   90|     rate = exact / len(scored)
   91|     med = median(diffs)
   92| 
   93|     real_vols = [b.get("real_volume") for b in scored if b.get("real_volume") is not None]
   94|     if real_vols and all(v == 0 for v in real_vols) and all(b["tick_volume"] > 0 for b in scored):
   95|         h_real = H_REAL_REJECTED
   96|     elif real_vols:
   97|         h_real = H_REAL_NOT_REJECTED
   98|     else:
   99|         h_real = H_REAL_NOT_TESTED
  100| 
  101|     if rate >= TEST1_EXACT_MATCH_THRESHOLD and med == 0:
  102|         verdict = VERDICT_CONFIRMED
  103|         reason = "exact_match_rate_and_median_pass"
  104|     elif all(d >= 0 for d in diffs) and (sum(diffs) / len(diffs)) < 0.20 * (
  105|         sum(b["tick_volume"] for b in scored) / len(scored) or 1
  106|     ):
  107|         # small, directionally-consistent gap (ticks_all >= tick_volume) -- ADIFFERENT verdict,
  108|         # never silently folded into CONFIRMED (prereg section 4, rule 3)
  109|         verdict = VERDICT_APPROXIMATE
  110|         reason = "small_directional_gap"
  111|     else:
  112|         verdict = VERDICT_CONTRADICTED
  113|         reason = "exact_match_rate_or_median_fail"
  114| 
  115|     return {
  116|         "volume_semantic_verdict": verdict,
  117|         "test1_reason": reason,
  118|         "test1_n_scored": len(scored),
  119|         "test1_exact_match_rate": rate,
  120|         "test1_median_diff": med,
  121|         "test1_diffs": diffs,
  122|         "h_real_status": h_real,
  123|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.ohlcv_probe_report:base_report  src/research/ohlcv_probe_report.py:124  `def base_report(`  - The ONE report shape every exit path returns, shared across BC probes.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.ohlcv_probe_report:terminal_provenance  src/research/ohlcv_probe_report.py:111  `def terminal_provenance(mt5module) -> dict:`  - Terminal identity WITHOUT the account login -- nothing in these probes needs it.
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
- research.ohlcv_probe_report:aware_utc  src/research/ohlcv_probe_report.py:47  `def aware_utc(ts: datetime) -> datetime:`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- research.ohlcv_probe_report:staleness_reason  src/research/ohlcv_probe_report.py:100  `def staleness_reason(snap: ProbeSnapshot, which: str) -> Optional[str]:`  - One-directional: may only downgrade a result to INSUFFICIENT, never manufacture one.
- research.ohlcv_volume_semantics:_score_test2  src/research/ohlcv_volume_semantics.py:126  `def _score_test2(sampled: list[dict]) -> dict[str, Any]:`  - sampled: [{"T": datetime, "frozen_volume": int, "refetched_tick_volume": int|None}].
TRIVIAL (omitted, <= 4 lines): _write_json

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.records[7], median, research.ohlcv_probe_report.ProbeError, research.ohlcv_probe_report.ProbeSnapshot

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


============================== PACKET B-0298 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0298 (tier B) - root research.opportunity_bands:derive_row_bands
- Intended behaviour (spec):
  [research.band_tables] (authority: src/research/band_tables.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - band_tables.py — strict loader + classifiers for configs/research/band_tables.json.
  - That file is DATA, not ontology (CLAUDE.md 6.6 — a partition of a stored float's axis is not a market concept; SEM-037 / SEM-020 own the market meaning, this module owns the arithmetic). Two table kinds exist and this module implements both, matching the shape `test_band_tables.py` already pins:
  - single_axis_interval — a flat, ordered, half-open [lo,hi) partition of ONE value. `classify()`. Used by BT-RR-STAGE1-V1 / BT-RR-ECON-V1. guarded_two_stage — named guards over TWO inputs, evaluated in declared priority order, THEN an interval partition of the surviving domain. `classify_capture()`. Used by BT-CAPTURE-V1.
  - Config-First Doctrine (CLAUDE.md 6.5): every threshold a guard reads (epsilon, unstable_threshold, violation_threshold) comes from the table's own `params`, never a Python literal. A missing key is an error (`_require`), never a silent default.
  - Grounding note (CLAUDE.md 6.7 / the layered-outcome-ontology plan step 4): the RESULT of `classify()` against BT-RR-ECON-V1 is exactly the claim CC-OPP-BAND-RESTATEMENT admits and CC-OPP-BAND-NOT-ECONOMIC refuses any world-reading of. This module computes the number; it grants no meaning beyond what those two claim classes already bound.
  [research.opportunity_bands] (authority: src/research/opportunity_bands.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - opportunity_bands.py — Phase-1 arithmetic derivation over one SEM-037 kernel row.
  - Computes the layered-outcome-ontology fields (plan: docs/implementation_plan/ i-have-everything-i-crispy-dawn.md) for one row of `opportunities.jsonl`: `exit_mechanism`, `trail_state`, `risk_distance`, `mfe_r`/`mae_r`, `exit_bounded_capture` + its state/band, `rr_band`. Pure arithmetic on already-stored fields — no re-simulation of the SEM-037 kernel, no re-derivation from OHLC. Governed by CC-OPP-BAND-RESTATEMENT (CAN) / CC-OPP-BAND-NOT-ECONOMIC (CANNOT), `docs/governance/jsonl_claim_catalog.yaml`.
  - STRUCTURAL vs BEHAVIORAL (CLAUDE.md 6.5): TRAIL_MULT below is not a new threshold this module invents — it is opportunity_scanner.py's own `_simulate(trail_mult: float = 0.5)` kernel parameter (SEM-037 `formula`), named here so it is traceable rather than a bare literal. Every genuinely BEHAVIORAL threshold (the band edges, the capture-guard epsilons) lives in configs/research/band_tables.json and is read through `research.band_tables`, never hardcoded here.
  - FORBIDDEN AS CANONICAL (mirrors src/research/episodes/protocol.py's own tuple): this module reads `outcome`/`rr_achieved`/`mfe`/`mae` from the F-022 stream, which is exactly what CC-F022-CONTAMINATED refuses an ECONOMIC reading of — this module computes NUMBER-WORD restatements only (CC-OPP-BAND-RESTATEMENT) and asserts nothing about profitability, win rate, or trade quality.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): derive_row_bands -> load_band_table -> _validate_table -> _require -> _exit_mechanism -> classify_capture -> _guard_params -> classify
- Called from: scripts.research.derive_opportunity_rr_bands:derive_file

CODE (only these functions are under review; STUBS are context only)
### research.opportunity_bands:derive_row_bands  (src/research/opportunity_bands.py:89-131)
   89| def derive_row_bands(
   90|     row: dict[str, Any],
   91|     *,
   92|     econ_table: dict[str, Any] | None = None,
   93|     capture_table: dict[str, Any] | None = None,
   94| ) -> DerivedBands:
   95|     """Derive every Phase-1 field for one opportunities.jsonl data row (not the
   96|     run_header line). Pure function: same row -> same DerivedBands, always.
   97| 
   98|     econ_table / capture_table may be pre-loaded by the caller (e.g. a script
   99|     processing 94k rows should load once, not once per row); defaults load them.
  100|     """
  101|     econ = econ_table if econ_table is not None else load_band_table(_BAND_TABLE_ID)
  102|     cap = capture_table if capture_table is not None else load_band_table(_CAPTURE_TABLE_ID)
  103| 
  104|     outcome = row["outcome"]
  105|     if outcome not in _KNOWN_OUTCOMES:
  106|         raise OpportunityBandsError(f"unknown outcome literal {outcome!r} (known: {sorted(_KNOWN_OUTCOMES)})")
  107|     rr = float(row["rr_achieved"])
  108|     entry, sl = float(row["entry"]), float(row["sl"])
  109|     risk_distance = abs(entry - sl)
  110|     if risk_distance <= 0:
  111|         raise OpportunityBandsError(f"non-positive risk_distance ({risk_distance!r}) — entry={entry!r} sl={sl!r}")
  112| 
  113|     mfe_r = float(row["mfe"]) / risk_distance
  114|     mae_r = float(row["mae"]) / risk_distance
  115| 
  116|     exit_mechanism = _exit_mechanism(outcome, rr)
  117|     trail_state = "TRAIL_ARMED" if mfe_r >= TRAIL_MULT else "TRAIL_NEVER_ARMED"
  118| 
  119|     capture_state, capture_value = classify_capture(mfe_r, rr, cap)
  120|     rr_band = classify(rr, econ)
  121| 
  122|     return DerivedBands(
  123|         exit_mechanism=exit_mechanism,
  124|         trail_state=trail_state,
  125|         risk_distance=risk_distance,
  126|         mfe_r=round(mfe_r, 6),
  127|         mae_r=round(mae_r, 6),
  128|         exit_bounded_capture=None if capture_value is None else round(capture_value, 6),
  129|         capture_state=capture_state,
  130|         rr_band=rr_band,
  131|     )

### research.band_tables:load_band_table  (src/research/band_tables.py:41-60)
   41| def load_band_table(table_id: str, *, path: Path = DEFAULT_BAND_TABLES_PATH) -> dict[str, Any]:
   42|     """Load one table by id from the PRIMARY JSON registry. Strict: no default table.
   43| 
   44|     Raises BandTableError if the file is missing, malformed, or the id is unknown —
   45|     a caller must name the table it wants, exactly as `load_ontology`/`load_catalog`
   46|     never guess which section a caller meant.
   47|     """
   48|     if not path.exists():
   49|         raise BandTableError(f"band-table registry missing: {path}")
   50|     with open(path, encoding="utf-8") as f:
   51|         data = json.load(f)
   52|     tables = data.get("tables")
   53|     if not isinstance(tables, dict) or not tables:
   54|         raise BandTableError(f"{path}: 'tables' must be a non-empty object")
   55|     if table_id not in tables:
   56|         raise BandTableError(
   57|             f"unknown band table {table_id!r}; known: {sorted(tables)}")
   58|     table = tables[table_id]
   59|     _validate_table(table_id, table)
   60|     return table

### research.band_tables:_validate_table  (src/research/band_tables.py:69-88)
   69| def _validate_table(table_id: str, table: dict) -> None:
   70|     kind = _require(table, "table_kind", table_id)
   71|     for key in ("axis", "unit", "cost_basis", "first_match_wins", "exhaustive",
   72|                 "mutually_exclusive", "bands"):
   73|         _require(table, key, table_id)
   74|     if not table["bands"]:
   75|         raise BandTableError(f"{table_id}: bands must be non-empty")
   76|     if kind == "guarded_two_stage":
   77|         guards = _require(table, "guards", table_id)
   78|         if not guards:
   79|             raise BandTableError(f"{table_id}: guarded_two_stage table must declare guards")
   80|         for g in guards:
   81|             for key in ("name", "priority", "condition", "params"):
   82|                 if key not in g:
   83|                     raise BandTableError(f"{table_id}: guard missing key {key!r}: {g}")
   84|         priorities = [g["priority"] for g in guards]
   85|         if priorities != sorted(priorities) or len(set(priorities)) != len(priorities):
   86|             raise BandTableError(f"{table_id}: guard priorities must be unique and ascending")
   87|     elif kind != "single_axis_interval":
   88|         raise BandTableError(f"{table_id}: unknown table_kind {kind!r}")

### research.opportunity_bands:_exit_mechanism  (src/research/opportunity_bands.py:69-86)
   69| def _exit_mechanism(outcome: str, rr_achieved: float) -> str:
   70|     if outcome == "TP_HIT":
   71|         return "TP_EXIT"
   72|     if outcome == "TIMEOUT":
   73|         return "TIMEOUT_EXIT"
   74|     if outcome == "SL_HIT":
   75|         if abs(rr_achieved + 1.0) < 1e-9:
   76|             return "ORIGINAL_STOP_EXIT"
   77|         if rr_achieved > -1.0:
   78|             return "TRAIL_STOP_EXIT"
   79|         # rr_achieved < -1.0 on an SL_HIT means SEM-016 adverse fill is in play, which
   80|         # SEM-037's own arming identity does not cover (its validation_rules say so
   81|         # explicitly) — fail closed rather than silently mislabel it ORIGINAL_STOP_EXIT.
   82|         raise OpportunityBandsError(
   83|             f"SL_HIT with rr_achieved={rr_achieved!r} < -1.0 — outside the SEM-037 "
   84|             "never-armed atom; this row was not produced by the documented kernel "
   85|             "(or an adverse-fill model is active) and cannot be classified as exact.")
   86|     raise OpportunityBandsError(f"unknown outcome literal {outcome!r} (known: {sorted(_KNOWN_OUTCOMES)})")

### research.band_tables:classify_capture  (src/research/band_tables.py:129-172)
  129| def classify_capture(mfe_r: float, rr_achieved: float, table: dict[str, Any]) -> tuple[str, float | None]:
  130|     """(state_or_band_name, capture_value_or_None) for a guarded_two_stage table.
  131| 
  132|     Stage 1: the declared guards, in ascending `priority` order — the first whose
  133|     condition holds wins and stage 2 is skipped, matching BT-CAPTURE-V1's own
  134|     guard-order-was-an-evidence-based-decision note (UNDEFINED > UNSTABLE > NEGATIVE >
  135|     VIOLATION). Every threshold a guard reads comes from that guard's own `params`.
  136|     Stage 2: once every guard has passed, `capture = rr_achieved / mfe_r` is banded via
  137|     `classify()` against the same table's `bands` list (an ordinary single-axis
  138|     partition once the guards have removed every degenerate case).
  139|     """
  140|     if table.get("table_kind") != "guarded_two_stage":
  141|         raise BandTableError(
  142|             f"classify_capture() requires a guarded_two_stage table, got {table.get('table_kind')!r}")
  143| 
  144|     guards = sorted(table["guards"], key=lambda g: g["priority"])
  145|     for guard in guards:
  146|         name = guard["name"]
  147|         params = guard["params"]
  148|         if name == "CAPTURE_UNDEFINED":
  149|             if mfe_r <= params["epsilon"]:
  150|                 return name, None
  151|         elif name == "CAPTURE_UNSTABLE":
  152|             eps = _guard_params(guards, "CAPTURE_UNDEFINED")["epsilon"]
  153|             if eps < mfe_r < params["unstable_threshold"]:
  154|                 return name, None
  155|         elif name == "CAPTURE_NEGATIVE":
  156|             from config_layer.strict_config import require
  157|             threshold = require(
  158|                 params, "unstable_threshold",
  159|                 section_name="CAPTURE_NEGATIVE.params", consumer="classify_capture",
  160|             )
  161|             if mfe_r >= threshold and rr_achieved < 0:
  162|                 return name, None
  163|         elif name == "CAPTURE_VIOLATION":
  164|             capture = rr_achieved / mfe_r
  165|             if capture > params["violation_threshold"]:
  166|                 return name, capture
  167|         else:
  168|             raise BandTableError(f"unrecognised guard {name!r} — extend classify_capture()")
  169| 
  170|     capture = rr_achieved / mfe_r
  171|     band_name = classify(capture, {**table, "table_kind": "single_axis_interval"})
  172|     return band_name, capture

### research.band_tables:classify  (src/research/band_tables.py:96-121)
   96| def classify(value: float, table: dict[str, Any]) -> str:
   97|     """First-match-wins band name for `value` against a single_axis_interval table.
   98| 
   99|     Half-open [lo,hi) per band; lo/hi of None mean unbounded. NaN/Inf route to the
  100|     table's declared `on_nan_or_inf` band name rather than raising — a band table
  101|     must have somewhere to put an invalid value, per its own `domain` contract.
  102|     """
  103|     if table.get("table_kind") not in (None, "single_axis_interval"):
  104|         raise BandTableError(
  105|             f"classify() requires a single_axis_interval table, got {table.get('table_kind')!r} "
  106|             "(use classify_capture() for guarded_two_stage)")
  107|     if not math.isfinite(value):
  108|         on_invalid = table.get("on_nan_or_inf")
  109|         if not on_invalid:
  110|             raise BandTableError("value is non-finite and table declares no on_nan_or_inf band")
  111|         return on_invalid["band_name"]
  112| 
  113|     for band in table["bands"]:
  114|         lo, hi = band["lo"], band["hi"]
  115|         lo_ok = True if lo is None else (value >= lo if band["lo_inclusive"] else value > lo)
  116|         hi_ok = True if hi is None else (value <= hi if band["hi_inclusive"] else value < hi)
  117|         if lo_ok and hi_ok:
  118|             return band["name"]
  119|     raise BandTableError(
  120|         f"value {value!r} matched no band — the table is not exhaustive (this is a data defect, "
  121|         "not a caller error; the registry's own floor should have caught it)")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _require, _guard_params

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


============================== PACKET B-0299 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0299 (tier B) - root research.opportunity_bands:sidecar_header
- Intended behaviour (spec):
  [research.opportunity_bands] (authority: src/research/opportunity_bands.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - opportunity_bands.py — Phase-1 arithmetic derivation over one SEM-037 kernel row.
  - Computes the layered-outcome-ontology fields (plan: docs/implementation_plan/ i-have-everything-i-crispy-dawn.md) for one row of `opportunities.jsonl`: `exit_mechanism`, `trail_state`, `risk_distance`, `mfe_r`/`mae_r`, `exit_bounded_capture` + its state/band, `rr_band`. Pure arithmetic on already-stored fields — no re-simulation of the SEM-037 kernel, no re-derivation from OHLC. Governed by CC-OPP-BAND-RESTATEMENT (CAN) / CC-OPP-BAND-NOT-ECONOMIC (CANNOT), `docs/governance/jsonl_claim_catalog.yaml`.
  - STRUCTURAL vs BEHAVIORAL (CLAUDE.md 6.5): TRAIL_MULT below is not a new threshold this module invents — it is opportunity_scanner.py's own `_simulate(trail_mult: float = 0.5)` kernel parameter (SEM-037 `formula`), named here so it is traceable rather than a bare literal. Every genuinely BEHAVIORAL threshold (the band edges, the capture-guard epsilons) lives in configs/research/band_tables.json and is read through `research.band_tables`, never hardcoded here.
  - FORBIDDEN AS CANONICAL (mirrors src/research/episodes/protocol.py's own tuple): this module reads `outcome`/`rr_achieved`/`mfe`/`mae` from the F-022 stream, which is exactly what CC-F022-CONTAMINATED refuses an ECONOMIC reading of — this module computes NUMBER-WORD restatements only (CC-OPP-BAND-RESTATEMENT) and asserts nothing about profitability, win rate, or trade quality.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): sidecar_header
- Called from: scripts.research.derive_opportunity_rr_bands:derive_file

CODE (only these functions are under review; STUBS are context only)
### research.opportunity_bands:sidecar_header  (src/research/opportunity_bands.py:134-152)
  134| def sidecar_header(*, source_path: str, source_run_id: str, source_trace_id: str) -> dict[str, Any]:
  135|     """The provenance header line every sidecar file must lead with (F-079/F-083/F-085's
  136|     silent-gap lesson: never let a derived artifact be ambiguous about what produced it,
  137|     under what claim authority, and against which band-table version)."""
  138|     return {
  139|         "type": "sidecar_header",
  140|         "generator": "scripts/research/derive_opportunity_rr_bands.py",
  141|         "source_path": source_path,
  142|         "source_run_id": source_run_id,
  143|         "source_trace_id": source_trace_id,
  144|         "band_table_id": _BAND_TABLE_ID,
  145|         "capture_table_id": _CAPTURE_TABLE_ID,
  146|         "mfe_basis": _EXIT_MECHANISM_BASIS,
  147|         "cost_basis": "NONE",
  148|         "governed_by_cc": "CC-OPP-BAND-RESTATEMENT",
  149|         "refused_by_cc": "CC-OPP-BAND-NOT-ECONOMIC",
  150|         "catalog_stream_status": "CONTAMINATED",
  151|         "meaning_authority": "INVENTORY_NOT_MARKET",
  152|     }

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


============================== PACKET B-0314 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0314 (tier B) - root research.probes.atlas_io:load_bar_structure
- Intended behaviour (spec):
  [research.probes.atlas_io] (authority: src/research/probes/atlas_io.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Decision-atlas IO helpers extracted from build_decision_atlas.py.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_bar_structure
- Called from: scripts.analysis.build_sweep_liquidity_fact:main

CODE (only these functions are under review; STUBS are context only)
### research.probes.atlas_io:load_bar_structure  (src/research/probes/atlas_io.py:7-14)
    7| def load_bar_structure(path: Path) -> dict[int, dict]:
    8|     out: dict[int, dict] = {}
    9|     with path.open(encoding="utf-8") as fh:
   10|         for line in fh:
   11|             rec = json.loads(line)
   12|             if rec.get("phase") != "WARMUP":
   13|                 out[int(rec["bar_index"])] = rec
   14|     return out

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


============================== PACKET B-0315 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0315 (tier B) - root research.probes.corpus:load_corpus
- Intended behaviour (spec):
  [research.probes.corpus] (authority: src/research/probes/corpus.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Candle corpus loading shared by analysis probes.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_corpus -> load_live_rows [i] -> join_and_verify [i]
- Called from: scripts.analysis.all_states_economic_probe:main, scripts.analysis.all_states_persistence_probe:main, scripts.analysis.build_decision_atlas:main, scripts.analysis.p001_excursion_probe:main, scripts.analysis.phase1_resolver_replay_evidence:_legacy_engine_shadow_main

CODE (only these functions are under review; STUBS are context only)
### research.probes.corpus:load_corpus  (src/research/probes/corpus.py:10-24)
   10| def load_corpus(source) -> list[dict]:
   11|     """Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
   12|     passes through, a path resolves via `corpus_store.load` (process-cached). Never opens the CSV."""
   13|     from research.mc_kit.bars import as_corpus
   14| 
   15|     rows = []
   16|     if True:
   17|         for i, r in enumerate(as_corpus(source).records()):
   18|             rows.append({
   19|                 "index": i,
   20|                 "ts": datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S"),
   21|                 "open": float(r["open"]), "high": float(r["high"]),
   22|                 "low": float(r["low"]), "close": float(r["close"]),
   23|             })
   24|     return rows

### research.probes.corpus:load_live_rows  (src/research/probes/corpus.py:26-33)
   26| def load_live_rows(path: Path) -> list[dict]:
   27|     out = []
   28|     with path.open(encoding="utf-8") as fh:
   29|         for line in fh:
   30|             rec = json.loads(line)
   31|             if rec.get("phase") == "LIVE":
   32|                 out.append(rec)
   33|     return out

### research.probes.corpus:join_and_verify  (src/research/probes/corpus.py:36-64)
   36| def join_and_verify(live: list[dict], corpus: list[dict]) -> tuple[list[dict], dict]:
   37|     """Join envelope rows to corpus bars BY TIMESTAMP and verify the OHLC agrees.
   38| 
   39|     The feature pipeline drops warmup bars and resets its index, so a POSITIONAL join is exactly
   40|     the alignment bug that has bitten this corpus before. Timestamp is the key; the OHLC compare
   41|     is the guard that proves the key was right.
   42|     """
   43|     by_ts = {c["ts"]: c for c in corpus}
   44|     joined, mismatches, unmatched = [], 0, 0
   45|     for rec in live:
   46|         ts = datetime.fromisoformat(rec["timestamp"])
   47|         bar = by_ts.get(ts)
   48|         if bar is None:
   49|             unmatched += 1
   50|             continue
   51|         fv = rec.get("resolver.feature_vector") or {}
   52|         for field in ("open", "high", "low", "close"):
   53|             if field not in fv:
   54|                 continue
   55|             # RELATIVE tolerance: the canonical vector stores prices as float32, so at XAUUSD's
   56|             # ~4,000 level it round-trips as 4155.47021484375 vs the CSV's 4155.47 -- ~2e-4 of
   57|             # representation noise. 1e-6 relative (~0.004 here) sits ~20x above that noise and
   58|             # orders of magnitude below any real misalignment, which would differ by whole
   59|             # dollars. An ABSOLUTE 1e-6 flagged all 2,222 rows and was a bug in this guard.
   60|             if abs(float(fv[field]) - bar[field]) > 1e-6 * max(1.0, abs(bar[field])):
   61|                 mismatches += 1
   62|                 break
   63|         joined.append({"rec": rec, "bar": bar})
   64|     return joined, {"unmatched": unmatched, "ohlc_mismatches": mismatches}
STUBS (callees outside this flow - signature + first docstring line only)
- research.mc_kit.bars:as_corpus  src/research/mc_kit/bars.py:21  `def as_corpus(source: "AdmittedCorpus | Path | str", instrument: str = "") -> AdmittedCorpus:`  - The SSOT corpus for `source`: an AdmittedCorpus passes through; a path resolves via

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.records[7]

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


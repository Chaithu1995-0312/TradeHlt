
============================== PACKET B-0289 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0289 (tier B) - root research.ohlcv_open_close_label:main
- Intended behaviour (spec):
  [research.ohlcv_open_close_label] (authority: src/research/ohlcv_open_close_label.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-2 executable open-vs-close label scorer.
  - Rules: docs/research/preregistration-bc2-open-close-label.md Live MT5 capture is optional. Synthetic scoring never flips G-06.
  - The discriminator is the SIGN of ``fetched_at_A - T_last``. Mutation of bar T is a liveness precondition (it proves the bar was still forming), and the 15-minute lattice check is a shape guard. See the prereg amendment (section 9) for the emission-layer contract this module implements.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _sha256_of -> classify_label_pair [i] -> _last -> _staleness_reason -> on_m15_lattice -> _find -> _mutated -> snap_from_dict [i]
- Called from: research.ohlcv_open_close_label:main, research.ohlcv_open_close_label:verify_admitted_artifact
KNOWN (already recorded - do NOT re-report these):
- F-098: MT5 `rates['time']` is the bar OPEN — proven by execution, not by belief, for the mt5 acquisition family

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_open_close_label:_sha256_of  (src/research/ohlcv_open_close_label.py:122-130)
  122| def _sha256_of(path: str) -> Optional[str]:
  123|     p = Path(path)
  124|     if not p.is_file():
  125|         return None
  126|     h = hashlib.sha256()
  127|     with p.open("rb") as fh:
  128|         for chunk in iter(lambda: fh.read(1 << 20), b""):
  129|             h.update(chunk)
  130|     return h.hexdigest()

### research.ohlcv_open_close_label:classify_label_pair  (src/research/ohlcv_open_close_label.py:222-292)
  222| def classify_label_pair(
  223|     snap_a: FetchSnap,
  224|     snap_b: FetchSnap,
  225|     *,
  226|     margin_seconds: int = MARGIN_SECONDS,
  227|     repo_root: Optional[Path] = None,
  228|     verify_admitted: bool = True,
  229| ) -> dict[str, Any]:
  230|     """Score two snapshots. First matching frozen rule wins (prereg section 5)."""
  231|     report = _base_report(
  232|         snap_a, snap_b, repo_root=repo_root, verify_admitted=verify_admitted
  233|     )
  234|     if snap_a.clock != "mt5_tick" or snap_b.clock != "mt5_tick":
  235|         report["reason"] = "clock=unavailable"
  236|         return _finalize(report)
  237|     last_a = _last(snap_a)
  238|     if last_a is None:
  239|         report["reason"] = "empty_rates_a"
  240|         return _finalize(report)
  241|     if not snap_b.bars:
  242|         report["reason"] = "empty_rates_b"
  243|         return _finalize(report)
  244|     for snap, which in ((snap_a, "a"), (snap_b, "b")):
  245|         stale = _staleness_reason(snap, which)
  246|         if stale:
  247|             report["reason"] = stale
  248|             return _finalize(report)
  249| 
  250|     t_a = _aware_utc(snap_a.fetched_at)
  251|     t_b = _aware_utc(snap_b.fetched_at)
  252|     t_bar = _aware_utc(last_a.timestamp)
  253|     delta = (t_a - t_bar).total_seconds()
  254|     report["delta_seconds_a"] = delta
  255|     bar_s = float(LATTICE_SECONDS)
  256|     margin = float(margin_seconds)
  257|     open_cand = margin < delta < (bar_s - margin)
  258|     close_cand = margin < (-delta) < (bar_s - margin)
  259|     if not open_cand and not close_cand:
  260|         report["reason"] = "not_mid_interval"
  261|         return _finalize(report)
  262|     report["candidate"] = "open" if open_cand else "close"
  263| 
  264|     if open_cand:
  265|         need_b = t_bar + timedelta(seconds=bar_s + margin)
  266|     else:
  267|         need_b = t_bar + timedelta(seconds=margin)
  268|     if t_b < need_b:
  269|         report["reason"] = "not_post_close"
  270|         return _finalize(report)
  271| 
  272|     if not on_m15_lattice(last_a.timestamp):
  273|         report["verdict"] = VERDICT_OTHER
  274|         report["reason"] = "t_not_on_m15_lattice"
  275|         return _finalize(report)
  276| 
  277|     bar_b = _find(snap_b, last_a.timestamp)
  278|     if bar_b is None:
  279|         report["verdict"] = VERDICT_OTHER
  280|         report["reason"] = "t_missing_in_b"
  281|         return _finalize(report)
  282|     if not _mutated(last_a, bar_b):
  283|         report["reason"] = "no_mutation"
  284|         return _finalize(report)
  285| 
  286|     if open_cand:
  287|         report["verdict"] = VERDICT_OPEN
  288|         report["reason"] = "open_candidate_and_mutation"
  289|         return _finalize(report)
  290|     report["verdict"] = VERDICT_CLOSE
  291|     report["reason"] = "close_candidate_and_mutation"
  292|     return _finalize(report)

### research.ohlcv_open_close_label:_staleness_reason  (src/research/ohlcv_open_close_label.py:211-219)
  211| def _staleness_reason(snap: FetchSnap, which: str) -> Optional[str]:
  212|     """Amendment 9.1. One-directional: may only downgrade to INSUFFICIENT."""
  213|     if snap.source != SOURCE_LIVE:
  214|         return None  # synthetic fixtures carry no wall clock
  215|     if snap.wall_clock_skew_seconds is None:
  216|         return f"stale_feed_unmeasured_{which}"
  217|     if abs(float(snap.wall_clock_skew_seconds)) > STALE_THRESHOLD_SECONDS:
  218|         return f"stale_feed_{which}"
  219|     return None

### research.ohlcv_open_close_label:_find  (src/research/ohlcv_open_close_label.py:109-114)
  109| def _find(snap: FetchSnap, ts: datetime) -> Optional[BarSnap]:
  110|     target = _aware_utc(ts)
  111|     for b in snap.bars:
  112|         if _aware_utc(b.timestamp) == target:
  113|             return b
  114|     return None

### research.ohlcv_open_close_label:snap_from_dict  (src/research/ohlcv_open_close_label.py:295-320)
  295| def snap_from_dict(raw: dict) -> FetchSnap:
  296|     fetched = datetime.fromisoformat(raw["fetched_at"])
  297|     bars = []
  298|     for row in raw["bars"]:
  299|         ts = datetime.fromisoformat(row["timestamp"])
  300|         bars.append(
  301|             BarSnap(
  302|                 timestamp=ts,
  303|                 open=float(row["open"]),
  304|                 high=float(row["high"]),
  305|                 low=float(row["low"]),
  306|                 close=float(row["close"]),
  307|                 volume=float(row["volume"]),
  308|             )
  309|         )
  310|     skew = raw.get("wall_clock_skew_seconds")
  311|     return FetchSnap(
  312|         fetched_at=fetched,
  313|         symbol=str(require(raw, "symbol", section_name="probe_snap", consumer="snap_from_dict")),
  314|         bars=tuple(bars),
  315|         clock=str(require(raw, "clock", section_name="probe_snap", consumer="snap_from_dict")),
  316|         source=str(require(raw, "source", section_name="probe_snap", consumer="snap_from_dict")),
  317|         clock_basis=str(require(raw, "clock_basis", section_name="probe_snap", consumer="snap_from_dict")),
  318|         terminal=raw.get("terminal"),
  319|         wall_clock_skew_seconds=None if skew is None else float(skew),
  320|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.ohlcv_open_close_label:_base_report  src/research/ohlcv_open_close_label.py:148  `def _base_report(`  - The ONE report shape. Every exit path returns this key set (D2).
- research.ohlcv_open_close_label:_finalize  src/research/ohlcv_open_close_label.py:192  `def _finalize(report: dict[str, Any]) -> dict[str, Any]:`  - Derive the G-06 tri-state and the proof flag from the verdict (D1, D3).
- research.ohlcv_open_close_label:_aware_utc  src/research/ohlcv_open_close_label.py:92  `def _aware_utc(ts: datetime) -> datetime:`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _last, on_m15_lattice, _mutated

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


============================== PACKET B-0290 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0290 (tier B) - root research.ohlcv_open_close_label:main
- Intended behaviour (spec):
  [research.ohlcv_open_close_label] (authority: src/research/ohlcv_open_close_label.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-2 executable open-vs-close label scorer.
  - Rules: docs/research/preregistration-bc2-open-close-label.md Live MT5 capture is optional. Synthetic scoring never flips G-06.
  - The discriminator is the SIGN of ``fetched_at_A - T_last``. Mutation of bar T is a liveness precondition (it proves the bar was still forming), and the 15-minute lattice check is a shape guard. See the prereg amendment (section 9) for the emission-layer contract this module implements.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> capture_mt5_snapshot -> _write_json -> snap_to_dict -> _aware_utc -> _finalize -> _base_report -> verify_admitted_artifact
- Called from: research.ohlcv_open_close_label:_find, research.ohlcv_open_close_label:classify_label_pair, research.ohlcv_open_close_label:on_m15_lattice
KNOWN (already recorded - do NOT re-report these):
- F-098: MT5 `rates['time']` is the bar OPEN — proven by execution, not by belief, for the mt5 acquisition family

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_open_close_label:main  (src/research/ohlcv_open_close_label.py:447-503)
  447| def main(argv: Optional[list[str]] = None) -> int:
  448|     p = argparse.ArgumentParser(
  449|         description="BC-2 open-vs-close label probe (preregistered; live MT5 optional)."
  450|     )
  451|     sub = p.add_subparsers(dest="cmd", required=True)
  452|     cap = sub.add_parser("capture", help="Write one MT5 snapshot JSON.")
  453|     cap.add_argument("--symbol", default="XAUUSD")
  454|     cap.add_argument("--out", required=True)
  455|     sc = sub.add_parser("score", help="Score two snapshot JSON files.")
  456|     sc.add_argument("--a", required=True)
  457|     sc.add_argument("--b", required=True)
  458|     sc.add_argument("--out", default=f"{DEFAULT_EVIDENCE_DIR}/score.json")
  459|     sc.add_argument(
  460|         "--require-verdict",
  461|         action="store_true",
  462|         help="Exit 1 unless the pair scores OPEN or CLOSE (default: 0 on any scored pair).",
  463|     )
  464|     args = p.parse_args(argv)
  465| 
  466|     if args.cmd == "capture":
  467|         try:
  468|             snap = capture_mt5_snapshot(args.symbol)
  469|         except LabelProbeError as exc:
  470|             payload = {"ok": False, "error": str(exc)}
  471|             _write_json(Path(args.out), payload)
  472|             print(json.dumps(payload))
  473|             return 2
  474|         payload = {"ok": True, **snap_to_dict(snap)}
  475|         _write_json(Path(args.out), payload)
  476|         print(
  477|             json.dumps(
  478|                 {
  479|                     "ok": True,
  480|                     "out": args.out,
  481|                     "fetched_at": payload["fetched_at"],
  482|                     "last_bar": (
  483|                         payload["bars"][-1]["timestamp"] if payload["bars"] else None
  484|                     ),
  485|                     "wall_clock_skew_seconds": payload["wall_clock_skew_seconds"],
  486|                 }
  487|             )
  488|         )
  489|         return 0
  490| 
  491|     raw_a = json.loads(Path(args.a).read_text(encoding="utf-8"))
  492|     raw_b = json.loads(Path(args.b).read_text(encoding="utf-8"))
  493|     if raw_a.get("ok") is False or raw_b.get("ok") is False:
  494|         report = _finalize(_base_report())
  495|         report["reason"] = "snapshot_capture_failed"
  496|     else:
  497|         report = classify_label_pair(snap_from_dict(raw_a), snap_from_dict(raw_b))
  498|     if args.out:
  499|         _write_json(Path(args.out), report)
  500|     print(json.dumps(report, indent=2))
  501|     if args.require_verdict and report["verdict"] not in (VERDICT_OPEN, VERDICT_CLOSE):
  502|         return 1
  503|     return 0

### research.ohlcv_open_close_label:capture_mt5_snapshot  (src/research/ohlcv_open_close_label.py:351-436)
  351| def capture_mt5_snapshot(
  352|     symbol: str = "XAUUSD", n_bars: int = 5, sync_retries: int = 4
  353| ) -> FetchSnap:
  354|     """Live capture. Fail closed if MetaTrader5 or the tick clock is missing.
  355| 
  356|     The first ``copy_rates_from_pos`` after ``symbol_select`` can return a COLD
  357|     CACHE whose newest bar is hours old (observed 2026-09-02: 5099s behind a live
  358|     tick). That scores ``not_mid_interval`` — a correct rejection, but
  359|     indistinguishable from a closed market. Retry until the returned window
  360|     reaches the live tick.
  361|     """
  362|     try:
  363|         import MetaTrader5 as mt5  # type: ignore
  364|     except Exception as exc:  # pragma: no cover
  365|         raise LabelProbeError(
  366|             f"MT5_UNAVAILABLE: MetaTrader5 import failed: {exc}"
  367|         ) from exc
  368|     if not mt5.initialize():
  369|         err = mt5.last_error()
  370|         raise LabelProbeError(f"MT5_UNAVAILABLE: initialize failed: {err}")
  371|     try:
  372|         if not mt5.symbol_select(symbol, True):
  373|             raise LabelProbeError(
  374|                 f"MT5_UNAVAILABLE: symbol_select {symbol}: {mt5.last_error()}"
  375|             )
  376|         ti = mt5.terminal_info()
  377|         ai = mt5.account_info()
  378|         terminal = {
  379|             "company": getattr(ti, "company", None) if ti else None,
  380|             "name": getattr(ti, "name", None) if ti else None,
  381|             "build": getattr(ti, "build", None) if ti else None,
  382|             "connected": getattr(ti, "connected", None) if ti else None,
  383|             # server identifies the broker feed; the account LOGIN is deliberately
  384|             # not recorded — nothing in the inference needs it.
  385|             "server": getattr(ai, "server", None) if ai else None,
  386|         }
  387| 
  388|         tick = None
  389|         rates = None
  390|         for _ in range(max(1, sync_retries)):
  391|             tick = mt5.symbol_info_tick(symbol)
  392|             rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_bars)
  393|             if tick is None or not getattr(tick, "time", None):
  394|                 time.sleep(2)
  395|                 continue
  396|             if rates is None or len(rates) == 0:
  397|                 time.sleep(2)
  398|                 continue
  399|             gap = int(tick.time) - int(rates[-1]["time"])
  400|             if 0 <= gap < LATTICE_SECONDS:
  401|                 break
  402|             time.sleep(2)
  403| 
  404|         if tick is None or not getattr(tick, "time", None):
  405|             raise LabelProbeError("clock=unavailable: symbol_info_tick.time missing")
  406|         if rates is None or len(rates) == 0:
  407|             raise LabelProbeError("empty_rates")
  408| 
  409|         wall_now = datetime.now(timezone.utc)
  410|         fetched_at = datetime.fromtimestamp(int(tick.time), tz=timezone.utc)
  411|         bars = []
  412|         for r in rates:
  413|             ts = datetime.fromtimestamp(int(r["time"]), tz=timezone.utc)
  414|             bars.append(
  415|                 BarSnap(
  416|                     timestamp=ts,
  417|                     open=float(r["open"]),
  418|                     high=float(r["high"]),
  419|                     low=float(r["low"]),
  420|                     close=float(r["close"]),
  421|                     volume=float(r["tick_volume"]),
  422|                 )
  423|             )
  424|         bars.sort(key=lambda b: b.timestamp)
  425|         return FetchSnap(
  426|             fetched_at=fetched_at,
  427|             symbol=symbol,
  428|             bars=tuple(bars),
  429|             clock="mt5_tick",
  430|             source=SOURCE_LIVE,
  431|             clock_basis=CLOCK_BASIS,
  432|             terminal=terminal,
  433|             wall_clock_skew_seconds=(wall_now - fetched_at).total_seconds(),
  434|         )
  435|     finally:
  436|         mt5.shutdown()

### research.ohlcv_open_close_label:snap_to_dict  (src/research/ohlcv_open_close_label.py:323-348)
  323| def snap_to_dict(snap: FetchSnap) -> dict:
  324|     def _iso(ts: datetime) -> str:
  325|         # NOTE (F-066): the "+00:00" suffix is NOMINAL. MT5 epochs are broker-server
  326|         # seconds; clock_basis names the real basis.
  327|         return _aware_utc(ts).isoformat()
  328| 
  329|     return {
  330|         "fetched_at": _iso(snap.fetched_at),
  331|         "symbol": snap.symbol,
  332|         "clock": snap.clock,
  333|         "clock_basis": snap.clock_basis,
  334|         "source": snap.source,
  335|         "terminal": snap.terminal,
  336|         "wall_clock_skew_seconds": snap.wall_clock_skew_seconds,
  337|         "bars": [
  338|             {
  339|                 "timestamp": _iso(b.timestamp),
  340|                 "open": b.open,
  341|                 "high": b.high,
  342|                 "low": b.low,
  343|                 "close": b.close,
  344|                 "volume": b.volume,
  345|             }
  346|             for b in snap.bars
  347|         ],
  348|     }

### research.ohlcv_open_close_label:_finalize  (src/research/ohlcv_open_close_label.py:192-208)
  192| def _finalize(report: dict[str, Any]) -> dict[str, Any]:
  193|     """Derive the G-06 tri-state and the proof flag from the verdict (D1, D3)."""
  194|     verdict = report["verdict"]
  195|     if verdict == VERDICT_OPEN:
  196|         report["g06_mt5"] = G06_PROVEN
  197|     elif verdict == VERDICT_CLOSE:
  198|         report["g06_mt5"] = G06_CONTRADICTED
  199|     else:
  200|         report["g06_mt5"] = G06_UNPROVEN
  201|     report["grants_g06_mt5"] = report["g06_mt5"] == G06_PROVEN
  202|     report["executable_open_vs_close_label_proof"] = bool(
  203|         verdict in (VERDICT_OPEN, VERDICT_CLOSE)
  204|         and report["source_a"] == SOURCE_LIVE
  205|         and report["source_b"] == SOURCE_LIVE
  206|         and report["admitted_sha256_match"] is True
  207|     )
  208|     return report

### research.ohlcv_open_close_label:_base_report  (src/research/ohlcv_open_close_label.py:148-189)
  148| def _base_report(
  149|     snap_a: Optional[FetchSnap] = None,
  150|     snap_b: Optional[FetchSnap] = None,
  151|     *,
  152|     repo_root: Optional[Path] = None,
  153|     verify_admitted: bool = True,
  154| ) -> dict[str, Any]:
  155|     """The ONE report shape. Every exit path returns this key set (D2)."""
  156|     if verify_admitted:
  157|         present, match = verify_admitted_artifact(repo_root)
  158|     else:
  159|         present, match = False, None
  160|     return {
  161|         "probe_id": "BC2-OPEN-CLOSE-XAUUSD-MT5-V1",
  162|         "dataset_id": DATASET_ID,
  163|         "admitted_sha256": ADMITTED_SHA256,
  164|         "admitted_path": ADMITTED_PATH,
  165|         "admitted_artifact_present": present,
  166|         "admitted_sha256_match": match,
  167|         "prereg": PREREG,
  168|         "verdict": VERDICT_INSUFFICIENT,
  169|         "reason": "",
  170|         "candidate": None,
  171|         "delta_seconds_a": None,
  172|         "clock_a": snap_a.clock if snap_a else None,
  173|         "clock_b": snap_b.clock if snap_b else None,
  174|         "clock_basis": snap_a.clock_basis if snap_a else CLOCK_BASIS,
  175|         "source_a": snap_a.source if snap_a else None,
  176|         "source_b": snap_b.source if snap_b else None,
  177|         "wall_clock_skew_seconds_a": snap_a.wall_clock_skew_seconds if snap_a else None,
  178|         "wall_clock_skew_seconds_b": snap_b.wall_clock_skew_seconds if snap_b else None,
  179|         "stale_threshold_seconds": STALE_THRESHOLD_SECONDS,
  180|         "terminal_a": snap_a.terminal if snap_a else None,
  181|         "terminal_b": snap_b.terminal if snap_b else None,
  182|         # The frozen dataset record carries no terminal identity, so a family match
  183|         # cannot be VERIFIED here — only recorded for a future comparison.
  184|         "producer_family_match": "UNVERIFIED_NO_RECORDED_TERMINAL",
  185|         "g06_mt5": G06_UNPROVEN,
  186|         "grants_g06_mt5": False,
  187|         "executable_open_vs_close_label_proof": False,
  188|         "ohlcv_closure": "UNCHANGED",
  189|     }

### research.ohlcv_open_close_label:verify_admitted_artifact  (src/research/ohlcv_open_close_label.py:133-145)
  133| def verify_admitted_artifact(
  134|     repo_root: Optional[Path] = None,
  135| ) -> tuple[bool, Optional[bool]]:
  136|     """Hash the admitted canonical CSV.
  137| 
  138|     Returns ``(present, match)``. ``match`` is None when the file is absent — the
  139|     report must not assert a binding it could not check.
  140|     """
  141|     root = repo_root or REPO_ROOT
  142|     digest = _sha256_of(str(root / ADMITTED_PATH))
  143|     if digest is None:
  144|         return False, None
  145|     return True, digest == ADMITTED_SHA256
STUBS (callees outside this flow - signature + first docstring line only)
- research.ohlcv_open_close_label:classify_label_pair  src/research/ohlcv_open_close_label.py:222  `def classify_label_pair(`  - Score two snapshots. First matching frozen rule wins (prereg section 5).
- research.ohlcv_open_close_label:snap_from_dict  src/research/ohlcv_open_close_label.py:295  `def snap_from_dict(raw: dict) -> FetchSnap:`
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
- research.ohlcv_open_close_label:_sha256_of  src/research/ohlcv_open_close_label.py:122  `def _sha256_of(path: str) -> Optional[str]:`
TRIVIAL (omitted, <= 4 lines): _write_json, _aware_utc

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_iso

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


============================== PACKET B-0291 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0291 (tier B) - root research.ohlcv_tick_attribution:main
- Intended behaviour (spec):
  [research.ohlcv_probe_report] (authority: src/research/ohlcv_probe_report.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Shared emission contract for OHLCV corpus-authority probes (BC-2, BC-4, ...).
  - Extracted from src/research/ohlcv_open_close_label.py after that scorer's emission-layer hardening (2026-09-03 prereg amendment section 9). ohlcv_open_close_label.py is left byte-identical -- its F-098 evidence artifact must stay reproducible -- so this module duplicates rather than imports from it. A later, separately-authorized turn may migrate BC-2 onto this shared module.
  - Contract this module provides, proven by the BC-2 probe: - one report shape from every exit path (_base_report) - fail-closed snapshot provenance: only a live capture may claim source=live_mt5 - a checked (not merely asserted) admitted-artifact hash binding - a one-directional staleness guard (can only downgrade a result, never manufacture one) - terminal provenance recorded WITHOUT the account login
  [research.ohlcv_tick_attribution] (authority: src/research/ohlcv_tick_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-4 residual attribution: what explains tick_volume vs len(copy_ticks_range)?
  - Rules: docs/research/preregistration-bc4-residual-attribution.md Probe id: BC4-RESIDUAL-ATTRIBUTION-XAUUSD-MT5-V1
  - F-099 measured a consistent 0.548%-0.676% gap (diffs 45/46/52/31 on tick_volumes 6654/7478/9483/4924). This module decomposes that gap WITHIN the returned tick stream.
  - It cannot be decomposed ACROSS tick classes: COPY_TICKS_INFO == COPY_TICKS_ALL == 9535 and COPY_TICKS_TRADE == 0 on the 22:45 bar (BC-4 Phase 0). Only one class is populated.
  - The candidate list below is FROZEN. No candidate may be added, tuned, or parameterised after seeing discovery output; exact integer equality is required, with no tolerance band. Zero survivors is UNATTRIBUTED -- a real outcome, not a prompt to widen the list.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): aware_utc -> snap_from_dict [i] -> build_report [i] -> base_report -> verify_admitted_artifact -> _sha256_of -> staleness_reason -> attribute
- Called from: research.ohlcv_tick_attribution:main, research.ohlcv_tick_attribution:snap_to_dict, research.ohlcv_volume_semantics:main, research.ohlcv_volume_semantics:score_volume_semantics, research.ohlcv_volume_semantics:snap_to_dict
KNOWN (already recorded - do NOT re-report these):
- F-099: MT5 `volume` counts something tick-adjacent (H_REAL rejected, artifact fully bound over 2 years) but does not exact-match COPY_TICKS_ALL — T
- F-100: The BC-4 tick-volume residual is UNATTRIBUTED — a perfect 4/4 discovery pattern failed out-of-sample, and the MT5 tick FLAG VOCABULARY is no

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_tick_attribution:snap_from_dict  (src/research/ohlcv_tick_attribution.py:355-365)
  355| def snap_from_dict(raw: dict) -> ProbeSnapshot:
  356|     skew = raw.get("wall_clock_skew_seconds")
  357|     return ProbeSnapshot(
  358|         fetched_at=datetime.fromisoformat(raw["fetched_at"]),
  359|         symbol=str(require(raw, "symbol", section_name="probe_snap", consumer="snap_from_dict")),
  360|         source=str(require(raw, "source", section_name="probe_snap", consumer="snap_from_dict")),
  361|         clock_basis=str(require(raw, "clock_basis", section_name="probe_snap", consumer="snap_from_dict")),
  362|         terminal=raw.get("terminal"),
  363|         wall_clock_skew_seconds=None if skew is None else float(skew),
  364|         payload=raw.get("payload") or {},
  365|     )

### research.ohlcv_tick_attribution:build_report  (src/research/ohlcv_tick_attribution.py:373-429)
  373| def build_report(
  374|     disc: ProbeSnapshot,
  375|     hold: Optional[ProbeSnapshot] = None,
  376|     *,
  377|     repo_root: Optional[Path] = None,
  378|     verify_admitted: bool = True,
  379| ) -> dict[str, Any]:
  380|     report = base_report(
  381|         PROBE_ID,
  382|         snap_a=disc,
  383|         snap_b=hold,
  384|         prereg=PREREG,
  385|         repo_root=repo_root,
  386|         verify_admitted=verify_admitted,
  387|     )
  388|     stale = staleness_reason(disc, "a") or (staleness_reason(hold, "b") if hold else None)
  389|     if stale:
  390|         report.update({"outcome": OUTCOME_INSUFFICIENT, "reason": stale})
  391|         return report
  392| 
  393|     disc_bars = disc.payload.get("bars", [])
  394|     hold_bars = hold.payload.get("bars", []) if hold else None
  395|     report.update(attribute(disc_bars, hold_bars))
  396|     report["discovery_table"] = [
  397|         {
  398|             "T": b["T"],
  399|             "tick_volume": b["tick_volume"],
  400|             "candidates": b["candidates"],
  401|             "flag_histogram": b.get("flag_histogram"),
  402|         }
  403|         for b in disc_bars
  404|     ]
  405|     if hold_bars:
  406|         report["holdout_table"] = [
  407|             {"T": b["T"], "tick_volume": b["tick_volume"], "candidates": b["candidates"]}
  408|             for b in hold_bars
  409|         ]
  410|     if hold_bars:
  411|         report.update(score_v2(hold_bars))
  412|     report["flag_vocabulary_discovery"] = sorted(
  413|         {k for b in disc_bars for k in (b.get("flag_histogram") or {})}, key=int
  414|     )
  415|     report["flag_vocabulary_holdout"] = sorted(
  416|         {k for b in (hold_bars or []) for k in (b.get("flag_histogram") or {})}, key=int
  417|     )
  418|     report["discovery_fetched_at"] = aware_utc(disc.fetched_at).isoformat()
  419|     report["holdout_fetched_at"] = (
  420|         aware_utc(hold.fetched_at).isoformat() if hold else None
  421|     )
  422|     # An ATTRIBUTED outcome is citable only from independent LIVE captures.
  423|     report["independent_captures"] = bool(
  424|         hold is not None
  425|         and disc.source == SOURCE_LIVE
  426|         and hold.source == SOURCE_LIVE
  427|         and aware_utc(disc.fetched_at) != aware_utc(hold.fetched_at)
  428|     )
  429|     return report

### research.ohlcv_probe_report:base_report  (src/research/ohlcv_probe_report.py:124-158)
  124| def base_report(
  125|     probe_id: str,
  126|     *,
  127|     snap_a: Optional[ProbeSnapshot] = None,
  128|     snap_b: Optional[ProbeSnapshot] = None,
  129|     prereg: str,
  130|     repo_root: Optional[Path] = None,
  131|     verify_admitted: bool = True,
  132| ) -> dict[str, Any]:
  133|     """The ONE report shape every exit path returns, shared across BC probes."""
  134|     if verify_admitted:
  135|         present, match = verify_admitted_artifact(repo_root)
  136|     else:
  137|         present, match = False, None
  138|     return {
  139|         "probe_id": probe_id,
  140|         "dataset_id": DATASET_ID,
  141|         "admitted_sha256": ADMITTED_SHA256,
  142|         "admitted_path": ADMITTED_PATH,
  143|         "admitted_artifact_present": present,
  144|         "admitted_sha256_match": match,
  145|         "prereg": prereg,
  146|         "clock_basis": snap_a.clock_basis if snap_a else CLOCK_BASIS,
  147|         "source_a": snap_a.source if snap_a else None,
  148|         "source_b": snap_b.source if snap_b else None,
  149|         "wall_clock_skew_seconds_a": snap_a.wall_clock_skew_seconds if snap_a else None,
  150|         "wall_clock_skew_seconds_b": snap_b.wall_clock_skew_seconds if snap_b else None,
  151|         "stale_threshold_seconds": STALE_THRESHOLD_SECONDS,
  152|         "terminal_a": snap_a.terminal if snap_a else None,
  153|         "terminal_b": snap_b.terminal if snap_b else None,
  154|         # The frozen dataset record carries no terminal identity, so a family match cannot
  155|         # be VERIFIED -- only recorded for a future comparison.
  156|         "producer_family_match": "UNVERIFIED_NO_RECORDED_TERMINAL",
  157|         "ohlcv_closure": "UNCHANGED",
  158|     }

### research.ohlcv_probe_report:verify_admitted_artifact  (src/research/ohlcv_probe_report.py:65-73)
   65| def verify_admitted_artifact(
   66|     repo_root: Optional[Path] = None,
   67| ) -> tuple[bool, Optional[bool]]:
   68|     """Hash the admitted canonical CSV. Returns (present, match); match is None if absent."""
   69|     root = repo_root or REPO_ROOT
   70|     digest = _sha256_of(str(root / ADMITTED_PATH))
   71|     if digest is None:
   72|         return False, None
   73|     return True, digest == ADMITTED_SHA256

### research.ohlcv_probe_report:_sha256_of  (src/research/ohlcv_probe_report.py:54-62)
   54| def _sha256_of(path: str) -> Optional[str]:
   55|     p = Path(path)
   56|     if not p.is_file():
   57|         return None
   58|     h = hashlib.sha256()
   59|     with p.open("rb") as fh:
   60|         for chunk in iter(lambda: fh.read(1 << 20), b""):
   61|             h.update(chunk)
   62|     return h.hexdigest()

### research.ohlcv_probe_report:staleness_reason  (src/research/ohlcv_probe_report.py:100-108)
  100| def staleness_reason(snap: ProbeSnapshot, which: str) -> Optional[str]:
  101|     """One-directional: may only downgrade a result to INSUFFICIENT, never manufacture one."""
  102|     if snap.source != SOURCE_LIVE:
  103|         return None  # synthetic fixtures carry no wall clock
  104|     if snap.wall_clock_skew_seconds is None:
  105|         return f"stale_feed_unmeasured_{which}"
  106|     if abs(float(snap.wall_clock_skew_seconds)) > STALE_THRESHOLD_SECONDS:
  107|         return f"stale_feed_{which}"
  108|     return None

### research.ohlcv_tick_attribution:attribute  (src/research/ohlcv_tick_attribution.py:161-203)
  161| def attribute(
  162|     discovery_bars: list[dict], holdout_bars: Optional[list[dict]] = None
  163| ) -> dict[str, Any]:
  164|     """Apply the frozen outcome rules. Discovery narrows; holdout confirms."""
  165|     result: dict[str, Any] = {
  166|         "frozen_candidates": list(FROZEN_CANDIDATE_IDS),
  167|         "n_discovery_bars": len(discovery_bars),
  168|         "n_holdout_bars": 0 if not holdout_bars else len(holdout_bars),
  169|         "discovery_survivors": [],
  170|         "holdout_survivors": [],
  171|         "winner": None,
  172|         "outcome": OUTCOME_INSUFFICIENT,
  173|     }
  174|     if not discovery_bars:
  175|         result["reason"] = "no_discovery_bars"
  176|         return result
  177| 
  178|     disc = survivors(discovery_bars)
  179|     result["discovery_survivors"] = disc
  180| 
  181|     if not disc:
  182|         result["outcome"] = OUTCOME_UNATTRIBUTED
  183|         result["reason"] = "no_candidate_matches_every_discovery_bar"
  184|         return result
  185| 
  186|     if not holdout_bars:
  187|         result["outcome"] = OUTCOME_PENDING_HOLDOUT
  188|         result["reason"] = "discovery_survivors_await_independent_holdout"
  189|         return result
  190| 
  191|     hold = [c for c in survivors(holdout_bars) if c in disc]
  192|     result["holdout_survivors"] = hold
  193|     if len(hold) == 1:
  194|         result["outcome"] = OUTCOME_ATTRIBUTED
  195|         result["winner"] = hold[0]
  196|         result["reason"] = "unique_candidate_matches_discovery_and_holdout"
  197|     elif len(hold) > 1:
  198|         result["outcome"] = OUTCOME_AMBIGUOUS
  199|         result["reason"] = "holdout_could_not_separate_survivors"
  200|     else:
  201|         result["outcome"] = OUTCOME_UNATTRIBUTED
  202|         result["reason"] = "discovery_survivors_failed_holdout"
  203|     return result
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- research.ohlcv_tick_attribution:score_v2  src/research/ohlcv_tick_attribution.py:222  `def score_v2(holdout_bars: list[dict]) -> dict[str, Any]:`  - Test C9_flag_bid on holdout bars ONLY. No candidate search, no tolerance band.
- research.ohlcv_tick_attribution:survivors  src/research/ohlcv_tick_attribution.py:150  `def survivors(bars: list[dict]) -> list[str]:`  - Candidates matching tick_volume EXACTLY on every bar. No tolerance band.
TRIVIAL (omitted, <= 4 lines): aware_utc

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], research.ohlcv_probe_report.ProbeSnapshot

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


============================== PACKET B-0293 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0293 (tier B) - root research.ohlcv_tick_attribution:_c0_len
- Intended behaviour (spec):
  [research.ohlcv_tick_attribution] (authority: src/research/ohlcv_tick_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-4 residual attribution: what explains tick_volume vs len(copy_ticks_range)?
  - Rules: docs/research/preregistration-bc4-residual-attribution.md Probe id: BC4-RESIDUAL-ATTRIBUTION-XAUUSD-MT5-V1
  - F-099 measured a consistent 0.548%-0.676% gap (diffs 45/46/52/31 on tick_volumes 6654/7478/9483/4924). This module decomposes that gap WITHIN the returned tick stream.
  - It cannot be decomposed ACROSS tick classes: COPY_TICKS_INFO == COPY_TICKS_ALL == 9535 and COPY_TICKS_TRADE == 0 on the 22:45 bar (BC-4 Phase 0). Only one class is populated.
  - The candidate list below is FROZEN. No candidate may be added, tuned, or parameterised after seeing discovery output; exact integer equality is required, with no tolerance band. Zero survivors is UNATTRIBUTED -- a real outcome, not a prompt to widen the list.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _c0_len -> _c1_exclusive_upper [i] -> _exclusive_upper -> _c2_dedup_exact [i] -> _c3_price_changed [i] -> _price_changed -> _c4_flag_bid_or_ask [i] -> _c5_flag_last [i]
- Called from: research.ohlcv_tick_attribution:_c7_excl_and_price_changed, research.ohlcv_tick_attribution:_c8_excl_and_flag_bid_ask
KNOWN (already recorded - do NOT re-report these):
- F-100: The BC-4 tick-volume residual is UNATTRIBUTED — a perfect 4/4 discovery pattern failed out-of-sample, and the MT5 tick FLAG VOCABULARY is no

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_tick_attribution:_c2_dedup_exact  (src/research/ohlcv_tick_attribution.py:79-88)
   79| def _c2_dedup_exact(ticks: list[dict], t0: int) -> int:
   80|     """C1 + drop exact duplicates on (time_msc, bid, ask, last, flags)."""
   81|     seen = set()
   82|     n = 0
   83|     for t in _exclusive_upper(ticks, t0):
   84|         key = (int(t["time_msc"]), t["bid"], t["ask"], t["last"], int(t["flags"]))
   85|         if key not in seen:
   86|             seen.add(key)
   87|             n += 1
   88|     return n

### research.ohlcv_tick_attribution:_price_changed  (src/research/ohlcv_tick_attribution.py:91-99)
   91| def _price_changed(ticks: list[dict]) -> int:
   92|     n = 0
   93|     prev = None
   94|     for t in ticks:
   95|         cur = (t["bid"], t["ask"])
   96|         if prev is None or cur != prev:
   97|             n += 1
   98|         prev = cur
   99|     return n
TRIVIAL (omitted, <= 4 lines): _c0_len, _c1_exclusive_upper, _exclusive_upper, _c3_price_changed, _c4_flag_bid_or_ask, _c5_flag_last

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


============================== PACKET B-0294 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0294 (tier B) - root research.ohlcv_tick_attribution:_c6_distinct_time_msc
- Intended behaviour (spec):
  [research.ohlcv_tick_attribution] (authority: src/research/ohlcv_tick_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-4 residual attribution: what explains tick_volume vs len(copy_ticks_range)?
  - Rules: docs/research/preregistration-bc4-residual-attribution.md Probe id: BC4-RESIDUAL-ATTRIBUTION-XAUUSD-MT5-V1
  - F-099 measured a consistent 0.548%-0.676% gap (diffs 45/46/52/31 on tick_volumes 6654/7478/9483/4924). This module decomposes that gap WITHIN the returned tick stream.
  - It cannot be decomposed ACROSS tick classes: COPY_TICKS_INFO == COPY_TICKS_ALL == 9535 and COPY_TICKS_TRADE == 0 on the 22:45 bar (BC-4 Phase 0). Only one class is populated.
  - The candidate list below is FROZEN. No candidate may be added, tuned, or parameterised after seeing discovery output; exact integer equality is required, with no tolerance band. Zero survivors is UNATTRIBUTED -- a real outcome, not a prompt to widen the list.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _c6_distinct_time_msc -> _c7_excl_and_price_changed [i] -> _c8_excl_and_flag_bid_ask [i] -> survivors [i] -> score_v2 [i]
- Called from: research.ohlcv_tick_attribution:attribute, research.ohlcv_tick_attribution:build_report
KNOWN (already recorded - do NOT re-report these):
- F-100: The BC-4 tick-volume residual is UNATTRIBUTED — a perfect 4/4 discovery pattern failed out-of-sample, and the MT5 tick FLAG VOCABULARY is no

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_tick_attribution:_c8_excl_and_flag_bid_ask  (src/research/ohlcv_tick_attribution.py:123-128)
  123| def _c8_excl_and_flag_bid_ask(ticks: list[dict], t0: int) -> int:
  124|     return sum(
  125|         1
  126|         for t in _exclusive_upper(ticks, t0)
  127|         if int(t["flags"]) & (TICK_FLAG_BID | TICK_FLAG_ASK)
  128|     )

### research.ohlcv_tick_attribution:survivors  (src/research/ohlcv_tick_attribution.py:150-158)
  150| def survivors(bars: list[dict]) -> list[str]:
  151|     """Candidates matching tick_volume EXACTLY on every bar. No tolerance band."""
  152|     if not bars:
  153|         return []
  154|     out = []
  155|     for cid in FROZEN_CANDIDATE_IDS:
  156|         if all(b["candidates"].get(cid) == b["tick_volume"] for b in bars):
  157|             out.append(cid)
  158|     return out

### research.ohlcv_tick_attribution:score_v2  (src/research/ohlcv_tick_attribution.py:222-250)
  222| def score_v2(holdout_bars: list[dict]) -> dict[str, Any]:
  223|     """Test C9_flag_bid on holdout bars ONLY. No candidate search, no tolerance band."""
  224|     result: dict[str, Any] = {
  225|         "v2_candidate": V2_CANDIDATE_ID,
  226|         "v2_min_holdout_bars": V2_MIN_HOLDOUT_BARS,
  227|         "v2_n_holdout_bars": len(holdout_bars),
  228|         "v2_table": [],
  229|         "v2_outcome": OUTCOME_PENDING_HOLDOUT,
  230|     }
  231|     for b in holdout_bars:
  232|         got = b["candidates"].get(V2_CANDIDATE_ID)
  233|         result["v2_table"].append(
  234|             {
  235|                 "T": b["T"],
  236|                 "tick_volume": b["tick_volume"],
  237|                 V2_CANDIDATE_ID: got,
  238|                 "exact": got == b["tick_volume"],
  239|             }
  240|         )
  241|     if len(holdout_bars) < V2_MIN_HOLDOUT_BARS:
  242|         result["v2_reason"] = "below_min_holdout_bars"
  243|         return result
  244|     if all(row["exact"] for row in result["v2_table"]):
  245|         result["v2_outcome"] = OUTCOME_ATTRIBUTED_V2
  246|         result["v2_reason"] = "exact_match_on_every_holdout_bar"
  247|     else:
  248|         result["v2_outcome"] = OUTCOME_UNATTRIBUTED_V2
  249|         result["v2_reason"] = "holdout_mismatch_discovery_pattern_did_not_generalise"
  250|     return result
STUBS (callees outside this flow - signature + first docstring line only)
- research.ohlcv_tick_attribution:_price_changed  src/research/ohlcv_tick_attribution.py:91  `def _price_changed(ticks: list[dict]) -> int:`
- research.ohlcv_tick_attribution:_exclusive_upper  src/research/ohlcv_tick_attribution.py:69  `def _exclusive_upper(ticks: list[dict], t0: int) -> list[dict]:`
TRIVIAL (omitted, <= 4 lines): _c6_distinct_time_msc, _c7_excl_and_price_changed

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


============================== PACKET B-0295 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0295 (tier B) - root research.ohlcv_tick_attribution:main
- Intended behaviour (spec):
  [research.ohlcv_probe_report] (authority: src/research/ohlcv_probe_report.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Shared emission contract for OHLCV corpus-authority probes (BC-2, BC-4, ...).
  - Extracted from src/research/ohlcv_open_close_label.py after that scorer's emission-layer hardening (2026-09-03 prereg amendment section 9). ohlcv_open_close_label.py is left byte-identical -- its F-098 evidence artifact must stay reproducible -- so this module duplicates rather than imports from it. A later, separately-authorized turn may migrate BC-2 onto this shared module.
  - Contract this module provides, proven by the BC-2 probe: - one report shape from every exit path (_base_report) - fail-closed snapshot provenance: only a live capture may claim source=live_mt5 - a checked (not merely asserted) admitted-artifact hash binding - a one-directional staleness guard (can only downgrade a result, never manufacture one) - terminal provenance recorded WITHOUT the account login
  [research.ohlcv_tick_attribution] (authority: src/research/ohlcv_tick_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BC-4 residual attribution: what explains tick_volume vs len(copy_ticks_range)?
  - Rules: docs/research/preregistration-bc4-residual-attribution.md Probe id: BC4-RESIDUAL-ATTRIBUTION-XAUUSD-MT5-V1
  - F-099 measured a consistent 0.548%-0.676% gap (diffs 45/46/52/31 on tick_volumes 6654/7478/9483/4924). This module decomposes that gap WITHIN the returned tick stream.
  - It cannot be decomposed ACROSS tick classes: COPY_TICKS_INFO == COPY_TICKS_ALL == 9535 and COPY_TICKS_TRADE == 0 on the 22:45 bar (BC-4 Phase 0). Only one class is populated.
  - The candidate list below is FROZEN. No candidate may be added, tuned, or parameterised after seeing discovery output; exact integer equality is required, with no tolerance band. Zero survivors is UNATTRIBUTED -- a real outcome, not a prompt to widen the list.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> capture_tick_bars -> terminal_provenance -> score_bar -> c9_flag_bid -> _flag_histogram -> _write_json -> snap_to_dict
- Called from: research.ohlcv_volume_semantics:capture_bc4_snapshot
KNOWN (already recorded - do NOT re-report these):
- F-099: MT5 `volume` counts something tick-adjacent (H_REAL rejected, artifact fully bound over 2 years) but does not exact-match COPY_TICKS_ALL — T
- F-100: The BC-4 tick-volume residual is UNATTRIBUTED — a perfect 4/4 discovery pattern failed out-of-sample, and the MT5 tick FLAG VOCABULARY is no

CODE (only these functions are under review; STUBS are context only)
### research.ohlcv_tick_attribution:main  (src/research/ohlcv_tick_attribution.py:432-473)
  432| def main(argv: Optional[list[str]] = None) -> int:
  433|     p = argparse.ArgumentParser(description="BC-4 residual attribution probe.")
  434|     sub = p.add_subparsers(dest="cmd", required=True)
  435|     cap = sub.add_parser("capture", help="Capture one set of tick-scored bars.")
  436|     cap.add_argument("--symbol", default="XAUUSD")
  437|     cap.add_argument("--out", required=True)
  438|     sc = sub.add_parser("attribute", help="Apply the frozen outcome rules.")
  439|     sc.add_argument("--discovery", required=True)
  440|     sc.add_argument("--holdout", default="")
  441|     sc.add_argument("--out", default=f"{DEFAULT_EVIDENCE_DIR}/attribution.json")
  442|     args = p.parse_args(argv)
  443| 
  444|     if args.cmd == "capture":
  445|         try:
  446|             snap = capture_tick_bars(args.symbol)
  447|         except ProbeError as exc:
  448|             payload = {"ok": False, "error": str(exc)}
  449|             _write_json(Path(args.out), payload)
  450|             print(json.dumps(payload))
  451|             return 2
  452|         payload = {"ok": True, **snap_to_dict(snap)}
  453|         _write_json(Path(args.out), payload)
  454|         print(
  455|             json.dumps(
  456|                 {
  457|                     "ok": True,
  458|                     "out": args.out,
  459|                     "fetched_at": payload["fetched_at"],
  460|                     "n_bars": len(snap.payload.get("bars", [])),
  461|                 }
  462|             )
  463|         )
  464|         return 0
  465| 
  466|     disc = snap_from_dict(json.loads(Path(args.discovery).read_text(encoding="utf-8")))
  467|     hold = None
  468|     if args.holdout:
  469|         hold = snap_from_dict(json.loads(Path(args.holdout).read_text(encoding="utf-8")))
  470|     report = build_report(disc, hold)
  471|     _write_json(Path(args.out), report)
  472|     print(json.dumps({k: v for k, v in report.items() if k != "discovery_table"}, indent=2))
  473|     return 0

### research.ohlcv_tick_attribution:capture_tick_bars  (src/research/ohlcv_tick_attribution.py:254-332)
  254| def capture_tick_bars(
  255|     symbol: str = "XAUUSD", n_recent_bars: int = 4, raw_sample: int = 40
  256| ) -> ProbeSnapshot:
  257|     """Capture recently-closed bars with their FULL tick arrays scored per candidate.
  258| 
  259|     Candidate counts are computed here (deterministically, from the frozen list) rather
  260|     than dumping ~9,500 ticks/bar into the evidence artifact. A small raw_sample is kept
  261|     per bar for inspection.
  262|     """
  263|     try:
  264|         import MetaTrader5 as mt5  # type: ignore
  265|     except Exception as exc:  # pragma: no cover
  266|         raise ProbeError(f"MT5_UNAVAILABLE: import failed: {exc}") from exc
  267|     if not mt5.initialize():
  268|         raise ProbeError(f"MT5_UNAVAILABLE: initialize failed: {mt5.last_error()}")
  269|     try:
  270|         if not mt5.symbol_select(symbol, True):
  271|             raise ProbeError(f"MT5_UNAVAILABLE: symbol_select: {mt5.last_error()}")
  272|         terminal = terminal_provenance(mt5)
  273|         tick = mt5.symbol_info_tick(symbol)
  274|         if tick is None or not getattr(tick, "time", None):
  275|             raise ProbeError("clock=unavailable: symbol_info_tick.time missing")
  276|         fetched_at = datetime.fromtimestamp(int(tick.time), tz=timezone.utc)
  277|         wall_now = datetime.now(timezone.utc)
  278| 
  279|         rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_recent_bars + 2)
  280|         if rates is None or len(rates) == 0:
  281|             raise ProbeError("empty_rates")
  282|         closed = [r for r in rates if int(r["time"]) + BAR_SECONDS <= int(tick.time)]
  283| 
  284|         bars: list[dict] = []
  285|         for r in closed[-n_recent_bars:]:
  286|             t0 = int(r["time"])
  287|             T = datetime.fromtimestamp(t0, tz=timezone.utc)
  288|             close_t = T + timedelta(minutes=BAR_MINUTES)
  289|             # same nominal clock basis on both sides (F-066)
  290|             age = (fetched_at - close_t).total_seconds()
  291|             if age < 0 or age > FRESHNESS_SECONDS:
  292|                 continue
  293|             raw = mt5.copy_ticks_range(symbol, T, close_t, mt5.COPY_TICKS_ALL)
  294|             if raw is None or len(raw) == 0:
  295|                 continue
  296|             ticks = [
  297|                 {
  298|                     "time_msc": int(x["time_msc"]),
  299|                     "bid": float(x["bid"]),
  300|                     "ask": float(x["ask"]),
  301|                     "last": float(x["last"]),
  302|                     "flags": int(x["flags"]),
  303|                 }
  304|                 for x in raw
  305|             ]
  306|             bars.append(
  307|                 {
  308|                     "T": T.isoformat(),
  309|                     "bar_start_epoch": t0,
  310|                     "tick_volume": int(r["tick_volume"]),
  311|                     "real_volume": int(r["real_volume"]),
  312|                     "n_raw_ticks": len(ticks),
  313|                     "candidates": {
  314|                         **score_bar(ticks, t0),
  315|                         V2_CANDIDATE_ID: c9_flag_bid(ticks, t0),
  316|                     },
  317|                     "flag_histogram": _flag_histogram(ticks),
  318|                     "raw_sample": ticks[:raw_sample],
  319|                 }
  320|             )
  321| 
  322|         return ProbeSnapshot(
  323|             fetched_at=fetched_at,
  324|             symbol=symbol,
  325|             source=SOURCE_LIVE,
  326|             clock_basis=CLOCK_BASIS,
  327|             terminal=terminal,
  328|             wall_clock_skew_seconds=(wall_now - fetched_at).total_seconds(),
  329|             payload={"bars": bars},
  330|         )
  331|     finally:
  332|         mt5.shutdown()

### research.ohlcv_probe_report:terminal_provenance  (src/research/ohlcv_probe_report.py:111-121)
  111| def terminal_provenance(mt5module) -> dict:
  112|     """Terminal identity WITHOUT the account login -- nothing in these probes needs it."""
  113|     ti = mt5module.terminal_info()
  114|     ai = mt5module.account_info()
  115|     return {
  116|         "company": getattr(ti, "company", None) if ti else None,
  117|         "name": getattr(ti, "name", None) if ti else None,
  118|         "build": getattr(ti, "build", None) if ti else None,
  119|         "connected": getattr(ti, "connected", None) if ti else None,
  120|         "server": getattr(ai, "server", None) if ai else None,
  121|     }

### research.ohlcv_tick_attribution:_flag_histogram  (src/research/ohlcv_tick_attribution.py:335-340)
  335| def _flag_histogram(ticks: list[dict]) -> dict[str, int]:
  336|     hist: dict[str, int] = {}
  337|     for t in ticks:
  338|         key = str(int(t["flags"]))
  339|         hist[key] = hist.get(key, 0) + 1
  340|     return dict(sorted(hist.items(), key=lambda kv: -kv[1]))

### research.ohlcv_tick_attribution:snap_to_dict  (src/research/ohlcv_tick_attribution.py:343-352)
  343| def snap_to_dict(snap: ProbeSnapshot) -> dict:
  344|     return {
  345|         "fetched_at": aware_utc(snap.fetched_at).isoformat(),
  346|         "symbol": snap.symbol,
  347|         "clock_basis": snap.clock_basis,
  348|         "source": snap.source,
  349|         "terminal": snap.terminal,
  350|         "wall_clock_skew_seconds": snap.wall_clock_skew_seconds,
  351|         "payload": snap.payload,
  352|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.ohlcv_tick_attribution:snap_from_dict  src/research/ohlcv_tick_attribution.py:355  `def snap_from_dict(raw: dict) -> ProbeSnapshot:`
- research.ohlcv_tick_attribution:build_report  src/research/ohlcv_tick_attribution.py:373  `def build_report(`
- research.ohlcv_probe_report:aware_utc  src/research/ohlcv_probe_report.py:47  `def aware_utc(ts: datetime) -> datetime:`
TRIVIAL (omitted, <= 4 lines): score_bar, c9_flag_bid, _write_json

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.ohlcv_probe_report.ProbeError, research.ohlcv_probe_report.ProbeSnapshot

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


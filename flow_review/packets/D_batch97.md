EPIC-86 TIER D batch 97 (wave D3): 10 flows, ~822 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0683 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0683 (tier D) - root tools.tv_forensic.htf_bars:HTFAnchor.decisive
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HTFAnchor.decisive -> HTFAnchor.as_dict [i] -> resolve_htf_anchor [i] -> aggregate_engine_bars -> _import_builder
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-080: Engine-vs-TradingView OHLC agreement is exact everywhere except the daily-open bar — 30/30 divergences localize to one slot per trading day,

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.htf_bars:HTFAnchor.decisive  (tools/tv_forensic/htf_bars.py:110-123)
  110|     def decisive(self) -> bool:
  111|         # Same two-part test as engine_data.OffsetResult.decisive, including the
  112|         # D-2 anchor-floor rule: a candidate that keeps only its luckiest few
  113|         # anchors can out-mean the true phase, so the winner must have matched
  114|         # EVERY usable anchor before its mean error is trusted at all.
  115|         if not self.ranked:
  116|             return False
  117|         if self.ranked[0].get("anchors_matched") != self.anchors_usable:
  118|             return False
  119|         if self.error > MATCH_TOLERANCE:
  120|             return False
  121|         if self.runner_up_error is None:
  122|             return True
  123|         return self.runner_up_error >= self.error * DECISIVE_RATIO

### tools.tv_forensic.htf_bars:HTFAnchor.as_dict  (tools/tv_forensic/htf_bars.py:125-138)
  125|     def as_dict(self) -> dict:
  126|         return {
  127|             "resolved_phase_hours": self.phase_hours,
  128|             "match_error": round(self.error, 4),
  129|             "runner_up_phase_hours": self.runner_up_phase,
  130|             "runner_up_error": (
  131|                 round(self.runner_up_error, 4)
  132|                 if self.runner_up_error is not None
  133|                 else None
  134|             ),
  135|             "decisive": self.decisive,
  136|             "anchors_usable": self.anchors_usable,
  137|             "ranked": self.ranked[:5],
  138|         }

### tools.tv_forensic.htf_bars:resolve_htf_anchor  (tools/tv_forensic/htf_bars.py:182-265)
  182| def resolve_htf_anchor(
  183|     engine_bars: dict[datetime, Bar],
  184|     tv_by_epoch: dict[int, dict],
  185|     rule: str,
  186|     step_minutes: int,
  187|     offset_hours: int,
  188| ) -> tuple[HTFAnchor, dict[datetime, Bar]]:
  189|     """Find the grid phase whose aggregated OHLC actually matches TradingView.
  190| 
  191|     Returns the scored anchor and the engine bars aggregated at the winning
  192|     phase. Callers MUST check `.decisive` before trusting the bars — a
  193|     non-decisive result means the grids do not line up and the shot stays
  194|     unreconciled.
  195|     """
  196|     step_hours = max(1, step_minutes // 60)
  197|     scored: list[tuple[float, int, int]] = []
  198|     aggregated: dict[int, dict[datetime, Bar]] = {}
  199|     in_range: dict[int, int] = {}
  200| 
  201|     # The engine corpus spans a month; a shot frames days of it. Only parents
  202|     # that fall inside the captured TradingView window can possibly match, so
  203|     # they are the honest denominator for the anchor floor below — scoring a
  204|     # phase against every month parent would demand matches for bars that were
  205|     # never on screen and no phase could ever be decisive.
  206|     if not tv_by_epoch:
  207|         return (
  208|             HTFAnchor(
  209|                 phase_hours=0, error=float("inf"), runner_up_phase=None,
  210|                 runner_up_error=None, anchors_usable=0, ranked=[],
  211|             ),
  212|             {},
  213|         )
  214|     tv_lo, tv_hi = min(tv_by_epoch), max(tv_by_epoch)
  215| 
  216|     # Phases beyond one step repeat the same grid, so 0..step_hours-1 is exhaustive.
  217|     for phase in range(step_hours):
  218|         parents = aggregate_engine_bars(engine_bars, rule, phase_hours=phase)
  219|         aggregated[phase] = parents
  220| 
  221|         total, matched, framed = 0.0, 0, 0
  222|         for ts, bar in parents.items():
  223|             epoch = to_utc_epoch(ts, offset_hours)
  224|             if not (tv_lo <= epoch <= tv_hi):
  225|                 continue
  226|             framed += 1
  227|             tv = tv_by_epoch.get(epoch)
  228|             if tv is None:
  229|                 continue
  230|             total += _l1(bar.ohlc(), (tv["o"], tv["h"], tv["l"], tv["c"]))
  231|             matched += 1
  232|         in_range[phase] = framed
  233|         if matched:
  234|             scored.append((total / matched, phase, matched))
  235| 
  236|     if not scored:
  237|         return (
  238|             HTFAnchor(
  239|                 phase_hours=0, error=float("inf"), runner_up_phase=None,
  240|                 runner_up_error=None, anchors_usable=max(in_range.values(), default=0),
  241|                 ranked=[],
  242|             ),
  243|             {},
  244|         )
  245| 
  246|     scored.sort(key=lambda row: row[0])
  247|     best_err, best_phase, best_matched = scored[0]
  248|     runner = scored[1] if len(scored) > 1 else None
  249| 
  250|     # The anchor floor compares against the winner's own IN-FRAME parent count:
  251|     # a phase that puts fewer buckets on screen must still have matched all of them.
  252|     anchors_usable = in_range[best_phase]
  253| 
  254|     anchor = HTFAnchor(
  255|         phase_hours=best_phase,
  256|         error=best_err,
  257|         runner_up_phase=runner[1] if runner else None,
  258|         runner_up_error=runner[0] if runner else None,
  259|         anchors_usable=anchors_usable,
  260|         ranked=[
  261|             {"phase_hours": p, "mean_abs_error": round(e, 4), "anchors_matched": n}
  262|             for e, p, n in scored
  263|         ],
  264|     )
  265|     return anchor, aggregated[best_phase]

### tools.tv_forensic.htf_bars:aggregate_engine_bars  (tools/tv_forensic/htf_bars.py:141-179)
  141| def aggregate_engine_bars(
  142|     engine_bars: dict[datetime, Bar], rule: str, phase_hours: int = 0,
  143| ) -> dict[datetime, Bar]:
  144|     """Aggregate M15 engine bars into closed `rule` parents, keyed by broker bucket-start.
  145| 
  146|     All arithmetic is `ParentCandleBuilder`'s — this function only converts
  147|     between `engine_data.Bar` and the engine's `Candle`, and applies the phase
  148|     shift. `phase_hours` shifts the bucketing grid itself (children are really
  149|     regrouped, then the parent timestamp is shifted back), so each phase is a
  150|     genuine alternative grid rather than the same buckets read differently.
  151| 
  152|     NO-LOOKAHEAD is inherited, not re-implemented: `ParentCandleBuilder` only
  153|     ever exposes CLOSED periods, so the final in-progress bucket is absent by
  154|     design — a partial parent is not a parent.
  155|     """
  156|     ParentCandleBuilder, Candle = _import_builder()
  157| 
  158|     builder = ParentCandleBuilder(rule, keep=1)
  159|     shift = timedelta(hours=phase_hours)
  160|     out: dict[datetime, Bar] = {}
  161| 
  162|     for ts in sorted(engine_bars):
  163|         src = engine_bars[ts]
  164|         closed = builder.push(
  165|             Candle(
  166|                 timestamp=ts - shift,
  167|                 open=src.o,
  168|                 high=src.h,
  169|                 low=src.l,
  170|                 close=src.c,
  171|                 volume=src.v,
  172|             )
  173|         )
  174|         if closed:
  175|             p = builder.parent_candle
  176|             stamp = p.timestamp + shift
  177|             out[stamp] = Bar(stamp, p.open, p.high, p.low, p.close, p.volume)
  178| 
  179|     return out

### tools.tv_forensic.htf_bars:_import_builder  (tools/tv_forensic/htf_bars.py:77-95)
   77| def _import_builder():
   78|     """Import `ParentCandleBuilder` + `Candle`, putting `src/` on the path if needed.
   79| 
   80|     Mirrors the bootstrap in `scripts/research/htf_parent_telemetry_extract.py`.
   81|     Deliberately lazy: importing this module must stay free for callers that
   82|     only want `SUPPORTED_INTERVALS`.
   83|     """
   84|     root = Path(__file__).resolve().parents[2]
   85|     src = root / "src"
   86|     if str(src) not in sys.path:
   87|         sys.path.insert(0, str(src))
   88|     try:
   89|         from config_layer.crt_engine_v2 import Candle  # noqa: PLC0415
   90|         from features.parent_candle import ParentCandleBuilder  # noqa: PLC0415
   91|     except Exception as exc:  # noqa: BLE001 — any import failure is the same outcome
   92|         raise SrcUnavailable(
   93|             f"cannot import features.parent_candle from {src}: {exc}"
   94|         ) from exc
   95|     return ParentCandleBuilder, Candle
STUBS (callees outside this flow - signature + first docstring line only)
- features.parent_candle:ParentCandleBuilder.__init__  src/features/parent_candle.py:70  `def __init__(self, rule: str, keep: int = 1, calendar=None):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.ohlc[2], ?.push[6], _l1, config_layer.crt_engine_v2.Candle, to_utc_epoch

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


============================== PACKET D-0684 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0684 (tier D) - root tools.tv_forensic.measure_corpus_clock:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> choose_timeframe -> aggregate -> pick_anchors
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.measure_corpus_clock:main  (tools/tv_forensic/measure_corpus_clock.py:89-194)
   89| def main(argv: list[str] | None = None) -> int:
   90|     p = argparse.ArgumentParser(description="Measure a corpus's UTC offset against TradingView.")
   91|     p.add_argument("--csv", required=True)
   92|     p.add_argument("--symbol", default="OANDA:XAUUSD")
   93|     p.add_argument("--anchor-date", default=None,
   94|                    help="YYYY-MM-DD inside the corpus. Default: 2 days before its last bar.")
   95|     p.add_argument("--anchors", type=int, default=8)
   96|     p.add_argument("--tf", choices=["15","60","240"], default=None,
   97|                    help="Comparison timeframe. Default: auto by how far back the anchor is.")
   98|     p.add_argument("--headed", action="store_true")
   99|     args = p.parse_args(argv)
  100| 
  101|     bars = ed.load_engine_bars(args.csv)
  102|     stamps = sorted(bars)
  103|     print(f"corpus   : {args.csv}")
  104|     print(f"bars     : {len(bars)}  ({stamps[0]} .. {stamps[-1]})")
  105| 
  106|     if args.anchor_date:
  107|         around = datetime.strptime(args.anchor_date, "%Y-%m-%d").replace(hour=12)
  108|     else:
  109|         around = (stamps[-1] - timedelta(days=2)).replace(hour=12, minute=0)
  110| 
  111|     tf = args.tf or choose_timeframe(around)
  112|     step = TF_MINUTES[tf]
  113|     cmp_bars = aggregate(bars, step)
  114|     print(f"timeframe: {tf}m  ({'native' if tf == '15' else 'corpus rolled up from M15'}) "
  115|           f"- chosen so ~5,000 TradingView bars reach {around:%Y-%m-%d}")
  116| 
  117|     anchors = pick_anchors(cmp_bars, around, args.anchors, step)
  118|     if len(anchors) < 2:
  119|         print(f"ERROR: fewer than 2 corpus bars near {around}", file=sys.stderr)
  120|         return 2
  121|     print(f"anchors  : {len(anchors)} bars from {anchors[0]} to {anchors[-1]}")
  122|     print(f"reference: {args.symbol} served in Etc/UTC\n")
  123| 
  124|     lo = int((anchors[0] - PAD).replace(tzinfo=timezone.utc).timestamp())
  125|     hi = int((anchors[-1] + PAD).replace(tzinfo=timezone.utc).timestamp())
  126| 
  127|     with sync_playwright() as pw:
  128|         browser = pw.chromium.launch(headless=not args.headed)
  129|         ctx = browser.new_context(viewport={"width": 1920, "height": 1080},
  130|                                   locale="en-US", timezone_id="UTC", device_scale_factor=1)
  131|         page = ctx.new_page()
  132|         page.set_default_timeout(30000)
  133|         page.goto(CHART.format(symbol=args.symbol), wait_until="domcontentloaded", timeout=90000)
  134|         page.wait_for_timeout(3500)
  135|         ui.dismiss_overlays(page)
  136|         ui.wait_for_chart(page, timeout_ms=60000)
  137|         ui.hide_watchlist(page)
  138| 
  139|         bridge = TVBridge(page)
  140|         if not bridge.available():
  141|             print("ERROR: window.TradingViewApi not exposed", file=sys.stderr)
  142|             return 3
  143| 
  144|         bridge.setup(args.symbol, tf)
  145|         print("loading TradingView history back to the anchor window "
  146|               "(this is the slow part) ...")
  147|         hist = bridge.load_history(lo, max_pulls=400)
  148|         print(f"  loaded {hist['size']} bars back to "
  149|               f"{datetime.fromtimestamp(hist['first'], tz=timezone.utc):%Y-%m-%d %H:%M} UTC "
  150|               f"in {hist['pulls']} pulls")
  151|         bridge.frame(lo, hi)
  152|         snap = bridge.snapshot()
  153|         browser.close()
  154| 
  155|     result = ed.resolve_offset(cmp_bars, snap.bars_by_epoch, anchors)
  156|     print()
  157|     print(f"RESOLVED OFFSET : UTC{result.hours:+d}")
  158|     print(f"  mean |err|    : {result.error:.4f}  over {len(result.anchors)} anchors")
  159|     # D-2 (semantic + screenshot layer review, 2026-08-16): runner_up_hours/error
  160|     # are None with only one scored candidate; `:+d`/`:.4f` on None raised
  161|     # TypeError here instead of printing the (accurate) "no runner-up" state.
  162|     if result.runner_up_hours is not None:
  163|         print(f"  runner-up     : UTC{result.runner_up_hours:+d} @ {result.runner_up_error:.4f}")
  164|     else:
  165|         print("  runner-up     : none (only one candidate offset produced any match)")
  166|     print(f"  decisive      : {result.decisive}  "
  167|           f"(needs winner to beat runner-up {ed.DECISIVE_RATIO}x and err <= {ed.MATCH_TOLERANCE})")
  168|     print()
  169|     print("  ranked candidates:")
  170|     for row in result.ranked[:5]:
  171|         print(f"    UTC{row['offset_hours']:+3d}  mean|err| {row['mean_abs_error']:10.4f}  "
  172|               f"anchors {row['anchors_matched']}")
  173|     print()
  174|     print("EVIDENCE ONLY. This wrote nothing. A human declares the clock:")
  175|     print(f"  python scripts/governance/review_ohlcv_clocks.py --review {args.csv} \\")
  176|     print('      --timezone <UTC|MT5_SERVER_NY_DST|IANA zone> --reviewed-by "<you>"')
  177|     print()
  178|     print("NOTE: a single anchor window measures the offset AT THAT DATE only. It cannot")
  179|     print("distinguish a fixed offset from a DST-tracking one — that needs a second window")
  180|     print("in the opposite season, or the standing F-066 finding.")
  181| 
  182|     Path("results").mkdir(exist_ok=True)
  183|     out = Path("results") / "corpus_clock_evidence.json"
  184|     prior = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
  185|     prior[f"{args.csv}@{anchors[0]:%Y-%m-%d}"] = {
  186|         "corpus": args.csv,
  187|         "reference": args.symbol,
  188|         "anchor_window": [str(anchors[0]), str(anchors[-1])],
  189|         "measured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  190|         **result.as_dict(),
  191|     }
  192|     out.write_text(json.dumps(prior, indent=2), encoding="utf-8")
  193|     print(f"\nappended evidence -> {out}")
  194|     return 0

### tools.tv_forensic.measure_corpus_clock:choose_timeframe  (tools/tv_forensic/measure_corpus_clock.py:43-48)
   43| def choose_timeframe(anchor: datetime) -> str:
   44|     age_days = (datetime.utcnow() - anchor).days
   45|     for tf in ("15", "60", "240"):
   46|         if age_days <= TF_REACH_DAYS[tf]:
   47|             return tf
   48|     return "240"

### tools.tv_forensic.measure_corpus_clock:aggregate  (tools/tv_forensic/measure_corpus_clock.py:51-74)
   51| def aggregate(bars: dict, minutes: int) -> dict:
   52|     """Roll M15 bars up to `minutes` buckets: first open, max high, min low, last close.
   53| 
   54|     Bucketing is done on the corpus's own clock. Since a broker offset is a whole
   55|     number of hours, a broker-local hour bucket maps exactly onto a UTC hour bucket,
   56|     so the comparison stays valid without knowing the offset first.
   57|     """
   58|     if minutes == 15:
   59|         return bars
   60|     buckets: dict[datetime, list] = {}
   61|     for ts in sorted(bars):
   62|         b = bars[ts]
   63|         key = ts.replace(minute=(ts.minute // minutes) * minutes if minutes < 60 else 0)
   64|         if minutes >= 60:
   65|             key = ts.replace(minute=0, hour=(ts.hour // (minutes // 60)) * (minutes // 60))
   66|         buckets.setdefault(key, []).append(b)
   67|     out = {}
   68|     for key, group in buckets.items():
   69|         out[key] = ed.Bar(
   70|             key, group[0].o, max(g.h for g in group),
   71|             min(g.l for g in group), group[-1].c,
   72|             sum(g.v for g in group),
   73|         )
   74|     return out

### tools.tv_forensic.measure_corpus_clock:pick_anchors  (tools/tv_forensic/measure_corpus_clock.py:77-86)
   77| def pick_anchors(bars: dict, around: datetime, count: int, step_min: int) -> list[datetime]:
   78|     """Consecutive bars near `around`, skipping any the corpus does not have."""
   79|     out, cursor = [], around
   80|     for _ in range(count * 60):
   81|         if len(out) >= count:
   82|             break
   83|         if cursor in bars:
   84|             out.append(cursor)
   85|         cursor += timedelta(minutes=step_min)
   86|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- tools.tv_forensic.tv_bridge:TVBridge.wait_for_chart  tools/tv_forensic/tv_bridge.py:181  `def wait_for_chart(self, timeout_ms: int = 60000) -> None:`
- tools.tv_forensic.tv_bridge:TVBridge.available  tools/tv_forensic/tv_bridge.py:185  `def available(self) -> bool:`
- tools.tv_forensic.tv_bridge:TVBridge.setup  tools/tv_forensic/tv_bridge.py:188  `def setup(self, symbol: str, resolution: str, timezone: str = "Etc/UTC") -> dict:`
- tools.tv_forensic.tv_bridge:TVBridge.load_history  tools/tv_forensic/tv_bridge.py:195  `def load_history(self, target_epoch: int, max_pulls: int = 30) -> dict:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], ?.frame[2], ?.snapshot[3]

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


============================== PACKET D-0685 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0685 (tier D) - root tools.tv_forensic.tv_bridge:Snapshot.bars_by_epoch
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Snapshot.bars_by_epoch -> Snapshot.y_of [i] -> TVBridge.__init__ [i] -> TVBridge.frame [i] -> TVBridge.snapshot [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.tv_bridge:Snapshot.y_of  (tools/tv_forensic/tv_bridge.py:165-172)
  165|     def y_of(self, price: float) -> float:
  166|         """Linear price -> page-pixel y, from the chart's own calibration points."""
  167|         (p1, y1), (p2, y2) = (
  168|             (c["price"], c["y"]) for c in self.price_calibration
  169|         )
  170|         if p2 == p1:
  171|             raise ValueError("degenerate price calibration")
  172|         return y1 + (price - p1) * (y2 - y1) / (p2 - p1)
TRIVIAL (omitted, <= 4 lines): Snapshot.bars_by_epoch, TVBridge.__init__, TVBridge.frame, TVBridge.snapshot

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10]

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


============================== PACKET D-0687 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0687 (tier D) - root tools.tv_forensic.ui_fallback:dismiss_overlays
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): dismiss_overlays -> hide_watchlist [i] -> set_symbol [i] -> set_interval [i] -> current_interval_label
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.ui_fallback:dismiss_overlays  (tools/tv_forensic/ui_fallback.py:50-71)
   50| def dismiss_overlays(page: Page) -> None:
   51|     selectors = [
   52|         "#onetrust-accept-btn-handler",
   53|         'button:has-text("Accept all")',
   54|         'button:has-text("Accept All")',
   55|         'button:has-text("I agree")',
   56|         'button:has-text("Got it")',
   57|         'button:has-text("Maybe later")',
   58|         'button:has-text("Not now")',
   59|         'button:has-text("No thanks")',
   60|         '[data-name="close"]',
   61|         'button[aria-label="Close"]',
   62|         'button[aria-label="Close all"]',
   63|     ]
   64|     for sel in selectors:
   65|         try:
   66|             loc = page.locator(sel).first
   67|             if loc.count() and loc.is_visible(timeout=400):
   68|                 loc.click(timeout=800)
   69|                 page.wait_for_timeout(200)
   70|         except Exception:
   71|             pass

### tools.tv_forensic.ui_fallback:hide_watchlist  (tools/tv_forensic/ui_fallback.py:74-81)
   74| def hide_watchlist(page: Page) -> None:
   75|     wrap = page.locator('[data-name="widgetbar-wrap"]')
   76|     try:
   77|         if wrap.count() and wrap.first.is_visible(timeout=1500):
   78|             page.locator('[data-name="base"]').first.click(timeout=2000)
   79|             page.wait_for_timeout(500)
   80|     except Exception:
   81|         pass

### tools.tv_forensic.ui_fallback:set_symbol  (tools/tv_forensic/ui_fallback.py:130-146)
  130| def set_symbol(page: Page, symbol: str) -> None:
  131|     btn = page.locator("#header-toolbar-symbol-search")
  132|     current = (btn.inner_text(timeout=4000) or "").strip().upper()
  133|     wanted = symbol.split(":")[-1].upper()
  134|     if current == wanted:
  135|         return
  136|     btn.click()
  137|     page.wait_for_timeout(400)
  138|     search = page.locator('input[placeholder*="Search"], input[data-role="search"]')
  139|     if search.count():
  140|         fill_react_input(search.first, symbol)
  141|     else:
  142|         page.keyboard.type(symbol, delay=40)
  143|     page.wait_for_timeout(600)
  144|     page.keyboard.press("Enter")
  145|     page.wait_for_timeout(1500)
  146|     wait_for_chart(page)

### tools.tv_forensic.ui_fallback:set_interval  (tools/tv_forensic/ui_fallback.py:171-190)
  171| def set_interval(page: Page, interval: str) -> None:
  172|     interval = str(interval)
  173|     if current_interval_label(page) == interval:
  174|         return
  175|     opened = False
  176|     for _code, (aria, _text) in HEADER_INTERVAL_ALIASES.items():
  177|         loc = page.locator(f'button[aria-label="{aria}"]')
  178|         try:
  179|             if loc.count() and loc.last.is_visible(timeout=400):
  180|                 loc.last.click(timeout=3000)
  181|                 opened = True
  182|                 break
  183|         except Exception:
  184|             continue
  185|     if not opened:
  186|         page.locator('button[aria-label="Change interval"]').first.click(timeout=4000)
  187|     page.wait_for_timeout(400)
  188|     page.get_by_text(INTERVAL_MENU_LABEL[interval], exact=True).first.click(timeout=4000)
  189|     page.wait_for_timeout(1500)
  190|     wait_for_chart(page)

### tools.tv_forensic.ui_fallback:current_interval_label  (tools/tv_forensic/ui_fallback.py:149-168)
  149| def current_interval_label(page: Page) -> str:
  150|     for code, (aria, _text) in HEADER_INTERVAL_ALIASES.items():
  151|         loc = page.locator(f'button[aria-label="{aria}"]')
  152|         try:
  153|             if loc.count() and loc.last.is_visible(timeout=300):
  154|                 return code
  155|         except Exception:
  156|             continue
  157|     change = page.locator('button[aria-label="Change interval"]')
  158|     try:
  159|         if change.count():
  160|             raw = (change.first.inner_text(timeout=800) or "").strip()
  161|             mapping = {
  162|                 "15": "15", "5": "5", "1": "1", "30": "30",
  163|                 "1h": "60", "2h": "120", "4h": "240", "D": "D", "W": "W",
  164|             }
  165|             return mapping.get(raw, raw)
  166|     except Exception:
  167|         pass
  168|     return ""
STUBS (callees outside this flow - signature + first docstring line only)
- tools.tv_forensic.ui_fallback:fill_react_input  tools/tv_forensic/ui_fallback.py:105  `def fill_react_input(locator, value: str) -> None:`
- tools.tv_forensic.ui_fallback:wait_for_chart  tools/tv_forensic/ui_fallback.py:84  `def wait_for_chart(page: Page, timeout_ms: int = 30000) -> None:`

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


============================== PACKET D-0688 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0688 (tier D) - root tools.tv_forensic.ui_fallback:set_custom_range
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): set_custom_range -> parse_dt -> fill_react_input -> dismiss_time_listbox -> wait_for_chart
- Called from: tools.tv_forensic.ui_fallback:set_interval, tools.tv_forensic.ui_fallback:set_symbol

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.ui_fallback:set_custom_range  (tools/tv_forensic/ui_fallback.py:193-226)
  193| def set_custom_range(page: Page, start: str, end: str) -> None:
  194|     """Frame a window through Go to -> Custom range. Times must already be UTC."""
  195|     start_date, start_time = parse_dt(start)
  196|     end_date, end_time = parse_dt(end)
  197|     page.locator('[data-name="go-to-date"]').first.click(timeout=5000)
  198|     page.wait_for_selector('[data-name="go-to-date-dialog"]', timeout=8000)
  199|     dialog = page.locator('[data-name="go-to-date-dialog"]')
  200|     dialog.locator("#CustomRange").click(timeout=4000)
  201|     page.wait_for_timeout(300)
  202| 
  203|     fill_react_input(dialog.locator('input[name="start-date-range"]'), start_date)
  204|     fill_react_input(dialog.locator('input[name="end-date-range"]'), end_date)
  205| 
  206|     all_inputs = dialog.locator("input")
  207|     times = []
  208|     for i in range(all_inputs.count()):
  209|         el = all_inputs.nth(i)
  210|         if (el.get_attribute("name") or "") in {"start-date-range", "end-date-range"}:
  211|             continue
  212|         times.append(el)
  213|     if len(times) < 2:
  214|         raise RuntimeError("Could not find Custom range time inputs")
  215|     fill_react_input(times[0], start_time)
  216|     fill_react_input(times[1], end_time)
  217| 
  218|     dialog.locator('[data-name="submit-button"]').click(timeout=4000)
  219|     page.wait_for_timeout(3500)
  220|     wait_for_chart(page)
  221|     try:
  222|         page.locator('[data-name="go-to-date-dialog"]').wait_for(state="hidden", timeout=4000)
  223|     except Exception:
  224|         page.keyboard.press("Escape")
  225|         page.wait_for_timeout(400)
  226|     page.wait_for_timeout(1500)

### tools.tv_forensic.ui_fallback:parse_dt  (tools/tv_forensic/ui_fallback.py:42-47)
   42| def parse_dt(text: str) -> tuple[str, str]:
   43|     text = text.strip().replace("T", " ")
   44|     if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
   45|         return text, "00:00"
   46|     dt = datetime.strptime(text, "%Y-%m-%d %H:%M")
   47|     return dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M")

### tools.tv_forensic.ui_fallback:fill_react_input  (tools/tv_forensic/ui_fallback.py:105-127)
  105| def fill_react_input(locator, value: str) -> None:
  106|     page = locator.page
  107|     locator.click(timeout=4000, force=True)
  108|     locator.fill("")
  109|     locator.fill(value)
  110|     try:
  111|         current = locator.input_value(timeout=1000)
  112|         if current != value:
  113|             raise ValueError(current)
  114|     except Exception:
  115|         locator.click(force=True)
  116|         locator.press("Control+A")
  117|         locator.press("Backspace")
  118|         locator.type(value, delay=30)
  119|     option = page.locator(f"#desktop_time_input_item_{value}")
  120|     try:
  121|         if option.count() and option.first.is_visible(timeout=400):
  122|             option.first.click(timeout=800)
  123|             page.wait_for_timeout(150)
  124|             return
  125|     except Exception:
  126|         pass
  127|     dismiss_time_listbox(page)

### tools.tv_forensic.ui_fallback:dismiss_time_listbox  (tools/tv_forensic/ui_fallback.py:89-102)
   89| def dismiss_time_listbox(page: Page) -> None:
   90|     try:
   91|         option = page.locator('[role="option"][aria-selected="true"]').first
   92|         if option.count() and option.is_visible(timeout=200):
   93|             option.click(timeout=500)
   94|             return
   95|     except Exception:
   96|         pass
   97|     try:
   98|         page.locator('[data-name="go-to-date-dialog"]').locator("text=Go to").first.click(
   99|             timeout=500
  100|         )
  101|     except Exception:
  102|         pass
STUBS (callees outside this flow - signature + first docstring line only)
- agent.tool_planner:ArgFiller.fill  src/agent/tool_planner.py:64  `def fill(`  - Returns {"args": dict, "clarify": str | None}.
TRIVIAL (omitted, <= 4 lines): wait_for_chart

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


============================== PACKET D-0689 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0689 (tier D) - root tools.xau_chart.amd_state:run
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.xau_chart] (authority: F-118, F-120)
  - Chart tooling is a read-only presentation of corpus bars with the declared clock identity (F-120); candle-pattern markers use the registered FM-103..119 observations, not a local re-derivation (F-118, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run -> _pivots -> _ref
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.xau_chart.amd_state:run  (tools/xau_chart/amd_state.py:71-205)
   71| def run(df: pd.DataFrame) -> tuple[list, list, list]:
   72|     """df needs open/high/low/close and `utc` (naive UTC). Positional index.
   73| 
   74|     Returns (state_per_bar, first_trigger_per_day, day_info). first_trigger kinds:
   75|     A | B | UNRESOLVED | AMBIGUOUS | NO_P0 | NO_ATR.
   76|     """
   77|     hi, lo, op, cl = (df[c].to_numpy() for c in ("high", "low", "open", "close"))
   78|     uday = df["utc"].dt.date.to_numpy()
   79|     uhour = df["utc"].dt.hour.to_numpy()
   80|     umin = df["utc"].dt.minute.to_numpy()
   81|     piv_hi, piv_lo = _pivots(hi, lo)
   82|     states = [None] * len(df)
   83|     triggers, info = [], []
   84|     groups = pd.Series(range(len(df))).groupby(uday).apply(list)
   85|     full = []          # completed full days: (idx, high, low, close)
   86|     trs = []           # their true ranges (first one has no prev close -> H-L)
   87|     for day, idx in groups.items():
   88|         if not (uhour[idx[0]] == 0 and umin[idx[0]] == 0):
   89|             triggers.append({"day": str(day), "kind": "NO_P0", "t": None, "dir": 0})
   90|             continue
   91|         dh, dl, dc = hi[idx].max(), lo[idx].min(), cl[idx[-1]]
   92|         if full:
   93|             pc = full[-1][3]
   94|             tr_today = max(dh - dl, abs(dh - pc), abs(dl - pc))
   95|         else:
   96|             tr_today = dh - dl
   97|         if len(trs) < ATR_DAYS:
   98|             triggers.append({"day": str(day), "kind": "NO_ATR", "t": None, "dir": 0})
   99|             full.append((idx, dh, dl, dc)); trs.append(tr_today)
  100|             continue
  101|         D1 = float(np.mean(trs[-ATR_DAYS:]))
  102|         PDH, PDL = full[-1][1], full[-1][2]
  103|         full.append((idx, dh, dl, dc)); trs.append(tr_today)
  104|         d, t2 = D_MULT * D1, T2_MULT * D1
  105|         P0 = op[idx[0]]
  106|         asia = [i for i in idx if uhour[i] < 6]
  107|         AH, AL = (hi[asia].max(), lo[asia].min()) if asia else (None, None)
  108|         st, dr, anchor = ACC, 0, None
  109|         runL = runH = None
  110|         first = None
  111|         events = []
  112|         # pools: side +1 = above (PDH/AsiaH), -1 = below (PDL/AsiaL). Eligible only if P0 starts inside.
  113|         pools = [{"name": "PDH", "side": 1, "lvl": PDH, "from": 0}, {"name": "PDL", "side": -1, "lvl": PDL, "from": 0}]
  114|         if AH is not None:
  115|             pools += [{"name": "AsiaH", "side": 1, "lvl": AH, "from": ASIA_END_HOUR},
  116|                       {"name": "AsiaL", "side": -1, "lvl": AL, "from": ASIA_END_HOUR}]
  117|         pools = [p for p in pools if (P0 < p["lvl"] if p["side"] == 1 else P0 > p["lvl"])]
  118|         for p in pools:
  119|             p["probe"] = None   # {"k", "ext": most extreme price, "n": bars in probe, "run"/"maxrun": closes beyond}
  120|         swept = {1: False, -1: False}   # any eligible pool on that side breached today
  121|         for t in idx:
  122|             runL = lo[t] if runL is None else min(runL, lo[t])
  123|             runH = hi[t] if runH is None else max(runH, hi[t])
  124|             if st == ACC:
  125|                 mins = uhour[t] * 60 + umin[t]
  126|                 manip_ok = mins <= MANIP_CUTOFF_MIN
  127|                 manip, accept = [], []
  128|                 for p in pools:
  129|                     if uhour[t] < p["from"]:
  130|                         continue
  131|                     breached = lo[t] < p["lvl"] if p["side"] == -1 else hi[t] > p["lvl"]
  132|                     if breached:
  133|                         swept[p["side"]] = True
  134|                     if p["probe"] is None and breached:
  135|                         p["probe"] = {"k": t, "ext": lo[t] if p["side"] == -1 else hi[t], "n": 0, "run": 0, "maxrun": 0}
  136|                     pr = p["probe"]
  137|                     if pr is None:
  138|                         continue
  139|                     pr["n"] += 1
  140|                     pr["ext"] = min(pr["ext"], lo[t]) if p["side"] == -1 else max(pr["ext"], hi[t])
  141|                     inside = cl[t] > p["lvl"] if p["side"] == -1 else cl[t] < p["lvl"]
  142|                     if inside:
  143|                         depth = abs(p["lvl"] - pr["ext"])
  144|                         if depth >= d and manip_ok:
  145|                             manip.append(-p["side"])          # sweep below + reclaim -> bullish
  146|                         p["probe"] = None                      # shallow / late reclaim just clears it
  147|                     else:
  148|                         pr["run"] += 1
  149|                         pr["maxrun"] = max(pr["maxrun"], pr["run"])
  150|                         if pr["n"] >= PROBE_BARS and pr["maxrun"] >= ACCEPT_CLOSES:
  151|                             accept.append(p["side"])          # no reclaim within the window -> acceptance
  152|                             p["probe"] = None
  153|                 if len(set(manip)) > 1 or (manip and accept and set(manip) != set(accept)):
  154|                     first = first or {"day": str(day), "kind": "AMBIGUOUS", "t": t, "dir": 0}
  155|                     states[t] = st
  156|                     break
  157|                 pending = any(p["probe"] is not None for p in pools)
  158|                 if manip:
  159|                     st, dr = MANIP, manip[0]
  160|                     seg = idx[: idx.index(t) + 1]
  161|                     anchor = int(seg[int(np.argmin(lo[seg]))]) if dr == 1 else int(seg[int(np.argmax(hi[seg]))])
  162|                     events.append(("MANIP", t, dr))
  163|                 elif uhour[t] >= T2_FROM_HOUR and accept:
  164|                     st, dr = DIRECT, accept[0]; why = "acceptance"
  165|                 elif uhour[t] >= T2_FROM_HOUR and not pending and P0 - runL >= t2 and not swept[1]:
  166|                     st, dr = DIRECT, -1; why = "displacement"                      # macro displacement down, no pool above swept
  167|                 elif uhour[t] >= T2_FROM_HOUR and not pending and runH - P0 >= t2 and not swept[-1]:
  168|                     st, dr = DIRECT, 1; why = "displacement"
  169|                 if st == DIRECT:
  170|                     first = first or {"day": str(day), "kind": "B", "t": t, "dir": dr, "why": why}
  171|                     events.append(("TYPE2", t, dr))
  172|                 states[t] = st
  173|                 continue
  174|             if st == DIRECT:
  175|                 states[t] = st
  176|                 continue
  177|             if dr == 1:
  178|                 if lo[t] < lo[anchor]:
  179|                     if st != MANIP:
  180|                         events.append(("RESET", t, dr))
  181|                     st, anchor = MANIP, t
  182|                 ref = _ref(piv_hi, hi, anchor, t)
  183|                 if st == MANIP and ref is not None and cl[t] > ref:
  184|                     st = EARLY; events.append(("EARLY", t, dr))
  185|                 if st == EARLY and cl[t] > P0:
  186|                     st = CONF; events.append(("CONF", t, dr))
  187|                     first = first or {"day": str(day), "kind": "A", "t": t, "dir": dr}
  188|             else:
  189|                 if hi[t] > hi[anchor]:
  190|                     if st != MANIP:
  191|                         events.append(("RESET", t, dr))
  192|                     st, anchor = MANIP, t
  193|                 ref = _ref(piv_lo, lo, anchor, t)
  194|                 if st == MANIP and ref is not None and cl[t] < ref:
  195|                     st = EARLY; events.append(("EARLY", t, dr))
  196|                 if st == EARLY and cl[t] < P0:
  197|                     st = CONF; events.append(("CONF", t, dr))
  198|                     first = first or {"day": str(day), "kind": "A", "t": t, "dir": dr}
  199|             states[t] = st
  200|         triggers.append(first or {"day": str(day), "kind": "UNRESOLVED", "t": None, "dir": 0})
  201|         info.append({"day": str(day), "start": idx[0], "end": idx[-1], "P0": P0, "PDH": PDH, "PDL": PDL,
  202|                      "D1_ATR": D1, "d": d, "t2": t2,
  203|                      "asia_end": asia[-1] if asia else None, "AH": AH, "AL": AL, "events": events,
  204|                      "anchor": anchor})
  205|     return states, triggers, info

### tools.xau_chart.amd_state:_ref  (tools/xau_chart/amd_state.py:61-68)
   61| def _ref(pivots, arr, anchor, t):
   62|     k = bisect.bisect_left(pivots, min(anchor, t - 1)) - 1
   63|     while k >= 0:
   64|         p = pivots[k]
   65|         if p < anchor and p + 2 <= t:
   66|             return arr[p]
   67|         k -= 1
   68|     return None
TRIVIAL (omitted, <= 4 lines): _pivots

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


============================== PACKET D-0690 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0690 (tier D) - root tools.xau_chart.smc_zone_prices:zone_prices
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.xau_chart] (authority: F-118, F-120)
  - Chart tooling is a read-only presentation of corpus bars with the declared clock identity (F-120); candle-pattern markers use the registered FM-103..119 observations, not a local re-derivation (F-118, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): zone_prices -> _rejection_blocks -> parity [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.xau_chart.smc_zone_prices:zone_prices  (tools/xau_chart/smc_zone_prices.py:53-70)
   53| def zone_prices(raw: pd.DataFrame) -> list[dict]:
   54|     """One dict per raw row: {kind: (low, high, bullish, formed_index) or None, 'rb_bear', 'rb_bull'}."""
   55|     cfg = get_prod_section("feature_pipeline")
   56|     k = resolve_swing_window(cfg)
   57|     max_window = int(cfg["smc_max_window"])
   58|     out, window = [], []
   59|     for i, r in enumerate(raw.itertuples(index=False)):
   60|         window.append(Candle(timestamp=pd.Timestamp(r.timestamp).to_pydatetime(), open=float(r.open),
   61|                              high=float(r.high), low=float(r.low), close=float(r.close), volume=0.0, index=i))
   62|         if len(window) > max_window:
   63|             window = window[-max_window:]
   64|         ev = _find_break_events(window, k)
   65|         zs = {"ob": find_active_order_block(window, k, ev), "fvg": find_active_fvg(window),
   66|               "brk": find_active_breaker(window, k, ev), "mit": find_active_mitigation_block(window, k, ev)}
   67|         rec = {kk: (None if z is None else (z.low, z.high, z.bullish, z.formed_at_index)) for kk, z in zs.items()}
   68|         rec["rb_bear"], rec["rb_bull"] = _rejection_blocks(window, k)
   69|         out.append(rec)
   70|     return out, k, max_window

### tools.xau_chart.smc_zone_prices:_rejection_blocks  (tools/xau_chart/smc_zone_prices.py:32-50)
   32| def _rejection_blocks(window: list, k: int) -> tuple:
   33|     """(bearish RB above, bullish RB below) as (low, high, formed_index) or None each."""
   34|     n = len(window)
   35|     bear = bull = None
   36|     for j in range(n - 1 - k, k - 1, -1):
   37|         seg = window[j - k:j + k + 1]
   38|         c = window[j]
   39|         later = window[j + k + 1:]
   40|         if bear is None and c.high == max(b.high for b in seg):
   41|             lo = max(c.open, c.close)
   42|             if c.high > lo and not any(b.close > c.high or b.high >= lo for b in later):
   43|                 bear = (lo, c.high, c.index)
   44|         if bull is None and c.low == min(b.low for b in seg):
   45|             hi = min(c.open, c.close)
   46|             if hi > c.low and not any(b.close < c.low or b.low <= hi for b in later):
   47|                 bull = (c.low, hi, c.index)
   48|         if bear is not None and bull is not None:
   49|             break
   50|     return bear, bull

### tools.xau_chart.smc_zone_prices:parity  (tools/xau_chart/smc_zone_prices.py:73-85)
   73| def parity(rec: dict, close: float, atr_abs: float) -> dict:
   74|     """Rebuild the pipeline's distance value from the recorded zone (near edge = top of a
   75|     bullish zone, bottom of a bearish one) so the prices can be checked against the feature."""
   76|     res = {}
   77|     for kk in KINDS:
   78|         z = rec[kk]
   79|         if z is None or not (atr_abs > 0) or math.isnan(atr_abs):
   80|             res[kk] = 0.0
   81|         elif z[2]:
   82|             res[kk] = signed_atr_distance(close, z[1], atr_abs, favorable_sign=1)
   83|         else:
   84|             res[kk] = signed_atr_distance(close, z[0], atr_abs, favorable_sign=-1)
   85|     return res
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:resolve_swing_window  src/features/feature_pipeline.py:250  `def resolve_swing_window(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the swing half-window `k` (PHASE B, 2026-07-19).
- features.smc.order_block:_find_break_events  src/features/smc/order_block.py:40  `def _find_break_events(bars: "Sequence[Candle]", k: int) -> list[tuple[int, bool]]:`  - All (position, bullish) structural-break events in `bars`, oldest-first. A break at
- features.smc.order_block:find_active_order_block  src/features/smc/order_block.py:55  `def find_active_order_block(`  - The most recent UNMITIGATED order block as of `window[-1]`. Pure; only inspects
- features.smc.fvg:find_active_fvg  src/features/smc/fvg.py:40  `def find_active_fvg(window: "Sequence[Candle]") -> Optional[Zone]:`  - The most recent UNFILLED FVG as of `window[-1]`. Pure; only inspects `window`.
- features.smc.breaker:find_active_breaker  src/features/smc/breaker.py:25  `def find_active_breaker(`  - The most recent un-retested breaker as of `window[-1]`. A breaker exists once an OB's
- features.smc.mitigation:find_active_mitigation_block  src/features/smc/mitigation.py:25  `def find_active_mitigation_block(`  - The body-only inner zone of the most recent OB origin whose OUTER zone has already been
- features.smc._geometry:signed_atr_distance  src/features/smc/_geometry.py:104  `def signed_atr_distance(close: float, zone_edge: float, atr: float, *, favorable_sign: int) -> float:`  - ATR-normalized, tanh-bounded signed distance from `close` to `zone_edge`.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.crt_engine_v2.Candle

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


============================== PACKET D-0691 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0691 (tier D) - root tools.xau_chart.xau_10d_features:oracle_chain
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.xau_chart] (authority: F-118, F-120)
  - Chart tooling is a read-only presentation of corpus bars with the declared clock identity (F-120); candle-pattern markers use the registered FM-103..119 observations, not a local re-derivation (F-118, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): oracle_chain
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.xau_chart.xau_10d_features:oracle_chain  (tools/xau_chart/xau_10d_features.py:112-142)
  112| def oracle_chain(direction: str) -> tuple[list, int]:
  113|     trades, skipped, i, n = [], 0, 0, len(m15)
  114|     while i < n - 1:
  115|         entry = m15[i][4]
  116|         fut = m15[i + 1:]
  117|         if direction == "long":
  118|             best = max(x[2] for x in fut)
  119|             j = next(k for k, x in enumerate(fut) if x[2] == best)
  120|             worst = min(x[3] for x in fut[: j + 1])
  121|             tp, sl = best, min(entry, worst) - TICK
  122|         else:
  123|             best = min(x[3] for x in fut)
  124|             j = next(k for k, x in enumerate(fut) if x[3] == best)
  125|             worst = max(x[2] for x in fut[: j + 1])
  126|             tp, sl = best, max(entry, worst) + TICK
  127|         reward, risk = abs(tp - entry), abs(entry - sl)
  128|         net = reward - COST_TP
  129|         if net <= 0:
  130|             skipped += 1
  131|             i += 1
  132|             continue
  133|         jb = i + 1 + j
  134|         trades.append({
  135|             "dir": direction, "entry_t": m15[i][0], "exit_t": m15[jb][0], "entry": entry,
  136|             "sl": round(sl, 2), "tp": tp, "risk": round(risk, 2), "reward": round(reward, 2),
  137|             "R": round(reward / risk, 2), "bars": jb - i, "cost": round(COST_TP, 3),
  138|             "net_oz": round(net, 2), "net_lot": round(net * 100, 2), "skipped_before": skipped,
  139|         })
  140|         skipped = 0
  141|         i = jb
  142|     return trades, skipped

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


============================== PACKET D-0692 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0692 (tier D) - root tools.xau_chart.zone_edge:trade_r
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.xau_chart] (authority: F-118, F-120)
  - Chart tooling is a read-only presentation of corpus bars with the declared clock identity (F-120); candle-pattern markers use the registered FM-103..119 observations, not a local re-derivation (F-118, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): trade_r -> stats [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.xau_chart.zone_edge:trade_r  (tools/xau_chart/zone_edge.py:45-54)
   45| def trade_r(i, sgn):
   46|     """Gross R of one trade: +TGT on target, -STOP on stop (same bar = stop), else the close of the
   47|     last bar in the horizon marked to market (a timeout is NOT a full loss)."""
   48|     a, e = atr_abs[i], c[i]
   49|     for j in range(i + 1, i + ZS.H + 1):
   50|         if (lo_[j] <= e - ZS.STOP * a) if sgn > 0 else (hi_[j] >= e + ZS.STOP * a):
   51|             return -ZS.STOP / ZS.STOP
   52|         if (hi_[j] >= e + ZS.TGT * a) if sgn > 0 else (lo_[j] <= e - ZS.TGT * a):
   53|             return ZS.TGT / ZS.STOP
   54|     return sgn * (c[i + ZS.H] - e) / (ZS.STOP * a)

### tools.xau_chart.zone_edge:stats  (tools/xau_chart/zone_edge.py:70-77)
   70| def stats(mask, win):
   71|     side = "long" if win is lw else "short"
   72|     m = mask & ~np.isnan(win) & ~np.isnan(RS[side])
   73|     if m.sum() == 0:
   74|         return None
   75|     gross = RS[side][m]
   76|     net = gross - cost_r[m]
   77|     return {"n": int(m.sum()), "win": float(win[m].mean()), "R": float(np.nanmean(net)), "R_gross": float(np.nanmean(gross))}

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


============================== PACKET D-0693 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0693 (tier D) - root tools.xau_chart.zone_study:study
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.xau_chart] (authority: F-118, F-120)
  - Chart tooling is a read-only presentation of corpus bars with the declared clock identity (F-120); candle-pattern markers use the registered FM-103..119 observations, not a local re-derivation (F-118, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): study -> win_labels -> runs -> auc
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.xau_chart.zone_study:study  (tools/xau_chart/zone_study.py:76-122)
   76| def study(df: pd.DataFrame, feats: list[str]) -> dict:
   77|     """df: timestamp, open, high, low, close, atr (close-relative) + feature columns, chronological."""
   78|     o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
   79|     atr_abs = df["atr"].to_numpy(float) * c
   80|     lw, sw = win_labels(o, h, l, c, atr_abs)
   81|     n = len(df)
   82|     half = n // 2
   83|     res = {"params": {"stop_atr": STOP, "target_atr": TGT, "horizon_bars": H, "min_run": MIN_RUN, "cost": COST},
   84|            "bars": n, "labelled": int((~np.isnan(lw)).sum()),
   85|            "win_rate": {"long": float(np.nanmean(lw)), "short": float(np.nanmean(sw))}}
   86|     for side, win in (("long", lw), ("short", sw)):
   87|         zs = runs(win)
   88|         inzone = np.zeros(n, bool)
   89|         for s, e in zs:
   90|             inzone[s:e + 1] = True
   91|         base = np.where(~inzone & ~np.isnan(win))[0]
   92|         starts = np.array([s for s, _ in zs], int)
   93|         prof = []
   94|         for f in feats:
   95|             v = df[f].to_numpy(float)
   96|             row = {"feature": f}
   97|             for k in PRE + (0,):
   98|                 idx = starts + k
   99|                 idx = idx[(idx >= 0) & (idx < n)]
  100|                 row[f"s{k:+d}"] = float(np.nanmedian(v[idx])) if len(idx) else None
  101|             ends = np.array([e for _, e in zs], int)
  102|             row["end"] = float(np.nanmedian(v[ends])) if len(ends) else None
  103|             for k in POST:
  104|                 idx = ends + k
  105|                 idx = idx[idx < n]
  106|                 row[f"e+{k}"] = float(np.nanmedian(v[idx])) if len(idx) else None
  107|             row["base"] = float(np.nanmedian(v[base])) if len(base) else None
  108|             row["auc"] = auc(v[starts], v[base])
  109|             row["auc_h1"] = auc(v[starts[starts < half]], v[base[base < half]])
  110|             row["auc_h2"] = auc(v[starts[starts >= half]], v[base[base >= half]])
  111|             a1, a2 = row["auc_h1"], row["auc_h2"]
  112|             row["same_sign"] = (a1 is not None and a2 is not None and (a1 - .5) * (a2 - .5) > 0
  113|                                 and abs(a1 - .5) >= .05 and abs(a2 - .5) >= .05)
  114|             prof.append(row)
  115|         prof.sort(key=lambda r: -abs((r["auc"] if r["auc"] is not None else .5) - .5))
  116|         res[side] = {"zones": [[int(s), int(e)] for s, e in zs], "n_zones": len(zs),
  117|                      "zone_bars": int(inzone.sum()), "base_bars": int(len(base)),
  118|                      "starts_h1": int((starts < half).sum()), "starts_h2": int((starts >= half).sum()),
  119|                      "profile": prof}
  120|     res["labels"] = {"long": [None if np.isnan(x) else int(x) for x in lw],
  121|                      "short": [None if np.isnan(x) else int(x) for x in sw]}
  122|     return res

### tools.xau_chart.zone_study:win_labels  (tools/xau_chart/zone_study.py:25-50)
   25| def win_labels(o, h, l, c, atr_abs):
   26|     n = len(c)
   27|     lw = np.full(n, np.nan)
   28|     sw = np.full(n, np.nan)
   29|     for i in range(n):
   30|         a = atr_abs[i]
   31|         if not (a > 0) or i + H >= n:
   32|             continue
   33|         e = c[i]
   34|         lres = sres = 0.0
   35|         ldone = sdone = False
   36|         for j in range(i + 1, i + H + 1):
   37|             if not ldone:
   38|                 if l[j] <= e - STOP * a:
   39|                     ldone = True
   40|                 elif h[j] >= e + TGT * a:
   41|                     lres, ldone = (1.0 if TGT * a > COST else 0.0), True
   42|             if not sdone:
   43|                 if h[j] >= e + STOP * a:
   44|                     sdone = True
   45|                 elif l[j] <= e - TGT * a:
   46|                     sres, sdone = (1.0 if TGT * a > COST else 0.0), True
   47|             if ldone and sdone:
   48|                 break
   49|         lw[i], sw[i] = lres, sres
   50|     return lw, sw

### tools.xau_chart.zone_study:runs  (tools/xau_chart/zone_study.py:53-64)
   53| def runs(win):
   54|     out, s = [], None
   55|     for i, v in enumerate(win):
   56|         if v == 1.0 and s is None:
   57|             s = i
   58|         if v != 1.0 and s is not None:
   59|             if i - s >= MIN_RUN:
   60|                 out.append((s, i - 1))
   61|             s = None
   62|     if s is not None and len(win) - s >= MIN_RUN:
   63|         out.append((s, len(win) - 1))
   64|     return out

### tools.xau_chart.zone_study:auc  (tools/xau_chart/zone_study.py:67-73)
   67| def auc(pos, neg):
   68|     pos, neg = np.asarray(pos, float), np.asarray(neg, float)
   69|     pos, neg = pos[~np.isnan(pos)], neg[~np.isnan(neg)]
   70|     if len(pos) < 3 or len(neg) < 3:
   71|         return None
   72|     r = pd.Series(np.concatenate([pos, neg])).rank().to_numpy()
   73|     return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.rank[2]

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


EPIC-86 TIER D batch 96 (wave D3): 11 flows, ~1392 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0671 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0671 (tier D) - root tools.tv_forensic.annotate:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): text_w -> dash_h [i] -> build_table [i] -> place_table [i] -> Frame.left [i] -> Frame.right [i] -> Frame.top [i] -> Frame.bottom [i]
- Called from: tools.tv_forensic.annotate:annotate, tools.tv_forensic.annotate:draw_events
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.annotate:build_table  (tools/tv_forensic/annotate.py:187-276)
  187| def build_table(meta: dict, events: list[dict]) -> tuple[list[tuple[str, tuple]], str]:
  188|     clock = meta["clock"]
  189|     win = meta["window"]
  190|     off = clock["offset_hours"]
  191| 
  192|     # D-7 (semantic + screenshot layer review, 2026-08-16): `[11:]` always
  193|     # dropped the date, leaving only time-of-day. On a frame spanning more
  194|     # than one calendar day (h4_jul27_31 spans 5 days, h4_jul15_20 spans a
  195|     # week and contains two entirely separate episodes 5 days apart with
  196|     # repeated event names — see the stagger() note above) two rows with the
  197|     # same event name and the same time-of-day become indistinguishable in
  198|     # the caption, the ONE place a reader could otherwise recover which
  199|     # episode a mark belongs to. Print the date too whenever the frame spans
  200|     # more than a single day.
  201|     multi_day = win["achieved"]["start_utc"][:10] != win["achieved"]["end_utc"][:10]
  202|     ts_w = 16 if multi_day else 6
  203| 
  204|     def _ts(s: str) -> str:
  205|         return s if multi_day else s[11:]
  206| 
  207|     lines: list[tuple[str, tuple]] = []
  208|     lines.append((f"{'BROKER':<{ts_w}} {'UTC':<{ts_w}} {'EVENT':<13} "
  209|                   f"{'ENGINE O/H/L/C':<36} {'TV O/H/L/C':<36}", INK))
  210|     inexact = False
  211|     superseded = False
  212|     for ev in events:
  213|         if not ev["in_frame"]:
  214|             continue
  215|         e, t = ev.get("engine_ohlc"), ev.get("tv_ohlc")
  216|         es = (f"{e['O']:.2f} {e['H']:.2f} {e['L']:.2f} {e['C']:.2f}" if e else "-")
  217|         ts = (f"{t['O']:.2f} {t['H']:.2f} {t['L']:.2f} {t['C']:.2f}" if t else "-")
  218|         if t and not ev.get("exact_bar", True):
  219|             ts = "~ " + ts  # containing candle, not the same bar
  220|             inexact = True
  221|         name = ev["event"]
  222|         if ev.get("status") == "SUPERSEDED":
  223|             name += " *"
  224|             superseded = True
  225|         lines.append(
  226|             (f"{_ts(ev['broker']):<{ts_w}} {_ts(ev['utc']):<{ts_w}} {name:<13} "
  227|              f"{es:<36} {ts:<36}", tuple(ev["color"])),
  228|         )
  229| 
  230|     absent = [e for e in events if not e["in_frame"]]
  231|     if absent:
  232|         lines.append(("", INK))
  233|         for ev in absent:
  234|             lines.append(
  235|                 (f"{_ts(ev['broker']):<{ts_w}} {_ts(ev['utc']):<{ts_w}} {ev['event']:<13} "
  236|                  f"NOT IN FRAME - not drawn", GREY),
  237|             )
  238| 
  239|     lines.append(("", INK))
  240|     lines.append((f"Clock: broker = UTC{off:+d}, resolved by OHLC match "
  241|                   f"(err {clock['match_error']}, runner-up {clock['runner_up_error']}).", GREY))
  242|     lines.append((f"Frame: {win['achieved']['start_utc']} -> "
  243|                   f"{win['achieved']['end_utc']} UTC.  Feed: {meta['shot']['symbol']}.", GREY))
  244|     if inexact:
  245|         lines.append((f"~ = engine event falls inside that {meta['shot']['interval']}m "
  246|                       "candle rather than on its open; OHLC is the whole candle.", GREY))
  247| 
  248|     # D-1 (semantic + screenshot layer review, 2026-08-16): an absent engine_vs_tv
  249|     # block used to omit this caption line silently, indistinguishable from a
  250|     # deliberate layout choice. capture_tv.py now always writes a `status`
  251|     # (OK / DIVERGENT / NOT_APPLICABLE) — the caption states the NOT_APPLICABLE
  252|     # case explicitly instead of just going quiet.
  253|     evt = meta.get("engine_vs_tv") or {}
  254|     diff = evt.get("summary")
  255|     if diff:
  256|         divergent_flag = " [DIVERGENT]" if evt.get("status") == "DIVERGENT" else ""
  257|         lines.append((f"Engine vs TV over {diff['compared']} bars: mean |err| "
  258|                       f"{diff['mean_abs_error']}, max {diff['max_abs_error']}, "
  259|                       f"divergent {diff['divergent']}.{divergent_flag}",
  260|                       (170, 60, 0) if evt.get("status") == "DIVERGENT" else GREY))
  261|     elif evt.get("status") == "NOT_APPLICABLE":
  262|         lines.append((f"Engine vs TV: NOT RECONCILED ({evt.get('reason', 'no reason recorded')})",
  263|                       (170, 60, 0)))
  264|     prov = meta.get("engine_events_provenance") or {}
  265|     if superseded and prov.get("status") == "SUPERSEDED":
  266|         lines.append(("", INK))
  267|         lines.append(("* = NO LONGER EMITTED by the current engine.", (170, 60, 0)))
  268|         lines.append((f"  superseded by {prov.get('superseded_by', 'a later contract')}", (170, 60, 0)))
  269|         lines.append((f"  events from {prov.get('source_run', 'an earlier run')}", (170, 60, 0)))
  270|         if prov.get("verified_run"):
  271|             lines.append((f"  re-verified against {prov['verified_run']}", (170, 60, 0)))
  272| 
  273|     lines.append(("Marks only. No OB / FVG / SMC / narrative. No trade inference.", GREY))
  274| 
  275|     title = f"{meta['shot']['name']}  -  engine events on {meta['shot']['interval']}m candles"
  276|     return lines, title

### tools.tv_forensic.annotate:place_table  (tools/tv_forensic/annotate.py:279-292)
  279| def place_table(fr: Frame, events: list[dict], width: int, height: int) -> tuple[int, int]:
  280|     """Put the table where it covers the fewest marks."""
  281|     xs = [e["x"] for e in events if e["in_frame"]]
  282|     candidates = [
  283|         (fr.left + 20, fr.top + 130),
  284|         (fr.right - width - 20, fr.top + 130),
  285|         (fr.left + (fr.right - fr.left - width) / 2, fr.top + 130),
  286|     ]
  287|     best, best_cost = candidates[0], None
  288|     for cx, cy in candidates:
  289|         cost = sum(1 for x in xs if cx - 30 <= x <= cx + width + 30)
  290|         if best_cost is None or cost < best_cost:
  291|             best, best_cost = (cx, cy), cost
  292|     return int(best[0]), int(best[1])
TRIVIAL (omitted, <= 4 lines): text_w, dash_h, Frame.left, Frame.right, Frame.top, Frame.bottom

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_ts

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


============================== PACKET D-0672 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0672 (tier D) - root tools.tv_forensic.annotate:Frame.y_of
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Frame.y_of
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.annotate:Frame.y_of  (tools/tv_forensic/annotate.py:93-101)
   93|     def y_of(self, price: float) -> float:
   94|         # D-13 (semantic + screenshot layer review, 2026-08-16): tv_bridge.py's
   95|         # own Snapshot.y_of guards this identical formula with an explicit
   96|         # ValueError; this copy did not, so a degenerate sidecar (p2 == p1)
   97|         # raised an opaque ZeroDivisionError here instead. Matched to the same
   98|         # guard/message for consistency.
   99|         if self.p2 == self.p1:
  100|             raise ValueError("degenerate price calibration")
  101|         return self.y1 + (price - self.p1) * (self.y2 - self.y1) / (self.p2 - self.p1)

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


============================== PACKET D-0673 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0673 (tier D) - root tools.tv_forensic.annotate:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> annotate -> Frame.__init__ -> font -> draw_events -> stagger -> _stagger_key -> dash_v
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.annotate:main  (tools/tv_forensic/annotate.py:372-403)
  372| def main(argv: list[str] | None = None) -> int:
  373|     p = argparse.ArgumentParser(description="Annotate captured TradingView shots.")
  374|     p.add_argument("--shot", help="shot name without extension")
  375|     p.add_argument("--all", action="store_true", help="every captured shot with a sidecar")
  376|     p.add_argument("--strict", action="store_true",
  377|                    help="fail if any engine event falls outside the frame")
  378|     args = p.parse_args(argv)
  379| 
  380|     if args.all:
  381|         # D-6/D-7 fix (2026-08-16 review) surfaced this: the old filter only
  382|         # excluded a stem ENDING in "_ANNOTATED", which missed the *_PRE_D1 /
  383|         # *_ANNOTATED_PRE_D6 backup files this same review started writing
  384|         # (per CLAUDE.md 6.2 rule 4 -- preserve the pre-fix artifact rather
  385|         # than overwrite it). --all tried to annotate a backup JSON as if it
  386|         # were a base sidecar and failed on its different schema. Excluding
  387|         # any "_ANNOTATED" or "_PRE_" substring, not just a suffix, is
  388|         # correct for both today's backups and any future ones.
  389|         names = sorted(
  390|             j.stem for j in SHOTS.glob("*.json")
  391|             if "_ANNOTATED" not in j.stem and "_PRE_" not in j.stem
  392|             and (SHOTS / f"{j.stem}.png").exists()
  393|         )
  394|         if not names:
  395|             raise SystemExit("no captured shots found")
  396|     elif args.shot:
  397|         names = [args.shot]
  398|     else:
  399|         raise SystemExit("pass --shot <name> or --all")
  400| 
  401|     for name in names:
  402|         annotate(name, strict=args.strict)
  403|     return 0

### tools.tv_forensic.annotate:annotate  (tools/tv_forensic/annotate.py:295-369)
  295| def annotate(shot_name: str, strict: bool = False) -> Path:
  296|     meta_path = SHOTS / f"{shot_name}.json"
  297|     src_path = SHOTS / f"{shot_name}.png"
  298|     if not meta_path.exists() or not src_path.exists():
  299|         raise SystemExit(
  300|             f"missing {meta_path.name} / {src_path.name} — run capture_tv.py first"
  301|         )
  302| 
  303|     meta = json.loads(meta_path.read_text(encoding="utf-8"))
  304|     if "plot" not in meta or "price_calibration" not in meta.get("plot", {}):
  305|         raise SystemExit(
  306|             f"{meta_path.name} predates the geometry-carrying sidecar. Re-capture it."
  307|         )
  308| 
  309|     events = meta["engine_events"]
  310|     absent = [e for e in events if not e["in_frame"]]
  311|     if strict and absent:
  312|         raise SystemExit(
  313|             f"{shot_name}: {len(absent)} engine event(s) are outside the captured "
  314|             f"frame ({', '.join(e['event'] for e in absent)}). "
  315|             "Widen the shot window or drop --strict."
  316|         )
  317| 
  318|     fr = Frame(meta)
  319|     base = Image.open(src_path).convert("RGBA")
  320|     ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
  321|     d = ImageDraw.Draw(ov)
  322|     f_small, f_bold, f_title = font(13), font(14, bold=True), font(16, bold=True)
  323| 
  324|     draw_events(d, fr, events, f_small, f_bold)
  325| 
  326|     lines, title = build_table(meta, events)
  327|     line_h = 16
  328|     tw = max([text_w(d, s, f_small) for s, _ in lines] + [text_w(d, title, f_title)]) + 24
  329|     th = 30 + line_h * len(lines)
  330|     tx, ty = place_table(fr, events, tw, th)
  331| 
  332|     d.rectangle([(tx, ty), (tx + tw, ty + th)], fill=WHITE, outline=INK, width=2)
  333|     d.text((tx + 12, ty + 6), title, fill=INK, font=f_title)
  334|     yy = ty + 28
  335|     for line, col in lines:
  336|         if line:
  337|             d.text((tx + 12, yy), line, fill=col, font=f_small)
  338|         yy += line_h
  339| 
  340|     out_png = SHOTS / f"{shot_name}_ANNOTATED.png"
  341|     Image.alpha_composite(base, ov).convert("RGB").save(out_png, "PNG")
  342| 
  343|     out_meta = SHOTS / f"{shot_name}_ANNOTATED.json"
  344|     out_meta.write_text(
  345|         json.dumps(
  346|             {
  347|                 "source": src_path.name,
  348|                 "clock": meta["clock"],
  349|                 "window": meta["window"],
  350|                 "drawn": [
  351|                     {k: e[k] for k in ("event", "broker", "utc", "x", "level",
  352|                                        "engine_ohlc", "tv_ohlc")}
  353|                     for e in events
  354|                     if e["in_frame"]
  355|                 ],
  356|                 "not_in_frame": [
  357|                     {k: e[k] for k in ("event", "broker", "utc")} for e in absent
  358|                 ],
  359|             },
  360|             indent=2,
  361|         ),
  362|         encoding="utf-8",
  363|     )
  364| 
  365|     drawn = len(events) - len(absent)
  366|     print(f"{shot_name}: drew {drawn}/{len(events)} events -> {out_png.name}")
  367|     for e in absent:
  368|         print(f"    not in frame (skipped): {e['event']} broker {e['broker']}")
  369|     return out_png

### tools.tv_forensic.annotate:Frame.__init__  (tools/tv_forensic/annotate.py:68-75)
   68|     def __init__(self, meta: dict) -> None:
   69|         self.rect = meta["plot"]["rect"]
   70|         cal = meta["plot"]["price_calibration"]
   71|         (self.p1, self.y1), (self.p2, self.y2) = (
   72|             (c["price"], c["y"]) for c in cal
   73|         )
   74|         pr = meta["plot"]["visible_price_range"]
   75|         self.price_lo, self.price_hi = min(pr["from"], pr["to"]), max(pr["from"], pr["to"])

### tools.tv_forensic.annotate:font  (tools/tv_forensic/annotate.py:37-44)
   37| def font(size: int, bold: bool = False):
   38|     names = ["consolab.ttf", "consola.ttf"] if bold else ["consola.ttf", "arial.ttf"]
   39|     for name in names:
   40|         try:
   41|             return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
   42|         except OSError:
   43|             continue
   44|     return ImageFont.load_default()

### tools.tv_forensic.annotate:draw_events  (tools/tv_forensic/annotate.py:144-184)
  144| def draw_events(d, fr: Frame, events: list[dict], f_small, f_bold) -> None:
  145|     rows = stagger(events)
  146|     label_top = fr.top + 44
  147| 
  148|     for ev in events:
  149|         if not ev["in_frame"]:
  150|             continue
  151|         x = ev["x"]
  152|         col = tuple(ev["color"])
  153|         row = rows.get(_stagger_key(ev), 0)
  154|         ly = label_top + row * 24
  155| 
  156|         dash_v(d, x, ly + 20, fr.bottom - 6, col + (215,), 2)
  157| 
  158|         # High/low ticks from the engine's own bar, so the mark is checkable.
  159|         oh = ev.get("engine_ohlc")
  160|         if oh and fr.price_visible(oh["H"]) and fr.price_visible(oh["L"]):
  161|             for price in (oh["H"], oh["L"]):
  162|                 y = fr.y_of(price)
  163|                 d.line([(x - 9, y), (x + 9, y)], fill=col + (240,), width=2)
  164| 
  165|         label = ev["event"]
  166|         if ev.get("status") == "SUPERSEDED":
  167|             label += " *"  # no longer emitted by the current engine
  168|         tw = text_w(d, label, f_bold) + 12
  169|         lx = min(max(x - tw / 2, fr.left + 2), fr.right - tw - 2)
  170|         d.rectangle([(lx, ly), (lx + tw, ly + 20)], fill=WHITE, outline=col, width=2)
  171|         d.text((lx + 6, ly + 3), label, fill=col, font=f_bold)
  172| 
  173|         level = ev.get("level")
  174|         if level is not None and fr.price_visible(level):
  175|             ylv = fr.y_of(level)
  176|             dash_h(d, fr.left + 4, fr.right - 8, ylv, col + (195,), 2)
  177|             tag = f"{ev['event']} {level:.2f}"
  178|             tgw = text_w(d, tag, f_small) + 10
  179|             d.rectangle(
  180|                 [(fr.left + 6, ylv - 18), (fr.left + 6 + tgw, ylv - 1)],
  181|                 fill=WHITE,
  182|                 outline=col,
  183|             )
  184|             d.text((fr.left + 10, ylv - 17), tag, fill=col, font=f_small)

### tools.tv_forensic.annotate:stagger  (tools/tv_forensic/annotate.py:111-141)
  111| def stagger(
  112|     events: list[dict], min_gap: float = 96.0, rows: int = 3,
  113| ) -> dict[tuple[str, str], int]:
  114|     """Assign label rows so tightly-spaced marks do not overwrite each other.
  115| 
  116|     D-6 (semantic + screenshot layer review, 2026-08-16): keyed on `event` name
  117|     alone, this silently collided whenever a shot's frame spans more than one
  118|     episode with a repeated event name — verified live on shot 09
  119|     (h4_jul15_20), which draws both the Jul 15 and Jul 20 episodes and has
  120|     `RETEST` x2 / `SWEEP` x2 / `DISPLACEMENT` x2 / etc. The later event in
  121|     iteration order silently overwrote the earlier one's row assignment,
  122|     and where that pushed two labels onto the same (x, y) the later-drawn one
  123|     hid the earlier — while the caption table and `_ANNOTATED.json`'s `drawn[]`
  124|     still listed both, so the image and its own sidecar disagreed. Keying on
  125|     `(event, broker)` makes every mark's row assignment independent of any
  126|     same-named mark elsewhere in the frame.
  127|     """
  128|     assigned: dict[tuple[str, str], int] = {}
  129|     last_x: list[float] = [-1e9] * rows
  130|     for ev in sorted((e for e in events if e["in_frame"]), key=lambda e: e["x"]):
  131|         key = _stagger_key(ev)
  132|         for r in range(rows):
  133|             if ev["x"] - last_x[r] >= min_gap:
  134|                 assigned[key] = r
  135|                 last_x[r] = ev["x"]
  136|                 break
  137|         else:
  138|             r = min(range(rows), key=lambda i: last_x[i])
  139|             assigned[key] = r
  140|             last_x[r] = ev["x"]
  141|     return assigned
STUBS (callees outside this flow - signature + first docstring line only)
- tools.tv_forensic.annotate:build_table  tools/tv_forensic/annotate.py:187  `def build_table(meta: dict, events: list[dict]) -> tuple[list[tuple[str, tuple]], str]:`
- tools.tv_forensic.annotate:text_w  tools/tv_forensic/annotate.py:47  `def text_w(draw: ImageDraw.ImageDraw, s: str, f) -> int:`
- tools.tv_forensic.annotate:place_table  tools/tv_forensic/annotate.py:279  `def place_table(fr: Frame, events: list[dict], width: int, height: int) -> tuple[int, int]:`  - Put the table where it covers the fewest marks.
- journal.trade_identity_v1_0:TradeIdentityV1.new  src/journal/trade_identity_v1_0.py:65  `def new(`  - Mint a new identity from an `alert_id`.
- data_ingestion.corpus_store:AdmittedCorpus.text  src/data_ingestion/corpus_store.py:599  `def text(self) -> str:`
- bitnet.bitnet_registry:BitNetRegistry.load_default  src/bitnet/bitnet_registry.py:133  `def load_default(cls) -> "BitNetRegistry":`
- tools.tv_forensic.annotate:dash_h  tools/tv_forensic/annotate.py:51  `def dash_h(d, x1, x2, y, fill, w=2, on=6, off=5):`
- tools.tv_forensic.annotate:Frame.price_visible  tools/tv_forensic/annotate.py:103  `def price_visible(self, price: float) -> bool:`
TRIVIAL (omitted, <= 4 lines): _stagger_key, dash_v

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7], ?.y_of[2]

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


============================== PACKET D-0674 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0674 (tier D) - root tools.tv_forensic.annotate_engine_events:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_font -> x_at -> dashed_v -> y_at -> dashed_h
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.annotate_engine_events:main  (tools/tv_forensic/annotate_engine_events.py:107-197)
  107| def main() -> None:
  108|     base = Image.open(SRC).convert("RGBA")
  109|     ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
  110|     d = ImageDraw.Draw(ov)
  111|     f11 = load_font(13)
  112|     f12b = load_font(14, bold=True)
  113|     f15b = load_font(16, bold=True)
  114| 
  115|     records = []
  116|     for ev in EVENTS:
  117|         utc = ev["broker"] - BROKER_OFFSET
  118|         x = max(PLOT_LEFT + 1, x_at(utc))
  119|         color = ev["color"]
  120|         dashed_v(d, x, CANDLE_TOP + 4, CANDLE_BOTTOM - 2, color + (220,), 2)
  121|         records.append(
  122|             {
  123|                 "label": ev["label"],
  124|                 "broker_time": ev["broker"].strftime("%Y-%m-%d %H:%M"),
  125|                 "utc_time": utc.strftime("%Y-%m-%d %H:%M"),
  126|                 "x_px": round(x, 1),
  127|                 "in_visible_window": VISIBLE_START <= utc <= VISIBLE_END,
  128|                 "ohlc_engine": ev["ohlc"],
  129|                 "level": ev["level"],
  130|             }
  131|         )
  132|         if ev["level"] is not None:
  133|             y = y_at(ev["level"])
  134|             dashed_h(d, x, PLOT_RIGHT - 8, y, color + (200,), 2)
  135|             # Arrow on the bar.
  136|             d.polygon([(x, y), (x - 6, y - 9), (x + 6, y - 9)], fill=color + (240,))
  137|             tag = ev["level_tag"]
  138|             tx, ty = x + 10, y - 16
  139|             tw = 8 * len(tag) + 10
  140|             d.rectangle([(tx, ty), (tx + tw, ty + 16)], fill=(255, 255, 255, 230), outline=color)
  141|             d.text((tx + 4, ty), tag, fill=color, font=f11)
  142| 
  143|     # Compact table in the empty upper-middle pane (no candles there).
  144|     table = [
  145|         "ENGINE BROKER  →  TV UTC     EVENT            ENGINE OHLC / LEVEL",
  146|         "03:45          →  00:45      RANGE            O 4065.51  L 4057.75  C 4058.07",
  147|         "04:00          →  01:00      SWEEP  ↓4053.91  O 4058.07  H 4060.32  L 4053.91  C 4058.08",
  148|         "04:15          →  01:15      DISP   ↓4046.38  O 4058.08  H 4059.19  L 4046.38  C 4047.41",
  149|         "06:45          →  03:45      EXPANSION        O 4048.41  H 4050.85  L 4048.12  C 4049.48",
  150|         "",
  151|         "Clock: broker UTC+3.  TV shot: UTC.  Window: 28 Jul 01:00 → 30 Jul 09:00 UTC.",
  152|         "Marks only. No OB / FVG / SMC. No 4H. No trade inference.",
  153|     ]
  154|     tx0, ty0 = 520, 88
  155|     tw, th = 980, 168
  156|     d.rectangle([(tx0, ty0), (tx0 + tw, ty0 + th)], fill=(255, 255, 255, 236), outline=(30, 30, 30, 255), width=2)
  157|     d.text((tx0 + 12, ty0 + 6), "FORENSIC  broker − 3h  ==  same physical M15 candle?", fill=(20, 20, 20), font=f15b)
  158|     yy = ty0 + 28
  159|     row_colors = [
  160|         (20, 20, 20),
  161|         EVENTS[0]["color"],
  162|         EVENTS[1]["color"],
  163|         EVENTS[2]["color"],
  164|         EVENTS[3]["color"],
  165|         (20, 20, 20),
  166|         (40, 40, 40),
  167|         (40, 40, 40),
  168|     ]
  169|     for line, col in zip(table, row_colors):
  170|         d.text((tx0 + 12, yy), line, fill=col, font=f12b if line.startswith("0") or "ENGINE" in line else f11)
  171|         yy += 16
  172| 
  173|     # Left-edge cluster tag (the three 01:00 bars are ~8px apart at this zoom).
  174|     d.rectangle([(62, 255), (250, 292)], fill=(255, 255, 255, 230), outline=(30, 30, 30))
  175|     d.text((68, 260), "01:00 UTC cluster", fill=(20, 20, 20), font=f12b)
  176|     d.text((68, 276), "RANGE / SWEEP / DISP", fill=(20, 20, 20), font=f11)
  177| 
  178|     out = Image.alpha_composite(base, ov).convert("RGB")
  179|     out.save(OUT, "PNG")
  180|     META.write_text(
  181|         json.dumps(
  182|             {
  183|                 "source": SRC.name,
  184|                 "clock": "engine broker UTC+3 → TV UTC (−3h)",
  185|                 "visible_utc": "2026-07-28 01:00 → 2026-07-30 09:00",
  186|                 "events": records,
  187|             },
  188|             indent=2,
  189|         ),
  190|         encoding="utf-8",
  191|     )
  192|     print(f"wrote {OUT}")
  193|     for rec in records:
  194|         print(
  195|             f"  {rec['label']:13} broker {rec['broker_time'][11:]}  "
  196|             f"utc {rec['utc_time'][11:]}  x={rec['x_px']}  in={rec['in_visible_window']}"
  197|         )

### tools.tv_forensic.annotate_engine_events:load_font  (tools/tv_forensic/annotate_engine_events.py:67-76)
   67| def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
   68|     names = (
   69|         ["consolab.ttf", "consola.ttf"] if bold else ["consola.ttf", "arial.ttf"]
   70|     )
   71|     for name in names:
   72|         try:
   73|             return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
   74|         except OSError:
   75|             continue
   76|     return ImageFont.load_default()

### tools.tv_forensic.annotate_engine_events:dashed_v  (tools/tv_forensic/annotate_engine_events.py:99-104)
   99| def dashed_v(draw, x, y1, y2, fill, width=2):
  100|     y = min(y1, y2)
  101|     end = max(y1, y2)
  102|     while y < end:
  103|         draw.line([(x, y), (x, min(y + 7, end))], fill=fill, width=width)
  104|         y += 12

### tools.tv_forensic.annotate_engine_events:dashed_h  (tools/tv_forensic/annotate_engine_events.py:91-96)
   91| def dashed_h(draw, x1, x2, y, fill, width=1):
   92|     x = min(x1, x2)
   93|     end = max(x1, x2)
   94|     while x < end:
   95|         draw.line([(x, y), (min(x + 6, end), y)], fill=fill, width=width)
   96|         x += 11
STUBS (callees outside this flow - signature + first docstring line only)
- journal.trade_identity_v1_0:TradeIdentityV1.new  src/journal/trade_identity_v1_0.py:65  `def new(`  - Mint a new identity from an `alert_id`.
- data_ingestion.corpus_store:AdmittedCorpus.text  src/data_ingestion/corpus_store.py:599  `def text(self) -> str:`
- bitnet.bitnet_registry:BitNetRegistry.load_default  src/bitnet/bitnet_registry.py:133  `def load_default(cls) -> "BitNetRegistry":`
TRIVIAL (omitted, <= 4 lines): x_at, y_at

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


============================== PACKET D-0675 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0675 (tier D) - root tools.tv_forensic.annotate_shot05:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> font -> x_of -> dash_v -> y_of -> dash_h
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.annotate_shot05:main  (tools/tv_forensic/annotate_shot05.py:112-199)
  112| def main() -> None:
  113|     base = Image.open(SRC).convert("RGBA")
  114|     ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
  115|     d = ImageDraw.Draw(ov)
  116|     f12 = font(13)
  117|     f13b = font(14, bold=True)
  118|     f15b = font(16, bold=True)
  119| 
  120|     records = []
  121|     for name, ev in ENGINE.items():
  122|         rec = {
  123|             "label": name,
  124|             "broker": ev["broker"].strftime("%Y-%m-%d %H:%M"),
  125|             "utc": ev["utc"].strftime("%Y-%m-%d %H:%M"),
  126|             "ohlc_engine": {
  127|                 "O": ev["ohlc"][0],
  128|                 "H": ev["ohlc"][1],
  129|                 "L": ev["ohlc"][2],
  130|                 "C": ev["ohlc"][3],
  131|             },
  132|             "on_shot": ev["on_shot"],
  133|         }
  134|         if not ev["on_shot"]:
  135|             records.append(rec)
  136|             continue
  137|         x = x_of(ev["utc"])
  138|         rec["x_px"] = round(x, 1)
  139|         col = ev["color"]
  140|         o, h, l, c = ev["ohlc"]
  141|         dash_v(d, x, y_of(h) - 8, 860, col + (210,), 2)
  142|         # High / low ticks.
  143|         d.line([(x - 10, y_of(h)), (x + 10, y_of(h))], fill=col + (240,), width=2)
  144|         d.line([(x - 10, y_of(l)), (x + 10, y_of(l))], fill=col + (240,), width=2)
  145|         if ev.get("level") is not None:
  146|             ylv = y_of(ev["level"])
  147|             dash_h(d, x + 14, 1760, ylv, col + (200,), 2)
  148|             tag = f"{ev['level']:.2f}"
  149|             d.rectangle(
  150|                 [(x + 16, ylv - 16), (x + 16 + 8 * len(tag), ylv + 2)],
  151|                 fill=(255, 255, 255, 230),
  152|                 outline=col,
  153|             )
  154|             d.text((x + 20, ylv - 15), tag, fill=col, font=f12)
  155| 
  156|         # Tiny name tag at the top of the bar — keep OHLC in the table only.
  157|         tag = name if name != "DISPLACEMENT" else "DISP"
  158|         tw = 8 * len(tag) + 10
  159|         d.rectangle(
  160|             [(x - tw / 2, 86), (x + tw / 2, 104)],
  161|             fill=(255, 255, 255, 235),
  162|             outline=col,
  163|             width=2,
  164|         )
  165|         d.text((x - tw / 2 + 5, 88), tag, fill=col, font=f13b)
  166|         records.append(rec)
  167| 
  168|     # Table in the empty upper-right.
  169|     tx0, ty0 = 620, 78
  170|     d.rectangle([(tx0, ty0), (1320, 250)], fill=(255, 255, 255, 236), outline=(25, 25, 25), width=2)
  171|     d.text((tx0 + 10, ty0 + 6), "SHOT 05  —  bar identity only", fill=(20, 20, 20), font=f15b)
  172|     d.text((tx0 + 10, ty0 + 26), "UTC 01:00–04:00   =   broker 04:00–07:00   (−3h)", fill=(20, 20, 20), font=f12)
  173|     rows = [
  174|         "UTC    EVENT          ENGINE O / H / L / C",
  175|         "00:45  RANGE          off-window (1 bar left of 01:00)",
  176|         "01:00  SWEEP          4058.07  4060.32  4053.91  4058.08",
  177|         "01:15  DISPLACEMENT   4058.08  4059.19  4046.38  4047.41",
  178|         "03:45  EXPANSION      4048.41  4050.85  4048.12  4049.48",
  179|         "No OB / FVG / SMC / 4H / trade reading.",
  180|     ]
  181|     yy = ty0 + 48
  182|     colors = [
  183|         (20, 20, 20),
  184|         ENGINE["RANGE"]["color"],
  185|         ENGINE["SWEEP"]["color"],
  186|         ENGINE["DISPLACEMENT"]["color"],
  187|         ENGINE["EXPANSION"]["color"],
  188|         (60, 60, 60),
  189|     ]
  190|     for line, col in zip(rows, colors):
  191|         d.text((tx0 + 10, yy), line, fill=col, font=f12)
  192|         yy += 16
  193| 
  194|     out = Image.alpha_composite(base, ov).convert("RGB")
  195|     out.save(OUT, "PNG")
  196|     META.write_text(json.dumps({"source": SRC.name, "events": records}, indent=2), encoding="utf-8")
  197|     print(f"wrote {OUT}")
  198|     for r in records:
  199|         print(r)

### tools.tv_forensic.annotate_shot05:font  (tools/tv_forensic/annotate_shot05.py:78-83)
   78| def font(size: int, bold: bool = False):
   79|     name = "consolab.ttf" if bold else "consola.ttf"
   80|     try:
   81|         return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
   82|     except OSError:
   83|         return ImageFont.load_default()

### tools.tv_forensic.annotate_shot05:dash_v  (tools/tv_forensic/annotate_shot05.py:104-109)
  104| def dash_v(d, x, y1, y2, fill, w=2):
  105|     y = min(y1, y2)
  106|     end = max(y1, y2)
  107|     while y < end:
  108|         d.line([(x, y), (x, min(y + 6, end))], fill=fill, width=w)
  109|         y += 11

### tools.tv_forensic.annotate_shot05:dash_h  (tools/tv_forensic/annotate_shot05.py:96-101)
   96| def dash_h(d, x1, x2, y, fill, w=1):
   97|     x = min(x1, x2)
   98|     end = max(x1, x2)
   99|     while x < end:
  100|         d.line([(x, y), (min(x + 5, end), y)], fill=fill, width=w)
  101|         x += 10
STUBS (callees outside this flow - signature + first docstring line only)
- journal.trade_identity_v1_0:TradeIdentityV1.new  src/journal/trade_identity_v1_0.py:65  `def new(`  - Mint a new identity from an `alert_id`.
- data_ingestion.corpus_store:AdmittedCorpus.text  src/data_ingestion/corpus_store.py:599  `def text(self) -> str:`
- bitnet.bitnet_registry:BitNetRegistry.load_default  src/bitnet/bitnet_registry.py:133  `def load_default(cls) -> "BitNetRegistry":`
TRIVIAL (omitted, <= 4 lines): x_of, y_of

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


============================== PACKET D-0676 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0676 (tier D) - root tools.tv_forensic.annotate_shot06:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> font -> dash_v -> y_of -> dash_h
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.annotate_shot06:main  (tools/tv_forensic/annotate_shot06.py:83-177)
   83| def main() -> None:
   84|     base = Image.open(SRC).convert("RGBA")
   85|     ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
   86|     d = ImageDraw.Draw(ov)
   87|     f12 = font(13)
   88|     f13b = font(14, bold=True)
   89|     f15b = font(16, bold=True)
   90| 
   91|     records = []
   92|     for name, ev in EVENTS.items():
   93|         x = ev["x"]
   94|         col = ev["color"]
   95|         o, h, l, c = ev["ohlc"]
   96|         dash_v(d, x, y_of(h) - 10, 860, col + (220,), 2)
   97|         d.line([(x - 12, y_of(h)), (x + 12, y_of(h))], fill=col + (240,), width=2)
   98|         d.line([(x - 12, y_of(l)), (x + 12, y_of(l))], fill=col + (240,), width=2)
   99|         if ev.get("draw_level") and ev.get("level_tag"):
  100|             ylv = y_of(ev["level"])
  101|             dash_h(d, 70, 1768, ylv, col + (190,), 2)
  102|             tag = ev["level_tag"]
  103|             tx, ty = (70, ylv - 18) if name == "SL" else (70, ylv + 6)
  104|             d.rectangle(
  105|                 [(tx, ty), (tx + 8 * len(tag) + 12, ty + 16)],
  106|                 fill=(255, 255, 255, 235),
  107|                 outline=col,
  108|             )
  109|             d.text((tx + 4, ty), tag, fill=col, font=f12)
  110| 
  111|         tw = 8 * len(name) + 12
  112|         d.rectangle(
  113|             [(x - tw / 2, 86), (x + tw / 2, 106)],
  114|             fill=(255, 255, 255, 235),
  115|             outline=col,
  116|             width=2,
  117|         )
  118|         d.text((x - tw / 2 + 6, 88), name, fill=col, font=f13b)
  119|         records.append(
  120|             {
  121|                 "label": name,
  122|                 "broker": ev["broker"].strftime("%Y-%m-%d %H:%M"),
  123|                 "utc": ev["utc"].strftime("%Y-%m-%d %H:%M"),
  124|                 "x_px": x,
  125|                 "ohlc_engine": {"O": o, "H": h, "L": l, "C": c},
  126|                 "level": ev["level"],
  127|             }
  128|         )
  129| 
  130|     tx0, ty0 = 780, 78
  131|     d.rectangle(
  132|         [(tx0, ty0), (1500, 248)],
  133|         fill=(255, 255, 255, 236),
  134|         outline=(25, 25, 25),
  135|         width=2,
  136|     )
  137|     d.text((tx0 + 10, ty0 + 6), "SHOT 06  —  bar identity only", fill=(20, 20, 20), font=f15b)
  138|     d.text(
  139|         (tx0 + 10, ty0 + 26),
  140|         "UTC 03:45–05:00  =  broker 06:45–08:00  (−3h)",
  141|         fill=(20, 20, 20),
  142|         font=f12,
  143|     )
  144|     rows = [
  145|         "UTC    EVENT   ENGINE O / H / L / C              LEVEL",
  146|         "03:45  RETEST  4052.51  4059.88  4052.31  4058.87   close 4058.87",
  147|         "04:00  ENTRY   4058.87  4060.18  4052.77  4053.37   entry 4058.87",
  148|         "04:15  (bar)   4053.36  4055.36  4051.05  4054.19",
  149|         "04:30  (bar)   4054.19  4054.19  4047.77  4048.74",
  150|         "04:45  (bar)   4048.74  4052.01  4044.48  4046.06",
  151|         "05:00  SL      4046.07  4046.16  4041.75  4045.97   SL 4044.47",
  152|         "ENTRY candle != SL candle. No OB / FVG / SMC / 4H / narrative.",
  153|     ]
  154|     colors = [
  155|         (20, 20, 20),
  156|         EVENTS["RETEST"]["color"],
  157|         EVENTS["ENTRY"]["color"],
  158|         (80, 80, 80),
  159|         (80, 80, 80),
  160|         (80, 80, 80),
  161|         EVENTS["SL"]["color"],
  162|         (40, 40, 40),
  163|     ]
  164|     yy = ty0 + 46
  165|     for line, col in zip(rows, colors):
  166|         d.text((tx0 + 10, yy), line, fill=col, font=f12)
  167|         yy += 15
  168| 
  169|     out = Image.alpha_composite(base, ov).convert("RGB")
  170|     out.save(OUT, "PNG")
  171|     META.write_text(
  172|         json.dumps({"source": SRC.name, "events": records}, indent=2),
  173|         encoding="utf-8",
  174|     )
  175|     print(f"wrote {OUT}")
  176|     for r in records:
  177|         print(r)

### tools.tv_forensic.annotate_shot06:font  (tools/tv_forensic/annotate_shot06.py:55-60)
   55| def font(size: int, bold: bool = False):
   56|     name = "consolab.ttf" if bold else "consola.ttf"
   57|     try:
   58|         return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
   59|     except OSError:
   60|         return ImageFont.load_default()

### tools.tv_forensic.annotate_shot06:dash_v  (tools/tv_forensic/annotate_shot06.py:75-80)
   75| def dash_v(d, x, y1, y2, fill, w=2):
   76|     y = min(y1, y2)
   77|     end = max(y1, y2)
   78|     while y < end:
   79|         d.line([(x, y), (x, min(y + 7, end))], fill=fill, width=w)
   80|         y += 12

### tools.tv_forensic.annotate_shot06:dash_h  (tools/tv_forensic/annotate_shot06.py:67-72)
   67| def dash_h(d, x1, x2, y, fill, w=2):
   68|     x = min(x1, x2)
   69|     end = max(x1, x2)
   70|     while x < end:
   71|         d.line([(x, y), (min(x + 6, end), y)], fill=fill, width=w)
   72|         x += 11
STUBS (callees outside this flow - signature + first docstring line only)
- journal.trade_identity_v1_0:TradeIdentityV1.new  src/journal/trade_identity_v1_0.py:65  `def new(`  - Mint a new identity from an `alert_id`.
- data_ingestion.corpus_store:AdmittedCorpus.text  src/data_ingestion/corpus_store.py:599  `def text(self) -> str:`
- bitnet.bitnet_registry:BitNetRegistry.load_default  src/bitnet/bitnet_registry.py:133  `def load_default(cls) -> "BitNetRegistry":`
TRIVIAL (omitted, <= 4 lines): y_of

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


============================== PACKET D-0677 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0677 (tier D) - root tools.tv_forensic.build_disp_exp_plan:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _season_key -> _in_us_dst -> _strip
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.build_disp_exp_plan:main  (tools/tv_forensic/build_disp_exp_plan.py:62-200)
   62| def main() -> int:
   63|     rows: list[dict] = []
   64|     # CH-corpus-ssot (2026-10-08): rows from the corpus SSOT, not a separate CSV open.
   65|     import sys as _sys
   66|     _sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
   67|     from data_ingestion.corpus_store import load as _corpus_load
   68| 
   69|     if True:
   70|         for i, rec in enumerate(_corpus_load(CSV_PATH, sequence_check=False).records()):
   71|             rec["_i"] = i
   72|             rec["_ts"] = rec["timestamp"][:19]
   73|             rows.append(rec)
   74|     by_ts = {r["_ts"]: r for r in rows}
   75| 
   76|     events: list[dict] = []
   77|     with EVENTS.open(encoding="utf-8") as fh:
   78|         for line in fh:
   79|             rec = json.loads(line)
   80|             if rec.get("event") != "STATE_TRANSITION":
   81|                 continue
   82|             if rec.get("state_to") not in ELIGIBLE:
   83|                 continue
   84|             ts = str(rec["timestamp"]).replace("T", " ")[:19]
   85|             row = by_ts.get(ts)
   86|             if row is None:
   87|                 raise SystemExit(f"event timestamp not in corpus: {ts}")
   88|             if row["_i"] < CONTEXT - 1:
   89|                 continue
   90|             events.append({
   91|                 "ts": ts,
   92|                 "idx": row["_i"],
   93|                 "state_to": rec["state_to"],
   94|                 "dt": datetime.strptime(ts, "%Y-%m-%d %H:%M:%S"),
   95|             })
   96|     events.sort(key=lambda e: e["idx"])
   97| 
   98|     windows: list[dict] = []
   99|     i = 0
  100|     n_bars = len(rows)
  101|     while i < len(events):
  102|         ev = events[i]
  103|         start = max(0, ev["idx"] - (CONTEXT - 1))
  104|         end = min(n_bars - 1, start + WINDOW - 1)
  105|         if end - start + 1 < WINDOW:
  106|             start = max(0, end - WINDOW + 1)
  107|         group = []
  108|         while i < len(events) and events[i]["idx"] <= end:
  109|             group.append(events[i])
  110|             i += 1
  111|         windows.append({
  112|             "start_i": start,
  113|             "end_i": end,
  114|             "events": group,
  115|             "season": _season_key(group[0]["dt"]),
  116|         })
  117| 
  118|     seasons: dict[str, list[dict]] = {}
  119|     for w in windows:
  120|         seasons.setdefault(w["season"], []).append(w)
  121| 
  122|     OUT.parent.mkdir(parents=True, exist_ok=True)
  123|     index = {"engine_csv": "data/mt5/XAUUSD_M15.csv", "seasons": {}}
  124| 
  125|     print(f"events packed: {len(events)}")
  126|     print(f"windows: {len(windows)}")
  127|     for season, wins in seasons.items():
  128|         shots: dict = {}
  129|         keys = []
  130|         anchors = []
  131|         for j, w in enumerate(wins):
  132|             key = f"d2_{season}_{j:03d}"
  133|             keys.append(key)
  134|             n_disp = sum(1 for e in w["events"] if e["state_to"] == "DISPLACEMENT")
  135|             n_exp = sum(1 for e in w["events"] if e["state_to"] == "EXPANSION")
  136|             shots[key] = {
  137|                 "name": key,
  138|                 "symbol": "OANDA:XAUUSD",
  139|                 "interval": "15",
  140|                 "clock": "broker",
  141|                 "start": _strip(rows[w["start_i"]]["_ts"]),
  142|                 "end": _strip(rows[w["end_i"]]["_ts"]),
  143|                 "note": (
  144|                     f"P-VSTATE-02 {season} tile {j + 1}/{len(wins)}. "
  145|                     f"{w['end_i'] - w['start_i'] + 1} bars. "
  146|                     f"DISP={n_disp} EXP={n_exp}. Live-market edges from "
  147|                     f"data/mt5/XAUUSD_M15.csv. Do not loosen frame_shot."
  148|                 ),
  149|             }
  150|         flat = [e for w in wins for e in w["events"]]
  151|         step = max(1, len(flat) // 8)
  152|         seen: set[str] = set()
  153|         for e in flat[::step][:8]:
  154|             t = _strip(e["ts"])
  155|             if t in seen:
  156|                 continue
  157|             seen.add(t)
  158|             anchors.append({
  159|                 "event": e["state_to"],
  160|                 "time": t,
  161|                 "status": "CURRENT",
  162|                 "detail": f"clock-anchor {season}",
  163|             })
  164|         plan = {
  165|             "_clock": (
  166|                 f"Single US-DST season {season}. calibrate_clock runs once. "
  167|                 "Do not merge with another season (F-066)."
  168|             ),
  169|             "engine_csv": "data/mt5/XAUUSD_M15.csv",
  170|             "presets": {
  171|                 season: {
  172|                     "description": f"P-VSTATE-02 Option A {season}",
  173|                     "shots": keys,
  174|                 }
  175|             },
  176|             "shots": shots,
  177|             "engine_events": anchors,
  178|             "engine_events_provenance": {
  179|                 "source_run": str(EVENTS.relative_to(ROOT).as_posix()),
  180|                 "status": "CURRENT",
  181|                 "note": "Clock anchors only. Item ground truth is the events JSONL.",
  182|             },
  183|         }
  184|         dest = OUT.parent / f"disp_exp_{season}.json"
  185|         dest.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
  186|         nd = sum(1 for e in flat if e["state_to"] == "DISPLACEMENT")
  187|         ne = sum(1 for e in flat if e["state_to"] == "EXPANSION")
  188|         print(f"  {season}: {len(wins)} shots  DISP={nd} EXP={ne}  -> {dest.name}")
  189|         index["seasons"][season] = {
  190|             "plan": str(dest.relative_to(ROOT).as_posix()),
  191|             "preset": season,
  192|             "n_shots": len(wins),
  193|             "n_disp": nd,
  194|             "n_exp": ne,
  195|         }
  196| 
  197|     index_path = OUT.parent / "disp_exp_index.json"
  198|     index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
  199|     print(f"wrote {index_path}")
  200|     return 0

### tools.tv_forensic.build_disp_exp_plan:_season_key  (tools/tv_forensic/build_disp_exp_plan.py:48-55)
   48| def _season_key(ts: datetime) -> str:
   49|     dst = _in_us_dst(ts)
   50|     y = ts.year
   51|     if dst:
   52|         return f"summer_{y}"
   53|     if ts.month >= 11:
   54|         return f"winter_{y}_{str(y + 1)[2:]}"
   55|     return f"winter_{y - 1}_{str(y)[2:]}"
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): _in_us_dst, _strip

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


============================== PACKET D-0679 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0679 (tier D) - root tools.tv_forensic.capture_tv:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _event_belongs_to_shot -> RunClock.epoch [i] -> TVBridge.available [i]
- Called from: tools.tv_forensic.capture_tv:build_events, tools.tv_forensic.capture_tv:main, tools.tv_forensic.measure_corpus_clock:main
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.capture_tv:_event_belongs_to_shot  (tools/tv_forensic/capture_tv.py:252-263)
  252| def _event_belongs_to_shot(ev: dict, shot: Shot, plan: dict) -> bool:
  253|     """Optional per-event 'shots' list keeps a pack from drawing every episode
  254|     on every frame. Untagged events stay on every shot (backward compatible)."""
  255|     allowed = ev.get("shots")
  256|     if not allowed:
  257|         return True
  258|     keys = {shot.name}
  259|     for k, spec in plan.get("shots", {}).items():
  260|         if spec.get("name") == shot.name:
  261|             keys.add(k)
  262|             break
  263|     return bool(keys & set(allowed))
TRIVIAL (omitted, <= 4 lines): RunClock.epoch, TVBridge.available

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


============================== PACKET D-0686 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0686 (tier D) - root tools.tv_forensic.capture_tv:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TVBridge.wait_for_chart -> calibrate_clock [i] -> TVBridge.setup [i] -> TVBridge.load_history [i] -> run_shot [i] -> frame_shot -> _iso -> build_events
- Called from: tools.tv_forensic.capture_tv:main, tools.tv_forensic.capture_tv:open_chart, tools.tv_forensic.measure_corpus_clock:main
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.capture_tv:calibrate_clock  (tools/tv_forensic/capture_tv.py:99-169)
   99| def calibrate_clock(
  100|     bridge: TVBridge, plan: dict, engine_bars: dict, symbol: str
  101| ) -> RunClock:
  102|     """Resolve broker->UTC once per run, on M15, against known engine bars.
  103| 
  104|     Offset resolution needs M15 TradingView bars to compare with M15 engine bars,
  105|     so it always runs at 15m even when the shots are 4H. All shots in a pack sit
  106|     within days of each other, so one resolution covers them.
  107|     """
  108|     # D-4 (semantic + screenshot layer review, 2026-08-16): this used to build the
  109|     # candidate anchor list, silently filter to those present in engine_bars, and
  110|     # move on -- one surviving anchor out of nineteen was enough to pass, with
  111|     # zero record of which anchors were dropped or why. Validate every declared
  112|     # event first (time AND level, where checkable) and report drops explicitly.
  113|     problems = ed.validate_engine_events(plan["engine_events"], engine_bars)
  114|     if problems:
  115|         print(f"  engine_events validation: {len(problems)} problem(s) found:")
  116|         for p in problems:
  117|             print(f"    [{p['problem']}] {p['event']} @ {p['time']}: {p['detail']}")
  118| 
  119|     all_times = [e["time"] for e in plan["engine_events"]]
  120|     anchors_all = [
  121|         datetime.strptime(e["time"], "%Y-%m-%d %H:%M") for e in plan["engine_events"]
  122|     ]
  123|     dropped = [(t, a) for t, a in zip(all_times, anchors_all) if a not in engine_bars]
  124|     if dropped:
  125|         print(f"  {len(dropped)}/{len(anchors_all)} engine_events anchor(s) not "
  126|               f"found in the engine CSV, dropped from clock calibration:")
  127|         for t, _ in dropped:
  128|             print(f"    {t}")
  129|     anchors = [a for a in anchors_all if a in engine_bars]
  130|     if not anchors:
  131|         raise SystemExit(
  132|             "None of the engine_events timestamps exist in the engine CSV; "
  133|             "cannot calibrate the clock."
  134|         )
  135| 
  136|     lo, hi = min(anchors) - CLOCK_PAD, max(anchors) + CLOCK_PAD
  137|     print(f"  calibrating clock on {len(anchors)} anchors "
  138|           f"({lo:%Y-%m-%d %H:%M} .. {hi:%Y-%m-%d %H:%M} broker, padded)")
  139| 
  140|     bridge.setup(symbol, "15")
  141|     lo_epoch = int(lo.replace(tzinfo=timezone.utc).timestamp())
  142|     hi_epoch = int(hi.replace(tzinfo=timezone.utc).timestamp())
  143|     bridge.load_history(lo_epoch)
  144|     bridge.frame(lo_epoch, hi_epoch)
  145| 
  146|     snap = bridge.snapshot()
  147|     result = ed.resolve_offset(engine_bars, snap.bars_by_epoch, anchors)
  148| 
  149|     # D-2 (semantic + screenshot layer review, 2026-08-16): `runner_up_hours`/
  150|     # `runner_up_error` are None when only one candidate offset scored at all —
  151|     # `:+d`/`:.3f` on None raised an obscure TypeError here instead of the clear
  152|     # refusal message the code intends. Format defensively either way.
  153|     runner_up_str = (
  154|         f"{result.runner_up_hours:+d} @ {result.runner_up_error:.3f}"
  155|         if result.runner_up_hours is not None
  156|         else "none (only one candidate offset produced any TradingView match)"
  157|     )
  158|     print(f"  offset = UTC{result.hours:+d}  "
  159|           f"mean|err| {result.error:.3f}  "
  160|           f"runner-up {runner_up_str}")
  161| 
  162|     if not result.decisive:
  163|         raise SystemExit(
  164|             f"Clock resolution is not decisive (best {result.error:.3f} at "
  165|             f"{result.hours:+d}h, runner-up {runner_up_str}). Refusing to guess — "
  166|             "a wrong offset is exactly how shot 04 came to mark candles that "
  167|             "were not in frame."
  168|         )
  169|     return RunClock(result.hours, result.as_dict())

### tools.tv_forensic.tv_bridge:TVBridge.setup  (tools/tv_forensic/tv_bridge.py:188-193)
  188|     def setup(self, symbol: str, resolution: str, timezone: str = "Etc/UTC") -> dict:
  189|         res = self.page.evaluate(_SETUP, [symbol, str(resolution), timezone])
  190|         if not res.get("ok"):
  191|             raise RuntimeError(f"chart setup failed: {res.get('error')}")
  192|         self.wait_for_chart()
  193|         return res

### tools.tv_forensic.tv_bridge:TVBridge.load_history  (tools/tv_forensic/tv_bridge.py:195-205)
  195|     def load_history(self, target_epoch: int, max_pulls: int = 30) -> dict:
  196|         res: dict[str, Any] = self.page.evaluate(
  197|             _LOAD_HISTORY, [int(target_epoch), int(max_pulls)]
  198|         )
  199|         if not res.get("reached"):
  200|             raise RuntimeError(
  201|                 f"history only reaches {res.get('first')}, need {target_epoch} "
  202|                 f"(after {res.get('pulls')} pulls, {res.get('size')} bars). "
  203|                 "The window may predate what this feed serves."
  204|             )
  205|         return res

### tools.tv_forensic.capture_tv:run_shot  (tools/tv_forensic/capture_tv.py:447-513)
  447| def run_shot(
  448|     bridge: TVBridge,
  449|     shot: Shot,
  450|     clock: RunClock,
  451|     plan: dict,
  452|     engine_bars: dict,
  453|     out_dir: Path,
  454|     via_ui: bool,
  455| ) -> Path:
  456|     print(f"\n--- {shot.name} ---")
  457|     print(f"    {shot.symbol}  {shot.interval}  "
  458|           f"{shot.start} -> {shot.end}  ({shot.clock} clock)")
  459|     if shot.note:
  460|         print(f"    {shot.note}")
  461| 
  462|     framed = frame_shot(bridge, shot, clock, via_ui)
  463|     snap = framed.pop("_snapshot")
  464| 
  465|     ui.dismiss_overlays(bridge.page)
  466|     bridge.page.wait_for_timeout(900)
  467| 
  468|     dest = out_dir / f"{shot.name}.png"
  469|     dest.parent.mkdir(parents=True, exist_ok=True)
  470|     bridge.page.screenshot(path=str(dest), full_page=False)
  471| 
  472|     events = build_events(plan, snap, clock, engine_bars, shot.interval, shot=shot)
  473|     in_frame = sum(1 for e in events if e["in_frame"])
  474| 
  475|     payload = {
  476|         "shot": asdict(shot),
  477|         "saved": dest.name,
  478|         "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  479|         "page_url": bridge.page.url,
  480|         "clock": {"basis": "broker->utc", "offset_hours": clock.offset_hours,
  481|                   **clock.evidence},
  482|         "window": {k: framed[k] for k in ("requested", "achieved", "framing")},
  483|         "plot": {
  484|             "rect": snap.rect,
  485|             "bar_spacing": snap.bar_spacing,
  486|             "visible_price_range": snap.visible_price_range,
  487|             "price_calibration": snap.price_calibration,
  488|         },
  489|         "bars": snap.bars,
  490|         "engine_events": events,
  491|         "engine_events_provenance": plan.get("engine_events_provenance"),
  492|     }
  493| 
  494|     payload["engine_vs_tv"] = build_engine_vs_tv(
  495|         shot, engine_bars, snap.bars_by_epoch, clock.offset_hours
  496|     )
  497|     ev = payload["engine_vs_tv"]
  498|     if ev["status"] in ("OK", "DIVERGENT"):
  499|         s = ev["summary"]
  500|         print(f"    bars {len(snap.bars)}  events in frame {in_frame}/{len(events)}  "
  501|               f"diff mean|err| {s['mean_abs_error']} max {s['max_abs_error']} "
  502|               f"divergent {s['divergent']}"
  503|               + (f"  [DIVERGENT: {s['divergent']}/{s['compared']}]"
  504|                  if s["divergent"] > 0 else ""))
  505|     else:
  506|         print(f"    bars {len(snap.bars)}  events in frame {in_frame}/{len(events)} "
  507|               f"(engine_vs_tv.status={ev['status']}: {ev.get('reason', '')[:80]})")
  508| 
  509|     dest.with_suffix(".json").write_text(
  510|         json.dumps(payload, indent=2), encoding="utf-8"
  511|     )
  512|     print(f"    saved {dest}")
  513|     return dest

### tools.tv_forensic.capture_tv:frame_shot  (tools/tv_forensic/capture_tv.py:175-245)
  175| def frame_shot(bridge: TVBridge, shot: Shot, clock: RunClock, via_ui: bool) -> dict:
  176|     """Put the requested window on screen and prove the chart honoured it."""
  177|     start_b, end_b = shot.parsed("start"), shot.parsed("end")
  178|     if shot.clock == "broker":
  179|         start_u, end_u = clock.to_utc(start_b), clock.to_utc(end_b)
  180|     elif shot.clock == "utc":
  181|         start_u, end_u = start_b, end_b
  182|     else:
  183|         raise SystemExit(f"{shot.name}: unknown clock {shot.clock!r} (use broker|utc)")
  184| 
  185|     from_epoch = int(start_u.replace(tzinfo=timezone.utc).timestamp())
  186|     to_epoch = int(end_u.replace(tzinfo=timezone.utc).timestamp())
  187| 
  188|     bridge.setup(shot.symbol, shot.interval)
  189|     bridge.load_history(from_epoch)
  190| 
  191|     if via_ui:
  192|         ui.set_custom_range(
  193|             bridge.page, start_u.strftime("%Y-%m-%d %H:%M"), end_u.strftime("%Y-%m-%d %H:%M")
  194|         )
  195|         framed = {"method": "ui"}
  196|     else:
  197|         framed = bridge.frame(from_epoch, to_epoch)
  198|         framed["method"] = "api"
  199| 
  200|     snap = bridge.snapshot()
  201|     achieved_from = snap.visible_range["from"]
  202|     achieved_to = snap.visible_range["to"]
  203| 
  204|     # One bar of slack: zoomToBarsRange snaps to bar boundaries.
  205|     #
  206|     # D-9 (semantic + screenshot layer review, 2026-08-16): this used to only
  207|     # check the NARROW-frame direction (achieved window smaller than requested).
  208|     # tv_bridge.py's own docstring documents that the object-form
  209|     # `zoomToBarsRange({from, to})` call can silently no-op, leaving the chart
  210|     # showing whatever it already had — which can be a month or more WIDER than
  211|     # requested on either side. A too-narrow frame was caught; a too-wide one
  212|     # (the no-op signature) passed silently. The assertion is now two-sided.
  213|     slack = BAR_SECONDS.get(str(shot.interval), 900)
  214|     too_narrow = achieved_from > from_epoch + slack or achieved_to < to_epoch - slack
  215|     too_wide = achieved_from < from_epoch - slack or achieved_to > to_epoch + slack
  216|     if too_narrow or too_wide:
  217|         kind = "NARROWER" if too_narrow else "WIDER"
  218|         raise RuntimeError(
  219|             f"{shot.name}: chart framed "
  220|             f"{_iso(achieved_from)}..{_iso(achieved_to)} but "
  221|             f"{_iso(from_epoch)}..{_iso(to_epoch)} was requested "
  222|             f"(achieved window is {kind} than requested beyond the {slack}s slack"
  223|             + (" — possible zoomToBarsRange no-op, see tv_bridge.py's docstring)"
  224|                if too_wide else ")")
  225|         )
  226| 
  227|     return {
  228|         "requested": {
  229|             "clock": shot.clock,
  230|             "start": shot.start,
  231|             "end": shot.end,
  232|             "start_utc": start_u.strftime("%Y-%m-%d %H:%M"),
  233|             "end_utc": end_u.strftime("%Y-%m-%d %H:%M"),
  234|             "start_epoch": from_epoch,
  235|             "end_epoch": to_epoch,
  236|         },
  237|         "achieved": {
  238|             "start_utc": _iso(achieved_from),
  239|             "end_utc": _iso(achieved_to),
  240|             "start_epoch": achieved_from,
  241|             "end_epoch": achieved_to,
  242|         },
  243|         "framing": framed,
  244|         "_snapshot": snap,
  245|     }

### tools.tv_forensic.capture_tv:build_events  (tools/tv_forensic/capture_tv.py:266-341)
  266| def build_events(
  267|     plan: dict, snap, clock: RunClock, engine_bars: dict, interval: str,
  268|     shot: Shot | None = None,
  269| ) -> list[dict]:
  270|     """Locate each engine event on the captured frame — or mark it absent.
  271| 
  272|     Events carry M15 timestamps, so on a coarser chart an event lands *inside* a
  273|     candle rather than on its open. Match the containing bar: on M15 that is the
  274|     exact bar, on 4H it is the candle the event happened within.
  275| 
  276|     An event with no containing bar on screen gets x=None and in_frame=False, and
  277|     annotate.py refuses to draw it. The old annotator clamped such events to the
  278|     left edge with max(PLOT_LEFT + 1, ...), which is how an off-window event came
  279|     to look like an on-window one.
  280|     """
  281|     span = BAR_SECONDS.get(str(interval), 900)
  282|     ordered = sorted(snap.bars, key=lambda b: b["t"])
  283| 
  284|     def containing(epoch: int) -> dict | None:
  285|         lo, hi = 0, len(ordered) - 1
  286|         found = None
  287|         while lo <= hi:  # rightmost bar whose open <= epoch
  288|             mid = (lo + hi) // 2
  289|             if ordered[mid]["t"] <= epoch:
  290|                 found = ordered[mid]
  291|                 lo = mid + 1
  292|             else:
  293|                 hi = mid - 1
  294|         if found is None or epoch >= found["t"] + span:
  295|             return None
  296|         return found
  297| 
  298|     out = []
  299|     for ev in plan["engine_events"]:
  300|         if shot is not None and not _event_belongs_to_shot(ev, shot, plan):
  301|             continue
  302|         broker = datetime.strptime(ev["time"], "%Y-%m-%d %H:%M")
  303|         epoch = clock.epoch(broker)
  304|         bar = containing(epoch)
  305|         eng = engine_bars.get(broker)
  306|         rec = {
  307|             # Resolved through engine_data so BOTH plan schemas work: the
  308|             # hand-transcribed pack names an entry `event`, the fresh-month
  309|             # plan names it `label`. The OUTPUT key stays `event` -- annotate.py
  310|             # reads it in a dozen places as the drawn mark's label, so the
  311|             # normalisation belongs on the input, not on this record.
  312|             "event": ed.require_event_name(ev),
  313|             "broker": ev["time"],
  314|             "utc": _iso(epoch),
  315|             "epoch": epoch,
  316|             "detail": ev.get("detail", ""),
  317|             "color": ev.get("color", [30, 30, 30]),
  318|             "level": ev.get("level"),
  319|             # Carried through, not acted on: the fresh plan tags its entries
  320|             # CLOCK_ANCHOR and declares them "not CRT events". Filtering them
  321|             # out of the drawn set is a behaviour decision, not part of this fix.
  322|             "kind": ev.get("kind"),
  323|             # CURRENT = the live engine still emits this; SUPERSEDED = it was in the
  324|             # source run but a later contract (e.g. F-074) removed it.
  325|             "status": ev.get("status", "CURRENT"),
  326|             "in_frame": bar is not None,
  327|             "x": round(bar["x"], 2) if bar else None,
  328|             "engine_ohlc": (
  329|                 {"O": eng.o, "H": eng.h, "L": eng.l, "C": eng.c} if eng else None
  330|             ),
  331|             "tv_ohlc": (
  332|                 {"O": bar["o"], "H": bar["h"], "L": bar["l"], "C": bar["c"]}
  333|                 if bar
  334|                 else None
  335|             ),
  336|             # On a coarser chart the mapped candle opens before the event.
  337|             "tv_bar_open_utc": _iso(bar["t"]) if bar else None,
  338|             "exact_bar": bool(bar and int(bar["t"]) == epoch),
  339|         }
  340|         out.append(rec)
  341|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- tools.tv_forensic.capture_tv:build_engine_vs_tv  tools/tv_forensic/capture_tv.py:344  `def build_engine_vs_tv(`  - The engine-vs-TradingView reconciliation block for one shot's sidecar.
- tools.tv_forensic.capture_tv:Shot.parsed  tools/tv_forensic/capture_tv.py:66  `def parsed(self, which: str) -> datetime:`
- tools.tv_forensic.capture_tv:_event_belongs_to_shot  tools/tv_forensic/capture_tv.py:252  `def _event_belongs_to_shot(ev: dict, shot: Shot, plan: dict) -> bool:`  - Optional per-event 'shots' list keeps a pack from drawing every episode
- tools.tv_forensic.capture_tv:RunClock.epoch  tools/tv_forensic/capture_tv.py:80  `def epoch(self, broker: datetime) -> int:`
TRIVIAL (omitted, <= 4 lines): TVBridge.wait_for_chart, _iso

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], ?.evaluate[10], ?.frame[2], ?.snapshot[3], ?.to_utc[2]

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


============================== PACKET D-0681 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0681 (tier D) - root tools.tv_forensic.engine_data:Bar.ohlc
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Bar.ohlc -> OffsetResult.decisive [i] -> OffsetResult.as_dict [i] -> require_event_name [i] -> event_name -> validate_engine_events [i] -> load_engine_bars [i] -> from_utc_epoch [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.engine_data:OffsetResult.decisive  (tools/tv_forensic/engine_data.py:51-80)
   51|     def decisive(self) -> bool:
   52|         # D-2 (semantic + screenshot layer review, 2026-08-16): the mean-error
   53|         # comparison below is computed over however many anchors each candidate
   54|         # offset happened to match (`resolve_offset` silently drops an anchor for
   55|         # a candidate when no TV bar exists at that candidate's epoch). A
   56|         # candidate that keeps only its 2 luckiest anchors can out-mean the true
   57|         # offset averaging over all 19 -- `matched` was already tracked into
   58|         # `ranked` but never fed into this decision. Require the winner to have
   59|         # matched every USABLE anchor before its mean is trusted at all; this is
   60|         # checked first and fails closed (not decisive) if it doesn't hold,
   61|         # regardless of how good the mean error looks.
   62|         if self.ranked:
   63|             n_usable = len(self.anchors)
   64|             winner_matched = self.ranked[0].get("anchors_matched")
   65|             if n_usable and winner_matched != n_usable:
   66|                 return False
   67|         else:
   68|             # No ranked detail at all (e.g. constructed directly, not via
   69|             # resolve_offset) -- nothing to verify the winner against. Fail
   70|             # closed rather than assume the anchor floor was met.
   71|             return False
   72| 
   73|         if self.error > MATCH_TOLERANCE:
   74|             return False
   75|         if self.runner_up_error is None:
   76|             # D-2: a single scored candidate ruled nothing out by comparison.
   77|             # It no longer wins automatically -- the anchor-floor check above is
   78|             # now the ONLY evidence for this case, and it already ran.
   79|             return True
   80|         return self.runner_up_error >= self.error * DECISIVE_RATIO

### tools.tv_forensic.engine_data:OffsetResult.as_dict  (tools/tv_forensic/engine_data.py:82-95)
   82|     def as_dict(self) -> dict:
   83|         return {
   84|             "resolved_offset_hours": self.hours,
   85|             "match_error": round(self.error, 4),
   86|             "runner_up_hours": self.runner_up_hours,
   87|             "runner_up_error": (
   88|                 round(self.runner_up_error, 4)
   89|                 if self.runner_up_error is not None
   90|                 else None
   91|             ),
   92|             "decisive": self.decisive,
   93|             "anchors": self.anchors,
   94|             "ranked": self.ranked[:5],
   95|         }

### tools.tv_forensic.engine_data:require_event_name  (tools/tv_forensic/engine_data.py:134-149)
  134| def require_event_name(ev: dict) -> str:
  135|     """Strict form, for the emit path.
  136| 
  137|     A plan entry with no usable name is a malformed plan, and it must fail
  138|     closed saying WHICH entry -- a bare KeyError at the call site names the
  139|     missing key but not the record, which is how the fresh month's plan crashed
  140|     capture_tv 200 lines after the pre-flight had already walked the same list.
  141|     """
  142|     name = event_name(ev)
  143|     if name is None:
  144|         raise ValueError(
  145|             "engine_events entry carries no name: expected one of "
  146|             f"{list(_NAME_KEYS)}, got keys {sorted(ev)} "
  147|             f"(time={ev.get('time')!r}, kind={ev.get('kind')!r})"
  148|         )
  149|     return name

### tools.tv_forensic.engine_data:event_name  (tools/tv_forensic/engine_data.py:122-131)
  122| def event_name(ev: dict) -> str | None:
  123|     """Resolve a plan entry's name across both shot_plan schemas.
  124| 
  125|     Tolerant: returns None rather than raising, so validate_engine_events keeps
  126|     its never-raises contract and can report an unnamed entry as a problem."""
  127|     for key in _NAME_KEYS:
  128|         value = ev.get(key)
  129|         if isinstance(value, str) and value.strip():
  130|             return value.strip()
  131|     return None

### tools.tv_forensic.engine_data:validate_engine_events  (tools/tv_forensic/engine_data.py:152-205)
  152| def validate_engine_events(
  153|     events: list[dict], engine_bars: dict[datetime, "Bar"],
  154| ) -> list[dict]:
  155|     """Cross-check every engine_events entry's `time` and `level` against the
  156|     engine CSV. Returns a list of problems (empty = clean); never raises --
  157|     callers decide whether a problem is fatal."""
  158|     problems: list[dict] = []
  159|     for ev in events:
  160|         # Resolved once per entry so every problem row below NAMES its entry.
  161|         # Reporting `None` (which is what a bare ev.get("event") does to a
  162|         # `label`-schema plan) tells a caller that something is wrong but not
  163|         # which of 12 anchors it was -- the silent-gap class F-079 exists for.
  164|         name = event_name(ev)
  165|         if name is None:
  166|             problems.append({
  167|                 "event": None, "time": ev.get("time"),
  168|                 "problem": "UNNAMED_EVENT",
  169|                 "detail": (
  170|                     f"no {' / '.join(_NAME_KEYS)} key; keys present: {sorted(ev)}"
  171|                 ),
  172|             })
  173|             continue
  174|         try:
  175|             ts = datetime.strptime(ev["time"], "%Y-%m-%d %H:%M")
  176|         except (KeyError, ValueError) as exc:
  177|             problems.append({
  178|                 "event": name, "time": ev.get("time"),
  179|                 "problem": "UNPARSEABLE_TIME", "detail": str(exc),
  180|             })
  181|             continue
  182|         bar = engine_bars.get(ts)
  183|         if bar is None:
  184|             problems.append({
  185|                 "event": name, "time": ev["time"],
  186|                 "problem": "MISSING_BAR",
  187|                 "detail": f"no engine bar at {ev['time']} broker time",
  188|             })
  189|             continue
  190|         level = ev.get("level")
  191|         if level is None:
  192|             continue
  193|         if name in _CROSS_TIMEFRAME_EVENTS:
  194|             continue  # exempted, not skipped silently -- see module note above
  195|         lo, hi = min(bar.o, bar.h, bar.l, bar.c), max(bar.o, bar.h, bar.l, bar.c)
  196|         if not (lo <= level <= hi):
  197|             problems.append({
  198|                 "event": name, "time": ev["time"],
  199|                 "problem": "LEVEL_OUT_OF_RANGE",
  200|                 "detail": (
  201|                     f"level={level} outside this bar's O/H/L/C envelope "
  202|                     f"[{lo}, {hi}] (O={bar.o} H={bar.h} L={bar.l} C={bar.c})"
  203|                 ),
  204|             })
  205|     return problems

### tools.tv_forensic.engine_data:load_engine_bars  (tools/tv_forensic/engine_data.py:208-234)
  208| def load_engine_bars(csv_path: Path | str = DEFAULT_CSV) -> dict[datetime, Bar]:
  209|     path = Path(csv_path)
  210|     if not path.exists():
  211|         raise FileNotFoundError(
  212|             f"engine bar CSV not found: {path}. "
  213|             "Jul/Aug 2026 lives in data/XAUUSD_M15.csv (data/mt5/ ends 2026-05-21)."
  214|         )
  215|     out: dict[datetime, Bar] = {}
  216|     with path.open(encoding="utf-8") as fh:
  217|         header = fh.readline()
  218|         if not header.lower().startswith("timestamp"):
  219|             raise ValueError(f"unexpected header in {path}: {header!r}")
  220|         for line in fh:
  221|             line = line.strip()
  222|             if not line:
  223|                 continue
  224|             parts = line.split(",")
  225|             ts = datetime.strptime(parts[0], "%Y-%m-%d %H:%M:%S")
  226|             out[ts] = Bar(
  227|                 ts,
  228|                 float(parts[1]),
  229|                 float(parts[2]),
  230|                 float(parts[3]),
  231|                 float(parts[4]),
  232|                 float(parts[5]) if len(parts) > 5 else 0.0,
  233|             )
  234|     return out
TRIVIAL (omitted, <= 4 lines): Bar.ohlc, from_utc_epoch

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


============================== PACKET D-0682 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0682 (tier D) - root tools.tv_forensic.engine_data:resolve_offset
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): resolve_offset -> diff_table [i] -> to_utc_epoch -> _l1 -> summarize_diff [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic.engine_data:resolve_offset  (tools/tv_forensic/engine_data.py:251-298)
  251| def resolve_offset(
  252|     engine_bars: dict[datetime, Bar],
  253|     tv_by_epoch: dict[int, dict],
  254|     anchors: list[datetime],
  255|     candidates: range = range(-12, 13),
  256| ) -> OffsetResult:
  257|     """Find the broker->UTC offset whose OHLC actually matches, and prove it is decisive."""
  258|     usable = [a for a in anchors if a in engine_bars]
  259|     if not usable:
  260|         raise ValueError(
  261|             "no anchor timestamps found in the engine CSV; cannot resolve the clock"
  262|         )
  263| 
  264|     scored: list[tuple[float, int, int]] = []
  265|     for hours in candidates:
  266|         total, matched = 0.0, 0
  267|         for anchor in usable:
  268|             tv = tv_by_epoch.get(to_utc_epoch(anchor, hours))
  269|             if tv is None:
  270|                 continue
  271|             total += _l1(
  272|                 engine_bars[anchor].ohlc(), (tv["o"], tv["h"], tv["l"], tv["c"])
  273|             )
  274|             matched += 1
  275|         if matched:
  276|             scored.append((total / matched, hours, matched))
  277| 
  278|     if not scored:
  279|         raise ValueError(
  280|             "no candidate offset produced a TradingView bar to compare against; "
  281|             "the loaded window probably does not cover these timestamps"
  282|         )
  283| 
  284|     scored.sort(key=lambda row: row[0])
  285|     best_err, best_hours, _ = scored[0]
  286|     runner = scored[1] if len(scored) > 1 else None
  287| 
  288|     return OffsetResult(
  289|         hours=best_hours,
  290|         error=best_err,
  291|         runner_up_hours=runner[1] if runner else None,
  292|         runner_up_error=runner[0] if runner else None,
  293|         anchors=[a.strftime("%Y-%m-%d %H:%M") for a in usable],
  294|         ranked=[
  295|             {"offset_hours": h, "mean_abs_error": round(e, 4), "anchors_matched": n}
  296|             for e, h, n in scored
  297|         ],
  298|     )

### tools.tv_forensic.engine_data:diff_table  (tools/tv_forensic/engine_data.py:301-378)
  301| def diff_table(
  302|     engine_bars: dict[datetime, Bar],
  303|     tv_by_epoch: dict[int, dict],
  304|     offset_hours: int,
  305|     start_broker: datetime,
  306|     end_broker: datetime,
  307|     step_minutes: int = 15,
  308|     record_missing_engine: bool = False,
  309| ) -> list[dict]:
  310|     """Per-bar engine vs TradingView comparison across the window.
  311| 
  312|     `step_minutes` is the bar period of BOTH sides. It defaults to 15 so every
  313|     existing M15 caller is unchanged; an HTF caller passes the aggregated bars
  314|     (see `htf_bars.aggregate_engine_bars` — aggregation is NOT done here, per
  315|     the module note above) together with their step.
  316| 
  317|     `record_missing_engine` emits an explicit `NO_ENGINE_BAR` row where the
  318|     window extends past the corpus instead of skipping the slot. Default False
  319|     keeps every existing M15 sidecar byte-identical (an M15 window routinely
  320|     spans weekends, where a skipped slot is correct and a row would be noise).
  321|     Callers whose window can start BEFORE the corpus does — `01_h4_july_macro`
  322|     asks for Jul 1 while `data/XAUUSD_M15.csv` starts Jul 7 — pass True so the
  323|     uncovered span is counted in the denominator rather than quietly dropped.
  324|     """
  325|     rows = []
  326|     cursor = start_broker
  327|     step = timedelta(minutes=step_minutes)
  328|     while cursor <= end_broker:
  329|         eng = engine_bars.get(cursor)
  330|         if eng is None and record_missing_engine:
  331|             # Look TV up even though the engine side is empty: a slot where the
  332|             # engine has no bar but TradingView does is a real one-sided gap,
  333|             # and recording `tv: None` without checking would assert an absence
  334|             # that was never measured (the D-1 failure class, one layer down).
  335|             epoch = to_utc_epoch(cursor, offset_hours)
  336|             tv = tv_by_epoch.get(epoch)
  337|             rows.append({
  338|                 "broker": cursor.strftime("%Y-%m-%d %H:%M"),
  339|                 "utc": datetime.fromtimestamp(epoch, tz=timezone.utc).strftime(
  340|                     "%Y-%m-%d %H:%M"
  341|                 ),
  342|                 "engine": None,
  343|                 "tv": (
  344|                     None if tv is None
  345|                     else {"O": tv["o"], "H": tv["h"], "L": tv["l"], "C": tv["c"]}
  346|                 ),
  347|                 "status": "NO_ENGINE_BAR" if tv is None else "ENGINE_BAR_MISSING_TV_HAS_ONE",
  348|             })
  349|         if eng is not None:
  350|             epoch = to_utc_epoch(cursor, offset_hours)
  351|             tv = tv_by_epoch.get(epoch)
  352|             row = {
  353|                 "broker": cursor.strftime("%Y-%m-%d %H:%M"),
  354|                 "utc": datetime.fromtimestamp(epoch, tz=timezone.utc).strftime(
  355|                     "%Y-%m-%d %H:%M"
  356|                 ),
  357|                 "engine": {"O": eng.o, "H": eng.h, "L": eng.l, "C": eng.c},
  358|             }
  359|             if tv is None:
  360|                 row["tv"] = None
  361|                 row["status"] = "NO_TV_BAR"
  362|             else:
  363|                 row["tv"] = {"O": tv["o"], "H": tv["h"], "L": tv["l"], "C": tv["c"]}
  364|                 row["delta"] = {
  365|                     "O": round(tv["o"] - eng.o, 4),
  366|                     "H": round(tv["h"] - eng.h, 4),
  367|                     "L": round(tv["l"] - eng.l, 4),
  368|                     "C": round(tv["c"] - eng.c, 4),
  369|                 }
  370|                 row["abs_error"] = round(
  371|                     _l1(eng.ohlc(), (tv["o"], tv["h"], tv["l"], tv["c"])), 4
  372|                 )
  373|                 row["status"] = (
  374|                     "OK" if row["abs_error"] <= MATCH_TOLERANCE else "DIVERGENT"
  375|                 )
  376|             rows.append(row)
  377|         cursor += step
  378|     return rows

### tools.tv_forensic.engine_data:summarize_diff  (tools/tv_forensic/engine_data.py:381-394)
  381| def summarize_diff(rows: list[dict]) -> dict:
  382|     scored = [r["abs_error"] for r in rows if r.get("abs_error") is not None]
  383|     return {
  384|         "bars": len(rows),
  385|         "compared": len(scored),
  386|         "missing_tv_bar": sum(1 for r in rows if r["status"] == "NO_TV_BAR"),
  387|         "missing_engine_bar": sum(1 for r in rows if r["status"] == "NO_ENGINE_BAR"),
  388|         "engine_gap_tv_has_bar": sum(
  389|             1 for r in rows if r["status"] == "ENGINE_BAR_MISSING_TV_HAS_ONE"
  390|         ),
  391|         "divergent": sum(1 for r in rows if r["status"] == "DIVERGENT"),
  392|         "mean_abs_error": round(sum(scored) / len(scored), 4) if scored else None,
  393|         "max_abs_error": round(max(scored), 4) if scored else None,
  394|     }
TRIVIAL (omitted, <= 4 lines): to_utc_epoch, _l1

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.ohlc[2]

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


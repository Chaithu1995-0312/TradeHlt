
============================== PACKET C-0081 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0081 (tier C) - root charts.crt_overlay:resolve_states
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): resolve_states -> unavailable -> run_spine_for_states -> _find_events_file -> track_from_events -> _parse_state_events -> _bar_positions -> _forward_fill
- Called from: charts.chart_api:chart_payload, scripts.analysis.render_chart:main, scripts.research.crt_occupancy_lib:verify_chart_parseable, scripts.research.parent_crt_pivotality_probe:run
KNOWN (already recorded - do NOT re-report these):
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 

CODE (only these functions are under review; STUBS are context only)
### charts.crt_overlay:resolve_states  (src/charts/crt_overlay.py:293-318)
  293| def resolve_states(
  294|     instrument: str,
  295|     csv_path: str | Path,
  296|     base_ts: Sequence[datetime],
  297|     version: Optional[str] = None,
  298| ) -> CRTTrack:
  299|     """Resolve the per-base-bar CRT track, degrading honestly on any failure.
  300| 
  301|     Runs the spine (via `run_spine_for_states`) to PRODUCE the events, then delegates
  302|     the parse/align/fill work to `track_from_events`. A caller that already holds a
  303|     run's events file should call `track_from_events` directly instead — this function
  304|     always (re)runs or reuses a spine-cache entry, never a caller-supplied run.
  305|     """
  306|     try:
  307|         import config_layer.production_config as _pc
  308|         ver = version or _pc.get_active_version()
  309|     except Exception as exc:                                     # noqa: BLE001
  310|         return unavailable(f"ACTIVE_VERSION unresolved ({exc})", len(base_ts))
  311| 
  312|     try:
  313|         events = run_spine_for_states(instrument, csv_path, ver)
  314|     except Exception as exc:                                     # noqa: BLE001
  315|         log.warning("CRT overlay: spine run failed (%s)", exc)
  316|         return unavailable(f"spine run failed ({type(exc).__name__}: {exc})", len(base_ts))
  317| 
  318|     return track_from_events(events, base_ts, ver)

### charts.crt_overlay:unavailable  (src/charts/crt_overlay.py:66-74)
   66| def unavailable(reason: str, n_bars: int) -> CRTTrack:
   67|     """A track that honestly says nothing. Never fabricates a state."""
   68|     return CRTTrack(
   69|         states=[CRT_UNAVAILABLE] * n_bars,
   70|         source=f"UNAVAILABLE:{reason}",
   71|         version=None,
   72|         transitions=0,
   73|         offset=None,
   74|     )

### charts.crt_overlay:run_spine_for_states  (src/charts/crt_overlay.py:206-259)
  206| def run_spine_for_states(
  207|     instrument: str,
  208|     csv_path: str | Path,
  209|     version: Optional[str] = None,
  210|     out_root: str | Path = CACHE_ROOT,
  211| ) -> Path:
  212|     """Run the real spine under `version` (default ACTIVE_VERSION); return events path.
  213| 
  214|     Reuses `ProductionSpineSource`'s established pattern: temporarily rebind the
  215|     module-global `PROD_VERSION` in BOTH modules that read it, run, restore in `finally`.
  216|     The governance pointer (`configs/production/ACTIVE_VERSION`) is never written.
  217|     """
  218|     import config_layer.production_config as _pc
  219|     import runtime.backtest_v2 as _bt
  220| 
  221|     ver = version or _pc.get_active_version()
  222|     out_dir = Path(out_root) / f"{instrument}__{ver}"
  223|     out_dir.mkdir(parents=True, exist_ok=True)
  224| 
  225|     existing = _find_events_file(out_dir, instrument)
  226|     if existing is not None:
  227|         log.info("CRT overlay: reusing cached spine events %s", existing)
  228|         return existing
  229| 
  230|     _pc_prev, _bt_prev = _pc.PROD_VERSION, _bt.PROD_VERSION
  231|     _crt = logging.getLogger("CRT")
  232|     _crt_prev = _crt.level
  233|     _crt.setLevel(logging.ERROR)     # spine is deterministic; silence its per-bar noise
  234|     try:
  235|         _pc.PROD_VERSION = ver
  236|         _bt.PROD_VERSION = ver
  237|         crt_cfg = _pc.load_prod_config_from_registry(ver, instrument)
  238|         cfg = _bt.BacktestConfig.from_prod_config(
  239|             instrument=instrument,
  240|             pip_size=_bt.MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
  241|             crt_config=crt_cfg,
  242|             scorer_mode="calibrated",
  243|             allow_router_crt_config=False,
  244|             strategy_id="",
  245|         )
  246|         loader = _bt.CandleLoader(str(csv_path), instrument)
  247|         runner = _bt.BacktestRunner(cfg, csv_path=str(csv_path),
  248|                                     overrides={"_chart_overlay": "1"})
  249|         runner.run(loader.stream(), loader.count(), str(out_dir))
  250|     finally:
  251|         _pc.PROD_VERSION = _pc_prev
  252|         _bt.PROD_VERSION = _bt_prev
  253|         _crt.setLevel(_crt_prev)
  254| 
  255|     events = _find_events_file(out_dir, instrument)
  256|     if events is None:
  257|         raise FileNotFoundError(
  258|             f"spine run produced no {instrument}_events.jsonl under {out_dir}")
  259|     return events

### charts.crt_overlay:track_from_events  (src/charts/crt_overlay.py:262-290)
  262| def track_from_events(
  263|     events_path: str | Path,
  264|     base_ts: Sequence[datetime],
  265|     version_label: str,
  266| ) -> CRTTrack:
  267|     """Build a CRTTrack from an ALREADY-PRODUCED `<INSTR>_events.jsonl`.
  268| 
  269|     Extracted from `resolve_states` (2026-09-10, CH-trade-chart-tab) so a caller that
  270|     already has a run's events file — the dashboard reading a selected run — never
  271|     triggers a fresh spine run to get it. `version_label` is provenance-only text
  272|     folded into `CRTTrack.source`; it is NOT re-validated against ACTIVE_VERSION here
  273|     (the run directory the events came from already pins that).
  274|     """
  275|     try:
  276|         evs = _parse_state_events(Path(events_path))
  277|         placed = _bar_positions(evs, base_ts)
  278|         states = _forward_fill(placed, len(base_ts))
  279|         diag = index_shift_diagnostic(evs, base_ts)
  280|     except Exception as exc:                                     # noqa: BLE001
  281|         log.warning("CRT overlay: alignment failed (%s)", exc)
  282|         return unavailable(f"alignment failed ({exc})", len(base_ts))
  283| 
  284|     return CRTTrack(
  285|         states=states,
  286|         source=f"RESOLVED:{version_label}",
  287|         version=version_label,
  288|         transitions=len(evs),
  289|         offset=diag.get("modal_shift"),
  290|     )

### charts.crt_overlay:_parse_state_events  (src/charts/crt_overlay.py:89-113)
   89| def _parse_state_events(events_path: Path) -> list[tuple[int, str, datetime]]:
   90|     """Extract (candle_index, state_to, timestamp) for every state-moving event.
   91| 
   92|     Preserves engine emission order (file position) so that when a RESET and a
   93|     STATE_TRANSITION land on the SAME bar, the engine decides which state the bar ends
   94|     in — rather than an arbitrary sort. `candle_index` is carried for DIAGNOSTICS ONLY;
   95|     the join key is the timestamp (see `_bar_positions`).
   96|     """
   97|     rows: list[tuple[int, str, datetime]] = []
   98|     with open(events_path, "r", encoding="utf-8") as f:
   99|         for line in f:
  100|             line = line.strip()
  101|             if not line or not any(k in line for k in _STATE_EVENTS):
  102|                 continue
  103|             try:
  104|                 rec = json.loads(line)
  105|             except json.JSONDecodeError:
  106|                 continue
  107|             if rec.get("event") not in _STATE_EVENTS:
  108|                 continue
  109|             ci, st, ts = rec.get("candle_index"), rec.get("state_to"), rec.get("timestamp")
  110|             if ci is None or not st or not ts:
  111|                 continue
  112|             rows.append((int(ci), str(st), datetime.fromisoformat(str(ts))))
  113|     return rows

### charts.crt_overlay:_bar_positions  (src/charts/crt_overlay.py:116-150)
  116| def _bar_positions(
  117|     events: Sequence[tuple[int, str, datetime]],
  118|     base_ts: Sequence[datetime],
  119| ) -> list[tuple[int, str]]:
  120|     """Map each event onto its base-bar position BY TIMESTAMP, preserving order.
  121| 
  122|     WHY TIMESTAMP AND NOT `candle_index` (measured 2026-08-22, XAUUSD /
  123|     `v2_htfcrt_2026_08`): the two event families do not share an index basis. All 2,382
  124|     STATE_TRANSITIONs sit at shift +62, and so do 2,766 RESETs — but **121 RESETs sit at
  125|     shift 0**, and every one of them is a `"Session gap detected"` reset (99 at ~2,955
  126|     min, i.e. weekends). So a single-offset model of this stream is FALSE, and demanding
  127|     unanimity on it (as this module first did) rejected the whole track and rendered
  128|     everything UNAVAILABLE.
  129| 
  130|     Timestamps carry no such ambiguity: they are unique per bar in the corpus and are
  131|     what the event actually happened on. Fails closed if any event timestamp is absent
  132|     from the base series — that is a wrong-corpus error, not an alignment detail.
  133|     """
  134|     if not events:
  135|         raise ValueError("no state events to align")
  136|     pos = {ts: i for i, ts in enumerate(base_ts)}
  137|     out: list[tuple[int, str]] = []
  138|     missing = 0
  139|     for _ci, st, ts in events:
  140|         i = pos.get(ts)
  141|         if i is None:
  142|             missing += 1
  143|             continue
  144|         out.append((i, st))
  145|     if missing:
  146|         raise ValueError(
  147|             f"alignment failed closed: {missing}/{len(events)} event timestamps are "
  148|             "absent from the base series (wrong corpus)."
  149|         )
  150|     return out

### charts.crt_overlay:_forward_fill  (src/charts/crt_overlay.py:180-196)
  180| def _forward_fill(placed: Sequence[tuple[int, str]], n_bars: int) -> list[str]:
  181|     """Hold each state from its bar until the next event. Causal.
  182| 
  183|     `placed` is `(bar_position, state)` in engine emission order (from `_bar_positions`).
  184|     Do NOT re-sort: same-bar RESET vs STATE_TRANSITION ordering is carried by emission
  185|     order, and sorting would discard it. Positions are non-decreasing already because the
  186|     engine emits chronologically.
  187|     """
  188|     states = [INITIAL_STATE] * n_bars
  189|     cur = INITIAL_STATE
  190|     ptr = 0
  191|     for i in range(n_bars):
  192|         while ptr < len(placed) and placed[ptr][0] <= i:
  193|             cur = placed[ptr][1]
  194|             ptr += 1
  195|         states[i] = cur
  196|     return states
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- charts.crt_overlay:index_shift_diagnostic  src/charts/crt_overlay.py:153  `def index_shift_diagnostic(`  - Report how `candle_index` relates to bar position. DIAGNOSTIC ONLY - never gates.
TRIVIAL (omitted, <= 4 lines): _find_events_file

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET C-0082 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0082 (tier C) - root charts.render:render_tiles
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): render_tiles -> mplfinance_available -> _render_png -> _state_runs -> _hex_for -> _title -> _render_svg
- Called from: scripts.analysis.render_chart:main

CODE (only these functions are under review; STUBS are context only)
### charts.render:render_tiles  (src/charts/render.py:240-271)
  240| def render_tiles(
  241|     series: ChartSeries,
  242|     out_dir: str | Path,
  243|     bars_per_tile: Optional[int] = None,
  244|     fmt: str = "png",
  245|     show_volume: bool = True,
  246| ) -> list[str]:
  247|     """Render `series` as one or more tiles. Returns the filenames written."""
  248|     out = Path(out_dir)
  249|     n = len(series.bars)
  250|     if n == 0:
  251|         return []
  252|     per = bars_per_tile or n
  253|     use_png = (fmt == "png") and mplfinance_available()
  254|     if fmt == "png" and not use_png:
  255|         log.warning("mplfinance unavailable - falling back to stdlib SVG")
  256| 
  257|     names: list[str] = []
  258|     tiles = (n + per - 1) // per
  259|     for t in range(tiles):
  260|         i0 = t * per
  261|         i1 = min(n - 1, i0 + per - 1)
  262|         ext = "png" if use_png else "svg"
  263|         name = f"chart_{series.timeframe}_{t + 1:02d}.{ext}"
  264|         target = out / name
  265|         if use_png:
  266|             _render_png(series, i0, i1, target, show_volume=show_volume)
  267|         else:
  268|             _render_svg(series, i0, i1, target)
  269|         names.append(name)
  270|         log.info("rendered %s (bars %d-%d)", name, i0, i1)
  271|     return names

### charts.render:mplfinance_available  (src/charts/render.py:35-40)
   35| def mplfinance_available() -> bool:
   36|     try:
   37|         import mplfinance  # noqa: F401
   38|         return True
   39|     except Exception:                                            # noqa: BLE001
   40|         return False

### charts.render:_render_png  (src/charts/render.py:88-156)
   88| def _render_png(series: ChartSeries, i0: int, i1: int, out_path: Path,
   89|                 show_volume: bool = True) -> Path:
   90|     import matplotlib
   91|     matplotlib.use("Agg")                      # headless; no display required
   92|     import matplotlib.patches as mpatches
   93|     import matplotlib.pyplot as plt
   94|     import mplfinance as mpf
   95|     import pandas as pd
   96| 
   97|     bars = series.bars[i0:i1 + 1]
   98|     states = series.crt_state[i0:i1 + 1]
   99| 
  100|     df = pd.DataFrame(
  101|         {
  102|             "Open":   [b.open for b in bars],
  103|             "High":   [b.high for b in bars],
  104|             "Low":    [b.low for b in bars],
  105|             "Close":  [b.close for b in bars],
  106|             "Volume": [b.volume for b in bars],
  107|         },
  108|         index=pd.DatetimeIndex([b.timestamp for b in bars]),
  109|     )
  110| 
  111|     # bool() is load-bearing: pandas returns numpy.bool_, which mplfinance's
  112|     # `isinstance(value, bool)` validator rejects.
  113|     has_vol = bool(show_volume and df["Volume"].abs().sum() > 0)
  114|     mc = mpf.make_marketcolors(up=UP_HEX, down=DOWN_HEX, edge=EDGE_HEX,
  115|                                wick=EDGE_HEX, volume=EDGE_HEX)
  116|     style = mpf.make_mpf_style(base_mpf_style="nightclouds", marketcolors=mc,
  117|                                gridcolor="#374151", facecolor="#0b0f19",
  118|                                figcolor="#0b0f19")
  119| 
  120|     width = max(12.0, min(40.0, len(bars) / 26.0))
  121|     # NOTE: no tight_layout — it fights the 2-line left-aligned title and clips its
  122|     # first row (the ACTIVE_VERSION / clock provenance line). Margins are set explicitly
  123|     # below instead, so the pin is always legible on the image itself.
  124|     fig, axes = mpf.plot(
  125|         df, type="candle", style=style, volume=has_vol, returnfig=True,
  126|         figsize=(width, 9.5), xrotation=20,
  127|         warn_too_much_data=len(bars) + 10,
  128|     )
  129|     ax = axes[0]
  130| 
  131|     # Layer V1 — background span per contiguous state run + transition ticks.
  132|     if series.crt_state_source != "NONE":
  133|         for a, b, st in _state_runs(states):
  134|             if st == CRT_UNAVAILABLE:
  135|                 continue
  136|             ax.axvspan(a - 0.5, b + 0.5, color=_hex_for(st), alpha=0.16, zorder=0, lw=0)
  137|         for i in range(1, len(states)):
  138|             if states[i] != states[i - 1] and states[i] != CRT_UNAVAILABLE:
  139|                 ax.axvline(i - 0.5, color=_hex_for(states[i]), alpha=0.75,
  140|                            lw=0.8, zorder=1)
  141| 
  142|         present = [s for s in CRT_COLOR_TOKENS if s in set(states)]
  143|         if present:
  144|             ax.legend(
  145|                 handles=[mpatches.Patch(color=_hex_for(s), alpha=0.55,
  146|                                         label=f"{s}  ({CRT_COLOR_TOKENS[s]})")
  147|                          for s in present],
  148|                 loc="upper left", fontsize=8, framealpha=0.85, ncol=2,
  149|             )
  150| 
  151|     ax.set_title(_title(series, i0, i1), fontsize=9, loc="left", color="#e5e7eb", pad=10)
  152|     fig.subplots_adjust(top=0.90, left=0.055, right=0.985, bottom=0.09)
  153|     out_path.parent.mkdir(parents=True, exist_ok=True)
  154|     fig.savefig(out_path, dpi=110, facecolor="#0b0f19")
  155|     plt.close(fig)
  156|     return out_path

### charts.render:_state_runs  (src/charts/render.py:43-53)
   43| def _state_runs(states: Sequence[str]) -> list[tuple[int, int, str]]:
   44|     """Contiguous [start, end] index runs of identical state."""
   45|     if not states:
   46|         return []
   47|     runs: list[tuple[int, int, str]] = []
   48|     s0 = 0
   49|     for i in range(1, len(states) + 1):
   50|         if i == len(states) or states[i] != states[s0]:
   51|             runs.append((s0, i - 1, states[s0]))
   52|             s0 = i
   53|     return runs

### charts.render:_title  (src/charts/render.py:63-84)
   63| def _title(series: ChartSeries, i0: int, i1: int) -> str:
   64|     from charts.chart_series import crt_aliasing
   65| 
   66|     pin = series.config_pin
   67|     head = (
   68|         f"{series.instrument} {series.timeframe}   "
   69|         f"{series.bars[i0].timestamp:%Y-%m-%d} -> {series.bars[i1].timestamp:%Y-%m-%d}   "
   70|         f"[bars {i0}-{i1} of {len(series.bars)}]\n"
   71|         f"ACTIVE_VERSION={pin.get('active_version')}   "
   72|         f"crt={series.crt_state_source}   "
   73|         f"clock={pin.get('timestamp_clock')} (canonical; source {pin.get('clock_id')})"
   74|     )
   75|     # An aliased colour layer must say so ON THE IMAGE — the PNG travels without its
   76|     # legend.json, and a barcode is exactly the kind of artifact that gets screenshotted
   77|     # and read as structure.
   78|     al = crt_aliasing(series)
   79|     if al.get("aliased"):
   80|         head += (
   81|             f"\nWARNING: CRT colour is ALIASED at {series.timeframe} "
   82|             f"(state changes on {al['change_rate']:.0%} of bars) - not structure. Use M15/H1."
   83|         )
   84|     return head

### charts.render:_render_svg  (src/charts/render.py:160-236)
  160| def _render_svg(series: ChartSeries, i0: int, i1: int, out_path: Path,
  161|                 width: int = 1800, height: int = 760) -> Path:
  162|     """Inline SVG, stdlib only — the degradation path when mplfinance is absent."""
  163|     bars = series.bars[i0:i1 + 1]
  164|     states = series.crt_state[i0:i1 + 1]
  165|     if not bars:
  166|         raise ValueError("no bars to render")
  167| 
  168|     pad_l, pad_r, pad_t, pad_b = 70, 20, 54, 40
  169|     pw, ph = width - pad_l - pad_r, height - pad_t - pad_b
  170|     hi = max(b.high for b in bars)
  171|     lo = min(b.low for b in bars)
  172|     rng = (hi - lo) or 1.0
  173|     n = len(bars)
  174|     step = pw / n
  175|     bw = max(1.0, step * 0.62)
  176| 
  177|     def x(i: int) -> float:
  178|         return pad_l + (i + 0.5) * step
  179| 
  180|     def y(p: float) -> float:
  181|         return pad_t + (hi - p) / rng * ph
  182| 
  183|     out = [
  184|         f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
  185|         f'viewBox="0 0 {width} {height}">',
  186|         f'<rect width="{width}" height="{height}" fill="#0b0f19"/>',
  187|     ]
  188| 
  189|     if series.crt_state_source != "NONE":
  190|         for a, b, st in _state_runs(states):
  191|             if st == CRT_UNAVAILABLE:
  192|                 continue
  193|             x0 = pad_l + a * step
  194|             out.append(
  195|                 f'<rect x="{x0:.2f}" y="{pad_t}" width="{(b - a + 1) * step:.2f}" '
  196|                 f'height="{ph}" fill="{_hex_for(st)}" opacity="0.16"/>'
  197|             )
  198| 
  199|     for i, b in enumerate(bars):
  200|         col = UP_HEX if b.close > b.open else DOWN_HEX
  201|         cx = x(i)
  202|         out.append(
  203|             f'<line x1="{cx:.2f}" y1="{y(b.high):.2f}" x2="{cx:.2f}" '
  204|             f'y2="{y(b.low):.2f}" stroke="{EDGE_HEX}" stroke-width="1"/>'
  205|         )
  206|         top, bot = y(max(b.open, b.close)), y(min(b.open, b.close))
  207|         out.append(
  208|             f'<rect x="{cx - bw / 2:.2f}" y="{top:.2f}" width="{bw:.2f}" '
  209|             f'height="{max(1.0, bot - top):.2f}" fill="{col}" '
  210|             f'stroke="{EDGE_HEX}" stroke-width="0.6"/>'
  211|         )
  212| 
  213|     for lab, p in (("hi", hi), ("mid", (hi + lo) / 2), ("lo", lo)):
  214|         out.append(
  215|             f'<text x="6" y="{y(p) + 4:.2f}" fill="#9ca3af" '
  216|             f'font-family="monospace" font-size="11">{p:.2f}</text>'
  217|         )
  218| 
  219|     for j, line in enumerate(_title(series, i0, i1).split("\n")):
  220|         out.append(
  221|             f'<text x="{pad_l}" y="{18 + j * 15}" fill="#e5e7eb" '
  222|             f'font-family="monospace" font-size="12">{line}</text>'
  223|         )
  224| 
  225|     lx = pad_l
  226|     for st in [s for s in CRT_COLOR_TOKENS if s in set(states)]:
  227|         out.append(f'<rect x="{lx}" y="{height - 24}" width="11" height="11" '
  228|                    f'fill="{_hex_for(st)}" opacity="0.75"/>')
  229|         out.append(f'<text x="{lx + 15}" y="{height - 14}" fill="#9ca3af" '
  230|                    f'font-family="monospace" font-size="10">{st}</text>')
  231|         lx += 20 + 8 * len(st)
  232| 
  233|     out.append("</svg>")
  234|     out_path.parent.mkdir(parents=True, exist_ok=True)
  235|     out_path.write_text("\n".join(out), encoding="utf-8")
  236|     return out_path
STUBS (callees outside this flow - signature + first docstring line only)
- charts.chart_series:crt_aliasing  src/charts/chart_series.py:244  `def crt_aliasing(series: ChartSeries) -> dict:`  - Is the CRT colour layer legible at this timeframe, or is it UNDERSAMPLED?
TRIVIAL (omitted, <= 4 lines): _hex_for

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


============================== PACKET C-0083 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0083 (tier C) - root charts.resolver_overlay:_sha256_file
- Intended behaviour (spec):
  [charts.resolver_overlay] (authority: src/charts/resolver_overlay.py module docstring; F-069)
  - Precomputes and caches the CRTStateResolver per-bar track. It is a DIFFERENT CONSTRUCTION from the engine (spine) track in charts.crt_overlay (F-069), so callers must present them as two ribbons, not one measurement.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _sha256_file -> ResolverCacheResult.as_dict [i] -> load_founding_map [i] -> build_and_cache [i] -> _founding_row -> cache_dir
- Called from: charts.resolver_overlay:load_cached_track, runtime.backtest_v2:BacktestRunner.run, scripts.analysis.build_resolver_overlay:main

CODE (only these functions are under review; STUBS are context only)
### charts.resolver_overlay:_sha256_file  (src/charts/resolver_overlay.py:41-46)
   41| def _sha256_file(path: str | Path) -> str:
   42|     h = hashlib.sha256()
   43|     with open(path, "rb") as f:
   44|         for chunk in iter(lambda: f.read(1048576), b""):
   45|             h.update(chunk)
   46|     return h.hexdigest()

### charts.resolver_overlay:ResolverCacheResult.as_dict  (src/charts/resolver_overlay.py:62-67)
   62|     def as_dict(self) -> dict:
   63|         return {
   64|             "status": self.status, "states": self.states, "source": self.source,
   65|             "transitions": self.transitions, "variant_id": self.variant_id,
   66|             "detail": self.detail,
   67|         }

### charts.resolver_overlay:load_founding_map  (src/charts/resolver_overlay.py:107-130)
  107| def load_founding_map(instrument: str, corpus_sha256: str,
  108|                       variant: str = DEFAULT_VARIANT) -> dict[str, dict]:
  109|     """Read the mode-C founding sidecar -> {retest bar timestamp isoformat: row}.
  110| 
  111|     Fail-closed (raises FileNotFoundError / ValueError): mode C must never silently run on a
  112|     missing, unreadable or corpus-mismatched sidecar. Never computes -- build it offline with
  113|     `build_and_cache` (a sidecar-less cache from before STORY-83.11b is 'not built', not empty).
  114|     """
  115|     out_dir = cache_dir(instrument, corpus_sha256, variant)
  116|     meta_path, founding_path = out_dir / "meta.json", out_dir / FOUNDING_FILE
  117|     if not meta_path.exists() or not founding_path.exists():
  118|         raise FileNotFoundError(
  119|             f"founding sidecar not built for {instrument} corpus {corpus_sha256[:8]} "
  120|             f"({founding_path}); run charts.resolver_overlay.build_and_cache first"
  121|         )
  122|     meta = json.loads(meta_path.read_text(encoding="utf-8"))
  123|     if meta.get("corpus_sha256") != corpus_sha256:
  124|         raise ValueError(f"stale founding sidecar: cached={meta.get('corpus_sha256')} "
  125|                          f"requested={corpus_sha256}")
  126|     with open(founding_path, "r", newline="", encoding="utf-8") as f:
  127|         rows = list(_csv.DictReader(f))
  128|     if len(rows) != meta.get("founding_rows"):
  129|         raise ValueError(f"founding sidecar row count {len(rows)} != meta {meta.get('founding_rows')}")
  130|     return {r["timestamp"]: r for r in rows}

### charts.resolver_overlay:build_and_cache  (src/charts/resolver_overlay.py:133-226)
  133| def build_and_cache(
  134|     instrument: str,
  135|     csv_path: str | Path,
  136|     variant: str = DEFAULT_VARIANT,
  137| ) -> Path:
  138|     """Run FeaturePipeline + CRTStateResolver over `csv_path` and cache the per-bar track.
  139| 
  140|     Offline-only (multi-minute on a full corpus). Returns the cache directory written.
  141|     """
  142|     import pandas as pd
  143| 
  144|     from features.feature_pipeline import FeaturePipeline
  145|     from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
  146|     from features.resolver_supply import build_resolver_supply
  147|     from config_layer.production_config import get_prod_section
  148| 
  149|     # CH-corpus-ssot (2026-10-08): admission, bytes and hash from the corpus SSOT.
  150|     # (Was enforce=False: a REJECT corpus no longer renders — it raises, like every consumer.)
  151|     from data_ingestion.corpus_store import load as corpus_load
  152| 
  153|     corpus = corpus_load(csv_path, instrument)
  154|     csv_path = Path(corpus.path)
  155|     corpus_sha = corpus.sha256
  156|     df = corpus.frame()
  157|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  158|     total_raw = len(df)
  159| 
  160|     pipeline = FeaturePipeline(df)
  161|     enriched_df, vectors = pipeline.run()
  162|     total_enriched = len(enriched_df)
  163|     dropped = total_raw - total_enriched
  164| 
  165|     candles_per_htf = int(get_prod_section("backtest")["htf_candles_per_range"])
  166|     full_htf_ids = build_htf_id_timeline(
  167|         total_raw, candles_per_htf=candles_per_htf, instrument=instrument,
  168|     )
  169|     htf_ids = full_htf_ids[dropped:]
  170|     if len(htf_ids) != total_enriched:
  171|         raise ValueError(
  172|             f"htf_id timeline length {len(htf_ids)} != enriched row count {total_enriched}"
  173|         )
  174| 
  175|     resolver = CRTStateResolver(instrument=instrument)
  176|     supply_rows, supply_stats = build_resolver_supply(resolver, enriched_df, vectors)
  177|     resolver.reset_counts()
  178|     resolver.reset_memory()
  179| 
  180|     timestamps = enriched_df["timestamp"].tolist()
  181|     states: list[str] = []
  182|     founding_rows: list[dict] = []
  183|     for i, feat_dict in enumerate(supply_rows):
  184|         st = resolver.resolve(feat_dict, timestamp=timestamps[i], htf_id=htf_ids[i])
  185|         # STORY-83.11b: snapshot the resolver's memory on every RETEST ENTRY bar (state changed
  186|         # into RETEST). Entry decisions, never occupancy bars (entry-decisions-not-occupancy).
  187|         if st == "RETEST" and (not states or states[-1] != "RETEST"):
  188|             founding_rows.append(_founding_row(resolver._memory, i, timestamps))
  189|         states.append(st)
  190| 
  191|     out_dir = cache_dir(instrument, corpus_sha, variant)
  192|     out_dir.mkdir(parents=True, exist_ok=True)
  193| 
  194|     with open(out_dir / "states.csv", "w", newline="", encoding="utf-8") as f:
  195|         w = _csv.writer(f)
  196|         w.writerow(["timestamp", "state"])
  197|         for ts, st in zip(timestamps, states):
  198|             w.writerow([ts.isoformat() if hasattr(ts, "isoformat") else str(ts), st])
  199| 
  200|     # STORY-83.11b founding sidecar (mode C handover). states.csv above is unchanged.
  201|     with open(out_dir / FOUNDING_FILE, "w", newline="", encoding="utf-8") as f:
  202|         w = _csv.DictWriter(f, fieldnames=FOUNDING_FIELDS)
  203|         w.writeheader()
  204|         w.writerows(founding_rows)
  205| 
  206|     meta = {
  207|         "instrument": instrument,
  208|         "corpus_path": str(csv_path).replace("\\", "/"),
  209|         "corpus_sha256": corpus_sha,
  210|         "corpus_rows": total_raw,
  211|         "resolved_rows": total_enriched,
  212|         "dropped_warmup_rows": dropped,
  213|         "variant": variant,
  214|         "variant_id": resolver.variant_id,
  215|         "enabled_links": sorted(resolver.enabled_links),
  216|         "waived_when_features": sorted(resolver.waived_when_features),
  217|         "supply_set_id": supply_stats.get("supply_set_id"),
  218|         "supply_fingerprint": supply_stats.get("supply_fingerprint"),
  219|         "founding_file": FOUNDING_FILE,
  220|         "founding_rows": len(founding_rows),
  221|         "built_at": datetime.now().isoformat(),
  222|     }
  223|     (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n",
  224|                                         encoding="utf-8")
  225|     log.info("resolver_overlay: cached %d states -> %s", len(states), out_dir)
  226|     return out_dir

### charts.resolver_overlay:_founding_row  (src/charts/resolver_overlay.py:76-104)
   76| def _founding_row(mem, bar_pos: int, timestamps: Sequence) -> dict:
   77|     """One founding row from the resolver's memory on a RETEST-entry bar.
   78| 
   79|     Memory stores candle INDICES in the resolver's own counter (`_memory.candle_index`,
   80|     bumped once per `resolve`); they are converted to bar POSITIONS in `timestamps` with an
   81|     offset calibrated on the retest index itself (`retest_candle_index` is set on this very
   82|     bar), then to TIMESTAMPS -- the join key the engine uses. An unknown index (-1, e.g. a
   83|     shadow-resumed displacement) or one outside `timestamps` is written empty, never guessed.
   84|     """
   85|     offset = mem.retest_candle_index - bar_pos
   86|     if mem.retest_candle_index < 0:
   87|         raise ValueError(f"RETEST entry at bar {bar_pos} carries no retest_candle_index")
   88| 
   89|     def _ts(idx: int) -> str:
   90|         pos = idx - offset
   91|         if idx < 0 or not (0 <= pos < len(timestamps)):
   92|             return ""
   93|         t = timestamps[pos]
   94|         return t.isoformat() if hasattr(t, "isoformat") else str(t)
   95| 
   96|     return {
   97|         "timestamp": _ts(mem.retest_candle_index),
   98|         "direction": _DIRECTION_NAME.get(int(mem.displacement_direction), "NONE"),
   99|         "h_ref": repr(float(mem.range_h_ref)),
  100|         "l_ref": repr(float(mem.range_l_ref)),
  101|         "sweep_ts": _ts(mem.sweep_candle_index),
  102|         "displacement_ts": _ts(mem.displacement_candle_index),
  103|         "retest_ts": _ts(mem.retest_candle_index),
  104|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- features.resolver_supply:build_resolver_supply  src/features/resolver_supply.py:248  `def build_resolver_supply(`  - Convenience: plan then build. The single entry point callers should use.
- features.crt_state_resolver:CRTStateResolver.reset_counts  src/features/crt_state_resolver.py:602  `def reset_counts(self) -> None:`  - Reset per-state counts without clearing memory.
- features.crt_state_resolver:CRTStateResolver.reset_memory  src/features/crt_state_resolver.py:606  `def reset_memory(self) -> None:`  - Reset state memory to initial (RANGE, no pending).
TRIVIAL (omitted, <= 4 lines): cache_dir

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.sha256[2], _ts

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


============================== PACKET C-0139 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0139 (tier C) - root multi_llm.context_pack:build_pack
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_pack -> get_story -> read_jsonl -> _portable_mind -> estimate_tokens -> _resolve
- Called from: governance.framework_registry:FrameworkRegistry.load, governance.hypothesis_registry:HypothesisRegistry.load, governance.module_attribution:ModuleAttributionRegistry.load, governance.script_census:write_stubs, governance.script_registry:ScriptRegistry.load

CODE (only these functions are under review; STUBS are context only)
### multi_llm.context_pack:build_pack  (src/multi_llm/context_pack.py:50-105)
   50| def build_pack(story_id: str, *, extra_paths: tuple[str, ...] = (), budget: int = DEFAULT_BUDGET) -> str:
   51|     story = get_story(story_id)
   52|     parts: list[str] = []
   53|     manifest: list[str] = []
   54|     truncations: list[str] = []
   55| 
   56|     title = story.get("title", "") if story else "(unknown story)"
   57|     parts.append(f"# CONTEXT PACK — {story_id}: {title}\n")
   58|     parts.append(f"> Bounded context for one task. Budget ~{budget} tokens. "
   59|                  "Portable Mind + only this story's files. Truncations are flagged, never silent.\n")
   60| 
   61|     used = 0
   62|     pm = _portable_mind()
   63|     if pm:
   64|         block = "\n\n".join(f"<!-- {name} -->\n{text}" for name, text in pm)
   65|         used += estimate_tokens(block)
   66|         parts.append("## Portable Mind (context/01..06)\n\n" + block)
   67|         manifest.append(f"Portable Mind ({len(pm)} files, ~{estimate_tokens(block)} tok)")
   68|     else:
   69|         parts.append("## Portable Mind\n\n_[run `python scripts/context/build_context.py` first]_")
   70| 
   71|     file_refs = list(story.get("files", []) if story else []) + list(extra_paths)
   72|     parts.append("\n## Story files")
   73|     if not file_refs:
   74|         parts.append("_[no files listed for this story]_")
   75|     for ref in file_refs:
   76|         resolved = _resolve(ref)
   77|         if resolved is None:
   78|             parts.append(f"\n### {ref}\n_[file not found]_")
   79|             truncations.append(f"{ref}: not found")
   80|             continue
   81|         rel = resolved.relative_to(_REPO_ROOT).as_posix()
   82|         content = resolved.read_text(encoding="utf-8", errors="replace")
   83|         est = estimate_tokens(content)
   84|         remaining = budget - used
   85|         if est <= remaining:
   86|             used += est
   87|             parts.append(f"\n### `{rel}`\n```\n{content}\n```")
   88|             manifest.append(f"{rel} (~{est} tok)")
   89|         else:
   90|             allowed_chars = max(0, remaining * 4)
   91|             clipped = content[:allowed_chars]
   92|             used = budget
   93|             flag = f"[TRUNCATED at ~{remaining} tok — full file on disk: {rel}]"
   94|             parts.append(f"\n### `{rel}`\n```\n{clipped}\n# ...{flag}\n```")
   95|             truncations.append(flag)
   96|             manifest.append(f"{rel} (TRUNCATED)")
   97| 
   98|     head = ["\n## Manifest"]
   99|     head += [f"- {m}" for m in manifest] or ["- (empty)"]
  100|     head.append(f"\n_estimated total: ~{used} tok (budget {budget})_")
  101|     if truncations:
  102|         head.append("\n**Truncations (full content on disk):**")
  103|         head += [f"- {t}" for t in truncations]
  104|     parts.append("\n".join(head))
  105|     return "\n".join(parts).rstrip() + "\n"

### utils.jsonl_writer:read_jsonl  (src/utils/jsonl_writer.py:37-51)
   37| def read_jsonl(path: "Path | str") -> list[dict]:
   38|     """Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines."""
   39|     p = Path(path)
   40|     if not p.exists():
   41|         return []
   42|     out: list[dict] = []
   43|     for line in p.read_text(encoding="utf-8").splitlines():
   44|         line = line.strip()
   45|         if not line:
   46|             continue
   47|         try:
   48|             out.append(json.loads(line))
   49|         except json.JSONDecodeError:
   50|             logger.debug("read_jsonl: skipping corrupt line in %s", p)
   51|     return out

### multi_llm.context_pack:_portable_mind  (src/multi_llm/context_pack.py:42-47)
   42| def _portable_mind() -> list[tuple[str, str]]:
   43|     out = []
   44|     if _CONTEXT_DIR.exists():
   45|         for p in sorted(_CONTEXT_DIR.glob("0*.md")):
   46|             out.append((p.name, p.read_text(encoding="utf-8")))
   47|     return out

### multi_llm.context_pack:_resolve  (src/multi_llm/context_pack.py:31-39)
   31| def _resolve(path_str: str) -> Path | None:
   32|     if "/" in path_str or "\\" in path_str:
   33|         p = (_REPO_ROOT / path_str)
   34|         return p if p.exists() else None
   35|     hits: list[Path] = []
   36|     for root in _SEARCH_ROOTS:
   37|         hits.extend((_REPO_ROOT / root).rglob(path_str))
   38|     hits = sorted(set(hits))
   39|     return hits[0] if len(hits) == 1 else (None if not hits else hits[0])
TRIVIAL (omitted, <= 4 lines): get_story, estimate_tokens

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


============================== PACKET C-0140 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0140 (tier C) - root multi_llm.discussion:full
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): full -> _render -> _turn_line -> _accumulate -> rewind [i]
- Called from: multi_llm.discussion:digest, scripts.context.discussion:main

CODE (only these functions are under review; STUBS are context only)
### multi_llm.discussion:_render  (src/multi_llm/discussion.py:55-71)
   55| def _render(records: list[TurnRecord], title: str) -> str:
   56|     if not records:
   57|         return f"## {title}\n\n{_EMPTY}\n"
   58|     out = [f"## {title}", "", f"_{len(records)} turn(s) across "
   59|            f"{len({r.cycle_id for r in records})} cycle(s)._", ""]
   60|     last_cycle = None
   61|     for r in records:
   62|         if r.cycle_id != last_cycle:
   63|             out.append(f"\n### {r.cycle_id}")
   64|             last_cycle = r.cycle_id
   65|         out.append(_turn_line(r))
   66|     decisions, opens = _accumulate(records)
   67|     out.append("\n### Decisions so far")
   68|     out.extend([f"- {d}" for d in decisions] or ["- (none recorded)"])
   69|     out.append("\n### Open questions")
   70|     out.extend([f"- {q}" for q in opens] or ["- (none recorded)"])
   71|     return "\n".join(out) + "\n"

### multi_llm.discussion:_turn_line  (src/multi_llm/discussion.py:30-38)
   30| def _turn_line(r: TurnRecord) -> str:
   31|     bits = f"- `{r.turn_id}` **{r.actor}**"
   32|     if r.story_id:
   33|         bits += f" · {r.story_id}"
   34|     if r.current_task:
   35|         bits += f" — {r.current_task}"
   36|     if r.next_actor:
   37|         bits += f"  -> {r.next_actor}"
   38|     return bits

### multi_llm.discussion:_accumulate  (src/multi_llm/discussion.py:41-52)
   41| def _accumulate(records: list[TurnRecord]) -> tuple[list[str], list[str]]:
   42|     """Running decisions (deduped, in order) and open questions across the included turns."""
   43|     decisions: list[str] = []
   44|     opens: list[str] = []
   45|     for r in records:
   46|         for d in r.decisions:
   47|             if d not in decisions:
   48|                 decisions.append(d)
   49|         for q in r.open_questions:
   50|             if q not in opens:
   51|                 opens.append(q)
   52|     return decisions, opens

### multi_llm.discussion:rewind  (src/multi_llm/discussion.py:78-89)
   78| def rewind(records: list[TurnRecord], turn_id: str) -> str:
   79|     """View-only time-travel: the discussion as it stood up to and including `turn_id`."""
   80|     cut: list[TurnRecord] = []
   81|     found = False
   82|     for r in records:
   83|         cut.append(r)
   84|         if r.turn_id == turn_id:
   85|             found = True
   86|             break
   87|     if not found:
   88|         return f"## Rewind\n\n_turn `{turn_id}` not found in the ledger._\n"
   89|     return _render(cut, f"Multi-LLM discussion — rewound to {turn_id}")
TRIVIAL (omitted, <= 4 lines): full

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


============================== PACKET C-0141 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0141 (tier C) - root multi_llm.discussion:render_digest_from_ledger
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): render_digest_from_ledger -> digest -> load_records -> TurnLedger.__init__
- Called from: scripts.context.build_context:_render_discussion, scripts.context.discussion:main, scripts.context.log_turn:main

CODE (only these functions are under review; STUBS are context only)
### multi_llm.discussion:digest  (src/multi_llm/discussion.py:92-107)
   92| def digest(records: list[TurnRecord], limit: int = 14) -> str:
   93|     """Compact 'discussion so far' — the most recent `limit` turns + accumulated state."""
   94|     if not records:
   95|         return _EMPTY + "\n"
   96|     recent = records[-limit:]
   97|     out = [f"_{len(records)} total turn(s); showing last {len(recent)}._", ""]
   98|     for r in recent:
   99|         out.append(_turn_line(r))
  100|     decisions, opens = _accumulate(records)
  101|     if decisions:
  102|         out.append("\n**Decisions so far:**")
  103|         out.extend([f"- {d}" for d in decisions[-12:]])
  104|     if opens:
  105|         out.append("\n**Open questions:**")
  106|         out.extend([f"- {q}" for q in opens[-12:]])
  107|     return "\n".join(out) + "\n"
STUBS (callees outside this flow - signature + first docstring line only)
- multi_llm.discussion:_turn_line  src/multi_llm/discussion.py:30  `def _turn_line(r: TurnRecord) -> str:`
- multi_llm.discussion:_accumulate  src/multi_llm/discussion.py:41  `def _accumulate(records: list[TurnRecord]) -> tuple[list[str], list[str]]:`  - Running decisions (deduped, in order) and open questions across the included turns.
TRIVIAL (omitted, <= 4 lines): render_digest_from_ledger, load_records, TurnLedger.__init__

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


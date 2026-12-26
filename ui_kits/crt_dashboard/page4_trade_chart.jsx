// page4_trade_chart.jsx — Trade Chart tab: TradingView-style candles for a selected run.
//
// Self-fetching (like page3_models.jsx's explainModel) so a 47k-bar corpus request is
// never pulled on the app-wide instrument reload in app.jsx — only when this tab is open
// and an instrument+run are selected.
//
// Draws on `window.LightweightCharts` (vendored, v4.2.0 API — see vendor/README.md).
// CRT state ribbons and gap bands are NOT native lightweight-charts primitives; they are
// drawn on plain <canvas> elements positioned against the chart's own time scale via
// `chart.timeScale().timeToCoordinate()`, redrawn on pan/zoom and resize.
//
// The ENGINE track (this run's own events.jsonl, via /api/chart_series) and the RESOLVER
// track (CRTStateResolver, precomputed offline) are DIFFERENT CONSTRUCTIONS of "CRT state
// at bar t" — F-069 measured 88.16% agreement with EXPANSION recall as low as 10.77%. They
// are rendered as two separate ribbons with an agreement figure, never merged.

// Mirrors charts.chart_series.CRT_TOKEN_HEX (Python) — keep in sync by hand; this is a
// display-only palette, not a source of truth.
const CRT_HEX = {
  RANGE:          "#6b7280",
  SHADOW_PENDING: "#a78bfa",
  SWEEP:          "#38bdf8",
  DISPLACEMENT:   "#f59e0b",
  EXPANSION:      "#f97316",
  RETEST:         "#eab308",
  EXECUTION:      "#22c55e",
  RESOLUTION:     "#3b82f6",
  EXPIRED:        "#ef4444",
  UNAVAILABLE:     "#8b5cf6",
};
const PARENT_HEX = {
  RANGE_C1: "#94a3b8",
  MANIPULATION_C2: "#fb7185",
  DISTRIBUTION_C3: "#2dd4bf",
  UNAVAILABLE:     "#8b5cf6",
};
const PARENT_LABEL = { RANGE_C1: "C1 · Range", MANIPULATION_C2: "C2 · Manipulation",
                       DISTRIBUTION_C3: "C3 · Distribution", UNAVAILABLE: "Unavailable" };
const EVENT_HEX = { SWEEP: "#38bdf8", DISPLACEMENT: "#f59e0b", RETEST: "#eab308",
                    EXECUTION: "#22c55e", RESET: "#7f8da6" };
// P1 lifecycle ribbon: who decided the shown state (charts.resolver_overlay OWNER_*).
const OWNER_HEX = {
  resolver:        "#7f8da6",   // setup formation (independent resolver)
  engine:          "#22d3ee",   // engine RETEST / EXECUTION / RESOLUTION or a live trade
  engine_rejected: "#ef4444",   // resolver founded it, the engine did not take it
  UNAVAILABLE:     "#8b5cf6",
};
const OWNER_LABEL = { resolver: "resolver formed", engine: "engine took it",
                      engine_rejected: "engine rejected" };

const TIMEFRAMES = ["M15", "M30", "H1", "H4", "D1", "W1", "MN1"];

// One-click views: a candle size plus how many days back from the LAST candle of the run's corpus.
// Display-only zoom; the fetched window and every overlay stay as they are.
const CHART_VIEWS = [
  { id: "1Y",  label: "1 year",   timeframe: "D1",  days: 365 },
  { id: "6M",  label: "6 months", timeframe: "D1",  days: 183 },
  { id: "1M",  label: "1 month",  timeframe: "H4",  days: 31 },
  { id: "1W",  label: "1 week",   timeframe: "H1",  days: 7 },
  { id: "4H",  label: "4 hour",   timeframe: "H4",  days: 61 },
  { id: "1H",  label: "1 hour",   timeframe: "H1",  days: 14 },
  { id: "30m", label: "30 min",   timeframe: "M30", days: 4 },
  { id: "15m", label: "15 min",   timeframe: "M15", days: 2 },
];

// {from,to} in chart seconds for a view, clamped to the loaded bars; null when nothing is loaded.
function chartViewRange(view, bars) {
  if (!view || !bars || bars.length < 2) return null;
  const to = bars[bars.length - 1].time;
  return { from: Math.max(bars[0].time, to - view.days * 86400), to };
}

// Payload timestamps are naive ISO strings (broker-local wall clock, F-066) — no timezone
// suffix. Parsing with `Date.parse` would silently apply the VIEWER's local timezone,
// showing different digits per browser. Read the components literally instead, so the
// chart shows exactly the clock face the payload names, matching the "clock basis" the
// legend already states.
function parseWallClockToUnix(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})/.exec(iso || "");
  if (!m) return null;
  return Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6]) / 1000;
}

function fmtWallClock(unixSec) {
  if (unixSec == null) return "—";
  const d = new Date(unixSec * 1000);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getUTCFullYear()}-${p(d.getUTCMonth() + 1)}-${p(d.getUTCDate())} ` +
         `${p(d.getUTCHours())}:${p(d.getUTCMinutes())}`;
}

function integrityTone(decision) {
  if (decision === "APPROVE") return { bg: "rgba(34,197,94,0.15)", fg: "#22c55e" };
  if (decision === "WARN")    return { bg: "rgba(250,204,21,0.15)", fg: "#facc15" };
  if (decision === "REJECT")  return { bg: "rgba(239,68,68,0.15)", fg: "#ef4444" };
  return { bg: "rgba(127,141,166,0.15)", fg: "#7f8da6" };
}

function sourceTone(source) {
  return (source || "").startsWith("RESOLVED")
    ? { bg: "rgba(34,211,238,0.12)", fg: "#22d3ee" }
    : { bg: "rgba(127,141,166,0.15)", fg: "#7f8da6" };
}

// One row of colour-coded rectangles under the chart, aligned to the chart's own time
// scale. `chart` and `canvas` are refs' current values; `bars`/`states` are the SAME
// windowed arrays fed to the candle series (1:1, same length).
function drawRibbon(chart, canvas, bars, states, parent = null) {
  if (!chart || !canvas || !bars || !bars.length) return;
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(1, Math.round(rect.width)), h = Math.max(1, Math.round(rect.height));
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr; canvas.height = h * dpr;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);

  const ts = chart.timeScale();
  const xs = bars.map((b) => ts.timeToCoordinate(b.time));
  const palette = parent ? PARENT_HEX : CRT_HEX;
  if (parent) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, ts.width(), h);
    ctx.clip();
  }
  for (let i = 0; i < bars.length; i++) {
    const x = xs[i];
    if (x == null) continue;
    const nextX = i + 1 < xs.length && xs[i + 1] != null ? xs[i + 1]
                : i > 0 && xs[i - 1] != null ? x + (x - xs[i - 1]) : x + 6;
    const width = Math.max(1, nextX - x);
    ctx.fillStyle = palette[states[i]] || palette.UNAVAILABLE;
    ctx.fillRect(x - width / 2, 0, width, h);
    if (parent?.samples[i]?.transitions > 0) {
      ctx.fillStyle = "#0d1117";
      ctx.fillRect(x - width / 2, 0, Math.min(2, width), h);
    }
  }
  if (parent?.cursor != null) {
    const x = ts.timeToCoordinate(parent.cursor);
    if (x != null && x >= 0 && x < ts.width()) {
      ctx.fillStyle = "#0d1117";
      ctx.fillRect(x - 2, 0, 4, h);
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(x - 1, 0, 2, h);
    }
  }
  if (parent) ctx.restore();
}

// Lifecycle ribbon: the shown state as the main colour, and a strip along the bottom edge
// coloured by who decided it (resolver / engine / engine_rejected).
function drawLifecycleRibbon(chart, canvas, bars, states, owners) {
  drawRibbon(chart, canvas, bars, states);
  if (!chart || !canvas || !bars || !bars.length) return;
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(1, Math.round(rect.width)), h = Math.max(1, Math.round(rect.height));
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const strip = Math.max(3, Math.round(h * 0.35));
  const ts = chart.timeScale();
  const xs = bars.map((b) => ts.timeToCoordinate(b.time));
  // Two passes: resolver bars first, then engine / engine_rejected bars on top at >= 3px, so a
  // handful of engine bars among thousands is not painted over when a bar is under a pixel.
  [false, true].forEach((enginePass) => {
    for (let i = 0; i < bars.length; i++) {
      const x = xs[i];
      if (x == null) continue;
      const isEngine = owners[i] === "engine" || owners[i] === "engine_rejected";
      if (isEngine !== enginePass) continue;
      const nextX = i + 1 < xs.length && xs[i + 1] != null ? xs[i + 1]
                  : i > 0 && xs[i - 1] != null ? x + (x - xs[i - 1]) : x + 6;
      const width = Math.max(enginePass ? 3 : 1, nextX - x);
      ctx.fillStyle = OWNER_HEX[owners[i]] || OWNER_HEX.UNAVAILABLE;
      ctx.fillRect(x - width / 2, h - strip, width, strip);
    }
  });
}

// Semi-transparent bands over the price pane for wide inter-bar gaps (dataset_integrity's
// aggregate stats don't carry windows to draw — this is chart_api's own per-window scan).
function drawGapBands(chart, canvas, gapBands) {
  if (!chart || !canvas) return;
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(1, Math.round(rect.width)), h = Math.max(1, Math.round(rect.height));
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr; canvas.height = h * dpr;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (!gapBands || !gapBands.length) return;

  const ts = chart.timeScale();
  ctx.fillStyle = "rgba(239,68,68,0.08)";
  gapBands.forEach((g) => {
    const x0 = ts.timeToCoordinate(parseWallClockToUnix(g.from));
    const x1 = ts.timeToCoordinate(parseWallClockToUnix(g.to));
    if (x0 == null || x1 == null) return;
    ctx.fillRect(Math.min(x0, x1), 0, Math.max(2, Math.abs(x1 - x0)), h);
  });
}

// Bounds and marker placement use the same literal clock as the recorded candles.
function tradeChartFocusWindow(trade, timeframe) {
  const open = parseWallClockToUnix(trade?.opened_at);
  if (open == null) return null;
  const close = parseWallClockToUnix(trade?.closed_at);
  const seconds = {M15:900,M30:1800,H1:3600,H4:14400,D1:86400,W1:604800,MN1:2678400}[timeframe] || 900;
  return {from:new Date((open-24*seconds)*1000).toISOString().slice(0,19),
          to:new Date((Math.max(open,close ?? open)+24*seconds)*1000).toISOString().slice(0,19)};
}

function tradeChartMarkerTime(time, bars, timeframe="M15") {
  if(time == null || !bars.length || time < bars[0].time) return null;
  const last=bars[bars.length-1].time;
  const end=new Date(last*1000);
  if(timeframe==="MN1")end.setUTCMonth(end.getUTCMonth()+1);
  else end.setTime((last+({M15:900,M30:1800,H1:3600,H4:14400,D1:86400,W1:604800}[timeframe] || 900))*1000);
  if(time>=end.getTime()/1000)return null;
  let low=0,high=bars.length-1;
  while(low<high) { const mid=Math.ceil((low+high)/2); if(bars[mid].time<=time)low=mid;else high=mid-1; }
  return bars[low].time;
}

function ParentTrackDetails({ track, sample }) {
  const clock = value => value ? fmtWallClock(parseWallClockToUnix(value)) : "—";
  const name = PARENT_LABEL[sample?.state] || PARENT_LABEL.UNAVAILABLE;
  if (!sample?.state) return <span>{sample?.reason || track.reason || name}</span>;
  const price = value => value == null ? "—" : value;
  return (
    <div>
      <strong>{name}</strong> · Bias {sample.bias || "—"} · HTF posture {sample.htf_state || "—"} · Objective {sample.objective || "—"}
      <div>Observed on M15 {clock(sample.observed_on_bar)} · Parent open {clock(sample.period_open)} · Close {clock(sample.period_close)} · M15 update slot {clock(sample.available_on_bar)} · Available at M15 close {clock(sample.available_at_close)}</div>
      <div>C1 low {price(sample.range_low)} · High {price(sample.range_high)} · Swept side {sample.swept_side || "—"} · Sweep price {price(sample.sweep_price)}
        {sample.transitions > 0 && ` · ${sample.transitions} state change${sample.transitions === 1 ? "" : "s"} in this bar`}
      </div>
    </div>
  );
}

function TradeChartPanel({ selectedInstrument, selectedRun, runs, focusedTrade, directionFilter="" }) {
  const containerRef   = React.useRef(null);
  const gapCanvasRef    = React.useRef(null);
  const engineCanvasRef = React.useRef(null);
  const resolverCanvasRef = React.useRef(null);
  const sharedCanvasRef = React.useRef(null);
  const lifecycleCanvasRef = React.useRef(null);
  const parentCanvases = React.useRef({});
  const parentCursor = React.useRef(null);
  const redrawParentRef = React.useRef(null);
  const [parentTime, setParentTime] = React.useState(null);

  const chartRef        = React.useRef(null);
  const candleSeriesRef = React.useRef(null);
  const volumeSeriesRef = React.useRef(null);
  const priceLinesRef   = React.useRef([]);
  const drawStateRef    = React.useRef({ bars: [], engine: [], resolver: [], shared: [], lifecycle: [],
                                         owners: [], gaps: [] });

  const [fullscreen, setFullscreen] = React.useState(false);
  // A focused trade clamps the request to +-24 bars around it; this lifts the clamp so the
  // whole run (up to the API's 5000-bar cap) is shown. Reset whenever the focus changes.
  const [showFullRun, setShowFullRun] = React.useState(false);
  React.useEffect(() => { setShowFullRun(false); setView(null); }, [focusedTrade]);
  const [timeframe, setTimeframe] = React.useState("M15");
  const [view, setView] = React.useState(null);
  const openView = (v) => { setView(v); setTimeframe(v.timeframe); if (focusedTrade) setShowFullRun(true); };
  const [overlays, setOverlays] = React.useState({
    parentCrt: true, crt: true, resolverRibbon: true, sharedRibbon: true, lifecycleRibbon: true, trades: true, events: true, gaps: true,
  });
  const [data, setData]       = React.useState(null);
  const [loading, setLoading] = React.useState(false);
  const [errorMsg, setErrorMsg] = React.useState(null);

  const runLabel = React.useMemo(() => {
    const r = (runs || []).find((x) => x.run_id === selectedRun);
    return r ? runOptionLabel(r) : selectedRun;
  }, [runs, selectedRun]);

  // ── fetch ──────────────────────────────────────────────────────────────
  React.useEffect(() => {
    if (!selectedInstrument || !selectedRun) { setData(null); setErrorMsg(null); return; }
    let ignore = false;
    setData(null);
    setLoading(true);
    setErrorMsg(null);
    const windowBounds = showFullRun ? null : tradeChartFocusWindow(focusedTrade, timeframe);
    window.ApiClient.fetchChartSeries(selectedInstrument, selectedRun, timeframe, showFullRun ? 5000 : 1500, windowBounds?.from, windowBounds?.to)
      .then((d) => {
        if (ignore) return;
        setData(d);
        setLoading(false);
        if (!d.ok) setErrorMsg(d.error || "chart series request failed");
      })
      .catch((e) => {
        if (ignore) return;
        setLoading(false);
        setErrorMsg(String(e && e.message || e));
      });
    return () => { ignore = true; };
  }, [selectedInstrument, selectedRun, timeframe, focusedTrade, showFullRun]);

  // ── create chart once ─────────────────────────────────────────────────
  React.useEffect(() => {
    if (!containerRef.current || !window.LightweightCharts) return;
    const themeColor = token => window.UiAppearance ? window.UiAppearance.color(token) : getComputedStyle(document.documentElement).getPropertyValue(token).trim();
    const chart = window.LightweightCharts.createChart(containerRef.current, {
      layout: { background: { color: "transparent" }, textColor: "#7f8da6",
                fontFamily: "Inter, system-ui" },
      grid: { vertLines: { color: "#1e2a44" }, horzLines: { color: "#1e2a44" } },
      rightPriceScale: { borderColor: "#1e2a44" },
      timeScale: { borderColor: "#1e2a44", timeVisible: true, secondsVisible: false },
      crosshair: { mode: 1 },
      autoSize: true,
    });
    const candleSeries = chart.addCandlestickSeries({
      upColor: "#22c55e", downColor: "#ef4444", borderVisible: false,
      wickUpColor: "#22c55e", wickDownColor: "#ef4444",
    });
    candleSeries.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.26 } });
    const volumeSeries = chart.addHistogramSeries({
      priceFormat: { type: "volume" }, priceScaleId: "vol", color: "#22d3ee",
    });
    volumeSeries.priceScale().applyOptions({ scaleMargins: { top: 0.86, bottom: 0 } });

    const updateAppearance = () => {
      chart.applyOptions({layout:{background:{color:themeColor('--surface-card')},textColor:themeColor('--text-muted')},grid:{vertLines:{color:themeColor('--border-subtle')},horzLines:{color:themeColor('--border-subtle')}},rightPriceScale:{borderColor:themeColor('--border-subtle')},timeScale:{borderColor:themeColor('--border-subtle')}});
      candleSeries.applyOptions({upColor:themeColor('--trade-profit'),wickUpColor:themeColor('--trade-profit'),downColor:themeColor('--trade-loss'),wickDownColor:themeColor('--trade-loss')});
      volumeSeries.applyOptions({color:themeColor('--action-primary')});
    };
    updateAppearance();
    window.addEventListener('appearancechange',updateAppearance);
    chartRef.current = chart;
    candleSeriesRef.current = candleSeries;
    volumeSeriesRef.current = volumeSeries;

    const redrawParent = () => {
      const {bars, parents} = drawStateRef.current;
      (parents || []).forEach(track => {
        const key = `${track.timeframe}-${track.source}`;
        drawRibbon(chart, parentCanvases.current[key], bars, track.states,
                   {samples: track.samples, cursor: parentCursor.current});
      });
    };
    redrawParentRef.current = redrawParent;
    const crosshair = event => {
      if (typeof event.time !== "number") return;
      parentCursor.current = event.time;
      setParentTime(event.time);
      redrawParent();
    };
    chart.subscribeCrosshairMove(crosshair);
    const redraw = () => {
      const st = drawStateRef.current;
      redrawParent();
      drawGapBands(chart, gapCanvasRef.current, overlays.gaps ? st.gaps : []);
      drawRibbon(chart, engineCanvasRef.current, st.bars, st.engine);
      drawRibbon(chart, resolverCanvasRef.current, st.bars, st.resolver);
      drawRibbon(chart, sharedCanvasRef.current, st.bars, st.shared);
      drawLifecycleRibbon(chart, lifecycleCanvasRef.current, st.bars, st.lifecycle, st.owners);
    };
    chart.timeScale().subscribeVisibleLogicalRangeChange(redraw);
    const resizeObs = new ResizeObserver(redraw);
    resizeObs.observe(containerRef.current);

    return () => {
      chart.timeScale().unsubscribeVisibleLogicalRangeChange(redraw);
      chart.unsubscribeCrosshairMove(crosshair);
      redrawParentRef.current = null;
      resizeObs.disconnect();
      window.removeEventListener('appearancechange',updateAppearance);
      chart.remove();
      chartRef.current = null;
      candleSeriesRef.current = null;
      volumeSeriesRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ── push data + overlays into the chart ───────────────────────────────
  React.useEffect(() => {
    const chart = chartRef.current;
    const candleSeries = candleSeriesRef.current;
    const volumeSeries = volumeSeriesRef.current;
    if (!chart || !candleSeries) return;
    if (!data || !data.ok) {
      candleSeries.setData([]); candleSeries.setMarkers([]); volumeSeries.setData([]);
      (priceLinesRef.current || []).forEach(pl=>candleSeries.removePriceLine(pl));
      priceLinesRef.current=[];
      drawStateRef.current={bars:[],engine:[],resolver:[],shared:[],lifecycle:[],owners:[],gaps:[]};
      [gapCanvasRef,engineCanvasRef,resolverCanvasRef,sharedCanvasRef,lifecycleCanvasRef].forEach(ref=>{
        const canvas=ref.current;if(canvas)canvas.getContext("2d").clearRect(0,0,canvas.width,canvas.height);
      });
      return;
    }

    const bars = data.bars.map((b) => ({
      time: parseWallClockToUnix(b.time), open: b.open, high: b.high, low: b.low, close: b.close,
    })).filter((b) => b.time != null);
    const engineStates   = data.crt_state.engine.states || [];
    const resolverStates = data.crt_state.resolver.states || [];
    const sharedStates   = data.crt_state.shared_construction?.states || [];
    const lc = data.crt_state.lifecycle || {};
    const lifecycleStates = lc.states || [];
    const lifecycleOwners = lc.owners || [];

    const displayBars = overlays.crt ? bars.map((b, i) => {
      const hex = CRT_HEX[engineStates[i]] || CRT_HEX.UNAVAILABLE;
      return { ...b, color: hex, wickColor: hex, borderColor: hex };
    }) : bars;
    const focus = focusedTrade?.kind === "setup" ? focusedTrade : (data.trades || []).find(t=>focusedTrade && t.trade_id===focusedTrade.trade_id);
    const focusColor = focus?.kind === "setup" ? "#facc15" : "#22d3ee";
    const visibleTrades=(data.trades || []).filter(t=>matchesDirection(t,directionFilter));
    const focusOpen = focus ? parseWallClockToUnix(focus.opened_at) : null;
    const focusClose = focus ? parseWallClockToUnix(focus.closed_at) : null;
    const firstFocusBar = tradeChartMarkerTime(focusOpen,bars,timeframe);
    const lastFocusBar = tradeChartMarkerTime(focusClose ?? focusOpen,bars,timeframe);
    candleSeries.applyOptions({borderVisible:!!focus});
    candleSeries.setData(displayBars.map(b=>focus && firstFocusBar!=null && b.time>=firstFocusBar && b.time<=lastFocusBar
      ? {...b,borderColor:focusColor,wickColor:focusColor} : b));

    volumeSeries.setData(data.bars.map((b) => {
      const t = parseWallClockToUnix(b.time);
      return t == null ? null : {
        time: t, value: b.volume,
        color: b.close >= b.open ? "rgba(34,197,94,0.5)" : "rgba(239,68,68,0.5)",
      };
    }).filter(Boolean));

    // Trade + event markers.
    const markers = [];
    if (focus?.kind === "setup" && firstFocusBar != null) markers.push({
      time:firstFocusBar,position:"aboveBar",color:focusColor,shape:"square",size:2,text:`Not entered: ${focus.reason}`,
    });
    if (overlays.trades) {
      visibleTrades.forEach((t) => {
        const selected = !!focus && t.trade_id===focus.trade_id;
        const actions=positionActionLabels(t.direction);
        const openT = tradeChartMarkerTime(parseWallClockToUnix(t.opened_at),bars,timeframe);
        if (openT != null) {
          markers.push({
            time: openT, position: t.direction === "LONG" ? "belowBar" : "aboveBar",
            color: focus && !selected ? "#4b596c" : TRADE_LEVEL_STYLES.entry_fill.color,
            shape: t.direction === "LONG" ? "arrowUp" : t.direction === "SHORT" ? "arrowDown" : "square",
            text: `${t.trade_id} ${actions.entry} entry · ${actions.direction}`, size:selected?2:1,
          });
        }
        const closeT = tradeChartMarkerTime(parseWallClockToUnix(t.closed_at),bars,timeframe);
        if (closeT != null) {
          const rr = t.pnl_rr_net;
          markers.push({
            time: closeT, position: "aboveBar",
            color: focus && !selected ? "#4b596c" : TRADE_LEVEL_STYLES.exit_fill.color, shape: "circle", size:selected?2:1,
            text: `${t.trade_id} ${actions.exit} exit · ` + (rr != null ? `${rr >= 0 ? "+" : ""}${rr.toFixed(2)}R` : (t.exit_reason || "")),
          });
        }
      });
    }
    if (overlays.events) {
      (data.event_pins || []).forEach((ev) => {
        const eventTime = parseWallClockToUnix(ev.timestamp);
        const t = ev.parent_rejection ? tradeChartMarkerTime(eventTime, bars, timeframe) : eventTime;
        if (t == null) return;
        markers.push({
          time: t, position: "belowBar", color: EVENT_HEX[ev.event] || "#7f8da6",
          shape: "circle", text: ev.parent_rejection ? ev.reason : (ev.event || "?")[0],
        });
      });
    }
    markers.sort((a, b) => a.time - b.time);
    candleSeries.setMarkers(markers);

    // SL / TP1 / TP2 price lines for every trade in the window.
    (priceLinesRef.current || []).forEach((pl) => { try { candleSeries.removePriceLine(pl); } catch (e) {} });
    const newLines = [];
    if (overlays.trades) {
      (focus ? [focus] : visibleTrades).forEach((t) => {
        chartTradeLevelLines(t).forEach(level=>newLines.push(candleSeries.createPriceLine(level)));
      });
    }
    priceLinesRef.current = newLines;

    drawStateRef.current = {
      bars, engine: engineStates, resolver: resolverStates, shared: sharedStates,
      lifecycle: lifecycleStates, owners: lifecycleOwners,
      parents: (data.parent_crt?.tracks || []).map(track => ({
        ...track, states: track.samples.map(sample => sample.state),
      })),
      gaps: data.gap_bands || [],
    };
    chart.timeScale().fitContent();
    const viewRange = chartViewRange(view, bars);
    if (viewRange) chart.timeScale().setVisibleRange(viewRange);
    drawGapBands(chart, gapCanvasRef.current, overlays.gaps ? (data.gap_bands || []) : []);
    drawRibbon(chart, engineCanvasRef.current, bars, engineStates);
    drawRibbon(chart, resolverCanvasRef.current, bars, resolverStates);
    drawRibbon(chart, sharedCanvasRef.current, bars, sharedStates);
    drawLifecycleRibbon(chart, lifecycleCanvasRef.current, bars, lifecycleStates, lifecycleOwners);
    redrawParentRef.current?.();
  }, [data, overlays, focusedTrade, directionFilter, view]);

  React.useEffect(() => {
    chartRef.current?.clearCrosshairPosition();
    parentCursor.current = null;
    setParentTime(null);
    redrawParentRef.current?.();
  }, [data]);

  const toggleOverlay = (key) => setOverlays((o) => ({ ...o, [key]: !o[key] }));

  // Full-screen tracing view: the whole chart panel (toolbar, overlays, ribbons) covers the
  // viewport; Esc exits. The chart uses autoSize + a ResizeObserver, so it re-fits by itself.
  React.useEffect(() => {
    if (!fullscreen) return undefined;
    const onKey = e => { if (e.key === "Escape") setFullscreen(false); };
    window.addEventListener("keydown", onKey);
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { window.removeEventListener("keydown", onKey); document.body.style.overflow = prevOverflow; };
  }, [fullscreen]);

  if (!selectedInstrument || !selectedRun) {
    return (
      <div className="card" style={{ padding: 40, textAlign: "center", color: "var(--muted)" }}>
        Select an instrument and a run (top bar) to open its Trade Chart.
      </div>
    );
  }

  const integrity = data && data.ok ? data.integrity : null;
  const legend = data && data.ok ? data.legend : null;
  const engineSource = data && data.ok ? data.crt_state.engine.source : null;
  const resolverSource = data && data.ok ? data.crt_state.resolver.source : null;
  const lifecycleSource = data && data.ok && data.crt_state.lifecycle
    ? data.crt_state.lifecycle.source : null;
  const lTone = sourceTone(lifecycleSource);
  const iTone = integrityTone(integrity && integrity.decision);
  const eTone = sourceTone(engineSource);
  const rTone = sourceTone(resolverSource);
  const sharedSource = data && data.ok ? data.crt_state.shared_construction?.source : null;
  const sTone = sourceTone(sharedSource);
  const statesPresent = legend ? legend.states_present || [] : [];
  const aliasing = legend ? legend.crt_aliasing : null;
  const parent = data?.ok ? data.parent_crt : null;
  const parentBars = data?.ok ? data.bars : [];
  const hoveredIndex = parentTime == null ? -1 :
    parentBars.findIndex(bar => parseWallClockToUnix(bar.time) === parentTime);
  const parentIndex = hoveredIndex >= 0 ? hoveredIndex : parentBars.length - 1;
  const selectParentBar = event => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key) || !parentBars.length) return;
    event.preventDefault();
    const index = Math.min(parentBars.length - 1, Math.max(0, parentIndex + (event.key === "ArrowLeft" ? -1 : 1)));
    const bar = parentBars[index];
    const time = parseWallClockToUnix(bar.time);
    if (time == null) return;
    parentCursor.current = time;
    setParentTime(time);
    chartRef.current?.setCrosshairPosition(bar.close, time, candleSeriesRef.current);
    redrawParentRef.current?.();
  };

  return (
    <div style={fullscreen ? { position: "fixed", inset: 0, zIndex: 1000, padding: 12, overflow: "auto",
                                display: "flex", flexDirection: "column", background: "var(--surface-card, #0b1220)" } : undefined}>
      <ChartLevelLegend/>
      {focusedTrade?.kind!=="setup" && focusedTrade && <PositionActionSummary direction={focusedTrade.direction}/>}
      {!fullscreen && <p className="muted">BUY/SELL are entry/exit action mappings from position direction; they do not confirm broker orders. {directionFilter && `Trade markers: ${directionFilter} only. `}Candle and engine-state context covers the full displayed window.</p>}
{!fullscreen && focusedTrade && <div className="data-notice" role="status"><strong>{focusedTrade.kind==="setup" ? `Selected unentered setup: ${focusedTrade.setup_id}` : `Selected trade: ${focusedTrade.trade_id}`}</strong><div>{focusedTrade.direction || "Direction not recorded"} · {focusedTrade.opened_at} UTC{focusedTrade.kind!=="setup" && ` → ${focusedTrade.closed_at || "Still open"}`}</div>{focusedTrade.kind==="setup" ? <div>Not entered: {focusedTrade.reason}. The yellow marker identifies the recorded refusal candle; no hypothetical entry, targets or profit are drawn.</div> : <div>Cyan candle borders identify this trade. Entry markers are blue and exit markers are purple. Saved entry, exit and stop/target levels are shown when trade overlays are enabled.</div>}{!loading && data?.ok && focusedTrade.kind!=="setup" && !(data.trades || []).some(t=>t.trade_id===focusedTrade.trade_id) && <div>No matching trade record is available in this chart window.</div>}{!loading && data?.ok && !data.bars?.length && <div>No recorded candles are available for these dates.</div>}</div>}
      {data?.recorded_clock?.status==="UNAVAILABLE" && <div className="data-notice">Recorded run clock is unverified. Trade and event markers are hidden: {data.recorded_clock.note}</div>}
      {/* ── toolbar ─────────────────────────────────────────────────── */}
      <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", marginBottom: 10, overflowWrap: "anywhere" }}>
        <span style={{ fontSize: 13, color: "var(--muted)" }}>
          <span className="mono">{runLabel || selectedRun}</span>
        </span>
        {integrity && (
          <span style={{ fontSize: 11, padding: "2px 8px", borderRadius: 6,
                          background: iTone.bg, color: iTone.fg }}>
            integrity {integrity.decision || "?"}
            {integrity.missing_pct != null ? ` · ${integrity.missing_pct}% missing` : ""}
          </span>
        )}
        {engineSource && (
          <span style={{ fontSize: 11, padding: "2px 8px", borderRadius: 6,
                          background: eTone.bg, color: eTone.fg }}>
            engine {engineSource}
          </span>
        )}
        {resolverSource && (
          <span style={{ fontSize: 11, padding: "2px 8px", borderRadius: 6,
                          background: rTone.bg, color: rTone.fg }}>
            resolver {resolverSource}
          </span>
        )}
        {sharedSource && (
          <span style={{ fontSize: 11, padding: "2px 8px", borderRadius: 6,
                          background: sTone.bg, color: sTone.fg }}>
            shared construction {sharedSource}
          </span>
        )}
        {lifecycleSource && (
          <span style={{ fontSize: 11, padding: "2px 8px", borderRadius: 6,
                          background: lTone.bg, color: lTone.fg }}>
            lifecycle {lifecycleSource}
          </span>
        )}
        {loading && <span style={{ fontSize: 11, color: "var(--muted)" }}>loading…</span>}

        <span style={{ marginLeft: "auto", display: "flex", gap: 2, border: "1px solid rgba(127,141,166,0.3)",
                        borderRadius: 6, overflow: "hidden" }}>
          {TIMEFRAMES.map((tf) => (
            <span key={tf} onClick={() => { setView(null); setTimeframe(tf); }} style={{
              fontSize: 12, padding: "4px 10px", cursor: "pointer",
              background: tf === timeframe ? "rgba(34,211,238,0.15)" : "transparent",
              color: tf === timeframe ? "var(--accent)" : "var(--muted)",
              fontWeight: tf === timeframe ? 600 : 400,
            }}>{tf}</span>
          ))}
        </span>
        {focusedTrade && (
          <button type="button" onClick={() => setShowFullRun(v => !v)} aria-pressed={showFullRun}
                  title={showFullRun ? "Zoom back to the selected trade (±24 bars)" : "Lift the trade-focus window and show the whole run"}
                  style={{ fontSize: 12, padding: "4px 10px", cursor: "pointer", borderRadius: 6,
                           border: "1px solid rgba(127,141,166,0.3)", background: "transparent", color: "var(--accent)" }}>
            {showFullRun ? "Back to trade window" : "Show full run"}
          </button>
        )}
        <button type="button" onClick={() => setFullscreen(f => !f)}
                aria-pressed={fullscreen} title={fullscreen ? "Exit full screen (Esc)" : "Full screen for tracing"}
                style={{ fontSize: 12, padding: "4px 10px", cursor: "pointer", borderRadius: 6,
                         border: "1px solid rgba(127,141,166,0.3)", background: "transparent", color: "var(--accent)" }}>
          {fullscreen ? "Exit full screen (Esc)" : "⛶ Full screen"}
        </button>
      </div>

      <div role="group" aria-label="Chart views" style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10 }}>
        {CHART_VIEWS.map((v) => (
          <button key={v.id} type="button" onClick={() => openView(v)} aria-pressed={view?.id === v.id}
                  title={`${v.timeframe} candles, last ${v.days} days of this run's data`}
                  style={{ fontSize: 12, padding: "4px 10px", cursor: "pointer", borderRadius: 6,
                           border: "1px solid rgba(127,141,166,0.3)",
                           background: view?.id === v.id ? "rgba(34,211,238,0.15)" : "transparent",
                           color: view?.id === v.id ? "var(--accent)" : "var(--muted)" }}>
            {v.label}
          </button>
        ))}
      </div>

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 8, fontSize: 12, color: "var(--muted)" }}>
        {[
          ["parentCrt", "Parent CRT tracks"],
          ["crt", "CRT ribbon (engine)"],
          ["resolverRibbon", "resolver ribbon"],
          ["sharedRibbon", "shared construction ribbon"],
          ["lifecycleRibbon", "lifecycle ribbon (who decided)"],
          ["trades", "trades + SL/TP"],
          ["events", "event pins"],
          ["gaps", "gap bands"],
        ].map(([key, label]) => (
          <label key={key} style={{ display: "flex", alignItems: "center", gap: 5, cursor: "pointer" }}>
            <input type="checkbox" checked={!!overlays[key]} onChange={() => toggleOverlay(key)} />
            {label}
          </label>
        ))}
      </div>

      {errorMsg && (
        <div className="card" style={{ padding: 14, marginBottom: 10, color: "#ef4444", fontSize: 13 }}>
          {errorMsg}
        </div>
      )}

      {/* ── chart + overlay canvases ────────────────────────────────── */}
      <div className="card" style={fullscreen ? { padding: "10px 12px 4px", flex: 1, minHeight: 0,
                                                   display: "flex", flexDirection: "column" } : { padding: "10px 12px 4px" }}>
        {overlays.parentCrt && parent && (
          <section aria-label="Parent CRT tracks" style={{ marginBottom: 10, flexShrink: 0 }}>
            <strong>Parent CRT tracks</strong>
            {parent.reason && <p className="muted">{parent.reason}</p>}
            {parent.tracks.length > 0 && (
              <>
                <div className="muted" style={{ display: "flex", flexWrap: "wrap", gap: "4px 12px", fontSize: 11 }}>
                  {Object.entries(PARENT_LABEL).map(([state, label]) => (
                    <span key={state}><span aria-hidden="true" style={{ display: "inline-block", width: 9, height: 9,
                      marginRight: 4, borderRadius: 2, background: PARENT_HEX[state] }} />{label}</span>
                  ))}
                </div>
                {parent.tracks.map(track => {
                  const key = `${track.timeframe}-${track.source}`;
                  const source = track.source === "recorded" ? "Recorded" : "Reconstructed";
                  return (
                    <div key={key} style={{ marginTop: 4 }}>
                      <div className="muted" style={{ fontSize: 11 }}>
                        <strong>{track.timeframe}</strong> · {source}{track.used_by_run ? " · Used by run" : " · Context only"}
                        {track.reason && ` · ${track.reason}`}
                      </div>
                      <canvas ref={el => { parentCanvases.current[key] = el; }} aria-hidden="true"
                              style={{ display: "block", width: "100%", height: 12 }} />
                    </div>
                  );
                })}
              </>
            )}
          </section>
        )}
        <div style={fullscreen ? { position: "relative", flex: 1, minHeight: 300 } : { position: "relative", height: 420 }}>
          <div ref={containerRef} style={{ position: "absolute", inset: 0 }} />
          <canvas ref={gapCanvasRef} style={{ position: "absolute", inset: 0, width: "100%",
                                               height: "100%", pointerEvents: "none" }} />
        </div>
        {overlays.crt && (
          <div style={{ marginTop: 4, flexShrink: 0 }}>
            <div style={{ position: "relative", height: 14 }}>
              <canvas ref={engineCanvasRef} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
            </div>
            <div style={{ fontSize: 10, color: "var(--muted)", marginTop: 1 }}>engine (spine)</div>
          </div>
        )}
        {overlays.resolverRibbon && (
          <div style={{ marginTop: 4, flexShrink: 0 }}>
            <div style={{ position: "relative", height: 14 }}>
              <canvas ref={resolverCanvasRef} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
            </div>
            <div style={{ fontSize: 10, color: "var(--muted)", marginTop: 1 }}>
              resolver (CRTStateResolver — different construction, see F-069)
            </div>
          </div>
        )}
        {overlays.sharedRibbon && (
          <div style={{ marginTop: 4, flexShrink: 0 }}>
            <div style={{ position: "relative", height: 14 }}>
              <canvas ref={sharedCanvasRef} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
            </div>
            <div style={{ fontSize: 10, color: "var(--muted)", marginTop: 1 }}>
              shared construction (the engine's own constructor + resolver step, recorded per bar in construction_trace; opt-in)
            </div>
          </div>
        )}
        {overlays.lifecycleRibbon && (
          <div style={{ marginTop: 4, flexShrink: 0 }}>
            <div style={{ position: "relative", height: 18 }}>
              <canvas ref={lifecycleCanvasRef} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
            </div>
            <div style={{ fontSize: 10, color: "var(--muted)", marginTop: 1, display: "flex", gap: 10, flexWrap: "wrap" }}>
              <span>lifecycle (resolver forms the setup, engine approves and trades; bottom strip = who decided)</span>
              {Object.keys(OWNER_LABEL).map((k) => (
                <span key={k} style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                  <span style={{ width: 10, height: 4, background: OWNER_HEX[k], display: "inline-block" }} />
                  {OWNER_LABEL[k]}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {overlays.parentCrt && parent?.tracks.length > 0 && parentIndex >= 0 && (
        <details className="card" style={{ marginTop: 8, padding: "8px 12px" }}>
          <summary>Parent states at {fmtWallClock(parseWallClockToUnix(parentBars[parentIndex].time))} UTC</summary>
          <div tabIndex={0} onKeyDown={selectParentBar} aria-label="Parent CRT bar details. Use left or right arrow to select a bar."
               className="muted" style={{ fontSize: 12, overflowWrap: "anywhere" }}>
            <div>Move the chart crosshair or use the arrow keys here to select a bar. Times are UTC.</div>
            {parent.tracks.map(track => (
              <div key={`${track.timeframe}-${track.source}`} style={{ marginTop: 6 }}>
                <strong>{track.timeframe} · {track.source}</strong>
                <ParentTrackDetails track={track} sample={track.samples[parentIndex]} />
              </div>
            ))}
            {parent.provenance && <div>Calendar {parent.provenance.calendar} · Reconstructed using chart implementation {parent.provenance.implementation_sha256.slice(0, 12)}</div>}
          </div>
        </details>
      )}

      {/* ── legend + provenance footer ──────────────────────────────── */}
      {legend && (
        <div style={{ marginTop: 10, fontSize: 11.5, color: "var(--muted)" }}>
          <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginBottom: 6 }}>
            {statesPresent.map((st) => (
              <span key={st} style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                <span style={{ width: 10, height: 10, borderRadius: 2, background: CRT_HEX[st] || CRT_HEX.UNAVAILABLE,
                                display: "inline-block" }} />
                {st.toLowerCase()}
              </span>
            ))}
          </div>
          <div>
            chart clock {legend.timestamp_clock || data.config_pin.timestamp_clock || "Unverified"} · recorded clock {data.recorded_clock?.recorded_basis || "Unverified"}
            {" · "}corpus sha {(data.config_pin.corpus_sha256 || "").slice(0, 12)}
            {data.config_pin.candle_source === "sealed_run_snapshot" && " · Candles from sealed UTC run snapshot"}
            {" · "}{aliasing && aliasing.note}
          </div>
          {/* G4 (2026-09-10): the RUN's own config, not the CURRENT active config — an
              archived run's states were produced under whatever config was active when
              it ran, which can differ from ACTIVE_VERSION today. */}
          <div style={{ marginTop: 2 }}>
            run config {data.config_pin.run_config_version || "?"}
            {data.config_pin.active_version && data.config_pin.run_config_version
              && data.config_pin.active_version !== data.config_pin.run_config_version && (
              <span style={{ color: "var(--warn, #c77)" }}>
                {" "}(current active is {data.config_pin.active_version} — do not read this chart as current behaviour)
              </span>
            )}
            {" · "}htf clock {data.config_pin.run_htf_clock_basis || "?"}
            {data.config_pin.run_htf_candles_per_range != null
              && ` (${data.config_pin.run_htf_candles_per_range} candles/window)`}
          </div>
          <div style={{ marginTop: 2 }}>descriptive only — no economic claim, no G001 (CLAUDE.md §6.5)</div>
        </div>
      )}
    </div>
  );
}
window.TradeChartPanel = TradeChartPanel;

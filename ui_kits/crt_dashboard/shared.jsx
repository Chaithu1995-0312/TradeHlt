// Sub-components shared by panels — Sidebar, KPI strip, common pills.

// Builds a readable run-dropdown label from a /api/runs entry, e.g.
// "2026-08-12 11:35 · 1 trade · -0.04R". Falls back to the bare run_id
// when the run has no summary JSON (metrics is null) or an unparseable id.
function runOptionLabel(r) {
  const m = /^run_(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})_/.exec(r.run_id || "");
  const ts = m ? `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}` : r.run_id;
  const met = r.metrics;
  if (!met) return ts;
  const n = met.approved_trades;
  const pnl = met.total_pnl_rr_net;
  const parts = [ts];
  if (n != null) parts.push(`${n} trade${n === 1 ? "" : "s"}`);
  if (pnl != null) parts.push(`${pnl >= 0 ? "+" : ""}${(+pnl).toFixed(2)}R`);
  return parts.join(" · ");
}

function Sidebar({ active, footer }) {
  const items = [
    { id: "Runtime",   icon: "M4 11 L10 5 L16 11 V16 H4 Z" },
    { id: "Research",  icon: "M6 12 A4 4 0 1 0 14 12 A4 4 0 1 0 6 12" },
    { id: "Models",    icon: "M5 7 H15 V15 H5 Z" },
    { id: "Trades",    icon: "M4 13 L7 9 L10 11 L14 6 L16 8" },
    { id: "Backtests", icon: "M5 9 H15 M5 12 H15 M5 15 H11" },
    { id: "System",    icon: "M10 6 V14 M6 10 H14" },
  ];
  return (
    <aside className="side">
      <div className="brand"><span className="logo" /> CRT</div>
      {items.map(it => (
        <a key={it.id}
           className={it.id === active ? "active" : ""}
           onClick={() => typeof window.__crtNav === 'function' && window.__crtNav(it.id)}
           style={{cursor: 'pointer'}}>
          <svg className="ico" width="14" height="14" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
            <path d={it.icon} />
          </svg>
          {it.id}
        </a>
      ))}
      <div className="footer">{footer}</div>
    </aside>
  );
}

function Kpi({ label, value, sub, tone, pill, monoSub }) {
  return (
    <div className="kpi">
      <div className="label">{label}</div>
      {pill ? <div><span className={`pill ${pill.kind}`}>{pill.text}</span></div> : <div className={`v ${tone || ""}`}>{value}</div>}
      {sub && <div className={`sub ${monoSub ? "mono" : ""}`}>{sub}</div>}
    </div>
  );
}

function SectionTitle({ index, title, subtitle }) {
  return (
    <div className="section-title">
      <h2>{index}. {title}</h2>
      <div className="sub">{subtitle}</div>
    </div>
  );
}

function StatusPill({ status }) {
  const map = {
    Completed: { tag: "ok" },
    ACTIVE:    { tag: "active" },
    Candidate: { tag: "candidate" },
    Archived:  { tag: "archived" },
  };
  const t = map[status] || { tag: "archived" };
  return <span className={`tag ${t.tag}`}>{status}</span>;
}

function CheckIcon({ tone = "#22c55e", size = 12 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke={tone} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" style={{ verticalAlign: "middle" }}>
      <path d="M3 8.5 L6.5 12 L13 4.5" />
    </svg>
  );
}

// ── TopBar ────────────────────────────────────────────────────
const TOP_TABS = [
  "Client Demo","Executive","Runtime","Trades","Research","Models","Backtests","System","Intelligence","Replay Lab"
];

function useRunEvidence(instrument, runId, refreshKey) {
  const [evidence,setEvidence] = React.useState(null), [error,setError] = React.useState("");
  React.useEffect(() => {
    let cancelled=false; setEvidence(null); setError("");
    if (!runId) return;
    window.ApiClient.fetchRunEvidence(instrument,runId).then(d=>{
      if (!cancelled) { if(!d.ok) throw new Error(d.error || "Evidence unavailable"); setEvidence(d); }
    }).catch(e=>{if(!cancelled)setError(e.message);});
    return()=>{cancelled=true;};
  },[instrument,runId,refreshKey]);
  return {evidence,error};
}

function EvidenceTables({evidence,showEvents=true}) {
  return <>
    <div className="data-notice">Recorded event sample · {evidence?.sample?.events ?? 0} events · {evidence?.source?.path || "No source"}<br/>{evidence?.source?.status !== "observed" ? "Event artifact unavailable." : evidence?.sample?.window_limited ? "Bounded tail of the artifact; counts describe this sample only." : "Complete readable event sample."}{evidence?.sample?.malformed_lines ? ` ${evidence.sample.malformed_lines} malformed records omitted.` : ""}{evidence?.sample?.partial_line_ignored ? " A partial write was omitted." : ""}</div>
    <div className="row" style={{gridTemplateColumns:"1fr 1fr",gap:14}}>
      <section className="card table-scroll"><div className="card-title">Observed transitions</div><table className="dt"><thead><tr><th>From</th><th>To</th><th>Count</th></tr></thead><tbody>{(evidence?.transitions || []).map((t,i)=><tr key={i}><td>{t.from}</td><td>{t.to}</td><td>{t.count}</td></tr>)}</tbody></table>{!evidence?.transitions?.length && <p>No recorded transitions in this sample.</p>}</section>
      <section className="card table-scroll"><div className="card-title">Event counts</div><table className="dt"><thead><tr><th>Event</th><th>Count</th></tr></thead><tbody>{(evidence?.event_counts || []).map(e=><tr key={e.event}><td>{e.event}</td><td>{e.count}</td></tr>)}</tbody></table></section>
    </div>
    {showEvents && <section className="card table-scroll" style={{marginTop:14}}><div className="card-title">Recorded event timeline · newest first</div><table className="dt"><thead><tr><th>Timestamp</th><th>Event</th><th>State</th><th>Reason</th></tr></thead><tbody>{(evidence?.events || []).map((e,i)=><tr key={i}><td className="mono">{e.timestamp || "Not recorded"}</td><td>{e.event}</td><td>{e.state_from || "—"} → {e.state_to || "—"}</td><td>{e.reason || "—"}</td></tr>)}</tbody></table>{!evidence?.events?.length && <p>No event records available.</p>}</section>}
  </>;
}

// Historical Run launches new backtests, so it needs no saved run selected.
function workspaceShortcutEnabled(page) { return page==="Client Demo" || page==="HistoricalRun" || page==="Admin" || page==="Research"; }

function TopBar({ activePage, onNav, instruments, selectedInstrument, instrumentLoading, status, onInstrumentChange, runs, selectedRun, runLoading, onRunChange, execDisabled, workspaceOnly=false }) {
  const modelVer = (status && status.active_model_version) ? status.active_model_version : "—";
  const instrumentSelectLoading = instrumentLoading && instruments.length <= 1;

  return (
    <header className="top-bar">
      <div className="top-bar-brand">
        <div className="brand-mark">CRT</div>
        <div className="brand-text">
          <span className="brand-name">CRT / TRADING SYSTEM</span>
          <span className="brand-tag">Intelligence. Traceability. Edge.</span>
        </div>
      </div>
      <nav className="top-bar-tabs" aria-label="Main navigation">
        {TOP_TABS.map(t => (
          <button key={t}
            type="button"
            aria-current={activePage === t ? "page" : undefined}
            className={`top-bar-tab${activePage === t ? " active" : ""}`}
            disabled={(workspaceOnly && !workspaceShortcutEnabled(t)) || (t === "Executive" && !!execDisabled)}
            title={workspaceOnly && !workspaceShortcutEnabled(t) ? "Open this screen from Client Workspace after selecting a saved run" : t === "Executive" && execDisabled ? "Select an instrument and a run to enable Executive Overview" : ""}
            style={(workspaceOnly && !workspaceShortcutEnabled(t)) || (t === "Executive" && execDisabled) ? { opacity: 0.45, cursor: "not-allowed" } : {}}
            onClick={() => onNav(t)}
          >{t === "Client Demo" ? "Client Workspace" : t}</button>
        ))}
      </nav>
      <div className="top-bar-right">

        {/* ── Instrument selector ── */}
        <div className="context-field" style={{ display:"flex", alignItems:"center", gap:6, marginRight:4 }}>
          <label htmlFor="dashboard-instrument">Instrument</label>
          {instrumentLoading && (
            <span style={{
              display:"inline-block", width:13, height:13, borderRadius:"50%",
              border:"2px solid rgba(167,139,250,0.25)", borderTopColor:"#a78bfa",
              animation:"tb-spin 0.7s linear infinite",
            }} />
          )}
          <select
            id="dashboard-instrument"
            aria-label="Instrument"
            value={selectedInstrument || "EURUSD"}
            disabled={instrumentSelectLoading}
            onChange={(e) => onInstrumentChange && onInstrumentChange(e.target.value)}
            style={{
              background:"#0f1e30", color:"var(--text-primary)", border:"1px solid #23364e",
              borderRadius:6, padding:"4px 10px", fontSize:11, fontWeight:600,
              cursor: instrumentSelectLoading ? "not-allowed" : "pointer",
              opacity: instrumentSelectLoading ? 0.6 : 1,
              outline:"none", appearance:"none", WebkitAppearance:"none",
              paddingRight:22, backgroundImage:
                "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M0 0l5 6 5-6z' fill='%237f8da6'/%3E%3C/svg%3E\")",
              backgroundRepeat:"no-repeat", backgroundPosition:"right 7px center",
            }}
          >
            {instruments.map(inst => (
              <option key={inst} value={inst}>{inst}</option>
            ))}
          </select>
        </div>

        {/* ── Run selector (per instrument) ── */}
        <div className="context-field context-run" style={{ display:"flex", alignItems:"center", gap:6, marginRight:4 }}>
          <label htmlFor="dashboard-run">Saved run</label>
          {runLoading && (
            <span style={{
              display:"inline-block", width:13, height:13, borderRadius:"50%",
              border:"2px solid rgba(34,211,238,0.25)", borderTopColor:"var(--action-primary)",
              animation:"tb-spin 0.7s linear infinite",
            }} />
          )}
          <select
            aria-label="Run"
            id="dashboard-run"
            value={selectedRun || ""}
            disabled={runLoading}
            onChange={(e) => onRunChange && onRunChange(e.target.value)}
            style={{
              background:"#0f1e30", color:"var(--text-primary)", border:"1px solid #23364e",
              borderRadius:6, padding:"4px 10px", fontSize:11, fontWeight:600,
              cursor: runLoading ? "not-allowed" : "pointer",
              opacity: runLoading ? 0.6 : 1,
              outline:"none", appearance:"none", WebkitAppearance:"none",
              paddingRight:22, backgroundImage:
                "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M0 0l5 6 5-6z' fill='%237f8da6'/%3E%3C/svg%3E\")",
              backgroundRepeat:"no-repeat", backgroundPosition:"right 7px center",
            }}
          >
            <option value="" disabled={runLoading}>{runLoading ? "Loading runs…" : "Select a run"}</option>
            {(runs || []).map(r => <option key={r.run_id} value={r.run_id}>{runOptionLabel(r)}</option>)}
          </select>
        </div>

        {/* ── Model version pill (per-instrument, dynamic) ── */}
        <div className="tb-pill">
          {modelVer !== "—" ? `Model: ${modelVer}` : "Model not reported"}
        </div>

        <div className="tb-pill">{selectedRun ? "Saved run" : "Choose a run"}</div>
      </div>
    </header>
  );
}

// ── SidebarNew ────────────────────────────────────────────────
const SIDEBAR_SECTIONS = [
  { header:"OVERVIEW", items:[
    { id:"Client Demo", label:"Client Workspace", icon:"◈" },
    { id:"Executive", label:"Executive",       icon:"⬛" },
  ]},
  { header:"RUNTIME", items:[
    { id:"Runtime",       label:"Live Monitor",   icon:"📡" },
    { id:"EventPipeline", label:"Event Pipeline", icon:"⚡" },
    { id:"SignalFlow",    label:"Signal Flow",    icon:"🔀" },
    { id:"Alerts",        label:"Alerts",         icon:"🔔" },
  ]},
  { header:"RESEARCH", items:[
    { id:"Research",    label:"Trading Playground", icon:"🔬" },
    { id:"Clusters",    label:"Cluster Explorer", icon:"⬡"  },
    { id:"SeqPatterns", label:"Seq. Patterns",    icon:"🔗", isNew:true },
    { id:"RegimeMap",   label:"Regime Map",       icon:"🗺" },
    { id:"OppMap",      label:"Opportunity Map",  icon:"📊" },
  ]},
  { header:"MODELS", items:[
    { id:"Models",       label:"Model Registry", icon:"🏛"  },
    { id:"Lineage",      label:"Lineage Graph",  icon:"🌿", isNew:true },
    { id:"DriftMonitor", label:"Drift Monitor",  icon:"📉" },
    { id:"ShadowCompare",label:"Shadow Compare", icon:"👥" },
    { id:"Promotions",   label:"Promotions",     icon:"🚀" },
  ]},
  { header:"TRADES", items:[
    { id:"Trades",         label:"Trade Explorer",  icon:"📋" },
    { id:"TradeTrace",     label:"Trade Trace",     icon:"🔍", isNew:true },
    { id:"Rejections",     label:"Rejections",      icon:"✗"  },
    { id:"SessionAnalysis",label:"Session Analysis",icon:"⏱" },
    { id:"TradeChart",     label:"Trade Chart",     icon:"📈", isNew:true },
  ]},
  { header:"BACKTESTS", items:[
    { id:"Backtests",   label:"Backtest Lab", icon:"🧪" },
    { id:"WalkForward", label:"Walk-Forward", icon:"↗"  },
    { id:"StressTests", label:"Stress Tests", icon:"⚠"  },
    { id:"MonteCarlo",  label:"Monte Carlo",  icon:"🎲" },
  ]},
  { header:"SYSTEM", items:[
    { id:"System",     label:"Infrastructure", icon:"🖥" },
    { id:"DataQuality",label:"Data Quality",   icon:"✓"  },
    { id:"LogsAudit",  label:"Logs & Audit",   icon:"📄" },
    { id:"Settings",   label:"Settings",       icon:"⚙"  },
  ]},
  { header:"KNOWLEDGE", items:[
    { id:"Knowledge", label:"Truth-tier RAG", icon:"📚", isNew:true },
  ]},
  { header:"ADMIN", items:[
    { id:"HistoricalRun", label:"Historical Run", icon:"\u{1F570}" },
  ]},
];

const SIDEBAR_PAGE_MAP = {
  Executive:"Executive",
  Runtime:"Runtime", EventPipeline:"Runtime", SignalFlow:"Runtime", Alerts:"Runtime",
  Research:"Research", Clusters:"Research", SeqPatterns:"Intelligence", RegimeMap:"Research", OppMap:"Research",
  Models:"Models", Lineage:"Models", DriftMonitor:"Models", ShadowCompare:"Models", Promotions:"Models",
  Trades:"Trades", TradeTrace:"Trades", Rejections:"Trades", SessionAnalysis:"Trades", TradeChart:"Trades",
  Backtests:"Backtests", WalkForward:"Backtests", StressTests:"Backtests", MonteCarlo:"Backtests",
  System:"System", DataQuality:"System", LogsAudit:"System", Settings:"System",
  Knowledge:"Knowledge",
  HistoricalRun:"Admin",
};

function SidebarNew({ activePage, activeSub, onNav, execDisabled, navigationOpen, workspaceOnly=false, researchNavigation=null }) {
  return (
    <nav id="dashboard-navigation" className={`sidebar-new${navigationOpen ? " navigation-open" : ""}`} aria-label="Section navigation">
      {SIDEBAR_SECTIONS.map(sec => (
        <div key={sec.header}>
          <div className="sidebar-section-header">{sec.header}</div>
          {sec.items.map(item => {
            const researchLink = researchNavigation?.links[item.id];
            const isActive = (researchLink && researchLink.view === researchNavigation.view) || activeSub === item.id ||
              (!activeSub && activePage === item.id) ||
              (!activeSub && item.id === "Executive" && activePage === "Executive");
            const needsWorkspace = workspaceOnly && !workspaceShortcutEnabled(item.id) && !researchLink;
            const isExecDisabled = needsWorkspace || (item.id === "Executive" && !!execDisabled);
            return (
              <button key={item.id} type="button"
                aria-current={isActive ? "page" : undefined}
                disabled={isExecDisabled}
                title={researchLink ? "Open this research execution screen" : needsWorkspace ? "Choose this check from Client Workspace" : undefined}
                className={`sidebar-item${isActive ? " active" : ""}${isExecDisabled ? " disabled" : ""}`}
                style={isExecDisabled ? { opacity: 0.45, cursor: "not-allowed" } : {}}
                onClick={() => {
                  if (isExecDisabled) return;
                  if (researchLink) {
                    window.location.assign(researchLink.href);
                    return;
                  }
                  const page = SIDEBAR_PAGE_MAP[item.id] || item.id;
                  onNav(page, item.id);
                }}
              >
                <span className="si-icon">{item.icon}</span>
                {item.label}
                {item.badge && <span className="si-badge">Demo</span>}
                {item.isNew && <span className="si-new">NEW</span>}
              </button>
            );
          })}
        </div>
      ))}
    </nav>
  );
}

// Position direction and order action are separate display fields. No orders are sent.
function positionActionLabels(direction) {
  const side=String(direction || "").toUpperCase();
  if(side==="LONG") return {direction:side,entry:"BUY",exit:"SELL"};
  if(side==="SHORT") return {direction:side,entry:"SELL",exit:"BUY"};
  return {direction:"Unassigned",entry:"Not recorded",exit:"Not recorded"};
}

function matchesDirection(record, direction) {
  const side=String(record.direction || "").toUpperCase();
  return !direction || (direction==="UNASSIGNED" ? !["LONG","SHORT"].includes(side) : side===direction);
}

const TRADE_LEVEL_STYLES=Object.freeze({
  entry_fill:{label:"Entry",color:"#60a5fa",lineStyle:0,lineWidth:2},
  sl:{label:"SL",color:"#f87171",lineStyle:2,lineWidth:2},
  tp1:{label:"TP1",color:"#4ade80",lineStyle:1,lineWidth:1},
  tp2:{label:"TP2",color:"#2dd4bf",lineStyle:3,lineWidth:2},
  exit_fill:{label:"Exit",color:"#c084fc",lineStyle:4,lineWidth:2},
});

function chartTradeLevelLines(trade) {
  return Object.entries(TRADE_LEVEL_STYLES).filter(([key])=>Number.isFinite(trade[key]) && trade[key]>0)
    .map(([key,style])=>({price:trade[key],color:style.color,lineStyle:style.lineStyle,lineWidth:style.lineWidth,
      axisLabelVisible:true,title:`${trade.trade_id || "Saved trade"} ${style.label}`}));
}

function DirectionScope({value,onChange,includeAll=true,includeUnassigned=false,label="Position direction"}) {
  const choices=[...(includeAll?[{id:"",label:"Combined overview"}]:[]),{id:"LONG",label:"LONG"},{id:"SHORT",label:"SHORT"},...(includeUnassigned?[{id:"UNASSIGNED",label:"Unassigned"}]:[])];
  return <div className="direction-scope" role="group" aria-label={label}>{choices.map(side=><button type="button" key={side.id} aria-pressed={value===side.id} className={`direction-choice ${side.id.toLowerCase()}${value===side.id?" selected":""}`} onClick={()=>onChange(side.id)}>{side.label}</button>)}</div>;
}

function PositionActionSummary({direction}) {
  const side=positionActionLabels(direction);
  return <div className="position-actions"><span className={`direction-badge ${side.direction.toLowerCase()}`}>Position: {side.direction}</span><span>Entry action: <b>{side.entry}</b></span><span>Exit action: <b>{side.exit}</b></span></div>;
}

function ChartLevelLegend() {
  return <div className="chart-level-legend" aria-label="Chart price level colors">{Object.values(TRADE_LEVEL_STYLES).map(level=><span key={level.label}><i style={{background:level.color}}/>{level.label}</span>)}</div>;
}

Object.assign(window, { Sidebar, Kpi, SectionTitle, StatusPill, CheckIcon, TopBar, SidebarNew, positionActionLabels, matchesDirection, TRADE_LEVEL_STYLES, chartTradeLevelLines, DirectionScope, PositionActionSummary, ChartLevelLegend });

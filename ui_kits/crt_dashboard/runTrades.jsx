// Presentation of canonical run analytics; financial calculations remain on the backend.
function RecordedRejectedSetups({evidence,onOpen}) {
  return <section className="card table-scroll" style={{marginTop:16}}>
    <div className="card-title">Recorded unentered setups</div>
    <p className="muted">{evidence?.displayScope ? `${evidence.rows.length} ${evidence.displayScope} records in the loaded event list` : `${evidence?.total ?? 0} refusal events recorded`}. Reasons are the original run's decisions; UTC display does not re-evaluate its session rules. Unrecorded directions remain Unassigned. Older unlogged failures are not reconstructed.</p>
    {evidence?.status==="partial" && <div className="data-notice">Some event lines are unreadable; this list is incomplete.</div>}
    {evidence?.truncated && <p className="muted">Showing the first {evidence.rows.length} events.</p>}
    {evidence?.rows?.length ? <table className="dt"><thead><tr><th>Chart time (UTC)</th><th>Original recorded time</th><th>Recorded reason</th><th>Event</th><th>Inspect</th></tr></thead><tbody>{evidence.rows.map(row=><tr key={row.setup_id}><td>{row.timestamp || "Clock unverified"}</td><td>{row.source_timestamp || "Not recorded"}</td><td>{row.reason}</td><td>{row.event}</td><td><button className="btn outline" disabled={!row.timestamp} title={row.clock_error || ""} onClick={()=>onOpen(row)}>View setup on chart</button></td></tr>)}</tbody></table> : <p>No refusal events available{evidence?.status==="missing" ? "; recorded event file is missing" : ""}.</p>}
  </section>;
}

function TradesPage({ activeSub, setActiveSub, selectedInstrument, selectedRun, runs, refreshKey, initialDirection="" }) {
  const tabs = ["Trade Explorer", "Trade Trace", "Rejections", "Session Analysis", "Trade Chart"];
  const subTabs = {TradeTrace:"Trade Trace",Rejections:"Rejections",SessionAnalysis:"Session Analysis",TradeChart:"Trade Chart"};
  const [tab,setTab] = React.useState(subTabs[activeSub] || tabs[0]);
  const [data,setData] = React.useState(null), [error,setError] = React.useState("");
  const [search,setSearch] = React.useState(""), [direction,setDirection] = React.useState(initialDirection);
  const [selectedTrade,setSelectedTrade] = React.useState("");
  const [chartFocus,setChartFocus] = React.useState(null);
  const changeDirection = value => {setDirection(value);setSelectedTrade("");setChartFocus(null);};
  const selectTab = name => {
    setTab(name);
    if(setActiveSub) setActiveSub(Object.keys(subTabs).find(key=>subTabs[key]===name) || "Trades");
  };
  const openTradeChart = trade => {
    setSelectedTrade(trade.trade_id);
    setChartFocus({instrument:selectedInstrument,run:selectedRun,trade});
    selectTab("Trade Chart");
  };
  const focusedTrade = chartFocus?.instrument===selectedInstrument && chartFocus?.run===selectedRun ? chartFocus.trade : null;
  const openSetupChart = setup => {
    setChartFocus({instrument:selectedInstrument,run:selectedRun,trade:{...setup,kind:"setup",opened_at:setup.timestamp,closed_at:setup.timestamp}});
    selectTab("Trade Chart");
  };
  React.useEffect(()=>{setTab(subTabs[activeSub] || tabs[0]);},[activeSub]);
  React.useEffect(()=>{
    let cancelled=false; setData(null);setError("");setSelectedTrade("");setChartFocus(null);
    if(!selectedRun) return;
    window.ApiClient.fetchBacktestLab(selectedInstrument,selectedRun).then(d=>{
      if(cancelled)return;if(!d.ok)throw new Error(d.error || "Run data unavailable");setData(d);
    }).catch(e=>{if(!cancelled)setError(e.message);});
    return()=>{cancelled=true;};
  },[selectedInstrument,selectedRun,refreshKey]);
  const fmt=(n,suffix="")=>n==null?"—":Number(n).toFixed(2)+suffix;
  const sideStats=data?.breakdowns?.direction?.find(group=>String(group.key).toUpperCase()===direction);
  const k=direction ? {total_r:sideStats?.sum_r,win_rate_pct:sideStats?.win_rate_pct,profit_factor:sideStats?.profit_factor,expectancy_r:sideStats?.avg_r,n_trades:direction==="UNASSIGNED" ? (data?data.trades.filter(t=>matchesDirection(t,direction)).length:null) : sideStats?.trades ?? (data?0:null),max_dd_r:null} : data?.kpis || {};
  const rows=(data?.trades || []).filter(t=>matchesDirection(t,direction) && `${t.trade_id} ${t.exit_reason} ${t.session}`.toLowerCase().includes(search.toLowerCase()));
  const trace=rows.find(t=>t.trade_id===selectedTrade) || rows[0];
  const rejected=data?.rejected_setups;
  const scopedRejections=direction && rejected ? {...rejected,displayScope:direction,rows:rejected.rows.filter(row=>matchesDirection(row,direction))} : rejected;
  const unassignedSetups=(rejected?.rows || []).filter(row=>matchesDirection(row,"UNASSIGNED")).length;
  const exportCsv=()=>{
    const fields=["trade_id","opened_at","closed_at","direction","entry_action_mapping","exit_action_mapping","entry_fill","exit_fill","r","exit_reason","session"];
    const cell=v=>'"'+String(v??"").replace(/"/g,'""')+'"';
    const csv=[fields.join(","),...rows.map(t=>{const actions=positionActionLabels(t.direction);const row={...t,entry_action_mapping:actions.entry,exit_action_mapping:actions.exit};return fields.map(f=>cell(row[f])).join(",");})].join("\r\n");
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download=`${selectedInstrument}-${direction || "combined"}-trades.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  return <div>
    <div className="page-header"><div><div className="page-title">Trades / Run Analytics</div><div className="page-sub">{selectedInstrument} · {direction || "Combined overview"} · {data?`${k.n_trades} trades`:"Select a run to inspect its records"}</div></div><button className="btn outline" onClick={exportCsv} disabled={!rows.length}>Export filtered CSV</button></div>
    <section className="card direction-context"><DirectionScope value={direction} onChange={changeDirection} includeUnassigned/>{["LONG","SHORT"].includes(direction) && <PositionActionSummary direction={direction}/>}<p className="muted">Position direction is separate from entry/exit action. BUY/SELL below are direction mappings, not broker order confirmations. Statistics use the selected direction's recorded backend breakdown.</p>{!!direction && direction!=="UNASSIGNED" && unassignedSetups>0 && <p className="muted">{unassignedSetups} loaded refusal events have no recorded direction. Inspect them in Unassigned.</p>}</section>
    {error && <div className="data-notice" role="alert">{error}</div>}
    {data?.recorded_clock && <div className="data-notice">{data.recorded_clock.status==="RESOLVED" ? "Chart and trace times are UTC. Original recorded timestamps remain available for comparison." : `Recorded clock is unverified: ${data.recorded_clock.note}. Trade markers and setup chart links are unavailable.`}</div>}
    {!selectedRun && <div className="data-notice">Select a saved run from the top bar.</div>}
    {selectedRun && !data && !error && <p role="status">Loading run analytics…</p>}
    <div className="kpis" style={{gridTemplateColumns:"repeat(6,1fr)",marginBottom:14}}>
      <Kpi label="Total PnL (R)" value={fmt(k.total_r)}/><Kpi label="Win Rate" value={fmt(k.win_rate_pct,"%")}/><Kpi label="Profit Factor" value={fmt(k.profit_factor)}/><Kpi label="Expectancy (R)" value={fmt(k.expectancy_r)}/><Kpi label="Trades" value={k.n_trades??"—"}/><Kpi label="Max Drawdown (R)" value={direction?"Not supplied":fmt(k.max_dd_r)}/>
    </div>
    <div className="tab-controls" role="tablist" aria-label="Trade analysis">{tabs.map(t=><button key={t} role="tab" aria-selected={tab===t} className={`btn ${tab===t?"":"outline"}`} onClick={()=>selectTab(t)}>{t}</button>)}</div>
    {tab==="Trade Explorer" && <>
      <div className="card"><div className="card-title">Equity curve · {direction || "Combined overview"}</div>{direction?<p className="muted">Direction-specific equity and drawdown are not supplied by this run API. Use Combined overview for the recorded whole-run equity curve.</p>:data?.equity?.length?<LineChart values={data.equity.map(e=>e.cum_r)} color="#22c55e" height={180}/>:<p className="muted">No trade equity points recorded.</p>}</div>
      <div className="toolbar-actions" style={{margin:"14px 0"}}><input className="input" aria-label="Search trades" placeholder="Search ID, exit reason or session" value={search} onChange={e=>setSearch(e.target.value)}/><span className="muted">{rows.length} matching records</span></div>
      <div className="card table-scroll"><table className="dt"><thead><tr>{["Trade","Opened","Position direction","Entry action","Exit action","Entry price","Exit price","Net R","Exit reason","Session"].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((t,i)=><tr key={t.trade_id || i}><td><button className="btn outline" onClick={()=>{setSelectedTrade(t.trade_id);selectTab("Trade Trace");}}>{t.trade_id || `Trade ${i+1}`}</button></td><td className="mono">{t.opened_at}</td><td><span className={`direction-badge ${t.direction?.toLowerCase()}`}>{t.direction || "Unassigned"}</span></td><td>{positionActionLabels(t.direction).entry}</td><td>{positionActionLabels(t.direction).exit}</td><td>{t.entry_fill??"—"}</td><td>{t.exit_fill??"—"}</td><td>{fmt(t.r)}</td><td>{t.exit_reason}</td><td>{t.session}</td></tr>)}{!rows.length && <tr><td colSpan={10}>No trades match this direction and the current filters.</td></tr>}</tbody></table></div>
    </>}
    {tab==="Trade Trace" && <div className="card"><div className="card-title">Recorded trade lifecycle · {direction || "Combined overview"}</div>{trace?<><PositionActionSummary direction={trace.direction}/><div className="toolbar-actions"><select className="select" aria-label="Trace trade" value={trace.trade_id} onChange={e=>setSelectedTrade(e.target.value)}>{rows.map((t,i)=><option key={i} value={t.trade_id}>{t.trade_id || `Trade ${i+1}`}</option>)}</select><button className="btn" disabled={data.recorded_clock?.status!=="RESOLVED"} onClick={()=>openTradeChart(trace)}>View trade on chart</button></div><dl className="detail-grid">{Object.entries(trace).map(([key,value])=><React.Fragment key={key}><dt>{key.replace(/_/g," ")}</dt><dd>{value==null?"Not recorded":String(value)}</dd></React.Fragment>)}</dl><p className="muted">Open this trade's recorded candles with highlighted entry, exit and saved levels.</p></>:<p>No recorded trades match this direction and the current filters.</p>}</div>}
    {tab==="Rejections" && !direction && <div className="card"><div className="card-title">Recorded rejection reasons · combined overview</div><table className="dt"><thead><tr><th>Reason</th><th>Count</th></tr></thead><tbody>{Object.entries(data?.funnel?.rejection_reasons || {}).map(([reason,count])=><tr key={reason}><td>{reason}</td><td>{String(count)}</td></tr>)}</tbody></table>{!Object.keys(data?.funnel?.rejection_reasons || {}).length && <p className="muted">No rejection reason counts recorded for this run.</p>}</div>}
    {tab==="Session Analysis" && <div className="card table-scroll"><div className="card-title">Session analysis · {direction || "Combined overview"}</div>{direction?<p>Session results separated by direction are not supplied. Use Combined overview to inspect whole-run session results.</p>:(data?.breakdowns?.session || []).length?<table className="dt"><thead><tr><th>Session</th><th>Trades</th><th>Win rate</th><th>Net R</th><th>Average R</th></tr></thead><tbody>{data.breakdowns.session.map(s=><tr key={s.key}><td>{s.key}</td><td>{s.trades}</td><td>{fmt(s.win_rate_pct,"%")}</td><td>{fmt(s.sum_r)}</td><td>{fmt(s.avg_r)}</td></tr>)}</tbody></table>:<p>No session breakdown recorded.</p>}</div>}
    {tab==="Trade Chart" && <><div className="toolbar-actions" style={{marginBottom:12}}><button className="btn outline" onClick={()=>selectTab("Trade Trace")}>Back to trade trace</button>{focusedTrade && <button className="btn outline" onClick={()=>setChartFocus(null)}>Show latest candles</button>}</div><TradeChartPanel selectedInstrument={selectedInstrument} selectedRun={selectedRun} runs={runs} focusedTrade={focusedTrade} directionFilter={direction}/></>}
    {(tab==="Trade Trace" || tab==="Rejections") && data && <RecordedRejectedSetups evidence={scopedRejections} onOpen={openSetupChart}/>}
  </div>;
}
window.TradesPage=TradesPage;

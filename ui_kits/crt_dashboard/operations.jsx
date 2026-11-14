// Current operations are independent of historical run selection.
function operationsId(){return window.crypto?.randomUUID?window.crypto.randomUUID():`${Date.now()}-${Math.random()}`;}
async function operationsCall(action,body,token){
  const response=await fetch('/api/operations/'+action,body?{method:'POST',headers:{'Content-Type':'application/json','X-Operations-Token':token},body:JSON.stringify(body)}:{signal:AbortSignal.timeout(15000)});
  const value=await response.json();if(!response.ok || value.ok===false)throw Error(value.error || 'Operation unavailable');return value;
}
function ComparisonPanel({report}){
  const [comparison,setComparison]=React.useState(report.comparison || null),[error,setError]=React.useState(''),[busy,setBusy]=React.useState(false);
  async function load(){setBusy(true);setError('');try{const status=await operationsCall('status');const result=await operationsCall('comparison',{execution_id:report.execution_id},status.token);setComparison(result.comparison);}catch(reason){setError(reason.message);}finally{setBusy(false);}}
  const pct=v=>v==null?'Unavailable':`${Number(v).toFixed(2)}%`;
  return <section className="card" aria-label="Buy-and-hold comparison"><div className="card-title">Strategy vs buy-and-hold</div>
    {!comparison && <><p>Compare this research window with a passive LONG position using the same account capital and investment budget.</p><button className="btn outline" disabled={busy || !report.execution_id} onClick={load}>{busy?'Reading comparison…':'Calculate comparison'}</button></>}
    {error && <p role="alert">{error}</p>}
    {comparison && <><p><strong>{comparison.status}</strong>{comparison.reason?` · ${comparison.reason}`:''}</p>
      {comparison.basis && <><p>{comparison.basis.start_utc} → {comparison.basis.end_utc} UTC · initial capital ₹{comparison.basis.initial_capital_inr.toLocaleString()} · investment budget ₹{comparison.basis.allocation_budget_inr.toLocaleString()} · residual cash ₹{Math.round(comparison.basis.residual_cash_inr).toLocaleString()}.</p>
      <div className="kpis"><Kpi label="Strategy booked net return" value={pct(comparison.strategy_net_return_pct)}/><Kpi label="Buy-and-hold gross return" value={pct(comparison.gross_return_pct)}/><Kpi label="Buy-and-hold net return" value={pct(comparison.net_return_pct)}/><Kpi label="Strategy minus passive (pp)" value={comparison.difference_percentage_points==null?'Not comparable':Number(comparison.difference_percentage_points).toFixed(2)}/></div>
      <p className="muted">LONG market reference, including for SHORT strategies. Tax is applied at realization. Net differences are shown only when both account and cost bases are complete.</p>
      <div className="hypothesis-selectors"><div><strong>Passive gross equity (INR)</strong><LineChart values={(comparison.series || []).map(row=>row.passive_gross_equity_inr)}/></div><div><strong>Strategy booked cash (INR; unrealized P&amp;L excluded)</strong><LineChart values={(comparison.series || []).map(row=>row.strategy_booked_equity_inr)}/></div></div><p className="muted">Charts share the evaluated dates and use independent vertical scales. Passive gross mark-to-market and booked strategy cash have different path bases; use the complete net return figures above for the endpoint comparison.</p>
      <details><summary>Passive gross equity and comparison evidence</summary><p>{comparison.basis.price} · cost source: {comparison.basis.cost_source}</p><p>Passive gross maximum drawdown: {pct(comparison.passive_gross_max_drawdown_pct)}</p><div className="table-scroll" style={{maxHeight:320}}><table className="dt"><thead><tr><th>UTC time</th><th>Passive gross equity (INR)</th><th>Strategy booked cash (INR)</th></tr></thead><tbody>{(comparison.series || []).slice(0,200).map((row,i)=><tr key={i}><td>{row.timestamp}</td><td>{row.passive_gross_equity_inr}</td><td>{row.strategy_booked_equity_inr}</td></tr>)}</tbody></table></div><p>Showing up to 200 rows; the exported comparison contains the full series.</p><button className="btn outline" onClick={()=>researchDownload(comparison,'buy-and-hold-comparison.json')}>Export comparison</button></details></>}
      <ul>{(comparison.limits || []).map(text=><li key={text}>{text}</li>)}</ul></>}
  </section>;
}
function OperationsControl({selectedInstrument,selectedRun}){
  const [strategyError,setStrategyError]=React.useState(''),[connectionError,setConnectionError]=React.useState('');
  const [data,setData]=React.useState(null),[error,setError]=React.useState(''),[open,setOpen]=React.useState(false),[tab,setTab]=React.useState('safety'),[busy,setBusy]=React.useState(false),[reviewed,setReviewed]=React.useState(false),[strategy,setStrategy]=React.useState('S2'),[strategies,setStrategies]=React.useState([]),[task,setTask]=React.useState('inspect_run');
  async function refresh(){try{const value=await operationsCall('status');setData(value);setError('');}catch(reason){setError(reason.message);}}
  React.useEffect(()=>{
    let cancelled=false,timer;
    async function poll(){
      if(!document.hidden){
        try{
          const value=await operationsCall('status');
          if(!cancelled){setData(value);setConnectionError('');}
        }catch(reason){
          if(!cancelled)setConnectionError(reason.message);
        }
      }
      if(!cancelled)timer=setTimeout(poll,3000);
    }
    poll();
    return()=>{cancelled=true;clearTimeout(timer);};
  },[]);
  React.useEffect(()=>{
    if(!open || tab!=='paper' || strategies.length)return;
    let cancelled=false;
    setStrategyError('');
    window.ApiClient.fetchResearchCapabilities().then(value=>{
      if(value.ok!==true)throw Error(value.error || 'Registered strategies unavailable');
      if(!cancelled)setStrategies(value.strategies || []);
    }).catch(reason=>{if(!cancelled)setStrategyError(reason.message);});
    return()=>{cancelled=true;};
  },[open,tab,strategies.length]);
  React.useEffect(()=>{setReviewed(false);},[tab,data?.safety?.revision,data?.paper_profile?.config?.sha256,data?.paper_profile?.policy_sha256]);
  async function act(action,body){if(!data || busy)return;setBusy(true);setError('');try{await operationsCall(action,body,data.token);setReviewed(false);await refresh();}catch(reason){setError(reason.message);}finally{setBusy(false);}}
  const safety=data?.safety,halted=safety?.tripped || !safety?.initialized || !safety?.ok;
  const safetyLabel=!safety?'Safety unavailable':!safety.ok?'Safety unknown — entries blocked':!safety.initialized?'Safety not initialized':safety.tripped?'New entries halted':'Entry guard ready';
  return <section className="operations-control" aria-label="Trading operations"><div className="operations-bar"><strong>{safetyLabel}</strong><span className="muted">{safety?.enforcement?.replaceAll('_',' ').toLowerCase()}</span><button className="btn outline" disabled={busy || !data} onClick={()=>act('safety',{action:'halt',request_id:operationsId()})}>Halt new entries</button><button className="btn outline" aria-expanded={open} onClick={()=>setOpen(!open)}>{open?'Close operations':'Operations'}</button></div>
    {error && <p className="data-notice" role="alert">{error}</p>}
    {connectionError && <p className="data-notice" role="alert">Operations connection: {connectionError}</p>}
    {open && <div className="card"><div className="toolbar-actions" role="group" aria-label="Operations screens">{[['safety','Safety'],['paper','Paper trading'],['mt5','MT5 demo'],['agents','Agent tasks'],['comparison','Comparisons']].map(([id,label])=><button className="btn outline" key={id} aria-pressed={tab===id} onClick={()=>setTab(id)}>{label}</button>)}</div>
    {tab==='mt5' && <MT5DemoPanel token={data?.token} halted={halted}/>}
    {tab==='comparison' && <OperationsComparisons/>}
    {tab==='safety' && <><h3>Global entry safety</h3><p>Halting blocks new entries across instruments. Protective exits continue. It does not close existing positions or stop research jobs.</p><p>Revision {safety?.revision ?? 'unknown'} · {safety?.enforcement || 'UNKNOWN'}. No worker confirmations means enforcement is unconfirmed for running workers.</p><p>Automatic latches: {Object.values(safety?.automatic_latches || {}).join(', ') || 'None recorded'}.</p>
      <ul>{(safety?.consumers || []).map(row=><li key={row.id}>{row.id} · revision {row.revision} · {row.fresh?'recent acknowledgement':'stale acknowledgement'}</li>)}</ul>
      <label className="research-review"><input type="checkbox" checked={reviewed} onChange={event=>setReviewed(event.target.checked)}/>I reviewed this safety revision, the loss latches and outstanding exposure.</label><button className="btn outline" disabled={busy || !reviewed || !safety?.ok || (!halted && safety?.initialized)} onClick={()=>act('safety',{action:safety.initialized?'resume':'initialize',request_id:operationsId(),reviewed:true,expected_revision:safety.revision})}>{safety?.initialized?'Resume entries after review':'Initialize entry safety after review'}</button></>}
    {tab==='paper' && <><h3>Forward paper trading</h3><p>BTCUSDT · M15 · LONG · live public market data · simulated account only. Strategy signals use closed bars; simulated orders use a later fresh observed price and the declared account costs. No funded venue is reachable.</p>
      {data?.paper_profile?.ok?<p>Capital ₹{data.paper_profile.account.capital_inr.toLocaleString()} · per-trade notional cap ₹{data.paper_profile.account.notional_cap_inr?.toLocaleString()} · stop budget ₹{data.paper_profile.account.max_sl_inr.toLocaleString()} · minimum TP2 net ₹{data.paper_profile.account.minimum_net_inr.toLocaleString()}. {data.paper_profile.feed}. Price excursions between observations are not simulated.</p>:<p role="alert">Paper profile unavailable: {data?.paper_profile?.reason || 'Loading'}</p>}
      <label htmlFor="paper-strategy">Registered paper strategy</label><select id="paper-strategy" className="select" value={strategy} disabled={busy || !strategies.length} onChange={event=>{setStrategy(event.target.value);setReviewed(false);}}>{!strategies.length && <option value={strategy}>{strategyError ? "Registered strategies unavailable" : "Loading registered strategies…"}</option>}{strategies.map(row=><option key={row.id} value={row.id}>{row.name}</option>)}</select><label className="research-review"><input type="checkbox" checked={reviewed} onChange={event=>setReviewed(event.target.checked)}/>I reviewed the simulated profile; current account restrictions and configured costs apply.</label><button className="btn" disabled={busy || !reviewed || halted || !data?.paper_profile?.ok || !strategies.some(row=>row.id===strategy)} onClick={()=>act('paper/start',{instrument:'BTCUSDT',strategy_id:strategy,request_id:operationsId(),reviewed:true,expected_config:data?.paper_profile?.config,expected_policy_sha256:data?.paper_profile?.policy_sha256})}>Start paper session</button>
      {(data?.paper?.sessions || []).length===0 && <p>No paper sessions yet. Starting a session connects to public market data.</p>}
      {(data?.paper?.sessions || []).map(row=><div className="data-notice" key={row.session_id}><strong>{row.strategy_id} · {row.status} · {row.session_id.slice(0,12)}</strong><p>Feed {row.feed_status} · last market time {row.last_market_time || 'waiting'} · price {row.last_price ?? '—'} · booked balance ₹{row.booked_balance_inr?.toLocaleString() ?? '—'} · {row.trades?.length || 0} closed trades.</p><p>{row.scope}</p><p>Estimated liquidation equity: {row.estimated_liquidation_equity_inr==null ? "Unavailable (incomplete costs)" : "₹"+Number(row.estimated_liquidation_equity_inr).toLocaleString()}.</p><p>{row.open_position?`Open simulated position: ${row.open_position.position_size} lots · entry ${row.open_position.entry_price_fill} · stop ${row.open_position.sl_price} · target ${row.open_position.tp2_price}`:'No open simulated position.'}</p>{row.entry_block_reason && <p>{row.entry_block_reason}</p>}<button className="btn outline" disabled={busy || row.status==='STOPPED'} onClick={()=>act('paper/stop',{session_id:row.session_id})}>Stop entries; manage open position</button>{row.status==='INTERRUPTED_REQUIRES_RECOVERY' && <button className="btn outline" disabled={busy || !reviewed} onClick={()=>act('paper/start',{instrument:'BTCUSDT',strategy_id:row.strategy_id,request_id:operationsId(),reviewed:true,recover_session_id:row.session_id,expected_config:data?.paper_profile?.config,expected_policy_sha256:data?.paper_profile?.policy_sha256})}>Recover and reconcile session</button>}<details><summary>Simulated trade ledger</summary><pre className="operations-json">{JSON.stringify(row.trades,null,2)}</pre></details></div>)}</>}
    {tab==='agents' && <><h3>Agent tasks through tools</h3><p>Choose a bounded task. The agent runs registered read-only tools and records each call and result. Run inspection uses the selected saved run; research preparation and paper monitoring do not need one.</p><label htmlFor="operations-agent-task">Agent task</label><select id="operations-agent-task" className="select" value={task} onChange={event=>setTask(event.target.value)}>{Object.entries(data?.agents?.choices || {}).map(([id,label])=><option key={id} value={id}>{label}</option>)}</select><button className="btn" disabled={busy || (['inspect_run','explain_rejections'].includes(task) && !selectedRun)} onClick={()=>act('agent/start',{task,instrument:selectedInstrument,run_id:selectedRun || '',request_id:operationsId()})}>Run agent task</button>
      {(data?.agents?.tasks || []).map(row=><div className="data-notice" key={row.task_id}><strong>{data?.agents?.choices?.[row.request.task] || row.request.task} · {row.status}</strong>{row.error && <p role="alert">{row.error}</p>}<ol>{row.steps.map((step,i)=><li key={i}>{step.tool} · {step.outcome} · {step.latency_ms} ms{step.error?` · ${step.error}`:''}<details><summary>Tool result evidence</summary><pre className="operations-json">{JSON.stringify(step.result,null,2)}</pre></details></li>)}</ol>{['QUEUED','RUNNING'].includes(row.status) && <button className="btn outline" onClick={()=>act('agent/cancel',{task_id:row.task_id})}>Cancel remaining steps</button>}</div>)}</>}
    </div>}
  </section>;
}

function OperationsComparisons(){
  const [rows,setRows]=React.useState([]),[selected,setSelected]=React.useState(''),[report,setReport]=React.useState(null),[error,setError]=React.useState('');
  React.useEffect(()=>{let cancelled=false;window.ApiClient.listResearchExecutions().then(value=>{if(!cancelled)setRows((value.executions || []).filter(row=>row.summary && row.request?.method!=='scanner_results'));}).catch(reason=>{if(!cancelled)setError(reason.message);});return()=>{cancelled=true;};},[]);
  React.useEffect(()=>{let cancelled=false;setReport(null);setError('');if(selected)window.ApiClient.fetchResearchResult(selected).then(value=>{if(!cancelled){if(value.ok===false || !value.report)throw Error(value.error || 'No completed report');setReport(value.report);}}).catch(reason=>{if(!cancelled)setError(reason.message);});return()=>{cancelled=true;};},[selected]);
  return <section aria-label="Research comparisons"><h3>Research results and passive reference</h3><p>Open completed account research independently of the saved-run selector. Comparisons require the original data and configuration; missing evidence stays unavailable.</p><label htmlFor="operations-comparison-report">Completed research report</label><select id="operations-comparison-report" className="select" value={selected} onChange={event=>setSelected(event.target.value)}><option value="">Select a completed report</option>{rows.map(row=><option key={row.execution_id} value={row.execution_id}>{row.request.instrument} · {row.request.direction} · {row.request.strategy_id} · {row.launched_at || row.execution_id.slice(0,12)}</option>)}</select>{!rows.length && <p>No completed account research reports are available.</p>}{error && <p role="alert">{error}</p>}{selected && !report && !error && <p role="status">Loading recorded report…</p>}{report && <ComparisonPanel key={selected} report={report}/>}</section>;
}

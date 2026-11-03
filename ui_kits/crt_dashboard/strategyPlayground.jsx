// Trading Playground: recorded evidence and read-only recurrence checks.
function playgroundReports(rows,instrument,direction,strategyId) {
  return (rows || []).filter(row=>row.summary && row.request?.instrument===instrument &&
    row.request?.direction===direction && row.request?.method!=='scanner_results' &&
    (!strategyId || row.request.strategy_id===strategyId));
}
function playgroundReviewCurrent(scan,executionId,now=Date.now()) {
  const signal=scan?.signal;
  return scan?.execution_id===executionId && scan?.execution_mode==='REVIEW_ONLY' &&
    signal?.status==='MATCH_FOR_REVIEW' && Number.isFinite(Date.parse(signal.expires_at_utc)) &&
    Date.parse(signal.expires_at_utc)>now;
}
function playgroundValue(value) {return value==null?'Unavailable':Number(value).toLocaleString(undefined,{maximumFractionDigits:6});}
function StrategyPlayground({instrument,direction,strategyId,refreshKey}) {
  const [rows,setRows]=React.useState([]),[selected,setSelected]=React.useState(''),[analysis,setAnalysis]=React.useState(null);
  const [error,setError]=React.useState(''),[scanError,setScanError]=React.useState(''),[scan,setScan]=React.useState(null);
  const [loading,setLoading]=React.useState(false),[scanning,setScanning]=React.useState(false),[watch,setWatch]=React.useState(false);
  const [reviewed,setReviewed]=React.useState(false),[clock,setClock]=React.useState(Date.now()),[token,setToken]=React.useState('');
  const generation=React.useRef(0),inflight=React.useRef(false);
  const reports=playgroundReports(rows,instrument,direction,strategyId);
  React.useEffect(()=>{let cancelled=false;setRows([]);setSelected('');setError('');
    window.ApiClient.listResearchExecutions().then(value=>{if(!cancelled){if(value.ok===false)throw Error(value.error || 'Research history unavailable');setRows(value.executions || []);}})
      .catch(reason=>{if(!cancelled)setError(reason.message);});
    return()=>{cancelled=true;};
  },[instrument,direction,strategyId,refreshKey]);
  React.useEffect(()=>{
    const revision=++generation.current;setAnalysis(null);setScan(null);setWatch(false);setReviewed(false);setScanError('');setLoading(!!selected);
    if(!selected)return;
    operationsCall('status').then(async status=>{
      if(revision!==generation.current)return;setToken(status.token);
      const value=await operationsCall('playground/analyze',{execution_id:selected},status.token);
      if(revision===generation.current){setAnalysis(value);setError('');}
    }).catch(reason=>{if(revision===generation.current)setError(reason.message);})
      .finally(()=>{if(revision===generation.current)setLoading(false);});
    return()=>{generation.current++;};
  },[selected]);
  async function checkLatest(){
    if(inflight.current || !analysis || !token)return;
    const revision=generation.current;inflight.current=true;setScanning(true);setScanError('');
    try{
      const value=await operationsCall('playground/scan',{execution_id:selected},token);
      if(revision===generation.current){setScan(value);setReviewed(false);setClock(Date.now());}
    }catch(reason){if(revision===generation.current){setScan(null);setReviewed(false);setWatch(false);setScanError(reason.message);}}
    finally{inflight.current=false;setScanning(false);}
  }
  React.useEffect(()=>{if(!watch)return;checkLatest();const timer=setInterval(checkLatest,15000);return()=>clearInterval(timer);},[watch,selected,analysis,token]);
  React.useEffect(()=>{if(!scan)return;const timer=setInterval(()=>setClock(Date.now()),1000);return()=>clearInterval(timer);},[scan]);
  const selectedReport=reports.find(row=>row.execution_id===selected);
  const liveSupported=selectedReport?.request?.instrument==='BTCUSDT' && selectedReport?.source?.timeframe==='M15' && direction==='LONG';
  const canScan=!!analysis?.config_current && !!analysis?.source_current && liveSupported;
  const current=playgroundReviewCurrent(scan,selected,clock),signal=scan?.signal;
  function exportReview(){
    if(!current || !reviewed)return;
    researchDownload({schema:'strategy_trade_review_v1',execution_mode:'REVIEW_ONLY',execution_id:selected,
      instrument,direction,strategy_id:selectedReport.request.strategy_id,validation:scan.validation,
      signal,config:analysis.config,warnings:scan.warnings,reviewed_at:new Date().toISOString(),
      account_approval:'NOT_EVALUATED'},instrument+'-'+selectedReport.request.strategy_id+'-trade-review.json');
  }
  return <section className="card strategy-playground" aria-label="Trading Playground">
    <div className="playground-heading"><div><h2>From backtest to the next setup</h2><p className="muted">Find the strategy, inspect its entry FMs and timing, then review a fresh recurrence.</p></div><span className="playground-mode">Trade review</span></div>
    <ol className="playground-steps"><li><strong>1 · Backtest</strong><span>Run exploration below, then a separate holdout.</span></li><li><strong>2 · Inspect evidence</strong><span>Compare winning and losing entries, FMs and UTC hours.</span></li><li><strong>3 · Review recurrence</strong><span>Check the configured strategy on a fresh closed bar.</span></li></ol>
    <label htmlFor="playground-report">Completed {instrument} {direction} strategy backtest</label>
    <select className="select" id="playground-report" value={selected} onChange={event=>setSelected(event.target.value)}>
      <option value="">Choose a completed backtest</option>{reports.map(row=><option key={row.execution_id} value={row.execution_id}>{row.request.strategy_id} · {RESEARCH_METHOD_LABELS[row.request.method] || 'Exploration'} · {row.summary.statistics?.trades ?? 0} trades · {row.source?.start_utc?.slice(0,10)} to {row.source?.end_utc?.slice(0,10)}</option>)}
    </select>
    {!reports.length && <p className="data-notice">No completed backtest for this selection yet. Choose a strategy below, use Exploration and run a date window. Zero-trade results will remain visible.</p>}
    {error && <p className="data-notice" role="alert">{error}</p>}
    {loading && <p role="status">Reading recorded entry evidence and source fingerprints…</p>}
    {analysis && <>
      <div className="playground-metrics"><div><span>Evidence</span><strong>{analysis.validation==='HOLDOUT_PASSED'?'Passing holdout':'Exploratory'}</strong></div><div><span>Booked entries</span><strong>{analysis.statistics.trades}</strong></div><div><span>Mean net R</span><strong>{researchR(analysis.statistics.avg_r)}</strong></div><div><span>Winning trades</span><strong>{analysis.statistics.win_rate_pct==null?'—':analysis.statistics.win_rate_pct+'%'}</strong></div></div>
      <p className="muted">Evidence from {analysis.selection.strategy_id} · {analysis.source.timeframe} · configuration {analysis.config?.version}. {analysis.source_current && analysis.config_current?'Source and configuration match.':'Historical evidence; current-source check required.'}</p>
      {analysis.warnings.length>0 && <div className="data-notice"><ul>{analysis.warnings.map(text=><li key={text}>{text}</li>)}</ul></div>}
      <div className="playground-evidence-grid"><section><h3>When entries performed better</h3><p className="muted">Grouped by the hour the signal became available, in UTC. Includes losses. A time filter needs a separate test.</p>
        {analysis.timing.length?<div className="table-scroll"><table className="dt"><thead><tr><th>UTC close hour</th><th>Trades</th><th>Win rate</th><th>Mean net R</th><th>Sample</th></tr></thead><tbody>{analysis.timing.map(row=><tr key={row.hour_utc}><td>{String(row.hour_utc).padStart(2,'0')}:00–{String(row.hour_utc).padStart(2,'0')}:59</td><td>{row.trades}</td><td>{row.win_rate_pct}%</td><td>{researchR(row.avg_r)}</td><td>{row.sample_sufficient?'At least '+analysis.minimum_bucket_trades:'Small sample'}</td></tr>)}</tbody></table></div>:<p>No booked entry times to compare.</p>}
      </section><section><h3>FM values at strategy entry</h3><p className="muted">Recorded minimum–maximum for each group. Overlapping ranges are visible; these are observations, not new entry rules.</p>
        {analysis.fm_summary.length?<div className="table-scroll"><table className="dt"><thead><tr><th>FM / recorded field</th><th>Wins</th><th>Losses / flat</th></tr></thead><tbody>{analysis.fm_summary.map(row=><tr key={row.fm_id+row.field}><td><strong>{row.fm_id}</strong> · {row.name.replaceAll('_',' ')}<small>{row.field}</small></td><td>{playgroundValue(row.wins.min)} – {playgroundValue(row.wins.max)}<small>{row.wins.count} entries</small></td><td>{playgroundValue(row.other.min)} – {playgroundValue(row.other.max)}<small>{row.other.count} entries</small></td></tr>)}</tbody></table></div>:<p>No source-bound numeric FM snapshots available for this report. Older or changed-config reports may need a new backtest.</p>}
      </section></div>
      <details><summary>Inspect recorded entries and exact FM snapshots ({analysis.observation_count})</summary><p className="muted">Showing the latest {analysis.observations.length} booked entries. Signal availability is the closed candle time; recorded prices are historical.</p><div className="table-scroll"><table className="dt"><thead><tr><th>Signal available · UTC</th><th>Outcome</th><th>Net R</th><th>Entry / stop / target</th><th>Exact FMs</th></tr></thead><tbody>{analysis.observations.map(row=><tr key={row.trade_id}><td>{row.available_at_utc}</td><td>{row.outcome}</td><td>{researchR(row.net_r)}</td><td>{row.entry} / {row.stop} / {row.target}</td><td><details><summary>Recorded values</summary>{row.fm_values.length?row.fm_values.map(fm=><div key={fm.fm_id+fm.field}>{fm.fm_id} · {fm.field || fm.name}: {playgroundValue(fm.value)}</div>):'FM identity unavailable'}</details></td></tr>)}</tbody></table></div></details>
      <section className="playground-watch"><div className="playground-heading"><div><h3>Is this strategy appearing now?</h3><p className="muted">The registered strategy decides the signal. Historical FM ranges and time buckets do not add filters.</p></div><button className="btn" disabled={!canScan || scanning} onClick={checkLatest}>{scanning?'Checking closed bar…':'Check latest closed bar'}</button></div>
        {!liveSupported && <p>Current public-feed checks support BTCUSDT · M15 · LONG. This report’s historical FM and timing evidence remains available.</p>}
        <label className="research-review"><input type="checkbox" disabled={!canScan} checked={watch} onChange={event=>setWatch(event.target.checked)}/>Watch for a trade to review while this page stays open (every 15 seconds)</label>
        {scanError && <p className="data-notice" role="alert">{scanError}</p>}
        {signal && <div className={'playground-signal '+(current?'match':'')} role="status"><strong>{current?'Strategy reappeared · trade for review':signal.status==='MATCH_FOR_REVIEW'?'Entry window expired':signal.status.replaceAll('_',' ').toLowerCase()}</strong><p>{signal.reason}</p>{signal.available_at_utc && <p>Signal available {signal.available_at_utc} · {signal.history_bars || '—'} source bars.</p>}
          {current && <><dl className="detail-grid"><dt>Historical rule entry</dt><dd>{signal.entry}</dd><dt>Fresh observed price</dt><dd>{signal.observed_price} · {signal.quote_time_utc}</dd><dt>Strategy stop</dt><dd>{signal.stop}</dd><dt>Strategy target</dt><dd>{signal.target}</dd><dt>Review window ends</dt><dd>{signal.expires_at_utc}</dd><dt>Account approval</dt><dd>Not evaluated</dd></dl><details><summary>Current FM values</summary>{signal.fm_values.map(fm=><p key={fm.fm_id+fm.field}>{fm.fm_id} · {fm.field || fm.name}: {playgroundValue(fm.value)}</p>)}</details>
            <label className="research-review"><input type="checkbox" checked={reviewed} onChange={event=>setReviewed(event.target.checked)}/>I reviewed this fresh setup, its evidence status and the pending account/broker checks.</label><button className="btn" disabled={!reviewed || !current} onClick={exportReview}>Export trade for review</button></>}
          {(scan.warnings || []).map(text=><p className="muted" key={text}>{text}</p>)}
        </div>}
      </section><button className="btn outline" onClick={()=>researchDownload(analysis,instrument+'-'+analysis.selection.strategy_id+'-entry-evidence.json')}>Export FM and timing evidence</button>
    </>}
  </section>;
}

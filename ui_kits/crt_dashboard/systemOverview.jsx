// System overview displays reported API state; unavailable health probes stay unknown.
function SystemPage({activeSub,status,instruments,models,scanJobs,selectedInstrument,refreshDashboard,refreshKey}) {
  const [health,setHealth]=React.useState(null), [error,setError]=React.useState("");
  React.useEffect(()=>{let cancelled=false;setHealth(null);setError("");window.ApiClient.fetchSystemHealth(selectedInstrument).then(d=>{if(!cancelled)setHealth(d);}).catch(e=>{if(!cancelled)setError(e.message);});return()=>{cancelled=true;};},[selectedInstrument,refreshKey]);
  const bytes=v=>v==null?"—":`${(v / 1024 ** 3).toFixed(2)} GB`;
  const kill=health?.kill_switch;
  const [compact,setCompact]=React.useState(()=>localStorage.getItem("crt_compact")==="true");
  React.useEffect(()=>{localStorage.setItem("crt_compact",String(compact));document.documentElement.dataset.compact=String(compact);},[compact]);
  const loaded=!!status;
  return <div>
    <div className="page-header"><div><div className="page-title">System / Reported Status</div><div className="page-sub">Backend availability · Registry · Data provenance · {selectedInstrument}</div></div><button className="btn" onClick={refreshDashboard}>Refresh status</button></div>
    <div className="kpis" style={{gridTemplateColumns:"repeat(4,1fr)",marginBottom:16}}><Kpi label="Backend" value={loaded?"Available":"Unavailable"}/><Kpi label="Listed instruments" value={(instruments || []).length}/><Kpi label="Disk used" value={bytes(health?.storage?.used_bytes)}/><Kpi label="Disk free" value={bytes(health?.storage?.free_bytes)}/></div>
    {error && <div className="data-notice" role="alert">Health observation unavailable: {error}</div>}
    <div className="data-notice">Observed at: {health?.observed_at || "Loading…"}. File metadata and disk space are measured. {health?.feed_health?.reason || "Live-feed heartbeat is not established by a file timestamp."}</div>
    <div className="row" style={{gridTemplateColumns:"1fr 1fr",gap:14}}>
      <section className="card"><div className="card-title">Active configuration</div><dl className="detail-grid"><dt>Instrument</dt><dd>{selectedInstrument}</dd><dt>Configuration</dt><dd>{status?.active_config || "Not reported"}</dd><dt>Latest model run</dt><dd>{status?.latest_run || "Not reported"}</dd><dt>Model</dt><dd>{status?.active_model_version || "Not reported"}</dd><dt>Kill switch</dt><dd>{kill?.status!=="observed"?`Unknown (${kill?.status || "unavailable"})`:kill.tripped?"Tripped":"Not tripped (recorded)"}</dd></dl></section>
      <section className="card"><div className="card-title">Display preferences</div><label><input type="checkbox" checked={compact} onChange={e=>setCompact(e.target.checked)}/> Compact cards</label><p className="muted">Saved in this browser. Refresh data to reload reported state.</p><a className="btn outline" href="http://localhost:8787/ui_kits/control_plane/" target="_blank" rel="noreferrer">Open job launcher and logs ↗</a></section>
    </div>
    <section className="card table-scroll" style={{marginTop:14}}><div className="card-title">Data source metadata</div><table className="dt"><thead><tr><th>Source</th><th>Status</th><th>Last file change</th><th>Bytes</th></tr></thead><tbody>{(health?.sources || []).map((s,i)=><tr key={i}><td>{s.path || "Refused path"}</td><td>{s.status}</td><td>{s.modified_at || "—"}</td><td>{s.bytes ?? "—"}</td></tr>)}</tbody></table></section>
    <section className="card table-scroll" style={{marginTop:14}}><div className="card-title">Recorded scanner jobs</div>{(scanJobs || []).length?<table className="dt"><thead><tr><th>Job</th><th>Instrument</th><th>Time</th><th>Records</th><th>Status</th></tr></thead><tbody>{scanJobs.map((job,i)=><tr key={job.id || i}><td>{job.id}</td><td>{job.inst}</td><td>{job.time}</td><td>{job.rec}</td><td>{job.status}</td></tr>)}</tbody></table>:<p className="muted">No scanner jobs reported for this instrument.</p>}</section>
  </div>;
}
window.SystemPage=SystemPage;

function RuntimePage({activeSub,status,selectedInstrument,selectedRun,refreshKey,refreshDashboard}) {
  const {evidence,error}=useRunEvidence(selectedInstrument,selectedRun,refreshKey);
  const [health,setHealth]=React.useState(null);
  React.useEffect(()=>{let cancelled=false;setHealth(null);window.ApiClient.fetchSystemHealth(selectedInstrument).then(d=>{if(!cancelled)setHealth(d);}).catch(()=>{});return()=>{cancelled=true;};},[selectedInstrument,refreshKey]);
  const kill=health?.kill_switch;
  const killLabel=kill?.status==="observed"?(kill.tripped?"Tripped":"Not tripped"):"Unknown";
  return <div>
    <div className="page-header"><div><div className="page-title">Runtime / Recorded Evidence</div><div className="page-sub">{selectedInstrument} · Backend observations and saved-run events</div></div><button className="btn" onClick={refreshDashboard}>Refresh evidence</button></div>
    <div className="kpis" style={{gridTemplateColumns:"repeat(4,1fr)",marginBottom:14}}><Kpi label="Backend" value={status?"Available":"Unavailable"}/><Kpi label="Kill switch" value={killLabel}/><Kpi label="Reported model" value={status?.active_model_version || "Not reported"}/><Kpi label="Trade opens (24h)" value={status?.trades_last_24h ?? "—"}/></div>
    <div className="data-notice">This view reads saved artifacts. A successful API request does not establish a live trading connection. Last health observation: {health?.observed_at || "Unavailable"}.</div>
    {activeSub==="Alerts" && <section className="card"><div className="card-title">Observed alerts</div><ul>{!status && <li>Backend status unavailable.</li>}{kill?.status!=="observed" && <li>Kill-switch state is {kill?.status || "unavailable"}; safety status is unknown.</li>}{kill?.tripped && <li>Kill switch tripped: {kill.reason || "No reason recorded"}</li>}{evidence?.sample?.malformed_lines>0 && <li>Some event records could not be parsed.</li>}<li>Live-feed heartbeat is not measured by the current runtime integration.</li></ul></section>}
    {!selectedRun?<div className="card">Select a saved run to inspect its pipeline events.</div>:error?<div className="data-notice" role="alert">{error}</div>:!evidence?<p role="status">Loading recorded evidence…</p>:<EvidenceTables evidence={evidence} showEvents={activeSub!=="SignalFlow"}/>}
  </div>;
}
window.RuntimePage=RuntimePage;

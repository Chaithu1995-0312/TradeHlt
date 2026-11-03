function ModelEvidencePanel({tab}) {
  const [data,setData]=React.useState(null),[error,setError]=React.useState("");
  const [reload,setReload]=React.useState(0),[a,setA]=React.useState(""),[b,setB]=React.useState("");
  React.useEffect(()=>{let cancelled=false;setData(null);setError("");window.ApiClient.fetchModelEvidence().then(d=>{if(!cancelled)setData(d);}).catch(e=>{if(!cancelled)setError(e.message);});return()=>{cancelled=true;};},[reload]);
  const versions=data?.models || [];
  const audit=tab==="Drift Monitor"?data?.audits?.drift:data?.audits?.configuration_promotions;
  const compared=[versions.find(m=>`${m.family}/${m.version}`===a),versions.find(m=>`${m.family}/${m.version}`===b)];
  return <section className="card table-scroll">
    <div className="page-header"><div className="card-title">{tab} · recorded evidence</div><button className="btn outline" onClick={()=>setReload(k=>k+1)}>Refresh records</button></div>
    {error && <p role="alert">{error}</p>}{!data && !error && <p role="status">Loading registry evidence…</p>}
    <p className="muted">Global registry data · Observed {data?.observed_at || "—"}</p>
    {tab==="Lineage Graph" && <><p>Only recorded parent relationships are shown. Training order does not establish ancestry.</p><table className="dt"><thead><tr><th>Family</th><th>Version</th><th>Parent</th><th>Run</th><th>Activation</th></tr></thead><tbody>{versions.map((m,i)=><tr key={i}><td>{m.family}</td><td>{m.version}</td><td>{m.parent_version || "Not recorded"}</td><td>{m.run_id || "Not recorded"}</td><td>{m.active?"Active in registry":"Inactive"}</td></tr>)}</tbody></table></>}
    {tab==="Shadow Compare" && <><p>Compare recorded model metadata. Matched shadow-execution results require a shared measurement contract and are not implied by registry entries.</p><div className="toolbar-actions">{[[a,setA,"First model"],[b,setB,"Second model"]].map(([value,setValue,label])=><select key={label} className="select" aria-label={label} value={value} onChange={e=>setValue(e.target.value)}><option value="">{label}</option>{versions.map((m,i)=><option key={i} value={`${m.family}/${m.version}`}>{m.family} / {m.version}</option>)}</select>)}</div><div className="row" style={{gridTemplateColumns:"1fr 1fr",gap:14,marginTop:14}}>{compared.map((m,i)=><div key={i} className="card">{m?<><h3>{m.version}</h3><dl className="detail-grid">{["family","instrument","run_id","trained_at","parent_version"].map(key=><React.Fragment key={key}><dt>{key.replace(/_/g," ")}</dt><dd>{m[key] || "Not recorded"}</dd></React.Fragment>)}</dl><details><summary>Recorded metrics</summary><pre className="json-output">{JSON.stringify(m.metrics || {},null,2)}</pre></details></>:"Select a model"}</div>)}</div></>}
    {["Drift Monitor","Promotions"].includes(tab) && <>
      <p>{tab==="Drift Monitor"?"Existing replay-drift audits. These are not feature PSI measurements.":"Configuration promotion audit. This log does not establish model deployment history."}</p>
      <div className="data-notice">{audit?.source?.path || "Audit source"} · {audit?.source?.status || "Loading"} · {audit?.sample?.events ?? 0} sampled records</div>
      {(audit?.records || []).map((record,i)=><details key={i} style={{marginBottom:8}}><summary>{record.timestamp || record.ts || record.date || `Recorded event ${i+1}`} · {record.event_type || record.event || record.status || "Audit"}</summary><pre className="json-output">{JSON.stringify(record,null,2)}</pre></details>)}
      {data && !audit?.records?.length && <p>No valid audit records available. Missing evidence is not a clean result.</p>}
    </>}
  </section>;
}

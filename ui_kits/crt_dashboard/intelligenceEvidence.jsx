function TransitionGraph({transitions}) {
  const names=[...new Set((transitions || []).flatMap(t=>[t.from,t.to]))];
  const positions=Object.fromEntries(names.map((name,i)=>[name,{x:280+190*Math.cos(i*2*Math.PI/Math.max(1,names.length)),y:180+120*Math.sin(i*2*Math.PI/Math.max(1,names.length))}]));
  return <section className="card" style={{marginBottom:14}}>
    <div className="card-title">Observed transition graph · sampled events</div>
    {names.length?<svg viewBox="0 0 560 360" role="img" aria-label="State transition graph; counts are also listed in the table below" style={{width:"100%",maxHeight:360}}>
      <defs><marker id="transition-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#64748b"/></marker></defs>
      {transitions.filter(t=>t.from!==t.to).map((t,i)=>{
        const a=positions[t.from],b=positions[t.to],length=Math.hypot(b.x-a.x,b.y-a.y);
        const ux=(b.x-a.x)/length,uy=(b.y-a.y)/length,nx=-uy,ny=ux;
        const trim=Math.min(56/Math.max(Math.abs(ux),0.01),16/Math.max(Math.abs(uy),0.01))+4;
        const mx=(a.x+b.x)/2,my=(a.y+b.y)/2;
        return <g key={i}><path d={`M ${a.x+ux*trim} ${a.y+uy*trim} Q ${mx+nx*28} ${my+ny*28} ${b.x-ux*trim} ${b.y-uy*trim}`} fill="none" stroke="#64748b" markerEnd="url(#transition-arrow)"/><text x={mx+nx*26} y={my+ny*26} textAnchor="middle" fill="var(--action-primary)" fontSize="12">{t.count}</text><title>{t.from} to {t.to}: {t.count} observed events</title></g>;
      })}
      {names.map(name=>{const p=positions[name];return <g key={name}><rect x={p.x-56} y={p.y-16} width="112" height="32" rx="7" fill="#13243a" stroke="var(--action-primary)"/><text x={p.x} y={p.y+4} textAnchor="middle" fill="#e2e8f0" fontSize="10">{name}</text></g>;})}
    </svg>:<p>No state transitions recorded in the sample.</p>}
    <p className="muted">Edge labels count recorded from/to observations. Self-transitions appear in the table. Counts are not probabilities or causal estimates.</p>
  </section>;
}

function IntelligencePage({selectedInstrument,selectedRun,refreshKey,refreshDashboard}) {
  const {evidence,error}=useRunEvidence(selectedInstrument,selectedRun,refreshKey);
  const exportEvidence=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(evidence,null,2)],{type:"application/json"}));
    const a=document.createElement("a");a.href=url;a.download=`${selectedInstrument}-event-evidence.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  return <div>
    <div className="page-header"><div><div className="page-title">Intelligence / Observed State Transitions</div><div className="page-sub">{selectedInstrument} · {selectedRun || "Select a saved run"}</div></div><div className="toolbar-actions"><button className="btn outline" disabled={!evidence} onClick={exportEvidence}>Export evidence</button><button className="btn" onClick={refreshDashboard}>Refresh evidence</button></div></div>
    <div className="data-notice">Counts come from recorded engine events. They describe observed transitions, including self-transitions, and do not establish causal relationships or predict future states.</div>
    {error && <div role="alert" className="data-notice">{error}</div>}
    {evidence && <TransitionGraph transitions={evidence.transitions}/>}
    {!selectedRun?<div className="card">Select an instrument and run to inspect measured event evidence.</div>:!evidence && !error?<p role="status">Loading event evidence…</p>:evidence?<EvidenceTables evidence={evidence}/>:null}
  </div>;
}
window.IntelligencePage=IntelligencePage;

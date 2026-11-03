// Structured setup and read-only readiness audits for research validation methods.
function validationScopeKey(instrument,run,method,direction){return JSON.stringify([instrument,run,method,direction]);}
function validationCurrent(result,key){return result?.key===key && result.payload?.ok===true && validationScopeKey(result.payload.instrument,result.payload.run_id,result.payload.method,result.payload.direction)===key?result.payload:null;}
function validationCanExport(payload,reviewToken){return payload?.ok===true && reviewToken===JSON.stringify(payload);}
function ValidationPage({selectedInstrument,selectedRun,activeSub,initialDirection='LONG'}){
  const method=workspaceMethodById(activeSub);
  const [direction,setDirection]=React.useState(['LONG','SHORT'].includes(initialDirection)?initialDirection:'LONG');
  const [result,setResult]=React.useState(null),[error,setError]=React.useState(''),[busyKey,setBusyKey]=React.useState(null),[reviewToken,setReviewToken]=React.useState(null);
  const key=validationScopeKey(selectedInstrument,selectedRun,method?.id,direction),current=validationCurrent(result,key);
  const serial=React.useRef(0);
  React.useEffect(()=>{serial.current+=1;setError('');setReviewToken(null);return()=>{serial.current+=1;};},[key]);
  const supported=method?.setupAvailable===true && !!selectedRun;
  async function check(){
    if(!supported || busyKey===key)return;
    const request=++serial.current;setBusyKey(key);setError('');setReviewToken(null);
    try{
      const payload=await window.ApiClient.fetchResearchReadiness(selectedInstrument,selectedRun,method.id,direction);
      if(request!==serial.current)return;
      if(!validationCurrent({key,payload},key))throw new Error(payload.error || 'Readiness response does not match the selected scope');
      setResult({key,payload});
    }catch(reason){if(request===serial.current){setResult(null);setError(reason.message);}}
    finally{if(request===serial.current)setBusyKey(previous=>previous===key?null:previous);}
  }
  function exportAudit(){
    if(!validationCanExport(current,reviewToken))return;
    const report={type:'reviewed_research_readiness',scope:{instrument:selectedInstrument,run_id:selectedRun,method:method.id,direction},audit:current,review:'Missing evidence and execution limits reviewed',validation:'NOT_VALIDATED'};
    const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download=`${selectedInstrument}-${direction}-${method.id}-readiness.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  if(!method?.setupAvailable)return <div className="data-notice" role="alert">Choose a supported validation setup in Client Workspace.</div>;
  return <div className="validation-workspace">
    <div className="page-header"><div><div className="page-title">{method.name}</div><div className="page-sub">Define scope → Check evidence → Review next steps</div></div><span className="tag warning">Experimental execution pending</span></div>
    <section className="card"><div className="card-title">1 · Validation scope</div><div className="hypothesis-selectors">
      <div><label htmlFor="validation-method">Method</label><select id="validation-method" className="select" value={method.id} disabled><option value={method.id}>{method.name}</option></select></div>
      <div><label htmlFor="validation-direction">Direction</label><select id="validation-direction" className="select" value={direction} onChange={event=>setDirection(event.target.value)}><option>LONG</option><option>SHORT</option></select></div>
      <div><label htmlFor="validation-account">Account policy</label><select id="validation-account" className="select" disabled value="current"><option value="current">Current account restrictions — unchanged</option></select></div>
      <div><label htmlFor="validation-purpose">Action</label><select id="validation-purpose" className="select" value="readiness" disabled><option value="readiness">Inspect evidence readiness only</option></select></div>
    </div><p className="validation-scope-text"><strong>{selectedInstrument}</strong> · {selectedRun}</p><p>{method.detail}</p><p className="muted">This action reads evidence attached to this saved run. It does not retrain models, start trades, consume a holdout or certify the research result.</p><button className="btn" disabled={!supported || busyKey===key} onClick={check}>{busyKey===key?'Checking evidence…':'Check evidence readiness'}</button></section>
    {error && <div className="data-notice" role="alert">Readiness check unavailable: {error}. No validation result is assumed.</div>}
    {!current && !error && <div className="data-notice">Select a direction and check readiness to see the required evidence and the next action for this method.</div>}
    {current && <>
      <section className="card" style={{marginTop:16}}><div className="card-title">2 · Evidence requirements</div><p className="data-notice">{current.missing_requirements.length?`${current.missing_requirements.length} required evidence records are missing or invalid.`:'Evidence source references are recorded. Scientific review and execution are still required.'} <strong>No experimental verdict.</strong></p><div className="table-scroll"><table className="dt"><thead><tr><th>Required evidence</th><th>Observed status</th><th>Expected record / reason</th></tr></thead><tbody>{current.requirements.map(item=><tr key={item.id}><td>{item.label}</td><td>{item.status==='recorded'?'Source references verified':item.status}</td><td className="validation-scope-text">{item.path}{item.reason && <p>{item.reason}</p>}{item.sources?.map(source=><div key={source.path}>{source.path}</div>)}</td></tr>)}</tbody></table></div><p className="muted">Observed at {current.observed_at}. Evidence receipts must match this method, direction, instrument and run, and their source hashes must still match.</p></section>
      <section className="card" style={{marginTop:16}}><div className="card-title">3 · Next action and review</div><p>{current.next_action}</p><p className="muted">{current.limits}</p><label className="research-review"><input type="checkbox" checked={reviewToken===JSON.stringify(current)} onChange={event=>setReviewToken(event.target.checked?JSON.stringify(current):null)}/>I reviewed the evidence gaps and understand this audit is not a completed research test.</label><div className="toolbar-actions" style={{marginTop:14}}><button className="btn" disabled={!validationCanExport(current,reviewToken)} onClick={exportAudit}>Export reviewed readiness audit</button><button className="btn outline" disabled>Run experiment — backend connection required</button></div></section>
    </>}
  </div>;
}
window.ValidationPage=ValidationPage;

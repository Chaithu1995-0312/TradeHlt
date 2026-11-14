// Registry-backed hypothesis definition and design review. No strategy execution.
function researchScopeKey(instrument,direction) { return `${instrument}|${direction}`; }
function researchRowsForSide(records,direction) { return ["LONG","SHORT"].includes(direction) ? (records || []).filter(row=>matchesDirection(row,direction)) : []; }
const HYPOTHESIS_RULE_OPERATORS={lt:'Less than (<)',lte:'At most (≤)',eq:'Equals (=)',neq:'Does not equal (≠)',gte:'At least (≥)',gt:'Greater than (>)'};
function hypothesisDraftRules(value){return Array.isArray(value)?value.slice(0,12).map(row=>({fmId:typeof row?.fmId==='string'?row.fmId.slice(0,80):'',operator:typeof row?.operator==='string'?row.operator.slice(0,20):'',value:typeof row?.value==='string'?row.value.slice(0,80):''})):[];}
function hypothesisRulesValid(rules,formulas){return Array.isArray(rules) && rules.length>0 && rules.length<=12 && rules.every(row=>row && formulas.some(f=>f.id===row.fmId) && Object.hasOwn(HYPOTHESIS_RULE_OPERATORS,row.operator) && typeof row.value==='string' && /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(row.value.trim()) && Number.isFinite(Number(row.value)));}
function hypothesisRulesText(rules,formulas){return (rules || []).map(row=>`${formulas.find(f=>f.id===row.fmId)?.label || 'Unavailable FM'} ${HYPOTHESIS_RULE_OPERATORS[row.operator] || 'Choose comparison'} ${row.value}`).join(' AND ');}
function hypothesisLoadDrafts(storage){
  try{const saved=JSON.parse((storage || window.localStorage).getItem('crt.hypothesis-drafts.v1') || 'null');if(saved?.schema!==1 || !saved.scopes || typeof saved.scopes!=='object')return {};
    return Object.fromEntries(Object.entries(saved.scopes).slice(0,200).filter(([key,value])=>/^[A-Z0-9_.-]+\|(LONG|SHORT)$/.test(key) && value && typeof value==='object').map(([key,value])=>[key,{...Object.fromEntries(['strategyId','fmId','questionId','conditionId','methodId'].map(name=>[name,typeof value[name]==='string'?value[name]:''])),rules:hypothesisDraftRules(value.rules),step:1,reviewedKey:null}]));
  }catch{return {};}
}
function hypothesisSaveDrafts(studies,storage){
  try{const scopes=Object.fromEntries(Object.entries(studies).map(([key,value])=>[key,{...Object.fromEntries(['strategyId','fmId','questionId','conditionId','methodId'].map(name=>[name,value[name]])),rules:hypothesisDraftRules(value.rules)}]));(storage || window.localStorage).setItem('crt.hypothesis-drafts.v1',JSON.stringify({schema:1,scopes}));return true;}catch{return false;}
}
function hypothesisChoices(catalog,study) {
  const strategy=catalog?.strategies?.find(item=>item.id===study.strategyId);
  const compatibleFormulas=(catalog?.formulas || []).filter(item=>strategy?.bindings.some(binding=>binding.fm_id===item.id)).map(item=>{const binding=strategy.bindings.find(row=>row.fm_id===item.id);return binding.selection_basis==='explicit_callable'?{...item,active:binding.selectable===true,selectable:binding.selectable===true,identity_status:'EXPLICIT_CALLABLE_IDENTITY'}:item;});
  const formulas=compatibleFormulas.filter(item=>item.active && item.implementation_resolved && item.selectable===true);
  const formula=formulas.find(item=>item.id===study.fmId);
  const condition=catalog?.conditions?.find(item=>item.id===study.conditionId);
  const question=catalog?.questions?.find(item=>item.id===study.questionId);
  const method=catalog?.methods?.find(item=>item.id===study.methodId && item.available===true);
  const custom=study.conditionId==='custom_rules',rulesValid=!custom || hypothesisRulesValid(study.rules,formulas);
  return {strategy,formulas,compatibleFormulas,formula,condition,question,method,custom,rulesValid,valid:catalog?.ok===true && !!strategy && !!formula && !!condition && !!question && !!method && rulesValid && (!custom || method.id==='registered_design')};
}
function structuredHypothesis(catalog,study,instrument,direction) {
  const choice=hypothesisChoices(catalog,study);
  if(!choice.valid || !['LONG','SHORT'].includes(direction) || !instrument)return '';
  if(choice.custom)return `For ${instrument} ${direction}, propose additional conditions for ${choice.strategy.name}: ${hypothesisRulesText(study.rules,choice.formulas)}. All conditions required, in addition to the existing strategy rules. Untested rule draft; no execution or outcome is attached.`;
  return study.questionId==='net_expectancy'
    ? `For ${instrument} ${direction}, does ${choice.strategy.name} under its existing configured rules produce positive net expectancy after unchanged account restrictions, costs and tax? Measurement focus: ${choice.formula.label}. No outcome is attached to this hypothesis.`
    : `For ${instrument} ${direction}, how does ${choice.strategy.name} use ${choice.formula.label} under its existing configured rules?`;
}
function researchCanAdvance(study,step,data,queryKey) { return step===1 || (study.selectionValid===true && !!study.hypothesis?.trim() && (step===2 || (step===3 && study.step>=2 && data?.queryKey===queryKey))); }
function researchCanExport(study,data,queryKey) { return study.step===3 && !!study.reviewed && researchCanAdvance(study,3,data,queryKey); }
function StrategyRulesEvidence({strategy,identity}){
  if(!strategy)return <p className="muted">Select a strategy to see its existing rules.</p>;
  const rules=strategy.rules;
  return <section className="strategy-rules" aria-label="Existing strategy rules"><h3>Existing strategy rules · {strategy.id}</h3>
    <p className="muted">Source rule description, with settings from active configuration {identity?.version || '(unavailable)'}. These settings may differ from a saved run.</p>
    <pre className="strategy-rule-description">{rules?.description || 'Rule evidence unavailable. Refresh the capability registry.'}</pre>
    {(rules?.settings || []).map(item=><details key={item.section} open><summary>Active settings · {item.section}</summary>{item.available?<div className="table-scroll"><table className="dt"><thead><tr><th>Setting</th><th>Configured value</th></tr></thead><tbody>{Object.entries(item.values).map(([key,value])=><tr key={key}><td>{key.replaceAll('_',' ')}</td><td>{typeof value==='object'?JSON.stringify(value):String(value)}</td></tr>)}</tbody></table></div>:<p>Settings unavailable in the active configuration.</p>}</details>)}
    {rules && !rules.settings?.length && <p className="muted">No configuration section could be verified for this strategy.</p>}
    {rules?.compute_source && <details><summary>Inspect implementation · {strategy.source}:{rules.compute_line}</summary><pre className="strategy-rule-source">{rules.compute_source}</pre><p className="muted">Called helpers and shared account checks also apply.</p></details>}
  </section>;
}
function HypothesisRuleBuilder({rules,formulas,valid,onChange}){
  const change=(index,patch)=>onChange(rules.map((row,i)=>i===index?{...row,...patch}:row));
  return <section className="strategy-rules" aria-label="New FM rule draft"><h3>Create new rules</h3>
    <p>All new conditions must pass in addition to the existing strategy rules. Choose an available FM, a comparison and a value. Boolean observations use 1 for true and 0 for false.</p>
    <p className="muted">Draft only: save and export conditions for review. Check each FM's meaning and units before choosing a value. Testing new rules is not available yet.</p>
    {rules.map((row,index)=><fieldset className="hypothesis-rule-row" key={index}><legend>Rule {index+1}</legend>
      <div><label htmlFor={`rule-fm-${index}`}>Available FM</label><select id={`rule-fm-${index}`} className="select" value={row.fmId} onChange={event=>change(index,{fmId:event.target.value})}><option value="">Choose an FM</option>{row.fmId && !formulas.some(f=>f.id===row.fmId) && <option value={row.fmId} disabled>Previously selected FM unavailable</option>}{formulas.map(f=><option key={f.id} value={f.id}>{f.label}</option>)}</select></div>
      <div><label htmlFor={`rule-operator-${index}`}>Comparison</label><select id={`rule-operator-${index}`} className="select" value={row.operator} onChange={event=>change(index,{operator:event.target.value})}><option value="">Choose comparison</option>{Object.entries(HYPOTHESIS_RULE_OPERATORS).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></div>
      <div><label htmlFor={`rule-value-${index}`}>Value</label><input id={`rule-value-${index}`} className="select" type="text" inputMode="decimal" maxLength={80} placeholder="e.g. 30" value={row.value} onChange={event=>change(index,{value:event.target.value})}/></div>
      <button className="btn outline" type="button" aria-label={`Remove rule ${index+1}`} onClick={()=>onChange(rules.filter((_,i)=>i!==index))}>Remove</button>
      <p className="muted rule-meaning">{formulas.find(f=>f.id===row.fmId)?.description || 'Select an FM to see its registered meaning.'}</p>
    </fieldset>)}
    {!formulas.length && <p role="status">No available FMs are verified for this strategy. Rule creation is unavailable.</p>}
    <button className="btn outline" type="button" disabled={!formulas.length || rules.length>=12} onClick={()=>onChange([...rules,{fmId:'',operator:'lt',value:''}])}>Add rule</button><span className="muted"> {rules.length}/12 conditions · ALL required</span>
    {!valid && <p role="status">Add at least one rule. Every rule needs an available FM, a comparison and a finite numeric value before review.</p>}
  </section>;
}
function ResearchPage({activeSub,...props}) {
  if(activeSub==='ResearchHistory')return <div className="directional-research">
    <div className="page-header"><div><h1 className="page-title">Research run details</h1><div className="page-sub">Open recorded reports from the Trading Playground and command-line research batches.</div></div></div>
    <ResearchHistoryPanel refreshKey={props.refreshKey} monitor initialExecutionId={props.linkedExecutionId}
      initialInstrument={props.linkedResearchInstrument} initialTimeframe={props.researchTimeframe} onNavigation={props.onResearchNavigation}/>
  </div>;
  return <ResearchPlaygroundPage {...props}/>;
}

function ResearchPlaygroundPage({selectedInstrument,selectedRun,refreshKey,initialDirection='LONG',navigate,onWorkspaceScopeChange}) {
  const [direction,setDirection]=React.useState(['LONG','SHORT'].includes(initialDirection)?initialDirection:'LONG');
  const [studies,setStudies]=React.useState(()=>hypothesisLoadDrafts()),[catalog,setCatalog]=React.useState(null),[error,setError]=React.useState(''),[draftSaved,setDraftSaved]=React.useState(null),[historyKey,setHistoryKey]=React.useState(0);
  React.useEffect(()=>{setDraftSaved(hypothesisSaveDrafts(studies));},[studies]);
  const scopeKey=researchScopeKey(selectedInstrument,direction);
  const study=studies[scopeKey] || {strategyId:'',fmId:'',questionId:'net_expectancy',conditionId:'configured_rule',methodId:'registered_design',step:1,reviewed:false};
  React.useEffect(()=>{let cancelled=false;setCatalog(null);setError('');window.ApiClient.fetchResearchCapabilities().then(result=>{if(!cancelled){if(result.ok!==true)throw new Error(result.error || 'Registry unavailable');setCatalog(result);}}).catch(reason=>{if(!cancelled)setError(reason.message);});return()=>{cancelled=true;};},[refreshKey]);
  const choices=hypothesisChoices(catalog,study),hypothesis=structuredHypothesis(catalog,study,selectedInstrument,direction);
  const queryKey=JSON.stringify([scopeKey,selectedRun,study.strategyId,study.fmId,study.questionId,study.conditionId,study.methodId,study.conditionId==='custom_rules'?study.rules:null,catalog?.provenance,choices.strategy?.source_sha256]);
  const prepared={...study,hypothesis,selectionValid:choices.valid};
  const current=choices.valid?{queryKey}:null;
  const update=patch=>setStudies(previous=>({...previous,[scopeKey]:{...study,...patch}}));
  const advance=step=>{if(researchCanAdvance(prepared,step,current,queryKey))update({step});};
  const reviewed=study.reviewedKey===queryKey;
  const canExport=researchCanExport({...prepared,reviewed},current,queryKey);
  const binding=choices.strategy?.bindings.find(item=>item.fm_id===study.fmId);
  const exportScope=()=>{
    if(!canExport)return;
    const report={type:'registered_strategy_fm_hypothesis',schema_version:1,instrument:selectedInstrument,direction,
      action_mapping:positionActionLabels(direction),hypothesis,
      selection:{strategy_id:study.strategyId,fm_id:study.fmId,question_id:study.questionId,condition_id:study.conditionId,method_id:study.methodId},
      ...(choices.custom?{rule_draft:{schema:1,combination:'ALL',application:'additional_conditions',rules:hypothesisDraftRules(study.rules),status:'UNTESTED_DRAFT',execution_available:false}}:{}),
      context_run_id:selectedRun,run_attribution:'Context only; selected strategy/FM was not executed or measured on this saved run',
      strategy:choices.strategy,formula:choices.formula,binding,provenance:catalog.provenance,
      account_policy:'Unchanged; no account eligibility or booked outcome established by this review',
      review:'Registered design and pending validation reviewed',validation:'DESIGN_REVIEW_ONLY',limits:catalog.limits,pending_methods:catalog.methods.filter(item=>!item.available)};
    const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download=`${selectedInstrument}-${direction}-${study.strategyId}-${study.fmId}-hypothesis.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  return <div className="directional-research">
    <div className="page-header"><div><div className="page-title">Trading Playground · {direction}</div><div className="page-sub">Backtest → Entry FMs and timing → Next setup for review</div></div><button className="btn" disabled={!canExport} onClick={exportScope}>Export {direction} hypothesis</button></div>
    <section className="card direction-context"><DirectionScope value={direction} onChange={setDirection} includeAll={false} label="Research direction"/><PositionActionSummary direction={direction}/><p className="muted">LONG and SHORT retain separate choices during this page session. The saved run provides navigation context; its performance is not attributed to this hypothesis.</p></section>
    <StrategyPlayground instrument={selectedInstrument} direction={direction} strategyId={study.strategyId} refreshKey={`${refreshKey}|${historyKey}`}/>
    <div className="research-workflow" role="group" aria-label="Research workflow steps">{['Define hypothesis','Inspect registered design','Review limits'].map((name,index)=><button key={name} type="button" aria-current={study.step===index+1?'step':undefined} disabled={!researchCanAdvance(prepared,index+1,current,queryKey)} className={`workflow-step${study.step===index+1?' active':''}`} onClick={()=>advance(index+1)}><span>{index+1}</span>{name}</button>)}</div>
    {error && <div className="data-notice" role="alert">Capability registry could not load: {error}. Hypothesis actions remain disabled.</div>}
    <p className="muted">{draftSaved===true?'Draft selections are saved in this browser; review acknowledgement must be renewed after reopening.':'Drafts remain in this page session when browser storage is unavailable.'} {catalog?.identity_context?.status==='resolved'?`FM identities follow active configuration ${catalog.identity_context.version}; they do not describe the selected historical run.`:'Configuration-dependent FM identities remain unavailable until the configuration can be resolved.'}</p>
    {!catalog && !error && <p role="status">Loading registered strategies and FM capabilities…</p>}
    {study.step===1 && <section className="card"><div className="card-title">1 · Build a supported {direction} hypothesis</div><div className="hypothesis-selectors">
      <div><label htmlFor="hypothesis-question">Research question</label><select id="hypothesis-question" className="select" disabled={!catalog} value={study.questionId} onChange={event=>update({questionId:event.target.value,reviewedKey:null})}>{(catalog?.questions || []).map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</select></div>
      <div><label htmlFor="hypothesis-strategy">Registered strategy</label><select id="hypothesis-strategy" className="select" value={study.strategyId} disabled={!catalog} onChange={event=>update({strategyId:event.target.value,fmId:'',rules:[],reviewedKey:null})}><option value="">Select a strategy</option>{(catalog?.strategies || []).map(item=><option key={item.id} value={item.id}>{item.id} · {item.name}</option>)}</select></div>
      <div><label htmlFor="hypothesis-fm">Compatible registered FM</label><select id="hypothesis-fm" className="select" value={study.fmId} disabled={!choices.strategy || !choices.formulas.length} onChange={event=>update({fmId:event.target.value,reviewedKey:null})}><option value="">{choices.strategy && !choices.formulas.length?'No verified selectable FM binding':'Select a linked FM'}</option>{choices.compatibleFormulas.map(item=><option key={item.id} value={item.id} disabled={!item.selectable}>{item.label}{!item.selectable?` · Unavailable (${item.identity_status==='CONFIGURATION_DEPENDENT_PENDING'?'configuration-dependent identity':item.identity_status==='NOT_SELECTED_BY_CONFIG'?'not selected by active configuration':'inactive or unresolved'})`:''}</option>)}</select></div>
      <div><label htmlFor="hypothesis-condition">Condition policy</label><select id="hypothesis-condition" className="select" disabled={!catalog} value={study.conditionId} onChange={event=>update({conditionId:event.target.value,...(event.target.value==='custom_rules'?{methodId:'registered_design'}:{}),reviewedKey:null})}>{(catalog?.conditions || []).map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</select></div>
      <div><label htmlFor="hypothesis-method">Available evaluation method</label><select id="hypothesis-method" className="select" disabled={!catalog || choices.custom} value={study.methodId} onChange={event=>update({methodId:event.target.value,reviewedKey:null})}>{(catalog?.methods || []).map(item=><option key={item.id} value={item.id} disabled={!item.available}>{item.available?'':'Pending: '}{item.name}</option>)}</select></div>
    </div><p className="muted">FM choices require a source binding to this strategy. An FM may support scoring, confidence or geometry; a binding does not mean it is an entry condition.</p>
    {choices.strategy && !choices.custom && <button className="btn outline" onClick={()=>update({conditionId:'custom_rules',methodId:'registered_design',reviewedKey:null})}>Create new FM rules</button>}
    {choices.custom && <HypothesisRuleBuilder rules={study.rules || []} formulas={choices.formulas} valid={choices.rulesValid} onChange={rules=>update({rules,reviewedKey:null})}/>}
    <StrategyRulesEvidence strategy={choices.strategy} identity={catalog?.identity_context}/>
    <div className="data-notice" aria-live="polite"><strong>Generated hypothesis</strong><p>{hypothesis || 'Select a registered strategy and a compatible FM to generate the hypothesis.'}</p></div><button className="btn" disabled={!researchCanAdvance(prepared,2,current,queryKey)} onClick={()=>advance(2)}>Review registered design</button></section>}
    {study.step>=2 && <div className="data-notice"><strong>{direction} hypothesis · Design review only</strong><p>{hypothesis || 'The selected capability is no longer available. Return to Define hypothesis.'}</p></div>}
    {study.step===2 && choices.valid && <section className="card"><div className="card-title">2 · Registered evidence</div><dl className="detail-grid"><dt>Strategy source</dt><dd>{choices.strategy.source}</dd><dt>Source fingerprint</dt><dd className="hypothesis-hash">{choices.strategy.source_sha256}</dd><dt>FM identity</dt><dd>{choices.formula.label}</dd><dt>Meaning</dt><dd>{choices.formula.description || 'No description declared'}</dd><dt>Lifecycle</dt><dd>{choices.formula.lifecycle}</dd><dt>Dependencies</dt><dd>{choices.formula.depends_on.join(', ') || 'None declared'}</dd><dt>Implementation route</dt><dd>{choices.formula.implementation || choices.formula.section}</dd></dl><ul>{binding.evidence.map((item,index)=><li key={index}>{item.kind}{item.field?` · ${item.field}`:''}{item.line?` · source line ${item.line}`:''}{item.source?` · ${item.source}`:''}</li>)}</ul><p className="muted">This reads registry and source evidence. No signal, trade, win rate or profitability result is generated.</p><button className="btn" onClick={()=>advance(3)}>Review validation limits</button></section>}
    {study.step===3 && <section className="card"><div className="card-title">3 · Review and export the hypothesis</div><ul>{(catalog?.limits || []).map(item=><li key={item}>{item}</li>)}</ul><label className="research-review"><input type="checkbox" checked={reviewed} disabled={!choices.valid} onChange={event=>update({reviewedKey:event.target.checked?queryKey:null})}/>I reviewed this {direction} hypothesis and understand it has not been backtested or validated.</label><div className="toolbar-actions"><button className="btn outline" onClick={()=>advance(2)}>Back to registered evidence</button><button className="btn" disabled={!canExport} onClick={exportScope}>Export reviewed {direction} hypothesis</button></div></section>}
    {study.step===3 && choices.custom && <div className="data-notice"><strong>Untested rule draft · export only</strong><p>Testing new rules is not available yet. You can save and export this draft for review.</p></div>}
    {study.step===3 && choices.valid && !choices.custom && RESEARCH_EXECUTION_METHODS.includes(study.methodId) && <ResearchExecutionPanel instrument={selectedInstrument} sourceRun={selectedRun} direction={direction} strategyId={study.strategyId} fmId={study.fmId} method={study.methodId} methodInfo={choices.method} provenance={catalog.provenance} reviewed={reviewed} onLaunched={()=>setHistoryKey(key=>key+1)}/>}
    {(catalog?.methods || []).some(item=>!item.available) && <section className="card" style={{marginTop:14}}><div className="card-title">Pending hypothesis tests</div>{(catalog?.methods || []).filter(item=>!item.available).map(item=><div key={item.id} className="data-notice"><strong>{item.name} · Pending</strong><p>{item.reason}</p><button className="btn outline" disabled>Experiment not available</button>{item.workspace_method && <button className="btn outline" disabled={!navigate || !onWorkspaceScopeChange} onClick={()=>{onWorkspaceScopeChange(previous=>({...previous,category:'Directional research',methodId:item.workspace_method,direction}));navigate('Client Demo');}}>Review requirements in Client Workspace</button>}</div>)}</section>}
    <ResearchHistoryPanel refreshKey={`${refreshKey}|${historyKey}`}/>
    <RecordedScannerEvidence instrument={selectedInstrument} direction={direction} refreshKey={refreshKey}/>
  </div>;
}
window.ResearchPage=ResearchPage;

const RESEARCH_EXECUTION_METHODS=['account_backtest','holdout','scanner_results'];
const RESEARCH_METHOD_LABELS={account_backtest:'Exploration',holdout:'Holdout (one shot)',scanner_results:'Scanner attribution'};
function researchExecutionKey(request){return JSON.stringify(request);}
function researchExecutionPlanCurrent(plan,request){return plan?.schema==='strategy_research_request_v1' && ['instrument','source_run_id','strategy_id','fm_id','direction','window','method'].every(key=>plan.request?.[key]===request[key]) && JSON.stringify(plan.capability_provenance)===JSON.stringify(request.expected_provenance);}
function researchDownload(value,name){const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function researchR(value){return value==null?'—':Number(value).toFixed(3);}
function researchFileDateRange(file){const range=file?.date_range;return range?.status==='AVAILABLE' && /^\d{4}-\d{2}-\d{2}$/.test(range.min_date) && /^\d{4}-\d{2}-\d{2}$/.test(range.max_date) && range.min_date<=range.max_date?range:null;}
function researchDateWindowValid(range,start,end){
  const validDate=value=>typeof value==='string' && /^\d{4}-\d{2}-\d{2}$/.test(value) && Number.isFinite(Date.parse(value+'T00:00:00Z')) && new Date(value+'T00:00:00Z').toISOString().slice(0,10)===value;
  return !!range && validDate(start) && validDate(end) && start>=range.min_date && end<=range.max_date && start<=end;
}

function ResearchExecutionTradeTrace({id,trades,chartLink}){
  const [selected,setSelected]=React.useState(0);
  const trade=trades[selected] || trades[0];
  const fields=[
    ['Position direction',trade.direction],
    ['Recorded entry time',trade.opened_at],
    ['Recorded exit time',trade.closed_at],
    ['Entry fill',trade.entry_price_fill],
    ['Exit fill',trade.exit_price_fill],
    ['Recorded stop',trade.sl_price],
    ['Effective stop',trade.effective_stop_price],
    ['Target 1',trade.tp1_price],
    ['Target 2',trade.tp2_price],
    ['Exit reason',trade.exit_reason],
    ['Net R',trade.pnl_rr_net],
    ['Net R after tax',trade.pnl_rr_after_tax],
    ['Decision bar close (UTC)',trade.bar_time?.decision_bar?.bar_close_utc],
    ['Fill bar close (UTC)',trade.bar_time?.fill_bar?.bar_close_utc],
    ['Exit bar close (UTC)',trade.bar_time?.exit_bar?.bar_close_utc],
  ];
  return <section id={id} className="card" aria-label="Research execution Trade Trace">
    <h3 className="card-title">Trade Trace and lifecycle</h3>
    <label htmlFor={id+'-trade'}>Trace research trade</label>
    <select id={id+'-trade'} className="select" value={trades[selected]?selected:0} onChange={event=>setSelected(Number(event.target.value))}>
      {trades.map((row,index)=><option key={index} value={index}>{row.trade_id || `Trade ${index+1}`}</option>)}
    </select>
    {chartLink(trade.trade_id)}
    <dl className="detail-grid">{fields.map(([label,value])=><React.Fragment key={label}><dt>{label}</dt><dd>{value==null || value===''?'Not recorded':String(value)}</dd></React.Fragment>)}</dl>
  </section>;
}

function ResearchExecutionTradeChart({report,trades,initialTradeId}){
  const [selected,setSelected]=React.useState(initialTradeId || '');
  const trade=trades.find(row=>row.trade_id===selected);
  const tradeId=trade?.trade_id || '';
  const [result,setResult]=React.useState(null);
  const container=React.useRef(null);
  const current=result?.tradeId===tradeId?result:null;
  const data=current?.data;
  React.useEffect(()=>{
    let cancelled=false;
    window.ApiClient.fetchResearchTradeChart(report.execution_id,tradeId).then(payload=>{
      if(payload.ok!==true)throw Error(payload.error || 'Research chart unavailable');
      if(payload.execution_id!==report.execution_id || payload.trade_id!==tradeId ||
          payload.timeframe!==report.evaluation.timeframe || payload.source_sha256!==report.source.sha256)
        throw Error('Chart evidence does not match this research trade');
      if(!cancelled)setResult({tradeId,data:payload});
    }).catch(error=>{if(!cancelled)setResult({tradeId,error:error.message});});
    return ()=>{cancelled=true;};
  },[report.execution_id,report.evaluation.timeframe,report.source.sha256,tradeId]);
  React.useEffect(()=>{
    if(!data || !container.current || !window.LightweightCharts)return;
    const time=value=>Date.parse(value+'Z')/1000;
    const chart=window.LightweightCharts.createChart(container.current,{
      autoSize:true,layout:{background:{color:'transparent'},textColor:'#7f8da6'},
      grid:{vertLines:{color:'#1e2a44'},horzLines:{color:'#1e2a44'}},
      timeScale:{timeVisible:true,secondsVisible:false},
    });
    const candles=chart.addCandlestickSeries();
    candles.setData(data.bars.map(row=>({...row,time:time(row.time)})));
    if(tradeId){
      const entry=time(data.entry_bar),exit=time(data.exit_bar);
      candles.setMarkers([
        {time:entry,position:'belowBar',color:'#3b82f6',shape:'arrowUp',text:'Entry bar'},
        {time:exit,position:'aboveBar',color:'#a855f7',shape:'arrowDown',text:'Exit bar'},
      ]);
      chartTradeLevelLines({...data.levels,trade_id:tradeId}).forEach(level=>candles.createPriceLine(level));
    }
    chart.timeScale().fitContent();
    return ()=>chart.remove();
  },[data,tradeId]);
  return <section className="card" aria-label="Research execution Trade Chart">
    <h3 className="card-title">Trade Chart · {report.evaluation.timeframe}</h3>
    <label>Chart focus <select className="select" value={tradeId} onChange={event=>setSelected(event.target.value)}>
      <option value="">Evaluation window</option>
      {trades.map(row=><option key={row.trade_id} value={row.trade_id}>{row.trade_id}</option>)}
    </select></label>
    {!current && <p role="status">Loading recorded candles…</p>}
    {current?.error && <p role="alert">{current.error}</p>}
    {data && <><p>{tradeId ? `${tradeId} · ${data.bars.length} candles · UTC. Markers identify the entry and exit bars.` :
      `Evaluation window · showing ${data.bars.length} of ${data.evaluation_bars} candles · UTC.`}</p>
      <div ref={container} role="img" aria-label={tradeId ? `Candles and recorded trade levels for ${tradeId}` : 'Research evaluation candles'} style={{height:420}}/>
      {trade && <dl className="detail-grid">
        <dt>Entry bar open (UTC)</dt><dd>{data.entry_bar}</dd>
        <dt>Entry fill timing</dt><dd>{trade.bar_time.fill_bar.fill_at || 'Not recorded'}</dd>
        <dt>Exit bar open (UTC)</dt><dd>{data.exit_bar}</dd>
      </dl>}
    </>}
  </section>;
}

function researchScreenHref(executionId,view,tradeId=''){
  const workspace=readWorkspaceResult(new URLSearchParams(window.location.search));
  if(workspace?.result.kind==='research_execution' && workspace.result.id===executionId){
    return workspaceResultHref(workspace.result,{...workspace.scope,methodId:view},true,tradeId);
  }
  const params=new URLSearchParams({execution_id:executionId});
  if(view!=='overview')params.set('research_view',view);
  if(tradeId)params.set('trade_id',tradeId);
  return '?'+params.toString();
}

function researchReportNavigation(report,view,href){
  const instrument=report.selection?.instrument;
  const executionId=report.execution_id;
  const routes=report.selection?.method==='scanner_results'?{}:{
    Trades:'trades',TradeTrace:'trace',Rejections:'refusals',SessionAnalysis:'sessions',TradeChart:'chart',
  };
  const links=Object.fromEntries(Object.entries(routes).map(([item,screen])=>[item,{view:screen,href:href(screen)}]));
  return {links,view,instrument,executionId};
}

function researchExecutionEvidence(report){
  const scanner=report.selection?.method==='scanner_results';
  const trades=Array.isArray(report.trades)?report.trades:[];
  const refusals=Array.isArray(report.rejections)?report.rejections:[];
  const clockId=report.source?.clock?.clock_id;
  const timeframe=report.evaluation?.timeframe;
  const chartSourceAvailable=!!(!scanner && timeframe && clockId && report.source?.clock?.status==='RESOLVED'
    && report.source?.sha256 && report.source?.path && report.evaluation?.start_utc && report.evaluation?.end_utc);
  const chartTrades=chartSourceAvailable ? trades.filter(trade=>trade.trade_id && trade.bar_time?.timeframe===timeframe && trade.bar_time?.clock_id===clockId
        && trade.bar_time.fill_bar?.bar_open_utc && trade.bar_time.exit_bar?.bar_open_utc)
    : [];

  const provenance=[
    ['Execution ID',report.execution_id], ['Source run ID',report.source_run_id || report.selection?.source_run_id],
    ['Candle source',report.source?.path], ['Candle source SHA-256',report.source?.sha256],
    ['Source timeframe',report.source?.timeframe], ['Execution timeframe',report.bar_time?.timeframe],
    ['Configuration version',report.config?.version], ['Configuration SHA-256',report.config?.sha256],
  ].filter(([,value])=>value!=null && value!=='');
  const checks=[
    ['overview',scanner?'Scanner attribution':'Execution overview','Available'],
    ...(!scanner?[
      ['trades','Trade Explorer',trades.length?`${trades.length} booked trades`:'No booked trades'],
      ['trace','Trade Trace',trades.length?`${trades.length} recorded trades`:'No booked trades'],
      ['refusals','Rejections',refusals.length?`${refusals.length} recorded refusals`:'No refusal rows in this report'],
      ['sessions','Session Analysis',trades.some(trade=>trade.session)?'Recorded trade sessions':'No recorded trade sessions'],
      ['chart','Trade Chart',chartSourceAvailable?`Evaluation candles · ${chartTrades.length} chartable trades`:'Candle source evidence unavailable'],
      ['comparison','Strategy vs buy-and-hold',report.comparison?'Recorded comparison':'Comparison screen available'],
    ]:[]),
    ...(report.verdict?[['verdict','Holdout verdict','Recorded']]:[]),
    ['provenance','Execution and source evidence',provenance.length?'Recorded':'Unavailable',provenance.length>0],
    ['limits','Limits of this result',report.limits?.length?'Recorded':'No limits recorded',!!report.limits?.length],
  ];
  return {scanner,trades,refusals,chartTrades,chartSourceAvailable,provenance,checks};
}

// One renderer for every research result, used by the launch panel and by history.
function ResearchResultView({report,routed=false,onNavigation}){
  const method=report.selection?.method || 'account_backtest',verdict=report.verdict,stats=report.statistics || {};
  const name=`${report.selection?.instrument}-${report.selection?.direction}-${report.selection?.strategy_id}-${report.selection?.fm_id}-${method}-result.json`;
  const scopeId=React.useId();
  const sectionId=key=>`research-${scopeId}-${key}`;
  const [localView,setLocalView]=React.useState('overview');
  const [localTrade,setLocalTrade]=React.useState('');
  const {scanner,trades,refusals,chartTrades,chartSourceAvailable,provenance,checks}=researchExecutionEvidence(report);
  const sessions=new Map();
  trades.forEach(trade=>{
    const session=trade.session || 'Unrecorded';
    sessions.set(session,(sessions.get(session) || 0)+1);
  });
  const screens=[['coverage','Coverage'],...checks.filter(([, , , available=true])=>available)
    .map(([key,label])=>[key,key==='trace'?'Trade Trace':label])];
  const query=new URLSearchParams(window.location.search);
  const workspace=readWorkspaceResult(query);
  const workspaceLinked=workspace?.inspect && workspace.result.kind==='research_execution' && workspace.result.id===report.execution_id;
  const linked=routed && (workspaceLinked || query.get('execution_id')===report.execution_id);
  const requestedView=linked
    ? (workspaceLinked?workspace.scope.methodId:query.get('research_view')) || 'overview'
    : localView;
  const screenExists=screens.some(([key])=>key===requestedView);
  const view=screenExists?requestedView:'overview';
  const screenHref=(key,tradeId)=>researchScreenHref(report.execution_id,key,tradeId);
  const switchView=(key,tradeId='')=>routed?undefined:event=>{
    if(event.button!==0 || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey)return;
    event.preventDefault();
    setLocalView(key);
    setLocalTrade(tradeId);
  };
  React.useEffect(()=>{
    if(!onNavigation)return;
    onNavigation(researchReportNavigation(report,view,screen=>researchScreenHref(report.execution_id,screen)));
    return ()=>onNavigation(null);
  },[onNavigation,view,report]);
  return <div className="research-result">
    <p><strong>{report.selection?.instrument} {report.selection?.direction} {report.selection?.strategy_id}</strong> · {RESEARCH_METHOD_LABELS[method] || method} · {report.status}</p>
    <nav className="tab-controls" aria-label="Research execution screens">
      {screens.map(([key,label])=><a key={key} className={`btn ${view===key?'':'outline'}`}
        aria-current={view===key?'page':undefined} href={screenHref(key)} onClick={switchView(key)}>{label}</a>)}
    </nav>
    {!screenExists && <p role="status">{checks.find(([key])=>key===requestedView)?.[2] || 'This screen is unavailable for the selected execution.'}</p>}
    {(view==='coverage' || view==='overview') && <section className="card" aria-labelledby={sectionId('coverage')}>
      <h2 className="card-title" id={sectionId('coverage')}>Research-method coverage</h2>
      <p>Open a screen for this research execution.</p>
      <div className="table-scroll"><table className="dt">
        <thead><tr><th>Check / screen</th><th>Availability</th><th>Open</th></tr></thead>
        <tbody>{checks.map(([key,label,status,available=true])=><tr key={key}>
          <td>{label}</td><td>{status}</td>
          <td>{available?<a href={screenHref(key)} onClick={switchView(key)}>Open {label}</a>:'—'}</td>
        </tr>)}</tbody>
      </table></div>
    </section>}
    {view==='overview' && <>
    <div id={sectionId('overview')} className="data-notice"><strong>{RESEARCH_METHOD_LABELS[method] || method} · {report.status}</strong><p>{report.evaluation?`${report.evaluation.start_utc} → ${report.evaluation.end_utc} · ${report.evaluation.source_rows} bars evaluated${report.evaluation.warmup_bars_declared!=null?` · ${report.evaluation.warmup_bars_declared} warmup bars`:''}. `:''}{scanner?'Scanner detections re-walked through the canonical exit; unsized R, not account bookings.':report.account?.economics_complete?'Carry-cost coverage is complete for the booked trades.':'Overnight carry is unmeasured; booked account values are provisional.'}</p></div>
    {method==='scanner_results'?<>
      <div className="kpis" style={{gridTemplateColumns:'repeat(3,minmax(0,1fr))'}}><Kpi label="Detections walked" value={stats.trades ?? 0}/><Kpi label="Net R lift when strategy agrees" value={researchR(report.agreement_lift_net_r)}/><Kpi label="Scanner clock" value={`${report.scanner.clock_offset_hours>=0?'+':''}${report.scanner.clock_offset_hours}h · ${report.scanner.clock_match[0]}/${report.scanner.clock_match[1]}`}/></div>
      <div className="table-scroll"><table className="dt"><caption>Scanner outcomes by strategy agreement (net of measured cost)</caption><thead><tr><th>Group</th><th>Detections</th><th>Win rate</th><th>Avg net R</th><th>Avg gross R</th><th>Profit factor</th></tr></thead><tbody>{Object.entries(report.groups || {}).map(([group,value])=><tr key={group}><td>{group.replace('strategy_','Strategy ')}</td><td>{value.statistics.trades}</td><td>{value.statistics.win_rate_pct==null?'—':`${value.statistics.win_rate_pct}%`}</td><td>{researchR(value.statistics.avg_r)}</td><td>{researchR(value.mean_gross_r)}</td><td>{value.statistics.profit_factor ?? '—'}</td></tr>)}</tbody></table></div>
      <p className="muted">Stored scanner outcomes disagreed with the canonical re-walk on {report.scanner.stored_outcome_disagreements} detections; they are not used. Source {report.scanner.path}.</p>
      {report.detections?.length>0 && <details><summary>Detection sample ({report.detections.length})</summary><div className="table-scroll"><table className="dt"><thead><tr><th>Time</th><th>Group</th><th>Exit</th><th>Stored</th><th>Net R</th><th>Bars</th></tr></thead><tbody>{report.detections.map((row,index)=><tr key={index}><td>{row.timestamp}</td><td>{row.group}</td><td>{row.exit_kind}</td><td>{row.stored_outcome ?? '—'}</td><td>{researchR(row.net_r)}</td><td>{row.bars}</td></tr>)}</tbody></table></div></details>}
    </>:<>
      <div className="kpis" style={{gridTemplateColumns:'repeat(4,minmax(0,1fr))'}}><Kpi label="Booked trades" value={stats.trades}/><Kpi label="Recorded win rate" value={stats.win_rate_pct==null?'No trade denominator':`${stats.win_rate_pct}%`}/><Kpi label="Avg net R" value={researchR(stats.avg_r)}/><Kpi label="Account refusals" value={report.counters?.account_rejected || 0}/></div>
      {report.account && <p>Booked balance{report.account.economics_complete?'':' (provisional)'}: ₹{Number(report.account.booked_capital_inr).toLocaleString()} from ₹{Number(report.account.initial_capital_inr).toLocaleString()}.</p>}
      {stats.trades===0 && <p>No trades were booked. Refusals and missing inputs are retained in the result; this is not evidence of profitability.</p>}
    </>}
    {Object.keys(report.strategy_errors || {}).length>0 && <div className="data-notice" role="alert"><strong>Strategy input errors</strong><ul>{Object.entries(report.strategy_errors).map(([message,count])=><li key={message}>{message} × {count}</li>)}</ul></div>}
    </>}
    {!scanner && (view==='trades' || view==='overview' && trades.length>0) && <section className="card" aria-label="Research execution Trade Explorer">
      <h3 className="card-title">Trade Explorer</h3>
      {!trades.length ? <p>{Array.isArray(report.trades)?'No booked trades in this execution.':'Trade records unavailable for this execution.'}</p> :
      <div className="table-scroll"><table className="dt"><thead><tr><th>Trade</th><th>Direction</th><th>Entry time</th><th>Exit time</th><th>Exit</th><th>Net R</th><th>Booked INR</th><th>Carry</th></tr></thead><tbody>{trades.map(row=><tr key={row.trade_id}><td>{row.trade_id}</td><td>{row.direction}</td><td>{row.opened_at}</td><td>{row.closed_at}</td><td>{row.exit_reason}</td><td>{researchR(row.pnl_rr_net)}</td><td>{row.pnl_inr_net}</td><td>{row.carry_status}</td></tr>)}</tbody></table></div>}
    </section>}
    {view==='trace' && (trades.length ? <ResearchExecutionTradeTrace key={report.execution_id} id={sectionId('trace')} trades={trades}
      chartLink={tradeId=>chartTrades.some(row=>row.trade_id===tradeId) &&
        <a className="btn outline" href={screenHref('chart',tradeId)} onClick={switchView('chart',tradeId)}>View trade on chart</a>}/>
      : <section className="card" aria-label="Research execution Trade Trace"><h3 className="card-title">Trade Trace</h3><p>No booked trade lifecycle is available.</p></section>)}
    {view==='chart' && (chartSourceAvailable ?
      <ResearchExecutionTradeChart key={report.execution_id} report={report} trades={chartTrades} initialTradeId={linked?query.get('trade_id'):localTrade}/>
      : <section className="card"><h3 className="card-title">Trade Chart</h3><p>Verified evaluation candles are unavailable for this execution.</p></section>)}
    {view==='refusals' && <section className="card" aria-label="Account refusal evidence">
      <h3 className="card-title">Rejections · account refusals ({refusals.length})</h3>
      {!refusals.length ? <p>No refusal rows are recorded in this report.</p> :
      <div className="table-scroll"><table className="dt"><thead><tr><th>Time</th><th>Bar</th><th>Reason</th></tr></thead><tbody>{refusals.map((row,index)=><tr key={index}><td>{row.timestamp}</td><td>{row.candle_index}</td><td>{row.reason}</td></tr>)}</tbody></table></div>}
    </section>}
    {view==='sessions' && <section className="card" aria-label="Research execution Session Analysis">
      <h3 className="card-title">Session Analysis</h3>
      {!sessions.size ? <p>No booked trade sessions are available.</p> :
      <div className="table-scroll"><table className="dt"><thead><tr><th>Recorded session</th><th>Booked trades</th></tr></thead>
        <tbody>{[...sessions].map(([session,count])=><tr key={session}><th scope="row">{session}</th><td>{count}</td></tr>)}</tbody></table></div>}
    </section>}
    {view==='verdict' && <div className="data-notice" role="status"><strong>Holdout verdict: {verdict.verdict}</strong><p>{verdict.trades} trades (needs {verdict.policy.min_trades}). Mean net R {researchR(verdict.mean_net_r)}{verdict.ci_net_r?` · ${Math.round(verdict.policy.ci_level*100)}% bootstrap interval ${researchR(verdict.ci_net_r[0])} to ${researchR(verdict.ci_net_r[1])}`:''}. PASS needs mean &gt; 0 and the lower bound &gt; {verdict.policy.min_ci_lower_net_r}. This holdout is now spent for this strategy and direction; a PASS is evidence, not production authority.</p></div>}
    {view==='provenance' && <section className="card" aria-label="Execution and source evidence">
      <h3 className="card-title">Execution and source evidence</h3>
      <dl className="detail-grid">{provenance.map(([label,value])=><React.Fragment key={label}><dt>{label}</dt><dd style={{overflowWrap:'anywhere'}}>{value}</dd></React.Fragment>)}</dl>
    </section>}
    {view==='limits' && <section className="card"><h3 className="card-title">Limits of this result</h3><ul>{report.limits.map(note=><li key={note}>{note}</li>)}</ul></section>}
    {!scanner && <div hidden={view!=='comparison'}><ComparisonPanel key={report.execution_id} report={report}/></div>}
    <button className="btn outline" onClick={()=>researchDownload(report,name)}>Export research result</button>
  </div>;
}

function ResearchExecutionPanel({instrument,sourceRun,direction,strategyId,fmId,method,methodInfo,provenance,reviewed,onLaunched}){
  const [windowId,setWindowId]=React.useState('last_500'),[planState,setPlanState]=React.useState(null),[jobState,setJobState]=React.useState(null),[report,setReport]=React.useState(null),[error,setError]=React.useState(''),[busy,setBusy]=React.useState(false),[confirmHoldout,setConfirmHoldout]=React.useState(false);
  const [sourceKind,setSourceKind]=React.useState(sourceRun?'saved_run':'corpus'),[corpora,setCorpora]=React.useState(null),[corpusPath,setCorpusPath]=React.useState(''),[startDate,setStartDate]=React.useState(''),[endDate,setEndDate]=React.useState('');
  React.useEffect(()=>{let cancelled=false;setCorpora(null);setCorpusPath('');setStartDate('');setEndDate('');window.ApiClient.listResearchCorpora(instrument).then(result=>{if(!cancelled)setCorpora(result.ok?result.corpora:[]);}).catch(()=>{if(!cancelled)setCorpora([]);});return()=>{cancelled=true;};},[instrument]);
  // A data window is sent as corpus:<path>@<start>..<end>; the backend resolves it through the corpus SSOT.
  const selectedCorpus=(corpora || []).find(row=>row.path===corpusPath),dateRange=researchFileDateRange(selectedCorpus);
  const corpusReady=!!selectedCorpus && researchDateWindowValid(dateRange,startDate,endDate);
  function selectCorpus(path){const range=researchFileDateRange((corpora || []).find(row=>row.path===path));setCorpusPath(path);setStartDate(range?.min_date || '');setEndDate(range?.max_date || '');}
  const sourceId=sourceKind==='corpus'?(corpusReady?`corpus:${corpusPath}@${startDate}..${endDate}`:''):sourceRun;
  const request={instrument,source_run_id:sourceId,strategy_id:strategyId,fm_id:fmId,direction,window:windowId,method,expected_provenance:provenance};
  const key=researchExecutionKey(request),serial=React.useRef(0);
  const plan=planState?.key===key && researchExecutionPlanCurrent(planState.plan,request)?planState.plan:null;
  React.useEffect(()=>{serial.current+=1;setPlanState(null);setJobState(null);setReport(null);setError('');setBusy(false);setConfirmHoldout(false);return()=>{serial.current+=1;};},[key]);
  async function preflight(){const token=++serial.current;setBusy(true);setError('');setPlanState(null);try{const response=await window.ApiClient.preflightResearch(request);if(token!==serial.current)return;if(!response.ok || !researchExecutionPlanCurrent(response.plan,request))throw new Error(response.error || 'Execution plan does not match this hypothesis');setPlanState({key,plan:response.plan});}catch(reason){if(token===serial.current)setError(reason.message);}finally{if(token===serial.current)setBusy(false);}}
  async function run(retryFailed=false){if(!reviewed || !plan || busy || (method==='holdout' && !confirmHoldout))return;const token=++serial.current;setBusy(true);setError('');setReport(null);try{const response=await window.ApiClient.launchResearch({...request,plan_id:plan.plan_id,retry_failed:retryFailed===true});if(token!==serial.current)return;if(!response.ok || !response.job?.run_id)throw new Error(response.error || 'Research job was not accepted');setJobState({key,executionId:response.execution_id,job:response.job});onLaunched && onLaunched();}catch(reason){if(token===serial.current)setError(`${reason.message}. Check Research history before retrying an uncertain submission.`);}finally{if(token===serial.current)setBusy(false);}}
  const job=jobState?.key===key?jobState.job:null;
  React.useEffect(()=>{
    if(!jobState || jobState.key!==key)return;
    let cancelled=false,timer;
    async function poll(){try{const response=await window.ApiClient.fetchJobStatus(jobState.job.run_id);if(cancelled)return;const next=response.job;if(!next)throw new Error('Research job state unavailable');setJobState(previous=>previous?.key===key?{...previous,job:next}:previous);
      if(next.status==='succeeded'){const result=await window.ApiClient.fetchResearchResult(jobState.executionId);if(cancelled)return;if(!result.report || result.report.execution_id!==jobState.executionId)throw new Error('Completed research job has no matching result artifact');setReport({key,value:result.report});onLaunched && onLaunched();}
      else if(['failed','stopped'].includes(next.status)){setError(next.error || `Research job ${next.status}; no successful result is assumed.`);onLaunched && onLaunched();}
      else timer=setTimeout(poll,1500);
    }catch(reason){if(!cancelled)setError(reason.message);}}
    poll();return()=>{cancelled=true;clearTimeout(timer);};
  },[jobState?.job.run_id,key]);
  const current=report?.key===key?report.value:null;
  const active=job && !['succeeded','failed','stopped'].includes(job.status);
  const intro={account_backtest:"The strategy keeps its configured rules and books trades with the current account rules on the chosen source window. The FM is an observation focus, not a new filter. Each launch is recorded as research on this strategy and direction, which later holdouts must start after.",
    holdout:'One shot. The strategy and direction get a single holdout per timeframe, on bars that start after everything this route has already researched for them on that timeframe. The pass rule is fixed in advance and shown in the plan. Once launched, no second holdout is accepted for this strategy, direction and timeframe, whatever the FM.',
    scanner_results:"Recorded scanner detections in the window are re-walked through the canonical exit (stored outcomes are ignored) and split by whether this strategy gave the same direction on that bar. This attributes scanner outcomes to the strategy without booking an account."}[method];
  return <section className="card research-execution" style={{marginTop:16}}><div className="card-title">4 · Run {RESEARCH_METHOD_LABELS[method]}</div><p>{intro}</p>
    <label htmlFor="research-source">Data source</label><select id="research-source" className="select" value={sourceKind} disabled={busy || !!active} onChange={event=>setSourceKind(event.target.value)}><option value="saved_run" disabled={!sourceRun}>Selected saved run{sourceRun?'':' (none selected)'}</option><option value="corpus">Date window from reviewed market data</option></select>
    {sourceKind==='corpus' && <><div className="hypothesis-selectors"><div><label htmlFor="research-corpus">Reviewed data file</label><select id="research-corpus" className="select" value={corpusPath} disabled={busy || !!active || !corpora} onChange={event=>selectCorpus(event.target.value)}><option value="">{corpora==null?'Loading reviewed data…':corpora.length?'Select a data file':`No clock-reviewed ${instrument} data`}</option>{(corpora || []).map(row=><option key={row.path} value={row.path}>{row.timeframe} · {row.path} · clock {row.clock_id}</option>)}</select></div>
      <div><label htmlFor="research-start">From (UTC date)</label><input id="research-start" className="select" type="date" min={dateRange?.min_date} max={dateRange?.max_date} aria-describedby="research-date-range" value={startDate} disabled={busy || !!active || !dateRange} onChange={event=>setStartDate(event.target.value)}/></div>
      <div><label htmlFor="research-end">To (UTC date, inclusive)</label><input id="research-end" className="select" type="date" min={dateRange?.min_date} max={dateRange?.max_date} aria-describedby="research-date-range" value={endDate} disabled={busy || !!active || !dateRange} onChange={event=>setEndDate(event.target.value)}/></div></div>
      <p id="research-date-range" className="muted" aria-live="polite">{dateRange?`Available dates (UTC): minimum ${dateRange.min_date} · maximum ${dateRange.max_date}. Both date fields use this file's range.`:selectedCorpus?`Date range unavailable: ${selectedCorpus.date_range?.reason || 'The selected file could not be read.'}`:'Select a data file to see its available date range.'}</p>
      {dateRange && !corpusReady && <p role="alert">Choose dates within the file's range, with From on or before To.</p>}</>}
    <label htmlFor="research-window">Evaluation window</label><select id="research-window" className="select" value={windowId} disabled={busy || !!active} onChange={event=>setWindowId(event.target.value)}><option value="last_500">Last 500 bars of the source</option><option value="last_2000">Last 2,000 bars of the source</option><option value="full_run">Whole source window (maximum 20,000 bars)</option></select>
    <div className="toolbar-actions" style={{marginTop:14}}><button className="btn outline" disabled={busy || !!active || !sourceId} onClick={preflight}>Check execution readiness</button><button className="btn" disabled={!reviewed || !plan || busy || !!active || (method==='holdout' && !confirmHoldout)} onClick={()=>run(false)}>{method==='holdout'?'Spend holdout and run':'Run reviewed hypothesis'}</button></div>
    {!reviewed && <p className="muted">Tick the review acknowledgement above to enable running.</p>}
    {plan && <div className="data-notice"><strong>Execution plan ready · {RESEARCH_METHOD_LABELS[method]}</strong><p>{instrument} · {direction} · {strategyId} · {fmId} · {plan.source.timeframe} · {plan.source.manifest_sha256?'saved run':'data'} window {plan.source.start_utc} → {plan.source.end_utc} · {plan.source.path}</p>
      {method!=='scanner_results' && <p>Account {plan.account.account_id} · capital ₹{plan.account.capital_inr.toLocaleString()} · all-in stop limit ₹{plan.account.max_sl_inr.toLocaleString()} · minimum TP2 net ₹{plan.account.minimum_net_inr.toLocaleString()}{plan.account.market==='SPOT'?` · spot: notional capped at ₹${plan.account.notional_cap_inr.toLocaleString()}, LONG only`:''}.</p>}
      <p>{method==='scanner_results'?"Each detection keeps the scanner's own entry, stop and target; canonical SL-first exit, configured TTL.":plan.exit_policy+'.'} Warmup {plan.policy?.exploration?.warmup_bars} bars before the window.</p>
      {plan.evaluation_window && <p>Holdout bars fixed now: {plan.evaluation_window.start_utc} → {plan.evaluation_window.end_utc} ({plan.evaluation_window.bars.toLocaleString()} bars), after everything already researched for this strategy and direction.</p>}
      {plan.policy?.holdout && <p>Pass rule: at least {plan.policy.holdout.min_trades} trades, mean net R &gt; 0 and the {Math.round(plan.policy.holdout.ci_level*100)}% bootstrap lower bound &gt; {plan.policy.holdout.min_ci_lower_net_r} ({plan.policy.holdout.bootstrap_resamples} resamples, seed {plan.policy.holdout.bootstrap_seed}).</p>}
      {plan.scanner && <p>Scanner records {plan.scanner.path} · {(plan.scanner.bytes/1048576).toFixed(1)} MB · sha256 {plan.scanner.sha256.slice(0,12)}… · clock resolved from the data at run time.</p>}</div>}
    {plan && method==='holdout' && <label className="research-review"><input type="checkbox" checked={confirmHoldout} onChange={event=>setConfirmHoldout(event.target.checked)}/>I understand this spends the only holdout for {instrument} {direction} {strategyId}.</label>}
    {job && <p role="status">Research job {job.status} · {job.run_id}</p>}{job?.status==='failed' && job.exit_code!=null && <button className="btn outline" disabled={!reviewed || !plan || busy} onClick={()=>run(true)}>Retry confirmed failed job</button>}{error && <div className="data-notice" role="alert">{error}</div>}
    {current && <ResearchResultView key={current.execution_id} report={current}/>}
  </section>;
}

function researchHistoryTimeframe(row){return row.timeframe || row.source?.timeframe;}
function researchExecutionIdValid(id){return /^[a-f0-9]{64}$/.test(id);}
function researchExecutionUtc(value){const timestamp=Date.parse(value);return Number.isFinite(timestamp)?new Date(timestamp).toISOString().replace('T',' ').slice(0,19):'—';}

// Recorded research executions, newest first. Polls while a managed job is running.
function ResearchHistoryPanel({refreshKey,monitor=false,initialExecutionId='',initialInstrument='',initialTimeframe='',onNavigation}){
  const [rows,setRows]=React.useState(null),[error,setError]=React.useState(''),[openId,setOpenId]=React.useState(initialExecutionId),[opened,setOpened]=React.useState(null),[tick,setTick]=React.useState(0);
  const [timeframe,setTimeframe]=React.useState(initialTimeframe);
  const [query,setQuery]=React.useState(initialExecutionId);
  const idQuery=query.trim().toLowerCase();
  const listedReport=!!rows?.find(row=>row.execution_id===openId)?.summary;
  React.useEffect(()=>{let cancelled=false,timer;window.ApiClient.listResearchExecutions().then(result=>{if(cancelled)return;if(!result.ok)throw new Error(result.error || 'Research history unavailable');setRows(result.executions);setError('');
    if(result.executions.some(row=>row.job && !['succeeded','failed','stopped','unknown'].includes(row.job.status)))timer=setTimeout(()=>setTick(value=>value+1),3000);
    else if(monitor)timer=setTimeout(()=>setTick(value=>value+1),15000);
  }).catch(reason=>{if(!cancelled){setError(reason.message);if(monitor)timer=setTimeout(()=>setTick(value=>value+1),15000);}});return()=>{cancelled=true;clearTimeout(timer);};},[refreshKey,tick,monitor]);
  React.useEffect(()=>{
    if(!openId)return;
    let cancelled=false;
    window.ApiClient.fetchResearchResult(openId).then(result=>{
      if(cancelled)return;
      if(result.ok===false)throw new Error(result.error || 'Research report unavailable');
      if(result.report && result.report.execution_id!==openId)throw new Error('The report ID does not match this execution.');
      if(result.report && initialInstrument && openId===initialExecutionId && result.report.selection?.instrument!==initialInstrument)
        throw new Error('The report instrument does not match this selection.');
      setOpened({id:openId,report:result.report,error:''});
    }).catch(reason=>{if(!cancelled)setOpened({id:openId,report:null,error:reason.message});});
    return()=>{cancelled=true;};
  },[openId,listedReport,initialExecutionId,initialInstrument]);
  function open(id){setOpened(null);setOpenId(openId===id?null:id);}
  const running=(rows || []).filter(row=>row.job && !['succeeded','failed','stopped','unknown'].includes(row.job.status)).length;
  const timeframes=[...new Set([timeframe,...(rows || []).map(researchHistoryTimeframe)].filter(Boolean))];
  const visibleRows=(rows || []).filter(row=>(!timeframe || researchHistoryTimeframe(row)===timeframe) && (!idQuery || row.execution_id.startsWith(idQuery) || row.job?.run_id?.toLowerCase()===idQuery));
  const detail=openId && <div><p>Execution ID <code style={{overflowWrap:'anywhere'}}>{openId}</code> · <a href={`?execution_id=${openId}`}>Link to this execution</a></p>{opened?.id!==openId?<p role="status">Loading result…</p>:opened.error?<p role="alert">{opened.error}</p>:opened.report?<ResearchResultView key={openId} report={opened.report} routed={monitor} onNavigation={onNavigation}/>:<p>No report recorded for this ID yet. Check the ID or refresh the monitor.</p>}</div>;
  return <section className="card" style={{marginTop:14}}><div className="card-title">Research history and monitor</div><p className="muted">Recorded research runs, newest first. {running?`${running} dashboard jobs running. `:''}{monitor?'The monitor refreshes automatically for new execution records and reports. Command-line executions can publish reports without a dashboard job.':'Use Refresh to check for new reports.'}</p>
    <form className="toolbar-actions" onSubmit={event=>{event.preventDefault();if(researchExecutionIdValid(idQuery)){setTimeframe('');setOpenId(idQuery);}}}><label htmlFor="research-execution-search">Research execution ID</label><input type="search" id="research-execution-search" className="select" value={query} onChange={event=>setQuery(event.target.value)} placeholder="Paste an ID or type its prefix"/><button className="btn outline" disabled={!researchExecutionIdValid(idQuery)}>Open by ID</button></form>
    <div className="toolbar-actions"><label htmlFor="research-history-timeframe">Research timeframe</label><select id="research-history-timeframe" className="select" value={timeframe} onChange={event=>{setTimeframe(event.target.value);setOpenId(null);setOpened(null);}}><option value="">All timeframes</option>{timeframes.map(value=><option key={value}>{value}</option>)}</select><button className="btn outline" onClick={()=>setTick(value=>value+1)}>Refresh</button></div>
    {error && <div className="data-notice" role="alert">{error}</div>}{!rows && !error && <p role="status">Loading research history…</p>}
    {rows && !visibleRows.length && <p>{timeframe || idQuery?'No recent executions match these filters.':'No research runs recorded yet.'}</p>}
    {detail}
    {visibleRows.length>0 && <div className="table-scroll"><table className="dt"><thead><tr><th>Execution ID</th><th>Launched (UTC)</th><th>Method</th><th>Hypothesis</th><th>Window</th><th>Job</th><th>Outcome</th><th></th></tr></thead><tbody>{visibleRows.map(row=>{const summary=row.summary,req=row.request || {};
      const outcome=row.error || (summary?[summary.verdict?.verdict || summary.status,summary.statistics && `${summary.statistics.trades} ${req.method==='scanner_results'?'detections':'trades'} · avg net R ${researchR(summary.statistics.avg_r)}`].filter(Boolean).join(' · '):'Awaiting report');
      return <React.Fragment key={row.execution_id}><tr><td><a href={`?execution_id=${row.execution_id}`} title={row.execution_id}><code>{row.execution_id.slice(0,12)}</code></a></td><td>{researchExecutionUtc(row.launched_at)}</td><td>{RESEARCH_METHOD_LABELS[req.method] || req.method || '—'}</td><td>{req.instrument} {req.direction} {req.strategy_id} · {req.fm_id}</td><td>{row.source?`${researchHistoryTimeframe(row)} ${req.window} · ends ${String(row.source.end_utc).slice(0,10)}`:'—'}</td><td>{row.job?.status || 'No dashboard job'}{row.retries?` · ${row.retries} retr${row.retries>1?'ies':'y'}`:''}</td><td>{outcome}</td><td><button className="btn outline" disabled={!summary && openId!==row.execution_id} onClick={()=>open(row.execution_id)}>{openId===row.execution_id?'Close':'Open result'}</button></td></tr>
        </React.Fragment>;})}</tbody></table></div>}
    {rows?.some(row=>row.job?.status==='failed') && <p className="muted">A failed job can be retried from its hypothesis panel after the process exit is confirmed. Logs: <a href="http://localhost:8787/ui_kits/control_plane/" target="_blank" rel="noreferrer">control-plane job history ↗</a></p>}
  </section>;
}

// Existing scanner inspection stays separate; it is not evidence for the selected strategy/FM.
function RecordedScannerEvidence({instrument,direction,refreshKey}) {
  const [open,setOpen]=React.useState(false),[page,setPage]=React.useState(1),[result,setResult]=React.useState(null),[error,setError]=React.useState('');
  const key=`${instrument}|${direction}|${page}`;
  React.useEffect(()=>{setPage(1);},[instrument,direction]);
  React.useEffect(()=>{let cancelled=false;setResult(null);setError('');if(!open)return;window.ApiClient.fetchOpportunities(instrument,page,direction.toLowerCase(),'').then(data=>{if(cancelled)return;if(data.error)throw new Error(data.error);setResult({...data,key,records:researchRowsForSide(data.records,direction)});}).catch(reason=>{if(!cancelled)setError(reason.message);});return()=>{cancelled=true;};},[key,open,refreshKey]);
  const current=result?.key===key?result:null;
  return <section className="card" style={{marginTop:14}}><div className="card-title">Separate recorded scanner evidence</div><p className="muted">Instrument-wide {direction} scanner records. These are not attributed to the chosen strategy/FM, saved run or hypothesis, and do not establish account eligibility.</p><button className="btn outline" onClick={()=>setOpen(!open)}>{open?'Hide':'Show'} recorded scanner evidence</button>{open && <>{error && <p role="alert">{error}</p>}{!current && !error && <p role="status">Loading scanner records…</p>}<div className="table-scroll"><table className="dt"><thead><tr><th>Time</th><th>Direction</th><th>Outcome</th><th>RR achieved</th></tr></thead><tbody>{(current?.records || []).map((row,index)=><tr key={index}><td>{row.timestamp}</td><td>{direction}</td><td>{row.outcome}</td><td>{row.rr_achieved ?? '—'}</td></tr>)}</tbody></table>{current && !current.records.length && <p>No recorded opportunities on this page for {direction}.</p>}</div><div className="toolbar-actions"><button className="btn outline" disabled={page===1 || !current} onClick={()=>setPage(page-1)}>Previous scanner page</button><span>Page {page}</span><button className="btn outline" disabled={!current?.has_more} onClick={()=>setPage(page+1)}>Next scanner page</button></div></>}</section>;
}

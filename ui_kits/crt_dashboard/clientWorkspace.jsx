// One presentation catalogue: availability is never a passed validation verdict.
const WORKSPACE_CATEGORIES=['All checks','Saved-run review','Directional research','Runtime audit','Model audit','System and tools'];
const WORKSPACE_METHODS=[
  {id:'performance',name:'Run performance overview',question:'What returns, drawdown and trade counts were recorded?',category:'Saved-run review',page:'Executive',context:'Selected saved run',detail:'Recorded summary, equity and performance measures; historical results only.'},
  {id:'journal',name:'Trade journal and direction breakdown',question:'Which positions were booked for this direction?',category:'Saved-run review',page:'Trades',sub:'Trades',direction:true,context:'Selected saved run',detail:'Recorded LONG/SHORT positions, action mappings, net R and filtered CSV.'},
  {id:'trace',name:'Trade Trace and lifecycle',question:'What entry, exit and levels were recorded for each trade?',category:'Saved-run review',page:'Trades',sub:'TradeTrace',direction:true,context:'Selected saved run',detail:'Booked trade details, original/UTC timestamps and links to highlighted candles.'},
  {id:'rejections',name:'Unentered setups and rejection reasons',question:'Why were recorded setups not entered?',category:'Saved-run review',page:'Trades',sub:'Rejections',direction:true,context:'Selected saved run',detail:'Recorded refusal events and candle links. Missing directions remain Unassigned; unlogged events are not invented.'},
  {id:'sessions',name:'Recorded session breakdown',question:'How are this run\'s recorded results distributed by session?',category:'Saved-run review',page:'Trades',sub:'SessionAnalysis',context:'Selected saved run',detail:'Whole-run session results. Direction/session cross-breakdowns are not supplied.'},
  {id:'chart',name:'Trade chart, levels and clock evidence',question:'Where do booked trades and refused setups appear on the candles?',category:'Saved-run review',page:'Trades',sub:'TradeChart',direction:true,context:'Selected saved run and bound corpus',detail:'Entry/SL/TP/exit levels, clock warnings, CRT and available lifecycle overlays.'},
  {id:'backtest',name:'Backtest Lab overview',question:'What does the saved backtest report for the selected period?',category:'Saved-run review',page:'Backtests',sub:'Backtests',context:'Selected saved run',detail:'Recorded backtest KPIs, period filtering and run details. Opening the screen does not launch a job.'},
  {id:'backtest_trades',name:'Backtest trade records',question:'Which trade records belong to this backtest period?',category:'Saved-run review',page:'Backtests',sub:'BacktestTrades',context:'Selected saved run',detail:'The Backtest Lab trade table for its selected period.'},
  {id:'statistics',name:'Recorded trade statistics',question:'What distribution and streak statistics were recorded?',category:'Saved-run review',page:'Backtests',sub:'BacktestStats',context:'Selected saved run',detail:'Descriptive statistics of recorded trades; no predictive claim.'},
  {id:'calendar',name:'Calendar-window analysis',question:'How do recorded results vary across calendar windows?',category:'Saved-run review',page:'Backtests',sub:'WalkForward',mode:'limited',context:'Selected saved run',detail:'Calendar buckets of one run; not retrained walk-forward validation.'},
  {id:'bootstrap',name:'Trade bootstrap',question:'What spread results from resampling the recorded trade R values?',category:'Saved-run review',page:'Backtests',sub:'MonteCarlo',mode:'limited',context:'Selected saved run',detail:'Trade bootstrap with sample-size limits; not holdout or market-regime validation.'},
  {id:'regimes',name:'Recorded regime breakdown',question:'How are this run\'s recorded results distributed by regime?',category:'Saved-run review',page:'Backtests',sub:'RegimeAnalysis',context:'Selected saved run',detail:'Recorded regime groups; no new strategy fitting or regime prediction.'},
  {id:'parameters',name:'Run parameters and configuration',question:'Which configuration and parameters belong to this saved run?',category:'Saved-run review',page:'Backtests',sub:'Parameters',context:'Selected saved run',detail:'Recorded configuration dump and provenance; fallback sources are identified.'},
  {id:'research',name:'Trading Playground',question:'Which strategy and entry FMs deserve a fresh trade review?',category:'Directional research',page:'Research',sub:'Research',direction:true,context:'Live strategy registry, FM ontology and source bindings',detail:'Structured LONG/SHORT choices, design review and isolated strategy execution after readiness checks. Date-window backtests, recorded FM/timing evidence and current BTCUSDT M15 LONG recurrence checks for manual review. Saved-run performance is context only.'},
  {id:'runtime',name:'Recorded event pipeline',question:'Which engine events and transitions were recorded?',category:'Runtime audit',page:'Runtime',sub:'EventPipeline',context:'Selected saved run; bounded event sample',detail:'Event timeline, transition counts and declared sample boundaries.'},
  {id:'signal_counts',name:'Recorded signal-flow counts',question:'Which state transitions appear in the recorded event sample?',category:'Runtime audit',page:'Runtime',sub:'SignalFlow',context:'Selected saved run; bounded event sample',detail:'Observed event/transition counts; not causal or predictive probabilities.'},
  {id:'alerts',name:'Reported alerts and kill-switch state',question:'Which alerts or unavailable safety observations are reported?',category:'Runtime audit',page:'Runtime',sub:'Alerts',context:'Reported system state and selected run',detail:'Recorded alerts, missing evidence and kill-switch observation status; not live-feed certification.'},
  {id:'state_graph',name:'Observed state-transition graph',question:'How do recorded state transitions connect in this run?',category:'Runtime audit',page:'Intelligence',context:'Selected saved run; bounded event sample',detail:'Observed transition graph and evidence export; counts are not probabilities.'},
  {id:'gaussian_models',name:'Gaussian model registry',question:'Which Gaussian model versions and recorded metrics exist?',category:'Model audit',page:'Models',sub:'GaussianModels',context:'Global model registry',detail:'Recorded Gaussian model metadata and comparisons; registry presence is not validation.'},
  {id:'zone_models',name:'Zone Gate model registry',question:'Which Zone Gate model versions and recorded metrics exist?',category:'Model audit',page:'Models',sub:'ZoneModels',context:'Global model registry',detail:'Recorded Zone Gate versions and metadata.'},
  {id:'rr_models',name:'RR Miner model registry',question:'Which RR Miner model versions and recorded metrics exist?',category:'Model audit',page:'Models',sub:'RRModels',context:'Global model registry',detail:'Recorded RR model versions and metadata.'},
  {id:'tradenet_models',name:'TradeNet model registry',question:'Which TradeNet model versions and recorded metrics exist?',category:'Model audit',page:'Models',sub:'TradeNetModels',context:'Global model registry',detail:'Recorded TradeNet versions and metadata.'},
  {id:'lineage',name:'Recorded model lineage',question:'Which parent-model relationships are explicitly recorded?',category:'Model audit',page:'Models',sub:'Lineage',context:'Global model registry',detail:'Recorded parent relationships only; training order does not imply ancestry.'},
  {id:'drift',name:'Replay-drift audit',question:'Which replay-drift audit records are available?',category:'Model audit',page:'Models',sub:'DriftMonitor',mode:'limited',context:'Global recorded audits',detail:'Existing replay-drift evidence; not feature PSI or live distribution monitoring.'},
  {id:'model_compare',name:'Model metadata comparison',question:'How do two recorded model versions differ?',category:'Model audit',page:'Models',sub:'ShadowCompare',mode:'limited',context:'Global model registry',detail:'Side-by-side metadata; not matched shadow-execution validation.'},
  {id:'promotions',name:'Configuration promotion audit',question:'Which configuration promotion audit events were recorded?',category:'Model audit',page:'Models',sub:'Promotions',context:'Global recorded audits',detail:'Configuration audit evidence; does not establish model deployment history.'},
  {id:'health',name:'System health observations',question:'What backend, disk and recorded safety observations are available?',category:'System and tools',page:'System',sub:'System',context:'Current reported system state',detail:'Measured disk/file metadata and reported state; missing probes remain unknown.'},
  {id:'provenance',name:'Data-source provenance',question:'Which source files and recorded corpus metadata are reported?',category:'System and tools',page:'System',sub:'DataQuality',context:'Instrument/system source metadata',detail:'Reported source paths, metadata and availability; not automatic dataset approval.'},
  {id:'scanner_jobs',name:'Recorded scanner jobs',question:'Which scanner jobs are reported for this instrument?',category:'System and tools',page:'System',sub:'LogsAudit',context:'Instrument-wide scanner jobs',detail:'Recorded job listing and reported status.'},
  {id:'display',name:'Display preferences',question:'Which display preferences can be adjusted?',category:'System and tools',page:'System',sub:'Settings',mode:'workflow',context:'This browser',detail:'Open the compact-card display preference; not a trading configuration change.'},
  {id:'replay',name:'Candle replay and export',question:'How do the recorded candles look during step-by-step replay?',category:'System and tools',page:'Replay Lab',context:'Selected run / available candle corpus',detail:'Candle filtering, playback and JSON export with source availability warnings.'},
  {id:'knowledge',name:'Truth-tier knowledge retrieval',question:'Which documented evidence and truth-tier references can be retrieved?',category:'System and tools',page:'Knowledge',context:'Repository knowledge index',detail:'Verbatim retrieval separated by truth class; not a research conclusion.'},
  {id:'batch',name:'Historical batch launch form',question:'How can a sequential historical backtest batch be prepared?',category:'System and tools',page:'Admin',sub:'HistoricalRun',mode:'workflow',context:'New user-confirmed jobs',detail:'Opens the launch form only. Separate confirmation is required before real backtest jobs start.'},
  {id:'report',name:'Client scope and evidence export',question:'Can the supported check scope and recorded evidence be exported?',category:'Saved-run review',page:'Client Demo',export:true,context:'This workspace selection',detail:'Export supported check, run identities, recorded metrics and coverage; no validated verdict.'},
  {id:'holdout',name:'Frozen holdout validation',category:'Directional research',pending:true,detail:'Pending: frozen training/evaluation chronology and untouched evaluation evidence.'},
  {id:'strategy_backtest',name:'Strategy / FM backtest readiness',category:'Directional research',pending:true,detail:'Inspect the hypothesis, runner and account-journal evidence needed for strategy-specific testing. No active-config substitution.'},
  {id:'scanner_attribution',name:'Scanner-to-hypothesis attribution',category:'Directional research',pending:true,detail:'Inspect the explicit lineage needed to attribute scanner outcomes to a strategy/FM hypothesis.'},
  {id:'retrained_walkforward',name:'Retrained walk-forward validation',category:'Directional research',pending:true,detail:'Pending: repeated train/refit/test windows. Existing calendar buckets do not implement this.'},
  {id:'cpcv',name:'CPCV validation',category:'Directional research',pending:true,detail:'Pending: declared purged cross-validation protocol and recorded results.'},
  {id:'cscv',name:'CSCV / backtest overfitting assessment',category:'Directional research',pending:true,detail:'Pending: variant matrix and combinatorial evaluation evidence.'},
  {id:'multiple_testing',name:'Multiple-testing and leakage controls',category:'Directional research',pending:true,detail:'Pending: registered variant history, freeze chronology and leakage audit.'},
  {id:'cost_stress',name:'Cost / spread / slippage sensitivity',category:'Saved-run review',pending:true,detail:'Pending: measured execution-cost scenarios and matched reruns.'},
  {id:'parameter_sensitivity',name:'Parameter sensitivity study',category:'Saved-run review',pending:true,detail:'Pending: declared parameter scenarios, reruns and selection accounting.'},
  {id:'broker_reconciliation',name:'Backtest-to-broker reconciliation',category:'Runtime audit',pending:true,detail:'Pending: matched broker fills, fees, timing and account records.'},
  {id:'feature_drift',name:'Live feature-distribution monitoring',category:'Model audit',pending:true,detail:'Pending: measured live feature drift; replay-drift audits are a different check.'},
  {id:'live_heartbeat',name:'Live-feed heartbeat validation',category:'System and tools',pending:true,detail:'Pending: an actual live-feed heartbeat probe and freshness contract.'},
];
// Pending experiments have usable setup/readiness screens, never fabricated results.
for(const method of WORKSPACE_METHODS.filter(item=>item.pending))Object.assign(method,{page:'Validation',sub:method.id,setupAvailable:true,direction:true,question:`What evidence is required for ${method.name.toLowerCase()}?`,context:'Selected saved run; evidence-readiness audit only'});
function workspaceMethodById(id) { return WORKSPACE_METHODS.find(method=>method.id===id) || null; }
function workspaceMethodEnabled(method,ready) { return WORKSPACE_METHODS.includes(method) && (!method.pending || method.setupAvailable===true) && !!method.page && (ready===true || method.page==='Research'); }
function workspaceSavedMethodEnabled(method,ready,run) {
  return workspaceMethodEnabled(method,ready) &&
    (!['runtime','signal_counts','state_graph'].includes(method.id) || run?.has_events===true);
}
function workspaceRunReady(result,key,runId,runs,loading) { return !!runId && !loading && result?.key===key && result.value?.ok===true && (runs || []).some(run=>run.run_id===runId); }
function workspaceCanNavigate(page,ready,origin='Client Demo') { return page==='Client Demo' || page==='Admin' || page==='Research' || (ready===true && (origin==='Client Demo' || origin===page) && WORKSPACE_METHODS.some(method=>(!method.pending || method.setupAvailable===true) && method.page===page)); }
function workspaceMethodDirection(method,direction) { return !method?.direction?'':['Research','Validation'].includes(method.page)?(['LONG','SHORT'].includes(direction)?direction:'LONG'):(['','LONG','SHORT','UNASSIGNED'].includes(direction)?direction:''); }
function workspaceMethodState(method,ready) { return method.page==='Research'?'Playground available':!ready?'Select a saved run':method.setupAvailable?'Setup available · experiment pending':method.pending?'Pending — not available':method.mode==='limited'?'Limited analysis':method.mode==='workflow'?'Workflow available':'Recorded inspection'; }

function readWorkspaceResult(params){
  const kind=params.get('result_kind'),id=params.get('result_id'),instrument=params.get('instrument');
  if(!['saved_run','research_execution'].includes(kind) || !id || id.length>1024 ||
      !/^[A-Z0-9_.-]+$/.test(instrument || '') || (kind==='research_execution' && !researchExecutionIdValid(id)))return null;
  const research=kind==='research_execution';
  const service=params.get('service');
  const check=params.get('check');
  const direction=params.get('direction');
  return {
    result:{kind,id,instrument},
    scope:{category:WORKSPACE_CATEGORIES.includes(service)?service:research?'Directional research':'All checks',
      methodId:research?check || 'overview':workspaceMethodById(check)?.id || 'performance',
      direction:['','LONG','SHORT','UNASSIGNED'].includes(direction)?direction:'LONG'},
    inspect:params.get('screen')==='inspect',
  };
}

function workspaceResultHref(result,scope,inspect=false,tradeId=''){
  const params=new URLSearchParams({result_kind:result.kind,result_id:result.id,instrument:result.instrument,
    service:scope.category,check:scope.methodId});
  if(result.kind==='saved_run')params.set('direction',scope.direction);
  if(inspect)params.set('screen','inspect');
  if(inspect && tradeId)params.set('trade_id',tradeId);
  return '?'+params.toString();
}

function workspaceResearchSidebar(report,result,scope){
  if(!report || result?.kind!=='research_execution' || report.execution_id!==result.id ||
      report.selection?.instrument!==result.instrument)return null;
  return researchReportNavigation(report,null,methodId=>workspaceResultHref(result,{...scope,methodId},true));
}

function WorkspaceInventory({title,count,loading,error,retry,retryLabel}){
  const status=loading?'Loading…':error?'Unavailable':count?`${count} listed`:'None listed';
  return <div className="workspace-inventory" data-unavailable={error?true:undefined}>
    <div className="workspace-inventory-row"><span>{title}</span><strong role="status" aria-label={title}>{status}</strong></div>
    {error && <div className="workspace-inventory-retry">
      {typeof error==='string' && <span className="muted">{error}</span>}
      <button type="button" className="btn outline" onClick={retry}>{retryLabel}</button>
    </div>}
  </div>;
}

function ClientWorkspace({selectedInstrument,selectedRun,setSelectedRun,selectedResult,selectResearchResult,openWorkspaceCheck,runs,runLoading,runListError,retryRunList,refreshKey,navigate,workspaceScope,onWorkspaceScopeChange,onWorkspaceEvidence}) {
  const [localScope,setLocalScope]=React.useState({category:'All checks',methodId:'performance',direction:'LONG'});
  const scope=workspaceScope || localScope, setScope=onWorkspaceScopeChange || setLocalScope;
  const method=workspaceMethodById(scope.methodId);
  const [comparison,setComparison]=React.useState('');
  const [primaryResult,setPrimaryResult]=React.useState(null),[secondaryResult,setSecondaryResult]=React.useState(null);
  const [error,setError]=React.useState(''),[comparisonError,setComparisonError]=React.useState('');
  const [researchList,setResearchList]=React.useState(null);
  const [researchListRetry,setResearchListRetry]=React.useState(0);
  const researchListKey=`${selectedInstrument}|${refreshKey}|${researchListRetry}`;
  const currentResearchList=researchList?.key===researchListKey?researchList:null;
  const researchReports=currentResearchList?.reports;
  const researchListError=currentResearchList?.error;
  const [reportState,setReportState]=React.useState(null);
  const researchId=selectedResult?.kind==='research_execution'?selectedResult.id:'';
  const researchKey=`${selectedInstrument}|${researchId}|${refreshKey}`;
  const selectedReport=reportState?.key===researchKey?reportState.report:null;
  const reportError=reportState?.key===researchKey?reportState.error:'';
  const researchChecks=selectedReport?researchExecutionEvidence(selectedReport).checks:[];
  const researchService=['All checks','Directional research'].includes(scope.category);
  const researchCheck=researchService?researchChecks.find(([id])=>id===scope.methodId):null;
  const researchRuns=(researchReports || []).filter(row=>row.request?.instrument===selectedInstrument &&
    ['account_backtest','holdout'].includes(row.request.method) && (row.report_available || row.summary) && researchExecutionIdValid(row.execution_id));
  const savedRunsAvailable=!runLoading && !runListError;
  const runKey=`${selectedInstrument}|${selectedRun}`;
  const comparisonKey=`${selectedInstrument}|${comparison}`;
  const primary=primaryResult?.key===runKey?primaryResult.value:null;
  const secondary=secondaryResult?.key===comparisonKey && comparison!==selectedRun?secondaryResult.value:null;
  const savedRun=(runs || []).find(run=>run.run_id===selectedRun);
  const listed=!!selectedRun && !!savedRun;
  const ready=workspaceRunReady(primaryResult,runKey,selectedRun,runs,runLoading);
  const canOpen=researchId?!!researchCheck && researchCheck[3]!==false:workspaceSavedMethodEnabled(method,ready,savedRun);
  React.useEffect(()=>{setComparison('');},[selectedInstrument]);
  React.useEffect(()=>{if(comparison===selectedRun)setComparison('');},[selectedRun,comparison]);
  React.useEffect(()=>{
    let cancelled=false;
    window.ApiClient.listResearchExecutions(selectedInstrument).then(result=>{
      if(result.ok!==true || !Array.isArray(result.executions))throw Error('Research reports unavailable');
      if(!cancelled)setResearchList({key:researchListKey,reports:result.executions});
    }).catch(()=>{
      if(!cancelled)setResearchList({key:researchListKey,error:true});
    });
    return()=>{cancelled=true;};
  },[selectedInstrument,researchListKey]);
  React.useEffect(()=>{
    setReportState(null);
    if(!researchId)return;
    let cancelled=false;
    window.ApiClient.fetchResearchResult(researchId).then(value=>{
      if(value.ok!==true)throw Error(value.error || 'Research report unavailable');
      if(!value.report)throw Error('No report recorded for this execution ID');
      if(value.report.execution_id!==researchId || value.report.selection?.instrument!==selectedInstrument)
        throw Error('The report identity does not match the selected execution and instrument');
      if(!cancelled)setReportState({key:researchKey,report:value.report});
    }).catch(error=>{if(!cancelled)setReportState({key:researchKey,error:error.message});});
    return()=>{cancelled=true;};
  },[researchKey]);
  React.useEffect(()=>{
    let cancelled=false;setPrimaryResult(null);setError('');
    if(!selectedRun || !listed)return;
    window.ApiClient.fetchBacktestLab(selectedInstrument,selectedRun).then(value=>{
      if(cancelled)return;
      if(value.ok!==true)throw Error(value.error || 'Run evidence unavailable');
      if(value.run_id!==selectedRun || value.instrument!==selectedInstrument)throw Error('The evidence does not match the selected saved run and instrument');
      setPrimaryResult({key:runKey,value});
    }).catch(reason=>{if(!cancelled)setError(reason.message);});
    return()=>{cancelled=true;};
  },[runKey,listed,refreshKey]);
  React.useEffect(()=>{
    let cancelled=false;setSecondaryResult(null);setComparisonError('');
    if(!comparison || comparison===selectedRun)return;
    window.ApiClient.fetchBacktestLab(selectedInstrument,comparison).then(value=>{if(cancelled)return;if(value.ok!==true)throw new Error(value.error || 'Comparison evidence unavailable');setSecondaryResult({key:comparisonKey,value});}).catch(reason=>{if(!cancelled)setComparisonError(reason.message);});
    return()=>{cancelled=true;};
  },[comparisonKey,selectedRun,refreshKey]);
  React.useEffect(()=>{
    onWorkspaceEvidence?.({instrument:selectedInstrument,run:selectedRun,ready,report:selectedReport,refreshKey});
  },[selectedInstrument,selectedRun,ready,selectedReport,refreshKey,onWorkspaceEvidence]);
  const chooseCategory=category=>{
    if(researchId){setScope(previous=>({...previous,category}));return;}
    const first=WORKSPACE_METHODS.find(item=>!item.pending && (category==='All checks' || item.category===category));
    setScope(previous=>({...previous,category,methodId:first.id}));
  };
  const fmt=value=>value==null?'Not recorded':Number(value).toFixed(2);
  const comparisonRows=[['Run',selectedRun,comparison],['Configuration',primary?.run?.config_version,secondary?.run?.config_version],['Scoring',primary?.run?.model_set,secondary?.run?.model_set],['Period',primary?`${primary.period?.start || '?'} → ${primary.period?.end || '?'}`:null,secondary?`${secondary.period?.start || '?'} → ${secondary.period?.end || '?'}`:null],['Trades',primary?.kpis?.n_trades,secondary?.kpis?.n_trades],['Net R',primary?fmt(primary.kpis?.total_r):null,secondary?fmt(secondary.kpis?.total_r):null],['Win rate (%)',primary?fmt(primary.kpis?.win_rate_pct):null,secondary?fmt(secondary.kpis?.win_rate_pct):null],['Maximum drawdown (R)',primary?fmt(primary.kpis?.max_dd_r):null,secondary?fmt(secondary.kpis?.max_dd_r):null]];
  const exportScope=()=>{
    if(!ready || !workspaceMethodEnabled(method,ready))return;
    const report={type:'client_scope_and_recorded_evidence',exported_at:new Date().toISOString(),approach:scope.category,presenter_question:method.question,selected_check:{id:method.id,name:method.name,context:method.context,direction:method.direction?workspaceMethodDirection(method,scope.direction):null},instrument:selectedInstrument,primary:{run_id:selectedRun,period:primary.period,kpis:primary.kpis,config_version:primary.run?.config_version,model_set:primary.run?.model_set},comparison:secondary?{run_id:comparison,period:secondary.period,kpis:secondary.kpis,config_version:secondary.run?.config_version}:null,method_coverage:WORKSPACE_METHODS.map(item=>({id:item.id,name:item.name,state:workspaceMethodState(item,ready),detail:item.detail})),verdict:'No validated research conclusion attached',comparability:'Dataset identity and matched experimental conditions are not certified by this view'};
    const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=`${selectedInstrument}-client-scope.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  const openMethod=item=>{
    if(!workspaceSavedMethodEnabled(item,ready,savedRun))return;
    if(item.export){exportScope();return;}
    if(ready)openWorkspaceCheck(item.id);
    else {setScope(previous=>({...previous,methodId:item.id}));navigate(item.page,item.sub || item.page);}
  };
  function selectBacktest(value){
    const research=researchRuns.find(row=>value===`research:${row.execution_id}`);
    if(research)selectResearchResult(research.execution_id);
    else if(savedRunsAvailable || !value)setSelectedRun(value);
  }
  const checkControls=<div className="workspace-selector-grid">
      <div><label htmlFor="client-approach">Service</label><select id="client-approach" className="select" value={scope.category} onChange={event=>chooseCategory(event.target.value)}>{WORKSPACE_CATEGORIES.map(category=><option key={category}>{category}</option>)}</select></div>
      <div className="workspace-question"><label htmlFor="client-question">Client question / hypothesis</label><select id="client-question" className="select"
        disabled={!!researchId && (!researchService || !selectedReport)} value={researchId && !researchCheck?'':scope.methodId}
        onChange={event=>setScope(previous=>({...previous,methodId:event.target.value}))}>
        {researchId?<><option value="" disabled>Choose a check</option>{researchService && researchChecks.map(([id,label,,available])=>
          <option key={id} value={id} disabled={available===false}>{label}</option>)}</>:
          WORKSPACE_CATEGORIES.slice(1).map(category=><optgroup key={category} label={category}>{WORKSPACE_METHODS.filter(item=>item.category===category && (scope.category==='All checks' || item.category===scope.category)).map(item=><option key={item.id} value={item.id} disabled={!!item.pending && !item.setupAvailable}>{item.setupAvailable?`Setup: ${item.name}`:item.pending?`Pending: ${item.name}`:item.question}</option>)}</optgroup>)}
      </select></div>
      <div><label htmlFor="client-direction">Direction</label>{researchId?
        <select id="client-direction" className="select" disabled><option>{selectedReport?.selection?.direction || 'Awaiting report'}</option></select>:
        <select id="client-direction" className="select" disabled={!method?.direction} value={workspaceMethodDirection(method,scope.direction)} onChange={event=>setScope(previous=>({...previous,direction:event.target.value}))}><option value="" disabled={['Research','Validation'].includes(method?.page)}>Combined overview / not applicable</option><option>LONG</option><option>SHORT</option>{method?.page==='Trades' && <option value="UNASSIGNED">Unassigned</option>}</select>}</div>
    </div>;
  const hasResult=!!(selectedRun || researchId);
  const step=hasResult?(canOpen?3:2):1;
  const savedCount=(runs || []).length;
  const noResults=savedRunsAvailable && !!researchReports && !savedCount && !researchRuns.length;
  return <div className="client-workspace">
    <header className="page-header workspace-page-header">
      <div><h1 className="page-title">Client Workspace</h1><p className="page-sub">Review recorded backtests and research evidence.</p></div>
      <div className="toolbar-actions">
        <button type="button" className="btn outline" onClick={()=>navigate('Research','ResearchHistory')}>Open research run details</button>
        {!researchId && <button type="button" className="btn outline" disabled={!ready || !workspaceMethodEnabled(method,ready)} onClick={exportScope}>Export scope and evidence</button>}
      </div>
    </header>
    <ol className="workspace-steps" aria-label="Workspace workflow">
      {['Select a result','Choose a check','Open the check'].map((label,index)=>
        <li key={label} aria-current={step===index+1?'step':undefined}><span className="step-number" aria-hidden="true">{index+1}</span><strong>{label}</strong></li>)}
    </ol>
    <section className="card workspace-selection" aria-labelledby="workspace-selection-title">
    <div className="workspace-section-heading">
      <h2 id="workspace-selection-title">Choose a result</h2>
      <span className="workspace-instrument" aria-label={`Instrument ${selectedInstrument}`}>{selectedInstrument}</span>
    </div>
    <div className="workspace-inventories" aria-label="Listed results">
      <WorkspaceInventory title="Saved backtests" count={savedCount} loading={runLoading} error={runListError} retry={retryRunList} retryLabel="Retry saved run list"/>
      <WorkspaceInventory title="Research reports" count={researchRuns.length} loading={!researchReports && !researchListError}
        error={researchListError} retry={()=>setResearchListRetry(attempt=>attempt+1)} retryLabel="Retry research reports"/>
    </div>
    <div className="workspace-run-picker">
      <label htmlFor="workspace-run">Saved run to inspect</label>
      <select id="workspace-run" className="select" disabled={!savedRunsAvailable && !researchRuns.length && !researchId}
        value={researchId?`research:${researchId}`:selectedRun || ''} onChange={event=>selectBacktest(event.target.value)} aria-describedby="workspace-backtest-scope">
        <option value="">Select a backtest</option>
        <optgroup label="Saved backtest runs" disabled={!savedRunsAvailable}>
          {(runs || []).map(run=><option key={run.run_id} value={run.run_id}>{runOptionLabel(run)}</option>)}
          {selectedRun && !listed && <option value={selectedRun}>Saved run · {selectedRun}</option>}
        </optgroup>
        {(researchRuns.length>0 || researchId) && <optgroup label="Research backtest reports">
          {researchId && !researchRuns.some(row=>row.execution_id===researchId) && <option value={`research:${researchId}`}>Research execution · {researchId.slice(0,12)}</option>}
          {researchRuns.map(row=>{
            const trades=row.summary?.statistics?.trades;
            return <option key={row.execution_id} value={`research:${row.execution_id}`}>
              {row.request.instrument} · {researchHistoryTimeframe(row) || 'Timeframe unavailable'} · {row.request.strategy_id} {row.request.direction}
              {trades==null?'':` · ${trades} trades`} · {row.summary?.status || 'Report available'}
              {' · '}{researchExecutionUtc(row.launched_at)} · {row.execution_id.slice(0,12)}
            </option>;
          })}
        </optgroup>}
      </select>
      <p id="workspace-backtest-scope" className="muted">{noResults && !hasResult?`No recorded results are listed for ${selectedInstrument}.`:'Saved runs and research reports for the selected instrument.'}</p>
      {hasResult && <p className="workspace-evidence-status muted" role="status">{researchId?(selectedReport?'Research execution evidence loaded':reportError?'Research evidence unavailable':'Loading research execution evidence…'):
        ready?'Saved-run evidence loaded':error || (!runLoading && !listed)?'Saved-run evidence unavailable':'Loading recorded evidence…'}</p>}
      <button type="button" className="btn outline" onClick={()=>navigate('Research','ResearchHistory')}>Find research execution by ID</button>
    </div>
    <div className="workspace-check-section">
      <h2>Choose a check</h2>
      {checkControls}
      <div className="workspace-check-footer">
        {researchId?(researchCheck && <div className="workspace-selected-check"><strong>{researchCheck[1]}</strong><p>{researchCheck[2]}</p></div>):
          (method && <div className="workspace-selected-check"><strong>{method.name}</strong><p>{method.detail}</p><span className="muted">Scope: {method.context || 'Pending study setup'}</span></div>)}
        <button type="button" className="btn" disabled={!canOpen} onClick={()=>researchId?openWorkspaceCheck(researchCheck[0]):openMethod(method)}>Open selected check</button>
      </div>
    </div>
    </section>
    {reportError && <div className="data-notice" role="alert">{reportError}</div>}
    {researchId && !researchService && <p className="data-notice">Choose Directional research to inspect this execution. Saved-run audit checks use a saved backtest's records.</p>}
    {error && <div className="data-notice" role="alert"><strong>Run evidence could not be loaded</strong><p>{error}</p>Choose another saved run or use Refresh data.</div>}
    {researchId?<section className="card" aria-label="Research execution coverage">
      <div className="card-title">Research-method coverage</div>
      {selectedReport && <div className="table-scroll"><table className="dt"><thead><tr><th>Check / screen</th><th>Availability</th></tr></thead>
        <tbody>{researchChecks.map(([id,label,status])=><tr key={id} className={id===scope.methodId?'workspace-method-selected':''}><td>{label}</td><td>{status}</td></tr>)}</tbody></table></div>}
    </section>:<section className="card workspace-coverage"><div className="card-title">Research-method coverage</div><p className="muted">All designed screen capabilities and pending research methods. Run selection unlocks available screen links; pending experiments open readiness screens with their missing evidence. Some screens inspect instrument-wide or global evidence, as stated in Scope.</p><div className="table-scroll"><table className="dt"><thead><tr><th>Check / screen</th><th>Service</th><th>Availability</th><th>Evidence scope and limits</th><th>Open</th></tr></thead><tbody>{WORKSPACE_METHODS.map(item=>{
      const available=workspaceSavedMethodEnabled(item,ready,savedRun);
      const status=ready && workspaceMethodEnabled(item,ready) && !available?'No recorded engine events':workspaceMethodState(item,ready);
      return <tr key={item.id} className={item.id===scope.methodId?'workspace-method-selected':''}><td>{item.name}</td><td>{item.category}</td><td><span className={`capability-state${item.pending?' pending':available?' available':''}`}>{status}</span></td><td>{item.context && <strong>{item.context}. </strong>}{item.detail}</td><td><button className="btn outline" disabled={!available} aria-label={`Open ${item.name}`} onClick={()=>openMethod(item)}>{item.setupAvailable?'Open validation setup':item.pending?'Pending':item.export?'Export scope':'Open selected run'}</button></td></tr>;
    })}</tbody></table></div></section>}
    {ready && <section className="card table-scroll" style={{marginTop:16}}><div className="card-title">Recorded run comparison</div><label htmlFor="client-comparison">Compare with another {selectedInstrument} run</label><select id="client-comparison" className="select" value={comparison} onChange={event=>setComparison(event.target.value)}><option value="">No comparison</option>{(runs || []).filter(run=>run.run_id!==selectedRun).map(run=><option key={run.run_id} value={run.run_id}>{runOptionLabel(run)}</option>)}</select>{comparisonError && <p role="alert">Comparison unavailable: {comparisonError}. The primary run remains available.</p>}<div className="data-notice">Side-by-side recorded values only. Different datasets, costs, configurations and selection histories can make runs incomparable. This view does not rank strategies or certify an edge.</div><table className="dt"><thead><tr><th>Field</th><th>Selected run</th><th>Comparison run</th></tr></thead><tbody>{comparisonRows.map(([name,a,b])=><tr key={name}><th>{name}</th><td style={{overflowWrap:'anywhere'}}>{a ?? 'Not selected / not recorded'}</td><td style={{overflowWrap:'anywhere'}}>{b ?? 'Not selected / not recorded'}</td></tr>)}</tbody></table></section>}
  </div>;
}
Object.assign(window,{ClientWorkspace,WORKSPACE_METHODS,WORKSPACE_CATEGORIES,workspaceMethodById,workspaceMethodEnabled,workspaceRunReady,workspaceCanNavigate,workspaceMethodDirection,workspaceMethodState});

const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const Babel=require('../../../ui_kits/crt_dashboard/vendor/babel.min.js');
const context={window:{},URLSearchParams};vm.createContext(context);
for(const name of ['shared.jsx','researchRecords.jsx','clientWorkspace.jsx'])vm.runInContext(Babel.transform(fs.readFileSync(path.join(__dirname,'../../../ui_kits/crt_dashboard',name),'utf8'),{presets:['react']}).code,context);
const {WORKSPACE_METHODS:methods,workspaceMethodById:find,workspaceMethodEnabled:enabled,workspaceRunReady:ready,workspaceCanNavigate:navigate,workspaceMethodDirection:direction}=context.window;
assert.equal(new Set(methods.map(method=>method.id)).size,methods.length);
for(const method of methods){
  assert.equal(enabled(method,false),method.page==='Research');
  assert.equal(enabled(method,true),(!method.pending || method.setupAvailable===true) && !!method.page);
  if(method.pending){assert.equal(method.page,'Validation');assert.equal(method.setupAvailable,true);}
  assert.ok(method.question && method.context && method.detail);
}
assert.equal(enabled({id:'unknown',page:'Trades'},true),false);
assert.equal(enabled(find('trace'),'true'),false);
assert.equal(find('unsupported hypothesis'),null);
for(const page of ['Executive','Trades','Backtests','Research','Runtime','Models','System','Intelligence','Replay Lab','Knowledge','Admin']){
  assert.ok(methods.some(method=>!method.pending && method.page===page),`${page} is reachable from the catalogue`);
  assert.equal(navigate(page,false),['Admin','Research'].includes(page));
  assert.equal(navigate(page,true),true);
}
assert.equal(navigate('Admin',false,'Trades'),true);
assert.equal(context.workspaceShortcutEnabled('HistoricalRun'),true);
assert.equal(context.workspaceShortcutEnabled('Research'),true);
assert.equal(navigate('Research',false,'Trades'),true);
assert.equal(navigate('Client Demo',false,'Trades'),true);
assert.equal(navigate('Models',true,'Trades'),false);
assert.equal(navigate('Trades',true,'Trades'),true);
assert.equal(navigate('made up screen',true),false);
assert.equal(navigate('Validation',true),true);
assert.equal(navigate('Validation',false),false);
assert.equal(context.workspaceShortcutEnabled('Client Demo'),true);
assert.equal(context.workspaceShortcutEnabled('Trades'),false);
const runs=[{run_id:'r1'}],result={key:'XAUUSD|r1',value:{ok:true}};
assert.equal(ready(result,'XAUUSD|r1','r1',runs,false),true);
assert.equal(ready(result,'BTCUSDT|r1','r1',runs,false),false);
assert.equal(ready(result,'XAUUSD|r1','r1',runs,true),false);
assert.equal(ready(result,'XAUUSD|r1','r1',[],false),false);
assert.equal(ready({key:result.key,value:{ok:'false'}},result.key,'r1',runs,false),false);
assert.equal(ready(null,result.key,'r1',runs,false),false);
assert.equal(direction(find('research'),'UNASSIGNED'),'LONG');
assert.equal(direction(find('research'),'SHORT'),'SHORT');
assert.equal(direction(find('trace'),'UNASSIGNED'),'UNASSIGNED');
assert.equal(direction(find('performance'),'SHORT'),'');
const saved={kind:'saved_run',id:'nested/results/run_123',instrument:'XAUUSD'};
const savedScope={category:'Runtime audit',methodId:'runtime',direction:'SHORT'};
const savedUrl=new URLSearchParams(context.workspaceResultHref(saved,savedScope,true));
assert.equal(context.readWorkspaceResult(savedUrl).result.id,saved.id);
assert.equal(context.readWorkspaceResult(savedUrl).scope.methodId,'runtime');
assert.equal(context.readWorkspaceResult(savedUrl).scope.direction,'SHORT');
assert.equal(context.readWorkspaceResult(savedUrl).inspect,true);
assert.equal(context.workspaceSavedMethodEnabled(find('runtime'),true,{has_events:true}),true);
assert.equal(context.workspaceSavedMethodEnabled(find('runtime'),true,{has_events:false}),false);
const research={kind:'research_execution',id:'a'.repeat(64),instrument:'BTCUSDT'};
const researchScope={category:'Directional research',methodId:'trace',direction:'SHORT'};
const researchUrl=new URLSearchParams(context.workspaceResultHref(research,researchScope));
assert.equal(context.readWorkspaceResult(researchUrl).result.id,research.id);
assert.equal(context.readWorkspaceResult(researchUrl).scope.methodId,'trace');
assert.equal(context.readWorkspaceResult(researchUrl).inspect,false);
assert.equal(researchUrl.has('direction'),false);
researchUrl.set('result_id','nested/run_123');
assert.equal(context.readWorkspaceResult(researchUrl),null);
const report={execution_id:research.id,selection:{method:'account_backtest',instrument:research.instrument},trades:[],rejections:[]};
const sidebar=context.workspaceResearchSidebar(report,research,researchScope);
assert.deepEqual(Object.keys(sidebar.links),['Trades','TradeTrace','Rejections','SessionAnalysis','TradeChart']);
assert.equal(sidebar.view,null);
for(const link of Object.values(sidebar.links)){
  const route=context.readWorkspaceResult(new URLSearchParams(link.href));
  assert.equal(route.result.id,research.id);
  assert.equal(route.result.instrument,research.instrument);
  assert.equal(route.scope.methodId,link.view);
  assert.equal(route.inspect,true);
}
assert.equal(context.workspaceResearchSidebar(null,research,researchScope),null);
assert.equal(context.workspaceResearchSidebar(report,saved,researchScope),null);
assert.equal(context.workspaceResearchSidebar(report,{...research,id:'b'.repeat(64)},researchScope),null);
assert.equal(context.workspaceResearchSidebar(report,{...research,instrument:'BTCUSD'},researchScope),null);
const scannerSidebar=context.workspaceResearchSidebar({...report,selection:{...report.selection,method:'scanner_results'}},research,researchScope);
assert.deepEqual(Object.keys(scannerSidebar.links),[]);
const zero=context.researchExecutionEvidence(report);
for(const screen of ['trades','trace','refusals','sessions','chart']){
  const check=zero.checks.find(([id])=>id===screen);
  assert.ok(check && check[3]!==false,screen+' should open with empty evidence');
}
assert.equal(zero.chartSourceAvailable,false);
const scanner=context.researchExecutionEvidence({selection:{method:'scanner_results'},trades:[]});
assert.equal(scanner.checks.some(([id])=>id==='chart'),false);
console.log(`Workspace navigation checks passed: ${methods.filter(method=>!method.pending).length} available checks, ${methods.filter(method=>method.pending).length} pending methods; stale/loading/unknown runs and shortcut bypasses refused.`);

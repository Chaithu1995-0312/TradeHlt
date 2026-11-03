const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const Babel=require('../vendor/babel.min.js');
const context={window:{}};vm.createContext(context);
for(const name of ['shared.jsx','clientWorkspace.jsx'])vm.runInContext(Babel.transform(fs.readFileSync(path.join(__dirname,'..',name),'utf8'),{presets:['react']}).code,context);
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
console.log(`Workspace navigation checks passed: ${methods.filter(method=>!method.pending).length} available checks, ${methods.filter(method=>method.pending).length} pending methods; stale/loading/unknown runs and shortcut bypasses refused.`);

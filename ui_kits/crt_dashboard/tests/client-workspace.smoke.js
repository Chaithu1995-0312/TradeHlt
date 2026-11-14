// Read-only Client Workspace journeys; export is a local JSON download.
async (page) => {
  const checks=[],writes=[],errors=[];
  const onRequest=request=>{if(!['GET','HEAD','OPTIONS'].includes(request.method()))writes.push(request.url());};
  const onError=error=>errors.push(error.message);
  const assert=(condition,name)=>{if(!condition)throw new Error(name);checks.push({name,status:'PASS'});};
  const runScopedShortcutsDisabled=()=>page.locator('.sidebar-new button').evaluateAll(elements=>elements.every(element=>['Client Workspace','Trading Playground','Historical Run'].some(label=>element.textContent.includes(label)) || element.disabled));
  page.on('request',onRequest);page.on('pageerror',onError);
  try {
    await page.route('http://localhost:8787/api/**',route=>route.abort());
    const initialRuns=page.waitForResponse(response=>response.url().startsWith('http://127.0.0.1:8787/api/runs?') && response.ok(),{timeout:65000});
    await page.goto('http://127.0.0.1:8787/ui_kits/crt_dashboard/');
    await page.getByLabel('Client question / hypothesis',{exact:true}).waitFor({timeout:15000});
    assert(Array.isArray((await (await initialRuns).json()).runs),'The picker fetches runs from the dashboard origin');
    assert(await page.locator('#client-question').evaluate(element=>element.tagName==='SELECT'),'Client question is constrained to a combobox');
    assert(!await page.getByRole('button',{name:'Open selected check',exact:true}).isEnabled(),'No automatic saved-run admission');
    assert(await runScopedShortcutsDisabled(),'Run-scoped shortcuts are disabled before run selection');
    const historyResponse=page.waitForResponse(response=>response.url().endsWith('/api/research_execution/list'));
    await page.getByRole('button',{name:'Open research run details',exact:true}).click();
    await page.getByRole('heading',{name:'Research run details',exact:true}).waitFor();
    assert(await page.getByLabel('Research timeframe',{exact:true}).isVisible(),'Research history opens without a saved backtest');
    const history=await historyResponse;
    const executions=(await history.json()).executions;
    const h4=executions.find(row=>row.timeframe==='H4' && row.summary);
    if(h4) {
      const timeframe=page.getByLabel('Research timeframe',{exact:true});
      await timeframe.getByRole('option',{name:'H4',exact:true}).waitFor({state:'attached'});
      await timeframe.selectOption('H4');
      const result=page.waitForResponse(response=>response.url().endsWith(`/api/research_execution/result?execution_id=${h4.execution_id}`));
      await page.getByRole('button',{name:'Open result',exact:true}).and(page.locator('button:enabled')).first().click();
      assert((await (await result).json()).report?.execution_id===h4.execution_id,'H4 filter opens the matching recorded result');
      await page.getByRole('button',{name:'Export research result',exact:true}).waitFor();
    }
    await page.getByRole('button',{name:'← Back to Client Workspace',exact:true}).click();
    const instrument=page.getByRole('combobox',{name:'Instrument',exact:true});
    if(await instrument.inputValue()==='XAUUSD') {
      await page.locator('#workspace-run optgroup[label="Saved backtest runs"] option').first().waitFor({state:'attached',timeout:65000});
      checks.push({name:'The saved XAUUSD instrument loads its runs on entry',status:'PASS'});
      await instrument.selectOption('EURUSD');
    }
    await page.route('**/api/runs?instrument=XAUUSD',route=>route.abort(),{times:1});
    await instrument.selectOption('XAUUSD');
    await page.getByText('Saved run list could not be loaded',{exact:true}).waitFor();
    assert(await page.locator('#workspace-run optgroup[label="Saved backtest runs"]').isDisabled(),'A failed saved-run request disables only saved-backtest options');
    await page.getByRole('button',{name:'Retry saved run list',exact:true}).click();
    await page.waitForFunction(()=>{const group=document.querySelector('#workspace-run optgroup[label="Saved backtest runs"]');return group && !group.disabled && group.children.length>0;},{},{timeout:65000});
    checks.push({name:'Retry restores the saved run options',status:'PASS'});
    await page.getByLabel('Saved run to inspect',{exact:true}).selectOption({index:1});
    await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(button=>button.textContent==='Open selected check' && !button.disabled),{},{timeout:20000});
    assert(await page.getByText('Saved-run evidence loaded',{exact:true}).isVisible(),'Explicit run selection loads evidence');
    assert(await runScopedShortcutsDisabled(),'Run-scoped shortcuts remain disabled after run selection');
    assert(await page.locator('.workspace-coverage tbody tr').count()>35,'Coverage lists the designed screens and pending methods');
    assert(await page.getByRole('button',{name:'Open Frozen holdout validation',exact:true}).isEnabled()===true,'Holdout readiness setup is available after run selection; experiment execution remains pending');
    const service=page.getByLabel('Service',{exact:true});
    for(const category of ['Saved-run review','Directional research','Runtime audit','Model audit','System and tools']) {await service.selectOption(category);assert(await page.getByText('Research-method coverage',{exact:true}).isVisible(),`${category} is selectable`);}
    await service.selectOption('Saved-run review');
    await page.getByLabel('Client question / hypothesis',{exact:true}).selectOption('trace');
    await page.getByLabel('Direction',{exact:true}).selectOption('LONG');
    await page.getByRole('button',{name:'Open selected check',exact:true}).click();
    await page.getByRole('button',{name:'← Back to Client Workspace',exact:true}).waitFor({timeout:15000});
    assert(await page.getByRole('tab',{name:'Trade Trace',exact:true}).getAttribute('aria-selected')==='true','Selected supported check opens its exact destination tab');
    await page.getByRole('button',{name:'← Back to Client Workspace',exact:true}).click();
    await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(button=>button.textContent==='Open selected check' && !button.disabled),{},{timeout:20000});
    assert(await page.getByLabel('Client question / hypothesis',{exact:true}).inputValue()==='trace','Back navigation preserves the supported question');
    const comparison=page.getByLabel('Compare with another XAUUSD run',{exact:true});
    if(await comparison.locator('option').count()>1) {await comparison.selectOption({index:1});checks.push({name:'Comparison request can be selected independently of primary admission',status:'PASS'});}
    const downloadPromise=page.waitForEvent('download');await page.getByRole('button',{name:'Export scope and evidence',exact:true}).click();
    const download=await downloadPromise,stream=await download.createReadStream();let raw='';for await(const chunk of stream)raw+=chunk.toString();const report=JSON.parse(raw);
    assert(report.type==='client_scope_and_recorded_evidence' && report.primary?.run_id,'Export identifies the selected run');
    assert(report.selected_check.id==='trace' && report.presenter_question==='What entry, exit and levels were recorded for each trade?','Export uses a predefined supported question');
    assert(report.verdict==='No validated research conclusion attached','Export does not invent a validation verdict');
    await page.setViewportSize({width:390,height:844});
    const boxes=await page.locator('.workspace-selection select').evaluateAll(elements=>elements.map(element=>{const box=element.getBoundingClientRect();return {left:box.left,right:box.right};}));
    assert(boxes.every(box=>box.left>=0 && box.right<=390),'Workspace comboboxes fit at 390px');
    await page.setViewportSize({width:1440,height:1000});
    const research=executions.find(row=>row.request?.instrument==='XAUUSD' &&
      ['account_backtest','holdout'].includes(row.request.method) && row.summary);
    if(research){
      const value=`research:${research.execution_id}`;
      await page.locator('#workspace-run optgroup[label="Research backtest reports"] option')
        .filter({hasText:research.execution_id.slice(0,12)}).waitFor({state:'attached',timeout:35000});
      await page.getByLabel('Saved run to inspect',{exact:true}).selectOption(value);
      await page.getByText('Research execution evidence loaded',{exact:true}).waitFor({timeout:35000});
      assert(await page.getByLabel('Saved run to inspect',{exact:true}).inputValue()===value &&
        !new URL(page.url()).searchParams.has('screen'),'Selecting a research backtest stays in Client Workspace');
      const check=research.summary.statistics?.trades>0?'trace':'overview';
      await page.getByLabel('Client question / hypothesis',{exact:true}).selectOption(check);
      await page.getByRole('button',{name:'Open selected check',exact:true}).click();
      await page.waitForURL(url=>url.searchParams.get('result_id')===research.execution_id &&
        url.searchParams.get('screen')==='inspect' && url.searchParams.get('check')===check);
      await page.getByRole('navigation',{name:'Research execution screens'}).waitFor();
      assert(true,'Open selected check opens the exact research result and screen');
      await page.getByRole('button',{name:'← Back to Client Workspace',exact:true}).click();
      await page.getByText('Research execution evidence loaded',{exact:true}).waitFor({timeout:35000});
      assert(await page.getByLabel('Saved run to inspect',{exact:true}).inputValue()===value &&
        await page.getByLabel('Client question / hypothesis',{exact:true}).inputValue()===check &&
        !new URL(page.url()).searchParams.has('screen'),'Leaving a research screen restores its result and check');
    }
    assert(writes.length===0,'Inspection starts no jobs or registry writes');assert(errors.length===0,'No unhandled browser errors');
    return {checks,writes,errors,scope:'Supported workspace navigation; research validity is not tested here'};
  } finally {await page.unroute('http://localhost:8787/api/**');page.off('request',onRequest);page.off('pageerror',onError);}
}

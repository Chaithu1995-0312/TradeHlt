// Read-only Client Workspace journeys; export is a local JSON download.
async (page) => {
  const checks=[],writes=[],errors=[];
  const onRequest=request=>{if(!['GET','HEAD','OPTIONS'].includes(request.method()))writes.push(request.url());};
  const onError=error=>errors.push(error.message);
  const assert=(condition,name)=>{if(!condition)throw new Error(name);checks.push({name,status:'PASS'});};
  page.on('request',onRequest);page.on('pageerror',onError);
  try {
    await page.goto('http://127.0.0.1:8787/ui_kits/crt_dashboard/');
    await page.getByLabel('Client question / hypothesis',{exact:true}).waitFor({timeout:15000});
    assert(await page.locator('#client-question').evaluate(element=>element.tagName==='SELECT'),'Client question is constrained to a combobox');
    assert(!await page.getByRole('button',{name:'Open selected check',exact:true}).isEnabled(),'No automatic saved-run admission');
    assert(await page.locator('.sidebar-new button').evaluateAll(elements=>elements.every(element=>element.textContent.includes('Client Workspace') || element.disabled)),'Only Client Workspace is enabled in the left menu');
    await page.getByRole('combobox',{name:'Instrument',exact:true}).selectOption('XAUUSD');
    await page.waitForFunction(()=>{const select=document.getElementById('workspace-run');return select && !select.disabled && select.options.length>1;},{},{timeout:20000});
    await page.getByLabel('Saved run to inspect',{exact:true}).selectOption({index:1});
    await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(button=>button.textContent==='Open selected check' && !button.disabled),{},{timeout:20000});
    assert(await page.getByText('Saved-run evidence loaded',{exact:true}).isVisible(),'Explicit run selection loads evidence');
    assert(await page.locator('.sidebar-new button').evaluateAll(elements=>elements.every(element=>element.textContent.includes('Client Workspace') || element.disabled)),'Menu shortcuts remain disabled after run selection');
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
    assert(writes.length===0,'Inspection starts no jobs or registry writes');assert(errors.length===0,'No unhandled browser errors');
    return {checks,writes,errors,scope:'Supported workspace navigation; research validity is not tested here'};
  } finally {page.off('request',onRequest);page.off('pageerror',onError);}
}

async (page) => {
  const passed=[];
  const check=(ok,label)=>{if(!ok)throw Error(label);passed.push(label);};
  const color=expected=>page.waitForFunction(x=>document.documentElement.style.getPropertyValue('--action-primary')===x,expected);
  const open=()=>page.getByRole('button',{name:'Appearance',exact:true}).click();
  const button=name=>page.getByRole('button',{name,exact:true});
  await page.goto('http://127.0.0.1:8787/ui_kits/crt_dashboard/');
  const original=await page.evaluate(()=>localStorage.getItem('tradelatest.appearance.v1'));
  try {
    await page.evaluate(()=>localStorage.removeItem('tradelatest.appearance.v1')); await page.reload();
    await open(); await page.getByLabel('Palette',{exact:true}).selectOption('cyan'); await color('#22D3EE');
    check(await page.evaluate(()=>localStorage.getItem('tradelatest.appearance.v1'))===null,'preview does not persist');
    await button('Cancel').click(); await color('#22D3EE'); passed.push('cancel restores legacy default');
    check(await page.evaluate(()=>!document.documentElement.hasAttribute('data-appearance')),'legacy keeps original kit styles');
    await open(); await page.getByRole('textbox',{name:'Action accent hex',exact:true}).fill('#abcdef'); await color('#ABCDEF');
    passed.push('custom hex live preview');
    await page.getByRole('textbox',{name:'Primary text hex',exact:true}).fill('#zzz');
    check(await button('Apply').isDisabled(),'invalid hex blocks Apply');
    await page.getByRole('textbox',{name:'Primary text hex',exact:true}).fill('#171B21');
    check((await page.locator('.appearance-contrast').innerText()).includes('Needs attention'),'contrast feedback detects unreadable text');
    await page.getByLabel('Palette',{exact:true}).selectOption('blue'); await button('Apply').click(); await page.reload(); await color('#0055FF');
    passed.push('applied theme survives reload');
    await open(); await page.getByLabel('Palette',{exact:true}).selectOption('light');
    const lightNames={'Page background':'Cloud white','Card background':'White','Action accent':'Ocean blue','Primary text':'Charcoal','Muted text':'Slate gray'};
    for(const [field,name] of Object.entries(lightNames)) {
      check(await page.getByRole('combobox',{name:field+' color',exact:true}).evaluate(el=>el.selectedOptions[0].textContent)===name,field+' displays its color name');
    }
    await page.getByRole('combobox',{name:'Page background color',exact:true}).selectOption({label:'Navy blue'});
    check(await page.getByRole('textbox',{name:'Page background hex',exact:true}).inputValue()==='#131D31','named choice updates hex input');
    check(await page.evaluate(()=>document.documentElement.style.getPropertyValue('--surface-canvas'))==='#131D31','named choice updates page preview');
    await page.getByRole('textbox',{name:'Page background hex',exact:true}).fill('#abcdef');
    check(await page.getByRole('combobox',{name:'Page background color',exact:true}).inputValue()==='custom','unnamed hex selects Custom color');
    await page.getByRole('textbox',{name:'Page background hex',exact:true}).fill('#ffffff');
    check(await page.getByRole('combobox',{name:'Page background color',exact:true}).evaluate(el=>el.selectedOptions[0].textContent)==='White','known hex selects its name');
    await page.getByLabel('Action accent picker',{exact:true}).fill('#22d3ee');
    check(await page.getByRole('combobox',{name:'Action accent color',exact:true}).evaluate(el=>el.selectedOptions[0].textContent)==='Cyan','picker synchronizes named choice');
    await button('Apply').click(); await page.reload(); await open();
    check(await page.getByRole('combobox',{name:'Page background color',exact:true}).evaluate(el=>el.selectedOptions[0].textContent)==='White','saved color name survives reload');
    await page.getByLabel('Palette',{exact:true}).selectOption('blue'); await button('Apply').click();
    await open(); await page.getByLabel('Palette',{exact:true}).selectOption('cyan'); await page.keyboard.press('Escape'); await color('#0055FF');
    passed.push('Escape discards preview');
    await open(); await button('Reset to Default').click(); await color('#22D3EE');
    check(await page.getByLabel('Palette',{exact:true}).inputValue()==='legacy','reset selects Legacy');
    await button('Cancel').click(); await color('#0055FF');
    passed.push('cancel reset preserves saved theme');
    await page.setViewportSize({width:390,height:844}); await open();
    const bounds=await page.getByRole('dialog').boundingBox();
    check(bounds.x>=0 && bounds.x+bounds.width<=390,'appearance fits 390px viewport');
    check(await page.getByRole('dialog').evaluate(el=>el.scrollWidth<=el.clientWidth),'dialog has no horizontal overflow');
    await button('Cancel').click();
    for(const kit of ['control_plane','run_trace','live_monitor']) {
      await page.goto('http://127.0.0.1:8787/ui_kits/'+kit+'/'); await color('#0055FF');
      check(await button('Appearance').count()===1,kit+' loads one Appearance control with saved theme');
    }
    await page.goto('http://127.0.0.1:8787/ui_kits/run_trace/');
    await page.locator('#theme').click();
    check(await page.evaluate(()=>document.documentElement.style.getPropertyValue('--appearance-mode'))==='light','Run Trace light toggle remains functional');
    await page.locator('#theme').click();
    check(await page.evaluate(()=>document.documentElement.style.getPropertyValue('--appearance-mode'))==='dark','Run Trace dark toggle remains functional');
    await page.evaluate(()=>localStorage.removeItem('tradelatest.appearance.v1'));
    for(const [kit,canvas] of [['control_plane','#0F1724'],['live_monitor','#0A1020'],['crt_dashboard','#0A1020']]) {
      await page.goto('http://127.0.0.1:8787/ui_kits/'+kit+'/');
      check(await page.evaluate(()=>document.documentElement.style.getPropertyValue('--surface-canvas'))===canvas,kit+' defaults to its legacy canvas');
      check(await page.evaluate(()=>!document.documentElement.hasAttribute('data-appearance')),kit+' keeps native theme variables');
    }
    check(await page.evaluate(()=>getComputedStyle(document.documentElement).getPropertyValue('--title').trim())==='#a78bfa','legacy dashboard keeps purple headings');
    return passed;
  } finally {
    await page.evaluate(value=>{if(value===null)localStorage.removeItem('tradelatest.appearance.v1');else localStorage.setItem('tradelatest.appearance.v1',value);},original);
    await page.setViewportSize({width:1280,height:900});
    await page.goto('http://127.0.0.1:8787/ui_kits/crt_dashboard/');
  }
}

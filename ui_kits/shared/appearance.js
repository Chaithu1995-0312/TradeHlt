/* Browser-local themes; no backend requests. Also exports pure helpers for Node tests. */
(function (root) {
  'use strict';
  const KEY = 'tradelatest.appearance.v1';
  const presets = {
    legacy: {name:'Legacy (original)', canvas:'#0A1020', card:'#0E1626', accent:'#22D3EE', text:'#E6EDF7', muted:'#7F8DA6'},
    slate: {name:'Infra Slate', canvas:'#0F1216', card:'#171B21', accent:'#5E6AD2', text:'#F8FAFC', muted:'#A8B3C4'},
    blue: {name:'Developer Blue', canvas:'#0B0B0D', card:'#151922', accent:'#0055FF', text:'#FFFFFF', muted:'#94A3B8'},
    cyan: {name:'Technical Cyan', canvas:'#0A1020', card:'#131D31', accent:'#22D3EE', text:'#E6EDF7', muted:'#A3B0C6'},
    light: {name:'Light', canvas:'#F6F7F9', card:'#FFFFFF', accent:'#2F6FDE', text:'#1B1F24', muted:'#5D6672'}
  };
  const fields = {canvas:'Page background',card:'Card background',accent:'Action accent',text:'Primary text',muted:'Muted text'};
  const advanced = {success:'System success',warning:'System warning',error:'System error',profit:'Trading profit',loss:'Trading loss'};
  const namedColors = [
    ['Cloud white','#F6F7F9'], ['White','#FFFFFF'], ['Soft white','#F8FAFC'],
    ['Ice gray','#E6EDF7'], ['Cool gray','#94A3B8'], ['Silver gray','#A8B3C4'],
    ['Blue gray','#A3B0C6'], ['Slate gray','#5D6672'], ['Charcoal','#1B1F24'],
    ['Slate black','#0F1216'], ['Graphite','#171B21'], ['Midnight black','#0B0B0D'],
    ['Deep slate','#151922'], ['Midnight navy','#0A1020'], ['Navy blue','#131D31'],
    ['Ocean blue','#2F6FDE'], ['Electric blue','#0055FF'], ['Lavender blue','#5E6AD2'],
    ['Cyan','#22D3EE'], ['Green','#22C55E'], ['Yellow','#FACC15'], ['Red','#EF4444']
  ];
  const colorChoice = value => namedColors.some(([,color])=>color===value.toUpperCase()) ? value.toUpperCase() : 'custom';
  const hex = value => typeof value === 'string' && /^#[\da-f]{6}$/i.test(value);
  let legacyTheme=null;
  const defaults = () => ({preset:'legacy', ...presets.legacy, ...legacyTheme, success:'#22C55E', warning:'#FACC15', error:'#EF4444', profit:'#22C55E', loss:'#EF4444'});
  function normalize(value) {
    const result = defaults();
    if (!value || typeof value !== 'object' || Array.isArray(value)) return result;
    if(value.preset==='legacy') return result;
    result.preset = Object.hasOwn(presets, value.preset) ? value.preset : 'custom';
    for (const key of [...Object.keys(fields), ...Object.keys(advanced)]) if (hex(value[key])) result[key] = value[key].toUpperCase();
    return result;
  }
  function luminance(color) {
    return [1,3,5].map(i => parseInt(color.slice(i,i+2),16)/255)
      .map(v => v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4)
      .reduce((sum,v,i) => sum+v*[.2126,.7152,.0722][i],0);
  }
  function contrast(a,b) { const x=luminance(a), y=luminance(b); return (Math.max(x,y)+.05)/(Math.min(x,y)+.05); }
  function onAccent(t) { return contrast('#FFFFFF',t.accent) >= contrast('#111827',t.accent) ? '#FFFFFF' : '#111827'; }
  function contrastChecks(t) {
    return [
      ...['canvas','card'].flatMap(bg => ['text','muted'].map(fg => ({name:`${fields[fg]} / ${fields[bg]}`,ratio:contrast(t[fg],t[bg]),minimum:4.5}))),
      {name:'Button label / accent',ratio:contrast(onAccent(t),t.accent),minimum:4.5},
      {name:'Action indicator / card',ratio:contrast(t.accent,t.card),minimum:3}
    ];
  }
  const api = {presets,defaults,normalize,contrast,contrastChecks,onAccent,hex,KEY};
  if (typeof module === 'object' && module.exports) module.exports=api;
  if (!root.document) return;
  if(root.UiAppearance) return;
  root.UiAppearance=api;
  const doc=root.document;
  const nativeStyle=root.getComputedStyle(doc.documentElement);
  const nativeColor=(key,fallback)=>{
    const value=nativeStyle.getPropertyValue(key).trim() || fallback;
    return value.replace(/^#([\da-f])([\da-f])([\da-f])$/i,'#$1$1$2$2$3$3').toUpperCase();
  };
  const kit=root.location.pathname.split('/').find(value=>['control_plane','crt_dashboard','live_monitor','run_trace','research_navigator'].includes(value));
  const controlPlane=kit==='control_plane';
  const navigator=!!doc.querySelector('body[data-kit="research-navigator"]');
  legacyTheme={
    canvas:nativeColor('--bg',navigator?'#F6F5F2':controlPlane?'#0F1724':'#0A1020'),
    card:nativeColor('--panel',navigator?'#FFFFFF':controlPlane?'#122033':'#121A2B'),
    accent:nativeColor('--accent',navigator?'#1F4E79':controlPlane?'#0EA5A3':'#22D3EE'),
    text:nativeColor('--text',nativeColor('--ink',navigator?'#1C1C1C':controlPlane?'#E6EDF7':'#E8EEF7')),
    muted:nativeColor('--muted',navigator?'#555555':controlPlane?'#9FB0C8':'#9FB0C7')
  };
  let saved, draft, dialog, launcher, message, sync, pending=null;
  let storageError='';
  try { saved=normalize(JSON.parse(root.localStorage.getItem(KEY))); }
  catch (_) { saved=defaults(); }
  function tokens(t) {
    const light=luminance(t.canvas)>.4;
    return {
      '--surface-canvas':t.canvas, '--surface-card':t.card, '--surface-raised':t.card,
      '--surface-selected':light?'#E8F0FE':'#28304A', '--text-primary':t.text, '--text-muted':t.muted,
      '--action-primary':t.accent, '--action-on-primary':onAccent(t), '--action-link':t.accent,
      '--border-subtle':light?'#DDE1E6':'#303947', '--border-control':light?'#697586':'#8090A8',
      '--focus-ring':light?'#0055FF':'#67E8F9', '--appearance-mode':light?'light':'dark',
      '--status-success':t.success, '--status-warning':t.warning, '--status-error':t.error,
      '--trade-profit':t.profit, '--trade-loss':t.loss,
      '--ok':t.success, '--ok-2':t.success, '--warn':t.warning, '--bad':t.error, '--bad-2':t.error,
      '--good':t.success
    };
  }
  function apply(t) {
    const el=doc.documentElement;
    for(const key of Object.keys(tokens(t))) el.style.removeProperty(key);
    if(t.preset==='legacy') {
      delete el.dataset.appearance;
      for(const [key,value] of Object.entries(legacyTokens)) el.style.setProperty(key,value);
    } else {
      el.dataset.appearance=t.preset;
      for (const [key,value] of Object.entries(tokens(t))) el.style.setProperty(key,value);
    }
    root.dispatchEvent(new CustomEvent('appearancechange',{detail:{...t}}));
  }
  api.color = token => root.getComputedStyle(doc.documentElement).getPropertyValue(token).trim();
  api.current = () => ({...(dialog && dialog.open ? draft : saved)});
  function persist(t) {
    try { root.localStorage.setItem(KEY,JSON.stringify(t)); storageError=''; return true; }
    catch (_) { storageError='Your browser could not save these colors. They are applied for this visit only.'; return false; }
  }
  api.toggleMode = () => {
    if (dialog && dialog.open) dialog.close();
    const next=luminance(saved.canvas)>.4?'slate':'light';
    saved={...defaults(),...presets[next],preset:next};
    persist(saved); apply(saved);
    if (launcher) launcher.title=storageError || 'Change interface colors';
  };
  const legacyTokens=tokens(defaults());
  for(const key of ['--ok','--ok-2','--warn','--bad','--bad-2','--good']) delete legacyTokens[key];
  legacyTokens['--surface-raised']=nativeColor('--panel-2',legacyTheme.card);
  legacyTokens['--surface-selected']=nativeColor('--panel-3',nativeColor('--sel',legacyTheme.card));
  legacyTokens['--border-subtle']=nativeColor('--line',navigator?'#D5D2CB':'#23364E');
  legacyTokens['--border-control']=nativeColor('--line-2',legacyTokens['--border-subtle']);
  legacyTokens['--action-link']=nativeColor('--accent-2',legacyTheme.accent);
  apply(saved);
  root.addEventListener('storage', event => {
    if (event.key!==KEY && event.key!==null) return;
    try { saved=normalize(event.key===null?null:JSON.parse(event.newValue)); } catch (_) { saved=defaults(); }
    if (dialog && dialog.open) { pending=saved; message.textContent='Colors changed in another tab. Cancel to use them, or Apply to keep this preview.'; }
    else apply(saved);
  });
  function mount() {
    if (doc.getElementById('appearance-launcher')) return;
    launcher=doc.createElement('button');
    launcher.id='appearance-launcher'; launcher.type='button'; launcher.textContent='Appearance';
    launcher.setAttribute('aria-haspopup','dialog'); launcher.setAttribute('aria-controls','appearance-dialog');
    dialog=doc.createElement('dialog'); dialog.id='appearance-dialog'; dialog.setAttribute('aria-labelledby','appearance-title');
    dialog.innerHTML=`<h2 id="appearance-title">Appearance</h2>
      <p>Choose a palette or your own colors. Preview changes here and across this page, then Apply to save them in this browser.</p>
      <label for="appearance-preset">Palette</label><select id="appearance-preset">${Object.entries(presets).map(([key,t])=>`<option value="${key}">${t.name}</option>`).join('')}<option value="custom">Custom</option></select>
      <div class="appearance-fields" data-fields></div>
      <details><summary>Advanced semantic colors</summary><p>These colors carry meaning. Keep the visible status labels and chart legends.</p><div class="appearance-fields" data-advanced></div></details>
      <div class="appearance-preview" aria-label="Theme preview"><div class="appearance-card"><strong>Example workspace</strong><div class="appearance-muted">Supporting text and recorded evidence</div><button type="button" tabindex="-1">Primary action</button><table><tr><th>Example run</th><th>Status</th></tr><tr><td>Sample only</td><td>Pending</td></tr></table><svg viewBox="0 0 400 50" aria-label="Example chart"><path d="M0 45H400 M0 25H400" stroke="var(--border-subtle)"/><path d="M0 40L80 28L160 35L240 12L320 24L400 5" fill="none" stroke="var(--action-primary)" stroke-width="3"/></svg></div></div>
      <div class="appearance-contrast" aria-live="polite"></div><div id="appearance-message" role="status"></div>
      <div class="appearance-actions"><button type="button" data-reset>Reset to Default</button><button type="button" data-cancel>Cancel</button><button type="button" data-apply>Apply</button></div>`;
    doc.body.append(launcher,dialog);
    message=dialog.querySelector('#appearance-message');
    const preset=dialog.querySelector('select');
    const inputs={};
    function renderFields(group,target) {
      for (const [key,label] of Object.entries(group)) {
        const wrap=doc.createElement('div');
        wrap.innerHTML=`<label for="appearance-${key}-choice">${label}</label><select id="appearance-${key}-choice" aria-label="${label} color">${namedColors.map(([name,color])=>`<option value="${color}">${name}</option>`).join('')}<option value="custom">Custom color…</option></select><div class="appearance-inputs"><input type="color" aria-label="${label} picker"><input id="appearance-${key}" type="text" spellcheck="false" maxlength="7" aria-label="${label} hex" placeholder="#RRGGBB"></div>`;
        const picker=wrap.querySelector('[type=color]'), text=wrap.querySelector('[type=text]');
        const choice=wrap.querySelector('select');
        inputs[key]={picker,text,choice};
        function change(value,source) {
          if (hex(value)) {
            draft[key]=value.toUpperCase(); draft.preset='custom'; preset.value='custom';
            picker.value=draft[key]; if(source!==text) text.value=draft[key];
            choice.value=colorChoice(draft[key]);
            text.setAttribute('aria-invalid','false'); apply(draft);
          } else { text.setAttribute('aria-invalid','true'); choice.value='custom'; }
          updateFeedback();
        }
        picker.addEventListener('input',()=>change(picker.value,picker));
        text.addEventListener('input',()=>change(text.value,text));
        choice.addEventListener('change',()=>{if(choice.value==='custom') {text.focus();text.select();} else change(choice.value,choice);});
        target.append(wrap);
      }
    }
    renderFields(fields,dialog.querySelector('[data-fields]'));
    renderFields(advanced,dialog.querySelector('[data-advanced]'));
    function updateFeedback() {
      const invalid=Object.values(inputs).some(({text})=>!hex(text.value));
      const checks=contrastChecks(draft);
      dialog.querySelector('.appearance-contrast').textContent=checks.map(c=>`${c.ratio>=c.minimum?'Pass':'Needs attention'}: ${c.name} ${c.ratio.toFixed(2)}:1 (target ${c.minimum}:1)`).join('\n');
      const advancedFailures=Object.entries(advanced).filter(([key])=>contrast(draft[key],draft.card)<4.5);
      if (advancedFailures.length) dialog.querySelector('.appearance-contrast').textContent+='\nNeeds attention: '+advancedFailures.map(([,label])=>label).join(', ')+' on cards. Use labels and verify their rendered contrast.';
      message.textContent=invalid?'Enter a full six-digit hex color, for example #0055FF.':checks.some(c=>c.ratio<c.minimum)?'Some color pairs need more contrast. Adjust them before relying on this theme.':pending?'Colors changed in another tab. Cancel to use them, or Apply to keep this preview.':'';
      dialog.querySelector('[data-apply]').disabled=invalid;
    }
    sync=()=>{
      preset.value=draft.preset;
      for(const [key,{picker,text,choice}] of Object.entries(inputs)) { picker.value=draft[key]; text.value=draft[key]; choice.value=colorChoice(draft[key]); text.setAttribute('aria-invalid','false'); }
      apply(draft); updateFeedback();
    };
    launcher.addEventListener('click',()=>{ draft={...saved}; pending=null; dialog.showModal(); sync(); preset.focus(); });
    preset.addEventListener('change',()=>{if(presets[preset.value]) { draft=preset.value==='legacy'?defaults():{...draft,...presets[preset.value],preset:preset.value}; sync(); }});
    dialog.querySelector('[data-reset]').addEventListener('click',()=>{draft=defaults();sync();});
    dialog.querySelector('[data-cancel]').addEventListener('click',()=>dialog.close());
    dialog.querySelector('[data-apply]').addEventListener('click',()=>{
      if(Object.values(inputs).some(({text})=>!hex(text.value))) return;
      saved={...draft}; pending=null; const stored=persist(saved); apply(saved);
      if(stored) dialog.close(); else message.textContent=storageError;
    });
    dialog.addEventListener('close',()=>{if(pending){saved=pending;pending=null;}apply(saved);launcher.focus();});
  }
  if(doc.readyState==='loading') doc.addEventListener('DOMContentLoaded',mount,{once:true}); else mount();
})(typeof window==='undefined'?globalThis:window);

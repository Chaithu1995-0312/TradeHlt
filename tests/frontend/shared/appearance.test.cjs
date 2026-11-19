const {test}=require('node:test');
const assert=require('node:assert/strict');
const theme=require('../../../ui_kits/shared/appearance.js');
test('contrast matches reference values',()=>{
  assert.equal(theme.contrast('#000000','#FFFFFF'),21);
  assert.equal(theme.contrast('#ABCDEF','#ABCDEF'),1);
});
test('default and stored legacy preferences use the original palette',()=>{
  assert.equal(theme.defaults().preset,'legacy');
  assert.equal(theme.defaults().canvas,'#0A1020');
  assert.deepEqual(theme.normalize({preset:'legacy',canvas:'#FFFFFF'}),theme.defaults());
});
test('stored preferences accept only six-digit colors and known keys',()=>{
  const t=theme.normalize({preset:'blue',canvas:'url(javascript:bad)',accent:'#abcdef',text:'#fff',unknown:'bad'});
  assert.equal(t.canvas,theme.defaults().canvas);
  assert.equal(t.accent,'#ABCDEF');
  assert.equal(t.text,theme.defaults().text);
  assert.equal(t.unknown,undefined);
  assert.deepEqual(theme.normalize(null),theme.defaults());
  assert.deepEqual(theme.normalize([]),theme.defaults());
});
test('presets meet normal text targets and choose readable button labels',()=>{
  for(const preset of Object.values(theme.presets)) {
    for(const c of theme.contrastChecks({...theme.defaults(),...preset})) assert.ok(c.ratio>=c.minimum,`${preset.name}: ${c.name}: ${c.ratio}`);
  }
});
test('unreadable custom colors produce failing feedback',()=>{
  assert.ok(theme.contrastChecks({...theme.defaults(),text:'#171B21'}).some(c=>c.ratio<c.minimum));
});

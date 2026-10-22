"""Run-selector UI identity and stale-view isolation; no trading calculations."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("btc_renderer", ROOT/"tools/btc_chart/render_btc.py")
renderer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(renderer)
NODE = Path("C:/Users/Hi/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe")


def payload(page):
    return json.loads(re.search(r'<script type="application/json" id="available-runs">(.*?)</script>',page,re.S).group(1))


def test_snapshot_without_engine_id_is_explicit_and_embedded():
    page = renderer.selector_document("<header>original</header><p>snapshot</p>",
        dict(generated_utc="fixture", raw_first="start",raw_last="end"),studies=[])
    records = payload(page)
    assert len(records)==1 and records[0]["id"].startswith("snapshot:")
    assert "snapshot" in records[0]["document"] and 'id="run-select"' in page
    assert "fetch(" not in page


def test_embedded_html_cannot_close_parent_json_script():
    page = renderer.selector_document('<script>window.example="</script>";</script>',
        dict(generated_utc="fixture",raw_first="start",raw_last="end"),studies=[])
    records=payload(page)
    assert 'window.example=' in records[0]["document"]
    raw=re.search(r'id="available-runs">(.*?)</script>',page,re.S).group(1)
    assert "<script" not in raw


def test_generated_files_match_and_contain_actual_run_ids():
    page=(ROOT/"BTCUSD Bar Features.html").read_text(encoding="utf-8")
    assert page == (ROOT/"tools/btc_chart/btc_bar_features.html").read_text(encoding="utf-8")
    records=payload(page)
    assert len(records)>=3 and records[0]["symbol"]=="BTCUSD"
    for run in records[1:]:
        assert run["symbol"]=="BTCUSDT" and run["id"].startswith("run_")
        data=json.loads(re.search(r'id="recorded-run">(.*?)</script>',run["document"],re.S).group(1))
        manifest=json.loads(Path(data["manifest"]).read_text())
        assert run["id"]==data["id"]==manifest["run_id"]
        assert data["corpus_sha256"]==manifest["corpus"]["ssot"]["corpus_sha256"]
        assert len(data["bars"])==366
        assert 'id="otog"' not in run["document"]
        assert "No trade opened" in run["document"]


@pytest.mark.skipif(not NODE.exists(),reason="Bundled Node runtime unavailable")
def test_browser_selector_switches_complete_view_and_restores_selected_id():
    page=(ROOT/"BTCUSD Bar Features.html").read_text(encoding="utf-8")
    records=payload(page)
    program=re.findall(r'<script>(.*?)</script>',page,re.S)[-1]
    harness=r"""
const vm=require('node:vm'),assert=require('node:assert/strict');
const input=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
function boot(saved,hash=''){
 const elements={},listeners={};
 for(const id of ['available-runs','run-select','run-view','instrument','run-subtitle','run-status']){
  elements[id]={textContent:'',value:'',style:{},children:[],handlers:{},append(x){this.children.push(x)},
   addEventListener(k,fn){this.handlers[k]=fn}};
 }
 elements['available-runs'].textContent=JSON.stringify(input.records);
 elements['run-view'].contentWindow={};
 const storage={btc_selected_run:saved};
 const scope={document:{title:'',getElementById:id=>elements[id],createElement:()=>({})},
  URLSearchParams,location:{hash},localStorage:{getItem:k=>storage[k],setItem:(k,v)=>storage[k]=v},
  history:{replaceState(){}},addEventListener:(k,fn)=>listeners[k]=fn,console};
 vm.createContext(scope);vm.runInContext(input.program,scope);
 return {elements,listeners,scope,storage};
}
const env=boot(null),first=input.records[0],last=input.records.at(-1),frame=env.elements['run-view'];
assert.equal(frame.srcdoc,first.document);
for(const run of input.records){
 env.elements['run-select'].value=run.id;env.elements['run-select'].handlers.change();
 assert.equal(frame.srcdoc,run.document);
 assert.equal(env.elements.instrument.textContent,run.symbol);
 assert.equal(env.elements['run-subtitle'].textContent,run.subtitle);
 assert.equal(env.storage.btc_selected_run,run.id);
}
assert.equal(boot(last.id).elements['run-view'].srcdoc,last.document);
assert.equal(boot(null,'#run='+encodeURIComponent(last.id)).elements['run-view'].srcdoc,last.document);
env.listeners.message({source:frame.contentWindow,data:{type:'btc-run-height',run:first.id,height:4567}});
assert.equal(frame.style.height,'1000px');
env.listeners.message({source:frame.contentWindow,data:{type:'btc-run-height',run:last.id,height:4567}});
assert.equal(frame.style.height,'4597px');
console.log('Run switching, full-view replacement, selected ID persistence, URL selection and stale resize rejection passed.');
"""
    result=subprocess.run([str(NODE),"-e",harness],input=json.dumps(dict(records=records,program=program)),
        capture_output=True,text=True,encoding="utf-8")
    assert result.returncode==0,result.stderr


def test_recorded_view_keeps_features_and_rejection_prices_verbatim():
    page=(ROOT/"BTCUSD Bar Features.html").read_text(encoding="utf-8")
    run=payload(page)[-1]
    data=json.loads(re.search(r'id="recorded-run">(.*?)</script>',run["document"],re.S).group(1))
    manifest=json.loads(Path(data["manifest"]).read_text())
    expected=[json.loads(x) for x in Path(manifest["artifacts"]["events"]).read_text().splitlines()]
    assert data["events"]==expected
    assert data["trades"]==[]
    assert data["bars"][0]["values"].keys()==data["bars"][-1]["values"].keys()


def test_h4_overlays_are_run_scoped_and_have_close_time_provenance():
    from datetime import datetime, timedelta
    records = payload((ROOT/"BTCUSD Bar Features.html").read_text(encoding="utf-8"))
    runs = [json.loads(re.search(r'id="recorded-run">(.*?)</script>',r["document"],re.S).group(1))
            for r in records[1:]]
    for run in runs:
        provenance = run["overlay_provenance"]
        assert provenance["h4_ohlc_matches"] == len(run["bars"]) == 366
        assert provenance["amd_m15_rows"] == 7776
        assert provenance["amd_asia_end_utc"] == 9
        assert "M15" in provenance["amd_basis"]
        assert "FM-124" in provenance["rejection_blocks"]
        for row in run["bars"]:
            assert datetime.fromisoformat(row["observed_at"]) == (
                datetime.fromisoformat(row["timestamp"])+timedelta(hours=4))
            for key,name in [("ob","order_block"),("fvg","fvg"),("brk","breaker"),
                             ("mit","mitigation_block"),("rb_bull","rejection_bull"),("rb_bear","rejection_bear")]:
                assert bool(row["values"][name+"_present"]) == (row["zones"][key] is not None)
    assert [b["zones"] for b in runs[0]["bars"]] == [b["zones"] for b in runs[1]["bars"]]
    assert [b["amd"] for b in runs[0]["bars"]] == [b["amd"] for b in runs[1]["bars"]]


@pytest.mark.skipif(not NODE.exists(), reason="Bundled Node runtime unavailable")
def test_actual_h4_view_renders_and_toggles_state_and_zone_overlays():
    records=payload((ROOT/"BTCUSD Bar Features.html").read_text(encoding="utf-8"))
    harness=r"""
const vm=require('node:vm'),assert=require('node:assert/strict');
const input=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
for(const run of input.runs){
 const elements={},queue=[],draws=[],charts=[],texts=[],dashes=[];
 const drawing={save(){},restore(){},beginPath(){},rect(){},clip(){},scale(){},moveTo(){},lineTo(){},stroke(){},strokeText(){},arc(){},fill(){},setLineDash(a){dashes.push([...a]);},fillText(t){texts.push(t);},
  fillRect(...args){draws.push({color:this.fillStyle,alpha:this.globalAlpha,args});}};
 const ids=['recorded-run','facts','feature-select','feature-value','decisions','trade-note','trades','provenance',
  'bar-readout','labels','selected-feature-head','bars','price','feature-chart','chart-note','amd-legend',
  'zone-controls','amd-show','zones-all','zone-scope','zone-readout','price-wrap','overlay',
  'trade-focus','guide-note','trades-show','rejected-show','formation-show','formation-detail',
  'setup-show','setup-focus','setup-detail','hyp-show','hyp-side','hyp-focus','hyp-at-bar','hyp-detail','amd-analysis','hyp-amd','hyp-cohort','hyp-cohort-note',
  ...['ob','fvg','brk','mit','rb_bear','rb_bull'].map(k=>'zone-'+k)];
 for(const id of ids)elements[id]={id,innerHTML:'',textContent:'',value:'',checked:true,style:{},clientWidth:1240,clientHeight:440,
  handlers:{},addEventListener(k,fn){this.handlers[k]=fn;},getContext(){return drawing;}};
 elements['recorded-run'].textContent=JSON.stringify(run.data);
 elements['zone-scope'].value='history';
 const times=run.data.bars.map(b=>Date.parse(b.timestamp)/1000);
 function chart(){
  const scale={width:()=>1200,timeToCoordinate:t=>times.indexOf(t)*3,fitContent(){},setVisibleLogicalRange(range){this.range=range;},
   subscribeVisibleLogicalRangeChange(fn){this.change=fn;}};
  const c={scale,series:[],timeScale:()=>scale,priceScale:()=>({applyOptions(){}}),
   subscribeCrosshairMove(fn){this.crosshair=fn;},
   addCandlestickSeries(){const s={setData(d){this.data=d;},setMarkers(d){this.markers=d;},priceToCoordinate:v=>v/1000};this.series.push(s);return s;},
   addHistogramSeries(){return {setData(){}};},addLineSeries(){return {setData(d){this.data=d;}};}};
  charts.push(c);return c;
 }
 const scope={document:{getElementById:id=>{assert.ok(elements[id],id);return elements[id];}},
  window:{devicePixelRatio:1},requestAnimationFrame:fn=>queue.push(fn),ResizeObserver:class{observe(){}},
  LightweightCharts:{createChart:chart},console};
 vm.createContext(scope);vm.runInContext(run.program,scope);
 const flush=()=>{while(queue.length)queue.shift()();};flush();
 assert.equal(charts[0].series[0].data.length,366);
 assert.ok(draws.some(d=>d.alpha===.12),'AMD shading drawn');
 assert.ok(draws.some(d=>d.alpha===.13),'Zone shading drawn');
 assert.ok(elements['zone-readout'].textContent.includes('known at'));
 if(run.data.events.some(e=>e.event==='TRADE_BUILD_REJECTED')){
 assert.ok(texts.includes('R1 Rejected Entry 76780.01'));
 assert.ok(texts.includes('R1 Rejected SL 77286.37443'));
 for(const text of ['R1.1 Range','R1.2 Sweep','R1.3 Displacement','R1.4 Expansion','R1.5 Retest','R1.6 Rejected','R1 SL anchor: Displacement low 77481.98'])assert.ok(texts.includes(text),text);
 assert.ok(elements['formation-detail'].innerHTML.includes('978.02786'),'Recorded live ATR in formation details');
 texts.length=0;elements['formation-show'].checked=false;elements['formation-show'].handlers.change();flush();
 assert.ok(!texts.includes('R1.3 Displacement'),'Formation switch hides formation');
 assert.ok(texts.includes('R1 Rejected SL 77286.37443'),'Price guides remain independent');
 elements['formation-show'].checked=true;
 assert.ok(!texts.some(t=>t.startsWith('R1 ')&&t.includes('TP')),'No target invented for rejection');
 assert.ok(dashes.some(d=>JSON.stringify(d)==='[2,4]'),'Dotted price guides drawn');
 if(run.data.test_only){
  for(const text of ['T1 Entry 100000','T1 SL 98000','T1 TP1 102000','T1 TP2 104000'])assert.ok(texts.includes(text),text);
 }
 texts.length=0;elements['rejected-show'].checked=false;elements['rejected-show'].handlers.change();flush();
 assert.ok(!texts.some(t=>t.startsWith('R1 ')),'Rejected guides hide independently');
 elements['rejected-show'].checked=true;
 elements['trade-focus'].value='R1';elements['trade-focus'].handlers.change();texts.length=0;flush();
 assert.ok(texts.some(t=>t.startsWith('R1 ')));
 assert.ok(!texts.some(t=>t.startsWith('T1 ')),'Focus isolates numbered candidate');
 const rangeStart=times.indexOf(Date.parse('2026-09-13T20:00:00+00:00')/1000);
 assert.ok(charts[0].scale.range.from<=rangeStart,'Focus includes formation range, not just decision');
 elements['trade-focus'].value='all';elements['trade-focus'].handlers.change();flush();
 }else{
  assert.ok(!texts.some(t=>/^[RT][0-9]+(?:[.]| (?:Entry|SL|TP|Rejected))/.test(t)),'No fabricated trade or formation guides');
  assert.ok(elements['trade-note'].textContent.includes('refused before walking'));
  assert.ok(elements.facts.innerHTML.includes('Confirmation close'));
 }

 const setup=run.data.setups.find(s=>s.guard_stop!=null)||run.data.setups[0];
 elements['setup-focus'].value=setup.number;elements['setup-focus'].handlers.change();texts.length=0;flush();
 assert.ok(texts.some(t=>t.startsWith(setup.number+'.')),'Recorded canceled setups drawn without a trade');
 assert.ok(elements['setup-detail'].innerHTML.includes(setup.reason),'Exact reset reason available');
 texts.length=0;elements['setup-show'].checked=false;elements['setup-show'].handlers.change();flush();
 assert.ok(!texts.some(t=>t.startsWith(setup.number+'.')),'Setup switch is independent');
 const cohort=run.data.hypothetical.rows.filter(h=>h.amd==='ACCUMULATION'&&h.direction==='long');
 assert.equal(elements['hyp-amd'].value,'ACCUMULATION');
 assert.equal(cohort.length,163);
 assert.ok(elements['hyp-cohort-note'].textContent.startsWith('163 hypothetical long'));
 assert.equal((elements['hyp-cohort'].innerHTML.match(/data-hyp=/g)||[]).length,163);
 assert.equal(charts[0].series[0].markers.filter(m=>/^H[0-9]+ Hyp/.test(m.text)).length,163);
 const chosen=cohort.at(-1);
 elements['hyp-cohort'].handlers.click({target:{dataset:{hyp:chosen.number}}});flush();
 assert.equal(elements['hyp-focus'].value,chosen.number,'Table row focuses its stable H number');
 assert.ok(elements['hyp-detail'].innerHTML.includes(chosen.timestamp));
 elements['hyp-amd'].value='all';elements['hyp-amd'].handlers.change();flush();
 assert.equal((elements['hyp-cohort'].innerHTML.match(/data-hyp=/g)||[]).length,326,'All-state view restores full long cohort');
 const h=run.data.hypothetical.rows[0];elements['hyp-focus'].value=h.number;elements['hyp-focus'].handlers.change();texts.length=0;flush();
 for(const [name,key] of [['Entry','entry'],['Initial SL','sl'],['TP1','tp1'],['TP2','tp2']])assert.ok(texts.some(t=>t.startsWith(h.number+' Hyp '+name+' ')),name);
 assert.ok(elements['hyp-detail'].innerHTML.includes('HYPOTHETICAL'));
 assert.ok(elements['hyp-detail'].innerHTML.includes(h.outcome));
 const end=times.indexOf(Date.parse(h.end_timestamp)/1000);
 assert.ok(charts[0].scale.range.to>=end,'Focus includes saved walk end');
 texts.length=0;elements['hyp-show'].checked=false;elements['hyp-show'].handlers.change();flush();
 assert.ok(!texts.some(t=>/^H[0-9]+ /.test(t)),'Hypothetical switch independent');
 assert.ok(!charts[0].series[0].markers.some(m=>/^H[0-9]+ Hyp/.test(m.text)),'Hypothetical entry markers hide too');
 elements['hyp-show'].checked=true;elements['hyp-side'].value='short';elements['hyp-side'].handlers.change();flush();
 assert.ok(elements['hyp-detail'].innerHTML.includes('short'));
 charts[0].crosshair({time:times.at(-1)});elements['hyp-at-bar'].handlers.click();
 assert.ok(elements['hyp-detail'].innerHTML.includes('No saved label'),'No truncated-horizon invented label');
 assert.ok(elements['amd-analysis'].innerHTML.includes('Unavailable'),'Null AMD separate from accumulation');
 const originalBars=elements.bars.innerHTML;
 elements['amd-show'].checked=false;elements['amd-show'].handlers.change();
 elements['zones-all'].checked=false;elements['zones-all'].handlers.change();draws.length=0;flush();
 assert.equal(draws.length,0,'All overlay switches remove the corresponding drawing');
 elements['zone-fvg'].checked=true;elements['zone-fvg'].handlers.change();draws.length=0;flush();
 assert.ok(draws.length>0,'Single-zone checkbox restores FVG');
 assert.ok(draws.every(d=>d.color==='#2463eb'),'No unchecked zone leaks');
 const historyDraws=draws.length;
 charts[0].crosshair({time:times[0]});
 elements['zone-scope'].value='active';elements['zone-scope'].handlers.change();draws.length=0;flush();
 assert.ok(draws.length<=historyDraws,'Active filter never includes future history');
 assert.ok(elements['zone-readout'].textContent.includes(run.data.bars[0].timestamp));
 assert.equal(elements.bars.innerHTML,originalBars,'Overlay toggles do not alter recorded feature rows');
}
console.log('Both H4 views: candles, AMD shading, six zone controls, All toggle and selected-bar filtering passed.');
"""
    runs=[]
    for record in records[1:]:
        doc=record["document"]
        runs.append(dict(data=json.loads(re.search(r'id="recorded-run">(.*?)</script>',doc,re.S).group(1)),
                         program=re.findall(r'<script>(.*?)</script>',doc,re.S)[0]))
    import copy
    fixture=copy.deepcopy(next(r for r in runs if r['data']['id']=='run_20261018_201657'))
    fixture['data']['test_only']=True
    fixture['data']['events'].insert(0,dict(event='TRADE_OPENED',timestamp=fixture['data']['bars'][0]['timestamp'],
        direction='LONG',price=100000,metadata=dict(id='synthetic-test-trade',sl=98000,tp1=102000,tp2=104000)))
    runs.append(fixture)
    result=subprocess.run([str(NODE),"-e",harness],input=json.dumps(dict(runs=runs)),
                          capture_output=True,text=True,encoding="utf-8")
    assert result.returncode==0,result.stderr

def test_latest_confirmation_close_source_is_present_without_invented_replay():
    page=(ROOT/"BTCUSD Bar Features.html").read_text(encoding="utf-8")
    records=payload(page)
    result_path=ROOT/"results/research/h4_confirmation_close_20261019/result.json"
    result=json.loads(result_path.read_text(encoding="utf-8"))
    manifest=json.loads(Path(result["source_manifest"]).read_text(encoding="utf-8"))
    record=next(r for r in records if r["id"]==manifest["run_id"])
    data=json.loads(re.search(r'id="recorded-run">(.*?)</script>',record["document"],re.S).group(1))
    assert data["entry_semantics"]=="approval_bar_close"
    assert data["retest_stop_guard"] is True
    assert data["study_status"]=="MIGRATED_H4_REPLAY_REFUSED_EMPTY_SOURCE"
    assert data["replay_refusal"]==result["replay_refusal"]
    assert data["trades"]==[]
    assert not any(e["event"] in ("TRADE_OPENED","TRADE_BUILD_REJECTED") for e in data["events"])
    assert "replay refused" in record["label"]
    assert sum(r["id"]==manifest["run_id"] for r in records)==1
    assert result["replay_manifest"] is None
    assert any(r["id"]=="run_20261018_201657" for r in records)


def test_incoherent_empty_source_refusal_is_rejected_before_loading_artifacts(tmp_path):
    path=tmp_path/"result.json"
    path.write_text(json.dumps({"status":"MIGRATED_H4_REPLAY_REFUSED_EMPTY_SOURCE",
        "typed_foundings":0,"trades":0,"replay_manifest":None,"replay_refusal":"empty source"}))
    with pytest.raises(ValueError,match="must not claim an executed replay"):
        renderer.selector_document("<p>snapshot</p>",dict(generated_utc="fixture",
            raw_first="start",raw_last="end"),studies=[path])


def test_analysis_joins_recorded_amd_and_preserves_frozen_hypotheses():
    import csv
    import hashlib
    records=payload((ROOT/"BTCUSD Bar Features.html").read_text(encoding="utf-8"))
    prior_hashes={
        "run_20261019_132120":"6975d2f4c6b3f0c143cb2953b4aa5954568e1db997a9ddbb2ab694b8a1150d92",
        "run_20261018_201653":"421726a8acb6e766946adf3c8cc35f9d3815e77e4c3076e3d9a9c7098773b843",
        "run_20261018_201657":"3c835e3d499bd29617e162ee9eacc14bd7b9783f09bc910888afd85a09195e72",
    }
    assert hashlib.sha256(records[0]["document"].encode()).hexdigest()=="502ef10ebc862f263b0e22a12a1110bc6e6a364431d916274482b88a323ecf18"
    with (ROOT/"results/research/cpu_lifecycle_alignment_btcusdt_h4_20261019_v2/all_bar_reference.csv").open(encoding="utf-8",newline="") as stream:
        saved=list(csv.DictReader(stream))
    for record in records[1:]:
        data=json.loads(re.search(r'id="recorded-run">(.*?)</script>',record["document"],re.S)[1])
        stages=data.pop("setups")
        hypothetical=data.pop("hypothetical")
        assert hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()==prior_hashes[data["id"]]
        by_time={b["timestamp"]:b for b in data["bars"]}
        for setup in stages:
            for stage in setup["stages"]:
                bar=by_time[stage["timestamp"]]
                assert (stage["amd"],stage["observed_at"],stage["price"])==(bar["amd"],bar["observed_at"],bar["close"])
        rows=hypothetical["rows"]
        assert len(rows)==len(saved)==652
        for n,(h,raw) in enumerate(zip(rows,saved),1):
            assert h["number"]=="H"+str(n)
            assert h["raw"]==raw
            for key in ("entry","sl","tp1","tp2"):
                assert h[key]==float(raw[key])
            assert h["gross_r"]==float(raw["y_R_gross"])
            assert h["outcome"]==raw["outcome"]
            assert h["amd"]==by_time[h["timestamp"]]["amd"]
            assert h["known_at"]==by_time[h["timestamp"]]["observed_at"]
            assert h["cost_r"] is None and h["net_r"] is None
            pos=data["bars"].index(by_time[h["timestamp"]])
            assert pos+40<len(data["bars"])
            assert h["end_timestamp"]==data["bars"][pos+int(raw["duration_candles"])]["timestamp"]
        assert hypothetical["provenance"]["economic_claims_allowed"] is False
        if data["id"]=="run_20261019_132120":
            stopped=next(s for s in stages if s["guard_stop"] is not None)
            assert stopped["outcome"]=="Canceled"
            assert stopped["guard_stop"]==77328.26014
            assert [s["state"] for s in stopped["stages"]]==["RANGE","SWEEP","DISPLACEMENT","EXPANSION","RANGE"]
            assert stopped["timestamp"]=="2026-09-15T04:00:00Z"
            expired=next(s for s in stages if s["outcome"]=="Expired")
            assert expired["stages"][-1]["state"]=="EXPIRED"
            assert expired["reason"]=="expansion_ttl_exceeded"
    with pytest.raises(ValueError,match="corpus differs"):
        renderer.hypothetical_reference(data["bars"],"wrong-corpus")

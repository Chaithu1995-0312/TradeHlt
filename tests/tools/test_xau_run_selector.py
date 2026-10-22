"""Recorded XAU run identity, whole-view switching and offline UI behavior."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
NODE = Path("C:/Users/Hi/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe")
spec = importlib.util.spec_from_file_location("xau_run_renderer", ROOT / "tools/xau_chart/render_xau.py")
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


@pytest.fixture(scope="module")
def view():
    page = renderer.ARTIFACT.read_text(encoding="utf-8")
    records = json.loads(re.search(r'id="available-runs">(.*?)</script>', page, re.S)[1])
    doc = records[1]["document"]
    data = json.loads(re.search(r'id="recorded-run">(.*?)</script>', doc, re.S)[1])
    return page, records, data


def test_snapshot_preserved_and_generated_copy_matches(view):
    page, records, data = view
    original = (ROOT / "results/xau_run_selector_20261020/before/docs/artifacts/2026-10-08_xauusd-bar-features.html").read_text(encoding="utf-8")
    assert records[0]["document"].split("<!-- xau-snapshot-frame -->")[0] == original
    assert renderer.original_snapshot() == original  # rebuilds never nest selectors
    assert records[0]["id"].startswith("snapshot:XAUUSD:")
    assert records[1]["id"] == data["id"] == "run_20261020_133943"
    assert page == (ROOT / "tools/xau_chart/xau_bar_features.html").read_text(encoding="utf-8")
    assert ">Run details <select" in page
    assert "fetch(" not in page


def test_recorded_run_covers_full_window_and_all_trades(view):
    _, records, run = view
    audit = json.loads((renderer.EVIDENCE / "fresh_audit.json").read_text())
    assert len(run["bars"]) == run["summary"]["total_candles"] == 47275
    assert run["warmup"] == sum(b[9] is None for b in run["bars"]) == 78
    assert len(run["trades"]) == 3 and run["summary"]["rejected_trades"] == 15
    assert run["corpus_sha256"] == audit["csv_sha256"]
    assert run["economic_claims_allowed"] is False
    assert run["bars"][0][0] == "2024-05-21T22:00:00Z"
    assert run["bars"][-1][0] == "2026-05-21T20:45:00Z"
    # Check actual saved bar features, including full floating precision, not recomputed values.
    trace = Path(run["trace"])
    assert hashlib.sha256(trace.read_bytes()).hexdigest() == run["trace_sha256"]
    wanted = {79, 14470, 27666, 29222}
    with trace.open() as stream:
        for i, line in enumerate(stream):
            if i not in wanted:
                continue
            raw = json.loads(line)
            bar = run["bars"][i]
            assert bar[1:6] == [raw[k] for k in ("open", "high", "low", "close", "volume")]
            assert bar[9] == [raw["features"][name] for name in run["features"]]
            assert bar[6] == raw["crt_state_after"]


def test_tampered_artifact_is_refused(tmp_path):
    (tmp_path / "fresh_source").mkdir()
    (tmp_path / "fresh_source/XAUUSD_summary.json").write_text("{}")
    (tmp_path / "fresh_audit.json").write_text(json.dumps({"source_files":{"XAUUSD_summary.json":"incorrect"}}))
    with pytest.raises(ValueError, match="artifact hash differs"):
        renderer.load_run(tmp_path)


def test_shared_shell_keeps_existing_btc_page_identical():
    shared = renderer.btc_renderer()
    page = (ROOT / "BTCUSD Bar Features.html").read_text(encoding="utf-8")
    records = json.loads(re.search(r'id="available-runs">(.*?)</script>', page, re.S)[1])
    assert shared.selector_shell(records) == page


@pytest.mark.skipif(not NODE.exists(), reason="Bundled Node unavailable")
def test_run_switching_restore_and_stale_frame_protection(view):
    page, records, _ = view
    # Exercise the same existing BTC whole-view selection harness with XAU's independent namespace.
    source = ast.parse((ROOT / "tests/tools/test_btc_run_selector.py").read_text())
    fn = next(n for n in source.body if isinstance(n, ast.FunctionDef)
              and n.name == "test_browser_selector_switches_complete_view_and_restores_selected_id")
    harness = next(n.value.value for n in fn.body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "harness" for t in n.targets))
    harness = harness.replace("btc_selected_run", "xau_selected_run").replace("btc-run-height", "xau-run-height")
    program = re.findall(r"<script>(.*?)</script>", page, re.S)[-1]
    result = subprocess.run([str(NODE), "-e", harness],
        input=json.dumps(dict(records=records, program=program)), capture_output=True,
        text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(not NODE.exists(), reason="Bundled Node unavailable")
def test_chart_focus_features_pagination_and_no_cdn_fallback(view):
    _, records, run = view
    program = re.findall(r"<script>(.*?)</script>", records[1]["document"], re.S)[0]
    harness = r"""
const vm=require('node:vm'),assert=require('node:assert/strict');
const input=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
function boot(chartAvailable){
 const ids=['recorded-run','facts','scope','trades','rejections','limits','identity','trade-focus','feature-select','state','feature-value','bars','page-status','previous','next','selected-page','all-bars','trade-levels','price','feature-chart','chart-status'];
 const elements=Object.fromEntries(ids.map(id=>[id,{textContent:'',innerHTML:'',value:'0',checked:true,clientWidth:1100,handlers:{},addEventListener(k,f){this.handlers[k]=f}}]));
 elements['recorded-run'].textContent=JSON.stringify(input.run);
 const charts=[];
 function chart(){
  const scale={handlers:[],range:null,setVisibleLogicalRange(r){this.range=r;for(const f of this.handlers)f(r)},subscribeVisibleLogicalRangeChange(f){this.handlers.push(f)},fitContent(){this.fitted=true}};
  const series={data:[],markers:[],lines:[],setData(d){this.data=d},setMarkers(d){this.markers=d},createPriceLine(x){this.lines.push(x);return x},removePriceLine(x){this.lines=this.lines.filter(l=>l!==x)}};
  const c={series,scale,timeScale:()=>scale,addCandlestickSeries:()=>series,addLineSeries:()=>series,applyOptions(){},subscribeCrosshairMove(f){this.crosshair=f}};charts.push(c);return c;
 }
 const scope={document:{getElementById:id=>elements[id],body:{}},console,ResizeObserver:class{constructor(f){this.f=f}observe(){this.f()}}};
 if(chartAvailable)scope.LightweightCharts={createChart:chart};
 vm.createContext(scope);vm.runInContext(input.program,scope);
 return {elements,charts,scope};
}
const env=boot(true),e=env.elements,c=env.charts,run=input.run;
assert.equal(c[0].series.data.length,47275);
assert.equal(c[1].series.data.length,47275,'Warmup whitespace keeps chart time indices aligned');
assert.equal(c[1].series.data[0].value,undefined);
assert.equal(c[0].series.markers.length,6);
assert.ok(c[0].series.lines.some(l=>l.title==='CRT-0006 Entry'&&l.price===Number(run.trades[0].entry_fill)));
assert.ok(e.state.textContent.startsWith('2024-12-31T16:00:00Z'));
e['trade-focus'].value='2';e['trade-focus'].handlers.change();
assert.ok(e.state.textContent.startsWith('2025-08-15T14:00:00Z'));
assert.equal(c[0].series.lines.length,5);
assert.ok(c[0].series.lines.every(l=>l.title.startsWith('CRT-0010 ')));
e['trade-levels'].checked=false;e['trade-levels'].handlers.change();assert.equal(c[0].series.lines.length,0);
const k=run.features.indexOf('rsi_14');e['feature-select'].value=String(k);e['feature-select'].handlers.change();
const i=run.bars.findIndex(b=>b[0]==='2025-08-15T14:00:00Z');
assert.equal(c[1].series.data.find(d=>d.time===Date.parse(run.bars[i][0])/1000).value,run.bars[i][9][k]);
assert.ok(e['feature-value'].textContent.includes(String(run.bars[i][9][k])));
assert.equal((e.bars.innerHTML.match(/<tr>/g)||[]).length,101);
const old=e['page-status'].textContent;e.next.handlers.click();assert.notEqual(e['page-status'].textContent,old);
e['all-bars'].handlers.click();assert.ok(c[0].scale.fitted);
c[0].crosshair({time:Date.parse(run.bars[0][0])/1000});assert.ok(e.state.textContent.includes('Warm-up'));
assert.ok(e['feature-value'].textContent.includes('Unavailable'));
const offline=boot(false);assert.ok(offline.elements['chart-status'].textContent.includes('unavailable'));
assert.ok(offline.elements.trades.innerHTML.includes('CRT-0010'));
assert.ok(offline.elements.rejections.innerHTML.includes('net_target_below_min'));
console.log('Recorded chart, trade guides, feature selection, pagination and CDN fallback passed.');
"""
    result = subprocess.run([str(NODE), "-e", harness],
        input=json.dumps(dict(run=run, program=program)), capture_output=True,
        text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr

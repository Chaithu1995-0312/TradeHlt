"""Read-only monitor records, route boundaries, and optional browser smoke tests."""
import csv
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from unittest.mock import Mock
import importlib.util
import shutil
import os
import subprocess

from . import observability as obs
from . import monitor_data as data
from .monitor import handler
from .admission import receipt
from .agent import research_cycle
from .evidence import digest
from .test_observability import fixture_frameworks


class MonitorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.run="a"*32

    def test_empty_records_and_inventory(self):
        doc=data.run_index(self.root)
        self.assertEqual(doc["runs"],[])
        self.assertEqual(len(doc["frameworks"]),9)
        self.assertFalse((self.root/"results").exists())

    def test_final_summary_preferred_to_progress_and_linked_actual_record(self):
        source=self.root/"synthetic.csv"
        with source.open("w",newline="") as fp:
            writer=csv.writer(fp)
            writer.writerow(["trade_id","instrument","direction","pnl_rr_net"])
            for i in range(8):
                writer.writerow([i,"SYNTHETIC","LONG" if i%2 else "SHORT",i%2])
        review=self.root/"review.json"
        review.write_text(json.dumps({"schema_version":1,"dataset_id":"RAW-TEST","role":"discovery",
            "sha256":digest(source.read_bytes()),"path":str(source),"reviewed_by":"fixture","review_note":"synthetic"}))
        approval=receipt(source,review)
        model=Mock(side_effect=[
            '{"tool":"inspect_dataset","args":{}}',
            '{"tool":"propose_experiment","args":{"field":"direction","left":"LONG","right":"SHORT","stratum":null,"prediction":"higher","reason":"Fixture","confounder":"Generator","evidence_ids":[]}}',
            '{"interpretation":"fixture reflection","limitation":"Synthetic","next_question":"Independent review"}'])
        fw,_,_=fixture_frameworks()
        result=obs.observed(self.root,"research",{},lambda observer:research_cycle(
            source,self.root/"results/local_research/reviewed-v3/RAW-TEST","fixture",model,{},2,approval,
            recheck=lambda:receipt(source,review),observer=observer),frameworks=fw)
        info=data.run_index(self.root)["runs"][0]
        self.assertEqual(info["state"],"finished")
        record=data.run_detail(self.root,self.run)
        self.assertEqual(record["research"]["status"],"linked_discovery_record")
        self.assertEqual(record["research"]["reflection"]["interpretation"],"fixture reflection")
        self.assertEqual(record["research"]["tools"][0]["tool"],"inspect_dataset")
        self.assertEqual(record["summary"]["plan_sha256"],result["plan_sha256"])
        self.assertNotIn("fixture reflection",json.dumps(record["summary"]))
        # Hash mismatch must not disclose modified plan text.
        path=Path(result["plan"])
        path.write_text(path.read_text()+" ")
        self.assertEqual(data.run_detail(self.root,self.run)["research"]["status"],"not_found")

    def test_old_trace_only_metrics_no_invented_evaluation(self):
        _, records=data.demo_data()
        base=self.root/"results/local_research_observability/traces"
        base.mkdir(parents=True)
        (base/(self.run+".json")).write_text(json.dumps(records["d"*32]["trace"]))
        row=data.run_index(self.root)["runs"][0]
        self.assertEqual(row["state"],"trace_only")
        self.assertEqual(row["metrics"]["llm_calls"],3)
        self.assertEqual(row["metrics"]["duration_ms"],4250)
        result=data.run_detail(self.root,self.run)
        self.assertEqual(result["research"]["status"],"not_linked")
        self.assertNotIn("evaluation",result["summary"])

    def test_evaluation_projection_keeps_status_but_not_payloads(self):
        result={"aggregate":{"id_context_precision":{"mean":.5,"scored":1,"total":2}},
                "cases":[{"id":"hidden","input":"private","actual_output":"secret",
                          "id_context_precision":{"status":"scored","score":.5},
                          "reflection_faithfulness":{"status":"not_requested","score":None}}]}
        proj=data.evaluation_projection("ai-eval",result)
        self.assertEqual(proj["aggregate"]["id_context_precision.mean"],.5)
        self.assertEqual(proj["cases"][0]["reflection_faithfulness"]["status"],"not_requested")
        for private in ("hidden","private","secret"):
            self.assertNotIn(private,json.dumps(proj))

    def test_symlink_record_not_read(self):
        base=self.root/"results/local_research_observability/traces"
        base.mkdir(parents=True)
        outside=self.root/"private.json"
        outside.write_text('{"text":"private"}')
        (base/(self.run+".json")).symlink_to(outside)
        self.assertIsNone(data.run_detail(self.root,self.run))
        self.assertEqual(data.run_index(self.root)["runs"],[])

    def start_server(self,demo=False):
        server=ThreadingHTTPServer(("127.0.0.1",0),handler(self.root,demo))
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return "http://127.0.0.1:"+str(server.server_port)

    def test_local_http_read_only_routes(self):
        base=self.start_server(True)
        with urlopen(base+"/api/overview") as response:
            overview=json.load(response)
            self.assertTrue(overview["demo"])
            self.assertEqual(response.headers["Cache-Control"],"no-store")
            self.assertIn("frame-ancestors 'none'",response.headers["Content-Security-Policy"])
        with urlopen(base+"/api/run?id="+overview["runs"][0]["id"]) as response:
            self.assertEqual(json.load(response)["research"]["status"],"synthetic_preview")
        for path,code in (("/api/run?id=../../private",404),("/../pyproject.toml",404),("/api/run?id=x&id=y",400)):
            with self.assertRaises(HTTPError) as err:
                urlopen(base+path)
            self.assertEqual(err.exception.code,code)
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(base+"/api/overview",headers={"Host":"evil.example"}))
        self.assertEqual(err.exception.code,403)
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(base+"/api/overview",headers={"Origin":"https://evil.example"}))
        self.assertEqual(err.exception.code,403)
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(base+"/api/overview",method="POST",data=b"{}"))
        self.assertEqual(err.exception.code,405)

    def test_progress_visible_during_operation(self):
        fw,_,_=fixture_frameworks()
        def operation(observer):
            rows=data.run_index(self.root)["runs"]
            self.assertEqual(rows[0]["state"],"running")
            self.assertEqual(data.run_detail(self.root,self.run)["summary"]["state"],"running")
            return {"status":"measured"}
        result=obs.observed(self.root,"research",{},operation,frameworks=fw)
        self.assertEqual(result["observability"]["status"],"recorded")
        self.assertEqual(data.run_index(self.root)["runs"][0]["state"],"finished")

    @unittest.skipUnless(shutil.which("node"),"Node.js unavailable")
    def test_javascript_view_render_contract(self):
        overview,records=data.demo_data()
        payload=json.dumps({"overview":overview,"records":records})
        script = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const fixture=JSON.parse(fs.readFileSync(0,'utf8'));
const els={};
const element=()=>({innerHTML:"",textContent:"",hidden:false,checked:false,
  addEventListener(){},querySelectorAll(){return []}});
const scope={document:{getElementById(id){return els[id]??=element()},querySelectorAll(){return []}},
  fetch:()=>new Promise(()=>{}),setInterval(){},fixture,assert,console,Date,JSON};
vm.createContext(scope);
const js=fs.readFileSync('tradehlt_research/monitor.js','utf8');
vm.runInContext(js+`
ui.overview=fixture.overview;
ui.run="d".repeat(32);
ui.detail=fixture.records[ui.run];
assert(overview().includes("4.25 s"));
assert(traceView().includes("llm.proposal"));
assert(responses().includes("Scripted fixture"));
ui.detail.research.proposal.reason="<script>alert(1)</script>";
assert(!responses().includes("<script>alert(1)</script>"));
ui.run="e".repeat(32);
ui.detail=fixture.records[ui.run];
assert(evaluation().includes("75.0%"));
assert(evaluation().includes("Not scored"));
assert(inventory().includes("Pydantic"));
`,scope);
"""
        # Execute the actual view functions with a minimal DOM fixture; not a browser layout test.
        proc=subprocess.run(["node","-e",script],input=payload,text=True,capture_output=True)
        self.assertEqual(proc.returncode,0,proc.stderr)

    @unittest.skipUnless(importlib.util.find_spec("playwright"),
                         "optional Chromium / Playwright required")
    def test_browser_navigation_and_mobile(self):
        from playwright.sync_api import sync_playwright
        base=self.start_server(True)
        cache = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH",str(Path.home()/".cache/ms-playwright")))
        candidates = [*cache.glob("chromium-*/chrome-linux*/chrome"),
                      Path("/usr/lib/chromium/chromium")]
        explicit = os.environ.get("TRADEHLT_BROWSER_EXECUTABLE")
        if explicit:
            candidates.insert(0,Path(explicit))
        executable = next((candidate for candidate in candidates if candidate.is_file()),None)
        if executable is None:
            self.skipTest("Chromium binary unavailable (launcher alone is insufficient)")
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=str(executable),args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1440,"height":1000})
            errors=[]
            page.on("pageerror",lambda error:errors.append(str(error)))
            page.goto(base)
            page.locator("#demoBanner").wait_for(state="visible")
            page.get_by_text("Execution timeline",exact=True).wait_for()
            self.assertGreater(page.locator(".bar").count(),0)
            page.get_by_role("button",name="Framework responses").click()
            page.get_by_text("Accepted proposal · Pydantic validated").wait_for()
            page.get_by_role("button",name="Evaluation",exact=True).click()
            page.locator("#run").select_option("e"*32)
            page.get_by_text("Evaluation summary",exact=True).wait_for()
            self.assertTrue(page.get_by_text("75.0%",exact=True).is_visible())
            page.get_by_role("button",name="Framework inventory").click()
            self.assertEqual(page.locator(".framework").count(),9)
            page.set_viewport_size({"width":390,"height":844})
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),390)
            page.get_by_role("button",name="Overview",exact=True).click()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),390)
            self.assertEqual(errors,[])
            browser.close()


if __name__=="__main__":
    unittest.main()

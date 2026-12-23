"""Fixed historical case, optional integration boundaries and monitor linkage."""
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch, Mock
from importlib.util import find_spec
import json
import shutil
import subprocess

from . import h4_week as h, monitor_data, observability
from .test_observability import fixture_frameworks
from .test_semantic import save_bow_model

ROOT = Path(__file__).resolve().parents[1]


class WeekTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        (self.root/h.SOURCE).parent.mkdir()
        shutil.copyfile(ROOT/h.SOURCE,self.root/h.SOURCE)
        self.args=Namespace(repo=self.root,full_stack=False,local_llm=False,judge_local=False,
            columnar=False,embedding_model=save_bow_model(self.root/"bow",["XAUUSD","H4","lower",*(f"2026-07-{d}" for d in range(27,32))]),
            retrieval="hybrid",context=None,timeout=2)

    def test_week_replay_and_monitor(self):
        with patch.object(h,"local_completion") as model:
            result=h.run_week(self.args)
        model.assert_not_called()
        self.assertEqual(len(result["bars"]),30)
        self.assertEqual(result["bars"][0]["timestamp"],"2026-07-27 00:00:00")
        self.assertEqual(result["bars"][-1]["timestamp"],"2026-07-31 20:00:00")
        m=result["measurement"]
        self.assertEqual([m[k] for k in ("eligible_drops","rebounds","full","no_rebound")],[16,7,0,9])
        self.assertEqual(result["retrieval"]["date_lookup_top1"]["tfidf"]["mean_recall"],1)
        self.assertEqual(result["lookup"]["actor"],"fixed_query")
        self.assertIn("semantic",result["retrieval"]["date_lookup_top1"])
        # Ragas and DeepEval score the lookup without a model; only judging needs one.
        self.assertEqual(result["evaluation"]["status"],"ai_evaluated")
        self.assertEqual(set(result["frameworks"]),{"ragas","deepeval"})
        self.assertEqual(result["aggregate"]["id_context_recall"],{"mean":1.0,"scored":1,"total":1})
        self.assertEqual(result["aggregate"]["tool_exact_match"]["mean"],1.0)
        self.assertEqual(result["evaluation"]["cases"][0]["reflection_faithfulness"]["status"],"not_requested")
        self.assertEqual(result["observability"]["status"],"recorded")
        rid=result["run_id"]
        self.assertEqual(monitor_data.run_index(self.root)["runs"][0]["id"],rid)
        self.assertEqual(monitor_data.run_detail(self.root,rid)["weekly"]["measurement"],m)
        folder=monitor_data.folder(self.root)/"weekly"/rid
        self.assertEqual((folder/"bars.csv").read_bytes().replace(b"\r\n",b"\n"),
                         (ROOT/"userinvestigation/h4_week_20260727/bars.csv").read_bytes().replace(b"\r\n",b"\n"))
        doc=json.loads((folder/"report.json").read_bytes())
        doc["measurement"]["full"]=99
        (folder/"report.json").write_text(json.dumps(doc))
        self.assertIsNone(monitor_data.run_detail(self.root,rid)["weekly"])

    def test_invalid_records(self):
        path=self.root/h.SOURCE
        _,raw=h.load_week(self.root)
        lines=raw.splitlines(keepends=True)
        for bad in [lines[:-1],lines[:3]+lines[4:],lines[:2]+lines[1:],
                    [lines[0],lines[1].replace(b"4116.34",b"NaN")]+lines[2:],
                    [lines[0],lines[1].replace(b"4116.34",b"1")]+lines[2:]]:
            with self.assertRaises(ValueError):
                h.extract(b"".join(bad))
        path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,"Unexpected historical"):
            h.run_week(self.args)

    def test_full_and_unresolved_boundaries(self):
        rows=[{"timestamp":str(i),"open":v,"high":v,"low":v,"close":v}
              for i,v in enumerate([4,3,4,2,2,1])]
        m=h.measure(rows)
        self.assertEqual((m["full"],m["partial"],m["no_rebound"]),(1,0,1))
        self.assertTrue(m["unresolved_final_drop"])

    def test_observed_model_and_eval_adapter_contract(self):
        self.args.local_llm=True
        fw,client,_=fixture_frameworks()
        proposal=json.dumps({"tool":"search_research","args":{"query":"XAUUSD","limit":2}})
        reflection=json.dumps({"interpretation":"Fixture","limitation":"One week","next_question":"More data?"})
        evaluation={"status":"ai_evaluated","cases":[],"frameworks":{},"benchmark_sha256":"b"*64,
                    "aggregate":{"tool_exact_match":{"mean":0,"scored":1,"total":1}}}
        with patch.object(observability,"load_frameworks",return_value=fw), \
             patch.object(h,"configuration",return_value=({},{"config_sha256":"f"*64})), \
             patch.object(h,"local_completion",side_effect=[proposal,reflection]), \
             patch("tradehlt_research.ai_evaluation.evaluate",return_value=evaluation) as check:
            result=h.run_week(self.args)
        case=json.loads(check.call_args.args[0])["cases"][0]
        self.assertEqual(len(case["reference_context_ids"]),5)
        self.assertEqual(len(case["retrieved_context_ids"]),2)
        self.assertNotEqual(case["expected_tools"],case["tools_called"])
        self.assertEqual(result["run_id"],result["observability"]["run_id"])
        self.assertEqual(result["observability"]["metrics"]["llm_calls"],2)
        self.assertNotIn("More data?",str(client.method_calls))
        detail=monitor_data.run_detail(self.root,result["run_id"])
        self.assertEqual(detail["summary"]["evaluation"]["aggregate"]["tool_exact_match.mean"],0)
        self.assertEqual(detail["weekly"]["reflection"]["interpretation"],"Fixture")

    def test_missing_saved_model_says_how_to_save_one(self):
        self.args.embedding_model=self.root/"absent"
        with self.assertRaisesRegex(ValueError,"No embedding model saved at .*all-MiniLM-L6-v2"):
            h.run_week(self.args)

    @skipUnless(find_spec("pyarrow") and find_spec("duckdb"),"optional columnar libraries")
    def test_real_columnar(self):
        self.args.columnar=True
        self.assertEqual(h.run_week(self.args)["columnar"]["rows_verified"],30)

    @skipUnless(shutil.which("node"),"requires Node")
    def test_dashboard_week(self):
        snapshot=monitor_data.run_detail(ROOT,monitor_data.SNAPSHOT)
        script="""
const fs=require('fs'),assert=require('assert');
const text=fs.readFileSync('tradehlt_research/monitor.js','utf8');
const data=JSON.parse(fs.readFileSync(0,'utf8'));
eval(text.slice(0,text.lastIndexOf('document.querySelectorAll(".nav")'))+
"ui.detail=data; ui.overview={runs:[]}; assert(overview().includes('H4 candles'));"+
"assert(overview().includes('2026-07-31 12:00:00'));assert(responses().includes('fixed query'));"+
"assert(evaluation().includes('Date lookup scores'));");
"""
        subprocess.run(["node","-e",script],input=json.dumps(snapshot),cwd=ROOT,text=True,check=True)

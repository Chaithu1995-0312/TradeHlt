"""Synthetic end-to-end and failure-path tests for V2."""
import csv
import json
import tempfile
import threading
from contextlib import redirect_stdout, redirect_stderr
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import StringIO
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from .admission import receipt
from .agent import research_cycle
from .evidence import digest, read_sample
from .memory import Memory
from .tools import evaluate
from .loop import cycle


class AgentTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.source=self.root/"source.csv"
        self.out=self.root/"out"
        # Simpson reversal: LONG receives more high-return US observations.
        rows=[]
        for direction,session,count,value in [("LONG","ASIA",2,0),("SHORT","ASIA",8,1),
                                                ("LONG","US",8,10),("SHORT","US",2,11)]:
            for _ in range(count):
                rows.append([str(len(rows)), "SYNTHETIC", direction,session,value])
        with self.source.open("w",newline="") as f:
            writer=csv.writer(f);writer.writerow(["trade_id","instrument","direction","session","pnl_rr_net"]);writer.writerows(rows)
        self.admission=self.root/"admission.json"
        self.entry={"schema_version":1,"dataset_id":"RAW-TEST","role":"discovery",
                    "sha256":digest(self.source.read_bytes()),"path":str(self.source),"reviewed_by":"test","review_note":"synthetic fixture"}
        self.admission.write_text(json.dumps(self.entry))
        self.review=receipt(self.source,self.admission)
        note=self.root/"research.md"
        note.write_text("# Historical experiments\n| AN-031 | Compression study inconclusive |\nUnrelated finding.\n")
        self.memory=Memory.load([note])
        self.mid=self.memory.search("AN-031")[0]["id"]

    def execute(self,model,**kwargs):
        return research_cycle(self.source,self.out,"local test context",model,{"provider":"fixture"},
                              2,self.review,self.memory,"AN-031",**kwargs)

    def proposal(self,**kwargs):
        h={"field":"direction","left":"LONG","right":"SHORT","stratum":"session",
           "prediction":"lower","reason":"Session composition","confounder":"Sampling noise",
           "evidence_ids":[self.mid]}
        return json.dumps({"tool":"propose_experiment","args":{**h,**kwargs}})

    def reflection(self):
        return json.dumps({"interpretation":"Conditional descriptive difference",
                           "limitation":"Small synthetic groups","next_question":"Check another sample"})

    def test_memory_identity_and_bound(self):
        result=self.memory.search("AN-031",1)[0]
        self.assertEqual(result["line"],2)
        self.assertEqual(result["file"],"research.md")
        self.assertIn("inconclusive",result["excerpt"])
        self.assertEqual(self.memory.search("absent"),[])
        with self.assertRaises(ValueError):self.memory.search("AN-031",6)

    def test_review_receipt_fails_closed(self):
        for changed in ({"sha256":"0"*64},{"role":"holdout"},{"dataset_id":"../x"},{"schema_version":True}):
            self.admission.write_text(json.dumps({**self.entry,**changed}))
            with self.assertRaises(ValueError):receipt(self.source,self.admission)
        with self.assertRaises(ValueError):receipt(self.source,None)

    def test_stratification_changes_direction(self):
        sample=read_sample(self.source)
        raw=json.loads(self.proposal())["args"]
        self.assertGreater(evaluate(sample,{**raw,"stratum":None},2)["left_minus_right_r"],0)
        result=evaluate(sample,raw,2)
        self.assertEqual(result["equal_weight_delta_r"],-1)
        self.assertEqual(result["included_strata"],2)
        self.assertEqual(evaluate(sample,raw,3)["outcome"],"insufficient_sample")

    def test_tool_loop_freezes_and_reflects(self):
        model=Mock(side_effect=['{"tool":"inspect_dataset","args":{}}',
                                '{"tool":"search_research","args":{"query":"AN-031","limit":1}}',
                                self.proposal(),self.reflection()])
        result=self.execute(model)
        p=Path(result["plan"])
        plan=json.loads(p.read_bytes())
        self.assertEqual(plan["evidence"][0]["id"],self.mid)
        self.assertEqual(len(plan["prompt_sha256"]),3)
        self.assertEqual(result["measurement"]["equal_weight_delta_r"],-1)
        self.assertEqual(result["plan_sha256"],digest(p.read_bytes()))
        self.assertIn("historical",model.call_args_list[2].args[1].lower())
        self.assertEqual(result["reflection"]["status"],"model_commentary_unverified")

    def test_unregistered_and_invalid_calls_never_measure(self):
        bad=[ '{"tool":"shell","args":{"cmd":"no"}}', self.proposal(evidence_ids=["fake"]),
              self.proposal(left="invented"), self.proposal(stratum="direction"), "not json"]
        for reply in bad:
            model=Mock(return_value=reply)
            self.assertEqual(self.execute(model,max_steps=2)["status"],"step_limit")
        self.assertFalse(list(self.out.rglob("*.plan.json")))

    def test_duplicates_reverse_rejected_and_history_retained(self):
        self.execute(Mock(side_effect=[self.proposal(),self.reflection()]))
        r=self.execute(Mock(side_effect=['{"tool":"read_history","args":{}}',
            self.proposal(left="SHORT",right="LONG"),'{"tool":"stop","args":{"reason":"No novel question"}}']))
        self.assertEqual(r["status"],"stopped")
        self.assertEqual(len(list(self.out.rglob("*.plan.json"))),1)

    def test_resume_frozen_plan(self):
        with patch("tradehlt_research.agent.evaluate",side_effect=RuntimeError("interruption")):
            with self.assertRaises(RuntimeError):self.execute(Mock(return_value=self.proposal()))
        model=Mock(return_value=self.reflection())
        result=self.execute(model)
        self.assertTrue(result["resumed"])
        self.assertEqual(model.call_count,1)

    def test_tampered_result_refused(self):
        result=self.execute(Mock(side_effect=[self.proposal(),self.reflection()]))
        p=Path(result["result"])
        value=json.loads(p.read_text());value["measurement"]["equal_weight_delta_r"]=99
        p.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,"replay"):self.execute(Mock())

    def test_v1_history_prevents_repeat(self):
        answer='{"choice":1,"prediction":"higher","reason":"fixture","confounder":"fixture"}'
        cycle(self.source,self.out,"fixture",Mock(return_value=answer),{},2)
        model=Mock(side_effect=[self.proposal(stratum=None),'{"tool":"stop","args":{"reason":"Already tested"}}'])
        self.assertEqual(self.execute(model)["status"],"stopped")

    def test_invalid_reflection_preserves_result(self):
        result=self.execute(Mock(side_effect=[self.proposal(),"not json"]))
        self.assertEqual(result["reflection"],{"status":"unavailable"})
        self.assertTrue(Path(result["result"]).is_file())

    def test_v2_cli_against_fake_local_server(self):
        from .__main__ import main
        from .test_semantic import save_bow_model
        responses=iter(['{"tool":"search_research","args":{"query":"AN-031","limit":1}}',
                        self.proposal(),self.reflection()])
        calls=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                calls.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200);self.end_headers()
                self.wfile.write(json.dumps({"content":next(responses)}).encode())
        with HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                cfg=self.root/"configs/production";cfg.mkdir(parents=True)
                (cfg/"ACTIVE_VERSION").write_text("test")
                (cfg/"test.json").write_text(json.dumps({"llama_gate":{
                    "server_url":f"http://127.0.0.1:{server.server_port}/completion",
                    "chat_max_tokens":512,"chat_temperature":0.2,"chat_stop_sequences":["</s>"]}}))
                out=StringIO();err=StringIO()
                argv=["agent","research","--repo",str(self.root),"--source",str(self.source),
                      "--admission",str(self.admission),"--memory",str(self.root/"research.md"),
                      "--focus","AN-031","--min-group","2",
                      "--embedding-model",str(save_bow_model(self.root/"bow",["AN-031","experiments","Unrelated"]))]
                with patch("sys.argv",argv),patch.dict("os.environ",{"TRADEHLT_CONTEXT":""}),redirect_stdout(out),redirect_stderr(err):
                    self.assertEqual(main(),0,err.getvalue())
                self.assertEqual(json.loads(out.getvalue())["measurement"]["equal_weight_delta_r"],-1)
                self.assertEqual(len(calls),3)
                self.assertIn("search_research",calls[0]["prompt"])
            finally:
                server.shutdown();thread.join()

    def test_review_changed_during_cycle(self):
        def modify(*args):
            self.source.write_text(self.source.read_text()+"extra")
            return self.proposal()
        with self.assertRaisesRegex(ValueError,"changed"):self.execute(modify)
        self.assertFalse(list(self.out.rglob("*.result.json")))


if __name__=="__main__":
    unittest.main()

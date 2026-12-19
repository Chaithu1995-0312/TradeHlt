"""Feature-engine fixtures are synthetic, deliberately not trading evidence."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from .admission import receipt
from .agent import research_cycle
from .evidence import digest, read_sample
from .experiments import Features, evaluate


class FeatureExperiments(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.source=self.root/"sample.csv"
        with self.source.open("w",newline="") as f:
            w=csv.writer(f)
            w.writerow(["trade_id","instrument","direction","session","opened_at","atr","pnl_rr_net"])
            for i in range(12):
                w.writerow([i,"SYNTHETIC","LONG" if i%2 else "SHORT","ASIA" if i%2 else "US",f"2020-01-{i+1:02}T12:00:00Z",i,i-5])
        self.entry={"schema_version":1,"dataset_id":"RAW-TEST","role":"discovery",
                    "sha256":digest(self.source.read_bytes()),"path":str(self.source),"reviewed_by":"fixture","review_note":"synthetic"}
        self.review=self.root/"review.json";self.review.write_text(json.dumps(self.entry))
        self.approval=receipt(self.source,self.review)
        self.manifest=self.root/"features.json"
        self.spec={"version":1,"source_sha256":self.entry["sha256"],"clock":"UTC",
                   "features":[{"column":"atr","available_at":"decision_time","source_note":"synthetic recorded feature"}]}
        self.manifest.write_text(json.dumps(self.spec))
        self.out=self.root/"out"

    def h(self,**kw):
        return {"feature":"atr","design":"rank_correlation","control":None,"prediction":"positive",
                "reason":"Synthetic monotonic relation","confounder":"generator",
                "evidence_ids":[],"validation_question":"Would it replicate on separately reviewed data?",**kw}

    def model(self,h=None):
        return Mock(side_effect=['{"tool":"inspect_features","args":{}}',
                    json.dumps({"tool":"propose_feature_experiment","args":h or self.h()}),
                    '{"interpretation":"fixture","limitation":"synthetic","next_question":"independent review"}'])

    def cycle(self,model,**kw):
        return research_cycle(self.source,self.out,"fixture",model,{},2,self.approval,
                              features_path=self.manifest,recheck=lambda:receipt(self.source,self.review),**kw)

    def test_rank_and_temporal(self):
        m=self.model()
        r=self.cycle(m)["measurement"]
        self.assertEqual(r["primary"]["effect"],1)
        self.assertEqual([p["effect"] for p in r["chronological_descriptions"]],[1,1])
        self.assertEqual(r["effect_unit"],"rank_coefficient")
        self.assertNotIn("pnl_rr_net",json.loads(m.call_args_list[1].args[1])["last_tool_replies"][0]["result"])
        self.assertEqual(r["outcome"],"direction_matched")

    def test_median_and_control(self):
        f=Features(self.source,read_sample(self.source),self.manifest)
        r=evaluate(f,self.h(design="median_contrast",control="direction"),2)
        self.assertEqual(r["median_cut"],5.5)
        self.assertEqual(r["primary"]["effect"],6)
        self.assertEqual(r["primary"]["included_controls"],2)

    def test_history_replays_and_rejects_repeat(self):
        self.cycle(self.model())
        m=Mock(side_effect=[json.dumps({"tool":"propose_feature_experiment","args":self.h(prediction="negative")}),
                            '{"tool":"stop","args":{"reason":"Already measured"}}'])
        self.assertEqual(self.cycle(m)["status"],"stopped")
        self.assertEqual(len(list(self.out.rglob("*.plan.json"))),1)

    def test_outcome_and_manifest_refusals(self):
        for feature in ("pnl_rr_net","closed_at","exit_price"):
            self.manifest.write_text(json.dumps({**self.spec,"features":[{"column":feature,"available_at":"decision_time","source_note":"bad"}]}))
            model=Mock()
            with self.assertRaises(ValueError):self.cycle(model)
            model.assert_not_called()

    def test_manifest_changed_during_proposal(self):
        def modify(system,task):
            self.manifest.write_text(json.dumps(self.spec,indent=2))
            return json.dumps({"tool":"propose_feature_experiment","args":self.h()})
        with self.assertRaisesRegex(ValueError,"manifest changed"):self.cycle(modify)
        self.assertFalse(list(self.out.rglob("*.result.json")))

    def test_manifest_changed_after_freeze(self):
        calls=0
        def modify(system,task):
            nonlocal calls
            calls+=1
            if calls==1:
                return json.dumps({"tool":"propose_feature_experiment","args":self.h()})
            self.manifest.write_text(json.dumps(self.spec,indent=2))
            return '{"interpretation":"fixture","limitation":"fixture","next_question":"fixture"}'
        with self.assertRaisesRegex(ValueError,"manifest changed"):self.cycle(modify)
        self.assertEqual(len(list(self.out.rglob("*.plan.json"))),1)
        self.assertFalse(list(self.out.rglob("*.result.json")))

    def test_registry_exact_path_and_revocation(self):
        registry=self.root/"results/local_research/discovery-admissions.json"
        registry.parent.mkdir(parents=True)
        item={"path":"sample.csv","dataset_id":"RAW-TEST","classification":"discovery",
              "sha256":self.entry["sha256"],"kind":"csv"}
        registry.write_text(json.dumps({"version":1,"datasets":[item]}))
        self.assertEqual(receipt(self.source,None,self.root)["sha256"],self.entry["sha256"])
        registry.write_text(json.dumps({"version":1,"datasets":[]}))
        with self.assertRaisesRegex(ValueError,"not approved"):
            receipt(self.source,None,self.root)

    def test_approval_revoke_before_result(self):
        calls=0
        def model(system,task):
            nonlocal calls
            calls+=1
            if calls==1:
                return json.dumps({"tool":"propose_feature_experiment","args":self.h()})
            self.review.write_text(json.dumps({**self.entry,"role":"holdout"}))
            return '{"interpretation":"fixture","limitation":"fixture","next_question":"fixture"}'
        with self.assertRaises(ValueError):self.cycle(model)
        self.assertFalse(list(self.out.rglob("*.result.json")))

    def test_path_mismatch_reject_before_read(self):
        other=self.root/"different.csv"
        other.write_bytes(self.source.read_bytes())
        with self.assertRaisesRegex(ValueError,"path is not approved"):
            receipt(other,self.review)

    def test_nested_json_report_features(self):
        trades=[]
        for i in range(12):
            trades.append({"trade_id":str(i),"direction":"LONG" if i%2 else "SHORT",
                "opened_at":f"2020-01-{i+1:02}T12:00:00Z","features":{"atr":i},"pnl_rr_net":i-5})
        report=self.root/"report.json"
        report.write_text(json.dumps({"execution_id":"a"*64,"status":"COMPLETED","validation":"EXPLORATORY_NOT_HOLDOUT",
            "selection":{"method":"account_backtest","instrument":"SYNTHETIC"},"statistics":{"trades":12},"trades":trades}))
        sample=read_sample(report)
        self.manifest.write_text(json.dumps({**self.spec,"source_sha256":sample.source["sha256"]}))
        r=evaluate(Features(report,sample,self.manifest),self.h(),2)
        self.assertEqual(r["primary"]["effect"],1)

if __name__=="__main__":unittest.main()

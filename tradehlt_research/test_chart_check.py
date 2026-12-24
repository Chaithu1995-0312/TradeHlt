import json
from pathlib import Path
import re
import unittest

from tradehlt_research.chart_check import chart_check, fm_index

ONTOLOGY = {"derived_metrics": {
    "sweep_old": {"id": "FM-058", "formula": "high > swing  and close <= swing", "active": False},
    "sweep_new": {"id": "FM-090", "formula": "any ACTIVE level is swept", "active": True, "replaces": "FM-058",
                  "distinct_from": [{"id": "FM-058", "fields": ["level"]}]}},
    "structural_states": {"trend": {"id": "FM-088", "formula": "sign(ema_fast - ema_slow)"}},
    "migration_candidates": {"sweep_new": {"id": "FM-090", "formula": "draft", "active": False}}}


def check(claim="The level was already broken", citations=(("FM-090", "ACTIVE level"),), **change):
    sent = []

    def record(raw):
        sent.append(json.loads(raw))
        return {"status": "ai_evaluated"}

    data = {"version": 1, "reader": "fixture",
            "charts": [{"id": "c1", "candle": "2026-01-05T10:30Z", "image_sha256": "a" * 64,
                        "fm_ids": ["FM-090", "FM-088"], "facts": ["swing high 2650.10"]}],
            "reports": [{"chart_id": "c1", "status": "suspected", "claim": claim,
                         "citations": [{"fm_id": i, "quote": q} for i, q in citations], **change}]}
    return chart_check(json.dumps(data).encode(), record, ONTOLOGY), sent


class ChartCheckTest(unittest.TestCase):
    def test_index_holds_each_definition_once(self):
        index = fm_index(ONTOLOGY)
        self.assertEqual(set(index), {"FM-058", "FM-088", "FM-090"})
        self.assertEqual(index["FM-090"]["formula"], "any ACTIVE level is swept")
        self.assertEqual(index["FM-058"]["replaced_by"], "FM-090")

    def test_index_refuses_two_definitions(self):
        twice = {**ONTOLOGY, "report_metrics": {"other": {"id": "FM-088", "formula": "something else"}}}
        with self.assertRaisesRegex(ValueError, "FM-088 is defined twice"):
            fm_index(twice)

    def test_index_covers_every_fm_in_the_registry(self):
        text = (Path(__file__).parents[1]/"configs/formulas/market_ontology.yaml").read_text(encoding="utf-8")
        self.assertEqual(set(fm_index()), set(re.findall(r"\bid: [\"']?(FM-\d{3})\b", text)))

    def test_real_citation_passes_and_is_scored(self):
        result, sent = check()
        self.assertEqual(result["reports"][0]["lookup"], "passed")
        case = sent[0]["cases"][0]
        self.assertEqual(case["retrieved_context_ids"], ["FM-090"])
        self.assertEqual(case["reference_context_ids"], ["FM-088", "FM-090"])
        self.assertIn("swing high 2650.10", case["grounding_context"][-1])

    def test_wrong_citations_are_rejected_and_never_scored(self):
        for claim, citations, reason in (
                ("Broken", (("FM-999", "ACTIVE level"),), "FM-999 does not exist"),
                ("Broken", (("FM-090", "ACTIVE levels are never swept"),), "not in the formula of FM-090"),
                ("Broken under FM-088", (("FM-090", "ACTIVE level"),), "FM-088 is in the claim but not cited"),
                ("Broken", (("FM-090", "ACTIVE level"), ("FM-090", "is swept")), "cited twice")):
            with self.subTest(reason=reason):
                result, sent = check(claim, citations)
                self.assertEqual(result["reports"][0]["lookup"], "rejected")
                self.assertIn(reason, result["reports"][0]["problems"][0])
                self.assertEqual((sent, result["scores"]), ([], None))

    def test_one_wrong_citation_rejects_the_whole_report(self):
        result, _ = check(citations=(("FM-090", "ACTIVE level"), ("FM-359", "ACTIVE level")))
        self.assertEqual(result["reports"][0]["lookup"], "rejected")

    def test_older_word_is_a_note_not_a_rejection(self):
        result, _ = check(citations=(("FM-058", "high > swing and close <= swing"),))
        self.assertEqual(result["reports"][0]["lookup"], "passed")
        self.assertIn("FM-090", result["reports"][0]["notes"][0])

    def test_report_cannot_claim_more_than_a_suspicion(self):
        for change in ({"status": "confirmed"}, {"profit": 0.2}, {"chart_id": "c2"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(**change)


if __name__ == "__main__":
    unittest.main()

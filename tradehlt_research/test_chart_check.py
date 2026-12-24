import json
from pathlib import Path
import re
import unittest

from tradehlt_research.chart_check import agreement, chart_check, fm_index

ONTOLOGY = {"derived_metrics": {
    "sweep_old": {"id": "FM-058", "formula": "high > swing  and close <= swing", "active": False},
    "sweep_new": {"id": "FM-090", "formula": "any ACTIVE level is swept", "active": True, "replaces": "FM-058",
                  "distinct_from": [{"id": "FM-058", "fields": ["level"]}]}},
    "structural_states": {"trend": {"id": "FM-088", "formula": "sign(ema_fast - ema_slow)"},
                          "gap": {"id": "FM-253", "formula": "signed distance to the gap"}},
    "decision_chain_formulas": {"clear_gap": {"id": "FM-367", "formula": "distance to a gap with a height",
                                              "stricter_than": "FM-253"}},
    "migration_candidates": {"sweep_new": {"id": "FM-090", "formula": "draft", "active": False}}}


STATE = {"open": 10.0, "close": 9.0, "level": 9.5, "FM-090": 1.0, "FM-088": None}
SEEN = [{"left": "FM-090", "operator": "==", "right": 1}, {"left": "close", "operator": "<", "right": "open"}]
CODE = {"id": "flat", "file": "tradehlt_research/chart_check.py", "lines": ["def flat(text):", '    return " ".join(text.split())']}


def check(claim="The level was already broken", citations=(("FM-090", "ACTIVE level"),), excerpts=(CODE,), **change):
    sent = []

    def record(raw):
        sent.append(json.loads(raw))
        return {"status": "ai_evaluated"}

    data = {"version": 1, "reader": "fixture",
            "charts": [{"id": "c1", "candle": "2026-01-05T10:30Z", "image_sha256": "a" * 64,
                        "fm_ids": ["FM-090", "FM-088"], "facts": ["swing high 2650.10"], "state": STATE}],
            "excerpts": list(excerpts),
            "reports": [{"chart_id": "c1", "status": "suspected", "claim": claim, "visual_claim": SEEN,
                         "citations": [{"fm_id": i, "quote": q} for i, q in citations], **change}]}
    return chart_check(json.dumps(data).encode(), record, ONTOLOGY), sent


class ChartCheckTest(unittest.TestCase):
    def test_index_holds_each_definition_once(self):
        index = fm_index(ONTOLOGY)
        self.assertEqual(set(index), {"FM-058", "FM-088", "FM-090", "FM-253", "FM-367"})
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

    def test_loose_word_points_to_the_strict_one(self):
        result, _ = check(citations=(("FM-253", "distance to the gap"),))
        self.assertIn("FM-367", result["reports"][0]["notes"][0])

    def test_visual_claim_is_compared_with_the_code(self):
        for left, op, right, verdict in (
                ("close", "<", "open", "agrees"), ("close", ">=", "open", "misread"), ("FM-090", "==", 1, "agrees"),
                ("FM-088", "==", None, "agrees"), ("FM-088", ">", 0, "misread"), ("FM-090", "!=", None, "agrees"),
                ("volume", ">", 0, "not_checkable"), ("close", "<", "volume", "not_checkable")):
            with self.subTest(claim=f"{left} {op} {right}"):
                part = {"left": left, "operator": op, "right": right}
                self.assertEqual(agreement([part], STATE)[0], verdict)
        both = [{"left": "close", "operator": "<", "right": "open"}, {"left": "close", "operator": ">", "right": "level"}]
        self.assertEqual(agreement(both, STATE), ("misread", ["close > level (code: 9.0 and 9.5)"]))

    def test_a_misread_report_is_counted_and_shown(self):
        result, _ = check(visual_claim=[{"left": "close", "operator": ">", "right": "open"}])
        self.assertEqual((result["reports"][0]["agreement"], result["measures"]["agreement_rate"]), ("misread", 0))
        self.assertEqual(check()[0]["measures"]["agreement_rate"], 1)

    def test_a_report_needs_a_visual_claim(self):
        for claim in ([], "close is below open", [{"left": "close", "operator": "~", "right": 1}]):
            with self.subTest(claim=claim), self.assertRaises(ValueError):
                check(visual_claim=claim)

    def test_quoted_code_must_be_in_the_excerpt_and_the_excerpt_in_the_file(self):
        quote = {"excerpt_id": "flat", "quote": '" ".join(text.split())'}
        made_up = {**CODE, "lines": ["def flat(text):", "    return text.lower().strip()"]}
        for quotes, excerpts, state, reason in (
                ([quote], (CODE,), "found", None), ([], (), "none", None),
                ([{**quote, "quote": "text.lower()"}], (CODE,), "wrong", "not in excerpt flat"),
                ([quote], (), "wrong", "no excerpt flat was shown"),
                ([{**quote, "quote": "text.lower()"}], (made_up,), "wrong", "is not in tradehlt_research")):
            with self.subTest(reason=reason):
                result, _ = check(excerpts=excerpts, code_quotes=quotes)
                report = result["reports"][0]
                self.assertEqual(report["code_grounding"], state)
                self.assertEqual(report["lookup"], "rejected" if reason else "passed")
                self.assertTrue(report["fm_grounded"])
                self.assertEqual(result["measures"]["code_grounding_rate"], float(state == "found"))
                if reason:
                    self.assertIn(reason, report["problems"][0])

    def test_an_excerpt_cannot_leave_the_source_folders(self):
        for file in (".env", "src/../.env", "/etc/passwd.py", "configs/x.py"):
            with self.subTest(file=file), self.assertRaises(ValueError):
                check(excerpts=({**CODE, "file": file},))

    def test_report_cannot_claim_more_than_a_suspicion(self):
        for change in ({"status": "confirmed"}, {"profit": 0.2}, {"chart_id": "c2"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(**change)


if __name__ == "__main__":
    unittest.main()

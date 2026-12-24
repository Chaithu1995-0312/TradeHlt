"""Chart check: a reader looks at a chart during development and may suspect a wrong rule or FM word.

The reader returns words and FM citations only. Every citation is looked up exactly in the market
ontology; one wrong id or quote rejects the whole report. Ragas and DeepEval then score what is left,
and only flag. A report is never evidence: a person confirms it and writes the unit test.
"""
import json
import re
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from .ai_evaluation import MAX_BYTES, Hash, evaluate
from .contracts import StrictContract, Text, validated
from .evidence import digest, parse

FM = Annotated[str, StringConstraints(pattern=r"^FM-\d{3}$")]
FM_IN_TEXT = re.compile(r"\bFM-\d+\b")


class Citation(StrictContract):
    fm_id: FM
    quote: Annotated[str, StringConstraints(min_length=8, max_length=2000)]


class Chart(StrictContract):
    """Written by the code that drew the chart, never by the reader."""
    id: Text
    candle: Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z$")]
    image_sha256: Hash
    fm_ids: Annotated[list[FM], Field(min_length=1, max_length=20)]
    facts: Annotated[list[Text], Field(min_length=1, max_length=40)]


class BugReport(StrictContract):
    chart_id: Text
    status: Literal["suspected"]
    claim: Text
    citations: Annotated[list[Citation], Field(min_length=1, max_length=5)]


class ChartCheck(StrictContract):
    version: Literal[1]
    reader: Text
    charts: Annotated[list[Chart], Field(min_length=1, max_length=200)]
    reports: Annotated[list[BugReport], Field(max_length=100)]

    @model_validator(mode="after")
    def linked(self):
        ids = [chart.id for chart in self.charts]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chart IDs")
        if any(report.chart_id not in ids for report in self.reports):
            raise ValueError("A report names a chart that is not listed")
        return self


def fm_index(ontology=None):
    """Every FM in the ontology by id. features.fm_resolve covers only the callable sections."""
    if ontology is None:
        from features.registry import load_ontology
        ontology = load_ontology()
    index = {}

    def walk(node, name, candidate):
        if isinstance(node, list):
            for item in node:
                walk(item, name, candidate)
        elif isinstance(node, dict):
            fm_id = node.get("id")
            # distinct_from rows and migration candidates repeat an id without defining it.
            if isinstance(fm_id, str) and re.fullmatch(r"FM-\d{3}", fm_id) and "formula" in node and not candidate:
                if fm_id in index:
                    raise ValueError(f"{fm_id} is defined twice in the market ontology")
                index[fm_id] = {"name": name, "formula": str(node["formula"]), "active": node.get("active"),
                                "lifecycle": node.get("lifecycle"), "replaces": node.get("replaces")}
            for key, value in node.items():
                walk(value, key, candidate or key == "migration_candidates")

    walk(ontology, None, False)
    for fm_id, entry in index.items():
        if entry["replaces"] in index:
            index[entry["replaces"]]["replaced_by"] = fm_id
    return index


def flat(text):
    return " ".join(text.split())


def look_up(report, index):
    """Reasons to reject the report (none means every citation is real), and notes that do not reject it."""
    cited = [citation["fm_id"] for citation in report["citations"]]
    problems, notes = [], []
    if len(cited) != len(set(cited)):
        problems.append("an FM is cited twice")
    problems += [f"{fm_id} is in the claim but not cited"
                 for fm_id in sorted(set(FM_IN_TEXT.findall(report["claim"])) - set(cited))]
    for citation in report["citations"]:
        fm_id, entry = citation["fm_id"], index.get(citation["fm_id"])
        if entry is None:
            problems.append(f"{fm_id} does not exist")
        elif flat(citation["quote"]) not in flat(entry["formula"]):
            problems.append(f"the quote is not in the formula of {fm_id}")
        elif entry.get("replaced_by"):
            notes.append(f"{fm_id} is an older word; new rules use {entry['replaced_by']}")
    return problems, notes


def benchmark(charts, accepted, index):
    """The accepted reports as cases for ai_evaluation: did the reader cite the words on the chart?"""
    cases = []
    for number, report in accepted:
        chart, cited = charts[report["chart_id"]], [c["fm_id"] for c in report["citations"]]
        cases.append({"id": f"report-{number}", "input": f"What looks wrong on chart {chart['id']}?",
                      "retrieved_context_ids": cited, "reference_context_ids": sorted(set(chart["fm_ids"])),
                      "tools_called": [], "expected_tools": [], "invalid_tool_turns": 0,
                      "actual_output": report["claim"],
                      "grounding_context": [f"{i} {index[i]['name']}: {flat(index[i]['formula'])}" for i in cited]
                      + ["Drawn by code: " + "; ".join(chart["facts"])]})
    return {"version": 1, "cases": cases}


def chart_check(raw, score=evaluate, ontology=None):
    """score(benchmark_bytes) is ai_evaluation.evaluate, or the recorded run around it."""
    if len(raw) > MAX_BYTES:
        raise ValueError("Chart check input exceeds 2 MB")
    data = validated(ChartCheck, parse(raw))
    index, charts = fm_index(ontology), {chart["id"]: chart for chart in data["charts"]}
    results, accepted = [], []
    for number, report in enumerate(data["reports"], 1):
        problems, notes = look_up(report, index)
        if not problems:
            accepted.append((number, report))
        results.append({"report": number, "chart_id": report["chart_id"], "claim": report["claim"],
                        "lookup": "rejected" if problems else "passed", "problems": problems, "notes": notes})
    scores = score(json.dumps(benchmark(charts, accepted, index)).encode()) if accepted else None
    return {"status": "chart_checked", "input_sha256": digest(raw), "reader": data["reader"],
            "fms_known": len(index), "charts": len(charts), "reports": results, "scores": scores,
            "scope": "Suspicions only, never evidence. A person confirms each one and writes the unit test."}

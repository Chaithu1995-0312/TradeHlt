"""Chart check: a reader looks at a chart during development and may suspect a wrong rule or FM word.

The reader returns words and FM citations only. Every citation is looked up exactly in the market
ontology, and every quoted code line in the excerpt the reader was shown; one wrong id or quote rejects
the whole report. The visual claim is compared with the values code computed for that candle. Ragas and
DeepEval then score what is left, and only flag. A report is never evidence: a person confirms it and
writes the unit test.
"""
import json
import operator
from pathlib import Path
import re
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StringConstraints, model_validator

from .ai_evaluation import MAX_BYTES, Hash, evaluate
from .contracts import StrictContract, Text, validated
from .evidence import digest, parse

FM = Annotated[str, StringConstraints(pattern=r"^FM-\d{3}$")]
FM_IN_TEXT = re.compile(r"\bFM-\d+\b")
Name = Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,59}$")]
COMPARE = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt,
           ">=": operator.ge}
ROOT = Path(__file__).resolve().parents[1]


class Citation(StrictContract):
    fm_id: FM
    quote: Annotated[str, StringConstraints(min_length=8, max_length=2000)]


class CodeQuote(StrictContract):
    excerpt_id: Text
    quote: Annotated[str, StringConstraints(min_length=8, max_length=2000)]


class Excerpt(StrictContract):
    """Source text the reader was shown, copied from the repository."""
    id: Text
    file: Annotated[str, StringConstraints(pattern=r"^(src|tradehlt_research)/[A-Za-z0-9_/]+\.py$")]
    lines: Annotated[list[Annotated[str, StringConstraints(max_length=400)]], Field(min_length=1, max_length=300)]


class Comparison(StrictContract):
    """One thing the reader sees on the candle, such as close < open. right is a name in the state,
    a number, or null for a word that has no value there."""
    left: Name
    operator: Literal["==", "!=", "<", "<=", ">", ">="]
    right: Name | FiniteFloat | None


class Chart(StrictContract):
    """Written by the code that drew the chart, never by the reader."""
    id: Text
    candle: Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z$")]
    image_sha256: Hash
    fm_ids: Annotated[list[FM], Field(min_length=1, max_length=20)]
    facts: Annotated[list[Text], Field(min_length=1, max_length=40)]
    state: Annotated[dict[Name, FiniteFloat | None], Field(min_length=1, max_length=60)]


class BugReport(StrictContract):
    chart_id: Text
    status: Literal["suspected"]
    claim: Text
    visual_claim: Annotated[list[Comparison], Field(min_length=1, max_length=8)]
    citations: Annotated[list[Citation], Field(min_length=1, max_length=5)]
    code_quotes: Annotated[list[CodeQuote], Field(max_length=5)] = []


class ChartCheck(StrictContract):
    version: Literal[1]
    reader: Text
    charts: Annotated[list[Chart], Field(min_length=1, max_length=200)]
    excerpts: Annotated[list[Excerpt], Field(max_length=50)] = []
    reports: Annotated[list[BugReport], Field(max_length=100)]

    @model_validator(mode="after")
    def linked(self):
        ids = [chart.id for chart in self.charts]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chart IDs")
        if len(self.excerpts) != len({excerpt.id for excerpt in self.excerpts}):
            raise ValueError("Duplicate excerpt IDs")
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
                                "lifecycle": node.get("lifecycle"), "replaces": node.get("replaces"),
                                "stricter_than": node.get("stricter_than")}
            for key, value in node.items():
                walk(value, key, candidate or key == "migration_candidates")

    walk(ontology, None, False)
    for fm_id, entry in index.items():
        if entry["replaces"] in index:
            index[entry["replaces"]]["replaced_by"] = fm_id
        if entry["stricter_than"] in index:
            index[entry["stricter_than"]]["stricter_word"] = fm_id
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
        elif entry.get("stricter_word"):
            notes.append(f"{fm_id} means less than its name; {entry['stricter_word']} has the full meaning")
    return problems, notes


def look_up_code(quotes, excerpts):
    """Reasons to reject: a quoted line must be in the excerpt shown, and the excerpt in the repository file."""
    problems = []
    for quote in quotes:
        excerpt = excerpts.get(quote["excerpt_id"])
        if excerpt is None:
            problems.append(f"no excerpt {quote['excerpt_id']} was shown")
            continue
        path, shown = ROOT / excerpt["file"], flat("\n".join(excerpt["lines"]))
        if not path.is_file() or shown not in flat(path.read_text(encoding="utf-8")):
            problems.append(f"excerpt {excerpt['id']} is not in {excerpt['file']}")
        elif flat(quote["quote"]) not in shown:
            problems.append(f"the quoted code is not in excerpt {excerpt['id']}")
    return problems


def agreement(claim, state):
    """Does the claim hold in the state code computed? Returns the verdict and the comparisons that do not fit."""
    wrong, unknown = [], []
    for part in claim:
        text = f"{part['left']} {part['operator']} {part['right']}"
        names = [name for name in (part["left"], part["right"]) if isinstance(name, str)]
        if any(name not in state for name in names):
            unknown.append(text)
            continue
        left = state[part["left"]]
        right = state[part["right"]] if isinstance(part["right"], str) else part["right"]
        ordered = part["operator"] not in ("==", "!=")
        if (ordered and None in (left, right)) or not COMPARE[part["operator"]](left, right):
            wrong.append(f"{text} (code: {left} and {right})")
    return ("misread", wrong) if wrong else ("not_checkable", unknown) if unknown else ("agrees", [])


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


def measures(results):
    """Agreement and grounding as counts; the rates are over all reports."""
    count = {"reports": len(results), "fm_grounded": sum(r["fm_grounded"] for r in results)}
    count |= {f"code_{k}": sum(r["code_grounding"] == k for r in results) for k in ("found", "wrong", "none")}
    count |= {k: sum(r["agreement"] == k for r in results) for k in ("agrees", "misread", "not_checkable")}
    total = len(results) or 1
    return count | {"agreement_rate": count["agrees"] / total, "fm_grounding_rate": count["fm_grounded"] / total,
                    "code_grounding_rate": count["code_found"] / total}


def chart_check(raw, score=evaluate, ontology=None):
    """score(benchmark_bytes) is ai_evaluation.evaluate, or the recorded run around it."""
    if len(raw) > MAX_BYTES:
        raise ValueError("Chart check input exceeds 2 MB")
    data = validated(ChartCheck, parse(raw))
    index, charts = fm_index(ontology), {chart["id"]: chart for chart in data["charts"]}
    excerpts = {excerpt["id"]: excerpt for excerpt in data["excerpts"]}
    results, accepted = [], []
    for number, report in enumerate(data["reports"], 1):
        fm_problems, notes = look_up(report, index)
        code_problems = look_up_code(report["code_quotes"], excerpts)
        problems = fm_problems + code_problems
        visual, why = agreement(report["visual_claim"], charts[report["chart_id"]]["state"])
        code = "none" if not report["code_quotes"] else "wrong" if code_problems else "found"
        if not problems:
            accepted.append((number, report))
        results.append({"report": number, "chart_id": report["chart_id"], "claim": report["claim"],
                        "lookup": "rejected" if problems else "passed", "problems": problems, "notes": notes,
                        "fm_grounded": not fm_problems, "code_grounding": code,
                        "agreement": visual, "agreement_problems": why})
    scores = score(json.dumps(benchmark(charts, accepted, index)).encode()) if accepted else None
    return {"status": "chart_checked", "input_sha256": digest(raw), "reader": data["reader"],
            "fms_known": len(index), "charts": len(charts), "reports": results, "measures": measures(results),
            "scores": scores,
            "scope": "Suspicions only, never evidence. A person confirms each one and writes the unit test."}
